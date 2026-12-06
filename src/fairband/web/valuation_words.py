"""The Valuation tab's words (spec 2026-12-05 valuation tab, 6.2): each input's plain name and the
line under it, the rows in the page's order with their groups, and a rule's sentence in plain
names.

The tab names an input by its plain name and keeps its tag for the row's hover, and its bridge
names a line the same way; the bridge elsewhere, the reports and the agents' tools keep the labels
of method 14.5 (``overrides.LABELS``). ``NAMES`` and ``LINES`` hold the design's table as written,
by tag, the moat class under ``"moat"``, since the class is the moat table's and no override
(5.6). The two consensus steps are earnings growth on Mature Growth and revenue growth on every
other route (``name_of``); ``NAMES`` holds their Mature Growth names.

``ROWS`` is the page's order, each row with its group: Company (the Stage and the Moat class),
Rates, then the route's groups in the method's step order, the three rare corrections of the
earnings (``RARE``), which stand behind one closed line, last among the earnings. The Earnings
group is titled "Earnings, next twelve months" on Mature Growth, which reads the analysts'
earnings, and "Earnings" on any other route (``group_title``).
"""

import re

from fairband.engine.overrides import TAGS
from fairband.engine.types import Route

ROWS: tuple[tuple[str, str], ...] = (
    ("phase", "Company"),
    ("moat", "Company"),
    ("rate.required_return", "Rates"),
    ("rate.terminal_growth", "Rates"),
    ("earnings.ntm", "Earnings"),
    ("earnings.ntm_nri", "Earnings"),
    ("earnings.cycle_gap", "Earnings"),
    ("earnings.nri_gap", "Earnings"),
    ("earnings.sbc", "Earnings"),
    ("earnings.sbc_basis", "Earnings"),
    ("revenue.ntm", "Revenue, next twelve months"),
    ("path.step_2", "Growth"),
    ("path.step_3", "Growth"),
    ("revenue.step_2", "Growth"),
    ("revenue.step_3", "Growth"),
    ("path.hold", "Growth"),
    ("growth.belief", "Growth"),
    ("decline.rate", "Growth"),
    ("margin.target", "Margin and capital"),
    ("capital.sales_to_capital", "Margin and capital"),
    ("return.runway", "Return"),
    ("balance.debt", "Balance sheet"),
    ("balance.cash", "Balance sheet"),
    ("balance.minority", "Balance sheet"),
    ("shares.diluted", "Shares and value outside the business"),
    ("shares.committed", "Shares and value outside the business"),
    ("value.outside", "Shares and value outside the business"),
)

NAMES: dict[str, str] = {
    "phase": "Stage",
    "moat": "Moat class",
    "rate.required_return": "Hurdle rate",
    "rate.terminal_growth": "Terminal growth",
    "earnings.ntm": "NTM earnings a share",
    "earnings.ntm_nri": "One-time item in the estimates",
    "earnings.cycle_gap": "Mid-cycle correction",
    "path.step_2": "Earnings growth, year 2",
    "path.step_3": "Earnings growth, year 3",
    "revenue.step_2": "Revenue growth, year 2",
    "revenue.step_3": "Revenue growth, year 3",
    "growth.belief": "Long-term growth",
    "return.runway": "Return on new capital",
    "earnings.nri_gap": "One-time items in the reported earnings",
    "earnings.sbc": "Stock pay, last twelve months",
    "earnings.sbc_basis": "Stock pay in the estimates",
    "shares.diluted": "Diluted shares",
    "shares.committed": "Committed shares",
    "value.outside": "Value outside the business",
    "revenue.ntm": "NTM revenue",
    "path.hold": "Growth held after year 3",
    "margin.target": "Target margin",
    "capital.sales_to_capital": "Sales to capital",
    "decline.rate": "Decline rate",
    "balance.debt": "Debt",
    "balance.cash": "Cash",
    "balance.minority": "Minority interest",
}

_STEP_LINE = "The analysts' growth of the year."
_REVENUE_STEP_LINE = "The analysts' revenue growth. The company pays for it."
LINES: dict[str, str] = {
    "phase": "Picks the route the calculation takes.",
    "moat": "Sets the runway years and the margin of safety.",
    "rate.required_return": "The yearly return an owner requires.",
    "rate.terminal_growth": "Yearly growth after the runway ends.",
    "earnings.ntm": "The analysts' earnings for the next twelve months.",
    "earnings.ntm_nri": "A one-time item inside the estimates. It comes off.",
    "earnings.cycle_gap": "Brings a cyclical company's earnings to mid-cycle.",
    "path.step_2": _STEP_LINE,
    "path.step_3": _STEP_LINE,
    "revenue.step_2": _REVENUE_STEP_LINE,
    "revenue.step_3": _REVENUE_STEP_LINE,
    "growth.belief": "Yearly earnings growth after the analysts' years.",
    "return.runway": "What the company earns on the money it keeps for growth.",
    "earnings.nri_gap": "One-time items a share, after tax. A net charge is negative.",
    "earnings.sbc": "The stock pay the calculation reads.",
    "earnings.sbc_basis": "Whether the analysts' earnings include stock pay.",
    "shares.diluted": "The share count the value is divided by.",
    "shares.committed": "Shares the company must still issue.",
    "value.outside": "A stake or an asset for sale, a share, after tax.",
    "revenue.ntm": "The analysts' revenue for the next twelve months.",
    "path.hold": "The yearly revenue growth held after the analysts' years.",
    "margin.target": "The operating margin the company grows into.",
    "capital.sales_to_capital": "Revenue added for each dollar of new capital.",
    "decline.rate": "The yearly fall of the revenue.",
    "balance.debt": "The newest balance sheet's debt.",
    "balance.cash": "The newest balance sheet's cash.",
    "balance.minority": "The share of the subsidiaries that outside owners hold.",
}

RARE: frozenset[str] = frozenset({"earnings.nri_gap", "earnings.sbc", "earnings.sbc_basis"})
PAIR = "The hurdle rate stays above the terminal growth"

_EARNINGS = "Earnings"
_NEXT_TWELVE_MONTHS = "Earnings, next twelve months"
# The consensus steps' names on every route but Mature Growth, whose earnings path reads them.
_REVENUE_STEPS = {"path.step_2": "Revenue growth, year 2", "path.step_3": "Revenue growth, year 3"}
# A tag in a rule's sentence: each dotted tag, the longest first, standing alone, so neither a
# longer tag it begins (``earnings.sbc`` of ``earnings.sbc_basis``) nor a word is read as one, a
# full stop after it ending the sentence; and the stage as the rule's subject, "phase takes ...",
# never the word of "set its phase first".
_TAG = re.compile(
    "|".join(
        rf"(?<![\w.]){re.escape(tag)}(?!\w|\.\w)"
        for tag in sorted((t for t in TAGS if "." in t), key=len, reverse=True)
    )
    + r"|^phase(?= takes )"
)


def name_of(tag: str, route: Route | None) -> str:
    """The input's plain name on ``route``: `path.step_2` and `path.step_3` read "Earnings
    growth, year 2" and "year 3" on Mature Growth and "Revenue growth, year 2" and "year 3" on
    every other route; a tag with no name reads as itself."""
    if tag in _REVENUE_STEPS and route is not None and route != "mature-growth":
        return _REVENUE_STEPS[tag]
    return NAMES.get(tag, tag)


def in_plain_names(message: str, route: Route | None) -> str:
    """A rule's sentence with each tag in it replaced by its plain name: "Long-term growth
    takes −20% to 60%", "the Mature Stable route does not read Long-term growth"."""
    return _TAG.sub(lambda found: name_of(found.group(), route), message)


def group_title(group: str, route: Route | None) -> str:
    """The title of the rows' ``group`` on ``route``: the Earnings rows' "Earnings, next twelve
    months" on Mature Growth; every other group's its own name."""
    return _NEXT_TWELVE_MONTHS if group == _EARNINGS and route == "mature-growth" else group
