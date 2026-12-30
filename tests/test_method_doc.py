"""``docs/method.md`` against the engine: the sections that name the engine's terms name all of
them."""

import ast
import re
from datetime import date
from importlib import resources
from pathlib import Path
from typing import get_args

import pytest

from fairband.engine import METHOD_VERSION
from fairband.engine.mature_growth import _fade
from fairband.engine.overrides import (
    BRIDGE_ORDER,
    LOCKED,
    OWNERS_ALONE,
    OverrideTag,
    anchor_misfit,
)
from fairband.engine.quality import QUALITY_VERSION, REASONS
from fairband.engine.rates import RATES_PAIR
from fairband.engine.review import REVIEW_METHOD
from fairband.engine.route import NO_METHOD
from fairband.engine.route_mature_growth import RevenueSource
from fairband.engine.secondary import SECONDARY_METHOD
from fairband.policy import load_policy
from fairband.policy.moat_rule import CYCLICAL
from fairband.refresh.fetch import PAGE_ENDPOINTS
from fairband.reports.check import FAILURES, NO_REVIEW, OWN_GROWTH, OWN_HURDLE
from fairband.reports.segments import (
    ABOVE_REVENUE,
    NO_EARLIER_FIGURE,
    NO_FIGURE,
    NO_QUARTER,
    NO_REPORT,
    OUT_OF_RANGE,
    TOLERANCE_DAYS,
    TWO_FIGURES,
    Quarter,
    missing,
)
from fairband.reports.slides import (
    NOT_THE_REPORTS,
    SEGMENT_ROWS,
    SLIDES,
    VERSION,
    WRONG_FORM,
    Bear,
    Bull,
    Thesis,
)
from fairband.store.guidance import METRICS
from fairband.web.listed_only import LISTED_ONLY
from fairband.web.reviews_api import DEPENDS_ON_A_FIGURE, FIXED_NUMBERS, NEEDS_A_FIGURE, REDERIVE
from fairband.web.slides_api import (
    BUSY_AGAIN,
    FAILED_AGAIN,
    LATE_AGAIN,
    NO_KEY,
    NOT_READ,
    UNSERVED,
)

METHOD = Path(__file__).parent.parent / "docs" / "method.md"


def _section(number: int) -> str:
    """The text under the heading ``## <number>.``, to the next top-level heading."""
    text = METHOD.read_text(encoding="utf-8")
    start = text.index(f"\n## {number}. ")
    end = text.find("\n## ", start + 1)
    return text[start:] if end == -1 else text[start:end]


def test_section_10_counts_the_page_s_answers_and_leaves_the_investor_relations_tab_s() -> None:
    """B-252: the full refresh's sentence counts the FMP answers only the company page shows
    (``fetch.PAGE_ENDPOINTS``) and the calls a company costs, and says a refresh fetches none of
    the Investor relations tab's three, which a reader's opening of the tab or an agent's tool
    fetches. 16.8 says the same of the filing list."""
    full = next(x for x in _section(10).splitlines() if x.startswith("- **Full refresh**"))
    assert len(PAGE_ENDPOINTS) == 14
    for words in (
        (
            "a full or scoped refresh fetches for each company fourteen FMP answers that only the"
            " company page shows and the method does not read (`fetch.PAGE_ENDPOINTS`, spec"
            " 2026-11-16 company page, 10.1, and spec 2026-11-17 financials tab, 8.1): twenty-nine"
            " calls a company, on either plan."
        ),
        "None is required, and none gives a fact or an observation.",
        (
            "A refresh fetches none of the Investor relations tab's answers (B-252; the founder,"
            " 2026-11-18 and 2026-11-25: a reader opens a few companies, and a refresh paid for"
            " all of them): a company's list of earnings calls (`transcript-dates`), its filings"
            " of the 365 days to the day (`sec-filings`) and a call's transcript are fetched as a"
            " reader opens the tab, or as an agent's tool asks, through the pass-throughs, each"
            " kept under its key and reused inside the reuse window; the tab reads a call's"
            " stored words whatever their age, draws a list on file at once and asks for a newer"
            " one where it is older than the window. The copies the refreshes before stored stay"
            " and are still shown."
        ),
        (
            "On a key whose plan is Premium (section 2) the pass-throughs ask neither the list of"
            " earnings calls nor a transcript, since FMP serves them on Ultimate alone, and what"
            " the store holds of the two from a time on Ultimate stays and is still shown."
        ),
    ):
        assert words in full, words
    for gone in ("sixteen FMP answers", "thirty calls a company", "newest call on the stored"):
        assert gone not in full, gone
    filings = _section(16)[_section(16).index("### 16.8") : _section(16).index("### 16.9")]
    assert "Of the three, a refresh fetches the filing list alone" not in filings
    assert (
        "A refresh fetches none of the three (section 10): only a request does, an agent's or the"
        " Investor relations tab's, whose first window is the filing list's default, the 365 days"
        " to the day, so on one day each reuses the other's copy."
    ) in filings


def test_section_10_says_which_figures_follow_a_live_price() -> None:
    """Spec 2026-11-27 automatic refresh, 4.2: between two price refreshes the page shows seven
    figures at the newest quote the server holds, computed and not stored, and every other figure
    as the record holds it: the spec's five, and the price against its 52-week high and low (the
    founder, 2026-12-04). A paragraph right after the list of the refresh kinds says so, so it
    splits no list (the final review). No value moves by it, so it left the method version at
    1.10; the head names the version in force."""
    lines = _section(10).splitlines()
    price = next(i for i, x in enumerate(lines) if x.startswith("- **Price refresh**"))
    revalue = next(i for i, x in enumerate(lines) if x.startswith("- **Revalue**"))
    live = next(i for i, x in enumerate(lines) if x.startswith("**Between two price refreshes**"))
    assert price + 1 == revalue < live
    assert [x for x in lines[revalue + 1 : live] if x] == []
    for words in (
        (
            "**Between two price refreshes** the page shows seven figures at the newest quote the"
            " server holds, computed and not stored: the price, the day's change, price ÷ value"
            " with its band word, P/E and forward P/E, and the price against its 52-week high and"
            " against its 52-week low, price ÷ level − 1, each level the record's."
        ),
        "The band word is 4.10's comparison on the row's own edges.",
        (
            "Every other figure is the record's: the engine's figures, the market cap, the price"
            " columns and the exchange rate move at the next refresh that moves them."
        ),
        "The agents' tools and every cite read records (spec 2026-11-27 automatic refresh, 4.2).",
    ):
        assert words in lines[live], words
    assert METHOD_VERSION == "fairband-mechanical/1.11"
    assert (
        "| Method version | `fairband-mechanical/1.11` (`fairband.engine.METHOD_VERSION`) |"
        in METHOD.read_text(encoding="utf-8")
    )


def test_section_14_names_every_override_tag() -> None:
    section = _section(14)
    for tag in get_args(OverrideTag):
        assert f"`{tag}`" in section, tag
    assert "`override_ranges`" in section
    assert "`override_primary_evidence_above_p90`" in section
    # rule 2 counts the tags in words: the two rates make twenty-seven (spec 2026-12-05 valuation
    # tab, 5.5)
    assert len(get_args(OverrideTag)) == 27
    assert "A tag that is not one of the twenty-seven:" in section
    assert "twenty-five" not in section


def test_a_company_may_have_its_own_rates() -> None:
    """Spec 2026-12-05 valuation tab, 5.5 and 7: 4.1 says a company may have its own hurdle rate
    or terminal growth, which its review reads in the setting's place; 14.2 has the two rows, every
    route's, in the settings' ranges, and says the two are the owner's alone, with their sentences,
    the locked names keeping theirs; 14.3's rules name the agent's refusal and the range's; 14.4
    names the RULE entries they stand in place of; 14.5's order and labels name them right after
    the phase, and a pair that fails refuses its step while the next line carries the effect
    (the plan's ruling 1); the versions table's last row names the two tags. 4.1 and the row say
    that a reader of a stored result takes the result's rates and that the returns table's
    hurdle rate row shows the rate in force for the company (5.5); 4.11's r and 16's returns
    table name the company's own hurdle rate."""
    assert (
        "A company may have its own hurdle rate or terminal growth, the owner's override of"
        " `rate.required_return` or `rate.terminal_growth` (14.2). The review runs the company as"
        " if the setting were that figure, restated into its reporting currency as the setting is"
        " (7). The mechanical value reads the setting."
    ) in _section(4)
    assert (
        "A reader that rebuilds figures from a stored result takes the two rates from the result."
        " The hurdle rate row of the returns table shows the rate in force for the company."
    ) in _section(4)
    assert (
        "or on a review under a company's own hurdle rate the `rate.required_return` input in its"
        " place, restated the same way (4.1)"
    ) in _section(4)
    assert (
        "The returns table's hurdle rate is the rate in force for the company: the policy's r, or"
        " the company's own hurdle rate in its place, the owner's applied `rate.required_return`"
        " (4.1)"
    ) in _section(16)
    reviews = _section(14)
    inputs = reviews[reviews.index("### 14.2") : reviews.index("### 14.3")]
    for tag, takes in (("rate.required_return", "4% to 20%"), ("rate.terminal_growth", "0% to 5%")):
        [row] = [x for x in inputs.splitlines() if x.startswith(f"| `{tag}` |")]
        assert row.startswith(f"| `{tag}` | every route |") and row.endswith(f"| {takes} |"), tag
        assert "the owner's alone" in row, tag
    assert (
        "The two rates are the owner's alone: an agent's override of either is refused"
        " `refused-locked`, and a sensitivity reading takes neither on an axis."
    ) in inputs
    locked = (LOCKED["required_return"], LOCKED["terminal_growth"])
    for sentence in (*OWNERS_ALONE.values(), *locked):
        assert f'"{sentence}"' in inputs, sentence
    rules = reviews[reviews.index("### 14.3") : reviews.index("### 14.4")]
    for words in (
        *(f'"{s}"' for s in OWNERS_ALONE.values()),
        '"rate.required_return takes 4% to 20%"',
    ):
        assert words in rules, words
    read = reviews[reviews.index("### 14.4") : reviews.index("### 14.5")]
    assert "`required_return`, `terminal_growth`" in read
    bridge = reviews[reviews.index("### 14.5") : reviews.index("### 14.6")]
    assert ", ".join(f"`{tag}`" for tag in BRIDGE_ORDER) in bridge
    assert "phase, hurdle rate, terminal growth, NTM earnings," in bridge
    assert f'"{RATES_PAIR}"' in bridge
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    assert "`rate.required_return` and `rate.terminal_growth`" in rows[-1]
    assert (
        "A reader that rebuilds figures from a stored result, a price refresh's reprice and what"
        " the price needs, takes the two rates from the result, and the returns table's hurdle"
        " rate row shows the rate in force for the company (4.1)."
    ) in rows[-1]
    assert rows[-1].endswith(" No mechanical value moves. |")
    # the refusal stands in 5.1's guard order, right after the deciles' guard, and in section 9
    guards = next(x for x in _section(5).splitlines() if x.startswith("Before any route"))
    assert guards.startswith(
        "Before any route, in this order: no universe deciles yet; under a company's own hurdle"
        f' rate or terminal growth (14.4), "{RATES_PAIR}"'
    )
    assert guards.index(RATES_PAIR) < guards.index("the assembly's refusal")
    reasons = [x for x in _section(9).splitlines() if x.startswith("| ")]
    pair = f"| {RATES_PAIR} (only under a company's own rates) | 14.4 |"
    assert reasons.index(pair) == reasons.index("| no universe deciles yet | 3.3 |") + 1


def test_the_system_drops_a_rate_whose_pair_no_longer_holds() -> None:
    """Spec 2026-12-05 valuation tab, 5.5 and 5.9: 14.6 says the system drops a company's own rate
    where the pair no longer holds, with the engine's refusal as its reason, after the route's
    test and before the period-tied tests, and that an agent may replace or drop an owner's
    override of an input and neither rate; the versions table's last row says both."""
    reviews = _section(14)
    held = reviews[reviews.index("### 14.6") : reviews.index("### 14.7")]
    dropped = (
        "The system drops a company's own rate where the terminal growth in force is no longer"
        " below the hurdle rate in force, with the reason"
        f' "{RATES_PAIR}".'
    )
    assert dropped in held
    route = held.index('"the Decline route does not read the input" say')
    assert route < held.index(dropped) < held.index("Each period-tied override left is then")
    assert (
        "This test runs after the route's, on any row, an unclassified one too, with its ledger"
        " row resting on the snapshot, and the web's answer names the rate so dropped"
    ) in held
    agent = (
        "An agent may replace or drop an owner's override of an input, and neither of the two"
        " rates."
    )
    assert agent in held
    assert f'Its drop of either rate is refused, "{OWNERS_ALONE["rate.required_return"]}"' in held
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    assert (
        "The system drops a company's own rate where the terminal growth in force is no longer"
        " below the hurdle rate in force, and an agent may replace or drop an owner's override of"
        " an input, and neither of the two rates (14.6)."
    ) in rows[-1]


def test_an_agent_s_revenue_step_is_the_one_the_charge_pays_for() -> None:
    """Spec 2026-11-14 6.1 and 6.3: 4.8 and 5.3 say the charge reads an agent's revenue step in
    place of the consensus's, while an earnings step override still moves only the fallback; 4.8
    and 5.12 name the `charge` entry's three keys; 5.11's flag says "revenue growth" for an agent's
    step too; 6.4's cross-check takes none; 14.4 gives the two inputs their bullet, with the
    reading, the steps found; and 11's row cites every section that states the rule."""
    four = _section(4)
    for words in (
        "an agent's revenue step (`revenue.step_2`, `revenue.step_3`, 14.4) in its place",
        "`revenue_steps_found`",
        "`revenue_step_source`",
    ):
        assert words in four, words
    five = _section(5)
    for words in (
        (
            "an earnings step override (`path.step_2`, `path.step_3`) moves that fallback and never"
            " a revenue step the consensus gives"
        ),
        (
            "an agent's `revenue.step_2` or `revenue.step_3` (14.4) replaces the consensus revenue"
            " step"
        ),
        (
            "the owner funds the growth.\" where the year's h is a revenue step, the consensus's or"
            " an agent's"
        ),
        "`revenue_steps_found`",
        "`revenue_step_source`",
    ):
        assert words in five, words
    six = _section(6)
    assert "reads the consensus revenue steps as found and no agent's" in six
    fourteen = _section(14)
    bullet = next(x for x in fourteen.splitlines() if x.startswith("- `revenue.step_2`"))
    for words in (
        "the consensus revenue step as found",
        "`path.step_2` and `path.step_3` still move the earnings steps",
        "a cross-check does not read them",
        "Period-tied only",
    ):
        assert words in bullet, words
    assert "the revenue steps, the consensus's as found (`charge.revenue_steps_found`" in fourteen
    row = next(x for x in _section(11).splitlines() if x.startswith("| 1.4, policy v16 |"))
    assert "(4.8, 5.3, 5.11, 5.12, 6.4, 14.2 to 14.5, 14.9)" in row


def test_a_thin_revenue_step_is_not_read() -> None:
    """Spec 2026-11-14 6.2, method 1.5: 5.3 states the rule, the count it reads and a missing
    count, what an earnings step override then moves, the agent's step over the rule and the
    Decline route's like rule; 4.8 and 5.12 name the source `thin`; 6.4's cross-check follows; 14.4
    says what an earnings step override moves and that the reading stays the step found; 11 has the
    1.5 row after the 1.4 one."""
    five = _section(5)
    bullet = next(x for x in five.splitlines() if x.startswith("- a consensus revenue step above"))
    for words in (
        # the size test (spec 2026-11-14 6.2, as narrowed on 2026-11-15)
        "a consensus revenue step above `thin_revenue_step_max` (50%) whose landing year has",
        "fewer than `analyst_min` (5) revenue analysts, or no count, is thin and not read",
        "A step at or below 50% is read on any count",
        "The count is FMP's revenue analyst count of the landing year alone",
        "so an earnings step override moves the charge of that year",
        "an agent's `revenue.step_2` or `revenue.step_3` still stands over the rule",
        "The Decline route leaves out a consensus year on too few revenue analysts",
    ):
        assert words in bullet, words
    assert "So does a thin one, a consensus revenue step above `thin_revenue_step_max`" in (
        _section(4)
    )
    value = next(x for x in _section(4).splitlines() if "`thin_revenue_step_max` | no |" in x)
    assert "spec 2026-11-14 6.2" in value
    assert "`consensus`, `agent`, `thin` (5.3) or `none`" in five
    assert "`consensus`, `agent`, `thin` (the consensus's step left out as thin" in _section(4)
    assert "leaves a thin step out as the route does (5.3)" in _section(6)
    fourteen = _section(14)
    assert "A thin consensus revenue step (5.3) does not stand" in fourteen
    assert "On a thin year the reading is still the step found" in fourteen
    # a sensitivity grid marks the growth the charge read (14.8)
    assert "On a thin year (5.3) the pair marked is the earnings step's, not the step" in fourteen
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    thin = next(
        k
        for k, x in enumerate(rows)
        if x.startswith("| 1.5, policy v16 | 2026-11-15 | A thin revenue step is not read")
    )
    assert rows[thin - 1].startswith("| 1.4, policy v16 |")
    assert "above `thin_revenue_step_max` (50%)" in rows[thin]
    assert "Policy v16 gains one value for the rule, `thin_revenue_step_max` (50%)" in rows[thin]


def test_the_runway_returns_rulings_of_2026_11_15() -> None:
    """The founder's rulings of 2026-11-15 on the runway return (B-8, B-170): 4.7 and 14.4 say an
    agent's ``return.runway`` sets the terminal return by the moat's rule on every row, 4.6's
    edge follows, and 11 has the row after the thin rule's, the method unchanged at 1.5."""
    four = _section(4)
    assert (
        "Under an agent's `return.runway` (14.4) the override is the return in force, and the "
        "rule reads it in place of the measure on every row"
    ) in four
    assert "and the Wide moat's terminal return reads the override (4.7, 14.4)" in four
    assert "the Wide moat's terminal return stays on the measure" not in four
    fourteen = _section(14)
    bullet = next(
        x for x in fourteen.splitlines() if x.startswith("- `return.runway` replaces the runway")
    )
    for words in (
        (
            "The override is the return in force, so the moat's terminal rule (4.7) reads it in "
            "place of the measure, on every row"
        ),
        (
            "So the terminal return never stands above an agent's start at or above r, while a "
            "start below r, which the range allows, still fades up to r"
        ),
        "the same terminal return",
        (
            "on Mature Growth the value under the override alone is the row's own return "
            "sensitivity at the same figure (5.8; the Mature Stable route has no return sensitivity)"
        ),
    ):
        assert words in bullet, words
    assert "the terminal return stays at r" not in bullet
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    rulings = next(
        x
        for x in rows
        if x.startswith(
            "| 1.5, policy v16 | 2026-11-15 | The runway return's rulings (founder 2026-11-15"
        )
    )
    assert rows[rows.index(rulings) + 1].startswith("| 1.6, policy v16 |")
    assert "The method is unchanged at 1.5: no mechanical value moves." in rulings
    assert "the moat's terminal rule reads it in place of the measure on every row" in rulings
    # the marginal return at a constant margin: recorded, shown and never used (4.6)
    paragraph = next(
        x for x in four.splitlines() if x.startswith("The row records one more figure, shown and")
    )
    for words in (
        "the five-year marginal return at a constant margin (`runway_return.constant_margin`)",
        (
            "the newest kept year's NOPAT over that fiscal year's revenue, times the revenue added "
            "over the average capital added across the marginal span"
        ),
        "so a margin that rose on the revenue already there reads as a return on new capital",
        "It holds no figure with fewer than six kept years",
        "The engine keeps the marginal (founder 2026-11-15)",
    ):
        assert words in paragraph, words
    assert "`runway_return` gains `constant_margin`" in rulings
    # the cap is a setting; the other calls stand, and no cap bounds a return on capital near zero
    value = next(x for x in four.splitlines() if "| `return_without_goodwill_cap` | yes |" in x)
    assert "a setting since the founder's ruling of 2026-11-15" in value
    assert "`return_without_goodwill_cap` (25%), becomes a setting" in rulings
    assert "A return far above 100% on capital near zero stands with no cap" in rulings
    # B-8's last part: the chart and its table do not print a ROIC on capital at or below zero
    sixteen = _section(16)
    assert (
        "a ROIC year on average invested capital at or below zero written as its note"
    ) in sixteen
    assert "as the page's ROIC chart leaves that year out and names it under the chart" in sixteen
    assert "the report page's ROIC chart leaves a year on average invested capital" in rulings
    assert "an agent set at r, which sets the terminal return at r too (14.4)" in four


def test_the_adr_ratio_is_found_from_the_two_counts() -> None:
    """Spec 2026-11-19 6.2, method 1.6: 4.2 states the rule with its limits, FMP's ADR flag its
    guard; section 2 reads no ratio from GuruFocus; 5.12 and 7.1 make the input an estimate from the
    counts on the rows the rule found a ratio on; the note and the refusal lose "ADR ratio", the
    refusal row naming the old ending; 11 has the 1.6 row last."""
    four = _section(4)
    for words in (
        (
            "when FMP flags the company as an ADR (the ADR flag of section 2), the quote gives its "
            "count and a diluted count is on file. A row without the flag reads its counts as the "
            "split rule alone reads them."
        ),
        "No vendor on file states the ratio, so the rule finds it from the counts.",
        (
            "For a count c that differs from the count A it is judged against, the multiple m is "
            "A ÷ c, then A ÷ (c × the pending splits' ratio)."
        ),
        "A multiple between the two gives no candidate.",
        (
            "the diluted count against the quote's count; then, when the diluted count does not "
            "differ, each trailing period"
        ),
        (
            "oldest first, the newest against the quote's count and each older one against the "
            "diluted count. A period that differs and fits no whole number is passed over"
        ),
        (
            "\"share basis unclear: the newest period's count <c> against the quote's <Q>\", the "
            "counts in millions to one decimal, every figure as stored."
        ),
        "With a ratio found, a count fits a factor f of 1, ρ and 1 ÷ ρ, tried in that order",
        "1,450.8 m (the ratio 10)",
        'a count a third of the quote\'s reads "a third (the ratio 3)"',
        (
            "No whole number is too large to be a ratio: a count held in thousands reads as a "
            "ratio of 1,000."
        ),
        "so ρ is always the whole number, 3 where a vendor would state 0.3333",
    ):
        assert words in four, words
    for gone in ("the ADR ratio 10", "whatever FMP's ADR flag", "ADSs to one share"):
        assert gone not in four, gone
    two = _section(2)
    # section 2 names no GuruFocus call that runs (spec 2026-11-19 8.10) and no depositary ratio
    assert "No call goes to GuruFocus" in two and "depositary" not in two
    five = _section(5)
    assert "`adr_ratio` (unit `ratio`, an estimate under the method `counts-ratio`" in five
    assert "absent on every other row, an ADR whose counts agree among them included" in five
    seven = _section(7)
    assert "no vendor on file states it" in seven
    assert "GuruFocus's depositary receipt ratio" not in seven
    eight = _section(8)
    basis = next(x for x in eight.splitlines() if x.startswith("| `basis-scaled` |"))
    assert "by the ratio or its inverse" in basis
    assert "a flagged ADR the rule found a ratio on" in basis and "ADR ratio" not in basis
    refusal = next(x for x in _section(9).splitlines() if x.startswith("| share basis unclear"))
    assert refusal.startswith(
        "| share basis unclear: the newest period's count <c> against the quote's <Q> (a snapshot "
        'valued before method 1.6 may carry the ending " (the ADR ratio <ρ>)") | 4.2 |'
    )
    row = next(x for x in _section(11).splitlines() if x.startswith("| 1.6, policy v16 |"))
    assert row.startswith(
        "| 1.6, policy v16 | 2026-11-19 | The ADR ratio from FMP's two share counts (spec "
        "2026-11-19 6.2"
    )
    for words in (
        "No vendor's ratio is read",
        "FMP's ADR flag guards the rule",
        "On refresh 68, valued in memory on 2026-11-19, no value moved",
    ):
        assert words in row, words


def test_method_1_7_takes_no_gap() -> None:
    """Spec 2026-11-19 7.2 to 7.4, method 1.7: 4.1 has the two new values with their sources and
    not the non-recurring flag's share; 5.11 reads reason 1 by the warning's test; 5.12 and 6.5
    cite the street EPS on Mature Stable; 6.1 says the refusal carries the warning; section 8 has
    the spec's row for the warning, the twelve quality warnings with it in the place of
    ``large-nri``, and neither removed code; 11 has the 1.7 row before 1.8's. Spec 7.1, the gap
    taken out of the mechanical routes: 5.9 has the clean figures equal the reported ones but
    under an agent's gap; 6.1 takes E less an agent's gap alone; no route cites GuruFocus's EPS
    (5.12, 5a.14, 6a.10); 13 has the Words table's entry; 14.2 and 14.4 make the whole gap the
    agent's and the engine's reading 0.0; and the 1.7 row says so. The policy the head names, and
    the versions 4.1 keeps, are policy v18's (``test_policy_v18_drops_three_values``)."""
    text = METHOD.read_text(encoding="utf-8")
    four = _section(4)
    one_time = next(x for x in four.splitlines() if "| `one_time_items_share` | yes |" in x)
    assert (
        "the founder, 2026-11-19: of four thresholds tested on 392 Mature Stable rows" in one_time
    )
    mark = next(x for x in four.splitlines() if "| `warning_mark_min` | no |" in x)
    assert "the founder, 2026-11-19: three warnings or more" in mark
    # the final review of plan 2, Minor 2: a valued row whose counting review refuses is marked
    assert (
        "a mechanical value with 3 quality warnings or more and no reviewed value is marked"
    ) in mark
    # its Minor 1: the warning's compare, and reason 1's, allow for binary floating point
    constants = four[four.index("### 4.1a") : four.index("### 4.2")]
    assert (
        "the 1e-12 under `one_time_items_share` within which the warning `one-time-items` and the "
        "first reason of `sbc-basis-uncertain` read a share as at the threshold, so a gap of "
        "exactly 20% fires whatever binary floating point makes of it (section 8)."
    ) in constants
    assert "`nri_flag_share`" not in four
    five = _section(5)
    assert (
        "Reason 1: the test reads `includes-sbc` on a material stock pay where GAAP trailing EPS "
        "and the street's differ by `one_time_items_share` (20%) or more"
    ) in five
    stable = _section(6)
    assert "street trailing EPS" in stable[stable.index("### 6.5") :]
    assert "carries the warning `one-time-items` where its test holds" in stable
    eight = _section(8)
    row = next(x for x in eight.splitlines() if x.startswith("| `one-time-items` |"))
    # spec 7.2's row word for word, its formula's bars escaped so the table keeps three cells
    assert row == (
        '| `one-time-items` | yes | a Mature Stable row, valued or refused "no positive trailing '
        'earnings", whose GAAP trailing diluted EPS and street trailing EPS (5.12) differ by '
        "`one_time_items_share` (20%) of the GAAP figure's size or more: \\|GAAP − street\\| ÷ "
        "\\|GAAP\\| at the threshold less 1e-12 or more (4.1a), so a gap of exactly 20% fires "
        "whatever binary floating point makes of it; "
        "silent without a street figure, with a GAAP EPS of zero, and under an agent's "
        '`earnings.nri_gap`, which decides the items. Word "One-time items". The sentence names '
        "the two figures and the share: \"GAAP trailing EPS is $4.10 and the analysts' is $5.20, "
        "apart by 26.8% of GAAP EPS, at or above 20.0%. The trailing earnings may hold one-time "
        "items, which the mechanical value keeps; a review takes them out through "
        '`earnings.nri_gap`." |'
    )
    assert "They are `one-time-items`, `value-spread`," in eight
    outside_history = text.replace(_section(11), "")
    for gone in ("large-nri", "consensus-basis-unknown", "nri_flag_share"):
        assert gone not in outside_history, gone
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row17 = next(x for x in rows if x.startswith("| 1.7, policy v17 |"))
    assert rows[rows.index(row17) + 1].startswith("| 1.8, policy v17 |")
    for words in ("`one-time-items`", "`large-nri`", "`consensus-basis-unknown`", "policy v17"):
        assert words in row17, words
    # spec 7.1: the mechanical routes take no gap
    clean = five[five.index("### 5.9") : five.index("### 5.10")]
    assert (
        "Clean trailing EPS = GAAP trailing diluted EPS − an agent's non-recurring gap "
        "(`earnings.nri_gap`, 14.4), nil without one."
    ) in clean
    assert (
        "on a mechanical row the clean figures, the clean EPS and the clean P/E, equal the "
        "reported ones, and EPV rests on the reported EPS; they differ under an agent's gap alone"
    ) in clean
    assert (
        "E = trailing net income − an agent's non-recurring gap × diluted shares; the mechanical "
        "route takes no gap (spec 2026-11-19 7.1)."
    ) in stable
    assert "GuruFocus EPS" not in outside_history and "the gap found" not in outside_history
    assert (
        "| Non-recurring gap | The one-time items in the trailing earnings a share, after tax, "
        "which an agent sets in a review; a net charge is negative |"
    ) in _section(13)
    fourteen = _section(14)
    gap_row = next(x for x in fourteen.splitlines() if x.startswith("| `earnings.nri_gap` |"))
    assert "the whole gap is the agent's, since the engine finds none" in gap_row
    reads = fourteen[fourteen.index("### 14.4") : fourteen.index("### 14.5")]
    for words in (
        "`earnings.nri_gap` is the non-recurring gap, the agent's whole figure",
        "which reads trailing GAAP EPS less the agent's figure, so an override of 0.0",
        (
            "nil on a Mature Growth or Mature Stable result without one (on a refusal, the route "
            "its phase takes) and none on any other route: the engine finds none, so a bridge's "
            "old value is 0.00"
        ),
    ):
        assert words in reads, words
    for words in ("no non-recurring gap", "`gf_eps_ttm`", "drops (14.6)", "values move"):
        assert words in row17, words
    # the final review of plan 2, T9-c: CLS's 36 is the one override of any kind that drops
    assert "PLTR's 20, lasting, stays, and no other override drops;" in row17


def test_the_overview_marks_a_value_with_no_reviewed_value() -> None:
    """The final review of plan 2, Minor 2: the mark waits on no reviewed value, not on no
    review, since a valued row whose counting review refuses is marked (method 8); the overview
    says so in its line on the flags."""
    overview = (METHOD.parent / "method-overview.md").read_text(encoding="utf-8")
    assert (
        "the screen marks a mechanical value with three or more and no reviewed value."
    ) in " ".join(overview.split())


def test_the_method_reads_no_gurufocus_key_ratios() -> None:
    """Spec 2026-11-19 7.1: the ``keyratios`` call goes, and with it the rules written for its two
    figures. Section 2 says no call goes to GuruFocus since spec 2026-11-19 8.10, its stored
    answers unread; the split rule and the listed-share basis (4.2), 7.1 and the currency's table
    (7.4) name no GuruFocus EPS, 7.4 bringing the street actuals alone into the currency; 1.7's row
    names the call and its stored answers, unread."""
    text = METHOD.read_text(encoding="utf-8")
    outside_history = text.replace(_section(11), "")
    for gone in (
        "keyratios",
        "gf-ratio",
        "GuruFocus's EPS",
        "GuruFocus's two EPS",
        "GuruFocus's trailing EPS",
        "GuruFocus states its EPS",
    ):
        assert gone not in outside_history, gone
    two = _section(2)
    assert "No call goes to GuruFocus (spec 2026-11-19 8.10)" in two
    assert "still runs" not in two and "`summary`" not in two
    seven = _section(7)
    assert "Assembly brings the street actuals into the currency" in seven
    assert "the mean of the trailing periods' period-end rates" not in seven
    row17 = next(x for x in _section(11).splitlines() if x.startswith("| 1.7, policy v17 |"))
    for words in ("`keyratios`", "`gf-ratio`", "unread", "`summary`"):
        assert words in row17, words


def test_method_1_8_reads_the_moat_table() -> None:
    """Spec 2026-11-19 8.5, 8.2 and 12, method 1.8: the head names the method; section 2 lists the
    moat table and no GuruFocus row; 4.9 is spec 8.5's text; 4.9a states the rule as it ran, its
    cyclical list the rule's 27 names; 5.1, 6b.1 and section 9 place the guard "no moat class";
    5.12 has the input's three forms and no route cites the moat score, and 5a.14, 6a.10 and 6b.6
    cite it after their RULE inputs; section 12 names the founder's table as the source; 11 has
    the 1.8 row under policy v17, before policy v18's, and neither says a GuruFocus call runs."""
    text = METHOD.read_text(encoding="utf-8")
    assert (
        "| Method version | `fairband-mechanical/1.11` (`fairband.engine.METHOD_VERSION`) |" in text
    )
    two = _section(2)
    assert "GuruFocus `summary` |" not in two
    assert "| Moat class | the packaged moat table `moat-classes-v1.toml`" in two
    assert "stay in the database, and the method reads none of them." in two
    four = _section(4)
    nine = four[four.index("### 4.9 ") : four.index("### 4.9a")]
    assert (
        "The moat class is the company's row in the moat table (`moat_classes`): Wide, Narrow or "
        "None. The table is Fairband's own."
    ) in nine
    assert (
        'A company with no row is refused, "no moat class" (5.1): one that entered the universe '
        "after the file was cut. The owner's class, an agent's verdict or the file's next version "
        "lifts the refusal. The moat enters in three places:"
    ) in nine
    assert "Moat Score" not in nine
    rule = four[four.index("### 4.9a") : four.index("### 4.10")]
    for words in (
        (
            "The rule writes the first class of a company in the moat table (4.9). The engine does "
            "not run it"
        ),
        "none with fewer than ten such years, or when either end is not above zero",
        "a tie in revenue ranks by symbol, A first",
        "It is steady with ten margins, none below 80% of their median.",
        (
            "A company on the cyclical list that meets rule 5 is Narrow; rule 3 comes first, so the "
            "list never lifts a None."
        ),
        "Semiconductors are left out on purpose",
        "Size is revenue, never market value",
        "`Chemicals - Specialty` is not on the list",
    ):
        assert words in rule, words
    listed = rule[rule.index("- Housing and construction:") : rule.index("Semiconductors")]
    assert set(re.findall(r"`([^`]+)`", listed)) == CYCLICAL and len(CYCLICAL) == 27
    assert "Oil & Gas Energy" not in rule
    five = _section(5)
    guards = five[five.index("### 5.1") : five.index("### 5.2")]
    assert (
        "The last guard before a route is the moat class (4.9): a company with no row in the moat "
        'table is refused "no moat class". A Start-up row meets it right before its route (6b)'
    ) in guards
    assert "Every other row is refused without trailing figures, then meets the guard." in guards
    inputs = five[five.index("### 5.12") : five.index("### 5.13")]
    for row in (
        (
            "| the file's | RULE, kind rule | \"moat table fairband-moat-v1\", the file's version "
            '| the entry\'s date | "Wide" |'
        ),
        (
            '| the owner\'s | JUDGMENT, kind judgment | "owner" | the day of the write | "Wide", or '
            '"Wide: <reason>" |'
        ),
        (
            '| an agent\'s | JUDGMENT, kind judgment | "agent claude-opus-5-5", the principal and '
            'the actor | the day of the write | "Wide: <reason>" |'
        ),
    ):
        assert row in inputs, row
    outside_history = text.replace(_section(11), "")
    assert "moat score;" not in outside_history and "no moat score" not in outside_history
    start_up = text[text.index("### 6b.1") : text.index("### 6b.2")]
    assert 'a Start-up row with no row is refused "no moat class"' in start_up
    assert "| no moat class | 4.9, 5.1 |" in _section(9)
    sources = _section(12)
    assert "the gate tests, the moat table |" not in sources
    assert "`docs/gurufocus-removal.md` 6.4" in sources
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.8, policy v17 |"))
    assert row.startswith("| 1.8, policy v17 | 2026-11-21 | The moat table (spec 2026-11-19 8")
    for words in ('"no moat class"', "`moat_score`", "`moat_classes`", "unread", "74 corrections"):
        assert words in row, words
    # the acceptance's counts on refresh 68's data, each with its denominator (spec 2026-11-19 10),
    # as the 1.7 row gives plan 2's; the class triples read again on the acceptance's copy
    for words in (
        (
            "161, 1,155 and 47 over its 1,363 valued rows, where the Moat Score as the policy read "
            "it gave 145, 1,132 and 86"
        ),
        (
            "285 of the 1,488 companies with a class under both change it: 108 None to Narrow, 67 "
            "Narrow to Wide, 57 Narrow to None, 52 Wide to Narrow and 1 Wide to None"
        ),
        "1.7 refused 45 more before it read a class, and 25 are refused before either reads one",
        (
            "Of the 1,344 valued rows, 165 values move, 108 up and 57 down, 54 of them up and 12 "
            "down by 20% or more; 233 buy levels move, every valued row whose class changed"
        ),
        'No row crosses between valued and refused, and none is refused "no moat class".',
        (
            "Of the 28 reviews, one moves: CRM's, from $213.35 to $175.15, its mechanical value "
            "falling from $235.84 to $187.30 under Narrow."
        ),
        "TTMI's, NVO's and RELX's stay",
    ):
        assert words in row, words
    assert "plan 3's readout counts them" not in row
    # the 1.8 rows describe what ships, one version under policy v18: no GuruFocus call runs, and
    # the override of the tag is refused for the agent's verdict (the final review, I2 and M4)
    assert (
        "Assembly no longer reads GuruFocus's `summary`, and the call itself leaves with policy "
        "v18 (section 2)."
    ) in row
    assert (
        "An override of `moat.class` is refused: an agent records its verdict with `moat_set`, and "
        "a report needs that verdict on its snapshot (14.2, 14.3, 16.3)."
    ) in row
    for each in (x for x in rows if x.startswith("| 1.8, ")):
        assert "the fetch still asks" not in each and "runs until it goes" not in each
    # section 2 says nothing unchanged from nothing; 4.9a's margin skips a statement with no
    # revenue too; the routes' DATA lists hold no RULE or JUDGMENT input (the final review, M5 to
    # M7)
    assert "The retry counts and the run's 429 path are unchanged." not in two
    assert (
        "a statement without a gross profit or a revenue, or with a revenue of zero, gives no "
        "margin"
    ) in rule
    for start, end in (
        ("### 5a.14", "### 5a.15"),
        ("### 6a.10", "### 6a.11"),
        ("### 6b.6", "### 6b.7"),
    ):
        part = text[text.index(start) : text.index(end)]
        assert "`adr_ratio`, `fx_rate` and `inflation_differential` as 5.12;" in part, start
        assert "and `moat_class` as 5.12" not in part, start
        assert part.count(" The input `moat_class` as 5.12 cites it.") == 1, start
        rules = part.index(" RULE: ")
        assert part.index(" The input `moat_class` as 5.12 cites it.") > rules, start


def test_policy_v18_drops_three_values() -> None:
    """Spec 2026-11-19 8.9, policy v18 under method 1.8: the head names policy v18; 4.1 reads every
    value from the v18 file, keeps v1 to v17 while the engine loads v18, and holds no row for the
    Moat Score's two thresholds or GuruFocus's reuse window, nor names GuruFocus's observation
    dates in the rate history's source; section 2 names no GuruFocus call and no reuse window of
    7 days, since the call went (spec 2026-11-19 8.10); 11 has the v18 row last, after the 1.8 row
    under v17, saying no value moves."""
    text = METHOD.read_text(encoding="utf-8")
    assert (
        "| Policy version | `fairband-policy-v21` (`src/fairband/policy/fairband-policy-v21.toml`) |"
    ) in text
    assert (
        "| Method version | `fairband-mechanical/1.11` (`fairband.engine.METHOD_VERSION`) |" in text
    )
    four = _section(4)
    assert "Every value comes from `fairband-policy-v21.toml`" in four
    assert (
        "Policies v1 to v20 stay in the package unchanged, because the snapshots valued under them "
        "cite their hashes. The engine loads v21 only."
    ) in four
    outside_history = text.replace(_section(11), "")
    for gone in ("`moat_wide_min`", "`moat_narrow_min`", "`refresh.gf_reuse_days`"):
        assert gone not in outside_history, gone
    assert "Reuse window, GuruFocus" not in four and "Moat: score" not in four
    depth = next(x for x in four.splitlines() if "| `refresh.fx_history_years` | no |" in x)
    assert (
        "spec 2026-11-10 9: the trailing periods' ends lie within 15 months, and three years "
        "leaves room; no source gives the number |"
    ) in depth
    assert "GuruFocus" not in depth
    assert "No call goes to GuruFocus" in _section(2) and "7 days" not in _section(2)
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.8, policy v18 |"))
    assert row.startswith(
        "| 1.8, policy v18 | 2026-11-21 | The policy drops the Moat Score's two thresholds and "
        "GuruFocus's reuse window. "
    )
    assert row.endswith(" The method is unchanged at 1.8: no value moves. |")
    for words in (
        "`moat_wide_min` and `moat_narrow_min`, unread since method 1.8",
        "the setting `refresh.gf_reuse_days` (spec 2026-11-19 8.9; 4.1)",
        "A stored value of the setting is skipped, and deleted at the next save or reset",
        (
            "GuruFocus's `summary` call leaves with it, with its client and its key: Fairband makes "
            "no GuruFocus call (spec 2026-11-19 8.10; section 2)."
        ),
    ):
        assert words in row, words
    assert rows[rows.index(row) - 1].startswith("| 1.8, policy v17 |")


def test_policy_v19_sets_the_three_thresholds() -> None:
    """Spec 2026-11-23 thresholds, 3 and 5.1: section 4.1 gives the three values policy v19 sets,
    each with the figure it had before and its source, 4.10 the band's and the trim's defaults,
    and the version table a row for policy v19 under method 1.8 that says no value moves."""
    four = _section(4)
    for words in (
        "| Margin of safety: None 40%, Narrow 30%, Wide 20% (policy v19; 45%, 35% and 25% before) |",
        "| Fair band 0.90 to 1.10 × value (policy v19; 0.85 to 1.15 before) | `fair_band` | yes |",
        "| Trim at 1.35 × value (policy v19; 1.5 before) | `trim_multiple` | yes |",
        "Morningstar's Equity Research Methodology (September 2022, Exhibit 4)",
    ):
        assert words in four, words
    levels = four[four.index("### 4.10") : four.index("### 4.11")]
    assert "(0.90 and 1.10 at the defaults)" in levels and "(1.35 at the defaults)" in levels
    assert "0.85 and 1.15 at the defaults" not in levels
    policy = load_policy()
    assert policy.margin_of_safety == {"None": 0.40, "Narrow": 0.30, "Wide": 0.20}
    assert (policy.fair_band, policy.trim_multiple) == ((0.90, 1.10), 1.35)
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.8, policy v19 |"))
    assert row.startswith("| 1.8, policy v19 | 2026-11-23 | The thresholds (spec 2026-11-23")
    for words in ("20%, 30% and 40% from Wide to None", "0.90 to 1.10", "1.35 (1.5)"):
        assert words in row, words
    assert "The method is unchanged at 1.8: no value moves." in row


def test_method_1_9_gives_the_first_edge_by_moat_class() -> None:
    """Spec 2026-11-23 thresholds, 5.2 and 5.3: 4.10 gives the first edge as the row's own buy
    level over its value, with the three classes' figures, and says no result holds the margin of
    safety; the routes' lists of RULE inputs no longer name it; the version table has the 1.9 row;
    and the Methodology page's table of words names the buy level, with no edge of one class."""
    text = METHOD.read_text(encoding="utf-8")
    four = _section(4)
    levels = four[four.index("### 4.10") : four.index("### 4.11")]
    for words in (
        "e1 = 1 − the margin of safety of the row's moat class, its buy level over its value",
        (
            "(0.80, 0.90, 1.10, 1.35 for a Wide row at the defaults; a Narrow row's e1 is 0.70 and"
            " a None row's 0.60)"
        ),
        "No result holds the margin of safety among its inputs (method 1.9)",
    ):
        assert words in levels, words
    assert "e1 = 1 − the Narrow margin of safety, e2" not in levels
    policy = load_policy()
    assert policy.edges_for("Wide") == pytest.approx((0.80, 0.90, 1.10, 1.35))
    assert (policy.edges_for("Narrow")[0], policy.edges_for("None")[0]) == pytest.approx((0.7, 0.6))
    assert "g_T, the margin of safety, the terminal return" not in text
    assert "`f_score_low`, the margin of safety, and" not in text
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.9, policy v19 |")]
    assert rows[-1].startswith("| 1.9, policy v19 | 2026-11-23 | The row's own first edge (spec")
    for words in (
        "0.80 for a Wide row, 0.70 for a Narrow row and 0.60 for a None row at the defaults",
        "No route writes the RULE input `margin_of_safety` any more",
        "No value a share and no level moves.",
    ):
        assert words in rows[-1], words
    page = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    assert "designation_edges" not in page
    assert '<td class="figure fb-num">under the buy level</td>' in page
    assert "The first edge is the company's own buy level" in page


def test_the_levels_and_the_word_follow_the_settings_in_force() -> None:
    """Spec 2026-11-23 thresholds, 5.3 and 5.4: 4.1 keeps the three thresholds out of the settings
    hash, 4.10 says every reader reads the levels and the word on the settings in force and that
    a published report's card keeps its record's stored levels, section 10 says a change of a
    threshold needs no revalue, 14.5 reads a reviewed row's levels the same way, and the
    Methodology page says a change shows at once and re-reads its examples under 1.9."""
    four = _section(4)
    assert (
        "Nor do the three thresholds, `margin_of_safety`, `fair_band` and `trim_multiple`, though "
        "they are valuation settings (spec 2026-11-23 thresholds, 5.3)"
    ) in four
    assert "the fair band's low must be above 1 − the Wide margin of safety" in four
    levels = four[four.index("### 4.10") : four.index("### 4.11")]
    for words in (
        "every reader reads them again on the settings in force",
        "from the record's stored value and its moat class",
        "A published report's value card is a record",
    ):
        assert words in levels, words
    assert "The levels are computed once at valuation and shown as figures" not in levels
    ten = _section(10)
    assert (
        "A change of the margin of safety, the fair band or the trim multiple needs no revalue "
        "(spec 2026-11-23 thresholds, 5.3)"
    ) in ten
    reviews = _section(14)
    assert (
        "its fair band and its buy and trim levels read on the settings in force (4.10)" in reviews
    )
    assert "the designation read at the latest snapshot's price on the edges of the" in reviews
    assert "on the effective policy's edges" not in reviews
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    assert (
        "A change of the margin of safety, the fair band or the trim multiple shows on every row "
        "at once. None of the three moves a value."
    ) in page
    assert "Method 1.9 (23 Nov 2026" in page and "so the figures stand under 1.9" in page


def test_a_price_refresh_stores_the_levels_of_the_settings_in_force() -> None:
    """The whole-branch review of the thresholds plan, 2026-11-23: a threshold is in no settings
    hash, so a price refresh reprices a row valued before a change of one, and it writes the levels
    of the policy in force beside the word read on them (`engine.route.reprice`). 4.10 and section
    10 say so, and 4.10 names the agents' tools that list records, which give stored figures."""
    four = _section(4)
    levels = four[four.index("### 4.10") : four.index("### 4.11")]
    for words in (
        (
            "The levels are computed at valuation and again at each price refresh, on the policy "
            "then in force (section 10)"
        ),
        (
            "the agents' `screen` and `company` tools and a cited level (16.3) show the levels of "
            "the settings in force"
        ),
        (
            "the tools that list records (`reviews`, `secondary`, `review_log`) give each record's "
            "stored figures"
        ),
    ):
        assert words in levels, words
    ten = _section(10)
    assert (
        "the value and the validity window stay, and the levels are written again on the value "
        "under the policy in force"
    ) in ten
    assert "the value, the levels and the validity window stay" not in ten
    assert "the next price refresh stores them on each repriced snapshot and review" in ten


def test_a_review_is_made_held_and_read_again() -> None:
    """Spec 2026-11-23 held reviewed value, 5.1 to 5.5 and 5.11: 14.6 says a review is made by a
    deliberate act, held, and read again by a refresh; what a carried copy keeps and what moves;
    the plain move; and the facts a refresh stores. Section 10 says each refresh carries the held
    review. 14.7's log tells the kinds apart, the review method of the held review is
    ``fairband-review/2``, whose row the versions table keeps, and 14.5 names the review method
    in force."""
    reviews = _section(14)
    held = reviews[reviews.index("### 14.6") : reviews.index("### 14.7")]
    for words in (
        "### 14.6 A review is made, held and read again",
        "A review a refresh writes is a reading and never the held review",
        "an agent adds, replaces or drops an override",
        "writes the moat class",
        "the held review is carried onto each new snapshot",
        "the price refresh's own three tests",
        "takes the plain move",
        "`held_as_made`",
        "changes neither the held value nor the facts stored for it",
        "the last good reading stands",
        "a state no write of the API makes",
    ):
        assert words in held, words
    assert "A review follows its company's snapshots." not in reviews
    made = reviews[reviews.index("### 14.5") : reviews.index("### 14.6")]
    assert f"`{REVIEW_METHOD}`" in made and "`fairband-review/1`" not in made
    log = reviews[reviews.index("### 14.7") : reviews.index("### 14.8")]
    assert "its kind, `made`, `held` or `reading`" in log
    ten = _section(10)
    assert "The review the company holds is carried onto the repriced snapshot (14.6)" in ten
    assert "The company's current review reprices with its snapshot" not in ten
    assert "reads each held review again (14.6)" in ten
    [row] = [x for x in _section(11).splitlines() if x.startswith("| 1.9, `fairband-review/2`")]
    assert row.startswith("| 1.9, `fairband-review/2`, policy v19 | 2026-11-23 | The held")
    assert "No mechanical value moves" in row


def test_a_made_act_with_no_override_reviews_the_mechanical_value() -> None:
    """The founder's decision of 2026-12-04, "when the agent agrees with the mechanical
    valuation, it should enter it under reviewed": 14.6 says a made act that leaves no override
    applied makes the review of the mechanical value, names the three acts that write it and the
    cases that write none; section 16 refuses a report on a valued company that has no review,
    in the server's own sentence; the review method it brought, ``fairband-review/3``, keeps its
    row in the versions table, the one place that names it now."""
    reviews = _section(14)
    held = reviews[reviews.index("### 14.6") : reviews.index("### 14.7")]
    for words in (
        "A made act that leaves no override applied makes the review of the mechanical value",
        '"when the agent agrees with the mechanical valuation, it should enter it under reviewed"',
        "the snapshot's result with an empty bridge and no override inside",
        "the value is fixed at its number until the next made review",
        "Review again with no override applied, for a company that holds no review too",
        "an agent's drop of its last override",
        "a moat class's write on a company that holds a review",
        "a class is no review of the value",
        "On a snapshot with no value there is nothing to agree with",
    ):
        assert words in held, words
    assert "leaves the company with no review, and its row is mechanical again" not in held
    text = METHOD.read_text(encoding="utf-8")
    cite = next(x for x in text.splitlines() if x.startswith("- `wrong snapshot`:"))
    assert f'is refused whole too, 409, "{NO_REVIEW}"' in cite
    assert NO_REVIEW == "review the value first: review_again"
    assert text.count("`fairband-review/3`") == 1  # its row alone
    [row] = [x for x in _section(11).splitlines() if x.startswith("| 1.11, `fairband-review/3`")]
    assert row.startswith(
        "| 1.11, `fairband-review/3`, policy v20 | 2026-12-04 | The mechanical value as the"
        " reviewed value (the founder's decision of 2026-12-04:"
    )
    for words in (
        "A made act that leaves no override applied writes the review of the mechanical value",
        f'"{NO_REVIEW}" (16.3)',
        "The mechanical method and the policy are unchanged at 1.11 and v20",
        "No mechanical value moves and no review on file changes",
    ):
        assert words in row, words


def test_an_owners_override_needs_no_evidence() -> None:
    """Spec 2026-12-05 valuation tab, 5.1, 5.2 and 7: 14.1 says an override is an agent's write
    or the owner's, and no longer that only an agent writes one; 14.3 says rule 5 does not bind
    the owner; the review method is ``fairband-review/4``, which 14's opening, 14.5 and the
    register name, and the versions table has its row, last."""
    reviews = _section(14)
    what = reviews[reviews.index("### 14.1") : reviews.index("### 14.2")]
    assert "An override is an agent's write or the owner's." in what
    assert "Only an agent adds or drops an override this round." not in reviews
    rules = reviews[reviews.index("### 14.3") : reviews.index("### 14.4")]
    assert "Rule 5 does not bind the owner" in rules
    text = METHOD.read_text(encoding="utf-8")
    assert REVIEW_METHOD == "fairband-review/4"
    # 14's opening, 14.5, the register and the row
    assert text.count("`fairband-review/4`") == 4
    assert "A review cites `fairband-review/4` (section 11)" in reviews
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    assert rows[-1].startswith(
        "| 1.11, `fairband-review/4`, policy v20 | 2026-12-06 | The owner's override (the"
        " Valuation tab's design, 2026-12-05): an owner's override needs no evidence."
    )
    assert "No mechanical value moves." in rows[-1]


def test_review_again_is_the_third_act() -> None:
    """Spec 2026-11-23 held reviewed value, 5.6: 14.6 names Review again as the third act that
    makes a review, an agent's (``review_again``) or the owner's, says it runs the recompute of an
    override's write with its refusals, and that with no override applied on a snapshot with no
    value it clears the held review. Save on the Valuation tab is the fourth (spec 2026-12-05
    valuation tab, 5.7)."""
    reviews = _section(14)
    held = reviews[reviews.index("### 14.6") : reviews.index("### 14.7")]
    for words in (
        "Four acts make one",
        "makes the review again with no change of an input",
        "the agents' `review_again` tool",
        '"review made again on snapshot <id>"',
        '"review cleared: no override applies"',
        '"no review for <symbol>"',
    ):
        assert words in held, words
    assert "Two acts make one" not in held and "Three acts make one" not in held


def test_save_is_the_fourth_act() -> None:
    """Spec 2026-12-05 valuation tab, 5.7 and 7: 14.6 names Save on the Valuation tab as the
    fourth act that makes a review, which stores the owner's changes as overrides, drops each the
    owner reset and runs the recompute, with a changed moat class written first as the owner's
    moat write (4.9), whose revalue makes no made review; it is one transaction, and with no
    change it is Review again. A Save that leaves no override applied is among the acts that
    write the review of the mechanical value. The versions table's last row says it in short."""
    reviews = _section(14)
    held = " ".join(reviews[reviews.index("### 14.6") : reviews.index("### 14.7")].split())
    for words in (
        (
            "Save on the Valuation tab is the fourth act that makes a review: it stores the owner's"
            ' changes as overrides, drops each override the owner reset ("reset by the owner")'
            " and runs the recompute. A change of the moat class in a Save is the owner's moat"
            " write (4.9), and the company is valued again before the overrides are stored."
        ),
        "That revalue makes no made review",
        "the Save's recompute writes the one made review the company then holds",
        "A Save is one transaction: a refused value or a failure at any step stores nothing.",
        "A Save with no change is Review again, with its ledger row",
        "Four acts write it",
        "a Save that leaves no override applied",
    ):
        assert words in held, words
    assert "Three acts write it" not in held
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    assert (
        "Save on the Valuation tab stores the owner's changes as overrides in one transaction, a"
        " changed moat class written first, and is the fourth act that makes a review (14.6)."
    ) in rows[-1]
    assert rows[-1].endswith(" No mechanical value moves. |")


def test_the_method_names_the_owner_s_override_where_it_reads_one() -> None:
    """Spec 2026-12-05 valuation tab, 5.1 to 5.4 and 7: where the method said an agent alone
    changes an input, the owner's override counts too. 14's opening names both; 14.1 says the
    principal moves no reading, the engine's three phrases that still name the agent, that an
    agent's refused override is stored and the owner's is not, and the owner's lifetime; 14.2's
    heading names the override, not the agent, and the moat class's row the owner's write; 14.3
    names Save among the writes the store-moved refusal binds; 14.6 says the owner's NTM anchor
    never drops by its guided year and an owner's reset is no reason a held value expires; 14.9
    binds the guidance item to an agent's anchor; 4.1, 4.2, 5.8 and the glossary read the
    owner's override and the company's own rate."""
    text = " ".join(METHOD.read_text(encoding="utf-8").split())
    reviews = " ".join(_section(14).split())
    for words in (
        (
            "An agent or the owner changes the method's inputs only through overrides, the moat"
            " class aside, which an agent records in the moat table with `moat_set` and the owner"
            " sets on the company page (4.9); the engine, not the agent or the owner, computes the"
            " value the overrides give: the reviewed value."
        ),
        (
            "An override's principal moves no reading: where this document names an agent's"
            " override of an input, or an agent's figure, the owner's does the same."
        ),
        "`held_growth_cap`'s note",
        "An agent's refused override is stored and applies nothing; the owner's is not stored",
        (
            "The owner chooses no lifetime (spec 2026-12-05 valuation tab, 5.4): the owner's"
            " override of an input that takes a period-tied override only is period-tied"
        ),
        "### 14.2 The inputs an override may change",
        (
            "which an agent sets with `moat_set`, its verdict with its reasons and evidence, or the"
            " owner on the company page,"
        ),
        (
            "An override, a drop, a recompute and a Save are refused with the price refresh's own"
            " sentence"
        ),
        "would otherwise land on the bridge's first line as the override's.",
        "An owner's NTM anchor cites no guidance record, so the guided year's test never drops it",
        (
            "an override an agent replaced or dropped, or the owner reset or replaced with a Save, is"
            " a made review of its own and never a reason"
        ),
        "an agent's NTM anchor needs such an item",
    ):
        assert words in reviews, words
    for gone in (
        "An agent changes the method's inputs only through overrides",
        "### 14.2 The inputs an agent may override",
        "A refused override is stored and applies nothing.",
        "An override, a drop and a recompute are refused",
        "on the bridge's first line as the agent's.",
    ):
        assert gone not in reviews, gone
    for words in (
        (
            "The override ranges bound an agent's overrides and the owner's, the evidence rule an"
            " agent's alone (14.3)"
        ),
        "A `shares.diluted` override, an agent's or the owner's, replaces it",
        "r is the hurdle rate in force, a company's own where it has one (4.1)",
        (
            "applied, or refused with the rule it breaks, an agent's stored either way and the"
            " owner's only when applied"
        ),
    ):
        assert words in text, words
    assert "The override ranges and the evidence rule bound an agent's overrides" not in text
    assert "and stored either way. The engine" not in text


def test_the_method_states_the_valuation_tab_and_its_steps() -> None:
    """Spec 2026-12-05 valuation tab, 5.7, 5.8 and 5.10: 14.6 says what the Valuation tab reads,
    that a trial writes nothing, that Save writes under the main ticker as an override's write
    does, and that the steps are the engine's own figures, rebuilt from the result's
    intermediates at its own rates, whose last step is the value a share, a Wide moat's spread
    and the return its rule read among them. The versions table's last row says so, and that two
    revalues of one copy of the store, the code before and after, over 1,599 tickers of 1,580
    companies, moved no snapshot's figure."""
    reviews = _section(14)
    held = " ".join(reviews[reviews.index("### 14.6") : reviews.index("### 14.7")].split())
    for words in (
        "The company page's Valuation tab (spec 2026-12-05 valuation tab, 5.7 and 5.8) reads",
        "a trial computes it with the owner's changes and writes nothing",
        "`engine.steps`",
        "whose last step equals the result's value a share",
        "(`wide_spread`, `wide_basis`; 4.7)",
        "under the company's main ticker as an override's write (section 10)",
    ):
        assert words in held, words
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    for words in (
        (
            "The company page's Valuation tab reads the calculation, tries the owner's changes"
            " without storing them and saves them"
        ),
        "whose last step is the value a share (14.6)",
        (
            "two revalues of one copy of the store, the code before and after, 1,599 tickers"
            " (1,580 companies) each: no snapshot's figure moved,"
        ),
    ):
        assert words in rows[-1], words


def test_the_method_states_the_steps_of_the_three_routes_on_revenue() -> None:
    """Spec 2026-12-07 valuation tab part 2, 5.1, 5.2 and 7: 14.6 says that a result of the
    revenue-growth, Decline or Start-up route carries its steps too, read from the result's
    intermediates (``engine.steps_revenue``): a valued result's last step is its value a share,
    a result refused for its value under either refusal keeps the steps to a figure at or below
    zero, a Start-up result's value of the business at the revenue needed equals what the price
    pays, which the record works out itself where the route leaves it uncomputed for a missing
    input of the ramp and the market cap is on file (``steps_revenue._price_pays``), and a result
    refused before its arithmetic carries none."""
    reviews = _section(14)
    held = " ".join(reviews[reviews.index("### 14.6") : reviews.index("### 14.7")].split())
    for words in (
        (
            "A result of the revenue-growth route, the Decline route or the Start-up route"
            " carries its steps too (spec 2026-12-07 valuation tab part 2, 5.1 and 5.2;"
            " `engine.steps_revenue`)"
        ),
        '"value not positive under the reinvestment charge"',
        '"value not positive in the run-off"',
        "the same steps to a figure at or below zero",
        "equal to what the price pays",
        (
            "equal to what the price pays, which the record works out as market cap + debt +"
            " minority interest − cash where the route gives no such figure for a missing input"
            " of the ramp and the market cap is on file."
        ),
        "A result refused before its arithmetic carries none.",
        "The steps move no figure.",
    ):
        assert words in held, words
    assert "a result of another route carries none" not in held


def test_the_method_states_how_an_override_ends() -> None:
    """The whole-branch review of the Valuation tab, Finding 2: 14.6 states once the ways an
    override ends, an agent's or the owner's: replaced by an agent's write or the owner's Save,
    dropped by an agent or by the owner's reset, or dropped by the system by 14.6's tests, a Save's
    stage change's among them (the final review's I-2); 14.1
    points to it, and dates the owner's period-tied override at the snapshot's trailing period
    end, else its data date (``web.valuation_api._store``); an owner's NTM anchor ends by
    every way but the guided year's."""
    reviews = " ".join(_section(14).split())
    for words in (
        (
            "the stock pay among them, so the owner's stock pay is never lasting, and its period is"
            " the trailing period end of the snapshot it is made on, else that snapshot's data"
            " date; the owner's override of every other input is lasting, the two NTM anchors"
            " included. Either ends as every override ends (14.6)."
        ),
        (
            "An applied override, an agent's or the owner's, ends in one of three ways: a new"
            " override on its input replaces it, an agent's write or the owner's Save, \"replaced"
            ' by override <n>" (14.1); a person drops it, an agent with its reason or the owner by'
            ' a reset in a Save, "reset by the owner"; or the system drops it, by the tests below:'
            " its route's and, in a Valuation tab's Save, its stage change's, the two rates', a"
            " period-tied override's newer period and changed reading, a lasting NTM anchor's"
            " guided year and a lasting `earnings.sbc`'s stock pay above zero."
        ),
        (
            "An owner's NTM anchor cites no guidance record, so the guided year's test never drops"
            " it: it stays until an agent's override or the owner's Save replaces it, an agent"
            " drops it or the owner resets it, or the route no longer reads it."
        ),
    ):
        assert words in reviews, words
    for gone in (
        "on the trailing period end of the snapshot it is made on, the stock pay among them",
        "until the owner resets it or an agent replaces it",
    ):
        assert gone not in reviews, gone


def test_the_valuation_tab_reads_fairband_s_figure_in_the_route_s_own_meaning() -> None:
    """The whole-branch review of the Valuation tab, Finding 3, and the build's ruling R5: 14.6
    says which figure the tab gives as Fairband's: a rate's the setting; an input the mechanical
    route reads in the meaning the route in force does, the reading on the mechanical result; one
    it does not read or reads in another meaning, the reading under the stage in force alone
    (``web.valuation._fairband``)."""
    reviews = _section(14)
    held = " ".join(reviews[reviews.index("### 14.6") : reviews.index("### 14.7")].split())
    assert (
        "Each answer names the inputs of the route in force, the stage and the two rates among"
        " them, each with Fairband's figure and the figure in force. Fairband's figure of a rate"
        " is the setting; of an input the mechanical route reads in the meaning the route in"
        " force does, the engine's reading on the mechanical result (14.4); and of one the"
        " mechanical route does not read, or reads in another meaning (a consensus step, the"
        " earnings growth on Mature Growth and the revenue growth on a revenue route), the"
        " engine's reading on the result under the stage in force alone, so a reset returns the"
        " row to a figure of the same quantity (spec 2026-12-05 valuation tab, 5.8 and the"
        " build's ruling R5)."
    ) in held
    assert "each with the engine's reading on the mechanical result (14.4), a rate's" not in held


def _strings_of(module: str) -> set[str]:
    """Every string constant the engine's module ``module`` computes with, an f-string's literal
    parts and adjacent literals joined as Python joins them; a docstring, or any other string
    that stands alone as a statement, is no phrase of the engine's and is left out."""
    source = resources.files("fairband.engine").joinpath(f"{module}.py").read_text("utf-8")
    tree = ast.parse(source)
    bare = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
    return {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in bare
    }


def test_the_engine_s_phrases_14_1_quotes_are_the_engine_s_own() -> None:
    """The whole-branch review of the Valuation tab, Finding 7: 14.1 quotes three of the engine's
    phrases that still name the agent under the owner's override, and each is the engine's own,
    read from the module that writes it: `heavy-capex`'s sentence under a `return.runway`
    override (``engine.route_steps``), `held_growth_cap`'s note (``engine.route_revenue_growth``)
    and a revenue step's source, a value of ``RevenueSource`` (``engine.route_mature_growth``)."""
    what = " ".join(_section(14).split())
    what = what[what.index("### 14.1") : what.index("### 14.2")]
    for quoted in (
        (
            "`heavy-capex`'s sentence under a `return.runway` override, \"the agent's override\""
            " (section 8)"
        ),
        "`held_growth_cap`'s note, \"the held rate is an agent's override\" (14.4)",
        "a revenue step's source in the `charge` entry, `agent` (4.8)",
    ):
        assert quoted in what, quoted
    for phrase, module in (
        ("the agent's override", "route_steps"),
        ("the held rate is an agent's override", "route_revenue_growth"),
    ):
        assert any(phrase in s for s in _strings_of(module)), (phrase, module)
    assert "agent" in _strings_of("route_mature_growth")
    assert "agent" in get_args(RevenueSource)


def test_a_report_cites_a_company_s_own_rate_by_its_bridge_line() -> None:
    """Spec 2026-12-05 valuation tab, 5.9, and the controller's ruling R8: 16.3's `unresolved
    reference` refuses the setting's figure of a rate the company's current review holds as its
    own, by any ref that resolves to it: the policy's, the snapshot's input, and a derivation
    with one of them among its operands, through nested derivations; before its ref is read,
    with the check's two sentences; the setting is cited as the bridge line's old value. The
    versions table's last row says it right before "No mechanical value moves."."""
    sixteen = _section(16)
    check = sixteen[sixteen.index("### 16.3") : sixteen.index("### 16.4")]
    unresolved = next(x for x in check.splitlines() if x.startswith("- `unresolved reference`:"))
    assert unresolved.endswith(
        " On a company that has its own hurdle rate or terminal growth, a line of"
        " `rate.required_return` or `rate.terminal_growth` in its current review's bridge (14.2),"
        " a cite of that rate's setting is `unresolved reference` before its ref is read:"
        " `policy:required_return` or `policy:terminal_growth`, the snapshot's input"
        " `required_return` or `terminal_growth`, or a `derived:` ref with one of them among its"
        f' operands, through nested derivations, "{OWN_HURDLE}" or "{OWN_GROWTH}", since the'
        " setting is not the rate the company is valued at (spec 2026-12-05 valuation tab, 5.9)."
        " The setting itself is cited as the line's old value, `review:<id>/bridge/<n>/old`."
    )
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    assert rows[-1].endswith(
        " A report's cite of the setting's hurdle rate or terminal growth, by the policy, the"
        " snapshot's input or a derivation of either, is refused on a company that has its own,"
        " and the report cites the review's bridge line (16.3). No mechanical value moves. |"
    )


def test_a_report_and_a_reading_need_a_review_no_refresh_read_again() -> None:
    """Spec 2026-11-23 held reviewed value, 5.8: section 16's check takes a ``review:`` cite of
    the review the company holds, or of a copy of it, and refuses one once a refresh that values
    read the review again; 14.8 refuses a sensitivity reading in the same state."""
    text = METHOD.read_text(encoding="utf-8")
    refusal = '"the review was made before the latest refresh: make it again"'
    cite = next(x for x in text.splitlines() if x.startswith("- `wrong snapshot`:"))
    for words in (
        "A `review:` cite must be of the review the company holds (14.6)",
        "the made review or a copy of it",
        refusal,
        "A price refresh does not count",
    ):
        assert words in cite, words
    readings = _section(14)
    reading = readings[readings.index("### 14.8") : readings.index("### 14.9")]
    assert refusal in reading and "under a held review that a refresh read again" in reading


def test_a_secondary_valuation_holds_its_row() -> None:
    """Spec 2026-11-23 held reviewed value, 5.9: section 15 says the newest secondary valuation
    made where the route refused fills its row until a newer one or a made review that values the
    company, how it expires, and that it has no reading and no Review again."""
    secondary = _section(15)
    for words in (
        "It holds the row (spec 2026-11-23 held reviewed value, 5.9)",
        "until an agent makes a newer one or a made review values the company",
        '"The route now values the company, at $X."',
        "It has no reading and no Review again",
        "fills no row",
    ):
        assert words in secondary, words


def test_the_method_states_no_expiry_rule() -> None:
    """Spec 2026-11-25 owner's inbox, 8 and 9: the expiry rule left, so the document states it
    nowhere; 14.6 says Fairband posts no item for an expired value, and the glossary's work item
    is posted by the owner or an agent, its states the five a stored row can hold."""
    text = METHOD.read_text(encoding="utf-8")
    assert "expiry rule" not in text
    assert "Fairband posts no work item for an expired value" in text
    assert "posted by the owner or an agent; pending, claimed, done, declined or dropped" in text


def test_the_page_s_line_and_the_research_tab_s_list() -> None:
    """Spec 2026-11-23 held reviewed value, 5.7: 14.6 says what the page adds for a value
    expired early, that Review again is its button, that the Research tab lists no reading and
    that a bridge's first line says the day of its mechanical value."""
    reviews = _section(14)
    held = reviews[reviews.index("### 14.6") : reviews.index("### 14.7")]
    for words in (
        "one line under the value's levels",
        "the page's Review again button",
        "The Research tab's reviews list no reading",
        '"Mechanical value of 8 Nov 2026"',
    ):
        assert words in held, words


def test_the_overview_says_a_reviewed_value_holds() -> None:
    """Spec 2026-11-23 held reviewed value, 5.11: the overview's part on what an agent can change
    says the reviewed value holds until the next review, and points at 14.6."""
    overview = " ".join((METHOD.parent / "method-overview.md").read_text(encoding="utf-8").split())
    assert (
        "A reviewed value holds until the next review: a refresh reads the review again and does "
        "not change it"
    ) in overview
    assert "reads Expired early, with its reasons" in overview
    assert "(method 4.9, 14, 14.1 to 14.6, 15)" in overview


def test_the_method_states_what_a_save_stands_on_and_what_its_stage_change_ends() -> None:
    """The final review of the Valuation tab, I-1 and I-2 (the build's ruling R19): 14.6 says a
    Save stands on the snapshot and the applied overrides the tab calculated on and is refused,
    "the data moved since the tab calculated", where either moved; and that a stage change in a
    Save ends an override the new route reads in another meaning, dropped by the system with its
    reason before the recompute, the trial leaving it out the same way, while a refresh, an
    agent's ``phase`` override and an unclassified row read no such test
    (``web.valuation.in_another_meaning``, ``web.valuation_api``)."""
    reviews = " ".join(_section(14).split())
    held = reviews[reviews.index("### 14.6") : reviews.index("### 14.7")]
    for words in (
        (
            "A Save stands on what the tab calculated on, the company's latest snapshot and its"
            " applied overrides, whose ids every answer of the tab carries and Save's body sends"
            " back: where the latest snapshot is another, a refresh having run since, or the"
            " applied overrides are others, an agent's write or drop or a Save from another tab"
            ' having landed since with no new snapshot, the Save is refused, "the data moved since'
            ' the tab calculated", before any write,'
        ),
        (
            "A stage change in a Valuation tab's Save, a `phase` the owner sets or resets that"
            " moves the row to another route, also ends each override left whose input the new"
            " route reads in another meaning than the route before did, its plain name on the two"
            " routes not the same"
        ),
        (
            "The system drops it before the Save's recompute, with its ledger row and the reason"
            ' "the <route> route reads the input in another meaning"'
        ),
        "the tab's trial leaves it out the same way",
        "An override the Save itself sets on that input is in the new meaning and stays.",
        (
            "A refresh, an agent's `phase` override and an unclassified row read no such test:"
            " there a step override stays across the change"
        ),
    ):
        assert words in held, words
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    assert (
        "is the fourth act that makes a review (14.6). A Save is refused where the snapshot or the"
        " applied overrides the tab calculated on have moved, and a stage change in a Save ends an"
        " override the new route reads in another meaning (14.6). The company page's Valuation tab"
    ) in rows[-1]


def test_the_overview_says_the_owner_changes_the_inputs_on_the_valuation_tab() -> None:
    """The whole-branch review of the Valuation tab, ruling (d), as the final review's M-1 words
    it: the overview's part on what an agent can change says the two rates are locked for an
    agent and the reported figures for both, and that the owner changes the same inputs and the
    moat class on the Valuation tab, with no reason or evidence, and sets a company's own hurdle
    rate and terminal growth there (method 4.9, 14.1, 14.2)."""
    overview = " ".join((METHOD.parent / "method-overview.md").read_text(encoding="utf-8").split())
    assert (
        "The hurdle rate and terminal growth are locked for an agent, and the reported figures are"
        " locked for both. On the company page's Valuation tab the owner can change the same inputs"
        " and the moat class, with no reason or evidence needed, and can also set a company's own"
        " hurdle rate and terminal growth there."
    ) in overview
    assert "The hurdle rate, terminal growth and reported figures are locked." not in overview
    assert "reported figures stay locked" not in overview


def test_the_rules_the_whole_branch_review_added() -> None:
    """The whole-branch review and the acceptance of the held reviewed value, 2026-11-23: the
    held review shows whatever snapshot its copy stands on; a failed reading still marks the
    review read again; the facts are stored in a savepoint; a report is refused whole on a
    review a refresh read again; and the Reviewed cell carries the mark."""
    text = METHOD.read_text(encoding="utf-8")
    reviews = _section(14)
    held = reviews[reviews.index("### 14.6") : reviews.index("### 14.7")]
    for words in (
        "whatever snapshot its newest copy stands on",
        "The refresh still stores that it read the review again, and the newer period it found",
        "each run in a savepoint of the snapshot's transaction",
        "The Reviewed cell of the screen's row carries Expired's glyph",
    ):
        assert words in held, words
    cite = next(x for x in text.splitlines() if x.startswith("- `wrong snapshot`:"))
    assert "is refused whole, 409, with the same sentence, cite or no cite" in cite


def test_a_held_value_s_state_and_its_sentences() -> None:
    """Spec 2026-11-23 held reviewed value, 5.3 and 5.7: 14.6 gives the three reasons with their
    sentences, says which stay and which can end, and what the row and the detail carry; 4.10
    says a reviewed row reads its held review's window and state."""
    reviews = _section(14)
    held = reviews[reviews.index("### 14.6") : reviews.index("### 14.7")]
    for words in (
        "expired early while one of three reasons holds",
        '"The company has reported a newer period (to 26 Dec 2026)."',
        (
            '"Override 36 (non-recurring gap) no longer applies: the input the override '
            'corrected changed."'
        ),
        '"Computed again on today\'s data, the review gives $229.25 (+204%)."',
        '"Computed again, the review gives no value: <the refusal>."',
        "it follows a changed band at once",
        "with the field `expiredEarly`",
        "What the price needs (4.11) is not served for a review whose copy took the plain move",
    ):
        assert words in held, words
    four = _section(4)
    levels = four[four.index("### 4.10") : four.index("### 4.11")]
    assert (
        "A row a review fills reads the window and the state of the review the company holds"
        in levels
    )
    assert "is expired early while a reason of 14.6 holds" in levels


def test_no_page_or_ref_calls_the_ratio_the_ordinary_shares_an_ads_stands_for() -> None:
    """Spec 2026-11-19 6.2: the counts cannot say which way a depositary's ratio runs, so 7.4's line
    under the drawer's head names no ratio, the Research tab's being the same line; 16.2 and 16.6
    give the ref's words; and 16.6's sentence on a refusal the agent cannot fix quotes the refusal
    as method 1.6 words it."""
    seven = _section(7)
    for words in (
        "the ADR ratio as a plain number",
        "and the Research tab the same line under its bar",
        '"Reports in TWD; an ADR: every per-share figure is per ADS; valued at TWD 32.96 per USD"',
        "the line names no ratio, with one on file or none",
        '("Reports in ARS; an ADR: every per-share figure is per ADS")',
        "the whole number found between FMP's stored share count and the quote's (4.2)",
    ):
        assert words in seven, words
    sixteen = _section(16)
    assert (
        "the ADR ratio, `adr_ratio`, the ratio between FMP's stored share count and the quote's"
    ) in sixteen
    assert (
        "the input `adr_ratio` \"the ratio between FMP's stored share count and the quote's\""
    ) in sixteen
    assert (
        "\"No secondary valuation: share basis unclear: the newest period's count 259.5 m against"
        " the quote's 194.9 m\""
    ) in sixteen
    for text in (seven, sixteen):
        for gone in ("ordinary shares per ADS", "one ADS is", "(the ADR ratio 10)"):
            assert gone not in text, gone


def test_the_one_time_item_comes_off_year_1_in_its_order() -> None:
    """Spec 2026-11-14 5: 5.2 states the order of the three subtractions and the form under a
    guided EPS, which does not read the one-time amount; 14.4 gives the input its bullet, and 11's
    row cites every section that states the rule."""
    five = _section(5)
    assert "    NTM EPS = raw − adjustment − one-time amount − cycle gap\n" in five
    assert "    NTM EPS = guided EPS − cycle gap\n" in five
    fourteen = _section(14)
    bullet = next(x for x in fourteen.splitlines() if x.startswith("- `earnings.ntm_nri`"))
    for words in (
        "the `ntm_eps` and `ntm_net_income` DATA entries stay on the consensus as found",
        "a bridge line of zero",
        "a cross-check does not read it",
    ):
        assert words in bullet, words
    row = next(x for x in _section(11).splitlines() if x.startswith("| 1.4, policy v16 |"))
    assert "(5.2, 5.12, 14.2 to 14.5)" in row
    # the reading of the NTM earnings adds the cycle gap back and not the item (the review of
    # Task 3): the item is moot under a guided EPS, so a grid on `earnings.ntm` marks the cell
    # in force
    assert (
        "the NTM EPS, the Mature Growth anchor as stored with any cycle gap added back and not the"
        " one-time item (`ntm_nri`), the figure an `earnings.ntm` override stands in for to give"
        " the same result, since a guided EPS stands in for the consensus with its items;"
    ) in fourteen
    assert "the one-time item it took off (`ntm_nri`" not in fourteen


def test_an_override_made_before_a_split_applies_on_the_new_basis() -> None:
    """Spec 2026-11-14 7, as amended at the build: 14.6 states the rule on the two snapshots' basis
    dates, the earlier of the price date and the data date of the snapshot that assembled the
    figures, its three residuals (the third, statements and splits fetched on different days, from
    the whole-branch review), what the row says and what stays; 14.4's JUDGMENT entry and 14.8's
    reading point to it; section 8 names the note, not counted, and where it stands among the
    review's flags; and 11's row states the basis date and cites every section that states the
    rule."""
    fourteen = _section(14)
    follows = fourteen[fourteen.index("### 14.6") : fourteen.index("### 14.7")]
    for words in (
        "divided by ρ, and one in shares (`shares.diluted`, `shares.committed`) multiplied by it",
        (
            "that the figures of the snapshot reviewed saw and the figures of the snapshot the"
            " override was made on did not"
        ),
        (
            "A snapshot's figures saw a split dated at or before its basis date: the earlier of the"
            " price date and the data date of the snapshot that assembled them, the snapshot"
            " itself, or, for a snapshot a price refresh made, the company's latest earlier"
            " snapshot that a full or scoped refresh or a revalue made, else the snapshot's own two"
            " dates."
        ),
        "a refresh on a split's day before the US close, whose quote is the day before's, has not",
        "Three cases escape the basis date",
        (
            "the statements can be read from an answer fetched on one day and the splits from an"
            " answer fetched on another, when a fetch stopped on a 429 after the statements and a"
            " full refresh inside the reuse window fetched again only the calls that failed"
            " (section 2), or when the vendor lists a split a day late, while the basis date reads"
            " the statements' data date, so it can say the figures saw a split they did not, or"
            " the reverse."
        ),
        "The stored override keeps the figure entered.",
        '"entered as $30.00 a share before the 2-for-1 split of 27 Jan 2027"',
        "`override-split-scaled`",
        "The drop tests read the figure the override corrected, never scaled",
    ):
        assert words in follows, words
    assert "after the data date of the snapshot the override was made on" not in follows
    assert "the reason as the note, and after a split the figure as entered (14.6)" in fourteen
    assert "each on that snapshot's share basis after a split as the review reads it (14.6)" in (
        fourteen
    )
    row = next(x for x in _section(8).splitlines() if x.startswith("| `override-split-scaled`"))
    assert row.startswith("| `override-split-scaled` | no |")
    assert '"Override scaled at a split"' in row
    assert "seeing the splits dated at or before its basis date" in row
    # a reprice re-reads a flag that can land after the note (the whole-branch review)
    assert (
        "at the recompute it comes after the review's other flags, `fx-stale` last; a price"
        " refresh keeps it with the review, and a flag the reprice re-reads,"
        " `long-runway-high-growth` or `below-net-cash` (section 10), can land after it"
    ) in row
    assert "last among the review's flags but `fx-stale`" not in row
    row = next(x for x in _section(11).splitlines() if x.startswith("| 1.4, policy v16 |"))
    assert (
        "a snapshot's figures seeing the splits dated at or before its basis date, the earlier of"
        " the price date and the data date of the snapshot that assembled them"
    ) in row
    assert "after the data date of the snapshot it was made on" not in row
    assert "carrying the note `override-split-scaled` (section 8, 14.4, 14.6, 14.8)" in row


def test_the_share_count_gap_reads_the_count_without_the_committed_shares() -> None:
    """Spec 2026-11-14 4 and the controller's ruling on Task 2: the note reads the diluted count
    without an agent's committed shares, which the market cap cannot hold yet."""
    row = next(line for line in _section(8).splitlines() if line.startswith("| `share-count-gap`"))
    assert (
        "it leaves out an agent's committed shares (`shares.committed`, 14.4), since the market "
        "cap holds no share not yet issued"
    ) in row


def test_every_value_a_share_divides_by_the_count_in_force() -> None:
    """Spec 2026-11-14 4 (Task 2's review, fix round 1): the sections that define a value a share
    divide by the count in force, the diluted count plus any committed shares, as the routes do;
    none divides by the diluted shares alone. (The stock pay a share of 5.2 stays on the diluted
    shares: the count the consensus is on.)"""
    text = METHOD.read_text(encoding="utf-8")
    for line in (
        (
            "The value a share is the total ÷ the count in force: the diluted share count (4.2), "
            "plus any committed shares (14.4)."
        ),
        "    value a share = equity ÷ the count in force\n",
        (
            "    going-concern value a share = (firm value − debt − minority interest + cash) ÷ the "
            "count in force\n"
        ),
        "    floor a share = (NCAV − minority interest) ÷ the count in force\n",
        (
            "    distress-sale value a share = max(0, distress proceeds − debt − minority interest)"
            " ÷ the count in force\n"
        ),
        "    cash floor = (cash − debt − minority interest) ÷ the count in force\n",
        (
            "| NCAV | Graham's net current asset value: total current assets less total "
            "liabilities; less the minority interest and over the count in force,"
        ),
        (
            "| Cash floor | A Start-up row's net cash a share, (cash − debt − minority interest) ÷ "
            "the count in force,"
        ),
    ):
        assert line in text, line
    for old in (
        "The value a share is the total ÷ the diluted share count.",
        "value a share = equity ÷ diluted shares",
        "+ cash) ÷ diluted shares",
        "(NCAV − minority interest) ÷ diluted shares",
        "debt − minority interest) ÷ diluted shares",
        "over the diluted shares",
    ):
        assert old not in text, old


def test_an_override_the_route_no_longer_reads_drops() -> None:
    """Spec 2026-11-14 8 (Task 6's review, fix round 1): 14.3's rule 3 says the route is checked
    again at every recompute, the route moving when a `phase` override is added, replaced or
    dropped, a first one included, or the classifier moves the phase; 14.6 states the drop, its
    reason, its place among the tests and the unclassified row; and 11's row cites both."""
    fourteen = _section(14)
    rules = fourteen[fourteen.index("### 14.3") : fourteen.index("### 14.4")]
    follows = fourteen[fourteen.index("### 14.6") : fourteen.index("### 14.7")]
    assert (
        "an applied override whose tag the row's route no longer reads, once a `phase` override is"
        " added, replaced or dropped or the classifier moves the phase, is dropped by the system,"
        ' "the <route> route does not read the input" (14.6)'
    ) in rules
    for words in (
        'the reason "the <route> route does not read the input"',
        (
            "The row's route is the route of its applied `phase` override, else of its mechanical"
            " phase."
        ),
        "the route's test runs before the other overrides' tests",
        (
            "So a phase that moves, at a refresh or when an agent adds, replaces or drops a"
            " `phase` override, takes with it each override only the old route read"
        ),
        (
            "An unclassified row, with no `phase` override and no mechanical phase, has no route"
            " and keeps every override"
        ),
    ):
        assert words in follows, words
    assert "when an agent drops or replaces a `phase` override" not in follows
    row = next(x for x in _section(11).splitlines() if x.startswith("| 1.4, policy v16 |"))
    assert "while an unclassified row keeps its overrides (14.3, 14.6)" in row


def test_a_guidance_record_holds_net_income_and_backs_the_ntm_eps() -> None:
    """Spec 2026-11-14 9, as changed on the review of Task 7: 14.2's row names a net income
    guidance over the count the company's EPS is per; 14.9 lists every metric the store takes,
    `net_income` a total stepped from the year before's net income line, and says the agent
    derives the NTM EPS from it over that count: the reported count on most rows, an applied
    `shares.diluted` that corrects the count of the same shares, the reported count where it adds
    an Up-C's units, never a count that holds committed shares; 14.3 quotes the anchor's refusal
    as the engine words it and says the check reads the record, not the figure; 14.6's drop reads
    either record; 16.2 reads its figures as totals; and 11's row cites every section that states
    the rule."""
    fourteen = _section(14)
    inputs = fourteen[fourteen.index("### 14.2") : fourteen.index("### 14.3")]
    rules = fourteen[fourteen.index("### 14.3") : fourteen.index("### 14.4")]
    follows = fourteen[fourteen.index("### 14.6") : fourteen.index("### 14.7")]
    guidance = fourteen[fourteen.index("### 14.9") :]
    assert (
        "from a clear full-year EPS guidance, or a net income one over the count the company's EPS"
        " is per (14.9)"
    ) in inputs
    assert f"the metric, one of {', '.join(f'`{m}`' for m in METRICS[:-1])} and" in guidance
    assert f'"metric is one of {", ".join(METRICS[:-1])} or {METRICS[-1]}"' in guidance
    for words in (
        "`net_income` a total in the reporting currency",
        "for a fiscal-year `revenue`, `eps` or `net_income` record on the `gaap` basis the step",
        "`fact:<symbol>/net_income/<year>`",
        "A company that guides net income alone backs it with that record",
        (
            "the record's midpoint over the count the company's EPS is per, the count the"
            " shareholders' net income is shared among. On most rows that is the reported diluted"
            " count, `snapshot:<id>/inputs/shares_diluted`."
        ),
        (
            "Where an applied `shares.diluted` corrects the count of the same shares (the vendor's"
            " figure was wrong or stale, or it left out a class of common stock that shares the"
            " earnings), it is that figure, cited through its bridge line."
        ),
        (
            "Where an applied `shares.diluted` adds the units of an Up-C, whose share of the"
            " earnings is a minority's (14.4), it is the reported count, since the EPS is a"
            " Class A share's. It never holds committed shares."
        ),
    ):
        assert words in guidance, words
    assert "the count the consensus is on" not in guidance
    assert f'"{anchor_misfit("earnings.ntm")}"' in rules
    assert "`eps` or `net_income` for `earnings.ntm` and `revenue` for `revenue.ntm`" in rules
    assert "The check reads the record, not the override's figure against it" in rules
    assert "an `eps` or a `net_income` record for `earnings.ntm`" in follows
    assert "currency for revenue, net income, free cash flow and capex" in _section(16)
    row = next(x for x in _section(11).splitlines() if x.startswith("| 1.4, policy v16 |"))
    assert (
        "the agent dividing a net income's midpoint by the count the company's EPS is per, the"
        " guided-year drop reading either (14.2, 14.3, 14.6, 14.9, 16.2)"
    ) in row


def test_a_finding_and_a_guidance_record_name_their_currency() -> None:
    """Spec 2026-11-15 9.1, 9.2: 16.2 says a finding and a guidance record may name the currency
    of a money figure, with the form's and the figure's refusals, none meaning the reporting
    currency, and that every read answers it; 14.9 lists the currency among the record's fields
    and its refusals, and says a record in another currency than its actual takes no step."""
    fourteen = _section(14)
    guidance = fourteen[fourteen.index("### 14.9") :]
    for words in (
        "its currency, where it names one (16.2)",
        '"a guidance record needs its source", then a currency\'s two (16.2)',
        (
            "Nor is there a step on a record whose stored currency (16.2) is not that actual's, the"
            " currency of that year's statement (a year whose statement names none takes the year"
            " before's, and the oldest years with none the first currency named after them), since"
            " its midpoint over an actual in another currency is no growth (spec 2026-11-15 9.2); a"
            " record that names no currency steps as before."
        ),
    ):
        assert words in guidance, words
    sixteen = _section(16)
    references = sixteen[sixteen.index("### 16.2") : sixteen.index("### 16.3")]
    for words in (
        (
            "A finding and a guidance record may name the currency the company states a money"
            " figure in (spec 2026-11-15 9.1): a finding of unit currency or per-share, a guidance"
            " record of `revenue`, `net_income`, `free_cash_flow`, `capex` or `eps`."
        ),
        (
            'The code is three capital letters, checked for its form and not against a list, "a'
            ' currency is three capital letters, not <what was written>", and goes with a money'
            ' figure alone, "a currency goes with a money figure"; it is stored as given, also'
            " when it is the reporting currency."
        ),
        (
            "A record that names none is in the reporting currency, as every record before it:"
            " the currency of the company's latest snapshot as its money reads, USD where the"
            " company has no snapshot; in a report's Appendix A, the currency of the report's own"
            " snapshot (16.6)."
        ),
        (
            "Every read of a finding or a guidance record (`findings`, `guidance`, the research"
            " read `GET /api/companies/{symbol}/research`, and for a guidance record a report's"
            " Appendix A) answers `currency`: the stored code, else the reporting currency; none"
            " for a figure that is not money."
        ),
        (
            "The Research tab's Appendix A writes a guidance record's money figure in that"
            ' currency, `$` for USD and the code before the number otherwise ("SEK 2,100,000,000")'
            " (16.6; spec 2026-11-15 9.5), and its Records view a guidance record's and a"
            " finding's alike (spec 2026-11-17 research tab, 7.10); an agent reads the findings"
            " through `findings`."
        ),
    ):
        assert words in references, words


def test_appendix_a_writes_each_guidance_record_in_its_currency() -> None:
    """Spec 2026-11-15 9.5: 16.6 states that Appendix A's guidance on file carries each record's
    currency, the report's own snapshot's for one that names none, which the page writes with each
    figure and the export's table in a Currency column after the midpoint, its numbers bare, the
    cell empty for a percent."""
    sixteen = _section(16)
    export = sixteen[sixteen.index("### 16.6") : sixteen.index("### 16.7")]
    assert (
        "the guidance on file, the company's guidance records written by the report's time, newest"
        " first, each with its metric, period, low, high, midpoint, the currency of its money"
        " (16.2: the stored code, else the reporting currency of the report's own snapshot; none"
        " for a percent), basis and call's date, current or superseded as of the report, and the"
        " overrides inside the review that cite it; the page writes each money figure in its"
        ' record\'s currency, `$` for USD and the code before the number otherwise ("SEK 42.00"),'
        " and the export's table keeps its figures bare, as before, and names the currency in a"
        ' column of its own after the midpoint, "Currency", the code for a money metric and empty'
        " for a percent (spec 2026-11-15 9.5);"
    ) in export


def test_a_sensitivity_marks_a_revenue_step_at_the_growth_the_charge_read() -> None:
    """14.8: a revenue step with no applied override is marked at the growth the charge read for
    its year, while the engine's reading of 14.4 stays the step found."""
    fourteen = _section(14)
    reading = fourteen[fourteen.index("### 14.8") : fourteen.index("### 14.9")]
    for words in (
        (
            "with no applied override is marked at the growth the Mature Growth charge read for its"
            " year, h_2 or h_3 of `charge.growth_by_year` (4.8)"
        ),
        (
            "else the earnings step as resolved, since an override at that figure gives the result"
            " in force"
        ),
        "the engine's reading of 14.4 stays the step found",
    ):
        assert words in reading, words


def test_section_15_names_the_bounds_and_the_two_versions() -> None:
    section = _section(15)
    bounds = ("secondary_parts_max", "secondary_years_min", "secondary_years_max")
    for name in (*bounds, "secondary_driver_ranges"):
        assert f"`{name}`" in section, name
    assert f"`{SECONDARY_METHOD}`" in section
    assert "`fairband-secondary/1`" in section  # a plan 1 record reads as it was
    for name in load_policy().secondary_driver_ranges:
        assert f'"{name} is ' in section, name  # each driver's refusal sentence
    # spec 2026-11-13 3: no minority interest in the secondary valuation; the debt carries one
    assert "The secondary valuation subtracts no minority interest" in section
    # the count is the snapshot's, so an agent's two share inputs do not reach it (the
    # whole-branch review of spec 2026-11-14)
    assert (
        "So the secondary valuation divides by the snapshot's reported diluted count, and neither"
        " an agent's `shares.diluted` nor its `shares.committed` (14.2) reaches it."
    ) in section


def test_the_tables_carry_their_columns_past_the_last_fiscal_year() -> None:
    """Spec 2026-11-15 6.1 to 6.3 and 6.5: 16.5 states the columns, the three tables' trailing
    cells and the growth table's estimate cells; 16.2 the periods of a ``table:`` ref, their
    words, and the check reading ``2026E`` as the year."""
    sixteen = _section(16)
    tables = sixteen[sixteen.index("### 16.5") : sixteen.index("### 16.6")]
    for words in (
        (
            "computed by the server from the stored statements, the engine's readings and the"
            " stored consensus"
        ),
        "A cell that is one stored line cites it as `fact:`, a consensus figure as `estimate:`",
        (
            "A table carries its columns, and each row one cell under each column, in order, the"
            " cell's period the column's"
        ),
        "the `/financial-tables` read serves each table with its `columns`",
        (
            'the trailing twelve months, its period `ttm` and its label "12 months to" and the'
            ' trailing period\'s end as the references write a day ("12 months to 30 Sep 2026")'
        ),
        (
            "an estimate, its period the consensus year and `E` (`2026E`) and its label the year"
            ' and "estimate" ("2026 estimate")'
        ),
        (
            "Three tables, growth, cash flow and capital allocation, gain one trailing column after"
            " the fiscal years"
        ),
        (
            "It stands when the trailing figures (4.2) are on file, are sums of stored periods and"
            " not the last fiscal year standing in, and end after the newest fiscal year's period"
            " end; otherwise the table has no trailing column."
        ),
        "each citing `fact:<symbol>/<line>/ttm`",
        "each citing itself, `table:<symbol>/<table>/<row>/ttm`",
        (
            "the sum of the stored periods (16.9) a year earlier: as many as the trailing figures"
            " sum, each ending 80 to 100 days after the one before (170 to 195 for half-years,"
            " 4.2), and the trailing figures' first likewise after the last of them;"
        ),
        (
            'where those are not all stored it holds no figure, noted "fewer than two years of'
            ' periods on file"'
        ),
        'The gross margin holds none, noted "not measured over the trailing twelve months"',
        (
            'The share count change holds none under the same note, and acquisitions none, "not on'
            ' file"'
        ),
        "Returns, solvency and quality keep their fiscal columns alone",
        "The growth table alone gains estimate columns, after the trailing column",
        (
            "the consensus fiscal years after the newest fiscal year on file that hold a revenue or"
            " an EPS, in order, three at most, each read as its `estimate:` ref reads it (16.2)"
        ),
        "citing `estimate:<symbol>/<year>/revenue` and `estimate:<symbol>/<year>/eps`",
        (
            "the newest fiscal year's reported revenue for the year after it and the year before's"
            " consensus revenue for a later one"
        ),
        "cites itself, `table:<symbol>/growth/revenue_growth/<year>E`",
        (
            "Every estimate cell of the EPS is noted \"on the analysts' own basis, which can leave"
            " out items the reported EPS includes\": the analysts' EPS often leaves out stock pay"
            " or other items the reported diluted EPS includes. The revenue's estimate cells carry"
            " no note: the revenue consensus is on the reported basis."
        ),
        'The gross, operating and net margins hold none, noted "no estimate for this line"',
        (
            "A consensus year already reported, or one with neither a revenue nor an EPS, gives no"
            " column, and no other table gains one"
        ),
    ):
        assert words in tables, words
    references = sixteen[sixteen.index("### 16.2") : sixteen.index("### 16.3")]
    for words in (
        (
            "| `table:<symbol>/<table>/<row>/<period>` | a cell of the financial tables (16.5) by"
            " its column's period: a fiscal year (`2025`), `ttm` for the trailing twelve months,"
            " or a consensus year and `E` for an estimate (`2026E`)"
        ),
        '"the growth table, revenue growth, the trailing twelve months"',
        '"the growth table, revenue growth, fiscal 2026, the analysts\' estimate"',
        "so a cite of an estimate column no longer on file reads the same",
        "The check reads `2026E`, and `FY2026E`, as the year, `2026`",
        (
            "a cite of an estimate cell may give either, on the `estimate:` ref and on a `table:`"
            " ref alike, and no cite is refused for the letter"
        ),
    ):
        assert words in references, words


def test_the_quarters_table_stands_beside_the_six() -> None:
    """Spec 2026-11-15 6.4 and 6.5: 16.5 states the quarters table, its columns, its rows and
    their refs, the margin's empty cells, the table with no column and a half-year filer's; 16.2
    the quarter period of a ``table:`` ref and its words."""
    sixteen = _section(16)
    tables = sixteen[sixteen.index("### 16.5") : sixteen.index("### 16.6")]
    for words in (
        (
            "The quarters table of the report's section 5 stands beside the six, not among them"
            " (spec 2026-11-15 6.4): the newest eight stored periods in the reporting currency"
            " (16.9), oldest first"
        ),
        (
            "each a column of its own kind, a quarter, its period the stored period's label"
            ' (`2026-Q3`) and its label the fiscal period and the fiscal year ("Q3 2026")'
        ),
        (
            "Its rows are the revenue and the EPS, each the stored period's line, citing"
            " `fact:<symbol>/revenue/<period>` and `fact:<symbol>/eps_diluted/<period>`"
        ),
        (
            "the operating margin, the period's operating income over its revenue, citing itself,"
            " `table:<symbol>/quarters/operating_margin/<period>`"
        ),
        (
            "the margin holds no figure where either line is missing or the revenue is at or"
            " below zero"
        ),
        "A company with no stored period has the table with no column.",
        "A half-yearly reporter's columns are its half-years, under the store's own period names",
        (
            "The `/financial-tables` read serves the table beside the six, under `quarters`, and"
            " the six alone under `tables`."
        ),
    ):
        assert words in tables, words
    references = sixteen[sixteen.index("### 16.2") : sixteen.index("### 16.3")]
    for words in (
        (
            "or a consensus year and `E` for an estimate (`2026E`); on the quarters table, a stored"
            " period's label (`2026-Q3`); a period the table has no column for is `unresolved"
            " reference`"
        ),
        "a year, `ttm`, a year and `E` (`2026E`) or a stored period's label (`2026-Q3`)",
        '"the quarters table, operating margin, Q3 of fiscal 2026"',
    ):
        assert words in references, words


def test_the_export_lists_its_references_last_and_carries_the_columns() -> None:
    """Spec 2026-11-15 6.5 and 9: 16.6 states the export's order, the references after Appendix
    B; the chart tables' columns under their labels and the "Period" corner; section 5's quarters
    table; and the statistics rows named as the year-end table's columns."""
    sixteen = _section(16)
    export = sixteen[sixteen.index("### 16.6") : sixteen.index("### 16.7")]
    for words in (
        (
            "so no ref appears in the text; then Appendix A as tables and Appendix B as a list;"
            ' and last, under "References", a line `[^n]: <ref> — <source>` for each ref'
        ),
        "GitHub-flavoured Markdown renders footnote definitions at the end of the document",
        "The page keeps its order, the references after the last section.",
        (
            "A financial table's twin has a column for each of the table's columns (16.5), under"
            ' its label ("2025", "12 months to 30 Sep 2026", "2026 estimate", "Q3 2026"), and its'
            ' header\'s first cell reads "Fiscal year" where every column is a fiscal year and'
            ' "Period" where one is not'
        ),
        (
            "over the last five fiscal years, then on growth, cash flow and capital allocation the"
            " trailing twelve months and on growth the estimate years"
        ),
        (
            'in The last earnings call one table, "By quarter", before its text: the quarters'
            " table of 16.5, its rows the revenue, the operating margin and the EPS, under"
            ' "Period", with no rows where no period is stored, a valuation review\'s as a full'
            " report's"
        ),
        (
            "each row named as the year-end table's column and the page's chart, \"Trailing P/E\""
            ' and "Forward P/E"'
        ),
    ):
        assert words in export, words
    assert 'after the last section, under "References"' not in export


def test_the_page_draws_the_bars_past_the_fiscal_year_and_by_quarter() -> None:
    """Spec 2026-11-15 6.5 and 6.6: 16.6 states that the page reads the quarters table beside the
    six and draws section 5's three charts by quarter, the trailing and the estimate bars and the
    line under a chart that has one, which names the EPS estimates' basis where their cells carry
    it, as the export's line under the growth table does (the whole-branch review's I2); that the
    axis prints as many ticks as its plot's width holds, one to 70px for the bars, 64px for the
    price against the band and 56px for the ROIC chart, seven at most and two at least, the P/E
    charts keeping their own count (the Research tab's design, 7.9), none within a stride of the
    last bar's or of the trailing twelve months', which print always, as the first's does (its
    I3); that a chart table's cell is empty where the table holds no figure,
    which a trailing or an estimate cell may not measure; and that a chart table with no rows
    reads "No data on file." in the export, as on the page (its M8)."""
    sixteen = _section(16)
    export = sixteen[sixteen.index("### 16.6") : sixteen.index("### 16.7")]
    for words in (
        "a day as the references write it, and an empty cell where the table holds no figure.",
        (
            "the page reads the series itself: the six tables and the quarters table beside them,"
            " the readings the sections cite"
        ),
        (
            "in Financial performance and health each chart by its row's name, buybacks and"
            " dividends one measure, their sum, and a group no paragraph names a block of its own"
            ' under its table\'s title ("Growth and profitability"), a group a paragraph names'
            " under none, since the paragraph's lead word names it"
        ),
        (
            "in The last earnings call three charts by quarter in the section's first row, under"
            ' the export\'s title for them, "By quarter", the revenue, the operating margin and the'
            " EPS, each by its row's name, each bar's tick its quarter and the last two digits of"
            ' its year ("Q3 26"), and where no period is stored the three with "No data on'
            ' file.";'
        ),
        (
            "A bar chart draws a bar for each column of its table that holds a figure, the"
            " tooltip naming each by the column's label"
        ),
        (
            "and its axis prints as many ticks as its plot's width holds, one to 70 px of plot,"
            " seven at most and two at least (spec 2026-11-17 research tab, 7.9; the price against"
            " the band's axis holds one to 64 px and the ROIC chart's one to 56 px, and the P/E"
            " charts keep their own count), every k-th where the bars outnumber them, k the bars"
            " over the ticks held rounded up, none within a stride of the last bar's or of the"
            " trailing twelve months', which print always, as the first's does (on a chart about"
            " 550 px wide, as the report page drew them, six bars print every tick, eight quarters"
            " the first, third, fifth and eighth, and nine bars ending in the trailing twelve"
            " months' and three estimates the first, third, sixth and ninth; at 320 px six bars"
            " ending in the trailing twelve months' print the first, third and sixth, and at"
            " 334 px eight quarters the first, fourth and eighth):"
        ),
        (
            "the fiscal years', each ticked by its year, then the trailing twelve months' filled"
            ' in grey and ticked "to date", then the estimates\' as outlines, each ticked by its'
            ' period ("2026E"), the value printed over the last bar that is not an estimate'
        ),
        (
            '"Grey: the 12 months to 30 Sep 2026. Outlined: analysts\' estimates.", the first'
            " sentence alone without an outlined bar and the second alone without a grey one,"
            " the second followed by the drawn estimates' note, after a comma, where their cells"
            " carry one, the EPS's: \"Outlined: analysts' estimates, on the analysts' own basis,"
            ' which can leave out items the reported EPS includes."'
        ),
        (
            "Under the growth table's twin, where an estimate cell of its EPS holds a figure, the"
            " export prints one plain line after the rows, \"EPS estimates are on the analysts'"
            ' own basis, which can leave out items the reported EPS includes."; no other twin'
            " has a line."
        ),
        (
            'A twin with no rows reads "No data on file." in the export, as its chart does on the'
            " page."
        ),
        "The annual charts never hold a quarter.",
    ):
        assert words in export, words
    assert "an empty cell where none is on file" not in export
    assert "a bar marked by its quarter" not in export and 'marked "to date"' not in export
    assert "the first's, the last's and the trailing twelve months' always" not in export


def test_the_lines_above_the_sections_and_appendix_a_s_dates_are_in_the_reader_s_words() -> None:
    """Spec 2026-11-15 7: 16.6 states the export's two opening lines and its line on a reused full
    report in the reader's words, the Research tab's bar and value card by the same rule (spec
    2026-11-17 research tab, 7.2 and 7.5), Appendix A's dates in words and its sentence for no
    secondary valuation without "the route"; and, since
    those lines name no record, the Snapshot part that opens Appendix A on the page and in the
    export alike, which names the snapshot the report rests on (the whole-branch review's I1)."""
    sixteen = _section(16)
    export = sixteen[sixteen.index("### 16.6") : sixteen.index("### 16.7")]
    for words in (
        (
            "Appendix A: the snapshot the report rests on, with the reporting currency its money"
            " figures are in (section 7; USD for a row with no rate), in one line that opens it,"
            " the page's and the export's alike but for the export's thousands separator from"
            ' $1,000 up ("$1,507.85" where the page writes "$1507.85"): its id, its data date, its'
            " price date, the end"
            " of its window, its price and its value a share, and last, on a company in another"
            ' currency, the currency ("Snapshot 412 · data 4 Nov 2026 · priced 4 Nov 2026 · valid'
            ' until 27 Jan 2027 · price $150.00 · value $128.00 · in SEK"), a dash for a date or a'
            " figure the snapshot has none of, and a refused snapshot's refusal after the line;"
        ),
        (
            "The Markdown export opens with a line naming the company, the mode, the date, the"
            ' actor and the revision ("GOOG · full report · 9 Nov 2026 · claude-opus-5-5 ·'
            ' revision 1"), then a line naming the stance and what the report rests on'
        ),
        (
            '"On the data of" and the snapshot\'s data date, then "priced that day" where the'
            ' price date is the same day, "priced" and the price date where it is another and'
            ' nothing where the snapshot has none, then "valid until" and the date'
        ),
        '("Stance: hold. On the data of 4 Nov 2026, priced that day, valid until 27 Jan 2027.")',
        (
            "a valuation review's next line names the full report it reuses by its date, \"Reuses"
            ' the full report of 3 Nov 2026." ("Reuses an earlier full report." where that'
            " report's record is not on file, so a stored report always renders), or says \"No"
            ' full report to reuse."'
        ),
        (
            "The company page's Research tab says the same in the same words, in two places"
            " (spec 2026-11-17 research tab, 7.2 and 7.5): the bar's line names the stance, the"
            ' mode, the revision, the date and the writer, then "valid until" and the date and,'
            ' for a valuation review, "reuses the full report of" and that report\'s date, the'
            " last left out where the reused report's record is not on file, where the export"
            ' writes "Reuses an earlier full report."; and the head of the report\'s value card'
            ' reads "on the data of 4 Nov 2026, priced that day", or "priced" and the price date'
            " where it is another. Neither names a record: the snapshot's and the review's ids"
            " are in Appendix A."
        ),
        (
            "The export writes Appendix A's dates in words, as the references write a day: the"
            ' Snapshot line\'s, the Inputs table\'s "As of" and the guidance\'s "Call". A date'
            " input's note, the next earnings date, is in words too."
        ),
        (
            '"No secondary valuation: Fairband\'s own valuation gives the company a value" where'
            ' the snapshot has a value, "No secondary valuation: the review gives the company a'
            ' value" where the report\'s review has one, or "No secondary valuation: " followed'
            " by the snapshot's refusal in its own words"
        ),
        '"No secondary valuation: no diluted share count"',
    ):
        assert words in export, words
    for gone in (
        "then the stance and the snapshot with its price date",
        "no secondary valuation: the route values the company",
        "no secondary valuation: the review values the company",
        "Reuses full report",
    ):
        assert gone not in export, gone


def test_appendix_a_shows_an_override_scaled_at_a_split_with_both_figures() -> None:
    """Spec 2026-11-15 8: 16.6 states that Appendix A shows an override the review applied at a
    split with the review's pair in force, both on the new basis, and the words of the scaling, the
    export after the new figure in brackets and the page under the record, read from the stored
    review, a step that refused included; one with no bridge line or in a review written before
    the scaling, its stored pair (the Task 7 review's ruling). 14.6's sentence on the note points
    to it."""
    sixteen = _section(16)
    export = sixteen[sixteen.index("### 16.6") : sixteen.index("### 16.7")]
    for words in (
        (
            "the overrides inside the review with their reasons and evidence, each with its old"
            " and new figures as stored, but one the review applied at a figure other than the one"
            " entered, because a split fell between (14.6), with the review's pair in force, its"
            " bridge line's old and new, both on the new share basis, and the words the scaling"
            " added to its JUDGMENT entry's note, \"entered as $30.00 a share before the 2-for-1"
            ' split of 27 Jan 2027"'
        ),
        "a reading of $60 cut to $30 before a 2-for-1 split shows $30.00 and $15.00 with the words",
        "never $60.00 and $15.00",
        "the export writing the words after the new figure in brackets and the page under the record",
        (
            "both read from the stored review, never from the splits on file when the report is"
            " read; a step that refused was applied at the figure in force and met its refusal"
            " there, so its override shows the pair in force and the words too, while an override"
            " with no bridge line, in the empty bridge of a failed fetch, valuation or review, or"
            " one in a review written before the scaling existed, shows its figures as stored"
            " (spec 2026-11-15 8)"
        ),
    ):
        assert words in export, words
    assert "an override whose step refused, or one in a review written before" not in export
    fourteen = _section(14)
    follows = fourteen[fourteen.index("### 14.6") : fourteen.index("### 14.7")]
    assert (
        "A report's Appendix A shows such an override with the review's pair in force and these"
        " words (16.6)."
    ) in follows


def test_the_belief_is_the_rate_the_path_fades_to_over_the_fade_years() -> None:
    """The reviews of the report reader's plan (Task 10): 5.4 says what the belief is in 5.5's
    terms, the rate the path fades down to and then holds, not "the growth for years 4 to N, before
    the fade"; 5.5 writes the fade over F = `fade_years`, the setting the engine reads (4.1, 4.8),
    with the defaults' worked sentence; the glossary's Belief and Fade and the sources' row say the
    same. The formula is the engine's (`mature_growth._fade`), here on a fade of three years."""
    five = _section(5)
    four = five.split("### 5.4 The belief\n\n", 1)[1].split("\n\n", 1)[0]
    assert four.startswith(
        "The growth rate the earnings path settles at after the consensus years (5.5): where the"
        " year-3 growth is higher, years 4 to 3 + F fade down to it, F the fade years"
        " (`fade_years`), and every later year to the runway's end N grows at it. It is the"
        " Base Rate Book median ten-year net-income growth for the company's sales class"
        " plus 2 points."
    ), four
    path = five.split("### 5.5 The growth path\n\n", 1)[1].split("\n### ", 1)[0]
    for words in (
        (
            "With belief b, year-3 growth g_3 and F = `fade_years` (5 at the defaults; 4.1): if"
            " g_3 > b, years 4 to 3 + F fade in F equal steps,"
        ),
        "g_t = b + (g_3 − b) × (3 + F − t) ÷ F, for t = 4 … 3 + F,",
        (
            "so g_{3+F} = b, and years 4 + F to N grow at b. At the defaults years 4 to 8 fade and"
            " g_8 = b."
        ),
        (
            "If g_3 ≤ b, years 4 to N grow at b. The runway cuts the path. At the defaults, with"
            " N = 5 the path ends at g_5 mid-fade."
        ),
    ):
        assert words in path, words
    assert load_policy().fade_years == 5
    g3, belief, years = 0.20, 0.05, 3
    formula = tuple(belief + (g3 - belief) * (3 + years - t) / years for t in range(4, 4 + years))
    assert _fade(g3, belief, years) == pytest.approx(formula)
    glossary = _section(13)
    for row in (
        (
            "| Belief | The growth rate the value assumes after the analysts' forecast years: where"
            " year 3's growth is higher, growth eases down to it over the fade, then holds at it"
            " as far as the runway reaches; the base-rate median plus 2 points |"
        ),
        (
            "| Fade | The equal steps from the year-3 consensus growth down to the belief, one a"
            " year over the fade years, a setting, five at the defaults |"
        ),
    ):
        assert row in glossary, row
    assert "| The fade in equal steps, five at the defaults |" in _section(12)
    text = METHOD.read_text(encoding="utf-8")
    for old in ("years 4 to 8 fade in five equal steps", "The growth for years 4 to N, before"):
        assert old not in text, old


def test_section_16_names_the_six_failures() -> None:
    section = _section(16)
    for failure in FAILURES:
        assert f"`{failure}`" in section, failure
    for form in ("snapshot", "review", "secondary", "fact", "table", "estimate", "close", "peer"):
        assert f"`{form}:" in section, form
    for form in ("finding", "guidance", "derived", "sensitivity", "response", "policy"):
        assert f"`{form}:" in section, form
    assert "`stance_words`" in section


def test_a_fixed_number_is_an_operand_of_derive_alone() -> None:
    """Spec 2026-11-15 7.1 to 7.4: 16.2 names the operand form `number:`, an operand of `derive`
    alone, and a derivation resting on every snapshot of its operands; 16.3 the number cite's
    refusal and the snapshot test of every operand; 16.4 the list, the two refusals, the unit
    table, the references' words and growth from a base at or below zero."""
    sixteen = _section(16)
    references = sixteen[sixteen.index("### 16.2") : sixteen.index("### 16.3")]
    for words in (
        (
            "a `derived:` ref on every snapshot its operands rest on, through nested derivations"
            " (spec 2026-11-15 7.4)"
        ),
        (
            "`number:<n>` is no reference a report cites: it is an operand of `derive` alone"
            " (16.4), a fixed number of the server's list written in digits alone, with no unit,"
            " resting on no snapshot (spec 2026-11-15 7.3)"
        ),
    ):
        assert words in references, words
    check = sixteen[sixteen.index("### 16.3") : sixteen.index("### 16.4")]
    for words in (
        (
            "A `number:` cite names nothing, a fixed number being an operand of `derive` alone"
            ' (16.4); the detail says so, "number:100 is an operand of derive: cite the'
            ' derivation".'
        ),
        (
            "A `derived:` cite is tested on every snapshot its operands rest on, through nested"
            " derivations (spec 2026-11-15 7.4), so a derivation whose second operand, or an"
            " operand of an operand, rests on an older snapshot fails"
        ),
        # the check reads the snapshots in order and names the first that is not the latest
        "the detail names, of the snapshots that fail, the one with the lowest id.",
    ):
        assert words in check, words
    assert "the detail names, of those snapshots, the one with the lowest id" not in check
    derivations = sixteen[sixteen.index("### 16.4") : sixteen.index("### 16.5")]
    for words in (
        (
            "A division by zero, a growth or a cagr from a base at or below zero, a cagr over a"
            " negative ratio and a result that is not finite have no value."
        ),
        "a derivation stored before the rule keeps its value",
        "it rests on every snapshot its operands rest on, through nested derivations",
        (
            "the whole numbers 0 to 12, then 52, 100, 365, 1000 and each further power of ten up"
            " to 1,000,000,000,000"
        ),
        (
            '"a fixed number is one of 0 to 12, 52, 100, 365 or a power of ten up to'
            ' 1,000,000,000,000, not <what was written>"'
        ),
        'two numbers in one derivation, "a derivation needs a stored figure"',
        "| `sum`, `difference`, `product` with a number | the stored figure's unit |",
        "| `ratio` of a figure over a number | the figure's unit |",
        "| `ratio` of a number over a figure | none |",
        "| `growth`, `cagr` | percent, as ever |",
        (
            'writes the number without its prefix, with separators: "derivation 1602: the'
            ' product of filing:95122/… and 1,000,000"'
        ),
        # the controller's ruling 1 on Task 1: 100 serves the PEG, a ratio with no unit; a
        # percent times 100 keeps its unit, so it is never points
        (
            "They serve a complement (1), a change of sign (0), an average or an annual rate (2 to"
            " 12, 52, 365), the PEG (100: the ratio of a P/E to a growth rate, a fraction, has no"
            " unit and is a hundred times the PEG, so its ratio to 100 is the PEG; a percent times"
            " 100 stays a percent, so it is never cited as points) and a unit scale (a power of"
            " ten)."
        ),
    ):
        assert words in derivations, words
    assert "a percent as points (100)" not in derivations
    assert FIXED_NUMBERS in derivations
    assert NEEDS_A_FIGURE in derivations


def test_a_derivation_with_a_number_depends_on_a_stored_figure() -> None:
    """The whole-branch review's C1 (the controller's rulings 6 and 8): 16.4 names the third
    refusal in the server's words, with its words for a tree that rests on a changed derivation;
    the tree read from the stored rows, the leaves and their groups, the evaluation and the
    scaling, a move from a value to a value beyond the float rounding, the nested derivation taken
    as a constant, a derivation with no value and a tree with no number left untested, the
    recipes, the edge beside a large number, and what the rule cannot refuse."""
    derivations = _section(16)
    derivations = derivations[derivations.index("### 16.4") : derivations.index("### 16.5")]
    for words in (
        (
            "Three refusals, each a 400 that stores none of the call's derivations, as an"
            " unresolved reference does"
        ),
        (
            'and a derivation with a fixed number whose value depends on no stored figure, "a'
            " derivation with a fixed number must depend on a stored figure: this one has the same"
            ' value whatever its figures are" (below).'
        ),
        (
            "A fixed number serves arithmetic on a stored figure and never stands for a number the"
            " agent chose (spec 2026-11-15 4), so a derivation with a number anywhere in its tree"
            " must depend on a stored figure"
        ),
        (
            "The tree is the derivation's two operands and, for a `derived:` operand, the operands"
            " of its stored derivation, nested ones too, as the snapshots it rests on are read"
            " (16.2); a call's derivations are stored one by one, so a later one of the call may"
            " name an earlier one, and its tree is read alike."
        ),
        (
            "The tree's leaves are its operands that are neither a number nor a derivation, stored"
            " figures each resolved now, and leaves that resolve to one value are one group, so the"
            " same ref twice, or two refs of one figure (the price and its input, a `fact:` line"
            " and its `table:` cell), count once."
        ),
        # the controller's ruling 8: R1, a move beyond the float rounding; R2, from a value to a
        # value; R3, an earlier derivation whose figures changed is a constant
        (
            "The tree is evaluated from its leaves by `derive`'s own arithmetic, not from the"
            " nested derivations' stored values, then again with each group's value × 1.5 in turn;"
            " the derivation depends on a stored figure where, for one group at least, the result"
            " moves: it has a value both times, and the two differ by more than a billionth (1e-9)"
            " of the larger of 1 and the unscaled result's size and by more than four times the"
            " float rounding the two can carry, a bound on each value's rounding carried through"
            " each operation, so a sum that rounds past 2^53 does not move."
        ),
        (
            "A value that turns into none under the scaling, a growth over a base that crosses zero"
            " or an overflow, is no move, and a tree with no value is refused."
        ),
        (
            "A nested derivation whose own leaves do not all resolve now, or whose tree no longer"
            " gives its stored value (a figure restated since), is a constant at its stored value"
            " and is never scaled."
        ),
        (
            "A derivation that holds a number and depends on no stored figure is refused,"
            f' "{DEPENDS_ON_A_FIGURE}"; where an earlier derivation of its tree is such a constant,'
            f' "{REDERIVE}", and that one, derived again from its refs, reads its figures as they'
            " are now."
        ),
        (
            "A derivation with no value is not tested, being no figure a report cites (16.3) nor an"
            " operand of another, so a ratio over `number:0` is stored with none, as before; and"
            " neither is a tree with no number, so a figure over itself, plus itself or less itself"
            " computes as before."
        ),
        (
            "Each recipe of the playbook moves with its figure: a complement, an average, a change"
            " of sign, a cell scaled by a power of ten, the PEG, the cycle gap's half, one plus a"
            " growth."
        ),
        # the scoped re-review of the fix wave: a figure of nought moves nothing
        (
            "A figure that is nought moves nothing, so a derivation with a number whose only figure"
            " is nought is refused in the same words: the figure itself is cited."
        ),
        (
            "A number beside a figure a billion times smaller is refused too, the figure moving the"
            " result by less than the billionth (the price plus `number:1000000000000`)."
        ),
        # the controller's rulings 8 and 10: what is left, in one plain sentence
        (
            "The rule refuses a constant, and it cannot refuse a figure built to sit near one, one"
            " made by stored figures that cancel among themselves, or a stored figure scaled by"
            " numbers chosen to land on a figure (a price of $150 times `number:2` over `number:3`"
            " is $100); the references list shows each cited derivation."
        ),
    ):
        assert words in derivations, words
    for old in (
        "Two refusals, each a 400",
        "is one leaf at its stored value",
        "no value where it had one, or the reverse",
    ):
        assert old not in derivations, old


def test_a_report_is_stored_on_the_earliest_snapshot_its_cites_rest_on() -> None:
    """The whole-branch review's deferred minor 2: 16.1 stores a report on the earliest snapshot
    its cites rest on, a derivation's every operand's counted, as 16.2 says a `derived:` ref
    rests on every snapshot its operands rest on."""
    sixteen = _section(16)
    report = sixteen[sixteen.index("### 16.1") : sixteen.index("### 16.2")]
    assert (
        "A published one is stored as the company's next revision (from 1) on the earliest"
        " snapshot its cites rest on, every operand's of a derivation among them (16.2), the"
        " latest where they rest on none, with the review"
    ) in report


def test_a_kill_criterion_holds_a_threshold_cited_in_its_section_alone() -> None:
    """Spec 2026-11-15 8.1, 8.2: 16.2 names the form `kill:`, the threshold's record with its
    refusals and its words in the references; 16.3 the section rule, an unresolved reference
    elsewhere with its detail, and no arithmetic; 16.4 the one ref of 16.2 `derive` refuses."""
    sixteen = _section(16)
    references = sixteen[sixteen.index("### 16.2") : sixteen.index("### 16.3")]
    for words in (
        (
            "| `kill:<id>` | a kill criterion's threshold, the number the author chose for it,"
            " whatever the criterion's state; a criterion with no threshold names nothing |"
            " the threshold's |"
        ),
        (
            "A kill criterion may hold one threshold, a number the author chose (spec 2026-11-15"
            " 8.1): the number, its unit, one of a finding's, and for a money figure its currency,"
            " by the rule of a finding's above."
        ),
        (
            "The number and the unit come together, \"a kill criterion's threshold and unit come"
            ' together", and the number is finite, "a kill criterion\'s threshold is a finite'
            " number\"; the criterion's text stays its statement and is never checked."
        ),
        "a report's own kill criteria (16.1) are text alone",
        (
            "`kill:<id>` resolves to the threshold with its unit, and a money threshold with its"
            " currency as a finding's figure does, of no period and resting on no snapshot,"
            " whatever the criterion's state, so a published report's references keep their words"
            " once the criterion is triggered or retired; the references list says whose number it"
            ' is, "kill criterion 12, a threshold the author chose".'
        ),
        (
            "Every read of a criterion (`kill_criteria`, the research read) answers its"
            " `threshold`, its `unit` and its `currency`, as a finding's."
        ),
    ):
        assert words in references, words
    check = sixteen[sixteen.index("### 16.3") : sixteen.index("### 16.4")]
    for words in (
        (
            'A `kill:` cite, a number the author chose (16.2), passes in one section alone, "Risks'
            ' and kill criteria", known by its heading: section 11 of a full report, the ninth of'
            " a valuation review."
        ),
        (
            "There it is checked as a `finding:` cite is; anywhere else it is `unresolved"
            " reference`, \"kill:12 is the author's own threshold: cite it in Risks and kill"
            ' criteria", so a chosen number enters no other section (spec 2026-11-15 8.2).'
        ),
        (
            'Nor does it enter arithmetic: `derive` takes no `kill:` operand, "unresolved'
            ' reference: kill:12", as for a ref that names no number.'
        ),
    ):
        assert words in check, words
    derivations = sixteen[sixteen.index("### 16.4") : sixteen.index("### 16.5")]
    words = (
        "over two refs of 16.2 resolved for the company, a table cell included, but `kill:`, a"
        ' number the author chose, which is the 400 "unresolved reference: kill:12" (16.3).'
    )
    assert words in derivations


def test_a_record_s_currency_is_read_by_the_resolver_derive_and_the_check() -> None:
    """Spec 2026-11-15 9.3, 9.4: 16.2 says a resolved record's money figure carries its currency
    and every other ref none; 16.3 the `$` rule the server checks for a record, the detail with
    the code, and the playbook's for every other ref; 16.4 a record in another currency and its
    two rules with their examples, a derivation carrying its record's currency until it is
    converted (the whole-branch review's I1)."""
    sixteen = _section(16)
    references = sixteen[sixteen.index("### 16.2") : sixteen.index("### 16.3")]
    for words in (
        (
            "Each resolves to a value (a number, a word, or none where the record holds no"
            " figure), a unit, a period and the snapshot it rests on, and a record's money figure"
            " to its currency too (below)."
        ),
        (
            "The resolver reads it alike (spec 2026-11-15 9.3): a `finding:` and a `guidance:`"
            " low, high or midpoint of a money figure resolve with that currency, the reporting"
            " currency read once for all the refs of a report or of a `derive` call; a guidance"
            " step, a percent, resolves with none."
        ),
        (
            "The resolver knows the currency of a record alone: every ref of another form resolves"
            " with none, a `fact:`, an `estimate:` or a snapshot's figure of a company in another"
            " currency among them, as before (spec 2026-11-15 3, 14)."
        ),
        (
            "So the server checks the `$` rule (16.3) for a record alone, and keeps out of money"
            " arithmetic (16.4) a record in another currency and a derivation of one until it is"
            " converted."
        ),
    ):
        assert words in references, words
    check = sixteen[sixteen.index("### 16.3") : sixteen.index("### 16.4")]
    for words in (
        (
            "A word cited against a number, or a word that is not the ref's, is also `wrong"
            " unit`, and so is a `$` on a record's money figure in another currency than USD"
            " (below)."
        ),
        "A figure in another currency than USD (section 7) takes no new rounding (spec 2026-11-10",
        (
            "`$` is for a figure in US dollars: the price, the value a share, the levels, a close,"
            " a grid's cells, a record's figure in US dollars."
        ),
        (
            "A figure of a company in another currency, a statement line, an input in the"
            " currency, a finding's, a guidance record's or a threshold's figure in the currency,"
            " an override's figure, a secondary valuation's total, is cited with no `$`"
        ),
        (
            "The server checks the rule for a record's money figure, whose currency the resolver"
            " knows (16.2; spec 2026-11-15 9.4): a `$` on a `finding:`, a `guidance:` or a `kill:`"
            " cite passes only where the record's currency is USD, a US-dollar record of a company"
            " in another currency among them, and on a record in any other currency is `wrong"
            ' unit`, "finding:812 reads TWD 1,000,000,000: write the number without $ and name TWD'
            ' before it"; every wrong-unit detail of such a figure writes it with its code where'
            ' `$` would stand, "SEK 12.50".'
        ),
        (
            "For every other ref the rule stays the playbook's: a `$` on a `fact:`, an `estimate:`"
            " or a snapshot's figure of a company in another currency still passes, and a detail"
            " still writes `$` on it (spec 2026-11-15 14)."
        ),
    ):
        assert words in check, words
    derivations = sixteen[sixteen.index("### 16.4") : sixteen.index("### 16.5")]
    for words in (
        (
            "A record in another currency (spec 2026-11-15 9.3) is a `finding:`, or a `guidance:`"
            " low, high or midpoint, whose currency (16.2) is not the company's reporting"
            " currency, in either direction: a US-dollar finding of a company that reports in TWD,"
            " a euro finding of one that reports in US dollars."
        ),
        (
            "A record that names the reporting currency, or names none, is not one, and derives as"
            " before."
        ),
        # the whole-branch review's I1 (the controller's ruling 7): a derivation carries its
        # record's currency where it is an operand, until it is converted
        (
            "Such a record is kept out of money arithmetic until it is converted, and so is a"
            " derivation of it (spec 2026-11-15 4): an operand is foreign in a currency where it is"
            " a record in that currency, or a `derived:` operand whose stored derivation has an"
            " operand foreign in it, read through the stored rows as the tree is (above), but for"
            " three derivations, foreign in nothing: the `product` of an operand foreign in US"
            " dollars and a `snapshot:<id>/inputs/fx_rate` ref, the reporting currency per US"
            " dollar, which converted it (a `ratio` over the rate, or the rate's product with an"
            " operand in another currency, converts nothing and keeps its mark); a `growth` or a"
            " `cagr`, a percent having no currency; and a `ratio` of two operands foreign in the"
            " same currency, which cancels it."
        ),
        "A derivation is still stored with no currency; the mark is read where it is an operand.",
        (
            "Two rules: a derivation has no value, and no unit, where one operand is foreign in a"
            " currency and the other is a money figure (currency or per-share), or an operand"
            " foreign in another currency, that is not foreign in that same currency; and a"
            " derivation with an operand foreign in a currency never has a money unit: where the"
            " unit rules above give currency or per-share, it has none, since a stored derivation"
            " has no currency and a money unit on it would read as the reporting currency, so a"
            " US-dollar record times `number:1` has no unit."
        ),
        (
            "An operand foreign in a currency combines as before with one that has no unit and is"
            " foreign in nothing: the rate, a number, a filing cell, a converted figure."
        ),
        (
            "A derivation of it keeps its currency: its quarter, its `ratio` over `number:4`, or"
            " the average of two US-dollar records has no value with the TWD revenue until it is"
            " converted; times the rate it is in TWD and combines with anything; its `growth` over"
            " a US-dollar record is a percent; and the ratio of two such averages, the currency"
            " cancelled, combines with anything."
        ),
        (
            "So a US-dollar finding of a TWD reporter with another US-dollar record gives a growth"
            " (a percent), a ratio (a multiple), or a sum or a difference with a value and no"
            " unit; times the rate, `snapshot:<id>/inputs/fx_rate` (TWD per US dollar, a figure"
            " with no unit), it is the figure in TWD, with no unit, which then combines with"
            " anything; and with a `fact:` revenue in TWD, or with a finding in the reporting"
            " currency, it has no value."
        ),
        (
            "Nor has it one with the price, the value a share, the levels, a close or a grid's"
            " cells, which are in US dollars (16.3) but whose currency the resolver does not know"
            " (spec 2026-11-15 14)."
        ),
        (
            "A derivation with no unit is cited at the cite's own precision (16.3), its currency"
            " written in the text."
        ),
    ):
        assert words in derivations, words
    for old in (
        "by two rules: a derivation has no value",
        "since a derivation carries no currency",
        # the controller's ruling 9: a ratio over the rate converts nothing
        "a `product` or a `ratio` with a `snapshot:<id>/inputs/fx_rate` ref",
    ):
        assert old not in derivations, old


def test_a_filing_report_is_kept_and_a_revenue_split_names_its_newest_year() -> None:
    """Spec 2026-11-15 10 and 11: 16.8 says a filing report is reused at any age and nothing is
    deleted, the filing list and the list of reports keeping `reuse_hours`, and that each part of
    the `segments` answer names its newest year."""
    sixteen = _section(16)
    filings = sixteen[sixteen.index("### 16.8") : sixteen.index("### 16.9")]
    for words in (
        (
            "and reused as every pass-through is: the newest response to the same call observed"
            " within the kind's window, a filing report's at any age, never one stored with an"
            " error."
        ),
        (
            "`filings` stores FMP's `sec-filings-search/symbol` under the endpoint `sec-filings`,"
            " page 0 of 1,000 rows, the call being the symbol, `from`, `to` and the page size,"
            " reused for `reuse_hours`."
        ),
        (
            "`filing-reports` stores `financial-reports-dates` under `filing-report-dates`, every"
            " report on file, reused for `reuse_hours`."
        ),
        (
            "`filing-report` stores `financial-reports-json` under `filing-report`, the report of a"
            " fiscal `year` and a `period` (`FY`, `Q1` to `Q4`), reused whatever its age, with no"
            " window (spec 2026-11-15 10): a filing does not change once filed, and a `filing:` ref"
            " names its stored copy by the response id, so a second copy would only split the"
            " cites of one filing over two ids."
        ),
        (
            "Nothing is deleted: every stored copy keeps its payload, so a published report's"
            " references keep resolving."
        ),
        (
            "`segments` answers its two calls whole, `product` and `geographic`, each with"
            " `newestYear`, the largest `fiscalYear` among its payload's rows that hold an integer"
            " there (a JSON `2025.0` is no integer), null where none does or the payload is not a"
            " list (spec 2026-11-15 11): FMP's revenue by region can end years before its revenue"
            " by product (QCOM's ended at fiscal 2023), and the payload names no newest year."
        ),
    ):
        assert words in filings, words
    assert "720 hours" not in filings and "thirty days" not in filings
    assert "hold a whole number there" not in filings


def test_the_log_s_stance_and_the_tables_three_notes() -> None:
    """Spec 2026-11-15 12.1 clause 9 and 12.2: 14.7 says the log's stance is the one in force
    when the review was written, none before a company's first report; 16.5 names the aggregate
    ROIC's "over <n> years" beside the two notes that mark a figure that would mislead."""
    fourteen = _section(14)
    log = fourteen[fourteen.index("### 14.7") : fourteen.index("### 14.8")]
    assert (
        "The stance is the one in force when the review was written, the stance of the company's"
        " newest report at that time: a review an agent's override writes before its report is"
        " published carries the stance of the report before it, and a company's reviews before"
        " its first report carry none (spec 2026-11-15 12.2)."
    ) in log
    sixteen = _section(16)
    tables = sixteen[sixteen.index("### 16.5") : sixteen.index("### 16.6")]
    assert (
        "Among the cells' notes, three mark a figure that would mislead: the interest coverage"
        ' holds no figure on a stored interest expense of zero, "the interest expense on file is'
        " zero\"; a year's ROIC on average invested capital at or below zero keeps the engine's"
        ' figure, "average invested capital is at or below zero", a figure with the wrong sign or'
        " none and no meaning (4.5); and the ten-year aggregate ROIC in the newest year's cell,"
        ' where it stands on fewer than ten kept years, says how many, "over <n> years" (4.5;'
        " spec 2026-11-15 12.1)."
    ) in tables
    assert "two mark a figure that would mislead" not in tables


def test_method_1_10_reads_the_forward_pe_on_the_analysts_eps() -> None:
    """The founder's decision of 2026-11-24, method 1.10: the head names the method; 5.2 says
    which figure each reading of the anchor takes; 5.9 defines the forward P/E on the analysts'
    EPS as they state it and the forward P/E after stock pay, Mature Growth's alone; 5a.10 and
    5a.14 give the revenue-growth route the first and not the second; 14.4 says the stock-pay
    inputs move the second alone; 16.7 says the log holds the first and how its earlier rows were
    restated; 11 has the 1.10 row; and the Methodology page's examples stand under 1.10."""
    assert METHOD_VERSION == "fairband-mechanical/1.11"
    five = _section(5)
    anchor = five[five.index("### 5.2") : five.index("### 5.3")]
    assert (
        "The unit-error check, the forward P/E after stock pay of 5.9 and the `ntm_eps` and"
        " `ntm_net_income` DATA entries read raw − adjustment, the consensus as found; the forward"
        " P/E of 5.9 reads the raw figure, the analysts' EPS as they state it (method 1.10)."
    ) in anchor
    # the check still reads the figure after stock pay (the whole-branch review's finding 4)
    assert (
        "So the forward P/E of a row the check passes can read under the bound, where the"
        " adjustment alone lifts the figure after stock pay to the bound or above it"
    ) in anchor
    multiples = five[five.index("### 5.9") : five.index("### 5.10")]
    for words in (
        "- Trailing P/E reported and clean; a P/E exists only for a positive EPS.",
        (
            "- The forward P/E = price ÷ the analysts' NTM EPS as they state it, the anchor's raw"
            " figure (5.2), with no stock-pay adjustment (method 1.10; the founder's decision of"
            " 2026-11-24)"
        ),
        "The forward P/E after stock pay = price ÷ (raw − adjustment)",
        "where the adjustment is nil it equals the forward P/E",
        "It is Mature Growth's alone, and it follows the adjustment in force",
        # whatever moves the adjustment in a review moves it (the whole-branch review's finding 2)
        (
            "in a review whatever sets the adjustment there, an agent's `earnings.sbc_basis` and"
            " `earnings.sbc`, its `shares.diluted`, and an `earnings.nri_gap` that changes the"
            " test's reading (14.4)"
        ),
        "So the Screen and the multiples log (16.7) carry the forward P/E",
        (
            "The intermediates' `eps` holds the two EPS figures as `forward` and"
            " `forward_after_sbc`, and `multiples` the two P/Es as `pe_forward` and"
            " `pe_forward_after_sbc`"
        ),
    ):
        assert words in multiples, words
    assert "forward P/E on NTM EPS" not in multiples
    growth = _section_5a()
    moves = growth[growth.index("### 5a.10") : growth.index("### 5a.11")]
    for words in (
        (
            "the forward P/E on the analysts' NTM EPS as they state it, the raw figure of the"
            " cross-check's anchor (5.2)"
        ),
        'where it refuses "no positive forward anchor" on a raw figure above zero',
        "no forward P/E after stock pay, since no agent's input sets the basis on this route",
    ):
        assert words in moves, words
    assert "the forward P/E on the anchor's NTM EPS (5.2) when the anchor stands" not in moves
    recorded = growth[growth.index("### 5a.14") : growth.index("### 5a.15")]
    assert (
        "The forward EPS of `eps`, and the forward P/E of `multiples` on it, read the raw figure"
        " of the anchor of 5.2, and the cross-check's `growth_route` the anchor itself, on either"
        " source"
    ) in recorded
    assert "`forward_after_sbc` and `pe_forward_after_sbc` are null on this route" in recorded
    reviews = _section(14)
    reads = reviews[reviews.index("### 14.4") : reviews.index("### 14.5")]
    for words in (
        (
            "Neither stock-pay input moves the forward P/E, which reads the raw figure; the"
            " forward P/E after stock pay follows the adjustment in force (5.9)."
        ),
        (
            "the anchor's basis and stock pay, and the forward P/E after stock pay (5.9), still"
            " follow them"
        ),
        "and the two forward P/Es of 5.9 do not read the guided figure",
        (
            "the unit-error check, the forward P/E after stock pay and the `ntm_eps` and"
            " `ntm_net_income` DATA entries stay on the consensus as found, and the forward P/E"
            " on the raw figure"
        ),
    ):
        assert words in reads, words
    assert "the forward P/E on the consensus as found, still follow them" not in reads
    sixteen = _section(16)
    history = sixteen[sixteen.index("### 16.7") : sixteen.index("### 16.8")]
    for words in (
        "The log holds the forward P/E alone, never the forward P/E after stock pay.",
        "`012_forward_pe_as_stated.sql`",
        "× (raw − adjustment) ÷ raw",
        "so every point of the series is on one basis",
    ):
        assert words in history, words
    [row] = [x for x in _section(11).splitlines() if x.startswith("| 1.10, policy v19 |")]
    assert row.startswith(
        "| 1.10, policy v19 | 2026-11-24 | The forward P/E on the analysts' EPS as they state it"
    )
    for words in (
        "on UBER's row",
        "the forward P/E after stock pay",
        "`forward_after_sbc`",
        "`pe_forward_after_sbc`",
        "No value a share, no level and no word moves",
        # a held review keeps its method's figures (the whole-branch review's finding 3)
        "A held review made before 1.10 is carried as made (14.6)",
        "until the review is made again",
    ):
        assert words in row, words
    # the row gives Fairband's own figures and no vendor's EPS (the review's finding 11)
    assert "$4.06" not in row and "$3.20" not in row
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    assert "Method 1.10 (24 Nov 2026" in page and "so the figures stand under 1.10" in page
    # no example prints a P/E: the two P/Es of the page's prose are the value section's sentence
    # on the live prices (spec 2026-11-27 automatic refresh, 4.2), which names both
    article = page[page.index("<article") :]
    assert "no example prints a P/E" in page and article.count("P/E") == 2
    live = (
        "The day's change, price ÷ value with its band, and Fairband's P/E and forward P/E follow"
        " them."
    )
    assert live in article


def test_method_1_11_adds_the_warrant_pattern_and_the_four_link_values() -> None:
    """Spec 2026-12-02 share classes, 5.2, 5.3 and 5.13, method 1.11 and policy v20: rule 6 of
    section 1 lists the policy's name patterns, the warrant pattern last, and says it catches the
    warrants whose symbols carry no suffix; 11 has the 1.11 row under policy v20, last, with the
    four link values, saying no value moves by the pattern; the overview names both versions and
    warrants, and the Methodology page says warrants stay out and names 1.11 and v20 in its
    note on the examples."""
    assert METHOD_VERSION == "fairband-mechanical/1.11"
    universe = load_policy().universe
    rule = next(x for x in _section(1).splitlines() if x.startswith("6. "))
    patterns = ", ".join(f"`{p}`" for p in universe.name_exclude_patterns)
    assert f"compared ignoring case ({patterns})" in rule
    assert patterns.endswith(r", `\bwarrants?\b`")
    assert "the notes, debentures, preferreds and warrants whose symbols carry no suffix" in rule
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    assert row == rows[-3]  # the last of the mechanical method's; the review method's two follow
    assert row.startswith("| 1.11, policy v20 | 2026-12-02 | Share classes (spec 2026-12-02 share")
    for words in (
        r"The name rule gains `\bwarrants?\b`",
        (
            "No value moves by it: no name in the eight screener answers stored by 2 December 2026"
            " matches it."
        ),
        "`universe.link_statement_tolerance`, 0.001",
        "`universe.link_dividend_tolerance`, 0.01",
        "`universe.link_dividend_floor`, 0.005 in the profile's currency",
        "`universe.link_price_ratio`, 1.5",
        "none a setting",
        "The link rule that reads them is built under this method version (section 1).",
    ):
        assert words in row, words
    overview = " ".join((METHOD.parent / "method-overview.md").read_text("utf-8").split())
    assert "method `fairband-mechanical/1.11` and policy `fairband-policy-v21`" in overview
    # the securities left out, a sentence of its own after the one on the financial companies
    # listed without a value, so no "too" counts those among them
    assert "Preferred shares, notes and warrants stay out." in overview
    assert "stay out too" not in overview
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    assert "Method 1.11 and policy v20 (2 Dec 2026, share classes)" in page
    article = page[page.index("<article") :]
    assert "Preferred shares, notes and warrants are left out." in article
    assert "left out too" not in article[: article.index("</section>")]


def test_method_1_11_reads_a_company_s_records_under_each_of_its_tickers() -> None:
    """Spec 2026-12-02 share classes, 5.7, method 1.11: 14.1 says the eleven research records
    belong to the company and are read under each of its tickers, the row keeping the ticker it
    was written under, so a review reads the company's overrides under any of them; the 1.11 row
    says the same, and the Methodology page says an override is the company's where it speaks of
    overrides."""
    fourteen = _section(14)
    first = fourteen[fourteen.index("### 14.1 ") : fourteen.index("### 14.2 ")]
    eleven = (
        "An override, a note, a finding, a kill criterion, a news item, a guidance record, a"
        " derivation, a judgment, a ledger entry, a secondary valuation and a sensitivity reading"
    )
    for words in (
        "The records are the company's, not a ticker's (spec 2026-12-02 share classes, 5.7).",
        (
            f"{eleven} belong to the company and are read under each of its tickers; the row"
            " keeps the ticker it was written under."
        ),
        (
            "So a review reads the company's applied overrides whichever of its tickers it is"
            " asked for, one input has one applied override across the company's tickers, and a"
            " guidance record written under one ticker supersedes the company's current record"
            " written under another (14.9)."
        ),
    ):
        assert words in first, words
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    assert (
        "The research records are the company's (spec 2026-12-02 share classes 5.7; 14.1):"
        f" {eleven[0].lower()}{eleven[1:]} are read under each of the company's tickers, each row"
        " keeping the ticker it was written under, so a review reads the company's applied"
        " overrides whichever of its tickers it is asked for; the store's migration 014 gives"
        " each record the company of its ticker."
    ) in row
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    agents = page[page.index('<section id="agents">') :]
    agents = agents[: agents.index("</section>")]
    assert (
        "An override belongs to the company, not to one ticker. A company with two listed share"
        " classes has one set of overrides, read under either ticker. Its notes, findings and"
        " other research records are one set too."
    ) in agents


def test_method_1_11_keeps_one_of_each_record_a_company() -> None:
    """Spec 2026-12-02 share classes, 5.7, method 1.11: 4.9 says a company has one moat class,
    the order in which its rows stand, and what a write under another ticker and the file's read
    do; 14.6 says the held review is the company's; 16.1 says the revisions and the open work item
    are; the 1.11 row says the same with the merge of two companies; and the Methodology page
    says each where it speaks of the class, the reviewed value, the reports and the requests."""
    four = _section(4)
    nine = four[four.index("### 4.9 ") : four.index("### 4.9a")]
    for words in (
        (
            "A company has one class, read under each of its tickers (spec 2026-12-02 share"
            " classes, 5.7). The file and its rows in the table stay a row a ticker; the owner's"
            " or an agent's class is one row of the company, stored under the ticker it was"
            " written under."
        ),
        (
            "The class in force is, in this order: the company's own row, the owner's or an"
            " agent's; else the file's row of its main ticker; else the file's row of another of"
            " its tickers, the first in symbol order."
        ),
        "A ticker the store has never named reads its own row.",
        (
            "A class written under one ticker removes the company's class written under another,"
            " and that ticker has no row until the next read of the file writes its file's row"
            " again. The read of the file never touches the company's own row, under whichever"
            " ticker it stands, so the file's rows of its other tickers stand behind it."
        ),
        (
            "The owner's return to the file's class removes the company's own row and writes the"
            " file's row of each of its tickers the file holds."
        ),
    ):
        assert words in nine, words
    fourteen = _section(14)
    held = fourteen[fourteen.index("### 14.6") : fourteen.index("### 14.7")]
    assert (
        "The held review is the company's (spec 2026-12-02 share classes, 5.7): a company holds"
        " one review whichever of its tickers it was made under, a review made under one ticker"
        " takes the place of the one held under another, and the held review and the facts of its"
        " state are read under each of its tickers."
    ) in held
    sixteen = _section(16)
    report = sixteen[sixteen.index("### 16.1") : sixteen.index("### 16.2")]
    for words in (
        (
            "The revisions are the company's (spec 2026-12-02 share classes, 5.7): a report"
            " written under any of its tickers is the company's next revision, and its reports are"
            " read under each of its tickers, each keeping the ticker it was written under."
        ),
        (
            "A work item is refused while the company has one open, pending or claimed, whichever"
            " of its tickers posts it, and the item is stored under the company's main ticker at"
            " posting. Where two companies become one, at migration 014 or when a ticker with no"
            " CIK gets one another company holds (section 11, the 1.11 row), the company can hold"
            " more than one open item, and each stays open until it is completed or declined"
            " (spec 2026-12-02 share classes, 5.7)."
        ),
    ):
        assert words in " ".join(report.split()), words
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    for words in (
        (
            "The records of one a company are the company's (spec 2026-12-02 share classes 5.7;"
            " 4.9, 14.6, 16.1): a company has one moat class, its own row, the owner's or an"
            " agent's, else the file's row of its main ticker, else the file's row of another of"
            " its tickers in symbol order, and a class written under one ticker removes the"
            " company's class written under another; it holds one review; its reports are one"
            " series of revisions; and a work item is refused while it has one open, the item"
            " stored under its main ticker, though a merge or migration 014 can leave it more than"
            " one open, each staying open."
        ),
        (
            "Two companies become one where a ticker with no CIK on file, the one ticker of its"
            " company, gets from its profile a CIK another company holds: the smaller id stays,"
            " the held review made last and the class written last stand, the revisions are"
            " numbered again from 1 in the order the reports were written, and open work items"
            " stay open."
        ),
        (
            "The engine reads the company's moat class through any of its tickers, so a main"
            " ticker the file does not name, where it names another of the company's tickers, is"
            ' valued on that ticker\'s class in place of the refusal "no moat class".'
        ),
        "Migration 014 keeps one of each where two tickers of one company each hold one",
    ):
        assert words in row, words
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    value = page[page.index('<section id="value">') :]
    value = value[: value.index("</section>")]
    assert (
        "The newest class is in force, and the company is valued again at once. A company with"
        " two listed share classes has one class, read under either ticker."
    ) in value
    agents = page[page.index('<section id="agents">') :]
    agents = agents[: agents.index("</section>")]
    for words in (
        (
            "A company with two listed share classes holds one reviewed value, whichever ticker it"
            " was made under."
        ),
        (
            "A company's reports are one series of revisions, whichever ticker each was written"
            " under."
        ),
        (
            "Request research in the drawer posts one. A request is refused while the company has"
            " one open, whichever of its tickers posts it."
        ),
    ):
        assert words in agents, words


def _section_5a() -> str:
    """The text under the heading ``## 5a.``, to the next top-level heading."""
    text = METHOD.read_text(encoding="utf-8")
    start = text.index("\n## 5a. ")
    return text[start : text.index("\n## ", start + 1)]


def test_method_1_11_links_a_company_s_equal_share_classes() -> None:
    """Spec 2026-12-02 share classes, 5.2 to 5.5: section 1 says the universe reads two screener
    answers, which company is in it, which of its tickers can have a row, the main ticker's
    order, the link rule's three tests with the four policy values, the reason ``share class``
    and the stage ``classes``; section 2 names the second screener call, the profile's four
    fields and the annual income statement the rule reads; 4.1 sends the reader to section 1 for
    the universe's other values; the 1.11 row says the rule in short and reads a net loss by its
    size; and the Methodology page says it in its own words."""
    universe = load_policy().universe
    one = " ".join(_section(1).split())
    for words in (
        (
            "Two FMP `company-screener` calls per full refresh, each reused for 24 hours (spec"
            " 2026-12-02 share classes, 5.2): the default answer, which lists one listing a"
            " company, and the wider answer, the same request with `includeAllShareClasses=true`,"
            " which lists every share class of a company."
        ),
        (
            "A company is in the universe when one of its tickers is in the default answer and"
            " passes rules 1 to 6, the manual exclusion list set aside. So the user's exclusion of"
            " one ticker does not remove a company that has another."
        ),
        (
            "The company's tickers that can have a row are its tickers of either answer that pass"
            " rules 1 to 6, the exclusion list included."
        ),
        (
            "The main ticker is, in this order: the company's main ticker on file before the"
            " refresh, while it can have a row, in whichever answer FMP lists it; else its ticker"
            " of the default answer with the highest `averageVolume` in its profile; else, when"
            " the user excluded every ticker of the default answer, the one of its other tickers"
            " with the highest. A tie goes to the first in the alphabet, and a missing"
            " `averageVolume` reads 0."
        ),
        (
            "the revenue and the net income each differ by no more than"
            f" `universe.link_statement_tolerance` ({universe.link_statement_tolerance:g}) of the"
            " larger of the two in size"
        ),
        (
            "the profiles' `lastDividend`, a missing one read as 0, differ by no more than the"
            f" larger of `universe.link_dividend_floor` ({universe.link_dividend_floor:g}, in the"
            " profile's currency) and `universe.link_dividend_tolerance`"
            f" ({universe.link_dividend_tolerance:g}) of the larger dividend"
        ),
        (
            "both profiles' prices are numbers above zero, and the candidate's is from 1 ÷"
            f" `universe.link_price_ratio` ({universe.link_price_ratio:g}) to that ratio times the"
            " main ticker's"
        ),
        (
            "A candidate that links is admitted as a linked ticker, with the cap band of its own"
            " screener row. One that fails is recorded with the reason `share class` and gets no"
            " screen row; so is a ticker of the wider answer alone that passes rules 1 to 6 and"
            " whose company is not in the universe."
        ),
        "about two calls a candidate",
        (
            "A row of the wider answer whose symbol the default answer holds is not read, so a"
            " listing the default answer skips stays skipped."
        ),
        (
            "The main ticker on file is the company's main ticker once a full refresh has admitted"
            " it. A ticker that became the main ticker of a company of its own when its profile"
            " was first read, and that no full refresh has admitted, is not on file."
        ),
        (
            "The rule reads the profiles and the annual income statements of this refresh: the"
            " answers observed within 24 hours of its start, the window in which the fetch reuses"
            " an answer. Where this refresh's call failed, an older answer is not read in its"
            " place. A ticker whose profile or statement could not be read links to nothing."
        ),
        (
            'A 429 in the stage ends the refresh `failed`, "rate limited by FMP: stopped after 0'
            ' companies", with no universe recorded.'
        ),
        (
            "Either screener answer that fails or gives no rows ends the refresh `failed` before"
            " any company call: no universe is recorded, the last universe stands, and the company"
            " table is as it was."
        ),
    ):
        assert words in one, words
    two = _section(2)
    assert "`company-screener`, twice: as asked, and with `includeAllShareClasses=true`" in two
    profile = next(x for x in two.splitlines() if x.startswith("| Profile:"))
    for field in ("`cik`", "`price`", "`lastDividend`", "`averageVolume`"):
        assert field in profile, field
    income = next(x for x in two.splitlines() if x.startswith("| Income statement, balance"))
    assert "the link rule's test of the statements (section 1)" in income
    assert "The other universe and refresh values are in sections 1 and 2." in _section(4)
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    assert "that share of the larger of the two in size;" in row
    assert "the larger figure" not in row
    assert (
        "The universe reads two screener answers, the default one and the wider one with"
        " `includeAllShareClasses=true`, and links a company's equal share classes (spec"
        " 2026-12-02 share classes 5.2 to 5.5; section 1):"
    ) in row
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    what = page[page.index('<section id="what">') :]
    what = what[: what.index("</section>")]
    assert (
        "A company can list more than one class of share. Fairband reads the company through one"
        " of them, its main ticker. It shows another class too when its yearly results, its"
        " dividend and its price match the main ticker's. A class that differs in any of the"
        " three, such as one paid a larger dividend, is left out."
    ) in what


def test_method_1_11_values_a_company_once_and_copies_it_to_each_linked_ticker() -> None:
    """Spec 2026-12-02 share classes, 5.6 and 5.8, method 1.11: section 10 says a company is
    valued once through its main ticker, what a linked ticker's copy holds of its own and what is
    the company's, the acts that name a company by any of its tickers, and a linked ticker's
    reviewed value; 14.6 says the main ticker carries the company's held review whichever ticker
    it was made under; the 1.11 row says it in short; and the Methodology page says it in its own
    words."""
    ten = " ".join(_section(10).split())
    for words in (
        (
            "**A company of several tickers** (spec 2026-12-02 share classes, 5.6 and 5.8) is"
            " valued once, through its main ticker (section 1). Fairband never builds inputs for a"
            " linked ticker and never values one."
        ),
        (
            "In the transaction that writes the main ticker's snapshot, each linked ticker that"
            " holds a stored quote gets a copy: the main ticker's result repriced at the linked"
            " ticker's newest quote and its date, as a price refresh reprices a snapshot."
        ),
        (
            "The copy holds of its own the price and its date, price ÷ value and its word, the"
            " figures that follow the price and the flags read on it, and the price columns of"
            " section 2, read from its own closes. The value, the levels, the phase, the route,"
            " the inputs, the other flags, the data date and the validity window are the"
            " company's. The copy names the snapshot it was made from (`source_snapshot_id`), and"
            " its multiples are logged as the main ticker's are (16.7)."
        ),
        'A linked ticker with no stored quote gets no copy, and its item reads `failed`, "no price".',
        (
            "Where the main ticker's fetch or valuation fails, its refusal is copied the same way"
            " and each linked ticker's item reads `failed` with the same reason; a linked ticker's"
            " own failed fetch writes no snapshot of it, and the main ticker's valuation still"
            " gives it a copy at the quote on file."
        ),
        "In the value stage's numbers a linked ticker counts as its main ticker does.",
        (
            "Where a 429 stopped the fetch before it reached the main ticker, a linked ticker that"
            ' was fetched is not valued, and its item reads `failed`, "main ticker <symbol> not'
            ' fetched".'
        ),
        (
            "A scoped refresh and a revalue that names companies name a company by any of its"
            " tickers (`copies.company_symbols`), and a moat class's write names it by any of its"
            " tickers too, the route and `run.revalue_company` reading the ticker named as its"
            " company's main ticker (`main_ticker`): each values the main ticker and writes the"
            " copies. A ticker of the company that no full refresh linked is"
            " not valued: a scoped refresh or a revalue that names it marks its item `skipped`,"
            ' "share class", and values its company once in its place, through its main ticker. A'
            " scoped refresh names the tickers it fetched again after the fetch, which can place a"
            " ticker in another company on file: a ticker so hidden is `skipped` too, and its"
            " company is valued in its place, on the facts the store holds where the refresh did"
            " not list the company's main ticker. A full refresh, and a refresh a 429 stopped,"
            ' value the tickers they fetched: a ticker its own fetch hid is `skipped`, "share'
            ' class", and its company is valued where the refresh fetched its main ticker. A'
            " revalue of every company lists the latest universe's companies, which leave a"
            " hidden ticker out."
        ),
        (
            "A price refresh reprices each ticker's newest record at its own quote, and a copy"
            " keeps its source. Before any universe, the refreshes and the screen leave a ticker"
            " that is neither main nor linked out of the companies with a snapshot."
        ),
        (
            "A linked ticker's reviewed value is the company's (14.6). Whenever a review is written"
            " on the main ticker's snapshot, by a refresh or by an act, the same transaction writes"
            " its copy for each linked ticker whose newest snapshot is a copy of the same"
            " valuation: the same value, levels, bridge and overrides, at the linked ticker's"
            " price, with its own price ÷ value and word. A copy on another ticker's snapshot, a"
            " linked ticker's or the main ticker's carry of a review made under another of the"
            " company's tickers, holds that ticker's price columns of section 2, its price facts"
            " and its `closes` input, as of the snapshot it is written on, where a carry on the"
            " ticker the review was made under keeps those of the day the review was made. A made"
            " review is copied as `held`, and a reading as a reading. A copy writes no row of the"
            " review log and none of the ledger: the main ticker writes the company's rows, which"
            " the log lists under any of its tickers (14.7)."
        ),
        (
            "An override's write or drop, and a review made again, under a linked ticker review"
            " the company on its main ticker's newest snapshot."
        ),
        (
            "Two snapshots of tickers of one company with the same data date, method version,"
            " policy version, settings hash and value are one valuation, whichever was written"
            " first."
        ),
    ):
        assert words in ten, words
    fourteen = _section(14)
    held = " ".join(fourteen[fourteen.index("### 14.6") : fourteen.index("### 14.7")].split())
    assert (
        "The main ticker carries the company's held review whichever of the company's tickers it"
        " was made under: from its own newest copy of that review, else, where it holds none,"
        " from the review's newest copy under any of the company's tickers. A linked ticker"
        " (section 10) takes its copy of the review written on the main ticker's snapshot, and a"
        " price refresh carries the held review onto a linked ticker's new record at its own"
        " quote with no log row: the main ticker writes the company's rows (14.7)."
    ) in held
    sixteen = " ".join(_section(16).split())
    assert (
        "A linked ticker's copy and the snapshot it was made from count as one the same way,"
        " whichever was written first (section 10)."
    ) in sixteen
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    assert (
        "A company is valued once, through its main ticker (spec 2026-12-02 share classes 5.6 and"
        " 5.8; section 10): Fairband builds no inputs for a linked ticker and never values one;"
        " each linked ticker that holds a stored quote gets a copy of the main ticker's snapshot"
        " repriced at its own quote, which names its source in the column `source_snapshot_id`"
        " that migration 014 adds, and a copy of each review written on the main ticker, with no"
        " row of the review log; a scoped refresh, a revalue and a moat class's write name the"
        " company by any of its tickers, and a ticker no full refresh linked is marked `skipped`,"
        ' "share class".'
    ) in row
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    what = page[page.index('<section id="what">') :]
    what = what[: what.index("</section>")]
    assert (
        "The company is valued once, through its main ticker. Each other class it shows carries"
        " the same value and levels at its own price."
    ) in what
    agents = page[page.index('<section id="agents">') :]
    agents = agents[: agents.index("</section>")]
    assert (
        "Each of its classes on the screen shows that reviewed value at the class's own price."
    ) in agents


def test_method_1_11_acts_on_a_company_from_any_of_its_tickers() -> None:
    """Spec 2026-12-02 share classes, 5.10, method 1.11: section 10 says a web route that acts on
    a company reads the ticker named as its main ticker, writes and reads the company's under it
    and rests on its newest snapshot, which reads answer for the ticker named, that a record of
    the company is its own under any of its tickers, and what the company page's head names; the
    1.11 row says it in short."""
    ten = " ".join(_section(10).split())
    for words in (
        (
            "**An act on a company** (spec 2026-12-02 share classes, 5.10) names it by any of its"
            " tickers, a hidden one's too. A web route that acts on the company reads the ticker"
            " named as its company's main ticker before anything else, and answers under it: an"
            " override and its drop, a review made again, a moat class, a note, a finding, a kill"
            " criterion, a news item, a guidance record, a derivation, a secondary valuation, a"
            " sensitivity reading, a report and a work item are written under the main ticker,"
            " and where one rests on the company's newest snapshot, as its ledger row does, that"
            " snapshot is the main ticker's."
        ),
        (
            "The company's reads answer under the main ticker too: its records, its reviews, its"
            " statements, its estimates, its peers and its filings. A ticker's own reads answer"
            " for the ticker named: its detail, its closes, its multiples, its band history, its"
            " logo and the company page's tabs, the Research tab showing the company's reports"
            " and records and the Valuation tab the company's calculation, each at the ticker's"
            " own quote."
        ),
        (
            "A record a route checks is the company's under any of its tickers: the report a"
            " work item is completed with, the work item a report completes, the report the"
            " Research tab opens and the guidance record an override cites."
        ),
        (
            "The company page's head names the company's other tickers that have a row on the"
            " Screen, the main ticker first, each a link to its page."
        ),
    ):
        assert words in ten, words
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    assert (
        "The web routes act on a company from any of its tickers (spec 2026-12-02 share classes"
        " 5.10; section 10): a write is stored under the main ticker and rests on its newest"
        " snapshot, the company's reads answer under it, a ticker's own reads answer for the"
        " ticker named, and the company page's head names the company's other tickers on the"
        " Screen."
    ) in row


def test_method_1_11_reads_a_company_s_reviews_its_log_and_its_prices() -> None:
    """Spec 2026-12-02 share classes, 5.7 and 5.10, method 1.11, the final review's Important 1 and
    ruling 17: 14.6 says the company's reviews are read under each of its tickers, a linked
    ticker's copies left out; 14.7 says its log is read the same way; 16.6 says the export reads
    its tables and its prices under the main ticker while the page charts its own ticker's
    prices; the 1.11 row says both in short."""
    fourteen = _section(14)
    held = " ".join(fourteen[fourteen.index("### 14.6") : fourteen.index("### 14.7")].split())
    assert (
        "So are its reviews: the `reviews` tool and the Research tab list the reviews written"
        " under each of the company's tickers, an earlier main ticker's included, and leave out a"
        " linked ticker's copies, each of which repeats a review of the main ticker."
    ) in held
    log = " ".join(fourteen[fourteen.index("### 14.7") : fourteen.index("### 14.8")].split())
    assert (
        "A company's log is read under any of its tickers (spec 2026-12-02 share classes, 5.7): it"
        " lists the rows written under each of them, an earlier main ticker's included; a linked"
        " ticker's copy of a review writes none (14.6)."
    ) in log
    sixteen = " ".join(_section(16).split())
    for words in (
        (
            "The tables are read from the store when the report is exported, no vendor called,"
            " under the company's main ticker, whichever of its tickers the report was written"
            " under (spec 2026-12-02 share classes, 5.11);"
        ),
        (
            "and the two P/E series; it reads the closes, the band's history and the P/E series"
            " under the page's own ticker, whose price they chart (section 10)."
        ),
    ):
        assert words in sixteen, words
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    for words in (
        (
            "A company's reviews and its review log are read under any of its tickers the same"
            " way, a linked ticker's copy of a review left out (14.6, 14.7)."
        ),
        (
            "The Research tab charts the closes, the band and the multiples of the page's own"
            " ticker, and a report's export those of the main ticker (16.6)."
        ),
    ):
        assert words in row, words


def test_method_1_11_lets_every_tool_take_any_ticker_of_a_company() -> None:
    """Spec 2026-12-02 share classes, 5.11, method 1.11: 16.2 says a reference to a record written
    under any of the company's tickers resolves for the company, an earlier main ticker's among
    them, and which ticker's figure a reference to a vendor figure reads; the 1.11 row says in
    short that every MCP tool takes any ticker of a company."""
    text = METHOD.read_text(encoding="utf-8")
    start = text.index("### 16.2 The references")
    references = " ".join(text[start : text.index("### 16.3 ", start)].split())
    assert (
        "The company's records are its own under any of its tickers (spec 2026-12-02 share"
        " classes, 5.11): a reference to a record written under any of them, an earlier main"
        " ticker among them, resolves for the report's company, whose report is checked under"
        " its main ticker. A reference to a vendor figure may name any of the company's tickers"
        " too: a close and a point or a statistic of the P/E history are the ticker's own, as the"
        " price history and the multiples history answer for the ticker named, and a statement"
        " line, a table's cell, a consensus figure and a peer's figure are the company's, as its"
        " reads answer them under its main ticker, the peer named by any of its own tickers."
    ) in references
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    assert (
        "Every MCP tool takes any ticker of a company (spec 2026-12-02 share classes 5.11;"
        " 16.2): the `company` tool answers its main ticker's read, which names the company's"
        " other tickers, and a report's references name the company's records whichever of its"
        " tickers each was written under, an earlier main ticker's included; named by a hidden"
        " ticker with no snapshot of its own, the `company` tool answers the route's 404 (14.1)."
    ) in row


def test_method_1_11_keeps_a_company_whose_ticker_changed_and_names_its_tools() -> None:
    """Spec 2026-12-02 share classes, 5.7, 5.9 and 5.11, method 1.11: 4.9 says a main ticker the
    file does not name takes the class of another of its tickers; 4.9a reads each company once;
    14.1 says what an agent's tools answer under; section 10 says a full and a scoped refresh
    write a copy for each linked ticker and the screen reads each ticker's newest snapshot; the
    1.11 row says the rule that drafts the moat table reads the main tickers; and the Methodology
    page says the class and the tools in its own words."""
    four = " ".join(_section(4).split())
    for words in (
        (
            "So a main ticker the file does not name, where the file names another of the"
            " company's tickers, is valued on that ticker's class and not refused \"no moat"
            ' class": a company whose ticker changed keeps the class the file gave its earlier'
            " ticker."
        ),
        (
            "It reads each company of the universe once, through its main ticker, and a linked"
            " ticker is neither drafted nor counted in the size of the universe the file's"
            " `[meta]` names (section 1; spec 2026-12-02 share classes, 5.9)."
        ),
        (
            "A company the file names under any of its tickers is in the file: a new version does"
            " not draft its main ticker beside that entry, whose row would stand before the entry"
            " in the lookup (4.9), and the yearly read compares the entry with the rule's class of"
            " its company (spec 2026-12-02 share classes, 5.7)."
        ),
    ):
        assert words in four, words
    fourteen = " ".join(_section(14).split())
    tools = fourteen[fourteen.index("### 14.1") : fourteen.index("### 14.2")]
    for words in (
        (
            "An agent names a company by any of its tickers (spec 2026-12-02 share classes, 5.11;"
            " 16.2)."
        ),
        (
            "Its tools write a record under the company's main ticker, resting on the main"
            " ticker's newest snapshot, and read the company's data and records under the main"
            " ticker; `price_history`, `multiples_history` and the pass-throughs to the vendor (a"
            " transcript and its dates, the news, the segments, the insider trades and the DCF)"
            " answer for the ticker named."
        ),
        (
            "The `company` tool answers the main ticker's read, which names the company's other"
            " tickers; named by a hidden ticker with no snapshot of its own, it answers the"
            ' route\'s 404, "no snapshot for <ticker>".'
        ),
    ):
        assert words in tools, words
    ten = " ".join(_section(10).split())
    assert (
        ten.count("one snapshot per company and a copy of it for each of its linked tickers") == 2
    )
    assert "The screen reads the latest snapshot of each ticker." in ten
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    assert (
        "The rule that drafts the moat table reads each company of the universe once, through its"
        " main ticker, and the file's `[meta]` counts companies; a company the file names under"
        " another of its tickers is in the file, and a new version does not draft it again (4.9a)."
    ) in row
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    value = page[page.index('<section id="value">') :]
    assert (
        "Where the table holds no class for its main ticker, the class of another of its tickers"
        " stands. So a company whose ticker changed keeps its class."
    ) in value[: value.index("</section>")]
    agents = page[page.index('<section id="agents">') :]
    assert (
        "An agent may name the company by any of its tickers, and its tools write and read those"
        " records through the main ticker."
    ) in agents[: agents.index("</section>")]


def test_method_1_11_counts_a_company_once() -> None:
    """Spec 2026-12-02 share classes, 5.9, method 1.11: 3.3 ranks a company once, through its
    main ticker; 5a.4 reads a peer list as companies, from the main tickers of the latest
    universe; section 10 says what else counts a company once, the calibration, the group
    statistics and the results check, and what stays a ticker's; the 1.11 row says it in short
    and which way a value can move by it; and the Methodology page says it in its own words."""
    text = METHOD.read_text(encoding="utf-8")
    deciles = " ".join(text[text.index("### 3.3") : text.index("### 3.4")].split())
    assert (
        "A company is ranked once, through its main ticker (section 1): a linked ticker is not"
        " ranked (spec 2026-12-02 share classes, 5.9)."
    ) in deciles
    peers = " ".join(text[text.index("### 5a.4") : text.index("### 5a.5")].split())
    for words in (
        (
            "Each symbol is read as its company's main ticker (section 1; spec 2026-12-02 share"
            " classes, 5.9), so a ticker of the company itself is dropped and two tickers of one"
            " peer are one candidate, at the first one's place; a ticker with no row in the"
            " company table stands for itself."
        ),
        (
            "A candidate is kept when the latest universe lists it (the main tickers of the"
            " admitted companies of the newest refresh that admitted any, which the industry"
            " fallback reads too)"
        ),
    ):
        assert words in peers, words
    ten = " ".join(_section(10).split())
    assert (
        "**A company counts once** (spec 2026-12-02 share classes, 5.9). The deciles rank it"
        " through its main ticker (3.3), and a peer list is read as companies (5a.4). The"
        " calibration that a full refresh, or a revalue of every company, saves with its record"
        " counts the main tickers and their own snapshots, a copy left out: the companies, those"
        " valued, the refusals, the phases, the flags and the universe's admitted companies. The"
        " Screen keeps a row a ticker; the statistics of its groups, and the Methodology page's"
        " counts by phase and of the universe, count the rows of main tickers. A price refresh's"
        " counts stay a ticker's, each ticker repriced at its own quote. The hourly results check"
        " reads a filing as the filing of the company of its symbol, where a row of the company"
        " table or the universe holds the symbol, else of the company that holds the filing's"
        " CIK; it writes the candidate under the company's main ticker, probes and refreshes the"
        " company through it, and holds it back while a work item of the company is claimed."
    ) in ten
    rows = [x for x in _section(11).splitlines() if x.startswith("| 1.")]
    row = next(x for x in rows if x.startswith("| 1.11, policy v20 |"))
    assert (
        "A company counts once (spec 2026-12-02 share classes 5.9; 3.3, 5a.4, section 10): the"
        " deciles rank its main ticker alone, a peer list is read as companies, the calibration"
        " counts the main tickers and their own snapshots, the Screen's group statistics count"
        " the main tickers' rows, and the results check reads a filing under any of its tickers,"
        " or under its CIK, as the company's. A peer set can change by it, and a value with it,"
        " either way: a company whose peer list named two classes of one company now reads one of"
        " them, so its peer median can move up or down, and a peer named by a class that is not"
        " its company's main ticker now counts as that company. The deciles rank one series a"
        " company, so where two classes of one company were each ranked, the next full refresh's"
        " edges can move a little, and a growth word with them."
    ) in row
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    for section, words in (
        ("what", "Each company counts once in the rankings, the peers and the statistics."),
        ("classifier", "A company with two classes on the screen is ranked once."),
        ("growth", "A peer list that names two classes of one company counts that company once."),
    ):
        found = page[page.index(f'<section id="{section}">') :]
        assert words in found[: found.index("</section>")], words


def test_16_10_states_the_slides_check_as_built() -> None:
    """Spec 2026-12-17 slides view, 10 to 12: 16.10 names the fields' version and every slide's
    key, the three title openings the form check requires, both kinds of finding, the signs a
    figure must keep, the reporting currency a code stands on, the limit on ``cites`` and the
    ledger's words, each as the check writes it; that a deck moves no value, so the method
    version stays; and the two tools that make the write and the read."""
    sixteen = _section(16)
    slides = " ".join(sixteen[sixteen.index("### 16.10") :].split())
    assert f"`{VERSION}`" in slides
    assert all(f"`{key}`" in slides for key in SLIDES)
    for model in (Bull, Bear, Thesis):
        assert f'"{model.opening} "' in slides, model.opening
    assert f"`{WRONG_FORM}`" in slides and f"`{NOT_THE_REPORTS}`" in slides
    for words in (
        "the method version does not change for it",
        "`+0.7%` does not stand on the report's `−0.7%`",
        "A figure written with no sign is compared by its size",
        (
            "or on a plain amount with none where the code is the reporting currency of the"
            " report's snapshot and that currency is not the US dollar"
        ),
        "a document with `cites` is refused with one sentence",
        '"rejected: <n> findings"',
        '"slides of <mode> revision <n>"',
        "It calls no model, and no vendor but for the quarter by segment (below).",
        "`hasSlides`",
        # the two tools, as the other subsections of section 16 name theirs
        "the tool `slides_submit(report_id, fields, cites?)`",
        "the tool `slides(report_id)`",
        # the risks slide's rows and the valuation slide's inputs, as the check holds them
        "a criterion the slide shows (all the report's up to six, the ones `criteria` names beyond)",
        "at its entry in `criteria` where it is named there, else at `risks.criteria`",
        (
            "the slide holds 5 inputs under a bridge of up to four changes (two rows), 4 under five"
            " to eight, 3 under nine to twelve and 2 from thirteen on"
        ),
        # the kill criteria the slide shows and the check takes, the parts a deck may leave out,
        # and the footnotes' order (the acceptance's corrections, 2026-12-18)
        (
            "and the company's others recorded at or before the report and not retired at or"
            " before it, the set the read draws too"
        ),
        "the outlook `move` and `move_note`",
        "with `growth_of` (`earnings` or `revenue`, the growth they are of) given with them alone",
        (
            "a cite in the number's own unit word, percentage points (`points`, `pp`, `percentage"
            " points`) or percent (`%`)"
        ),
        "one of the deck's own cites before the others; one signed as the number is",
        (
            "The financial record and The last quarter's chart are the exceptions: both draw from"
            " the statements on file at the read, since the store keeps no statements by snapshot"
        ),
        "The financial record draws the fiscal years that ended by the data date.",
        # the final review's corrections (2026-12-18): a + in words is a sign, and the answers'
        # order is the route's
        "a `+` written directly before a quantity read as its sign, as a figure field's is",
        (
            "Its answers, in this order: a 400 naming the field for a body whose `cites` is not a"
            " list of `{cite, ref, period?}`, since the body is read before the report; 404"
        ),
        "once the form passes, 400 with the one sentence of a document with `cites` on a report",
        # the founder's look at the outlook slide (2026-12-18): an outlook row's two rules of form
        (
            "an outlook row's `before`, the earlier outlook, given on no row whose `step` is"
            ' First given ("First given has no earlier outlook: leave out before")'
        ),
        (
            "its `against`, the gap of the outlook to the analysts' average, a figure in percent or"
            " in percentage points"
        ),
    ):
        assert words in slides, words
    assert "A leading `+` is ignored" not in slides


# The finding of a filing report of the last quarter that FMP does not hold, as the server words it
# for a third quarter and for a fourth whose annual report and third quarter's report it lacks.
MISSING_REPORTS = (
    missing(Quarter(2026, "Q3", date(2026, 6, 30), "2026-Q3", "Q3 26", None), [(2026, "Q3")]),
    missing(
        Quarter(2026, "Q4", date(2026, 9, 30), "2026-Q4", "Q4 26", None),
        [(2026, "FY"), (2026, "Q3")],
    ),
)


def test_16_10_states_the_quarter_by_segment_as_built() -> None:
    """Spec 2026-12-19 slides segments: 16.10 names the key in its place among fourteen slides and
    no longer reserves it; states the read of a figure (the column by its span and its date, the
    fourth quarter by subtraction, the head, the scale), the quarters taken, the word's rule at its
    thresholds, each finding of the map and of the fetch as the server words it, the fetch before
    the write's transaction, the table stored with the deck and served as stored, and the forms
    in which a text states a figure of the table."""
    slides = " ".join(_section(16)[_section(16).index("### 16.10") :].split())
    assert "up to fourteen slides" in slides and "thirteen slides" not in slides
    assert "reserved" not in slides
    # each rule of the series with its exceptions after it: the data date, the financial record
    # and The last quarter's chart, then the last day of The last quarter's chart
    assert (
        slides.index("the series to the snapshot's data date")
        < slides.index("The financial record and The last quarter's chart are the exceptions")
        < slides.index("The last quarter's chart draws")
    )
    keys = ", ".join(f"`{key}`" for key in SLIDES[:-1])
    assert f"{keys} and `{SLIDES[-1]}`" in slides  # the deck's order, `segments` sixth
    for what in (
        NO_REPORT,
        NO_FIGURE,
        NO_EARLIER_FIGURE,
        TWO_FIGURES,
        OUT_OF_RANGE,
        ABOVE_REVENUE,
        NOT_READ,
    ):
        assert f"`{what}`" in slides, what
    for sentence in (
        *MISSING_REPORTS,
        NO_QUARTER,
        NO_KEY,
        UNSERVED,
        BUSY_AGAIN,
        FAILED_AGAIN,
        LATE_AGAIN,
    ):
        assert f'"{sentence}"' in slides, sentence
    for words in (
        # the read of a figure in four parts
        f"each within {TOLERANCE_DAYS} days of the day, the room a year of 52 or 53 weeks needs",
        (
            "A fourth quarter's figure is the annual report's twelve months at the year's end less"
            " the third quarter report's nine months"
        ),
        "a head is a row with no figure whose label stands once among the sheet's rows with no figure",
        # the scale: the money's phrase, the money by the title's part, else the filing's
        "The scale is that of the sheet's own money's phrase in its title",
        (
            "A title may name its currency in a part ` - CODE (sign)`, three capital letters and"
            " the text in the parentheses, with no space"
        ),
        (
            "a part whose parenthesised text is a word of four or more plain letters is none"
            ' ("- NET (Details)"), and of several the last is the title\'s'
        ),
        "the part the most of the filing's titles name, the first named of a tie",
        (
            "the scale is that of the first phrase whose word is the money's sign or its code,"
            " without regard to case, and units where the title holds no phrase of it"
        ),
        (
            "Where no title of the filing names a currency, it is that of the first phrase whose"
            ' word is not "shares", never the shares\' ("shares in Thousands")'
        ),
        'A title can scale another unit before its money ("employee in Thousands, $ in Millions")',
        "with a finite number in the column wanted",
        # the quarters, the word and the store
        (
            "The last quarter's chart draws the stored periods that ended on or before the"
            " snapshot's last day"
        ),
        (
            "the later of its trailing period end and the date of its `shares_diluted` input, the"
            " period end of the newest quarterly row the snapshot read, or of the newest annual row"
            " where that quarterly row holds no count, or the data date where the snapshot holds"
            " neither"
        ),
        # the three causes of the fallback to a fiscal year (4.2), each in a clause
        (
            "a trailing figure that fell back to a fiscal year (4.2), where the stored quarters are"
            " not four in a row of 80 to 100 days, where a company that reports half-years has not"
            " its last two 170 to 195 days apart, or where one of those periods is in another"
            " currency than the newest annual statement, ends at that year's end"
        ),
        "The quarters are the newest stored quarter that ended on or before the snapshot's last day",
        "three at most; none where the newest stored period is no quarter",
        "Decelerating at a change of −1.5 points or less",
        "Accelerating at +1.5 points or more with a growth of 5% or more",
        f"{SEGMENT_ROWS} rows at most",
        "Before its transaction, on a connection that holds none",
        "in the column `segments` of its row (migration 017)",
        "the quarter by segment's part the table as stored, no filing read",
        "the quarter by segment's findings first",
        "`+1.5 percentage points`",
        (
            "or, for a revenue of the quarter by segment's table, which the check holds in units,"
            " at any rounding of it"
        ),
    ):
        assert words in slides, words


def test_section_17_names_the_quality_rank_s_measures() -> None:
    """Spec 2026-12-27 quality rank, 8.1, 8.2 and 12: section 17 names the rank's version, its
    five parts and the windows of its measures; section 11's row of the rank leads with its
    version, since eight tests read the last row that starts with "| 1." as the review method's."""
    section = _section(17)
    assert f"`{QUALITY_VERSION}`" in section
    for word in ("Returns", "Stability", "Cash conversion", "Dilution", "Safety"):
        assert word in section, word
    for number in (
        "The kept years are the last five",
        "over the last three kept years",
        "last ten fiscal years",
        "last three fiscal years",
        "five years before",
        "a rank needs all five",
    ):
        assert number in section, number
    assert f"`{QUALITY_VERSION}`" in _section(11)
    assert not any(
        line.startswith("| 1.") and QUALITY_VERSION in line for line in _section(11).splitlines()
    )


def test_the_method_states_version_2_s_windows_and_their_limits() -> None:
    """Spec 2026-12-27 quality windows, 2 and 5: section 11 has a row for the version that reads
    three and five kept years where version 1 read ten, and 17.6 names what the shorter windows
    leave: a fall in profit lifts the cash conversion, and more companies tie on the years above
    the hurdle."""
    [row] = [x for x in _section(11).splitlines() if x.startswith("| `fairband-quality/2`")]
    for words in ("the last three kept years", "the last five", "where version 1 read ten"):
        assert words in row, words
    assert "A row of version 1 is no row" in row
    limits = _section(17).split("### 17.6 Known limits")[1].split("### 17.7")[0]
    for words in (
        "A fall in profit lifts the Cash conversion",
        "each of their five years above the hurdle",
        "the top of its cycle",
    ):
        assert words in limits, words


def test_the_method_states_when_a_quality_ranking_is_made() -> None:
    """17.5 names the tables and the guard, and says that a revalue of every company makes no
    ranking before any universe, nor where the universe holds no company the mechanical method
    values (spec 2026-12-30 listed-only companies, 5.3), where ``rank_universe`` has no company to
    rank; section 11's row
    of the rank's version says the stage ranks the universe's companies under that rule (Task 8's
    review)."""
    section = _section(17)
    for words in (
        "`quality_rankings`",
        "`quality`",
        "A price refresh makes none",
        "only where a ranking of the current version is on file",
        (
            "A full refresh that ends `done` and a revalue of every company always make a ranking"
            " where the latest universe holds a company the mechanical method values. Before any"
            " universe there is no company to rank, so a revalue of every company makes none"
            " there, nor where the universe holds listed-only companies alone."
        ),
    ):
        assert words in section, words
    assert "**The Quality ranking**" in _section(10)
    [row] = [x for x in _section(11).splitlines() if x.startswith("| `fairband-quality/1`")]
    assert (
        "`quality`, ranks all companies of the universe after the value stage, under the rule of"
        " 17.5."
    ) in row


def test_section_17_names_the_ranking_s_numbers_and_the_five_reasons() -> None:
    section = _section(17)
    for failure in REASONS:
        assert failure in section, failure
    for number in ("5th", "95th", "three ranked companies or more", "100 ×"):
        assert number in section, number


# Fastenal's seven measures in 17.7 and on the Methodology page: the page's label, its figure and
# its rank, 17.7's measure, its figure and its rank with its count (plan Task 9, step 5).
FASTENAL_MEASURES = (
    (
        "Return on invested capital, three years",
        "29.0%",
        "88",
        "Return on capital",
        "29.0%",
        "87.54, 1,272 of 1,453",
    ),
    (
        "Gross profit ÷ total assets, three years",
        "73.5%",
        "98",
        "Gross profitability",
        "73.5%",
        "97.80, 1,421 of 1,453",
    ),
    (
        "Years above the 9.0% hurdle rate",
        "5 of 5",
        "100",
        "Years above the hurdle",
        "5 of 5",
        "100.00, 1,453 of 1,453",
    ),
    (
        "Standard deviation of the yearly return ÷ its average",
        "0.040",
        "96",
        "Relative spread",
        "0.040",
        "96.49, 1,402 of 1,453",
    ),
    (
        "Free cash flow after stock-based pay ÷ net income, ten years",
        "81.6%",
        "52",
        "Cash conversion",
        "81.6%",
        "51.89, 754 of 1,453",
    ),
    (
        "Change in the diluted share count, five years",
        "−0.09%",
        "53",
        "Share change",
        "−0.0009",
        "53.13, 772 of 1,453",
    ),
    (
        "Operating cash flow ÷ total debt, three years",
        "100%",
        "100",
        "Debt cover",
        "1.00",
        "100.00, 15 of the 15 of Industrial - Distribution",
    ),
)
# The five parts: the name, 17.7's rank and the page's.
FASTENAL_PARTS = (
    ("Returns", "96.70", "97"),
    ("Stability", "96.83", "97"),
    ("Cash conversion", "51.89", "52"),
    ("Dilution", "53.13", "53"),
    ("Safety", "100.00", "100"),
)


def _whole(rank: str) -> str:
    """A rank as the page shows it: the whole number, half up (17.3)."""
    return str(int(float(rank) + 0.5))


def test_17_7_s_worked_numbers_are_the_methodology_page_s() -> None:
    """Spec 2026-12-27 quality rank, 12, and spec 2026-12-27 quality windows, 8: 17.7 works
    Fastenal's rank from ranking 2 of the windows' acceptance copy of the live store, made on
    2026-12-27 from the store's facts of that day under ``fairband-quality/2`` with 1,453
    companies ranked, and the Methodology page's example shows the same figures. 17.7 gives a rank
    to two decimals with its count, and the page a rank as it shows every rank, the whole number
    half up, so each of the page's ranks is 17.7's rounded. The mean of the five parts is 79.7
    from 17.7's parts and 80 from the page's, and the Quality 91.12 is shown as 91."""
    section = _section(17)
    worked = section[section.index("### 17.7 Worked numbers") :]
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    example = page[page.index('<h3 class="heading">Worked example: Fastenal</h3>') :]
    example = example[: example.index("</section>")]
    assert "2026-12-27" in worked and f"`{QUALITY_VERSION}`" in worked
    assert "ranking 2 of a copy of the live store" in worked
    assert "27 Dec 2026" in example
    for words in (
        "26.3%, 28.8%, 29.3%, 28.4% and 29.3%",
        "−62.4% and 51.4%",
        "$3.49 billion",
        "$12.03 billion",
        "1,453",
        "3rd of 15 in Industrial - Distribution",
    ):
        assert words in worked, words
        assert words in example, words
    rows = [line for line in worked.splitlines() if line.startswith("| ")]
    for label, figure, rank, measure, own_figure, own_rank in FASTENAL_MEASURES:
        assert (
            f'<td class="body">{label}</td><td class="figure fb-num">{figure}</td>'
            f'<td class="figure fb-num">{rank}</td>'
        ) in example, label
        [row] = [x for x in rows if f"| {measure} | {own_figure}" in x]
        assert row.endswith(f"| {own_rank} |"), measure
        assert _whole(own_rank.split(",")[0]) == rank, measure
    parts = " + ".join(own for _, own, _ in FASTENAL_PARTS)
    assert f"({parts}) ÷ 5 = 79.7, ranks at 91.12, 1,324 of 1,453" in worked
    assert "The page shows the five parts as 97, 97, 52, 53 and 100" in worked
    for name, own, rank in FASTENAL_PARTS:
        assert _whole(own) == rank, name
        assert (
            f'<td class="body">{name}</td><td></td><td class="figure fb-num">{rank}</td>'
        ) in example, name
    assert "(87.54 + 97.80) ÷ 2 = 92.67: 96.70" in worked
    assert "(100.00 + 96.49) ÷ 2 = 98.25: 96.83" in worked
    assert '<td class="body">Average of the five parts</td><td class="figure fb-num">80</td>' in (
        example
    )
    assert '<td class="body">Quality</td><td></td><td class="figure fb-num">91</td>' in example
    assert "The five parts, 97, 97, 52, 53 and 100, average 80." in example
    # the page gives 17.7's count behind the return's rank, so a reader works the 88: 1,272 ÷
    # 1,453 = 87.54%
    count = FASTENAL_MEASURES[0][5].split(", ")[1].removesuffix(" of 1,453")
    assert (
        f"That return is at or above those of {count} of the 1,453 ranked companies, so it ranks"
        " 88."
    ) in example


# The Quality rank's sources as section 12 lists them (spec 2026-12-27 quality rank, 12): each
# one's entry on the Methodology page, its bracketed cite there, its authors or name, its title and
# its year, the last two ``None`` where section 12 gives none (the whole-branch review, 2026-12-27).
QUALITY_SOURCES = (
    (
        "src-qmj",
        "[Asness, Frazzini and Pedersen 2019]",
        "Asness, Frazzini and Pedersen",
        "Quality minus junk",
        "2019",
    ),
    (
        "src-novy-marx",
        "[Novy-Marx 2013]",
        "Novy-Marx",
        "The other side of value: the gross profitability premium",
        "2013",
    ),
    (
        "src-roic",
        "[McKinsey, Mauboussin and Morningstar]",
        "McKinsey, Mauboussin and Morningstar",
        None,
        None,
    ),
    ("src-msci", "[MSCI]", "MSCI's quality index method", None, None),
    (
        "src-buffett",
        "[Buffett 1986, 1992]",
        "Buffett's letters to Berkshire Hathaway shareholders of 1986 and 1992",
        None,
        None,
    ),
    (
        "src-pontiff",
        "[Pontiff and Woodgate 2008]",
        "Pontiff and Woodgate",
        "Share issuance and cross-sectional returns",
        "2008",
    ),
    (
        "src-daniel-titman",
        "[Daniel and Titman 2006]",
        "Daniel and Titman",
        "Market reactions to tangible and intangible information",
        "2006",
    ),
    ("src-ftse", "[FTSE Russell]", "FTSE Russell's ground rules", None, None),
)


def test_the_methodology_page_cites_section_12_s_sources_of_the_quality_rank() -> None:
    """Section 12's rows of the Quality rank, from "The Quality rank:" to its row of the choices
    that are Fairband's own, list eight sources; the Methodology page's section on the rank cites
    each in the page's form, ``[label]`` linked to its entry in the Sources list, and cites no
    other. Each entry gives the authors or name, the title and the year as section 12 gives them,
    in the page's form: authors, the title in curly quotes, the year in brackets. The section says
    in plain words that the periods, the 100% limit on cash conversion and the spread against the
    average are Fairband's own, with no source."""
    sources = _section(12)
    rows = sources[sources.index("| The Quality rank:") :]
    rows = rows[: rows.index("\n", rows.index("| The spread against the company's own mean"))]
    html = resources.files("fairband.web").joinpath("static", "methodology.html").read_text("utf-8")
    page = " ".join(html.split())
    section = page[page.index('<section id="quality">') :]
    section = section[: section.index("</section>")]
    listed = page[page.index('<section id="sources">') :]
    listed = listed[: listed.index("</section>")]
    for anchor, label, authors, title, year in QUALITY_SOURCES:
        if title is None:
            assert authors in rows, authors
            assert f'<li id="{anchor}">{authors}.' in listed, anchor
        else:
            assert f'{authors} ({year}), "{title}"' in rows, authors
            assert f'<li id="{anchor}">{authors}, “{title}” ({year}).' in listed, anchor
        assert f'<a class="app-cite" href="#methodology/{anchor}">{label}</a>' in section, label
    cited = set(re.findall(r'class="app-cite" href="#methodology/([^"]+)"', section))
    assert cited == {anchor for anchor, *_ in QUALITY_SOURCES}
    assert "ours, with no source" in rows
    assert (
        "Three choices are Fairband's own, with no source. They are the periods of ten, five and"
        " three years, the 100% limit on cash conversion, and dividing the variation by the"
        " average return."
    ) in section


def test_the_method_states_the_listed_only_rule() -> None:
    """Spec 2026-12-30 listed-only companies, 5.1 and 5.2, policy v21 under method 1.11: rule 4 of
    section 1 names the policy's two lists, says a listing of a listed-only industry is admitted
    with no method named, listed only, names the field ``valued_by`` and its value
    ``mechanical``, says what the manual lists mean and that a company's tickers carry its main
    ticker's method; 4.1 holds a row for each list; 11 ends with the row of policy v21 under
    method 1.11, saying no value moves."""
    assert METHOD_VERSION == "fairband-mechanical/1.11"
    one = " ".join(_section(1).split())
    for words in (
        "`excluded_industries`",
        "`listed_only_industries`",
        "listed only",
        "`valued_by`",
        "`mechanical`",
        "a symbol on both manual lists is excluded",
        "A company's tickers carry its main ticker's method",
        "Migration 019",
    ):
        assert words in one, words
    rule = next(x for x in _section(1).splitlines() if x.startswith("4. "))
    assert "Shell Companies (SPACs) alone" in rule
    assert "`Banks—Regional` is listed only while `Banking Software` is not" in rule
    four = _section(4)
    assert "| `universe.excluded_industries` | no |" in four
    assert "| `universe.listed_only_industries` | no |" in four
    rows = [x for x in _section(11).splitlines() if x.startswith("| ") and " | " in x]
    row = rows[-1]
    assert row.startswith("| policy v21, method 1.11 | 2026-12-30 | Listed-only companies (spec")
    for words in (
        "`excluded_industries` keeps Shell Companies alone",
        "`listed_only_industries`",
        "Migration 019 adds `companies.valued_by`",
        (
            "and forgets each main ticker whose newest full refresh started before migration 014"
            " was applied, where a full refresh has started since"
        ),
        "The method is unchanged at 1.11: no value moves.",
    ):
        assert words in row, words


def test_the_method_says_migration_019_forgets_014_s_guessed_main_tickers() -> None:
    """Spec 2026-12-30 listed-only companies: section 1's paragraph on the main ticker, after the
    sentences on the main ticker on file, says that migration 019 forgets a main ticker whose
    newest full refresh started before migration 014, where a full refresh has started since,
    which the next full refresh then rules as one not on file."""
    one = " ".join(_section(1).split())
    on_file = "was first read, and that no full refresh has admitted, is not on file."
    forgets = (
        "Migration 019 forgets a main ticker whose newest full refresh started before migration"
        " 014 was applied, where a full refresh has started since, a guess of that migration's"
        " fill that no full refresh under the share"
        " classes has ruled, so it is not on file and the next full refresh rules the company's"
        " main ticker by the default answer and the volume (spec 2026-12-30 listed-only"
        " companies)."
    )
    assert f"{on_file} {forgets}" in one


def test_the_method_names_the_mechanical_population() -> None:
    """Spec 2026-12-30 listed-only companies, 5.3: the four readers of the population take the
    companies the mechanical method values alone. 3.3 ranks no listed-only company in the
    deciles; 5a.4 takes none as a peer, from FMP's list or in the industry fallback; 4.9a's rule
    reads none, drafts it no class and leaves it out of the size its file's ``[meta]`` names; and
    17 ranks none, its row deleted by the ranking, as section 10's paragraph on the ranking says
    too."""
    text = " ".join(METHOD.read_text(encoding="utf-8").split())
    mechanical = "the companies the mechanical method values alone, the rows that name `mechanical`"
    readers = {
        ("### 3.3", "### 3.4"): (
            "A listed-only company is not ranked, so it moves no other company's decile"
        ),
        ("### 5a.4", "### 5a.5"): (
            "A listed-only company is no peer: it is dropped from the candidates as a company the"
            " universe does not list, and the industry fallback does not read it"
        ),
        ("### 4.9a", "### 4.10"): (
            "A listed-only company is not read, so it is drafted no class and counts in no group"
        ),
        ("### 17.5", "### 17.6"): (
            "A listed-only company has no rank: the ranking deletes the row it holds, as it"
            " deletes the row of a company that left the universe"
        ),
    }
    for (heading, end), words in readers.items():
        part = text[text.index(heading) : text.index(end)]
        assert mechanical in part, heading
        assert "(spec 2026-12-30 listed-only companies, 5.3)" in part, heading
        assert words in part, heading
    rule = text[text.index("### 4.9a") : text.index("### 4.10")]
    assert (
        "the size of the universe the file's `[meta]` names leaves it out: the size counts the"
        " companies the draft is made from"
    ) in rule
    assert "still counts it" not in rule
    ten = " ".join(_section(10).split())
    assert (
        "A full refresh that ends `done` and a revalue of every company rank every company of the"
        " latest universe that the mechanical method values."
    ) in ten


def test_the_method_states_the_no_method_refusal() -> None:
    """Spec 2026-12-30 listed-only companies, 5.5 and 5.6: section 9's first row is the refusal of
    a company whose row names no method, the engine's first of all; 5.1 puts it before every
    guard, under any override; section 3 says the classifier does not run for it; 17.5 says it
    writes no record; and section 10 says every refresh that values refuses it the same way, with
    no record of the Quality rank and no review, and that the calibration counts it apart."""
    reasons = [x for x in _section(9).splitlines() if x.startswith("| ")][1:]
    assert reasons[0] == (
        f"| {NO_METHOD} | the engine, first of all, for a company whose row names no method"
        " (section 1) |"
    )
    assert reasons[1] == "| no universe deciles yet | 3.3 |"
    text = " ".join(METHOD.read_text(encoding="utf-8").split())
    guards = text[text.index("### 5.1") : text.index("Before any route")]
    assert (
        f'First of all, a listed-only company, whose row names no method (section 1), is refused "'
        f'{NO_METHOD}", before the deciles are asked for and whatever its data'
    ) in guards
    assert "no override changes it, a `phase` override among them" in guards
    three = " ".join(_section(3).split())
    assert (
        "The classifier does not run for a listed-only company (section 1): the engine refuses it"
        f' first of all, "{NO_METHOD}" (5.1, section 9), so it has no phase, and it is not'
        " unclassified"
    ) in three
    record = text[text.index("- **The record.**") : text.index("- **The ranking.**")]
    assert "A listed-only company gets none, and the ranking deletes the row it held" in record
    ten = " ".join(_section(10).split())
    part = ten[ten.index("**A listed-only company**") :]
    for words in (
        "(spec 2026-12-30 listed-only companies, 5.5 and 5.6)",
        f'Every refresh that values (full, scoped, revalue) refuses it the same way, "{NO_METHOD}"',
        "It writes it no record of the Quality rank (17.5).",
        "the price the store holds",
        "a warning names the company and the fault",
        (
            "A listed-only company whose fetch fails reads the failure, as any company does"
            " (section 9), its item `failed` among the refresh's failed items."
        ),
        (
            "The calibration that a full refresh or a revalue of every company saves counts it"
            " apart, under `listed_only`, by the same universe row, whatever its snapshot's"
            " refusal reads, a failed fetch's among them: the companies, those valued, the"
            " refusals, the phases, the flagged count and the flags leave it out, and the"
            " universe's admitted companies hold it."
        ),
    ):
        assert words in part, words
    assert "counts among the refusals" not in part
    assert "reads each held review again (14.6), but a listed-only company's" in ten


def test_the_method_says_a_listed_only_company_shows_no_snapshot_a_method_made() -> None:
    """Spec 2026-12-30 listed-only companies, 5.5 and 5.8: section 10, after the sentence on the
    snapshot the screen reads, says that a listed-only company shows no Quality rank, and its
    latest snapshot only where a refresh writes it for such a company, and that any other reads
    as none on the row, in the detail and in the counts (``web.listed_only.as_shown``)."""
    ten = " ".join(_section(10).split())
    assert (
        "The screen reads the latest snapshot of each ticker. A listed-only company shows no"
        " Quality rank, and its latest snapshot only where that snapshot is one a refresh writes"
        f' for such a company, the refusal "{NO_METHOD}" or a failure of the refresh (section 9;'
        " spec 2026-12-30 listed-only companies, 5.5 and 5.8): any other, one a method made"
        " while the company was valued, which a full refresh stopped between its universe and its"
        " value stage leaves newest, reads as none on the Screen's row, in the detail and in the"
        " counts, as for an admitted company with no snapshot."
    ) in ten


def test_the_method_says_no_review_rests_on_a_listed_only_snapshot() -> None:
    """Spec 2026-12-30 listed-only companies, 5.5 and 5.7: section 10 says that no review rests on
    a listed-only company's snapshot by any path of any refresh, the price refresh and a failed
    fetch among them, that what it held stays on file, and that the universe row decides it; the
    price refresh's bullet, 14.6's carries, its reading again and its one way a refresh's review
    becomes the held one name the exception."""
    ten = " ".join(_section(10).split())
    part = ten[ten.index("**A listed-only company**") :]
    for words in (
        "No review rests on a snapshot of a listed-only company, by any path of any refresh",
        "a refresh that values follows its snapshot with no review",
        "a price refresh carries the held review onto none of its repriced snapshots",
        (
            "the refusal of a failed fetch neither carries the held review nor is written as its"
            " review, on the main ticker or a linked one"
        ),
        (
            "Nothing is dropped: its overrides and its held review stay on file, unread, and show"
            " again if it returns"
        ),
        (
            "The universe row decides it, the latest row of the main ticker, and not the"
            " snapshot's refusal"
        ),
    ):
        assert words in part, words
    assert (
        "The review the company holds is carried onto the repriced snapshot (14.6), but a"
        " listed-only company's (below);"
    ) in ten
    held = " ".join(_section(14).split())
    assert (
        "At every refresh that writes a snapshot, but a listed-only company's (section 10), the"
        " held review is carried onto each new snapshot as a `held` copy"
    ) in held
    assert (
        "A company the refresh cannot value has its held review carried onto its refusal snapshot,"
        " but a listed-only company (section 10):"
    ) in held
    assert (
        "A full or scoped refresh and a revalue also read the review again (spec 5.4), but a"
        " listed-only company's (section 10): after the drop tests below"
    ) in held
    assert (
        "Only a state no write of the API makes, an applied override with no held review, lets a"
        " refresh's review become the held one, so no override is hidden, but a listed-only"
        " company's, whose refresh writes no review and leaves the override on file, unread"
        " (section 10)."
    ) in held


def test_the_method_leaves_a_listed_only_company_out_of_the_counts_by_phase() -> None:
    """Spec 2026-12-30 listed-only companies, 5.8: in section 10, after the paragraph "A company
    counts once", which stays as it was, a paragraph says that the counts by phase leave a
    listed-only company out and that the groups by sector, industry and cap band count it as a
    row with no value."""
    assert (
        " holds it back while a work item of the company is claimed.\n\n"
        "The counts by phase, the Methodology page's and the Statistics view's, leave a"
        " listed-only company out (section 1; spec 2026-12-30 listed-only companies, 5.8), and the"
        " groups by sector, industry and cap band count it as a row with no value.\n"
    ) in _section(10)


def test_the_method_closes_research_for_a_listed_only_company() -> None:
    """Spec 2026-12-30 listed-only companies, 5.2 and 5.7: section 1 says no research record is
    written for a listed-only company, gives the 409 and the server's own sentence, names the
    writes refused and the three that stay open, and says an excluded row is not refused; its
    manual admission list names the linked ticker of a listed-only company as the exception, and
    its link values came with policy v20."""
    one = " ".join(_section(1).split())
    sentence = LISTED_ONLY.format(symbol="<SYMBOL>")
    for words in (
        (
            "No research record is written for a listed-only company (spec 2026-12-30 listed-only"
            " companies, 5.7)."
        ),
        f"refused with HTTP 409 and one sentence, `{sentence}`",
        "before any write or vendor call",
        "a secondary valuation, before its check of the moat row",
        "The Valuation tab's read and trial are refused the same way",
        (
            "Three writes stay open: the owner's notes, the watchlists and the portfolio's"
            " transactions."
        ),
        (
            "An excluded row and a ticker with no row are not listed only, and a write for either"
            " is taken."
        ),
        (
            "and so does a symbol on the manual admission list whatever its industry, unless it is"
            " a linked ticker of a listed-only company."
        ),
        "Policy v20 added the four values, none a setting.",
    ):
        assert words in one, words
