"""Share classes on the web (spec 2026-12-02 share classes, 5.10; ``method.md`` section 10), on the
database of ``conftest.py`` with a second ticker of AAPL's company: AAPL.B, placed under AAPL's
CIK, admitted by the universe of the full refresh and linked by its ruling, with a stored quote at
$135.00 and closes of its own, and its copy of AAPL's snapshot (``copies.copy_snapshot``). The
module's moat table names AAPL.B and not AAPL, so the company's class is the file's row of AAPL.B
(method 4.9).

A route that acts on the company resolves its ticker to the company's main ticker, AAPL, and names
it; a route that answers for the ticker named answers AAPL.B's own. ``build_inputs`` builds AAPL's,
AAL's and HGCO's inputs as the conftest valued them, on their class of the moat table, in the
override routes, the revalue and the company reads, and refuses any other ticker: Fairband never
builds inputs for a linked ticker (5.6)."""

import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from support.engine_companies import (
    high_growth_inputs,
    mature_growth_inputs,
    young_growth_inputs,
)
from support.moat import moat_table
from support.reports import body, published, snapshot_id
from support.share_classes import CIK, CLOSES_B, PRICE_B, add_linked_ticker
from support.vendor import Vendor
from support.web import CREATED, HEADER, NOW
from support.web_app import list_only

from fairband.engine.classifier import Deciles
from fairband.engine.review import Review
from fairband.engine.route import CompanyInputs
from fairband.engine.sensitivity import SensitivityGrid
from fairband.engine.types import ValuationResult
from fairband.policy import Policy
from fairband.policy.moat import MoatTable
from fairband.policy.tax import TaxTable
from fairband.refresh import run
from fairband.refresh.inputs import with_table_moat
from fairband.store.db import connect
from fairband.store.guidance import insert_guidance
from fairband.store.ledger import Writer
from fairband.store.reports import insert_report
from fairband.store.reviews import insert_review, log_review
from fairband.store.sensitivities import insert_sensitivity
from fairband.store.snapshots import insert_snapshot, latest_snapshot
from fairband.store.tickers import place
from fairband.web import reports_api, reviews_api
from fairband.web.identity import ACTOR_HEADER, CLIENT_HEADER, PRINCIPAL_HEADER

AGENT = HEADER | {
    PRINCIPAL_HEADER: "agent",
    ACTOR_HEADER: "claude-opus-5-5",
    CLIENT_HEADER: "claude-code/2.1",
}
WRITER = Writer("agent", "claude-opus-5-5", "claude-code/2.1")
TRANSCRIPT = {"kind": "transcript", "ref": "Q3 call", "note": ""}
OVERRIDE = {
    "tag": "growth.belief",
    "new": 0.08,
    "reason": "guidance raised",
    "evidence": [TRANSCRIPT],
    "lifetime": "lasting",
}
# The row's own names of what is the company's on a screen row (``rows.screen_row``).
ONE = (
    "fairValue",
    "buyLevel",
    "fairLow",
    "fairHigh",
    "trimLevel",
    "moat",
    "quality",
    "qualityParts",
    "qualityNote",
)
SECTIONS = [{"heading": "Summary", "parts": ["Plain words."]}]


@pytest.fixture
def moat_file() -> MoatTable:
    """The module's moat table: AAPL.B's class and not AAPL's (module docstring)."""
    return moat_table({"AAPL.B": "Wide", "AAL": "None", "HGCO": "None"})


@pytest.fixture
def db_path(db_path: Path, policy: Policy, results: dict[str, ValuationResult]) -> Path:
    """The conftest's database with AAPL.B (module docstring), and the universe deciles under the
    full refresh, which the routes value on (``support.share_classes``)."""
    with closing(connect(db_path)) as conn:
        add_linked_ticker(conn, policy, results)
    return db_path


@pytest.fixture(autouse=True)
def built(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The symbol of each call to ``build_inputs`` by a route or the revalue: AAPL's, AAL's and
    HGCO's inputs as the conftest valued them, on their class of the moat table; any other
    ticker's is a ``KeyError``."""
    inputs = {
        "AAPL": replace(mature_growth_inputs(), symbol="AAPL"),
        "AAL": replace(young_growth_inputs(), symbol="AAL", peers=()),
        "HGCO": high_growth_inputs(),
    }
    calls: list[str] = []

    def build(
        conn: sqlite3.Connection,
        symbol: str,
        policy: Policy,
        tax: TaxTable,
        today: date,
        deciles: Deciles | None = None,
    ) -> CompanyInputs:
        calls.append(symbol)
        return with_table_moat(conn, inputs[symbol])

    for module in (reviews_api, run, reports_api):
        monkeypatch.setattr(module, "build_inputs", build)
    return calls


def rows(client: TestClient) -> tuple[dict[str, Any], dict[str, Any]]:
    """The screen's rows of AAPL and AAPL.B."""
    by_symbol = {r["ticker"]: r for r in client.get("/api/screen").json()["rows"]}
    return by_symbol["AAPL"], by_symbol["AAPL.B"]


def _latest_id(db_path: Path, symbol: str = "AAPL") -> int:
    with closing(connect(db_path)) as conn:
        found = latest_snapshot(conn, symbol)
    assert found is not None
    return found.id


def _newest_entry(client: TestClient) -> dict[str, Any]:
    """The ledger's newest row."""
    entry: dict[str, Any] = client.get("/api/ledger", params={"limit": 1}).json()["entries"][0]
    return entry


def _report(db_path: Path, symbol: str) -> int:
    """A report written under ``symbol`` on its company's latest snapshot, as the store keeps
    one written when ``symbol`` was its company's main ticker; its id."""
    with closing(connect(db_path)) as conn:
        latest = latest_snapshot(conn, symbol)
        assert latest is not None
        return insert_report(
            conn, symbol, "full report", "hold", SECTIONS, None, latest.id, None, None, None,
            WRITER, NOW,
        )  # fmt: skip


def test_two_tickers_of_a_company_show_one_value_and_two_prices(client: TestClient) -> None:
    main, linked = rows(client)
    assert all(main[key] == linked[key] for key in ONE)
    assert main["moat"] == "Wide"  # the file's class of AAPL.B, the company's
    assert (main["price"], linked["price"]) == (150.0, PRICE_B)
    assert linked["priceToValue"] == pytest.approx(linked["price"] / linked["fairValue"])


def test_an_act_on_the_linked_ticker_acts_on_the_company(
    client: TestClient, built: list[str]
) -> None:
    """An override written under AAPL.B is AAPL's, and both rows show its reviewed value; the
    review made again under AAPL.B shows one reviewed value on both; the class the owner sets
    under AAPL.B is the class of both rows; and the override dropped, both rows show the
    mechanical value as the reviewed value (the founder's ruling of 2026-12-04). No inputs are
    built for AAPL.B."""
    made = client.post("/api/companies/AAPL.B/overrides", json=OVERRIDE, headers=AGENT)
    assert made.status_code == 201 and made.json()["override"]["symbol"] == "AAPL"
    main, linked = rows(client)
    assert main["reviewed"] is not None and main["reviewed"] == linked["reviewed"]
    listed = client.get("/api/companies/AAPL.B/overrides").json()
    assert [o["id"] for o in listed["overrides"]] == [made.json()["override"]["id"]]

    again = client.post("/api/companies/AAPL.B/review", headers=AGENT)
    assert again.status_code == 200 and again.json()["review"]["symbol"] == "AAPL"
    main, linked = rows(client)
    assert main["reviewed"] is not None and main["reviewed"] == linked["reviewed"]

    moat = client.put("/api/companies/AAPL.B/moat", json={"class": "Narrow"}, headers=HEADER)
    assert moat.status_code == 200 and moat.json()["moatClass"]["class"] == "Narrow"
    main, linked = rows(client)
    assert main["moat"] == linked["moat"] == "Narrow"
    assert main["reviewed"] is not None and main["reviewed"] == linked["reviewed"]

    override_id = made.json()["override"]["id"]
    gone = {"reason": "guidance withdrawn"}
    dropped = client.request("DELETE", f"/api/overrides/{override_id}", json=gone, headers=AGENT)
    assert dropped.status_code == 200 and dropped.json()["review"]["overrideIds"] == []
    main, linked = rows(client)
    assert main["reviewed"] == linked["reviewed"] == main["mechanical"]
    assert (main["overrides"], linked["overrides"]) == (0, 0)
    assert "AAPL.B" not in built


def test_the_review_log_asked_under_the_linked_ticker_lists_the_company_s_rows(
    client: TestClient,
) -> None:
    """After an override written under AAPL.B, the review log asked under AAPL.B lists the
    company's rows, written under AAPL, as it does asked under AAPL; AAL's lists none of them."""
    made = client.post("/api/companies/AAPL.B/overrides", json=OVERRIDE, headers=AGENT)
    assert made.status_code == 201, made.text
    under_b = client.get("/api/review-log", params={"symbol": "AAPL.B"}).json()["reviewLog"]
    assert under_b and {row["symbol"] for row in under_b} == {"AAPL"}
    assert under_b == client.get("/api/review-log", params={"symbol": "AAPL"}).json()["reviewLog"]
    assert client.get("/api/review-log", params={"symbol": "AAL"}).json() == {"reviewLog": []}


def test_the_reviews_and_the_log_of_an_earlier_main_ticker_are_the_company_s(
    client: TestClient, db_path: Path, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-12-02 share classes, 5.7 and 5.8: OLDA, an earlier main ticker of AAPL's
    company, holds a made review and its log row on a snapshot of its own. Asked under AAPL and
    under AAPL.B, the company's reviews, the Research tab's records and the review log list them
    after the review an override then makes under AAPL, whose copy on AAPL.B's snapshot is not
    listed again; AAL's list none of them."""
    with closing(connect(db_path)) as conn:
        place(conn, "OLDA", CIK)
        older = replace(results["AAPL"], symbol="OLDA")
        old = insert_snapshot(conn, older, 1, clock=lambda: CREATED)
        review = Review(older, older.value, (), ())
        made = insert_review(conn, review, "OLDA", old, None, clock=lambda: CREATED)
        figures = ("Mature Growth", older.value, "Mature Growth", older.value, None, 150.0)
        log_review(conn, CREATED, "OLDA", None, old, made, *figures, "near", None, kind="made")
    posted = client.post("/api/companies/AAPL/overrides", json=OVERRIDE, headers=AGENT)
    assert posted.status_code == 201, posted.text
    newer = posted.json()["review"]["id"]
    for symbol in ("AAPL", "AAPL.B"):
        reviews = client.get(f"/api/companies/{symbol}/reviews").json()["reviews"]
        assert [r["id"] for r in reviews] == [newer, made], symbol
        page = client.get(f"/api/companies/{symbol}/page/research").json()
        assert [r["id"] for r in page["records"]["reviews"]] == [newer, made], symbol
        log = client.get("/api/review-log", params={"symbol": symbol}).json()["reviewLog"]
        assert [(r["symbol"], r["reviewId"]) for r in log] == [("AAPL", newer), ("OLDA", made)]
    assert client.get("/api/companies/AAL/reviews").json()["reviews"] == []
    assert client.get("/api/review-log", params={"symbol": "AAL"}).json() == {"reviewLog": []}


def test_an_act_under_the_linked_ticker_rests_on_the_main_ticker_s_snapshot(
    client: TestClient, db_path: Path
) -> None:
    """The override's made-on snapshot and the ledger rows of an override and of a review made
    again under AAPL.B are AAPL's newest snapshot, never AAPL.B's copy, and name AAPL."""
    main_id, copy_id = _latest_id(db_path), _latest_id(db_path, "AAPL.B")
    assert main_id != copy_id
    made = client.post("/api/companies/AAPL.B/overrides", json=OVERRIDE, headers=AGENT).json()
    assert made["override"]["snapshotId"] == main_id
    entry = _newest_entry(client)
    assert (entry["kind"], entry["symbol"], entry["snapshotId"]) == ("override", "AAPL", main_id)
    assert client.post("/api/companies/AAPL.B/review", headers=AGENT).status_code == 200
    entry = _newest_entry(client)
    assert (entry["kind"], entry["symbol"], entry["snapshotId"]) == ("review", "AAPL", main_id)
    assert entry["summary"] == f"review made again on snapshot {main_id}"


@pytest.mark.parametrize(
    ("path", "posted"),
    [
        ("notes", {"text": "margins look peaked"}),
        (
            "findings",
            {
                "asOf": "2026-07-31",
                "text": "a new plant",
                "source": {"kind": "url", "ref": "https://example.com/q3"},
            },
        ),
        ("kill-criteria", {"text": "gross margin below 40%"}),
        (
            "news-items",
            {"date": "2026-10-30", "headline": "Q4 results", "source": "response:12", "text": "t"},
        ),
        (
            "guidance",
            {
                "metric": "revenue",
                "period": "2026",
                "low": 24e9,
                "high": 25e9,
                "basis": "gaap",
                "asOf": "2026-10-28",
                "text": "We see revenue of 24 to 25 billion.",
                "source": "response:12/0/content",
            },
        ),
        (
            "sensitivities",
            {
                "rowTag": "growth.belief",
                "rowValues": [0.05, 0.08],
                "colTag": "return.runway",
                "colValues": [0.10, 0.20],
            },
        ),
    ],
)
def test_a_record_written_under_the_linked_ticker_is_the_main_ticker_s(
    client: TestClient, db_path: Path, path: str, posted: dict[str, Any]
) -> None:
    """Each record an agent writes under AAPL.B is written under AAPL, and its ledger row names
    AAPL and rests on AAPL's newest snapshot."""
    r = client.post(f"/api/companies/AAPL.B/{path}", json=posted, headers=AGENT)
    assert r.status_code == 201, r.text
    assert r.json()["symbol"] == "AAPL"
    entry = _newest_entry(client)
    assert (entry["symbol"], entry["snapshotId"]) == ("AAPL", _latest_id(db_path))


def test_a_derivation_and_a_secondary_valuation_under_the_linked_ticker_are_the_main_ticker_s(
    client: TestClient, db_path: Path
) -> None:
    """A derivation under AAPL.B resolves AAPL's snapshot and is AAPL's; a secondary valuation
    under AAPL.B is refused as AAPL's, which the route values."""
    sid = _latest_id(db_path)
    ratio = {"operation": "ratio", "a": f"snapshot:{sid}/price", "b": f"snapshot:{sid}/value"}
    r = client.post(
        "/api/companies/AAPL.B/derivations", json={"derivations": [ratio]}, headers=AGENT
    )
    assert r.status_code == 201, r.text
    entry = _newest_entry(client)
    assert (entry["kind"], entry["symbol"], entry["snapshotId"]) == ("derivation", "AAPL", sid)
    part = {"name": "the business", "fcff": [1e10, 1.05e10, 1.1e10], "terminalGrowth": 0.03}
    evidence = [{"kind": "filing", "ref": "10-K 2025", "note": None}]
    secondary = {"parts": [part], "reason": "one part", "evidence": evidence}
    r = client.post("/api/companies/AAPL.B/secondary", json=secondary, headers=AGENT)
    refused = "the route values AAPL: the secondary valuation is the fallback where it refuses"
    assert (r.status_code, r.json()) == (400, {"detail": refused})


def test_the_company_s_reads_under_the_linked_ticker_are_the_main_ticker_s(
    client: TestClient, built: list[str]
) -> None:
    """The company reads asked under AAPL.B answer AAPL's: its consensus and its peers, built on
    AAPL's inputs, its statements, which the store does not hold, and its review, of which there
    is none yet."""
    for read in ("estimates", "peers"):
        r = client.get(f"/api/companies/AAPL.B/{read}")
        assert r.status_code == 200 and r.json()["symbol"] == "AAPL", read
    for read in ("financials", "quarters", "financial-tables"):
        r = client.get(f"/api/companies/AAPL.B/{read}")
        assert (r.status_code, r.json()) == (404, {"detail": "no financial statements for AAPL"})
    r = client.get("/api/companies/AAPL.B/reviews/latest")
    assert (r.status_code, r.json()) == (404, {"detail": "no review for AAPL"})
    assert "AAPL.B" not in built


def test_the_filing_reads_under_the_linked_ticker_ask_for_the_main_ticker_s(
    with_passthrough: TestClient, vendor: Vendor
) -> None:
    """The filing list asked under AAPL.B is fetched and answered as AAPL's."""
    asked: list[str | None] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.params.get("symbol"))
        return httpx.Response(200, json=[])

    vendor.answer = answer
    r = with_passthrough.get("/api/companies/AAPL.B/filings")
    assert r.status_code == 200 and r.json()["symbol"] == "AAPL"
    assert asked == ["AAPL"]


def test_the_company_read_names_the_other_tickers(client: TestClient) -> None:
    linked = client.get("/api/companies/AAPL.B").json()
    assert (linked["mainTicker"], linked["otherTickers"]) == ("AAPL", ["AAPL"])
    assert (linked["result"]["symbol"], linked["result"]["price"]) == ("AAPL.B", PRICE_B)
    main = client.get("/api/companies/AAPL").json()
    assert (main["mainTicker"], main["otherTickers"]) == ("AAPL", ["AAPL.B"])
    alone = client.get("/api/companies/AAL").json()
    assert (alone["mainTicker"], alone["otherTickers"]) == ("AAL", [])


def test_a_hidden_ticker_points_at_its_company(
    client: TestClient, db_path: Path, results: dict[str, ValuationResult]
) -> None:
    """AAPL.C, a ticker of AAPL's company that no full refresh linked, has no row on the Screen and
    is no other ticker of the company's; its own older snapshot, the one a page of it reads, names
    the company's main ticker and its tickers on the Screen; and an act asked under it is the
    company's."""
    with closing(connect(db_path)) as conn:
        place(conn, "AAPL.C", CIK)
        older = replace(results["AAPL"], symbol="AAPL.C")
        insert_snapshot(conn, older, 1, clock=lambda: CREATED)
    assert "AAPL.C" not in {r["ticker"] for r in client.get("/api/screen").json()["rows"]}
    hidden = client.get("/api/companies/AAPL.C").json()
    assert (hidden["mainTicker"], hidden["otherTickers"]) == ("AAPL", ["AAPL", "AAPL.B"])
    assert client.get("/api/companies/AAPL").json()["otherTickers"] == ["AAPL.B"]
    note = client.post("/api/companies/AAPL.C/notes", json={"text": "one"}, headers=HEADER)
    assert note.status_code == 201 and note.json()["symbol"] == "AAPL"


def test_a_request_from_the_linked_ticker_posts_the_company_s_item(
    client: TestClient, db_path: Path
) -> None:
    """Request research from AAPL.B's row posts the company's work item, under AAPL and resting
    on AAPL's newest snapshot, as its ledger row does."""
    item = client.post(
        "/api/inbox", json={"symbol": "AAPL.B", "mode": "full report"}, headers=HEADER
    ).json()
    main_id = _latest_id(db_path)
    assert (item["symbol"], item["snapshotId"]) == ("AAPL", main_id)
    entry = _newest_entry(client)
    assert (entry["symbol"], entry["snapshotId"]) == ("AAPL", main_id)
    assert client.get("/api/companies/AAPL.B").json()["item"]["id"] == item["id"]


def test_a_write_through_a_linked_ticker_of_a_listed_only_company_is_refused(
    client: TestClient, db_path: Path, built: list[str]
) -> None:
    """Spec 2026-12-30 listed-only companies, 5.2 and 5.7: AAPL's company listed only, the rows of
    both its tickers naming no method, an override and a work item written under AAPL.B are
    refused as the company's, in the sentence that names its main ticker, and nothing is written
    and no inputs are built."""
    list_only(db_path, "AAPL", "AAPL.B")
    refused = (409, {"detail": "AAPL is listed only: Fairband has no method for its industry"})
    made = client.post("/api/companies/AAPL.B/overrides", json=OVERRIDE, headers=AGENT)
    assert (made.status_code, made.json()) == refused
    posted = {"symbol": "AAPL.B", "mode": "full report"}
    item = client.post("/api/inbox", json=posted, headers=HEADER)
    assert (item.status_code, item.json()) == refused
    assert client.get("/api/companies/AAPL.B/overrides").json() == {"overrides": []}
    assert client.get("/api/ledger").json() == {"entries": []}
    assert built == []


def test_a_ticker_s_own_closes_answer_for_the_ticker_named(
    client: TestClient, built: list[str]
) -> None:
    """The closes asked under AAPL.B are AAPL.B's own, read with no inputs built."""
    answer = client.get("/api/companies/AAPL.B/price-history").json()
    assert answer["symbol"] == "AAPL.B"
    closes = [(c["date"], c["close"]["value"]) for c in answer["closes"]]
    assert closes == sorted(CLOSES_B.items())
    assert "AAPL.B" not in built


def test_the_company_s_report_opens_under_the_linked_ticker(
    client: TestClient, db_path: Path
) -> None:
    """The Research tab's read asked under AAPL.B opens AAPL's report, with the page's own ticker
    and its quote; a report written under AAPL.B opens under AAPL; AAL's report under AAPL.B is
    refused, as it is under AAPL."""
    aapl, under_b, aal = (
        _report(db_path, "AAPL"),
        _report(db_path, "AAPL.B"),
        _report(db_path, "AAL"),
    )
    r = client.get("/api/companies/AAPL.B/page/research", params={"report": aapl})
    assert r.status_code == 200, r.text
    answer = r.json()
    assert (answer["symbol"], answer["report"]["id"]) == ("AAPL.B", aapl)
    assert answer["quote"]["price"] == PRICE_B
    assert [x["id"] for x in answer["reports"]] == [under_b, aapl]
    r = client.get("/api/companies/AAPL/page/research", params={"report": under_b})
    assert r.status_code == 200 and r.json()["report"]["id"] == under_b
    r = client.get("/api/companies/AAPL.B/page/research", params={"report": aal})
    assert (r.status_code, r.json()) == (
        404,
        {"detail": f"report {aal} is AAL's, not AAPL.B's"},
    )


def test_a_report_and_a_reading_name_their_company_s_main_ticker(
    client: TestClient, db_path: Path, policy: Policy
) -> None:
    """Spec 2026-12-02 share classes, 5.11 and ruling 15: the report read and the reading read name
    the main ticker of the company of the ticker each was written under, by which the Research tab
    draws a cited reading of the company, here one and the other written under AAPL.B when it was
    the main ticker; AAL's name AAL."""
    with closing(connect(db_path)) as conn:
        latest = latest_snapshot(conn, "AAPL")
        assert latest is not None
        grid = SensitivityGrid((0.05, 0.08), (0.10, 0.20), ((120.5, 130.0), (140.0, 150.0)), None)
        reading = insert_sensitivity(
            conn, "AAPL.B", latest.id, None, "growth.belief", "return.runway", grid,
            policy.version, policy.settings_hash, WRITER, NOW,
        )  # fmt: skip
    report = client.get(f"/api/reports/{_report(db_path, 'AAPL.B')}").json()
    assert (report["symbol"], report["mainTicker"]) == ("AAPL.B", "AAPL")
    read = client.get(f"/api/sensitivities/{reading}").json()
    assert (read["symbol"], read["mainTicker"]) == ("AAPL.B", "AAPL")
    other = client.get(f"/api/reports/{_report(db_path, 'AAL')}").json()
    assert (other["symbol"], other["mainTicker"]) == ("AAL", "AAL")


def test_a_complete_takes_a_report_written_under_another_ticker_of_the_company(
    client: TestClient, db_path: Path
) -> None:
    """The company's work item, posted under AAPL, is completed with a report written under
    AAPL.B; AAL's report is refused, as before."""
    report_id, other = _report(db_path, "AAPL.B"), _report(db_path, "AAL")
    item = client.post("/api/inbox", json={"symbol": "AAPL", "mode": "full report"}, headers=HEADER)
    url = f"/api/inbox/{item.json()['id']}"
    r = client.patch(url, json={"action": "complete", "reportId": other}, headers=AGENT)
    assert (r.status_code, r.json()) == (404, {"detail": f"no report {other} for AAPL"})
    r = client.patch(url, json={"action": "complete", "reportId": report_id}, headers=AGENT)
    assert r.status_code == 200 and r.json()["reportId"] == report_id


@pytest.mark.usefixtures("verdicts", "reviewed")
def test_a_report_under_the_linked_ticker_names_the_company_s_work_item(
    client: TestClient, db_path: Path
) -> None:
    """A report submitted under AAPL.B is AAPL's and completes the company's work item, here one
    posted when AAPL.B was the main ticker, so stored under AAPL.B."""
    item = client.post("/api/inbox", json={"symbol": "AAPL", "mode": "full report"}, headers=HEADER)
    item_id = item.json()["id"]
    with closing(connect(db_path)) as conn, conn:
        conn.execute("UPDATE work_items SET symbol = 'AAPL.B' WHERE id = ?", (item_id,))
    report = published(client, body(snapshot_id(client), workItemId=item_id), "AAPL.B")
    assert (report["symbol"], report["workItemId"]) == ("AAPL", item_id)
    done = client.get("/api/inbox", params={"state": "done"}).json()["items"]
    assert [(i["id"], i["reportId"]) for i in done] == [(item_id, report["id"])]


def test_a_guidance_record_written_under_another_ticker_is_the_company_s(
    client: TestClient, db_path: Path
) -> None:
    """An override under AAPL cites a guidance record written under AAPL.B, the company's."""
    with closing(connect(db_path)) as conn:
        guidance_id = insert_guidance(
            conn, "AAPL.B", "revenue", "2026", 24e9, 25e9, "gaap", date(2026, 10, 28),
            "We see revenue of 24 to 25 billion.", "response:12/0/content", WRITER, NOW, None,
        )  # fmt: skip
    cited = {"kind": "guidance", "ref": f"guidance:{guidance_id}", "note": ""}
    posted = OVERRIDE | {"evidence": [TRANSCRIPT, cited]}
    r = client.post("/api/companies/AAPL/overrides", json=posted, headers=AGENT)
    assert r.status_code == 201, r.text


def test_the_moat_table_s_class_is_the_company_s_under_any_of_its_tickers(
    client: TestClient,
) -> None:
    """The table names AAPL.B and not AAPL: the detail of either ticker names the table's class
    of the company, and the owner's return to the table's class under AAPL takes it."""
    set_class = client.put("/api/companies/AAPL/moat", json={"class": "Narrow"}, headers=HEADER)
    assert set_class.status_code == 200
    for symbol in ("AAPL", "AAPL.B"):
        held = client.get(f"/api/companies/{symbol}").json()["moatClass"]
        assert (held["class"], held["fileClass"]) == ("Narrow", "Wide"), symbol
    r = client.delete("/api/companies/AAPL/moat", headers=HEADER)
    assert r.status_code == 200, r.text
    assert (r.json()["moatClass"]["class"], r.json()["moatClass"]["source"]) == ("Wide", "file")
    main, linked = rows(client)
    assert main["moat"] == linked["moat"] == "Wide"
