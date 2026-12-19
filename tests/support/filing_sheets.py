"""Filing reports in FMP's shape for the segment reader's tests (spec 2026-12-19 slides segments,
8), synthetic: a sheet is its title row, its row ``items`` and its rows; a filing is a report of
the invented company ``EXMP`` holding the sheets it is given."""

from collections.abc import Sequence
from typing import Any

from fairband.reports.segments import Filing

SYMBOL = "EXMP"


def sheet(
    title: str,
    spans: Sequence[str | None],
    dates: Sequence[str],
    rows: Sequence[tuple[str, Sequence[Any]]],
) -> list[dict[str, list[Any]]]:
    """A sheet: the title row, ``title`` with ``spans`` as its cells, the row ``items`` with
    ``dates``, then ``rows``, each a label and its cells. ``spans`` shorter than ``dates`` leaves
    the last columns' title cells missing, as FMP stores one span over several columns."""
    return [
        {title: list(spans)},
        {"items": list(dates)},
        *({label: list(cells)} for label, cells in rows),
    ]


def filing(
    year: int, period: str, response_id: int = 1, **sheets: list[dict[str, list[Any]]]
) -> Filing:
    """A filing of ``EXMP`` for the fiscal ``year`` and ``period``, stored as ``response_id``: a
    report holding ``sheets`` in the order given, each named by its keyword with every underscore
    a space."""
    report: dict[str, Any] = {"symbol": SYMBOL, "period": period, "year": year}
    report.update({name.replace("_", " "): rows for name, rows in sheets.items()})
    return Filing(year, period, response_id, report)
