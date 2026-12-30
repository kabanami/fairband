import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from collections.abc import Iterator
from contextlib import closing
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from importlib import resources
from pathlib import Path

import pytest

from fairband.engine.overrides import State
from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.store import db
from fairband.store._codec import dump_stamp
from fairband.store.db import LOCK_WAIT_SECONDS, applied_versions, connect, migrate
from fairband.store.guidance import GuidanceRow, guidance_row
from fairband.store.inbox import WorkItem, work_item
from fairband.store.ledger import OWNER
from fairband.store.moat import MoatRow, moat_row
from fairband.store.multiples import log_multiples, multiples_log_for
from fairband.store.overrides import drop_override, override_row
from fairband.store.refreshes import create_refresh, finish_refresh, latest_refresh
from fairband.store.reports import JudgmentRow, insert_report, judgments_for, report_row
from fairband.store.research import FindingRow, KillCriterionRow, finding_row, kill_criterion_row
from fairband.store.slides import SlidesRow, latest_slides
from fairband.store.tickers import ensure_company, mains_on_file
from fairband.vendors.normalize_fmp import cik_text

_TABLES = {
    "schema_versions",
    "policy_versions",
    "refreshes",
    "refresh_items",
    "deciles",
    "companies",
    "vendor_responses",
    "facts",
    "observations",
    "snapshots",
    "settings",
    "settings_changes",
    "watchlists",
    "watchlist_entries",
    "results_checks",
    "results_candidates",
    "tickers",
    "company_ids",
    "transactions",
    "report_slides",
    "quality_rankings",
    "quality",
}
_ALL = [
    "001_initial.sql",
    "002_designation.sql",
    "003_facts_by_response.sql",
    "004_settings_and_watchlists.sql",
    "005_agents.sql",
    "006_report.sql",
    "007_secondary_fx.sql",
    "008_record_currency.sql",
    "009_launches.sql",
    "010_moat_classes.sql",
    "011_held_reviews.sql",
    "012_forward_pe_as_stated.sql",
    "013_results_check.sql",
    "014_share_classes.sql",
    "015_transactions.sql",
    "016_slides.sql",
    "017_slides_segments.sql",
    "018_quality.sql",
    "019_valued_by.sql",
]
# The agents' records (spec 2026-11-06 Tier 2, section 17), each table's columns the record's
# fields in order, as 005 made them and 006, 007, 008 and 014 changed them: a judgment without its
# debate text, a secondary valuation with its form, drivers, projection and grid, and its
# snapshot's rate (spec 2026-11-10 7.6); a finding's and a kill criterion's currency, and the kill
# criterion's threshold and its unit (spec 2026-11-15 8.1, 9.1); a work item's poster carries its
# client as every other writer does; a research record's company, last (spec 2026-12-02 share
# classes, 5.7).
_AGENT_COLUMNS = {
    "ledger": [
        *("id", "at", "principal", "actor", "client", "kind", "symbol", "ref_table", "ref_id"),
        *("snapshot_id", "work_item_id", "summary", "company_id"),
    ],
    "work_items": [
        *("id", "symbol", "mode", "note", "snapshot_id", "origin", "posted_by", "posted_actor"),
        *("posted_client", "posted_at", "state", "claimed_by", "claimed_at", "report_id"),
        *("reason", "finished_at", "expiry_valid_until", "expiry_review_id"),
        *("expiry_secondary_id", "company_id"),
    ],
    "notes": [
        *("id", "symbol", "text", "principal", "actor", "client", "at", "override_id"),
        "company_id",
    ],
    "findings": [
        *("id", "symbol", "as_of", "text", "source_kind", "source_ref", "source_note", "value"),
        *("unit", "period", "principal", "actor", "client", "at", "currency", "company_id"),
    ],
    "kill_criteria": [
        *("id", "symbol", "text", "state", "report_id", "principal", "actor", "client", "at"),
        *("state_reason", "state_at", "threshold", "unit", "currency", "company_id"),
    ],
    "news_items": [
        *("id", "symbol", "date", "headline", "source", "text", "kill_criterion_id"),
        "report_id",
        *("principal", "actor", "client", "at", "company_id"),
    ],
    "overrides": [
        *("id", "symbol", "tag", "old", "new", "unit", "reason", "evidence", "lifetime"),
        *("period", "corrected_value", "snapshot_id", "principal", "actor", "client", "at"),
        *("state", "message", "review_id", "drop_reason", "dropped_at", "company_id"),
    ],
    "reviews": [
        *("id", "symbol", "snapshot_id", "refresh_id", "created_at", "value", "buy_level"),
        *("fair_low", "fair_high", "trim_level", "price_to_value", "designation", "refusal"),
        *("mechanical_value", "bridge", "override_ids", "policy_version", "method_version"),
        *("review_method", "settings_hash", "deciles_refresh_id", "result", "kind", "made_id"),
    ],
    "review_log": [
        *("id", "at", "symbol", "refresh_id", "snapshot_id", "review_id", "mechanical_phase"),
        *("mechanical_value", "reviewed_phase", "reviewed_value", "secondary_value", "price"),
        *("designation", "stance", "kind"),
    ],
    "secondary_valuations": [
        *("id", "symbol", "snapshot_id", "created_at", "principal", "actor", "client", "parts"),
        *("firm_value", "debt", "cash", "shares", "equity", "value_per_share", "buy_level"),
        *("fair_low", "fair_high", "trim_level", "price_to_value", "designation", "reason"),
        *("evidence", "debt_source", "cash_source", "policy_version", "settings_hash"),
        *("deciles_refresh_id", "secondary_method", "form", "drivers", "projection", "grid"),
        *("fx_rate", "company_id"),
    ],
    "derivations": [
        *("id", "symbol", "operation", "a", "b", "years", "value", "unit", "principal"),
        *("actor", "client", "at", "company_id"),
    ],
    "reports": [
        *("id", "symbol", "revision", "mode", "stance", "sections", "reuses_full_report_of"),
        *("snapshot_id", "review_id", "secondary_id", "work_item_id", "principal", "actor"),
        *("client", "created_at", "company_id"),
    ],
    "judgments": [
        *("id", "report_id", "symbol", "judgment", "decision", "override_id", "company_id"),
    ],
}
# The report's records 006 adds (spec 2026-11-06 Tier 2, 9, 13.7 and 13.8): the multiples log,
# the sensitivity readings and the guidance records, a record's currency 008's (spec 2026-11-15
# 9.1) and a research record's company 014's (spec 2026-12-02 share classes, 5.7).
_REPORT_COLUMNS = {
    "multiples_log": [
        *("id", "symbol", "day", "price", "pe_reported", "pe_clean", "pe_forward"),
        *("snapshot_id", "refresh_id", "created_at"),
    ],
    "sensitivities": [
        *("id", "symbol", "snapshot_id", "review_id", "created_at", "principal", "actor"),
        *("client", "row_tag", "col_tag", "row_values", "col_values", "cells", "current_row"),
        *("current_col", "policy_version", "settings_hash", "company_id"),
    ],
    "guidance": [
        *("id", "symbol", "metric", "period", "low", "high", "midpoint", "step", "basis"),
        *("as_of", "text", "source", "principal", "actor", "client", "created_at"),
        *("superseded_by", "currency", "company_id"),
    ],
}


def _packaged_initial() -> bytes:
    return _packaged("001_initial.sql")


def _packaged(filename: str) -> bytes:
    return resources.files("fairband.store").joinpath(f"migrations/{filename}").read_bytes()


def _migrations_dir(tmp_path: Path, extra: dict[str, str]) -> Path:
    """A migrations directory holding the packaged 001 plus ``extra`` files."""
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / "001_initial.sql").write_bytes(_packaged_initial())
    for name, text in extra.items():
        (folder / name).write_text(text, encoding="utf-8")
    return folder


@pytest.fixture
def conn(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(connect(tmp_path / "f.db")) as conn:
        yield conn


def test_empty_db_migrates(conn: sqlite3.Connection) -> None:
    assert migrate(conn) == _ALL
    assert applied_versions(conn) == list(range(1, 20))
    assert migrate(conn) == []
    names = {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}
    assert _TABLES <= names


def test_initial_records_the_file_checksum(conn: sqlite3.Connection) -> None:
    migrate(conn, clock=lambda: datetime(2026, 11, 1, 9, 30, tzinfo=UTC))
    row = conn.execute("select * from schema_versions").fetchone()
    assert dict(row) == {
        "version": 1,
        "filename": "001_initial.sql",
        "checksum": hashlib.sha256(_packaged_initial()).hexdigest(),
        "applied_at": "2026-11-01T09:30:00+00:00",
    }


def test_initial_indexes(conn: sqlite3.Connection) -> None:
    migrate(conn)

    def indexed(table: str) -> list[list[str]]:
        rows = conn.execute(f"pragma index_list({table})")
        names = [r["name"] for r in rows if r["origin"] == "c"]
        return [[c["name"] for c in conn.execute(f"pragma index_info({n})")] for n in names]

    assert indexed("vendor_responses") == [["provider", "endpoint", "symbol", "observed_at"]]
    assert indexed("facts") == [
        ["response_id", "field"],  # 003: the fields a response's facts hold
        ["symbol", "dataset", "period_end", "field"],
    ]
    assert indexed("observations") == [["symbol", "dataset", "period", "field"]]
    assert indexed("snapshots") == [["symbol", "id"]]


def test_designation_columns_join_a_database_at_001(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 001 gains price ÷ value and the designation on the snapshots; the stance
    columns stay, no longer written."""
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", _migrations_dir(tmp_path, {}))
        assert migrate(conn) == ["001_initial.sql"]
    assert migrate(conn) == _ALL[1:]
    assert applied_versions(conn) == list(range(1, 20))
    columns = {r["name"]: r["type"] for r in conn.execute("pragma table_info(snapshots)")}
    assert (columns["price_to_value"], columns["designation"]) == ("REAL", "TEXT")
    assert (columns["stance5"], columns["stance3"]) == ("TEXT", "TEXT")


def test_migration_004_fills_the_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 003 gains the settings and watchlist tables, and its refreshes and snapshots
    read the empty overlay's settings hash: they ran under the policy file alone."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:3]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:3]
    stamp = "2026-11-01T09:30:00+00:00"
    conn.execute(
        "insert into refreshes (kind, status, started_at, policy_version, method_version)"
        " values ('full', 'done', ?, 'fairband-policy-v5', 'fairband-mechanical/0.7')",
        (stamp,),
    )
    conn.execute(
        "insert into snapshots (symbol, refresh_id, created_at, data_date, valid_until, flags,"
        " policy_version, method_version, result) values ('MSFT', 1, ?, '2026-10-29',"
        " '2027-01-28', '[]', 'fairband-policy-v5', 'fairband-mechanical/0.7', '{}')",
        (stamp,),
    )
    conn.commit()
    assert migrate(conn) == _ALL[3:]
    assert conn.execute("select settings_hash from refreshes").fetchone()[0] == EMPTY_SETTINGS_HASH
    assert conn.execute("select settings_hash from snapshots").fetchone()[0] == EMPTY_SETTINGS_HASH
    names = {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}
    assert {"settings", "settings_changes", "watchlists", "watchlist_entries"} <= names


def test_migration_005_creates_the_agent_tables(conn: sqlite3.Connection) -> None:
    """One table for each record of the agents' side: the ledger, the work items, the research
    records, the overrides, the reviews and their log, the secondary valuations, the
    derivations, the reports and their judgments."""
    migrate(conn)
    names = {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}
    assert len(_AGENT_COLUMNS) == 13 and set(_AGENT_COLUMNS) <= names


def test_the_agent_tables_hold_the_records_fields(conn: sqlite3.Connection) -> None:
    """Each table's columns are its record's fields; price ÷ value is a REAL, as on the
    snapshots, so it reads back as the double the engine computed."""
    migrate(conn)
    for table, columns in (_AGENT_COLUMNS | _REPORT_COLUMNS).items():
        assert [r["name"] for r in conn.execute(f"pragma table_info({table})")] == columns, table
    for table in ("reviews", "secondary_valuations"):
        types = {r["name"]: r["type"] for r in conn.execute(f"pragma table_info({table})")}
        assert types["price_to_value"] == "REAL", table


def test_migration_006_on_a_005_database_keeps_the_judgments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 005 holds a report, its two judgments with their bull and bear text and a
    secondary valuation. 006 drops the debate text and keeps each judgment's decision and
    override; the secondary valuation reads as the parts form; the multiples log, the
    sensitivities and the guidance records join with their indexes, beside which 014 indexes the
    company of a sensitivity reading and of a guidance record."""
    assert sqlite3.sqlite_version_info >= (3, 35, 0), (
        "migration 006 drops two columns, which needs SQLite 3.35 or later;"
        f" this Python links SQLite {sqlite3.sqlite_version}"
    )
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:5]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:5]
    stamp = "2026-11-06T09:30:00+00:00"
    conn.execute(
        "insert into reports (symbol, revision, mode, stance, sections, snapshot_id, principal,"
        " created_at) values ('AAPL', 1, 'full report', 'hold', '[]', 4, 'agent', ?)",
        (stamp,),
    )
    conn.executemany(
        "insert into judgments (report_id, symbol, judgment, bull, bear, decision, override_id)"
        " values (1, 'AAPL', ?, ?, ?, ?, ?)",
        [("phase", "growing", "slowing", "as is", None), ("moat", "patents", "lapse", "Wide", 7)],
    )
    conn.execute(
        "insert into secondary_valuations (symbol, snapshot_id, created_at, principal, parts,"
        " firm_value, debt, cash, shares, equity, value_per_share, reason, evidence, debt_source,"
        " cash_source, policy_version, settings_hash, secondary_method) values ('AAPL', 4, ?,"
        " 'agent', '[]', '100.0', '10.0', '5.0', '2.0', '95.0', '47.5', 'a second view', '[]',"
        " 'balance', 'balance', 'fairband-policy-v8', 'h', 'fairband-secondary/1')",
        (stamp,),
    )
    conn.commit()

    assert migrate(conn) == _ALL[5:]

    assert judgments_for(conn, 1) == [
        JudgmentRow(1, 1, "AAPL", "phase", "as is", None),
        JudgmentRow(2, 1, "AAPL", "moat", "Wide", 7),
    ]
    judgment_columns = [r["name"] for r in conn.execute("pragma table_info(judgments)")]
    assert "bull" not in judgment_columns and "bear" not in judgment_columns
    form = {r["name"]: r for r in conn.execute("pragma table_info(secondary_valuations)")}["form"]
    assert (form["type"], form["notnull"], form["dflt_value"]) == ("TEXT", 1, "'parts'")
    stored = conn.execute("select form, drivers, projection, grid from secondary_valuations")
    assert tuple(stored.fetchone()) == ("parts", None, None, None)
    for table, columns in _REPORT_COLUMNS.items():
        assert [r["name"] for r in conn.execute(f"pragma table_info({table})")] == columns, table

    def indexed(table: str) -> list[tuple[str, list[str]]]:
        """Each index on ``table``, its origin (``u`` a UNIQUE constraint's, ``c`` a CREATE
        INDEX's) with its columns."""
        names = [(r["origin"], r["name"]) for r in conn.execute(f"pragma index_list({table})")]
        return [
            (origin, [c["name"] for c in conn.execute(f"pragma index_info({name})")])
            for origin, name in names
        ]

    assert indexed("multiples_log") == [("u", ["symbol", "day"])]  # one row a company a day
    assert indexed("sensitivities") == [("c", ["company_id"]), ("c", ["symbol", "snapshot_id"])]
    assert indexed("guidance") == [("c", ["company_id"]), ("c", ["symbol"])]


def test_migration_007_gives_a_secondary_valuation_its_rate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 006 holds a secondary valuation, made in USD as every one before method 1.1
    was. 007 gives the record its snapshot's rate, a REAL that is 1.0 for a USD row (spec 2026-11-10
    7.6), so the record made before reads at the rate 1."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:6]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:6]
    conn.execute(
        "insert into secondary_valuations (symbol, snapshot_id, created_at, principal, parts,"
        " firm_value, debt, cash, shares, equity, value_per_share, reason, evidence, debt_source,"
        " cash_source, policy_version, settings_hash, secondary_method) values ('AAPL', 4,"
        " '2026-11-06T09:30:00+00:00', 'agent', '[]', '100.0', '10.0', '5.0', '2.0', '95.0',"
        " '47.5', 'a second view', '[]', 'none', 'none', 'fairband-policy-v10', 'h',"
        " 'fairband-secondary/2')"
    )
    conn.commit()

    assert migrate(conn) == _ALL[6:]

    columns = {r["name"]: r for r in conn.execute("pragma table_info(secondary_valuations)")}
    rate = columns["fx_rate"]
    assert (rate["type"], rate["notnull"], rate["dflt_value"]) == ("REAL", 1, "1.0")
    assert conn.execute("select fx_rate from secondary_valuations").fetchone()[0] == 1.0


def test_migration_008_gives_a_record_its_currency(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 007 holds a finding, a guidance record and a kill criterion, each written
    before a record named its currency. 008 adds a currency to all three and a threshold with its
    unit to the kill criterion (spec 2026-11-15 8.1, 9.1), each column empty, so every record
    reads with its fields as before and no currency: the company's reporting currency."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:7]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:7]
    stamp = "2026-11-11T09:30:00+00:00"
    conn.execute(
        "insert into findings (symbol, as_of, text, source_kind, source_ref, source_note, value,"
        " unit, period, principal, actor, client, at) values ('TSM', '2026-10-16', 'capex guided',"
        " 'transcript', 'response:7', null, '42000000000.0', 'currency', '2026', 'agent',"
        " 'claude-opus-5-5', 'claude-code/2.1', ?)",
        (stamp,),
    )
    conn.execute(
        "insert into guidance (symbol, metric, period, low, high, midpoint, step, basis, as_of,"
        " text, source, principal, actor, client, created_at) values ('TSM', 'revenue', '2026',"
        " '3.0e12', '3.2e12', '3.1e12', '0.2', 'gaap', '2026-10-16', 'We expect revenue to grow.',"
        " 'response:7', 'agent', 'claude-opus-5-5', 'claude-code/2.1', ?)",
        (stamp,),
    )
    conn.execute(
        "insert into kill_criteria (symbol, text, state, report_id, principal, actor, client, at)"
        " values ('TSM', 'gross margin below 50%', 'open', null, 'agent', 'claude-opus-5-5',"
        " 'claude-code/2.1', ?)",
        (stamp,),
    )
    conn.commit()

    assert migrate(conn) == _ALL[7:]

    assert applied_versions(conn) == list(range(1, 20))
    at = datetime(2026, 11, 11, 9, 30, tzinfo=UTC)
    by_agent = {"principal": "agent", "actor": "claude-opus-5-5", "client": "claude-code/2.1"}
    assert finding_row(conn, 1) == FindingRow(
        id=1,
        symbol="TSM",
        as_of=date(2026, 10, 16),
        text="capex guided",
        source_kind="transcript",
        source_ref="response:7",
        source_note=None,
        value=42e9,
        unit="currency",
        period="2026",
        **by_agent,
        at=at,
        currency=None,
    )
    assert guidance_row(conn, 1) == GuidanceRow(
        id=1,
        symbol="TSM",
        metric="revenue",
        period="2026",
        low=3.0e12,
        high=3.2e12,
        midpoint=3.1e12,
        step=0.2,
        basis="gaap",
        as_of=date(2026, 10, 16),
        text="We expect revenue to grow.",
        source="response:7",
        **by_agent,
        created_at=at,
        superseded_by=None,
        currency=None,
    )
    assert kill_criterion_row(conn, 1) == KillCriterionRow(
        id=1,
        symbol="TSM",
        text="gross margin below 50%",
        state="open",
        report_id=None,
        **by_agent,
        at=at,
        state_reason=None,
        state_at=None,
    )
    for table, added in (
        ("findings", ["currency"]),
        ("guidance", ["currency"]),
        ("kill_criteria", ["threshold", "unit", "currency"]),
    ):
        columns = {r["name"]: r for r in conn.execute(f"pragma table_info({table})")}
        for name in added:
            column = columns[name]
            assert (column["type"], column["notnull"], column["dflt_value"]) == ("TEXT", 0, None)
        stored = conn.execute(f"select {', '.join(added)} from {table}").fetchone()
        assert tuple(stored) == (None,) * len(added), table


def test_migration_009_adds_the_launch_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 008 holds a pending work item. 009 adds the launch record (spec 2026-11-16,
    section 8), empty, with its index on an item's launches in order; the item reads as before."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:8]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:8]
    conn.execute(
        "insert into work_items (symbol, mode, note, snapshot_id, origin, posted_by, posted_actor,"
        " posted_client, posted_at, state) values ('AAPL', 'full report', 'why', null, 'owner',"
        " 'owner', null, null, '2026-11-16T09:30:00+00:00', 'pending')"
    )
    conn.commit()

    assert migrate(conn) == _ALL[8:]

    assert applied_versions(conn) == list(range(1, 20))
    recorded = conn.execute("select filename, checksum from schema_versions where version = 9")
    assert tuple(recorded.fetchone()) == (
        "009_launches.sql",
        hashlib.sha256(_packaged("009_launches.sql")).hexdigest(),
    )
    assert work_item(conn, 1) == WorkItem(
        id=1,
        symbol="AAPL",
        mode="full report",
        note="why",
        snapshot_id=None,
        origin="owner",
        posted_by="owner",
        posted_actor=None,
        posted_client=None,
        posted_at=datetime(2026, 11, 16, 9, 30, tzinfo=UTC),
        state="pending",
        claimed_by=None,
        claimed_at=None,
        report_id=None,
        reason=None,
        finished_at=None,
        expiry_valid_until=None,
    )
    assert conn.execute("select count(*) from launches").fetchone()[0] == 0
    columns = [
        (r["name"], r["type"], r["notnull"]) for r in conn.execute("pragma table_info(launches)")
    ]
    assert columns == [
        ("id", "INTEGER", 0),
        ("item_id", "INTEGER", 0),
        ("agent", "TEXT", 1),
        ("state", "TEXT", 1),
        ("stage", "TEXT", 0),
        ("detail", "TEXT", 0),
        ("exit_code", "INTEGER", 0),
        ("created_at", "TEXT", 1),
        ("updated_at", "TEXT", 1),
    ]
    keys = [
        (r["from"], r["table"], r["to"]) for r in conn.execute("pragma foreign_key_list(launches)")
    ]
    assert keys == [("item_id", "work_items", "id")]
    [index] = [r["name"] for r in conn.execute("pragma index_list(launches)")]
    assert [c["name"] for c in conn.execute(f"pragma index_info({index})")] == ["item_id", "id"]


def _override_before_014(
    conn: sqlite3.Connection,
    symbol: str,
    tag: str,
    old: str | float,
    new: str | float,
    unit: str,
    reason: str,
    evidence: list[dict[str, str]],
    at: datetime,
    state: State,
    message: str,
) -> int:
    """A lasting override on snapshot 7 by an agent, written straight to a store before 014 as
    ``insert_override`` wrote it then: the write now stores its company, which such a store has no
    table for (spec 2026-12-02 share classes, 5.7)."""
    cursor = conn.execute(
        "insert into overrides (symbol, tag, old, new, unit, reason, evidence, lifetime,"
        " snapshot_id, principal, actor, client, at, state, message) values (?, ?, ?, ?, ?, ?, ?,"
        " 'lasting', 7, 'agent', 'claude-opus-5-5', 'claude-code/2.1', ?, ?, ?)",
        (
            *(symbol, tag, json.dumps(old), json.dumps(new), unit, reason, json.dumps(evidence)),
            *(dump_stamp(at), state, message),
        ),
    )
    conn.commit()
    return int(cursor.lastrowid or 0)


def test_migration_010_moves_the_applied_moat_overrides(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 009 holds TTMI's applied ``moat.class`` override, a dropped and a refused one
    of the tag, and an applied override of another tag. 010 adds the moat table (spec 2026-11-19
    8.3) and turns the applied one into its agent's row: the override's class, its old class the
    previous one, its reason, evidence, writer and time, judged on its UTC day, no snapshot. The
    override is dropped, "moved to the moat table", at a time the store reads; the others stay as
    they were, and the move writes no ledger row."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:9]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:9]
    at = datetime(2026, 11, 11, 21, 15, 30, 250000, tzinfo=UTC)
    filing = {"kind": "filing", "ref": "10-K 2025, segment note", "note": "margins below peers"}

    def override(symbol: str, tag: str, old: str | float, new: str | float, state: State) -> int:
        applied = state == "applied"
        unit = "class" if tag == "moat.class" else "ratio"
        message = "" if applied else "an override needs evidence"
        evidence = [filing] if applied else []
        return _override_before_014(
            conn, symbol, tag, old, new, unit, f"why {symbol} {tag}", evidence, at, state, message
        )

    replaced = override("NVO", "moat.class", "Wide", "Narrow", "applied")
    drop_override(conn, replaced, "replaced by override 9", at)
    moved = override("TTMI", "moat.class", "Narrow", "None", "applied")
    refused = override("RELX", "moat.class", "Narrow", "Wide", "refused-evidence")
    runway = override("TTMI", "return.runway", 0.3, 0.15, "applied")
    before = {i: override_row(conn, i) for i in (replaced, moved, refused, runway)}

    started = datetime.now(UTC)
    assert migrate(conn) == _ALL[9:]
    finished = datetime.now(UTC)

    assert applied_versions(conn) == list(range(1, 20))
    columns = [
        (r["name"], r["type"], r["notnull"], r["pk"])
        for r in conn.execute("pragma table_info(moat_classes)")
    ]
    assert columns == [
        ("symbol", "TEXT", 0, 1),
        ("class", "TEXT", 1, 0),
        ("source", "TEXT", 1, 0),
        ("file_version", "TEXT", 0, 0),
        ("judged_on", "TEXT", 1, 0),
        ("previous", "TEXT", 0, 0),
        ("reason", "TEXT", 0, 0),
        ("evidence", "TEXT", 0, 0),
        ("principal", "TEXT", 1, 0),
        ("actor", "TEXT", 0, 0),
        ("client", "TEXT", 0, 0),
        ("at", "TEXT", 1, 0),
        ("snapshot_id", "INTEGER", 0, 0),
        ("company_id", "INTEGER", 0, 0),
    ]
    assert [r["symbol"] for r in conn.execute("select symbol from moat_classes")] == ["TTMI"]
    assert moat_row(conn, "TTMI") == MoatRow(
        symbol="TTMI",
        moat="None",
        source="agent",
        file_version=None,
        judged_on=date(2026, 11, 11),
        previous="Narrow",
        reason="why TTMI moat.class",
        evidence=(filing,),
        principal="agent",
        actor="claude-opus-5-5",
        client="claude-code/2.1",
        at=at,
        snapshot_id=None,
    )
    after = override_row(conn, moved)
    assert after is not None and after.dropped_at is not None
    assert after.dropped_at.utcoffset() == timedelta(0)
    second = timedelta(seconds=1)
    assert started - second <= after.dropped_at <= finished + second
    assert after == replace(
        before[moved],
        state="dropped",
        drop_reason="moved to the moat table",
        dropped_at=after.dropped_at,
    )
    for i in (replaced, refused, runway):
        assert override_row(conn, i) == before[i]
    assert conn.execute("select count(*) from ledger").fetchone()[0] == 0


def test_migration_011_marks_the_made_reviews_and_seeds_the_held_ones(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 010 holds six reviews of ACME, which has an applied override: one an
    override's write made (no refresh), one a moat write's revalue wrote, one a full refresh wrote
    that a report cites, one a price refresh wrote, one a revalue naming ACME wrote with no moat
    write before it, and one of the revalue that ACME's row of the moat table names. 011 (spec
    2026-11-23 held reviewed value, 5.1 and 5.12) marks the first three and the last made, leaves
    the other two readings, and names ACME's newest made review as the one it holds. BETA's
    override was dropped: its review is a reading and BETA holds none. GAMA has an applied
    override and one review, a full refresh's that no report cites: the migration marks it made
    and GAMA holds it, so no company with an applied override is left without a review. The log
    gains a kind, none on the rows before, and a work item the two ids of a held record."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:10]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:10]
    at = datetime(2026, 11, 12, 10, 0, 0, 500000, tzinfo=UTC)

    def override(symbol: str) -> int:
        evidence = [{"kind": "filing", "ref": "10-K 2025", "note": ""}]
        return _override_before_014(
            conn, symbol, "growth.belief", 0.1, 0.08, "ratio", "why", evidence, at, "applied", ""
        )

    def refresh(kind: str, symbols: str | None, started: str) -> int:
        cursor = conn.execute(
            "insert into refreshes (kind, symbols, status, started_at, policy_version,"
            " method_version, settings_hash) values (?, ?, 'done', ?, 'p', 'm', 'h')",
            (kind, symbols, started),
        )
        return int(cursor.lastrowid or 0)

    def review(symbol: str, snapshot_id: int, refresh_id: int | None) -> int:
        cursor = conn.execute(
            "insert into reviews (symbol, snapshot_id, refresh_id, created_at, value, bridge,"
            " override_ids, policy_version, method_version, review_method, settings_hash, result)"
            " values (?, ?, ?, ?, '41.25', '[]', '[1]', 'p', 'm', 'fairband-review/1', 'h', '{}')",
            (symbol, snapshot_id, refresh_id, f"2026-11-12T10:0{snapshot_id}:00+00:00"),
        )
        return int(cursor.lastrowid or 0)

    override("ACME")
    drop_override(conn, override("BETA"), "wrong", at)
    override("GAMA")
    moat_revalue = refresh("revalue", '["ACME"]', "2026-11-12T10:00:01.250000+00:00")
    full = refresh("full", None, "2026-11-12T11:00:00+00:00")
    price = refresh("price", None, "2026-11-12T12:00:00+00:00")
    plain_revalue = refresh("revalue", '["ACME"]', "2026-11-12T13:00:00+00:00")
    table_revalue = refresh("revalue", '["ACME"]', "2026-11-10T09:00:00+00:00")
    conn.execute(
        "insert into ledger (at, principal, kind, symbol, summary)"
        " values ('2026-11-12T10:00:00.500000+00:00', 'agent', 'moat', 'ACME', 'Narrow to Wide')"
    )
    conn.execute(
        "insert into moat_classes (symbol, class, source, judged_on, principal, at, snapshot_id)"
        " values ('ACME', 'Wide', 'agent', '2026-11-10', 'agent', '2026-11-10T09:00:00+00:00', 1)"
    )
    of_table = review("ACME", 1, table_revalue)
    written = review("ACME", 2, None)
    of_moat = review("ACME", 3, moat_revalue)
    cited = review("ACME", 4, full)
    repriced = review("ACME", 5, price)
    revalued = review("ACME", 6, plain_revalue)
    dropped = review("BETA", 7, None)
    lone = review("GAMA", 8, full)
    conn.execute(
        "insert into reports (symbol, revision, mode, stance, sections, snapshot_id, review_id,"
        " principal, created_at) values ('ACME', 1, 'full report', 'hold', '[]', 4, ?, 'agent',"
        " '2026-11-12T11:30:00+00:00')",
        (cited,),
    )
    conn.execute(
        "insert into review_log (at, symbol, snapshot_id, review_id)"
        " values ('2026-11-12T10:02:00+00:00', 'ACME', 2, ?)",
        (written,),
    )
    conn.execute(
        "insert into work_items (symbol, mode, note, origin, posted_by, posted_at, state,"
        " expiry_valid_until) values ('ACME', 'valuation review', 'expired 2026-11-01', 'expiry',"
        " 'system', '2026-11-12T09:00:00+00:00', 'pending', '2026-11-01')"
    )
    conn.commit()

    assert migrate(conn) == _ALL[10:]

    assert applied_versions(conn) == list(range(1, 20))
    kinds = {r["id"]: (r["kind"], r["made_id"]) for r in conn.execute("select * from reviews")}
    assert kinds == {
        of_table: ("made", None),
        written: ("made", None),
        of_moat: ("made", None),
        cited: ("made", None),
        repriced: ("reading", None),
        revalued: ("reading", None),
        dropped: ("made", None),  # an override's write made it; BETA holds none now
        lone: ("made", None),
    }
    held = {r["symbol"]: dict(r) for r in conn.execute("select * from held_reviews")}
    assert set(held) == {"ACME", "GAMA"}
    assert held["ACME"] == {
        "symbol": "ACME",
        "review_id": cited,
        "made_at": "2026-11-12T10:04:00+00:00",
        "read_again_at": None,
        "newer_period": None,
        "dropped": "[]",
        "reading_value": None,
        "reading_refusal": None,
        "reading_at": None,
        "early_at": None,
        "company_id": _tickers(conn)["ACME"]["company_id"],
    }
    assert (held["GAMA"]["review_id"], held["GAMA"]["made_at"]) == (
        lone,
        "2026-11-12T10:08:00+00:00",
    )
    assert [r["kind"] for r in conn.execute("select kind from review_log")] == [None]
    item = work_item(conn, 1)
    assert (item.expiry_valid_until, item.expiry_review_id, item.expiry_secondary_id) == (
        date(2026, 11, 1),
        None,
        None,
    )


def test_migration_012_restates_the_logged_forward_pe_to_the_analysts_eps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 011 holds multiples-log rows written under a method before 1.10, whose
    forward P/E is the price over the anchor's raw NTM EPS less its stock-pay adjustment. 012
    (method 16.7) puts each on the raw figure, from the ``anchor`` of the row's own snapshot:
    the logged figure × (raw − adjustment) ÷ raw. ACME's 20.0 on a raw 5.00 less 1.00 reads
    16.0, and its repriced row's 22.5 reads 18.0. FXCO's row holds a price in US dollars and a
    snapshot in another currency, and the ratio restates it all the same. NILS's adjustment is
    nil, so its row keeps its text. A row is blanked where its snapshot cannot say what the raw
    figure was: GROW's, a revenue-growth snapshot with no anchor; SWAP's and KEPT's, whose
    snapshot holds no forward P/E, the figure being an earlier write's of the day; DIFF's, whose
    snapshot holds another figure; GONE's, with no snapshot; NEGS's, whose raw figure is below
    zero, a loss that has no forward P/E; BARE's, whose anchor records no adjustment; and JUNK's,
    whose snapshot's result is not JSON, which stops no migration. A row with no forward P/E has
    none after, and no other column of any row moves."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:11]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:11]
    at = datetime(2026, 11, 10, 9, 0, tzinfo=UTC)
    refresh = conn.execute(
        "insert into refreshes (kind, symbols, status, started_at, policy_version,"
        " method_version, settings_hash) values ('full', null, 'done', ?, 'p', 'm', 'h')",
        (at.isoformat(),),
    ).lastrowid

    def snapshot(symbol: str, intermediates: dict[str, object]) -> int:
        cursor = conn.execute(
            "insert into snapshots (symbol, refresh_id, created_at, data_date, valid_until,"
            " flags, policy_version, method_version, result) values (?, ?, ?, '2026-11-10',"
            " '2027-02-01', '[]', 'p', 'm', ?)",
            (symbol, refresh, at.isoformat(), json.dumps({"intermediates": intermediates})),
        )
        return int(cursor.lastrowid or 0)

    def anchored(raw: float, adjustment: float, forward_pe: float | None) -> dict[str, object]:
        """A Mature Growth snapshot's records of a method before 1.10."""
        found: dict[str, object] = {
            "anchor": {"ntm_eps_raw": raw, "sbc_adjustment_per_share": adjustment},
            "eps": {"reported": 4.0, "clean": 4.0, "forward": raw - adjustment},
        }
        return found if forward_pe is None else found | {"multiples": {"pe_forward": forward_pe}}

    def log(symbol: str, day: str, price: float, forward: float | None, by: int | None) -> None:
        log_multiples(conn, symbol, date.fromisoformat(day), price, 30.0, 29.0, forward, by, 1, at)

    fx = 400.0 / 42.48  # a price of USD 50.00 read at 8.0 SEK per USD, over 47.20 less 4.72 SEK
    plain = 150.0 / 5.9
    log("ACME", "2026-11-10", 80.0, 20.0, snapshot("ACME", anchored(5.0, 1.0, 20.0)))
    log("ACME", "2026-11-11", 90.0, 22.5, snapshot("ACME", anchored(5.0, 1.0, 22.5)))
    log("FXCO", "2026-11-10", 50.0, fx, snapshot("FXCO", anchored(47.2, 4.72, fx)))
    log("NILS", "2026-11-10", 150.0, plain, snapshot("NILS", anchored(5.9, 0.0, plain)))
    growth = {"eps": {"forward": 2.214}, "multiples": {"pe_forward": 67.75}}
    log("GROW", "2026-11-10", 150.0, 67.75, snapshot("GROW", growth))
    stable = {"eps": {"forward": None}, "multiples": {"pe_forward": None}}
    log("SWAP", "2026-11-10", 150.0, 17.0, snapshot("SWAP", stable))
    log("KEPT", "2026-11-10", 80.0, 20.0, snapshot("KEPT", anchored(5.0, 1.0, None)))
    log("DIFF", "2026-11-10", 80.0, 20.0, snapshot("DIFF", anchored(5.0, 1.0, 21.0)))
    log("GONE", "2026-11-10", 80.0, 20.0, None)
    log("LOSS", "2026-11-10", 80.0, None, snapshot("LOSS", anchored(5.0, 1.0, 20.0)))
    # the analysts expect a loss, and a negative adjustment had lifted the EPS above zero
    log("NEGS", "2026-11-10", 46.0, 7666.0, snapshot("NEGS", anchored(-0.07, -0.076, 7666.0)))
    # an anchor that records no adjustment cannot say what the raw figure's share was
    bare = {"anchor": {"ntm_eps_raw": 5.0}, "multiples": {"pe_forward": 20.0}}
    log("BARE", "2026-11-10", 80.0, 20.0, snapshot("BARE", bare))
    junk = snapshot("JUNK", anchored(5.0, 1.0, 20.0))
    conn.execute("update snapshots set result = 'not json' where id = ?", (junk,))
    log("JUNK", "2026-11-10", 80.0, 20.0, junk)
    conn.commit()
    before = [tuple(r) for r in conn.execute("select * from multiples_log order by id")]

    assert migrate(conn) == _ALL[11:]

    assert applied_versions(conn) == list(range(1, 20))
    forward = {
        (r["symbol"], r["day"]): r["pe_forward"]
        for r in conn.execute("select symbol, day, pe_forward from multiples_log")
    }
    assert float(forward.pop(("ACME", "2026-11-10"))) == 16.0
    assert float(forward.pop(("ACME", "2026-11-11"))) == 18.0
    assert float(forward.pop(("FXCO", "2026-11-10"))) == pytest.approx(400.0 / 47.2, rel=1e-15)
    assert forward.pop(("NILS", "2026-11-10")) == repr(plain)  # the text as it was written
    assert set(forward.values()) == {None} and len(forward) == 9
    # the restated rows read through the store as any row does, and nothing else moved
    assert [r.pe_forward for r in multiples_log_for(conn, "ACME")] == [16.0, 18.0]
    columns = [r[1] for r in conn.execute("pragma table_info(multiples_log)")]
    at_forward = columns.index("pe_forward")
    after = [tuple(r) for r in conn.execute("select * from multiples_log order by id")]
    assert [r[:at_forward] + r[at_forward + 1 :] for r in after] == [
        r[:at_forward] + r[at_forward + 1 :] for r in before
    ]


def test_migration_013_adds_the_results_checks_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A database at 012 holds a finished run. 013 adds the results check's two tables (spec
    2026-11-27 automatic refresh, 4.4), empty: one row a check that ended, and one row a filing
    that made a company a candidate, keyed by the company and the filing's time, with an index on
    a candidate's outcome. The run reads as before, and its table gains no column."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:12]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:12]
    at = datetime(2026, 11, 30, 9, 30, tzinfo=UTC)
    refresh_id = create_refresh(
        conn, "scoped", ["ACME"], "fairband-policy-v19", "fairband-mechanical/1.10", at, "h"
    )
    finish_refresh(conn, refresh_id, "done", at + timedelta(minutes=1))
    run = latest_refresh(conn)
    refresh_columns = [tuple(r) for r in conn.execute("pragma table_info(refreshes)")]

    assert migrate(conn) == _ALL[12:]

    assert applied_versions(conn) == list(range(1, 20))
    assert latest_refresh(conn) == run
    assert [tuple(r) for r in conn.execute("pragma table_info(refreshes)")] == refresh_columns

    def columns(table: str) -> list[tuple[str, str, int, int]]:
        return [
            (r["name"], r["type"], r["notnull"], r["pk"])
            for r in conn.execute(f"pragma table_info({table})")
        ]

    assert columns("results_checks") == [
        ("id", "INTEGER", 0, 1),
        ("started_at", "TEXT", 1, 0),
        ("finished_at", "TEXT", 1, 0),
        ("asked_from", "TEXT", 1, 0),
        ("asked_to", "TEXT", 1, 0),
        ("filings", "INTEGER", 1, 0),
        ("probed", "INTEGER", 1, 0),
        ("confirmed", "INTEGER", 1, 0),
        ("refresh_id", "INTEGER", 0, 0),
        ("error", "TEXT", 0, 0),
    ]
    assert columns("results_candidates") == [
        ("symbol", "TEXT", 1, 1),
        ("accepted_at", "TEXT", 1, 2),
        ("form", "TEXT", 1, 0),
        ("first_seen_at", "TEXT", 1, 0),
        ("last_probed_at", "TEXT", 0, 0),
        ("outcome", "TEXT", 1, 0),
        ("refresh_id", "INTEGER", 0, 0),
    ]
    for table in ("results_checks", "results_candidates"):
        assert conn.execute(f"select count(*) from {table}").fetchone()[0] == 0, table
    names = [
        (r["origin"], r["name"]) for r in conn.execute("pragma index_list(results_candidates)")
    ]
    indexed = sorted(
        (origin, [c["name"] for c in conn.execute(f"pragma index_info({name})")])
        for origin, name in names
    )
    assert indexed == [("c", ["outcome", "symbol"]), ("pk", ["symbol", "accepted_at"])]


# The research records of spec 2026-12-02 share classes, 5.7: each names a ticker in ``symbol``.
_RECORD_TABLES = (
    *("moat_classes", "overrides", "notes", "findings", "kill_criteria", "news_items"),
    *("guidance", "derivations", "reports", "judgments", "work_items", "ledger"),
    *("secondary_valuations", "sensitivities", "held_reviews"),
)
_STAMP_013 = "2026-12-01T09:30:00+00:00"


def _at_013(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection) -> None:
    """Migrate ``conn`` to 013, the schema before the company table."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:13]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:13]


def _refresh_013(conn: sqlite3.Connection, kind: str) -> int:
    cursor = conn.execute(
        "insert into refreshes (kind, status, started_at, policy_version, method_version,"
        " settings_hash) values (?, 'done', ?, 'p', 'm', 'h')",
        (kind, _STAMP_013),
    )
    return int(cursor.lastrowid or 0)


def _admit_013(
    conn: sqlite3.Connection, refresh_id: int, symbols: list[str], eligible: bool = True
) -> None:
    """The universe rows of ``refresh_id`` for ``symbols``, admitted or excluded."""
    conn.executemany(
        "insert into companies (symbol, refresh_id, is_adr, eligible, observed_at)"
        " values (?, ?, 0, ?, ?)",
        [(symbol, refresh_id, eligible, _STAMP_013) for symbol in symbols],
    )


def _response_013(
    conn: sqlite3.Connection,
    symbol: str,
    payload: object,
    *,
    provider: str = "fmp",
    endpoint: str = "profile",
    status: int = 200,
    error: str | None = None,
) -> None:
    """A stored vendor answer for ``symbol``: FMP's profile unless told otherwise. A text payload
    is stored as it is, anything else as its JSON."""
    text = payload if isinstance(payload, str) else json.dumps(payload)
    conn.execute(
        "insert into vendor_responses (provider, endpoint, params, symbol, http_status,"
        " observed_at, payload, error) values (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            provider,
            endpoint,
            json.dumps({"symbol": symbol}),
            symbol,
            status,
            _STAMP_013,
            text,
            error,
        ),
    )


def _snapshot_013(
    conn: sqlite3.Connection, symbol: str, refresh_id: int, value: str | None
) -> None:
    """A snapshot of ``symbol``: valued at ``value``, or refused with none."""
    conn.execute(
        "insert into snapshots (symbol, refresh_id, created_at, value, refusal, data_date,"
        " valid_until, flags, policy_version, method_version, result) values (?, ?, ?, ?, ?,"
        " '2026-11-30', '2027-02-28', '[]', 'p', 'm', '{}')",
        (symbol, refresh_id, _STAMP_013, value, None if value else "insufficient history"),
    )


def _name_in(conn: sqlite3.Connection, table: str, symbol: str) -> None:
    """A row of ``table`` that names ``symbol``, every other column it requires a placeholder."""
    values: dict[str, object] = {"symbol": symbol}
    for column in conn.execute(f"pragma table_info({table})"):
        if column["notnull"] and column["dflt_value"] is None and column["name"] != "symbol":
            values[column["name"]] = 0 if column["type"] == "INTEGER" else "x"
    marks = ", ".join("?" * len(values))
    conn.execute(
        f"insert into {table} ({', '.join(values)}) values ({marks})", tuple(values.values())
    )


def _tickers(conn: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    return {r["symbol"]: r for r in conn.execute("SELECT * FROM tickers")}


@pytest.fixture
def migrated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> sqlite3.Connection:
    """A store at 013 migrated to 014 (spec 2026-12-02 share classes, 5.1 and 5.13). The stored
    profiles: ALFA's CIK ``0000001001``, ALFB's ``1001``, BETA's ``0000002002``, GAMA's none and
    EPSI's payload not JSON. DELT has a snapshot and no profile, EPSI a snapshot. Two full
    refreshes and a scoped one between them: the first admits ALFA and BETA and excludes GAMA;
    the third, the latest universe, admits ALFA, ALFB, BETA and GAMA and excludes EPSI. ALFA
    trades more than ALFB and comes first in the alphabet, but its newest snapshot is refused and
    ALFB's has a value."""
    _at_013(tmp_path, monkeypatch, conn)
    first, scoped, latest = (_refresh_013(conn, kind) for kind in ("full", "scoped", "full"))
    _admit_013(conn, first, ["ALFA", "BETA"])
    _admit_013(conn, first, ["GAMA"], eligible=False)
    _admit_013(conn, latest, ["ALFA", "ALFB", "BETA", "GAMA"])
    _admit_013(conn, latest, ["EPSI"], eligible=False)
    _response_013(conn, "ALFA", [{"symbol": "ALFA", "cik": "0000001001", "averageVolume": 900}])
    _response_013(conn, "ALFB", [{"symbol": "ALFB", "cik": "1001", "averageVolume": 100}])
    _response_013(conn, "BETA", [{"symbol": "BETA", "cik": "0000002002"}])
    _response_013(conn, "GAMA", [{"symbol": "GAMA"}])
    _response_013(conn, "EPSI", "not json")
    _snapshot_013(conn, "ALFA", first, "41.0")
    _snapshot_013(conn, "ALFB", latest, "40.0")
    _snapshot_013(conn, "ALFA", scoped, None)
    _snapshot_013(conn, "DELT", latest, "12.0")
    _snapshot_013(conn, "EPSI", latest, "7.0")
    conn.commit()
    assert migrate(conn) == _ALL[13:]
    return conn


def test_014_gives_each_ticker_its_company(migrated: sqlite3.Connection) -> None:
    rows = {r["symbol"]: r for r in migrated.execute("SELECT * FROM tickers")}
    assert rows["ALFA"]["company_id"] == rows["ALFB"]["company_id"]
    assert rows["ALFA"]["cik"] == rows["ALFB"]["cik"] == "1001"
    assert (rows["ALFA"]["main"], rows["ALFB"]["main"]) == (0, 1)  # the valued one
    assert len({rows[s]["company_id"] for s in ("ALFB", "BETA", "GAMA", "DELT", "EPSI")}) == 5
    assert rows["GAMA"]["cik"] is None and rows["EPSI"]["cik"] is None
    assert all(rows[s]["main"] == 1 for s in ("BETA", "GAMA", "DELT", "EPSI"))
    assert all(r["linked"] == 0 for r in rows.values())


def test_014_numbers_the_companies_and_dates_the_tickers(migrated: sqlite3.Connection) -> None:
    """One id for each CIK, in the order of the CIK's first ticker by symbol, then one for each
    ticker with no CIK in symbol order; a company made after takes the next id. A ticker's first
    and last refresh are the least and the greatest full refresh that admitted it: GAMA's
    excluding row counts for nothing, and a ticker no universe admitted has neither."""
    rows = _tickers(migrated)
    ids = {symbol: row["company_id"] for symbol, row in rows.items()}
    assert ids == {"ALFA": 1, "ALFB": 1, "BETA": 2, "DELT": 3, "EPSI": 4, "GAMA": 5}
    assert [r[0] for r in migrated.execute("SELECT id FROM company_ids ORDER BY id")] == [
        1,
        2,
        3,
        4,
        5,
    ]
    dates = {s: (r["first_refresh_id"], r["last_refresh_id"]) for s, r in rows.items()}
    assert dates == {
        "ALFA": (1, 3),
        "ALFB": (3, 3),
        "BETA": (1, 3),
        "GAMA": (3, 3),
        "DELT": (None, None),
        "EPSI": (None, None),
    }
    assert ensure_company(migrated, "NEWT") == 6


def test_014_puts_the_main_tickers_a_universe_admitted_on_file(
    migrated: sqlite3.Connection,
) -> None:
    """The next full refresh keeps a company's main ticker where a full refresh admitted it
    (spec 2026-12-02 share classes, 5.4): the fill dates ALFB, BETA and GAMA, main tickers of the
    latest universe, and leaves DELT and EPSI, main tickers no universe admitted, undated."""
    assert mains_on_file(migrated) == {"ALFB", "BETA", "GAMA"}


def test_014_makes_the_busier_of_two_valued_tickers_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """Every ticker is in the latest universe and its newest snapshot has a value: the higher
    ``averageVolume`` of the usable profile is main, a missing one read as 0, and a tie goes to
    the first in the alphabet. KAPB trades more than KAPA. LAMA's profile has no
    ``averageVolume`` and LAMB's is 0, so LAMA, first in the alphabet, is main."""
    _at_013(tmp_path, monkeypatch, conn)
    full = _refresh_013(conn, "full")
    _admit_013(conn, full, ["KAPA", "KAPB", "LAMA", "LAMB"])
    for symbol, cik, volume in (
        ("KAPA", "3003", 100),
        ("KAPB", "3003", 900),
        ("LAMA", "4004", None),
        ("LAMB", "4004", 0),
    ):
        traded = {} if volume is None else {"averageVolume": volume}
        _response_013(conn, symbol, [{"symbol": symbol, "cik": cik, **traded}])
        _snapshot_013(conn, symbol, full, "10.0")
    conn.commit()

    assert migrate(conn) == _ALL[13:]

    rows = _tickers(conn)
    assert {s for s, r in rows.items() if r["main"]} == {"KAPB", "LAMA"}
    assert rows["KAPA"]["company_id"] == rows["KAPB"]["company_id"] != rows["LAMA"]["company_id"]


def test_014_makes_the_newest_snapshot_main_out_of_the_latest_universe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """No ticker of a company is in the latest universe: the one with the newest snapshot is main,
    a refused one as much as a valued one; with no snapshot, the first in the alphabet. An older
    universe and the profiles' volumes count for nothing here. MUAA trades more, comes first and
    holds a valued snapshot, but MUAB's refused one is newer; NUAB trades more than NUAA, and
    neither has a snapshot."""
    _at_013(tmp_path, monkeypatch, conn)
    older, latest = _refresh_013(conn, "full"), _refresh_013(conn, "full")
    _admit_013(conn, older, ["MUAA", "MUAB", "NUAA", "NUAB"])
    _admit_013(conn, latest, ["OTHR"])
    _admit_013(conn, latest, ["MUAA"], eligible=False)
    for symbol, cik, volume in (
        ("MUAA", "5005", 900),
        ("MUAB", "5005", 100),
        ("NUAA", "6006", 100),
        ("NUAB", "6006", 900),
    ):
        _response_013(conn, symbol, [{"symbol": symbol, "cik": cik, "averageVolume": volume}])
    _snapshot_013(conn, "MUAA", older, "10.0")
    _snapshot_013(conn, "MUAB", latest, None)
    conn.commit()

    assert migrate(conn) == _ALL[13:]

    assert {s for s, r in _tickers(conn).items() if r["main"]} == {"MUAB", "NUAA"}


def test_014_reads_a_cik_as_the_profile_parser_reads_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """The fill reads each profile's CIK, from a one-item list or a bare object, as ``cik_text``
    reads it (Review Focus 1): ``"0001652044"``, ``"1652044"``, the same with spaces and the
    number ``1652044`` are one company, and every form that gives no CIK leaves its ticker a
    company of its own."""
    values: list[object] = [
        *("0001652044", "1652044", " 0001652044 ", 1652044, "", None, "N/A", "0000000000"),
        *(True, 16520.5, "-1001", "1001.0", "١٠", -1001, "\t0042\n", False),
    ]
    _at_013(tmp_path, monkeypatch, conn)
    for i, value in enumerate(values):
        _response_013(conn, f"L{i:02d}", [{"symbol": f"L{i:02d}", "cik": value}])
        _response_013(conn, f"B{i:02d}", {"symbol": f"B{i:02d}", "cik": value})
    conn.commit()

    assert migrate(conn) == _ALL[13:]

    rows = _tickers(conn)
    assert {s: r["cik"] for s, r in rows.items()} == {
        f"{shape}{i:02d}": cik_text(value) for i, value in enumerate(values) for shape in "LB"
    }
    google = {r["company_id"] for r in rows.values() if r["cik"] == "1652044"}
    assert len(google) == 1 and sum(r["cik"] == "1652044" for r in rows.values()) == 8
    alone = [r["company_id"] for r in rows.values() if r["cik"] is None]
    assert len(alone) == len(set(alone)) == 22


def test_014_reads_the_newest_usable_profile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A usable profile is the stored answer of the highest id to FMP's ``profile`` for the
    symbol with HTTP 200, no error and a payload that is JSON. ALFA's newer answers are a failed
    call, a body stored with an error, a payload that is not JSON, another provider's answer and
    another endpoint's: its older usable one is read. BETA's newer usable answer replaces its
    older. GAMA has no usable answer and nothing else names it: it gets no row."""
    _at_013(tmp_path, monkeypatch, conn)
    _response_013(conn, "ALFA", [{"symbol": "ALFA", "cik": "1001"}])
    _response_013(conn, "BETA", [{"symbol": "BETA", "cik": "2002"}])
    _response_013(conn, "ALFA", [{"symbol": "ALFA", "cik": "9009"}], status=500)
    _response_013(conn, "ALFA", [{"symbol": "ALFA", "cik": "9009"}], error="unusable payload: x")
    _response_013(conn, "ALFA", '[{"symbol": "ALFA", "cik": "9009"')
    _response_013(conn, "ALFA", [{"symbol": "ALFA", "cik": "9009"}], provider="gf")
    _response_013(conn, "ALFA", [{"symbol": "ALFA", "cik": "9009"}], endpoint="quote")
    _response_013(conn, "BETA", [{"symbol": "BETA", "cik": "0001001"}])
    _response_013(conn, "GAMA", [{"symbol": "GAMA", "cik": "1001"}], status=404)
    conn.commit()

    assert migrate(conn) == _ALL[13:]

    rows = _tickers(conn)
    assert {s: r["cik"] for s, r in rows.items()} == {"ALFA": "1001", "BETA": "1001"}
    assert rows["ALFA"]["company_id"] == rows["BETA"]["company_id"]


def test_014_reads_the_newest_usable_profile_that_gives_a_cik(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A ticker's CIK is the CIK of its newest usable profile that gives one, as ``place`` keeps
    it: ALFA's newest profile is FMP's error object, stored with HTTP 200 and no error, which
    gives none, and its older profile's ``1001`` stands. ALFB's profile gives ``1001`` too, so the
    two are one company. GAMA's profiles give none: it has no CIK and a company of its own. The
    volume is the newest usable profile's: ALFA's error object reads as 0, so ALFB, which trades,
    is main."""
    _at_013(tmp_path, monkeypatch, conn)
    full = _refresh_013(conn, "full")
    _admit_013(conn, full, ["ALFA", "ALFB", "GAMA"])
    _response_013(conn, "ALFA", [{"symbol": "ALFA", "cik": "0000001001", "averageVolume": 900}])
    _response_013(conn, "GAMA", [{"symbol": "GAMA"}])
    _response_013(conn, "ALFA", {"Error Message": "x"})
    _response_013(conn, "GAMA", {"Error Message": "x"})
    _response_013(conn, "ALFB", [{"symbol": "ALFB", "cik": "1001", "averageVolume": 100}])
    conn.commit()

    assert migrate(conn) == _ALL[13:]

    rows = _tickers(conn)
    assert {s: r["cik"] for s, r in rows.items()} == {"ALFA": "1001", "ALFB": "1001", "GAMA": None}
    assert rows["ALFA"]["company_id"] == rows["ALFB"]["company_id"] != rows["GAMA"]["company_id"]
    assert {s for s, r in rows.items() if r["main"]} == {"ALFB", "GAMA"}


def test_014_gives_a_row_to_each_ticker_a_record_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A ticker that a research record of 5.7 names, and no profile or snapshot does (a note on a
    company never fetched), is a company of its own with no CIK, its main ticker: each of the
    fifteen tables is read. A ledger row that names no ticker gives no row."""
    _at_013(tmp_path, monkeypatch, conn)
    for table in _RECORD_TABLES:
        _name_in(conn, table, table.upper())
    conn.execute(
        "insert into ledger (at, principal, kind, summary) values (?, 'owner', 'note', 'none')",
        (_STAMP_013,),
    )
    conn.commit()

    assert migrate(conn) == _ALL[13:]

    rows = _tickers(conn)
    assert {s: (r["cik"], r["main"], r["linked"]) for s, r in rows.items()} == {
        table.upper(): (None, 1, 0) for table in _RECORD_TABLES
    }
    assert len({r["company_id"] for r in rows.values()}) == len(_RECORD_TABLES) == 15


# The eleven of ``_RECORD_TABLES`` that keep no rule of one a company: each gains ``company_id``.
_ELEVEN = (
    *("overrides", "notes", "findings", "kill_criteria", "news_items", "guidance"),
    *("derivations", "judgments", "ledger", "secondary_valuations", "sensitivities"),
)


def test_014_gives_each_research_record_its_company(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """Spec 2026-12-02 share classes, 5.7 and 5.13: each of the eleven tables gains
    ``company_id``, an integer with an index of its own, filled from the row's ticker. The rows
    of ALFA and ALFB, two tickers of one CIK, hold one company and BETA's another; a ledger row
    that names no ticker holds none."""
    _at_013(tmp_path, monkeypatch, conn)
    _response_013(conn, "ALFA", [{"symbol": "ALFA", "cik": "1001"}])
    _response_013(conn, "ALFB", [{"symbol": "ALFB", "cik": "0000001001"}])
    _response_013(conn, "BETA", [{"symbol": "BETA", "cik": "2002"}])
    for table in _ELEVEN:
        for symbol in ("ALFA", "ALFB", "BETA"):
            _name_in(conn, table, symbol)
    conn.execute(
        "insert into ledger (at, principal, kind, summary) values (?, 'owner', 'note', 'none')",
        (_STAMP_013,),
    )
    conn.commit()

    assert migrate(conn) == _ALL[13:]

    ids = {symbol: row["company_id"] for symbol, row in _tickers(conn).items()}
    assert ids["ALFA"] == ids["ALFB"] != ids["BETA"]
    for table in _ELEVEN:
        stored = [tuple(r) for r in conn.execute(f"select symbol, company_id from {table}")]
        named = [(symbol, ids[symbol]) for symbol in ("ALFA", "ALFB", "BETA")]
        assert stored == named + ([(None, None)] if table == "ledger" else []), table
        column = {r["name"]: r for r in conn.execute(f"pragma table_info({table})")}["company_id"]
        assert (column["type"], column["notnull"], column["dflt_value"]) == ("INTEGER", 0, None)
        index = [c["name"] for c in conn.execute(f"pragma index_info({table}_company)")]
        assert index == ["company_id"], table


def test_014_keeps_one_of_each_record_a_company(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """Spec 2026-12-02 share classes, 5.7 and 5.13: ALFA and ALFB, one CIK, each hold a held
    review, a judged moat class, a report and an open work item; BETA holds two reports and a file
    row of the moat table. After 014 the company holds one review, the newest made (ALFA's), one
    judged class, the newest written (ALFB's), and the revisions 1 and 2 in the order the reports
    were written (ALFB's first); both work items stay, and BETA's revisions and file row are as
    they were. The four tables gain ``company_id``, a file row none, under the indexes of one a
    company."""
    _at_013(tmp_path, monkeypatch, conn)
    _response_013(conn, "ALFA", [{"symbol": "ALFA", "cik": "1001"}])
    _response_013(conn, "ALFB", [{"symbol": "ALFB", "cik": "1001"}])
    _response_013(conn, "BETA", [{"symbol": "BETA", "cik": "2002"}])
    conn.executemany(
        "insert into held_reviews (symbol, review_id, made_at) values (?, ?, ?)",
        [("ALFA", 2, "2026-11-20T09:30:00+00:00"), ("ALFB", 1, "2026-11-02T09:30:00+00:00")],
    )
    conn.executemany(
        "insert into moat_classes (symbol, class, source, judged_on, principal, at)"
        " values (?, ?, ?, '2026-11-01', ?, ?)",
        [
            ("ALFA", "Wide", "agent", "agent", "2026-11-01T09:30:00+00:00"),
            ("ALFB", "Narrow", "owner", "owner", "2026-11-21T09:30:00+00:00"),
            ("BETA", "None", "file", "system", "2026-11-01T09:30:00+00:00"),
        ],
    )
    conn.executemany(
        "insert into reports (symbol, revision, mode, stance, sections, snapshot_id, principal,"
        " created_at) values (?, ?, 'full report', 'hold', '[]', 1, 'agent', ?)",
        [(s, r, _STAMP_013) for s, r in (("ALFB", 1), ("BETA", 1), ("ALFA", 1), ("BETA", 2))],
    )
    conn.executemany(
        "insert into work_items (symbol, mode, note, origin, posted_by, posted_at, state)"
        " values (?, 'full report', '', 'owner', 'owner', ?, 'pending')",
        [("ALFA", _STAMP_013), ("ALFB", _STAMP_013)],
    )
    conn.commit()

    assert migrate(conn) == _ALL[13:]

    ids = {symbol: row["company_id"] for symbol, row in _tickers(conn).items()}
    alfa, beta = ids["ALFA"], ids["BETA"]
    held = [
        tuple(r) for r in conn.execute("select symbol, review_id, company_id from held_reviews")
    ]
    assert held == [("ALFA", 2, alfa)]
    moat = [tuple(r) for r in conn.execute("select symbol, class, company_id from moat_classes")]
    assert sorted(moat) == [("ALFB", "Narrow", alfa), ("BETA", "None", None)]
    reports = conn.execute("select symbol, revision, company_id from reports order by id")
    assert [tuple(r) for r in reports] == [
        ("ALFB", 1, alfa),
        ("BETA", 1, beta),
        ("ALFA", 2, alfa),
        ("BETA", 2, beta),
    ]
    items = conn.execute("select symbol, state, company_id from work_items order by id")
    assert [tuple(r) for r in items] == [("ALFA", "pending", alfa), ("ALFB", "pending", alfa)]

    def indexes(table: str) -> dict[str, tuple[int, int, list[str]]]:
        """The indexes 014 adds on ``table``: unique or not, partial or not, the columns."""
        return {
            r["name"]: (
                r["unique"],
                r["partial"],
                [c["name"] for c in conn.execute(f"pragma index_info({r['name']})")],
            )
            for r in conn.execute(f"pragma index_list({table})")
            if r["origin"] == "c"
        }

    assert indexes("held_reviews") == {"held_reviews_company": (1, 0, ["company_id"])}
    assert indexes("moat_classes") == {"moat_classes_judged": (1, 1, ["company_id"])}
    assert indexes("reports") == {"reports_company_revision": (1, 0, ["company_id", "revision"])}
    assert indexes("work_items") == {"work_items_company": (0, 0, ["company_id"])}


def test_migration_014_adds_the_company_table(conn: sqlite3.Connection) -> None:
    """The company table (spec 2026-12-02 share classes, 5.1): one row a ticker, its company an id
    of ``company_ids``, indexed by company and by CIK, with one main ticker a company at most. An
    empty store gets both tables empty."""
    migrate(conn)

    def columns(table: str) -> list[tuple[str, str, int, int]]:
        return [
            (r["name"], r["type"], r["notnull"], r["pk"])
            for r in conn.execute(f"pragma table_info({table})")
        ]

    assert columns("company_ids") == [("id", "INTEGER", 0, 1)]
    assert columns("tickers") == [
        ("symbol", "TEXT", 0, 1),
        ("company_id", "INTEGER", 1, 0),
        ("cik", "TEXT", 0, 0),
        ("main", "INTEGER", 1, 0),
        ("linked", "INTEGER", 1, 0),
        ("first_refresh_id", "INTEGER", 0, 0),
        ("last_refresh_id", "INTEGER", 0, 0),
    ]
    keys = [
        (r["from"], r["table"], r["to"]) for r in conn.execute("pragma foreign_key_list(tickers)")
    ]
    assert keys == [("company_id", "company_ids", "id")]
    indexes = {
        r["name"]: (
            r["unique"],
            r["partial"],
            [c["name"] for c in conn.execute(f"pragma index_info({r['name']})")],
        )
        for r in conn.execute("pragma index_list(tickers)")
        if r["origin"] == "c"
    }
    assert indexes == {
        "tickers_company": (0, 0, ["company_id"]),
        "tickers_cik": (0, 0, ["cik"]),
        "tickers_main": (1, 1, ["company_id"]),
    }
    for table in ("company_ids", "tickers"):
        assert conn.execute(f"select count(*) from {table}").fetchone()[0] == 0, table
    with conn:
        conn.execute("insert into company_ids default values")
        conn.execute("insert into tickers (symbol, company_id, main) values ('ALFA', 1, 1)")
        conn.execute("insert into tickers (symbol, company_id) values ('ALFB', 1)")
    with pytest.raises(sqlite3.IntegrityError), conn:
        conn.execute("insert into tickers (symbol, company_id, main) values ('ALFC', 1, 1)")
    with pytest.raises(sqlite3.IntegrityError), conn:
        conn.execute("insert into tickers (symbol, company_id) values ('BETA', 2)")
    assert dict(_tickers(conn)["ALFB"]) == {
        "symbol": "ALFB",
        "company_id": 1,
        "cik": None,
        "main": 0,
        "linked": 0,
        "first_refresh_id": None,
        "last_refresh_id": None,
    }


def test_migration_015_adds_the_transactions_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A store at 014 takes 015: the table, empty, with its two triggers and the unique index on
    the row a reversal names (spec 2026-12-09 portfolio, 8.7)."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:14]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:14]
    assert migrate(conn) == _ALL[14:]
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
    assert {
        "transactions",
        "transactions_reverses",
        "transactions_never_changed",
        "transactions_never_deleted",
    } <= names
    assert conn.execute("SELECT count(*) FROM transactions").fetchone()[0] == 0


def test_migration_016_adds_the_slides_table_and_keeps_the_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A store at 015 with one report takes 016: the table of a report's slide fields, empty, with
    its index on the report and the row (spec 2026-12-17 slides view, 11), and 017's column of the
    computed table last; the report reads back as it was."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:15]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:15]
    sections = [{"heading": "Summary", "parts": ["Phones."]}]
    at = datetime(2026, 12, 17, 9, 30, tzinfo=UTC)
    report_id = insert_report(
        conn, "AAPL", "full report", "hold", sections, None, 4, None, None, None, OWNER, at
    )
    before = report_row(conn, report_id)

    assert migrate(conn) == _ALL[15:]

    assert before is not None and report_row(conn, report_id) == before
    assert [r["name"] for r in conn.execute("pragma table_info(report_slides)")] == [
        *("id", "report_id", "version", "fields", "cites", "principal", "actor", "client"),
        *("created_at", "segments"),
    ]
    [index] = conn.execute("pragma index_list(report_slides)").fetchall()
    assert index["name"] == "report_slides_report"
    columns = [c["name"] for c in conn.execute("pragma index_info(report_slides_report)")]
    assert columns == ["report_id", "id"]
    assert conn.execute("SELECT count(*) FROM report_slides").fetchone()[0] == 0


def test_migration_017_gives_a_deck_its_table_and_keeps_the_deck_on_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A store at 016 with one deck takes 017: the column of a deck's computed table of the
    quarter by segment, JSON text that may be null, last (spec 2026-12-19 slides segments, 9);
    the deck on file reads back as it was written, with no table."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:16]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:16]
    sections = [{"heading": "Summary", "parts": ["Phones."]}]
    at = datetime(2026, 12, 17, 9, 30, tzinfo=UTC)
    report_id = insert_report(
        conn, "AAPL", "full report", "hold", sections, None, 4, None, None, None, OWNER, at
    )
    cite = {"cite": "9%", "ref": "derived:1", "source": "A ratio."}
    with conn:
        conn.execute(
            "INSERT INTO report_slides (report_id, version, fields, cites, principal, actor,"
            " client, created_at) VALUES (?, 'fairband-slides/1', ?, ?, 'owner', NULL, NULL, ?)",
            (report_id, json.dumps({"call": {"title": "One"}}), json.dumps([cite]), dump_stamp(at)),
        )
    columns_before = [tuple(r) for r in conn.execute("pragma table_info(report_slides)")]

    assert migrate(conn) == _ALL[16:]

    columns = [tuple(r) for r in conn.execute("pragma table_info(report_slides)")]
    assert columns[:-1] == columns_before
    assert columns[-1] == (9, "segments", "TEXT", 0, None, 0)
    assert latest_slides(conn, report_id) == SlidesRow(
        id=1,
        report_id=report_id,
        version="fairband-slides/1",
        fields={"call": {"title": "One"}},
        cites=(cite,),
        principal="owner",
        actor=None,
        client=None,
        created_at=at,
        segments=None,
    )


def test_migration_018_adds_the_two_tables(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A store at 017 with one refresh takes 018: the table of the Quality rank's rankings and the
    table of a company's record and rank, both empty, each row citing a refresh, and a company's
    row its ranking (spec 2026-12-27 quality rank, 9); the refresh on file reads back as it was."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:17]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:17]
    at = datetime(2026, 12, 27, 9, 30, tzinfo=UTC)
    refresh_id = create_refresh(
        conn,
        "full",
        None,
        "fairband-policy-v20",
        "fairband-mechanical/1.11",
        at,
        EMPTY_SETTINGS_HASH,
    )
    before = latest_refresh(conn)

    assert migrate(conn) == _ALL[17:] == ["018_quality.sql", "019_valued_by.sql"]

    assert before is not None and latest_refresh(conn) == before and before.id == refresh_id
    assert [r["name"] for r in conn.execute("pragma table_info(quality_rankings)")] == [
        *("id", "refresh_id", "version", "hurdle", "limit_low", "limit_high", "ranked"),
        *("unranked", "made_at"),
    ]
    assert [r["name"] for r in conn.execute("pragma table_info(quality)")] == [
        *("symbol", "version", "refresh_id", "record", "recorded_at", "ranking_id", "rank"),
        "reason",
    ]
    references = {
        (table, r["from"], r["table"], r["to"])
        for table in ("quality_rankings", "quality")
        for r in conn.execute(f"pragma foreign_key_list({table})")
    }
    assert references == {
        ("quality_rankings", "refresh_id", "refreshes", "id"),
        ("quality", "refresh_id", "refreshes", "id"),
        ("quality", "ranking_id", "quality_rankings", "id"),
    }
    for table in ("quality_rankings", "quality"):
        assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0


def test_migration_019_names_the_method_on_every_admitted_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A store at 018 with one admitted and one excluded row of the universe takes 019: the column
    of the method that values a company, text that may be null, last; the admitted row, written
    before it, names ``mechanical``, and the excluded one names none (spec 2026-12-30 listed-only
    companies, 5.2)."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:18]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:18]
    at = datetime(2026, 12, 30, 9, 30, tzinfo=UTC)
    refresh_id = create_refresh(
        conn,
        "full",
        None,
        "fairband-policy-v20",
        "fairband-mechanical/1.11",
        at,
        EMPTY_SETTINGS_HASH,
    )
    with conn:
        conn.executemany(
            "INSERT INTO companies (symbol, refresh_id, industry, is_adr, eligible,"
            " exclusion_reason, observed_at) VALUES (?, ?, ?, 0, ?, ?, ?)",
            [
                ("ACME", refresh_id, "Machinery", True, None, dump_stamp(at)),
                ("FIRB", refresh_id, "Banks - Regional", False, "industry: Banks", dump_stamp(at)),
            ],
        )
    columns_before = [tuple(r) for r in conn.execute("pragma table_info(companies)")]

    assert migrate(conn) == _ALL[18:] == ["019_valued_by.sql"]

    columns = [tuple(r) for r in conn.execute("pragma table_info(companies)")]
    assert columns[:-1] == columns_before
    assert columns[-1] == (len(columns_before), "valued_by", "TEXT", 0, None, 0)
    rows = conn.execute("SELECT symbol, valued_by FROM companies ORDER BY symbol")
    assert [tuple(r) for r in rows] == [("ACME", "mechanical"), ("FIRB", None)]


# A store at 018 whose 014 was applied at ``_APPLIED_014``: 001 to 013 before it, 015 to 018 after
# every refresh, each time as the code writes it (spec 2026-12-30 listed-only companies).
_MIGRATED_013 = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
_BEFORE_014 = datetime(2026, 11, 20, 9, 30, tzinfo=UTC)
_APPLIED_014 = datetime(2026, 12, 3, 8, 0, 0, 250000, tzinfo=UTC)
_AFTER_014 = datetime(2026, 12, 5, 9, 30, tzinfo=UTC)
_MIGRATED_018 = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)


def _refresh_at(conn: sqlite3.Connection, kind: str, at: datetime) -> int:
    cursor = conn.execute(
        "INSERT INTO refreshes (kind, status, started_at, policy_version, method_version,"
        " settings_hash) VALUES (?, 'done', ?, 'p', 'm', 'h')",
        (kind, dump_stamp(at)),
    )
    return int(cursor.lastrowid or 0)


def _at_018_around_014(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection, after: list[str]
) -> list[int]:
    """Migrate ``conn`` to 018 with a full refresh started before 014 was applied, then one
    refresh of each kind of ``after`` started after it; the refreshes' ids in that order."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:13]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn, clock=lambda: _MIGRATED_013) == _ALL[:13]
        ids = [_refresh_at(conn, "full", _BEFORE_014)]
        conn.commit()
        (folder / _ALL[13]).write_bytes(_packaged(_ALL[13]))
        assert migrate(conn, clock=lambda: _APPLIED_014) == [_ALL[13]]
        ids += [
            _refresh_at(conn, kind, _AFTER_014 + timedelta(hours=n)) for n, kind in enumerate(after)
        ]
        conn.commit()
        for filename in _ALL[14:18]:
            (folder / filename).write_bytes(_packaged(filename))
        assert migrate(conn, clock=lambda: _MIGRATED_018) == _ALL[14:18]
    return ids


def _place_tickers(conn: sqlite3.Connection, rows: list[tuple[object, ...]]) -> None:
    """Rows of ``tickers``, each (symbol, company id, main, first refresh, last refresh), with no
    CIK and no link, each company id made first."""
    with conn:
        conn.executemany(
            "INSERT OR IGNORE INTO company_ids (id) VALUES (?)", [(row[1],) for row in rows]
        )
        conn.executemany(
            "INSERT INTO tickers (symbol, company_id, main, first_refresh_id, last_refresh_id)"
            " VALUES (?, ?, ?, ?, ?)",
            rows,
        )


def test_migration_019_forgets_a_main_ticker_014_guessed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """Spec 2026-12-30 listed-only companies: a main ticker whose newest full refresh started
    before migration 014 was applied is 014's guess, which no full refresh under the share
    classes ruled. A full refresh R1 ran before 014, one R2 after it, and 015 to 018 came after
    both. XN, company X's main ticker dated R1, loses its date and stays main, its first refresh
    kept, so it is no longer on file; XC, X's other ticker dated R1, Y, the main ticker R2 ruled,
    and Z, a new company's main ticker with no date, are as they were."""
    first, second = _at_018_around_014(tmp_path, monkeypatch, conn, ["full"])
    _place_tickers(
        conn,
        [
            ("XN", 1, 1, first, first),
            ("XC", 1, 0, first, first),
            ("Y", 2, 1, first, second),
            ("Z", 3, 1, None, None),
        ],
    )
    before = {symbol: dict(row) for symbol, row in _tickers(conn).items()}
    assert mains_on_file(conn) == {"XN", "Y"}

    assert migrate(conn) == ["019_valued_by.sql"]

    rows = {symbol: dict(row) for symbol, row in _tickers(conn).items()}
    assert rows["XN"] == before["XN"] | {"last_refresh_id": None}
    assert (rows["XN"]["main"], rows["XN"]["first_refresh_id"]) == (1, first)
    assert {s: rows[s] for s in ("XC", "Y", "Z")} == {s: before[s] for s in ("XC", "Y", "Z")}
    assert mains_on_file(conn) == {"Y"}


@pytest.mark.parametrize("after", [[], ["scoped"]], ids=["no refresh", "a scoped refresh"])
def test_migration_019_forgets_no_main_ticker_where_no_full_refresh_followed_014(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection, after: list[str]
) -> None:
    """The same store where no full refresh started after 014 was applied, a scoped one alone at
    most: the threshold is no refresh's, and no row changes."""
    first, *_ = _at_018_around_014(tmp_path, monkeypatch, conn, after)
    _place_tickers(
        conn,
        [
            ("XN", 1, 1, first, first),
            ("XC", 1, 0, first, first),
            ("Y", 2, 1, first, first),
            ("Z", 3, 1, None, None),
        ],
    )
    before = {symbol: dict(row) for symbol, row in _tickers(conn).items()}

    assert migrate(conn) == ["019_valued_by.sql"]

    assert {symbol: dict(row) for symbol, row in _tickers(conn).items()} == before
    assert mains_on_file(conn) == {"XN", "Y"}


def test_foreign_keys_enforced(conn: sqlite3.Connection) -> None:
    migrate(conn)
    with pytest.raises(sqlite3.IntegrityError), conn:
        conn.execute(
            "insert into refresh_items (refresh_id, symbol, status, updated_at)"
            " values (?, ?, ?, ?)",
            (99, "AAPL", "pending", "2026-11-01T00:00:00+00:00"),
        )


def test_applied_versions_without_table(conn: sqlite3.Connection) -> None:
    assert applied_versions(conn) == []


def test_checksum_mismatch_refuses(conn: sqlite3.Connection) -> None:
    migrate(conn)
    with conn:
        conn.execute("update schema_versions set checksum = 'tampered' where version = 1")
    with pytest.raises(ValueError, match="001_initial.sql"):
        migrate(conn)


def test_mismatch_refuses_before_applying_pending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    folder = _migrations_dir(tmp_path, {})
    monkeypatch.setattr(db, "_MIGRATIONS", folder)
    migrate(conn)
    (folder / "001_initial.sql").write_bytes(_packaged_initial() + b"\n-- edited\n")
    (folder / "002_more.sql").write_text("create table more (x integer);\n", encoding="utf-8")
    with pytest.raises(ValueError, match="001_initial.sql"):
        migrate(conn)
    assert applied_versions(conn) == [1]


def test_applied_version_missing_from_package_refuses(conn: sqlite3.Connection) -> None:
    migrate(conn)
    with conn:
        conn.execute(
            "insert into schema_versions values (99, '099_gone.sql', 'abc', '2026-11-01T00:00:00Z')"
        )
    with pytest.raises(ValueError, match="099_gone.sql"):
        migrate(conn)


def test_pending_files_apply_in_filename_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    folder = _migrations_dir(
        tmp_path,
        {
            "010_third.sql": "insert into second (x) values (2);\n",
            "002_second.sql": "create table second (x integer);\ninsert into second values (1);\n",
            "notes.txt": "not a migration\n",
        },
    )
    monkeypatch.setattr(db, "_MIGRATIONS", folder)
    assert migrate(conn) == ["001_initial.sql", "002_second.sql", "010_third.sql"]
    assert applied_versions(conn) == [1, 2, 10]
    assert [r[0] for r in conn.execute("select x from second order by rowid")] == [1, 2]


def test_failed_file_rolls_back_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    folder = _migrations_dir(
        tmp_path, {"002_broken.sql": "create table half (x integer);\nselect * from nowhere;\n"}
    )
    monkeypatch.setattr(db, "_MIGRATIONS", folder)
    with pytest.raises(sqlite3.OperationalError):
        migrate(conn)
    assert not conn.in_transaction
    assert applied_versions(conn) == [1]
    names = {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}
    assert "half" not in names


def test_pragmas(tmp_path: Path) -> None:
    path = tmp_path / "new" / "dir" / "f.db"
    with closing(connect(path)) as conn:
        assert path.parent.is_dir()
        assert conn.execute("pragma journal_mode").fetchone()[0] == "wal"
        assert conn.execute("pragma foreign_keys").fetchone()[0] == 1
        assert conn.execute("pragma synchronous").fetchone()[0] == 2  # FULL
        assert conn.execute("select 1 as one").fetchone()["one"] == 1


def test_a_write_waits_30_seconds_for_the_write_lock(tmp_path: Path) -> None:
    """A connection waits 30 seconds for another connection's write lock before SQLite gives up
    with "database is locked" (the founder, 2026-12-03, B-360). Python's default, 5 seconds, ran
    out on a slow disk: once in a full refresh of 1,598 tickers and twice on the CI's Windows
    runner."""
    assert LOCK_WAIT_SECONDS == 30.0
    with closing(connect(tmp_path / "f.db")) as conn:
        assert conn.execute("pragma busy_timeout").fetchone()[0] == 30_000


def test_cli_migrate(tmp_path: Path) -> None:
    env = {**os.environ, "FAIRBAND_DATA_DIR": str(tmp_path / "data")}

    def run() -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "fairband", "migrate"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            env=env,
        )

    first = run()
    assert first.returncode == 0, first.stderr
    assert first.stdout.splitlines() == [
        "Applied 001_initial.sql",
        "Applied 002_designation.sql",
        "Applied 003_facts_by_response.sql",
        "Applied 004_settings_and_watchlists.sql",
        "Applied 005_agents.sql",
        "Applied 006_report.sql",
        "Applied 007_secondary_fx.sql",
        "Applied 008_record_currency.sql",
        "Applied 009_launches.sql",
        "Applied 010_moat_classes.sql",
        "Applied 011_held_reviews.sql",
        "Applied 012_forward_pe_as_stated.sql",
        "Applied 013_results_check.sql",
        "Applied 014_share_classes.sql",
        "Applied 015_transactions.sql",
        "Applied 016_slides.sql",
        "Applied 017_slides_segments.sql",
        "Applied 018_quality.sql",
        "Applied 019_valued_by.sql",
    ]
    assert (tmp_path / "data" / "fairband.db").is_file()
    second = run()
    assert second.returncode == 0 and second.stdout.splitlines() == ["No migrations to apply."]
