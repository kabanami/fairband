"""The portfolio's arithmetic (spec 2026-12-09 portfolio, 8.1 to 8.5): the worked example of 8.4
row by row, to the cent, and each rule of the replay."""

from datetime import date
from decimal import Decimal

import pytest
from support.portfolio import AT, CENT, D9, EXAMPLE, F10, FOUR, J15, M1, SPLIT, row

from fairband.portfolio.entries import Split, Transaction, split_of
from fairband.portfolio.positions import replay
from fairband.refresh.inputs_splits import SplitRow


@pytest.mark.parametrize(
    ("rows", "splits", "shares", "basis", "average", "cash"),
    [
        (1, (), None, None, None, "24500.00"),
        (2, (), "120", "36288.00", "302.4000", "24500.00"),
        (3, (), "150", "50689.00", "337.9267", "10099.00"),
        (4, (), "100", "33792.67", "337.9267", "35098.00"),
        (4, (SPLIT,), "200", "33792.67", "168.9633", "35098.00"),
    ],
)
def test_the_worked_example_row_by_row(
    rows: int,
    splits: tuple[Split, ...],
    shares: str | None,
    basis: str,
    average: str,
    cash: str,
) -> None:
    book = replay(EXAMPLE[:rows], {"MSFT": splits}, AT)
    if shares is None:
        assert book.positions == ()
    else:
        [held] = book.positions
        assert (held.symbol, held.shares) == ("MSFT", Decimal(shares))
        assert held.cost_basis.quantize(CENT) == Decimal(basis)
        assert held.average_cost.quantize(FOUR) == Decimal(average)
    assert book.cash.quantize(CENT) == Decimal(cash)


def test_the_split_s_figures_read_from_their_text() -> None:
    assert SPLIT.ratio == Decimal(2)
    assert SPLIT.pair == "2-for-1"
    assert SPLIT.words == "2-for-1 split"
    assert split_of("X", SplitRow(M1, 1.0, 3.0)).words == "1-for-3 reverse split"
    assert split_of("X", SplitRow(M1, 10.0, 1.0)).pair == "10-for-1"


def test_the_sale_s_realised_gain_is_at_the_average_cost_before_it() -> None:
    book = replay(EXAMPLE, {}, AT)
    [sale] = [line for line in book.lines if line.row == EXAMPLE[3]]
    assert book.realised.quantize(CENT) == Decimal("8102.67")
    assert sale.realised == book.realised
    assert sale.cash == Decimal("24999.00")


def test_a_sale_of_every_share_leaves_no_holding() -> None:
    every = row(4, "sell", F10, "MSFT", shares="150", price="500.00")
    book = replay([*EXAMPLE[:3], every], {}, AT)
    assert book.positions == ()
    assert book.cash == Decimal("85099.00")


def test_two_tickers_keep_their_own_cost() -> None:
    goog = row(5, "opening", D9, "GOOG", shares="180", price="151.20")
    book = replay([*EXAMPLE, goog], {}, AT)
    assert tuple(held.symbol for held in book.positions) == ("GOOG", "MSFT")
    assert book.positions[0].cost_basis == Decimal("27216.00")


@pytest.mark.parametrize(("day", "shares"), [(M1, "210"), (date(2027, 2, 28), "220")])
def test_a_split_counts_from_its_date(day: date, shares: str) -> None:
    rows = [
        row(1, "opening", date(2027, 2, 1), "MSFT", shares="100", price="10.00"),
        row(2, "buy", day, "MSFT", shares="10", price="20.00"),
    ]
    [held] = replay(rows, {"MSFT": (SPLIT,)}, AT).positions
    assert held.shares == Decimal(shares)


def test_a_reverse_split_then_a_sale_of_33_333333_leaves_no_holding() -> None:
    splits = {"X": (split_of("X", SplitRow(M1, 1.0, 3.0)),)}
    opening = row(1, "opening", D9, "X", shares="100", price="9.00")
    [held] = replay([opening], splits, {"X": M1}).positions
    assert held.shares == Decimal("33.333333")
    sale = row(2, "sell", date(2027, 3, 2), "X", shares="33.333333", price="27.00")
    assert replay([opening, sale], splits, {"X": M1}).positions == ()


def test_a_split_after_the_price_date_changes_nothing() -> None:
    book = replay(EXAMPLE, {"MSFT": (SPLIT,)}, {"MSFT": date(2027, 2, 28)})
    [held] = book.positions
    assert held.shares == Decimal(100)
    assert all(line.split is None for line in book.lines)


@pytest.mark.parametrize(
    "reversed_row",
    [
        row(9, "opening", J15, amount="1000.00"),
        row(9, "opening", J15, "MSFT", shares="10", price="400.00"),
        row(9, "buy", J15, "MSFT", shares="10", price="480.00", fee="1.00"),
        row(9, "sell", J15, "MSFT", shares="10", price="500.00", fee="1.00"),
        row(9, "dividend", J15, "MSFT", amount="75.00"),
        row(9, "deposit", J15, amount="500.00"),
        row(9, "withdrawal", J15, amount="200.00"),
    ],
    ids=["opening cash", "opening MSFT", "buy", "sale", "dividend", "deposit", "withdrawal"],
)
def test_a_reversal_leaves_out_both_rows(reversed_row: Transaction) -> None:
    reversal = row(10, "reversal", date(2027, 3, 2), reverses=9)
    book = replay([*EXAMPLE[:2], reversed_row, reversal], {}, AT)
    alone = replay(EXAMPLE[:2], {}, AT)
    assert (book.positions, book.cash) == (alone.positions, alone.cash)
    [line] = [line for line in book.lines if line.row == reversed_row]
    assert line.reversed_on == date(2027, 3, 2)
    assert all(line.row is None or line.row.kind != "reversal" for line in book.lines)


def test_a_past_dated_buy_changes_a_later_sale_s_realised_gain() -> None:
    earlier = row(5, "buy", date(2027, 1, 1), "MSFT", shares="50", price="200.00")
    book = replay([*EXAMPLE, earlier], {}, AT)
    assert book.realised.quantize(CENT) == Decimal("9826.75")


def test_cash_may_fall_below_zero() -> None:
    buy = row(1, "buy", J15, "MSFT", shares="10", price="100.00", fee="1.00")
    assert replay([buy], {}, AT).cash == Decimal("-1001.00")


def test_a_sale_of_more_than_is_held_is_the_book_s_short() -> None:
    opening = row(1, "opening", D9, "MSFT", shares="10", price="302.40")
    over = row(2, "sell", F10, "MSFT", shares="15", price="500.00")
    short = replay([opening, over], {}, AT).short
    assert short is not None
    assert (short.sale.id, short.held) == (2, Decimal(10))
    never = replay([row(1, "sell", F10, "AAPL", shares="5", price="200.00")], {}, AT).short
    assert never is not None
    assert never.held == 0
    assert replay(EXAMPLE, {}, AT).short is None


def test_a_dividend_needs_its_ticker_held_on_or_before_its_date() -> None:
    every = row(4, "sell", F10, "MSFT", shares="150", price="500.00")
    paid = row(5, "dividend", M1, "MSFT", amount="75.00")
    book = replay([*EXAMPLE[:3], every, paid], {}, AT)
    assert book.unearned is None
    assert book.dividends == Decimal("75.00")
    [line] = [line for line in book.lines if line.row == paid]
    assert line.cash == Decimal("75.00")
    aapl = row(3, "dividend", M1, "AAPL", amount="12.00")
    assert replay([*EXAMPLE[:2], aapl], {}, AT).unearned == aapl
    early = row(3, "dividend", date(2026, 12, 1), "MSFT", amount="30.00")
    assert replay([*EXAMPLE[:2], early], {}, AT).unearned == early


def test_the_lines_read_oldest_first_and_carry_each_row_s_cash() -> None:
    book = replay(EXAMPLE, {"MSFT": (SPLIT,)}, AT)
    assert [line.row.kind if line.row else "split" for line in book.lines] == [
        "opening",
        "opening",
        "buy",
        "sell",
        "split",
    ]
    assert [line.cash for line in book.lines] == [
        Decimal("24500.00"),
        None,
        Decimal("-14401.00"),
        Decimal("24999.00"),
        None,
    ]
    [split] = [line for line in book.lines if line.split is not None]
    assert (split.split, split.before, split.after) == (SPLIT, Decimal(100), Decimal(200))
    cash = [row(1, "deposit", D9, amount="500.00"), row(2, "withdrawal", J15, amount="200.00")]
    lines = replay(cash, {}, AT).lines
    assert [line.cash for line in lines] == [Decimal("500.00"), Decimal("-200.00")]
