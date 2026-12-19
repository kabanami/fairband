"""The Portfolio view (spec 2026-12-09 portfolio, 10.1 to 10.5, 11.2): the holdings drawn through
the Screen's table, their figures from each row's price, the page's sort and the view's address;
the head of six figures, the strip of the holdings and cash, the two tabs and the list of
transactions with Reverse. The helpers run in node (``support.page``) with portfolio.js loaded
after app.js."""

import re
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


# The list's lines as GET /api/portfolio/transactions answers them (11.2): the worked example's
# buy and sale, its opening of cash, a dividend reversed on 2 Mar 2027 and the 2-for-1 split.
BUY = {
    "id": 3,
    "kind": "buy",
    "date": "2027-01-15",
    "ticker": "MSFT",
    "shares": 30,
    "price": 480,
    "fee": 1,
    "amount": None,
    "note": None,
    "cash": -14401,
    "realised": None,
    "reversedOn": None,
}
SALE = BUY | {
    "id": 4,
    "kind": "sell",
    "date": "2027-02-10",
    "shares": 50,
    "price": 500,
    "cash": 24999,
    "realised": 8102.666666666667,
    "note": "trim",
}
OPENING_CASH = BUY | {
    "id": 1,
    "kind": "opening",
    "date": "2026-12-09",
    "ticker": None,
    "shares": None,
    "price": None,
    "fee": None,
    "amount": 24500,
    "cash": 24500,
}
REVERSED = OPENING_CASH | {
    "id": 5,
    "kind": "dividend",
    "date": "2027-02-20",
    "ticker": "MSFT",
    "amount": 99.6,
    "cash": 99.6,
    "reversedOn": "2027-03-02",
}
SPLIT_LINE = {
    "kind": "split",
    "date": "2027-03-01",
    "ticker": "MSFT",
    "words": "2-for-1 split",
    "before": 100,
    "after": 200,
}


def _function(script: str, name: str) -> str:
    """The text of the script's ``function <name>(``, to its closing brace."""
    start = script.index(f"  function {name}(")
    return script[start : script.index("\n  }\n", start)]


def _tickers(rows: list[dict[str, Any]]) -> list[str]:
    return [row["ticker"] for row in rows]


def _held(ticker: str, value: float, gain: float) -> dict[str, Any]:
    """A holding's row as rowsOf gives it, of market value ``value`` at a gain of ``gain``."""
    basis = value - gain
    return {
        "ticker": ticker,
        "shares": 10,
        "price": value / 10,
        "marketValue": value,
        "costBasis": basis,
        "gainValue": gain,
        "gain": gain / basis,
    }


def _strip(rows: list[dict[str, Any]], cash: float) -> list[dict[str, Any]]:
    """The strip's parts of ``rows`` with ``cash``, through the page's own totals."""
    totals = node("portfolio.totals", [rows, cash], PORTFOLIO)
    return list(node("portfolio.parts", [rows, totals], PORTFOLIO))


def _rules(page: str) -> list[tuple[str, str]]:
    """Each CSS rule of the page's style, its selector and its body, comments left out."""
    style = page[page.index("<style>") + len("<style>") : page.index("</style>")]
    style = re.sub(r"/\*.*?\*/", "", style, flags=re.DOTALL)
    return [(m[1].strip(), m[2]) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", style)]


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
        "onFiltersChange: portfolio ? undefined : chooseFilters,",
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


def test_the_head_holds_the_worked_example() -> None:
    rows = node("portfolio.rowsOf", [BOOK, ROWS], PORTFOLIO)
    totals = node("portfolio.totals", [rows, 35098], PORTFOLIO)
    facts = node("portfolio.facts", [totals], PORTFOLIO)
    assert [f[:3] for f in facts] == [
        ["Total value", "$85,098", None],
        ["Holdings", "$50,000", "58.8%"],
        ["Cash", "$35,098", "41.2%"],
        ["Day", "+$617", "+0.73%"],
        ["Cost basis", "$33,793", None],
        ["Gain", "+$16,207", "+48.0%"],
    ]
    assert facts[3][3] == "up" and facts[5][3] is None


def test_a_day_change_of_minus_100_or_below_adds_nothing_to_the_day() -> None:
    """At −100 the previous close, price ÷ (1 + change ÷ 100), divides by zero: such a row adds
    nothing to the day, as a row with no day change adds nothing (the controller's ruling R9)."""
    for change in (-100, -150, None):
        rows = node("portfolio.rowsOf", [BOOK, [ROWS[0] | {"dayChange": change}]], PORTFOLIO)
        totals = node("portfolio.totals", [rows, 35098], PORTFOLIO)
        assert (totals["dayValue"], totals["day"]) == (0, 0), change
        day = node("portfolio.facts", [totals], PORTFOLIO)[3]
        assert day == ["Day", "$0", "0.00%", "flat"], change
    rows = node("portfolio.rowsOf", [BOOK, [ROWS[0] | {"dayChange": -2.5}]], PORTFOLIO)
    totals = node("portfolio.totals", [rows, 35098], PORTFOLIO)
    assert totals["dayValue"] == pytest.approx(200 * (250 - 250 / 0.975))
    day = node("portfolio.facts", [totals], PORTFOLIO)[3]
    assert day == ["Day", "−$1,282", "−1.48%", "down"]


def test_a_live_price_moves_the_rows_the_head_and_the_strip_in_one_view() -> None:
    sort = {"column": "weight", "direction": "desc"}
    seen = {}
    for price in (250.0, 260.0):
        view = node("portfolio.view", [BOOK, [ROWS[0] | {"price": price}], sort, None], PORTFOLIO)
        [row] = view["rows"]
        msft = view["parts"][0]
        assert msft["id"] == "MSFT"
        seen[price] = (
            row["marketValue"],
            row["weight"],
            view["totals"]["totalValue"],
            msft["share"],
        )
    assert seen[250.0] == (50000, pytest.approx(50000 / 85098), 85098, pytest.approx(50000 / 85098))
    assert seen[260.0] == (52000, pytest.approx(52000 / 87098), 87098, pytest.approx(52000 / 87098))


def test_the_strip_s_labels_and_its_two_colours() -> None:
    rows = [
        _held("MSFT", 13500, 5000),
        _held("NVDA", 4000, 1000),
        _held("TINY", 2000, 500),
        _held("EVEN", 20000, 0),
        _held("LOSS", 10000, -2500),
    ]
    parts = _strip(rows, 50500)  # a total value of 100,000
    assert [p["id"] for p in parts] == ["EVEN", "MSFT", "LOSS", "NVDA", "TINY", "cash"]
    by = {p["id"]: p for p in parts}
    assert by["MSFT"]["words"] == ["MSFT", "13.5%"]
    assert by["NVDA"]["words"] == ["NVDA"]
    assert by["TINY"]["words"] == []
    assert by["MSFT"]["share"] == pytest.approx(0.135)
    classes = {p["id"]: p["className"].split() for p in parts}
    assert classes["EVEN"] == ["app-pf-seg"]  # a gain of 0 is not a loss
    assert classes["LOSS"] == ["app-pf-seg", "app-pf-seg--loss"]
    assert classes["TINY"] == ["app-pf-seg", "app-pf-seg--bare"]
    assert classes["cash"] == ["app-pf-seg", "app-pf-seg--cash"]
    assert by["cash"]["words"] == ["Cash", "50.5%"]
    assert by["MSFT"]["title"] == "MSFT: $13,500, 13.5% of the portfolio, gain +58.8%"
    assert by["LOSS"]["title"] == "LOSS: $10,000, 10.0% of the portfolio, gain −20.0%"
    assert by["cash"]["title"] == "Cash: $50,500, 50.5% of the portfolio"


def test_the_strip_with_no_cash_fills_by_the_holdings() -> None:
    rows = [_held("AAA", 30000, 100), _held("BBB", 10000, 100)]
    for cash in (0, -100):
        parts = _strip(rows, cash)
        assert [p["id"] for p in parts] == ["AAA", "BBB"], cash
        assert [p["share"] for p in parts] == [pytest.approx(0.75), pytest.approx(0.25)], cash
        assert sum(p["share"] for p in parts) == pytest.approx(1)
        # a part's share is of the holdings, and its hover says so (the final review's M-2)
        assert [p["title"] for p in parts] == [
            "AAA: $30,000, 75.0% of the holdings, gain +0.3%",
            "BBB: $10,000, 25.0% of the holdings, gain +1.0%",
        ], cash
    # with cash above zero, of the portfolio, as before
    assert _strip(rows, 10000)[0]["title"] == "AAA: $30,000, 60.0% of the portfolio, gain +0.3%"
    strip = _function(_static_file("portfolio.js"), "strip")
    assert "'The portfolio by holding, cash included'" in strip
    assert "'The portfolio by holding, as shares of the holdings'" in strip


def test_sixty_holdings_fill_the_line() -> None:
    rows = [_held(f"T{n:02d}", 1000, 10) for n in range(60)]
    parts = _strip(rows, 1000)
    assert len(parts) == 61 and parts[-1]["id"] == "cash"
    assert sum(p["share"] for p in parts) == pytest.approx(1)
    for part in parts[:60]:
        assert "app-pf-seg--bare" in part["className"].split() and part["words"] == []
    [seg] = [
        body for selector, body in _rules(_static_file("index.html")) if selector == ".app-pf-seg"
    ]
    assert "min-width: 0;" in seg


def test_the_head_and_the_strip_with_cash_far_below_zero() -> None:
    book = BOOK | {"totals": {"cash": -60000}}
    [row] = node("portfolio.rowsOf", [book, ROWS], PORTFOLIO)
    assert row["weight"] is None
    totals = node("portfolio.totals", [[row], -60000], PORTFOLIO)
    facts = node("portfolio.facts", [totals], PORTFOLIO)
    assert facts[0][:3] == ["Total value", "−$10,000", None]
    assert facts[1][:3] == ["Holdings", "$50,000", None]
    assert facts[2][:3] == ["Cash", "−$60,000", None]
    [part] = node("portfolio.parts", [[row], totals], PORTFOLIO)
    assert (part["id"], part["share"]) == ("MSFT", 1)


def test_the_head_with_no_transaction_is_one_sentence() -> None:
    """With no transaction in force the head is the one sentence and the button, which opens the
    form on Opening positions (10.2); else the button opens it on Buy (the controller's ruling
    R4)."""
    head = _function(_static_file("portfolio.js"), "head")
    for pin in (
        "book.transactions === 0",
        "'No transaction yet. Record your opening positions to start.'",
        "'Record a transaction'",
        "if (P.portfolioForm) P.portfolioForm.open(book.transactions === 0 ? 'opening' : 'buy');",
    ):
        assert pin in head, pin


def test_the_list_s_cells() -> None:
    def cells(line: dict[str, Any]) -> list[str]:
        return list(node("portfolio.cells", [line], PORTFOLIO))

    assert cells(BUY) == [
        "15 Jan 2027",
        "Buy",
        "MSFT",
        "30",
        "$480.00",
        "$1.00",
        "−$14,401.00",
        "—",
        "",
        "Reverse",
    ]
    assert cells(SALE)[1] == "Sell"
    assert cells(SALE)[6:9] == ["+$24,999.00", "+$8,102.67", "trim"]
    assert cells(OPENING_CASH) == [
        "9 Dec 2026",
        "Opening",
        "—",
        "—",
        "—",
        "—",
        "+$24,500.00",
        "—",
        "",
        "Reverse",
    ]
    assert cells(REVERSED)[1] == "Dividend"
    assert cells(REVERSED)[6:] == ["+$99.60", "—", "", "reversed 2 Mar 2027"]
    assert cells(SPLIT_LINE) == [
        "1 Mar 2027",
        "",
        "MSFT",
        "2-for-1 split: 100 shares become 200",
    ]
    # an entered figure keeps its cents and up to four decimals, grouped
    priced = BUY | {"shares": 2.5, "price": 1480, "fee": 0.125, "cash": -3700.125}
    assert cells(priced)[3:7] == ["2.5", "$1,480.00", "$0.125", "−$3,700.13"]
    assert cells(BUY | {"price": 151.2345})[4] == "$151.2345"


def test_the_tabs_and_the_reverse_dialog() -> None:
    script = _static_file("portfolio.js")
    assert "role: 'tablist', 'aria-label': 'Portfolio'" in script
    assert "'Record this transaction'" not in script  # the form's (portfolio_form.js)
    assert "'Reverse this transaction'" in script
    assert (
        "note: 'The transaction stays in the list, marked reversed, and leaves every figure.'"
        in script
    )
    dialog = _function(script, "dialog")
    keys = dialog[dialog.index("onKeyDown: function (event) {") :]
    assert keys.index("event.preventDefault();") < keys.index("}")
    reverse = _function(script, "reverse")
    for pin in (
        "'/api/portfolio/transactions/' + made.line.id + '/reversal', { key: made.key }",
        "P.refusal('Not reversed', r)",
        "keep(",
        "load();",
    ):
        assert pin in reverse, pin
    assert "keep: keep" in script


def test_no_new_rule_moves() -> None:
    rules = [(s, b) for s, b in _rules(_static_file("index.html")) if "app-pf" in s]
    assert len(rules) >= 20
    for selector, body in rules:
        assert "transition" not in body and "animation" not in body, selector


def test_the_view_clears_the_pointed_holding_as_it_shows() -> None:
    """A row that left the table under the pointer, a ticker's link followed, gives no leave: the
    view points none as it shows again, so no row stays marked and no part dimmed (10.4)."""
    script = _static_file("portfolio.js")
    shows = script[script.index("P.onShow.portfolio = function () {") :]
    shows = shows[: shows.index("};")]
    assert shows.index("P.point(null);") < shows.index("draw();")


def test_the_head_follows_every_draw() -> None:
    script = _static_file("portfolio.js")
    chained = script[script.index("var before = P.onRender;") :]
    assert chained.index("if (before) before();") < chained.index("draw();")
