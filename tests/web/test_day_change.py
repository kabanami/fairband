"""The record's day's change (spec 2026-11-27 automatic refresh, 4.6 point 4): each company's newest
stored quote, its price and its change since the previous close, found through the company's
``quote`` observations and read from the answer they cite: a full or scoped refresh's ``quote``
answer, stored under the company's symbol, or a price refresh's ``batch-quote`` answer, stored
under none. The store is a migrated database holding synthetic answers, made as the store's vendor
tests make theirs."""

import json
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from fairband.schedule.prices import Quote
from fairband.store.db import connect, migrate
from fairband.store.observations import insert_observations
from fairband.store.vendor import record_response
from fairband.vendors.normalize_fmp import quote_observations
from fairband.web.day_change import record_quotes

T0 = datetime(2026, 11, 24, 21, 30, tzinfo=UTC)
LATER = T0 + timedelta(days=1)
PAYLOAD_READ = "SELECT payload FROM vendor_responses WHERE id = "


@pytest.fixture
def conn(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(connect(tmp_path / "f.db")) as conn:
        migrate(conn)
        yield conn


def _row(symbol: str, price: float | None, change: float | None) -> dict[str, Any]:
    """A quote row as FMP answers it, ``symbol`` in FMP's form."""
    return {"symbol": symbol, "price": price, "change": change, "marketCap": 9e9}


def _quote(
    conn: sqlite3.Connection, symbols: Sequence[str], rows: list[dict[str, Any]], at: datetime
) -> int:
    """``rows`` stored as a refresh stores a quote of ``symbols``, with each one's observations:
    one symbol's as a full or scoped refresh stores its ``quote`` answer, under the symbol;
    several as a price refresh stores a ``batch-quote`` answer, under none. The answer's id."""
    if len(symbols) == 1:
        endpoint, params, symbol = "quote", {"symbol": symbols[0]}, symbols[0]
    else:
        endpoint, params, symbol = "batch-quote", {"symbols": ",".join(symbols)}, None
    found = record_response(conn, "fmp", endpoint, params, symbol, 200, json.dumps(rows), None, at)
    insert_observations(
        conn, [row for s in symbols for row in quote_observations(rows, s, found, at, at)]
    )
    return found


def test_the_newest_stored_quote_gives_the_price_and_the_change(
    conn: sqlite3.Connection,
) -> None:
    """ACME's own quote, then a price refresh's batch that holds it: the batch is the newer, and
    a company with no quote stored has none."""
    _quote(conn, ["ACME"], [_row("ACME", 47.5, -0.5)], T0)
    _quote(conn, ["ACME", "OTHR"], [_row("ACME", 48.0, 0.24), _row("OTHR", 10.0, 0.1)], LATER)
    assert record_quotes(conn, ["ACME", "NONE"]) == {"ACME": Quote(48.0, 0.24)}


def test_a_symbol_fmp_writes_its_own_way_finds_its_row(conn: sqlite3.Connection) -> None:
    """BRK.B's row of a batch is FMP's ``BRK-B``; its quote is held under the symbol asked."""
    _quote(conn, ["ACME", "BRK.B"], [_row("ACME", 48.0, 0.24), _row("BRK-B", 480.0, -2.4)], T0)
    assert record_quotes(conn, ["BRK.B"]) == {"BRK.B": Quote(480.0, -2.4)}


def test_a_row_with_no_price_or_no_change_gives_no_quote(conn: sqlite3.Connection) -> None:
    rows = [_row("ACME", None, 0.24), _row("OTHR", 10.0, None), _row("THRD", 12, 1)]
    _quote(conn, ["ACME", "OTHR", "THRD"], rows, T0)
    found = record_quotes(conn, ["ACME", "OTHR", "THRD"])
    assert found == {"THRD": Quote(12.0, 1.0)}
    assert isinstance(found["THRD"].price, float) and isinstance(found["THRD"].change, float)


def test_each_answer_s_payload_is_read_once(conn: sqlite3.Connection) -> None:
    """Two companies of one batch and a third company's own quote: two payloads read, one an
    answer, however many companies each holds."""
    _quote(conn, ["ACME", "OTHR"], [_row("ACME", 48.0, 0.24), _row("OTHR", 10.0, 0.1)], T0)
    _quote(conn, ["THRD"], [_row("THRD", 12.0, 1.0)], T0)
    statements: list[str] = []
    conn.set_trace_callback(statements.append)
    found = record_quotes(conn, ["ACME", "OTHR", "THRD"])
    conn.set_trace_callback(None)
    assert set(found) == {"ACME", "OTHR", "THRD"}
    assert len([s for s in statements if s.startswith(PAYLOAD_READ)]) == 2
