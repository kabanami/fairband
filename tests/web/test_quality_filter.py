"""The Quality filter on the screen (B-484; the founder, 2026-12-30: "build the quality filter"):
a QUALITY section of the Filters menu after PHASE, five bands, best first, and one chip. A band
is one segment of the Quality column's bar (``tests/web/test_quality_column.py``): the filter
reads the count of segments a row's rank fills, so the rows a band keeps are the rows whose bar
ends on that segment. A row with no rank matches no band. The group, its bands, the chip and the
menu's section are ``fairband:`` patches of the vendored bundle; the narrowing is the page's.

The bundle and the page's script run in node (``support.page``); the menu opens on a press, which
the stub's state never sees, so its section is read in the bundle's source."""

from typing import Any

import pytest
from support.page import BUNDLE, NODE, elements, node, text

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

BANDS = [(5, "81–100"), (4, "61–80"), (3, "41–60"), (2, "21–40"), (1, "0–20")]


def _row(ticker: str, quality: float | None) -> dict[str, Any]:
    """A valued screen row whose Quality rank is ``quality``."""
    return {
        "ticker": ticker,
        "name": f"{ticker} Co",
        "phase": 5,
        "price": 100.0,
        "sector": "Technology",
        "industry": "Semiconductors",
        "capBand": "mid",
        "watchlists": [],
        "reviewed": None,
        "freshness": "current",
        "designation": "near",
        "agentStance": None,
        "quality": quality,
    }


BEST = _row("BEST", 91.1)
EDGE = _row("EDGE", 80.5)  # the page shows 81, so its bar fills five segments
FOUR = _row("FOUR", 80.4)  # the page shows 80: four segments
MIDL = _row("MIDL", 47.0)
LAST = _row("LAST", 0.2)  # the page shows 0, and the bar fills one segment
NONE = _row("NONE", None)  # a company with no rank
ROWS = [BEST, EDGE, FOUR, MIDL, LAST, NONE]


def _filters(**chosen: Any) -> dict[str, Any]:
    return node("Fairband.EMPTY_FILTERS", []) | chosen


def _tickers(rows: list[dict[str, Any]]) -> list[str]:
    return [row["ticker"] for row in rows]


def test_the_empty_filters_hold_a_quality_group() -> None:
    assert node("Fairband.EMPTY_FILTERS", [])["quality"] == []


def test_the_bands_are_the_bar_s_five_segments_best_first() -> None:
    """Each band's id is the count of segments its ranks fill, and its word the whole numbers at
    its two ends, which fill that count and no other."""
    bands = node("Fairband.QUALITY_BANDS", [])
    assert [(band["id"], band["word"]) for band in bands] == BANDS
    for count, word in BANDS:
        low, high = (int(end) for end in word.split("–"))
        assert node("Fairband.qualitySegments", [low]) == count
        assert node("Fairband.qualitySegments", [high]) == count
    assert node("Fairband.qualitySegments", [81]) != node("Fairband.qualitySegments", [80])


def test_a_chosen_band_narrows_the_rows() -> None:
    """An empty group narrows nothing; a chosen band keeps the rows whose bar fills its count of
    segments, by the whole number the page shows; two bands keep the rows of either; the FIND
    text and the other groups still narrow; a row with no rank matches no band."""
    assert _tickers(node("narrow", [ROWS, "", _filters()])) == _tickers(ROWS)
    assert _tickers(node("narrow", [ROWS, "", _filters(quality=[5])])) == ["BEST", "EDGE"]
    assert _tickers(node("narrow", [ROWS, "", _filters(quality=[4])])) == ["FOUR"]
    assert _tickers(node("narrow", [ROWS, "", _filters(quality=[1, 5])])) == [
        "BEST",
        "EDGE",
        "LAST",
    ]
    assert _tickers(node("narrow", [ROWS, "ed", _filters(quality=[5])])) == ["EDGE"]
    assert _tickers(node("narrow", [ROWS, "", _filters(quality=[5], phase=[4])])) == []
    every = _filters(quality=[1, 2, 3, 4, 5])
    assert _tickers(node("narrow", [ROWS, "", every])) == ["BEST", "EDGE", "FOUR", "MIDL", "LAST"]


def _chips(filters: dict[str, Any]) -> list[str]:
    tree = node("Fairband.ScreenTable", [{"rows": [], "filters": filters}])
    return [
        text(e)
        for e in elements(tree)
        if e.get("type") == "button" and "fb-screen__chip" in e["props"].get("className", "")
    ]


def test_the_quality_chip_follows_the_phase_s() -> None:
    """One band reads by its ends; bands that touch read as one range, whatever order the boxes
    were ticked in; two bands apart read both, best first; more by their count. The chip stands
    between the phase's and the cap size's."""
    assert _chips(_filters(quality=[5])) == ["Quality 81–100"]
    assert _chips(_filters(quality=[1])) == ["Quality 0–20"]
    assert _chips(_filters(quality=[4, 5])) == ["Quality 61–100"]
    assert _chips(_filters(quality=[3, 5, 4])) == ["Quality 41–100"]
    assert _chips(_filters(quality=[2, 1, 3, 5, 4])) == ["Quality 0–100"]
    assert _chips(_filters(quality=[3, 5])) == ["Quality 81–100 + 41–60"]
    assert _chips(_filters(quality=[1, 5, 3])) == ["3 Quality bands"]
    among = _filters(phase=[5], quality=[5], cap=["mid"])
    assert _chips(among) == ["Phase 5", "Quality 81–100", "Mid cap"]


def test_the_menu_has_a_quality_section_after_the_phase_s() -> None:
    """QUALITY stands between PHASE and CAP SIZE, a checkbox for each band. The group is one of
    the menu's groups, so a change of another group keeps it, and Clear takes it with the rest."""
    bundle = BUNDLE.read_text(encoding="utf-8")
    groups = (
        "['designation', 'stance', 'phase', 'quality', 'cap', 'sector', 'industry',\n"
        "                       'watchlist']"
    )
    assert f"var FILTER_GROUPS = {groups};" in bundle
    menu = bundle[bundle.index("'PHASE'),") : bundle.index("'CAP SIZE'),")]
    for line in (
        "h('span', { className: 'fb-menu__h label' }, 'QUALITY'),",
        "QUALITY_BANDS.map(function (b) {",
        "return checkRow('q' + b.id, listOf(filters, 'quality').indexOf(b.id) !== -1,",
        "function () { toggleIn('quality', b.id); },",
        "h('span', null, b.word));",
    ):
        assert line in menu, line
    assert bundle.count("phase: [], quality: [], cap: [],") == 2  # the empty filters and Clear's
    assert "QUALITY_BANDS: QUALITY_BANDS," in bundle


def test_the_types_declare_the_group_and_its_bands() -> None:
    types = (BUNDLE.parent / "index.d.ts").read_text(encoding="utf-8")
    assert "  quality: QualityBand[];" in types
    assert "export type QualityBand = 1 | 2 | 3 | 4 | 5;" in types
    assert "export declare const QUALITY_BANDS: { id: QualityBand; word: string }[];" in types
