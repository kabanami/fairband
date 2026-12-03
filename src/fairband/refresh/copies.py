"""Value once, copy to each ticker (spec 2026-12-02 share classes, 5.6 and 5.8; ``method.md``
section 10).

A company is valued through its main ticker alone. Fairband never builds inputs for a linked
ticker and never values one: each linked ticker holds a copy of the main ticker's record, written
in the transaction of the record it copies, so the main ticker's record and its copies are stored
together or not at all.

``copy_snapshot`` writes, for each linked ticker of the result's company that holds a stored quote
price (``inputs.latest_quote``) above zero, the main ticker's result repriced at that price and its
date under the linked ticker's symbol (``route.reprice``), as a price refresh reprices a snapshot,
its price input citing that quote's date and stamps. The copy holds of its own the price and its
date, price ÷ value and its word, the figures that follow the price and the flags ``reprice`` reads
again on it, and its price columns: where the result holds ``price_facts``, the copy's are read
from the linked ticker's own closes on the valuation's day (``route_steps.price_facts_for``), and
its ``closes`` input counts and cites those closes (``inputs.cited_closes``). The value, the
levels, the phase, the route, the other inputs, the other flags, the data date and the validity
window are the company's. The copy names the snapshot
it was made from (``source_snapshot_id``), and its multiples are logged as a main ticker's are. A
linked ticker with no stored quote price gets none; the value stage marks its item ``failed``,
``NO_PRICE``.

``copy_review`` writes a review written on the main ticker's snapshot for each linked ticker whose
newest snapshot is a copy of the same valuation (``refs.same_snapshot_rows``): the review moved
onto that snapshot at the linked ticker's price, with its price facts and its ``closes`` input
(``held.moved``, at ρ = 1), a made review as a
``held`` copy and a ``held`` copy or a reading as its own kind, each naming the made review. A
linked ticker whose snapshot already holds a copy of that made review gets no second one. A copy
writes no row of the review log and none of the ledger: the main ticker writes the company's
rows.

``company_symbols`` names the companies a scoped refresh or a revalue is given by any of their
tickers: each name's company's main ticker, then its linked tickers in symbol order. A ticker with
no row in ``tickers`` stands alone and stays itself; a hidden ticker, neither main nor linked,
gives its company's tickers and not itself, so the refresh marks it ``skipped``, "share class".

Each write begins its transaction immediate, so the write lock is held before ``tickers`` is read
(``store.tickers``); inside its caller's transaction, which wrote the record it copies first, the
lock is held already.
"""

import math
import sqlite3
from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date, datetime

from fairband.engine.route import reprice
from fairband.engine.route_steps import price_facts_for
from fairband.engine.types import Provenance, ValuationResult
from fairband.policy import Policy
from fairband.refresh.held import moved
from fairband.refresh.inputs import cited_closes, latest_quote
from fairband.reports.refs import same_snapshot_rows
from fairband.store.db import transaction
from fairband.store.multiples import log_snapshot
from fairband.store.reviews import ReviewKind, insert_review, latest_review_on, review_row
from fairband.store.snapshots import insert_snapshot, latest_snapshot, snapshot_row
from fairband.store.tickers import linked_tickers, main_ticker, ticker_row

NO_PRICE = "no price"  # the item of a linked ticker with no stored quote price
_UNKNOWN = Provenance("unknown", None, None, None)  # as ``route_steps.data`` cites no closes


def company_symbols(conn: sqlite3.Connection, names: Sequence[str]) -> tuple[str, ...]:
    """For each of ``names`` in order, its company's main ticker, then its linked tickers in
    symbol order; a ticker with no row stays itself, a hidden ticker gives its company's and not
    itself, and a repeat is dropped (module docstring)."""
    symbols: dict[str, None] = {}
    for name in names:
        if ticker_row(conn, name) is None:
            symbols.setdefault(name)
            continue
        symbols.setdefault(main_ticker(conn, name))
        for linked in linked_tickers(conn, name):
            symbols.setdefault(linked)
    return tuple(symbols)


def copy_snapshot(
    conn: sqlite3.Connection,
    result: ValuationResult,
    snapshot_id: int,
    refresh_id: int,
    policy: Policy,
    today: date,
    clock: Callable[[], datetime],
    *,
    log: bool = True,
) -> dict[str, int]:
    """Write a copy of ``result``, the main ticker's snapshot ``snapshot_id`` of refresh
    ``refresh_id`` valued on ``today``, for each linked ticker that holds a stored quote price
    (module docstring), in the caller's transaction; the copies' ids by ticker. Each copy's
    multiples are logged as the main ticker's are; with ``log`` false, for a failure's refusal,
    whose own are not, none is."""
    copies: dict[str, int] = {}
    with transaction(conn, immediate=True):
        for symbol in linked_tickers(conn, result.symbol):
            quote = latest_quote(conn, symbol)
            price = None if quote is None or quote.value is None else float(quote.value)
            if quote is None or price is None or quote.as_of is None:
                continue
            if not (math.isfinite(price) and price > 0):
                continue
            copy = reprice(
                replace(result, symbol=symbol),
                price,
                quote.as_of,
                policy,
                observed_at=quote.observed_at,
                entered_at=quote.entered_at,
            )
            copy = _own_closes(copy, *cited_closes(conn, symbol), today)
            copy_id = insert_snapshot(
                conn, copy, refresh_id, source_snapshot_id=snapshot_id, clock=clock
            )
            if log:
                log_snapshot(conn, copy, copy_id, refresh_id, clock())
            copies[symbol] = copy_id
    return copies


def copy_review(
    conn: sqlite3.Connection,
    review_id: int,
    policy: Policy,
    refresh_id: int | None,
    clock: Callable[[], datetime],
) -> dict[str, int]:
    """Write the main ticker's review ``review_id`` for each linked ticker whose newest snapshot
    is a copy of the same valuation (module docstring), in the caller's transaction, by refresh
    ``refresh_id`` (``None`` outside a refresh); the copies' ids by ticker. None for a review of a
    ticker that is not its company's main ticker."""
    copies: dict[str, int] = {}
    with transaction(conn, immediate=True):
        row = review_row(conn, review_id)
        on = None if row is None else snapshot_row(conn, row.snapshot_id)
        if row is None or on is None or main_ticker(conn, row.symbol) != row.symbol:
            return copies
        kind: ReviewKind = "held" if row.kind == "made" else row.kind
        for symbol in linked_tickers(conn, row.symbol):
            newest = latest_snapshot(conn, symbol)
            if newest is None or not same_snapshot_rows(on, newest):
                continue
            there = latest_review_on(conn, newest.id)
            if kind != "reading" and there is not None and there.held_id == row.held_id:
                continue  # copied already
            review = moved(row, newest, 1.0, policy)
            copies[symbol] = insert_review(
                conn,
                review,
                symbol,
                newest.id,
                refresh_id,
                kind=kind,
                made_id=row.held_id,
                clock=clock,
            )
    return copies


def _own_closes(
    copy: ValuationResult,
    closes: tuple[tuple[date, float], ...],
    cited: Provenance | None,
    today: date,
) -> ValuationResult:
    """``copy`` with its price columns read from the linked ticker's own ``closes`` on ``today``,
    where it holds them, and its ``closes`` input counting and citing them (``cited``), as
    ``build_inputs`` and the route would for the ticker (module docstring)."""
    if "price_facts" in copy.intermediates and copy.price is not None:
        facts = price_facts_for(closes, copy.price, today)
        copy = replace(copy, intermediates=copy.intermediates | {"price_facts": facts})
    inputs = tuple(
        replace(i, value=float(len(closes)), provenance=cited or _UNKNOWN)
        if i.name == "closes"
        else i
        for i in copy.inputs
    )
    return replace(copy, inputs=inputs)
