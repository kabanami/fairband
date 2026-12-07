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
"""

from dataclasses import replace
from datetime import date

from fairband.engine.overrides import Override
from fairband.engine.review import review_company
from fairband.engine.route import CompanyInputs, value_company
from fairband.engine.types import ValuationResult
from fairband.policy import Policy, load_policy
from support.engine_companies import high_growth_inputs, universe_deciles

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


def _with_annual_revenue(i: CompanyInputs, k: int, revenue: float | None) -> CompanyInputs:
    """``i`` with the ``k``-th annual consensus year's revenue mean ``revenue``, ``None`` for
    none."""
    rows = list(i.annual_estimates)
    rows[k] = replace(rows[k], revenue=revenue)
    return replace(i, annual_estimates=tuple(rows))
