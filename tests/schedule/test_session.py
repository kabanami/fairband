"""The trading session's calendar (spec 2026-11-27 automatic refresh, 4.2 and 6): the regular
hours in New York's clock, the holidays and early closes FMP answers, the live window, the last
close and the next open, and the FMP answer asked once a New York day. The client is a stub and
the clock one the test moves."""

import threading
import time
from datetime import UTC, date, datetime, timedelta

import pytest

from fairband.schedule.session import Calendar, Session, Sessions, calendar_from
from fairband.vendors.http import VendorError, VendorResponse


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


HOLIDAYS = [
    {
        "exchange": "NASDAQ",
        "date": "2026-11-26",
        "name": "Thanksgiving Day",
        "isClosed": True,
        "adjOpenTime": None,
        "adjCloseTime": None,
    },
    {
        "exchange": "NASDAQ",
        "date": "2026-11-27",
        "name": "Thanksgiving (early close)",
        "isClosed": None,
        "adjOpenTime": None,
        "adjCloseTime": "13:00",
        "isFullyClosed": False,
    },
]

NOW = at("2026-11-27T15:00:00")  # 10:00 on 27 Nov in New York


class Stub:
    """The FMP client's one call the calendar makes: it keeps what each call asked and answers the
    ``rows`` (``HOLIDAYS`` unless a test sets them) whose date lies from ``start`` to ``end``, as
    FMP does, or raises ``fail`` where a test sets it."""

    def __init__(self) -> None:
        self.asked: list[tuple[str, date, date]] = []
        self.rows: list[dict[str, object]] = HOLIDAYS
        self.fail: VendorError | None = None

    @property
    def calls(self) -> int:
        return len(self.asked)

    def holidays(self, exchange: str, start: date, end: date) -> VendorResponse:
        self.asked.append((exchange, start, end))
        if self.fail is not None:
            raise self.fail
        rows = [row for row in self.rows if start <= date.fromisoformat(str(row["date"])) <= end]
        return VendorResponse(200, rows, "", "holidays-by-exchange", NOW, 1)


class Clock:
    """The server's clock, which a test moves."""

    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def stub() -> Stub:
    return Stub()


@pytest.fixture
def clock() -> Clock:
    return Clock()


def test_a_weekday_session_runs_0930_to_1600_in_new_york() -> None:
    assert Calendar().session_on(date(2026, 11, 25)) == Session(
        at("2026-11-25T14:30:00"), at("2026-11-25T21:00:00")
    )


def test_summer_time_moves_the_session_by_an_hour() -> None:
    assert Calendar().session_on(date(2026, 7, 1)) == Session(
        at("2026-07-01T13:30:00"), at("2026-07-01T20:00:00")
    )


def test_a_weekend_has_no_session() -> None:
    assert Calendar().session_on(date(2026, 11, 28)) is None


def test_fmp_s_answer_closes_a_holiday_and_ends_a_day_early() -> None:
    calendar = calendar_from(HOLIDAYS)
    assert calendar.session_on(date(2026, 11, 26)) is None
    assert calendar.session_on(date(2026, 11, 27)).closes == at("2026-11-27T18:00:00")


def test_an_answer_of_another_shape_gives_the_plain_calendar() -> None:
    assert calendar_from({"Error Message": "x"}).session_on(date(2026, 11, 26)) is not None


def test_live_reads_run_from_the_open_to_twenty_minutes_after_the_close() -> None:
    calendar = Calendar()
    assert calendar.live_day(at("2026-11-25T14:29:59")) is None
    assert calendar.live_day(at("2026-11-25T14:30:00")) == date(2026, 11, 25)
    assert calendar.live_day(at("2026-11-25T21:19:59")) == date(2026, 11, 25)
    assert calendar.live_day(at("2026-11-25T21:20:00")) is None


def test_the_last_close_and_the_next_open_skip_closed_days() -> None:
    calendar = calendar_from(HOLIDAYS)
    saturday = at("2026-11-28T12:00:00")
    assert calendar.last_close(saturday) == at("2026-11-27T18:00:00")
    assert calendar.next_open(saturday) == at("2026-11-30T14:30:00")
    assert calendar.last_close(at("2026-11-27T15:00:00")) == at("2026-11-25T21:00:00")


def test_a_close_is_its_own_last_close_and_the_next_open_comes_after_it() -> None:
    """The scheduler asks ``next_open`` of a close to learn whether a session opened since."""
    calendar = calendar_from(HOLIDAYS)
    close = at("2026-11-25T21:00:00")
    assert calendar.last_close(close) == close
    assert calendar.next_open(close) == at("2026-11-27T14:30:00")


def test_the_holidays_are_asked_once_a_new_york_day(stub: Stub, clock: Clock) -> None:
    sessions = Sessions(stub, clock)  # type: ignore[arg-type]
    sessions.calendar()
    sessions.calendar()
    assert stub.calls == 1
    clock.now = at("2026-11-28T06:00:00")  # the next New York day
    sessions.calendar()
    assert stub.calls == 2


def test_the_holidays_are_asked_of_nasdaq_from_seven_days_before_the_new_york_day_to_fourteen_after(
    stub: Stub, clock: Clock
) -> None:
    clock.now = at("2026-11-28T03:00:00")  # 22:00 on 27 Nov in New York
    calendar = Sessions(stub, clock).calendar()  # type: ignore[arg-type]
    assert stub.asked == [("NASDAQ", date(2026, 11, 20), date(2026, 12, 11))]
    assert calendar.session_on(date(2026, 11, 26)) is None


def test_an_early_close_of_the_last_days_keeps_its_hour_after_new_york_midnight(
    stub: Stub, clock: Clock
) -> None:
    clock.now = at("2026-11-28T17:00:00")  # Saturday
    calendar = Sessions(stub, clock).calendar()  # type: ignore[arg-type]
    assert calendar.last_close(clock.now) == at("2026-11-27T18:00:00")


def test_a_holiday_of_the_last_days_stays_closed_after_new_york_midnight(
    stub: Stub, clock: Clock
) -> None:
    stub.rows = [
        {
            "exchange": "NASDAQ",
            "date": "2027-01-18",
            "name": "Martin Luther King, Jr. Day",
            "isClosed": True,
            "adjOpenTime": None,
            "adjCloseTime": None,
        }
    ]
    clock.now = at("2027-01-19T06:00:00")  # 01:00 on Tuesday in New York
    calendar = Sessions(stub, clock).calendar()  # type: ignore[arg-type]
    assert calendar.last_close(clock.now) == at("2027-01-15T21:00:00")  # the Friday's


def test_a_failed_call_gives_the_plain_calendar_and_is_asked_again_an_hour_later(
    stub: Stub, clock: Clock
) -> None:
    stub.fail = VendorError("down", 503, True)
    sessions = Sessions(stub, clock)  # type: ignore[arg-type]
    assert sessions.calendar().session_on(date(2026, 11, 26)) is not None
    sessions.calendar()
    assert stub.calls == 1
    clock.now += timedelta(minutes=60)
    sessions.calendar()
    assert stub.calls == 2


def test_a_failed_call_keeps_the_held_calendar_while_it_covers_the_day(
    stub: Stub, clock: Clock
) -> None:
    """The final review: the answer asked on 27 Nov reaches from 20 Nov to 11 Dec. A call that
    fails on a later day keeps it while it still covers the New York day, Thanksgiving still
    closed, and the call is asked again an hour later."""
    sessions = Sessions(stub, clock)  # type: ignore[arg-type]
    sessions.calendar()
    stub.fail = VendorError("down", 503, True)
    clock.now = at("2026-12-11T15:00:00")  # 10:00 on 11 Dec in New York, the last day covered
    assert sessions.calendar().session_on(date(2026, 11, 26)) is None
    assert sessions.held().session_on(date(2026, 11, 26)) is None
    assert stub.calls == 2
    sessions.calendar()
    assert stub.calls == 2
    clock.now += timedelta(minutes=60)
    assert sessions.calendar().session_on(date(2026, 11, 26)) is None
    assert stub.calls == 3


def test_a_failed_call_gives_the_plain_calendar_once_the_held_one_no_longer_covers_the_day(
    stub: Stub, clock: Clock
) -> None:
    sessions = Sessions(stub, clock)  # type: ignore[arg-type]
    sessions.calendar()
    stub.fail = VendorError("down", 503, True)
    clock.now = at("2026-12-12T15:00:00")  # 12 Dec in New York, past the answer's 14 days
    assert sessions.calendar().session_on(date(2026, 11, 26)) is not None
    assert sessions.held().session_on(date(2026, 11, 26)) is not None


def test_the_held_calendar_is_the_plain_one_before_any_ask_and_calls_nothing(
    stub: Stub, clock: Clock
) -> None:
    """The live prices read the held calendar on a request's thread, so no request asks FMP."""
    sessions = Sessions(stub, clock)  # type: ignore[arg-type]
    assert sessions.held().session_on(date(2026, 11, 26)) is not None
    assert stub.calls == 0


def test_the_held_calendar_is_the_last_answer(stub: Stub, clock: Clock) -> None:
    sessions = Sessions(stub, clock)  # type: ignore[arg-type]
    sessions.calendar()
    assert sessions.held().session_on(date(2026, 11, 26)) is None
    clock.now = at("2026-11-28T06:00:00")  # the next New York day: the held one is not asked again
    assert sessions.held().session_on(date(2026, 11, 26)) is None
    assert stub.calls == 1


def test_the_held_calendar_does_not_wait_for_a_call_in_flight(stub: Stub, clock: Clock) -> None:
    """While the scheduler's ``calendar`` waits on FMP under the lock, ``held`` answers at once:
    the calendar it held before the call."""
    entered, release = threading.Event(), threading.Event()
    answer = stub.holidays

    def slow(exchange: str, start: date, end: date) -> VendorResponse:
        entered.set()
        release.wait(5)
        return answer(exchange, start, end)

    stub.holidays = slow  # type: ignore[method-assign]
    sessions = Sessions(stub, clock)  # type: ignore[arg-type]
    asking = threading.Thread(target=sessions.calendar, name="test-sessions-ask")
    asking.start()
    try:
        assert entered.wait(5)
        began = time.monotonic()
        held = sessions.held()
        assert time.monotonic() - began < 0.5
        assert held.session_on(date(2026, 11, 26)) is not None
    finally:
        release.set()
        asking.join(5)
    assert not asking.is_alive()
    assert sessions.held().session_on(date(2026, 11, 26)) is None


def test_no_client_gives_the_plain_calendar() -> None:
    assert (
        Sessions(None, lambda: at("2026-11-27T12:00:00")).calendar().session_on(date(2026, 11, 26))
    )
