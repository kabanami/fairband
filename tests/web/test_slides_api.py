"""The slides routes (spec 2026-12-17 slides view, 11 and 12) on the database of ``conftest.py``:
AAPL (the Mature Growth golden: a price of $150, a value of $127.68), with an agent's moat verdict
and its mechanical value entered as the reviewed value, so a report publishes through the report
route, as ``test_reports_api.py`` publishes one. Its section 1 cites the price $150.00, the value
$128 and the rate 9.0%. A clean deck is stored whole and read back; a rejected one stores nothing
but its ledger row."""

from contextlib import closing
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from support.reports import AGENT, body, published, snapshot_id
from support.slides import deck
from support.web import CREATED, HEADER, NOW

from fairband.engine.review import BridgeLine, Review
from fairband.reports.slides import WRONG_FORM
from fairband.store.db import connect
from fairband.store.ledger import Writer
from fairband.store.research import add_kill_criterion, kill_criteria_for
from fairband.store.reviews import insert_review
from fairband.store.snapshots import latest_snapshot
from fairband.web.identity import IDENTIFY_FIRST, PRINCIPAL_HEADER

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
