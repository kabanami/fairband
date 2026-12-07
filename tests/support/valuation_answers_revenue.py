"""The Valuation tab's answers on the revenue-growth, Decline and Start-up routes for the page's
node tests (spec 2026-12-07 valuation tab part 2, 5.3 to 5.5 and 8), in the shape
``web/valuation.py`` gives the read and the trial (``answer_json``, with the route's ``quote``),
every key camelCase. A test in ``tests/web/test_valuation_api.py`` holds that every object here
(``ALL``) has the keys the server's answer gives at its place, as it holds
``support.valuation_answers``' (part 1's), and that the class in force is the server's.

Each answer is drawn on the engine's own record of one case of ``support.revenue_cases`` (the
plan's ruling 5): ``answer`` takes the review's result of a case and gives its steps as the answer
carries them (``steps_json``), so every line the formulas panel prints multiplies out and lands on
the engine's figure. Its inputs are the rows of the route as part 1's answers build one
(``valuation_answers._row``), each with the engine's reading on the result and no override; its
reviewed value is the record's where the record is valued, else none, with the result's refusal,
which a Start-up result always is. Its moat class is the class in force as the server gives it,
the class the result cites (``overrides.class_word``) on every route: the run-off reads no moat
(method 6a), yet a Decline company has its class, and a company with none is refused before its
arithmetic and carries no steps.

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
and minority interest; ``IN_SEK`` reporting in SEK at 8.0 a US dollar. Under the owner's settings
of the years: ``THREE_YEARS``, ``THREE_YEARS_FALLING`` and ``THREE_YEARS_INPUT``, 3 high-growth
years and 7 fade years (``HOLD_3``), no year holding the growth, held at the cap, at year 3's and
at the owner's 10%; ``ONE_FADE_YEAR``, 9 and 1 (``FADE_1``), and ``FOUR_YEARS``, 3 and 1
(``HOLD_3_FADE_1``), four years in all, one year fading.

The Decline answers, each a change of Decline Co (``DCCO``, ``decline_inputs``): ``DECLINE`` as it
is, rated A- on a cover of 4.0, its floor below zero; ``NET_CASH``, whose cash covers its debt, a
chance of distress of nil; ``NO_INTEREST`` and ``NO_DEBT_LINE``, no rating and no chance;
``FLOOR``, whose floor is above the going-concern value; ``NO_FLOOR``, whose balance sheet gives
no net current assets; ``ON_TREND``, no usable consensus, and ``ON_TREND_ZERO_RATE``, the same
under the owner's decline rate of 0; ``YEAR_5``, the analysts' years to year 5; ``YEAR_3_HELD``,
no analysts' growth for year 3; ``YEAR_4_ALONE``, none for years 2 and 3 and the analysts' growth
of year 4; ``ZERO_RATE`` under the owner's decline rate of 0; ``LOSSES``, an operating loss in
every year, rated D and refused for its value at a distress-sale value of nil;
``LOSSES_NET_CASH``, the same with net cash, refused at a going-concern value below zero;
``TRAILING_MARGIN`` and ``FOUR_MARGINS``, the margin of the last twelve months and the median of
four fiscal years; ``DECLINE_EXTRAS`` under the owner's committed shares, value outside the
business and minority interest; ``DECLINE_IN_SEK`` reporting in SEK; ``ONE_YEAR_RUN_OFF``,
``YEAR_4_ALONE``'s company under a run-off of 5 years (``RUNOFF_5``), the analysts reaching year 4
and one year fading.

The Start-up answers, each a change of Start-up Co (``SUCO``, ``start_up_inputs``) at the size of
a listed company (``in_millions``: its money and its shares × 1,000,000, so the page writes its
figures in millions): ``START_UP`` as it is, no moat, the price paying $1,700M for the business
and needing a revenue of $1,725.7M in year 10, a burn of $75M covered 4.0 years; ``START_UP_WIDE``
on a Wide moat; ``NET_CASH_COVERS`` at a market cap of $250M, the price paying −$50M;
``NO_PEERS_NET_CASH``, the same with no peers, the route's reason kept; ``WORTH_IT``, whose ramp
to no revenue is worth the $10M the price pays; ``NO_PEERS``, no target margin; ``NO_MARKET_CAP``;
``OUT_OF_REACH`` under the owner's target margin of −5%, no revenue reaching the price;
``NOT_BURNING``; ``NO_CASH``, no cash figure on file; ``NO_TRAILING``, no trailing figures, the
operating profit the last fiscal year's; ``NO_OPERATING_PROFIT``, none on file either;
``START_UP_EXTRAS`` under the owner's committed shares of 10M and minority interest of $100M;
``START_UP_IN_SEK`` reporting in SEK.

Each is a new copy where a test takes ``copy.deepcopy``; the module's own are never changed."""

from dataclasses import replace
from typing import Any

from fairband.engine.levels import standing_for
from fairband.engine.overrides import (
    NO_BOUND,
    RATE_RANGES,
    ROUTE_NAMES,
    TAGS,
    class_word,
    current_reading,
    range_in,
    unit_in,
)
from fairband.engine.rates import setting_of
from fairband.engine.route import CompanyInputs
from fairband.engine.types import ValuationResult
from fairband.policy import Policy, load_policy
from fairband.web.valuation import steps_json
from fairband.web.valuation_words import ROWS
from support import valuation_answers as answers
from support.engine_companies import (
    decline_inputs,
    high_growth_inputs,
    in_millions,
    in_sek,
    start_up_inputs,
)
from support.owner import OWNER
from support.revenue_cases import (
    AT_5,
    AT_12,
    decline_floor,
    decline_four_margins,
    decline_losses,
    decline_losses_net_cash,
    decline_net_cash,
    decline_no_debt_line,
    decline_no_floor,
    decline_no_interest,
    decline_on_trend,
    decline_trailing_margin,
    decline_year_3_held,
    decline_year_4_alone,
    decline_year_5,
    growth_both_held,
    growth_deep_loss,
    growth_dollar_ramp,
    growth_falling,
    growth_wide,
    growth_year_3_held,
    reviewed,
    start_up_net_cash,
    start_up_no_cash,
    start_up_no_market_cap,
    start_up_no_operating_profit,
    start_up_no_peers,
    start_up_no_peers_net_cash,
    start_up_no_trailing,
    start_up_not_burning,
    start_up_wide,
    start_up_worth_it,
)

_LEVELS = ("buy", "fairLow", "fairHigh", "trim")
_ROUTES = ("revenue-growth", "decline", "start-up")


def answer(result: ValuationResult, policy: Policy | None = None) -> dict[str, Any]:
    """The answer of ``result``, a review's result on the revenue-growth, the Decline or the
    Start-up route, valued or refused, under ``policy``, the default policy without one: its steps
    ``steps_json``'s, the route's rows, the class the result cites, the value, its levels and
    price ÷ value where the record is valued, else the result's refusal, its flags, and no
    override, bridge, held review or change."""
    in_force = load_policy() if policy is None else policy
    steps = steps_json(result, in_force)
    assert steps is not None and steps["route"] in _ROUTES, result.refusal
    route = steps["route"]
    moat = class_word(result)  # the class in force, as the server gives it (module docstring)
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
            "class": moat,
            "source": "file",
            "actor": None,
            "judgedOn": "2026-11-19",
            "reason": None,
            "changed": False,
        },
        "inputs": _inputs(result, steps, moat, in_force),
        "value": _value(result, steps, moat, in_force),
        "bridge": [],
        "steps": steps,
        "flags": [{"code": f.code, "word": f.word, "sentence": f.sentence} for f in result.flags],
        "held": None,
        "ended": [],
        "refused": [],
        "leftOut": [],
    }


def _inputs(
    result: ValuationResult, steps: dict[str, Any], moat: str | None, policy: Policy
) -> list[dict[str, Any]]:
    """The rows of the record's route in the page's order, as the server lists them
    (``valuation._inputs``): the class ``moat``; Fairband's figure the engine's reading on
    ``result``, a rate's the setting, each in force; the limits and the unit in the record's
    currency."""
    route, currency, fx_rate = steps["route"], steps["currency"], steps["fxRate"]
    rows = []
    for tag, _ in ROWS:
        if tag == "moat":
            rows.append(answers._row("moat", route, "class", None, None, moat))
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


def _value(
    result: ValuationResult, steps: dict[str, Any], moat: str | None, policy: Policy
) -> dict[str, Any]:
    """The reviewed value, the record's where it is valued, and the mechanical one, the same; the
    levels, price ÷ value and its word on the class ``moat`` at the result's price; else none of
    them, with the result's refusal. A Start-up record is never valued and names no ``valued``."""
    if not steps.get("valued", False):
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
    assert moat is not None  # a valued result cites its class
    standing = standing_for(value, moat, result.price, policy)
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

# The owner's settings of the years (policy/settings.py: 3 to 9 high-growth years, 1 to 9 fade
# years, together at most 10; a run-off of 5 to 20 years).
HOLD_3 = replace(load_policy(), high_growth_years=3, fade_years=7)
FADE_1 = replace(load_policy(), high_growth_years=9, fade_years=1)
HOLD_3_FADE_1 = replace(load_policy(), high_growth_years=3, fade_years=1)
RUNOFF_5 = replace(load_policy(), runoff_years=5)


def _under(policy: Policy, inputs: CompanyInputs, *overrides: Any) -> dict[str, Any]:
    """The answer of ``inputs`` under the owner's ``overrides`` and ``policy``."""
    return answer(reviewed(inputs, *overrides, policy=policy), policy)


THREE_YEARS = _under(HOLD_3, HG)
THREE_YEARS_FALLING = _under(HOLD_3, growth_falling())
THREE_YEARS_INPUT = _under(HOLD_3, HG, OWNER("path.hold", 0.10))
ONE_FADE_YEAR = _under(FADE_1, HG)
FOUR_YEARS = _under(HOLD_3_FADE_1, HG)

DC = decline_inputs()

DECLINE = answer(reviewed(DC))
NET_CASH = answer(reviewed(decline_net_cash()))
NO_INTEREST = answer(reviewed(decline_no_interest()))
NO_DEBT_LINE = answer(reviewed(decline_no_debt_line()))
FLOOR = answer(reviewed(decline_floor()))
NO_FLOOR = answer(reviewed(decline_no_floor()))
ON_TREND = answer(reviewed(decline_on_trend()))
ON_TREND_ZERO_RATE = answer(reviewed(decline_on_trend(), OWNER("decline.rate", 0.0)))
YEAR_5 = answer(reviewed(decline_year_5()))
YEAR_3_HELD = answer(reviewed(decline_year_3_held()))
YEAR_4_ALONE = answer(reviewed(decline_year_4_alone()))
ZERO_RATE = answer(reviewed(DC, OWNER("decline.rate", 0.0)))
LOSSES = answer(reviewed(decline_losses()))
LOSSES_NET_CASH = answer(reviewed(decline_losses_net_cash()))
TRAILING_MARGIN = answer(reviewed(decline_trailing_margin()))
FOUR_MARGINS = answer(reviewed(decline_four_margins()))
DECLINE_EXTRAS = answer(
    reviewed(
        DC,
        OWNER("shares.committed", 5e6),
        OWNER("value.outside", 1.5, 2),
        OWNER("balance.minority", 50e6, 3),
    )
)
DECLINE_IN_SEK = answer(reviewed(in_sek(DC)))
ONE_YEAR_RUN_OFF = _under(RUNOFF_5, decline_year_4_alone())


def _start_up(inputs: CompanyInputs, *overrides: Any) -> dict[str, Any]:
    """The answer of a Start-up case, ``inputs``, at the size of a listed company
    (``in_millions``), under the owner's ``overrides``."""
    return answer(reviewed(in_millions(inputs), *overrides))


SU = start_up_inputs()

START_UP = _start_up(SU)
START_UP_WIDE = _start_up(start_up_wide())
NET_CASH_COVERS = _start_up(start_up_net_cash())
NO_PEERS_NET_CASH = _start_up(start_up_no_peers_net_cash())
WORTH_IT = _start_up(start_up_worth_it())
NO_PEERS = _start_up(start_up_no_peers())
NO_MARKET_CAP = _start_up(start_up_no_market_cap())
OUT_OF_REACH = _start_up(SU, OWNER("margin.target", -0.05))
NOT_BURNING = _start_up(start_up_not_burning())
NO_CASH = _start_up(start_up_no_cash())
NO_TRAILING = _start_up(start_up_no_trailing())
NO_OPERATING_PROFIT = _start_up(start_up_no_operating_profit())
START_UP_EXTRAS = _start_up(
    SU, OWNER("shares.committed", 10e6), OWNER("balance.minority", 100e6, 2)
)
START_UP_IN_SEK = answer(reviewed(in_sek(in_millions(SU))))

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
    THREE_YEARS,
    THREE_YEARS_FALLING,
    THREE_YEARS_INPUT,
    ONE_FADE_YEAR,
    FOUR_YEARS,
    DECLINE,
    NET_CASH,
    NO_INTEREST,
    NO_DEBT_LINE,
    FLOOR,
    NO_FLOOR,
    ON_TREND,
    ON_TREND_ZERO_RATE,
    YEAR_5,
    YEAR_3_HELD,
    YEAR_4_ALONE,
    ZERO_RATE,
    LOSSES,
    LOSSES_NET_CASH,
    TRAILING_MARGIN,
    FOUR_MARGINS,
    DECLINE_EXTRAS,
    DECLINE_IN_SEK,
    ONE_YEAR_RUN_OFF,
    START_UP,
    START_UP_WIDE,
    NET_CASH_COVERS,
    NO_PEERS_NET_CASH,
    WORTH_IT,
    NO_PEERS,
    NO_MARKET_CAP,
    OUT_OF_REACH,
    NOT_BURNING,
    NO_CASH,
    NO_TRAILING,
    NO_OPERATING_PROFIT,
    START_UP_EXTRAS,
    START_UP_IN_SEK,
)
