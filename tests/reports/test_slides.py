"""The slide fields document (spec 2026-12-17 slides view, 10 and 11) and the check of its form on
the synthetic decks of ``support/slides.py``: the smallest a deck may be and the worst case the
limits allow. A document of another version, with the reserved key or an unknown key is refused
with one sentence; every other failure of form is one finding at the field's path."""

import re
from typing import Any

import pytest
from support.slides import FIGURES, deck, outlook_with, worst

from fairband.reports.slides import (
    MOAT_SOURCES,
    NAMES,
    OPTIONAL,
    SLIDES,
    VERSION,
    WRONG_FORM,
    Deck,
    MoatSources,
    Refused,
    read_fields,
)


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
        ({"segments": {}}, "the key segments is reserved for the quarter by segment"),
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
    fields["business"]["groups"][0]["items"].append(fields["business"]["groups"][0]["items"][0])
    _, findings = read_fields(fields)
    assert [(f.where, f.detail) for f in findings] == [("business.groups", "7 lines at most: 8")]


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
        f"{opening}  demand outlasts the cycle.",  # one space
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


def test_the_smallest_deck_holds_its_figures_where_figures_says() -> None:
    fields = deck(outlook=outlook_with("$150.00"))
    for path, figure in FIGURES.items():
        assert _at(fields, path) and set(_at(fields, path)) == {figure}, path
    assert set(FIGURES.values()) == {"$150.00"}


def test_the_worst_case_deck_is_at_every_limit() -> None:
    fields = worst()
    assert fields.keys() == {"version", *SLIDES}
    assert len(fields["call"]["title"]) == 125 and len(fields["call"]["thesis"]) == 320
    assert [len(g["items"]) for g in fields["business"]["groups"]] == [3, 2, 2]
    assert sum(len(g["rows"]) for g in fields["outlook"]["groups"]) == 6
    steps = {r["step"] for g in fields["outlook"]["groups"] for r in g["rows"]}
    assert steps == {"Raised", "Held", "Cut", "First given"}
    positions = [r["position"] for r in fields["claims"]["rows"]]
    assert sorted(positions) == ["Accepted", "Accepted", "Held open", "Held open", "Rejected"]
    assert {len(fields[slide]["title"]) for slide in SLIDES} == {125}
    assert fields["bear"]["title"].startswith("The bear case: Words")
    for slide in SLIDES:
        fields[slide]["title"] += "s"
    findings = read_fields(fields)[1]
    assert [(f.where, f.detail) for f in findings] == [
        (f"{slide}.title", "at most 125 characters: 126 written") for slide in SLIDES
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
