"""The refresh runner: one refresh record, its stages and each company's progress (spec 6.2).

``Refresh.run(kind, symbols)`` records the policy and starts a ``running`` refresh (while another
runs, ``create_refresh`` raises ``RefreshRunning``). A full refresh first runs:

- ``universe``: ``list_universe`` reads the screener's two answers, the default one and the wider
  one of every share class, each called afresh or reused within ``reuse_hours`` (spec 2026-12-02
  share classes, 5.2). A ``VendorError`` or a screener answer with no rows (``ValueError``) ends
  the run ``failed`` and is raised again, before any company call: no universe is recorded.
- ``classes`` (spec 2026-12-02 share classes, 5.5): the fetch stage's threads, with no item and no
  refusal written, fetch the profile of each ticker ``universe.unplaced`` names, which places it
  in its company, then the profile and the annual income statement of each ticker
  ``universe.class_groups`` names, read once the first pass ended; each call is reused within
  ``reuse_hours``, and the fetch stage reuses them in turn. The stage counts a ticker fetched, or
  failed where a call failed or its fetch raised; a failed ticker does not fail the run. A 429
  ends the run ``failed``, "rate limited by FMP: stopped after 0 companies", and a cancel ends it
  ``cancelled``, either with no universe recorded and no fetch stage. Then, back in the stage
  ``universe``, ``record_universe`` records the universe under the refresh and rules each
  company's main and linked tickers; the admitted tickers, main and linked, are the refresh's
  symbols. A universe that admits no company ends the run ``failed``, "universe admitted no
  company", before any fetch.

A scoped refresh takes the companies it is given, each named by any of its tickers
(``copies.company_symbols``): its main ticker, then its linked tickers; a hidden ticker named is
``skipped``, "share class", and its company's tickers are taken in its place (spec 2026-12-02 share
classes, 5.6). Both then list each symbol ``pending`` and run:

- ``fetch``: ``fetch_company`` for each symbol on a daemon thread of its own, with a connection of
  its own from ``conn_factory``; a scoped refresh forces every call (``force``), whatever the reuse
  window, and a full refresh reuses within it. At most ``policy.refresh.workers`` symbols are in
  flight, and the run starts the next only after it has recorded a finished one. A symbol becomes
  ``fetching``, then ``fetched``, or ``failed`` with the fetch's error and a refusal snapshot of
  that reason ("data fetch failed: <endpoints>") that carries the price the store holds. The stage
  ends with one INFO line on the FMP limiter's share of it: "FMP pace: waited <s> s over <n> calls,
  <h> holds".
- ``rates``: on the run's own connection, ``rates.fetch_rates`` for each reporting currency of the
  symbols fetched (``rates.currencies_of``: their newest annual income statements' currencies, USD
  left out), one currency at a time, its pair's daily closes stored whole (spec 2026-11-10 7.1).
  Like the fetch, a scoped refresh fetches each pair again whatever the reuse window, and a full
  refresh reuses within it. A currency whose call fails or gives no close is counted failed and
  the run goes on: its companies are still valued, on the rates on file. The stage runs only when
  the fetch stage ran to its end, and reports after each currency.
- ``deciles`` (full only): ``deciles_for_universe`` over the main tickers of the companies the
  mechanical method values (``UniverseResult.mechanical_mains``), so each company once, a linked
  ticker left out (spec 2026-12-02 share classes, 5.9) and a listed-only company too (spec
  2026-12-30 listed-only companies, 5.3), from the statements the store holds, saved under the
  refresh (spec 6.6); the stage counts those main tickers. When they rank no company on growth,
  the run ends ``failed``, "deciles rank no company", and saves none: empty deciles would put every
  later company in decile 1, and the last good universe's stay the ones a scoped refresh uses.
- ``backfill``: ``backfill_statement_facts`` on the run's own connection writes the facts of the
  statement lines the normalizer gained after their responses were stored, from the stored
  payloads (spec 2026-11-03 section 11): a full refresh's fetch reuses a response observed
  within ``reuse_hours`` without a call, so it may predate a line. The stage reports its start alone.
- ``moat``: the first step of every value stage, so after a 429 too: on the run's own connection,
  ``load_moat_file`` reads the run's moat table (``moat``, the packaged file by default) into the
  database: the file's row for a company the database lacks, a file row that differs from the
  file's entry replaced, a file row whose company the file no longer holds deleted, and the
  owner's and the agents' rows left as they are (spec 2026-11-19 8.4). The stage reports its
  start alone.
- ``value``: on the run's own connection, one company at a time, through its main ticker (spec
  2026-12-02 share classes, 5.6): ``build_inputs`` and ``value_company`` with the latest stored
  deciles (a full refresh's own; assembly classifies the company's peers on them),
  ``insert_snapshot``; the symbol is ``valued``. Without stored deciles the snapshot is the
  refusal "no universe deciles yet" (spec 6.6). In the snapshot's transaction,
  ``store.quality.save_record`` writes the company's record of the Quality rank under the main
  ticker, read from the inputs built and the annual lines (``quality.company_record``), a
  refusal's too (spec 2026-12-27 quality rank, 9), ``multiples.log_snapshot`` logs its multiples
  as of its price date when it carries a price (spec 2026-11-06 Tier 2, 13.7),
  ``copies.copy_snapshot`` writes each linked ticker's copy at its own stored quote, and
  ``reviews.follow_snapshot`` follows it with a review on the same inputs when the company holds
  an applied override, after dropping a period-tied one its new inputs no longer bear out (spec
  2026-11-06 Tier 2, 10.5), each review copied to the linked tickers; a review the engine cannot
  compute becomes a refusal review and the snapshot stands. A linked ticker is never valued: it
  takes its record from its main ticker's valuation, is ``valued`` with a copy, or ``failed``, "no
  price", with no stored quote price, unless its item already reads ``failed``, and counts in the
  stage's numbers as its main ticker does. A company whose main ticker failed earlier in the
  refresh is not valued, and its linked tickers listed in the stage count ``failed`` and read the
  main ticker's reason, or ``MAIN_NOT_FETCHED`` where a 429 stopped the fetch before it reached
  the main ticker. A ticker listed that is hidden by then, one its own fetch placed in another
  company on file, is ``skipped``, "share class", is not valued, and counts neither as valued nor
  as failed. A full refresh, and a refresh a 429 stopped, value its company where they fetched the
  company's main ticker; a scoped refresh names the tickers it fetched again
  (``copies.company_symbols``), so it values the company in the hidden ticker's place, on the
  facts the store holds where it did not list the main ticker.
  A listed-only company (spec 2026-12-30 listed-only companies, 5.5), whose inputs name no method,
  is refused "no method for this industry" by the engine first of all and written as any
  snapshot is, its copies with it, but with no record of the Quality rank read or written and no
  follow: no review rests on its snapshot, and its overrides and its held review stay on file,
  unread. Where its valuation raises, it is written the same refusal bare, at the price the store
  holds, with its copies, and is ``valued`` all the same: the warning names the company and the
  fault.
- ``quality`` (spec 2026-12-27 quality rank, 9): after a value stage that a cancel did not stop,
  on the run's own connection, ``quality.rank_universe`` ranks the latest universe's companies
  that the mechanical method values, on their records and the policy's required return, in one
  transaction, and deletes the row of any other company: one the universe no longer holds, or a
  listed-only one (spec 2026-12-30 listed-only companies, 5.3). A full refresh and a revalue of
  every company always rank; a scoped refresh, a revalue that names companies and a refresh a 429
  stopped rank only where a ranking of the current version is on file, so a ranking never rests on
  a few companies. Every refresh that values enters the stage, also where it ranks nothing; it
  reports its start alone.
- ``done``: the run's totals. A full refresh saves its ``calibration`` with the record (goal 7),
  which counts the main tickers and their own snapshots, a linked ticker's copy left out, so each
  company once (spec 2026-12-02 share classes, 5.9), and a listed-only company, told by its
  universe row whatever its snapshot's refusal reads, under ``listed_only`` alone (spec
  2026-12-30 listed-only companies, 5.5).

Every kind but a revalue fetches, so without an FMP client (the server's worker without a key)
``run`` refuses it with a ``ValueError`` naming the keys file, before the record exists.

A revalue makes no vendor call and needs no FMP client (calibration spec 5.9). Given symbols, it
values those companies alone, each once in the order given, each named by any of its tickers as a
scoped refresh names it, and the record names them as given (spec 2026-11-19 8.6); given none, it
lists the latest universe's admitted companies (``latest_companies``) in symbol order, or, before
any universe, every company with a snapshot (``latest_snapshots``), the hidden tickers left out,
as the price refresh does. It lists them ``pending``, then runs the ``backfill`` and the value stage
on the facts the store holds, with the latest stored deciles, then ``quality`` and ``done``. A
company the store holds no facts for gets the engine's refusal. A revalue of every company saves
its ``calibration`` like a full refresh, over the main tickers it lists and their own snapshots,
with no listing left out, since it builds no universe; one that names companies saves none, as a
scoped refresh.

``revalue_company`` values one company again inside its caller's transaction, for the write of a
moat class (spec 2026-11-19 8.6): the policy recorded, a ``revalue`` record naming the company's
main ticker, whichever of its tickers it is given (``RefreshRunning`` while a refresh runs), the
``moat`` stage, the company valued as the value stage values it, the ``quality`` stage, which
ranks only over a ranking on file, and the record finished ``done``. It makes no vendor call, runs
no backfill and reports no progress, and what it meets rises, so the caller's transaction rolls
back whole, the record with it.

A symbol's failure never stops the run: an exception from its fetch, assembly or valuation gives it
a refusal snapshot ("data fetch failed: <class>: <message>" or "valuation failed: <class>:
<message>", the keys scrubbed), marks it ``failed`` and is logged as a warning; it writes no
record of the Quality rank, so the company's row on file stays. The valuation of a listed-only
company that raises is the one exception: its row reads its method (above). A listed-only
company whose fetch fails reads the failure, as any company does. A company that holds a review has
it carried onto the refusal snapshot, its state as it was; one with an applied override and no
held review gets that refusal as its review (``reviews.review_refusal``); a listed-only company
gets neither (``store.companies.is_listed_only``), so no review rests on any snapshot of it. A
main ticker's refusal is copied to each linked ticker that holds a stored quote price, its review
with it, and each linked ticker is marked ``failed`` with the same reason; a linked ticker's own
failure writes no snapshot and marks its item alone. A failure logs nothing: its price is a stored
quote or a quote the run fetched, and a day without a valued snapshot has no multiples to log.

The run stops early on two events. A cancel is read before each symbol starts, in both stages; the
symbols in flight finish and the run ends ``cancelled``, with no further stage: a fetched symbol
keeps its stored responses, which the next full run reuses within ``reuse_hours`` (a scoped one
fetches every call again), and a valued one its snapshot. So a full refresh cancelled while it
fetches saves no deciles and values nothing, and the next one, a new record over a universe built
again, fetches only the companies not fetched within ``reuse_hours``: it continues. A cancel that
lands while the deciles are computed still saves them (they rank the whole universe); the value
stage then values nothing. The ``rates`` stage reads a cancel before each currency, and the run
then ends ``cancelled`` as after a cancel in the fetch stage. An HTTP 429
(``FetchOutcome.rate_limited``) ends the fetching as a cancel does; the symbol it hit gets the
refusal "data fetch incomplete: rate limited" and is
``failed`` (spec 6.2: a failed fetch gets a row), the symbols never reached stay ``pending`` with
no snapshot, the symbols fetched are still valued (on the stored deciles: a full refresh saves
none), the stage ``quality`` follows unless a cancel stopped that value stage, and the run ends
``failed`` with "rate limited by <provider>: stopped after <n> companies", n counting the symbols
fetched or failed; the backfill runs before that value stage too. A 429 in the ``rates`` stage
ends the run the same way, naming FMP, every symbol fetched still valued. An exception outside a
symbol's work ends the run ``failed`` with its class and message, and is raised again.

Why daemon threads: an exception in the fetch stage (a second Ctrl-C in the command) must not wait
for the fetches in flight, which on a stalled vendor run to minutes (29 FMP calls, each up to
``deadline_s`` and longer by its waits in the limiter). The run gives them up at once: their
symbols go back to ``pending``, the run ends ``failed`` and the exception propagates.
A ``ThreadPoolExecutor``'s workers are joined when the interpreter exits, even after
``shutdown(wait=False)``, and ending the command with ``os._exit`` would skip its own cleanup (the
signal handler, the clients, the output); a daemon thread is simply not joined. What a given-up
fetch still stores is a response like any other, reused by the next full run; ``fetches_in_flight``
counts the fetch threads not ended, so a long-lived caller (the server's worker) can wait for them
before it starts another run.

A price refresh takes no symbols; ``run_price.PriceRefresh`` runs its stages (``quotes``, ``fx``,
``reprice``, ``done``) on the run's connection, and its module docstring says how. It values
nothing, so it runs no backfill, loads no moat table and makes no ranking. Neither it nor a
revalue runs a ``rates`` stage.

The record carries the policy's version and its settings hash (spec 2026-11-04, 8.4): the run
values under the policy it was built with, the effective one its caller read when it started.

``on_progress`` gets a ``Progress`` at each stage change and after each symbol, and ``on_started``
the refresh id once the record exists; both run on the thread that called ``run``. ``close`` closes
the clients the run was built with; the server's worker calls it before its next run.
"""

import logging
import queue
import sqlite3
import threading
from collections import Counter, deque
from collections.abc import Callable, Collection, Mapping, Sequence
from contextlib import closing
from dataclasses import dataclass, replace
from datetime import date, datetime
from functools import partial
from typing import Any, Literal

from fairband.config import MissingKey
from fairband.engine import METHOD_VERSION
from fairband.engine.classifier import Deciles
from fairband.engine.route import NO_METHOD, refusal_result, value_company
from fairband.engine.types import PHASE_NUMBER
from fairband.policy import Policy
from fairband.policy.moat import MoatTable, load_moat_table
from fairband.policy.tax import TaxTable
from fairband.refresh.backfill import backfill_statement_facts
from fairband.refresh.copies import NO_PRICE, company_symbols, copy_snapshot
from fairband.refresh.deciles import deciles_for_universe
from fairband.refresh.fetch import CLASS_CALLS, PROFILE, FetchOutcome, fetch_company
from fairband.refresh.inputs import build_inputs, latest_price
from fairband.refresh.quality import company_record, rank_universe
from fairband.refresh.rates import currencies_of, fetch_rates
from fairband.refresh.reviews import follow_snapshot, review_refusal
from fairband.refresh.run_price import PriceRefresh, rate_limited
from fairband.refresh.universe import (
    SHARE_CLASS,
    Listing,
    class_groups,
    list_universe,
    record_universe,
    unplaced,
)
from fairband.store.companies import is_listed_only, latest_companies
from fairband.store.db import transaction
from fairband.store.moat import load_moat_file
from fairband.store.multiples import log_snapshot
from fairband.store.policy import record_policy
from fairband.store.quality import save_record
from fairband.store.refreshes import (
    Finished,
    create_refresh,
    finish_refresh,
    items,
    latest_deciles,
    save_deciles,
    set_stage,
    upsert_item,
)
from fairband.store.snapshots import (
    SnapshotRow,
    insert_snapshot,
    latest_snapshots,
    refresh_snapshots,
)
from fairband.store.tickers import hidden_tickers, linked_tickers, main_ticker
from fairband.vendors.fmp import Fmp
from fairband.vendors.scrub import scrub

logger = logging.getLogger("fairband.refresh")

type Kind = Literal["full", "price", "scoped", "revalue"]
type _Result = tuple[str, FetchOutcome | BaseException]  # a symbol's fetch, as its thread ended
type _Finish = tuple[Finished, str | None, dict[str, Any] | None]  # status, message, calibration

KINDS: tuple[Kind, ...] = ("full", "price", "scoped", "revalue")
UNCLASSIFIED = "unclassified"  # the calibration's name for a company without a phase
NO_COMPANY_ADMITTED = "universe admitted no company"
NO_COMPANY_RANKED = "deciles rank no company"
_FMP = "FMP"  # the provider a 429 names: every call a refresh makes is FMP's
_RATE_LIMITED = "data fetch incomplete: rate limited"
# The refusals the refresh writes for a company it failed (``_fail``), by the text they start
# with: a fetch that failed (the fetch's error, or what the fetch raised), one a 429 stopped
# (``_RATE_LIMITED``) and a valuation that raised. A listed-only company shows them as any company
# does (``web.listed_only.as_shown``), and the page's ``controls.js`` names the same three.
FAILED_HEADS = ("data fetch failed", "data fetch incomplete", "valuation failed")
# A linked ticker's item where a 429 stopped the fetch before its main ticker (spec 2026-12-02
# share classes, 5.6).
MAIN_NOT_FETCHED = "main ticker {main} not fetched"


@dataclass(frozen=True)
class Progress:
    """Where a refresh is. ``done``, ``failed`` and ``remaining`` count the current stage's
    symbols and add up to them: finished, failed, and the rest, those in flight among them.
    ``current`` is a symbol in flight (the first started), else ``None``. The ``done`` stage
    carries the run's totals: symbols valued, symbols failed in either stage, none remaining."""

    refresh_id: int
    stage: str
    done: int
    failed: int
    remaining: int
    current: str | None


@dataclass(frozen=True)
class _Fetched:
    """What the fetch stage left: the symbols fetched, how many failed, and the provider whose
    HTTP 429 stopped it, if one did."""

    symbols: tuple[str, ...]
    failed: int
    limited_by: str | None


class Refresh:
    """One refresh run (see the module docstring). ``conn_factory`` opens a connection to the
    store: ``run`` opens one for itself and each fetch one of its own. ``secrets`` are the vendor
    keys, scrubbed from what the fetch stores and from every message the run writes. ``close``
    closes the run's clients, when its caller hands it the clients to close. ``moat`` is the moat
    table the run's value stage loads first; without one, the run reads the packaged file."""

    def __init__(
        self,
        conn_factory: Callable[[], sqlite3.Connection],
        fmp: Fmp | None,
        policy: Policy,
        tax: TaxTable,
        clock: Callable[[], datetime],
        cancel: threading.Event,
        on_progress: Callable[[Progress], None] | None = None,
        secrets: Sequence[str] = (),
        close: Callable[[], None] | None = None,
        moat: MoatTable | None = None,
    ) -> None:
        self._conn_factory = conn_factory
        self._fmp = fmp
        self._policy = policy
        self._tax = tax
        self._clock = clock
        self._cancel = cancel
        self._on_progress = on_progress
        self._secrets = tuple(secrets)
        self._close = close
        self._moat = load_moat_table() if moat is None else moat
        self._in_flight = 0
        self._in_flight_lock = threading.Lock()

    def run(
        self,
        kind: Kind,
        symbols: Sequence[str] | None = None,
        on_started: Callable[[int], None] | None = None,
    ) -> int:
        """Run a refresh of ``kind`` and return its id. Raises ``ValueError`` without an FMP
        client for a kind that fetches (all but a revalue), with ``MissingKey``'s text, for a
        scoped refresh without symbols, and for a full or a price refresh with them, all before any
        work. A revalue values the symbols it is given, or every company without them."""
        fmp = self._fmp
        if kind != "revalue" and fmp is None:
            raise ValueError(str(MissingKey("fmp")))
        names: list[str] | None = None
        if kind in ("scoped", "revalue"):
            if kind == "scoped" and not symbols:
                raise ValueError("a scoped refresh needs symbols")
            names = list(dict.fromkeys(symbols)) if symbols else None
        elif symbols:
            raise ValueError(f"a {kind} refresh takes no symbols")
        with closing(self._conn_factory()) as conn:
            record_policy(conn, self._policy, self._clock())
            refresh_id = create_refresh(
                conn,
                kind,
                names,
                self._policy.version,
                METHOD_VERSION,
                self._clock(),
                self._policy.settings_hash,
            )
            try:
                if on_started is not None:
                    on_started(refresh_id)
                if kind == "revalue":
                    status, message, counts = self._revalue(conn, refresh_id, names)
                else:
                    assert fmp is not None  # refused above, before the record
                    if kind == "price":
                        status, message, counts = self._price(conn, fmp, refresh_id)
                    elif names is None:
                        status, message, counts = self._full(conn, fmp, refresh_id)
                    else:
                        status, message, counts = self._scoped(conn, fmp, refresh_id, names)
            except BaseException as exc:
                finish_refresh(conn, refresh_id, "failed", self._clock(), self.describe(exc))
                raise
            finish_refresh(conn, refresh_id, status, self._clock(), message, counts)
        return refresh_id

    def close(self) -> None:
        """Close the clients the run was built with, once; nothing when it was given none to
        close. The caller closes them only once the run and its fetches have ended."""
        close, self._close = self._close, None
        if close is not None:
            close()

    def fetches_in_flight(self) -> int:
        """The fetch threads not ended yet, those a stopped run gave up among them."""
        with self._in_flight_lock:
            return self._in_flight

    def describe(self, exc: BaseException) -> str:
        """``<class>: <message>``, or the class alone, with the keys scrubbed."""
        text = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
        return scrub(text, self._secrets)

    def _full(self, conn: sqlite3.Connection, fmp: Fmp, refresh_id: int) -> _Finish:
        """The stages of a full refresh; the status, message and calibration to finish it with."""
        self._stage(conn, refresh_id, "universe", 0)
        listing = list_universe(conn, fmp, self._policy, self._clock(), self._secrets)
        classes = self._classes_stage(conn, fmp, refresh_id, listing)
        if classes.limited_by is not None:
            return "failed", rate_limited(classes.limited_by, 0), None
        if self._cancel.is_set():
            return "cancelled", None, None
        set_stage(conn, refresh_id, "universe")
        universe = record_universe(conn, listing, self._policy, refresh_id)
        symbols = universe.admitted
        self._report(refresh_id, "universe", len(symbols), 0)
        if not symbols:
            return "failed", NO_COMPANY_ADMITTED, None
        fetched = self._fetch_pending(conn, fmp, refresh_id, symbols)
        fetched = self._rates(conn, fmp, refresh_id, fetched, force=False)
        stopped = self._stopped(conn, refresh_id, fetched)
        if stopped is not None:
            return stopped
        # each company the mechanical method values, once (spec 2026-12-02 share classes, 5.9;
        # spec 2026-12-30 listed-only companies, 5.3)
        ranked = universe.mechanical_mains
        self._stage(conn, refresh_id, "deciles", len(ranked))
        deciles = deciles_for_universe(conn, ranked, refresh_id)
        if deciles.n_growth == 0:
            return "failed", NO_COMPANY_RANKED, None
        save_deciles(conn, refresh_id, deciles, self._clock())
        self._report(refresh_id, "deciles", len(ranked), 0)
        self._backfill(conn, refresh_id)
        listed = self._skip_hidden(conn, refresh_id, fetched.symbols)
        valued = self._value_stage(conn, refresh_id, listed)
        if valued is None:
            return "cancelled", None, None
        self._quality_stage(conn, refresh_id, always=True)
        self._done(conn, refresh_id, valued, fetched.failed + len(listed) - valued)
        snapshots = refresh_snapshots(conn, refresh_id)
        # the listed-only companies, by their universe rows (spec 2026-12-30 listed-only
        # companies, 5.5): the main tickers the mechanical method does not value
        listed_only = set(universe.mains) - set(universe.mechanical_mains)
        return "done", None, calibration(universe.mains, universe.excluded, snapshots, listed_only)

    def _price(self, conn: sqlite3.Connection, fmp: Fmp, refresh_id: int) -> _Finish:
        """The stages of a price refresh (``run_price``)."""
        report = partial(self._report, refresh_id)
        return PriceRefresh(
            conn,
            fmp,
            refresh_id,
            self._policy,
            self._clock,
            self._cancel,
            self.describe,
            self._secrets,
            report,
        ).run()

    def _scoped(
        self, conn: sqlite3.Connection, fmp: Fmp, refresh_id: int, names: list[str]
    ) -> _Finish:
        """The stages of a scoped refresh of the companies ``names`` names by any of their
        tickers (module docstring); the status and message to finish it with. Its fetch and its
        rates make every call again, whatever the reuse window (``force``). The symbols fetched
        are named again (``company_symbols``) before the value stage, since a fetch can place a
        ticker in another company on file: a ticker so hidden is ``skipped``, "share class", and
        its company is valued in its place, through its main ticker, on the facts the store holds
        where the refresh did not list that main ticker. A symbol whose item reads ``failed``, its
        own fetch's failure or its main ticker's, is not valued, and keeps its item."""
        symbols = company_symbols(conn, names)
        self._skip_hidden(conn, refresh_id, names)
        fetched = self._fetch_pending(conn, fmp, refresh_id, symbols, force=True)
        fetched = self._rates(conn, fmp, refresh_id, fetched, force=True)
        stopped = self._stopped(conn, refresh_id, fetched)
        if stopped is not None:
            return stopped
        self._backfill(conn, refresh_id)
        failed = {item.symbol for item in items(conn, refresh_id) if item.status == "failed"}
        self._skip_hidden(conn, refresh_id, fetched.symbols)
        named = tuple(s for s in company_symbols(conn, fetched.symbols) if s not in failed)
        valued = self._value_stage(conn, refresh_id, named)
        if valued is None:
            return "cancelled", None, None
        self._quality_stage(conn, refresh_id, always=False)
        hidden = hidden_tickers(conn)
        reached = {s for s in (*symbols, *named) if s not in hidden}
        self._done(conn, refresh_id, valued, len(reached) - valued)
        return "done", None, None

    def _revalue(
        self, conn: sqlite3.Connection, refresh_id: int, names: Sequence[str] | None
    ) -> _Finish:
        """The stages of a revalue of the companies ``names`` names, or of every company without
        them; the status, message and calibration to finish it with. A hidden ticker named is
        ``skipped``, "share class", and its company is valued in its place
        (``company_symbols``); without names the list holds no hidden ticker
        (``_revalue_symbols``)."""
        symbols = _revalue_symbols(conn) if names is None else company_symbols(conn, names)
        self._list_pending(conn, refresh_id, symbols)
        if names is not None:
            self._skip_hidden(conn, refresh_id, names)
        self._backfill(conn, refresh_id)
        valued = self._value_stage(conn, refresh_id, symbols)
        if valued is None:
            return "cancelled", None, None
        self._quality_stage(conn, refresh_id, always=names is None)
        # The store's facts stand in for a fetch: every company counts as fetched.
        self._done(conn, refresh_id, valued, len(symbols) - valued)
        if names is not None:
            return "done", None, None
        mains = [symbol for symbol in symbols if main_ticker(conn, symbol) == symbol]
        snapshots = refresh_snapshots(conn, refresh_id)
        # the listed-only companies, by the latest universe's rows (spec 2026-12-30 listed-only
        # companies, 5.5)
        universe = latest_companies(conn, mains_only=True)
        listed_only = {row.symbol for row in universe if row.listed_only}
        return "done", None, calibration(mains, {}, snapshots, listed_only)

    def _fetch_pending(
        self,
        conn: sqlite3.Connection,
        fmp: Fmp,
        refresh_id: int,
        symbols: Sequence[str],
        force: bool = False,
    ) -> _Fetched:
        """List each symbol ``pending``, then fetch them, each call made again with ``force``."""
        self._list_pending(conn, refresh_id, symbols)
        return self._fetch_stage(conn, fmp, refresh_id, symbols, force)

    def _list_pending(
        self, conn: sqlite3.Connection, refresh_id: int, symbols: Sequence[str]
    ) -> None:
        with transaction(conn):
            for symbol in symbols:
                upsert_item(conn, refresh_id, symbol, "pending", None, self._clock())

    def _skip_hidden(
        self, conn: sqlite3.Connection, refresh_id: int, names: Sequence[str]
    ) -> tuple[str, ...]:
        """Mark each of ``names`` that is a hidden ticker (``hidden_tickers``) ``skipped``, "share
        class": its company is valued through its main ticker, and it is not. The others, in
        order."""
        with transaction(conn, immediate=True):
            hidden = hidden_tickers(conn)
            for name in names:
                if name in hidden:
                    upsert_item(conn, refresh_id, name, "skipped", SHARE_CLASS, self._clock())
        return tuple(name for name in names if name not in hidden)

    def _rates(
        self, conn: sqlite3.Connection, fmp: Fmp, refresh_id: int, fetched: _Fetched, force: bool
    ) -> _Fetched:
        """The ``rates`` stage: the pair of each reporting currency of the symbols fetched, one
        currency at a time, each call made again with ``force``. It runs only when the fetch stage
        ran to its end; it stops at a cancel, read before each currency, and at a 429, after which
        what it returns names FMP as the provider that stopped the run (``_stopped``)."""
        if fetched.limited_by is not None or self._cancel.is_set():
            return fetched
        currencies = currencies_of(conn, fetched.symbols)
        self._stage(conn, refresh_id, "rates", len(currencies))
        done = failed = 0
        for currency in currencies:
            if self._cancel.is_set():
                break
            outcome = fetch_rates(
                conn, fmp, [currency], self._policy, self._clock(), self._secrets, force
            )
            done += len(outcome.fetched)
            failed += len(outcome.failed)
            self._report(refresh_id, "rates", done, failed, len(currencies) - done - failed)
            if outcome.rate_limited:
                return replace(fetched, limited_by=_FMP)
        return fetched

    def _stopped(
        self, conn: sqlite3.Connection, refresh_id: int, fetched: _Fetched
    ) -> _Finish | None:
        """How the run ends when the fetch stage stopped early, else ``None``: after a 429 the
        symbols fetched are valued, the stage ``quality`` ranks over a ranking on file unless a
        cancel stopped the value stage, and the run fails; after a cancel it is cancelled."""
        if fetched.limited_by is not None:
            self._backfill(conn, refresh_id)
            listed = self._skip_hidden(conn, refresh_id, fetched.symbols)
            if self._value_stage(conn, refresh_id, listed) is not None:
                self._quality_stage(conn, refresh_id, always=False)
            reached = len(fetched.symbols) + fetched.failed
            return "failed", rate_limited(fetched.limited_by, reached), None
        if self._cancel.is_set():
            return "cancelled", None, None
        return None

    def _done(self, conn: sqlite3.Connection, refresh_id: int, valued: int, failed: int) -> None:
        """The ``done`` stage: the symbols valued, and those that failed, a ticker skipped as a
        share class in neither."""
        set_stage(conn, refresh_id, "done")
        self._report(refresh_id, "done", valued, failed)

    def _classes_stage(
        self, conn: sqlite3.Connection, fmp: Fmp, refresh_id: int, listing: Listing
    ) -> _Fetched:
        """The ``classes`` stage (module docstring): the profiles of ``unplaced``, then the
        profiles and the annual income statements of ``class_groups``; what the second pass left,
        or the first where a 429 or a cancel stopped it."""
        first = self._fetch_stage(conn, fmp, refresh_id, unplaced(conn, listing), False, PROFILE)
        if first.limited_by is not None or self._cancel.is_set():
            return first
        groups = class_groups(conn, listing)
        return self._fetch_stage(conn, fmp, refresh_id, groups, False, CLASS_CALLS)

    def _fetch_stage(
        self,
        conn: sqlite3.Connection,
        fmp: Fmp,
        refresh_id: int,
        symbols: Sequence[str],
        force: bool,
        only: frozenset[str] | None = None,
    ) -> _Fetched:
        """Fetch ``symbols`` until all are fetched, a cancel or a 429, each call made again with
        ``force``. An exception here gives up the fetches in flight and puts their symbols back to
        ``pending`` before it propagates.

        With ``only``, the stage is ``classes``: each fetch asks the endpoints ``only`` names, no
        item and no refusal is written, and a symbol counts failed where one of its calls failed,
        its fetch raised or a 429 stopped it."""
        stage = "fetch" if only is None else "classes"
        self._stage(conn, refresh_id, stage, len(symbols))
        pace = fmp.limiter.totals()
        workers = self._policy.refresh.workers
        waiting = deque(symbols)
        running: list[str] = []  # in the order started
        finished: queue.Queue[_Result] = queue.Queue()
        fetched: list[str] = []
        failed = 0
        limited_by: str | None = None
        try:
            while True:
                while waiting and len(running) < workers:
                    if limited_by is not None or self._cancel.is_set():
                        break
                    symbol = waiting.popleft()
                    now = self._clock()
                    if only is None:
                        upsert_item(conn, refresh_id, symbol, "fetching", None, now)
                    self._start_fetch(fmp, symbol, now, finished, force, only)
                    running.append(symbol)
                if not running:
                    break
                symbol, result = finished.get()
                running.remove(symbol)
                reason: str | None
                if isinstance(result, Exception):
                    reason = f"data fetch failed: {self.describe(result)}"
                elif isinstance(result, BaseException):
                    raise result  # not the symbol's failure: SystemExit and the like
                elif result.rate_limited:
                    limited_by = _FMP
                    reason = _RATE_LIMITED
                elif only is None:
                    reason = result.error
                else:
                    reason = ", ".join(result.failed) or None
                if reason is None:
                    if only is None:
                        upsert_item(conn, refresh_id, symbol, "fetched", None, self._clock())
                    fetched.append(symbol)
                else:
                    if only is None:
                        self._fail(conn, refresh_id, symbol, reason)
                    failed += 1
                left = len(symbols) - len(fetched) - failed
                current = running[0] if running else None
                self._report(refresh_id, stage, len(fetched), failed, left, current)
        except BaseException:
            # It reads, then writes, while the given-up fetches still write: a deferred
            # transaction could not upgrade its read (SQLITE_BUSY at once, no busy wait), so it
            # takes the write lock first.
            with transaction(conn, immediate=True):
                for item in items(conn, refresh_id):
                    if item.status == "fetching":
                        upsert_item(conn, refresh_id, item.symbol, "pending", None, self._clock())
            raise
        if only is None:
            paced = fmp.limiter.totals().since(pace)
            logger.info(
                "FMP pace: waited %.1f s over %d calls, %d holds",
                paced.waited_s,
                paced.calls,
                paced.holds,
            )
        return _Fetched(tuple(fetched), failed, limited_by)

    def _start_fetch(
        self,
        fmp: Fmp,
        symbol: str,
        now: datetime,
        finished: queue.Queue[_Result],
        force: bool,
        only: frozenset[str] | None = None,
    ) -> None:
        """Fetch ``symbol`` on a daemon thread of its own (module docstring), with a connection
        of its own, each call made again with ``force``, the endpoints ``only`` names alone where
        it is given; the outcome, or what the fetch raised, goes to ``finished``."""

        def fetch() -> None:
            try:
                with closing(self._conn_factory()) as conn:
                    outcome = fetch_company(
                        conn, fmp, symbol, self._policy, now, self._secrets, force, only
                    )
            except BaseException as exc:  # noqa: BLE001 - handed to the run, which decides
                finished.put((symbol, exc))
            else:
                finished.put((symbol, outcome))
            finally:
                with self._in_flight_lock:
                    self._in_flight -= 1

        with self._in_flight_lock:
            self._in_flight += 1
        threading.Thread(target=fetch, name=f"fairband-fetch {symbol}", daemon=True).start()

    def _backfill(self, conn: sqlite3.Connection, refresh_id: int) -> None:
        """The ``backfill`` stage: the statement facts missing from the stored responses."""
        self._stage(conn, refresh_id, "backfill", 0)
        backfill_statement_facts(conn, self._clock())

    def _value_stage(
        self, conn: sqlite3.Connection, refresh_id: int, symbols: Sequence[str]
    ) -> int | None:
        """The ``moat`` stage, then value the companies of ``symbols`` one at a time, each through
        its main ticker (module docstring); the number of ``symbols`` valued, a linked ticker
        counted as its main ticker is, or ``None`` when a cancel stopped the stage. A listed-only
        company whose valuation raises is written its refusal all the same (``_list_only``) and
        counts as valued."""
        self._stage(conn, refresh_id, "moat", 0)
        load_moat_file(conn, self._moat, self._clock())
        self._stage(conn, refresh_id, "value", len(symbols))
        deciles = latest_deciles(conn)
        today = self._clock().date()
        valued = failed = 0
        for main, tickers in _by_main(conn, symbols).items():
            if self._cancel.is_set():
                return None
            if main not in tickers:
                self._failed_with(conn, refresh_id, main, tickers)
                failed += len(tickers)
                continue
            try:
                _value_symbol(
                    conn, refresh_id, main, self._policy, self._tax, deciles, today, self._clock
                )
            except Exception as exc:  # noqa: BLE001 - a symbol's failure is its own
                if is_listed_only(conn, main):
                    self._list_only(conn, refresh_id, main, self.describe(exc))
                    valued += len(tickers)
                else:
                    self._fail(conn, refresh_id, main, f"valuation failed: {self.describe(exc)}")
                    failed += len(tickers)
            else:
                valued += len(tickers)
            left = len(symbols) - valued - failed
            self._report(refresh_id, "value", valued, failed, left)
        return valued

    def _quality_stage(self, conn: sqlite3.Connection, refresh_id: int, *, always: bool) -> None:
        """The ``quality`` stage: the latest universe's companies ranked on their records, with
        ``always`` whatever is on file, else only over a ranking on file (``rank_universe``)."""
        self._stage(conn, refresh_id, "quality", 0)
        rank_universe(conn, self._policy, refresh_id, self._clock(), always=always)

    def _failed_with(
        self, conn: sqlite3.Connection, refresh_id: int, main: str, tickers: Sequence[str]
    ) -> None:
        """Mark ``tickers``, those of ``main``'s company the value stage lists, ``failed``: with
        ``main``'s reason where its fetch failed earlier in the refresh, its refusal and its copies
        standing, so a linked ticker whose own fetch ended after that failure reads it too; else,
        where a 429 stopped the fetch before it reached ``main``, ``MAIN_NOT_FETCHED``."""
        with transaction(conn, immediate=True):
            found = (i for i in items(conn, refresh_id) if i.symbol == main)
            reason = next((i.error for i in found if i.status == "failed"), None)
            reason = reason or MAIN_NOT_FETCHED.format(main=main)
            for symbol in tickers:
                upsert_item(conn, refresh_id, symbol, "failed", reason, self._clock())

    def _fail(self, conn: sqlite3.Connection, refresh_id: int, symbol: str, reason: str) -> None:
        """Give ``symbol`` a refusal snapshot of ``reason`` with the price the store holds, and
        mark it failed. A main ticker's refusal, or one of a ticker with no row, is copied to each
        linked ticker that holds a stored quote price, its review with it, and each linked ticker
        is marked failed with the same reason; a linked or hidden ticker gets no snapshot, and its
        item alone is marked. A listed-only company's refusal (``is_listed_only``) gets no review:
        the held review is not carried onto it, the refusal is not written as its review, and no
        copy of either is written on a linked ticker, so what the company held stays on file,
        unread (spec 2026-12-30 listed-only companies, 5.5 and 5.7)."""
        logger.warning("%s: %s", symbol, reason)
        today = self._clock().date()
        with transaction(conn, immediate=True):
            if main_ticker(conn, symbol) != symbol:
                upsert_item(conn, refresh_id, symbol, "failed", reason, self._clock())
                return
            price, price_date = latest_price(conn, symbol)
            result = refusal_result(
                symbol, reason, self._policy, today, price=price, price_date=price_date
            )
            snapshot_id = insert_snapshot(conn, result, refresh_id, clock=self._clock)
            copy_snapshot(
                conn, result, snapshot_id, refresh_id, self._policy, today, self._clock, log=False
            )
            if not is_listed_only(conn, symbol):
                review_refusal(conn, result, snapshot_id, self._policy, refresh_id, self._clock)
            for ticker in (symbol, *linked_tickers(conn, symbol)):
                upsert_item(conn, refresh_id, ticker, "failed", reason, self._clock())

    def _list_only(self, conn: sqlite3.Connection, refresh_id: int, main: str, reason: str) -> None:
        """Give ``main``, the main ticker of a listed-only company whose valuation raised
        ``reason``, the bare refusal ``NO_METHOD`` with the price the store holds, in one
        transaction with its copies, which log no multiples, as a failure's do not, and mark it
        ``valued``, each linked ticker as ``_mark_copies`` does (spec 2026-12-30 listed-only
        companies, 5.5): the row reads its method, never "valuation failed", and a warning names
        the fault. As in ``_value_symbol``, no record and no review is written."""
        logger.warning("%s: listed only, assembly failed: %s", main, reason)
        today = self._clock().date()
        with transaction(conn, immediate=True):
            price, price_date = latest_price(conn, main)
            result = refusal_result(
                main, NO_METHOD, self._policy, today, price=price, price_date=price_date
            )
            snapshot_id = insert_snapshot(conn, result, refresh_id, clock=self._clock)
            copies = copy_snapshot(
                conn, result, snapshot_id, refresh_id, self._policy, today, self._clock, log=False
            )
            upsert_item(conn, refresh_id, main, "valued", None, self._clock())
            _mark_copies(conn, refresh_id, main, copies, self._clock)

    def _stage(self, conn: sqlite3.Connection, refresh_id: int, stage: str, total: int) -> None:
        set_stage(conn, refresh_id, stage)
        self._report(refresh_id, stage, 0, 0, total)

    def _report(
        self,
        refresh_id: int,
        stage: str,
        done: int,
        failed: int,
        remaining: int = 0,
        current: str | None = None,
    ) -> None:
        if self._on_progress is not None:
            self._on_progress(Progress(refresh_id, stage, done, failed, remaining, current))


def revalue_company(
    conn: sqlite3.Connection,
    symbol: str,
    policy: Policy,
    tax: TaxTable,
    moat: MoatTable,
    clock: Callable[[], datetime],
    *,
    made: bool = False,
) -> int:
    """Value ``symbol``'s company again inside the caller's transaction, or one of its own without
    one, and return the snapshot's id (module docstring; spec 2026-11-19 8.6): the policy
    recorded, a ``revalue`` record naming the company's main ticker (``main_ticker``), the
    ``moat`` stage loading ``moat``, the main ticker valued on the latest stored deciles as the
    value stage values it, its copies written, and the record finished ``done``. With ``made``,
    the moat class's write, the review the follow writes is a made one, which the company holds
    (spec 2026-11-23 held reviewed value, 5.1). ``RefreshRunning`` while a refresh runs; any other
    exception rises as it comes."""
    with transaction(conn, immediate=True):
        symbol = main_ticker(conn, symbol)
        record_policy(conn, policy, clock())
        refresh_id = create_refresh(
            conn,
            "revalue",
            [symbol],
            policy.version,
            METHOD_VERSION,
            clock(),
            policy.settings_hash,
        )
        set_stage(conn, refresh_id, "moat")
        load_moat_file(conn, moat, clock())
        set_stage(conn, refresh_id, "value")
        deciles = latest_deciles(conn)
        today = clock().date()
        snapshot_id = _value_symbol(
            conn, refresh_id, symbol, policy, tax, deciles, today, clock, made=made
        )
        set_stage(conn, refresh_id, "quality")
        rank_universe(conn, policy, refresh_id, clock(), always=False)
        set_stage(conn, refresh_id, "done")
        finish_refresh(conn, refresh_id, "done", clock())
    return snapshot_id


def _value_symbol(
    conn: sqlite3.Connection,
    refresh_id: int,
    symbol: str,
    policy: Policy,
    tax: TaxTable,
    deciles: Deciles | None,
    today: date,
    clock: Callable[[], datetime],
    *,
    made: bool = False,
) -> int:
    """Value ``symbol``, a main ticker or a ticker with no row, on the facts the store holds and
    ``deciles``, and read its company's record of the Quality rank (``quality.company_record``),
    then, in one transaction (the caller's when there is one), write its snapshot and the record
    under ``symbol`` (``store.quality.save_record``), log its multiples, write each linked
    ticker's copy (``copies.copy_snapshot``), follow it (a reading and the held review carried;
    with ``made`` a made review, ``reviews.follow_snapshot``), each review copied to the linked
    tickers, and mark the symbol ``valued``, and each linked ticker as ``_mark_copies`` does; the
    snapshot's id. A refusal writes the record too; what raises writes nothing. A listed-only
    company, whose inputs name no method, has its refusal ``NO_METHOD`` written as any snapshot
    is, but no record read or written and no follow, so its held review and its overrides stay on
    file, unread, and no review rests on the snapshot (spec 2026-12-30 listed-only companies,
    5.5)."""
    inputs = build_inputs(conn, symbol, policy, tax, today, deciles)
    listed_only = inputs.valued_by is None
    record = None if listed_only else company_record(conn, symbol, inputs)
    result = value_company(inputs, deciles, policy, today)
    with transaction(conn, immediate=True):
        snapshot_id = insert_snapshot(conn, result, refresh_id, clock=clock)
        if record is not None:
            save_record(conn, symbol, record, refresh_id, clock())
        log_snapshot(conn, result, snapshot_id, refresh_id, clock())
        copies = copy_snapshot(conn, result, snapshot_id, refresh_id, policy, today, clock)
        if not listed_only:
            follow_snapshot(
                conn,
                inputs,
                result,
                snapshot_id,
                deciles,
                policy,
                today,
                refresh_id,
                clock,
                made=made,
            )
        upsert_item(conn, refresh_id, symbol, "valued", None, clock())
        _mark_copies(conn, refresh_id, symbol, copies, clock)
    return snapshot_id


def _mark_copies(
    conn: sqlite3.Connection,
    refresh_id: int,
    symbol: str,
    copies: Mapping[str, int],
    clock: Callable[[], datetime],
) -> None:
    """Mark each linked ticker of ``symbol``'s company ``valued`` where it holds a copy of this
    refresh (``copies``), else ``failed``, ``NO_PRICE``, unless its item already reads
    ``failed``."""
    failed: set[str] | None = None
    for linked in linked_tickers(conn, symbol):
        if linked in copies:
            upsert_item(conn, refresh_id, linked, "valued", None, clock())
            continue
        if failed is None:
            failed = {item.symbol for item in items(conn, refresh_id) if item.status == "failed"}
        if linked not in failed:
            upsert_item(conn, refresh_id, linked, "failed", NO_PRICE, clock())


def _by_main(conn: sqlite3.Connection, symbols: Sequence[str]) -> dict[str, list[str]]:
    """``symbols`` by the main ticker of each one's company (``main_ticker``), in the order each
    company is first met: the value stage values each company once."""
    companies: dict[str, list[str]] = {}
    for symbol in symbols:
        companies.setdefault(main_ticker(conn, symbol), []).append(symbol)
    return companies


def _revalue_symbols(conn: sqlite3.Connection) -> tuple[str, ...]:
    """The latest universe's admitted companies; before any universe, every company with a
    snapshot (as the price refresh takes them), the hidden tickers left out, in symbol order."""
    admitted = latest_companies(conn)
    if admitted or latest_companies(conn, eligible_only=False):
        return tuple(company.symbol for company in admitted)
    hidden = hidden_tickers(conn)
    return tuple(s.symbol for s in latest_snapshots(conn) if s.symbol not in hidden)


def calibration(
    admitted: Sequence[str],
    excluded: Mapping[str, int],
    snapshots: Sequence[SnapshotRow],
    listed: Collection[str],
) -> dict[str, Any]:
    """A full refresh's or a revalue's counts (goal 7) over the snapshots it wrote of its own, one
    per company of ``admitted``, the main tickers: a linked ticker's copy (``source_snapshot_id``)
    is left out, so each company counts once (spec 2026-12-02 share classes, 5.9). The counts:
    the companies, those with a value, the refusals by reason, the phases (``unclassified`` for
    none), the companies flagged by a classifier check (``design.md`` 5.8: a non-empty
    ``phase.checks``), each flag code's count over every flag, and how many companies the
    universe admitted and the listings it left out by reason (``excluded``; none for a revalue).
    ``listed`` holds the main tickers of the listed-only companies, told by their universe rows
    and not by their snapshots' refusals (spec 2026-12-30 listed-only companies, 5.5): each of
    ``admitted`` counts under ``listed_only``, and its snapshot in no other count, whatever its
    refusal reads, a failed fetch's among them; the companies are the admitted less those, and
    ``universe.admitted`` holds them all. Numbers only: the record stores it as JSON."""
    own = [snapshot for snapshot in snapshots if snapshot.source_snapshot_id is None]
    snapshots = [snapshot for snapshot in own if snapshot.symbol not in listed]
    listed_only = sum(1 for symbol in admitted if symbol in listed)
    phases = dict.fromkeys([*PHASE_NUMBER, UNCLASSIFIED], 0)
    refused: Counter[str] = Counter()
    flags: Counter[str] = Counter()
    for snapshot in snapshots:
        phases[snapshot.phase or UNCLASSIFIED] += 1
        if snapshot.refusal is not None:
            refused[snapshot.refusal] += 1
        flags.update(snapshot.flags)
    return {
        "total": len(admitted) - listed_only,
        "valued": sum(1 for snapshot in snapshots if snapshot.value is not None),
        "refused": dict(refused),
        "phases": phases,
        "flagged": sum(1 for snapshot in snapshots if snapshot.result.phase.checks),
        "flags": dict(flags),
        "listed_only": listed_only,
        "universe": {"admitted": len(admitted), "excluded": dict(excluded)},
    }
