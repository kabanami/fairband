"""The Slides view's answers (spec 2026-12-17 slides view, 12 and 13), which the page's tests hand
its script: the deck's read, ``GET /api/reports/{id}/slides``, of report 7 on an invented company,
Nova Works Inc. (``NOVA``), in the shape ``web/slides_page.py``'s ``deck_json`` answers it, key for
key, and the Research tab's answer with ``hasSlides`` on each revision.

- ``answer``: the thirteen slides on the fields of ``support.slides.worst()``, four of its texts
  rewritten at the same length so that ``notes`` holds a footnote of each kind the read keys one
  by: a quantity of words as the number check reads it (``$2,310 million``, ``12.5%``), a figure
  field's whole figure (``$990.00``) and a range's first figure written with the second's scale
  word (``$2,310 million`` of ``$2,310 to $2,340 million``). The business slide's revenues differ
  and add up, each as long as ``worst()``'s: lines of $100.00 to $210.00, groups of $560.00 and
  $430.00 and a total of $990.00, so its shares, which ``slides_page.shares`` computes from them,
  differ; each quarter's row has a change of +12.50% and a surprise of −12.50%, one of each
  direction. Every server part is filled with invented figures: a value of $120 a share, reviewed
  from a mechanical $126.50, against a price of $100, so the price is 0.83 times the value; the
  levels $84, $108, $132 and $162; a forward P/E of 20 at the price and 24 at the value, 21.6 and
  26.4 at the fair band's ends, a trailing P/E of 25 and 30; five fiscal years, 2021 to 2025, and
  eight quarters, Q4 2024 to Q3 2026, the last but one a loss; a bridge of one line, the moat from
  Wide to Narrow; a grid of five by five, the most the engine reads, the pair in force in its
  middle; the price against the band by quarter, the band from Q3 2025; 120 months of the trailing
  P/E, two of them gaps, and its average; the six kill criteria of ``worst()``'s ids 1 to 6, one
  with a percent threshold, one with an amount, one with a price a share, one with a multiple, one
  triggered; the first's event opens with the words the risks slide's test reads. A keyword
  replaces a slide's server part by its key.
- ``segments_slide``: the quarter by segment (spec 2026-12-19 slides segments, 6), sixth, its
  part the table the write stores (``reports.segments.table`` with ``currency``) over Q3 26, Q4 26
  and Q1 27: a group with its revenue and its operating margin, its lines Accelerating,
  Decelerating and Steady, the first's oldest growth a round +9%, and a group with neither, its
  lines Declining, one marked changed, its fourth quarter a dash, and one whose growth of the
  fourth quarter is missing, so it has no change and no word; one note. ``answer_with_segments``:
  ``answer`` with that slide sixth, the fourteen slides, the later ones a number on.
- ``small``: the eleven slides of ``support.slides.deck()``, no outlook, no claims and no optional
  field (a line's growth, what would lead to a buy), numbered 1 to 11, on the same server parts.
- ``refused``: ``answer`` on a refused snapshot: no value, no levels, no multiple, no bridge, no
  grid and no P/E series; the price, the statements and the kill criteria stay.
- ``research``: the tab's answer of ``support.research_answers`` (LFOX) with its shown report's
  id ``shown`` and ``hasSlides`` on each revision.
- ``detail``: the company's detail as ``support.page_answers`` writes it, its company NOVA, Nova
  Works Inc., in US dollars and no ADR, as a slide's foot names it.

Every company, figure and sentence is invented: no vendor data and no report on file."""

import copy
from typing import Any

from fairband.reports.slides import NAMES, SLIDES, VERSION
from fairband.web.slides_page import shares
from support import page_answers, research_answers
from support.slides import deck, worst

SYMBOL = "NOVA"
NAME = "Nova Works Inc."
REPORT_ID = 7
CREATED = "2026-11-22T14:05:00+00:00"
AGENT = {"principal": "agent", "actor": "claude-opus-5-5", "client": "claude-code/2.1"}

REPORT: dict[str, Any] = {
    "id": REPORT_ID,
    "symbol": SYMBOL,
    "revision": 2,
    "mode": "full report",
    "stance": "hold",
    "reusesFullReportOf": None,
    "snapshotId": 40,
    "reviewId": 9,
    "secondaryId": None,
    "workItemId": None,
    **AGENT,
    "createdAt": CREATED,
}

# The texts ``answer`` writes over ``worst()``'s, each at the length of the one it replaces.
_THESIS = (
    "Revenue rose 12.5% to $2,310 million in the year and the operating margin held at 21.0%, "
    "so the value of $120 a share stands above the price of $100. "
)
_RANGE = "$2,310 to $2,340 million"
# The short form of the first kill criterion's event, which its row on the risks slide reads.
_EVENT = "Growth falls below the line. "
# The business slide's revenues, each as long as ``worst()``'s "$150.00": the total, and each
# group's with its lines', the lines adding up to their group and the groups to the total.
_TOTAL = "$990.00"
_REVENUES = (
    ("$560.00", ("$210.00", "$130.00", "$115.00", "$105.00")),
    ("$430.00", ("$185.00", "$145.00", "$100.00")),
)
_FOOTNOTES = {
    "revenue": "[4] FMP income statement, revenue, fiscal 2025",
    "growth": "[5] derived: revenue growth, fiscal 2025",
    "margin": "[6] FMP income statement, operating margin, fiscal 2025",
    "value": "[1] review 9, the reviewed value",
    "price": "[2] snapshot 40, the price, priced 20 Nov 2026",
    "guided": "[9] the call of 30 Oct 2026, management's revenue guidance",
    "total": "[3] the 10-K for fiscal 2025, revenue by segment",
}
NOTES: dict[str, dict[str, str]] = {
    "call.thesis": {
        "12.5%": _FOOTNOTES["growth"],
        "$2,310 million": _FOOTNOTES["revenue"],
        "21.0%": _FOOTNOTES["margin"],
        "$120": _FOOTNOTES["value"],
        "$100": _FOOTNOTES["price"],
    },
    "business.total": {"$990.00": _FOOTNOTES["total"]},
    "quarter.rows[0].now": {"$150.00": _FOOTNOTES["revenue"]},
    "bull.points[0].proof[0].figure": {
        "$2,310 million": _FOOTNOTES["guided"],
        "$2,340 million": _FOOTNOTES["guided"],
    },
}


def _filled(text: str, length: int) -> str:
    """``text`` filled out to ``length`` characters with ``worst()``'s words of five letters."""
    words = text + ("words " * length)
    return words[: length - 1].rstrip() + "."


def _fields() -> dict[str, Any]:
    """``worst()``'s fields with the texts that carry ``NOTES``' figures, the business slide's
    revenues and the quarter's changes and surprises (module docstring)."""
    fields = worst()
    call = fields["call"]
    call["thesis"] = _filled(_THESIS, len(call["thesis"]))
    fields["bull"]["points"][0]["proof"][0]["figure"] = _RANGE
    business = fields["business"]
    business["total"] = _TOTAL
    for group, (revenue, lines) in zip(business["groups"], _REVENUES, strict=True):
        group["revenue"] = revenue
        for line, amount in zip(group["items"], lines, strict=True):
            line["revenue"] = amount
    for row in fields["quarter"]["rows"]:
        row["change"], row["surprise"] = "+12.50%", "−12.50%"
    criterion = fields["risks"]["criteria"][0]
    criterion["event"] = _filled(_EVENT, len(criterion["event"]))
    return fields


def _years() -> list[dict[str, Any]]:
    """Five fiscal years of the financial record, revenue up and the margin steady."""
    rows = (
        ("2021", 1.42e9, 0.188, 0.21e9, 0.142),
        ("2022", 1.61e9, 0.196, 0.24e9, 0.151),
        ("2023", 1.83e9, 0.204, 0.29e9, 0.163),
        ("2024", 2.05e9, 0.207, 0.33e9, 0.171),
        ("2025", 2.31e9, 0.210, 0.38e9, 0.178),
    )
    return [
        {
            "period": period,
            "revenue": revenue,
            "operatingMargin": margin,
            "freeCashFlow": cash,
            "roic": roic,
            "hurdle": 0.09,
        }
        for period, revenue, margin, cash, roic in rows
    ]


def _quarters() -> list[dict[str, Any]]:
    """Eight quarters, Q4 2024 to Q3 2026, the second quarter of 2026 a loss."""
    rows = (
        ("Q4", "24", 0.52e9, 0.205, 0.61),
        ("Q1", "25", 0.54e9, 0.208, 0.63),
        ("Q2", "25", 0.56e9, 0.211, 0.66),
        ("Q3", "25", 0.58e9, 0.212, 0.68),
        ("Q4", "25", 0.63e9, 0.214, 0.74),
        ("Q1", "26", 0.60e9, 0.196, 0.62),
        ("Q2", "26", 0.57e9, -0.031, -0.12),
        ("Q3", "26", 0.66e9, 0.218, 0.79),
    )
    return [
        {
            "period": f"{quarter} {year}",
            "label": f"{quarter} 20{year}",
            "revenue": revenue,
            "operatingMargin": margin,
            "eps": eps,
        }
        for quarter, year, revenue, margin, eps in rows
    ]


def _band() -> list[dict[str, Any]]:
    """The price against the band by quarter, Q1 2024 to Q4 2026: no band before the first
    snapshot, in Q3 2025."""
    closes = (92.0, 97.5, 104.0, 99.0, 112.5, 118.0, 109.0, 101.5, 96.0, 103.0, 98.5, 100.0)
    bands = [None] * 6 + [(104.0, 128.0), (105.5, 129.5), (106.0, 130.0), (107.0, 131.0)]
    bands += [(107.5, 131.5), (108.0, 132.0)]
    periods = [f"Q{q} {year}" for year in (2024, 2025, 2026) for q in (1, 2, 3, 4)]
    return [
        {
            "period": period,
            "price": close,
            "fairLow": None if band is None else band[0],
            "fairHigh": None if band is None else band[1],
        }
        for period, close, band in zip(periods, closes, bands, strict=True)
    ]


def _pe() -> dict[str, Any]:
    """The trailing P/E by month, Dec 2016 to Nov 2026, two months gaps, and its average."""
    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    points = []
    for i in range(120):
        month, year = (11 + i) % 12, 2016 + (11 + i) // 12
        value = None if i in (40, 41) else round(18.0 + (i % 17) * 0.6 + i * 0.04, 2)
        points.append({"period": f"{months[month]} {year}", "value": value})
    return {"points": points, "average": 22.4}


def _criterion(criterion_id: int, text: str, **extra: Any) -> dict[str, Any]:
    """A kill criterion as the kill-criteria read answers it (``agents_api.criterion_json``)."""
    return {
        "id": criterion_id,
        "symbol": SYMBOL,
        "text": text,
        "state": "open",
        "reportId": REPORT_ID,
        **AGENT,
        "at": CREATED,
        "stateReason": None,
        "stateAt": None,
        "threshold": None,
        "unit": None,
        "currency": None,
    } | extra


def _parts() -> dict[str, Any]:
    """Every server part, by slide key (``slides_page.server_parts``)."""
    return {
        "call": {
            "value": 120.0,
            "basis": "reviewed",
            "note": None,
            "levels": {"buy": 84.0, "fairLow": 108.0, "fairHigh": 132.0, "trim": 162.0},
            "priceToValue": 100.0 / 120.0,
            "designation": "below",
            "price": 100.0,
            "priceDate": "2026-11-20",
            "dataDate": "2026-11-20",
            "validUntil": "2027-02-18",
            "mechanicalValue": 126.5,
            "refusal": None,
            "peForward": {"atPrice": 20.0, "atValue": 24.0},
            "peReported": {"atPrice": 25.0, "atValue": 30.0},
            "gap": 1 - 100.0 / 120.0,
        },
        "moat": {"moat": "Narrow", "phase": 4},
        "financials": {
            "currency": "USD",
            "years": _years(),
            "stats": {
                "period": "2025",
                "fcfToNetIncome": 1.12,
                "stockPayToRevenue": 0.031,
                "netDebtToEbitda": 0.4,
                "interestCoverage": 18.5,
                "altmanZ": 4.2,
                "piotroskiF": 7,
            },
        },
        "quarter": {"currency": "USD", "quarters": _quarters()},
        "valuation": {
            "bridge": {
                "reviewId": 9,
                "mechanicalValue": 126.5,
                "reviewedValue": 120.0,
                "refusal": None,
                "lines": [
                    {
                        "tag": "moat.class",
                        "overrideId": 14,
                        "old": "Wide",
                        "new": "Narrow",
                        "delta": -6.5,
                        "refusal": None,
                        "label": "moat",
                    }
                ],
            },
            "grid": {
                "id": 11,
                "symbol": SYMBOL,
                "snapshotId": 40,
                "reviewId": 9,
                "createdAt": CREATED,
                **AGENT,
                "rowTag": "growth.belief",
                "colTag": "return.runway",
                "rowValues": [0.04, 0.05, 0.06, 0.07, 0.08],
                "colValues": [0.1, 0.15, 0.2, 0.25, 0.3],
                "cells": [
                    [88.5, 96.0, 101.5, 105.0, 108.5],
                    [97.0, 104.5, 111.0, 116.0, 119.5],
                    [104.0, 113.0, 120.0, 125.5, 130.0],
                    [111.5, 122.5, 130.0, 136.0, 141.5],
                    [118.0, 131.0, 140.5, 148.0, 154.5],
                ],
                "current": [3, 3],
                "policyVersion": "fairband-policy-v20",
                "settingsHash": "h",
                "mainTicker": SYMBOL,
                "title": "Sensitivity 11: the belief by the runway return",
                "rowLabel": "belief",
                "colLabel": "runway return",
                "rowWords": ["4.0%", "5.0%", "6.0%", "7.0%", "8.0%"],
                "colWords": ["10.0%", "15.0%", "20.0%", "25.0%", "30.0%"],
            },
            "peForward": {"atValue": 24.0, "atFairLow": 21.6, "atFairHigh": 26.4, "atPrice": 20.0},
        },
        "price": {
            "band": _band(),
            "pe": _pe(),
            "table": [
                {"name": "A share", "atPrice": 100.0, "atValue": 120.0},
                {"name": "Forward P/E", "atPrice": 20.0, "atValue": 24.0},
                {"name": "Trailing P/E", "atPrice": 25.0, "atValue": 30.0},
            ],
        },
        "risks": {
            "criteria": [
                _criterion(1, "Revenue falls two quarters in a row."),
                _criterion(
                    2,
                    "The operating margin falls below the threshold.",
                    threshold=0.18,
                    unit="percent",
                ),
                _criterion(
                    3,
                    "A rival wins the largest customer.",
                    state="triggered",
                    stateReason="The customer named a second supplier on 12 Dec 2026.",
                    stateAt="2026-12-12T16:00:00+00:00",
                ),
                _criterion(
                    4,
                    "Free cash flow falls below the threshold.",
                    threshold=250_000_000.0,
                    unit="currency",
                    currency="USD",
                ),
                _criterion(
                    5,
                    "Earnings a share fall below the threshold.",
                    threshold=4.5,
                    unit="per-share",
                    currency="USD",
                ),
                _criterion(
                    6, "The forward P/E rises above the threshold.", threshold=30.0, unit="multiple"
                ),
            ]
        },
    }


def _deck(fields: dict[str, Any], parts: dict[str, Any], notes: dict[str, Any]) -> dict[str, Any]:
    """The read's answer of report 7 on ``fields``: the slides the document gives, in the deck's
    order, numbered from 1, each with the server part of its key, The business slide the shares
    the server computes from its own fields (``slides_page.shares``)."""
    slides = []
    for n, key in enumerate((k for k in SLIDES if fields.get(k) is not None), 1):
        slide = {"key": key, "n": n, "name": NAMES[key], "fields": fields[key]}
        slide["server"] = parts.get(key)
        if key == "business":
            slide["shares"] = shares(fields[key])
        slides.append(slide)
    return {
        "report": copy.deepcopy(REPORT),
        "slidesAt": "2026-11-22T15:10:00+00:00",
        "slidesBy": {"principal": "agent", "actor": "claude-opus-5-5"},
        "version": VERSION,
        "slides": slides,
        "notes": copy.deepcopy(notes),
    }


def answer(**server: Any) -> dict[str, Any]:
    """The thirteen slides of ``worst()`` (module docstring); a keyword replaces the server part
    of the slide it names, ``None`` taking it away."""
    return _deck(_fields(), _parts() | server, NOTES)


# The sheet the quarter by segment's lines are read from, and each filing's name in a source.
_SHEET = "Segments - Revenue by Product (Details) - USD ($) $ in Millions"
_FILINGS = {
    "Q3 26": "the quarterly report of Q3 2026",
    "Q4 26": "the annual report of 2026",
    "Q1 27": "the quarterly report of Q1 2027",
}
# The quarter by segment's groups: each its name, the head its rows stand under, whether it gives
# its revenue and its margin, and its lines, each its name, its row's label, its revenue, its
# growth in Q3 26, Q4 26 and Q1 27, its change in points, its word and whether it is marked
# changed.
_GROUPS: Any = (
    (
        "Platforms",
        "Platforms segment",
        True,
        (
            ("Cloud seats", "Cloud", 820.4e6, (0.09, 0.105, 0.13), 2.5, "Accelerating", False),
            ("Device kits", "Devices", 412.6e6, (0.14, 0.12, 0.081), -3.9, "Decelerating", False),
            ("Field services", "Services", 247e6, (0.062, 0.058, 0.064), 0.6, "Steady", False),
        ),
    ),
    (
        "Licensing",
        "Licensing",
        False,
        (
            ("Patent pool", "Patents", 96.3e6, (0.021, -0.012, -0.034), -2.2, "Declining", False),
            ("Retail apps", "Apps", 64.8e6, (0.12, None, 0.27), None, None, True),
            ("Data feeds", "Feeds", 38.5e6, (0.05, None, 0.08), None, None, False),
        ),
    ),
)


def _read_at(tick: str, label: str, head: str) -> str:
    """Where a quarter's figure of the row ``label`` under ``head`` was read, as the table's
    source names it: a fourth quarter's the annual report less the third quarter's report."""
    place = f'sheet "{_SHEET}", row "{label}" under "{head}"'
    said = f"{_FILINGS[tick]}, {place}"
    if tick == "Q4 26":
        said += f", less {_FILINGS['Q3 26']}, {place}"
    return said[:1].upper() + said[1:] + "."


def _segment_table() -> dict[str, Any]:
    """The quarter by segment's stored table (module docstring), in US dollars: each line's
    growth by quarter, the oldest first, and the source of each figure it gives."""
    ticks = ("Q3 26", "Q4 26", "Q1 27")
    groups = []
    for name, head, given, lines in _GROUPS:
        rows = [
            {
                "name": line,
                "revenue": revenue,
                "revenueSource": _read_at("Q1 27", label, head),
                "growth": list(growth),
                "sources": [
                    None if g is None else _read_at(t, label, head) for t, g in zip(ticks, growth)
                ],
                "change": change,
                "word": word,
                "changed": changed,
                "cells": [],
            }
            for line, label, revenue, growth, change, word, changed in lines
        ]
        revenue = {"now": 1_480e6, "growth": 0.152, "source": _read_at("Q1 27", "Revenues", head)}
        margin = {"name": "Operating margin", "now": 0.262, "ago": 0.241}
        groups.append(
            {
                "name": name,
                "revenue": revenue if given else None,
                "margin": margin if given else None,
                "lines": rows,
            }
        )
    quarters = [{"period": f"20{t[3:]}-{t[:2]}", "tick": t} for t in ticks]
    return {"currency": "USD", "quarters": quarters, "groups": groups}


def _segment_fields() -> dict[str, Any]:
    """The map the table is read by, its title and its note."""
    groups = []
    for name, head, given, lines in _GROUPS:
        group: dict[str, Any] = {"name": name}
        if given:
            group["revenue"] = {"row": "Revenues", "heads": [head]}
            group["profit"] = {"row": "Operating income", "heads": [head]}
        group["lines"] = [
            {"name": line[0], "row": line[1], "heads": [head]}
            | ({"changed": True} if line[6] else {})
            for line in lines
        ]
        groups.append(group)
    return {
        "title": "Cloud seats sped up while device kits slowed.",
        "groups": groups,
        "notes": [
            {"name": "Retail apps", "text": "Retail apps took in the games store this year."}
        ],
    }


def segments_slide() -> dict[str, Any]:
    """The quarter by segment's slide of ``answer_with_segments`` (module docstring)."""
    return {
        "key": "segments",
        "n": SLIDES.index("segments") + 1,
        "name": NAMES["segments"],
        "fields": _segment_fields(),
        "server": _segment_table(),
    }


def answer_with_segments() -> dict[str, Any]:
    """``answer`` with the quarter by segment sixth (module docstring)."""
    slide = segments_slide()
    fields = _fields() | {"segments": slide["fields"]}
    return _deck(fields, _parts() | {"segments": slide["server"]}, NOTES)


def small(**server: Any) -> dict[str, Any]:
    """The eleven slides of ``deck()``, no outlook and no claims, on ``answer``'s server parts."""
    notes = {"call.thesis": {"$150.00": _FOOTNOTES["price"]}}
    return _deck(deck(), _parts() | server, notes)


def refused() -> dict[str, Any]:
    """``answer`` on a refused snapshot (module docstring)."""
    parts = _parts()
    call = parts["call"] | {
        key: None
        for key in ("value", "basis", "levels", "priceToValue", "designation", "mechanicalValue")
    }
    call |= {
        "refusal": "fewer than three fiscal years of statements on file",
        "peForward": {"atPrice": None, "atValue": None},
        "peReported": {"atPrice": None, "atValue": None},
        "gap": None,
    }
    valuation = {
        "bridge": None,
        "grid": None,
        "peForward": {"atValue": None, "atFairLow": None, "atFairHigh": None, "atPrice": None},
    }
    band = [q | {"fairLow": None, "fairHigh": None} for q in parts["price"]["band"]]
    table = [
        {"name": "A share", "atPrice": 100.0, "atValue": None},
        {"name": "Forward P/E", "atPrice": None, "atValue": None},
        {"name": "Trailing P/E", "atPrice": None, "atValue": None},
    ]
    price = {"band": band, "pe": None, "table": table}
    return answer(call=call, valuation=valuation, price=price)


def research(has_slides: bool = True, shown: int = REPORT_ID) -> dict[str, Any]:
    """The Research tab's answer of ``support.research_answers`` (LFOX), its shown report's id
    ``shown``, each revision with ``hasSlides``."""
    tab = research_answers.answer()
    own = tab["report"]["id"]
    tab["report"]["id"] = shown
    tab["reports"] = [
        r | {"id": shown if r["id"] == own else r["id"], "hasSlides": has_slides}
        for r in tab["reports"]
    ]
    return tab


def detail() -> dict[str, Any]:
    """The company's detail (module docstring)."""
    company = page_answers.DETAIL["company"] | {"symbol": SYMBOL, "name": NAME, "isAdr": False}
    return page_answers.detail(
        company=company, currency="USD", isAdr=False, adrRatio=None, fxRate=None
    )
