"""The slides routes (spec 2026-12-17 slides view, 11 and 12; ``method.md`` 16.10): the write of a
report's slide fields and the read of its deck. Neither calls a vendor or a model.

``POST /api/reports/{id}/slides`` takes ``{fields, cites?}`` from any writer: ``fields`` the
document of ``reports.slides`` (version ``fairband-slides/1``), ``cites`` a list of ``{cite, ref,
period?}`` (``reports_api.Cite``), none when left out. The answers, in order: the body's 400,
naming the field, for a body whose ``cites`` is not such a list, since the body is read first; 404
"no report <id>"; 400 with the check's one sentence for a document whose form it does not read
(``reports.slides.Refused``: not an object, another version, the reserved key or a key the fields
do not name); 422 ``{findings: [{where, what, detail}]}`` for every failure of form
(``read_fields``); once the form passes, 400 with the check's one sentence for a document with
cites on a report whose snapshot is no longer the company's latest; and 422 for every failure of
the numbers (``check_deck``). A 422 writes one ``slides`` ledger row "rejected: <n> finding(s)"
that points at no record, and stores nothing. The numbers are checked against the report's
published cites, and for a valuation review those of the full report it reuses
(``reuses_full_report_of``), the document's own cites on the company's latest snapshot, and the
figures the server writes on the deck as text (``slides_page.text_figures``), The business slide's
shares of the document's revenues among them; a kill criterion of the risks slide must be one the
slide may show (``slides_page.slide_criteria``, the read's own set), and the check reads their
texts too; the valuation slide's inputs are held to the room its bridge leaves, by the count of
changes the page draws. A clean document is stored whole as one row of ``report_slides``, its texts
as the check read them (stripped) and its cites each with the source the check resolved, under a
``slides`` ledger row, "slides of <mode> revision <n>", both on the report's company and snapshot,
and answers 201 ``{id, reportId, createdAt}``. A second submit adds a row; the newest is the deck.
The whole write is one immediate transaction, as a report's submission is.

``GET /api/reports/{id}/slides`` answers the deck, its newest row, as ``slides_page.deck_json``
gives it, on the effective policy; 404 "no report <id>" for an unknown report and 404 ``{reason:
"no slides", reportId}`` for a report with no deck, so the page tells the two apart.
"""

import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import asdict
from datetime import datetime
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from fairband.policy import Policy
from fairband.policy.tax import TaxTable
from fairband.reports.check import Finding
from fairband.reports.slides import VERSION, Refused, check_deck, read_fields
from fairband.store.db import transaction
from fairband.store.ledger import Writer, record
from fairband.store.reports import ReportRow, report_row
from fairband.store.slides import insert_slides, latest_slides
from fairband.store.snapshots import latest_snapshot
from fairband.web.agents_api import WriterOf
from fairband.web.reports_api import Cite
from fairband.web.settings_api import effective
from fairband.web.slides_page import (
    deck_json,
    server_parts,
    shares,
    slide_criteria,
    text_figures,
)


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
) -> None:
    """Register the slides routes; ``policy`` is the file's, which the user's settings overlay,
    and ``tax`` the table the statements are taxed with."""

    @app.post("/api/reports/{report_id}/slides", status_code=201, response_model=None)
    def submit(report_id: int, body: SlidesPost, writer: WriterOf) -> dict[str, Any] | JSONResponse:
        """Check the document and store it whole, or reject it whole (module docstring)."""
        cites = [c.model_dump(exclude_none=True) for c in body.cites]
        at = clock()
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
            # the shares of this document's revenues are figures the server writes too
            server = text_figures({**parts, "business": shares(fields["business"])})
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
            if findings:
                return _rejected(conn, writer, at, report, findings)
            slides_id = insert_slides(conn, report.id, VERSION, fields, stored, writer, at)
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
