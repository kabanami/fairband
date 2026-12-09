"""The Portfolio view (spec 2026-12-09 portfolio, 10.1, 10.3, 10.5): the holdings drawn through
the Screen's table, their figures from each row's price, the page's sort and the view's address.
The helpers run in node (``support.page``) with portfolio.js loaded after app.js."""

from typing import Any

import pytest
from support.page import NODE, STATIC, node
from support.web import _static_file
from test_header import _trace

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

PORTFOLIO = STATIC / "portfolio.js"
# The worked example of 8.4 after its split, as GET /api/portfolio answers it.
BOOK = {
    "holdings": [
        {
            "ticker": "MSFT",
            "shares": 200,
            "cost": 168.96333333333334,
            "costBasis": 33792.666666666664,
            "price": 250,
            "priceDate": "2027-03-01",
            "dayChange": 1.25,
            "offScreen": False,
        }
    ],
    "totals": {"cash": 35098},
    "transactions": 4,
}
ROWS = [
    {"ticker": "MSFT", "name": "Microsoft", "price": 250.0, "dayChange": 1.25, "fairValue": 300.0}
]
# A holding whose company left the Screen: no row, the newest stored price and its date.
GONE = {
    "ticker": "GONE",
    "shares": 10,
    "cost": 50,
    "costBasis": 500,
    "price": 42.5,
    "priceDate": "2026-11-03",
    "dayChange": None,
    "offScreen": True,
}
# Four holdings' rows for the page's sort: CCC and DDD of equal weight, BBB with no price ÷ value,
# each designation word out of the order of its price ÷ value.
FOUR = [
    {
        "ticker": "AAA",
        "name": "Delta",
        "weight": 0.10,
        "priceToValue": 1.2,
        "designation": "above",
        "agentStance": "trim",
    },
    {
        "ticker": "BBB",
        "name": "Alpha",
        "weight": 0.40,
        "priceToValue": None,
        "designation": None,
        "agentStance": "buy",
    },
    {
        "ticker": "CCC",
        "name": "Charlie",
        "weight": 0.25,
        "priceToValue": 0.8,
        "designation": "well-below",
        "agentStance": "avoid",
    },
    {
        "ticker": "DDD",
        "name": "Bravo",
        "weight": 0.25,
        "priceToValue": 1.0,
        "designation": "near",
        "agentStance": "hold",
    },
]
# Five holdings' rows for the Watchlists column: the ids of the lists each is on, one on none
# (null), their tickers in an order that is neither the lists' nor their number's.
LISTS = [
    {"ticker": "AAA", "watchlists": [1]},
    {"ticker": "BBB", "watchlists": [1, 2]},
    {"ticker": "CCC", "watchlists": [2]},
    {"ticker": "DDD", "watchlists": []},
    {"ticker": "EEE", "watchlists": None},
]


def _function(script: str, name: str) -> str:
    """The text of the script's ``function <name>(``, to its closing brace."""
    start = script.index(f"  function {name}(")
    return script[start : script.index("\n  }\n", start)]


def _tickers(rows: list[dict[str, Any]]) -> list[str]:
    return [row["ticker"] for row in rows]


def test_a_holding_s_figures_follow_its_row_s_price() -> None:
    [row] = node("portfolio.rowsOf", [BOOK, ROWS], PORTFOLIO)
    assert (row["shares"], row["name"], row["fairValue"]) == (200, "Microsoft", 300.0)
    assert row["marketValue"] == 50000
    assert row["gainValue"] == pytest.approx(16207.3333, abs=1e-3)
    assert row["gain"] == pytest.approx(0.479611, abs=1e-6)
    assert row["weight"] == pytest.approx(50000 / 85098)
    [live] = node("portfolio.rowsOf", [BOOK, [ROWS[0] | {"price": 260.0}]], PORTFOLIO)
    assert (live["marketValue"], live["weight"]) == (52000, pytest.approx(52000 / 87098))


def test_a_holding_whose_row_has_no_price_takes_the_server_s() -> None:
    """A Screen row with no price gives way to the stored price and date the server answers for
    the holding (the plan's ruling 12); the row stays a Screen row, not one off the Screen. A row
    with a price keeps its own."""
    holding = BOOK["holdings"][0] | {"price": 240, "priceDate": "2027-02-26"}
    book = BOOK | {"holdings": [holding]}
    unpriced = {"ticker": "MSFT", "name": "Microsoft", "price": None}
    [row] = node("portfolio.rowsOf", [book, [unpriced]], PORTFOLIO)
    assert (row["price"], row["priceDate"], row["name"]) == (240, "2027-02-26", "Microsoft")
    assert row.get("offScreen") is not True
    assert row["marketValue"] == 48000
    [priced] = node("portfolio.rowsOf", [book, [unpriced | {"price": 250.0}]], PORTFOLIO)
    assert priced["price"] == 250


def test_a_holding_with_no_row_is_old_and_last() -> None:
    book = BOOK | {"holdings": [GONE, *BOOK["holdings"]]}
    rows = node("portfolio.rowsOf", [book, ROWS], PORTFOLIO)
    assert _tickers(rows) == ["GONE", "MSFT"]  # the book's order
    gone = rows[0]
    assert (gone["name"], gone["offScreen"]) == ("", True)
    assert (gone["price"], gone["priceDate"], gone["shares"]) == (42.5, "2026-11-03", 10)
    assert gone["marketValue"] == 425
    assert gone["gainValue"] == -75
    assert gone["gain"] == pytest.approx(-0.15)
    assert gone["weight"] == pytest.approx(425 / (425 + 50000 + 35098))
    # last under every sort, by ticker among two such
    other = gone | {"ticker": "AAAA", "weight": 0.9, "name": "Aaaa", "price": 1000.0}
    for column in ("ticker", "name", "price", "weight"):
        for direction in ("asc", "desc"):
            sort = {"column": column, "direction": direction}
            ordered = node("portfolio.order", [[gone, rows[1], other], sort], PORTFOLIO)
            assert _tickers(ordered) == ["MSFT", "AAAA", "GONE"], sort


@pytest.mark.parametrize(
    ("rows", "column", "direction", "expected"),
    [
        (FOUR, "weight", "desc", ["BBB", "CCC", "DDD", "AAA"]),  # equal figures by ticker
        (FOUR, "weight", "asc", ["AAA", "CCC", "DDD", "BBB"]),
        (FOUR, "name", "asc", ["BBB", "DDD", "CCC", "AAA"]),
        (FOUR, "designation", "asc", ["CCC", "DDD", "AAA", "BBB"]),  # by price ÷ value, none last
        (FOUR, "designation", "desc", ["AAA", "DDD", "CCC", "BBB"]),
        (FOUR, "agentStance", "asc", ["BBB", "DDD", "AAA", "CCC"]),  # buy, hold, trim, avoid
        (FOUR, "agentStance", "desc", ["CCC", "AAA", "DDD", "BBB"]),
        # the lists of ids as the server's sort_rows compares them, [] a figure, none last
        (LISTS, "watchlists", "asc", ["DDD", "AAA", "BBB", "CCC", "EEE"]),
        (LISTS, "watchlists", "desc", ["CCC", "BBB", "AAA", "DDD", "EEE"]),
    ],
)
def test_the_page_s_sort(
    rows: list[dict[str, Any]], column: str, direction: str, expected: list[str]
) -> None:
    sort = {"column": column, "direction": direction}
    assert _tickers(node("portfolio.order", [rows, sort], PORTFOLIO)) == expected


def test_held_waits_for_the_book_and_the_rows() -> None:
    sort = {"column": "weight", "direction": "desc"}
    assert node("portfolio.held", [ROWS, sort, None], PORTFOLIO) is None
    assert "if (!state.book || !rows) return null;" in _function(
        _static_file("portfolio.js"), "held"
    )


def test_the_table_turns_to_the_portfolio() -> None:
    """Under the portfolio the table takes its scope, its own columns and no FIND and no Filters
    (10.3); the portfolio's columns are kept under a key of their own, and its sort starts on
    Weight, largest first."""
    app = _static_file("app.js")
    render = _function(app, "render")
    for pin in (
        "scope: portfolio ? 'portfolio' : undefined,",
        "onQueryChange: portfolio ? undefined : setQuery,",
        "onFiltersChange: portfolio ? undefined : setFilters,",
    ):
        assert pin in render, pin
    assert "var PORTFOLIO_COLUMNS_KEY = 'fairband.portfolio.columns';" in app
    portfolio = app[app.index("    portfolio: {") :]
    portfolio = portfolio[: portfolio.index("},\n")]
    assert "sort: { column: 'weight', direction: 'desc' }" in portfolio


def test_the_view_s_address_names_its_tab() -> None:
    """#portfolio/transactions opens the Transactions tab and keeps its address; any other word
    after #portfolio opens Holdings and the address reads #portfolio, as the header's Portfolio
    does. The view reads the portfolio as it opens and as its tab turns; the header's Portfolio on
    the view it already shows changes nothing and reads nothing."""
    trace = _trace(
        [
            {"do": "hash", "hash": "#portfolio/transactions"},
            {"do": "hash", "hash": "#portfolio/zzz"},
            {"do": "show", "view": "portfolio"},
        ],
        extra=("portfolio.js",),
    )
    assert [t["hash"] for t in trace] == ["#portfolio/transactions", "#portfolio", "#portfolio"]
    assert {t["view"] for t in trace} == {"portfolio"}
    opened, turned, pressed = (t["reads"] for t in trace)
    assert "/api/portfolio" in opened and "/api/portfolio" in turned
    assert pressed == []


def test_the_seventh_view_s_panel_stands_above_the_screen_s() -> None:
    """The view's panel, its own height, stands between the watchlist page's and the Screen's;
    the one table draws the holdings on the Holdings tab alone."""
    page = _static_file("index.html")
    at = page.index('<section id="portfolio" hidden></section>')
    assert page.index('<section id="watchlists" hidden></section>') < at
    assert at < page.index('<section id="screen"></section>')
    assert "#portfolio { flex: none; padding: var(--space-2) var(--space-6); }" in page
    table_of = _function(_static_file("controls.js"), "tableOf")
    assert (
        "return tab === 'portfolio' && P.portfolioTab === 'holdings' ? 'portfolio' : null;"
        in table_of
    )
    assert table_of.count("'portfolio'") == 2
