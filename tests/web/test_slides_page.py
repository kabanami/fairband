"""The server's parts of a report's deck (spec 2026-12-17 slides view, 9 and 12) on the database of
``conftest.py``: AAPL (the Mature Growth golden: a price of $150, a value of $127.68), AAL (Young
Growth, refused for its target margin) and HGCO (High Growth), each valued on data of 30 Oct 2026.
The refresh tests' synthetic statements (``refresh.synthetic``) are stored for AAPL and AAL:
fiscal 2014 to 2025 and five quarters to 30 Sep 2026, each ended before that data date;
``later_year`` adds AAPL's fiscal 2026 and its fourth quarter, both ended after it. The report on
AAPL is published through the report route, as ``test_reports_api.py`` publishes one; the report
on AAL's refused snapshot is stored whole, resting on no secondary valuation, so no record gives
it a value. A report on HGCO, whose stored periods are half-years, and one on FXCO, which reports
in SEK, are stored whole too. The quarter by segment's table is written by hand
(``SEGMENTS_TABLE``), as the write stores one."""

import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import closing
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from refresh.synthetic import (
    QUARTERS,
    balance_annual,
    bodies,
    cashflow_annual,
    cashflow_quarter,
    income_annual,
    income_quarter,
)
from support import slides_answers
from support.engine_companies import fx_inputs, universe_deciles
from support.filing_sheets import filing, sheet
from support.payloads import store_payloads
from support.pe_history import closes_payload, store_pe_history, unit_quarters
from support.reports import body, published, snapshot_id
from support.slides import deck, outlook_with, segments_fields
from support.web import CREATED, NOW, TODAY

from fairband.engine.held import trailing_end_of
from fairband.engine.route import value_company
from fairband.engine.sensitivity import SensitivityGrid
from fairband.engine.types import Levels
from fairband.policy import load_policy
from fairband.policy.tax import load_tax_table
from fairband.reports.charts import band_quarters
from fairband.reports.check import HEADINGS, headings
from fairband.reports.render import references
from fairband.reports.segments import Quarter as SegmentQuarter
from fairband.reports.segments import table
from fairband.reports.slides import (
    NAMES,
    SLIDES,
    VERSION,
    Segments,
    deck_currency,
    figures_of,
    holds,
    same_figure,
)
from fairband.store.db import connect
from fairband.store.ledger import Writer
from fairband.store.reports import ReportRow, insert_report, report_row
from fairband.store.research import add_kill_criterion, kill_criteria_for, set_kill_criterion
from fairband.store.secondary import secondary_row
from fairband.store.sensitivities import insert_sensitivity
from fairband.store.slides import SlidesRow, insert_slides, latest_slides
from fairband.store.snapshots import SnapshotRow, insert_snapshot, latest_snapshot, snapshot_row
from fairband.web.research_page import of_report
from fairband.web.slides_page import (
    deck_json,
    segment_quarters,
    segments_figures,
    server_parts,
    shares,
    text_figures,
)

# The policy and the tax table the app under test runs on: the packaged ones.
POLICY = load_policy()
TAX = load_tax_table()
WRITER = Writer("agent", "claude-opus-5-5", "claude-code/2.1")


@dataclass(frozen=True)
class Later:
    """The periods ``later_year`` stores, as the read names them."""

    year: str
    quarter: str


@pytest.fixture
def conn(db_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(connect(db_path)) as conn:
        yield conn


@pytest.fixture
def statements(conn: sqlite3.Connection) -> None:
    """The synthetic statements of the refresh tests, stored for AAPL and for AAL."""
    payloads = {e: p for e, p in bodies().items() if e != "earnings"}
    for symbol in ("AAPL", "AAL"):
        store_payloads(conn, symbol, payloads, NOW)


@pytest.fixture
def aapl_report(
    client: TestClient,
    conn: sqlite3.Connection,
    statements: None,
    secondaries: dict[str, int],
    verdicts: None,
    reviewed: None,
) -> ReportRow:
    """A full report on AAPL as the report route publishes it: section 1 cites the price $150.00,
    the value $128 and the rate 9.0%, its references 1 to 3; it rests on the mechanical value
    entered as the reviewed value."""
    found = report_row(conn, published(client, body(snapshot_id(client)))["id"])
    assert found is not None
    return found


def _report(
    conn: sqlite3.Connection,
    symbol: str,
    parts: dict[int, list[Any]],
    mode: str = "full report",
    reuses: int | None = None,
    at: datetime = NOW,
) -> ReportRow:
    """A report of ``symbol`` on its latest snapshot stored whole at ``at``, resting on no review
    and no secondary valuation: each section plain words but those ``parts`` gives by index."""
    snapshot = latest_snapshot(conn, symbol)
    assert snapshot is not None
    sections: list[dict[str, Any]] = [
        {"heading": h, "parts": parts.get(i, ["Plain words."])}
        for i, h in enumerate(headings(mode))
    ]
    report_id = insert_report(
        conn, symbol, mode, "hold", sections, reuses, snapshot.id, None, None, None, WRITER, at
    )
    found = report_row(conn, report_id)
    assert found is not None
    return found


@pytest.fixture
def aal_report(conn: sqlite3.Connection, statements: None) -> ReportRow:
    """A full report on AAL's refused snapshot, its section 1 citing the price, which a refusal
    keeps; it rests on no review and no secondary valuation."""
    snapshot = latest_snapshot(conn, "AAL")
    assert snapshot is not None
    price = {"cite": "$150.00", "ref": f"snapshot:{snapshot.id}/price"}
    return _report(conn, "AAL", {0: ["The price of ", price, " stands where the route refuses."]})


@pytest.fixture
def aapl_deck_row(conn: sqlite3.Connection, aapl_report: ReportRow) -> SlidesRow:
    """The smallest deck, stored for the AAPL report with no cites of its own."""
    insert_slides(conn, aapl_report.id, VERSION, deck(), [], WRITER, NOW)
    found = latest_slides(conn, aapl_report.id)
    assert found is not None
    return found


@pytest.fixture
def later_year(conn: sqlite3.Connection, statements: None) -> Later:
    """AAPL's fiscal 2026 and the quarter that ends it, each ended 31 Dec 2026, after the data
    date, stored beside the rest."""
    end = date(2026, 12, 31)
    periods = (*QUARTERS, end)
    payloads = {
        "income-annual": income_annual([2026]),
        "cashflow-annual": cashflow_annual([2026]),
        "balance-annual": balance_annual([2026]),
        "income-quarter": income_quarter([end], periods),
        "cashflow-quarter": cashflow_quarter([end], periods),
    }
    store_payloads(conn, "AAPL", payloads, NOW)
    return Later(year="2026", quarter="Q4 26")


@pytest.fixture
def half_year_report(conn: sqlite3.Connection) -> ReportRow:
    """A report on HGCO, whose stored periods are the four half-years of the refresh tests'
    half-yearly reporter, to 30 Jun 2026, each named by the store as FMP names a half-year: H1 for
    one that ends in June, H2 for one that ends in December."""
    payloads = {e: p for e, p in bodies(cadence="half-yearly").items() if e != "earnings"}
    for endpoint in ("income-quarter", "cashflow-quarter", "balance-quarter"):
        for row in payloads[endpoint]:
            row["period"] = "H1" if row["date"][5:7] == "06" else "H2"
    store_payloads(conn, "HGCO", payloads, NOW)
    return _report(conn, "HGCO", {})


@pytest.fixture
def sek_report(conn: sqlite3.Connection) -> tuple[ReportRow, int]:
    """A report on FXCO, which reports in SEK (``support.engine_companies.fx_inputs``), with its
    synthetic statements in SEK, and the id of the sensitivity reading its Valuation section
    cites: the value outside the business, in SEK, by the belief."""
    aapl = latest_snapshot(conn, "AAPL")
    assert aapl is not None
    valued = value_company(fx_inputs(), universe_deciles(), POLICY, TODAY)
    sid = insert_snapshot(conn, valued, aapl.refresh_id, clock=lambda: CREATED)
    payloads = {e: p for e, p in bodies(currency="SEK").items() if e != "earnings"}
    store_payloads(conn, "FXCO", payloads, NOW)
    grid = SensitivityGrid((40.0, 80.0), (0.08,), ((110.0,), (115.25,)), None)
    reading = insert_sensitivity(
        conn, "FXCO", sid, None, "value.outside", "growth.belief", grid, "v", "h", WRITER, NOW
    )
    price = {"cite": "$50.00", "ref": f"snapshot:{sid}/price"}
    cell = {"cite": "$110", "ref": f"sensitivity:{reading}/1/1"}
    return _report(conn, "FXCO", {0: [price], HEADINGS.index("Valuation"): [cell]}), reading


def test_the_call_and_the_multiples(conn: sqlite3.Connection, aapl_report: ReportRow) -> None:
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    call = parts["call"]
    assert (call["price"], call["value"]) == (150.0, pytest.approx(127.68, abs=0.005))
    at_price = call["peForward"]["atPrice"]
    assert call["peForward"]["atValue"] == pytest.approx(at_price * call["value"] / 150.0)
    assert parts["valuation"]["peForward"]["atPrice"] == at_price
    assert call["gap"] == pytest.approx(1 - 150.0 / call["value"])
    assert [row["name"] for row in parts["price"]["table"]] == [
        "A share",
        "Forward P/E",
        "Trailing P/E",
    ]


def test_the_text_figures_are_written_as_cites(
    conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    figures = text_figures(server_parts(conn, aapl_report, POLICY, TAX))
    assert {"$150.00", "$127.68"} <= set(figures)
    assert all(same_figure(f, f) for f in figures)


def test_a_refused_snapshot_gives_no_value_parts(
    conn: sqlite3.Connection, aal_report: ReportRow
) -> None:
    parts = server_parts(conn, aal_report, POLICY, TAX)
    assert parts["call"]["value"] is None and parts["call"]["peForward"]["atValue"] is None
    assert parts["valuation"]["bridge"] is None and parts["valuation"]["grid"] is None
    assert parts["financials"]["years"]  # the statements are on file


def test_a_year_after_the_data_date_or_a_quarter_after_the_trailing_end_is_not_served(
    conn: sqlite3.Connection, aapl_report: ReportRow, later_year: Later
) -> None:
    # later_year stores one more fiscal year and one more quarter, ended after the data date and
    # after the trailing period end
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    assert later_year.year not in [y["period"] for y in parts["financials"]["years"]]
    assert later_year.quarter not in [q["period"] for q in parts["quarter"]["quarters"]]


def test_half_years_are_named_as_stored(
    conn: sqlite3.Connection, half_year_report: ReportRow
) -> None:
    quarters = server_parts(conn, half_year_report, POLICY, TAX)["quarter"]["quarters"]
    assert all(q["period"].startswith("H") for q in quarters)


def test_the_shares_of_the_business() -> None:
    business = {
        "total": "$200 million",
        "groups": [
            {
                "revenue": "$120 million",
                "items": [{"revenue": "$70 million"}, {"revenue": "$0.05 billion"}],
            },
            {"revenue": "EUR 80", "items": [{"revenue": "n/a"}]},
        ],
    }
    found = shares(business)
    assert found["groups"][0] == {
        "share": pytest.approx(0.6),
        "items": [pytest.approx(0.35), pytest.approx(0.25)],
    }
    assert found["groups"][1]["items"] == [None]


def test_the_page_s_decks_carry_the_server_s_shares() -> None:
    """The decks the page's tests hand the Slides view (``support.slides_answers``) carry on The
    business slide what ``shares`` answers for that slide's own fields, as the read does."""
    for made in (slides_answers.answer(), slides_answers.small(), slides_answers.refused()):
        [business] = [s for s in made["slides"] if s["key"] == "business"]
        assert business["shares"] == shares(business["fields"])


def test_the_page_s_decks_have_the_server_s_parts(
    conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    """For each slide key, the server's part of the deck the page's tests draw
    (``support.slides_answers``) has the keys ``server_parts`` answers on the test database, so
    the page's fixture cannot drift from the server."""
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    fixture = {s["key"]: s["server"] for s in slides_answers.answer()["slides"]}
    # segments: its part is the table stored with the deck, none of server_parts (the test below)
    for key in (k for k in SLIDES if k != "segments"):
        made, served = fixture[key], parts.get(key)
        assert (made is None) == (served is None), key
        assert made is None or made.keys() == served.keys(), key


def test_the_page_s_segments_slide_has_the_keys_of_a_stored_table() -> None:
    """The quarter by segment's part of the page's deck (``slides_answers.segments_slide``) has the
    keys of a table ``segments.table`` computes on synthetic filings, with the ``currency`` the
    write adds: the table's, a quarter's, a group's, its revenue's and its margin's, and a
    line's, so the page's fixture cannot drift from the stored table."""
    title = "Segments - Revenue by Product (Details) - USD ($) $ in Millions"
    rows = [("Revenues", [2000, 1600]), ("Operating income", [500, 480]), ("Sales", [1200, 1000])]
    columns = (["3 Months Ended"], ["Jan. 31, 2027", "Jan. 31, 2026"])
    filings = {(2027, "Q1"): filing(2027, "Q1", 1, revenue=sheet(title, *columns, rows))}
    group = {
        "name": "Tools",
        "revenue": {"row": "Revenues"},
        "profit": {"row": "Operating income"},
        "lines": [{"name": "Alpha", "row": "Sales"}],
    }
    segments = Segments.model_validate({"title": "Tools grew.", "groups": [group]})
    quarter = SegmentQuarter(2027, "Q1", date(2027, 1, 31), "2027-Q1", "Q1 27", 3000e6)
    findings, built = table(segments, [quarter], filings)
    assert findings == [] and built is not None
    made = slides_answers.segments_slide()["server"]
    assert made.keys() == {"currency", *built.keys()}
    own = built["groups"][0]
    assert all(q.keys() == built["quarters"][0].keys() for q in made["quarters"])
    assert all(g.keys() == own.keys() for g in made["groups"])
    given = [g for g in made["groups"] if g["revenue"] is not None and g["margin"] is not None]
    assert given and all(g["revenue"].keys() == own["revenue"].keys() for g in given)
    assert all(g["margin"].keys() == own["margin"].keys() for g in given)
    lines = [line for g in made["groups"] for line in g["lines"]]
    assert all(line.keys() == own["lines"][0].keys() for line in lines)


def test_the_read_s_answer(
    conn: sqlite3.Connection, aapl_report: ReportRow, aapl_deck_row: SlidesRow
) -> None:
    answer = deck_json(conn, aapl_report, aapl_deck_row, POLICY, TAX)
    assert [s["key"] for s in answer["slides"]] == [
        k for k in SLIDES if k not in ("segments", "outlook", "claims")
    ]
    assert [s["n"] for s in answer["slides"]] == list(range(1, 12))
    assert answer["slides"][0]["name"] == "The call"
    assert answer["slides"][0]["server"]["price"] == 150.0
    note = answer["notes"]["call.thesis"]["$150.00"]
    assert note.startswith("[1] ")


def test_the_series_run_by_the_stored_periods_the_report_rests_on(
    conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    """The last five fiscal years to the data date, each by its year, and the stored quarters to
    the trailing period end, each by its quarter and the last two digits of its year under the bar
    and in full beside it; the six figures of the newest year; the statements' currency."""
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    financials, quarter = parts["financials"], parts["quarter"]
    assert financials["currency"] == quarter["currency"] == "USD"
    assert [y["period"] for y in financials["years"]] == ["2021", "2022", "2023", "2024", "2025"]
    newest = financials["years"][-1]
    assert newest["revenue"] == pytest.approx(2_100e6)  # $1,000 m in 2014, up $100 m a year
    assert newest["operatingMargin"] == pytest.approx(0.2)
    assert newest["hurdle"] == pytest.approx(POLICY.required_return)
    assert financials["stats"]["period"] == "2025"
    assert financials["stats"]["fcfToNetIncome"] == pytest.approx((525 - 126) / 315)
    assert [(q["period"], q["label"]) for q in quarter["quarters"]] == [
        ("Q3 25", "Q3 2025"),
        ("Q4 25", "Q4 2025"),
        ("Q1 26", "Q1 2026"),
        ("Q2 26", "Q2 2026"),
        ("Q3 26", "Q3 2026"),
    ]
    assert quarter["quarters"][0]["operatingMargin"] == pytest.approx(60 / 300)


def test_the_later_periods_are_on_file(
    conn: sqlite3.Connection, aapl_report: ReportRow, later_year: Later
) -> None:
    """``later_year``'s periods stand in the store's own read, so the served series leave them
    out by the data date and the trailing period end alone: the years stop at 2025, four of the
    tables' five, and the quarters at the third of 2026."""
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    assert [y["period"] for y in parts["financials"]["years"]] == ["2022", "2023", "2024", "2025"]
    assert parts["financials"]["stats"]["period"] == "2025"
    assert parts["quarter"]["quarters"][-1]["period"] == "Q3 26"


def test_the_band_stops_at_the_price_date(conn: sqlite3.Connection, aapl_report: ReportRow) -> None:
    """Each calendar quarter's last close to the snapshot's price date, 30 Oct 2026, a later close
    of the same quarter not read, with the fair band in force at the quarter's end or at the price
    date: none before the snapshot, AAPL's own after it."""
    closes = [  # newest first, as FMP sends them
        {"symbol": "AAPL", "date": "2026-12-15", "close": 170.0},  # after the price date
        {"symbol": "AAPL", "date": "2026-10-30", "close": 150.0},
        {"symbol": "AAPL", "date": "2025-11-03", "close": 190.0},
        {"symbol": "AAPL", "date": "2024-06-28", "close": 180.0},
    ]
    store_payloads(conn, "AAPL", {"price-history": closes}, NOW)
    snapshot = latest_snapshot(conn, "AAPL")
    assert snapshot is not None
    band = server_parts(conn, aapl_report, POLICY, TAX)["price"]["band"]
    assert band == [
        {"period": "Q2 2024", "price": 180.0, "fairLow": None, "fairHigh": None},
        {"period": "Q4 2025", "price": 190.0, "fairLow": None, "fairHigh": None},
        {
            "period": "Q4 2026",
            "price": 150.0,
            "fairLow": snapshot.fair_low,
            "fairHigh": snapshot.fair_high,
        },
    ]


def test_a_later_snapshot_on_the_same_price_date_leaves_the_band(
    conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    """A snapshot made after the report on the same stored quote (a revalue, a moat class written
    before the quotes move) with another band: the deck's last band point stays at the report's
    own snapshot's band, while the export, which reads every snapshot, takes the later one."""
    closes = [{"symbol": "AAPL", "date": "2026-10-30", "close": 150.0}]
    store_payloads(conn, "AAPL", {"price-history": closes}, NOW)
    own = snapshot_row(conn, aapl_report.snapshot_id)
    assert own is not None and own.price_date == date(2026, 10, 30)
    other = Levels(buy=90.0, fair_low=100.0, fair_high=120.0, trim=150.0)
    later = insert_snapshot(
        conn, replace(own.result, levels=other), own.refresh_id, clock=lambda: NOW
    )
    stored = snapshot_row(conn, later)
    assert stored is not None and stored.id > own.id and stored.price_date == own.price_date
    [last] = server_parts(conn, aapl_report, POLICY, TAX)["price"]["band"]
    assert (last["fairLow"], last["fairHigh"]) == (own.fair_low, own.fair_high)
    [export] = band_quarters(conn, "AAPL")
    assert (export.fair_low, export.fair_high) == (100.0, 120.0)


def test_the_trailing_p_e_by_month_to_the_price_date(
    conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    """The stored series as it stood on the price date: its last reading of each month, a month
    with none a gap, and its ten-year average that day; none where no series is stored (B-266).
    Each year of four quarters sums to an EPS of 1.00, so a day's P/E is its close. A reading
    stored after the price date changes neither the points nor the average, nor the window's
    start: 15 Nov 2016 is within ten years of 30 Oct 2026, not of 20 Nov 2026."""
    assert server_parts(conn, aapl_report, POLICY, TAX)["price"]["pe"] is None
    closes = {"2016-11-15": 10.0, "2026-08-14": 20.0, "2026-08-31": 22.0, "2026-10-30": 24.0}
    payloads = {"closes": closes_payload("AAPL", closes), "quarters": unit_quarters("AAPL")}
    store_pe_history(conn, "AAPL", payloads, NOW)
    pe = server_parts(conn, aapl_report, POLICY, TAX)["price"]["pe"]
    assert pe["points"][0] == {"period": "Nov 2016", "value": pytest.approx(10.0)}
    assert pe["points"][-3:] == [
        {"period": "Aug 2026", "value": pytest.approx(22.0)},
        {"period": "Sep 2026", "value": None},
        {"period": "Oct 2026", "value": pytest.approx(24.0)},
    ]
    assert len(pe["points"]) == 120  # Nov 2016 to Oct 2026, a month with no reading a gap
    assert [p["value"] for p in pe["points"] if p["value"] is not None] == pytest.approx(
        [10.0, 22.0, 24.0]
    )
    assert pe["average"] == pytest.approx((10.0 + 20.0 + 22.0 + 24.0) / 4)
    later = {**closes, "2026-11-20": 30.0}
    payloads = {"closes": closes_payload("AAPL", later), "quarters": unit_quarters("AAPL")}
    store_pe_history(conn, "AAPL", payloads, NOW + timedelta(days=20))
    assert server_parts(conn, aapl_report, POLICY, TAX)["price"]["pe"] == pe


def test_the_moat_and_the_phase_and_the_report_s_kill_criteria(
    client: TestClient, conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    """The class the review was valued on and its phase's number; the report's kill criteria, each
    as the kill-criteria read answers it."""
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    assert parts["moat"] == {"moat": "Wide", "phase": 4}  # Mature Growth
    assert parts["risks"] == {"criteria": []}
    posted = body(snapshot_id(client), killCriteria=[{"text": "Sales fall two years running."}])
    report = report_row(conn, published(client, posted)["id"])
    assert report is not None
    criteria = server_parts(conn, report, POLICY, TAX)["risks"]["criteria"]
    read = client.get("/api/companies/AAPL/kill-criteria").json()["killCriteria"]
    assert criteria == [c for c in read if c["reportId"] == report.id]
    assert [c["text"] for c in criteria] == ["Sales fall two years running."]


def test_the_risks_slide_shows_the_company_s_kill_criteria_at_the_report_s_time(
    conn: sqlite3.Connection, statements: None
) -> None:
    """The kill criteria the report recorded or cites, and the company's others recorded at or
    before the report and not retired at or before it, each in its state today, the oldest first:
    a second report shows the first's open criterion and a triggered one; one retired before the
    report does not show and one retired after it does, retired; one recorded after the report
    shows only where the report cites it. The Research tab's cards keep the report's own."""
    before, after = NOW - timedelta(days=10), NOW + timedelta(days=1)
    first = _report(conn, "AAPL", {}, at=before)

    def added(text: str, at: datetime = before, report_id: int | None = None) -> int:
        return add_kill_criterion(conn, "AAPL", text, WRITER, at, report_id)

    kept = added("Sales fall two years running.", report_id=first.id)
    gone = added("The margin falls below 23%.")
    set_kill_criterion(conn, gone, "retired", "The margin no longer drives the view.", NOW)
    retired = added("Debt rises above twice EBITDA.")
    set_kill_criterion(conn, retired, "retired", "The debt was repaid.", after)
    triggered = added("A rival wins the largest customer.")
    set_kill_criterion(conn, triggered, "triggered", "The customer left.", before)
    added("Prices fall.", at=after)
    cited = added("Churn rises.", at=after)
    kill = {"cite": "Churn rises", "ref": f"kill:{cited}"}
    second = _report(conn, "AAPL", {HEADINGS.index("Risks and kill criteria"): [kill, "."]})
    shown = server_parts(conn, second, POLICY, TAX)["risks"]["criteria"]
    assert [(c["id"], c["state"]) for c in shown] == [
        (kept, "open"),
        (retired, "retired"),
        (triggered, "triggered"),
        (cited, "open"),
    ]
    cards, _ = of_report(second, kill_criteria_for(conn, "AAPL"), ())
    assert [c.id for c in cards] == [cited]


def test_a_valuation_review_s_risks_slide_shows_the_full_report_s_kill_criteria(
    conn: sqlite3.Connection, statements: None
) -> None:
    before = NOW - timedelta(days=10)
    full = _report(conn, "AAPL", {}, at=before)
    kill = add_kill_criterion(conn, "AAPL", "Sales fall.", WRITER, before, full.id)
    review = _report(conn, "AAPL", {}, "valuation review", full.id)
    own = add_kill_criterion(conn, "AAPL", "Churn rises.", WRITER, NOW, review.id)
    shown = server_parts(conn, review, POLICY, TAX)["risks"]["criteria"]
    assert [c["id"] for c in shown] == [kill, own]


def test_a_report_on_a_secondary_valuation_has_its_value(
    client: TestClient,
    conn: sqlite3.Connection,
    statements: None,
    secondaries: dict[str, int],
    verdicts: None,
    reviewed: None,
) -> None:
    """A report published on AAL's refused snapshot rests on the secondary valuation the route
    asks for there, and its call takes that value, as the Research tab's card does
    (``research_page.report_call``)."""
    sid = snapshot_id(client, "AAL")
    price = {"cite": "$150.00", "ref": f"snapshot:{sid}/price"}
    sections = [
        {
            "heading": "Summary",
            "parts": ["The price of ", price, " stands where the route refuses."],
        },
        *({"heading": h, "parts": ["Plain words."]} for h in HEADINGS[1:]),
    ]
    judgments = [
        {"judgment": kind, "decision": f"keep the {kind}"}
        for kind in ("phase", "moat", "belief", "target_margin")
    ]
    posted = body(sid, sections=sections, judgments=judgments)
    report = report_row(conn, published(client, posted, "AAL")["id"])
    assert report is not None and report.secondary_id == secondaries["AAL"]
    secondary = secondary_row(conn, secondaries["AAL"])
    assert secondary is not None
    call = server_parts(conn, report, POLICY, TAX)["call"]
    assert (call["value"], call["note"]) == (secondary.value_per_share, "secondary valuation")


def test_a_company_in_another_currency(
    conn: sqlite3.Connection, sek_report: tuple[ReportRow, int]
) -> None:
    """FXCO's statements are in SEK, its price and value in US dollars; the reading its report
    cites is the grid, its money axis in SEK."""
    report, reading = sek_report
    parts = server_parts(conn, report, POLICY, TAX)
    assert (parts["financials"]["currency"], parts["quarter"]["currency"]) == ("SEK", "SEK")
    assert parts["call"]["price"] == 50.0
    grid = parts["valuation"]["grid"]
    assert (grid["id"], grid["rowWords"], grid["colWords"]) == (
        reading,
        ["SEK 40.00", "SEK 80.00"],
        ["8.0%"],
    )


def test_every_text_figure_is_one_figure_the_check_reads(
    conn: sqlite3.Connection, aapl_report: ReportRow, sek_report: tuple[ReportRow, int]
) -> None:
    """The number check drops a server figure its reading of a figure cannot read, so each text
    of ``text_figures`` holds itself, on AAPL in dollars and on FXCO, whose grid's money axis
    carries the code SEK and no ``$``."""
    for report in (aapl_report, sek_report[0]):
        figures = text_figures(server_parts(conn, report, POLICY, TAX))
        currency = deck_currency(conn, report)
        assert figures and all(holds(t, t, currency) for t in figures), report.symbol
    sek = text_figures(server_parts(conn, sek_report[0], POLICY, TAX))
    assert {"SEK 40.00", "SEK 80.00", "$110.00", "$115.25", "$50.00"} <= set(sek)


def test_the_text_figures_of_each_part(conn: sqlite3.Connection, aapl_report: ReportRow) -> None:
    """The value, the levels, the price, the price over the value and its gap, the multiples at
    the price, the value and the band's ends, the six figures of the newest year, the bridge's
    values and a share, each once; a chart's figure is not one."""
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    call = parts["call"]
    figures = text_figures({**parts, "business": shares(deck()["business"])})
    levels = [f"${call['levels'][k]:,.2f}" for k in ("buy", "fairLow", "fairHigh", "trim")]
    assert set(levels) <= set(figures)
    assert f"{call['priceToValue']:.2f}x" in figures
    assert f"−{abs(call['gap']) * 100:.1f}%" in figures
    assert f"{call['peForward']['atPrice']:.2f}x" in figures
    assert f"{parts['valuation']['peForward']['atFairLow']:.2f}x" in figures
    assert f"{parts['financials']['stats']['fcfToNetIncome']:.2f}x" in figures
    assert "100.0%" in figures  # the one line's share of the total
    assert len(figures) == len(set(figures))
    revenue = parts["financials"]["years"][-1]["revenue"]
    assert f"${revenue:,.0f}" not in figures  # a bar's figure


def test_a_figure_s_footnote_is_the_source_of_the_cite_it_stands_on(
    conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    """A figure the report published takes its reference's number and source; one written as one
    of the deck's own cites, that cite's stored source; one the server alone writes, none. "$128"
    takes the report's "$128" before the deck's "$127.68", which it only rounds."""
    refs = {
        r["ref"]: f"[{r['n']}] {r['source']}" for r in references(conn, aapl_report, POLICY, TAX)
    }
    sid = aapl_report.snapshot_id
    fields = deck()
    fields["valuation"]["title"] = "The value of $128, or $127.68 a share, sits below the price."
    fields["price"]["title"] = "The price is 1.17 times the value."
    source = "the value at belief of snapshot"
    cites = [{"cite": "$127.68", "ref": f"snapshot:{sid}/value", "source": source}]
    insert_slides(conn, aapl_report.id, VERSION, fields, cites, WRITER, NOW)
    row = latest_slides(conn, aapl_report.id)
    assert row is not None
    notes = deck_json(conn, aapl_report, row, POLICY, TAX)["notes"]
    assert notes["call.thesis"] == {"$150.00": refs[f"snapshot:{sid}/price"]}
    assert notes["valuation.title"] == {"$128": refs[f"snapshot:{sid}/value"], "$127.68": source}
    assert notes["business.total"] == {"$150.00": refs[f"snapshot:{sid}/price"]}
    assert "price.title" not in notes


def test_a_figure_s_footnote_is_a_cite_at_its_rounding_before_one_it_rounds(
    conn: sqlite3.Connection, statements: None
) -> None:
    """Among the report's cites a number stands on, one written at the number's own rounding comes
    before one the number rounds, whatever their order in the report: "$150" takes the report's
    "$150" over an earlier "$150.40". Among those it rounds alone, the first stands: "$150.0" takes
    the earlier "$150.04"."""
    snapshot = latest_snapshot(conn, "AAPL")
    assert snapshot is not None
    value, price = f"snapshot:{snapshot.id}/value", f"snapshot:{snapshot.id}/price"
    report = _report(
        conn,
        "AAPL",
        {
            0: [
                {"cite": "$150.40", "ref": value},
                " and ",
                {"cite": "$150", "ref": price},
                " and ",
                {"cite": "$150.04", "ref": value},
                " and ",
                {"cite": "$149.96", "ref": price},
                ".",
            ]
        },
    )
    fields = deck()
    fields["call"]["thesis"] = "A price of $150, or $150.0 a share."
    insert_slides(conn, report.id, VERSION, fields, [], WRITER, NOW)
    row = latest_slides(conn, report.id)
    assert row is not None
    refs = {r["ref"]: f"[{r['n']}] {r['source']}" for r in references(conn, report, POLICY, TAX)}
    notes = deck_json(conn, report, row, POLICY, TAX)["notes"]
    assert notes["call.thesis"] == {"$150": refs[price], "$150.0": refs[value]}


def test_an_earlier_outlook_takes_its_footnotes(conn: sqlite3.Connection, statements: None) -> None:
    """An outlook row's earlier outlook is a range field as its outlook now is: each of its two
    figures takes the footnote of the cite it stands on, under the field's path, the first written
    with the second's scale word."""
    snapshot = latest_snapshot(conn, "AAPL")
    assert snapshot is not None
    value, price = f"snapshot:{snapshot.id}/value", f"snapshot:{snapshot.id}/price"
    low, high = {"cite": "$1.70 billion", "ref": value}, {"cite": "$1.80 billion", "ref": price}
    report = _report(conn, "AAPL", {0: ["From ", low, " to ", high, "."]})
    fields = deck(outlook=outlook_with("$150.00", before="$1.70 to $1.80 billion"))
    insert_slides(conn, report.id, VERSION, fields, [], WRITER, NOW)
    stored = latest_slides(conn, report.id)
    assert stored is not None
    refs = {r["ref"]: f"[{r['n']}] {r['source']}" for r in references(conn, report, POLICY, TAX)}
    notes = deck_json(conn, report, stored, POLICY, TAX)["notes"]
    assert notes["outlook.groups[0].rows[0].before"] == {
        "$1.70 billion": refs[value],
        "$1.80 billion": refs[price],
    }


OWN_SOURCE = "the deck's own source"


def _footnote(
    conn: sqlite3.Connection,
    figure: str,
    published: Sequence[tuple[str, str]],
    own: Sequence[tuple[str, str]] = (),
    *,
    words: bool = False,
) -> str | None:
    """The footnote the read gives ``figure``, written as the valuation slide's first input, or
    in the call's thesis for ``words``, on a new report on AAPL that cites ``published`` and a
    deck that cites ``own``, each a cite's text and the snapshot's figure it names, ``price`` or
    ``value``: ``own`` for the deck's own source, else the name of the report's reference,
    ``None`` for none."""
    snapshot = latest_snapshot(conn, "AAPL")
    assert snapshot is not None
    ref = {name: f"snapshot:{snapshot.id}/{name}" for name in ("price", "value")}
    parts: list[Any] = [p for c, n in published for p in ({"cite": c, "ref": ref[n]}, " ")]
    report = _report(conn, "AAPL", {0: parts})
    fields = deck()
    path = "call.thesis" if words else "valuation.inputs[0].figure"
    if words:
        fields["call"]["thesis"] = f"Sales grew {figure} in the quarter."
    else:
        fields["valuation"]["inputs"][0]["figure"] = figure
    cites = [{"cite": c, "ref": ref[n], "source": OWN_SOURCE} for c, n in own]
    insert_slides(conn, report.id, VERSION, fields, cites, WRITER, NOW)
    row = latest_slides(conn, report.id)
    assert row is not None
    notes = deck_json(conn, report, row, POLICY, TAX)["notes"]
    note = notes.get(path, {}).get(figure)
    if note is None or note == OWN_SOURCE:
        return None if note is None else "own"
    named = {f"[{r['n']}] {r['source']}": r["ref"] for r in references(conn, report, POLICY, TAX)}
    return {r: name for name, r in ref.items()}[named[note]]


def test_a_footnote_takes_a_cite_in_the_figure_s_unit_word_first(
    conn: sqlite3.Connection, statements: None
) -> None:
    """The footnote's first step: the number check holds a change in percentage points on a
    percent of the same number, so a figure in points takes a cite in points before one in
    percent, even one it only rounds against the deck's own percent written exactly; and a
    percent takes a percent before an earlier cite in points."""
    assert _footnote(conn, "-12.3 points", [("-12.34 pp", "value")], [("-12.3%", "price")]) == (
        "value"
    )
    assert _footnote(conn, "-12.3%", [("-12.3 pp", "price"), ("-12.34%", "value")]) == "value"


def test_a_footnote_takes_an_exact_cite_before_one_the_figure_rounds(
    conn: sqlite3.Connection, statements: None
) -> None:
    """The second step: a cite written at the figure's own rounding before one the figure rounds,
    the deck's own among them: "$150" takes the report's "$150" before the deck's "$150.04"."""
    assert _footnote(conn, "$150", [("$150", "price")], [("$150.04", "value")]) == "price"


def test_a_footnote_takes_the_deck_s_own_cite_before_the_report_s(
    conn: sqlite3.Connection, statements: None
) -> None:
    """The third step: the deck's own cite before the report's, even one whose sign the figure
    does not carry: "+7.0%" takes the deck's "7.0%" before the report's "+7.0%"."""
    assert _footnote(conn, "+7.0%", [("+7.0%", "price")], [("7.0%", "value")]) == "own"


def test_a_footnote_takes_a_cite_signed_as_the_figure_is(
    conn: sqlite3.Connection, statements: None
) -> None:
    """The fourth step: a signed figure takes a signed cite before an earlier unsigned one of the
    same digits, and an unsigned figure an unsigned cite before an earlier signed one."""
    assert _footnote(conn, "+13.0%", [("13.0%", "value"), ("+13.0%", "price")]) == "price"
    assert _footnote(conn, "13.0%", [("+13.0%", "price"), ("13.0%", "value")]) == "value"


def test_a_plus_in_words_keeps_its_footnote_and_its_sign_step(
    conn: sqlite3.Connection, statements: None
) -> None:
    """In a field of words the read keys a figure with the + written directly before it, as the
    check reads it, so the page's hover finds its footnote; and the fourth step sees that sign."""
    published = [("13.0%", "value"), ("+13.0%", "price")]
    assert _footnote(conn, "+13.0%", published, words=True) == "price"
    assert _footnote(conn, "13.0%", list(reversed(published)), words=True) == "value"


def test_a_footnote_otherwise_takes_the_first_cite_in_the_report(
    conn: sqlite3.Connection, statements: None
) -> None:
    """The last step: where the four tie, the report's order stands, "$150" taking the first of
    two cites it rounds, whichever comes first."""
    assert _footnote(conn, "$150", [("$150.40", "value"), ("$149.96", "price")]) == "value"
    assert _footnote(conn, "$150", [("$149.96", "price"), ("$150.40", "value")]) == "price"


def test_a_cite_stated_after_a_code_keeps_its_reference_s_footnote(
    conn: sqlite3.Connection, sek_report: tuple[ReportRow, int]
) -> None:
    """A plain amount the report states after a currency's code reads with that code
    (``slides.published``: "SEK 50.00"); its footnote is still its reference's number and source,
    never that text. Words give the number alone, as the report check reads a quantity
    (``check.quantities``); a figure field, taken whole, keeps its code."""
    sid = sek_report[0].snapshot_id
    price = {"cite": "50.00", "ref": f"snapshot:{sid}/price"}
    stated = _report(conn, "FXCO", {0: ["A price of SEK ", price, "."]})
    fields = deck()
    fields["call"]["thesis"] = "A price of SEK 50.00 against the value."
    group = fields["business"]["groups"][0]
    fields["business"]["total"] = group["revenue"] = group["items"][0]["revenue"] = "SEK 50.00"
    insert_slides(conn, stated.id, VERSION, fields, [], WRITER, NOW)
    row = latest_slides(conn, stated.id)
    assert row is not None
    [reference] = references(conn, stated, POLICY, TAX)
    note = f"[1] {reference['source']}"
    notes = deck_json(conn, stated, row, POLICY, TAX)["notes"]
    assert notes["call.thesis"] == {"50.00": note}
    assert notes["business.total"] == {"SEK 50.00": note}
    assert "SEK" not in note


def test_a_review_s_figure_from_the_full_report_takes_that_report_s_source(
    conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    """A valuation review's deck may use the full report it reuses: a figure only that report
    published takes its source, without a number, since the review's references do not list it;
    one the review cites too takes the review's number."""
    sid = aapl_report.snapshot_id
    price = {"cite": "$150.00", "ref": f"snapshot:{sid}/price"}
    review = _report(
        conn, "AAPL", {0: ["A price of ", price, "."]}, "valuation review", aapl_report.id
    )
    fields = deck()
    fields["call"]["thesis"] = "Growth of 9% at a price of $150."
    insert_slides(conn, review.id, VERSION, fields, [], WRITER, NOW)
    row = latest_slides(conn, review.id)
    assert row is not None
    notes = deck_json(conn, review, row, POLICY, TAX)["notes"]["call.thesis"]
    full = {r["ref"]: r["source"] for r in references(conn, aapl_report, POLICY, TAX)}
    assert notes == {
        "9%": full["policy:required_return"],
        "$150": f"[1] {full[f'snapshot:{sid}/price']}",
    }


def test_the_read_s_head_and_its_slides(
    conn: sqlite3.Connection, aapl_report: ReportRow, aapl_deck_row: SlidesRow
) -> None:
    """The report's line as the revisions list answers it, the deck's writer, time and version;
    each slide's fields as stored and the server's part, the business slide its shares."""
    answer = deck_json(conn, aapl_report, aapl_deck_row, POLICY, TAX)
    assert answer["report"]["id"] == aapl_report.id and "sections" not in answer["report"]
    assert answer["slidesAt"] == NOW.isoformat()
    assert answer["slidesBy"] == {"principal": "agent", "actor": "claude-opus-5-5"}
    assert answer["version"] == VERSION
    slides = {s["key"]: s for s in answer["slides"]}
    assert slides["bull"]["fields"] == deck()["bull"] and slides["bull"]["server"] is None
    assert slides["business"]["shares"] == {"groups": [{"share": 1.0, "items": [1.0]}]}
    assert [k for k, s in slides.items() if "shares" in s] == ["business"]
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    assert {k: s["server"] for k, s in slides.items() if s["server"] is not None} == parts


# The quarter by segment (spec 2026-12-19 slides segments, 6 and 9).


def _aapl_snapshot(conn: sqlite3.Connection) -> SnapshotRow:
    snapshot = latest_snapshot(conn, "AAPL")
    assert snapshot is not None
    return snapshot


def _ending(
    snapshot: SnapshotRow,
    trailing_end: date | None,
    shares_at: date | None,
    data_date: date | None = None,
) -> SnapshotRow:
    """``snapshot`` with ``trailing_end`` as its result's trailing period end, or with none; its
    ``shares_diluted`` input dated ``shares_at``, the period end of the newest quarterly row the
    snapshot read, or with no such input; and with ``data_date`` where given."""
    result = snapshot.result
    intermediates = {k: v for k, v in result.intermediates.items() if k != "trailing_end"}
    if trailing_end is not None:
        intermediates["trailing_end"] = trailing_end.isoformat()
    inputs = tuple(
        replace(i, provenance=replace(i.provenance, as_of=shares_at))
        if i.name == "shares_diluted"
        else i
        for i in result.inputs
        if i.name != "shares_diluted" or shares_at is not None
    )
    on = data_date or snapshot.data_date
    result = replace(result, intermediates=intermediates, inputs=inputs, data_date=on)
    return replace(snapshot, result=result, data_date=on)


def _report_on(conn: sqlite3.Connection, snapshot: SnapshotRow) -> ReportRow:
    """A report on AAPL stored on a new snapshot of ``snapshot``'s result, the latest."""
    insert_snapshot(conn, snapshot.result, snapshot.refresh_id, clock=lambda: CREATED)
    return _report(conn, "AAPL", {})


def test_a_trailing_period_end_on_the_newest_quarter_s_end_takes_that_quarter(
    conn: sqlite3.Connection, later_year: Later
) -> None:
    """The snapshot's trailing period end is 30 Sep 2026, the third quarter's end: the stored
    quarters ended on or before it, the newest first, each with its stored name, its tick and the
    stored revenue; the fourth quarter of 2026, ended after it, is not one."""
    snapshot = _aapl_snapshot(conn)
    assert trailing_end_of(snapshot.result) == date(2026, 9, 30)
    assert segment_quarters(conn, "AAPL", snapshot) == [
        SegmentQuarter(2026, "Q3", date(2026, 9, 30), "2026-Q3", "Q3 26", 340e6),
        SegmentQuarter(2026, "Q2", date(2026, 6, 30), "2026-Q2", "Q2 26", 330e6),
        SegmentQuarter(2026, "Q1", date(2026, 3, 31), "2026-Q1", "Q1 26", 320e6),
    ]


def test_the_quarters_stop_at_the_trailing_period_end_before_a_newer_quarter(
    conn: sqlite3.Connection, statements: None
) -> None:
    """A report on the second quarter's figures, read after the third quarter was stored: the
    third, ended before the data date of 30 Oct 2026, is no quarter of its deck, on the quarter by
    segment nor on The last quarter's chart. The fiscal years stay by the data date."""
    snapshot = _ending(_aapl_snapshot(conn), date(2026, 6, 30), date(2026, 6, 30))
    assert snapshot.data_date == date(2026, 10, 30)
    assert [q.stored for q in segment_quarters(conn, "AAPL", snapshot)] == [
        "2026-Q2",
        "2026-Q1",
        "2025-Q4",
    ]
    parts = server_parts(conn, _report_on(conn, snapshot), POLICY, TAX)
    assert parts["quarter"]["quarters"][-1]["period"] == "Q2 26"
    assert parts["financials"]["years"][-1]["period"] == "2025"


def test_a_snapshot_with_no_trailing_period_end_goes_by_the_data_date(
    conn: sqlite3.Connection, statements: None
) -> None:
    """A snapshot that holds neither a trailing period end nor a share count: the quarters run to
    its data date, 15 Jul 2026, on the quarter by segment and on The last quarter's chart."""
    snapshot = _ending(_aapl_snapshot(conn), None, None, data_date=date(2026, 7, 15))
    assert trailing_end_of(snapshot.result) is None
    assert [q.stored for q in segment_quarters(conn, "AAPL", snapshot)] == [
        "2026-Q2",
        "2026-Q1",
        "2025-Q4",
    ]
    parts = server_parts(conn, _report_on(conn, snapshot), POLICY, TAX)
    assert parts["quarter"]["quarters"][-1]["period"] == "Q2 26"


def test_a_snapshot_on_a_fiscal_year_s_figures_reads_to_its_newest_quarterly_row(
    conn: sqlite3.Connection, statements: None
) -> None:
    """A snapshot whose trailing figures fell back to the fiscal year of 2025, its trailing period
    end 31 Dec 2025, though the newest quarterly row it read, whose share count it took, ended on
    30 Jun 2026: the quarters run to that row's end, the later of the two, on the quarter by
    segment and on The last quarter's chart. The third quarter of 2026, stored and ended before
    the data date, is none of them."""
    snapshot = _ending(_aapl_snapshot(conn), date(2025, 12, 31), date(2026, 6, 30))
    assert [q.stored for q in segment_quarters(conn, "AAPL", snapshot)] == [
        "2026-Q2",
        "2026-Q1",
        "2025-Q4",
    ]
    parts = server_parts(conn, _report_on(conn, snapshot), POLICY, TAX)
    assert parts["quarter"]["quarters"][-1]["period"] == "Q2 26"


def test_a_share_count_dated_before_the_trailing_period_end_leaves_it_the_day(
    conn: sqlite3.Connection, statements: None
) -> None:
    """A share count dated 31 Mar 2026, before the trailing period end of 30 Jun 2026: the later,
    the trailing period end, is the day the quarters end by."""
    snapshot = _ending(_aapl_snapshot(conn), date(2026, 6, 30), date(2026, 3, 31))
    assert [q.stored for q in segment_quarters(conn, "AAPL", snapshot)] == [
        "2026-Q2",
        "2026-Q1",
        "2025-Q4",
    ]
    parts = server_parts(conn, _report_on(conn, snapshot), POLICY, TAX)
    assert parts["quarter"]["quarters"][-1]["period"] == "Q2 26"


def test_the_fiscal_years_stay_by_the_data_date(conn: sqlite3.Connection, statements: None) -> None:
    """The quarters end by 30 Sep 2025, the snapshot's trailing period end and share count's date;
    the fiscal year of 2025, which ended after it and before the data date of 30 Oct 2026, is
    still the financial record's last."""
    snapshot = _ending(_aapl_snapshot(conn), date(2025, 9, 30), date(2025, 9, 30))
    parts = server_parts(conn, _report_on(conn, snapshot), POLICY, TAX)
    assert parts["quarter"]["quarters"][-1]["period"] == "Q3 25"
    assert parts["financials"]["years"][-1]["period"] == "2025"


def test_the_quarter_before_a_first_quarter_is_the_year_before_s_fourth(
    conn: sqlite3.Connection, statements: None
) -> None:
    earlier = _ending(
        _aapl_snapshot(conn), date(2026, 6, 30), date(2026, 6, 30), data_date=date(2026, 7, 15)
    )
    assert [q.stored for q in segment_quarters(conn, "AAPL", earlier)] == [
        "2026-Q2",
        "2026-Q1",
        "2025-Q4",
    ]


def test_the_segments_quarters_stop_at_a_gap(conn: sqlite3.Connection) -> None:
    """A company whose store lacks its first quarter of 2026: the quarters run back to the gap."""
    kept = (QUARTERS[0], QUARTERS[1], QUARTERS[3], QUARTERS[4])
    payloads = {e: p for e, p in bodies(quarters=kept).items() if e != "earnings"}
    store_payloads(conn, "GAPS", payloads, NOW)
    found = segment_quarters(conn, "GAPS", _aapl_snapshot(conn))
    assert [q.stored for q in found] == ["2026-Q3", "2026-Q2"]


def test_half_years_give_no_segments_quarter(
    conn: sqlite3.Connection, half_year_report: ReportRow
) -> None:
    snapshot = snapshot_row(conn, half_year_report.snapshot_id)
    assert snapshot is not None
    assert segment_quarters(conn, "HGCO", snapshot) == []


# A table of the quarter by segment as the write stores it (``reports.segments.table`` with its
# currency): a group with its own revenue and margin and three lines, one Accelerating at a change
# of 1.5 points in exact arithmetic, one Declining, one changed; and a group with neither.
SEGMENTS_TABLE: dict[str, Any] = {
    "currency": "USD",
    "quarters": [
        {"period": "2026-Q1", "tick": "Q1 26"},
        {"period": "2026-Q2", "tick": "Q2 26"},
        {"period": "2026-Q3", "tick": "Q3 26"},
    ],
    "groups": [
        {
            "name": "Tools",
            "revenue": {"now": 1_200e6, "growth": 0.2, "source": "The quarterly report."},
            "margin": {"name": "Operating margin", "now": 0.253, "ago": 0.22},
            "lines": [
                {
                    "name": "Design tools",
                    "revenue": 845.6e6,
                    "revenueSource": "The quarterly report.",
                    "growth": [0.09, 0.1, 0.115],
                    "sources": [None, None, None],
                    "change": 1.4999999999999902,  # 11.5% against 10.0% in floats
                    "word": "Accelerating",
                    "changed": False,
                    "cells": [],
                },
                {
                    "name": "Build tools",
                    "revenue": 354.4e6,
                    "revenueSource": "The quarterly report.",
                    "growth": [0.05, 0.02, -0.034],
                    "sources": [None, None, None],
                    "change": -5.4,
                    "word": "Declining",
                    "changed": False,
                    "cells": [],
                },
            ],
        },
        {
            "name": "Services",
            "revenue": None,
            "margin": None,
            "lines": [
                {
                    "name": "Support",
                    "revenue": 60e6,
                    "revenueSource": "The quarterly report.",
                    "growth": [None, 0.1, 0.2],
                    "sources": [None, None, None],
                    "change": None,
                    "word": None,
                    "changed": True,
                    "cells": [],
                }
            ],
        },
    ],
}


def test_the_segments_figures_are_the_table_s_written_as_cites() -> None:
    """Each revenue in the currency's units, each growth and margin in percent to one decimal, a
    minus on a fall, and each change twice: in percent, as the check reads points, and as a plain
    number, as it reads "1.5 points" in words; each once, a missing figure none."""
    assert segments_figures(SEGMENTS_TABLE, "USD") == [
        "$1,200,000,000",
        "20.0%",
        "25.3%",
        "22.0%",
        "$845,600,000",
        "9.0%",
        "10.0%",
        "11.5%",
        "1.5%",
        "1.50",
        "$354,400,000",
        "5.0%",
        "2.0%",
        "−3.4%",
        "−5.4%",
        "−5.40",
        "$60,000,000",
    ]
    assert all(holds(f, f, "USD") for f in segments_figures(SEGMENTS_TABLE, "USD"))


def _held(text: str, figures: Sequence[str], currency: str, whole: bool = False) -> bool:
    """Whether the number check holds every number of ``text`` on one of ``figures``, as it reads
    a field of words, or a figure field for ``whole``."""
    return all(
        any(holds(quantity, figure, currency) for figure in figures)
        for quantity in figures_of(text, whole)
    )


@pytest.mark.parametrize(
    "text",
    [
        "Tools grew 20% on the year.",  # a round figure with no ".0"
        "Tools grew +20% on the year.",
        "Design tools grew 11.5%, up from 10.0%.",
        "Build tools fell 3.4%.",
        "Build tools: −3.4% on the year.",
        "Design tools' growth rose 1.5 points.",
        "Design tools' growth rose +1.5 points.",
        "Design tools' growth rose +1.5 percentage points.",
        "Design tools' growth rose 1.5pp.",
        "Build tools slowed by 5.4 points.",
        "Build tools' growth moved −5.4 points.",
        "Design tools made $845.6 million, or $846 million.",
        "Tools made $1.2 billion, $1,200 million.",
        "An operating margin of 25.3% against 22% a year before.",
        "Support made $60 million.",
    ],
)
def test_a_text_may_write_a_figure_of_the_table_as_a_person_would(text: str) -> None:
    assert _held(text, segments_figures(SEGMENTS_TABLE, "USD"), "USD"), text


@pytest.mark.parametrize(
    "text",
    [
        "Build tools grew +3.4%.",  # a fall written as a rise
        "Design tools' growth fell −1.5 points.",
        "Design tools' growth rose 1.6 points.",
        "Design tools grew 13%.",
        "Design tools made $845.7 million.",
    ],
)
def test_a_text_may_not_write_a_figure_the_table_does_not_hold(text: str) -> None:
    assert not _held(text, segments_figures(SEGMENTS_TABLE, "USD"), "USD"), text


def test_a_change_in_points_holds_in_a_figure_field() -> None:
    figures = segments_figures(SEGMENTS_TABLE, "USD")
    assert _held("+1.5 points", figures, "USD", whole=True)
    assert _held("−5.4 points", figures, "USD", whole=True)


def test_the_segments_figures_carry_the_currency() -> None:
    """A company in euros: each revenue carries the code, so "EUR 1,200 million" stands on it, in
    a figure field and in words, and "$1,200 million" does not."""
    figures = segments_figures({**SEGMENTS_TABLE, "currency": "EUR"}, "EUR")
    assert "EUR 1,200,000,000" in figures and "$1,200,000,000" not in figures
    assert _held("EUR 1,200 million", figures, "EUR", whole=True)
    assert _held("Tools made EUR 1,200 million.", figures, "EUR")
    assert not _held("$1,200 million", figures, "EUR", whole=True)
    assert not _held("Tools made $1,200 million.", figures, "EUR")


def test_the_read_serves_the_stored_table_as_the_segments_slide(
    conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    """The slide stands sixth, its server part the table as stored, its currency within; the read
    computes nothing of it."""
    fields = deck(segments=segments_fields())
    insert_slides(conn, aapl_report.id, VERSION, fields, [], WRITER, NOW, segments=SEGMENTS_TABLE)
    row = latest_slides(conn, aapl_report.id)
    assert row is not None
    answer = deck_json(conn, aapl_report, row, POLICY, TAX)
    [slide] = [s for s in answer["slides"] if s["key"] == "segments"]
    assert slide == {
        "key": "segments",
        "n": 6,
        "name": NAMES["segments"],
        "fields": fields["segments"],
        "server": SEGMENTS_TABLE,
    }
    assert [s["n"] for s in answer["slides"]] == list(range(1, 13))


def test_a_deck_with_no_stored_table_has_no_segments_slide(
    conn: sqlite3.Connection, aapl_report: ReportRow
) -> None:
    """A row whose fields hold ``segments`` and that holds no table: no such slide, whatever the
    fields hold, and the others number without it."""
    insert_slides(conn, aapl_report.id, VERSION, deck(segments=segments_fields()), [], WRITER, NOW)
    row = latest_slides(conn, aapl_report.id)
    assert row is not None
    answer = deck_json(conn, aapl_report, row, POLICY, TAX)
    assert [s["key"] for s in answer["slides"]] == [
        k for k in SLIDES if k not in ("segments", "outlook", "claims")
    ]
    assert [s["n"] for s in answer["slides"]] == list(range(1, 12))
