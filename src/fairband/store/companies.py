"""The universe: one row per admitted or excluded listing per refresh that built the universe.

A full refresh writes the whole universe under its own ``refresh_id``. The latest universe's
admitted companies are the eligible rows of the greatest ``refresh_id`` that has one, so a refresh
whose screener admitted nobody (it records only excluded listings, and fails) never empties the
screen; its rows, excluded ones among them, are those of the greatest ``refresh_id`` present.
``market_cap`` is decimal text.

The admitted companies leave out the hidden tickers (spec 2026-12-02 share classes, 5.6): a
ticker with a row in ``tickers`` that is neither its company's main ticker nor linked has no row
on the Screen. A ticker with no row in ``tickers`` stands alone and stays (``store.tickers``).

``valued_by`` names the method that values the company, ``mechanical`` or none (spec 2026-12-30
listed-only companies, 5.2). An admitted row that names none is listed only; an excluded row
names none and is not. Migration 019 names ``mechanical`` on every row admitted before it.
``is_listed_only`` answers it for a company, by its main ticker's latest row: the one test the
value stage, a failed fetch and the price refresh read (spec 2026-12-30 listed-only companies,
5.5 and 5.7).
"""

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from fairband.engine.types import MECHANICAL
from fairband.store._codec import dump_decimal, dump_stamp, load_decimal, load_stamp
from fairband.store.db import transaction
from fairband.store.tickers import main_ticker

# The latest universe's admitted rows: the eligible ones of the newest refresh that admitted any.
_ADMITTED = "c.eligible AND c.refresh_id = (SELECT MAX(refresh_id) FROM companies WHERE eligible)"


@dataclass(frozen=True)
class CompanyRow:
    symbol: str
    refresh_id: int
    name: str | None
    exchange: str | None
    sector: str | None
    industry: str | None
    country: str | None
    currency: str | None
    is_adr: bool
    cap_band: str | None
    market_cap: Decimal | None
    eligible: bool
    exclusion_reason: str | None
    observed_at: datetime
    valued_by: str | None = MECHANICAL

    @property
    def listed_only(self) -> bool:
        """Whether the company is admitted and no method values it (spec 2026-12-30 listed-only
        companies, 3)."""
        return self.eligible and self.valued_by is None


def insert_companies(conn: sqlite3.Connection, rows: Sequence[CompanyRow]) -> None:
    """Append the rows in one transaction."""
    stored = [
        (
            r.symbol,
            r.refresh_id,
            r.name,
            r.exchange,
            r.sector,
            r.industry,
            r.country,
            r.currency,
            r.is_adr,
            r.cap_band,
            dump_decimal(r.market_cap),
            r.eligible,
            r.exclusion_reason,
            dump_stamp(r.observed_at),
            r.valued_by,
        )
        for r in rows
    ]
    with transaction(conn):
        conn.executemany(
            "INSERT INTO companies (symbol, refresh_id, name, exchange, sector, industry, country,"
            " currency, is_adr, cap_band, market_cap, eligible, exclusion_reason, observed_at,"
            " valued_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            stored,
        )


def latest_companies(
    conn: sqlite3.Connection,
    eligible_only: bool = True,
    mains_only: bool = False,
    mechanical_only: bool = False,
) -> list[CompanyRow]:
    """The latest universe, ordered by symbol: the admitted listings of the newest refresh that
    admitted any, less the hidden tickers, or, with ``eligible_only`` false, every row of the
    newest refresh with a row. ``mains_only`` leaves out every ticker that is not its company's
    main ticker, a linked one among them, so each company counts once. A ticker with no row in
    ``tickers`` stays in both. ``mechanical_only`` keeps the rows that name the mechanical method
    alone, so it leaves out a listed-only row and, without ``eligible_only``, an excluded one
    (spec 2026-12-30 listed-only companies, 5.3)."""
    if eligible_only:
        where = _ADMITTED
    else:
        where = "c.refresh_id = (SELECT MAX(refresh_id) FROM companies)"
    if mains_only:
        where += " AND (t.symbol IS NULL OR t.main)"
    elif eligible_only:
        where += " AND (t.symbol IS NULL OR t.main OR t.linked)"
    if mechanical_only:
        where += f" AND c.valued_by = '{MECHANICAL}'"
    rows = conn.execute(
        f"SELECT c.* FROM companies c LEFT JOIN tickers t ON t.symbol = c.symbol WHERE {where}"
        " ORDER BY c.symbol"
    )
    return [_company(r) for r in rows]


def shown_tickers(conn: sqlite3.Connection, symbols: Sequence[str]) -> set[str]:
    """The tickers among ``symbols`` that have a row on the Screen (spec 2026-12-02 share
    classes, 5.10): those ``latest_companies`` lists, the latest universe's admitted listings less
    the hidden tickers, read for these alone so a company's read does not load the universe; none
    before any universe."""
    if not symbols:
        return set()
    marks = ", ".join("?" for _ in symbols)
    rows = conn.execute(
        "SELECT c.symbol FROM companies c LEFT JOIN tickers t ON t.symbol = c.symbol"
        f" WHERE {_ADMITTED} AND (t.symbol IS NULL OR t.main OR t.linked)"
        f" AND c.symbol IN ({marks})",
        list(symbols),
    )
    return {str(row["symbol"]) for row in rows}


def latest_company(conn: sqlite3.Connection, symbol: str) -> CompanyRow | None:
    """The symbol's row from the newest refresh that listed it."""
    row = conn.execute(
        "SELECT * FROM companies WHERE symbol = ? ORDER BY refresh_id DESC LIMIT 1", (symbol,)
    ).fetchone()
    return None if row is None else _company(row)


def is_listed_only(conn: sqlite3.Connection, symbol: str) -> bool:
    """Whether the ticker's company is listed only (spec 2026-12-30 listed-only companies, 5.5 and
    5.7): the latest universe row of its main ticker (``tickers.main_ticker``) is admitted and
    names no method. The universe row decides, not a snapshot's refusal, so a listed-only company
    whose fetch failed is one too. A ticker with no row of the universe is not."""
    row = latest_company(conn, main_ticker(conn, symbol))
    return row is not None and row.listed_only


def _company(row: sqlite3.Row) -> CompanyRow:
    return CompanyRow(
        symbol=row["symbol"],
        refresh_id=row["refresh_id"],
        name=row["name"],
        exchange=row["exchange"],
        sector=row["sector"],
        industry=row["industry"],
        country=row["country"],
        currency=row["currency"],
        is_adr=bool(row["is_adr"]),
        cap_band=row["cap_band"],
        market_cap=load_decimal(row["market_cap"]),
        eligible=bool(row["eligible"]),
        exclusion_reason=row["exclusion_reason"],
        observed_at=load_stamp(row["observed_at"]),
        valued_by=row["valued_by"],
    )
