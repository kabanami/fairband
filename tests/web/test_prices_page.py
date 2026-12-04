"""The page's own arithmetic at a live price (spec 2026-11-27 automatic refresh, 4.2 "What the page
computes" and 4.6 points 8 and 9): a row at a quote is the server's live row figure for figure,
its band word is the engine's comparison on the row's four edges, and a table sorted by a column
that follows the price takes the server's order. app.js runs in node (``tests/web/page.mjs``); the
server's side is ``fairband.web.rows`` and ``fairband.engine.designation``."""

from datetime import date
from typing import Any

import pytest
from support.page import NODE, elements, node, text
from support.web import _static_file

from fairband.engine.designation import designation_for
from fairband.schedule.prices import Quote
from fairband.web.rows import live_row, sort_rows

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

EDGES = [0.8, 0.9, 1.1, 1.35]
ROW = {
    "ticker": "ACME",
    "price": 48.0,
    "priceDate": "2026-11-24",
    "dayChange": 0.5,
    "fairValue": 60.0,
    "priceToValue": 0.8,
    "designation": "below",
    "edges": EDGES,
    "peReported": 24.0,
    "peForward": 12.0,
    "high52w": 50.0,
    "low52w": 40.0,
    "fromHigh52w": -0.04,
    "fromLow52w": 0.2,
    "marketCap": 9e9,
}
# Rows in no order of the ticker's or a figure's, as a sort by another column leaves them.
ROWS: list[dict[str, Any]] = [
    {"ticker": "CCC", "price": 30.0, "dayChange": None},
    {"ticker": "AAA", "price": 10.0, "dayChange": 1.0},
    {"ticker": "BBB", "price": 20.0, "dayChange": -1.0},
]


def _function(script: str, name: str) -> str:
    """The text of the script's ``function <name>(``, to its closing brace."""
    start = script.index(f"  function {name}(")
    return script[start : script.index("\n  }\n", start)]


@pytest.mark.parametrize(
    ("ratio", "word"),
    [
        (0.7999999999999999, "well-below"),
        (0.8, "below"),
        (0.9, "near"),
        (1.1, "near"),
        (1.1000000000000003, "above"),
        (1.35, "well-above"),
    ],
)
def test_the_band_is_the_engine_s_comparison(ratio: float, word: str) -> None:
    """The word follows the edges exactly, a hair either side of each (4.6 point 9)."""
    assert node("band", [ratio, EDGES]) == word
    assert designation_for(ratio, 1.0, (EDGES[0], EDGES[1], EDGES[2], EDGES[3]))[1] == word


def _same(page: dict[str, Any], server: dict[str, Any]) -> None:
    """The page's row is the server's: its edges the same list, each other figure the same to the
    last digits of a double (``pytest.approx`` takes no list inside a mapping)."""
    page, server = dict(page), dict(server)
    assert page.pop("edges") == server.pop("edges")
    assert page == pytest.approx(server)


def test_a_row_at_a_quote_is_the_server_s_live_row() -> None:
    """The price, its date, the day's change, price ÷ value with its word, the two P/Es and the
    price against its 52-week high and low (the founder, 2026-12-04), by the server's own
    arithmetic; every other figure stays the record's."""
    page = node("priced", [ROW, [45.0, -3.0], "2026-11-25"])
    _same(page, live_row(dict(ROW), Quote(45.0, -3.0), date(2026, 11, 25)))
    assert page["fromHigh52w"] == pytest.approx(-0.1)  # $45 on a high of $50
    assert page["fromLow52w"] == pytest.approx(0.125)  # and on a low of $40


def test_a_row_with_no_52_week_level_keeps_its_nothing() -> None:
    """A row with no close on file has no level to read the price against, on the page as on
    the server; a level of zero divides nothing."""
    for level in (None, 0.0):
        bare = ROW | {"high52w": level, "low52w": level, "fromHigh52w": None, "fromLow52w": None}
        page = node("priced", [bare, [45.0, -3.0], "2026-11-25"])
        _same(page, live_row(dict(bare), Quote(45.0, -3.0), date(2026, 11, 25)))
        assert (page["fromHigh52w"], page["fromLow52w"]) == (None, None)


def test_a_refused_row_takes_the_price_and_keeps_its_nothing() -> None:
    """A row with no value, no edges and no multiples takes the price and its day's change and
    keeps its nothing, as the server's live row does."""
    refused = ROW | {
        "fairValue": None,
        "priceToValue": None,
        "designation": None,
        "edges": None,
        "peReported": None,
        "peForward": None,
    }
    _same(
        node("priced", [refused, [45.0, -3.0], "2026-11-25"]),
        live_row(dict(refused), Quote(45.0, -3.0), date(2026, 11, 25)),
    )


@pytest.mark.parametrize("quote", [[0, 0], [-1.0, 0.5]])
def test_a_price_of_zero_or_less_changes_nothing(quote: list[float]) -> None:
    assert node("priced", [ROW, quote, "2026-11-25"]) == ROW


def test_a_row_with_no_price_stays_as_it_is() -> None:
    """A placeholder has no price to move its figures from."""
    unpriced = ROW | {"price": None}
    assert node("priced", [unpriced, [45.0, -3.0], "2026-11-25"]) == unpriced


def test_a_change_equal_to_the_price_gives_no_day_s_change() -> None:
    assert node("priced", [ROW, [45.0, 45.0], "2026-11-25"])["dayChange"] is None


def test_the_page_s_order_is_the_server_s() -> None:
    """A row with no figure last in either direction, equal figures in ticker order in either
    direction (4.6 point 8), as ``sort_rows`` orders rows read by ticker."""
    rows = [
        {"ticker": t, "dayChange": d} for t, d in [("B", 1.0), ("A", 1.0), ("C", None), ("D", -2.0)]
    ]
    for descending in (False, True):
        direction = "desc" if descending else "asc"
        page = node("liveOrder", [rows, {"column": "dayChange", "direction": direction}])
        server = sort_rows(sorted(rows, key=lambda r: r["ticker"]), "dayChange", descending, ())
        assert [r["ticker"] for r in page] == [r["ticker"] for r in server]


@pytest.mark.parametrize("descending", [False, True])
def test_price_vs_value_sorts_by_the_ratio(descending: bool) -> None:
    """The column Price vs value draws the band word's row and sorts by price ÷ value, as the
    server does (SORT_KEYS)."""
    rows = [
        {"ticker": "A", "priceToValue": 1.2, "designation": "above"},
        {"ticker": "B", "priceToValue": 0.7, "designation": "well-below"},
        {"ticker": "C", "priceToValue": None, "designation": None},
        {"ticker": "D", "priceToValue": 0.95, "designation": "near"},
    ]
    direction = "desc" if descending else "asc"
    page = node("liveOrder", [rows, {"column": "designation", "direction": direction}])
    server = sort_rows(rows, "priceToValue", descending, ())
    assert [r["ticker"] for r in page] == [r["ticker"] for r in server]


@pytest.mark.parametrize(
    "column",
    ["price", "dayChange", "designation", "peReported", "peForward", "fromHigh52w", "fromLow52w"],
)
def test_each_column_that_follows_the_price_is_ordered(column: str) -> None:
    key = "priceToValue" if column == "designation" else column
    rows = [{"ticker": t, key: v} for t, v in [("A", 3.0), ("B", 1.0), ("C", 2.0)]]
    page = node("liveOrder", [rows, {"column": column, "direction": "asc"}])
    assert [r["ticker"] for r in page] == ["B", "C", "A"]


def test_the_table_writes_each_distance_as_a_percentage() -> None:
    """The founder, 2026-12-04: From 52w high and From 52w low, the row's two fractions, each a
    percentage to one decimal with U+2212 for a minus, as the changes over the years are written;
    an em dash where the row has none. The two levels beside them stay in dollars."""
    columns = ["ticker", "price", "high52w", "low52w", "fromHigh52w", "fromLow52w"]

    def drawn(row: dict[str, Any]) -> tuple[list[str], list[str]]:
        props = {"rows": [{"name": "Acme Co"} | row], "chooser": False, "columns": columns}
        tree = node("Fairband.ScreenTable", [props])
        heads = [text(e) for e in elements(tree) if e.get("type") == "th"]
        cells = [text(e) for e in elements(tree) if e.get("type") == "td"]
        return heads[2:], cells[2:]

    heads, cells = drawn(ROW | {"fromHigh52w": -0.1, "fromLow52w": 0.125})
    assert heads == ["52w high", "52w low", "From 52w high", "From 52w low"]
    assert cells == ["$50.00", "$40.00", "−10.0%", "12.5%"]
    over = drawn(ROW | {"fromHigh52w": 0.0319, "fromLow52w": -0.085})[1]
    assert over[2:] == ["3.2%", "−8.5%"]  # a price past a level, on its other side
    bare = drawn(ROW | dict.fromkeys(["high52w", "low52w", "fromHigh52w", "fromLow52w"]))[1]
    assert bare == ["—", "—", "—", "—"]


@pytest.mark.parametrize("column", ["ticker", "mechanical", "marketCap", "agentStance"])
def test_another_column_keeps_the_order_as_it_came(column: str) -> None:
    assert node("liveOrder", [ROWS, {"column": column, "direction": "asc"}]) == ROWS


def test_the_screen_s_address_asks_for_the_live_figures() -> None:
    """The Screen's read and the watchlist page's own read carry ``live=1``, so a page that loads
    opens on the live figures and a server-side sort by one of them is right (4.2)."""
    path = _function(_static_file("app.js"), "screenPath")
    assert path.rstrip().endswith("'&live=1';")


def test_a_price_update_moves_no_count() -> None:
    """A price update marks the prices that moved and counts nothing: it reads no rows, compares
    no run's end and hands nothing to the status line's count (4.6 point 3)."""
    apply = _function(_static_file("app.js"), "applyPrices")
    for call in ("load(", "marks(", "onChanged("):
        assert call not in apply, call


def test_the_ask_carries_the_request_header() -> None:
    """The read can call the vendor, so it stands under the request header that guards the
    vendor reads, which a cross-site page cannot send (4.2; web/app.py); app.js's GET helper
    sends none, so prices.js makes its own."""
    ask = _function(_static_file("prices.js"), "ask")
    assert "fetch('/api/prices', { headers: { 'X-Fairband-Request': '1' } })" in ask
    assert "getJson(" not in ask


def test_the_page_loads_the_prices_script_after_the_header_s() -> None:
    html = _static_file("index.html")
    assert (
        '<script src="/static/controls.js"></script>\n<script src="/static/prices.js"></script>'
    ) in html
