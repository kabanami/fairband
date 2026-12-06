"""A company's own hurdle rate and terminal growth: the owner's two rate overrides, which the
engine puts in the setting's place for that company's review (spec 2026-12-05 valuation tab,
5.5)."""

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime

import pytest
from support.engine_companies import FIXTURES, fx_inputs, mature_growth_inputs

from fairband.engine.classifier import Deciles
from fairband.engine.overrides import Override, OverrideTag
from fairband.engine.rates import RATES_PAIR, pair_holds, setting_of, under_rates
from fairband.engine.review import review_company
from fairband.engine.route import CompanyInputs, value_company
from fairband.policy import Policy

TODAY = date(2026, 10, 31)
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
RATES = [
    ("rate.required_return", "required_return", 0.10),
    ("rate.terminal_growth", "terminal_growth", 0.02),
]


def OWNER(tag: OverrideTag, value: float | str, id: int = 1) -> Override:
    """The owner's applied override: no actor, and no reason given."""
    return Override(id, tag, value, "owner", None, NOW, "")


@pytest.mark.parametrize("build", [*FIXTURES.values(), fx_inputs])
@pytest.mark.parametrize("tag,field,value", RATES)
def test_a_result_under_an_owners_rate_is_the_result_under_that_setting(
    build: Callable[[], CompanyInputs],
    tag: OverrideTag,
    field: str,
    value: float,
    policy: Policy,
    deciles: Deciles,
) -> None:
    inputs = build()
    own = value_company(inputs, deciles, policy, TODAY, {tag: OWNER(tag, value)})
    setting = value_company(inputs, deciles, replace(policy, **{field: value}), TODAY)
    assert (own.value, own.refusal, own.levels) == (setting.value, setting.refusal, setting.levels)
    assert own.intermediates == setting.intermediates
    assert own.settings_hash == policy.settings_hash and own.policy_version == policy.version
    cited = {(i.name, i.tag) for i in own.inputs}
    assert (tag, "JUDGMENT") in cited and (field, "RULE") not in cited


def test_the_mechanical_result_is_untouched(policy: Policy, deciles: Deciles) -> None:
    for build in FIXTURES.values():
        inputs = build()
        assert value_company(inputs, deciles, policy, TODAY, {}) == value_company(
            inputs, deciles, policy, TODAY
        )


def test_a_rate_is_a_bridge_line_right_after_the_phase(policy: Policy, deciles: Deciles) -> None:
    inputs = mature_growth_inputs()
    mechanical = value_company(inputs, deciles, policy, TODAY)
    review = review_company(
        inputs,
        deciles,
        policy,
        TODAY,
        [OWNER("growth.belief", 0.06, 2), OWNER("rate.required_return", 0.10, 1)],
        mechanical,
    )
    first = review.bridge[0]
    assert (first.tag, first.old, first.new) == (
        "rate.required_return",
        policy.required_return,
        0.10,
    )
    assert review.mechanical_value == mechanical.value
    assert review.result.value is not None and mechanical.value is not None
    deltas = [line.delta for line in review.bridge]
    assert [line.tag for line in review.bridge] == ["rate.required_return", "growth.belief"]
    assert sum(d for d in deltas if d is not None) == pytest.approx(
        review.result.value - mechanical.value
    )
    assert None not in deltas


def test_a_pair_that_fails_is_a_refusal_and_the_next_line_carries_the_effect(
    policy: Policy, deciles: Deciles
) -> None:
    high = replace(policy, terminal_growth=0.05)
    inputs = mature_growth_inputs()
    mechanical = value_company(inputs, deciles, high, TODAY)
    alone = value_company(
        inputs,
        deciles,
        high,
        TODAY,
        {"rate.required_return": OWNER("rate.required_return", 0.04)},
    )
    assert (alone.value, alone.refusal) == (None, RATES_PAIR)
    review = review_company(
        inputs,
        deciles,
        high,
        TODAY,
        [OWNER("rate.required_return", 0.04, 1), OWNER("rate.terminal_growth", 0.01, 2)],
        mechanical,
    )
    r, g = review.bridge
    assert (r.delta, r.refusal) == (None, RATES_PAIR)
    assert review.result.value is not None and mechanical.value is not None
    assert g.delta == pytest.approx(review.result.value - mechanical.value)


def test_the_rates_in_force_are_the_owners_else_the_settings(policy: Policy) -> None:
    """``setting_of`` reads the policy's figure, the bridge's old value; ``under_rates`` puts an
    owner's rate in its place and keeps every other field, and gives the policy itself with
    neither; ``pair_holds`` reads the pair in force."""
    assert setting_of(policy, "rate.required_return") == policy.required_return == 0.09
    assert setting_of(policy, "rate.terminal_growth") == policy.terminal_growth == 0.03
    assert under_rates(policy, {}) is policy
    hurdle: dict[OverrideTag, Override] = {
        "rate.required_return": OWNER("rate.required_return", 0.12)
    }
    rated = under_rates(policy, hurdle)
    assert rated == replace(policy, required_return=0.12)
    assert (rated.version, rated.settings_hash) == (policy.version, policy.settings_hash)
    growth: dict[OverrideTag, Override] = {
        "rate.terminal_growth": OWNER("rate.terminal_growth", 0.05)
    }
    assert under_rates(policy, hurdle | growth) == replace(
        policy, required_return=0.12, terminal_growth=0.05
    )
    assert pair_holds(policy, {}) and pair_holds(policy, hurdle) and pair_holds(policy, growth)
    # the terminal growth must be below the hurdle rate: equal fails, as the settings' rule does
    at = {**growth, "rate.required_return": OWNER("rate.required_return", 0.05)}
    assert not pair_holds(policy, at)
    low = {"rate.required_return": OWNER("rate.required_return", 0.04)}
    assert not pair_holds(replace(policy, terminal_growth=0.05), low)
