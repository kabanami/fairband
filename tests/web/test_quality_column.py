"""The Screen's Quality column (spec 2026-12-27 quality rank, 10). The cell is a bar of five
segments: with the rank rounded to its whole number q, it fills max(1, ⌈q ÷ 20⌉) of them, in
chart-1 on chart-mid, and is an image named by the rank and its five parts. A row with no rank
shows an em dash with the reason as its title. While the pointer is on the bar the page draws a
tooltip of its own, at once and with no transition, in the look of the charts' tooltip: the word
Quality and the whole number lead, then the five parts under a hairline. It stands below the
bar's left end, above it near the window's bottom and from its right end near the window's right
edge, so it stays inside the window. The column's head carries its help. The saved list's part
is ``tests/web/test_header.py``'s.

The bundle runs in node (``support.page``), whose stub React keeps every state at its first
value, so a closed bar draws no tooltip there: the tooltip and its place are tested directly."""

import re
from typing import Any

import pytest
from support.page import BUNDLE, NODE, classed, elements, node, text

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

# The five part ranks of support.quality's a_rank, by their JSON names.
PARTS = {
    "returns": 98.2,
    "stability": 20.0,
    "cashConversion": 42.0,
    "dilution": 85.0,
    "safety": 65.0,
}
NAMED = "Quality 73 of 100. Returns 98, Stability 20, Cash conversion 42, Dilution 85, Safety 65."
HELP = (
    "Quality rank among all ranked companies: 100 is best, and each segment is 20 points. Equal"
    " parts: Returns, Stability, Cash conversion, Dilution and Safety."
)
REASON = "fewer than five years of return on capital"
ROW: dict[str, Any] = {
    "ticker": "KTLE",
    "name": "Kettle Works",
    "phase": 5,
    "price": 131.2,
    "quality": 73.4,
    "qualityParts": PARTS,
    "qualityNote": None,
}
WINDOW = {"width": 1366, "height": 768}
BAR = {"left": 100, "right": 182, "top": 300, "bottom": 308}


def _cell(row: dict[str, Any]) -> dict[str, Any]:
    """The Quality cell ScreenTable draws for the one row ``row``, its bar off."""
    given = {"rows": [row], "columns": ["ticker", "quality", "price"], "chooser": False}
    tree = node("Fairband.ScreenTable", [given])
    _, cell, _ = [e for e in elements(tree) if e.get("type") == "td"]
    return cell


def test_the_segments_follow_the_whole_number() -> None:
    """The rank is rounded half up to its whole number, and each 20 points of it fill one segment,
    at least one for a rank: 20.4 reads 20 and fills one, 20.5 reads 21 and fills two."""
    given = [0, 0.2, 7, 20, 20.4, 20.5, 21, 65, 80, 80.5, 91, 100]
    shown = [node("Fairband.qualitySegments", [q]) for q in given]
    assert shown == [1, 1, 1, 1, 1, 2, 2, 4, 4, 5, 5, 5]
    assert node("Fairband.qualitySegments", [None]) == 0
    assert node("Fairband.formatRank", [73.4]) == 73
    assert node("Fairband.formatRank", [20.5]) == 21
    assert node("Fairband.formatRank", [None]) is None


def test_the_cell_draws_five_segments_and_its_name() -> None:
    """73 fills four segments of five; the bar is one image named by the rank and its parts, and
    a closed bar draws no tooltip. The cell is a table cell, so a click on it opens the row."""
    cell = _cell(ROW)
    [bar] = classed(cell, "fb-quality")
    assert bar["type"] == "span"
    assert (bar["props"]["role"], bar["props"]["aria-label"]) == ("img", NAMED)
    segments = classed(bar, "fb-quality__seg")
    assert [s["type"] for s in segments] == ["i"] * 5
    on = ["is-on" in s["props"]["className"].split() for s in segments]
    assert on == [True, True, True, True, False]
    assert classed(cell, "fb-quality__tip") == []
    assert "title" not in cell["props"] or cell["props"]["title"] is None


def test_a_row_with_no_rank_draws_a_dash_with_its_reason() -> None:
    """A row with a record and no rank shows an em dash in ink-faint, its title the reason; a row
    with no record yet, or not yet ranked, shows the dash with no title."""
    cell = _cell(ROW | {"quality": None, "qualityParts": None, "qualityNote": REASON})
    assert cell["props"]["className"] == "body"
    assert cell["props"]["title"] == REASON
    [dash] = classed(cell, "fb-screen__none")
    assert (dash["type"], text(cell)) == ("span", "—")
    assert classed(cell, "fb-quality") == []
    bare = _cell(ROW | {"quality": None, "qualityParts": None, "qualityNote": None})
    assert bare["props"].get("title") is None
    assert text(bare) == "—"


def test_the_tooltip_leads_with_the_number() -> None:
    """The head is the word Quality in the heading type and the whole number in the large figure
    type, the tooltip's largest; under a hairline, the five parts in QUALITY_PARTS' order, each
    its name in the label type and its whole number in the small figure type, both 12px."""
    at = {"left": 100, "top": 312, "above": False, "end": False}
    tip = node("Fairband.QualityTip", [{"quality": 73.4, "parts": PARTS, "at": at}])
    assert tip["type"] == "div"
    assert tip["props"]["className"].split() == ["fb-quality__tip"]
    assert tip["props"]["role"] == "tooltip"
    assert tip["props"]["style"] == {"left": 100, "top": 312}
    [head] = classed(tip, "fb-quality__tiphead")
    [word] = classed(head, "heading")
    [number] = classed(head, "figure-lg")
    assert (text(word), text(number)) == ("Quality", "73")
    assert [e["type"] for e in tip["props"]["children"][:2]] == ["div", "hr"]
    rows = classed(tip, "fb-quality__part")
    named = [(text(classed(r, "label")[0]), text(classed(r, "figure-sm")[0])) for r in rows]
    assert classed(tip, "caption") == [] and classed(tip, "figure") == []
    names = [name for _, name in node("Fairband.QUALITY_PARTS", [])]
    assert names == ["Returns", "Stability", "Cash conversion", "Dilution", "Safety"]
    assert named == list(zip(names, ["98", "20", "42", "85", "65"], strict=True))
    turned = node(
        "Fairband.QualityTip",
        [{"quality": 73.4, "parts": PARTS, "at": at | {"above": True, "end": True}}],
    )
    assert turned["props"]["className"].split() == ["fb-quality__tip", "is-above", "is-end"]


def test_the_tooltip_stays_inside_the_window() -> None:
    """Below the bar's left end, 4px under it; above the bar where less than 150px is left under
    it, and from the bar's right end where less than 200px is left right of its left end."""
    place = node("Fairband.qualityTipPlace", [BAR, WINDOW])
    assert place == {"left": 100, "top": 312, "above": False, "end": False}
    low = node("Fairband.qualityTipPlace", [BAR | {"top": 700, "bottom": 708}, WINDOW])
    assert low == {"left": 100, "top": 696, "above": True, "end": False}
    right = node("Fairband.qualityTipPlace", [BAR | {"left": 1250, "right": 1332}, WINDOW])
    assert right == {"left": 1332, "top": 312, "above": False, "end": True}


def test_the_head_carries_the_column_s_help() -> None:
    """The head names the column Quality and, in its title, says what it holds and its parts, in
    two sentences; it follows Moat in the catalog, and the help follows Moat's."""
    given = {"rows": [ROW], "columns": ["ticker", "quality", "price"], "chooser": False}
    tree = node("Fairband.ScreenTable", [given])
    [head] = [
        e for e in elements(tree) if e.get("type") == "th" and e["props"]["data-key"] == "quality"
    ]
    assert text(head) == "Quality"
    assert head["props"]["title"] == HELP
    assert node("Fairband.COLUMN_HELP", [])["quality"] == HELP
    keys = node("Fairband.COLUMN_KEYS", [])
    assert keys[keys.index("moat") + 1] == "quality"


def _rule(css: str, selector: str) -> str:
    """The declarations of the one rule of ``css`` whose selector is ``selector`` exactly, at the
    start of a line."""
    [rule] = re.findall(r"\n" + re.escape(selector) + r" \{([^}]*)\}", css)
    return rule


def test_the_tooltip_s_rules_use_the_tokens() -> None:
    """The segments take chart-mid and, filled, chart-1, with the small radius; the tooltip the
    surface, border, radius and shadow of the charts' tooltip. No colour or radius is written
    out, and nothing of the column has a transition or an animation; a part's row, its name in
    the label type, keeps the name's case."""
    css = (BUNDLE.parent / "bundle.css").read_text(encoding="utf-8")
    segment = _rule(css, ".fb-quality__seg")
    filled = _rule(css, ".fb-quality__seg.is-on")
    tip = _rule(css, ".fb-quality__tip")
    assert "var(--chart-mid)" in segment
    assert "border-radius: var(--radius-sm);" in segment
    assert "var(--chart-1)" in filled
    for token in (
        "var(--surface-raised)",
        "var(--border)",
        "var(--radius-md)",
        "var(--shadow-popover)",
    ):
        assert token in tip, token
    assert "position: fixed;" in tip and "pointer-events: none;" in tip
    for rule in (segment, filled, tip):
        assert "#" not in rule
    rules = re.findall(r"\n(\.fb-quality[^{]*)\{([^}]*)\}", css)
    assert len(rules) >= 8
    for selector, rule in rules:
        assert "transition" not in rule and "animation" not in rule, selector
        assert "text-transform" not in rule, selector
        assert not re.search(r"border-radius: *\d", rule), selector


def test_a_hovered_row_s_empty_segments_take_the_hairline() -> None:
    """chart-mid is surface-hover, the ground of the row under the pointer and of the pointed
    row, so on those rows an empty segment takes hairline and stays seen; a filled one keeps
    chart-1. An open row keeps its own ground, surface-selected, hovered or pointed, so its empty
    segments keep chart-mid, as every other row's do."""
    css = (BUNDLE.parent / "bundle.css").read_text(encoding="utf-8")
    hovered = (
        ".fb-table tbody tr:hover:not(.is-selected) .fb-quality__seg:not(.is-on),\n"
        ".fb-table tbody tr.is-pointed:not(.is-selected) .fb-quality__seg:not(.is-on)"
    )
    assert _rule(css, hovered).strip() == "background: var(--hairline);"
    assert _rule(css, ".fb-table tbody tr:hover").strip() == "background: var(--surface-hover);"
    assert (
        _rule(css, ".fb-table tbody tr.is-pointed").strip() == "background: var(--surface-hover);"
    )
    selected = _rule(css, ".fb-table tbody tr.is-selected")
    assert "background: var(--surface-selected);" in selected
    assert css.index(".fb-table tbody tr.is-selected {") > css.index(".fb-table tbody tr:hover {")
