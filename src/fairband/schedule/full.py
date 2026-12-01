"""The full refresh's rule (spec 2026-11-27 automatic refresh, 4.1 and 4.5), which calls nothing and
reads no clock: the scheduler hands it ``now``, aware and on the computer's local clock, and the
time of day ``at`` of the schedule file.

**Due** (``full_refresh_due``): no ``full`` run that ended ``done`` is on record, so a new install's
first tick starts the first pull; or the computer's local clock has reached the time of day ``at``
on the date of the last one's end plus the days between full refreshes; from that moment it stays
due until one ends ``done``. Days are counted by the calendar, so a run that ended at 02:25 is due
again at 02:00 seven dates later; a server that was off or asleep at ``at`` starts it at its next
tick, whatever the time of day then.

**Held back** (``full_held_back``): the newest ``full`` run, whoever started it, ended ``failed``
less than ``RETRY_AFTER`` (60 minutes) ago; or it ended ``cancelled`` and no ``at`` came since its
end (``last_time``). One that ended ``interrupted`` holds nothing back: the server marks a run so
only as it starts again, and an interrupted first pull is due again at that start.

Dates and times are compared as wall values of ``now``'s own clock, a stored end read on it
(``finished_at.astimezone(now.tzinfo)``); nothing here asks the computer for its zone.
"""

import sqlite3
from datetime import datetime, time, timedelta

from fairband.store.refreshes import RefreshRow, latest_full_refresh

# A full run that ended ``failed`` holds the refresh back this long after its end.
RETRY_AFTER = timedelta(minutes=60)


def last_time(at: time, now: datetime) -> datetime:
    """The latest moment at the wall time ``at``, of today or of yesterday, that is not after
    ``now``; both days and the result are on ``now``'s clock."""
    today = datetime.combine(now.date(), at, tzinfo=now.tzinfo)
    if today <= now:
        return today
    return datetime.combine(now.date() - timedelta(days=1), at, tzinfo=now.tzinfo)


def full_refresh_due(conn: sqlite3.Connection, days: int, at: time, now: datetime) -> bool:
    """Whether a full refresh is due at ``now``: none that ended ``done`` is on record; or
    ``now`` has reached ``at`` on the date of the last one's end, read on ``now``'s clock, plus
    ``days``, and so stays due until one ends ``done``."""
    last = latest_full_refresh(conn)
    if last is None:
        return True
    end = last.finished_at or last.started_at  # a run that ended ``done`` has its end
    due_on = end.astimezone(now.tzinfo).date() + timedelta(days=days)
    return (now.date(), now.time()) >= (due_on, at)


def full_held_back(newest: RefreshRow | None, at: time, now: datetime) -> bool:
    """Whether ``newest``, the newest ``full`` run on record, holds the refresh back at ``now``:
    it ended ``failed`` less than 60 minutes ago, or it ended ``cancelled`` and no ``at`` came
    since its end. One that ended ``interrupted`` or ``done``, or none, holds nothing back."""
    if newest is None or newest.finished_at is None:
        return False
    if newest.status == "failed":
        return now < newest.finished_at + RETRY_AFTER
    if newest.status == "cancelled":
        return last_time(at, now) <= newest.finished_at.astimezone(now.tzinfo)
    return False
