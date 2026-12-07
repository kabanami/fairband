"""The steps of a valued mature result (spec 2026-12-05 valuation tab, 5.10): the engine's own
number for each line of the route's arithmetic, so the Valuation tab shows each formula with the
company's figures and computes none.

``mature_steps`` rebuilds the path and the charge from the result's intermediates, as a price
refresh does (``route.reprice``), at the result's own rates restated into its reporting currency
by its inflation differential (``rates.local_policy``): Mature Growth's by
``route_mature_growth.rebuilt``, Mature Stable's as its route builds them, the terminal growth in
every year and a hold of 0 (``method.md`` 6.1 to 6.3). It walks the years with the routes' own
year function (``mature_growth.year_by_year``): each year's cash is
``mature_growth.cash_to_equity``, the earnings less the share kept for growth, the growth the
year pays for over the return it pays at, none with the charge off; its value today is that cash
discounted at the hurdle rate. The total is ``mature_growth.value_at_belief`` on the same path and
charge, the engine's own sum. The value a share is the total over the diluted and the committed
shares plus the value outside the business, in the reporting currency, then over the rate, in US
dollars: the result's value.

Each year names where its two growth figures come from (``Source``): ``"first"``, year 1, which
grows from nothing; ``"analysts"``, the consensus step of year 2 or 3, an agent's or the owner's
in its place; ``"stand-in"``, where that step is missing, the long-term growth for an earnings
step and the year's earnings step for a revenue step, missing or thin; ``"fade"``, the years from
4 that fade from year 3's figure to the long-term growth; ``"long-term"``, the years after; and
``"terminal"``, the terminal growth, which year N pays for and Mature Stable grows at in every
year.

A Wide moat's terminal return is the return its rule reads, at least the hurdle rate and at most
the hurdle rate plus the policy's spread (``method.md`` 4.7): the record holds the spread, a
setting, and that return (``_wide``), which under the floor is the measure below the hurdle rate
and not the runway return, so the page writes the rule with the figures it ran on.

``steps_of`` gives the record of any result (spec 2026-12-07 valuation tab part 2, 5.1): a
valued mature result's, else a revenue-growth result's, a Decline result's or a Start-up result's
(``steps_revenue``), the first that gives one; ``None`` for a result refused before its
arithmetic, and for a mature result with no value.
"""

import math
from dataclasses import dataclass
from typing import Literal

from fairband.engine.mature_growth import (
    Charge,
    GrowthPath,
    Year,
    cash_to_equity,
    growth_rates,
    terminal_multiple,
    value_at_belief,
    year_by_year,
)
from fairband.engine.rates import local_policy
from fairband.engine.route_mature_growth import rebuilt
from fairband.engine.route_steps import charge_for, nil
from fairband.engine.steps_revenue import (
    DeclineSteps,
    RevenueGrowthSteps,
    StartUpSteps,
    decline_steps,
    revenue_growth_steps,
    start_up_steps,
)
from fairband.engine.types import ValuationResult, cited, money_of
from fairband.policy import Moat, Policy

Source = Literal["first", "analysts", "stand-in", "fade", "long-term", "terminal"]
MatureRoute = Literal["mature-growth", "mature-stable"]
Year1 = dict[str, float | bool | None]


@dataclass(frozen=True)
class StepYear:
    """One year of the runway, in the reporting currency: its earnings and the growth into it,
    the growth it pays for and the return it pays at, the share of the earnings it keeps, the
    cash it pays to owners and that cash's value today."""

    year: int
    growth: float | None  # the earnings growth into the year; None in year 1
    growth_source: Source  # "stand-in": the long-term growth stands in for a missing step
    earnings: float
    paid_growth: float  # the growth the year pays for: the next year's revenue growth
    paid_source: Source  # "stand-in": the earnings growth stands in for a revenue step
    return_on_capital: float | None  # None: an infinite return, which charges nothing
    kept: float  # the share of the earnings kept; 0 with the charge off
    cash: float
    value_today: float


@dataclass(frozen=True)
class Steps:
    """The steps of a valued Mature Growth or Mature Stable result: the rates and the currency,
    year 1's earnings and what they rest on, the path's terms, the years, the years after the
    runway and the value a share. Money is in the reporting currency but ``value``."""

    route: MatureRoute
    currency: str
    fx_rate: float  # units of the currency per USD; 1.0 for a USD row
    hurdle_rate: float  # in the reporting currency, the result's own
    terminal_growth: float
    year1: Year1
    long_term_growth: float
    fade_years: int
    hold_years: int
    runway: int
    moat: Moat
    runway_return: float | None  # None: the charge off, the runway years charge nothing
    terminal_return: float
    wide_spread: float | None  # a Wide moat's cap above the hurdle rate; None on another moat
    wide_basis: float | None  # the return a Wide moat's terminal rule reads (_wide)
    charge_off: bool
    years: tuple[StepYear, ...]
    terminal_multiple: float
    terminal_value: float  # the earnings of the last year × the multiple
    terminal_today: float
    years_today: float
    total: float  # value_at_belief on the same path and charge
    diluted_shares: float
    committed_shares: float
    outside: float  # a share, in the reporting currency
    value_in_currency: float
    value: float  # in USD: the result's value a share
    no_growth_value: float | None  # Mature Stable alone: earnings ÷ the hurdle rate, a share


AnySteps = Steps | RevenueGrowthSteps | DeclineSteps | StartUpSteps


def steps_of(result: ValuationResult, policy: Policy) -> AnySteps | None:
    """The steps of any ``result`` under ``policy``, the policy in force: ``mature_steps``, then
    the revenue-growth route's, the Decline route's and the Start-up route's, the first that gives
    a record (a record is never false); ``None`` where none does."""
    return (
        mature_steps(result, policy)
        or revenue_growth_steps(result, policy)
        or decline_steps(result, policy)
        or start_up_steps(result, policy)
    )


def mature_steps(result: ValuationResult, policy: Policy) -> Steps | None:
    """The steps of a valued Mature Growth or Mature Stable ``result`` under ``policy``, the
    policy in force; ``None`` for a result with no value or of another route, before any
    intermediate of the two routes is read: a Wide moat's rule (``_wide``) reads one that a
    route on revenue does not keep."""
    if result.value is None or result.route not in ("mature-growth", "mature-stable"):
        return None
    im = result.intermediates
    local = local_policy(result, policy)
    diluted = _diluted(result)
    wide = _wide(result, local)
    if result.route == "mature-growth":
        path, charge = rebuilt(im, local)
        year1 = _growth_year1(result)
        sources = (_growth_sources(path), _paid_sources(path))
        hold: int = im["charge"]["hold_years"]
        route: MatureRoute = "mature-growth"
        return _steps(result, route, path, charge, hold, year1, sources, diluted, None, wide)
    g_t = local.terminal_growth
    path = GrowthPath(im["e_normalized"], (g_t, g_t), g_t, im["runway"])
    runway_return = im["runway_return"]["value"]
    charge = charge_for(runway_return, im["terminal_roic"], im["charge_off"], local, 0)
    stable: Source = "terminal"  # grown at and paid for in every year
    n = path.runway
    sources = ((stable,) * (n - 1), (stable,) * n)
    year1 = _stable_year1(result, diluted)
    epv = im["epv"]
    return _steps(result, "mature-stable", path, charge, 0, year1, sources, diluted, epv, wide)


def _steps(
    result: ValuationResult,
    route: MatureRoute,
    path: GrowthPath,
    charge: Charge,
    hold: int,
    year1: Year1,
    sources: tuple[tuple[Source, ...], tuple[Source, ...]],
    diluted: float,
    no_growth: float | None,
    wide: tuple[float | None, float | None],
) -> Steps:
    """The steps on the rebuilt ``path`` and ``charge``: ``sources`` are the sources of the
    earnings growth of years 2 to N and of the growth years 1 to N pay for; ``wide`` the Wide
    moat's spread and the return its rule reads (``_wide``)."""
    im = result.intermediates
    r, n = charge.r, path.runway
    first: Source = "first"  # year 1 grows from nothing
    growth = (None, *growth_rates(path))  # by year, from year 1
    grown = (first, *sources[0])
    paid = sources[1]
    years = tuple(
        _year(y, growth[y.t - 1], grown[y.t - 1], paid[y.t - 1], r)
        for y in year_by_year(path, charge)
    )
    years_today = 0.0
    for y in years:  # in the order value_at_belief adds them
        years_today += y.value_today
    multiple = terminal_multiple(charge.terminal_roic, r, charge.g_t)
    terminal_value = years[-1].earnings * multiple
    total = value_at_belief(path, charge)
    committed: float = im.get("shares_committed", 0.0)
    outside: float = im.get("outside_value_per_share", 0.0)
    value_in_currency = total / (diluted + committed) + outside
    fx_rate, currency = money_of(result)
    wide_spread, wide_basis = wide
    return Steps(
        route=route,
        currency=currency,
        fx_rate=fx_rate,
        hurdle_rate=r,
        terminal_growth=charge.g_t,
        year1=year1,
        long_term_growth=path.belief,
        fade_years=path.fade_years,
        hold_years=hold,
        runway=n,
        moat=im["moat"],
        runway_return=None if charge.charge_off else charge.runway_roic,
        terminal_return=charge.terminal_roic,
        wide_spread=wide_spread,
        wide_basis=wide_basis,
        charge_off=charge.charge_off,
        years=years,
        terminal_multiple=multiple,
        terminal_value=terminal_value,
        terminal_today=terminal_value / (1 + r) ** n,
        years_today=years_today,
        total=total,
        diluted_shares=diluted,
        committed_shares=committed,
        outside=outside,
        value_in_currency=value_in_currency,
        value=value_in_currency / fx_rate,
        no_growth_value=no_growth,
    )


def _year(y: Year, growth: float | None, grown: Source, paid: Source, r: float) -> StepYear:
    """Year ``y`` at the hurdle rate ``r``: ``growth`` is the earnings growth into it, ``grown``
    its source and ``paid`` the source of the growth the year pays for."""
    infinite = y.roic == math.inf
    kept = 0.0 if y.charge_off or infinite else y.h_next / y.roic
    cash = cash_to_equity(y.ni, y.h_next, y.roic, y.charge_off)
    return StepYear(
        year=y.t,
        growth=growth,
        growth_source=grown,
        earnings=y.ni,
        paid_growth=y.h_next,
        paid_source=paid,
        return_on_capital=None if infinite else y.roic,
        kept=kept,
        cash=cash,
        value_today=cash / (1 + r) ** y.t,
    )


def _growth_sources(path: GrowthPath) -> tuple[Source, ...]:
    """Where Mature Growth's earnings growth of years 2 to N comes from: the analysts' steps of
    years 2 and 3, the long-term growth standing in for a missing one; the fade from year 3's;
    the long-term growth after (``mature_growth.growth_rates``)."""
    fade = _fade_years(path.steps[1], path)
    return tuple(_source(t, path.steps, fade) for t in range(2, path.runway + 1))


def _paid_sources(path: GrowthPath) -> tuple[Source, ...]:
    """Where the growth Mature Growth's years 1 to N pay for comes from, each the next year's:
    the revenue steps of years 2 and 3, the earnings step of the year standing in for a missing
    or thin one; the fade from year 3's; the long-term growth; the terminal growth in year N
    (``mature_growth.charge_growth``)."""
    r2, r3 = path.revenue_steps or (None, None)
    fade = _fade_years(path.steps[1] if r3 is None else r3, path)
    n = path.runway
    return tuple("terminal" if t == n else _source(t + 1, (r2, r3), fade) for t in range(1, n + 1))


def _source(t: int, steps: tuple[float | None, float | None], fade: int) -> Source:
    """The source of year ``t``'s growth, from year 2, on a path whose year 2 and 3 ``steps`` are
    the figures read, ``None`` where one stands in, and which fades over ``fade`` years."""
    if t <= 3:
        return "stand-in" if steps[t - 2] is None else "analysts"
    return "fade" if t <= 3 + fade else "long-term"


def _fade_years(g3: float | None, path: GrowthPath) -> int:
    """The years over which the growth fades from year 3's ``g3`` to the long-term growth, as
    ``mature_growth.growth_rates`` fades it: the path's fade years when ``g3``, the long-term
    growth standing in for a missing one, is above it; none otherwise."""
    third = path.belief if g3 is None else g3
    return max(path.fade_years, 0) if third > path.belief else 0


def _growth_year1(result: ValuationResult) -> Year1:
    """Mature Growth's year 1 (``method.md`` 5.2 to 5.4): the analysts' NTM EPS, the stock-pay
    adjustment, the one-time item, the guided EPS (``None`` without one), the mid-cycle
    correction, each a share, nil without one, and the earnings on the diluted shares."""
    im = result.intermediates
    return {
        "ntm_eps": im["anchor"]["ntm_eps_raw"],
        "stock_pay": im["anchor"]["sbc_adjustment_per_share"],
        "one_time": im.get("ntm_nri", 0.0),
        "guided": cited(result, "earnings.ntm", "JUDGMENT"),
        "cycle_gap": im.get("cycle_gap", 0.0),
        "earnings": im["ntm_net_income"],
    }


def _stable_year1(result: ValuationResult, diluted: float) -> Year1:
    """Mature Stable's year 1 in the route's order (``method.md`` 6.1): the trailing net income;
    less the one-time items a share on the ``diluted`` shares; scaled to the median margin where
    the margin flag fires; less the mid-cycle correction a share, nil without one."""
    im = result.intermediates
    cycle: float = im.get("cycle_gap", 0.0)
    return {
        "net_income": cited(result, "net_income_ttm", "DATA"),
        "one_time": nil(im["nri_gap"]),
        "after_one_time": im["e_trailing"],
        "margin_scaled": im["margin_scaled"],
        "ttm_margin": im["ttm_margin"],
        "median_margin": im["median_margin"],
        "after_margin": im["e_normalized"] + cycle * diluted,
        "cycle_gap": cycle,
        "earnings": im["e_normalized"],
    }


def _wide(result: ValuationResult, policy: Policy) -> tuple[float | None, float | None]:
    """A Wide moat's terminal rule (``method.md`` 4.7) as ``roic.terminal_return`` ran it:
    ``(spread, basis)``, the policy's spread above the hurdle rate, a setting, and the return the
    rule holds at least the hurdle rate and at most the hurdle rate plus the spread: an
    override's runway return; else the engine's start where it is the return without goodwill;
    else the measure chosen before the floor, the floored one too (``RunwayReturn.chosen``).
    The basis is ``None`` where the rule reads no return: too few ROIC years, the hurdle rate,
    and the charge off, the cap. Both ``None`` on a Narrow or None moat, whose terminal return
    is the hurdle rate."""
    im = result.intermediates
    if im["moat"] != "Wide":
        return None, None
    spread = policy.wide_terminal_roic_spread
    judged = cited(result, "return.runway", "JUDGMENT")
    if judged is not None:
        return spread, judged
    measured = im["runway_return"]
    if measured["used"] in ("unavailable", "off"):
        return spread, None
    if measured["used"] == "without-goodwill":
        return spread, measured["value"]
    chosen = measured["marginal"] if measured["marginal_usable"] else measured["three_year"]
    return spread, chosen


def _diluted(result: ValuationResult) -> float:
    """The diluted share count the route read: the ``shares.diluted`` override's in place of the
    reported count (``route.value_company``)."""
    judged = cited(result, "shares.diluted", "JUDGMENT")
    count = cited(result, "shares_diluted", "DATA") if judged is None else judged
    assert count is not None  # a valued result read a diluted count
    return count
