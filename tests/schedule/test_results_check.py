"""The results check (spec 2026-11-27 automatic refresh, 4.4): when it is due, the pages of FMP's
list of filings it reads, the candidates it probes and in what order, the one scoped refresh of
the confirmed companies it starts and those it holds back, what it records, and that a vendor's
fault or a refused start ends a step and raises nothing. The store is a migrated database holding
the universe ``ACME``, ``BOLT``, ``BRK.B`` and each one's stored income statements; the client is
a stub, the worker a fake that writes its runs on record (``support.results``) and the clock one
the test moves, at 10:00 in New York on Tuesday 1 December 2026."""

import logging
import sqlite3
from collections.abc import Callable, Sequence
from datetime import date, timedelta
from typing import Any

import pytest
from support.live_prices import Clock, at
from support.results import (
    NOW,
    STORED,
    Filings,
    Worker,
    add_universe,
    claim_item,
    finish_item,
    store_statement,
)
from support.tickers import link

from fairband.refresh.copies import company_symbols
from fairband.schedule.results import PROBES_A_CHECK, ResultsCheck, stored_rows
from fairband.store.refreshes import Finished, RefreshRunning, finish_refresh
from fairband.store.results import candidates, last_check
from fairband.vendors.fmp import Period
from fairband.vendors.http import VendorError, VendorResponse

UNIVERSE = ["ACME", "BOLT", "BRK.B"]
FILED = [
    {"symbol": "ACME", "formType": "10-Q", "acceptedDate": "2026-12-01 07:00:00"},
    {"symbol": "BOLT", "formType": "8-K", "acceptedDate": "2026-12-01 07:30:00"},
]
NEW_QUARTER = [{"date": "2026-12-31", "filingDate": "2026-12-01"}]
# The tables a refresh writes FMP's answers and their facts to.
VENDOR_TABLES = ("vendor_responses", "facts", "observations")


@pytest.fixture
def clock() -> Clock:
    clock = Clock()
    clock.now = NOW
    return clock


@pytest.fixture
def fmp() -> Filings:
    return Filings()


@pytest.fixture
def worker(conn_factory: Callable[[], sqlite3.Connection]) -> Worker:
    return Worker(conn_factory)


def _check(
    fmp: Filings, worker: Worker, conn_factory: Callable[[], sqlite3.Connection], clock: Clock
) -> ResultsCheck:
    """A check over the stub and the fake worker, which stand in for ``Fmp`` and
    ``RefreshWorker``."""
    stub: Any = fmp
    fake: Any = worker
    return ResultsCheck(stub, fake, conn_factory, clock)


@pytest.fixture
def check(
    conn: sqlite3.Connection,
    fmp: Filings,
    worker: Worker,
    conn_factory: Callable[[], sqlite3.Connection],
    clock: Clock,
) -> ResultsCheck:
    add_universe(conn, UNIVERSE)
    periods: tuple[Period, ...] = ("quarter", "annual")
    for symbol in UNIVERSE:
        for period in periods:
            store_statement(conn, symbol, period, STORED)
    return _check(fmp, worker, conn_factory, clock)


SYMBOLS_200 = [f"S{n:03d}" for n in range(200)]


@pytest.fixture
def check_of_200(
    conn: sqlite3.Connection,
    fmp: Filings,
    worker: Worker,
    conn_factory: Callable[[], sqlite3.Connection],
    clock: Clock,
) -> ResultsCheck:
    """A check over a universe of 200 companies, each named on the one page FMP answers."""
    add_universe(conn, SYMBOLS_200)
    filing = {"formType": "10-Q", "acceptedDate": "2026-12-01 07:00:00"}
    fmp.pages = [[{"symbol": symbol} | filing for symbol in SYMBOLS_200]]
    return _check(fmp, worker, conn_factory, clock)


def _statements(fmp: Filings) -> list[tuple[object, ...]]:
    return [call for call in fmp.asked if call[0] == "statement"]


def _probed(fmp: Filings) -> list[object]:
    """The companies probed, in the order of their first statement call."""
    return list(dict.fromkeys(call[1] for call in _statements(fmp)))


def _count(conn: sqlite3.Connection, tables: Sequence[str]) -> list[int]:
    return [conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in tables]


def test_no_check_on_record_is_due_and_the_next_is_due_an_hour_after_its_end(
    check: ResultsCheck, clock: Clock
) -> None:
    assert check.due(clock.now) is True
    check.run()
    assert check.due(clock.now + timedelta(minutes=59)) is False
    assert check.due(clock.now + timedelta(minutes=60)) is True


@pytest.mark.parametrize("status", ["cancelled", "failed"])
def test_no_check_is_due_before_a_full_refresh_ended_done(
    conn: sqlite3.Connection,
    fmp: Filings,
    worker: Worker,
    conn_factory: Callable[[], sqlite3.Connection],
    clock: Clock,
    status: Finished,
) -> None:
    """A first pull cancelled or failed after its universe stage leaves a universe and no stored
    statement: every company with a filing would be confirmed and refreshed on no deciles. No
    check is due until a full refresh ends done."""
    add_universe(conn, UNIVERSE, status=status)
    check = _check(fmp, worker, conn_factory, clock)
    assert check.due(clock.now) is False
    add_universe(conn, UNIVERSE)
    assert check.due(clock.now) is True


def test_a_confirmed_company_is_refreshed_and_one_with_no_new_statement_is_not(
    check: ResultsCheck, fmp: Filings, worker: Worker, conn: sqlite3.Connection
) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    refresh_id = check.run()
    assert refresh_id is not None
    assert worker.started == [("scoped", ["ACME"], True)]
    assert [c.symbol for c in candidates(conn, "waiting")] == ["BOLT"]
    row = last_check(conn)
    assert row is not None
    assert (row.filings, row.probed, row.confirmed, row.error) == (2, 2, 1, None)
    assert row.refresh_id == refresh_id == candidates(conn, "confirmed")[0].refresh_id


def test_a_check_reads_pages_until_a_short_one(check: ResultsCheck, fmp: Filings) -> None:
    full = [{"symbol": "ZZZZ", "formType": "8-K", "acceptedDate": "2026-12-01 07:00:00"}] * 1000
    fmp.pages = [full, full, FILED]
    check.run()
    assert [call[-1] for call in fmp.asked if call[0] == "filings"] == [0, 1, 2]


def test_a_check_stores_no_vendor_answer_and_no_fact(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection
) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    before = _count(conn, VENDOR_TABLES)
    check.run()
    assert _count(conn, VENDOR_TABLES) == before


def test_a_company_under_research_waits_for_its_item(
    check: ResultsCheck, fmp: Filings, worker: Worker, conn: sqlite3.Connection, clock: Clock
) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    item = claim_item(conn, "ACME")
    assert check.run() is None and worker.started == []
    assert [c.symbol for c in candidates(conn, "confirmed")] == ["ACME"]
    finish_item(conn, item)  # done, declined or dropped
    clock.now += timedelta(hours=1)
    assert check.run() is not None
    assert worker.started == [("scoped", ["ACME"], True)]


def _classes(conn: sqlite3.Connection, main: str, linked: str) -> None:
    """A newer universe that admits ACME.B too, and ACME's company of the two tickers, ``main``
    its main ticker and ``linked`` linked, by that universe's full refresh."""
    add_universe(conn, [*UNIVERSE, "ACME.B"])
    refresh_id = conn.execute("SELECT MAX(id) FROM refreshes").fetchone()[0]
    link(conn, main, [linked], "1001", refresh_id)
    store_statement(conn, "ACME.B", "quarter", STORED)


def test_a_filing_under_a_linked_ticker_refreshes_the_company_once(
    check: ResultsCheck, fmp: Filings, worker: Worker, conn: sqlite3.Connection
) -> None:
    """Spec 2026-12-02 share classes, 5.9: ACME.B linked to ACME. Filings under both with one
    acceptance make one candidate, ACME, probed once under its main ticker, and the check starts
    one scoped refresh, of ACME, which lists ACME and ACME.B (``copies.company_symbols``)."""
    _classes(conn, "ACME", "ACME.B")
    at = "2026-12-01 07:00:00"
    fmp.pages = [
        [{"symbol": s, "formType": "10-Q", "acceptedDate": at} for s in ("ACME-B", "ACME")]
    ]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    assert check.run() is not None
    assert _probed(fmp) == ["ACME"]
    assert [(c.symbol, c.accepted_at) for c in candidates(conn, "confirmed")] == [("ACME", at)]
    assert worker.started == [("scoped", ["ACME"], True)]
    assert company_symbols(conn, ["ACME"]) == ("ACME", "ACME.B")


def test_a_company_under_research_waits_whichever_ticker_its_item_names(
    check: ResultsCheck, fmp: Filings, worker: Worker, conn: sqlite3.Connection
) -> None:
    """An item claimed under ACME holds back its company after a full refresh made ACME.B the main
    ticker: the filing under ACME.B is the company's, so it waits for the item."""
    claim_item(conn, "ACME")
    _classes(conn, "ACME.B", "ACME")
    fmp.pages = [[{"symbol": "ACME-B", "formType": "10-Q", "acceptedDate": "2026-12-01 07:00:00"}]]
    fmp.statements[("ACME.B", "quarter")] = NEW_QUARTER
    assert check.run() is None and worker.started == []
    assert [c.symbol for c in candidates(conn, "confirmed")] == ["ACME.B"]


@pytest.mark.parametrize(("status", "starts"), [("failed", 2), ("done", 1)])
def test_a_refresh_that_failed_sends_its_companies_again(
    check: ResultsCheck,
    fmp: Filings,
    worker: Worker,
    conn: sqlite3.Connection,
    clock: Clock,
    status: Finished,
    starts: int,
) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    refresh_id = check.run()
    assert refresh_id is not None
    finish_refresh(conn, refresh_id, status, clock.now)
    clock.now += timedelta(hours=1)
    fmp.pages = [[]]
    check.run()
    assert [symbols for _, symbols, _ in worker.started] == [["ACME"]] * starts


def test_a_candidate_not_confirmed_leaves_72_hours_after_its_acceptance(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection
) -> None:
    fmp.pages = [[{"symbol": "BOLT", "formType": "8-K", "acceptedDate": "2026-11-27 07:00:00"}]]
    check.run()  # found late: probed once, then dropped
    assert [c.symbol for c in candidates(conn, "dropped")] == ["BOLT"]
    assert _statements(fmp) == [
        ("statement", "BOLT", "income", "quarter", 2),
        ("statement", "BOLT", "income", "annual", 2),
    ]


def test_a_candidate_is_not_dropped_before_its_first_probe(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection, clock: Clock
) -> None:
    fmp.pages = [[{"symbol": "BOLT", "formType": "8-K", "acceptedDate": "2026-11-27 07:00:00"}]]
    fmp.fail, fmp.fail_on = VendorError("timed out", None, True), "statement"
    check.run()  # the fault ended the probes: BOLT was not probed
    assert [c.symbol for c in candidates(conn, "waiting")] == ["BOLT"]
    fmp.fail = None
    clock.now += timedelta(hours=1)
    check.run()
    assert [c.symbol for c in candidates(conn, "dropped")] == ["BOLT"]


def test_a_check_probes_150_companies_and_the_longest_waiting_first(
    check_of_200: ResultsCheck, fmp: Filings, clock: Clock
) -> None:
    check_of_200.run()
    first = _probed(fmp)
    assert PROBES_A_CHECK == 150 and len(first) == 150
    fmp.asked.clear()
    clock.now += timedelta(hours=1)
    check_of_200.run()
    second = _probed(fmp)
    assert len(second) == 150
    assert set(second[:50]) == set(SYMBOLS_200) - set(first)  # never probed: first of all


@pytest.mark.parametrize("method", ["filings", "statement"])
def test_a_vendor_fault_ends_its_step_and_is_recorded_by_its_class(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection, method: str
) -> None:
    fmp.pages = [FILED]
    fmp.fail, fmp.fail_on = VendorError("429 for a key", 429, True), method
    assert check.run() is None
    row = last_check(conn)
    assert row is not None
    assert row.error == "VendorError"


def test_a_check_that_met_a_fault_is_followed_by_the_next_an_hour_after_its_end(
    check: ResultsCheck, fmp: Filings, clock: Clock
) -> None:
    fmp.fail, fmp.fail_on = VendorError("500", 500, True), "filings"
    check.run()
    assert check.due(clock.now + timedelta(minutes=59)) is False
    assert check.due(clock.now + timedelta(minutes=60)) is True


def test_a_fault_on_a_later_page_keeps_the_candidates_of_the_pages_before_it(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = {"symbol": "ZZZZ", "formType": "8-K", "acceptedDate": "2026-12-01 07:00:00"}
    fmp.pages = [[FILED[0], *[other] * 999], FILED[1:]]
    read = fmp.filings_with_financials

    def filings(start: date, end: date, page: int) -> VendorResponse:
        if page == 1:
            raise VendorError("500", 500, True)
        return read(start, end, page)

    monkeypatch.setattr(fmp, "filings_with_financials", filings)
    check.run()
    assert [c.symbol for c in candidates(conn, "waiting")] == ["ACME"]
    row = last_check(conn)
    assert row is not None
    assert (row.filings, row.probed, row.error) == (1000, 1, "VendorError")


def test_a_check_reads_40_full_pages_at_most(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection
) -> None:
    full = [{"symbol": "ZZZZ", "formType": "8-K", "acceptedDate": "2026-12-01 07:00:00"}] * 1000
    fmp.pages = [full] * 41
    check.run()
    assert [call[-1] for call in fmp.asked if call[0] == "filings"] == list(range(40))
    row = last_check(conn)
    assert row is not None
    assert (row.filings, row.error) == (40_000, None)


def test_a_check_asks_seven_days_back_then_from_the_day_before_the_last_one_s_day(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection, clock: Clock
) -> None:
    """The first check asks FMP for New York's dates from 7 days back to today; the next, from the
    day before New York's day of the last check's end. Each records the dates it asked for. The
    second runs at 23:30 in New York, already 2 December in UTC."""
    check.run()
    first = last_check(conn)
    clock.now = at("2026-12-02T04:30:00")
    check.run()
    second = last_check(conn)
    assert first is not None and second is not None
    assert [call[1:3] for call in fmp.asked if call[0] == "filings"] == [
        (date(2026, 11, 24), date(2026, 12, 1)),
        (date(2026, 11, 30), date(2026, 12, 1)),
    ]
    assert (first.asked_from, first.asked_to) == (date(2026, 11, 24), date(2026, 12, 1))
    assert (second.asked_from, second.asked_to) == (date(2026, 11, 30), date(2026, 12, 1))


def test_a_company_s_own_fault_leaves_the_probes_to_go_on(
    check: ResultsCheck, fmp: Filings, worker: Worker, conn: sqlite3.Connection
) -> None:
    """A fault tied to one company (a 404 here) makes it probed and not confirmed; the next
    company is probed and refreshed, and the check names the fault's class."""
    fmp.pages = [FILED]
    fmp.fail, fmp.fail_on, fmp.fail_for = VendorError("404", 404, False), "statement", "ACME"
    fmp.statements[("BOLT", "quarter")] = NEW_QUARTER
    assert check.run() is not None
    assert worker.started == [("scoped", ["BOLT"], True)]
    (acme,) = candidates(conn, "waiting")
    assert acme.symbol == "ACME" and acme.last_probed_at == NOW
    row = last_check(conn)
    assert row is not None
    assert (row.probed, row.confirmed, row.error) == (2, 1, "VendorError")


def test_a_company_that_keeps_failing_holds_back_no_other_and_is_dropped(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection, clock: Clock
) -> None:
    """ACME's filing, 71 hours old at the first check, sorts first; its probe fails with a 500 at
    both checks, and BOLT behind it is probed at each. ACME is dropped at 72 hours."""
    fmp.pages = [
        [
            {"symbol": "ACME", "formType": "10-Q", "acceptedDate": "2026-11-28 11:00:00"},
            {"symbol": "BOLT", "formType": "8-K", "acceptedDate": "2026-12-01 07:30:00"},
        ]
    ]
    fmp.fail, fmp.fail_on, fmp.fail_for = VendorError("500", 500, True), "statement", "ACME"
    check.run()
    assert [c.symbol for c in candidates(conn, "waiting")] == ["ACME", "BOLT"]
    clock.now += timedelta(hours=1)
    check.run()
    assert [c.symbol for c in candidates(conn, "dropped")] == ["ACME"]
    assert [c.symbol for c in candidates(conn, "waiting")] == ["BOLT"]
    bolt = [call for call in _statements(fmp) if call[1] == "BOLT"]
    assert len(bolt) == 4  # two calls at each check


@pytest.mark.parametrize("status", [429, 401, None])
def test_a_fault_not_tied_to_a_company_ends_the_probes(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection, status: int | None
) -> None:
    """A 429, a refused key or a fault with no answer would meet every company: the probes end,
    and neither the company nor those behind it are marked probed."""
    fmp.pages = [FILED]
    fmp.fail, fmp.fail_on, fmp.fail_for = VendorError("fault", status, True), "statement", "ACME"
    assert check.run() is None
    assert _probed(fmp) == ["ACME"]
    waiting = candidates(conn, "waiting")
    assert [(c.symbol, c.last_probed_at) for c in waiting] == [("ACME", None), ("BOLT", None)]
    row = last_check(conn)
    assert row is not None
    assert (row.probed, row.error) == (0, "VendorError")


def test_a_stored_row_with_a_date_of_no_text_raises_nothing(
    check: ResultsCheck, fmp: Filings, worker: Worker, conn: sqlite3.Connection
) -> None:
    """A stored row the refresh's parser passed over, a ``date`` that is a list, is passed over
    here too: the check confirms ACME on the rows it can read."""
    store_statement(conn, "ACME", "quarter", [{"date": ["2026-09-30"]}, *STORED])
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    assert check.run() is not None
    assert worker.started == [("scoped", ["ACME"], True)]


def test_a_fault_in_the_filings_leaves_the_probes_to_run(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection, clock: Clock
) -> None:
    """The steps after a fault run on what the store holds: the candidates of an earlier check
    are probed, and one confirmed is refreshed."""
    fmp.pages = [FILED]
    check.run()
    fmp.fail, fmp.fail_on = VendorError("500", 500, True), "filings"
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    clock.now += timedelta(hours=1)
    assert check.run() is not None
    assert [c.symbol for c in candidates(conn, "confirmed")] == ["ACME"]


@pytest.mark.parametrize("refusal", [RefreshRunning(7), ValueError("stored settings")])
def test_a_refused_start_leaves_the_companies_confirmed(
    check: ResultsCheck,
    fmp: Filings,
    worker: Worker,
    conn: sqlite3.Connection,
    refusal: Exception,
) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    worker.fail = refusal
    assert check.run() is None
    (row,) = candidates(conn, "confirmed")
    checked = last_check(conn)
    assert checked is not None
    assert row.refresh_id is None and checked.error == type(refusal).__name__


def test_a_stop_ends_the_probes(check: ResultsCheck, fmp: Filings) -> None:
    fmp.pages = [FILED]
    check.run(stopped=lambda: True)
    assert _statements(fmp) == []


def test_a_stop_ends_the_reading_of_the_pages_and_the_rows_read_are_used(
    check: ResultsCheck, fmp: Filings, conn: sqlite3.Connection
) -> None:
    """The stop is asked before each page too: the server stopping closes the client under a
    check, so a stop between two pages ends the reading, and the rows of the pages read before it
    make their candidates."""
    other = {"symbol": "ZZZZ", "formType": "8-K", "acceptedDate": "2026-12-01 07:00:00"}
    fmp.pages = [[FILED[0], *[other] * 999], FILED[1:]]
    check.run(stopped=lambda: any(call[0] == "filings" for call in fmp.asked))
    assert [call[-1] for call in fmp.asked if call[0] == "filings"] == [0]
    assert [c.symbol for c in candidates(conn, "waiting")] == ["ACME"]
    row = last_check(conn)
    assert row is not None
    assert (row.filings, row.probed, row.error) == (1000, 0, None)


def test_a_stop_before_the_start_starts_no_refresh(
    check: ResultsCheck, fmp: Filings, worker: Worker, conn: sqlite3.Connection
) -> None:
    """A stop that comes once the probes are done: the confirmed company stays confirmed with no
    refresh, and the check is recorded."""
    fmp.pages = [FILED[:1]]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    assert check.run(stopped=lambda: bool(_statements(fmp))) is None  # yes once ACME is probed
    assert worker.started == []
    (row,) = candidates(conn, "confirmed")
    assert row.symbol == "ACME" and row.refresh_id is None
    checked = last_check(conn)
    assert checked is not None
    assert (checked.probed, checked.confirmed, checked.refresh_id, checked.error) == (
        1,
        1,
        None,
        None,
    )


def test_answers_of_no_list_and_rows_of_no_object_raise_nothing(
    check: ResultsCheck, fmp: Filings, worker: Worker, conn: sqlite3.Connection
) -> None:
    """A page that is no list ends the reading, a statement that is no list confirms nothing, and
    a row that is no object is passed over."""
    other = {"symbol": "ZZZZ", "formType": "8-K", "acceptedDate": "2026-12-01 07:00:00"}
    fmp.pages = [["no row", None, *FILED, *[other] * 996], {"Error Message": "x"}, FILED]
    fmp.statements[("ACME", "quarter")] = {"Error Message": "x"}
    fmp.statements[("ACME", "annual")] = ["no row", 7]
    fmp.statements[("BOLT", "quarter")] = ["no row", *NEW_QUARTER]
    assert check.run() is not None
    assert [call[-1] for call in fmp.asked if call[0] == "filings"] == [0, 1]
    assert worker.started == [("scoped", ["BOLT"], True)]
    row = last_check(conn)
    assert row is not None
    assert (row.filings, row.probed, row.confirmed, row.error) == (1000, 2, 1, None)


def test_a_check_that_starts_a_refresh_logs_its_id_and_its_count_alone(
    check: ResultsCheck, fmp: Filings, caplog: pytest.LogCaptureFixture
) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    with caplog.at_level(logging.INFO, logger="fairband.schedule"):
        refresh_id = check.run()
    assert [r.getMessage() for r in caplog.records if r.name == "fairband.schedule"] == [
        f"the results check started refresh {refresh_id} (companies: 1)"
    ]
    assert "ACME" not in caplog.text


def test_stored_rows_reads_the_answer_a_refresh_stored(conn: sqlite3.Connection) -> None:
    store_statement(conn, "ACME", "quarter", STORED)
    assert stored_rows(conn, "ACME", "quarter") == STORED
    assert stored_rows(conn, "ACME", "annual") == []


def test_stored_rows_keeps_the_objects_of_a_list_alone(conn: sqlite3.Connection) -> None:
    store_statement(conn, "ACME", "quarter", ["no row", 7, *STORED])
    assert stored_rows(conn, "ACME", "quarter") == STORED
    store_statement(conn, "BOLT", "quarter", {"Error Message": "x"})
    assert stored_rows(conn, "BOLT", "quarter") == []
