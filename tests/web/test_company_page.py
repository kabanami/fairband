"""The company page's view (the company page's design, 7): its address, the head it draws on
every tab, the tabs' row with the data date, and the helpers and formatters the tabs' blocks are
built from (14.1). The page's own script, company.js, runs in node after the bundle and app.js
(``support.page``), and the tests read the trees its builders return; controls.js, which the
harness does not load, and the reads around the builders are read as text.

The company is ``page_answers``' LFOX: valued at $196.50 against a price of $182.40, a wide moat,
listed on NYSE, its quote's change +$2.15 (+1.1928%)."""

import json
import re
import subprocess
from typing import Any

import pytest
from support import page_answers as answers
from support.page import NODE, STATIC, classed, elements, node, text
from support.web import _static_file

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

COMPANY = STATIC / "company.js"
QUOTE = answers.OVERVIEW["quote"]


def _page(helper: str, *args: Any) -> Any:
    """What ``companyPage.<helper>`` returns on ``args``, company.js loaded after app.js."""
    return node("companyPage." + helper, list(args), COMPANY)


def _head(detail: dict[str, Any], quote: dict[str, Any] | None = QUOTE) -> Any:
    return _page("head", detail, quote)


def _function(script: str, name: str) -> str:
    """The text of the script's ``function <name>(``, to its closing brace."""
    start = script.index(f"  function {name}(")
    return script[start : script.index("\n  }\n", start)]


def _in_order(within: str, *parts: str) -> None:
    """Each part is in ``within``, each after the one before it."""
    at = [within.index(part) for part in parts]
    assert at == sorted(at), parts


def _drawn_in_order(tree: Any, *parts: dict[str, Any]) -> None:
    """Each of ``parts``, elements of ``tree``, comes after the one before it."""
    at = [[id(e) for e in elements(tree)].index(id(part)) for part in parts]
    assert at == sorted(at)


def _texts_in_order(tree: Any, *words: str) -> None:
    """Each of ``words`` is the text of an element of ``tree``, each after the one before it."""
    found = [text(e) for e in elements(tree)]
    at = [found.index(word) for word in words]
    assert at == sorted(at), words


def _classes(tree: Any) -> list[str]:
    """The class names of every element of ``tree``, in order."""
    return [str(e["props"].get("className") or "") for e in elements(tree)]


def _badges(tree: Any) -> list[dict[str, Any]]:
    """The bundle's PhaseBadge elements of a helper's tree, which the harness leaves undrawn,
    their props as given (``page.mjs`` draws a bundle component only for a ``Fairband.``
    helper)."""
    return [e for e in elements(tree) if "phase" in e["props"]]


def _button(tree: Any, words: str) -> dict[str, Any]:
    """The one bundle Button of ``tree`` whose text is ``words``, undrawn as ``_badges``'."""
    [button] = [e for e in elements(tree) if e["props"].get("children") == [words]]
    return button


def _rule(selector: str) -> str:
    """The declarations of the page's one rule whose line opens with ``selector``, on one line."""
    css = _static_file("index.html")
    ends = [m.end() for m in re.finditer(r"(?m)^[ \t]*" + re.escape(selector), css)]
    assert len(ends) == 1, selector
    return " ".join(css[ends[0] : css.index("}", ends[0])].split())


# ------------------------------------------------------------------------------------ the head


def test_the_head_s_parts() -> None:
    """Left: the logo on the drawer's tile at 40px, the name, the ticker, the phase badge, the
    moat stamp, the moat's control (the file's class has no chip), and one caption, the exchange,
    the sector and the industry. Right: the latest snapshot's price in figure-lg and the day of its
    close."""
    tree = _head(answers.DETAIL)
    [logo] = classed(tree, "app-company__logo")
    assert logo["type"] == "img"
    assert logo["props"]["src"] == answers.DETAIL["logo"]
    assert "app-logo" in logo["props"]["className"].split()
    [name] = classed(tree, "app-company__name")
    assert text(name) == "Lanternfield Optics Ltd"
    [ticker] = classed(tree, "ticker")
    assert text(ticker) == "LFOX"
    [badge] = _badges(tree)
    assert (badge["props"]["phase"], badge["props"]["size"]) == (4, "sm")
    [stamp] = classed(tree, "app-moat")
    [control] = [e for e in elements(tree) if e["props"].get("className") == "app-moat-open"]
    assert control["props"]["children"] == ["Change ▾"]
    assert node("moatChip", [answers.DETAIL]) is None
    _drawn_in_order(tree, logo, name, ticker, badge, stamp, control)
    [line] = classed(tree, "app-company__sub")
    assert text(line) == "NYSE · Technology · Semiconductors"
    [price] = classed(tree, "figure-lg")
    assert text(price) == "$182.40"
    [close] = classed(tree, "app-company__at")
    assert text(close) == "close 16 Nov 2026"


def test_the_head_of_a_company_with_less_on_file() -> None:
    """No universe row: no name and no caption line. No logo, no phase, no price date: none of
    them is drawn; a missing price is a dash."""
    bare = answers.detail(company=None, logo=None, phase=None)
    bare["result"] |= {"price": None, "price_date": None}
    bare["result"]["phase"] |= {"phase": None}
    tree = _head(bare)
    assert classed(tree, "app-company__name") == []
    assert classed(tree, "app-company__sub") == []
    assert classed(tree, "app-company__logo") == []
    assert _badges(tree) == []
    assert classed(tree, "app-company__at") == []
    [price] = classed(tree, "figure-lg")
    assert text(price) == "—"
    [ticker] = classed(tree, "ticker")
    assert text(ticker) == "LFOX"


def test_the_head_names_the_company_s_other_tickers() -> None:
    """Spec 2026-12-02 share classes, 5.10: under the caption line, one more in the head's small
    type and muted ink, "Also listed as" and each of the detail's ``otherTickers``, the company's
    other tickers on the Screen, the main ticker first, a link to its page in the links' accent;
    nothing where the list is empty. The drawer draws none."""
    detail = answers.detail(mainTicker="LFOX", otherTickers=["LFOX", "LFOX.C"])
    detail["result"] |= {"symbol": "LFOX.B"}
    tree = _head(detail)
    [also] = classed(tree, "app-company__also")
    assert (also["type"], also["props"]["className"]) == ("p", "caption app-company__also")
    assert text(also) == "Also listed as LFOX, LFOX.C"
    links = [e for e in elements(also) if e["type"] == "a"]
    assert [(e["props"]["href"], e["props"]["className"], text(e)) for e in links] == [
        ("#company/LFOX", "app-link", "LFOX"),
        ("#company/LFOX.C", "app-link", "LFOX.C"),
    ]
    [names] = classed(tree, "app-company__names")
    [line] = classed(tree, "app-company__sub")
    _drawn_in_order(names, line, also)
    assert _rule(".app-company__also {") == "margin: 0; color: var(--ink-muted);"
    alone = _head(answers.detail(mainTicker="LFOX", otherTickers=[]))
    assert classed(alone, "app-company__also") == []
    assert "Also listed as" not in json.dumps(alone)
    drawer = node("sections", [detail])
    assert "Also listed as" not in json.dumps(drawer)


def test_the_head_s_badge_draws_the_shown_phase() -> None:
    """Spec 2026-11-23 refresh experience, 4.4: the badge draws the detail's ``phase``, the phase
    the screen's row shows, a review's where the review has a value, not its result's, the
    classifier's: Mature Stable over a result of Mature Growth is badge 5; none is no badge."""
    assert answers.DETAIL["result"]["phase"]["phase"] == "Mature Growth"
    [badge] = _badges(_head(answers.detail(phase="Mature Stable")))
    assert (badge["props"]["phase"], badge["props"]["size"]) == (5, "sm")
    assert _badges(_head(answers.detail(phase=None))) == []


def test_the_moat_stamp_s_three_words_and_none() -> None:
    """An outlined label, in the words of the Words table; ``MOAT NOT SET`` without a row in the
    moat table (tests/web/test_moat_control.py)."""
    for moat, words in (("Wide", "WIDE MOAT"), ("Narrow", "NARROW MOAT"), ("None", "NO MOAT")):
        stamp = node("moatStamp", [{"moat": moat}])
        assert stamp["type"] == "span"
        assert stamp["props"]["className"] == "label app-moat"
        assert text(stamp) == words
    for unset in ({"moat": None}, {}):
        stamp = node("moatStamp", [unset])
        assert stamp["props"]["className"] == "label app-moat app-moat--unset"
        assert text(stamp) == "MOAT NOT SET"


def test_the_head_stamps_the_moat_in_force_on_a_refused_row_too() -> None:
    """The detail's moat is the class of the company's row of the moat table (the server's
    rule): the agent's on the reviewed row, and a refused row's too; a company with no row is
    stamped as not set."""
    [stamp] = classed(_head(answers.reviewed_detail()), "app-moat")
    assert text(stamp) == "NARROW MOAT"
    [stamp] = classed(_head(answers.refused_detail()), "app-moat")
    assert text(stamp) == "WIDE MOAT"
    [stamp] = classed(_head(answers.unset_detail()), "app-moat")
    assert text(stamp) == "MOAT NOT SET"


def test_the_moat_stamp_is_outlined_in_ink_muted_with_no_fill() -> None:
    rule = _rule(".app-moat {")
    assert "color: var(--ink-muted);" in rule
    assert "background: none;" in rule
    assert "border: 1px solid currentColor;" in rule
    assert "--phase" not in rule


def test_the_change_carries_its_sign_and_no_colour_class() -> None:
    """The stored quote's day's change and its percent, with no live price, each with its sign,
    the percent to two decimals; one class whichever way the price moved, in the text's own
    colour. The rule leaves the Day column's colour classes, which a live change takes (spec
    2026-11-27 automatic refresh, 4.6 point 13; tests/web/test_company_load.py), their own."""
    [up] = classed(_head(answers.DETAIL), "app-company__change")
    assert text(up) == "+$2.15 (+1.19%)"
    down = QUOTE | {"change": -1.4, "changePercent": -0.7616}
    [fell] = classed(_head(answers.DETAIL, down), "app-company__change")
    assert text(fell) == "−$1.40 (−0.76%)"
    assert up["props"]["className"] == fell["props"]["className"] == "figure app-company__change"
    rule = ".app-company__change:not(.fb-day--up):not(.fb-day--down):not(.fb-day--flat) {"
    assert _rule(rule) == "color: var(--ink-muted);"
    for name in _classes(_head(answers.DETAIL)) + _classes(_head(answers.DETAIL, down)):
        assert not re.search(r"up|down|positive|negative|gain|loss|green|red", name), name


def test_no_change_where_the_quote_is_not_the_snapshot_s_price() -> None:
    """The change is the quote's, so it is drawn only beside the price it is the change of: none
    where the quote's price is another, without a quote, without the change, and before a tab's
    answer is in."""
    for quote in (
        QUOTE | {"price": 180.25},
        QUOTE | {"price": None},
        QUOTE | {"change": None},
        QUOTE | {"changePercent": None},
        {"price": None, "change": None, "changePercent": None, "day": None},
        None,
    ):
        assert classed(_head(answers.DETAIL, quote), "app-company__change") == []
    unpriced = answers.detail()
    unpriced["result"] |= {"price": None}
    assert classed(_head(unpriced, QUOTE | {"price": None}), "app-company__change") == []


def test_the_head_s_controls() -> None:
    """At the right of the head, after the quote: Notes (``test_notes_control.py``), Watchlists ▾,
    then Request research as the drawer draws it, with the open item's line."""
    item = {
        "id": 5,
        "state": "pending",
        "mode": "full report",
        "claimedBy": None,
        "createdAt": "2026-11-16T09:59:00+00:00",
        "launch": None,
    }
    detail = answers.detail(item=item, launchReady=True)
    tree = _head(detail)
    [actions] = classed(tree, "app-company__actions")
    notes, watch, request = actions["props"]["children"]
    assert notes is _button(actions, "Notes 2")
    assert watch is _button(actions, "Watchlists ▾")
    # in the look of Request research's button: the default variant and size
    assert "variant" not in watch["props"] and "size" not in watch["props"]
    # the harness loads no rows and no lists: the control waits for them, disabled
    assert watch["props"]["disabled"] is True
    ask = node("asking", [answers.SYMBOL])
    assert request == node("requestResearch", [ask, item, None, None, True])
    assert _button(request, "Request research")["props"]["disabled"] is True  # an item is open
    assert "Requested · pending" in text(request)
    [quote] = classed(tree, "app-company__quote")
    _drawn_in_order(tree, quote, notes, watch, request)


def test_a_listed_only_head_draws_no_class_and_no_request() -> None:
    """Spec 2026-12-30 listed-only companies, 5.8: the head of a listed-only company keeps the
    logo, the name, the ticker, the caption line, the price, Notes and the watchlists control. It
    draws no phase badge, no moat stamp, no chip of a class, no control of the class and no
    Request research, by the company's flag alone: also where the detail carried an agent's class
    and an open item. A refused company that is not listed only, and a ticker with no universe
    row, keep the stamp, the control and Request research."""
    item = {"id": 5, "state": "pending", "mode": "full report", "claimedBy": None, "launch": None}
    held = answers.listed_only_detail() | {"moat": "Narrow", "moatClass": answers.MOAT_AGENT}
    for detail in (answers.listed_only_detail(), held | {"item": item}):
        tree = _head(detail)
        [name] = classed(tree, "app-company__name")
        assert text(name) == "Lanternfield Optics Ltd"
        [ticker] = classed(tree, "ticker")
        assert text(ticker) == "LFOX"
        [line] = classed(tree, "app-company__sub")
        assert text(line) == "NYSE · Technology · Semiconductors"
        assert len(classed(tree, "app-company__logo")) == 1
        [price] = classed(tree, "figure-lg")
        assert text(price) == "$182.40"
        assert _badges(tree) == []
        assert classed(tree, "app-moat") == [] and classed(tree, "app-moat-open") == []
        assert [e for e in elements(tree) if "principal" in e["props"]] == []
        [actions] = classed(tree, "app-company__actions")
        assert [kid for kid in actions["props"]["children"] if kid is not None] == [
            _button(actions, "Notes 2"),
            _button(actions, "Watchlists ▾"),
        ]
        said = json.dumps(tree, ensure_ascii=False)
        for gone in ("MOAT", "Set ▾", "Change ▾", "Request research", "Requested"):
            assert gone not in said, gone
    for kept in (answers.refused_detail(), answers.detail(company=None)):
        tree = _head(kept)
        assert len(classed(tree, "app-moat")) == 1 and len(classed(tree, "app-moat-open")) == 1
        [actions] = classed(tree, "app-company__actions")
        assert "Request research" in json.dumps(actions, ensure_ascii=False)


def test_the_watchlists_button_opens_the_screen_s_popup_under_itself() -> None:
    """The popup the screen's mark opens, for this company, under the button: ``watch`` takes
    the element to open it under, else the mark a click landed on. The button hands it the row
    ``watchRow`` gives from the screen's rows and the lists, and is disabled without one."""
    head = _function(_static_file("company.js"), "head")
    _in_order(
        head,
        "var row = watchRow(r.symbol, P.rows(), P.watchlists());",
        "disabled: !row,",
        "onClick: function (event) { P.watch(row, event.currentTarget); }",
    )
    watch = _function(_static_file("app.js"), "watch")
    assert watch.startswith("  function watch(row, mark) {")
    assert "var anchor = mark || pressedMark;" in watch


LISTS = [{"id": 1, "name": "Optics", "symbols": [{"symbol": "LFOX"}]}]
ROWS = [
    {"ticker": "AAPL", "watchlists": []},
    {"ticker": "LFOX", "watchlists": [1, 4], "watched": True, "price": 182.4},
]


def test_the_popup_opens_only_on_the_company_s_true_memberships() -> None:
    """A box ticked or a list added writes the company's whole set of lists, so the popup never
    opens on a guess: on the screen's row of the company, which carries the lists it is on, where
    the rows hold it, whether or not the lists are in; on the company alone where only the lists
    are in, which the popup then reads its memberships from; on nothing, and the control
    disabled, while neither has landed or where both failed."""
    row = {"ticker": "LFOX", "watchlists": [1, 4]}
    assert _page("watchRow", "LFOX", None, None) is None
    assert _page("watchRow", "LFOX", ROWS[:1], None) is None
    assert _page("watchRow", "LFOX", None, LISTS) == {"ticker": "LFOX"}
    assert _page("watchRow", "LFOX", ROWS[:1], LISTS) == {"ticker": "LFOX"}
    assert _page("watchRow", "LFOX", ROWS, None) == row
    assert _page("watchRow", "LFOX", ROWS, LISTS) == row
    assert _page("watchRow", "LFOX", [], []) == {"ticker": "LFOX"}


def test_the_page_draws_again_as_the_rows_and_the_lists_land() -> None:
    """The screen draws as its rows and the lists land, and the page draws again after each of
    its draws while the page shows, so the watchlists control comes alive; the Watchlists view's
    own redraw, set before, still runs."""
    script = _static_file("company.js")
    _in_order(
        script,
        "var before = P.onRender;",
        "P.onRender = function () {",
        "if (before) before();",
        "if (!mount.hidden && P.company) render();",
    )
    html = _static_file("index.html")
    scripts = re.findall(r'<script src="/static/([\w.]+)"></script>', html)
    assert scripts.index("watchlists.js") < scripts.index("company.js")


def test_the_menus_of_the_head_open_inside_the_page() -> None:
    """Request research's menu opens from its button's right edge, the button standing at the
    page's right; its error and the open item's line take a line of their own under the
    buttons, as wide as the buttons and asking for no width of their own (B-329): a long line
    wraps under them, and the price and the buttons stay on the name's row."""
    assert "left: auto; right: 0;" in _rule(".app-request .fb-menu {")
    line = _rule(".app-company__actions > p {")
    assert "width: 0;" in line
    assert "min-width: 100%;" in line
    assert "flex-basis" not in line


# ------------------------------------------------------------------------- the tabs and the date


def test_the_tabs_and_the_data_date() -> None:
    """Overview, Financials, Estimates, Investor relations, Research and Valuation are the six
    tabs, each a button, the open one selected (the Research tab's design, 7.1; the Investor
    relations tab's design, 7.1; the Valuation tab's design, 6.1); the data date stands at the
    row's right end."""
    tree = _page("tabs", "BRK.B", "estimates", "2026-11-14")
    tabs = classed(tree, "app-company__tab")
    names = ["Overview", "Financials", "Estimates", "Investor relations", "Research", "Valuation"]
    assert [text(t) for t in tabs] == names
    selected_ones = ("false", "false", "true", "false", "false", "false")
    for tab, selected in zip(tabs, selected_ones, strict=True):
        assert tab["type"] == "button"
        assert tab["props"]["role"] == "tab"
        assert tab["props"]["aria-selected"] == selected
        assert "href" not in tab["props"]
    [asof] = classed(tree, "app-company__asof")
    assert text(asof) == "data 14 Nov 2026"
    _texts_in_order(tree, *names, "data 14 Nov 2026")

    other = _page("tabs", "A&B", "research", None)
    assert [t["props"].get("aria-selected") for t in classed(other, "app-company__tab")] == [
        "false",
        "false",
        "false",
        "false",
        "true",
        "false",
    ]
    assert classed(other, "app-company__asof") == []
    valuation = _page("tabs", "BRK.B", "valuation", None)
    selected_tabs = [
        t["props"].get("aria-selected") for t in classed(valuation, "app-company__tab")
    ]
    assert selected_tabs == ["false"] * 5 + ["true"]


def test_a_listed_only_company_has_four_tabs() -> None:
    """Spec 2026-12-30 listed-only companies, 5.8: with its fourth argument true, a listed-only
    company's, the row draws Overview, Financials, Estimates and Investor relations, each as for
    any company, and no Research or Valuation tab; while the page reads one of those two, which
    it then turns to the Overview (company.js, load), none is selected. False or none, the six."""
    four = ["Overview", "Financials", "Estimates", "Investor relations"]
    tree = _page("tabs", "JPM", "estimates", "2026-11-14", True)
    tabs = classed(tree, "app-company__tab")
    assert [text(t) for t in tabs] == four
    assert [t["props"]["aria-selected"] for t in tabs] == ["false", "false", "true", "false"]
    assert [t["props"]["key"] for t in tabs] == [
        "overview",
        "financials",
        "estimates",
        "investor-relations",
    ]
    _texts_in_order(tree, *four, "data 14 Nov 2026")
    for hidden in ("research", "valuation"):
        drawn = classed(_page("tabs", "JPM", hidden, None, True), "app-company__tab")
        assert [text(t) for t in drawn] == four
        assert [t["props"]["aria-selected"] for t in drawn] == ["false"] * 4
    six = [*four, "Research", "Valuation"]
    for listed_only in ([False], []):
        drawn = classed(_page("tabs", "JPM", "overview", None, *listed_only), "app-company__tab")
        assert [text(t) for t in drawn] == six


def test_the_tabs_row_wraps_where_the_window_cannot_hold_it() -> None:
    """Six tabs and the data date are wider than a 400px window (the Investor relations tab's
    design, 7.8: nothing is wider): the row wraps, its tabs onto a second line where they do not
    fit on one, and the date onto a line of its own where it does not fit beside them, at the
    row's right end, so the page never scrolls sideways."""
    assert "flex-wrap: wrap;" in _rule(".app-company__tabs {")
    assert "flex-wrap: wrap;" in _rule(".app-company__tablist {")
    assert "margin: 0 0 var(--space-2) auto;" in _rule(".app-company__asof {")


def test_a_tab_replaces_the_hash() -> None:
    """A tab, Research among them, opens through ``show``, which replaces the hash, so the
    browser's Back never steps through the tabs; the row links to no other page."""
    script = _static_file("company.js")
    tabs = _function(script, "tabs")
    assert "onClick: function () { P.show('company', symbol, t[0]); }" in tabs
    assert "#report/" not in script
    found = re.search(r"\n  var TABS = (\[.*?\]);\n", script, re.DOTALL)
    assert found is not None
    assert json.loads(found.group(1).replace("'", '"')) == [
        ["overview", "Overview"],
        ["financials", "Financials"],
        ["estimates", "Estimates"],
        ["investor-relations", "Investor relations"],
        ["research", "Research"],
        ["valuation", "Valuation"],
    ]


@pytest.mark.parametrize(
    ("symbol", "report", "href"),
    [
        ("AAPL", 12, "#company/AAPL/research/12"),
        ("AAPL", None, "#company/AAPL/research"),
        ("A&B", 9, "#company/A%26B/research/9"),
        ("BRK.B", None, "#company/BRK.B/research"),
    ],
)
def test_a_report_s_address_on_the_tab(symbol: str, report: int | None, href: str) -> None:
    """``researchHref`` (app.js, the first script, so the Inbox view and the Overview find it as
    the tab does) names the tab on a report, the symbol encoded as the hash encodes it; on the
    company's latest report where no id is given. The company page keeps no copy of it."""
    assert node("researchHref", [symbol, report]) == href
    assert "researchHref" not in _static_file("company.js")


def test_the_page_draws_again_on_asking() -> None:
    """``redraw`` draws the page again with what it holds, for a tab whose own reads land after
    its answer (the Research tab's charts)."""
    script = _static_file("company.js")
    exposed = script[script.index("P.companyPage = {") :]
    assert "redraw: render" in exposed[: exposed.index("};")]


# ------------------------------------------------------------------------------ the formatters


@pytest.mark.parametrize(
    ("helper", "args", "shown"),
    [
        ("money", [{"value": 356.27, "currency": "USD"}], "$356.27"),
        # the design system's amount, as the meter writes it: no thousands separator
        ("money", [{"value": 1495.16, "currency": "USD"}], "$1495.16"),
        ("money", [{"value": 1495.16, "currency": "TWD"}], "TWD 1495.16"),
        ("money", [{"value": -1495.16, "currency": "TWD"}], "−TWD 1495.16"),
        ("money", [{"value": 120, "currency": "TWD"}], "TWD 120.00"),
        ("money", [{"value": -1.2, "currency": "USD"}], "−$1.20"),
        ("money", [{"value": -0.001, "currency": "USD"}], "$0.00"),
        ("money", [None], "—"),
        ("big", [{"value": 5.18e12, "currency": "USD"}], "$5.18T"),
        ("big", [{"value": 4.94e12, "currency": "TWD"}], "TWD 4.94T"),
        ("big", [{"value": 478.8e9, "currency": "USD"}], "$478.8B"),
        ("big", [14.53e9], "14.53B"),
        ("big", [39.1e6], "39.1M"),
        ("big", [167000], "167,000"),
        ("big", [{"value": -2.5e9, "currency": "TWD"}], "−TWD 2.50B"),
        # rounded first, then the unit picked: none reads as a thousand of the unit below
        ("big", [{"value": 999.96e9, "currency": "USD"}], "$1.00T"),
        ("big", [99.996e9], "100.0B"),
        ("big", [999.96e6], "1.00B"),
        ("big", [999999.6], "1.0M"),
        ("big", [{"value": -999.96e9, "currency": "TWD"}], "−TWD 1.00T"),
        # and one just under each stays on its own scale
        ("big", [{"value": 999.94e9, "currency": "USD"}], "$999.9B"),
        ("big", [99.994e9], "99.99B"),
        ("big", [999.94e6], "999.9M"),
        ("big", [999999.4], "999,999"),
        ("big", [{"value": 1e12, "currency": "USD"}], "$1.00T"),
        ("big", [None], "—"),
        ("big", [{"value": None, "currency": "USD"}], "—"),
        ("percent", [0.4879], "48.8%"),
        ("percent", [0.0137, 2], "1.37%"),
        ("percent", [-0.0533], "−5.3%"),
        ("percent", [None], "—"),
        ("points", [88.42], "88.4%"),
        ("points", [1.1928, 2], "1.19%"),
        ("points", [None], "—"),
        ("signed", ["$1.39", 1.39], "+$1.39"),
        ("signed", ["$1.39", -1.39], "−$1.39"),
        ("signed", ["0.0%", 0.01], "0.0%"),
        ("signed", ["—", None], "—"),
        ("multiple", [39.3], "39.3x"),
        ("multiple", [0], "—"),
        ("multiple", [None], "—"),
        ("decimal", [1.18, 2], "1.18"),
        ("decimal", [11.86, 1], "11.9"),
        ("decimal", [0, 2], "0.00"),
        ("decimal", [-0.42, 2], "−0.42"),
        ("decimal", [-0.001, 2], "0.00"),
        ("decimal", [1234.5, 2], "1,234.50"),
        ("decimal", [None, 2], "—"),
        ("day", ["2026-11-13"], "13 Nov 2026"),
        ("day", [None], "—"),
        ("count", [167000], "167,000"),
        ("count", [None], "—"),
    ],
)
def test_the_formatters(helper: str, args: list[Any], shown: str) -> None:
    """Money to cents with no thousands separator, as the design system writes it, a currency
    other than the US dollar by its code; large amounts compact; a fraction or a percent as given
    to one decimal unless told; a sign on a change that is not zero at its precision; a
    multiple's x, and a dash at 0; a plain number to the decimals told, its zero a zero; a date
    in words; a count grouped. A missing figure is the dash."""
    assert _page(helper, *args) == shown


def test_money_writes_its_own_amount_as_the_design_system_writes_it() -> None:
    """``money`` writes the amount to cents itself, with no thousands separator, as
    Fairband.formatMoney writes it, and does not cut that function's text, so it does not hang on
    the one-character prefix that text starts with."""
    body = _function(_static_file("company.js"), "money")
    assert "formatMoney" not in body and ".slice(" not in body
    for v in (0, 0.004, 7.5, 1495.16, 1000000.5, -2.5):
        assert _page("money", {"value": v, "currency": "USD"}) == node("Fairband.formatMoney", [v])


def test_a_price_above_a_thousand_reads_as_the_meter_reads_it() -> None:
    """One rule for money on the page: the head's price and the Fairband value block's meter and
    levels write an amount above a thousand alike, with no thousands separator."""
    dear = answers.detail()
    dear["result"] |= {
        "price": 1495.16,
        "value": 1612.4,
        "levels": {"buy": 1209.3, "fair_low": 1451.16, "fair_high": 1773.64, "trim": 2418.6},
    }
    [price] = classed(_head(dear), "figure-lg")
    assert text(price) == "$1495.16" == node("Fairband.formatMoney", [1495.16])
    assert node("levelRows", [dear])[2] == ["Fair band", "$1451.16 – $1773.64"]


# ------------------------------------------------------------------------ the blocks' helpers


def test_a_panel_a_list_of_pairs_a_group_and_a_table() -> None:
    rows = [["Market cap", "$412.6B"], ["Sector", "Technology", True]]
    kv = _page("kv", rows)
    assert kv["props"]["className"] == "app-kv"
    pairs = classed(kv, "app-kv__row")
    assert [[text(e) for e in classed(row, "app-kv__k")] for row in pairs] == [
        ["Market cap"],
        ["Sector"],
    ]
    values = [classed(row, "app-kv__v")[0]["props"]["className"] for row in pairs]
    assert values == ["figure app-kv__v", "body app-kv__v"]

    group = _page("group", "Size", rows)
    [title] = classed(group, "app-company__grouptitle")
    assert title["type"] == "h3" and text(title) == "Size"
    assert "label" in title["props"]["className"].split()
    assert classed(group, "app-kv") != []

    table = _page("table", ["", "3Y"], [["Revenue", "25.0%"]])
    assert table["type"] == "table"
    assert [text(e) for e in elements(table) if e["type"] == "th"] == ["", "3Y"]
    cells = [e for e in elements(table) if e["type"] == "td"]
    assert [c["props"]["className"] for c in cells] == ["body app-company__rowname", "figure"]
    # a table in a narrow column takes its figures' type
    small = _page("table", ["", "3Y"], [["Revenue", "25.0%"]], "figure-sm")
    cells = [e for e in elements(small) if e["type"] == "td"]
    assert [c["props"]["className"] for c in cells] == ["body app-company__rowname", "figure-sm"]

    panel = _page("panel", "Company", None, ["inside"])
    assert panel["type"] == "section"
    assert panel["props"]["className"] == "app-company__panel"
    [title] = [e for e in elements(panel) if e["type"] == "h2"]
    assert text(title) == "Company"
    assert "inside" in text(panel)


def test_the_tabs_draw_from_the_functions_later_scripts_hang_on_draw() -> None:
    """``draw`` starts empty; under the tabs the page draws the open tab's function on its answer,
    the detail and the id it shows (the Investor relations tab's word), and nothing while it is
    missing; a tab's failed read draws its sentence. The row's data date is the tab's own where
    its script hangs a function on ``dataDate``, else its answer's."""
    script = _static_file("company.js")
    body = _function(script, "tabBody")
    _in_order(
        body,
        "if (state.failed) return note(state.failed);",
        "var drawn = P.companyPage.draw[state.tab];",
        "return answer && drawn ? drawn(answer, d, state.id) : null;",
    )
    assert "draw: {}" in script
    _in_order(
        _function(script, "asOf"),
        "var dated = P.companyPage.dataDate[state.tab];",
        "return dated ? dated(answer, state.id) : answer.dataDate;",
    )
    assert (
        "tabs(state.symbol, state.reading ? state.reading.tab : state.tab, answer && asOf(answer),\n"
        "        P.listedOnly(d)),"
    ) in _function(script, "page")
    assert "dataDate: {}" in script


# -------------------------------------------------------------------------------- the reads


def test_the_reads_and_their_failures() -> None:
    """The detail, then the open tab's read; the page shown stays, faded, until the new one
    lands, and the latest read wins; a tab's failed read draws one sentence, the detail's its
    own, with no link back: the header's Screen view is the way back."""
    script = _static_file("company.js")
    load = _function(script, "load")
    _in_order(
        load,
        "var want = P.company;",
        "var request = ++latest;",
        "if (state.request && state.request.symbol !== want.symbol) P.stopLaunch(state.request);",
        "state.loading = true;",
        "(whole ? read(company) : Promise.resolve(state.detail))",
        "var query = key === want.tab ? '' : '?report=' + want.id;",
        "return read(company + '/page/' + want.tab + query)",
        "return { detail: detail, answer: null, failed: failure(err, want.tab === 'research') };",
        ".then(function (found) {\n        if (request !== latest) return;",
        "state.loading = false;\n        if (found.closed && !mount.hidden) {\n          left();\n"
        "          P.show('company', want.symbol);\n        } else {\n          shown();\n        }",
        ".catch(function (err) {\n        if (request !== latest) return;",
        "state.error = failure(err, true);",
    )
    assert "error.status = response.status;" in _function(script, "refused")
    page = _function(script, "page")
    assert "state.loading ? 'app-company is-loading' : 'app-company'" in page
    _in_order(page, "if (state.error) {", "note(state.error)")
    assert "function back(" not in script  # the header's Screen view is the way back
    assert "P.onShow.company = load;" in script
    assert _rule(".app-company.is-loading {") == "opacity: 0.5;"


RETRY = "The company's data did not load: {}. Open the page again to retry."


@pytest.mark.parametrize(
    ("err", "detail", "shown"),
    [
        # the detail's 404, a company with no snapshot: the server's own sentence
        ({"message": "no snapshot for LFOX", "status": 404}, True, "no snapshot for LFOX"),
        # any other failure of the detail's read: the Words table's sentence, which says to retry
        (
            {"message": "the server answered 500", "status": 500},
            True,
            RETRY.format("the server answered 500"),
        ),
        ({"message": "Failed to fetch"}, True, RETRY.format("Failed to fetch")),
        # a tab's read, its 404 among them
        (
            {"message": "no page data for LFOX", "status": 404},
            False,
            RETRY.format("no page data for LFOX"),
        ),
        ({"message": "Failed to fetch"}, False, RETRY.format("Failed to fetch")),
        # the Research tab's read, `as is` true: its 404 is the server's sentence, any other
        # failure the Words table's
        (
            {"message": "report 9 is NVDA's, not LFOX's", "status": 404},
            True,
            "report 9 is NVDA's, not LFOX's",
        ),
        ({"message": "no report 9", "status": 404}, True, "no report 9"),
    ],
)
def test_a_failed_read_s_sentence(err: dict[str, Any], detail: bool, shown: str) -> None:
    assert _page("failure", err, detail) == shown


def test_the_request_is_made_where_the_read_lands_and_follows_at_every_landing() -> None:
    """The page's request for its company is made as the company's read lands, and kept until
    the page shows another; every landing, a tab read before or a tab
    read alone among them, hands the open item to ``followItem``, so a following that a read of
    another company stopped starts again when the reader comes back first. The head reads the
    request and writes nothing."""
    script = _static_file("company.js")
    landed = _function(script, "shown")
    _in_order(
        landed,
        "if (!state.request || state.request.symbol !== state.symbol) {",
        "state.request = P.asking(state.symbol);",
        "P.followItem(state.request, state.detail.item, render, load);",
        "render();",
    )
    load = _function(script, "load")
    assert load.count("shown();") == 2
    _in_order(load, "if (held && key !== keyOf(state) && state.answers[key] &&", "shown();")
    head = _function(script, "head")
    assert "state.request =" not in head and "asked(" not in script
    assert "P.requestResearch(ask, d.item, render, load, d.launchReady)" in head


# ------------------------------------------------------------------------------ the address


def test_the_view_is_one_of_controls_js_s() -> None:
    """``company`` joins the views, with its panel and its script after charts.js; no header view
    names it. Its hash takes a symbol, a tab and, on Research, a report's id, which ``fromHash``
    hands ``show``; without a symbol it is the Screen."""
    js = _static_file("controls.js")
    views = re.search(r"\n  var VIEWS = \[(.*?)\];", js, re.DOTALL)
    assert views is not None and "company" in re.findall(r"'(\w+)'", views.group(1))
    show = _function(js, "show")
    assert show.startswith("  function show(tab, section, id, report) {")
    _in_order(
        show,
        "if (VIEWS.indexOf(tab) === -1 || (tab === 'company' && !section)) tab = 'screen';",
        "var moved = tab === 'company' && keepCompany(section, id, report);",
        "(tab === 'company' ? companyPath() : '')",
        "if (P.onShow[tab]) P.onShow[tab]();",
    )
    assert "else show(parts[0], parts[1], parts[2], parts[3]);" in _function(js, "fromHash")
    assert "view: state.tab === 'company' ? '' : state.tab," in js
    assert "P.company = null;" in js
    html = _static_file("index.html")
    assert '<section id="company" hidden></section>' in html
    scripts = re.findall(r'<script src="/static/([\w.]+)"></script>', html)
    assert scripts.index("company.js") == scripts.index("charts.js") + 1
    rule = _rule("#company {")
    assert "overflow: auto;" in rule and "flex: 1;" in rule


def test_the_page_reads_again_when_a_refresh_ends() -> None:
    """When a run that covered its company ends while the company page shows (spec 2026-11-23
    refresh experience, 4.3), the page reads the company shown again: its loader on the same
    company and tab reads the detail and the open tab's answer afresh, the page shown staying,
    faded, until they land. While that read is out, a tab the page holds from before the run is
    not shown at once: the page reads the detail and that tab, so the reread is never dropped for
    the figures of before the run. A tab whose read is out, not yet shown, asked for again (a run
    that ends while the reader's tab loads) is read whole too, so the detail and the other tab do
    not keep the figures of before the run."""
    _in_order(
        _function(_static_file("controls.js"), "followRuns"),
        "P.reload(true);",
        "if (state.tab === 'company' && (missing || runs.some(covers))) P.onShow.company(true);",
    )
    script = _static_file("company.js")
    load = _function(script, "load")
    landed, failed = load.split(".catch(function (err) {")
    _in_order(
        landed,
        "if (held && key !== keyOf(state) && state.answers[key] && !state.whole) {",
        "state.reading = null;\n      shown();\n      return;",
        "var whole = !held || key === keyOf(state) || key === keyOf(state.reading) || state.whole;",
        "state.whole = whole;\n    state.reading = want;",
        "state.loading = true;",
        "(whole ? read(company) : Promise.resolve(state.detail))",
        ".then(function (found) {\n        if (request !== latest) return;",
        "state.whole = false;\n        state.reading = null;",
    )
    _in_order(
        failed,
        "if (request !== latest) return;",
        "state.whole = false;\n        state.reading = null;",
    )
    assert "whole: false," in script and "reading: null," in script


def test_the_symbol_is_decoded_where_the_hash_is_read_and_encoded_where_written() -> None:
    """Decoded and upper-cased where the hash is read, in keepCompany, encoded where the hash is
    written, in companyPath, as the links encode it."""
    js = _static_file("controls.js")
    assert "decodeURIComponent(symbol)" in _function(js, "keepCompany")
    assert "toUpperCase()" in _function(js, "keepCompany")
    assert "encodeURIComponent(P." in _function(js, "companyPath")


def test_the_hash_both_ways() -> None:
    """keepCompany and companyPath run in node on hashes as a link writes them: the symbol
    decoded and upper-cased, an unknown tab the Overview, a report's id a whole number on the
    Research tab alone, the Investor relations tab's word a call (2026Q4) or filings on that tab
    alone, and the hash written back with the symbol encoded, no tab for the Overview and the id
    after Research or Investor relations; the Valuation tab is known, with no id. True when the
    company, the tab or the id moved."""
    js = _static_file("controls.js")
    tabs = re.search(r"\n  (var COMPANY_TABS =\n    .*?;)\n", js)
    assert tabs is not None
    assert tabs.group(1) == (
        "var COMPANY_TABS =\n    "
        "['overview', 'financials', 'estimates', 'investor-relations', 'research', 'valuation'];"
    )
    source = "\n".join(
        [
            "var P = {};",
            tabs.group(1),
            _function(js, "keepCompany") + "\n  }",
            _function(js, "companyPath") + "\n  }",
            "var out = [];",
            "for (const [symbol, tab, id] of JSON.parse(process.argv[1])) {",
            "  const moved = keepCompany(symbol, tab, id);",
            "  out.push([moved, P.company, companyPath()]);",
            "}",
            "process.stdout.write(JSON.stringify(out));",
        ]
    )
    hashes = [
        ["brk.b", "estimates", None],
        ["BRK.B", "estimates", None],
        ["BRK%2EB", None, None],
        ["BRK.B", "chart", None],
        ["BRK.B", "financials", None],
        ["A%26B", "overview", None],
        ["%E0%A4%A", "estimates", None],
        ["AAPL", "research", "12"],
        ["AAPL", "research", 12],
        ["AAPL", "research", "9"],
        ["AAPL", "research", None],
        ["AAPL", "research", "x"],
        ["AAPL", "research", "1.5"],
        ["AAPL", "estimates", "12"],
        ["AAPL", "investor-relations", "2026Q4"],
        ["AAPL", "investor-relations", "2026Q3"],
        ["AAPL", "investor-relations", "filings"],
        ["AAPL", "investor-relations", "2026Q5"],
        ["AAPL", "investor-relations", "12"],
        ["AAPL", "investor-relations", None],
        ["AAPL", "research", "2026Q4"],
        ["AAPL", "estimates", "filings"],
        ["AAPL", "valuation", "12"],
    ]
    assert NODE is not None
    done = subprocess.run(
        [NODE, "-e", source, json.dumps(hashes)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=60,
    )
    research = {"symbol": "AAPL", "tab": "research"}
    investor = {"symbol": "AAPL", "tab": "investor-relations"}
    assert json.loads(done.stdout) == [
        [True, {"symbol": "BRK.B", "tab": "estimates", "id": None}, "/BRK.B/estimates"],
        [False, {"symbol": "BRK.B", "tab": "estimates", "id": None}, "/BRK.B/estimates"],
        [True, {"symbol": "BRK.B", "tab": "overview", "id": None}, "/BRK.B"],
        [False, {"symbol": "BRK.B", "tab": "overview", "id": None}, "/BRK.B"],
        [True, {"symbol": "BRK.B", "tab": "financials", "id": None}, "/BRK.B/financials"],
        [True, {"symbol": "A&B", "tab": "overview", "id": None}, "/A%26B"],
        [
            True,
            {"symbol": "%E0%A4%A", "tab": "estimates", "id": None},
            "/%25E0%25A4%25A/estimates",
        ],
        [True, research | {"id": 12}, "/AAPL/research/12"],
        [False, research | {"id": 12}, "/AAPL/research/12"],
        [True, research | {"id": 9}, "/AAPL/research/9"],
        [True, research | {"id": None}, "/AAPL/research"],
        [False, research | {"id": None}, "/AAPL/research"],
        [False, research | {"id": None}, "/AAPL/research"],
        [True, {"symbol": "AAPL", "tab": "estimates", "id": None}, "/AAPL/estimates"],
        [True, investor | {"id": "2026Q4"}, "/AAPL/investor-relations/2026Q4"],
        [True, investor | {"id": "2026Q3"}, "/AAPL/investor-relations/2026Q3"],
        [True, investor | {"id": "filings"}, "/AAPL/investor-relations/filings"],
        [True, investor | {"id": None}, "/AAPL/investor-relations"],
        [False, investor | {"id": None}, "/AAPL/investor-relations"],
        [False, investor | {"id": None}, "/AAPL/investor-relations"],
        [True, research | {"id": None}, "/AAPL/research"],
        [True, {"symbol": "AAPL", "tab": "estimates", "id": None}, "/AAPL/estimates"],
        [True, {"symbol": "AAPL", "tab": "valuation", "id": None}, "/AAPL/valuation"],
    ]
