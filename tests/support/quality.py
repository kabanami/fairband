"""A company's record and rank of the Quality rank for the tests, and a ranking seeded on a test
database through the store (spec 2026-12-27 quality rank, 9): no company is read or ranked."""

import sqlite3
from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

from fairband.engine.quality import KeptYear, Rank, Ranking, Record
from fairband.store.quality import save_ranking, save_record

NOW = datetime(2026, 12, 27, 9, 30, tzinfo=UTC)


def a_record(**changes: Any) -> Record:
    """Five kept years of NOPAT 20 on capital 100, no inflation differential, a return of 0.2,
    gross profitability 0.4, a cash conversion of 0.9 on ten years, no share change over five
    years and a cover of 0.5; with ``changes``."""
    record = Record(
        years=tuple(KeptYear(2021 + i, 20.0, 100.0) for i in range(5)),
        differential=0.0,
        return_on_capital=0.2,
        capital_case=None,
        gross_profitability=0.4,
        cash_conversion=0.9,
        conversion_loss=False,
        conversion_years=10,
        share_change=0.0,
        share_span=5,
        debt_cover=0.5,
    )
    return replace(record, **changes)


def a_rank(quality: float = 73.4, **changes: Any) -> Rank:
    """A rank of ``quality`` with the parts 98.2, 20.0, 42.0, 85.0 and 65.0, five years above the
    hurdle and a spread of 0.1, 2nd of 4 in Consumer Electronics; with ``changes``."""
    rank = Rank(
        quality=quality,
        returns=98.2,
        stability=20.0,
        cash_conversion=42.0,
        dilution=85.0,
        safety=65.0,
        years_above=5,
        relative_spread=0.1,
        group="Consumer Electronics",
        group_kind="industry",
        group_size=4,
        position=2,
    )
    return replace(rank, **changes)


def seed(
    conn: sqlite3.Connection,
    refresh_id: int,
    ranks: Mapping[str, Rank],
    reasons: Mapping[str, str] | None = None,
    at: datetime = NOW,
) -> int:
    """Write ``a_record()`` under each symbol of ``ranks`` and ``reasons``, then a ranking of
    those ranks and reasons on the hurdle 0.09 with no limits, those symbols the universe, at
    ``at`` under the refresh ``refresh_id``; the ranking's id."""
    named = dict(reasons or {})
    symbols = [*ranks, *named]
    for symbol in symbols:
        save_record(conn, symbol, a_record(), refresh_id, at)
    ranking = Ranking(ranks=dict(ranks), reasons=named, hurdle=0.09, low=None, high=None)
    return save_ranking(conn, ranking, symbols, refresh_id, at)
