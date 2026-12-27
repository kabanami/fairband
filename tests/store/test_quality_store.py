"""The Quality rank in the database (spec 2026-12-27 quality rank, 9): a company's record under
its main ticker, which reads back as written and ranks the same; the ranking, whose ranks and
reasons replace those on file and whose newest row of the current version is in force; and the
rows of another version, which are not read."""

import sqlite3
from collections.abc import Callable
from datetime import timedelta

import pytest
from support.quality import NOW, a_rank, a_record, seed
from support.tickers import link

from fairband.engine.quality import QUALITY_VERSION, REASONS, Ranking, rank_population
from fairband.store.db import transaction
from fairband.store.quality import (
    QualityRow,
    RankingRow,
    RowQuality,
    quality_row,
    ranking_in_force,
    records,
    row_quality_by_ticker,
    save_ranking,
    save_record,
)

LATER = NOW + timedelta(hours=1)


@pytest.fixture
def refresh_id(new_refresh: Callable[[], int]) -> int:
    """The one refresh row, which the rows cite."""
    return new_refresh()


def test_a_record_reads_back_as_written(conn: sqlite3.Connection, refresh_id: int) -> None:
    save_record(conn, "ACME", a_record(), refresh_id, NOW)
    assert records(conn, ["ACME"]) == {"ACME": a_record()}
    assert records(conn, ["BOLT"]) == {}


def test_a_record_with_a_capital_case_reads_back_and_ranks_the_same(
    conn: sqlite3.Connection, refresh_id: int
) -> None:
    """The case of a capital sum at or below zero is stored as its word, never an infinity, and
    the record read back ranks as the record written."""
    written = {
        "ACME": a_record(return_on_capital=None, capital_case="above"),
        "BOLT": a_record(),
        "CORE": a_record(return_on_capital=0.1),
    }
    for symbol, record in written.items():
        save_record(conn, symbol, record, refresh_id, NOW)
    [text] = conn.execute("SELECT record FROM quality WHERE symbol = 'ACME'").fetchone()
    assert '"capital_case": "above"' in text and "Infinity" not in text
    read = records(conn, list(written))
    assert read == written
    assert rank_population(read, {}, 0.09) == rank_population(written, {}, 0.09)


def test_a_ranking_writes_ranks_and_reasons_and_is_in_force(
    conn: sqlite3.Connection, refresh_id: int
) -> None:
    ranking_id = seed(conn, refresh_id, {"ACME": a_rank()}, {"BOLT": REASONS[0]})
    assert ranking_in_force(conn) == RankingRow(
        id=ranking_id,
        refresh_id=refresh_id,
        version=QUALITY_VERSION,
        hurdle=0.09,
        low=None,
        high=None,
        ranked=1,
        unranked=1,
        made_at=NOW,
    )
    assert quality_row(conn, "ACME") == QualityRow(
        symbol="ACME",
        refresh_id=refresh_id,
        record=a_record(),
        recorded_at=NOW,
        ranking_id=ranking_id,
        rank=a_rank(),
        reason=None,
    )
    bolt = quality_row(conn, "BOLT")
    assert bolt is not None
    assert (bolt.ranking_id, bolt.rank, bolt.reason) == (ranking_id, None, REASONS[0])


def test_a_new_ranking_replaces_the_ranks(conn: sqlite3.Connection, refresh_id: int) -> None:
    """A second ranking gives ACME a reason and BOLT a rank: each loses what it held; the second
    ranking, with its limits, is in force."""
    seed(conn, refresh_id, {"ACME": a_rank()}, {"BOLT": REASONS[0]})
    ranking = Ranking(
        ranks={"BOLT": a_rank(55.0)}, reasons={"ACME": REASONS[1]}, hurdle=0.1, low=-0.25, high=0.6
    )
    second = save_ranking(conn, ranking, ["ACME", "BOLT"], refresh_id, LATER)

    acme, bolt = quality_row(conn, "ACME"), quality_row(conn, "BOLT")
    assert acme is not None and bolt is not None
    assert (acme.ranking_id, acme.rank, acme.reason) == (second, None, REASONS[1])
    assert (bolt.ranking_id, bolt.rank, bolt.reason) == (second, a_rank(55.0), None)
    in_force = ranking_in_force(conn)
    assert in_force is not None
    assert (in_force.id, in_force.hurdle, in_force.low, in_force.high) == (second, 0.1, -0.25, 0.6)
    assert (in_force.ranked, in_force.unranked, in_force.made_at) == (1, 1, LATER)


def test_a_ranking_deletes_a_company_outside_the_universe(
    conn: sqlite3.Connection, refresh_id: int
) -> None:
    seed(conn, refresh_id, {"ACME": a_rank()}, {"BOLT": REASONS[0]})
    ranking = Ranking(ranks={"ACME": a_rank()}, reasons={}, hurdle=0.09, low=None, high=None)
    save_ranking(conn, ranking, ["ACME"], refresh_id, LATER)
    assert quality_row(conn, "BOLT") is None
    assert [r[0] for r in conn.execute("SELECT symbol FROM quality")] == ["ACME"]


def test_a_new_record_keeps_the_rank_on_file(conn: sqlite3.Connection, refresh_id: int) -> None:
    ranking_id = seed(conn, refresh_id, {"ACME": a_rank()})
    save_record(conn, "ACME", a_record(share_change=0.1), refresh_id, LATER)
    assert quality_row(conn, "ACME") == QualityRow(
        symbol="ACME",
        refresh_id=refresh_id,
        record=a_record(share_change=0.1),
        recorded_at=LATER,
        ranking_id=ranking_id,
        rank=a_rank(),
        reason=None,
    )


def test_a_row_of_another_version_is_not_read(conn: sqlite3.Connection, refresh_id: int) -> None:
    """A row and a ranking of another version answer nothing; a record written over the row is of
    the current version and holds no rank, reason or ranking."""
    seed(conn, refresh_id, {"ACME": a_rank()})
    with transaction(conn):
        conn.execute("UPDATE quality SET version = 'fairband-quality/0'")
        conn.execute("UPDATE quality_rankings SET version = 'fairband-quality/0'")
    assert records(conn, ["ACME"]) == {}
    assert quality_row(conn, "ACME") is None
    assert row_quality_by_ticker(conn) == {}
    assert ranking_in_force(conn) is None

    save_record(conn, "ACME", a_record(), refresh_id, LATER)
    acme = quality_row(conn, "ACME")
    assert acme is not None
    assert (acme.ranking_id, acme.rank, acme.reason) == (None, None, None)
    [version] = conn.execute("SELECT version FROM quality WHERE symbol = 'ACME'").fetchone()
    assert version == QUALITY_VERSION


def test_a_record_that_holds_no_number_is_not_written(
    conn: sqlite3.Connection, refresh_id: int
) -> None:
    """JSON holds no NaN: the write raises and leaves no row."""
    with pytest.raises(ValueError):
        save_record(conn, "ACME", a_record(gross_profitability=float("nan")), refresh_id, NOW)
    assert conn.execute("SELECT COUNT(*) FROM quality").fetchone()[0] == 0


def test_a_ranking_leaves_a_row_of_another_version_as_it_was(
    conn: sqlite3.Connection, refresh_id: int
) -> None:
    """A ranking that names a company whose row is of another version gives it no rank and no
    reason: the row keeps the ranking, the rank and the reason it held."""
    seed(conn, refresh_id, {"ACME": a_rank()}, {"BOLT": REASONS[0]})
    with transaction(conn):
        conn.execute("UPDATE quality SET version = 'fairband-quality/0'")
    held = "SELECT symbol, ranking_id, rank, reason FROM quality ORDER BY symbol"
    before = [tuple(row) for row in conn.execute(held)]
    ranking = Ranking(
        ranks={"BOLT": a_rank(55.0)}, reasons={"ACME": REASONS[1]}, hurdle=0.1, low=None, high=None
    )
    save_ranking(conn, ranking, ["ACME", "BOLT"], refresh_id, LATER)
    assert [tuple(row) for row in conn.execute(held)] == before


def test_a_newer_ranking_of_another_version_is_not_in_force(
    conn: sqlite3.Connection, refresh_id: int
) -> None:
    """With a newer ranking of another version on file, the ranking in force is the newest of the
    current version."""
    first = seed(conn, refresh_id, {"ACME": a_rank()})
    ranking = Ranking(ranks={"ACME": a_rank(55.0)}, reasons={}, hurdle=0.1, low=None, high=None)
    newer = save_ranking(conn, ranking, ["ACME"], refresh_id, LATER)
    with transaction(conn):
        conn.execute(
            "UPDATE quality_rankings SET version = 'fairband-quality/2' WHERE id = ?", (newer,)
        )
    in_force = ranking_in_force(conn)
    assert in_force is not None
    assert (in_force.id, in_force.hurdle, in_force.made_at) == (first, 0.09, NOW)


def test_a_linked_ticker_reads_its_company_s_rank_and_reason(
    conn: sqlite3.Connection, refresh_id: int
) -> None:
    """Under the company's main ticker and under each of its other tickers; a ticker with no row
    in the ticker table reads its own row, and a company recorded after the ranking reads no rank
    and no reason."""
    link(conn, "ACME", ["ACME.B"], "1001", refresh_id)
    seed(conn, refresh_id, {"ACME": a_rank(), "BOLT": a_rank(12.0)}, {"CORE": REASONS[0]})
    save_record(conn, "DUNE", a_record(), refresh_id, LATER)
    found = row_quality_by_ticker(conn)
    assert set(found) == {"ACME", "ACME.B", "BOLT", "CORE", "DUNE"}
    assert found["ACME.B"] == found["ACME"] == RowQuality(a_rank(), None)
    assert found["BOLT"] == RowQuality(a_rank(12.0), None)
    assert found["CORE"] == RowQuality(None, REASONS[0])
    assert found["DUNE"] == RowQuality(None, None)


def test_the_writes_join_the_caller_s_transaction(
    conn: sqlite3.Connection, refresh_id: int
) -> None:
    """A record and a ranking written inside the caller's transaction commit or roll back with
    it, as the value step writes a record with its snapshot."""
    ranking = Ranking(ranks={"ACME": a_rank()}, reasons={}, hurdle=0.09, low=None, high=None)
    with pytest.raises(RuntimeError), transaction(conn, immediate=True):
        save_record(conn, "ACME", a_record(), refresh_id, NOW)
        save_ranking(conn, ranking, ["ACME"], refresh_id, NOW)
        raise RuntimeError("the snapshot's write failed")
    assert (quality_row(conn, "ACME"), ranking_in_force(conn)) == (None, None)
