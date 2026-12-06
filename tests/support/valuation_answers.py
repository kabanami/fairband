"""The Valuation tab's answers for the page's node tests (spec 2026-12-05 valuation tab, 5.8), in
the shape ``web/valuation.py`` gives the read, the trial and Save (``answer_json``, with the route's
``quote``), every key camelCase: made-up companies, each built by hand. A test in
``tests/web/test_valuation_api.py`` holds that every object here (``ALL``) has the keys the
server's answer gives at its place, so the two cannot drift. The plain names, the lines and the
groups are the server's own (``web.valuation_words``).

``MATURE``: Corvane Systems (``CRVN``), on the Mature Growth route in US dollars at a price of
$281.75, a wide moat an agent set, the owner's own hurdle rate of 10.0%, under which the return
on new capital follows the rate, and three overrides of an agent: the one-time item in the
estimates, the earnings growth of year 3 and the long-term growth. Its reviewed value, $307.24,
is not the held review's, $337.38, made on 26 Nov 2026; an override of the revenue growth of
year 2 (15.0%) ended since, on 12 Dec 2026. Its steps are a full record of the route's. Its
snapshot names the four overrides it stood on, 31 to 34, which Save sends back.

``REFUSED``: Ashgrove Freight (``AGFR``), Young Growth on the revenue-growth route, refused for
want of a target margin: no value, no levels and no steps.

``EUROS``: Aldmere Optics (``ALDM``), on the Mature Growth route, reporting in euros at 0.9254 a
US dollar: its money inputs carry the code, and it holds no review.

``STABLE`` and ``STABLE_PLAIN``: Hollins Water (``HLWT``), on the Mature Stable route, with and
without the two stages of its earnings. The other answers are ``MATURE`` drawn on a record of
each case the formulas panel's words cover (spec 2026-12-05 valuation tab, 5.10 and 6.4), named
where they are built.

A steps record (``steps_record``) is walked year by year as the routes walk it, so every line
the formulas panel prints multiplies out; ``MATURE``'s and ``EUROS``' land on their reviewed
value, the NTM EPS of year 1 being the one that gives it.

Each is a new copy where a test takes ``copy.deepcopy``; the module's own are never changed."""

import copy
from typing import Any

from fairband.engine.overrides import TAGS
from fairband.refresh.reviews import CHANGED
from fairband.web.valuation_words import LINES, RARE, ROWS, group_title, name_of

AGENT = "claude-opus-5-5"
MOATS = ("None", "Narrow", "Wide")
MOAT_REASON = "Its design tools lock in the customers that build on them."


def _row(
    tag: str,
    route: Any,
    unit: str,
    limits: tuple[float, float | None, bool] | None,
    fairband: Any,
    in_force: Any = "same",
    override: dict[str, Any] | None = None,
    *,
    unsaved: bool = False,
    follows: bool = False,
) -> dict[str, Any]:
    """One input's row as ``valuation._input`` gives it: ``in_force`` Fairband's figure unless
    given."""
    group = dict(ROWS)[tag]
    words = MOATS if tag == "moat" else TAGS[tag].words
    return {
        "tag": tag,
        "name": name_of(tag, route),
        "line": LINES[tag],
        "group": group_title(group, route),
        "rare": tag in RARE,
        "unit": unit,
        "words": None if words is None else list(words),
        "range": None
        if limits is None
        else {"low": limits[0], "high": limits[1], "lowOpen": limits[2]},
        "fairband": fairband,
        "inForce": fairband if in_force == "same" else in_force,
        "override": override,
        "unsaved": unsaved,
        "follows": follows,
    }


def _override(ident: int, principal: str, at: str, reason: str) -> dict[str, Any]:
    return {
        "id": ident,
        "principal": principal,
        "actor": AGENT if principal == "agent" else None,
        "at": at,
        "reason": reason,
        "lifetime": "lasting",
    }


def _moat_row(route: Any, in_force: str, *, changed: bool = False) -> dict[str, Any]:
    return _row("moat", route, "class", None, None, in_force, unsaved=changed)


MG = "mature-growth"
MS = "mature-stable"


def _rates(
    steps: tuple[float | None, float | None], belief: float, fade_years: int, runway: int
) -> tuple[list[float], int]:
    """The growth of years 2 to the runway as ``mature_growth.growth_rates`` gives it, a missing
    step the belief, and the count of the years that fade."""
    g2, g3 = (belief if g is None else g for g in steps)
    fade = (
        [belief + (g3 - belief) * (fade_years - k) / fade_years for k in range(1, fade_years + 1)]
        if fade_years > 0 and g3 > belief
        else []
    )
    rates = [g2, g3, *fade] + [belief] * max(runway - 3 - len(fade), 0)
    return rates[: runway - 1], len(fade)


def _source(t: int, steps: tuple[float | None, float | None], fade: int) -> str:
    """Where year ``t``'s growth comes from, from year 2 (``engine.steps._source``)."""
    if t <= 3:
        return "stand-in" if steps[t - 2] is None else "analysts"
    return "fade" if t <= 3 + fade else "long-term"


def steps_record(
    *,
    year1: dict[str, Any],
    route: str = MG,
    currency: str = "USD",
    fx_rate: float = 1.0,
    hurdle: float = 0.09,
    terminal_growth: float = 0.03,
    growth: tuple[float | None, float | None] = (0.12, 0.10),
    revenue: tuple[float | None, float | None] = (0.11, 0.09),
    belief: float = 0.06,
    fade_years: int = 5,
    runway: int = 20,
    moat: str = "Wide",
    runway_return: float | None = 0.20,
    terminal_return: float = 0.13,
    wide: tuple[float | None, float | None] | None = None,
    returns: list[float | None] | None = None,
    diluted: float = 1_000_000_000.0,
    committed: float = 0.0,
    outside: float = 0.0,
    value: float | None = None,
) -> dict[str, Any]:
    """A steps record as ``engine.steps.mature_steps`` gives it, every key camelCase (ruling R1),
    walked as the routes walk the years, so each line of the page multiplies out. ``year1`` holds
    the figures year 1 rests on (Mature Growth's NTM EPS, stock pay, one-time item, guided EPS and
    mid-cycle correction; Mature Stable's net income, one-time items, margins and correction);
    the earnings follow from them. ``runway_return`` ``None`` is the charge off, the terminal
    return then in every year; ``returns``, where given, each year's return, ``None`` an infinite
    one; ``wide`` the Wide moat's spread and the return its rule reads, by default 4 points and
    the runway return on a Wide moat. With ``value``, the value a share in US dollars the record
    lands on, the first figure of year 1 (the NTM EPS, or the guided EPS) is the one that gives
    it."""
    stable = route == MS
    if stable:
        belief, fade_years = terminal_growth, 0
        growth_rates, fade = [terminal_growth] * (runway - 1), 0
        grown = ["first"] + ["terminal"] * (runway - 1)
        paid = [terminal_growth] * runway
        paid_sources = ["terminal"] * runway
        hold = 0
    else:
        growth_rates, fade = _rates(growth, belief, fade_years, runway)
        grown = ["first"] + [_source(t, growth, fade) for t in range(2, runway + 1)]
        charged = (
            growth[0] if revenue[0] is None else revenue[0],
            growth[1] if revenue[1] is None else revenue[1],
        )
        paid_rates, paid_fade = _rates(charged, belief, fade_years, runway)
        paid = [*paid_rates, terminal_growth]
        paid_sources = [
            "terminal" if t == runway else _source(t + 1, revenue, paid_fade)
            for t in range(1, runway + 1)
        ]
        hold = max((t for t, g in enumerate(growth_rates, start=1) if g > belief), default=0)
    start = terminal_return if runway_return is None else runway_return
    if returns is None:
        if hold >= runway - 1:
            returns = [start] * (runway - 1) + [terminal_return]
        else:
            fading = [
                start + (terminal_return - start) * (t - hold) / (runway - hold)
                for t in range(hold + 1, runway)
            ]
            returns = [start] * hold + fading + [terminal_return]
    count = diluted + committed
    multiple = (
        (1 + terminal_growth) * (1 - terminal_growth / terminal_return) / (hurdle - terminal_growth)
    )

    def walked(e1: float) -> tuple[list[dict[str, Any]], float, float]:
        years, earnings = [], e1
        for t in range(1, runway + 1):
            g = None if t == 1 else growth_rates[t - 2]
            if g is not None:
                earnings *= 1 + g
            ret = returns[t - 1]
            off = runway_return is None and t < runway
            kept = 0.0 if off or ret is None else paid[t - 1] / ret
            cash = earnings * (1 - kept)
            years.append(
                {
                    "year": t,
                    "growth": g,
                    "growthSource": grown[t - 1],
                    "earnings": earnings,
                    "paidGrowth": paid[t - 1],
                    "paidSource": paid_sources[t - 1],
                    "returnOnCapital": ret,
                    "kept": kept,
                    "cash": cash,
                    "valueToday": cash / (1 + hurdle) ** t,
                }
            )
        years_today = sum(y["valueToday"] for y in years)
        terminal_today = years[-1]["earnings"] * multiple / (1 + hurdle) ** runway
        return years, years_today, terminal_today

    one = dict(year1)
    if stable:
        one["afterOneTime"] = one["netIncome"] - one["oneTime"] * diluted
        scale = one["medianMargin"] / one["ttmMargin"] if one["marginScaled"] else 1.0
        one["afterMargin"] = one["afterOneTime"] * scale
        e1 = one["afterMargin"] - one["cycleGap"] * diluted
    elif value is not None:
        _, unit_years, unit_terminal = walked(1.0)
        e1 = (value * fx_rate - outside) * count / (unit_years + unit_terminal)
        first = "ntmEps" if one["guided"] is None else "guided"
        taken = 0.0 if one["guided"] is not None else one["stockPay"] + one["oneTime"]
        one[first] = e1 / diluted + taken + one["cycleGap"]
    else:
        base = one["ntmEps"] - one["stockPay"] - one["oneTime"]
        e1 = ((base if one["guided"] is None else one["guided"]) - one["cycleGap"]) * diluted
    one["earnings"] = e1
    years, years_today, terminal_today = walked(e1)
    total = years_today + terminal_today
    in_currency = total / count + outside
    if wide is None:
        wide = (0.04, runway_return) if moat == "Wide" else (None, None)
    return {
        "route": route,
        "currency": currency,
        "fxRate": fx_rate,
        "hurdleRate": hurdle,
        "terminalGrowth": terminal_growth,
        "year1": one,
        "longTermGrowth": belief,
        "fadeYears": fade_years,
        "holdYears": hold,
        "runway": runway,
        "moat": moat,
        "runwayReturn": runway_return,
        "terminalReturn": terminal_return,
        "wideSpread": wide[0],
        "wideBasis": wide[1],
        "chargeOff": runway_return is None,
        "years": years,
        "terminalMultiple": multiple,
        "terminalValue": years[-1]["earnings"] * multiple,
        "terminalToday": terminal_today,
        "yearsToday": years_today,
        "total": total,
        "dilutedShares": diluted,
        "committedShares": committed,
        "outside": outside,
        "valueInCurrency": in_currency,
        "value": in_currency / fx_rate,
        "noGrowthValue": e1 / hurdle / count if stable else None,
    }


def growth_year1(
    ntm_eps: float = 6.0,
    stock_pay: float = 0.0,
    one_time: float = 0.0,
    guided: float | None = None,
    cycle_gap: float = 0.0,
) -> dict[str, Any]:
    """Mature Growth's year 1 before its earnings, which ``steps_record`` adds."""
    return {
        "ntmEps": ntm_eps,
        "stockPay": stock_pay,
        "oneTime": one_time,
        "guided": guided,
        "cycleGap": cycle_gap,
    }


OWNERS_RATE = _override(31, "owner", "2026-11-26T12:00:00+00:00", "")
ONE_TIME = _override(
    32,
    "agent",
    "2026-11-26T12:00:00+00:00",
    "The estimates hold the gain on the sale of the mapping unit. It does not recur.",
)
STEP_3_REASON = (
    "The guidance for the year calls for slower growth in the second half, as the largest "
    "customer moves its orders to the new plant and the analysts have not caught up with it. The "
    "call of 28 Oct said so twice."
)
STEP_3 = _override(33, "agent", "2026-11-26T12:00:00+00:00", STEP_3_REASON)
BELIEF = _override(
    34,
    "agent",
    "2026-11-26T12:00:00+00:00",
    "The new licences renew at a higher price for five years.",
)

SHARES = 12_368_000_000.0
PRICE = 281.75
REVIEWED = 307.24
MECHANICAL = 346.11
HELD = 337.38


MATURE: dict[str, Any] = {
    "symbol": "CRVN",
    "dataDate": "2026-12-14",
    "quote": {"price": PRICE, "change": 1.25, "changePercent": 0.446, "day": "2026-12-14"},
    "snapshot": {
        "id": 61,
        "price": PRICE,
        "priceDate": "2026-12-14",
        "currency": "USD",
        "fxRate": 1.0,
        "overrides": [31, 32, 33, 34],
    },
    "stage": {
        "classified": "Mature Growth",
        "inForce": "Mature Growth",
        "route": MG,
        "routeName": "Mature Growth",
    },
    "moat": {
        "class": "Wide",
        "source": "agent",
        "actor": AGENT,
        "judgedOn": "2026-11-20",
        "reason": MOAT_REASON,
        "changed": False,
    },
    "inputs": [
        _row("phase", MG, "phase", None, "Mature Growth"),
        _moat_row(MG, "Wide"),
        _row("rate.required_return", MG, "ratio", (0.04, 0.2, False), 0.09, 0.10, OWNERS_RATE),
        _row("rate.terminal_growth", MG, "ratio", (0.0, 0.05, False), 0.03),
        _row("earnings.ntm", MG, "USD a share", (0.0, 1000.0, True), 13.82),
        _row("earnings.ntm_nri", MG, "USD a share", (-100.0, 100.0, False), 0.0, 0.42, ONE_TIME),
        _row("earnings.cycle_gap", MG, "USD a share", (-100.0, 100.0, False), 0.0),
        _row("earnings.nri_gap", MG, "USD a share", (-100.0, 100.0, False), 0.0),
        _row("earnings.sbc", MG, "USD", (0.0, None, False), 22_786_000_000.0),
        _row("earnings.sbc_basis", MG, "basis", None, "excludes"),
        _row("path.step_2", MG, "ratio", (-0.8, 3.0, False), 0.134),
        _row("path.step_3", MG, "ratio", (-0.8, 3.0, False), 0.12, 0.10, STEP_3),
        _row("revenue.step_2", MG, "ratio", (-0.8, 3.0, False), 0.118),
        _row("revenue.step_3", MG, "ratio", (-0.8, 3.0, False), 0.105),
        _row("growth.belief", MG, "ratio", (-0.2, 0.6, False), 0.053, 0.06, BELIEF),
        _row("return.runway", MG, "ratio", (0.0, 5.0, True), 0.472, 0.14, follows=True),
        _row("shares.diluted", MG, "shares", (0.0, 1e12, True), SHARES),
        _row("shares.committed", MG, "shares", (0.0, 1e12, True), 0.0),
        _row("value.outside", MG, "USD a share", (-1000.0, 1000.0, False), 0.0),
    ],
    "value": {
        "reviewed": REVIEWED,
        "refusal": None,
        "mechanical": MECHANICAL,
        "mechanicalRefusal": None,
        "levels": {
            "buy": REVIEWED * 0.8,
            "fairLow": REVIEWED * 0.9,
            "fairHigh": REVIEWED * 1.1,
            "trim": REVIEWED * 1.35,
        },
        "priceToValue": PRICE / REVIEWED,
        "designation": "near",
    },
    "bridge": [
        {
            "tag": "rate.required_return",
            "name": "Hurdle rate",
            "old": 0.09,
            "new": 0.10,
            "unit": "ratio",
            "delta": -40.0,
            "refusal": None,
            "principal": "owner",
            "actor": None,
            "reason": "",
            "overrideId": 31,
        },
        {
            "tag": "earnings.ntm_nri",
            "name": "One-time item in the estimates",
            "old": 0.0,
            "new": 0.42,
            "unit": "USD a share",
            "delta": -5.1,
            "refusal": None,
            "principal": "agent",
            "actor": AGENT,
            "reason": ONE_TIME["reason"],
            "overrideId": 32,
        },
        {
            "tag": "path.step_3",
            "name": "Earnings growth, year 3",
            "old": 0.12,
            "new": 0.10,
            "unit": "ratio",
            "delta": -3.27,
            "refusal": None,
            "principal": "agent",
            "actor": AGENT,
            "reason": STEP_3_REASON,
            "overrideId": 33,
        },
        {
            "tag": "growth.belief",
            "name": "Long-term growth",
            "old": 0.053,
            "new": 0.06,
            "unit": "ratio",
            "delta": 9.5,
            "refusal": None,
            "principal": "agent",
            "actor": AGENT,
            "reason": BELIEF["reason"],
            "overrideId": 34,
        },
    ],
    # a return of 14.0% in every year: the runway return follows the owner's 10.0% hurdle rate
    # up to the Wide moat's cap. The record's NTM EPS, $22.75, is the one that gives the reviewed
    # $307.24, not the Inputs row's $13.82: each panel reads its own fields, and no test the two.
    "steps": steps_record(
        year1=growth_year1(one_time=0.42),
        hurdle=0.10,
        growth=(0.134, 0.10),
        revenue=(0.118, 0.105),
        runway_return=0.14,
        terminal_return=0.14,
        diluted=SHARES,
        value=REVIEWED,
    ),
    "flags": [
        {
            "code": "value-spread",
            "word": "Value spread",
            "sentence": "The value ranges from 214.80 to 391.62 across the returns tested.",
        }
    ],
    "held": {"value": HELD, "madeAt": "2026-11-26T12:00:00+00:00", "same": False},
    "ended": [
        {
            "tag": "revenue.step_2",
            "name": "Revenue growth, year 2",
            "value": 0.15,
            "unit": "ratio",
            "reason": CHANGED,
            "at": "2026-12-12T12:00:00+00:00",
        }
    ],
    "refused": [],
    "leftOut": [],
}

RG = "revenue-growth"
REFUSAL = "no target margin: 0 mature peers"

REFUSED: dict[str, Any] = {
    "symbol": "AGFR",
    "dataDate": "2026-12-14",
    "quote": {"price": 18.4, "change": -0.2, "changePercent": -1.075, "day": "2026-12-14"},
    "snapshot": {
        "id": 62,
        "price": 18.4,
        "priceDate": "2026-12-14",
        "currency": "USD",
        "fxRate": 1.0,
        "overrides": [],
    },
    "stage": {
        "classified": "Young Growth",
        "inForce": "Young Growth",
        "route": RG,
        "routeName": "revenue-growth",
    },
    "moat": {
        "class": "None",
        "source": "file",
        "actor": None,
        "judgedOn": "2026-11-19",
        "reason": None,
        "changed": False,
    },
    "inputs": [
        _row("phase", RG, "phase", None, "Young Growth"),
        _moat_row(RG, "None"),
        _row("rate.required_return", RG, "ratio", (0.04, 0.2, False), 0.09),
        _row("rate.terminal_growth", RG, "ratio", (0.0, 0.05, False), 0.03),
        _row("revenue.ntm", RG, "USD", (0.0, None, True), 2_480_000_000.0),
        _row("path.step_2", RG, "ratio", (-0.8, 3.0, False), 0.231),
        _row("path.step_3", RG, "ratio", (-0.8, 3.0, False), 0.2),
        _row("path.hold", RG, "ratio", (-0.2, 3.0, False), 0.15),
        _row("margin.target", RG, "ratio", (-0.5, 0.6, False), None),
        _row("capital.sales_to_capital", RG, "multiple", (0.1, 10.0, False), 1.3843),
        _row("balance.debt", RG, "USD", (0.0, None, False), 410_000_000.0),
        _row("balance.cash", RG, "USD", (0.0, None, False), 95_500_000.0),
        _row("balance.minority", RG, "USD", (0.0, None, False), None),
        _row("shares.diluted", RG, "shares", (0.0, 1e12, True), 61_250_000.0),
        _row("shares.committed", RG, "shares", (0.0, 1e12, True), 0.0),
        _row("value.outside", RG, "USD a share", (-1000.0, 1000.0, False), 0.0),
    ],
    "value": {
        "reviewed": None,
        "refusal": REFUSAL,
        "mechanical": None,
        "mechanicalRefusal": REFUSAL,
        "levels": {"buy": None, "fairLow": None, "fairHigh": None, "trim": None},
        "priceToValue": None,
        "designation": None,
    },
    "bridge": [],
    "steps": None,
    "flags": [
        {
            "code": "roic-on-n-years",
            "word": "ROIC on 7 years",
            "sentence": "The aggregate ROIC covers 7 fiscal years instead of ten.",
        }
    ],
    "held": None,
    "ended": [],
    "refused": [],
    "leftOut": [],
}

EUR_RATE = 0.9254
EURO_SHARES = 389_000_000.0
EURO_VALUE = 1495.16


def _in_euros(low: float, high: float | None, low_open: bool) -> tuple[float, float | None, bool]:
    return (low * EUR_RATE, None if high is None else high * EUR_RATE, low_open)


EUROS: dict[str, Any] = {
    "symbol": "ALDM",
    "dataDate": "2026-12-14",
    "quote": {"price": 1288.4, "change": 10.6, "changePercent": 0.83, "day": "2026-12-14"},
    "snapshot": {
        "id": 63,
        "price": 1288.4,
        "priceDate": "2026-12-14",
        "currency": "EUR",
        "fxRate": EUR_RATE,
        "overrides": [],
    },
    "stage": {
        "classified": "Mature Growth",
        "inForce": "Mature Growth",
        "route": MG,
        "routeName": "Mature Growth",
    },
    "moat": {
        "class": "Wide",
        "source": "file",
        "actor": None,
        "judgedOn": "2026-11-19",
        "reason": None,
        "changed": False,
    },
    "inputs": [
        _row("phase", MG, "phase", None, "Mature Growth"),
        _moat_row(MG, "Wide"),
        _row("rate.required_return", MG, "ratio", (0.04, 0.2, False), 0.09),
        _row("rate.terminal_growth", MG, "ratio", (0.0, 0.05, False), 0.03),
        _row("earnings.ntm", MG, "EUR a share", _in_euros(0.0, 1000.0, True), 31.4),
        _row("earnings.ntm_nri", MG, "EUR a share", _in_euros(-100.0, 100.0, False), 0.0),
        _row("earnings.cycle_gap", MG, "EUR a share", _in_euros(-100.0, 100.0, False), 2.15),
        _row("earnings.nri_gap", MG, "EUR a share", _in_euros(-100.0, 100.0, False), 0.0),
        _row("earnings.sbc", MG, "EUR", _in_euros(0.0, None, False), 412_500_000.0),
        _row("earnings.sbc_basis", MG, "basis", None, "includes"),
        _row("path.step_2", MG, "ratio", (-0.8, 3.0, False), 0.168),
        _row("path.step_3", MG, "ratio", (-0.8, 3.0, False), 0.142),
        _row("revenue.step_2", MG, "ratio", (-0.8, 3.0, False), 0.151),
        _row("revenue.step_3", MG, "ratio", (-0.8, 3.0, False), 0.13),
        _row("growth.belief", MG, "ratio", (-0.2, 0.6, False), 0.071),
        _row("return.runway", MG, "ratio", (0.0, 5.0, True), 0.618),
        _row("shares.diluted", MG, "shares", (0.0, 1e12, True), EURO_SHARES),
        _row("shares.committed", MG, "shares", (0.0, 1e12, True), 0.0),
        _row("value.outside", MG, "EUR a share", _in_euros(-1000.0, 1000.0, False), 0.0),
    ],
    "value": {
        "reviewed": EURO_VALUE,
        "refusal": None,
        "mechanical": EURO_VALUE,
        "mechanicalRefusal": None,
        "levels": {
            "buy": EURO_VALUE * 0.8,
            "fairLow": EURO_VALUE * 0.9,
            "fairHigh": EURO_VALUE * 1.1,
            "trim": EURO_VALUE * 1.35,
        },
        "priceToValue": 1288.4 / EURO_VALUE,
        "designation": "below",
    },
    "bridge": [],
    "steps": steps_record(
        year1=growth_year1(cycle_gap=2.15),
        currency="EUR",
        fx_rate=EUR_RATE,
        growth=(0.168, 0.142),
        revenue=(0.151, 0.13),
        belief=0.071,
        runway_return=0.618,
        diluted=EURO_SHARES,
        value=EURO_VALUE,
    ),
    "flags": [],
    "held": None,
    "ended": [],
    "refused": [],
    "leftOut": [],
}

GROWTH_SHARES = 1_000_000_000.0


def _on(steps: dict[str, Any], base: dict[str, Any] | None = None) -> dict[str, Any]:
    """``base``, ``MATURE`` by default, drawn on ``steps``: its reviewed value the record's, the
    levels and price ÷ value on it, and no warning."""
    shown = copy.deepcopy(MATURE if base is None else base)
    value = steps["value"]
    price = shown["snapshot"]["price"]
    shown["steps"] = steps
    shown["flags"] = []
    shown["value"] |= {
        "reviewed": value,
        "levels": {
            "buy": value * 0.8,
            "fairLow": value * 0.9,
            "fairHigh": value * 1.1,
            "trim": value * 1.35,
        },
        "priceToValue": price / value,
    }
    return shown


def _growth(**given: Any) -> dict[str, Any]:
    """A Mature Growth answer on the record ``steps_record`` makes of ``given``, on 1,000M shares
    with year 1's NTM EPS $6.00 where ``given`` holds no year 1."""
    given.setdefault("year1", growth_year1())
    given.setdefault("diluted", GROWTH_SHARES)
    return _on(steps_record(**given))


# Each case of the formulas panel (spec 2026-12-05 valuation tab, 5.10 and 6.4) on its own answer.
# Step 1: a stock-pay adjustment above 0; a guided NTM EPS, which leaves the stock pay unread.
STOCK_PAY = _growth(year1=growth_year1(ntm_eps=13.82, stock_pay=2.33))
GUIDED = _growth(year1=growth_year1(stock_pay=0.5, guided=12.0, cycle_gap=0.40))
# Step 2: no consensus for year 2, the long-term growth standing in; none for year 3, so no year
# fades; none for either; no year that fades, year 3's growth below the long-term growth; a runway
# of 5 on a None moat, cut in the fade.
STAND_IN = _growth(growth=(None, 0.10), belief=0.053)
STAND_IN_3 = _growth(growth=(0.12, None))
STAND_IN_BOTH = _growth(growth=(None, None))
NO_FADE = _growth(
    growth=(0.08, 0.05),
    revenue=(0.07, 0.05),
    moat="Narrow",
    runway=10,
    runway_return=0.15,
    terminal_return=0.09,
)
SHORT = _growth(moat="None", runway=5, runway_return=0.18, terminal_return=0.09)
# Step 4: no year whose next growth is above the long-term growth, a hold of 0; a Wide moat whose
# runway return is above the cap; one return in every year on a Narrow moat; a null return.
HOLD_0 = _growth(
    growth=(0.05, 0.04),
    revenue=(0.05, 0.04),
    moat="Narrow",
    runway=10,
    runway_return=0.15,
    terminal_return=0.09,
)
WIDE = _growth(
    year1=growth_year1(ntm_eps=13.82),
    growth=(0.208, 0.163),
    revenue=(0.159, 0.138),
    belief=0.053,
    runway_return=0.214,
    diluted=12_368_000_000.0,
    committed=53_800_000.0,
    outside=13.10,
)
ONE_RETURN = _growth(moat="Narrow", runway=10, runway_return=0.09, terminal_return=0.09)
NULL_RETURN = _growth(
    moat="Narrow",
    runway=10,
    runway_return=0.15,
    terminal_return=0.09,
    returns=[0.15, 0.15, 0.15, None, 0.15, 0.135, 0.12, 0.105, 0.09, 0.09],
)
# Step 4 on a Wide moat: the charge off, the terminal return the cap; the measure below the
# hurdle rate, floored; too few ROIC years, the hurdle rate in every year.
WIDE_OFF = _growth(runway_return=None, terminal_return=0.13)
FLOORED = _growth(runway_return=0.09, terminal_return=0.09, wide=(0.04, 0.072))
WIDE_FEW = _growth(runway_return=0.09, terminal_return=0.09, wide=(0.04, None))
# Step 4 with a runway return below the terminal return, an override of 7.0% under the 9.0% hurdle
# rate on a Narrow moat: the line rises after the hold.
RISING = _growth(moat="Narrow", runway=10, runway_return=0.07, terminal_return=0.09)
# Step 5: the charge off on a Narrow moat; no usable revenue step for year 3, its earnings step
# standing in; a year whose growth costs more than it earns.
CHARGE_OFF = _growth(moat="Narrow", runway=10, runway_return=None, terminal_return=0.09)
PAID_STAND_IN = _growth(growth=(0.10, 0.08), revenue=(0.12, None))
PAYS_OUT_LESS = _growth(growth=(0.10, 0.09), revenue=(0.60, 0.55), runway_return=0.25)

STABLE_SHARES = 1_000_000_000.0
STABLE_PRICE = 41.2


def _stable_inputs() -> list[dict[str, Any]]:
    """The Mature Stable route's rows: no consensus and no long-term growth."""
    return [
        _row("phase", MS, "phase", None, "Mature Stable"),
        _moat_row(MS, "Narrow"),
        _row("rate.required_return", MS, "ratio", (0.04, 0.2, False), 0.09),
        _row("rate.terminal_growth", MS, "ratio", (0.0, 0.05, False), 0.03),
        _row("earnings.cycle_gap", MS, "USD a share", (-100.0, 100.0, False), 0.0, 0.20),
        _row("earnings.nri_gap", MS, "USD a share", (-100.0, 100.0, False), 0.0, 0.30),
        _row("return.runway", MS, "ratio", (0.0, 5.0, True), 0.16),
        _row("shares.diluted", MS, "shares", (0.0, 1e12, True), STABLE_SHARES),
        _row("shares.committed", MS, "shares", (0.0, 1e12, True), 0.0),
        _row("value.outside", MS, "USD a share", (-1000.0, 1000.0, False), 0.0),
    ]


def stable_year1(scaled: bool = True, cycle_gap: float = 0.20) -> dict[str, Any]:
    """Mature Stable's year 1 before its stages, which ``steps_record`` adds: net income of
    $3,400M less one-time items of $0.30 a share, at a 32.0% trailing margin against a 20.0%
    median, scaled where ``scaled``, less the mid-cycle correction ``cycle_gap``."""
    return {
        "netIncome": 3_400_000_000.0,
        "oneTime": 0.30,
        "marginScaled": scaled,
        "ttmMargin": 0.32,
        "medianMargin": 0.20,
        "cycleGap": cycle_gap,
    }


def _stable(**given: Any) -> dict[str, Any]:
    """Hollins Water (``HLWT``), on the Mature Stable route in US dollars at $41.20, a Narrow
    moat, with the record ``steps_record`` makes of ``given``."""
    shown = copy.deepcopy(MATURE)
    shown.update(
        symbol="HLWT",
        snapshot=MATURE["snapshot"] | {"id": 65, "price": STABLE_PRICE, "overrides": []},
        quote=MATURE["quote"] | {"price": STABLE_PRICE},
        stage={
            "classified": "Mature Stable",
            "inForce": "Mature Stable",
            "route": MS,
            "routeName": "Mature Stable",
        },
        inputs=_stable_inputs(),
        bridge=[],
        held=None,
        ended=[],
    )
    shown["moat"] |= {"class": "Narrow"}
    base: dict[str, Any] = {
        "year1": stable_year1(),
        "route": MS,
        "moat": "Narrow",
        "runway": 10,
        "runway_return": 0.16,
        "terminal_return": 0.09,
        "diluted": STABLE_SHARES,
    }
    return _on(steps_record(**(base | given)), shown)


# ``STABLE``: the margin scaled and a mid-cycle correction, the return falling from 16.0% to the
# hurdle rate; ``STABLE_PLAIN``: neither stage; ``STABLE_RISING``: an override of 7.0% under the
# hurdle rate, the return rising from year 1.
STABLE = _stable()
STABLE_PLAIN = _stable(year1=stable_year1(scaled=False, cycle_gap=0.0))
STABLE_RISING = _stable(runway_return=0.07)

# Every answer of this module, for the test that holds their keys to the server's.
ALL = (
    MATURE,
    REFUSED,
    EUROS,
    STABLE,
    STABLE_PLAIN,
    STABLE_RISING,
    STOCK_PAY,
    GUIDED,
    STAND_IN,
    STAND_IN_3,
    STAND_IN_BOTH,
    NO_FADE,
    SHORT,
    HOLD_0,
    WIDE,
    ONE_RETURN,
    NULL_RETURN,
    WIDE_OFF,
    FLOORED,
    WIDE_FEW,
    RISING,
    CHARGE_OFF,
    PAID_STAND_IN,
    PAYS_OUT_LESS,
)
