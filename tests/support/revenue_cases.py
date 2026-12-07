"""The cases of the steps of the revenue-growth, Decline and Start-up routes (spec 2026-12-07
valuation tab part 2, 5.3 to 5.5): each a change to one of the engine's test companies
(``support.engine_companies``), valued by the engine, so each step multiplies out; the engine's
tests and the page's tests share them (the plan's ruling 5).

``reviewed`` gives a company's review under the owner's overrides, as the Valuation tab's answer
reads it. ``AT_5`` and ``AT_12`` are the default policy with the margin reaching the target in
year 5 and in year 12, before and past the last year of the revenue path.

The revenue-growth cases change High Growth Co (``high_growth_inputs``): its trailing revenue of
$10 bn, an NTM revenue of $12.4 bn and the annual revenue consensus of fiscal 2027 to 2029 at
$13 bn, $16 bn and $19.2 bn.

The Decline cases change Decline Co (``decline_inputs``), method 6a.12's row: its trailing revenue
of $1,000 m, an NTM revenue of $970 m and the annual revenue consensus of fiscal 2027 to 2029 at
$1,000 m, $970 m and $940.9 m, falling 3% a year; fiscal margins of 7%, 8%, 8%, 9% and 8%; debt
$200 m, cash $100 m and interest $20 m; current assets $300 m and total liabilities $500 m. It is
valued at $4.9533 a share.
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date

from fairband.engine.overrides import Override
from fairband.engine.review import review_company
from fairband.engine.route import CompanyInputs, value_company
from fairband.engine.types import ValuationResult
from fairband.policy import Policy, load_policy
from support.engine_companies import decline_inputs, high_growth_inputs, universe_deciles

TODAY = date(2026, 10, 31)  # the day the engine's test companies are valued
AT_5 = replace(load_policy(), margin_convergence_year=5)  # the target margin before year 10
AT_12 = replace(load_policy(), margin_convergence_year=12)  # the target margin past year 10


def reviewed(
    inputs: CompanyInputs, *overrides: Override, policy: Policy | None = None
) -> ValuationResult:
    """The review's result of ``inputs`` under the owner's ``overrides``, on the universe deciles
    and ``policy``, the default policy without one: the mechanical result, then each override
    applied in the bridge's order (``review.review_company``)."""
    in_force = load_policy() if policy is None else policy
    deciles = universe_deciles()
    mechanical = value_company(inputs, deciles, in_force, TODAY)
    return review_company(inputs, deciles, in_force, TODAY, overrides, mechanical).result


def growth_wide() -> CompanyInputs:
    """High Growth Co on a Wide moat: the terminal return is the return on new capital at the
    target margin, 20.76%, capped at the hurdle rate plus the spread, 13%."""
    return replace(high_growth_inputs(), moat_class="Wide")


def growth_year_3_held() -> CompanyInputs:
    """High Growth Co with no consensus revenue for fiscal 2029: year 3 holds year 2's growth."""
    return _with_annual_revenue(high_growth_inputs(), 2, None)


def growth_both_held() -> CompanyInputs:
    """High Growth Co with no consensus revenue for fiscal 2028: years 2 and 3 hold year 1's
    growth."""
    return _with_annual_revenue(high_growth_inputs(), 1, None)


def growth_falling() -> CompanyInputs:
    """High Growth Co with a consensus revenue of $15 bn for fiscal 2029: year 3 falls 6.25%, and
    the growth held after it, year 3's, is below the terminal growth, so the fade rises to it."""
    return _with_annual_revenue(high_growth_inputs(), 2, 15_000e6)


def growth_dollar_ramp() -> CompanyInputs:
    """High Growth Co with a trailing operating loss of $15 bn, larger than its revenue: operating
    profit moves in dollars to the target margin's share of the revenue (method 5a.4). The value
    is not above zero, so the result is refused for its value."""
    hg = high_growth_inputs()
    assert hg.trailing is not None
    return replace(hg, trailing=replace(hg.trailing, operating_income=-15_000e6))


def growth_deep_loss() -> CompanyInputs:
    """High Growth Co with a trailing operating loss of $5 bn: the losses carried forward still
    lower the tax of year 10, and the value is 5.92 a share."""
    hg = high_growth_inputs()
    assert hg.trailing is not None
    return replace(hg, trailing=replace(hg.trailing, operating_income=-5_000e6))


def decline_net_cash() -> CompanyInputs:
    """Decline Co with cash of $250 m against its debt of $200 m: no net debt, so the chance of
    distress is nil and the value the going-concern value, 6.5748 a share."""
    return replace(decline_inputs(), cash=250e6)


def decline_no_interest() -> CompanyInputs:
    """Decline Co with no trailing interest expense on file and net debt: no rating, no chance of
    distress, and the value the going-concern value, 5.0748 a share."""
    dc = decline_inputs()
    assert dc.trailing is not None
    return replace(dc, trailing=replace(dc.trailing, interest_expense=None))


def decline_no_debt_line() -> CompanyInputs:
    """Decline Co with no debt line on file: no rating, the debt nil in the bridge, and the value
    the going-concern value, 7.0748 a share."""
    return replace(decline_inputs(), debt=None)


def decline_floor() -> CompanyInputs:
    """Decline Co with current assets of $1,100 m on its newest balance sheet: net current assets
    of $600 m, a floor of 6.00 a share above the going-concern value of 5.0748, so the value is
    6.00 × 0.95 + 2.6449 × 0.05 = 5.8322 a share."""
    dc = decline_inputs()
    assert dc.sheet is not None
    return replace(dc, sheet=replace(dc.sheet, total_current_assets=1_100e6))


def decline_no_floor() -> CompanyInputs:
    """Decline Co with a newest balance sheet that does not present total liabilities: no net
    current assets and no floor."""
    dc = decline_inputs()
    assert dc.sheet is not None
    return replace(dc, sheet=replace(dc.sheet, total_liabilities=None))


def decline_on_trend() -> CompanyInputs:
    """Decline Co with no quarterly consensus: no usable NTM revenue, so years 1 to 3 shrink at the
    decline rate, −4%, and the value is 4.8626 a share."""
    return replace(decline_inputs(), quarter_estimates=())


def decline_year_5() -> CompanyInputs:
    """Decline Co with the consensus of fiscal 2030 at +1% and 2031 at +2%, each on 6 revenue
    analysts: the analysts' growth reaches year 5, and the value is 5.0974 a share."""
    return _after(decline_inputs(), 0.01, 0.02)


def decline_year_3_held() -> CompanyInputs:
    """Decline Co with no consensus revenue for fiscal 2029: year 3 holds year 2's growth, and the
    analysts' years end at year 3."""
    return _with_annual_revenue(decline_inputs(), 2, None)


def decline_year_4_alone() -> CompanyInputs:
    """Decline Co with no consensus revenue for fiscal 2028 and the consensus of fiscal 2030 at
    +1% on 6 revenue analysts: years 2 and 3 hold year 1's growth, and year 4 takes the
    analysts'."""
    return _after(_with_annual_revenue(decline_inputs(), 1, None), 0.01)


def decline_losses() -> CompanyInputs:
    """Decline Co with an operating loss of 3% of revenue in each fiscal year: the margin is −3%,
    the company is rated D, a chance of distress of 100%, and the value is the distress-sale value,
    nil, so the result is refused for its value."""
    return _with_fiscal_margins(decline_inputs(), [-0.03] * 5)


def decline_losses_net_cash() -> CompanyInputs:
    """``decline_losses`` with cash of $250 m: no net debt, so the value is the going-concern
    value, −1.9132 a share, and the result is refused for its value."""
    return replace(decline_losses(), cash=250e6)


def decline_trailing_margin() -> CompanyInputs:
    """Decline Co with no operating income in its first three fiscal years: two margins are read,
    fewer than three, so the margin is the trailing one, 8%."""
    return _with_fiscal_margins(decline_inputs(), [None, None, None, 0.09, 0.08])


def decline_four_margins() -> CompanyInputs:
    """Decline Co with no operating income in its first fiscal year: the margin is the median of
    the four fiscal years that have one, 8%."""
    return _with_fiscal_margins(decline_inputs(), [None, 0.08, 0.08, 0.09, 0.08])


def _with_annual_revenue(i: CompanyInputs, k: int, revenue: float | None) -> CompanyInputs:
    """``i`` with the ``k``-th annual consensus year's revenue mean ``revenue``, ``None`` for
    none."""
    rows = list(i.annual_estimates)
    rows[k] = replace(rows[k], revenue=revenue)
    return replace(i, annual_estimates=tuple(rows))


def _after(i: CompanyInputs, *growth: float) -> CompanyInputs:
    """``i`` with one more annual consensus year for each ``growth``: a copy of the year before
    with its fiscal year, its period end and its revenue mean changed, the year before's × (1 +
    growth)."""
    rows = list(i.annual_estimates)
    for g in growth:
        last = rows[-1]
        assert last.revenue is not None
        year = last.fiscal_year + 1
        rows.append(
            replace(
                last,
                fiscal_year=year,
                period_end=date(year, 12, 31),
                revenue=last.revenue * (1 + g),
            )
        )
    return replace(i, annual_estimates=tuple(rows))


def _with_fiscal_margins(i: CompanyInputs, margins: Sequence[float | None]) -> CompanyInputs:
    """``i`` with each fiscal year's operating income its revenue × its margin of ``margins``,
    oldest first, ``None`` for no operating income."""
    years = []
    for fy, m in zip(i.series, margins, strict=True):
        assert fy.revenue is not None
        years.append(replace(fy, operating_income=None if m is None else m * fy.revenue))
    return replace(i, series=tuple(years))
