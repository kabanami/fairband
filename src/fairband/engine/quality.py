"""The Quality rank (spec 2026-12-27 quality rank, 8): a company's record, read from its kept
years and its annual lines, with no other company and no store; and the ranking of a population
of records.

The record holds the kept years: the last five of the ROIC years of ``method.md`` 4.5
(``RoicYear``), the fiscal years with a NOPAT and both capitals, oldest first, each year's NOPAT
and average capital. Version 1 of the rank held ten (spec 2026-12-27 quality windows). It holds
the company's inflation differential (``method.md`` 7.5), zero for a USD company and for
one with none on file, and the five measures that need no other company. The two measures of
Stability, the years above the hurdle and the relative spread, need the population's limits of
the yearly return and the hurdle in force, so the record keeps the kept years and the differential
they read. A fiscal year's lines are its annual statements' (``QualityYear``), oldest first.

- **Return on capital:** the sum of NOPAT ÷ the sum of average capital over the last
  ``RETURN_YEARS`` kept years. None with fewer than ``MIN_YEARS`` kept years. A capital sum at or
  below zero over those ``RETURN_YEARS`` years gives no figure and a case: ``"above"`` where the
  NOPAT sum is above zero, else ``"below"``, the moat rule's reading (``method.md`` 4.9a). The
  record stores the word, never an infinity.
- **Gross profitability:** gross profit ÷ total assets, the mean over the last ``PROFIT_YEARS``
  fiscal years. A year needs both lines and total assets above zero; the measure needs
  ``PROFIT_MIN`` years.
- **Cash conversion:** the sum of (operating cash flow + capital spending − stock-based pay) ÷ the
  sum of net income over the last ``CONVERSION_YEARS`` fiscal years. Capital spending carries
  FMP's sign, so the operating cash flow plus it is the year's free cash flow. A year needs its
  operating cash flow, its capital spending and its net income; stock-based pay not presented
  counts as nil. The measure needs ``MIN_YEARS`` years. A net income sum at or below zero gives
  no figure and a loss. The record holds the figure without the limit of 1, which the ranking
  applies.
- **Share change:** ln(the diluted count of the newest fiscal year with a count above zero ÷ the
  count five fiscal years before it). Where that count is missing or not above zero it reads four
  years back, else three, and scales the logarithm by 5 ÷ the years (``SHARE_SPANS``).
- **Debt cover:** operating cash flow ÷ total debt, limited to ``COVER_MIN`` and ``COVER_MAX``,
  the mean over the last ``COVER_YEARS`` fiscal years. Total debt is short-term plus long-term
  debt of the year's balance sheet, a line not presented counting as nil; a year with total debt
  at or below zero has a cover of 1. A year needs its operating cash flow and a balance sheet;
  the measure needs one year.

A missing line gives no measure, never an exception, and ``reason`` names the first measure a
company lacks (spec 8.4). The numbers live in the code, as the moat rule's do, and none is a
setting.

``rank_population`` ranks the records with no reason (spec 8.2 and 8.3), the population; the
others keep their reason. A rank is 100 × (members whose figure is no better) ÷ (members), so the
best member has 100 and equal figures share the higher rank. It first forms the two measures of
Stability:

- **Years above the hurdle:** the kept years whose return is above the hurdle in the company's
  currency, (1 + the required return) × (1 + the differential) − 1; a year with capital at or
  below zero counts where its NOPAT is above zero. It ranks as a share of the kept years.
- **Relative spread:** the standard deviation (``pstdev``) of the yearly returns, each limited to
  the population's limits, ÷ their mean. The limits are the 5th and 95th percentiles, by the
  inclusive method, the first and the last of the nineteen cuts that split into ``_CUTS`` parts
  the yearly returns of every kept year with capital above zero of the population. A year with
  capital at or below zero takes the upper limit where its NOPAT is above zero, else the lower.
  With fewer than two such returns there are no limits, no return is limited, and a year with
  capital at or below zero is left out; a company with no year left has a spread of 0. A mean at
  or below zero gives no spread.

Each measure but the debt cover is ranked across the population, the cash conversion first
limited to ``CONVERSION_MAX``. The debt cover is ranked inside the company's group: its industry
where the industry holds ``GROUP_MIN`` members or more, else its sector on the same test, else
the population. A part is the rank of the mean of its measures' ranks, a part of one measure that
measure's rank, and Quality is the rank of the mean of the five parts. A capital case, a loss and
a spread with no mean above zero rank above, or below, every figure, and tie among themselves.
"""

import math
from bisect import bisect_right
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from statistics import fmean, pstdev, quantiles
from typing import Literal

from fairband.engine.roic import RoicYear

QUALITY_VERSION = "fairband-quality/2"
PARTS = ("returns", "stability", "cash_conversion", "dilution", "safety")

MIN_YEARS = 5  # the kept years a rank needs, and the years of the cash conversion
RETURN_YEARS = 3  # the kept years the return on capital reads
CONVERSION_YEARS = 10  # the cash conversion's window, in fiscal years
PROFIT_YEARS = 3  # the gross profitability's window, in fiscal years
PROFIT_MIN = 2  # the years of that window the gross profitability needs
SHARE_SPANS = (5, 4, 3)  # the years back the share change reads, in order
COVER_YEARS = 3  # the debt cover's window, in fiscal years
COVER_MIN = -1.0
COVER_MAX = 1.0
CONVERSION_MAX = 1.0  # the ranking's limit of the cash conversion
GROUP_MIN = 3  # the ranked companies an industry or a sector needs to be a group
_CUTS = 20  # the limits' quantiles cut the yearly returns at every 5%

# Why a company has no rank, in the order they are read (spec 8.4).
REASONS = (
    "fewer than five years of return on capital",
    "no gross profit or total assets on file",
    "fewer than five years of cash flow and net income",
    "no share count three years back",
    "no operating cash flow or balance sheet in the last three years",
)

_RECORD_YEARS = 5  # the kept years a record holds, at most: Stability reads them all

type GroupKind = Literal["industry", "sector", "all"]


@dataclass(frozen=True)
class QualityYear:
    """One fiscal year's annual lines, each ``None`` where not presented. ``capex`` carries FMP's
    sign, spending below zero. ``balance`` says whether the year has an annual balance sheet."""

    year: int
    gross_profit: float | None = None
    total_assets: float | None = None
    cfo: float | None = None
    capex: float | None = None
    stock_pay: float | None = None
    net_income: float | None = None
    shares_diluted: float | None = None
    short_term_debt: float | None = None
    long_term_debt: float | None = None
    balance: bool = False


@dataclass(frozen=True)
class KeptYear:
    """A kept year of the record: its NOPAT and its average invested capital."""

    year: int
    nopat: float
    capital: float


@dataclass(frozen=True)
class Record:
    """A company's record and its five measures that need no other company.

    ``years`` are the kept years, at most five, oldest first. ``return_on_capital`` reads the last
    three of them. It is ``None`` with fewer than five kept years, and also with a capital sum at
    or below zero over those three, where ``capital_case`` says whether their NOPAT sum is above
    zero. ``cash_conversion`` is not limited; it is ``None`` with fewer than five years, and with
    a net income sum at or below zero, where ``conversion_loss`` is true. ``conversion_years``
    counts the years it read.
    ``share_span`` is the years back the share change read.
    """

    years: tuple[KeptYear, ...]
    differential: float
    return_on_capital: float | None
    capital_case: Literal["above", "below"] | None
    gross_profitability: float | None
    cash_conversion: float | None
    conversion_loss: bool
    conversion_years: int
    share_change: float | None
    share_span: int | None
    debt_cover: float | None


@dataclass(frozen=True)
class Rank:
    """A ranked company's Quality and five parts, each above 0 and at most 100, unrounded.

    ``years_above`` counts its kept years above the hurdle. ``relative_spread`` is ``None`` where
    the mean of its limited yearly returns is at or below zero. ``group`` names the group its
    Safety is ranked in, ``""`` for the population, and ``group_size`` counts its members.
    ``position`` is one plus the members of the group with a higher Quality.
    """

    quality: float
    returns: float
    stability: float
    cash_conversion: float
    dilution: float
    safety: float
    years_above: int
    relative_spread: float | None
    group: str
    group_kind: GroupKind
    group_size: int
    position: int


@dataclass(frozen=True)
class Ranking:
    """The ranks of the population by symbol, the reason of each other company, the required
    return the hurdles read, and the limits of the yearly return, ``None`` with fewer than two
    yearly returns."""

    ranks: dict[str, Rank]
    reasons: dict[str, str]
    hurdle: float
    low: float | None
    high: float | None


def read_company(
    kept: Sequence[RoicYear], years: Sequence[QualityYear], differential: float
) -> Record:
    """The record of a company from its kept years, its fiscal years' lines (oldest first) and
    its inflation differential."""
    record_years = tuple(KeptYear(y.year, y.nopat, y.average_capital) for y in kept)
    record_years = record_years[-_RECORD_YEARS:]
    return_on_capital, capital_case = _return_on_capital(record_years)
    conversion, loss, conversion_years = _cash_conversion(years[-CONVERSION_YEARS:])
    share_change, share_span = _share_change(years)
    return Record(
        years=record_years,
        differential=differential,
        return_on_capital=return_on_capital,
        capital_case=capital_case,
        gross_profitability=_gross_profitability(years[-PROFIT_YEARS:]),
        cash_conversion=conversion,
        conversion_loss=loss,
        conversion_years=conversion_years,
        share_change=share_change,
        share_span=share_span,
        debt_cover=_debt_cover(years[-COVER_YEARS:]),
    )


def reason(record: Record) -> str | None:
    """The first sentence of ``REASONS`` that holds; ``None`` for a company with every measure."""
    if len(record.years) < MIN_YEARS:
        return REASONS[0]
    if record.gross_profitability is None:
        return REASONS[1]
    if record.cash_conversion is None and not record.conversion_loss:
        return REASONS[2]
    if record.share_change is None:
        return REASONS[3]
    if record.debt_cover is None:
        return REASONS[4]
    return None


def rank_population(
    records: Mapping[str, Record], groups: Mapping[str, tuple[str, str]], hurdle: float
) -> Ranking:
    """Rank the records with no reason, by symbol. ``groups`` gives a symbol's (industry,
    sector), ``("", "")`` where it lacks one; ``hurdle`` is the policy's required return.

    The ranks are fractions until the end, so equal means tie exactly: a sum of floats depends
    on the order of its terms."""
    reasons: dict[str, str] = {}
    population: dict[str, Record] = {}
    for symbol, record in records.items():
        failure = reason(record)
        if failure is None:
            population[symbol] = record
        else:
            reasons[symbol] = failure
    low, high = _limits(population.values())
    above = {s: _years_above(r, hurdle) for s, r in population.items()}
    spreads = {s: _relative_spread(r, low, high) for s, r in population.items()}

    returns = _part(
        _ranks({s: _capital_score(r) for s, r in population.items()}),
        _ranks({s: _higher(r.gross_profitability) for s, r in population.items()}),
    )
    stability = _part(
        _ranks({s: above[s] / len(r.years) for s, r in population.items()}),
        _ranks({s: _lower(x) for s, x in spreads.items()}),
    )
    conversion = _ranks({s: _conversion_score(r) for s, r in population.items()})
    dilution = _ranks({s: _lower(r.share_change) for s, r in population.items()})
    group, members = _groups({s: groups.get(s, ("", "")) for s in population})
    used = dict.fromkeys(group.values())  # the groups some company is ranked in, in order
    safety: dict[str, Fraction] = {}
    for key in used:
        covers = _ranks({m: _higher(population[m].debt_cover) for m in members[key]})
        safety |= {m: covers[m] for m in members[key] if group[m] == key}
    quality = _part(returns, stability, conversion, dilution, safety)
    qualities = {key: sorted(quality[m] for m in members[key]) for key in used}

    ranks: dict[str, Rank] = {}
    for symbol in population:
        kind, name = group[symbol]
        ordered = qualities[group[symbol]]
        ranks[symbol] = Rank(
            quality=float(quality[symbol]),
            returns=float(returns[symbol]),
            stability=float(stability[symbol]),
            cash_conversion=float(conversion[symbol]),
            dilution=float(dilution[symbol]),
            safety=float(safety[symbol]),
            years_above=above[symbol],
            relative_spread=spreads[symbol],
            group=name,
            group_kind=kind,
            group_size=len(ordered),
            position=1 + len(ordered) - bisect_right(ordered, quality[symbol]),
        )
    return Ranking(ranks=ranks, reasons=reasons, hurdle=hurdle, low=low, high=high)


def _return_on_capital(
    years: Sequence[KeptYear],
) -> tuple[float | None, Literal["above", "below"] | None]:
    """The sum of NOPAT ÷ the sum of capital over the last ``RETURN_YEARS`` of the record's kept
    years, or the case of a capital sum at or below zero; neither with fewer than ``MIN_YEARS``
    kept years."""
    if len(years) < MIN_YEARS:
        return None, None
    read = years[-RETURN_YEARS:]
    nopat = sum(y.nopat for y in read)
    capital = sum(y.capital for y in read)
    if capital <= 0:
        return None, "above" if nopat > 0 else "below"
    return nopat / capital, None


def _gross_profitability(years: Sequence[QualityYear]) -> float | None:
    """The mean of gross profit ÷ total assets over the years that hold both, total assets above
    zero; ``None`` with fewer than ``PROFIT_MIN`` such years."""
    ratios = [
        y.gross_profit / y.total_assets
        for y in years
        if y.gross_profit is not None and y.total_assets is not None and y.total_assets > 0
    ]
    return fmean(ratios) if len(ratios) >= PROFIT_MIN else None


def _cash_conversion(years: Sequence[QualityYear]) -> tuple[float | None, bool, int]:
    """The free cash flow after stock-based pay ÷ net income, summed over the years that hold the
    three lines, whether the net income sum is at or below zero, and the count of those years."""
    free = 0.0
    income = 0.0
    used = 0
    for y in years:
        if y.cfo is None or y.capex is None or y.net_income is None:
            continue
        free += y.cfo + y.capex - (y.stock_pay or 0.0)
        income += y.net_income
        used += 1
    if used < MIN_YEARS:
        return None, False, used
    if income <= 0:
        return None, True, used
    return free / income, False, used


def _share_change(years: Sequence[QualityYear]) -> tuple[float | None, int | None]:
    """ln(the newest count above zero ÷ the count five years before it), else four or three
    years back scaled by 5 ÷ the years; the years back it read."""
    counts = {
        y.year: y.shares_diluted
        for y in years
        if y.shares_diluted is not None and y.shares_diluted > 0
    }
    if not counts:
        return None, None
    newest = max(counts)
    for span in SHARE_SPANS:
        earlier = counts.get(newest - span)
        if earlier is not None:
            return math.log(counts[newest] / earlier) * SHARE_SPANS[0] / span, span
    return None, None


def _debt_cover(years: Sequence[QualityYear]) -> float | None:
    """The mean of operating cash flow ÷ total debt, each year limited, over the years with an
    operating cash flow and a balance sheet; ``None`` with none."""
    covers = []
    for y in years:
        if y.cfo is None or not y.balance:
            continue
        debt = (y.short_term_debt or 0.0) + (y.long_term_debt or 0.0)
        cover = COVER_MAX if debt <= 0 else y.cfo / debt
        covers.append(min(COVER_MAX, max(COVER_MIN, cover)))
    return fmean(covers) if covers else None


def _limits(records: Iterable[Record]) -> tuple[float | None, float | None]:
    """The 5th and 95th percentiles, by the inclusive method, of the yearly returns of the kept
    years with capital above zero; ``None`` with fewer than two such returns."""
    returns = [y.nopat / y.capital for r in records for y in r.years if y.capital > 0]
    if len(returns) < 2:
        return None, None
    cuts = quantiles(returns, n=_CUTS, method="inclusive")
    return cuts[0], cuts[-1]  # the first and the last of the 19 cuts: the 5th and 95th percentiles


def _years_above(record: Record, hurdle: float) -> int:
    """The kept years whose return is above the hurdle in the company's currency; a year with
    capital at or below zero is above where its NOPAT is above zero."""
    own = (1 + hurdle) * (1 + record.differential) - 1
    return sum(y.nopat > 0 if y.capital <= 0 else y.nopat / y.capital > own for y in record.years)


def _relative_spread(record: Record, low: float | None, high: float | None) -> float | None:
    """The standard deviation (``pstdev``) of the limited yearly returns ÷ their mean; ``None``
    where the mean is at or below zero. With no limits a year with capital at or below zero is
    left out, and a company with no year left has a spread of 0."""
    if low is None or high is None:
        returns = [y.nopat / y.capital for y in record.years if y.capital > 0]
    else:
        returns = [_limited(y, low, high) for y in record.years]
    if not returns:
        return 0.0
    mean = fmean(returns)
    return pstdev(returns) / mean if mean > 0 else None


def _limited(year: KeptYear, low: float, high: float) -> float:
    """A year's return inside the limits; with capital at or below zero, the upper limit where
    its NOPAT is above zero, else the lower."""
    if year.capital <= 0:
        return high if year.nopat > 0 else low
    return min(high, max(low, year.nopat / year.capital))


def _higher(figure: float | None) -> float:
    """The score of a figure where higher is better; none scores below all."""
    return -math.inf if figure is None else figure


def _lower(figure: float | None) -> float:
    """The score of a figure where lower is better; none scores below all."""
    return -math.inf if figure is None else -figure


def _capital_score(record: Record) -> float:
    """The return on capital, or a capital case above or below every figure."""
    if record.capital_case is not None:
        return math.inf if record.capital_case == "above" else -math.inf
    return _higher(record.return_on_capital)


def _conversion_score(record: Record) -> float:
    """The cash conversion at most ``CONVERSION_MAX``, a loss below every figure."""
    if record.conversion_loss or record.cash_conversion is None:
        return -math.inf
    return min(CONVERSION_MAX, record.cash_conversion)


def _ranks[S: (float, Fraction)](scores: Mapping[str, S]) -> dict[str, Fraction]:
    """rank(x) = 100 × (members whose score is no higher than x's) ÷ (members), a higher score
    better."""
    ordered = sorted(scores.values())
    return {s: Fraction(100 * bisect_right(ordered, x), len(ordered)) for s, x in scores.items()}


def _part(*ranks: Mapping[str, Fraction]) -> dict[str, Fraction]:
    """The rank, across the members, of the mean of each member's ranks."""
    return _ranks({s: sum((r[s] for r in ranks), Fraction(0)) / len(ranks) for s in ranks[0]})


def _groups(
    named: Mapping[str, tuple[str, str]],
) -> tuple[dict[str, tuple[GroupKind, str]], dict[tuple[GroupKind, str], list[str]]]:
    """Each symbol's group, its kind and its name, and each group's members: the industry where
    it holds ``GROUP_MIN`` symbols or more, else the sector on the same test, else all. An empty
    name is no group."""
    members: dict[tuple[GroupKind, str], list[str]] = {("all", ""): list(named)}
    for symbol, (industry, sector) in named.items():
        if industry:
            members.setdefault(("industry", industry), []).append(symbol)
        if sector:
            members.setdefault(("sector", sector), []).append(symbol)
    group: dict[str, tuple[GroupKind, str]] = {}
    for symbol, (industry, sector) in named.items():
        if len(members.get(("industry", industry), ())) >= GROUP_MIN:
            group[symbol] = ("industry", industry)
        elif len(members.get(("sector", sector), ())) >= GROUP_MIN:
            group[symbol] = ("sector", sector)
        else:
            group[symbol] = ("all", "")
    return group, members
