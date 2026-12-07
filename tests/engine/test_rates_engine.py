"""A company's own hurdle rate and terminal growth: the owner's two rate overrides, which the
engine puts in the setting's place for that company's review (spec 2026-12-05 valuation tab,
5.5), and which every reader that rebuilds figures from a stored result takes from the result."""

from collections.abc import Callable
from dataclasses import replace
from datetime import date

import pytest
from support.engine_companies import (
    ABOVE_BOUND,
    FIXTURES,
    SEK_DIFFERENTIAL,
    ars_refused_inputs,
    fx_inputs,
    mature_growth_inputs,
)
from support.owner import OWNER

from fairband.engine.classifier import Deciles
from fairband.engine.overrides import Override, OverrideTag
from fairband.engine.rates import (
    RATES_PAIR,
    local_policy,
    pair_holds,
    policy_of,
    required_return_of,
    setting_of,
    under_rates,
)
from fairband.engine.review import review_company
from fairband.engine.route import CompanyInputs, reprice, value_company
from fairband.engine.types import result_from_json, result_to_json
from fairband.policy import Policy, in_currency

TODAY = date(2026, 10, 31)
DAY = date(2026, 11, 2)  # the day of the price a stored result is repriced at
RATES = [
    ("rate.required_return", "required_return", 0.10),
    ("rate.terminal_growth", "terminal_growth", 0.02),
]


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


@pytest.mark.parametrize("build", [*FIXTURES.values(), fx_inputs])
@pytest.mark.parametrize("tag,field,value", RATES)
def test_a_reprice_under_an_owners_rate_is_the_fresh_result_at_that_price(
    build: Callable[[], CompanyInputs],
    tag: OverrideTag,
    field: str,
    value: float,
    policy: Policy,
    deciles: Deciles,
) -> None:
    """The design's 5.5 and 8: a stored result valued under an owner's rate, repriced as a price
    refresh reprices it, reads the result's rate and never the setting's, so it is the fresh
    result at that price under the same override: every intermediate, the value, the word and
    the flags. A company whose route gives no value at the price is compared on its refusal, and
    what the reprice rebuilds on it (a Start-up row's requirement) is what a reprice of the
    result under that setting rebuilds."""
    inputs = build()
    assert inputs.price is not None
    judged = {tag: OWNER(tag, value)}
    held = result_from_json(result_to_json(value_company(inputs, deciles, policy, TODAY, judged)))
    price = inputs.price * 1.25
    moved = reprice(held, price, DAY, policy)
    fresh = value_company(
        replace(inputs, price=price, price_date=DAY), deciles, policy, TODAY, judged
    )
    if fresh.value is None:
        assert (moved.value, moved.refusal) == (None, fresh.refusal)
        setting = replace(policy, **{field: value})
        plain = value_company(inputs, deciles, setting, TODAY)
        assert moved.intermediates == reprice(plain, price, DAY, setting).intermediates
        return
    assert moved.intermediates == fresh.intermediates
    assert (moved.value, moved.designation, moved.flags) == (
        fresh.value,
        fresh.designation,
        fresh.flags,
    )


def test_the_hurdle_rate_a_result_read(policy: Policy, deciles: Deciles) -> None:
    """The setting's RULE entry on a mechanical result; the owner's figure, its JUDGMENT entry,
    under an own hurdle rate; on a company in SEK that figure restated by the result's inflation
    differential, as the setting is (method 7)."""
    own: dict[OverrideTag, Override] = {"rate.required_return": OWNER("rate.required_return", 0.10)}
    usd, sek = mature_growth_inputs(), fx_inputs()
    assert required_return_of(value_company(usd, deciles, policy, TODAY)) == policy.required_return
    assert required_return_of(value_company(usd, deciles, policy, TODAY, own)) == 0.10
    restated = in_currency(replace(policy, required_return=0.10), SEK_DIFFERENTIAL).required_return
    assert required_return_of(value_company(sek, deciles, policy, TODAY, own)) == restated
    setting = in_currency(policy, SEK_DIFFERENTIAL).required_return
    assert required_return_of(value_company(sek, deciles, policy, TODAY)) == setting


def test_the_policy_a_result_was_valued_under(policy: Policy, deciles: Deciles) -> None:
    """``policy_of`` puts each rate the result's JUDGMENT entries hold in the setting's place, in
    US dollar terms as the override is, and gives the policy itself for a result valued under
    neither; a stored result reads the same."""
    inputs = fx_inputs()
    assert policy_of(value_company(inputs, deciles, policy, TODAY), policy) is policy
    both: dict[OverrideTag, Override] = {
        "rate.required_return": OWNER("rate.required_return", 0.10, 1),
        "rate.terminal_growth": OWNER("rate.terminal_growth", 0.02, 2),
    }
    result = value_company(inputs, deciles, policy, TODAY, both)
    expected = replace(policy, required_return=0.10, terminal_growth=0.02)
    assert policy_of(result, policy) == expected
    assert policy_of(result_from_json(result_to_json(result)), policy) == expected
    growth = {"rate.terminal_growth": both["rate.terminal_growth"]}
    alone = value_company(inputs, deciles, policy, TODAY, growth)
    assert policy_of(alone, policy) == replace(policy, terminal_growth=0.02)


def test_the_local_policy_is_the_result_s_own_restated(policy: Policy, deciles: Deciles) -> None:
    """``local_policy`` is the policy a result was valued under (``policy_of``) restated into its
    reporting currency by its inflation differential, the policy its route ran on: the policy
    itself for a USD result under the settings; the owner's rates on a USD result; the settings
    or the owner's rates restated on a company in SEK; and the policy itself for a row refused
    for its currency's own reason, which carries no rate. Its hurdle rate is the one the route
    read."""
    both: dict[OverrideTag, Override] = {
        "rate.required_return": OWNER("rate.required_return", 0.10, 1),
        "rate.terminal_growth": OWNER("rate.terminal_growth", 0.02, 2),
    }
    own = replace(policy, required_return=0.10, terminal_growth=0.02)
    usd = value_company(mature_growth_inputs(), deciles, policy, TODAY)
    assert local_policy(usd, policy) is policy
    usd_own = value_company(mature_growth_inputs(), deciles, policy, TODAY, both)
    assert local_policy(usd_own, policy) == own
    sek = value_company(fx_inputs(), deciles, policy, TODAY)
    assert local_policy(sek, policy) == in_currency(policy, SEK_DIFFERENTIAL)
    sek_own = value_company(fx_inputs(), deciles, policy, TODAY, both)
    assert local_policy(sek_own, policy) == in_currency(own, SEK_DIFFERENTIAL)
    for result in (usd, usd_own, sek, sek_own):
        assert local_policy(result, policy).required_return == required_return_of(result)
    refused = value_company(ars_refused_inputs(), deciles, policy, TODAY)
    assert refused.refusal == ABOVE_BOUND
    assert local_policy(refused, policy) is policy
