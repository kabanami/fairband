"""The owner's transactions (spec 2026-12-09 portfolio, 8.2 and 8.7): one row a transaction he
records, never changed and never deleted, which two triggers of the table enforce.

The caller gives each row its id (``next_id``). A request's rows share its key, each at its place
in the request, so a request sent twice writes once: ``append`` under a key that has rows writes
nothing and answers them. Each number is kept as the text of its ``Decimal``, so "480.00" reads
back "480.00"; a date is ISO and the time of the write RFC 3339 in UTC. The rows are read by trade
date, then by id (8.3).
"""

import sqlite3
from collections.abc import Sequence
from datetime import datetime

from fairband.portfolio.entries import Transaction
from fairband.store._codec import dump_date, dump_decimal, dump_stamp, load_date, load_decimal
from fairband.store.db import transaction


def all_transactions(conn: sqlite3.Connection) -> list[Transaction]:
    """Every row, by trade date, then by id."""
    rows = conn.execute("SELECT * FROM transactions ORDER BY trade_date, id")
    return [_transaction(r) for r in rows]


def request_rows(conn: sqlite3.Connection, key: str) -> list[Transaction]:
    """The rows written under the request ``key``, by their place in it; ``[]`` for a new key."""
    rows = conn.execute("SELECT * FROM transactions WHERE request_key = ? ORDER BY place", (key,))
    return [_transaction(r) for r in rows]


def next_id(conn: sqlite3.Connection) -> int:
    """One above the greatest id; 1 on an empty table."""
    row = conn.execute("SELECT coalesce(max(id), 0) + 1 FROM transactions").fetchone()
    return int(row[0])


def append(
    conn: sqlite3.Connection, key: str, rows: Sequence[Transaction], at: datetime
) -> list[Transaction]:
    """Write ``rows`` under the request ``key``, each under the id it carries, at its place in
    ``rows`` (0, 1, …) and recorded ``at``, and answer them. Where ``key`` has rows already, write
    nothing and answer those. One transaction, which joins the caller's."""
    with transaction(conn, immediate=True):
        written = request_rows(conn, key)
        if written:
            return written
        for place, row in enumerate(rows):
            conn.execute(
                "INSERT INTO transactions (id, recorded_at, request_key, place, kind, trade_date,"
                " symbol, shares, price, fee, amount, note, reverses)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    row.id,
                    dump_stamp(at),
                    key,
                    place,
                    row.kind,
                    dump_date(row.trade_date),
                    row.symbol,
                    dump_decimal(row.shares),
                    dump_decimal(row.price),
                    dump_decimal(row.fee),
                    dump_decimal(row.amount),
                    row.note,
                    row.reverses,
                ),
            )
    return list(rows)


def _transaction(row: sqlite3.Row) -> Transaction:
    return Transaction(
        id=row["id"],
        kind=row["kind"],
        trade_date=load_date(row["trade_date"]),
        symbol=row["symbol"],
        shares=load_decimal(row["shares"]),
        price=load_decimal(row["price"]),
        fee=load_decimal(row["fee"]),
        amount=load_decimal(row["amount"]),
        note=row["note"],
        reverses=row["reverses"],
    )
