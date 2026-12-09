"""The replay (spec 2026-12-09 portfolio, 8.1 to 8.5): the owner's transactions and the stored
splits, read in order, give his positions, his cash, his realised gains and the lines of the list
of transactions (11.2).

- The rows in force are neither a reversal nor a row a reversal names (8.2). They are read by
  date, then by id (8.3), and each kind moves the shares, the cost basis and the cash as 8.1's
  table says.
- A sale's realised gain is shares × price − fee − shares × the average cost before it, and it
  takes shares × that average cost off the cost basis (8.4). A position whose shares reach zero
  leaves the holdings with a cost basis of zero.
- A split of a ticker counts where its date is on or before the ticker's price date (8.5). It
  stands before the first row dated on or after it, multiplies the shares held by its ratio and
  rounds them to six decimals; the cost basis stays. It has a line where shares were held before
  it.
- A sale of more shares than are held is the book's ``short``, and the position then stands at
  zero shares and zero cost; its realised gain reads the average cost of the shares held, zero
  where none are. A dividend counts where its ticker was held on some day on or before its date,
  else it is the book's ``unearned``; either way its amount is cash and a dividend.

The arithmetic runs in ``Decimal`` at full precision: nothing is rounded but a split's shares."""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from fairband.portfolio.entries import Split, Transaction

# The most decimals a count of shares takes (8.5, 8.6).
_SHARES = Decimal("0.000001")
_ZERO = Decimal(0)


@dataclass(frozen=True)
class Position:
    """A holding (8.4): its ticker, the shares held and their cost basis."""

    symbol: str
    shares: Decimal
    cost_basis: Decimal

    @property
    def average_cost(self) -> Decimal:
        """The cost basis ÷ the shares, at full precision."""
        return self.cost_basis / self.shares


@dataclass(frozen=True)
class Line:
    """A line of the list of transactions (11.2): a row (a reversal has none) or a split, at its
    date. ``cash`` is the row's effect on cash, signed, ``None`` where it has none; ``realised`` a
    sale's realised gain, where the sale is in force; ``reversed_on`` the date of the reversal that
    names the row; ``before`` and ``after`` a split's shares held before it and after it."""

    trade_date: date
    row: Transaction | None = None
    split: Split | None = None
    cash: Decimal | None = None
    realised: Decimal | None = None
    reversed_on: date | None = None
    before: Decimal | None = None
    after: Decimal | None = None


@dataclass(frozen=True)
class Short:
    """A sale of more shares than are held, and the shares held before it: zero for a ticker not
    held on its date."""

    sale: Transaction
    held: Decimal


@dataclass(frozen=True)
class Book:
    """What the transactions give: the positions by ticker, each with shares above zero; the cash;
    the realised gains and the dividends, summed; the lines of the list, oldest first; ``short``,
    the first sale, in order, that sells more than is held; and ``unearned``, the first dividend
    whose ticker was held on no day up to it."""

    positions: tuple[Position, ...]
    cash: Decimal
    realised: Decimal
    dividends: Decimal
    lines: tuple[Line, ...]
    short: Short | None
    unearned: Transaction | None


def replay(
    rows: Sequence[Transaction],
    splits: Mapping[str, Sequence[Split]],
    price_dates: Mapping[str, date | None],
) -> Book:
    """The book of ``rows``, with each ticker's ``splits`` that count by its date in
    ``price_dates`` (the module docstring states the rules)."""
    reversed_on = {
        row.reverses: row.trade_date
        for row in rows
        if row.kind == "reversal" and row.reverses is not None
    }
    counted = [
        split
        for listed in splits.values()
        for split in listed
        if _counts(split, price_dates.get(split.symbol))
    ]
    events: list[Transaction | Split] = [*(row for row in rows if row.kind != "reversal"), *counted]
    events.sort(key=_when)
    shares: defaultdict[str, Decimal] = defaultdict(Decimal)
    basis: defaultdict[str, Decimal] = defaultdict(Decimal)
    held_from: dict[str, date] = {}
    cash = realised = dividends = _ZERO
    lines: list[Line] = []
    paid: list[Transaction] = []
    short: Short | None = None
    for event in events:
        if isinstance(event, Split):
            before = shares[event.symbol]
            if before > 0:
                after = (before * event.ratio).quantize(_SHARES)
                shares[event.symbol] = after
                lines.append(Line(event.date, split=event, before=before, after=after))
            continue
        row, effect = event, _cash(event)
        if row.id in reversed_on:
            lines.append(Line(row.trade_date, row, cash=effect, reversed_on=reversed_on[row.id]))
            continue
        if effect is not None:
            cash += effect
        gain: Decimal | None = None
        count, price = _figure(row.shares), _figure(row.price)
        symbol = row.symbol
        if row.kind in ("opening", "buy") and symbol is not None:
            fee = _figure(row.fee) if row.kind == "buy" else _ZERO
            shares[symbol] += count
            basis[symbol] += count * price + fee
            if shares[symbol] > 0:
                held_from.setdefault(symbol, row.trade_date)
        elif row.kind == "sell" and symbol is not None:
            held = shares[symbol]
            average = basis[symbol] / held if held > 0 else _ZERO
            gain = count * price - _figure(row.fee) - count * average
            realised += gain
            if count > held and short is None:
                short = Short(row, held)
            if count >= held:
                shares[symbol], basis[symbol] = _ZERO, _ZERO
            else:
                shares[symbol] -= count
                basis[symbol] -= count * average
        elif row.kind == "dividend":
            dividends += _figure(row.amount)
            paid.append(row)
        lines.append(Line(row.trade_date, row, cash=effect, realised=gain))
    positions = tuple(
        Position(symbol, shares[symbol], basis[symbol])
        for symbol in sorted(shares)
        if shares[symbol] > 0
    )
    unearned = next((row for row in paid if not _earned(row, held_from)), None)
    return Book(positions, cash, realised, dividends, tuple(lines), short, unearned)


def _counts(split: Split, price_date: date | None) -> bool:
    """A split counts once its date is on or before the price date of its ticker (8.5)."""
    return price_date is not None and split.date <= price_date


def _when(event: Transaction | Split) -> tuple[date, int, str, int]:
    """Where an event stands in the replay: by date, a split before the rows of its date, the
    splits of one date by ticker, the rows by id."""
    if isinstance(event, Split):
        return event.date, 0, event.symbol, 0
    return event.trade_date, 1, "", event.id


def _cash(row: Transaction) -> Decimal | None:
    """The row's effect on cash, signed (8.1): ``None`` for an opening position with a ticker and
    for a reversal."""
    match row.kind:
        case "buy":
            return -(_figure(row.shares) * _figure(row.price) + _figure(row.fee))
        case "sell":
            return _figure(row.shares) * _figure(row.price) - _figure(row.fee)
        case "withdrawal":
            return -_figure(row.amount)
        case "opening" if row.symbol is not None:
            return None
        case "reversal":
            return None
        case _:
            return _figure(row.amount)  # an opening of cash, a deposit, a dividend


def _earned(dividend: Transaction, held_from: Mapping[str, date]) -> bool:
    """The dividend's ticker was held on some day on or before its date (8.6)."""
    first = None if dividend.symbol is None else held_from.get(dividend.symbol)
    return first is not None and first <= dividend.trade_date


def _figure(value: Decimal | None) -> Decimal:
    """A row's figure, zero where the row leaves it out: a fee is optional (8.1), and the checks
    of 8.6 see that a kind carries the other figures it takes."""
    return _ZERO if value is None else value
