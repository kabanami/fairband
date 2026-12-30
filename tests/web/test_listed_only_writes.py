"""Research is closed for a listed-only company (spec 2026-12-30 listed-only companies, 5.7;
``method.md`` section 1), on the database of ``conftest.py`` with AAPL listed only: its row of the
universe names no method. Every write of a research record, from the page or from an agent, is
refused 409 with one sentence and writes nothing, the ledger included, and so are the Valuation
tab's read and trial (5.6). The owner's notes, the watchlists and the portfolio's transactions
stay open, and so does a derivation, arithmetic on stored figures. A row excluded from the
universe names no method either, and is not listed only: it refuses nothing (5.2)."""

from contextlib import closing
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from support.engine_companies import mature_growth_inputs
from support.reports import body
from support.slides import deck
from support.web import CREATED, HEADER, TODAY
from support.web_app import list_only

from fairband.engine.overrides import TAGS, current_reading, unit_in
from fairband.engine.route import value_company
from fairband.engine.types import money_of
from fairband.policy import Policy
from fairband.store.db import connect, transaction
from fairband.store.ledger import Writer
from fairband.store.overrides import insert_override
from fairband.store.reports import insert_report
from fairband.store.research import add_kill_criterion
from fairband.store.snapshots import insert_snapshot, latest_snapshot
from fairband.web.identity import ACTOR_HEADER, CLIENT_HEADER, PRINCIPAL_HEADER

AGENT = HEADER | {
    PRINCIPAL_HEADER: "agent",
    ACTOR_HEADER: "claude-opus-5-5",
    CLIENT_HEADER: "claude-code/2.1",
}
WRITER = Writer("agent", "claude-opus-5-5", "claude-code/2.1")
REFUSED = "AAPL is listed only: Fairband has no method for its industry"
TRANSCRIPT = {"kind": "transcript", "ref": "Q3 call", "note": ""}
OVERRIDE = {
    "tag": "growth.belief",
    "new": 0.08,
    "reason": "guidance raised",
    "evidence": [TRANSCRIPT],
    "lifetime": "lasting",
}
# The tables a research write writes to, the ledger among them, and those a write's revalue does.
TABLES = (
    "work_items",
    "findings",
    "kill_criteria",
    "news_items",
    "guidance",
    "overrides",
    "reviews",
    "held_reviews",
    "review_log",
    "secondary_valuations",
    "moat_classes",
    "snapshots",
    "refreshes",
    "reports",
    "judgments",
    "report_slides",
    "sensitivities",
    "ledger",
)
# The writes of spec 5.7 and the Valuation tab's read and trial (5.6), by name (``_calls``).
WRITES = (
    "work item",
    "finding",
    "kill criterion",
    "news item",
    "kill criterion's state",
    "guidance",
    "override",
    "override's drop",
    "Review again",
    "secondary valuation",
    "moat class",
    "owner's return",
    "Save",
    "report",
    "slides",
    "sensitivity grid",
    "Valuation tab's read",
    "Valuation tab's trial",
)


@pytest.fixture
def listed_only(db_path: Path) -> dict[str, int]:
    """AAPL listed only, with the records a write names by id written while it was mechanical: a
    kill criterion, an agent's applied override of its belief and a report, each on its snapshot;
    then its row of the universe names no method (``list_only``). Their ids by name, and the
    snapshot's."""
    tag = "growth.belief"
    with closing(connect(db_path)) as conn, transaction(conn):
        snapshot = latest_snapshot(conn, "AAPL")
        assert snapshot is not None
        criterion = add_kill_criterion(conn, "AAPL", "gross margin below 40%", WRITER, CREATED)
        override = insert_override(
            conn, "AAPL", tag, current_reading(snapshot.result, tag), 0.08,
            unit_in(TAGS[tag].unit, money_of(snapshot.result)[1]), "guidance raised",
            [TRANSCRIPT], "lasting", None, None, snapshot.id, WRITER, CREATED, "applied", "",
        )  # fmt: skip
        sections = [{"heading": "Summary", "parts": ["Plain words."]}]
        report = insert_report(
            conn, "AAPL", "full report", "hold", sections, None, snapshot.id, None, None, None,
            WRITER, CREATED,
        )  # fmt: skip
    list_only(db_path, "AAPL")
    return {"snapshot": snapshot.id, "criterion": criterion, "override": override, "report": report}


def _calls(ids: dict[str, int]) -> dict[str, tuple[str, str, Any, dict[str, str]]]:
    """Each call of ``WRITES``, by name: its method, its path, a body its route would otherwise
    take, ``None`` for none, and the writer's headers; ``ids`` are ``listed_only``'s."""
    guidance = {
        "metric": "revenue",
        "period": "2026",
        "low": 24e9,
        "high": 25e9,
        "basis": "gaap",
        "asOf": "2026-10-28",
        "text": "We see revenue of 24 to 25 billion.",
        "source": "response:12/0/content",
    }
    secondary = {
        "reason": "the services segment carries the company",
        "evidence": [TRANSCRIPT],
        "parts": [
            {"name": "the business", "fcff": [1e10, 1.05e10, 1.1e10], "terminalGrowth": 0.02}
        ],
    }
    sensitivity = {
        "rowTag": "growth.belief",
        "rowValues": [0.05, 0.08],
        "colTag": "return.runway",
        "colValues": [0.10, 0.20],
    }
    changes = {"set": [{"tag": "growth.belief", "value": 0.06}]}
    saved = changes | {"snapshot": ids["snapshot"], "overrides": [ids["override"]]}
    company = "/api/companies/AAPL"
    return {
        "work item": ("POST", "/api/inbox", {"symbol": "AAPL", "mode": "full report"}, HEADER),
        "finding": (
            "POST",
            f"{company}/findings",
            {"asOf": "2026-07-31", "text": "a new plant", "source": TRANSCRIPT},
            AGENT,
        ),
        "kill criterion": (
            "POST",
            f"{company}/kill-criteria",
            {"text": "gross margin below 40%"},
            AGENT,
        ),
        "news item": (
            "POST",
            f"{company}/news-items",
            {"date": "2026-10-30", "headline": "Q4 results", "source": "response:12", "text": "t"},
            AGENT,
        ),
        "kill criterion's state": (
            "PATCH",
            f"/api/kill-criteria/{ids['criterion']}",
            {"state": "retired", "reason": "the segment was sold"},
            AGENT,
        ),
        "guidance": ("POST", f"{company}/guidance", guidance, AGENT),
        "override": ("POST", f"{company}/overrides", OVERRIDE, AGENT),
        "override's drop": (
            "DELETE",
            f"/api/overrides/{ids['override']}",
            {"reason": "guidance withdrawn"},
            AGENT,
        ),
        "Review again": ("POST", f"{company}/review", None, AGENT),
        "secondary valuation": ("POST", f"{company}/secondary", secondary, AGENT),
        "moat class": ("PUT", f"{company}/moat", {"class": "Narrow"}, HEADER),
        "owner's return": ("DELETE", f"{company}/moat", None, HEADER),
        "Save": ("PUT", f"{company}/valuation", saved, HEADER),
        "report": ("POST", f"{company}/reports", body(ids["snapshot"]), AGENT),
        "slides": ("POST", f"/api/reports/{ids['report']}/slides", {"fields": deck()}, AGENT),
        "sensitivity grid": ("POST", f"{company}/sensitivities", sensitivity, AGENT),
        "Valuation tab's read": ("GET", f"{company}/page/valuation", None, HEADER),
        "Valuation tab's trial": ("POST", f"{company}/valuation/trial", changes, HEADER),
    }


def _dump(db_path: Path) -> dict[str, list[tuple[Any, ...]]]:
    """Every row of each of ``TABLES``, in the order it was written."""
    with closing(connect(db_path)) as conn:
        return {
            table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY rowid")]
            for table in TABLES
        }


@pytest.mark.parametrize("write", WRITES)
def test_a_research_write_is_refused(
    client: TestClient, db_path: Path, listed_only: dict[str, int], write: str
) -> None:
    """Each call answers 409 with the sentence, before any write: no table of a research record
    and no ledger row changes."""
    method, path, posted, headers = _calls(listed_only)[write]
    before = _dump(db_path)
    r = client.request(method, path, json=posted, headers=headers)
    assert (r.status_code, r.json()) == (409, {"detail": REFUSED})
    assert _dump(db_path) == before


@pytest.mark.usefixtures("listed_only")
def test_the_open_writes_are_taken(client: TestClient, db_path: Path, policy: Policy) -> None:
    """The owner's note, a watchlist entry and a portfolio buy of the listed-only AAPL are taken
    as any company's (spec 5.7), once the value stage has written its refusal: a buy needs a Screen
    row with a price (spec 2026-12-09 portfolio, 8.6), and the row of a listed-only company whose
    newest snapshot a method made reads as one with no snapshot (5.8; ``listed_only.as_shown``)."""
    inputs = replace(mature_growth_inputs(), symbol="AAPL", valued_by=None)
    with closing(connect(db_path)) as conn:
        insert_snapshot(conn, value_company(inputs, None, policy, TODAY), 1, clock=lambda: CREATED)
    note = client.post("/api/companies/AAPL/notes", json={"text": "a bank now"}, headers=HEADER)
    assert note.status_code == 201, note.text
    made = client.post("/api/watchlists", json={"name": "Banks"}, headers=HEADER)
    assert made.status_code == 201, made.text
    entry = client.put(f"/api/watchlists/{made.json()['id']}/symbols/AAPL", headers=HEADER)
    assert entry.status_code == 200, entry.text
    buy = {"kind": "buy", "date": "2026-10-30", "ticker": "AAPL", "shares": "5", "price": "150"}
    bought = client.post(
        "/api/portfolio/transactions", json={"key": "k1", "rows": [buy]}, headers=HEADER
    )
    assert bought.status_code == 200, bought.text
    assert [row["ticker"] for row in bought.json()["rows"]] == ["AAPL"]


@pytest.mark.usefixtures("listed_only")
def test_derive_answers_for_a_listed_only_company(client: TestClient) -> None:
    """``derive``, arithmetic on stored figures, runs no engine and stays open (spec 5.6)."""
    asked = {
        "derivations": [
            {"operation": "ratio", "a": "policy:required_return", "b": "policy:terminal_growth"}
        ]
    }
    r = client.post("/api/companies/AAPL/derivations", json=asked, headers=AGENT)
    assert r.status_code == 201, r.text
    [derived] = r.json()["derivations"]
    assert derived["value"] is not None and derived["unit"] == "multiple"


@pytest.mark.usefixtures("listed_only", "stored_inputs")
def test_an_excluded_row_refuses_nothing(client: TestClient, db_path: Path) -> None:
    """Spec 5.2: a row the universe excluded names no method and is not listed only, as JPM's is
    on a store migrated before its first full refresh. An override's write for it is taken as
    today."""
    with closing(connect(db_path)) as conn, transaction(conn):
        conn.execute(
            "UPDATE companies SET eligible = 0, exclusion_reason = 'industry: Banks - Diversified'"
            " WHERE symbol = 'AAPL'"
        )
    r = client.post("/api/companies/AAPL/overrides", json=OVERRIDE, headers=AGENT)
    assert r.status_code == 201, r.text
    assert r.json()["override"]["state"] == "applied"
