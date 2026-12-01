"""The full refresh's rule (spec 2026-11-27 automatic refresh, 4.1 and 4.5): when a full refresh is
due, with its days counted by the calendar of the computer's clock, and when the newest full run on
record holds it back. The store is a migrated database the tests write runs to; the computer's
clock is a fixed zone three hours east of UTC, so no test reads the computer's own."""

import sqlite3
from datetime import datetime, time, timedelta, timezone

import pytest
from support.live_prices import add_run, at

from fairband.schedule.full import full_held_back, full_refresh_due, last_time
from fairband.store.refreshes import Finished, latest_of_kind

ZONE = timezone(timedelta(hours=3))
T = time(2, 0)


def local(text: str) -> datetime:
    """The time ``text`` on the computer's clock, three hours east of UTC."""
    return datetime.fromisoformat(text).replace(tzinfo=ZONE)


def test_a_store_with_no_full_refresh_is_due_at_any_time(conn: sqlite3.Connection) -> None:
    assert full_refresh_due(conn, 7, T, local("2026-12-01T00:10")) is True


def test_a_failed_first_pull_does_not_count_as_one(conn: sqlite3.Connection) -> None:
    add_run(conn, "full", started=local("2026-12-01T00:10"), status="failed")
    assert full_refresh_due(conn, 7, T, local("2026-12-01T00:30")) is True


@pytest.mark.parametrize(
    ("now", "due"),
    [
        ("2026-12-08T01:59", False),
        ("2026-12-08T02:00", True),
        ("2026-12-07T23:00", False),
        ("2026-12-09T01:00", True),  # 02:00 of 8 December has passed: due until one ends done
        ("2026-12-09T02:00", True),
        ("2026-12-20T14:00", True),
    ],
)
def test_a_refresh_that_ended_at_02_25_is_due_seven_dates_later_at_02_00(
    conn: sqlite3.Connection, now: str, due: bool
) -> None:
    add_run(
        conn,
        "full",
        started=local("2026-12-01T02:00"),
        status="done",
        finished=local("2026-12-01T02:25"),
    )
    assert full_refresh_due(conn, 7, T, local(now)) is due


@pytest.mark.parametrize(
    ("now", "due"),
    [
        ("2026-11-25T09:00", False),
        ("2026-11-25T18:00", False),
        ("2026-11-25T22:00", False),
        ("2026-11-26T09:00", True),
        ("2026-11-30T18:00", True),
    ],
)
def test_a_server_that_is_off_at_the_time_of_day_starts_it_the_morning_after(
    conn: sqlite3.Connection, now: str, due: bool
) -> None:
    """A computer that is on in the day alone, with the time of day at 23:00: the moment 23:00 of
    the due date passed while it was off, so the refresh is due at its first tick after it."""
    add_run(
        conn,
        "full",
        started=local("2026-11-18T23:00"),
        status="done",
        finished=local("2026-11-18T23:25"),
    )
    assert full_refresh_due(conn, 7, time(23, 0), local(now)) is due


def test_the_end_s_date_is_read_on_the_local_clock(conn: sqlite3.Connection) -> None:
    # 23:30 UTC on 30 Nov is 02:30 on 1 Dec at UTC+3
    add_run(
        conn,
        "full",
        started=at("2026-11-30T23:00:00"),
        status="done",
        finished=at("2026-11-30T23:30:00"),
    )
    assert full_refresh_due(conn, 7, T, local("2026-12-07T02:00")) is False
    assert full_refresh_due(conn, 7, T, local("2026-12-08T02:00")) is True


def test_a_time_in_the_hour_the_clock_skips_starts_once_after_it(
    conn: sqlite3.Connection,
) -> None:
    add_run(conn, "full", started=local("2026-12-01T02:00"), status="done")
    half_past = time(2, 30)
    assert full_refresh_due(conn, 7, half_past, local("2026-12-08T01:59")) is False
    assert full_refresh_due(conn, 7, half_past, local("2026-12-08T03:00")) is True
    add_run(conn, "full", started=local("2026-12-08T03:00"), status="done")
    assert full_refresh_due(conn, 7, half_past, local("2026-12-08T03:01")) is False


def test_last_time_is_today_s_or_yesterday_s() -> None:
    assert last_time(T, local("2026-12-01T02:00")) == local("2026-12-01T02:00")
    assert last_time(T, local("2026-12-01T01:59")) == local("2026-11-30T02:00")


@pytest.mark.parametrize(
    ("status", "minutes", "held"),
    [("failed", 59, True), ("failed", 60, False), ("interrupted", 1, False), ("done", 1, False)],
)
def test_a_failed_run_holds_the_refresh_back_an_hour(
    conn: sqlite3.Connection, status: Finished, minutes: int, held: bool
) -> None:
    end = local("2026-12-01T02:10")
    add_run(conn, "full", started=end, status=status)
    newest = latest_of_kind(conn, "full")
    assert full_held_back(newest, T, end + timedelta(minutes=minutes)) is held


def test_a_cancelled_run_holds_it_back_until_the_next_time_of_day(
    conn: sqlite3.Connection,
) -> None:
    add_run(conn, "full", started=local("2026-12-01T02:10"), status="cancelled")
    newest = latest_of_kind(conn, "full")
    assert full_held_back(newest, T, local("2026-12-02T01:59")) is True
    assert full_held_back(newest, T, local("2026-12-02T02:00")) is False


def test_no_run_on_record_holds_nothing_back() -> None:
    assert full_held_back(None, T, local("2026-12-01T02:00")) is False
