"""The Valuation tab's words (spec 2026-12-05 valuation tab, 6.2): each input's plain name and the
line under it, as the design's table writes them, the rows in the page's order, and a rule's
sentence in plain names."""

from fairband.engine.overrides import TAGS
from fairband.web.valuation_words import LINES, NAMES, RARE, ROWS, in_plain_names, name_of

# The design's table of 6.2, copied as written: each input's name and the line under it, the moat
# class under "moat"; a consensus step under its Mature Growth name.
TABLE = {
    "phase": ("Stage", "Picks the route the calculation takes."),
    "moat": ("Moat class", "Sets the runway years and the margin of safety."),
    "rate.required_return": ("Hurdle rate", "The yearly return an owner requires."),
    "rate.terminal_growth": ("Terminal growth", "Yearly growth after the runway ends."),
    "earnings.ntm": (
        "NTM earnings a share",
        "The analysts' earnings for the next twelve months.",
    ),
    "earnings.ntm_nri": (
        "One-time item in the estimates",
        "A one-time item inside the estimates. It comes off.",
    ),
    "earnings.cycle_gap": (
        "Mid-cycle correction",
        "Brings a cyclical company's earnings to mid-cycle.",
    ),
    "path.step_2": ("Earnings growth, year 2", "The analysts' growth of the year."),
    "path.step_3": ("Earnings growth, year 3", "The analysts' growth of the year."),
    "revenue.step_2": (
        "Revenue growth, year 2",
        "The analysts' revenue growth. The company pays for it.",
    ),
    "revenue.step_3": (
        "Revenue growth, year 3",
        "The analysts' revenue growth. The company pays for it.",
    ),
    "growth.belief": ("Long-term growth", "Yearly earnings growth after the analysts' years."),
    "return.runway": (
        "Return on new capital",
        "What the company earns on the money it keeps for growth.",
    ),
    "earnings.nri_gap": (
        "One-time items in the reported earnings",
        "One-time items a share, after tax. A net charge is negative.",
    ),
    "earnings.sbc": ("Stock pay, last twelve months", "The stock pay the calculation reads."),
    "earnings.sbc_basis": (
        "Stock pay in the estimates",
        "Whether the analysts' earnings include stock pay.",
    ),
    "shares.diluted": ("Diluted shares", "The share count the value is divided by."),
    "shares.committed": ("Committed shares", "Shares the company must still issue."),
    "value.outside": (
        "Value outside the business",
        "A stake or an asset for sale, a share, after tax.",
    ),
    "revenue.ntm": ("NTM revenue", "The analysts' revenue for the next twelve months."),
    "path.hold": (
        "Growth held after year 3",
        "The yearly revenue growth held after the analysts' years.",
    ),
    "margin.target": ("Target margin", "The operating margin the company grows into."),
    "capital.sales_to_capital": (
        "Sales to capital",
        "Revenue added for each dollar of new capital.",
    ),
    "decline.rate": ("Decline rate", "The yearly fall of the revenue."),
    "balance.debt": ("Debt", "The newest balance sheet's debt."),
    "balance.cash": ("Cash", "The newest balance sheet's cash."),
    "balance.minority": (
        "Minority interest",
        "The share of the subsidiaries that outside owners hold.",
    ),
}
# Every input of the tab: each tag of TAGS but the moat class, which is the moat table's, and the
# class itself under "moat".
INPUTS = sorted([*(tag for tag in TAGS if tag != "moat.class"), "moat"])


def test_every_input_has_the_design_s_name_and_line() -> None:
    assert sorted(TABLE) == INPUTS
    assert {tag: (NAMES[tag], LINES[tag]) for tag in INPUTS} == TABLE
    assert RARE == {"earnings.nri_gap", "earnings.sbc", "earnings.sbc_basis"}


def test_the_rows_hold_each_input_once_with_the_stage_first() -> None:
    """The page's order (6.2): Company, the two rates, then the route's groups in the method's
    step order; the three rare corrections close the earnings."""
    tags = [tag for tag, _ in ROWS]
    assert sorted(tags) == INPUTS and len(tags) == len(set(tags))
    assert ROWS[:4] == (
        ("phase", "Company"),
        ("moat", "Company"),
        ("rate.required_return", "Rates"),
        ("rate.terminal_growth", "Rates"),
    )
    earnings = [tag for tag, group in ROWS if group == "Earnings"]
    assert earnings == [
        "earnings.ntm",
        "earnings.ntm_nri",
        "earnings.cycle_gap",
        "earnings.nri_gap",
        "earnings.sbc",
        "earnings.sbc_basis",
    ]
    groups = list(dict.fromkeys(group for _, group in ROWS))
    assert groups == [
        "Company",
        "Rates",
        "Earnings",
        "Revenue, next twelve months",
        "Growth",
        "Margin and capital",
        "Return",
        "Balance sheet",
        "Shares and value outside the business",
    ]


def test_a_consensus_step_is_named_by_the_route() -> None:
    assert name_of("path.step_2", "mature-growth") == "Earnings growth, year 2"
    assert name_of("path.step_3", "mature-growth") == "Earnings growth, year 3"
    for route in ("revenue-growth", "decline"):
        assert name_of("path.step_2", route) == "Revenue growth, year 2"
        assert name_of("path.step_3", route) == "Revenue growth, year 3"
    assert name_of("growth.belief", "decline") == "Long-term growth"
    assert name_of("required_return", "mature-growth") == "required_return"  # no name


def test_a_rule_s_sentence_reads_in_plain_names() -> None:
    assert (
        in_plain_names("growth.belief takes −20% to 60%", "mature-growth")
        == "Long-term growth takes −20% to 60%"
    )
    assert (
        in_plain_names("the Mature Stable route does not read growth.belief", "mature-stable")
        == "the Mature Stable route does not read Long-term growth"
    )
    # a tag that begins a longer one is not replaced inside it
    assert (
        in_plain_names("earnings.sbc_basis takes includes or excludes", "mature-growth")
        == "Stock pay in the estimates takes includes or excludes"
    )
    assert (
        in_plain_names("path.step_2 takes −80% to 300%", "revenue-growth")
        == "Revenue growth, year 2 takes −80% to 300%"
    )
    # the stage as the rule's subject, and not "phase" as a word of the sentence
    assert (
        in_plain_names("phase takes Start-up or Decline", None) == "Stage takes Start-up or Decline"
    )
    assert (
        in_plain_names("an unclassified row reads no growth.belief: set its phase first", None)
        == "an unclassified row reads no Long-term growth: set its phase first"
    )
    assert in_plain_names("r is a locked input: the hurdle rate", None) == (
        "r is a locked input: the hurdle rate"
    )
