"""The Valuation tab's read and trial (spec 2026-12-05 valuation tab, 5.7 and 5.8), on the database
of ``conftest.py``: AAPL (the Mature Growth golden, Wide in the moat table), AAL (Young Growth,
refused for its target margin) and HGCO (High Growth, on the revenue-growth route), each with one
snapshot. The routes build each company's inputs as the conftest valued them
(``support.web_app.stored_inputs``). Neither route writes: ``_dump`` reads every row of each table
a write could touch."""

from contextlib import closing
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from support.engine_companies import fx_inputs, judged_moat, start_up_inputs, universe_deciles
from support.owner import OWNER
from support.share_classes import PRICE_B, add_linked_ticker
from support.web import CREATED, HEADER, NOW, TODAY
from support.web_app import owners_override

from fairband.engine.levels import levels_for
from fairband.engine.overrides import PHASES, TAGS, current_reading, range_text
from fairband.engine.review import review_company
from fairband.engine.route import CompanyInputs, value_company
from fairband.engine.types import ValuationResult
from fairband.policy import Policy
from fairband.refresh.reviews import CHANGED
from fairband.store.db import connect, transaction
from fairband.store.overrides import drop_override
from fairband.store.reviews import held_row, set_held_state
from fairband.store.snapshots import insert_snapshot
from fairband.web.identity import ACTOR_HEADER, CLIENT_HEADER, PRINCIPAL_HEADER
from fairband.web.valuation_words import ROWS

AGENT = HEADER | {
    PRINCIPAL_HEADER: "agent",
    ACTOR_HEADER: "claude-opus-5-5",
    CLIENT_HEADER: "claude-code/2.1",
}
BELIEF_8 = {
    "tag": "growth.belief",
    "new": 0.08,
    "reason": "guidance raised",
    "evidence": [{"kind": "transcript", "ref": "Q3 call", "note": ""}],
    "lifetime": "lasting",
}
BELIEF_RANGE = "Long-term growth takes −20% to 60%"
PAIR = "The hurdle rate stays above the terminal growth"
ONE_VALUE = "one value for each input"
# Each table a write could touch: an override's, a review's and the held review's, the log's, a
# moat write's revalue (its refresh record, its snapshot, the moat table), the ledger, and the
# tickers a held review's company is read through.
TABLES = (
    "overrides",
    "reviews",
    "held_reviews",
    "review_log",
    "snapshots",
    "ledger",
    "moat_classes",
    "refreshes",
    "tickers",
)
# The routes build each company's inputs as the conftest valued them (``support.web_app``).
pytestmark = pytest.mark.usefixtures("stored_inputs")


def _read(client: TestClient, symbol: str = "AAPL") -> Any:
    r = client.get(f"/api/companies/{symbol}/page/valuation")
    assert r.status_code == 200, r.text
    return r.json()


def _trial(client: TestClient, body: dict[str, Any], symbol: str = "AAPL") -> Any:
    r = client.post(f"/api/companies/{symbol}/valuation/trial", json=body, headers=HEADER)
    assert r.status_code == 200, r.text
    return r.json()


def _dump(db_path: Path) -> dict[str, list[tuple[Any, ...]]]:
    """Every row of each of ``TABLES``, in the order it was written."""
    with closing(connect(db_path)) as conn:
        return {
            table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY rowid")]
            for table in TABLES
        }


def _post(client: TestClient, body: dict[str, Any], symbol: str = "AAPL") -> Any:
    r = client.post(f"/api/companies/{symbol}/overrides", json=body, headers=AGENT)
    assert r.status_code == 201, r.text
    return r.json()


def _by_tag(shown: Any) -> dict[str, Any]:
    return {row["tag"]: row for row in shown["inputs"]}


def _route_tags(route: str) -> list[str]:
    """The tags of the rows a classified company on ``route`` lists, in the page's order: the
    Stage, the Moat class, the two rates and the route's inputs."""
    return [tag for tag, _ in ROWS if tag == "moat" or route in TAGS[tag].routes]


def _applied(client: TestClient, symbol: str = "AAPL") -> list[tuple[int, str]]:
    found = client.get(f"/api/companies/{symbol}/overrides").json()["overrides"]
    return [(o["id"], o["state"]) for o in found]


def _snapshot(db_path: Path, result: ValuationResult) -> int:
    with closing(connect(db_path)) as conn:
        return insert_snapshot(conn, result, 1, clock=lambda: CREATED)


def test_the_read_is_a_trial_with_no_change(client: TestClient) -> None:
    assert _read(client) == _trial(client, {})


TWO = [
    {"tag": "rate.required_return", "value": 0.10},
    {"tag": "growth.belief", "value": 0.06, "reason": "Capex guide"},
]


def test_a_trial_moves_the_value_and_writes_nothing(
    client: TestClient, db_path: Path, policy: Policy
) -> None:
    before = _dump(db_path)
    shown = _trial(client, {"set": TWO})
    assert _dump(db_path) == before
    assert shown["value"]["mechanical"] == _read(client)["value"]["mechanical"]
    assert _dump(db_path) == before
    assert shown["value"]["reviewed"] != shown["value"]["mechanical"]
    assert [line["name"] for line in shown["bridge"]] == ["Hurdle rate", "Long-term growth"]
    assert all(line["principal"] == "owner" for line in shown["bridge"])
    by_tag = _by_tag(shown)
    assert by_tag["rate.required_return"]["fairband"] == policy.required_return
    assert by_tag["rate.required_return"]["inForce"] == 0.10
    assert (
        by_tag["growth.belief"]["unsaved"] is True and by_tag["growth.belief"]["override"] is None
    )
    assert shown["steps"]["value"] == shown["value"]["reviewed"]


def test_a_refused_value_is_named_and_left_out(client: TestClient) -> None:
    shown = _trial(client, {"set": [{"tag": "growth.belief", "value": 0.61}]})
    assert shown["refused"] == [
        {"tag": "growth.belief", "name": "Long-term growth", "sentence": BELIEF_RANGE}
    ]
    assert shown["value"] == _read(client)["value"]


def test_the_trial_s_value_is_the_engine_s(
    client: TestClient,
    stored_inputs: dict[str, CompanyInputs],
    results: dict[str, ValuationResult],
    policy: Policy,
) -> None:
    """The first trial's reviewed value and bridge are ``review_company``'s on AAPL's inputs under
    the two owner's overrides, from the mechanical result, on the app's day."""
    shown = _trial(client, {"set": TWO})
    rate, belief = OWNER("rate.required_return", 0.10), OWNER("growth.belief", 0.06)
    review = review_company(
        stored_inputs["AAPL"],
        universe_deciles(),
        policy,
        NOW.date(),
        [rate, belief],
        results["AAPL"],
    )
    assert shown["value"]["reviewed"] == review.result.value
    assert [(x["old"], x["new"], x["delta"]) for x in shown["bridge"]] == [
        (line.old, line.new, line.delta) for line in review.bridge
    ]
    assert [line["overrideId"] for line in shown["bridge"]] == [None, None]


def test_the_read_lists_the_route_s_inputs_with_who_set_each(
    client: TestClient, results: dict[str, ValuationResult], policy: Policy
) -> None:
    """AAPL with an agent's long-term growth: the Stage, the Moat class, the two rates and the
    Mature Growth route's inputs in the page's order, each with its name, its line, its group,
    its unit and range, Fairband's figure and the figure in force, and the agent's override on
    its row and on its bridge line."""
    made = _post(client, BELIEF_8)["override"]
    mechanical = results["AAPL"]
    assert mechanical.price is not None and mechanical.price_date is not None
    shown = _read(client)
    assert (shown["symbol"], shown["dataDate"]) == ("AAPL", mechanical.data_date.isoformat())
    assert shown["snapshot"] == {
        "id": made["snapshotId"],
        "price": mechanical.price,
        "priceDate": mechanical.price_date.isoformat(),
        "currency": "USD",
        "fxRate": 1.0,
    }
    belief_low, belief_high = policy.override_ranges["growth.belief"]
    ntm_low, ntm_high = policy.override_ranges["earnings.ntm"]
    pay_low, _ = policy.override_ranges["earnings.sbc"]
    assert shown["stage"] == {
        "classified": "Mature Growth",
        "inForce": "Mature Growth",
        "route": "mature-growth",
        "routeName": "Mature Growth",
    }
    assert (shown["moat"]["class"], shown["moat"]["source"], shown["moat"]["changed"]) == (
        "Wide",
        "file",
        False,
    )
    assert [row["tag"] for row in shown["inputs"]] == _route_tags("mature-growth")
    by_tag = _by_tag(shown)
    found = current_reading(mechanical, "growth.belief")
    assert by_tag["growth.belief"] == {
        "tag": "growth.belief",
        "name": "Long-term growth",
        "line": "Yearly earnings growth after the analysts' years.",
        "group": "Growth",
        "rare": False,
        "unit": "ratio",
        "words": None,
        "range": {"low": belief_low, "high": belief_high, "lowOpen": False},
        "fairband": found,
        "inForce": 0.08,
        "override": {
            "id": made["id"],
            "principal": "agent",
            "actor": "claude-opus-5-5",
            "at": NOW.isoformat(),
            "reason": "guidance raised",
            "lifetime": "lasting",
        },
        "unsaved": False,
        "follows": False,
    }
    assert by_tag["moat"] == {
        "tag": "moat",
        "name": "Moat class",
        "line": "Sets the runway years and the margin of safety.",
        "group": "Company",
        "rare": False,
        "unit": "class",
        "words": ["None", "Narrow", "Wide"],
        "range": None,
        "fairband": None,
        "inForce": "Wide",
        "override": None,
        "unsaved": False,
        "follows": False,
    }
    stage = by_tag["phase"]
    assert (stage["words"], stage["fairband"], stage["inForce"]) == (
        list(PHASES),
        "Mature Growth",
        "Mature Growth",
    )
    assert (by_tag["earnings.ntm"]["group"], by_tag["earnings.ntm"]["unit"]) == (
        "Earnings, next twelve months",
        "USD a share",
    )
    assert by_tag["earnings.ntm"]["range"] == {"low": ntm_low, "high": ntm_high, "lowOpen": True}
    # the stock pay's upper end stands for no bound
    assert by_tag["earnings.sbc"]["range"] == {"low": pay_low, "high": None, "lowOpen": False}
    assert [tag for tag, row in by_tag.items() if row["rare"]] == [
        "earnings.nri_gap",
        "earnings.sbc",
        "earnings.sbc_basis",
    ]
    assert by_tag["rate.terminal_growth"]["inForce"] == by_tag["rate.terminal_growth"]["fairband"]
    assert by_tag["return.runway"]["inForce"] == current_reading(mechanical, "return.runway")
    [line] = shown["bridge"]
    assert line == {
        "tag": "growth.belief",
        "name": "Long-term growth",
        "old": found,
        "new": 0.08,
        "unit": "ratio",
        "delta": pytest.approx(shown["value"]["reviewed"] - mechanical.value),
        "refusal": None,
        "principal": "agent",
        "actor": "claude-opus-5-5",
        "reason": "guidance raised",
        "overrideId": made["id"],
    }
    assert shown["value"]["mechanical"] == mechanical.value
    # the steps' keys are camelCase to the last level, year 1's and each year's (ruling R1)
    steps = shown["steps"]
    assert {"fxRate", "chargeOff", "valueInCurrency", "noGrowthValue"} <= set(steps)
    assert {"ntmEps", "stockPay", "oneTime", "cycleGap"} <= set(steps["year1"])
    assert isinstance(steps["years"], list)
    assert {"growthSource", "paidSource", "returnOnCapital", "valueToday"} <= set(steps["years"][0])
    keys = [*steps, *steps["year1"], *(key for year in steps["years"] for key in year)]
    assert not [key for key in keys if "_" in key]
    made_review = client.get("/api/companies/AAPL/reviews/latest").json()
    assert shown["flags"] == made_review["result"]["flags"] != []
    assert shown["value"]["reviewed"] == made_review["value"]
    assert (shown["refused"], shown["leftOut"], shown["ended"]) == ([], [], [])


def test_a_typed_pair_that_fails_is_refused_and_left_out(client: TestClient) -> None:
    rates = [
        {"tag": "rate.required_return", "value": 0.04},
        {"tag": "rate.terminal_growth", "value": 0.05},
    ]
    shown = _trial(client, {"set": rates})
    assert shown["refused"] == [
        {"tag": "rate.required_return", "name": "Hurdle rate", "sentence": PAIR},
        {"tag": "rate.terminal_growth", "name": "Terminal growth", "sentence": PAIR},
    ]
    read = _read(client)
    assert (shown["value"], shown["bridge"], shown["leftOut"]) == (read["value"], [], [])
    assert shown["inputs"] == read["inputs"]


def test_a_stage_change_lists_the_new_route_s_inputs(
    client: TestClient, db_path: Path, stored_inputs: dict[str, CompanyInputs], policy: Policy
) -> None:
    """AAPL with an agent's long-term growth, put in Mature Stable by a trial: the list is Mature
    Stable's, the growth the new route does not read is left out and named, and the value is the
    engine's under the stage change alone. The trial writes nothing: the store still holds the
    growth applied. A change of an input the route in force does not read is left out
    unjudged."""
    belief = _post(client, BELIEF_8)["override"]["id"]
    before = _dump(db_path)
    shown = _trial(client, {"set": [{"tag": "phase", "value": "Mature Stable"}]})
    assert _dump(db_path) == before
    assert shown["stage"] == {
        "classified": "Mature Growth",
        "inForce": "Mature Stable",
        "route": "mature-stable",
        "routeName": "Mature Stable",
    }
    assert shown["leftOut"] == [{"tag": "growth.belief", "name": "Long-term growth"}]
    assert [row["tag"] for row in shown["inputs"]] == _route_tags("mature-stable")
    stage = _by_tag(shown)["phase"]
    assert (stage["fairband"], stage["inForce"], stage["unsaved"]) == (
        "Mature Growth",
        "Mature Stable",
        True,
    )
    assert _by_tag(shown)["earnings.cycle_gap"]["group"] == "Earnings"
    phase = OWNER("phase", "Mature Stable")
    alone = value_company(
        stored_inputs["AAPL"], universe_deciles(), policy, NOW.date(), {"phase": phase}
    )
    assert alone.value is not None and shown["value"]["reviewed"] == alone.value
    assert [(x["tag"], x["principal"]) for x in shown["bridge"]] == [("phase", "owner")]
    assert shown["steps"]["route"] == "mature-stable"
    assert {"netIncome", "afterOneTime", "marginScaled"} <= set(shown["steps"]["year1"])  # R1
    assert _applied(client) == [(belief, "applied")]
    # Mature Growth reads no target margin: the change is not judged, so its range is not read
    unread = _trial(client, {"set": [{"tag": "margin.target", "value": 9.0}]})
    assert (unread["refused"], unread["leftOut"]) == (
        [],
        [{"tag": "margin.target", "name": "Target margin"}],
    )
    assert unread["value"] == _read(client)["value"]


def test_a_reset_takes_an_override_out_of_the_calculation(
    client: TestClient, db_path: Path
) -> None:
    """An agent's override named in ``reset`` is out of the calculation and its row reads no
    override, while the trial writes nothing and the store still holds it applied; a reset of an
    input with no override changes nothing."""
    belief = _post(client, BELIEF_8)["override"]["id"]
    read = _read(client)
    assert read["value"]["reviewed"] != read["value"]["mechanical"]
    before = _dump(db_path)
    shown = _trial(client, {"reset": ["growth.belief"]})
    assert _dump(db_path) == before
    row = _by_tag(shown)["growth.belief"]
    assert (row["override"], row["unsaved"], row["inForce"]) == (None, False, row["fairband"])
    assert shown["bridge"] == [] and shown["value"]["reviewed"] == shown["value"]["mechanical"]
    assert _applied(client) == [(belief, "applied")]
    assert _trial(client, {"reset": ["return.runway"]}) == read


def test_a_changed_moat_class_moves_the_mechanical_value(
    client: TestClient, db_path: Path, stored_inputs: dict[str, CompanyInputs], policy: Policy
) -> None:
    """Narrow in place of AAPL's Wide: the mechanical value is the engine's on the inputs with the
    class Narrow, the owner's as of the day, and the levels are on Narrow's margin of safety. The
    trial writes nothing, no moat write and no revalue. The class in force is no change."""
    read = _read(client)
    before = _dump(db_path)
    shown = _trial(client, {"moat": "Narrow"})
    assert _dump(db_path) == before
    narrow = value_company(
        judged_moat(stored_inputs["AAPL"], "Narrow", "owner", NOW),
        universe_deciles(),
        policy,
        NOW.date(),
    )
    assert narrow.value is not None
    assert shown["value"]["mechanical"] == shown["value"]["reviewed"] == narrow.value
    assert shown["value"]["mechanical"] != read["value"]["mechanical"]
    levels = levels_for(narrow.value, "Narrow", policy)
    assert shown["value"]["levels"] == {
        "buy": levels.buy,
        "fairLow": levels.fair_low,
        "fairHigh": levels.fair_high,
        "trim": levels.trim,
    }
    assert shown["snapshot"]["price"] == narrow.price  # the snapshot's price, the inputs' too
    assert shown["value"]["priceToValue"] == pytest.approx(
        shown["snapshot"]["price"] / narrow.value
    )
    assert shown["moat"] == {
        "class": "Narrow",
        "source": "owner",
        "actor": None,
        "judgedOn": NOW.date().isoformat(),
        "reason": None,
        "changed": True,
    }
    moat = _by_tag(shown)["moat"]
    assert (moat["inForce"], moat["unsaved"], moat["override"]) == ("Narrow", True, None)
    assert _trial(client, {"moat": "Wide"}) == read


def test_the_runway_return_follows_an_own_hurdle_rate(
    client: TestClient,
    db_path: Path,
    stored_inputs: dict[str, CompanyInputs],
    policy: Policy,
) -> None:
    """AAPL earning less on its capital, its NOPAT × 0.3 as ``tests/engine/test_roic.py`` builds a
    floored return: its runway return is its own measure, above the policy's hurdle rate and
    under 15%. Under an own hurdle rate of 15% the engine reads another return, at or above that
    floor, with no override on it, so its row follows the rate: the figure in force is the
    engine's reading on the calculation's result."""
    aapl = stored_inputs["AAPL"]
    low = tuple(replace(y, operating_income=y.operating_income * 0.3) for y in aapl.capital_years)
    inputs = replace(aapl, capital_years=low)
    result = value_company(inputs, universe_deciles(), policy, TODAY)
    _snapshot(db_path, result)
    stored_inputs["AAPL"] = inputs
    found = current_reading(result, "return.runway")
    assert isinstance(found, float) and policy.required_return < found < 0.15
    assert not any(row["follows"] for row in _read(client)["inputs"])
    shown = _trial(client, {"set": [{"tag": "rate.required_return", "value": 0.15}]})
    row = _by_tag(shown)["return.runway"]
    assert (row["follows"], row["override"], row["unsaved"]) == (True, None, False)
    review = review_company(
        inputs,
        universe_deciles(),
        policy,
        NOW.date(),
        [OWNER("rate.required_return", 0.15)],
        result,
    )
    in_force = current_reading(review.result, "return.runway")
    assert isinstance(in_force, float) and in_force >= 0.15
    assert (row["fairband"], row["inForce"]) == (found, in_force)
    assert [r["tag"] for r in shown["inputs"] if r["follows"]] == ["return.runway"]


def test_no_other_row_follows_a_rate(
    client: TestClient, db_path: Path, results: dict[str, ValuationResult]
) -> None:
    """Spec 5.8 marks one input as following the rate, the runway return (ruling R6): a row whose
    figure in force moves with another override, or that a refused review does not read, does not
    follow it. On HGCO's revenue route the growth held after year 3 reads the year 3 step where no
    cap holds it, so it moves with a step below the cap; and HGCO held in the owner's stage Mature
    Growth, which refuses, with the owner's hurdle rate reads no figure in force on its rows."""
    step = current_reading(results["HGCO"], "path.step_3")
    hold = current_reading(results["HGCO"], "path.hold")
    assert isinstance(step, float) and isinstance(hold, float)
    sets = [
        {"tag": "rate.required_return", "value": 0.10},
        {"tag": "path.step_3", "value": hold - 0.05},  # below the cap, so the hold reads it
    ]
    shown = _trial(client, {"set": sets}, "HGCO")
    row = _by_tag(shown)["path.hold"]
    assert row["override"] is None and row["inForce"] != row["fairband"]  # it moved with the step
    assert row["follows"] is False
    owners_override(db_path, "HGCO", "phase", "Mature Growth")
    owners_override(db_path, "HGCO", "rate.required_return", 0.10)
    held = _read(client, "HGCO")
    assert held["value"]["reviewed"] is None
    assert [r["tag"] for r in held["inputs"] if r["follows"]] == []


@pytest.mark.parametrize(
    ("symbol", "phase", "names"),
    [
        ("HGCO", "Mature Growth", ["Earnings growth, year 2", "Earnings growth, year 3"]),
        ("AAPL", "High Growth", ["Revenue growth, year 2", "Revenue growth, year 3"]),
    ],
)
def test_a_step_read_in_another_meaning_is_read_under_the_stage(
    client: TestClient,
    stored_inputs: dict[str, CompanyInputs],
    results: dict[str, ValuationResult],
    policy: Policy,
    symbol: str,
    phase: str,
    names: list[str],
) -> None:
    """Ruling R5: a consensus step is the earnings growth on Mature Growth and the revenue growth on
    a revenue route, so after a stage change between them the mechanical route does not read it
    in its new meaning: Fairband's figure is the engine's reading under the stage change alone,
    which the row also reads in force, so Reset gives back the figure shown."""
    shown = _trial(client, {"set": [{"tag": "phase", "value": phase}]}, symbol)
    staged = value_company(
        stored_inputs[symbol],
        universe_deciles(),
        policy,
        NOW.date(),
        {"phase": OWNER("phase", phase)},
    )
    rows = [_by_tag(shown)[tag] for tag in ("path.step_2", "path.step_3")]
    assert [row["name"] for row in rows] == names
    for row in rows:
        assert row["fairband"] == current_reading(staged, row["tag"])
        assert row["fairband"] != current_reading(results[symbol], row["tag"])
        assert row["inForce"] == row["fairband"]


def test_a_refusal_reads_with_its_sentence_and_no_steps(
    client: TestClient,
    db_path: Path,
    stored_inputs: dict[str, CompanyInputs],
    policy: Policy,
) -> None:
    """Review Focus 4: HGCO put in Mature Growth by the owner's stored stage, which the route
    refuses; AAL, refused; and a Start-up company: each reads 200 with no reviewed value, the
    refusal's sentence and no steps. An unclassified company lists the Stage row alone."""
    owners_override(db_path, "HGCO", "phase", "Mature Growth")
    start_up = start_up_inputs()
    _snapshot(db_path, value_company(start_up, universe_deciles(), policy, TODAY))
    stored_inputs["SUCO"] = start_up
    aapl = stored_inputs["AAPL"]
    unclassified = replace(aapl, symbol="UNCL", series=aapl.series[:1])
    _snapshot(db_path, value_company(unclassified, universe_deciles(), policy, TODAY))
    stored_inputs["UNCL"] = unclassified
    for symbol, refusal in (
        ("HGCO", "no positive forward anchor"),
        ("AAL", "no target margin: 0 mature peers"),
        ("SUCO", "Start-up: no value by design"),
        ("UNCL", "fewer than two fiscal years"),
    ):
        shown = _read(client, symbol)
        value = shown["value"]
        assert (value["reviewed"], value["refusal"], shown["steps"]) == (None, refusal, None)
        assert value["levels"] == dict.fromkeys(("buy", "fairLow", "fairHigh", "trim"))
        assert (value["priceToValue"], value["designation"]) == (None, None)
    hgco = _read(client, "HGCO")
    assert (hgco["stage"]["inForce"], hgco["stage"]["route"]) == ("Mature Growth", "mature-growth")
    assert [row["tag"] for row in hgco["inputs"]] == _route_tags("mature-growth")
    assert [row["tag"] for row in _read(client, "SUCO")["inputs"]] == _route_tags("start-up")
    unclassified_read = _read(client, "UNCL")
    assert [row["tag"] for row in unclassified_read["inputs"]] == ["phase"]
    assert (unclassified_read["stage"]["route"], unclassified_read["stage"]["routeName"]) == (
        None,
        None,
    )


def test_a_value_of_any_kind_is_judged_by_the_rules(client: TestClient) -> None:
    """Review Focus 5: a value the parser takes, of any kind, is judged by the input's rule and
    refused with its sentence, 200; the same input twice in ``set``, or in ``set`` and ``reset``,
    is a 400."""
    read = _read(client)
    for value in (True, None, [1], "abc"):
        shown = _trial(client, {"set": [{"tag": "growth.belief", "value": value}]})
        assert shown["refused"] == [
            {"tag": "growth.belief", "name": "Long-term growth", "sentence": BELIEF_RANGE}
        ], value
        assert shown["value"] == read["value"]
    belief = {"tag": "growth.belief", "value": 0.06}
    for body in ({"set": [belief, belief]}, {"set": [belief], "reset": ["growth.belief"]}):
        r = client.post("/api/companies/AAPL/valuation/trial", json=body, headers=HEADER)
        assert (r.status_code, r.json()) == (400, {"detail": ONE_VALUE})


def test_a_company_with_no_snapshot_or_a_store_that_moved_is_refused(
    client: TestClient, stored_inputs: dict[str, CompanyInputs]
) -> None:
    """The calculation's 404 and its two 409s, each with its sentence, on the read and the
    trial."""
    for r in (
        client.get("/api/companies/NONE/page/valuation"),
        client.post("/api/companies/NONE/valuation/trial", json={}, headers=HEADER),
    ):
        assert (r.status_code, r.json()) == (404, {"detail": "no snapshot for NONE"})
    hgco = stored_inputs["HGCO"]
    peers = tuple(replace(p, margin=0.25) if p.symbol == "PEER2" else p for p in hgco.peers)
    stored_inputs["HGCO"] = replace(hgco, peers=peers)  # the peers' median margin moves
    snapshot_id = client.get("/api/companies/HGCO").json()["snapshot"]["id"]
    moved = f"the store moved since snapshot {snapshot_id}: run a revalue"
    for r in (
        client.get("/api/companies/HGCO/page/valuation"),
        client.post("/api/companies/HGCO/valuation/trial", json={}, headers=HEADER),
    ):
        assert (r.status_code, r.json()) == (409, {"detail": moved})
    saved = client.put("/api/settings", json={"changes": {"terminal_growth": 0.04}}, headers=HEADER)
    assert saved.status_code == 200, saved.text
    for r in (
        client.get("/api/companies/AAPL/page/valuation"),
        client.post("/api/companies/AAPL/valuation/trial", json={}, headers=HEADER),
    ):
        assert (r.status_code, r.json()) == (409, {"detail": "settings changed: run a revalue"})


def test_a_linked_ticker_reads_its_company(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-12-02 share classes, 5.10: asked under AAPL.B, the read and a trial are AAPL's,
    named by the main ticker, but the head's quote, which is the page's own ticker's."""
    with closing(connect(db_path)) as conn, transaction(conn):
        # the helper stores the universe deciles under the full refresh, as stored_inputs did
        conn.execute("DELETE FROM deciles")
        add_linked_ticker(conn, policy, results)
    linked, main = _read(client, "AAPL.B"), _read(client)
    assert linked["symbol"] == "AAPL" and linked["quote"]["price"] == PRICE_B
    assert {k: v for k, v in linked.items() if k != "quote"} == {
        k: v for k, v in main.items() if k != "quote"
    }
    assert _trial(client, {}, "AAPL.B") == linked
    moved = _trial(client, {"set": TWO}, "AAPL.B")
    assert moved["value"] == _trial(client, {"set": TWO})["value"]


def test_a_company_in_another_currency_reads_its_inputs_in_it(
    client: TestClient,
    db_path: Path,
    stored_inputs: dict[str, CompanyInputs],
    policy: Policy,
) -> None:
    """FXCO reports in SEK at its rate of SEK per USD (spec 2026-11-10 7.3): its money inputs
    carry the currency's unit and their ranges in it, the policy's dollar ends times the rate, a
    share count stays in shares, and the snapshot's rate is the answer's and the steps'."""
    inputs = fx_inputs()
    rate = inputs.fx_rate
    assert (inputs.currency, rate) == ("SEK", 8.0)  # the fixture's, so the ends stay whole
    _snapshot(db_path, value_company(inputs, universe_deciles(), policy, TODAY))
    stored_inputs["FXCO"] = inputs
    shown = _read(client, "FXCO")
    assert (shown["snapshot"]["currency"], shown["snapshot"]["fxRate"]) == ("SEK", rate)
    assert (shown["steps"]["currency"], shown["steps"]["fxRate"]) == ("SEK", rate)
    by_tag = _by_tag(shown)
    ntm, pay, count = by_tag["earnings.ntm"], by_tag["earnings.sbc"], by_tag["shares.diluted"]
    ntm_low, ntm_high = policy.override_ranges["earnings.ntm"]
    pay_low, _ = policy.override_ranges["earnings.sbc"]
    count_low, count_high = policy.override_ranges["shares.diluted"]
    in_sek = {"low": ntm_low * rate, "high": ntm_high * rate, "lowOpen": True}
    assert (ntm["unit"], ntm["range"]) == ("SEK a share", in_sek)
    assert (pay["unit"], pay["range"]) == (
        "SEK",
        {"low": pay_low * rate, "high": None, "lowOpen": False},
    )
    assert (count["unit"], count["range"]) == (
        "shares",
        {"low": count_low, "high": count_high, "lowOpen": True},
    )
    above = {"tag": "earnings.ntm", "value": ntm_high * rate + 1}
    shown = _trial(client, {"set": [above]}, "FXCO")
    ends = range_text(ntm_low * rate, ntm_high * rate, "USD a share", low_open=True, currency="SEK")
    assert shown["refused"] == [
        {
            "tag": "earnings.ntm",
            "name": "NTM earnings a share",
            "sentence": f"NTM earnings a share takes {ends}",
        }
    ]
    assert ends == "above 0 to 8,000 SEK a share"


def test_the_held_review_and_what_ended_since(client: TestClient, db_path: Path) -> None:
    """A company with no review holds none; after an agent's override the held value is the
    review's, made at the app's time, and the read gives the same value; once the system drops the
    override, as a refresh's drop test does, the read names it with its value and its reason."""
    first = _read(client)
    assert (first["held"], first["ended"]) == (None, [])
    made = _post(client, BELIEF_8)
    shown = _read(client)
    assert shown["held"] == {
        "value": made["review"]["value"],
        "madeAt": NOW.isoformat(),
        "same": True,
    }
    override_id = made["override"]["id"]
    dropped = {"id": override_id, "tag": "growth.belief", "reason": CHANGED, "at": NOW.isoformat()}
    with closing(connect(db_path)) as conn:
        drop_override(conn, override_id, CHANGED, NOW)
        held = held_row(conn, "AAPL")
        assert held is not None
        set_held_state(conn, replace(held, dropped=(dropped,)))
    shown = _read(client)
    assert shown["ended"] == [
        {
            "tag": "growth.belief",
            "name": "Long-term growth",
            "value": 0.08,
            "unit": "ratio",
            "reason": CHANGED,
            "at": NOW.isoformat(),
        }
    ]
    assert shown["held"]["value"] == made["review"]["value"] and shown["held"]["same"] is False
    assert shown["value"]["reviewed"] == shown["value"]["mechanical"]
