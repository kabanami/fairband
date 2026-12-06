"""The Valuation tab's answers for the page's node tests (spec 2026-12-05 valuation tab, 5.8), in
the shape ``web/valuation.py`` gives the read, the trial and Save (``answer_json``, with the route's
``quote``), every key camelCase: three made-up companies, each built by hand. A test in
``tests/web/test_valuation_api.py`` holds that every object here has the keys the server's answer
gives at its place, so the two cannot drift. The plain names, the lines and the groups are the
server's own (``web.valuation_words``).

``MATURE``: Corvane Systems (``CRVN``), on the Mature Growth route in US dollars at a price of
$281.75, a wide moat an agent set, the owner's own hurdle rate of 10.0%, under which the return
on new capital follows the rate, and three overrides of an agent: the one-time item in the
estimates, the earnings growth of year 3 and the long-term growth. Its reviewed value, $307.24,
is not the held review's, $337.38, made on 26 Nov 2026; an override of the revenue growth of
year 2 (15.0%) ended since, on 12 Dec 2026. Its steps are a full record of the route's.

``REFUSED``: Ashgrove Freight (``AGFR``), Young Growth on the revenue-growth route, refused for
want of a target margin: no value, no levels and no steps.

``EUROS``: Aldmere Optics (``ALDM``), on the Mature Growth route, reporting in euros at 0.9254 a
US dollar: its money inputs carry the code, and it holds no review.

Each is a new copy where a test takes ``copy.deepcopy``; the module's own are never changed."""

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


def _mature_years() -> list[dict[str, Any]]:
    """The 20 years of a wide moat's runway: the analysts' growth in years 2 and 3, a fade to the
    long-term growth through year 8, and a return on new capital that follows the hurdle rate."""
    years = []
    earnings = (13.82 - 0.42) * SHARES
    growths = [None, 0.134, 0.10, 0.092, 0.084, 0.076, 0.068, 0.06] + [0.06] * 12
    for t in range(1, 21):
        growth = growths[t - 1]
        if growth is not None:
            earnings *= 1 + growth
        paid = growths[t] if t < 20 else 0.03
        kept = (paid or 0.03) / 0.14
        cash = earnings * (1 - kept)
        source = "first" if t == 1 else "analysts" if t <= 3 else "fade" if t <= 8 else "long-term"
        years.append(
            {
                "year": t,
                "growth": growth,
                "growthSource": source,
                "earnings": earnings,
                "paidGrowth": paid,
                "paidSource": "analysts" if t <= 2 else "fade" if t <= 7 else "long-term",
                "returnOnCapital": 0.14,
                "kept": kept,
                "cash": cash,
                "valueToday": cash / 1.10**t,
            }
        )
    return years


_YEARS = _mature_years()
_YEARS_TODAY = sum(y["valueToday"] for y in _YEARS)
_TOTAL = REVIEWED * SHARES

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
    "steps": {
        "route": MG,
        "currency": "USD",
        "fxRate": 1.0,
        "hurdleRate": 0.10,
        "terminalGrowth": 0.03,
        "year1": {
            "ntmEps": 13.82,
            "stockPay": 0.0,
            "oneTime": 0.42,
            "guided": None,
            "cycleGap": 0.0,
            "earnings": _YEARS[0]["earnings"],
        },
        "longTermGrowth": 0.06,
        "fadeYears": 5,
        "holdYears": 12,
        "runway": 20,
        "moat": "Wide",
        "runwayReturn": 0.14,
        "terminalReturn": 0.14,
        "chargeOff": False,
        "years": _YEARS,
        "terminalMultiple": 12.86,
        "terminalValue": (_TOTAL - _YEARS_TODAY) * 1.10**20,
        "terminalToday": _TOTAL - _YEARS_TODAY,
        "yearsToday": _YEARS_TODAY,
        "total": _TOTAL,
        "dilutedShares": SHARES,
        "committedShares": 0.0,
        "outside": 0.0,
        "valueInCurrency": REVIEWED,
        "value": REVIEWED,
        "noGrowthValue": None,
    },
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
    "steps": {
        **MATURE["steps"],
        "currency": "EUR",
        "fxRate": EUR_RATE,
        "hurdleRate": 0.09,
        "valueInCurrency": EURO_VALUE * EUR_RATE,
        "value": EURO_VALUE,
        "total": EURO_VALUE * EUR_RATE * EURO_SHARES,
        "dilutedShares": EURO_SHARES,
    },
    "flags": [],
    "held": None,
    "ended": [],
    "refused": [],
    "leftOut": [],
}
