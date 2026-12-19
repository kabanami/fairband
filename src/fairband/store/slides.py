"""A report's slide fields (spec 2026-12-17 slides view, 11).

A row is one submit of the fields an agent writes for a report's slides, stored once the check
passes and never changed: the report, the version of the fields document, the fields and the
cites as JSON (a cite ``{cite, ref, period?, source}``, the source the sentence the check
resolved), the writer and the time, and the table of the quarter by segment the server computed
from the filings at the write, as JSON (spec 2026-12-19 slides segments, 9), or none for a deck
with no such slide. A second submit for a report adds a row; the report's deck is its newest row.
Nothing is deleted. Each write is one transaction; it joins the caller's when there is one, so the
caller's ledger row commits with it.
"""

import json
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from fairband.store._codec import dump_stamp, inserted_id, load_stamp
from fairband.store.db import transaction
from fairband.store.ledger import Principal, Writer


@dataclass(frozen=True)
class SlidesRow:
    id: int
    report_id: int
    version: str
    fields: dict[str, Any]
    cites: tuple[dict[str, Any], ...]
    principal: Principal
    actor: str | None
    client: str | None
    created_at: datetime
    segments: dict[str, Any] | None  # the computed table of the quarter by segment, or none


def insert_slides(
    conn: sqlite3.Connection,
    report_id: int,
    version: str,
    fields: Mapping[str, Any],
    cites: Sequence[Mapping[str, Any]],
    writer: Writer,
    at: datetime,
    segments: Mapping[str, Any] | None = None,
) -> int:
    """Store the report's slide fields, and the table of the quarter by segment computed for them
    when there is one, as a new row; return its id."""
    with transaction(conn):
        cursor = conn.execute(
            "INSERT INTO report_slides (report_id, version, fields, cites, principal, actor,"
            " client, created_at, segments) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                report_id,
                version,
                json.dumps(dict(fields), allow_nan=False),
                json.dumps([dict(c) for c in cites], allow_nan=False),
                writer.principal,
                writer.actor,
                writer.client,
                dump_stamp(at),
                None if segments is None else json.dumps(dict(segments), allow_nan=False),
            ),
        )
        return inserted_id(cursor)


def latest_slides(conn: sqlite3.Connection, report_id: int) -> SlidesRow | None:
    """The report's deck: its newest row, if it has one."""
    row = conn.execute(
        "SELECT * FROM report_slides WHERE report_id = ? ORDER BY id DESC LIMIT 1", (report_id,)
    ).fetchone()
    return None if row is None else _slides(row)


def reports_with_slides(conn: sqlite3.Connection, report_ids: Iterable[int]) -> set[int]:
    """Those of the reports ``report_ids`` that have a deck, in one query; no ids read nothing."""
    wanted = tuple(report_ids)
    if not wanted:
        return set()
    marks = ", ".join("?" * len(wanted))
    rows = conn.execute(
        f"SELECT DISTINCT report_id FROM report_slides WHERE report_id IN ({marks})", wanted
    )
    return {r["report_id"] for r in rows}


def _slides(row: sqlite3.Row) -> SlidesRow:
    return SlidesRow(
        id=row["id"],
        report_id=row["report_id"],
        version=row["version"],
        fields=json.loads(row["fields"]),
        cites=tuple(json.loads(row["cites"])),
        principal=row["principal"],
        actor=row["actor"],
        client=row["client"],
        created_at=load_stamp(row["created_at"]),
        segments=None if row["segments"] is None else json.loads(row["segments"]),
    )
