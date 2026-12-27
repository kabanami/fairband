"""The design system's three more series colours and its rule for the chart that takes them (the
Financials tab's design, 7.6 and 10): ``chart-2``, ``chart-3`` and ``chart-4`` stand after
``chart-1`` in ``tokens.json`` and in both themes of ``tokens.css``; the vendored copy the app
serves equals the archive's, byte for byte; the archive's ``charts.md`` names the chart with
several series and keeps its rule against two scales on one plot; and the brand book and
``SpreadChart.md`` make room for that one chart. The archive is read in place, never unpacked
(CLAUDE.md).

The two text colours of a price's move (spec 2026-11-27 automatic refresh, 4.6 points 3 and 4):
``move-up`` and ``move-down`` stand after ``stance-trim``, each reads at 4.5:1 or more on a row's
three grounds in both themes, and on the live box over each of them, the ink at 10% (4.6 point
11; the founder, 2026-11-28), as the price's ``ink`` and a flat change's ``ink-muted`` do; the
brand book, ``ScreenTable.md``, ``ValueCell.md`` and the archive's README say what changed with
them.

The portfolio's strip (spec 2026-12-09 portfolio, 14): the archive's ``charts.md`` names it as
the one chart off a company report and gives it a section; the brand book names it in its Charts
paragraph and adds ``holding`` and ``transaction`` to its words; ``ScreenTable.md`` says what a
column's scope is; and the archive's README notes the patch.

The Quality rank (spec 2026-12-27 quality rank, 12): ``ScreenTable.md`` makes the default ten
columns and names the Quality column, its bar, its dash and its tooltip; and the archive's README
notes the patch. The brand book and ``CLAUDE.md`` name the fade of a part in the Quality block in
one sentence, the founder's: the patch's third document, read here and not with the block's
tests, whose module needs node, so the short check of documents runs it."""

import json
import re
import tarfile
from pathlib import Path

import pytest
from support.page import STATIC

REPOSITORY = Path(__file__).parent.parent.parent
ARCHIVE = REPOSITORY / "docs" / "design-system" / "fairband-design-system_4.tar.gz"
ROOT = "fairband-design-system"
VENDORED = STATIC / "design-system" / "tokens"

# Each new token, its dark value and its light value (spec 7.6).
SERIES = {
    "chart-2": ("#437dde", "#1b3d9c"),
    "chart-3": ("#f3c530", "#b5820c"),
    "chart-4": ("#c05296", "#c562b2"),
}
USAGES = {
    "chart-2": (
        "The second series hue, blue, on a chart whose lines the reader picks. Never on a chart "
        "with a subject."
    ),
    "chart-3": (
        "The third series hue, yellow, on a chart whose lines the reader picks. A mark in a plot, "
        "never a status: `caution` is the status."
    ),
    "chart-4": "The fourth and last series hue, magenta, on a chart whose lines the reader picks.",
}
EXCEPTION = (
    "One chart has no subject, the Financials tab's, whose lines the reader picks: there "
    "`chart-1` to `chart-4` name the lines."
)
# charts.md's section for that chart, whole, from its heading to the line before the next.
SECTION = """
## Several series the reader picks

One chart in Fairband has no subject: the Financials tab's, where the reader picks up to four
lines and none is the point more than another. That chart, and only a chart like it, takes
`chart-1` to `chart-4`. Every other chart keeps one hue and `chart-context`.

- A line takes the lowest of the four that is free when it is picked and keeps it until it
  leaves the chart. Taking one line off never repaints the others. One line alone wears
  `chart-1`.
- Never a fifth colour: the chart holds four lines.
- Lines of one unit share a plot and a scale. Another unit takes a plot of its own under it, on
  the same periods. Never two scales on one plot.
- An amount, a per-share figure or a share count is a column from zero; a rate is a line on an
  axis that fits its range.
- With one line, a figure below zero takes `chart-neg-3`, the polarity pair. With several, a
  column wears its line's colour above zero and below: colour is identity there.
- The legend is the row of labels above the plot, each a swatch, a name and the newest figure.
  Text never wears a series colour.
- This chart spans the page, so a column is at most 44px wide alone and 28px among several.
  `chart-bar-max` stays `HistoryBars`'s.
- The four were measured as a set: every pair is 10.6 or more apart under simulated protan and
  deutan sight and 21 or more under full sight (OKLab ΔE × 100), and each is 3:1 or more on
  `surface-raised`, in both themes. They are not held to the palette method's lightness band
  (OKLCH L 0.48 to 0.67 in the dark theme, 0.43 to 0.77 in the light one) or to its chroma floor
  (0.10). `chart-1` is the accent, which is lighter than the band in the dark theme and under
  the floor in the light one; `chart-3` is lighter than the band in the dark theme and `chart-2`
  darker than it in the light one. Two pairs share a lightness, `chart-2` and `chart-4` in the
  dark theme and `chart-3` and `chart-4` in the light one: hue alone keeps them apart. Under
  simulated tritan sight, which the method reports and does not gate, the light theme's
  `chart-3` and `chart-4` are 4.7 apart: the hover box names each line with its figure, and a
  period's columns stand in the labels' order. None is a `phase-*`, `caution` or `critical`
  value. `chart-3` is a yellow near `caution`: it is a mark in a plot, never a status.
"""


def _member(name: str) -> bytes:
    """A file of the archive, by its path under the root folder, read without unpacking."""
    with tarfile.open(ARCHIVE, "r:gz") as archive:
        member = archive.extractfile(f"{ROOT}/{name}")
        assert member is not None, name
        return member.read()


def test_the_three_series_tokens_stand_in_both_themes() -> None:
    """In the vendored tokens.css each of --chart-2, --chart-3 and --chart-4 is declared three
    times: its dark value once, in the dark root, and its light value twice, in the light theme
    and the light preference. In tokens.json the three follow chart-1 in order, each with its two
    values and its usage, and chart-1's usage names the exception."""
    css = (VENDORED / "tokens.css").read_text(encoding="utf-8")
    light = css.index('[data-theme="light"] {')
    for token, (dark_value, light_value) in SERIES.items():
        declared = re.findall(rf"^\s*--{token}: (\S+);$", css, re.MULTILINE)
        assert declared == [dark_value, light_value, light_value], token
        assert css.index(f"  --{token}: {dark_value};") < light, token
    colours = json.loads((VENDORED / "tokens.json").read_text(encoding="utf-8"))["color"]
    names = [entry["name"] for entry in colours["tokens"]]
    first = names.index("chart-1")
    assert names[first : first + 5] == ["chart-1", "chart-2", "chart-3", "chart-4", "chart-context"]
    entries = {entry["name"]: entry for entry in colours["tokens"]}
    for token, (dark_value, light_value) in SERIES.items():
        assert entries[token]["value"] == {"dark": dark_value, "light": light_value}, token
        assert entries[token]["usage"] == USAGES[token], token
    assert entries["chart-1"]["usage"].endswith(" " + EXCEPTION)


def test_the_vendored_tokens_are_the_archive_s() -> None:
    """tokens.json and tokens.css under static/design-system/tokens equal the archive's, byte for
    byte."""
    for name in ("tokens.json", "tokens.css"):
        assert (VENDORED / name).read_bytes() == _member(f"tokens/{name}"), name


def test_the_chart_rules_name_the_chart_with_several_series() -> None:
    """The archive's charts.md has the section for the chart whose lines the reader picks, after
    the rule of one series hue and before the polarity's, and the section is SECTION, word for
    word; the rule of one series hue sends the reader there, the paragraph on the categorical
    checks sends the reader there too, and the rule against two scales on one plot stands."""
    charts = _member("docs/charts.md").decode("utf-8")
    heading = "\n## Several series the reader picks\n"
    assert charts.count(heading) == 1
    emphasis = charts.index("\n## Emphasis, not categorical colour\n")
    polarity = charts.index("\n## Polarity uses the status pair\n")
    assert emphasis < charts.index(heading) < polarity
    start = charts.index(heading) + 1  # the heading's own line
    section = charts[start : charts.index("\n## ", start)]
    assert " ".join(section.split()) == " ".join(SECTION.split())
    assert (
        "no categorical palette to get wrong — and if one ever appears, the answer is small "
        "multiples, not more hues. One chart is the exception; see *Several series the reader "
        "picks*.\n" in charts
    )
    assert "Never two y-scales on one plot" in charts
    assert (
        "\nNo other chart has a categorical palette, so the six categorical checks do not apply to "
        "them; *Several series the reader picks* says what its four colours were held to. "
        "`chart-context` is held to the 3:1 mark-contrast floor" in charts
    )
    assert "Because there is no categorical palette" not in charts
    assert "apply to that one chart alone" not in charts


def test_the_rest_of_the_design_system_allows_the_one_chart() -> None:
    """The brand book's paragraph on charts and SpreadChart's rule against a third line, which
    said Fairband has one series hue and no categorical palette, make room for the chart whose
    lines the reader picks."""
    book = _member("docs/brand-book.md").decode("utf-8")
    assert (
        "plus a validated diverging scale for anything measured against a baseline; the one chart "
        "whose lines the reader picks takes four series hues." in book
    )
    spread = _member("docs/components/SpreadChart.md").decode("utf-8")
    assert "and Fairband has no categorical palette for a chart with a subject.\n" in spread
    assert "no categorical palette by design" not in spread


def _colours() -> dict[str, dict[str, str]]:
    """The vendored tokens.json's colour tokens by name, each its value per theme."""
    tokens = json.loads((VENDORED / "tokens.json").read_text(encoding="utf-8"))["color"]["tokens"]
    return {entry["name"]: entry["value"] for entry in tokens}


def value(token: str, theme: str) -> str:
    """The hex value of ``token`` in ``theme``, an alias (``{accent}``) followed to its value."""
    colours = _colours()
    found = colours[token][theme]
    while found.startswith("{"):
        found = colours[found[1:-1]][theme]
    return found


def usage(token: str) -> str:
    """The usage sentence of ``token`` in the vendored tokens.json."""
    tokens = json.loads((VENDORED / "tokens.json").read_text(encoding="utf-8"))["color"]["tokens"]
    return next(str(entry["usage"]) for entry in tokens if entry["name"] == token)


def _channels(colour: str) -> list[float]:
    """The red, green and blue of a hex colour (``#rrggbb``), each from 0 to 1."""
    return [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]


def _luminance(colour: str) -> float:
    """WCAG 2's relative luminance of a hex colour."""
    linear = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in _channels(colour)
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(one: str, other: str) -> float:
    """WCAG 2's contrast ratio of two hex colours, the lighter's luminance over the darker's."""
    light, dark = sorted((_luminance(one), _luminance(other)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def mix(fill: str, ground: str, share: float) -> str:
    """``fill`` at ``share`` over ``ground``, as ``color-mix(in srgb, fill 10%, transparent)``
    paints on it at a share of 0.10: each channel ``share`` of the fill's and the rest of the
    ground's."""
    parts = zip(_channels(fill), _channels(ground), strict=True)
    return "#" + "".join(f"{round((f * share + g * (1 - share)) * 255):02x}" for f, g in parts)


@pytest.mark.parametrize("theme", ["dark", "light"])
@pytest.mark.parametrize("token", ["move-up", "move-down"])
@pytest.mark.parametrize("ground", ["surface", "surface-hover", "surface-selected"])
def test_a_price_s_move_reads_at_4_5_on_a_row_s_three_grounds(
    theme: str, token: str, ground: str
) -> None:
    assert contrast(value(token, theme), value(ground, theme)) >= 4.5


@pytest.mark.parametrize("theme", ["dark", "light"])
@pytest.mark.parametrize("token", ["move-up", "move-down", "ink", "ink-muted"])
@pytest.mark.parametrize("ground", ["surface", "surface-hover", "surface-selected"])
def test_a_live_figure_reads_at_4_5_on_its_box(theme: str, token: str, ground: str) -> None:
    """4.6 point 11 (the founder, 2026-11-28): while live prices are shown the Price and the Day
    figure stand on a grey box, the ink at 10% over the row's ground, ``color-mix(in srgb,
    var(--ink) 10%, transparent)``. The day's change in either tone, the price in ink and a flat
    change in muted ink each read at 4.5:1 or more on it, on a plain, a hovered and a selected
    row, in both themes."""
    box = mix(value("ink", theme), value(ground, theme), 0.10)
    assert contrast(value(token, theme), box) >= 4.5


def test_the_two_colours_and_their_usage() -> None:
    """Teal and terracotta, the brand book's pair, stepped from ``chart-pos-3`` and
    ``chart-neg-3`` until each reads as text on a hovered or a selected row (4.6 point 4), then
    once more in lightness, so each reads on the live box too (point 11; the founder,
    2026-11-28). They follow ``stance-trim`` in tokens.json, and tokens.css declares each in its
    three blocks: the dark value in the dark root, the light value in the light theme and the
    light preference."""
    assert value("move-up", "dark") == "#1db5a1" and value("move-up", "light") == "#006b58"
    assert value("move-down", "dark") == "#dc8c71" and value("move-down", "light") == "#9f4323"
    assert usage("move-up") == (
        "A price that is up on the day: the day's change, the arrow before a price that moved. "
        "Reads above 4.5:1 as text on `surface`, `surface-hover` and `surface-selected` in both "
        "themes, and on the live box over each. Says nothing about value."
    )
    assert usage("move-down") == (
        "A price that is down on the day: the day's change, the arrow before a price that moved. "
        "Reads above 4.5:1 as text on `surface`, `surface-hover` and `surface-selected` in both "
        "themes, and on the live box over each. Says nothing about value."
    )
    names = list(_colours())
    at = names.index("stance-trim")
    assert names[at : at + 3] == ["stance-trim", "move-up", "move-down"]
    css = (VENDORED / "tokens.css").read_text(encoding="utf-8")
    light = css.index('[data-theme="light"] {')
    for token in ("move-up", "move-down"):
        dark_value, light_value = value(token, "dark"), value(token, "light")
        declared = re.findall(rf"^\s*--{token}: (\S+);$", css, re.MULTILINE)
        assert declared == [dark_value, light_value, light_value], token
        assert css.index(f"  --{token}: {dark_value};") < light, token


def test_the_brand_book_names_the_day_s_change_the_number_and_the_two_colours() -> None:
    """4.6 points 4 and 5 and section 6: a day's change carries two decimals; where the price sits
    is said by a number on the screen, its word the filter's and the hover's; the Colour paragraph
    ends with the two colours of a price's move. The sentences they replace are gone."""
    book = _member("docs/brand-book.md").decode("utf-8")
    assert (
        "Percentages and multiples take their suffix the same way: `4.4%`, `1.18x`. Percentages "
        "carry one decimal at most, but a price's change on the day, which carries two: "
        "`+0.82%`.\n" in book
    )
    assert "Percentages carry one decimal at most.\n" not in book
    colour = next(line for line in book.splitlines() if line.startswith("**Colour.**"))
    assert colour.endswith(
        "never reuse a phase colour for a state. A price's move has two text colours, `move-up` "
        "and `move-down`, teal and terracotta: on the day's change, on the arrow before a price "
        "that moved and, as a tint, on its cell. They say up or down today and nothing about "
        "value."
    )
    assert (
        " Where the price sits is said by a number on the screen, price ÷ value, and by the zone "
        "it lands in on the meter; its word, Well below to Well above, is the filter's and the "
        "cell's hover. No glyph says it.\n" in book
    )
    assert "Where the price sits is said in words" not in book


def test_screen_table_and_value_cell_make_room_for_the_day_column() -> None:
    """``ScreenTable.md`` allows the Day column, the one change on the day, and says the page
    orders the rows itself for the five columns that follow a live price; the default is ten
    columns now, the Quality column after Phase among them (spec 2026-12-27 quality rank, 10).
    ``ValueCell.md`` gives the day's change its colours, since it is no value."""
    table = _member("docs/components/ScreenTable.md").decode("utf-8")
    assert (
        "`sort` drives the header indicator only — sorting happens in the engine, the only thing "
        "that knows how to order a column of values with different validity states. Between two "
        "reads the page orders the rows itself for the five columns that follow a live price, by "
        "the engine's rule.\n" in table
    )
    assert (
        "\nDon't add a sparkline or a logo **to the screen**. The Day column is the one change on "
        "the day (the founder, 2026-11-27). Every pixel one takes is a row the reader cannot "
        "see." in table
    )
    assert "change-on-day column" not in table
    assert "Omit both and the default ten render with the chooser inert." in table
    assert "**The chooser starts from the default ten and can always return to them.**" in table
    assert "default nine" not in table
    assert "default eight" not in table
    cell = _member("docs/components/ValueCell.md").decode("utf-8")
    assert (
        "\nDon't colour the figure itself by direction or size. The day's change is no value: it "
        "takes `move-up` or `move-down`. The glyph, the basis word and the freshness mark carry "
        "meaning; `ink` carries the number.\n" in cell
    )


def test_the_archive_s_readme_notes_the_patch() -> None:
    """The README's note on the repository's patches gains this one, under the note of the
    patches of 2026-11-16, and names B-221 as that note does."""
    readme = _member("README.md").decode("utf-8")
    earlier = readme.index("**Patched in the repository on 2026-11-16**")
    note = readme.index("**Patched in the repository on 2026-11-27**")
    assert earlier < note < readme.index("\n## New in this build\n")
    paragraph = readme[note : readme.index("\n\n", note)]
    for named in (
        "`move-up`",
        "`move-down`",
        "`docs/brand-book.md`",
        "`docs/components/ScreenTable.md`",
        "`docs/components/ValueCell.md`",
        "B-221",
    ):
        assert named in paragraph, named


def test_the_chart_rules_name_the_portfolio_s_strip() -> None:
    """charts.md names the strip in its first paragraph and has its section between Polarity and
    Marks; the polarity pair, the context grey and the label rule stand in it (spec 2026-12-09
    portfolio, 14)."""
    charts = _member("docs/charts.md").decode("utf-8")
    first = charts[: charts.index("\n## ")]
    assert "One chart stands off a report: the portfolio's strip" in first
    heading = "\n## The portfolio's strip\n"
    assert charts.count(heading) == 1
    assert (
        charts.index("\n## Polarity uses the status pair\n")
        < charts.index(heading)
        < charts.index("\n## Marks\n")
    )
    start = charts.index(heading) + 1
    section = charts[start : charts.index("\n## ", start)]
    for words in (
        "`chart-pos-3`",
        "`chart-neg-3`",
        "`chart-context`",
        "`ink-inverse`",
        "5.5% or more",
        "3% or more",
        "24px",
    ):
        assert words in section, words


def test_the_brand_book_names_the_strip_and_the_two_words() -> None:
    """The brand book's Charts paragraph names the portfolio's strip as the one chart off a
    report, the sentence after it as it was, and its words gain ``holding`` and ``transaction``
    after the screen's row, each row whole (spec 2026-12-09 portfolio, 14)."""
    book = _member("docs/brand-book.md").decode("utf-8")
    charts = next(line for line in book.splitlines() if line.startswith("**Charts.**"))
    assert charts.startswith(
        "**Charts.** Charts live on a company report, never on the screen; one chart stands off a "
        "report, the portfolio's strip ([Charts](charts.md)). Fairband has one series hue"
    )
    assert (
        '| the screen | watchlist, list | the one row-per-company view; "screen" is never the '
        "verb |\n"
        "| holding | position | a company the owner holds shares of, computed from his "
        "transactions |\n"
        "| transaction | trade, ledger row | a dated row the owner records: an opening position, "
        "a buy, a sale, a dividend, a deposit or a withdrawal; never changed, and corrected by a "
        "reversal |\n" in book
    )


def test_screen_table_says_what_a_scope_is() -> None:
    """``ScreenTable.md`` says, in the paragraph after the one on ``dense``, what a column's scope
    is (spec 2026-12-09 portfolio, 14)."""
    table = _member("docs/components/ScreenTable.md").decode("utf-8")
    assert (
        "`chooser: false` hides the column chooser.\n\n`scope` names the view that draws the "
        "table. A catalog column may carry a scope: it is drawn, and offered in the Columns menu, "
        "only under that scope." in table
    )


def test_the_archive_s_readme_notes_the_portfolio_s_patch() -> None:
    """The README's note on the repository's patches gains the portfolio's, under the note of
    2026-11-27 and before "New in this build", and names the three documents it patched and
    B-221 (spec 2026-12-09 portfolio, 14)."""
    readme = _member("README.md").decode("utf-8")
    earlier = readme.index("**Patched in the repository on 2026-11-27**")
    note = readme.index("**Patched in the repository on 2026-12-09**")
    assert earlier < note < readme.index("\n## New in this build\n")
    paragraph = readme[note : readme.index("\n\n", note)]
    for named in (
        "`docs/charts.md`",
        "`docs/brand-book.md`",
        "`docs/components/ScreenTable.md`",
        "B-221",
    ):
        assert named in paragraph, named


def test_screen_table_names_the_quality_column() -> None:
    """``ScreenTable.md`` names the Quality column in its rules: its cell, a bar of five segments
    from ``quality``, its em dash with ``qualityNote`` for a row with no rank, and the tooltip the
    bar draws, which leads with the number (spec 2026-12-27 quality rank, 10 and 12). The rule of
    the segments reads one way, as the bundle draws them, max(1, ⌈q ÷ 20⌉) of the whole number q:
    65 fills four, where a rounding of 65 ÷ 20 would give three (Task 8's review)."""
    table = _member("docs/components/ScreenTable.md").decode("utf-8")
    start = table.index("\n**Quality is a bar of five segments")
    paragraph = table[start + 1 : table.index("\n\n", start + 1)]
    assert table.index("\n## Rules\n") < start < table.index("\n**The chooser starts")
    for words in (
        "a bar of five segments",
        (
            "Its whole number is the rank rounded half up. The cell fills one segment for every 20"
            " points of the whole number, or part of 20, and never fewer than one — 91 fills five,"
            " 80 four, 65 four, 7 one."
        ),
        "the tooltip leads with the number",
        "`quality`",
        "`qualityParts`",
        "`qualityNote`",
        "`chart-1`",
        "`chart-mid`",
        "`hairline`",
        "`radius-sm`",
        "`figure-lg`",
        "`ink-muted`",
    ):
        assert words in paragraph, words
    assert "one segment for every 20 points of its whole number, rounded half up" not in paragraph


def test_the_archive_s_readme_notes_the_quality_rank_s_patch() -> None:
    """The README's note on the repository's patches gains the Quality rank's, under the note of
    2026-12-19 and before "New in this build", and names the documents it patched and B-221 (spec
    2026-12-27 quality rank, 12)."""
    readme = _member("README.md").decode("utf-8")
    earlier = readme.index("**Patched in the repository on 2026-12-19**")
    note = readme.index("**Patched in the repository on 2026-12-27**")
    assert earlier < note < readme.index("\n## New in this build\n")
    paragraph = readme[note : readme.index("\n\n", note)]
    for named in (
        "`docs/brand-book.md`",
        "`docs/components/ScreenTable.md`",
        "`README.md`",
        "B-221",
    ):
        assert named in paragraph, named


# The founder's sentence of 2026-12-27 (spec 2026-12-27 quality rank, 12), in the brand book and in
# CLAUDE.md: the one place a figure reads below 4.5:1.
FADE = (
    "In the company page's Quality block a part's bar and its number fade with the part's rank, "
    "from 15% of their strength at a rank of 0 to full strength at 100: the one place a figure "
    "reads below 4.5:1, so the row's title and its name carry the number, and the overall number "
    "does not fade (the founder, 2026-12-27)."
)


def test_the_brand_book_allows_the_fade_of_a_part() -> None:
    """The sentence follows the brand book's rule of 4.5:1 under Visual foundations, in its
    paragraph (spec 12)."""
    book = _member("docs/brand-book.md").decode("utf-8")
    assert FADE in book
    [rule] = [line for line in book.splitlines() if line.startswith("Every text colour's usage")]
    assert rule.endswith(" in dark. " + FADE)


def test_the_project_s_instructions_name_the_fade_of_a_part() -> None:
    assert FADE in " ".join((REPOSITORY / "CLAUDE.md").read_text(encoding="utf-8").split())
