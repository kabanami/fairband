"""The Quality rank in the refresh (spec 2026-12-27 quality rank, 9): the value step writes each
company's record in the snapshot's transaction, a refused company's too, under its main ticker;
and the stage ``quality``, after the value stage, ranks the latest universe's companies. A full
refresh that ends ``done`` and a revalue of every company always rank; a scoped refresh, a revalue
of named companies (``revalue_company`` among them) and a full refresh a 429 stopped rank only
over a ranking of the current version on file; a refresh a cancel stopped ranks nothing.

The fixture universe's full refresh values ACME, AXLE, KRON and MILD and refuses NEWT, the
companies the ranking ranks; it refuses FIRB too, listed only, which the ranking leaves out
(``fixture_universe``). A ranking on file is ``support.quality.seed``'s where no test needs a full
refresh to make one.
"""

import json
import threading
from contextlib import closing
from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest
from fixture_classes import serve_classes
from fixture_universe import ADMITTED, LISTED_ONLY, MECHANICAL_MAINS, SCREENER
from refresh_env import Env
from support.quality import a_rank, seed

from fairband.engine.quality import REASONS, QualityYear
from fairband.refresh import run as run_module
from fairband.refresh.quality import quality_years
from fairband.refresh.run import Progress, revalue_company
from fairband.store.companies import latest_company
from fairband.store.db import transaction
from fairband.store.quality import QualityRow, RankingRow, quality_row, ranking_in_force
from fairband.store.snapshots import latest_snapshots
from fairband.store.tickers import main_ticker

RATE_LIMITED = "rate limited by FMP: stopped after 4 companies"
NO_DECILES = "no universe deciles yet"


def rows_of(env: Env, symbols: tuple[str, ...] = ADMITTED) -> dict[str, QualityRow | None]:
    with closing(env.connect()) as conn:
        return {symbol: quality_row(conn, symbol) for symbol in symbols}


def in_force(env: Env) -> RankingRow | None:
    with closing(env.connect()) as conn:
        return ranking_in_force(conn)


def stages(env: Env, refresh_id: int) -> list[str]:
    """The stages the refresh ``refresh_id`` went through, each once, in order."""
    return list(dict.fromkeys(p.stage for p in env.progress if p.refresh_id == refresh_id))


def forget_rankings(env: Env) -> None:
    """The store as a new version of the rank finds it: every row and every ranking of another
    version, so no ranking of the current version is on file."""
    with closing(env.connect()) as conn, transaction(conn):
        conn.execute("UPDATE quality SET version = 'fairband-quality/1'")
        conn.execute("UPDATE quality_rankings SET version = 'fairband-quality/1'")


def test_quality_years_reads_the_lines_by_their_names() -> None:
    """One year a fiscal year of ``annual_lines``' answer, oldest first: a year with no statement
    too, a year without a balance sheet, and a line not presented ``None``."""
    lines: dict[int, dict[str, dict[str, float | None]]] = {
        2023: {
            "income-annual": {
                "revenue": 1000.0,
                "grossProfit": 400.0,
                "netIncome": 150.0,
                "weightedAverageShsOutDil": 100.0,
            },
            "cashflow-annual": {
                "netCashProvidedByOperatingActivities": 250.0,
                "capitalExpenditure": -60.0,
                "stockBasedCompensation": 20.0,
            },
            "balance-annual": {"totalAssets": 1500.0, "shortTermDebt": 20.0, "longTermDebt": 300.0},
        },
        2024: {},
        2025: {
            "income-annual": {
                "grossProfit": 440.0,
                "netIncome": -15.0,
                "weightedAverageShsOutDil": 98.0,
            },
            "cashflow-annual": {
                "netCashProvidedByOperatingActivities": 275.0,
                "capitalExpenditure": -66.0,
                "stockBasedCompensation": None,
            },
        },
    }
    assert quality_years(lines) == (
        QualityYear(
            2023,
            gross_profit=400.0,
            total_assets=1500.0,
            cfo=250.0,
            capex=-60.0,
            stock_pay=20.0,
            net_income=150.0,
            shares_diluted=100.0,
            short_term_debt=20.0,
            long_term_debt=300.0,
            balance=True,
        ),
        QualityYear(2024),
        QualityYear(
            2025,
            gross_profit=440.0,
            cfo=275.0,
            capex=-66.0,
            net_income=-15.0,
            shares_diluted=98.0,
        ),
    )


def test_quality_years_reads_a_figure_that_is_not_finite_as_no_line() -> None:
    """An infinity or a NaN reads as a line not presented, so a record never holds one and its
    write never fails the company's valuation; the year keeps its other lines and its balance
    sheet."""
    nan, inf = float("nan"), float("inf")
    lines: dict[int, dict[str, dict[str, float | None]]] = {
        2025: {
            "income-annual": {
                "grossProfit": inf,
                "netIncome": nan,
                "weightedAverageShsOutDil": 98.0,
            },
            "cashflow-annual": {
                "netCashProvidedByOperatingActivities": 275.0,
                "capitalExpenditure": -inf,
                "stockBasedCompensation": nan,
            },
            "balance-annual": {"totalAssets": nan, "shortTermDebt": inf, "longTermDebt": 300.0},
        },
    }
    assert quality_years(lines) == (
        QualityYear(2025, cfo=275.0, shares_diluted=98.0, long_term_debt=300.0, balance=True),
    )


def test_a_full_refresh_writes_each_company_s_record_and_ranks(env_fixture_universe: Env) -> None:
    """Each company's row is the full refresh's record, and the ranking the refresh made, in the
    stage ``quality`` between the value stage and ``done``, gives it a rank or a reason."""
    env = env_fixture_universe
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        valued = [
            s.symbol for s in latest_snapshots(conn) if main_ticker(conn, s.symbol) == s.symbol
        ]
    assert sorted(valued) == list(ADMITTED)
    ranking = in_force(env)
    assert ranking is not None and ranking.refresh_id == refresh_id
    assert (ranking.ranked, ranking.unranked) == (len(MECHANICAL_MAINS), 0)
    for symbol, row in rows_of(env, MECHANICAL_MAINS).items():
        assert row is not None, symbol
        assert (row.refresh_id, row.ranking_id) == (refresh_id, ranking.id), symbol
        assert (row.rank is None) != (row.reason is None), symbol
        assert row.rank is not None or row.reason in REASONS, symbol
    assert stages(env, refresh_id)[-3:] == ["value", "quality", "done"]
    assert Progress(refresh_id, "quality", 0, 0, 0, None) in env.progress


def test_a_refused_company_gets_its_record(env: Env) -> None:
    """With no deciles on file each snapshot is a refusal; each company still has its record,
    read from its statements."""
    refresh_id = env.run(["ACME", "BOLT"])
    assert [refusal for _, _, refusal in env.snapshots()] == [NO_DECILES, NO_DECILES]
    for symbol, row in rows_of(env, ("ACME", "BOLT")).items():
        assert row is not None and row.refresh_id == refresh_id, symbol
        assert row.record.years, symbol


def test_a_revalue_of_every_company_ranks_and_moves_no_value(env_valued: Env) -> None:
    """With no ranking of the current version on file, as after the migration, a revalue of every
    company ranks them all, and no snapshot's value moves."""
    env = env_valued
    forget_rankings(env)
    before = {symbol: env.snapshot(symbol) for symbol in ADMITTED}
    refresh_id = env.refresh().run("revalue")
    after = {symbol: env.snapshot(symbol) for symbol in ADMITTED}
    assert all(row.refresh_id == refresh_id for row in after.values())
    assert {s: row.value for s, row in after.items()} == {s: row.value for s, row in before.items()}
    ranking = in_force(env)
    assert ranking is not None and ranking.refresh_id == refresh_id
    assert ranking.ranked + ranking.unranked == len(MECHANICAL_MAINS)
    assert stages(env, refresh_id)[-3:] == ["value", "quality", "done"]


def test_a_scoped_refresh_with_no_ranking_on_file_makes_none(env_with_deciles: Env) -> None:
    """It writes the company's record and enters the stage ``quality``, but makes no ranking of
    one company; it ends ``done``."""
    env = env_with_deciles
    refresh_id = env.run(["ACME"])
    row = env.last()
    assert (row.id, row.status, row.stage) == (refresh_id, "done", "done")
    acme = rows_of(env, ("ACME",))["ACME"]
    assert acme is not None and acme.refresh_id == refresh_id
    assert (acme.ranking_id, acme.rank, acme.reason) == (None, None, None)
    assert in_force(env) is None
    assert stages(env, refresh_id)[-3:] == ["value", "quality", "done"]


def test_a_scoped_refresh_over_another_version_s_ranking_makes_none(env_valued: Env) -> None:
    """The store as a restart on a new version of the rank finds it (spec 2026-12-27 quality
    windows, 2): every row and every ranking of the version before. A scoped refresh of ACME
    writes its record under the current version and makes no ranking, so ACME has no rank and
    the other companies still read as no row; a revalue of ACME alone makes none either."""
    env = env_valued
    forget_rankings(env)
    refresh_id = env.run(["ACME"])
    assert env.last().status == "done" and in_force(env) is None
    rows = rows_of(env)
    acme = rows["ACME"]
    assert acme is not None and acme.refresh_id == refresh_id
    assert (acme.ranking_id, acme.rank, acme.reason) == (None, None, None)
    assert [symbol for symbol, row in rows.items() if row is not None] == ["ACME"]
    again = env.refresh().run("revalue", ["ACME"])
    assert env.last().status == "done" and in_force(env) is None
    acme = rows_of(env, ("ACME",))["ACME"]
    assert acme is not None
    assert (acme.refresh_id, acme.ranking_id, acme.rank, acme.reason) == (again, None, None, None)


def test_a_scoped_refresh_ranks_again_over_a_ranking_on_file(env_valued: Env) -> None:
    """After the full refresh, a scoped refresh of ACME ranks every company of the universe
    again: ACME on its new record, the others on the full refresh's."""
    env = env_valued
    refresh_id = env.run(["ACME"])
    assert env.last().status == "done"
    ranking = in_force(env)
    assert ranking is not None and ranking.refresh_id == refresh_id
    assert ranking.ranked + ranking.unranked == len(MECHANICAL_MAINS)
    rows = rows_of(env)
    assert {s: row.ranking_id for s, row in rows.items() if row is not None} == dict.fromkeys(
        MECHANICAL_MAINS, ranking.id
    )
    assert {s: row.refresh_id for s, row in rows.items() if row is not None} == {
        s: refresh_id if s == "ACME" else 1 for s in MECHANICAL_MAINS
    }


def test_a_revalue_of_named_companies_follows_the_guard(env_with_deciles: Env) -> None:
    """On ACME's facts, which a scoped refresh stored: with no ranking on file a revalue of ACME
    writes its record and makes none; over a ranking on file it ranks the universe's two
    companies again."""
    env = env_with_deciles
    env.run(["ACME"])
    alone = env.refresh().run("revalue", ["ACME"])
    assert env.last().status == "done" and in_force(env) is None
    acme = rows_of(env, ("ACME",))["ACME"]
    assert acme is not None and (acme.refresh_id, acme.ranking_id) == (alone, None)
    assert stages(env, alone)[-3:] == ["value", "quality", "done"]
    with closing(env.connect()) as conn:
        seed(conn, alone, {"ACME": a_rank(), "BOLT": a_rank()})
    over = env.refresh().run("revalue", ["ACME"])
    ranking = in_force(env)
    assert ranking is not None and ranking.refresh_id == over
    assert (ranking.ranked, ranking.unranked) == (2, 0)
    acme = rows_of(env, ("ACME",))["ACME"]
    assert acme is not None and (acme.refresh_id, acme.ranking_id) == (over, ranking.id)


def test_revalue_company_ranks_over_a_ranking_on_file(
    env_with_deciles: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The moat class's revalue of ACME, on the facts a scoped refresh stored, enters the stage
    ``quality`` between the value stage and ``done``: with no ranking on file it writes ACME's
    record and makes none; over a ranking on file it ranks the universe's two companies again
    inside its caller's transaction."""
    env = env_with_deciles
    env.run(["ACME"])
    seen: list[str] = []
    set_stage = run_module.set_stage

    def record_stage(conn: Any, refresh_id: int, stage: str) -> None:
        seen.append(stage)
        set_stage(conn, refresh_id, stage)

    monkeypatch.setattr(run_module, "set_stage", record_stage)
    with closing(env.connect()) as conn:
        revalue_company(conn, "ACME", env.policy, env.tax, env.moat, env.clock)
    assert seen == ["moat", "value", "quality", "done"] and in_force(env) is None
    acme = rows_of(env, ("ACME",))["ACME"]
    assert acme is not None and (acme.refresh_id, acme.ranking_id) == (env.last().id, None)
    with closing(env.connect()) as conn:
        seed(conn, env.last().id, {"ACME": a_rank(), "BOLT": a_rank()})
    seen.clear()
    with closing(env.connect()) as conn, transaction(conn, immediate=True):
        revalue_company(conn, "ACME", env.policy, env.tax, env.moat, env.clock)
    assert seen == ["moat", "value", "quality", "done"]
    ranking = in_force(env)
    assert ranking is not None and ranking.refresh_id == env.last().id
    assert (ranking.ranked, ranking.unranked) == (2, 0)


def test_a_stopped_full_refresh_ranks_only_over_a_ranking_on_file(
    env_fixture_universe: Env,
) -> None:
    """The 429 of MILD's quote stops the fetch after four companies, and the companies fetched
    are valued (``test_full_refresh_rate_limited_saves_no_deciles``). With no ranking on file the
    refresh makes none; with one on file it ranks again. Each ends ``failed`` with its message, in
    the stage ``quality``."""
    env = env_fixture_universe
    env.router.fail_status = 429
    env.router.fail_once[("quote", "MILD")] = 99
    first = env.refresh(workers=1).run("full")
    row = env.last()
    assert (row.id, row.status, row.stage, row.message) == (
        first,
        "failed",
        "quality",
        RATE_LIMITED,
    )
    assert in_force(env) is None
    assert rows_of(env, ("ACME",))["ACME"] is not None
    with closing(env.connect()) as conn:
        seed(conn, first, {"ACME": a_rank(), "AXLE": a_rank()})
    second = env.refresh(workers=1).run("full")
    row = env.last()
    assert (row.id, row.status, row.stage, row.message) == (
        second,
        "failed",
        "quality",
        RATE_LIMITED,
    )
    ranking = in_force(env)
    assert ranking is not None and ranking.refresh_id == second
    # ACME and AXLE: of the three companies valued, FIRB, a bank listed only, is left out.
    assert ranking.ranked + ranking.unranked == 2


@pytest.mark.parametrize("limited", [False, True], ids=["revalue", "rate-limited"])
def test_a_cancelled_refresh_makes_no_ranking(env: Env, limited: bool) -> None:
    """A cancel read as the value stage starts stops it, and the ranking on file stays the one in
    force: in a revalue of every company, which ranks with none on file, and in the value stage of
    a scoped refresh a 429 stopped."""
    with closing(env.connect()) as conn:
        seed(conn, env.universe_id, {"ACME": a_rank()})
        before = ranking_in_force(conn)
    cancel = threading.Event()

    def stop_at_value(progress: Progress) -> None:
        if progress.stage == "value":
            cancel.set()

    refresh = env.refresh(workers=1, cancel=cancel, then=stop_at_value)
    if limited:
        env.router.fail_status = 429
        env.router.fail_symbols.add("BOLT")
        refresh_id = refresh.run("scoped", ["ACME", "BOLT"])
        row = env.last()
        expected = ("failed", "value", "rate limited by FMP: stopped after 2 companies")
        assert (row.status, row.stage, row.message) == expected
    else:
        refresh_id = refresh.run("revalue")
        assert (env.last().status, env.last().stage) == ("cancelled", "value")
    assert in_force(env) == before
    assert "quality" not in stages(env, refresh_id)


# Where AXLE's valuation raises: before the snapshot's transaction opens, or inside it, after its
# snapshot and its record are written; by the place of the inputs among the call's arguments.
FAILS_AT = {"value_company": 0, "follow_snapshot": 1}


@pytest.mark.parametrize("where", list(FAILS_AT))
def test_a_failed_company_keeps_its_row(
    env_valued: Env, monkeypatch: pytest.MonkeyPatch, where: str
) -> None:
    """AXLE's valuation raises in a revalue of every company, before the snapshot's transaction
    or inside it, where its record rolls back with its snapshot: it writes no record, its row on
    file stays, and the revalue's ranking ranks it on that row."""
    env = env_valued
    kept = rows_of(env, ("AXLE",))["AXLE"]
    assert kept is not None
    real = getattr(run_module, where)

    def boom(*args: Any, **kwargs: Any) -> Any:
        if args[FAILS_AT[where]].symbol == "AXLE":
            raise ValueError("no answer")
        return real(*args, **kwargs)

    monkeypatch.setattr(run_module, where, boom)
    refresh_id = env.refresh().run("revalue")
    assert ("AXLE", "failed", "valuation failed: ValueError: no answer") in env.items(refresh_id)
    ranking = in_force(env)
    assert ranking is not None and ranking.refresh_id == refresh_id
    axle = rows_of(env, ("AXLE",))["AXLE"]
    assert axle is not None
    assert (axle.refresh_id, axle.record, axle.recorded_at) == (1, kept.record, kept.recorded_at)
    assert axle.ranking_id == ranking.id and axle.rank is not None


def test_a_company_that_left_the_universe_leaves_the_table(env_valued: Env) -> None:
    """A second full refresh whose universe leaves MILD out (a manual exclusion) deletes MILD's row
    as it ranks the other four."""
    env = env_valued
    universe = replace(env.policy.universe, manual_exclusions=("MILD",))
    env.policy = replace(env.policy, universe=universe)
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    ranking = in_force(env)
    assert ranking is not None and ranking.refresh_id == refresh_id
    assert ranking.ranked + ranking.unranked == len(MECHANICAL_MAINS) - 1
    rows = rows_of(env)
    assert rows["MILD"] is None
    assert all(rows[s] is not None for s in MECHANICAL_MAINS if s != "MILD")


def test_the_ranking_leaves_out_a_listed_only_company(env_fixture_universe: Env) -> None:
    """Spec 2026-12-30 listed-only companies, 5.3: FIRB, a regional bank listed only, holds ACME's
    statements, so its record would rank. The full refresh's ranking leaves it out: it is not in
    the ranking's universe and holds no row, and the five mechanical companies' ranks are those of
    the full refresh whose screener does not list it."""
    env = env_fixture_universe
    env.refresh().run("full")
    assert env.last().status == "done"
    ranking = in_force(env)
    assert ranking is not None and ranking.ranked + ranking.unranked == len(MECHANICAL_MAINS)
    rows = rows_of(env)
    assert rows["FIRB"] is None
    ranks = {symbol: row.rank for symbol, row in rows.items() if row is not None}
    assert list(ranks) == list(MECHANICAL_MAINS) and None not in ranks.values()

    env.clock.now += timedelta(hours=25)  # past the screener's reuse
    mechanical = [row for row in SCREENER if row["symbol"] not in LISTED_ONLY]
    env.router.bodies["screener"] = json.dumps(mechanical).encode()
    env.refresh().run("full")
    assert env.last().status == "done"
    without = rows_of(env, MECHANICAL_MAINS)
    assert {symbol: row.rank for symbol, row in without.items() if row is not None} == ranks


def test_the_ranking_deletes_the_row_of_a_company_that_turned_listed_only(
    env_valued: Env,
) -> None:
    """Spec 2026-12-30 listed-only companies, 5.3: MILD holds a row from the full refresh that
    valued it. FMP then files it as a life insurer, so the next full refresh admits it listed
    only, and that refresh's ranking deletes MILD's row as it ranks the other four."""
    env = env_valued
    assert rows_of(env, ("MILD",))["MILD"] is not None
    env.clock.now += timedelta(hours=24)  # past the screener's reuse
    insurer = {"industry": "Insurance - Life", "sector": "Financial Services"}
    screener = [row | insurer if row["symbol"] == "MILD" else row for row in SCREENER]
    env.router.bodies["screener"] = json.dumps(screener).encode()
    refresh_id = env.refresh().run("full")
    assert env.last().status == "done"
    with closing(env.connect()) as conn:
        mild = latest_company(conn, "MILD")
    assert mild is not None and mild.listed_only
    ranking = in_force(env)
    assert ranking is not None and ranking.refresh_id == refresh_id
    assert ranking.ranked + ranking.unranked == len(MECHANICAL_MAINS) - 1
    rows = rows_of(env)
    assert rows["MILD"] is None
    assert all(rows[s] is not None for s in MECHANICAL_MAINS if s != "MILD")


def test_a_linked_ticker_s_valuation_writes_one_row(env_without_universe: Env) -> None:
    """ACME.B is linked to ACME (``fixture_classes``): the full refresh values the company once,
    and its one row is under ACME; the moat class's revalue named by ACME.B writes ACME's row."""
    env = env_without_universe
    serve_classes(env.router)
    refresh_id = env.refresh().run("full")
    assert ("ACME.B", "valued", None) in env.items(refresh_id)
    with closing(env.connect()) as conn:
        symbols = [r[0] for r in conn.execute("SELECT symbol FROM quality ORDER BY symbol")]
        ranking = ranking_in_force(conn)
        revalue_company(conn, "ACME.B", env.policy, env.tax, env.moat, env.clock)
        again = [r[0] for r in conn.execute("SELECT symbol FROM quality ORDER BY symbol")]
        acme = quality_row(conn, "ACME")
    assert symbols == again == list(MECHANICAL_MAINS)
    assert ranking is not None and ranking.ranked + ranking.unranked == len(MECHANICAL_MAINS)
    assert acme is not None and acme.refresh_id == env.last().id
