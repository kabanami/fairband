"""What a write must pass (spec 2026-12-09 portfolio, 8.6), each refusal with its sentence."""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from support.portfolio import AT, D9, EXAMPLE, F10, J15, M1, row

from fairband.portfolio.checks import (
    Refusal,
    RowText,
    check_request,
    check_reversal,
    local_today,
    read_row,
)
from fairband.portfolio.entries import Split, Transaction

TODAY = date(2027, 3, 2)
NOTE = "x" * 201


def sentence_of(call: Callable[[], object]) -> str:
    """The sentence ``call`` is refused with."""
    with pytest.raises(Refusal) as refused:
        call()
    return str(refused.value)


@pytest.mark.parametrize(
    ("given", "sentence"),
    [
        (RowText("buy", "15/01/2027", "MSFT", "30", "480.00"), "a date is written as 2027-01-15"),
        (RowText("buy", "2027-02-30", "MSFT", "30", "480.00"), "a date is written as 2027-01-15"),
        (RowText("buy", "2027-03-03", "MSFT", "30", "480.00"), "3 Mar 2027 is after today"),
        (
            RowText("reversal", "2027-01-15"),
            (
                "a transaction is an opening position, a buy, a sale, a dividend, a deposit or a"
                " withdrawal"
            ),
        ),
        (RowText("buy", "2027-01-15", "MSFT", "30"), "a buy needs a price"),
        (RowText("sell", "2027-01-15", None, "30", "480.00"), "a sale needs a ticker"),
        (
            RowText("opening", "2027-01-15", "MSFT", "30"),
            "an opening position needs its average cost",
        ),
        (RowText("opening", "2027-01-15"), "an opening position needs an amount"),
        (RowText("deposit", "2027-01-15", "MSFT", amount="100"), "a deposit takes no ticker"),
        (RowText("dividend", "2027-01-15", "MSFT", "3", amount="9"), "a dividend takes no shares"),
        (
            RowText("opening", "2027-01-15", "MSFT", "3", "9", fee="1"),
            "an opening position takes no fee",
        ),
        (RowText("buy", "2027-01-15", "MSFT", "0", "480.00"), "shares are above zero"),
        (RowText("buy", "2027-01-15", "MSFT", "-5", "480.00"), "shares are above zero"),
        (RowText("buy", "2027-01-15", "MSFT", "5", "0"), "a price is above zero"),
        (RowText("opening", "2027-01-15", "MSFT", "5", "0"), "an average cost is above zero"),
        (RowText("deposit", "2027-01-15", amount="0"), "an amount is above zero"),
        (RowText("buy", "2027-01-15", "MSFT", "5", "9", fee="-1"), "a fee is zero or above"),
        (
            RowText("buy", "2027-01-15", "MSFT", "1.1234567", "9"),
            "shares take at most six decimals",
        ),
        (
            RowText("buy", "2027-01-15", "MSFT", "1", "480.12345"),
            "money takes at most four decimals",
        ),
        (RowText("buy", "2027-01-15", "MSFT", "12x", "9"), "'12x' is not a number"),
        (RowText("buy", "2027-01-15", "BRK B", "1", "9"), "'BRK B' is not a symbol"),
        (
            RowText("deposit", "2027-01-15", amount="9", note=NOTE),
            "a note is at most 200 characters",
        ),
    ],
)
def test_a_row_is_refused_with_its_sentence(given: RowText, sentence: str) -> None:
    with pytest.raises(Refusal) as refused:
        read_row(given, 1, TODAY)
    assert str(refused.value) == sentence


@pytest.mark.parametrize(
    ("given", "read"),
    [
        (
            RowText("buy", "2027-01-15", "msft", "30", "480.00", "1.00", note="  first lot "),
            Transaction(
                7,
                "buy",
                J15,
                "MSFT",
                Decimal(30),
                Decimal("480.00"),
                Decimal("1.00"),
                None,
                "first lot",
            ),
        ),
        (
            RowText("sell", "2027-02-10", "MSFT", "50", "500.00"),
            Transaction(7, "sell", F10, "MSFT", Decimal(50), Decimal("500.00")),
        ),
        (
            RowText("opening", "2026-12-09", "MSFT", "120", "302.40"),
            Transaction(7, "opening", D9, "MSFT", Decimal(120), Decimal("302.40")),
        ),
        (
            RowText("opening", "2026-12-09", amount="24500.00"),
            Transaction(7, "opening", D9, amount=Decimal("24500.00")),
        ),
        (
            RowText("dividend", "2027-03-01", "MSFT", amount="75.00"),
            Transaction(7, "dividend", M1, "MSFT", amount=Decimal("75.00")),
        ),
        (
            RowText("deposit", "2027-01-15", amount="500.00", note="   "),
            Transaction(7, "deposit", J15, amount=Decimal("500.00")),
        ),
        (
            RowText("withdrawal", "2027-01-15", amount="200.00"),
            Transaction(7, "withdrawal", J15, amount=Decimal("200.00")),
        ),
    ],
    ids=["buy", "sale", "opening MSFT", "opening cash", "dividend", "deposit", "withdrawal"],
)
def test_read_row_reads_each_kind(given: RowText, read: Transaction) -> None:
    assert read_row(given, 7, TODAY) == read


def test_a_refusal_names_its_line() -> None:
    assert (
        str(Refusal("JPM is not on Fairband's Screen", 3))
        == "line 3: JPM is not on Fairband's Screen"
    )


def test_today_is_the_date_on_the_computer_s_clock() -> None:
    now = datetime(2026, 12, 9, 22, 30, tzinfo=UTC)
    assert local_today(now, timezone(timedelta(hours=3))) == date(2026, 12, 10)
    assert local_today(now, timezone(timedelta(hours=-5))) == date(2026, 12, 9)


def test_a_buy_names_a_ticker_on_the_screen_with_a_price() -> None:
    buy = row(1, "buy", J15, "JPM", shares="10", price="150.00")
    opening = row(1, "opening", D9, "JPM", shares="10", price="150.00")
    assert (
        sentence_of(lambda: check_request([], [(buy, None)], {}, AT, {"MSFT"}))
        == "JPM is not on Fairband's Screen"
    )
    assert (
        sentence_of(lambda: check_request([], [(opening, 2)], {}, AT, {"MSFT"}))
        == "line 2: JPM is not on Fairband's Screen"
    )
    check_request([], [(EXAMPLE[2], None)], {}, AT, {"MSFT"})


def test_an_opening_dated_before_a_split_is_refused_and_a_buy_is_not() -> None:
    splits = {"NVDA": (Split("NVDA", date(2024, 6, 10), Decimal(10), Decimal(1)),)}
    at = {"NVDA": date(2027, 3, 1)}
    early = date(2024, 6, 7)
    opening = row(1, "opening", early, "NVDA", shares="100", price="1200.00")
    buy = row(1, "buy", early, "NVDA", shares="100", price="1200.00")
    assert (
        sentence_of(lambda: check_request([], [(opening, None)], splits, at, {"NVDA"}))
        == "NVDA split 10-for-1 on 10 Jun 2024, after this date: enter today's shares and cost"
        " under today's date"
    )
    check_request([], [(buy, None)], splits, at, {"NVDA"})
    check_request([], [(opening, None)], splits, {"NVDA": early}, {"NVDA"})


def test_a_sale_names_a_ticker_held_on_its_date() -> None:
    held = [row(1, "opening", D9, "MSFT", shares="100", price="302.40")]
    sale = row(2, "sell", date(2026, 12, 1), "MSFT", shares="10", price="300.00")
    assert (
        sentence_of(lambda: check_request(held, [(sale, None)], {}, AT, {"MSFT"}))
        == "MSFT is not held on 1 Dec 2026"
    )


def test_a_past_dated_sale_that_leaves_a_later_sale_short_is_refused() -> None:
    held = [
        row(1, "opening", D9, "MSFT", shares="100", price="302.40"),
        row(2, "sell", F10, "MSFT", shares="100", price="500.00"),
    ]
    sale = row(3, "sell", J15, "MSFT", shares="10", price="480.00")
    assert (
        sentence_of(lambda: check_request(held, [(sale, None)], {}, AT, {"MSFT"}))
        == "the sale of MSFT on 10 Feb 2027 sells 100 shares where 90 are held"
    )


def test_a_dividend_after_the_sale_of_every_share_is_accepted_and_one_never_held_is_not() -> None:
    held = [
        row(1, "opening", D9, "MSFT", shares="100", price="302.40"),
        row(2, "sell", F10, "MSFT", shares="100", price="500.00"),
    ]
    msft = row(3, "dividend", M1, "MSFT", amount="75.00")
    aapl = row(3, "dividend", M1, "AAPL", amount="12.00")
    check_request(held, [(msft, None)], {}, AT, {"MSFT"})
    assert (
        sentence_of(lambda: check_request(held, [(aapl, None)], {}, AT, {"MSFT"}))
        == "AAPL was not held on or before 1 Mar 2027"
    )


def test_cash_below_zero_is_accepted() -> None:
    buy = row(1, "buy", J15, "MSFT", shares="10", price="480.00", fee="1.00")
    check_request([], [(buy, None)], {}, AT, {"MSFT"})


def test_a_request_with_no_row_is_refused() -> None:
    assert (
        sentence_of(lambda: check_request(EXAMPLE, [], {}, AT, {"MSFT"}))
        == "a request records one transaction at least"
    )


HELD = [
    row(1, "opening", D9, "MSFT", shares="100", price="302.40"),
    row(2, "deposit", D9, amount="500.00"),
    row(3, "reversal", J15, reverses=2),
    row(4, "buy", J15, "MSFT", shares="30", price="480.00"),
    row(5, "sell", F10, "MSFT", shares="120", price="500.00"),
    row(6, "opening", D9, "AAPL", shares="10", price="200.00"),
    row(7, "dividend", M1, "AAPL", amount="12.00"),
    row(8, "deposit", J15, amount="1000.00"),
]


@pytest.mark.parametrize(
    ("target", "outcome"),
    [
        (9, KeyError(9)),
        (3, Refusal("a reversal is never reversed: record the transaction again")),
        (2, Refusal("transaction 2 is already reversed")),
        (4, Refusal("reverse the sale of 10 Feb 2027 first")),
        (6, Refusal("reverse the dividend of 1 Mar 2027 first")),
        (8, HELD[7]),
    ],
    ids=["no such row", "a reversal", "a reversed row", "a buy", "an opening", "a deposit"],
)
def test_the_reversal_rules(target: int, outcome: Exception | Transaction) -> None:
    if isinstance(outcome, Transaction):
        assert check_reversal(HELD, target, {}, AT) == outcome
        return
    with pytest.raises(type(outcome)) as refused:
        check_reversal(HELD, target, {}, AT)
    assert str(refused.value) == str(outcome)
