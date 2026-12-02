"""A company's share classes at a full refresh (spec 2026-12-02 share classes, 5.3 and 5.4): the
link rule and the order of the main ticker. No database and no vendor: the universe build reads
each ticker's facts from its stored answers and hands them here (``refresh.universe``).

A ticker's facts are whether the default screener answer lists it, its profile's CIK, price, last
dividend and average volume (``ProfileListing``; none without a stored profile) and the date, the
revenue and the net income of the newest row of its annual income statement (none without one).

The link rule. A candidate links to its company's main ticker when all three tests hold:

1. the same statements: both hold a newest annual income statement row, the two rows end on one
   date, and the revenue and the net income each differ by no more than
   ``link_statement_tolerance`` of the larger of the two in size,
   ``abs(m - c) <= tolerance * max(abs(m), abs(c))``, so a net loss reads as a profit does;
2. the same dividend: the profiles' last dividends, a missing one read as 0, differ by no more
   than the larger of ``link_dividend_floor`` and ``link_dividend_tolerance`` of the larger;
3. a close price: both profiles' prices are numbers above zero and the candidate's over the main
   ticker's is from 1 / ``link_price_ratio`` to ``link_price_ratio``.

A ticker without a stored profile has no price, so it neither links nor is linked to.

The main ticker, among the company's tickers that can have a row: the main ticker on file, while
it is among them, in whichever answer FMP lists it; else the one of the default answer with the
highest average volume; else the one of the others with the highest. A tie goes to the first in
the alphabet; a ticker without a stored profile reads a volume of 0.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from fairband.policy import UniversePolicy
from fairband.vendors.normalize_fmp import ProfileListing


@dataclass(frozen=True)
class ClassFacts:
    """One ticker's facts for the link rule and the main ticker's order (module docstring)."""

    symbol: str
    in_default: bool
    listing: ProfileListing | None
    income: tuple[date, float, float] | None


def links(main: ClassFacts, candidate: ClassFacts, universe: UniversePolicy) -> bool:
    """Whether ``candidate`` links to its company's main ticker ``main``: the three tests of the
    module's docstring, on the universe policy's four values."""
    if main.listing is None or candidate.listing is None:
        return False
    return (
        _same_statements(main.income, candidate.income, universe.link_statement_tolerance)
        and _same_dividend(main.listing, candidate.listing, universe)
        and _close_price(main.listing, candidate.listing, universe.link_price_ratio)
    )


def main_of(tickers: Sequence[ClassFacts], on_file: str | None) -> str:
    """The main ticker among ``tickers``, a company's tickers that can have a row, by the order of
    the module's docstring: ``on_file`` when it is among them. Raises ``ValueError`` for no
    ticker."""
    if not tickers:
        raise ValueError("a company with no ticker has no main ticker")
    if on_file is not None and any(ticker.symbol == on_file for ticker in tickers):
        return on_file
    default = [ticker for ticker in tickers if ticker.in_default]
    ranked = sorted(default or tickers, key=lambda ticker: (-_volume(ticker), ticker.symbol))
    return ranked[0].symbol


def _same_statements(
    main: tuple[date, float, float] | None,
    candidate: tuple[date, float, float] | None,
    tolerance: float,
) -> bool:
    """Test 1: one period end, and the revenue and the net income each within ``tolerance`` of
    the larger of the two in size."""
    if main is None or candidate is None or main[0] != candidate[0]:
        return False
    return all(
        abs(m - c) <= tolerance * max(abs(m), abs(c))
        for m, c in zip(main[1:], candidate[1:], strict=True)
    )


def _same_dividend(
    main: ProfileListing, candidate: ProfileListing, universe: UniversePolicy
) -> bool:
    """Test 2: the last dividends within the larger of the floor and the tolerance's share of the
    larger dividend."""
    dm, dc = main.last_dividend, candidate.last_dividend
    allowed = max(universe.link_dividend_floor, universe.link_dividend_tolerance * max(dm, dc))
    return abs(dm - dc) <= allowed


def _close_price(main: ProfileListing, candidate: ProfileListing, ratio: float) -> bool:
    """Test 3: two prices above zero, the candidate's from 1 / ``ratio`` to ``ratio`` times the
    main ticker's."""
    pm, pc = main.price, candidate.price
    if pm is None or pc is None or pm <= 0 or pc <= 0:
        return False
    return 1 / ratio <= pc / pm <= ratio


def _volume(ticker: ClassFacts) -> float:
    return 0.0 if ticker.listing is None else ticker.listing.average_volume
