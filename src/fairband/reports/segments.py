"""The quarter by segment (spec 2026-12-19 slides segments, 8): a line's figure read from a stored
filing report's sheets by its row and its head, the column found by its span and its date. Pure
functions over the parsed payload of FMP's ``financial-reports-json``, in the form the module
docstring of ``filing_report`` states; the write reads the store and fetches what it lacks.

- A column (``spans``): a sheet has one column a cell of its row ``items``, the row of the dates,
  where one of the sheet's first three rows after the title is labelled so, as
  ``filing_report.column`` finds it; with no such row it has none. A column's span is the title
  row's cell at the column, or the cell before it where its own is ``None`` or missing: the title
  row holds a span once for the columns it covers, a merged head. A title cell that is an empty
  text is a column with no span, and it ends the span before it. A span reads ``N Months Ended``.
  A column's date is the leading ``Mon. DD, YYYY`` of its cell of the row ``items``, which may
  hold more words after it (a member's name).
- A head (``figure_rows``): a row with no figure is a row whose every cell is ``""`` or ``None``.
  A head is such a row whose served label stands once among the sheet's rows with no figure; it
  names a line's member ("Alpha | Tools"), and the rule tells it from a row with no figure
  repeated under every head of the sheet ("Revenue", a ``[Line Items]`` row). A figure row, a row
  with a number in it, stands under the nearest head above it, or none. The title row and the row
  ``items`` are neither.
- A number is an ``int`` or a ``float`` and no ``bool``. A text cell, a note's mark "[1]" among
  them, is no figure.
- A read (``read``): over every sheet whose title holds the address's ``sheet`` where it gives
  one, the figure rows of its ``row`` label under one of its ``heads`` where it gives any, labels
  compared as ``served`` serves them and without regard to case; in such a row, the cells of the
  columns of the span asked for whose date is within ``TOLERANCE_DAYS`` of the day asked for, the
  room a fiscal year of 52 or 53 weeks needs. A sheet that holds two such columns with different
  figures in the row, one span and date a member, gives nothing for the row: the first column is
  never taken. One figure, or several equal ones, is the figure; two different figures are a
  clash.
- The scale (``scale``): the money's scale the sheet's title names after any currency's sign or
  word, "$ in Millions", "€ in Millions" or "kr in Thousands", and never the shares' scale
  ("shares in Thousands"); units where it names none. A figure is read in units, so two figures
  of two sheets in two scales are compared as the same amount.
"""

import math
import re
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from fairband.reports.filing_report import ITEMS, _labelled, _number, _sheets, _title, served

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
# A scale's phrase in a served title: the word before " in" (a currency's sign or word, or
# "shares") and the scale's name.
_SCALE = re.compile(r"(\S+) in (thousands|millions|billions)\b", re.IGNORECASE)
_SCALES = {"thousands": 1e3, "millions": 1e6, "billions": 1e9}
_SHARES = "shares"  # the word of the shares' scale, which is never the money's


@dataclass(frozen=True)
class Filing:
    """A stored filing report: its fiscal year, its period (``FY``, ``Q1`` to ``Q3``), the id of
    the stored response its ``filing:`` refs name and its parsed payload."""

    year: int
    period: str
    response_id: int
    report: Mapping[str, Any]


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
class Read:
    """A read's answer: the figure in units, the title's scale applied, and the cell of the first
    figure found; ``clash`` where two different figures were found, and then neither."""

    value: float | None
    cell: Cell | None
    clash: bool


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


def scale(title: str) -> float:
    """The money's scale the title names: the first phrase ``<word> in Thousands``, ``Millions``
    or ``Billions`` of the served title, without regard to case, whose word, the run of non-space
    characters before " in", is not "shares": 1e3, 1e6 or 1e9, after any currency's sign or word
    ("$ in Millions", "€ in Millions", "kr in Thousands"). The shares' scale is never the
    money's; with no such phrase, 1.0, units."""
    for match in _SCALE.finditer(served(title)):
        if match[1].casefold() != _SHARES:
            return _SCALES[match[2].casefold()]
    return 1.0


def figure_rows(rows: Sequence[Any]) -> list[tuple[int, str | None, str, list[Any]]]:
    """Each row with a number in it, in the sheet's order: its index, its head's served label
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
        if any(_number(cell) for cell in cells):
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
    found: list[tuple[float, Cell]] = []
    for sheet, title, n, head, figures in _rows(filing.report, address.row, months, day):
        if words is not None and words not in _key(title):
            continue
        if heads and (head is None or _key(head) not in heads):
            continue
        col, value = figures[0]
        if all(_same(other, value) for _, other in figures):
            found.append((value, Cell(filing.response_id, sheet, n, col)))
    if not found:
        return Read(None, None, False)
    value, cell = found[0]
    if any(not _same(other, value) for other, _ in found):
        return Read(None, None, True)
    return Read(value, cell, False)


def candidates(filing: Filing, row: str, months: int, day: date) -> list[Candidate]:
    """The rows labelled ``row`` with a number in a column of ``months`` dated within
    ``TOLERANCE_DAYS`` of ``day``, under any head, in any sheet, each as its head and its sheet's
    title: each pair once, in the payload's order, ``CANDIDATES`` at most."""
    named: list[Candidate] = []
    for _, title, _, head, _ in _rows(filing.report, row, months, day):
        candidate = Candidate(head, title)
        if candidate not in named:
            named.append(candidate)
            if len(named) == CANDIDATES:
                break
    return named


def _rows(
    report: Mapping[str, Any], row: str, months: int, day: date
) -> Iterator[tuple[str, str, int, str | None, list[tuple[int, float]]]]:
    """Each figure row labelled ``row`` with a number in a column of ``months`` dated within
    ``TOLERANCE_DAYS`` of ``day``, in the payload's order: its sheet's served name and title, its
    index, its head and those numbers with their columns, in units. ``row`` is compared served
    and without regard to case; a sheet with no title has no span and gives none."""
    target = _key(row)
    for key, rows in _sheets(report):
        title = _title(rows)
        if title is None:
            continue
        factor = scale(title)
        wanted = [
            col
            for col, span in enumerate(spans(rows))
            if span is not None
            and span[0] == months
            and abs((span[1] - day).days) <= TOLERANCE_DAYS
        ]
        for n, head, label, cells in figure_rows(rows):
            if _key(label) != target:
                continue
            figures = [
                (col, cells[col] * factor)
                for col in wanted
                if col < len(cells) and _number(cells[col])
            ]
            if figures:
                yield served(key), title, n, head, figures


def _items(rows: Sequence[Any]) -> tuple[int, list[Any]] | None:
    """The index and the cells of the row ``items`` among the sheet's first three rows after the
    title, as ``filing_report.column`` finds it; ``None`` where there is none."""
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
