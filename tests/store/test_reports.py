"""The published reports and their judgments (spec 2026-11-06 Tier 2, 12 and 13.1): revisions
count up per company; the sections and the judgments read back as written."""

import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from fairband.store.inbox import Mode
from fairband.store.ledger import OWNER, Writer
from fairband.store.overrides import insert_override
from fairband.store.reports import (
    JudgmentRow,
    ReportHead,
    ReportRow,
    insert_judgments,
    insert_report,
    judgments_for,
    latest_judgments,
    latest_report,
    latest_reports,
    report_heads,
    report_row,
    reports_for,
    revisions_by_id,
)
from fairband.store.tickers import company_id_of

NOW = datetime(2026, 11, 6, 9, 30, tzinfo=UTC)
AGENT = Writer("agent", "claude-opus-5-5", "claude-code/2.1")
SECTIONS = [
    {
        "heading": "Summary",
        "parts": ["The price of ", {"cite": "$150.00", "ref": "snapshot:4/price"}],
    },
    {"heading": "The business", "parts": ["Phones."]},
]
JUDGMENT = {"judgment": "moat", "decision": "Wide"}


def _report(
    conn: sqlite3.Connection,
    symbol: str,
    mode: Mode = "full report",
    *,
    reuses_full_report_of: int | None = None,
    review_id: int | None = None,
    secondary_id: int | None = None,
    work_item_id: int | None = None,
    writer: Writer = AGENT,
    at: datetime = NOW,
) -> int:
    """A report of ``symbol`` on snapshot 4."""
    return insert_report(
        conn,
        symbol,
        mode,
        "buy",
        SECTIONS,
        reuses_full_report_of,
        4,
        review_id,
        secondary_id,
        work_item_id,
        writer,
        at,
    )


def test_revisions_count_up_per_symbol(conn: sqlite3.Connection) -> None:
    first = _report(conn, "AAPL")
    other = _report(conn, "MSFT", at=NOW + timedelta(minutes=1))
    second = _report(
        conn,
        "AAPL",
        "valuation review",
        reuses_full_report_of=first,
        review_id=7,
        secondary_id=8,
        work_item_id=9,
        writer=OWNER,
        at=NOW + timedelta(minutes=2),
    )
    assert [r.revision for r in reports_for(conn, "AAPL")] == [2, 1]
    assert report_row(conn, other) == ReportRow(
        id=other,
        symbol="MSFT",
        revision=1,
        mode="full report",
        stance="buy",
        sections=tuple(SECTIONS),
        reuses_full_report_of=None,
        snapshot_id=4,
        review_id=None,
        secondary_id=None,
        work_item_id=None,
        principal="agent",
        actor="claude-opus-5-5",
        client="claude-code/2.1",
        created_at=NOW + timedelta(minutes=1),
    )
    latest = latest_report(conn, "AAPL")
    assert latest is not None and latest.id == second
    assert (latest.mode, latest.reuses_full_report_of, latest.principal, latest.actor) == (
        "valuation review",
        first,
        "owner",
        None,
    )
    assert (latest.review_id, latest.secondary_id, latest.work_item_id) == (7, 8, 9)
    assert {s: r.id for s, r in latest_reports(conn).items()} == {"AAPL": second, "MSFT": other}
    assert latest_report(conn, "AAL") is None and report_row(conn, 99) is None


def test_revisions_by_id_reads_one_query_and_skips_missing_ids(conn: sqlite3.Connection) -> None:
    """Each named report's revision, by id, in one query; an id with no report is left out, and
    no ids read nothing (spec 2026-11-06 Tier 2, 18.5, plan 4: the Inbox names a done item's
    report by its revision)."""
    _report(conn, "MSFT")  # so a report's id is not its revision
    a = _report(conn, "AAPL")
    b = _report(conn, "AAPL")
    statements: list[str] = []
    conn.set_trace_callback(statements.append)
    assert revisions_by_id(conn, [a, b, 999]) == {a: 1, b: 2}
    assert len(statements) == 1
    assert revisions_by_id(conn, []) == {}
    assert len(statements) == 1  # no ids, no query


def test_report_heads_reads_no_sections(conn: sqlite3.Connection) -> None:
    """Each named report's head, by id, in one query that does not read its sections; an id with
    no report is left out, and no ids read nothing (spec 2026-11-25 owner's inbox, 7.2: a message
    names its report by its head)."""
    _report(conn, "MSFT")  # so a report's id is not its revision
    a = _report(conn, "AAPL", review_id=7, secondary_id=8)
    b = _report(conn, "AAPL", "valuation review", writer=OWNER)
    statements: list[str] = []
    conn.set_trace_callback(statements.append)
    assert report_heads(conn, [a, b, 999]) == {
        a: ReportHead(a, "AAPL", 1, "full report", "buy", 4, 7, 8, "agent", "claude-opus-5-5"),
        b: ReportHead(b, "AAPL", 2, "valuation review", "buy", 4, None, None, "owner", None),
    }
    [statement] = statements
    assert "sections" not in statement and "*" not in statement
    assert report_heads(conn, []) == {}
    assert len(statements) == 1  # no ids, no query


def _override(conn: sqlite3.Connection, symbol: str) -> int:
    """An applied ``moat.class`` override of ``symbol``."""
    return insert_override(
        conn,
        symbol,
        "moat.class",
        "Wide",
        "Narrow",
        "class",
        "the patents lapse",
        [{"kind": "filing", "ref": "10-K", "note": None}],
        "lasting",
        None,
        None,
        4,
        AGENT,
        NOW,
        "applied",
        "",
    )


def test_a_judgment_written_under_one_ticker_reads_under_the_other(
    conn: sqlite3.Connection, pair: tuple[str, str]
) -> None:
    """Spec 2026-12-02 share classes, 5.7: the judgments of the company's newest report read
    under each of its tickers, the row keeping the ticker it was written under. A judgment
    written under ALFB may cite the override written under ALFA, one company; one that cites
    BETA's is refused as before."""
    ours, theirs = _override(conn, "ALFA"), _override(conn, "BETA")
    _report(conn, "ALFA")
    report_id = _report(conn, "ALFB")
    [judgment_id] = insert_judgments(conn, report_id, "ALFB", [JUDGMENT | {"override_id": ours}])
    found = latest_judgments(conn, "ALFA")
    assert [(j.id, j.symbol, j.override_id) for j in found] == [(judgment_id, "ALFB", ours)]
    assert latest_judgments(conn, "BETA") == [] and latest_judgments(conn, "NONE") == []
    with pytest.raises(KeyError):
        insert_judgments(conn, report_id, "ALFB", [JUDGMENT | {"override_id": theirs}])
    assert judgments_for(conn, report_id) == found


def test_a_company_s_revisions_count_up_across_its_tickers(
    conn: sqlite3.Connection, pair: tuple[str, str]
) -> None:
    """Spec 2026-12-02 share classes, 5.7: a report under ALFA, then one under ALFB, hold the
    company's revisions 1 and 2. Its report, its revisions and its newest under each of its
    tickers are the company's, each keeping the ticker it was written under; BETA's revisions
    count from 1 apart."""
    first = _report(conn, "ALFA")
    second = _report(conn, "ALFB")
    other = _report(conn, "BETA")
    assert [(r.id, r.symbol, r.revision) for r in reports_for(conn, "ALFA")] == [
        (second, "ALFB", 2),
        (first, "ALFA", 1),
    ]
    assert reports_for(conn, "ALFB") == reports_for(conn, "ALFA")
    latest = latest_report(conn, "ALFA")
    assert latest is not None and (latest.id, latest.revision) == (second, 2)
    assert {s: r.id for s, r in latest_reports(conn).items()} == {
        "ALFA": second,
        "ALFB": second,
        "BETA": other,
    }
    found = report_row(conn, other)
    assert found is not None and found.revision == 1
    stored = conn.execute("SELECT DISTINCT company_id FROM reports WHERE symbol LIKE 'ALF_'")
    assert [r[0] for r in stored] == [company_id_of(conn, "ALFA")]


def test_judgments_round_trip(conn: sqlite3.Connection) -> None:
    override_id = insert_override(
        conn,
        "AAPL",
        "moat.class",
        "Wide",
        "Narrow",
        "class",
        "the patents lapse",
        [{"kind": "filing", "ref": "10-K", "note": None}],
        "lasting",
        None,
        None,
        4,
        AGENT,
        NOW,
        "applied",
        "",
    )
    first = _report(conn, "AAPL")
    ids = insert_judgments(
        conn,
        first,
        "AAPL",
        [
            {"judgment": "phase", "decision": "as is"},
            JUDGMENT | {"override_id": override_id},
        ],
    )
    assert judgments_for(conn, first) == [
        JudgmentRow(ids[0], first, "AAPL", "phase", "as is", None),
        JudgmentRow(ids[1], first, "AAPL", "moat", "Wide", override_id),
    ]
    assert latest_judgments(conn, "AAPL") == judgments_for(conn, first)
    second = _report(conn, "AAPL")
    assert latest_judgments(conn, "AAPL") == [] and latest_judgments(conn, "AAL") == []
    with pytest.raises(KeyError):  # another company's override
        insert_judgments(conn, second, "MSFT", [JUDGMENT | {"override_id": override_id}])
    assert judgments_for(conn, second) == []
