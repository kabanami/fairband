"""A report's slide fields (spec 2026-12-17 slides view, 11): a row a submit, the newest row the
deck; the fields and the cites read back as written."""

import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from fairband.store.ledger import Writer
from fairband.store.reports import insert_report
from fairband.store.slides import insert_slides, latest_slides, reports_with_slides

NOW = datetime(2026, 12, 17, 9, 30, tzinfo=UTC)
WRITER = Writer("agent", "claude-opus-5-5", "claude-code/2.1")
V = "fairband-slides/1"


@pytest.fixture
def report_id(conn: sqlite3.Connection) -> int:
    """A full report of AAPL on snapshot 4."""
    sections = [{"heading": "Summary", "parts": ["Phones."]}]
    return insert_report(
        conn, "AAPL", "full report", "hold", sections, None, 4, None, None, None, WRITER, NOW
    )


def test_the_newest_row_is_the_deck(conn: sqlite3.Connection, report_id: int) -> None:
    first = insert_slides(conn, report_id, V, {"call": {"title": "One"}}, [], WRITER, NOW)
    cite = {"cite": "9%", "ref": "derived:1", "source": "A ratio."}
    later = NOW + timedelta(minutes=1)
    second = insert_slides(conn, report_id, V, {"call": {"title": "Two"}}, [cite], WRITER, later)
    row = latest_slides(conn, report_id)
    assert row is not None and row.id == second > first
    assert (row.version, row.fields, row.cites) == (V, {"call": {"title": "Two"}}, (cite,))
    assert (row.principal, row.actor, row.client) == ("agent", "claude-opus-5-5", "claude-code/2.1")
    assert row.created_at == later
    assert conn.execute("SELECT COUNT(*) FROM report_slides").fetchone()[0] == 2


def test_a_report_with_no_deck_has_none(conn: sqlite3.Connection, report_id: int) -> None:
    assert latest_slides(conn, report_id) is None
    assert reports_with_slides(conn, [report_id]) == set()


def test_the_reports_that_have_a_deck_are_named(conn: sqlite3.Connection, report_id: int) -> None:
    insert_slides(conn, report_id, V, {}, [], WRITER, NOW)
    assert reports_with_slides(conn, [report_id, report_id + 99]) == {report_id}
    assert reports_with_slides(conn, []) == set()
