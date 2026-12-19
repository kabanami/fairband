"""The slides routes (spec 2026-12-17 slides view, 11 and 12) on the database of ``conftest.py``:
AAPL (the Mature Growth golden: a price of $150, a value of $127.68), with an agent's moat verdict
and its mechanical value entered as the reviewed value, so a report publishes through the report
route, as ``test_reports_api.py`` publishes one. Its section 1 cites the price $150.00, the value
$128 and the rate 9.0%. A clean deck is stored whole and read back; a rejected one stores nothing
but its ledger row.

The quarter by segment (spec 2026-12-19 slides segments, 8 to 10) is written through an app whose
pass-through is a double (``Filings``) that answers AAPL's three newest quarters, those of the
refresh tests' synthetic statements, with synthetic filing reports whose sheets hold the rows of
``support.slides.segments_fields``; one test runs the pass-through itself over the vendor double
of ``support.vendor``. No test calls a vendor."""

import json
import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import closing
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from refresh.synthetic import bodies
from support.engine_companies import fx_inputs, universe_deciles
from support.filing_sheets import filing, sheet
from support.payloads import store_payloads
from support.reports import AGENT, body, published, snapshot_id
from support.slides import deck, segments_fields
from support.vendor import KEY, Vendor
from support.web import CREATED, HEADER, HOST, NOW, TODAY, _settings

from fairband.engine.review import BridgeLine, Review
from fairband.engine.route import value_company
from fairband.policy import Policy
from fairband.policy.moat import MoatTable
from fairband.refresh.fetch import unusable
from fairband.refresh.passthrough import BUSY, Fetched, NotServed, PassthroughBusy
from fairband.reports.check import HEADINGS
from fairband.reports.segments import NO_FIGURE, NO_QUARTER, NO_REPORT
from fairband.reports.slides import NOT_THE_REPORTS, SLIDES, WRONG_FORM
from fairband.store.db import connect, transaction
from fairband.store.ledger import Writer
from fairband.store.reports import insert_report, report_row
from fairband.store.research import add_kill_criterion, kill_criteria_for
from fairband.store.reviews import insert_review
from fairband.store.snapshots import insert_snapshot, latest_snapshot
from fairband.store.vendor import record_response, response_row
from fairband.vendors.http import VendorError
from fairband.web import slides_api
from fairband.web.app import create_app
from fairband.web.identity import IDENTIFY_FIRST, PRINCIPAL_HEADER
from fairband.web.slides_api import (
    BUSY_AGAIN,
    FAILED_AGAIN,
    LATE_AGAIN,
    NO_KEY,
    NOT_READ,
    UNSERVED,
)

pytestmark = pytest.mark.usefixtures("secondaries", "verdicts", "reviewed")


def _ledger(client: TestClient, symbol: str = "AAPL") -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = client.get(f"/api/companies/{symbol}/ledger").json()["entries"]
    return found


def _post(client: TestClient, report_id: int, fields: dict[str, Any], **more: Any) -> Any:
    posted = {"fields": fields, **more}
    return client.post(f"/api/reports/{report_id}/slides", json=posted, headers=AGENT)


def test_a_clean_deck_is_stored_and_read(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    r = _post(client, report_id, deck())
    assert r.status_code == 201 and r.json()["reportId"] == report_id
    read = client.get(f"/api/reports/{report_id}/slides").json()
    assert read["slides"][0]["fields"]["title"] == deck()["call"]["title"]
    assert read["slidesBy"] == {"principal": "agent", "actor": "claude-opus-5-5"}
    assert "slides of full report revision 1" in [e["summary"] for e in _ledger(client)]


def test_the_deck_is_stored_as_the_check_read_it(client: TestClient) -> None:
    """Each slide's fields as sent, a text with spaces around it stripped as the check reads it,
    and no field the document left out added."""
    report_id = published(client, body(snapshot_id(client)))["id"]
    fields = deck()
    fields["call"]["title"] = f"  {fields['call']['title']} "
    fields["business"]["total"] = f" {fields['business']['total']}  "
    assert _post(client, report_id, fields).status_code == 201
    read = client.get(f"/api/reports/{report_id}/slides").json()
    assert {s["key"]: s["fields"] for s in read["slides"]} == {
        key: slide for key, slide in deck().items() if key != "version"
    }
    # a figure field's footnote is keyed by its stored text
    assert list(read["notes"]["business.total"]) == [deck()["business"]["total"]]


def test_the_newest_submit_is_the_deck(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    _post(client, report_id, deck())
    second = deck()
    second["call"]["title"] = "The second title."
    assert _post(client, report_id, second).status_code == 201
    read = client.get(f"/api/reports/{report_id}/slides").json()
    assert read["slides"][0]["fields"]["title"] == "The second title."


def test_a_rejection_stores_nothing_but_the_ledger_row(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    fields = deck()
    fields["call"]["thesis"] = "The value is $131 a share against a price of $150."
    r = _post(client, report_id, fields)
    assert r.status_code == 422
    assert r.json()["findings"][0]["where"] == "call.thesis: $131"
    assert client.get(f"/api/reports/{report_id}/slides").status_code == 404
    assert "rejected: 1 finding" in [e["summary"] for e in _ledger(client)]


def test_the_refusals(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    assert _post(client, 999, deck()).status_code == 404
    r = _post(client, report_id, deck() | {"version": "fairband-slides/2"})
    assert (r.status_code, r.json()["detail"]) == (
        400,
        "the fields are not of the version fairband-slides/1",
    )
    wrong = deck()
    wrong["call"]["title"] = "w" * 126
    assert _post(client, report_id, wrong).json()["findings"][0]["where"] == "call.title"


def test_a_deck_may_write_a_figure_the_server_draws(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    _post(client, report_id, deck())
    read = client.get(f"/api/reports/{report_id}/slides").json()
    # the report cites no such figure
    at_value = read["slides"][0]["server"]["peForward"]["atValue"]
    fields = deck()
    fields["valuation"]["title"] = f"The value is {at_value:.1f} times the next year's earnings."
    assert _post(client, report_id, fields).status_code == 201
    fields["valuation"]["title"] = (
        f"The value is {at_value + 3:.1f} times the next year's earnings."
    )
    assert _post(client, report_id, fields).status_code == 422


def test_a_write_needs_a_writer(client: TestClient) -> None:
    """An agent's write that names no actor is refused before the check, as every agent's write
    is (``identity.writer_of``): nothing is stored and no ledger row is written."""
    report_id = published(client, body(snapshot_id(client)))["id"]
    before = len(_ledger(client))
    unnamed = HEADER | {PRINCIPAL_HEADER: "agent"}
    r = client.post(f"/api/reports/{report_id}/slides", json={"fields": deck()}, headers=unnamed)
    assert (r.status_code, r.json()["detail"]) == (400, IDENTIFY_FIRST)
    assert client.get(f"/api/reports/{report_id}/slides").status_code == 404
    assert len(_ledger(client)) == before


def test_a_report_with_no_deck_and_an_unknown_report(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    r = client.get(f"/api/reports/{report_id}/slides")
    assert (r.status_code, r.json()["detail"]) == (
        404,
        {"reason": "no slides", "reportId": report_id},
    )
    assert client.get("/api/reports/999/slides").json()["detail"] == "no report 999"


def test_the_research_read_says_which_revisions_have_a_deck(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    read = client.get("/api/companies/AAPL/page/research").json()
    assert [r["hasSlides"] for r in read["reports"]] == [False]
    _post(client, report_id, deck())
    read = client.get("/api/companies/AAPL/page/research").json()
    assert [r["hasSlides"] for r in read["reports"]] == [True]


def test_a_share_of_revenue_the_server_computes_may_stand_in_the_text(client: TestClient) -> None:
    """The shares of The business slide are figures the server writes (``slides_page.shares``):
    a group of $128 of a total of $150.00 is 85.3% of it, so a title may say so; another share is
    a number the report does not hold."""
    report_id = published(client, body(snapshot_id(client)))["id"]
    fields = deck()
    business = fields["business"]
    business["groups"][0]["revenue"] = business["groups"][0]["items"][0]["revenue"] = "$128"
    business["title"] = "Products make 85.3% of the revenue."
    assert _post(client, report_id, fields).status_code == 201
    business["title"] = "Products make 86.3% of the revenue."
    r = _post(client, report_id, fields)
    assert r.status_code == 422
    assert [f["where"] for f in r.json()["findings"]] == ["business.title: 86.3%"]


def test_a_deck_s_own_cite_is_checked_and_stored_with_its_source(client: TestClient) -> None:
    """A figure the report does not hold at its precision stands on the document's own cite,
    checked by the report's cite check and stored with the source it resolved, which the read
    gives as its footnote; a cite that fails the check is a finding at its place."""
    sid = snapshot_id(client)
    report_id = published(client, body(sid))["id"]
    fields = deck()
    fields["valuation"]["title"] = "The value is $127.68 a share."
    wrong = [{"cite": "$131.00", "ref": f"snapshot:{sid}/value"}]
    r = _post(client, report_id, fields, cites=wrong)
    assert r.status_code == 422
    assert [f["where"] for f in r.json()["findings"]] == ["cites[0]: $131.00"]
    cited = [{"cite": "$127.68", "ref": f"snapshot:{sid}/value"}]
    assert _post(client, report_id, fields, cites=cited).status_code == 201
    notes = client.get(f"/api/reports/{report_id}/slides").json()["notes"]
    assert notes["valuation.title"] == {
        "$127.68": f"snapshot {sid}, the value a share, priced 30 Oct 2026"
    }


@pytest.mark.parametrize("cites", ["$127.68", [1], [{"cite": "$127.68"}], {"cite": "$127.68"}])
def test_cites_that_are_not_a_list_of_cites_are_refused_by_the_body(
    client: TestClient, cites: Any
) -> None:
    """``cites`` is a list of ``{cite, ref, period?}``: anything else is a 400 of the body's
    validation, naming the field, and nothing is checked or written."""
    report_id = published(client, body(snapshot_id(client)))["id"]
    before = len(_ledger(client))
    r = _post(client, report_id, deck(), cites=cites)
    assert r.status_code == 400 and r.json()["detail"].startswith("cites")
    assert len(_ledger(client)) == before


def test_the_ledger_rows_rest_on_the_report_s_snapshot(client: TestClient) -> None:
    """A stored deck's row names its record in ``report_slides``; a rejection's names none. Each is
    of kind ``slides``, on the report's company and snapshot."""
    sid = snapshot_id(client)
    report_id = published(client, body(sid))["id"]
    stored = _post(client, report_id, deck()).json()
    fields = deck()
    fields["call"]["title"] = "w" * 126
    _post(client, report_id, fields)
    rejected, made = _ledger(client)[:2]
    assert (made["kind"], made["symbol"], made["refTable"], made["refId"], made["snapshotId"]) == (
        "slides",
        "AAPL",
        "report_slides",
        stored["id"],
        sid,
    )
    assert (rejected["kind"], rejected["refTable"], rejected["refId"], rejected["snapshotId"]) == (
        "slides",
        None,
        None,
        sid,
    )
    assert rejected["summary"] == "rejected: 1 finding"
    assert stored["createdAt"] == made["at"]


def test_the_check_reads_the_texts_of_the_report_s_kill_criteria(
    client: TestClient, db_path: Path
) -> None:
    """A kill criterion of the report whose own text runs past a row of the risks slide is given
    an event there (``reports.slides.check_deck``)."""
    report_id = published(client, body(snapshot_id(client)))["id"]
    text = ("Sales fall two quarters in a row. " * 4).strip()
    writer = Writer("agent", "claude-opus-5-5", "claude-code/2.1")
    with closing(connect(db_path)) as conn:
        kill = add_kill_criterion(conn, "AAPL", text, writer, NOW, report_id)
        short = add_kill_criterion(conn, "AAPL", "Sales fall.", writer, NOW, report_id)
    detail = f"kill criterion {kill}'s text has 135 characters and a row has room for 85"
    found = [
        {"where": "risks.criteria", "what": WRONG_FORM, "detail": detail + ": give it an event"}
    ]
    r = _post(client, report_id, deck())
    assert (r.status_code, r.json()["findings"]) == (422, found)
    fields = deck()
    fields["risks"]["criteria"] = [{"id": short}]  # the slide shows both all the same
    r = _post(client, report_id, fields)
    assert (r.status_code, r.json()["findings"]) == (422, found)
    fields["risks"]["criteria"] = [{"id": kill, "event": "Sales fall two quarters in a row."}]
    assert _post(client, report_id, fields).status_code == 201


def test_the_check_takes_the_kill_criteria_the_slide_shows(
    client: TestClient, db_path: Path
) -> None:
    """A kill criterion an earlier report recorded and nobody retired is one the risks slide of a
    later report shows, so its deck may name it; one recorded after the report is not
    (``slides_page.slide_criteria``)."""
    sid = snapshot_id(client)
    posted = body(sid, killCriteria=[{"text": "Sales fall two years running."}])
    first = published(client, posted)["id"]
    second = published(client, body(sid))["id"]
    writer = Writer("agent", "claude-opus-5-5", "claude-code/2.1")
    with closing(connect(db_path)) as conn:
        [kill] = [c.id for c in kill_criteria_for(conn, "AAPL") if c.report_id == first]
        later = add_kill_criterion(conn, "AAPL", "Prices fall.", writer, NOW + timedelta(days=1))
    fields = deck()
    fields["risks"]["criteria"] = [{"id": kill}]
    assert _post(client, second, fields).status_code == 201
    fields["risks"]["criteria"] = [{"id": later}]
    r = _post(client, second, fields)
    detail = f"{later} is no kill criterion of this report"
    assert (r.status_code, r.json()["findings"]) == (
        422,
        [{"where": "risks.criteria[0].id", "what": WRONG_FORM, "detail": detail}],
    )


def test_the_check_holds_the_inputs_to_the_room_the_bridge_leaves(
    client: TestClient, db_path: Path
) -> None:
    """A review whose bridge has five changes leaves the valuation slide room for four inputs
    (``reports.slides.inputs_room``)."""
    with closing(connect(db_path)) as conn:
        snapshot = latest_snapshot(conn, "AAPL")
        assert snapshot is not None and snapshot.value is not None
        line = BridgeLine("moat.class", None, "Wide", "Narrow", 0.0, None)
        review = Review(snapshot.result, snapshot.value, (line,) * 5, ())
        insert_review(conn, review, "AAPL", snapshot.id, None, clock=lambda: CREATED)
    report_id = published(client, body(snapshot_id(client)))["id"]
    fields = deck()
    [one, _] = fields["valuation"]["inputs"]
    fields["valuation"]["inputs"] = [dict(one) for _ in range(5)]
    r = _post(client, report_id, fields)
    detail = "the report's bridge has 5 changes and the slide has room for 4 inputs"
    assert (r.status_code, r.json()["findings"]) == (
        422,
        [{"where": "valuation.inputs", "what": WRONG_FORM, "detail": detail}],
    )
    fields["valuation"]["inputs"] = fields["valuation"]["inputs"][:4]
    assert _post(client, report_id, fields).status_code == 201


# --- the quarter by segment ------------------------------------------------------------------

# AAPL's stored quarters the slide reads, the newest first, by the filing report each is read
# from (``refresh.synthetic.QUARTERS``: calendar quarters to 30 Sep 2026, before the data date).
NEWEST, SECOND, OLDEST = (2026, "Q3"), (2026, "Q2"), (2026, "Q1")
ENDS = {NEWEST: "Sep. 30", SECOND: "Jun. 30", OLDEST: "Mar. 31"}
SHEET = "Segment information (Details) - USD ($) $ in Millions"
# The rows of the map of ``segments_fields`` in each filing, in millions, each the quarter's
# figure and the year before's: the group Tools' revenue and operating income, a margin of 30.0%
# against 25.0% in the newest; Design tools up 25.0% after 20.0%, Accelerating by 5 points; Build
# tools down 10.0%, Declining; Support services, the line marked changed. The lines add to
# $300 million in the newest quarter, of AAPL's $340 million.
ROWS: dict[tuple[int, str], dict[str, tuple[float, float]]] = {
    NEWEST: {
        "Revenues": (240, 220),
        "Operating income": (72, 55),
        "Design": (150, 120),
        "Build": (90, 100),
        "Support services": (60, 50),
    },
    SECOND: {
        "Revenues": (227, 205),
        "Operating income": (66, 50),
        "Design": (132, 110),
        "Build": (95, 95),
        "Support services": (55, 50),
    },
    OLDEST: {
        "Revenues": (222, 198),
        "Operating income": (64, 48),
        "Design": (126, 108),
        "Build": (96, 90),
        "Support services": (52, 50),
    },
}
WORDS = ("Declining", "Decelerating", "Accelerating", "Steady")
REPORT_JSON = "/stable/financial-reports-json"
WRITER = Writer("agent", "claude-opus-5-5", "claude-code/2.1")


def filing_report(
    key: tuple[int, str], rows: Mapping[str, tuple[float, float]] | None = None
) -> dict[str, Any]:
    """The filing report of the fiscal year and period ``key`` in FMP's shape: one sheet of three
    months at the quarter's end and a year before, its rows ``ROWS``' or ``rows``, the group's
    under the head "Tools segment" and the lines under "Revenue by product"."""
    year, period = key
    figures = ROWS[key] if rows is None else rows
    dates = [f"{ENDS[key]}, {year}", f"{ENDS[key]}, {year - 1}"]

    def under(head: str, *labels: str) -> list[tuple[str, list[Any]]]:
        return [(head, ["", ""]), *((label, list(figures[label])) for label in labels)]

    held = [
        *under("Tools segment", "Revenues", "Operating income"),
        *under("Revenue by product", "Design", "Build", "Support services"),
    ]
    sheets = {"segment_information": sheet(SHEET, ["3 Months Ended"], dates, held)}
    return dict(filing(year, period, **sheets).report)


def _in_transaction(conn: sqlite3.Connection) -> bool:
    """Whether ``conn`` holds a transaction; a closed one holds none."""
    try:
        return conn.in_transaction
    except sqlite3.ProgrammingError:
        return False


class Filings:
    """A pass-through double of the kind ``filing-report``: it answers the filing of a year and a
    period from ``reports`` as the pass-through answers one, stored, or, for one in ``absent``,
    as FMP answers a report it does not hold, stored with the error of an unusable payload; with
    ``raises`` set it raises that from every call. ``calls`` keeps each call's year and period.
    It asserts that no connection of the app's holds a transaction as it is called, before it
    stores anything: ``connect`` is the app's connection factory, so the double sees each
    connection the route opens."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.reports = {key: filing_report(key) for key in ROWS}
        self.absent: set[tuple[int, str]] = set()
        self.raises: Exception | None = None
        self.calls: list[tuple[int, str]] = []
        self._opened: list[sqlite3.Connection] = []

    def connect(self) -> sqlite3.Connection:
        conn = connect(self.db_path)
        self._opened.append(conn)
        return conn

    def fetch(self, kind: str, symbol: str, params: Mapping[str, str]) -> dict[str, Fetched]:
        assert kind == "filing-report"
        key = (int(params["year"]), params["period"])
        self.calls.append(key)
        assert not any(_in_transaction(c) for c in self._opened), "fetched in a transaction"
        if self.raises is not None:
            raise self.raises
        payload = {"Error Message": "no report"} if key in self.absent else self.reports[key]
        text = json.dumps(payload)
        error = unusable(text) if key in self.absent else None
        logical = {"symbol": symbol, **params}
        with closing(connect(self.db_path)) as conn:
            stored = record_response(
                conn, "fmp", "filing-report", logical, symbol, 200, text, error, NOW
            )
            row = response_row(conn, stored)
        assert row is not None
        return {kind: Fetched(row, payload, reused=False)}


@pytest.fixture
def statements(db_path: Path) -> None:
    """The refresh tests' synthetic statements, stored for AAPL: its quarters to 30 Sep 2026."""
    payloads = {e: p for e, p in bodies().items() if e != "earnings"}
    with closing(connect(db_path)) as conn:
        store_payloads(conn, "AAPL", payloads, NOW)


@pytest.fixture
def filings(db_path: Path, statements: None) -> Filings:
    return Filings(db_path)


@pytest.fixture
def with_filings(
    tmp_path: Path, db_path: Path, policy: Policy, moat_file: MoatTable, filings: Filings
) -> Iterator[TestClient]:
    """A client of an app whose pass-through is ``filings``, on its connections."""
    settings = _settings(tmp_path, db_path)
    app = create_app(
        settings, policy, filings.connect, clock=lambda: NOW, moat=moat_file, passthrough=filings
    )
    with closing(TestClient(app, base_url=HOST)) as client:
        yield client


def _mapped(segments: dict[str, Any] | None = None) -> dict[str, Any]:
    """The smallest deck with the map of ``segments_fields``, or ``segments``."""
    return deck(segments=segments_fields() if segments is None else segments)


def _aapl(client: TestClient) -> int:
    """The id of a report on AAPL, published through the report route."""
    found: int = published(client, body(snapshot_id(client)))["id"]
    return found


def _found(response: Any) -> list[tuple[str, str, str]]:
    return [(f["where"], f["what"], f["detail"]) for f in response.json()["findings"]]


def _segments_slide(client: TestClient, report_id: int) -> dict[str, Any]:
    slides = client.get(f"/api/reports/{report_id}/slides").json()["slides"]
    found: dict[str, Any] = next(s for s in slides if s["key"] == "segments")
    return found


def _stored_report(conn: sqlite3.Connection, symbol: str) -> int:
    """A full report on ``symbol``'s latest snapshot stored whole, resting on no review and no
    secondary valuation: its first section cites the price as $150.00, the figure of every number
    of the smallest deck."""
    snapshot = latest_snapshot(conn, symbol)
    assert snapshot is not None
    price = {"cite": "$150.00", "ref": f"snapshot:{snapshot.id}/price"}
    sections = [
        {"heading": h, "parts": ["The price of ", price, "."] if i == 0 else ["Plain words."]}
        for i, h in enumerate(HEADINGS)
    ]
    return insert_report(
        conn,
        symbol,
        "full report",
        "hold",
        sections,
        None,
        snapshot.id,
        None,
        None,
        None,
        WRITER,
        NOW,
    )


def test_a_deck_with_segments_is_stored_with_its_table(
    with_filings: TestClient, filings: Filings
) -> None:
    report_id = _aapl(with_filings)
    r = _post(with_filings, report_id, _mapped())
    assert r.status_code == 201, r.text
    slide = _segments_slide(with_filings, report_id)
    assert (slide["n"], slide["name"]) == (6, "The quarter by segment")
    assert slide["fields"] == segments_fields()
    server = slide["server"]
    assert server["currency"] == "USD"
    assert [q["tick"] for q in server["quarters"]] == ["Q1 26", "Q2 26", "Q3 26"]
    tools = server["groups"][0]
    assert tools["revenue"]["now"] == 240e6
    assert tools["margin"] == {"name": "Operating margin", "now": 0.3, "ago": 0.25}
    design = tools["lines"][0]
    assert design["word"] in WORDS and design["word"] == "Accelerating"
    assert design["growth"] == pytest.approx([126 / 108 - 1, 0.2, 0.25])
    assert design["change"] == pytest.approx(5.0)
    assert filings.calls == [NEWEST, SECOND, OLDEST]


def test_a_deck_without_the_key_reads_as_before(with_filings: TestClient, filings: Filings) -> None:
    report_id = _aapl(with_filings)
    assert _post(with_filings, report_id, deck()).status_code == 201
    slides = with_filings.get(f"/api/reports/{report_id}/slides").json()["slides"]
    assert [s["key"] for s in slides] == [
        k for k in SLIDES if k not in ("segments", "outlook", "claims")
    ]
    assert [s["n"] for s in slides] == list(range(1, 12))
    assert filings.calls == []


def test_a_refused_or_misformed_deck_fetches_nothing(
    with_filings: TestClient, filings: Filings
) -> None:
    """An unknown report, a document the check refuses and one whose form fails are answered as
    for any document, before any filing is fetched."""
    report_id = _aapl(with_filings)
    assert _post(with_filings, 999, _mapped()).status_code == 404
    r = _post(with_filings, report_id, _mapped() | {"version": "fairband-slides/2"})
    assert r.status_code == 400
    wrong = _mapped()
    wrong["call"]["title"] = "w" * 126
    r = _post(with_filings, report_id, wrong)
    assert (r.status_code, r.json()["findings"][0]["where"]) == (422, "call.title")
    assert filings.calls == []


def test_a_newest_quarter_with_no_filing_report_is_a_finding(
    with_filings: TestClient, filings: Filings
) -> None:
    """The finding names the report FMP lacks and the quarter the server took."""
    filings.absent.add(NEWEST)
    report_id = _aapl(with_filings)
    r = _post(with_filings, report_id, _mapped())
    detail = (
        "FMP holds no filing report of 2026 Q3 that 2026-Q3 can be read from: leave segments out"
    )
    assert (r.status_code, _found(r)) == (422, [("segments", NO_REPORT, detail)])
    assert with_filings.get(f"/api/reports/{report_id}/slides").status_code == 404


def _ended_on(db_path: Path, trailing_end: date) -> int:
    """A report on AAPL stored on a new snapshot of its latest result whose trailing period end,
    and the date of its share count, the newest quarterly row's end, are ``trailing_end``, as a
    snapshot made before the store held the quarters after it."""
    with closing(connect(db_path)) as conn:
        aapl = latest_snapshot(conn, "AAPL")
        assert aapl is not None
        ended = {**aapl.result.intermediates, "trailing_end": trailing_end.isoformat()}
        inputs = tuple(
            replace(i, provenance=replace(i.provenance, as_of=trailing_end))
            if i.name == "shares_diluted"
            else i
            for i in aapl.result.inputs
        )
        result = replace(aapl.result, intermediates=ended, inputs=inputs)
        insert_snapshot(conn, result, aapl.refresh_id, clock=lambda: CREATED)
        return _stored_report(conn, "AAPL")


# The fourth quarter of 2025, the newest of a report whose trailing period end is 31 Dec 2025, and
# the quarters before it, by the filing reports they are read from.
YEAR_2025, THIRD_2025, SECOND_2025 = (2025, "FY"), (2025, "Q3"), (2025, "Q2")


def test_a_fourth_quarter_s_finding_names_each_report_fmp_lacks(
    with_filings: TestClient, filings: Filings, db_path: Path
) -> None:
    """A fourth quarter is read from the annual report and the third quarter's: the finding names
    the one FMP lacks, or both."""
    report_id = _ended_on(db_path, date(2025, 12, 31))
    nine = sheet(SHEET, ["9 Months Ended"], ["Sep. 30, 2025", "Sep. 30, 2024"], [])
    filings.reports[THIRD_2025] = dict(filing(2025, "Q3", segment_information=nine).report)
    filings.absent |= {YEAR_2025, SECOND_2025}
    r = _post(with_filings, report_id, _mapped())
    detail = (
        "FMP holds no filing report of 2025 FY that 2025-Q4 can be read from: leave segments out"
    )
    assert (r.status_code, _found(r)) == (422, [("segments", NO_REPORT, detail)])
    filings.absent.add(THIRD_2025)
    r = _post(with_filings, report_id, _mapped())
    detail = (
        "FMP holds no filing report of 2025 FY or 2025 Q3 that 2025-Q4 can be read from: leave"
        " segments out"
    )
    assert (r.status_code, _found(r)) == (422, [("segments", NO_REPORT, detail)])


def test_a_deck_reads_the_quarter_of_its_snapshot_s_trailing_period_end(
    with_filings: TestClient, filings: Filings, db_path: Path
) -> None:
    """A report on the second quarter's figures whose deck is written once the third quarter is
    stored, ended before the data date: the write asks FMP for the second quarter's reports and
    those before it, never the third's."""
    report_id = _ended_on(db_path, date(2026, 6, 30))
    filings.absent |= {YEAR_2025, THIRD_2025}  # the fourth quarter of 2025 a dash
    r = _post(with_filings, report_id, _mapped())
    assert r.status_code == 201, r.text
    assert filings.calls == [SECOND, OLDEST, YEAR_2025, THIRD_2025]
    server = _segments_slide(with_filings, report_id)["server"]
    assert [q["tick"] for q in server["quarters"]] == ["Q4 25", "Q1 26", "Q2 26"]


def test_half_years_give_no_quarter(
    with_filings: TestClient, filings: Filings, db_path: Path
) -> None:
    """HGCO's stored periods are half-years, each named as FMP names one: the report's last period
    is no quarter, which the finding says, and no filing is fetched."""
    payloads = {e: p for e, p in bodies(cadence="half-yearly").items() if e != "earnings"}
    for endpoint in ("income-quarter", "cashflow-quarter", "balance-quarter"):
        for row in payloads[endpoint]:
            row["period"] = "H1" if row["date"][5:7] == "06" else "H2"
    with closing(connect(db_path)) as conn:
        store_payloads(conn, "HGCO", payloads, NOW)
        report_id = _stored_report(conn, "HGCO")
    r = _post(with_filings, report_id, _mapped())
    assert (r.status_code, _found(r)) == (422, [("segments", NO_REPORT, NO_QUARTER)])
    assert filings.calls == []


def test_no_fmp_key_is_a_finding(client: TestClient, statements: None) -> None:
    """The app of ``client`` holds no pass-through, as a server with no FMP key."""
    r = _post(client, _aapl(client), _mapped())
    assert (r.status_code, _found(r)) == (422, [("segments", NO_REPORT, NO_KEY)])


def test_a_plan_that_does_not_serve_the_route_is_a_finding(
    with_filings: TestClient, filings: Filings
) -> None:
    filings.raises = NotServed("FMP's basic plan does not serve its filing-report data")
    r = _post(with_filings, _aapl(with_filings), _mapped())
    assert (r.status_code, _found(r)) == (422, [("segments", NO_REPORT, UNSERVED)])
    assert filings.calls == [NEWEST]


def test_a_busy_pass_through_says_to_send_again(with_filings: TestClient, filings: Filings) -> None:
    """One failure ends the fetch: no further filing is asked for, and nothing is stored."""
    filings.raises = PassthroughBusy(BUSY)
    report_id = _aapl(with_filings)
    r = _post(with_filings, report_id, _mapped())
    assert (r.status_code, _found(r)) == (422, [("segments", NOT_READ, BUSY_AGAIN)])
    assert filings.calls == [NEWEST]
    assert with_filings.get(f"/api/reports/{report_id}/slides").status_code == 404


def test_a_failed_call_says_to_send_again_and_answers_none_of_its_words(
    with_filings: TestClient, filings: Filings
) -> None:
    """A vendor's message may carry the call's URL and its key: the finding is a fixed sentence,
    and neither the answer nor the ledger holds any of it."""
    asked = f"GET https://financialmodelingprep.com{REPORT_JSON}?symbol=AAPL&apikey={KEY} -> 500"
    filings.raises = VendorError(asked, 500, True)
    r = _post(with_filings, _aapl(with_filings), _mapped())
    assert (r.status_code, _found(r)) == (422, [("segments", NOT_READ, FAILED_AGAIN)])
    ledger = json.dumps(_ledger(with_filings))
    for words in (KEY, "financialmodelingprep", REPORT_JSON):
        assert words not in r.text and words not in ledger


def test_an_earlier_filing_fmp_does_not_hold_leaves_a_dash(
    with_filings: TestClient, filings: Filings
) -> None:
    filings.absent.add(OLDEST)
    report_id = _aapl(with_filings)
    assert _post(with_filings, report_id, _mapped()).status_code == 201
    design = _segments_slide(with_filings, report_id)["server"]["groups"][0]["lines"][0]
    assert design["growth"][0] is None
    assert design["growth"][1:] == pytest.approx([0.2, 0.25])
    assert design["change"] == pytest.approx(5.0)


def test_the_filings_are_fetched_outside_the_write_s_transaction(
    with_filings: TestClient, filings: Filings
) -> None:
    """Each call of the double asserts that no connection of the app's holds a transaction."""
    assert _post(with_filings, _aapl(with_filings), _mapped()).status_code == 201
    assert filings.calls == [NEWEST, SECOND, OLDEST]


def test_a_report_stored_after_the_read_before_the_transaction_says_to_send_again(
    with_filings: TestClient, filings: Filings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The read before the transaction finds no report, so nothing is fetched; the report found
    in the transaction, its deck's map has no filing read: a finding, never a deck stored with no
    table, and never a 500."""
    report_id = _aapl(with_filings)
    first = iter([None])  # the answer of the first read of a report, before the transaction

    def read(conn: sqlite3.Connection, wanted: int) -> Any:
        for answer in first:
            return answer
        return report_row(conn, wanted)

    monkeypatch.setattr(slides_api, "report_row", read)
    r = _post(with_filings, report_id, _mapped())
    assert (r.status_code, _found(r)) == (422, [("segments", NOT_READ, LATE_AGAIN)])
    assert filings.calls == []


def test_a_second_write_reads_the_stored_filings(
    with_passthrough: TestClient, vendor: Vendor, statements: None
) -> None:
    """Through the pass-through itself: the first write fetches the three filings and stores
    them, a second write reuses them and calls no vendor, and so does the filing tools' read of
    one, since both ask with the same parameters."""

    def answer(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        return httpx.Response(200, json=filing_report((int(params["year"]), params["period"])))

    vendor.answer = answer
    report_id = _aapl(with_passthrough)
    assert _post(with_passthrough, report_id, _mapped()).status_code == 201
    assert vendor.paths == [REPORT_JSON] * 3
    assert _post(with_passthrough, report_id, _mapped()).status_code == 201
    asked = {"year": "2026", "period": "Q3"}
    read = with_passthrough.get("/api/companies/AAPL/filing-report", params=asked).json()
    assert read["reused"] is True
    assert vendor.paths == [REPORT_JSON] * 3


def test_a_title_may_state_a_line_s_growth(with_filings: TestClient, filings: Filings) -> None:
    """The table's figures join the server's figures of the whole deck: the call's title may say
    Design tools grew 25%, which the report does not cite; a deck with no map may not."""
    report_id = _aapl(with_filings)
    fields = _mapped()
    fields["call"]["title"] = "Design tools grew 25% in the quarter."
    assert _post(with_filings, report_id, fields).status_code == 201
    del fields["segments"]
    r = _post(with_filings, report_id, fields)
    assert (r.status_code, [f["where"] for f in r.json()["findings"]]) == (
        422,
        ["call.title: 25%"],
    )


def test_a_title_s_number_the_table_does_not_hold_is_a_finding(
    with_filings: TestClient, filings: Filings
) -> None:
    segments = segments_fields() | {"title": "Design tools grew 37% while support slowed."}
    r = _post(with_filings, _aapl(with_filings), _mapped(segments))
    assert r.status_code == 422
    assert [(f["where"], f["what"]) for f in r.json()["findings"]] == [
        ("segments.title: 37%", NOT_THE_REPORTS)
    ]


@pytest.fixture
def sek_report(db_path: Path, policy: Policy) -> int:
    """A report on FXCO, which reports in SEK (``support.engine_companies.fx_inputs``), stored
    whole on its snapshot, with the refresh tests' synthetic statements in SEK: its quarters are
    AAPL's, its revenue SEK 340 million in the newest."""
    with closing(connect(db_path)) as conn:
        aapl = latest_snapshot(conn, "AAPL")
        assert aapl is not None
        valued = value_company(fx_inputs(), universe_deciles(), policy, TODAY)
        insert_snapshot(conn, valued, aapl.refresh_id, clock=lambda: CREATED)
        payloads = {e: p for e, p in bodies(currency="SEK").items() if e != "earnings"}
        store_payloads(conn, "FXCO", payloads, NOW)
        return _stored_report(conn, "FXCO")


def test_the_table_s_figures_carry_the_currency(
    with_filings: TestClient, filings: Filings, sek_report: int
) -> None:
    """The table carries the statements' currency, and its revenues stand in a text with it:
    "SEK 150 million" is held, "$150 million" is not."""
    segments = segments_fields() | {"title": "Design tools made SEK 150 million in the quarter."}
    r = _post(with_filings, sek_report, _mapped(segments))
    assert r.status_code == 201, r.text
    assert _segments_slide(with_filings, sek_report)["server"]["currency"] == "SEK"
    segments["title"] = "Design tools made $150 million in the quarter."
    r = _post(with_filings, sek_report, _mapped(segments))
    assert [f["where"] for f in r.json()["findings"]] == ["segments.title: $150 million"]


def test_the_table_and_the_number_check_answer_together(
    with_filings: TestClient, filings: Filings
) -> None:
    """A row the newest filing does not hold and a number no figure holds: one answer, the map's
    finding first, and one ledger row for both."""
    segments = segments_fields() | {"title": "Design tools grew 37% while support slowed."}
    segments["groups"][1]["lines"][0]["row"] = "Training"
    r = _post(with_filings, _aapl(with_filings), _mapped(segments))
    assert r.status_code == 422
    assert [(f["where"], f["what"]) for f in r.json()["findings"]] == [
        ("segments.groups[1].lines[0]", NO_FIGURE),
        ("segments.title: 37%", NOT_THE_REPORTS),
    ]
    assert _ledger(with_filings)[0]["summary"] == "rejected: 2 findings"


def test_left_out_slides_close_up_around_the_segments(
    with_filings: TestClient, filings: Filings
) -> None:
    """The smallest deck has no outlook and no claims: with the map, twelve slides, the quarter by
    segment sixth."""
    report_id = _aapl(with_filings)
    assert _post(with_filings, report_id, _mapped()).status_code == 201
    slides = with_filings.get(f"/api/reports/{report_id}/slides").json()["slides"]
    keys = [k for k in SLIDES if k not in ("outlook", "claims")]
    assert [(s["n"], s["key"]) for s in slides] == list(enumerate(keys, start=1))
    assert slides[5]["server"]["currency"] == "USD"  # the table stored with the deck


def test_a_stored_deck_reads_the_same_after_its_filing_changes(
    with_filings: TestClient, filings: Filings, db_path: Path
) -> None:
    """The read serves the table stored at the write: a filing's stored copy and the pass-through's
    answer replaced, the deck reads as before, and nothing is fetched."""
    report_id = _aapl(with_filings)
    assert _post(with_filings, report_id, _mapped()).status_code == 201
    before = with_filings.get(f"/api/reports/{report_id}/slides").json()
    assert _segments_slide(with_filings, report_id)["server"]["groups"]
    fetched = list(filings.calls)
    changed = filing_report(NEWEST, {label: (1.0, 1.0) for label in ROWS[NEWEST]})
    filings.reports[NEWEST] = changed
    with closing(connect(db_path)) as conn, transaction(conn):
        conn.execute(
            "UPDATE vendor_responses SET payload = ? WHERE endpoint = 'filing-report'",
            (json.dumps(changed),),
        )
    assert with_filings.get(f"/api/reports/{report_id}/slides").json() == before
    assert filings.calls == fetched


def test_the_ledger_has_a_row_for_a_refused_map(with_filings: TestClient, filings: Filings) -> None:
    """A changed line whose row the newest filing does not hold: one finding at the line, one
    ``slides`` row that points at no record, and no deck."""
    segments = segments_fields()
    segments["groups"][1]["lines"][0]["row"] = "Training"
    report_id = _aapl(with_filings)
    r = _post(with_filings, report_id, _mapped(segments))
    assert r.status_code == 422
    assert [(f["where"], f["what"]) for f in r.json()["findings"]] == [
        ("segments.groups[1].lines[0]", NO_FIGURE)
    ]
    rejected = _ledger(with_filings)[0]
    assert (rejected["kind"], rejected["refTable"], rejected["refId"], rejected["summary"]) == (
        "slides",
        None,
        None,
        "rejected: 1 finding",
    )
    assert with_filings.get(f"/api/reports/{report_id}/slides").status_code == 404
