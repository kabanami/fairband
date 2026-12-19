"""The loading bar under the header (the founder, 2026-12-19: "there is no loading animation in
some cases when clicking between pages, this gives a very fragmented experience where the user is
unsure what is happening"; on a mockup of a spinner and of a bar he chose the bar). While a read
the page waits for is out, a thin bar in accent moves along the header's lower edge; it shows only
once the wait passes 0.2 seconds, so a quick read draws none. The page counts its reads
(``FairbandPage.reading``, ``getJson``): the bar's element, ``#wait``, shows while one is out and
hides as the last lands or fails. The reads a timer starts, the refresh's state, the header's
inbox, the live prices, a launch that is followed and newer news, are quiet: they count for
nothing. On the company page the tab asked for takes the underline at once, while the page shown
waits, faded. The real scripts run in node (``tests/web/header.mjs``,
``tests/web/company_load.mjs``); the bar's rule and each quiet read are read as text."""

import re
import tarfile
from pathlib import Path
from typing import Any

import pytest
from support.page import NODE
from support.web import _static_file
from test_company_load import FINANCIALS, LFOX, OPEN, _answer, _drive, _fail, _show, _tab
from test_header import BY_SECTOR, CURRENT, LANDED, SCREEN, STATISTICS, TICK, _trace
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
        name.strip(): value.strip()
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
    """The segment has no strength of its own; its animation, which gives it, starts 0.2 seconds
    after the element shows, so a read that lands sooner draws nothing."""
    segment = _declared(".app-wait::before")
    assert segment["opacity"] == "0"
    assert segment["background"] == "var(--accent)"
    assert segment["animation"] == "app-wait 1.15s linear 0.2s infinite"
    assert (
        "@keyframes app-wait {\n"
        "    from { opacity: 1; transform: translateX(-100%); }\n"
        "    to { opacity: 1; transform: translateX(313%); }\n"
        "  }"
    ) in INDEX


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
    "fading in 0.5, with no tint on its cell. And while the page waits for a read, a 2px bar in "
    "`accent` moves along the header's lower edge; it shows only once the wait passes 0.2 "
    "seconds, so a quick read draws none. The fades and the loading bar run under the system's "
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
        "page waits for a read longer than 0.2 seconds. The two fades and the loading bar run "
        "under the system's reduced-motion setting too."
    ) in rules
