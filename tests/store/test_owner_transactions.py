"""The owner's transactions in the store (spec 2026-12-09 portfolio, 8.2 and 8.7): append-only, a
request's rows written once under its key, read by trade date, then id."""

import sqlite3
from datetime import UTC, datetime

import pytest
from support.portfolio import D9, J15, row

from fairband.store._codec import dump_stamp
from fairband.store.db import transaction
from fairband.store.transactions import all_transactions, append, next_id, request_rows

AT = datetime(2026, 12, 9, 9, 30, tzinfo=UTC)
BUY = row(1, "buy", J15, "MSFT", shares="30", price="480.00", fee="1.00")
CASH = row(2, "opening", D9, amount="24500.00")
MSFT = row(3, "opening", D9, "MSFT", shares="120", price="302.40")


def test_a_request_s_rows_read_by_date_then_id(conn: sqlite3.Connection) -> None:
    assert next_id(conn) == 1
    assert append(conn, "k1", [BUY, CASH, MSFT], AT) == [BUY, CASH, MSFT]
    assert not conn.in_transaction
    assert [t.id for t in all_transactions(conn)] == [2, 3, 1]
    assert next_id(conn) == 4
    assert request_rows(conn, "k1") == [BUY, CASH, MSFT]
    stored = conn.execute(
        "SELECT id, request_key, place, recorded_at FROM transactions ORDER BY id"
    )
    assert [tuple(r) for r in stored] == [
        (1, "k1", 0, dump_stamp(AT)),
        (2, "k1", 1, dump_stamp(AT)),
        (3, "k1", 2, dump_stamp(AT)),
    ]


def test_numbers_are_stored_as_the_text_entered(conn: sqlite3.Connection) -> None:
    append(conn, "k1", [BUY], AT)
    assert tuple(conn.execute("SELECT shares, price, fee FROM transactions").fetchone()) == (
        "30",
        "480.00",
        "1.00",
    )
    [read] = all_transactions(conn)
    assert read == BUY
    assert (str(read.shares), str(read.price), str(read.fee)) == ("30", "480.00", "1.00")


def test_a_repeated_request_key_writes_nothing_and_answers_the_first_rows(
    conn: sqlite3.Connection,
) -> None:
    append(conn, "k1", [BUY], AT)
    assert append(conn, "k1", [CASH, MSFT], AT) == [BUY]
    assert all_transactions(conn) == [BUY]


def test_an_update_and_a_delete_abort(conn: sqlite3.Connection) -> None:
    append(conn, "k1", [BUY], AT)
    with pytest.raises(sqlite3.IntegrityError, match="a transaction is never changed"), conn:
        conn.execute("UPDATE transactions SET note = 'x'")
    with pytest.raises(sqlite3.IntegrityError, match="a transaction is never deleted"), conn:
        conn.execute("DELETE FROM transactions")
    assert all_transactions(conn) == [BUY]


def test_a_row_is_reversed_once(conn: sqlite3.Connection) -> None:
    append(conn, "k1", [CASH], AT)
    first = row(3, "reversal", D9, reverses=2)
    append(conn, "k2", [first], AT)
    with pytest.raises(sqlite3.IntegrityError):
        append(conn, "k3", [row(4, "reversal", D9, reverses=2)], AT)
    assert not conn.in_transaction
    assert all_transactions(conn) == [CASH, first]


def test_rows_inside_a_caller_s_transaction_join_it(conn: sqlite3.Connection) -> None:
    with pytest.raises(RuntimeError, match="the caller fails"), transaction(conn, immediate=True):
        append(conn, "k1", [BUY], AT)
        assert request_rows(conn, "k1") == [BUY]
        raise RuntimeError("the caller fails")
    assert all_transactions(conn) == []
    assert next_id(conn) == 1
