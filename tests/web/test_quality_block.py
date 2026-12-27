"""The Quality block on the company page's Overview (spec 2026-12-27 quality rank, 11): the whole
number at full strength with its lines beside it, then five rows, each a part's name, a thin bar
whose fill is as wide as the part's rank, and its whole number, the fill and the number fading
with the rank; each row's title and accessible name the part's definition and its rank. A company
with a reason has the reason, and one with no rank and no reason, or with no row, "No rank yet."
company.js, company_overview.js and company_chart.js run in node after the bundle and app.js
(``support.page``), and the tests read the trees their builders return.

The company is ``page_answers``' LFOX with ``QUALITY``: a rank of 91.4, the parts 96.6, 98.0,
52.3, 51.0 and 100.0 on ten kept years, 3rd of 15 in Industrial - Distribution.

The fade of a part is the one place a figure reads below 4.5:1, and the brand book and
``CLAUDE.md`` say so in one sentence, the founder's of 2026-12-27 (spec 12). The archive's brand
book is read in place, never unpacked (CLAUDE.md)."""

import copy
import re
import tarfile
from pathlib import Path
from typing import Any

import pytest
from support import page_answers as answers
from support.page import NODE, STATIC, classed, elements, node, text
from support.web import _static_file

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

SCRIPTS = (STATIC / "company.js", STATIC / "company_overview.js", STATIC / "company_chart.js")

NAMES = ["Returns", "Stability", "Cash conversion", "Dilution", "Safety"]
DEFINITIONS = [
    "Return on invested capital over ten years, and gross profit ÷ total assets over three years.",
    (
        "The share of the last ten years with a return on invested capital above the hurdle rate,"
        " and how little that return varies from year to year."
    ),
    "Free cash flow after stock-based pay ÷ net income over ten years, counted up to 100%.",
    "Change in the diluted share count over five years. A falling count ranks higher.",
    "Operating cash flow ÷ total debt over three years, ranked within the industry.",
]


def _page(helper: str, *args: Any) -> Any:
    """What ``companyPage.<helper>`` returns on ``args``, company.js, company_overview.js and
    company_chart.js loaded after app.js, as the page loads them."""
    return node("companyPage." + helper, list(args), *SCRIPTS)


def _rule(selector: str) -> str:
    """The declarations of the page's one rule whose line opens with ``selector``, on one line."""
    css = _static_file("index.html")
    ends = [m.end() for m in re.finditer(r"(?m)^[ \t]*" + re.escape(selector), css)]
    assert len(ends) == 1, selector
    return " ".join(css[ends[0] : css.index("}", ends[0])].split())


def _quality(**changes: Any) -> dict[str, Any]:
    """A copy of ``QUALITY`` with its top-level fields in ``changes`` replaced."""
    return copy.deepcopy(answers.QUALITY) | copy.deepcopy(changes)


def _block(quality: dict[str, Any] | None) -> Any:
    """The block drawn for a detail whose ``quality`` is ``quality``."""
    return _page("quality", answers.detail(quality=quality))


def _title(tree: Any) -> str:
    """The text of the block's title, its head's ``h2``."""
    [title] = [e for e in elements(tree) if e.get("type") == "h2"]
    return text(title)


def _lines(tree: Any) -> list[str]:
    """The texts of the lines beside the number."""
    [lines] = classed(tree, "app-quality__lines")
    return [text(line) for line in lines["props"]["children"] if line is not None]


def _style(element: dict[str, Any]) -> dict[str, Any]:
    return element["props"].get("style") or {}


def test_the_block_leads_with_the_number_at_full_strength() -> None:
    tree = _block(answers.QUALITY)
    assert tree["type"] == "section"
    assert _title(tree) == "Quality"
    [note] = classed(tree, "app-quality__note")
    assert note["props"]["className"].split() == [
        "caption",
        "app-company__note",
        "app-quality__note",
    ]
    assert text(note) == "rank among all companies, 100 is best"
    [head] = classed(tree, "app-quality__head")
    [number] = classed(head, "app-quality__rank")
    assert number["props"]["className"].split() == ["figure-lg", "app-quality__rank"]
    assert text(number) == "91"
    assert "opacity" not in _style(number)
    [lines] = classed(head, "app-quality__lines")
    assert lines["props"]["className"].split() == ["caption", "app-quality__lines"]
    assert _lines(tree) == [
        "at or above 91% of companies",
        "3rd of 15 in Industrial - Distribution",
    ]
    # the head stands before the rows
    found = list(elements(tree))
    assert found.index(head) < found.index(classed(tree, "app-quality__row")[0])


def test_a_part_s_bar_and_number_fade_with_its_rank() -> None:
    rows = classed(_block(answers.QUALITY), "app-quality__row")
    assert [text(classed(row, "app-quality__name")[0]) for row in rows] == NAMES
    fills = [classed(row, "app-quality__fill")[0] for row in rows]
    numbers = [classed(row, "app-quality__num")[0] for row in rows]
    assert [f["type"] for f in fills] == ["i"] * 5
    assert [n["props"]["className"].split() for n in numbers] == [
        ["figure", "app-quality__num"]
    ] * 5
    assert [text(n) for n in numbers] == ["97", "98", "52", "51", "100"]
    assert _style(fills[2]) == {"width": "52%", "opacity": "0.59"}
    assert _style(numbers[2]) == {"opacity": "0.59"}
    assert _style(fills[4]) == {"width": "100%", "opacity": "1.00"}
    assert _style(numbers[4]) == {"opacity": "1.00"}
    for row in rows:
        [name] = classed(row, "app-quality__name")
        [track] = classed(row, "app-quality__track")
        assert name["props"]["className"].split() == ["body", "app-quality__name"]
        assert "opacity" not in _style(name) and "opacity" not in _style(track)
    parts = answers.QUALITY["parts"] | {"cashConversion": 0.4}
    low = classed(_block(_quality(parts=parts)), "app-quality__row")[2]
    assert _style(classed(low, "app-quality__fill")[0]) == {"width": "0%", "opacity": "0.15"}
    assert text(classed(low, "app-quality__num")[0]) == "0"
    assert _style(classed(low, "app-quality__num")[0]) == {"opacity": "0.15"}


def test_every_part_has_its_definition() -> None:
    rows = classed(_block(answers.QUALITY), "app-quality__row")
    numbers = ["97", "98", "52", "51", "100"]
    for row, definition, number in zip(rows, DEFINITIONS, numbers, strict=True):
        sentence = definition + " Rank " + number + " of 100."
        assert row["props"]["title"] == row["props"]["aria-label"] == sentence
        # a named group, so the name is read; an image would hide the name and the number inside
        assert row["props"]["role"] == "group"
    assert rows[2]["props"]["title"].endswith("counted up to 100%. Rank 52 of 100.")


def test_a_short_record_says_its_years() -> None:
    assert _lines(_block(_quality(years=7))) == [
        "at or above 91% of companies",
        "3rd of 15 in Industrial - Distribution",
        "short record: 7 years",
    ]
    assert _lines(_block(_quality(years=9)))[2:] == ["short record: 9 years"]
    assert len(_lines(_block(_quality(years=10)))) == 2


def test_the_position_among_all_companies() -> None:
    group = {"name": "", "kind": "all", "size": 1453, "position": 3}
    assert _lines(_block(_quality(group=group)))[1] == "3rd of 1,453 companies"
    ordinals = {
        1: "1st",
        2: "2nd",
        3: "3rd",
        4: "4th",
        11: "11th",
        12: "12th",
        13: "13th",
        21: "21st",
        22: "22nd",
        23: "23rd",
        101: "101st",
    }
    for position, ordinal in ordinals.items():
        line = _lines(_block(_quality(group=group | {"position": position})))[1]
        assert line == ordinal + " of 1,453 companies", position
    sector = {"name": "Industrials", "kind": "sector", "size": 120, "position": 11}
    assert _lines(_block(_quality(group=sector)))[1] == "11th of 120 in Industrials"


def test_a_company_with_a_reason() -> None:
    quality = _quality(
        rank=None, parts=None, group=None, reason="fewer than five years of return on capital"
    )
    tree = _block(quality)
    assert _title(tree) == "Quality"
    [paragraph] = [e for e in elements(tree) if e.get("type") == "p"]
    assert paragraph["props"]["className"].split() == ["body", "app-quality__none"]
    assert text(paragraph) == "No rank: fewer than five years of return on capital."
    assert classed(tree, "app-quality__row") == []
    assert classed(tree, "app-quality__head") == []


def test_a_company_with_no_row() -> None:
    """No row, and a row recorded after the last ranking, with no rank and no reason."""
    unread = _quality(rank=None, parts=None, group=None, ranked=None, rankedAt=None)
    for quality in (None, unread):
        tree = _block(quality)
        assert _title(tree) == "Quality"
        [paragraph] = [e for e in elements(tree) if e.get("type") == "p"]
        assert paragraph["props"]["className"].split() == ["body", "app-quality__none"]
        assert text(paragraph) == "No rank yet."
        assert classed(tree, "app-quality__row") == []


def test_the_block_stands_between_the_value_and_the_statistics() -> None:
    tree = _page("draw.overview", answers.OVERVIEW, answers.detail(quality=answers.QUALITY))
    left = tree["props"]["children"][0]
    company, *blocks = left["props"]["children"]
    titles = [_title(_page("Company", company["props"]))] + [_title(block) for block in blocks]
    assert titles == ["Company", "Fairband value", "Quality", "Key statistics"]
    assert blocks[1] == _block(answers.QUALITY)


def test_the_block_s_rules_use_the_tokens() -> None:
    row = _rule(".app-quality__row {")
    assert "grid-template-columns: 128px 1fr 3ch;" in row
    assert "gap: var(--space-3);" in row
    assert "border-top: 1px solid var(--hairline);" in row
    assert "padding: 5px 0;" in row and "padding: 5px 0;" in _rule(".app-kv__row {")
    track = _rule(".app-quality__track {")
    assert "height: 6px;" in track
    assert "background: var(--chart-mid);" in track
    assert "border-radius: var(--radius-sm);" in track
    fill = _rule(".app-quality__fill {")
    assert "display: block;" in fill and "height: 100%;" in fill
    assert "background: var(--chart-1);" in fill
    assert "border-radius: var(--radius-sm);" in fill
    assert "margin: 0;" in _rule(".app-quality__none {")
    head = _rule(".app-quality__head {")
    assert "display: flex;" in head and "gap: var(--space-3);" in head
    assert "color: var(--ink-muted);" in _rule(".app-quality__lines {")
    assert "text-align: right;" in _rule(".app-quality__num {")
    for rule in (row, track, fill, head):
        assert "#" not in rule and "rgb" not in rule


REPOSITORY = Path(__file__).parent.parent.parent
ARCHIVE = REPOSITORY / "docs" / "design-system" / "fairband-design-system_4.tar.gz"
FADE = (
    "In the company page's Quality block a part's bar and its number fade with the part's rank, "
    "from 15% of their strength at a rank of 0 to full strength at 100: the one place a figure "
    "reads below 4.5:1, so the row's title and its name carry the number, and the overall number "
    "does not fade (the founder, 2026-12-27)."
)


def _brand_book() -> str:
    """The archive's brand book, read without unpacking, as
    ``test_loading_bar.test_the_brand_book_allows_motion_in_four_places`` reads it."""
    with tarfile.open(ARCHIVE, "r:gz") as archive:
        member = archive.extractfile("fairband-design-system/docs/brand-book.md")
        assert member is not None
        return member.read().decode("utf-8")


def test_the_brand_book_allows_the_fade_of_a_part() -> None:
    """The sentence follows the brand book's rule of 4.5:1 under Visual foundations, in its
    paragraph (spec 12)."""
    book = _brand_book()
    assert FADE in book
    [rule] = [line for line in book.splitlines() if line.startswith("Every text colour's usage")]
    assert rule.endswith(" in dark. " + FADE)


def test_the_project_s_instructions_name_the_fade_of_a_part() -> None:
    assert FADE in " ".join((REPOSITORY / "CLAUDE.md").read_text(encoding="utf-8").split())
