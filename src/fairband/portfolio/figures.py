"""The figures at a price (spec 2026-12-09 portfolio, 9): each holding's market value, gain, weight
and day, and the portfolio's totals, from the book of the replay and a price for each holding.

- A holding's market value is shares × price, its gain the market value − the cost basis, its
  gain's share that gain ÷ the cost basis and its weight the market value ÷ the total value.
- The day is shares × (price − previous close), the previous close being price ÷ (1 + the day
  change ÷ 100), the day change in percent as the Screen's row gives it; a holding with no day
  change adds nothing, and nor does one with a day change of −100 or below, which leaves no
  previous close (ruling R9). The day's share is the day ÷ (total value − day).
- A holding with no price has no market value, gain or weight and adds nothing to Holdings, to
  the gain or to the day; its cost basis still counts in Cost basis.
- A share (of a gain, a weight, a day) is ``None`` where what it divides by is zero or less.

The arithmetic runs in ``Decimal`` at full precision: nothing is rounded here."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from fairband.portfolio.positions import Book

_ZERO = Decimal(0)
_PERCENT = Decimal(100)


@dataclass(frozen=True)
class HoldingPrice:
    """A holding's price and that price's date, ``None`` where Fairband has none; its Screen row's
    day change, in percent; and ``off_screen``, true where its ticker has no Screen row and the
    price is the newest one stored."""

    price: Decimal | None
    price_date: date | None
    day_change: Decimal | None
    off_screen: bool


@dataclass(frozen=True)
class Holding:
    """A holding at its price: its shares, average cost and cost basis from the book, its price as
    given, and the figures of 9. ``gain_share`` is the gain ÷ the cost basis and ``weight`` the
    market value ÷ the total value, ``None`` where it divides by zero or less; the market value,
    the gain and both shares are ``None`` where the holding has no price. ``day`` is shares ×
    (price − previous close), zero with no price or no day change, or with a day change of −100 or
    below."""

    symbol: str
    shares: Decimal
    average_cost: Decimal
    cost_basis: Decimal
    price: Decimal | None
    price_date: date | None
    day_change: Decimal | None
    market_value: Decimal | None
    gain: Decimal | None
    gain_share: Decimal | None
    weight: Decimal | None
    day: Decimal
    off_screen: bool


@dataclass(frozen=True)
class Totals:
    """The portfolio's figures of 9: Holdings, the sum of the market values; the cash; the total
    value, holdings + cash; the cost basis; the gain and its share of the cost basis; the day and
    its share of (total value − day); and the realised gains and the dividends, summed, which no
    page shows."""

    holdings: Decimal
    cash: Decimal
    total_value: Decimal
    cost_basis: Decimal
    gain: Decimal
    gain_share: Decimal | None
    day: Decimal
    day_share: Decimal | None
    realised: Decimal
    dividends: Decimal


def priced(book: Book, prices: Mapping[str, HoldingPrice]) -> tuple[tuple[Holding, ...], Totals]:
    """The holdings of ``book``, in its order, each at its price in ``prices``, and the totals (the
    module docstring states the rules). ``book`` is one the checks of 8.6 passed, with no
    ``short``; a ticker ``prices`` leaves out has no price and no Screen row."""
    unpriced = HoldingPrice(None, None, None, True)
    quoted = [(held, prices.get(held.symbol, unpriced)) for held in book.positions]
    values = [_times(held.shares, quote.price) for held, quote in quoted]
    holdings = sum((value for value in values if value is not None), _ZERO)
    total_value = holdings + book.cash
    rows: list[Holding] = []
    for (held, quote), value in zip(quoted, values, strict=True):
        gain = None if value is None else value - held.cost_basis
        rows.append(
            Holding(
                held.symbol,
                held.shares,
                held.average_cost,
                held.cost_basis,
                quote.price,
                quote.price_date,
                quote.day_change,
                value,
                gain,
                None if gain is None else _share(gain, held.cost_basis),
                None if value is None else _share(value, total_value),
                _day(held.shares, quote),
                quote.off_screen,
            )
        )
    cost_basis = sum((held.cost_basis for held in book.positions), _ZERO)
    gain = sum((row.gain for row in rows if row.gain is not None), _ZERO)
    day = sum((row.day for row in rows), _ZERO)
    totals = Totals(
        holdings,
        book.cash,
        total_value,
        cost_basis,
        gain,
        _share(gain, cost_basis),
        day,
        _share(day, total_value - day),
        book.realised,
        book.dividends,
    )
    return tuple(rows), totals


def _times(shares: Decimal, price: Decimal | None) -> Decimal | None:
    """The market value, shares × price; ``None`` with no price."""
    return None if price is None else shares * price


def _day(shares: Decimal, quote: HoldingPrice) -> Decimal:
    """shares × (price − previous close), the previous close price ÷ (1 + day change ÷ 100); zero
    with no price or no day change, and with a day change of −100 or below, where that previous
    close divides by zero or is below zero."""
    if quote.price is None or quote.day_change is None or quote.day_change <= -_PERCENT:
        return _ZERO
    previous = quote.price / (1 + quote.day_change / _PERCENT)
    return shares * (quote.price - previous)


def _share(part: Decimal, whole: Decimal) -> Decimal | None:
    """``part`` ÷ ``whole``; ``None`` where ``whole`` is zero or less."""
    return part / whole if whole > 0 else None
