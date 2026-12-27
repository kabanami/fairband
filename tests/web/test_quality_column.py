"""The Screen's Quality column (spec 2026-12-27 quality rank, 10). The cell is a bar of five
segments: with the rank rounded to its whole number q, it fills max(1, ⌈q ÷ 20⌉) of them, in
chart-1 on chart-mid, and is an image named by the rank and its five parts. A row with no rank
shows an em dash with the reason as its title. While the pointer is on the bar the page draws a
tooltip of its own, at once and with no transition, in the look of the charts' tooltip: the word
Quality and the whole number lead, then the five parts under a hairline. It stands below the
bar's left end, above it near the window's bottom and from its right end near the window's right
edge, so it stays inside the window, and a scroll closes it. The column's head carries its help.
The saved list's part is ``tests/web/test_header.py``'s.

The bundle runs in node (``support.page``), whose stub React keeps every state at its first
value, so a closed bar draws no tooltip there: the tooltip and its place are tested directly, and
the bar's handlers in ``tests/web/quality_bar.mjs``, whose stub keeps state and runs effects."""

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from support.page import BUNDLE, NODE, classed, elements, node, text

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

DRIVER = Path(__file__).parent / "quality_bar.mjs"
TOKENS = BUNDLE.parent.parent / "tokens" / "tokens.css"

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
    """Below the bar's left end, 4px under it; above the bar where less than 160px is left under
    it, and from the bar's right end where less than 200px is left right of its left end. A bar
    the table's scroller cuts at the window's left or right edge sets the tooltip's edge 4px
    inside the window."""
    place = node("Fairband.qualityTipPlace", [BAR, WINDOW])
    assert place == {"left": 100, "top": 312, "above": False, "end": False}
    low = node("Fairband.qualityTipPlace", [BAR | {"top": 700, "bottom": 708}, WINDOW])
    assert low == {"left": 100, "top": 696, "above": True, "end": False}
    room = node("Fairband.qualityTipPlace", [BAR | {"top": 574, "bottom": 608}, WINDOW])
    assert (room["above"], room["top"]) == (False, 612)  # 160px left under the bar
    short = node("Fairband.qualityTipPlace", [BAR | {"top": 575, "bottom": 609}, WINDOW])
    assert (short["above"], short["top"]) == (True, 571)  # 159px
    right = node("Fairband.qualityTipPlace", [BAR | {"left": 1250, "right": 1332}, WINDOW])
    assert right == {"left": 1332, "top": 312, "above": False, "end": True}
    cut_left = node("Fairband.qualityTipPlace", [BAR | {"left": -30, "right": 52}, WINDOW])
    assert cut_left == {"left": 4, "top": 312, "above": False, "end": False}
    cut_right = node("Fairband.qualityTipPlace", [BAR | {"left": 1320, "right": 1402}, WINDOW])
    assert cut_right == {"left": 1362, "top": 312, "above": False, "end": True}


def _px(css: str, pattern: str) -> int:
    """The whole pixels the one match of ``pattern``'s group holds in ``css``."""
    [found] = re.findall(pattern, css)
    return int(found)


def _px_name(css: str, pattern: str) -> str:
    """The one name the match of ``pattern``'s group holds in ``css``."""
    [found] = re.findall(pattern, css)
    return str(found)


def test_the_tooltip_s_height_fits_the_room_below_a_bar() -> None:
    """The tooltip's height, summed from its rules and the tokens they name, is the bundle's
    QUALITY_TIP_HEIGHT, which the bundle states once: its two borders, its padding above and
    below, the head's line (the larger of the heading's and the large figure's), the hairline and
    its margins, a row a part (the larger of the label's and the small figure's lines) and a gap
    between each two of its children. The room qualityTipPlace asks below a bar holds the 4px
    between them and the tooltip with ten pixels or more to spare."""
    bundle = BUNDLE.read_text(encoding="utf-8")
    css = (BUNDLE.parent / "bundle.css").read_text(encoding="utf-8")
    tokens = TOKENS.read_text(encoding="utf-8")
    height = _px(bundle, r"var QUALITY_TIP_HEIGHT = (\d+);")
    room = _px(bundle, r"var QUALITY_TIP_ROOM = (\d+);")
    assert "win.height - rect.bottom < QUALITY_TIP_ROOM;" in bundle
    tip = _rule(css, ".fb-quality__tip")
    hairline = _rule(css, ".fb-quality__tip hr")

    def space(name: str) -> int:
        return _px(tokens, rf"--{name}: (\d+)px;")

    def line(style: str) -> int:
        return _px(tokens, rf"\n\.{style} \{{[^}}]*line-height: (\d+)px;")

    border = _px(tip, r"border: (\d+)px solid var\(--border\);")
    padding = space(_px_name(tip, r"padding: var\(--([\w-]+)\);"))
    gap = _px(tip, r"gap: (\d+)px;")
    rule = _px(hairline, r"border-top: (\d+)px solid var\(--hairline\);")
    margin = space(_px_name(hairline, r"margin: var\(--([\w-]+)\) 0;"))
    parts = len(node("Fairband.QUALITY_PARTS", []))
    summed = (
        2 * border
        + 2 * padding
        + max(line("heading"), line("figure-lg"))
        + rule
        + 2 * margin
        + parts * max(line("label"), line("figure-sm"))
        + (parts + 1) * gap
    )
    assert summed == height == 145
    assert room == 160 and room - 4 - height >= 10


def _bar(steps: list[dict[str, Any]], parts: dict[str, float] | None = PARTS) -> list[Any]:
    """The trace of ``tests/web/quality_bar.mjs``: the bar of 73.4 drawn, then each step."""
    assert NODE is not None
    given = {"props": {"quality": 73.4, "parts": parts}, "steps": steps}
    done = subprocess.run(
        [NODE, str(DRIVER), str(BUNDLE)],
        input=json.dumps(given),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=60,
    )
    return list(json.loads(done.stdout))


def test_the_bar_opens_its_tooltip_on_enter_and_closes_it_on_leave_or_a_scroll() -> None:
    """The pointer entering the bar opens the tooltip at the place of the bar's box in the
    window's inner size; leaving closes it. While it is open the window hears a scroll in its
    capturing phase, passively, and a scroll closes it; the listener goes when the tooltip
    closes and when the bar leaves the page."""
    near_bottom = BAR | {"top": 700, "bottom": 734}
    listening = [{"capture": True, "passive": True}]
    drawn, entered, left, again, scrolled, reopened, unmounted = _bar(
        [
            {"do": "enter", "rect": BAR},
            {"do": "leave"},
            {"do": "enter", "rect": near_bottom},
            {"do": "scroll"},
            {"do": "enter", "rect": BAR},
            {"do": "unmount"},
        ]
    )
    assert drawn == {"place": None, "scroll": []}
    assert entered == {
        "place": node("Fairband.qualityTipPlace", [BAR, WINDOW]),
        "scroll": listening,
    }
    assert left == {"place": None, "scroll": []}
    assert again["place"] == {"left": 100, "top": 696, "above": True, "end": False}
    assert again["scroll"] == listening
    assert scrolled == {"place": None, "scroll": []}
    assert reopened["scroll"] == listening
    assert unmounted["scroll"] == []


def test_a_rank_with_no_parts_is_named_by_its_number() -> None:
    """A row with a rank and no parts names its bar by the number alone, never a part's "null",
    and its tooltip draws the head alone, with no hairline and no rows."""
    cell = _cell(ROW | {"qualityParts": None})
    [bar] = classed(cell, "fb-quality")
    assert bar["props"]["aria-label"] == "Quality 73 of 100."
    at = {"left": 100, "top": 312, "above": False, "end": False}
    tip = node("Fairband.QualityTip", [{"quality": 73.4, "parts": None, "at": at}])
    [head] = classed(tip, "fb-quality__tiphead")
    assert text(head) == "Quality73"
    assert [e for e in elements(tip) if e.get("type") == "hr"] == []
    assert classed(tip, "fb-quality__part") == []
    assert "null" not in text(tip)
    [drawn] = _bar([{"do": "enter", "rect": BAR}], parts=None)[1:]
    assert drawn["place"] == node("Fairband.qualityTipPlace", [BAR, WINDOW])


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


def test_a_hovered_or_open_row_s_empty_segments_take_the_hairline() -> None:
    """chart-mid is surface-hover, the ground of the row under the pointer and of the pointed
    row, and reads at about 1:1 against surface-selected, the open row's ground, so on those three
    rows an empty segment takes hairline and stays seen; a filled one keeps chart-1, and every
    other row's empty segments keep chart-mid."""
    css = (BUNDLE.parent / "bundle.css").read_text(encoding="utf-8")
    hovered = (
        ".fb-table tbody tr:hover .fb-quality__seg:not(.is-on),\n"
        ".fb-table tbody tr.is-pointed .fb-quality__seg:not(.is-on),\n"
        ".fb-table tbody tr.is-selected .fb-quality__seg:not(.is-on)"
    )
    assert _rule(css, hovered).strip() == "background: var(--hairline);"
    assert _rule(css, ".fb-table tbody tr:hover").strip() == "background: var(--surface-hover);"
    assert (
        _rule(css, ".fb-table tbody tr.is-pointed").strip() == "background: var(--surface-hover);"
    )
    selected = _rule(css, ".fb-table tbody tr.is-selected")
    assert "background: var(--surface-selected);" in selected
    painted = re.findall(r"\n([^\n{}]*\.fb-quality__seg[^{]*)\{([^}]*background[^}]*)\}", css)
    assert [selector.strip() for selector, _ in painted] == [
        ".fb-quality__seg",
        ".fb-quality__seg.is-on",
        hovered,
    ]
