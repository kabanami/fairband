"""The slides routes (spec 2026-12-17 slides view, 11 and 12; ``method.md`` 16.10): the write of a
report's slide fields and the read of its deck. Neither calls a model; the read calls no vendor,
and the write calls one for a deck with the quarter by segment alone, FMP's filing reports through
the pass-through (spec 2026-12-19 slides segments, 8 and 9).

``POST /api/reports/{id}/slides`` takes ``{fields, cites?}`` from any writer: ``fields`` the
document of ``reports.slides`` (version ``fairband-slides/1``), ``cites`` a list of ``{cite, ref,
period?}`` (``reports_api.Cite``), none when left out. The answers, in order: the body's 400,
naming the field, for a body whose ``cites`` is not such a list, since the body is read first; 404
"no report <id>"; 409 "<symbol> is listed only: Fairband has no method for its industry" for a
report of a listed-only company, named by its main ticker (``listed_only.require_method``; spec
2026-12-30 listed-only companies, 5.7), asked of the report the write reads before the filings
are fetched; 400 with the check's one sentence for a document whose form it does not read
(``reports.slides.Refused``: not an object, another version or a key the fields do not name); 422
``{findings: [{where, what, detail}]}`` for every failure of form (``read_fields``); once the form
passes, 400 with the check's one sentence for a document with cites on a report whose snapshot is
no longer the company's latest; and 422 for every failure of the quarter by segment and of the
numbers (``check_deck``), in one answer, the quarter by segment's first. A 422 writes one
``slides`` ledger row "rejected: <n> finding(s)" that points at no record, and stores nothing. The
numbers are checked against the report's published cites, and for a valuation review those of the
full report it reuses (``reuses_full_report_of``), the document's own cites on the company's
latest snapshot, and the figures the server writes on the deck as text
(``slides_page.text_figures``), The business slide's shares of the document's revenues and the
figures of the quarter by segment's table (``slides_page.segments_figures``) among them; a kill
criterion of the risks slide must be one the slide may show (``slides_page.slide_criteria``, the
read's own set), and the check reads their texts too; the valuation slide's inputs are held to the
room its bridge leaves, by the count of changes the page draws. A clean document is stored whole as
one row of ``report_slides``, its texts as the check read them (stripped), its cites each with the
source the check resolved and the quarter by segment's table where it has one, under a ``slides``
ledger row, "slides of <mode> revision <n>", both on the report's company and snapshot, and answers
201 ``{id, reportId, createdAt}``. A second submit adds a row; the newest is the deck. The whole
write is one immediate transaction, as a report's submission is, after the fetch of the filings.

The quarter by segment (``segments``): before the transaction, on a connection that holds none, the
write reads the report and the fields; where the report exists, the form passes and the document
holds ``segments``, and there alone, it reads the quarters (``slides_page.segment_quarters``, on the
company and the snapshot ``server_parts`` reads) and fetches each filing they need
(``segments.filings_needed``) through the pass-through's kind ``filing-report`` with its fiscal
``year`` and ``period``, as the filing tools ask one (``filings_api``), so the two share one stored
copy, reused whatever its age: a second write calls no vendor. Every other document is answered as
above and fetches nothing. A filing FMP holds none of (stored with its error) is left out: the
newest quarter's is the first finding of the table, which names it (``segments.missing``), an
earlier one's a dash. Each finding of the fetch stands at ``segments`` in fixed words, never a
vendor's, which may carry the call's URL and its key: no quarter, ``segments.NO_QUARTER``; no
pass-through, a server with no FMP key (``NO_KEY``), or a plan that does not serve the route
(``UNSERVED``), "leave segments out"; the pass-throughs busy (``BUSY_AGAIN``) or a failed call
(``FAILED_AGAIN``), "send the deck again", the first failure ending the fetch; and a report stored
between that read and the transaction, so nothing was fetched, the same (``LATE_AGAIN``). In the
transaction the table is computed from the filings (``segments.table``) and stored with
``currency``, the reporting currency of the quarters (``server_parts``' ``quarter``).

``GET /api/reports/{id}/slides`` answers the deck, its newest row, as ``slides_page.deck_json``
gives it, on the effective policy, the quarter by segment's table as stored, no filing read; 404
"no report <id>" for an unknown report and 404 ``{reason: "no slides", reportId}`` for a report
with no deck, so the page tells the two apart.
"""

import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from fairband.policy import Policy
from fairband.policy.tax import TaxTable
from fairband.refresh.passthrough import NotServed, Passthrough, PassthroughBusy
from fairband.reports.check import Finding
from fairband.reports.segments import NO_QUARTER, NO_REPORT, Filing, filings_needed, table
from fairband.reports.segments import Quarter as SegmentQuarter
from fairband.reports.slides import VERSION, Deck, Refused, check_deck, read_fields
from fairband.store.db import transaction
from fairband.store.ledger import Writer, record
from fairband.store.reports import ReportRow, report_row
from fairband.store.slides import insert_slides, latest_slides
from fairband.store.snapshots import latest_snapshot, snapshot_row
from fairband.store.tickers import main_ticker
from fairband.vendors.http import VendorError
from fairband.web.agents_api import WriterOf
from fairband.web.listed_only import require_method
from fairband.web.reports_api import Cite
from fairband.web.settings_api import effective
from fairband.web.slides_page import (
    deck_json,
    segment_quarters,
    segments_figures,
    server_parts,
    shares,
    slide_criteria,
    text_figures,
)

FILING_REPORT = "filing-report"  # the pass-through's kind the filings are fetched by
SEGMENTS = "segments"  # the key of the quarter by segment, where a finding of its fetch stands
# The findings of a fetch of the filings that read none, each a fixed sentence: a vendor's message
# may carry the call's URL and its parameters, so none of it reaches an answer or a ledger row.
# The server can read no quarterly report without a key or on a plan that serves none
# (``segments.NO_REPORT``); a passing failure is to be sent again (``NOT_READ``).
NOT_READ = "a filing report not read"
NO_KEY = "the server holds no FMP key to read a quarterly report with: leave segments out"
UNSERVED = "FMP's plan does not serve filing reports: leave segments out"
BUSY_AGAIN = "the pass-throughs are busy: send the deck again"
FAILED_AGAIN = "FMP's call for a filing report failed: send the deck again"
# A report stored between the read before the transaction and the transaction, so nothing was
# fetched for its deck.
LATE_AGAIN = "the report was stored as the deck was read: send the deck again"


class SlidesPost(BaseModel):
    """The document and its own cites. ``fields`` is read by the check, which refuses one that is
    not an object in its own sentence."""

    fields: Any
    cites: list[Cite] = []


def add_slides_routes(
    app: FastAPI,
    conn_factory: Callable[[], sqlite3.Connection],
    policy: Policy,
    tax: TaxTable,
    clock: Callable[[], datetime],
    passthrough: Passthrough | None,
) -> None:
    """Register the slides routes; ``policy`` is the file's, which the user's settings overlay,
    ``tax`` the table the statements are taxed with, and ``passthrough`` fetches the filings of a
    deck's quarter by segment, ``None`` on a server with no FMP key."""

    @app.post("/api/reports/{report_id}/slides", status_code=201, response_model=None)
    def submit(report_id: int, body: SlidesPost, writer: WriterOf) -> dict[str, Any] | JSONResponse:
        """Check the document and store it whole, or reject it whole (module docstring)."""
        cites = [c.model_dump(exclude_none=True) for c in body.cites]
        at = clock()
        with closing(conn_factory()) as conn:  # no transaction: the fetch is a vendor call
            found = report_row(conn, report_id)
            if found is not None:  # else the transaction's 404, or a report stored since
                require_method(conn, main_ticker(conn, found.symbol))
            filed = _filed(conn, passthrough, found, body.fields)
        with closing(conn_factory()) as conn, transaction(conn, immediate=True):
            report = _report(conn, report_id)
            with _refusals():
                deck, findings = read_fields(body.fields)
            if deck is None:
                return _rejected(conn, writer, at, report, findings)
            # the document as the check read it, its texts stripped and no field added, so a
            # figure field's text is the one the read's footnotes are keyed by
            fields = {"version": VERSION, **deck.model_dump(exclude_unset=True)}
            current = effective(conn, policy)
            parts = server_parts(conn, report, current, tax)
            refused, segments = _segments(deck, filed, parts["quarter"]["currency"])
            # the shares of this document's revenues are figures the server writes too, and so
            # are the figures of its quarter by segment
            server = text_figures({**parts, "business": shares(fields["business"])})
            if segments is not None:
                server += segments_figures(segments, segments["currency"])
            latest = latest_snapshot(conn, report.symbol)
            assert latest is not None  # a report is stored on its company's snapshot
            criteria = slide_criteria(conn, report)
            reused_of = report.reuses_full_report_of
            reused = None if reused_of is None else report_row(conn, reused_of)
            with _refusals():
                findings, stored = check_deck(
                    conn,
                    report,
                    reused,
                    deck,
                    cites,
                    server,
                    {c.id: c.text for c in criteria},
                    _changes(parts),
                    latest.id,
                    current,
                    tax,
                )
            if refused or findings:
                return _rejected(conn, writer, at, report, [*refused, *findings])
            slides_id = insert_slides(
                conn, report.id, VERSION, fields, stored, writer, at, segments=segments
            )
            record(
                conn,
                writer,
                at,
                "slides",
                report.symbol,
                "report_slides",
                slides_id,
                snapshot_id=report.snapshot_id,
                summary=f"slides of {report.mode} revision {report.revision}",
            )
            return {"id": slides_id, "reportId": report.id, "createdAt": at.isoformat()}

    @app.get("/api/reports/{report_id}/slides")
    def slides(report_id: int) -> dict[str, Any]:
        with closing(conn_factory()) as conn:
            report = _report(conn, report_id)
            row = latest_slides(conn, report.id)
            if row is None:
                raise HTTPException(404, {"reason": "no slides", "reportId": report.id})
            return deck_json(conn, report, row, effective(conn, policy), tax)


@dataclass(frozen=True)
class _Filed:
    """What the write read of the filings before its transaction (module docstring): the quarters
    of the quarter by segment, the newest first, and the filings on file among those they need by
    their fiscal year and period; or the one finding where it read none."""

    quarters: tuple[SegmentQuarter, ...]
    filings: dict[tuple[int, str], Filing]
    finding: Finding | None = None


def _filed(
    conn: sqlite3.Connection, passthrough: Passthrough | None, report: ReportRow | None, posted: Any
) -> _Filed | None:
    """The quarters of the posted deck's quarter by segment of ``report``, the report as the write
    read it before its transaction, and their filings, each fetched through ``passthrough`` outside
    any transaction; ``None`` where the write takes the path of a document with no ``segments``: no
    report, a document the check refuses or whose form fails, which the transaction answers as for
    any document, or no ``segments``. The first failure of a fetch ends it, its finding in fixed
    words; a filing FMP holds none of is left out."""
    if report is None:
        return None
    try:
        deck, _ = read_fields(posted)
    except Refused:
        return None
    if deck is None or deck.segments is None:
        return None
    snapshot = snapshot_row(conn, report.snapshot_id)
    assert snapshot is not None  # a report is stored on its company's snapshot
    company = main_ticker(conn, report.symbol)
    quarters = tuple(segment_quarters(conn, company, snapshot))
    if not quarters:
        return _Filed((), {}, Finding(SEGMENTS, NO_REPORT, NO_QUARTER))
    if passthrough is None:
        return _Filed(quarters, {}, Finding(SEGMENTS, NO_REPORT, NO_KEY))
    filings: dict[tuple[int, str], Filing] = {}
    for year, period in filings_needed(quarters):
        asked = {"year": str(year), "period": period}  # as the filing tools ask, one stored copy
        try:
            fetched = passthrough.fetch(FILING_REPORT, company, asked)[FILING_REPORT]
        except NotServed:
            return _Filed(quarters, {}, Finding(SEGMENTS, NO_REPORT, UNSERVED))
        except PassthroughBusy:
            return _Filed(quarters, {}, Finding(SEGMENTS, NOT_READ, BUSY_AGAIN))
        except VendorError:
            return _Filed(quarters, {}, Finding(SEGMENTS, NOT_READ, FAILED_AGAIN))
        if fetched.row.error is None:  # else FMP holds no such report: stored with its error
            filings[year, period] = Filing(year, period, fetched.row.id, fetched.payload)
    return _Filed(quarters, filings)


def _segments(
    deck: Deck, filed: _Filed | None, currency: str
) -> tuple[list[Finding], dict[str, Any] | None]:
    """The findings of the deck's quarter by segment and its table with ``currency``, the
    reporting currency of its quarters, as the write stores it: none of either for a deck with no
    ``segments``; else the table (``segments.table``), or no table and the table's findings, the
    fetch's finding, or that of a report the read before the transaction did not find."""
    if deck.segments is None:
        return [], None
    if filed is None:
        return [Finding(SEGMENTS, NOT_READ, LATE_AGAIN)], None
    if filed.finding is not None:
        return [filed.finding], None
    found, computed = table(deck.segments, filed.quarters, filed.filings)
    return found, None if computed is None else {"currency": currency, **computed}


def _changes(parts: dict[str, Any]) -> int:
    """The changes the valuation slide's bridge draws: its lines where it holds both values, as
    the page walks it, else none."""
    bridge = parts["valuation"]["bridge"]
    if bridge is None or bridge["mechanicalValue"] is None or bridge["reviewedValue"] is None:
        return 0
    return len(bridge["lines"])


@contextmanager
def _refusals() -> Iterator[None]:
    """A document the check refuses as the 400 of its one sentence."""
    try:
        yield
    except Refused as exc:
        raise HTTPException(400, str(exc)) from None


def _report(conn: sqlite3.Connection, report_id: int) -> ReportRow:
    found = report_row(conn, report_id)
    if found is None:
        raise HTTPException(404, f"no report {report_id}")
    return found


def _rejected(
    conn: sqlite3.Connection,
    writer: Writer,
    at: datetime,
    report: ReportRow,
    findings: list[Finding],
) -> JSONResponse:
    """The 422 of a rejected document and its ledger row, which points at no record."""
    n = len(findings)
    summary = f"rejected: {n} finding{'' if n == 1 else 's'}"
    record(
        conn,
        writer,
        at,
        "slides",
        report.symbol,
        None,
        None,
        snapshot_id=report.snapshot_id,
        summary=summary,
    )
    return JSONResponse({"findings": [asdict(f) for f in findings]}, status_code=422)
