import sqlite3
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from fairband.engine.types import MECHANICAL
from fairband.store.companies import (
    CompanyRow,
    insert_companies,
    is_listed_only,
    latest_companies,
    latest_company,
    shown_tickers,
)
from fairband.store.tickers import place, rule_classes

T0 = datetime(2026, 11, 1, 9, 30, tzinfo=UTC)


def _company(symbol: str, refresh_id: int, eligible: bool = True) -> CompanyRow:
    return CompanyRow(
        symbol=symbol,
        refresh_id=refresh_id,
        name=f"{symbol} Inc.",
        exchange="NASDAQ",
        sector="Technology",
        industry="Consumer Electronics",
        country="US",
        currency="USD",
        is_adr=False,
        cap_band="mega",
        market_cap=Decimal("3500000000000.50"),
        eligible=eligible,
        exclusion_reason=None if eligible else "excluded industry: Banks",
        observed_at=T0,
    )


def test_insert_companies_and_latest_companies(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    assert latest_companies(conn) == []
    first, second = new_refresh(), new_refresh()
    old = [_company("AAPL", first), _company("XOM", first)]
    aapl, msft = _company("AAPL", second), replace(_company("MSFT", second), is_adr=True)
    bank = replace(_company("BANK", second, eligible=False), market_cap=None)
    insert_companies(conn, old)
    insert_companies(conn, [msft, bank, aapl])
    assert not conn.in_transaction
    assert latest_companies(conn) == [aapl, msft]
    assert latest_companies(conn, eligible_only=False) == [aapl, bank, msft]


def test_latest_companies_skip_a_refresh_that_admitted_none(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    """A full refresh whose screener admitted nobody recorded only excluded rows: the admitted
    companies stay the newest refresh's that admitted any, while all the rows are its own."""
    first, second = new_refresh(), new_refresh()
    aapl, msft = _company("AAPL", first), _company("MSFT", first)
    bank = _company("BANK", second, eligible=False)
    insert_companies(conn, [aapl, msft])
    insert_companies(conn, [bank])
    assert latest_companies(conn) == [aapl, msft]
    assert latest_companies(conn, eligible_only=False) == [bank]
    assert latest_company(conn, "BANK") == bank and latest_company(conn, "AAPL") == aapl

    third = new_refresh()  # a later universe that admits companies again replaces the first
    xom = _company("XOM", third)
    insert_companies(conn, [xom, _company("BANK", third, eligible=False)])
    assert latest_companies(conn) == [xom]


def test_latest_company_reads_the_newest_refresh_for_the_symbol(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    first, second = new_refresh(), new_refresh()
    xom = _company("XOM", first)
    insert_companies(conn, [_company("AAPL", first), xom])
    newer = replace(_company("AAPL", second), market_cap=Decimal(3600000000000))
    insert_companies(conn, [newer])
    assert latest_company(conn, "AAPL") == newer
    assert latest_company(conn, "XOM") == xom
    assert latest_company(conn, "NONE") is None


def test_company_columns_hold_decimal_text_and_utc_time(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    refresh_id = new_refresh()
    insert_companies(conn, [_company("AAPL", refresh_id)])
    row = conn.execute("select market_cap, is_adr, eligible, observed_at from companies").fetchone()
    assert tuple(row) == ("3500000000000.50", 0, 1, "2026-11-01T09:30:00+00:00")


def test_insert_companies_is_one_transaction(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    refresh_id = new_refresh()
    with pytest.raises(sqlite3.IntegrityError):
        insert_companies(conn, [_company("AAPL", refresh_id), _company("MSFT", refresh_id + 99)])
    assert not conn.in_transaction
    assert latest_companies(conn, eligible_only=False) == []


def test_latest_companies_leave_out_the_hidden_tickers(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    """A ticker with a row in ``tickers`` that is neither its company's main ticker nor linked is
    hidden (spec 2026-12-02 share classes, 5.6): it has no row on the Screen. ``mains_only`` also
    leaves out the linked tickers. A ticker with no row in ``tickers`` stands alone and stays."""
    refresh_id = new_refresh()
    alfa, alfb, beta = (_company(s, refresh_id) for s in ("ALFA", "ALFB", "BETA"))
    insert_companies(conn, [alfa, alfb, beta])
    company_id = place(conn, "ALFA", "1001").company_id
    place(conn, "ALFB", "1001")
    assert latest_companies(conn) == [alfa, beta]
    assert latest_companies(conn, mains_only=True) == [alfa, beta]
    rule_classes(conn, {company_id: ("ALFA", ["ALFB"])}, refresh_id)
    assert latest_companies(conn) == [alfa, alfb, beta]
    assert latest_companies(conn, mains_only=True) == [alfa, beta]


def test_every_row_of_the_newest_refresh_keeps_a_hidden_ticker(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    """Without ``eligible_only`` the rows are the newest refresh's, a hidden ticker's among them;
    ``mains_only`` leaves out every ticker that is not its company's main one there too."""
    refresh_id = new_refresh()
    alfa, alfb = _company("ALFA", refresh_id), _company("ALFB", refresh_id)
    bank = _company("BANK", refresh_id, eligible=False)
    insert_companies(conn, [alfa, alfb, bank])
    place(conn, "ALFA", "1001")
    place(conn, "ALFB", "1001")
    assert latest_companies(conn, eligible_only=False) == [alfa, alfb, bank]
    assert latest_companies(conn, eligible_only=False, mains_only=True) == [alfa, bank]


def test_latest_companies_mechanical_only(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    """Spec 2026-12-30 listed-only companies, 5.2 and 5.3: ``mechanical_only`` leaves out an
    admitted row that names no method, with ``mains_only`` and without; the field reads back as it
    was written, and a row that names no method is listed only."""
    refresh_id = new_refresh()
    acme = _company("ACME", refresh_id)
    bank = replace(_company("BANK", refresh_id), industry="Banks - Regional", valued_by=None)
    insert_companies(conn, [acme, bank])
    assert acme.valued_by == "mechanical" and not acme.listed_only
    assert bank.listed_only
    assert latest_companies(conn) == [acme, bank]
    assert latest_companies(conn, mains_only=True) == [acme, bank]
    assert latest_companies(conn, mechanical_only=True) == [acme]
    assert latest_companies(conn, mains_only=True, mechanical_only=True) == [acme]
    assert latest_company(conn, "BANK") == bank


def test_an_excluded_row_is_not_listed_only(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    """A company is listed only when its row is admitted and names no method (spec 2026-12-30
    listed-only companies, 3): a row excluded by its industry names none and is not listed only,
    nor is a row admitted under the mechanical method."""
    refresh_id = new_refresh()
    excluded = replace(_company("SPAC", refresh_id, eligible=False), valued_by=None)
    insert_companies(conn, [excluded])
    stored = latest_company(conn, "SPAC")
    assert stored is not None and stored == excluded and stored.valued_by is None
    assert not stored.listed_only
    assert not _company("ACME", refresh_id).listed_only
    assert latest_companies(conn, eligible_only=False, mechanical_only=True) == []


def test_a_company_is_listed_only_by_its_main_ticker_s_latest_row(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    """Spec 2026-12-30 listed-only companies, 5.5 and 5.7: ``is_listed_only`` reads the latest
    universe row of the ticker's main ticker, so a linked ticker answers as its company does, and
    a later universe that names the method again ends it. An excluded row and a ticker with no row
    are not listed only."""
    first = new_refresh()
    bank = replace(_company("BANK", first), industry="Banks - Regional", valued_by=None)
    linked = replace(_company("BANK.B", first), valued_by=MECHANICAL)  # its own row says nothing
    spac = replace(_company("SPAC", first, eligible=False), valued_by=None)
    insert_companies(conn, [bank, linked, spac, _company("ACME", first)])
    company_id = place(conn, "BANK", "1001").company_id
    place(conn, "BANK.B", "1001")
    rule_classes(conn, {company_id: ("BANK", ["BANK.B"])}, first)
    assert is_listed_only(conn, "BANK") and is_listed_only(conn, "BANK.B")
    assert not is_listed_only(conn, "SPAC")
    assert not is_listed_only(conn, "ACME") and not is_listed_only(conn, "NONE")

    second = new_refresh()  # FMP files the bank under a mechanical industry again
    insert_companies(conn, [replace(bank, refresh_id=second, valued_by=MECHANICAL)])
    assert not is_listed_only(conn, "BANK") and not is_listed_only(conn, "BANK.B")


def test_the_shown_tickers_are_those_of_the_latest_universe(
    conn: sqlite3.Connection, new_refresh: Callable[[], int]
) -> None:
    """``shown_tickers`` gives the tickers among those asked that have a row on the Screen (spec
    2026-12-02 share classes, 5.10): the tickers ``latest_companies`` lists, which leaves out a
    hidden one, an excluded one and one only an older universe admitted; none before any
    universe."""
    asked = ["ALFA", "ALFB", "BETA", "BANK", "OLDY", "NONE"]
    assert shown_tickers(conn, asked) == set()
    first, second = new_refresh(), new_refresh()
    insert_companies(conn, [_company("OLDY", first)])
    alfa, alfb, beta = (_company(s, second) for s in ("ALFA", "ALFB", "BETA"))
    insert_companies(conn, [alfa, alfb, beta, _company("BANK", second, eligible=False)])
    company_id = place(conn, "ALFA", "1001").company_id
    place(conn, "ALFB", "1001")
    assert shown_tickers(conn, asked) == {"ALFA", "BETA"}
    rule_classes(conn, {company_id: ("ALFA", ["ALFB"])}, second)
    assert shown_tickers(conn, asked) == {"ALFA", "ALFB", "BETA"}
    assert shown_tickers(conn, []) == set()
