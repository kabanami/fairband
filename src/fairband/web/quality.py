"""The Quality rank as the API serves it (spec 2026-12-27 quality rank, 10 and 11): a Screen row's
three fields and the company detail's ``quality``, read from a company's row of the Quality rank
(``store.quality``) and the ranking in force. Nothing is ranked or computed here: every figure is
the stored record's or rank's, unrounded, so the page rounds a rank to its whole number.

A row's fields (``quality_fields``), read from the company's rank and reason alone
(``store.quality.RowQuality``), are ``quality``, the rank, a row key the Screen sorts by;
``qualityParts``, the five part ranks by their JSON names (``returns``, ``stability``,
``cashConversion``, ``dilution``, ``safety``); and ``qualityNote``, the reason a company with a
record has no rank (``engine.quality.REASONS``). The first two are ``None`` without a rank, and
all three without a row: before the company's first record or before its first ranking.

The detail's ``quality`` (``quality_json``) is ``None`` without a row; else the rank, the parts and
the reason as the row has them, the record's measures, the count of its kept years, the group
its Safety is ranked in with the group's size and the company's position there, the ranking's
count of ranked companies and its time, and the rank's version. The count and the time are the
ranking in force's only where that ranking gave the row its rank or reason, else ``None``: a
company recorded after the last ranking was not read by it. The two measures of Stability,
the years above the hurdle and the relative spread, are the rank's and ``None`` without one; the
cash conversion is the record's, without the ranking's limit of 1 (spec 9).
"""

from typing import Any

from fairband.engine.quality import QUALITY_VERSION, Rank
from fairband.store.quality import QualityRow, RankingRow, RowQuality


def quality_fields(row: RowQuality | None) -> dict[str, Any]:
    """A Screen row's three fields from the rank and the reason of the company's row ``row``,
    ``None`` without one (module docstring)."""
    rank = None if row is None else row.rank
    return {
        "quality": None if rank is None else rank.quality,
        "qualityParts": _parts(rank),
        "qualityNote": None if row is None else row.reason,
    }


def quality_json(row: QualityRow | None, ranking: RankingRow | None) -> dict[str, Any] | None:
    """The company detail's ``quality`` from the company's row ``row`` and ``ranking``, the
    ranking in force, each ``None`` without one (module docstring)."""
    if row is None:
        return None
    rank, record = row.rank, row.record
    read = ranking if ranking is not None and row.ranking_id == ranking.id else None
    return {
        "rank": None if rank is None else rank.quality,
        "parts": _parts(rank),
        "reason": row.reason,
        "measures": {
            "returnOnCapital": record.return_on_capital,
            "capitalCase": record.capital_case,
            "grossProfitability": record.gross_profitability,
            "yearsAbove": None if rank is None else rank.years_above,
            "relativeSpread": None if rank is None else rank.relative_spread,
            "cashConversion": record.cash_conversion,
            "conversionLoss": record.conversion_loss,
            "conversionYears": record.conversion_years,
            "shareChange": record.share_change,
            "shareSpan": record.share_span,
            "debtCover": record.debt_cover,
        },
        "years": len(record.years),
        "group": _group(rank),
        "ranked": None if read is None else read.ranked,
        "version": QUALITY_VERSION,
        "rankedAt": None if read is None else read.made_at.isoformat(),
    }


def _parts(rank: Rank | None) -> dict[str, float] | None:
    """The five part ranks of ``rank`` by their JSON names; ``None`` without a rank."""
    if rank is None:
        return None
    return {
        "returns": rank.returns,
        "stability": rank.stability,
        "cashConversion": rank.cash_conversion,
        "dilution": rank.dilution,
        "safety": rank.safety,
    }


def _group(rank: Rank | None) -> dict[str, Any] | None:
    """The group ``rank``'s Safety is ranked in: its name, ``""`` for the population, its kind,
    its size and the company's position there; ``None`` without a rank."""
    if rank is None:
        return None
    return {
        "name": rank.group,
        "kind": rank.group_kind,
        "size": rank.group_size,
        "position": rank.position,
    }
