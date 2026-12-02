"""The moat table in the database: the class in force of each company (spec 2026-11-19 8.3,
8.4; ``method.md`` 4.9).

A row is the file's, the owner's or an agent's (``source``). A file row holds the packaged moat
table's entry: its class, its version and the day it was judged, written by the system with no
reason, evidence or class before it. The owner's or an agent's row is a local change: the class in
force before it (``previous``, ``None`` without one), the reason (an agent's required, the
owner's optional), an agent's evidence as ``{kind, ref, note}`` items, the writer, the day of the
write as ``judged_on``, and the snapshot the company's revalue then wrote (``set_snapshot``). The
history of changes is the ledger's: the caller writes the ledger row.

A company has one class (spec 2026-12-02 share classes, 5.7). The file's rows stay a row a ticker
of the file and hold no company. The owner's or an agent's row is one a company at most: it stores
the company of the ticker it was written under, which ``store.tickers.ensure_company`` gives a
ticker with no row, and keeps the ticker in ``symbol``, so the ticker's file row is not stored
while it stands. Under any of a company's tickers, ``moat_row`` reads the row in force: the
company's own row; else the file's row of its main ticker; else the file's row of another of its
tickers, the first in symbol order. A ticker with no row in ``tickers`` reads its own row.
``moat_classes`` gives that class under each ticker of ``tickers``, and under each symbol of the
table that has no row there.

``load_moat_file`` reads the file into the table. It writes a file row for a ticker the table
lacks, replaces a file row whose class, date or version differs from the file's entry, deletes a
file row whose ticker the file no longer holds, and never touches the owner's or an agent's row,
whatever the file holds. It reads every row once and writes only the differences, so a load on an
unchanged file writes nothing and every ``at`` stays as it was. ``set_moat`` writes the owner's or
an agent's class and removes the company's row under another ticker, which leaves that ticker
with no row until the next load writes its file row; ``file_moat`` returns one company to the
file's entries.

Each write is one transaction; it joins the caller's when there is one, so the caller's ledger row
and revalue commit with it. A write begins its own immediate, so the write lock is held before the
ticker is read (``store.tickers``).
"""

import json
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Literal, cast

from fairband.policy import Moat
from fairband.policy.moat import MoatEntry, MoatTable
from fairband.store._codec import dump_date, dump_stamp, load_date, load_stamp
from fairband.store.db import transaction
from fairband.store.ledger import Principal, Writer
from fairband.store.tickers import company_id_of, company_tickers, ensure_company

type MoatSource = Literal["file", "owner", "agent"]

_COLUMNS = (
    "symbol, class, source, file_version, judged_on, previous, reason, evidence, principal,"
    " actor, client, at, snapshot_id, company_id"
)
_PUT = f"INSERT OR REPLACE INTO moat_classes ({_COLUMNS}) VALUES ({', '.join('?' * 14)})"
# The order in which a company's rows stand (module docstring): its own row, then the file's rows
# of its tickers, the main ticker's first, then by symbol. ``m`` is the table's row and ``o`` its
# ticker's row in ``tickers``.
_IN_FORCE = "m.source = 'file', o.main DESC, m.symbol"


@dataclass(frozen=True)
class MoatRow:
    symbol: str
    moat: Moat
    source: MoatSource
    file_version: str | None
    judged_on: date
    previous: Moat | None
    reason: str | None
    evidence: tuple[dict[str, str | None], ...] | None
    principal: Principal
    actor: str | None
    client: str | None
    at: datetime
    snapshot_id: int | None


@dataclass(frozen=True)
class Loaded:
    """The file rows a load wrote, replaced and deleted."""

    written: int
    replaced: int
    deleted: int


def moat_row(conn: sqlite3.Connection, symbol: str) -> MoatRow | None:
    """The row in force of the ticker's company (module docstring), or ``None`` when the table
    holds none of its rows."""
    company_id = company_id_of(conn, symbol)
    if company_id is None:
        row = conn.execute("SELECT * FROM moat_classes WHERE symbol = ?", (symbol,)).fetchone()
    else:
        row = conn.execute(
            "SELECT m.* FROM moat_classes m JOIN tickers o ON o.symbol = m.symbol"
            f" WHERE o.company_id = ? ORDER BY {_IN_FORCE} LIMIT 1",
            (company_id,),
        ).fetchone()
    return None if row is None else _moat_row(row)


def moat_classes(conn: sqlite3.Connection) -> dict[str, Moat]:
    """The class in force under each ticker whose company has a row, by ticker, in one read
    (module docstring): the screen's rows show it in the Moat column, and read a record's levels
    on it where the record's own result holds no class (spec 2026-11-23 thresholds, 5.3)."""
    rows = conn.execute(
        "SELECT ticker, class FROM (SELECT t.symbol AS ticker, m.class, ROW_NUMBER() OVER"
        f" (PARTITION BY t.symbol ORDER BY {_IN_FORCE}) AS place FROM tickers t"
        " JOIN tickers o ON o.company_id = t.company_id JOIN moat_classes m ON m.symbol = o.symbol)"
        " WHERE place = 1"
        " UNION ALL SELECT m.symbol, m.class FROM moat_classes m"
        " WHERE m.symbol NOT IN (SELECT symbol FROM tickers)"
    )
    return {r[0]: r[1] for r in rows}


def set_moat(
    conn: sqlite3.Connection,
    symbol: str,
    moat: Moat,
    writer: Writer,
    reason: str | None,
    evidence: Sequence[Mapping[str, str | None]] | None,
    at: datetime,
) -> MoatRow:
    """Write the owner's or an agent's class under the ticker in place of the company's own row,
    under whichever of its tickers, with the ticker's company, judged on ``at``'s UTC day, the
    class in force before it as ``previous`` and no snapshot; ``ValueError`` for the system,
    whose rows are the file's."""
    if writer.principal == "system":
        raise ValueError("a moat class is the owner's or an agent's: the system writes the file's")
    with transaction(conn, immediate=True):
        company_id = ensure_company(conn, symbol)
        held = moat_row(conn, symbol)
        row = MoatRow(
            symbol=symbol,
            moat=moat,
            source=cast(MoatSource, writer.principal),
            file_version=None,
            judged_on=at.astimezone(UTC).date(),
            previous=None if held is None else held.moat,
            reason=reason,
            evidence=None if evidence is None else tuple(dict(item) for item in evidence),
            principal=writer.principal,
            actor=writer.actor,
            client=writer.client,
            at=at,
            snapshot_id=None,
        )
        conn.execute(
            "DELETE FROM moat_classes WHERE company_id = ? AND source <> 'file' AND symbol <> ?",
            (company_id, symbol),
        )
        conn.execute(_PUT, _values(row, company_id))
    return row


def file_moat(conn: sqlite3.Connection, symbol: str, table: MoatTable, at: datetime) -> MoatRow:
    """Remove the company's own row and write the file's row for each of its tickers the file
    holds; the row then in force. ``KeyError`` where the file holds none of its tickers, and
    nothing is written."""
    with transaction(conn, immediate=True):
        company_id = company_id_of(conn, symbol)
        tickers = [symbol]
        if company_id is not None:
            tickers = [row.symbol for row in company_tickers(conn, company_id)]
        named = [s for s in tickers if s in table.entries]
        if not named:
            raise KeyError(symbol)
        if company_id is not None:
            conn.execute(
                "DELETE FROM moat_classes WHERE company_id = ? AND source <> 'file'", (company_id,)
            )
        rows = [_file_row(table.entries[s], table.version, at) for s in named]
        conn.executemany(_PUT, [_values(row) for row in rows])
        found = moat_row(conn, symbol)
    if found is None:
        raise RuntimeError(f"{symbol} has no moat row after the file's was written")
    return found


def set_snapshot(conn: sqlite3.Connection, symbol: str, snapshot_id: int) -> None:
    """Cite the snapshot the company's revalue wrote on the row in force under the ticker;
    ``KeyError`` for no row."""
    with transaction(conn, immediate=True):
        row = moat_row(conn, symbol)
        if row is None:
            raise KeyError(symbol)
        conn.execute(
            "UPDATE moat_classes SET snapshot_id = ? WHERE symbol = ?", (snapshot_id, row.symbol)
        )


def load_moat_file(conn: sqlite3.Connection, table: MoatTable, at: datetime) -> Loaded:
    """Read the file into the table, writing only the file rows that differ from it."""
    with transaction(conn, immediate=True):
        rows = conn.execute(
            "SELECT symbol, source, class, judged_on, file_version FROM moat_classes"
        )
        held = {r[0]: (r[1], (r[2], r[3], r[4])) for r in rows}  # source, the file's three fields
        written: list[MoatRow] = []
        replaced: list[MoatRow] = []
        for symbol, entry in table.entries.items():
            if symbol not in held:
                written.append(_file_row(entry, table.version, at))
                continue
            source, kept = held[symbol]
            if source == "file" and kept != (entry.moat, dump_date(entry.judged), table.version):
                replaced.append(_file_row(entry, table.version, at))
        deleted = [
            s for s, (source, _) in held.items() if source == "file" and s not in table.entries
        ]
        if written or replaced:
            conn.executemany(_PUT, [_values(row) for row in written + replaced])
        if deleted:
            conn.executemany(
                "DELETE FROM moat_classes WHERE symbol = ?", [(symbol,) for symbol in deleted]
            )
    return Loaded(len(written), len(replaced), len(deleted))


def _file_row(entry: MoatEntry, version: str, at: datetime) -> MoatRow:
    return MoatRow(
        symbol=entry.symbol,
        moat=entry.moat,
        source="file",
        file_version=version,
        judged_on=entry.judged,
        previous=None,
        reason=None,
        evidence=None,
        principal="system",
        actor=None,
        client=None,
        at=at,
        snapshot_id=None,
    )


def _values(row: MoatRow, company_id: int | None = None) -> tuple[object, ...]:
    """The row's columns as ``_PUT`` writes them: a file row with no company."""
    return (
        row.symbol,
        row.moat,
        row.source,
        row.file_version,
        dump_date(row.judged_on),
        row.previous,
        row.reason,
        None if row.evidence is None else json.dumps(list(row.evidence)),
        row.principal,
        row.actor,
        row.client,
        dump_stamp(row.at),
        row.snapshot_id,
        company_id,
    )


def _moat_row(row: sqlite3.Row) -> MoatRow:
    evidence = row["evidence"]
    return MoatRow(
        symbol=row["symbol"],
        moat=row["class"],
        source=row["source"],
        file_version=row["file_version"],
        judged_on=load_date(row["judged_on"]),
        previous=row["previous"],
        reason=row["reason"],
        evidence=None if evidence is None else tuple(json.loads(evidence)),
        principal=row["principal"],
        actor=row["actor"],
        client=row["client"],
        at=load_stamp(row["at"]),
        snapshot_id=row["snapshot_id"],
    )
