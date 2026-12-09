"""The portfolio's columns in the Screen's table (spec 2026-12-09 portfolio, 10.3 and 10.5).

ScreenTable's catalog gains the seven columns of a holding: Shares, Avg cost, Cost basis, Market
value, Gain, Gain % and Weight, each a figure, an em dash where the row has none. They are the
portfolio's alone: a catalog entry may carry a scope, and the table draws a scoped column, and
offers it in the Columns menu, only under the scope the view hands it. The portfolio keeps a
default of fourteen columns, which its menu's reset returns; the Screen's reset keeps "Reset to
the default nine". A holding whose company left the Screen has its Price cell in caution with the
date of its price in the hover, and the row under the pointer is marked, as the strip marks it
(10.4). Each a ``fairband:`` patch of the vendored bundle.

The bundle runs in node (``support.page``), and the tests read the tree ScreenTable draws; the
menu, closed in the harness, and the row's handlers, which JSON leaves out, are read in the
bundle's text. Price is a locked column, so every table here draws it last."""

from typing import Any

import pytest
from support.page import BUNDLE, NODE, classed, elements, node, text

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

HELD = {
    "ticker": "MSFT",
    "name": "Microsoft",
    "price": 476.88,
    "shares": 120,
    "cost": 302.4,
    "costBasis": 36288,
    "marketValue": 57225.6,
    "gainValue": 20937.6,
    "gain": 0.577,
    "weight": 0.135,
}
SEVEN = ["shares", "cost", "costBasis", "marketValue", "gainValue", "gain", "weight"]


def _table(row: dict[str, Any], scope: str | None = "portfolio") -> Any:
    props = {"rows": [row], "columns": ["ticker", *SEVEN]} | ({"scope": scope} if scope else {})
    return node("Fairband.ScreenTable", [props])


def _cells(row: dict[str, Any], scope: str | None = "portfolio") -> dict[str, str]:
    tree = _table(row, scope)
    heads = [e["props"]["data-key"] for e in elements(tree) if e.get("type") == "th"]
    cells = [e for e in elements(tree) if e.get("type") == "td"]
    return {key: text(cell) for key, cell in zip(heads, cells, strict=True)}


def _cell(row: dict[str, Any], key: str) -> dict[str, Any]:
    """The cell of the column ``key`` on the portfolio's table of ``row``."""
    tree = _table(row)
    heads = [e["props"]["data-key"] for e in elements(tree) if e.get("type") == "th"]
    cells = [e for e in elements(tree) if e.get("type") == "td"]
    return cells[heads.index(key)]


def test_the_seven_cells_on_a_holding() -> None:
    assert _cells(HELD) == {
        "ticker": "MSFT",
        "shares": "120",
        "cost": "$302.40",
        "costBasis": "$36,288",
        "marketValue": "$57,226",
        "gainValue": "+$20,938",
        "gain": "+57.7%",
        "weight": "13.5%",
        "price": "$476.88",
    }


def test_a_row_with_none_of_the_portfolio_s_fields_draws_an_em_dash_in_each() -> None:
    """A Screen row carries none of the seven: each cell is the em dash in ink-faint that a figure
    column draws for a row with no figure, and a figure set to null draws the same."""
    bare = {"ticker": "MSFT", "name": "Microsoft", "price": 476.88}
    assert _cells(bare) == {"ticker": "MSFT", **dict.fromkeys(SEVEN, "—"), "price": "$476.88"}
    nulls = bare | dict.fromkeys(SEVEN)
    assert _cells(nulls) == _cells(bare)
    for key in SEVEN:
        cell = _cell(nulls, key)
        assert cell["props"]["className"] == "fb-num figure", key
        assert [text(e) for e in classed(cell, "fb-screen__none")] == ["—"], key


def test_a_loss_reads_with_its_minus_sign_and_no_figure_reads_minus_zero() -> None:
    loss = _cells(HELD | {"gainValue": -1831.4, "gain": -0.199})
    assert (loss["gainValue"], loss["gain"]) == ("−$1,831", "−19.9%")
    flat = _cells(HELD | {"gainValue": -0.4, "gain": -0.0004})
    assert (flat["gainValue"], flat["gain"]) == ("$0", "0.0%")


def test_shares_keep_up_to_six_decimals() -> None:
    assert _cells(HELD | {"shares": 33.333333})["shares"] == "33.333333"
    assert _cells(HELD | {"shares": 1200})["shares"] == "1,200"
    assert _cells(HELD | {"shares": 0.5})["shares"] == "0.5"


def test_a_column_of_the_portfolio_is_drawn_under_its_scope_alone() -> None:
    """With no scope, the Screen's and a watchlist's, the seven are left out of the table as an
    unknown key is, and the Columns menu offers them under the portfolio's scope alone."""
    assert _cells(HELD, scope=None) == {"ticker": "MSFT", "price": "$476.88"}
    bundle = BUNDLE.read_text(encoding="utf-8")
    offered = "shown.concat(COLUMNS.filter(function (c) { return shown.indexOf(c) === -1; }))\n"
    menu = bundle[bundle.index(offered) + len(offered) :]
    assert menu.lstrip(" ").startswith(".filter(inScope)\n")
    assert menu.index(".filter(inScope)") < menu.index(".map(function (c) {")


def test_the_portfolio_s_default_is_fourteen_and_its_reset_says_so() -> None:
    assert node("Fairband.PORTFOLIO_COLUMNS", []) == [
        "ticker",
        "name",
        "shares",
        "cost",
        "price",
        "dayChange",
        "costBasis",
        "marketValue",
        "gainValue",
        "gain",
        "weight",
        "fairValue",
        "designation",
        "agentStance",
    ]
    bundle = BUNDLE.read_text(encoding="utf-8")
    assert "'Reset to the default fourteen'" in bundle
    assert ": 'Reset to the default nine')" in bundle


def test_a_price_off_the_screen_is_old() -> None:
    gone = {"ticker": "GONE", "price": 42.5, "priceDate": "2026-11-03", "offScreen": True}
    price = _cell(gone, "price")
    assert "fb-screen__old" in price["props"]["className"].split()
    assert price["props"]["title"] == "Price of 3 Nov 2026: the company is no longer on the Screen"
    held = _cell(HELD, "price")
    assert "fb-screen__old" not in held["props"]["className"].split()
    assert held["props"]["title"] is None


def test_a_pointed_row_is_marked() -> None:
    rows = [e for e in elements(_table(HELD | {"pointed": True})) if e.get("type") == "tr"]
    assert rows[-1]["props"]["className"].split() == ["is-pointed"]
    plain = [e for e in elements(_table(HELD)) if e.get("type") == "tr"]
    assert "is-pointed" not in plain[-1]["props"]["className"].split()
    bundle = BUNDLE.read_text(encoding="utf-8")
    assert "onMouseEnter: p.onPoint ? function () { p.onPoint(r); } : null," in bundle
    assert "onMouseLeave: p.onPoint ? function () { p.onPoint(null); } : null," in bundle


def test_a_pointed_row_is_painted_as_the_hover_and_an_open_row_keeps_its_mark() -> None:
    """The pointed row takes the hover's ground on the row, as the pointer's hover does, and its
    rule stands before the open row's, so an open row that is pointed keeps its colour and its
    accent line (10.4; the controller's ruling R10)."""
    css = (BUNDLE.parent / "bundle.css").read_text(encoding="utf-8")
    rule = ".fb-table tbody tr.is-pointed { background: var(--surface-hover); }"
    assert css.count(rule) == 1
    assert "tr.is-pointed td" not in css
    assert css.index(rule) < css.index(".fb-table tbody tr.is-selected")
