"""The reviews and their log (spec 2026-11-06 Tier 2, 10.4 to 10.6): a review stored as a snapshot
is, its bridge and override ids beside it; the current review while an override is applied; one
log row for each review written."""

import sqlite3
from collections.abc import Callable
from dataclasses import asdict, replace
from datetime import UTC, date, datetime, timedelta

from support.engine_companies import mature_growth_inputs, universe_deciles

from fairband.engine.overrides import Override
from fairband.engine.review import REVIEW_METHOD, Review, review_company
from fairband.engine.route import value_company
from fairband.policy import load_policy
from fairband.store.db import transaction
from fairband.store.ledger import Writer
from fairband.store.overrides import drop_override, insert_override
from fairband.store.reports import insert_report
from fairband.store.reviews import (
    HeldRow,
    LogRow,
    ReviewKind,
    clear_held,
    held_row,
    held_rows,
    hold_review,
    insert_review,
    latest_review,
    latest_review_on,
    latest_reviews,
    latest_secondary_value,
    latest_stance,
    log_review,
    review_log,
    reviews_for,
    set_held_state,
)
from fairband.store.snapshots import insert_snapshot
from fairband.store.tickers import company_id_of, ensure_company, place, rule_classes

TODAY = date(2026, 10, 31)
NOW = datetime(2026, 11, 6, 9, 30, tzinfo=UTC)
LATER = NOW + timedelta(hours=1)
AGENT = Writer("agent", "claude-opus-5-5", "claude-code/2.1")


def _applied(conn: sqlite3.Connection, symbol: str) -> int:
    """An applied growth.belief override of ``symbol`` at 8%."""
    return insert_override(
        conn,
        symbol,
        "growth.belief",
        0.1,
        0.08,
        "ratio",
        "guidance raised",
        [{"kind": "transcript", "ref": "Q3 call", "note": ""}],
        "lasting",
        None,
        None,
        1,
        AGENT,
        NOW,
        "applied",
        "",
    )


def _review(symbol: str, override_id: int) -> Review:
    """The Mature Growth golden, renamed, under a belief of 8%."""
    policy, deciles = load_policy(), universe_deciles()
    inputs = replace(mature_growth_inputs(), symbol=symbol)
    mechanical = value_company(inputs, deciles, policy, TODAY)
    belief = Override(override_id, "growth.belief", 0.08, "agent", "a", NOW, "r")
    return review_company(inputs, deciles, policy, TODAY, [belief], mechanical)


def test_a_review_reads_back_exactly(conn: sqlite3.Connection) -> None:
    override_id = _applied(conn, "AAPL")
    review = _review("AAPL", override_id)
    review_id = insert_review(conn, review, "AAPL", 4, 2, clock=lambda: NOW)
    assert not conn.in_transaction
    found = latest_review(conn, "AAPL")
    assert found is not None and found.id == review_id
    result, levels = review.result, review.result.levels
    assert levels is not None and result.value is not None
    assert (found.symbol, found.snapshot_id, found.refresh_id, found.created_at) == (
        "AAPL",
        4,
        2,
        NOW,
    )
    assert (found.value, found.buy_level, found.fair_low, found.fair_high, found.trim_level) == (
        result.value,
        levels.buy,
        levels.fair_low,
        levels.fair_high,
        levels.trim,
    )
    assert (found.price_to_value, found.designation, found.refusal) == (
        result.price_to_value,
        result.designation,
        None,
    )
    assert found.mechanical_value == review.mechanical_value != result.value
    assert found.bridge == tuple(asdict(line) for line in review.bridge)
    assert found.bridge[0]["tag"] == "growth.belief" and found.bridge[0]["new"] == 0.08
    assert found.override_ids == (override_id,)
    assert (found.policy_version, found.method_version, found.settings_hash) == (
        result.policy_version,
        result.method_version,
        result.settings_hash,
    )
    assert (found.review_method, found.deciles_refresh_id) == (REVIEW_METHOD, 1)
    assert found.result == result


def test_the_current_review_is_the_held_one_whatever_overrides_are_applied(
    conn: sqlite3.Connection,
) -> None:
    """Spec 2026-11-23 held reviewed value, 5.1 and 5.2: a company's current review is the made
    review it holds, on the newest snapshot a refresh carried it onto. A reading is never it. It
    stays when its override is dropped, as a refresh drops one, and ends when the held review is
    cleared, as an agent's drop of the last override clears it. A copy of a review the company no
    longer holds is not it either."""
    assert latest_review(conn, "AAPL") is None and latest_review_on(conn, 4) is None
    override_id = _applied(conn, "AAPL")
    review = _review("AAPL", override_id)
    made = insert_review(conn, review, "AAPL", 4, None, clock=lambda: NOW)
    insert_review(conn, review, "AAPL", 5, 3, kind="reading", made_id=made, clock=lambda: LATER)
    found = latest_review(conn, "AAPL")
    assert found is not None and (found.id, found.snapshot_id, found.kind) == (made, 4, "made")
    assert latest_review_on(conn, 5) is None  # a reading alone is on snapshot 5
    copy = insert_review(conn, review, "AAPL", 5, 3, kind="held", made_id=made, clock=lambda: LATER)
    insert_review(conn, review, "AAPL", 5, 3, kind="reading", made_id=made, clock=lambda: LATER)
    for found in (latest_review(conn, "AAPL"), latest_review_on(conn, 5)):
        assert found is not None and (found.id, found.snapshot_id, found.kind) == (copy, 5, "held")
    assert {s: r.id for s, r in latest_reviews(conn).items()} == {"AAPL": copy}
    drop_override(conn, override_id, "wrong", LATER)
    found = latest_review(conn, "AAPL")
    assert found is not None and found.id == copy  # a dropped override does not end it
    again = insert_review(conn, review, "AAPL", 6, None, clock=lambda: LATER)
    insert_review(conn, review, "AAPL", 7, 4, kind="held", made_id=made, clock=lambda: LATER)
    found = latest_review(conn, "AAPL")
    assert found is not None and found.id == again  # the copy of the review held before is not
    assert {s: r.id for s, r in latest_reviews(conn).items()} == {"AAPL": again}
    clear_held(conn, "AAPL")
    assert latest_review(conn, "AAPL") is None and latest_reviews(conn) == {}
    assert len(reviews_for(conn, "AAPL")) == 6  # the history stays


def test_latest_reviews_with_two_companies(conn: sqlite3.Connection) -> None:
    apple, micro, gone = _applied(conn, "AAPL"), _applied(conn, "MSFT"), _applied(conn, "GONE")
    insert_review(conn, _review("AAPL", apple), "AAPL", 1, None, clock=lambda: NOW)
    newest = insert_review(conn, _review("AAPL", apple), "AAPL", 3, 2, clock=lambda: LATER)
    other = insert_review(conn, _review("MSFT", micro), "MSFT", 2, None, clock=lambda: NOW)
    insert_review(conn, _review("GONE", gone), "GONE", 4, None, clock=lambda: NOW)
    clear_held(conn, "GONE")
    found = latest_reviews(conn)
    assert list(found) == ["AAPL", "MSFT"]
    assert (found["AAPL"].id, found["MSFT"].id) == (newest, other)


def test_a_made_review_is_held_and_a_reading_is_not(conn: sqlite3.Connection) -> None:
    """Spec 2026-11-23 held reviewed value, 5.1: a made review becomes the one the company holds,
    its state empty. A refresh's reading and its copy of the held review name the made review and
    do not take its place; a newer made review does, and starts with an empty state."""
    assert held_row(conn, "AAPL") is None
    override_id = _applied(conn, "AAPL")
    review = _review("AAPL", override_id)
    made = insert_review(conn, review, "AAPL", 4, None, clock=lambda: NOW)
    assert held_row(conn, "AAPL") == HeldRow(
        "AAPL", made, NOW, None, None, (), None, None, None, None
    )
    reading = insert_review(
        conn, review, "AAPL", 5, 3, kind="reading", made_id=made, clock=lambda: LATER
    )
    copy = insert_review(conn, review, "AAPL", 5, 3, kind="held", made_id=made, clock=lambda: LATER)
    held = held_row(conn, "AAPL")
    assert held is not None and (held.review_id, held.made_at) == (made, NOW)
    rows = {r.id: r for r in reviews_for(conn, "AAPL")}
    assert (rows[made].kind, rows[made].made_id, rows[made].held_id) == ("made", None, made)
    assert (rows[reading].kind, rows[reading].made_id, rows[reading].held_id) == (
        "reading",
        made,
        made,
    )
    assert (rows[copy].kind, rows[copy].made_id, rows[copy].held_id) == ("held", made, made)
    set_held_state(conn, replace(held, early_at=date(2026, 11, 14), reading_value=41.5))
    again = insert_review(conn, review, "AAPL", 6, None, clock=lambda: LATER)
    assert held_row(conn, "AAPL") == HeldRow(
        "AAPL", again, LATER, None, None, (), None, None, None, None
    )
    assert not conn.in_transaction


def test_clearing_the_held_review_leaves_no_row(conn: sqlite3.Connection) -> None:
    apple, micro = _applied(conn, "AAPL"), _applied(conn, "MSFT")
    insert_review(conn, _review("AAPL", apple), "AAPL", 1, None, clock=lambda: NOW)
    other = insert_review(conn, _review("MSFT", micro), "MSFT", 2, None, clock=lambda: NOW)
    assert list(held_rows(conn)) == ["AAPL", "MSFT"]
    clear_held(conn, "AAPL")
    clear_held(conn, "NONE")  # a company that holds none: no change
    assert held_row(conn, "AAPL") is None
    assert {s: h.review_id for s, h in held_rows(conn).items()} == {"MSFT": other}
    assert len(reviews_for(conn, "AAPL")) == 1  # the history stays
    hold_review(conn, "AAPL", 1, LATER)  # holding an earlier review again names it
    found = held_row(conn, "AAPL")
    assert found is not None and (found.review_id, found.made_at) == (1, LATER)


def test_a_company_holds_one_review_under_every_ticker(
    conn: sqlite3.Connection, pair: tuple[str, str]
) -> None:
    """Spec 2026-12-02 share classes, 5.7: a company holds one review. A review held under ALFA
    takes the place of the one held under ALFB, and the one row reads under each of the company's
    tickers, keeping the ticker it was held under; its state is written and cleared under any of
    them. BETA, another company, holds its own."""
    hold_review(conn, "ALFB", 1, NOW)
    hold_review(conn, "BETA", 3, NOW)
    hold_review(conn, "ALFA", 2, LATER)
    assert conn.execute("SELECT COUNT(*) FROM held_reviews").fetchone()[0] == 2
    held = held_row(conn, "ALFB")
    assert held == HeldRow("ALFA", 2, LATER, None, None, (), None, None, None, None)
    assert held_rows(conn) == {"ALFA": held, "ALFB": held, "BETA": held_row(conn, "BETA")}
    set_held_state(conn, replace(held, symbol="ALFB", early_at=date(2026, 11, 14)))
    found = held_row(conn, "ALFA")
    assert found is not None and found.early_at == date(2026, 11, 14)
    clear_held(conn, "ALFB")
    assert held_row(conn, "ALFA") is None and held_row(conn, "ALFB") is None
    assert list(held_rows(conn)) == ["BETA"]


def test_the_current_review_is_the_one_its_company_holds(
    conn: sqlite3.Connection, pair: tuple[str, str]
) -> None:
    """Spec 2026-12-02 share classes, 5.7: a ticker's current review is its own review that
    stands for the review its company holds, whichever ticker it was held under: a copy of the
    review held under ALFA, written on ALFB's snapshot, is ALFB's."""
    override_id = _applied(conn, "ALFA")
    review = _review("ALFA", override_id)
    made = insert_review(conn, review, "ALFA", 4, None, clock=lambda: NOW)
    copy = insert_review(conn, review, "ALFB", 5, 3, kind="held", made_id=made, clock=lambda: NOW)
    found = latest_review(conn, "ALFB")
    assert found is not None and found.id == copy
    assert {s: r.id for s, r in latest_reviews(conn).items()} == {"ALFA": made, "ALFB": copy}


def test_the_state_reads_back_exactly(conn: sqlite3.Connection) -> None:
    """The facts a refresh stores for a held review (spec 5.3): the day a refresh first read it
    again, the newer period's end, the overrides the system dropped, the newest good reading or
    its refusal, and the day a refresh first found a reason."""
    override_id = _applied(conn, "AAPL")
    made = insert_review(conn, _review("AAPL", override_id), "AAPL", 4, None, clock=lambda: NOW)
    dropped = {
        "id": 36,
        "tag": "earnings.nri_gap",
        "reason": "the input the override corrected changed",
        "at": LATER.isoformat(),
    }
    state = HeldRow(
        symbol="AAPL",
        review_id=made,
        made_at=NOW,
        read_again_at=LATER,
        newer_period=date(2026, 12, 26),
        dropped=(dropped,),
        reading_value=291.62000000000006,
        reading_refusal=None,
        reading_at=LATER,
        early_at=date(2026, 11, 14),
    )
    set_held_state(conn, state)
    assert held_row(conn, "AAPL") == state
    refused = replace(state, reading_value=None, reading_refusal="no positive trailing earnings")
    set_held_state(conn, refused)
    assert held_row(conn, "AAPL") == refused
    assert not conn.in_transaction


def test_review_log_by_symbol(conn: sqlite3.Connection) -> None:
    # at, symbol, refresh, snapshot, review, the mechanical phase and value, the reviewed phase
    # and value, the secondary value, the price, the designation and the stance
    first = (NOW, "AAPL", 2, 4, 1, "Mature Growth", 33.5, "Mature Growth", 41.25, None, 150.0)
    other = (NOW, "MSFT", None, 5, 2, "Start-up", None, "Young Growth", 12.0, 14.5, 9.0)
    refused = (LATER, "AAPL", 3, 6, 3, "Mature Growth", 33.5, None, None, None, 151.0)
    ids = [
        log_review(conn, *first, "above", None),
        log_review(conn, *other, None, "bullish"),
        log_review(conn, *refused, "above", None),
    ]
    assert not conn.in_transaction
    assert review_log(conn, "AAPL") == [
        LogRow(ids[2], *refused, "above", None),
        LogRow(ids[0], *first, "above", None),
    ]
    assert [row.id for row in review_log(conn)] == ids[::-1]
    assert review_log(conn, "NONE") == []
    assert {row.kind for row in review_log(conn)} == {None}  # a row written with no kind
    read = log_review(conn, *refused, "above", None, kind="reading")
    assert review_log(conn, "AAPL")[0] == LogRow(read, *refused, "above", None, "reading")


def test_a_company_s_reviews_and_log_are_read_under_any_of_its_tickers(
    conn: sqlite3.Connection, pair: tuple[str, str], new_refresh: Callable[[], int]
) -> None:
    """Spec 2026-12-02 share classes, 5.7 and 5.8: a company's reviews and its log rows are read
    under each of its tickers. ALFB, an earlier main ticker, holds a made review and its log row
    on a snapshot of its own; ALFA, the main ticker now, holds the review's carry and its log row;
    ALFC, a linked ticker, holds the carry's copy on its copy of ALFA's snapshot, with no log row.
    Under each of the three the reviews are ALFA's carry and ALFB's review, the copy left out, and
    the log ALFA's row and ALFB's. BETA, another company, reads its own alone."""
    refresh_id = new_refresh()
    company = company_id_of(conn, "ALFA")
    assert company is not None
    place(conn, "ALFC", "1001")
    rule_classes(conn, {company: ("ALFA", ["ALFC"])}, refresh_id)
    review = _review("ALFA", _applied(conn, "ALFA"))

    def at() -> datetime:
        return NOW

    def snapshot(symbol: str, source: int | None = None) -> int:
        result = replace(review.result, symbol=symbol)
        return insert_snapshot(conn, result, refresh_id, source_snapshot_id=source, clock=at)

    def written(symbol: str, snapshot_id: int, made_id: int | None = None) -> int:
        kind: ReviewKind = "made" if made_id is None else "held"
        return insert_review(
            conn, review, symbol, snapshot_id, refresh_id, kind=kind, made_id=made_id, clock=at
        )

    def logged(symbol: str, snapshot_id: int, review_id: int) -> int:
        figures = ("Mature Growth", 33.5, "Mature Growth", 41.25, None, 150.0, "above", None)
        return log_review(conn, NOW, symbol, refresh_id, snapshot_id, review_id, *figures)

    old = snapshot("ALFB")
    made = written("ALFB", old)
    made_log = logged("ALFB", old, made)
    main = snapshot("ALFA")
    carry = written("ALFA", main, made)
    carry_log = logged("ALFA", main, carry)
    written("ALFC", snapshot("ALFC", main), made)
    other = snapshot("BETA")
    beta = written("BETA", other)
    beta_log = logged("BETA", other, beta)
    for symbol in ("ALFA", "ALFB", "ALFC"):
        assert [r.id for r in reviews_for(conn, symbol)] == [carry, made], symbol
        assert [r.id for r in review_log(conn, symbol)] == [carry_log, made_log], symbol
    assert [r.id for r in reviews_for(conn, "BETA")] == [beta]
    assert [r.id for r in review_log(conn, "BETA")] == [beta_log]


def test_the_latest_secondary_value_and_stance(conn: sqlite3.Connection) -> None:
    """Read from rows written straight to the two tables, each with the company of its ticker
    (spec 2026-12-02 share classes, 5.7), as its write stores it."""
    assert (latest_secondary_value(conn, "AAPL"), latest_stance(conn, "AAPL")) == (None, None)
    with transaction(conn, immediate=True):
        company_id = ensure_company(conn, "AAPL")
        for revision, value, stance in ((1, "40.5", "neutral"), (2, "42.25", "bullish")):
            conn.execute(
                "INSERT INTO secondary_valuations (symbol, snapshot_id, created_at, principal,"
                " parts, firm_value, debt, cash, shares, equity, value_per_share, reason,"
                " evidence, debt_source, cash_source, policy_version, settings_hash,"
                " secondary_method, company_id) VALUES ('AAPL', 1, ?, 'agent', '[]', '1', '0',"
                " '0', '1', '1', ?, 'r', '[]', 's', 's', 'v8', 'h', 'm', ?)",
                (NOW.isoformat(), value, company_id),
            )
            conn.execute(
                "INSERT INTO reports (symbol, revision, mode, stance, sections, snapshot_id,"
                " principal, created_at, company_id)"
                " VALUES ('AAPL', ?, 'full report', ?, '[]', 1, 'agent', ?, ?)",
                (revision, stance, NOW.isoformat(), company_id),
            )
    assert (latest_secondary_value(conn, "AAPL"), latest_stance(conn, "AAPL")) == (
        42.25,
        "bullish",
    )
    assert (latest_secondary_value(conn, "MSFT"), latest_stance(conn, "MSFT")) == (None, None)


def test_the_stance_is_the_company_s_newest_report_s(
    conn: sqlite3.Connection, pair: tuple[str, str]
) -> None:
    """Spec 2026-12-02 share classes, 5.7: the stance the log reads is that of the company's
    newest report, under whichever of its tickers it was written."""
    for symbol, stance in (("ALFA", "hold"), ("ALFB", "buy")):
        insert_report(
            conn, symbol, "full report", stance, [], None, 1, None, None, None, AGENT, NOW
        )
    assert latest_stance(conn, "ALFA") == latest_stance(conn, "ALFB") == "buy"
    assert latest_stance(conn, "BETA") is None
