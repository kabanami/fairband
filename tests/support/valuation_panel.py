"""The formulas panel of the Valuation tab as its tests read it (spec 2026-12-05 valuation tab, 5.10
and 6.4; spec 2026-12-07 valuation tab part 2, 6): the page's formats, which build a test's
expected line from the answer's steps record as the tab writes a figure, and the readers of the
tree ``companyPage.valuationSteps`` returns (company.js, company_valuation.js and
company_valuation_steps.js run in node after the bundle and app.js, ``support.page``).

``panel`` and ``step`` load ``SCRIPTS`` unless given others, so a test can add a script after
them: a route's own words, or a stub route a test writes. ``read`` gives each step of a panel,
its title and its lines in order. ``tests/web/test_company_valuation_steps.py`` and the tests of
each route's words use them."""

import re
from pathlib import Path
from typing import Any

from support.page import STATIC, classed, elements, node, text

SCRIPTS = (
    STATIC / "company.js",
    STATIC / "company_valuation.js",
    STATIC / "company_valuation_steps.js",
)
Line = tuple[str, str]  # (label, words): the label "" for a step's sentence


# --------------------------------------------------------------------- the page's formats


def _sign(words: str, x: float) -> str:
    """A minus before ``words`` where ``x`` is below zero and the words are not zero."""
    return "−" + words if x < 0 and re.search("[1-9]", words) else words


def pct(x: float) -> str:
    return _sign(f"{abs(x) * 100:,.1f}%", x)


NBSP = " "  # between a currency's code and its digits, which never break apart


def money(x: float, code: str = "USD") -> str:
    mark = "$" if code == "USD" else code + NBSP
    return _sign(f"{mark}{abs(x):.2f}", x)


def total(x: float, code: str = "USD") -> str:
    """A total in millions as the tab writes one (company_valuation.js, figure), with no minus
    where it rounds to zero (company_valuation_steps.js, unsigned)."""
    m = x / 1e6
    mark = "$" if code == "USD" else code + NBSP
    places = 0 if m.is_integer() else 1
    return _sign(mark + f"{abs(m):,.{places}f}M", x)


def shares(x: float) -> str:
    m = x / 1e6
    return _sign(f"{abs(m):,.{0 if m.is_integer() else 1}f}M", x)


def dec2(x: float) -> str:
    return _sign(f"{abs(x):,.2f}", x)


# --------------------------------------------------------------------------------- reading


def panel(
    shown: dict[str, Any], year: int = 4, opened: bool = True, scripts: tuple[Path, ...] = SCRIPTS
) -> Any:
    """The formulas panel of ``shown`` with ``year`` picked and the table ``opened``, the page's
    ``scripts`` loaded after app.js."""
    return node(
        "companyPage.valuationSteps",
        [shown["steps"], year, opened, None, shown["inputs"]],
        *scripts,
    )


def classes(e: dict[str, Any]) -> list[str]:
    """The class list of ``e``, an element of a drawn tree."""
    return str(e["props"].get("className") or "").split()


def read(panel: Any) -> list[tuple[str, list[Line]]]:
    """Each step of ``panel``: its title and its lines in order, a sentence as ``("", words)``
    and a pair's line as ``(label, words)``."""
    found = []
    for step in classed(panel, "app-valuation__step"):
        [title] = classed(step, "app-valuation__steptitle")
        lines: list[Line] = []
        for e in elements(step):
            if "app-valuation__steptext" in classes(e):
                lines.append(("", text(e)))
            elif "app-valuation__line" in classes(e):
                [label] = classed(e, "app-valuation__linelabel")
                words = classed(e, "app-valuation__formula") + classed(e, "app-valuation__numbers")
                lines.append((text(label), text(words)))
        found.append((text(title), lines))
    return found


def step(
    shown: dict[str, Any], n: int, year: int = 4, scripts: tuple[Path, ...] = SCRIPTS
) -> list[Line]:
    """The lines of step ``n`` of ``shown``'s panel with ``year`` picked."""
    return read(panel(shown, year, scripts=scripts))[n - 1][1]
