"""The Valuation tab's formulas panel and Warnings panel (spec 2026-12-05 valuation tab, 5.10, 6.4
and 6.5): read as the trees ``companyPage.valuationSteps`` and ``companyPage.valuationWarnings``
return (company.js, company_valuation.js and company_valuation_steps.js run in node after the
bundle and app.js, ``support.page``), and the picked year and the table's open state driven
through ``valuation.mjs``.

Each line is a step's sentence, or a label, Formula, Numbers or Year n, with its words; every
number in it is a field of the answer's steps record, written as the tab writes it. The expected
lines below are built from the same record with the page's formats, so a test reads the words
exactly and the figures from the record; the formats and the panel's readers are
``support.valuation_panel``'s, which the tests of the other routes' words share. The answers are
``support.valuation_answers``' made-up companies, one for each case the words cover. Every
company, figure and sentence is invented.

The panel's frame also draws a route a second script registers (spec 2026-12-07 valuation tab
part 2, 6): a stub route, which a test writes as one more script, holds the frame's part."""

import copy
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from support import valuation_answers as answers
from support.page import BUNDLE, NODE, STATIC, classed, elements, node, text
from support.valuation_panel import NBSP, SCRIPTS, classes, dec2, money, pct, shares, total
from support.valuation_panel import panel as _panel
from support.valuation_panel import read as _read
from support.valuation_panel import step as _step

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

DRIVER = Path(__file__).parent / "valuation.mjs"
TRIAL = "/api/companies/CRVN/valuation/trial"
TITLES = [
    "1. Earnings of year 1",
    "2. Earnings growth of each year",
    "3. Earnings of each year",
    "4. Return on new capital of each year",
    "5. Cash to owners of each year",
    "6. Value today of each year’s cash",
    "7. Value of the years after the runway",
    "8. Value a share",
]
COLUMNS = [
    "Year",
    "Earnings growth",
    "Earnings",
    "Revenue growth, next year",
    "Return on new capital",
    "Kept for growth",
    "Cash to owners",
    "Value today",
]
ROUNDED = "The page rounds each figure it shows. The calculation uses the figures in full."
MG_KEEPS = (
    "The company keeps the part of the earnings that pays for the next year’s revenue growth. "
    "The revenue growth takes the path of step 2 from its own year-3 figure. The owners get the "
    "rest."
)
MG_GROWTH = (
    "Years 2 and 3 take the analysts’ growth. Years 4 to 8 fall in equal steps from the growth of "
    "year 3 to the long-term growth. The later years grow at the long-term growth."
)
FADE = "long-term growth + (growth of year 3 − long-term growth) × (8 − year) ÷ 5"
WIDE_RULE = (
    "terminal return, Wide moat = the return on new capital, at least the hurdle rate, at most "
    "the hurdle rate + 4 points"
)
KEPT = "kept for growth = revenue growth of the next year ÷ return on new capital"
CASH = "cash to owners = earnings × (1 − kept for growth)"


# --------------------------------------------------------------------------------- reading


def _years(shown: dict[str, Any]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = shown["steps"]["years"]
    return found


def _names(shown: dict[str, Any]) -> list[str]:
    return [title for title, _ in _read(_panel(shown))]


# ----------------------------------------------------------------------- Mature Growth, whole


def test_the_eight_steps_with_year_4_picked() -> None:
    """MATURE, a Wide moat whose return is 14.0% in every year: the mockup's eight titles in
    order, each yearly line labelled Year 4 with year 4's figures from the record, each result
    the record's figure, and the last step's result the Value panel's headline figure."""
    shown = answers.MATURE
    s = shown["steps"]
    one = s["year1"]
    y = _years(shown)
    y3, y4 = y[2], y[3]
    last = y[-1]
    expected = [
        (
            "1. Earnings of year 1",
            [
                (
                    "Formula",
                    (
                        "(NTM earnings a share − one-time item − mid-cycle correction) × diluted "
                        "shares"
                    ),
                ),
                (
                    "Numbers",
                    f"({money(one['ntmEps'])} − $0.42 − $0.00) × 12,368M = {total(one['earnings'])}",
                ),
            ],
        ),
        (
            "2. Earnings growth of each year",
            [
                ("", MG_GROWTH),
                ("Formula", FADE),
                ("Year 4", f"6.0% + (10.0% − 6.0%) × (8 − 4) ÷ 5 = {pct(y4['growth'])}"),
            ],
        ),
        (
            "3. Earnings of each year",
            [
                ("Formula", "earnings of the year before × (1 + earnings growth)"),
                (
                    "Year 4",
                    f"{total(y3['earnings'])} × (1 + {pct(y4['growth'])}) = {total(y4['earnings'])}",
                ),
            ],
        ),
        (
            "4. Return on new capital of each year",
            [
                ("", "The return is 14.0% in every year."),
                ("Formula", WIDE_RULE),
                ("Numbers", "14.0%, at least 10.0%, at most 10.0% + 4.0% = 14.0%"),
            ],
        ),
        (
            "5. Cash to owners of each year",
            [
                ("", MG_KEEPS),
                ("Formula", "revenue growth of year 5"),
                (
                    "Year 4",
                    f"6.0% + (10.5% − 6.0%) × (8 − 5) ÷ 5 = {pct(y4['paidGrowth'])}",
                ),
                ("Formula", KEPT),
                ("Year 4", f"{pct(y4['paidGrowth'])} ÷ 14.0% = {pct(y4['kept'])}"),
                ("Formula", CASH),
                (
                    "Year 4",
                    f"{total(y4['earnings'])} × (1 − {pct(y4['kept'])}) = {total(y4['cash'])}",
                ),
            ],
        ),
        (
            "6. Value today of each year’s cash",
            [
                ("Formula", "cash to owners ÷ (1 + hurdle rate) ^ year"),
                (
                    "Year 4",
                    f"{total(y4['cash'])} ÷ (1 + 10.0%) ^ 4 = {total(y4['valueToday'])}",
                ),
            ],
        ),
        (
            "7. Value of the years after the runway",
            [
                (
                    "Formula",
                    (
                        "multiple = (1 + terminal growth) × (1 − terminal growth ÷ terminal return) "
                        "÷ (hurdle rate − terminal growth)"
                    ),
                ),
                (
                    "Numbers",
                    "(1 + 3.0%) × (1 − 3.0% ÷ 14.0%) ÷ (10.0% − 3.0%) = "
                    + dec2(s["terminalMultiple"]),
                ),
                (
                    "Formula",
                    "value today = earnings of year 20 × multiple ÷ (1 + hurdle rate) ^ 20",
                ),
                (
                    "Numbers",
                    (
                        f"{total(last['earnings'])} × {dec2(s['terminalMultiple'])} ÷ (1 + 10.0%) ^ 20"
                        f" = {total(s['terminalToday'])}"
                    ),
                ),
            ],
        ),
        (
            "8. Value a share",
            [
                (
                    "Formula",
                    (
                        "(value today of the 20 years + value today after the runway) ÷ (diluted "
                        "shares + committed shares) + value outside the business"
                    ),
                ),
                (
                    "Numbers",
                    (
                        f"({total(s['yearsToday'])} + {total(s['terminalToday'])}) ÷ (12,368M + 0M)"
                        " + $0.00 = $307.24"
                    ),
                ),
            ],
        ),
    ]
    panel = _panel(shown)
    assert _read(panel) == expected
    assert [title for title, _ in expected] == TITLES
    # each result in its own element, which the styles set in ink at weight 600; the last step's
    # the Value panel's headline figure
    results = [text(b) for b in elements(panel) if b.get("type") == "b"]
    assert results[0] == total(one["earnings"]) and results[-1] == "$307.24"
    assert results[-1] == money(shown["value"]["reviewed"])
    for line in classed(panel, "app-valuation__numbers"):
        [result] = [b for b in elements(line) if b.get("type") == "b"] or [None]
        assert result is None or text(line).endswith(" = " + text(result))


def test_the_head_the_pick_and_the_last_line() -> None:
    """The panel's title and its link, "Hide the years" with the table open; the select above
    the steps with each year of the runway, year 4 picked, its label for a reader with no sight
    of the line; and the last line on rounding."""
    panel = _panel(answers.MATURE)
    [section] = [e for e in elements(panel) if e.get("type") == "section"]
    assert "app-company__panel" in classes(section)
    [title] = classed(panel, "app-company__paneltitle")
    assert text(title) == "How the value is calculated"
    [link] = classed(panel, "app-valuation__toggle")
    assert link["type"] == "button" and text(link) == "Hide the years"
    assert link["props"]["aria-expanded"] == "true"
    [pick] = classed(panel, "app-valuation__pick")
    assert text(pick).startswith("Each formula shows the numbers of year")
    assert text(pick).endswith("Click a year in the table to change it.")
    [select] = [e for e in elements(pick) if e.get("type") == "select"]
    assert select["props"]["value"] == 4 and select["props"]["aria-label"] == "Year of the numbers"
    options = [e for e in elements(select) if e.get("type") == "option"]
    assert [o["props"]["value"] for o in options] == list(range(1, 21))
    [rounded] = classed(panel, "app-valuation__rounded")
    assert text(rounded) == ROUNDED
    [body] = classed(panel, "app-valuation__calc")
    assert body["props"]["children"][-1] == rounded


def test_the_table_of_the_years() -> None:
    """The table (5.10): the eight columns, a row a year with the record's figures, the picked
    year's row marked, the row of the years after the runway with the multiple, and the total,
    which the years' value today and the row after the runway give (step 8)."""
    shown = answers.MATURE
    s = shown["steps"]
    panel = _panel(shown)
    [scroll] = classed(panel, "app-valuation__scroll")
    [table] = classed(scroll, "app-valuation__years")
    heads = [text(e) for e in elements(table) if e.get("type") == "th"]
    assert heads == COLUMNS
    rows = classed(table, "is-year")
    assert len(rows) == 20
    for row, y in zip(rows, s["years"], strict=True):
        cells = [text(e) for e in elements(row) if e.get("type") == "td"]
        growth = "—" if y["growth"] is None else pct(y["growth"])
        assert cells == [
            str(y["year"]),
            growth,
            total(y["earnings"]),
            pct(y["paidGrowth"]),
            pct(y["returnOnCapital"]),
            pct(y["kept"]),
            total(y["cash"]),
            total(y["valueToday"]),
        ]
    assert [text(row["props"]["children"][0]) for row in classed(table, "is-picked")] == ["4"]
    [after] = classed(table, "is-terminal")
    cells = [text(e) for e in elements(after) if e.get("type") == "td"]
    assert cells == [
        f"After year 20, × {dec2(s['terminalMultiple'])}",
        total(s["terminalValue"]),
        total(s["terminalToday"]),
    ]
    [summed] = classed(table, "is-sum")
    assert [text(e) for e in elements(summed) if e.get("type") == "td"] == [
        "Total",
        total(s["total"]),
    ]


def test_the_table_closed() -> None:
    """With the table closed, no table, the head's link "Show the years" and no word of a click
    in the table; the steps stand."""
    panel = _panel(answers.MATURE, opened=False)
    assert classed(panel, "app-valuation__years") == []
    [link] = classed(panel, "app-valuation__toggle")
    assert text(link) == "Show the years" and link["props"]["aria-expanded"] == "false"
    [pick] = classed(panel, "app-valuation__pick")
    assert text(pick) == "Each formula shows the numbers of year" + "".join(
        str(n) for n in range(1, 21)
    )
    assert len(classed(panel, "app-valuation__step")) == 8


def test_a_year_above_the_runway_shows_the_last_year() -> None:
    panel = _panel(answers.SHORT, year=12)
    [select] = [e for e in elements(panel) if e.get("type") == "select"]
    assert select["props"]["value"] == 5
    assert {label for _, lines in _read(panel) for label, _ in lines} == {
        "",
        "Formula",
        "Numbers",
        "Year 5",
    }


def test_year_1_and_the_last_year() -> None:
    """Year 1 has no growth and its earnings are step 1's; the last year pays for the terminal
    growth, after the runway, and its return is the terminal return."""
    shown = answers.WIDE
    y = _years(shown)
    first = _read(_panel(shown, 1))
    assert first[1][1][-1] == ("Year 1", "Year 1 is the first year. It has no growth.")
    assert first[2][1][-1] == ("Year 1", f"{total(y[0]['earnings'])}, from step 1")
    last = _read(_panel(shown, 20))
    assert last[3][1][-1] == ("Year 20", "21.4% + (13.0% − 21.4%) × (20 − 6) ÷ (20 − 6) = 13.0%")
    assert last[4][1][1:3] == [
        ("Formula", "revenue growth of year 21"),
        ("Year 20", "3.0%, the terminal growth: year 21 is after the runway"),
    ]


# ------------------------------------------------------------------------- step 1, the cases


def test_step_1_with_a_stock_pay_adjustment() -> None:
    shown = answers.STOCK_PAY
    one = shown["steps"]["year1"]
    assert _step(shown, 1) == [
        (
            "Formula",
            (
                "(NTM earnings a share − stock pay a share − one-time item − mid-cycle correction) × "
                "diluted shares"
            ),
        ),
        ("Numbers", f"($13.82 − $2.33 − $0.00 − $0.00) × 1,000M = {total(one['earnings'])}"),
    ]


def test_step_1_on_a_guided_figure() -> None:
    shown = answers.GUIDED
    one = shown["steps"]["year1"]
    assert _step(shown, 1) == [
        ("Formula", "(guided NTM earnings a share − mid-cycle correction) × diluted shares"),
        ("Numbers", f"($12.00 − $0.40) × 1,000M = {total(one['earnings'])}"),
    ]


# ------------------------------------------------------------------------- step 2, the cases


def test_step_2_with_the_long_term_growth_standing_in_for_year_2() -> None:
    """The analysts give no growth for year 2 and do for year 3: the opening names each year by
    its label in the record, then the fade from year 3's growth."""
    shown = answers.STAND_IN
    assert [y["growthSource"] for y in _years(shown)[1:4]] == ["stand-in", "analysts", "fade"]
    lines = _step(shown, 2, year=2)
    assert lines[0] == (
        "",
        (
            "The analysts give no growth for year 2, which grows at the long-term growth. Year 3 "
            "takes the analysts’ growth. Years 4 to 8 fall in equal steps from the growth of year "
            "3 to the long-term growth. The later years grow at the long-term growth."
        ),
    )
    assert lines[-1] == (
        "Year 2",
        "5.3%, the long-term growth: the analysts give no growth for year 2",
    )
    assert _step(shown, 2, year=3)[-1] == (
        "Year 3",
        "10.0%, the earnings growth of year 3 in the inputs",
    )
    assert _step(shown, 2, year=12)[-1] == ("Year 12", "5.3%, the long-term growth")


def test_step_2_with_the_long_term_growth_standing_in_for_year_3() -> None:
    """The analysts give growth for year 2 and none for year 3: year 3 grows at the long-term
    growth, so no year fades, and the later years grow at it too; no fade's formula."""
    shown = answers.STAND_IN_3
    y = _years(shown)
    assert [x["growthSource"] for x in y[1:4]] == ["analysts", "stand-in", "long-term"]
    assert not any(x["growthSource"] == "fade" for x in y)
    assert _step(shown, 2, year=3) == [
        (
            "",
            (
                "Year 2 takes the analysts’ growth. The analysts give no growth for year 3, which "
                "grows at the long-term growth. The later years grow at the long-term growth."
            ),
        ),
        ("Year 3", "6.0%, the long-term growth: the analysts give no growth for year 3"),
    ]
    assert _step(shown, 2, year=2)[-1] == (
        "Year 2",
        "12.0%, the earnings growth of year 2 in the inputs",
    )


def test_step_2_with_the_long_term_growth_standing_in_for_years_2_and_3() -> None:
    shown = answers.STAND_IN_BOTH
    y = _years(shown)
    assert [x["growthSource"] for x in y[1:4]] == ["stand-in", "stand-in", "long-term"]
    assert _step(shown, 2) == [
        (
            "",
            (
                "The analysts give no growth for years 2 and 3, which grow at the long-term growth. "
                "The later years grow at the long-term growth."
            ),
        ),
        ("Year 4", "6.0%, the long-term growth"),
    ]


def test_step_2_with_no_year_that_fades() -> None:
    """Year 3's growth at or below the long-term growth: no year fades, so no fade's formula."""
    shown = answers.NO_FADE
    assert not any(y["growthSource"] == "fade" for y in _years(shown))
    assert _step(shown, 2) == [
        (
            "",
            "Years 2 and 3 take the analysts’ growth. The later years grow at the long-term growth.",
        ),
        ("Year 4", "6.0%, the long-term growth"),
    ]


def test_step_2_on_a_runway_of_5() -> None:
    """The fade's years in the table are 4 and 5: the sentence names them, and the year the fade
    reaches the long-term growth, which the runway does not hold; no later year."""
    shown = answers.SHORT
    y = _years(shown)
    assert [x["growthSource"] for x in y] == ["first", "analysts", "analysts", "fade", "fade"]
    assert _step(shown, 2) == [
        (
            "",
            (
                "Years 2 and 3 take the analysts’ growth. Years 4 and 5 fall in equal steps from the "
                "growth of year 3 toward the long-term growth, which the fade reaches in year 8."
            ),
        ),
        ("Formula", FADE),
        ("Year 4", f"6.0% + (10.0% − 6.0%) × (8 − 4) ÷ 5 = {pct(y[3]['growth'])}"),
    ]
    assert _step(shown, 2, year=5)[-1] == (
        "Year 5",
        f"6.0% + (10.0% − 6.0%) × (8 − 5) ÷ 5 = {pct(y[4]['growth'])}",
    )


# ------------------------------------------------------------------------- step 4, the cases


def test_step_4_held_then_falling_on_a_wide_moat() -> None:
    shown = answers.WIDE
    y = _years(shown)
    rule = [
        (
            "",
            (
                "The return holds at the input’s 21.4% while the next year’s growth is above the "
                "long-term growth: through year 6. Then it falls in a straight line to the terminal "
                "return in year 20."
            ),
        ),
        ("Formula", WIDE_RULE),
        ("Numbers", "21.4%, at least 9.0%, at most 9.0% + 4.0% = 13.0%"),
        ("Formula", "return + (terminal return − return) × (year − 6) ÷ (20 − 6)"),
    ]
    assert _step(shown, 4) == [*rule, ("Year 4", "21.4%: the return holds through year 6")]
    assert _step(shown, 4, year=12) == [
        *rule,
        (
            "Year 12",
            f"21.4% + (13.0% − 21.4%) × (12 − 6) ÷ (20 − 6) = {pct(y[11]['returnOnCapital'])}",
        ),
    ]


def test_step_4_with_a_hold_of_0() -> None:
    """No year whose next growth is above the long-term growth: the return falls from year 1. On
    a Narrow moat the terminal return is the hurdle rate, one sentence and no pair."""
    shown = answers.HOLD_0
    y = _years(shown)
    assert shown["steps"]["holdYears"] == 0
    assert _step(shown, 4) == [
        ("", "The return falls in a straight line from year 1 to the terminal return in year 10."),
        ("", "On a Narrow moat the terminal return is the hurdle rate, 9.0%."),
        ("Formula", "return + (terminal return − return) × (year − 0) ÷ (10 − 0)"),
        (
            "Year 4",
            f"15.0% + (9.0% − 15.0%) × (4 − 0) ÷ (10 − 0) = {pct(y[3]['returnOnCapital'])}",
        ),
    ]


def test_step_4_rising_to_a_terminal_return_above_the_runway_return() -> None:
    """A runway return of 7.0% under the terminal return of 9.0%: after the hold the line rises
    to the terminal return, and on Mature Stable it rises from year 1."""
    shown = answers.RISING
    y = _years(shown)
    assert y[0]["returnOnCapital"] < y[-1]["returnOnCapital"]
    lines = _step(shown, 4, year=8)
    assert lines[0] == (
        "",
        (
            "The return holds at the input’s 7.0% while the next year’s growth is above the "
            "long-term growth: through year 6. Then it rises in a straight line to the terminal "
            "return in year 10."
        ),
    )
    assert lines[-1] == (
        "Year 8",
        f"7.0% + (9.0% − 7.0%) × (8 − 6) ÷ (10 − 6) = {pct(y[7]['returnOnCapital'])}",
    )
    stable = answers.STABLE_RISING
    assert _step(stable, 4)[0] == (
        "",
        "The return rises in a straight line from year 1 to the terminal return in year 10.",
    )


def test_step_4_with_one_return_in_every_year() -> None:
    assert _step(answers.ONE_RETURN, 4) == [
        ("", "The return is 9.0% in every year."),
        ("", "On a Narrow moat the terminal return is the hurdle rate, 9.0%."),
    ]


def test_step_4_with_no_moat_on_a_runway_of_5() -> None:
    lines = _step(answers.SHORT, 4)
    assert ("", "With no moat the terminal return is the hurdle rate, 9.0%.") in lines


def test_step_4_and_5_where_no_return_applies() -> None:
    """A year whose return is null: growth needs no new capital, and nothing is kept."""
    shown = answers.NULL_RETURN
    y4 = _years(shown)[3]
    assert y4["returnOnCapital"] is None and y4["kept"] == 0.0
    assert _step(shown, 4)[-1] == ("Year 4", "No return applies: growth needs no new capital.")
    five = _step(shown, 5)
    assert five[4] == ("Year 4", "0.0%: no return applies, growth needs no new capital.")
    assert five[6] == ("Year 4", f"{total(y4['earnings'])} × (1 − 0.0%) = {total(y4['cash'])}")
    [table] = classed(_panel(shown), "app-valuation__years")
    fourth = classed(table, "is-year")[3]
    assert [text(e) for e in elements(fourth) if e.get("type") == "td"][4] == "—"


def test_step_4_on_a_wide_moat_with_the_charge_off() -> None:
    """The charge off: the terminal return is the cap, the hurdle rate plus the record's spread."""
    shown = answers.WIDE_OFF
    assert shown["steps"]["runwayReturn"] is None and shown["steps"]["wideBasis"] is None
    assert _step(shown, 4) == [
        ("", "The return is 13.0% in every year."),
        (
            "",
            (
                "The company’s new capital earned no usable return, so the terminal return is the "
                "most the moat’s rule allows."
            ),
        ),
        ("Formula", "terminal return, Wide moat = the hurdle rate + 4 points"),
        ("Numbers", "9.0% + 4.0% = 13.0%"),
    ]


def test_step_4_on_a_wide_moat_whose_measure_is_below_the_hurdle_rate() -> None:
    """The runway takes the hurdle rate, the floor; the moat's rule reads the measure below it,
    the record's ``wideBasis``, not the runway return."""
    assert _step(answers.FLOORED, 4) == [
        ("", "The return is 9.0% in every year."),
        (
            "",
            (
                "The return on new capital measured 7.2%, below the hurdle rate, so the runway years "
                "take the hurdle rate."
            ),
        ),
        (
            "Formula",
            (
                "terminal return, Wide moat = the return on new capital as measured, at least the "
                "hurdle rate, at most the hurdle rate + 4 points"
            ),
        ),
        ("Numbers", "7.2%, at least 9.0%, at most 9.0% + 4.0% = 9.0%"),
    ]


def test_step_4_on_a_wide_moat_with_too_few_years_of_returns() -> None:
    assert _step(answers.WIDE_FEW, 4) == [
        ("", "The return is 9.0% in every year."),
        (
            "",
            (
                "The company has too few years of returns on capital for the moat’s rule, so the "
                "terminal return is the hurdle rate, 9.0%."
            ),
        ),
    ]


def test_the_wide_moat_s_spread_is_the_record_s() -> None:
    shown = copy.deepcopy(answers.WIDE)
    shown["steps"]["wideSpread"] = 0.055
    lines = _step(shown, 4)
    assert lines[1] == ("Formula", WIDE_RULE.replace("4 points", "5.5 points"))
    assert lines[2] == ("Numbers", "21.4%, at least 9.0%, at most 9.0% + 5.5% = 13.0%")


# ------------------------------------------------------------------------- step 5, the cases


def test_step_5_with_the_charge_off() -> None:
    shown = answers.CHARGE_OFF
    y4 = _years(shown)[3]
    lines = _step(shown, 5)
    assert lines[0] == (
        "",
        (
            "The company keeps nothing in years 1 to 9: its new capital earned no usable return. "
            "Year 10 pays for the terminal growth."
        ),
    )
    assert lines[4] == ("Year 4", "0.0%: the company keeps nothing in year 4.")
    assert lines[6] == ("Year 4", f"{total(y4['earnings'])} × (1 − 0.0%) = {total(y4['cash'])}")
    last = _years(shown)[-1]
    assert _step(shown, 5, year=10)[4] == (
        "Year 10",
        f"3.0% ÷ 9.0% = {pct(last['kept'])}",
    )


def test_step_5_with_the_earnings_step_standing_in_for_a_revenue_step() -> None:
    shown = answers.PAID_STAND_IN
    assert _step(shown, 5, year=2)[2] == (
        "Year 2",
        "8.0%, the earnings growth of year 3: the analysts give no usable revenue growth for it",
    )
    assert _step(shown, 5, year=1)[2] == (
        "Year 1",
        "12.0%, the revenue growth of year 2 in the inputs",
    )


def test_step_5_where_a_year_pays_out_less_than_nothing() -> None:
    shown = answers.PAYS_OUT_LESS
    y4, y6 = _years(shown)[3], _years(shown)[5]
    assert y4["cash"] < 0 < y6["cash"]
    lines = _step(shown, 5)
    assert lines[-2] == (
        "Year 4",
        f"{total(y4['earnings'])} × (1 − {pct(y4['kept'])}) = {total(y4['cash'])}",
    )
    assert lines[-1] == (
        "",
        "The growth of year 5 costs more than year 4 earns. The owners pay the difference.",
    )
    assert _step(shown, 5, year=6)[-1][0] == "Year 6"


# ------------------------------------------------------------------------------------ step 7


def test_step_7_reads_the_terminal_return_not_the_runway_return() -> None:
    """WIDE, whose runway return of 21.4% is not its terminal return of 13.0%: the multiple
    divides by the terminal return."""
    shown = answers.WIDE
    s = shown["steps"]
    last = _years(shown)[-1]
    assert (s["runwayReturn"], s["terminalReturn"]) == (0.214, 0.13)
    assert dec2(s["terminalMultiple"]) == "13.21"
    assert _step(shown, 7)[1:4:2] == [
        ("Numbers", "(1 + 3.0%) × (1 − 3.0% ÷ 13.0%) ÷ (9.0% − 3.0%) = 13.21"),
        (
            "Numbers",
            f"{total(last['earnings'])} × 13.21 ÷ (1 + 9.0%) ^ 20 = {total(s['terminalToday'])}",
        ),
    ]


# ------------------------------------------------------------------ step 8, another currency


def test_step_8_of_a_company_in_another_currency() -> None:
    """The value a share in the reporting currency, then in US dollars at the record's rate: the
    page writes a currency's code and no thousands separator (ruling R2)."""
    shown = answers.EUROS
    s = shown["steps"]
    one = s["year1"]
    assert s["currency"] == "EUR" and s["fxRate"] == 0.9254
    assert _step(shown, 1)[1] == (
        "Numbers",
        f"({money(one['ntmEps'], 'EUR')} − EUR{NBSP}0.00 − EUR{NBSP}2.15) × "
        f"{shares(s['dilutedShares'])} = " + total(one["earnings"], "EUR"),
    )
    eight = _step(shown, 8)
    assert eight[1][1].endswith(" = " + money(s["valueInCurrency"], "EUR"))
    assert eight[2:] == [
        ("Formula", "value a share in US dollars = value a share ÷ exchange rate"),
        ("Numbers", f"{money(s['valueInCurrency'], 'EUR')} ÷ 0.9254 = $1495.16"),
    ]
    assert money(s["value"]) == "$1495.16" == money(shown["value"]["reviewed"])


def test_a_currency_s_code_and_its_digits_never_break_apart() -> None:
    """In the formulas panel and in the table, a currency's code holds to its digits by a space
    that does not break: "EUR 1383.62" stays on one line in a narrow column."""
    panel = _panel(answers.EUROS)
    lines = [text(e) for e in classed(panel, "app-valuation__numbers")]
    [table] = classed(panel, "app-valuation__years")
    cells = [text(e) for e in elements(table) if e.get("type") == "td"]
    # steps 1, 3, 5, 6 and 7 a line each, step 8 two; each year's earnings, cash and value today,
    # the two figures after the runway and the total
    assert sum(f"EUR{NBSP}" in words for words in lines) == 7
    assert sum(f"EUR{NBSP}" in words for words in cells) == 3 * 20 + 2 + 1
    for words in lines + cells:
        assert "EUR " not in words, words


# ------------------------------------------------------------------------------ Mature Stable


def test_mature_stable_s_own_steps() -> None:
    """Mature Stable's path: earnings in the code's order, each stage's figure; the terminal
    growth in every year; the return falling from year 1; the growth paid for the terminal
    growth; and the no-growth value."""
    shown = answers.STABLE
    s = shown["steps"]
    one = s["year1"]
    y = _years(shown)
    found = _read(_panel(shown))
    assert [title for title, _ in found] == [
        "1. Earnings",
        "2. Earnings growth of each year",
        "3. Earnings of each year",
        "4. Return on new capital of each year",
        *TITLES[4:],
    ]
    assert found[0][1] == [
        ("Formula", "trailing net income − one-time items a share × diluted shares"),
        ("Numbers", f"$3,400M − $0.30 × 1,000M = {total(one['afterOneTime'])}"),
        ("Formula", "× median margin ÷ trailing margin"),
        (
            "Numbers",
            f"{total(one['afterOneTime'])} × 20.0% ÷ 32.0% = {total(one['afterMargin'])}",
        ),
        ("Formula", "− mid-cycle correction × diluted shares"),
        ("Numbers", f"{total(one['afterMargin'])} − $0.20 × 1,000M = {total(one['earnings'])}"),
    ]
    assert found[1][1] == [
        ("", "Year 1 is the earnings as they are. Every later year grows at the terminal growth."),
    ]
    assert found[2][1][-1] == (
        "Year 4",
        f"{total(y[2]['earnings'])} × (1 + 3.0%) = {total(y[3]['earnings'])}",
    )
    assert found[3][1] == [
        ("", "The return falls in a straight line from year 1 to the terminal return in year 10."),
        ("", "On a Narrow moat the terminal return is the hurdle rate, 9.0%."),
        ("Formula", "return + (terminal return − return) × (year − 0) ÷ (10 − 0)"),
        (
            "Year 4",
            f"16.0% + (9.0% − 16.0%) × (4 − 0) ÷ (10 − 0) = {pct(y[3]['returnOnCapital'])}",
        ),
    ]
    assert found[4][1][:5] == [
        (
            "",
            (
                "The company keeps the part of the earnings that pays for the next year’s growth. "
                "The owners get the rest."
            ),
        ),
        ("Formula", "growth of year 5"),
        ("Year 4", "3.0%, the terminal growth"),
        ("Formula", "kept for growth = growth of the next year ÷ return on new capital"),
        ("Year 4", f"3.0% ÷ {pct(y[3]['returnOnCapital'])} = {pct(y[3]['kept'])}"),
    ]
    assert _step(shown, 5, year=10)[1:3] == [
        ("Formula", "growth of year 11"),
        ("Year 10", "3.0%, the terminal growth: year 11 is after the runway"),
    ]
    assert found[7][1][-2:] == [
        ("Formula", "no-growth value a share = earnings ÷ hurdle rate ÷ shares"),
        (
            "Numbers",
            f"{total(one['earnings'])} ÷ 9.0% ÷ (1,000M + 0M) = {money(s['noGrowthValue'])}",
        ),
    ]
    assert found[7][1][1][1].endswith(" = " + money(s["value"]))
    [table] = classed(_panel(shown), "app-valuation__years")
    heads = [text(e) for e in elements(table) if e.get("type") == "th"]
    assert heads == [*COLUMNS[:3], "Growth, next year", *COLUMNS[4:]]


def test_mature_stable_with_neither_stage_of_its_earnings() -> None:
    shown = answers.STABLE_PLAIN
    one = shown["steps"]["year1"]
    assert _step(shown, 1) == [
        ("Formula", "trailing net income − one-time items a share × diluted shares"),
        ("Numbers", f"$3,400M − $0.30 × 1,000M = {total(one['earnings'])}"),
    ]


def test_mature_stable_with_the_charge_off() -> None:
    shown = copy.deepcopy(answers.STABLE)
    shown["steps"] = answers.steps_record(
        year1=answers.stable_year1(),
        route=answers.MS,
        moat="Narrow",
        runway=10,
        runway_return=None,
        terminal_return=0.09,
        diluted=answers.STABLE_SHARES,
    )
    lines = _step(shown, 5)
    assert lines[0] == (
        "",
        (
            "The company keeps nothing in years 1 to 9: its new capital earned no usable return. "
            "Year 10 pays for the terminal growth."
        ),
    )
    assert lines[4] == ("Year 4", "0.0%: the company keeps nothing in year 4.")


# --------------------------------------------------------------------------- no method symbol


VALUED = [
    name
    for name in dir(answers)
    if isinstance(getattr(answers, name), dict) and getattr(answers, name).get("steps")
]


@pytest.mark.parametrize("name", VALUED)
def test_no_symbol_of_the_method_stands_in_a_line(name: str) -> None:
    """No r, g_T, K or N in any line of any answer's panel, at year 1, 4 and the last year, and
    no word of a missing figure."""
    shown = getattr(answers, name)
    for year in (1, 4, shown["steps"]["runway"]):
        for _, lines in _read(_panel(shown, year)):
            for _, words in lines:
                assert not re.search(r"\b(r|g_T|g|K|N|T|R)\b", words), words
                for missing in ("None", "null", "NaN", "undefined", "—"):
                    assert missing not in words, words


# ------------------------------------------------------------------------- no steps, warnings


def test_no_steps_no_panel() -> None:
    assert node("companyPage.valuationSteps", [None, 4, True, None, []], *SCRIPTS) is None
    trace = _drive([{"do": "open", "answer": answers.REFUSED}])
    assert trace[-1]["formulas"] is None
    assert trace[-1]["warnings"] == ["ROIC on 7 years"]


def test_the_warnings_panel() -> None:
    """Each flag its word and its sentence, the panel's title alone in its head; no panel with
    no flag."""
    flags = [
        {"code": "value-spread", "word": "Value spread", "sentence": "The value ranges widely."},
        {"code": "new-shares", "word": "New shares", "sentence": "New shares were issued."},
    ]
    panel = node("companyPage.valuationWarnings", [flags], *SCRIPTS)
    [title] = classed(panel, "app-company__paneltitle")
    assert text(title) == "Warnings"
    [head] = classed(panel, "app-company__panelhead")
    assert text(head) == "Warnings"
    items = [e for e in elements(panel) if e.get("type") == "li"]
    assert [[text(p) for p in elements(li) if p.get("type") == "p"] for li in items] == [
        ["Value spread", "The value ranges widely."],
        ["New shares", "New shares were issued."],
    ]
    assert [classes(p)[0] for p in elements(items[0]) if p.get("type") == "p"] == [
        "body",
        "caption",
    ]
    assert node("companyPage.valuationWarnings", [[]], *SCRIPTS) is None
    assert node("companyPage.valuationWarnings", [None], *SCRIPTS) is None


# ------------------------------------------------------------ a route a second script registers

# A route's words as a second script registers them (spec 2026-12-07 valuation tab part 2, 6),
# built with the first script's line helpers: a sentence on the context the frame hands it, one
# step whose numbers bracket a negative figure, and a table, which it gives in every case so a
# test sees the frame leave it out.
STUB = """(function () {
  'use strict';
  var h = React.createElement;
  var C = FairbandPage.companyPage;
  var L = C.valuationLines;
  C.valuationRoutes.stub = function (c) {
    var s = c.s;
    return {
      title: 'What the stub needs',
      lines: [
        L.said('Year ' + c.y + ' picked: ' +
          (c.yr === null ? 'no year' : 'year ' + c.yr.year + ' of the record') + '.'),
        L.step(1, 'The stub’s step', [
          L.formula('revenue × ' + c.name('margin.target')),
          L.numbers(c.label, [c.f.total(s.revenue) + ' × ' + L.par(c.f.pct(s.margin)),
            c.f.total(s.profit)])
        ])
      ],
      table: h('table', { className: 'stub-years' })
    };
  };
})();
"""
STUB_STEP = "1. The stub’s step"
STUB_FORMULA = ("Formula", "revenue × target margin")
STUB_NUMBERS = "$12,400M × (−5.0%) = −$620M"


def _stub(tmp_path: Path) -> tuple[Path, ...]:
    """The panel's scripts and, after them, the stub route's, written to ``tmp_path``."""
    script = tmp_path / "stub_route.js"
    script.write_text(STUB, encoding="utf-8")
    return (*SCRIPTS, script)


def _stubbed(years: int) -> dict[str, Any]:
    """An answer whose record is the stub route's with ``years`` years, and the row that names
    its input."""
    return {
        "steps": {
            "route": "stub",
            "years": [{"year": n} for n in range(1, years + 1)],
            "runway": 10,
            "currency": "USD",
            "fxRate": 1,
            "revenue": 12_400e6,
            "margin": -0.05,
            "profit": -620e6,
        },
        "inputs": [{"tag": "margin.target", "name": "Target margin"}],
    }


def test_a_registered_route_draws_in_the_panel_s_frame(tmp_path: Path) -> None:
    """The stub's title in the head, its lines in the list in order, on the context the frame
    builds with year 4 picked; the select above them with the record's ten years, year 4 picked;
    the link "Hide the years" and the stub's table, which the closed panel leaves out; the last
    line on rounding."""
    scripts = _stub(tmp_path)
    drawn = _panel(_stubbed(10), scripts=scripts)
    [section] = [e for e in elements(drawn) if e.get("type") == "section"]
    assert classes(section) == ["app-company__panel", "app-valuation__formulas"]
    [title] = classed(drawn, "app-company__paneltitle")
    assert text(title) == "What the stub needs"
    [listed] = classed(drawn, "app-valuation__list")
    sentence, stepped = listed["props"]["children"]
    assert "app-valuation__steptext" in classes(sentence)
    assert text(sentence) == "Year 4 picked: year 4 of the record."
    assert "app-valuation__step" in classes(stepped)
    assert _read(drawn) == [(STUB_STEP, [STUB_FORMULA, ("Year 4", STUB_NUMBERS)])]
    [pick] = classed(drawn, "app-valuation__pick")
    assert text(pick).startswith("Each formula shows the numbers of year")
    assert text(pick).endswith("Click a year in the table to change it.")
    [select] = [e for e in elements(pick) if e.get("type") == "select"]
    assert select["props"]["value"] == 4 and select["props"]["aria-label"] == "Year of the numbers"
    options = [e for e in elements(select) if e.get("type") == "option"]
    assert [o["props"]["value"] for o in options] == list(range(1, 11))
    [link] = classed(drawn, "app-valuation__toggle")
    assert text(link) == "Hide the years" and link["props"]["aria-expanded"] == "true"
    [table] = classed(drawn, "stub-years")
    [rounded] = classed(drawn, "app-valuation__rounded")
    assert text(rounded) == ROUNDED
    [body] = classed(drawn, "app-valuation__calc")
    assert body["props"]["children"] == [pick, listed, table, rounded]
    closed = _panel(_stubbed(10), opened=False, scripts=scripts)
    assert classed(closed, "stub-years") == []
    [link] = classed(closed, "app-valuation__toggle")
    assert text(link) == "Show the years" and link["props"]["aria-expanded"] == "false"


def test_a_record_with_no_years_has_no_year_line_no_table_and_no_link(tmp_path: Path) -> None:
    """A record with no years, such as a Start-up's that needs no revenue (spec 2026-12-07
    valuation tab part 2, 6): the title alone in the head, no year select, no table though the
    panel is open and the route gives one; the lines on year 1 with no year's record; the last
    line on rounding."""
    drawn = _panel(_stubbed(0), scripts=_stub(tmp_path))
    [head] = classed(drawn, "app-company__panelhead")
    assert text(head) == "What the stub needs"
    assert classed(drawn, "app-valuation__toggle") == []
    assert classed(drawn, "app-valuation__pick") == []
    assert [e for e in elements(drawn) if e.get("type") == "select"] == []
    assert classed(drawn, "stub-years") == []
    [listed] = classed(drawn, "app-valuation__list")
    assert text(listed["props"]["children"][0]) == "Year 1 picked: no year."
    assert _read(drawn) == [(STUB_STEP, [STUB_FORMULA, ("Year 1", STUB_NUMBERS)])]
    [rounded] = classed(drawn, "app-valuation__rounded")
    assert text(rounded) == ROUNDED
    [body] = classed(drawn, "app-valuation__calc")
    assert [e for e in body["props"]["children"] if e is not None] == [listed, rounded]


@pytest.mark.parametrize("route", ["decline", "constructor"])
def test_a_record_of_an_unknown_route_draws_no_panel(tmp_path: Path, route: str) -> None:
    """A record of a route no script has words for, the Decline route's before its words or a
    name every object answers to, draws no panel and throws nothing, a route registered beside
    it."""
    shown = _stubbed(10)
    shown["steps"]["route"] = route
    assert _panel(shown, scripts=_stub(tmp_path)) is None


@pytest.mark.parametrize(
    ("words", "bracketed"),
    [("−$620M", "(−$620M)"), ("−5.0%", "(−5.0%)"), ("-1.5", "(-1.5)"), ("9.0%", "9.0%")],
)
def test_par_puts_a_figure_that_starts_with_a_minus_in_brackets(words: str, bracketed: str) -> None:
    """A negative figure after an operator stands in brackets, "20.0% − (−9.0%)" (spec
    2026-12-07 valuation tab part 2, 5.6); a figure with no minus stands as it is."""
    assert node("companyPage.valuationLines.par", [words], *SCRIPTS) == bracketed


# ------------------------------------------------------------------ a figure that rounds to zero


def test_a_figure_that_rounds_to_zero_reads_with_no_minus() -> None:
    """PAYS_OUT_LESS with year 4's cash to owners and its value today set by the test a few
    thousand below zero: each reads "$0.0M" with no minus through the frame's formats, in steps 5
    and 6 and in the table's row (spec 2026-12-07 valuation tab part 2, 5.6); the sentence on the
    difference the owners pay stays, read from the field's sign."""
    shown = copy.deepcopy(answers.PAYS_OUT_LESS)
    s = shown["steps"]
    y4 = _years(shown)[3]
    y4.update(cash=-40_000.0, valueToday=-27_000.0)
    assert _step(shown, 5)[-2:] == [
        ("Year 4", f"{total(y4['earnings'])} × (1 − {pct(y4['kept'])}) = $0.0M"),
        ("", "The growth of year 5 costs more than year 4 earns. The owners pay the difference."),
    ]
    assert _step(shown, 6)[-1] == ("Year 4", f"$0.0M ÷ (1 + {pct(s['hurdleRate'])}) ^ 4 = $0.0M")
    [table] = classed(_panel(shown), "app-valuation__years")
    [row] = classed(table, "is-picked")
    cells = [text(e) for e in elements(row) if e.get("type") == "td"]
    assert cells[-2:] == ["$0.0M", "$0.0M"]


# ------------------------------------------------------------------------------- the driver


def _drive(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The trace of ``steps`` (``valuation.mjs``)."""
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


def _year(year: int, how: str = "select") -> dict[str, Any]:
    return {"do": "year", "year": year, "how": how}


def _tried(steps_of: dict[str, Any]) -> dict[str, Any]:
    """MATURE's trial answer drawn on another answer's steps, its terminal growth the owner's."""
    shown = copy.deepcopy(answers.MATURE)
    shown["steps"] = copy.deepcopy(steps_of["steps"])
    shown["value"]["reviewed"] = steps_of["steps"]["value"]
    for row in shown["inputs"]:
        if row["tag"] == "rate.terminal_growth":
            row.update(inForce=0.025, unsaved=True)
    return shown


def test_a_pick_changes_the_year_and_asks_nothing() -> None:
    """A choice in the select, or a click on a year's row, picks the year: the formulas and the
    row's mark follow, and no request goes. The select is the keyboard's way; the row's click a
    second way."""
    trace = _drive([_open(answers.MATURE), _year(12), _year(7, "row")])
    opened, chosen, clicked = trace
    assert opened["formulas"]["year"] == 4 and opened["formulas"]["picked"] == [4]
    assert chosen["fetched"] == [] and clicked["fetched"] == []
    assert chosen["valuation"]["year"] == 12 and chosen["formulas"]["picked"] == [12]
    assert chosen["formulas"]["labels"] == ["Year 12"]
    assert clicked["valuation"]["year"] == 7 and clicked["formulas"]["year"] == 7
    assert clicked["formulas"]["picked"] == [7]


def test_the_picked_year_stays_across_a_trial_and_a_new_read() -> None:
    """A trial's answer draws its own steps at the year picked; while it is out the formulas and
    the warnings wait, faint, on the figures shown; a new read keeps the year."""
    tried = _tried(answers.WIDE)
    trace = _drive(
        [
            _open(answers.MATURE),
            _year(12),
            {"do": "type", "tag": "rate.terminal_growth", "text": "2.5"},
            {"do": "blur", "tag": "rate.terminal_growth"},
            {"do": "answer", "status": 200, "body": tried, "last": False},
            _open(copy.deepcopy(answers.MATURE)),
        ]
    )
    _, picked, _, out, landed, read = trace
    assert out["fetched"][0][1] == TRIAL
    assert out["formulas"]["waiting"] is True and out["formulas"]["year"] == 12
    assert out["formulas"]["numbers"] == picked["formulas"]["numbers"]
    assert landed["formulas"]["waiting"] is False and landed["valuation"]["year"] == 12
    wide = _years(answers.WIDE)[11]
    assert landed["formulas"]["numbers"][2] == (
        f"21.4% + (13.0% − 21.4%) × (12 − 6) ÷ (20 − 6) = {pct(wide['returnOnCapital'])}"
    )
    assert read["valuation"]["year"] == 12


def test_a_year_above_the_runway_after_a_moat_change_falls_to_the_last_year() -> None:
    narrow = _tried(answers.HOLD_0)
    trace = _drive(
        [
            _open(answers.MATURE),
            _year(15),
            {"do": "choose", "tag": "moat", "value": "Narrow"},
            {"do": "answer", "status": 200, "body": narrow, "last": False},
        ]
    )
    picked, out, landed = trace[1:]
    assert picked["valuation"]["year"] == 15 and out["formulas"]["year"] == 15
    assert landed["valuation"]["year"] == 10
    assert landed["formulas"]["year"] == 10 and landed["formulas"]["picked"] == [10]


def test_the_table_s_link_closes_and_opens_it_and_leaving_starts_again() -> None:
    """The head's link writes the tab's state, as the rare rows' line does; another company starts
    the state again: year 4, the table open."""
    trace = _drive(
        [
            _open(answers.MATURE),
            _year(9),
            {"do": "press", "what": "years"},
            {"do": "tab"},
            {"do": "press", "what": "years"},
            {"do": "press", "what": "years"},
            {"do": "leave", "symbol": "OTHR"},
        ]
    )
    closed, kept, opened, again, left = trace[2:]
    assert closed["valuation"]["open"] is False and closed["formulas"]["table"] is False
    assert closed["formulas"]["toggle"] == "Show the years" and closed["fetched"] == []
    assert kept["formulas"]["table"] is False and kept["valuation"]["year"] == 9
    assert opened["formulas"]["table"] is True and opened["formulas"]["toggle"] == "Hide the years"
    assert again["formulas"]["table"] is False
    assert left["valuation"]["year"] == 4 and left["valuation"]["open"] is True


# -------------------------------------------------------------------------------- the styles


def test_the_panels_styles() -> None:
    """The two panels stand in the left column under the Inputs panel (the wrapper is no box of
    its own); a formula's line and a numbers line wrap; the table scrolls sideways inside its own
    wrapper; the picked row is marked as a selection, the tint and the accent edge; the labels in
    caption, upper case; the result in ink at weight 600; faint while a trial is out. Tokens
    alone, and nothing moves."""
    css = (STATIC / "index.html").read_text(encoding="utf-8")
    start = css.index("  /* The Valuation tab's formulas panel and Warnings panel")
    end = css.index("  @container (width < 684px)", start)
    rules = css[start:end]
    assert "  .app-valuation__how { display: contents; }\n" in rules
    assert "  .app-valuation__scroll { overflow-x: auto; max-width: 100%; }\n" in rules
    assert (
        "  .app-valuation__years tbody tr.is-picked td { background: var(--surface-selected); }\n"
    ) in rules
    assert (
        "  .app-valuation__years tbody tr.is-picked td:first-child {\n"
        "    box-shadow: inset 2px 0 0 var(--accent); padding-left: var(--space-2);\n"
    ) in rules
    assert (
        "text-transform: uppercase" in rules.split(".app-valuation__linelabel {")[1].split("}")[0]
    )
    assert "overflow-wrap: anywhere" in rules.split(".app-valuation__line {")[1].split("}")[0]
    assert ".app-valuation__numbers b { color: var(--ink); font-weight: 600; }" in rules
    assert ".app-valuation__how.is-waiting" in rules
    assert "transition" not in rules and "animation" not in rules
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(", rules)
    page = css.index('<script src="/static/company_valuation.js"></script>')
    steps = css.index('<script src="/static/company_valuation_steps.js"></script>')
    assert steps > page
    revenue = css.index('<script src="/static/company_valuation_revenue.js"></script>')
    assert revenue > steps
