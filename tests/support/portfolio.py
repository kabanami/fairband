"""The portfolio's worked example (spec 2026-12-09 portfolio, 8.4), which the tests under
``tests/portfolio/`` share: ``row`` builds a transaction from its figures written as the owner types
them, ``EXAMPLE`` holds the example's four rows (an opening of cash, an opening of 120 MSFT at
302.40, a buy and a sale), ``SPLIT`` its 2-for-1 split of MSFT on 1 Mar 2027 and ``AT`` the price
date on which that split counts. ``CENT`` and ``FOUR`` round a figure as the example prints it, to
the cent and to four decimals; ``D9``, ``J15``, ``F10`` and ``M1`` are the example's dates."""

from datetime import date
from decimal import Decimal

from fairband.portfolio.entries import Transaction, split_of
from fairband.refresh.inputs_splits import SplitRow

CENT, FOUR = Decimal("0.01"), Decimal("0.0001")
D9, J15, F10, M1 = date(2026, 12, 9), date(2027, 1, 15), date(2027, 2, 10), date(2027, 3, 1)


def row(
    ident: int,
    kind: str,
    day: date,
    symbol: str | None = None,
    *,
    shares: str | None = None,
    price: str | None = None,
    fee: str | None = None,
    amount: str | None = None,
    reverses: int | None = None,
) -> Transaction:
    """A row whose figures are written as the owner types them."""

    def number(text: str | None) -> Decimal | None:
        return None if text is None else Decimal(text)

    return Transaction(
        ident,
        kind,  # type: ignore[arg-type]
        day,
        symbol,
        number(shares),
        number(price),
        number(fee),
        number(amount),
        None,
        reverses,
    )


EXAMPLE = [
    row(1, "opening", D9, amount="24500.00"),
    row(2, "opening", D9, "MSFT", shares="120", price="302.40"),
    row(3, "buy", J15, "MSFT", shares="30", price="480.00", fee="1.00"),
    row(4, "sell", F10, "MSFT", shares="50", price="500.00", fee="1.00"),
]
SPLIT = split_of("MSFT", SplitRow(M1, 2.0, 1.0))
AT = {"MSFT": M1}
