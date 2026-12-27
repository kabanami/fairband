"""The Quality rank in the database (spec 2026-12-27 quality rank, 9): each company's record and
rank under its main ticker, and the rankings.

``quality`` holds one row a company, under its main ticker: its record, which the value step
writes with its refresh and its time; and what the latest ranking gave the company, the ranking's
id with its rank or the reason it has none. ``quality_rankings`` holds one row a ranking: its
refresh, its version, the required return its hurdles read, the limits of the yearly return, the
counts of ranked and unranked companies and its time. The newest row of ``QUALITY_VERSION`` is
the ranking in force. A company's earlier ranks are not kept.

A record and a rank are stored as JSON of their fields, with no NaN and no infinity: a capital sum
at or below zero is stored as the word of its case, so a record reads back as written and ranks
the same. A figure in a column of its own is its ``repr``, as ``store._codec`` stores a float.
A read builds the record, its ``KeptYear`` years and the rank from those fields by name, so a
change of the fields of ``Record``, ``KeptYear`` or ``Rank`` needs a new ``QUALITY_VERSION``,
whose reads leave the old rows out: under the same version every row on file could fail to read
(``tests/engine/test_quality.py`` pins the fields to the version).

Every read answers the rows of ``QUALITY_VERSION`` alone: a row of another version is no row.
``save_record`` replaces a company's record; a row on file of the same version keeps its ranking,
rank and reason until the next ranking, and a row of another version loses them. ``save_ranking``
writes the ranking's row, each ranked company's rank with no reason and each other company's
reason with no rank, and deletes the row of every company outside the universe.
``row_quality_by_ticker`` answers a company's rank and reason, and no record, under each of its
tickers (spec 2026-12-02 share classes, 5.9): the Screen's rows read them on every load, so the
read parses no record.

Each write is one transaction; it joins the caller's when there is one, so the value step's record
commits with its snapshot. A write begins its own immediate, so the write lock is held before a
row on file is read.
"""

import json
import sqlite3
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import datetime

from fairband.engine.quality import QUALITY_VERSION, KeptYear, Rank, Ranking, Record
from fairband.store._codec import dump_float, dump_stamp, inserted_id, load_float, load_stamp
from fairband.store.db import transaction
from fairband.store.tickers import main_tickers

# A record written over a row on file: the row's ranking, rank and reason stay where the row is of
# the record's version, and are cleared where it is of another. Each SET reads the row on file.
_SAVE_RECORD = (
    "INSERT INTO quality (symbol, version, refresh_id, record, recorded_at) VALUES (?, ?, ?, ?, ?)"
    " ON CONFLICT (symbol) DO UPDATE SET"
    " ranking_id = CASE WHEN version = excluded.version THEN ranking_id END,"
    " rank = CASE WHEN version = excluded.version THEN rank END,"
    " reason = CASE WHEN version = excluded.version THEN reason END,"
    " version = excluded.version, refresh_id = excluded.refresh_id, record = excluded.record,"
    " recorded_at = excluded.recorded_at"
)


@dataclass(frozen=True)
class RankingRow:
    """A ranking: ``hurdle`` is the required return its hurdles read; ``low`` and ``high`` are the
    limits of the yearly return, ``None`` with fewer than two yearly returns; ``ranked`` and
    ``unranked`` count the companies with a rank and with a reason."""

    id: int
    refresh_id: int
    version: str
    hurdle: float
    low: float | None
    high: float | None
    ranked: int
    unranked: int
    made_at: datetime


@dataclass(frozen=True)
class QualityRow:
    """A company's row under its main ticker: its record, the refresh that wrote it and its time;
    and the ranking ``ranking_id`` with the rank it gave or the reason it gave none, all three
    ``None`` before the company's first ranking."""

    symbol: str
    refresh_id: int
    record: Record
    recorded_at: datetime
    ranking_id: int | None
    rank: Rank | None
    reason: str | None


@dataclass(frozen=True)
class RowQuality:
    """What a Screen row reads of a company's row: the rank the latest ranking gave it, or the
    reason it gave none; both ``None`` before the company's first ranking."""

    rank: Rank | None
    reason: str | None


def save_record(
    conn: sqlite3.Connection, symbol: str, record: Record, refresh_id: int, at: datetime
) -> None:
    """Write the company's record under its main ticker ``symbol`` and ``QUALITY_VERSION``, written
    by the refresh ``refresh_id`` at ``at``, in place of the row on file (module docstring)."""
    values = (symbol, QUALITY_VERSION, refresh_id, _dumped(record), dump_stamp(at))
    with transaction(conn, immediate=True):
        conn.execute(_SAVE_RECORD, values)


def records(conn: sqlite3.Connection, symbols: Sequence[str]) -> dict[str, Record]:
    """The records of ``QUALITY_VERSION`` under the symbols of ``symbols`` that hold one, in
    symbol order."""
    rows = conn.execute(
        "SELECT symbol, record FROM quality WHERE version = ?"
        " AND symbol IN (SELECT value FROM json_each(?)) ORDER BY symbol",
        (QUALITY_VERSION, json.dumps(list(symbols))),
    )
    return {str(row["symbol"]): _record(row["record"]) for row in rows}


def save_ranking(
    conn: sqlite3.Connection,
    ranking: Ranking,
    universe: Sequence[str],
    refresh_id: int,
    at: datetime,
) -> int:
    """Write the ranking, made by the refresh ``refresh_id`` at ``at``, in one transaction: its
    row; each ranked company's rank with no reason and each other company's reason with no rank,
    in its row of ``QUALITY_VERSION``; and the delete of the row of every company whose symbol
    ``universe`` does not hold. The ranking's id."""
    head = (
        refresh_id,
        QUALITY_VERSION,
        dump_float(ranking.hurdle),
        dump_float(ranking.low),
        dump_float(ranking.high),
        len(ranking.ranks),
        len(ranking.reasons),
        dump_stamp(at),
    )
    ranks = [(_dumped(rank), symbol) for symbol, rank in ranking.ranks.items()]
    with transaction(conn, immediate=True):
        ranking_id = inserted_id(
            conn.execute(
                "INSERT INTO quality_rankings (refresh_id, version, hurdle, limit_low,"
                " limit_high, ranked, unranked, made_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                head,
            )
        )
        conn.executemany(
            "UPDATE quality SET ranking_id = ?, rank = ?, reason = NULL"
            " WHERE symbol = ? AND version = ?",
            [(ranking_id, text, symbol, QUALITY_VERSION) for text, symbol in ranks],
        )
        conn.executemany(
            "UPDATE quality SET ranking_id = ?, rank = NULL, reason = ?"
            " WHERE symbol = ? AND version = ?",
            [(ranking_id, why, symbol, QUALITY_VERSION) for symbol, why in ranking.reasons.items()],
        )
        conn.execute(
            "DELETE FROM quality WHERE symbol NOT IN (SELECT value FROM json_each(?))",
            (json.dumps(list(universe)),),
        )
    return ranking_id


def ranking_in_force(conn: sqlite3.Connection) -> RankingRow | None:
    """The newest ranking of ``QUALITY_VERSION``, or ``None`` before the first."""
    row = conn.execute(
        "SELECT * FROM quality_rankings WHERE version = ? ORDER BY id DESC LIMIT 1",
        (QUALITY_VERSION,),
    ).fetchone()
    return None if row is None else _ranking_row(row)


def quality_row(conn: sqlite3.Connection, symbol: str) -> QualityRow | None:
    """The row of ``QUALITY_VERSION`` under ``symbol``, a company's main ticker; ``None`` for
    none."""
    row = conn.execute(
        "SELECT * FROM quality WHERE symbol = ? AND version = ?", (symbol, QUALITY_VERSION)
    ).fetchone()
    return None if row is None else _quality_row(row)


def row_quality_by_ticker(conn: sqlite3.Connection) -> dict[str, RowQuality]:
    """The rank and the reason of every row of ``QUALITY_VERSION``, in one read of its symbol, rank
    and reason alone, under the row's own symbol and under each ticker whose company's main ticker
    that symbol is (``store.tickers.main_tickers``)."""
    rows = conn.execute(
        "SELECT symbol, rank, reason FROM quality WHERE version = ?", (QUALITY_VERSION,)
    )
    found = {str(row["symbol"]): RowQuality(_rank(row["rank"]), row["reason"]) for row in rows}
    by_ticker = dict(found)
    for ticker, main in main_tickers(conn).items():
        if main in found:
            by_ticker[ticker] = found[main]
    return by_ticker


def _dumped(item: Record | Rank) -> str:
    """A record or a rank as JSON of its fields, a kept year as an object; ``ValueError`` for a
    NaN or an infinity."""
    return json.dumps(asdict(item), allow_nan=False)


def _record(text: str) -> Record:
    fields = json.loads(text)
    return Record(**(fields | {"years": tuple(KeptYear(**year) for year in fields["years"])}))


def _ranking_row(row: sqlite3.Row) -> RankingRow:
    return RankingRow(
        id=row["id"],
        refresh_id=row["refresh_id"],
        version=row["version"],
        hurdle=float(row["hurdle"]),
        low=load_float(row["limit_low"]),
        high=load_float(row["limit_high"]),
        ranked=row["ranked"],
        unranked=row["unranked"],
        made_at=load_stamp(row["made_at"]),
    )


def _rank(text: str | None) -> Rank | None:
    return None if text is None else Rank(**json.loads(text))


def _quality_row(row: sqlite3.Row) -> QualityRow:
    return QualityRow(
        symbol=row["symbol"],
        refresh_id=row["refresh_id"],
        record=_record(row["record"]),
        recorded_at=load_stamp(row["recorded_at"]),
        ranking_id=row["ranking_id"],
        rank=_rank(row["rank"]),
        reason=row["reason"],
    )
