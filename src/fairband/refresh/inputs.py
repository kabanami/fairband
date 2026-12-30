"""Assembly: one company's stored facts and observations to the engine's ``CompanyInputs``.

The statement side (``series_for``, the capital years, the balance years, the tax rate, the
trailing figures and the share count) is ``inputs_statements``; its docstring states those rules.
``build_inputs`` adds:

- the consensus: one ``QuarterEstimate`` per period of the ``estimate-quarter`` rows and one
  ``AnnualEstimate`` per period of the ``estimate-annual`` rows, in period-end order, an annual one
  with its EPS, net-income and revenue analyst counts; the fiscal year is FMP's when stored, else
  derived from the company's fiscal-year end (``FiscalCalendar``), and so is the quarter label.
  Each of the two datasets is read from one vendor answer, the newest that holds a row for the
  company (``answer_observations``, spec 2026-11-13 6): FMP moves a period end by a day between
  answers, and an older answer's row would stand beside the new one. An empty answer stores no
  rows, so the earlier answer's rows still serve. Inside the answer, as a guard, a row whose period
  end lies within ``SAME_PERIOD_DAYS`` of the period's first row is that period, whatever its
  label; the row kept has the larger EPS analyst count, a tie or no count keeping the later period
  end, so the NTM window chains (``ntm_window``). The labels are information on the kept row and
  decide nothing here;
- the street's trailing EPS: the sum of the ``street-actual`` values whose periods are exactly the
  trailing period ends, the four quarters' or the two half-years', each read on the quote date's
  basis by the split rule; ``None`` when one is missing or the trailing figures are a fiscal year,
  which leaves the SBC basis unknown (``mech/1.2``). FMP states them in USD: for a company in
  another currency each comes into it at its period end's rate, and a period end with no rate
  leaves them unknown;
- the price and its date from the ``quote``; the market cap from the quote, else the profile, else
  the universe row; ``is_adr`` from the profile, else the universe row (``adr_flag``, which the
  company read shares);
- the country, which picks the statutory tax rate: the ``country`` of the latest stored profile
  payload (the headquarters, spec 6.6), else the universe row's, else ``"unknown"``
  (``country_for``). The tax rate's note (``notes``) names the country, where it came from, and the
  rate's year and source;
- the currency: the newest annual income statement's, else the universe row's, else ``"unknown"``.
  For a currency other than USD (spec 2026-11-10 7): the rate, the close of the pair ``USD<code>``
  at the price date (``rates.rates_for``, at today without a price), stale when that close is more
  than ``fx_stale_days`` before it, cited as ``fx_rate`` (the source names where the close came
  from and the pair, ``FMP historical-price-eod/light USD<code>`` for the history's, ``FMP quote
  USD<code>`` for a stored pair quote's, ``as_of`` the close's date); and the inflation
  differential of the inflation table (``policy.inflation``), cited as
  ``inflation_differential`` (the table's source, as of its retrieval date) with a note
  naming both means, "TWD 1.600% against USD 2.120%, the IMF World Economic Outlook October 2026
  means of 2027 to 2031". A USD row has the rate 1, no rate date and d 0, cited nowhere;
- the refusal, the first that applies (spec 2026-11-10 7.5): "no financial statements"; the
  statements' missing tax rate, for every company; "reporting currency unknown"; "no exchange rate
  for <code>" without a usable history of the pair or without a close at or before the price
  date; "no inflation projection for <code>" for a currency the table lacks; "<code>: expected
  inflation <π>% above the <bound>% bound" for one whose mean projection is above
  ``inflation_max``; the listed-share basis's ("share basis unclear: ..."). The three that name
  a code are marked ``currency_refused``, so the engine names the code on the result with no
  rate; the statements', the tax rate's and an unknown currency's are not;
- the next earnings date (``None`` when before ``today``) and the closes of the latest
  price-history payload (none when it is absent or does not parse). Assembly reads no row of the
  provider ``gf``: no EPS (spec 2026-11-19 7.1), and no moat score since method 1.8; the key
  ratios and the summaries a fetch stored before stay in the store, unread;
- the moat class (spec 2026-11-19 8.5): the company's row of the moat table, which the refresh's
  stage ``moat`` loaded from the packaged file (``with_table_moat``, the last step), its class
  and whether it is the owner's or an agent's (``moat_judged``), cited as ``moat_class``: the
  file's row to ``moat table <version>`` as of the entry's date, the owner's to ``owner`` and an
  agent's to ``agent <actor>`` as of the day of the write, each entered at the row's time, and
  noted with the class, ``"Wide"``, or with the reason after it, ``"Wide: <reason>"``. With no
  row the class is ``None``, which the engine refuses "no moat class", cited and noted nowhere;
- the newest balance sheet (``newest_sheet``, spec 2026-11-13 12.2), a fiscal year's or a
  quarter's, the fiscal year's on a tie: ``sheet``, with its period, its label, whether it is a
  quarter's, the liquidation floor's two lines and the minority interest as presented, cited as
  ``balance_sheet`` (``FMP balance-sheet-statement``, as of its period end, its facts' newest
  observation and entry); and from it the debt, short-term plus long-term debt, and the cash, cash
  and equivalents plus short-term investments: a line it does not present counts as nil and is
  named in the input's note (``"longTermDebt not presented"``), and with both lines missing the
  figure is ``None``. The quarterly sheet moves neither the data date nor the ``statements``
  input. The sheet carries the five lines the note ``sheet-shift`` compares (short-term and
  long-term debt, cash and equivalents, short-term investments, the minority interest) as it
  presents them, and, when it is a quarter's, the newest annual sheet's beside them (spec
  2026-11-13 12.5);
- the peers and their source: ``peers.peer_figures`` on the given deciles; none without them;
- the stock splits: a split dated after the oldest trailing period's end and at or before the price
  date puts every share count and per-share figure on the quote date's basis, each trailing period
  read on its own count (``inputs_splits``), with the ``split-pending`` note;
- the ADR ratio (spec 2026-11-19 6.2): on a row with the ADR flag, the whole number the split
  rule finds from the share counts on file and the quote's (``inputs_splits.found_ratio``), by
  which it reads an ADR's counts and trailing EPS on the quote's share basis first, with the
  ``basis-scaled`` note, or refuses the row when the diluted count differs from the quote's and
  no whole number explains it; ``None`` where the counts agree and on a row without the flag. It
  is an estimate under ``counts-ratio``, cited to the quote. No vendor's ratio is read;
- the method that values the company (spec 2026-12-30 listed-only companies, 5.6): none where the
  latest row of the universe that lists the symbol is admitted and names none, a listed-only
  company's (``CompanyRow.listed_only``), which the engine refuses first of all; else
  ``mechanical``, for an excluded row and, as before, for a symbol no universe lists. Every other
  input of a listed-only company is read as any company's is.

``provenance`` holds an entry under each key the route cites (``route`` module docstring) whose
input the store supplied; an input it did not supply has none and cites "unknown". The source names
the vendor and its route (``"FMP quote"``, ``"FMP earnings"``) or the tax table; ``as_of`` is
the row's date and ``observed_at`` and ``entered_at`` the row's, the newest of several rows.
Nothing here raises on missing data: a missing piece is ``None``, a flag or a refusal. An unknown
dataset name is a programming error and raises ``ValueError``.
"""

import json
import sqlite3
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from functools import cache

from fairband.engine.anchor import SAME_PERIOD_DAYS, AnnualEstimate, QuarterEstimate
from fairband.engine.balance import NewestSheet, SheetFigures
from fairband.engine.classifier import Deciles
from fairband.engine.route import CompanyInputs
from fairband.engine.types import MECHANICAL, Provenance
from fairband.policy import Policy
from fairband.policy.inflation import InflationTable, load_inflation_table
from fairband.policy.tax import TaxTable
from fairband.refresh.inputs_splits import SplitFigures, apply_splits, splits_for
from fairband.refresh.inputs_statements import (
    PROFILE_SOURCE,
    SCREENER_SOURCE,
    FiscalCalendar,
    SheetRead,
    Statements,
    balance_sums,
    country_for,
    newest_sheet,
    series_for,
    statements_for,
)
from fairband.refresh.peers import peer_figures
from fairband.refresh.rates import NO_RATE, FxSeries, Rate, rates_for
from fairband.store.companies import CompanyRow, latest_company
from fairband.store.moat import moat_row
from fairband.store.observations import ObservationRow, answer_observations, observations_for
from fairband.store.vendor import latest_response, response_payload
from fairband.vendors.normalize_fmp import price_closes, value_as_date

__all__ = ["build_inputs", "latest_price", "series_for", "with_table_moat"]

_OBSERVATIONS = frozenset(
    {
        "estimate-annual",
        "estimate-quarter",
        "street-actual",
        "earnings-date",
        "quote",
        "profile",
        "split",
    }
)
# Read from one vendor answer, the newest that holds rows (spec 2026-11-13 6); every other
# dataset is read by the newest row of each period and field.
_ONE_ANSWER = frozenset({"estimate-annual", "estimate-quarter"})
_QUOTE, _PROFILE, _SCREENER = "FMP quote", PROFILE_SOURCE, SCREENER_SOURCE
_ESTIMATES, _EARNINGS = "FMP analyst-estimates", "FMP earnings"
_CLOSES = "FMP historical-price-eod/full"
_FX_HISTORY = "FMP historical-price-eod/light"
_BALANCE_SHEET = "FMP balance-sheet-statement"
_CURRENCY_UNKNOWN = "reporting currency unknown"
_MOAT = "moat_class"  # the key of the moat class's citation and note
_MOAT_TABLE = "moat table"  # a file row's source, before the table's version

type _Cited[T] = tuple[T, Provenance | None]
type _Closes = tuple[tuple[date, float], ...]
type _Actuals = tuple[tuple[date, float], ...]  # the street actual at each trailing period end


def build_inputs(
    conn: sqlite3.Connection,
    symbol: str,
    policy: Policy,
    tax: TaxTable,
    today: date,
    deciles: Deciles | None = None,
    *,
    inflation: InflationTable | None = None,
) -> CompanyInputs:
    """Everything the engine reads for ``symbol``, from the store; ``deciles`` classify its peers,
    and without them it has none. The policy gives the peers' industry fallback, the split rule's
    tolerance and the currency's bounds; ``inflation`` is the inflation table, the packaged one
    unless given."""
    company = latest_company(conn, symbol)
    country, origin = country_for(conn, symbol, company)
    stated = statements_for(conn, symbol, country, tax, today)
    provenance = dict(stated.provenance)

    def cite[T](name: str, found: _Cited[T]) -> T:
        value, source = found
        if source is not None:
            provenance[name] = source
        return value

    def read(dataset: str) -> list[ObservationRow]:
        if dataset not in _OBSERVATIONS:
            raise ValueError(f"not an observation dataset: {dataset}")
        if dataset in _ONE_ANSWER:
            return answer_observations(conn, symbol, dataset)
        return observations_for(conn, symbol, dataset)

    quote, profile = read("quote"), read("profile")
    price = _field(quote, "price")
    calendar = stated.calendar
    currency = stated.currency or (None if company is None else company.currency)
    day = price.as_of if price is not None and price.as_of is not None else today
    money = _currency(conn, currency, day, inflation or _packaged_inflation(), policy)
    provenance.update(money.provenance)
    flags = stated.flags
    is_adr = _adr_flag(profile, company) is True
    quarters = cite("estimates_quarter", _quarter_estimates(read("estimate-quarter"), calendar))
    annual = cite("estimates_annual", _annual_estimates(read("estimate-annual"), calendar))
    street = _street_actuals(read("street-actual"), stated)
    actuals = cite("street_ttm_eps", money.actuals(street, policy))
    read_sheet = newest_sheet(conn, symbol)
    sheet = cite("balance_sheet", _sheet(read_sheet))
    sums = balance_sums({} if read_sheet is None else read_sheet.lines)
    notes = _tax_note(country, origin, stated) | money.notes
    notes.update({name: note for name, (_, note) in sums.items() if note is not None})
    peers = peer_figures(conn, symbol, deciles, policy, tax, today)
    read_figures = SplitFigures(
        shares_diluted=stated.shares_diluted,
        trailing=stated.trailing,
        periods=stated.trailing_periods,
        street_actuals=actuals,
        quarter_estimates=quarters,
        annual_estimates=annual,
    )
    quote_cap = _field(quote, "market_cap")
    split = apply_splits(
        read_figures,
        splits_for(conn, symbol),
        statement_end=None if stated.trailing is None else stated.trailing.period_end,
        price_date=None if price is None else price.as_of,
        quote_market_cap=_float(quote_cap),
        quote_price=_float(price),
        tolerance=policy.split_implied_count_tolerance,
        is_adr=is_adr,
    )
    if split.adr_ratio is not None:
        # found from the quote's count, its market cap ÷ its price, and the statements' counts
        provenance["adr_ratio"] = _cite(_QUOTE, [r for r in (quote_cap, price) if r is not None])
    figures = split.figures
    notes.update(split.notes)
    flags = flags + tuple(f for f in (split.flag, split.basis_flag) if f is not None)
    found = CompanyInputs(
        symbol=symbol,
        name=company.name if company is not None and company.name else symbol,
        country=country,
        currency=currency or "unknown",
        is_adr=is_adr,
        market_cap=cite("market_cap", _market_cap(quote, profile, company)),
        price=cite("price", _value(price, _QUOTE)),
        price_date=None if price is None else price.as_of,
        shares_diluted=figures.shares_diluted,
        series=stated.series,
        capital_years=stated.capital_years,
        tax_rate_latest=stated.tax_rate_latest,
        trailing=figures.trailing,
        quarter_estimates=figures.quarter_estimates,
        annual_estimates=figures.annual_estimates,
        street_ttm_eps=figures.street_ttm_eps,
        moat_class=None,  # the table's, below
        next_earnings=cite("next_earnings", _next_earnings(read("earnings-date"), today)),
        closes=cite("closes", _closes(conn, symbol)),
        data_date=stated.data_date,
        provenance=provenance,
        input_flags=flags,
        refusal=stated.refusal or stated.tax_refusal or money.refusal or split.refusal,
        estimate_methods={**stated.estimate_methods, **split.estimate_methods},
        notes=notes,
        peers=peers.figures,
        peer_source=peers.source,
        debt=sums["debt"][0],
        cash=sums["cash"][0],
        sheet=sheet,
        balance_years=stated.balance_years,
        adr_ratio=split.adr_ratio,
        fx_rate=1.0 if money.rate is None else money.rate.rate,
        fx_date=None if money.rate is None else money.rate.date,
        inflation_differential=money.differential,
        fx_stale=money.rate is not None and money.rate.stale,
        currency_refused=money.refused(stated),
        stock_pay=stated.stock_pay,
        valued_by=None if company is not None and company.listed_only else MECHANICAL,
    )
    return with_table_moat(conn, found)


def with_table_moat(conn: sqlite3.Connection, inputs: CompanyInputs) -> CompanyInputs:
    """``inputs`` on the company's row of the moat table (spec 2026-11-19 8.5; module docstring):
    its class, whether it is judged, its citation and its note under ``moat_class``; with no row,
    no class, citation or note. ``build_inputs`` ends with it, and a test's fake may call it."""
    row = moat_row(conn, inputs.symbol)
    provenance = {k: v for k, v in inputs.provenance.items() if k != _MOAT}
    notes = {k: v for k, v in inputs.notes.items() if k != _MOAT}
    if row is None:
        return replace(
            inputs, moat_class=None, moat_judged=False, provenance=provenance, notes=notes
        )
    if row.source == "file":
        source = f"{_MOAT_TABLE} {row.file_version}"
    else:
        source = row.principal if row.actor is None else f"{row.principal} {row.actor}"
    # a reason of spaces is none: the note is the class alone, with no ": " after it
    note = f"{row.moat}: {row.reason}" if row.reason and row.reason.strip() else row.moat
    return replace(
        inputs,
        moat_class=row.moat,
        moat_judged=row.source != "file",
        provenance=provenance | {_MOAT: Provenance(source, row.judged_on, None, row.at)},
        notes=notes | {_MOAT: note},
    )


@dataclass(frozen=True)
class _Money:
    """The reporting currency as assembly reads it: its pair's series and the rate at the price
    date (``None`` for USD, which needs none, and for a currency refused), its inflation
    differential, the refusal when the method cannot price it, and the provenance and the notes of
    the rate and the differential."""

    currency: str | None
    series: FxSeries | None = None
    rate: Rate | None = None
    differential: float = 0.0
    refusal: str | None = None
    provenance: dict[str, Provenance] = field(default_factory=dict)
    notes: dict[str, str] = field(default_factory=dict)

    def actuals(self, found: _Cited[_Actuals], policy: Policy) -> _Cited[_Actuals]:
        """The street actuals, each at its period end's rate in the currency; none when a period
        end has no rate. USD's as found."""
        values, source = found
        if self.currency == "USD" or not values:
            return found
        moved = []
        for end, eps in values:
            rate = self._at(end, policy)
            if rate is None:
                return (), None
            moved.append((end, eps * rate))
        return tuple(moved), source

    def _at(self, day: date, policy: Policy) -> float | None:
        rate = None if self.series is None else self.series.at(day, policy.fx_stale_days)
        return None if rate is None else rate.rate

    def refused(self, stated: Statements) -> bool:
        """Whether the row's refusal is this currency's own, its code known (no rate, no inflation
        projection, inflation above the bound): not a refusal before it, the statements' or the
        tax rate's, nor an unknown currency's, which names no code."""
        before = stated.refusal or stated.tax_refusal
        return before is None and self.refusal is not None and self.currency is not None


@cache
def _packaged_inflation() -> InflationTable:
    return load_inflation_table()


def _currency(
    conn: sqlite3.Connection,
    currency: str | None,
    day: date,
    table: InflationTable,
    policy: Policy,
) -> _Money:
    """The reporting ``currency`` at ``day``, the price date: its rate and differential, cited, or
    the refusal (the module docstring)."""
    if currency is None:
        return _Money(None, refusal=_CURRENCY_UNKNOWN)
    if currency == "USD":
        return _Money(currency)
    series = rates_for(conn, currency)
    rate = None if series is None else series.at(day, policy.fx_stale_days)
    if series is None or rate is None:
        return _Money(currency, refusal=NO_RATE.format(code=currency))
    found, differential = table.rate_for(currency), table.differential(currency)
    usd = table.rate_for("USD")
    if found is None or differential is None or usd is None:
        return _Money(currency, series, refusal=f"no inflation projection for {currency}")
    bound = policy.inflation_max
    if found.mean > bound:
        refusal = f"{currency}: expected inflation {found.mean:.1%} above the {bound:.0%} bound"
        return _Money(currency, series, refusal=refusal)
    note = (
        f"{currency} {found.mean:.3%} against USD {usd.mean:.3%}, the IMF World Economic Outlook "
        f"{table.vintage} means of {found.years[0]} to {found.years[-1]}"
    )
    source = f"{_QUOTE if rate.quoted else _FX_HISTORY} USD{currency}"  # where the close came from
    provenance = {
        "fx_rate": Provenance(source, rate.date, rate.observed_at, None),
        "inflation_differential": Provenance(
            table.source, date.fromisoformat(table.retrieved), None, None
        ),
    }
    return _Money(
        currency, series, rate, differential, None, provenance, {"inflation_differential": note}
    )


def latest_price(conn: sqlite3.Connection, symbol: str) -> tuple[float | None, date | None]:
    """The price of the newest stored quote and its date, as ``build_inputs`` reads them;
    ``(None, None)`` when the store holds no quote price for ``symbol``."""
    row = latest_quote(conn, symbol)
    return (None, None) if row is None else (_float(row), row.as_of)


def latest_quote(conn: sqlite3.Connection, symbol: str) -> ObservationRow | None:
    """The newest stored quote's price row, the one ``build_inputs`` cites for the price input,
    its date and its stamps with it; ``None`` when the store holds no quote price."""
    return _field(observations_for(conn, symbol, "quote"), "price")


def _quarter_estimates(
    rows: Sequence[ObservationRow], calendar: FiscalCalendar | None
) -> _Cited[tuple[QuarterEstimate, ...]]:
    if calendar is None:
        return (), None
    estimates = _one_per_period(
        (
            QuarterEstimate(
                period_end=period,
                fiscal_year=_fiscal_year(fields, period, calendar),
                fiscal_period=f"Q{_whole(fields.get('fiscal_period')) or calendar.quarter(period)}",
                eps=_float(fields.get("eps_avg")),
                revenue=_float(fields.get("revenue_avg")),
                net_income=_float(fields.get("net_income_avg")),
                analysts=_whole(fields.get("analysts_eps")),
            )
            for period, fields in _by_period(rows).items()
        ),
        lambda q: q.analysts,
    )
    return estimates, _cite(_ESTIMATES, rows) if estimates else None


def _annual_estimates(
    rows: Sequence[ObservationRow], calendar: FiscalCalendar | None
) -> _Cited[tuple[AnnualEstimate, ...]]:
    if calendar is None:
        return (), None
    estimates = _one_per_period(
        (
            AnnualEstimate(
                fiscal_year=_fiscal_year(fields, period, calendar),
                period_end=period,
                eps=_float(fields.get("eps_avg")),
                revenue=_float(fields.get("revenue_avg")),
                net_income=_float(fields.get("net_income_avg")),
                analysts_eps=_whole(fields.get("analysts_eps")),
                analysts_net_income=_whole(fields.get("analysts_net_income")),
                analysts_revenue=_whole(fields.get("analysts_revenue")),
            )
            for period, fields in _by_period(rows).items()
        ),
        lambda a: a.analysts_eps,
    )
    return estimates, _cite(_ESTIMATES, rows) if estimates else None


def _one_per_period[E: (QuarterEstimate, AnnualEstimate)](
    estimates: Iterable[E], analysts: Callable[[E], int | None]
) -> tuple[E, ...]:
    """One estimate per period, in period-end order: a guard for two rows of one period inside one
    answer. Walking the rows by period end, a row ending within ``SAME_PERIOD_DAYS`` of the current
    period's first row joins that period; of a period's rows, the one kept has the most EPS
    ``analysts``, a tie or no count taking the later period end; a count beats none."""
    periods: list[list[E]] = []
    for estimate in sorted(estimates, key=lambda e: e.period_end):
        if periods and (estimate.period_end - periods[-1][0].period_end).days <= SAME_PERIOD_DAYS:
            periods[-1].append(estimate)
        else:
            periods.append([estimate])

    def rank(estimate: E) -> tuple[int, date]:
        count = analysts(estimate)
        return (-1 if count is None else count), estimate.period_end

    return tuple(max(same, key=rank) for same in periods)


def _street_actuals(
    rows: Sequence[ObservationRow], stated: Statements
) -> _Cited[tuple[tuple[date, float], ...]]:
    """The street actual at each trailing period end (``trailing_quarter_ends``: the four
    quarters', or the two half-years'), in order; none when one is missing or the trailing figures
    are a fiscal year. Their sum is the street's trailing EPS (``SplitFigures.street_ttm_eps``)."""
    ends = stated.trailing_quarter_ends
    actual = {r.period: r for r in rows if r.field == "eps_actual" and r.value is not None}
    matched = [actual[end] for end in ends if end in actual]
    if not ends or len(matched) != len(ends):
        return (), None
    found = tuple((end, _float(actual[end]) or 0.0) for end in ends)
    return found, _cite(_EARNINGS, matched)


def _market_cap(
    quote: Sequence[ObservationRow], profile: Sequence[ObservationRow], company: CompanyRow | None
) -> _Cited[float | None]:
    for rows, source in ((quote, _QUOTE), (profile, _PROFILE)):
        row = _field(rows, "market_cap")
        if row is not None:
            return _value(row, source)
    if company is None or company.market_cap is None:
        return None, None
    stamp = company.observed_at
    return float(company.market_cap), Provenance(_SCREENER, stamp.date(), stamp, None)


def _sheet(read: SheetRead | None) -> _Cited[NewestSheet | None]:
    """The newest balance sheet as the engine reads it, its floor's two lines and its minority
    interest as presented, cited as of its period end with its facts' newest observation and
    entry; with the five lines the note ``sheet-shift`` compares, its own and, beside a quarter's,
    the newest annual sheet's (spec 2026-11-13 12.5); none without a sheet."""
    if read is None:
        return None, None
    sheet = NewestSheet(
        period_end=read.period_end,
        label=read.label,
        quarterly=read.quarterly,
        total_current_assets=read.lines.get("totalCurrentAssets"),
        total_liabilities=read.lines.get("totalLiabilities"),
        minority_interest=read.lines.get("minorityInterest"),
        figures=_figures(read),
        annual=None if read.annual is None else _figures(read.annual),
    )
    return sheet, Provenance(_BALANCE_SHEET, read.period_end, read.observed_at, read.entered_at)


def _figures(read: SheetRead) -> SheetFigures:
    """The five lines of a balance sheet the note ``sheet-shift`` compares, under its label, each
    as the sheet presents it."""
    return SheetFigures(
        label=read.label,
        short_term_debt=read.lines.get("shortTermDebt"),
        long_term_debt=read.lines.get("longTermDebt"),
        cash_and_equivalents=read.lines.get("cashAndCashEquivalents"),
        short_term_investments=read.lines.get("shortTermInvestments"),
        minority_interest=read.lines.get("minorityInterest"),
    )


def adr_flag(conn: sqlite3.Connection, symbol: str, company: CompanyRow | None) -> bool | None:
    """The company's ADR flag as ``build_inputs`` reads it: the latest stored profile's, else the
    universe row ``company``'s; ``None`` with neither, which assembly reads as no ADR."""
    return _adr_flag(observations_for(conn, symbol, "profile"), company)


def _adr_flag(profile: Sequence[ObservationRow], company: CompanyRow | None) -> bool | None:
    row = _field(profile, "is_adr")
    if row is not None and row.value is not None:
        return row.value == 1
    return None if company is None else company.is_adr


def _next_earnings(rows: Sequence[ObservationRow], today: date) -> _Cited[date | None]:
    row = _field(rows, "next_date")
    if row is None or row.value is None or value_as_date(row.value) < today:
        return None, None
    return value_as_date(row.value), _cite(_EARNINGS, [row])


def _tax_note(country: str, origin: str | None, stated: Statements) -> dict[str, str]:
    """The tax rate's note, by input name: the country, where it came from, and the rate's year
    and source; none without a rate."""
    cited = stated.provenance.get("tax_rate_latest")
    if origin is None or stated.tax_year is None or cited is None:
        return {}
    note = (
        f"{country}, the headquarters country in the {origin}: its {stated.tax_year} statutory "
        f"rate, from {cited.source}"
    )
    return {"tax_rate_latest": note}


def stored_closes(conn: sqlite3.Connection, symbol: str) -> _Closes:
    """The closes ``build_inputs`` reads, oldest first, without building the rest: the report
    export's price table reads them (``reports.charts``)."""
    return _closes(conn, symbol)[0]


def cited_closes(conn: sqlite3.Connection, symbol: str) -> _Cited[_Closes]:
    """The closes ``build_inputs`` reads, oldest first, and the provenance of the ``closes``
    input, ``None`` without closes: a linked ticker's copy reads its own (``copies``)."""
    return _closes(conn, symbol)


def _closes(conn: sqlite3.Connection, symbol: str) -> _Cited[_Closes]:
    """The closes of the latest usable price-history response; none without one that parses."""
    response = latest_response(conn, "fmp", "price-history", symbol, {"symbol": symbol})
    text = None if response is None else response_payload(conn, response.id)
    if response is None or text is None:
        return (), None
    try:
        closes = tuple(price_closes(json.loads(text)))
    except ValueError:
        return (), None
    if not closes:
        return (), None
    return closes, Provenance(_CLOSES, closes[-1][0], response.observed_at, None)


def _field(rows: Sequence[ObservationRow], name: str) -> ObservationRow | None:
    """The field's row with a value from the newest response, if any."""
    held = [r for r in rows if r.field == name and r.value is not None]
    return max(held, key=lambda r: r.response_id, default=None)


def _value(row: ObservationRow | None, source: str) -> _Cited[float | None]:
    return (None, None) if row is None else (_float(row), _cite(source, [row]))


def _cite(source: str, rows: Sequence[ObservationRow]) -> Provenance:
    """The rows' newest as-of date, observation and entry."""
    dates = [r.as_of for r in rows if r.as_of is not None]
    return Provenance(
        source,
        max(dates, default=None),
        max(r.observed_at for r in rows),
        max(r.entered_at for r in rows),
    )


def _by_period(rows: Sequence[ObservationRow]) -> dict[date, dict[str, ObservationRow]]:
    """Each dated period's rows by field, in the store's order: oldest period first."""
    out: dict[date, dict[str, ObservationRow]] = {}
    for row in rows:
        if row.period is not None:
            out.setdefault(row.period, {})[row.field] = row
    return out


def _fiscal_year(fields: dict[str, ObservationRow], period: date, calendar: FiscalCalendar) -> int:
    stored = _whole(fields.get("fiscal_year"))
    return calendar.fiscal_year(period) if stored is None else stored


def _float(row: ObservationRow | None) -> float | None:
    return None if row is None or row.value is None else float(row.value)


def _whole(row: ObservationRow | None) -> int | None:
    return None if row is None or row.value is None else int(row.value)
