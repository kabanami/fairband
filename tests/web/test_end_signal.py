"""The end signal (spec 2026-11-23 refresh experience, 4.2 and 4.8). After a run ends the page reads
its rows again and compares each with the row it held, by ticker, on the figures a row shows
(``FairbandPage.marks``, app.js): a row that differs carries the keys that changed, a price that
moved between two numbers its direction, and the comparison counts the prices and the values that
changed. ScreenTable gives each cell of a changed figure the class ``fb-changed``, a grey tint
that fades to none in 1.2 seconds, and sets ▲ or ▼ before a price that moved. The helper and the
table run in node (``tests/web/page.mjs``); the page's reads and the status line's count are
``tests/web/test_header.py``'s, the company page's head ``tests/web/test_company_load.py``'s.

A price that moved is marked by its arrow alone, in the colour of its move (spec 2026-11-27
automatic refresh, 4.6 point 3; the founder, 2026-11-28): the arrow carries ``fb-up`` or
``fb-down``, teal or terracotta, stays at full strength for 2.5 seconds and fades in 0.5, and the
price's cell takes no tint, neither a colour nor the grey. The Day column writes the day's change
with two decimals and its sign (point 4), and Price vs value is price ÷ value as a number, its
band's word in its hover (point 5). While live prices are shown the Price and the Day figure of a
quoted row stand on a grey box (point 11; the founder, 2026-11-28)."""

import re
from typing import Any

import pytest
from support.page import NODE, classed, elements, node, text
from support.web import _component_file

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

# The figures a row shows that the comparison reads, at invented values.
FIGURES: dict[str, Any] = {
    "price": 48.2,
    "fairValue": 40.0,
    "fairLow": 36.0,
    "fairHigh": 44.0,
    "buyLevel": 28.0,
    "trimLevel": 54.0,
    "priceToValue": 1.21,
    "designation": "above",
    "reviewed": None,
    "mechanical": 40.0,
    "phase": 4,
}
# The table's default columns, in the order it draws them.
DEFAULT_COLUMNS = [
    "ticker",
    "name",
    "phase",
    "quality",
    "band",
    "mechanical",
    "reviewed",
    "price",
    "dayChange",
    "designation",
]


def row(ticker: str, **figures: Any) -> dict[str, Any]:
    """A screen row of ``ticker`` at the figures above, ``figures`` over them."""
    return {"ticker": ticker, "name": f"{ticker} Co"} | FIGURES | figures


def _cells(marked: dict[str, Any], columns: list[str] | None = None) -> dict[str, dict[str, Any]]:
    """The cells ScreenTable draws for the one row ``marked``, by column, its bar off: the
    columns ``columns`` names, or the table's default ones."""
    props: dict[str, Any] = {"rows": [marked], "chooser": False}
    if columns is not None:
        props["columns"] = columns
    tree = node("Fairband.ScreenTable", [props])
    tds = [e for e in elements(tree) if e.get("type") == "td"]
    keys = DEFAULT_COLUMNS if columns is None else columns
    assert len(tds) == len(keys)
    return dict(zip(keys, tds, strict=True))


def _shown(rows: list[dict[str, Any]], columns: list[str]) -> dict[str, dict[str, Any]]:
    """What the table shows of the one row of ``rows`` in ``columns``, by column: each cell's
    classes (a list), its text and its title, and the arrow before the figure, its text and its
    class names, or ``None`` where it has none."""
    [marked] = rows
    shown = {}
    for key, cell in _cells(marked, columns).items():
        arrows = classed(cell, "fb-screen__move")
        shown[key] = {
            "class": str(cell["props"].get("className") or "").split(),
            "text": text(cell),
            "title": cell["props"].get("title"),
            "arrow": (
                {"text": text(arrows[0]), "class": arrows[0]["props"]["className"]}
                if arrows
                else None
            ),
        }
    return shown


def _tinted(marked: dict[str, Any]) -> list[str]:
    """The columns whose cell carries ``fb-changed``, in the table's order."""
    return [
        key
        for key, cell in _cells(marked).items()
        if "fb-changed" in str(cell["props"].get("className") or "").split()
    ]


def test_a_changed_price_is_marked_with_its_direction() -> None:
    got = node("marks", [[row("MGCO", price=47.1, priceToValue=1.18)], [row("MGCO")]])
    assert got["rows"][0]["changed"] == {"price": True, "priceToValue": True}
    assert (got["rows"][0]["priceMove"], got["prices"], got["values"]) == (-1, 1, 0)
    up = node("marks", [[row("MGCO", price=49.0, fairValue=41.0)], [row("MGCO")]])
    assert up["rows"][0]["changed"] == {"price": True, "fairValue": True}
    assert (up["rows"][0]["priceMove"], up["prices"], up["values"]) == (1, 1, 1)


def test_a_row_that_is_new_or_unchanged_carries_no_mark() -> None:
    """4.2: a row that is new, or gone, is not highlighted; one whose figures are all the same
    carries nothing. A key outside the figures (the name, the lists) is no change."""
    fresh = [row("MGCO", name="Renamed Co", watchlists=[1]), row("HGCO", price=12.0)]
    got = node("marks", [fresh, [row("MGCO"), row("MSCO", price=80.0)]])
    assert got["rows"] == fresh
    assert (got["prices"], got["values"]) == (0, 0)


def test_a_price_that_was_none_is_marked_with_no_direction() -> None:
    """A placeholder, a company with no snapshot yet, that gained one: its figures were none and
    are numbers now. Each is a change, and the price has no direction to show."""
    placeholder = {"ticker": "SUCO", "name": "SUCO Co"} | dict.fromkeys(FIGURES)
    got = node("marks", [[row("SUCO")], [placeholder]])
    [marked] = got["rows"]
    assert marked["changed"] == {key: True for key in FIGURES if key != "reviewed"}
    assert "priceMove" not in marked
    assert (got["prices"], got["values"]) == (1, 1)


def test_without_held_rows_nothing_is_marked() -> None:
    fresh = [row("MGCO"), row("MSCO", price=80.0)]
    got = node("marks", [fresh, None])
    assert got == {"rows": fresh, "prices": 0, "values": 0}


@pytest.mark.parametrize(
    ("changed", "tinted"),
    [
        ({"price": True, "designation": True}, ["designation"]),
        ({"price": True}, []),
        ({"fairLow": True}, ["band"]),
        ({"fairHigh": True, "phase": True}, ["phase", "band"]),
        (
            {"mechanical": True, "reviewed": True, "priceToValue": True},
            ["mechanical", "reviewed", "designation"],
        ),
        ({"priceToValue": True}, ["designation"]),
        (None, []),
    ],
)
def test_the_table_tints_only_the_changed_cells(
    changed: dict[str, bool] | None, tinted: list[str]
) -> None:
    """A changed figure's cell takes ``fb-changed`` beside its own classes; the Fair band's cell
    reads the band's two ends, and Price vs value's its number or its word, since it shows price ÷
    value with the word in its hover (spec 2026-11-27 automatic refresh, 4.6 points 3 and 5). A
    changed price's cell takes none: its arrow alone marks it (the founder, 2026-11-28)."""
    marked = row("MGCO") | ({"changed": changed} if changed else {})
    assert _tinted(marked) == tinted
    price = _cells(marked)["price"]["props"]["className"].split()
    assert price[:2] == ["fb-num", "figure"]


@pytest.mark.parametrize(("move", "arrow"), [(1, "▲"), (-1, "▼"), (None, None)])
def test_a_changed_price_carries_its_arrow(move: int | None, arrow: str | None) -> None:
    """The direction before the price, hidden from a screen reader; a price that changed with no
    direction (from none) has none."""
    marked = row("MGCO", changed={"price": True}) | ({"priceMove": move} if move else {})
    price = _cells(marked)["price"]
    moves = classed(price, "fb-screen__move")
    if arrow is None:
        assert moves == [] and text(price) == "$48.20"
        return
    [span] = moves
    assert (span["type"], span["props"]["aria-hidden"], text(span)) == ("span", "true", arrow)
    assert price["props"]["children"][0] == span
    assert text(price) == arrow + "$48.20"


@pytest.mark.parametrize(("move", "arrow", "direction"), [(1, "▲", "fb-up"), (-1, "▼", "fb-down")])
def test_a_price_that_moved_is_marked_by_its_arrow_alone(
    move: int, arrow: str, direction: str
) -> None:
    """4.6 point 3 (the founder, 2026-11-28): the arrow takes the colour of the move, teal up and
    terracotta down, by its class; the price's cell takes no tint and no direction's class, at a
    price update and after a run's end alike."""
    cells = _shown([row("MGCO", changed={"price": True}, priceMove=move)], ["ticker", "price"])
    assert cells["price"]["arrow"] == {"text": arrow, "class": "fb-screen__move " + direction}
    for name in ("fb-changed", "fb-up", "fb-down"):
        assert name not in cells["price"]["class"], name


@pytest.mark.parametrize("changed", [{"price": True}, None])
def test_a_price_that_did_not_move_takes_neither(changed: dict[str, bool] | None) -> None:
    """A price that changed from none, or did not change, has no direction: its cell carries
    neither class and draws no arrow, and takes no tint either way (the founder, 2026-11-28)."""
    marked = row("MGCO") | ({"changed": changed} if changed else {})
    price = _shown([marked], ["ticker", "price"])["price"]
    assert "fb-up" not in price["class"] and "fb-down" not in price["class"]
    assert price["arrow"] is None and price["text"] == "$48.20"
    assert "fb-changed" not in price["class"]


def _box(cell: dict[str, Any]) -> list[dict[str, Any]]:
    """The live box's spans in ``cell``."""
    return classed(cell, "fb-screen__box")


@pytest.mark.parametrize("live", [True, False])
def test_the_price_and_the_day_figure_stand_in_a_box(live: bool) -> None:
    """4.6 point 11 (the founder, 2026-11-28): the text of the Price and the Day figure stands in
    a span of its own, the box, always, so no figure moves as the box is painted or not; the box
    is painted where the cell carries ``fb-live``, on a row with ``livePrice`` alone. The arrow
    stands before the box, outside it. No other cell has a box."""
    marked = row("MGCO", dayChange=0.82, changed={"price": True}, priceMove=1)
    if live:
        marked["livePrice"] = True
    cells = _cells(marked)
    for key, figure in (("price", "$48.20"), ("dayChange", "+0.82%")):
        [box] = _box(cells[key])
        assert (box["type"], box["props"]["children"]) == ("span", [figure]), key
        classes = cells[key]["props"]["className"].split()
        assert ("fb-live" in classes) is live, key
    price = cells["price"]["props"]["children"]
    assert [part["props"]["className"] for part in price] == [
        "fb-screen__move fb-up",
        "fb-screen__box",
    ]
    for key, cell in cells.items():
        if key not in ("price", "dayChange"):
            assert _box(cell) == [], key
            assert "fb-live" not in str(cell["props"].get("className") or "").split(), key


@pytest.mark.parametrize("live", [True, None])
def test_a_cell_with_no_figure_has_no_box(live: bool | None) -> None:
    """A Day cell with no figure, the em dash of a row with no day's change, has no span and no
    box, live or not; nor has the Price cell of a row with no price, a placeholder's, whose em
    dash is no figure either."""
    marked = row("SUCO", dayChange=None, price=None) | ({"livePrice": live} if live else {})
    cells = _cells(marked)
    for key in ("price", "dayChange"):
        assert _box(cells[key]) == [] and text(cells[key]) == "—", key
        assert "fb-live" not in cells[key]["props"]["className"].split(), key


@pytest.mark.parametrize(
    ("value", "text", "cls"),
    [
        (0.82, "+0.82%", "fb-day--up"),
        (-1.25, "−1.25%", "fb-day--down"),
        (0.004, "0.00%", "fb-day--flat"),
        (-0.004, "0.00%", "fb-day--flat"),
        (None, "—", None),
    ],
)
def test_the_day_column_writes_two_decimals_with_the_sign(
    value: float | None, text: str, cls: str | None
) -> None:
    """4.6 point 4: the day's change in percent, two decimals, its sign, U+2212 for a minus, a
    figure that reads 0.00% flat whatever its sign, and an em dash where the row has none. A
    figure, right-aligned."""
    cell = _shown([row("MGCO", dayChange=value)], ["ticker", "price", "dayChange"])["dayChange"]
    assert cell["text"] == text and (cls is None or cls in cell["class"])
    assert cell["class"][:2] == ["fb-num", "figure"]
    days = [c for c in cell["class"] if c.startswith("fb-day--")]
    assert days == ([] if cls is None else [cls])


@pytest.mark.parametrize(
    ("ratio", "text"), [(0.8499, "0.85x"), (0.8996, "0.90x"), (5.3912, "5.39x"), (1.0, "1.00x")]
)
def test_price_vs_value_is_a_number_with_two_decimals(ratio: float, text: str) -> None:
    """4.6 point 5: price ÷ value with the multiple's suffix, always two decimals, as a figure;
    the band's word is the cell's hover. No chip."""
    cell = _shown(
        [row("MGCO", priceToValue=ratio, designation="below")],
        ["ticker", "price", "designation"],
    )["designation"]
    assert cell["text"] == text and cell["title"] == "Below" and "fb-num" in cell["class"]
    assert cell["class"] == ["fb-num", "figure"]


def test_a_row_with_no_word_shows_an_em_dash_there() -> None:
    """A refusal, a placeholder or a snapshot valued before the designation: an em dash and no
    hover, never a word from the levels or a figure without its word."""
    for marked in (
        row("MGCO", designation=None, priceToValue=None),
        row("MGCO", designation=None),
    ):
        cell = _shown([marked], ["ticker", "price", "designation"])["designation"]
        assert cell["text"] == "—" and cell["title"] is None
        assert "fb-num" in cell["class"]


def test_the_tint_fades_in_1_2_seconds_and_only_the_bar_stops_under_reduced_motion() -> None:
    """4.2 and 4.8: the tint is a grey from the border token, as it was, the arrow fades by its
    own rule, and the run bar's fill eases; under the system's reduced-motion setting only the
    fill stops easing, so the grey tint and the arrow's fade run under it too. The patch is marked
    with the spec's date and section."""
    css = _component_file("bundle.css")
    block = css[css.index("/* fairband: the end signal (spec 2026-11-23 refresh experience") :]
    for rule in (
        (
            "@keyframes fb-changed { from { background-color: color-mix(in srgb, var(--border) "
            "45%, transparent); } to { background-color: transparent; } }"
        ),
        "@keyframes fb-gone { from { opacity: 1; } to { opacity: 0; } }",
        ".fb-changed { animation: fb-changed 1.2s ease-out; }",
        ".fb-run__seg { transition: width 200ms ease-out; }",
        "@media (prefers-reduced-motion: reduce) { .fb-run__seg { transition: none; } }",
    ):
        assert rule in block, rule
    assert re.findall(r"prefers-reduced-motion[^{]*\{([^}]*\})", block) == [
        " .fb-run__seg { transition: none; }"
    ]


def _declared(css: str, selector: str) -> dict[str, str]:
    """The declarations of the one rule of ``css`` whose selector is ``selector`` exactly, at the
    start of a line, by property."""
    [rule] = re.findall(r"\n" + re.escape(selector) + r" \{([^}]*)\}", css)
    return {
        name.strip(): value.strip()
        for name, value in (part.split(":", 1) for part in rule.split(";") if part.strip())
    }


def test_the_arrow_takes_no_room_beside_the_price() -> None:
    """The look in a browser (2026-11-24): an arrow set in the line widened the price's column by
    its glyph and its gap, so every column of the Screen moved about 11px as the arrows came and
    again as they went, and on a narrow window it moved the company page's price, whose head
    wraps, by 10px. The arrow is a box of no width and no height on the price's baseline, its
    glyph set from the box's right edge 4px before the price, in ink-muted: no column and no line
    moves. It stays at full strength for 2.5 seconds, then fades in 0.5 and stays gone (4.6 point
    3; the founder, 2026-11-28)."""
    css = _component_file("bundle.css")
    block = css[css.index("/* fairband: the end signal (spec 2026-11-23 refresh experience") :]
    assert _declared(block, ".fb-screen__move") == {
        "display": "inline-block",
        "width": "0",
        "direction": "rtl",
        "text-indent": "4px",
        "line-height": "0",
        "color": "var(--ink-muted)",
        "font-size": "10px",
        "animation": "fb-gone 0.5s ease-out 2.5s forwards",
    }


def test_the_arrow_stays_3_seconds_and_the_marks_come_off_after_it() -> None:
    """4.6 point 3 (the founder, 2026-11-28: "just use the up and down arrows, and increase how
    long it stays slightly"): the arrow's animation is fb-gone, from full strength to none, over
    0.5 seconds after a delay of 2.5, ease-out, and it stays gone (forwards) until the page takes
    the marks off, MARK_MS on: 3,100 ms, the margin of 100 the 1.3 seconds had over the 1.2."""
    css = _component_file("bundle.css")
    block = css[css.index("/* fairband: the end signal (spec 2026-11-23 refresh experience") :]
    animation = _declared(block, ".fb-screen__move")["animation"].split()
    name, duration, timing, delay, fill = animation
    assert (name, timing, fill) == ("fb-gone", "ease-out", "forwards")
    assert (duration, delay) == ("0.5s", "2.5s")
    assert "@keyframes fb-gone { from { opacity: 1; } to { opacity: 0; } }" in block
    assert node("MARK_MS", []) == 3100


def test_the_coloured_tint_of_a_price_is_gone() -> None:
    """4.6 point 3 (the founder, 2026-11-28: "I don't like the background color change when a
    price is updated (teal or terracotta)"): the two coloured keyframes and their rules leave the
    bundle, and no rule tints a cell from a chart fill; the arrow and the Day figure keep the two
    text tokens, and the grey tint stays for every other changed figure."""
    css = _component_file("bundle.css")
    for gone in (
        "fb-changed-up",
        "fb-changed-down",
        "td.fb-changed.fb-up",
        "var(--chart-pos-3) 38%",
        "var(--chart-neg-3) 38%",
    ):
        assert gone not in css, gone
    for rule in (
        ".fb-screen__move.fb-up { color: var(--move-up); }",
        ".fb-screen__move.fb-down { color: var(--move-down); }",
        ".fb-day--up { color: var(--move-up); }",
        ".fb-day--down { color: var(--move-down); }",
        ".fb-day--flat { color: var(--ink-muted); }",
        ".fb-changed { animation: fb-changed 1.2s ease-out; }",
    ):
        assert css.count(rule) == 1, rule


def test_the_price_s_patch_notes_name_the_spec() -> None:
    """Each ``// fairband:`` note on the Price column and on the tint's helper names its spec, as
    every patch to the bundle does (the plan's constraints), those of 2026-11-28 among them."""
    bundle = _component_file("bundle.js")
    for start, end in (
        ("// fairband: a price that moved between two numbers", "{ key: 'price',"),
        ("// fairband: the cell `cell` of the column `key`", "function tinted("),
    ):
        block = bundle[bundle.index(start) : bundle.index(end)]
        notes = [" ".join(n.replace("//", " ").split()) for n in block.split("// fairband:")[1:]]
        assert len(notes) == 3, start
        for note in notes:
            assert "(spec 2026-" in note, note


def test_the_live_box_s_rules() -> None:
    """4.6 point 11 (the founder, 2026-11-28, the mockup's version A): the box is one geometry,
    painted or not, its padding given back by a margin of the same size, so no figure and no
    column moves as it comes and goes; painted where its cell carries fb-live, the ink at 10%; it
    comes and leaves at once, with no transition and no animation. Where it is painted the arrow
    stands 4px before the box, 10px before the figure, and the Price cell's left padding, 18px in
    place of 12px whatever the row, holds the arrow inside the cell at the widest price. The
    patch names the spec."""
    css = _component_file("bundle.css")
    assert _declared(css, ".fb-screen__box") == {
        "display": "inline-block",
        "padding": "1px 6px",
        "margin": "-1px -6px",
        "border-radius": "var(--radius-sm)",
    }
    assert _declared(css, ".fb-live .fb-screen__box") == {
        "background": "color-mix(in srgb, var(--ink) 10%, transparent)"
    }
    assert _declared(css, ".fb-live .fb-screen__move") == {"text-indent": "10px"}
    assert _declared(css, ".fb-screen .fb-table td.fb-screen__price") == {"padding-left": "18px"}
    plain = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    rules = re.findall(r"([^{}]*fb-(?:screen__box|live)[^{}]*)\{([^}]*)\}", plain)
    assert [" ".join(selector.split()) for selector, _ in rules] == [
        ".fb-screen__box",
        ".fb-live .fb-screen__box",
        ".fb-live .fb-screen__move",
    ]
    for _, body in rules:
        assert "transition" not in body and "animation" not in body
    patch = css[: css.index("\n.fb-screen__box {")]
    patch = " ".join(patch[patch.rindex("/* fairband:") :].split())
    assert "spec 2026-11-27 automatic refresh, 4.6 point 11" in patch


def test_the_screen_s_header_lies_over_a_row_s_arrow() -> None:
    """Spec 2026-11-27 automatic refresh, 4.6 point 3, and the look in a browser of its Task 10: an
    arrow fades by its opacity, which lays it among the positioned boxes, painted in the page's
    order, after the header's sticky cells, so the arrow of a row scrolled under the header showed
    over the column's name at each price update. The screen's header cells take z-index 1: over
    the rows, under the bar (5) and so under its menus."""
    css = _component_file("bundle.css")
    rule = ".fb-screen .fb-table thead th { z-index: 1; }"
    assert rule in css
    patch = css[: css.index(rule)]
    patch = " ".join(patch[patch.rindex("/* fairband:") :].split())
    assert "spec 2026-11-27 automatic refresh, 4.6 point 3" in patch
    bar = css[css.index(".fb-screen__bar {") :]
    assert "z-index: 5;" in bar[: bar.index("}")]


def test_no_rule_of_the_bundle_selects_the_methodology_page_s_class() -> None:
    """The Methodology page marks a setting that differs from its default with a class of its own,
    ``is-changed``, in accent (methodology.js, index.html). The tint's class is ``fb-changed``, so
    no rule of the bundle selects the page's, and the page's settings never flash (4.8: three
    motions and no other)."""
    css = _component_file("bundle.css")
    selectors = re.findall(r"([^{};]+)\{", re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL))
    assert selectors and any(".fb-changed" in s for s in selectors)
    assert [s for s in selectors if ".is-changed" in s] == []
