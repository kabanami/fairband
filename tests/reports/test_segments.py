"""The reader of a filing report's sheets (spec 2026-12-19 slides segments, 8): a column's span and
date, a sheet's heads and figure rows, the scale, a line's figure by its row and its head, and the
rows a finding offers in its place; and the slide's table (sections 6 and 9): each line's revenue,
its growth in three quarters, the change and its word, and the findings of a map that does not
resolve. On sheets made here in FMP's shape, synthetic."""

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from typing import Any

import pytest
from support.filing_sheets import filing, sheet

from fairband.reports.check import Finding
from fairband.reports.segments import (
    ABOVE_REVENUE,
    NO_EARLIER_FIGURE,
    NO_FIGURE,
    NO_REPORT,
    OUT_OF_RANGE,
    TWO_FIGURES,
    Address,
    Candidate,
    Cell,
    Filing,
    Money,
    Place,
    Quarter,
    Read,
    candidates,
    figure_rows,
    filings_needed,
    growth,
    holds,
    missing,
    read,
    scale,
    spans,
    table,
    word,
    year_before,
)
from fairband.reports.slides import Segments

D1 = "Oct. 31, 2026"
D0 = "Oct. 31, 2025"
d1 = date(2026, 10, 31)
d0 = date(2025, 10, 31)
T = "Segments - Revenue by Product (Details) - USD ($) $ in Millions"
REGION = "Segments - Revenue by Region (Details) - USD ($) $ in Millions"
NONE = Read(None, None, False)


def test_a_merged_head_carries_its_span() -> None:
    rows = sheet(T, ["3 Months Ended", None, "9 Months Ended"], [D1, D0, D1, D0], [])
    assert spans(rows) == [(3, d1), (3, d0), (9, d1), (9, d0)]


def test_an_empty_head_is_a_column_with_no_span() -> None:
    rows = sheet(T, ["3 Months Ended", ""], [D1, "Jul. 31, 2026"], [])
    assert spans(rows) == [(3, d1), None]
    # The empty head ends the span before it: a column after it with no head of its own has none.
    rows = sheet(T, ["3 Months Ended", "", None], [D1, D1, D1], [])
    assert spans(rows) == [(3, d1), None, None]


def test_a_date_is_the_leading_date_of_its_cell() -> None:
    rows = sheet(T, ["3 Months Ended"], ["Oct. 31, 2026 | Alpha [Member]", "May 31, 2026"], [])
    rows[1]["items"] += ["Total", None, 2026]
    assert spans(rows) == [(3, d1), (3, date(2026, 5, 31)), None, None, None]


def test_a_sheet_with_no_row_items_near_its_top_has_no_columns() -> None:
    title = {T: ["3 Months Ended"]}
    second = [title, {"Sales": [600]}, {"items": [D1]}]
    assert spans(second) == [(3, d1)]
    third = [title, {"Sales": [600]}, {"Cost": [400]}, {"items": [D1]}]
    assert spans(third) == []
    assert spans([title]) == []


def test_a_head_stands_once_among_the_rows_with_no_figure() -> None:
    rows = sheet(
        T,
        ["3 Months Ended"],
        [D1, D0],
        [
            ("Revenue", ["", ""]),
            ("Revenues", [1000, 900]),
            ("Alpha | Tools", ["", ""]),
            ("Revenue", ["", ""]),
            ("Revenues", [600, 500]),
            ("Operating income:", ["", ""]),
            ("Segment income", [120, 100]),
        ],
    )
    assert [(head, label) for _, head, label, _ in figure_rows(rows)] == [
        (None, "Revenues"),
        ("Alpha | Tools", "Revenues"),
        ("Operating income:", "Segment income"),
    ]


def test_the_quarter_s_column_is_found_by_its_date() -> None:
    dates = ["Jan. 31, 2027", D1, "Jul. 31, 2026", D0]
    f = filing(
        2027, "Q1", revenue=sheet(T, ["3 Months Ended"], dates, [("Sales", [9, 600, 7, 500])])
    )
    assert read(f, Address("Sales"), 3, d1).value == 600e6
    assert read(f, Address("Sales"), 3, d0).value == 500e6


def test_a_date_six_days_off_is_the_quarter_s() -> None:
    f = filing(
        2027, "Q1", revenue=sheet(T, ["3 Months Ended"], ["Oct. 25, 2026"], [("Sales", [600])])
    )
    assert read(f, Address("Sales"), 3, d1).value == 600e6
    assert read(f, Address("Sales"), 3, date(2026, 11, 7)).value is None  # thirteen days


def test_equal_figures_in_two_sheets_are_one_and_different_ones_clash() -> None:
    same = filing(
        2027,
        "Q1",
        product=sheet(T, ["3 Months Ended"], [D1], [("Sales", [600])]),
        details=sheet(T, ["3 Months Ended"], [D1], [("Sales", [600])]),
    )
    assert read(same, Address("Sales"), 3, d1) == Read(600e6, Cell(1, "product", 2, 0), False)
    other = filing(
        2027,
        "Q1",
        product=sheet(T, ["3 Months Ended"], [D1], [("Sales", [600])]),
        details=sheet(T, ["3 Months Ended"], [D1], [("Sales", [610])]),
    )
    assert read(other, Address("Sales"), 3, d1) == Read(None, None, True)
    # Equal in units under two scales, though 1.07 × 1e9 and 1070 × 1e6 differ in their last bit.
    billions = "Revenue (Details) - USD ($) $ in Billions"
    scaled = filing(
        2027,
        "Q1",
        product=sheet(billions, ["3 Months Ended"], [D1], [("Sales", [1.07])]),
        details=sheet(T, ["3 Months Ended"], [D1], [("Sales", [1070])]),
    )
    found = read(scaled, Address("Sales"), 3, d1)
    assert found.value == pytest.approx(1.07e9) and not found.clash


def test_sheet_chooses_between_two_sheets() -> None:
    f = filing(
        2027,
        "Q1",
        product=sheet(T, ["3 Months Ended"], [D1], [("Sales", [600])]),
        region=sheet(REGION, ["3 Months Ended"], [D1], [("Sales", [450])]),
    )
    assert read(f, Address("Sales"), 3, d1).clash
    by_region = Address("Sales", sheet="by  REGION")
    assert read(f, by_region, 3, d1) == Read(450e6, Cell(1, "region", 2, 0), False)
    assert read(f, Address("Sales", sheet="by product"), 3, d1).value == 600e6
    assert read(f, Address("Sales", sheet="by segment"), 3, d1) == NONE


def test_one_date_in_two_columns_of_different_figures_gives_no_figure() -> None:
    members = sheet(T, ["3 Months Ended"], [D1, D1], [("Sales", [600, 400]), ("Cost", [300, 300])])
    f = filing(2027, "Q1", members=members)
    assert read(f, Address("Sales"), 3, d1) == NONE
    assert read(f, Address("Cost"), 3, d1) == Read(300e6, Cell(1, "members", 3, 0), False)
    # The sheet gives nothing for the row, so another sheet's figure is the figure, no clash.
    product = sheet(T, ["3 Months Ended"], [D1], [("Sales", [600])])
    both = filing(2027, "Q1", members=members, product=product)
    assert read(both, Address("Sales"), 3, d1) == Read(600e6, Cell(1, "product", 2, 0), False)


def test_heads_left_out_takes_the_row_under_any_head() -> None:
    under = sheet(T, ["3 Months Ended"], [D1], [("Alpha | Tools", [""]), ("Sales", [600])])
    bare = sheet(T, ["3 Months Ended"], [D1], [("Sales", [600])])
    for rows in (under, bare):
        f = filing(2027, "Q1", revenue=rows)
        assert read(f, Address("Sales"), 3, d1).value == 600e6
        assert read(f, Address("Sales", ("Beta | Tools",)), 3, d1) == NONE


def test_the_second_of_two_heads_finds_the_row() -> None:
    rows = [("Tools | Alpha", [""]), ("Sales", [2400]), ("Tools | Beta", [""]), ("Sales", [900])]
    f = filing(2026, "FY", revenue=sheet(T, ["12 Months Ended"], [D1], rows))
    address = Address("Sales", ("Alpha | Tools", "Tools | Alpha"))
    assert read(f, address, 12, d1) == Read(2400e6, Cell(1, "revenue", 3, 0), False)


def test_labels_are_compared_served_and_without_case() -> None:
    rows = [("ALPHA\xa0 |  Tools", [""]), ("Net\xa0sales", [600])]
    f = filing(2027, "Q1", revenue=sheet(T, ["3 Months Ended"], [D1], rows))
    assert read(f, Address(" net  SALES ", ("alpha | tools",)), 3, d1).value == 600e6
    assert candidates(f, "NET SALES", 3, d1) == [Candidate("ALPHA | Tools", T)]


USD = Money("USD", "$")
EUR = Money("EUR", "€")
DKK = Money("DKK", "kr")


@pytest.mark.parametrize(
    ("title", "money", "expected"),
    [
        # The title's own currency part names its money.
        ("Segments (Details) - USD ($) $ in Thousands", None, 1e3),
        (T, None, 1e6),
        ("Segments (Details) - USD ($) $ IN BILLIONS", None, 1e9),
        ("Segments (Details) - USD ($) shares in Thousands, $ in Millions", None, 1e6),
        ("Segments (Details) - USD ($)", None, 1.0),
        ("Revenue (Details) - EUR (€) € in Millions", None, 1e6),
        ("Revenue (Details) - DKK (kr) kr in Thousands", None, 1e3),
        ("Equity (Details) - shares shares in Thousands", None, 1.0),
        # A unit's phrase before the money's, in a filing in dollars.
        ("Segments (Details) employee in Thousands, $ in Millions", USD, 1e6),
        ("Segments (Details) MWh in Millions, € in Billions, $ in Billions", USD, 1e9),
        ("Segments (Details) ¥ in Thousands, € in Millions, $ in Millions", USD, 1e6),
        # A currency written in letters, in a filing in kroner.
        ("Revenue (Details) kr in Millions, $ in Billions", DKK, 1e6),
        # A title's own part before the filing's money.
        ("Debt (Details) - EUR (€) $ in Billions, € in Millions", USD, 1e6),
        # A part whose parenthesised text is a word of four letters or more is no currency's.
        ("Receivables - NET (Details) - USD ($) $ in Millions", EUR, 1e6),
        ("Investments - AFS (Details) $ in Millions", USD, 1e6),
        ("Investments - AFS (Details) $ in Millions", None, 1e6),
        # A sign holds no space: a parenthesised text of two words is no currency's.
        ("Compensation - CEO (Details Narrative) $ in Millions", USD, 1e6),
        ("Compensation - CEO (Details Textual) - USD ($) $ in Thousands", EUR, 1e3),
        # The money known and no phrase of it: units.
        ("Equity (Details) - USD ($) shares in Thousands", None, 1.0),
        ("Revenue (Details) € in Millions", USD, 1.0),
        # No title of the filing names a currency: the first phrase not the shares'.
        ("Equity (Details) Shares in Millions, $ in Thousands", None, 1e3),
        ("Equity (Details) Shares in Millions", None, 1.0),
    ],
)
def test_the_scale_is_the_money_s(title: str, money: Money | None, expected: float) -> None:
    """``money`` is the filing's: the read takes it from two more sheets whose titles name it."""
    assert scale(title, money) == expected
    others = {
        f"other_{n}": sheet(
            f"Other {n} (Details) - {money.code} ({money.sign}) {money.sign} in Millions",
            ["3 Months Ended"],
            [D1],
            [],
        )
        for n in (1, 2)
        if money is not None
    }
    revenue = sheet(title, ["3 Months Ended"], [D1], [("Sales", [600])])
    f = filing(2027, "Q1", revenue=revenue, **others)
    assert read(f, Address("Sales"), 3, d1).value == 600 * expected


def test_the_filing_s_money_is_the_part_most_of_its_titles_name() -> None:
    """A title with no part of its own takes the part the most of the filing's titles name, the
    first named of a tie, and none where no title names one."""

    def titled(*titles: str) -> Filing:
        sheets = {f"s{n}": sheet(t, ["3 Months Ended"], [D1], []) for n, t in enumerate(titles)}
        return filing(2027, "Q1", **sheets)

    eur, usd = "Debt (Details) - EUR (€) € in Millions", T
    assert titled(eur, usd, usd).money == USD
    assert titled(eur, usd).money == EUR
    assert titled("Investments - AFS (Details) $ in Millions").money is None
    assert titled().money is None


@pytest.mark.parametrize("cell", ["[1]", "", None, True])
def test_a_cell_that_is_no_number_is_no_figure(cell: Any) -> None:
    f = filing(2027, "Q1", revenue=sheet(T, ["3 Months Ended"], [D1, D0], [("Sales", [cell, 500])]))
    assert read(f, Address("Sales"), 3, d1) == NONE
    assert read(f, Address("Sales"), 3, d0).value == 500e6
    assert figure_rows(sheet(T, ["3 Months Ended"], [D1], [("Sales", [cell])])) == []


def test_candidates_name_each_row_s_head_and_title_up_to_five() -> None:
    product = sheet(
        T,
        ["3 Months Ended"],
        [D1, D0],
        [
            ("Revenues", [1000, 900]),
            ("Alpha | Tools", ["", ""]),
            ("Revenues", [600, 500]),
            ("Gross profit", [300, 250]),
            ("Beta | Tools", ["", ""]),
            ("Revenues", ["", 400]),  # no number in the quarter's column
        ],
    )
    again = sheet(T, ["3 Months Ended"], [D1], [("Alpha | Tools", [""]), ("Revenues", [600])])
    regions = [
        row
        for place, figure in (("Americas", 500), ("Europe", 300), ("Asia", 200), ("Africa", 100))
        for row in ((place, [""]), ("Revenues", [figure]))
    ]
    region = sheet(REGION, ["3 Months Ended"], [D1], regions)
    f = filing(2027, "Q1", product=product, again=again, region=region)
    assert candidates(f, "Revenues", 3, d1) == [
        Candidate(None, T),
        Candidate("Alpha | Tools", T),
        Candidate("Americas", REGION),
        Candidate("Europe", REGION),
        Candidate("Asia", REGION),
    ]
    assert candidates(f, "Revenues", 9, d1) == []


def test_a_read_names_the_cell_it_was_read_from() -> None:
    dates = ["Jan. 31, 2027", D1, D0]
    rows = [("Alpha | Tools", ["", "", ""]), ("Sales", [700, 600, 500])]
    f = filing(
        2027,
        "Q1",
        7,
        segment__revenue=sheet(T, ["3 Months Ended"], dates, rows),
        copy=sheet(T, ["3 Months Ended"], dates, rows),
    )
    # The sheet by its served name; of two equal figures, the first sheet's cell.
    assert read(f, Address("Sales"), 3, d1) == Read(600e6, Cell(7, "segment revenue", 3, 1), False)
    assert read(f, Address("Sales"), 3, d0).cell == Cell(7, "segment revenue", 3, 2)


def test_a_read_names_the_sheet_s_title_and_the_row_s_head_and_label() -> None:
    rows = [("Alpha\xa0 |  Tools", [""]), ("NET  sales", [600])]
    f = filing(2027, "Q1", revenue=sheet(T, ["3 Months Ended"], [D1], rows))
    found = read(f, Address("net sales"), 3, d1)
    assert found.place == Place(T, "Alpha | Tools", "NET sales")
    # The place is what the cell names: two reads are equal by their figure, cell and clash.
    assert found == Read(600e6, Cell(1, "revenue", 3, 0), False)
    bare = filing(2027, "Q1", revenue=sheet(T, ["3 Months Ended"], [D1], [("Sales", [600])]))
    assert read(bare, Address("Sales"), 3, d1).place == Place(T, None, "Sales")
    assert read(bare, Address("Cost"), 3, d1).place is None


def test_a_filing_holds_a_column_of_a_span_at_a_day() -> None:
    spans_ = ["3 Months Ended", None, "6 Months Ended"]
    dates = ["Jan. 25, 2027", "Jan. 25, 2026", "Jan. 25, 2027"]
    f = filing(2027, "Q2", revenue=sheet(T, spans_, dates, []))
    assert holds(f, 3, date(2027, 1, 31)) and holds(f, 6, date(2027, 1, 31))  # six days off
    assert not holds(f, 9, date(2027, 1, 31))
    assert not holds(f, 3, date(2027, 2, 7))  # thirteen days
    assert not holds(filing(2027, "Q2"), 3, date(2027, 1, 31))  # no sheet


# The slide's table, on a fiscal year that ends on 31 October.
J1, J0 = "Jul. 31, 2026", "Jul. 31, 2025"
Q1 = Quarter(2027, "Q1", date(2027, 1, 31), "2027-Q1", "Q1 27", 3000e6)
Q4 = Quarter(2026, "Q4", d1, "2026-Q4", "Q4 26", 3000e6)
Q3 = Quarter(2026, "Q3", date(2026, 7, 31), "2026-Q3", "Q3 26", 3000e6)
Q2 = Quarter(2026, "Q2", date(2026, 4, 30), "2026-Q2", "Q2 26", 3000e6)
# Each filing's spans and dates: the quarter and the year before, and the third quarter's report's
# nine months.
COLUMNS: dict[tuple[int, str], tuple[list[str | None], list[str]]] = {
    (2027, "Q1"): (["3 Months Ended"], ["Jan. 31, 2027", "Jan. 31, 2026"]),
    (2026, "FY"): (["12 Months Ended"], [D1, D0]),
    (2026, "Q3"): (["3 Months Ended", None, "9 Months Ended", None], [J1, J0, J1, J0]),
    (2026, "Q2"): (["3 Months Ended"], ["Apr. 30, 2026", "Apr. 30, 2025"]),
}
# The line Alpha's row "Sales" in each: Q1 27 1200 against 1000, a growth of 20%; the year 4000
# against 3400 less nine months 2900 against 2500, so Q4 26 1100 against 900; Q3 26 1000 against
# 850; Q2 26 950 against 800.
SALES: dict[tuple[int, str], list[Any]] = {
    (2027, "Q1"): [1200, 1000],
    (2026, "FY"): [4000, 3400],
    (2026, "Q3"): [1000, 850, 2900, 2500],
    (2026, "Q2"): [950, 800],
}
ALPHA = "segments.groups[0].lines[0]"


def books(rows: Mapping[tuple[int, str], Sequence[tuple[str, Sequence[Any]]]]) -> dict[Any, Filing]:
    """The filings of ``rows``' keys, each one sheet ``revenue`` titled ``T`` with the key's
    columns and its rows, stored as responses 1, 2, ... in order."""
    return {
        key: filing(key[0], key[1], n, revenue=sheet(T, *COLUMNS[key], held))
        for n, (key, held) in enumerate(rows.items(), start=1)
    }


def under(head: str) -> dict[tuple[int, str], list[tuple[str, list[Any]]]]:
    """Each filing's rows with the line's row under ``head``."""
    return {key: [(head, [""] * len(cells)), ("Sales", cells)] for key, cells in SALES.items()}


FILINGS = books({key: [("Sales", cells)] for key, cells in SALES.items()})


def mapped(*groups: dict[str, Any], **fields: Any) -> Segments:
    """A map of ``groups``; a keyword sets another field of the map (``intersegment``)."""
    return Segments.model_validate(
        {"title": "Tools grew faster.", "groups": list(groups), **fields}
    )


def tools(*lines: dict[str, Any], **group: Any) -> dict[str, Any]:
    """The group Tools of ``lines``; a keyword sets another field of it (``revenue``)."""
    return {"name": "Tools", "lines": list(lines), **group}


def alpha(**line: Any) -> dict[str, Any]:
    """The line Alpha, its row "Sales"; a keyword sets another field of it."""
    return {"name": "Alpha", "row": "Sales", **line}


def one_line(**line: Any) -> Segments:
    return mapped(tools(alpha(**line)))


def first(built: dict[str, Any] | None) -> dict[str, Any]:
    """The table's first line."""
    assert built is not None
    line: dict[str, Any] = built["groups"][0]["lines"][0]
    return line


def newest(rows: Sequence[tuple[str, Sequence[Any]]]) -> dict[Any, Filing]:
    """The first quarter's report alone, holding ``rows``."""
    return books({(2027, "Q1"): rows})


@pytest.mark.parametrize(
    ("rate", "change", "expected"),
    [
        (0.10, 1.5, "Accelerating"),
        (0.10, 1.4, "Steady"),
        (0.049, 2.0, "Steady"),
        (0.05, 1.5, "Accelerating"),
        (0.10, -1.5, "Decelerating"),
        (0.10, -1.4, "Steady"),
        (-0.01, 3.0, "Declining"),
        (-0.01, None, "Declining"),
        (0.10, None, None),
        (None, None, None),
    ],
)
def test_the_word(rate: float | None, change: float | None, expected: str | None) -> None:
    assert word(rate, change) == expected


@pytest.mark.parametrize(
    ("rate", "change", "expected"),
    [
        (0.10, 1.4999999999999902, "Accelerating"),  # 11.5% against 10.0% in floats
        (0.10, -1.4999999999999902, "Decelerating"),
        (0.04999999999999982, 2.0, "Accelerating"),
        (0.10, 1.4999, "Steady"),
        (0.0499, 2.0, "Steady"),
        (0.0, 3.0, "Steady"),  # below the floor, and no decline
        (-1e-12, 3.0, "Declining"),
    ],
)
def test_a_threshold_in_exact_arithmetic_reads_as_the_threshold(
    rate: float, change: float, expected: str
) -> None:
    assert word(rate, change) == expected


def test_a_change_of_exactly_one_and_a_half_points_accelerates() -> None:
    # 1115 against 1000 after 1100 against 1000: a change of 1.5 points, 1.4999999999999902 in
    # floats.
    rows = {
        (2026, "Q3"): [("Sales", [1115, 1000, 3000, 2700])],
        (2026, "Q2"): [("Sales", [1100, 1000])],
    }
    line = first(table(one_line(), [Q3, Q2], books(rows))[1])
    assert line["change"] == pytest.approx(1.5) and line["word"] == "Accelerating"


def test_the_day_a_year_before_a_leap_day() -> None:
    assert year_before(date(2028, 2, 29)) == date(2027, 2, 28)
    assert year_before(date(2027, 1, 31)) == date(2026, 1, 31)


def test_growth_needs_both_figures_and_a_year_before_above_zero() -> None:
    assert growth(1.2, 1.0) == pytest.approx(0.2)
    assert [growth(1.0, 0.0), growth(1.0, -1.0), growth(None, 1.0), growth(1.0, None)] == [None] * 4


def test_the_filings_three_quarters_need() -> None:
    def q(year: int, period: str) -> Quarter:
        return Quarter(year, period, date(2000, 1, 1), f"{year}-{period}", period, None)

    assert filings_needed([q(2027, "Q2"), q(2027, "Q1"), q(2026, "Q4")]) == [
        (2027, "Q2"),
        (2027, "Q1"),
        (2026, "FY"),
        (2026, "Q3"),
    ]
    assert filings_needed([q(2026, "Q4"), q(2026, "Q3"), q(2026, "Q2")]) == [
        (2026, "FY"),
        (2026, "Q3"),
        (2026, "Q2"),
    ]


def test_a_fourth_quarter_is_the_year_less_nine_months() -> None:
    # the annual report: 12 months 4000 and 3400; the third quarter's: 9 months 2900 and 2500
    findings, built = table(one_line(), [Q4, Q3, Q2], FILINGS)
    line = first(built)
    assert findings == [] and line["revenue"] == 1100e6
    assert line["growth"][-1] == pytest.approx(1100 / 900 - 1)


def test_a_changed_line_has_no_change_no_word_and_no_figure_by_subtraction() -> None:
    findings, built = table(one_line(changed=True), [Q4, Q3, Q2], FILINGS)
    line = first(built)
    assert findings == []
    assert line["revenue"] is None and line["revenueSource"] is None
    assert line["growth"][:2] == [pytest.approx(950 / 800 - 1), pytest.approx(1000 / 850 - 1)]
    assert line["growth"][2] is None and line["sources"][2] is None
    assert None not in line["sources"][:2]
    assert (line["change"], line["word"], line["changed"]) == (None, None, True)
    # In a first quarter the line's figures are read, and it still has no change and no word.
    findings, built = table(one_line(changed=True), [Q1, Q4, Q3], FILINGS)
    line = first(built)
    assert findings == [] and line["revenue"] == 1200e6
    assert line["growth"][1] is None and line["growth"][2] == pytest.approx(0.2)
    assert (line["change"], line["word"]) == (None, None)
    assert first(table(one_line(), [Q1, Q4, Q3], FILINGS)[1])["changed"] is False


def test_a_changed_line_s_newest_fourth_quarter_is_looked_for_in_the_annual_report() -> None:
    annual = books({(2026, "FY"): [("Other", [4000, 3400])]})
    findings, built = table(one_line(changed=True), [Q4, Q3, Q2], {**FILINGS, **annual})
    assert built is None
    assert findings == [
        Finding(
            ALPHA,
            NO_FIGURE,
            'the annual report of 2026 holds no figure of the row "Sales" in its column of 12'
            " months to 2026-10-31, and no row of that label in a column of the quarter: write"
            " the row's label as the filing writes it",
        )
    ]
    region = sheet(REGION, *COLUMNS[(2026, "FY")], [("Sales", [4100, 3400])])
    clash = filing(2026, "FY", 2, revenue=FILINGS[(2026, "FY")].report["revenue"], region=region)
    findings, _ = table(one_line(changed=True), [Q4, Q3, Q2], {**FILINGS, (2026, "FY"): clash})
    assert [(f.where, f.what) for f in findings] == [(ALPHA, TWO_FIGURES)]


def test_a_line_with_no_row_in_an_earlier_filing_is_a_finding_unless_changed() -> None:
    rows = under("Alpha | Tools")
    rows[(2026, "FY")] = [("Tools | Alpha", ["", ""]), ("Sales", SALES[(2026, "FY")])]
    held = books(rows)
    findings, built = table(one_line(heads=["Alpha | Tools"]), [Q1, Q4, Q3], held)
    assert built is None
    assert findings == [
        Finding(
            ALPHA,
            NO_EARLIER_FIGURE,
            'the annual report of 2026 holds no figure of the row "Sales" under "Alpha | Tools"'
            " in its column of 12 months to 2026-10-31: add the head as that filing writes it,"
            " or mark the line changed where it is new or a business moved into or out of it;"
            f' its rows of that label: under "Tools | Alpha" in the sheet "{T}"',
        )
    ]
    # Marked changed, the line is stored; its fourth quarter is a dash in any case.
    findings, built = table(one_line(heads=["Alpha | Tools"], changed=True), [Q1, Q4, Q3], held)
    assert findings == [] and first(built)["growth"][1] is None
    # The head as the annual report writes it finds the row.
    both = one_line(heads=["Alpha | Tools", "Tools | Alpha"])
    findings, built = table(both, [Q1, Q4, Q3], held)
    assert findings == [] and first(built)["growth"][1] == pytest.approx(1100 / 900 - 1)


def test_an_earlier_filing_not_on_file_leaves_a_dash() -> None:
    held = {key: f for key, f in FILINGS.items() if key != (2026, "Q2")}
    findings, built = table(one_line(), [Q4, Q3, Q2], held)
    assert findings == []
    assert first(built)["growth"][0] is None and first(built)["sources"][0] is None
    # A third quarter's report not on file leaves its own quarter and the fourth a dash.
    held = {key: f for key, f in FILINGS.items() if key != (2026, "Q3")}
    findings, built = table(one_line(), [Q1, Q4, Q3], held)
    line = first(built)
    assert findings == [] and line["growth"][:2] == [None, None]
    assert line["growth"][2] == pytest.approx(0.2)
    assert (line["change"], line["word"]) == (None, None)


def test_an_earlier_filing_with_no_column_of_its_quarter_leaves_a_dash() -> None:
    half = sheet(
        T, ["6 Months Ended"], ["Apr. 30, 2026", "Apr. 30, 2025"], [("Sales", [1900, 1600])]
    )
    held = {**FILINGS, (2026, "Q2"): filing(2026, "Q2", 9, revenue=half)}
    findings, built = table(one_line(), [Q4, Q3, Q2], held)
    assert findings == [] and first(built)["growth"][0] is None


def test_the_finding_of_a_missing_report_names_it_and_the_quarter_read_from_it() -> None:
    """The quarter as the store names it, each report it lacks by its fiscal year and period, as
    the filing tools take them, in the order ``filings_needed`` gives them. The words hold for a
    report FMP does not hold and for one on file with no column the quarter can be read from."""
    q2 = Quarter(2027, "Q2", date(2027, 4, 30), "2027-Q2", "Q2 27", 3000e6)
    assert missing(Q4, [(2026, "FY")]) == (
        "FMP holds no filing report of 2026 FY that 2026-Q4 can be read from: leave segments out"
    )
    assert missing(Q4, [(2026, "FY"), (2026, "Q3")]) == (
        "FMP holds no filing report of 2026 FY or 2026 Q3 that 2026-Q4 can be read from: leave"
        " segments out"
    )
    assert missing(q2, [(2027, "Q2")]) == (
        "FMP holds no filing report of 2027 Q2 that 2027-Q2 can be read from: leave segments out"
    )


def lacking(quarter: Quarter, *keys: tuple[int, str]) -> tuple[list[Finding], None]:
    """The first finding of a table whose newest quarter, ``quarter``, lacks the reports ``keys``."""
    return [Finding("segments", NO_REPORT, missing(quarter, keys))], None


def test_a_newest_quarter_with_no_filing_is_the_first_finding() -> None:
    held = {key: f for key, f in FILINGS.items() if key != (2027, "Q1")}
    assert table(one_line(), [Q1, Q4, Q3], held) == lacking(Q1, (2027, "Q1"))
    # it alone
    assert table(one_line(row="Nothing"), [Q1, Q4, Q3], held) == lacking(Q1, (2027, "Q1"))
    for key in ((2026, "FY"), (2026, "Q3")):
        held = {k: f for k, f in FILINGS.items() if k != key}
        assert table(one_line(), [Q4, Q3, Q2], held) == lacking(Q4, key)
    held = {k: f for k, f in FILINGS.items() if k not in ((2026, "FY"), (2026, "Q3"))}
    assert table(one_line(), [Q4, Q3, Q2], held) == lacking(Q4, (2026, "FY"), (2026, "Q3"))


def test_a_newest_filing_with_no_column_at_the_quarter_s_end_is_the_first_finding() -> None:
    """A report on file with no column of its own figure is one not on file, so the finding names
    it among the reports lacking."""
    dates = ["Jan. 31, 2027", "Jan. 31, 2026"]
    half = sheet(T, ["6 Months Ended"], dates, [("Sales", [2300, 1900])])
    earlier = sheet(T, ["3 Months Ended"], [D1, D0], [("Sales", [1100, 900])])
    for rows in (half, earlier):
        held = {**FILINGS, (2027, "Q1"): filing(2027, "Q1", 9, revenue=rows)}
        assert table(one_line(), [Q1, Q4, Q3], held) == lacking(Q1, (2027, "Q1"))
    # A fourth quarter: an annual report with no 12 months at the year's end, or a third
    # quarter's report with no nine months.
    annual = filing(2026, "FY", 9, revenue=sheet(T, ["3 Months Ended"], [D1], [("Sales", [1100])]))
    third = filing(2026, "Q3", 9, revenue=sheet(T, ["3 Months Ended"], [J1], [("Sales", [1000])]))
    for f in (annual, third):
        held = {**FILINGS, (f.year, f.period): f}
        assert table(one_line(), [Q4, Q3, Q2], held) == lacking(Q4, (f.year, f.period))


def test_a_newest_report_on_file_with_no_column_of_its_quarter_is_named() -> None:
    """The report is on file, but its copy holds six months at the quarter's end and no three, so
    the first quarter of 2027 cannot be read from it: the finding names it."""
    half = sheet(
        T, ["6 Months Ended"], ["Jan. 31, 2027", "Jan. 31, 2026"], [("Sales", [2300, 1900])]
    )
    held = {**FILINGS, (2027, "Q1"): filing(2027, "Q1", 9, revenue=half)}
    detail = (
        "FMP holds no filing report of 2027 Q1 that 2027-Q1 can be read from: leave segments out"
    )
    assert table(one_line(), [Q1, Q4, Q3], held) == ([Finding("segments", NO_REPORT, detail)], None)


def test_a_row_with_no_figure_lists_the_candidates() -> None:
    rows = [
        ("Alpha | Tools", ["", ""]),
        ("Sales", [1200, 1000]),
        ("Beta | Tools", ["", ""]),
        ("Sales", [700, 600]),
    ]
    findings, built = table(one_line(heads=["Gamma | Tools"]), [Q1], newest(rows))
    assert built is None
    assert findings == [
        Finding(
            ALPHA,
            NO_FIGURE,
            'the quarterly report of Q1 2027 holds no figure of the row "Sales" under'
            ' "Gamma | Tools" in its column of 3 months to 2027-01-31: add heads or sheet to name'
            f' one of its rows of that label: under "Alpha | Tools" in the sheet "{T}";'
            f' under "Beta | Tools" in the sheet "{T}"',
        )
    ]
    findings, _ = table(one_line(row="Nothing"), [Q1], newest(rows))
    assert [f.detail for f in findings] == [
        (
            'the quarterly report of Q1 2027 holds no figure of the row "Nothing" in its column'
            " of 3 months to 2027-01-31, and no row of that label in a column of the quarter:"
            " write the row's label as the filing writes it"
        )
    ]
    # A group's own revenue row, at its path.
    group = tools(alpha(heads=["Alpha | Tools"]), revenue={"row": "Total", "sheet": "by product"})
    findings, _ = table(mapped(group), [Q1], newest(rows))
    assert [(f.where, f.what) for f in findings] == [("segments.groups[0].revenue", NO_FIGURE)]
    assert 'the row "Total" in a sheet whose title holds "by product" in' in findings[0].detail


def test_two_different_figures_are_a_finding() -> None:
    # A second sheet holds the row with another figure of the year before.
    region = sheet(REGION, *COLUMNS[(2027, "Q1")], [("Sales", [1200, 990])])
    own = FILINGS[(2027, "Q1")].report["revenue"]
    held = {(2027, "Q1"): filing(2027, "Q1", 1, revenue=own, region=region)}
    findings, built = table(one_line(), [Q1], held)
    assert built is None
    assert findings == [
        Finding(
            ALPHA,
            TWO_FIGURES,
            'the quarterly report of Q1 2027 holds two different figures of the row "Sales" in'
            " its column of 3 months to 2026-01-31: add heads or sheet to name one of its rows of"
            f' that label: under no head in the sheet "{T}"; under no head in the sheet "{REGION}"',
        )
    ]
    findings, built = table(one_line(sheet="by product"), [Q1], held)
    assert findings == [] and first(built)["growth"] == [pytest.approx(0.2)]
    # In an earlier filing, and on a line marked changed, too.
    third = sheet(REGION, *COLUMNS[(2026, "Q3")], [("Sales", [1010, 850, 2900, 2500])])
    q3 = filing(2026, "Q3", 3, revenue=FILINGS[(2026, "Q3")].report["revenue"], region=third)
    findings, _ = table(one_line(changed=True), [Q1, Q4, Q3], {**FILINGS, (2026, "Q3"): q3})
    assert [(f.where, f.what) for f in findings] == [(ALPHA, TWO_FIGURES)]
    assert "in its column of 3 months to 2026-07-31" in findings[0].detail


def test_a_revenue_of_zero_or_above_the_quarter_s_is_a_finding() -> None:
    findings, built = table(one_line(), [Q1], newest([("Sales", [0, 1000])]))
    assert built is None
    assert findings == [
        Finding(
            ALPHA,
            OUT_OF_RANGE,
            "the line's revenue in Q1 27, 0.0 million, is zero or below: a wrong row or a wrong"
            " scale",
        )
    ]
    findings, _ = table(one_line(), [Q1], newest([("Sales", [-5, 1000])]))
    assert [(f.where, f.what) for f in findings] == [(ALPHA, OUT_OF_RANGE)]
    # Above the company's revenue of 3,000 million by over 1%; a line above it is above the
    # revenue as the lines' sum, too.
    findings, _ = table(one_line(), [Q1], newest([("Sales", [3031, 1000])]))
    assert findings[0] == Finding(
        ALPHA,
        OUT_OF_RANGE,
        "the line's revenue in Q1 27, 3,031.0 million, is over 1% above the company's revenue"
        " in the quarter, 3,000.0 million: a wrong row or a wrong scale",
    )
    assert [f.where for f in findings] == [ALPHA, "segments.groups"]
    assert table(one_line(), [Q1], newest([("Sales", [3029, 1000])]))[0] == []
    # With no stored revenue of the quarter, the bound above is not checked.
    no_revenue = replace(Q1, revenue=None)
    assert table(one_line(), [no_revenue], newest([("Sales", [9000, 1000])]))[0] == []


BETA = {"name": "Services", "lines": [{"name": "Beta", "row": "Services"}]}


def test_lines_that_add_to_more_than_the_revenue() -> None:
    held = newest([("Sales", [1200, 1000]), ("Services", [1900, 1500])])  # 3,100 against 3,000
    findings, built = table(mapped(tools(alpha()), BETA), [Q1], held)
    assert built is None
    assert findings == [
        Finding(
            "segments.groups",
            ABOVE_REVENUE,
            "the lines' revenues in Q1 27 add to 3,100.0 million, over 1% above the company's"
            " revenue in the quarter, 3,000.0 million: a line counted twice or a row that is not"
            " revenue; where the lines hold sales between segments, mark the map intersegment",
        )
    ]
    findings, built = table(mapped(tools(alpha()), BETA, intersegment=True), [Q1], held)
    assert findings == [] and built is not None


def test_lines_that_add_to_less_are_no_finding() -> None:
    held = newest([("Sales", [1200, 1000]), ("Services", [1000, 900])])
    findings, built = table(mapped(tools(alpha()), BETA), [Q1], held)
    assert findings == [] and built is not None


def test_a_group_s_revenue_and_margin() -> None:
    rows = [("Revenues", [2000, 1600]), ("Operating income", [500, 480]), ("Sales", [1200, 1000])]
    rows_ = {"revenue": {"row": "Revenues"}, "profit": {"row": "Operating income"}}
    source = f'The quarterly report of Q1 2027, sheet "{T}", row "Revenues".'
    names = [
        (None, "Operating margin"),
        ("operating", "Operating margin"),
        ("gross", "Gross margin"),
        ("pre-tax", "Pre-tax margin"),
    ]
    for margin, name in names:
        group = tools(alpha(), **rows_, **({} if margin is None else {"margin": margin}))
        findings, built = table(mapped(group), [Q1], newest(rows))
        assert findings == [] and built is not None
        g = built["groups"][0]
        assert g["revenue"] == {"now": 2000e6, "growth": pytest.approx(0.25), "source": source}
        assert g["margin"] == {"name": name, "now": pytest.approx(0.25), "ago": pytest.approx(0.3)}
    # Revenue alone: no margin; no revenue: neither.
    _, built = table(mapped(tools(alpha(), revenue={"row": "Revenues"})), [Q1], newest(rows))
    assert built is not None and built["groups"][0]["margin"] is None
    _, built = table(one_line(), [Q1], newest(rows))
    assert built is not None and (built["groups"][0]["revenue"], built["groups"][0]["margin"]) == (
        None,
        None,
    )
    # A figure of the year before missing, or a revenue of zero: that margin is None, no finding.
    for gap in (
        [("Revenues", [2000, 1600]), ("Operating income", [500, ""])],
        [("Revenues", [2000, 0]), ("Operating income", [500, 480])],
    ):
        findings, built = table(mapped(tools(alpha(), **rows_)), [Q1], newest([*gap, rows[2]]))
        assert findings == [] and built is not None
        assert built["groups"][0]["margin"]["ago"] is None
        assert built["groups"][0]["margin"]["now"] == pytest.approx(0.25)
    # A profit row with no figure, at its path.
    group = tools(alpha(), revenue={"row": "Revenues"}, profit={"row": "Pre-tax income"})
    findings, _ = table(mapped(group), [Q1], newest(rows))
    assert [(f.where, f.what) for f in findings] == [("segments.groups[0].profit", NO_FIGURE)]
    # A fourth quarter's, by subtraction: 8000 less 5800 against 7000 less 5100.
    year = books(
        {
            (2026, "FY"): [("Revenues", [8000, 7000]), ("Sales", SALES[(2026, "FY")])],
            (2026, "Q3"): [("Revenues", [2000, 1800, 5800, 5100]), ("Sales", SALES[(2026, "Q3")])],
        }
    )
    _, built = table(mapped(tools(alpha(), revenue={"row": "Revenues"})), [Q4], year)
    assert built is not None and built["groups"][0]["revenue"]["now"] == 2200e6
    assert built["groups"][0]["revenue"]["growth"] == pytest.approx(2200 / 1900 - 1)


def test_the_table_s_keys() -> None:
    rows = [("Revenues", [2000, 1600]), ("Operating income", [500, 480]), ("Sales", [1200, 1000])]
    held = {**FILINGS, **newest(rows)}
    group = tools(alpha(), revenue={"row": "Revenues"}, profit={"row": "Operating income"})
    findings, built = table(mapped(group), [Q1, Q4, Q3], held)
    assert findings == [] and built is not None
    assert set(built) == {"quarters", "groups"}
    assert built["quarters"] == [
        {"period": "2026-Q3", "tick": "Q3 26"},
        {"period": "2026-Q4", "tick": "Q4 26"},
        {"period": "2027-Q1", "tick": "Q1 27"},
    ]
    g = built["groups"][0]
    assert set(g) == {"name", "revenue", "margin", "lines"} and g["name"] == "Tools"
    assert set(g["revenue"]) == {"now", "growth", "source"}
    assert set(g["margin"]) == {"name", "now", "ago"}
    assert set(g["lines"][0]) == {
        "name",
        "revenue",
        "revenueSource",
        "growth",
        "sources",
        "change",
        "word",
        "changed",
        "cells",
    }
    assert g["lines"][0]["name"] == "Alpha"


def test_every_finding_comes_in_one_answer() -> None:
    group = tools(
        {"name": "Alpha", "row": "Nothing"},
        {"name": "Beta", "row": "None either"},
        revenue={"row": "Total"},
    )
    findings, built = table(mapped(group), [Q1], FILINGS)
    assert built is None
    assert [f.where for f in findings] == [
        "segments.groups[0].revenue",
        "segments.groups[0].lines[0]",
        "segments.groups[0].lines[1]",
    ]


def test_the_change_is_in_points_and_needs_two_quarters() -> None:
    line = first(table(one_line(), [Q1, Q4, Q3], FILINGS)[1])
    assert line["growth"] == [
        pytest.approx(1000 / 850 - 1),
        pytest.approx(1100 / 900 - 1),
        pytest.approx(0.2),
    ]
    assert line["change"] == pytest.approx((0.2 - (1100 / 900 - 1)) * 100)  # −2.2 points
    assert line["word"] == "Decelerating"
    line = first(table(one_line(), [Q4, Q3, Q2], FILINGS)[1])
    assert line["change"] == pytest.approx((1100 / 900 - 1000 / 850) * 100)  # +4.6 points
    assert line["word"] == "Accelerating"
    # Two quarters give two columns; one gives one, and no change.
    findings, built = table(one_line(), [Q1, Q4], FILINGS)
    assert findings == [] and built is not None
    assert [q["tick"] for q in built["quarters"]] == ["Q4 26", "Q1 27"]
    line = first(built)
    assert len(line["growth"]) == len(line["sources"]) == 2
    assert line["change"] == pytest.approx((0.2 - (1100 / 900 - 1)) * 100)
    findings, built = table(one_line(), [Q1], FILINGS)
    line = first(built)
    assert line["growth"] == [pytest.approx(0.2)] and len(line["sources"]) == 1
    assert (line["change"], line["word"]) == (None, None)


def test_a_missing_figure_of_the_year_before_is_a_dash_and_no_finding() -> None:
    findings, built = table(one_line(), [Q1], newest([("Sales", [1200, ""])]))
    line = first(built)
    assert findings == [] and line["revenue"] == 1200e6 and line["revenueSource"] is not None
    assert line["growth"] == [None] and line["sources"] == [None]


def test_a_source_names_the_filing_the_sheet_and_the_row() -> None:
    rows = under("Alpha | Tools")
    rows[(2026, "Q3")] = [("Sales", SALES[(2026, "Q3")])]  # under no head
    findings, built = table(one_line(row="SALES"), [Q1, Q4, Q3], books(rows))
    line = first(built)
    head = ' under "Alpha | Tools"'
    assert findings == [] and line["sources"] == [
        f'The quarterly report of Q3 2026, sheet "{T}", row "Sales".',
        (
            f'The annual report of 2026, sheet "{T}", row "Sales"{head}, less the quarterly'
            f' report of Q3 2026, sheet "{T}", row "Sales".'
        ),
        f'The quarterly report of Q1 2027, sheet "{T}", row "Sales"{head}.',
    ]
    assert line["revenueSource"] == line["sources"][2]


def test_a_line_under_a_unit_before_the_money_is_read_in_the_money_s_scale() -> None:
    """A sheet whose title scales a count of employees in thousands before its dollars in
    millions, in a filing whose other titles name its dollars: the line's revenue is in millions.
    A revenue a thousand times too small is no finding, since the checks of a revenue catch one
    too large alone."""
    title = "Segments (Details) employee in Thousands, $ in Millions"
    rows = sheet(title, *COLUMNS[(2027, "Q1")], [("Sales", [1200, 1000])])
    region = sheet(REGION, *COLUMNS[(2027, "Q1")], [("Headcount", [9, 8])])
    held = {(2027, "Q1"): filing(2027, "Q1", 1, revenue=rows, region=region)}
    findings, built = table(one_line(), [Q1], held)
    assert findings == [] and first(built)["revenue"] == 1200e6


@pytest.mark.parametrize("cell", [math.inf, -math.inf, math.nan])
def test_a_cell_that_is_not_finite_is_no_figure(cell: float) -> None:
    f = filing(2027, "Q1", revenue=sheet(T, ["3 Months Ended"], [D1, D0], [("Sales", [cell, 500])]))
    assert read(f, Address("Sales"), 3, d1) == NONE
    assert read(f, Address("Sales"), 3, d0).value == 500e6
    assert figure_rows(sheet(T, ["3 Months Ended"], [D1], [("Sales", [cell])])) == []
    # A newest figure not finite is none, where it made a growth the write's JSON cannot hold.
    no_revenue = replace(Q1, revenue=None)
    findings, built = table(one_line(), [no_revenue], newest([("Sales", [cell, 1000])]))
    assert [(f.where, f.what) for f in findings] == [(ALPHA, NO_FIGURE)] and built is None
    # A figure of the year before not finite is a dash, and the table is stored.
    findings, built = table(one_line(), [Q1], newest([("Sales", [1200, cell])]))
    assert findings == [] and first(built)["growth"] == [None]
    assert json.loads(json.dumps(built, allow_nan=False)) == built


def test_an_integer_beyond_a_float_s_range_is_no_figure() -> None:
    """``math.isfinite`` raises on an integer no float holds: the sheet is read with no error,
    and that cell is no figure."""
    huge = 10**400
    f = filing(2027, "Q1", revenue=sheet(T, ["3 Months Ended"], [D1, D0], [("Sales", [huge, 500])]))
    assert read(f, Address("Sales"), 3, d1) == NONE
    assert read(f, Address("Sales"), 3, d0).value == 500e6
    assert candidates(f, "Sales", 3, d1) == []
    assert figure_rows(sheet(T, ["3 Months Ended"], [D1], [("Sales", [huge])])) == []


def test_the_cells_are_every_cell_read_for_the_line_the_oldest_first() -> None:
    line = first(table(one_line(), [Q1, Q4], FILINGS)[1])
    # The fourth quarter: the year and the nine months, then each a year before; then the first.
    assert line["cells"] == [
        [2, "revenue", 2, 0],
        [3, "revenue", 2, 2],
        [2, "revenue", 2, 1],
        [3, "revenue", 2, 3],
        [1, "revenue", 2, 0],
        [1, "revenue", 2, 1],
    ]
