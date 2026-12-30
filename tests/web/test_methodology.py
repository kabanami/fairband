"""The Methodology view (spec 2026-11-04 7): the fragment's fifteen sections, its diagram, its live
spans and its examples; the script that fills the spans and wires the contents and the section
hash; and the prose rule of 7.1, every sentence of the fragment's prose at 25 words or fewer.
The repository runs no JavaScript tests, so the script is pinned by its content; the spans'
names are checked against the policy route itself."""

import re
from html import unescape

from fastapi.testclient import TestClient
from support.web import _static_file

from fairband.engine.flags import QUALITY_WARNINGS as ENGINE_WARNINGS
from fairband.refresh.rates import NO_RATE
from fairband.web.methodology_text import section_index, section_text

SECTIONS = [
    "what",
    "life-cycle",
    "classifier",
    "value",
    "foreign-filers",
    "mature-growth",
    "mature-stable",
    "growth",
    "decline",
    "start-up",
    "flags",
    "quality",
    "agents",
    "sources",
    "your-settings",
]
# The page's own panels: no id in the fragment may repeat one (controller ruling, task 10 review).
PANELS = {
    "header",
    "controls",
    "screen",
    "statistics",
    "watchlists",
    "portfolio",
    "methodology",
    "settings",
}
# Idioms the review found, and their kin; spec 7.1 asks for plain words.
IDIOMS = [
    "asks a lot",
    "room for error",
    "falls short",
    "under pressure",
    "goes on",
    "go on",
    "go without",
    "asks for",
]
PHASES = ["Start-up", "Young Growth", "High Growth", "Mature Growth", "Mature Stable", "Decline"]
EXAMPLES = ("MSFT", "KO", "CRWD", "ROKU", "MMM", "RVMD", "FAST")
# The twelve quality warnings, which count (spec 9.5; spec 2026-11-13 8) and mark a mechanical value
# from the policy's count (spec 2026-11-19 7.5), the warning one-time-items where large-nri stood,
# first (spec 2026-11-19 7.2).
QUALITY_WARNINGS = [
    "one-time-items",
    "value-spread",
    "margin-flag",
    "z-distress",
    "f-score-low",
    "reinvesting-in-decline",
    "equity-raise",
    "negative-fcf",
    "heavy-capex",
    "burn-cover-short",
    "consensus-recovery",
    "share-count-gap",
]
MOAT_OR_INDEX = re.compile(r"\.(None|Narrow|Wide|\d+)$")
MOST_WORDS = 25


def _section(html: str, section: str) -> str:
    return html.split(f'<section id="{section}"')[1].split("</section>")[0]


def test_fragment_sections_diagram_and_examples() -> None:
    html = _static_file("methodology.html")
    for section in SECTIONS:
        assert f'<section id="{section}"' in html
    # the sections in the order of spec 7.2
    assert [html.index(f'<section id="{s}"') for s in SECTIONS] == sorted(
        html.index(f'<section id="{s}"') for s in SECTIONS
    )
    assert "<svg" in html and 'role="img"' in html and "<title" in html and "<desc" in html
    assert html.count("var(--phase-") >= 6 and "url(" not in html and "<img" not in html
    assert "Figures as of" in html
    for symbol in EXAMPLES:
        assert f'data-find="{symbol}"' in html


def test_no_fragment_id_repeats_a_panel_s() -> None:
    html = _static_file("methodology.html")
    ids = set(re.findall(r'\bid="([^"]+)"', html))
    assert ids & PANELS == set()
    assert '<a href="#methodology/your-settings">Your settings</a>' in html


def test_the_page_says_what_the_method_does() -> None:
    """The review's findings: Fairband's High Growth has a margin below zero (method 3.5 rule 4b);
    the Decline example names rule 2's three conditions; the run-off's value weights the floored
    value (6a.7); Z″ reads the income statement too (6a.8); the classifier's checks are notes,
    the word the flags section uses; no idiom."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    life = _section(html, "life-cycle")
    high = life[life.index(">High Growth</h3>") : life.index(">Mature Growth</h3>")]
    assert "operating margin is still below zero but rising" in high
    classifier = _section(html, "classifier")
    assert "warn" not in classifier.lower()
    assert "Notes that do not change the phase" in classifier
    decline = _section(html, "decline")
    example = decline[decline.index("Worked example: 3M") :]
    reading = example[example.index("</table>") :]
    for condition in ("decile 1", "Close to zero or negative", "$3.0 billion a year", "three of"):
        assert condition in reading, condition
    assert "weights the floored value and the forced-sale value" in decline
    assert "four ratios from the balance sheet and the income statement" in decline
    prose = " ".join(_sentences(html)).lower()
    for idiom in IDIOMS:
        assert idiom not in prose, idiom


def test_the_page_says_what_method_0_9_changed() -> None:
    """Spec 2026-11-06 12: the margin direction reads the top two and the bottom two deciles, and
    Stable points to no phase (method 3.4); an established company is never a Start-up, and five
    profitable years on file make a company established (3.5); the own sales-to-capital bound and
    the dollar ramp (5a.4, 5a.5); the Decline consensus past year 3, the fade to zero and the flat
    terminal, and the implied decline rate on that fade (6a.2, 6a.5, 6a.9)."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    classifier = _section(html, "classifier")
    direction = classifier[classifier.index(">The margin and its direction</h3>") :]
    direction = direction[: direction.index("</p>")]
    for text in ("the top two deciles", "the bottom two", "A stable margin points to no phase"):
        assert text in direction, text
    rules = classifier[classifier.index(">The rules</h3>") : classifier.index("</ol>")]
    start_up = rules[: rules.index("</li>")]
    assert "established company" in start_up and "never" in start_up
    assert "five of the fiscal years on file" in rules
    notes = classifier[classifier.index(">Notes that do not change the phase</h3>") :]
    notes = notes[: notes.index("</ul>")]
    assert "Rising to Mature Growth, Declining to Decline" in notes
    assert "Stable to Mature Stable" not in notes and "not made a Start-up" in notes
    growth = _section(html, "growth")
    capital = growth[growth.index(">Reinvestment, tax and cash</h3>") :]
    assert "half the mature peers' median" in capital[: capital.index("</p>")]
    margin = growth[growth.index(">The margin and the peers</h3>") :]
    assert "in dollars" in margin[: margin.index("</p>")]
    decline = _section(html, "decline")
    runoff = decline[decline.index(">The run-off</h3>") : decline.index("</ol>")]
    for text in ("past year 3", "fades to zero", "flat"):
        assert text in runoff, text
    assert "keeps shrinking" not in runoff
    price = decline[decline.index(">What the price needs</h3>") :]
    assert "fades to zero" in price[: price.index("</p>")]
    flags = _section(html, "flags")
    trend = flags[flags.index(">path-on-trend</code>") :]
    assert "years 1 to 3" in trend[: trend.index("</li>")]


def test_the_examples_are_dated_to_methods_1_4_1_7_and_1_8() -> None:
    """The examples, re-read at each change of method version (CLAUDE.md: a change of method
    version re-reads its examples' figures). Five, re-read under method 1.4, are dated to that run:
    the data of 11 Nov 2026, the quarterly balance sheets of 14 Nov, the closes of 13 Nov and
    Roku's of 6 Nov. The four that read the balance sheet name its period, and the two with a
    minority interest show it (spec 2026-11-13 12.2, 13). They keep the rules 0.9 brought:
    Microsoft's Stable margin raises no note, since Stable points to no phase; 3M's run-off names
    the years the consensus gives and the fade to zero with a flat terminal; the implied decline
    rate is named where the page sets it beside the trend's; the growth section's notes name the
    dollar ramp's. Re-read on 15 Nov 2026, they stand unchanged under method 1.5: none has a
    revenue step the thin rule leaves out. Re-read on 19 Nov 2026, they stand unchanged under
    method 1.6: none is an ADR or holds a vendor's ratio (spec 2026-11-19 6.2). They stand
    unchanged under method 1.7, which moves no value off the Mature Stable route (spec 2026-11-19
    7.1). Coca-Cola, on that route, was re-read on 21 Nov 2026 under method 1.7 from its snapshot
    of refresh 68, whose data and price are of 18 Nov 2026: with no gap its normalized earnings
    are its trailing net income, $14.6 billion, its value $47 and its EPV $38 at a price of
    $98.31, and the cross-check needs a belief of 11.6% to reach that price. Method 1.8 reads the
    moat class from the moat table (spec 2026-11-19 8.5), and plan 3's acceptance revalued a copy
    of refresh 68's data under 1.7 and 1.8 on 21 Nov 2026: Microsoft and Coca-Cola stay Wide and
    Revolution Medicines Narrow, and 3M's Wide to Narrow sets only its margin of safety, which its
    example does not print, so those four stand under 1.8; Roku, outside that universe, was valued
    with Narrow, the class the rule drafts for a Young Growth company, so it stands too.
    CrowdStrike goes from Wide to Narrow, so it was re-read under 1.8 from its snapshot of that
    revalue, whose data and price are of 18 Nov 2026: its terminal return falls to the hurdle
    rate, 9.0%, its firm value to $21.5 billion and its value to $25 at a price of $231.26.
    The Quality rank's example, Fastenal's, follows the Quality version and not the method's: its
    ranks are those of ranking 2 of the windows' acceptance copy of the live data, made on 27 Dec
    2026 from the data of that day under version 2 of the rank (spec 2026-12-27 quality windows,
    8)."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    asof = html[html.index('<p class="caption app-prose__asof">') :]
    asof = asof[: asof.index("</p>")]
    assert "method 1.4" in asof
    assert (
        "The section on the Quality rank ends with an example too, Fastenal. Its ranks are those"
        ' of <time datetime="2026-12-27">27 Dec 2026</time>, from the data of that day, under'
        " version 2 of the Quality rank. Each example links to today's row"
    ) in asof
    for day in ("2026-11-11", "2026-11-14", "2026-11-13", "2026-11-06"):
        assert f'datetime="{day}"' in asof, day
    assert "Roku's is the close of" in asof
    assert "method 0.8" not in html and "method 0.9" not in asof and "method 1.0" not in asof
    assert (
        "Figures as of the data and the price of "
        '<time datetime="2026-11-18">18 Nov 2026</time> for Coca-Cola and CrowdStrike. '
        'Coca-Cola\'s were valued under method 1.7 on <time datetime="2026-11-21">21 Nov 2026</time>'
        " and are unchanged under method 1.8. CrowdStrike's were valued under method 1.8 on "
        '<time datetime="2026-11-21">21 Nov 2026</time>. The other examples\' figures are as of '
        'the data of <time datetime="2026-11-11">11 Nov 2026</time>'
    ) in asof
    assert "five examples" not in asof  # seven worked examples, Microsoft's phase evidence one
    # the header comment rests the examples on other routes on what 1.7 changes, not on refresh
    # 68's rows, which hold neither Roku nor a value of Revolution Medicines
    comment = re.sub(r"\s+", " ", _static_file("methodology.html").split("-->", 1)[0])
    assert (
        "Method 1.7 (21 Nov 2026, the engine finds no non-recurring gap) changes the values of the"
        " Mature Stable route alone, and no example on another route shows a figure it changes, so"
        " the examples on other routes stand under 1.7."
    ) in comment
    assert "the five examples on other routes" not in comment
    # and says what 1.8 moves: CrowdStrike's class alone among the examples it values, Roku's
    # class read from its stored snapshots and the class the rule would draft for it
    for words in (
        "Method 1.8 (21 Nov 2026, the moat class from Fairband's moat table in place of",
        "Microsoft and Coca-Cola stay Wide and Revolution Medicines stays Narrow",
        (
            "3M goes from Wide to Narrow, but the Decline route reads the class for the margin of "
            "safety alone, which its example does not print"
        ),
        (
            "CrowdStrike goes from Wide to Narrow, so its terminal return falls from 13.0% to the "
            "hurdle rate, 9.0%"
        ),
        "Its figures were re-read under 1.8 on 21 Nov 2026 from its snapshot of that revalue",
        'were it to enter, 1.8 would refuse it "no moat class" until a class is set',
        "Its example was valued with the class Narrow",
        "so its figures stand under 1.8 with the class the next table would give it",
        # the revalues wrote into the copy, and 4 of Roku's 26 snapshots hold no class
        "Plan 3's acceptance revalued a copy of refresh 68's data under 1.7 and then under 1.8",
        "every stored snapshot of Roku that reads a class reads Narrow",
    ):
        assert words in comment, words
    assert "revalued a read-only copy" not in comment
    assert "14 Nov 2026</time> and are unchanged under methods 1.5, 1.6, 1.7 and 1.8." in asof
    assert "Their prices are the closes of" in asof
    assert "methods 1.5, 1.6 and 1.7." not in asof and "methods 1.1, 1.2 and 1.3" not in asof
    # CrowdStrike's table, caption and sentences, read under 1.8 from its snapshot of plan 3's
    # acceptance: the moat table's Narrow puts its terminal return at the hurdle rate
    growth = _section(html, "growth")
    crwd = growth[
        growth.index("Worked example: CrowdStrike") : growth.index("Worked example: Roku")
    ]
    assert (
        '<caption class="caption">CrowdStrike (CRWD), High Growth, as of 18 Nov 2026</caption>'
        in crwd
    )
    for label, figure in (
        ("Price", "$231.26"),
        ("Trailing revenue", "$5.4 billion"),
        ("Revenue, next twelve months", "$6.7 billion"),
        ("Consensus growth, years 2 and 3", "22.5%, 16.5%"),
        ("Cap on the held rate", "20.0%"),
        ("Target margin, 5 mature peers", "22.8%"),
        ("Sales-to-capital, own five-year measure", "8.74"),
        ("Terminal return, Narrow moat", "9.0%"),
        ("Trailing operating margin", "−2.2%"),
        ("Firm value", "$21.5 billion"),
        ("Less minority interest", "$38 million"),
        ("Value a share", "$25"),
        ("Price ÷ value", "9.37 · Well above"),
        ("Growth the price needs, held years", "108.8%"),
    ):
        row = crwd[crwd.index(f'<td class="body">{label}</td>') :]
        row = row[: row.index("</tr>")]
        assert f'<td class="figure fb-num">{figure}</td>' in row, label
    assert (
        '<td class="body">Margin the price needs</td><td></td>'
        '<td class="body fb-num">none up to 100.0%</td>'
    ) in crwd
    terminal = crwd[crwd.index('<td class="body">Terminal return, Narrow moat</td>') :]
    assert '<span class="fb-tag figure-sm">RULE</span>' in terminal[: terminal.index("</tr>")]
    for sentence in (
        (
            "Analysts expect CrowdStrike's revenue to grow from $5.4 billion to $6.7 billion over"
            " the next twelve months."
        ),
        "They see 22.5% and then 16.5% in the next two fiscal years.",
        "The engine holds 16.5%, under the 20.0% cap, then fades it to 3.0%.",
        "The margin climbs from −2.2% to the peers' 22.8% by year 10.",
        "The value is $25 a share against a price of $231.26, so the word is Well above.",
        "The price would need 108.8% growth a year in the held years.",
    ):
        assert sentence in crwd, sentence
    for old in ("$226.61", "$24.1 billion", "$27", "8.30", "101.7%", "Wide moat", "13.0%"):
        assert old not in crwd, old
    assert "14 Nov 2026" not in crwd
    # Coca-Cola's table, caption and sentence, as the acceptance of plan 2 read them under 1.7
    stable = _section(html, "mature-stable")
    ko = stable[stable.index("Worked example: Coca-Cola") :]
    assert (
        '<caption class="caption">Coca-Cola (KO), Mature Stable, as of 18 Nov 2026</caption>' in ko
    )
    for label, figure in (
        ("Price", "$98.31"),
        ("Trailing net income", "$14.6 billion"),
        ("Normalized earnings", "$14.6 billion"),
        ("Runway return, three-year average", "30.5%"),
        ("EPV a share", "$38"),
        ("Mature Growth cross-check", "$61"),
        ("Value a share", "$47"),
        ("Price ÷ value", "2.09 · Well above"),
    ):
        row = ko[ko.index(f'<td class="body">{label}</td>') :]
        row = row[: row.index("</tr>")]
        assert f'<td class="figure fb-num">{figure}</td>' in row, label
    for sentence in (
        "Coca-Cola earned $14.6 billion over the last twelve months.",
        "Year 1 pays at 29.6%, the first step down.",
        "The value is $47 a share against a price of $98.31, so the word is Well above.",
        "The Mature Growth route gives $61; it would need a belief of 11.6% to reach the price.",
    ):
        assert sentence in ko, sentence
    for old in ("$99.25", "$15.2 billion", "$39", "$49", "2.03", "11.7%", "14 Nov 2026"):
        assert old not in ko, old
    # the balance sheet's period under each table that reads it, the minority interest where it is
    # above zero (CrowdStrike, 3M) and none where it is nil (Roku, Revolution Medicines)
    growth = _section(html, "growth")
    roku = growth[growth.index("Worked example: Roku") :]
    crwd = growth[growth.index("Worked example: CrowdStrike") :].replace(roku, "")
    decline = _section(html, "decline")
    mmm = decline[decline.index("Worked example: 3M") :]
    rvmd = _section(html, "start-up")
    rvmd = rvmd[rvmd.index("Worked example: Revolution Medicines") :]
    for example, period in (
        (crwd, "fiscal 2027 Q2"),
        (roku, "fiscal 2026 Q3"),
        (mmm, "fiscal 2026 Q3"),
        (rvmd, "fiscal 2026 Q3"),
    ):
        assert f'<p class="caption">Balance sheet of {period}.</p>' in example, period
    assert '<td class="body">Less minority interest</td>' in crwd and "$38 million" in crwd
    assert '<td class="body">Minority interest</td>' in mmm and "$1.0 billion" in mmm
    assert "minority interest" not in roku.lower() and "minority interest" not in rvmd.lower()
    floor = '<td class="body">Net current asset value less minority interest, a share</td>'
    assert floor in mmm and '<td class="body">Net current asset value a share</td>' not in mmm
    for text in (
        "where 3M's earlier sheets showed about $50 million",
        "The engine takes the vendor's line as it stands.",
        "corrects it with the override balance.minority",
    ):
        assert text in mmm, text
    classifier = _section(html, "classifier")
    msft = classifier[classifier.index("Worked example: Microsoft") :]
    assert '<td class="body">Checks</td><td class="body fb-num">none</td>' in msft
    assert "A stable margin points to no phase, so no note is added." in msft
    assert "Margin direction disagrees" not in msft and "Stable points to Mature" not in msft
    assert "1.3 points a year · decile 7 · Stable" in msft
    assert "Consensus growth, years 2 to 4" in mmm
    assert "Decline rate, fading to zero by year 10" in mmm and "from year 4" not in mmm
    reading = mmm[mmm.index("</table>") :]
    for text in (
        "so the consensus runs to year 4",
        "fades in a straight line to zero by year 10",
        "then holds flat",
    ):
        assert text in reading, text
    assert "as the trend does" not in reading
    price = decline[decline.index(">What the price needs</h3>") :]
    assert "Set the implied decline rate beside the decline rate the trend gives." in price
    growth = _section(html, "growth")
    notes = growth[growth.index(">Flags on this route</h3>") :]
    notes = notes[: notes.index("</p>")]
    assert "A loss larger than revenue, moved in dollars, gets a note." in notes


def test_the_page_says_what_method_1_0_changed() -> None:
    """Spec 2026-11-09 12: the charge pays for revenue growth, a year can pay out less than nothing
    when growth outruns the return, and the return holds through the growth above the belief, then
    fades to the terminal return; the two mature routes' lists say the same, and their examples
    show it in the figures of the run each is dated to, Microsoft's under method 1.4 and
    Coca-Cola's under method 1.7."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    value = _section(html, "value")
    charge = value[value.index(">The reinvestment charge</h3>") : value.index(">The moat and")]
    for text in (
        "next year's revenue growth over the return on new capital",
        "Earnings that grow faster than revenue come from wider margins",
        "pays out less than nothing: the owners put money in to fund the growth",
        "holds while growth stays above the belief",
        "fades in equal steps to the terminal return by the end of the runway",
    ):
        assert text in charge, text
    growth = _section(html, "mature-growth")
    steps = growth[growth.index(">The steps</h3>") : growth.index("</ol>")]
    assert "next year's revenue growth" in steps and "then fades to the terminal return" in steps
    assert "pays out less than nothing" in growth and "pays out nothing" not in growth
    msft = growth[growth.index("Worked example: Microsoft") :]
    for figure in ("20.6%, 22.5%", "$497", "1.05 · Near", "6.2%", "through year 6"):
        assert figure in msft, figure
    assert "$516" not in msft and "6.4%" not in msft and "$498" not in msft
    stable = _section(html, "mature-stable")
    assert "fades in equal steps from year 1" in stable
    ko = stable[stable.index("Worked example: Coca-Cola") :]
    for figure in ("$61", "$47", "2.09 · Well above", "11.6%", "fading in equal steps to 13.0%"):
        assert figure in ko, figure
    assert "$63" not in ko and "10.4%" not in ko and "11.3%" not in ko
    flags = _section(html, "flags")
    above = flags[flags.index(">growth-above-return</code>") :]
    assert "pays out less than nothing" in above[: above.index("</li>")]


def test_a_thin_revenue_year_takes_the_earnings_growth() -> None:
    """Spec 2026-11-14 6.2, method 1.5, as narrowed on 2026-11-15: the Mature Growth steps say that
    a year whose consensus revenue growth is above the policy's size and rests on fewer than the
    policy's analysts, or no count, takes the earnings growth."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    growth = _section(html, "mature-growth")
    steps = growth[growth.index(">The steps</h3>") : growth.index("</ol>")]
    assert (
        "A year's consensus revenue growth above "
        '<span data-policy="thin_revenue_step_max">—</span> is left out when fewer than '
        '<span data-policy="analyst_min">—</span> analysts forecast it, or the count is missing. '
        "That year then takes the consensus earnings growth."
    ) in steps


def test_the_equity_steps_take_the_minority_interest_off() -> None:
    """Spec 2026-11-13 13: the growth, Decline and Start-up entries take the minority interest off
    the owners' claim beside debt, and the page says it is taken at book, where a market value
    would be the better figure."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    growth = _section(html, "growth")
    cash = growth[growth.index(">Reinvestment, tax and cash</h3>") :]
    cash = cash[: cash.index("<h3")]
    for text in (
        "Cash is added, and debt and the minority interest are taken off.",
        "the share of the company's subsidiaries that outside owners hold",
        "at its book value on the balance sheet, though a market value would be the better figure",
    ):
        assert text in cash, text
    assert "Cash is added, debt is taken off" not in growth
    decline = _section(html, "decline")
    runoff = decline[decline.index(">The run-off</h3>") : decline.index("</ol>")]
    assert "plus cash on hand, less debt and the minority interest, is the going-concern" in runoff
    floor = decline[decline.index(">The floor and distress</h3>") :]
    floor = floor[: floor.index("<h3")]
    assert "(current assets less all liabilities), less the minority interest, a share" in floor
    assert "The owners get that plus cash, less debt and the minority interest." in floor
    # the floored value names the floor, never the bare net current asset value
    assert "or the liquidation floor where it replaces that value" in floor
    assert "or the net current asset value, whichever the floor gives" not in floor
    flags = _section(html, "flags")
    ncav = flags[flags.index(">ncav-floor</code>") :]
    assert (
        "The net current asset value, less the minority interest, is above the run-off's value "
        "and sets the floor." in ncav[: ncav.index("</li>")]
    )
    net_cash = flags[flags.index(">below-net-cash</code>") :]
    assert (
        "A Start-up's market value is at or below its cash less debt and the minority interest."
        in net_cash[: net_cash.index("</li>")]
    )
    start = _section(html, "start-up")
    for text in (
        "The price here is the market value plus debt and the minority interest, less cash.",
        "The cash floor (cash less debt and the minority interest, a share)",
    ):
        assert text in start, text


def test_the_foreign_filers_section_reads(client: TestClient) -> None:
    """Spec 2026-11-10 10: a section on foreign filers after the value's, in the contents, in the
    page's register: the reporting currency, the rate, the inflation differential with one worked
    example, the share basis and the bound, the two bounds live from the policy; the refusals'
    words. The refusals list names the currency's refusals in place of the foreign filer's, and the
    rate note names the stale-rate bound. No code chip outside the flags section."""
    html = _static_file("methodology.html")
    assert '<li><a href="#methodology/foreign-filers">Foreign filers</a></li>' in html
    flat = re.sub(r"\s+", " ", html)
    section = _section(flat, "foreign-filers")
    for span in ('data-policy="inflation_max"', 'data-policy="fx_stale_days"'):
        assert span in section, span
    assert "data-find" not in section and "<code" not in section
    assert ("foreign-filers", "Foreign filers") in section_index()
    found = section_text("foreign-filers", client.get("/api/policy").json(), None)
    assert found is not None
    title, text = found
    assert title == "Foreign filers"
    for words in (
        "reporting currency",
        "the currency of its newest annual income statement",
        "units of the currency one US dollar buys",
        "divided by the rate on the price's day",
        "inflation differential",
        "1.0404 ÷ 1.02 − 1 = 2.0%",
        "1.09 × 1.02 − 1 = 11.18%",
        "per ADS",
        "older than 7 days",
        "above 10.0%",
        # the five rates the method restates (method 7.5; fix round 1; the cap of method 1.2), the
        # inflation addition in the page's own words, as the Mature Growth section names it
        "The hurdle rate, terminal growth, the inflation the belief adds and the growth caps",
        "So is the cap on a return measured without goodwill.",
        "restates each of the five by the inflation differential",
        # the refusals quoted as the server words them, one each (fix round 1)
        "“reporting currency unknown”",
        f"“{NO_RATE.format(code='<code>')}”",
        "“no inflation projection for <code>”",
        "“<code>: expected inflation <π>% above the 10% bound”",
        "“share basis unclear: ...”",
    ):
        assert words in text, words
    assert "—" not in text and "  " not in text
    value = _section(flat, "value")
    refusals = value[value.index(">Refusals</h3>") :]
    assert "A foreign filer:" not in refusals
    # the share basis's refusal in one wording wherever the page names it (fix round 1)
    basis = "a depositary receipt's newest share count matches the quote's on no basis"
    assert basis in refusals and basis in section and "matches the price's" not in flat
    assert (
        "A currency the method cannot price: unknown, with no exchange rate or inflation"
        " projection, or with inflation above the bound."
    ) in refusals
    flags = _section(flat, "flags")
    stale = flags[flags.index(">fx-stale</code>") :]
    assert 'older than <span data-policy="fx_stale_days">—</span>' in stale[: stale.index("</li>")]
    sources = _section(flat, "sources")
    assert 'id="src-imf"' in sources and 'id="src-ias29"' in sources


def test_the_page_names_the_half_year_window() -> None:
    """Spec 2026-11-10 8 (plan 2): the Mature Growth steps say year 1 covers the next four
    quarters, or two half-years for a company that reports twice a year, and the
    ``trailing-on-fiscal-year`` note names both."""
    flat = re.sub(r"\s+", " ", _static_file("methodology.html"))
    mature = _section(flat, "mature-growth")
    steps = mature[mature.index(">The steps</h3>") :]
    covers = "It covers the next four quarters (two half-years for a company that reports twice a"
    assert covers in steps[: steps.index("</ol>")]
    flags = _section(flat, "flags")
    note = flags[flags.index(">trailing-on-fiscal-year</code>") :]
    names = "The last four quarters, or two half-years, do not follow each other"
    assert names in note[: note.index("</li>")]


def test_the_page_states_the_anchor_on_a_thin_window() -> None:
    """Spec 2026-11-13 9a, as amended: the Mature Growth steps say a quarter or half-year with too
    few analysts in the last fiscal year year 1 reaches takes that year's level from its yearly
    consensus, year 1 keeping its quarters' estimates plus its share of the gap, where the year's
    consensus has enough analysts and each of its quarters an estimate; a year under way is never
    corrected. The route's flags and the ``thin-ntm`` entry say the note shows where nothing
    corrects a thin period, and why."""
    flat = re.sub(r"\s+", " ", _static_file("methodology.html"))
    mature = _section(flat, "mature-growth")
    steps = mature[mature.index(">The steps</h3>") :]
    steps = steps[: steps.index("</ol>")]
    analysts = '<span data-policy="analyst_min">—</span>'
    for words in (
        f"A quarter or half-year may have fewer than {analysts} analysts",
        "When it falls in the last fiscal year that year 1 reaches",
        "the consensus for that whole year sets the year's level",
        "plus its share of the gap between that year's consensus and the sum of the year's",
        f"This needs {analysts} analysts or more on the year's consensus",
        "A fiscal year already under way is never corrected",
    ):
        assert words in steps, words
    route_flags = mature[mature.index(">Flags on this route</h3>") :]
    assert "that the consensus for its fiscal year does not correct" in route_flags
    flags = _section(flat, "flags")
    thin = flags[flags.index(">thin-ntm</code>") :]
    thin = thin[: thin.index("</li>")]
    assert "The consensus for its fiscal year does not correct it" in thin
    assert "That year is already under way" in thin
    assert f"has fewer than {analysts} analysts, or one of its quarters has no estimate" in thin
    assert "cannot take their place" not in thin  # the first form's words


def test_the_agents_section_reads(client: TestClient) -> None:
    """Spec 2026-11-06 Tier 2, 19, as amended: the section "Agents and reviews", before the
    sources and in the contents, says in plain words what an override is and that the engine
    computes the reviewed value, the bridge, the secondary valuation at the hurdle rate (a live
    value), the mid-cycle basis after Mature Stable's own scaling, guidance, the sensitivity
    reading, the agent's stance, the report's footnotes and where the records are read; it shows no example figure until a real review
    exists. The text is served as the MCP methodology tool reads it."""
    html = _static_file("methodology.html")
    assert '<li><a href="#methodology/agents">Agents and reviews</a></li>' in html
    agents = _section(re.sub(r"\s+", " ", html), "agents")
    assert 'data-policy="required_return"' in agents
    assert "data-find" not in agents and "Worked example" not in agents
    assert ("agents", "Agents and reviews") in section_index()
    found = section_text("agents", client.get("/api/policy").json(), None)
    assert found is not None
    title, text = found
    assert title == "Agents and reviews"
    for words in (
        "override",
        "reviewed value",
        "mechanical value",
        "bridge",
        "secondary valuation",
        "mid-cycle",
        "guidance",
        "sensitivity",
        "stance",
        "footnote",
        "Inbox",
    ):
        assert words in text, words
    # the live values, at the policy's defaults
    assert "at the locked hurdle rate, 9.0%" in text
    assert "at most the locked terminal growth, 3.0%" in text
    assert "—" not in text and "  " not in text
    # the task review: Mature Stable's own scaling comes before the mid-cycle override (method 6.2,
    # 14.4), a consensus step is named in words, and a refresh drops what has lapsed (14.6)
    for words in (
        "Possible cycle peak",
        "after any such scaling",
        "the consensus growth of year 2 or 3 (a consensus step)",
        "A range takes the midpoint.",
        "best effort, never required",
        "drops a period-tied override",
        # spec 2026-11-13 7.3: a nil stock pay may last, until the stored figures show stock pay
        (
            "For a company that pays no stock, a nil figure may last until a refresh finds stock"
            " pay in the company's figures."
        ),
        "once its guided year has passed",
        # research is asked for one company at a time; a list has no Request research (spec
        # 2026-11-22 8)
        "Request research in the drawer posts one.",
        # the Inbox's two tabs (spec 2026-11-25 owner's inbox, 7.4 and 9)
        "The Inbox has two tabs.",
        "Messages tells the owner that an agent finished a report or declined a request.",
        (
            "Work queue lists the work items (requests for an agent's research on one company)."
            " Request research in the drawer posts one."
        ),
        # spec 11 and 13.3, plan 3: the secondary valuation is the fallback only, refused where
        # the route or the review values the company, and no second value weighs on the stance
        # there; a refused row with a valued review weighs the price against the review's levels
        (
            "Where neither the route nor the review values the company, the report carries a"
            " secondary valuation: the fallback."
        ),
        (
            "Where the route or the review values the company there is none: the engine refuses"
            " the call, so no second value weighs on the stance."
        ),
        (
            "The agent weighs the price against the reviewed value's levels; on a refused row with"
            " none, the secondary valuation's."
        ),
        (
            "Where neither the route nor the review values the company, it shows the value of a"
            " secondary valuation instead"
        ),
        # spec 18.1, plan 3: the row's levels follow the reviewed value
        (
            "The band, the buy and trim levels and the designation follow the reviewed value; the"
            " Mechanical column keeps the engine's value."
        ),
        # the company page's design, 8.2 and 11: the drawer's meter draws the band; the company
        # page draws it too, with the report's stance and its link under it
        (
            "The drawer's meter draws that band. The company page, which the ticker opens, draws"
            " it too, and under it the latest report's stance and a link to the report."
        ),
        # spec 2026-11-14 7: a refresh scales an earlier override at a split, and says so
        (
            "After a stock split, an earlier override in dollars a share or in shares is scaled"
            " to the new shares, and the review says so."
        ),
        # spec 2026-11-14 8: an override the row's route no longer reads drops
        "When the company's phase moves, an override that only the old route read drops too.",
    ):
        assert words in text, words
    assert "values a peak as if it lasted" not in text
    assert "second view" not in text and "Every report carries a secondary" not in text
    assert "draws that band, with the stance" not in text
    # spec 2026-11-19 7.5: the Flags and the Warnings columns and the Clean filter have gone
    assert "Flags and Warnings columns" not in text and "Clean filter" not in text


def test_diagram_draws_six_bands_two_curves_and_the_counts() -> None:
    """Spec 7.3: a 960 by 320 viewBox, one band per phase on the phase ramp at low opacity, the
    revenue curve in the series hue and the earnings curve in muted ink over a zero line, each
    phase's name in caption and its live count in figure-sm under it; every colour a token."""
    html = _static_file("methodology.html")
    svg = html[html.index("<svg") : html.index("</svg>")]
    assert 'viewBox="0 0 960 320"' in svg and 'aria-labelledby="' in svg
    for n in range(1, 7):
        assert f'fill="var(--phase-{n})" fill-opacity="0.18"' in svg
    assert svg.count("<rect") == 6
    assert 'stroke="var(--chart-1)"' in svg and 'stroke="var(--ink-muted)"' in svg
    assert 'stroke="var(--chart-grid)"' in svg
    for phase in PHASES:
        assert re.search(rf'<text class="caption" [^>]*y="300"[^>]*>{phase}</text>', svg), phase
        assert re.search(rf'<text data-count="{phase}" class="figure-sm" [^>]*y="316"', svg), phase
    assert re.findall(r'(?:fill|stroke)="(#[0-9a-fA-F]+|rgb[^"]*)"', svg) == []
    assert "<animate" not in svg and "<style" not in svg


def test_every_data_policy_name_is_served(client: TestClient) -> None:
    """Every span the page fills names a value GET /api/policy serves, a moat key or an index
    after the name; the counts name the six phases, the unclassified and the universe."""
    html = _static_file("methodology.html")
    cited = re.findall(r'data-policy="([^"]+)"', html)
    names = {MOAT_OR_INDEX.sub("", c) for c in cited}
    served = client.get("/api/policy").json()["values"]
    assert names and names <= set(served), names - set(served)
    for c in cited:  # a moat key on a by-moat value, an index on a pair or a list
        key = MOAT_OR_INDEX.search(c)
        if key and key.group(1) in ("None", "Narrow", "Wide"):
            assert isinstance(served[MOAT_OR_INDEX.sub("", c)]["value"], dict), c
        elif key:
            assert isinstance(served[MOAT_OR_INDEX.sub("", c)]["value"], list), c
    counts = set(re.findall(r'data-count="([^"]+)"', html))
    assert counts == {*PHASES, "unclassified", "universe"}
    deciles = {int(n) for n in re.findall(r'data-decile="(\d+)"', html)}
    assert deciles and deciles <= set(range(1, 10))
    # every live span starts as an em dash, which the script replaces
    for span in re.findall(r"<span data-(?:policy|count|decile)=\"[^\"]+\">([^<]*)</span>", html):
        assert span == "—"


def test_sources_have_links() -> None:
    """The Sources list links the works it can link, and names the rest; the Quality rank's eight
    sources, which ``tests/test_method_doc.py`` pins against ``docs/method.md`` 12, stand in it with
    no link, since section 12 gives none."""
    html = _static_file("methodology.html")
    sources = _section(html, "sources")
    assert sources.count('href="https://') >= 8
    assert "Base Rate Book" in sources and "pages.stern.nyu.edu" in sources
    for work in ("Dickinson", "Altman", "Piotroski", "Measuring the Moat", "McKinsey", "Graham"):
        assert work in sources, work
    for work in ("Asness", "Novy-Marx", "MSCI", "Buffett", "Pontiff", "Daniel", "FTSE Russell"):
        assert work in sources, work
    assert "OECD" in sources and "docs/method.md" in sources


def test_the_moat_class_is_fairband_s_own() -> None:
    """Spec 2026-11-19 8.5 and 12, method 1.8: the moat's paragraph is the Words table's, in place
    of the Moat Score's sentence and its two spans; the examples' moat rows name the moat table;
    the agents' section counts the inputs an override may change without the moat class, which an
    agent records in each review; the refusals list names "no moat class" and what lifts it."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    value = _section(html, "value")
    assert (
        "Fairband keeps its own table of moat classes, one for each company. A rule on ten years "
        "of returns drafted it, and the table corrects the rule by hand where it is wrong. You "
        "may change a company's class on its page, and an agent records its own in each review. "
        "The newest class is in force, and the company is valued again at once."
    ) in value
    for gone in ("Moat Score", 'data-policy="moat_wide_min"', 'data-policy="moat_narrow_min"'):
        assert gone not in html, gone
    assert html.count('<td class="body">Moat, from the moat table</td>') == 2
    assert "from a score of" not in html
    agents = _section(html, "agents")
    assert (
        "An agent may change twenty-four inputs by an override, such as the phase and the belief, "
        "each within set bounds. The moat class is not one: an agent records its verdict, with its "
        "reasons, in each review."
    ) in agents
    assert "twenty-five" not in agents
    # the refusals list names the guard (method 4.9, 5.1, section 9), after the missing figures
    # it comes after and before the routes' own refusals: what lifts it, and that the engine then
    # values the company or gives its route's own reason (the write revalues it at once; the
    # file's next version at the refresh that reads it)
    refusals = value[value.index(">Refusals</h3>") :]
    refusals = refusals[: refusals.index("</ul>")]
    items = re.findall(r"<li>(.*?)</li>", refusals)
    moat = (
        "No moat class: the moat table holds no class for the company yet, as for a company new "
        "to the universe. You may set one on its page, an agent may record one in a review, or the "
        "next version of the table gives one. Once it has a class, the engine values it or gives "
        "its route's own reason."
    )
    assert moat in items
    labels = [item.split(":")[0] for item in items]
    assert labels.index("No moat class") == labels.index("Missing figures") + 1
    assert labels.index("Incomplete forecasts") == labels.index("No moat class") + 1


def test_the_value_section_says_which_figures_follow_a_live_price(client: TestClient) -> None:
    """Spec 2026-11-27 automatic refresh, 4.2: in trading hours the page shows prices up to 15
    minutes behind the market; the day's change, price ÷ value with its band, and Fairband's P/E
    and forward P/E follow them, named one by one so no reader takes the Overview's stored P/E
    for one of them (the final review); every other figure waits for the next refresh. The value
    section says so in a paragraph of its own after the designation's, and the text the
    methodology tool reads carries it."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    value = _section(html, "value")
    live = (
        "In trading hours the page shows prices that run up to 15 minutes behind the market. The"
        " day's change, price ÷ value with its band, and Fairband's P/E and forward P/E follow"
        " them. Every other figure waits for the next refresh."
    )
    assert f'<p class="body">{live}</p>' in value
    designation = value.index("A refusal and a Start-up row carry no word.</p>")
    assert designation < value.index(live) < value.index("When the word is Well above")
    found = section_text("value", client.get("/api/policy").json(), None)
    assert found is not None and live in found[1]


def test_a_mechanical_value_keeps_one_time_items() -> None:
    """Spec 2026-11-19 7.1 and 7.5: the engine takes no non-recurring gap, so the value section
    says a mechanical value is preliminary and keeps one-time items, which a review takes out, in
    the Words table's sentences; Mature Stable's first step starts from trailing earnings, and
    neither that step nor Coca-Cola's example takes one-off items out."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    value = _section(html, "value")
    assert (
        "A mechanical value is preliminary: fixed rules made it, and no one checked it. It "
        "includes one-time items. A review takes them out."
    ) in value
    stable = _section(html, "mature-stable")
    steps = stable[stable.index("<ol") : stable.index("</ol>")]
    first = steps[steps.index("<li>") : steps.index("</li>")]
    assert first == "<li>Trailing earnings are the starting point."
    assert "one-off" not in stable and "Normalized earnings (" not in stable
    assert "over the last twelve months. The engine grows that" in stable


def test_the_flags_section_names_the_mark_and_the_hover(client: TestClient) -> None:
    """Spec 2026-11-19 7.5: the screen draws no flag; a dot marks a mechanical value with the
    policy's count of quality warnings or more and no reviewed value, and a hover on the value
    names them;
    the notes are read by an agent and never count. The page names no Flags column, Warnings
    column or Clean filter, which have gone, and a flag's word is no longer the screen's. The
    count is the served policy's, as the MCP methodology tool reads it."""
    html = re.sub(r"\s+", " ", _static_file("methodology.html"))  # lines wrap in the file
    flags = _section(html, "flags")
    intro = flags[: flags.index("<h3")]
    for sentence in (
        (
            "Each has a short word and one sentence, which an agent reads when it researches the"
            " company."
        ),
        "The screen draws no flag.",
        (
            "A dot before a mechanical value marks one with"
            ' <span data-policy="warning_mark_min">—</span> quality warnings or more and no'
            " reviewed value."
        ),
        "A hover on the value names its warnings and says the value is preliminary.",
        "Every other flag is a note: read by an agent, never counted.",
    ):
        assert sentence in intro, sentence
    notes = flags[flags.index('id="flags-notes"') :]
    assert "They are read by an agent and never count." in notes[: notes.index("</p>")]
    classifier = _section(html, "classifier")
    assert "An agent reads the notes, and a report's Appendix A lists them" in classifier
    for gone in ("Flags column", "Warnings column", "Clean filter", "a short word for the screen"):
        assert gone not in html, gone
    found = section_text("flags", client.get("/api/policy").json(), None)
    assert found is not None
    marks = (
        "A dot before a mechanical value marks one with 3 quality warnings or more and no reviewed"
        " value."
    )
    assert marks in found[1]


def test_flags_section_lists_the_quality_warnings_then_the_notes() -> None:
    """Spec 7.2 item 10: the twelve warnings that count, then the notes; each code once, in a
    code chip, and nowhere else in the page's prose. The count in words is the engine's, and the
    share-count warning names its band by the policy's two ends (spec 2026-11-13 8)."""
    html = _static_file("methodology.html")
    flags = _section(html, "flags")
    warnings, notes = flags.split('id="flags-notes"')
    chips = re.findall(r'<code class="fb-tag figure-sm">([^<]+)</code>', flags)
    assert len(chips) == len(set(chips))  # each code once
    assert re.findall(r'<code class="fb-tag figure-sm">([^<]+)</code>', warnings) == (
        QUALITY_WARNINGS
    )
    for code in (
        "few-analysts",
        "margin-direction-disagrees",
        "return-without-goodwill",
        "return-floored",
        "ncav-floor",
        "margin-ramp-in-dollars",
        "revenue-gap",
        "fx-stale",
        "stock-pay-missing",
        "sbc-basis-uncertain",
        "thin-ntm",
        "sheet-shift",
        "override-split-scaled",
    ):
        assert f'<code class="fb-tag figure-sm">{code}</code>' in notes, code
    # the review's split note follows the split's own (spec 2026-11-14 7)
    split = [c for c in chips if c in ("split-pending", "override-split-scaled", "basis-scaled")]
    assert split == ["split-pending", "override-split-scaled", "basis-scaled"]
    # the two stock-pay notes follow the basis note, and the thin NTM note follows the few
    # analysts note, in the route's order (method 5.11)
    order = [
        c for c in chips if c in ("sbc-basis-unknown", "stock-pay-missing", "sbc-basis-uncertain")
    ]
    assert order == ["sbc-basis-unknown", "stock-pay-missing", "sbc-basis-uncertain"]
    path = [c for c in chips if c in ("few-analysts", "thin-ntm", "step-series-disagree")]
    assert path == ["few-analysts", "thin-ntm", "step-series-disagree"]
    # the sheet-shift note follows the line flags, as the routes give it (method 5a.13)
    bridge = [c for c in chips if c in ("line-not-presented:…", "sheet-shift", "charge-zeroed")]
    assert bridge == ["line-not-presented:…", "sheet-shift", "charge-zeroed"]
    text = re.sub(r"\s+", " ", flags)
    assert "Twelve flags are quality warnings" in text and len(QUALITY_WARNINGS) == 12
    assert set(QUALITY_WARNINGS) == ENGINE_WARNINGS
    # the warning one-time-items, by its word and threshold, on Mature Stable alone; the two
    # codes method 1.7 removes are gone (spec 2026-11-19 7.2)
    one_time = text[text.index('<li><span class="label">One-time items</span>') :]
    one_time = one_time[: one_time.index("</li>")]
    assert '<span data-policy="one_time_items_share">—</span>' in one_time
    assert "Mature Stable" in one_time
    assert "large-nri" not in chips and "consensus-basis-unknown" not in chips
    assert "nri_flag_share" not in html
    gap = text[text.index(">share-count-gap</code>") :]
    gap = gap[: gap.index("</li>")]
    for span in ("share_count_gap_band.0", "share_count_gap_band.1"):
        assert f'<span data-policy="{span}">—</span>' in gap, span
    assert "a share class or units that convert to shares" in gap
    thin = text[text.index(">thin-ntm</code>") :]
    thin = thin[: thin.index("</li>")]
    assert '<span data-policy="analyst_min">—</span>' in thin and "guidance" in thin
    # the sheet-shift note names its multiple and is silent where an agent sets the figure
    shift = text[text.index(">sheet-shift</code>") :]
    shift = shift[: shift.index("</li>")]
    assert '<span data-policy="sheet_shift_multiple">—</span>' in shift
    assert "an agent sets that figure" in shift
    # each stock-pay note is silent under the agent's input that decides it and under a guided
    # NTM EPS (method 5.11)
    for code, setting in (
        ("stock-pay-missing", "an agent sets the stock pay"),
        ("sbc-basis-uncertain", "an agent sets the stock-pay basis"),
    ):
        note = text[text.index(f">{code}</code>") :]
        note = note[: note.index("</li>")]
        assert setting in note and "the next twelve months' EPS from guidance" in note, code
    outside = html.replace(flags, "")
    assert "<code" not in outside
    assert "currency-unknown" not in chips  # method 1.1 refuses an unknown currency instead


def test_examples_open_today_s_row() -> None:
    html = _static_file("methodology.html")
    for symbol in EXAMPLES:
        assert f'<a href="#" data-find="{symbol}">Open today\'s row</a>' in html
    assert html.count('<table class="fb-table') >= 6


def _sentences(html: str) -> list[str]:
    """The sentences of the fragment's paragraphs and list items, tags stripped, the tables and
    the code chips left out."""
    text = re.sub(r"<table\b.*?</table>", " ", html, flags=re.DOTALL)
    text = re.sub(r"<svg\b.*?</svg>", " ", text, flags=re.DOTALL)
    text = re.sub(r"<code\b.*?</code>", " ", text, flags=re.DOTALL)
    blocks = re.findall(r"<(p|li)\b[^>]*>(.*?)</\1>", text, flags=re.DOTALL)
    sentences = []
    for _, block in blocks:
        plain = unescape(re.sub(r"<[^>]+>", "", block))
        plain = re.sub(r"\s+", " ", plain).strip()
        sentences += [s for s in re.split(r"(?<=[.!?])\s+", plain) if s]
    return sentences


def test_the_page_says_an_agent_that_agrees_enters_the_mechanical_value() -> None:
    """The founder's decision of 2026-12-04: the page says in plain words that an agent that
    changes no input agrees with the mechanical value, and that Review again enters it as the
    reviewed value, which holds as every reviewed value does."""
    page = " ".join(_static_file("methodology.html").split())
    for words in (
        "An agent that changes no input agrees with the mechanical value.",
        (
            "Review again then enters it as the reviewed value, and it holds as every reviewed"
            " value does."
        ),
    ):
        assert words in page, words


def test_the_page_says_the_owner_changes_an_input_on_the_valuation_tab() -> None:
    """Spec 2026-12-05 valuation tab, 7: an override is an agent's write or the owner's, so the
    page no longer says the owner only reads them."""
    page = " ".join(_static_file("methodology.html").split())
    assert (
        "An agent adds and drops overrides. You change an input on the company's Valuation tab."
    ) in page
    assert "you read them" not in page


def test_the_page_says_an_override_is_an_agent_s_or_yours() -> None:
    """Spec 2026-12-05 valuation tab, 5.1, 5.2 and 7: the section's first paragraph says an
    override is a change to one input, an agent's with a reason and evidence or the owner's on
    the Valuation tab with no evidence and a reason only if he wishes, and no longer that an
    override is an agent's change."""
    agents = _section(" ".join(_static_file("methodology.html").split()), "agents")
    for words in (
        "An override is a change to one input of the engine.",
        (
            "An agent (a model that researches one company through Fairband's tools) makes one"
            " with a reason and evidence."
        ),
        (
            "You make one on the company's Valuation tab, with no evidence and a reason only if you"
            " wish."
        ),
        "Neither an agent nor you writes a value.",
    ):
        assert words in agents, words
    assert "An override is a change an agent (" not in agents
    assert "An agent never writes a value." not in agents


def test_the_page_says_a_save_makes_a_reviewed_value() -> None:
    """Spec 2026-12-05 valuation tab, 5.7: a Save on the Valuation tab makes a new reviewed value,
    named among the acts that do."""
    agents = _section(" ".join(_static_file("methodology.html").split()), "agents")
    assert (
        "An agent's override, a Save on the Valuation tab, a moat class you or an agent set, or"
        " Review again makes a new one."
    ) in agents


def test_the_page_says_a_company_may_have_its_own_rates() -> None:
    """Spec 2026-12-05 valuation tab, 5.5 and 7: the hurdle rate and the terminal growth take no
    agent's override, and the owner may give one company its own on its Valuation tab, which its
    review reads at every new price and its returns on capital are shown against; the page no
    longer counts them among the locked inputs."""
    agents = _section(" ".join(_static_file("methodology.html").split()), "agents")
    assert (
        "The hurdle rate and the terminal growth take no override of an agent. You may give one"
        " company its own on its Valuation tab. Its review reads that rate at every new price,"
        " and its returns on capital are shown against it."
    ) in agents
    assert "Locked inputs, such as the reported figures, take no override." in agents
    assert "such as the hurdle rate, terminal growth and the reported figures" not in agents
    # the refusals list names the engine's refusal of a pair that fails, after the deciles' guard
    value = _section(" ".join(_static_file("methodology.html").split()), "value")
    refusals = value[value.index(">Refusals</h3>") :]
    items = re.findall(r"<li>(.*?)</li>", refusals[: refusals.index("</ul>")])
    rates = (
        "Rates out of order: a company's own hurdle rate or terminal growth leaves the terminal"
        " growth at or above the hurdle rate."
    )
    assert items.index(rates) == [i.split(":")[0] for i in items].index("No ranking yet") + 1


def test_the_refusals_list_names_a_company_with_no_method_first() -> None:
    """Spec 2026-12-30 listed-only companies, 5.6: the engine refuses a listed-only company first
    of all, so the page's list of the reasons, in the engine's order, names it first, before the
    deciles' guard, in sentences of 25 words or fewer."""
    value = _section(" ".join(_static_file("methodology.html").split()), "value")
    refusals = value[value.index(">Refusals</h3>") :]
    items = re.findall(r"<li>(.*?)</li>", refusals[: refusals.index("</ul>")])
    first = (
        "No method for this industry: a bank, an insurer, a property trust or a similar financial"
        " company. Fairband lists it without a value."
    )
    assert items[0] == first
    assert items[1].startswith("No ranking yet:")
    assert all(len(sentence.split()) <= 25 for sentence in first.split(". "))


def test_the_page_says_an_agent_keeps_to_the_owner_s_rates_and_when_one_drops() -> None:
    """Spec 2026-12-05 valuation tab, 5.5 and 5.9: an agent may replace or drop the owner's change
    to an input and no rate of the company's own, which drops when a change of the settings leaves
    its pair out of order; each said after the sentences it follows."""
    agents = _section(" ".join(_static_file("methodology.html").split()), "agents")
    for before, words in (
        (
            "You change an input on the company's Valuation tab.",
            "An agent may replace or drop your change to an input, but not a company's own rate.",
        ),
        (
            "When the company's phase moves, an override that only the old route read drops too.",
            (
                "A company's own rate drops when the settings change and leave the terminal growth"
                " at or above the hurdle rate."
            ),
        ),
    ):
        assert f"{before} {words}" in agents, words


def test_the_page_says_a_stage_change_on_the_tab_ends_an_input_read_in_another_meaning() -> None:
    """The final review of the Valuation tab, I-2 (the build's ruling R19; method 14.6): a stage
    change on the Valuation tab ends an override the new route reads in another meaning, the
    growth of years 2 and 3, earnings growth on Mature Growth and revenue growth on High Growth,
    Young Growth and Decline; said after the sentence on a company's own rate."""
    agents = _section(" ".join(_static_file("methodology.html").split()), "agents")
    assert (
        "A company's own rate drops when the settings change and leave the terminal growth at or"
        " above the hurdle rate. When you change the stage on the Valuation tab, an override that"
        " the new route reads in another meaning ends too. Mature Growth reads the growth of years"
        " 2 and 3 as earnings growth, and High Growth, Young Growth and Decline read it as revenue"
        " growth."
    ) in agents


def test_the_page_says_a_report_states_a_company_s_own_rate() -> None:
    """Spec 2026-12-05 valuation tab, 5.9: the report's paragraph says, after the check of every
    cite, that a report on a company with its own rate states it as the owner's and that the
    server refuses the setting's figure in its place, cited or used in a calculation (the
    controller's ruling R8)."""
    agents = _section(" ".join(_static_file("methodology.html").split()), "agents")
    assert (
        "The server checks every cite before it publishes, and rejects a report with any failure"
        " whole. A report on a company with its own hurdle rate or terminal growth states that"
        " rate and that you set it. The server refuses the setting's figure in its place, cited or"
        " used in a calculation."
    ) in agents


def test_the_page_says_a_reviewed_value_holds() -> None:
    """Spec 2026-11-23 held reviewed value, 5.11: the page says in plain words that a reviewed
    value holds until the next review and what "Expired early" means, and no longer says a
    review moves to each new snapshot."""
    page = " ".join(_static_file("methodology.html").split())
    for words in (
        "A reviewed value holds until the next review.",
        "A refresh does not change it.",
        "That figure is a reading, and it replaces nothing.",
        "the row reads Expired early",
        "with a Review again button",
        "A secondary valuation holds its row the same way",
    ):
        assert words in page, words
    assert "moves to each new snapshot" not in page


def test_prose_sentences_are_short() -> None:
    """Spec 7.1: one idea a sentence, 25 words or fewer."""
    sentences = _sentences(_static_file("methodology.html"))
    assert len(sentences) > 100
    long = [f"{len(s.split())} words: {s}" for s in sentences if len(s.split()) > MOST_WORDS]
    assert long == [], "\n".join(long)


def test_the_page_says_financial_companies_are_listed_without_a_value() -> None:
    """Spec 2026-12-30 listed-only companies, 5.10: the section on what Fairband does says that
    banks, insurers, property trusts and similar financial companies are listed without a value,
    where it said they were left out."""
    what = _section(re.sub(r"\s+", " ", _static_file("methodology.html")), "what")
    assert (
        "Banks, insurers, property trusts and similar financial companies are listed without a"
        " value, because they need methods of their own."
    ) in what
    assert "financial companies are left out" not in what


def test_the_page_says_its_counts_leave_them_out() -> None:
    """Spec 2026-12-30 listed-only companies, 5.8 and 5.10: every count the page fills, the
    universe's and each phase's with the unclassified, is read from ``GET /api/groups?by=phase``,
    which leaves a listed-only company out, and the sentence after the one on these companies
    says so. The sentence on the securities left out stands by itself, with no "too" that would
    count the financial companies among them."""
    what = _section(re.sub(r"\s+", " ", _static_file("methodology.html")), "what")
    assert (
        "because they need methods of their own. The counts on this page leave them out."
        " Preferred shares, notes and warrants are left out. A company can list"
    ) in what
    assert "left out too" not in what


def test_methodology_js_fills_the_spans() -> None:
    js = _static_file("methodology.js")
    assert "P.onShow.methodology = " in js
    assert "fetch('/static/methodology.html')" in js and "panel.innerHTML = " in js
    for route in ("/api/policy", "/api/deciles", "/api/groups?by=phase"):
        assert f"P.getJson('{route}" in js, route
    formats = js[js.index("var FORMATS = {") : js.index("\n  };\n", js.index("var FORMATS = {"))]
    for unit in ("fraction", "points", "years", "days", "times", "usd", "count", "exchanges"):
        assert f"\n    {unit}: " in formats, unit
    assert "P.find(" in js and "[data-find]" in js
    assert "[data-policy]" in js and "[data-count]" in js and "[data-decile]" in js
    assert "scrollIntoView" in js and "P.section" in js


def test_the_universe_counts_each_company_once() -> None:
    """Spec 2026-12-02 share classes, 5.9: "The latest run holds <n> companies" is the phase
    counts of ``/api/groups`` summed, each company once, where the Screen shows a row for each of
    its classes; the view no longer counts the Screen's rows."""
    js = _static_file("methodology.js")
    assert "'/api/screen'" not in js and "P.rows()" not in js
    assert "total += g.count;" in js
    assert "el.textContent = number(key === 'universe' ? total : counts[key] || 0);" in js


def test_page_loads_the_script_and_the_prose_styles(client: TestClient) -> None:
    page = _static_file("index.html")
    assert '<script src="/static/methodology.js"></script>' in page
    assert page.index("/static/settings.js") < page.index("/static/methodology.js")
    assert ".app-prose {" in page and "max-width: 70ch;" in page
    assert client.get("/static/methodology.html").status_code == 200


def test_the_methodology_panel_never_fades() -> None:
    """Its example tables are figures as of a named date, not the running refresh's."""
    js = _static_file("controls.js")
    assert "if (id !== 'methodology') panels[id].classList.toggle(RECOMPUTING, faded);" in js


def test_the_quality_section_ends_with_fastenal_s_example() -> None:
    """Plan Task 9, step 5: the section on the Quality rank ends with a worked example, Fastenal,
    after "When it changes", its table dated to the ranking of 27 Dec 2026 and its link to
    today's row; its figures are pinned against ``docs/method.md`` 17.7 in
    ``tests/test_method_doc.py``. It holds no code chip, no P/E and no name of the code's."""
    section = " ".join(_section(_static_file("methodology.html"), "quality").split())
    example = section[section.index('<h3 class="heading">Worked example: Fastenal</h3>') :]
    assert section.index(">When it changes</h3>") < section.index(">Worked example: Fastenal</h3>")
    assert (
        '<caption class="caption">Fastenal (FAST), ranked among 1,453 companies, as of 27 Dec'
        " 2026</caption>"
    ) in example
    assert example.endswith(
        '<p class="body app-prose__row"><a href="#" data-find="FAST">Open today\'s row</a></p>'
    )
    for word in ("<code", "P/E", "fairband-quality"):
        assert word not in example, word
    plain = unescape(re.sub(r"<[^>]+>", " ", example))
    assert "_" not in plain and "NOPAT" not in plain


def test_the_quality_section_names_the_five_parts() -> None:
    """Spec 2026-12-27 quality rank, 12: a section on the Quality rank after the flags, with its
    five parts by their names, how a rank is formed, who has no rank and when it changes; no code
    chip and no P/E, which the page's other tests count."""
    section = _section(_static_file("methodology.html"), "quality")
    assert '<h2 class="title">The Quality rank</h2>' in section
    for word in ("Returns", "Stability", "Cash conversion", "Dilution", "Safety"):
        assert word in section, word
    for heading in ("How a rank is formed", "A company with no rank", "When it changes"):
        assert f'<h3 class="heading">{heading}</h3>' in section, heading
    assert "<code" not in section and "P/E" not in section


def test_the_quality_section_states_version_2_s_periods() -> None:
    """Spec 2026-12-27 quality windows, 2: the return on invested capital over three years,
    Stability over five and the cash conversion over ten, and no word of a record of five to
    nine years, which version 1 ranked on the years it had."""
    section = " ".join(_section(_static_file("methodology.html"), "quality").split())
    parts = section[: section.index(">How a rank is formed</h3>")]
    for words in (
        "read from the last three to ten years of its financial statements",
        "Returns: the return on invested capital over the last three years",
        "It also reads gross profit ÷ total assets over the last three years",
        "Stability: the share of the last five years whose return on invested capital",
        "÷ net income over the last ten years",
    ):
        assert words in parts, words
    assert "five to nine years" not in section


def test_the_page_ranks_growth_against_the_companies_it_values() -> None:
    """Spec 2026-12-30 listed-only companies, 5.3: the deciles leave out the companies listed
    without a value, and the section on the classifier says so."""
    classifier = _section(re.sub(r"\s+", " ", _static_file("methodology.html")), "classifier")
    assert (
        "Fairband ranks every company's growth against the universe (all the companies the screen"
        " covers, except those listed without a value)."
    ) in classifier
