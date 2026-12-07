"""The Valuation tab's formulas panel on the revenue-growth route, for High Growth and Young Growth
(spec 2026-12-07 valuation tab part 2, 5.3, 5.6 and 6): the ten steps from the revenue of year 1
to the value a share and the table of the years, which company_valuation_revenue.js registers in
the frame of company_valuation_steps.js. Read as the tree ``companyPage.valuationSteps`` returns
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


def test_the_answers_are_the_engine_s_records() -> None:
    """Each answer carries its record as the server writes it: the route, the ten years in a list,
    and the reviewed value the record's where it is valued, else none with the refusal."""
    for shown in revenue.ALL:
        s = shown["steps"]
        assert s["route"] == "revenue-growth"
        assert isinstance(s["years"], list) and len(s["years"]) == s["runway"] == 10
        if s["valued"]:
            assert shown["value"]["reviewed"] == s["value"] > 0
        else:
            assert shown["value"]["reviewed"] is None and s["value"] <= 0
            assert shown["value"]["refusal"] == "value not positive under the reinvestment charge"
    assert revenue.IN_SEK["steps"]["currency"] == "SEK"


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


# ------------------------------------------------------------------- step 2, the year's line


def test_step_2_s_year_line_of_each_source() -> None:
    """Year 1 step 1's; year 2 the analysts'; year 3 held, the growth of year 2; year 4 the growth
    held after year 3; year 7 on the fade, its arithmetic."""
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


# ---------------------------------------------------------------- every answer, every line


SYMBOLS = re.compile(r"(?<![\w*])(r|g_T|K|N|d|EBIT|NOPAT|FCFF|NCAV)(?![\w*])|m\*|π")
MINUS_ZERO = re.compile(rf"−(\$|[A-Z]{{3}}{NBSP})?0(\.0+)?(?![\d.,])")


# the module's answers by name, for test ids that are the same in every worker
NAMES = [
    name
    for name in dir(revenue)
    if name.isupper() and any(getattr(revenue, name) is shown for shown in revenue.ALL)
]


@pytest.mark.parametrize("year", [1, 4, 10])
@pytest.mark.parametrize("name", NAMES)
def test_no_figure_reads_minus_zero_and_no_symbol_of_the_method_stands_in_a_line(
    name: str, year: int
) -> None:
    """No "−$0M", "−0.0%" or "−0M" in any line of any answer's panel, no symbol of the method as
    a word, no word of a missing figure, and a figure on each side of each sign."""
    assert len(NAMES) == len(revenue.ALL)
    steps = _steps(getattr(revenue, name), year)
    assert len(steps) == 10
    for _, lines in steps:
        for _, words in lines:
            assert not MINUS_ZERO.search(words), words
            assert not SYMBOLS.search(words), words
            for missing in ("None", "null", "NaN", "undefined", "Infinity", "—"):
                assert missing not in words, words
            assert not re.search(r"[(][ )]|[×÷+−=] [)=×÷]| [×÷+=]$", words), words


def test_the_minus_zero_check_reads_what_it_should() -> None:
    for words in ("−$0M", "−0.0%", "−0M", f"−SEK{NBSP}0.00", "a −$0.00 b"):
        assert MINUS_ZERO.search(words), words
    for words in ("−$0.05", "−10.0%", "−$1,000M", "$0M", "−0.5%"):
        assert not MINUS_ZERO.search(words), words
    for words in ("NTM revenue", "debt", "the terminal return", "year 10's"):
        assert not SYMBOLS.search(words), words
    for words in ("r + g", "1 − d", "m* =", "π", "EBIT × 2"):
        assert SYMBOLS.search(words), words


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
