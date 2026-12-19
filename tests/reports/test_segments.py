"""The reader of a filing report's sheets (spec 2026-12-19 slides segments, 8): a column's span and
date, a sheet's heads and figure rows, the scale, a line's figure by its row and its head, and the
rows a finding offers in its place; on sheets made here in FMP's shape, synthetic."""

from datetime import date
from typing import Any

import pytest
from support.filing_sheets import filing, sheet

from fairband.reports.segments import (
    Address,
    Candidate,
    Cell,
    Read,
    candidates,
    figure_rows,
    read,
    scale,
    spans,
)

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


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Segments (Details) - USD ($) $ in Thousands", 1e3),
        (T, 1e6),
        ("Segments (Details) - USD ($) $ IN BILLIONS", 1e9),
        ("Segments (Details) - USD ($) shares in Thousands, $ in Millions", 1e6),
        ("Segments (Details) - USD ($)", 1.0),
        ("Revenue (Details) - USD ($) $ in Millions", 1e6),
        ("Revenue (Details) - EUR (€) € in Millions", 1e6),
        ("Revenue (Details) - DKK (kr) kr in Thousands", 1e3),
        ("Revenue (Details) - USD ($) shares in Thousands, $ in Millions", 1e6),
        ("Equity (Details) - shares shares in Thousands", 1.0),
        ("Revenue (Details) - USD ($) $ in Billions", 1e9),
    ],
)
def test_the_scale_is_the_title_s(title: str, expected: float) -> None:
    assert scale(title) == expected
    f = filing(2027, "Q1", revenue=sheet(title, ["3 Months Ended"], [D1], [("Sales", [600])]))
    assert read(f, Address("Sales"), 3, d1).value == 600 * expected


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
