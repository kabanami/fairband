"""The results check's records: one row a check that ended, and one row a filing that made a
company a candidate, with the outcome each candidate reached (spec 2026-11-27 automatic refresh,
4.4)."""

import sqlite3
from datetime import UTC, date, datetime, timedelta

import pytest

from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.store.refreshes import Finished, create_refresh, finish_refresh
from fairband.store.results import (
    Candidate,
    CheckRow,
    Outcome,
    add_candidates,
    candidates,
    drop,
    last_check,
    mark_probed,
    newest_accepted,
    record_check,
    set_refresh,
    settle_refreshes,
)

T0 = datetime(2026, 12, 1, 15, 0, tzinfo=UTC)
POLICY, METHOD = "fairband-policy-v1", "fairband-mechanical/0.1"


def _check(start: datetime) -> CheckRow:
    """A check that started at ``start`` and ended two minutes after."""
    return CheckRow(
        0,
        start,
        start + timedelta(minutes=2),
        date(2026, 11, 30),
        date(2026, 12, 1),
        63,
        4,
        1,
        None,
        None,
    )


def test_no_check_on_record_answers_none(conn: sqlite3.Connection) -> None:
    assert last_check(conn) is None


def test_the_last_check_is_the_one_that_ended_last(conn: sqlite3.Connection) -> None:
    for hour in (0, 1):
        record_check(conn, _check(T0 + timedelta(hours=hour)))
    found = last_check(conn)
    assert found is not None and found.finished_at == T0 + timedelta(hours=1, minutes=2)


def test_a_check_reads_back_as_recorded_under_the_id_it_was_given(
    conn: sqlite3.Connection,
) -> None:
    """The row's own id is not read: the store gives one. The dates, the run it started and the
    class of the fault that ended it read back as written."""
    check = CheckRow(
        7,
        T0,
        T0 + timedelta(seconds=30, microseconds=250000),
        date(2026, 11, 28),
        date(2026, 12, 1),
        250,
        30,
        2,
        41,
        "VendorError",
    )
    check_id = record_check(conn, check)
    assert check_id != 7
    assert last_check(conn) == CheckRow(
        check_id,
        T0,
        T0 + timedelta(seconds=30, microseconds=250000),
        date(2026, 11, 28),
        date(2026, 12, 1),
        250,
        30,
        2,
        41,
        "VendorError",
    )


def test_a_filing_on_record_is_not_added_again(conn: sqlite3.Connection) -> None:
    row = ("ACME", "2026-11-30 16:05:00", "8-K")
    assert add_candidates(conn, [row], T0) == 1
    assert add_candidates(conn, [row, ("ACME", "2026-12-01 07:00:00", "10-Q")], T0) == 1
    assert newest_accepted(conn) == {"ACME": "2026-12-01 07:00:00"}


def test_a_new_filing_waits_unprobed_with_no_refresh(conn: sqlite3.Connection) -> None:
    add_candidates(conn, [("ACME", "2026-12-01 07:00:00", "10-Q")], T0)
    assert candidates(conn, "waiting") == [
        Candidate("ACME", "2026-12-01 07:00:00", "10-Q", T0, None, "waiting", None)
    ]


def test_the_newest_filing_of_a_company_counts_whatever_its_outcome(
    conn: sqlite3.Connection,
) -> None:
    add_candidates(
        conn,
        [("ACME", "2026-11-28 07:00:00", "8-K"), ("BOLT", "2026-11-29 07:00:00", "10-Q")],
        T0,
    )
    drop(conn, [("ACME", "2026-11-28 07:00:00")])
    mark_probed(conn, "BOLT", T0, confirmed=True)
    assert newest_accepted(conn) == {"ACME": "2026-11-28 07:00:00", "BOLT": "2026-11-29 07:00:00"}


def test_a_probe_that_confirms_moves_every_waiting_row_of_the_company(
    conn: sqlite3.Connection,
) -> None:
    add_candidates(
        conn,
        [
            ("ACME", "2026-11-30 16:05:00", "8-K"),
            ("ACME", "2026-12-01 07:00:00", "10-Q"),
            ("BOLT", "2026-12-01 07:30:00", "10-Q"),
        ],
        T0,
    )
    mark_probed(conn, "ACME", T0, confirmed=True)
    mark_probed(conn, "BOLT", T0, confirmed=False)
    assert [c.symbol for c in candidates(conn, "confirmed")] == ["ACME", "ACME"]
    assert [(c.symbol, c.last_probed_at) for c in candidates(conn, "waiting")] == [("BOLT", T0)]


def test_a_row_never_probed_comes_first(conn: sqlite3.Connection) -> None:
    add_candidates(conn, [("ACME", "2026-12-01 07:00:00", "10-Q")], T0)
    mark_probed(conn, "ACME", T0, confirmed=False)
    add_candidates(conn, [("BOLT", "2026-11-30 07:30:00", "10-Q")], T0)
    assert [c.symbol for c in candidates(conn, "waiting")] == ["BOLT", "ACME"]


def test_a_probe_and_a_drop_move_only_the_waiting_rows(conn: sqlite3.Connection) -> None:
    """ACME's first filing was confirmed; a later probe that finds nothing and a drop of its key
    leave it as it was, and move the filing that waits."""
    add_candidates(conn, [("ACME", "2026-11-30 16:05:00", "8-K")], T0)
    mark_probed(conn, "ACME", T0, confirmed=True)
    add_candidates(conn, [("ACME", "2026-12-01 07:00:00", "10-Q")], T0)
    later = T0 + timedelta(hours=1)
    mark_probed(conn, "ACME", later, confirmed=False)
    drop(conn, [("ACME", "2026-11-30 16:05:00"), ("ACME", "2026-12-01 07:00:00")])
    [confirmed] = candidates(conn, "confirmed")
    assert (confirmed.accepted_at, confirmed.last_probed_at) == ("2026-11-30 16:05:00", T0)
    [dropped] = candidates(conn, "dropped")
    assert (dropped.accepted_at, dropped.last_probed_at) == ("2026-12-01 07:00:00", later)
    assert candidates(conn, "waiting") == []


def test_a_refresh_is_written_to_the_confirmed_rows_that_hold_none(
    conn: sqlite3.Connection,
) -> None:
    """ACME's first confirmed filing went into run 7; its second and BOLT's go into run 8, and
    CODA's filing, which waits, goes into none."""
    add_candidates(conn, [("ACME", "2026-11-30 16:05:00", "8-K")], T0)
    mark_probed(conn, "ACME", T0, confirmed=True)
    set_refresh(conn, ["ACME"], 7)
    add_candidates(
        conn,
        [
            ("ACME", "2026-12-01 07:00:00", "10-Q"),
            ("BOLT", "2026-12-01 07:30:00", "10-Q"),
            ("CODA", "2026-12-01 08:00:00", "10-Q"),
        ],
        T0,
    )
    mark_probed(conn, "ACME", T0, confirmed=True)
    mark_probed(conn, "BOLT", T0, confirmed=True)
    set_refresh(conn, ["ACME", "BOLT", "CODA"], 8)
    assert [(c.symbol, c.accepted_at, c.refresh_id) for c in candidates(conn, "confirmed")] == [
        ("ACME", "2026-11-30 16:05:00", 7),
        ("ACME", "2026-12-01 07:00:00", 8),
        ("BOLT", "2026-12-01 07:30:00", 8),
    ]
    assert [c.refresh_id for c in candidates(conn, "waiting")] == [None]


@pytest.mark.parametrize(
    ("status", "outcome", "kept"),
    [
        ("done", "refreshed", True),
        ("failed", "confirmed", False),
        ("cancelled", "confirmed", False),
        ("interrupted", "confirmed", False),
    ],
)
def test_a_started_refresh_settles_its_rows_by_how_it_ended(
    conn: sqlite3.Connection, status: Finished, outcome: Outcome, kept: bool
) -> None:
    add_candidates(conn, [("ACME", "2026-12-01 07:00:00", "10-Q")], T0)
    mark_probed(conn, "ACME", T0, confirmed=True)
    refresh_id = create_refresh(conn, "scoped", ["ACME"], POLICY, METHOD, T0, EMPTY_SETTINGS_HASH)
    set_refresh(conn, ["ACME"], refresh_id)
    settle_refreshes(conn)  # the run is alive: nothing moves
    assert candidates(conn, "confirmed")[0].refresh_id == refresh_id
    finish_refresh(conn, refresh_id, status, T0)
    settle_refreshes(conn)
    (row,) = candidates(conn, outcome)
    assert (row.refresh_id == refresh_id) is kept


def test_a_refresh_not_on_record_is_taken_off(conn: sqlite3.Connection) -> None:
    """A run the store does not hold did not end done: the row stays confirmed, with no run, so
    the next check starts one."""
    add_candidates(conn, [("ACME", "2026-12-01 07:00:00", "10-Q")], T0)
    mark_probed(conn, "ACME", T0, confirmed=True)
    set_refresh(conn, ["ACME"], 99)
    settle_refreshes(conn)
    [row] = candidates(conn, "confirmed")
    assert row.refresh_id is None
    assert candidates(conn, "refreshed") == []


def test_drop_moves_the_waiting_rows_named(conn: sqlite3.Connection) -> None:
    add_candidates(conn, [("ACME", "2026-11-28 07:00:00", "8-K")], T0)
    drop(conn, [("ACME", "2026-11-28 07:00:00")])
    assert [c.symbol for c in candidates(conn, "dropped")] == ["ACME"]
