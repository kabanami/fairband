"""The universe: two FMP screener answers turned into the ``companies`` rows of a refresh and the
ruling of each company's share classes (spec 6.1; spec 2026-12-02 share classes, 5.2 to 5.5).

A full refresh builds it in three steps, so the runner can fetch between them on its own threads
(``refresh.run``): ``list_universe`` reads the two answers; the refresh's ``classes`` stage
fetches the profiles and statements the link rule reads, the calls of ``unplaced`` and then of
``class_groups``; ``record_universe`` records the universe. ``build_universe`` runs the three for
a caller with no threads, one ticker at a time.

The two answers. ``list_universe`` refuses to run inside a transaction. It reads the default
answer, ``Fmp.screener()``, stored as ``fetch`` stores a call (provider ``fmp``, endpoint
``screener``, params ``{}``, no symbol), then the wider answer, ``Fmp.screener(all_classes=True)``,
which lists every share class of a company, stored under the same endpoint with the params
``{"includeAllShareClasses": "true"}``. Each is the newest stored response to its own call
observed less than ``reuse_hours`` before ``now``, else a new call whose response is stored first,
its body scrubbed of ``secrets``. Either way the rows are parsed from the scrubbed text, so no key
reaches a ``companies`` row. A ``VendorError`` from either call is stored as ``fetch`` stores one
(its status, its scrubbed message, no payload) and propagates. A payload that gives no rows is
stored with the error ``"unusable payload: <the first 80 characters>"``, so it is never reused,
and raises ``ValueError("screener returned no rows")``. Either failure comes before any company
call: no ticker is placed and nothing of the refresh's universe is recorded.

The rules. Per row of the default answer in payload order, then per row of the wider answer whose
symbol the default answer does not hold in any row, so a listing the default answer skips stays
skipped whatever the wider answer, reused apart from it, says:

1. the exchange, upper-cased, is not one of ``policy.universe.exchanges`` (an OTC listing, or no
   exchange): skipped;
2. an ETF, a fund, or not actively trading: skipped;
3. no market cap, or one below ``cap_floor_usd``: skipped;
4. the symbol is one of ``manual_exclusions``: ``"manual exclusion"``, whatever the rules below
   say;
5. the symbol is one of ``manual_admissions``: it passes whatever its industry, name or symbol,
   so the rules below are not checked;
6. the industry is one of ``excluded_industries`` (below): ``"industry: <industry>"``;
7. the name matches one of ``name_exclude_patterns`` (``re.search``, ignoring case), a note, a
   debenture, a preferred share or a warrant whose symbol carries no suffix: ``"name pattern"``;
8. the symbol matches one of ``symbol_exclude_patterns`` (``re.search``): ``"symbol pattern"``;
9. else it passes.

The method (spec 2026-12-30 listed-only companies, 5.2). A listing that passes is valued by
``MECHANICAL`` when its symbol is one of ``manual_admissions`` or its industry is not one of
``listed_only_industries`` (below), and else by no method: listed only. A company's admitted
tickers, main and linked, each carry the method of its main ticker's listing, and an excluded
row names none.

A skipped row stores nothing (spec 6.1 records only the listings that fail the industry or symbol
rule, and the growth routes spec 5.17 adds the name rule); ``UniverseResult.excluded`` counts the
default answer's under ``"skipped"`` so the calibration can show them. A row whose symbol an
earlier row already holds is skipped too, so the first row is kept. Symbols are in the exchange
form ``screener_rows`` returns (``BRK.B``, ``XYZ.U``), and so are the manual exclusions and
admissions, matched exactly.

The share classes. A ticker's company is its row of ``tickers`` (``store.tickers``); a ticker with
no row stands alone. The named tickers are those whose company must be known: the tickers of the
default answer that pass rules 4 to 8 with the manual exclusion list set aside (``beside_list``),
and the tickers of the wider answer alone that pass them. The ``classes`` stage fetches the
profile of each named ticker with no CIK on file (``unplaced``), which places it in its company,
then the profile and the annual income statement of each named ticker of a company that holds two
or more (``class_groups``). ``record_universe`` makes no vendor call. In one transaction, which
takes the write lock before it reads, it groups the named tickers by company, and:

1. a company is in the universe when one of its tickers is in the default answer and passes with
   the exclusion list set aside;
2. its tickers that can have a row are its named tickers that pass with the list; the main ticker
   is ``classes.main_of`` over them, the main ticker on file being the company's ticker of
   ``Listing.mains_on_file``: its main ticker before the refresh placed any ticker, if a full
   refresh admitted it (``store.tickers.mains_on_file``), the one that is still main where a merge
   left two. A ticker placed as the main ticker of a company of its own, which no refresh
   admitted, is not on file, nor is one that migration 019 forgot, migration 014's guess that no
   full refresh under the share classes ruled;
3. each other is a candidate: one that passes ``classes.links`` against the main ticker, on the
   newest usable ``profile`` and ``income-annual`` answers of the two observed less than
   ``reuse_hours`` before ``Listing.now``, is admitted, linked; one that fails is recorded, not
   eligible, ``"share class"``. That is the window in which the fetch reuses an answer, so the
   rule reads this refresh's answers: where this refresh's call failed, an older answer is not
   read, and the ticker has no profile or no statement;
4. a ticker of the wider answer alone that passes and whose company is not in the universe is
   recorded, not eligible, ``"share class"``;
5. a ticker of the default answer with a reason is recorded with it; one of the wider answer alone
   with a reason is neither recorded nor counted.

It writes the ``companies`` rows and rules each company's main and linked tickers
(``store.tickers.rule_classes``); a ticker with no row in ``tickers`` is its own main ticker and is
not ruled. An admitted ticker, main or linked, is eligible, in the cap band of its own screener
row: the band of the largest floor at or below its market cap, and names its main ticker's
method. ``UniverseResult.mechanical_mains`` holds the main tickers of the companies the
mechanical method values; the main tickers it leaves out are the listed-only companies'. The
admissions rule 5 makes are logged in one INFO line in the order of the admitted tickers,
``manual admission: V, MA``, when there are any. A recorded row carries the screener's name,
exchange, sector, industry, country and market cap; ``is_adr`` is false and ``currency`` ``None``
because the screener does not carry them (the profile and the statements give them,
``refresh.inputs``); only an admitted row has a cap band. The rows carry ``observed_at``, the
default answer's.

The industry match: the policy excludes shell companies (SPACs) and lists as listed only FMP's
industry strings for banks, insurers and REITs, and six financial industries FMP files lenders,
insurers and investment banks under, taken from FMP's published vocabulary; without a live key,
the live screener's strings are unconfirmed.
So the industry and each entry of either list are normalized (lower-cased, each hyphen, en dash
and em dash made a space, whitespace collapsed), and an industry is on a list when it equals an
entry or starts with an entry and a space. The bare ``Banks``, ``Insurance`` and ``REIT`` entries
then also cover a string the list does not name, in any dash style: ``Banks—Regional``,
``Insurance Brokers``, ``REIT - Data Center``; ``Banking Software`` is not listed only
(``banking`` is not ``banks``). The first full refresh confirms the live vocabulary: its
calibration counts the listed-only companies apart (``listed_only``, ``refresh.run.calibration``),
so a bank or a REIT whose string neither list matches, admitted and valued as any company, shows
as that count falling short of the listings of those industries.
"""

import json
import logging
import re
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

from fairband.engine.types import MECHANICAL
from fairband.policy import Policy, UniversePolicy
from fairband.refresh.classes import ClassFacts, links, main_of
from fairband.refresh.fetch import CLASS_CALLS, PROFILE, STATEMENT_YEARS, fetch_company
from fairband.store.companies import CompanyRow, insert_companies
from fairband.store.db import transaction
from fairband.store.tickers import (
    company_id_of,
    company_tickers,
    mains_on_file,
    rule_classes,
    ticker_row,
)
from fairband.store.vendor import latest_response, record_response, response_payload
from fairband.vendors.fmp import Fmp
from fairband.vendors.http import VendorError
from fairband.vendors.normalize_fmp import (
    ScreenerRow,
    newest_income,
    profile_listing,
    screener_rows,
)
from fairband.vendors.scrub import scrub

logger = logging.getLogger("fairband.refresh")

PROVIDER = "fmp"
ENDPOINT = "screener"
SKIPPED = "skipped"
SHARE_CLASS = "share class"
_PARAMS: dict[str, str] = {}
_WIDE_PARAMS = {"includeAllShareClasses": "true"}  # the wider answer's, every share class
_REASONS = ("industry", "name pattern", "symbol pattern", "manual exclusion", SHARE_CLASS, SKIPPED)
_DETAIL_CHARS = 80  # of an unusable payload, kept as its error
_DASHES = re.compile("[-\u2013\u2014]")  # hyphen, en dash, em dash


@dataclass(frozen=True)
class Listing:
    """The two screener answers as the rules read them (module docstring). ``now`` is the
    refresh's, which ``list_universe`` was given; ``observed_at`` is the default answer's.
    ``rows`` holds the default answer's rows that pass rules 1 to 3, then the rows of the wider
    answer whose symbols the default answer does not hold that pass them, by symbol; ``default``
    the symbols of ``rows`` the default answer holds. ``reasons`` gives each symbol's reason by
    rules 4 to 8, ``None`` where it passes, and ``beside_list`` the symbols that pass with the
    manual exclusion list set aside. ``mains_on_file`` holds the main tickers on file
    (``store.tickers.mains_on_file``) as the listing was read, before the ``classes`` stage places
    any ticker. ``skipped`` counts the default answer's skipped rows."""

    now: datetime
    observed_at: datetime
    rows: Mapping[str, ScreenerRow]
    default: frozenset[str]
    reasons: Mapping[str, str | None]
    beside_list: frozenset[str]
    mains_on_file: frozenset[str]
    skipped: int


@dataclass(frozen=True)
class UniverseResult:
    """``admitted`` holds the admitted tickers, main and linked, company by company in the order
    of each company's first ticker in the answers, a company's main ticker before its linked ones
    in symbol order; ``mains`` the main tickers in that order; ``mechanical_mains`` those of
    ``mains`` whose company the mechanical method values, in that order, so the main tickers it
    leaves out are the listed-only companies' (spec 2026-12-30 listed-only companies, 5.2).
    ``excluded`` counts the rows not admitted by reason, every reason present: ``industry``,
    ``name pattern``, ``symbol pattern``, ``manual exclusion`` and ``share class`` (recorded with
    that reason) and ``skipped`` (the default answer's, not recorded); a listed-only row is
    admitted, so in no count."""

    refresh_id: int
    admitted: tuple[str, ...]
    mains: tuple[str, ...]
    mechanical_mains: tuple[str, ...]
    excluded: dict[str, int]


def list_universe(
    conn: sqlite3.Connection,
    fmp: Fmp,
    policy: Policy,
    now: datetime,
    secrets: Sequence[str],
) -> Listing:
    """The two screener answers, each reused or called afresh, read by the rules.

    ``now`` judges a stored response's freshness; ``secrets`` are the vendor keys, scrubbed from
    every stored text. Raises ``ValueError`` when ``conn`` is in a transaction or either answer
    gives no rows, and lets a ``VendorError`` through.
    """
    if conn.in_transaction:
        raise ValueError("list_universe must not run inside a transaction")
    default_rows, observed_at = _screener(conn, fmp, policy, now, secrets, all_classes=False)
    wide_rows, _ = _screener(conn, fmp, policy, now, secrets, all_classes=True)
    universe = policy.universe
    exchanges = {exchange.upper() for exchange in universe.exchanges}
    names = [re.compile(pattern, re.IGNORECASE) for pattern in universe.name_exclude_patterns]
    symbols = [re.compile(pattern) for pattern in universe.symbol_exclude_patterns]
    rows: dict[str, ScreenerRow] = {}
    skipped = 0
    for row in default_rows:
        if row.symbol in rows or not _listed(row, universe, exchanges):
            skipped += 1
        else:
            rows[row.symbol] = row
    default = frozenset(rows)
    held = {row.symbol for row in default_rows}  # a skipped one among them
    for row in wide_rows:
        if row.symbol not in held and row.symbol not in rows and _listed(row, universe, exchanges):
            rows[row.symbol] = row
    beside = replace(universe, manual_exclusions=())
    return Listing(
        now=now,
        observed_at=observed_at,
        rows=rows,
        default=default,
        reasons={symbol: _exclusion(row, universe, names, symbols) for symbol, row in rows.items()},
        beside_list=frozenset(
            symbol
            for symbol, row in rows.items()
            if _exclusion(row, beside, names, symbols) is None
        ),
        mains_on_file=frozenset(mains_on_file(conn)),
        skipped=skipped,
    )


def unplaced(conn: sqlite3.Connection, listing: Listing) -> list[str]:
    """The named tickers (module docstring) with no CIK on file, in the answers' order: the
    ``classes`` stage fetches their profiles first, which places them."""
    return [
        symbol
        for symbol in _named(listing)
        if (row := ticker_row(conn, symbol)) is None or row.cik is None
    ]


def class_groups(conn: sqlite3.Connection, listing: Listing) -> list[str]:
    """The named tickers of each company that holds two or more of them, company by company: the
    ``classes`` stage fetches their profiles and annual income statements, once ``unplaced``'s
    are placed."""
    return [
        symbol
        for _, tickers in _companies(conn, _named(listing))
        if len(tickers) > 1
        for symbol in tickers
    ]


def record_universe(
    conn: sqlite3.Connection, listing: Listing, policy: Policy, refresh_id: int
) -> UniverseResult:
    """Record ``refresh_id``'s universe from ``listing`` and the answers the store holds, rule
    each company's main and linked tickers in the same transaction, and return what was
    admitted (module docstring). Makes no vendor call."""
    universe = policy.universe
    admitted: list[str] = []
    mains: list[str] = []
    methods: dict[str, str | None] = {}  # each admitted ticker's: its main ticker's method
    share_class: set[str] = set()
    rulings: dict[int, tuple[str, list[str]]] = {}
    with transaction(conn, immediate=True):
        for company_id, tickers in _companies(conn, _named(listing)):
            if not any(s in listing.default and s in listing.beside_list for s in tickers):
                share_class.update(tickers)  # the wider answer's alone: rule 4
                continue
            rowed = [symbol for symbol in tickers if listing.reasons[symbol] is None]
            if not rowed:
                continue  # every ticker excluded by the list: rule 5 records them
            main, linked = _ruling(conn, company_id, rowed, listing, policy)
            admitted += [main, *linked]
            mains.append(main)
            methods.update(dict.fromkeys([main, *linked], _valued_by(listing.rows[main], universe)))
            share_class.update(s for s in rowed if s != main and s not in linked)
            if company_id is not None:
                rulings[company_id] = (main, linked)
        excluded = dict.fromkeys(_REASONS, 0)
        excluded[SKIPPED] = listing.skipped
        recorded: list[CompanyRow] = []
        for symbol, row in listing.rows.items():
            if symbol in methods:
                reason = None
            elif symbol in share_class:
                reason = SHARE_CLASS
            elif symbol in listing.default:
                reason = listing.reasons[symbol]
            else:
                continue  # the wider answer's alone, with a reason: rule 5
            if reason is not None:
                excluded[reason.partition(":")[0]] += 1
            method = methods.get(symbol)  # none on an excluded row
            recorded.append(
                _company(row, refresh_id, listing.observed_at, reason, method, universe)
            )
        insert_companies(conn, recorded)
        rule_classes(conn, rulings, refresh_id)
    by_list = [symbol for symbol in admitted if symbol in universe.manual_admissions]
    if by_list:
        logger.info("manual admission: %s", ", ".join(by_list))
    return UniverseResult(
        refresh_id=refresh_id,
        admitted=tuple(admitted),
        mains=tuple(mains),
        mechanical_mains=tuple(main for main in mains if methods[main] == MECHANICAL),
        excluded=excluded,
    )


def build_universe(
    conn: sqlite3.Connection,
    fmp: Fmp,
    policy: Policy,
    refresh_id: int,
    now: datetime,
    secrets: Sequence[str],
) -> UniverseResult:
    """Record ``refresh_id``'s universe and return what was admitted: ``list_universe``, the
    calls of ``unplaced`` then of ``class_groups`` one ticker at a time, each reused while fresh,
    and ``record_universe``.

    ``now`` judges the stored responses' freshness; ``secrets`` are the vendor keys, scrubbed from
    every stored text. Raises ``ValueError`` when ``conn`` is in a transaction or a screener
    answer gives no rows, and lets a ``VendorError`` from the screener through.
    """
    if conn.in_transaction:
        raise ValueError("build_universe must not run inside a transaction")
    listing = list_universe(conn, fmp, policy, now, secrets)
    for symbol in unplaced(conn, listing):
        fetch_company(conn, fmp, symbol, policy, now, secrets, only=PROFILE)
    for symbol in class_groups(conn, listing):
        fetch_company(conn, fmp, symbol, policy, now, secrets, only=CLASS_CALLS)
    return record_universe(conn, listing, policy, refresh_id)


def _named(listing: Listing) -> list[str]:
    """The tickers whose company must be known (module docstring), in the answers' order."""
    return [
        symbol
        for symbol in listing.rows
        if (
            symbol in listing.beside_list
            if symbol in listing.default
            else listing.reasons[symbol] is None
        )
    ]


def _companies(
    conn: sqlite3.Connection, symbols: Sequence[str]
) -> list[tuple[int | None, list[str]]]:
    """``symbols`` by company, each company in the order of its first ticker: its id and its
    tickers; a ticker with no row in ``tickers`` alone, with no id."""
    groups: dict[int | str, list[str]] = {}
    for symbol in symbols:
        company_id = company_id_of(conn, symbol)
        groups.setdefault(symbol if company_id is None else company_id, []).append(symbol)
    return [(key if isinstance(key, int) else None, tickers) for key, tickers in groups.items()]


def _ruling(
    conn: sqlite3.Connection,
    company_id: int | None,
    rowed: Sequence[str],
    listing: Listing,
    policy: Policy,
) -> tuple[str, list[str]]:
    """The company's main ticker among ``rowed``, its tickers that can have a row, and its linked
    tickers in symbol order (rules 2 and 3)."""
    if len(rowed) == 1:
        return rowed[0], []
    window = timedelta(hours=policy.refresh.reuse_hours)
    facts = {symbol: _facts(conn, symbol, listing, window) for symbol in rowed}
    main = main_of(list(facts.values()), _on_file(conn, company_id, listing))
    universe = policy.universe
    linked = [s for s in sorted(rowed) if s != main and links(facts[main], facts[s], universe)]
    return main, linked


def _on_file(conn: sqlite3.Connection, company_id: int | None, listing: Listing) -> str | None:
    """The company's main ticker before the refresh: its ticker of ``mains_on_file``, the one
    still main first (``company_tickers`` lists it first) where a merge left two."""
    if company_id is None:
        return None
    rows = company_tickers(conn, company_id)
    return next((row.symbol for row in rows if row.symbol in listing.mains_on_file), None)


def _facts(
    conn: sqlite3.Connection, symbol: str, listing: Listing, window: timedelta
) -> ClassFacts:
    """The ticker's facts for the link rule, from its profile and annual income statement of
    this refresh (``_stored``), called as ``fetch`` calls them."""
    profile = _stored(conn, "profile", symbol, {}, listing.now - window)
    statement = {"period": "annual", "limit": str(STATEMENT_YEARS)}
    income = _stored(conn, "income-annual", symbol, statement, listing.now - window)
    return ClassFacts(
        symbol, symbol in listing.default, profile_listing(profile), newest_income(income)
    )


def _stored(
    conn: sqlite3.Connection,
    endpoint: str,
    symbol: str,
    params: dict[str, str],
    after: datetime,
) -> Any:
    """The parsed payload of the newest usable FMP answer to the ticker's call when it was
    observed after ``after``; ``None`` without one, when the newest is older, or when it does not
    parse. ``after`` is the refresh's start less the reuse window: every answer the stage reused
    or stored is later, and an answer the fetch would not reuse at the refresh's start is not read
    in place of one this refresh's call failed to give."""
    response = latest_response(conn, PROVIDER, endpoint, symbol, {"symbol": symbol, **params})
    if response is None or response.observed_at <= after:
        return None
    text = response_payload(conn, response.id)
    try:
        return None if text is None else json.loads(text)
    except json.JSONDecodeError:
        return None


def _screener(
    conn: sqlite3.Connection,
    fmp: Fmp,
    policy: Policy,
    now: datetime,
    secrets: Sequence[str],
    *,
    all_classes: bool,
) -> tuple[list[ScreenerRow], datetime]:
    """One answer's rows and when they were observed, the wider answer's with ``all_classes``:
    from the newest fresh stored response to its call, else from a new call, which is stored
    first."""
    params = _WIDE_PARAMS if all_classes else _PARAMS
    latest = latest_response(conn, PROVIDER, ENDPOINT, None, params)
    if latest is not None and now - latest.observed_at < timedelta(
        hours=policy.refresh.reuse_hours
    ):
        stored = response_payload(conn, latest.id)
        rows = _rows(stored) if stored is not None else []
        if rows:
            return rows, latest.observed_at
    try:
        response = fmp.screener(all_classes=all_classes)
    except VendorError as exc:
        message = scrub(str(exc), secrets)
        record_response(conn, PROVIDER, ENDPOINT, params, None, exc.status, None, message, now)
        raise
    payload = scrub(response.text, secrets)
    rows = _rows(payload)
    # The payload was scrubbed before it is cut, so no part of a key is left.
    error = None if rows else f"unusable payload: {' '.join(payload.split())[:_DETAIL_CHARS]}"
    record_response(
        conn,
        PROVIDER,
        ENDPOINT,
        params,
        None,
        response.status,
        payload,
        error,
        response.observed_at,
    )
    if not rows:
        raise ValueError("screener returned no rows")
    return rows, response.observed_at


def _rows(payload: str) -> list[ScreenerRow]:
    """The screener rows of a scrubbed payload; none when it is not JSON."""
    try:
        return screener_rows(json.loads(payload))
    except json.JSONDecodeError:
        return []


def _listed(row: ScreenerRow, universe: UniversePolicy, exchanges: set[str]) -> bool:
    """Whether the row passes the silent filters: the exchange, the kind of listing, the floor."""
    return (
        row.exchange is not None
        and row.exchange.upper() in exchanges
        and not (row.is_etf or row.is_fund)
        and row.is_actively_trading
        and row.market_cap is not None
        and row.market_cap >= universe.cap_floor_usd
    )


def _exclusion(
    row: ScreenerRow,
    universe: UniversePolicy,
    names: Sequence[re.Pattern[str]],
    symbols: Sequence[re.Pattern[str]],
) -> str | None:
    """The reason a listing that passes the silent filters is not admitted, if any. The manual
    exclusions come first, then the manual admissions, which pass whatever the other rules say."""
    if row.symbol in universe.manual_exclusions:
        return "manual exclusion"
    if row.symbol in universe.manual_admissions:
        return None
    if row.industry is not None and _on_list(row.industry, universe.excluded_industries):
        return f"industry: {row.industry}"
    if row.name is not None and any(pattern.search(row.name) for pattern in names):
        return "name pattern"
    if any(pattern.search(row.symbol) for pattern in symbols):
        return "symbol pattern"
    return None


def _valued_by(row: ScreenerRow, universe: UniversePolicy) -> str | None:
    """The method that values an admitted listing (spec 2026-12-30 listed-only companies, 5.2):
    ``MECHANICAL`` for a symbol of the manual admissions, whatever its industry, or an industry
    that is not listed only; else none, and the listing is listed only."""
    if row.symbol in universe.manual_admissions:
        return MECHANICAL
    if row.industry is not None and _on_list(row.industry, universe.listed_only_industries):
        return None
    return MECHANICAL


def _on_list(industry: str, entries: Sequence[str]) -> bool:
    """Whether ``industry``, normalized, equals a normalized entry of the list or starts with one
    and a space."""
    name = _normalized(industry)
    normalized = (_normalized(entry) for entry in entries)
    return any(name == entry or name.startswith(f"{entry} ") for entry in normalized)


def _normalized(industry: str) -> str:
    """Lower-cased, each hyphen, en dash and em dash a space, whitespace collapsed."""
    return " ".join(_DASHES.sub(" ", industry.lower()).split())


def _company(
    row: ScreenerRow,
    refresh_id: int,
    observed_at: datetime,
    reason: str | None,
    valued_by: str | None,
    universe: UniversePolicy,
) -> CompanyRow:
    """The listing's row: admitted where ``reason`` is ``None``, in its cap band, and naming
    ``valued_by``, the method of its company's main ticker, none on an excluded row."""
    band = None
    if reason is None and row.market_cap is not None:
        band = _cap_band(row.market_cap, universe.cap_bands)
    return CompanyRow(
        symbol=row.symbol,
        refresh_id=refresh_id,
        name=row.name,
        exchange=row.exchange,
        sector=row.sector,
        industry=row.industry,
        country=row.country,
        currency=None,
        is_adr=False,
        cap_band=band,
        market_cap=row.market_cap,
        eligible=reason is None,
        exclusion_reason=reason,
        observed_at=observed_at,
        valued_by=valued_by,
    )


def _cap_band(market_cap: Decimal, bands: Sequence[tuple[float, str]]) -> str | None:
    """The label of the largest floor at or below ``market_cap``."""
    return next(
        (label for floor, label in sorted(bands, reverse=True) if market_cap >= floor), None
    )
