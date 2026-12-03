"""The company table (spec 2026-12-02 share classes, 5.1): a ticker's company, its main ticker and
its linked tickers, placed by the CIK of its profile and ruled by a full refresh."""

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time

import pytest

from fairband.engine.secondary import Part, secondary_value
from fairband.engine.sensitivity import SensitivityGrid
from fairband.policy import Moat, load_policy
from fairband.store.db import transaction
from fairband.store.guidance import insert_guidance
from fairband.store.inbox import ItemOpen, post_item, work_items
from fairband.store.ledger import OWNER, record
from fairband.store.moat import moat_row, set_moat
from fairband.store.overrides import insert_override
from fairband.store.reports import insert_judgments, insert_report, reports_for
from fairband.store.research import add_finding, add_kill_criterion, add_news_item, add_note
from fairband.store.reviews import held_row, hold_review
from fairband.store.secondary import insert_derivation, insert_secondary
from fairband.store.sensitivities import insert_sensitivity
from fairband.store.tickers import (
    TickerRow,
    company_id_of,
    company_tickers,
    ensure_company,
    hidden_tickers,
    linked_tickers,
    main_ticker,
    main_tickers,
    main_tickers_of_ciks,
    mains_on_file,
    merge,
    place,
    rule_classes,
    same_company,
    ticker_row,
    tickers_of,
)


def test_a_new_cik_makes_a_company_and_its_main_ticker(conn: sqlite3.Connection) -> None:
    row = place(conn, "ALFA", "1001")
    assert (row.cik, row.main, row.linked) == ("1001", True, False)


def test_a_new_ticker_of_a_cik_on_file_joins_hidden(conn: sqlite3.Connection) -> None:
    alfa, alfb = place(conn, "ALFA", "1001"), place(conn, "ALFB", "1001")
    assert alfb.company_id == alfa.company_id
    assert (alfb.main, alfb.linked) == (False, False)
    assert hidden_tickers(conn) == {"ALFB"}
    assert main_ticker(conn, "ALFB") == "ALFA" and same_company(conn, "ALFA", "ALFB")


def test_a_ticker_on_file_keeps_its_company_whatever_its_cik_reads(
    conn: sqlite3.Connection,
) -> None:
    alfa = place(conn, "ALFA", "1001")
    place(conn, "BETA", "2002")
    again = place(conn, "ALFA", "2002")
    assert (again.company_id, again.cik) == (alfa.company_id, "2002")


def test_a_profile_with_no_cik_keeps_the_cik_on_file(conn: sqlite3.Connection) -> None:
    """A profile that gives no CIK (FMP's error object, a field FMP leaves out) says nothing about
    the company: the ticker on file keeps its CIK, and a new ticker of that CIK placed after it
    still joins its company."""
    alfa = place(conn, "ALFA", "1001")
    assert place(conn, "ALFA", None) == alfa
    assert place(conn, "ALFB", "1001").company_id == alfa.company_id


def test_a_ticker_with_no_cik_is_a_company_of_its_own(conn: sqlite3.Connection) -> None:
    assert place(conn, "GAMA", None).company_id != place(conn, "DELT", None).company_id


def test_a_ticker_with_no_row_stands_alone(conn: sqlite3.Connection) -> None:
    assert ticker_row(conn, "NONE") is None and company_id_of(conn, "NONE") is None
    assert main_ticker(conn, "NONE") == "NONE" and linked_tickers(conn, "NONE") == []
    assert same_company(conn, "NONE", "NONE") and not same_company(conn, "NONE", "ELSE")
    assert ticker_row(conn, "NONE") is None  # the reads made no row


def test_ensure_company_gives_a_row_once(conn: sqlite3.Connection) -> None:
    first = ensure_company(conn, "NOTE")
    assert ensure_company(conn, "NOTE") == first
    assert ticker_row(conn, "NOTE") == TickerRow("NOTE", first, None, True, False, None, None)


def test_a_ruling_sets_main_and_linked_and_clears_the_rest(conn: sqlite3.Connection) -> None:
    alfa = place(conn, "ALFA", "1001")
    place(conn, "ALFB", "1001")
    place(conn, "ALFC", "1001")
    rule_classes(conn, {alfa.company_id: ("ALFB", ["ALFA"])}, 7)
    assert main_ticker(conn, "ALFA") == "ALFB" and linked_tickers(conn, "ALFB") == ["ALFA"]
    assert hidden_tickers(conn) == {"ALFC"}
    assert ticker_row(conn, "ALFA").first_refresh_id == 7
    rule_classes(conn, {alfa.company_id: ("ALFB", [])}, 8)
    assert linked_tickers(conn, "ALFB") == [] and ticker_row(conn, "ALFB").first_refresh_id == 7
    assert ticker_row(conn, "ALFB").last_refresh_id == 8


def test_the_main_tickers_on_file_are_those_a_full_refresh_admitted(
    conn: sqlite3.Connection,
) -> None:
    """What a full refresh reads before its ``classes`` stage places a ticker (spec 2026-12-02
    share classes, 5.4): each company's main ticker that a full refresh admitted, one with a
    ``last_refresh_id``. A ticker placed as the main ticker of a new company is not one until a
    refresh rules it, nor is a linked one."""
    assert mains_on_file(conn) == set()
    alfa = place(conn, "ALFA", "1001")
    place(conn, "ALFB", "1001")
    beta = place(conn, "BETA", "2002")
    assert mains_on_file(conn) == set()
    rule_classes(conn, {alfa.company_id: ("ALFB", ["ALFA"])}, 7)
    assert mains_on_file(conn) == {"ALFB"}
    rule_classes(conn, {alfa.company_id: ("ALFA", []), beta.company_id: ("BETA", [])}, 8)
    assert mains_on_file(conn) == {"ALFA", "BETA"}


def test_a_company_lists_its_main_ticker_first_then_the_alphabet(
    conn: sqlite3.Connection,
) -> None:
    """``company_tickers`` gives every row of the company, a hidden one among them, the main
    ticker first; ``linked_tickers`` the linked ones in symbol order, by any ticker of the
    company; a company's ids are its own, and a ticker of another reads none of them."""
    alfa = place(conn, "ALFA", "1001")
    for symbol in ("ALFD", "ALFB", "ALFC"):
        place(conn, symbol, "1001")
    place(conn, "BETA", "2002")
    rule_classes(conn, {alfa.company_id: ("ALFC", ["ALFD", "ALFA"])}, 3)
    assert [r.symbol for r in company_tickers(conn, alfa.company_id)] == [
        "ALFC",
        "ALFA",
        "ALFB",
        "ALFD",
    ]
    assert linked_tickers(conn, "ALFB") == ["ALFA", "ALFD"]
    assert company_id_of(conn, "ALFD") == alfa.company_id
    assert not same_company(conn, "ALFA", "BETA") and linked_tickers(conn, "BETA") == []
    assert company_tickers(conn, alfa.company_id + 99) == []


def test_a_ticker_names_its_company_s_tickers_main_first(conn: sqlite3.Connection) -> None:
    """``tickers_of`` gives the tickers of the ticker's company by any of them, a hidden one's
    among them, the main ticker first, then the others in symbol order; a ticker with no row
    stands alone and is its company's one ticker. A read: it makes no row."""
    alfa = place(conn, "ALFA", "1001")
    for symbol in ("ALFC", "ALFB"):
        place(conn, symbol, "1001")
    rule_classes(conn, {alfa.company_id: ("ALFB", ["ALFA"])}, 3)
    for symbol in ("ALFA", "ALFB", "ALFC"):
        assert tickers_of(conn, symbol) == ["ALFB", "ALFA", "ALFC"], symbol
    assert tickers_of(conn, "NONE") == ["NONE"]
    assert ticker_row(conn, "NONE") is None


def test_a_ruling_names_its_company_and_touches_no_other(conn: sqlite3.Connection) -> None:
    """A company a ruling does not name keeps its main ticker and its dates, and loses its
    linked tickers. A ruling that names a ticker of another company, or one with no row, is
    refused and writes nothing."""
    alfa = place(conn, "ALFA", "1001")
    place(conn, "ALFB", "1001")
    beta = place(conn, "BETA", "2002")
    place(conn, "BETB", "2002")
    rule_classes(
        conn, {alfa.company_id: ("ALFA", ["ALFB"]), beta.company_id: ("BETA", ["BETB"])}, 4
    )
    rule_classes(conn, {alfa.company_id: ("ALFA", ["ALFB"])}, 5)
    assert ticker_row(conn, "BETA") == TickerRow("BETA", beta.company_id, "2002", True, False, 4, 4)
    assert hidden_tickers(conn) == {"BETB"}
    before = [tuple(r) for r in conn.execute("SELECT * FROM tickers ORDER BY symbol")]
    for ruling in ({alfa.company_id: ("BETA", [])}, {alfa.company_id: ("ALFA", ["NONE"])}):
        with pytest.raises(ValueError, match="not a ticker of company"):
            rule_classes(conn, ruling, 6)
        assert [tuple(r) for r in conn.execute("SELECT * FROM tickers ORDER BY symbol")] == before
    assert not conn.in_transaction


def test_a_cik_two_companies_hold_places_a_new_ticker_in_the_older(
    conn: sqlite3.Connection,
) -> None:
    """After a ticker on file takes another company's CIK, two companies hold it; a new ticker
    of that CIK joins the older company, the one with the lower id, whichever row holding the
    CIK was written first: BETA's was, and ALFB, of the older company, took BETA's CIK after."""
    alfa = place(conn, "ALFA", "1001")
    beta = place(conn, "BETA", "2002")
    place(conn, "ALFB", "1001")
    place(conn, "ALFB", "2002")
    assert beta.company_id > alfa.company_id
    assert place(conn, "BETB", "2002").company_id == alfa.company_id


def test_each_ticker_and_each_cik_on_file_names_its_company_s_main_ticker(
    conn: sqlite3.Connection,
) -> None:
    """What the results check reads a filing by (spec 2026-12-02 share classes, 5.9): each ticker
    with a row, a hidden one's too, names its company's main ticker, and each CIK on file names
    the main ticker of the older company that holds it. A ticker with no row and a row with no CIK
    name nothing."""
    assert main_tickers(conn) == {} and main_tickers_of_ciks(conn) == {}
    alfa = place(conn, "ALFA", "1001")
    place(conn, "ALFB", "1001")
    place(conn, "ALFC", "1001")
    place(conn, "BETA", "2002")
    place(conn, "GAMA", None)
    rule_classes(conn, {alfa.company_id: ("ALFB", ["ALFA"])}, 7)
    mains = {"ALFA": "ALFB", "ALFB": "ALFB", "ALFC": "ALFB", "BETA": "BETA", "GAMA": "GAMA"}
    assert main_tickers(conn) == mains
    assert main_tickers_of_ciks(conn) == {"1001": "ALFB", "2002": "BETA"}
    place(conn, "ALFC", "2002")  # two companies hold 2002 now: ALFB's is the older
    assert main_tickers_of_ciks(conn) == {"1001": "ALFB", "2002": "ALFB"}


def test_a_placed_ticker_keeps_a_ruled_row_and_a_company_takes_new_ids(
    conn: sqlite3.Connection,
) -> None:
    """Placing a ticker on file again changes its CIK alone: its main, linked and dates stay as
    the ruling left them. A new company takes a new id, never one in use."""
    alfa = place(conn, "ALFA", "1001")
    place(conn, "ALFB", "1001")
    rule_classes(conn, {alfa.company_id: ("ALFA", ["ALFB"])}, 9)
    placed = place(conn, "ALFB", "2002")
    assert placed == TickerRow("ALFB", alfa.company_id, "2002", False, True, 9, 9)
    ids = {alfa.company_id, ensure_company(conn, "NOTE"), place(conn, "GAMA", None).company_id}
    assert len(ids) == 3
    assert not conn.in_transaction


# Spec 2026-12-02 share classes, 5.7: the research records that carry their company, Task 3's.
ELEVEN = (
    "overrides",
    "notes",
    "findings",
    "kill_criteria",
    "news_items",
    "guidance",
    "derivations",
    "judgments",
    "ledger",
    "secondary_valuations",
    "sensitivities",
)
NOW = datetime(2026, 12, 2, 9, 30, tzinfo=UTC)


@pytest.fixture
def written(conn: sqlite3.Connection, pair: tuple[str, str]) -> sqlite3.Connection:
    """Rows of each of the eleven tables, each made by its module's write, under ALFB, a ticker of
    its company that is not the main one, and under NEWT, a ticker with no row; and a ledger row
    that names no ticker."""
    source = {"kind": "filing", "ref": "10-K 2025, p. 41", "note": None}
    parts = (Part("the business", (100.0,) * 5, 0.03, None),)
    valuation = secondary_value(
        parts=parts, debt=0.0, cash=0.0, shares=100.0, price=15.0, moat="Wide", policy=load_policy()
    )
    grid = SensitivityGrid((0.05,), (0.10, 0.20), ((10.0, 12.5),), None)
    for symbol in ("ALFB", "NEWT"):
        override_id = insert_override(
            conn,
            symbol,
            "growth.belief",
            None,
            0.08,
            "ratio",
            "r",
            [source],
            "lasting",
            None,
            None,
            1,
            OWNER,
            NOW,
            "applied",
            "",
        )
        add_note(conn, symbol, "a note", OWNER, NOW, override_id=override_id)
        add_finding(conn, symbol, date(2026, 7, 31), "a fact", source, OWNER, NOW)
        criterion_id = add_kill_criterion(conn, symbol, "a criterion", OWNER, NOW)
        add_news_item(conn, symbol, date(2026, 11, 2), "h", "s", "t", OWNER, NOW, criterion_id)
        insert_guidance(
            conn,
            symbol,
            "revenue",
            "2026",
            1.0,
            1.2,
            "gaap",
            date(2026, 10, 28),
            "We expect.",
            "response:1",
            OWNER,
            NOW,
            None,
        )
        insert_derivation(
            conn,
            symbol,
            "ratio",
            "snapshot:1/price",
            "snapshot:1/value",
            None,
            2.0,
            None,
            OWNER,
            NOW,
        )
        report_id = insert_report(
            conn, symbol, "full report", "hold", [], None, 1, None, None, None, OWNER, NOW
        )
        judgment = {"judgment": "moat", "decision": "Wide", "override_id": override_id}
        insert_judgments(conn, report_id, symbol, [judgment])
        record(conn, OWNER, NOW, "note", symbol, "notes", 1, summary="a note")
        insert_secondary(
            conn,
            symbol,
            1,
            parts,
            valuation,
            "r",
            [source],
            "statements",
            "statements",
            "v",
            "h",
            None,
            OWNER,
            NOW,
        )
        insert_sensitivity(
            conn, symbol, 1, None, "growth.belief", "return.runway", grid, "v", "h", OWNER, NOW
        )
    record(conn, OWNER, NOW, "derivation", None, "derivations", 1, summary="ratio")
    return conn


@pytest.mark.parametrize("table", ELEVEN)
def test_every_write_fills_the_company(written: sqlite3.Connection, table: str) -> None:
    """``written`` holds rows of each table, each made by its module's write."""
    count = written.execute(
        f"SELECT COUNT(*) FROM {table} WHERE symbol IS NOT NULL AND company_id IS NULL"
    ).fetchone()[0]
    assert count == 0
    assert written.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] >= 2, table


@dataclass(frozen=True)
class Written:
    """What ``records`` wrote under a ticker on a day: the made review the company holds and the
    judged moat class."""

    review_id: int | None
    moat: Moat | None


@pytest.fixture
def records(conn: sqlite3.Connection) -> Callable[..., Written]:
    """``records(symbol, day)`` writes, under the ticker and on the day, by the store's writes: a
    made review that the company holds, a judged moat class, a report and an open work item; with
    ``report_alone``, the report alone. A day's review id is its day of the month, and its class
    Wide on an odd day, else Narrow."""

    def write(symbol: str, day: date, *, report_alone: bool = False) -> Written:
        at = datetime.combine(day, time(9, 30), UTC)
        insert_report(conn, symbol, "full report", "hold", [], None, 1, None, None, None, OWNER, at)
        if report_alone:
            return Written(None, None)
        moat: Moat = "Wide" if day.day % 2 else "Narrow"
        hold_review(conn, symbol, day.day, at)
        set_moat(conn, symbol, moat, OWNER, None, None, at)
        post_item(conn, symbol, "full report", "", None, "owner", OWNER, at)
        return Written(day.day, moat)

    return write


def test_two_companies_become_one(
    conn: sqlite3.Connection, records: Callable[..., Written]
) -> None:
    """Spec 2026-12-02 share classes, 5.1 rule 4 and 5.7: GAMA, written to before any profile
    named it, has no CIK and is the one ticker of its company; its profile then gives ALFA's CIK,
    and the two companies become one. The smaller id stays, ALFA stays the main ticker and GAMA is
    hidden. Of the records one a company is allowed, the newest made review is held and the
    newest class written stands; the reports are numbered again in the order they were written;
    both open work items stay open, and the rule of one holds for the next post. The id that
    went is never given again."""
    gama = ensure_company(conn, "GAMA")  # a write named it before any profile: no CIK
    records("GAMA", date(2026, 11, 1))
    records("GAMA", date(2026, 11, 2), report_alone=True)  # GAMA's second report
    alfa = place(conn, "ALFA", "1001").company_id
    newest = records("ALFA", date(2026, 11, 20))
    row = place(conn, "GAMA", "1001")  # rule 4
    assert row.company_id == min(gama, alfa) == company_id_of(conn, "ALFA")
    assert row.cik == "1001"
    assert main_ticker(conn, "GAMA") == "ALFA" and hidden_tickers(conn) == {"GAMA"}
    held = held_row(conn, "GAMA")
    assert held is not None and held.review_id == newest.review_id
    assert conn.execute("SELECT COUNT(*) FROM held_reviews").fetchone()[0] == 1
    moat = moat_row(conn, "GAMA")
    assert moat is not None and moat.moat == newest.moat
    assert [(r.symbol, r.revision) for r in reports_for(conn, "ALFA")] == [
        ("ALFA", 3),
        ("GAMA", 2),
        ("GAMA", 1),
    ]
    assert len(work_items(conn, "pending")) == 2
    with pytest.raises(ItemOpen):
        post_item(conn, "ALFA", "valuation review", "", None, "owner", OWNER, NOW)
    assert ensure_company(conn, "NEWX") > max(gama, alfa)  # the id that went is not given again
    assert not conn.in_transaction


def test_a_merge_moves_every_record_to_the_id_that_stays(
    conn: sqlite3.Connection, written: sqlite3.Connection
) -> None:
    """Spec 2026-12-02 share classes, 5.7: ``merge`` moves the records of all fifteen tables, the
    eleven ``written`` holds under NEWT and the four of one a company, to the id that stays, the
    smaller whichever company joins: here ALFA's company joins NEWT's, whose main ticker stays
    main. No row is lost: each table holds at the id that stays the rows the two ids held before,
    since neither company held a record of one a company that the other held too. The tickers of
    the joining company are neither main nor linked; ``company_ids`` keeps both ids."""
    alfa, newt = company_id_of(conn, "ALFA"), company_id_of(conn, "NEWT")
    assert alfa is not None and newt is not None and alfa < newt
    rule_classes(conn, {alfa: ("ALFA", ["ALFB"])}, 3)
    hold_review(conn, "NEWT", 7, NOW)
    set_moat(conn, "NEWT", "Wide", OWNER, None, None, NOW)
    post_item(conn, "NEWT", "full report", "", None, "owner", OWNER, NOW)

    def counts(*ids: int) -> dict[str, int]:
        """The rows of each of the fifteen tables that hold one of ``ids``, by table."""
        marks = ", ".join("?" * len(ids))
        return {
            table: conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE company_id IN ({marks})", ids
            ).fetchone()[0]
            for table in (*ELEVEN, "moat_classes", "reports", "work_items", "held_reviews")
        }

    before = counts(alfa, newt)
    assert all(before.values()), before
    assert merge(conn, alfa, newt) == alfa
    assert main_ticker(conn, "ALFA") == "NEWT" and hidden_tickers(conn) == {"ALFA", "ALFB"}
    assert [(r.symbol, r.revision) for r in reports_for(conn, "ALFA")] == [
        ("NEWT", 2),
        ("ALFB", 1),
    ]
    assert set(counts(newt).values()) == {0}
    assert counts(alfa) == before
    ids = [r[0] for r in conn.execute("SELECT id FROM company_ids ORDER BY id")]
    assert alfa in ids and newt in ids
    assert not conn.in_transaction


def test_a_ticker_with_no_cik_and_another_ticker_keeps_its_company(
    conn: sqlite3.Connection,
) -> None:
    """Spec 2026-12-02 share classes, 5.1: rule 4 holds for the one ticker of its company alone.
    GAMA has no CIK and its company holds GAMB too, so when its profile gives ALFA's CIK it keeps
    its company by rule 1 and takes the CIK."""
    gama = ensure_company(conn, "GAMA")
    with transaction(conn, immediate=True):
        conn.execute("INSERT INTO tickers (symbol, company_id) VALUES ('GAMB', ?)", (gama,))
    alfa = place(conn, "ALFA", "1001").company_id
    row = place(conn, "GAMA", "1001")
    assert (row.company_id, row.cik, row.main) == (gama, "1001", True)
    assert company_id_of(conn, "ALFA") == alfa != gama
