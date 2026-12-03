"""The results check (spec 2026-11-27 automatic refresh, 4.4): between two full refreshes, the
companies of the universe with new results, found in FMP's list of filings and confirmed by a probe
of their statements. ``ResultsCheck`` runs it; the check's rules, which call nothing and read no
clock, are the functions beside it.

The check is due once a ``full`` run that ended ``done`` is on record, and then when no check is
or ``CHECK_EVERY`` (60 minutes) passed since the last one ended (``ResultsCheck.due``): before
that the store holds no statement and no deciles, so after a first pull cancelled or failed past
its universe every company with a filing would be confirmed and refreshed to a refusal. A first
check asks FMP's ``sec-filings-financials`` for New York's dates from ``DAYS_BACK`` (7) days back
to today; a later one from the day before the day the last check ended, 7 days back at most
(``window``). FMP lists a filing up to an hour after the SEC accepts it. As measured, a query whose
last day was 6 November held rows accepted until 21:31 on that day, and one day's rows all carried
that day as their ``filingDate``; whether ``from`` and ``to`` are read against the acceptance or
the filing date was not separated. So the day before holds a filing accepted late in the evening
and listed after midnight, and those a check after midnight missed when its call failed. It asks
in pages of ``PAGE_ROWS`` (1,000) rows from page 0 until a page holds fewer or is no list,
``MAX_PAGES`` (40) at most. Each row names a symbol in FMP's form (``BRK-B``, which the store
holds as ``BRK.B``), a form and ``acceptedDate``, the time the SEC accepted the filing on New
York's clock, ``YYYY-MM-DD HH:MM:SS``, whose text order is its time order. A row is the filing of
the company of its symbol, where a row of the company table or the latest universe holds the
symbol, else of the company that holds the row's ``cik`` (spec 2026-12-02 share classes, 5.9). A
company of the latest universe whose newest filing was accepted later than the newest one already
handled for it is a candidate, with that filing, written under its main ticker
(``new_candidates``): a filing under two tickers of one company makes one candidate, and a filing
asked again makes no candidate again. A row of no company of the universe, or with no form or no
such time, is passed over.

A filing is not yet a statement: FMP builds the statements from it within a day and writes the
period again when the 10-Q follows. So the check probes a candidate with the newest
``PROBE_ROWS`` (2) rows of its quarterly and of its annual income statement, two calls. A probe
confirms the candidate where it holds a period the store does not hold, or a held period with a
later filing date or accepted date than the stored row's (``confirms``), the stored rows being those
of the newest answer a refresh stored (``stored_rows``). A check probes ``PROBES_A_CHECK`` (150)
companies at most, the longest waiting first; the others wait for the next check. Every candidate
is probed once at least: one not confirmed is dropped once it was probed and ``DROP_AFTER`` (72
hours) passed since the SEC accepted its filing (``past_drop``), and the next full refresh covers
it.

The check ends by starting one scoped refresh of the confirmed companies, but those with a claimed
work item, under any of their tickers: a refresh with new data makes an agent's report on the
older data fail at its submit, so such a company stays confirmed and out of the refresh until its
item is done, declined or dropped. The probes and the refresh name a company by its main ticker,
and the refresh values it there and copies the value to each linked ticker.
The checks and the candidates are stored (``fairband.store.results``), so a restart loses none.

**A run** (``ResultsCheck.run``), in order: it settles the confirmed rows by how their refresh
ended, so a failed one sends its companies again; reads the pages, asking ``stopped`` before each
and ending the reading on a yes; adds the candidates of the rows read; probes, a company once,
asking ``stopped`` before each and ending the probes on a yes; drops the probed rows past their
drop; and starts the scoped refresh as the scheduler's own (``automatic``). It asks ``stopped``
once more before the start: once it has answered yes, no refresh starts, as the scheduler starts
no run after its stop or with the switch off, and the confirmed rows stay confirmed for the next
check; the check is still recorded. The scheduler's ``stopped`` answers yes as the server stops,
which closes the client under the check, and once the switch ``automatic`` is off
(``Scheduler``). It stores nothing but its own two tables: no vendor answer and no fact. It opens
a connection for each step and closes it after, so none is held across a vendor call. A
``VendorError`` ends the reading of the pages. On a probe, one that is not tied to one
company ends the probes: it has no status (a timeout, a transport fault) or is a 401, a 403 or a
429, and would meet every company after it. Any other is the company's own: the company is probed
and not confirmed, and the probes go on, so one company that keeps failing holds back no other
and is dropped as any other is. A ``RefreshRunning`` or a ``ValueError`` from the start leaves the
companies confirmed with no refresh, for the next check. In each case the steps after it run on
what the store holds, the row of the check names the first fault's class alone, since its words
could carry a key, and ``run`` raises none of these. An answer that is no list, a row that is no
object, and a date that is no text raise nothing either. A run records one row at its end and
answers the id of the refresh it started, or ``None``; it logs one line where it started one, with
the refresh's id and the number of companies.
"""

import json
import logging
import sqlite3
from collections.abc import Callable, Collection, Mapping, Sequence
from contextlib import closing
from datetime import UTC, date, datetime, timedelta
from types import MappingProxyType
from typing import Any, TypeIs

from fairband.refresh.fetch import STATEMENT_QUARTERS, STATEMENT_YEARS
from fairband.refresh.worker import RefreshWorker
from fairband.schedule.session import NEW_YORK
from fairband.store.companies import latest_companies
from fairband.store.inbox import work_items
from fairband.store.refreshes import RefreshRunning, latest_full_refresh
from fairband.store.results import (
    Candidate,
    CheckRow,
    add_candidates,
    candidates,
    drop,
    last_check,
    mark_probed,
    newest_accepted,
    record_check,
    set_refresh,
    settle_refreshes,
)
from fairband.store.tickers import main_ticker, main_tickers, main_tickers_of_ciks
from fairband.store.vendor import latest_response, response_payload
from fairband.vendors.fmp import FILINGS_FINANCIALS_LIMIT, Fmp, Period, to_fmp_symbol
from fairband.vendors.http import VendorError
from fairband.vendors.normalize_fmp_observations import cik_text

logger = logging.getLogger("fairband.schedule")

# The rows of a full page, as ``Fmp.filings_with_financials`` asks for them; a page with fewer is
# the last.
PAGE_ROWS = FILINGS_FINANCIALS_LIMIT
# The pages a check reads at most, 40,000 rows; one day of the November season held about 2,500.
MAX_PAGES = 40
# A check asks FMP at most this many days back from New York's today.
DAYS_BACK = 7
# A check is due this long after the last one ended.
CHECK_EVERY = timedelta(minutes=60)
# A probed candidate not confirmed is dropped this long after the SEC accepted its filing.
DROP_AFTER = timedelta(hours=72)
# The newest rows of each income statement, quarterly and annual, that a probe asks for.
PROBE_ROWS = 2
# The companies a check probes at most.
PROBES_A_CHECK = 150

# FMP's ``acceptedDate``: New York's clock.
_ACCEPTED = "%Y-%m-%d %H:%M:%S"
# The statuses of a probe's fault that is not tied to one company, which would meet every company
# after it: a bad or revoked key, a forbidden account, too many requests. A fault with no status
# (a timeout, a transport fault) is one too.
_ENDS_PROBES = frozenset({401, 403, 429})
# No ticker on file and no CIK: every symbol of the universe is its own company.
_NONE: Mapping[str, str] = MappingProxyType({})


def window(last: CheckRow | None, now: datetime) -> tuple[date, date]:
    """New York's first and last dates the check at ``now`` asks FMP for: from the day before the
    day the ``last`` check ended, or ``DAYS_BACK`` days back where there is none or that day is
    earlier, to today."""
    today = now.astimezone(NEW_YORK).date()
    earliest = today - timedelta(days=DAYS_BACK)
    if last is None:
        return earliest, today
    day_before = last.finished_at.astimezone(NEW_YORK).date() - timedelta(days=1)
    return max(day_before, earliest), today


def new_candidates(
    rows: Sequence[object],
    universe: Collection[str],
    newest: Mapping[str, str],
    mains: Mapping[str, str] = _NONE,
    ciks: Mapping[str, str] = _NONE,
) -> list[tuple[str, str, str]]:
    """The candidates in FMP's ``rows``, ordered by symbol: for each company of ``universe``, the
    latest universe's main tickers, its newest filing accepted later than the newest already
    handled for any of its tickers (``newest``), as ``(main ticker, acceptedDate, formType)``. A
    row's company is that of its symbol, read in FMP's form: ``mains`` names the main ticker of
    each ticker with a row (``main_tickers``), and a symbol of ``universe`` with none is its own.
    A symbol neither names is read by the row's ``cik`` (``cik_text``), whose main ticker
    ``ciks`` names (``main_tickers_of_ciks``). So a filing under any ticker of a company, or under
    its CIK, makes one candidate, under its main ticker (spec 2026-12-02 share classes, 5.9). A
    row that is no object, whose company is not in ``universe``, or that has no form or no
    ``acceptedDate`` of the form ``YYYY-MM-DD HH:MM:SS``, is passed over."""
    by_fmp = {to_fmp_symbol(symbol): symbol for symbol in (*universe, *mains)}
    handled: dict[str, str] = {}
    for ticker, at in newest.items():
        main = mains.get(ticker, ticker)
        handled[main] = max(at, handled.get(main, at))
    found: dict[str, tuple[str, str]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        symbol = _company_of(row, by_fmp, mains, ciks)
        form, accepted = row.get("formType"), row.get("acceptedDate")
        if symbol is None or symbol not in universe:
            continue
        if not isinstance(form, str) or not form or not _accepted(accepted):
            continue
        last = handled.get(symbol)
        if last is not None and accepted <= last:
            continue
        if symbol not in found or accepted > found[symbol][0]:
            found[symbol] = (accepted, form)
    return [(symbol, *found[symbol]) for symbol in sorted(found)]


def _company_of(
    row: Mapping[str, Any],
    by_fmp: Mapping[str, str],
    mains: Mapping[str, str],
    ciks: Mapping[str, str],
) -> str | None:
    """The main ticker of the row's company: its symbol's, where ``by_fmp`` holds the symbol in
    FMP's form, else its ``cik``'s; ``None`` where neither names a company."""
    fmp_symbol = row.get("symbol")
    if isinstance(fmp_symbol, str) and fmp_symbol in by_fmp:
        symbol = by_fmp[fmp_symbol]
        return mains.get(symbol, symbol)
    cik = cik_text(row.get("cik"))
    return None if cik is None else ciks.get(cik)


def confirms(probe: object, stored: Sequence[Mapping[str, Any]]) -> bool:
    """Whether ``probe``, the newest rows of a statement as FMP answers them, shows results the
    store lacks over ``stored``, the rows of that statement it holds: a row whose ``date`` no
    stored row has, or whose ``filingDate`` or ``acceptedDate`` is later than that of the stored
    row of its ``date``, where both are text. An answer that is no list, and a row with no
    ``date``, confirm nothing; a stored row whose ``date`` is no text is passed over, as a probe
    row with none is."""
    if not isinstance(probe, list):
        return False
    held = {row["date"]: row for row in stored if isinstance(row.get("date"), str)}
    for row in probe:
        if not isinstance(row, dict) or not isinstance(row.get("date"), str):
            continue
        before = held.get(row["date"])
        if before is None:
            return True
        if _later(row, before, "filingDate") or _later(row, before, "acceptedDate"):
            return True
    return False


def past_drop(accepted_at: str, now: datetime) -> bool:
    """Whether ``now`` is ``DROP_AFTER`` or more after ``accepted_at``, a time of New York's clock
    of the form ``new_candidates`` keeps."""
    accepted = datetime.strptime(accepted_at, _ACCEPTED).replace(tzinfo=NEW_YORK)
    return now.astimezone(UTC) - accepted.astimezone(UTC) >= DROP_AFTER


def stored_rows(conn: sqlite3.Connection, symbol: str, period: Period) -> list[dict[str, Any]]:
    """The rows of the newest income statement of ``period`` the store holds for ``symbol``, as a
    refresh stored FMP's answer: under the endpoint ``income-quarter`` or ``income-annual`` and the
    fetch's own params. The rows that are objects alone; an empty list where the store holds no
    such answer, or its payload does not parse or is no list."""
    limit = STATEMENT_QUARTERS if period == "quarter" else STATEMENT_YEARS
    params = {"symbol": symbol, "period": period, "limit": str(limit)}
    response = latest_response(conn, "fmp", f"income-{period}", symbol, params)
    text = None if response is None else response_payload(conn, response.id)
    if text is None:
        return []
    try:
        payload = json.loads(text)
    except ValueError:
        return []
    if not isinstance(payload, list):
        return []
    return [row for row in payload if isinstance(row, dict)]


class ResultsCheck:
    """The results check (see the module docstring): it reads ``fmp``, starts its refresh on
    ``worker``, so the one-at-a-time rule holds, opens its connections with ``conn_factory`` and
    reads the time from ``clock``."""

    def __init__(
        self,
        fmp: Fmp,
        worker: RefreshWorker,
        conn_factory: Callable[[], sqlite3.Connection],
        clock: Callable[[], datetime],
    ) -> None:
        self._fmp = fmp
        self._worker = worker
        self._conn_factory = conn_factory
        self._clock = clock

    def due(self, now: datetime) -> bool:
        """Whether a check is due at ``now``: a ``full`` run that ended ``done`` is on record, and
        either no check is or ``now`` is ``CHECK_EVERY`` or more after the last one's end."""
        with closing(self._conn_factory()) as conn:
            if latest_full_refresh(conn) is None:
                return False
            last = last_check(conn)
        return last is None or now - last.finished_at >= CHECK_EVERY

    def run(self, stopped: Callable[[], bool] = lambda: False) -> int | None:
        """Run the check, its steps in the module docstring's order, and record it: the id of
        the scoped refresh it started, or ``None``. It raises no ``VendorError``,
        ``RefreshRunning`` or ``ValueError``. A ``VendorError`` ends the reading of the pages; on
        a probe, one with no status or of 401, 403 or 429 ends the probes, and any other makes
        its company probed and not confirmed and the probes go on. The row's ``error`` names
        the first fault's class."""
        now = self._clock()
        with closing(self._conn_factory()) as conn:
            settle_refreshes(conn)
            last = last_check(conn)
        asked_from, asked_to = window(last, now)
        rows, error = self._filings(asked_from, asked_to, stopped)
        with closing(self._conn_factory()) as conn:
            universe = {company.symbol for company in latest_companies(conn, mains_only=True)}
            newest, mains, ciks = (
                newest_accepted(conn),
                main_tickers(conn),
                main_tickers_of_ciks(conn),
            )
            add_candidates(conn, new_candidates(rows, universe, newest, mains, ciks), now)
        probed, confirmed, fault = self._probe(now, stopped)
        with closing(self._conn_factory()) as conn:
            drop(conn, _past_drop(candidates(conn, "waiting"), now))
        # A stop starts no refresh: the confirmed rows wait for the next check.
        refresh_id, refusal = (None, None) if stopped() else self._start()
        check = CheckRow(
            id=0,  # not read: the store gives the row its id
            started_at=now,
            finished_at=self._clock(),
            asked_from=asked_from,
            asked_to=asked_to,
            filings=len(rows),
            probed=probed,
            confirmed=confirmed,
            refresh_id=refresh_id,
            error=error or fault or refusal,
        )
        with closing(self._conn_factory()) as conn:
            record_check(conn, check)
        return refresh_id

    def _filings(
        self, start: date, end: date, stopped: Callable[[], bool]
    ) -> tuple[list[object], str | None]:
        """FMP's rows of the filings from ``start`` to ``end``, read from page 0 until a page
        holds fewer than ``PAGE_ROWS``, ``MAX_PAGES`` at most; an answer that is no list ends the
        reading, and so does a yes from ``stopped``, asked before each page. A ``VendorError``
        ends it too: the rows read before it, and its class."""
        rows: list[object] = []
        for page in range(MAX_PAGES):
            if stopped():
                break
            try:
                answer = self._fmp.filings_with_financials(start, end, page).json
            except VendorError as exc:
                return rows, type(exc).__name__
            if not isinstance(answer, list):
                break
            rows.extend(answer)
            if len(answer) < PAGE_ROWS:
                break
        return rows, None

    def _probe(self, now: datetime, stopped: Callable[[], bool]) -> tuple[int, int, str | None]:
        """Probe the companies of the ``waiting`` rows in their stored order, ``PROBES_A_CHECK``
        at most, a company once, and write each probe at ``now``: the companies probed, those
        confirmed, and the class of the first ``VendorError``, if one came. A fault not tied to
        one company (``_ENDS_PROBES``) ends the probes; any other is the company's own, which is
        probed and not confirmed. A yes from ``stopped``, asked before each company, ends them."""
        with closing(self._conn_factory()) as conn:
            waiting = candidates(conn, "waiting")
        symbols = list(dict.fromkeys(row.symbol for row in waiting))[:PROBES_A_CHECK]
        probed = confirmed = 0
        fault: str | None = None
        for symbol in symbols:
            if stopped():
                break
            new = False
            try:
                quarter = self._fmp.statement(symbol, "income", "quarter", PROBE_ROWS).json
                annual = self._fmp.statement(symbol, "income", "annual", PROBE_ROWS).json
            except VendorError as exc:
                fault = fault or type(exc).__name__
                if exc.status is None or exc.status in _ENDS_PROBES:
                    break
                with closing(self._conn_factory()) as conn:  # the company's own fault
                    mark_probed(conn, symbol, now, False)
            else:
                with closing(self._conn_factory()) as conn:
                    new = confirms(quarter, stored_rows(conn, symbol, "quarter")) or confirms(
                        annual, stored_rows(conn, symbol, "annual")
                    )
                    mark_probed(conn, symbol, now, new)
            probed += 1
            if new:
                confirmed += 1
        return probed, confirmed, fault

    def _start(self) -> tuple[int | None, str | None]:
        """Start one scoped refresh of the companies of the ``confirmed`` rows that hold no
        refresh, but those with a claimed work item, as the scheduler's own, and write its id to
        their rows: its id, or ``None`` with no such company or a refused start, and the
        refusal's class. A work item holds back its company whichever of its tickers the item
        or the row names, both read by their main ticker (spec 2026-12-02 share classes, 5.9)."""
        with closing(self._conn_factory()) as conn:
            claimed = {main_ticker(conn, item.symbol) for item in work_items(conn, "claimed")}
            free = {row.symbol for row in candidates(conn, "confirmed") if row.refresh_id is None}
            symbols = sorted(s for s in free if main_ticker(conn, s) not in claimed)
        if not symbols:
            return None, None
        try:
            refresh_id = self._worker.start("scoped", symbols, automatic=True)
        except (RefreshRunning, ValueError) as exc:
            return None, type(exc).__name__
        with closing(self._conn_factory()) as conn:
            set_refresh(conn, symbols, refresh_id)
        logger.info(
            "the results check started refresh %d (companies: %d)", refresh_id, len(symbols)
        )
        return refresh_id, None


def _past_drop(waiting: Sequence[Candidate], now: datetime) -> list[tuple[str, str]]:
    """The keys of the ``waiting`` rows that were probed and are past their drop at ``now``."""
    return [
        (row.symbol, row.accepted_at)
        for row in waiting
        if row.last_probed_at is not None and past_drop(row.accepted_at, now)
    ]


def _accepted(value: object) -> TypeIs[str]:
    """Whether ``value`` is a time of the form ``YYYY-MM-DD HH:MM:SS``, padded, whose text order is
    its time order."""
    if not isinstance(value, str):
        return False
    try:
        return datetime.strptime(value, _ACCEPTED).strftime(_ACCEPTED) == value
    except ValueError:
        return False


def _later(row: Mapping[str, Any], before: Mapping[str, Any], key: str) -> bool:
    """Whether ``row``'s ``key`` is later than ``before``'s, both text of one form."""
    new, old = row.get(key), before.get(key)
    return isinstance(new, str) and isinstance(old, str) and new > old
