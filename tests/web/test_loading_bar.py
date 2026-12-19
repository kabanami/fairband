"""The loading bar under the header (the founder, 2026-12-19: "there is no loading animation in
some cases when clicking between pages, this gives a very fragmented experience where the user is
unsure what is happening"; on a mockup of a spinner and of a bar he chose the bar). While a read
the page waits for is out, a thin bar in accent moves along the header's lower edge; it shows only
once the wait passes 0.2 seconds, so a quick read draws none. The page counts its reads
(``FairbandPage.reading``, ``getJson``): the bar's element, ``#wait``, shows while one is out and
hides as the last lands or fails. The reads a timer starts, the refresh's state, the header's
inbox, the live prices, a launch that is followed and newer news, are quiet: they count for
nothing. On the company page the tab asked for takes the underline at once, while the page shown
waits, faded.

The bar counts the page's own drawing too (the founder, the same day, of the built bar: "when I
click the screen link from the menu, the animation is not showing, that is one of the slowest
pages"). A press on the Screen starts no read: its wait is the browser drawing 1,571 rows, 0.3
to 0.6 seconds measured. A press that opens a view, a change of the address, a group's name in
Statistics and a change of the table's filters or columns show the bar's element first and do
their work two frames later (``FairbandPage.working``), since the browser moves the bar while it
draws only where a frame with the bar went out before the drawing began; and the bar's rule
starts at once, its first 0.2 seconds without strength, since the browser does not move through
a drawing a rule that has yet to start. A write is counted as a read is. Each count ends two
frames after its read landed or its work ran, once what it drew is on the page: React draws in
a task of its own, and of four sorts of the Screen measured, one lost the bar 0.4 seconds before
the sorted rows showed.

The real scripts run in node (``tests/web/header.mjs``, ``tests/web/company_load.mjs``); the
bar's rule and each quiet read are read as text."""

import re
import tarfile
from pathlib import Path
from typing import Any

import pytest
from support.page import NODE
from support.web import _static_file
from test_company_load import FINANCIALS, LFOX, OPEN, _answer, _drive, _fail, _show, _tab
from test_header import (
    BY_SECTOR,
    CHOSEN,
    CURRENT,
    EMPTY_FILTERS,
    LANDED,
    SCREEN,
    STATISTICS,
    TICK,
    _trace,
)
from test_header import _show as _view

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

INBOX = {"do": "answer", "url": "/api/inbox", "status": 200, "body": {"items": []}}
LISTS = {"do": "answer", "url": "/api/watchlists", "status": 200, "body": []}
# Every read the page starts as it loads, landed: the refresh's state, the header's inbox, the
# Screen's rows and the lists.
LOADED: list[dict[str, Any]] = [LANDED, INBOX, SCREEN, LISTS]
# The company page's harness: the two reads the page counts as it loads, landed.
READY: list[dict[str, Any]] = [{"do": "rows", "rows": []}, {"do": "lists", "lists": []}]


def test_the_bar_shows_until_the_page_s_first_reads_land() -> None:
    """Fairband opened: the Screen's rows and the lists are out, so the bar shows; the refresh's
    state and the header's inbox, which timers read again, hide nothing and show nothing."""
    state, inbox, rows, lists = _trace(LOADED)
    assert [state["loading"], inbox["loading"]] == [True, True]
    assert rows["loading"] is True  # the lists are still out
    assert lists["loading"] is False


def test_a_view_s_read_shows_the_bar_until_it_lands() -> None:
    *_, asked, landed = _trace([*LOADED, _view("statistics"), BY_SECTOR])
    assert asked["reads"] == [STATISTICS]
    assert asked["loading"] is True
    assert landed["loading"] is False


def test_a_read_that_fails_hides_the_bar() -> None:
    refused = {"do": "answer", "url": STATISTICS, "status": 500, "body": None}
    *_, asked, failed = _trace([*LOADED, _view("statistics"), refused])
    assert asked["loading"] is True
    assert failed["loading"] is False


def test_the_reads_a_timer_starts_show_no_bar() -> None:
    """The refresh's state every 30 seconds and the header's inbox: no press started them, and a
    bar that came by itself would say the page was at work for the reader."""
    *_, ticked = _trace([*LOADED, TICK])
    assert ticked["reads"] == [CURRENT, "/api/inbox"]
    assert ticked["loading"] is False


FRAME = {"do": "frame"}
SETTINGS = _view("settings")  # a view with no read of its own in this harness


def _press(view: str) -> dict[str, Any]:
    """A press on the header's view ``view``."""
    return {"do": "view", "view": view}


def _held(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The trace of ``steps`` where the browser's frames wait for a frame step."""
    return _trace(steps, frames=True)


def test_a_press_on_the_screen_shows_the_bar_before_the_table_draws() -> None:
    """The founder's case, 2026-12-19: from Settings a press on the Screen read nothing, held the
    page 0.3 seconds drawing the rows and showed no bar. The bar's element shows at the press;
    the view changes two frames later, so a frame with the bar is out before the drawing; the
    element hides two frames after that, once the view is on the page."""
    *_, pressed, first, second, third, fourth = _held(
        [*LOADED, FRAME, FRAME, SETTINGS, _press("screen"), FRAME, FRAME, FRAME, FRAME]
    )
    assert pressed["reads"] == []
    assert [pressed["loading"], pressed["view"], pressed["frames"]] == [True, "settings", 1]
    assert [first["loading"], first["view"], first["frames"]] == [True, "settings", 1]
    assert [second["loading"], second["view"], second["frames"]] == [True, "screen", 1]
    assert [third["loading"], third["view"], third["frames"]] == [True, "screen", 1]
    assert [fourth["loading"], fourth["view"], fourth["frames"]] == [False, "screen", 0]


def test_the_bar_stays_two_frames_after_a_read_lands() -> None:
    """React draws in a task of its own after the script that asked, so a frame can go out
    between a read's landing and its drawing. Of four sorts of the Screen measured, 2026-12-19,
    one lost the bar at the landing, 0.4 seconds before the sorted rows showed. The count ends
    two frames after the landing: the second follows the drawing."""
    *_, lists, first, second = _held([*LOADED, FRAME, FRAME])
    assert [lists["loading"], lists["frames"]] == [True, 2]  # the rows' read and the lists'
    assert [first["loading"], first["frames"]] == [True, 2]
    assert [second["loading"], second["frames"]] == [False, 0]


def test_a_read_that_fails_keeps_the_bar_two_frames_too() -> None:
    """The failure's sentence is drawn as an answer is."""
    refused = {"do": "answer", "url": STATISTICS, "status": 500, "body": None}
    *_, failed, _, second = _held(
        [*LOADED, FRAME, FRAME, _view("statistics"), refused, FRAME, FRAME]
    )
    assert failed["loading"] is True
    assert second["loading"] is False


def test_a_read_that_lands_on_a_hidden_page_hides_the_bar_at_once() -> None:
    """A hidden page gets no frame until it shows again, and nobody reads it: the count ends
    with the landing, so the reader who comes back finds no bar that waits for a frame."""
    *_, lists = _trace(LOADED, hidden=True, frames=True)
    assert [lists["loading"], lists["frames"]] == [False, 0]


def test_a_view_opened_by_a_press_keeps_the_bar_until_its_read_lands() -> None:
    """The view's read starts two frames after the press; the bar's element shows from the press
    until the read lands and is drawn, with no gap as the work's own count ends."""
    *_, pressed, _, opened, _, drawn, landed, _, ended = _held(
        [
            *LOADED,
            FRAME,
            FRAME,
            _press("statistics"),
            FRAME,
            FRAME,
            FRAME,
            FRAME,
            BY_SECTOR,
            FRAME,
            FRAME,
        ]
    )
    assert [pressed["reads"], pressed["loading"]] == [[], True]
    assert [opened["reads"], opened["view"]] == [[STATISTICS], "statistics"]
    assert [drawn["loading"], drawn["frames"]] == [
        True,
        0,
    ]  # the work's count ended, the read's not
    assert landed["loading"] is True
    assert ended["loading"] is False


def test_a_change_of_the_address_shows_the_bar_before_the_view_draws() -> None:
    """A link, the finder, the browser's Back and Forward: from a company's page, Back to the
    Screen held the page 0.5 seconds with no read."""
    *_, moved, _, opened, _, drawn = _held(
        [*LOADED, FRAME, FRAME, SETTINGS, {"do": "hash", "hash": ""}, FRAME, FRAME, FRAME, FRAME]
    )
    assert [moved["loading"], moved["view"]] == [True, "settings"]
    assert [opened["loading"], opened["view"]] == [True, "screen"]
    assert drawn["loading"] is False


def test_a_group_s_name_shows_the_bar_before_the_screen_draws() -> None:
    """A group's name in Statistics opens the Screen on the group's filter, with no read."""
    *_, pressed, _, opened, _, drawn = _held(
        [
            *LOADED,
            _view("statistics"),
            BY_SECTOR,
            FRAME,
            FRAME,
            {"do": "follow", "name": "Technology"},
            FRAME,
            FRAME,
            FRAME,
            FRAME,
        ]
    )
    assert [pressed["prevented"], pressed["loading"], pressed["view"]] == [True, True, "statistics"]
    assert [opened["view"], opened["loading"]] == ["screen", True]
    assert opened["filters"]["sector"] == ["Technology"]
    assert drawn["loading"] is False


def test_an_example_s_link_in_methodology_shows_the_bar_before_the_screen_draws() -> None:
    """Open today's row, under an example, finds its symbol on the Screen with no read. The
    symbol is read from the link at the press, before the two frames."""
    methodology = _static_file("methodology.js")
    assert (
        "      var symbol = row.getAttribute('data-find');\n"
        "      P.working(function () { P.find(symbol); });\n"
    ) in methodology
    assert "P.find(row.getAttribute('data-find'));" not in methodology


def test_a_change_of_the_filters_shows_the_bar_before_the_table_draws() -> None:
    """Large off, in the Filters menu, held the page 0.4 seconds drawing the rows again. The
    words typed in FIND are kept at once: a field cannot wait for its own letters."""
    *_, chosen, _, drawn, _, ended = _held(
        [*LOADED, FRAME, FRAME, CHOSEN, FRAME, FRAME, FRAME, FRAME]
    )
    assert chosen["loading"] is True
    assert (chosen["find"], chosen["filters"]) == ("aa", EMPTY_FILTERS)
    assert [drawn["filters"], drawn["loading"]] == [CHOSEN["filters"], True]
    assert ended["loading"] is False


def test_a_change_of_the_columns_shows_the_bar_before_the_table_draws() -> None:
    """Sector on, in the Columns menu, held the page 0.55 seconds."""
    columns = ["ticker", "name", "sector"]
    *_, loaded, chosen, _, drawn, _, ended = _held(
        [
            *LOADED,
            FRAME,
            FRAME,
            {"do": "columns", "columns": columns},
            FRAME,
            FRAME,
            FRAME,
            FRAME,
        ]
    )
    assert [chosen["loading"], chosen["columns"]] == [True, loaded["columns"]]
    assert [drawn["columns"], drawn["loading"]] == [columns, True]
    assert ended["loading"] is False


def test_where_frames_pass_at_once_a_press_ends_with_its_view_shown_and_no_bar() -> None:
    *_, pressed = _trace([*LOADED, SETTINGS, _press("screen")])
    assert [pressed["view"], pressed["loading"], pressed["frames"]] == ["screen", False, 0]


def test_the_first_view_opens_with_no_wait_for_a_frame() -> None:
    """As the page loads no press asked for the view and the first reads show the bar: the view
    opens at once. Every later change of the address goes through the bar."""
    controls = _static_file("controls.js")
    assert "document.addEventListener('DOMContentLoaded', fromHash);" in controls
    assert (
        "window.addEventListener('hashchange', function () { P.working(fromHash); });" in controls
    )
    assert "addEventListener('hashchange', fromHash)" not in controls


def test_a_write_shows_the_bar_until_it_is_answered() -> None:
    """A press that writes waits for the server as a read does: Refresh prices posts, and the
    bar's element shows until the answer. The read of the refresh's state that follows is the
    poll's, and quiet."""
    refused = {"do": "answer", "url": "/api/refresh", "status": 409, "body": {}}
    *_, posted, answered = _trace([*LOADED, {"do": "start", "name": "Refresh prices"}, refused])
    assert posted["reads"] == ["/api/refresh"]
    assert posted["loading"] is True
    assert answered["reads"] == [CURRENT]
    assert answered["loading"] is False


def test_a_report_s_download_is_counted() -> None:
    """Download .md reads the report's Markdown before the browser saves it."""
    assert "P.reading(fetch('/api/reports/' + report.id + '/markdown'))" in _static_file(
        "report_parts.js"
    )


def test_a_company_s_page_shows_the_bar_until_its_tab_lands() -> None:
    """The detail, then the tab: the bar stays between the two reads, and hides with the tab."""
    *_, asked, detail, tab = _drive([*READY, *OPEN])
    assert [asked["loading"], detail["loading"], tab["loading"]] == [True, True, False]


def test_a_company_s_page_that_fails_hides_the_bar() -> None:
    *_, asked, failed = _drive([*READY, _show("LFOX", "overview"), _fail(LFOX)])
    assert asked["loading"] is True
    assert failed["loading"] is False


def test_a_tab_s_read_shows_the_bar_and_a_tab_held_shows_none() -> None:
    steps = [
        *READY,
        *OPEN,
        _show("LFOX", "financials"),
        _answer(FINANCIALS, _tab("financials 1")),
        _show("LFOX", "overview"),
    ]
    *_, asked, landed, held = _drive(steps)
    assert [asked["loading"], landed["loading"]] == [True, False]
    assert held["fetched"] == []
    assert held["loading"] is False


def test_a_read_that_may_call_a_vendor_shows_the_bar() -> None:
    """A call's transcript and an older year of filings (the Investor relations tab), which the
    reader asks for by a press and which may take a vendor's time."""
    url = LFOX + "/page/investor-relations/call?year=2026&quarter=4"
    steps = [*READY, {"do": "vendor", "url": url}, _answer(url, {"content": "The call."})]
    *_, asked, landed = _drive(steps)
    assert [asked["loading"], landed["loading"]] == [True, False]


def test_the_tab_asked_for_takes_the_underline_at_once() -> None:
    """The founder's case, 2026-12-19: on Alphabet's page a click on Valuation left Overview
    underlined, slightly dimmer, for about a second, with no sign that the click worked. The tab
    asked for is selected as its read goes out; the page shown stays, faded, until it lands."""
    *_, asked, landed = _drive(
        [*OPEN, _show("LFOX", "financials"), _answer(FINANCIALS, _tab("financials 1"))]
    )
    assert asked["page"]["faded"] is True
    assert asked["page"]["tab"] == "Financials"
    assert asked["page"]["drawn"]["tab"] == "overview"  # the tab shown is still the Overview
    assert landed["page"]["faded"] is False
    assert landed["page"]["tab"] == "Financials"


def test_another_company_s_tab_takes_the_underline_at_once() -> None:
    """From one company to another on another tab: the page shown is the first company's, faded,
    and its row of tabs already names the tab asked for."""
    *_, asked = _drive([*OPEN, _show("MGCO", "financials")])
    assert asked["page"]["faded"] is True
    assert asked["page"]["ticker"] == "LFOX"
    assert asked["page"]["tab"] == "Financials"


def test_a_tab_whose_read_fails_keeps_the_underline() -> None:
    """The read failed: the tab asked for is the tab shown, with its sentence under the row."""
    refused = _answer(FINANCIALS, {"detail": "no page data for LFOX"}, 404)
    *_, failed = _drive([*OPEN, _show("LFOX", "financials"), refused])
    assert failed["page"]["tab"] == "Financials"
    assert failed["page"]["faded"] is False


def test_the_same_tab_read_again_keeps_its_underline() -> None:
    """A refresh's end reads the tab shown again: nothing moves."""
    *_, again = _drive([*OPEN, {"do": "again"}])
    assert again["page"]["tab"] == "Overview"
    assert again["fetched"] == [["GET", LFOX]]


INDEX = _static_file("index.html")


def _declared(selector: str) -> dict[str, str]:
    """The declarations of the page's one rule whose selector is ``selector`` exactly."""
    [rule] = re.findall(r"\n  " + re.escape(selector) + r" \{([^}]*)\}", INDEX)
    return {
        name.strip(): " ".join(value.split())
        for name, value in (part.split(":", 1) for part in rule.split(";") if part.strip())
    }


def test_the_page_writes_the_bar_hidden_between_the_header_and_the_status_line() -> None:
    assert (
        '<div id="header"></div>\n  <div id="wait" class="app-wait" hidden></div>\n'
        '  <div id="controls"></div>'
    ) in INDEX


def test_the_bar_lies_on_the_header_s_lower_edge_and_takes_no_room() -> None:
    """Two pixels over the header's lower edge, as on the mockup the founder chose from: the
    element stands 2px high and gives back a pixel above and a pixel below, so the status line
    under it never moves as the bar comes and goes."""
    bar = _declared(".app-wait")
    assert bar["height"] == "2px"
    assert bar["margin"] == "-1px 0"
    assert bar["flex"] == "none"
    assert bar["overflow"] == "hidden"
    assert bar["position"] == "relative"
    assert bar["pointer-events"] == "none"


def test_the_bar_shows_only_once_a_wait_passes_a_fifth_of_a_second() -> None:
    """The segment has no strength of its own and stands off the page at the left. One part of
    its rule gives it its strength 0.2 seconds after the element shows, in one step, and keeps
    it; the other moves it, begun 0.95 seconds into its 1.15, so that it enters from the left
    edge as it takes its strength. A wait that ends sooner draws nothing."""
    segment = _declared(".app-wait::before")
    assert segment["opacity"] == "0"
    assert segment["transform"] == "translateX(-100%)"
    assert segment["background"] == "var(--accent)"
    assert segment["animation"] == (
        "app-wait 1.15s linear -0.95s infinite, app-wait-seen 0.2s steps(1, end) forwards"
    )
    assert (
        "@keyframes app-wait {\n"
        "    from { transform: translateX(-100%); }\n"
        "    to { transform: translateX(313%); }\n"
        "  }\n"
        "  @keyframes app-wait-seen {\n"
        "    from { opacity: 0; }\n"
        "    to { opacity: 1; }\n"
        "  }"
    ) in INDEX


def test_no_part_of_the_bar_s_rule_waits_to_start() -> None:
    """Measured in Chromium, 2026-12-19, with the page's thread held 0.9 seconds a frame after
    the element showed: a rule that started 0.2 seconds late drew no frame of the bar, since
    the browser hands a rule to the thread that moves it only as the rule starts, and the same
    rule with no wait drew it through the whole hold. So neither part waits: the second time of
    each, its delay, is none or below zero."""
    parts = re.split(r", (?![^(]*\))", _declared(".app-wait::before")["animation"])
    assert [part.split()[0] for part in parts] == ["app-wait", "app-wait-seen"]
    for part in parts:
        times = re.findall(r"(-?[\d.]+)s\b", part)
        assert len(times) == 1 or float(times[1]) < 0, part


def test_the_bar_runs_under_the_reduced_motion_setting_too() -> None:
    """The founder's browser asks for reduced motion (2026-11-23): a bar that stood still there
    would show him nothing. No rule under that setting names the bar."""
    reduced = re.findall(
        r"@media \(prefers-reduced-motion: reduce\) \{(.*?)\n  \}", INDEX, re.DOTALL
    )
    assert all("app-wait" not in block for block in reduced)


def test_the_bar_is_not_printed() -> None:
    [printed] = re.findall(r"@media print \{\n    ([^{]*) \{ display: none !important; \}", INDEX)
    assert "#wait" in printed.replace("\n", " ").split(", ")


@pytest.mark.parametrize(
    ("script", "read"),
    [
        ("controls.js", "P.getJson('/api/refresh/current', true)"),
        ("controls.js", "P.getJson('/api/inbox', true)"),
        ("app.js", "getJson('/api/launches/' + launch.id, true)"),
        ("agents.js", "P.getJson('/api/launches/' + id, true)"),
        ("messages.js", "P.getJson(FULL, true)"),
    ],
)
def test_each_read_no_press_started_is_quiet(script: str, read: str) -> None:
    """The reads a timer or a notification starts: the refresh's state, the header's inbox, a
    launch that is followed, and the messages read for a notification's words."""
    assert read in _static_file(script)


@pytest.mark.parametrize(
    ("script", "read"),
    [
        ("company_research.js", "return P.reading(fetch(url, {"),
        ("company_research_slides.js", "P.reading(fetch('/api/reports/'"),
        ("settings.js", "P.reading(fetch('/api/settings'))"),
        ("methodology.js", "inserted = P.reading(fetch('/static/methodology.html'))"),
    ],
)
def test_each_view_s_own_fetch_is_counted(script: str, read: str) -> None:
    """The reads that do not go through ``getJson``: the Research tab's parts, a report's slides,
    the Settings view's values and the Methodology page's text."""
    assert read in _static_file(script)


def test_newer_news_and_the_live_prices_are_not_counted() -> None:
    """Both come by themselves: newer news after the Overview drew its stored ones, and the
    prices every few seconds."""
    company = _static_file("company.js")
    news = company[company.index("  function freshNews(") :]
    assert "reading(" not in news[: news.index("\n  }\n")]
    assert "reading(" not in _static_file("prices.js")


REPOSITORY = Path(__file__).parent.parent.parent
ARCHIVE = REPOSITORY / "docs" / "design-system" / "fairband-design-system_4.tar.gz"
MOTION = (
    "**Motion.** Almost none. Nothing animates on load and nothing eases in. Hover and focus "
    "change colour over 120ms. Past that, motion is allowed in four places and no other. The "
    "refresh layer fades in and out over 150ms. The run bar's fill eases to its new length. A "
    "figure a refresh changed takes a grey tint that fades in 1.2 seconds; a price that moved "
    "takes an arrow alone, in the colour of its move, at full strength for 2.5 seconds and then "
    "fading in 0.5, with no tint on its cell. And while the page waits for a read, a write or "
    "the drawing of a view, a 2px bar in `accent` moves along the header's lower edge; it shows "
    "only once the wait passes 0.2 seconds, so a quick one draws none. The fades and the loading "
    "bar run under the system's "
    "reduced-motion setting too: without them the reader would see no sign at all. The live box "
    "behind the Price and the Day figure of a quoted row, while live prices are shown, comes and "
    "leaves at once, with no motion. A recomputing screen shows the old figures at `ink-faint` "
    "until the new ones land; it does not spin."
)


def test_the_brand_book_allows_motion_in_four_places() -> None:
    """The founder, 2026-12-19: where the design system says no animation, "we need to change
    that as well as this leads to a bad user experience". The Motion paragraph, which said
    "Effectively none" and allowed one transition, names the four places ``CLAUDE.md`` names:
    the refresh layer's fade, the run bar's fill, the highlight of a changed figure and the
    loading bar (the Motion half of B-335)."""
    with tarfile.open(ARCHIVE, "r:gz") as archive:
        member = archive.extractfile("fairband-design-system/docs/brand-book.md")
        assert member is not None
        book = member.read().decode("utf-8")
    assert [line for line in book.splitlines() if line.startswith("**Motion.**")] == [MOTION]
    assert "Effectively none" not in book
    assert "The only transition allowed" not in book


def test_the_project_s_instructions_name_the_loading_bar_as_the_fourth_motion() -> None:
    rules = " ".join((REPOSITORY / "CLAUDE.md").read_text(encoding="utf-8").split())
    assert (
        "Motion is allowed in four places and no other (the founder, 2026-11-23 and 2026-12-19): "
        "the refresh layer's fade, the run bar's fill, the highlight of a changed figure, which "
        "on a price is an arrow in the colour of its move, shown 3 seconds (the founder, "
        "2026-11-27 and 2026-11-28), and the loading bar under the header, which shows while the "
        "page waits longer than 0.2 seconds for a read, a write or the drawing of a view. The two "
        "fades and the loading bar run under the system's reduced-motion setting too."
    ) in rules
