"""The slide fields document (spec 2026-12-17 slides view, 10 and 11) and the check of its form on
the synthetic decks of ``support/slides.py``: the smallest a deck may be and the worst case the
limits allow, and the map of the quarter by segment (spec 2026-12-19 slides segments, 7). A
document of another version or with an unknown key is refused with one sentence; every other
failure of form is one finding at the field's path.

The number check runs on the reports fixtures' AAPL, which reports in dollars, and on FXCO
reporting in EUR (``euros``): a report stored whole with the parts of its first section given,
every number of the deck a figure the report published, at its rounding or a coarser one, one of
the document's own cites or one the server writes."""

import re
import sqlite3
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest
from support.engine_companies import fx_inputs, universe_deciles
from support.slides import (
    EARLIER,
    FIGURES,
    GAP,
    GAP_POINTS,
    RANGE,
    deck,
    outlook_with,
    segments_fields,
    worst,
)
from support.web import TODAY

from fairband.engine.route import value_company
from fairband.policy import Policy, load_policy
from fairband.reports.check import headings
from fairband.reports.slides import (
    MOAT_SOURCES,
    NAMES,
    NOT_THE_REPORTS,
    OPTIONAL,
    SEGMENT_ROWS,
    SLIDES,
    VERSION,
    WRONG_FORM,
    Deck,
    MoatSources,
    Refused,
    check_deck,
    figures_of,
    holds,
    published,
    read_fields,
    same_figure,
    same_signing,
    same_unit_word,
    texts,
)
from fairband.store.inbox import Mode
from fairband.store.ledger import Writer
from fairband.store.reports import ReportRow, insert_report, report_row
from fairband.store.snapshots import insert_snapshot, snapshot_row

NOW = datetime(2026, 12, 17, 9, 30, tzinfo=UTC)
WRITER = Writer("agent", "claude-opus-5-5", "claude-code/2.1")


def test_the_smallest_deck_is_read() -> None:
    read, findings = read_fields(deck())
    assert findings == [] and read is not None
    assert read.outlook is None and read.claims is None
    assert read.call.title == deck()["call"]["title"]


def test_the_worst_case_deck_is_read() -> None:
    read, findings = read_fields(worst())
    assert findings == [] and read is not None
    assert len(read.bear.points) == 5 and len(read.claims.rows) == 5


@pytest.mark.parametrize(
    ("change", "sentence"),
    [
        ({"version": "fairband-slides/2"}, "the fields are not of the version fairband-slides/1"),
        ({"appendix": {}}, "unknown key appendix"),
    ],
)
def test_a_document_of_another_form_is_refused(change: dict[str, Any], sentence: str) -> None:
    with pytest.raises(Refused, match=re.escape(sentence)):
        read_fields(deck() | change)


def test_an_unknown_key_inside_a_slide_is_refused() -> None:
    fields = deck()
    fields["bull"]["points"][0]["proofs"] = []
    with pytest.raises(Refused, match=re.escape("unknown key bull.points[0].proofs")):
        read_fields(fields)


def test_every_failure_of_form_is_a_finding() -> None:
    fields = deck()
    fields["call"]["title"] = "w" * 126  # the limit is 125
    fields["call"]["reasons_for"] = ["One.", "Two."]  # three exactly
    fields["bull"]["points"] = [fields["bull"]["points"][0]] * 5  # 2 to 4
    del fields["risks"]
    fields["moat"]["sources"]["brand"]["strength"] = 4
    read, findings = read_fields(fields)
    assert read is None
    assert {(f.where, f.what) for f in findings} == {
        ("call.title", WRONG_FORM),
        ("call.reasons_for", WRONG_FORM),
        ("bull.points", WRONG_FORM),
        ("risks", WRONG_FORM),
        ("moat.sources.brand.strength", WRONG_FORM),
    }
    by_where = {f.where: f.detail for f in findings}
    assert by_where["call.title"] == "at most 125 characters: 126 written"
    assert by_where["bull.points"] == "2 to 4: 5 written"
    assert by_where["risks"] == "the slide is required"


@pytest.mark.parametrize(
    ("path", "value", "where"),
    [
        (("quarter", "rows", 0, "estimate"), "$150.00", "quarter.rows[0]"),  # no surprise
        (("price", "needs"), "9.0%", "price"),  # no assumes
        (("thesis", "waits"), [{"date": "soon", "what": "The results."}], "thesis.waits[0].date"),
        (("business", "total"), "about $150", "business.total"),  # not one figure
        (("valuation", "inputs", 0, "figure"), "$1 to $2", "valuation.inputs[0].figure"),
        (("business", "total"), "EUR 150", "business"),  # the lines are in dollars
    ],
)
def test_the_rules_across_fields(path: tuple[Any, ...], value: Any, where: str) -> None:
    fields = deck()
    node: Any = fields
    for step in path[:-1]:
        node = node[step]
    node[path[-1]] = value
    _, findings = read_fields(fields)
    assert [f.where for f in findings] == [where]


def test_the_counts_across_groups() -> None:
    fields = worst()
    fields["business"]["groups"][1]["items"].append(fields["business"]["groups"][1]["items"][0])
    _, findings = read_fields(fields)
    assert [(f.where, f.detail) for f in findings] == [("business.groups", "7 lines at most: 8")]


def _business(lines: tuple[int, ...], note: bool, facts: bool) -> dict[str, Any]:
    """``worst()`` with The business slide's groups of ``lines`` lines, the note and the facts
    given or not."""
    fields = worst()
    business = fields["business"]
    group, line = business["groups"][0], business["groups"][0]["items"][0]
    business["groups"] = [group | {"items": [dict(line) for _ in range(n)]} for n in lines]
    if note:
        business["note"] = {"name": "w" * 20, "text": "w" * 145}
    if not facts:
        del business["facts"]
    return fields


# The heaviest compositions of 13 rows, each fitting its body under a two-line title, and of 14,
# none fitting with 8px to spare at 1366 and 1920px (spec 2026-12-17 slides view, 10).
@pytest.mark.parametrize(
    ("lines", "note", "facts"),
    [
        ((3, 2, 2), False, False),
        ((2, 2, 2), True, False),
        ((2, 2, 1), False, True),
        ((3, 3), True, True),
        ((4, 3), False, True),
        ((2, 1, 1), True, True),
    ],
)
def test_the_business_slide_holds_thirteen_rows(
    lines: tuple[int, ...], note: bool, facts: bool
) -> None:
    assert read_fields(_business(lines, note, facts))[1] == []


@pytest.mark.parametrize(
    ("lines", "note", "facts"),
    [
        ((4, 3), True, True),
        ((3, 2, 2), True, False),
        ((2, 2, 2), False, True),
        ((2, 2, 1), True, True),
    ],
)
def test_a_fourteenth_row_on_the_business_slide_is_a_finding(
    lines: tuple[int, ...], note: bool, facts: bool
) -> None:
    _, findings = read_fields(_business(lines, note, facts))
    detail = "13 rows at most: 14 (a group takes 2, a line 1, the note 1, the facts 2)"
    assert [(f.where, f.what, f.detail) for f in findings] == [("business", WRONG_FORM, detail)]


def test_the_facts_count_two_rows_however_many() -> None:
    fields = _business((4, 3), False, True)
    fields["business"]["facts"] = fields["business"]["facts"][:1]
    fields["business"]["note"] = {"name": "Interest", "text": "Income on funds held."}
    _, findings = read_fields(fields)
    assert [f.detail for f in findings] == [
        "13 rows at most: 14 (a group takes 2, a line 1, the note 1, the facts 2)"
    ]


def test_a_date_is_a_day_or_a_month() -> None:
    fields = deck()
    fields["thesis"]["waits"] = [
        {"date": "2027-02-25", "what": "The results."},
        {"date": "2027-05", "what": "The tax season's count."},
    ]
    assert read_fields(fields)[1] == []


@pytest.mark.parametrize("written", ["2027-02-30", "2027-13", "25 Feb 2027", "2027"])
def test_a_date_that_is_no_day_or_month_is_a_finding(written: str) -> None:
    fields = deck()
    fields["thesis"]["waits"] = [{"date": written, "what": "The results."}]
    assert [f.where for f in read_fields(fields)[1]] == ["thesis.waits[0].date"]


def test_the_rows_across_the_outlook_s_groups() -> None:
    fields = worst()
    rows = fields["outlook"]["groups"][1]["rows"]
    rows.append(rows[0])
    _, findings = read_fields(fields)
    assert [(f.where, f.detail) for f in findings] == [("outlook.groups", "6 rows at most: 7")]


def test_what_a_report_may_not_hold_may_be_left_out() -> None:
    """A line's growth, which a report may hold for none of its lines; the price's move on the
    next trading day with its note, which a report may not give; and what would lead to a buy, on a
    stance already buy: each may be left out."""
    fields = deck(outlook=outlook_with("$150.00"))
    fields["business"]["groups"][0]["items"][0].pop("growth", None)
    for key in ("move", "move_note"):
        fields["outlook"].pop(key, None)
    fields["thesis"].pop("to_buy", None)
    read, findings = read_fields(fields)
    assert findings == [] and read is not None and read.outlook is not None
    assert read.business.groups[0].items[0].growth is None
    assert (read.outlook.move, read.outlook.move_note, read.thesis.to_buy) == (None, None, None)


@pytest.mark.parametrize("left_out", ["move", "move_note"])
def test_the_move_and_its_note_are_given_together(left_out: str) -> None:
    outlook = outlook_with("$150.00") | {"move": "+4.3%", "move_note": "The shares rose."}
    del outlook[left_out]
    _, findings = read_fields(deck(outlook=outlook))
    assert [(f.where, f.detail) for f in findings] == [
        ("outlook", "move and move_note are given together or not at all")
    ]


def test_an_outlook_row_has_no_note() -> None:
    """A row's fields say what the outlook is now, its step, the earlier outlook and its gap to the
    analysts' average; a row takes no free words, so ``note`` is a key the fields do not name."""
    fields = deck(outlook=outlook_with("$150.00", note="Adjusted basis"))
    with pytest.raises(Refused, match=re.escape("unknown key outlook.groups[0].rows[0].note")):
        read_fields(fields)


@pytest.mark.parametrize("step", ["Raised", "Held", "Cut"])
@pytest.mark.parametrize("before", ["$1.70 to $1.80 billion", "$1.75 billion"])
def test_an_outlook_row_gives_its_earlier_outlook(step: str, before: str) -> None:
    """The earlier outlook of the same measure for the same period, a range or one figure, on a
    step against it; optional, since the writer may not hold it."""
    read, findings = read_fields(deck(outlook=outlook_with("$150.00", step=step, before=before)))
    assert findings == [] and read is not None and read.outlook is not None
    assert read.outlook.groups[0].rows[0].before == before
    read, findings = read_fields(deck(outlook=outlook_with("$150.00", step=step)))
    assert findings == [] and read is not None and read.outlook is not None
    assert read.outlook.groups[0].rows[0].before is None


@pytest.mark.parametrize(
    ("before", "detail"),
    [
        ("$2,280 to $2,320 million", None),  # 24 characters
        ("$12,280 to $2,320 million", "at most 24 characters: 25 written"),
        ("$1,212,280,000,000,000.50", "at most 24 characters: 25 written"),  # one figure
    ],
)
def test_an_earlier_outlook_holds_24_characters(before: str, detail: str | None) -> None:
    """The step cell holds the step word, "was" and the earlier outlook on one line in the worst
    case, so the earlier outlook has a limit as a text has: a longer one is a finding at its
    path."""
    fields = deck(outlook=outlook_with("$150.00", before=before))
    found = [(f.where, f.what, f.detail) for f in read_fields(fields)[1]]
    assert found == (
        [] if detail is None else [("outlook.groups[0].rows[0].before", WRONG_FORM, detail)]
    )


def test_an_outlook_first_given_has_no_earlier_outlook() -> None:
    fields = deck(outlook=outlook_with("$150.00", step="First given", before="$1.75 billion"))
    assert [(f.where, f.what, f.detail) for f in read_fields(fields)[1]] == [
        (
            "outlook.groups[0].rows[0]",
            WRONG_FORM,
            "First given has no earlier outlook: leave out before",
        )
    ]
    assert read_fields(deck(outlook=outlook_with("$150.00", step="First given")))[1] == []


@pytest.mark.parametrize("before", ["about $1.75 billion", "$1.70 to $1.80 to $1.90", "Q3"])
def test_an_earlier_outlook_that_is_no_figure_or_range_is_a_finding(before: str) -> None:
    fields = deck(outlook=outlook_with("$150.00", before=before))
    assert [(f.where, f.what, f.detail) for f in read_fields(fields)[1]] == [
        (
            "outlook.groups[0].rows[0].before",
            WRONG_FORM,
            (
                "one figure as a report cites one, or two joined by 'to' with the unit on each or"
                " on the second alone, such as $2,310 to $2,340 million"
            ),
        )
    ]


@pytest.mark.parametrize(
    "against", ["−2.5%", "+0.4 points", "0.0%", "+0.4 percentage points", "-2.5 pp"]
)
def test_an_outlook_s_gap_is_in_percent_or_in_points(against: str) -> None:
    fields = deck(outlook=outlook_with("$150.00", against=against))
    assert read_fields(fields)[1] == []


GAP_WORDS = "the gap to the analysts' average in percent or in points, such as −2.5% or +0.4 points"
FIGURE_WORDS = "one figure as a report cites one, such as $12.50, 9.0%, 1.20x or EUR 1,200 million"


@pytest.mark.parametrize(
    ("against", "detail"),
    [
        ("$150.00", GAP_WORDS),  # the analysts' average itself, an amount
        ("1.20x", GAP_WORDS),
        ("150", GAP_WORDS),
        ("EUR 150", GAP_WORDS),
        ("+3 years", GAP_WORDS),
        ("about 2%", FIGURE_WORDS),  # no figure at all: a figure field's own finding
    ],
)
def test_an_outlook_s_gap_in_another_unit_is_a_finding(against: str, detail: str) -> None:
    fields = deck(outlook=outlook_with("$150.00", against=against))
    assert [(f.where, f.what, f.detail) for f in read_fields(fields)[1]] == [
        ("outlook.groups[0].rows[0].against", WRONG_FORM, detail)
    ]


def test_the_price_s_growth_names_what_grows() -> None:
    """``growth_of`` names the growth of ``needs`` and ``assumes``, the earnings' or the revenue's,
    and goes with them."""
    fields = deck()
    fields["price"] |= {"needs": "4.8%", "assumes": "7.0%", "growth_of": "revenue"}
    read, findings = read_fields(fields)
    assert findings == [] and read is not None and read.price.growth_of == "revenue"
    fields["price"]["growth_of"] = "sales"
    assert [f.where for f in read_fields(fields)[1]] == ["price.growth_of"]
    fields["price"] = {"title": "The price is above the value.", "growth_of": "earnings"}
    assert [(f.where, f.detail) for f in read_fields(fields)[1]] == [
        ("price", "growth_of is given with needs and assumes")
    ]


def test_a_count_is_a_finding_beside_its_items_own() -> None:
    fields = deck()
    point = fields["bull"]["points"][0] | {"head": "w" * 51}
    fields["bull"]["points"] = [point] * 5
    _, findings = read_fields(fields)
    assert [(f.where, f.detail) for f in findings] == [
        *((f"bull.points[{i}].head", "at most 50 characters: 51 written") for i in range(5)),
        ("bull.points", "2 to 4: 5 written"),
    ]


def test_an_unknown_key_is_refused_whatever_else_fails() -> None:
    fields = deck()
    fields["bull"]["points"] = [fields["bull"]["points"][0] | {"proofs": []}] * 5
    with pytest.raises(Refused, match=re.escape("unknown key bull.points[0].proofs")):
        read_fields(fields)


@pytest.mark.parametrize("fields", [[], "fields", None])
def test_a_document_that_is_no_object_is_refused(fields: Any) -> None:
    with pytest.raises(Refused, match="the fields are not a JSON object"):
        read_fields(fields)


def test_a_document_with_no_version_is_refused() -> None:
    fields = deck()
    del fields["version"]
    with pytest.raises(Refused, match=re.escape(f"not of the version {VERSION}")):
        read_fields(fields)


def test_a_text_is_stripped_and_not_empty() -> None:
    fields = deck()
    fields["call"]["thesis"] = "  The price is $150.00.  "
    fields["financials"]["title"] = "   "
    findings = read_fields(fields)[1]
    assert [(f.where, f.detail) for f in findings] == [("financials.title", "the text is empty")]
    del fields["financials"]["title"]
    assert [(f.where, f.detail) for f in read_fields(fields)[1]] == [
        ("financials.title", "Field required"),
    ]
    fields["financials"]["title"] = "The record."
    read, _ = read_fields(fields)
    assert read is not None and read.call.thesis == "The price is $150.00."


@pytest.mark.parametrize(
    "figure",
    [
        "$150.00",
        "−0.7%",
        "+12.1%",
        "(0.7%)",
        "12.3x",
        "10 years",
        "6.2 points",
        "6.2 percentage points",
        "$18.4 billion",
        "1,200 million",
        "EUR 1,200 million",
        "−SEK 1,500",
    ],
)
def test_a_figure_is_one_number_as_a_cite_writes_one(figure: str) -> None:
    fields = deck()
    fields["valuation"]["inputs"][0]["figure"] = figure
    assert read_fields(fields)[1] == []


@pytest.mark.parametrize(
    "figure",
    ["", "about 9%", "9% to 10%", "€150", "EUR $150", "EUR 9%", "9 points of growth", "Q3"],
)
def test_a_figure_field_with_more_or_less_than_one_number_is_a_finding(figure: str) -> None:
    fields = deck()
    fields["valuation"]["inputs"][0]["figure"] = figure
    assert [f.where for f in read_fields(fields)[1]] == ["valuation.inputs[0].figure"]


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("$2,310 to $2,340 million", True),
        ("$2,310 million to $2.34 billion", True),
        ("9 to 10%", True),
        ("2,310 to EUR 2,340 million", True),
        ("9.0%", True),  # a figure alone
        ("$2,310 to 2,340 million", False),  # the unit on the first alone
        ("9% to 10x", False),
        ("EUR 2,310 to 2,340 million", False),
        ("9% to 10% to 11%", False),
        ("9%-10%", False),
    ],
)
def test_a_range_is_two_figures_the_unit_on_each_or_the_second(written: str, read: bool) -> None:
    fields = deck(outlook=outlook_with(written))
    where = [f.where for f in read_fields(fields)[1]]
    assert where == ([] if read else ["outlook.groups[0].rows[0].range"])


def test_the_revenues_are_amounts_of_one_currency() -> None:
    fields = deck()
    business = fields["business"]
    business["total"] = business["groups"][0]["revenue"] = "EUR 150"
    business["groups"][0]["items"][0]["revenue"] = "EUR 150"
    assert read_fields(fields)[1] == []
    business["groups"][0]["items"][0]["revenue"] = "150"
    assert [(f.where, f.detail) for f in read_fields(fields)[1]] == [
        ("business", "the revenues are amounts of one currency"),
    ]
    business["total"] = business["groups"][0]["revenue"] = "9.0%"
    business["groups"][0]["items"][0]["revenue"] = "9.0%"
    assert [f.where for f in read_fields(fields)[1]] == ["business"]  # not amounts


@pytest.mark.parametrize(
    ("slide", "opening"),
    [("bull", "The bull case:"), ("bear", "The bear case:"), ("thesis", "The thesis:")],
)
def test_the_cases_and_the_thesis_title_open_with_their_words(slide: str, opening: str) -> None:
    fields = deck()
    fields[slide]["title"] = f"{opening} demand outlasts the cycle."
    assert read_fields(fields)[1] == []
    for title in (
        "Demand outlasts the cycle.",
        f"{opening}demand outlasts the cycle.",  # no space
        f"{opening}  demand outlasts the cycle.",  # two spaces
        opening,  # the opening alone
        f"{opening} ",
        f"{opening.lower()} demand outlasts the cycle.",
    ):
        fields[slide]["title"] = title
        assert [(f.where, f.what, f.detail) for f in read_fields(fields)[1]] == [
            (f"{slide}.title", WRONG_FORM, f'the title opens with "{opening}"'),
        ], title


def test_the_limit_of_a_title_holds_its_opening() -> None:
    fields = deck()
    fields["bull"]["title"] = "The bull case: " + "w" * 111
    findings = read_fields(fields)[1]
    assert [(f.where, f.detail) for f in findings] == [
        ("bull.title", "at most 125 characters: 126 written"),
    ]


def test_the_deck_s_keys_are_the_slides_in_order() -> None:
    assert tuple(Deck.model_fields) == SLIDES
    assert tuple(NAMES) == SLIDES
    assert OPTIONAL < set(SLIDES)
    assert tuple(MoatSources.model_fields) == MOAT_SOURCES


def test_a_deck_with_segments_reads() -> None:
    read, findings = read_fields(deck(segments=segments_fields()))
    assert findings == [] and read is not None and read.segments is not None
    assert read.segments.groups[0].lines[0].heads  # a list, as written


def test_a_deck_without_segments_is_as_valid_as_before() -> None:
    read, findings = read_fields(deck())
    assert findings == [] and read is not None and read.segments is None


def test_segments_stands_sixth() -> None:
    assert SLIDES.index("segments") == SLIDES.index("quarter") + 1 == 5
    assert NAMES["segments"] == "The quarter by segment" and "segments" in OPTIONAL


def test_a_line_s_heads_left_out_read_as_an_empty_list_and_stay_left_out() -> None:
    """A line's ``heads`` left out reads as an empty list, any head or none; the stored document,
    the deck dumped with what was set alone, leaves it out still."""
    read, _ = read_fields(deck(segments=segments_fields()))
    assert read is not None and read.segments is not None
    line = read.segments.groups[0].lines[1]
    assert line.heads == [] and "heads" not in line.model_dump(exclude_unset=True)


def _group(lines: int) -> dict[str, Any]:
    """A group of the quarter by segment of ``lines`` lines, with no row of its own."""
    return {"name": "Parts", "lines": [{"name": "Part", "row": "Parts"}] * lines}


@pytest.mark.parametrize(
    ("change", "where"),
    [
        (lambda s: s["groups"][0].pop("revenue"), "segments.groups[0]"),  # profit, no revenue
        (lambda s: s["groups"][1].update(margin="gross"), "segments.groups[1]"),  # no profit
        # sixteen rows, three bands, twelve lines and the note, each group within its nine
        (lambda s: s.update(groups=[_group(4), _group(4), _group(4)]), "segments.groups"),
        (
            lambda s: s["groups"][0]["lines"][0].update(heads=["a", "b", "c", "d"]),
            "segments.groups[0].lines[0].heads",
        ),
        (lambda s: s.update(intersegment=False), "segments.intersegment"),
    ],
)
def test_a_map_of_the_wrong_form_is_a_finding(
    change: Callable[[dict[str, Any]], object], where: str
) -> None:
    s = segments_fields()
    change(s)
    read, findings = read_fields(deck(segments=s))
    assert read is None and [f.where for f in findings] == [where]


# The maps at the budget of ten rows the Slides view measured (spec 2026-12-19 slides segments,
# 7): each group's lines and the count of notes.
SEGMENT_MAPS = [
    ((2, 2, 2), 2),
    ((3, 2, 2), 0),
    ((4, 3), 2),
    ((4, 4), 0),
    ((8,), 2),
    ((9,), 0),
]
NOTE = {"name": "Support", "text": "Support took in the training business this year."}
OVER_BUDGET = (
    f"{SEGMENT_ROWS} rows at most: {SEGMENT_ROWS + 1} (a group takes 1, a line 1, the notes 1)"
)


def _mapped(lines: tuple[int, ...], notes: int) -> dict[str, Any]:
    """A deck whose quarter by segment holds groups of ``lines`` lines and ``notes`` notes."""
    s = segments_fields()
    s["groups"] = [_group(n) for n in lines]
    s["notes"] = [NOTE] * notes
    return deck(segments=s)


@pytest.mark.parametrize(("lines", "notes"), SEGMENT_MAPS)
def test_a_map_holds_ten_rows(lines: tuple[int, ...], notes: int) -> None:
    """A line takes a row, a group's band a row, and the notes, one or two, a row together: each
    map of ten rows reads."""
    assert SEGMENT_ROWS == 10
    assert read_fields(_mapped(lines, notes))[1] == []


@pytest.mark.parametrize(("lines", "notes"), [m for m in SEGMENT_MAPS if m[0] != (9,)])
def test_an_eleventh_row_of_a_map_is_a_finding(lines: tuple[int, ...], notes: int) -> None:
    """Each map of ten rows with one line more, in its first group: the budget's finding at
    ``segments.groups``. The map of one group of nine takes no line more: its group's count."""
    more = (lines[0] + 1, *lines[1:])
    _, findings = read_fields(_mapped(more, notes))
    assert [(f.where, f.what, f.detail) for f in findings] == [
        ("segments.groups", WRONG_FORM, OVER_BUDGET)
    ]


def test_a_group_holds_nine_lines() -> None:
    _, findings = read_fields(_mapped((10,), 0))
    assert [(f.where, f.detail) for f in findings] == [
        ("segments.groups[0].lines", "1 to 9: 10 written")
    ]


def test_one_note_and_two_count_the_same() -> None:
    assert read_fields(_mapped((2, 2, 2), 1))[1] == read_fields(_mapped((2, 2, 2), 2))[1] == []
    one = read_fields(_mapped((3, 2, 2), 1))[1]
    two = read_fields(_mapped((3, 2, 2), 2))[1]
    assert [f.detail for f in one] == [f.detail for f in two] == [OVER_BUDGET]


def test_the_number_check_reads_the_title_and_the_notes_alone() -> None:
    s = segments_fields()
    line = s["groups"][0]["lines"][0]
    line.update(name="Suite 365", row="Revenue 365", heads=["Plan 2400 | Tools"])
    read, _ = read_fields(deck(segments=s))
    assert read is not None
    paths = [path for path, _, _ in texts(read) if path.startswith("segments")]
    assert paths == ["segments.title", "segments.notes[0].name", "segments.notes[0].text"]


def test_the_smallest_deck_holds_its_figures_where_figures_says() -> None:
    fields = deck(outlook=outlook_with("$150.00"))
    for path, figure in FIGURES.items():
        assert _at(fields, path) and set(_at(fields, path)) == {figure}, path
    assert set(FIGURES.values()) == {"$150.00"}


def test_the_worst_case_deck_is_at_every_limit() -> None:
    fields = worst()
    # segments: the page draws a table the write stores, so worst()'s fields leave the map out
    assert fields.keys() == {"version", *SLIDES} - {"segments"}
    assert len(fields["call"]["title"]) == 125 and len(fields["call"]["thesis"]) == 320
    assert [len(g["items"]) for g in fields["business"]["groups"]] == [4, 3]  # 13 rows
    assert len(fields["business"]["facts"]) == 3 and "note" not in fields["business"]
    assert all("growth" in line for g in fields["business"]["groups"] for line in g["items"])
    assert {"move", "move_note"} <= fields["outlook"].keys() and "to_buy" in fields["thesis"]
    assert fields["price"]["growth_of"] == "earnings"  # the longer of the row's two names
    assert sum(len(g["rows"]) for g in fields["outlook"]["groups"]) == 6
    outlook_rows = [r for g in fields["outlook"]["groups"] for r in g["rows"]]
    assert {r["step"] for r in outlook_rows} == {"Raised", "Held", "Cut", "First given"}
    # each row its gap, in percent but the last row's in points, and each but the one first given
    # its earlier outlook, a range at its limit
    assert [r.get("before") for r in outlook_rows] == [EARLIER] * 3 + [None] + [EARLIER] * 2
    assert len(EARLIER) == 24  # the earlier outlook's limit
    assert [r["against"] for r in outlook_rows] == [GAP] * 5 + [GAP_POINTS]
    positions = [r["position"] for r in fields["claims"]["rows"]]
    assert sorted(positions) == ["Accepted", "Accepted", "Held open", "Held open", "Rejected"]
    fields["segments"] = segments_fields() | {"title": fields["call"]["title"]}  # at its 125
    assert {len(fields[slide]["title"]) for slide in SLIDES} == {125}
    assert fields["bear"]["title"].startswith("The bear case: Words")
    for slide in SLIDES:
        fields[slide]["title"] += "s"
    findings = read_fields(fields)[1]
    assert [(f.where, f.detail) for f in findings] == [
        (f"{slide}.title", "at most 125 characters: 126 written") for slide in SLIDES
    ]


# The limits of slides 1 to 6's texts that the Slides view's measure set (spec 2026-12-17 slides
# view, 10): each fits its room under a two-line title with 8px to spare.
@pytest.mark.parametrize(
    ("path", "limit"),
    [
        ("call.reasons_for[*]", 110),
        ("call.main_risks[*]", 110),
        ("business.groups[*].items[*].driver", 85),
        ("business.facts[*].label", 75),
        ("moat.sets[*].label", 30),
        ("outlook.positives[*]", 40),
        ("outlook.negatives[*]", 40),
    ],
)
def test_a_text_of_slides_1_to_6_is_held_to_its_limit(path: str, limit: int) -> None:
    fields = worst()
    assert {len(text) for text in _at(fields, path)} == {limit}
    steps: list[Any] = [0 if s == "[*]" else s for s in re.findall(r"[^.\[\]]+|\[\*\]", path)]
    node: Any = fields
    for step in steps[:-1]:
        node = node[step]
    node[steps[-1]] += "s"  # the first item's text, one character over
    findings = read_fields(fields)[1]
    assert [(f.where, f.detail) for f in findings] == [
        (path.replace("[*]", "[0]"), f"at most {limit} characters: {limit + 1} written")
    ]


# The limits of slides 7 to 13's texts that the Slides view's measure set (spec 2026-12-17 slides
# view, 10): each fits its room under a two-line title with 8px to spare.
@pytest.mark.parametrize(
    ("path", "limit"),
    [
        ("claims.frame", 130),
        ("claims.rows[*].claim", 80),
        ("claims.rows[*].shows", 95),
        ("thesis.model[*].label", 65),
        ("valuation.bridge_note", 85),
        ("valuation.grid_note", 70),
        ("valuation.moats[*].label", 30),
    ],
)
def test_a_text_of_slides_7_to_13_is_held_to_its_limit(path: str, limit: int) -> None:
    test_a_text_of_slides_1_to_6_is_held_to_its_limit(path, limit)


def test_the_risks_slide_holds_six_kill_criteria() -> None:
    """Six rows of kill criteria fit the slide under a two-line title; a seventh is a finding."""
    fields = worst()
    assert [c["id"] for c in fields["risks"]["criteria"]] == [1, 2, 3, 4, 5, 6]
    fields["risks"]["criteria"].append({"id": 7})
    assert [(f.where, f.detail) for f in read_fields(fields)[1]] == [
        ("risks.criteria", "0 to 6: 7 written")
    ]


def test_the_business_slide_s_note_is_held_to_its_limit() -> None:
    fields = worst()
    del fields["business"]["facts"]
    fields["business"]["note"] = {"name": "w" * 20, "text": "w" * 145}
    assert read_fields(fields)[1] == []
    fields["business"]["note"]["text"] += "w"
    assert [(f.where, f.detail) for f in read_fields(fields)[1]] == [
        ("business.note.text", "at most 145 characters: 146 written")
    ]


def _at(fields: Any, path: str) -> list[Any]:
    """Every value at ``path``, a ``[*]`` standing for each item of a list."""
    found = [fields]
    for step in re.findall(r"[^.\[\]]+|\[\*\]", path):
        if step == "[*]":
            found = [item for value in found for item in value]
        else:
            found = [value[step] for value in found]
    return found


@pytest.mark.parametrize(
    ("written", "cite", "same"),
    [
        ("9%", "9.0%", True),
        ("$120", "$120.40", True),
        ("$123", "$120.40", False),
        ("$18.4 billion", "$18,448 million", True),
        ("$18,448 million", "$18.4 billion", False),  # finer than the report
        ("12.3x", "12.34x", True),
        ("15.3", "15.26x", True),  # "15.3 times"
        ("10", "10 years", True),
        ("9%", "9.0x", False),
        ("0.7%", "−0.7%", True),  # the words carry the direction
        ("−0.7%", "-0.7%", True),
        ("+0.7%", "−0.7%", False),
        ("+12.1%", "12.1%", True),
        ("6.2 points", "6.2 percentage points", True),
        ("EUR 1,200 million", "1,200,000,000", True),
        ("$1,200 million", "1,200,000,000", False),
        ("about 9%", "9.0%", False),  # not one number
    ],
)
def test_a_figure_against_a_cite(written: str, cite: str, same: bool) -> None:
    assert same_figure(written, cite) is same


@pytest.mark.parametrize(
    ("written", "cite", "same"),
    [
        ("EUR 1,200 million", "EUR 1,200,000,000", True),
        ("EUR 1,200 million", "SEK 1,200,000,000", False),
        ("1,200 million", "SEK 1,200,000,000", True),
        ("EUR 1,200 million", "$1,200,000,000", False),
        ("(0.7%)", "−0.7%", True),
        ("(0.7%)", "0.7%", False),
    ],
)
def test_a_figure_s_code_and_sign_against_a_cite_s(written: str, cite: str, same: bool) -> None:
    assert same_figure(written, cite) is same


@pytest.mark.parametrize(
    ("written", "cite", "word", "signing"),
    [
        ("−12.3 points", "-12.3 pp", True, True),
        ("−12.3 points", "−12.3%", False, True),  # the check holds it, the footnote ranks it last
        ("(12.3 percentage points)", "12.3pp", True, False),
        ("12.3%", "12.3 percent", True, True),
        ("+13.0%", "13.0%", True, False),
        ("$150", "+$150", True, False),
        ("1.20x", "1.2x", True, True),  # no word of points: other units are not concerned
    ],
)
def test_a_figure_s_unit_word_and_sign_for_its_footnote(
    written: str, cite: str, word: bool, signing: bool
) -> None:
    """The footnote's two readers beside the rounding (``slides_page``): points against percent,
    and a sign against none."""
    assert same_unit_word(written, cite) is word
    assert same_signing(written, cite) is signing


@pytest.mark.parametrize(
    ("text", "whole", "figures"),
    [
        ("$150.00", True, ["$150.00"]),
        ("$2,310 to $2,340 million", True, ["$2,310 million", "$2,340 million"]),
        ("$2,310 million to $2.34 billion", True, ["$2,310 million", "$2.34 billion"]),
        ("9 to 10%", True, ["9%", "10%"]),
        ("2,310 to EUR 2,340 million", True, ["EUR 2,310 million", "EUR 2,340 million"]),
        ("2,310 to $2,340 million", True, ["$2,310 million", "$2,340 million"]),
        ("Growth of 9% at a price of $150 in 2026.", False, ["9%", "$150"]),
        # a + directly before a quantity of words is its sign, before a currency's sign too
        ("Revenue grew +0.7% in the quarter.", False, ["+0.7%"]),
        ("A gain of +$150 on +12 stores.", False, ["+$150", "+12"]),
        # a + that is no sign: a sum, one after a word or a number, one after a word glued on
        ("2.25% + 1.5% from R&D+ over 10+ years", False, ["2.25%", "1.5%", "10"]),
        ("R&D+12.5% of sales and 3+6.25% a year", False, ["12.5%", "6.25%"]),
    ],
)
def test_the_figures_of_a_text(text: str, whole: bool, figures: list[str]) -> None:
    assert figures_of(text, whole) == figures


def test_the_texts_of_a_deck_leave_out_its_choices_dates_and_ids() -> None:
    read, _ = read_fields(worst() | {"segments": segments_fields()})
    assert read is not None
    found = {path: (text, whole) for path, text, whole in texts(read)}
    assert found["call.title"] == (worst()["call"]["title"], False)
    assert found["call.needs"] == (worst()["call"]["needs"], False)  # words
    assert found["price.needs"] == ("$150.00", True)  # a figure
    assert found["outlook.groups[0].rows[0].range"] == (RANGE, True)
    assert found["outlook.groups[0].rows[0].before"] == (EARLIER, True)  # a range, whole
    assert found["outlook.groups[0].rows[0].against"] == (GAP, True)
    assert "outlook.groups[0].rows[3].before" not in found  # first given
    assert found["moat.sources.brand.text"][1] is False
    assert found["thesis.waits[1].what"][1] is False
    left_out = ("strength", "position", "step", "date", "id", "growth_of")
    assert read.price.growth_of == "earnings"  # given, and left out
    assert not [p for p in found if p.rpartition(".")[2] in left_out]
    slides = list(dict.fromkeys(path.partition(".")[0] for path in found))
    assert slides == list(SLIDES)  # in the deck's order
    assert list(found)[-1] == "risks.criteria[5].latest_label"


def test_a_published_cite_carries_the_code_the_text_before_it_names() -> None:
    sections = [
        {
            "heading": "Summary",
            "parts": [
                "Revenue of SEK ",
                {"cite": "1,500,000,000", "ref": "x:1"},
                ", margin SEK ",
                {"cite": "9.0%", "ref": "x:2"},  # no amount
                " and ",
                {"cite": "$150.00", "ref": "x:3"},
                " EPS ",
            ],
        },
        {"heading": "The business", "parts": [{"cite": "1,200", "ref": "x:4"}]},
    ]
    assert published(sections) == [
        {"cite": "SEK 1,500,000,000", "ref": "x:1"},
        {"cite": "9.0%", "ref": "x:2"},
        {"cite": "$150.00", "ref": "x:3"},
        {"cite": "1,200", "ref": "x:4"},  # a new section: no text before it
    ]


def _report(
    conn: sqlite3.Connection,
    sid: int,
    *parts: Any,
    mode: Mode = "full report",
    symbol: str = "AAPL",
) -> ReportRow:
    """A report of ``symbol`` on snapshot ``sid`` in ``mode``, its first section's parts
    ``parts`` and every other section plain words."""
    sections: list[dict[str, Any]] = [
        {"heading": h, "parts": ["Plain words."]} for h in headings(mode)
    ]
    sections[0]["parts"] = list(parts)
    report_id = insert_report(
        conn, symbol, mode, "hold", sections, None, sid, None, None, None, WRITER, NOW
    )
    found = report_row(conn, report_id)
    assert found is not None
    return found


def _run(
    conn: sqlite3.Connection,
    report: ReportRow,
    fields: dict[str, Any],
    *,
    reused: ReportRow | None = None,
    cites: Sequence[Mapping[str, object]] = (),
    server: Sequence[str] = (),
    criteria: Mapping[int, str] | None = None,
    changes: int = 0,
    latest_id: int | None = None,
) -> tuple[list[Any], list[dict[str, Any]]]:
    """The number check of ``fields`` against ``report``, the company's latest snapshot the
    report's own unless ``latest_id`` is given; ``criteria`` the report's kill criteria by id, none
    unless given, and ``changes`` its bridge's."""
    read, findings = read_fields(fields)
    assert findings == [] and read is not None
    latest = report.snapshot_id if latest_id is None else latest_id
    policy = load_policy()
    kills = criteria or {}
    return check_deck(
        conn, report, reused, read, cites, server, kills, changes, latest, policy, None
    )


def _criteria(count: int) -> dict[int, str]:
    """Kill criteria of ids 1 to ``count``, each a short text."""
    return {i: "Growth falls below the line." for i in range(1, count + 1)}


def _text(length: int) -> str:
    """A kill criterion's text of ``length`` characters."""
    return ("Sales fall. " * 30)[:length]


def test_the_report_s_figures_pass_and_another_fails(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    sid = snapshots["AAPL"]
    report = _report(conn, sid, {"cite": "$150.00", "ref": f"snapshot:{sid}/price"})
    assert _run(conn, report, deck())[0] == []
    fields = deck()
    fields["call"]["thesis"] = "The value is $131 a share against a price of $150."
    findings, _ = _run(conn, report, fields)
    assert [(f.where, f.what) for f in findings] == [("call.thesis: $131", NOT_THE_REPORTS)]


@pytest.mark.parametrize(("cite", "held"), [("−0.7%", False), ("0.7%", True), ("+0.7%", True)])
def test_a_plus_in_words_is_the_figure_s_sign(
    conn: sqlite3.Connection, snapshots: dict[str, int], cite: str, held: bool
) -> None:
    """A + written directly before a quantity in a field of words is its sign, as in a figure
    field (section 11, rule 1): "+0.7%" in a title and in a point's text fails on a reported
    "−0.7%" and passes on "0.7%" and on "+0.7%"."""
    report = _report(
        conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"}, {"cite": cite, "ref": "x:2"}
    )
    fields = deck()
    fields["bull"]["title"] = "The bull case: sales grew +0.7% in the quarter."
    fields["bull"]["points"][0]["text"] = "Orders grew +0.7% on a year before."
    findings, _ = _run(conn, report, fields)
    wrong = [
        ("bull.title: +0.7%", NOT_THE_REPORTS),
        ("bull.points[0].text: +0.7%", NOT_THE_REPORTS),
    ]
    assert [(f.where, f.what) for f in findings] == ([] if held else wrong)


def test_a_plus_before_an_amount_or_a_plain_number_in_words_is_its_sign(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    sid = snapshots["AAPL"]
    report = _report(conn, sid, {"cite": "$150.00", "ref": "x:1"}, {"cite": "-12", "ref": "x:2"})
    fields = deck()
    fields["call"]["thesis"] = "A gain of +$150 on +12 stores."
    findings, _ = _run(conn, report, fields)
    assert [(f.where, f.what) for f in findings] == [("call.thesis: +12", NOT_THE_REPORTS)]
    fields["call"]["thesis"] = "A gain of +$150 on 12 stores, R&D+12 and 3+12 rivals."
    assert _run(conn, report, fields)[0] == []


def test_a_report_s_figure_passes_whatever_the_store_holds_now(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    gone = {"cite": "$4,210 million", "ref": "estimate:AAPL/2099-Q1/revenue"}  # resolves nowhere
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"}, gone)
    fields = deck()
    fields["call"]["thesis"] = "Analysts expected $4.2 billion; the price is $150."
    assert _run(conn, report, fields)[0] == []


def test_a_review_s_deck_may_use_the_full_report_s_figures(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    sid = snapshots["AAPL"]
    full = _report(conn, sid, {"cite": "18.5%", "ref": "x:1"}, {"cite": "$150.00", "ref": "x:2"})
    review = _report(conn, sid, {"cite": "$150.00", "ref": "x:2"}, mode="valuation review")
    fields = deck()
    fields["call"]["thesis"] = "Growth of 18.5% at a price of $150."
    assert _run(conn, review, fields)[0] != []
    assert _run(conn, review, fields, reused=full)[0] == []


def test_a_range_takes_the_second_figure_s_unit(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    low = {"cite": "$2,310 million", "ref": "x:1"}
    high = {"cite": "$2,340 million", "ref": "x:2"}
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:3"}, low, high)
    fields = deck(outlook=outlook_with("$2,310 to $2,340 million"))
    assert _run(conn, report, fields)[0] == []


def test_an_earlier_outlook_s_figures_stand_on_the_report(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    """The earlier outlook is a range or a figure as ``range`` is: each of its figures stands on a
    figure the report published, the second's unit given to the first, and one it does not hold
    is a finding at the field's path and the figure."""
    earlier = ({"cite": "$1.70 billion", "ref": "x:1"}, {"cite": "$1.80 billion", "ref": "x:2"})
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:3"}, *earlier)
    held = deck(outlook=outlook_with("$150.00", before="$1.70 to $1.80 billion"))
    assert _run(conn, report, held)[0] == []
    one = deck(outlook=outlook_with("$150.00", before="$1.8 billion"))  # coarser
    assert _run(conn, report, one)[0] == []
    fields = deck(outlook=outlook_with("$150.00", before="$1.70 to $1.85 billion"))
    findings, _ = _run(conn, report, fields)
    assert [(f.where, f.what) for f in findings] == [
        ("outlook.groups[0].rows[0].before: $1.85 billion", NOT_THE_REPORTS)
    ]


def test_an_amount_in_another_currency(conn: sqlite3.Connection, snapshots: dict[str, int]) -> None:
    report = _report(
        conn,
        snapshots["AAPL"],
        {"cite": "$150.00", "ref": "x:1"},
        "Revenue of EUR ",
        {"cite": "1,200,000,000", "ref": "x:2"},
    )
    fields = deck()
    fields["valuation"]["inputs"][0]["figure"] = "EUR 1,200 million"
    assert _run(conn, report, fields)[0] == []
    fields["valuation"]["inputs"][0]["figure"] = "$1,200 million"
    assert [f.where for f in _run(conn, report, fields)[0]] == [
        "valuation.inputs[0].figure: $1,200 million",
    ]


@pytest.mark.parametrize(
    ("figure", "held"),
    [
        ("SEK 1,500 million", True),
        ("1,500 million", True),  # no code: the number alone
        ("EUR 1,500 million", False),  # a currency the report does not use
        ("$1,500 million", False),
        ("1.20", True),
        ("EPS 1.20", False),  # no cite in a currency named EPS
        ("SEK 1.20", False),
    ],
)
def test_a_figure_with_a_code_stands_on_a_cite_in_that_currency(
    conn: sqlite3.Connection, snapshots: dict[str, int], figure: str, held: bool
) -> None:
    report = _report(
        conn,
        snapshots["AAPL"],
        {"cite": "$150.00", "ref": "x:1"},
        " on revenue of SEK ",
        {"cite": "1,500,000,000", "ref": "x:2"},
        " and earnings a share of ",
        {"cite": "1.20", "ref": "x:3"},
    )
    fields = deck()
    fields["valuation"]["inputs"][0]["figure"] = figure
    findings = _run(conn, report, fields)[0]
    assert [f.where for f in findings] == (
        [] if held else [f"valuation.inputs[0].figure: {figure}"]
    )


@pytest.fixture
def euros(conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]) -> int:
    """The snapshot of FXCO (``support.engine_companies.fx_inputs``) reporting in EUR at 8.0 a
    dollar, under AAPL's refresh."""
    aapl = snapshot_row(conn, snapshots["AAPL"])
    assert aapl is not None
    valued = value_company(replace(fx_inputs(), currency="EUR"), universe_deciles(), policy, TODAY)
    return insert_snapshot(conn, valued, aapl.refresh_id, clock=lambda: NOW)


@pytest.mark.parametrize(
    ("figure", "held"),
    [
        ("EUR 1,200 million", True),  # the reporting currency, named by its sign
        ("1,200 million", True),
        ("GBP 1,200 million", False),  # another code
        ("SEK 1,500 million", True),
        ("EUR 1,500 million", False),  # against an amount in SEK
        ("EPS 1.20", False),
        ("FCF 150", False),
    ],
)
def test_the_reporting_currency_s_code_stands_on_a_plain_amount(
    conn: sqlite3.Connection, euros: int, figure: str, held: bool
) -> None:
    report = _report(
        conn,
        euros,
        {"cite": "$150.00", "ref": "x:1"},
        " on revenue of €",
        {"cite": "1,200,000,000", "ref": "x:2"},
        ", earnings a share of ",
        {"cite": "1.20", "ref": "x:3"},
        ", a count of ",
        {"cite": "150", "ref": "x:4"},
        " and a rival's revenue of SEK ",
        {"cite": "1,500,000,000", "ref": "x:5"},
        symbol="FXCO",
    )
    fields = deck()
    fields["valuation"]["inputs"][0]["figure"] = figure
    findings = _run(conn, report, fields)[0]
    assert [f.where for f in findings] == (
        [] if held else [f"valuation.inputs[0].figure: {figure}"]
    )


def test_the_reporting_currency_s_code_stands_on_a_cite_of_the_document(
    conn: sqlite3.Connection, euros: int
) -> None:
    report = _report(conn, euros, {"cite": "$150.00", "ref": "x:1"}, symbol="FXCO")
    market_cap = {"cite": "40,000,000,000", "ref": f"snapshot:{euros}/inputs/market_cap"}
    fields = deck()
    fields["valuation"]["inputs"][0]["figure"] = "EUR 40,000 million"
    assert _run(conn, report, fields, cites=[market_cap])[0] == []
    fields["valuation"]["inputs"][0]["figure"] = "SEK 40,000 million"
    assert [f.where for f in _run(conn, report, fields, cites=[market_cap])[0]] == [
        "valuation.inputs[0].figure: SEK 40,000 million",
    ]


@pytest.mark.parametrize(
    ("written", "figure", "currency", "held"),
    [
        ("EUR 1,200 million", "EUR 1,200,000,000", None, True),
        ("EUR 1,200 million", "1,200,000,000", "EUR", True),  # the reporting currency
        ("EUR 1,200 million", "1,200,000,000", None, False),  # a company in dollars
        ("USD 1,200 million", "1,200,000,000", "USD", False),
        ("SEK 1,200 million", "1,200,000,000", "EUR", False),
        ("EUR 1,200 million", "SEK 1,200,000,000", "EUR", False),
        ("EUR 1,200 million", "$1,200,000,000", "EUR", False),
        ("EUR 15.3", "15.26x", "EUR", False),  # no amount
        ("EPS 1.20", "1.20", None, False),
        ("1,200 million", "SEK 1,200,000,000", None, True),
        ("$18.4 billion", "$18,448 million", None, True),
        ("$18,448 million", "$18.4 billion", None, False),
        ("about 9%", "9.0%", None, False),
    ],
)
def test_the_check_s_own_condition(
    written: str, figure: str, currency: str | None, held: bool
) -> None:
    assert holds(written, figure, currency) is held


def test_the_server_s_figures_pass(conn: sqlite3.Connection, snapshots: dict[str, int]) -> None:
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"})
    fields = deck()
    fields["valuation"]["title"] = "The value is 15.3 times the earnings of the next twelve months."
    assert _run(conn, report, fields)[0] != []
    assert _run(conn, report, fields, server=["15.26x"])[0] == []


def test_a_cite_of_the_document_is_checked_as_a_report_s(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    sid = snapshots["AAPL"]
    report = _report(conn, sid, {"cite": "$150.00", "ref": f"snapshot:{sid}/price"})
    fields = deck()
    fields["call"]["thesis"] = "The value is $128 a share against a price of $150."
    good = {"cite": "$127.68", "ref": f"snapshot:{sid}/value"}
    findings, stored = _run(conn, report, fields, cites=[good])
    assert findings == [] and stored[0]["source"]
    bad = {"cite": "$128.68", "ref": f"snapshot:{sid}/value"}
    findings, _ = _run(conn, report, fields, cites=[bad])
    assert findings[0].where == "cites[0]: $128.68"


def test_an_older_report_s_deck_holds_no_cites(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    sid = snapshots["AAPL"]
    report = _report(conn, sid, {"cite": "$150.00", "ref": f"snapshot:{sid}/price"})
    cite = {"cite": "$127.68", "ref": f"snapshot:{sid}/value"}
    with pytest.raises(Refused, match="a deck of this report holds no cites"):
        _run(conn, report, deck(), cites=[cite], latest_id=sid + 1)  # a later snapshot


def test_a_kill_criterion_of_another_report_is_a_finding(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"})
    fields = deck()
    fields["risks"]["criteria"] = [{"id": 999, "event": "Growth falls below the line."}]
    assert [f.where for f in _run(conn, report, fields)[0]] == ["risks.criteria[0].id"]


def test_a_report_with_more_kill_criteria_than_the_slide_holds_names_the_ones_shown(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    """A report with more kill criteria than the slide's six rows names in ``criteria`` the ones
    the slide shows; up to six it needs none."""
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"})
    assert _run(conn, report, deck(), criteria=_criteria(6))[0] == []
    findings = _run(conn, report, deck(), criteria=_criteria(7))[0]
    detail = "the report has 7 kill criteria and the slide has room for 6: name in criteria"
    assert [(f.where, f.detail) for f in findings] == [
        ("risks.criteria", detail + " the ones it shows")
    ]
    fields = deck()
    fields["risks"]["criteria"] = [{"id": 7}]
    assert _run(conn, report, fields, criteria=_criteria(7))[0] == []


def test_a_kill_criterion_whose_text_runs_past_a_row_is_given_an_event(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    """A kill criterion the slide shows, all the report's up to six and the ones ``criteria``
    names beyond, whose own text runs past the 85 characters of a row needs an ``event``: a
    finding at its entry where it is named with none, else at ``risks.criteria``."""
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"})
    kills = {3: _text(140), 4: _text(20)}
    detail = (
        "kill criterion 3's text has 140 characters and a row has room for 85: give it an event"
    )
    findings = _run(conn, report, deck(), criteria=kills)[0]
    assert [(f.where, f.what, f.detail) for f in findings] == [
        ("risks.criteria", WRONG_FORM, detail)
    ]
    fields = deck()
    fields["risks"]["criteria"] = [{"id": 4}, {"id": 3}]
    findings = _run(conn, report, fields, criteria=kills)[0]
    assert [(f.where, f.what, f.detail) for f in findings] == [
        ("risks.criteria[1]", WRONG_FORM, detail)
    ]
    fields["risks"]["criteria"][1]["event"] = "Sales fall two quarters in a row."
    assert _run(conn, report, fields, criteria=kills)[0] == []
    fields["risks"]["criteria"] = [{"id": 4}]  # the slide shows criterion 3 all the same
    findings = _run(conn, report, fields, criteria=kills)[0]
    assert [(f.where, f.detail) for f in findings] == [("risks.criteria", detail)]
    # beyond six the slide shows the named ones alone
    seven = _criteria(7) | {3: _text(140)}
    fields["risks"]["criteria"] = [{"id": 4}]
    assert _run(conn, report, fields, criteria=seven)[0] == []
    fields["risks"]["criteria"] = [{"id": 4}, {"id": 3}]
    findings = _run(conn, report, fields, criteria=seven)[0]
    assert [(f.where, f.detail) for f in findings] == [("risks.criteria[1]", detail)]
    assert _run(conn, report, deck(), criteria={3: _text(85), 4: _text(20)})[0] == []
    findings = _run(conn, report, deck(), criteria={3: _text(86)})[0]
    assert [f.detail for f in findings] == [detail.replace("140", "86")]


def test_a_bridge_of_more_changes_leaves_room_for_fewer_inputs(
    conn: sqlite3.Connection, snapshots: dict[str, int]
) -> None:
    """The valuation slide lists a bridge's changes in two columns under its two values, which
    takes the room of inputs by the list's rows, half the changes rounded up: five at two rows or
    fewer (four changes), four at three or four rows (eight), three at five or six (twelve), and
    from seven rows on the two the slide needs at least."""
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"})

    def inputs(count: int) -> dict[str, Any]:
        fields = deck()
        [one, _] = fields["valuation"]["inputs"]
        fields["valuation"]["inputs"] = [dict(one) for _ in range(count)]
        return fields

    rooms = {0: 5, 1: 5, 4: 5, 5: 4, 8: 4, 9: 3, 12: 3, 13: 2, 16: 2, 17: 2}
    for changes, room in rooms.items():
        assert _run(conn, report, inputs(room), changes=changes)[0] == []
        if room < 5:
            findings = _run(conn, report, inputs(room + 1), changes=changes)[0]
            detail = (
                f"the report's bridge has {changes} changes and the slide has room for"
                f" {room} inputs"
            )
            assert [(f.where, f.what, f.detail) for f in findings] == [
                ("valuation.inputs", WRONG_FORM, detail)
            ]
