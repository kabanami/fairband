"""The results check's doubles (spec 2026-11-27 automatic refresh, 4.4): a stub of the two FMP
calls the check makes, a worker that writes its runs on record, the income statement answers a
refresh stores, a universe, and a work item claimed and then done. ``STORED`` is a company's stored
statement rows, which the rules' tests probe against too."""

import json
import sqlite3
from collections.abc import Callable, Sequence
from contextlib import closing
from datetime import date
from decimal import Decimal

from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.refresh.fetch import STATEMENT_QUARTERS, STATEMENT_YEARS
from fairband.store import inbox
from fairband.store.companies import insert_companies
from fairband.store.ledger import OWNER
from fairband.store.refreshes import Finished, create_refresh, finish_refresh
from fairband.store.vendor import record_response
from fairband.vendors.fmp import Period
from fairband.vendors.http import VendorError, VendorResponse
from support.live_prices import METHOD, POLICY, at
from support.web import universe_row

NOW = at("2026-12-01T15:00:00")  # 10:00 in New York, a Tuesday
# A company's income statement rows as a refresh stored them, newest first.
STORED = [
    {"date": "2026-09-30", "filingDate": "2026-10-30", "acceptedDate": "2026-10-30 16:05:00"},
    {"date": "2026-06-30", "filingDate": "2026-07-30", "acceptedDate": "2026-07-30 16:05:00"},
]


class Filings:
    """The FMP client's ``filings_with_financials`` and ``statement``. ``pages`` are the answers by
    page, an empty list past the last; ``statements`` the answers by symbol and period, an empty
    list where a test gives none. ``fail`` is raised by the method ``fail_on`` names
    (``"filings"`` or ``"statement"``) at each call, by ``statement`` for the symbol ``fail_for``
    alone where a test names one. ``asked`` keeps every call in order, as
    ``("filings", start, end, page)`` or ``("statement", symbol, kind, period, limit)``."""

    def __init__(self) -> None:
        self.pages: list[object] = []
        self.statements: dict[tuple[str, str], object] = {}
        self.fail: VendorError | None = None
        self.fail_on: str | None = None
        self.fail_for: str | None = None
        self.asked: list[tuple[object, ...]] = []

    def filings_with_financials(self, start: date, end: date, page: int) -> VendorResponse:
        self.asked.append(("filings", start, end, page))
        if self.fail is not None and self.fail_on == "filings":
            raise self.fail
        answer = self.pages[page] if page < len(self.pages) else []
        return VendorResponse(200, answer, "", "sec-filings-financials", NOW, 1)

    def statement(self, symbol: str, kind: str, period: str, limit: int) -> VendorResponse:
        self.asked.append(("statement", symbol, kind, period, limit))
        failing = self.fail_for is None or self.fail_for == symbol
        if self.fail is not None and self.fail_on == "statement" and failing:
            raise self.fail
        answer = self.statements.get((symbol, period), [])
        return VendorResponse(200, answer, "", "income-statement", NOW, 1)


class Worker:
    """A worker that writes each run it starts on record, ``running``, as the real one does, and
    keeps ``(kind, symbols, automatic)`` in ``started``; it raises ``fail`` where a test sets it.
    ``alive`` shapes ``status``."""

    def __init__(self, conn_factory: Callable[[], sqlite3.Connection]) -> None:
        self._conn_factory = conn_factory
        self.started: list[tuple[str, list[str] | None, bool]] = []
        self.alive = False
        self.fail: Exception | None = None

    def start(
        self, kind: str, symbols: Sequence[str] | None = None, *, automatic: bool = False
    ) -> int:
        if self.fail is not None:
            raise self.fail
        with closing(self._conn_factory()) as conn:
            refresh_id = create_refresh(
                conn, kind, symbols, POLICY, METHOD, NOW, EMPTY_SETTINGS_HASH
            )
        self.started.append((kind, None if symbols is None else list(symbols), automatic))
        return refresh_id

    def status(self) -> object | None:
        return object() if self.alive else None


def add_universe(
    conn: sqlite3.Connection, symbols: Sequence[str], status: Finished = "done"
) -> None:
    """``symbols`` as the latest universe, written by a full refresh that ended ``status``, at
    ``NOW``."""
    refresh_id = create_refresh(conn, "full", None, POLICY, METHOD, NOW, EMPTY_SETTINGS_HASH)
    cap = Decimal(5_000_000_000)
    insert_companies(conn, [universe_row(symbol, refresh_id, symbol, cap) for symbol in symbols])
    finish_refresh(conn, refresh_id, status, NOW)


def store_statement(conn: sqlite3.Connection, symbol: str, period: Period, rows: object) -> None:
    """``rows``, FMP's answer, stored as a refresh stores ``symbol``'s income statement of
    ``period``: under the fetch's own endpoint and params (``fetch._calls``)."""
    limit = STATEMENT_QUARTERS if period == "quarter" else STATEMENT_YEARS
    params = {"symbol": symbol, "period": period, "limit": str(limit)}
    payload = json.dumps(rows)
    record_response(conn, "fmp", f"income-{period}", params, symbol, 200, payload, None, NOW)


def claim_item(conn: sqlite3.Connection, symbol: str) -> int:
    """A work item for ``symbol`` posted by the owner and claimed by an agent; its id."""
    item = inbox.post_item(conn, symbol, "valuation review", "", None, "owner", OWNER, NOW)
    inbox.claim_item(conn, item, "an-agent-model", NOW)
    return item


def finish_item(conn: sqlite3.Connection, item: int) -> None:
    """The claimed ``item`` done, with a report the store need not hold."""
    inbox.complete_item(conn, item, 1, NOW)
