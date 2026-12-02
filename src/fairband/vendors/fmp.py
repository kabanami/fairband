"""The Financial Modeling Prep adapter: one method per route of the stable API.

Each method makes one ``VendorHttp.get`` and returns the ``VendorResponse``; build the client with
``BASE_URL`` and the key among its secrets, so the key is scrubbed from everything it emits. The
key travels as the ``apikey`` query parameter. Symbols arrive in the exchange form the store keeps
(``BRK.B``) and leave in FMP's form (``BRK-B``); this class is the only place that converts them on
the way out (``normalize_fmp.screener_rows`` and ``peer_symbols`` convert the screener's and the
peers' symbols on the way back).

Routes and parameters, checked on 2026-11-01 against the FMP stable documentation
(https://site.financialmodelingprep.com/developer/docs/stable, each route's page and its
documented response example):

- ``company-screener``: ``exchange``, ``marketCapMoreThan``, ``isEtf``, ``isFund``,
  ``isActivelyTrading``, ``limit``. Confirmed. ``includeAllShareClasses=true`` lists every share
  class of a company, where the default lists one (two live calls of 2026-12-02, spec 2026-12-02
  share classes, 5.2 and section 8).
- ``profile``: ``symbol``. Confirmed.
- ``quote``: ``symbol``; ``batch-quote``: ``symbols`` (comma-separated). Both confirmed as routes.
  The documentation lists ``batch-quote`` for the higher plans only, and with no key here it is
  unchecked which of the two this account serves: ``quote`` serves one symbol, ``batch-quote``
  several.
- ``income-statement``, ``balance-sheet-statement``, ``cash-flow-statement``: ``symbol``,
  ``period`` (``annual`` or ``quarter``), ``limit``. Confirmed.
- ``balance-sheet-statement-as-reported``: ``symbol``, ``period``, ``limit``. Confirmed.
- ``analyst-estimates``: ``symbol``, ``period``, ``page``, ``limit``. Confirmed. Quarterly rows
  reach far into the future, so a quarterly request asks for 40 rows and the engine picks the
  quarters by period, never by row order (source-evidence DS-08/10/11); annual asks for 6.
- ``earnings``: ``symbol``, ``limit``, ``includeReportTimes``. Confirmed. ``includeReportTimes=true``
  adds ``periodEnding``, ``fiscalYear``, ``fiscalPeriod``, ``confirmed`` and ``time`` (live probe
  2026-10-29, source-evidence DS-19), so a street actual is keyed by its fiscal quarter end.
- ``historical-price-eod/full``: ``symbol``, ``from``, ``to``. Confirmed; ``to`` is left out, so
  the history runs to the latest close.
- ``stock-peers``: ``symbol``; the answer is a list of objects, each with a ``symbol``. From the
  growth routes spec (2026-11-02); not checked here, the documentation page refusing an automated
  read.
- ``splits``: ``symbol``; each row a ``date``, a ``numerator``, a ``denominator`` and a
  ``splitType``, newest first; a split appears from its effective date (checked live 2026-11-10 on
  NVDA, WMT and META).
- ``historical-price-eod/light`` on a forex pair: ``symbol`` (the pair, ``USDTWD``), ``from``;
  daily rows ``{symbol, date, price, volume}``, newest first, the price in units of the currency
  per USD. ``quote`` and ``batch-quote`` answer the pairs' quotes as they answer a stock's
  (checked live 2026-11-10, spec 2026-11-10 section 5).

The agent's pass-throughs (spec 2026-11-06 Tier 2, 15.3), checked on 2026-11-06 against the
stable documentation's examples as a web search returns them (the pages themselves refuse an
automated read, so the parameter tables are unchecked):

- ``earning-call-transcript``: ``symbol``, ``year``, ``quarter``; the answer lists the call with
  its ``symbol``, ``period``, ``year``, ``date`` and ``content``.
- ``news/stock``: ``symbols`` (the one company here), ``limit``.
- ``revenue-product-segmentation``, ``revenue-geographic-segmentation``: ``symbol``; ``period``
  and ``structure`` are left out, so the years come in the nested form, a ``data`` object per
  fiscal year.
- ``insider-trading/search``: ``symbol``, ``page``, ``limit``; the documented example asks for
  page 0 with 100 rows, which this adapter asks for.

Checked on 2026-11-07 the same way (the pages ``developer/docs/stable/dcf`` and
``developer/docs/stable/dcf-levered``):

- ``discounted-cash-flow``: ``symbol``; FMP's DCF value a share beside the stock price.
- ``levered-discounted-cash-flow``: ``symbol``; the same on the levered free cash flow.

Checked live on 2026-11-07 (spec 2026-11-06 Tier 2, 15.3):

- ``earning-call-transcript-dates``: ``symbol``; the fiscal year, the quarter and the date of every
  call on file, newest first.

The filing routes, checked live on 2026-11-11 (spec 2026-11-11 filings access, 3):

- ``sec-filings-search/symbol``: ``symbol``, ``from`` and ``to`` (both required, else HTTP 400),
  ``page``, ``limit``. Rows newest first, each ``symbol``, ``cik``, ``filingDate`` and
  ``acceptedDate`` (``2026-10-28 00:00:00``), ``formType``, ``link`` (the filing's index page on
  sec.gov) and ``finalLink`` (the main document). The default limit is 100; ``limit=1000``
  answers up to 1,000 rows, so this adapter asks for page 0 of ``FILINGS_LIMIT`` (1,000) rows.
- ``financial-reports-dates``: ``symbol``; the filing reports on file, newest first, each
  ``symbol``, ``fiscalYear``, ``period`` (``FY``, ``Q1`` to ``Q4``), ``linkJson`` and
  ``linkXlsx``. An unknown symbol answers ``[]``.
- ``financial-reports-json``: ``symbol``, ``year`` (the fiscal year), ``period``; the 10-Q or the
  10-K as one JSON object, ``symbol``, ``period`` and ``year`` then one key a sheet, each sheet a
  list of rows, a row an object with one key, its label, whose value is the list of its cells.
  A period FMP does not hold, or an unknown symbol, answers HTTP 200 with
  ``{"Error Message": ...}``; a period that is not one of the five answers HTTP 400.

The company page's routes, called live on 2026-11-16 (spec 2026-11-16 company page, 10.1); each
answered HTTP 200 with one row or a list:

- ``ratios-ttm``, ``key-metrics-ttm``, ``financial-scores``, ``stock-price-change``,
  ``price-target-consensus``, ``grades-consensus``, ``shares-float``: ``symbol``.
- ``financial-growth``: ``symbol``, ``limit``. ``period`` is left out, so the rows are FMP's
  default, the fiscal years, newest first. The three, five and ten-year figures
  (``tenYRevenueGrowthPerShare``) are totals over the span, not yearly rates.
- ``dividends``: ``symbol``, ``limit``.

The Financials tab's routes, checked live on 2026-11-17 (spec 2026-11-17 financials tab, 5 and
8.1); each answered eleven rows for AAPL, a row a fiscal year, newest first:

- ``ratios``, ``key-metrics``: ``symbol``, ``period``, ``limit``. The fields are the trailing
  routes' without the ``TTM`` at the end (``grossProfitMargin``); a margin or a return is a
  fraction.

The tab also shows the pass-throughs' two segment routes, which the refresh fetches with the
company page's other calls.

The automatic refresh's calendar, checked on 2026-11-27 (spec 2026-11-27 automatic refresh, 10.1),
served on every plan:

- ``holidays-by-exchange``: ``exchange``, ``from``, ``to``. A row a day the exchange closes or
  closes early, each ``exchange``, ``date``, ``name``, ``isClosed`` (true on a day it is closed,
  null on an early close), ``adjOpenTime`` and ``adjCloseTime`` (``13:00`` on an early close, New
  York's clock).

The live prices' route, checked on 2026-11-27 (spec 2026-11-27 automatic refresh, 4.2), served on
Premium and Ultimate:

- ``batch-quote-short``: ``symbols`` (comma-separated); a row a symbol, each ``symbol``,
  ``price``, ``change`` and ``volume``.

The results check's list of filings, called live on 2026-12-01 in 15 calls (spec 2026-11-27
automatic refresh, 4.4 and 6), served on Premium and Ultimate:

- ``sec-filings-financials``: ``from`` and ``to`` (both required), ``page`` (from 0), ``limit``.
  The filings with financial statements, newest first, each ``symbol`` (in FMP's form,
  ``BRK-B``), ``formType``, ``acceptedDate`` (``YYYY-MM-DD HH:MM:SS``, New York's clock, from
  06:00 to 22:00), ``filingDate``, ``cik``, ``hasFinancials``, ``link`` and ``finalLink``. A page
  holds 100 rows with no ``limit`` and 1,000 at most (a ``limit`` of 5,000 answers 1,000), so this
  adapter asks for pages of ``FILINGS_FINANCIALS_LIMIT`` (1,000) rows. One quiet day held 63 rows,
  one day of the November season about 2,500.
"""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Literal

from fairband.plans import ULTIMATE, Plan
from fairband.vendors.http import VendorHttp, VendorResponse
from fairband.vendors.limiter import RateLimiter

BASE_URL = "https://financialmodelingprep.com/stable"

type StatementKind = Literal["income", "balance", "cashflow"]
type Period = Literal["annual", "quarter"]

QUARTER_ESTIMATE_LIMIT = 40
ANNUAL_ESTIMATE_LIMIT = 6
INSIDER_TRADES_LIMIT = 100  # the documented example's page size
FILINGS_LIMIT = 1000  # the filing list's page: one call answers up to 1,000 rows (2026-11-11)
FILINGS_FINANCIALS_LIMIT = 1000  # the results check's page: up to 1,000 rows (2026-12-01)

_STATEMENT_ROUTES: dict[StatementKind, str] = {
    "income": "income-statement",
    "balance": "balance-sheet-statement",
    "cashflow": "cash-flow-statement",
}

# The universe request (spec 6.1); the universe build applies the policy's own filters after it.
_SCREENER_PARAMS = {
    "exchange": "NYSE,NASDAQ,AMEX",
    "marketCapMoreThan": "2000000000",
    "isEtf": "false",
    "isFund": "false",
    "isActivelyTrading": "true",
    "limit": "10000",
}
# The parameter that adds a company's other share classes (spec 2026-12-02 share classes, 5.2).
_ALL_CLASSES = {"includeAllShareClasses": "true"}


def to_fmp_symbol(symbol: str) -> str:
    """The exchange form in FMP's form: a share-class dot becomes a dash (``BRK.B`` → ``BRK-B``)."""
    return symbol.replace(".", "-")


class Fmp:
    """The FMP stable routes the screen reads, the company page shows and the agent's
    pass-throughs fetch; every method returns the response as received. ``plan`` is the plan the
    key is on (``fairband.plans``), Ultimate where none is given: the adapter carries it for its
    callers, the fetch and the pass-throughs, which ask no route the plan does not serve; a
    method called all the same makes its call."""

    def __init__(self, http: VendorHttp, api_key: str, plan: Plan = ULTIMATE) -> None:
        self._http = http
        self._api_key = api_key
        self.plan = plan

    def close(self) -> None:
        """Close the HTTP client."""
        self._http.close()

    @property
    def limiter(self) -> RateLimiter:
        """The HTTP client's limiter, which paces every call this adapter makes."""
        return self._http.limiter

    def screener(self, all_classes: bool = False) -> VendorResponse:
        """The universe request; with ``all_classes``, the same request for every share class of
        a company (``includeAllShareClasses=true``)."""
        params = {**_SCREENER_PARAMS, **_ALL_CLASSES} if all_classes else _SCREENER_PARAMS
        return self._get("company-screener", params)

    def profile(self, symbol: str) -> VendorResponse:
        return self._get("profile", {"symbol": to_fmp_symbol(symbol)})

    def quote(self, symbols: Sequence[str]) -> VendorResponse:
        """``quote`` for one symbol, ``batch-quote`` for several."""
        if not symbols:
            raise ValueError("a quote needs at least one symbol")
        if len(symbols) == 1:
            return self._get("quote", {"symbol": to_fmp_symbol(symbols[0])})
        return self._get("batch-quote", {"symbols": ",".join(map(to_fmp_symbol, symbols))})

    def quote_short(self, symbols: Sequence[str]) -> VendorResponse:
        """``batch-quote-short``: each symbol's price, change and volume, and nothing else."""
        if not symbols:
            raise ValueError("a quote needs at least one symbol")
        return self._get("batch-quote-short", {"symbols": ",".join(map(to_fmp_symbol, symbols))})

    def statement(
        self, symbol: str, kind: StatementKind, period: Period, limit: int
    ) -> VendorResponse:
        params = {"symbol": to_fmp_symbol(symbol), "period": period, "limit": str(limit)}
        return self._get(_STATEMENT_ROUTES[kind], params)

    def balance_as_reported(self, symbol: str, limit: int) -> VendorResponse:
        params = {"symbol": to_fmp_symbol(symbol), "period": "annual", "limit": str(limit)}
        return self._get("balance-sheet-statement-as-reported", params)

    def estimates(self, symbol: str, period: Period, limit: int | None = None) -> VendorResponse:
        """The consensus rows; ``limit`` defaults to 40 for quarters and 6 for years."""
        if limit is None:
            limit = QUARTER_ESTIMATE_LIMIT if period == "quarter" else ANNUAL_ESTIMATE_LIMIT
        params = {"symbol": to_fmp_symbol(symbol), "period": period, "limit": str(limit)}
        return self._get("analyst-estimates", params)

    def earnings(self, symbol: str, limit: int) -> VendorResponse:
        params = {"symbol": to_fmp_symbol(symbol), "limit": str(limit)}
        return self._get("earnings", {**params, "includeReportTimes": "true"})

    def price_history(self, symbol: str, start: date) -> VendorResponse:
        params = {"symbol": to_fmp_symbol(symbol), "from": start.isoformat()}
        return self._get("historical-price-eod/full", params)

    def fx_history(self, pair: str, start: date) -> VendorResponse:
        """The daily closes of a forex pair (``USDSEK``) from ``start`` to the latest."""
        return self._get("historical-price-eod/light", {"symbol": pair, "from": start.isoformat()})

    def peers(self, symbol: str) -> VendorResponse:
        return self._get("stock-peers", {"symbol": to_fmp_symbol(symbol)})

    def splits(self, symbol: str) -> VendorResponse:
        return self._get("splits", {"symbol": to_fmp_symbol(symbol)})

    def ratios_ttm(self, symbol: str) -> VendorResponse:
        """The ratios over the trailing twelve months: margins, multiples, health, the dividend."""
        return self._get("ratios-ttm", {"symbol": to_fmp_symbol(symbol)})

    def key_metrics_ttm(self, symbol: str) -> VendorResponse:
        """The metrics over the trailing twelve months: enterprise value, returns, EV multiples."""
        return self._get("key-metrics-ttm", {"symbol": to_fmp_symbol(symbol)})

    def financial_growth(self, symbol: str, limit: int) -> VendorResponse:
        """The growth of the newest ``limit`` fiscal years, a row a year, newest first."""
        return self._get("financial-growth", {"symbol": to_fmp_symbol(symbol), "limit": str(limit)})

    def financial_scores(self, symbol: str) -> VendorResponse:
        """The Altman Z-score and the Piotroski score, with the figures behind them."""
        return self._get("financial-scores", {"symbol": to_fmp_symbol(symbol)})

    def price_change(self, symbol: str) -> VendorResponse:
        """The price's change in percent over spans from one day to ten years."""
        return self._get("stock-price-change", {"symbol": to_fmp_symbol(symbol)})

    def price_target(self, symbol: str) -> VendorResponse:
        """The analysts' price targets: the consensus, the median, the low and the high."""
        return self._get("price-target-consensus", {"symbol": to_fmp_symbol(symbol)})

    def grades(self, symbol: str) -> VendorResponse:
        """The analysts' ratings counted from strong buy to strong sell, and their consensus."""
        return self._get("grades-consensus", {"symbol": to_fmp_symbol(symbol)})

    def dividends(self, symbol: str, limit: int) -> VendorResponse:
        """The newest ``limit`` dividends, each with its amount, its dates and its frequency."""
        return self._get("dividends", {"symbol": to_fmp_symbol(symbol), "limit": str(limit)})

    def shares_float(self, symbol: str) -> VendorResponse:
        """The shares outstanding, the shares that float and the free float in percent."""
        return self._get("shares-float", {"symbol": to_fmp_symbol(symbol)})

    def ratios(self, symbol: str, limit: int) -> VendorResponse:
        """The ratios of the newest ``limit`` fiscal years: margins, multiples, health, per share,
        the dividend."""
        params = {"symbol": to_fmp_symbol(symbol), "period": "annual", "limit": str(limit)}
        return self._get("ratios", params)

    def key_metrics(self, symbol: str, limit: int) -> VendorResponse:
        """The metrics of the newest ``limit`` fiscal years: returns, EV multiples, yields,
        efficiency."""
        params = {"symbol": to_fmp_symbol(symbol), "period": "annual", "limit": str(limit)}
        return self._get("key-metrics", params)

    def transcript(self, symbol: str, year: int, quarter: int) -> VendorResponse:
        params = {"symbol": to_fmp_symbol(symbol), "year": str(year), "quarter": str(quarter)}
        return self._get("earning-call-transcript", params)

    def transcript_dates(self, symbol: str) -> VendorResponse:
        """The fiscal year, the quarter and the date of every earnings call on file."""
        return self._get("earning-call-transcript-dates", {"symbol": to_fmp_symbol(symbol)})

    def news(self, symbol: str, limit: int) -> VendorResponse:
        return self._get("news/stock", {"symbols": to_fmp_symbol(symbol), "limit": str(limit)})

    def segments_product(self, symbol: str) -> VendorResponse:
        return self._get("revenue-product-segmentation", {"symbol": to_fmp_symbol(symbol)})

    def segments_geographic(self, symbol: str) -> VendorResponse:
        return self._get("revenue-geographic-segmentation", {"symbol": to_fmp_symbol(symbol)})

    def insider_trades(self, symbol: str) -> VendorResponse:
        """The newest ``INSIDER_TRADES_LIMIT`` trades, the first page."""
        params = {"symbol": to_fmp_symbol(symbol), "page": "0", "limit": str(INSIDER_TRADES_LIMIT)}
        return self._get("insider-trading/search", params)

    def dcf(self, symbol: str) -> VendorResponse:
        """FMP's discounted cash flow value a share."""
        return self._get("discounted-cash-flow", {"symbol": to_fmp_symbol(symbol)})

    def dcf_levered(self, symbol: str) -> VendorResponse:
        """FMP's discounted cash flow value a share on the levered free cash flow."""
        return self._get("levered-discounted-cash-flow", {"symbol": to_fmp_symbol(symbol)})

    def filings(self, symbol: str, start: date, end: date) -> VendorResponse:
        """Every filing from ``start`` to ``end``, newest first: the first page, of
        ``FILINGS_LIMIT`` rows."""
        params = {
            "symbol": to_fmp_symbol(symbol),
            "from": start.isoformat(),
            "to": end.isoformat(),
            "page": "0",
            "limit": str(FILINGS_LIMIT),
        }
        return self._get("sec-filings-search/symbol", params)

    def filing_report_dates(self, symbol: str) -> VendorResponse:
        """The fiscal year and the period of every filing report on file, newest first."""
        return self._get("financial-reports-dates", {"symbol": to_fmp_symbol(symbol)})

    def filing_report(self, symbol: str, year: int, period: str) -> VendorResponse:
        """The filing report of the fiscal ``year`` and ``period`` (``FY``, ``Q1`` to ``Q4``)."""
        params = {"symbol": to_fmp_symbol(symbol), "year": str(year), "period": period}
        return self._get("financial-reports-json", params)

    def holidays(self, exchange: str, start: date, end: date) -> VendorResponse:
        """The days from ``start`` to ``end`` on which ``exchange`` is closed or closes early."""
        params = {"exchange": exchange, "from": start.isoformat(), "to": end.isoformat()}
        return self._get("holidays-by-exchange", params)

    def filings_with_financials(self, start: date, end: date, page: int) -> VendorResponse:
        """Page ``page`` of the filings with financial statements from ``start`` to ``end``,
        newest first, of ``FILINGS_FINANCIALS_LIMIT`` rows."""
        params = {
            "from": start.isoformat(),
            "to": end.isoformat(),
            "page": str(page),
            "limit": str(FILINGS_FINANCIALS_LIMIT),
        }
        return self._get("sec-filings-financials", params)

    def _get(self, route: str, params: Mapping[str, str]) -> VendorResponse:
        return self._http.get(route, {**params, "apikey": self._api_key})
