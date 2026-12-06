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
"""

from dataclasses import replace
from typing import cast

from fairband.engine.overrides import RATE_RANGES, Overrides, OverrideTag
from fairband.policy import Policy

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
    rated = under_rates(policy, overrides)
    return rated.terminal_growth < rated.required_return


def _in_force(policy: Policy, overrides: Overrides, tag: OverrideTag) -> float:
    """The rate ``tag`` in force: the override's figure, which the rules gave a number, else the
    setting."""
    found = overrides.get(tag)
    return setting_of(policy, tag) if found is None else cast(float, found.value)
