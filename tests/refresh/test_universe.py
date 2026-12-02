"""``build_universe`` against the fixture router (never the network) and a migrated temporary
database: which screener rows are admitted, recorded as excluded or skipped, and the reuse; then
the share classes of the two screener answers (spec 2026-12-02 share classes, 5.2 to 5.5), built
alone and by full refreshes."""

import json
import logging
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from fixture_classes import SHARE_CLASS, WIDER, answer, serve_classes, serve_ticker
from fixture_universe import ADMITTED, SCREENER
from refresh_env import Env
from vendor_double import FMP_KEY, Clients, Clock, Router

from fairband.policy import Policy
from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.refresh.universe import UniverseResult, build_universe
from fairband.store.companies import CompanyRow, latest_companies
from fairband.store.ledger import OWNER
from fairband.store.moat import moat_row, set_moat
from fairband.store.refreshes import create_refresh, finish_refresh
from fairband.store.research import add_note, notes_for
from fairband.store.tickers import linked_tickers, main_ticker
from fairband.store.vendor import latest_response
from fairband.vendors.http import VendorError

B = 1_000_000_000


def build(
    conn: sqlite3.Connection, clients: Clients, policy: Policy, clock: Clock
) -> UniverseResult:
    """The universe of a new full refresh, which is then closed so the next one may start."""
    refresh_id = create_refresh(
        conn, "full", None, policy.version, "m", clock(), EMPTY_SETTINGS_HASH
    )
    result = build_universe(conn, clients.fmp, policy, refresh_id, clock(), clients.secrets)
    finish_refresh(conn, refresh_id, "done", clock())
    return result


def stored(conn: sqlite3.Connection) -> dict[str, CompanyRow]:
    """The latest universe's rows, the excluded ones among them, by symbol."""
    return {c.symbol: c for c in latest_companies(conn, eligible_only=False)}


def listing(symbol: str, market_cap: float = 5 * B, **fields: Any) -> dict[str, Any]:
    """A screener row for an admissible NYSE common stock, with ``fields`` changed."""
    return {
        "symbol": symbol,
        "companyName": f"{symbol} Inc",
        "marketCap": market_cap,
        "sector": "Industrials",
        "industry": "Conglomerates",
        "exchangeShortName": "NYSE",
        "country": "US",
        "isEtf": False,
        "isFund": False,
        "isActivelyTrading": True,
        **fields,
    }


def serve(router: Router, *rows: dict[str, Any]) -> None:
    router.bodies["screener"] = json.dumps(list(rows)).encode()


def screener_responses(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM vendor_responses WHERE endpoint = 'screener' ORDER BY id"
    ).fetchall()


def test_admits_and_excludes_each_fixture_case(
    conn: sqlite3.Connection, clients: Clients, policy: Policy, clock: Clock
) -> None:
    result = build(conn, clients, policy, clock)
    # One common stock on each exchange, the BRK-B share class in the exchange form, the ADR.
    assert result.admitted == ("ACME", "BOLT", "BRK.B", "CAPE", "ADRX")
    # The OTC listing, the listing below the floor, the ETF and the second ACME are skipped. The
    # SPAC's units (NEWC.U) meet the industry rule before the symbol rule, and the preferred's name
    # ("Acme Corp 5% Preferred Series A") and, under policy v20, the warrants' ("Bolt Industries
    # Warrants") meet the name rule before it.
    assert result.excluded == {
        "industry": 3,
        "name pattern": 2,
        "symbol pattern": 0,
        "manual exclusion": 0,
        "share class": 0,
        "skipped": 4,
    }
    rows = stored(conn)
    assert {symbol: (row.eligible, row.exclusion_reason) for symbol, row in rows.items()} == {
        "ACME": (True, None),
        "ACME-PA": (False, "name pattern"),
        "ADRX": (True, None),
        "BOLT": (True, None),
        "BOLT-WS": (False, "name pattern"),
        "BRK.B": (True, None),
        "CAPE": (True, None),
        "FIRB": (False, "industry: Banks - Regional"),
        "NEWC.U": (False, "industry: Shell Companies"),
        "OFFR": (False, "industry: REIT - Office"),
    }
    assert rows["ACME"] == CompanyRow(
        symbol="ACME",
        refresh_id=result.refresh_id,
        name="Acme Corp",
        exchange="NASDAQ",
        sector="Industrials",
        industry="Specialty Industrial Machinery",
        country="US",
        currency=None,
        is_adr=False,
        cap_band="Mid",
        market_cap=Decimal(5 * B),
        eligible=True,
        exclusion_reason=None,
        observed_at=clock.now,
    )
    # The screener's isAdr is ignored: the profile decides it (Task 18), as the statements decide
    # the currency.
    adr = rows["ADRX"]
    assert (adr.is_adr, adr.currency, adr.country) == (False, None, "GB")
    assert rows["FIRB"].cap_band is None and rows["FIRB"].market_cap == Decimal(4 * B)


def test_cap_bands(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    serve(
        router,
        listing("BELOW", 2 * B - 1),
        listing("FLOOR", 2 * B),
        listing("MID", 10 * B - 1),
        listing("LARGE", 10 * B),
        listing("HIGH", 200 * B - 1),
        listing("MEGA", 200 * B),
    )
    result = build(conn, clients, policy, clock)
    assert result.admitted == ("FLOOR", "MID", "LARGE", "HIGH", "MEGA")
    assert result.excluded["skipped"] == 1
    assert {symbol: row.cap_band for symbol, row in stored(conn).items()} == {
        "FLOOR": "Mid",
        "MID": "Mid",
        "LARGE": "Large",
        "HIGH": "Large",
        "MEGA": "Mega",
    }


def test_duplicate_symbol_kept_once(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    result = build(conn, clients, policy, clock)
    assert result.admitted.count("ACME") == 1
    acme = stored(conn)["ACME"]  # the first row: on NASDAQ at $5 bn, not on NYSE at $6 bn
    assert (acme.exchange, acme.market_cap) == ("NASDAQ", Decimal(5 * B))
    # A first row that is skipped leaves the symbol to the next row that is recorded.
    serve(router, listing("DUPE", exchangeShortName="OTC"), listing("DUPE"), listing("DUPE"))
    clock.now += timedelta(hours=policy.refresh.reuse_hours)  # past the reuse window
    result = build(conn, clients, policy, clock)
    assert result.admitted == ("DUPE",) and result.excluded["skipped"] == 2
    assert stored(conn)["DUPE"].exchange == "NYSE"


def test_screener_reused_within_24h(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    first = build(conn, clients, policy, clock)
    observed = clock.now
    clock.now += timedelta(hours=23)
    second = build(conn, clients, policy, clock)
    assert router.calls["screener"] == 1
    assert second.refresh_id != first.refresh_id
    assert (second.admitted, second.excluded) == (first.admitted, first.excluded)
    rows = stored(conn)  # the second refresh's rows, observed when the reused response was
    assert {row.refresh_id for row in rows.values()} == {second.refresh_id}
    assert {row.observed_at for row in rows.values()} == {observed}
    clock.now += timedelta(hours=2)
    build(conn, clients, policy, clock)
    assert router.calls["screener"] == 2
    assert router.requested["screener"]["exchange"] == "NYSE,NASDAQ,AMEX"
    # Each refresh stores the default answer and the wider one, each under its own params.
    calls = [(r["provider"], r["params"], r["symbol"]) for r in screener_responses(conn)]
    wide = '{"includeAllShareClasses": "true"}'
    assert calls == [("fmp", "{}", None), ("fmp", wide, None)] * 2


def test_stored_screener_response_is_scrubbed(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    serve(router, listing("ACME", companyName=f"Acme {FMP_KEY}"))
    build(conn, clients, policy, clock)
    responses = screener_responses(conn)  # the default answer and the wider one
    assert len(responses) == 2
    for response in responses:
        assert FMP_KEY not in response["payload"] and "<key>" in response["payload"]
    # The rows come from the scrubbed text, called afresh or reused.
    assert stored(conn)["ACME"].name == "Acme <key>"
    clock.now += timedelta(hours=1)
    build(conn, clients, policy, clock)
    assert router.calls["screener"] == 1 and stored(conn)["ACME"].name == "Acme <key>"


@pytest.mark.parametrize(
    "industry",
    [
        "Banks",
        "banks - regional",
        "BANKS - DIVERSIFIED",
        "REIT - Data Center",
        "Insurance - Title",
        "Banks\u2014Regional",  # an em dash
        "REIT \u2013 Office",  # an en dash
        "Insurance Brokers",  # no dash
        "Reit office",
        "REIT  -  Office",
        "Shell Companies",  # SPACs (design.md 2)
    ],
)
def test_industry_excluded_whatever_its_case_and_dashes(
    conn: sqlite3.Connection,
    clients: Clients,
    router: Router,
    policy: Policy,
    clock: Clock,
    industry: str,
) -> None:
    serve(router, listing("ACME", industry=industry))
    result = build(conn, clients, policy, clock)
    assert result.admitted == () and result.excluded["industry"] == 1
    assert stored(conn)["ACME"].exclusion_reason == f"industry: {industry}"


@pytest.mark.parametrize(
    "industry",
    ["Real Estate Services", "Financial - Data & Stock Exchanges", "Banking Software", None],
)
def test_industry_outside_the_list_is_admitted(
    conn: sqlite3.Connection,
    clients: Clients,
    router: Router,
    policy: Policy,
    clock: Clock,
    industry: str | None,
) -> None:
    serve(router, listing("ACME", industry=industry))
    assert build(conn, clients, policy, clock).admitted == ("ACME",)


def test_name_pattern_excludes_notes_and_preferreds(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    abxl = "Abacus Global Management, Inc. - 8.875% Fixed Rate Senior Notes due 2028"
    serve(router, listing("ABXL", 3 * B, companyName=abxl), listing("ACME", 3 * B))
    result = build(conn, clients, policy, clock)
    assert result.admitted == ("ACME",)
    assert result.excluded["name pattern"] == 1
    abxl_row = stored(conn)["ABXL"]
    assert (abxl_row.eligible, abxl_row.exclusion_reason) == (False, "name pattern")


@pytest.mark.parametrize(
    ("name", "excluded"),
    [
        ("5.00% Preferred Stock", True),
        ("Acme Holdings 6.25% Series B", True),  # the percent pattern alone
        ("Preference Shares", True),
        ("Senior Notes", True),
        ("due 2029", True),
        # admitted by the first run: a space before the percent sign and a rate that ends the name
        ("Acme Capital 5.25 % Debentures", True),
        ("Acme Holdings Series B 5.625%", True),
        ("Junior Subordinated Debentures", True),  # the debenture pattern alone
        ("Acme Holdings 5.25 % Series C", True),  # the percent pattern alone
        # a warrant whose symbol carries no suffix (policy v20; spec 2026-12-02 share classes 5.2),
        # and a name that only starts with the word
        ("Acme Corp Warrants", True),
        ("Acme Corp Warrant", True),
        ("Warrantee Group Inc", False),
        # No name pattern covers units, rights or depositary shares: the symbol rule covers the
        # first two, a partnership's name can carry "Limited Partnership Units", and an ADR's name
        # can carry "American Depositary Shares".
        ("Unit Corporation", False),
        ("Brookfield Infrastructure Partners L.P. Limited Partnership Units", False),
        ("Rights Holdings Inc.", False),
        ("Taiwan Semiconductor American Depositary Shares", False),
    ],
)
def test_each_name_pattern_ignoring_case(
    conn: sqlite3.Connection,
    clients: Clients,
    router: Router,
    policy: Policy,
    clock: Clock,
    name: str,
    excluded: bool,
) -> None:
    serve(router, listing("ACME", companyName=name))
    result = build(conn, clients, policy, clock)
    assert result.admitted == (() if excluded else ("ACME",))
    assert result.excluded["name pattern"] == int(excluded)
    assert stored(conn)["ACME"].exclusion_reason == ("name pattern" if excluded else None)


def test_symbol_pattern_excludes_units_whose_name_matches_no_name_pattern(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    """The fixture's warrants meet the name rule first under policy v20, so this listing alone
    reaches the symbol rule: units whose name says nothing, given back in the dot form."""
    serve(router, listing("BOLT-U", companyName="Bolt Industries"), listing("ACME"))
    result = build(conn, clients, policy, clock)
    assert result.admitted == ("ACME",)
    assert result.excluded["symbol pattern"] == 1 and result.excluded["name pattern"] == 0
    units = stored(conn)["BOLT.U"]
    assert (units.eligible, units.exclusion_reason) == (False, "symbol pattern")


def test_exchange_compared_case_insensitively(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    serve(
        router,
        listing("NASD", exchangeShortName="Nasdaq"),
        listing("LOWER", exchangeShortName="nyse"),
        listing("ARCA", exchangeShortName="NYSE Arca"),
        listing("NONE", exchangeShortName=None),
    )
    result = build(conn, clients, policy, clock)
    assert result.admitted == ("NASD", "LOWER") and result.excluded["skipped"] == 2
    assert stored(conn)["NASD"].exchange == "Nasdaq"


def test_funds_and_inactive_listings_are_skipped(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    serve(
        router,
        listing("FUND", isFund=True),
        listing("GONE", isActivelyTrading=False),
        listing("NOCAP", marketCap=None),
        listing("ACME"),
    )
    result = build(conn, clients, policy, clock)
    assert result.admitted == ("ACME",) and result.excluded["skipped"] == 3
    assert set(stored(conn)) == {"ACME"}


def test_manual_exclusion(
    conn: sqlite3.Connection, clients: Clients, policy: Policy, clock: Clock
) -> None:
    excluding = replace(policy, universe=replace(policy.universe, manual_exclusions=("BOLT",)))
    result = build(conn, clients, excluding, clock)
    assert "BOLT" not in result.admitted and result.excluded["manual exclusion"] == 1
    assert stored(conn)["BOLT"].exclusion_reason == "manual exclusion"


@pytest.mark.parametrize(
    "industry",
    [
        "Asset Management",
        "Financial - Capital Markets",
        "Financial - Credit Services",
        "Financial - Mortgages",
        "Financial - Conglomerates",
        "Investment - Banking & Investment Services",
    ],
)
def test_the_six_financial_industries_are_excluded(
    conn: sqlite3.Connection,
    clients: Clients,
    router: Router,
    policy: Policy,
    clock: Clock,
    industry: str,
) -> None:
    serve(router, listing("ACME", industry=industry))
    result = build(conn, clients, policy, clock)
    assert result.admitted == () and result.excluded["industry"] == 1
    assert stored(conn)["ACME"].exclusion_reason == f"industry: {industry}"


def test_data_and_stock_exchanges_stay_admitted(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    serve(router, listing("SPGI", industry="Financial - Data & Stock Exchanges"))
    result = build(conn, clients, policy, clock)
    assert result.admitted == ("SPGI",) and result.excluded["industry"] == 0
    assert stored(conn)["SPGI"].eligible


def test_the_admission_list_admits_a_symbol_from_an_excluded_industry(
    conn: sqlite3.Connection,
    clients: Clients,
    router: Router,
    policy: Policy,
    clock: Clock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    assert "V" in policy.universe.manual_admissions
    serve(
        router,
        listing("V", industry="Financial - Credit Services"),
        listing("COF", industry="Financial - Credit Services"),
    )
    caplog.set_level(logging.INFO, logger="fairband.refresh")
    result = build(conn, clients, policy, clock)
    assert result.admitted == ("V",) and result.excluded["industry"] == 1
    v = stored(conn)["V"]
    assert (v.eligible, v.exclusion_reason, v.cap_band) == (True, None, "Mid")
    assert stored(conn)["COF"].exclusion_reason == "industry: Financial - Credit Services"
    assert "manual admission: V" in caplog.messages


def test_the_admission_list_matches_the_exchange_form_exactly(
    conn: sqlite3.Connection,
    clients: Clients,
    router: Router,
    policy: Policy,
    clock: Clock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    admitting = replace(policy, universe=replace(policy.universe, manual_admissions=("V", "BRK.B")))
    serve(
        router,
        listing("v", industry="Financial - Credit Services"),
        listing("V.X", industry="Financial - Credit Services"),
        # FMP's dash form, which the screener rows give back in the exchange form
        listing("BRK-B", industry="Insurance - Diversified"),
    )
    caplog.set_level(logging.INFO, logger="fairband.refresh")
    result = build(conn, clients, admitting, clock)
    assert result.admitted == ("BRK.B",) and result.excluded["industry"] == 2
    rows = stored(conn)
    assert rows["v"].exclusion_reason == "industry: Financial - Credit Services"
    assert rows["V.X"].exclusion_reason == "industry: Financial - Credit Services"
    assert [m for m in caplog.messages if "manual admission" in m] == ["manual admission: BRK.B"]


def test_a_symbol_on_both_lists_is_excluded(
    conn: sqlite3.Connection,
    clients: Clients,
    router: Router,
    policy: Policy,
    clock: Clock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    both = replace(policy, universe=replace(policy.universe, manual_exclusions=("V",)))
    assert "V" in both.universe.manual_admissions
    serve(router, listing("V", industry="Financial - Credit Services"))
    caplog.set_level(logging.INFO, logger="fairband.refresh")
    result = build(conn, clients, both, clock)
    assert result.admitted == () and result.excluded["manual exclusion"] == 1
    assert stored(conn)["V"].exclusion_reason == "manual exclusion"
    assert not any("manual admission" in m for m in caplog.messages)  # none admitted by the list


def test_screener_failure_propagates(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    router.fail.add("screener")
    router.fail_status = 403
    with pytest.raises(VendorError):
        build(conn, clients, policy, clock)
    [response] = screener_responses(conn)
    assert response["http_status"] == 403 and response["error"] and response["payload"] is None
    assert stored(conn) == {}


@pytest.mark.parametrize(
    "body", [b"[]", b'{"Error Message": "Limit Reach"}', b'[{"companyName": "no symbol"}]']
)
def test_unusable_screener_payload(
    conn: sqlite3.Connection,
    clients: Clients,
    router: Router,
    policy: Policy,
    clock: Clock,
    body: bytes,
) -> None:
    router.bodies["screener"] = body
    with pytest.raises(ValueError, match="screener returned no rows"):
        build(conn, clients, policy, clock)
    [response] = screener_responses(conn)
    assert response["error"].startswith("unusable payload")
    assert latest_response(conn, "fmp", "screener", None, {}) is None  # never reused
    assert stored(conn) == {}


def test_refuses_to_run_inside_a_transaction(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    refresh_id = create_refresh(
        conn, "full", None, policy.version, "m", clock(), EMPTY_SETTINGS_HASH
    )
    conn.execute("BEGIN")
    with pytest.raises(ValueError, match="transaction"):
        build_universe(conn, clients.fmp, policy, refresh_id, clock(), clients.secrets)
    conn.rollback()
    assert router.calls["screener"] == 0


def test_the_wider_answer_is_asked_and_stored_under_its_own_params(
    conn: sqlite3.Connection, clients: Clients, router: Router, policy: Policy, clock: Clock
) -> None:
    """Spec 2026-12-02 share classes, 5.2: the second call sends ``includeAllShareClasses=true``
    and is stored under the endpoint ``screener`` with that one param, the default call keeping
    ``{}``; each is reused within 24 hours under its own params."""
    build(conn, clients, policy, clock)
    assert router.calls["screener"] == router.calls["screener-wide"] == 1
    assert router.requested["screener-wide"]["includeAllShareClasses"] == "true"
    assert "includeAllShareClasses" not in router.requested["screener"]
    wide = latest_response(conn, "fmp", "screener", None, {"includeAllShareClasses": "true"})
    assert wide is not None and latest_response(conn, "fmp", "screener", None, {}) is not None
    clock.now += timedelta(hours=1)
    build(conn, clients, policy, clock)
    assert router.calls["screener"] == router.calls["screener-wide"] == 1


@pytest.mark.parametrize("body", [None, b"[]", b'{"Error Message": "Limit Reach"}'])
def test_a_wider_answer_that_fails_or_holds_no_rows_records_nothing(
    conn: sqlite3.Connection,
    clients: Clients,
    router: Router,
    policy: Policy,
    clock: Clock,
    body: bytes | None,
) -> None:
    """Review Focus 2: the wider answer fails (HTTP 500) or gives no rows. The default answer is
    stored and reusable; the wider one is stored with its error, never reused, and the build
    raises before any company call and any row: neither ``companies`` nor ``tickers`` gains one."""
    if body is None:
        router.fail.add("screener-wide")
        expected: type[Exception] = VendorError
    else:
        router.bodies["screener-wide"] = body
        expected = ValueError
    with pytest.raises(expected):
        build(conn, clients, policy, clock)
    default, wide = screener_responses(conn)
    assert (default["params"], default["error"]) == ("{}", None)
    assert wide["params"] == '{"includeAllShareClasses": "true"}' and wide["error"]
    assert (
        latest_response(conn, "fmp", "screener", None, {"includeAllShareClasses": "true"}) is None
    )
    assert set(router.symbol_calls) == {""}
    assert stored(conn) == {}
    assert conn.execute("SELECT COUNT(*) FROM tickers").fetchone()[0] == 0


# --- share classes (spec 2026-12-02 share classes, 5.2 to 5.5) ------------------------------


def build_on(env: Env) -> UniverseResult:
    """``build_universe`` on the env's connection, client, policy and clock, under a new full
    refresh closed after it."""
    with closing(env.connect()) as conn:
        return build(conn, env.clients, env.policy, env.clock)


def rows_of(env: Env) -> dict[str, CompanyRow]:
    """The latest universe's rows, the excluded ones among them, by symbol."""
    with closing(env.connect()) as conn:
        return stored(conn)


def endpoints_of(env: Env, symbol: str) -> set[str]:
    """The endpoints of the answers stored for ``symbol``."""
    with closing(env.connect()) as conn:
        rows = conn.execute("SELECT endpoint FROM vendor_responses WHERE symbol = ?", (symbol,))
        return {str(row["endpoint"]) for row in rows}


def tickers_of(env: Env) -> list[tuple[Any, ...]]:
    with closing(env.connect()) as conn:
        return [tuple(row) for row in conn.execute("SELECT * FROM tickers ORDER BY symbol")]


def next_refresh(env: Env, default: list[dict[str, Any]], wide: list[dict[str, Any]]) -> None:
    """Move the clock past the reuse window and serve the next full refresh these answers."""
    env.clock.now += timedelta(hours=env.policy.refresh.reuse_hours + 1)
    env.router.bodies["screener"] = answer(default)
    env.router.bodies["screener-wide"] = answer(wide)


def excluding(env: Env, *symbols: str) -> None:
    """Set the env's manual exclusion list to ``symbols``."""
    universe = replace(env.policy.universe, manual_exclusions=symbols)
    env.policy = replace(env.policy, universe=universe)


def test_the_universe_links_the_equal_class_alone(env: Env, router: Router) -> None:
    serve_classes(router)
    result = build_on(env)
    assert set(result.mains) == set(ADMITTED)
    assert sorted(result.admitted) == ["ACME", "ACME.B", "AXLE", "KRON", "MILD", "NEWT"]
    assert result.admitted.index("ACME") < result.admitted.index("ACME.B")
    assert result.excluded["share class"] == 5
    # The warrants and the preferred of the wider answer are neither recorded nor counted.
    assert result.excluded["name pattern"] == 0
    rows = rows_of(env)
    assert rows["ACME.B"].eligible and rows["ACME.B"].cap_band == "Mid"
    for symbol in SHARE_CLASS:
        assert (rows[symbol].eligible, rows[symbol].exclusion_reason) == (False, "share class")
        assert rows[symbol].cap_band is None
    assert "ACMEW" not in rows and "ACME-PA" not in rows
    with closing(env.connect()) as conn:
        assert linked_tickers(conn, "ACME") == ["ACME.B"]
        assert main_ticker(conn, "ACME.B") == "ACME"
        assert {symbol: main_ticker(conn, symbol) for symbol in ADMITTED} == {
            symbol: symbol for symbol in ADMITTED
        }
        assert linked_tickers(conn, "MILD") == [] and main_ticker(conn, "MILD.B") == "MILD"
        assert main_ticker(conn, "LONE.B") == "LONE.B"  # a company of its own, not ruled


def test_the_classes_stage_asks_about_two_calls_a_candidate(env: Env, router: Router) -> None:
    """The calls of ``build_universe`` for the fixture: the two screener answers, then the
    profile of each of the eleven tickers whose company must be known and is not on file, then
    the annual income statement of each ticker of the five companies that hold two; the profile
    stored a moment before is reused. LONE.B's company holds one ticker: its profile alone."""
    serve_classes(router)
    build_on(env)
    classes = {"ACME", "ACME-B", "AXLE", "AXLE-A", "KRON", "KRONZ", "MILD", "MILD-B"}
    assert router.symbol_calls == Counter(
        {"": 2, "LONE-B": 1, **dict.fromkeys({*classes, "NEWT", "NEWT-A"}, 2)}
    )
    assert router.calls == Counter(
        {"screener": 1, "screener-wide": 1, "profile": 11, "income-annual": 10}
    )


def test_a_candidate_that_fails_is_fetched_no_further(env: Env, router: Router) -> None:
    serve_classes(router)
    env.refresh().run("full")
    assert env.last().status == "done"
    assert endpoints_of(env, "MILD.B") == {"profile", "income-annual"}
    assert endpoints_of(env, "LONE.B") == {"profile"}
    assert endpoints_of(env, "ACME.B") == endpoints_of(env, "ACME")  # the same 29 calls
    assert len(endpoints_of(env, "ACME.B")) == 29
    # The fetch reuses the classes stage's answers: one profile call a ticker.
    assert router.calls["profile"] == 11


def test_a_change_of_ticker_keeps_the_company_s_records(env: Env, router: Router) -> None:
    """The first answers hold ACME; a note and a judged moat class are written under it. The
    second hold ACMX with ACME's CIK and no ACME: ACMX joins ACME's company and becomes its main
    ticker, so the records read under it."""
    serve_classes(router)
    env.refresh().run("full")
    with closing(env.connect()) as conn:
        add_note(conn, "ACME", "a note on Acme", OWNER, env.clock())
        set_moat(conn, "ACME", "Wide", OWNER, None, None, env.clock())
    renamed = [{**row, "symbol": "ACMX"} if row["symbol"] == "ACME" else row for row in SCREENER]
    serve_ticker(router, "ACMX", "ACME", 0.50, 100.0)
    next_refresh(env, renamed, [*renamed, *WIDER])
    env.refresh().run("full")
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        assert main_ticker(conn, "ACME") == "ACMX"
        assert [note.text for note in notes_for(conn, "ACMX")] == ["a note on Acme"]
        moat = moat_row(conn, "ACMX")
        assert moat is not None and (moat.moat, moat.source) == ("Wide", "owner")
        assert linked_tickers(conn, "ACMX") == ["ACME.B"]
    rows = rows_of(env)
    assert rows["ACMX"].eligible and "ACME" not in rows


def test_fmp_changing_its_default_class_back_keeps_the_main_ticker(
    env: Env, router: Router
) -> None:
    """The second default answer holds ACME.B and not ACME; the wider one holds both. ACME, the
    main ticker on file, stays main from the wider answer, and both are admitted."""
    serve_classes(router)
    env.refresh().run("full")
    swapped = [WIDER[0] if row["symbol"] == "ACME" else row for row in SCREENER]
    next_refresh(env, swapped, [*SCREENER, *WIDER])
    env.refresh().run("full")
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        assert main_ticker(conn, "ACME.B") == "ACME"
        assert linked_tickers(conn, "ACME") == ["ACME.B"]
        admitted = {row.symbol for row in latest_companies(conn)}
    assert {"ACME", "ACME.B"} <= admitted


def test_the_user_s_exclusion_of_the_main_ticker_passes_the_company_on(
    env: Env, router: Router
) -> None:
    """Spec 5.12: with ACME on the exclusion list, ACME is recorded ``manual exclusion`` and the
    company stays through ACME.B, its main ticker. With the list empty again at the next refresh,
    ACME.B stays main and ACME links to it."""
    serve_classes(router)
    excluding(env, "ACME")
    env.refresh().run("full")
    rows = rows_of(env)
    assert (rows["ACME"].eligible, rows["ACME"].exclusion_reason) == (False, "manual exclusion")
    assert rows["ACME.B"].eligible
    with closing(env.connect()) as conn:
        assert main_ticker(conn, "ACME") == "ACME.B" and linked_tickers(conn, "ACME") == []
    excluding(env)
    next_refresh(env, SCREENER, [*SCREENER, *WIDER])
    env.refresh().run("full")
    with closing(env.connect()) as conn:
        assert main_ticker(conn, "ACME") == "ACME.B"
        assert linked_tickers(conn, "ACME.B") == ["ACME"]
    assert rows_of(env)["ACME"].eligible


@pytest.mark.parametrize("body", [None, b"[]"], ids=["500", "empty"])
def test_a_failed_wider_answer_leaves_the_last_universe(
    env: Env, router: Router, body: bytes | None
) -> None:
    """Review Focus 2: at the second refresh the wider call answers HTTP 500, or an empty list.
    The run ends ``failed``; the latest universe is the first refresh's, and ``tickers`` reads as
    it did."""
    serve_classes(router)
    first = env.refresh().run("full")
    before = tickers_of(env)
    next_refresh(env, SCREENER, [*SCREENER, *WIDER])
    expected: type[Exception] = VendorError
    if body is None:
        router.fail.add("screener-wide")
    else:
        router.bodies["screener-wide"] = body
        expected = ValueError
    with pytest.raises(expected):
        env.refresh().run("full")
    row = env.last()
    assert (row.id, row.status, row.stage) == (first + 1, "failed", "universe")
    assert {company.refresh_id for company in rows_of(env).values()} == {first}
    with closing(env.connect()) as conn:
        assert {company.refresh_id for company in latest_companies(conn)} == {first}
    assert tickers_of(env) == before


def test_a_429_in_the_classes_stage_fails_the_run_before_its_universe(
    env: Env, router: Router
) -> None:
    """At the second refresh MILD.B's calls answer HTTP 429. The run ends ``failed`` with the
    rate limit's message, having admitted no company: no ``companies`` row of its id, and the
    latest universe is the first refresh's."""
    serve_classes(router)
    first = env.refresh().run("full")
    next_refresh(env, SCREENER, [*SCREENER, *WIDER])
    router.fail_status = 429
    router.fail_symbols.add("MILD-B")
    second = env.refresh().run("full")
    row = env.last()
    assert (row.id, row.status, row.stage, row.message) == (
        second,
        "failed",
        "classes",
        "rate limited by FMP: stopped after 0 companies",
    )
    with closing(env.connect()) as conn:
        rows = conn.execute("SELECT COUNT(*) FROM companies WHERE refresh_id = ?", (second,))
        assert rows.fetchone()[0] == 0
    assert {company.refresh_id for company in rows_of(env).values()} == {first}
    assert env.items(second) == []


def test_a_statement_that_fails_at_this_refresh_is_not_read_from_an_earlier_one(
    env: Env, router: Router
) -> None:
    """Spec 2026-12-02 share classes, 5.3: the rule reads the answers of this refresh, within the
    reuse window. NEWT.A serves NEWT's statement at the first refresh and links; at the next, past
    the window, it serves an empty list, which is stored with its error: the first refresh's
    statement is not read, and NEWT.A is ``share class``."""
    serve_classes(router)
    newt = router.symbol_bodies[("income-annual", "NEWT")]
    router.symbol_bodies[("income-annual", "NEWT-A")] = newt.replace(b"NEWT", b"NEWT-A")
    build_on(env)
    with closing(env.connect()) as conn:
        assert linked_tickers(conn, "NEWT") == ["NEWT.A"]
    next_refresh(env, SCREENER, [*SCREENER, *WIDER])
    router.symbol_bodies[("income-annual", "NEWT-A")] = b"[]"
    result = build_on(env)
    assert "NEWT.A" not in result.admitted
    newt_a = rows_of(env)["NEWT.A"]
    assert (newt_a.eligible, newt_a.exclusion_reason) == (False, "share class")
    with closing(env.connect()) as conn:
        assert linked_tickers(conn, "NEWT") == []


def test_a_profile_that_fails_at_this_refresh_is_not_read_from_an_earlier_one(
    env: Env, router: Router
) -> None:
    """ACME.B links at the first refresh. At the next, past the reuse window, its profile
    answers 500 at every try: the first refresh's profile is not read, so it has no price this
    refresh, and ACME.B is ``share class``."""
    serve_classes(router)
    build_on(env)
    next_refresh(env, SCREENER, [*SCREENER, *WIDER])
    router.fail_once[("profile", "ACME-B")] = 99
    result = build_on(env)
    assert "ACME.B" not in result.admitted
    acme_b = rows_of(env)["ACME.B"]
    assert (acme_b.eligible, acme_b.exclusion_reason) == (False, "share class")
    with closing(env.connect()) as conn:
        assert linked_tickers(conn, "ACME") == []


def test_a_row_the_default_answer_skips_stays_skipped_whatever_the_wider_answer_says(
    env: Env, router: Router
) -> None:
    """The two answers are reused apart, so they can disagree. SMAL is below the $2 billion floor
    in the default answer and above it in the wider one: the default answer holds it, so the
    wider row is not read, and SMAL stays skipped, neither fetched nor recorded."""
    serve_classes(router)
    small = listing("SMAL", 1.5 * B, companyName="Smal Corp")
    router.bodies["screener"] = answer([*SCREENER, small])
    router.bodies["screener-wide"] = answer([*SCREENER, {**small, "marketCap": 3 * B}, *WIDER])
    result = build_on(env)
    assert "SMAL" not in result.admitted and "SMAL" not in rows_of(env)
    assert result.excluded["skipped"] == 2  # the fixture universe's one, and SMAL
    assert router.symbol_calls["SMAL"] == 0


def test_a_main_ticker_no_refresh_admitted_is_not_on_file(env: Env, router: Router) -> None:
    """Spec 2026-12-02 share classes, 5.4: the main ticker on file is one a full refresh
    admitted. LONE.B, of the wider answer alone, is placed at the first refresh as the main ticker
    of a company of its own, which no refresh admits. At the next, the default answer holds LONE
    with the same CIK: LONE is the main ticker, the default answer's one, and LONE.B is judged
    against it by the link rule, and links."""
    serve_classes(router)
    build_on(env)
    with closing(env.connect()) as conn:
        assert main_ticker(conn, "LONE.B") == "LONE.B"
    serve_ticker(router, "LONE", "ACME", 0.50, 100.0, cik="1999")
    default = [*SCREENER, listing("LONE", 3 * B, companyName="Lone Corp")]
    next_refresh(env, default, [*default, *WIDER])
    result = build_on(env)
    assert "LONE" in result.mains and "LONE.B" in result.admitted
    with closing(env.connect()) as conn:
        assert main_ticker(conn, "LONE.B") == "LONE"
        assert linked_tickers(conn, "LONE") == ["LONE.B"]
