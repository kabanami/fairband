"""The Valuation tab's formulas panel on the revenue-growth route, for High Growth and Young Growth,
on the Decline route and on the Start-up route (spec 2026-12-07 valuation tab part 2, 5.3 to 5.6
and 6): the ten steps from the revenue of year 1 to the value a share, the eleven steps from the
run-off's revenue to the going-concern value, the floor, the chance of distress and the value a
share, the eight steps of what a Start-up's price needs, or why it needs no revenue, and the table
of each route's years, which company_valuation_revenue.js registers in the frame of
company_valuation_steps.js. Read as the tree ``companyPage.valuationSteps`` returns
(the scripts run in node after the bundle and app.js, ``support.page``), and the picked year and a
trial driven through ``valuation.mjs``.

Each expected line is built from the answer's steps record with the page's formats
(``support.valuation_panel``), so a test reads the words exactly and the figures from the
record. The answers are ``support.valuation_answers_revenue``'s, each drawn on the engine's own
record of a made-up company; every company, figure and sentence is invented."""

import copy
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from support import valuation_answers as answers
from support import valuation_answers_revenue as revenue
from support.page import BUNDLE, NODE, STATIC, classed, elements, text
from support.valuation_panel import NBSP, classes, dec2, money, pct, shares, total
from support.valuation_panel import SCRIPTS as STEPS_SCRIPTS
from support.valuation_panel import panel as _panel_of
from support.valuation_panel import read as _read

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

SCRIPTS = (*STEPS_SCRIPTS, STATIC / "company_valuation_revenue.js")
DRIVER = Path(__file__).parent / "valuation.mjs"
TITLES = [
    "1. Revenue of year 1",
    "2. Revenue growth of each year",
    "3. Revenue of each year",
    "4. Operating margin of each year",
    "5. Operating profit and tax of each year",
    "6. Reinvestment of each year",
    "7. Free cash flow of each year, and its value today",
    "8. Value of the years after year 10",
    "9. Value of the business, and the owners’ part",
    "10. Value a share",
]
COLUMNS = [
    "Year",
    "Revenue growth",
    "Revenue",
    "Operating margin",
    "Operating profit",
    "Profit after tax",
    "Reinvestment",
    "Free cash flow",
    "Value today",
]
LOSSES = (
    "A year with a loss pays no tax. The loss is carried forward and comes off later profits "
    "before they are taxed."
)
TAX_WITH_LOSSES = "tax = (operating profit − losses carried forward) × tax rate"
AFTER_TAX = "profit after tax = operating profit − tax"
FADE = (
    "years 6 to 10: terminal growth + (growth held after year 3 − terminal growth) × (10 − year) "
    "÷ 5"
)
FALL = "Years 6 to 10 fall in equal steps to the terminal growth in year 10."
NEXT_YEAR = "years 1 to 9: (revenue of the next year − revenue) ÷ sales to capital"
YEAR_10 = (
    "year 10: profit after tax of year 10 at the full tax rate × terminal growth ÷ terminal return"
)
NOT_ABOVE_ZERO = "The value is not above zero, so Fairband gives no value for this company."
RAMP = (
    "The loss of the last twelve months is larger than the revenue. So the operating profit moves "
    "in money, in a straight line from "
)
SHARE = "owners’ part ÷ (diluted shares + committed shares) + value outside the business"


# --------------------------------------------------------------------------------- reading


def _panel(shown: dict[str, Any], year: int = 4, opened: bool = True) -> Any:
    return _panel_of(shown, year, opened, scripts=SCRIPTS)


def _steps(shown: dict[str, Any], year: int = 4) -> list[tuple[str, list[tuple[str, str]]]]:
    return _read(_panel(shown, year))


def _step(shown: dict[str, Any], n: int, year: int = 4) -> list[tuple[str, str]]:
    return _steps(shown, year)[n - 1][1]


def _year(shown: dict[str, Any], year: int) -> dict[str, Any]:
    found: dict[str, Any] = shown["steps"]["years"][year - 1]
    return found


def _is_said(e: dict[str, Any]) -> bool:
    """Whether ``e``, an element of the panel's list, is a sentence of its own, not a step."""
    return "app-valuation__steptext" in classes(e)


def _listed(panel: Any) -> list[str]:
    """The panel's list in order: each sentence of its own, outside a step, as its words, and each
    step as its title."""
    [listed] = classed(panel, "app-valuation__list")
    found = []
    for e in listed["props"]["children"]:
        if not e:
            continue
        if _is_said(e):
            found.append(text(e))
        else:
            [title] = classed(e, "app-valuation__steptitle")
            found.append(text(title))
    return found


def _par(words: str) -> str:
    """A figure as a line writes it after an operator: in brackets where it starts with a minus."""
    return f"({words})" if words.startswith("−") else words


def _x(x: float) -> str:
    """A sales to capital in a numbers line: two decimals and its x."""
    return dec2(x) + "x"


def _with(shown: dict[str, Any], **changes: Any) -> dict[str, Any]:
    """A copy of ``shown`` with ``changes`` to its steps record."""
    changed = copy.deepcopy(shown)
    changed["steps"].update(changes)
    return changed


# ------------------------------------------------------------------------ the answers' records


# the refusal of each route on revenue with a list of steps: of a value not above zero on the two
# that value, and of every Start-up row
REFUSALS = {
    "revenue-growth": "value not positive under the reinvestment charge",
    "decline": "value not positive in the run-off",
    "start-up": "Start-up: no value by design",
}


# the runway of each answer under the owner's settings of the years; every other answer's is 10
RUNWAYS = {"FOUR_YEARS": 4, "ONE_YEAR_RUN_OFF": 5}


def test_the_answers_are_the_engine_s_records() -> None:
    """Each answer carries its record as the server writes it: the route and its years in a list,
    one a year of its runway, ten but under the owner's settings of the years (``RUNWAYS``), or
    none on a Start-up whose price needs no revenue; the reviewed value the record's where it is
    valued, else none with the route's refusal, which a Start-up's always is."""
    for name, shown in ((name, getattr(revenue, name)) for name in NAMES):
        s = shown["steps"]
        assert s["route"] in REFUSALS
        assert isinstance(s["years"], list) and s["runway"] == RUNWAYS.get(name, 10)
        if s["route"] == "start-up":
            assert len(s["years"]) == (10 if s["needs"] == "revenue" else 0)
            assert "valued" not in s and shown["value"]["reviewed"] is None
            assert shown["value"]["refusal"] == REFUSALS["start-up"]
            continue
        assert len(s["years"]) == s["runway"]
        if s["valued"]:
            assert shown["value"]["reviewed"] == s["value"] > 0
        else:
            assert shown["value"]["reviewed"] is None and s["value"] <= 0
            assert shown["value"]["refusal"] == REFUSALS[s["route"]]
    for shown in (revenue.IN_SEK, revenue.DECLINE_IN_SEK, revenue.START_UP_IN_SEK):
        assert shown["steps"]["currency"] == "SEK"
    assert [
        shown["steps"]["route"]
        for shown in (revenue.HIGH_GROWTH, revenue.DECLINE, revenue.START_UP)
    ] == ["revenue-growth", "decline", "start-up"]
    needs = {
        name: getattr(revenue, name)["steps"]["needs"]
        for name in ("START_UP", "NET_CASH_COVERS", "NO_PEERS_NET_CASH", "WORTH_IT", "NO_PEERS")
    }
    assert needs == {
        "START_UP": "revenue",
        "NET_CASH_COVERS": "net-cash",
        "NO_PEERS_NET_CASH": "net-cash",
        "WORTH_IT": "nothing",
        "NO_PEERS": "unknown",
    }


# ----------------------------------------------------------------------- the ten steps, whole


def test_the_ten_steps_with_year_4_picked() -> None:
    """HIGH_GROWTH, no moat, its growth held at Fairband's cap, losses in years 1 to 3: the ten
    titles in order, every line of every step with year 4's figures from the record, each result
    in its own element, and the last step's result the Value panel's headline figure."""
    shown = revenue.HIGH_GROWTH
    s = shown["steps"]
    y3, y4, y5, y10 = (_year(shown, n) for n in (3, 4, 5, 10))
    tax, r, g, tr = s["taxRate"], s["hurdleRate"], s["terminalGrowth"], s["terminalReturn"]
    assert s["moat"] == "None" and s["holdSource"] == "cap" and y4["lossUsed"] > 0
    assert y4["fcff"] < 0 and s["minority"] == 0 and s["committedShares"] == 0
    expected = [
        (
            "1. Revenue of year 1",
            [
                ("", "Year 1 is the next twelve months."),
                ("Formula", "NTM revenue"),
                ("Numbers", f"{total(s['ntmRevenue'])}, the NTM revenue in the inputs"),
                (
                    "Formula",
                    "growth of year 1 = NTM revenue ÷ revenue of the last twelve months − 1",
                ),
                (
                    "Numbers",
                    f"{total(s['ntmRevenue'])} ÷ {total(s['revenue0'])} − 1 = "
                    + pct(_year(shown, 1)["growth"]),
                ),
            ],
        ),
        (
            "2. Revenue growth of each year",
            [
                (
                    "",
                    (
                        "Years 2 and 3 take the analysts’ growth. Years 4 and 5 grow at the growth "
                        f"held after year 3, which Fairband caps at {pct(s['cap'])} for a company of "
                        f"this size: the growth of year 3 is {pct(y3['growth'])}. {FALL}"
                    ),
                ),
                ("Formula", FADE),
                ("Year 4", f"{pct(y4['growth'])}, the growth held after year 3 in the inputs"),
            ],
        ),
        (
            "3. Revenue of each year",
            [
                ("Formula", "revenue of the year before × (1 + revenue growth)"),
                (
                    "Year 4",
                    f"{total(y3['revenue'])} × (1 + {pct(y4['growth'])}) = {total(y4['revenue'])}",
                ),
            ],
        ),
        (
            "4. Operating margin of each year",
            [
                (
                    "",
                    (
                        "The margin moves in a straight line from the margin of the last twelve "
                        f"months, {pct(s['marginStart'])}, to the target margin in year 10."
                    ),
                ),
                ("Formula", "trailing margin + (target margin − trailing margin) × year ÷ 10"),
                (
                    "Year 4",
                    (
                        f"{pct(s['marginStart'])} + ({pct(s['targetMargin'])} − "
                        f"{_par(pct(s['marginStart']))}) × 4 ÷ 10 = {pct(y4['margin'])}"
                    ),
                ),
            ],
        ),
        (
            "5. Operating profit and tax of each year",
            [
                ("Formula", "operating profit = revenue × operating margin"),
                (
                    "Year 4",
                    f"{total(y4['revenue'])} × {pct(y4['margin'])} = {total(y4['ebit'])}",
                ),
                ("", LOSSES),
                ("Formula", TAX_WITH_LOSSES),
                (
                    "Year 4",
                    f"({total(y4['ebit'])} − {total(y4['lossUsed'])}) × {pct(tax)} = "
                    + total(y4["tax"]),
                ),
                ("Formula", AFTER_TAX),
                ("Year 4", f"{total(y4['ebit'])} − {total(y4['tax'])} = {total(y4['nopat'])}"),
            ],
        ),
        (
            "6. Reinvestment of each year",
            [
                (
                    "",
                    (
                        "The company pays for the revenue the next year adds, at the sales to capital "
                        f"in the inputs: {dec2(s['salesToCapital'])} of revenue for each 1 of new "
                        "capital. Year 10 pays for the terminal growth at the terminal return."
                    ),
                ),
                ("", f"With no moat the terminal return is the hurdle rate, {pct(tr)}."),
                ("Formula", NEXT_YEAR),
                (
                    "Year 4",
                    (
                        f"({total(y5['revenue'])} − {total(y4['revenue'])}) ÷ "
                        f"{_x(s['salesToCapital'])} = {total(y4['reinvestment'])}"
                    ),
                ),
                ("Formula", YEAR_10),
                (
                    "Year 10",
                    f"{total(s['terminalNopat'])} × {pct(g)} ÷ {pct(tr)} = "
                    + total(y10["reinvestment"]),
                ),
            ],
        ),
        (
            "7. Free cash flow of each year, and its value today",
            [
                ("Formula", "free cash flow = profit after tax − reinvestment"),
                (
                    "Year 4",
                    f"{total(y4['nopat'])} − {total(y4['reinvestment'])} = {total(y4['fcff'])}",
                ),
                ("", "Year 4 spends more than it earns. The value counts the shortfall."),
                ("Formula", "value today = free cash flow ÷ (1 + hurdle rate) ^ year"),
                (
                    "Year 4",
                    f"({total(y4['fcff'])}) ÷ (1 + {pct(r)}) ^ 4 = {total(y4['valueToday'])}",
                ),
            ],
        ),
        (
            "8. Value of the years after year 10",
            [
                (
                    "Formula",
                    (
                        "profit after tax of year 10 at the full tax rate × (1 + terminal growth) × "
                        "(1 − terminal growth ÷ terminal return) ÷ (hurdle rate − terminal growth)"
                    ),
                ),
                (
                    "Numbers",
                    (
                        f"{total(s['terminalNopat'])} × (1 + {pct(g)}) × (1 − {pct(g)} ÷ {pct(tr)}) ÷ "
                        f"({pct(r)} − {pct(g)}) = {total(s['terminalValue'])}"
                    ),
                ),
                ("Formula", "value today = that value ÷ (1 + hurdle rate) ^ 10"),
                (
                    "Numbers",
                    f"{total(s['terminalValue'])} ÷ (1 + {pct(r)}) ^ 10 = "
                    + total(s["terminalToday"]),
                ),
            ],
        ),
        (
            "9. Value of the business, and the owners’ part",
            [
                (
                    "Formula",
                    (
                        "value of the business = value today of the 10 years + value today after "
                        "year 10"
                    ),
                ),
                (
                    "Numbers",
                    f"{total(s['yearsToday'])} + {total(s['terminalToday'])} = "
                    + total(s["firmValue"]),
                ),
                (
                    "Formula",
                    "owners’ part = value of the business − debt − minority interest + cash",
                ),
                (
                    "Numbers",
                    f"{total(s['firmValue'])} − {total(s['debt'])} − $0M + {total(s['cash'])} = "
                    + total(s["equity"]),
                ),
            ],
        ),
        (
            "10. Value a share",
            [
                ("Formula", SHARE),
                (
                    "Numbers",
                    f"{total(s['equity'])} ÷ ({shares(s['dilutedShares'])} + 0M) + $0.00 = "
                    + money(s["valueInCurrency"]),
                ),
            ],
        ),
    ]
    panel = _panel(shown)
    assert _read(panel) == expected
    assert [title for title, _ in expected] == TITLES
    [section] = [e for e in elements(panel) if e.get("type") == "section"]
    assert classes(section) == ["app-company__panel", "app-valuation__formulas"]
    [title] = classed(panel, "app-company__paneltitle")
    assert text(title) == "How the value is calculated"
    # each result in its own element, which the styles set in ink at weight 600; the last step's
    # the Value panel's headline figure
    results = [text(b) for b in elements(panel) if b.get("type") == "b"]
    assert results[0] == pct(_year(shown, 1)["growth"])
    assert results[-1] == money(shown["value"]["reviewed"])
    for line in classed(panel, "app-valuation__numbers"):
        [result] = [b for b in elements(line) if b.get("type") == "b"] or [None]
        assert result is None or text(line).endswith(" = " + text(result))


def test_year_1_and_year_10() -> None:
    """Year 1's growth and revenue are step 1's; with year 10 picked, step 6 has no line of the
    years before it and one year line, year 10's."""
    shown = revenue.HIGH_GROWTH
    y1 = _year(shown, 1)
    first = _steps(shown, 1)
    assert first[1][1][-1] == ("Year 1", f"{pct(y1['growth'])}, from step 1")
    assert first[2][1][-1] == ("Year 1", f"{total(y1['revenue'])}, from step 1")
    six = _step(shown, 6, 10)
    assert [label for label, _ in six] == ["", "", "Formula", "Formula", "Year 10"]
    assert six[2] == ("Formula", NEXT_YEAR) and six[3] == ("Formula", YEAR_10)


def test_the_table_of_the_ten_years() -> None:
    """The table: the nine heads, a row a year with the record's figures, the picked year's row
    marked, the row after year 10, its terminal value under Free cash flow and its value today
    under Value today, and the total, the value of the business. Closed: no table and the link
    "Show the years"."""
    shown = revenue.HIGH_GROWTH
    s = shown["steps"]
    panel = _panel(shown)
    [scroll] = classed(panel, "app-valuation__scroll")
    [table] = classed(scroll, "app-valuation__years")
    assert [text(e) for e in elements(table) if e.get("type") == "th"] == COLUMNS
    rows = classed(table, "is-year")
    assert len(rows) == 10
    for row, y in zip(rows, s["years"], strict=True):
        assert [text(e) for e in elements(row) if e.get("type") == "td"] == [
            str(y["year"]),
            pct(y["growth"]),
            total(y["revenue"]),
            pct(y["margin"]),
            total(y["ebit"]),
            total(y["nopat"]),
            total(y["reinvestment"]),
            total(y["fcff"]),
            total(y["valueToday"]),
        ]
    assert [text(row["props"]["children"][0]) for row in classed(table, "is-picked")] == ["4"]
    [after] = classed(table, "is-terminal")
    cells = [e for e in elements(after) if e.get("type") == "td"]
    assert [text(e) for e in cells] == [
        "After year 10",
        total(s["terminalValue"]),
        total(s["terminalToday"]),
    ]
    assert cells[0]["props"]["colSpan"] == 7
    [summed] = classed(table, "is-sum")
    cells = [e for e in elements(summed) if e.get("type") == "td"]
    assert [text(e) for e in cells] == ["Value of the business", total(s["firmValue"])]
    assert cells[0]["props"]["colSpan"] == 8
    closed = _panel(shown, opened=False)
    assert classed(closed, "app-valuation__years") == []
    [link] = classed(closed, "app-valuation__toggle")
    assert text(link) == "Show the years" and link["props"]["aria-expanded"] == "false"
    assert len(classed(closed, "app-valuation__step")) == 10


# ---------------------------------------------------------------------- step 2, the sentence


def _sentence(shown: dict[str, Any]) -> str:
    [(_label, words)] = [line for line in _step(shown, 2) if line[0] == ""]
    return words


def _capped(shown: dict[str, Any]) -> str:
    s = shown["steps"]
    return (
        f"Years 4 and 5 grow at the growth held after year 3, which Fairband caps at "
        f"{pct(s['cap'])} for a company of this size: the growth of year 3 is "
        f"{pct(_year(shown, 3)['growth'])}."
    )


def test_step_2_with_both_years_the_analysts() -> None:
    shown = revenue.HIGH_GROWTH
    assert _sentence(shown) == f"Years 2 and 3 take the analysts’ growth. {_capped(shown)} {FALL}"


def test_step_2_with_year_3_held() -> None:
    shown = revenue.HELD_3
    assert [y["growthSource"] for y in shown["steps"]["years"][1:3]] == ["analysts", "held"]
    assert _sentence(shown) == (
        "Year 2 takes the analysts’ growth. The analysts give no growth for year 3, which holds "
        f"the growth of the year before. {_capped(shown)} {FALL}"
    )


def test_step_2_with_year_2_held_and_year_3_the_analysts() -> None:
    """The engine gives this case under an override alone: the record's year 3 is set to the
    analysts' here."""
    shown = copy.deepcopy(revenue.HELD_BOTH)
    shown["steps"]["years"][2]["growthSource"] = "analysts"
    assert _sentence(shown) == (
        "Year 3 takes the analysts’ growth. The analysts give no growth for year 2, which holds "
        f"the growth of the year before. {_capped(shown)} {FALL}"
    )


def test_step_2_with_both_years_held() -> None:
    shown = revenue.HELD_BOTH
    assert _sentence(shown) == (
        "The analysts give no growth for years 2 and 3, which hold the growth of year 1. "
        f"{_capped(shown)} {FALL}"
    )


def test_step_2_held_at_year_3_s_growth_and_rising() -> None:
    """FALLING: year 3 falls, its growth held after year 3, below the terminal growth."""
    shown = revenue.FALLING
    s = shown["steps"]
    assert s["holdSource"] == "year-3" and s["heldRate"] < s["terminalGrowth"]
    assert _sentence(shown) == (
        "Years 2 and 3 take the analysts’ growth. Years 4 and 5 grow at the growth held after "
        "year 3, which is the growth of year 3. Years 6 to 10 rise in equal steps to the "
        "terminal growth in year 10."
    )


def test_step_2_held_at_the_input() -> None:
    shown = revenue.HOLD_INPUT
    assert shown["steps"]["holdSource"] == "input"
    assert _sentence(shown) == (
        "Years 2 and 3 take the analysts’ growth. Years 4 and 5 grow at the growth held after "
        f"year 3. {FALL}"
    )


def test_step_2_held_at_the_terminal_growth() -> None:
    shown = revenue.HOLD_AT_TERMINAL
    s = shown["steps"]
    assert s["heldRate"] == s["terminalGrowth"]
    assert _sentence(shown) == (
        "Years 2 and 3 take the analysts’ growth. Years 4 and 5 grow at the growth held after "
        "year 3. Years 6 to 10 grow at the terminal growth."
    )


# ------------------------------------------------- step 2 under the owner's settings of the years


def _formula_reads(shown: dict[str, Any]) -> str:
    """The sentence on where the growth held after year 3 comes from at Fairband's cap, which the
    fade's formula reads where no year holds it."""
    s = shown["steps"]
    return (
        f"The formula below reads the growth held after year 3, which Fairband caps at "
        f"{pct(s['cap'])} for a company of this size: the growth of year 3 is "
        f"{pct(_year(shown, 3)['growth'])}."
    )


def test_step_2_with_three_high_growth_years_held_at_the_cap() -> None:
    """THREE_YEARS, 3 high-growth years and 7 fade years: no year holds the growth, so after the
    fade's sentence one more says where the growth the formula reads comes from, Fairband's cap;
    the formula over the seven years and year 4's line, the fade's first."""
    shown = revenue.THREE_YEARS
    s = shown["steps"]
    assert (s["holdYears"], s["fadeYears"], s["holdSource"]) == (3, 7, "cap")
    g = pct(s["terminalGrowth"])
    assert _step(shown, 2) == [
        (
            "",
            (
                "Years 2 and 3 take the analysts’ growth. Years 4 to 10 fall in equal steps to the "
                f"terminal growth in year 10. {_formula_reads(shown)}"
            ),
        ),
        (
            "Formula",
            (
                "years 4 to 10: terminal growth + (growth held after year 3 − terminal growth) × "
                "(10 − year) ÷ 7"
            ),
        ),
        (
            "Year 4",
            f"{g} + ({pct(s['heldRate'])} − {g}) × (10 − 4) ÷ 7 = {pct(_year(shown, 4)['growth'])}",
        ),
    ]


def test_step_2_with_three_high_growth_years_held_at_year_3_s_growth() -> None:
    """THREE_YEARS_FALLING: the growth the formula reads is year 3's, below the terminal growth."""
    shown = revenue.THREE_YEARS_FALLING
    assert shown["steps"]["holdSource"] == "year-3"
    assert _sentence(shown) == (
        "Years 2 and 3 take the analysts’ growth. Years 4 to 10 rise in equal steps to the "
        "terminal growth in year 10. The formula below reads the growth held after year 3, which "
        "is the growth of year 3."
    )


def test_step_2_with_three_high_growth_years_held_at_the_input() -> None:
    """THREE_YEARS_INPUT: the owner's growth held after year 3, which the inputs show, so no
    sentence is added."""
    shown = revenue.THREE_YEARS_INPUT
    assert shown["steps"]["holdSource"] == "input"
    assert _sentence(shown) == (
        "Years 2 and 3 take the analysts’ growth. Years 4 to 10 fall in equal steps to the "
        "terminal growth in year 10."
    )


def test_step_2_with_one_fade_year() -> None:
    """ONE_FADE_YEAR, 9 high-growth years and 1 fade year, and FOUR_YEARS, 3 and 1: the one year
    grows at the terminal growth, whatever the growth held, above it, below it or equal to it as
    the test sets it, and its line multiplies out to the terminal growth exactly."""
    nine = revenue.ONE_FADE_YEAR
    s = nine["steps"]
    assert (s["holdYears"], s["fadeYears"], s["runway"]) == (9, 1, 10)
    g = pct(s["terminalGrowth"])
    held = (
        "Years 4 to 9 grow at the growth held after year 3, which Fairband caps at "
        f"{pct(s['cap'])} for a company of this size: the growth of year 3 is "
        f"{pct(_year(nine, 3)['growth'])}."
    )
    assert _step(nine, 2, 10) == [
        (
            "",
            f"Years 2 and 3 take the analysts’ growth. {held} Year 10 grows at the terminal growth.",
        ),
        (
            "Formula",
            (
                "year 10: terminal growth + (growth held after year 3 − terminal growth) × "
                "(10 − year) ÷ 1"
            ),
        ),
        ("Year 10", f"{g} + ({pct(s['heldRate'])} − {g}) × (10 − 10) ÷ 1 = {g}"),
    ]
    assert _year(nine, 10)["growth"] == s["terminalGrowth"]
    for rate in (s["terminalGrowth"] - 0.01, s["terminalGrowth"]):
        assert _sentence(_with(nine, heldRate=rate)).endswith(
            " Year 10 grows at the terminal growth."
        )
    four = revenue.FOUR_YEARS
    s = four["steps"]
    assert (s["holdYears"], s["fadeYears"], s["runway"]) == (3, 1, 4)
    g = pct(s["terminalGrowth"])
    assert _step(four, 2) == [
        (
            "",
            (
                "Years 2 and 3 take the analysts’ growth. Year 4 grows at the terminal growth. "
                f"{_formula_reads(four)}"
            ),
        ),
        (
            "Formula",
            "year 4: terminal growth + (growth held after year 3 − terminal growth) × (4 − year) ÷ 1",
        ),
        ("Year 4", f"{g} + ({pct(s['heldRate'])} − {g}) × (4 − 4) ÷ 1 = {g}"),
    ]
    assert _year(four, 4)["growth"] == s["terminalGrowth"]


# ------------------------------------------------------------------- step 2, the year's line


def test_step_2_s_year_line_of_each_source() -> None:
    """Year 2 the analysts'; year 3 held, the growth of year 2; year 5 the growth held after year
    3; year 7 on the fade, its arithmetic; and the source of each year of the record. Year 1's
    line, step 1's, is test_year_1_and_year_10's."""
    shown = revenue.HIGH_GROWTH
    s = shown["steps"]
    y2, y7 = _year(shown, 2), _year(shown, 7)
    assert _step(shown, 2, 2)[-1] == (
        "Year 2",
        f"{pct(y2['growth'])}, the revenue growth of year 2 in the inputs",
    )
    held = _year(revenue.HELD_3, 3)
    assert _step(revenue.HELD_3, 2, 3)[-1] == (
        "Year 3",
        f"{pct(held['growth'])}, the growth of year 2: the analysts give no growth for year 3",
    )
    assert _step(shown, 2, 5)[-1] == (
        "Year 5",
        f"{pct(_year(shown, 5)['growth'])}, the growth held after year 3 in the inputs",
    )
    g = pct(s["terminalGrowth"])
    assert _step(shown, 2, 7)[-1] == (
        "Year 7",
        f"{g} + ({pct(s['heldRate'])} − {g}) × (10 − 7) ÷ 5 = {pct(y7['growth'])}",
    )
    assert [y["growthSource"] for y in s["years"]] == ["first", "analysts", "analysts"] + [
        "hold"
    ] * 2 + ["fade"] * 5


def test_step_2_s_fade_from_a_negative_growth() -> None:
    """FALLING's growth held after year 3 is −6.25%, which the page rounds half away from zero;
    Python's format rounds an exact half to even, so the test writes the figure itself."""
    shown = revenue.FALLING
    s = shown["steps"]
    g = pct(s["terminalGrowth"])
    assert s["heldRate"] == -0.0625
    assert _step(shown, 2, 8)[-1] == (
        "Year 8",
        f"{g} + (−6.3% − {g}) × (10 − 8) ÷ 5 = {pct(_year(shown, 8)['growth'])}",
    )


# ----------------------------------------------------------------------------- step 5, tax


def test_the_tax_lines_with_losses() -> None:
    """DEEP_LOSS: a loss year pays no tax; a later year's tax is on its operating profit less the
    loss it uses, the record's figure."""
    shown = revenue.DEEP_LOSS
    tax = pct(shown["steps"]["taxRate"])
    y2, y8 = _year(shown, 2), _year(shown, 8)
    assert y2["ebit"] < 0 and y8["ebit"] > 0 and y8["lossUsed"] > 0
    assert _step(shown, 5, 2)[2:] == [
        ("", LOSSES),
        ("Formula", TAX_WITH_LOSSES),
        ("Year 2", f"{total(y2['tax'])}: year 2 makes a loss"),
        ("Formula", AFTER_TAX),
        ("Year 2", f"{total(y2['ebit'])} − {total(y2['tax'])} = {total(y2['nopat'])}"),
    ]
    assert _step(shown, 5, 8)[4] == (
        "Year 8",
        f"({total(y8['ebit'])} − {total(y8['lossUsed'])}) × {tax} = {total(y8['tax'])}",
    )


def test_the_tax_lines_with_no_loss() -> None:
    """A record with no loss year: no sentence on losses and the plain formula."""
    shown = copy.deepcopy(revenue.HIGH_GROWTH)
    rate = shown["steps"]["taxRate"]
    for y in shown["steps"]["years"]:
        y["ebit"] = abs(y["ebit"])
    y4 = _year(shown, 4)
    y4.update(lossUsed=0.0, tax=y4["ebit"] * rate, nopat=y4["ebit"] * (1 - rate))
    tax = pct(rate)
    assert _step(shown, 5)[2:4] == [
        ("Formula", "tax = operating profit × tax rate"),
        ("Year 4", f"{total(y4['ebit'])} × {tax} = {total(y4['tax'])}"),
    ]


def test_the_sentence_on_year_10_s_tax() -> None:
    """DEEP_LOSS's year 10 still uses a loss, so the years after it read the full tax rate;
    NO_PROFIT's year 10 has no operating profit, so it pays no tax."""
    shown = revenue.DEEP_LOSS
    s = shown["steps"]
    y10 = _year(shown, 10)
    assert y10["lossUsed"] > 0
    assert _step(shown, 8)[0] == (
        "",
        (
            "Losses carried forward still lower the tax of year 10. The years after it pay the full "
            f"tax rate: {total(y10['ebit'])} × (1 − {pct(s['taxRate'])}) = "
            f"{total(s['terminalNopat'])}."
        ),
    )
    none = revenue.NO_PROFIT
    assert _year(none, 10)["ebit"] < 0
    eight = _step(none, 8)
    assert eight[0] == (
        "",
        f"Year 10 makes no profit, so it pays no tax: {total(none['steps']['terminalNopat'])}.",
    )
    assert eight[2][1].startswith(f"({total(none['steps']['terminalNopat'])}) × (1 + ")
    assert _step(revenue.HIGH_GROWTH, 8)[0][0] == "Formula"


# --------------------------------------------------------------------- step 6, reinvestment


def test_a_year_before_a_fall_reinvests_nothing() -> None:
    shown = revenue.FALLING
    y4, y5 = _year(shown, 4), _year(shown, 5)
    assert y5["revenue"] <= y4["revenue"] and y4["reinvestment"] == 0
    assert _step(shown, 6)[3] == ("Year 4", "$0M: the revenue of year 5 is not higher")


def test_the_terminal_return_on_a_wide_moat() -> None:
    """GROWTH_WIDE: the return on new capital at the target margin, then the Wide moat's rule;
    no moat and a Narrow moat, the hurdle rate in one sentence."""
    shown = revenue.GROWTH_WIDE
    s = shown["steps"]
    r = pct(s["hurdleRate"])
    assert s["moat"] == "Wide"
    assert _step(shown, 6)[1:5] == [
        (
            "Formula",
            (
                "return on new capital at the target margin = target margin × (1 − tax rate) × sales "
                "to capital"
            ),
        ),
        (
            "Numbers",
            (
                f"{pct(s['targetMargin'])} × (1 − {pct(s['taxRate'])}) × {_x(s['salesToCapital'])} "
                f"= {pct(s['returnOnNewCapital'])}"
            ),
        ),
        (
            "Formula",
            (
                "terminal return, Wide moat = that return, at least the hurdle rate, at most the "
                "hurdle rate + 4 points"
            ),
        ),
        (
            "Numbers",
            (
                f"{pct(s['returnOnNewCapital'])}, at least {r}, at most {r} + "
                f"{pct(s['wideSpread'])} = {pct(s['terminalReturn'])}"
            ),
        ),
    ]
    tr = pct(revenue.HIGH_GROWTH["steps"]["terminalReturn"])
    assert _step(revenue.HIGH_GROWTH, 6)[1] == (
        "",
        f"With no moat the terminal return is the hurdle rate, {tr}.",
    )
    narrow = _with(revenue.HIGH_GROWTH, moat="Narrow")
    assert _step(narrow, 6)[1] == (
        "",
        f"On a Narrow moat the terminal return is the hurdle rate, {tr}.",
    )


# ---------------------------------------------------------------- step 4, the convergence year


def test_a_convergence_year_before_and_after_the_last_year() -> None:
    """MARGIN_AT_5: the margin reaches the target in year 5 and later years keep it, so year 7
    reads the line at year 5. DOLLAR_RAMP_AT_5: the ramp's second formula and a later year's
    numbers after it. DOLLAR_RAMP_AT_12: the revenue of year 10, the last year, and "÷ 12"."""
    shown = revenue.MARGIN_AT_5
    s = shown["steps"]
    start, target = pct(s["marginStart"]), pct(s["targetMargin"])
    four = _step(shown, 4)
    assert four[0] == (
        "",
        (
            "The margin moves in a straight line from the margin of the last twelve months, "
            f"{start}, to the target margin in year 5. Later years keep the target margin."
        ),
    )
    assert four[1] == ("Formula", "trailing margin + (target margin − trailing margin) × year ÷ 5")
    assert four[2] == (
        "Year 4",
        f"{start} + ({target} − {_par(start)}) × 4 ÷ 5 = {pct(_year(shown, 4)['margin'])}",
    )
    assert _step(shown, 4, 7)[2] == (
        "Year 7",
        f"{start} + ({target} − {_par(start)}) × 5 ÷ 5 = {target}",
    )

    ramp = revenue.DOLLAR_RAMP_AT_5
    s = ramp["steps"]
    start, target = total(s["operatingIncome0"]), pct(s["targetMargin"])
    end = total(_year(ramp, 5)["revenue"])
    y4, y7 = _year(ramp, 4), _year(ramp, 7)
    at_4 = _step(ramp, 4)
    assert at_4[:4] == [
        ("", f"{RAMP}{start} to the target margin’s share of the revenue of year 5."),
        (
            "Formula",
            (
                "operating profit = trailing operating profit + (target margin × revenue of year 5 − "
                "trailing operating profit) × year ÷ 5"
            ),
        ),
        ("Year 4", f"{start} + ({target} × {end} − ({start})) × 4 ÷ 5 = {total(y4['ebit'])}"),
        ("Formula", "years 6 to 10: target margin × revenue"),
    ]
    at_7 = _step(ramp, 4, 7)
    assert at_7[2:4] == [
        ("Formula", "years 6 to 10: target margin × revenue"),
        ("Year 7", f"{target} × {total(y7['revenue'])} = {total(y7['ebit'])}"),
    ]
    assert at_7[4:] == [
        ("Formula", "operating margin = operating profit ÷ revenue"),
        ("Year 7", f"{total(y7['ebit'])} ÷ {total(y7['revenue'])} = {pct(y7['margin'])}"),
    ]

    late = revenue.DOLLAR_RAMP_AT_12
    s = late["steps"]
    assert (s["convergenceYear"], s["rampYear"]) == (12, 10)
    start = total(s["operatingIncome0"])
    end = total(_year(late, 10)["revenue"])
    four = _step(late, 4)
    assert four[0][1].endswith("the target margin’s share of the revenue of year 10.")
    assert four[1][1].endswith("× revenue of year 10 − trailing operating profit) × year ÷ 12")
    assert four[2] == (
        "Year 4",
        f"{start} + ({pct(s['targetMargin'])} × {end} − ({start})) × 4 ÷ 12 = "
        + total(_year(late, 4)["ebit"]),
    )
    assert [label for label, _ in four] == ["", "Formula", "Year 4", "Formula", "Year 4"]


# ---------------------------------------------------------- the dollar ramp, a refused value


def test_the_dollar_ramp_s_two_steps() -> None:
    """DOLLAR_RAMP: step 4 the operating profit in money and the margin it gives, step 5 the tax
    alone; year 4 is a loss year."""
    shown = revenue.DOLLAR_RAMP
    s = shown["steps"]
    assert s["ramp"] == "dollars" and s["convergenceYear"] == s["rampYear"] == 10
    y4 = _year(shown, 4)
    start = total(s["operatingIncome0"])
    titles = [title for title, _ in _steps(shown)]
    assert titles[3:5] == ["4. Operating profit and margin of each year", "5. Tax of each year"]
    assert titles[:3] + titles[5:] == TITLES[:3] + TITLES[5:]
    assert _step(shown, 4) == [
        ("", f"{RAMP}{start} to the target margin’s share of the revenue of year 10."),
        (
            "Formula",
            (
                "operating profit = trailing operating profit + (target margin × revenue of year 10 − "
                "trailing operating profit) × year ÷ 10"
            ),
        ),
        (
            "Year 4",
            (
                f"{start} + ({pct(s['targetMargin'])} × {total(_year(shown, 10)['revenue'])} − "
                f"({start})) × 4 ÷ 10 = {total(y4['ebit'])}"
            ),
        ),
        ("Formula", "operating margin = operating profit ÷ revenue"),
        ("Year 4", f"({total(y4['ebit'])}) ÷ {total(y4['revenue'])} = {pct(y4['margin'])}"),
    ]
    assert _step(shown, 5) == [
        ("", LOSSES),
        ("Formula", TAX_WITH_LOSSES),
        ("Year 4", "$0M: year 4 makes a loss"),
        ("Formula", AFTER_TAX),
        ("Year 4", f"{total(y4['ebit'])} − {total(y4['tax'])} = {total(y4['nopat'])}"),
    ]


def test_a_refused_value_shows_its_steps_and_one_sentence() -> None:
    """DOLLAR_RAMP, refused: the ten steps stand, the owners' part below zero in brackets before
    ÷, and one sentence after the last line."""
    shown = revenue.DOLLAR_RAMP
    s = shown["steps"]
    assert not s["valued"] and s["equity"] < 0 and shown["value"]["reviewed"] is None
    steps = _steps(shown)
    assert len(steps) == 10
    assert steps[8][1][-1] == (
        "Numbers",
        f"{total(s['firmValue'])} − {total(s['debt'])} − $0M + {total(s['cash'])} = "
        + total(s["equity"]),
    )
    assert steps[9][1] == [
        ("Formula", SHARE),
        (
            "Numbers",
            f"({total(s['equity'])}) ÷ ({shares(s['dilutedShares'])} + 0M) + $0.00 = "
            + money(s["valueInCurrency"]),
        ),
        ("", NOT_ABOVE_ZERO),
    ]
    assert NOT_ABOVE_ZERO not in json.dumps(_steps(revenue.HIGH_GROWTH), ensure_ascii=False)


# --------------------------------------------------------- the share count, another currency


def test_committed_shares_a_value_outside_and_a_minority_interest() -> None:
    shown = revenue.EXTRAS
    s = shown["steps"]
    assert s["committedShares"] > 0 and s["outside"] > 0 and s["minority"] > 0
    assert _step(shown, 9)[-1] == (
        "Numbers",
        (
            f"{total(s['firmValue'])} − {total(s['debt'])} − {total(s['minority'])} + "
            f"{total(s['cash'])} = {total(s['equity'])}"
        ),
    )
    assert _step(shown, 10) == [
        ("Formula", SHARE),
        (
            "Numbers",
            f"{total(s['equity'])} ÷ ({shares(s['dilutedShares'])} + "
            f"{shares(s['committedShares'])}) + {money(s['outside'])} = "
            + money(shown["value"]["reviewed"]),
        ),
    ]


def test_a_company_in_another_currency_ends_in_us_dollars() -> None:
    """IN_SEK: each figure in SEK, its code held to its digits, then the value a share in US
    dollars at the record's rate."""
    shown = revenue.IN_SEK
    s = shown["steps"]
    assert s["currency"] == "SEK" and s["fxRate"] == 8.0
    assert _step(shown, 1)[2] == (
        "Numbers",
        f"{total(s['ntmRevenue'], 'SEK')}, the NTM revenue in the inputs",
    )
    each = money(s["valueInCurrency"], "SEK")
    assert _step(shown, 10) == [
        ("Formula", SHARE),
        (
            "Numbers",
            (
                f"{total(s['equity'], 'SEK')} ÷ ({shares(s['dilutedShares'])} + 0M) + "
                f"SEK{NBSP}0.00 = {each}"
            ),
        ),
        ("Formula", "value a share in US dollars = value a share ÷ exchange rate"),
        ("Numbers", f"{each} ÷ 8.00 = {money(s['value'])}"),
    ]
    assert money(s["value"]) == money(shown["value"]["reviewed"])
    for _, lines in _steps(shown):
        for _, words in lines:
            assert "SEK " not in words and "$" not in words.replace(money(s["value"]), ""), words


# =================================================================== the Decline route

DECLINE_TITLES = [
    "1. Revenue of year 1",
    "2. Revenue growth of each year",
    "3. Revenue of each year",
    "4. Operating profit and tax of each year",
    "5. Capital released and reinvested in each year",
    "6. Free cash flow of each year, and its value today",
    "7. Value of the years after year 10",
    "8. Value as a going concern",
    "9. The floor: net current assets",
    "10. The chance of distress",
    "11. Value a share",
]
DECLINE_COLUMNS = [
    "Year",
    "Revenue growth",
    "Revenue",
    "Operating profit",
    "Profit after tax",
    "Reinvestment",
    "Capital released",
    "Free cash flow",
    "Value today",
]
FADES = "From year 4 the decline rate, −4.0%, fades in equal steps to zero in year 10."
DECLINE_FADE = "years 4 to 10: decline rate × (10 − year) ÷ (10 − 3)"
FLAT = "After year 10 the business neither grows nor shrinks."
GOING_CONCERN = (
    "going-concern value a share = (value of the business − debt − minority interest + cash) ÷ "
    "(diluted shares + committed shares)"
)
NCAV = "What the owners would keep if the company sold its current assets and paid every liability."
FLOOR_FORMULA = (
    "floor a share = (current assets − total liabilities − minority interest) ÷ (diluted shares + "
    "committed shares)"
)
COVER = (
    "interest cover = revenue of the last twelve months × operating margin ÷ interest expense of "
    "the last twelve months"
)
DISTRESS_SALE = (
    "value a share in a distress sale = (60% × value of the business + cash − debt − minority "
    "interest) ÷ (diluted shares + committed shares), not below zero"
)
WEIGHTED = (
    "value before distress × (1 − chance of distress) + distress-sale value × chance of distress "
    "+ value outside the business"
)
UNWEIGHTED = "value before distress + value outside the business"
RELEASED = "capital released = (revenue of the year before − revenue) ÷ sales to capital × 60%"
REINVESTED = "reinvestment = (revenue − revenue of the year before) ÷ sales to capital"


def test_the_eleven_steps_with_year_4_picked() -> None:
    """DECLINE: the analysts' years 2 and 3, the decline rate fading from year 4, the median of
    five fiscal margins, a floor below zero, a cover of 4.00 rated A-: the eleven titles in
    order, every line of every step with year 4's figures from the record, each result in its own
    element, and the last step's result the Value panel's headline figure."""
    shown = revenue.DECLINE
    s = shown["steps"]
    y1, y3, y4, y10 = (_year(shown, n) for n in (1, 3, 4, 10))
    tax, r, m, s2c = s["taxRate"], s["hurdleRate"], s["margin"], s["salesToCapital"]
    d, gc, chance = shares(s["dilutedShares"]), s["goingConcern"], s["chance"]
    assert (s["consensusYears"], s["declineRate"], s["marginYears"]) == (3, -0.04, 5)
    assert (s["recovery"], s["distressFraction"], s["rating"]) == (0.6, 0.6, "A-")
    assert s["floor"] < 0 and not s["floorApplies"] and s["floored"] == gc
    assert y4["revenue"] < y3["revenue"] and y4["reinvestment"] == 0 and y4["release"] > 0
    assert y10["lossUsed"] == 0 and s["minority"] == 0 and s["committedShares"] == 0
    expected = [
        (
            "1. Revenue of year 1",
            [
                ("", "Year 1 is the next twelve months."),
                ("Formula", "NTM revenue"),
                ("Numbers", f"{total(s['ntmRevenue'])}, the NTM revenue in the inputs"),
                (
                    "Formula",
                    "growth of year 1 = NTM revenue ÷ revenue of the last twelve months − 1",
                ),
                (
                    "Numbers",
                    f"{total(s['ntmRevenue'])} ÷ {total(s['revenue0'])} − 1 = {pct(y1['growth'])}",
                ),
            ],
        ),
        (
            "2. Revenue growth of each year",
            [
                ("", f"Years 2 and 3 take the analysts’ growth. {FADES}"),
                ("Formula", DECLINE_FADE),
                ("Year 4", f"(−4.0%) × (10 − 4) ÷ (10 − 3) = {pct(y4['growth'])}"),
            ],
        ),
        (
            "3. Revenue of each year",
            [
                ("Formula", "revenue of the year before × (1 + revenue growth)"),
                (
                    "Year 4",
                    f"{total(y3['revenue'])} × (1 + ({pct(y4['growth'])})) = "
                    + total(y4["revenue"]),
                ),
            ],
        ),
        (
            "4. Operating profit and tax of each year",
            [
                (
                    "",
                    (
                        "The operating margin is the same in every year: 8.0%, the median of the last 5 "
                        "fiscal years."
                    ),
                ),
                ("Formula", "operating profit = revenue × operating margin"),
                ("Year 4", f"{total(y4['revenue'])} × {pct(m)} = {total(y4['ebit'])}"),
                ("Formula", "tax = operating profit × tax rate"),
                ("Year 4", f"{total(y4['ebit'])} × {pct(tax)} = {total(y4['tax'])}"),
                ("Formula", AFTER_TAX),
                ("Year 4", f"{total(y4['ebit'])} − {total(y4['tax'])} = {total(y4['nopat'])}"),
            ],
        ),
        (
            "5. Capital released and reinvested in each year",
            [
                (
                    "",
                    (
                        "A year whose revenue falls needs less capital, and the company gets back 60% "
                        "of it. A year whose revenue grows pays for the added revenue."
                    ),
                ),
                ("Formula", RELEASED),
                (
                    "Year 4",
                    f"({total(y3['revenue'])} − {total(y4['revenue'])}) ÷ {_x(s2c)} × 60% = "
                    + total(y4["release"]),
                ),
                ("Formula", REINVESTED),
                ("Year 4", "$0M: the revenue of year 4 does not grow"),
            ],
        ),
        (
            "6. Free cash flow of each year, and its value today",
            [
                (
                    "Formula",
                    "free cash flow = profit after tax − reinvestment + capital released",
                ),
                (
                    "Year 4",
                    f"{total(y4['nopat'])} − $0M + {total(y4['release'])} = {total(y4['fcff'])}",
                ),
                ("Formula", "value today = free cash flow ÷ (1 + hurdle rate) ^ year"),
                (
                    "Year 4",
                    f"{total(y4['fcff'])} ÷ (1 + {pct(r)}) ^ 4 = {total(y4['valueToday'])}",
                ),
            ],
        ),
        (
            "7. Value of the years after year 10",
            [
                ("", FLAT),
                ("Formula", "profit after tax of year 10 at the full tax rate ÷ hurdle rate"),
                (
                    "Numbers",
                    f"{total(s['terminalNopat'])} ÷ {pct(r)} = {total(s['terminalValue'])}",
                ),
                ("Formula", "value today = that value ÷ (1 + hurdle rate) ^ 10"),
                (
                    "Numbers",
                    f"{total(s['terminalValue'])} ÷ (1 + {pct(r)}) ^ 10 = "
                    + total(s["terminalToday"]),
                ),
            ],
        ),
        (
            "8. Value as a going concern",
            [
                (
                    "Formula",
                    (
                        "value of the business = value today of the 10 years + value today after "
                        "year 10"
                    ),
                ),
                (
                    "Numbers",
                    f"{total(s['yearsToday'])} + {total(s['terminalToday'])} = "
                    + total(s["firmValue"]),
                ),
                ("Formula", GOING_CONCERN),
                (
                    "Numbers",
                    (
                        f"({total(s['firmValue'])} − {total(s['debt'])} − $0M + {total(s['cash'])}) "
                        f"÷ ({d} + 0M) = {money(gc)}"
                    ),
                ),
            ],
        ),
        (
            "9. The floor: net current assets",
            [
                ("", NCAV),
                ("Formula", FLOOR_FORMULA),
                (
                    "Numbers",
                    (
                        f"({total(s['currentAssets'])} − {total(s['totalLiabilities'])} − $0M) ÷ "
                        f"({d} + 0M) = {money(s['floor'])}"
                    ),
                ),
                ("", "The floor is not above zero, so it does not apply."),
            ],
        ),
        (
            "10. The chance of distress",
            [
                ("Formula", COVER),
                (
                    "Numbers",
                    f"{total(s['revenue0'])} × {pct(m)} ÷ {total(s['interest'])} = "
                    + dec2(s["coverage"]),
                ),
                ("", "A cover of 4.00 rates A-: a 5.0% chance of distress in ten years."),
                ("Formula", DISTRESS_SALE),
                (
                    "Numbers",
                    (
                        f"(60% × {total(s['firmValue'])} + {total(s['cash'])} − {total(s['debt'])} − "
                        f"$0M) ÷ ({d} + 0M) = {money(s['distress'])}"
                    ),
                ),
            ],
        ),
        (
            "11. Value a share",
            [
                ("", f"The value before distress is the going-concern value, {money(gc)}."),
                ("Formula", WEIGHTED),
                (
                    "Numbers",
                    (
                        f"{money(gc)} × (1 − {pct(chance)}) + {money(s['distress'])} × {pct(chance)} "
                        f"+ $0.00 = {money(s['valueInCurrency'])}"
                    ),
                ),
            ],
        ),
    ]
    panel = _panel(shown)
    assert _read(panel) == expected
    assert [title for title, _ in expected] == DECLINE_TITLES
    [title] = classed(panel, "app-company__paneltitle")
    assert text(title) == "How the value is calculated"
    results = [text(b) for b in elements(panel) if b.get("type") == "b"]
    assert results[0] == pct(y1["growth"])
    assert results[-1] == money(shown["value"]["reviewed"]) == "$4.95"
    for line in classed(panel, "app-valuation__numbers"):
        [result] = [b for b in elements(line) if b.get("type") == "b"] or [None]
        assert result is None or text(line).endswith(" = " + text(result))


def test_the_table_of_the_decline_years() -> None:
    """The table: the nine heads, a row a year with the record's figures, the capital released
    beside the reinvestment, the picked year's row marked, the row after year 10 under its last
    two columns, and the total, the value of the business."""
    shown = revenue.DECLINE
    s = shown["steps"]
    [table] = classed(_panel(shown, 6), "app-valuation__years")
    assert [text(e) for e in elements(table) if e.get("type") == "th"] == DECLINE_COLUMNS
    rows = classed(table, "is-year")
    assert len(rows) == 10
    for row, y in zip(rows, s["years"], strict=True):
        assert [text(e) for e in elements(row) if e.get("type") == "td"] == [
            str(y["year"]),
            pct(y["growth"]),
            total(y["revenue"]),
            total(y["ebit"]),
            total(y["nopat"]),
            total(y["reinvestment"]),
            total(y["release"]),
            total(y["fcff"]),
            total(y["valueToday"]),
        ]
    assert [text(row["props"]["children"][0]) for row in classed(table, "is-picked")] == ["6"]
    [after] = classed(table, "is-terminal")
    cells = [e for e in elements(after) if e.get("type") == "td"]
    assert [text(e) for e in cells] == [
        "After year 10",
        total(s["terminalValue"]),
        total(s["terminalToday"]),
    ]
    assert cells[0]["props"]["colSpan"] == 7
    [summed] = classed(table, "is-sum")
    cells = [e for e in elements(summed) if e.get("type") == "td"]
    assert [text(e) for e in cells] == ["Value of the business", total(s["firmValue"])]
    assert cells[0]["props"]["colSpan"] == 8


# ------------------------------------------------------------ Decline, the revenue's years


def test_decline_year_1_on_the_trend() -> None:
    """ON_TREND: no usable consensus, so year 1 shrinks at the decline rate from the revenue of
    the last twelve months, and years 1 to 3 shrink at it."""
    shown = revenue.ON_TREND
    s = shown["steps"]
    y1 = _year(shown, 1)
    assert s["ntmRevenue"] is None and s["declineRate"] == -0.04
    assert _step(shown, 1) == [
        (
            "",
            (
                "The analysts give no usable revenue. Year 1 shrinks at the decline rate from the "
                "revenue of the last twelve months."
            ),
        ),
        ("Formula", "revenue of the last twelve months × (1 + decline rate)"),
        ("Numbers", f"{total(s['revenue0'])} × (1 + (−4.0%)) = {total(y1['revenue'])}"),
    ]
    assert total(y1["revenue"]) == "$960M"
    two = _step(shown, 2, 2)
    assert two[0] == ("", f"Years 1 to 3 shrink at the decline rate. {FADES}")
    assert two[1:] == [("Formula", DECLINE_FADE), ("Year 2", "−4.0%, the decline rate")]
    assert _step(shown, 2, 1)[-1] == ("Year 1", "−4.0%, the decline rate")
    assert _step(shown, 3, 1)[-1] == ("Year 1", f"{total(y1['revenue'])}, from step 1")


def test_decline_on_the_trend_at_a_decline_rate_of_zero() -> None:
    """ON_TREND_ZERO_RATE: no usable consensus under the owner's decline rate of 0, so year 1 keeps
    the revenue of the last twelve months and step 2 reads one sentence, the revenue staying as it
    is in every year; the formulas and the year's lines as on the trend below zero."""
    shown = revenue.ON_TREND_ZERO_RATE
    s = shown["steps"]
    y1 = _year(shown, 1)
    assert s["ntmRevenue"] is None and s["declineRate"] == 0.0
    assert [y["growthSource"] for y in s["years"][:4]] == ["trend", "trend", "trend", "fade"]
    assert {y["growth"] for y in s["years"]} == {0.0}
    assert _step(shown, 1) == [
        (
            "",
            (
                "The analysts give no usable revenue. The decline rate is 0.0%, so year 1 keeps the "
                "revenue of the last twelve months."
            ),
        ),
        ("Formula", "revenue of the last twelve months × (1 + decline rate)"),
        ("Numbers", f"{total(s['revenue0'])} × (1 + 0.0%) = {total(y1['revenue'])}"),
    ]
    assert total(y1["revenue"]) == total(s["revenue0"])
    assert _step(shown, 2, 2) == [
        ("", "The decline rate is 0.0%, so the revenue stays as it is in every year."),
        ("Formula", DECLINE_FADE),
        ("Year 2", "0.0%, the decline rate"),
    ]
    assert _step(shown, 2, 6)[-1] == ("Year 6", "0.0% × (10 − 6) ÷ (10 − 3) = 0.0%")


def _decline_sentence(shown: dict[str, Any]) -> str:
    [(_label, words)] = [line for line in _step(shown, 2) if line[0] == ""]
    return words


def test_decline_step_2_s_first_part() -> None:
    """The years from 2 to the analysts' last that take their growth, a run or single years, then
    each held year: DECLINE's years 2 and 3; YEAR_5's years 2 to 5; YEAR_3_HELD's year 2, its
    year 3 held; YEAR_4_ALONE's year 4, its years 2 and 3 held; and years 2 and 4 that are no run,
    on YEAR_4_ALONE with year 2's source set to the analysts' by the test."""
    assert _decline_sentence(revenue.DECLINE) == f"Years 2 and 3 take the analysts’ growth. {FADES}"
    assert _decline_sentence(revenue.YEAR_5) == (
        "Years 2 to 5 take the analysts’ growth. From year 6 the decline rate, −4.0%, fades in "
        "equal steps to zero in year 10."
    )
    assert _decline_sentence(revenue.YEAR_3_HELD) == (
        "Year 2 takes the analysts’ growth. The analysts give no growth for year 3, which holds "
        f"the growth of the year before. {FADES}"
    )
    alone = revenue.YEAR_4_ALONE
    assert alone["steps"]["consensusYears"] == 4
    later = "From year 5 the decline rate, −4.0%, fades in equal steps to zero in year 10."
    assert _decline_sentence(alone) == (
        "Year 4 takes the analysts’ growth. The analysts give no growth for years 2 and 3, which "
        f"hold the growth of year 1. {later}"
    )
    apart = copy.deepcopy(alone)
    apart["steps"]["years"][1]["growthSource"] = "analysts"
    assert _decline_sentence(apart) == (
        "Years 2 and 4 take the analysts’ growth. The analysts give no growth for year 3, which "
        f"holds the growth of the year before. {later}"
    )


def test_decline_step_2_s_second_part() -> None:
    """The decline rate fading from the year after the analysts' last, with its formula; a decline
    rate of zero, ZERO_RATE, under which the revenue stays as it is; and the analysts reaching
    year 10, YEAR_5 with its consensus years and every later year's source set to the analysts'
    by the test: no year takes the decline rate and the step has no formula."""
    assert _step(revenue.YEAR_5, 2)[1] == (
        "Formula",
        "years 6 to 10: decline rate × (10 − year) ÷ (10 − 5)",
    )
    zero = revenue.ZERO_RATE
    assert zero["steps"]["declineRate"] == 0.0
    assert _decline_sentence(zero) == (
        "Years 2 and 3 take the analysts’ growth. The decline rate is 0.0%, so the revenue stays as "
        "it is from year 4."
    )
    assert _step(zero, 2, 6)[1:] == [
        ("Formula", DECLINE_FADE),
        ("Year 6", "0.0% × (10 − 6) ÷ (10 − 3) = 0.0%"),
    ]
    reached = copy.deepcopy(revenue.YEAR_5)
    reached["steps"]["consensusYears"] = 10
    for y in reached["steps"]["years"][5:]:
        y["growthSource"] = "analysts"
    two = _step(reached, 2)
    assert two == [
        (
            "",
            (
                "Years 2 to 10 take the analysts’ growth. The analysts reach year 10, so no year takes "
                "the decline rate."
            ),
        ),
        ("Year 4", f"{pct(_year(reached, 4)['growth'])}, the analysts’ growth of year 4"),
    ]


def test_decline_step_2_with_one_year_to_fade() -> None:
    """ONE_YEAR_RUN_OFF, a run-off of 5 years with the analysts reaching year 4: the one year left
    takes no steps; the fade's formula gives it a growth of zero, which its line multiplies out to,
    so the sentence says it neither grows nor shrinks."""
    shown = revenue.ONE_YEAR_RUN_OFF
    s = shown["steps"]
    assert (s["runway"], s["consensusYears"]) == (5, 4)
    assert _step(shown, 2, 5) == [
        (
            "",
            (
                "Year 4 takes the analysts’ growth. The analysts give no growth for years 2 and 3, "
                "which hold the growth of year 1. Year 5 neither grows nor shrinks."
            ),
        ),
        ("Formula", "year 5: decline rate × (5 − year) ÷ (5 − 4)"),
        ("Year 5", f"{_par(pct(s['declineRate']))} × (5 − 5) ÷ (5 − 4) = 0.0%"),
    ]
    assert _year(shown, 5)["growth"] == 0.0


def test_decline_step_2_s_year_line_of_each_source() -> None:
    """Year 1 step 1's; year 2 the analysts', the input's; a year 3 held, the growth of year 2; a
    year of the trend, the decline rate; a year after 3 the analysts give, their growth of the
    year; a year of the fade, its arithmetic with the decline rate in brackets."""
    shown = revenue.DECLINE
    assert _step(shown, 2, 1)[-1] == ("Year 1", "−3.0%, from step 1")
    assert _step(shown, 2, 2)[-1] == ("Year 2", "−3.0%, the revenue growth of year 2 in the inputs")
    assert _step(revenue.YEAR_3_HELD, 2, 3)[-1] == (
        "Year 3",
        "−3.0%, the growth of year 2: the analysts give no growth for year 3",
    )
    assert _step(revenue.ON_TREND, 2, 3)[-1] == ("Year 3", "−4.0%, the decline rate")
    assert _step(revenue.YEAR_5, 2)[-1] == ("Year 4", "1.0%, the analysts’ growth of year 4")
    assert _step(revenue.YEAR_5, 2, 5)[-1] == ("Year 5", "2.0%, the analysts’ growth of year 5")
    assert _step(shown, 2, 6)[-1] == ("Year 6", "(−4.0%) × (10 − 6) ÷ (10 − 3) = −2.3%")
    assert _step(revenue.YEAR_5, 2, 7)[-1] == ("Year 7", "(−4.0%) × (10 − 7) ÷ (10 − 5) = −2.4%")


# ------------------------------------------------------------ Decline, profit and capital


def test_decline_the_margin_s_three_sentences() -> None:
    """The median of the last five fiscal years; of the four of the last five that have a margin
    on file, FOUR_MARGINS, words that hold too where only four fiscal years are on file; the
    margin of the last twelve months, TRAILING_MARGIN."""
    opening = "The operating margin is the same in every year: 8.0%, "
    assert _step(revenue.DECLINE, 4)[0] == ("", opening + "the median of the last 5 fiscal years.")
    four = revenue.FOUR_MARGINS
    assert (four["steps"]["marginBasis"], four["steps"]["marginYears"]) == ("median", 4)
    assert _step(four, 4)[0] == (
        "",
        opening + "the median of the 4 fiscal years, of the last five, that have a margin on file.",
    )
    trailing = revenue.TRAILING_MARGIN
    assert trailing["steps"]["marginBasis"] == "trailing"
    assert _step(trailing, 4)[0] == ("", opening + "the margin of the last twelve months.")


def test_decline_a_year_that_grows_and_a_year_that_falls() -> None:
    """YEAR_5's year 4 grows: it releases nothing and pays for the added revenue. DECLINE's year
    1 falls from the last twelve months; its year 10 neither falls nor grows, so both lines say
    nothing and why."""
    grows = revenue.YEAR_5
    y3, y4 = _year(grows, 3), _year(grows, 4)
    s2c = _x(grows["steps"]["salesToCapital"])
    assert y4["revenue"] > y3["revenue"] and y4["release"] == 0
    assert _step(grows, 5)[2:] == [
        ("Year 4", "$0M: the revenue of year 4 does not fall"),
        ("Formula", REINVESTED),
        (
            "Year 4",
            f"({total(y4['revenue'])} − {total(y3['revenue'])}) ÷ {s2c} = "
            + total(y4["reinvestment"]),
        ),
    ]
    assert _step(grows, 6)[1] == (
        "Year 4",
        f"{total(y4['nopat'])} − {total(y4['reinvestment'])} + $0M = {total(y4['fcff'])}",
    )
    shown = revenue.DECLINE
    s = shown["steps"]
    y1 = _year(shown, 1)
    assert _step(shown, 5, 1)[2] == (
        "Year 1",
        f"({total(s['revenue0'])} − {total(y1['revenue'])}) ÷ {_x(s['salesToCapital'])} × 60% = "
        + total(y1["release"]),
    )
    assert _step(shown, 5, 1)[2][1] == "($1,000M − $970M) ÷ 2.00x × 60% = $9M"
    ten = _step(shown, 5, 10)
    assert [ten[2], ten[4]] == [
        ("Year 10", "$0M: the revenue of year 10 does not fall"),
        ("Year 10", "$0M: the revenue of year 10 does not grow"),
    ]


def test_decline_a_year_that_spends_more_than_it_earns() -> None:
    """LOSSES' year 4 loses money: its free cash flow is below zero, and one sentence says that
    the value counts the shortfall."""
    shown = revenue.LOSSES
    y4 = _year(shown, 4)
    assert y4["fcff"] < 0
    assert _step(shown, 6)[2] == (
        "",
        "Year 4 spends more than it earns. The value counts the shortfall.",
    )


# ---------------------------------------------------------------- Decline, the floor


def test_decline_the_floor_s_four_forms() -> None:
    """NO_FLOOR: no net current assets, one sentence. FLOOR: above the going-concern value, so the
    value takes it. DECLINE: not above zero. And above zero but not above the going-concern
    value, DECLINE with current assets of $900M set by the test, a floor of $4.00."""
    assert _step(revenue.NO_FLOOR, 9) == [
        (
            "",
            "The newest balance sheet does not give the net current assets, so no floor applies.",
        )
    ]
    floor = revenue.FLOOR
    s = floor["steps"]
    assert s["floorApplies"] and s["floor"] == s["floored"] == 6.0
    assert _step(floor, 9) == [
        ("", NCAV),
        ("Formula", FLOOR_FORMULA),
        (
            "Numbers",
            (
                f"({total(s['currentAssets'])} − {total(s['totalLiabilities'])} − $0M) ÷ "
                f"({shares(s['dilutedShares'])} + 0M) = $6.00"
            ),
        ),
        ("", "The floor is above the going-concern value, so the value takes the floor, $6.00."),
    ]
    assert _step(revenue.DECLINE, 9)[-1] == (
        "",
        "The floor is not above zero, so it does not apply.",
    )
    below = _with(revenue.DECLINE, currentAssets=900e6, floor=4.0)
    assert 0 < below["steps"]["floor"] < below["steps"]["goingConcern"]
    nine = _step(below, 9)
    assert nine[2] == ("Numbers", "($900M − $500M − $0M) ÷ (100M + 0M) = $4.00")
    assert nine[-1] == (
        "",
        "The floor is not above the going-concern value, so it does not apply.",
    )


# ------------------------------------------------------- Decline, the chance of distress


def test_decline_the_chance_of_distress_s_four_forms() -> None:
    """No chance: one sentence with the record's note, NO_INTEREST and NO_DEBT_LINE. The cash
    covers the debt, NET_CASH: a chance of 0.0% and the distress sale. A cover rates the debt,
    DECLINE (test_the_eleven_steps_with_year_4_picked). An operating profit not above zero rates
    D whatever the cover, LOSSES: the cover's lines, then the rating's sentence."""
    for shown, note in (
        (revenue.NO_INTEREST, "no interest expense on file"),
        (revenue.NO_DEBT_LINE, "no debt line on file"),
    ):
        assert shown["steps"]["chance"] is None and shown["steps"]["ratingNote"] == note
        assert _step(shown, 10) == [
            (
                "",
                (
                    f"Fairband cannot rate the company’s debt ({note}), so it charges no chance of "
                    "distress."
                ),
            )
        ]
    cash = revenue.NET_CASH
    s = cash["steps"]
    assert (s["ratingNote"], s["chance"], s["rating"]) == ("no net debt", 0.0, "—")
    assert _step(cash, 10) == [
        ("", "The cash covers the debt, so the chance of distress is 0.0%."),
        ("Formula", DISTRESS_SALE),
        (
            "Numbers",
            (
                f"(60% × {total(s['firmValue'])} + {total(s['cash'])} − {total(s['debt'])} − $0M) ÷ "
                f"({shares(s['dilutedShares'])} + 0M) = {money(s['distress'])}"
            ),
        ),
    ]
    losses = revenue.LOSSES
    s = losses["steps"]
    assert (s["rating"], s["chance"]) == ("D", 1.0) and s["ratingEbit"] < 0
    assert _step(losses, 10)[:3] == [
        ("Formula", COVER),
        (
            "Numbers",
            f"{total(s['revenue0'])} × (−3.0%) ÷ {total(s['interest'])} = {dec2(s['coverage'])}",
        ),
        (
            "",
            (
                "An operating profit that is not above zero rates D: a 100.0% chance of distress in "
                "ten years."
            ),
        ),
    ]


def test_a_chance_under_one_percent_reads_with_two_decimals() -> None:
    """DECLINE with a chance of 0.07% set by the test: two decimals in step 10's sentence and in
    step 11's numbers; a chance of 1% or more, or of nil, one."""
    small = _with(revenue.DECLINE, chance=0.0007)
    assert _step(small, 10)[2] == (
        "",
        "A cover of 4.00 rates A-: a 0.07% chance of distress in ten years.",
    )
    assert "× (1 − 0.07%) + " in _step(small, 11)[2][1]
    assert " × 0.07% + " in _step(small, 11)[2][1]


# ---------------------------------------------------------------- Decline, the value a share


def test_decline_the_value_a_share_s_two_forms() -> None:
    """With a chance, DECLINE (test_the_eleven_steps_with_year_4_picked); with none, NO_INTEREST:
    the value before distress plus the value outside the business. The value before distress is
    the going-concern value, or the floor where it applies, FLOOR."""
    shown = revenue.NO_INTEREST
    s = shown["steps"]
    gc = money(s["goingConcern"])
    assert _step(shown, 11) == [
        ("", f"The value before distress is the going-concern value, {gc}."),
        ("Formula", UNWEIGHTED),
        ("Numbers", f"{gc} + $0.00 = {money(s['valueInCurrency'])}"),
    ]
    assert money(s["valueInCurrency"]) == money(shown["value"]["reviewed"]) == "$5.07"
    floor = revenue.FLOOR
    s = floor["steps"]
    eleven = _step(floor, 11)
    assert eleven[0] == ("", "The value before distress is the floor, $6.00.")
    assert eleven[2] == (
        "Numbers",
        f"$6.00 × (1 − 5.0%) + {money(s['distress'])} × 5.0% + $0.00 = "
        + money(floor["value"]["reviewed"]),
    )


def test_a_decline_value_refused_shows_its_steps_and_one_sentence() -> None:
    """LOSSES, refused: the eleven steps stand; year 10 makes no profit, so it pays no tax; the
    distress sale is worth nothing, not below zero; and one sentence after the last line.
    LOSSES_NET_CASH, refused: the value before distress below zero stands in brackets before ×."""
    shown = revenue.LOSSES
    s = shown["steps"]
    assert not s["valued"] and shown["value"]["reviewed"] is None and s["distress"] == 0
    assert s["firmValue"] < 0
    steps = _steps(shown)
    assert [title for title, _ in steps] == DECLINE_TITLES
    nopat = total(s["terminalNopat"])
    assert steps[6][1][:3] == [
        ("", FLAT),
        ("", f"Year 10 makes no profit, so it pays no tax: {nopat}."),
        ("Formula", "profit after tax of year 10 at the full tax rate ÷ hurdle rate"),
    ]
    assert steps[6][1][3] == (
        "Numbers",
        f"({nopat}) ÷ {pct(s['hurdleRate'])} = {total(s['terminalValue'])}",
    )
    assert steps[9][1][-1] == (
        "Numbers",
        (
            f"(60% × ({total(s['firmValue'])}) + {total(s['cash'])} − {total(s['debt'])} − $0M) ÷ "
            f"({shares(s['dilutedShares'])} + 0M), not below zero = $0.00"
        ),
    )
    assert steps[10][1][-1] == ("", NOT_ABOVE_ZERO)
    cash = revenue.LOSSES_NET_CASH
    s = cash["steps"]
    before = money(s["floored"])
    assert not s["valued"] and s["floored"] < 0 and s["chance"] == 0.0
    assert _step(cash, 11) == [
        ("", f"The value before distress is the going-concern value, {before}."),
        ("Formula", WEIGHTED),
        (
            "Numbers",
            f"({before}) × (1 − 0.0%) + $0.00 × 0.0% + $0.00 = {money(s['valueInCurrency'])}",
        ),
        ("", NOT_ABOVE_ZERO),
    ]
    assert NOT_ABOVE_ZERO not in json.dumps(_steps(revenue.DECLINE), ensure_ascii=False)


def test_decline_committed_shares_a_value_outside_and_a_minority_interest() -> None:
    """DECLINE_EXTRAS: each division by the share count names both figures, and the minority
    interest comes off the going-concern value, the floor and the distress sale; the value
    outside the business is added last."""
    shown = revenue.DECLINE_EXTRAS
    s = shown["steps"]
    assert s["committedShares"] > 0 and s["outside"] > 0 and s["minority"] > 0
    count = f"({shares(s['dilutedShares'])} + {shares(s['committedShares'])})"
    firm, debt, cash, minority = (total(s[k]) for k in ("firmValue", "debt", "cash", "minority"))
    assert _step(shown, 8)[-1] == (
        "Numbers",
        f"({firm} − {debt} − {minority} + {cash}) ÷ {count} = {money(s['goingConcern'])}",
    )
    assert _step(shown, 9)[2] == (
        "Numbers",
        f"({total(s['currentAssets'])} − {total(s['totalLiabilities'])} − {minority}) ÷ {count} = "
        + money(s["floor"]),
    )
    assert _step(shown, 10)[-1] == (
        "Numbers",
        f"(60% × {firm} + {cash} − {debt} − {minority}) ÷ {count} = {money(s['distress'])}",
    )
    gc = money(s["goingConcern"])
    assert _step(shown, 11)[2] == (
        "Numbers",
        f"{gc} × (1 − 5.0%) + {money(s['distress'])} × 5.0% + {money(s['outside'])} = "
        + money(shown["value"]["reviewed"]),
    )


def test_a_decline_company_in_another_currency_ends_in_us_dollars() -> None:
    """DECLINE_IN_SEK: each figure in SEK, its code held to its digits, then the value a share in
    US dollars at the record's rate."""
    shown = revenue.DECLINE_IN_SEK
    s = shown["steps"]
    assert s["currency"] == "SEK" and s["fxRate"] == 8.0
    assert _step(shown, 10)[1] == (
        "Numbers",
        f"{total(s['revenue0'], 'SEK')} × 8.0% ÷ {total(s['interest'], 'SEK')} = 4.00",
    )
    each = money(s["valueInCurrency"], "SEK")
    gc = money(s["goingConcern"], "SEK")
    assert _step(shown, 11) == [
        ("", f"The value before distress is the going-concern value, {gc}."),
        ("Formula", WEIGHTED),
        (
            "Numbers",
            f"{gc} × (1 − 5.0%) + {money(s['distress'], 'SEK')} × 5.0% + SEK{NBSP}0.00 = {each}",
        ),
        ("Formula", "value a share in US dollars = value a share ÷ exchange rate"),
        ("Numbers", f"{each} ÷ 8.00 = {money(s['value'])}"),
    ]
    assert money(s["value"]) == money(shown["value"]["reviewed"])
    for _, lines in _steps(shown):
        for _, words in lines:
            assert "SEK " not in words and "$" not in words.replace(money(s["value"]), ""), words


# =================================================================== the Start-up route

NEEDS_TITLE = "What the price needs"
OPENING = (
    "Fairband gives no value for a Start-up: its revenue history is too short for a forecast. "
    "These steps show the revenue the company needs in year 10 for today’s price to equal the "
    "value of the business."
)
START_UP_TITLES = [
    "1. What the price pays for the business",
    "2. Revenue needed in year 10",
    "3. Operating profit and tax of each year",
    "4. Reinvestment of each year",
    "5. Free cash flow of each year, and its value today",
    "6. Value of the years after year 10",
    "7. Value of the business at that revenue",
    "8. The cash beside it",
]
START_UP_COLUMNS = [
    "Year",
    "Revenue",
    "Operating profit",
    "Profit after tax",
    "Reinvestment",
    "Free cash flow",
    "Value today",
]
PAYS = "market cap + debt + minority interest − cash"
SEARCH = (
    "Fairband searches for the revenue of year 10 at which the business is worth the amount of "
    "step 1. Every step below runs at that revenue. The revenue moves in a straight line to it "
    "from "
)
RAMP_REVENUE = "trailing revenue + (revenue of year 10 − trailing revenue) × year ÷ 10"
RAMP_PROFIT = (
    "starting operating profit + (target margin × revenue of year 10 − starting operating "
    "profit) × year ÷ 10"
)
PEERS_S2C = (
    "The company pays for the revenue the next year adds, at the mature peers’ sales to capital: "
    "1.50 of revenue for each 1 of new capital. Year 10 pays for the terminal growth at the "
    "terminal return."
)
AT_THAT_REVENUE = "This is the amount of step 1, so the search of step 2 ends at this revenue."
NET_CASH_A_SHARE = (
    "net cash a share = (cash − debt − minority interest) ÷ (diluted shares + committed shares)"
)
CASH_AS_ZERO = "No cash figure is on file, so the cash counts as zero."
COVERS_PRICE = "The net cash covers the price, so the price needs no revenue."
WORTH_WITHOUT = (
    "The business is worth this amount or more with no revenue in year 10, so the price needs no "
    "revenue."
)
CANNOT = "Fairband cannot work out the revenue the price needs: "


def _pays(s: dict[str, Any], code: str = "USD") -> list[tuple[str, str]]:
    """Step 1's lines of the record ``s``: what the price pays for the business."""
    return [
        ("Formula", PAYS),
        (
            "Numbers",
            (
                f"{total(s['marketCap'], code)} + {total(s['debt'], code)} + "
                f"{total(s['minority'], code)} − {total(s['cash'], code)} = "
                + total(s["pricePays"], code)
            ),
        ),
    ]


def _beside(s: dict[str, Any], code: str = "USD") -> list[tuple[str, str]]:
    """The cash step's formula and numbers of the record ``s``."""
    return [
        ("Formula", NET_CASH_A_SHARE),
        (
            "Numbers",
            (
                f"({total(s['cash'], code)} − {total(s['debt'], code)} − "
                f"{total(s['minority'], code)}) ÷ ({shares(s['dilutedShares'])} + "
                f"{shares(s['committedShares'])}) = {money(s['netCashPerShare'], code)}"
            ),
        ),
    ]


def _burned(s: dict[str, Any], code: str = "USD") -> str:
    """The burn's sentence where the cash covers it."""
    return (
        f"The company burned {total(s['burn'], code)} in the last twelve months. Its cash covers "
        f"{s['burnCoverYears']:.1f} years of that."
    )


def test_the_eight_steps_of_what_the_price_needs() -> None:
    """START_UP, no moat, no revenue and an operating loss of the last twelve months, a burn the
    cash covers: the title, the first line before step 1, the eight titles in order and every line
    of every step with year 4's figures from the record, each result in its own element; the
    value of the business at the revenue needed is what the price pays, and the last step's result
    the net cash a share."""
    shown = revenue.START_UP
    s = shown["steps"]
    y4, y5, y10 = (_year(shown, n) for n in (4, 5, 10))
    tax, r, g, tr = s["taxRate"], s["hurdleRate"], s["terminalGrowth"], s["terminalReturn"]
    need, start = total(s["requiredRevenue"]), total(s["operatingIncome0"])
    assert (s["needs"], s["moat"], s["operatingIncomeSource"]) == ("revenue", "None", "trailing")
    assert s["revenue0OnFile"] and s["cashKnown"] and s["burnState"] == "burning"
    assert _year(shown, 1)["ebit"] < 0 and y4["fcff"] < 0 and y10["lossUsed"] == 0
    assert total(s["firmValue"]) == "$1,700.0M" and total(s["pricePays"]) == "$1,700M"
    expected = [
        ("1. What the price pays for the business", _pays(s)),
        (
            "2. Revenue needed in year 10",
            [
                ("", f"{SEARCH}the revenue of the last twelve months, {total(s['revenue0'])}."),
                ("Year 10", f"revenue needed = {need}"),
                ("Formula", RAMP_REVENUE),
                (
                    "Year 4",
                    f"{total(s['revenue0'])} + ({need} − {total(s['revenue0'])}) × 4 ÷ 10 = "
                    + total(y4["revenue"]),
                ),
            ],
        ),
        (
            "3. Operating profit and tax of each year",
            [
                (
                    "",
                    (
                        "The operating profit moves in a straight line from the operating profit of "
                        f"the last twelve months, {start}, to the target margin’s share of the revenue "
                        "of year 10."
                    ),
                ),
                ("Formula", RAMP_PROFIT),
                (
                    "Year 4",
                    f"{start} + ({pct(s['targetMargin'])} × {need} − ({start})) × 4 ÷ 10 = "
                    + total(y4["ebit"]),
                ),
                ("", LOSSES),
                ("Formula", TAX_WITH_LOSSES),
                (
                    "Year 4",
                    f"({total(y4['ebit'])} − {total(y4['lossUsed'])}) × {pct(tax)} = "
                    + total(y4["tax"]),
                ),
                ("Formula", AFTER_TAX),
                ("Year 4", f"{total(y4['ebit'])} − {total(y4['tax'])} = {total(y4['nopat'])}"),
            ],
        ),
        (
            "4. Reinvestment of each year",
            [
                ("", PEERS_S2C),
                ("", f"With no moat the terminal return is the hurdle rate, {pct(tr)}."),
                ("Formula", NEXT_YEAR),
                (
                    "Year 4",
                    (
                        f"({total(y5['revenue'])} − {total(y4['revenue'])}) ÷ "
                        f"{_x(s['salesToCapital'])} = {total(y4['reinvestment'])}"
                    ),
                ),
                ("Formula", YEAR_10),
                (
                    "Year 10",
                    f"{total(s['terminalNopat'])} × {pct(g)} ÷ {pct(tr)} = "
                    + total(y10["reinvestment"]),
                ),
            ],
        ),
        (
            "5. Free cash flow of each year, and its value today",
            [
                ("Formula", "free cash flow = profit after tax − reinvestment"),
                (
                    "Year 4",
                    f"{total(y4['nopat'])} − {total(y4['reinvestment'])} = {total(y4['fcff'])}",
                ),
                ("", "Year 4 spends more than it earns. The value counts the shortfall."),
                ("Formula", "value today = free cash flow ÷ (1 + hurdle rate) ^ year"),
                (
                    "Year 4",
                    f"({total(y4['fcff'])}) ÷ (1 + {pct(r)}) ^ 4 = {total(y4['valueToday'])}",
                ),
            ],
        ),
        (
            "6. Value of the years after year 10",
            [
                (
                    "Formula",
                    (
                        "profit after tax of year 10 at the full tax rate × (1 + terminal growth) × "
                        "(1 − terminal growth ÷ terminal return) ÷ (hurdle rate − terminal growth)"
                    ),
                ),
                (
                    "Numbers",
                    (
                        f"{total(s['terminalNopat'])} × (1 + {pct(g)}) × (1 − {pct(g)} ÷ {pct(tr)}) ÷ "
                        f"({pct(r)} − {pct(g)}) = {total(s['terminalValue'])}"
                    ),
                ),
                ("Formula", "value today = that value ÷ (1 + hurdle rate) ^ 10"),
                (
                    "Numbers",
                    f"{total(s['terminalValue'])} ÷ (1 + {pct(r)}) ^ 10 = "
                    + total(s["terminalToday"]),
                ),
            ],
        ),
        (
            "7. Value of the business at that revenue",
            [
                (
                    "Formula",
                    (
                        "value of the business = value today of the 10 years + value today after "
                        "year 10"
                    ),
                ),
                (
                    "Numbers",
                    f"{total(s['yearsToday'])} + {total(s['terminalToday'])} = "
                    + total(s["firmValue"]),
                ),
                ("", AT_THAT_REVENUE),
            ],
        ),
        ("8. The cash beside it", [*_beside(s), ("", _burned(s))]),
    ]
    panel = _panel(shown)
    assert _read(panel) == expected
    assert [title for title, _ in expected] == START_UP_TITLES
    assert _listed(panel) == [OPENING, *START_UP_TITLES]
    # the words of the design's 5.5 on Start-up Co's own figures
    assert expected[0][1][1][1] == "$2,000M + $0M + $0M − $300M = $1,700M"
    assert expected[1][1][1][1] == "revenue needed = $1,725.7M"
    assert expected[7][1][1][1] == "($300M − $0M − $0M) ÷ (100M + 0M) = $3.00"
    assert expected[7][1][2][1] == (
        "The company burned $75M in the last twelve months. Its cash covers 4.0 years of that."
    )
    [section] = [e for e in elements(panel) if e.get("type") == "section"]
    assert classes(section) == ["app-company__panel", "app-valuation__formulas"]
    [title] = classed(panel, "app-company__paneltitle")
    assert text(title) == NEEDS_TITLE
    [select] = [e for e in elements(panel) if e.get("type") == "select"]
    assert select["props"]["value"] == 4
    results = [text(b) for b in elements(panel) if b.get("type") == "b"]
    assert results[0] == total(s["pricePays"]) and results[-1] == money(s["netCashPerShare"])
    for line in classed(panel, "app-valuation__numbers"):
        [result] = [b for b in elements(line) if b.get("type") == "b"] or [None]
        assert result is None or text(line).endswith(" = " + text(result))


def test_the_table_of_what_the_price_needs() -> None:
    """The table: the seven heads, a row a year with the record's figures, the picked year's row
    marked, the row after year 10 under its last two columns, and the total, the value of the
    business at that revenue. Closed: no table and the link "Show the years"."""
    shown = revenue.START_UP
    s = shown["steps"]
    [table] = classed(_panel(shown, 7), "app-valuation__years")
    assert [text(e) for e in elements(table) if e.get("type") == "th"] == START_UP_COLUMNS
    rows = classed(table, "is-year")
    assert len(rows) == 10
    for row, y in zip(rows, s["years"], strict=True):
        assert [text(e) for e in elements(row) if e.get("type") == "td"] == [
            str(y["year"]),
            total(y["revenue"]),
            total(y["ebit"]),
            total(y["nopat"]),
            total(y["reinvestment"]),
            total(y["fcff"]),
            total(y["valueToday"]),
        ]
    assert [text(row["props"]["children"][0]) for row in classed(table, "is-picked")] == ["7"]
    [after] = classed(table, "is-terminal")
    cells = [e for e in elements(after) if e.get("type") == "td"]
    assert [text(e) for e in cells] == [
        "After year 10",
        total(s["terminalValue"]),
        total(s["terminalToday"]),
    ]
    assert cells[0]["props"]["colSpan"] == 5
    [summed] = classed(table, "is-sum")
    cells = [e for e in elements(summed) if e.get("type") == "td"]
    assert [text(e) for e in cells] == [
        "Value of the business at that revenue",
        total(s["firmValue"]),
    ]
    assert cells[0]["props"]["colSpan"] == 6
    closed = _panel(shown, opened=False)
    assert classed(closed, "app-valuation__years") == []
    [link] = classed(closed, "app-valuation__toggle")
    assert text(link) == "Show the years" and link["props"]["aria-expanded"] == "false"


# ------------------------------------------------------------ Start-up, a price with no years


def _no_years(panel: Any) -> None:
    """A panel with no years, open: no select and no line on the year, no table and no link; the
    last line on rounding stays."""
    assert [e for e in elements(panel) if e.get("type") == "select"] == []
    assert classed(panel, "app-valuation__pick") == []
    assert classed(panel, "app-valuation__years") == []
    assert classed(panel, "app-valuation__toggle") == []
    assert len(classed(panel, "app-valuation__rounded")) == 1
    [title] = classed(panel, "app-company__paneltitle")
    assert text(title) == NEEDS_TITLE


@pytest.mark.parametrize(
    ("name", "needs", "sentence"),
    [
        ("NET_CASH_COVERS", "net-cash", COVERS_PRICE),
        ("NO_PEERS_NET_CASH", "net-cash", COVERS_PRICE),
        ("WORTH_IT", "nothing", WORTH_WITHOUT),
        ("NO_PEERS", "unknown", CANNOT + "no target margin: 0 mature peers."),
        ("OUT_OF_REACH", "unknown", CANNOT + "no revenue reaches the price."),
    ],
)
def test_a_price_that_needs_no_revenue_or_none_found_reads_with_no_years(
    name: str, needs: str, sentence: str
) -> None:
    """The first line; step 1, what the price pays; one sentence: the net cash covers the price,
    NET_CASH_COVERS, and NO_PEERS_NET_CASH, whose route's reason the sentence leaves out, as the
    price needs no revenue whatever the ramp's inputs; the business worth the price with no
    revenue, WORTH_IT; or Fairband's reason it cannot work the revenue out, the record's, NO_PEERS
    and OUT_OF_REACH; then step 2, the cash beside it. No year select, no table and no link."""
    shown = getattr(revenue, name)
    s = shown["steps"]
    assert (s["needs"], s["years"]) == (needs, [])
    assert s["pricePays"] is not None
    for year in (4, 10):
        panel = _panel(shown, year)
        _no_years(panel)
        assert _listed(panel) == [
            OPENING,
            "1. What the price pays for the business",
            sentence,
            "2. The cash beside it",
        ]
        assert _read(panel) == [
            ("1. What the price pays for the business", _pays(s)),
            ("2. The cash beside it", [*_beside(s), ("", _burned(s))]),
        ]
    if name == "NET_CASH_COVERS":
        assert _pays(s)[1][1] == "$250M + $0M + $0M − $300M = −$50M"
    if name == "NO_PEERS_NET_CASH":
        assert s["reason"] == "no target margin: 0 mature peers"
        assert s["reason"] not in json.dumps(_listed(_panel(shown)), ensure_ascii=False)


def test_with_no_market_cap_the_cash_step_is_step_1() -> None:
    """NO_MARKET_CAP: no price for the business, so no step 1; the reason after the first line,
    and the cash beside it as step 1."""
    shown = revenue.NO_MARKET_CAP
    s = shown["steps"]
    assert (s["needs"], s["pricePays"], s["marketCap"]) == ("unknown", None, None)
    panel = _panel(shown)
    _no_years(panel)
    assert _listed(panel) == [OPENING, CANNOT + "no market cap.", "1. The cash beside it"]
    assert _read(panel) == [("1. The cash beside it", [*_beside(s), ("", _burned(s))])]


# ------------------------------------------------------- Start-up, the starts and the cash


def test_step_2_s_revenue_starts_from_a_figure_or_from_zero() -> None:
    """START_UP's revenue of the last twelve months is on file, at nil, and reads as a figure;
    NO_TRAILING has none on file, so the line starts from zero and says why. The formula and the
    year's line are the same."""
    assert _step(revenue.START_UP, 2)[0] == (
        "",
        f"{SEARCH}the revenue of the last twelve months, $0M.",
    )
    shown = revenue.NO_TRAILING
    s = shown["steps"]
    assert not s["revenue0OnFile"] and s["revenue0"] == 0
    two = _step(shown, 2)
    assert two[0] == ("", f"{SEARCH}zero: no revenue of the last twelve months is on file.")
    assert two[2:] == [
        ("Formula", RAMP_REVENUE),
        (
            "Year 4",
            f"$0M + ({total(s['requiredRevenue'])} − $0M) × 4 ÷ 10 = "
            + total(_year(shown, 4)["revenue"]),
        ),
    ]


def test_step_3_s_operating_profit_starts_from_each_source() -> None:
    """The operating profit of the last twelve months, START_UP (test_the_eight_steps_of_what_the_
    price_needs); of the last fiscal year where the last twelve months give none, NO_TRAILING; and
    from zero where neither is on file, NO_OPERATING_PROFIT. The formula is the same in each, and
    the year's line reads the record's start."""
    shown = revenue.NO_TRAILING
    s = shown["steps"]
    assert s["operatingIncomeSource"] == "fiscal-year"
    start = total(s["operatingIncome0"])
    assert _step(shown, 3)[0] == (
        "",
        (
            "The operating profit moves in a straight line from the operating profit of the last "
            f"fiscal year, {start}, to the target margin’s share of the revenue of year 10: the last "
            "twelve months give none."
        ),
    )
    none = revenue.NO_OPERATING_PROFIT
    s = none["steps"]
    assert (s["operatingIncomeSource"], s["operatingIncome0"]) == ("none", 0.0)
    three = _step(none, 3)
    assert three[:3] == [
        (
            "",
            (
                "The operating profit moves in a straight line from zero to the target margin’s "
                "share of the revenue of year 10: no operating profit is on file."
            ),
        ),
        ("Formula", RAMP_PROFIT),
        (
            "Year 4",
            f"$0M + ({pct(s['targetMargin'])} × {total(s['requiredRevenue'])} − $0M) × 4 ÷ 10 = "
            + total(_year(none, 4)["ebit"]),
        ),
    ]


def test_the_burn_s_four_sentences_and_the_cash_not_on_file() -> None:
    """Burning and covered, START_UP (test_the_eight_steps_of_what_the_price_needs); burning with
    no cash figure on file, NO_CASH: the cash counts as zero, a sentence says so, and no cover is
    given; not burning, NOT_BURNING; no cash flow on file, NO_TRAILING."""
    shown = revenue.NO_CASH
    s = shown["steps"]
    assert not s["cashKnown"] and s["cash"] == 0 and s["burnCoverYears"] is None
    assert _step(shown, 8) == [
        *_beside(s),
        ("", CASH_AS_ZERO),
        (
            "",
            (
                "The company burned $75M in the last twelve months. No cash figure is on file, so "
                "no cover is given."
            ),
        ),
    ]
    assert _beside(s)[1][1] == "($0M − $0M − $0M) ÷ (100M + 0M) = $0.00"
    assert revenue.NOT_BURNING["steps"]["burnState"] == "not burning"
    assert _step(revenue.NOT_BURNING, 8)[2:] == [
        ("", "The company did not burn cash in the last twelve months.")
    ]
    assert revenue.NO_TRAILING["steps"]["burnState"] == "unknown"
    assert _step(revenue.NO_TRAILING, 8)[2:] == [
        ("", "The cash flow of the last twelve months is not on file, so no burn is shown.")
    ]
    assert CASH_AS_ZERO not in json.dumps(_steps(revenue.START_UP), ensure_ascii=False)


def test_a_start_up_s_terminal_return_on_a_wide_moat() -> None:
    """START_UP_WIDE: the return on new capital at the target margin, at the peers' sales to
    capital, then the Wide moat's rule, in step 4 after its opening."""
    shown = revenue.START_UP_WIDE
    s = shown["steps"]
    r = pct(s["hurdleRate"])
    assert s["moat"] == "Wide" and s["terminalReturn"] == 0.13
    assert _step(shown, 4)[:5] == [
        ("", PEERS_S2C),
        (
            "Formula",
            (
                "return on new capital at the target margin = target margin × (1 − tax rate) × sales "
                "to capital"
            ),
        ),
        (
            "Numbers",
            (
                f"{pct(s['targetMargin'])} × (1 − {pct(s['taxRate'])}) × {_x(s['salesToCapital'])} "
                f"= {pct(s['returnOnNewCapital'])}"
            ),
        ),
        (
            "Formula",
            (
                "terminal return, Wide moat = that return, at least the hurdle rate, at most the "
                "hurdle rate + 4 points"
            ),
        ),
        (
            "Numbers",
            (
                f"{pct(s['returnOnNewCapital'])}, at least {r}, at most {r} + "
                f"{pct(s['wideSpread'])} = 13.0%"
            ),
        ),
    ]


def test_a_start_up_s_committed_shares_and_minority_interest() -> None:
    """START_UP_EXTRAS: the minority interest goes on what the price pays and comes off the net
    cash, which divides by both share counts."""
    shown = revenue.START_UP_EXTRAS
    s = shown["steps"]
    assert s["committedShares"] > 0 and s["minority"] > 0
    assert _step(shown, 1) == _pays(s)
    assert _pays(s)[1][1] == "$2,000M + $0M + $100M − $300M = $1,800M"
    assert _step(shown, 8)[:2] == _beside(s)
    assert _beside(s)[1][1] == "($300M − $0M − $100M) ÷ (100M + 10M) = $1.82"


def test_a_start_up_in_another_currency_reads_in_it() -> None:
    """START_UP_IN_SEK: what the price pays, the revenue needed, the net cash a share and the burn
    in SEK, its code held to its digits; no figure in US dollars, a Start-up having no value."""
    shown = revenue.START_UP_IN_SEK
    s = shown["steps"]
    assert s["currency"] == "SEK"
    assert _step(shown, 1) == _pays(s, "SEK")
    assert _step(shown, 2)[1] == (
        "Year 10",
        f"revenue needed = {total(s['requiredRevenue'], 'SEK')}",
    )
    assert _step(shown, 8) == [*_beside(s, "SEK"), ("", _burned(s, "SEK"))]
    assert _beside(s, "SEK")[1][1].endswith(f"= SEK{NBSP}24.00")
    for _, lines in _steps(shown):
        for _, words in lines:
            assert "SEK " not in words and "$" not in words, words


# ---------------------------------------------------------------- every answer, every line


SYMBOLS = re.compile(r"(?<![\w*])(r|g_T|K|N|d|EBIT|NOPAT|FCFF|NCAV)(?![\w*])|m\*|π")
MINUS_ZERO = re.compile(rf"−(\$|[A-Z]{{3}}{NBSP})?0(\.0+)?(?![\d.,])")


# the module's answers by name, for test ids that are the same in every worker
NAMES = [
    name
    for name in dir(revenue)
    if name.isupper() and any(getattr(revenue, name) is shown for shown in revenue.ALL)
]


def _count(s: dict[str, Any]) -> int:
    """The steps of a record's list: ten on the revenue-growth route and eleven on Decline; on a
    Start-up eight where its price needs a revenue, else what the price pays where it is on file
    and the cash beside it."""
    if s["route"] != "start-up":
        return {"revenue-growth": len(TITLES), "decline": len(DECLINE_TITLES)}[s["route"]]
    if s["years"]:
        return len(START_UP_TITLES)
    return 1 if s["pricePays"] is None else 2


@pytest.mark.parametrize("year", [1, 4, 10])
@pytest.mark.parametrize("name", NAMES)
def test_no_figure_reads_minus_zero_and_no_symbol_of_the_method_stands_in_a_line(
    name: str, year: int
) -> None:
    """No "−$0M", "−0.0%" or "−0M" in any line, sentence or cell of the table of any answer's
    panel, no symbol of the method as a word, no word of a missing figure, and a figure on each
    side of each sign; the panel holds each step of its record's list, ten on the revenue-growth
    route, eleven on Decline and on a Start-up eight, or two or one with no years (``_count``)."""
    assert len(NAMES) == len(revenue.ALL)
    shown = getattr(revenue, name)
    panel = _panel(shown, year)
    steps = _read(panel)
    assert len(steps) == _count(shown["steps"])
    [listed] = classed(panel, "app-valuation__list")
    said = [text(e) for e in listed["props"]["children"] if e and _is_said(e)]
    cells = [text(e) for e in elements(panel) if e.get("type") == "td"]
    assert (len(cells) > 0) == (len(shown["steps"]["years"]) > 0)
    words_of = [words for _, lines in steps for _, words in lines] + said + cells
    for words in words_of:
        assert not MINUS_ZERO.search(words), words
        assert not SYMBOLS.search(words), words
        for missing in ("None", "null", "NaN", "undefined", "Infinity", "—"):
            assert missing not in words, words
        assert not re.search(r"[(][ )]|[×÷+−=] [)=×÷]| [×÷+=]$", words), words


def test_the_minus_zero_check_reads_what_it_should() -> None:
    for words in ("−$0M", "−$0.0M", "−0.0%", "−0M", f"−SEK{NBSP}0.00", "a −$0.00 b"):
        assert MINUS_ZERO.search(words), words
    for words in ("−$0.05", "−10.0%", "−$1,000M", "$0M", "−0.5%"):
        assert not MINUS_ZERO.search(words), words
    for words in ("NTM revenue", "debt", "the terminal return", "year 10's"):
        assert not SYMBOLS.search(words), words
    for words in ("r + g", "1 − d", "m* =", "π", "EBIT × 2"):
        assert SYMBOLS.search(words), words


def test_a_figure_that_rounds_to_zero_reads_with_no_minus_and_no_brackets() -> None:
    """HIGH_GROWTH with year 4's free cash flow and its value today set by the test a few thousand
    below zero, the reinvestment that gives it, and its revenue growth a little below zero: each
    reads as zero with no minus, "$0.0M" and "0.0%", in step 7's lines, after an operator with no
    brackets, in every other line and in the table's row; the sentence on the shortfall stays,
    read from the field's sign."""
    shown = copy.deepcopy(revenue.HIGH_GROWTH)
    s = shown["steps"]
    y4 = _year(shown, 4)
    y4.update(
        reinvestment=y4["nopat"] + 40_000, fcff=-40_000.0, valueToday=-28_000.0, growth=-0.0004
    )
    assert _step(shown, 7) == [
        ("Formula", "free cash flow = profit after tax − reinvestment"),
        ("Year 4", f"{total(y4['nopat'])} − {total(y4['reinvestment'])} = $0.0M"),
        ("", "Year 4 spends more than it earns. The value counts the shortfall."),
        ("Formula", "value today = free cash flow ÷ (1 + hurdle rate) ^ year"),
        ("Year 4", f"$0.0M ÷ (1 + {pct(s['hurdleRate'])}) ^ 4 = $0.0M"),
    ]
    for _, lines in _steps(shown):
        for _, words in lines:
            assert not MINUS_ZERO.search(words), words
    [table] = classed(_panel(shown), "app-valuation__years")
    [row] = classed(table, "is-picked")
    cells = [text(e) for e in elements(row) if e.get("type") == "td"]
    assert (cells[1], cells[-2], cells[-1]) == ("0.0%", "$0.0M", "$0.0M")


# ------------------------------------------------------------------------------- the driver


def _drive(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The trace of ``steps`` (``valuation.mjs``), the route's words loaded."""
    assert NODE is not None
    scripts = (BUNDLE, STATIC / "app.js", *SCRIPTS)
    done = subprocess.run(
        [NODE, str(DRIVER), *(str(script) for script in scripts)],
        input=json.dumps(steps),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=60,
    )
    trace: list[dict[str, Any]] = json.loads(done.stdout)
    return trace


def _open(shown: dict[str, Any]) -> dict[str, Any]:
    return {"do": "open", "answer": shown}


def _pick(year: int, how: str = "select") -> dict[str, Any]:
    return {"do": "year", "year": year, "how": how}


def _answer(body: dict[str, Any]) -> dict[str, Any]:
    return {"do": "answer", "status": 200, "body": body, "last": False}


def test_a_click_on_a_year_s_row_picks_it() -> None:
    """A click on a row of the route's table picks its year, as part 1's table does: the formulas
    and the row's mark follow, and no request goes."""
    trace = _drive([_open(revenue.HIGH_GROWTH), _pick(7, "row")])
    opened, clicked = trace
    assert opened["formulas"]["year"] == 4 and opened["formulas"]["picked"] == [4]
    assert clicked["fetched"] == []
    assert clicked["valuation"]["year"] == 7 and clicked["formulas"]["year"] == 7
    assert clicked["formulas"]["picked"] == [7]
    assert set(clicked["formulas"]["labels"]) == {"Year 7", "Year 10"}


def test_a_trial_that_turns_the_value_keeps_the_panel_and_the_year() -> None:
    """DOLLAR_RAMP, refused, with year 7 picked; a trial whose answer is valued, then one whose
    answer is refused again: the panel stays, the sentence of a value not above zero is there,
    gone, there, and the year stays 7."""
    trace = _drive(
        [
            _open(revenue.DOLLAR_RAMP),
            _pick(7),
            {"do": "type", "tag": "margin.target", "text": "30"},
            {"do": "blur", "tag": "margin.target"},
            _answer(revenue.HIGH_GROWTH),
            {"do": "type", "tag": "margin.target", "text": "25"},
            {"do": "blur", "tag": "margin.target"},
            _answer(revenue.DOLLAR_RAMP),
        ]
    )
    picked, valued, refused = trace[1], trace[4], trace[7]
    for seen in (picked, valued, refused):
        assert seen["formulas"] is not None
        assert seen["formulas"]["year"] == 7 and seen["valuation"]["year"] == 7
        assert seen["formulas"]["picked"] == [7]
    assert NOT_ABOVE_ZERO in picked["formulas"]["said"]
    assert NOT_ABOVE_ZERO not in valued["formulas"]["said"]
    assert NOT_ABOVE_ZERO in refused["formulas"]["said"]
    assert trace[3]["fetched"][0][1] == "/api/companies/HGCO/valuation/trial"


def test_a_stage_change_with_year_12_picked_draws_year_10() -> None:
    """MATURE, a runway of 20, with year 12 picked; a trial of High Growth answers a record of ten
    years: the panel draws year 10, the last, and the tab's year follows."""
    tried = copy.deepcopy(revenue.HIGH_GROWTH)
    tried["symbol"] = answers.MATURE["symbol"]
    trace = _drive(
        [
            _open(answers.MATURE),
            _pick(12),
            {"do": "choose", "tag": "phase", "value": "High Growth"},
            _answer(tried),
        ]
    )
    picked, out, landed = trace[1:]
    assert picked["formulas"]["year"] == 12 and out["formulas"]["year"] == 12
    assert landed["formulas"]["year"] == 10 and landed["formulas"]["picked"] == [10]
    assert landed["valuation"]["year"] == 10
    assert landed["formulas"]["labels"] == ["Year 10"]


def test_a_panel_with_no_years_leaves_the_picked_year_alone() -> None:
    """Review Focus 1: NO_PEERS, a panel with no years, shows no select, no table and no link, and
    the tab's picked year stays 4; a trial of Mature Growth answering MATURE under its ticker
    draws the select at year 4, not at year 0 or 1, and picks nothing."""
    mature = copy.deepcopy(answers.MATURE)
    mature["symbol"] = revenue.NO_PEERS["symbol"]
    trace = _drive(
        [
            _open(revenue.NO_PEERS),
            {"do": "choose", "tag": "phase", "value": "Mature Growth"},
            _answer(mature),
        ]
    )
    shown, out, landed = trace
    for seen in (shown, out):
        formulas = seen["formulas"]
        assert formulas is not None and formulas["year"] is None
        assert (formulas["picked"], formulas["table"], formulas["toggle"]) == ([], False, "")
        assert formulas["labels"] == [] and seen["valuation"]["year"] == 4
        assert any(words.startswith(CANNOT) for words in formulas["said"])
    assert landed["formulas"]["year"] == 4 and landed["formulas"]["picked"] == [4]
    assert landed["valuation"]["year"] == 4 and landed["formulas"]["table"] is True
