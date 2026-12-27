"""Refresh fixtures: a migrated temporary database, the policy, the vendor clients over the
fixture router of ``vendor_double`` with a settable clock and a sleep that records the seconds in
``sleeps`` and does not sleep, and the ``refresh_env.Env`` over them: ACME and BOLT listed
(``env``), with deciles and ACME's synthetic answers (``env_with_deciles``), no universe yet
(``env_without_universe``), the answers of ``fixture_universe`` served
(``env_fixture_universe``), and its full refresh run (``env_valued``). The FMP client is not paced
unless a test parametrizes ``fmp_calls_per_minute``."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fixture_universe import serve_universe
from refresh_env import Env
from synthetic import add_company, bodies, estimates_quarter
from vendor_double import FMP_KEY, Clients, Clock, Router

from fairband.engine.classifier import Deciles
from fairband.policy import Policy, load_policy
from fairband.policy.tax import load_tax_table
from fairband.store.db import connect, migrate
from fairband.store.refreshes import save_deciles
from fairband.vendors import fmp
from fairband.vendors.fmp import Fmp
from fairband.vendors.http import VendorHttp

NOW = datetime(2026, 11, 1, 9, 30, tzinfo=UTC)
GROWTH_EDGES = (-0.1, -0.05, 0.0, 0.03, 0.06, 0.09, 0.12, 0.18, 0.3)


@pytest.fixture
def conn(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(connect(tmp_path / "f.db")) as conn:
        migrate(conn)
        yield conn


@pytest.fixture
def policy() -> Policy:
    return load_policy()


@pytest.fixture
def router() -> Router:
    return Router()


@pytest.fixture
def clock() -> Clock:
    return Clock(NOW)


@pytest.fixture
def sleeps() -> list[float]:
    return []


@pytest.fixture
def fmp_calls_per_minute() -> float:
    """The FMP client's pace: 0, none, unless a test parametrizes it."""
    return 0.0


@pytest.fixture
def clients(
    router: Router, clock: Clock, policy: Policy, sleeps: list[float], fmp_calls_per_minute: float
) -> Iterator[Clients]:
    def http(base_url: str, secret: str, pace: float = 0.0) -> VendorHttp:
        return VendorHttp(
            base_url,
            [secret],
            policy.refresh,
            transport=router.transport,
            sleep=sleeps.append,
            clock=clock,
            calls_per_minute=pace,
        )

    with http(fmp.BASE_URL, FMP_KEY, fmp_calls_per_minute) as fmp_http:
        yield Clients(Fmp(fmp_http, FMP_KEY), (FMP_KEY,))


@pytest.fixture
def clients_with_500_on_quote(clients: Clients, router: Router) -> Clients:
    router.fail.add("quote")
    return clients


@pytest.fixture
def env(
    tmp_path: Path, clients: Clients, router: Router, clock: Clock, policy: Policy
) -> Iterator[Env]:
    """A universe that lists ACME and BOLT, the fixtures' companies."""
    db_path = tmp_path / "data" / "fairband.db"
    with closing(connect(db_path)) as conn:
        migrate(conn)
        universe_id = add_company(conn, symbols=("ACME", "BOLT"))
    yield Env(db_path, universe_id, clients, router, clock, policy, load_tax_table())


@pytest.fixture
def env_without_universe(
    tmp_path: Path, clients: Clients, router: Router, clock: Clock, policy: Policy
) -> Iterator[Env]:
    """No refresh has run: no universe rows, no deciles (``universe_id`` 0, so the first
    refresh is 1)."""
    db_path = tmp_path / "data" / "fairband.db"
    with closing(connect(db_path)) as conn:
        migrate(conn)
    yield Env(db_path, 0, clients, router, clock, policy, load_tax_table())


@pytest.fixture
def env_with_deciles(env: Env) -> Env:
    """Deciles stored under the universe's refresh, and ACME's twelve synthetic years with a full
    NTM consensus, so ACME is Mature Growth and gets a value."""
    payloads = {**bodies(), "estimates-quarter": estimates_quarter()}
    env.router.bodies.update({name: json.dumps(body).encode() for name, body in payloads.items()})
    deciles = Deciles(GROWTH_EDGES, (0.0,) * 9, 100, 100, None)
    with closing(env.connect()) as conn:
        save_deciles(conn, env.universe_id, deciles, env.clock())
    return env


@pytest.fixture
def env_fixture_universe(env_without_universe: Env) -> Env:
    serve_universe(env_without_universe.router)
    return env_without_universe


@pytest.fixture
def env_valued(env_without_universe: Env) -> Env:
    """The fixture universe after its full refresh (refresh 1), an hour later."""
    env = env_without_universe
    serve_universe(env.router)
    assert env.refresh().run("full") == 1
    env.router.calls.clear()
    env.router.symbol_calls.clear()
    env.progress.clear()
    env.clock.now += timedelta(hours=1)
    return env
