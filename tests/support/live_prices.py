"""The live prices' doubles (spec 2026-11-27 automatic refresh, 4.2), which the schedule tests and
the web tests share: a stub of the FMP client's one call, a clock the test moves, the schedule
file's values the test switches, the store's runs a test adds to, a finished run a test writes
over its own connection (``add_run``), a spawn that runs a read in line, and ``LivePrices`` over
them on the plain calendar. The clock starts inside the session of Wednesday 25 November 2026."""

import sqlite3
from collections.abc import Callable, Sequence
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.schedule.prices import LivePrices
from fairband.schedule.session import Calendar
from fairband.schedule.values import ScheduleFile
from fairband.store.db import connect, migrate
from fairband.store.refreshes import Finished, create_refresh, done_since, finish_refresh
from fairband.vendors.http import VendorError, VendorResponse

HOLD_S = 60.0  # the wait after a 429, as the policy's ``rate_limit_hold_s`` gives it
POLICY, METHOD = "fairband-policy-v1", "fairband-mechanical/0.1"


def at(text: str) -> datetime:
    """The time ``text`` in UTC."""
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


NOW = at("2026-11-25T15:00:00")  # 10:00 in New York, inside the session


class Stub:
    """The FMP client's ``quote_short``: it keeps the symbols of each call as they were asked,
    before FMP's form, and answers ``rows``, or raises ``fail`` where a test sets it."""

    def __init__(self, rows: list[dict[str, object]]) -> None:
        self.asked: list[list[str]] = []
        self.rows = rows
        self.fail: VendorError | None = None

    def quote_short(self, symbols: Sequence[str]) -> VendorResponse:
        self.asked.append(list(symbols))
        if self.fail is not None:
            raise self.fail
        return VendorResponse(200, self.rows, "", "batch-quote-short", NOW, 1)


class Clock:
    """The server's clock, which a test moves."""

    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


class Values:
    """The schedule file's values, which a test switches (``values.automatic = False``)."""

    def __init__(self) -> None:
        self.automatic = True
        self.price_seconds = 10
        self.full_days = 7
        self.full_time = "02:00"

    def __call__(self) -> ScheduleFile:
        return ScheduleFile(
            {
                "automatic": self.automatic,
                "price_seconds": self.price_seconds,
                "full_days": self.full_days,
                "full_time": self.full_time,
            },
            None,
        )


class Records:
    """The store's runs as ``serve`` hands them to the live prices (``__main__._schedule``): a
    migrated database at ``path``, to which a test adds runs (``run``); called with the time of a
    read, whether a ``price`` or ``full`` run that ended ``done`` started later than it."""

    def __init__(self, path: Path) -> None:
        self._path = path
        with closing(connect(path)) as conn:
            migrate(conn)

    def run(self, kind: str, started: datetime, status: Finished | None = "done") -> int:
        """A run of ``kind`` on record, started at ``started`` and ended ``status`` five minutes
        on; with no ``status``, still running."""
        with closing(connect(self._path)) as conn:
            refresh_id = create_refresh(
                conn, kind, None, POLICY, METHOD, started, EMPTY_SETTINGS_HASH
            )
            if status is not None:
                finish_refresh(conn, refresh_id, status, started + timedelta(minutes=5))
        return refresh_id

    def __call__(self, at: datetime) -> bool:
        with closing(connect(self._path)) as conn:
            return done_since(conn, ("price", "full"), at)


def add_run(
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


def never(at: datetime) -> bool:
    """A store with no run on record after any read."""
    return False


def in_line(work: Callable[[], None]) -> None:
    """A spawn that runs the read at once, on the caller's thread."""
    work()


def live_prices(
    stub: Stub | None,
    symbols: Sequence[str],
    clock: Clock,
    values: Values,
    spawn: Callable[[Callable[[], None]], None] = in_line,
    records: Callable[[datetime], bool] = never,
) -> LivePrices:
    """``LivePrices`` over ``stub`` for ``symbols`` on the plain calendar, a 429 waiting
    ``HOLD_S``, superseded where ``records`` holds a record of the prices after a read."""
    return LivePrices(
        stub,  # type: ignore[arg-type]
        lambda: symbols,
        Calendar,
        values,
        records,
        clock,
        hold_s=HOLD_S,
        spawn=spawn,
    )
