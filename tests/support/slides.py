"""The slide tests' fields documents (spec 2026-12-17 slides view, 10), synthetic: ``deck``, the
smallest a deck may be, every optional field left out, and ``worst``, the worst case the limits
allow, every field given and at its limit but the business slide's note, which the page's tests
draw. Every figure of both is ``$150.00``, the price a report on the tests' AAPL cites, but the
worst case's outlook: its earlier outlooks, each a range at its limit of 24 characters
(``EARLIER``), and its gaps to the analysts' average, in percent (``GAP``) and one in points
(``GAP_POINTS``). Neither holds the quarter by segment, ``segments``, an optional slide whose map
``segments_fields`` gives."""

from typing import Any

from fairband.reports.slides import MOAT_SOURCES, VERSION

FIGURE = "$150.00"
RANGE = f"{FIGURE} to {FIGURE}"
# An outlook's earlier outlook at its limit of 24 characters, which tidying does not shorten.
EARLIER = "$2,280 to $2,320 million"
# An outlook's gap to the analysts' average, a figure in percent with its sign, and one in points,
# as a margin's is, the wider form.
GAP = "−12.5%"
GAP_POINTS = "+12.5 points"
# The figure fields the smallest deck fills, ``[*]`` each item of a list: a line's ``growth`` and
# the outlook's ``move`` are optional, and left out.
FIGURES: dict[str, str] = dict.fromkeys(
    (
        "business.total",
        "business.groups[*].revenue",
        "business.groups[*].items[*].revenue",
        "quarter.rows[*].now",
        "quarter.rows[*].before",
        "thesis.model[*].figure",
        "valuation.inputs[*].figure",
    ),
    FIGURE,
)


def deck(**slides: Any) -> dict[str, Any]:
    """The smallest fields document: every required slide at its lowest counts, no optional field,
    no ``outlook`` and no ``claims``; its only numbers ``$150.00`` in ``call.thesis`` and the
    fields ``FIGURES`` names. A keyword replaces a slide; ``None`` removes it."""
    fields: dict[str, Any] = {
        "version": VERSION,
        "call": {
            "title": "The shares are fairly priced: a hold.",
            "thesis": f"The price of {FIGURE} sits inside the fair band.",
            "reasons_for": ["Sales grow each year.", "Margins hold.", "Debt is low."],
            "main_risks": ["Demand slows.", "Costs rise.", "A rival cuts its prices."],
        },
        "business": {
            "title": "One line makes all of the revenue.",
            "period": "The last fiscal year",
            "total": FIGURES["business.total"],
            "groups": [
                {
                    "name": "Products",
                    "revenue": FIGURES["business.groups[*].revenue"],
                    "items": [
                        {
                            "name": "Widgets",
                            "revenue": FIGURES["business.groups[*].items[*].revenue"],
                            "driver": "More units sold.",
                        }
                    ],
                }
            ],
        },
        "moat": {
            "title": "A narrow moat, from the cost of switching.",
            "sources": {source: {"strength": 1, "text": "Weak."} for source in MOAT_SOURCES},
            "decision": "The rating stays narrow.",
            "phase": "A mature business that still grows.",
        },
        "financials": {"title": "Margins held while sales grew."},
        "quarter": {
            "title": "The quarter met expectations.",
            "period": "The last quarter",
            "rows": [
                {
                    "name": name,
                    "now": FIGURES["quarter.rows[*].now"],
                    "before": FIGURES["quarter.rows[*].before"],
                }
                for name in ("Revenue", "Earnings a share")
            ],
        },
        "bull": {
            "title": "The bull case: demand outlasts the cycle.",
            "points": [
                {"head": "Demand", "text": "Orders keep coming."},
                {"head": "Pricing", "text": "Prices hold."},
            ],
        },
        "bear": {
            "title": "The bear case: the cycle turns.",
            "points": [
                {"head": "Orders", "text": "Orders slow."},
                {"head": "Costs", "text": "Costs rise."},
            ],
        },
        "thesis": {
            "title": "The thesis: the price asks for what the business delivers.",
            "model": [
                {
                    "judgment": judgment,
                    "takes": "The model keeps it.",
                    "figure": FIGURES["thesis.model[*].figure"],
                    "label": label,
                }
                for judgment, label in (("Growth holds", "Revenue"), ("Margins hold", "Earnings"))
            ],
            "proved_wrong": "Sales fall two quarters in a row.",
        },
        "valuation": {
            "title": "The value sits below the price.",
            "inputs": [
                {"name": name, "figure": FIGURES["valuation.inputs[*].figure"]}
                for name in ("Revenue", "Earnings")
            ],
        },
        "price": {"title": "The price is above the value."},
        "risks": {
            "title": "Two risks would change the call.",
            "risks": [
                {"head": "Demand", "text": "Demand could fall."},
                {"head": "Costs", "text": "Costs could rise."},
            ],
        },
    }
    for key, slide in slides.items():
        if slide is None:
            fields.pop(key, None)
        else:
            fields[key] = slide
    return fields


def segments_fields() -> dict[str, Any]:
    """A map of the quarter by segment (spec 2026-12-19 slides segments, 7), its labels invented:
    two groups, the first with its own revenue's row and its profit's, and its first line under a
    head as the quarterly report writes it and as the annual report does; three lines in all, the
    last marked changed; one note. Its title and its note hold no number."""
    return {
        "title": "Design tools grew faster while support slowed.",
        "groups": [
            {
                "name": "Tools",
                "revenue": {"row": "Revenues", "heads": ["Tools segment"]},
                "profit": {"row": "Operating income", "heads": ["Tools segment"]},
                "lines": [
                    {
                        "name": "Design tools",
                        "row": "Design",
                        "heads": ["Revenue by product", "Revenues by product line"],
                    },
                    {"name": "Build tools", "row": "Build"},
                ],
            },
            {
                "name": "Services",
                "lines": [
                    {
                        "name": "Support",
                        "row": "Support services",
                        "sheet": "Segment information",
                        "changed": True,
                    }
                ],
            },
        ],
        "notes": [{"name": "Support", "text": "Support took in the training business this year."}],
    }


def outlook_with(range_text: str, **fields: Any) -> dict[str, Any]:
    """The smallest ``outlook``, its first row's ``range`` the text given, its ``step`` Raised,
    with no move on the next trading day; a keyword sets another field of the row (``before``,
    ``against``, ``step``)."""
    row = {"name": "Revenue", "range": range_text, "step": "Raised"} | fields
    return {
        "title": "Management raised its outlook.",
        "groups": [{"name": "The next quarter", "rows": [row]}],
    }


def worst() -> dict[str, Any]:
    """The worst case the limits allow: every slide but ``segments`` and every optional field
    given, every count at its most, every text at its limit in words of five letters, every figure
    ``$150.00`` but the outlook's earlier outlooks and gaps, and every field that takes a range a
    range of two; five claims, two Accepted, two Held open and one Rejected; the outlook's six
    rows, four and two, of each of the four steps, each with its gap to the analysts' average
    (``GAP``, the last row's ``GAP_POINTS``) and each but the one first given with its earlier
    outlook at its limit (``EARLIER``); two waits, each a day; five inputs, the most the valuation
    slide holds under a bridge of four changes or fewer (``inputs_room``); the price's growth of
    earnings, the longer of its row's two names; six kill criteria, ids 1 to 6, the most the risks
    slide holds. The bull, the bear and the thesis titles hold their openings within the 125. The
    business slide is the tallest its 13 rows allow by the Slides view's measure (spec 2026-12-17
    slides view, 10): two groups of 4 and 3 lines, each with its growth, and three facts, 13 rows,
    and no note, the one optional field left out."""

    def lines(count: int) -> list[dict[str, Any]]:
        line = {"name": _words(32), "revenue": FIGURE, "growth": FIGURE, "driver": _words(85)}
        return [dict(line) for _ in range(count)]

    def points(count: int) -> list[dict[str, Any]]:
        return [
            {
                "head": _words(50),
                "text": _words(175),
                "proof": [{"figure": RANGE, "label": _words(40)} for _ in range(2)],
            }
            for _ in range(count)
        ]

    steps = ("Raised", "Held", "Cut", "First given", "Raised", "Held")
    rows = [
        {"name": _words(24), "range": RANGE, "step": s}
        | ({} if s == "First given" else {"before": EARLIER})
        | {"against": GAP_POINTS if i == len(steps) - 1 else GAP}
        for i, s in enumerate(steps)
    ]
    positions = ("Accepted", "Accepted", "Held open", "Held open", "Rejected")
    slides: dict[str, dict[str, Any]] = {
        "call": {
            "thesis": _words(320),
            "reasons_for": [_words(110) for _ in range(3)],
            "main_risks": [_words(110) for _ in range(3)],
            "needs": _words(150),
        },
        "business": {
            "period": _words(20),
            "total": FIGURE,
            "groups": [
                {"name": _words(30), "revenue": FIGURE, "line": _words(60), "items": lines(n)}
                for n in (4, 3)
            ],
            "facts": [{"figure": FIGURE, "label": _words(75)} for _ in range(3)],
        },
        "moat": {
            "sources": {
                source: {"strength": strength, "text": _words(150)}
                for source, strength in zip(MOAT_SOURCES, (3, 2, 1, 3, 2), strict=True)
            },
            "decision": _words(220),
            "sets": [{"figure": FIGURE, "label": _words(30)} for _ in range(3)],
            "phase": _words(180),
        },
        "financials": {},
        "quarter": {
            "period": _words(70),
            "rows": [
                {
                    "name": _words(20),
                    "now": FIGURE,
                    "before": FIGURE,
                    "change": FIGURE,
                    "estimate": FIGURE,
                    "surprise": FIGURE,
                }
                for _ in range(5)
            ],
        },
        "outlook": {
            "groups": [
                {"name": _words(32), "rows": rows[:4]},
                {"name": _words(32), "rows": rows[4:]},
            ],
            "feeds": _words(130),
            "move": FIGURE,
            "move_note": _words(100),
            "positives": [_words(40) for _ in range(3)],
            "negatives": [_words(40) for _ in range(3)],
        },
        "claims": {
            "frame": _words(130),
            "rows": [
                {
                    "position": position,
                    "strength": strength,
                    "claim": _words(80),
                    "shows": _words(95),
                    "test": _words(80),
                }
                for position, strength in zip(positions, (3, 2, 2, 1, 1), strict=True)
            ],
        },
        "bull": {"points": points(4)},
        "bear": {"points": points(5)},
        "thesis": {
            "model": [
                {
                    "judgment": _words(45),
                    "takes": _words(115),
                    "figure": FIGURE,
                    "label": _words(65),
                }
                for _ in range(5)
            ],
            "waits": [{"date": day, "what": _words(80)} for day in ("2027-02-25", "2027-11-25")],
            "to_buy": _words(90),
            "proved_wrong": _words(90),
        },
        "valuation": {
            "inputs": [{"name": _words(52), "figure": FIGURE} for _ in range(5)],
            "bridge_note": _words(85),
            "grid_note": _words(70),
            "moats": [{"figure": FIGURE, "label": _words(30)} for _ in range(2)],
        },
        "price": {
            "needs": FIGURE,
            "assumes": FIGURE,
            "growth_of": "earnings",
            "year": [{"label": _words(40), "figure": RANGE} for _ in range(5)],
        },
        "risks": {
            "risks": [{"head": _words(32), "text": _words(125)} for _ in range(4)],
            "criteria": [
                {"id": i, "event": _words(85), "latest": FIGURE, "latest_label": _words(24)}
                for i in range(1, 7)
            ],
        },
    }
    openings = {"bull": "The bull case: ", "bear": "The bear case: ", "thesis": "The thesis: "}

    def title(key: str) -> str:
        opening = openings.get(key, "")
        return opening + _words(125 - len(opening))

    titled = {key: {"title": title(key)} | slide for key, slide in slides.items()}
    return {"version": VERSION} | titled


def _words(limit: int) -> str:
    """A text of ``limit`` characters in words of five letters, the last cut at the limit."""
    text = "W" + ("words " * limit)[1:limit]
    return text[:-1] + "." if text.endswith(" ") else text
