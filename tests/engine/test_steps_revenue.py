"""The steps of a revenue-growth result, of a Decline result and of a Start-up result (spec
2026-12-07 valuation tab part 2, 5.2 to 5.5): the engine's own numbers for each of the route's
steps, read from the result's intermediates, the last step the result's value a share; a result
refused for its value keeps its steps, and one refused before its arithmetic has none. A Start-up
result's steps are what its price needs, the business at the revenue needed worth what the price
pays."""

from collections.abc import Callable
from dataclasses import replace

import pytest
from support.engine_companies import (
    SEK_DIFFERENTIAL,
    SEK_RATE,
    decline_inputs,
    high_growth_inputs,
    in_sek,
    mature_growth_inputs,
    mature_stable_inputs,
    start_up_inputs,
    with_minority,
    young_growth_inputs,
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

from fairband.engine.overrides import Override
from fairband.engine.route import CompanyInputs
from fairband.engine.steps_revenue import (
    DeclineSteps,
    RevenueGrowthSteps,
    StartUpSteps,
    decline_steps,
    revenue_growth_steps,
    start_up_steps,
)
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


DECLINE: list[tuple[str, Callable[[], CompanyInputs], list[Override]]] = [
    ("mechanical", decline_inputs, []),
    ("decline rate of zero", decline_inputs, [OWNER("decline.rate", 0.0)]),
    (
        "overrides",
        decline_inputs,
        [
            OWNER("decline.rate", 0.0),
            OWNER("shares.committed", 5e6, 2),
            OWNER("value.outside", 1.5, 3),
            OWNER("balance.minority", 50e6, 4),
        ],
    ),
    ("own rate", decline_inputs, [OWNER("rate.required_return", 0.10)]),
    ("foreign", lambda: in_sek(decline_inputs()), []),
    ("net cash", decline_net_cash, []),
    ("no interest", decline_no_interest, []),
    ("no debt line", decline_no_debt_line, []),
    ("floor", decline_floor, []),
    ("no floor", decline_no_floor, []),
    ("on trend", decline_on_trend, []),
    ("year 5", decline_year_5, []),
    ("year 3 held", decline_year_3_held, []),
    ("year 4 alone", decline_year_4_alone, []),
    ("trailing margin", decline_trailing_margin, []),
    ("four margins", decline_four_margins, []),
]
NOT_POSITIVE = "value not positive in the run-off"


def _decline(inputs: CompanyInputs, *overrides: Override) -> DeclineSteps:
    """The Decline steps of the review of ``inputs`` under the owner's ``overrides``, on the
    default policy."""
    s = decline_steps(reviewed(inputs, *overrides), load_policy())
    assert s is not None
    return s


@pytest.mark.parametrize("name,build,overrides", DECLINE)
def test_the_last_step_of_the_decline_route_is_the_value_a_share(
    name: str, build: Callable[[], CompanyInputs], overrides: list[Override]
) -> None:
    result = reviewed(build(), *overrides)
    s = decline_steps(result, load_policy())
    im = result.intermediates
    assert s is not None and s.valued and s.value == result.value
    assert s.years_today + s.terminal_today == pytest.approx(im["firm_value"], rel=1e-12)
    assert [y.tax for y in s.years] == im["tax_by_year"]
    before = s.revenue0
    for y in s.years:
        assert y.revenue == pytest.approx(before * (1 + y.growth), rel=1e-12)
        assert y.ebit == pytest.approx(y.revenue * s.margin, rel=1e-12)
        shift = (y.revenue - before) / s.sales_to_capital
        assert y.reinvestment == pytest.approx(max(0.0, shift), abs=1e-6)
        assert y.release == pytest.approx(max(0.0, -shift) * s.recovery, abs=1e-6)
        taxed = 0.0 if y.ebit < 0 else (y.ebit - y.loss_used) * s.tax_rate
        assert y.tax == pytest.approx(taxed, abs=1e-6)
        assert y.fcff == y.nopat - y.reinvestment + y.release
        assert y.value_today == pytest.approx(y.fcff / (1 + s.hurdle_rate) ** y.year, rel=1e-12)
        before = y.revenue
    assert s.terminal_value == pytest.approx(s.terminal_nopat / s.hurdle_rate)
    count = s.diluted_shares + s.committed_shares
    owners = s.firm_value - s.debt - s.minority + s.cash
    assert s.going_concern == pytest.approx(owners / count, rel=1e-12)
    if s.floor is not None:
        assert s.current_assets is not None and s.total_liabilities is not None
        net = s.current_assets - s.total_liabilities - s.minority
        assert s.floor == pytest.approx(net / count, rel=1e-12)
    assert s.floored == (s.floor if s.floor_applies else s.going_concern)
    sale = s.distress_fraction * s.firm_value + s.cash - s.debt - s.minority
    assert s.distress == pytest.approx(max(0.0, sale) / count, rel=1e-12)
    if s.coverage is not None:
        assert s.interest is not None
        assert s.rating_ebit == pytest.approx(s.revenue0 * s.margin, rel=1e-12)
        assert s.coverage == pytest.approx(s.rating_ebit / s.interest, rel=1e-12)
    weighted = s.floored if s.chance is None else s.floored * (1 - s.chance) + s.distress * s.chance
    assert s.value_in_currency == pytest.approx(weighted + s.outside)


def test_the_decline_route_s_worked_numbers() -> None:
    """Method 6a.12: the going-concern value 5.0748 a share, the distress-sale value 2.6449, a
    cover of 4.0 rated A- with a 5% chance of distress, no floor, and the value 4.9533."""
    s = _decline(decline_inputs())
    assert s.going_concern == pytest.approx(5.0748, abs=1e-4)
    assert s.distress == pytest.approx(2.6449, abs=1e-4)
    assert (s.chance, s.rating) == (0.05, "A-")
    assert s.coverage == pytest.approx(4.0)
    assert s.floor == pytest.approx(-2.0) and s.floor_applies is False
    assert s.value == pytest.approx(4.9533, abs=1e-4)
    assert (s.margin_basis, s.margin_years) == ("median", 5)
    assert (s.consensus_years, s.decline_rate) == (3, -0.04)
    assert (s.current_assets, s.total_liabilities) == (300e6, 500e6)


def test_each_year_of_the_run_off_names_where_its_growth_comes_from() -> None:
    """Year 1 grows from the last twelve months and the analysts' years after it take their
    growth, a year 2 or 3 with none holding the year before's; the years after the analysts' last
    fade the decline rate to zero. With no usable consensus years 1 to 3 shrink at the decline
    rate."""
    dc = _decline(decline_inputs())
    assert [y.growth_source for y in dc.years] == ["first", "analysts", "analysts", *["fade"] * 7]
    trend = _decline(decline_on_trend())
    assert [y.growth_source for y in trend.years[:4]] == ["trend", "trend", "trend", "fade"]
    assert trend.ntm_revenue is None
    year_5 = _decline(decline_year_5())
    assert [y.growth_source for y in year_5.years[3:6]] == ["analysts", "analysts", "fade"]
    assert year_5.consensus_years == 5
    held = _decline(decline_year_3_held())
    assert [y.growth_source for y in held.years[:4]] == ["first", "analysts", "held", "fade"]
    assert held.consensus_years == 3
    alone = _decline(decline_year_4_alone())
    sources = ["first", "held", "held", "analysts", "fade"]
    assert [y.growth_source for y in alone.years[:5]] == sources
    assert alone.consensus_years == 4


def test_the_floor() -> None:
    """Net current assets above zero and above the going-concern value floor it; a balance sheet
    without total liabilities gives no floor."""
    floor = _decline(decline_floor())
    assert floor.floor == pytest.approx(6.0) and floor.floor_applies
    assert floor.floored == pytest.approx(6.0)
    none = _decline(decline_no_floor())
    assert none.floor is None and none.total_liabilities is None
    assert none.floor_applies is False


def test_the_chance_of_distress() -> None:
    """Cash that covers the debt gives a chance of nil; net debt with no interest expense on file,
    or no debt line on file, gives no rating and no chance, the note saying why."""
    net_cash = _decline(decline_net_cash())
    assert (net_cash.rating_note, net_cash.chance, net_cash.rating) == ("no net debt", 0.0, "—")
    no_interest = _decline(decline_no_interest())
    assert no_interest.rating_note == "no interest expense on file"
    assert no_interest.chance is None and no_interest.rating is None
    no_debt = _decline(decline_no_debt_line())
    assert no_debt.rating_note == "no debt line on file"
    assert no_debt.chance is None and no_debt.rating is None


def test_a_run_off_refused_for_its_value_keeps_its_steps() -> None:
    """A margin below zero rates the company D, a chance of distress of 100%, and leaves the value
    the distress-sale value, nil; with net cash the value is the going-concern value, below zero.
    Both are refused for their value and keep their steps."""
    losses = reviewed(decline_losses())
    assert (losses.value, losses.refusal) == (None, NOT_POSITIVE)
    s = decline_steps(losses, load_policy())
    assert s is not None and s.valued is False and s.value == 0.0
    assert (s.rating, s.chance) == ("D", 1.0)
    assert s.rating_ebit < 0 and s.terminal_nopat < 0
    net_cash = reviewed(decline_losses_net_cash())
    assert net_cash.refusal == NOT_POSITIVE
    cash = decline_steps(net_cash, load_policy())
    assert cash is not None and cash.valued is False and cash.value < 0


def test_the_margin_of_the_last_twelve_months() -> None:
    """Fewer than three fiscal margins give the margin of the last twelve months; three or more,
    their median."""
    trailing = _decline(decline_trailing_margin())
    assert (trailing.margin_basis, trailing.margin_years) == ("trailing", 2)
    four = _decline(decline_four_margins())
    assert (four.margin_basis, four.margin_years) == ("median", 4)


def test_no_decline_steps_without_the_years() -> None:
    """A Decline result refused before its arithmetic keeps no year, and a result of another route
    holds no run-off: neither has the Decline route's steps."""
    alone = reviewed(replace(decline_inputs(), peers=(), capital_years=()))
    assert alone.refusal == "no sales-to-capital"
    assert decline_steps(alone, load_policy()) is None
    others = (
        high_growth_inputs,
        young_growth_inputs,
        mature_growth_inputs,
        mature_stable_inputs,
        start_up_inputs,
    )
    for build in others:
        assert decline_steps(reviewed(build()), load_policy()) is None


START_UP: list[tuple[str, Callable[[], CompanyInputs], list[Override]]] = [
    ("mechanical", start_up_inputs, []),
    ("wide", start_up_wide, []),
    ("foreign", lambda: in_sek(start_up_inputs()), []),
    ("minority", lambda: with_minority(start_up_inputs(), 100.0), []),
    ("committed shares", start_up_inputs, [OWNER("shares.committed", 10.0)]),
    ("own rate", start_up_inputs, [OWNER("rate.required_return", 0.10)]),
]


def _start_up(inputs: CompanyInputs, *overrides: Override) -> StartUpSteps:
    """The Start-up steps of the review of ``inputs`` under the owner's ``overrides``, on the
    default policy."""
    s = start_up_steps(reviewed(inputs, *overrides), load_policy())
    assert s is not None
    return s


@pytest.mark.parametrize("name,build,overrides", START_UP)
def test_the_business_at_the_revenue_needed_is_worth_what_the_price_pays(
    name: str, build: Callable[[], CompanyInputs], overrides: list[Override]
) -> None:
    result = reviewed(build(), *overrides)
    s = start_up_steps(result, load_policy())
    requirement = result.intermediates["requirement"]
    assert s is not None and s.needs == "revenue" and s.route == "start-up"
    assert s.price_pays is not None and s.market_cap is not None
    assert s.price_pays == pytest.approx(s.market_cap + s.debt + s.minority - s.cash, rel=1e-12)
    assert s.firm_value == pytest.approx(s.price_pays, rel=1e-8)
    assert s.years_today is not None and s.terminal_today is not None
    assert s.years_today + s.terminal_today == s.firm_value
    assert len(s.years) == s.runway == 10
    assert [y.tax for y in s.years] == requirement["path"]["tax"]
    assert s.tax_rate is not None
    for y in s.years:
        taxed = 0.0 if y.ebit < 0 else (y.ebit - y.loss_used) * s.tax_rate
        assert y.tax == pytest.approx(taxed, abs=1e-6) and y.fcff == y.nopat - y.reinvestment
        assert y.value_today == pytest.approx(y.fcff / (1 + s.hurdle_rate) ** y.year, rel=1e-12)
    assert s.years[-1].revenue == pytest.approx(s.required_revenue)
    assert s.terminal_value == requirement["terminal_value"]
    count = s.diluted_shares + s.committed_shares
    net_cash = (s.cash - s.debt - s.minority) / count
    assert s.net_cash_per_share == pytest.approx(net_cash, rel=1e-12)


def test_the_start_up_route_s_worked_numbers() -> None:
    """Method 6b.7: the price pays 1,700 for the business and needs a revenue of 1,725.73 in year
    10; a cash floor of 3.00 a share; a burn of 75 a year, which the cash covers 4.0 years. On a
    Wide moat the terminal return is the 13% cap and the revenue needed 1,514.51."""
    s = _start_up(start_up_inputs())
    assert s.price_pays == pytest.approx(1_700, abs=0.01)
    assert s.required_revenue == pytest.approx(1_725.73, abs=0.01)
    assert s.net_cash_per_share == pytest.approx(3.00, abs=0.01)
    assert s.burn == pytest.approx(75, abs=0.01)
    assert s.burn_cover_years == pytest.approx(4.0, abs=0.01)
    assert (s.burn_state, s.moat, s.wide_spread) == ("burning", "None", None)
    assert s.revenue0_on_file is True and s.operating_income_source == "trailing"
    assert (s.revenue0, s.operating_income0) == (0.0, -50.0)
    assert (s.target_margin, s.sales_to_capital, s.tax_rate) == (0.25, 1.5, 0.25)
    assert s.terminal_return == s.hurdle_rate == 0.09
    wide = _start_up(start_up_wide())
    assert (wide.moat, wide.wide_spread, wide.terminal_return) == ("Wide", 0.04, 0.13)
    assert wide.return_on_new_capital == pytest.approx(0.28125)
    assert wide.required_revenue == pytest.approx(1_514.51, abs=0.01)


def test_the_terms_of_what_the_price_pays() -> None:
    """A minority interest is paid for with the business and comes off the net cash; committed
    shares divide it with the diluted shares; a company in SEK reads its market cap and its
    figures in SEK, at the hurdle rate restated into SEK; the owner's hurdle rate raises the
    revenue the price needs."""
    minority = _start_up(with_minority(start_up_inputs(), 100.0))
    assert (minority.minority, minority.price_pays) == (100.0, pytest.approx(1_800))
    assert minority.net_cash_per_share == pytest.approx(2.0)
    assert minority.required_revenue == pytest.approx(1_820.2429, abs=1e-4)
    committed = _start_up(start_up_inputs(), OWNER("shares.committed", 10.0))
    assert (committed.diluted_shares, committed.committed_shares) == (100.0, 10.0)
    assert committed.net_cash_per_share == pytest.approx(300 / 110)
    sek = _start_up(in_sek(start_up_inputs()))
    assert (sek.currency, sek.fx_rate) == ("SEK", SEK_RATE)
    assert sek.price_pays == pytest.approx(13_600)
    local = in_currency(load_policy(), SEK_DIFFERENTIAL)
    assert (sek.hurdle_rate, sek.terminal_growth) == (local.required_return, local.terminal_growth)
    own = _start_up(start_up_inputs(), OWNER("rate.required_return", 0.10))
    assert (own.hurdle_rate, own.currency, own.fx_rate) == (0.10, "USD", 1.0)
    assert own.required_revenue == pytest.approx(2_062.0032, abs=1e-4)


def test_the_price_needs_no_revenue() -> None:
    """Net cash that covers the price needs no revenue, and nor does a price the ramp to no revenue
    in year 10 is already worth: neither record holds a year or a figure after the last year. Net
    cash that covers the price needs no revenue where the route cannot work one out too (method
    6b.2), and the record keeps the route's reason."""
    for build, needs, pays in (
        (start_up_net_cash, "net-cash", -50.0),
        (start_up_worth_it, "nothing", 10.0),
    ):
        s = _start_up(build())
        assert (s.needs, s.years, s.required_revenue) == (needs, (), 0.0)
        assert s.price_pays == pytest.approx(pays)
        after = (s.terminal_nopat, s.terminal_value, s.terminal_today, s.years_today, s.firm_value)
        assert after == (None,) * 5
    covered = _start_up(start_up_no_peers_net_cash())
    assert (covered.needs, covered.price_pays, covered.years) == ("net-cash", -50.0, ())
    assert covered.reason == "no target margin: 0 mature peers"


def test_a_requirement_the_route_cannot_work_out() -> None:
    """No peers give no target margin; no market cap gives no price for the business; a target
    margin below zero gives no revenue that reaches the price. Each record holds the route's
    reason and no year, and what the price pays for the business wherever the market cap is on
    file, though the route leaves it uncomputed with an input of the ramp missing (the design's
    5.5)."""
    cases: list[tuple[CompanyInputs, list[Override], str]] = [
        (start_up_no_peers(), [], "no target margin: 0 mature peers"),
        (start_up_no_market_cap(), [], "no market cap"),
        (start_up_inputs(), [OWNER("margin.target", -0.05)], "no revenue reaches the price"),
    ]
    for inputs, overrides, reason in cases:
        s = _start_up(inputs, *overrides)
        assert (s.needs, s.reason, s.years) == ("unknown", reason, ())
        assert s.required_revenue is None and s.firm_value is None
    no_peers = _start_up(start_up_no_peers())
    assert no_peers.target_margin is None and no_peers.return_on_new_capital is None
    assert (no_peers.needs, no_peers.reason) == ("unknown", "no target margin: 0 mature peers")
    assert no_peers.price_pays == 1700.0
    minority = _start_up(with_minority(start_up_no_peers(), 100.0))
    assert (minority.needs, minority.minority, minority.price_pays) == ("unknown", 100.0, 1800.0)
    no_market_cap = _start_up(start_up_no_market_cap())
    assert no_market_cap.price_pays is None and no_market_cap.market_cap is None
    out_of_reach = _start_up(start_up_inputs(), OWNER("margin.target", -0.05))
    assert out_of_reach.price_pays == pytest.approx(1_700)


def test_the_burn_and_the_cash() -> None:
    """A trailing free cash flow at zero or above is not burning; with no cash figure on file the
    burn has no cover and the cash counts as nil; with no trailing figures the burn is unknown,
    the revenue starts from nil with none on file and the operating profit from the last fiscal
    year's."""
    not_burning = _start_up(start_up_not_burning())
    burn = (not_burning.burn_state, not_burning.burn, not_burning.burn_cover_years)
    assert burn == ("not burning", None, None) and not_burning.cash_known is True
    no_cash = _start_up(start_up_no_cash())
    assert (no_cash.burn_state, no_cash.burn_cover_years) == ("burning", None)
    assert no_cash.burn == pytest.approx(75)
    assert (no_cash.cash_known, no_cash.cash) == (False, 0.0)
    no_trailing = _start_up(start_up_no_trailing())
    burn = (no_trailing.burn_state, no_trailing.burn, no_trailing.burn_cover_years)
    assert burn == ("unknown", None, None) and no_trailing.cash_known is True
    assert (no_trailing.revenue0_on_file, no_trailing.revenue0) == (False, 0.0)
    assert no_trailing.operating_income_source == "fiscal-year"
    assert no_trailing.operating_income0 == -50.0


def test_a_ramp_with_no_operating_profit_on_file() -> None:
    """No trailing figures and no operating income in the last fiscal year: the ramp starts from
    an operating profit of nil, with no figure on file."""
    result = reviewed(start_up_no_operating_profit())
    assert result.refusal == "Start-up: no value by design"
    s = start_up_steps(result, load_policy())
    assert s is not None
    assert (s.operating_income_source, s.operating_income0) == ("none", 0.0)


def test_no_start_up_steps_without_a_requirement() -> None:
    """A Start-up row refused before its route holds no requirement, and a result of another route
    holds none: neither has the Start-up route's steps."""
    no_class = reviewed(replace(start_up_inputs(), moat_class=None))
    assert no_class.refusal == "no moat class"
    assert start_up_steps(no_class, load_policy()) is None
    others = (
        high_growth_inputs,
        young_growth_inputs,
        mature_growth_inputs,
        mature_stable_inputs,
        decline_inputs,
    )
    for build in others:
        assert start_up_steps(reviewed(build()), load_policy()) is None
