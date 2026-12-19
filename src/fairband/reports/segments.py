"""The quarter by segment (spec 2026-12-19 slides segments, 8): a line's figure read from a stored
filing report's sheets by its row and its head, the column found by its span and its date. Pure
functions over the parsed payload of FMP's ``financial-reports-json``, in the form the module
docstring of ``filing_report`` states; the write reads the store and fetches what it lacks.

- A column (``spans``): a sheet has one column a cell of its row ``items``, the row of the dates,
  where one of the sheet's two rows after the title is labelled so, the label
  ``filing_report.column`` finds; with no such row it has none. A column's span is the title
  row's cell at the column, or the cell before it where its own is ``None`` or missing: the title
  row holds a span once for the columns it covers, a merged head. A title cell that is an empty
  text is a column with no span, and it ends the span before it. A span reads ``N Months Ended``.
  A column's date is the leading ``Mon. DD, YYYY`` of its cell of the row ``items``, which may
  hold more words after it (a member's name).
- A head (``figure_rows``): a row with no figure is a row whose every cell is ``""`` or ``None``.
  A head is such a row whose served label stands once among the sheet's rows with no figure; it
  names a line's member ("Alpha | Tools"), and the rule tells it from a row with no figure
  repeated under every head of the sheet ("Revenue", a ``[Line Items]`` row). A figure row, a row
  with a figure in it, stands under the nearest head above it, or none. The title row and the row
  ``items`` are neither.
- A figure is a finite number, an ``int`` or a ``float`` and no ``bool`` (``_figure``). A text
  cell, a note's mark "[1]" among them, is no figure, nor an infinity, a NaN or an integer beyond
  a float's range, which a payload parsed from JSON may hold.
- A read (``read``): over every sheet whose title holds the address's ``sheet`` where it gives
  one, the figure rows of its ``row`` label under one of its ``heads`` where it gives any, labels
  compared as ``served`` serves them and without regard to case; in such a row, the cells of the
  columns of the span asked for whose date is within ``TOLERANCE_DAYS`` of the day asked for, the
  room a fiscal year of 52 or 53 weeks needs. A sheet that holds two such columns with different
  figures in the row, one span and date a member, gives nothing for the row: the first column is
  never taken. One figure, or several equal ones, is the figure; two different figures are a
  clash.
- The scale (``scale``): a sheet's scale is that of its own money's phrase in its served title, a
  phrase ``<word> in Thousands``, ``Millions`` or ``Billions``, without regard to case. A title
  may name its currency in a part `` - CODE (sign)``, three capital letters and the text in the
  parentheses, with no space: "- USD ($) $ in Millions", "- DKK (kr) kr in Millions". A part
  whose parenthesised text is a word of four or more plain letters is none ("- NET (Details)"),
  and of several the last is the title's. The sheet's money is its title's part, else the filing's
  (``Filing.money``): the part the most of the filing's titles name, the first named of a tie.
  The scale is that of the first phrase whose word is the money's sign or its code, without
  regard to case, and units where the title holds no phrase of it ("- USD ($) shares in
  Thousands"; "€ in Millions" in a filing in dollars). Where no title of the filing names a
  currency, it is that of the first phrase whose word is not "shares", and units where there is
  none. A title can scale another unit before its money ("employee in Thousands, $ in
  Millions"), and a currency written in letters ("kr") cannot be told from a unit's word
  ("MWh") by its form, so the money is read from the part. A figure is read in units, so two
  figures of two sheets in two scales are compared as the same amount.

The slide's table (``table``, sections 6 and 9), over one to three quarters, the newest first:

- A quarter's figure: a first to third quarter's, its report's three months at its end; a fourth
  quarter's, the annual report's twelve months at its end less the third quarter report's nine
  months 91 days before. The figure a year before is read from the same columns at the day a year
  before (``year_before``). A quarter is on file where each of its filings is in ``filings`` and
  holds the column of its own figure (``holds``). The newest not on file is the one finding, which
  names each of its reports not on file and the quarter (``missing``); an earlier one is a dash.
  Where the store names no quarter to read, the write answers ``NO_QUARTER``. A group's own
  revenue and profit are read in the newest quarter alone, the margin the profit over the revenue,
  now and a year before.
- A growth (``growth``) is a dash where either figure is missing. The change is the newest growth
  less the quarter before's, in points. The word (``word``): Declining below zero; else none
  without a change; Decelerating at ``-TURN`` or below; Accelerating at ``TURN`` or above with a
  growth of ``FLOOR`` or more; else Steady. The last three thresholds are met within ``_EPSILON``,
  so a figure at one in exact arithmetic meets it; a growth of zero is no decline. A line marked
  changed has no change and no word, and its fourth quarter is a dash: the annual report alone is
  read, for its findings.
- The findings, each at its row's path: a row with no figure of its own in the newest quarter
  (``NO_FIGURE``), or a line not marked changed with none in an earlier quarter on file
  (``NO_EARLIER_FIGURE``), each with the rows of its label the filing holds (``candidates``); two
  different figures in any read (``TWO_FIGURES``); a line's newest revenue at zero or below, or
  over 1% above the company's (``OUT_OF_RANGE``); and the lines' newest revenues over 1% above the
  company's, unless ``intersegment`` (``ABOVE_REVENUE``, at ``segments.groups``).
- A figure's source names the filing, the sheet's title and the row's label under its head, as
  the read's ``Place`` holds them; ``cells`` holds every cell a line's reads found a figure in.
"""

import math
import re
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import cached_property
from typing import Any

from fairband.reports.check import Finding
from fairband.reports.filing_report import ITEMS, _labelled, _number, _sheets, _title, served
from fairband.reports.slides import SegmentGroup, SegmentLine, SegmentRow, Segments

TOLERANCE_DAYS = 12  # a column's date from the day asked for at most: a year of 52 or 53 weeks
CANDIDATES = 5  # the rows ``candidates`` names at most
_SPAN = re.compile(r"(\d+) months? ended", re.IGNORECASE)
_DATE = re.compile(r"([a-z]{3})[a-z]*\.? (\d{1,2}), (\d{4})(?!\d)", re.IGNORECASE)
_MONTHS = {
    name: n
    for n, name in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"),
        start=1,
    )
}
# A scale's phrase in a served title: the word before " in" (a currency's sign or code, a unit's
# word, or "shares") and the scale's name.
_SCALE = re.compile(r"(\S+) in (thousands|millions|billions)\b", re.IGNORECASE)
_SCALES = {"thousands": 1e3, "millions": 1e6, "billions": 1e9}
_SHARES = "shares"  # the word of the shares' scale, where the money is not known
# A currency's part in a served title, " - USD ($)": its code, three capital letters, and its
# sign, the text in the parentheses, with no space.
_PART = re.compile(r" - ([A-Z]{3}) \(([^()\s]*)\)")
_WORD = re.compile(r"[A-Za-z]{4,}")  # a part's text that is a word, "NET (Details)": no currency's

# The table.
TURN = 1.5  # points: a change of growth this large either way turns the word
FLOOR = 0.05  # the growth Accelerating needs at least
# The room the word's thresholds give a growth and a change, so a figure at a threshold in exact
# arithmetic reads as at it: growths of 11.5% and 10.0% read from 1115 and 1100 over 1000 differ
# by 1.4999999999999902 points in floats, shown "+1.5".
_EPSILON = 1e-9
THIRD_QUARTER = 91  # days from a fourth quarter's end back to the third's, thirteen weeks
ABOVE = 1.01  # a revenue over the company's by more than 1% is a finding
# The one finding where the report's last stored period is no quarter, a half-year.
NO_QUARTER = "The report's last period on file is no quarter: leave segments out"
# The findings' words (module docstring).
NO_REPORT = "no quarterly report"
NO_FIGURE = "no figure in the newest quarter"
NO_EARLIER_FIGURE = "no figure in an earlier quarter"
TWO_FIGURES = "two different figures"
OUT_OF_RANGE = "a revenue out of range"
ABOVE_REVENUE = "lines above the revenue"
_MARGINS = {"operating": "Operating margin", "gross": "Gross margin", "pre-tax": "Pre-tax margin"}
_WRONG = "a wrong row or a wrong scale"
_MARK = "mark the line changed where it is new or a business moved into or out of it"


@dataclass(frozen=True)
class Money:
    """A currency as a sheet's title names it in its part `` - CODE (sign)``: its code, three
    capital letters, and its sign, the text in the parentheses, with no space (``USD`` and
    ``$``)."""

    code: str
    sign: str


@dataclass(frozen=True)
class Filing:
    """A stored filing report: its fiscal year, its period (``FY``, ``Q1`` to ``Q3``), the id of
    the stored response its ``filing:`` refs name and its parsed payload; and its money
    (``money``), found once a filing, since every read of it scales each sheet by it."""

    year: int
    period: str
    response_id: int
    report: Mapping[str, Any]

    @cached_property
    def money(self) -> Money | None:
        """The filing's money: the currency part the most of its sheets' titles name, the first
        named of a tie; ``None`` where no title names one (module docstring)."""
        named = Counter(
            part
            for _, rows in _sheets(self.report)
            if (title := _title(rows)) is not None and (part := _currency(title)) is not None
        )
        return max(named, key=named.__getitem__) if named else None


@dataclass(frozen=True)
class Address:
    """Where a line's row stands in a filing's sheets: the row's label; the labels of the head it
    stands under, any head or none where it gives none; and words of the sheet's title, any sheet
    where it gives none."""

    row: str
    heads: tuple[str, ...] = ()
    sheet: str | None = None


@dataclass(frozen=True)
class Cell:
    """A cell a figure was read from: the stored response, the sheet by its served name (as a
    ``filing:`` ref names it), the row and the column."""

    response_id: int
    sheet: str
    row: int
    col: int


@dataclass(frozen=True)
class Place:
    """Where a cell stands as the filing writes it: its sheet's title, its row's head (``None``
    for none) and its row's label, served."""

    title: str
    head: str | None
    label: str


@dataclass(frozen=True)
class Read:
    """A read's answer: the figure in units, the title's scale applied, and the cell of the first
    figure found with its place; ``clash`` where two different figures were found, and then
    neither. The place is what the cell names in the filing, so two reads are equal by their
    figure, their cell and their clash."""

    value: float | None
    cell: Cell | None
    clash: bool
    place: Place | None = field(default=None, compare=False)


@dataclass(frozen=True)
class Candidate:
    """A row a finding offers in place of an address that found no figure: its head, ``None``
    for none, and its sheet's title."""

    head: str | None
    title: str


def spans(rows: Sequence[Any]) -> list[tuple[int, date] | None]:
    """Each column's span in months and its date, one a cell of the row ``items``; ``None`` for a
    column with no span or no date; no column where the sheet has no row ``items`` near its top
    (module docstring)."""
    found = _items(rows)
    if found is None:
        return []
    title = _labelled(rows[0])
    title_cells = [] if title is None else title[1]
    columns: list[tuple[int, date] | None] = []
    span: Any = None  # the title cell that covers the column, carried over a merged head
    for col, cell in enumerate(found[1]):
        own = title_cells[col] if col < len(title_cells) else None
        if own is not None:
            span = own
        months, day = _months(span), _date(cell)
        columns.append(None if months is None or day is None else (months, day))
    return columns


def scale(title: str, money: Money | None) -> float:
    """The scale of the sheet's money in its served title, 1e3, 1e6 or 1e9: that of the first
    phrase ``<word> in Thousands``, ``Millions`` or ``Billions``, without regard to case, whose
    word, the run of non-space characters before " in", is the money's sign or its code, without
    regard to case; 1.0, units, where the money is known and no phrase is of it. The sheet's
    money is its title's currency part, else ``money``, the filing's (``Filing.money``). Where
    neither is known, the first phrase whose word is not "shares"; 1.0 with none (module
    docstring)."""
    text = served(title)
    own = _currency(text)
    held = money if own is None else own
    for match in _SCALE.finditer(text):
        if _of(match[1], held):
            return _SCALES[match[2].casefold()]
    return 1.0


def _currency(title: str) -> Money | None:
    """The currency part of a served title: the last part `` - CODE (sign)``, the sign a text with
    no space, whose parenthesised text is no word of four or more plain letters; ``None`` where
    there is none."""
    parts = [Money(m[1], m[2]) for m in _PART.finditer(title) if not _WORD.fullmatch(m[2])]
    return parts[-1] if parts else None


def _of(word: str, money: Money | None) -> bool:
    """Whether a scale's phrase of ``word`` is the money's: its sign or its code, without regard
    to case; where the money is not known, any word but "shares"."""
    if money is None:
        return word.casefold() != _SHARES
    return word.casefold() in (money.sign.casefold(), money.code.casefold())


def figure_rows(rows: Sequence[Any]) -> list[tuple[int, str | None, str, list[Any]]]:
    """Each row with a figure in it, in the sheet's order: its index, its head's served label
    (``None`` where no head is above it), its served label and its cells (module docstring)."""
    found = _items(rows)
    top = {0} if found is None else {0, found[0]}  # the title row and the row ``items``
    labelled: list[tuple[int, str, list[Any]]] = []
    for n, row in enumerate(rows):
        pair = None if n in top else _labelled(row)
        if pair is not None:
            labelled.append((n, served(pair[0]), pair[1]))
    blank = Counter(label for _, label, cells in labelled if _blank(cells))
    figures: list[tuple[int, str | None, str, list[Any]]] = []
    head: str | None = None
    for n, label, cells in labelled:
        if any(_figure(cell) for cell in cells):
            figures.append((n, head, label, cells))
        elif _blank(cells) and blank[label] == 1:
            head = label
    return figures


def read(filing: Filing, address: Address, months: int, day: date) -> Read:
    """The figure of ``address`` in the columns of ``months`` dated within ``TOLERANCE_DAYS`` of
    ``day``, in units (module docstring): one figure, or several equal ones, with the cell of the
    first found in the payload's sheet order, then row order, then column order; a clash where
    two differ; nothing where none is found."""
    heads = {_key(head) for head in address.heads}
    words = None if address.sheet is None else _key(address.sheet)
    found: list[tuple[float, Cell, Place]] = []
    for sheet, title, n, head, label, figures in _rows(filing, address.row, months, day):
        if words is not None and words not in _key(title):
            continue
        if heads and (head is None or _key(head) not in heads):
            continue
        col, value = figures[0]
        if all(_same(other, value) for _, other in figures):
            found.append(
                (value, Cell(filing.response_id, sheet, n, col), Place(title, head, label))
            )
    if not found:
        return Read(None, None, False)
    value, cell, place = found[0]
    if any(not _same(other, value) for other, _, _ in found):
        return Read(None, None, True)
    return Read(value, cell, False, place)


def holds(filing: Filing, months: int, day: date) -> bool:
    """Whether a sheet of the filing has a column of ``months`` dated within ``TOLERANCE_DAYS`` of
    ``day``, whatever its rows hold."""
    return any(_wanted(rows, months, day) for _, rows in _sheets(filing.report))


def candidates(filing: Filing, row: str, months: int, day: date) -> list[Candidate]:
    """The rows labelled ``row`` with a figure in a column of ``months`` dated within
    ``TOLERANCE_DAYS`` of ``day``, under any head, in any sheet, each as its head and its sheet's
    title: each pair once, in the payload's order, ``CANDIDATES`` at most."""
    named: list[Candidate] = []
    for _, title, _, head, _, _ in _rows(filing, row, months, day):
        candidate = Candidate(head, title)
        if candidate not in named:
            named.append(candidate)
            if len(named) == CANDIDATES:
                break
    return named


def _rows(
    filing: Filing, row: str, months: int, day: date
) -> Iterator[tuple[str, str, int, str | None, str, list[tuple[int, float]]]]:
    """Each figure row labelled ``row`` with a figure in a column of ``months`` dated within
    ``TOLERANCE_DAYS`` of ``day``, in the payload's order: its sheet's served name and title, its
    index, its head, its served label and those figures with their columns, in units, each sheet
    at its scale with the filing's money. ``row`` is compared served and without regard to case;
    a sheet with no title has no span and gives none."""
    target = _key(row)
    for key, rows in _sheets(filing.report):
        title = _title(rows)
        if title is None:
            continue
        factor = scale(title, filing.money)
        wanted = _wanted(rows, months, day)
        for n, head, label, cells in figure_rows(rows):
            if _key(label) != target:
                continue
            figures = [
                (col, cells[col] * factor)
                for col in wanted
                if col < len(cells) and _figure(cells[col])
            ]
            if figures:
                yield served(key), title, n, head, label, figures


def _wanted(rows: Sequence[Any], months: int, day: date) -> list[int]:
    """The sheet's columns of ``months`` dated within ``TOLERANCE_DAYS`` of ``day``."""
    return [
        col
        for col, span in enumerate(spans(rows))
        if span is not None and span[0] == months and abs((span[1] - day).days) <= TOLERANCE_DAYS
    ]


def _items(rows: Sequence[Any]) -> tuple[int, list[Any]] | None:
    """The index and the cells of the row ``items``, one of the sheet's two rows after the title;
    ``None`` where neither is labelled so."""
    for n in range(1, min(len(rows), 3)):
        found = _labelled(rows[n])
        if found is not None and served(found[0]) == ITEMS:
            return n, found[1]
    return None


def _months(cell: Any) -> int | None:
    """The months of a title cell that reads ``N Months Ended``; ``None`` for any other cell."""
    if not isinstance(cell, str):
        return None
    match = _SPAN.fullmatch(served(cell))
    return None if match is None else int(match[1])


def _date(cell: Any) -> date | None:
    """The leading ``Mon. DD, YYYY`` of a cell of the row ``items``; ``None`` for a cell that is no
    text or does not open with a date."""
    if not isinstance(cell, str):
        return None
    match = _DATE.match(served(cell))
    month = None if match is None else _MONTHS.get(match[1].casefold())
    if match is None or month is None:
        return None
    try:
        return date(int(match[3]), month, int(match[2]))
    except ValueError:  # a day the month does not have
        return None


def _figure(cell: Any) -> bool:
    """Whether a cell is a figure: a number (``filing_report._number``) that is finite. A payload
    parsed from JSON may hold an infinity or a NaN, which no figure of the table may be, and an
    integer beyond a float's range, which no float holds."""
    if not _number(cell):
        return False
    try:
        return math.isfinite(cell)
    except OverflowError:  # an integer no float holds
        return False


def _blank(cells: Sequence[Any]) -> bool:
    """Whether a row has no figure: every cell ``""`` or ``None``."""
    return all(cell is None or cell == "" for cell in cells)


def _key(text: str) -> str:
    """A label or a title as compared: served, and case-folded."""
    return served(text).casefold()


def _same(a: float, b: float) -> bool:
    """Whether two figures in units are equal. The same amount under two scales may differ in its
    last bit once scaled (1.07 × 1e9 and 1070 × 1e6), so a relative difference of 1e-9 or less is
    no difference."""
    return math.isclose(a, b, rel_tol=1e-9)


@dataclass(frozen=True)
class Quarter:
    """A stored quarter of the table: its fiscal year and period (``Q1`` to ``Q4``), the day it
    ended, the store's name of it (``2027-Q1``), its tick (``Q1 27``) and the company's revenue in
    it as the store holds it, in units, ``None`` where the store holds none."""

    year: int
    period: str
    end: date
    stored: str
    tick: str
    revenue: float | None


@dataclass(frozen=True)
class _Part:
    """A read a quarter's own figure takes: the filing by its year and period, the span in months
    and the day it ends. A fourth quarter takes two, the second subtracted from the first."""

    key: tuple[int, str]
    months: int
    day: date


@dataclass(frozen=True)
class _Got:
    """A read made: the filing, the span and the day asked for, and the answer."""

    filing: Filing
    months: int
    day: date
    read: Read


@dataclass(frozen=True)
class _Figures:
    """A row's reads in a quarter, of its own figure and of the year before, a part each, and the
    two figures, ``None`` where a read found none or where a changed line's figure would take a
    subtraction."""

    own: list[_Got]
    before: list[_Got]
    now: float | None
    ago: float | None


def filings_needed(quarters: Sequence[Quarter]) -> list[tuple[int, str]]:
    """The filings the quarters are read from, each once in the quarters' order: ``(year,
    period)`` for a first to third quarter, ``(year, "FY")`` and ``(year, "Q3")`` for a fourth."""
    needed: list[tuple[int, str]] = []
    for quarter in quarters:
        needed += [part.key for part in _parts(quarter) if part.key not in needed]
    return needed


def year_before(day: date) -> date:
    """The same day a year before; 28 February for 29 February."""
    if (day.month, day.day) == (2, 29):
        return date(day.year - 1, 2, 28)
    return day.replace(year=day.year - 1)


def growth(now: float | None, ago: float | None) -> float | None:
    """The figure over the figure of a year before, less one; ``None`` where either is missing or
    the earlier one is zero or below."""
    if now is None or ago is None or ago <= 0:
        return None
    return now / ago - 1


def word(growth: float | None, change: float | None) -> str | None:
    """The word of a growth and its change in points (module docstring)."""
    if growth is None:
        return None
    if growth < 0:
        return "Declining"
    if change is None:
        return None
    if change <= -TURN + _EPSILON:
        return "Decelerating"
    if change >= TURN - _EPSILON and growth >= FLOOR - _EPSILON:
        return "Accelerating"
    return "Steady"


def table(
    segments: Segments, quarters: Sequence[Quarter], filings: Mapping[tuple[int, str], Filing]
) -> tuple[list[Finding], dict[str, Any] | None]:
    """The slide's table of ``segments`` over ``quarters``, the newest first, one to three, each
    ``Q1`` to ``Q4``, read from ``filings``, the ones on file among ``filings_needed``; or every
    finding and ``None`` (module docstring)."""
    newest = quarters[0]
    if not _on_file(newest, filings):
        lacking = [part.key for part in _parts(newest) if not _holds(part, filings)]
        return [Finding("segments", NO_REPORT, missing(newest, lacking))], None
    on_file = [_on_file(quarter, filings) for quarter in quarters]
    found: list[Finding] = []
    groups: list[dict[str, Any]] = []
    for n, group in enumerate(segments.groups):
        faults, built = _group(f"segments.groups[{n}]", group, quarters, filings, on_file)
        found += faults
        groups.append(built)
    if not segments.intersegment:
        found += _sum(groups, quarters[0])
    if found:
        return found, None
    ticks = [{"period": quarter.stored, "tick": quarter.tick} for quarter in reversed(quarters)]
    return [], {"quarters": ticks, "groups": groups}


def _parts(quarter: Quarter) -> list[_Part]:
    """The reads of a quarter's own figure: its three months in its quarterly report; a fourth
    quarter's, the annual report's twelve months less the third quarter report's nine."""
    if quarter.period == "Q4":
        third = quarter.end - timedelta(days=THIRD_QUARTER)
        return [_Part((quarter.year, "FY"), 12, quarter.end), _Part((quarter.year, "Q3"), 9, third)]
    return [_Part((quarter.year, quarter.period), 3, quarter.end)]


def _on_file(quarter: Quarter, filings: Mapping[tuple[int, str], Filing]) -> bool:
    """Whether every filing of the quarter is on file and holds the column of its own figure."""
    return all(_holds(part, filings) for part in _parts(quarter))


def _holds(part: _Part, filings: Mapping[tuple[int, str], Filing]) -> bool:
    """Whether the filing of ``part`` is on file and holds the column of its read."""
    return part.key in filings and holds(filings[part.key], part.months, part.day)


def missing(quarter: Quarter, lacking: Sequence[tuple[int, str]]) -> str:
    """The finding of the newest quarter not on file: the reports it is read from that are not, by
    their fiscal year and period as the filing tools take them, in the order ``filings_needed``
    gives them, and the quarter as the store names it. The words hold for both causes: a report
    FMP does not hold, and one on file that holds no column the quarter can be read from."""
    reports = " or ".join(f"{year} {period}" for year, period in lacking)
    return (
        f"FMP holds no filing report of {reports} that {quarter.stored} can be read from: leave"
        " segments out"
    )


def _group(
    where: str,
    group: SegmentGroup,
    quarters: Sequence[Quarter],
    filings: Mapping[tuple[int, str], Filing],
    on_file: Sequence[bool],
) -> tuple[list[Finding], dict[str, Any]]:
    """A group's findings and its part of the table: its own revenue and margin, read in the
    newest quarter alone, and its lines."""
    found: list[Finding] = []
    revenue: dict[str, Any] | None = None
    margin: dict[str, Any] | None = None
    if group.revenue is not None:
        sales = _figures(group.revenue, quarters[0], filings)
        found += _faults(f"{where}.revenue", group.revenue, sales, NO_FIGURE)
        source = None if sales.now is None else _source(sales.own)
        revenue = {"now": sales.now, "growth": growth(sales.now, sales.ago), "source": source}
        if group.profit is not None:
            profit = _figures(group.profit, quarters[0], filings)
            found += _faults(f"{where}.profit", group.profit, profit, NO_FIGURE)
            margin = {
                "name": _MARGINS[group.margin or "operating"],
                "now": _ratio(profit.now, sales.now),
                "ago": _ratio(profit.ago, sales.ago),
            }
    lines: list[dict[str, Any]] = []
    for n, line in enumerate(group.lines):
        faults, built = _line(f"{where}.lines[{n}]", line, quarters, filings, on_file)
        found += faults
        lines.append(built)
    return found, {"name": group.name, "revenue": revenue, "margin": margin, "lines": lines}


def _line(
    where: str,
    line: SegmentLine,
    quarters: Sequence[Quarter],
    filings: Mapping[tuple[int, str], Filing],
    on_file: Sequence[bool],
) -> tuple[list[Finding], dict[str, Any]]:
    """A line's findings and its row of the table (module docstring)."""
    changed = line.changed is True
    found: list[Finding] = []
    taken: list[_Figures | None] = []  # a quarter each, the newest first; None where not on file
    for n, quarter in enumerate(quarters):
        if not on_file[n]:
            taken.append(None)
            continue
        figures = _figures(line, quarter, filings, changed)
        absent = NO_FIGURE if n == 0 else None if changed else NO_EARLIER_FIGURE
        found += _faults(where, line, figures, absent)
        taken.append(figures)
    rates = [None if f is None else growth(f.now, f.ago) for f in taken]
    sources = [None if r is None or f is None else _source(f.own) for f, r in zip(taken, rates)]
    newest = taken[0]
    revenue = None if newest is None else newest.now
    change = None
    if not changed and len(rates) > 1 and rates[0] is not None and rates[1] is not None:
        change = (rates[0] - rates[1]) * 100
    found += _bounds(where, revenue, quarters[0])
    return found, {
        "name": line.name,
        "revenue": revenue,
        "revenueSource": None if revenue is None or newest is None else _source(newest.own),
        "growth": rates[::-1],
        "sources": sources[::-1],
        "change": change,
        "word": None if changed else word(rates[0], change),
        "changed": changed,
        "cells": _cells(taken[::-1]),
    }


def _figures(
    row: SegmentRow,
    quarter: Quarter,
    filings: Mapping[tuple[int, str], Filing],
    changed: bool = False,
) -> _Figures:
    """The row's reads and figures in the quarter, whose filings are on file. A changed line's
    fourth quarter takes no subtraction: the annual report's own figure alone is read, for its
    findings, and both figures are ``None``."""
    address = Address(row.row, tuple(row.heads), row.sheet)
    parts = _parts(quarter)
    if changed and len(parts) > 1:
        part = parts[0]
        own = [_got(filings[part.key], address, part.months, part.day)]
        return _Figures(own, [], None, None)
    own = [_got(filings[p.key], address, p.months, p.day) for p in parts]
    before = [_got(filings[p.key], address, p.months, year_before(p.day)) for p in parts]
    return _Figures(own, before, _net(own), _net(before))


def _got(filing: Filing, address: Address, months: int, day: date) -> _Got:
    return _Got(filing, months, day, read(filing, address, months, day))


def _net(reads: Sequence[_Got]) -> float | None:
    """The figure of a quarter's reads: the first less the rest; ``None`` where one found none."""
    figures = [got.read.value for got in reads]
    values = [value for value in figures if value is not None]
    if not values or len(values) < len(figures):
        return None
    return values[0] - sum(values[1:])


def _ratio(profit: float | None, revenue: float | None) -> float | None:
    """A margin: the profit over the revenue; ``None`` where either is missing or the revenue is
    zero or below."""
    if profit is None or revenue is None or revenue <= 0:
        return None
    return profit / revenue


def _cells(taken: Sequence[_Figures | None]) -> list[list[Any]]:
    """Every cell the reads found a figure in, in the order given and each once, as
    ``[response_id, sheet, row, col]``."""
    cells: list[list[Any]] = []
    for figures in taken:
        for got in [] if figures is None else [*figures.own, *figures.before]:
            cell = got.read.cell
            if cell is not None:
                entry = [cell.response_id, cell.sheet, cell.row, cell.col]
                if entry not in cells:
                    cells.append(entry)
    return cells


def _source(own: Sequence[_Got]) -> str | None:
    """The sentence that names where the quarter's own figure was read: the filing, the sheet's
    title and the row's label under its head; a fourth quarter's two, the second "less"."""
    named: list[str] = []
    for got in own:
        place = got.read.place
        if place is None:
            return None
        head = "" if place.head is None else f' under "{place.head}"'
        named.append(f'{_filing(got.filing)}, sheet "{place.title}", row "{place.label}"{head}')
    sentence = ", less ".join(named)
    return sentence[:1].upper() + sentence[1:] + "."


def _faults(where: str, row: SegmentRow, figures: _Figures, absent: str | None) -> list[Finding]:
    """A finding for each read of ``figures`` that found two different figures, and, where
    ``absent`` is the finding's word, for each read of the quarter's own figure that found
    none."""
    found: list[Finding] = []
    for got in figures.own:
        if got.read.clash:
            found.append(_clash(where, row, got))
        elif got.read.value is None and absent is not None:
            found.append(_missing(where, row, got, absent))
    found += [_clash(where, row, got) for got in figures.before if got.read.clash]
    return found


def _missing(where: str, row: SegmentRow, got: _Got, what: str) -> Finding:
    """No figure of the row: in the newest quarter (``NO_FIGURE``) or an earlier one, with the
    rows of its label the filing holds in that column."""
    said = f"{_filing(got.filing)} holds no figure of {_address(row)} in {_column(got)}"
    listed = candidates(got.filing, row.row, got.months, got.day)
    if not listed:
        step = "write the row's label as the filing writes it" if what == NO_FIGURE else _MARK
        detail = f"{said}, and no row of that label in a column of the quarter: {step}"
    elif what == NO_FIGURE:
        detail = (
            f"{said}: add heads or sheet to name one of its rows of that label: {_listed(listed)}"
        )
    else:
        detail = (
            f"{said}: add the head as that filing writes it, or {_MARK}; its rows of that label:"
            f" {_listed(listed)}"
        )
    return Finding(where, what, detail)


def _clash(where: str, row: SegmentRow, got: _Got) -> Finding:
    """Two different figures of the row in one filing, with the rows of its label there."""
    listed = _listed(candidates(got.filing, row.row, got.months, got.day))
    detail = (
        f"{_filing(got.filing)} holds two different figures of {_address(row)} in {_column(got)}:"
        f" add heads or sheet to name one of its rows of that label: {listed}"
    )
    return Finding(where, TWO_FIGURES, detail)


def _bounds(where: str, revenue: float | None, quarter: Quarter) -> list[Finding]:
    """A line's newest revenue at zero or below, or over 1% above the company's revenue in the
    quarter where the store holds it."""
    if revenue is None:
        return []
    said = f"the line's revenue in {quarter.tick}, {_millions(revenue)},"
    if revenue <= 0:
        detail = f"{said} is zero or below: {_WRONG}"
    elif quarter.revenue is not None and revenue > quarter.revenue * ABOVE:
        detail = (
            f"{said} is over 1% above the company's revenue in the quarter,"
            f" {_millions(quarter.revenue)}: {_WRONG}"
        )
    else:
        return []
    return [Finding(where, OUT_OF_RANGE, detail)]


def _sum(groups: Sequence[Mapping[str, Any]], quarter: Quarter) -> list[Finding]:
    """The lines' newest revenues over 1% above the company's revenue in the quarter, where the
    store holds it."""
    revenues = [
        line["revenue"] for g in groups for line in g["lines"] if line["revenue"] is not None
    ]
    total = float(sum(revenues))
    if quarter.revenue is None or total <= quarter.revenue * ABOVE:
        return []
    detail = (
        f"the lines' revenues in {quarter.tick} add to {_millions(total)}, over 1% above the"
        f" company's revenue in the quarter, {_millions(quarter.revenue)}: a line counted twice or"
        " a row that is not revenue; where the lines hold sales between segments, mark the map"
        " intersegment"
    )
    return [Finding("segments.groups", ABOVE_REVENUE, detail)]


def _filing(filing: Filing) -> str:
    """A filing's name: the annual report of a year, the quarterly report of a quarter."""
    if filing.period == "FY":
        return f"the annual report of {filing.year}"
    return f"the quarterly report of {filing.period} {filing.year}"


def _address(row: SegmentRow) -> str:
    """The row as the map names it: its label, its heads and its sheet's words."""
    words = f'the row "{row.row}"'
    if row.heads:
        words += " under " + " or ".join(f'"{head}"' for head in row.heads)
    if row.sheet is not None:
        words += f' in a sheet whose title holds "{row.sheet}"'
    return words


def _column(got: _Got) -> str:
    return f"its column of {got.months} months to {got.day.isoformat()}"


def _listed(found: Sequence[Candidate]) -> str:
    """The rows a finding offers, each by its head and its sheet's title."""
    named = [("no head" if c.head is None else f'"{c.head}"', c.title) for c in found]
    return "; ".join(f'under {head} in the sheet "{title}"' for head, title in named)


def _millions(value: float) -> str:
    return f"{value / 1e6:,.1f} million"
