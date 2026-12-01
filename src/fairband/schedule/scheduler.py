"""The scheduler (spec 2026-11-27 automatic refresh, 4.1, 4.3, 4.4 and 4.5): one daemon thread
inside the server that asks, once as the server starts and then every 60 seconds, three questions,
and starts what is due on the server's ``RefreshWorker``, so the one-at-a-time rule holds. It keeps
no timer that counts a long wait: each tick reads the clock and the stored records, so a sleep, a
reboot or a stopped server only delays what is due. ``fairband serve`` starts it, and
``--no-schedule`` leaves it out; nothing else does.

**A tick** starts nothing where: there is no FMP key; the switch ``automatic`` of
``schedule.json`` is off; or a run is alive (``status``). With the switch on and a key, a tick asks
its ``calendar`` first, whatever it then does, so the calendar the server holds stays the day's.
Then it asks, in this order, and acts on the first question it can act on, so at most one run
starts a tick:

1. **The full refresh** (``schedule.full``), read on the full refresh's clock, ``zone``, the
   computer's own where none is given: it is due (``full_refresh_due``, with ``full_days`` and
   ``full_time`` of the schedule file: none that ended ``done`` is on record, or the clock has
   reached ``full_time`` on the date of the last one's end plus ``full_days``, and it stays due
   until one ends ``done``); the newest ``full`` run does not hold it back
   (``full_held_back``: it ended ``failed`` less than 60 minutes ago, or ``cancelled`` with no
   ``full_time`` since); and the scheduler made fewer than three tries since the last
   ``full_time`` (``last_time``). Then it starts a ``full`` run as its own (``automatic``). It
   goes first, since it also records the day's prices.
2. **The day's price record** (``price_record_due``): it is due once the last regular session
   closed 30 minutes ago or more, while the next session has not opened, and while no ``price`` or
   ``full`` run that ended ``done`` started later than 20 minutes after that close: such a run
   read the close's quotes, which run 15 minutes behind. Once the next session opens the record of
   that close is given up. The newest ``price`` run on record, whoever started it, holds it back
   where it ended ``failed`` or ``interrupted`` less than 60 minutes ago, or where it started after
   this close and ended ``cancelled``; and the scheduler makes three tries for one close. Then it
   starts a ``price`` run as its own.
3. **The results check** (``schedule.results``), where the scheduler holds one: it is due
   (``ResultsCheck.due``: a ``full`` run that ended ``done`` is on record, and either no check is
   or 60 minutes passed since the last one ended). Then it runs it, handing it a stop that
   answers yes as the scheduler stops and once the switch is off, which the check asks before
   each page, each probe and its start, so a check under way when the switch goes off calls FMP
   no more and starts no refresh; the check starts a ``scoped`` refresh as the scheduler's own
   where it confirms a company. A check that raised is not run again for 60 minutes after its fault
   (``CHECK_EVERY``), held in memory, so a restart runs it again and a fault at its last step
   repeats none of its calls at each tick.

**The tries** of the full refresh and of the price record are counted in memory, the full
refresh's for one last ``full_time`` at a time and the price record's for one close at a time, so
the next ``full_time`` or close, and a restart, start the count again. The last ``full_time`` is
kept as a wall time, a date and time with no offset: the computer's clock reads each moment at the
offset of that moment, so after a clock change the same ``full_time`` is another instant, and is
still the same time of day, whose tries stand. A start that a running run
refused (``RefreshRunning``) is no try; a refusal before any record (a ``ValueError``: stored
settings the policy refuses) is one, and is logged once for that ``full_time`` or that close.

A tick never raises: what it meets is logged by its class alone, since its words could carry a key,
and the thread goes on. ``stop`` ends the thread, waiting a few seconds at most for a tick under
way; a tick after ``stop`` starts no run and runs no check.
"""

import logging
import sqlite3
import threading
from collections.abc import Callable
from contextlib import closing
from datetime import datetime, timedelta, tzinfo
from typing import Any

from fairband.refresh.worker import RefreshWorker
from fairband.schedule.full import RETRY_AFTER, full_held_back, full_refresh_due, last_time
from fairband.schedule.results import CHECK_EVERY, ResultsCheck
from fairband.schedule.session import LIVE_AFTER_CLOSE, Calendar
from fairband.schedule.values import ScheduleFile, time_of_day
from fairband.store.refreshes import RefreshRow, RefreshRunning, done_since, latest_of_kind

logger = logging.getLogger("fairband.schedule")

THREAD_NAME = "fairband-schedule"
# The seconds between two ticks.
TICK_S = 60.0
# The day's price record is due this long after a close.
DUE_AFTER_CLOSE = timedelta(minutes=30)
# The tries the scheduler makes for one close, and for one time of day of the full refresh.
TRIES = 3
# The seconds ``stop`` waits for a tick under way.
STOP_S = 5.0

_WAIT_AN_HOUR = frozenset({"failed", "interrupted"})


def price_record_due(conn: sqlite3.Connection, calendar: Calendar, now: datetime) -> bool:
    """Whether the day's price record is due at ``now``: the last close was 30 minutes ago or
    more, no session opened since, and no ``price`` or ``full`` run that ended ``done`` started
    later than 20 minutes after that close."""
    close = calendar.last_close(now)
    if now < close + DUE_AFTER_CLOSE or now >= calendar.next_open(close):
        return False
    # A run that started once the live window had closed read the close's quotes.
    return not done_since(conn, ("price", "full"), close + LIVE_AFTER_CLOSE)


class Scheduler:
    """Starts the full refresh, the day's price record and the results check on ``worker`` (see
    the module docstring). ``calendar`` gives the session's calendar, ``values`` the schedule file
    as it is now, ``clock`` the time and ``has_key`` whether there is an FMP key; ``results`` is
    the results check, none run without it; ``zone`` is the clock the full refresh's rule reads,
    the computer's own where it is ``None``; ``tick_s`` is the wait between two ticks."""

    def __init__(
        self,
        worker: RefreshWorker,
        conn_factory: Callable[[], sqlite3.Connection],
        calendar: Callable[[], Calendar],
        values: Callable[[], ScheduleFile],
        clock: Callable[[], datetime],
        has_key: bool,
        *,
        results: ResultsCheck | None = None,
        zone: tzinfo | None = None,
        tick_s: float = TICK_S,
    ) -> None:
        self._worker = worker
        self._conn_factory = conn_factory
        self._calendar = calendar
        self._values = values
        self._clock = clock
        self._has_key = has_key
        self._results = results
        self._zone = zone
        self._tick_s = tick_s
        self._stopping = threading.Event()
        self._thread: threading.Thread | None = None
        # The close the tries count for, the tries made for it, and whether a refusal was logged.
        self._close: datetime | None = None
        self._tries = 0
        self._refusal_logged = False
        # The same for the full refresh: the last time of day the tries count since, kept as a
        # wall time (a naive date and time). The computer's clock reads each moment at the offset
        # of that moment, so after a clock change the same 02:00 is another instant, and is still
        # the same time of day: compared as instants, it would start the count again.
        self._full_since: datetime | None = None
        self._full_tries = 0
        self._full_refusal_logged = False
        # When the results check last raised: none runs for ``CHECK_EVERY`` after it.
        self._check_raised_at: datetime | None = None

    def start(self) -> None:
        """Start the daemon thread: a tick at once, then one every ``tick_s`` until ``stop``."""
        thread = threading.Thread(target=self._loop, name=THREAD_NAME, daemon=True)
        self._thread = thread
        thread.start()

    def stop(self) -> None:
        """End the thread, waiting ``STOP_S`` at most for a tick under way; a tick after this
        starts no run and runs no check, and a check under way asks this stop."""
        self._stopping.set()
        thread = self._thread
        if thread is not None:
            thread.join(STOP_S)

    def tick(self) -> str | None:
        """Ask the three questions and act on the first that is due: the kind started
        (``"full"``, ``"price"``, or ``"scoped"`` by the results check), or ``None``. It never
        raises."""
        try:
            return self._tick()
        except Exception as exc:  # noqa: BLE001 - a tick never raises; the thread goes on
            # The class alone: what a tick meets could carry a key in its words.
            logger.warning("schedule: a tick failed with %s", type(exc).__name__)
            return None

    def _loop(self) -> None:
        """The thread: a tick, then one after each wait, until ``stop``."""
        self.tick()
        while not self._stopping.wait(self._tick_s):
            self.tick()

    def _tick(self) -> str | None:
        """The tick's questions in order (see the module docstring)."""
        if not self._has_key:
            return None
        values = self._values().values
        if not values["automatic"]:
            return None
        calendar = self._calendar()  # asked on each such tick, so the held calendar is the day's
        if self._worker.status() is not None:
            return None
        now = self._clock()
        if self._full_due(values, now):
            return self._start_full()
        if self._price_due(calendar, now):
            return self._start_price()
        results = self._results
        if results is not None and self._check_due(results, now):
            return self._run_check(results)
        return None

    def _full_due(self, values: dict[str, Any], now: datetime) -> bool:
        """Whether the scheduler starts the full refresh at ``now``: it is due, the newest ``full``
        run does not hold it back, and fewer than three tries were made since the last time of
        day. All three read ``now`` on the full refresh's clock."""
        # ``astimezone(None)`` is the computer's own clock, at its offset of that moment.
        local = now.astimezone(self._zone)
        at = time_of_day(values["full_time"])
        with closing(self._conn_factory()) as conn:
            if not full_refresh_due(conn, values["full_days"], at, local):
                return False
            newest = latest_of_kind(conn, "full")
        since = last_time(at, local).replace(tzinfo=None)  # a wall time: see ``_full_since``
        if self._full_since != since:
            self._full_since, self._full_tries, self._full_refusal_logged = since, 0, False
        return self._full_tries < TRIES and not full_held_back(newest, at, local)

    def _start_full(self) -> str | None:
        """Start the full refresh as the scheduler's own: ``"full"``, or ``None`` where a run is
        alive or the start was refused. Every start but one a running run refused is a try."""
        if self._stopping.is_set():
            return None
        self._full_tries += 1
        try:
            refresh_id = self._worker.start("full", automatic=True)
        except RefreshRunning:
            self._full_tries -= 1  # a run is alive: no try was made
            return None
        except ValueError as exc:
            if not self._full_refusal_logged:
                self._full_refusal_logged = True
                logger.warning("the full refresh was refused: %s", exc)
            return None
        logger.info("the full refresh started: refresh %d", refresh_id)
        return "full"

    def _price_due(self, calendar: Calendar, now: datetime) -> bool:
        """Whether the scheduler starts the day's price record at ``now``: it is due, the newest
        ``price`` run does not hold it back, and fewer than three tries were made for this
        close."""
        with closing(self._conn_factory()) as conn:
            if not price_record_due(conn, calendar, now):
                return False
            newest = latest_of_kind(conn, "price")
        close = calendar.last_close(now)
        if self._close != close:
            self._close, self._tries, self._refusal_logged = close, 0, False
        return self._tries < TRIES and not _holds_back(newest, close, now)

    def _start_price(self) -> str | None:
        """Start the price run as the scheduler's own: ``"price"``, or ``None`` where a run is
        alive or the start was refused. Every start but one a running run refused is a try."""
        if self._stopping.is_set():
            return None
        self._tries += 1
        try:
            refresh_id = self._worker.start("price", automatic=True)
        except RefreshRunning:
            self._tries -= 1  # a run is alive: no try was made
            return None
        except ValueError as exc:
            if not self._refusal_logged:
                self._refusal_logged = True
                logger.warning("the day's price record was refused: %s", exc)
            return None
        logger.info("the day's price record started: refresh %d", refresh_id)
        return "price"

    def _check_due(self, results: ResultsCheck, now: datetime) -> bool:
        """Whether the scheduler runs the results check at ``now``: no check raised in the last
        ``CHECK_EVERY``, and the check is due."""
        raised = self._check_raised_at
        if raised is not None and now < raised + CHECK_EVERY:
            return False
        return results.due(now)

    def _run_check(self, results: ResultsCheck) -> str | None:
        """Run the results check with the scheduler's own stop, which also answers yes once the
        switch is off: ``"scoped"`` where it started a refresh, else ``None``. What it raises holds
        it back ``CHECK_EVERY`` from the fault, and goes on to the tick, which logs it."""
        if self._stopping.is_set():
            return None
        try:
            refresh_id = results.run(self._check_stopped)
        except Exception:
            self._check_raised_at = self._clock()
            raise
        return None if refresh_id is None else "scoped"

    def _check_stopped(self) -> bool:
        """The stop the results check asks before each page, each probe and its start: the
        scheduler is stopping, or the switch ``automatic`` of the schedule file is off now."""
        return self._stopping.is_set() or not self._values().values["automatic"]


def _holds_back(newest: RefreshRow | None, close: datetime, now: datetime) -> bool:
    """Whether the newest price run holds the record back at ``now``: it ended ``failed`` or
    ``interrupted`` less than 60 minutes ago, or it started after ``close`` and was cancelled."""
    if newest is None:
        return False
    if newest.status in _WAIT_AN_HOUR and newest.finished_at is not None:
        return now < newest.finished_at + RETRY_AFTER
    return newest.status == "cancelled" and newest.started_at > close
