"""The web tests' fixtures, which the MCP tests share: the packaged policy, the engine's three test
companies valued under it, a migrated database that lists them in the universe of one finished full
refresh, and clients of an app over that database. The plain names they use are in
``support.web``; a directory's ``conftest.py`` imports the fixtures it uses from here.

AAPL is valued on the Mature Growth route; AAL, a Young Growth company with no mature peers, is
refused for its target margin; HGCO, the High Growth company, is valued on the revenue growth
route. ``secondaries`` stores a secondary valuation on each one's snapshot: on AAL's refused one
the fallback a report needs there (spec 13.3), on AAPL's and HGCO's valued ones a record made before
plan 3, which stays on file and fills nothing; a test module that submits reports asks for it. The
database holds no row and no ranking of the Quality rank, as a store at migration 018 before its
first ranking, so every row and detail has none; ``tests/web/test_quality_api.py`` seeds one
(``support.quality.seed``).

``moat_file`` is the moat table the database loads and the app reads, in place of the packaged
file (spec 2026-11-19 8.4, 8.6): each company on the class it is valued on (``MOAT_CLASSES``), AAPL
Wide and the others None. A test module may give its own; the database and the app then share it.
``verdicts`` records an agent's verdict on each company's class on its snapshot, the class it is
valued on, which a report needs there (spec 2026-11-19 8.7); a test module that submits reports
asks for it, and ``record_verdict`` records one on a snapshot a test writes. ``reviewed`` enters
the mechanical value of each valued company as its reviewed value, the review a report on a
valued company needs (the founder's ruling of 2026-12-04; ``method.md`` 14.6); a test module that
submits reports asks for it, and ``record_review`` makes one on a snapshot a test writes.
``owners_override`` stores an owner's applied override as the owner's Save stores one (spec
2026-12-05 valuation tab, 5.2 and 5.4), without the route's rules or recompute. ``list_only``
makes a company listed only, its universe rows naming no method (spec 2026-12-30 listed-only
companies, 5.2).

``stored_inputs`` stores the universe deciles under the full refresh and has the override routes
build each company's inputs as the database valued them (``reviews_api.build_inputs``), since the
database stores no statements; a test module whose routes build inputs asks for it on every test
(``pytest.mark.usefixtures``), and no other module meets it."""

import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from fairband.engine import METHOD_VERSION
from fairband.engine.classifier import Deciles
from fairband.engine.held import trailing_end_of
from fairband.engine.overrides import (
    RATE_RANGES,
    TAGS,
    OverrideTag,
    current_reading,
    owner_lifetime,
    unit_in,
)
from fairband.engine.rates import setting_of
from fairband.engine.review import Review
from fairband.engine.route import CompanyInputs, value_company
from fairband.engine.secondary import Part, secondary_value
from fairband.engine.types import ValuationResult, money_of
from fairband.policy import Moat, Policy, load_policy
from fairband.policy.moat import MoatTable
from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.policy.tax import TaxTable
from fairband.store.companies import insert_companies
from fairband.store.db import connect, migrate, transaction
from fairband.store.ledger import OWNER, Writer
from fairband.store.moat import load_moat_file, set_moat, set_snapshot
from fairband.store.overrides import insert_override
from fairband.store.refreshes import (
    create_refresh,
    finish_refresh,
    latest_deciles,
    save_deciles,
    set_stage,
)
from fairband.store.reviews import insert_review
from fairband.store.secondary import insert_secondary
from fairband.store.snapshots import insert_snapshot, latest_snapshot, snapshot_row
from fairband.web import reviews_api
from fairband.web.app import create_app
from support.engine_companies import (
    high_growth_inputs,
    mature_growth_inputs,
    universe_deciles,
    young_growth_inputs,
)
from support.moat import moat_table
from support.web import (
    CALIBRATION,
    CREATED,
    FINISHED,
    HOST,
    NOW,
    STARTED,
    TODAY,
    _company,
    _settings,
)

# The moat table's class of each company, the one it is valued on (``engine_companies.MOAT_FILE``).
MOAT_CLASSES: dict[str, Moat] = {"AAPL": "Wide", "AAL": "None", "HGCO": "None"}
# The agent whose moat verdicts ``verdicts`` and ``record_verdict`` record.
_AGENT = Writer("agent", "claude-opus-5-5", "claude-code/2.1")


@pytest.fixture
def policy() -> Policy:
    return load_policy()


@pytest.fixture
def moat_file() -> MoatTable:
    """The moat table the database loads and the app reads (module docstring)."""
    return moat_table(MOAT_CLASSES)


@pytest.fixture
def results(policy: Policy) -> dict[str, ValuationResult]:
    deciles = universe_deciles()
    valued = value_company(replace(mature_growth_inputs(), symbol="AAPL"), deciles, policy, TODAY)
    no_peers = replace(young_growth_inputs(), symbol="AAL", peers=())
    refused = value_company(no_peers, deciles, policy, TODAY)
    growth = value_company(high_growth_inputs(), deciles, policy, TODAY)
    assert valued.value is not None and refused.value is None
    assert growth.symbol == "HGCO" and growth.route == "revenue-growth"
    return {"AAPL": valued, "AAL": refused, "HGCO": growth}


@pytest.fixture
def db_path(
    tmp_path: Path, policy: Policy, results: dict[str, ValuationResult], moat_file: MoatTable
) -> Path:
    path = tmp_path / "data" / "fairband.db"
    with closing(connect(path)) as conn:
        migrate(conn)
        load_moat_file(conn, moat_file, CREATED)
        refresh_id = create_refresh(
            conn, "full", None, policy.version, METHOD_VERSION, STARTED, EMPTY_SETTINGS_HASH
        )
        insert_companies(
            conn,
            [
                _company("AAPL", refresh_id, "Mature Growth Co", Decimal(150_000_000_000)),
                _company("AAL", refresh_id, "Young Growth Co", Decimal(4_000_000_000)),
                _company("HGCO", refresh_id, "High Growth Co", Decimal(15_000_000_000)),
            ],
        )
        for result in results.values():
            insert_snapshot(conn, result, refresh_id, clock=lambda: CREATED)
        set_stage(conn, refresh_id, "done")
        finish_refresh(conn, refresh_id, "done", FINISHED, "3 valued or refused", CALIBRATION)
    return path


@pytest.fixture
def stored_inputs(db_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, CompanyInputs]:
    """The inputs the routes build for each company, by symbol; a test may change one, as a
    store change would (module docstring)."""
    with closing(connect(db_path)) as conn:
        save_deciles(conn, 1, universe_deciles(), CREATED)
    inputs = {
        "AAPL": replace(mature_growth_inputs(), symbol="AAPL"),
        "AAL": replace(young_growth_inputs(), symbol="AAL", peers=()),
        "HGCO": high_growth_inputs(),
    }

    def build(
        conn: sqlite3.Connection,
        symbol: str,
        policy: Policy,
        tax: TaxTable,
        today: date,
        deciles: Deciles | None = None,
    ) -> CompanyInputs:
        assert deciles is not None and deciles == latest_deciles(conn)  # the stored deciles
        return inputs[symbol]

    monkeypatch.setattr(reviews_api, "build_inputs", build)
    return inputs


@pytest.fixture
def secondaries(db_path: Path, policy: Policy) -> dict[str, int]:
    """The id of a secondary valuation on each company's snapshot, by symbol: the parts form on
    spec 20.1's path in hundreds of millions of dollars over a billion shares, the fixture's
    figures and not the company's. AAL's is the fallback its refused snapshot needs for a report;
    AAPL's and HGCO's stand for secondaries made before plan 3 on a valued company, which the
    secondary route now refuses (method 15.4) and which stay on file: stored here past the route,
    they fill no row and a report there need not name them."""
    fcff = tuple(x * 1e8 for x in (100.0, 105.0, 110.25, 115.7625, 121.550625))
    part = Part("the business", fcff, 0.03, None)
    valuation = secondary_value(
        parts=[part], debt=0.0, cash=0.0, shares=1e9, price=150.0, moat="Wide", policy=policy
    )
    writer = Writer("agent", "claude-opus-5-5", "claude-code/2.1")
    found = {}
    with closing(connect(db_path)) as conn:
        for symbol in ("AAPL", "AAL", "HGCO"):
            snapshot = latest_snapshot(conn, symbol)
            assert snapshot is not None
            found[symbol] = insert_secondary(
                conn,
                symbol,
                snapshot.id,
                [part],
                valuation,
                "a second view for the report",
                [{"kind": "filing", "ref": "10-K 2025", "note": None}],
                "none",
                "none",
                policy.version,
                policy.settings_hash,
                None,
                writer,
                CREATED,
            )
    return found


def record_verdict(db_path: Path, symbol: str, snapshot_id: int, moat: Moat = "Wide") -> None:
    """An agent's verdict on the company's class, ``moat``, recorded on snapshot ``snapshot_id`` as
    ``moat_set`` records it, without the write's revalue: the row the report's check reads (spec
    2026-11-19 8.7). A test keeps the class the snapshot is valued on, so the table and the
    snapshot agree."""
    filing = {"kind": "filing", "ref": "10-K 2025", "note": None}
    with closing(connect(db_path)) as conn:
        set_moat(conn, symbol, moat, _AGENT, "the class stands", [filing], CREATED)
        set_snapshot(conn, symbol, snapshot_id)


@pytest.fixture
def verdicts(db_path: Path) -> None:
    """An agent's verdict on each company's class, the one it is valued on (``MOAT_CLASSES``),
    recorded on its snapshot, as a report there needs (``record_verdict``)."""
    for symbol, moat in MOAT_CLASSES.items():
        with closing(connect(db_path)) as conn:
            snapshot = latest_snapshot(conn, symbol)
        assert snapshot is not None
        record_verdict(db_path, symbol, snapshot.id, moat)


def record_review(db_path: Path, symbol: str, snapshot_id: int | None = None) -> int:
    """The review of the mechanical value of the company's snapshot ``snapshot_id``, its latest
    when none is named: the made review Review again writes with no override applied, the
    snapshot's result with an empty bridge, without the route's rebuild of the inputs. A report
    on a valued company needs it (the founder's ruling of 2026-12-04; ``method.md`` 14.6). The
    review's id."""
    with closing(connect(db_path)) as conn:
        if snapshot_id is None:
            snapshot = latest_snapshot(conn, symbol)
        else:
            snapshot = snapshot_row(conn, snapshot_id)
        assert snapshot is not None and snapshot.value is not None
        agreed = Review(snapshot.result, snapshot.value, (), ())
        return insert_review(conn, agreed, symbol, snapshot.id, None, clock=lambda: CREATED)


def owners_override(db_path: Path, symbol: str, tag: OverrideTag, value: float | str) -> int:
    """The owner's applied override of ``symbol``'s ``tag`` at ``value``, made on the company's
    latest snapshot at ``NOW``, the app's clock: no reason and no evidence, the lifetime the
    input's (``owner_lifetime``), the engine's reading on the snapshot as its old value, a rate's
    the packaged policy's setting, and for a period-tied one that reading as the value it
    corrected, its period the snapshot's trailing period end. The override's id."""
    with closing(connect(db_path)) as conn:
        snapshot = latest_snapshot(conn, symbol)
        assert snapshot is not None
        result = snapshot.result
        rate = tag in RATE_RANGES
        old = setting_of(load_policy(), tag) if rate else current_reading(result, tag)
        lifetime = owner_lifetime(tag)
        tied = lifetime == "period-tied"
        end = trailing_end_of(result) if tied else None
        return insert_override(
            conn,
            symbol,
            tag,
            old,
            value,
            unit_in(TAGS[tag].unit, money_of(result)[1]),
            "",
            [],
            lifetime,
            None if end is None else end.isoformat(),
            old if tied else None,
            snapshot.id,
            OWNER,
            NOW,
            "applied",
            "",
        )


def list_only(db_path: Path, *symbols: str) -> None:
    """Every universe row of ``symbols`` names no method, as a full refresh writes the rows of a
    listed-only company's tickers (spec 2026-12-30 listed-only companies, 5.2): an admitted one is
    listed only."""
    marks = ", ".join("?" for _ in symbols)
    with closing(connect(db_path)) as conn, transaction(conn):
        conn.execute(f"UPDATE companies SET valued_by = NULL WHERE symbol IN ({marks})", symbols)


@pytest.fixture
def reviewed(db_path: Path) -> None:
    """The mechanical value of each valued company entered as its reviewed value on its snapshot
    (``record_review``), as a report there needs; AAL, which the route refuses, has none."""
    for symbol in MOAT_CLASSES:
        with closing(connect(db_path)) as conn:
            snapshot = latest_snapshot(conn, symbol)
        assert snapshot is not None
        if snapshot.value is not None:
            record_review(db_path, symbol, snapshot.id)


@pytest.fixture
def client_with_clock(
    tmp_path: Path, db_path: Path, policy: Policy, moat_file: MoatTable
) -> Iterator[Callable[[datetime], TestClient]]:
    """Makes a client of an app whose clock reads ``now``, reading ``moat_file``."""
    clients: list[TestClient] = []

    def make(now: datetime) -> TestClient:
        app = create_app(
            _settings(tmp_path, db_path),
            policy,
            lambda: connect(db_path),
            clock=lambda: now,
            moat=moat_file,
        )
        clients.append(TestClient(app, base_url=HOST))
        return clients[-1]

    yield make
    for c in clients:
        c.close()


@pytest.fixture
def client(client_with_clock: Callable[[datetime], TestClient]) -> TestClient:
    return client_with_clock(NOW)
