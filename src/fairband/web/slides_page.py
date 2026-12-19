"""The server's parts of a report's deck (spec 2026-12-17 slides view, 9 and 12): what the read of
the Slides view adds to the fields an agent wrote, so the page draws up to fourteen slides from one
read and computes no figure. Every part reads the stored records the report rests on, its own
snapshot, review and secondary valuation, never the company's latest, and the series the Research
tab reads today, read under the company's main ticker (``store.tickers.main_ticker``) as the
report's export reads them (``reports.charts``). No vendor is called. The quarter by segment's part
is none of ``server_parts``: the write computes its table from the filings and stores it with the
deck (spec 2026-12-19 slides segments, 9; ``slides_api``), and the read serves it as stored.

``server_parts`` answers the parts by slide key, camelCase; a figure, a record or a series with
nothing on file is ``None``, a list with nothing on file empty:

- ``call``: the value card's figures (``research_page.report_call``), with ``peForward`` and
  ``peReported``, each ``{atPrice, atValue}``, and ``gap``, 1 − the price ÷ the value. A multiple
  at the price is the snapshot's own (``intermediates/multiples``: ``pe_forward``, the analysts'
  figure with no charge for stock pay that the Screen shows, and ``pe_reported``); at a level it is
  that figure × the level ÷ the snapshot's price, so every multiple of a deck has one denominator.
  None without the multiple, the level or a price above zero.
- ``moat``: ``{moat, phase}``, the class the review's result was valued on (``levels.moat_of``),
  else the snapshot's, and the phase's number, the review's where it has a value, else the
  snapshot's (``rows.shown_phase``).
- ``financials``: ``{currency, years, stats}``. ``years`` are the fiscal-year columns of the
  financial tables (``tables.financial_tables``), the last five on file, less any that ended after
  the snapshot's data date, each ``{period, revenue, operatingMargin, freeCashFlow, roic,
  hurdle}``, a ROIC on average invested capital at or below zero ``None`` since it has no meaning
  (``tables.NO_CAPITAL``); ``stats`` the six figures of the newest of those years, ``{period,
  fcfToNetIncome, stockPayToRevenue, netDebtToEbitda, interestCoverage, altmanZ, piotroskiF}``.
  The slides draw no trailing column and no estimate, so the tables are read without the
  consensus. ``currency`` is the statements', else the snapshot's, as the export names it.
- ``quarter``: ``{currency, quarters}``, the quarters table (``tables.quarters_table``) of the
  stored periods ended on or before the snapshot's last day (``_last_day``), the newest eight,
  each ``{period, label, revenue, operatingMargin, eps}``: ``label`` the stored period's words ("Q3
  2026", "H1 2026") and ``period`` its name under a bar as the Research tab's charts write it ("Q3
  26", "H1 26"). The last day is the later of the two dates the snapshot holds of the periods it
  read: its trailing period end (``trailing_end``) and the date of its ``shares_diluted`` input,
  the period end of the newest quarterly row it read, or of the newest annual row where that
  quarterly row holds no count, on a trailing figure that fell back to a fiscal year too; the
  data date where it holds neither. So the last bar is the newest quarter the report's valuation
  read: a deck written after the company's next results does not draw the newer quarter, which
  ended before the data date too, and a snapshot whose trailing figures fell back to a fiscal
  year still draws the quarters stored after that year.
- ``valuation``: ``{bridge, grid, peForward}``: Appendix A's bridge (``render.appendix_a``),
  ``None`` without a review; the first sensitivity reading the report cites, as its read answers
  it (``sensitivity_api``); the forward P/E at the value, at each end of the fair band and at the
  price, ``{atValue, atFairLow, atFairHigh, atPrice}``.
- ``price``: ``{band, pe, table}``: the price against the band by quarter to the snapshot's price
  date (``charts.band_quarters``), each ``{period, price, fairLow, fairHigh}``, the band read from
  the report's snapshot and those before it alone, so a later snapshot priced on the same quote
  does not move it; the stored trailing P/E as it stood on the price date
  (``multiples.stored_series`` with ``until``: the later days cut before the ten-year window and
  the statistics), ``{points, average}``, the last reading of each month, a month with none
  ``None``, a gap, and the ten-year average of that day, ``None`` where no series is stored
  (B-266); and the table at the price and at the value, a row each for a share, the forward P/E
  and the trailing P/E, ``{name, atPrice, atValue}``.
- ``risks``: ``{criteria}``, the kill criteria the risks slide may show (``slide_criteria``): the
  ones the report's cards draw (``research_page.of_report``) and the company's others recorded at
  or before the report and not retired by then, the oldest first, each in its state today as the
  kill-criteria read answers it (``agents_api.criterion_json``). The number check takes the same
  set.

``text_figures`` writes the server's figures that stand on a slide as text, outside a chart, each
as a cite of it reads (``check.shown``), each once: the number check's rule 3 (spec 11) and the
read's. The call's value, levels, price, price over value, gap and multiples; the six figures of
the newest year; the bridge's values and each line's change; the grid's cells and the values of
its axes that are figures; the valuation's and the price table's multiples; a kill criterion's
threshold, in its currency; and, where the parts hold ``business`` as ``shares`` answers it, each
share. ``shares`` reads The business slide's revenues, each over the total.

``segment_quarters`` finds the quarters the quarter by segment reads (spec 2026-12-19 slides
segments, 6): of the stored periods The last quarter reads, those ended on or before the snapshot's
last day, the newest, where the store names it a quarter (``2026-Q3``), and each before it while it
is the quarter directly before the last one taken (``2026-Q4`` before ``2027-Q1``),
``SEGMENT_QUARTERS`` at most, the newest first; none where the newest is a period the store names
otherwise, a half-year. Each holds its fiscal year and quarter, its end, its stored name, its tick
as The last quarter's chart writes it and the stored revenue, in units.

``segments_figures`` writes the figures of the quarter by segment's table as ``text_figures``
writes its own, for the number check's rule 3: each revenue, a group's own and a line's newest, in
units of the table's currency, its code where it is not USD (``$1,200,000,000``, ``EUR
1,200,000,000``), so it holds an amount written in millions or billions; each growth, a group's
and each of a line's, and each margin, now and a year before, in percent to one decimal with a
minus on a fall (``20.0%``, ``−3.4%``), so it holds "grew 20%" and "+20%"; and each change twice,
in percent (``1.5%``), which holds "+1.5 percentage points", "1.5pp" and a figure field's "1.5
points", the check reading points as percent, and as a plain number (``1.50``), which holds "1.5
points" in words, where the check reads a number with no unit.

``deck_json`` is the read's answer: the report's line as the revisions list answers it, the deck's
time, writer and version, the slides in the deck's order with their numbers, names, fields and
server parts, a slide the document leaves out skipped, the quarter by segment's part the table
stored with the deck, and no such slide for a row that holds none whatever its fields hold; and
``notes``: by a field's path and a number of it as the number check reads it
(``slides.figures_of``, a ``+`` written directly before a quantity of words its sign), the
footnote of a figure it stands on (``slides.holds``, on the reporting currency of
``slides.deck_currency``), the first of them by five steps, each breaking the ties of the one
before: a cite in the number's own unit word, points or percent
(``slides.same_unit_word``); one written at the number's own rounding before one the number rounds
(``slides.same_rounding``); one of the deck's own before the report's and the reused full report's;
one signed as the number is, or unsigned as it is (``slides.same_signing``); and last the order of
the deck's cites, then the number check's, the report's cites before those of the full report a
valuation review reuses. A cite the report published gives ``[n] source`` from its references
(``render.references``), a cite of the reused full report its source in that report (the review's
own number where the review cites the reference too), a cite of the deck's own its stored source,
and a figure of the server none.
"""

import re
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from datetime import date, datetime
from typing import Any

from fairband.engine.levels import moat_of
from fairband.engine.types import PHASE_NUMBER, money_of
from fairband.policy import Policy
from fairband.policy.tax import TaxTable
from fairband.refresh.inputs_statements import QuarterFigures, Statements, stored_quarters
from fairband.reports.charts import band_quarters, cited_readings
from fairband.reports.check import shown
from fairband.reports.multiples import last_points, stored_series
from fairband.reports.refs import day_words
from fairband.reports.render import appendix_a, references
from fairband.reports.segments import Quarter as SegmentQuarter
from fairband.reports.slides import (
    NAMES,
    SLIDES,
    Deck,
    amount_of,
    deck_currency,
    figures_of,
    holds,
    published,
    read_fields,
    same_rounding,
    same_signing,
    same_unit_word,
    texts,
)
from fairband.reports.tables import (
    NO_CAPITAL,
    Column,
    Table,
    financial_tables,
    quarters_table,
    stated_for,
)
from fairband.store.currency import reporting_currency
from fairband.store.reports import ReportRow, report_row
from fairband.store.research import KillCriterionRow, kill_criteria_for
from fairband.store.reviews import ReviewRow, review_row
from fairband.store.secondary import secondary_row
from fairband.store.slides import SlidesRow
from fairband.store.snapshots import SnapshotRow, snapshot_row
from fairband.store.tickers import main_ticker
from fairband.web.agents_api import criterion_json
from fairband.web.reports_api import report_list
from fairband.web.research_page import of_report, report_call
from fairband.web.rows import shown_phase
from fairband.web.sensitivity_api import _read as reading_json

# The price table's rows, each with the unit its figures are written in.
TABLE_ROWS = {"A share": "per-share", "Forward P/E": "multiple", "Trailing P/E": "multiple"}
# The six figures of the newest fiscal year by their names here, each with its table and row.
_STATS = {
    "fcfToNetIncome": ("cash_flow", "fcf_to_net_income"),
    "stockPayToRevenue": ("cash_flow", "stock_compensation_to_revenue"),
    "netDebtToEbitda": ("solvency", "net_debt_to_ebitda"),
    "interestCoverage": ("solvency", "interest_coverage"),
    "altmanZ": ("quality", "altman_z"),
    "piotroskiF": ("quality", "piotroski_f"),
}
# A fiscal year's figures by their names here, each with its table and row.
_YEARS = {
    "revenue": ("growth", "revenue"),
    "operatingMargin": ("growth", "operating_margin"),
    "freeCashFlow": ("cash_flow", "free_cash_flow"),
    "roic": ("returns", "roic"),
    "hurdle": ("returns", "hurdle_rate"),
}
# A stored quarter's name: its fiscal year and quarter, ``2026-Q3``.
_QUARTER = re.compile(r"\d\d(\d\d)-(Q[1-4])")
SEGMENT_QUARTERS = 3  # the quarters the quarter by segment reads at most
# A label that ends in a year of four digits, the two the tick keeps.
_LABEL_YEAR = re.compile(r"(^|\D)\d\d(\d\d)$")

type _Cells = dict[tuple[str, str], dict[str, Any]]


def server_parts(
    conn: sqlite3.Connection, report: ReportRow, policy: Policy, tax: TaxTable
) -> dict[str, Any]:
    """The parts the server adds to ``report``'s slides, by slide key (module docstring);
    ``policy`` is the effective one and ``tax`` the statements' table."""
    snapshot = snapshot_row(conn, report.snapshot_id)
    assert snapshot is not None  # a report is stored on its company's snapshot
    review = None if report.review_id is None else review_row(conn, report.review_id)
    secondary = None if report.secondary_id is None else secondary_row(conn, report.secondary_id)
    company = main_ticker(conn, report.symbol)
    call = report_call(snapshot, review, secondary)
    value, price, levels = call["value"], snapshot.price, call["levels"] or {}
    forward, reported = _multiples(snapshot)
    stored = stored_quarters(conn, company).periods  # once, for the years and the quarters
    stated = stated_for(conn, company, tax)  # once, for the years and their currency
    currency = stated.currency or money_of(snapshot.result)[1]
    readings = cited_readings(conn, report)
    until = snapshot.price_date or snapshot.data_date
    return {
        "call": {
            **call,
            "peForward": {"atPrice": forward, "atValue": _at(forward, value, price)},
            "peReported": {"atPrice": reported, "atValue": _at(reported, value, price)},
            "gap": None if value is None or value <= 0 or price is None else 1 - price / value,
        },
        "moat": _moat(snapshot, review),
        "financials": _financials(conn, company, snapshot, policy, tax, stored, stated, currency),
        "quarter": {"currency": currency, "quarters": _quarters(conn, company, snapshot, stored)},
        "valuation": {
            "bridge": appendix_a(conn, report, policy)["bridge"],
            "grid": reading_json(conn, readings[0].id) if readings else None,
            "peForward": {
                "atValue": _at(forward, value, price),
                "atFairLow": _at(forward, levels.get("fairLow"), price),
                "atFairHigh": _at(forward, levels.get("fairHigh"), price),
                "atPrice": forward,
            },
        },
        "price": {
            "band": [
                {
                    "period": q.period,
                    "price": q.close,
                    "fairLow": q.fair_low,
                    "fairHigh": q.fair_high,
                }
                for q in band_quarters(conn, company, until, snapshot.id)
            ],
            "pe": _pe(conn, company, until),
            "table": [
                {"name": name, "atPrice": at_price, "atValue": at_value}
                for name, at_price, at_value in (
                    ("A share", price, value),
                    ("Forward P/E", forward, _at(forward, value, price)),
                    ("Trailing P/E", reported, _at(reported, value, price)),
                )
            ],
        },
        "risks": {"criteria": _criteria(conn, report)},
    }


def _multiples(snapshot: SnapshotRow) -> tuple[float | None, float | None]:
    """The snapshot's forward and trailing P/E at its price; ``None`` each without one."""
    found = snapshot.result.intermediates.get("multiples")
    table: Mapping[str, Any] = found if isinstance(found, Mapping) else {}
    return table.get("pe_forward"), table.get("pe_reported")


def _at(multiple: float | None, level: float | None, price: float | None) -> float | None:
    """``multiple``, a P/E at ``price``, at ``level``: × the level ÷ the price; ``None`` without
    the multiple or the level, or without a price above zero."""
    if multiple is None or level is None or price is None or price <= 0:
        return None
    return multiple * level / price


def _moat(snapshot: SnapshotRow, review: ReviewRow | None) -> dict[str, Any]:
    """The report's moat class and its phase's number (module docstring)."""
    moat = None if review is None else moat_of(review.result)
    phase = shown_phase(snapshot, review)
    return {
        "moat": moat_of(snapshot.result) if moat is None else moat,
        "phase": None if phase is None else PHASE_NUMBER[phase],
    }


def _financials(
    conn: sqlite3.Connection,
    company: str,
    snapshot: SnapshotRow,
    policy: Policy,
    tax: TaxTable,
    stored: Sequence[QuarterFigures],
    stated: Statements,
    currency: str,
) -> dict[str, Any]:
    """The fiscal years to the data date and the newest one's six figures (module docstring)."""
    tables = financial_tables(
        conn, company, policy, tax, consensus=(), stored=stored, stated=stated
    )
    cells = _cells(tables)
    ends = {fy.year: fy.period_end for fy in stated.series}
    years = [
        column.period
        for column in tables[0].columns
        if column.kind == "fiscal" and ends.get(int(column.period), date.max) <= snapshot.data_date
    ]
    newest = years[-1] if years else None
    return {
        "currency": currency,
        "years": [
            {"period": year, **{name: cells[at].get(year) for name, at in _YEARS.items()}}
            for year in years
        ],
        "stats": None
        if newest is None
        else {"period": newest, **{name: cells[at].get(newest) for name, at in _STATS.items()}},
    }


def _cells(tables: Iterable[Table]) -> _Cells:
    """Each row's figures by period, under its table's and its own name; ``None`` for a figure
    noted ``tables.NO_CAPITAL``, which has no meaning."""
    return {
        (table.name, row.name): {
            cell.period: None if cell.note == NO_CAPITAL else cell.value for cell in row.cells
        }
        for table in tables
        for row in table.rows
    }


def _quarters(
    conn: sqlite3.Connection,
    company: str,
    snapshot: SnapshotRow,
    stored: Sequence[QuarterFigures],
) -> list[dict[str, Any]]:
    """The newest eight stored periods the report rests on (module docstring)."""
    day = _last_day(snapshot)
    ended = [q for q in stored if q.period_end <= day]
    table = quarters_table(conn, company, stored=ended)
    cells = _cells([table])
    return [
        {
            "period": _tick(column),
            "label": column.label,
            "revenue": cells[table.name, "revenue"].get(column.period),
            "operatingMargin": cells[table.name, "operating_margin"].get(column.period),
            "eps": cells[table.name, "eps"].get(column.period),
        }
        for column in table.columns
    ]


def segment_quarters(
    conn: sqlite3.Connection, company: str, snapshot: SnapshotRow
) -> list[SegmentQuarter]:
    """The quarters the quarter by segment reads (module docstring), the newest first: none where
    the newest stored period the report rests on is no quarter."""
    day = _last_day(snapshot)
    ended = [q for q in stored_quarters(conn, company).periods if q.period_end <= day]
    taken: list[QuarterFigures] = []
    for stored in reversed(ended):
        if len(taken) == SEGMENT_QUARTERS or _QUARTER.fullmatch(stored.period) is None:
            break
        if taken and stored.period != _quarter_before(taken[-1]):
            break
        taken.append(stored)
    return [
        SegmentQuarter(
            q.fiscal_year,
            q.fiscal_period,
            q.period_end,
            q.period,
            _tick(Column(q.period, "quarter", f"{q.fiscal_period} {q.fiscal_year}")),
            q.revenue,
        )
        for q in taken
    ]


def _last_day(snapshot: SnapshotRow) -> date:
    """The day the stored periods of The last quarter and of the quarter by segment end by: the
    later of the snapshot's trailing period end and the date of its ``shares_diluted`` input, the
    period end of the newest quarterly row it read, or of the newest annual row where that
    quarterly row holds no count (``inputs_statements._shares``); its data date where it holds
    neither. The later of the two, since a trailing figure that fell back to a fiscal year
    (``inputs_statements._trailing``), where the stored quarters are not four in a row of 80 to
    100 days, where a company that reports half-years has not its last two 170 to 195 days apart,
    or where one of those periods is in another currency than the newest annual statement, ends at
    that year's end, while the share count is still the newest quarterly row's."""
    result = snapshot.result
    trailing = result.intermediates.get("trailing_end")
    shares = next((i for i in result.inputs if i.name == "shares_diluted"), None)
    days = [
        day
        for day in (
            None if trailing is None else date.fromisoformat(trailing),
            None if shares is None else shares.provenance.as_of,
        )
        if day is not None
    ]
    return max(days) if days else snapshot.data_date


def _quarter_before(quarter: QuarterFigures) -> str:
    """The store's name of the quarter directly before ``quarter``: ``2026-Q4`` before
    ``2027-Q1``."""
    number = int(quarter.fiscal_period.removeprefix("Q"))
    if number == 1:
        return f"{quarter.fiscal_year - 1}-Q4"
    return f"{quarter.fiscal_year}-Q{number - 1}"


def _tick(column: Column) -> str:
    """A stored period's name under its bar, as the Research tab's charts write it: a quarter and
    the last two digits of its year, "Q3 26" for ``2026-Q3``; a period the store names otherwise, a
    half-year, its label with its year so shortened, "H1 26", else the label as it is."""
    quarter = _QUARTER.fullmatch(column.period)
    if quarter is not None:
        return f"{quarter[2]} {quarter[1]}"
    return _LABEL_YEAR.sub(r"\1\2", column.label)


def _pe(conn: sqlite3.Connection, company: str, until: date) -> dict[str, Any] | None:
    """The stored trailing P/E as it stood on ``until`` by month and its ten-year average then
    (module docstring); ``None`` where no series is stored."""
    series = stored_series(conn, company, "pe", until)
    if series is None:
        return None
    months = last_points(series.points, _month)
    points = []
    if months:
        year, month = min(months)
        while (year, month) <= max(months):
            words = day_words(date(year, month, 1)).partition(" ")[2]  # "Oct 2026"
            points.append({"period": words, "value": months.get((year, month))})
            year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return {"points": points, "average": series.stats["avg_10y"]}


def _month(day: date) -> tuple[int, int]:
    return day.year, day.month


def _criteria(conn: sqlite3.Connection, report: ReportRow) -> list[dict[str, Any]]:
    """The kill criteria the risks slide may show, as the kill-criteria read answers each."""
    reporting = reporting_currency(conn, report.symbol)
    return [criterion_json(k, reporting) for k in slide_criteria(conn, report)]


def slide_criteria(conn: sqlite3.Connection, report: ReportRow) -> list[KillCriterionRow]:
    """The kill criteria the report's risks slide may show, the oldest first, each in its state
    today: the ones the report's cards draw, which it recorded or cites (``research_page
    .of_report``), and the company's others recorded at or before the report and not retired at or
    before it, so a criterion retired later shows, retired, and a triggered one shows. A valuation
    review so shows the full report's criteria, unless retired at or before the review. The read's
    and the number check's one set."""
    company = kill_criteria_for(conn, report.symbol)
    own = {k.id for k in of_report(report, company, ())[0]}
    at = report.created_at
    return sorted(
        (k for k in company if k.id in own or (k.at <= at and not _retired_by(k, at))),
        key=lambda k: k.id,
    )


def _retired_by(criterion: KillCriterionRow, at: datetime) -> bool:
    """Whether ``criterion`` is retired and was so at or before ``at``."""
    since = criterion.state_at
    return criterion.state == "retired" and since is not None and since <= at


def text_figures(parts: Mapping[str, Any]) -> list[str]:
    """The server's figures that stand on a slide as text, each as a cite of it reads, each once
    (module docstring)."""
    found: list[tuple[Any, str | None, str | None]] = []  # a figure, its unit and its currency
    call = parts.get("call") or {}
    found += [(call.get(k), "per-share", None) for k in ("price", "value", "mechanicalValue")]
    found += [(level, "per-share", None) for level in (call.get("levels") or {}).values()]
    found += [(call.get("priceToValue"), "multiple", None), (call.get("gap"), "percent", None)]
    for name in ("peForward", "peReported"):
        found += [(figure, "multiple", None) for figure in (call.get(name) or {}).values()]
    stats = (parts.get("financials") or {}).get("stats") or {}
    units = {"fcfToNetIncome": "multiple", "stockPayToRevenue": "percent", "altmanZ": "score"}
    units |= {"netDebtToEbitda": "multiple", "interestCoverage": "multiple", "piotroskiF": "score"}
    found += [(stats.get(name), unit, None) for name, unit in units.items()]
    valuation = parts.get("valuation") or {}
    found += _bridge_figures(valuation.get("bridge"))
    grid = valuation.get("grid")
    found += [] if grid is None else [(c, "per-share", None) for r in grid["cells"] for c in r]
    found += [(figure, "multiple", None) for figure in (valuation.get("peForward") or {}).values()]
    for row in (parts.get("price") or {}).get("table") or ():
        unit = TABLE_ROWS[row["name"]]
        found += [(row["atPrice"], unit, None), (row["atValue"], unit, None)]
    for criterion in (parts.get("risks") or {}).get("criteria") or ():
        if criterion.get("unit") is not None:
            found.append((criterion.get("threshold"), criterion["unit"], criterion.get("currency")))
    for group in (parts.get("business") or {}).get("groups") or ():
        found += [(share, "percent", None) for share in (group["share"], *group["items"])]
    written = [shown(figure, unit, money) for figure, unit, money in found if figure is not None]
    return list(dict.fromkeys([*written, *_axis_words(grid)]))


def _bridge_figures(bridge: Mapping[str, Any] | None) -> list[tuple[Any, str, None]]:
    """The bridge's mechanical and reviewed values and each line's change in the value a share,
    US dollars a share."""
    if bridge is None:
        return []
    values = [bridge["mechanicalValue"], bridge["reviewedValue"]]
    return [(v, "per-share", None) for v in (*values, *(line["delta"] for line in bridge["lines"]))]


def _axis_words(grid: Mapping[str, Any] | None) -> list[str]:
    """Each value of the grid's axes that is a figure, as its read writes it ("SEK 40.00",
    "8.0%"); a word of an axis, a moat class, is none."""
    if grid is None:
        return []
    values = (*grid["rowValues"], *grid["colValues"])
    words = (*grid["rowWords"], *grid["colWords"])
    return [w for v, w in zip(values, words, strict=True) if not isinstance(v, str)]


def segments_figures(table: Mapping[str, Any], currency: str | None) -> list[str]:
    """The figures of the quarter by segment's ``table`` that stand on its slide, each as a cite of
    it reads, each once (module docstring); ``currency`` is its revenues'."""
    found: list[tuple[Any, str, str | None]] = []  # a figure, its unit and its currency
    for group in table.get("groups") or ():
        revenue, margin = group.get("revenue") or {}, group.get("margin") or {}
        found += [
            (revenue.get("now"), "currency", currency),
            (revenue.get("growth"), "percent", None),
        ]
        found += [(margin.get("now"), "percent", None), (margin.get("ago"), "percent", None)]
        for line in group.get("lines") or ():
            found.append((line.get("revenue"), "currency", currency))
            found += [(rate, "percent", None) for rate in line.get("growth") or ()]
            change = line.get("change")
            if change is not None:
                # in points: as a percent, the check's reading of points and of ``pp``, and as a
                # plain number, its reading of "1.5 points" in words, a number with no unit
                found += [(change / 100, "percent", None), (change, "score", None)]
    written = [shown(figure, unit, money) for figure, unit, money in found if figure is not None]
    return list(dict.fromkeys(written))


def shares(business: Mapping[str, Any]) -> dict[str, Any]:
    """The share of the total of each revenue group of The business slide's fields and of each of
    its lines, ``{groups: [{share, items}]}``: the amount over ``total``, both read as amounts of
    one currency (``slides.amount_of``); ``None`` in the place of an amount it cannot read, of one
    in another currency than the total's, and of every amount over a total it cannot read or that
    is not above zero."""
    total = _amount(business.get("total"))

    def share(revenue: object) -> float | None:
        read = _amount(revenue)
        if total is None or read is None or read[0] != total[0] or total[1] <= 0:
            return None
        return read[1] / total[1]

    return {
        "groups": [
            {
                "share": share(group.get("revenue")),
                "items": [share(line.get("revenue")) for line in group.get("items", ())],
            }
            for group in business.get("groups", ())
        ]
    }


def _amount(text: object) -> tuple[str, float] | None:
    return amount_of(text) if isinstance(text, str) else None


def deck_json(
    conn: sqlite3.Connection,
    report: ReportRow,
    row: SlidesRow,
    policy: Policy,
    tax: TaxTable,
) -> dict[str, Any]:
    """The read's answer for ``report``'s deck ``row`` (module docstring); ``policy`` is the
    effective one and ``tax`` the statements' table."""
    # the quarter by segment's part is the table stored with the deck, and without one no slide
    parts = {**server_parts(conn, report, policy, tax), "segments": row.segments}
    shown_keys = [
        key
        for key in SLIDES
        if row.fields.get(key) is not None and (key != "segments" or row.segments is not None)
    ]
    slides = []
    for n, key in enumerate(shown_keys, 1):
        fields = row.fields[key]
        slide = {"key": key, "n": n, "name": NAMES[key], "fields": fields, "server": parts.get(key)}
        if key == "business":
            slide["shares"] = shares(fields)
        slides.append(slide)
    deck, _ = read_fields({**row.fields, "version": row.version})
    return {
        "report": report_list([report])[0],
        "slidesAt": row.created_at.isoformat(),
        "slidesBy": {"principal": row.principal, "actor": row.actor},
        "version": row.version,
        "slides": slides,
        "notes": {} if deck is None else _notes(conn, report, row, deck, policy, tax),
    }


def _notes(
    conn: sqlite3.Connection,
    report: ReportRow,
    row: SlidesRow,
    deck: Deck,
    policy: Policy,
    tax: TaxTable,
) -> dict[str, dict[str, str]]:
    """Each number of the deck's fields by its path, with the footnote of the figure it stands on
    that comes first by the five steps of the module docstring (``_note``), the report's cites
    before the reused full report's. A figure of the server, the check's last, gives no footnote,
    so a number it alone holds has none and the server's figures are not read here."""
    currency = deck_currency(conn, report)
    numbered = {
        r["ref"]: f"[{r['n']}] {r['source']}" for r in references(conn, report, policy, tax)
    }
    candidates = [(_text(c), numbered.get(_ref(c))) for c in published(report.sections)]
    reused_of = report.reuses_full_report_of
    reused = None if reused_of is None else report_row(conn, reused_of)
    if reused is not None:
        sources = {r["ref"]: r["source"] for r in references(conn, reused, policy, tax)}
        for c in published(reused.sections):
            ref = _ref(c)
            candidates.append((_text(c), numbered.get(ref) or sources.get(ref)))
    own = [(_text(c), _source(c)) for c in row.cites]
    notes: dict[str, dict[str, str]] = {}
    for path, text, whole in texts(deck):
        for quantity in figures_of(text, whole):
            note = _note(quantity, own, candidates, currency)
            if note:
                notes.setdefault(path, {})[quantity] = note
    return notes


def _note(
    quantity: str,
    own: Sequence[tuple[str, str | None]],
    report: Sequence[tuple[str, str | None]],
    currency: str | None,
) -> str | None:
    """The footnote of the figure ``quantity`` stands on that comes first, each step breaking the
    ties of the one before: a cite in the number's own unit word; one at its own rounding; one of
    ``own``, the deck's cites, before one of ``report``; one signed as the number is; then the
    order of ``own`` and of ``report``, which ``min`` keeps among equals."""
    held = [
        (cite, note, mine)
        for cites, mine in ((own, True), (report, False))
        for cite, note in cites
        if holds(quantity, cite, currency)
    ]

    def rank(candidate: tuple[str, str | None, bool]) -> tuple[bool, bool, bool, bool]:
        cite, _, mine = candidate
        return (
            not same_unit_word(quantity, cite),
            not same_rounding(quantity, cite),
            not mine,
            not same_signing(quantity, cite),
        )

    first = min(held, key=rank, default=None)
    return None if first is None else first[1]


def _text(cite: Mapping[str, object]) -> str:
    return str(cite.get("cite", ""))


def _source(cite: Mapping[str, object]) -> str | None:
    """A deck's own cite's stored source, ``None`` where it has none."""
    source = cite.get("source")
    return None if source is None else str(source)


def _ref(cite: Mapping[str, object]) -> str:
    """A cite's ref as the references list keys it."""
    return str(cite.get("ref", "")).strip()
