"""AAPL.B, a second ticker of AAPL's company, on the web tests' database (``support.web_app``),
which the web tests of share classes and the MCP tests share: placed under AAPL's CIK, admitted by
the universe of the full refresh and linked by its ruling, with a stored quote at $135.00 and
closes of its own, and its copy of AAPL's snapshot (``copies.copy_snapshot``); and the universe
deciles under the full refresh, which the routes value on (spec 2026-12-02 share classes, 5.10)."""

import json
import sqlite3
from datetime import UTC, datetime
from decimal import Decimal

from fairband.engine.types import ValuationResult
from fairband.policy import Policy
from fairband.refresh.copies import copy_snapshot
from fairband.store.companies import insert_companies
from fairband.store.observations import insert_observations
from fairband.store.refreshes import latest_refresh, save_deciles
from fairband.store.snapshots import latest_snapshot
from fairband.store.vendor import record_response
from fairband.vendors.normalize_fmp import quote_observations
from support.engine_companies import universe_deciles
from support.payloads import store_payloads
from support.pe_history import closes_payload
from support.tickers import link
from support.web import CREATED, TODAY, universe_row

CIK = "320193"  # the CIK the two tickers' profiles share
PRICE_B = 135.0  # AAPL.B's own quote; AAPL's snapshot is priced at $150.00
CLOSES_B = {"2026-10-28": 133.0, "2026-10-29": 134.0, "2026-10-30": PRICE_B}
QUOTED_AT = datetime(2026, 10, 30, 20, tzinfo=UTC)


def add_linked_ticker(
    conn: sqlite3.Connection, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Write AAPL.B into the web tests' database (module docstring); ``results`` are the
    snapshots' results that database was written with."""
    refresh = latest_refresh(conn)
    assert refresh is not None
    save_deciles(conn, refresh.id, universe_deciles(), CREATED)
    insert_companies(
        conn, [universe_row("AAPL.B", refresh.id, "Mature Growth Co", Decimal(150_000_000_000))]
    )
    link(conn, "AAPL", ["AAPL.B"], CIK, refresh.id)
    stamp = int(QUOTED_AT.timestamp())
    quote = [{"symbol": "AAPL-B", "price": PRICE_B, "change": 1.0, "timestamp": stamp}]
    text = json.dumps(quote)
    params = {"symbol": "AAPL.B"}
    found = record_response(conn, "fmp", "quote", params, "AAPL.B", 200, text, None, CREATED)
    insert_observations(conn, quote_observations(quote, "AAPL.B", found, CREATED, CREATED))
    closes = {"price-history": closes_payload("AAPL-B", CLOSES_B)}
    store_payloads(conn, "AAPL.B", closes, CREATED)
    snapshot = latest_snapshot(conn, "AAPL")
    assert snapshot is not None
    written = copy_snapshot(
        conn, results["AAPL"], snapshot.id, refresh.id, policy, TODAY, lambda: CREATED
    )
    assert set(written) == {"AAPL.B"}
