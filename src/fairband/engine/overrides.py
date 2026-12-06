"""Overrides: the inputs an agent or the owner may change, the rules an override must pass, and
the engine's own reading of each input (spec 2026-11-06 Tier 2, 10.1 to 10.3; ``method.md`` 14).

An override changes one tagged input. ``TAGS`` names the twenty-seven inputs, the routes that
read each, its unit and, for the three word inputs, its words; the numeric ranges are the
policy's ``override_ranges``, but the two rates' (``RATE_RANGES``, the settings' own ranges), the
ends included but the lower end, 0, of the two NTM anchors, the runway return, the diluted share
count and the committed shares, which each must be above (``TagSpec.low_open``). One of them,
``moat.class``, is a sensitivity reading's axis alone: the class is the moat table's, which an
agent sets with ``moat_set``, so no override changes it (spec 2026-11-19 8.7). Two of them,
``rate.required_return`` and ``rate.terminal_growth``, a company's own hurdle rate and terminal
growth, are the owner's alone (spec 2026-12-05 valuation tab, 5.5). So an agent may change
twenty-four inputs, and the owner twenty-six, every input but the moat class.
``LABELS`` names each input's bridge line in a reader's words. ``check_override`` applies the
rules in this order and answers with the first one broken: the moat class, refused
``refused-locked`` with ``MOAT_SET`` whatever else the override holds; a locked input
(``LOCKED``); a rate whose principal is not the owner, refused ``refused-locked`` with its
``OWNERS_ALONE`` sentence; a tag that is not an input; a route that does not read the tag; a
value outside its words or its range, or a lasting override of a period-tied input, but the
stock pay at 0, the one figure that holds from period to period, for a company that pays no stock
(``TagSpec.lasting_value``, spec 2026-11-13 7.3); no evidence, an NTM anchor (``earnings.ntm``, ``revenue.ntm``) without a
guidance record among its evidence, or a belief or held rate above the sales class's 90th
percentile without a filing or a transcript (when the policy's
``override_primary_evidence_above_p90`` holds). The rule reads the evidence's kinds
alone: the records an NTM anchor cites must hold a gaap record of one of its metrics for a fiscal
year, an EPS or a net income record for the NTM EPS and a revenue record for the NTM revenue
(``ANCHOR_METRICS``, ``anchor_misfit``), which the override route checks on the records before
the rules, since it reads them. A passing override is ``("applied", "")``; a refused one names
its state and a sentence its writer can act on.
The three evidence rules are an agent's (spec 2026-12-05 valuation tab, 5.2): an override whose
principal is the owner passes them with no evidence, and every rule before them binds the owner
as written, but the one that keeps the two rates for the owner. The owner chooses no lifetime:
``owner_lifetime`` reads it from the input, period-tied for an input that takes a period-tied
override only, the stock pay included, else lasting.
``check_input`` applies the rules after the moat class's, the value's without the lifetime: the
rules on the input and its value, which a sensitivity reading's values meet and no others,
since a reading changes no input (``method.md`` 14.8); so a reading may vary the moat class, and,
an agent's, neither rate.

A company in another currency (spec 2026-11-10 7.3): an input in ``USD`` or ``USD a share`` is
read in the reporting currency, so its range's ends are the policy's × the rate (units of the
currency per USD), rounded half up to two decimals, the figure the refusal prints, an end that
stands for no bound staying one, and the refusal names the currency: "earnings.ntm takes above 0
to 32,956 TWD a share", "earnings.nri_gap takes −3,295.6 to 3,295.6 TWD a share". ``unit_in``
names such an input's unit in the currency; ``types.money_of`` reads a snapshot's rate and
currency.

The routes read an override through ``route_steps.chosen``; ``route.value_company`` takes the
applied ones as a mapping by tag. ``current_reading`` is the engine's reading of an input from a
result's intermediates, ``None`` where the result holds none: the bridge's old value and the
value a period-tied override corrected. A balance line reads the reported figure the result
cites, ``None`` when no line is on file (the bridge then counts it as nil) or the result cites
none; the minority interest reads its line as the newest sheet presents it, its DATA entry
``minority_interest``, so a figure at or below zero reads as it stands, though the route counts
it as nil (spec 2026-11-13 13). The runway return reads ``None`` with the charge off. The engine
finds no non-recurring gap (spec 2026-11-19 7.1): a mature route's ``nri_gap`` is an agent's
figure, ``None`` without one, so a Mature Growth or Mature Stable result without one reads 0.0 (a
refusal, the route its phase takes), a bridge's old value 0.00, and every other route none; a
result stored before method 1.7 reads the gap the engine found then. It finds no cycle gap
either: a mature route writes ``cycle_gap`` into its intermediates only under an override, so a
Mature Growth or Mature Stable result without one reads 0.0 (a refusal, the route its phase
takes). Nor does it find a one-time item in the NTM consensus: the Mature Growth route
writes ``ntm_nri``, the amount it took off year 1, only under an override, so a Mature Growth
result without one reads 0.0 (a refusal, the route its phase takes) and every other route none
(spec 2026-11-14 5). The stock pay reads the trailing figure the Mature Growth anchor read
(``sbc_ttm``), and the stock-pay basis the anchor's basis in the input's words, ``None`` on an
unknown basis (spec 2026-11-13 7.2). The NTM earnings read the anchor the Mature Growth route
stored, before the cycle gap came off it and after the one-time item: the EPS an override would
stand in for to give the result, since a guided EPS stands in for the consensus with its items
and leaves the item unread; the NTM revenue reads the year one the revenue-growth or Decline
route stored, none on a Decline row with no usable consensus. The two revenue steps read the
consensus's steps as found, the Mature Growth charge's ``revenue_steps_found``, never an agent's
step, which the charge's ``revenue_steps`` holds: none where the consensus gives no step, and on
every other route; a result stored before the charge kept the steps found reads its
``revenue_steps``, which then held them as found (spec 2026-11-14 6.1).
The moat class reads the intermediates' ``moat``, else (a Start-up row) the word leading the
note of the ``moat_class`` input, whatever its tag: the moat table's file row, the owner's or an
agent's (spec 2026-11-19 8.5).
The engine finds no value outside the business either: a valued route writes
``outside_value_per_share`` only under an override, so a result without one reads 0.0 on every
route but Start-up, which reads none.
The diluted share count reads the count the result cites: its intermediates' ``shares`` less
the ``shares_committed`` a route writes beside it under ``shares.committed``, else the reported
count's DATA entry or the JUDGMENT entry in its place; so the committed shares never pass for a
corrected count. The engine finds no committed shares: their reading is nil on every result
(spec 2026-11-14 4). An override at the engine's reading moves nothing. The two rates read none:
the setting is the policy's, not the result's, and ``rates.setting_of`` gives it.

``INPUT_OF`` names the route's own entry each tag stands for in a result's inputs: a result
valued under an override cites the JUDGMENT entry in its place, so no DATA or RULE entry carries
the agent's figure under the vendor's or the policy's provenance. A rate stands for the RULE
entry of its setting, ``required_return`` or ``terminal_growth``. The outside value stands for
none: the engine reads no such figure.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal, TypeIs, cast, get_args

from fairband.engine.types import Phase, Route, ValuationResult
from fairband.policy import REQUIRED_RETURN_RANGE, TERMINAL_GROWTH_RANGE, Policy

OverrideTag = Literal[
    "phase",
    "rate.required_return",
    "rate.terminal_growth",
    "earnings.ntm",
    "revenue.ntm",
    "growth.belief",
    "path.hold",
    "path.step_2",
    "path.step_3",
    "revenue.step_2",
    "revenue.step_3",
    "moat.class",
    "margin.target",
    "capital.sales_to_capital",
    "return.runway",
    "earnings.nri_gap",
    "earnings.sbc",
    "earnings.sbc_basis",
    "earnings.ntm_nri",
    "earnings.cycle_gap",
    "decline.rate",
    "balance.debt",
    "balance.cash",
    "balance.minority",
    "shares.diluted",
    "shares.committed",
    "value.outside",
]
# The bridge's order, the method's step order (spec 10.4); a company's own two rates right after
# the phase, before every other input (spec 2026-12-05 valuation tab, 5.5); the two revenue steps
# right after the two consensus steps (spec 2026-11-14 6.1); the two stock-pay inputs right after
# the non-recurring gap, the figure first (spec 2026-11-13 7.2); the one-time item right before
# the cycle gap, the order in which the two come off year 1 (spec 2026-11-14 5); the minority
# interest right after cash (spec 2026-11-13 13); the count and the value outside the business
# last, after the balance sheet (spec 2026-11-09 8), the committed shares right after the count
# (spec 2026-11-14 4).
BRIDGE_ORDER: tuple[OverrideTag, ...] = (
    "phase",
    "rate.required_return",
    "rate.terminal_growth",
    "earnings.ntm",
    "revenue.ntm",
    "path.step_2",
    "path.step_3",
    "revenue.step_2",
    "revenue.step_3",
    "path.hold",
    "growth.belief",
    "earnings.nri_gap",
    "earnings.sbc",
    "earnings.sbc_basis",
    "earnings.ntm_nri",
    "earnings.cycle_gap",
    "margin.target",
    "capital.sales_to_capital",
    "return.runway",
    "decline.rate",
    "moat.class",
    "balance.debt",
    "balance.cash",
    "balance.minority",
    "shares.diluted",
    "shares.committed",
    "value.outside",
)
Lifetime = Literal["lasting", "period-tied"]
State = Literal[
    "applied",
    "refused-locked",
    "refused-evidence",
    "refused-unit",
    "refused-not-input",
    "refused-route",
    "dropped",
]
# The ledger's principals (``store.ledger.Principal``), restated: the engine imports no store.
Principal = Literal["owner", "agent", "system"]


@dataclass(frozen=True)
class TagSpec:
    """An input an override may change: the routes that read it, the unit the engine reads it in,
    its words (``None`` for a number, whose range is the policy's, a rate's the setting's
    ``RATE_RANGES``), whether only a period-tied override may change it, and whether its range's
    lower end is excluded: an NTM anchor must be above 0, as the route's own positive-anchor rule
    asks of the consensus, and so must a share
    count, as the guard asks of the reported one, and the committed shares, and the runway
    return, which the charge divides by. ``lasting_value`` is the one value a lasting override of
    such a period-tied input may take, ``None`` for none: the stock pay may last at 0, for a
    company that pays no stock (spec 2026-11-13 7.3)."""

    tag: OverrideTag
    routes: frozenset[Route]
    unit: str
    words: tuple[str, ...] | None
    period_tied_only: bool
    low_open: bool
    lasting_value: float | None = None


@dataclass(frozen=True)
class Override:
    """An applied override as the engine reads it: the stored id (``None`` before it is stored),
    the input, the new value, who made it and when, and why. ``rescaled`` is the words of a
    scaling at a split, "entered as $30.00 a share before the 2-for-1 split of 27 Jan 2027", when
    the store hands the engine a figure made before one on the new basis (spec 2026-11-14 7;
    ``refresh.reviews.engine_overrides``); ``None`` for a figure as entered. The engine knows no
    split: it reads the value, and the words go on the JUDGMENT entry and the review's note."""

    id: int | None
    tag: OverrideTag
    value: float | str
    principal: Principal
    actor: str | None
    at: datetime
    reason: str
    rescaled: str | None = None


Overrides = Mapping[OverrideTag, Override]

_ALL: frozenset[Route] = frozenset(get_args(Route))
_MATURE: frozenset[Route] = frozenset({"mature-growth", "mature-stable"})
_GROWTH: frozenset[Route] = frozenset({"revenue-growth"})
_BALANCE: frozenset[Route] = frozenset({"revenue-growth", "decline", "start-up"})
# The routes whose value reads a consensus step; the Mature Stable value reads none.
_STEPS: frozenset[Route] = frozenset({"mature-growth", "revenue-growth", "decline"})
# The six phases, the words a ``phase`` override takes; the route rule reads a value as a phase
# only when it is one of them (``refresh.reviews.row_route``, ``web.reviews_api.judged_route``).
PHASES: tuple[str, ...] = get_args(Phase)
_MOATS = ("None", "Narrow", "Wide")
_BASES = ("includes", "excludes")  # whether the consensus EPS includes stock pay or excludes it


def _spec(
    tag: OverrideTag,
    routes: frozenset[Route],
    unit: str,
    words: tuple[str, ...] | None = None,
    period_tied_only: bool = False,
    low_open: bool = False,
    lasting_value: float | None = None,
) -> TagSpec:
    return TagSpec(tag, routes, unit, words, period_tied_only, low_open, lasting_value)


TAGS: dict[OverrideTag, TagSpec] = {
    s.tag: s
    for s in (
        _spec("phase", _ALL, "phase", PHASES),
        # a company's own rates, the owner's alone, in US dollar terms as the settings are
        _spec("rate.required_return", _ALL, "ratio"),
        _spec("rate.terminal_growth", _ALL, "ratio"),
        _spec("earnings.ntm", frozenset({"mature-growth"}), "USD a share", low_open=True),
        _spec("revenue.ntm", _GROWTH | {"decline"}, "USD", low_open=True),
        _spec("growth.belief", frozenset({"mature-growth"}), "ratio"),
        _spec("path.hold", _GROWTH, "ratio"),
        _spec("path.step_2", _STEPS, "ratio"),
        _spec("path.step_3", _STEPS, "ratio"),
        # the revenue growth the Mature Growth charge pays for (spec 2026-11-14 6.1); on the
        # revenue-growth and Decline routes the consensus steps are the revenue steps already
        _spec("revenue.step_2", frozenset({"mature-growth"}), "ratio", period_tied_only=True),
        _spec("revenue.step_3", frozenset({"mature-growth"}), "ratio", period_tied_only=True),
        _spec("moat.class", _MATURE | _GROWTH | {"start-up"}, "class", _MOATS),
        _spec("margin.target", _GROWTH | {"start-up"}, "ratio"),
        _spec("capital.sales_to_capital", _GROWTH | {"decline"}, "multiple"),
        _spec("return.runway", _MATURE, "ratio", low_open=True),
        _spec("earnings.nri_gap", _MATURE, "USD a share"),
        _spec(
            "earnings.sbc",
            frozenset({"mature-growth"}),
            "USD",
            period_tied_only=True,
            lasting_value=0.0,
        ),
        _spec("earnings.sbc_basis", frozenset({"mature-growth"}), "basis", _BASES),
        _spec(
            "earnings.ntm_nri",
            frozenset({"mature-growth"}),
            "USD a share",
            period_tied_only=True,
        ),
        _spec("earnings.cycle_gap", _MATURE, "USD a share"),
        _spec("decline.rate", frozenset({"decline"}), "ratio"),
        _spec("balance.debt", _BALANCE, "USD", period_tied_only=True),
        _spec("balance.cash", _BALANCE, "USD", period_tied_only=True),
        _spec("balance.minority", _BALANCE, "USD", period_tied_only=True),
        _spec("shares.diluted", _ALL, "shares", period_tied_only=True, low_open=True),
        _spec("shares.committed", _ALL, "shares", period_tied_only=True, low_open=True),
        _spec("value.outside", _ALL - {"start-up"}, "USD a share"),
    )
}

# Each input's line on the bridge, in a reader's words: the cycle gap reads as a cycle judgment,
# not as a one-time item, which has its own line.
LABELS: dict[OverrideTag, str] = {
    "phase": "phase",
    "rate.required_return": "hurdle rate",
    "rate.terminal_growth": "terminal growth",
    "earnings.ntm": "NTM earnings",
    "revenue.ntm": "NTM revenue",
    "growth.belief": "belief",
    "path.hold": "held rate",
    "path.step_2": "consensus step 2",
    "path.step_3": "consensus step 3",
    "revenue.step_2": "revenue step 2",
    "revenue.step_3": "revenue step 3",
    "moat.class": "moat",
    "margin.target": "target margin",
    "capital.sales_to_capital": "sales to capital",
    "return.runway": "runway return",
    "earnings.nri_gap": "non-recurring gap",
    "earnings.sbc": "stock pay",
    "earnings.sbc_basis": "stock-pay basis",
    "earnings.ntm_nri": "one-time item in the NTM consensus",
    "earnings.cycle_gap": "mid-cycle earnings",
    "decline.rate": "decline rate",
    "balance.debt": "debt",
    "balance.cash": "cash",
    "balance.minority": "minority interest",
    "shares.diluted": "diluted shares",
    "shares.committed": "committed shares",
    "value.outside": "outside the business",
}

# The route's own entry in a result's inputs that each tag stands for. The two gaps, the
# one-time item and the two revenue steps stand for none: the engine finds no gap, a route cites
# the NTM consensus as found as data, and no revenue step. An NTM anchor stands for its consensus
# figure's entry; Mature Growth's NTM net income entry keeps the consensus, on the reported count
# under a ``shares.diluted`` too. The stock pay stands for the stored trailing figure's entry; the
# stock-pay basis for none, since a route cites the basis as no input. The count stands for the
# reported count every result cites; the committed shares and the outside value for none, since
# the engine reads no such figure. A rate stands for the RULE entry of its setting.
INPUT_OF: dict[OverrideTag, str] = {
    "rate.required_return": "required_return",
    "rate.terminal_growth": "terminal_growth",
    "earnings.ntm": "ntm_eps",
    "revenue.ntm": "ntm_revenue",
    "growth.belief": "belief",
    "path.step_2": "path_step_2",
    "path.step_3": "path_step_3",
    "moat.class": "moat_class",
    "margin.target": "target_margin",
    "capital.sales_to_capital": "sales_to_capital",
    "return.runway": "runway_return",
    "earnings.sbc": "sbc_ttm",
    "balance.debt": "debt",
    "balance.cash": "cash",
    "balance.minority": "minority_interest",
    "shares.diluted": "shares_diluted",
}

# The reported figures, locked; the diluted count changes only through ``shares.diluted``.
_REPORTED = ("price", "shares_diluted", "market_cap", "revenue", "operating_income", "eps")
LOCKED: dict[str, str] = {
    "required_return": "r is a locked input: the hurdle rate",
    "terminal_growth": "g_T is a locked input: the terminal growth ceiling",
    "runway_years": "the runway years are a locked input: the moat sets them",
    "fade_years": "the fade years are a locked input: a policy value",
    "margin_of_safety": "the margin of safety is a locked input: the moat sets it",
    "fair_band": "the fair band is a locked input: a policy value",
    "trim_multiple": "the trim multiple is a locked input: a policy value",
    "terminal_return": "the terminal return follows the moat",
    "deciles": "the deciles are a locked input: the universe's",
    "growth_word": "the growth word is a locked input: the deciles set it",
    **{name: f"{name} is reported data" for name in _REPORTED},
}

# The refusal of an override of the moat class, which the moat table holds and an agent's verdict
# sets (spec 2026-11-19 8.7).
MOAT_SET = "moat.class is the moat table's: record the verdict with moat_set"

# A company's own two rates (spec 2026-12-05 valuation tab, 5.5): their ranges are the settings'
# own, never ``override_ranges``, and an override of either by any principal but the owner is
# refused ``refused-locked`` with its sentence. The locked names ``required_return`` and
# ``terminal_growth`` keep theirs.
RATE_RANGES: dict[OverrideTag, tuple[float, float]] = {
    "rate.required_return": REQUIRED_RETURN_RANGE,
    "rate.terminal_growth": TERMINAL_GROWTH_RANGE,
}
OWNERS_ALONE: dict[str, str] = {
    "rate.required_return": "the hurdle rate is the owner's alone",
    "rate.terminal_growth": "the terminal growth is the owner's alone",
}

# Each route's name in a sentence: the route rule's refusal and the system's drop of an override the
# row's route does not read (``refresh.reviews.OFF_ROUTE``).
ROUTE_NAMES: dict[Route, str] = {
    "mature-growth": "Mature Growth",
    "mature-stable": "Mature Stable",
    "revenue-growth": "revenue-growth",
    "decline": "Decline",
    "start-up": "Start-up",
}
# The Mature Growth anchor's basis as ``earnings.sbc_basis`` names it; an unknown basis has no word.
_BASIS_WORDS: dict[str, str] = {"includes-sbc": "includes", "excludes-sbc": "excludes"}
_PRIMARY = frozenset({"filing", "transcript"})
_ABOVE_P90: dict[str, str] = {"growth.belief": "a belief", "path.hold": "a held rate"}
# The anchors a clear guidance may replace: an override of one cites a guidance record.
_NTM_ANCHORS = frozenset({"earnings.ntm", "revenue.ntm"})
NO_GUIDANCE = "an NTM anchor override needs a guidance record among its evidence"
# The metrics of the guidance record an NTM anchor reads, a gaap record for a fiscal year: the
# reported basis, and a full year, the only figures that may stand in for the consensus. The NTM
# EPS may rest on a net income record, which the agent divides by the count the company's EPS is
# per (spec 2026-11-14 9).
ANCHOR_METRICS: dict[str, frozenset[str]] = {
    "earnings.ntm": frozenset({"eps", "net_income"}),
    "revenue.ntm": frozenset({"revenue"}),
}
# The policy's stand-in for a range with no upper bound (10^15 dollars: the balance corrections
# and the NTM revenue); a refusal names such a range by its lower end alone.
NO_BOUND = 1e15
# The units of money: a total and a figure a share, in USD as ``TAGS`` names them.
_MONEY = frozenset({"USD", "USD a share"})
_CENTS = Decimal("0.01")  # a money end in another currency is checked and printed to two decimals


_ROUTE_OF: dict[Phase, Route] = {
    "Start-up": "start-up",
    "Young Growth": "revenue-growth",
    "High Growth": "revenue-growth",
    "Mature Growth": "mature-growth",
    "Mature Stable": "mature-stable",
    "Decline": "decline",
}


def route_of(phase: Phase) -> Route:
    """The route a phase takes: High Growth and Young Growth the revenue-growth route, every other
    phase its own."""
    return _ROUTE_OF[phase]


def anchor_misfit(tag: str) -> str:
    """The refusal of an override of the NTM anchor ``tag`` whose guidance records hold no gaap
    record of one of the anchor's metrics for a fiscal year (``ANCHOR_METRICS``), the metrics
    named in alphabetical order: "of eps or net_income"."""
    metrics = " or ".join(sorted(ANCHOR_METRICS[tag]))
    return f"an NTM anchor override needs a gaap guidance record of {metrics} for a fiscal year"


def check_override(
    tag: str,
    value: float | str,
    route: Route,
    policy: Policy,
    evidence_kinds: Sequence[str],
    lifetime: Lifetime,
    cap: float | None,
    *,
    fx_rate: float = 1.0,
    currency: str = "USD",
    principal: Principal = "agent",
) -> tuple[State, str]:
    """``("applied", "")``, or the first rule ``value`` breaks for ``tag`` on ``route``, in the
    order of the module's docstring, with its sentence. ``cap`` is the sales class's 90th
    percentile, ``None`` when the row has none; ``fx_rate`` and ``currency`` are the row's, which
    ``check_input`` reads a money range in. The three evidence rules are an agent's: the
    ``principal`` ``owner`` passes them with no evidence (spec 2026-12-05 valuation tab, 5.2), and
    the two rates are the owner's alone (5.5)."""
    if tag == "moat.class":
        return "refused-locked", MOAT_SET
    state, message = check_input(
        tag, value, route, policy, fx_rate=fx_rate, currency=currency, principal=principal
    )
    if state != "applied":
        return state, message
    lasting = _lasting_refusal(TAGS[cast(OverrideTag, tag)], value, lifetime)
    if lasting is not None:
        return "refused-unit", lasting
    if principal == "owner":
        return "applied", ""
    if not evidence_kinds:
        return "refused-evidence", "an override needs evidence"
    if tag in _NTM_ANCHORS and "guidance" not in evidence_kinds:
        return "refused-evidence", NO_GUIDANCE
    if (
        tag in _ABOVE_P90
        and cap is not None
        and policy.override_primary_evidence_above_p90
        and _number(value)
        and value > cap
        and not _PRIMARY & set(evidence_kinds)
    ):
        return "refused-evidence", (
            f"{_ABOVE_P90[tag]} above the base rate's 90th percentile needs a filing or a "
            "transcript"
        )
    return "applied", ""


def owner_lifetime(tag: OverrideTag) -> Lifetime:
    """``period-tied`` for an input that takes a period-tied override only, else ``lasting``:
    the owner chooses no lifetime, so the stock pay, which an agent may set lasting at 0, is
    period-tied for the owner (spec 2026-12-05 valuation tab, 5.4)."""
    return "period-tied" if TAGS[tag].period_tied_only else "lasting"


def _lasting_refusal(spec: TagSpec, value: float | str, lifetime: Lifetime) -> str | None:
    """Why a lasting override of the period-tied input ``spec`` cannot take ``value``, or
    ``None``: a period-tied override, an input any lifetime may change, or the one value a
    lasting override of the input may take (``TagSpec.lasting_value``)."""
    if lifetime != "lasting" or not spec.period_tied_only or value == spec.lasting_value:
        return None
    if spec.lasting_value is None:
        return f"{spec.tag} is period-tied only"
    return f"a lasting {spec.tag} takes {_signed(spec.lasting_value)} only: a figure is period-tied"


def check_input(
    tag: str,
    value: float | str,
    route: Route,
    policy: Policy,
    *,
    fx_rate: float = 1.0,
    currency: str = "USD",
    principal: Principal = "agent",
) -> tuple[State, str]:
    """``("applied", "")``, or the first of the input's own rules ``value`` breaks for ``tag`` on
    ``route``, with its sentence: a locked input, a rate whose ``principal`` is not the owner
    (``OWNERS_ALONE``), a tag that is not an input, a route that does not read it, a value outside
    its words or its range. A money input's range is read in the row's ``currency`` at
    ``fx_rate``, its units per USD (the module docstring)."""
    if tag in LOCKED:
        return "refused-locked", LOCKED[tag]
    if tag in OWNERS_ALONE and principal != "owner":
        return "refused-locked", OWNERS_ALONE[tag]
    if tag not in TAGS:
        return "refused-not-input", f"{tag} is not an input"
    spec = TAGS[tag]
    if route not in spec.routes:
        return "refused-route", f"the {ROUTE_NAMES[route]} route does not read {tag}"
    unit = _unit_refusal(spec, value, policy, fx_rate, currency)
    if unit is not None:
        return "refused-unit", unit
    return "applied", ""


def _unit_refusal(
    spec: TagSpec, value: float | str, policy: Policy, fx_rate: float, currency: str
) -> str | None:
    """Why ``value`` is not one the input takes, or ``None``: a word outside its words, a number
    outside its range (the ends included), a rate's the setting's own (``RATE_RANGES``), a money
    range's ends in another currency ``_scaled`` by ``fx_rate``."""
    if spec.words is not None:
        if not isinstance(value, str) or value not in spec.words:
            return f"{spec.tag} takes {', '.join(spec.words[:-1])} or {spec.words[-1]}"
        return None
    low, high = range_in(spec.tag, policy, fx_rate=fx_rate, currency=currency)
    if not _number(value) or not _within(value, low, high, spec.low_open):
        found = range_text(low, high, spec.unit, low_open=spec.low_open, currency=currency)
        return f"{spec.tag} takes {found}"
    return None


def range_in(
    tag: OverrideTag, policy: Policy, *, fx_rate: float = 1.0, currency: str = "USD"
) -> tuple[float, float]:
    """The range of the number input ``tag`` in a row's ``currency`` at ``fx_rate``, the one its
    rule checks a value against and its refusal prints: a rate's the setting's own
    (``RATE_RANGES``), every other input's the policy's; a money range's ends in another currency
    ``_scaled`` by the rate, an upper end that stands for no bound staying one. The Valuation tab
    shows it beside the input (spec 2026-12-05 valuation tab, 5.8)."""
    own = RATE_RANGES.get(tag)
    low, high = policy.override_ranges[tag] if own is None else own
    if TAGS[tag].unit in _MONEY and currency != "USD":
        low, high = _scaled(low, fx_rate), high if high >= NO_BOUND else _scaled(high, fx_rate)
    return low, high


def _scaled(end: float, fx_rate: float) -> float:
    """A money end in another currency: the policy's × the rate, rounded half up to two decimals,
    so the range checked is the one its refusal prints."""
    return float(Decimal(repr(end * fx_rate)).quantize(_CENTS, rounding=ROUND_HALF_UP))


def _within(x: float, low: float, high: float, low_open: bool) -> bool:
    """Whether ``x`` lies in the range, its upper end included and its lower end unless
    ``low_open``."""
    return (low < x if low_open else low <= x) and x <= high


def _number(value: object) -> TypeIs[float]:
    return isinstance(value, int | float) and not isinstance(value, bool)


def range_text(
    low: float, high: float, unit: str, *, low_open: bool = False, currency: str = "USD"
) -> str:
    """A range in the input's unit: percents for a ratio, dollars for money (a share for the two
    gaps, the NTM EPS and the value outside the business), whole shares grouped by thousands for
    the share count, the figures for a multiple; a negative end with the minus sign, and "above"
    before a lower end the range excludes. Money in another ``currency`` than USD is its figures
    grouped by thousands, with the decimals each has up to two, and the unit after them, "above 0
    to 32,956 TWD a share", "−3,295.6 to 3,295.6 TWD a share". An upper end
    of ``NO_BOUND`` or more stands for no bound and is not written: the range names its lower
    end alone, "$0 or more", "0 TWD or more", or "above $0" when it excludes it. The override's
    refusal and the secondary valuation's driver refusals write their ranges with it."""
    if unit in _MONEY and currency != "USD":
        per = f" {unit_in(unit, currency)}"
    else:
        per = {"USD a share": " a share", "shares": " shares"}.get(unit, "")
    if high >= NO_BOUND:
        low_end = f"{_end(low, unit, currency)}{per}"
        return f"above {low_end}" if low_open else f"{low_end} or more"
    above = "above " if low_open else ""
    return f"{above}{_end(low, unit, currency)} to {_end(high, unit, currency)}{per}"


def unit_in(unit: str, currency: str) -> str:
    """``unit``, an input's unit as ``TAGS`` names it, in a row's reporting ``currency``: ``USD``
    and ``USD a share`` become the code and ``<code> a share``; any other unit stays."""
    return unit.replace("USD", currency, 1) if unit in _MONEY else unit


def _end(x: float, unit: str, currency: str) -> str:
    """One end of a range in the input's unit (``range_text``)."""
    if unit == "ratio":
        return f"{_signed(x * 100)}%"
    if unit in _MONEY:
        return _dollars(x) if currency == "USD" else _figure(x)
    if unit == "shares":
        return f"{x:,.0f}"
    return _signed(x)


def _signed(x: float) -> str:
    return f"{'−' if x < 0 else ''}{abs(x):g}"


def _figure(x: float) -> str:
    """A money end in another currency, grouped by thousands with the decimals it has, at most
    two (``_scaled`` rounds it to them), a negative one with the minus sign."""
    text = f"{abs(x):,.2f}".rstrip("0").rstrip(".")
    return f"{'−' if x < 0 else ''}{text}"


def _dollars(x: float) -> str:
    return f"{'−' if x < 0 else ''}${abs(x):,.0f}"


def current_reading(result: ValuationResult, tag: OverrideTag) -> float | str | None:
    """The engine's reading of ``tag``'s input on ``result``, from its intermediates; ``None``
    where it holds none."""
    found = _reading(result, tag)
    return found if isinstance(found, int | float | str) and not isinstance(found, bool) else None


def _reading(result: ValuationResult, tag: OverrideTag) -> Any:
    im = result.intermediates
    match tag:
        case "phase":
            return result.phase.phase
        case "rate.required_return" | "rate.terminal_growth":
            # the setting is the policy's, not the result's: ``rates.setting_of`` gives it
            return None
        case "earnings.ntm":
            # the anchor before the cycle gap came off it: the figure an override stands in for to
            # give this result; not before the one-time item, which a guided EPS leaves unread
            # (spec 2026-11-14 5), so the EPS that gives the result already has it off
            ntm_eps = _at(im, "anchor", "ntm_eps")
            return None if ntm_eps is None else ntm_eps + im.get("cycle_gap", 0.0)
        case "revenue.ntm":
            # year one as the route stored it, none on a Decline row with no usable consensus
            return _first(
                im.get("ntm_revenue"),
                _at(im, "revenue_path", "ntm_revenue"),
                _at(im, "runoff_path", "ntm_revenue"),
            )
        case "growth.belief":
            return _at(im, "belief", "rate")
        case "path.hold":
            # the held rate: the hold when one is set (the cap, or an agent's), else g_3 resolved
            if "revenue_path" not in im:
                return None
            return _first(_at(im, "revenue_path", "hold"), _at(im, "path_steps", 1))
        case "path.step_2" | "path.step_3":
            k = 0 if tag == "path.step_2" else 1
            for steps in ("path_steps",), ("revenue_path", "steps"), ("runoff_path", "steps"):
                if _at(im, *steps) is not None:
                    return _at(im, *steps, k)
            return None
        case "revenue.step_2" | "revenue.step_3":
            # the consensus's step as found, never an agent's (spec 2026-11-14 6.1); a result
            # stored before the charge kept the steps found has its charge's steps, then as found
            if _route(result) not in TAGS[tag].routes:
                return None
            found = _first(
                _at(im, "charge", "revenue_steps_found"), _at(im, "charge", "revenue_steps")
            )
            return _at(found, 0 if tag == "revenue.step_2" else 1)
        case "moat.class":
            # a Start-up row's intermediates hold no moat: the word leading the class's note, the
            # file's RULE entry or the owner's or an agent's JUDGMENT (spec 2026-11-19 8.5)
            return im.get("moat", _class_word(result))
        case "margin.target":
            return _first(
                _at(im, "target_margin", "value"), _at(im, "requirement", "target_margin", "value")
            )
        case "capital.sales_to_capital":
            return _first(
                _at(im, "sales_to_capital", "value"),
                _at(im, "requirement", "sales_to_capital", "value"),
            )
        case "return.runway":
            # with the charge off the value is the terminal return, which charges nothing
            if _at(im, "runway_return", "used") == "off":
                return None
            return _at(im, "runway_return", "value")
        case "earnings.nri_gap":
            # the figure a result stored: an agent's gap, or the gap found before method 1.7; the
            # engine finds none, so nil on a mature route without one (spec 2026-11-19 7.1)
            found = im.get("nri_gap")
            if found is not None:
                return found
            return 0.0 if _route(result) in TAGS[tag].routes else None
        case "earnings.sbc":
            # the trailing stock pay the Mature Growth anchor read
            return im.get("sbc_ttm")
        case "earnings.sbc_basis":
            return _BASIS_WORDS.get(im.get("sbc_basis", "unknown"))
        case "earnings.ntm_nri":
            # written only under an override; the engine's own reading is nil (spec 2026-11-14 5)
            return im.get("ntm_nri", 0.0) if _route(result) in TAGS[tag].routes else None
        case "earnings.cycle_gap":
            # written only under an override; the engine's own reading is nil
            return im.get("cycle_gap", 0.0) if _route(result) in TAGS[tag].routes else None
        case "decline.rate":
            return _at(im, "runoff_path", "d")
        case "balance.debt" | "balance.cash":
            return _balance(result, tag.removeprefix("balance."))
        case "balance.minority":
            # the line as the sheet presents it, read as debt and cash are (``_balance``)
            return _cited(result, "minority_interest", tag)
        case "shares.diluted":
            # the count in force less the committed shares: the count the override replaces
            if "shares" in im:
                return im["shares"] - im.get("shares_committed", 0.0)
            return _cited(result, "shares_diluted", tag)
        case "shares.committed":
            # the engine finds none; nil on every result (spec 2026-11-14 4)
            return 0.0
        case "value.outside":
            # written only under an override; the engine's own reading is nil
            if _route(result) not in TAGS[tag].routes:
                return None
            return im.get("outside_value_per_share", 0.0)


def _route(result: ValuationResult) -> Route | None:
    """The result's route; for a refusal, the route its phase takes, ``None`` without a phase."""
    if result.route is not None:
        return result.route
    phase = result.phase.phase
    return None if phase is None else route_of(phase)


def _balance(result: ValuationResult, name: str) -> Any:
    """The reported line the result cites, ``None`` when no line is on file (the bridge counts it
    as nil); on a result that cites an override in its place, the override's figure. ``None`` on
    a result that cites neither, a row refused before its route cites the line: its
    intermediates hold the nil the bridge counts, not the line."""
    return _cited(result, name, f"balance.{name}")


def _cited(result: ValuationResult, name: str, tag: str) -> Any:
    """The value of the DATA input ``name`` the result cites, or of the JUDGMENT entry of ``tag``
    in its place; ``None`` when it cites neither."""
    for x in result.inputs:
        if x.name == name and x.tag == "DATA" or x.name == tag and x.tag == "JUDGMENT":
            return x.value
    return None


def _class_word(result: ValuationResult) -> str | None:
    """The word leading the note of the input ``moat_class``, whatever its tag: the moat table's
    class, "Wide" of "Wide: <reason>"; ``None`` where the result cites none."""
    note = next((x.note for x in result.inputs if x.name == "moat_class"), None)
    return None if note is None else note.split(":", 1)[0].strip()


def _first(*xs: Any) -> Any:
    return next((x for x in xs if x is not None), None)


def _at(x: Any, *path: str | int) -> Any:
    """The value at ``path`` through dicts and lists; ``None`` where a step is absent."""
    for key in path:
        if isinstance(key, str) and isinstance(x, dict):
            x = x.get(key)
        elif isinstance(key, int) and isinstance(x, list) and key < len(x):
            x = x[key]
        else:
            return None
    return x
