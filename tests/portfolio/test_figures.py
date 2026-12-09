"""The figures at a price (spec 2026-12-09 portfolio, 9), held to the worked example of 8.4."""

from datetime import date
from decimal import Decimal

import pytest
from support.portfolio import AT, CENT, EXAMPLE, FOUR, M1, SPLIT, row

from fairband.portfolio.figures import HoldingPrice, priced
from fairband.portfolio.positions import replay


def test_the_worked_example_at_a_price() -> None:
    book = replay(EXAMPLE, {"MSFT": (SPLIT,)}, AT)
    [held], totals = priced(
        book, {"MSFT": HoldingPrice(Decimal("250.00"), M1, Decimal("1.25"), False)}
    )
    assert held.market_value == Decimal("50000.00")
    assert held.gain.quantize(CENT) == Decimal("16207.33")
    assert held.gain_share.quantize(FOUR) == Decimal("0.4796")
    assert held.weight.quantize(FOUR) == Decimal("0.5876")
    assert (totals.holdings, totals.cash.quantize(CENT)) == (
        Decimal("50000.00"),
        Decimal("35098.00"),
    )
    assert totals.total_value.quantize(CENT) == Decimal("85098.00")
    assert totals.cost_basis.quantize(CENT) == Decimal("33792.67")
    assert totals.day.quantize(CENT) == Decimal("617.28")
    assert totals.day_share.quantize(FOUR) == Decimal("0.0073")
    assert totals.realised.quantize(CENT) == Decimal("8102.67")


def test_a_holding_with_no_day_change_adds_nothing() -> None:
    book = replay(EXAMPLE, {"MSFT": (SPLIT,)}, AT)
    [held], totals = priced(book, {"MSFT": HoldingPrice(Decimal("250.00"), M1, None, False)})
    assert held.day == 0
    assert totals.day == 0


@pytest.mark.parametrize("change", ["-100", "-150"])
def test_a_day_change_of_minus_100_or_below_adds_nothing(change: str) -> None:
    """At −100 the previous close, price ÷ (1 + change ÷ 100), divides by zero; below it, it is
    negative: no previous close, so no day."""
    book = replay(EXAMPLE, {"MSFT": (SPLIT,)}, AT)
    [held], totals = priced(
        book, {"MSFT": HoldingPrice(Decimal("250.00"), M1, Decimal(change), False)}
    )
    assert held.day == 0
    assert totals.day == 0


def test_a_total_of_zero_or_below_gives_no_weight_and_no_share() -> None:
    withdrawal = row(5, "withdrawal", M1, amount="95098.00")
    book = replay([*EXAMPLE, withdrawal], {"MSFT": (SPLIT,)}, AT)
    [held], totals = priced(
        book, {"MSFT": HoldingPrice(Decimal("250.00"), M1, Decimal("1.25"), False)}
    )
    assert totals.total_value == Decimal("-10000.00")
    assert held.weight is None
    assert totals.day_share is None
    assert totals.gain_share.quantize(FOUR) == Decimal("0.4796")


def test_a_holding_off_the_screen_keeps_its_stored_price() -> None:
    book = replay(EXAMPLE, {}, AT)
    [held], _ = priced(book, {"MSFT": HoldingPrice(Decimal("42.5"), date(2026, 11, 3), None, True)})
    assert held.off_screen
    assert (held.price, held.price_date) == (Decimal("42.5"), date(2026, 11, 3))
    assert held.market_value == Decimal("4250.0")


def test_a_holding_with_no_price_counts_in_no_figure() -> None:
    book = replay(EXAMPLE, {}, AT)
    [held], totals = priced(book, {"MSFT": HoldingPrice(None, None, None, True)})
    assert held.market_value is None
    assert held.gain is None
    assert held.weight is None
    assert totals.holdings == 0
    assert totals.gain == 0
    assert totals.cost_basis == held.cost_basis
    assert totals.cost_basis.quantize(CENT) == Decimal("33792.67")
