import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from fairband.engine.classifier import Deciles
from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.store.refreshes import (
    Finished,
    ItemRow,
    RefreshRow,
    RefreshRunning,
    create_refresh,
    current_refresh,
    done_since,
    finish_refresh,
    items,
    latest_deciles,
    latest_full_refresh,
    latest_of_kind,
    latest_refresh,
    latest_shown_refresh,
    mark_interrupted,
    recent_refreshes,
    save_deciles,
    set_stage,
    upsert_item,
)

T0 = datetime(2026, 11, 1, 9, 30, tzinfo=UTC)
T1 = T0 + timedelta(minutes=5)
POLICY, METHOD = "fairband-policy-v1", "fairband-mechanical/0.1"


def _start(conn: sqlite3.Connection, kind: str = "full", symbols: list[str] | None = None) -> int:
    return create_refresh(conn, kind, symbols, POLICY, METHOD, T0, EMPTY_SETTINGS_HASH)


def test_create_refresh_and_latest_refresh(conn: sqlite3.Connection) -> None:
    assert latest_refresh(conn) is None
    full = _start(conn)
    finish_refresh(conn, full, "done", T1)
    scoped = _start(conn, "scoped", ["MSFT", "BRK.B"])
    assert not conn.in_transaction
    assert latest_refresh(conn) == RefreshRow(
        id=scoped,
        kind="scoped",
        symbols=("MSFT", "BRK.B"),
        status="running",
        stage=None,
        started_at=T0,
        finished_at=None,
        policy_version=POLICY,
        method_version=METHOD,
        settings_hash=EMPTY_SETTINGS_HASH,
        calibration=None,
        message=None,
    )
    stored = conn.execute("select symbols from refreshes order by id").fetchall()
    assert [r[0] for r in stored] == [None, '["MSFT", "BRK.B"]']


def test_create_refresh_records_the_settings_hash(conn: sqlite3.Connection) -> None:
    refresh_id = create_refresh(conn, "revalue", None, POLICY, METHOD, T0, "abc")
    row = latest_refresh(conn)
    assert row is not None and (row.id, row.settings_hash) == (refresh_id, "abc")
    assert conn.execute("select settings_hash from refreshes").fetchone()[0] == "abc"


def test_create_refresh_refuses_while_one_runs(conn: sqlite3.Connection) -> None:
    running = _start(conn)
    with pytest.raises(RefreshRunning) as refused:
        _start(conn, "scoped", ["AAPL"])
    assert refused.value.refresh_id == running
    assert not conn.in_transaction
    assert conn.execute("select count(*) from refreshes").fetchone()[0] == 1
    finish_refresh(conn, running, "cancelled", T1)
    assert _start(conn) == running + 1


def test_set_stage_and_current_refresh(conn: sqlite3.Connection) -> None:
    assert current_refresh(conn) is None
    refresh_id = _start(conn)
    set_stage(conn, refresh_id, "fetch")
    current = current_refresh(conn)
    assert current is not None and (current.id, current.stage) == (refresh_id, "fetch")
    finish_refresh(conn, refresh_id, "failed", T1, message="universe call failed")
    assert current_refresh(conn) is None


def test_finish_refresh_records_the_outcome(conn: sqlite3.Connection) -> None:
    refresh_id = _start(conn)
    calibration = {"phases": {"Mature Growth": 2}, "valued": 2, "total": 3, "share": 0.1 + 0.2}
    finish_refresh(conn, refresh_id, "done", T1, message="3 companies", calibration=calibration)
    row = latest_refresh(conn)
    assert row is not None
    assert (row.status, row.finished_at, row.message) == ("done", T1, "3 companies")
    assert row.calibration == calibration
    stored = conn.execute("select finished_at, calibration from refreshes").fetchone()
    assert stored[0] == "2026-11-01T09:35:00+00:00" and stored[1].startswith('{"phases"')


def test_set_stage_and_finish_refuse_an_unknown_refresh(conn: sqlite3.Connection) -> None:
    with pytest.raises(ValueError, match="no refresh 7"):
        set_stage(conn, 7, "fetch")
    with pytest.raises(ValueError, match="no refresh 7"):
        finish_refresh(conn, 7, "done", T1)
    assert not conn.in_transaction


def test_upsert_item_and_items(conn: sqlite3.Connection) -> None:
    first = _start(conn)
    upsert_item(conn, first, "MSFT", "pending", None, T0)
    upsert_item(conn, first, "AAPL", "pending", None, T0)
    upsert_item(conn, first, "AAPL", "failed", "data fetch failed: quote", T1)
    finish_refresh(conn, first, "done", T1)
    other = _start(conn)
    upsert_item(conn, other, "AAPL", "valued", None, T1)
    assert not conn.in_transaction
    assert items(conn, first) == [
        ItemRow(first, "AAPL", "failed", "data fetch failed: quote", T1),
        ItemRow(first, "MSFT", "pending", None, T0),
    ]
    assert items(conn, other) == [ItemRow(other, "AAPL", "valued", None, T1)]
    assert items(conn, other + 1) == []


def test_mark_interrupted_flips_running(conn: sqlite3.Connection) -> None:
    done = _start(conn)
    finish_refresh(conn, done, "done", T1)
    stale = _start(conn)
    set_stage(conn, stale, "fetch")
    at = T0 + timedelta(hours=2)
    assert mark_interrupted(conn, at) == 1
    assert not conn.in_transaction
    row = latest_refresh(conn)
    assert row is not None and (row.id, row.status, row.finished_at) == (stale, "interrupted", at)
    assert row.stage == "fetch"
    finished = conn.execute("select status, finished_at from refreshes where id = ?", (done,))
    assert tuple(finished.fetchone()) == ("done", "2026-11-01T09:35:00+00:00")
    assert current_refresh(conn) is None
    assert mark_interrupted(conn, at) == 0


def test_save_deciles_and_latest_deciles(conn: sqlite3.Connection) -> None:
    assert latest_deciles(conn) is None
    first = _start(conn)
    save_deciles(conn, first, Deciles((0.01, 0.05), (), 2, 0, None), T0)
    finish_refresh(conn, first, "done", T1)
    second = _start(conn)
    edges = tuple(0.1 * k for k in range(1, 10))
    margin_edges = (-0.02, 0.1 + 0.2, 0.0)
    save_deciles(conn, second, Deciles(edges, margin_edges, 1200, 980, None), T1)
    assert not conn.in_transaction
    assert latest_deciles(conn) == Deciles(edges, margin_edges, 1200, 980, second)
    computed = conn.execute("select computed_at from deciles where refresh_id = ?", (second,))
    assert computed.fetchone()[0] == "2026-11-01T09:35:00+00:00"


def test_recent_refreshes_are_the_newest_first_whatever_their_status(
    conn: sqlite3.Connection,
) -> None:
    """The ``limit`` refreshes with the greatest ids, 20 unless told, the newest first: the page
    reads them to follow a run that ended between two of its reads (spec 2026-11-23 refresh
    experience, 4.3)."""
    assert recent_refreshes(conn) == []
    statuses: tuple[Finished, ...] = ("done", "failed", "cancelled", "interrupted")
    started = []
    for n in range(24):
        started.append(_start(conn))
        finish_refresh(conn, started[-1], statuses[n % 4], T1)
    started.append(_start(conn, "revalue", ["KO"]))  # running
    recent = recent_refreshes(conn)
    assert [r.id for r in recent] == started[:4:-1]
    assert recent[0] == latest_refresh(conn)
    assert (recent[0].status, recent[0].symbols) == ("running", ("KO",))
    assert [r.status for r in recent[1:5]] == ["interrupted", "cancelled", "failed", "done"]
    assert [r.id for r in recent_refreshes(conn, limit=3)] == started[:-4:-1]
    assert not conn.in_transaction


def test_latest_full_refresh_is_the_newest_done(conn: sqlite3.Connection) -> None:
    assert latest_full_refresh(conn) is None
    done = _start(conn)
    finish_refresh(conn, done, "done", T1)
    cancelled = _start(conn)
    finish_refresh(conn, cancelled, "cancelled", T1)
    revalue = _start(conn, "revalue")
    finish_refresh(conn, revalue, "done", T1)
    _start(conn)  # running
    found = latest_full_refresh(conn)
    assert found is not None and (found.id, found.kind, found.status) == (done, "full", "done")


def test_latest_of_kind_is_the_newest_whatever_its_status(conn: sqlite3.Connection) -> None:
    """The scheduler reads the newest run of a kind, whoever started it and however it ended
    (spec 2026-11-27 automatic refresh, 4.1)."""
    first = _start(conn, "price")
    finish_refresh(conn, first, "done", T1)
    full = _start(conn)
    finish_refresh(conn, full, "done", T1)
    second = _start(conn, "price")
    finish_refresh(conn, second, "failed", T1, "rate limited by FMP: stopped after 3 companies")
    found = latest_of_kind(conn, "price")
    assert found is not None and (found.id, found.status) == (second, "failed")
    assert latest_of_kind(conn, "scoped") is None


def test_done_since_reads_the_start_and_the_status(conn: sqlite3.Connection) -> None:
    """Whether a run of one of the kinds that ended ``done`` started later than the time given:
    the day's price record is settled by one (spec 2026-11-27 automatic refresh, 4.3)."""
    run = _start(conn, "price")  # started at T0
    assert not done_since(conn, ("price", "full"), T0 - timedelta(minutes=1))  # still running
    finish_refresh(conn, run, "done", T1)
    assert done_since(conn, ("price", "full"), T0 - timedelta(minutes=1))
    assert not done_since(conn, ("price", "full"), T0)
    assert not done_since(conn, ("full",), T0 - timedelta(minutes=1))


def test_done_since_compares_times_across_fractions_of_a_second(conn: sqlite3.Connection) -> None:
    """A start with a fraction of a second is later than the whole second before it and earlier
    than the one after, as the stored text is compared."""
    started = T0 + timedelta(microseconds=500_000)
    run = create_refresh(conn, "full", None, POLICY, METHOD, started, EMPTY_SETTINGS_HASH)
    finish_refresh(conn, run, "done", T1)
    assert done_since(conn, ("full",), T0)
    assert not done_since(conn, ("full",), T0 + timedelta(seconds=1))
    assert not done_since(conn, ("full",), started)


def test_the_shown_refresh_passes_over_a_done_revalue_that_names_companies(
    conn: sqlite3.Connection,
) -> None:
    """A moat write values one company again and records a revalue that names it. The page's
    status line keeps describing the run before it (the founder, 2026-11-22)."""
    assert latest_shown_refresh(conn) is None
    full = _start(conn)
    finish_refresh(conn, full, "done", T1)
    for symbol in ("KO", "CRM"):
        finish_refresh(conn, _start(conn, "revalue", [symbol]), "done", T1)
    newest, shown = latest_refresh(conn), latest_shown_refresh(conn)
    assert newest is not None and (newest.kind, newest.symbols) == ("revalue", ("CRM",))
    assert shown is not None and shown.id == full


@pytest.mark.parametrize("status", ["failed", "cancelled", "interrupted"])
def test_the_shown_refresh_keeps_a_named_revalue_that_did_not_end_done(
    conn: sqlite3.Connection, status: Finished
) -> None:
    """The line says how a run ended, so a revalue of named companies that did not end done is
    not passed over."""
    finish_refresh(conn, _start(conn), "done", T1)
    named = _start(conn, "revalue", ["KO"])
    finish_refresh(conn, named, status, T1, "stopped")
    shown = latest_shown_refresh(conn)
    assert shown is not None and (shown.id, shown.status) == (named, status)


@pytest.mark.parametrize(
    ("kind", "symbols"), [("scoped", ["KO"]), ("revalue", None), ("price", None), ("full", None)]
)
def test_the_shown_refresh_keeps_every_other_run(
    conn: sqlite3.Connection, kind: str, symbols: list[str] | None
) -> None:
    """A scoped refresh names companies too and keeps its line; so does a revalue of every
    company."""
    finish_refresh(conn, _start(conn), "done", T1)
    later = _start(conn, kind, symbols)
    finish_refresh(conn, later, "done", T1)
    shown = latest_shown_refresh(conn)
    assert shown is not None and shown.id == later
