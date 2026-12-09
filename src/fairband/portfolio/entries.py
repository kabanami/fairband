"""The portfolio's records (spec 2026-12-09 portfolio, 8.1, 8.5 and 8.7): a transaction as the
store keeps it, and a split of a held ticker as the replay reads it.

A transaction's figures are ``Decimal``, read from the decimal text the store keeps. A split comes
from the splits Fairband already stores (``splits_for``), whose two counts are floats; ``split_of``
reads each from its text, so a 2-for-1 split's ratio is 2 exactly."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal, get_args

from fairband.refresh.inputs_splits import SplitRow

Kind = Literal["opening", "buy", "sell", "dividend", "deposit", "withdrawal", "reversal"]
KINDS: tuple[Kind, ...] = get_args(Kind)


@dataclass(frozen=True)
class Transaction:
    """One stored row (8.1, 8.7): its kind and its date, and the fields its kind takes, each
    ``None`` where the kind takes none. ``price`` is a buy's or a sale's price a share, and an
    opening position's average cost; ``fee`` is optional and zero when left out; ``amount`` is the
    cash of an opening of cash, a deposit, a withdrawal or a dividend; ``reverses`` is the id of
    the row a reversal names."""

    id: int
    kind: Kind
    trade_date: date
    symbol: str | None = None
    shares: Decimal | None = None
    price: Decimal | None = None
    fee: Decimal | None = None
    amount: Decimal | None = None
    note: str | None = None
    reverses: int | None = None


@dataclass(frozen=True)
class Split:
    """A split of ``symbol`` (8.5): from ``date`` on, ``numerator`` shares stand where
    ``denominator`` stood."""

    symbol: str
    date: date
    numerator: Decimal
    denominator: Decimal

    @property
    def ratio(self) -> Decimal:
        """The new shares to one old share, numerator ÷ denominator."""
        return self.numerator / self.denominator

    @property
    def pair(self) -> str:
        """``10-for-1``, ``1-for-3``: each count with no ``.0``."""
        return f"{_count(self.numerator)}-for-{_count(self.denominator)}"

    @property
    def words(self) -> str:
        """``2-for-1 split``, ``1-for-3 reverse split``."""
        kind = "reverse split" if self.ratio < 1 else "split"
        return f"{self.pair} {kind}"


def split_of(symbol: str, row: SplitRow) -> Split:
    """``row``, a split of ``symbol`` as ``splits_for`` gives it, with each count read from its
    text: 2.0 reads 2.0, not the float's binary value."""
    return Split(symbol, row.date, Decimal(str(row.numerator)), Decimal(str(row.denominator)))


def _count(n: Decimal) -> str:
    """A count as written: ``2`` for 2.0, ``10`` for 10.0, ``1.5`` for 1.50."""
    return f"{n.normalize():f}"
