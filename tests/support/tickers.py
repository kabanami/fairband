"""A company of several tickers as a full refresh rules it (spec 2026-12-02 share classes, 5.1
and 5.4), for the tests that count a company once (5.9)."""

import sqlite3
from collections.abc import Sequence

from fairband.store.tickers import company_id_of, place, rule_classes


def link(
    conn: sqlite3.Connection, main: str, linked: Sequence[str], cik: str, refresh_id: int
) -> int:
    """Place ``main`` and each of ``linked`` in one company by the CIK ``cik``, then rule ``main``
    its main ticker and ``linked`` its linked tickers at the full refresh ``refresh_id``; the
    company's id."""
    for symbol in (main, *linked):
        place(conn, symbol, cik)
    company_id = company_id_of(conn, main)
    assert company_id is not None
    rule_classes(conn, {company_id: (main, list(linked))}, refresh_id)
    return company_id
