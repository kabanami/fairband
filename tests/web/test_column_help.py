"""The Screen's column help (the founder, 2026-12-08: "there needs to be tooltips when hoovering
over the columns that provide a simple human understandable description of what each column in the
screen means"; "assume some finance knowledge"; "as if Fairband is used by equity investors").

Every column of ScreenTable's catalog has one or two short sentences on what it holds, written for
an equity investor, in the bundle's ``COLUMN_HELP``. The column's head carries them as its title,
the browser's own hover, and the Columns menu's row for the column carries them too. The
Mechanical head, given the screen's note (spec 2026-11-19 7.5; ``tests/web/test_warning_mark.py``),
ends with the note. The table draws the Screen and each watchlist, so both read the same words. A
``fairband:`` patch of the vendored bundle.

The bundle runs in node (``support.page``), and the tests read the tree ScreenTable draws; the
menu, closed in the harness, is read in the bundle's text."""

from typing import Any

import pytest
from support.page import BUNDLE, NODE, elements, node

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

NOTE = (
    "Preliminary estimate only. To ask an agent for a reviewed valuation, open the company and"
    " click Request research."
)
# The sentences of the ten columns the Screen opens with, in the founder's register.
DEFAULT_HELP = {
    "ticker": "Ticker symbol.",
    "name": "Company name.",
    "phase": (
        "Stage in the corporate life cycle, from Start-up to Decline. It determines which"
        " valuation model applies."
    ),
    "quality": (
        "Quality rank among all ranked companies: 100 is best, and each segment is 20 points."
        " Equal parts: Returns, Stability, Cash conversion, Dilution and Safety."
    ),
    "band": ("The price range considered fairly valued: fair value ±10% at the default settings."),
    "mechanical": (
        "Model estimate of intrinsic value per share, computed from reported financials and"
        " consensus estimates. Its inputs are not reviewed."
    ),
    "reviewed": (
        "Intrinsic value per share after research: an agent or you reviewed the model's inputs"
        " and confirmed or adjusted them."
    ),
    "price": "Share price in US dollars. Live during the regular session, otherwise the last close.",
    "dayChange": "Price change from the previous close.",
    "designation": (
        "Price ÷ fair value. Below 1.00x the share trades at a discount to fair value, above it"
        " at a premium."
    ),
}
ROW: dict[str, Any] = {
    "ticker": "KTLE",
    "name": "Kettle Works",
    "phase": 5,
    "fairLow": 110.0,
    "fairHigh": 136.0,
    "fairValue": 123.45,
    "buyLevel": 100.0,
    "trimLevel": 160.0,
    "price": 131.2,
    "mechanical": 123.45,
    "reviewed": None,
}


def _help() -> dict[str, str]:
    table = node("Fairband.COLUMN_HELP", [])
    assert isinstance(table, dict)
    return table


def _heads(**props: Any) -> dict[str, Any]:
    """Each head's title by its column's key, ScreenTable drawing every column of the catalog
    under the portfolio's scope, where every column draws, the portfolio's seven too (spec
    2026-12-09 portfolio, 10.3)."""
    keys = node("Fairband.COLUMN_KEYS", [])
    given = {"rows": [ROW], "columns": keys, "scope": "portfolio", **props}
    tree = node("Fairband.ScreenTable", [given])
    heads = [e for e in elements(tree) if e.get("type") == "th"]
    assert [h["props"]["data-key"] for h in heads] == keys
    return {h["props"]["data-key"]: h["props"].get("title") for h in heads}


def test_every_column_has_its_sentences() -> None:
    """The table names every column of the catalog and no other key, in the catalog's order. Each
    text is one or two short sentences: it opens with a capital or a figure, ends with a full
    stop, holds no line break and no double space, and is at most 160 characters, so the
    browser's hover stays a few lines."""
    table = _help()
    assert list(table) == node("Fairband.COLUMN_KEYS", [])
    for key, words in table.items():
        assert isinstance(words, str) and words, key
        assert words[0].isupper() or words[0].isdigit(), key
        assert words.endswith("."), key
        assert "\n" not in words and "  " not in words, key
        assert len(words) <= 160, key
        assert words.count(". ") <= 1, key
    assert len(set(table.values())) == len(table)  # no two columns share their words


def test_the_default_columns_read_in_the_investor_s_register() -> None:
    """The ten columns the Screen opens with, word for word: terms an equity investor knows
    (intrinsic value, consensus estimates, a discount to fair value), and none of the code's."""
    table = _help()
    assert node("Fairband.DEFAULT_COLUMNS", []) == list(DEFAULT_HELP)
    assert {key: table[key] for key in DEFAULT_HELP} == DEFAULT_HELP


def test_each_head_carries_its_sentences() -> None:
    """Every head's title is its column's text. Given the screen's note, the Mechanical head's is
    its text, a space and the note; no other head changes."""
    table = _help()
    assert _heads() == table
    noted = _heads(mechanicalNote=NOTE)
    assert noted["mechanical"] == table["mechanical"] + " " + NOTE
    assert {k: v for k, v in noted.items() if k != "mechanical"} == {
        k: v for k, v in table.items() if k != "mechanical"
    }


def test_the_columns_menu_s_rows_carry_the_sentences() -> None:
    """The Columns menu lists all the catalog's columns by their heads' words, and each row's
    title is the column's text, so a reader who chooses among them reads what each holds."""
    bundle = BUNDLE.read_text(encoding="utf-8")
    menu = bundle[bundle.index("}, 'Columns ▾'),") : bundle.index("'Reset to the default ten'")]
    assert (
        "return h('label', { key: c.key, title: COLUMN_HELP[c.key],"
        " className: cx('fb-menu__row control', c.locked && 'is-locked') },"
    ) in menu
    assert "COLUMN_HELP: COLUMN_HELP," in bundle
