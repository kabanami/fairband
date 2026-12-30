"""A company is valued once, through its main ticker, and each linked ticker holds a copy of its
record at its own price, with its reviewed value (spec 2026-12-02 share classes, 5.6 and 5.8;
``method.md`` section 10).

The tests run on ``fixture_classes`` after its full refresh: ACME is the main ticker of its company
with ACME.B linked, their quotes at 100 and 90; MILD.B is a ticker of MILD's company that the link
rule refused, so hidden; AXLE, KRON, MILD and NEWT are companies of one ticker.
"""

import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from fixture_classes import serve_classes, serve_ticker
from refresh_env import Env
from support.web import HEADER, HOST
from vendor_double import FIXTURES

from fairband.config import DEFAULT_PORT, Settings
from fairband.engine.route_steps import price_facts_for
from fairband.engine.types import TaggedInput, ValuationResult
from fairband.refresh import run as run_module
from fairband.refresh.copies import NO_PRICE, company_symbols
from fairband.refresh.inputs import stored_closes
from fairband.refresh.run import Kind, Progress, revalue_company
from fairband.store.db import transaction
from fairband.store.observations import ObservationRow, observations_for
from fairband.store.reviews import ReviewRow, held_row, latest_review, review_log
from fairband.store.snapshots import SnapshotRow, latest_snapshot
from fairband.store.tickers import company_id_of, hidden_tickers, main_ticker, merge, rule_classes
from fairband.web import reviews_api
from fairband.web.app import create_app
from fairband.web.identity import ACTOR_HEADER, CLIENT_HEADER, PRINCIPAL_HEADER

AGENT = HEADER | {
    PRINCIPAL_HEADER: "agent",
    ACTOR_HEADER: "claude-opus-5-5",
    CLIENT_HEADER: "claude-code/2.1",
}
BELIEF = {
    "tag": "growth.belief",
    "new": 0.05,
    "reason": "guidance raised",
    "evidence": [{"kind": "transcript", "ref": "Q3 call", "note": ""}],
    "lifetime": "lasting",
}
SHARE_CLASS = "share class"
# A snapshot's columns that a copy holds as the company's (spec 2026-12-02 share classes, 5.6).
COMPANY_S = (
    *("value", "buy_level", "fair_low", "fair_high", "trim_level", "phase", "route"),
    *("data_date", "valid_until", "refusal", "method_version", "settings_hash"),
)
# The quotes of a price refresh, by symbol, ACME.B's in FMP's form.
QUOTES = {"ACME": 110.0, "ACME-B": 99.0, "AXLE": 30.0, "KRON": 40.0, "MILD": 10.0, "NEWT": 60.0}


@pytest.fixture
def env(env: Env) -> Env:
    """The env after the full refresh of ``fixture_classes``, an hour later, the router's counts
    cleared."""
    serve_classes(env.router)
    env.refresh().run("full")
    assert env.last().status == "done"
    env.router.calls.clear()
    env.router.symbol_calls.clear()
    env.progress.clear()
    env.clock.now += timedelta(hours=1)
    return env


@pytest.fixture
def built(env: Env, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The symbol of each call to ``build_inputs`` from the test's start, by a refresh or by the
    web's recompute."""
    calls: list[str] = []
    for module in (run_module, reviews_api):
        real = module.build_inputs

        def spy(conn: sqlite3.Connection, symbol: str, *args: Any, real: Any = real) -> Any:
            calls.append(symbol)
            return real(conn, symbol, *args)

        monkeypatch.setattr(module, "build_inputs", spy)
    return calls


@pytest.fixture
def valued(env: Env, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The symbol of each call to ``value_company`` from the test's start, by a refresh or by the
    web's recompute."""
    calls: list[str] = []
    for module in (run_module, reviews_api):
        real = module.value_company

        def spy(inputs: Any, *args: Any, real: Any = real) -> Any:
            calls.append(inputs.symbol)
            return real(inputs, *args)

        monkeypatch.setattr(module, "value_company", spy)
    return calls


def revalue_linked(env: Env, symbol: str) -> int:
    """``revalue_company`` of ``symbol`` on the env's own policy, tax and moat tables."""
    with closing(env.connect()) as conn:
        return revalue_company(conn, symbol, env.policy, env.tax, env.moat, env.clock)


def post_override(env: Env, symbol: str) -> tuple[int, Any]:
    """An agent's growth.belief override of ``symbol`` posted to the app over the env's store: its
    status and its answer."""
    settings = Settings(env.db_path.parent, env.db_path.parent, env.db_path, DEFAULT_PORT)
    app = create_app(settings, env.policy, env.connect, clock=env.clock, tax=env.tax)
    with TestClient(app, base_url=HOST) as client:
        r = client.post(f"/api/companies/{symbol}/overrides", json=BELIEF, headers=AGENT)
    return r.status_code, r.json()


def serve_quotes(env: Env) -> None:
    """The batch quote of a price refresh: ACME's quote fixture for each symbol at ``QUOTES``."""
    [row] = json.loads((FIXTURES / "fmp" / "quote.ACME.json").read_text(encoding="utf-8"))
    later = row["timestamp"] + 86_400
    rows = [row | {"symbol": s, "price": p, "timestamp": later} for s, p in QUOTES.items()]
    env.router.bodies["batch-quote"] = json.dumps(rows).encode()


def same_reviewed_value(conn: sqlite3.Connection) -> None:
    """ACME and ACME.B show one reviewed value, each on its newest snapshot; the copy writes no
    row of the review log, which reads the same under either ticker."""
    main, copy = latest_review(conn, "ACME"), latest_review(conn, "ACME.B")
    assert main is not None and copy is not None
    assert copy.value == main.value and copy.override_ids == main.override_ids
    assert copy.bridge == main.bridge and copy.held_id == main.held_id
    assert copy.kind == ("held" if main.kind == "made" else main.kind)
    newest = latest_snapshot(conn, "ACME.B")
    assert newest is not None and copy.snapshot_id == newest.id
    held = held_row(conn, "ACME.B")
    assert held is not None and held.review_id == main.held_id
    log = review_log(conn, "ACME.B")
    assert log == review_log(conn, "ACME") and "ACME.B" not in {row.symbol for row in log}


def stored_quote(env: Env, symbol: str) -> ObservationRow:
    """The ticker's newest stored quote price, the row a copy's price input cites."""
    with closing(env.connect()) as conn:
        rows = [r for r in observations_for(conn, symbol, "quote") if r.field == "price"]
    return max(rows, key=lambda r: r.response_id)


def named(result: ValuationResult, name: str) -> TaggedInput:
    """The result's input ``name``."""
    return next(i for i in result.inputs if i.name == name)


def reviews_of(env: Env, symbol: str) -> tuple[ReviewRow, SnapshotRow]:
    """The ticker's current review and its newest snapshot."""
    with closing(env.connect()) as conn:
        review, snapshot = latest_review(conn, symbol), latest_snapshot(conn, symbol)
    assert review is not None and snapshot is not None
    return review, snapshot


def test_a_linked_ticker_shows_the_companys_value_at_its_own_price(env: Env) -> None:
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    assert copy.source_snapshot_id == main.id and main.source_snapshot_id is None
    assert copy.company_id == main.company_id and main.company_id is not None
    for key in COMPANY_S:
        assert getattr(copy, key) == getattr(main, key), key
    assert (main.price, copy.price) == (100.0, 90.0)
    assert main.value is not None
    assert copy.price_to_value == pytest.approx(90.0 / main.value)
    assert copy.result.symbol == "ACME.B"
    price, quote = named(copy.result, "price"), stored_quote(env, "ACME.B")
    assert (price.value, price.provenance.as_of) == (90.0, copy.price_date)
    assert (price.provenance.observed_at, price.provenance.entered_at) == (
        quote.observed_at,
        quote.entered_at,
    )
    assert ("ACME.B", "valued", None) in env.items(env.last().id)


def test_a_copy_cites_the_linked_ticker_s_own_quote_where_its_fetch_failed(env: Env) -> None:
    """Past the reuse window ACME.B's quote fails at every try: its copy is at the quote on file,
    and its price input cites that quote's date and stamps, not the main ticker's new quote's."""
    before = stored_quote(env, "ACME.B")
    env.clock.now += timedelta(hours=env.policy.refresh.reuse_hours)
    env.router.fail_once[("quote", "ACME-B")] = 99
    refresh_id = env.refresh().run("full")
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    assert copy.refresh_id == refresh_id and copy.source_snapshot_id == main.id
    price = named(copy.result, "price").provenance
    assert (price.as_of, price.observed_at, price.entered_at) == (
        before.as_of,
        before.observed_at,
        before.entered_at,
    )
    assert named(main.result, "price").provenance.observed_at != before.observed_at


def test_a_copy_reads_its_price_columns_from_its_own_closes(env: Env) -> None:
    """ACME.B's closes are ACME's at 0.9 times: its 52-week range is its own."""
    history = json.loads(
        (FIXTURES / "fmp" / "historical-price-eod-full.ACME.json").read_text(encoding="utf-8")
    )
    lower = [r | {"symbol": "ACME-B", "close": r["close"] * 0.9} for r in history]
    env.router.symbol_bodies[("price-history", "ACME-B")] = json.dumps(lower[1:]).encode()
    env.run(["ACME.B"])
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    with closing(env.connect()) as conn:
        closes = stored_closes(conn, "ACME.B")
    facts = price_facts_for(closes, copy.price, env.clock().date())
    assert facts is not None
    assert copy.result.intermediates["price_facts"] == facts
    mine = main.result.intermediates["price_facts"]
    assert facts["high_52w"] == pytest.approx(max(close for _, close in closes))
    assert facts["high_52w"] < 0.9 * mine["high_52w"]
    # The closes input counts and cites ACME.B's own closes: the answer, newest first, lacks the
    # newest close of ACME's.
    own, its = named(copy.result, "closes"), named(main.result, "closes")
    assert own.value == len(closes) == (its.value or 0) - 1
    assert own.provenance.as_of == closes[-1][0] != its.provenance.as_of


def test_a_review_copy_reads_its_price_columns_from_the_linked_ticker(env: Env) -> None:
    """ACME.B's closes are its own, as above; a review written on ACME is copied to ACME.B with
    ACME.B's price facts and closes input, so a cite of the copy's 52-week figures reads ACME.B's
    own."""
    history = json.loads(
        (FIXTURES / "fmp" / "historical-price-eod-full.ACME.json").read_text(encoding="utf-8")
    )
    lower = [r | {"symbol": "ACME-B", "close": r["close"] * 0.9} for r in history]
    env.router.symbol_bodies[("price-history", "ACME-B")] = json.dumps(lower[1:]).encode()
    env.run(["ACME.B"])
    status, body = post_override(env, "ACME")
    assert status == 201, body
    main, _ = reviews_of(env, "ACME")
    copy, snapshot = reviews_of(env, "ACME.B")
    facts = snapshot.result.intermediates["price_facts"]
    assert copy.result.intermediates["price_facts"] == facts
    assert facts != main.result.intermediates["price_facts"]
    assert named(copy.result, "closes") == named(snapshot.result, "closes")


def test_the_engine_values_a_company_once_in_every_act(
    env: Env, built: list[str], valued: list[str]
) -> None:
    """``built`` and ``valued`` hold the symbol of each call to ``build_inputs`` and to
    ``value_company`` from the test's start, after the fixture's full refresh."""
    serve_quotes(env)
    env.run(["ACME.B"])  # a scoped refresh that names the linked ticker
    env.refresh().run("revalue")
    env.refresh().run("revalue", ["ACME.B"])
    revalue_linked(env, "ACME.B")  # revalue_company on the env's own values
    env.refresh().run("price")
    assert "ACME.B" not in built and "ACME.B" not in valued
    assert valued.count("ACME") == 4  # none by the price refresh
    assert env.last().status == "done"
    assert env.snapshot("ACME.B").source_snapshot_id is not None


def test_a_scoped_refresh_that_names_the_linked_ticker_fetches_and_copies_both(env: Env) -> None:
    refresh_id = env.run(["ACME.B"])
    items = env.items(refresh_id)
    assert items == [("ACME", "valued", None), ("ACME.B", "valued", None)]
    assert env.router.symbol_calls["ACME"] > 0 and env.router.symbol_calls["ACME-B"] > 0
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    assert main.refresh_id == copy.refresh_id == refresh_id
    assert copy.source_snapshot_id == main.id


def test_revalue_company_values_the_main_ticker_and_names_it(env: Env) -> None:
    snapshot_id = revalue_linked(env, "ACME.B")
    row = env.last()
    assert (row.kind, row.symbols, row.status) == ("revalue", ("ACME",), "done")
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    assert snapshot_id == main.id and main.refresh_id == row.id
    assert copy.source_snapshot_id == main.id and copy.refresh_id == row.id


def test_company_symbols_name_a_company_by_any_of_its_tickers(env: Env) -> None:
    with closing(env.connect()) as conn:
        named = company_symbols(conn, ["ACME.B", "MILD.B", "ZZZZ", "ACME", "LONE.B", "ZZZZ"])
    assert named == ("ACME", "ACME.B", "MILD", "ZZZZ", "LONE.B")


@pytest.mark.parametrize("kind", ["scoped", "revalue"])
def test_a_refresh_that_names_a_hidden_ticker_values_its_main_ticker(
    env: Env, built: list[str], valued: list[str], kind: Kind
) -> None:
    """MILD.B is hidden: the refresh fetches (when it fetches) and values MILD, and MILD.B is
    ``skipped``, ``share class``."""
    refresh_id = env.refresh().run(kind, ["MILD.B"])
    assert env.items(refresh_id) == [("MILD", "valued", None), ("MILD.B", "skipped", SHARE_CLASS)]
    assert env.router.symbol_calls["MILD-B"] == 0
    assert built == valued == ["MILD"]
    assert env.last().status == "done"
    assert env.snapshot("MILD").refresh_id == refresh_id
    with closing(env.connect()) as conn:
        assert latest_snapshot(conn, "MILD.B") is None


def test_a_main_ticker_whose_fetch_fails_gives_its_refusal_to_the_linked_ticker(
    env: Env, built: list[str], valued: list[str]
) -> None:
    """Review Focus 3: at a full refresh past the reuse window, ACME's quote answers 500 and
    ACME.B's answers. Both newest snapshots are the refusal ``data fetch failed``, and the company
    is not valued from ACME.B's data."""
    env.clock.now += timedelta(hours=env.policy.refresh.reuse_hours)
    env.router.fail_once[("quote", "ACME")] = 99
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    assert main.refresh_id == copy.refresh_id == refresh_id
    assert main.refusal is not None and main.refusal.startswith("data fetch failed")
    assert copy.refusal == main.refusal and copy.source_snapshot_id == main.id
    assert {"ACME", "ACME.B"}.isdisjoint([*built, *valued])
    assert "AXLE" in valued
    assert ("ACME.B", "failed", main.refusal) in env.items(refresh_id)


def test_a_linked_ticker_with_no_stored_price_gets_no_copy(env: Env) -> None:
    """Review Focus 4: every stored quote of ACME.B is removed before a revalue. ACME is valued,
    ACME.B gets no snapshot of that refresh, and nothing raises."""
    with closing(env.connect()) as conn, transaction(conn):
        conn.execute("DELETE FROM observations WHERE symbol = 'ACME.B' AND dataset = 'quote'")
    refresh_id = env.refresh().run("revalue")
    assert env.last().status == "done"
    main = env.snapshot("ACME")
    assert main.refresh_id == refresh_id and main.value is not None
    assert env.snapshot("ACME.B").refresh_id != refresh_id
    assert ("ACME.B", "failed", NO_PRICE) in env.items(refresh_id)


def _full(env: Env) -> None:
    env.refresh().run("full")


def _scoped(env: Env) -> None:
    env.run(["ACME.B"])


def _revalue(env: Env) -> None:
    env.refresh().run("revalue")


def _revalue_company(env: Env) -> None:
    revalue_linked(env, "ACME.B")


def _price(env: Env) -> None:
    serve_quotes(env)
    env.refresh().run("price")


@pytest.mark.parametrize(
    "act",
    [_full, _scoped, _revalue, _revalue_company, _price],
    ids=["full", "scoped", "revalue", "revalue_company", "price"],
)
def test_two_tickers_hold_one_reviewed_value_after_each_act(
    env: Env, act: Callable[[Env], None]
) -> None:
    """An override's write on ACME makes a review, which ACME.B holds as a copy; each act after it
    keeps one reviewed value on the two tickers."""
    status, body = post_override(env, "ACME")
    assert status == 201, body
    with closing(env.connect()) as conn:
        same_reviewed_value(conn)
        made = latest_review(conn, "ACME")
    assert made is not None and made.kind == "made"
    act(env)
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        same_reviewed_value(conn)
        carried = latest_review(conn, "ACME")
    assert carried is not None and carried.held_id == made.id


def test_a_price_refresh_reprices_each_ticker_at_its_own_quote(env: Env) -> None:
    status, _ = post_override(env, "ACME")
    assert status == 201
    source = env.snapshot("ACME.B").source_snapshot_id
    serve_quotes(env)
    refresh_id = env.refresh().run("price")
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    assert (main.refresh_id, main.price) == (refresh_id, 110.0)
    assert (copy.refresh_id, copy.price) == (refresh_id, 99.0)
    assert copy.source_snapshot_id == source is not None and main.source_snapshot_id is None
    review, _ = reviews_of(env, "ACME.B")
    assert review.result.price == 99.0
    with closing(env.connect()) as conn:
        same_reviewed_value(conn)


def test_an_override_posted_under_the_linked_ticker_reviews_the_main_ticker(
    env: Env, built: list[str], valued: list[str]
) -> None:
    """The web's recompute reviews the company through its main ticker: no inputs are built for
    ACME.B."""
    status, body = post_override(env, "ACME.B")
    assert status == 201, body
    assert built == valued == ["ACME"]
    main, snapshot = reviews_of(env, "ACME")
    assert main.kind == "made" and main.snapshot_id == snapshot.id
    with closing(env.connect()) as conn:
        same_reviewed_value(conn)


def test_the_main_ticker_carries_a_held_review_made_under_another_of_the_company_s_tickers(
    env: Env,
) -> None:
    """The founder's case: the company's held review was made under ACME while ACME.B was not
    linked, so ACME.B holds no row of it. A full refresh then makes ACME.B the main ticker and
    links ACME (here written by ``rule_classes``). The revalue carries the held review onto
    ACME.B's new snapshot, and ACME holds its copy at its own price."""
    with closing(env.connect()) as conn:
        company = company_id_of(conn, "ACME")
        assert company is not None
        rule_classes(conn, {company: ("ACME", [])}, env.last().id)
    status, body = post_override(env, "ACME")
    assert status == 201, body
    made_id = body["review"]["id"]
    with closing(env.connect()) as conn:
        assert latest_review(conn, "ACME.B") is None
        rule_classes(conn, {company: ("ACME.B", ["ACME"])}, env.last().id)
    made, _ = reviews_of(env, "ACME")
    refresh_id = env.refresh().run("revalue")
    main, on_main = reviews_of(env, "ACME.B")
    copy, on_copy = reviews_of(env, "ACME")
    assert (main.kind, main.made_id, main.snapshot_id) == ("held", made_id, on_main.id)
    assert on_main.refresh_id == refresh_id and on_main.source_snapshot_id is None
    assert (copy.kind, copy.made_id, copy.snapshot_id) == ("held", made_id, on_copy.id)
    assert on_copy.source_snapshot_id == on_main.id
    assert main.value == copy.value == made.value and made.value is not None
    assert (main.result.price, copy.result.price) == (90.0, 100.0)
    assert copy.price_to_value == pytest.approx(100.0 / made.value)
    with closing(env.connect()) as conn:
        log = review_log(conn, "ACME")
        assert log == review_log(conn, "ACME.B")  # the company's, under either ticker
        # the revalue's rows on the main ticker, its reading and its carry, and the write's:
        # ACME's copy writes none
        assert [(row.symbol, row.kind) for row in log] == [
            ("ACME.B", "held"),
            ("ACME.B", "reading"),
            ("ACME", "made"),
        ]
        assert log[0].review_id == main.id


@pytest.mark.parametrize("linked_first", [False, True])
def test_a_scoped_refresh_whose_main_ticker_fails_marks_the_linked_ticker_failed(
    env: Env,
    built: list[str],
    valued: list[str],
    linked_first: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Review Focus 3 on a scoped refresh, one fetch at a time: ACME's quote fails at every try,
    whether ACME.B's fetch ends before ACME's or after it. Both items read ``failed`` with ACME's
    reason, ACME.B's newest snapshot is the copy of ACME's refusal, and neither is valued."""
    if linked_first:
        real = run_module.company_symbols

        def reversed_symbols(conn: sqlite3.Connection, names: Any) -> tuple[str, ...]:
            return tuple(reversed(real(conn, names)))

        monkeypatch.setattr(run_module, "company_symbols", reversed_symbols)
    env.router.fail_once[("quote", "ACME")] = 99
    refresh_id = env.refresh(workers=1).run("scoped", ["ACME.B"])
    assert env.last().status == "done"
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    assert main.refusal is not None and main.refusal.startswith("data fetch failed")
    assert copy.refusal == main.refusal and copy.source_snapshot_id == main.id
    assert env.items(refresh_id) == [
        ("ACME", "failed", main.refusal),
        ("ACME.B", "failed", main.refusal),
    ]
    assert {"ACME", "ACME.B"}.isdisjoint([*built, *valued])


def test_a_429_before_the_main_ticker_marks_the_linked_ticker_failed_naming_it(
    env: Env, built: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """One fetch at a time, ACME.B, then AXLE, then ACME: ACME.B is fetched, AXLE's quote answers
    429 at every try, and the fetch stops with ACME still ``pending``. The value stage does not
    value ACME.B, and its item reads ``failed`` with a reason that names its main ticker."""
    monkeypatch.setattr(
        run_module, "company_symbols", lambda conn, names: ("ACME.B", "AXLE", "ACME")
    )
    env.router.fail_status = 429
    env.router.fail_once[("quote", "AXLE")] = 99
    refresh_id = env.refresh(workers=1).run("scoped", ["ACME", "AXLE"])
    assert env.last().status == "failed"
    items = {symbol: (status, error) for symbol, status, error in env.items(refresh_id)}
    assert items["ACME"] == ("pending", None)
    assert items["ACME.B"] == ("failed", "main ticker ACME not fetched")
    assert items["AXLE"] == ("failed", "data fetch incomplete: rate limited")
    assert "ACME" not in built and "ACME.B" not in built
    assert env.snapshot("ACME.B").refresh_id != refresh_id


def test_a_ticker_its_fetch_hides_is_skipped_and_its_company_valued_once(
    env_without_universe: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Finding 3 of the review: NEWT's profile gives ACME's CIK, and its first call fails at every
    try. The ``classes`` stage leaves NEWT with no row, so the universe admits it as a company of
    its own; the fetch stage reads its profile again and places it in ACME's company, neither main
    nor linked (``store.tickers.place``, rule 2). The value stage gives it the item ``skipped``,
    "share class", values ACME's company once, through ACME, and the counts hold."""
    env = env_without_universe
    serve_classes(env.router)
    [profile] = json.loads(env.router.symbol_bodies[("profile", "NEWT")])
    newt = [profile | {"cik": f"{1001:010d}"}]  # ACME's CIK
    env.router.symbol_bodies[("profile", "NEWT")] = json.dumps(newt).encode()
    env.router.fail_once[("profile", "NEWT")] = env.policy.refresh.attempts
    valued: list[str] = []
    real = run_module.value_company

    def spy(inputs: Any, *args: Any) -> Any:
        valued.append(inputs.symbol)
        return real(inputs, *args)

    monkeypatch.setattr(run_module, "value_company", spy)
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        assert "NEWT" in hidden_tickers(conn) and main_ticker(conn, "NEWT") == "ACME"
        assert latest_snapshot(conn, "NEWT") is None
    assert ("NEWT", "skipped", SHARE_CLASS) in env.items(refresh_id)
    assert sorted(valued) == ["ACME", "AXLE", "FIRB", "KRON", "MILD"]
    done = [p for p in env.progress if p.stage == "done"]
    # ACME, ACME.B, AXLE, FIRB, KRON, MILD
    assert done == [Progress(refresh_id, "done", 6, 0, 0, None)]


def test_a_scoped_refresh_of_a_ticker_its_fetch_hides_values_its_company(
    env: Env, built: list[str], valued: list[str]
) -> None:
    """Round 2 of the review: ACME.C, a new ticker of ACME's CIK, is named alone. Its fetch places
    it in ACME's company, neither main nor linked, so its item reads ``skipped``, "share class",
    and the refresh names its company in its place: ACME is valued once, on the facts the store
    holds, and ACME.B gets its copy."""
    serve_ticker(env.router, "ACME.C", "ACME", 0.5, 95.0)
    refresh_id = env.refresh().run("scoped", ["ACME.C"])
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        assert "ACME.C" in hidden_tickers(conn) and main_ticker(conn, "ACME.C") == "ACME"
        assert latest_snapshot(conn, "ACME.C") is None
    assert env.items(refresh_id) == [
        ("ACME", "valued", None),
        ("ACME.B", "valued", None),
        ("ACME.C", "skipped", SHARE_CLASS),
    ]
    assert built == valued == ["ACME"]
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    assert main.refresh_id == copy.refresh_id == refresh_id
    assert copy.source_snapshot_id == main.id
    done = [p for p in env.progress if p.stage == "done"]
    assert done == [Progress(refresh_id, "done", 2, 0, 0, None)]


def test_a_full_refresh_values_the_universe_it_admitted_when_a_fetch_hides_a_ticker(
    env_without_universe: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """As in the test above it, NEWT's first profile call fails and the second gives a CIK on
    file, here LONE.B's, a company the universe does not admit. A full refresh values the
    universe it admitted: NEWT's item reads ``skipped``, "share class", and LONE.B, NEWT's main
    ticker now, is not valued, since the refresh did not fetch it."""
    env = env_without_universe
    serve_classes(env.router)
    [profile] = json.loads(env.router.symbol_bodies[("profile", "NEWT")])
    newt = [profile | {"cik": f"{1999:010d}"}]  # LONE.B's CIK
    env.router.symbol_bodies[("profile", "NEWT")] = json.dumps(newt).encode()
    env.router.fail_once[("profile", "NEWT")] = env.policy.refresh.attempts
    built: list[str] = []
    real = run_module.build_inputs

    def spy(conn: sqlite3.Connection, symbol: str, *args: Any) -> Any:
        built.append(symbol)
        return real(conn, symbol, *args)

    monkeypatch.setattr(run_module, "build_inputs", spy)
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        assert "NEWT" in hidden_tickers(conn) and main_ticker(conn, "NEWT") == "LONE.B"
        assert latest_snapshot(conn, "LONE.B") is None
    items = {symbol: (status, error) for symbol, status, error in env.items(refresh_id)}
    assert items["NEWT"] == ("skipped", SHARE_CLASS) and "LONE.B" not in items
    assert "NEWT" not in built and "LONE.B" not in built
    done = [p for p in env.progress if p.stage == "done"]
    # ACME, ACME.B, AXLE, FIRB, KRON, MILD
    assert done == [Progress(refresh_id, "done", 6, 0, 0, None)]


def test_a_revalue_of_every_company_lists_no_hidden_ticker(env: Env, built: list[str]) -> None:
    """NEWT, admitted by the fixture's universe, joins LONE.B's company after it, neither main nor
    linked. A revalue of every company lists the latest universe's companies, which leave NEWT
    out (``latest_companies``): it has no item, and LONE.B, a company the universe does not
    admit, is not valued."""
    with closing(env.connect()) as conn:
        joining, into = company_id_of(conn, "NEWT"), company_id_of(conn, "LONE.B")
        assert joining is not None and into is not None
        merge(conn, joining, into)
        assert "NEWT" in hidden_tickers(conn) and main_ticker(conn, "NEWT") == "LONE.B"
    refresh_id = env.refresh().run("revalue")
    assert env.last().status == "done"
    assert [symbol for symbol, _, _ in env.items(refresh_id)] == [
        "ACME",
        "ACME.B",
        "AXLE",
        "FIRB",
        "KRON",
        "MILD",
    ]
    assert "NEWT" not in built and "LONE.B" not in built
