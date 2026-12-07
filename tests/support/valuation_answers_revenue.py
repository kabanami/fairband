"""The Valuation tab's answers on the revenue-growth route for the page's node tests (spec
2026-12-07 valuation tab part 2, 5.3 and 8), in the shape ``web/valuation.py`` gives the read and
the trial (``answer_json``, with the route's ``quote``), every key camelCase. A test in
``tests/web/test_valuation_api.py`` holds that every object here (``ALL``) has the keys the
server's answer gives at its place, as it holds ``support.valuation_answers``' (part 1's).

Each answer is drawn on the engine's own record of one case of ``support.revenue_cases`` (the
plan's ruling 5): ``answer`` takes the review's result of a case and gives its steps as the answer
carries them (``steps_json``), so every line the formulas panel prints multiplies out and lands on
the engine's figure. Its inputs are the rows of the route as part 1's answers build one
(``valuation_answers._row``), each with the engine's reading on the result and no override; its
reviewed value is the record's where the record is valued, else none, with the result's refusal.

The answers, each a change of High Growth Co (``HGCO``, ``high_growth_inputs``): ``HIGH_GROWTH``
as it is, no moat, its growth held at Fairband's cap of 15%; ``GROWTH_WIDE`` on a Wide moat;
``HELD_3`` and ``HELD_BOTH`` with no analysts' growth for year 3, and for years 2 and 3;
``FALLING``, whose year 3 falls, held below the terminal growth; ``HOLD_INPUT`` and
``HOLD_AT_TERMINAL`` under the owner's growth held after year 3 of 10% and of 3%, the terminal
growth; ``DOLLAR_RAMP``, a trailing loss larger than the revenue, refused for its value;
``DEEP_LOSS``, whose losses still lower the tax of year 10; ``NO_PROFIT`` under the owner's target
margin of −5%, refused for its value; ``MARGIN_AT_5``, ``DOLLAR_RAMP_AT_5`` and
``DOLLAR_RAMP_AT_12`` under the policies whose margin reaches the target in year 5 and in year 12
(``AT_5``, ``AT_12``); ``EXTRAS`` under the owner's committed shares, value outside the business
and minority interest; ``IN_SEK`` reporting in SEK at 8.0 a US dollar.

Each is a new copy where a test takes ``copy.deepcopy``; the module's own are never changed."""

from typing import Any

from fairband.engine.levels import standing_for
from fairband.engine.overrides import (
    NO_BOUND,
    RATE_RANGES,
    ROUTE_NAMES,
    TAGS,
    current_reading,
    range_in,
    unit_in,
)
from fairband.engine.rates import setting_of
from fairband.engine.types import ValuationResult
from fairband.policy import Policy, load_policy
from fairband.web.valuation import steps_json
from fairband.web.valuation_words import ROWS
from support import valuation_answers as answers
from support.engine_companies import high_growth_inputs, in_sek
from support.owner import OWNER
from support.revenue_cases import (
    AT_5,
    AT_12,
    growth_both_held,
    growth_deep_loss,
    growth_dollar_ramp,
    growth_falling,
    growth_wide,
    growth_year_3_held,
    reviewed,
)

_LEVELS = ("buy", "fairLow", "fairHigh", "trim")


def answer(result: ValuationResult, policy: Policy | None = None) -> dict[str, Any]:
    """The answer of ``result``, a review's result on the revenue-growth route, valued or refused
    for its value, under ``policy``, the default policy without one: its steps ``steps_json``'s,
    the route's rows, the value, its levels and price ÷ value where the record is valued, else
    the result's refusal, its flags, and no override, bridge, held review or change."""
    in_force = load_policy() if policy is None else policy
    steps = steps_json(result, in_force)
    assert steps is not None and steps["route"] == "revenue-growth", result.refusal
    route = steps["route"]
    price = result.price
    day = None if result.price_date is None else result.price_date.isoformat()
    return {
        "symbol": result.symbol,
        "dataDate": result.data_date.isoformat(),
        "quote": {"price": price, "change": 0.0, "changePercent": 0.0, "day": day},
        "snapshot": {
            "id": 71,
            "price": price,
            "priceDate": day,
            "currency": steps["currency"],
            "fxRate": steps["fxRate"],
            "overrides": [],
        },
        "stage": {
            "classified": result.phase.phase,
            "inForce": result.phase.phase,
            "route": route,
            "routeName": ROUTE_NAMES[route],
        },
        "moat": {
            "class": steps["moat"],
            "source": "file",
            "actor": None,
            "judgedOn": "2026-11-19",
            "reason": None,
            "changed": False,
        },
        "inputs": _inputs(result, steps, in_force),
        "value": _value(result, steps, in_force),
        "bridge": [],
        "steps": steps,
        "flags": [{"code": f.code, "word": f.word, "sentence": f.sentence} for f in result.flags],
        "held": None,
        "ended": [],
        "refused": [],
        "leftOut": [],
    }


def _inputs(result: ValuationResult, steps: dict[str, Any], policy: Policy) -> list[dict[str, Any]]:
    """The rows of the record's route in the page's order, as the server lists them
    (``valuation._inputs``): Fairband's figure the engine's reading on ``result``, a rate's the
    setting, each in force; the limits and the unit in the record's currency."""
    route, currency, fx_rate = steps["route"], steps["currency"], steps["fxRate"]
    rows = []
    for tag, _ in ROWS:
        if tag == "moat":
            rows.append(answers._row("moat", route, "class", None, None, steps["moat"]))
            continue
        spec = TAGS[tag]
        if tag != "phase" and route not in spec.routes:
            continue
        limits = None
        if spec.words is None:
            low, high = range_in(tag, policy, fx_rate=fx_rate, currency=currency)
            limits = (low, None if high >= NO_BOUND else high, spec.low_open)
        fairband = setting_of(policy, tag) if tag in RATE_RANGES else current_reading(result, tag)
        rows.append(answers._row(tag, route, unit_in(spec.unit, currency), limits, fairband))
    return rows


def _value(result: ValuationResult, steps: dict[str, Any], policy: Policy) -> dict[str, Any]:
    """The reviewed value, the record's where it is valued, and the mechanical one, the same; the
    levels, price ÷ value and its word on the record's moat at the result's price; else none of
    them, with the result's refusal."""
    if not steps["valued"]:
        return {
            "reviewed": None,
            "refusal": result.refusal,
            "mechanical": None,
            "mechanicalRefusal": result.refusal,
            "levels": dict.fromkeys(_LEVELS),
            "priceToValue": None,
            "designation": None,
        }
    value = steps["value"]
    standing = standing_for(value, steps["moat"], result.price, policy)
    found = standing.levels
    return {
        "reviewed": value,
        "refusal": None,
        "mechanical": value,
        "mechanicalRefusal": None,
        "levels": dict(
            zip(_LEVELS, (found.buy, found.fair_low, found.fair_high, found.trim), strict=True)
        ),
        "priceToValue": standing.price_to_value,
        "designation": standing.designation,
    }


HG = high_growth_inputs()

HIGH_GROWTH = answer(reviewed(HG))
GROWTH_WIDE = answer(reviewed(growth_wide()))
HELD_3 = answer(reviewed(growth_year_3_held()))
HELD_BOTH = answer(reviewed(growth_both_held()))
FALLING = answer(reviewed(growth_falling()))
HOLD_INPUT = answer(reviewed(HG, OWNER("path.hold", 0.10)))
HOLD_AT_TERMINAL = answer(reviewed(HG, OWNER("path.hold", 0.03)))
DOLLAR_RAMP = answer(reviewed(growth_dollar_ramp()))
DEEP_LOSS = answer(reviewed(growth_deep_loss()))
NO_PROFIT = answer(reviewed(HG, OWNER("margin.target", -0.05)))
MARGIN_AT_5 = answer(reviewed(HG, policy=AT_5), AT_5)
DOLLAR_RAMP_AT_5 = answer(reviewed(growth_dollar_ramp(), policy=AT_5), AT_5)
DOLLAR_RAMP_AT_12 = answer(reviewed(growth_dollar_ramp(), policy=AT_12), AT_12)
EXTRAS = answer(
    reviewed(
        HG,
        OWNER("shares.committed", 5e6),
        OWNER("value.outside", 1.5, 2),
        OWNER("balance.minority", 50e6, 3),
    )
)
IN_SEK = answer(reviewed(in_sek(HG)))

# Every answer of this module, for the test that holds their keys to the server's and the test of
# the lines of every panel.
ALL = (
    HIGH_GROWTH,
    GROWTH_WIDE,
    HELD_3,
    HELD_BOTH,
    FALLING,
    HOLD_INPUT,
    HOLD_AT_TERMINAL,
    DOLLAR_RAMP,
    DEEP_LOSS,
    NO_PROFIT,
    MARGIN_AT_5,
    DOLLAR_RAMP_AT_5,
    DOLLAR_RAMP_AT_12,
    EXTRAS,
    IN_SEK,
)
