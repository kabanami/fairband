"""The full refresh over the seven listings of ``fixture_universe`` and a migrated temporary
database that holds no universe yet: the universe, the fetch, the rates, the deciles, the values
and the calibration; the stops and the rerun that continues; the server's worker and the marking
of a refresh a stop left running.
"""

import json
import logging
import sqlite3
import threading
import time
from collections import Counter
from collections.abc import Callable
from contextlib import closing
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from fixture_classes import LINKED, WIDER, answer, serve_classes
from fixture_universe import (
    ADMITTED,
    LISTED_ONLY,
    MECHANICAL_MAINS,
    SCREENER,
    B,
    company,
    listing,
    reshaped,
)
from refresh_env import MOAT_CLASSES, Env, use_cli
from synthetic import SIX_LINES
from vendor_double import FIXTURES, FMP_KEY

from fairband import __main__ as cli
from fairband.config import DEFAULT_PORT, Settings
from fairband.engine import METHOD_VERSION
from fairband.engine.classifier import Deciles
from fairband.engine.route import NO_METHOD, CompanyInputs
from fairband.policy import RefreshPolicy
from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.refresh import clients as clients_module
from fairband.refresh import fetch as fetch_module
from fairband.refresh import run as run_module
from fairband.refresh.deciles import deciles_for_universe
from fairband.refresh.fetch import fetch_company
from fairband.refresh.run import Progress, Refresh
from fairband.refresh.worker import RefreshWorker
from fairband.store.companies import latest_companies, latest_company
from fairband.store.facts import FactRow, facts_for
from fairband.store.multiples import MultiplesRow, multiples_log_for
from fairband.store.policy import record_policy
from fairband.store.refreshes import (
    RefreshRunning,
    create_refresh,
    current_refresh,
    latest_deciles,
)
from fairband.vendors.http import VendorError, VendorHttp
from fairband.web.app import create_app

RATE_LIMITED = "data fetch incomplete: rate limited"
# NEWT is Young Growth: its peers list (ACME's, the symbol changed) names no mature company of the
# fixture universe, nor has its industry one, so the revenue-growth route has no target margin.
NO_TARGET = "no target margin: 0 mature peers"
# The fixture universe's calibration: ACME, AXLE, KRON and MILD valued, KRON in SEK, its statements
# reporting in it, with the flags of the synthetic company it is (spec 2026-11-10 7), and NEWT
# refused. FIRB, a bank, is listed only under policy v21: the engine refuses it "no method for this
# industry", and the calibration counts it apart, under ``listed_only`` alone (spec 2026-12-30
# listed-only companies, 5.5), so every other count is the one of the five companies the
# mechanical method values. Every company carries a flag (the synthetic company has no leases on
# its balance sheet, among others), but only NEWT (growth word, free cash flow) is flagged by a
# classifier check: ACME's and AXLE's margin directions read Stable, which points to no phase
# (method 0.9). NEWT's refusal for its target margin keeps the flags of its revenue path (the annual
# consensus has no revenue for a path year, so the path holds), of its capital build, and of the
# industry fallback for its peers.
CALIBRATION = {
    "total": 5,
    "valued": 4,
    "refused": {NO_TARGET: 1},
    "phases": {
        "Start-up": 0,
        "Young Growth": 1,
        "High Growth": 0,
        "Mature Growth": 3,
        "Mature Stable": 1,
        "Decline": 0,
        "unclassified": 0,
    },
    "flagged": 1,
    "flags": {
        "fcf-sign": 1,
        "growth-word-disagrees": 1,
        "leases-not-on-balance-sheet": 5,
        "line-not-presented:current_lease_liability": 5,
        "line-not-presented:goodwill": 5,
        "line-not-presented:lease_rou_asset": 5,
        "path-held": 1,
        "path-on-eps": 3,
        "peers-from-industry": 1,
        "sbc-basis-unknown": 3,
        "value-spread": 3,
    },
    "listed_only": 1,
    "universe": {
        "admitted": 6,
        "excluded": {
            "industry": 0,
            "name pattern": 0,
            "symbol pattern": 0,
            "manual exclusion": 0,
            "share class": 0,
            "skipped": 1,
        },
    },
}


def deciles(env: Env) -> Deciles | None:
    with closing(env.connect()) as conn:
        return latest_deciles(conn)


def universe(env: Env) -> dict[str, tuple[int, bool]]:
    """The latest universe: each listing recorded, with its refresh and whether it is admitted."""
    with closing(env.connect()) as conn:
        rows = latest_companies(conn, eligible_only=False)
    return {c.symbol: (c.refresh_id, c.eligible) for c in rows}


def test_full_refresh_builds_universe_deciles_and_values(env_fixture_universe: Env) -> None:
    env = env_fixture_universe
    refresh_id = env.refresh().run("full")
    row = env.last()
    assert (row.id, row.kind, row.symbols, row.status, row.stage, row.message) == (
        refresh_id,
        "full",
        None,
        "done",
        "done",
        None,
    )
    assert universe(env) == {
        "ACME": (refresh_id, True),
        "AXLE": (refresh_id, True),
        "FIRB": (refresh_id, True),
        "KRON": (refresh_id, True),
        "MILD": (refresh_id, True),
        "NEWT": (refresh_id, True),
    }
    saved = deciles(env)
    assert saved is not None
    # Every company the mechanical method values ranks on growth (FIRB, listed only, is left out);
    # NEWT's negative margin keeps it off the margin slope.
    assert (saved.refresh_id, saved.n_growth, saved.n_margin) == (refresh_id, 5, 4)

    assert env.items(refresh_id) == [(symbol, "valued", None) for symbol in ADMITTED]
    snapshots = {symbol: env.snapshot(symbol) for symbol in ADMITTED}
    # FIRB is refused before the deciles are asked for, so its snapshot cites none.
    assert {s: (row.refresh_id, row.deciles_refresh_id) for s, row in snapshots.items()} == {
        s: (refresh_id, None if s in LISTED_ONLY else refresh_id) for s in ADMITTED
    }
    assert {s: row.phase for s, row in snapshots.items()} == {
        "ACME": "Mature Growth",
        "AXLE": "Mature Growth",
        "FIRB": None,
        "KRON": "Mature Growth",
        "MILD": "Mature Stable",
        "NEWT": "Young Growth",
    }
    for symbol, route in (
        ("ACME", "mature-growth"),
        ("AXLE", "mature-growth"),
        ("KRON", "mature-growth"),
        ("MILD", "mature-stable"),
    ):
        valued = snapshots[symbol]
        assert valued.route == route and valued.refusal is None
        assert valued.value is not None and valued.value > 0
    assert snapshots["NEWT"].refusal == NO_TARGET and snapshots["NEWT"].value is None
    assert snapshots["FIRB"].refusal == NO_METHOD and snapshots["FIRB"].value is None
    # KRON reports in SEK (spec 2026-11-10 7.2): valued in SEK at USDSEK's close of its quote's
    # date, 2026-10-30, 10.52, its value a share in USD.
    kron = snapshots["KRON"].result
    assert kron.value is not None and kron.price == 50.0
    assert kron.intermediates["currency"] == "SEK" and kron.intermediates["fx_rate"] == 10.52
    assert kron.value == pytest.approx(kron.intermediates["value_in_currency"] / 10.52)
    rate = next(i for i in kron.inputs if i.name == "fx_rate")
    assert (rate.value, rate.unit, rate.provenance.as_of) == (
        10.52,
        "SEK per USD",
        date(2026, 10, 30),
    )

    calibration = row.calibration
    assert calibration == CALIBRATION
    assert sum(calibration["phases"].values()) == calibration["total"]
    assert calibration["valued"] + sum(calibration["refused"].values()) == calibration["total"]
    assert calibration["total"] + calibration["listed_only"] == calibration["universe"]["admitted"]

    # The classes stage reads each company's profile, which the fetch then reuses (spec
    # 2026-12-02 share classes, 5.5).
    assert list(dict.fromkeys(p.stage for p in env.progress)) == [
        "universe",
        "classes",
        "fetch",
        "rates",
        "deciles",
        "backfill",
        "moat",
        "value",
        "quality",
        "done",
    ]
    assert Progress(refresh_id, "classes", 6, 0, 0, None) in env.progress
    stages = ("universe", "rates", "deciles", "done")
    assert [p for p in env.progress if p.stage in stages] == [
        Progress(refresh_id, "universe", 0, 0, 0, None),
        Progress(refresh_id, "universe", 6, 0, 0, None),
        Progress(refresh_id, "rates", 0, 0, 1, None),  # SEK, KRON's: USD fetches nothing
        Progress(refresh_id, "rates", 1, 0, 0, None),
        Progress(refresh_id, "deciles", 0, 0, 5, None),  # the mechanical main tickers
        Progress(refresh_id, "deciles", 5, 0, 0, None),
        Progress(refresh_id, "done", 6, 0, 0, None),
    ]
    assert env.router.calls["screener"] == 1
    assert env.router.calls["fx-history"] == 1
    assert env.router.requested["fx-history"] == {"symbol": "USDSEK", "from": "2023-11-01"}
    # TINY is never fetched
    assert set(env.router.symbol_calls) == {"", *ADMITTED, "USDSEK"}


def test_a_snapshot_logs_its_multiples(env_fixture_universe: Env) -> None:
    """Each snapshot with a price logs its multiples as of its price date, in its transaction:
    the three valued companies at the quote's $50 of 30 October, a forward P/E where the result
    has one. NEWT's fetch fails and the store holds no price for it: its refusal logs nothing."""
    env = env_fixture_universe
    env.router.fail_symbols.add("NEWT")
    refresh_id = env.refresh().run("full")
    assert env.snapshot("NEWT").refusal is not None and env.snapshot("NEWT").price is None
    with closing(env.connect()) as conn:
        logged = {symbol: multiples_log_for(conn, symbol) for symbol in ADMITTED}
        refreshes = {r[0] for r in conn.execute("SELECT refresh_id FROM multiples_log")}
    assert logged["NEWT"] == [] and refreshes == {refresh_id}
    for symbol in ("ACME", "AXLE", "MILD"):
        snapshot = env.snapshot(symbol)
        assert snapshot.value is not None, symbol
        multiples = snapshot.result.intermediates["multiples"]
        assert logged[symbol] == [
            MultiplesRow(
                date(2026, 10, 30),
                50.0,
                multiples["pe_reported"],
                multiples["pe_clean"],
                multiples["pe_forward"],
                snapshot.id,
            )
        ], symbol
    # The Mature Growth route reads the NTM consensus: its forward P/E is the price over it.
    assert logged["ACME"][0].pe_forward is not None
    assert logged["MILD"][0].pe_forward is None  # Mature Stable has no forward P/E (6.5)


def test_a_reused_response_from_before_the_six_lines_is_backfilled_before_valuing(
    env_fixture_universe: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ACME's statements, fetched an hour before by the normalizer that kept none of the six
    lines, are reused by the full refresh without a call; the backfill writes the lines from the
    stored payloads before the value stage, which reads the trailing interest expense."""
    env = env_fixture_universe
    normalize = fetch_module.statement_facts

    def before_the_change(*args: Any) -> list[FactRow]:
        return [f for f in normalize(*args) if f.field not in SIX_LINES]

    monkeypatch.setattr(fetch_module, "statement_facts", before_the_change)
    with closing(env.connect()) as conn:
        clients = env.clients
        fetch_company(conn, clients.fmp, "ACME", env.policy, env.clock(), clients.secrets)
        stored = facts_for(conn, "ACME", "income-quarter")
    assert stored and not {f.field for f in stored} & set(SIX_LINES)
    monkeypatch.setattr(fetch_module, "statement_facts", normalize)
    env.router.calls.clear()
    env.clock.now += timedelta(hours=1)

    valued: dict[str, CompanyInputs] = {}
    build = run_module.build_inputs

    def recorded(conn: sqlite3.Connection, symbol: str, *args: Any) -> CompanyInputs:
        valued[symbol] = build(conn, symbol, *args)
        return valued[symbol]

    monkeypatch.setattr(run_module, "build_inputs", recorded)
    assert env.refresh().run("full") > 0 and env.last().status == "done"
    assert env.router.calls["income-quarter"] == len(ADMITTED) - 1  # ACME's is reused
    trailing = valued["ACME"].trailing
    assert trailing is not None and trailing.interest_expense == 16_000_000
    assert [y.total_assets for y in valued["ACME"].balance_years][-1] == 1_610_000_000


def test_rerun_after_cancel_continues(env_fixture_universe: Env) -> None:
    """The cancel lands after two companies are fetched, ACME and FIRB, the first two of the
    screener's answer: no deciles and no values, since the deciles need the whole universe. The
    rerun is a new refresh: it rebuilds the universe from the screener response of the hour before,
    reuses the two fetched companies and fetches the rest."""
    env = env_fixture_universe
    cancel = threading.Event()

    def stop_after_two(progress: Progress) -> None:
        if progress.stage == "fetch" and progress.done + progress.failed == 2:
            cancel.set()

    first = env.refresh(workers=1, cancel=cancel, then=stop_after_two).run("full")
    row = env.last()
    assert (row.id, row.status, row.stage, row.calibration) == (first, "cancelled", "fetch", None)
    assert env.items(first) == [
        ("ACME", "fetched", None),
        ("AXLE", "pending", None),
        ("FIRB", "fetched", None),
        ("KRON", "pending", None),
        ("MILD", "pending", None),
        ("NEWT", "pending", None),
    ]
    assert deciles(env) is None and env.snapshots() == []
    # The two screener answers, every company's profile in the classes stage, and the two
    # companies fetched.
    assert env.router.symbol_calls == Counter(
        {"": 2, "ACME": 29, "AXLE": 1, "FIRB": 29, "KRON": 1, "MILD": 1, "NEWT": 1}
    )
    assert "rates" not in {p.stage for p in env.progress}  # a cancelled fetch runs no rates

    env.router.symbol_calls.clear()
    env.progress.clear()
    env.clock.now += timedelta(hours=1)
    second = env.refresh().run("full")
    row = env.last()
    assert (row.id, row.status) == (second, "done") and second == first + 1
    # No screener call and no profile, each reused; KRON's pair is fetched, now that KRON is.
    assert env.router.symbol_calls == Counter(
        {"AXLE": 28, "MILD": 28, "NEWT": 28, "KRON": 28, "USDSEK": 1}
    )
    assert Progress(second, "fetch", 6, 0, 0, None) in env.progress
    assert env.items(second) == [(symbol, "valued", None) for symbol in ADMITTED]
    assert {refresh for refresh, _ in universe(env).values()} == {second}
    saved = deciles(env)
    assert saved is not None and saved.refresh_id == second
    assert sorted(env.snapshots()) == sorted(
        (symbol, second, env.snapshot(symbol).refusal) for symbol in ADMITTED
    )
    assert row.calibration is not None and row.calibration["total"] == 5


def test_a_scoped_refresh_fetches_again_and_a_full_one_reuses(env_fixture_universe: Env) -> None:
    """A scoped refresh fetches every call again, whatever the reuse window: on a split day the
    splits a fetch of the evening before stored are empty, and the scoped refresh is the remedy
    (method 10). A full refresh within the window reuses, so it continues after a cancel."""
    env = env_fixture_universe
    env.refresh().run("full")
    assert env.router.symbol_calls["ACME"] == 29
    env.clock.now += timedelta(minutes=5)
    env.refresh().run("scoped", ["ACME"])
    # The 29 FMP calls again.
    assert env.router.symbol_calls["ACME"] == 58
    env.clock.now += timedelta(minutes=5)
    calls = Counter(env.router.symbol_calls)
    assert env.refresh().run("full") > 0 and env.last().status == "done"
    assert env.router.symbol_calls == calls  # the screener's and every company's reused


@pytest.mark.parametrize(
    ("status", "body", "error", "message"),
    [
        (403, None, VendorError, "VendorError: "),
        (200, b"[]", ValueError, "ValueError: screener returned no rows"),
    ],
)
def test_full_refresh_screener_failure_finishes_failed(
    env_fixture_universe: Env,
    status: int,
    body: bytes | None,
    error: type[Exception],
    message: str,
) -> None:
    env = env_fixture_universe
    if body is None:
        env.router.fail.add("screener")
        env.router.fail_status = status
    else:
        env.router.bodies["screener"] = body
    with pytest.raises(error):
        env.refresh().run("full")
    row = env.last()
    assert (row.status, row.stage, row.finished_at, row.calibration) == (
        "failed",
        "universe",
        env.clock.now,
        None,
    )
    assert row.message is not None and row.message.startswith(message)
    assert FMP_KEY not in row.message
    assert universe(env) == {} and deciles(env) is None and env.snapshots() == []
    assert set(env.router.symbol_calls) == {""}  # no company is fetched
    with closing(env.connect()) as conn:
        assert current_refresh(conn) is None


def test_full_refresh_rate_limited_saves_no_deciles(env_fixture_universe: Env) -> None:
    """As in a scoped refresh, a 429 stops the fetch and what was fetched is valued, after the
    backfill and the moat table's load (spec 2026-11-19 8.4), here with no deciles stored: the run
    saves none from part of the universe."""
    env = env_fixture_universe
    env.router.fail_status = 429
    # MILD's quote, which the classes stage does not ask, answers 429 at every try.
    env.router.fail_once[("quote", "MILD")] = 99
    refresh_id = env.refresh(workers=1).run("full")
    row = env.last()
    assert (row.status, row.message, row.calibration) == (
        "failed",
        "rate limited by FMP: stopped after 4 companies",
        None,
    )
    assert deciles(env) is None
    assert env.items(refresh_id) == [
        ("ACME", "valued", None),
        ("AXLE", "valued", None),
        ("FIRB", "valued", None),
        ("KRON", "pending", None),
        ("MILD", "failed", RATE_LIMITED),
        ("NEWT", "pending", None),
    ]
    # FIRB, listed only, is refused for its method first of all, deciles or none
    assert sorted(env.snapshots()) == [
        ("ACME", refresh_id, "no universe deciles yet"),
        ("AXLE", refresh_id, "no universe deciles yet"),
        ("FIRB", refresh_id, NO_METHOD),
        ("MILD", refresh_id, RATE_LIMITED),
    ]
    # A 429 in the fetch stage asks FMP for no rate.
    assert list(dict.fromkeys(p.stage for p in env.progress)) == [
        "universe",
        "classes",
        "fetch",
        "backfill",
        "moat",
        "value",
        "quality",
    ]
    assert env.router.calls["fx-history"] == 0
    with closing(env.connect()) as conn:
        rows = conn.execute("SELECT symbol, class, source FROM moat_classes ORDER BY 1")
        assert [tuple(r) for r in rows] == [(s, m, "file") for s, m in sorted(MOAT_CLASSES.items())]


def test_a_single_429_does_not_end_the_run(env_fixture_universe: Env, sleeps: list[float]) -> None:
    """ACME's quote answers 429 once: the call holds, retries and succeeds, and the run, with
    sixteen workers, fetches and values every company and saves its deciles."""
    env = env_fixture_universe
    env.router.fail_status = 429
    env.router.fail_once[("quote", "ACME")] = 1
    refresh_id = env.refresh(workers=16).run("full")
    row = env.last()
    assert (row.id, row.status, row.message) == (refresh_id, "done", None)
    assert env.items(refresh_id) == [(symbol, "valued", None) for symbol in ADMITTED]
    saved = deciles(env)
    assert saved is not None and saved.refresh_id == refresh_id
    # The quote is asked once a company, ACME's twice; every other call once.
    assert env.router.calls["quote"] == len(ADMITTED) + 1
    assert env.router.symbol_calls == Counter(
        {"": 2, "ACME": 30, "AXLE": 29, "FIRB": 29, "KRON": 29, "MILD": 29, "NEWT": 29, "USDSEK": 1}
    )
    assert sleeps == [env.policy.refresh.rate_limit_hold_s]  # the one hold, and no other sleep


@pytest.mark.parametrize("fmp_calls_per_minute", [60.0])
def test_a_single_429_holds_every_worker_on_a_paced_run(
    env_fixture_universe: Env, sleeps: list[float], caplog: pytest.LogCaptureFixture
) -> None:
    """Spec 14: the FMP client paced at 60 calls a minute, slots one second apart, and two
    workers. The fixtures' clock stands still and the sleep only records, so each call's wait is
    its slot's distance from the start. ACME's quote answers 429 once: the hold moves the next
    slot to 60 s, so every call admitted after it, the other worker's and the retry alike, waits
    for the hold, and the run completes."""
    env = env_fixture_universe
    env.router.fail_status = 429
    env.router.fail_once[("quote", "ACME")] = 1
    with caplog.at_level(logging.INFO, logger="fairband.refresh"):
        refresh_id = env.refresh(workers=2).run("full")
    row = env.last()
    assert (row.id, row.status, row.message) == (refresh_id, "done", None)
    assert env.items(refresh_id) == [(symbol, "valued", None) for symbol in ADMITTED]
    hold = int(env.policy.refresh.rate_limit_hold_s)
    assert hold == env.policy.refresh.rate_limit_hold_s == 60
    fmp_calls = sum(env.router.symbol_calls.values())
    # The two screener answers, 29 a company and ACME's retry, then the rates stage's one call,
    # KRON's USDSEK.
    assert fmp_calls == 2 + 29 * len(ADMITTED) + 1 + 1
    # k calls took the slots at 0 to k - 1 s before the hold (the first slot is now: no sleep);
    # the retry slept the hold; the hold put every later call at 60 s or after, one a second.
    k = len([s for s in sleeps if s < hold]) + 1
    assert sorted(sleeps) == sorted([*range(1, k), hold, *range(hold, hold + fmp_calls - k)])
    # The fetch stage's line: its calls, all but the eight before it (the two screener answers, the
    # first of which waited none, and the classes stage's six profiles, which waited 1 to 7 s)
    # and the pair's, the last, after the stage; their waits (every sleep but those seven's, the
    # retry's hold and the pair's); and the one hold.
    before = sum(range(1, 8))
    waited = sum(sleeps) - before - hold - max(sleeps)
    assert f"FMP pace: waited {waited:.1f} s over {fmp_calls - 9} calls, 1 holds" in caplog.text


def test_full_refresh_admitting_no_company_fails(env_fixture_universe: Env) -> None:
    """A screener that admits no company ends the refresh failed before any fetch, with no
    deciles saved: the last good universe's deciles stay the ones a scoped refresh uses."""
    env = env_fixture_universe
    first = env.refresh().run("full")
    env.clock.now += timedelta(hours=25)  # past the screener's reuse
    spac = {**SCREENER[1], "symbol": "SPAC", "industry": "Shell Companies"}
    env.router.bodies["screener"] = json.dumps([spac, SCREENER[3]]).encode()  # a SPAC and TINY
    env.router.symbol_calls.clear()
    second = env.refresh().run("full")
    row = env.last()
    assert (row.id, row.status, row.stage, row.message, row.calibration) == (
        second,
        "failed",
        "universe",
        "universe admitted no company",
        None,
    )
    assert set(env.router.symbol_calls) == {""} and env.items(second) == []
    saved = deciles(env)
    assert saved is not None and saved.refresh_id == first

    env.run(["ACME"])
    acme = env.snapshot("ACME")
    assert (acme.phase, acme.deciles_refresh_id) == ("Mature Growth", first)
    assert acme.value is not None


def test_full_refresh_whose_deciles_rank_no_company_fails(env_fixture_universe: Env) -> None:
    """Every admitted company fails its income-statement fetch, so no series ranks: the refresh
    fails in its deciles stage and saves none."""
    env = env_fixture_universe
    env.router.fail.add("income-annual")
    refresh_id = env.refresh().run("full")
    row = env.last()
    assert (row.status, row.stage, row.message, row.calibration) == (
        "failed",
        "deciles",
        "deciles rank no company",
        None,
    )
    assert deciles(env) is None
    reason = "data fetch failed: income-annual"
    assert env.items(refresh_id) == [(symbol, "failed", reason) for symbol in ADMITTED]
    assert sorted(env.snapshots()) == [(symbol, refresh_id, reason) for symbol in ADMITTED]


def test_deciles_leave_out_symbols_without_statements(env_fixture_universe: Env) -> None:
    env = env_fixture_universe
    refresh_id = env.refresh().run("full")
    saved = deciles(env)
    assert saved is not None and saved.refresh_id == refresh_id
    with closing(env.connect()) as conn:
        assert deciles_for_universe(conn, [*MECHANICAL_MAINS, "NONE"], refresh_id) == saved
        assert deciles_for_universe(conn, ["NONE"], 99) == Deciles((), (), 0, 0, 99)


def test_the_deciles_leave_out_a_listed_only_company(env_fixture_universe: Env) -> None:
    """Spec 2026-12-30 listed-only companies, 5.3: one more regional bank, LOAN, joins FIRB. LOAN
    is the synthetic company with its revenue up $200 m a year, faster than any company's of the
    fixture universe. Both are admitted listed only, and the statements of both would rank. The
    deciles of the full refresh are those of a full refresh whose screener lists neither bank, and
    the stage counts the five main tickers the mechanical method values."""
    env = env_fixture_universe
    loan = company("LOAN")
    income = reshaped(json.loads(loan["income-annual"]), 200, 20)
    loan["income-annual"] = json.dumps(income).encode()
    for endpoint, body in loan.items():
        env.router.symbol_bodies[(endpoint, "LOAN")] = body
    bank = listing("LOAN", 8 * B, sector="Financial Services", industry="Banks - Regional")
    env.router.bodies["screener"] = json.dumps([*SCREENER, bank]).encode()
    first = env.refresh().run("full")
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        listed = [row.symbol for row in latest_companies(conn) if row.listed_only]
        every = deciles_for_universe(conn, [*MECHANICAL_MAINS, *listed], first)
    assert listed == ["FIRB", "LOAN"]
    assert [p for p in env.progress if p.stage == "deciles"] == [
        Progress(first, "deciles", 0, 0, 5, None),
        Progress(first, "deciles", 5, 0, 0, None),
    ]
    saved = deciles(env)
    assert saved is not None and (saved.n_growth, saved.n_margin) == (5, 4)
    # Ranked with the banks, the deciles would count seven companies and move their edges.
    assert (every.n_growth, every.n_margin) == (7, 6) and every.growth_edges != saved.growth_edges

    env.clock.now += timedelta(hours=25)  # past the screener's reuse
    mechanical = [row for row in SCREENER if row["symbol"] not in LISTED_ONLY]
    env.router.bodies["screener"] = json.dumps(mechanical).encode()
    second = env.refresh().run("full")
    assert env.last().status == "done" and "FIRB" not in universe(env)
    without = deciles(env)
    assert without is not None and without.refresh_id == second
    assert replace(without, refresh_id=first) == saved


# --- a listed-only company (spec 2026-12-30 listed-only companies, 5.5 and 5.6) ---------------


def test_a_listed_only_company_is_refused_by_design(
    env_fixture_universe: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """FIRB, a regional bank, is listed only: the engine refuses it "no method for this industry"
    with no phase, as a row refused before the classifier, its price and price facts kept and no
    multiples, and its item reads ``valued``. The value stage reads and writes it no record of the
    Quality rank and follows its snapshot with no review. The calibration counts it under
    ``listed_only`` and in no other count. A scoped refresh refuses it the same way."""
    env = env_fixture_universe
    recorded: list[str] = []
    followed: list[str] = []
    save_record, follow_snapshot = run_module.save_record, run_module.follow_snapshot

    def record(conn: sqlite3.Connection, symbol: str, *args: Any) -> None:
        recorded.append(symbol)
        save_record(conn, symbol, *args)

    def follow(conn: sqlite3.Connection, inputs: CompanyInputs, *args: Any, **kw: Any) -> Any:
        followed.append(inputs.symbol)
        return follow_snapshot(conn, inputs, *args, **kw)

    monkeypatch.setattr(run_module, "save_record", record)
    monkeypatch.setattr(run_module, "follow_snapshot", follow)
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    firb = env.snapshot("FIRB")
    assert (firb.refresh_id, firb.refusal, firb.phase, firb.route, firb.value) == (
        refresh_id,
        NO_METHOD,
        None,
        None,
        None,
    )
    assert ("FIRB", "valued", None) in env.items(refresh_id)
    assert (firb.price, firb.price_date) == (50.0, date(2026, 10, 30))
    im = firb.result.intermediates
    assert im["price_facts"] is not None and "multiples" not in im
    assert sorted(recorded) == sorted(followed) == list(MECHANICAL_MAINS)
    with closing(env.connect()) as conn:
        rows = [str(r[0]) for r in conn.execute("SELECT symbol FROM quality ORDER BY symbol")]
    assert rows == list(MECHANICAL_MAINS)
    calibration = env.last().calibration
    assert calibration is not None and calibration["listed_only"] == len(LISTED_ONLY) == 1
    assert sum(calibration["phases"].values()) == calibration["total"] == len(MECHANICAL_MAINS)
    assert calibration["valued"] + sum(calibration["refused"].values()) == calibration["total"]
    assert NO_METHOD not in calibration["refused"]

    scoped = env.run(["FIRB"])
    again = env.snapshot("FIRB")
    assert (again.refresh_id, again.refusal, again.phase) == (scoped, NO_METHOD, None)
    assert env.items(scoped) == [("FIRB", "valued", None)]
    assert "FIRB" not in recorded and "FIRB" not in followed


def test_a_listed_only_company_whose_assembly_raises_reads_no_method(
    env_fixture_universe: Env, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Assembly raises on FIRB's data: the value stage writes the bare refusal "no method for this
    industry" at the price the store holds, never "valuation failed", and the item reads
    ``valued``. One warning names the company and the fault, and every other company is valued
    and counted as before."""
    env = env_fixture_universe
    build = run_module.build_inputs

    def broken(conn: sqlite3.Connection, symbol: str, *args: Any, **kw: Any) -> CompanyInputs:
        if symbol == "FIRB":
            raise ValueError("a bank's statements do not add up")
        return build(conn, symbol, *args, **kw)

    monkeypatch.setattr(run_module, "build_inputs", broken)
    with caplog.at_level(logging.WARNING, logger="fairband.refresh"):
        refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    firb = env.snapshot("FIRB")
    assert (firb.refresh_id, firb.refusal, firb.phase, firb.value) == (
        refresh_id,
        NO_METHOD,
        None,
        None,
    )
    assert (firb.price, firb.price_date) == (50.0, date(2026, 10, 30))
    assert env.items(refresh_id) == [(symbol, "valued", None) for symbol in ADMITTED]
    assert Progress(refresh_id, "done", 6, 0, 0, None) in env.progress
    warned = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert [w for w in warned if "FIRB" in w] == [
        "FIRB: listed only, assembly failed: ValueError: a bank's statements do not add up"
    ]
    assert env.last().calibration == CALIBRATION


def test_a_listed_only_company_whose_fetch_failed_reads_the_failure(
    env_fixture_universe: Env,
) -> None:
    """FIRB's annual income statement fails at every try. Its row reads the fetch's failure, as
    any company's, its item reads ``failed``, and the refresh's count of failed items counts it.
    The calibration tells it by its universe row, not by its refusal (spec 2026-12-30 listed-only
    companies, 5.5, which reverses the plan's review focus 2): it counts under ``listed_only`` and
    in no other count, so the calibration is the fixture universe's."""
    env = env_fixture_universe
    env.router.fail_once[("income-annual", "FIRB")] = 99
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    reason = "data fetch failed: income-annual"
    assert ("FIRB", "failed", reason) in env.items(refresh_id)
    assert Progress(refresh_id, "done", 5, 1, 0, None) in env.progress
    firb = env.snapshot("FIRB")
    assert (firb.refresh_id, firb.refusal, firb.value) == (refresh_id, reason, None)
    assert env.last().calibration == CALIBRATION


def test_the_calibration_counts_a_listed_only_company_by_its_universe_row(
    env_fixture_universe: Env,
) -> None:
    """Spec 2026-12-30 listed-only companies, 5.5: the universe lists ACME, valued, NEWT, refused
    for its target margin, FIRB, a bank refused "no method for this industry", and LOAN, a second
    bank, whose annual income statement fails at every try, so its snapshot reads the fetch's
    failure. The calibration tells the two banks by their universe rows: the companies are ACME
    and NEWT, one valued, the refusals NEWT's alone, the phases theirs, no listed-only company
    unclassified, and the two banks count under ``listed_only`` alone. A revalue of every company
    counts them the same way, through the latest universe, with no listing left out."""
    env = env_fixture_universe
    for endpoint, body in company("LOAN").items():
        env.router.symbol_bodies[(endpoint, "LOAN")] = body
    env.router.fail_once[("income-annual", "LOAN")] = 99
    bank = listing("LOAN", 8 * B, sector="Financial Services", industry="Banks - Regional")
    kept = [row for row in SCREENER if row["symbol"] in ("ACME", "NEWT", "FIRB", "TINY")]
    env.router.bodies["screener"] = json.dumps([*kept, bank]).encode()
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    assert ("LOAN", "failed", "data fetch failed: income-annual") in env.items(refresh_id)
    phases = dict.fromkeys(CALIBRATION["phases"], 0) | {"Mature Growth": 1, "Young Growth": 1}
    counts = {"total": 2, "valued": 1, "refused": {NO_TARGET: 1}, "phases": phases}
    full = env.last().calibration
    assert full is not None
    assert {key: full[key] for key in counts} == counts and full["listed_only"] == 2
    assert full["universe"]["admitted"] == 4

    env.refresh().run("revalue")
    again = env.last().calibration
    assert again is not None and env.last().kind == "revalue"
    assert {key: again[key] for key in counts} == counts and again["listed_only"] == 2
    assert again["universe"] == {"admitted": 4, "excluded": {}}


@pytest.mark.parametrize("raises", [False, True], ids=["assembled", "assembly-raises"])
def test_a_linked_ticker_of_a_listed_only_company_gets_its_copy(
    env_without_universe: Env, monkeypatch: pytest.MonkeyPatch, raises: bool
) -> None:
    """Review focus 4: ACME, which ACME.B is linked to (``fixture_classes``), is filed as a regional
    bank. Both tickers are listed only, the company is refused once, through ACME, and ACME.B holds
    a copy of the refusal at its own quote, its item ``valued``: also where ACME's assembly raises,
    whose copy logs no multiples, as a failure's refusal logs none. The calibration counts the
    company once."""
    env = env_without_universe
    serve_classes(env.router)
    bank = {"sector": "Financial Services", "industry": "Banks - Regional"}
    default = [row | bank if row["symbol"] == "ACME" else row for row in SCREENER]
    env.router.bodies["screener"] = answer(default)
    env.router.bodies["screener-wide"] = answer([*default, *WIDER])
    build = run_module.build_inputs

    def broken(conn: sqlite3.Connection, symbol: str, *args: Any, **kw: Any) -> CompanyInputs:
        if symbol == "ACME":
            raise ValueError("a bank's statements do not add up")
        return build(conn, symbol, *args, **kw)

    if raises:
        monkeypatch.setattr(run_module, "build_inputs", broken)
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        rows = {symbol: latest_company(conn, symbol) for symbol in ("ACME", LINKED)}
        logged = multiples_log_for(conn, LINKED)
    assert all(row is not None and row.listed_only for row in rows.values())
    acme, copy = env.snapshot("ACME"), env.snapshot(LINKED)
    assert (acme.refusal, copy.refusal, copy.phase) == (NO_METHOD, NO_METHOD, None)
    assert (copy.refresh_id, copy.source_snapshot_id) == (refresh_id, acme.id)
    assert (acme.price, copy.price) == (100.0, 90.0)
    items = env.items(refresh_id)
    assert ("ACME", "valued", None) in items and (LINKED, "valued", None) in items
    assert (logged == []) == raises
    calibration = env.last().calibration
    assert calibration is not None and calibration["listed_only"] == 2  # ACME and FIRB
    assert calibration["total"] == len(MECHANICAL_MAINS) - 1


def test_a_company_counts_once_among_the_deciles_and_the_calibration(
    env_without_universe: Env,
) -> None:
    """Spec 2026-12-02 share classes, 5.9: with ACME.B linked to ACME (``fixture_classes``), the
    deciles rank each company once, through its main ticker, so they are those of the five
    companies of ``fixture_universe`` the mechanical method values alone, whose statements are the
    same; and the calibration of the full refresh, and of a revalue of every company, counts the
    six main tickers and their own snapshots, ACME.B's copy left out, the five the mechanical
    method values in its total and FIRB, listed only, apart."""
    env = env_without_universe
    serve_classes(env.router)
    refresh_id = env.refresh().run("full")
    assert ("ACME.B", "valued", None) in env.items(refresh_id)
    assert env.snapshot("ACME.B").source_snapshot_id == env.snapshot("ACME").id
    saved = deciles(env)
    assert saved is not None and (saved.n_growth, saved.n_margin) == (5, 4)
    with closing(env.connect()) as conn:
        assert deciles_for_universe(conn, MECHANICAL_MAINS, refresh_id) == saved
    assert Progress(refresh_id, "deciles", 5, 0, 0, None) in env.progress
    excluded = {**CALIBRATION["universe"]["excluded"], "share class": 5}
    full = env.last().calibration
    assert full is not None
    assert (full["total"], full["phases"], full["listed_only"]) == (5, CALIBRATION["phases"], 1)
    assert full["valued"] + sum(full["refused"].values()) == 5
    assert full["universe"] == {"admitted": 6, "excluded": excluded}
    env.refresh().run("revalue")
    again = env.last().calibration
    assert again is not None
    assert (again["total"], again["phases"], again["listed_only"]) == (5, CALIBRATION["phases"], 1)
    assert again["universe"] == {"admitted": 6, "excluded": {}}


def test_a_growth_company_is_valued_on_its_mature_peers(env_fixture_universe: Env) -> None:
    """The value stage hands the refresh's deciles to assembly, which classifies the peers on
    them: NEWT's peers name the fixture universe's three mature companies (and NEWT itself, which
    is dropped), so its revenue route has a target margin on three peers and a value. Without the
    deciles NEWT would have no peers and be refused for its target margin."""
    env = env_fixture_universe
    peers = [{"symbol": symbol} for symbol in ("ACME", "NEWT", "AXLE", "MILD")]
    env.router.symbol_bodies[("peers", "NEWT")] = json.dumps(peers).encode()
    refresh_id = env.refresh().run("full")
    assert env.items(refresh_id) == [(symbol, "valued", None) for symbol in ADMITTED]
    newt = env.snapshot("NEWT")
    assert (newt.phase, newt.route, newt.refusal) == ("Young Growth", "revenue-growth", None)
    assert newt.deciles_refresh_id == refresh_id
    assert newt.value is not None and newt.value > 0
    target = newt.result.intermediates["target_margin"]
    assert target["count"] == 3
    assert [p["symbol"] for p in target["peers"]] == ["ACME", "AXLE", "MILD"]


def test_an_empty_quarterly_consensus_is_not_a_fetch_failure(env_fixture_universe: Env) -> None:
    """FMP answers ``[]`` for a company without quarterly coverage. AXLE reports in euros (a
    foreign filer, which reports twice a year): with its pair on file it takes its route in euros
    and is refused for the consensus it lacks, with its phase (spec 2026-11-10 section 5); MILD is
    Mature Stable, whose route never reads the consensus, and gets its value."""
    env = env_fixture_universe
    for symbol in ("AXLE", "MILD"):
        env.router.symbol_bodies[("estimates-quarter", symbol)] = b"[]"
    annual = json.loads(env.router.symbol_bodies[("income-annual", "AXLE")])
    euros = [{**row, "reportedCurrency": "EUR"} for row in annual]
    env.router.symbol_bodies[("income-annual", "AXLE")] = json.dumps(euros).encode()
    sek = (FIXTURES / "fmp" / "historical-price-eod-light.USDSEK.json").read_bytes()
    env.router.symbol_bodies[("fx-history", "USDEUR")] = sek.replace(b"USDSEK", b"USDEUR")
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    assert env.items(refresh_id) == [(symbol, "valued", None) for symbol in ADMITTED]
    axle, mild = env.snapshot("AXLE"), env.snapshot("MILD")
    assert (axle.phase, axle.refusal, axle.value) == (
        "Mature Growth",
        "incomplete NTM consensus",
        None,
    )
    assert axle.result.intermediates["currency"] == "EUR"
    assert (mild.phase, mild.route, mild.refusal) == ("Mature Stable", "mature-stable", None)
    assert mild.value is not None and mild.value > 0


# --- the rates stage (spec 2026-11-10 7.1) ---------------------------------------------------


def test_a_scoped_refresh_fetches_its_pair_again_and_a_revalue_fetches_none(
    env_fixture_universe: Env,
) -> None:
    """A scoped refresh of KRON fetches USDSEK again within the reuse window, as it fetches
    everything else; one of ACME, which reports in USD, asks for no pair; a revalue makes no call
    and reads the rates on file."""
    env = env_fixture_universe
    env.refresh().run("full")
    env.clock.now += timedelta(minutes=5)
    env.router.calls.clear()
    env.progress.clear()
    kron = env.run(["KRON"])
    assert env.router.calls["fx-history"] == 1
    assert list(dict.fromkeys(p.stage for p in env.progress)) == [
        "fetch",
        "rates",
        "backfill",
        "moat",
        "value",
        "quality",
        "done",
    ]
    assert [p for p in env.progress if p.stage == "rates"] == [
        Progress(kron, "rates", 0, 0, 1, None),
        Progress(kron, "rates", 1, 0, 0, None),
    ]
    env.router.calls.clear()
    env.progress.clear()
    acme = env.run(["ACME"])
    assert env.router.calls["fx-history"] == 0
    assert [p for p in env.progress if p.stage == "rates"] == [
        Progress(acme, "rates", 0, 0, 0, None)
    ]
    env.router.calls.clear()
    env.progress.clear()
    env.refresh().run("revalue")
    assert env.last().status == "done" and env.router.calls == Counter()
    assert "rates" not in {p.stage for p in env.progress}


def test_a_failed_pair_leaves_the_run_done(env_fixture_universe: Env) -> None:
    """USDSEK's call fails: the stage counts SEK failed and the run goes on. KRON is still
    assessed, refused for the rate it lacks with its phase and the one flag its statements give
    before the refusal (spec 2026-11-10 7.1), and the other five are assessed as before: FIRB,
    listed only, is refused for its method first of all, its rate on file or not."""
    env = env_fixture_universe
    env.router.fail.add("fx-history")
    refresh_id = env.refresh().run("full")
    row = env.last()
    no_rate = "no exchange rate for SEK"
    route_flags = (
        "line-not-presented:current_lease_liability",
        "line-not-presented:goodwill",
        "line-not-presented:lease_rou_asset",
        "path-on-eps",
        "sbc-basis-unknown",
        "value-spread",
    )
    flags = dict(CALIBRATION["flags"])
    flags |= {code: flags[code] - 1 for code in route_flags}  # KRON's, from its route
    refused = {NO_TARGET: 1, no_rate: 1}
    expected = CALIBRATION | {"valued": 3, "refused": refused, "flags": flags}
    assert (row.status, row.message, row.calibration) == ("done", None, expected)
    assert Progress(refresh_id, "rates", 0, 1, 0, None) in env.progress
    assert env.items(refresh_id) == [(symbol, "valued", None) for symbol in ADMITTED]
    kron = env.snapshot("KRON")
    assert (kron.phase, kron.refusal, kron.value) == ("Mature Growth", no_rate, None)


def test_a_429_in_the_rates_stage_ends_the_run(env_fixture_universe: Env) -> None:
    """USDSEK answers 429: the run ends as after a 429 in the fetch stage, naming FMP; every
    company fetched is valued, on the deciles on file (none: the run saves none)."""
    env = env_fixture_universe
    env.router.fail.add("fx-history")
    env.router.fail_status = 429
    refresh_id = env.refresh().run("full")
    row = env.last()
    assert (row.status, row.message, row.calibration) == (
        "failed",
        "rate limited by FMP: stopped after 6 companies",
        None,
    )
    assert deciles(env) is None
    assert env.items(refresh_id) == [(symbol, "valued", None) for symbol in ADMITTED]
    assert sorted(env.snapshots()) == [
        (symbol, refresh_id, NO_METHOD if symbol in LISTED_ONLY else "no universe deciles yet")
        for symbol in ADMITTED
    ]
    assert list(dict.fromkeys(p.stage for p in env.progress)) == [
        "universe",
        "classes",
        "fetch",
        "rates",
        "backfill",
        "moat",
        "value",
        "quality",
    ]


def test_a_cancel_in_the_rates_stage_ends_the_run(env_fixture_universe: Env) -> None:
    """The cancel lands as the rates stage starts: it is read before the currency, so no pair is
    asked for, and the run ends cancelled with no deciles and no values."""
    env = env_fixture_universe
    cancel = threading.Event()

    def stop_at_rates(progress: Progress) -> None:
        if progress.stage == "rates":
            cancel.set()

    env.refresh(cancel=cancel, then=stop_at_rates).run("full")
    row = env.last()
    assert (row.status, row.stage, row.calibration) == ("cancelled", "rates", None)
    assert env.router.calls["fx-history"] == 0
    assert deciles(env) is None and env.snapshots() == []


# --- the server's worker and its startup -----------------------------------------------------


def join_threads(prefix: str) -> None:
    """Wait for the threads whose name starts with ``prefix``: no test leaves one running."""
    for thread in threading.enumerate():
        if thread.name.startswith(prefix):
            thread.join(5)
            assert not thread.is_alive(), thread.name


def test_worker_waits_for_abandoned_fetches(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """While a run's thread is alive, a start is refused at once. A run that ends on an exception
    in its fetch stage gives up the fetches in flight; they may still write. The worker starts no
    run until they end, waiting up to its limit, and keeps the run's error."""
    hold_acme, release = threading.Event(), threading.Event()
    fetch_company = run_module.fetch_company

    def blocked(*args: Any) -> Any:
        if "BOLT" in args:  # given up: what it returns is never read
            release.wait(5)
            raise RuntimeError("released")
        hold_acme.wait(5)
        return fetch_company(*args)

    monkeypatch.setattr(run_module, "fetch_company", blocked)

    raised: list[int] = []

    def make_refresh(cancel: threading.Event, on_progress: Callable[[Progress], None]) -> Refresh:
        def stop_after_acme(progress: Progress) -> None:  # the first run only
            on_progress(progress)
            if progress.stage == "fetch" and progress.done == 1 and not raised:
                raised.append(progress.refresh_id)
                raise RuntimeError(f"the sink is gone near {FMP_KEY}")

        return env.refresh(cancel=cancel, then=stop_after_acme)

    worker = RefreshWorker(make_refresh, wait_s=1.0)
    first = worker.start("scoped", ["ACME", "BOLT"])
    try:
        began = time.monotonic()
        with pytest.raises(RefreshRunning) as running:
            worker.start("scoped", ["ACME"])  # the run's thread is alive: no wait
        assert running.value.refresh_id == first and time.monotonic() - began < 0.2

        hold_acme.set()  # ACME is fetched and the run stops on its progress
        join_threads("fairband-refresh")
        assert (env.last().id, env.last().status) == (first, "failed")
        assert worker.last_error == "RuntimeError: the sink is gone near <key>"
        assert worker.status() is None
        with pytest.raises(RefreshRunning) as running:
            worker.start("scoped", ["ACME"])  # BOLT's given-up fetch is still in flight
        assert running.value.refresh_id == first and env.last().id == first

        releaser = threading.Timer(0.05, release.set)
        releaser.start()
        second = worker.start("scoped", ["ACME"])  # waits for BOLT's fetch to end
        releaser.join()
        join_threads("fairband-refresh")
        assert (env.last().id, env.last().status) == (second, "done") and second == first + 1
        assert worker.last_error is None
    finally:
        hold_acme.set()
        release.set()
        join_threads("fairband-")


def test_startup_marks_interrupted(env: Env, caplog: pytest.LogCaptureFixture) -> None:
    """A refresh a stopped server or command left running is marked when the server starts."""
    with closing(env.connect()) as conn:
        left = create_refresh(
            conn, "full", None, env.policy.version, METHOD_VERSION, env.clock(), EMPTY_SETTINGS_HASH
        )
    env.clock.now += timedelta(hours=2)
    settings = Settings(env.db_path.parent, env.db_path.parent, env.db_path, DEFAULT_PORT)
    app = create_app(settings, env.policy, env.connect, clock=env.clock)
    with caplog.at_level(logging.INFO), TestClient(app, base_url="http://127.0.0.1:8470"):
        row = env.last()
        assert (row.id, row.status, row.finished_at) == (left, "interrupted", env.clock.now)
    assert "1 running refresh marked interrupted" in caplog.messages


# --- python -m fairband refresh | migrate ----------------------------------------------------


def test_cli_full_refresh_prints_calibration(
    env_fixture_universe: Env,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    env = env_fixture_universe
    use_cli(env, monkeypatch, tmp_path)
    assert cli.main(["refresh"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[:2] == ["universe: 0 done, 0 failed, 0 to go", "classes: 0 done, 0 failed, 6 to go"]
    # The classes stage's second pass asks for no ticker: no company holds two.
    fetch = out.index("fetch: 0 done, 0 failed, 6 to go")
    assert out[fetch - 3 : fetch] == [
        "classes: 6 done, 0 failed, 0 to go",
        "classes: 0 done, 0 failed, 0 to go",
        "universe: 6 done, 0 failed, 0 to go",
    ]
    rates = out.index("rates: 0 done, 0 failed, 1 to go")
    assert out[rates + 1] == "rates: 1 done, 0 failed, 0 to go"
    assert "deciles: 5 done, 0 failed, 0 to go" in out
    assert out[out.index("done: 6 done, 0 failed, 0 to go") :] == [
        "done: 6 done, 0 failed, 0 to go",
        "refresh 1: done",
        "5 companies · 4 valued · 1 flagged by a classifier check",
        "Start-up: 0",
        "Young Growth: 1",
        "High Growth: 0",
        "Mature Growth: 3",
        "Mature Stable: 1",
        "Decline: 0",
        "unclassified: 0",
        "listed only: 1",
        f"1 refused: {NO_TARGET}",
    ]
    assert env.last().calibration == CALIBRATION


@pytest.mark.parametrize("listed", [0, None], ids=["none", "stored-before"])
def test_the_calibration_lines_name_no_listed_only_company_where_there_is_none(
    listed: int | None,
) -> None:
    """The line ``listed only: <n>`` stands where n is above zero; a calibration stored before
    the count, which has no key for it, reads as none."""
    calibration = {k: v for k, v in CALIBRATION.items() if k != "listed_only"}
    if listed is not None:
        calibration["listed_only"] = listed
    lines = cli._calibration_lines(calibration)
    assert not [line for line in lines if line.startswith("listed only")]
    assert lines[-1] == f"1 refused: {NO_TARGET}"


@pytest.mark.parametrize("gurufocus_key", [None, "fakegfhalf:fakegfhalf2"], ids=["without", "with"])
def test_a_full_refresh_makes_no_gurufocus_call(
    env_fixture_universe: Env,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    gurufocus_key: str | None,
) -> None:
    """Spec 2026-11-19 8.10 and 10: GuruFocus is out. The command's full refresh, its clients
    built from the keys as it reads them (``build_clients``, here over the fixture router), asks
    FMP alone, whether ``FAIRBAND_GURUFOCUS_KEY`` is set or not: no request goes to GuruFocus's
    host, and no line it logs names GuruFocus. The fake token is not a real one."""
    env = env_fixture_universe
    monkeypatch.setenv("FAIRBAND_DATA_DIR", str(env.db_path.parent))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("FAIRBAND_FMP_KEY", FMP_KEY)
    if gurufocus_key is None:
        monkeypatch.delenv("FAIRBAND_GURUFOCUS_KEY", raising=False)
    else:
        monkeypatch.setenv("FAIRBAND_GURUFOCUS_KEY", gurufocus_key)
    vendor_http = clients_module.VendorHttp

    def on_the_router(
        base_url: str, secrets: list[str], policy: RefreshPolicy, **_: Any
    ) -> VendorHttp:
        return vendor_http(
            base_url,
            secrets,
            policy,
            transport=env.router.transport,
            sleep=lambda _: None,
            clock=env.clock,
        )

    monkeypatch.setattr(clients_module, "VendorHttp", on_the_router)
    monkeypatch.setattr(cli, "utcnow", env.clock)
    monkeypatch.setattr(cli, "load_moat_table", lambda: env.moat)
    with caplog.at_level(logging.INFO):
        assert cli.main(["refresh"]) == 0
    assert env.last().status == "done"
    assert env.router.hosts == Counter(
        {"financialmodelingprep.com": sum(env.router.symbol_calls.values())}
    )
    assert "summary" not in env.router.calls
    assert "GuruFocus" not in caplog.text


def test_migrate_marks_an_interrupted_refresh(
    env: Env,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A refresh a killed command left running blocks the next one; the message names the way
    out, and ``migrate`` takes it without the server."""
    use_cli(env, monkeypatch, tmp_path)
    with closing(env.connect()) as conn:
        left = create_refresh(
            conn, "scoped", ["ACME"], env.policy.version, "m", env.clock(), EMPTY_SETTINGS_HASH
        )
    assert cli.main(["refresh", "ACME"]) == 1
    assert capsys.readouterr().err.splitlines()[-1] == (
        f"refresh {left} is running; try again when it has finished."
        " Start the server, or run migrate, to mark an interrupted refresh."
    )
    assert cli.main(["migrate"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "No migrations to apply.",
        "Marked 1 running refresh interrupted.",
    ]
    assert (env.last().id, env.last().status) == (left, "interrupted")
    assert cli.main(["refresh", "ACME"]) == 0
    assert cli.main(["migrate"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "No migrations to apply."


@pytest.mark.parametrize(
    ("status", "body", "message"),
    [(403, None, "VendorError: "), (200, b"[]", "ValueError: screener returned no rows")],
)
def test_cli_full_refresh_failure_prints_no_traceback(
    env_fixture_universe: Env,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    status: int,
    body: bytes | None,
    message: str,
) -> None:
    env = env_fixture_universe
    use_cli(env, monkeypatch, tmp_path)
    if body is None:
        env.router.fail.add("screener")
        env.router.fail_status = status
    else:
        env.router.bodies["screener"] = body
    assert cli.main(["refresh"]) == 1
    out, err = capsys.readouterr()
    last = out.splitlines()[-1]
    assert last == f"refresh 1: failed: {env.last().message}"
    assert last.startswith(f"refresh 1: failed: {message}")
    assert "Traceback" not in out + err and FMP_KEY not in out + err


def test_cli_refresh_that_cannot_start_prints_no_traceback(
    env: Env, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The policy version is on record with another hash, so the run refuses before its record
    exists: there is no refresh id to name."""
    use_cli(env, monkeypatch, tmp_path)
    with closing(env.connect()) as conn:
        record_policy(conn, replace(env.policy, hash="0" * 64), env.clock())
    assert cli.main(["refresh"]) == 1
    out, err = capsys.readouterr()
    refused = f"policy {env.policy.version} is recorded with hash {'0' * 64}, not {env.policy.hash}"
    assert out.splitlines() == [f"refresh failed: ValueError: {refused}"]
    assert "Traceback" not in out + err and env.last().id == env.universe_id
