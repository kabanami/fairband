"""The scheduler (spec 2026-11-27 automatic refresh, 4.1 and 4.3): one daemon thread inside the
server that asks, once as the server starts and then every 60 seconds, whether the day's price
record is due, and starts it on the server's ``RefreshWorker``, so the one-at-a-time rule holds.
It keeps no timer that counts a long wait: each tick reads the clock and the stored records, so a
sleep, a reboot or a stopped server only delays what is due. ``fairband serve`` starts it, and
``--no-schedule`` leaves it out; nothing else does.

**The day's price record** (``price_record_due``) is due once the last regular session closed 30
minutes ago or more, while the next session has not opened, and while no ``price`` or ``full`` run
that ended ``done`` started later than 20 minutes after that close: such a run read the close's
quotes, which run 15 minutes behind. Once the next session opens the record of that close is given
up.

**A tick** starts nothing where: the switch ``automatic`` of ``schedule.json`` is off; there is no
FMP key; a run is alive (``status``, or a ``RefreshRunning`` from the start, which is no try); the
record is not due; the newest ``price`` run on record, whoever started it, ended ``failed`` or
``interrupted`` less than 60 minutes ago; the scheduler made three tries for this close; or the
newest ``price`` run, started after this close, ended ``cancelled``. Else it starts a ``price`` run
as its own (``automatic``). The tries are counted in memory, for one close at a time, so a restart
starts the count again; a refusal before any record (a ``ValueError``: stored settings the policy
refuses) is a try, and is logged once for the close. With the switch on and a key, a tick asks its
``calendar`` first, whatever it then does, so the calendar the server holds stays the day's.

A tick never raises: what it meets is logged by its class alone, since its words could carry a key,
and the thread goes on. ``stop`` ends the thread, waiting a few seconds at most for a tick under
way; a tick after ``stop`` starts no run.
"""

import logging
import sqlite3
import threading
from collections.abc import Callable
from contextlib import closing
from datetime import datetime, timedelta

from fairband.refresh.worker import RefreshWorker
from fairband.schedule.session import LIVE_AFTER_CLOSE, Calendar
from fairband.schedule.values import ScheduleFile
from fairband.store.refreshes import RefreshRow, RefreshRunning, done_since, latest_of_kind

logger = logging.getLogger("fairband.schedule")

THREAD_NAME = "fairband-schedule"
# The seconds between two ticks.
TICK_S = 60.0
# The day's price record is due this long after a close.
DUE_AFTER_CLOSE = timedelta(minutes=30)
# A run that ended ``failed`` or ``interrupted`` holds the record back this long after its end.
RETRY_AFTER = timedelta(minutes=60)
# The tries the scheduler makes for one close.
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
    """Starts the day's price record on ``worker`` (see the module docstring). ``calendar`` gives
    the session's calendar, ``values`` the schedule file as it is now, ``clock`` the time and
    ``has_key`` whether there is an FMP key; ``tick_s`` is the wait between two ticks."""

    def __init__(
        self,
        worker: RefreshWorker,
        conn_factory: Callable[[], sqlite3.Connection],
        calendar: Callable[[], Calendar],
        values: Callable[[], ScheduleFile],
        clock: Callable[[], datetime],
        has_key: bool,
        *,
        tick_s: float = TICK_S,
    ) -> None:
        self._worker = worker
        self._conn_factory = conn_factory
        self._calendar = calendar
        self._values = values
        self._clock = clock
        self._has_key = has_key
        self._tick_s = tick_s
        self._stopping = threading.Event()
        self._thread: threading.Thread | None = None
        # The close the tries count for, the tries made for it, and whether a refusal was logged.
        self._close: datetime | None = None
        self._tries = 0
        self._refusal_logged = False

    def start(self) -> None:
        """Start the daemon thread: a tick at once, then one every ``tick_s`` until ``stop``."""
        thread = threading.Thread(target=self._loop, name=THREAD_NAME, daemon=True)
        self._thread = thread
        thread.start()

    def stop(self) -> None:
        """End the thread, waiting ``STOP_S`` at most for a tick under way; a tick after this
        starts no run."""
        self._stopping.set()
        thread = self._thread
        if thread is not None:
            thread.join(STOP_S)

    def tick(self) -> str | None:
        """Ask whether the day's price record is due and start it: the kind started, or ``None``.
        It never raises."""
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
        if not self._has_key or not self._values().values["automatic"]:
            return None
        calendar = self._calendar()  # asked on each such tick, so the held calendar is the day's
        if self._worker.status() is not None:
            return None
        now = self._clock()
        with closing(self._conn_factory()) as conn:
            if not price_record_due(conn, calendar, now):
                return None
            newest = latest_of_kind(conn, "price")
        close = calendar.last_close(now)
        if self._close != close:
            self._close, self._tries, self._refusal_logged = close, 0, False
        if self._tries >= TRIES or _holds_back(newest, close, now):
            return None
        return self._start_price()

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


def _holds_back(newest: RefreshRow | None, close: datetime, now: datetime) -> bool:
    """Whether the newest price run holds the record back at ``now``: it ended ``failed`` or
    ``interrupted`` less than 60 minutes ago, or it started after ``close`` and was cancelled."""
    if newest is None:
        return False
    if newest.status in _WAIT_AN_HOUR and newest.finished_at is not None:
        return now < newest.finished_at + RETRY_AFTER
    return newest.status == "cancelled" and newest.started_at > close
