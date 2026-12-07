"""The steps of a result on revenue (spec 2026-12-07 valuation tab part 2, 5.2 to 5.5): the
engine's own number for each line of the route's arithmetic, so the Valuation tab shows each
formula with the company's figures and computes none.

``revenue_growth_steps`` gives the ten steps of a High Growth or Young Growth result (``method.md``
5a.2 to 5a.9), read from the result's intermediates, which hold every year of the route
(``route_revenue_growth``): the revenue path and each year's growth, the margin path, the tables
of revenue, operating profit, tax, profit after tax, reinvestment and free cash flow, the return
on new capital, the terminal return, the terminal value, the firm value and the bridge to equity.

``decline_steps`` gives the eleven steps of a Decline result (``method.md`` 6a.2 to 6a.7), read
from its intermediates (``route_decline``): the run-off's path and each year's growth, the margin,
the tables of revenue, operating profit, tax, profit after tax, reinvestment, capital released and
free cash flow, the terminal value, the firm value, the going-concern value, the floor, the
rating with its cover and its chance of distress, and the distress-sale value.

``start_up_steps`` gives the eight steps of a Start-up result, what its price needs (``method.md``
6b.2 to 6b.4), read from its intermediates (``route_start_up``): what the price pays for the
business; the revenue it needs in year 10, with the ramp's ten years at that revenue, the years
after the last and the value of the business, which is what the price pays; or why the price
needs no revenue, or the route's reason it cannot work one out (``needs``); and the net cash a
share and the burn beside them. The result is always the refusal "Start-up: no value by design",
and it names its moat class in the input it cites alone, not in its intermediates
(``overrides.class_word``; the design's 5.2).

Each reads the policy the route ran on, with the result's own rates restated into its reporting
currency (``rates.local_policy``), and the inputs the result cites (``types.cited``), where the
Decline route's floor finds the newest balance sheet's current assets and total liabilities and a
Start-up result its revenue of the last twelve months and its last fiscal year's operating income.
It computes only what they do not hold:

- each year's value today, its free cash flow ÷ (1 + the hurdle rate) ^ year; the value today of
  the years after the last, the terminal value discounted over the last year's; and the years'
  sum, added in year order as the route adds them, so the two values today add up to the firm
  value (``_discounted``), on a Start-up result the value of the business at the revenue needed;
- the loss each year uses of the losses carried into it, the carried loss walked as the route's
  tax rule walks it (``revenue_growth.tax_and_nopat``, ``method.md`` 5a.6; ``_losses_used``);
- on a Decline or a Start-up result, the last year's profit after tax at the full tax rate
  (``revenue_growth.terminal_nopat``), which the result does not store;
- on a Decline result, whether the floor applies, above zero and above the going-concern value,
  as ``runoff.runoff_equity`` floors it;
- on a revenue-growth result, the operating profit of the last twelve months, the trailing margin
  × the trailing revenue, as the dollar ramp starts from it (``revenue_growth.ramp_ends``), and
  the year the ramp ends, the convergence year, at most the last year;
- on a Start-up result, the return on new capital at the target margin, which its terminal return
  reads (``revenue_growth.return_on_new_capital``, ``method.md`` 6b.2); what the price pays for
  the business where the route leaves it uncomputed, an input of the ramp missing, the market cap
  + debt + minority interest − cash on the intermediates' figures (``_price_pays``; the design's
  5.5); where the ramp's operating profit starts (``_income_source``); what its price needs
  (``_needs``); and whether it burns cash (``_burn_state``);
- where each year's growth comes from (``GrowthSource``), and on a revenue-growth result where the
  growth held after year 3 comes from;
- the diluted shares, the count in force less the committed shares (``_count``);
- the value a share: the route's value a share plus the value outside the business, in the
  reporting currency, then over the rate, in US dollars, the result's value (``_money``).

A result refused before its arithmetic keeps no year and has no steps. A result refused for its
value ("value not positive under the reinvestment charge", "value not positive in the run-off")
names no route and keeps every figure, so the route is told by what the intermediates keep,
``revenue_path`` or ``runoff_path`` with ``fcff_by_year`` (the plan's ruling 2), and the record
says whether its result has a value (``valued``; the design's 5.1 and D2). A Start-up result is
told by its ``requirement``, which a Start-up row refused before its route does not hold.

Each year names where its growth comes from (``GrowthSource``): ``"first"``, year 1, the NTM
revenue over the revenue of the last twelve months; ``"analysts"``, the analysts' growth of year 2
or 3, an agent's or the owner's step in its place, and on the run-off of a later year to the
analysts' last; ``"held"``, a year 2 or 3 with no analysts' growth, which holds the year before's;
``"hold"``, years 4 to the last high-growth year, at the growth held after year 3; ``"fade"``, the
years after, in equal steps to the terminal growth, or on the run-off the years after the
analysts' last year, 3 on the trend, the decline rate in equal steps to zero; and ``"trend"``, a
run-off year 1 to 3 with no usable consensus, which shrinks at the decline rate. The ramp of a
Start-up's revenue is a straight line and names no source.

The growth held after year 3 comes from the owner's or an agent's ``path.hold`` (``"input"``),
else from Fairband's cap for a company of the size, where year 3's growth is above it (``"cap"``),
else from year 3's growth (``"year-3"``).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, cast

from fairband.engine.overrides import class_word
from fairband.engine.rates import local_policy
from fairband.engine.requirement import RAMP_YEARS
from fairband.engine.revenue_growth import return_on_new_capital, terminal_nopat
from fairband.engine.types import ValuationResult, cited, money_of
from fairband.policy import Moat, Policy

GrowthSource = Literal["first", "analysts", "held", "hold", "trend", "fade"]
# what a Start-up's price needs, in the order ``_needs`` reads them: none, the net cash covering
# the price; a figure the route cannot work out; none, the ramp to no revenue worth the price; or
# a revenue in year 10 (the design's 5.5)
Needs = Literal["revenue", "net-cash", "nothing", "unknown"]
BurnState = Literal["burning", "not burning", "unknown"]
# where a Start-up's ramp starts its operating profit: the last twelve months'; the last fiscal
# year's; or nil, with neither figure on file (``method.md`` 6b.2)
IncomeSource = Literal["trailing", "fiscal-year", "none"]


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
class DeclineYear:
    """One year of the run-off, in the reporting currency: the growth into it and where it comes
    from, its revenue and operating profit, the loss carried into it that it uses, its tax and
    profit after tax, the capital it reinvests and the capital it releases, its free cash flow and
    that cash's value today."""

    year: int
    growth: float
    growth_source: GrowthSource
    revenue: float
    ebit: float
    loss_used: float  # of the losses carried into the year; nil in a loss year
    tax: float
    nopat: float
    reinvestment: float  # nil unless the revenue grows into the year
    release: float  # nil unless the revenue falls into the year
    fcff: float
    value_today: float


@dataclass(frozen=True)
class DeclineSteps:
    """The steps of a Decline result, valued or refused for its value (``method.md`` 6a.2 to
    6a.7): the rates and the currency, the revenue path's terms, the margin, the tax rate and the
    capital's terms, the years, the years after the last, the going-concern value, the floor, the
    rating and the chance of distress, the distress-sale value and the value a share. Money is in
    the reporting currency but ``value``."""

    route: Literal["decline"]
    valued: bool  # False: refused, the value a share at or below zero
    currency: str
    fx_rate: float  # units of the currency per USD; 1.0 for a USD row
    hurdle_rate: float  # in the reporting currency, the result's own
    runway: int
    revenue0: float  # the revenue of the last twelve months
    ntm_revenue: float | None  # None: no usable consensus, the path on the trend
    # the last year before the fade, 3 at least: the analysts' last year, 3 on the trend
    consensus_years: int
    decline_rate: float
    margin: float  # the operating margin of every year and of the years after the last
    margin_basis: Literal["median", "trailing"]
    margin_years: int  # the fiscal years of the last five with a margin
    tax_rate: float
    sales_to_capital: float
    recovery: float  # the share of the capital a fall in revenue releases that is recovered
    years: tuple[DeclineYear, ...]
    terminal_nopat: float  # the last year's operating profit at the full tax rate
    terminal_value: float
    terminal_today: float
    years_today: float
    firm_value: float
    debt: float
    minority: float
    cash: float
    diluted_shares: float
    committed_shares: float
    going_concern: float  # a share
    current_assets: float | None  # the newest balance sheet's, which the floor reads
    total_liabilities: float | None
    floor: float | None  # a share: net current assets less the minority interest
    floor_applies: bool  # the floor is above zero and above the going-concern value
    floored: float  # a share: the value before distress
    rating: str | None  # "—" where the cash covers the debt; None: no rating
    rating_ebit: float  # the revenue of the last twelve months × the margin
    interest: float | None  # the interest expense of the last twelve months
    coverage: float | None
    chance: float | None  # of distress in ten years; None: no rating
    rating_note: str | None  # "no net debt", or why there is no rating
    distress_fraction: float  # the share of the firm value a distress sale recovers
    distress: float  # a share, not below zero
    outside: float  # a share, in the reporting currency
    value_in_currency: float
    value: float  # in USD: the result's value a share; at or below zero where not valued


@dataclass(frozen=True)
class StartUpYear:
    """One year of the ramp to the revenue a Start-up's price needs, in the reporting currency: its
    revenue and operating profit, the loss carried into it that it uses, its tax and profit after
    tax, its reinvestment, its free cash flow and that cash's value today."""

    year: int
    revenue: float
    ebit: float
    loss_used: float  # of the losses carried into the year; nil in a loss year
    tax: float
    nopat: float
    reinvestment: float
    fcff: float
    value_today: float


@dataclass(frozen=True)
class StartUpSteps:
    """The steps of a Start-up result, what its price needs (``method.md`` 6b.2 to 6b.4): the rates
    and the currency, what the price pays for the business and what it needs, the ramp's terms,
    the terminal return by the moat's rule, the years at the revenue needed, the years after the
    last and the value of the business, and the cash beside them. Money is in the reporting
    currency. A figure of the requirement the route does not work out is ``None``, but what the
    price pays, which the record works out from the market cap where the route does not
    (``_price_pays``) and is ``None`` without one; the years and the figures after them are there
    only where the price needs a revenue."""

    route: Literal["start-up"]
    currency: str
    fx_rate: float  # units of the currency per USD; 1.0 for a USD row
    hurdle_rate: float  # in the reporting currency, the result's own
    terminal_growth: float
    debt: float
    minority: float
    cash: float  # nil where no cash figure is on file
    diluted_shares: float
    committed_shares: float
    runway: int  # the ramp's years
    market_cap: float | None
    cash_known: bool  # False: no cash figure on file, the cash counted as nil
    price_pays: float | None  # for the business; None: no market cap
    needs: Needs
    reason: str | None  # why the route cannot work out the revenue the price needs
    required_revenue: float | None  # in year 10; nil where the price needs none
    revenue0: float  # the revenue of the last twelve months, nil without one
    operating_income0: float  # the ramp's start: the last twelve months', the fiscal year's, or nil
    revenue0_on_file: bool
    operating_income_source: IncomeSource
    target_margin: float | None
    sales_to_capital: float | None
    tax_rate: float | None
    moat: Moat
    wide_spread: float | None  # a Wide moat's cap above the hurdle rate; None on another moat
    return_on_new_capital: float | None  # at the target margin; None: one of its terms missing
    terminal_return: float | None
    years: tuple[StartUpYear, ...]
    terminal_nopat: float | None  # the last year's operating profit at the full tax rate
    terminal_value: float | None
    terminal_today: float | None
    years_today: float | None
    firm_value: float | None  # the value of the business at the revenue needed
    net_cash_per_share: float  # (cash − debt − minority) ÷ (diluted + committed shares)
    burn: float | None  # the cash burned in the last twelve months; None: not burning, or unknown
    burn_cover_years: float | None
    burn_state: BurnState


@dataclass(frozen=True)
class _Ramp:
    """The ramp at the revenue a Start-up's price needs: its years, the last year's profit after
    tax at the full tax rate, the terminal value, the two values today and their sum, the value of
    the business."""

    years: tuple[StartUpYear, ...]
    terminal_nopat: float
    terminal_value: float
    terminal_today: float
    years_today: float
    firm_value: float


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
        return_on_new_capital=im["return_on_new_capital"],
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


def decline_steps(result: ValuationResult, policy: Policy) -> DeclineSteps | None:
    """The steps of a Decline ``result``, valued or refused for its value, under ``policy``, the
    policy in force; ``None`` for a result that keeps no year of the run-off: one refused before
    its arithmetic, or of another route."""
    im = result.intermediates
    if "runoff_path" not in im or "fcff_by_year" not in im:
        return None
    r = local_policy(result, policy).required_return
    path, margin, rating = im["runoff_path"], im["margin"], im["rating"]
    tax_rate: float = im["tax_rate"]
    today, years_today, terminal_today = _discounted(im["fcff_by_year"], im["terminal_value"], r)
    years = _runoff_years(im, today)
    diluted, committed = _count(im)
    money = _money(result)
    going_concern: float = im["going_concern_per_share"]
    floor: float | None = im["ncav_per_share"]
    return DeclineSteps(
        route="decline",
        valued=result.value is not None,
        currency=money.currency,
        fx_rate=money.fx_rate,
        hurdle_rate=r,
        runway=len(years),
        revenue0=path["revenue0"],
        ntm_revenue=path["ntm_revenue"],
        consensus_years=path["consensus_years"],
        decline_rate=path["d"],
        margin=margin["value"],
        margin_basis=margin["used"],
        margin_years=len(margin["margins"]),
        tax_rate=tax_rate,
        sales_to_capital=im["sales_to_capital"]["value"],
        recovery=im["runoff_recovery"],
        years=years,
        terminal_nopat=terminal_nopat(years[-1].ebit, tax_rate),
        terminal_value=im["terminal_value"],
        terminal_today=terminal_today,
        years_today=years_today,
        firm_value=im["firm_value"],
        debt=im["debt"],
        minority=im.get("minority_interest", 0.0),
        cash=im["cash"],
        diluted_shares=diluted,
        committed_shares=committed,
        going_concern=going_concern,
        current_assets=cited(result, "floor_current_assets", "DATA"),
        total_liabilities=cited(result, "floor_total_liabilities", "DATA"),
        floor=floor,
        floor_applies=floor is not None and floor > 0 and floor > going_concern,
        floored=im["floored_per_share"],
        rating=rating["rating"],
        rating_ebit=rating["ebit"],
        interest=rating["interest"],
        coverage=rating["coverage"],
        chance=rating["pi"],
        rating_note=rating["note"],
        distress_fraction=im["distress_sale_fraction"],
        distress=im["distress_per_share"],
        outside=money.outside,
        value_in_currency=money.value_in_currency,
        value=money.value,
    )


def _runoff_years(im: dict[str, Any], today: Sequence[float]) -> tuple[DeclineYear, ...]:
    """The years of the run-off from the intermediates' tables, each with its growth's source
    (``_runoff_source``), the loss it uses (``_losses_used``) and its value ``today``."""
    ebit: list[float] = im["ebit_by_year"]
    used = _losses_used(ebit)
    return tuple(
        DeclineYear(
            year=k + 1,
            growth=im["growth_rates"][k],
            growth_source=_runoff_source(k + 1, im["runoff_path"]),
            revenue=im["revenue_by_year"][k],
            ebit=ebit[k],
            loss_used=used[k],
            tax=im["tax_by_year"][k],
            nopat=im["nopat_by_year"][k],
            reinvestment=im["reinvestment_by_year"][k],
            release=im["release_by_year"][k],
            fcff=im["fcff_by_year"][k],
            value_today=today[k],
        )
        for k in range(len(ebit))  # year k + 1
    )


def _runoff_source(t: int, path: dict[str, Any]) -> GrowthSource:
    """Where year ``t``'s revenue growth comes from on the run-off (``runoff.runoff_rates``, method
    6a.2), from ``runoff_path``: the years after the analysts' last fade the decline rate to zero;
    without a usable consensus years 1 to 3 shrink at the decline rate; else year 1 grows to the
    NTM revenue, and a later year takes the analysts' step, or holds the year before's where the
    path keeps ``None`` for its step (``steps`` starts at year 2)."""
    if t > path["consensus_years"]:
        return "fade"
    if path["ntm_revenue"] is None:
        return "trend"
    if t == 1:
        return "first"
    return "held" if path["steps"][t - 2] is None else "analysts"


def start_up_steps(result: ValuationResult, policy: Policy) -> StartUpSteps | None:
    """The steps of a Start-up ``result``, what its price needs, under ``policy``, the policy in
    force; ``None`` for a result that holds no requirement: a Start-up row refused before its
    route, or a result of another route."""
    im = result.intermediates
    if "requirement" not in im:
        return None
    local = local_policy(result, policy)
    requirement = im["requirement"]
    price_pays = _price_pays(requirement, im)
    needs = _needs(requirement, price_pays)
    ramp = _ramp(requirement, local.required_return) if needs == "revenue" else None
    target = _value_of(requirement["target_margin"])
    s2c = _value_of(requirement["sales_to_capital"])
    tax_rate: float | None = requirement["tax_rate"]
    moat = class_word(result)
    assert moat is not None  # a Start-up row past the guards cites its class (method 6b.1)
    fx_rate, currency = money_of(result)
    diluted, committed = _count(im)
    cover = im["burn_cover_years"]  # a number, "not burning" or None
    return StartUpSteps(
        route="start-up",
        currency=currency,
        fx_rate=fx_rate,
        hurdle_rate=local.required_return,
        terminal_growth=local.terminal_growth,
        debt=im["debt"],
        minority=im.get("minority_interest", 0.0),
        cash=im["cash"],
        diluted_shares=diluted,
        committed_shares=committed,
        runway=RAMP_YEARS,
        market_cap=im["market_cap"],
        cash_known=im["cash_known"],
        price_pays=price_pays,
        needs=needs,
        reason=requirement["reason"],
        required_revenue=requirement["revenue_y10"],
        revenue0=requirement["revenue_0"],
        operating_income0=requirement["operating_income_0"],
        revenue0_on_file=cited(result, "revenue_ttm", "DATA") is not None,
        operating_income_source=_income_source(result),
        target_margin=target,
        sales_to_capital=s2c,
        tax_rate=tax_rate,
        moat=cast(Moat, moat),
        wide_spread=local.wide_terminal_roic_spread if moat == "Wide" else None,
        return_on_new_capital=(
            None
            if target is None or s2c is None or tax_rate is None
            else return_on_new_capital(target, tax_rate, s2c)
        ),
        terminal_return=requirement["terminal_roic"],
        years=() if ramp is None else ramp.years,
        terminal_nopat=None if ramp is None else ramp.terminal_nopat,
        terminal_value=None if ramp is None else ramp.terminal_value,
        terminal_today=None if ramp is None else ramp.terminal_today,
        years_today=None if ramp is None else ramp.years_today,
        firm_value=None if ramp is None else ramp.firm_value,
        net_cash_per_share=im["cash_floor"],
        burn=im["burn"],
        burn_cover_years=cover if isinstance(cover, int | float) else None,
        burn_state=_burn_state(im["burn"], cover),
    )


def _price_pays(requirement: dict[str, Any], im: dict[str, Any]) -> float | None:
    """What a Start-up's price pays for the business (``method.md`` 6b.2, the design's 5.5): the
    ``requirement``'s EV_price; where the route leaves it uncomputed, an input of the ramp missing,
    the market cap + debt + minority interest − cash on the intermediates' ``im`` figures, the
    route's own expression (``route_start_up._requirement``); ``None`` without a market cap."""
    found: float | None = requirement["ev_price"]
    if found is not None:
        return found
    market_cap: float | None = im["market_cap"]
    if market_cap is None:
        return None
    debt: float = im["debt"]
    minority: float = im.get("minority_interest", 0.0)
    cash: float = im["cash"]
    return market_cap + debt + minority - cash


def _income_source(result: ValuationResult) -> IncomeSource:
    """Where a Start-up ``result``'s ramp starts its operating profit (``method.md`` 6b.2): the
    last twelve months' where the result cites no ``operating_income_fy``; the last fiscal year's
    where it cites that figure; nil where it cites the input with no figure."""
    fiscal = next((x for x in result.inputs if x.name == "operating_income_fy"), None)
    if fiscal is None:
        return "trailing"
    return "none" if fiscal.value is None else "fiscal-year"


def _needs(requirement: dict[str, Any], price_pays: float | None) -> Needs:
    """What a Start-up's price needs (the design's 5.5), in this order: ``"net-cash"`` where
    ``price_pays``, what the price pays for the business, is a figure at or below zero, the net
    cash covering it, which needs no revenue (``method.md`` 6b.2) even where the route cannot work
    one out; ``"unknown"`` where the ``requirement`` gives the route's reason it cannot work the
    revenue out; ``"nothing"`` where the ramp to no revenue in year 10 is already worth what the
    price pays; else ``"revenue"``."""
    if price_pays is not None and price_pays <= 0:
        return "net-cash"
    if requirement["reason"] is not None:
        return "unknown"
    if requirement["revenue_y10"] == 0:
        return "nothing"
    return "revenue"


def _ramp(requirement: dict[str, Any], r: float) -> _Ramp:
    """The ramp of ``requirement``'s ``path`` to the revenue the price needs, at the hurdle rate
    ``r``: each year with the loss it uses (``_losses_used``) and its value today, and the values
    today of the years and of the years after the last (``_discounted``), whose sum is the value of
    the business, what the price pays within the search's tolerance (``method.md`` 6b.2)."""
    path = requirement["path"]
    ebit: list[float] = path["ebit"]
    terminal_value: float = requirement["terminal_value"]
    today, years_today, terminal_today = _discounted(path["fcff"], terminal_value, r)
    used = _losses_used(ebit)
    years = tuple(
        StartUpYear(
            year=k + 1,
            revenue=path["revenue"][k],
            ebit=ebit[k],
            loss_used=used[k],
            tax=path["tax"][k],
            nopat=path["nopat"][k],
            reinvestment=path["reinvestment"][k],
            fcff=path["fcff"][k],
            value_today=today[k],
        )
        for k in range(len(ebit))  # year k + 1
    )
    return _Ramp(
        years=years,
        terminal_nopat=terminal_nopat(ebit[-1], requirement["tax_rate"]),
        terminal_value=terminal_value,
        terminal_today=terminal_today,
        years_today=years_today,
        firm_value=years_today + terminal_today,
    )


def _value_of(record: dict[str, Any] | None) -> float | None:
    """The ``value`` of a requirement's record of the peers' target margin or sales to capital;
    ``None`` where the route found none."""
    return None if record is None else record["value"]


def _burn_state(burn: float | None, cover: float | str | None) -> BurnState:
    """Whether a Start-up burns cash (``method.md`` 6b.4): ``"burning"`` with a ``burn``; ``"not
    burning"`` where the route's ``cover`` says so, the trailing free cash flow at zero or above;
    ``"unknown"`` without both trailing cash figures."""
    if burn is not None:
        return "burning"
    return "not burning" if cover == "not burning" else "unknown"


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
