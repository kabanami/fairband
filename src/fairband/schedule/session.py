"""The trading session's calendar (spec 2026-11-27 automatic refresh, 4.2 and 6): when the US
regular session opens and closes on a day, with the holidays and the early closes FMP answers.

The regular session runs from 09:30 to 16:00 in New York, Monday to Friday. The zone comes from
``tzdata``, a dependency, since Windows holds no time zone database for Python. ``Calendar`` takes
the days the market is closed and the days it closes early; one with neither is the plain
calendar, which the server goes by where FMP's answer cannot be had. Every time it answers is aware
and in UTC.

``calendar_from`` reads FMP's ``holidays-by-exchange``, a list of rows: a row whose ``isClosed`` is
true closes its ``date``, and a row with an ``adjCloseTime`` (``13:00``, New York's clock) ends its
day then. A row of any other shape leaves its day plain, and an answer that is no list gives the
plain calendar.

``Sessions`` holds the calendar for the server: FMP's answer from 7 days before the New York day to
14 days after it, asked once a New York day, so a close of the last days keeps its holiday or its
early hour after New York's midnight. Where the call fails it keeps the answer it holds while that
still covers the New York day, else gives the plain calendar, and asks again an hour later; with no
client it gives the plain calendar and calls nothing. ``calendar`` may
call FMP and is the scheduler's alone; ``held`` answers the calendar held now with no call and no
wait, for the live prices, which read it on a request's thread.
"""

import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fairband.vendors.fmp import Fmp
from fairband.vendors.http import VendorError

NEW_YORK = ZoneInfo("America/New_York")
# The exchange whose holidays FMP is asked for; NYSE keeps the same days.
EXCHANGE = "NASDAQ"
# The regular session in New York's clock.
OPENS = time(9, 30)
CLOSES = time(16, 0)
# Quotes run 15 minutes behind, so a live read is allowed for this long after a close.
LIVE_AFTER_CLOSE = timedelta(minutes=20)
# FMP is asked for the holidays from this long before the New York day, so a close of the last
# days keeps its holiday or its early hour, to this long after it.
HOLIDAYS_BEHIND = timedelta(days=7)
HOLIDAYS_AHEAD = timedelta(days=14)
# A failed call is asked again this long after it.
RETRY_AFTER = timedelta(minutes=60)

_SATURDAY = 5  # ``date.weekday``: Monday is 0


@dataclass(frozen=True)
class Session:
    """One day's regular session: its open and its close, aware, in UTC."""

    opens: datetime
    closes: datetime


class Calendar:
    """The regular session of each day: Monday to Friday, 09:30 to 16:00 in New York, but for the
    ``closed`` days, which have none, and the ``early`` days, which close at their time in New
    York's clock."""

    def __init__(
        self, closed: frozenset[date] = frozenset(), early: Mapping[date, time] | None = None
    ) -> None:
        self._closed = closed
        self._early = dict(early or {})

    def session_on(self, day: date) -> Session | None:
        """``day``'s session; ``None`` on a weekend and on a day the market is closed."""
        if day.weekday() >= _SATURDAY or day in self._closed:
            return None
        return Session(_utc(day, OPENS), _utc(day, self._early.get(day, CLOSES)))

    def live_day(self, now: datetime) -> date | None:
        """The day of the session that is open at ``now``, or closed for less than 20 minutes;
        ``None`` at any other time."""
        day = _new_york_day(now)
        session = self.session_on(day)
        if session is not None and session.opens <= now < session.closes + LIVE_AFTER_CLOSE:
            return day
        return None

    def last_close(self, now: datetime) -> datetime:
        """The newest close at or before ``now``, over weekends and closed days."""
        day = _new_york_day(now)
        while (session := self.session_on(day)) is None or session.closes > now:
            day -= timedelta(days=1)
        return session.closes

    def next_open(self, now: datetime) -> datetime:
        """The first open after ``now``, over weekends and closed days."""
        day = _new_york_day(now)
        while (session := self.session_on(day)) is None or session.opens <= now:
            day += timedelta(days=1)
        return session.opens


def calendar_from(payload: object) -> Calendar:
    """The calendar of FMP's ``holidays-by-exchange`` answer: the days it closes and the days it
    ends early. A row of another shape leaves its day plain; an answer that is no list gives the
    plain calendar."""
    if not isinstance(payload, list):
        return Calendar()
    closed: set[date] = set()
    early: dict[date, time] = {}
    for row in payload:
        if not isinstance(row, dict):
            continue
        day = _iso(row.get("date"), date.fromisoformat)
        if day is None:
            continue
        if row.get("isClosed") is True:
            closed.add(day)
        elif (closes := _iso(row.get("adjCloseTime"), time.fromisoformat)) is not None:
            early[day] = closes
    return Calendar(frozenset(closed), early)


class Sessions:
    """The calendar the server goes by. It asks FMP from 7 days before the New York day to 14 days
    after it and holds the answer for that day; a call that fails keeps the answer held while it
    covers the New York day, else gives the plain calendar, until it is asked again, an hour
    later; with no client it is the plain calendar. One lock, so several threads may ask."""

    def __init__(self, fmp: Fmp | None, clock: Callable[[], datetime]) -> None:
        self._fmp = fmp
        self._clock = clock
        self._lock = threading.Lock()
        self._calendar = Calendar()
        # The New York day of the answer held, and the time a failed call is asked again.
        self._day: date | None = None
        self._retry_at: datetime | None = None

    def calendar(self) -> Calendar:
        """The calendar at the clock's time, FMP asked first where the held one is due again."""
        with self._lock:
            if self._fmp is not None:
                now = self._clock()
                if self._due(now):
                    self._ask(self._fmp, now)
            return self._calendar

    def held(self) -> Calendar:
        """The calendar held now, the plain one before any answer: no FMP call, and no wait for a
        ``calendar`` call in flight, so a request's thread may read it."""
        # One attribute read, whole under the interpreter: no lock is taken.
        return self._calendar

    def _due(self, now: datetime) -> bool:
        """Whether FMP is asked at ``now``: an hour after a failed call, else on a new day."""
        if self._retry_at is not None:
            return now >= self._retry_at
        return self._day != _new_york_day(now)

    def _ask(self, fmp: Fmp, now: datetime) -> None:
        """Ask FMP for the holidays around ``now``'s New York day and hold the calendar it gives.
        Where the call fails, the answer held stays while it covers that day, the days it was
        asked for, else the plain calendar takes its place; either way it is asked again an hour
        later."""
        day = _new_york_day(now)
        try:
            response = fmp.holidays(EXCHANGE, day - HOLIDAYS_BEHIND, day + HOLIDAYS_AHEAD)
        except VendorError:
            self._retry_at = now + RETRY_AFTER
            held = self._day
            if held is None or not held - HOLIDAYS_BEHIND <= day <= held + HOLIDAYS_AHEAD:
                self._calendar, self._day = Calendar(), None
            return
        self._calendar, self._day, self._retry_at = calendar_from(response.json), day, None


def _new_york_day(now: datetime) -> date:
    """The day in New York at the aware time ``now``."""
    return now.astimezone(NEW_YORK).date()


def _utc(day: date, at: time) -> datetime:
    """The time ``at`` of New York's clock on ``day``, in UTC."""
    return datetime.combine(day, at, NEW_YORK).astimezone(UTC)


def _iso[T](value: object, parse: Callable[[str], T]) -> T | None:
    """``value`` read by ``parse`` where it is a string that ``parse`` reads, else ``None``."""
    if not isinstance(value, str):
        return None
    try:
        return parse(value)
    except ValueError:
        return None
