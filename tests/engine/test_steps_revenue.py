"""The steps of a revenue-growth result (spec 2026-12-07 valuation tab part 2, 5.2 and 5.3): the
engine's own numbers for each of the route's ten steps, read from the result's intermediates, the
last step the result's value a share; a result refused for its value keeps its steps, and one
refused before its arithmetic has none."""

from collections.abc import Callable
from dataclasses import replace

import pytest
from support.engine_companies import (
    SEK_DIFFERENTIAL,
    decline_inputs,
    high_growth_inputs,
    in_sek,
    mature_growth_inputs,
    mature_stable_inputs,
    start_up_inputs,
    young_growth_inputs,
)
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

from fairband.engine.overrides import Override
from fairband.engine.route import CompanyInputs
from fairband.engine.steps_revenue import RevenueGrowthSteps, revenue_growth_steps
from fairband.policy import in_currency, load_policy

GROWTH: list[tuple[str, Callable[[], CompanyInputs], list[Override]]] = [
    ("mechanical", high_growth_inputs, []),
    ("mechanical", young_growth_inputs, []),
    (
        "overrides",
        high_growth_inputs,
        [
            OWNER("path.hold", 0.10),
            OWNER("shares.committed", 5e6, 2),
            OWNER("value.outside", 1.5, 3),
            OWNER("balance.minority", 50e6, 4),
        ],
    ),
    (
        "own rates",
        high_growth_inputs,
        [OWNER("rate.required_return", 0.10), OWNER("rate.terminal_growth", 0.02, 2)],
    ),
    ("foreign", lambda: in_sek(high_growth_inputs()), []),
    (
        "foreign, own rate",
        lambda: in_sek(high_growth_inputs()),
        [OWNER("rate.required_return", 0.10)],
    ),
    ("deep loss", growth_deep_loss, []),
    ("wide", growth_wide, []),
]
REFUSED = "value not positive under the reinvestment charge"


def _steps(inputs: CompanyInputs, *overrides: Override) -> RevenueGrowthSteps:
    """The steps of the review of ``inputs`` under the owner's ``overrides``, on the default
    policy."""
    s = revenue_growth_steps(reviewed(inputs, *overrides), load_policy())
    assert s is not None
    return s


@pytest.mark.parametrize("name,build,overrides", GROWTH)
def test_the_last_step_of_the_revenue_growth_route_is_the_value_a_share(
    name: str, build: Callable[[], CompanyInputs], overrides: list[Override]
) -> None:
    result = reviewed(build(), *overrides)
    s = revenue_growth_steps(result, load_policy())
    im = result.intermediates
    assert s is not None and s.valued and s.value == result.value
    assert s.years_today + s.terminal_today == pytest.approx(im["firm_value"], rel=1e-12)
    assert s.equity == s.firm_value - s.debt - s.minority + s.cash
    count = s.diluted_shares + s.committed_shares
    assert s.value_in_currency == pytest.approx(s.equity / count + s.outside, rel=1e-12)
    assert [y.tax for y in s.years] == im["tax_by_year"]
    for before, y in zip(s.years, s.years[1:]):
        assert y.revenue == pytest.approx(before.revenue * (1 + y.growth), rel=1e-12)
    for y in s.years:
        taxed = 0.0 if y.ebit < 0 else (y.ebit - y.loss_used) * s.tax_rate
        assert y.tax == pytest.approx(taxed, abs=1e-6) and y.fcff == y.nopat - y.reinvestment
        assert y.value_today == pytest.approx(y.fcff / (1 + s.hurdle_rate) ** y.year, rel=1e-12)


def test_each_year_names_where_its_growth_comes_from() -> None:
    """Year 1 grows from the last twelve months; years 2 and 3 take the analysts' growth, a year
    with none holding the year before's; years 4 and 5 the growth held, Fairband's cap for the
    company's size where year 3's is above it, the owner's figure where he set one; the fade
    after. A growth held below the terminal growth is year 3's."""
    hg = _steps(high_growth_inputs())
    sources = ["first", "analysts", "analysts", "hold", "hold", *["fade"] * 5]
    assert [y.growth_source for y in hg.years] == sources
    assert (hg.hold_source, hg.cap, hg.held_rate) == ("cap", 0.15, 0.15)
    year_3 = _steps(growth_year_3_held())
    assert [y.growth_source for y in year_3.years[:3]] == ["first", "analysts", "held"]
    assert year_3.years[2].growth == year_3.years[1].growth
    both = _steps(growth_both_held())
    assert [y.growth_source for y in both.years[:3]] == ["first", "held", "held"]
    assert both.years[1].growth == both.years[2].growth == both.years[0].growth
    falling = _steps(growth_falling())
    assert falling.hold_source == "year-3"
    assert falling.held_rate == falling.years[2].growth == pytest.approx(-0.0625)
    assert falling.held_rate < falling.terminal_growth
    judged = _steps(high_growth_inputs(), OWNER("path.hold", 0.10))
    assert (judged.hold_source, judged.held_rate) == ("input", 0.10)


def test_the_rates_are_the_results_own_in_its_currency() -> None:
    """The hurdle rate and the terminal growth the route read: the owner's for one company, and
    for a company in SEK the settings, or the owner's figure, restated into SEK."""
    policy = load_policy()
    own = _steps(
        high_growth_inputs(),
        OWNER("rate.required_return", 0.10),
        OWNER("rate.terminal_growth", 0.02, 2),
    )
    assert (own.hurdle_rate, own.terminal_growth, own.currency) == (0.10, 0.02, "USD")
    sek = _steps(in_sek(high_growth_inputs()))
    local = in_currency(policy, SEK_DIFFERENTIAL)
    assert (sek.hurdle_rate, sek.terminal_growth) == (local.required_return, local.terminal_growth)
    assert (sek.currency, sek.fx_rate) == ("SEK", 8.0)
    own_sek = _steps(in_sek(high_growth_inputs()), OWNER("rate.required_return", 0.10))
    restated = in_currency(replace(policy, required_return=0.10), SEK_DIFFERENTIAL)
    assert own_sek.hurdle_rate == restated.required_return


def test_a_wide_moat_s_terminal_return() -> None:
    """A Wide moat's terminal return is the return on new capital at the target margin, at least
    the hurdle rate and at most the hurdle rate plus the spread; another moat's is the hurdle
    rate."""
    wide = _steps(growth_wide())
    assert (wide.moat, wide.wide_spread, wide.terminal_return) == ("Wide", 0.04, 0.13)
    assert wide.return_on_new_capital == pytest.approx(0.207639, abs=1e-6)
    hg = _steps(high_growth_inputs())
    assert hg.moat == "None" and hg.wide_spread is None
    assert hg.terminal_return == hg.hurdle_rate


def test_the_dollar_ramp() -> None:
    """A trailing loss larger than revenue moves operating profit in dollars from the trailing
    operating profit to the target margin's share of the revenue of the year the ramp ends; each
    year's margin is its operating profit over its revenue."""
    s = revenue_growth_steps(reviewed(growth_dollar_ramp()), load_policy())
    assert s is not None
    assert (s.ramp, s.operating_income0, s.ramp_year) == ("dollars", -15_000e6, 10)
    assert all(y.margin == y.ebit / y.revenue for y in s.years)
    end = s.years[s.ramp_year - 1]
    assert end.ebit == pytest.approx(s.target_margin * end.revenue, rel=1e-12)


def test_the_convergence_year_is_the_policy_s() -> None:
    """The margin reaches the target in the policy's convergence year and keeps it after; a
    convergence year past year 10 leaves year 10 below the target."""
    early = reviewed(high_growth_inputs(), policy=AT_5)
    at_5 = revenue_growth_steps(early, AT_5)
    assert at_5 is not None and (at_5.convergence_year, at_5.ramp_year) == (5, 5)
    assert at_5.years[3].margin < at_5.target_margin
    assert all(y.margin == pytest.approx(at_5.target_margin) for y in at_5.years[4:])
    assert at_5.value == early.value == pytest.approx(320.69, abs=0.005)
    late = reviewed(high_growth_inputs(), policy=AT_12)
    at_12 = revenue_growth_steps(late, AT_12)
    assert at_12 is not None and (at_12.convergence_year, at_12.ramp_year) == (12, 10)
    assert at_12.years[-1].margin < at_12.target_margin
    assert at_12.value == late.value == pytest.approx(146.29, abs=0.005)


def test_a_loss_that_outlasts_year_9() -> None:
    """Losses carried into year 10 lower its tax; the years after it pay the full tax rate on
    year 10's operating profit."""
    s = _steps(growth_deep_loss())
    last = s.years[-1]
    assert last.loss_used > 0
    assert s.terminal_nopat == pytest.approx(last.ebit * (1 - s.tax_rate))
    assert s.terminal_nopat != last.nopat
    assert s.value == pytest.approx(5.92, abs=0.005)


def test_a_result_refused_for_its_value_keeps_its_steps() -> None:
    """The dollar ramp's result and one under a negative target margin are refused for their
    value: no value and no route, and the steps all the same, the last at or below zero. A year 10
    with no profit pays no tax, so the years after it read its operating profit untaxed."""
    ramp = reviewed(growth_dollar_ramp())
    below = reviewed(high_growth_inputs(), OWNER("margin.target", -0.05))
    for result in (ramp, below):
        assert (result.value, result.route, result.refusal) == (None, None, REFUSED)
        s = revenue_growth_steps(result, load_policy())
        assert s is not None and s.valued is False and s.value <= 0 and len(s.years) == 10
    negative = revenue_growth_steps(below, load_policy())
    assert negative is not None
    assert negative.terminal_nopat == negative.years[-1].ebit < 0


def test_no_steps_without_the_years() -> None:
    """A result refused before its arithmetic keeps no year, and a result of another route holds
    no revenue path: neither has the revenue-growth route's steps."""
    no_peers = reviewed(replace(high_growth_inputs(), peers=()))
    assert no_peers.refusal == "no target margin: 0 mature peers"
    assert "revenue_path" in no_peers.intermediates
    assert revenue_growth_steps(no_peers, load_policy()) is None
    for build in (mature_growth_inputs, mature_stable_inputs, decline_inputs, start_up_inputs):
        assert revenue_growth_steps(reviewed(build()), load_policy()) is None
