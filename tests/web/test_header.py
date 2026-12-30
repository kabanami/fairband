"""The header and the status line under it across the views (the company page's design, the
founder's rulings of 2026-11-17). The line of the last refresh and its Details describe the whole
universe, so the Screen and the other views of many companies keep them; the company page, a page
of one company, draws neither: the header's stamp already says when the engine ran. A refresh
that runs still draws its bar there, and a notice its sentence, since the header has neither.
The header's finder stands in its right slot on every view but the Screen, whose table has a
field of its own. The menu is in the founder's order, and a group's name in Statistics opens the
Screen on its filter (spec 2026-11-23 refresh experience, 4.5 and 4.6). The page follows every
run that ends, whoever started it: it asks the refresh's state every 30 seconds while no run is
alive, and reads again what a run that ended may have changed; only a run of the whole screen
fades the panels (4.1 and 4.3), and only such a run that the page started, the reader's own
press, locks the page under the refresh layer until it ends, or until the reader keeps reading on
a long run (4.1). The bundle, app.js, finder.js, messages.js and controls.js run in node
(``tests/web/header.mjs``) on steps the test gives, and the tests read the trace."""

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from support import page_answers as answers
from support.page import BUNDLE, NODE, STATIC, classed, elements, node, text
from support.web import _component_file, _static_file

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

DRIVER = Path(__file__).parent / "header.mjs"
CURRENT = "/api/refresh/current"
LAST: dict[str, Any] = {
    "refresh": None,
    "fmpKey": True,
    "last": {
        "id": 66,
        "kind": "full",
        "symbols": None,
        "status": "done",
        "stage": "done",
        "startedAt": "2026-11-17T04:07:47+00:00",
        "finishedAt": "2026-11-17T04:26:16+00:00",
        "message": None,
        "calibration": {
            "flagged": 625,
            "flags": {"few-analysts": 659},
            "phases": {"Mature Growth": 787, "Mature Stable": 478, "unclassified": 14},
            "refused": {"data fetch failed: income-annual": 1, "no positive trailing earnings": 27},
            "total": 1569,
            "valued": 1371,
        },
    },
    "error": None,
}
LAST["shown"] = LAST["last"]  # the run the line describes: the last one, but after a moat write
# The 20 newest runs, the newest first: here the one.
LAST["recent"] = [{"id": 66, "kind": "full", "symbols": None, "status": "done"}]
RUNNING: dict[str, Any] = {
    "refresh": {
        "id": 67,
        "kind": "full",
        "symbols": None,
        "stage": "fetch",
        "done": 40,
        "failed": 0,
        "remaining": 1529,
        "current": "AAPL",
    },
    "fmpKey": True,
}
LANDED = {"do": "answer", "url": CURRENT, "status": 200, "body": LAST}
RUN_ALIVE = {"do": "answer", "url": CURRENT, "status": 200, "body": RUNNING}
LINE_END = " · 1,371 of 1,569 valued · 1 failed"
# The screen's rows, the few keys the Screen's filters read, and its first read's address.
ROWS = [
    {"ticker": "AAA", "name": "AAA Co", "sector": "Technology", "industry": "Software"},
    {"ticker": "BBB", "name": "BBB Co", "sector": "Technology", "industry": "Hardware"},
    {"ticker": "CCC", "name": "CCC Co", "sector": "Energy", "industry": "Oil"},
    {"ticker": "DDD", "name": "DDD Co", "sector": None, "industry": None},
]
SCREEN = {
    "do": "answer",
    "url": "/api/screen?sort=ticker&dir=asc&live=1",
    "status": 200,
    "body": {"rows": [row | {"phase": 4, "capBand": "Mid", "watchlists": []} for row in ROWS]},
}
# The design system's EMPTY_FILTERS: nothing narrowed.
EMPTY_FILTERS: dict[str, Any] = {
    "designation": [],
    "stance": [],
    "phase": [],
    "quality": [],
    "cap": [],
    "sector": [],
    "industry": [],
    "watchlist": [],
    "reviewedOnly": False,
    "hideExpired": False,
}
# The reader's own FIND and filters on the Screen, which a group's filter clears.
CHOSEN = {
    "do": "table",
    "query": "aa",
    "filters": EMPTY_FILTERS | {"phase": [5], "hideExpired": True},
}
# The Statistics view's read, at the live prices where the server holds them (spec 2026-11-27
# automatic refresh, 4.2).
STATISTICS = "/api/statistics?by=sector&live=1"
GROUP = {"valued": 0, "medianPriceToValue": None, "shareBelowValue": None}
BY_SECTOR = {
    "do": "answer",
    "url": STATISTICS,
    "status": 200,
    "body": {
        "by": "sector",
        "groups": [
            GROUP | {"name": "Energy", "count": 1, "filter": {"sector": ["Energy"]}},
            GROUP | {"name": "Technology", "count": 2, "filter": {"sector": ["Technology"]}},
            GROUP | {"name": "none", "count": 1, "filter": None},
        ],
    },
}


def _trace(
    steps: list[dict[str, Any]],
    storage: dict[str, str] | str | None = None,
    hidden: bool = False,
    local: dict[str, str] | str | None = None,
    extra: tuple[str, ...] = (),
    frames: bool = False,
) -> list[dict[str, Any]]:
    """The trace of ``steps`` on a page loaded with the tab's session storage ``storage``: its
    entries, as a reload finds them, ``"throws"`` where the browser refuses it, or empty; with
    ``hidden``, a page loaded in a hidden tab; with the browser's local storage ``local``, its
    entries, ``"throws"`` where the browser refuses it, or empty; with the scripts ``extra``
    loaded after controls.js, as index.html loads them (prices.js); and with ``frames``, the
    browser's frames waiting for a frame step, where without it each passes at once."""
    assert NODE is not None
    given = {
        "steps": steps,
        "storage": {} if storage is None else storage,
        "hidden": hidden,
        "frames": frames,
    }
    if local is not None:
        given["local"] = local
    scripts = ("app.js", "finder.js", "messages.js", "controls.js", *extra)
    done = subprocess.run(
        [NODE, str(DRIVER), str(BUNDLE)] + [str(STATIC / name) for name in scripts],
        input=json.dumps(given),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=60,
    )
    return list(json.loads(done.stdout))


def _show(view: str, section: str | None = None) -> dict[str, Any]:
    return {"do": "show", "view": view, "section": section}


TICK = {"do": "tick"}
RUN_66 = LAST["recent"][0]
DETAIL = "/api/companies/MGCO"  # the company page's read as it opens, MGCO shown


def _run(
    run_id: int, kind: str, symbols: list[str] | None = None, status: str = "done"
) -> dict[str, Any]:
    """One entry of the refresh state's ``recent``, as the server answers it."""
    return {"id": run_id, "kind": kind, "symbols": symbols, "status": status}


def _idle(*recent: dict[str, Any]) -> dict[str, Any]:
    """The refresh state with no run alive, after the runs ``recent``, the newest first: the last
    run is the newest of them, and the line describes run 66 (``shown``)."""
    newest = {key: recent[0][key] for key in ("id", "kind", "symbols", "status")}
    body = {
        "refresh": None,
        "fmpKey": True,
        "last": LAST["last"] | newest,
        "shown": LAST["last"],
        "error": None,
        "recent": list(recent),
    }
    return {"do": "answer", "url": CURRENT, "status": 200, "body": body}


def _alive(
    run_id: int, kind: str, symbols: list[str] | None, automatic: bool = False
) -> dict[str, Any]:
    """The refresh state while the run ``run_id`` is alive, ``automatic`` where the scheduler
    started it (spec 2026-11-27 automatic refresh, 4.1)."""
    progress = {"id": run_id, "kind": kind, "symbols": symbols, "automatic": automatic}
    body = {"refresh": RUNNING["refresh"] | progress, "fmpKey": True}
    return {"do": "answer", "url": CURRENT, "status": 200, "body": body}


def _visible(shown: bool) -> dict[str, Any]:
    return {"do": "visibility", "hidden": not shown}


def test_the_screen_keeps_the_last_refreshs_line_its_details_and_no_finder() -> None:
    [landed] = _trace([LANDED])
    assert landed["view"] == "screen"
    assert landed["status"].startswith("full done ") and landed["status"].endswith(LINE_END)
    assert landed["details"] is True and landed["run"] is False and landed["notice"] is None
    assert landed["finder"] is False
    assert landed["actions"] == ["Refresh prices", "Refresh all"]


def test_a_page_of_one_company_draws_no_last_line_and_no_details() -> None:
    """The status region stays, empty, so a run that starts is announced from a region the page
    already had; the header marks no view; back on the Screen the line and Details return."""
    _, page, screen = _trace([LANDED, _show("company", "AAPL"), _show("screen")])
    assert page["view"] == ""
    assert page["status"] == "" and page["details"] is False
    assert page["run"] is False and page["notice"] is None
    assert page["bar"] == "app-bar app-bar--bare"  # a bar that draws nothing takes no room
    assert page["finder"] is True
    assert screen["status"].endswith(LINE_END) and screen["details"] is True
    assert screen["bar"] == "app-bar"
    assert screen["finder"] is False


@pytest.mark.parametrize("view", ["statistics", "watchlists", "methodology", "settings", "inbox"])
def test_a_view_of_many_companies_keeps_the_line_and_has_the_finder(view: str) -> None:
    _, shown = _trace([LANDED, _show(view)])
    assert shown["view"] == view
    assert shown["status"].endswith(LINE_END) and shown["details"] is True
    assert shown["finder"] is True


def test_a_running_refresh_draws_its_bar_on_a_page_of_one_company() -> None:
    """The header has no bar of its own, so the run's progress and its Cancel stay where they
    are on every view."""
    _, page = _trace(
        [{"do": "answer", "url": CURRENT, "status": 200, "body": RUNNING}, _show("company", "AAPL")]
    )
    assert page["run"] is True and page["details"] is False and page["bar"] == "app-bar"
    assert page["actions"] == ["Cancel"]
    assert page["finder"] is True


def test_a_notice_still_draws_on_the_company_page_and_before_any_refresh_the_line_is_empty() -> (
    None
):
    """The refresh's state fails to load while the company page shows: its sentence is drawn
    under the header. No refresh is known, and the Screen's ``No refresh has run yet.`` is not
    this page's to say."""
    page, failed, screen = _trace(
        [
            _show("company", "AAPL"),
            {
                "do": "answer",
                "url": CURRENT,
                "status": 500,
                "body": {"detail": "the store is locked"},
            },
            _show("screen"),
        ]
    )
    assert page["status"] == "" and page["notice"] is None
    assert failed["status"] == "" and failed["bar"] == "app-bar"
    assert failed["notice"].startswith("The refresh status did not load: ")
    assert screen["status"] == "No refresh has run yet." and screen["notice"] == failed["notice"]


def _ended(status: str, message: str) -> dict[str, Any]:
    """The refresh's state after a run that did not end done: its message and no calibration."""
    last = LAST["last"] | {"status": status, "message": message, "calibration": None}
    recent = [LAST["recent"][0] | {"status": status}]
    body = LAST | {"last": last, "shown": last, "recent": recent}
    return {"do": "answer", "url": CURRENT, "status": 200, "body": body}


@pytest.mark.parametrize(
    ("status", "message"),
    [("failed", "no company was admitted"), ("cancelled", "cancelled after 40 companies")],
)
def test_a_run_that_did_not_end_done_says_so_on_a_page_of_one_company(
    status: str, message: str
) -> None:
    """The header's stamp is the latest run's finish whatever its status, and the line under the
    header is what says how the run ended. Without the line a failed or cancelled run would read
    there as a fresh one, over figures it did not renew: such a run keeps its line on the company
    page, with no Details."""
    _, page = _trace([_ended(status, message), _show("company", "AAPL")])
    assert page["status"].startswith(f"full {status} ")
    assert page["status"].endswith(" · " + message)
    assert page["details"] is False and page["bar"] == "app-bar"


def test_details_left_open_is_shut_when_the_reader_comes_back_to_the_screen() -> None:
    """The browser's Back and Forward change the view with no press and no focus to close the
    menu; the company page draws no Details, and it must not stand open on the Screen again."""
    _, opened, page, back = _trace(
        [LANDED, {"do": "details"}, _show("company", "AAPL"), _show("screen")]
    )
    assert opened["menu"] is True
    assert page["details"] is False and page["menu"] is False
    assert back["details"] is True and back["menu"] is False


def test_the_bare_bar_has_no_margins() -> None:
    page = " ".join(_static_file("index.html").split())
    assert ".app-bar--bare { margin: 0; }" in page
    assert ".app-bar--bare .app-status { margin: 0; }" in page


def test_no_page_draws_a_link_back_to_the_screen() -> None:
    """The header's Screen view is the way back from every page, and the browser's Back returns
    to the view left: the company page draws no link of its own, and the stylesheet keeps no
    rule for one."""
    for script in sorted(STATIC.glob("*.js")):
        assert "Back to the screen" not in script.read_text(encoding="utf-8"), script.name
    page = _static_file("index.html")
    assert "__back" not in page


def test_after_a_moat_write_the_line_details_and_the_stamp_stay_the_run_before() -> None:
    """A moat write values one company again, and the refresh route answers that revalue as
    ``last`` and the run before it as ``shown``. The line, Details and the header's stamp describe
    ``shown``: the last run of the whole screen (the founder, 2026-11-22)."""
    write = LAST["last"] | {
        "id": 67,
        "kind": "revalue",
        "symbols": ["MGCO"],
        "startedAt": "2026-11-17T09:00:00+00:00",
        "finishedAt": "2026-11-17T09:00:01+00:00",
        "calibration": None,
    }
    recent = [_run(67, "revalue", ["MGCO"]), *LAST["recent"]]
    body = LAST | {"last": write, "shown": LAST["last"], "recent": recent}
    [plain] = _trace([LANDED])
    [written] = _trace([{"do": "answer", "url": CURRENT, "status": 200, "body": body}])
    assert written["status"] == plain["status"]
    assert written["status"].startswith("full done ") and written["status"].endswith(LINE_END)
    assert written["details"] is True
    assert written["ran"] is not None and written["ran"] == plain["ran"]


def test_the_menu_is_in_the_founders_order() -> None:
    """Spec 2026-11-23 refresh experience, 4.6: Screen, Watchlists, Statistics, Methodology,
    Settings, Inbox, with Portfolio after Watchlists (spec 2026-12-09 portfolio, 10.1). Statistics
    is the view Groups was, at its own address (4.5)."""
    _, shown = _trace([LANDED, _show("statistics")])
    assert shown["views"] == [
        ["screen", "Screen"],
        ["watchlists", "Watchlists"],
        ["portfolio", "Portfolio"],
        ["statistics", "Statistics"],
        ["methodology", "Methodology"],
        ["settings", "Settings"],
        ["inbox", "Inbox"],
    ]
    assert (shown["view"], shown["hash"]) == ("statistics", "#statistics")


def test_the_inbox_s_address_holds_its_tab() -> None:
    """Spec 2026-11-25 owner's inbox, 7.4: #inbox/queue opens the Work queue and keeps its address;
    any other word after #inbox opens Messages and the address reads #inbox, as the Inbox entry
    does; a view opened from the header writes the tab it names."""
    trace = _trace(
        [
            {"do": "hash", "hash": "#inbox/queue"},
            {"do": "hash", "hash": "#inbox/zzz"},
            {"do": "show", "view": "inbox"},
            {"do": "show", "view": "inbox", "section": "queue"},
        ]
    )
    assert [t["hash"] for t in trace] == ["#inbox/queue", "#inbox", "#inbox", "#inbox/queue"]
    assert {t["view"] for t in trace} == {"inbox"}


def test_the_old_groups_address_opens_statistics() -> None:
    """4.5: a bookmark or a link to #groups opens Statistics, which reads its groups, and the
    address is put right."""
    opened, read = _trace([{"do": "hash", "hash": "#groups"}, BY_SECTOR])
    assert (opened["view"], opened["hash"]) == ("statistics", "#statistics")
    assert [name for name, _ in read["statistics"]] == ["Energy", "Technology", "none"]


def test_a_group_s_name_opens_the_screen_on_its_filter() -> None:
    """4.5: FairbandPage.filterScreen opens the Screen with the group's filter over the empty
    filters, the reader's other filters and FIND cleared. An industry comes with its sectors; one
    the chosen sectors' rows do not list goes, as the Filters menu drops it (listedFilters)."""
    loaded, chosen, _, technology, software, unlisted = _trace(
        [
            SCREEN,
            CHOSEN,
            _show("statistics"),
            {"do": "filter", "filter": {"sector": ["Technology"]}},
            {"do": "filter", "filter": {"sector": ["Technology"], "industry": ["Software"]}},
            {"do": "filter", "filter": {"sector": ["Energy"], "industry": ["Software"]}},
        ]
    )
    assert (loaded["find"], loaded["filters"]) == ("", EMPTY_FILTERS)
    assert (chosen["find"], chosen["filters"]) == ("aa", CHOSEN["filters"])
    assert (technology["view"], technology["hash"]) == ("screen", "")
    assert technology["find"] == ""
    assert technology["filters"] == EMPTY_FILTERS | {"sector": ["Technology"]}
    assert software["filters"] == EMPTY_FILTERS | {
        "sector": ["Technology"],
        "industry": ["Software"],
    }
    assert unlisted["filters"] == EMPTY_FILTERS | {"sector": ["Energy"]}


def test_a_group_s_name_is_a_link_and_none_is_plain_text() -> None:
    """4.5: each name with a filter is a link to the page's own path, whose press stays on the
    page and opens the Screen on the group; ``none`` has no filter and is plain text."""
    *_, read, followed = _trace(
        [SCREEN, CHOSEN, _show("statistics"), BY_SECTOR, {"do": "follow", "name": "Technology"}]
    )
    assert read["statistics"] == [["Energy", "/"], ["Technology", "/"], ["none", None]]
    assert followed["prevented"] is True
    assert (followed["view"], followed["find"]) == ("screen", "")
    assert followed["filters"] == EMPTY_FILTERS | {"sector": ["Technology"]}


def test_a_group_s_name_opens_the_screen_at_its_top() -> None:
    """4.5: the Screen opens on a group's filter at its top, wherever the reader left it: the
    place kept as the watchlist page took the table, which the Screen's table takes back as it
    mounts again, and the place the browser keeps on the scroller while Statistics hides the
    Screen both go to 0."""
    technology = {"do": "filter", "filter": {"sector": ["Technology"]}}
    down = {"do": "scroll", "top": 5000}
    *_, left, _, _, opened = _trace(
        [SCREEN, down, _show("watchlists"), _show("statistics"), technology]
    )
    assert (left["top"], left["scrolled"]) == (0, 5000)
    assert (opened["view"], opened["top"], opened["scrolled"]) == ("screen", 0, 0)
    *_, opened = _trace([SCREEN, down, _show("statistics"), technology])
    assert (opened["view"], opened["top"], opened["scrolled"]) == ("screen", 0, 0)


def test_a_run_the_page_did_not_start_is_followed() -> None:
    """An agent's research revalues its company after a scoped refresh of it, and neither run is
    alive at any of the page's reads. The page asks every 30 seconds while no run is alive; an
    answer with runs newer than the one its rows were read under reads the rows again, and the
    next, with none newer, reads nothing (spec 2026-11-23 refresh experience, 4.3). A run of
    named companies fades nothing (4.1)."""
    ended = _idle(_run(68, "revalue", ["MSCO"]), _run(67, "scoped", ["MSCO"]), RUN_66)
    landed, asked, followed, _, again = _trace([LANDED, TICK, ended, TICK, ended])
    assert (landed["reads"], landed["waits"]) == ([], [30000])
    assert asked["reads"] == [CURRENT]
    assert (followed["reads"], followed["waits"]) == ([SCREEN["url"]], [30000])
    assert followed["run"] is False and followed["recomputing"] is False
    assert again["reads"] == []


def test_the_first_answer_follows_no_run() -> None:
    """The rows the page reads as it loads already hold the runs that ended before: its first
    answer only sets the run they were read under."""
    ended = _idle(_run(68, "revalue", ["MSCO"]), _run(67, "price"), RUN_66)
    first, _, second = _trace([ended, TICK, ended])
    assert (first["reads"], first["waits"]) == ([], [30000])
    assert second["reads"] == []


def test_a_run_alive_as_the_page_loads_is_followed_at_its_end() -> None:
    *_, ended = _trace([RUN_ALIVE, TICK, _idle(_run(67, "full"), RUN_66)])
    assert ended["reads"] == [SCREEN["url"]]


def test_the_statistics_are_read_again_where_that_view_shows() -> None:
    *_, followed = _trace([LANDED, _show("statistics"), TICK, _idle(_run(67, "price"), RUN_66)])
    assert followed["reads"] == [SCREEN["url"], STATISTICS]


def test_a_company_page_is_read_again_only_for_its_own_company() -> None:
    """4.3: a run covers the company page's company where it names it or is a run of the whole
    screen; a page whose company the run did not cover is left as it is, so a reader is not
    moved. The rows are read again all the same."""
    other = _run(67, "scoped", ["MSCO"])
    own = _run(68, "revalue", ["MGCO"])
    whole = _run(69, "price")
    _, page, _, after_other, _, after_own, _, after_whole = _trace(
        [
            LANDED,
            _show("company", "MGCO"),
            TICK,
            _idle(other, RUN_66),
            TICK,
            _idle(own, other, RUN_66),
            TICK,
            _idle(whole, own, other, RUN_66),
        ]
    )
    assert page["reads"] == [DETAIL]
    assert after_other["reads"] == [SCREEN["url"]]
    assert after_own["reads"] == [SCREEN["url"], DETAIL]
    assert after_whole["reads"] == [SCREEN["url"], DETAIL]


@pytest.mark.parametrize(("kind", "symbols"), [("scoped", ["MSCO"]), ("revalue", ["MGCO"])])
def test_a_run_of_named_companies_fades_nothing(kind: str, symbols: list[str]) -> None:
    """4.1: a scoped refresh and a revalue of named companies (an agent's, a moat write's) fade
    no panel. The run bar and Cancel stand as for any run, and the page asks every 2 seconds
    while it is alive, then every 30 again."""
    *_, alive, _, ended = _trace(
        [LANDED, TICK, _alive(67, kind, symbols), TICK, _idle(_run(67, kind, symbols), RUN_66)]
    )
    assert alive["run"] is True and alive["actions"] == ["Cancel"]
    assert (alive["recomputing"], alive["waits"]) == (False, [2000])
    assert (ended["reads"], ended["waits"]) == ([SCREEN["url"]], [30000])


@pytest.mark.parametrize("kind", ["price", "full", "revalue"])
def test_a_run_of_the_whole_screen_fades_the_panels_until_it_ends(kind: str) -> None:
    *_, alive, _, ended = _trace(
        [LANDED, TICK, _alive(67, kind, None), TICK, _idle(_run(67, kind), RUN_66)]
    )
    assert alive["recomputing"] is True and alive["run"] is True
    assert ended["recomputing"] is False and ended["reads"] == [SCREEN["url"]]


def test_a_hidden_page_does_not_ask_and_asks_at_once_when_shown() -> None:
    """4.3: no read of the refresh's state while the page is hidden (the inbox's read runs on,
    tests/web/test_messages.py); shown again, it reads at once, the refresh's state and the
    Inbox's count, and the 30-second cycle runs again from the answer."""
    _, hidden, ticked, shown, landed = _trace(
        [LANDED, _visible(False), TICK, _visible(True), LANDED]
    )
    assert (hidden["reads"], hidden["waits"]) == ([], [30000])
    assert (ticked["reads"], ticked["waits"]) == ([], [])
    assert shown["reads"] == [CURRENT, "/api/inbox"]
    assert landed["waits"] == [30000]


def test_a_page_loaded_hidden_asks_once_at_load() -> None:
    """A page loaded in a hidden tab (a browser restores its background tabs hidden) asks for the
    refresh's state once as it loads, so it knows the run its rows were read under; the later
    reads of it wait for it to show (4.3). A run that ends while it is still hidden is followed
    when it shows: its rows are read again."""
    landed, ticked, shown, followed = _trace(
        [LANDED, TICK, _visible(True), _idle(_run(67, "price"), RUN_66)], hidden=True
    )
    assert landed["waits"] == [30000]
    assert (ticked["reads"], ticked["waits"]) == ([], [])
    assert shown["reads"] == [CURRENT, "/api/inbox"]
    assert followed["reads"] == [SCREEN["url"]]


@pytest.mark.parametrize(("seen", "missing"), [(10, True), (20, False)])
def test_runs_past_the_list_read_everything_again(seen: int, missing: bool) -> None:
    """4.3, and the plan's review focus 2: ``recent`` holds the 20 newest runs. Read under run
    10, the page finds runs 40 to 21, each naming another company than the one it shows: runs 11
    to 20 are missing and may have covered it, so they are followed as one run of the whole
    screen, and the company page is read again. Read under run 20, none is missing."""
    named = [_run(run_id, "scoped", ["MSCO"]) for run_id in range(40, 20, -1)]
    *_, followed = _trace(
        [_idle(_run(seen, "full")), _show("company", "MGCO"), TICK, _idle(*named)]
    )
    assert followed["reads"] == [SCREEN["url"], *([DETAIL] if missing else [])]


@pytest.mark.parametrize("at_load", [True, False])
def test_a_run_another_process_runs_is_followed_at_its_end(at_load: bool) -> None:
    """A run of the command-line tool, in another process, has no progress on the server: the
    state answers no run alive, and the run's entry in ``recent`` says ``running``. Such an entry
    is not followed, nor passed: it reads nothing, draws no bar, fades nothing and locks nothing
    (4.1: the layer is for a run the server reports alive), and the next answer, where it is done,
    reads the Screen again; so too where it ran as the page loaded."""
    running = _idle(_run(67, "full", status="running"), RUN_66)
    ended = _idle(_run(67, "full"), RUN_66)
    *_, during, _, after = _trace(
        [running, TICK, ended] if at_load else [LANDED, TICK, running, TICK, ended]
    )
    assert during["reads"] == [] and during["run"] is False and during["recomputing"] is False
    assert during["layer"]["on"] is False and during["inert"] == [False] * 4
    assert after["reads"] == [SCREEN["url"]]


SCREEN_URL = SCREEN["url"]
MANY = 1546  # the screen's rows in the count's tests, past a thousand


def _rows(moved: int = 0, revalued: int = 0) -> list[dict[str, Any]]:
    """The screen's ``MANY`` rows, the first ``moved`` a dollar dearer than at the start and the
    first ``revalued`` a dollar more valuable."""
    return [
        {
            "ticker": f"T{n:04d}",
            "name": f"T{n:04d} Co",
            "price": 11.0 if n < moved else 10.0,
            "fairValue": 21.0 if n < revalued else 20.0,
            "watchlists": [],
        }
        for n in range(MANY)
    ]


def _screen(rows: list[dict[str, Any]], url: str = SCREEN_URL) -> dict[str, Any]:
    return {"do": "answer", "url": url, "status": 200, "body": {"rows": rows}}


def _ended_run(kind: str, symbols: list[str] | None, status: str) -> dict[str, Any]:
    """The refresh's state after run 67 ended: the line describes it, a price refresh with its
    repriced count, a full refresh or a revalue with the calibration of run 66, a run that did
    not end done with its message."""
    calibration: dict[str, Any] | None = LAST["last"]["calibration"]
    if kind == "price":
        calibration = {"repriced": MANY, "total": MANY, "failed": 0, "skipped": 0}
    if status != "done" or symbols is not None:
        calibration = None
    last = LAST["last"] | {
        "id": 67,
        "kind": kind,
        "symbols": symbols,
        "status": status,
        "calibration": calibration,
        "message": None if status == "done" else "no company was admitted",
    }
    recent = [_run(67, kind, symbols, status), RUN_66]
    body = LAST | {"last": last, "shown": last, "recent": recent}
    return {"do": "answer", "url": CURRENT, "status": 200, "body": body}


@pytest.mark.parametrize(
    ("kind", "symbols", "status", "moved", "revalued", "words"),
    [
        ("price", None, "done", MANY, 0, "1,546 prices changed"),
        ("full", None, "done", MANY, 37, "1,546 prices changed, 37 values changed"),
        ("revalue", None, "done", 0, 1, "1 value changed"),
        ("price", None, "done", 0, 0, "no price changed"),
        ("full", None, "done", 0, 0, "no figure changed"),
        ("scoped", ["T0000"], "done", 1, 0, None),
        ("full", None, "failed", MANY, 0, None),
    ],
)
def test_a_whole_run_that_ended_done_adds_its_count(
    kind: str,
    symbols: list[str] | None,
    status: str,
    moved: int,
    revalued: int,
    words: str | None,
) -> None:
    """4.2: after a run of the whole screen that ended done, the status line counts what the
    page's own comparison found, in the tint the changed cells take; a price refresh that moved
    nothing says no price changed. A run of named companies and a run that did not end done add
    no sentence. The count's words stand after the marks are taken off (MARK_MS), until the next
    run; its tint goes with the marks, so it plays once: drawn again, back from the company page,
    which draws no line, the count has none."""
    *_, landed, ticked, page, back = _trace(
        [
            LANDED,
            _screen(_rows()),
            TICK,
            _ended_run(kind, symbols, status),
            _screen(_rows(moved, revalued)),
            TICK,
            _show("company", "MGCO"),
            _show("screen"),
        ]
    )
    assert page["changes"] is None
    for step in (landed, ticked, back):
        if words is None:
            assert step["changes"] is None and step["tinted"] is None
            assert "changed" not in step["status"]
        else:
            assert step["status"].endswith(" · " + words)
            assert step["changes"] == words
    if words is not None:
        assert (landed["tinted"], ticked["tinted"], back["tinted"]) == (True, False, False)


def test_the_rows_a_run_changed_are_marked_until_the_marks_are_taken_off() -> None:
    """4.2: the rows that land after a run ended are marked against those the page held, by
    ticker, a new row not at all; 3.1 seconds on (MARK_MS), past the arrow's 3 (spec 2026-11-27
    automatic refresh, 4.6 point 3; the founder, 2026-11-28), the marks are taken off in one
    draw. A read of the rows that is not a run's end (a sort) marks nothing."""
    before = [{"ticker": t, "price": 10.0, "watchlists": []} for t in ("AAA", "BBB")]
    after = [
        {"ticker": "AAA", "price": 10.0, "watchlists": []},
        {"ticker": "BBB", "price": 9.0, "watchlists": []},
        {"ticker": "CCC", "price": 30.0, "watchlists": []},
    ]
    dearer = [row | {"price": row["price"] + 1} for row in after]
    desc = "/api/screen?sort=ticker&dir=desc&live=1"
    *_, landed, ticked, _, sorted_ = _trace(
        [
            LANDED,
            _screen(before),
            TICK,
            _idle(_run(67, "price"), RUN_66),
            _screen(after),
            TICK,
            {"do": "sort", "column": "ticker"},
            _screen(dearer, desc),
        ]
    )
    assert landed["marked"] == [["BBB", -1]]
    assert landed["waits"] == [30000, 3100, 3100]  # the marks, then the count's tint
    assert ticked["marked"] == [] and ticked["waits"] == []
    assert sorted_["marked"] == [] and sorted_["waits"] == []


PRICED = [{"ticker": t, "price": 10.0, "watchlists": []} for t in ("AAA", "BBB", "CCC")]
DESC = "/api/screen?sort=ticker&dir=desc&live=1"


def _priced(**prices: float) -> list[dict[str, Any]]:
    """The three rows of PRICED, newest sort first (ticker desc), with ``prices`` over theirs."""
    return [row | {"price": prices.get(row["ticker"], row["price"])} for row in PRICED[::-1]]


def test_a_run_s_end_marks_against_the_rows_from_before_the_run() -> None:
    """4.2, the final review's round: a read of the rows in a run's middle (here a sort, which
    Keep reading or a run the page did not start leaves open, as does a watchlist write) brings in
    rows the run already rewrote. The end marks and counts against the rows the page held as the
    run was first seen alive (FairbandPage.baseline), not against those, so the count is the
    run's whole."""
    *_, middle, _, _, landed = _trace(
        [
            LANDED,
            _screen(PRICED),
            TICK,
            _alive(67, "price", None),
            {"do": "sort", "column": "ticker"},
            _screen(_priced(BBB=9.0), DESC),
            TICK,
            _ended_run("price", None, "done"),
            _screen(_priced(BBB=9.0, CCC=12.0), DESC),
        ]
    )
    assert middle["marked"] == []
    assert landed["marked"] == [["CCC", 1], ["BBB", -1]]
    assert landed["changes"] == "2 prices changed"


def test_a_read_started_just_after_a_run_s_end_lands_marked() -> None:
    """A read of the rows started in the moment between a run's end and its rows landing (a sort)
    overtakes the marked read, whose answer is dropped: the mark is handed on, so the rows that
    land are marked, with the count."""
    *_, ended, _, dropped, landed = _trace(
        [
            LANDED,
            _screen(PRICED),
            TICK,
            _ended_run("price", None, "done"),
            {"do": "sort", "column": "ticker"},
            _screen(PRICED, SCREEN_URL),
            _screen(_priced(BBB=9.0, CCC=12.0), DESC),
        ]
    )
    assert ended["reads"] == [SCREEN_URL]
    assert dropped["marked"] == [] and dropped["changes"] is None
    assert landed["marked"] == [["CCC", 1], ["BBB", -1]]
    assert landed["changes"] == "2 prices changed"


def test_the_list_s_own_read_marks_its_rows() -> None:
    """The watchlist page reads its rows in its own sort where it differs from the Screen's (spec
    2026-11-22 7.1): that read, after a run ended, marks them the same way."""
    lists = [{"id": 1, "name": "Core", "symbols": [{"symbol": "AAA"}, {"symbol": "BBB"}]}]
    before = [{"ticker": t, "price": 10.0, "watchlists": [1]} for t in ("BBB", "AAA")]
    after = [
        {"ticker": "BBB", "price": 12.0, "watchlists": [1]},
        {"ticker": "AAA", "price": 10.0, "watchlists": [1]},
    ]
    desc = "/api/screen?sort=ticker&dir=desc&live=1"
    trace = _trace(
        [
            LANDED,
            _screen(list(reversed(before))),
            {"do": "answer", "url": "/api/watchlists", "status": 200, "body": lists},
            _show("watchlists"),
            {"do": "list", "id": 1},
            {"do": "sort", "column": "ticker"},
            _screen(before, desc),
            TICK,
            _idle(_run(67, "price"), RUN_66),
            _screen(after, desc),
            TICK,
        ]
    )
    sorted_, landed, ticked = trace[6], trace[9], trace[10]
    assert sorted_["reads"] == [] and sorted_["marked"] == []
    assert trace[8]["reads"] == [SCREEN_URL, desc]
    assert landed["marked"] == [["BBB", 1]]
    assert ticked["marked"] == []


def test_a_failed_read_asks_again_on_the_cycle_and_says_when() -> None:
    """A read of the refresh's state that fails is asked again all the same: in 30 seconds with
    no run alive, in 2 while one is."""
    failed = {"do": "answer", "url": CURRENT, "status": 500, "body": {"detail": "locked"}}
    idle, _, _, _, alive = _trace([failed, TICK, RUN_ALIVE, TICK, failed])
    assert idle["waits"] == [30000]
    assert idle["notice"].endswith(". The page asks again every 30 seconds.")
    assert alive["waits"] == [2000]
    assert alive["notice"].endswith(". The page asks again every 2 seconds.")


# The live prices (spec 2026-11-27 automatic refresh, 4.2 and 4.6 points 3, 4, 8 and 14): prices.js,
# loaded after controls.js as index.html loads it, asks the server's prices on a cycle of its own.
PRICES_JS = ("prices.js",)
PRICES = "/api/prices"
PRICED_AT = "2026-11-25T15:00:00+00:00"  # the time the server read the prices
SESSION_DAY = "2026-11-25"


def _prices(
    live: bool = True, prices: dict[str, list[float]] | None = None, interval: int = 10
) -> dict[str, Any]:
    """The oldest ask of the prices in flight answers: with ``live``, the server's read at
    PRICED_AT, ``prices`` each [price, change], BBB 50 cents down at $9.50 where none are given;
    without, no live prices and none given. The page asks again ``interval`` seconds on."""
    quotes = ({"BBB": [9.5, -0.5]} if prices is None else prices) if live else {}
    body = {
        "live": live,
        "at": PRICED_AT if live else None,
        "day": SESSION_DAY if live else None,
        "interval": interval,
        "prices": quotes,
    }
    return {"do": "answer", "url": PRICES, "status": 200, "body": body}


def test_the_page_asks_for_prices_every_interval_and_never_while_hidden() -> None:
    """4.2: the page asks the server's prices as it loads, then the interval after each answer
    landed, never while it is hidden and at once as it shows again. An answer marks each price
    that moved, in its move's direction, and nothing else, and moves no count (4.6 point 3); a
    price that did not move is not marked again."""
    trace = _trace(
        [
            LANDED,
            _screen(PRICED),
            _prices(),
            TICK,
            _prices(),
            _visible(False),
            TICK,
            _visible(True),
        ],
        extra=PRICES_JS,
    )
    landed = trace[2]
    assert landed["marked"] == [["BBB", -1]]
    assert landed["rows"] == [["AAA", 10.0], ["BBB", 9.5], ["CCC", 10.0]]
    assert 10000 in landed["waits"]
    assert landed["changes"] is None  # no count moved
    assert PRICES in trace[3]["reads"]  # the tick asked again
    assert trace[3]["marked"] == []  # the marks came off
    assert trace[4]["marked"] == [] and 10000 in trace[5]["waits"]  # the next ask is set
    assert PRICES not in trace[6]["reads"]  # hidden: the tick asked nothing
    assert PRICES in trace[7]["reads"]  # shown again: asked at once


@pytest.mark.parametrize(
    "body",
    [
        {"live": True, "at": None, "day": None, "interval": 10, "prices": {}},  # no read yet
        {"live": False, "at": None, "day": None, "interval": 10, "prices": {}},  # none run
    ],
)
def test_live_with_no_price_yet_blanks_nothing(body: dict[str, Any]) -> None:
    """A server restarted inside a session holds no price until its first read, and a server with
    no live prices gives none: either answer leaves the rows as their read gave them and marks
    nothing, and the page asks again on the interval."""
    *_, landed = _trace(
        [LANDED, _screen(PRICED), {"do": "answer", "url": PRICES, "status": 200, "body": body}],
        extra=PRICES_JS,
    )
    assert landed["rows"] == [["AAA", 10.0], ["BBB", 10.0], ["CCC", 10.0]]
    assert landed["marked"] == [] and 3100 not in landed["waits"]
    assert 10000 in landed["waits"]


def test_an_answer_that_turns_live_prices_off_reads_the_rows_again_once() -> None:
    """4.2, the final review: once the day's record is stored, or the switch is turned off, an
    answer turns live prices off after one that had them on. The page reads its rows again once,
    so the Screen, the drawer and the company page's head show the record, and the header shows
    Refresh prices again; a second answer with live prices off reads nothing more, and a first
    answer with none reads nothing."""
    trace = _trace(
        [
            LANDED,
            _screen(PRICED),
            _prices(live=True),
            TICK,
            _prices(live=False),
            _screen(PRICED),
            TICK,
            _prices(live=False),
        ],
        extra=PRICES_JS,
    )
    live, off, landed, again = trace[2], trace[4], trace[5], trace[7]
    assert SCREEN_URL not in live["reads"] and live["rows"][1] == ["BBB", 9.5]
    assert off["reads"] == [SCREEN_URL]
    assert landed["rows"] == [["AAA", 10.0], ["BBB", 10.0], ["CCC", 10.0]]
    assert landed["actions"] == ["Refresh prices", "Refresh all"]
    assert again["reads"] == []
    *_, none = _trace([LANDED, _screen(PRICED), _prices(live=False)], extra=PRICES_JS)
    assert none["reads"] == []


def test_a_failed_ask_is_tried_again_after_the_last_interval_known() -> None:
    """An ask that fails is asked again all the same: 10 seconds on before any answer gave an
    interval, else the last one given."""
    failed = {"do": "answer", "url": PRICES, "status": 500, "body": {"detail": "boom"}}
    first, asked, _, _, later = _trace(
        [failed, TICK, _prices(interval=30), TICK, failed], extra=PRICES_JS
    )
    assert first["waits"] == [10000]
    assert asked["reads"] == [PRICES]
    assert later["waits"] == [30000]


def test_a_price_update_moves_the_baseline_of_a_run_s_marks() -> None:
    """4.6 point 14: a price update in a run's middle moves the rows the run's end is marked and
    counted against, so the end marks what the run changed against the figures last shown, live
    ones included: BBB's $9.50 was shown already, CCC's $12 was not."""
    *_, during, _, _, landed = _trace(
        [
            LANDED,
            _screen(PRICED),
            TICK,
            _alive(67, "price", None),
            _prices(),
            TICK,
            _ended_run("price", None, "done"),
            _screen(
                [
                    {"ticker": "AAA", "price": 10.0, "watchlists": []},
                    {"ticker": "BBB", "price": 9.5, "watchlists": []},
                    {"ticker": "CCC", "price": 12.0, "watchlists": []},
                ]
            ),
        ],
        extra=PRICES_JS,
    )
    assert during["marked"] == [["BBB", -1]] and during["changes"] is None
    assert landed["marked"] == [["CCC", 1]]
    assert landed["changes"] == "1 price changed"


EARLIER = "2026-11-25T14:59:50+00:00"  # a read of the server's before PRICED_AT


def _screen_at(rows: list[dict[str, Any]], at: str | None, url: str = SCREEN_URL) -> dict[str, Any]:
    """The oldest read of the rows in flight to ``url`` answers ``rows``, served at the held
    prices the server read at ``at`` (``pricesAt``; null where it used none)."""
    return {"do": "answer", "url": url, "status": 200, "body": {"rows": rows, "pricesAt": at}}


def test_a_read_that_lands_after_a_newer_price_answer_shows_its_prices() -> None:
    """4.2, the final review: a read of the rows set off before a price answer and landing after
    it, served at the older prices the server held, shows the answer's prices and marks nothing,
    so the next answer at the same prices marks nothing either. A read served at no held prices,
    the records, lands as it is."""
    trace = _trace(
        [
            LANDED,
            _screen(PRICED),
            {"do": "sort", "column": "ticker"},
            _prices(),
            _screen_at(_priced(), EARLIER, DESC),
            TICK,
            _prices(),
            {"do": "sort", "column": "ticker"},
            _screen_at(PRICED, None),
        ],
        extra=PRICES_JS,
    )
    landed, again, records = trace[4], trace[6], trace[8]
    assert landed["rows"] == [["CCC", 10.0], ["BBB", 9.5], ["AAA", 10.0]]
    assert landed["marked"] == []
    assert again["rows"] == landed["rows"] and again["marked"] == []
    assert records["rows"] == [["AAA", 10.0], ["BBB", 10.0], ["CCC", 10.0]]


def test_a_run_s_end_read_at_older_prices_counts_no_price_the_run_did_not_move() -> None:
    """The final review: a Revalue pressed in the session ends with a read of the rows at the
    server's held prices, older than the page's last answer, which moved the baseline already.
    Laid with that answer, the rows count the value the run moved and no price."""
    valued = [{"ticker": t, "price": 10.0, "fairValue": 20.0, "watchlists": []} for t in "ABC"]
    revalued = [row | {"fairValue": 21.0} if row["ticker"] == "C" else row for row in valued]
    *_, landed = _trace(
        [
            LANDED,
            _screen(valued),
            TICK,
            _alive(67, "revalue", None),
            _prices(prices={"B": [9.5, -0.5]}),
            TICK,
            _ended_run("revalue", None, "done"),
            _screen_at(revalued, EARLIER),
        ],
        extra=PRICES_JS,
    )
    assert landed["rows"] == [["A", 10.0], ["B", 9.5], ["C", 10.0]]
    assert landed["marked"] == [["C", None]]
    assert landed["changes"] == "1 value changed"


LATER = "2026-11-25T15:00:10+00:00"  # a read of the server's after PRICED_AT
VALUED = [{"ticker": t, "price": 10.0, "fairValue": 20.0, "watchlists": []} for t in "ABC"]


def _newer(revalued: bool) -> list[dict[str, Any]]:
    """VALUED as a run's end reads them at the server's newer prices: B at $9.40 by a live move,
    and with ``revalued`` C a dollar more valuable by the run."""
    moved = {"B": {"price": 9.4}, "C": {"fairValue": 21.0} if revalued else {}}
    return [row | moved.get(row["ticker"], {}) for row in VALUED]


def _revalue_ends_at(rows: list[dict[str, Any]], answered: bool = True) -> dict[str, Any]:
    """The Screen after a revalue seen alive, with B's live $9.50 answered where ``answered``, ends
    with a read of ``rows`` served at the server's prices read at LATER."""
    priced = [_prices(prices={"B": [9.5, -0.5]}), TICK] if answered else [TICK]
    *_, landed = _trace(
        [
            LANDED,
            _screen(VALUED),
            TICK,
            _alive(67, "revalue", None),
            *priced,
            _ended_run("revalue", None, "done"),
            _screen_at(rows, LATER),
        ],
        extra=PRICES_JS,
    )
    return landed


@pytest.mark.parametrize(
    ("revalued", "marked", "changes"),
    [(False, [], "no figure changed"), (True, [["C", None]], "1 value changed")],
    ids=["a-price-moved", "a-price-moved-and-a-value-changed"],
)
def test_a_run_s_end_read_at_newer_prices_counts_no_live_move(
    revalued: bool, marked: list[list[Any]], changes: str
) -> None:
    """The final review's second round: the server reads its prices ahead of the answers it
    gives, so a run's end read can be served at live prices newer than the page's last answer.
    The baseline is first re-priced at the landing rows' prices: B's live move from $9.50 to
    $9.40 is neither marked nor counted, and a value the run changed still is."""
    landed = _revalue_ends_at(_newer(revalued))
    assert landed["rows"] == [["A", 10.0], ["B", 9.4], ["C", 10.0]]
    assert landed["marked"] == marked
    assert landed["changes"] == changes


def test_a_run_s_end_read_at_live_prices_before_any_answer_counts_no_live_move() -> None:
    """The page holds no price answer yet, and the run's end read is served at live prices: B's
    move from its record's $10.00 is a live one, neither marked nor counted."""
    landed = _revalue_ends_at(_newer(False), answered=False)
    assert landed["rows"] == [["A", 10.0], ["B", 9.4], ["C", 10.0]]
    assert landed["marked"] == [] and landed["changes"] == "no figure changed"


def test_the_day_s_record_read_at_no_held_prices_counts_the_prices_it_changed() -> None:
    """4.6 point 14: the day's record ends with a read of the records (no held prices, a null
    pricesAt), which is no live move: the closes that differ from the last answer are marked and
    counted, as before."""
    record = [row | {"price": {"B": 9.45, "C": 10.2}.get(row["ticker"], 10.0)} for row in VALUED]
    *_, landed = _trace(
        [
            LANDED,
            _screen(VALUED),
            TICK,
            _alive(67, "price", None, automatic=True),
            _prices(prices={"B": [9.5, -0.5]}),
            TICK,
            _ended_run("price", None, "done"),
            _screen_at(record, None),
        ],
        extra=PRICES_JS,
    )
    assert landed["rows"] == [["A", 10.0], ["B", 9.45], ["C", 10.2]]
    assert landed["marked"] == [["B", -1], ["C", 1]]
    assert landed["changes"] == "2 prices changed"


def test_the_list_s_own_read_at_a_run_s_end_at_newer_prices_marks_no_live_move() -> None:
    """The watchlist page's own read at a run's end takes the same rule: served at live prices
    newer than the page's last answer, its rows are marked against the rows held re-priced at
    theirs, so BBB's live move from $9.50 to $9.40 marks nothing."""
    lists = [{"id": 1, "name": "Core", "symbols": [{"symbol": "AAA"}, {"symbol": "BBB"}]}]
    rows = [{"ticker": t, "price": 10.0, "watchlists": [1]} for t in ("BBB", "AAA")]
    newer = [row | {"price": 9.4} if row["ticker"] == "BBB" else row for row in rows]
    trace = _trace(
        [
            LANDED,
            _screen(rows[::-1]),
            {"do": "answer", "url": "/api/watchlists", "status": 200, "body": lists},
            _show("watchlists"),
            {"do": "list", "id": 1},
            {"do": "sort", "column": "ticker"},
            _screen(rows, DESC),
            _prices(prices={"BBB": [9.5, -0.5]}),
            TICK,
            _idle(_run(67, "revalue"), RUN_66),
            _screen_at(newer, LATER, DESC),
        ],
        extra=PRICES_JS,
    )
    priced, ended, landed = trace[7], trace[9], trace[10]
    assert priced["rows"] == [["BBB", 9.5], ["AAA", 10.0]]
    assert DESC in ended["reads"]
    assert landed["rows"] == [["BBB", 9.4], ["AAA", 10.0]]
    assert landed["marked"] == []


@pytest.mark.parametrize(
    ("sorts", "url", "order"),
    [
        (0, SCREEN["url"], ["AAA", "BBB", "CCC"]),  # by ticker: as the read gave them
        (1, "/api/screen?sort=price&dir=asc&live=1", ["BBB", "CCC", "AAA"]),
        (2, "/api/screen?sort=price&dir=desc&live=1", ["AAA", "CCC", "BBB"]),
    ],
)
def test_a_table_sorted_by_the_price_takes_its_new_order(
    sorts: int, url: str, order: list[str]
) -> None:
    """4.6 point 8: where the table is sorted by a column that follows the price, each row takes
    its new place at the update, by the server's rule; by another column the rows stay where the
    read put them."""
    moved = {"AAA": [12.0, 2.0], "BBB": [9.0, -1.0], "CCC": [11.0, 1.0]}
    sorted_ = (
        ([{"do": "sort", "column": "price"}] * sorts + [_screen(PRICED, url)]) if sorts else []
    )
    *_, landed = _trace([LANDED, _screen(PRICED), *sorted_, _prices(prices=moved)], extra=PRICES_JS)
    assert [ticker for ticker, _ in landed["rows"]] == order
    assert dict(landed["marked"]) == {"AAA": 1, "BBB": -1, "CCC": 1}


def test_the_list_s_own_rows_follow_the_prices() -> None:
    """The watchlist page's list in a sort of its own holds rows of its own (spec 2026-11-22 7.1):
    an update lays the prices on them too."""
    lists = [{"id": 1, "name": "Core", "symbols": [{"symbol": "AAA"}, {"symbol": "BBB"}]}]
    rows = [{"ticker": t, "price": 10.0, "watchlists": [1]} for t in ("AAA", "BBB")]
    *_, own, landed = _trace(
        [
            LANDED,
            _screen(rows),
            {"do": "answer", "url": "/api/watchlists", "status": 200, "body": lists},
            _show("watchlists"),
            {"do": "list", "id": 1},
            {"do": "sort", "column": "ticker"},
            _screen(rows[::-1], DESC),
            _prices(),
        ],
        extra=PRICES_JS,
    )
    assert own["rows"] == [["BBB", 10.0], ["AAA", 10.0]]
    assert landed["rows"] == [["BBB", 9.5], ["AAA", 10.0]]
    assert landed["marked"] == [["BBB", -1]]


# The live box (spec 2026-11-27 automatic refresh, 4.6 point 11; the founder, 2026-11-28: "I want
# the price and day columns to be highlighted during trading, and the highlight going away after
# the close"): while the page's last price answer has live prices on, each row it quoted carries
# livePrice, which ScreenTable draws as a grey box behind the Price and the Day figure.


def test_a_live_answer_puts_each_row_it_quoted_on_the_box() -> None:
    """Every row the answer quoted carries livePrice, AAA too, whose price did not move, from the
    moment the answer lands; CCC, which it gave no quote, keeps its record's price and carries
    none. The key stays as the marks come off. A later answer that quotes BBB alone leaves AAA
    off the box: the box follows the last answer."""
    trace = _trace(
        [
            LANDED,
            _screen(PRICED),
            _prices(prices={"AAA": [10.0, 0.0], "BBB": [9.5, -0.5]}),
            TICK,
            _prices(prices={"BBB": [9.4, -0.6]}),
        ],
        extra=PRICES_JS,
    )
    read, landed, ticked, later = trace[1], trace[2], trace[3], trace[4]
    assert read["live"] == []
    assert landed["live"] == ["AAA", "BBB"] and landed["marked"] == [["BBB", -1]]
    assert ticked["marked"] == [] and ticked["live"] == ["AAA", "BBB"]
    assert later["live"] == ["BBB"]
    assert later["rows"] == [["AAA", 10.0], ["BBB", 9.4], ["CCC", 10.0]]


def test_the_box_holds_through_a_read_of_the_rows_and_a_sort() -> None:
    """A read of the rows that lands after the answer keeps the key on the rows it quoted: a sort's
    read served at older prices, laid with the last answer (atLastPrices), and one served at the
    server's newer prices; the marks taken off leave it. A read of the records, served at no held
    prices, as at the day's record, stands at the records: no row carries the key."""
    trace = _trace(
        [
            LANDED,
            _screen(PRICED),
            {"do": "sort", "column": "ticker"},
            _prices(),
            _screen_at(_priced(), EARLIER, DESC),
            TICK,
            {"do": "sort", "column": "ticker"},
            _screen_at(_priced(BBB=9.4)[::-1], LATER),
            {"do": "sort", "column": "ticker"},
            _screen_at(_priced(), None, DESC),
        ],
        extra=PRICES_JS,
    )
    priced, older, ticked, newer, records = trace[3], trace[4], trace[5], trace[7], trace[9]
    assert priced["live"] == ["BBB"]
    assert older["rows"] == [["CCC", 10.0], ["BBB", 9.5], ["AAA", 10.0]]
    assert older["live"] == ["BBB"]
    assert ticked["live"] == ["BBB"]
    assert newer["rows"] == [["AAA", 10.0], ["BBB", 9.4], ["CCC", 10.0]]
    assert newer["live"] == ["BBB"]
    assert records["rows"] == [["CCC", 10.0], ["BBB", 10.0], ["AAA", 10.0]]
    assert records["live"] == []


def test_a_run_s_end_read_at_newer_prices_keeps_the_box() -> None:
    """A run's end read served at live prices newer than the last answer, whose baseline is
    re-priced at its own prices (atLandingPrices): B, quoted, keeps the key, and the marks taken
    off leave it."""
    landed = _revalue_ends_at(_newer(False))
    assert landed["rows"] == [["A", 10.0], ["B", 9.4], ["C", 10.0]]
    assert landed["live"] == ["B"]


def test_the_box_leaves_with_the_live_prices() -> None:
    """An answer that turns live prices off reads the rows again once (prices.js); until that read
    lands the rows hold the last prices laid and their box, and from then, at the records, no row
    carries the key, nor after the next answer with live prices off."""
    trace = _trace(
        [
            LANDED,
            _screen(PRICED),
            _prices(live=True),
            TICK,
            _prices(live=False),
            _screen(PRICED),
            TICK,
            _prices(live=False),
        ],
        extra=PRICES_JS,
    )
    live, off, landed, again = trace[2], trace[4], trace[5], trace[7]
    assert live["live"] == ["BBB"]
    assert off["reads"] == [SCREEN_URL] and off["live"] == ["BBB"]
    assert landed["rows"][1] == ["BBB", 10.0] and landed["live"] == []
    assert again["live"] == []


def test_the_list_s_own_rows_take_the_box_by_the_same_rule() -> None:
    """The watchlist page's list in a sort of its own holds rows of its own (spec 2026-11-22 7.1):
    an answer puts its quoted row on the box, the marks taken off leave it, and the list's own
    read at a run's end, served at newer live prices, keeps it. An answer that turns live prices
    off reads the list's own rows again too, and they land at the records with no box."""
    lists = [{"id": 1, "name": "Core", "symbols": [{"symbol": "AAA"}, {"symbol": "BBB"}]}]
    rows = [{"ticker": t, "price": 10.0, "watchlists": [1]} for t in ("BBB", "AAA")]
    newer = [row | {"price": 9.4} if row["ticker"] == "BBB" else row for row in rows]
    trace = _trace(
        [
            LANDED,
            _screen(rows[::-1]),
            {"do": "answer", "url": "/api/watchlists", "status": 200, "body": lists},
            _show("watchlists"),
            {"do": "list", "id": 1},
            {"do": "sort", "column": "ticker"},
            _screen(rows, DESC),
            _prices(),
            TICK,
            _idle(_run(67, "revalue"), RUN_66),
            _screen_at(newer, LATER, DESC),
            _prices(live=False),
            _screen_at(rows, None, DESC),
        ],
        extra=PRICES_JS,
    )
    own, priced, ticked, landed = trace[6], trace[7], trace[8], trace[10]
    assert own["live"] == []
    assert priced["rows"] == [["BBB", 9.5], ["AAA", 10.0]] and priced["live"] == ["BBB"]
    assert ticked["live"] == ["BBB"]
    assert landed["rows"] == [["BBB", 9.4], ["AAA", 10.0]] and landed["live"] == ["BBB"]
    off, records = trace[11], trace[12]
    assert DESC in off["reads"] and off["live"] == ["BBB"]
    assert records["rows"] == [["BBB", 10.0], ["AAA", 10.0]] and records["live"] == []


# The header, the status line and the fade while live prices run (spec 2026-11-27 automatic
# refresh, 4.6 points 1, 2 and 12).
BEHIND = "Quotes run up to 15 minutes behind the market."


def _clock(iso: str) -> str:
    """The hour and minute of the instant ``iso`` on the reader's clock, 14:32: node and this
    process share the machine's zone."""
    at = datetime.fromisoformat(iso).astimezone()
    return f"{at.hour:02d}:{at.minute:02d}"


def test_refresh_prices_leaves_the_header_while_live_prices_run() -> None:
    """4.6 point 2: an answer of live prices draws the header again, Refresh prices gone and
    Refresh all standing."""
    *_, landed = _trace([LANDED, _screen(ROWS), _prices(live=True)], extra=PRICES_JS)
    assert landed["actions"] == ["Refresh all"]


def test_refresh_prices_stands_where_no_live_prices_run() -> None:
    """Refresh prices stands before the first answer, where an answer gives no live prices, and
    again once live prices stop (the session long closed and its record stored)."""
    loaded, _, none = _trace([LANDED, _screen(ROWS), _prices(live=False)], extra=PRICES_JS)
    assert loaded["actions"] == none["actions"] == ["Refresh prices", "Refresh all"]
    *_, live, _, stopped = _trace(
        [LANDED, _screen(ROWS), _prices(live=True), TICK, _prices(live=False)], extra=PRICES_JS
    )
    assert live["actions"] == ["Refresh all"]
    assert stopped["actions"] == ["Refresh prices", "Refresh all"]


def test_the_status_line_names_the_prices_time_with_its_hover() -> None:
    """4.6 point 12: while live prices are shown the status line begins with the time the server
    last read them, on the reader's clock, then the last run's line; its hover says the quotes run
    behind. Before the first answer it has none."""
    before, _, landed = _trace(
        [_ended_run("price", None, "done"), _screen(ROWS), _prices(live=True)], extra=PRICES_JS
    )
    assert re.match(r"prices \d\d:\d\d · price done ", landed["status"])
    assert landed["status"].startswith(f"prices {_clock(PRICED_AT)} · price done ")
    assert landed["statusTitle"] == BEHIND
    assert before["status"].startswith("price done ") and before["statusTitle"] is None


def test_no_prices_time_under_a_run_s_bar_on_the_company_page_or_with_none_live() -> None:
    """Under a run's bar the status line draws the bar alone; on the company page, where the line
    of a run that did not end done still draws, it draws no time; an answer with no live prices
    draws none."""
    *_, alive = _trace(
        [LANDED, _screen(ROWS), _prices(live=True), TICK, _alive(67, "price", None)],
        extra=PRICES_JS,
    )
    assert alive["run"] is True and alive["statusTitle"] is None
    assert not alive["status"].startswith("prices")
    *_, page = _trace(
        [_ended("failed", "no company was admitted"), _prices(live=True), _show("company", "MGCO")],
        extra=PRICES_JS,
    )
    assert page["status"].startswith("full failed ") and page["statusTitle"] is None
    *_, none = _trace([LANDED, _screen(ROWS), _prices(live=False)], extra=PRICES_JS)
    assert none["status"].startswith("full done ") and none["statusTitle"] is None


@pytest.mark.parametrize("kind", ["price", "full"])
def test_a_run_the_scheduler_started_fades_nothing(kind: str) -> None:
    """4.6 point 1: under a run of the whole screen the scheduler started, the tables keep their
    ink; the status line draws the run bar and the header shows Cancel, and nothing locks."""
    *_, alive = _trace([LANDED, TICK, _alive(67, kind, None, automatic=True)])
    assert alive["recomputing"] is False
    assert alive["run"] is True and alive["actions"] == ["Cancel"]
    assert alive["layer"]["on"] is False and alive["inert"] == [False] * 4


@pytest.mark.parametrize("kind", ["price", "full"])
def test_an_agent_s_whole_run_still_fades_the_tables(kind: str) -> None:
    """An agent's or another tab's run of the whole screen fades the tables as before (the
    refresh experience design, 4.1)."""
    *_, alive = _trace([LANDED, TICK, _alive(67, kind, None, automatic=False)])
    assert alive["recomputing"] is True


def test_an_automatic_full_run_and_scoped_run_fade_and_lock_nothing() -> None:
    """4.6 point 1, which part 1 built and tested on a price run, under the scheduler's other two
    runs: its full refresh, then its scoped refresh of the companies with new results. On a
    Screen of rows that hold snapshots, the table stays drawn in its ink, no layer is drawn,
    nothing is inert and the header shows Cancel, under each."""
    trace = _trace(
        [
            LANDED,
            _screen(VALUED),
            TICK,
            _alive(67, "full", None, automatic=True),
            TICK,
            _idle(_run(67, "full"), RUN_66),
            _screen(VALUED),
            TICK,
            _alive(68, "scoped", ["A"], automatic=True),
        ]
    )
    for alive in (trace[3], trace[8]):
        assert alive["recomputing"] is False and alive["rows"] is not None
        assert alive["run"] is True and alive["actions"] == ["Cancel"]
        assert alive["layer"]["on"] is False and alive["inert"] == FREE


# The first pull (spec 2026-11-27 automatic refresh, 4.6 point 15): a store with no snapshot, whose
# rows are the placeholders of the companies admitted and not yet valued (rows.placeholder_row).
FIRST_PULL = (
    "Fairband is downloading the data of every company. The first download takes about 20 to 30 "
    "minutes on FMP's Ultimate plan and about 70 on Premium. The Screen fills when it ends."
)
NO_SNAPSHOTS = "No snapshots yet. Run a refresh."
PLACEHOLDERS = [
    {"ticker": t, "name": f"{t} Co", "refusal": "not yet valued", "watchlists": []}
    for t in ("AAA", "BBB", "CCC")
]
# The refresh's state on a store where no refresh has run yet.
NONE_RAN = {
    "do": "answer",
    "url": CURRENT,
    "status": 200,
    "body": {
        "refresh": None,
        "fmpKey": True,
        "last": None,
        "shown": None,
        "error": None,
        "recent": [],
    },
}


def test_the_first_pull_draws_its_sentence_and_no_table() -> None:
    """The scheduler's full refresh on a store with no snapshot, alive as the page loads: the
    Screen draws the first pull's sentence and no table, so no rows that read "not yet valued",
    over the status line's run bar; the scheduler's run fades nothing and no layer locks the
    page (4.6 point 1)."""
    *_, landed = _trace([_alive(1, "full", None, automatic=True), _screen(PLACEHOLDERS)])
    assert (landed["screenNote"], landed["rows"]) == (FIRST_PULL, None)
    assert landed["run"] is True and landed["recomputing"] is False
    assert landed["layer"]["on"] is False and landed["inert"] == FREE


def test_the_sentence_comes_as_the_run_is_first_seen_and_goes_as_rows_land() -> None:
    """With no run, the old sentence. The next answer of the refresh's state holds the full run:
    the Screen is drawn again, with no read, and says the first pull's sentence. The answer where
    the run has left reads the rows and does not draw the Screen again (spec 2026-11-27 automatic
    refresh, 4.6 point 15): the first pull's sentence stays until they land, since a second of
    "No snapshots yet. Run a refresh." at the end of the download would read as a failure. The
    rows read at the run's end hold snapshots and draw the table."""
    trace = _trace(
        [
            _screen(PLACEHOLDERS),
            NONE_RAN,
            TICK,
            _alive(1, "full", None, automatic=True),
            TICK,
            _idle(_run(1, "full")),
            _screen(VALUED),
        ]
    )
    none, seen, ended, landed = trace[1], trace[3], trace[5], trace[6]
    assert (none["screenNote"], none["rows"]) == (NO_SNAPSHOTS, None)
    assert seen["reads"] == []
    assert (seen["screenNote"], seen["rows"]) == (FIRST_PULL, None)
    assert ended["reads"] == [SCREEN_URL]
    assert (ended["screenNote"], ended["rows"]) == (FIRST_PULL, None)
    assert landed["screenNote"] is None
    assert landed["rows"] == [["A", 10.0], ["B", 10.0], ["C", 10.0]]


@pytest.mark.parametrize("status", ["failed", "cancelled"])
def test_a_first_pull_that_ends_with_no_snapshot_ends_on_the_old_sentence(status: str) -> None:
    """A first pull that failed or was cancelled with no company valued: its end is followed by a
    read of the rows as a run that ended done is (followRuns), so the first pull's sentence stays
    until that read lands, and the rows it brings, placeholders still, draw the old sentence."""
    trace = _trace(
        [
            _alive(1, "full", None, automatic=True),
            _screen(PLACEHOLDERS),
            TICK,
            _idle(_run(1, "full", status=status)),
            _screen(PLACEHOLDERS),
        ]
    )
    ended, landed = trace[3], trace[4]
    assert ended["reads"] == [SCREEN_URL]
    assert (ended["screenNote"], ended["rows"]) == (FIRST_PULL, None)
    assert (landed["screenNote"], landed["rows"]) == (NO_SNAPSHOTS, None)


def test_a_draw_before_the_rows_land_keeps_the_first_pull_s_sentence() -> None:
    """The first pull has left and the read of the rows at its end is out: a draw of the Screen in
    that gap, with no run alive (FairbandPage.redraw, the Screen's draw with no read, as a price
    answer or a view shown again draws it), keeps the first pull's sentence until the read lands
    (spec 2026-11-27 automatic refresh, 4.6 point 15)."""
    trace = _trace(
        [
            _alive(1, "full", None, automatic=True),
            _screen(PLACEHOLDERS),
            TICK,
            _idle(_run(1, "full")),
            {"do": "call", "helper": "redraw", "args": []},
            _screen(VALUED),
        ]
    )
    drawn, landed = trace[4], trace[5]
    assert drawn["reads"] == []
    assert (drawn["screenNote"], drawn["rows"]) == (FIRST_PULL, None)
    assert landed["screenNote"] is None
    assert landed["rows"] == [["A", 10.0], ["B", 10.0], ["C", 10.0]]


def test_a_price_record_that_follows_the_first_pull_keeps_its_sentence() -> None:
    """The first pull hands over to the day's price record inside one read of the refresh's
    state, so no answer between them holds no run: the Screen keeps the first pull's sentence
    through the price record, whose end is the first the page follows, and the table comes as
    the read at that end lands (4.6 point 15)."""
    trace = _trace(
        [
            _alive(1, "full", None, automatic=True),
            _screen(PLACEHOLDERS),
            TICK,
            _alive(2, "price", None, automatic=True),
            TICK,
            _idle(_run(2, "price"), _run(1, "full")),
            _screen(VALUED),
        ]
    )
    price, ended, landed = trace[3], trace[5], trace[6]
    assert price["reads"] == []
    assert (price["screenNote"], price["rows"]) == (FIRST_PULL, None)
    assert ended["reads"] == [SCREEN_URL]
    assert (ended["screenNote"], ended["rows"]) == (FIRST_PULL, None)
    assert landed["screenNote"] is None
    assert landed["rows"] == [["A", 10.0], ["B", 10.0], ["C", 10.0]]


def test_placeholders_with_no_run_draw_no_table() -> None:
    """A store with no snapshot and no run alive, before the refresh's state answers and after:
    the old sentence and no table."""
    landed, answered = _trace([_screen(PLACEHOLDERS), NONE_RAN])
    for step in (landed, answered):
        assert (step["screenNote"], step["rows"]) == (NO_SNAPSHOTS, None)


def test_a_list_keeps_its_own_sentence() -> None:
    """On the watchlist page a list with no company keeps its own sentence, while the Screen holds
    no snapshot and the first pull runs."""
    lists = [{"id": 1, "name": "Core", "symbols": []}]
    *_, listed = _trace(
        [
            _alive(1, "full", None, automatic=True),
            _screen(PLACEHOLDERS),
            {"do": "answer", "url": "/api/watchlists", "status": 200, "body": lists},
            _show("watchlists"),
            {"do": "list", "id": 1},
        ]
    )
    assert (listed["screenNote"], listed["rows"]) == ("No companies on this list yet.", None)


# A store with no FMP key (spec 2026-11-27 automatic refresh, 4.6 point 15): the sentence as the
# reader reads it, the command in a code element.
NO_KEY = "Fairband has no FMP key. Run fairband setup."


def _no_key(step: dict[str, Any]) -> dict[str, Any]:
    """``step``, an answer of the refresh's state, from a server that holds no FMP key."""
    return step | {"body": step["body"] | {"fmpKey": False}}


@pytest.mark.parametrize("rows", [PLACEHOLDERS, []], ids=["placeholders", "no-row"])
def test_a_store_with_no_key_draws_its_sentence(rows: list[dict[str, Any]]) -> None:
    """A Screen that holds no snapshot, the answer holding no run and no key: the no-key sentence,
    which names the command that asks for the key, and no table, whichever lands first. Before
    any answer the page takes a key as held, so a page that loads does not show the sentence for
    a moment where the server holds a key."""
    landed, answered = _trace([_screen(rows), _no_key(NONE_RAN)])
    assert (landed["screenNote"], landed["screenCode"]) == (NO_SNAPSHOTS, None)
    *_, first = _trace([_no_key(NONE_RAN), _screen(rows)])
    for step in (answered, first):
        assert (step["screenNote"], step["rows"]) == (NO_KEY, None)
        assert step["screenCode"] == "fairband setup"


def test_a_first_pull_keeps_its_sentence_whatever_the_key() -> None:
    """A full run alive draws the first pull's sentence, whether or not the server says it holds a
    key, as the run is first seen and as the rows land."""
    seen = _trace([_screen(PLACEHOLDERS), _no_key(_alive(1, "full", None, automatic=True))])[-1]
    landed = _trace([_no_key(_alive(1, "full", None, automatic=True)), _screen(PLACEHOLDERS)])[-1]
    for step in (seen, landed):
        assert (step["screenNote"], step["screenCode"], step["rows"]) == (FIRST_PULL, None, None)


def test_the_sentence_follows_the_key() -> None:
    """The server says it holds no key, then that it holds one, with no run alive (a restart after
    ``fairband setup``): the Screen is drawn again, with no read of the rows, and says the old
    sentence."""
    trace = _trace([_screen(PLACEHOLDERS), _no_key(NONE_RAN), TICK, NONE_RAN])
    none, keyed = trace[1], trace[3]
    assert none["screenNote"] == NO_KEY
    assert keyed["reads"] == []
    assert (keyed["screenNote"], keyed["screenCode"], keyed["rows"]) == (NO_SNAPSHOTS, None, None)


def test_a_screen_with_snapshots_draws_its_table_whatever_the_key() -> None:
    """Rows with snapshots draw the table whether or not the server holds a key: the no-key
    sentence is for a Screen that holds none."""
    for steps in ([_screen(VALUED), _no_key(NONE_RAN)], [_no_key(NONE_RAN), _screen(VALUED)]):
        *_, last = _trace(steps)
        assert last["screenNote"] is None and last["screenCode"] is None
        assert last["rows"] == [["A", 10.0], ["B", 10.0], ["C", 10.0]]


def test_the_statistics_read_the_live_figures() -> None:
    """4.2: the Statistics view asks for its groups with live=1, so its medians and shares are
    the Screen's at the live prices."""
    _, shown = _trace([LANDED, _show("statistics")])
    assert shown["reads"] == ["/api/statistics?by=sector&live=1"]


def test_prices_clock_writes_the_hour_and_minute_on_the_reader_s_clock() -> None:
    """The status line's time, two digits each: a Date made of local parts reads its own."""
    clock = "prices.clock"
    assert node(clock, [{"$date": [2026, 10, 25, 14, 32]}], STATIC / "prices.js") == "14:32"
    assert node(clock, [{"$date": [2026, 10, 25, 9, 5]}], STATIC / "prices.js") == "09:05"


# One company in full (spec 2026-11-27 automatic refresh, 4.2): the drawer shows the row's live
# figures, read through app.js's own parts on the rows and the prices the page holds.
LIVE_DETAIL = answers.detail()
LIVE_DETAIL["result"]["intermediates"]["multiples"] = {"pe_reported": 24.0, "pe_forward": 12.0}
LIVE_ROW = {
    "ticker": "LFOX",
    "price": 182.4,
    "dayChange": 1.19,
    "fairValue": 196.5,
    "edges": [0.75, 0.9, 1.1, 1.5],
    "peReported": 24.0,
    "peForward": 12.0,
    "watchlists": [],
}


def _call(helper: str, *args: Any) -> dict[str, Any]:
    return {"do": "call", "helper": helper, "args": list(args)}


def _valuation(tree: Any) -> list[str]:
    """The figures of the drawer's Valuation group, P/E then Forward P/E."""
    [part] = classed(tree, "app-drawer__facts")
    return [text(e) for e in elements(part) if e.get("type") == "dd"]


def test_the_drawer_shows_the_row_s_live_figures() -> None:
    """The meter's price is the price of the company's row the page holds, live between two price
    refreshes, and its gap that price over the branch's own value, two decimals always; P/E and
    Forward P/E are the row's. With no row held, the detail's price and multiples."""
    reviewed = answers.reviewed_detail()
    trace = _trace(
        [
            _call("meter", LIVE_DETAIL),
            _call("shown", "LFOX"),
            _screen([LIVE_ROW]),
            _call("meter", LIVE_DETAIL),
            _prices(prices={"LFOX": [196.5, 14.1]}),
            _call("shown", "LFOX"),
            _call("shown", "MSCO"),
            _call("meter", LIVE_DETAIL),
            _call("meter", reviewed),
            _call("sections", LIVE_DETAIL, None, False),
        ],
        extra=PRICES_JS,
    )
    none, unheld, _, held, _, shown, other, live, review, drawer = (t["called"] for t in trace)
    assert (none["props"]["price"], none["props"]["gap"]) == (182.4, "0.93 × the mechanical value")
    assert unheld is None
    assert (held["props"]["price"], held["props"]["gap"]) == (182.4, "0.93 × the mechanical value")
    assert (shown["ticker"], shown["price"], other) == ("LFOX", 196.5, None)
    assert (live["props"]["price"], live["props"]["gap"]) == (196.5, "1.00 × the mechanical value")
    assert review["props"]["price"] == 196.5
    assert review["props"]["gap"] == "1.08 × the reviewed value"  # over the review's $182.00
    for meter in (none, held, live, review):
        assert "designation" not in meter["props"]
    assert _valuation(drawer) == ["25.9x", "12.9x"]  # 24.0 and 12.0 moved by 196.5 / 182.4
    [band] = classed(drawer, "app-drawer__band")
    [meter] = [e for e in elements(band) if "fairValue" in e["props"]]
    assert meter["props"]["price"] == 196.5
    [before] = _trace([_call("sections", LIVE_DETAIL, None, False)])
    assert _valuation(before["called"]) == ["24.0x", "12.0x"]


# The saved columns (spec 2026-11-27 automatic refresh, 4.6 point 4; spec 2026-12-27 quality rank,
# 10). SAVED has had the Quality column, so its tests of the Day column read the Day column alone.
COLUMNS_KEY = "fairband.columns"
DAY_KEY = "fairband.columns.day"
QUALITY_KEY = "fairband.columns.quality"
SAVED = ["ticker", "name", "quality", "price", "designation"]
WITH_DAY = ["ticker", "name", "quality", "price", "dayChange", "designation"]


def _defaults() -> list[str]:
    """The bundle's default columns, ten, as ScreenTable's chooser resets to them."""
    found = re.search(r"var DEFAULT_COLUMNS = \[(.*?)\];", _component_file("bundle.js"), re.DOTALL)
    assert found is not None
    keys = re.findall(r"'(\w+)'", found.group(1))
    assert len(keys) == 10
    return keys


def test_a_saved_list_of_columns_gains_the_day_column_once() -> None:
    """A reader with a saved list of columns gets the Day column once, right after Price; the page
    keeps that list and marks it as having had the column, so a later load keeps it as saved."""
    [first] = _trace([_screen(PRICED)], local={COLUMNS_KEY: json.dumps(SAVED)})
    assert first["columns"] == WITH_DAY
    assert first["saved"] == {"columns": WITH_DAY, "day": "1", "quality": "1"}
    [again] = _trace([_screen(PRICED)], local={COLUMNS_KEY: json.dumps(SAVED), DAY_KEY: "1"})
    assert again["columns"] == SAVED
    assert again["saved"] == {"columns": SAVED, "day": "1", "quality": "1"}


def test_a_saved_list_gains_the_quality_column_once() -> None:
    """A reader with a list saved before the Quality column gets it once, right after Phase; the
    page keeps that list and marks it as having had the column, so a later load keeps it as
    saved."""
    saved = ["ticker", "name", "phase", "price", "dayChange"]
    gained = ["ticker", "name", "phase", "quality", "price", "dayChange"]
    [first] = _trace([_screen(PRICED)], local={COLUMNS_KEY: json.dumps(saved), DAY_KEY: "1"})
    assert first["columns"] == gained
    assert first["saved"] == {"columns": gained, "day": "1", "quality": "1"}
    stored = {COLUMNS_KEY: json.dumps(gained), DAY_KEY: "1", QUALITY_KEY: "1"}
    [again] = _trace([_screen(PRICED)], local=stored)
    assert again["columns"] == gained


def test_a_saved_list_with_no_phase_gains_the_quality_column_after_the_company() -> None:
    """A list saved before the Quality column that has no Phase gains it after Company."""
    saved = ["ticker", "name", "price", "designation"]
    gained = ["ticker", "name", "quality", "price", "designation"]
    [first] = _trace([_screen(PRICED)], local={COLUMNS_KEY: json.dumps(saved), DAY_KEY: "1"})
    assert first["columns"] == gained
    assert first["saved"] == {"columns": gained, "day": "1", "quality": "1"}


def test_a_saved_list_with_no_phase_and_no_company_gains_it_after_the_ticker() -> None:
    """A list saved before the Quality column with neither Phase nor Company gains it after
    Ticker, which every list holds."""
    saved = ["price", "designation"]
    gained = ["ticker", "quality", "price", "designation"]
    [first] = _trace([_screen(PRICED)], local={COLUMNS_KEY: json.dumps(saved), DAY_KEY: "1"})
    assert first["columns"] == gained
    assert first["saved"] == {"columns": gained, "day": "1", "quality": "1"}


def test_a_removed_quality_column_stays_removed() -> None:
    """A reader who removed the Quality column, the list marked as having had it, keeps it
    removed; a list the page saves carries the mark too, so a removal from the defaults holds."""
    saved = ["ticker", "name", "phase", "price", "dayChange"]
    stored = {COLUMNS_KEY: json.dumps(saved), DAY_KEY: "1", QUALITY_KEY: "1"}
    [landed] = _trace([_screen(PRICED)], local=stored)
    assert landed["columns"] == saved
    assert landed["saved"] == {"columns": saved, "day": "1", "quality": "1"}
    removed = [key for key in _defaults() if key != "quality"]
    *_, chosen = _trace([_screen(PRICED), {"do": "columns", "columns": removed}], local={})
    assert chosen["saved"] == {"columns": removed, "day": "1", "quality": "1"}


def test_a_list_from_before_both_columns_gains_both() -> None:
    """A list saved before the Day and the Quality columns, with neither mark, gains both, each
    once: Quality after Phase, Day after Price, and the page keeps the list with both marks."""
    saved = ["ticker", "name", "phase", "price"]
    gained = ["ticker", "name", "phase", "quality", "price", "dayChange"]
    [first] = _trace([_screen(PRICED)], local={COLUMNS_KEY: json.dumps(saved)})
    assert first["columns"] == gained
    assert first["saved"] == {"columns": gained, "day": "1", "quality": "1"}


def test_the_columns_load_with_no_storage() -> None:
    """A browser that refuses its local storage, a private window or blocked site data, draws the
    default ten columns."""
    [landed] = _trace([_screen(PRICED)], local="throws")
    assert landed["columns"] == _defaults()
    assert landed["columns"][3] == "quality"
    assert landed["saved"] == "throws"


def test_no_saved_list_loads_the_defaults() -> None:
    [landed] = _trace([_screen(PRICED)], local={})
    assert landed["columns"] == _defaults()
    assert "dayChange" in landed["columns"]
    assert landed["saved"] == {"columns": None, "day": None, "quality": None}


def test_the_day_column_hidden_later_stays_hidden() -> None:
    """The reader who hides the Day column, from the defaults or from a list that gained it,
    keeps it hidden: a list the page saves carries the mark too."""
    hidden = [key for key in _defaults() if key != "dayChange"]
    *_, chosen = _trace([_screen(PRICED), {"do": "columns", "columns": hidden}], local={})
    assert chosen["columns"] == hidden
    assert chosen["saved"] == {"columns": hidden, "day": "1", "quality": "1"}
    stored = {COLUMNS_KEY: json.dumps(hidden), DAY_KEY: "1", QUALITY_KEY: "1"}
    [reloaded] = _trace([_screen(PRICED)], local=stored)
    assert reloaded["columns"] == hidden


# The refresh layer (spec 2026-11-23 refresh experience, 4.1).
LOCKED = "The page is locked until the refresh ends."
KEPT = LOCKED + " Keep reading removes the lock; the refresh goes on."
KEEP = {"do": "press", "name": "Keep reading"}
CANCEL = {"do": "press", "name": "Cancel"}
ESCAPE = {"do": "key", "key": "Escape"}
FREE = [False] * 4  # main.app-page and the three mounts app.js appends beside it, none inert
HELD = [True] * 4  # each of them inert
CANCEL_URL = "/api/refresh/cancel"
START_URL = "/api/refresh"
MINE = "fairband.refresh.mine"  # the tab's session storage: the id of the page's own run
BUTTONS = {"price": "Refresh prices", "full": "Refresh all"}


def _mine(run_id: int, kind: str) -> list[dict[str, Any]]:
    """The page starts the run ``run_id`` itself: for a price or a full refresh the reader presses
    the header's button and the server answers the run's id; for a whole revalue, the Settings
    view's Revalue now, which hands the header the id its answer gave
    (``FairbandPage.followRefresh``). Either way the refresh's state is read at once."""
    if kind == "revalue":
        return [{"do": "followRefresh", "id": run_id}]
    return [
        {"do": "start", "name": BUTTONS[kind]},
        {"do": "answer", "url": START_URL, "status": 200, "body": {"refreshId": run_id}},
    ]


@pytest.mark.parametrize(
    ("kind", "title", "sentence"),
    [
        ("price", "Refreshing prices", LOCKED),
        ("full", "Refreshing all", KEPT),
        ("revalue", "Revaluing", KEPT),
    ],
)
def test_the_page_s_own_whole_run_locks_the_page(kind: str, title: str, sentence: str) -> None:
    """A run of the whole screen the page started, the reader's press, draws the layer over the
    page: a modal dialog labelled by its title, the run bar, the sentence and Cancel. Every child
    of the body but the layer is inert, main.app-page and the mounts beside it, and the popups
    close as the layer turns on, once. The panel itself takes the focus as it turns on, not a
    button, so a key pressed by reflex neither cancels the run nor lifts the lock; drawn again
    under the same lock, it does not take it again. Before the run the layer is drawn off, empty,
    inert and hidden from a screen reader. The run's id is kept in the tab's session storage."""
    trace = _trace([LANDED, *_mine(67, kind), _alive(67, kind, None), TICK, _alive(67, kind, None)])
    landed, locked, again = trace[0], trace[-3], trace[-1]
    assert landed["layer"] == {
        "on": False,
        "dialog": False,
        "hidden": "true",
        "inert": True,
        "panel": False,
        "title": None,
        "bar": False,
        "stage": None,
        "sentence": None,
        "keep": False,
        "cancel": None,
        "notice": None,
    }
    assert landed["inert"] == FREE and landed["focused"] is False
    layer = locked["layer"]
    assert (layer["on"], layer["dialog"], layer["hidden"], layer["inert"]) == (
        True,
        True,
        None,
        False,
    )
    assert (layer["panel"], layer["title"], layer["bar"], layer["stage"]) == (
        True,
        title,
        True,
        None,
    )
    assert layer["cancel"] == "enabled" and layer["notice"] is None
    assert layer["sentence"] == sentence
    assert locked["inert"] == HELD and locked["closed"] == 1 and locked["focused"] is True
    assert locked["storage"] == {MINE: "67"}
    assert again["layer"] == layer and again["inert"] == HELD and again["closed"] == 0
    assert again["focused"] is False


@pytest.mark.parametrize("kind", ["price", "full", "revalue"])
def test_a_whole_run_the_page_did_not_start_draws_no_layer(kind: str) -> None:
    """Claude's ruling at the final review, 2026-11-24: the lock is for the reader's own press,
    since the research playbook has an agent start runs of the whole screen, and a lock or a
    darkening the reader did not start is the design's anti-goal. A whole run the page did not
    start, an agent's or another tab's, alive as the page loads or seen later, draws no layer and
    makes nothing inert; the page is as under a run before the layer: the panels faint, the run
    bar in the status line and Cancel in the header. Its end is followed and marked, with the
    count (4.2 and 4.3)."""
    alive = _alive(67, kind, None)
    [loaded] = _trace([alive])
    *_, seen, _, ended, landed = _trace(
        [
            LANDED,
            _screen(_rows()),
            TICK,
            alive,
            TICK,
            _ended_run(kind, None, "done"),
            _screen(_rows(MANY)),
        ]
    )
    for step in (loaded, seen):
        assert step["layer"]["on"] is False and step["layer"]["hidden"] == "true"
        assert step["inert"] == FREE and step["closed"] == 0 and step["focused"] is False
        assert (step["recomputing"], step["run"], step["actions"]) == (True, True, ["Cancel"])
        assert step["storage"] == {}
    assert ended["reads"] == [SCREEN_URL] and ended["layer"]["on"] is False
    assert landed["changes"] == "1,546 prices changed"


def test_a_reload_during_the_page_s_own_run_locks_again() -> None:
    """The run's id is kept for the browser tab, in its session storage, and read as the script
    loads: the page loaded again while its own run is alive locks again, after Keep reading too,
    since Keep reading is the page's own state (4.1). The page that wrote the id keeps it in
    memory as well, so its storage emptied does not lift its lock; a page loaded on another id
    locks nothing."""
    *_, locked, kept = _trace([LANDED, *_mine(67, "full"), _alive(67, "full", None), KEEP])
    assert locked["layer"]["on"] is True and kept["layer"]["on"] is False
    assert kept["storage"] == {MINE: "67"}
    [reloaded] = _trace([RUN_ALIVE], storage=kept["storage"])
    assert reloaded["layer"]["on"] is True and reloaded["inert"] == HELD
    assert reloaded["layer"]["title"] == "Refreshing all" and reloaded["focused"] is True
    [other] = _trace([RUN_ALIVE], storage={MINE: "66"})
    assert other["layer"]["on"] is False and other["inert"] == FREE
    *_, cleared, _, again = _trace(
        [
            LANDED,
            *_mine(67, "price"),
            _alive(67, "price", None),
            {"do": "storage", "clear": True},
            TICK,
            _alive(67, "price", None),
        ]
    )
    assert cleared["storage"] == {}
    assert again["layer"]["on"] is True and again["inert"] == HELD


def test_with_a_storage_that_throws_the_lock_lives_in_memory() -> None:
    """Where the browser refuses the storage (a private window, blocked site data), as the page
    loads or as it writes, the page keeps its run's id in memory: its own run locks all the same,
    and a reload, which finds no id, locks nothing."""
    *_, locked, _, again = _trace(
        [LANDED, *_mine(67, "price"), _alive(67, "price", None), TICK, _alive(67, "price", None)],
        storage="throws",
    )
    assert locked["layer"]["on"] is True and locked["inert"] == HELD
    assert again["layer"]["on"] is True and again["storage"] == "throws"
    *_, refused = _trace(
        [LANDED, {"do": "storage", "throws": True}, *_mine(67, "full"), _alive(67, "full", None)]
    )
    assert refused["layer"]["on"] is True and refused["inert"] == HELD
    [reloaded] = _trace([RUN_ALIVE], storage="throws")
    assert reloaded["layer"]["on"] is False and reloaded["inert"] == FREE


def test_a_run_the_page_asked_for_and_did_not_start_locks_nothing() -> None:
    """The Settings view's Revalue now hands the header the id of the revalue its answer gave
    (``FairbandPage.followRefresh(id)``), so that whole revalue is the page's own and locks.
    After a 409, a run already running that the page did not start, it hands none: the run is
    followed with no lock, and its end reads the rows again. The header's own press answered 409
    keeps no id either."""
    *_, own = _trace([LANDED, {"do": "followRefresh", "id": 67}, _alive(67, "revalue", None)])
    assert own["layer"]["on"] is True and own["layer"]["title"] == "Revaluing"
    assert own["storage"] == {MINE: "67"}
    *_, other, _, ended = _trace(
        [
            LANDED,
            {"do": "followRefresh"},
            _alive(67, "revalue", None),
            TICK,
            _idle(_run(67, "revalue"), RUN_66),
        ]
    )
    assert other["layer"]["on"] is False and other["inert"] == FREE
    assert other["recomputing"] is True and other["storage"] == {}
    assert ended["reads"] == [SCREEN_URL]
    *_, refused = _trace(
        [
            LANDED,
            {"do": "start", "name": "Refresh prices"},
            {"do": "answer", "url": START_URL, "status": 409, "body": {"running": 67}},
            _alive(67, "price", None),
        ]
    )
    assert refused["notice"] == "A refresh is already running."
    assert refused["layer"]["on"] is False and refused["storage"] == {}


def test_a_run_whose_progress_has_no_symbols_key_is_not_whole() -> None:
    """The server as it runs before its restart sends a run's progress with no ``symbols`` key.
    Only ``null`` names a run of the whole screen (4.1): a progress with no such key is not one,
    the page's own run included, so it fades nothing and locks nothing."""
    old = _alive(67, "price", None)
    del old["body"]["refresh"]["symbols"]
    *_, alive = _trace([LANDED, *_mine(67, "price"), old])
    assert alive["run"] is True and alive["recomputing"] is False
    assert alive["layer"]["on"] is False and alive["inert"] == FREE


def test_the_root_does_not_scroll_while_locked() -> None:
    """The status line's run bar is wider than a narrow window (B-305), so the root could be
    dragged sideways under the scrim: while the page is locked the root's overflow is hidden, and
    as the lock lifts it is the stylesheet's again (4.1)."""
    landed, *_, locked, kept = _trace([LANDED, *_mine(67, "full"), _alive(67, "full", None), KEEP])
    assert landed["rootOverflow"] == ""
    assert locked["layer"]["on"] is True and locked["rootOverflow"] == "hidden"
    assert kept["layer"]["on"] is False and kept["rootOverflow"] == ""
    *_, ended = _trace(
        [
            LANDED,
            *_mine(67, "price"),
            _alive(67, "price", None),
            TICK,
            _idle(_run(67, "price"), RUN_66),
        ]
    )
    assert ended["layer"]["on"] is False and ended["rootOverflow"] == ""


def test_the_focus_goes_back_as_the_lock_lifts() -> None:
    """As the lock turns on the page keeps the element that held the focus, and the layer's panel
    takes it; as the lock lifts, on Keep reading or at the run's end, the focus goes back to that
    element where it is still in the document. Gone (its row narrowed away), nothing is focused:
    the focus stays where the browser puts it as the layer turns inert (4.1)."""
    *_, held, locked, kept = _trace(
        [
            LANDED,
            *_mine(67, "full"),
            {"do": "focus", "name": "row"},
            _alive(67, "full", None),
            KEEP,
        ]
    )
    assert held["active"] == "row"
    assert locked["active"] == "panel" and locked["focused"] is True
    assert kept["active"] == "row"
    *_, ended = _trace(
        [
            LANDED,
            *_mine(67, "price"),
            {"do": "focus", "name": "row"},
            _alive(67, "price", None),
            TICK,
            _idle(_run(67, "price"), RUN_66),
        ]
    )
    assert ended["layer"]["on"] is False and ended["active"] == "row"
    *_, gone, _, ended = _trace(
        [
            LANDED,
            *_mine(67, "price"),
            {"do": "focus", "name": "row"},
            _alive(67, "price", None),
            {"do": "remove", "name": "row"},
            TICK,
            _idle(_run(67, "price"), RUN_66),
        ]
    )
    assert gone["active"] == "panel"
    assert ended["layer"]["on"] is False and ended["active"] == "body"


def test_the_layer_draws_the_stage_word_alone_while_the_total_is_0() -> None:
    """As the status line does, where the run bar would draw nothing."""
    begun = _alive(67, "price", None)
    begun["body"]["refresh"] |= {"stage": "quotes", "done": 0, "failed": 0, "remaining": 0}
    *_, locked = _trace([LANDED, *_mine(67, "price"), begun])
    assert locked["layer"]["on"] is True
    assert (locked["layer"]["bar"], locked["layer"]["stage"]) == (False, "fetching prices")


@pytest.mark.parametrize(("kind", "symbols"), [("scoped", ["MSCO"]), ("revalue", ["MGCO"])])
def test_a_run_of_named_companies_draws_no_layer(kind: str, symbols: list[str]) -> None:
    """An agent's run, a moat write's: nothing darkens and nothing locks."""
    *_, alive = _trace([LANDED, TICK, _alive(67, kind, symbols)])
    assert alive["run"] is True
    assert alive["layer"]["on"] is False and alive["layer"]["hidden"] == "true"
    assert alive["inert"] == FREE and alive["closed"] == 0


@pytest.mark.parametrize(("kind", "keep"), [("price", False), ("full", True), ("revalue", True)])
def test_keep_reading_stands_on_the_long_runs_only(kind: str, keep: bool) -> None:
    """A full refresh and a whole revalue run for minutes, and the reader may keep reading; a
    price refresh, about 26 seconds, holds the page to its end."""
    *_, locked = _trace([LANDED, *_mine(67, kind), _alive(67, kind, None)])
    assert locked["layer"]["keep"] is keep
    assert locked["layer"]["sentence"] == (KEPT if keep else LOCKED)


def test_keep_reading_lifts_the_lock_for_that_run_alone() -> None:
    """The run goes on and the page is as under a run today: the bar in the status line, the
    tables faint, Cancel in the header. The next answer about the same run keeps the page free;
    another run the page starts locks it again, with a panel of its own, which takes the focus."""
    trace = _trace(
        [
            LANDED,
            *_mine(67, "full"),
            _alive(67, "full", None),
            KEEP,
            TICK,
            _alive(67, "full", None),
            TICK,
            _idle(_run(67, "full"), RUN_66),
            *_mine(68, "full"),
            _alive(68, "full", None),
        ]
    )
    locked, kept, same, other = trace[3], trace[4], trace[6], trace[-1]
    assert locked["layer"]["on"] is True
    assert kept["layer"]["on"] is False and kept["inert"] == FREE
    assert (kept["run"], kept["recomputing"], kept["actions"]) == (True, True, ["Cancel"])
    assert same["layer"]["on"] is False and same["inert"] == FREE
    assert other["layer"]["on"] is True and other["inert"] == HELD
    assert other["layer"]["title"] == "Refreshing all" and other["focused"] is True


@pytest.mark.parametrize("status", ["done", "failed", "cancelled"])
def test_the_run_s_end_lifts_the_lock(status: str) -> None:
    """A run that ends, done or not, takes the layer away, and the page is free again. The layer
    keeps the panel it last drew, so the scrim and the panel fade out together (4.1), while the
    layer is hidden from a screen reader and inert: nothing in it can be reached."""
    *_, locked, _, ended = _trace(
        [
            LANDED,
            *_mine(67, "price"),
            _alive(67, "price", None),
            TICK,
            _idle(_run(67, "price", status=status)),
        ]
    )
    assert locked["layer"]["on"] is True
    assert ended["layer"]["on"] is False and ended["layer"]["dialog"] is False
    assert (ended["layer"]["hidden"], ended["layer"]["inert"]) == ("true", True)
    assert ended["layer"]["panel"] is True
    assert {key: ended["layer"][key] for key in ("title", "bar", "sentence", "cancel")} == {
        key: locked["layer"][key] for key in ("title", "bar", "sentence", "cancel")
    }
    assert ended["inert"] == FREE and ended["run"] is False and ended["focused"] is False


def test_a_failed_status_read_offers_keep_reading_on_a_price_run() -> None:
    """The plan's review focus 1: the status read fails while the page is locked (the server
    restarts), so the page cannot know whether the run goes on. Keep reading stands on any kind,
    with the notice of the failed read in the panel, so the reader is never held behind the
    layer; a read that answers again with the run alive takes it away from a price run."""
    failed = {"do": "answer", "url": CURRENT, "status": 500, "body": {"detail": "restarting"}}
    *_, locked, _, lost, _, back = _trace(
        [
            LANDED,
            *_mine(67, "price"),
            _alive(67, "price", None),
            TICK,
            failed,
            TICK,
            _alive(67, "price", None),
        ]
    )
    assert locked["layer"]["keep"] is False
    assert lost["layer"]["on"] is True and lost["layer"]["keep"] is True
    assert lost["layer"]["sentence"] == KEPT
    assert lost["layer"]["notice"].startswith("The refresh status did not load: ")
    assert back["layer"]["keep"] is False and back["layer"]["notice"] is None
    *_, kept = _trace([LANDED, *_mine(67, "price"), _alive(67, "price", None), TICK, failed, KEEP])
    assert kept["layer"]["on"] is False and kept["inert"] == FREE


def test_back_and_forward_are_put_back_while_locked() -> None:
    """The plan's review focus 5: a change of the address while the lock holds (Back, Forward, a
    hash typed) is put back to the address the page held as the lock began, and nothing new shows
    or reads. Once the run ends, the address opens its view again."""
    *_, page, _, _, locked, back, forward, _, ended, opened = _trace(
        [
            LANDED,
            _show("company", "MGCO"),
            *_mine(67, "price"),
            _alive(67, "price", None),
            {"do": "hash", "hash": "#statistics"},
            {"do": "hash", "hash": "#company/MGCO/financials"},
            TICK,
            _idle(_run(67, "price"), RUN_66),
            {"do": "hash", "hash": "#statistics"},
        ]
    )
    assert page["hash"] == "#company/MGCO" and locked["layer"]["on"] is True
    for step in (back, forward):
        assert (step["hash"], step["view"], step["reads"]) == ("#company/MGCO", "", [])
        assert step["layer"]["on"] is True
    assert ended["layer"]["on"] is False
    assert (opened["hash"], opened["view"], opened["reads"]) == (
        "#statistics",
        "statistics",
        [STATISTICS],
    )
    *_, screen = _trace(
        [
            LANDED,
            _show("screen"),
            *_mine(67, "full"),
            _alive(67, "full", None),
            {"do": "hash", "hash": "#settings"},
        ]
    )
    assert (screen["hash"], screen["view"], screen["reads"]) == ("", "screen", [])


def test_the_list_picked_is_the_address_put_back() -> None:
    """The watchlist page writes its list's address itself, #watchlists/<id>, as the reader picks
    a list in its head (watchlists.js), not through FairbandPage.show. The address put back while
    locked is the one the page held as the lock began, so it names the list shown."""
    *_, picked, _, _, locked, back = _trace(
        [
            LANDED,
            _show("watchlists"),
            {"do": "list", "id": 5},
            *_mine(67, "price"),
            _alive(67, "price", None),
            {"do": "hash", "hash": ""},
        ]
    )
    assert (picked["hash"], picked["view"]) == ("#watchlists/5", "watchlists")
    assert locked["layer"]["on"] is True
    assert (back["hash"], back["view"], back["reads"]) == ("#watchlists/5", "watchlists", [])


def test_escape_does_nothing_while_locked() -> None:
    """Escape does not close the layer, and nothing under it answers: its default is prevented,
    so the drawer, whose Escape gives way to one acted on, stays open (app.js). Free, the page's
    Escape is its own again."""
    *_, free, _, _, locked, escaped = _trace(
        [LANDED, ESCAPE, *_mine(67, "price"), _alive(67, "price", None), ESCAPE]
    )
    assert free["prevented"] is False
    assert locked["layer"]["on"] is True
    assert escaped["prevented"] is True and escaped["layer"]["on"] is True


def test_the_layer_s_mount_and_rules_stand() -> None:
    """The layer's mount is the body's child after main.app-page, so it covers the header too;
    its scrim has a value in each theme and in the light preference, as tokens.css declares its
    themes, and it fades in and out over 150 ms, the one motion of the layer (4.8)."""
    page = " ".join(_static_file("index.html").split())
    assert '</main> <div id="layer"></div> <script ' in page
    assert ':root, [data-theme="dark"] { --app-scrim: rgb(0 0 0 / 0.62); }' in page
    assert '[data-theme="light"] { --app-scrim: rgb(17 22 27 / 0.5); }' in page
    assert (
        "@media (prefers-color-scheme: light) { :root:not([data-theme]) "
        "{ --app-scrim: rgb(17 22 27 / 0.5); } }"
    ) in page
    assert "transition: opacity 150ms, visibility 0s 150ms; }" in page
    assert (
        ".app-layer.is-on { opacity: 1; visibility: visible; transition: opacity 150ms; }" in page
    )
    # off, it takes no pointer, while it fades out too, so a press as the lock lifts reaches the
    # page under it
    assert ".app-layer:not(.is-on) { pointer-events: none; }" in page


def test_cancel_in_the_layer_asks_the_server_and_is_disabled_after() -> None:
    """Cancel does what the header's Cancel does: it posts, and once the server takes it, it is
    disabled until the run ends, the notice in the panel; the state is read at once."""
    *_, locked, pressed, taken = _trace(
        [
            LANDED,
            *_mine(67, "full"),
            _alive(67, "full", None),
            CANCEL,
            {"do": "answer", "url": CANCEL_URL, "status": 200, "body": {"cancelled": True}},
        ]
    )
    assert locked["layer"]["cancel"] == "enabled"
    assert pressed["reads"] == [CANCEL_URL] and pressed["layer"]["cancel"] == "enabled"
    assert taken["reads"] == [CURRENT]
    assert taken["layer"]["cancel"] == "disabled" and taken["layer"]["keep"] is True
    assert taken["layer"]["notice"] == (
        "Cancel asked: the refresh stops after the companies in flight."
    )
