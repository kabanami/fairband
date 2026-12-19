"""The company page's Research tab, its Slides view (spec 2026-12-17 slides view, 9, 10, 12 and
13). The frame: the bar's third view and its two buttons, the deck read once a report with the
page's header, a report with no deck, the list of the slides under which the reports on file
stand, the frames, every one in the tree, the one shown marked, their eyebrows, their numbers
closed up where the document leaves a slide out, their foot with the currency line, Previous and
Next at the two ends, All slides and Full window as classes of the view, a figure's all-zero
decimals taken off, the keys and print wired, print one slide a page, and the list above the frame
below 980px. The bodies of slides 1 to 6: each quantity the number check reads, its footnotes in
its hover and no footnote mark, the heads as bands, a part the read leaves empty left out, the
business's shares the server's, the moat's sources the strongest first, the charts, the quarter's
table, the outlook's steps in their tones with "was" and the earlier outlook after them, and its
column of the gap to the analysts' average left out where no row gives one.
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
from support.page import BUNDLE, NODE, STATIC, classed, elements, node, text
from support.slides_answers import (
    answer,
    answer_with_segments,
    detail,
    refused,
    research,
    small,
)
from support.web import _static_file

from fairband.reports.slides import MOAT_SOURCES, SLIDES, figures_of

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


def _body(key: str, deck: dict[str, Any] | None = None) -> Any:
    """What ``researchSlides.slides[key]`` draws for the slide of that key of ``answer()``, or of
    ``deck``, each component in it drawn."""
    made = answer() if deck is None else deck
    [slide] = [s for s in made["slides"] if s["key"] == key]
    call = {"do": "call", "helper": "researchSlides.slides." + key, "args": [slide, made]}
    [called] = _drive({}, [call])
    return called["result"]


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
        k for k in SLIDES if k not in ("segments", "outlook", "claims")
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
    assert classed(tree, "app-slides__reading") == []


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


@pytest.mark.parametrize(
    ("written", "drawn"),
    [
        ("$12.00 to $12.50", "$12.00 to $12.50"),
        ("$7.00 to $9.00", "$7 to $9"),
        ("31.0% to 43.0%", "31% to 43%"),
        ("31.0% to 43.5%", "31.0% to 43.5%"),
        ("$1.70 to $1.80 billion", "$1.70 to $1.80 billion"),
        ("EUR 5.00 to EUR 5.25 million", "EUR 5.00 to EUR 5.25 million"),
        ("$12 to $12.50", "$12 to $12.50"),  # the page adds no decimal
        ("18.0x to 22.5x", "18.0x to 22.5x"),
        ("$150.00 to $150.00", "$150 to $150"),
        ("9.0%", "9%"),  # one figure, as before
        ("$291.00", "$291"),
        ("$12.50", "$12.50"),
    ],
)
def test_a_range_field_keeps_the_decimals_of_both_its_ends(written: str, drawn: str) -> None:
    """A range takes the zero decimals off its two ends only where neither end has another
    decimal: either end that needs its decimals keeps both ends' as written (the founder,
    2026-12-18, B-441). A figure alone is tidied as before."""
    deck = answer()
    deck["slides"][5]["fields"]["groups"][0]["rows"][0]["range"] = written
    [first, *_] = classed(_body("outlook", deck), "app-slides__range")
    assert text(first) == drawn


def _slide_of(deck: dict[str, Any], key: str) -> dict[str, Any]:
    [slide] = [s for s in deck["slides"] if s["key"] == key]
    return slide


def test_an_earlier_outlook_and_a_proof_keep_the_decimals_of_both_ends() -> None:
    """Every figure or range field is drawn whole by one rule: an outlook row's ``before`` and a
    case's proof as its ``range`` is."""
    deck = answer()
    _slide_of(deck, "outlook")["fields"]["groups"][0]["rows"][0]["before"] = "$12.00 to $12.50"
    _slide_of(deck, "bull")["fields"]["points"][0]["proof"][0]["figure"] = "18.0x to 22.5x"
    [was, *_] = classed(_body("outlook", deck), "app-slides__outlook-before")
    assert text(was) == "was $12.00 to $12.50"
    [proof, *_] = classed(_body("bull", deck), "app-slides__proof")
    assert text(_one(proof, "app-slides__figure")) == "18.0x to 22.5x"


@pytest.mark.parametrize(
    ("words", "drawn"),
    [
        ("An outlook of $12.00 to $12.50 a share.", "An outlook of $12.00 to $12.50 a share."),
        ("An outlook of $7.00 to $9.00 a share.", "An outlook of $7 to $9 a share."),
        ("Some EUR 5.00 to EUR 5.25 million.", "Some EUR 5.00 to EUR 5.25 million."),
        ("A margin of 31.0% to 43.5% of it.", "A margin of 31.0% to 43.5% of it."),
        ("A margin of 31.0% to 43.0% before.", "A margin of 31% to 43% before."),
        # the unit on the second end alone, as a range field may write it
        ("A margin of 31.0 to 43.5% next year.", "A margin of 31.0 to 43.5% next year."),
        ("A multiple of 18.0 to 22.5x.", "A multiple of 18.0 to 22.5x."),
        # other words between, or two units: two figures, each tidied alone
        ("From $12.00 in May to $12.50 in June.", "From $12 in May to $12.50 in June."),
        ("Up 43.5% to $12.00.", "Up 43.5% to $12."),
    ],
)
def test_a_range_in_words_keeps_the_decimals_of_both_its_ends(words: str, drawn: str) -> None:
    """Two figures of one unit, on each end or on the second alone, joined by " to " in a field of
    words are a range, a currency's code between " to " and the second figure or not; two with
    other words between them, or of two units, are two figures, each tidied alone."""
    assert text(_research_slides("cited", "call.thesis", words, {})) == drawn


@pytest.mark.parametrize(
    ("low", "high", "drawn"),
    [
        ("$1,200.00", "$1,250.50", ["$1,200.00", "$1,250.50"]),
        ("$1,200.00", "$1,250.00", ["$1,200", "$1,250"]),
        ("−7.0%", "+4.25%", ["−7.0%", "+4.25%"]),
        ("+11.0%", "−13.0%", ["+11%", "−13%"]),
    ],
)
def test_a_range_s_two_ends_are_tidied_as_one(low: str, high: str, drawn: list[str]) -> None:
    """``tidyEnds``, the one rule of the three places: a thousands separator and a sign are no
    decimal, so an uneven pair keeps both ends as written and an even pair is tidied."""
    assert _research_slides("tidyEnds", low, high) == drawn


def test_a_range_s_figures_in_words_keep_their_hover() -> None:
    """Only the printed text of a range's end changes: its hover is still found under the
    quantity as written, and its colour by its own sign."""
    words = "Management now sees $12.00 to $12.50 a share, +1.0% to +1.5% over the year."
    notes = {
        "call.thesis": {
            "$12.00": "[1] the low end",
            "$12.50": "[2] the top",
            "+1.0%": "[3] the low growth",
            "+1.5%": "[4] the top growth",
        }
    }
    figures = classed(_research_slides("cited", "call.thesis", words, notes), "figure")
    assert [(text(f), f["props"]["title"]) for f in figures] == [
        ("$12.00", "[1] the low end"),
        ("$12.50", "[2] the top"),
        ("+1.0%", "[3] the low growth"),
        ("+1.5%", "[4] the top growth"),
    ]
    assert all("app-slides__dir--up" in f["props"]["className"] for f in figures[2:])


@pytest.mark.parametrize(
    ("band", "pe", "close", "multiples"),
    [
        ((12.0, 12.5), (18.0, 22.5), "$12.00 to $12.50", "18.0x to 22.5x"),
        ((7.0, 9.0), (7.0, 9.0), "$7 to $9", "7x to 9x"),
    ],
)
def test_the_server_s_ranges_keep_the_decimals_of_both_ends(
    band: tuple[float, float], pe: tuple[float, float], close: str, multiples: str
) -> None:
    """The call's "Close to the value" and the valuation's multiples across the band and its
    "across the band, $X to $Y" are two figures of the server's drawn as a range: both formatted,
    then tidied as one."""
    deck = answer()
    levels = deck["slides"][0]["server"]["levels"]
    levels["fairLow"], levels["fairHigh"] = band
    forward = deck["slides"][10]["server"]["peForward"]
    forward["atFairLow"], forward["atFairHigh"] = pe
    pairs = {
        text(_one(p, "app-slides__label")): text(_one(p, "app-slides__figure"))
        for p in classed(_body("call", deck), "app-slides__pair")
    }
    assert pairs["Close to the value"] == close
    valuation = _body("valuation", deck)
    figures = [text(f) for f in classed(_one(valuation, "app-slides__pe"), "app-slides__figure")]
    assert figures[1] == multiples
    labels = [text(t) for t in classed(_one(valuation, "app-slides__pe"), "app-slides__stat-label")]
    assert labels[1] == "across the band, " + close


def test_the_page_finds_each_quantity_the_check_reads() -> None:
    """The read keys a footnote by a quantity as the number check reads it in a field of words
    (``slides.figures_of``), so the page finds the same quantities, each as written: a sign, a
    + written directly before it among them, a currency's letters, a scale word and a
    parenthesis kept; a year, a date, a day beside a month, a one-digit count and a section's
    number none; and a + that is no sign, in a sum, after a word or after a number, is left
    out of the figure and its colour."""
    words = (
        "Revenue rose 12.5% to $2,310 million in fiscal 2025, and to SEK 50.00 billion (−3.0%) by "
        "12 Nov 2026; 15.3 times earnings, 1.25x, 2.1 percentage points, EUR 1,200 million, "
        "US$4.2bn, 3 rivals, section 12, 2026-11-20, a 10-K and 401k plans; +6.1% on 1.8 bn, "
        "+$150 on +12 stores; 2.25% + 1.5% from R&D+ over 10+ years, R&D+12.5% and 3+6.25%."
    )
    found = figures_of(words, False)
    notes = {"call.thesis": {q: q for q in found}}
    drawn = _research_slides("cited", "call.thesis", words, notes)
    assert [f["props"]["title"] for f in classed(drawn, "figure")] == found
    rising = [text(f) for f in classed(drawn, "app-slides__dir--up")]
    assert rising == ["+6.1%", "+$150", "+12"]
    # what a figure shows is tidied, never the key it is looked up by
    shown = words.replace("50.00 billion", "50 billion").replace("(−3.0%)", "(−3%)")
    assert text(drawn) == shown


def test_the_call() -> None:
    tree = _body("call")
    heads = [text(b) for b in classed(tree, "app-slides__band")]
    assert heads[:2] == ["Reasons for", "Main risks"]
    assert heads[2].startswith("Reviewed value a share") and heads[2].lower().endswith("hold")
    assert text(_one(tree, "app-slides__value")).startswith("$120")
    pairs = {
        text(_one(p, "app-slides__label")): text(_one(p, "app-slides__figure"))
        for p in classed(tree, "app-slides__pair")
    }
    assert pairs == {
        "Buy at or below": "$84",
        "Close to the value": "$108 to $132",
        "Forward P/E at the value": "24x",
        "Forward P/E at the price": "20x",
    }
    [meter] = classed(tree, "app-slides__meter")
    # a round figure shows no ".0" on the bundle's meter either (its ``tidy``)
    labels = [text(t) for t in classed(meter, "fb-band__tier-label--low")]
    labels += [text(t) for t in classed(meter, "fb-band__tier-label--high")]
    assert labels == ["$108", "$132"] and text(_one(meter, "fb-band__price")) == "$100"


def test_the_days_line_sets_its_price_as_a_figure() -> None:
    """Where no meter draws the price, the days line names it, set in mono as the slide's other
    figures are (the brand book: numbers in mono)."""
    foots = _one(_body("call", refused()), "app-slides__foots")
    [price] = classed(foots, "app-slides__num")
    assert "figure" in price["props"]["className"].split() and text(price) == "$100"
    assert text(foots).startswith("Data ") and "Price $100, " in text(foots)
    assert classed(_one(_body("call"), "app-slides__foots"), "app-slides__num") == []


@pytest.mark.parametrize(
    ("amount", "shown"),
    [
        (3.81e12, "3.81T"),  # TWD: a trillion scale, not 3810B
        (4.5e13, "45T"),  # JPY
        (999.6e6, "1B"),  # rounded at its scale it reaches a thousand: one scale up, not 1000M
        (999.7e3, "1M"),
        (21.4e9, "21.4B"),
        (520e6, "520M"),
        (52_400.0, "52.4K"),
        (-3.1e8, "−310M"),
        # no needless zero at the end of the decimals, never one of the whole part
        (8.7e9, "8.7B"),
        (4e9, "4B"),
        (1.05e9, "1.05B"),
        (1.42e9, "1.42B"),
        (100e9, "100B"),
        (-2.5e6, "−2.5M"),
    ],
)
def test_a_bar_s_figure_is_three_figures_in_its_scale(amount: float, shown: str) -> None:
    assert _research_slides("compact", amount) == shown


def test_a_part_with_nothing_to_show_is_left_out() -> None:
    tree = _body("call", refused())
    assert classed(tree, "app-slides__meter") == [] and classed(tree, "app-slides__pair") == []
    assert classed(_body("valuation", refused()), "app-slides__bridge") == []
    assert classed(_body("price", refused()), "fb-c") == []


def test_a_figure_of_a_field_has_its_footnote() -> None:
    deck = answer()
    # answer()'s thesis holds no $150.00: the sentence of the smallest deck's thesis
    deck["slides"][0]["fields"]["thesis"] = "The price of $150.00 sits inside the fair band."
    deck["notes"] = {"call.thesis": {"$150.00": "[1] The price, 20 Nov 2026."}}
    [figure] = [f for f in classed(_body("call", deck), "figure") if text(f) == "$150"]
    assert figure["props"]["title"] == "[1] The price, 20 Nov 2026."


def test_a_figure_of_a_slide_s_title_has_its_footnote() -> None:
    """The title is a field of words of its slide (``call.title``): its figures stand as a
    body's do, each with its footnote."""
    deck = answer()
    [call] = deck["slides"][:1]
    call["fields"]["title"] = "Hold: the price of $100.00 is below the value."
    deck["notes"] = {"call.title": {"$100.00": "[2] The price."}}
    foot = {"symbol": "NOVA", "words": "Nova Works Inc.", "total": 13}
    frame = _research_slides("slide", call, deck, foot, True)
    [title] = classed(frame, "app-slides__title")
    assert text(title) == "Hold: the price of $100 is below the value."
    [figure] = classed(title, "figure")
    assert figure["props"]["title"] == "[2] The price."


def test_a_figure_field_has_every_footnote_under_its_path() -> None:
    """A figure or a range field is one figure on the slide: its hover holds every footnote of
    the field's path, one a line, a range's two keys among them, the first a built text that is
    not in the field."""
    deck = answer()
    path = "outlook.groups[0].rows[0].range"
    deck["slides"][5]["fields"]["groups"][0]["rows"][0]["range"] = "$2,310 to $2,340 million"
    deck["notes"] = {path: {"$2,310 million": "[9] the low end", "$2,340 million": "[10] the top"}}
    ranges = classed(_body("outlook", deck), "app-slides__range")
    [shown] = [f for f in ranges if f["props"].get("title")]
    assert text(shown) == "$2,310 to $2,340 million"
    assert shown["props"]["title"] == "[9] the low end\n[10] the top"


def test_no_body_draws_a_footnote_mark() -> None:
    for key in SLIDES:
        assert classed(_body(key, answer_with_segments()), "fb-cite") == [], key


def test_the_business() -> None:
    tree = _body("business")
    groups = classed(tree, "app-slides__band")
    assert len(groups) == len(answer()["slides"][1]["fields"]["groups"])
    assert "%" in text(groups[0])  # the group's share, the server's
    assert len(classed(tree, "app-slides__strip-part")) == 7  # a part a line
    assert classed(tree, "app-slides__note") == []  # the tallest slide has none
    deck = answer()
    deck["slides"][1]["fields"]["note"] = {"name": "Interest", "text": "Income on funds held."}
    assert len(classed(_body("business", deck), "app-slides__note")) == 1
    deck["slides"][1]["shares"]["groups"][0]["items"][0] = 0.25  # the server's, not the fields'
    first = classed(_body("business", deck), "app-slides__strip-part")[0]
    assert first["props"]["style"]["flexBasis"] == "25%"


def test_the_business_s_growth_column_is_true_of_a_year_and_of_a_quarter() -> None:
    """A line's growth is over the period the slide names against the same period a year before,
    a fiscal year or a quarter, so the column's head names no period: "Year on year", no wider
    than the head it replaced, since the worst case's drivers fill their column to the pixel."""
    deck = answer()
    for period in ("Fiscal 2026", "The quarter to 30 Sep 2026"):
        deck["slides"][1]["fields"]["period"] = period
        heads = [text(c) for c in classed(_body("business", deck), "app-slides__th")]
        assert heads == [
            "Product line",
            "Revenue",
            "Share",
            "Year on year",
            "What drives it",
        ]


def test_a_line_with_no_growth_shows_a_dash() -> None:
    deck = answer()
    del deck["slides"][1]["fields"]["groups"][0]["items"][1]["growth"]
    rows = classed(_body("business", deck), "app-slides__tr")
    growth = [r["props"]["children"][3] for r in rows]  # the name, revenue, share and growth
    assert [len(classed(g, "app-slides__dash")) for g in growth] == [0, 1, 0, 0, 0, 0, 0]
    assert text(growth[1]) == "—"


def test_the_moat_s_sources_stand_the_strongest_first() -> None:
    deck = answer()
    sources = deck["slides"][2]["fields"]["sources"]
    for key, strength in zip(MOAT_SOURCES, (2, 3, 1, 2, 3), strict=True):
        sources[key]["strength"] = strength
    names = [text(n) for n in classed(_body("moat", deck), "app-slides__source-name")]
    assert names == [
        "Switching costs",
        "Efficient scale",
        "Brand",
        "Cost advantages",
        "Network effect",
    ]
    assert len(classed(_body("moat", deck), "app-slides__phase")) == 1


def test_the_financial_record() -> None:
    tree = _body("financials")
    assert len(classed(tree, "fb-c")) == 3
    assert text(classed(tree, "fb-c__endlabel")[-1]) == "9%"  # the hurdle rate's, tidied
    assert len(classed(tree, "fb-c__over")) == 1  # the margin, on the revenue chart alone
    assert [text(label) for label in classed(tree, "app-slides__stat-label")] == [
        "free cash flow over net income",
        "stock pay over revenue",
        "net debt over EBITDA",
        "interest coverage",
        "Altman Z″",
        "Piotroski F, of 9",
    ]


def test_the_last_quarter() -> None:
    tree = _body("quarter")
    assert len(classed(tree, "fb-c")) == 2
    assert [text(h) for h in classed(tree, "app-slides__th")] == [
        "",
        "The quarter",
        "A year before",
        "Change",
        "Analysts' average",
        "Surprise",
    ]
    rows = classed(tree, "app-slides__tr")
    assert len(rows) == 5 and "app-slides__dir--up" in str(rows[0])


def _segments(deck: dict[str, Any]) -> dict[str, Any]:
    """The server's table of ``deck``'s quarter by segment, to change before a draw."""
    table: dict[str, Any] = _slide_of(deck, "segments")["server"]
    return table


def _lines(tree: Any) -> dict[str, list[dict[str, Any]]]:
    """Each row of a line of the quarter by segment, by the line's name: its cells in order, the
    name, the revenue, each quarter's growth, the change and the word."""
    rows = classed(tree, "app-slides__tr")
    cells = [[e for e in elements(r) if e["type"] == "td"] for r in rows]
    return {text(c[0]): c for c in cells}


def _sides(deck: dict[str, Any]) -> list[str | None]:
    """The right side of each group's band, ``None`` where it has none."""
    bands = classed(_body("segments", deck), "app-slides__band")
    sides = [classed(b, "app-slides__band-side") for b in bands]
    return [text(s[0]) if s else None for s in sides]


def test_the_quarter_by_segment() -> None:
    tree = _body("segments", answer_with_segments())
    assert [text(h) for h in classed(tree, "app-slides__th")] == [
        "Segment",
        "Revenue, Q1 27, $ million",
        "Q3 26",
        "Q4 26",
        "Q1 27",
        "Change, points",
        "Growth is",
    ]
    assert text(_one(tree, "app-slides__over")) == "Revenue growth on the year before"
    words = {text(w): w["props"]["className"] for w in classed(tree, "app-slides__word")}
    assert "app-slides__dir--up" in words["Accelerating"]
    assert (
        "app-slides__dir--down" in words["Decelerating"]
        and "app-slides__dir--down" in words["Declining"]
    )
    assert (
        "app-slides__dir" not in words["Steady"] and "app-slides__dir" not in words["Line changed"]
    )


def test_a_group_s_band_states_what_the_table_holds() -> None:
    """A group's band: its name, and at its right its revenue, up or down and its growth, then its
    margin now against the margin a year before; each part left out where the table has none, so
    a group with neither has its name alone, and a revenue with no growth stands alone."""
    deck = answer_with_segments()
    bands = classed(_body("segments", deck), "app-slides__band")
    assert [text(_one(b, "app-slides__band-name")) for b in bands] == ["Platforms", "Licensing"]
    assert _sides(deck) == [
        "$1,480 million, up 15.2%. Operating margin 26.2%, against 24.1% a year before.",
        None,
    ]
    group = _segments(deck)["groups"][0]
    group["revenue"]["growth"], group["margin"]["ago"] = -0.04, None
    assert _sides(deck)[0] == "$1,480 million, down 4%. Operating margin 26.2%."
    group["revenue"]["growth"], group["margin"] = None, None
    assert _sides(deck)[0] == "$1,480 million."


@pytest.mark.parametrize(
    ("growth", "side"),
    [
        (0.0, "$1,480 million, flat."),
        (0.0004, "$1,480 million, flat."),
        (-0.0004, "$1,480 million, flat."),
        (0.001, "$1,480 million, up 0.1%."),
    ],
)
def test_a_group_s_growth_that_shows_as_zero_is_flat(growth: float, side: str) -> None:
    """A word claims no direction its figure does not show: a growth that shows as 0% after its
    rounding is "flat", with no figure, no "up" and no "down"."""
    deck = answer_with_segments()
    group = _segments(deck)["groups"][0]
    group["revenue"]["growth"], group["margin"] = growth, None
    assert _sides(deck)[0] == side


def test_a_missing_figure_is_a_dash() -> None:
    """Data feeds has no growth in Q4 26, so no change and no word: each a dash."""
    cells = _lines(_body("segments", answer_with_segments()))["Data feeds"]
    assert [text(c) for c in cells] == ["Data feeds", "39", "+5%", "—", "+8%", "—", "—"]
    assert [len(classed(c, "app-slides__dash")) for c in cells] == [0, 0, 0, 1, 0, 1, 1]


def test_a_changed_line_shows_line_changed_and_no_change() -> None:
    cells = _lines(_body("segments", answer_with_segments()))["Retail apps"]
    assert [text(c) for c in cells] == [
        "Retail apps",
        "65",
        "+12%",
        "—",
        "+27%",
        "—",
        "Line changed",
    ]
    assert classed(cells[5], "app-slides__dash") and "app-slides__dir" not in str(cells[5])


def test_a_round_growth_shows_no_zero_decimals() -> None:
    """Each growth in percent to one decimal with its sign, the change in points the same with no
    unit, a fall with a minus sign, and a round figure with no ".0": +9%, not +9.0%."""
    deck = answer_with_segments()
    _segments(deck)["groups"][0]["lines"][1]["change"] = -4.0
    lines = _lines(_body("segments", deck))
    assert [text(c) for c in lines["Cloud seats"][1:]] == [
        "820",
        "+9%",
        "+10.5%",
        "+13%",
        "+2.5",
        "Accelerating",
    ]
    assert [text(c) for c in lines["Device kits"][5:]] == ["−4", "Decelerating"]
    assert [text(c) for c in lines["Patent pool"][1:6]] == ["96", "+2.1%", "−1.2%", "−3.4%", "−2.2"]
    # the change takes the colour of its word, the newest growth is the heavier
    assert "app-slides__dir--up" in str(lines["Cloud seats"][5])
    assert "app-slides__dir--down" in str(lines["Patent pool"][5])
    assert "app-slides__dir" not in str(lines["Field services"][5])
    assert "app-slides__shift" in lines["Field services"][5]["props"]["className"]
    assert "app-slides__now" in lines["Cloud seats"][4]["props"]["className"]
    assert "app-slides__then" in lines["Cloud seats"][2]["props"]["className"]


@pytest.mark.parametrize(
    ("growth", "shown"),
    [
        (12.345, "1234.5%"),  # a growth past a thousand percent
        (0.0115, "1.1%"),  # on a rounding edge: 1.15 in binary is a hair under it
    ],
)
def test_a_growth_reads_the_same_in_a_line_and_in_its_band(growth: float, shown: str) -> None:
    """One formatter writes a growth in percent on the slide, the one the other slides use: a
    growth reads the same figure in a line's cell and in a group's band."""
    deck = answer_with_segments()
    group = _segments(deck)["groups"][0]
    group["revenue"]["growth"], group["margin"] = growth, None
    group["lines"][0]["growth"][2] = growth
    assert text(_lines(_body("segments", deck))["Cloud seats"][4]) == "+" + shown
    assert _sides(deck)[0] == f"$1,480 million, up {shown}."


def test_a_small_table_s_revenue_takes_one_decimal() -> None:
    """Where the largest revenue of the table is under 100 million, each revenue in millions takes
    one decimal, a round one none."""
    deck = answer_with_segments()
    table = _segments(deck)
    table["groups"][0]["revenue"]["now"] = 14.8e6
    for group in table["groups"]:
        for line in group["lines"]:
            line["revenue"] /= 100
    table["groups"][0]["lines"][1]["revenue"] = 4e6
    lines = _lines(_body("segments", deck))
    assert [text(lines[name][1]) for name in ("Cloud seats", "Device kits", "Data feeds")] == [
        "8.2",
        "4",
        "0.4",
    ]
    side = _sides(deck)[0]
    assert side is not None and side.startswith("$14.8 million, up 15.2%.")


def test_a_figure_s_hover_names_its_filing() -> None:
    """A line's revenue names the filing, sheet and row it was read from, each growth its own,
    a fourth quarter's both filings; the group's revenue its own too."""
    deck = answer_with_segments()
    line = _segments(deck)["groups"][0]["lines"][0]
    tree = _body("segments", deck)
    figures = classed(_lines(tree)["Cloud seats"][1], "app-slides__num")
    for cell in _lines(tree)["Cloud seats"][2:5]:
        figures += classed(cell, "app-slides__num")
    assert [f["props"]["title"] for f in figures] == [line["revenueSource"], *line["sources"]]
    assert figures[2]["props"]["title"].startswith("The annual report of 2026, sheet")
    assert ", less the quarterly report of Q3 2026, sheet" in figures[2]["props"]["title"]
    band = classed(tree, "app-slides__band")[0]
    [revenue] = [f for f in classed(band, "app-slides__num") if f["props"].get("title")]
    assert revenue["props"]["title"] == _segments(deck)["groups"][0]["revenue"]["source"]


def test_another_currency_stands_in_the_revenue_s_head() -> None:
    deck = answer_with_segments()
    _segments(deck)["currency"] = "EUR"
    tree = _body("segments", deck)
    assert text(classed(tree, "app-slides__th")[1]) == "Revenue, Q1 27, EUR million"
    side = _sides(deck)[0]
    assert side is not None and side.startswith("EUR 1,480 million, up 15.2%.")


def test_a_note_stands_under_the_table_its_name_in_bold() -> None:
    deck = answer_with_segments()
    note = _slide_of(deck, "segments")["fields"]["notes"][0]
    note["text"] = "Retail apps grew +27% with the games store."
    deck["notes"] = {"segments.notes[0].text": {"+27%": "[8] the quarterly report"}}
    [shown] = classed(_one(_body("segments", deck), "app-slides__notes"), "app-slides__small")
    assert text(shown) == "Retail appsRetail apps grew +27% with the games store."
    assert [text(b) for b in elements(shown) if b["type"] == "b"] == ["Retail apps"]
    [figure] = classed(shown, "figure")
    assert figure["props"]["title"] == "[8] the quarterly report"


def test_the_list_holds_fourteen_slides() -> None:
    """With the quarter by segment the deck has fourteen slides, the segments sixth, and Next
    from the last quarter shows it."""
    replies = {DECK: {"status": 200, "body": answer_with_segments()}}
    steps = [
        _mount(research()),
        PRESS_SLIDES,
        WAIT,
        _press("app-slides__link", "The last quarter5"),
        _press("fb-btn", "Next"),
    ]
    tree = _drive({}, steps, replies)[-1]["tree"]
    names = [text(n) for n in classed(_one(tree, "app-slides__list"), "app-slides__link")]
    assert len(names) == 14 and names[5] == "The quarter by segment6"
    assert names[13] == "Risks and kill criteria14"
    assert text(_one(tree, "app-slides__count")) == "6 / 14"
    [on] = [f for f in classed(tree, "app-slides__frame") if "is-on" in f["props"]["className"]]
    assert on["props"]["data-slide"] == "segments"


def test_the_outlook_s_steps_take_their_tone() -> None:
    tree = _body("outlook")
    tones = {text(s): s["props"]["className"] for s in classed(tree, "app-slides__step")}
    assert "app-slides__dir--up" in tones["Raised"] and "app-slides__dir--down" in tones["Cut"]
    assert "app-slides__dir" not in tones["Held"] and "app-slides__dir" not in tones["First given"]
    assert [text(b) for b in classed(tree, "app-slides__band")][-2:] == ["For", "Against"]


def test_an_outlook_with_no_move_gives_its_place_to_the_points() -> None:
    """With no move on the next trading day the side leaves out its band and note, and the points
    for and against stand at its top; with no point either, the table takes the slide's width."""
    deck = answer()
    fields = deck["slides"][5]["fields"]
    del fields["move"], fields["move_note"]
    tree = _body("outlook", deck)
    bands = [text(b) for b in classed(tree, "app-slides__band")]
    assert "The price on the next trading day" not in bands and bands[-2:] == ["For", "Against"]
    assert classed(tree, "app-slides__move") == []
    side = _one(tree, "app-slides__side")
    assert text(classed(side, "app-slides__band")[0]) == "For"
    del fields["positives"], fields["negatives"]
    tree = _body("outlook", deck)
    assert classed(tree, "app-slides__side") == []
    assert "app-slides__cols--one" in tree["props"]["className"]


OUTLOOK_HEADS = ["", "The outlook now", "Against the earlier outlook"]
GAP_HEAD = "Against the analysts' average"


def _outlook_rows(deck: dict[str, Any]) -> list[dict[str, Any]]:
    """The outlook's rows of ``deck``, its first group's and then its second's."""
    return [r for g in deck["slides"][5]["fields"]["groups"] for r in g["rows"]]


def _spans(tree: Any) -> list[int]:
    """The columns each group's band spans, in order."""
    return [e["props"]["colSpan"] for e in elements(tree) if "colSpan" in e["props"]]


def test_an_outlook_row_draws_its_earlier_outlook_after_its_step() -> None:
    """The step cell draws the step word, then "was" and the earlier outlook as a figure field is
    drawn, tidied, its hover every footnote under the row's ``before``; a row with no earlier
    outlook, the one first given, draws the step word alone."""
    deck = answer()
    path = "outlook.groups[0].rows[0].before"
    first = _outlook_rows(deck)[0]
    first["before"] = "$1.70 to $1.80 billion"
    deck["notes"] = {path: {"$1.70 billion": "[11] the low end", "$1.80 billion": "[12] the top"}}
    cells = classed(_body("outlook", deck), "app-slides__steptd")
    words = [text(_one(c, "app-slides__step")) for c in cells]
    assert words == ["Raised", "Held", "Cut", "First given", "Raised", "Held"]
    was = _one(cells[0], "app-slides__outlook-before")
    assert text(was) == "was $1.70 to $1.80 billion"
    [earlier] = classed(was, "app-slides__num")
    assert text(earlier) == "$1.70 to $1.80 billion"
    assert earlier["props"]["title"] == "[11] the low end\n[12] the top"
    assert text(_one(cells[1], "app-slides__outlook-before")) == "was $2,280 to $2,320 million"
    assert text(cells[3]) == "First given"
    assert classed(cells[3], "app-slides__outlook-before") == []
    assert classed(_body("outlook", deck), "app-slides__outlook-note") == []  # no note


def test_a_wrapped_earlier_outlook_starts_flush_with_the_step() -> None:
    """The 10px between the step word and "was" is the step word's own margin, so where "was" and
    the earlier outlook wrap under the step they start flush with it; a row's padding is the
    quarter slide's 6px, which leaves room for a row or two wrapped."""
    assert _rule(".app-slides__steptd > .app-slides__step:not(:last-child) {") == (
        "margin-right: 10px;"
    )
    assert "margin" not in _rule(".app-slides__outlook-before {")
    assert _rule(".app-slides__outlook .app-slides__table td {") == (
        "padding-top: 6px; padding-bottom: 6px;"
    )


def test_an_outlook_with_no_gap_leaves_out_its_column() -> None:
    """Where no row gives its gap to the analysts' average, the table has three columns: no head,
    no cell of the gap, and each group's band spans three."""
    deck = answer()
    for row in _outlook_rows(deck):
        del row["against"]
    tree = _body("outlook", deck)
    assert [text(h) for h in classed(tree, "app-slides__th")] == OUTLOOK_HEADS
    rows = classed(tree, "app-slides__tr")
    assert [len([c for c in r["props"]["children"] if c]) for r in rows] == [3] * 6  # cells
    assert classed(tree, "app-slides__dash") == []
    assert _spans(tree) == [3, 3]


def test_an_outlook_with_one_gap_keeps_its_column_with_a_dash_on_the_others() -> None:
    deck = answer()
    for row in _outlook_rows(deck)[1:]:
        del row["against"]
    tree = _body("outlook", deck)
    assert [text(h) for h in classed(tree, "app-slides__th")] == [*OUTLOOK_HEADS, GAP_HEAD]
    rows = classed(tree, "app-slides__tr")
    gaps = [r["props"]["children"][3] for r in rows]
    assert [text(g) for g in gaps] == ["−12.5%", "—", "—", "—", "—", "—"]
    assert "app-slides__dir--down" in str(gaps[0])  # the colour of its sign
    assert _spans(tree) == [4, 4]


def test_the_claims_stand_by_the_report_s_position() -> None:
    tree = _body("claims")
    heads = [text(b) for b in classed(tree, "app-slides__band")]
    assert heads == [
        "Accepted2 claims, taken as true",
        "Held open2 claims, open until the test",
        "Rejected1 claim, not taken as true",
    ]
    assert {text(w) for w in classed(tree, "app-slides__strength-word")} <= {
        "Probable",
        "Plausible",
        "Possible",
    }
    assert len(classed(tree, "app-slides__frame-quote")) == 1


def test_a_case_s_points_carry_their_proof() -> None:
    for key, most in (("bull", 4), ("bear", 5)):
        tree = _body(key)
        assert len(classed(tree, "app-slides__point")) == most
        assert len(classed(tree, "app-slides__proof")) == most * 2


def test_the_thesis_ties_each_judgment_to_its_figure() -> None:
    tree = _body("thesis")
    assert [text(h) for h in classed(tree, "app-slides__th")] == [
        "The judgment",
        "What the model takes",
        "The figure in the model",
    ]
    assert len(classed(tree, "app-slides__tr")) == 5 and len(classed(tree, "app-slides__wait")) == 2
    ifs = [text(i) for i in classed(tree, "app-slides__if")]
    assert len(ifs) == 2 and ifs[0].startswith("To buy") and ifs[1].startswith("Proved wrong")


def test_a_thesis_with_nothing_to_buy_on_leaves_its_row_out() -> None:
    deck = answer()
    del deck["slides"][9]["fields"]["to_buy"]
    ifs = [text(i) for i in classed(_body("thesis", deck), "app-slides__if")]
    assert len(ifs) == 1 and ifs[0].startswith("Proved wrong")


def test_the_valuation() -> None:
    tree = _body("valuation")
    assert (
        len(classed(tree, "app-slides__bridge")) == 1
        and len(classed(tree, "app-slides__grid")) == 1
    )
    figures = [text(f) for f in classed(_one(tree, "app-slides__pe"), "app-slides__figure")]
    assert figures == ["24x", "21.6x to 26.4x", "20x"]
    assert len(classed(tree, "app-slides__input")) == 5


def _bridged(*changes: tuple[str, float], first: str = "moat") -> dict[str, Any]:
    """``answer()`` with the review's bridge of its one line, the moat's, labelled ``first``, and
    ``changes`` after it, each a label and its change a share."""
    deck = answer()
    bridge = deck["slides"][10]["server"]["bridge"]
    [line] = bridge["lines"]
    bridge["lines"] = [dict(line, label=first)] + [
        dict(line, label=label, delta=delta) for label, delta in changes
    ]
    return deck


def _compact(tree: dict[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
    """The two values of a compact bridge, each its figure and its words, and its changes."""
    assert classed(tree, "app-slides__walk-step") == []  # no step for a change, nor for a value
    values = [text(v) for v in classed(tree, "app-slides__bridge-value")]
    return values, classed(tree, "app-slides__change")


def test_one_change_of_a_short_label_walks_three_steps() -> None:
    """One change whose label has 20 characters or fewer: the walk of the mockup, the mechanical
    value, the change and the reviewed value, a step each."""
    tree = _body("valuation", _bridged(first="outside the business"))
    steps = [text(s) for s in classed(tree, "app-slides__walk-step")]
    assert steps == [
        "$126.50mechanical value",
        "−$6.50one change: outside the business",
        "$120reviewed value",
    ]
    assert classed(tree, "app-slides__bridge-value") == classed(tree, "app-slides__change") == []


def test_the_walk_holds_a_label_of_20_characters_and_no_more() -> None:
    """``WALKED``'s boundary: one change whose label has 20 characters walks three steps, and one
    of 21 takes the compact form."""
    walked = _body("valuation", _bridged(first="b" * 20))
    assert len(classed(walked, "app-slides__walk-step")) == 3
    assert classed(walked, "app-slides__bridge-value") == []
    values, items = _compact(_body("valuation", _bridged(first="b" * 21)))
    assert len(values) == 2 and [text(i) for i in items] == ["−$6.50" + "b" * 21]


def test_one_change_of_a_longer_label_takes_the_compact_form() -> None:
    tree = _body("valuation", _bridged(first="one-time item in the NTM consensus"))
    values, items = _compact(tree)
    assert values == ["$126.50mechanical value", "$120reviewed value"]
    assert [text(i) for i in items] == ["−$6.50one-time item in the NTM consensus"]


def test_two_changes_take_the_compact_form() -> None:
    """Two changes or more: a line of the two values, each its figure and its words beside it,
    and under it the changes as a list in two columns, down the first and then the second, each its
    signed figure in its change's colour and its label; no step for a change and no net figure."""
    tree = _body("valuation", _bridged(("stock-pay basis", 87.0)))
    values, items = _compact(tree)
    assert values == ["$126.50mechanical value", "$120reviewed value"]
    assert [text(i) for i in items] == ["−$6.50moat", "+$87stock-pay basis"]
    tones = [_one(i, "app-slides__change-figure")["props"]["className"].split() for i in items]
    assert ["app-slides__dir--down" in t for t in tones] == [True, False]
    assert ["app-slides__dir--up" in t for t in tones] == [False, True]
    deck = _bridged(("stock-pay basis", 87.0), ("runway return", -12.5))
    _, items = _compact(_body("valuation", deck))
    assert [text(i) for i in items] == ["−$6.50moat", "+$87stock-pay basis", "−$12.50runway return"]
    styles = [_one(i, "app-slides__change-label")["props"]["style"] for i in items]
    places = [(style["gridColumn"], style["gridRow"]) for style in styles]
    assert places == [(2, 1), (2, 2), (5, 1)]  # down the first column, then the second


def test_the_price_against_the_value() -> None:
    tree = _body("price")
    assert len(classed(tree, "fb-c")) == 2
    names = [text(n) for n in classed(tree, "app-slides__row-name")]
    assert names == ["A share", "Forward P/E", "Trailing P/E", "Earnings growth"]
    # a note's figures in mono, as the band's levels are
    figured = [n for n in classed(tree, "app-slides__row-note") if classed(n, "app-slides__num")]
    assert [text(n) for n in figured] == ["the price is 0.83 × the value", "ten-year average 22.4x"]
    assert [[text(f) for f in classed(n, "app-slides__num")] for n in figured] == [
        ["0.83"],
        ["22.4x"],
    ]
    no_growth = answer()
    del no_growth["slides"][11]["fields"]["needs"], no_growth["slides"][11]["fields"]["assumes"]
    assert len(classed(_body("price", no_growth), "app-slides__row-name")) == 3


def test_the_price_s_growth_row_names_what_grows() -> None:
    """The row of what the price needs is the earnings' growth where ``growth_of`` says so or is
    left out, and the revenue's where it says revenue."""
    for growth_of, name in (("revenue", "Revenue growth"), (None, "Earnings growth")):
        deck = answer()
        fields = deck["slides"][11]["fields"]
        if growth_of is None:
            fields.pop("growth_of", None)
        else:
            fields["growth_of"] = growth_of
        names = [text(n) for n in classed(_body("price", deck), "app-slides__row-name")]
        assert names[-1] == name


def test_the_risks_and_the_kill_criteria() -> None:
    tree = _body("risks")
    assert len(classed(tree, "app-slides__risk")) == 4
    assert [text(h) for h in classed(tree, "app-slides__th")] == [
        "The event",
        "The line",
        "Latest",
        "State",
    ]
    rows = classed(tree, "app-slides__tr")
    assert len(rows) == len(answer()["slides"][12]["server"]["criteria"])
    assert "Growth falls below the line." in text(rows[0])  # the field's short form of the event


def test_the_kill_criteria_read_their_own_text_and_their_line() -> None:
    """A row with no short form reads the criterion's own text; its line is its threshold as the
    page writes a figure of its unit, a dash where it has none; the oldest stands first."""
    rows = classed(_body("risks"), "app-slides__tr")
    fields = answer()["slides"][12]["fields"]
    del fields["criteria"][1]["event"]
    shown = answer()
    shown["slides"][12]["fields"] = fields
    assert text(classed(_body("risks", shown), "app-slides__tr")[1]).startswith(
        "The operating margin falls below the threshold."
    )
    lines = [text(r["props"]["children"][1]) for r in rows]
    assert lines == ["—", "18%", "—", "$250M", "$4.50", "30x"]
    assert [text(_one(r, "app-slides__state")) for r in rows][2] == "triggered"


def test_a_report_with_more_kill_criteria_than_rows_shows_the_ones_named() -> None:
    """Six rows at most (reports/slides.py's KILL_ROWS): a report with more shows the ones the
    document names, the oldest first."""
    deck = answer()
    risks = deck["slides"][12]
    risks["server"]["criteria"].append(dict(risks["server"]["criteria"][0], id=7, text="Seventh."))
    risks["fields"]["criteria"] = [{"id": 7}, {"id": 2}]
    rows = classed(_body("risks", deck), "app-slides__tr")
    assert [text(r["props"]["children"][0]) for r in rows] == [
        "The operating margin falls below the threshold.",
        "Seventh.",
    ]


# ------------------------------------------------------------------------- the keys and print


def test_the_keys_and_print_are_wired_as_text() -> None:
    script = (STATIC / "company_research_slides.js").read_text(encoding="utf-8")
    assert "document.addEventListener('keydown'" in script
    for key in ("'ArrowLeft'", "'ArrowRight'", "'Escape'"):
        assert key in script
    assert "window.print()" in script


def test_print_draws_every_slide_one_a_page() -> None:
    page = (STATIC / "index.html").read_text(encoding="utf-8")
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
