"""The company table (spec 2026-12-02 share classes, 5.1): a company of Fairband's own above its
tickers.

One row of ``tickers`` a ticker: its company id, a whole number of ``company_ids`` that is never
reused; the CIK of its FMP profile, digits with no leading zero, or none; whether it is its
company's main ticker, the one the engine reads the company through (one a company); whether it
is linked, a class that passed the link rule at the newest full refresh; and the first and the
newest full refresh that admitted it. A row is never deleted, so a ticker that left the universe
still names its company.

A ticker with no row stands alone: it is its own main ticker, has no linked ticker and no company
id. It gets a row when a fetch first stores a usable profile for it (``place``), or at the first
write that names it (``ensure_company``). A ticker with a row that is neither its company's main
ticker nor linked is hidden: it has no row on the Screen.

``place`` puts a ticker by the CIK of its profile:

1. a ticker on file keeps its company, whatever its CIK reads now, and takes the CIK its profile
   gives. A profile that gives no CIK (FMP's error object, a field FMP leaves out) says nothing
   about the company, and the CIK on file stays: the design's "the row's ``cik`` is updated" is
   read as updated to the CIK the profile gives. Migration 014 reads a ticker's CIK the same
   way, from its newest usable profile that gives one;
2. a new ticker whose CIK a row holds joins that company, neither main nor linked until a full
   refresh rules so; where two companies hold the CIK, it joins the older, the lower id;
3. any other new ticker, its CIK one no row holds or none, gets a new company id and is its main
   ticker.

``rule_classes`` writes a full refresh's ruling: each company's main ticker and its linked ones.

Each write is one transaction that takes the write lock before it reads, so two connections that
place two tickers of one CIK at once make one company. It joins the caller's transaction when
there is one, and then the lock is the caller's to have taken: the caller's transaction began
immediate (``transaction(conn, immediate=True)``) or wrote before it read anything. A deferred
transaction that read first holds no write lock, and its first write is refused at once,
"database is locked", where another connection committed since that read: SQLite does not wait
in that case. ``fetch._store`` places a ticker after the profile's insert; the record writes
(``store.ledger``, ``store.overrides``, ``store.research`` and the others of spec 5.7) take the
company inside a transaction they begin immediate, and the web routes that call them begin
theirs immediate.
"""

import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from fairband.store._codec import inserted_id
from fairband.store.db import transaction


@dataclass(frozen=True)
class TickerRow:
    symbol: str
    company_id: int
    cik: str | None
    main: bool
    linked: bool
    first_refresh_id: int | None
    last_refresh_id: int | None


def ticker_row(conn: sqlite3.Connection, symbol: str) -> TickerRow | None:
    """The ticker's row, or ``None`` when it has none."""
    row = conn.execute("SELECT * FROM tickers WHERE symbol = ?", (symbol,)).fetchone()
    return None if row is None else _ticker_row(row)


def company_id_of(conn: sqlite3.Connection, symbol: str) -> int | None:
    """The ticker's company id, or ``None`` when it has no row. A read: it makes no row."""
    row = ticker_row(conn, symbol)
    return None if row is None else row.company_id


def ensure_company(conn: sqlite3.Connection, symbol: str) -> int:
    """The ticker's company id. A ticker with no row gets one first: a new company id, no CIK,
    its company's main ticker."""
    with transaction(conn, immediate=True):
        row = ticker_row(conn, symbol)
        if row is not None:
            return row.company_id
        company_id = _new_company(conn)
        _insert(conn, symbol, company_id, None, main=True)
    return company_id


def main_ticker(conn: sqlite3.Connection, symbol: str) -> str:
    """The main ticker of the ticker's company; the ticker itself when it has no row."""
    row = conn.execute(
        "SELECT m.symbol FROM tickers t JOIN tickers m ON m.company_id = t.company_id AND m.main"
        " WHERE t.symbol = ?",
        (symbol,),
    ).fetchone()
    return symbol if row is None else str(row["symbol"])


def linked_tickers(conn: sqlite3.Connection, symbol: str) -> list[str]:
    """The linked tickers of the ticker's company, in symbol order; none when it has no row."""
    rows = conn.execute(
        "SELECT l.symbol FROM tickers t JOIN tickers l ON l.company_id = t.company_id AND l.linked"
        " WHERE t.symbol = ? ORDER BY l.symbol",
        (symbol,),
    )
    return [str(row["symbol"]) for row in rows]


def company_tickers(conn: sqlite3.Connection, company_id: int) -> list[TickerRow]:
    """Every row of the company, a hidden ticker's among them: the main ticker first, then the
    others in symbol order."""
    rows = conn.execute(
        "SELECT * FROM tickers WHERE company_id = ? ORDER BY main DESC, symbol", (company_id,)
    )
    return [_ticker_row(row) for row in rows]


def hidden_tickers(conn: sqlite3.Connection) -> set[str]:
    """The tickers with a row that are neither their company's main ticker nor linked."""
    rows = conn.execute("SELECT symbol FROM tickers WHERE NOT main AND NOT linked")
    return {str(row["symbol"]) for row in rows}


def same_company(conn: sqlite3.Connection, one: str, other: str) -> bool:
    """Whether two tickers are one company: the same text, or two rows with one company id."""
    if one == other:
        return True
    first, second = company_id_of(conn, one), company_id_of(conn, other)
    return first is not None and first == second


def place(conn: sqlite3.Connection, symbol: str, cik: str | None) -> TickerRow:
    """Put the ticker in its company by the CIK of its stored profile, by rules 1 to 3 of the
    module's docstring, and return its row. ``cik`` is ``None`` when the profile gives none."""
    with transaction(conn, immediate=True):
        if ticker_row(conn, symbol) is not None:
            # Rule 1: a ticker on file keeps its company and takes the CIK given; with none
            # given, the CIK on file stays.
            if cik is not None:
                conn.execute("UPDATE tickers SET cik = ? WHERE symbol = ?", (cik, symbol))
        else:
            joined = None if cik is None else _company_of_cik(conn, cik)
            if joined is not None:
                # Rule 2: a new ticker of a CIK on file joins its company, hidden.
                _insert(conn, symbol, joined, cik, main=False)
            else:
                # Rule 3: any other new ticker is a company of its own and its main ticker.
                _insert(conn, symbol, _new_company(conn), cik, main=True)
        row = ticker_row(conn, symbol)
    if row is None:
        raise RuntimeError(f"{symbol} has no row after it was placed")
    return row


def rule_classes(
    conn: sqlite3.Connection, rulings: Mapping[int, tuple[str, Sequence[str]]], refresh_id: int
) -> None:
    """Write a full refresh's ruling, by company id: its main ticker and its linked tickers.

    Every row of the table loses its link first, so a ticker the ruling does not link is not
    linked. Then each company ruled has its main ticker and its linked ones, and these take
    ``refresh_id`` as their newest full refresh and as their first where they have none. A
    company the ruling does not name keeps its main ticker. Raises ``ValueError`` when a ruling
    names a ticker that is not a row of its company, and the transaction rolls back.
    """
    with transaction(conn, immediate=True):
        conn.execute("UPDATE tickers SET linked = 0 WHERE linked")
        for company_id, (main, linked) in rulings.items():
            conn.execute("UPDATE tickers SET main = 0 WHERE company_id = ? AND main", (company_id,))
            _rule(conn, company_id, main, "main", refresh_id)
            for symbol in linked:
                _rule(conn, company_id, symbol, "linked", refresh_id)


def _rule(
    conn: sqlite3.Connection,
    company_id: int,
    symbol: str,
    mark: Literal["main", "linked"],
    refresh_id: int,
) -> None:
    """Set ``mark``, ``main`` or ``linked``, on the company's ticker and date it to the
    refresh."""
    cursor = conn.execute(
        f"UPDATE tickers SET {mark} = 1, last_refresh_id = ?,"
        " first_refresh_id = COALESCE(first_refresh_id, ?)"
        " WHERE symbol = ? AND company_id = ?",
        (refresh_id, refresh_id, symbol, company_id),
    )
    if cursor.rowcount != 1:
        raise ValueError(f"{symbol} is not a ticker of company {company_id}")


def _company_of_cik(conn: sqlite3.Connection, cik: str) -> int | None:
    """The company of a row that holds the CIK, the older where two companies hold it."""
    row = conn.execute("SELECT MIN(company_id) FROM tickers WHERE cik = ?", (cik,)).fetchone()
    return None if row[0] is None else int(row[0])


def _new_company(conn: sqlite3.Connection) -> int:
    return inserted_id(conn.execute("INSERT INTO company_ids DEFAULT VALUES"))


def _insert(
    conn: sqlite3.Connection, symbol: str, company_id: int, cik: str | None, *, main: bool
) -> None:
    conn.execute(
        "INSERT INTO tickers (symbol, company_id, cik, main) VALUES (?, ?, ?, ?)",
        (symbol, company_id, cik, main),
    )


def _ticker_row(row: sqlite3.Row) -> TickerRow:
    return TickerRow(
        symbol=row["symbol"],
        company_id=row["company_id"],
        cik=row["cik"],
        main=bool(row["main"]),
        linked=bool(row["linked"]),
        first_refresh_id=row["first_refresh_id"],
        last_refresh_id=row["last_refresh_id"],
    )
