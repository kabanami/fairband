"""The steps of a valued mature result (spec 2026-12-05 valuation tab, 5.10): the engine's own
numbers for each line of the route's arithmetic, read from the result, the last step the result's
value a share."""

from collections.abc import Callable
from dataclasses import replace
from datetime import date

import pytest
from support.engine_companies import (
    FIXTURES,
    SEK_DIFFERENTIAL,
    fx_inputs,
    in_sek,
    mature_growth_inputs,
    mature_stable_inputs,
)
from support.owner import OWNER

from fairband.engine.classifier import Deciles
from fairband.engine.mature_growth import terminal_multiple
from fairband.engine.overrides import Override
from fairband.engine.review import review_company
from fairband.engine.roic import CapitalYear
from fairband.engine.route import CompanyInputs, value_company
from fairband.engine.steps import Steps, mature_steps, steps_of
from fairband.engine.types import ValuationResult
from fairband.policy import Policy, in_currency

TODAY = date(2026, 10, 31)  # the day the engine's test companies are valued
BOTH = [mature_growth_inputs, mature_stable_inputs]


def stable_in_sek() -> CompanyInputs:
    """MSCO reporting in SEK, at 8.0 SEK per USD and an inflation differential of 2%: a foreign
    filer on Mature Stable, whose path grows at the terminal growth restated into SEK."""
    return in_sek(mature_stable_inputs())


CASES: list[tuple[str, Callable[[], CompanyInputs], list[Override]]] = [
    ("mechanical", mature_growth_inputs, []),
    ("mechanical", mature_stable_inputs, []),
    (
        "overrides",
        mature_growth_inputs,
        [
            OWNER("growth.belief", 0.06),
            OWNER("return.runway", 0.20, 2),
            OWNER("shares.committed", 5e6, 3),
            OWNER("value.outside", 1.5, 4),
            OWNER("earnings.cycle_gap", 0.4, 5),
        ],
    ),
    (
        "overrides",
        mature_stable_inputs,
        [OWNER("earnings.nri_gap", 0.3), OWNER("earnings.cycle_gap", 0.2, 2)],
    ),
    (
        "own rates",
        mature_growth_inputs,
        [OWNER("rate.required_return", 0.10), OWNER("rate.terminal_growth", 0.02, 2)],
    ),
    ("own rates", mature_stable_inputs, [OWNER("rate.required_return", 0.10)]),
    ("guided", mature_growth_inputs, [OWNER("earnings.ntm", 12.0)]),
    ("foreign", fx_inputs, []),
    ("foreign, own rate", fx_inputs, [OWNER("rate.required_return", 0.10)]),
    ("foreign", stable_in_sek, []),
    ("foreign, own rate", stable_in_sek, [OWNER("rate.required_return", 0.10)]),
]
# the overrides of the cases on a foreign filer on Mature Stable
FOREIGN_STABLE = [overrides for _, build, overrides in CASES if build is stable_in_sek]


def _review(
    inputs: CompanyInputs, policy: Policy, deciles: Deciles, *overrides: Override
) -> tuple[ValuationResult, Steps]:
    """The company's review under the owner's ``overrides``, and its steps, whose last is the
    result's value a share."""
    mechanical = value_company(inputs, deciles, policy, TODAY)
    result = review_company(inputs, deciles, policy, TODAY, overrides, mechanical).result
    steps = mature_steps(result, policy)
    assert steps is not None and steps.value == result.value
    return result, steps


def _charge_off(i: CompanyInputs) -> CompanyInputs:
    """``i`` with invested capital at or below zero in every year: the runway charge is off."""
    negative = tuple(
        replace(y, total_current_liabilities=3 * (y.total_current_assets or 0))
        for y in i.capital_years
    )
    return replace(i, capital_years=negative)


def _few_returns(i: CompanyInputs) -> CompanyInputs:
    """``i`` with four ROIC years, too few for a runway return: the charge takes the terminal
    return in every year."""
    return replace(i, capital_years=i.capital_years[-4:])


def _with_revenue(
    i: CompanyInputs,
    revenue: tuple[float | None, float | None, float | None],
    analysts: tuple[int, int, int] = (20, 20, 20),
) -> CompanyInputs:
    """``i`` with consensus revenue means for its three annual years, ``None`` for none, each
    year with its count of revenue analysts."""
    rows = tuple(
        replace(a, revenue=x, analysts_revenue=n)
        for a, x, n in zip(i.annual_estimates, revenue, analysts, strict=True)
    )
    return replace(i, annual_estimates=rows)


@pytest.mark.parametrize("name,build,overrides", CASES)
def test_the_last_step_is_the_value_a_share(
    name: str,
    build: Callable[[], CompanyInputs],
    overrides: list[Override],
    policy: Policy,
    deciles: Deciles,
) -> None:
    inputs = build()
    mechanical = value_company(inputs, deciles, policy, TODAY)
    result = review_company(inputs, deciles, policy, TODAY, overrides, mechanical).result
    steps = mature_steps(result, policy)
    assert steps is not None and steps.value == result.value
    shares = steps.diluted_shares + steps.committed_shares
    assert steps.value_in_currency == steps.total / shares + steps.outside
    assert steps.years_today + steps.terminal_today == pytest.approx(steps.total, rel=1e-12)
    assert steps.years_today == pytest.approx(sum(y.value_today for y in steps.years), rel=1e-12)
    assert steps.years[0].earnings == steps.year1["earnings"]
    for before, y in zip(steps.years, steps.years[1:]):
        assert y.earnings == pytest.approx(before.earnings * (1 + y.growth), rel=1e-12)
    for y in steps.years:
        assert y.cash == pytest.approx(y.earnings * (1 - y.kept), rel=1e-12)
        assert y.value_today == pytest.approx(y.cash / (1 + steps.hurdle_rate) ** y.year, rel=1e-12)


def test_the_rates_are_the_results_own_in_its_currency(policy: Policy, deciles: Deciles) -> None:
    """The hurdle rate and the terminal growth are those the result was valued under: the
    settings, a company's own, and for a foreign filer either restated into its currency."""
    _, plain = _review(mature_growth_inputs(), policy, deciles)
    assert (plain.hurdle_rate, plain.terminal_growth) == (0.09, 0.03)
    assert (plain.currency, plain.fx_rate, plain.route) == ("USD", 1.0, "mature-growth")
    own = (OWNER("rate.required_return", 0.10), OWNER("rate.terminal_growth", 0.02, 2))
    _, rated = _review(mature_growth_inputs(), policy, deciles, *own)
    assert (rated.hurdle_rate, rated.terminal_growth) == (0.10, 0.02)
    _, foreign = _review(fx_inputs(), policy, deciles, own[0])
    restated = in_currency(replace(policy, required_return=0.10), SEK_DIFFERENTIAL)
    assert (foreign.hurdle_rate, foreign.terminal_growth) == (
        restated.required_return,
        restated.terminal_growth,
    )
    assert (foreign.currency, foreign.fx_rate) == ("SEK", 8.0)
    assert foreign.value == foreign.value_in_currency / 8.0


@pytest.mark.parametrize("overrides", FOREIGN_STABLE)
def test_a_foreign_filer_on_mature_stable_grows_at_its_restated_terminal_growth(
    overrides: list[Override], policy: Policy, deciles: Deciles
) -> None:
    """The foreign cases on Mature Stable are a valued Mature Stable result in SEK, whose path
    grows at the terminal growth restated into SEK, the hurdle rate the result's own restated."""
    result, steps = _review(stable_in_sek(), policy, deciles, *overrides)
    assert (result.route, steps.route) == ("mature-stable", "mature-stable")
    assert (steps.currency, steps.fx_rate) == ("SEK", 8.0)
    own = {o.tag: o.value for o in overrides}
    hurdle = own.get("rate.required_return", policy.required_return)
    restated = in_currency(replace(policy, required_return=hurdle), SEK_DIFFERENTIAL)
    assert (steps.hurdle_rate, steps.terminal_growth) == (
        restated.required_return,
        restated.terminal_growth,
    )
    assert {y.growth for y in steps.years[1:]} == {restated.terminal_growth}
    assert steps.years[-1].paid_growth == restated.terminal_growth


@pytest.mark.parametrize("build", BOTH)
def test_the_charge_off_keeps_nothing_in_the_runway_years(
    build: Callable[[], CompanyInputs], policy: Policy, deciles: Deciles
) -> None:
    """Method 4.6 rule 4: the company keeps nothing in years 1 to N − 1; year N and the terminal
    still charge at the terminal return."""
    _, steps = _review(_charge_off(build()), policy, deciles)
    assert steps.charge_off is True and steps.runway_return is None
    assert [y.kept for y in steps.years[:-1]] == [0.0] * (steps.runway - 1)
    assert all(y.cash == y.earnings for y in steps.years[:-1])
    last = steps.years[-1]
    assert last.kept > 0 and last.kept == steps.terminal_growth / steps.terminal_return


@pytest.mark.parametrize("build", BOTH)
def test_a_return_of_one_figure_in_every_year(
    build: Callable[[], CompanyInputs], policy: Policy, deciles: Deciles
) -> None:
    """Too few ROIC years: no measure of the return, so the terminal return in every year."""
    _, steps = _review(_few_returns(build()), policy, deciles)
    assert steps.charge_off is False and steps.runway_return == steps.terminal_return
    assert [y.return_on_capital for y in steps.years] == [steps.terminal_return] * steps.runway


def test_a_missing_analysts_step_takes_the_long_term_growth(
    policy: Policy, deciles: Deciles
) -> None:
    """No consensus for fiscal 2029: year 3's step is missing, and the long-term growth stands in,
    so nothing fades."""
    i = mature_growth_inputs()
    _, steps = _review(replace(i, annual_estimates=i.annual_estimates[:2]), policy, deciles)
    first, second, third = steps.years[:3]
    assert (first.growth, first.growth_source) == (None, "first")
    assert second.growth_source == "analysts" and second.growth == pytest.approx(0.12)
    assert (third.growth_source, third.growth) == ("stand-in", steps.long_term_growth)
    assert {y.growth_source for y in steps.years[3:]} == {"long-term"}


@pytest.mark.parametrize(
    "revenue,analysts,left_out,read",
    [
        # no revenue mean for fiscal 2029: year 3's revenue step is missing; year 2's is 8%
        ((24_000e6, 25_920e6, None), (20, 20, 20), 3, 2),
        # 66.7% in fiscal 2028 on 2 revenue analysts: year 2's step is thin, left out; year 3's 5%
        ((24_000e6, 40_000e6, 42_000e6), (20, 2, 20), 2, 3),
    ],
)
def test_a_missing_or_thin_revenue_step_takes_the_earnings_step(
    revenue: tuple[float | None, float | None, float | None],
    analysts: tuple[int, int, int],
    left_out: int,
    read: int,
    policy: Policy,
    deciles: Deciles,
) -> None:
    """The year before a year whose revenue step is missing or thin pays for that year's
    earnings growth; the year before the other pays for its revenue step."""
    inputs = _with_revenue(mature_growth_inputs(), revenue, analysts)
    _, steps = _review(inputs, policy, deciles)
    year = {y.year: y for y in steps.years}
    assert year[left_out - 1].paid_source == "stand-in"
    assert year[left_out - 1].paid_growth == year[left_out].growth
    assert year[read - 1].paid_source == "analysts"
    assert year[read - 1].paid_growth != year[read].growth


@pytest.mark.parametrize(
    "build,overrides",
    [
        # consensus revenue up 50% a year, above the 43.1% marginal return
        (lambda: _with_revenue(mature_growth_inputs(), (24_000e6, 36_000e6, 54_000e6)), []),
        # a return of 2% in year 1, below the 3% terminal growth it pays for
        (mature_stable_inputs, [OWNER("return.runway", 0.02)]),
    ],
)
def test_a_year_that_pays_out_less_than_nothing(
    build: Callable[[], CompanyInputs],
    overrides: list[Override],
    policy: Policy,
    deciles: Deciles,
) -> None:
    """Spec 2026-11-09 6.1: a year whose growth outruns its return keeps more than it earns; the
    owner funds the growth."""
    _, steps = _review(build(), policy, deciles, *overrides)
    first = steps.years[0]
    assert first.kept > 1 and first.cash < 0 and first.value_today < 0
    assert first.return_on_capital is not None
    assert first.kept == first.paid_growth / first.return_on_capital


def test_the_growth_fades_to_the_long_term_growth(policy: Policy, deciles: Deciles) -> None:
    """Years 2 and 3 are the analysts' steps; years 4 to 3 + the fade years fade from year 3's to
    the long-term growth, the last on it; the later years grow at it. The growth each year pays for
    fades from year 3's revenue step the same way, and the last year pays for the terminal
    growth."""
    inputs = _with_revenue(mature_growth_inputs(), (24_000e6, 25_920e6, 27_734.4e6))
    _, steps = _review(inputs, policy, deciles)
    n, fade = steps.runway, steps.fade_years
    assert (n, fade) == (20, 5)
    growth = [y.growth_source for y in steps.years]
    assert growth == ["first", "analysts", "analysts"] + ["fade"] * fade + ["long-term"] * (
        n - 3 - fade
    )
    fading = [y.growth for y in steps.years[3 : 3 + fade]]
    assert fading == sorted(fading, reverse=True) and fading[-1] == steps.long_term_growth
    assert fading[-2] is not None and fading[-2] > steps.long_term_growth
    paid = [y.paid_source for y in steps.years]
    assert paid == ["analysts"] * 2 + ["fade"] * fade + ["long-term"] * (n - 3 - fade) + [
        "terminal"
    ]
    assert [y.paid_growth for y in steps.years[:2]] == [pytest.approx(0.08), pytest.approx(0.07)]
    assert steps.years[1 + fade].paid_growth == steps.long_term_growth


@pytest.mark.parametrize("build", BOTH)
def test_the_last_year_pays_for_the_terminal_growth(
    build: Callable[[], CompanyInputs], policy: Policy, deciles: Deciles
) -> None:
    """Year N pays for the terminal growth at the terminal return, and its earnings times the
    terminal multiple is the value of the years after the runway."""
    _, steps = _review(build(), policy, deciles)
    last = steps.years[-1]
    assert len(steps.years) == steps.runway and last.year == steps.runway
    assert (last.paid_source, last.paid_growth) == ("terminal", steps.terminal_growth)
    assert last.return_on_capital == steps.terminal_return
    multiple = terminal_multiple(steps.terminal_return, steps.hurdle_rate, steps.terminal_growth)
    assert steps.terminal_multiple == multiple
    assert steps.terminal_value == last.earnings * multiple
    discount = (1 + steps.hurdle_rate) ** steps.runway
    assert steps.terminal_today == steps.terminal_value / discount


def test_mature_stable_grows_at_the_terminal_growth(policy: Policy, deciles: Deciles) -> None:
    """Mature Stable's path: the terminal growth in every year and paid for in every year, the
    return fading from year 1 (a hold of 0), and the no-growth value beside it."""
    result, steps = _review(mature_stable_inputs(), policy, deciles)
    assert steps.route == "mature-stable"
    assert steps.years[0].growth_source == "first"
    assert {y.growth_source for y in steps.years[1:]} == {"terminal"}
    assert {y.growth for y in steps.years[1:]} == {steps.terminal_growth}
    assert {y.paid_source for y in steps.years} == {"terminal"}
    assert (steps.hold_years, steps.fade_years) == (0, 0)
    assert steps.long_term_growth == steps.terminal_growth
    assert steps.no_growth_value == result.intermediates["epv"]
    assert steps.runway_return == result.intermediates["runway_return"]["value"]
    assert steps.years[0].return_on_capital != steps.terminal_return
    _, growth = _review(mature_growth_inputs(), policy, deciles)
    assert growth.no_growth_value is None


def test_year_one_on_mature_growth(policy: Policy, deciles: Deciles) -> None:
    """The analysts' NTM earnings a share less the stock pay, the one-time item and the mid-cycle
    correction, on the diluted shares; under a guided figure, that figure less the correction."""
    _, plain = _review(mature_growth_inputs(), policy, deciles)
    assert plain.year1 == {
        "ntm_eps": pytest.approx(5.90),
        "stock_pay": 0.0,
        "one_time": 0.0,
        "guided": None,
        "cycle_gap": 0.0,
        "earnings": pytest.approx(5.90 * 1_000e6),
    }
    assert plain.diluted_shares == 1_000e6 and plain.committed_shares == 0.0
    one_time = (OWNER("earnings.ntm_nri", 0.5), OWNER("earnings.cycle_gap", 0.4, 2))
    _, judged = _review(mature_growth_inputs(), policy, deciles, *one_time)
    assert judged.year1 == {
        "ntm_eps": pytest.approx(5.90),
        "stock_pay": 0.0,
        "one_time": 0.5,
        "guided": None,
        "cycle_gap": 0.4,
        "earnings": pytest.approx((5.90 - 0.5 - 0.4) * 1_000e6),
    }
    guided = (OWNER("earnings.ntm", 12.0), OWNER("earnings.cycle_gap", 0.4, 2))
    _, steps = _review(mature_growth_inputs(), policy, deciles, *guided)
    assert (steps.year1["guided"], steps.year1["one_time"]) == (12.0, 0.0)
    assert steps.year1["earnings"] == pytest.approx((12.0 - 0.4) * 1_000e6)


def test_year_one_on_mature_stable(policy: Policy, deciles: Deciles) -> None:
    """Trailing net income less the one-time items on the diluted shares; then scaled to the
    median margin where the margin flag fires; then less the mid-cycle correction."""
    _, plain = _review(mature_stable_inputs(), policy, deciles)
    assert plain.year1 == {
        "net_income": 3_400e6,
        "one_time": 0.0,
        "after_one_time": 3_400e6,
        "margin_scaled": False,
        "ttm_margin": pytest.approx(0.20),
        "median_margin": pytest.approx(0.20),
        "after_margin": 3_400e6,
        "cycle_gap": 0.0,
        "earnings": 3_400e6,
    }
    i = mature_stable_inputs()
    assert i.trailing is not None
    peak = replace(i, trailing=replace(i.trailing, operating_income=7_680e6))  # a 32% margin
    gaps = (OWNER("earnings.nri_gap", 0.3), OWNER("earnings.cycle_gap", 0.2, 2))
    result, steps = _review(peak, policy, deciles, *gaps)
    y1 = steps.year1
    assert (y1["net_income"], y1["one_time"], y1["cycle_gap"]) == (3_400e6, 0.3, 0.2)
    assert y1["after_one_time"] == pytest.approx(3_400e6 - 0.3 * 1_000e6)
    assert y1["margin_scaled"] is True
    assert y1["after_margin"] == pytest.approx(3_100e6 * 0.20 / 0.32)
    assert y1["earnings"] == result.intermediates["e_normalized"]
    assert y1["earnings"] == pytest.approx(3_100e6 * 0.20 / 0.32 - 0.2 * 1_000e6)


def _low_returns(i: CompanyInputs) -> CompanyInputs:
    """``i`` earning 7% of revenue on its capital of 0.83 × revenue: a marginal return near 6.3%,
    and near 7.7% on capital without goodwill and intangibles, both below the 9% hurdle rate, so
    the charge starts at the floor."""
    low = tuple(
        replace(y, operating_income=0.07 * (y.total_current_assets or 0) / 0.40)
        for y in i.capital_years
    )
    return replace(i, capital_years=low)


def _wide_rule(steps: Steps) -> float:
    """The terminal return the Wide moat's rule gives on the steps' own fields (``method.md``
    4.7): the return it reads, at least the hurdle rate and at most the hurdle rate plus the
    spread; the cap with the charge off; the hurdle rate where it reads none."""
    assert steps.wide_spread is not None
    cap = steps.hurdle_rate + steps.wide_spread
    if steps.wide_basis is not None:
        return max(steps.hurdle_rate, min(steps.wide_basis, cap))
    return cap if steps.charge_off else steps.hurdle_rate


@pytest.mark.parametrize("name,build,overrides", CASES)
def test_the_wide_moat_s_rule_reads_the_steps_own_figures(
    name: str,
    build: Callable[[], CompanyInputs],
    overrides: list[Override],
    policy: Policy,
    deciles: Deciles,
) -> None:
    """Spec 2026-12-05 valuation tab, 5.10, step 4: on a Wide moat the record holds the spread
    above the hurdle rate, a setting, and the return the terminal rule reads, so the page prints
    the rule with no figure of its own; the rule on them gives the terminal return, in the
    result's currency and under the result's own rates."""
    _, steps = _review(build(), policy, deciles, *overrides)
    assert steps.moat == "Wide" and steps.wide_spread == policy.wide_terminal_roic_spread
    assert steps.terminal_return == pytest.approx(_wide_rule(steps), rel=1e-12)


@pytest.mark.parametrize("build", BOTH)
def test_the_return_the_wide_moat_s_rule_reads(
    build: Callable[[], CompanyInputs], policy: Policy, deciles: Deciles
) -> None:
    """Method 4.7: the runway return in force, the engine's or an override's; under the floor the
    measure before it, not the floor; none with too few ROIC years (the hurdle rate) or with the
    charge off (the cap). A Narrow or None moat holds neither field: its terminal return is the
    hurdle rate."""
    r, spread = policy.required_return, policy.wide_terminal_roic_spread
    _, plain = _review(build(), policy, deciles)
    assert plain.wide_basis == plain.runway_return and plain.terminal_return == min(
        plain.wide_basis, r + spread
    )
    _, judged = _review(build(), policy, deciles, OWNER("return.runway", 0.20))
    assert (judged.wide_basis, judged.runway_return) == (0.20, 0.20)
    assert judged.terminal_return == pytest.approx(r + spread)
    floored, floor = _review(_low_returns(build()), policy, deciles)
    measure = floored.intermediates["runway_return"]
    assert measure["used"] == "floor" and floor.runway_return == r
    assert floor.wide_basis is not None and floor.wide_basis < r
    chosen = measure["marginal"] if measure["marginal_usable"] else measure["three_year"]
    assert floor.wide_basis == chosen and floor.terminal_return == r
    _, few = _review(_few_returns(build()), policy, deciles)
    assert (few.wide_basis, few.wide_spread, few.terminal_return) == (None, spread, r)
    _, off = _review(_charge_off(build()), policy, deciles)
    assert (off.wide_basis, off.charge_off) == (None, True)
    assert off.terminal_return == pytest.approx(r + spread)
    _, narrow = _review(replace(build(), moat_class="Narrow"), policy, deciles)
    assert (narrow.moat, narrow.wide_spread, narrow.wide_basis) == ("Narrow", None, None)
    assert narrow.terminal_return == r


def _bought_capital(i: CompanyInputs) -> CompanyInputs:
    """``i`` earning 7% of revenue, as ``_low_returns``, with 0.20 × revenue of its plant
    booked as goodwill: invested capital stays 0.83 × revenue, a return near 6.3%, but capital
    without goodwill and intangibles falls to 0.48 × revenue, a return near 10.9%, above the 9%
    hurdle rate."""

    def bought(y: CapitalYear) -> CapitalYear:
        revenue = (y.total_current_assets or 0) / 0.40
        return replace(y, net_ppe=0.30 * revenue, goodwill=0.30 * revenue)

    return replace(i, capital_years=tuple(bought(y) for y in _low_returns(i).capital_years))


@pytest.mark.parametrize("build", BOTH)
def test_the_wide_moat_s_rule_reads_the_return_without_goodwill(
    build: Callable[[], CompanyInputs], policy: Policy, deciles: Deciles
) -> None:
    """Method 4.7: a measure below the hurdle rate whose return without goodwill and intangibles
    is above it starts the charge at that return, and the moat's rule reads the same return, not
    the measure below the hurdle rate."""
    result, steps = _review(_bought_capital(build()), policy, deciles)
    measure = result.intermediates["runway_return"]
    assert measure["used"] == "without-goodwill"
    chosen = measure["marginal"] if measure["marginal_usable"] else measure["three_year"]
    assert chosen < policy.required_return < measure["value"]
    assert steps.wide_basis == steps.runway_return == measure["value"]
    assert steps.terminal_return == pytest.approx(_wide_rule(steps), rel=1e-12)


def test_no_steps_for_a_refusal_or_another_route(policy: Policy, deciles: Deciles) -> None:
    stable = mature_stable_inputs()
    assert stable.trailing is not None
    loss = replace(stable, trailing=replace(stable.trailing, net_income=-500e6, eps_diluted=-0.5))
    refused = value_company(loss, deciles, policy, TODAY)
    assert refused.value is None and mature_steps(refused, policy) is None
    gap = {"earnings.cycle_gap": OWNER("earnings.cycle_gap", 6.0)}  # above the NTM 5.90
    anchorless = value_company(mature_growth_inputs(), deciles, policy, TODAY, gap)
    assert anchorless.value is None and mature_steps(anchorless, policy) is None
    # the growth and decline companies value; a Start-up row carries its route and no value
    others = {"HGCO": True, "YGCO": True, "DCCO": True, "SUCO": False}
    for symbol, valued in others.items():
        result = value_company(FIXTURES[symbol](), deciles, policy, TODAY)
        assert result.route in {"revenue-growth", "decline", "start-up"}, symbol
        assert (result.value is not None) is valued, symbol
        assert mature_steps(result, policy) is None


def test_the_steps_of_any_result(policy: Policy, deciles: Deciles) -> None:
    """Spec 2026-12-07 valuation tab part 2, 5.1: each route's test company gives the record of
    its route; a result refused before its arithmetic gives none."""
    routes = {
        "MGCO": "mature-growth",
        "MSCO": "mature-stable",
        "HGCO": "revenue-growth",
        "YGCO": "revenue-growth",
        "DCCO": "decline",
        "SUCO": "start-up",
    }
    for symbol, route in routes.items():
        steps = steps_of(value_company(FIXTURES[symbol](), deciles, policy, TODAY), policy)
        assert steps is not None and steps.route == route, symbol
    stable = mature_stable_inputs()
    assert stable.trailing is not None
    loss = replace(stable, trailing=replace(stable.trailing, net_income=-500e6, eps_diluted=-0.5))
    before = [
        loss,
        replace(FIXTURES["HGCO"](), peers=()),
        replace(FIXTURES["DCCO"](), peers=(), capital_years=()),
        replace(FIXTURES["SUCO"](), moat_class=None),
    ]
    for inputs in before:
        refused = value_company(inputs, deciles, policy, TODAY)
        assert refused.value is None and steps_of(refused, policy) is None, inputs.symbol


def test_a_wide_moat_on_a_route_on_revenue_gives_that_route_s_steps(
    policy: Policy, deciles: Deciles
) -> None:
    """A valued High Growth or Decline result on a Wide moat, as the owner's class on the
    Valuation tab gives one: ``mature_steps`` reads no Wide moat's rule of a route that is not
    mature, so it gives no record and ``steps_of`` gives the route's own."""
    for symbol, route in (("HGCO", "revenue-growth"), ("DCCO", "decline")):
        inputs = replace(FIXTURES[symbol](), moat_class="Wide")
        result = value_company(inputs, deciles, policy, TODAY)
        assert result.value is not None and result.intermediates["moat"] == "Wide", symbol
        assert mature_steps(result, policy) is None, symbol
        steps = steps_of(result, policy)
        assert steps is not None and steps.route == route, symbol
