"""What a write must pass (spec 2026-12-09 portfolio, 8.6): the reading of a row as the page sends
it, and the checks of a request and of a reversal against the transactions already stored. Each
refusal is one sentence, a ``Refusal``.

- ``read_row`` refuses, in this order: a kind not in the six; a field the kind needs, missing,
  then a field it does not take (an opening position with a ticker, shares or a price is a
  holding, else it is cash); a date not written ``YYYY-MM-DD`` or no calendar date, then one after
  today; a number that is not digits with one point and an optional sign; shares, a price or an
  amount at or below zero, a fee below zero; shares with more than six decimals, money with more
  than four; a ticker that is no symbol (``exchange_symbol``); a note over 200 characters, a blank
  one being none.
- ``check_request`` refuses a request of no row, then each new row in turn: a buy or an opening
  position whose ticker has no priced row on the Screen, an opening position dated before a split
  of its ticker that counts (8.5). It then replays the whole sequence with the new rows in place:
  no sale may sell more than is held at its point, and each dividend's ticker must have been held
  on some day up to it. Cash may fall below zero.
- ``check_reversal`` refuses a reversal of a reversal, of a row already reversed, and one whose
  sequence without the row breaks the rule of the replay before.

A book with a ``short`` or an ``unearned`` is refused before any other of its figures is read."""

import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, tzinfo
from decimal import Decimal

from fairband.policy.settings import exchange_symbol
from fairband.portfolio.entries import Kind, Split, Transaction
from fairband.portfolio.positions import Book, _counts, replay

# The six kinds a row may enter (8.1), each with the words a sentence names it by.
_KINDS: dict[Kind, str] = {
    "opening": "an opening position",
    "buy": "a buy",
    "sell": "a sale",
    "dividend": "a dividend",
    "deposit": "a deposit",
    "withdrawal": "a withdrawal",
}
# The fields each form of a row needs (8.1), in the order a refusal names them: an opening position
# is a holding or cash. A buy and a sale take a fee besides.
_NEEDS: dict[str, tuple[str, ...]] = {
    "holding": ("ticker", "shares", "price"),
    "cash": ("amount",),
    "buy": ("ticker", "shares", "price"),
    "sell": ("ticker", "shares", "price"),
    "dividend": ("ticker", "amount"),
    "deposit": ("amount",),
    "withdrawal": ("amount",),
}
_FEE = ("buy", "sell")
_FIELDS = ("ticker", "shares", "price", "fee", "amount")
_NUMBERS = ("shares", "price", "fee", "amount")
_NEEDED = {"ticker": "a ticker", "shares": "shares", "price": "a price", "amount": "an amount"}
_ABOVE_ZERO = {
    "shares": "shares are above zero",
    "price": "a price is above zero",
    "fee": "a fee is zero or above",
    "amount": "an amount is above zero",
}
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_SHARE_PLACES, _MONEY_PLACES, _NOTE_CHARACTERS = 6, 4, 200


@dataclass(frozen=True)
class RowText:
    """A row of a request as the page sends it: its kind, its date and each number the text the
    owner typed, a field ``None`` where the form leaves it out; ``line`` the row's line among
    opening positions, ``None`` for any other row."""

    kind: str
    date: str
    ticker: str | None = None
    shares: str | None = None
    price: str | None = None
    fee: str | None = None
    amount: str | None = None
    note: str | None = None
    line: int | None = None


class Refusal(ValueError):
    """One sentence of 8.6; ``str()`` leads it with "line N: " where the row has a line."""

    def __init__(self, sentence: str, line: int | None = None) -> None:
        super().__init__(sentence if line is None else f"line {line}: {sentence}")
        self.sentence = sentence
        self.line = line


def local_today(now: datetime, zone: tzinfo | None = None) -> date:
    """The date of ``now`` in ``zone``: the computer's own date where ``zone`` is None, so that the
    form's own default date is never refused (8.6)."""
    return now.astimezone(zone).date()


def read_row(given: RowText, ident: int, today: date) -> Transaction:
    """``given`` as transaction ``ident``, its ticker upper-cased and its note trimmed; the first
    refusal in the order the module docstring gives, led by the row's line, where it breaks a
    rule."""
    kind = next((known for known in _KINDS if known == given.kind), None)
    if kind is None:
        raise Refusal(
            "a transaction is an opening position, a buy, a sale, a dividend, a deposit or a"
            " withdrawal",
            given.line,
        )
    name = _KINDS[kind]
    entered = {
        "ticker": given.ticker,
        "shares": given.shares,
        "price": given.price,
        "fee": given.fee,
        "amount": given.amount,
    }
    needs = _NEEDS[_form(kind, entered)]
    for field in needs:
        if entered[field] is None:
            if (kind, field) == ("opening", "price"):
                raise Refusal("an opening position needs its average cost", given.line)
            raise Refusal(f"{name} needs {_NEEDED[field]}", given.line)
    takes = (*needs, "fee") if kind in _FEE else needs
    for field in _FIELDS:
        if field not in takes and entered[field] is not None:
            raise Refusal(f"{name} takes no {field}", given.line)
    day = _date(given.date)
    if day is None:
        raise Refusal("a date is written as 2027-01-15", given.line)
    if day > today:
        raise Refusal(f"{_day(day)} is after today", given.line)
    numbers: dict[str, Decimal] = {}
    for field in _NUMBERS:
        text = entered[field]
        if text is not None:
            if not _NUMBER.fullmatch(text):
                raise Refusal(f"{text!r} is not a number", given.line)
            numbers[field] = Decimal(text)
    for field, value in numbers.items():
        if value < 0 or (value == 0 and field != "fee"):
            if (kind, field) == ("opening", "price"):
                raise Refusal("an average cost is above zero", given.line)
            raise Refusal(_ABOVE_ZERO[field], given.line)
    for field, value in numbers.items():
        if field == "shares" and _places(value) > _SHARE_PLACES:
            raise Refusal("shares take at most six decimals", given.line)
        if field != "shares" and _places(value) > _MONEY_PLACES:
            raise Refusal("money takes at most four decimals", given.line)
    symbol = None
    if given.ticker is not None:
        try:
            symbol = exchange_symbol(given.ticker)
        except ValueError as error:
            raise Refusal(str(error), given.line) from error
    note = None if given.note is None else given.note.strip() or None
    if note is not None and len(note) > _NOTE_CHARACTERS:
        raise Refusal("a note is at most 200 characters", given.line)
    return Transaction(
        ident,
        kind,
        day,
        symbol,
        numbers.get("shares"),
        numbers.get("price"),
        numbers.get("fee"),
        numbers.get("amount"),
        note,
    )


def check_request(
    held: Sequence[Transaction],
    new: Sequence[tuple[Transaction, int | None]],
    splits: Mapping[str, Sequence[Split]],
    price_dates: Mapping[str, date | None],
    on_screen: Collection[str],
) -> None:
    """Refuses the ``new`` rows, each given with its line, where one breaks a rule of 8.6 against
    ``held``, the rows already stored; ``on_screen`` holds the tickers whose Screen row has a
    price. The refusal is led by the failing new row's line where it has one."""
    if not new:
        raise Refusal("a request records one transaction at least")
    for row, line in new:
        if row.kind not in ("opening", "buy") or row.symbol is None:
            continue
        if row.symbol not in on_screen:
            raise Refusal(f"{row.symbol} is not on Fairband's Screen", line)
        if row.kind != "opening":
            continue
        later = _split_after(row.symbol, row.trade_date, splits, price_dates)
        if later is not None:
            raise Refusal(
                f"{row.symbol} split {later.pair} on {_day(later.date)}, after this date: enter"
                " today's shares and cost under today's date",
                line,
            )
    lines = {row.id: line for row, line in new}
    _check_book(replay([*held, *(row for row, _ in new)], splits, price_dates), lines)


def check_reversal(
    held: Sequence[Transaction],
    target: int,
    splits: Mapping[str, Sequence[Split]],
    price_dates: Mapping[str, date | None],
) -> Transaction:
    """The row of ``held`` whose id is ``target``, which a reversal may name (8.2, 8.6);
    ``KeyError(target)`` where no row has that id, and a refusal where the row is a reversal, is
    reversed already, or leaves the sequence without it with a sale or a dividend to reverse
    first."""
    row = next((row for row in held if row.id == target), None)
    if row is None:
        raise KeyError(target)
    if row.kind == "reversal":
        raise Refusal("a reversal is never reversed: record the transaction again")
    if any(other.kind == "reversal" and other.reverses == target for other in held):
        raise Refusal(f"transaction {target} is already reversed")
    book = replay([other for other in held if other.id != target], splits, price_dates)
    if book.short is not None:
        raise Refusal(f"reverse the sale of {_day(book.short.sale.trade_date)} first")
    if book.unearned is not None:
        raise Refusal(f"reverse the dividend of {_day(book.unearned.trade_date)} first")
    return row


def _check_book(book: Book, lines: Mapping[int, int | None]) -> None:
    """Refuses a book whose replay has a sale of more than is held, then one with a dividend on a
    ticker held on no day up to it, led by the line of the new row at fault where it has one;
    ``lines`` gives each new row's line by its id."""
    if book.short is not None:
        sale, held = book.short.sale, book.short.held
        when, line = _day(sale.trade_date), lines.get(sale.id)
        if held == 0:
            raise Refusal(f"{sale.symbol} is not held on {when}", line)
        raise Refusal(
            f"the sale of {sale.symbol} on {when} sells {_shares(sale.shares)} shares where"
            f" {_shares(held)} are held",
            line,
        )
    if book.unearned is not None:
        dividend = book.unearned
        raise Refusal(
            f"{dividend.symbol} was not held on or before {_day(dividend.trade_date)}",
            lines.get(dividend.id),
        )


def _form(kind: Kind, entered: Mapping[str, str | None]) -> str:
    """The form whose fields a row needs: an opening position with a ticker, shares or a price is
    a holding, else it is cash; any other kind is its own form."""
    if kind != "opening":
        return kind
    holding = any(entered[field] is not None for field in ("ticker", "shares", "price"))
    return "holding" if holding else "cash"


def _split_after(
    symbol: str,
    day: date,
    splits: Mapping[str, Sequence[Split]],
    price_dates: Mapping[str, date | None],
) -> Split | None:
    """The first split of ``symbol`` dated after ``day`` that counts by 8.5; None where none
    does."""
    price_date = price_dates.get(symbol)
    later = [
        split for split in splits.get(symbol, ()) if day < split.date and _counts(split, price_date)
    ]
    return min(later, key=lambda split: split.date, default=None)


def _date(text: str) -> date | None:
    """The calendar date ``text`` writes as ``YYYY-MM-DD``; None where it writes none."""
    if not _DATE.fullmatch(text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _places(value: Decimal) -> int:
    """The decimals ``value`` is written with: 2 for 480.00."""
    exponent = value.as_tuple().exponent
    return -exponent if isinstance(exponent, int) and exponent < 0 else 0


def _day(d: date) -> str:
    """A date as a sentence writes it: ``10 Feb 2027``."""
    return f"{d.day} {d:%b %Y}"


def _shares(count: Decimal | None) -> str:
    """A count of shares as a sentence writes it: ``100``, ``1,234.5``."""
    return f"{Decimal(0) if count is None else count.normalize():,f}"
