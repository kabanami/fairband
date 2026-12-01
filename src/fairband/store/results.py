"""The results check's records (spec 2026-11-27 automatic refresh, 4.4).

``results_checks`` holds one row a check that ended: when it started and ended, New York's dates it
asked FMP for, how many filings FMP answered, how many companies it probed and confirmed, the
scoped refresh it started and the class of the fault that ended it early. ``results_candidates``
holds one row a filing that made a company a candidate, keyed by the company and the filing's
``acceptedDate`` as FMP gives it, New York's clock, whose text order is its time order.

A candidate is ``waiting`` until a probe of its company confirms it (``confirmed``) or the check
drops it (``dropped``). A confirmed row goes into one scoped refresh: when that run ends ``done``
the row is ``refreshed``; when it ends otherwise, or the store does not hold it, the row stays
``confirmed`` with no refresh, for a later check to start another. Each write is one transaction;
it joins the caller's when there is one.
"""

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from fairband.store._codec import dump_date, dump_stamp, inserted_id, load_date, load_stamp
from fairband.store.db import transaction

Outcome = Literal["waiting", "confirmed", "refreshed", "dropped"]


@dataclass(frozen=True)
class CheckRow:
    id: int
    started_at: datetime
    finished_at: datetime
    asked_from: date
    asked_to: date
    filings: int  # the rows FMP answered
    probed: int  # the companies probed
    confirmed: int  # the companies this check confirmed
    refresh_id: int | None
    error: str | None  # the class of the fault that ended it early


@dataclass(frozen=True)
class Candidate:
    symbol: str
    accepted_at: str  # as FMP gives it: New York's clock, "YYYY-MM-DD HH:MM:SS"
    form: str
    first_seen_at: datetime
    last_probed_at: datetime | None
    outcome: Outcome
    refresh_id: int | None


def last_check(conn: sqlite3.Connection) -> CheckRow | None:
    """The check that ended last. The stamps are compared as stored: RFC 3339 in UTC, whose text
    order is their time order."""
    row = conn.execute(
        "SELECT * FROM results_checks ORDER BY finished_at DESC, id DESC LIMIT 1"
    ).fetchone()
    return None if row is None else _check(row)


def record_check(conn: sqlite3.Connection, check: CheckRow) -> int:
    """Record a check that ended and return its id; ``check.id`` is not read."""
    with transaction(conn):
        cursor = conn.execute(
            "INSERT INTO results_checks (started_at, finished_at, asked_from, asked_to, filings,"
            " probed, confirmed, refresh_id, error) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                dump_stamp(check.started_at),
                dump_stamp(check.finished_at),
                dump_date(check.asked_from),
                dump_date(check.asked_to),
                check.filings,
                check.probed,
                check.confirmed,
                check.refresh_id,
                check.error,
            ),
        )
    return inserted_id(cursor)


def newest_accepted(conn: sqlite3.Connection) -> dict[str, str]:
    """The time of each company's newest filing on record, whatever its outcome, by symbol."""
    rows = conn.execute(
        "SELECT symbol, MAX(accepted_at) AS accepted_at FROM results_candidates GROUP BY symbol"
    )
    return {r["symbol"]: r["accepted_at"] for r in rows}


def add_candidates(
    conn: sqlite3.Connection, rows: Sequence[tuple[str, str, str]], seen_at: datetime
) -> int:
    """Add each filing ``(symbol, accepted_at, form)`` as a ``waiting`` candidate first seen at
    ``seen_at``, and return how many were added. A filing whose key is on record is kept as it
    is."""
    stamp = dump_stamp(seen_at)
    with transaction(conn):
        cursor = conn.executemany(
            "INSERT INTO results_candidates (symbol, accepted_at, form, first_seen_at, outcome)"
            " VALUES (?, ?, ?, ?, 'waiting') ON CONFLICT (symbol, accepted_at) DO NOTHING",
            [(symbol, accepted_at, form, stamp) for symbol, accepted_at, form in rows],
        )
    return cursor.rowcount


def candidates(conn: sqlite3.Connection, outcome: Outcome) -> list[Candidate]:
    """The candidates of ``outcome``, by the time of their last probe, a row never probed first,
    then by the filing's time and the company."""
    rows = conn.execute(
        "SELECT * FROM results_candidates WHERE outcome = ?"
        " ORDER BY last_probed_at NULLS FIRST, accepted_at, symbol",
        (outcome,),
    )
    return [_candidate(r) for r in rows]


def mark_probed(conn: sqlite3.Connection, symbol: str, at: datetime, confirmed: bool) -> None:
    """Write ``at`` as the last probe of every ``waiting`` row of ``symbol`` and, where the probe
    ``confirmed`` the company, make the rows ``confirmed``."""
    with transaction(conn):
        conn.execute(
            "UPDATE results_candidates SET last_probed_at = ?, outcome = ?"
            " WHERE symbol = ? AND outcome = 'waiting'",
            (dump_stamp(at), "confirmed" if confirmed else "waiting", symbol),
        )


def drop(conn: sqlite3.Connection, keys: Sequence[tuple[str, str]]) -> None:
    """Make the ``waiting`` rows of ``keys``, each ``(symbol, accepted_at)``, ``dropped``."""
    with transaction(conn):
        conn.executemany(
            "UPDATE results_candidates SET outcome = 'dropped'"
            " WHERE symbol = ? AND accepted_at = ? AND outcome = 'waiting'",
            keys,
        )


def set_refresh(conn: sqlite3.Connection, symbols: Sequence[str], refresh_id: int) -> None:
    """Write ``refresh_id`` to the ``confirmed`` rows of ``symbols`` that hold no refresh."""
    with transaction(conn):
        conn.executemany(
            "UPDATE results_candidates SET refresh_id = ?"
            " WHERE symbol = ? AND outcome = 'confirmed' AND refresh_id IS NULL",
            [(refresh_id, symbol) for symbol in symbols],
        )


def settle_refreshes(conn: sqlite3.Connection) -> None:
    """Settle each ``confirmed`` row that holds a refresh by how its run ended. Ended ``done``, the
    row is ``refreshed`` and keeps the id. Ended ``failed``, ``cancelled`` or ``interrupted``, or a
    run the store does not hold, the id is taken off and the row stays ``confirmed``. Still
    ``running``, the row stays as it is."""
    with transaction(conn):
        conn.execute(
            "UPDATE results_candidates SET outcome = 'refreshed'"
            " WHERE outcome = 'confirmed'"
            " AND refresh_id IN (SELECT id FROM refreshes WHERE status = 'done')"
        )
        conn.execute(
            "UPDATE results_candidates SET refresh_id = NULL"
            " WHERE outcome = 'confirmed' AND refresh_id IS NOT NULL"
            " AND refresh_id NOT IN (SELECT id FROM refreshes WHERE status = 'running')"
        )


def _check(row: sqlite3.Row) -> CheckRow:
    return CheckRow(
        id=row["id"],
        started_at=load_stamp(row["started_at"]),
        finished_at=load_stamp(row["finished_at"]),
        asked_from=load_date(row["asked_from"]),
        asked_to=load_date(row["asked_to"]),
        filings=row["filings"],
        probed=row["probed"],
        confirmed=row["confirmed"],
        refresh_id=row["refresh_id"],
        error=row["error"],
    )


def _candidate(row: sqlite3.Row) -> Candidate:
    return Candidate(
        symbol=row["symbol"],
        accepted_at=row["accepted_at"],
        form=row["form"],
        first_seen_at=load_stamp(row["first_seen_at"]),
        last_probed_at=load_stamp(row["last_probed_at"]),
        outcome=row["outcome"],
        refresh_id=row["refresh_id"],
    )
