"""The live prices' doubles (spec 2026-11-27 automatic refresh, 4.2), which the schedule tests and
the web tests share: a stub of the FMP client's one call, a clock the test moves, the schedule
file's values the test switches, a spawn that runs a read in line, and ``LivePrices`` over them on
the plain calendar. The clock starts inside the session of Wednesday 25 November 2026."""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from fairband.schedule.prices import LivePrices
from fairband.schedule.session import Calendar
from fairband.schedule.values import ScheduleFile
from fairband.vendors.http import VendorError, VendorResponse

HOLD_S = 60.0  # the wait after a 429, as the policy's ``rate_limit_hold_s`` gives it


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

    def __call__(self) -> ScheduleFile:
        return ScheduleFile(
            {"automatic": self.automatic, "price_seconds": self.price_seconds}, None
        )


def in_line(work: Callable[[], None]) -> None:
    """A spawn that runs the read at once, on the caller's thread."""
    work()


def live_prices(
    stub: Stub | None,
    symbols: Sequence[str],
    clock: Clock,
    values: Values,
    spawn: Callable[[Callable[[], None]], None] = in_line,
) -> LivePrices:
    """``LivePrices`` over ``stub`` for ``symbols`` on the plain calendar, a 429 waiting
    ``HOLD_S``."""
    return LivePrices(
        stub,  # type: ignore[arg-type]
        lambda: symbols,
        Calendar,
        values,
        clock,
        hold_s=HOLD_S,
        spawn=spawn,
    )
