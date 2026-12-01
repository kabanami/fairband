"""The scheduler (spec 2026-11-27 automatic refresh, 4.1, 4.3, 4.4 and 4.5): its three questions
in order, the full refresh first, then the day's price record, then the results check; when each
starts, waits and gives up; and that a tick never raises. The store is a migrated database the
tests write runs to, the worker a fake that records what it is asked to start, the results check a
double, or the real one on the doubles of ``support.results``, the clock one the test moves, the
calendar the plain one (``support.live_prices``) and the full refresh's clock the fixed zone
``ZONE``, so no test reads the computer's."""

import logging
import sqlite3
import threading
from collections.abc import Callable
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Any

import pytest
from support.live_prices import Clock, Values, add_run, at
from support.results import NOW as DECEMBER_1
from support.results import STORED, Filings, add_universe, store_statement

from fairband.schedule.results import ResultsCheck
from fairband.schedule.scheduler import THREAD_NAME, TICK_S, Scheduler, price_record_due
from fairband.schedule.session import Calendar
from fairband.store.db import connect
from fairband.store.refreshes import Finished, RefreshRunning
from fairband.store.results import candidates, last_check
from fairband.vendors.http import VendorResponse

CLOSE = at("2026-11-25T21:00:00")  # Wednesday's close, 16:00 in New York
# The full refresh's clock in these tests: the clock of ``support.live_prices`` starts at 18:00 on
# it, 15:00 UTC.
ZONE = timezone(timedelta(hours=3))


class Worker:
    """A worker that records what it is asked to start; `alive` and `fail` shape its answers."""

    def __init__(self) -> None:
        self.started: list[tuple[str, object, bool]] = []
        self.alive = False
        self.fail: Exception | None = None

    def start(self, kind: str, symbols: object = None, *, automatic: bool = False) -> int:
        if self.fail is not None:
            raise self.fail
        self.started.append((kind, symbols, automatic))
        return len(self.started)

    def status(self) -> object | None:
        return object() if self.alive else None


class Check:
    """A results check: ``due`` answers ``is_due``; ``run`` counts the run, keeps the stop it was
    handed, and raises ``fail`` or answers ``answer``, the id of the refresh it started."""

    def __init__(self, *, is_due: bool, answer: int | None, fail: Exception | None = None) -> None:
        self.is_due = is_due
        self.answer = answer
        self.fail = fail
        self.runs = 0
        self.stopped: Callable[[], bool] | None = None

    def due(self, now: datetime) -> bool:
        return self.is_due

    def run(self, stopped: Callable[[], bool]) -> int | None:
        self.runs += 1
        self.stopped = stopped
        if self.fail is not None:
            raise self.fail
        return self.answer


class ComputerZone(tzinfo):
    """The computer's zone as ``astimezone()`` reads it: each moment on the fixed offset of that
    moment, ``offset``, which a test moves by an hour between two ticks, as a clock change does."""

    def __init__(self, offset: timedelta) -> None:
        self.offset = timezone(offset)

    def utcoffset(self, dt: datetime | None) -> timedelta:
        return self.offset.utcoffset(dt)

    def fromutc(self, dt: datetime) -> datetime:
        return dt.replace(tzinfo=self.offset) + self.offset.utcoffset(dt)


def _full_done(conn: sqlite3.Connection) -> None:
    """A full refresh that ended ``done`` the day before ``CLOSE``: the full refresh is not due
    again before 2 December, and the run is no record of ``CLOSE``'s prices."""
    add_run(conn, "full", started=CLOSE - timedelta(days=1), status="done")


@pytest.fixture
def worker() -> Worker:
    return Worker()


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def values() -> Values:
    return Values()


def _scheduler(
    worker: Worker,
    conn_factory: Callable[[], sqlite3.Connection],
    calendar: Callable[[], Calendar],
    values: Values,
    clock: Clock,
    *,
    has_key: bool = True,
    **more: Any,
) -> Scheduler:
    """A scheduler over the fake worker, which stands in for a ``RefreshWorker``, on ``ZONE``
    where ``more`` gives no ``zone``, with ``more`` keywords (``tick_s``, ``results``, ``zone``)."""
    fake: Any = worker
    keywords = {"zone": ZONE} | more
    return Scheduler(fake, conn_factory, calendar, values, clock, has_key, **keywords)


@pytest.fixture
def scheduler(
    worker: Worker, conn_factory: Callable[[], sqlite3.Connection], values: Values, clock: Clock
) -> Scheduler:
    return _scheduler(worker, conn_factory, Calendar, values, clock)


@pytest.fixture
def scheduler_with(
    worker: Worker, conn_factory: Callable[[], sqlite3.Connection], values: Values, clock: Clock
) -> Callable[..., Scheduler]:
    """The fixture ``scheduler``'s, built with more keywords: ``scheduler_with(results=check)``."""

    def build(**more: Any) -> Scheduler:
        return _scheduler(worker, conn_factory, Calendar, values, clock, **more)

    return build


def test_the_record_is_due_thirty_minutes_after_the_close(conn: sqlite3.Connection) -> None:
    assert not price_record_due(conn, Calendar(), CLOSE + timedelta(minutes=29))
    assert price_record_due(conn, Calendar(), CLOSE + timedelta(minutes=30))


def test_the_record_is_given_up_once_the_next_session_opens(conn: sqlite3.Connection) -> None:
    assert price_record_due(conn, Calendar(), at("2026-11-26T14:29:00"))
    assert not price_record_due(conn, Calendar(), at("2026-11-26T14:30:00"))


def test_a_done_run_started_after_the_close_settles_it(conn: sqlite3.Connection) -> None:
    add_run(conn, "price", started=CLOSE + timedelta(minutes=19), status="done")
    assert price_record_due(conn, Calendar(), CLOSE + timedelta(hours=2))
    add_run(conn, "full", started=CLOSE + timedelta(minutes=21), status="done")
    assert not price_record_due(conn, Calendar(), CLOSE + timedelta(hours=2))


def test_a_run_of_another_kind_or_not_done_settles_nothing(conn: sqlite3.Connection) -> None:
    later = CLOSE + timedelta(minutes=40)
    add_run(conn, "scoped", started=later, status="done")
    add_run(conn, "revalue", started=later, status="done")
    add_run(conn, "price", started=later, status="failed")
    add_run(conn, "full", started=later, status="cancelled")
    assert price_record_due(conn, Calendar(), CLOSE + timedelta(hours=2))


def test_a_tick_starts_the_record_as_the_scheduler_s_own(
    scheduler: Scheduler, worker: Worker, clock: Clock, conn: sqlite3.Connection
) -> None:
    _full_done(conn)
    clock.now = CLOSE + timedelta(minutes=30)
    assert scheduler.tick() == "price"
    assert worker.started == [("price", None, True)]


def test_a_tick_before_the_record_is_due_starts_nothing(
    scheduler: Scheduler, worker: Worker, clock: Clock, conn: sqlite3.Connection
) -> None:
    _full_done(conn)
    clock.now = CLOSE + timedelta(minutes=29)
    assert scheduler.tick() is None
    clock.now = at("2026-11-25T15:00:00")  # inside the session
    assert scheduler.tick() is None
    assert worker.started == []


def test_nothing_starts_while_a_run_is_alive(
    scheduler: Scheduler, worker: Worker, clock: Clock, conn: sqlite3.Connection
) -> None:
    _full_done(conn)
    clock.now = CLOSE + timedelta(minutes=30)
    worker.alive = True
    assert scheduler.tick() is None
    worker.alive = False
    worker.fail = RefreshRunning(7)
    assert scheduler.tick() is None and worker.started == []
    # A run alive is no try: three of them leave the record to start at the next tick.
    for _ in range(3):
        assert scheduler.tick() is None
    worker.fail = None
    assert scheduler.tick() == "price"


def test_the_switch_off_or_no_key_starts_nothing(
    worker: Worker,
    conn_factory: Callable[[], sqlite3.Connection],
    values: Values,
    clock: Clock,
    conn: sqlite3.Connection,
) -> None:
    """Neither asks the calendar either: with the switch off or no key nothing calls FMP."""
    _full_done(conn)
    clock.now = CLOSE + timedelta(minutes=30)
    asked: list[int] = []

    def calendar() -> Calendar:
        asked.append(1)
        return Calendar()

    values.automatic = False
    switched_off = _scheduler(worker, conn_factory, calendar, values, clock)
    assert switched_off.tick() is None
    values.automatic = True
    keyless = _scheduler(worker, conn_factory, calendar, values, clock, has_key=False)
    assert keyless.tick() is None
    assert worker.started == [] and asked == []
    assert switched_off.tick() == "price"  # the switch is read at each tick


def test_a_tick_asks_the_calendar_also_when_it_starts_nothing(
    worker: Worker,
    conn_factory: Callable[[], sqlite3.Connection],
    values: Values,
    clock: Clock,
    conn: sqlite3.Connection,
) -> None:
    """The scheduler's tick is what keeps the held calendar the day's: it asks on a tick with a
    run alive, and on one inside the session, as on one that starts the record."""
    _full_done(conn)
    asked: list[int] = []

    def calendar() -> Calendar:
        asked.append(1)
        return Calendar()

    scheduler = _scheduler(worker, conn_factory, calendar, values, clock)
    assert scheduler.tick() is None  # inside the session
    worker.alive = True
    clock.now = CLOSE + timedelta(minutes=30)
    assert scheduler.tick() is None
    worker.alive = False
    assert scheduler.tick() == "price"
    assert len(asked) == 3


@pytest.mark.parametrize("status", ["failed", "interrupted"])
def test_a_failed_run_is_tried_again_an_hour_after_its_end_three_times_in_all(
    scheduler: Scheduler,
    worker: Worker,
    conn: sqlite3.Connection,
    clock: Clock,
    status: Finished,
) -> None:
    _full_done(conn)
    clock.now = CLOSE + timedelta(minutes=30)
    for _ in (1, 2, 3):
        assert scheduler.tick() == "price"
        finished = clock.now + timedelta(seconds=5)
        add_run(conn, "price", started=clock.now, status=status, finished=finished)
        clock.now += timedelta(minutes=59)
        assert scheduler.tick() is None
        clock.now += timedelta(minutes=2)
    assert scheduler.tick() is None  # three tries were made for this close
    assert len(worker.started) == 3


def test_a_run_another_started_that_failed_waits_its_hour_too(
    scheduler: Scheduler, worker: Worker, conn: sqlite3.Connection, clock: Clock
) -> None:
    """The record does not say who started a run: a price run the owner started that failed
    holds the record back an hour after its end, and is none of the scheduler's three tries."""
    _full_done(conn)
    ended = CLOSE + timedelta(minutes=25)
    add_run(conn, "price", started=CLOSE + timedelta(minutes=21), status="failed", finished=ended)
    clock.now = ended + timedelta(minutes=59)
    assert scheduler.tick() is None
    clock.now = ended + timedelta(minutes=60)
    assert scheduler.tick() == "price"


def test_three_tries_are_counted_for_each_close(
    scheduler: Scheduler, worker: Worker, conn: sqlite3.Connection, clock: Clock
) -> None:
    _full_done(conn)
    clock.now = CLOSE + timedelta(minutes=30)
    for _ in range(3):
        assert scheduler.tick() == "price"
        add_run(conn, "price", started=clock.now, status="failed", finished=clock.now)
        clock.now += timedelta(minutes=61)
    assert scheduler.tick() is None
    clock.now = at("2026-11-26T21:30:00")  # Thursday's close, 30 minutes on
    assert scheduler.tick() == "price"


def test_a_cancelled_record_is_not_tried_again_for_that_close(
    scheduler: Scheduler, worker: Worker, conn: sqlite3.Connection, clock: Clock
) -> None:
    """A price run cancelled before the close is not that close's record, and the next close
    starts its own."""
    _full_done(conn)
    add_run(conn, "price", started=CLOSE - timedelta(hours=1), status="cancelled")
    clock.now = CLOSE + timedelta(minutes=30)
    assert scheduler.tick() == "price"
    finished = clock.now + timedelta(minutes=1)
    add_run(conn, "price", started=clock.now, status="cancelled", finished=finished)
    clock.now += timedelta(hours=2)
    assert scheduler.tick() is None
    assert worker.started == [("price", None, True)]
    clock.now = at("2026-11-26T21:30:00")  # Thursday's close, 30 minutes on
    assert scheduler.tick() == "price"


def test_a_refusal_before_any_record_counts_as_a_try(
    scheduler: Scheduler,
    worker: Worker,
    clock: Clock,
    conn: sqlite3.Connection,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _full_done(conn)
    clock.now = CLOSE + timedelta(minutes=30)
    worker.fail = ValueError("stored settings the policy refuses")
    with caplog.at_level(logging.WARNING, logger="fairband.schedule"):
        assert scheduler.tick() is None
        assert scheduler.tick() is None  # and it does not raise
    assert [r.getMessage() for r in caplog.records] == [
        "the day's price record was refused: stored settings the policy refuses"
    ]
    assert scheduler.tick() is None  # the third try
    worker.fail = None
    assert scheduler.tick() is None and worker.started == []


def test_a_tick_that_meets_an_error_does_not_raise(
    worker: Worker,
    values: Values,
    clock: Clock,
    db_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """What a tick meets is logged by its class alone, words that could carry a key left out."""
    clock.now = CLOSE + timedelta(minutes=30)

    def calendar() -> Calendar:
        raise RuntimeError("words of the failure")

    def no_store() -> sqlite3.Connection:
        raise sqlite3.OperationalError("unable to open database file")

    no_calendar = _scheduler(worker, lambda: connect(db_path), calendar, values, clock)
    unreadable = _scheduler(worker, no_store, Calendar, values, clock)
    worker.fail = KeyError("words of the failure")
    starting = _scheduler(worker, lambda: connect(db_path), Calendar, values, clock)
    with caplog.at_level(logging.WARNING, logger="fairband.schedule"):
        assert no_calendar.tick() is None
        assert unreadable.tick() is None
        assert starting.tick() is None
    assert [r.getMessage() for r in caplog.records] == [
        "schedule: a tick failed with RuntimeError",
        "schedule: a tick failed with OperationalError",
        "schedule: a tick failed with KeyError",
    ]
    assert "words of the failure" not in caplog.text


def test_the_thread_ticks_at_once_then_at_its_wait_and_goes_on_after_an_error(
    worker: Worker,
    conn_factory: Callable[[], sqlite3.Connection],
    values: Values,
    clock: Clock,
    conn: sqlite3.Connection,
) -> None:
    """``start`` runs a tick at once on a daemon thread, then one each ``tick_s`` (60 seconds by
    default); a tick that meets an error leaves the thread going; ``stop`` ends it."""
    assert TICK_S == 60
    _full_done(conn)
    asked: list[int] = []
    ticked = threading.Event()

    def calendar() -> Calendar:
        asked.append(1)
        if len(asked) == 1:
            raise RuntimeError("the first tick fails")
        if len(asked) == 3:
            ticked.set()
        return Calendar()

    scheduler = _scheduler(worker, conn_factory, calendar, values, clock, tick_s=0.01)
    scheduler.start()
    try:
        [thread] = [t for t in threading.enumerate() if t.name == THREAD_NAME]
        assert thread.daemon
        assert ticked.wait(5)
    finally:
        scheduler.stop()
    assert not any(t.name == THREAD_NAME for t in threading.enumerate())
    assert worker.started == []  # inside the session: nothing was due


def test_a_stopped_scheduler_starts_nothing(
    scheduler: Scheduler, worker: Worker, clock: Clock, conn: sqlite3.Connection
) -> None:
    """A tick still under way as the server stops starts no run after ``stop``: neither the full
    refresh nor the day's price record."""
    clock.now = CLOSE + timedelta(minutes=30)
    scheduler.stop()
    assert scheduler.tick() is None  # the first pull is due
    _full_done(conn)
    assert scheduler.tick() is None  # the record is due
    assert worker.started == []


class Signalling(Worker):
    """The fake worker, which also sets ``began`` once it started a run."""

    def __init__(self) -> None:
        super().__init__()
        self.began = threading.Event()

    def start(self, kind: str, symbols: object = None, *, automatic: bool = False) -> int:
        refresh_id = super().start(kind, symbols, automatic=automatic)
        self.began.set()
        return refresh_id


def test_the_first_tick_comes_before_the_first_wait(
    conn_factory: Callable[[], sqlite3.Connection],
    values: Values,
    clock: Clock,
    conn: sqlite3.Connection,
) -> None:
    """A server that starts after a close starts the record at once, not a minute later."""
    _full_done(conn)
    clock.now = CLOSE + timedelta(minutes=30)
    worker = Signalling()
    scheduler = _scheduler(worker, conn_factory, Calendar, values, clock)
    scheduler.start()
    try:
        assert worker.began.wait(5)
    finally:
        scheduler.stop()
    assert worker.started == [("price", None, True)]


# --- the full refresh (4.5) ---------------------------------------------------------------------


def test_an_empty_store_with_a_key_starts_the_first_pull(
    scheduler: Scheduler, worker: Worker
) -> None:
    assert scheduler.tick() == "full"
    assert worker.started == [("full", None, True)]


def test_the_full_refresh_goes_before_the_price_record(
    scheduler: Scheduler, worker: Worker, clock: Clock
) -> None:
    clock.now = CLOSE + timedelta(minutes=30)  # the record is due too
    assert scheduler.tick() == "full"
    assert worker.started == [("full", None, True)]


def test_one_run_starts_a_tick_and_the_record_follows(
    scheduler: Scheduler, worker: Worker, clock: Clock, conn: sqlite3.Connection
) -> None:
    clock.now = CLOSE + timedelta(minutes=30)
    assert scheduler.tick() == "full"
    add_run(conn, "full", started=clock.now, status="failed")  # it failed: held back an hour
    clock.now += timedelta(minutes=1)
    assert scheduler.tick() == "price"
    assert worker.started == [("full", None, True), ("price", None, True)]


def test_the_full_refresh_starts_at_its_time_of_day(
    scheduler: Scheduler, worker: Worker, clock: Clock, conn: sqlite3.Connection, values: Values
) -> None:
    add_run(conn, "full", started=at("2026-11-18T17:00:00"), status="done")
    values.full_days, values.full_time = 7, "20:00"  # 17:00 UTC at UTC+3
    clock.now = at("2026-11-25T16:59:00")
    assert scheduler.tick() != "full"
    clock.now = at("2026-11-25T17:00:00")
    assert scheduler.tick() == "full"
    assert worker.started == [("full", None, True)]


def test_three_failed_tries_wait_for_the_next_time_of_day(
    scheduler: Scheduler, worker: Worker, clock: Clock, conn: sqlite3.Connection
) -> None:
    for _ in range(3):
        assert scheduler.tick() == "full"
        add_run(conn, "full", started=clock.now, status="failed")
        clock.now += timedelta(minutes=61)
    assert scheduler.tick() != "full"  # three tries since the last 02:00
    clock.now += timedelta(days=1)
    assert scheduler.tick() == "full"
    assert len(worker.started) == 4


def test_a_clock_change_does_not_start_the_count_of_tries_again(
    scheduler_with: Callable[..., Scheduler],
    worker: Worker,
    clock: Clock,
    conn: sqlite3.Connection,
) -> None:
    """The computer's clock reads each moment at the offset of that moment: after a clock change
    the last 02:00 is another instant on the new offset, and still the same time of day, so the
    three tries made since it stand until the next 02:00."""
    zone = ComputerZone(timedelta(hours=3))
    scheduler = scheduler_with(zone=zone)
    for _ in range(3):
        assert scheduler.tick() == "full"
        add_run(conn, "full", started=clock.now, status="failed")
        clock.now += timedelta(minutes=61)
    zone.offset = timezone(timedelta(hours=2))  # the clocks go back an hour
    assert scheduler.tick() != "full"  # 20:03 on the new offset
    clock.now = at("2026-11-25T23:59:00")  # 01:59 on it
    assert scheduler.tick() != "full"
    clock.now = at("2026-11-26T00:00:00")  # 02:00: the next time of day
    assert scheduler.tick() == "full"
    assert [kind for kind, _, _ in worker.started].count("full") == 4


def test_a_run_alive_is_no_try_of_the_full_refresh_and_a_refusal_is_one_logged_once(
    scheduler: Scheduler, worker: Worker, caplog: pytest.LogCaptureFixture
) -> None:
    """As the price record's: a start a running run refused is no try; a refusal before any
    record (a ``ValueError``) is one, logged once for the time of day."""
    worker.fail = RefreshRunning(7)
    for _ in range(3):
        assert scheduler.tick() is None
    worker.fail = ValueError("stored settings the policy refuses")
    with caplog.at_level(logging.WARNING, logger="fairband.schedule"):
        assert scheduler.tick() is None
        assert scheduler.tick() is None
    assert [r.getMessage() for r in caplog.records] == [
        "the full refresh was refused: stored settings the policy refuses"
    ]
    assert scheduler.tick() is None  # the third try
    worker.fail = None
    assert scheduler.tick() is None and worker.started == []


def test_an_interrupted_first_pull_starts_again_at_once(
    scheduler: Scheduler, worker: Worker, clock: Clock, conn: sqlite3.Connection
) -> None:
    add_run(conn, "full", started=clock.now, status="interrupted")
    assert scheduler.tick() == "full"


def test_a_cancelled_full_refresh_waits_for_the_next_time_of_day(
    scheduler: Scheduler, clock: Clock, conn: sqlite3.Connection
) -> None:
    add_run(conn, "full", started=clock.now, status="cancelled")
    assert scheduler.tick() != "full"
    clock.now += timedelta(days=1)
    assert scheduler.tick() == "full"


# --- the results check (4.4) --------------------------------------------------------------------


def test_the_results_check_runs_where_nothing_else_is_due(
    scheduler_with: Callable[..., Scheduler], clock: Clock, conn: sqlite3.Connection
) -> None:
    check = Check(is_due=True, answer=9)
    scheduler = scheduler_with(results=check)
    add_run(conn, "full", started=clock.now - timedelta(hours=1), status="done")
    assert scheduler.tick() == "scoped" and check.runs == 1


def test_a_check_that_starts_nothing_answers_none(
    scheduler_with: Callable[..., Scheduler], clock: Clock, conn: sqlite3.Connection
) -> None:
    check = Check(is_due=True, answer=None)
    add_run(conn, "full", started=clock.now - timedelta(hours=1), status="done")
    assert scheduler_with(results=check).tick() is None and check.runs == 1


def test_a_check_that_is_not_due_does_not_run(
    scheduler_with: Callable[..., Scheduler], clock: Clock, conn: sqlite3.Connection
) -> None:
    check = Check(is_due=False, answer=9)
    add_run(conn, "full", started=clock.now - timedelta(hours=1), status="done")
    assert scheduler_with(results=check).tick() is None and check.runs == 0


def test_the_check_comes_after_the_full_refresh_and_the_record(
    scheduler_with: Callable[..., Scheduler],
    worker: Worker,
    clock: Clock,
    conn: sqlite3.Connection,
) -> None:
    check = Check(is_due=True, answer=9)
    scheduler = scheduler_with(results=check)
    clock.now = CLOSE + timedelta(minutes=30)
    assert scheduler.tick() == "full"
    add_run(conn, "full", started=clock.now, status="failed")  # held back an hour
    clock.now += timedelta(minutes=1)
    assert scheduler.tick() == "price"
    assert check.runs == 0


def test_no_check_runs_while_a_run_is_alive_or_the_switch_is_off(
    scheduler_with: Callable[..., Scheduler], worker: Worker, values: Values
) -> None:
    check = Check(is_due=True, answer=9)
    scheduler = scheduler_with(results=check)
    worker.alive = True
    assert scheduler.tick() is None
    worker.alive, values.automatic = False, False
    assert scheduler.tick() is None and check.runs == 0


def test_a_check_that_raises_does_not_end_the_thread(
    scheduler_with: Callable[..., Scheduler],
    clock: Clock,
    conn: sqlite3.Connection,
    caplog: pytest.LogCaptureFixture,
) -> None:
    check = Check(is_due=True, answer=None, fail=RuntimeError("apikey=SECRET"))
    add_run(conn, "full", started=clock.now - timedelta(hours=1), status="done")
    with caplog.at_level(logging.WARNING, logger="fairband.schedule"):
        assert scheduler_with(results=check).tick() is None
    assert "SECRET" not in caplog.text and "RuntimeError" in caplog.text


def test_a_check_that_raised_runs_again_an_hour_after(
    scheduler_with: Callable[..., Scheduler], clock: Clock, conn: sqlite3.Connection
) -> None:
    """A fault at the check's last step would repeat every call of the check at each tick: the
    scheduler holds a check that raised back 60 minutes, in memory."""
    locked = sqlite3.OperationalError("database is locked")
    check = Check(is_due=True, answer=None, fail=locked)
    add_run(conn, "full", started=clock.now - timedelta(hours=1), status="done")
    scheduler = scheduler_with(results=check)
    assert scheduler.tick() is None and check.runs == 1
    clock.now += timedelta(minutes=1)
    assert scheduler.tick() is None and check.runs == 1
    clock.now += timedelta(minutes=58)
    assert scheduler.tick() is None and check.runs == 1
    check.fail, check.answer = None, 9
    clock.now += timedelta(minutes=1)  # 60 minutes after the fault
    assert scheduler.tick() == "scoped" and check.runs == 2


def test_the_check_asks_the_scheduler_s_own_stop_and_none_runs_after_it(
    scheduler_with: Callable[..., Scheduler], clock: Clock, conn: sqlite3.Connection
) -> None:
    check = Check(is_due=True, answer=None)
    add_run(conn, "full", started=clock.now - timedelta(hours=1), status="done")
    scheduler = scheduler_with(results=check)
    assert scheduler.tick() is None and check.stopped is not None
    assert not check.stopped()
    scheduler.stop()
    assert check.stopped()
    assert scheduler.tick() is None and check.runs == 1


def test_the_switch_turned_off_during_a_check_ends_its_probes_and_starts_no_refresh(
    scheduler_with: Callable[..., Scheduler],
    worker: Worker,
    values: Values,
    clock: Clock,
    conn: sqlite3.Connection,
    conn_factory: Callable[[], sqlite3.Connection],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Automatic updates turned off while a check is under way (4.1: the switch off, the scheduler
    starts nothing): the check asks the switch with the scheduler's stop, so no company is probed
    after it and no refresh starts. The company it confirmed waits for the next check, and the
    check is recorded. The check is the real one, on FMP's two calls and a universe of two."""
    add_universe(conn, ["ACME", "BOLT"])
    for symbol in ("ACME", "BOLT"):
        for period in ("quarter", "annual"):
            store_statement(conn, symbol, period, STORED)
    fmp = Filings()
    fmp.pages = [
        [
            {"symbol": "ACME", "formType": "10-Q", "acceptedDate": "2026-12-01 07:00:00"},
            {"symbol": "BOLT", "formType": "10-Q", "acceptedDate": "2026-12-01 07:30:00"},
        ]
    ]
    for symbol in ("ACME", "BOLT"):
        fmp.statements[(symbol, "quarter")] = [{"date": "2026-12-31", "filingDate": "2026-12-01"}]
    probe = fmp.statement

    def statement(symbol: str, kind: str, period: str, limit: int) -> VendorResponse:
        answer = probe(symbol, kind, period, limit)
        if period == "annual":  # ACME's probe is made: the reader turns the switch off
            values.automatic = False
        return answer

    monkeypatch.setattr(fmp, "statement", statement)
    clock.now = DECEMBER_1  # inside the session: neither the full refresh nor the record is due
    stub: Any = fmp
    fake: Any = worker
    check = ResultsCheck(stub, fake, conn_factory, clock)
    assert scheduler_with(results=check).tick() is None
    assert [call[1] for call in fmp.asked if call[0] == "statement"] == ["ACME", "ACME"]
    assert worker.started == []
    assert [c.symbol for c in candidates(conn, "confirmed")] == ["ACME"]
    row = last_check(conn)
    assert row is not None
    assert (row.probed, row.confirmed, row.refresh_id, row.error) == (1, 1, None, None)
