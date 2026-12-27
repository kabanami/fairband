"""A company's record for the Quality rank (spec 2026-12-27 quality rank, 8.1, 8.2 and 8.4): each
measure on synthetic years, its formula, its window and each rule, and the reason a company with
a measure missing has no rank."""

import math
from collections.abc import Sequence
from typing import Any

import pytest

from fairband.engine.quality import KeptYear, QualityYear, read_company, reason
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


def test_the_return_on_capital_is_the_ratio_of_the_sums() -> None:
    record = read_company(kept([10, 20, 30, 40, 50]), TEN, 0.0)
    assert record.return_on_capital == pytest.approx(0.30)
    assert record.years == tuple(
        KeptYear(2016 + i, n, 100.0) for i, n in enumerate([10.0, 20, 30, 40, 50])
    )
    assert reason(record) is None


def test_fewer_than_five_kept_years_give_the_first_reason() -> None:
    record = read_company(kept([10, 20, 30, 40]), TEN, 0.0)
    assert (record.return_on_capital, record.capital_case) == (None, None)
    assert reason(record) == "fewer than five years of return on capital"


@pytest.mark.parametrize(("nopat", "case"), [(5.0, "above"), (-5.0, "below"), (0.0, "below")])
def test_a_capital_sum_at_or_below_zero_is_a_case(nopat: float, case: str) -> None:
    record = read_company(kept([nopat] * 5, capital=-10.0), TEN, 0.0)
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


def test_the_newest_year_of_the_share_change_is_the_newest_with_a_count() -> None:
    years = TEN[:8] + [full(2024, shares_diluted=110.0), full(2025, shares_diluted=None)]
    assert read_company(kept([20] * 5), years, 0.0).share_span == 5  # 2024 against 2019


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


def test_no_balance_sheet_in_three_years_gives_the_fifth_reason() -> None:
    years = TEN[:7] + [full(y, balance=False) for y in (2023, 2024, 2025)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert record.debt_cover is None
    assert reason(record) == "no operating cash flow or balance sheet in the last three years"


def test_the_record_keeps_the_last_ten_kept_years_and_the_differential() -> None:
    record = read_company(kept([20] * 12, first=2014), TEN, 0.02)
    assert [y.year for y in record.years] == list(range(2016, 2026))
    assert record.differential == 0.02
