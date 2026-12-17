"""The company page's Research tab, its Slides view's frame (spec 2026-12-17 slides view, 9, 12 and
13): the bar's third view and its two buttons, the deck read once a report with the page's
header, a report with no deck, the list of the slides under which the reports on file stand, the
frames, every one in the tree, the one shown marked, their eyebrows, their numbers closed up where
the document leaves a slide out, their foot with the currency line, Previous and Next at the two
ends, All slides and Full window as classes of the view, a figure's all-zero decimals taken off,
the keys and print wired, print one slide a page, and the list above the frame below 980px.
company.js, report_parts.js, company_research_text.js, company_research.js,
company_research_records.js and company_research_slides.js run in node after the bundle and app.js
(``support.page``); ``research.mjs`` drives the tab, with the answers of its fetch, and draws what a
builder returns with each component in it drawn; the rules node cannot run are read from the
page's CSS.

The deck is ``support.slides_answers``' NOVA, report 7, the thirteen slides of the worst case the
limits allow, and its eleven of the smallest deck; the tab's answer is ``support.research_answers``'
LFOX with its shown report's id 7. Every company, figure and sentence is invented."""

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from support import page_answers
from support.page import BUNDLE, NODE, STATIC, classed, node, text
from support.slides_answers import answer, detail, research, small
from support.web import _static_file

from fairband.reports.slides import SLIDES

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

SCRIPTS = (
    STATIC / "charts.js",
    STATIC / "company.js",
    STATIC / "report_parts.js",
    STATIC / "company_research_text.js",
    STATIC / "company_research.js",
    STATIC / "company_research_records.js",
    STATIC / "company_research_slides.js",
)
DRIVER = Path(__file__).parent / "research.mjs"
TODAY = page_answers.TODAY.isoformat()
ACT = {"today": TODAY}
# Records in the bar with the count of the rows its panels draw of the synthetic records
# (tests/web/test_company_research.py).
RECORDS_VIEW = "Records 23"
NONE = "This report has no slides. An agent writes the slides when it writes a report."
DECK = "/api/reports/7/slides"


def _drive(
    store: Any, steps: list[dict[str, Any]], replies: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    """The trace of ``steps`` with the store ``store`` and the fetch's ``replies``
    (``research.mjs``)."""
    assert NODE is not None
    scripts = (BUNDLE, STATIC / "app.js", *SCRIPTS)
    done = subprocess.run(
        [NODE, str(DRIVER), *(str(script) for script in scripts)],
        input=json.dumps({"store": store, "answers": replies or {}, "steps": steps}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    trace: list[dict[str, Any]] = json.loads(done.stdout)
    assert not [step for step in trace if step["threw"]], done.stderr
    return trace


def _research(helper: str, *args: Any) -> Any:
    """What ``research.<helper>`` returns on ``args``, each component in it drawn, so a test reads
    the design system's buttons by their class (``research.mjs``, its ``call`` step)."""
    [called] = _drive({}, [{"do": "call", "helper": "research." + helper, "args": list(args)}])
    return called["result"]


def _research_slides(helper: str, *args: Any) -> Any:
    """What ``researchSlides.<helper>`` returns on ``args``, the tab's scripts loaded after
    app.js."""
    return node("researchSlides." + helper, list(args), *SCRIPTS)


def _slides(deck: dict[str, Any], state: dict[str, Any], currency: str = "") -> Any:
    """The view ``researchSlides.draw`` draws on the tab's answer, NOVA's detail, the slides'
    ``state`` and ``act.currency``, with the deck ``deck`` in its cache: the first draw reads it,
    and the second, once it landed, draws it."""
    act = ACT | {"currency": currency}
    call = {
        "do": "call",
        "helper": "researchSlides.draw",
        "args": [research(), detail(), state, act],
    }
    _, drawn = _drive({}, [call, call], {DECK: {"status": 200, "body": deck}})
    return drawn["result"]


def _mount(tab: dict[str, Any], do: str = "mount") -> dict[str, Any]:
    """The tab opened on ``tab`` with LFOX's detail."""
    return {"do": do, "answer": tab, "detail": page_answers.detail()}


def _press(name: str, words: str) -> dict[str, Any]:
    return {"do": "press", "class": name, "text": words}


PRESS_SLIDES = _press("app-research__view", "Slides")
PRESS_RECORDS = _press("app-research__view", RECORDS_VIEW)
# The driver's step in which the answers given at once land, as the deck's read lands.
WAIT = {"do": "wait"}


def _asked(trace: list[dict[str, Any]]) -> list[str]:
    """Every address of a deck the run fetched, in order."""
    return [url for step in trace for _, url in step["fetched"] if url.endswith("/slides")]


def _sent(trace: list[dict[str, Any]], url: str) -> dict[str, str]:
    """The headers the run's first fetch of ``url`` was sent with."""
    for step in trace:
        for (_, fetched), headers in zip(step["fetched"], step["headers"], strict=True):
            if fetched == url:
                return dict(headers)
    raise AssertionError(url)


def _one(tree: Any, name: str) -> dict[str, Any]:
    [found] = classed(tree, name)
    return found


def _rule(selector: str, indent: str = r"[ \t]*") -> str:
    """The declarations of the page's one rule whose line opens with ``selector``, on one line;
    with ``indent`` "  ", the one outside any ``@media`` block."""
    css = _static_file("index.html")
    ends = [m.end() for m in re.finditer(r"(?m)^" + indent + re.escape(selector), css)]
    assert len(ends) == 1, selector
    return " ".join(css[ends[0] : css.index("}", ends[0])].split())


def _media(query: str) -> str:
    """The page's one block of rules under ``@media <query>``, on one line."""
    css = _static_file("index.html")
    starts = [m.end() for m in re.finditer(r"(?m)^  @media " + re.escape(query) + r" \{\n", css)]
    assert len(starts) == 1, query
    return " ".join(css[starts[0] : css.index("\n  }\n", starts[0])].split())


# ------------------------------------------------------------------------------------- the bar


def test_the_bar_offers_three_views() -> None:
    tree = _research("bar", research(), "slides", False, ACT)
    views = classed(tree, "app-research__view")
    assert [(text(v), v["props"]["aria-selected"]) for v in views] == [
        ("Report", "false"),
        ("Slides", "true"),
        (RECORDS_VIEW, "false"),
    ]
    assert _one(tree, "app-research__line")  # the report's line stays
    assert [text(b) for b in classed(tree, "fb-btn")] == ["Full window", "Save as PDF"]


# ------------------------------------------------------------------------------------ the read


def test_a_report_with_no_deck_says_so_and_reads_nothing() -> None:
    trace = _drive({}, [_mount(research(has_slides=False)), PRESS_SLIDES])
    assert text(_one(trace[-1]["tree"], "app-slides__none")) == NONE
    assert not _asked(trace)


def test_the_deck_is_read_once_with_the_page_s_header() -> None:
    replies = {DECK: {"status": 200, "body": answer()}}
    steps = [_mount(research()), PRESS_SLIDES, WAIT, PRESS_RECORDS, PRESS_SLIDES]
    trace = _drive({}, steps, replies)
    assert _asked(trace) == [DECK]
    assert _sent(trace, DECK)["X-Fairband-Request"] == "1"
    assert len(classed(trace[-1]["tree"], "app-slides__frame")) == 13


# -------------------------------------------------------------------------- the list and frames


def test_the_list_the_frames_and_the_steps() -> None:
    tree = _slides(answer(), {"at": 0, "all": False, "full": False})
    names = classed(_one(tree, "app-slides__list"), "app-slides__link")
    assert text(names[0]) == "The call1" and text(names[12]) == "Risks and kill criteria13"
    on = [
        f["props"]["data-slide"]
        for f in classed(tree, "app-slides__frame")
        if "is-on" in f["props"]["className"]
    ]
    assert on == ["call"]
    assert text(_one(tree, "app-slides__count")) == "1 / 13"
    previous, following = (b for b in classed(tree, "fb-btn") if text(b) in ("Previous", "Next"))
    assert previous["props"]["disabled"] and not following["props"].get("disabled")
    last = _slides(answer(), {"at": 12, "all": False, "full": False})
    assert text(_one(last, "app-slides__count")) == "13 / 13"


def test_left_out_slides_close_the_numbers() -> None:
    tree = _slides(small(), {"at": 0, "all": False, "full": False})
    frames = classed(tree, "app-slides__frame")
    assert [f["props"]["data-slide"] for f in frames] == [
        k for k in SLIDES if k not in ("outlook", "claims")
    ]
    assert [text(_one(f, "app-slides__eyebrow"))[:2] for f in frames] == [
        f"{n:02d}" for n in range(1, 12)
    ]
    assert text(_one(tree, "app-slides__count")) == "1 / 11"


def test_all_slides_and_full_window_are_classes_of_the_view() -> None:
    every = _slides(answer(), {"at": 0, "all": True, "full": False})
    assert "app-slides--all" in every["props"]["className"]
    full = _slides(answer(), {"at": 0, "all": False, "full": True})
    assert "app-slides--full" in full["props"]["className"]


def test_the_foot() -> None:
    tree = _slides(answer(), {"at": 0, "all": False, "full": False})
    frame = classed(tree, "app-slides__frame")[4]
    foot = text(_one(frame, "app-slides__foot"))
    assert foot.startswith("NOVA") and "Nova Works Inc." in foot and foot.endswith("5 / 13")


def test_the_foot_carries_the_currency_line() -> None:
    line = "Statements in EUR. Value and price in USD, per ADS."
    tree = _slides(answer(), {"at": 0, "all": False, "full": False}, currency=line)
    assert all(
        line in text(_one(f, "app-slides__foot")) for f in classed(tree, "app-slides__frame")
    )


def test_a_read_that_cannot_be_parsed_says_the_slides_did_not_load() -> None:
    replies = {DECK: {"status": 200, "unreadable": True}}
    trace = _drive({}, [_mount(research()), PRESS_SLIDES, WAIT], replies)
    tree = trace[-1]["tree"]
    assert text(_one(tree, "app-slides__error")) == (
        "The slides did not load: the body is not JSON."
    )
    assert classed(tree, "app-slides__wait") == []


def test_another_revision_reads_its_own_deck() -> None:
    replies = {
        DECK: {"status": 200, "body": answer()},
        "/api/reports/8/slides": {"status": 200, "body": small()},
    }
    first = _drive({}, [_mount(research()), PRESS_SLIDES, WAIT], replies)
    second = _drive({}, [_mount(research(shown=8)), PRESS_SLIDES, WAIT], replies)
    assert len(classed(first[-1]["tree"], "app-slides__frame")) == 13
    assert len(classed(second[-1]["tree"], "app-slides__frame")) == 11


# ------------------------------------------------------------------------------------ the figures


def test_a_round_figure_shows_no_zero_decimals() -> None:
    assert _research_slides("tidy", "9.0% and $291.00, $12.50, 1.20x, 10.05") == (
        "9% and $291, $12.50, 1.20x, 10.05"
    )


# ------------------------------------------------------------------------- the keys and print


def test_the_keys_and_print_are_wired_as_text() -> None:
    script = (STATIC / "company_research_slides.js").read_text()
    assert "document.addEventListener('keydown'" in script
    for key in ("'ArrowLeft'", "'ArrowRight'", "'Escape'"):
        assert key in script
    assert "window.print()" in script


def test_print_draws_every_slide_one_a_page() -> None:
    page = (STATIC / "index.html").read_text()
    assert page.count("@page slides { size: 1200px 675px; margin: 0; }") == 1
    printed = _media("print")
    assert ".app-research--slides .app-slides__frame { display: flex; page: slides;" in printed
    assert "break-after: page;" in printed and "print-color-adjust: exact;" in printed
    assert (
        ".app-research--slides :is(.app-slides__list, .app-slides__nav) { display: none" in printed
    )
    # nothing after the page's main, which, empty, would still open a page of the printer's size
    assert ".app-page:has(.app-research--slides) ~ * { display: none !important; }" in printed


def test_a_chart_s_bar_changes_with_no_motion() -> None:
    assert _rule(".app-slides .fb-c__bar {", "  ") == "transition: none;"


def test_below_980_px_the_list_stands_above_the_frame() -> None:
    assert ".app-slides { grid-template-columns: minmax(0, 1fr); }" in _media("(width < 980px)")
    # the rule of the two columns stands before the block, which a later rule would undo
    assert "grid-template-columns: 196px minmax(0, 1fr);" in _rule(".app-slides {", "  ")
    css = _static_file("index.html")
    assert css.index("\n  .app-slides {") < css.index("\n  @media (width < 980px) {")
