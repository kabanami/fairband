"""The Valuation tab's read, trial and Save (spec 2026-12-05 valuation tab, 5.7 and 5.8), on the
database of ``conftest.py``: AAPL (the Mature Growth golden, Wide in the moat table), AAL (Young
Growth, refused for its target margin) and HGCO (High Growth, on the revenue-growth route), each
with one snapshot. The routes build each company's inputs as the conftest valued them
(``support.web_app.stored_inputs``). Neither the read nor the trial writes: ``_dump`` reads every
row of each table a write could touch, and a Save that is refused leaves each as it was. A Save
that changes the moat class values the company again inside the request: there the routes and the
revalue build the inputs on the company's row of the moat table (``on_the_table_row``), as
``test_moat_api`` builds them."""

import re
import sqlite3
from contextlib import closing
from dataclasses import fields, replace
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic.alias_generators import to_camel
from support import revenue_cases
from support import valuation_answers as answers
from support import valuation_answers_revenue as revenue_answers
from support.engine_companies import (
    decline_inputs,
    fx_inputs,
    judged_moat,
    start_up_inputs,
    universe_deciles,
)
from support.owner import OWNER
from support.page import NODE, STATIC, classed, elements, node, text
from support.share_classes import PRICE_B, add_linked_ticker
from support.valuation_panel import money
from support.web import CREATED, HEADER, NOW, TODAY
from support.web_app import owners_override, record_review

from fairband.engine import METHOD_VERSION
from fairband.engine.classifier import Deciles
from fairband.engine.held import trailing_end_of
from fairband.engine.levels import levels_for, standing_for
from fairband.engine.overrides import PHASES, TAGS, current_reading, range_text
from fairband.engine.review import review_company
from fairband.engine.route import CompanyInputs, value_company
from fairband.engine.steps_revenue import (
    DeclineSteps,
    DeclineYear,
    RevenueGrowthSteps,
    RevenueGrowthYear,
    StartUpSteps,
    StartUpYear,
)
from fairband.engine.types import ValuationResult
from fairband.policy import Policy
from fairband.policy.tax import TaxTable
from fairband.refresh import reviews, run
from fairband.refresh.inputs import with_table_moat
from fairband.refresh.reviews import CHANGED
from fairband.store.db import connect, transaction
from fairband.store.ledger import LedgerRow, entries
from fairband.store.moat import moat_row
from fairband.store.overrides import drop_override
from fairband.store.refreshes import create_refresh, current_refresh
from fairband.store.reviews import held_row, reviews_for, set_held_state
from fairband.store.snapshots import SnapshotRow, insert_snapshot, latest_snapshot
from fairband.web import reviews_api, valuation_api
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
STEP_2 = BELIEF_8 | {"tag": "path.step_2", "new": 0.07}
# An agent's year 3 step on Mature Growth, an earnings growth (the final review's probe P30).
STEP_3_EPS = BELIEF_8 | {"tag": "path.step_3", "new": 0.02, "reason": "EPS growth slows"}
HIGH = {"tag": "phase", "value": "High Growth"}
TO_REVENUE = "the revenue-growth route reads the input in another meaning"
TO_MATURE = "the Mature Growth route reads the input in another meaning"
BELIEF_RANGE = "Long-term growth takes −20% to 60%"
PAIR = "The hurdle rate stays above the terminal growth"
ONE_VALUE = "one value for each input"
OWNERS_SAVE = "saving a valuation is the owner's"
DATA_MOVED = "the data moved since the tab calculated"
RESET = "reset by the owner"
RUNNING = "a refresh is running: set the class when it ends"
AGENTS_WRITE = "an override here is an agent's write: the owner saves on the Valuation tab"
OFF_STABLE = "the Mature Stable route does not read the input"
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
        "overrides": [made["id"]],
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


def test_a_refusal_before_the_arithmetic_reads_with_no_steps(
    client: TestClient,
    db_path: Path,
    stored_inputs: dict[str, CompanyInputs],
    policy: Policy,
) -> None:
    """Review Focus 4 and spec 2026-12-07 valuation tab part 2, 5.1: HGCO put in Mature Growth by
    the owner's stored stage, which the route refuses; AAL, refused; an unclassified company; and
    a Start-up company: each reads 200 with no reviewed value, no levels and the refusal's
    sentence. The first three are refused before their arithmetic and carry no steps; the
    Start-up's carry what its price needs. An unclassified company lists the Stage row alone."""
    owners_override(db_path, "HGCO", "phase", "Mature Growth")
    start_up = start_up_inputs()
    _snapshot(db_path, value_company(start_up, universe_deciles(), policy, TODAY))
    stored_inputs["SUCO"] = start_up
    aapl = stored_inputs["AAPL"]
    unclassified = replace(aapl, symbol="UNCL", series=aapl.series[:1])
    _snapshot(db_path, value_company(unclassified, universe_deciles(), policy, TODAY))
    stored_inputs["UNCL"] = unclassified
    routes: dict[str, str | None] = {}
    for symbol, refusal in (
        ("HGCO", "no positive forward anchor"),
        ("AAL", "no target margin: 0 mature peers"),
        ("SUCO", "Start-up: no value by design"),
        ("UNCL", "fewer than two fiscal years"),
    ):
        shown = _read(client, symbol)
        value = shown["value"]
        assert (value["reviewed"], value["refusal"]) == (None, refusal)
        assert value["levels"] == dict.fromkeys(("buy", "fairLow", "fairHigh", "trim"))
        assert (value["priceToValue"], value["designation"]) == (None, None)
        routes[symbol] = None if shown["steps"] is None else shown["steps"]["route"]
    assert routes == {"HGCO": None, "AAL": None, "SUCO": "start-up", "UNCL": None}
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


def _store(
    db_path: Path, stored_inputs: dict[str, CompanyInputs], policy: Policy, inputs: CompanyInputs
) -> None:
    """Store ``inputs``' company: its snapshot, valued on the universe deciles, and the inputs the
    routes build for it."""
    _snapshot(db_path, value_company(inputs, universe_deciles(), policy, TODAY))
    stored_inputs[inputs.symbol] = inputs


# The record of each route on revenue and the record of one of its years (``engine.steps_revenue``).
RECORDS: dict[str, tuple[type, type]] = {
    "revenue-growth": (RevenueGrowthSteps, RevenueGrowthYear),
    "decline": (DeclineSteps, DeclineYear),
    "start-up": (StartUpSteps, StartUpYear),
}


def _camel(kind: type) -> set[str]:
    """The keys the answer gives a record of ``kind``: its fields' names, camelCase."""
    names = {to_camel(f.name) for f in fields(kind)}
    assert all(re.fullmatch("[a-z][A-Za-z0-9]*", name) for name in names), names
    return names


def test_the_answer_carries_the_steps_of_each_route(
    client: TestClient,
    db_path: Path,
    stored_inputs: dict[str, CompanyInputs],
    policy: Policy,
) -> None:
    """Spec 2026-12-07 valuation tab part 2, 5.1: HGCO's revenue-growth result, Decline Co's
    (``DCCO``) and Start-up Co's (``SUCO``) carry the steps of their route: a valued record whose
    last step is the reviewed value, and what the Start-up's price needs, a revenue. Every key of
    each record, of each of its years too, is camelCase, and ``years`` is a list: an empty one
    for a Start-up whose net cash covers its price (``SUNC``), which needs no revenue."""
    net_cash = replace(revenue_cases.start_up_net_cash(), symbol="SUNC")
    for inputs in (decline_inputs(), start_up_inputs(), net_cash):
        _store(db_path, stored_inputs, policy, inputs)
    found = {symbol: _read(client, symbol) for symbol in ("HGCO", "DCCO", "SUCO")}
    assert {symbol: a["steps"]["route"] for symbol, a in found.items()} == {
        "HGCO": "revenue-growth",
        "DCCO": "decline",
        "SUCO": "start-up",
    }
    sunc = _read(client, "SUNC")["steps"]
    assert (sunc["route"], sunc["needs"], sunc["years"]) == ("start-up", "net-cash", [])
    for symbol in ("HGCO", "DCCO"):
        steps, value = found[symbol]["steps"], found[symbol]["value"]
        assert value["reviewed"] is not None, symbol
        assert (steps["valued"], steps["value"]) == (True, value["reviewed"]), symbol
    suco = found["SUCO"]
    assert (suco["value"]["reviewed"], suco["steps"]["needs"]) == (None, "revenue")
    for answer in found.values():
        steps = answer["steps"]
        record, year = RECORDS[steps["route"]]
        assert set(steps) == _camel(record)
        assert isinstance(steps["years"], list) and steps["years"]
        for each in steps["years"]:
            assert set(each) == _camel(year)


def test_a_trial_that_refuses_the_value_keeps_the_steps(client: TestClient, db_path: Path) -> None:
    """Spec 2026-12-07 valuation tab part 2, 5.1 (D2): on HGCO a trial of a target margin of −5%
    is refused for its value, and the answer keeps the steps to a figure at or below zero, not
    valued; a trial of 30% after it values again, its last step the reviewed value. Neither
    writes: the read after both is the read before, valued."""
    before, read = _dump(db_path), _read(client, "HGCO")
    loss = _trial(client, {"set": [{"tag": "margin.target", "value": -0.05}]}, "HGCO")
    value, steps = loss["value"], loss["steps"]
    assert (value["reviewed"], value["refusal"]) == (
        None,
        "value not positive under the reinvestment charge",
    )
    assert (steps["route"], steps["valued"]) == ("revenue-growth", False)
    assert steps["value"] <= 0
    rich = _trial(client, {"set": [{"tag": "margin.target", "value": 0.30}]}, "HGCO")
    assert rich["value"]["reviewed"] is not None
    assert (rich["steps"]["valued"], rich["steps"]["value"]) == (True, rich["value"]["reviewed"])
    after = _read(client, "HGCO")
    assert after == read and after["steps"]["valued"] is True
    assert after["steps"]["value"] == after["value"]["reviewed"]
    assert _dump(db_path) == before


def test_a_trial_that_turns_a_refused_value_positive_carries_valued(
    client: TestClient, db_path: Path
) -> None:
    """HGCO under the owner's stored target margin of −5%: the read is refused for its value and
    its steps end at or below zero, not valued; a trial of 30% values it, and its steps carry
    valued and the reviewed value."""
    owners_override(db_path, "HGCO", "margin.target", -0.05)
    read = _read(client, "HGCO")
    assert (read["value"]["reviewed"], read["value"]["refusal"]) == (
        None,
        "value not positive under the reinvestment charge",
    )
    assert read["steps"]["valued"] is False and read["steps"]["value"] <= 0
    rich = _trial(client, {"set": [{"tag": "margin.target", "value": 0.30}]}, "HGCO")
    assert rich["value"]["reviewed"] is not None
    assert rich["steps"]["valued"] is True
    assert rich["steps"]["value"] == rich["value"]["reviewed"]


def test_a_trial_of_a_wide_moat_on_a_route_on_revenue_carries_its_steps(
    client: TestClient,
    db_path: Path,
    stored_inputs: dict[str, CompanyInputs],
    policy: Policy,
) -> None:
    """HGCO and Decline Co (``DCCO``) tried on a Wide moat, as the owner's class on the tab: the
    answer carries the route's own steps, its last step the reviewed value, and HGCO's record is
    on the Wide moat; the run-off reads no moat, and its record names none. A Wide moat's rule of
    the mature routes reads nothing of theirs."""
    _store(db_path, stored_inputs, policy, decline_inputs())
    for symbol, route in (("HGCO", "revenue-growth"), ("DCCO", "decline")):
        wide = _trial(client, {"moat": "Wide"}, symbol)
        steps = wide["steps"]
        assert wide["moat"]["class"] == "Wide", symbol
        assert (steps["route"], steps["valued"]) == (route, True), symbol
        assert steps["value"] == wide["value"]["reviewed"], symbol
        assert steps.get("moat") == ("Wide" if route == "revenue-growth" else None), symbol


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
    """Spec 2026-12-02 share classes, 5.10, and ruling R10: asked under AAPL.B, the read and a
    trial are AAPL's, named by the main ticker and resting on its snapshot, but the head's quote,
    the price, its date, and price ÷ value with its word, which are the page's own ticker's: its
    latest snapshot's price, as the Screen's row of AAPL.B reads it. The values and the levels
    are the company's, and the main ticker's answer is at its own price."""
    with closing(connect(db_path)) as conn, transaction(conn):
        # the helper stores the universe deciles under the full refresh, as stored_inputs did
        conn.execute("DELETE FROM deciles")
        add_linked_ticker(conn, policy, results)
        own, company = latest_snapshot(conn, "AAPL.B"), latest_snapshot(conn, "AAPL")
    assert own is not None and own.price_date is not None and company is not None
    linked, main = _read(client, "AAPL.B"), _read(client)
    assert linked["symbol"] == "AAPL" and linked["quote"]["price"] == PRICE_B
    assert main["snapshot"]["price"] == company.price != PRICE_B
    assert linked["snapshot"] == main["snapshot"] | {
        "price": PRICE_B,
        "priceDate": own.price_date.isoformat(),
    }
    moat = main["moat"]["class"]

    def at(answer: dict[str, Any], price: float) -> dict[str, Any]:
        """The answer's value at ``price``: its price ÷ value and its word on the class in
        force."""
        standing = standing_for(answer["value"]["reviewed"], moat, price, policy)
        ratio = {"priceToValue": standing.price_to_value, "designation": standing.designation}
        return dict(answer["value"]) | ratio

    assert main["value"] == at(main, company.price)
    assert linked["value"] == at(main, PRICE_B)
    assert linked["value"]["priceToValue"] != main["value"]["priceToValue"]
    rest = ("quote", "snapshot", "value")
    assert {k: v for k, v in linked.items() if k not in rest} == {
        k: v for k, v in main.items() if k not in rest
    }
    assert _trial(client, {}, "AAPL.B") == linked
    moved, moved_main = _trial(client, {"set": TWO}, "AAPL.B"), _trial(client, {"set": TWO})
    assert moved["value"]["reviewed"] != main["value"]["reviewed"]
    assert moved["value"] == at(moved_main, PRICE_B)
    assert moved["snapshot"] == linked["snapshot"]
    assert moved_main["value"] == at(moved_main, company.price)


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


def _shapes(found: Any, at: str, into: dict[str, set[frozenset[str]]]) -> Any:
    """Each place of ``found`` that holds an object, by its path (``inputs[].override``), with the
    key sets the objects there have."""
    if isinstance(found, dict):
        into.setdefault(at, set()).add(frozenset(found))
        for key, value in found.items():
            _shapes(value, f"{at}.{key}" if at else key, into)
    elif isinstance(found, list):
        for item in found:
            _shapes(item, at + "[]", into)
    return into


def test_the_page_s_answers_have_the_server_s_keys(
    client: TestClient,
    db_path: Path,
    stored_inputs: dict[str, CompanyInputs],
    policy: Policy,
) -> None:
    """The page's tests draw the tab on ``support.valuation_answers``' answers and on
    ``support.valuation_answers_revenue``'s, each of them (each module's ``ALL``): each object in
    them has exactly the keys the server's answer gives at its place, so the two cannot drift.
    The server's answers hold each part: an agent's override and its bridge line, a held review, a
    refused value and the inputs a stage change leaves out, what ended since the review was made,
    a refusal with no steps, the Mature Stable route's steps, a company in another currency, and
    the steps of the revenue-growth, Decline and Start-up routes (HGCO, DCCO and SUCO), which the
    page's tests of those routes draw (spec 2026-12-07 valuation tab part 2, 8)."""
    server: dict[str, set[frozenset[str]]] = {}
    made = _post(client, BELIEF_8)
    _shapes(_read(client), "", server)
    stable = {"tag": "phase", "value": "Mature Stable"}
    _shapes(_trial(client, {"set": [stable, {"tag": "path.hold", "value": 0.1}]}), "", server)
    young = {"tag": "phase", "value": "Young Growth"}
    _shapes(_trial(client, {"set": [young, {"tag": "margin.target", "value": 9}]}), "", server)
    with closing(connect(db_path)) as conn:
        override_id = made["override"]["id"]
        drop_override(conn, override_id, CHANGED, NOW)
        held = held_row(conn, "AAPL")
        assert held is not None
        dropped = {
            "id": override_id,
            "tag": "growth.belief",
            "reason": CHANGED,
            "at": NOW.isoformat(),
        }
        set_held_state(conn, replace(held, dropped=(dropped,)))
    _shapes(_read(client), "", server)
    _shapes(_read(client, "AAL"), "", server)
    inputs = fx_inputs()
    _snapshot(db_path, value_company(inputs, universe_deciles(), policy, TODAY))
    stored_inputs["FXCO"] = inputs
    _shapes(_read(client, "FXCO"), "", server)
    for revenue in (decline_inputs(), start_up_inputs()):
        _store(db_path, stored_inputs, policy, revenue)
    for symbol in ("HGCO", "DCCO", "SUCO"):
        _shapes(_read(client, symbol), "", server)
    for place in ("inputs[].override", "bridge[]", "held", "ended[]", "refused[]", "leftOut[]"):
        assert place in server, place
    assert server["steps"] and server[""] and len(server["steps.year1"]) == 2
    # a record and a year of each kind: the two mature routes' one and those of the three on revenue
    assert (len(server["steps"]), len(server["steps.years[]"])) == (4, 4)
    for answer in (*answers.ALL, *revenue_answers.ALL):
        mine = _shapes(answer, "", {})
        assert set(mine) <= set(server), set(mine) - set(server)
        for place, keys in mine.items():
            assert keys <= server[place], place


STEPS_SCRIPTS = (
    STATIC / "company.js",
    STATIC / "company_valuation.js",
    STATIC / "company_valuation_steps.js",
    STATIC / "company_valuation_revenue.js",
)


def _bare(words: str) -> list[str]:
    """The signs of ``words`` with nothing on one side, as an empty figure leaves them: "( − ",
    " × )", " = " at the end."""
    found = []
    for sign in re.finditer(r" [×÷+−=] ", words + " "):
        before, after = words[: sign.start()], words[sign.end() :]
        if not before or before[-1] in " (" or not after or after[0] in " )":
            found.append(sign.group())
    return found


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_the_formulas_panel_draws_the_server_s_answers(
    client: TestClient,
    db_path: Path,
    stored_inputs: dict[str, CompanyInputs],
    policy: Policy,
) -> None:
    """The formulas panel (company_valuation_steps.js, and company_valuation_revenue.js for the
    revenue-growth, Decline and Start-up routes) on the server's own answers, not the page tests'
    made-up ones: AAPL on a Wide moat, again under an agent's override, the Mature Stable trial, a
    company in another currency, HGCO, read and tried at a target margin of −5%, which refuses its
    value, Decline Co (``DCCO``), and Start-up Co (``SUCO``), read and tried at a target margin of
    −5%, for which no revenue reaches the price: a panel with no years. At year 1, 4 and the last
    year, or the one panel with no years, each formula and numbers line holds a figure on each
    side of each sign and no word of a missing figure, nor does any sentence; the last step's
    value a share in US dollars is the record's as the page writes it, the answer's reviewed
    value where there is one, and a Start-up's last step the net cash a share."""
    shown = [_read(client)]
    _post(client, BELIEF_8)
    shown.append(_read(client))
    stable = {"tag": "phase", "value": "Mature Stable"}
    shown.append(_trial(client, {"set": [stable, {"tag": "path.hold", "value": 0.1}]}))
    inputs = fx_inputs()
    _snapshot(db_path, value_company(inputs, universe_deciles(), policy, TODAY))
    stored_inputs["FXCO"] = inputs
    shown.append(_read(client, "FXCO"))
    shown.append(_read(client, "HGCO"))
    shown.append(_trial(client, {"set": [{"tag": "margin.target", "value": -0.05}]}, "HGCO"))
    _store(db_path, stored_inputs, policy, decline_inputs())
    shown.append(_read(client, "DCCO"))
    _store(db_path, stored_inputs, policy, start_up_inputs())
    shown.append(_read(client, "SUCO"))
    shown.append(_trial(client, {"set": [{"tag": "margin.target", "value": -0.05}]}, "SUCO"))
    routes = ["mature-growth", "mature-growth", "mature-stable", "mature-growth"]
    assert [a["steps"]["route"] for a in shown] == [
        *routes,
        "revenue-growth",
        "revenue-growth",
        "decline",
        "start-up",
        "start-up",
    ]
    assert shown[3]["steps"]["currency"] != "USD"
    assert shown[5]["value"]["reviewed"] is None and shown[5]["steps"]["valued"] is False
    assert (shown[7]["steps"]["needs"], len(shown[7]["steps"]["years"])) == ("revenue", 10)
    assert (shown[8]["steps"]["needs"], shown[8]["steps"]["years"]) == ("unknown", [])
    assert shown[8]["steps"]["reason"] == "no revenue reaches the price"
    for answer in shown:
        s = answer["steps"]
        for year in (1, 4, s["runway"]) if s["years"] else (4,):
            panel = node(
                "companyPage.valuationSteps",
                [s, year, True, None, answer["inputs"]],
                *STEPS_SCRIPTS,
            )
            kinds = ("app-valuation__formula", "app-valuation__numbers")
            lines = [text(e) for kind in kinds for e in classed(panel, kind)]
            assert len(lines) > (20 if s["years"] else 3)
            said = [text(e) for e in classed(panel, "app-valuation__steptext")]
            for words in lines + said:
                assert _bare(words) == [], words
                for missing in ("—", "NaN", "undefined", "null", "Infinity"):
                    assert missing not in words, words
            last = classed(classed(panel, "app-valuation__step")[-1], "app-valuation__numbers")
            if s["route"] == "start-up":
                [result] = [e for e in elements(last[0]) if e.get("type") == "b"]
                assert text(result) == money(s["netCashPerShare"])
                continue
            in_usd = last[0 if s["currency"] == "USD" else 1]
            [result] = [e for e in elements(in_usd) if e.get("type") == "b"]
            assert text(result) == money(s["value"])
            if answer["value"]["reviewed"] is not None:
                assert text(result) == f"${answer['value']['reviewed']:.2f}"


def test_the_page_s_answers_give_the_class_in_force_as_the_server_does(
    client: TestClient,
    db_path: Path,
    stored_inputs: dict[str, CompanyInputs],
    policy: Policy,
) -> None:
    """The moat class of ``support.valuation_answers_revenue``'s answers is the class in force as
    the server gives it, in the answer's moat and in its Moat class row, on each route: HGCO,
    Decline Co (``DCCO``) and Start-up Co (``SUCO``) as read, and Decline Co tried on a Narrow
    moat, whose run-off reads no moat yet whose class the answer gives."""
    for inputs in (decline_inputs(), start_up_inputs()):
        _store(db_path, stored_inputs, policy, inputs)
    narrow = revenue_answers.answer(
        revenue_cases.reviewed(replace(decline_inputs(), moat_class="Narrow"))
    )
    for server, page in (
        (_read(client, "HGCO"), revenue_answers.HIGH_GROWTH),
        (_read(client, "DCCO"), revenue_answers.DECLINE),
        (_read(client, "SUCO"), revenue_answers.START_UP),
        (_trial(client, {"moat": "Narrow"}, "DCCO"), narrow),
    ):
        assert page["moat"]["class"] == server["moat"]["class"], server["symbol"]
        assert _by_tag(page)["moat"]["inForce"] == _by_tag(server)["moat"]["inForce"]
        assert page["moat"]["class"] == _by_tag(page)["moat"]["inForce"]
    assert narrow["moat"]["class"] == "Narrow" and "moat" not in narrow["steps"]


def _stood_on(client: TestClient, symbol: str = "AAPL") -> list[int]:
    """The ids, sorted, of the company's overrides the store holds applied: the list a read made
    now carries in ``snapshot.overrides``."""
    return sorted(o["id"] for o in _overrides(client, symbol) if o["state"] == "applied")


def _save(
    client: TestClient, body: dict[str, Any], symbol: str = "AAPL", headers: Any = HEADER
) -> Any:
    """Save's call with ``body``; where the body names no ``overrides``, the list a read made just
    before would carry (``_stood_on``), so a test of another rule saves on the store as it
    stands."""
    sent = body if "overrides" in body else body | {"overrides": _stood_on(client, symbol)}
    return client.put(f"/api/companies/{symbol}/valuation", json=sent, headers=headers)


def _saved(client: TestClient, body: dict[str, Any], symbol: str = "AAPL") -> Any:
    """Save's answer to the owner, which must be a 200."""
    r = _save(client, body, symbol)
    assert r.status_code == 200, r.text
    return r.json()


def _overrides(client: TestClient, symbol: str = "AAPL") -> list[Any]:
    return list(client.get(f"/api/companies/{symbol}/overrides").json()["overrides"])


def _ledger(db_path: Path, symbol: str = "AAPL") -> list[LedgerRow]:
    """The company's ledger rows, newest first."""
    with closing(connect(db_path)) as conn:
        return entries(conn, symbol)


def _latest(db_path: Path, symbol: str = "AAPL") -> SnapshotRow:
    with closing(connect(db_path)) as conn:
        found = latest_snapshot(conn, symbol)
    assert found is not None
    return found


@pytest.fixture
def on_the_table_row(
    stored_inputs: dict[str, CompanyInputs], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The routes and a moat write's revalue build each company's inputs on its row of the moat
    table (``with_table_moat``), as ``test_moat_api`` builds them: a Save that changes the class
    values the company again on the owner's row."""

    def build(
        conn: sqlite3.Connection,
        symbol: str,
        policy: Policy,
        tax: TaxTable,
        today: date,
        deciles: Deciles | None = None,
    ) -> CompanyInputs:
        assert deciles is not None  # the stored deciles
        return with_table_moat(conn, stored_inputs[symbol])

    monkeypatch.setattr(reviews_api, "build_inputs", build)
    monkeypatch.setattr(run, "build_inputs", build)


def test_save_stores_the_changes_and_makes_the_review(client: TestClient, db_path: Path) -> None:
    """Spec 5.7: the owner's two changes of a trial, saved on the snapshot the trial stood on,
    are stored as the owner's applied overrides, lasting, with no actor and no evidence, and the
    review over them is the trial's figure, a made review the company holds; the answer is the
    tab as the store now stands, which the read gives from there."""
    shown = _trial(client, {"set": TWO})
    saved = _save(client, {"set": TWO, "snapshot": shown["snapshot"]["id"]})
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["value"]["reviewed"] == shown["value"]["reviewed"]
    assert body["held"]["value"] == shown["value"]["reviewed"] and body["held"]["same"] is True
    applied = [o for o in _overrides(client) if o["state"] == "applied"]
    # the evidence a tuple, so the record is one a set holds
    assert {
        (o["tag"], o["principal"], o["actor"], o["lifetime"], tuple(o["evidence"])) for o in applied
    } == {
        ("rate.required_return", "owner", None, "lasting", ()),
        ("growth.belief", "owner", None, "lasting", ()),
    }
    assert {o["reason"] for o in applied} == {"", "Capex guide"}
    review = client.get("/api/companies/AAPL/reviews/latest").json()
    assert review["value"] == shown["value"]["reviewed"] and review["kind"] == "made"
    assert sorted(review["overrideIds"]) == sorted(o["id"] for o in applied)
    assert all(o["reviewId"] == review["id"] for o in applied)
    assert _read(client) == {k: v for k, v in body.items() if k != "dropped"}
    assert body["dropped"] == []


def test_save_leaves_the_mechanical_value(client: TestClient, db_path: Path) -> None:
    """The owner's changes are overrides: the latest snapshot, its id and its value, is the one
    before the Save, and the answer's mechanical value is its value."""
    before = _latest(db_path)
    body = _saved(client, {"set": TWO, "snapshot": before.id})
    after = _latest(db_path)
    assert (after.id, after.value) == (before.id, before.value)
    assert body["value"]["mechanical"] == before.value != body["value"]["reviewed"]


def test_save_writes_a_ledger_row_for_each_change(client: TestClient, db_path: Path) -> None:
    """One ``override`` row of the owner for each set, resting on the snapshot and naming the
    override: "<tag> applied", and ": <the reason's gist>" after it where there is one (the plan's
    ruling 9)."""
    snapshot_id = _latest(db_path).id
    _saved(client, {"set": TWO, "snapshot": snapshot_id})
    by_tag = {o["tag"]: o["id"] for o in _overrides(client)}
    rows = {
        (e.kind, e.principal, e.actor, e.summary, e.snapshot_id, e.ref_table, e.ref_id)
        for e in _ledger(db_path)
    }
    assert rows == {
        (
            "override",
            "owner",
            None,
            "rate.required_return applied",
            snapshot_id,
            "overrides",
            by_tag["rate.required_return"],
        ),
        (
            "override",
            "owner",
            None,
            "growth.belief applied: Capex guide",
            snapshot_id,
            "overrides",
            by_tag["growth.belief"],
        ),
    }


def test_a_period_tied_input_takes_the_snapshot_s_period(
    client: TestClient, db_path: Path, policy: Policy
) -> None:
    """Spec 5.4 and the plan's ruling 8: the owner's diluted share count is period-tied, its
    period the snapshot's trailing period end, and both its old value and the value it corrected
    the engine's reading on the snapshot; a rate is lasting and its old value is the setting."""
    snapshot = _latest(db_path)
    reading = current_reading(snapshot.result, "shares.diluted")
    end = trailing_end_of(snapshot.result)
    assert isinstance(reading, float) and end is not None
    sets = [
        {"tag": "shares.diluted", "value": reading * 1.02},
        {"tag": "rate.required_return", "value": 0.10},
    ]
    _saved(client, {"set": sets, "snapshot": snapshot.id})
    by_tag = {o["tag"]: o for o in _overrides(client)}
    shares, rate = by_tag["shares.diluted"], by_tag["rate.required_return"]
    assert (shares["lifetime"], shares["period"], shares["correctedValue"], shares["old"]) == (
        "period-tied",
        end.isoformat(),
        reading,
        reading,
    )
    assert (shares["unit"], shares["new"], shares["snapshotId"]) == (
        "shares",
        reading * 1.02,
        snapshot.id,
    )
    assert (rate["lifetime"], rate["period"], rate["correctedValue"], rate["old"]) == (
        "lasting",
        None,
        None,
        policy.required_return,
    )
    assert rate["unit"] == "ratio"


def test_a_period_tied_input_with_no_trailing_period_takes_the_data_date(
    client: TestClient, db_path: Path, results: dict[str, ValuationResult]
) -> None:
    """The plan's ruling 8: on a snapshot whose result holds no trailing period end, a result
    stored before method 1.3 that cites no diluted share count, the period is its data date."""
    aapl = results["AAPL"]
    older = replace(
        aapl,
        intermediates={k: v for k, v in aapl.intermediates.items() if k != "trailing_end"},
        inputs=tuple(i for i in aapl.inputs if i.name != "shares_diluted"),
    )
    assert trailing_end_of(older) is None
    snapshot_id = _snapshot(db_path, older)
    _saved(client, {"set": [{"tag": "shares.diluted", "value": 1.1e9}], "snapshot": snapshot_id})
    [shares] = _overrides(client)
    assert (shares["lifetime"], shares["period"]) == ("period-tied", aapl.data_date.isoformat())


def test_save_replaces_an_agent_s_override(client: TestClient, db_path: Path) -> None:
    """A Save of an input an agent set drops the agent's override, "replaced by override <n>",
    with the owner's ``override-drop`` row, as an agent's write replaces another's; the system
    dropped nothing."""
    agent = _post(client, BELIEF_8)["override"]["id"]
    snapshot_id = _latest(db_path).id
    body = _saved(
        client, {"set": [{"tag": "growth.belief", "value": 0.06}], "snapshot": snapshot_id}
    )
    by_id = {o["id"]: o for o in _overrides(client)}
    [owner] = [o for o in by_id.values() if o["state"] == "applied"]
    assert (owner["tag"], owner["principal"], owner["new"]) == ("growth.belief", "owner", 0.06)
    replaced = f"replaced by override {owner['id']}"
    assert (by_id[agent]["state"], by_id[agent]["dropReason"]) == ("dropped", replaced)
    newest = _ledger(db_path)[0]
    assert (newest.kind, newest.principal, newest.summary) == (
        "override-drop",
        "owner",
        f"growth.belief {replaced}",
    )
    assert (newest.ref_table, newest.ref_id, newest.snapshot_id) == (
        "overrides",
        agent,
        snapshot_id,
    )
    assert body["dropped"] == []
    review = client.get("/api/companies/AAPL/reviews/latest").json()
    assert review["overrideIds"] == [owner["id"]]


def test_a_reset_drops_the_override_and_the_review_is_the_mechanical_value(
    client: TestClient, db_path: Path
) -> None:
    """A reset drops the applied override, "reset by the owner", with the owner's row; with none
    left the review is of the mechanical value, with an empty bridge, a made review the company
    holds (the founder's ruling of 2026-12-04)."""
    agent = _post(client, BELIEF_8)["override"]["id"]
    shown = _read(client)
    body = _saved(client, {"reset": ["growth.belief"], "snapshot": shown["snapshot"]["id"]})
    [row] = _overrides(client)
    assert (row["id"], row["state"], row["dropReason"]) == (agent, "dropped", RESET)
    newest = _ledger(db_path)[0]
    assert (newest.kind, newest.principal, newest.summary, newest.ref_id) == (
        "override-drop",
        "owner",
        f"growth.belief dropped: {RESET}",
        agent,
    )
    assert newest.snapshot_id == shown["snapshot"]["id"]
    review = client.get("/api/companies/AAPL/reviews/latest").json()
    assert (review["kind"], review["bridge"], review["overrideIds"]) == ("made", [], [])
    assert review["value"] == review["mechanicalValue"] == shown["value"]["mechanical"]
    assert client.get("/api/companies/AAPL/reviews").json()["held"]["reviewId"] == review["id"]
    assert body["bridge"] == [] and body["value"]["reviewed"] == body["value"]["mechanical"]
    assert body["held"]["value"] == shown["value"]["mechanical"] and body["held"]["same"] is True


def test_save_with_no_change_is_review_again(client: TestClient, db_path: Path) -> None:
    """Spec 5.7: Save with no change runs the recompute alone, with Review again's ledger row of
    the owner, "review made again on snapshot <id>"; a reset of an input with no applied override
    is no change (Review Focus 5). On a company with no value and no override it writes nothing
    and answers the tab (the plan's ruling 7)."""
    shown = _read(client)
    snapshot_id = shown["snapshot"]["id"]
    body = _saved(client, {"reset": ["return.runway"], "snapshot": snapshot_id})
    review = client.get("/api/companies/AAPL/reviews/latest").json()
    assert (review["kind"], review["snapshotId"], review["bridge"]) == ("made", snapshot_id, [])
    assert review["value"] == shown["value"]["mechanical"]
    [entry] = _ledger(db_path)
    assert (entry.kind, entry.principal, entry.actor, entry.summary) == (
        "review",
        "owner",
        None,
        f"review made again on snapshot {snapshot_id}",
    )
    assert (entry.snapshot_id, entry.ref_table, entry.ref_id) == (
        snapshot_id,
        "reviews",
        review["id"],
    )
    assert body["held"]["value"] == review["value"] and body["dropped"] == []
    _saved(client, {"snapshot": snapshot_id})
    assert [e.summary for e in _ledger(db_path)] == [entry.summary, entry.summary]
    before = _dump(db_path)
    aal = _read(client, "AAL")
    assert aal["value"]["reviewed"] is None and aal["held"] is None
    nothing = _saved(client, {"snapshot": aal["snapshot"]["id"]}, "AAL")
    assert _dump(db_path) == before
    assert {k: v for k, v in nothing.items() if k != "dropped"} == aal


def test_save_with_no_change_clears_a_review_with_nothing_to_review(
    client: TestClient, db_path: Path
) -> None:
    """Method 14.6: a Save with no change is Review again. AAL, which the route refuses, holds the
    review an agent's target margin made, and a refresh's drop test then dropped the override:
    with no override applied on a snapshot with no value there is nothing to agree with, so the
    Save clears the held review, with the owner's row "review cleared: no override applies"."""
    margin = BELIEF_8 | {"tag": "margin.target", "new": 0.2}
    made = _post(client, margin, "AAL")
    with closing(connect(db_path)) as conn:
        drop_override(conn, made["override"]["id"], CHANGED, NOW)
    aal = _read(client, "AAL")
    snapshot_id = aal["snapshot"]["id"]
    assert aal["value"]["reviewed"] is None and aal["held"] is not None
    body = _saved(client, {"snapshot": snapshot_id}, "AAL")
    with closing(connect(db_path)) as conn:
        assert held_row(conn, "AAL") is None
    newest = _ledger(db_path, "AAL")[0]
    assert (newest.kind, newest.principal, newest.summary) == (
        "review",
        "owner",
        "review cleared: no override applies",
    )
    assert (newest.snapshot_id, newest.ref_table, newest.ref_id) == (snapshot_id, None, None)
    assert (body["held"], body["dropped"]) == (None, [])
    assert client.get("/api/companies/AAL/reviews/latest").status_code == 404


def test_a_stage_change_names_a_dropped_input_on_the_route_that_read_it(
    client: TestClient, db_path: Path
) -> None:
    """``dropped`` names an override the system dropped on the route before the Save, the one
    that read it, as the trial's ``leftOut`` does: AAPL's applied year 2 step, put in Mature
    Stable, which reads no consensus step, is "Earnings growth, year 2", its Mature Growth name,
    not its name on another route."""
    step = BELIEF_8 | {"tag": "path.step_2", "new": 0.07}
    made = _post(client, step)["override"]["id"]
    shown = _read(client)
    assert _by_tag(shown)["path.step_2"]["name"] == "Earnings growth, year 2"
    stage = {"tag": "phase", "value": "Mature Stable"}
    body = _saved(client, {"set": [stage], "snapshot": shown["snapshot"]["id"]})
    assert body["dropped"] == [
        {"id": made, "tag": "path.step_2", "name": "Earnings growth, year 2", "reason": OFF_STABLE}
    ]


def test_a_stage_change_drops_what_the_new_route_does_not_read(
    client: TestClient, db_path: Path
) -> None:
    """AAPL with an agent's long-term growth, put in Mature Stable by a Save: the system drops
    the growth, which the new route does not read, and the answer names it. A body that also
    sets the growth answers 400 with the route rule's sentence in plain names and stores
    nothing."""
    belief = _post(client, BELIEF_8)["override"]["id"]
    snapshot_id = _latest(db_path).id
    stage = {"tag": "phase", "value": "Mature Stable"}
    before = _dump(db_path)
    off = "the Mature Stable route does not read Long-term growth"
    both = _save(
        client,
        {"set": [stage, {"tag": "growth.belief", "value": 0.06}], "snapshot": snapshot_id},
    )
    assert (both.status_code, both.json()) == (
        400,
        {
            "detail": off,
            "refused": [{"tag": "growth.belief", "name": "Long-term growth", "sentence": off}],
        },
    )
    assert _dump(db_path) == before
    body = _saved(client, {"set": [stage], "snapshot": snapshot_id})
    assert body["dropped"] == [
        {"id": belief, "tag": "growth.belief", "name": "Long-term growth", "reason": OFF_STABLE}
    ]
    assert (body["stage"]["inForce"], body["stage"]["route"]) == ("Mature Stable", "mature-stable")
    by_id = {o["id"]: o for o in _overrides(client)}
    assert (by_id[belief]["state"], by_id[belief]["dropReason"]) == ("dropped", OFF_STABLE)
    [phase] = [o for o in by_id.values() if o["state"] == "applied"]
    assert (phase["tag"], phase["new"], phase["principal"]) == ("phase", "Mature Stable", "owner")
    newest = _ledger(db_path)[0]
    assert (newest.principal, newest.summary) == ("system", f"growth.belief dropped: {OFF_STABLE}")
    review = client.get("/api/companies/AAPL/reviews/latest").json()
    assert review["overrideIds"] == [phase["id"]] and review["kind"] == "made"


def _sent(shown: Any, **changes: Any) -> dict[str, Any]:
    """Save's body of ``changes`` on the answer ``shown``: its snapshot and its overrides."""
    snapshot = shown["snapshot"]
    return changes | {"snapshot": snapshot["id"], "overrides": snapshot["overrides"]}


def test_a_stage_change_ends_a_step_the_new_route_reads_in_another_meaning(
    client: TestClient, db_path: Path
) -> None:
    """The final review's I-2 (its probe P30): AAPL on Mature Growth holds an agent's year 3 step
    of 2.0%, an earnings growth. A trial of High Growth, whose revenue route reads the step as a
    revenue growth, ends it: it is not applied, the answer names it under the stage change by its
    name on the route before, and its row, named in the new meaning, reads Fairband's figure
    with no override and no line in the bridge. The trial writes nothing."""
    step = _post(client, STEP_3_EPS)["override"]["id"]
    before = _dump(db_path)
    shown = _trial(client, {"set": [HIGH]})
    assert _dump(db_path) == before
    assert shown["stage"]["route"] == "revenue-growth"
    assert shown["leftOut"] == [{"tag": "path.step_3", "name": "Earnings growth, year 3"}]
    row = _by_tag(shown)["path.step_3"]
    assert (row["name"], row["override"], row["unsaved"]) == ("Revenue growth, year 3", None, False)
    assert row["inForce"] == row["fairband"] != 0.02
    assert [line["tag"] for line in shown["bridge"]] == ["phase"]
    assert shown["snapshot"]["overrides"] == [step]


def test_save_of_a_stage_change_drops_a_step_read_in_another_meaning(
    client: TestClient, db_path: Path
) -> None:
    """I-2's Save: the stage change of the trial above drops the step by the system before the
    recompute, "the revenue-growth route reads the input in another meaning", with its ledger
    row resting on the snapshot, and names it in ``dropped`` by its name on the route before, as
    the trial's ``leftOut`` did. The review the company then holds stands on the stage alone:
    the drop came before it was made, so it holds no record of an override dropped since."""
    step = _post(client, STEP_3_EPS)["override"]["id"]
    shown = _trial(client, {"set": [HIGH]})
    body = _saved(client, _sent(shown, set=[HIGH]))
    assert body["dropped"] == [
        {"id": step, "tag": "path.step_3", "name": "Earnings growth, year 3", "reason": TO_REVENUE}
    ]
    assert [d["tag"] for d in body["dropped"]] == [line["tag"] for line in shown["leftOut"]]
    by_id = {o["id"]: o for o in _overrides(client)}
    assert (by_id[step]["state"], by_id[step]["dropReason"]) == ("dropped", TO_REVENUE)
    [phase] = [o for o in by_id.values() if o["state"] == "applied"]
    assert (phase["tag"], phase["new"], phase["principal"]) == ("phase", "High Growth", "owner")
    system = [e for e in _ledger(db_path) if e.principal == "system"]
    assert [(e.kind, e.summary, e.ref_id, e.snapshot_id) for e in system] == [
        ("override-drop", f"path.step_3 dropped: {TO_REVENUE}", step, shown["snapshot"]["id"])
    ]
    review = client.get("/api/companies/AAPL/reviews/latest").json()
    assert (review["kind"], review["overrideIds"]) == ("made", [phase["id"]])
    assert [line["tag"] for line in review["bridge"]] == ["phase"]
    with closing(connect(db_path)) as conn:
        held = held_row(conn, "AAPL")
    assert held is not None and held.review_id == review["id"] and held.dropped == ()
    assert (body["ended"], body["leftOut"]) == ([], [])
    assert body["snapshot"]["overrides"] == [phase["id"]]
    row = _by_tag(body)["path.step_3"]
    assert row["override"] is None and row["inForce"] == _by_tag(shown)["path.step_3"]["inForce"]


def test_a_stage_change_to_mature_growth_ends_a_revenue_step(
    client: TestClient, db_path: Path
) -> None:
    """The reverse change: HGCO on the revenue route holds an agent's year 3 step of 12.0%, a
    revenue growth. A trial of Mature Growth ends it, named "Revenue growth, year 3", and its row,
    the earnings growth, reads Fairband's figure; Save drops it, "the Mature Growth route reads
    the input in another meaning"."""
    step = _post(client, BELIEF_8 | {"tag": "path.step_3", "new": 0.12}, "HGCO")["override"]["id"]
    mature = {"tag": "phase", "value": "Mature Growth"}
    shown = _trial(client, {"set": [mature]}, "HGCO")
    assert shown["leftOut"] == [{"tag": "path.step_3", "name": "Revenue growth, year 3"}]
    row = _by_tag(shown)["path.step_3"]
    assert (row["name"], row["override"]) == ("Earnings growth, year 3", None)
    assert row["inForce"] == row["fairband"]
    body = _saved(client, _sent(shown, set=[mature]), "HGCO")
    assert body["dropped"] == [
        {"id": step, "tag": "path.step_3", "name": "Revenue growth, year 3", "reason": TO_MATURE}
    ]
    by_id = {o["id"]: o for o in _overrides(client, "HGCO")}
    assert (by_id[step]["state"], by_id[step]["dropReason"]) == ("dropped", TO_MATURE)


def test_a_reset_of_the_stage_ends_a_step_the_route_reads_in_another_meaning(
    client: TestClient, db_path: Path
) -> None:
    """A reset is a stage change too: AAPL put in High Growth by an agent, who then set its year 3
    step as a revenue growth. The owner's reset of the stage takes the row back to Mature Growth,
    where the step would read as an earnings growth, so the trial ends it and Save drops it,
    beside the stage the owner reset."""
    stage = _post(client, BELIEF_8 | {"tag": "phase", "new": "High Growth"})["override"]["id"]
    step = _post(client, STEP_3_EPS | {"new": 0.15})["override"]["id"]
    shown = _trial(client, {"reset": ["phase"]})
    assert shown["stage"]["route"] == "mature-growth"
    assert shown["leftOut"] == [{"tag": "path.step_3", "name": "Revenue growth, year 3"}]
    assert _by_tag(shown)["path.step_3"]["override"] is None
    body = _saved(client, _sent(shown, reset=["phase"]))
    assert body["dropped"] == [
        {"id": step, "tag": "path.step_3", "name": "Revenue growth, year 3", "reason": TO_MATURE}
    ]
    by_id = {o["id"]: o for o in _overrides(client)}
    assert (by_id[stage]["state"], by_id[stage]["dropReason"]) == ("dropped", RESET)
    assert (by_id[step]["state"], by_id[step]["dropReason"]) == ("dropped", TO_MATURE)
    assert body["bridge"] == [] and _stood_on(client) == []


def test_a_stage_change_that_sets_the_step_keeps_the_owner_s_figure(
    client: TestClient, db_path: Path
) -> None:
    """A body that changes the stage and sets the step itself: the owner's figure is in the new
    meaning and replaces the agent's as any set does, so nothing ends; Save stores it and drops
    the agent's, "replaced by override <n>"."""
    agent = _post(client, STEP_3_EPS)["override"]["id"]
    sets = [HIGH, {"tag": "path.step_3", "value": 0.15}]
    shown = _trial(client, {"set": sets})
    assert shown["leftOut"] == []
    row = _by_tag(shown)["path.step_3"]
    assert (row["inForce"], row["unsaved"], row["override"]) == (0.15, True, None)
    body = _saved(client, _sent(shown, set=sets))
    assert body["dropped"] == []
    by_id = {o["id"]: o for o in _overrides(client)}
    [owner] = [o for o in by_id.values() if o["state"] == "applied" and o["tag"] == "path.step_3"]
    assert (owner["principal"], owner["new"]) == ("owner", 0.15)
    replaced = f"replaced by override {owner['id']}"
    assert (by_id[agent]["state"], by_id[agent]["dropReason"]) == ("dropped", replaced)


@pytest.mark.parametrize("phase", ["Young Growth", "Decline"])
def test_a_stage_change_that_reads_the_step_in_one_meaning_ends_nothing(
    client: TestClient, db_path: Path, phase: str
) -> None:
    """HGCO's year 3 step, a revenue growth on its revenue route, put in Young Growth, the same
    route, or Decline, another route that reads the step as a revenue growth too: nothing ends,
    the row keeps the agent's override, and Save drops nothing."""
    step = _post(client, BELIEF_8 | {"tag": "path.step_3", "new": 0.12}, "HGCO")["override"]["id"]
    stage = {"tag": "phase", "value": phase}
    shown = _trial(client, {"set": [stage]}, "HGCO")
    assert shown["leftOut"] == []
    row = _by_tag(shown)["path.step_3"]
    assert (row["override"]["id"], row["inForce"]) == (step, 0.12)
    body = _saved(client, _sent(shown, set=[stage]), "HGCO")
    assert body["dropped"] == []
    assert step in _stood_on(client, "HGCO")


def test_a_moat_change_values_the_company_again_before_the_inputs(
    client: TestClient, db_path: Path, policy: Policy, on_the_table_row: None
) -> None:
    """Spec 5.7, step 3: a Save of Narrow in place of AAPL's Wide with one input, on a company
    that holds the review of its mechanical value. The owner's moat write comes first: the moat
    table's row is the owner's, its ledger row rests on the snapshot the Save stood on, and the
    company is valued again, a new snapshot whose class is Narrow and whose value moved. The new
    override rests on that snapshot, its old value the reading on it, and exactly one made review
    is on it, the one the company holds. While a refresh runs the call answers 409 with the moat
    write's sentence and stores nothing."""
    record_review(db_path, "AAPL")
    before = _latest(db_path)
    body = _saved(
        client,
        {
            "moat": "Narrow",
            "set": [{"tag": "growth.belief", "value": 0.06}],
            "snapshot": before.id,
        },
    )
    after = _latest(db_path)
    assert after.id > before.id and after.value is not None and after.value != before.value
    cited = next(i for i in after.result.inputs if i.name == "moat_class")
    assert (cited.tag, cited.provenance.source, cited.note) == ("JUDGMENT", "owner", "Narrow")
    with closing(connect(db_path)) as conn:
        row = moat_row(conn, "AAPL")
        made = [r for r in reviews_for(conn, "AAPL") if r.snapshot_id == after.id]
        held = held_row(conn, "AAPL")
    assert row is not None
    assert (row.moat, row.source, row.principal, row.previous, row.snapshot_id) == (
        "Narrow",
        "owner",
        "owner",
        "Wide",
        after.id,
    )
    [moat] = [e for e in _ledger(db_path) if e.kind == "moat"]
    assert (moat.principal, moat.summary, moat.snapshot_id) == (
        "owner",
        "moat Wide → Narrow",
        before.id,
    )
    [override] = [o for o in _overrides(client) if o["state"] == "applied"]
    assert override["snapshotId"] == after.id
    assert override["old"] == current_reading(after.result, "growth.belief")
    [written] = [e for e in _ledger(db_path) if e.kind == "override"]
    assert written.snapshot_id == after.id
    [review] = [r for r in made if r.kind == "made"]
    assert held is not None and held.review_id == review.id
    assert review.override_ids == (override["id"],)
    assert (body["snapshot"]["id"], body["value"]["mechanical"]) == (after.id, after.value)
    assert body["value"]["reviewed"] == review.value
    assert (body["moat"]["class"], body["moat"]["source"], body["moat"]["changed"]) == (
        "Narrow",
        "owner",
        False,
    )
    assert body["held"]["same"] is True
    with closing(connect(db_path)) as conn:
        create_refresh(
            conn, "scoped", ["HGCO"], policy.version, METHOD_VERSION, NOW, policy.settings_hash
        )
    running = _dump(db_path)
    r = _save(client, {"moat": "Wide", "snapshot": after.id})
    assert (r.status_code, r.json()) == (409, {"detail": RUNNING})
    assert _dump(db_path) == running


def test_a_moat_change_saves_the_trial_s_figures(
    client: TestClient, db_path: Path, on_the_table_row: None
) -> None:
    """A company in US dollars, one rate for the trial and the revalue: a Save of Narrow in place
    of AAPL's Wide with one input gives the trial's mechanical value, reviewed value and four
    levels, though the trial values the class on the inputs and Save values the company again on
    the owner's row of the moat table."""
    wide = _read(client)
    changes = {"moat": "Narrow", "set": [{"tag": "growth.belief", "value": 0.06}]}
    shown = _trial(client, changes)
    assert shown["snapshot"]["currency"] == "USD"
    assert shown["value"]["mechanical"] != wide["value"]["mechanical"]  # the class moved it
    body = _saved(client, changes | {"snapshot": shown["snapshot"]["id"]})
    assert body["snapshot"]["id"] != shown["snapshot"]["id"]
    for key in ("mechanical", "reviewed", "levels"):
        assert body["value"][key] == shown["value"][key], key


def test_a_moat_change_names_what_its_revalue_dropped(
    client: TestClient, db_path: Path, monkeypatch: pytest.MonkeyPatch, on_the_table_row: None
) -> None:
    """Spec 5.7, step 7: ``dropped`` names every override the system dropped in the Save, those
    the moat step's revalue dropped too. AAPL holds an agent's long-term growth, which a drop test
    of the revalue's follow is made to end as a changed reading; a Save of Narrow with the owner's
    hurdle rate names it with that reason."""
    belief = _post(client, BELIEF_8)["override"]["id"]

    def changed(conn: sqlite3.Connection, override: Any, *rest: object) -> str | None:
        return CHANGED if override.tag == "growth.belief" else None

    monkeypatch.setattr(reviews, "_drop_reason", changed)
    rate = {"tag": "rate.required_return", "value": 0.10}
    body = _saved(client, {"moat": "Narrow", "set": [rate], "snapshot": _latest(db_path).id})
    assert body["dropped"] == [
        {"id": belief, "tag": "growth.belief", "name": "Long-term growth", "reason": CHANGED}
    ]
    by_id = {o["id"]: o for o in _overrides(client)}
    assert (by_id[belief]["state"], by_id[belief]["dropReason"]) == ("dropped", CHANGED)
    assert [line["tag"] for line in body["bridge"]] == ["rate.required_return"]


def test_save_is_one_transaction(
    client: TestClient,
    db_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    on_the_table_row: None,
) -> None:
    """A Save whose second set is refused answers 400 with every refusal named in plain names,
    and the store's tables and the ledger are as before; so with a moat change, which a refusal
    stops before its write; and a failure after the moat step, the override's write raising,
    rolls the moat write, its revalue and its ledger row back: no new snapshot stands and no
    refresh is left running."""
    snapshot_id = _latest(db_path).id
    before = _dump(db_path)
    refused = {
        "set": [
            {"tag": "rate.required_return", "value": 0.10},
            {"tag": "growth.belief", "value": 0.61},
        ],
        "snapshot": snapshot_id,
    }
    named = {"tag": "growth.belief", "name": "Long-term growth", "sentence": BELIEF_RANGE}
    for body in (refused, {"moat": "Narrow"} | refused):
        r = _save(client, body)
        assert (r.status_code, r.json()) == (400, {"detail": BELIEF_RANGE, "refused": [named]})
        assert _dump(db_path) == before
    two = {
        "set": [
            {"tag": "growth.belief", "value": 0.61},
            {"tag": "rate.required_return", "value": 0.25},
        ],
        "snapshot": snapshot_id,
    }
    r = _save(client, two)
    rate = {
        "tag": "rate.required_return",
        "name": "Hurdle rate",
        "sentence": "Hurdle rate takes 4% to 20%",
    }
    assert (r.status_code, r.json()) == (400, {"detail": BELIEF_RANGE, "refused": [named, rate]})
    assert _dump(db_path) == before

    written: list[int] = []
    write_class = valuation_api.write_class

    def writes_the_class(*args: Any, **kwargs: Any) -> int:
        written.append(write_class(*args, **kwargs))
        return written[-1]

    def falls_over(*args: object, **kwargs: object) -> int:
        raise RuntimeError("the store fell over")

    monkeypatch.setattr(valuation_api, "write_class", writes_the_class)
    monkeypatch.setattr(valuation_api, "insert_override", falls_over)
    with pytest.raises(RuntimeError, match="the store fell over"):
        _save(client, {"moat": "Narrow", "set": TWO, "snapshot": snapshot_id})
    [moat_snapshot] = written  # the moat step wrote a snapshot before the failure
    assert moat_snapshot > snapshot_id
    assert _dump(db_path) == before
    assert _latest(db_path).id == snapshot_id
    with closing(connect(db_path)) as conn:
        assert current_refresh(conn) is None


def test_save_on_data_that_moved_is_refused(
    client: TestClient, db_path: Path, results: dict[str, ValuationResult]
) -> None:
    """A Save whose ``snapshot`` is not the company's latest snapshot, a refresh having run
    between the trial and the Save, answers 409 and stores nothing; a body with no ``snapshot``
    is refused by its type, a 400 as the app answers every such body (ruling R2: the brief's
    422), and the same input set twice a 400."""
    shown = _read(client)
    _snapshot(db_path, results["AAPL"])
    before = _dump(db_path)
    r = _save(client, {"set": TWO, "snapshot": shown["snapshot"]["id"]})
    assert (r.status_code, r.json()) == (409, {"detail": DATA_MOVED})
    r = _save(client, {"set": TWO})
    assert (r.status_code, r.json()) == (400, {"detail": "snapshot: Field required"})
    belief = {"tag": "growth.belief", "value": 0.06}
    r = _save(client, {"set": [belief, belief], "snapshot": _latest(db_path).id})
    assert (r.status_code, r.json()) == (400, {"detail": ONE_VALUE})
    assert _dump(db_path) == before


def test_each_answer_names_the_overrides_it_stood_on(client: TestClient) -> None:
    """The final review's I-1: the read, a trial and Save's answer carry in ``snapshot.overrides``
    the ids, sorted, of the company's overrides the store held applied when the calculation read
    it, those the route in force leaves out and those a trial resets among them; Save's are the
    store's after its writes."""
    assert _read(client)["snapshot"]["overrides"] == []
    step = _post(client, STEP_2)["override"]["id"]
    belief = _post(client, BELIEF_8)["override"]["id"]
    both = sorted([step, belief])
    shown = _read(client)
    assert shown["snapshot"]["overrides"] == both
    stable = _trial(client, {"set": [{"tag": "phase", "value": "Mature Stable"}]})
    assert {line["tag"] for line in stable["leftOut"]} == {"path.step_2", "growth.belief"}
    assert stable["snapshot"]["overrides"] == both
    assert _trial(client, {"reset": ["growth.belief"]})["snapshot"]["overrides"] == both
    rate = {"tag": "rate.required_return", "value": 0.10}
    body = _saved(client, {"set": [rate], "snapshot": shown["snapshot"]["id"], "overrides": both})
    assert body["snapshot"]["overrides"] == _stood_on(client)
    assert len(body["snapshot"]["overrides"]) == 3


def test_save_without_the_overrides_it_stood_on_is_refused(
    client: TestClient, db_path: Path
) -> None:
    """Save's body holds the list as it holds ``snapshot``: a body without it is refused by its
    type, a 400 as the app answers every such body, and stores nothing."""
    shown = _read(client)
    before = _dump(db_path)
    body = {"set": TWO, "snapshot": shown["snapshot"]["id"]}
    r = client.put("/api/companies/AAPL/valuation", json=body, headers=HEADER)
    assert (r.status_code, r.json()) == (400, {"detail": "overrides: Field required"})
    assert _dump(db_path) == before


def _an_agent_writes(client: TestClient) -> None:
    _post(client, BELIEF_8)


def _an_agent_drops(client: TestClient) -> None:
    [step] = [o["id"] for o in _overrides(client) if o["tag"] == "path.step_2"]
    body = {"reason": "guidance withdrawn"}
    r = client.request("DELETE", f"/api/overrides/{step}", json=body, headers=AGENT)
    assert r.status_code == 200, r.text


def _another_tab_saves(client: TestClient) -> None:
    other = _trial(client, {"set": [{"tag": "growth.belief", "value": 0.06}]})
    snapshot = other["snapshot"]
    body = {
        "set": [{"tag": "growth.belief", "value": 0.06}],
        "snapshot": snapshot["id"],
        "overrides": snapshot["overrides"],
    }
    _saved(client, body)


@pytest.mark.parametrize("moves", [_an_agent_writes, _an_agent_drops, _another_tab_saves])
def test_save_after_the_overrides_moved_is_refused(
    client: TestClient, db_path: Path, moves: Any
) -> None:
    """The final review's I-1 (its probe P20): AAPL holds an agent's year 2 step. The owner's
    trial sets a hurdle rate of 10%; before Save, with no new snapshot, an agent writes a long-term
    growth, an agent drops the step, or a Save from a second tab stores the owner's long-term
    growth. Save on the trial's snapshot and overrides would enter a figure the tab did not show:
    it answers 409, "the data moved since the tab calculated", and the store is as it was. The
    tab then reads again and runs its trial; Save on that answer, nothing having moved since,
    enters the trial's figure."""
    _post(client, STEP_2)
    rate = [{"tag": "rate.required_return", "value": 0.10}]
    shown = _trial(client, {"set": rate})
    moves(client)
    before = _dump(db_path)
    snapshot = shown["snapshot"]
    body = {"set": rate, "snapshot": snapshot["id"], "overrides": snapshot["overrides"]}
    r = _save(client, body)
    assert (r.status_code, r.json()) == (409, {"detail": DATA_MOVED})
    assert _dump(db_path) == before
    again = _trial(client, {"set": rate})
    assert again["snapshot"]["id"] == snapshot["id"]
    assert again["snapshot"]["overrides"] != snapshot["overrides"]
    moved = again["snapshot"]
    saved = _saved(client, {"set": rate, "snapshot": moved["id"], "overrides": moved["overrides"]})
    assert saved["held"]["value"] == again["value"]["reviewed"] != shown["value"]["reviewed"]


def test_a_reset_never_drops_an_override_the_tab_did_not_show(
    client: TestClient, db_path: Path
) -> None:
    """The final review's I-1 (its probe P21): the owner's trial resets an agent's long-term
    growth; the agent then writes another, which replaces it. Save of the reset names a tag, so
    on the store as it now stands it would drop the new override, which the owner never saw, as
    "reset by the owner": it answers 409 and drops nothing."""
    first = _post(client, BELIEF_8)["override"]["id"]
    shown = _trial(client, {"reset": ["growth.belief"]})
    assert shown["snapshot"]["overrides"] == [first]
    second = _post(client, BELIEF_8 | {"new": 0.09})["override"]["id"]
    before = _dump(db_path)
    snapshot = shown["snapshot"]
    body = {"reset": ["growth.belief"], "snapshot": snapshot["id"], "overrides": [first]}
    r = _save(client, body)
    assert (r.status_code, r.json()) == (409, {"detail": DATA_MOVED})
    assert _dump(db_path) == before
    assert _stood_on(client) == [second]


def test_saving_a_valuation_is_the_owner_s(client: TestClient, db_path: Path) -> None:
    """Spec 5.7: an agent's Save answers 403 and stores nothing; the owner's write of an override
    through the agents' route still answers 403."""
    snapshot_id = _latest(db_path).id
    before = _dump(db_path)
    r = _save(client, {"set": TWO, "snapshot": snapshot_id}, headers=AGENT)
    assert (r.status_code, r.json()) == (403, {"detail": OWNERS_SAVE})
    r = client.post("/api/companies/AAPL/overrides", json=BELIEF_8, headers=HEADER)
    assert (r.status_code, r.json()) == (403, {"detail": AGENTS_WRITE})
    assert _dump(db_path) == before


def test_a_linked_ticker_s_save_acts_on_its_company(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-12-02 share classes, 5.10: saved under AAPL.B, the overrides, their ledger rows
    and the review are AAPL's, on AAPL's snapshot; the answer is the company's, with the page's
    own quote."""
    with closing(connect(db_path)) as conn, transaction(conn):
        conn.execute("DELETE FROM deciles")
        add_linked_ticker(conn, policy, results)
    linked = _read(client, "AAPL.B")
    body = _saved(client, {"set": TWO, "snapshot": linked["snapshot"]["id"]}, "AAPL.B")
    assert (body["symbol"], body["quote"]["price"]) == ("AAPL", PRICE_B)
    main = _latest(db_path)
    applied = _overrides(client)
    assert {(o["symbol"], o["snapshotId"]) for o in applied} == {("AAPL", main.id)}
    assert len(applied) == 2
    review = client.get("/api/companies/AAPL/reviews/latest").json()
    assert (review["symbol"], review["snapshotId"], review["kind"]) == ("AAPL", main.id, "made")
    assert {(e.symbol, e.snapshot_id) for e in _ledger(db_path)} == {("AAPL", main.id)}
    assert {k: v for k, v in body.items() if k != "dropped"} == _read(client, "AAPL.B")
    # ruling R10: the tab of each ticker reads the price and price ÷ value of its Screen's row
    screen = {r["ticker"]: r for r in client.get("/api/screen").json()["rows"]}
    assert screen["AAPL.B"]["reviewed"] == body["value"]["reviewed"]
    tab = (body["snapshot"]["price"], body["value"]["priceToValue"], body["value"]["designation"])
    row = screen["AAPL.B"]
    assert tab == (row["price"], row["priceToValue"], row["designation"])
    assert tab[0] == PRICE_B
    company = _read(client)
    row = screen["AAPL"]
    assert (
        company["snapshot"]["price"],
        company["value"]["priceToValue"],
        company["value"]["designation"],
    ) == (row["price"], row["priceToValue"], row["designation"])
    assert company["value"]["priceToValue"] != body["value"]["priceToValue"]


def test_a_start_up_saves_an_input_and_holds_no_value(
    client: TestClient, db_path: Path, stored_inputs: dict[str, CompanyInputs], policy: Policy
) -> None:
    """Spec 6.6: a Start-up's inputs are saved as any others. Its target margin is stored, and
    the review the company holds has no value and the route's refusal. The Start-up route reads
    no NTM revenue, so a Save of it is refused with the route rule's sentence (ruling R2: the
    brief's input is one the route does not read today)."""
    start_up = start_up_inputs()
    snapshot_id = _snapshot(db_path, value_company(start_up, universe_deciles(), policy, TODAY))
    stored_inputs["SUCO"] = start_up
    before = _dump(db_path)
    ntm = _save(
        client, {"set": [{"tag": "revenue.ntm", "value": 100.0}], "snapshot": snapshot_id}, "SUCO"
    )
    off = "the Start-up route does not read NTM revenue"
    assert (ntm.status_code, ntm.json()) == (
        400,
        {
            "detail": off,
            "refused": [{"tag": "revenue.ntm", "name": "NTM revenue", "sentence": off}],
        },
    )
    assert _dump(db_path) == before
    margin = {"tag": "margin.target", "value": 0.2}
    body = _saved(client, {"set": [margin], "snapshot": snapshot_id}, "SUCO")
    [stored] = _overrides(client, "SUCO")
    assert (stored["tag"], stored["state"], stored["principal"]) == (
        "margin.target",
        "applied",
        "owner",
    )
    review = client.get("/api/companies/SUCO/reviews/latest").json()
    refusal = "Start-up: no value by design"
    assert (review["kind"], review["value"], review["refusal"]) == ("made", None, refusal)
    assert review["overrideIds"] == [stored["id"]]
    assert (body["value"]["reviewed"], body["value"]["refusal"]) == (None, refusal)


def test_a_value_of_the_wrong_kind_is_refused_and_stores_nothing(
    client: TestClient, db_path: Path
) -> None:
    """Review Focus 5: a value the parser takes, of any kind, is judged by the input's rule: a
    boolean, text, nothing or a list for a number is a 400 with the rule's sentence, never a 500,
    and nothing is stored."""
    snapshot_id = _latest(db_path).id
    before = _dump(db_path)
    named = {"tag": "growth.belief", "name": "Long-term growth", "sentence": BELIEF_RANGE}
    for value in (True, "abc", None, [1]):
        body = {"set": [{"tag": "growth.belief", "value": value}], "snapshot": snapshot_id}
        r = _save(client, body)
        assert (r.status_code, r.json()) == (400, {"detail": BELIEF_RANGE, "refused": [named]})
    assert _dump(db_path) == before
