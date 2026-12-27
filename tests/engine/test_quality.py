"""A company's record for the Quality rank (spec 2026-12-27 quality rank, 8.1, 8.2 and 8.4): each
measure on synthetic years, its formula, its window and each rule, and the reason a company with
a measure missing has no rank. Then the ranking of a population (8.2 and 8.3): a rank's formula,
the limits of the yearly return, the hurdle in the company's currency, Safety inside the group,
the mean of the parts and the position. Last, the fields a record and a rank are stored with,
pinned to the rank's version."""

import math
import statistics
from collections.abc import Sequence
from dataclasses import fields, replace
from typing import Any

import pytest

from fairband.engine.quality import (
    QUALITY_VERSION,
    KeptYear,
    QualityYear,
    Rank,
    Ranking,
    Record,
    rank_population,
    read_company,
    reason,
)
from fairband.engine.roic import RoicYear


def kept(nopats: Sequence[float], capital: float = 100.0, first: int = 2016) -> list[RoicYear]:
    return [
        RoicYear(first + i, n, capital, n / capital if capital else None)
        for i, n in enumerate(nopats)
    ]


def full(year: int, **changes: Any) -> QualityYear:
    lines: dict[str, Any] = {
        "gross_profit": 40.0,
        "total_assets": 100.0,
        "cfo": 30.0,
        "capex": -10.0,
        "stock_pay": 2.0,
        "net_income": 20.0,
        "shares_diluted": 100.0,
        "short_term_debt": 10.0,
        "long_term_debt": 40.0,
        "balance": True,
    }
    return QualityYear(year, **(lines | changes))


TEN = [full(y) for y in range(2016, 2026)]


def test_the_return_on_capital_reads_the_last_three_kept_years() -> None:
    record = read_company(kept([10, 10, 20, 30, 40]), TEN, 0.0)
    assert record.return_on_capital == pytest.approx(0.30)  # (20 + 30 + 40) / 300, not 110 / 500
    assert record.years == tuple(
        KeptYear(2016 + i, n, 100.0) for i, n in enumerate([10.0, 10, 20, 30, 40])
    )
    assert reason(record) is None


def test_the_return_on_capital_is_the_ratio_of_the_sums() -> None:
    years = [
        RoicYear(2021, 10.0, 100.0, 0.10),
        RoicYear(2022, 10.0, 100.0, 0.10),
        RoicYear(2023, 10.0, 100.0, 0.10),
        RoicYear(2024, 20.0, 100.0, 0.20),
        RoicYear(2025, 90.0, 200.0, 0.45),
    ]
    # 120 / 400: the sums' ratio, not the mean of 10%, 20% and 45%
    assert read_company(years, TEN, 0.0).return_on_capital == pytest.approx(0.30)


def test_fewer_than_five_kept_years_give_the_first_reason() -> None:
    record = read_company(kept([10, 20, 30, 40]), TEN, 0.0)
    assert (record.return_on_capital, record.capital_case) == (None, None)
    assert reason(record) == "fewer than five years of return on capital"


@pytest.mark.parametrize(("nopat", "case"), [(5.0, "above"), (-5.0, "below"), (0.0, "below")])
def test_a_capital_sum_at_or_below_zero_is_a_case(nopat: float, case: str) -> None:
    record = read_company(kept([nopat] * 5, capital=-10.0), TEN, 0.0)
    assert (record.return_on_capital, record.capital_case) == (None, case)
    assert reason(record) is None


@pytest.mark.parametrize(("nopat", "case"), [(5.0, "above"), (-5.0, "below"), (0.0, "below")])
def test_three_years_of_capital_at_or_below_zero_give_the_case_word(
    nopat: float, case: str
) -> None:
    capitals = [100.0, 100.0, -10.0, -10.0, -10.0]  # the five sum above zero, the last three below
    years = [RoicYear(2021 + i, nopat, c, None) for i, c in enumerate(capitals)]
    record = read_company(years, TEN, 0.0)
    assert (record.return_on_capital, record.capital_case) == (None, case)
    assert reason(record) is None


def test_gross_profitability_is_the_mean_of_the_last_three_years() -> None:
    years = TEN[:7] + [
        full(2023, gross_profit=30.0),
        full(2024, gross_profit=40.0),
        full(2025, gross_profit=50.0),
    ]
    assert read_company(kept([20] * 5), years, 0.0).gross_profitability == pytest.approx(0.40)


def test_gross_profitability_needs_two_of_the_three_years() -> None:
    years = TEN[:7] + [full(2023, total_assets=0.0), full(2024, gross_profit=None), full(2025)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert record.gross_profitability is None
    assert reason(record) == "no gross profit or total assets on file"


def test_the_cash_conversion_reads_the_last_ten_years_with_no_limit() -> None:
    old = full(2015, net_income=1e9)
    record = read_company(kept([20] * 5), [old, *TEN], 0.0)
    assert record.cash_conversion == pytest.approx(0.9)  # (30 - 10 - 2) / 20
    assert (record.conversion_years, record.conversion_loss) == (10, False)
    rich = [full(y, cfo=60.0) for y in range(2016, 2026)]
    assert read_company(kept([20] * 5), rich, 0.0).cash_conversion == pytest.approx(2.4)


def test_stock_pay_not_presented_counts_as_nil() -> None:
    years = [full(y, stock_pay=None) for y in range(2016, 2026)]
    assert read_company(kept([20] * 5), years, 0.0).cash_conversion == pytest.approx(1.0)


def test_a_net_income_sum_at_or_below_zero_is_a_loss() -> None:
    years = [full(y, net_income=-5.0) for y in range(2016, 2026)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.cash_conversion, record.conversion_loss) == (None, True)
    assert reason(record) is None


def test_four_years_of_cash_flow_give_the_third_reason() -> None:
    years = [full(y, cfo=None) for y in range(2016, 2022)] + TEN[6:]
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.cash_conversion, record.conversion_loss, record.conversion_years) == (
        None,
        False,
        4,
    )
    assert reason(record) == "fewer than five years of cash flow and net income"


def test_the_share_change_reads_five_years_back() -> None:
    years = TEN[:9] + [full(2025, shares_diluted=110.0)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.share_change, record.share_span) == (pytest.approx(math.log(1.1)), 5)


def test_the_share_change_falls_back_to_four_years_and_scales() -> None:
    years = (
        TEN[:4] + [full(2020, shares_diluted=None)] + TEN[5:9] + [full(2025, shares_diluted=110.0)]
    )
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.share_change, record.share_span) == (pytest.approx(math.log(1.1) * 5 / 4), 4)


def test_the_share_change_falls_back_to_three_years_and_scales() -> None:
    years = (
        TEN[:4]
        + [full(2020, shares_diluted=None), full(2021, shares_diluted=None)]
        + TEN[6:9]
        + [full(2025, shares_diluted=110.0)]
    )
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.share_change, record.share_span) == (pytest.approx(math.log(1.1) * 5 / 3), 3)


def test_a_count_of_zero_five_years_back_is_read_as_missing() -> None:
    years = (
        TEN[:4] + [full(2020, shares_diluted=0.0)] + TEN[5:9] + [full(2025, shares_diluted=110.0)]
    )
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.share_change, record.share_span) == (pytest.approx(math.log(1.1) * 5 / 4), 4)


def test_the_newest_year_of_the_share_change_is_the_newest_with_a_count() -> None:
    years = TEN[:8] + [full(2024, shares_diluted=110.0), full(2025, shares_diluted=None)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert record.share_span == 5  # 2024 against 2019
    assert record.share_change == pytest.approx(math.log(1.1))


def test_no_count_three_years_back_gives_the_fourth_reason() -> None:
    years = [full(y, shares_diluted=None) for y in range(2016, 2024)] + TEN[8:]
    record = read_company(kept([20] * 5), years, 0.0)
    assert record.share_change is None
    assert reason(record) == "no share count three years back"


def test_the_debt_cover_is_limited_year_by_year() -> None:
    years = TEN[:7] + [full(2023, cfo=25.0), full(2024, cfo=300.0), full(2025, cfo=-500.0)]
    # 25 / 50 = 0.5; 300 / 50 is limited to 1; -500 / 50 to -1
    assert read_company(kept([20] * 5), years, 0.0).debt_cover == pytest.approx(0.5 / 3)


def test_a_year_with_no_debt_has_a_cover_of_one() -> None:
    years = TEN[:7] + [
        full(y, short_term_debt=None, long_term_debt=0.0, cfo=-5.0) for y in (2023, 2024, 2025)
    ]
    assert read_company(kept([20] * 5), years, 0.0).debt_cover == 1.0


def test_a_year_whose_total_debt_is_below_zero_has_a_cover_of_one() -> None:
    years = TEN[:7] + [
        full(y, short_term_debt=-20.0, long_term_debt=10.0) for y in (2023, 2024, 2025)
    ]
    # 30 / -10 would be limited to -1; a total below zero is no debt
    assert read_company(kept([20] * 5), years, 0.0).debt_cover == 1.0


def test_no_balance_sheet_in_three_years_gives_the_fifth_reason() -> None:
    years = TEN[:7] + [full(y, balance=False) for y in (2023, 2024, 2025)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert record.debt_cover is None
    assert reason(record) == "no operating cash flow or balance sheet in the last three years"


def test_a_record_holds_the_last_five_kept_years_and_the_differential() -> None:
    record = read_company(kept([20] * 12, first=2014), TEN, 0.02)
    assert [y.year for y in record.years] == list(range(2021, 2026))
    assert record.differential == 0.02


def record(**changes: Any) -> Record:
    base = read_company(kept([20] * 5), TEN, 0.0)  # 20% in each of five years
    return replace(base, **changes)


def ranked(records: dict[str, Record], groups: dict[str, tuple[str, str]] | None = None) -> Ranking:
    return rank_population(records, groups or {}, 0.09)


def test_a_rank_is_the_share_of_companies_no_better() -> None:
    changes = {"A": 0.3, "B": 0.1, "C": 0.1, "D": -0.2}  # a fall is better
    ranks = ranked({s: record(share_change=x) for s, x in changes.items()}).ranks
    assert [ranks[s].dilution for s in "ABCD"] == [25.0, 75.0, 75.0, 100.0]


def test_a_conversion_above_the_limit_ties_at_100() -> None:
    ranks = ranked(
        {
            "A": record(cash_conversion=1.2),
            "B": record(cash_conversion=2.8),
            "C": record(cash_conversion=0.5),
        }
    ).ranks
    assert [ranks[s].cash_conversion for s in "ABC"] == [100.0, 100.0, pytest.approx(100 / 3)]


def test_a_loss_ranks_below_every_profit() -> None:
    ranks = ranked(
        {
            "A": record(cash_conversion=None, conversion_loss=True),
            "B": record(cash_conversion=-3.0),
            "C": record(),
        }
    ).ranks
    assert ranks["A"].cash_conversion < ranks["B"].cash_conversion < ranks["C"].cash_conversion


def test_the_capital_cases_rank_above_and_below_all() -> None:
    ranks = ranked(
        {
            "A": record(return_on_capital=None, capital_case="above"),
            "B": record(return_on_capital=9.0),
            "C": record(return_on_capital=None, capital_case="below"),
        }
    ).ranks
    assert ranks["A"].returns > ranks["B"].returns > ranks["C"].returns


def test_the_hurdle_follows_the_currency() -> None:
    at_ten = tuple(KeptYear(2021 + i, 10.0, 100.0) for i in range(5))
    ranks = ranked(
        {"USD": record(years=at_ten), "BRL": record(years=at_ten, differential=0.02)}
    ).ranks
    assert (ranks["USD"].years_above, ranks["BRL"].years_above) == (5, 0)  # 9% and 11.18%


def test_the_years_above_the_hurdle_count_out_of_five() -> None:
    fell_before = read_company(kept([5.0] * 5 + [20.0] * 5), TEN, 0.0)  # below the hurdle to 2020
    ranks = ranked({"A": fell_before, "B": record()}).ranks
    assert len(fell_before.years) == 5
    assert (ranks["A"].years_above, ranks["B"].years_above) == (5, 5)
    assert ranks["A"].stability == ranks["B"].stability == 100.0


def test_a_year_with_no_capital_counts_by_its_profit() -> None:
    years = tuple(KeptYear(2021 + i, n, 0.0) for i, n in enumerate([5.0, 5.0, -5.0, 0.0, 5.0]))
    assert ranked({"A": record(years=years), "B": record()}).ranks["A"].years_above == 3


def test_the_limits_are_the_5th_and_95th_percentile_of_the_yearly_returns() -> None:
    wild = tuple(
        KeptYear(2021 + i, n, 100.0) for i, n in enumerate([20.0, 20.0, 20.0, 20.0, 900.0])
    )
    ranking = ranked({"A": record(years=wild), "B": record()})
    returns = [0.2] * 9 + [9.0]
    low, high = (statistics.quantiles(returns, n=20, method="inclusive")[i] for i in (0, -1))
    assert (ranking.low, ranking.high) == (pytest.approx(0.2), pytest.approx(5.04))
    assert (low, high) == (pytest.approx(ranking.low), pytest.approx(ranking.high))
    limited = [0.2, 0.2, 0.2, 0.2, high]  # 9.0 takes the upper limit
    assert ranking.ranks["A"].relative_spread == pytest.approx(
        statistics.pstdev(limited) / statistics.mean(limited)
    )
    assert ranking.ranks["B"].relative_spread == 0.0


def test_a_year_with_no_capital_takes_a_limit_in_the_spread() -> None:
    odd = tuple(
        KeptYear(2021 + i, n, c) for i, (n, c) in enumerate([(20.0, 100.0)] * 4 + [(5.0, 0.0)])
    )
    wild = tuple(
        KeptYear(2021 + i, n, 100.0) for i, n in enumerate([20.0, 20.0, 20.0, 20.0, 900.0])
    )
    ranking = ranked({"A": record(years=odd), "B": record(years=wild)})
    assert ranking.high is not None
    limited = [0.2, 0.2, 0.2, 0.2, ranking.high]  # a profit on no capital: the upper limit
    assert ranking.ranks["A"].relative_spread == pytest.approx(
        statistics.pstdev(limited) / statistics.mean(limited)
    )


def test_a_population_with_no_yearly_return_has_no_limits() -> None:
    years = tuple(KeptYear(2021 + i, 5.0, 0.0) for i in range(5))
    ranking = ranked({"A": record(years=years)})
    assert (ranking.low, ranking.high) == (None, None)
    assert (ranking.ranks["A"].relative_spread, ranking.ranks["A"].stability) == (0.0, 100.0)


def test_a_mean_at_or_below_zero_ranks_last_in_the_spread() -> None:
    losses = tuple(KeptYear(2021 + i, -10.0, 100.0) for i in range(5))
    ranking = ranked({"A": record(years=losses), "B": record(), "C": record()})
    assert ranking.ranks["A"].relative_spread is None
    assert ranking.ranks["A"].stability < ranking.ranks["B"].stability


def test_a_mean_at_or_below_zero_ranks_below_every_spread() -> None:
    def years(nopats: list[float]) -> tuple[KeptYear, ...]:
        return tuple(KeptYear(2021 + i, n, 100.0) for i, n in enumerate(nopats))

    ranking = ranked(
        {
            "A": record(years=years([-30.0] * 4 + [50.0])),
            "B": record(years=years([0.0] * 4 + [50.0])),
            "C": record(),
        }
    )
    a, b = ranking.ranks["A"], ranking.ranks["B"]
    # one year above the hurdle each, so the spread alone parts them: B's 2.0 against A's none
    assert (a.years_above, b.years_above) == (1, 1)
    assert a.relative_spread is None and b.relative_spread == pytest.approx(2.0)
    assert a.stability < b.stability


def test_safety_ranks_inside_the_industry_then_the_sector_then_all() -> None:
    groups = {
        "A": ("Steel", "Materials"),
        "B": ("Steel", "Materials"),
        "C": ("Steel", "Materials"),
        "D": ("Gold", "Materials"),
        "E": ("Airlines", "Industrials"),
    }
    covers = {"A": 0.1, "B": 0.5, "C": 0.9, "D": 0.5, "E": 0.1}
    ranks = ranked({s: record(debt_cover=x) for s, x in covers.items()}, groups).ranks
    assert (ranks["B"].group, ranks["B"].group_kind, ranks["B"].group_size) == (
        "Steel",
        "industry",
        3,
    )
    assert ranks["B"].safety == pytest.approx(200 / 3)
    assert (ranks["D"].group, ranks["D"].group_kind, ranks["D"].group_size) == (
        "Materials",
        "sector",
        4,
    )
    assert ranks["D"].safety == 75.0
    assert (ranks["E"].group, ranks["E"].group_kind, ranks["E"].group_size) == ("", "all", 5)
    assert ranks["E"].safety == 40.0


@pytest.mark.parametrize(
    ("named", "group"), [(("", "Tech"), ("Tech", "sector", 3)), (("", ""), ("", "all", 3))]
)
def test_an_empty_industry_or_sector_name_is_no_group(
    named: tuple[str, str], group: tuple[str, str, int]
) -> None:
    ranks = ranked({s: record() for s in "ABC"}, dict.fromkeys("ABC", named)).ranks
    assert {(r.group, r.group_kind, r.group_size) for r in ranks.values()} == {group}


def test_quality_is_the_rank_of_the_mean_of_the_five_parts() -> None:
    ranks = ranked(
        {
            "A": record(share_change=-0.2, debt_cover=1.0),
            "B": record(share_change=0.1, debt_cover=1.0),
            "C": record(share_change=0.3, debt_cover=0.1),
        }
    ).ranks
    assert [ranks[s].quality for s in "ABC"] == [
        100.0,
        pytest.approx(200 / 3),
        pytest.approx(100 / 3),
    ]


def test_the_position_counts_the_group_s_higher_ranks() -> None:
    groups = {s: ("Steel", "Materials") for s in "ABC"}
    ranks = ranked(
        {
            "A": record(share_change=-0.2),
            "B": record(share_change=0.1),
            "C": record(share_change=0.1),
        },
        groups,
    ).ranks
    assert [ranks[s].position for s in "ABC"] == [1, 2, 2]


def test_a_company_with_a_reason_is_outside_the_population() -> None:
    ranking = ranked({"A": record(), "B": record(gross_profitability=None)})
    assert set(ranking.ranks) == {"A"} and ranking.ranks["A"].quality == 100.0
    assert ranking.reasons == {"B": "no gross profit or total assets on file"}


def test_one_company_ranks_alone() -> None:
    ranking = ranked({"A": record()})
    rank = ranking.ranks["A"]
    assert (rank.quality, rank.returns, rank.stability, rank.safety, rank.position) == (
        100.0,
        100.0,
        100.0,
        100.0,
        1,
    )


def test_no_company_gives_an_empty_ranking() -> None:
    ranking = ranked({})
    assert (ranking.ranks, ranking.reasons, ranking.low, ranking.high, ranking.hurdle) == (
        {},
        {},
        None,
        None,
        0.09,
    )


# The fields stored under ``fairband-quality/2``: a record with its kept years, and a rank, each as
# JSON of its fields (``store.quality``). The record's stored years are ``KeptYear``s;
# ``QualityYear``, the annual lines it is read from, is not stored.
STORED_FIELDS: dict[type, set[str]] = {
    Record: {
        "years",
        "differential",
        "return_on_capital",
        "capital_case",
        "gross_profitability",
        "cash_conversion",
        "conversion_loss",
        "conversion_years",
        "share_change",
        "share_span",
        "debt_cover",
    },
    KeptYear: {"year", "nopat", "capital"},
    Rank: {
        "quality",
        "returns",
        "stability",
        "cash_conversion",
        "dilution",
        "safety",
        "years_above",
        "relative_spread",
        "group",
        "group_kind",
        "group_size",
        "position",
    },
}


def test_the_stored_fields_change_only_with_a_new_version() -> None:
    """A change of these fields needs a new ``QUALITY_VERSION``. A record and a rank are stored as
    JSON of their fields and read back by name (``store.quality``, ``_record`` and ``_rank``), so a
    field added, removed or renamed under the same version can make every row on file fail to
    read: the stage ``quality`` would raise and fail a refresh whose valuations all committed, and
    ``/api/screen`` would answer 500. Every read answers the rows of ``QUALITY_VERSION`` alone, so
    under a new version a row of the old one is no row until the company's next record replaces
    it (the whole-branch review, 2026-12-27)."""
    assert QUALITY_VERSION == "fairband-quality/2"
    for kind, names in STORED_FIELDS.items():
        assert {field.name for field in fields(kind)} == names, kind.__name__
