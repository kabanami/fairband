"""The FMP adapter's requests against ``httpx.MockTransport``; never the network."""

from collections.abc import Callable, Iterator
from datetime import date

import httpx
import pytest

from fairband.policy import load_policy
from fairband.vendors.fmp import BASE_URL, FILINGS_LIMIT, Fmp
from fairband.vendors.http import VendorHttp, VendorResponse

KEY = "test-fmp-key"  # not a real key


class Recorder:
    """Answers every request with an empty JSON list and keeps the requests."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.transport = httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return httpx.Response(200, json=[])

    @property
    def last(self) -> httpx.Request:
        return self.requests[-1]


@pytest.fixture
def recorder() -> Recorder:
    return Recorder()


@pytest.fixture
def fmp(recorder: Recorder) -> Iterator[Fmp]:
    policy = load_policy().refresh
    with VendorHttp(BASE_URL, [KEY], policy, transport=recorder.transport) as http:
        yield Fmp(http, KEY)


def _sent(request: httpx.Request) -> tuple[str, dict[str, str]]:
    assert request.url.host == "financialmodelingprep.com"
    assert request.url.scheme == "https"
    return request.url.path, dict(request.url.params)


def test_requests_carry_apikey_and_converted_symbol(fmp: Fmp, recorder: Recorder) -> None:
    response = fmp.statement("BRK.B", "income", "annual", 11)
    path, params = _sent(recorder.last)
    assert path == "/stable/income-statement"
    assert params == {"symbol": "BRK-B", "period": "annual", "limit": "11", "apikey": KEY}
    assert KEY not in response.url and response.url.endswith("&apikey=<key>")
    assert response.json == []


def test_quarter_estimates_use_limit_40(fmp: Fmp, recorder: Recorder) -> None:
    fmp.estimates("ACME", "quarter")
    path, params = _sent(recorder.last)
    assert path == "/stable/analyst-estimates"
    assert params == {"symbol": "ACME", "period": "quarter", "limit": "40", "apikey": KEY}
    fmp.estimates("ACME", "annual")
    assert _sent(recorder.last)[1]["limit"] == "6"


def _route(
    name: str, call: Callable[[Fmp], VendorResponse], route: str, params: dict[str, str]
) -> object:
    return pytest.param(call, route, params, id=name)


ROUTES = [
    _route(
        "screener",
        lambda f: f.screener(),
        "company-screener",
        {
            "exchange": "NYSE,NASDAQ,AMEX",
            "marketCapMoreThan": "2000000000",
            "isEtf": "false",
            "isFund": "false",
            "isActivelyTrading": "true",
            "limit": "10000",
        },
    ),
    # Every share class of a company (spec 2026-12-02 share classes, 5.2).
    _route(
        "screener-all-classes",
        lambda f: f.screener(all_classes=True),
        "company-screener",
        {
            "exchange": "NYSE,NASDAQ,AMEX",
            "marketCapMoreThan": "2000000000",
            "isEtf": "false",
            "isFund": "false",
            "isActivelyTrading": "true",
            "limit": "10000",
            "includeAllShareClasses": "true",
        },
    ),
    _route("profile", lambda f: f.profile("BRK.B"), "profile", {"symbol": "BRK-B"}),
    _route("peers", lambda f: f.peers("BRK.B"), "stock-peers", {"symbol": "BRK-B"}),
    _route("splits", lambda f: f.splits("BRK.B"), "splits", {"symbol": "BRK-B"}),
    _route("quote", lambda f: f.quote(["BRK.B"]), "quote", {"symbol": "BRK-B"}),
    _route(
        "batch-quote",
        lambda f: f.quote(["BRK.B", "ACME"]),
        "batch-quote",
        {"symbols": "BRK-B,ACME"},
    ),
    _route(
        "quote_short",
        lambda f: f.quote_short(["ACME", "BRK.B"]),
        "batch-quote-short",
        {"symbols": "ACME,BRK-B"},
    ),
    _route(
        "balance",
        lambda f: f.statement("ACME", "balance", "annual", 11),
        "balance-sheet-statement",
        {"symbol": "ACME", "period": "annual", "limit": "11"},
    ),
    _route(
        "cashflow",
        lambda f: f.statement("ACME", "cashflow", "quarter", 8),
        "cash-flow-statement",
        {"symbol": "ACME", "period": "quarter", "limit": "8"},
    ),
    _route(
        "income",
        lambda f: f.statement("ACME", "income", "quarter", 8),
        "income-statement",
        {"symbol": "ACME", "period": "quarter", "limit": "8"},
    ),
    _route(
        "as-reported",
        lambda f: f.balance_as_reported("BRK.B", 11),
        "balance-sheet-statement-as-reported",
        {"symbol": "BRK-B", "period": "annual", "limit": "11"},
    ),
    _route(
        "estimates",
        lambda f: f.estimates("ACME", "annual", 4),
        "analyst-estimates",
        {"symbol": "ACME", "period": "annual", "limit": "4"},
    ),
    _route(
        "earnings",
        lambda f: f.earnings("BRK.B", 12),
        "earnings",
        {"symbol": "BRK-B", "limit": "12", "includeReportTimes": "true"},
    ),
    _route(
        "price-history",
        lambda f: f.price_history("BRK.B", date(2021, 11, 1)),
        "historical-price-eod/full",
        {"symbol": "BRK-B", "from": "2021-11-01"},
    ),
    _route(
        "fx-history",
        lambda f: f.fx_history("USDTWD", date(2023, 11, 10)),
        "historical-price-eod/light",
        {"symbol": "USDTWD", "from": "2023-11-10"},
    ),
    _route(
        "transcript",
        lambda f: f.transcript("BRK.B", 2026, 3),
        "earning-call-transcript",
        {"symbol": "BRK-B", "year": "2026", "quarter": "3"},
    ),
    _route(
        "news", lambda f: f.news("BRK.B", 20), "news/stock", {"symbols": "BRK-B", "limit": "20"}
    ),
    _route(
        "segments-product",
        lambda f: f.segments_product("BRK.B"),
        "revenue-product-segmentation",
        {"symbol": "BRK-B"},
    ),
    _route(
        "segments-geographic",
        lambda f: f.segments_geographic("BRK.B"),
        "revenue-geographic-segmentation",
        {"symbol": "BRK-B"},
    ),
    _route(
        "insider-trades",
        lambda f: f.insider_trades("BRK.B"),
        "insider-trading/search",
        {"symbol": "BRK-B", "page": "0", "limit": "100"},
    ),
    _route(
        "transcript-dates",
        lambda f: f.transcript_dates("BRK.B"),
        "earning-call-transcript-dates",
        {"symbol": "BRK-B"},
    ),
    _route("dcf", lambda f: f.dcf("BRK.B"), "discounted-cash-flow", {"symbol": "BRK-B"}),
    _route(
        "dcf-levered",
        lambda f: f.dcf_levered("BRK.B"),
        "levered-discounted-cash-flow",
        {"symbol": "BRK-B"},
    ),
    _route("ratios-ttm", lambda f: f.ratios_ttm("BRK.B"), "ratios-ttm", {"symbol": "BRK-B"}),
    _route(
        "key-metrics-ttm",
        lambda f: f.key_metrics_ttm("BRK.B"),
        "key-metrics-ttm",
        {"symbol": "BRK-B"},
    ),
    _route(
        "financial-growth",
        lambda f: f.financial_growth("BRK.B", 1),
        "financial-growth",
        {"symbol": "BRK-B", "limit": "1"},
    ),
    _route(
        "financial-scores",
        lambda f: f.financial_scores("BRK.B"),
        "financial-scores",
        {"symbol": "BRK-B"},
    ),
    _route(
        "price-change",
        lambda f: f.price_change("BRK.B"),
        "stock-price-change",
        {"symbol": "BRK-B"},
    ),
    _route(
        "price-target",
        lambda f: f.price_target("BRK.B"),
        "price-target-consensus",
        {"symbol": "BRK-B"},
    ),
    _route("grades", lambda f: f.grades("BRK.B"), "grades-consensus", {"symbol": "BRK-B"}),
    _route(
        "dividends",
        lambda f: f.dividends("BRK.B", 4),
        "dividends",
        {"symbol": "BRK-B", "limit": "4"},
    ),
    _route("shares-float", lambda f: f.shares_float("BRK.B"), "shares-float", {"symbol": "BRK-B"}),
    _route(
        "holidays",
        lambda f: f.holidays("NASDAQ", date(2026, 11, 27), date(2026, 12, 11)),
        "holidays-by-exchange",
        {"exchange": "NASDAQ", "from": "2026-11-27", "to": "2026-12-11"},
    ),
]


@pytest.mark.parametrize(("call", "route", "params"), ROUTES)
def test_routes_and_params(
    fmp: Fmp,
    recorder: Recorder,
    call: Callable[[Fmp], VendorResponse],
    route: str,
    params: dict[str, str],
) -> None:
    call(fmp)
    assert _sent(recorder.last) == (f"/stable/{route}", {**params, "apikey": KEY})


def test_the_ratios_and_the_key_metrics_by_fiscal_year(fmp: Fmp, recorder: Recorder) -> None:
    """Spec 2026-11-17 8.1: the Financials tab's two routes, by fiscal year, each with exactly the
    symbol, the period and the limit beside the key."""
    by_year = {"symbol": "BRK-B", "period": "annual", "limit": "11", "apikey": KEY}
    fmp.ratios("BRK.B", 11)
    assert _sent(recorder.last) == ("/stable/ratios", by_year)
    fmp.key_metrics("BRK.B", 11)
    assert _sent(recorder.last) == ("/stable/key-metrics", by_year)


def test_the_filing_routes(fmp: Fmp, recorder: Recorder) -> None:
    """Spec 2026-11-11, 3: the three routes and their parameters, the key apart."""
    assert FILINGS_LIMIT == 1000
    fmp.filings("BRK.B", date(2025, 11, 11), date(2026, 11, 11))
    path, params = _sent(recorder.last)
    assert params.pop("apikey") == KEY
    assert (path, params) == (
        "/stable/sec-filings-search/symbol",
        {"symbol": "BRK-B", "from": "2025-11-11", "to": "2026-11-11", "page": "0", "limit": "1000"},
    )
    fmp.filing_report_dates("ACME")
    path, params = _sent(recorder.last)
    assert params.pop("apikey") == KEY
    assert (path, params) == ("/stable/financial-reports-dates", {"symbol": "ACME"})
    fmp.filing_report("ACME", 2027, "Q1")
    path, params = _sent(recorder.last)
    assert params.pop("apikey") == KEY
    assert (path, params) == (
        "/stable/financial-reports-json",
        {"symbol": "ACME", "year": "2027", "period": "Q1"},
    )


def test_filings_with_financials_asks_one_page_of_a_thousand(fmp: Fmp, recorder: Recorder) -> None:
    """Spec 2026-11-27 automatic refresh, 4.4: the results check's list of filings, one call a
    page, with exactly the dates, the page and a limit of 1,000 beside the key."""
    fmp.filings_with_financials(date(2026, 11, 30), date(2026, 12, 1), 2)
    assert len(recorder.requests) == 1
    assert _sent(recorder.last) == (
        "/stable/sec-filings-financials",
        {"from": "2026-11-30", "to": "2026-12-01", "page": "2", "limit": "1000", "apikey": KEY},
    )


def test_quote_needs_a_symbol(fmp: Fmp, recorder: Recorder) -> None:
    with pytest.raises(ValueError, match="at least one symbol"):
        fmp.quote([])
    assert recorder.requests == []


def test_the_short_quote_needs_a_symbol(fmp: Fmp, recorder: Recorder) -> None:
    with pytest.raises(ValueError, match="at least one symbol"):
        fmp.quote_short([])
    assert recorder.requests == []
