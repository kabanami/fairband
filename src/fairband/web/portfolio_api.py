"""The portfolio's routes (spec 2026-12-09 portfolio, 12.1): the owner's holdings and totals at the
stored prices, the list of his transactions, and his two writes.

- ``GET /api/portfolio`` answers the holdings by ticker, each with its shares, its average cost
  (``cost``), its cost basis, its price, that price's date and the day's change, its market
  value, its gain in dollars (``gainValue``) and as a share of the cost basis (``gain``), its
  weight and ``offScreen``; the totals of 9, the gain and the day each in dollars (``gainValue``,
  ``dayValue``) and as a share (``gain``, ``day``), with the realised gains and the dividends,
  which no page shows; and ``transactions``, the count of the rows in force, neither a reversal
  nor reversed.
- ``GET /api/portfolio/transactions`` answers the lines of the list (11.2), newest first: by
  date, then by id, descending, a split after the rows of its date; ``limit`` keeps the newest.
- ``POST /api/portfolio/transactions`` writes the rows of one request, all or none (8.6), and
  answers them in the line's form with the new portfolio. A key already written writes nothing
  and answers the rows written under it.
- ``POST /api/portfolio/transactions/{id}/reversal`` writes the reversal of row ``id``, dated
  today, and answers the new portfolio; an id no row has is a 404, ``no transaction <id>``. A
  key already written writes nothing and answers the portfolio.

A holding's price is its Screen row's, the rows at the stored prices with no live quote, with that
row's date and day's change; a ticker with no Screen row, or whose row has no price, takes the
newest price stored (``latest_price``) with its date and no day's change, and is ``offScreen``
where it has no row (9; the plan's ruling 12). Each ticker's splits count by its price's date
(8.5). A stored book that a split listed later leaves with a sale of more than is held is answered
as the replay gives it: the position stands at zero shares.

The writes are the owner's alone: an agent's is a 403, ``OWNERS_RECORD``. Each reads the Screen's
rows first, then, in one transaction that takes the write lock at once, the rows stored; it
numbers the new rows from ``next_id`` in the request's order, checks the whole sequence and
appends. A refusal of 8.6 is a 400 with its sentence and leaves the store as it was. Today is the
computer's own date (``local_today``; the plan's ruling 10), and a request's field that is empty
or spaces alone is one left out (ruling R8). Every figure is a JSON number, ``None`` where it does
not exist."""

import sqlite3
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import closing, contextmanager
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from fairband.portfolio.checks import (
    Refusal,
    RowText,
    check_request,
    check_reversal,
    local_today,
    read_row,
)
from fairband.portfolio.entries import Split, Transaction, split_of
from fairband.portfolio.figures import Holding, HoldingPrice, Totals, priced
from fairband.portfolio.positions import Book, Line, replay
from fairband.refresh.inputs import latest_price
from fairband.refresh.inputs_splits import splits_for
from fairband.store.db import transaction
from fairband.store.transactions import all_transactions, append, next_id, request_rows
from fairband.web.agents_api import WriterOf

OWNERS_RECORD = "recording a transaction is the owner's"


class RowBody(BaseModel):
    """A row of a request as the page sends it (``checks.RowText``): each number the text the
    owner typed, a field ``None`` where the form leaves it out, and ``line`` the row's line among
    opening positions."""

    kind: str
    date: str
    ticker: str | None = None
    shares: str | None = None
    price: str | None = None
    fee: str | None = None
    amount: str | None = None
    note: str | None = None
    line: int | None = None


class RecordBody(BaseModel):
    """A request: the key the page made for it and its rows."""

    key: Annotated[str, Field(min_length=1, max_length=64)]
    rows: Annotated[list[RowBody], Field(max_length=500)]


class ReversalBody(BaseModel):
    """A reversal's request: the key the page made for it."""

    key: Annotated[str, Field(min_length=1, max_length=64)]


@contextmanager
def _refused() -> Iterator[None]:
    """A refusal of 8.6 as a 400 with its sentence."""
    try:
        yield
    except Refusal as refusal:
        raise HTTPException(400, str(refusal)) from None


def add_portfolio_routes(
    app: FastAPI,
    conn_factory: Callable[[], sqlite3.Connection],
    clock: Callable[[], datetime],
    rows_of: Callable[[date], list[dict[str, Any]]],
) -> None:
    """Register the portfolio's four routes; ``rows_of`` gives the Screen's rows on a day, at the
    stored prices."""

    def screen(day: date) -> dict[str, dict[str, Any]]:
        """The Screen's rows on ``day``, by ticker."""
        return {row["ticker"]: row for row in rows_of(day)}

    @app.get("/api/portfolio")
    def portfolio() -> dict[str, Any]:
        """The holdings, the totals and the count of the rows in force (module docstring)."""
        shown = screen(clock().date())
        with closing(conn_factory()) as conn, transaction(conn):
            return _portfolio_json(*_read(conn, shown))

    @app.get("/api/portfolio/transactions")
    def transactions(limit: Annotated[int | None, Query(ge=1)] = None) -> dict[str, Any]:
        """The list's lines, newest first; the ``limit`` newest where given."""
        shown = screen(clock().date())
        with closing(conn_factory()) as conn, transaction(conn):
            _, book, _ = _read(conn, shown)
        lines = [_line_json(line) for line in reversed(book.lines)]
        return {"lines": lines if limit is None else lines[:limit]}

    @app.post("/api/portfolio/transactions")
    def record(body: RecordBody, writer: WriterOf) -> dict[str, Any]:
        """Write the request's rows, all or none, and answer them and the new portfolio (module
        docstring)."""
        if writer.principal != "owner":
            raise HTTPException(403, OWNERS_RECORD)
        now = clock()
        shown = screen(now.date())
        today = local_today(now)
        with closing(conn_factory()) as conn, _refused(), transaction(conn, immediate=True):
            written = request_rows(conn, body.key)
            if not written:
                held = all_transactions(conn)
                first = next_id(conn)
                new = [
                    (read_row(_text(given), first + place, today), given.line)
                    for place, given in enumerate(body.rows)
                ]
                splits, prices = _inputs(conn, [*held, *(row for row, _ in new)], shown)
                on_screen = {ticker for ticker, row in shown.items() if row["price"] is not None}
                check_request(held, new, splits, _dates(prices), on_screen)
                written = append(conn, body.key, [row for row, _ in new], now)
            rows, book, prices = _read(conn, shown)
            lines = {line.row.id: line for line in book.lines if line.row is not None}
            return {
                "rows": [_row_json(row, lines.get(row.id)) for row in written],
                "portfolio": _portfolio_json(rows, book, prices),
            }

    @app.post("/api/portfolio/transactions/{transaction_id}/reversal")
    def reverse(transaction_id: int, body: ReversalBody, writer: WriterOf) -> dict[str, Any]:
        """Write the reversal of row ``transaction_id`` and answer the new portfolio (module
        docstring)."""
        if writer.principal != "owner":
            raise HTTPException(403, OWNERS_RECORD)
        now = clock()
        shown = screen(now.date())
        with closing(conn_factory()) as conn, _refused(), transaction(conn, immediate=True):
            if not request_rows(conn, body.key):
                held = all_transactions(conn)
                splits, prices = _inputs(conn, held, shown)
                try:
                    check_reversal(held, transaction_id, splits, _dates(prices))
                except KeyError:
                    raise HTTPException(404, f"no transaction {transaction_id}") from None
                reversal = Transaction(
                    next_id(conn), "reversal", local_today(now), reverses=transaction_id
                )
                append(conn, body.key, [reversal], now)
            return {"portfolio": _portfolio_json(*_read(conn, shown))}


def _read(
    conn: sqlite3.Connection, shown: Mapping[str, Mapping[str, Any]]
) -> tuple[list[Transaction], Book, dict[str, HoldingPrice]]:
    """The rows stored, their book and the price of each of their tickers."""
    rows = all_transactions(conn)
    splits, prices = _inputs(conn, rows, shown)
    return rows, replay(rows, splits, _dates(prices)), prices


def _inputs(
    conn: sqlite3.Connection,
    rows: Sequence[Transaction],
    shown: Mapping[str, Mapping[str, Any]],
) -> tuple[dict[str, list[Split]], dict[str, HoldingPrice]]:
    """The stored splits of each ticker of ``rows``, under its own ticker alone so that none counts
    twice, and its price (module docstring), by ticker."""
    symbols = sorted({row.symbol for row in rows if row.symbol is not None})
    splits = {
        symbol: [split_of(symbol, found) for found in splits_for(conn, symbol)]
        for symbol in symbols
    }
    prices = {symbol: _price(conn, symbol, shown.get(symbol)) for symbol in symbols}
    return splits, prices


def _price(conn: sqlite3.Connection, symbol: str, row: Mapping[str, Any] | None) -> HoldingPrice:
    """The price of ``symbol``: its Screen ``row``'s, with that row's date and day's change; else,
    with no row or a row with no price, the newest stored, with its date and no day's change, off
    the Screen where it has no row."""
    if row is not None and row["price"] is not None:
        when = None if row["priceDate"] is None else date.fromisoformat(row["priceDate"])
        return HoldingPrice(_decimal(row["price"]), when, _decimal(row["dayChange"]), False)
    price, when = latest_price(conn, symbol)
    return HoldingPrice(_decimal(price), when, None, row is None)


def _dates(prices: Mapping[str, HoldingPrice]) -> dict[str, date | None]:
    """Each ticker's price date, by which its splits count (8.5)."""
    return {symbol: quote.price_date for symbol, quote in prices.items()}


def _text(given: RowBody) -> RowText:
    """``given`` as the checks read it, each field empty or spaces alone left out (ruling R8)."""
    return RowText(
        given.kind,
        given.date,
        _entered(given.ticker),
        _entered(given.shares),
        _entered(given.price),
        _entered(given.fee),
        _entered(given.amount),
        _entered(given.note),
        given.line,
    )


def _entered(text: str | None) -> str | None:
    """``text``; ``None`` where it is empty or spaces alone."""
    return None if text is None or not text.strip() else text


def _portfolio_json(
    rows: Sequence[Transaction], book: Book, prices: Mapping[str, HoldingPrice]
) -> dict[str, Any]:
    """``GET /api/portfolio``'s answer (module docstring)."""
    holdings, totals = priced(book, prices)
    reversed_ids = {row.reverses for row in rows if row.kind == "reversal"}
    in_force = [row for row in rows if row.kind != "reversal" and row.id not in reversed_ids]
    return {
        "holdings": [_holding_json(held) for held in holdings],
        "totals": _totals_json(totals),
        "transactions": len(in_force),
    }


def _holding_json(held: Holding) -> dict[str, Any]:
    return {
        "ticker": held.symbol,
        "shares": _number(held.shares),
        "cost": _number(held.average_cost),
        "costBasis": _number(held.cost_basis),
        "price": _number(held.price),
        "priceDate": _iso(held.price_date),
        "dayChange": _number(held.day_change),
        "marketValue": _number(held.market_value),
        "gainValue": _number(held.gain),
        "gain": _number(held.gain_share),
        "weight": _number(held.weight),
        "offScreen": held.off_screen,
    }


def _totals_json(totals: Totals) -> dict[str, Any]:
    return {
        "holdings": _number(totals.holdings),
        "cash": _number(totals.cash),
        "totalValue": _number(totals.total_value),
        "costBasis": _number(totals.cost_basis),
        "gainValue": _number(totals.gain),
        "gain": _number(totals.gain_share),
        "dayValue": _number(totals.day),
        "day": _number(totals.day_share),
        "realised": _number(totals.realised),
        "dividends": _number(totals.dividends),
    }


def _line_json(line: Line) -> dict[str, Any]:
    """A line of the list (11.2): a split's, or a row's (``_row_json``)."""
    if line.split is not None:
        return {
            "kind": "split",
            "date": line.trade_date.isoformat(),
            "ticker": line.split.symbol,
            "words": line.split.words,
            "before": _number(line.before),
            "after": _number(line.after),
        }
    assert line.row is not None  # a line is a row's or a split's
    return _row_json(line.row, line)


def _row_json(row: Transaction, line: Line | None) -> dict[str, Any]:
    """``row`` as entered, with its line's cash effect, realised gain and date of reversal; with no
    line (a reversal has none), with none of the three."""
    return {
        "id": row.id,
        "kind": row.kind,
        "date": row.trade_date.isoformat(),
        "ticker": row.symbol,
        "shares": _number(row.shares),
        "price": _number(row.price),
        "fee": _number(row.fee),
        "amount": _number(row.amount),
        "note": row.note,
        "cash": None if line is None else _number(line.cash),
        "realised": None if line is None else _number(line.realised),
        "reversedOn": None if line is None else _iso(line.reversed_on),
    }


def _decimal(value: float | None) -> Decimal | None:
    """A Screen row's or the store's float read from its text: 150.0 reads 150.0, not the float's
    binary value."""
    return None if value is None else Decimal(str(value))


def _number(value: Decimal | None) -> float | None:
    """A figure as a JSON number."""
    return None if value is None else float(value)


def _iso(day: date | None) -> str | None:
    return None if day is None else day.isoformat()
