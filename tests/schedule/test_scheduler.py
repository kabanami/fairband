"""The scheduler (spec 2026-11-27 automatic refresh, 4.1 and 4.3): when the day's price record is
due, when a tick starts it as the scheduler's own run, when it waits and when it gives up for a
close, and that a tick never raises. The store is a migrated database the tests write runs to, the
worker a fake that records what it is asked to start, the clock one the test moves and the
calendar the plain one (``support.live_prices``)."""

import logging
import sqlite3
import threading
from collections.abc import Callable, Iterator
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from support.live_prices import Clock, Values, at

from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.schedule.scheduler import THREAD_NAME, TICK_S, Scheduler, price_record_due
from fairband.schedule.session import Calendar
from fairband.store.db import connect, migrate
from fairband.store.refreshes import Finished, RefreshRunning, create_refresh, finish_refresh

CLOSE = at("2026-11-25T21:00:00")  # Wednesday's close, 16:00 in New York
POLICY, METHOD = "fairband-policy-v1", "fairband-mechanical/0.1"


class Worker:
    """A worker that records what it is asked to start; `alive` and `fail` shape its answers."""

    def __init__(self) -> None:
        self.started: list[tuple[str, bool]] = []
        self.alive = False
        self.fail: Exception | None = None

    def start(self, kind: str, symbols: object = None, *, automatic: bool = False) -> int:
        if self.fail is not None:
            raise self.fail
        self.started.append((kind, automatic))
        return len(self.started)

    def status(self) -> object | None:
        return object() if self.alive else None


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    path = tmp_path / "f.db"
    with closing(connect(path)) as conn:
        migrate(conn)
    return path


@pytest.fixture
def conn(db_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(connect(db_path)) as conn:
        yield conn


@pytest.fixture
def conn_factory(db_path: Path) -> Callable[[], sqlite3.Connection]:
    return lambda: connect(db_path)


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
    tick_s: float = TICK_S,
) -> Scheduler:
    """A scheduler over the fake worker, which stands in for a ``RefreshWorker``."""
    fake: Any = worker
    return Scheduler(fake, conn_factory, calendar, values, clock, has_key, tick_s=tick_s)


@pytest.fixture
def scheduler(
    worker: Worker, conn_factory: Callable[[], sqlite3.Connection], values: Values, clock: Clock
) -> Scheduler:
    return _scheduler(worker, conn_factory, Calendar, values, clock)


def _run(
    conn: sqlite3.Connection,
    kind: str,
    *,
    started: datetime,
    status: Finished,
    finished: datetime | None = None,
) -> int:
    """A run of ``kind`` on record, started at ``started`` and ended ``status`` at ``finished``,
    its start where none is given."""
    refresh_id = create_refresh(conn, kind, None, POLICY, METHOD, started, EMPTY_SETTINGS_HASH)
    finish_refresh(conn, refresh_id, status, finished or started)
    return refresh_id


def test_the_record_is_due_thirty_minutes_after_the_close(conn: sqlite3.Connection) -> None:
    assert not price_record_due(conn, Calendar(), CLOSE + timedelta(minutes=29))
    assert price_record_due(conn, Calendar(), CLOSE + timedelta(minutes=30))


def test_the_record_is_given_up_once_the_next_session_opens(conn: sqlite3.Connection) -> None:
    assert price_record_due(conn, Calendar(), at("2026-11-26T14:29:00"))
    assert not price_record_due(conn, Calendar(), at("2026-11-26T14:30:00"))


def test_a_done_run_started_after_the_close_settles_it(conn: sqlite3.Connection) -> None:
    _run(conn, "price", started=CLOSE + timedelta(minutes=19), status="done")
    assert price_record_due(conn, Calendar(), CLOSE + timedelta(hours=2))
    _run(conn, "full", started=CLOSE + timedelta(minutes=21), status="done")
    assert not price_record_due(conn, Calendar(), CLOSE + timedelta(hours=2))


def test_a_run_of_another_kind_or_not_done_settles_nothing(conn: sqlite3.Connection) -> None:
    later = CLOSE + timedelta(minutes=40)
    _run(conn, "scoped", started=later, status="done")
    _run(conn, "revalue", started=later, status="done")
    _run(conn, "price", started=later, status="failed")
    _run(conn, "full", started=later, status="cancelled")
    assert price_record_due(conn, Calendar(), CLOSE + timedelta(hours=2))


def test_a_tick_starts_the_record_as_the_scheduler_s_own(
    scheduler: Scheduler, worker: Worker, clock: Clock
) -> None:
    clock.now = CLOSE + timedelta(minutes=30)
    assert scheduler.tick() == "price"
    assert worker.started == [("price", True)]


def test_a_tick_before_the_record_is_due_starts_nothing(
    scheduler: Scheduler, worker: Worker, clock: Clock
) -> None:
    clock.now = CLOSE + timedelta(minutes=29)
    assert scheduler.tick() is None
    clock.now = at("2026-11-25T15:00:00")  # inside the session
    assert scheduler.tick() is None
    assert worker.started == []


def test_nothing_starts_while_a_run_is_alive(
    scheduler: Scheduler, worker: Worker, clock: Clock
) -> None:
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
) -> None:
    """Neither asks the calendar either: with the switch off or no key nothing calls FMP."""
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
) -> None:
    """The scheduler's tick is what keeps the held calendar the day's: it asks on a tick with a
    run alive, and on one inside the session, as on one that starts the record."""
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
    clock.now = CLOSE + timedelta(minutes=30)
    for _ in (1, 2, 3):
        assert scheduler.tick() == "price"
        finished = clock.now + timedelta(seconds=5)
        _run(conn, "price", started=clock.now, status=status, finished=finished)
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
    ended = CLOSE + timedelta(minutes=25)
    _run(conn, "price", started=CLOSE + timedelta(minutes=21), status="failed", finished=ended)
    clock.now = ended + timedelta(minutes=59)
    assert scheduler.tick() is None
    clock.now = ended + timedelta(minutes=60)
    assert scheduler.tick() == "price"


def test_three_tries_are_counted_for_each_close(
    scheduler: Scheduler, worker: Worker, conn: sqlite3.Connection, clock: Clock
) -> None:
    clock.now = CLOSE + timedelta(minutes=30)
    for _ in range(3):
        assert scheduler.tick() == "price"
        _run(conn, "price", started=clock.now, status="failed", finished=clock.now)
        clock.now += timedelta(minutes=61)
    assert scheduler.tick() is None
    clock.now = at("2026-11-26T21:30:00")  # Thursday's close, 30 minutes on
    assert scheduler.tick() == "price"


def test_a_cancelled_record_is_not_tried_again_for_that_close(
    scheduler: Scheduler, worker: Worker, conn: sqlite3.Connection, clock: Clock
) -> None:
    """A price run cancelled before the close is not that close's record, and the next close
    starts its own."""
    _run(conn, "price", started=CLOSE - timedelta(hours=1), status="cancelled")
    clock.now = CLOSE + timedelta(minutes=30)
    assert scheduler.tick() == "price"
    finished = clock.now + timedelta(minutes=1)
    _run(conn, "price", started=clock.now, status="cancelled", finished=finished)
    clock.now += timedelta(hours=2)
    assert scheduler.tick() is None
    assert worker.started == [("price", True)]
    clock.now = at("2026-11-26T21:30:00")  # Thursday's close, 30 minutes on
    assert scheduler.tick() == "price"


def test_a_refusal_before_any_record_counts_as_a_try(
    scheduler: Scheduler, worker: Worker, clock: Clock, caplog: pytest.LogCaptureFixture
) -> None:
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
) -> None:
    """``start`` runs a tick at once on a daemon thread, then one each ``tick_s`` (60 seconds by
    default); a tick that meets an error leaves the thread going; ``stop`` ends it."""
    assert TICK_S == 60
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
    scheduler: Scheduler, worker: Worker, clock: Clock
) -> None:
    """A tick still under way as the server stops starts no run after ``stop``."""
    clock.now = CLOSE + timedelta(minutes=30)
    scheduler.stop()
    assert scheduler.tick() is None and worker.started == []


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
    conn_factory: Callable[[], sqlite3.Connection], values: Values, clock: Clock
) -> None:
    """A server that starts after a close starts the record at once, not a minute later."""
    clock.now = CLOSE + timedelta(minutes=30)
    worker = Signalling()
    scheduler = _scheduler(worker, conn_factory, Calendar, values, clock)
    scheduler.start()
    try:
        assert worker.began.wait(5)
    finally:
        scheduler.stop()
    assert worker.started == [("price", True)]
