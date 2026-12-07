"""A company's own hurdle rate and terminal growth (spec 2026-12-05 valuation tab, 5.5;
``method.md`` 4.1 and 14.2).

The owner's override of ``rate.required_return`` or ``rate.terminal_growth`` gives one company its
own figure in place of the setting. ``route.value_company`` values the company on ``under_rates``,
the policy with each rate the overrides hold in the setting's place, before it restates the
policy into the reporting currency (``policy.in_currency``), so everything that reads r or g_T
follows. The figure is in US dollar terms, as the setting is, and a foreign filer's is restated
by its differential as the setting's is. The result keeps the policy's version and settings hash:
the policy under a company's rates is the same policy read for one company.

The pair must hold on the two figures in force, the terminal growth below the hurdle rate
(``pair_holds``), as the settings' rule asks of the two settings; else the company is refused
``RATES_PAIR``. ``setting_of`` gives the policy's own figure for a rate, the old value of a rate's
bridge line.

A result valued under a company's rate cites it as the JUDGMENT entry named by its tag, in place
of the RULE entry of the setting (``route_steps.judged_inputs``), and so carries its rates. Every
reader that rebuilds figures from a stored result takes them from the result, never from the
policy in force (the design's 5.5): ``policy_of`` gives the policy the result was valued under,
which ``route.reprice`` reads; ``local_policy`` that policy restated into the result's reporting
currency, the policy its route ran on, which the steps of the Valuation tab read
(``engine.steps``, ``engine.steps_revenue``); and ``required_return_of`` the hurdle rate its
route read, in its reporting currency, which what the price needs reads
(``engine.price_needs``).
"""

from dataclasses import replace
from typing import cast

from fairband.engine.overrides import RATE_RANGES, Overrides, OverrideTag
from fairband.engine.types import ValuationResult, rated
from fairband.policy import Policy, in_currency

RATES_PAIR = "the hurdle rate must be above the terminal growth"


def setting_of(policy: Policy, tag: OverrideTag) -> float:
    """The policy's own figure for a rate tag, in US dollar terms."""
    match tag:
        case "rate.required_return":
            return policy.required_return
        case "rate.terminal_growth":
            return policy.terminal_growth
    raise ValueError(f"{tag} is not a rate")


def under_rates(policy: Policy, overrides: Overrides) -> Policy:
    """``policy`` with each rate ``overrides`` holds in the setting's place; ``policy`` itself
    with neither. Every other field, the settings hash among them, stays."""
    if not any(tag in overrides for tag in RATE_RANGES):
        return policy
    return replace(
        policy,
        required_return=_in_force(policy, overrides, "rate.required_return"),
        terminal_growth=_in_force(policy, overrides, "rate.terminal_growth"),
    )


def pair_holds(policy: Policy, overrides: Overrides) -> bool:
    """Whether the terminal growth in force is below the hurdle rate in force."""
    in_force = under_rates(policy, overrides)
    return in_force.terminal_growth < in_force.required_return


def policy_of(result: ValuationResult, policy: Policy) -> Policy:
    """``policy`` with each rate ``result`` was valued under, its JUDGMENT entries named by the
    two tags, in the setting's place; ``policy`` itself for a result that holds neither."""
    own = _own_rates(result)
    if not own:
        return policy
    return replace(
        policy,
        required_return=own.get("rate.required_return", policy.required_return),
        terminal_growth=own.get("rate.terminal_growth", policy.terminal_growth),
    )


def local_policy(result: ValuationResult, policy: Policy) -> Policy:
    """The policy ``result``'s route ran on: the policy it was valued under (``policy_of``)
    restated into its reporting currency by its inflation differential where it carries a rate
    (``types.rated``), as ``route.value_company`` restates it; that policy itself on any other
    result."""
    differential = result.intermediates["inflation_differential"] if rated(result) else 0.0
    return in_currency(policy_of(result, policy), differential)


def required_return_of(result: ValuationResult) -> float | None:
    """The hurdle rate ``result``'s route read, in its reporting currency: its RULE entry
    ``required_return``, or its JUDGMENT entry ``rate.required_return`` restated by the
    result's inflation differential; ``None`` for a result that cites neither."""
    for tagged in result.inputs:
        if tagged.name == "required_return":
            return tagged.value
    own = _own_rates(result).get("rate.required_return")
    if own is None:
        return None
    differential = result.intermediates["inflation_differential"] if rated(result) else 0.0
    return _restated(own, differential)


def _in_force(policy: Policy, overrides: Overrides, tag: OverrideTag) -> float:
    """The rate ``tag`` in force: the override's figure, which the rules gave a number, else the
    setting."""
    found = overrides.get(tag)
    return setting_of(policy, tag) if found is None else cast(float, found.value)


def _own_rates(result: ValuationResult) -> dict[str, float]:
    """The rates ``result`` was valued under by its JUDGMENT entries, by tag, each in US dollar
    terms as the owner's override holds it; none for a result valued under the settings."""
    return {
        x.name: x.value
        for x in result.inputs
        if x.tag == "JUDGMENT" and x.name in RATE_RANGES and x.value is not None
    }


def _restated(rate: float, differential: float) -> float:
    """``rate`` restated into a currency whose inflation differential against USD is
    ``differential``, as ``policy.in_currency`` restates the setting; ``rate`` itself at 0."""
    return rate if differential == 0 else (1 + rate) * (1 + differential) - 1
