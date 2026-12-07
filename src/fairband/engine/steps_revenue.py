"""The steps of a result on revenue (spec 2026-12-07 valuation tab part 2, 5.2 and 5.3): the
engine's own number for each line of the route's arithmetic, so the Valuation tab shows each
formula with the company's figures and computes none.

``revenue_growth_steps`` gives the ten steps of a High Growth or Young Growth result (``method.md``
5a.2 to 5a.9). It reads them from the result's intermediates, which hold every year of the route
(``route_revenue_growth``): the revenue path and each year's growth, the margin path, the tables
of revenue, operating profit, tax, profit after tax, reinvestment and free cash flow, the terminal
return, the terminal value, the firm value and the bridge to equity. It reads the rates the route
ran on, the result's own restated into its reporting currency (``rates.local_policy``), and the
inputs the result cites (``types.cited``). It computes only three things they do not hold:

- each year's value today, its free cash flow ÷ (1 + the hurdle rate) ^ year; the value today of
  the years after the last, the terminal value discounted over the last year's; and the years'
  sum, added in year order as the route adds them, so the two values today add up to the firm
  value (``_discounted``);
- the loss each year uses of the losses carried into it, the carried loss walked as the route's
  tax rule walks it (``revenue_growth.tax_and_nopat``, ``method.md`` 5a.6; ``_losses_used``);
- where each year's growth comes from (``GrowthSource``).

The diluted shares are the count in force less the committed shares (``_count``), and the value a
share is the route's value a share plus the value outside the business, in the reporting currency,
then over the rate, in US dollars: the result's value (``_money``).

A result refused before its arithmetic keeps no year and has no steps. A result refused for its
value ("value not positive under the reinvestment charge") names no route and keeps every figure,
so the route is told by what the intermediates keep, ``revenue_path`` with ``fcff_by_year`` (the
plan's ruling 2), and the record says whether its result has a value (``valued``; the design's
5.1 and D2).

Each year names where its growth comes from (``GrowthSource``): ``"first"``, year 1, the NTM
revenue over the revenue of the last twelve months; ``"analysts"``, the analysts' growth of year 2
or 3, an agent's or the owner's step in its place; ``"held"``, a year 2 or 3 with no analysts'
growth, which holds the year before's; ``"hold"``, years 4 to the last high-growth year, at the
growth held after year 3; ``"fade"``, the years after, in equal steps to the terminal growth; and
``"trend"``, a run-off year on the trend of revenue, which the Decline route reads.

The growth held after year 3 comes from the owner's or an agent's ``path.hold`` (``"input"``),
else from Fairband's cap for a company of the size, where year 3's growth is above it (``"cap"``),
else from year 3's growth (``"year-3"``).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from fairband.engine.rates import local_policy
from fairband.engine.revenue_growth import return_on_new_capital
from fairband.engine.types import ValuationResult, cited, money_of
from fairband.policy import Moat, Policy

GrowthSource = Literal["first", "analysts", "held", "hold", "trend", "fade"]


@dataclass(frozen=True)
class RevenueGrowthYear:
    """One year of the revenue path, in the reporting currency: the growth into it and where it
    comes from, its revenue, operating margin and operating profit, the loss carried into it that
    it uses, its tax and profit after tax, its reinvestment, its free cash flow and that cash's
    value today."""

    year: int
    growth: float
    growth_source: GrowthSource
    revenue: float
    margin: float
    ebit: float
    loss_used: float  # of the losses carried into the year; nil in a loss year
    tax: float
    nopat: float
    reinvestment: float
    fcff: float
    value_today: float


@dataclass(frozen=True)
class RevenueGrowthSteps:
    """The steps of a revenue-growth result, valued or refused for its value: the rates and the
    currency, the revenue path's terms, the margin path's, the tax rate and the reinvestment's
    terms, the terminal return by the moat's rule, the years, the years after the last, the bridge
    to equity and the value a share. Money is in the reporting currency but ``value``."""

    route: Literal["revenue-growth"]
    valued: bool  # False: refused, the value a share at or below zero
    currency: str
    fx_rate: float  # units of the currency per USD; 1.0 for a USD row
    hurdle_rate: float  # in the reporting currency, the result's own
    terminal_growth: float
    runway: int
    revenue0: float  # the revenue of the last twelve months
    ntm_revenue: float
    hold_years: int  # the last year at the growth held
    fade_years: int
    held_rate: float  # the growth held after year 3
    hold_source: Literal["input", "cap", "year-3"]
    cap: float | None  # Fairband's cap on the growth held, for the company's size
    margin_start: float  # the operating margin of the last twelve months
    target_margin: float
    ramp: Literal["margin", "dollars"]  # "dollars": operating profit moves in money
    convergence_year: int  # the year the policy has the margin reach the target
    ramp_year: int  # the year the ramp ends: the convergence year, at most the last year
    operating_income0: float  # the operating profit of the last twelve months
    tax_rate: float
    sales_to_capital: float
    moat: Moat
    wide_spread: float | None  # a Wide moat's cap above the hurdle rate; None on another moat
    return_on_new_capital: float  # at the target margin
    terminal_return: float
    years: tuple[RevenueGrowthYear, ...]
    terminal_nopat: float  # the last year's operating profit at the full tax rate
    terminal_value: float
    terminal_today: float
    years_today: float
    firm_value: float
    debt: float
    cash: float
    equity: float
    minority: float
    diluted_shares: float
    committed_shares: float
    outside: float  # a share, in the reporting currency
    value_in_currency: float
    value: float  # in USD: the result's value a share; at or below zero where not valued


@dataclass(frozen=True)
class _Money:
    """The currency of a result's money figures and its rate, units per USD; the value outside the
    business a share, nil without one; the value a share in the currency, the route's own plus
    that figure; and in US dollars, the result's value."""

    currency: str
    fx_rate: float
    outside: float
    value_in_currency: float
    value: float


def revenue_growth_steps(result: ValuationResult, policy: Policy) -> RevenueGrowthSteps | None:
    """The steps of a High Growth or Young Growth ``result``, valued or refused for its value,
    under ``policy``, the policy in force; ``None`` for a result that keeps no year of the route:
    one refused before its arithmetic, or of another route."""
    im = result.intermediates
    if "revenue_path" not in im or "fcff_by_year" not in im:
        return None
    local = local_policy(result, policy)
    r = local.required_return
    path, margin = im["revenue_path"], im["margin_path"]
    tax_rate: float = im["tax_rate"]
    sales_to_capital: float = im["sales_to_capital"]["value"]
    moat: Moat = im["moat"]
    runway = len(im["revenue_by_year"])
    today, years_today, terminal_today = _discounted(im["fcff_by_year"], im["terminal_value"], r)
    years = _years(im, today)
    diluted, committed = _count(im)
    money = _money(result)
    held_rate: float = im["path_steps"][1] if path["hold"] is None else path["hold"]
    judged_hold = cited(result, "path.hold", "JUDGMENT") is not None
    return RevenueGrowthSteps(
        route="revenue-growth",
        valued=result.value is not None,
        currency=money.currency,
        fx_rate=money.fx_rate,
        hurdle_rate=r,
        terminal_growth=local.terminal_growth,
        runway=runway,
        revenue0=path["revenue0"],
        ntm_revenue=path["ntm_revenue"],
        hold_years=path["high_growth_years"],
        fade_years=path["fade_years"],
        held_rate=held_rate,
        hold_source="input" if judged_hold else "year-3" if path["hold"] is None else "cap",
        cap=im["path"].get("cap"),
        margin_start=margin["start"],
        target_margin=margin["target"],
        ramp=margin["ramp"],
        convergence_year=local.margin_convergence_year,
        ramp_year=min(local.margin_convergence_year, runway),
        operating_income0=margin["start"] * path["revenue0"],
        tax_rate=tax_rate,
        sales_to_capital=sales_to_capital,
        moat=moat,
        wide_spread=local.wide_terminal_roic_spread if moat == "Wide" else None,
        return_on_new_capital=return_on_new_capital(margin["target"], tax_rate, sales_to_capital),
        terminal_return=im["terminal_roic"],
        years=years,
        terminal_nopat=im["terminal_nopat"],
        terminal_value=im["terminal_value"],
        terminal_today=terminal_today,
        years_today=years_today,
        firm_value=im["firm_value"],
        debt=im["debt"],
        cash=im["cash"],
        equity=im["equity"],
        minority=im.get("minority_interest", 0.0),
        diluted_shares=diluted,
        committed_shares=committed,
        outside=money.outside,
        value_in_currency=money.value_in_currency,
        value=money.value,
    )


def _years(im: dict[str, Any], today: Sequence[float]) -> tuple[RevenueGrowthYear, ...]:
    """The years of the revenue path from the intermediates' tables, each with its growth's source
    (``_growth_source``), the loss it uses (``_losses_used``) and its value ``today``."""
    ebit: list[float] = im["ebit_by_year"]
    used = _losses_used(ebit)
    held: list[bool] = im["path"]["held"]
    hold_years: int = im["revenue_path"]["high_growth_years"]
    return tuple(
        RevenueGrowthYear(
            year=k + 1,
            growth=im["growth_rates"][k],
            growth_source=_growth_source(k + 1, held, hold_years),
            revenue=im["revenue_by_year"][k],
            margin=im["margin_path"]["by_year"][k],
            ebit=ebit[k],
            loss_used=used[k],
            tax=im["tax_by_year"][k],
            nopat=im["nopat_by_year"][k],
            reinvestment=im["reinvestment_by_year"][k],
            fcff=im["fcff_by_year"][k],
            value_today=today[k],
        )
        for k in range(len(ebit))  # year k + 1
    )


def _growth_source(t: int, held: Sequence[bool], hold_years: int) -> GrowthSource:
    """Where year ``t``'s revenue growth comes from (``revenue_growth.growth_rates``): year 1 the
    NTM revenue's; years 2 and 3 the analysts' steps, each ``"held"`` where ``held`` says the route
    held the year before's (``revenue_growth.resolved_steps``); years 4 to ``hold_years`` the
    growth held; the fade after."""
    if t == 1:
        return "first"
    if t <= 3:
        return "held" if held[t - 2] else "analysts"
    return "hold" if t <= hold_years else "fade"


def _losses_used(ebit: Sequence[float]) -> tuple[float, ...]:
    """The loss each year of operating profit ``ebit`` uses of the losses carried into it, the
    carried loss walked from nil as ``revenue_growth.tax_and_nopat`` walks it (``method.md``
    5a.6): a loss year adds its size to the carried loss and uses none; a year with a profit uses
    the smaller of the carried loss and its profit, and carries the rest."""
    carried = 0.0
    used: list[float] = []
    for e in ebit:
        if e < 0:
            carried -= e
            used.append(0.0)
        else:
            used.append(min(carried, e))
            carried = max(0.0, carried - e)
    return tuple(used)


def _discounted(
    cash: Sequence[float], terminal_value: float, r: float
) -> tuple[tuple[float, ...], float, float]:
    """Each year's ``cash`` today at the hurdle rate ``r``, cash ÷ (1 + r) ^ year from year 1;
    their sum, added in year order as the routes add them (``revenue_growth.revenue_valuation``,
    ``runoff``, ``requirement``); and ``terminal_value`` today, discounted over the last year's."""
    today = tuple(f / (1 + r) ** t for t, f in enumerate(cash, start=1))
    return today, sum(today), terminal_value / (1 + r) ** len(cash)


def _count(im: dict[str, Any]) -> tuple[float, float]:
    """The diluted shares and the committed shares that divide a result's equity: the count in
    force (``shares``) less the committed shares, and the committed shares, an agent's or the
    owner's, nil without them (``route_steps.committed_entry``)."""
    shares: float = im["shares"]
    committed: float = im.get("shares_committed", 0.0)
    return shares - committed, committed


def _money(result: ValuationResult) -> _Money:
    """The currency and the rate of ``result``'s money (``types.money_of``), and its value a share:
    the route's value a share (``value_per_share``) plus the value outside the business
    (``outside_value_per_share``, nil without the override), in the reporting currency, then over
    the rate, in US dollars, as ``route.value_company`` translates it. On a result refused for its
    value the same arithmetic gives a figure at or below zero."""
    im = result.intermediates
    fx_rate, currency = money_of(result)
    outside: float = im.get("outside_value_per_share", 0.0)
    in_currency: float = im["value_per_share"] + outside
    return _Money(currency, fx_rate, outside, in_currency, in_currency / fx_rate)
