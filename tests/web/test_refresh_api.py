"""The refresh routes and the D11 guards through the app, on a temporary migrated database, with a
``RefreshWorker`` over FMP on a mock transport, and the ``serve`` command that builds them.
``fetch_company`` is replaced by a gate that holds each fetch until the test releases it, so a run
stays in its fetch stage while the test looks."""

import logging
import sqlite3
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from importlib import resources
from pathlib import Path
from typing import Any

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient
from support.moat import moat_table
from support.system import needs_linux_file_modes
from support.web import universe_row

from fairband import __main__ as cli
from fairband.config import DEFAULT_PORT, Keys, MissingKey, Settings
from fairband.engine import METHOD_VERSION
from fairband.engine.route import refusal_result
from fairband.policy import Policy, load_policy
from fairband.policy.settings import EMPTY_SETTINGS_HASH
from fairband.policy.tax import load_tax_table
from fairband.refresh import run as run_module
from fairband.refresh import run_price as run_price_module
from fairband.refresh.fetch import FetchOutcome
from fairband.refresh.run import Progress, Refresh
from fairband.refresh.worker import RefreshWorker
from fairband.schedule.prices import LivePrices, Quote
from fairband.schedule.scheduler import Scheduler
from fairband.store.companies import insert_companies
from fairband.store.db import connect, migrate
from fairband.store.refreshes import (
    Finished,
    create_refresh,
    finish_refresh,
    items,
    latest_refresh,
)
from fairband.store.settings import write_settings
from fairband.store.snapshots import insert_snapshot, latest_snapshot
from fairband.vendors import fmp as fmp_api
from fairband.vendors.fmp import Fmp
from fairband.vendors.http import VendorHttp
from fairband.vendors.limiter import RateLimiter
from fairband.web import app as app_module
from fairband.web.app import create_app

NOW = datetime(2026, 11, 1, 9, 30, tzinfo=UTC)
KEY = "fake-fmp-key-0002"  # not a real key
HOST = "http://127.0.0.1:8470"
POST = {"X-Fairband-Request": "1"}
MISSING_HEADER = {"detail": "missing X-Fairband-Request header"}
# The current refresh's answer before any run, from a server that holds an FMP key.
NO_RUN = {
    "refresh": None,
    "fmpKey": True,
    "last": None,
    "shown": None,
    "error": None,
    "recent": [],
}
# Each run's moat table, in place of the packaged file: the classes GuruFocus's Moat Scores gave
# the fixtures' companies before method 1.8.
MOAT = moat_table({"ACME": "Narrow", "BOLT": "None"})


class Gate:
    """Stands in for ``fetch_company``: each fetch waits for ``release``, then reports its symbol
    fetched with nothing called. ``holding`` makes another step wait the same way."""

    def __init__(self) -> None:
        self._entered = threading.Semaphore(0)
        self.release = threading.Event()

    def __call__(self, conn: Any, fmp: Any, symbol: str, *rest: Any) -> FetchOutcome:
        self._wait()
        return FetchOutcome(symbol, 0, 0, (), None)

    def holding[**P, R](self, function: Callable[P, R]) -> Callable[P, R]:
        """``function``, which waits for ``release`` before it runs, as a fetch does."""

        def held(*args: P.args, **kwargs: P.kwargs) -> R:
            self._wait()
            return function(*args, **kwargs)

        return held

    def _wait(self) -> None:
        self._entered.release()
        self.release.wait(5)

    def wait_entered(self, fetches: int) -> None:
        """Wait until ``fetches`` fetches have started."""
        for _ in range(fetches):
            assert self._entered.acquire(timeout=5)


def join_runs() -> None:
    """Wait for the run and fetch threads: no test leaves one running."""
    for thread in threading.enumerate():
        if thread.name.startswith("fairband-"):
            thread.join(5)
            assert not thread.is_alive(), thread.name


@pytest.fixture
def policy() -> Policy:
    return load_policy()


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    path = tmp_path / "data" / "fairband.db"
    with closing(connect(path)) as conn:
        migrate(conn)
    return path


@pytest.fixture
def fmp(policy: Policy) -> Iterator[Fmp]:
    """FMP over a transport that answers the screener with no rows and anything else 404."""

    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/company-screener"):
            return httpx.Response(200, json=[])
        return httpx.Response(404)

    transport = httpx.MockTransport(answer)
    with VendorHttp(
        fmp_api.BASE_URL, [KEY], policy.refresh, transport=transport, sleep=lambda _: None
    ) as http:
        yield Fmp(http, KEY)


@pytest.fixture
def gate(monkeypatch: pytest.MonkeyPatch) -> Iterator[Gate]:
    gate = Gate()
    monkeypatch.setattr(run_module, "fetch_company", gate)
    yield gate
    gate.release.set()
    join_runs()


@pytest.fixture
def worker(db_path: Path, fmp: Fmp, policy: Policy, gate: Gate) -> Iterator[RefreshWorker]:
    tax = load_tax_table()

    def make_refresh(cancel: threading.Event, on_progress: Callable[[Progress], None]) -> Refresh:
        return Refresh(
            lambda: connect(db_path),
            fmp,
            policy,
            tax,
            lambda: NOW,
            cancel,
            on_progress,
            [KEY],
            moat=MOAT,
        )

    worker = RefreshWorker(make_refresh)  # waits up to 5 s for a given-up fetch to end
    yield worker
    worker.cancel()
    gate.release.set()
    join_runs()


def make_client(
    tmp_path: Path,
    db_path: Path,
    policy: Policy,
    worker: RefreshWorker | None,
    has_fmp_key: bool = True,
) -> TestClient:
    settings = Settings(tmp_path / "data", tmp_path / "config", db_path, DEFAULT_PORT)
    app = create_app(
        settings,
        policy,
        lambda: connect(db_path),
        worker,
        clock=lambda: NOW,
        has_fmp_key=has_fmp_key,
    )
    return TestClient(app, base_url=HOST)


@pytest.fixture
def client_with_worker(
    tmp_path: Path, db_path: Path, policy: Policy, worker: RefreshWorker
) -> Iterator[TestClient]:
    with make_client(tmp_path, db_path, policy, worker) as client:
        yield client


@pytest.fixture
def client_without_worker(tmp_path: Path, db_path: Path, policy: Policy) -> Iterator[TestClient]:
    with make_client(tmp_path, db_path, policy, None) as client:
        yield client


@pytest.fixture
def client_without_key(
    tmp_path: Path, db_path: Path, policy: Policy, gate: Gate
) -> Iterator[TestClient]:
    """The app as ``serve`` builds it with no FMP key: told so, with a worker that builds each run
    keyless and so runs a revalue only."""
    tax = load_tax_table()
    worker = RefreshWorker(
        lambda cancel, on_progress: cli.make_refresh(
            lambda: connect(db_path), None, tax, cancel, on_progress, moat=MOAT
        )
    )
    with make_client(tmp_path, db_path, policy, worker, has_fmp_key=False) as client:
        yield client
    worker.cancel()
    gate.release.set()
    join_runs()


def start(client: TestClient, **body: Any) -> httpx.Response:
    return client.post("/api/refresh", json=body, headers=POST)


def current(client: TestClient) -> dict[str, Any]:
    response = client.get("/api/refresh/current")
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def test_api_start_status_cancel(client_with_worker: TestClient, gate: Gate, db_path: Path) -> None:
    client = client_with_worker
    response = start(client, kind="scoped", symbols=["ACME", "BOLT"])
    assert (response.status_code, response.json()) == (200, {"refreshId": 1})
    gate.wait_entered(2)  # both fetching: the run starts no other until one ends
    assert current(client) == {
        "refresh": {
            "id": 1,
            "kind": "scoped",
            "symbols": ["ACME", "BOLT"],
            "stage": "fetch",
            "done": 0,
            "failed": 0,
            "remaining": 2,
            "current": None,
            "automatic": False,
        },
        "fmpKey": True,
    }
    with closing(connect(db_path)) as conn:  # the progress is on the record too
        assert [(i.symbol, i.status) for i in items(conn, 1)] == [
            ("ACME", "fetching"),
            ("BOLT", "fetching"),
        ]

    response = client.post("/api/refresh/cancel", headers=POST)
    assert (response.status_code, response.json()) == (200, {"cancelled": True})
    gate.release.set()
    join_runs()  # the fetches in flight finish; the run ends cancelled with no value stage
    cancelled = {
        "id": 1,
        "kind": "scoped",
        "symbols": ["ACME", "BOLT"],
        "status": "cancelled",
        "stage": "fetch",
        "startedAt": "2026-11-01T09:30:00+00:00",
        "finishedAt": "2026-11-01T09:30:00+00:00",
        "message": None,
        "calibration": None,
    }
    assert current(client) == {
        "refresh": None,
        "fmpKey": True,
        "last": cancelled,
        "shown": cancelled,
        "error": None,
        "recent": [{"id": 1, "kind": "scoped", "symbols": ["ACME", "BOLT"], "status": "cancelled"}],
    }
    # A cancel with no run alive changes nothing.
    assert client.post("/api/refresh/cancel", headers=POST).json() == {"cancelled": True}


def test_api_refuses_second_refresh(
    client_with_worker: TestClient, gate: Gate, db_path: Path
) -> None:
    client = client_with_worker
    first = start(client, kind="scoped", symbols=["ACME"]).json()["refreshId"]
    gate.wait_entered(1)
    response = start(client, kind="full")
    assert (response.status_code, response.json()) == (409, {"running": first})
    gate.release.set()
    join_runs()
    assert current(client)["last"]["status"] == "done"

    # A refresh another process runs (the command) is refused the same way.
    with closing(connect(db_path)) as conn:
        other = create_refresh(
            conn, "scoped", ["BOLT"], "fairband-policy-v1", METHOD_VERSION, NOW, EMPTY_SETTINGS_HASH
        )
    response = start(client, kind="scoped", symbols=["ACME"])
    assert (response.status_code, response.json()) == (409, {"running": other})


def test_api_second_refresh_refused_at_once(client_with_worker: TestClient, gate: Gate) -> None:
    """During a live run the 409 comes at once: the worker's 5-second wait is only for the
    fetches a run that already ended gave up."""
    client = client_with_worker
    first = start(client, kind="scoped", symbols=["ACME"]).json()["refreshId"]
    gate.wait_entered(1)
    began = time.monotonic()
    response = start(client, kind="scoped", symbols=["BOLT"])
    elapsed = time.monotonic() - began
    assert (response.status_code, response.json()) == (409, {"running": first})
    assert elapsed < 0.5


@pytest.mark.parametrize(
    ("body", "detail"),
    [
        ({"kind": "weekly"}, "unknown refresh kind: weekly"),
        ({"kind": "scoped"}, "a scoped refresh needs symbols"),
        ({"kind": "scoped", "symbols": []}, "a scoped refresh needs symbols"),
        ({"kind": "price", "symbols": ["ACME"]}, "a price refresh takes no symbols"),
        ({"kind": "full", "symbols": ["ACME"]}, "a full refresh takes no symbols"),
    ],
)
def test_api_refresh_bad_request_400(
    client_with_worker: TestClient, db_path: Path, body: dict[str, Any], detail: str
) -> None:
    response = client_with_worker.post("/api/refresh", json=body, headers=POST)
    assert (response.status_code, response.json()) == (400, {"detail": detail})
    with closing(connect(db_path)) as conn:
        assert latest_refresh(conn) is None


@pytest.mark.parametrize(
    ("content", "detail"),
    [
        ('{"symbols": ["ACME"]}', "kind: Field required"),
        ('{"kind": 3}', "kind: Input should be a valid string"),
        ('{"kind": "scoped", "symbols": "ACME"}', "symbols: Input should be a valid list"),
        ('{"kind": "scoped", "symbols": [3]}', "symbols.0: Input should be a valid string"),
        ('{"kind": ', "body: JSON decode error"),
        ("", "body: Field required"),
    ],
)
def test_api_invalid_body_400(
    client_with_worker: TestClient, db_path: Path, content: str, detail: str
) -> None:
    headers = {**POST, "Content-Type": "application/json"}
    response = client_with_worker.post("/api/refresh", content=content, headers=headers)
    assert (response.status_code, response.json()) == (400, {"detail": detail})
    with closing(connect(db_path)) as conn:
        assert latest_refresh(conn) is None


def test_api_reports_the_last_error(client_with_worker: TestClient) -> None:
    """The mock screener answers no rows: the full refresh fails in its universe stage."""
    client = client_with_worker
    refresh_id = start(client, kind="full").json()["refreshId"]
    join_runs()
    body = current(client)
    assert body["refresh"] is None
    assert body["last"]["id"] == refresh_id
    assert (body["last"]["status"], body["last"]["stage"]) == ("failed", "universe")
    assert body["last"]["message"] == body["error"] == "ValueError: screener returned no rows"


def test_api_price_refresh_starts(client_with_worker: TestClient, db_path: Path) -> None:
    """With no universe yet, the price refresh quotes every company with a snapshot. The mock
    FMP answers the quote 404: ACME fails and keeps its snapshot, and the run is done."""
    with closing(connect(db_path)) as conn:
        scoped = create_refresh(
            conn, "scoped", ["ACME"], "fairband-policy-v1", METHOD_VERSION, NOW, EMPTY_SETTINGS_HASH
        )
        refused = refusal_result("ACME", "no universe deciles yet", load_policy(), NOW.date())
        insert_snapshot(conn, refused, scoped, clock=lambda: NOW)
        finish_refresh(conn, scoped, "done", NOW)
    client = client_with_worker
    response = start(client, kind="price")
    assert (response.status_code, response.json()) == (200, {"refreshId": scoped + 1})
    join_runs()
    last = current(client)["last"]
    assert (last["id"], last["kind"], last["status"], last["stage"]) == (
        scoped + 1,
        "price",
        "done",
        "done",
    )
    assert last["calibration"] == {"total": 1, "repriced": 0, "failed": 1, "skipped": 0}
    with closing(connect(db_path)) as conn:
        [item] = items(conn, scoped + 1)
        snapshot = latest_snapshot(conn, "ACME")
    assert (item.symbol, item.status) == ("ACME", "failed")
    assert item.error is not None and item.error.startswith("quote failed: VendorError: GET ")
    assert "404" in item.error and KEY not in item.error
    assert snapshot is not None and snapshot.refresh_id == scoped  # no new row


def test_api_revalue_with_symbols(client_with_worker: TestClient, db_path: Path) -> None:
    """A revalue that names companies values those alone (spec 2026-11-19 8.6), with no fetch:
    the store holds no facts for ACME, so its snapshot is the engine's refusal. The record names
    ACME and, as a scoped refresh's, saves no calibration."""
    client = client_with_worker
    response = start(client, kind="revalue", symbols=["ACME"])
    assert (response.status_code, response.json()) == (200, {"refreshId": 1})
    join_runs()
    last = current(client)["last"]
    assert (last["id"], last["kind"], last["status"], last["stage"]) == (
        1,
        "revalue",
        "done",
        "done",
    )
    assert last["calibration"] is None
    with closing(connect(db_path)) as conn:
        record = latest_refresh(conn)
        assert record is not None and record.symbols == ("ACME",)
        assert [(i.symbol, i.status) for i in items(conn, 1)] == [("ACME", "valued")]
        snapshot = latest_snapshot(conn, "ACME")
    assert snapshot is not None and (snapshot.refresh_id, snapshot.value) == (1, None)


@pytest.mark.parametrize("symbols", [["ACME"], None])
def test_a_run_names_its_companies_while_it_runs_and_after(
    client_with_worker: TestClient,
    gate: Gate,
    monkeypatch: pytest.MonkeyPatch,
    symbols: list[str] | None,
) -> None:
    """The page locks for a run of the whole screen alone (spec 2026-11-23 refresh experience,
    4.1), and a revalue can be either: one of ACME names it, and one of every company names none,
    while it runs, in the last refresh's record and at the head of the newest runs, which the
    page reads to follow a run that ended between two of its reads (4.3). A price refresh names
    none. The revalue's moat stage waits on the gate, as a fetch does."""
    client = client_with_worker
    assert start(client, kind="price").json() == {"refreshId": 1}
    join_runs()
    price = current(client)["last"]
    assert (price["kind"], price["status"], price["symbols"]) == ("price", "done", None)

    monkeypatch.setattr(run_module, "load_moat_file", gate.holding(run_module.load_moat_file))
    assert start(client, kind="revalue", symbols=symbols).json() == {"refreshId": 2}
    gate.wait_entered(1)
    assert current(client) == {
        "refresh": {
            "id": 2,
            "kind": "revalue",
            "symbols": symbols,
            "stage": "moat",
            "done": 0,
            "failed": 0,
            "remaining": 0,
            "current": None,
            "automatic": False,
        },
        "fmpKey": True,
    }
    gate.release.set()
    join_runs()
    body = current(client)
    assert (body["last"]["id"], body["last"]["status"], body["last"]["symbols"]) == (
        2,
        "done",
        symbols,
    )
    assert body["recent"] == [
        {"id": 2, "kind": "revalue", "symbols": symbols, "status": "done"},
        {"id": 1, "kind": "price", "symbols": None, "status": "done"},
    ]


def test_a_run_the_scheduler_started_says_so_while_it_runs(
    client_with_worker: TestClient,
    worker: RefreshWorker,
    gate: Gate,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A run started as the scheduler's own (spec 2026-11-27 automatic refresh, 4.1) answers
    ``automatic`` while it is alive, and nothing of it once it ended: the record does not say who
    started a run. A run started from a request is not automatic. The price run's read of the
    snapshots waits on the gate, as a fetch does."""
    client = client_with_worker
    monkeypatch.setattr(
        run_price_module, "latest_snapshots", gate.holding(run_price_module.latest_snapshots)
    )
    assert worker.start("price", automatic=True) == 1
    gate.wait_entered(1)
    alive = current(client)["refresh"]
    assert (alive["id"], alive["kind"], alive["automatic"]) == (1, "price", True)
    assert worker.automatic()
    gate.release.set()
    join_runs()
    assert not worker.automatic()
    body = current(client)
    assert body["refresh"] is None and (body["last"]["id"], body["last"]["status"]) == (1, "done")
    assert "automatic" not in body["last"] and "automatic" not in body["recent"][0]

    gate.release.clear()
    assert start(client, kind="price").json() == {"refreshId": 2}
    gate.wait_entered(1)
    assert current(client)["refresh"]["automatic"] is False
    assert not worker.automatic()


def test_the_newest_runs_are_read_with_no_run_alive_alone(
    client_with_worker: TestClient, gate: Gate, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The route reads the newest runs only with no run alive, where it answers them: the reads
    every 2 seconds under a run answer the progress alone (spec 2026-11-23 refresh experience,
    4.3), and the answers are as before."""
    client = client_with_worker
    read: list[int] = []
    recent = app_module.recent_refreshes

    def counted(conn: sqlite3.Connection) -> list[Any]:
        read.append(1)
        return recent(conn)

    assert start(client, kind="price").json() == {"refreshId": 1}
    join_runs()
    monkeypatch.setattr(app_module, "recent_refreshes", counted)
    monkeypatch.setattr(run_module, "load_moat_file", gate.holding(run_module.load_moat_file))
    assert start(client, kind="revalue").json() == {"refreshId": 2}
    gate.wait_entered(1)
    alive = current(client)["refresh"]
    assert (alive["id"], alive["kind"], alive["symbols"]) == (2, "revalue", None)
    assert read == []
    gate.release.set()
    join_runs()
    assert current(client)["recent"] == [
        {"id": 2, "kind": "revalue", "symbols": None, "status": "done"},
        {"id": 1, "kind": "price", "symbols": None, "status": "done"},
    ]
    assert read == [1]


def test_recent_holds_the_twenty_newest_runs(
    client_without_worker: TestClient, db_path: Path
) -> None:
    """With no run alive the route answers the 20 newest runs, the newest first, each with its
    id, kind, companies and status (spec 2026-11-23 refresh experience, 4.3)."""
    with closing(connect(db_path)) as conn:
        for n in range(25):
            kind, named = ("scoped", ["ACME"]) if n % 2 else ("full", None)
            refresh_id = create_refresh(
                conn, kind, named, "fairband-policy-v1", METHOD_VERSION, NOW, EMPTY_SETTINGS_HASH
            )
            finish_refresh(conn, refresh_id, "done", NOW)
    recent = current(client_without_worker)["recent"]
    assert [run["id"] for run in recent] == list(range(25, 5, -1))
    assert recent[:2] == [
        {"id": 25, "kind": "full", "symbols": None, "status": "done"},
        {"id": 24, "kind": "scoped", "symbols": ["ACME"], "status": "done"},
    ]


def test_api_without_worker_503(client_without_worker: TestClient) -> None:
    client = client_without_worker
    response = start(client, kind="full")
    assert response.status_code == 503
    assert response.json() == {"detail": "no refresh worker"}
    assert current(client) == NO_RUN
    assert client.post("/api/refresh/cancel", headers=POST).json() == {"cancelled": True}


def test_the_answer_says_that_the_server_holds_no_key(
    client_without_key: TestClient, gate: Gate, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Whether the server holds an FMP key is a fact of the server, not of a run (spec 2026-11-27
    automatic refresh, 4.6 point 15): ``fmpKey`` stands beside ``refresh`` with no run alive and
    with one, never inside the run's progress. The revalue's moat stage waits on the gate, as a
    fetch does."""
    client = client_without_key
    assert client.get("/api/refresh/current").json()["fmpKey"] is False
    assert current(client) == NO_RUN | {"fmpKey": False}
    monkeypatch.setattr(run_module, "load_moat_file", gate.holding(run_module.load_moat_file))
    assert start(client, kind="revalue").json() == {"refreshId": 1}
    gate.wait_entered(1)
    alive = current(client)
    assert (alive["refresh"]["kind"], alive["fmpKey"]) == ("revalue", False)
    assert set(alive) == {"refresh", "fmpKey"} and "fmpKey" not in alive["refresh"]


def test_make_refresh_reads_the_overlay_per_run(db_path: Path) -> None:
    """The server's worker builds each run under the effective policy read as it starts: a
    setting saved between two runs is the second's. Without keys it builds no client."""
    tax = load_tax_table()

    def conn_factory() -> sqlite3.Connection:
        return connect(db_path)

    first = cli.make_refresh(conn_factory, None, tax, threading.Event(), lambda p: None, moat=MOAT)
    with closing(connect(db_path)) as conn:
        saved = write_settings(conn, {"required_return": 0.1}, None, NOW)
    second = cli.make_refresh(conn_factory, None, tax, threading.Event(), lambda p: None, moat=MOAT)
    assert first._moat is second._moat is MOAT  # the server's table, read as it started
    assert first._policy.settings_hash == EMPTY_SETTINGS_HASH
    assert second._policy.settings_hash == saved.settings_hash != EMPTY_SETTINGS_HASH
    assert (first._policy.required_return, second._policy.required_return) == (0.09, 0.1)
    assert (second._fmp, second._secrets) == (None, ())
    second.close()  # no client to close


def test_make_refresh_builds_the_clients_from_the_effective_policy(
    db_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With an FMP key each run builds a client of its own, from the policy it runs under (the
    pace is a setting), and ``Refresh.close`` closes it, once. Given the server's limiter, the
    run paces it to that policy and hands it to its FMP client."""
    closed: list[str] = []

    class Client:
        def __init__(self, name: str) -> None:
            self.name = name

        def close(self) -> None:
            closed.append(self.name)

    built: list[tuple[Keys, Policy, RateLimiter | None]] = []

    def clients(
        keys: Keys, policy: Policy, *, limiter: RateLimiter | None = None
    ) -> tuple[Any, tuple[str, ...]]:
        built.append((keys, policy, limiter))
        return Client("fmp"), (KEY,)

    monkeypatch.setattr(cli, "build_clients", clients)
    with closing(connect(db_path)) as conn:
        changes = {"required_return": 0.1, "refresh.fmp_calls_per_minute": 600}
        saved = write_settings(conn, changes, None, NOW)
    keys = Keys(fmp=KEY)
    limiter = RateLimiter(2850, lambda: NOW, lambda _: None)
    tax = load_tax_table()
    refresh = cli.make_refresh(
        lambda: connect(db_path), keys, tax, threading.Event(), lambda p: None, moat=MOAT
    )
    shared = cli.make_refresh(
        lambda: connect(db_path), keys, tax, threading.Event(), lambda p: None, limiter, MOAT
    )
    [(given, policy, own), (_, _, passed)] = built
    assert given is keys and policy == refresh._policy
    assert policy.settings_hash == saved.settings_hash
    assert refresh._secrets == (KEY,) and closed == []
    # The server's runs share its limiter, paced to the policy each one runs under.
    assert own is None and passed is limiter and limiter.calls_per_minute == 600
    shared.close()
    closed.clear()
    refresh.close()
    refresh.close()
    assert closed == ["fmp"]


def test_start_full_without_a_key_is_400_not_503(
    tmp_path: Path, db_path: Path, policy: Policy
) -> None:
    """The server builds its worker without an FMP key too: a refresh that fetches is a 400 that
    names the keys file, before any record; a revalue runs, keyless."""
    tax = load_tax_table()
    worker = RefreshWorker(
        lambda cancel, on_progress: cli.make_refresh(
            lambda: connect(db_path), None, tax, cancel, on_progress, moat=MOAT
        )
    )
    with make_client(tmp_path, db_path, policy, worker) as client:
        response = start(client, kind="full")
        assert (response.status_code, response.json()) == (400, {"detail": str(MissingKey("fmp"))})
        assert response.json()["detail"].startswith("no fmp key")
        with closing(connect(db_path)) as conn:
            assert latest_refresh(conn) is None
        response = start(client, kind="revalue")
        assert (response.status_code, response.json()) == (200, {"refreshId": 1})
        join_runs()
        body = current(client)
    last = body["last"]
    assert (last["kind"], last["status"], body["error"]) == ("revalue", "done", None)


def test_start_under_a_stored_setting_outside_its_range_is_400(
    tmp_path: Path, db_path: Path, policy: Policy
) -> None:
    """A stored setting outside its range: the worker cannot build the run's policy, so the
    start is a 400 naming the setting, before any record, and the server stays up."""
    tax = load_tax_table()
    with closing(connect(db_path)) as conn, conn:
        conn.execute(
            "INSERT INTO settings (name, value, changed_at) VALUES ('required_return', '0.5', ?)",
            (NOW.isoformat(),),
        )
    worker = RefreshWorker(
        lambda cancel, on_progress: cli.make_refresh(
            lambda: connect(db_path), None, tax, cancel, on_progress, moat=MOAT
        )
    )
    with make_client(tmp_path, db_path, policy, worker) as client:
        response = start(client, kind="revalue")
        assert response.status_code == 400
        detail = response.json()["detail"]
        assert detail == (
            "settings: required_return: must be from 4% to 20%; reset it on the Settings page"
        )
        assert current(client) == NO_RUN


def test_start_closes_the_previous_runs_clients(db_path: Path, policy: Policy) -> None:
    """Each run holds its own clients until the next start closes them, once the run's thread
    has ended, and closes them once; a run refused at its start closes its own at once."""
    tax = load_tax_table()
    closed: list[int] = []
    made: list[Refresh] = []

    def make_refresh(cancel: threading.Event, on_progress: Callable[[Progress], None]) -> Refresh:
        number = len(made) + 1
        refresh = Refresh(
            lambda: connect(db_path),
            None,
            policy,
            tax,
            lambda: NOW,
            cancel,
            on_progress,
            (),
            lambda: closed.append(number),
            moat=MOAT,
        )
        made.append(refresh)
        return refresh

    worker = RefreshWorker(make_refresh)
    assert worker.start("revalue") == 1
    join_runs()
    assert closed == []
    with pytest.raises(ValueError, match="no fmp key"):
        worker.start("full")  # the first run's clients close; the second, refused, closes its own
    assert closed == [1, 2]
    assert worker.start("revalue") == 2  # the third Refresh; the first's are closed already
    join_runs()
    assert closed == [1, 2]
    assert worker.start("revalue") == 3
    join_runs()
    assert (closed, len(made)) == ([1, 2, 3], 4)


def test_post_without_the_request_header_403(client_with_worker: TestClient, db_path: Path) -> None:
    """D11: a cross-site form cannot send a custom header, nor a cross-origin script without a
    CORS preflight the app never answers."""
    client = client_with_worker
    for headers in ({}, {"X-Fairband-Request": "0"}):
        response = client.post("/api/refresh", json={"kind": "full"}, headers=headers)
        assert (response.status_code, response.json()) == (403, MISSING_HEADER)
        response = client.post("/api/refresh/cancel", headers=headers)
        assert (response.status_code, response.json()) == (403, MISSING_HEADER)
    with closing(connect(db_path)) as conn:
        assert latest_refresh(conn) is None


def test_untrusted_host_400(client_with_worker: TestClient) -> None:
    """D11: a page on another name that resolves to 127.0.0.1 (DNS rebinding) cannot read."""
    client = client_with_worker
    for path in ("/", "/api/screen", "/api/refresh/current"):
        response = client.get(path, headers={"Host": "evil.example"})
        assert response.status_code == 400, path
    assert (
        client.post("/api/refresh/cancel", headers={**POST, "Host": "evil.example"}).status_code
        == 400
    )
    for host in ("127.0.0.1:8470", "localhost:8470", "localhost"):
        assert client.get("/api/refresh/current", headers={"Host": host}).status_code == 200


def test_app_js_posts_with_the_request_header() -> None:
    script = resources.files("fairband.web").joinpath("static", "app.js").read_text("utf-8")
    assert "'X-Fairband-Request': '1'" in script


def test_controls_js_calibration_reads_flagged() -> None:
    """The page's status line counts the companies valued of those admitted (goal 7), and its
    Details ▾ names those a classifier check flagged (growth-routes spec 6.1):
    ``3 of 4 valued``, then ``3 flagged by a classifier check`` in the menu. The browser check
    renders it."""
    script = resources.files("fairband.web").joinpath("static", "controls.js").read_text("utf-8")
    assert "count(c.valued), ' of ', count(c.total), ' valued'" in script
    assert "count(c.flagged) + ' flagged by a classifier check'" in script


# --- python -m fairband serve ----------------------------------------------------------------


def serve_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[Any]:
    """Point ``serve`` at a temporary data and config directory, with no key in the environment
    and the tests' moat table in place of the packaged file, and stand in for uvicorn: while
    "serving", it starts a full refresh through the app and reads the result; the list gets the
    response and the body."""
    monkeypatch.setenv("FAIRBAND_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.delenv("FAIRBAND_FMP_KEY", raising=False)
    monkeypatch.setattr(cli, "load_moat_table", lambda: MOAT)
    served: list[Any] = []

    def run_app(app: Any, **kwargs: Any) -> None:
        with TestClient(app, base_url=HOST) as client:
            served.append(start(client, kind="full"))
            join_runs()
            served.append(current(client))

    monkeypatch.setattr(uvicorn, "run", run_app)
    return served


@needs_linux_file_modes
def test_serve_without_an_fmp_key_runs_a_revalue_only(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """The screen is served all the same, with a worker that refuses a full refresh (400) and
    builds no client; the keys file's mode is checked as the command does. Its ``gurufocus``
    line, from before spec 2026-11-19 8.10, is not read: no error, no warning of its own."""
    served = serve_env(monkeypatch, tmp_path)
    keys_file = tmp_path / "config" / "fairband" / "keys.toml"
    keys_file.parent.mkdir(parents=True)
    keys_file.write_text('[keys]\ngurufocus = "fakegfhalf:fakegfhalf2"\n', encoding="utf-8")
    keys_file.chmod(0o644)

    def no_clients(*args: Any) -> Any:
        raise AssertionError("no FMP key: the worker builds no vendor client")

    monkeypatch.setattr(cli, "build_clients", no_clients)
    with caplog.at_level(logging.WARNING):
        assert cli.main(["serve"]) == 0
    assert [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING] == [
        f"{keys_file} has mode 0644: other users can read it; chmod 600 it",
        f"{MissingKey('fmp')}; the server runs a revalue only",
    ]
    response, body = served
    assert (response.status_code, response.json()) == (400, {"detail": str(MissingKey("fmp"))})
    assert body == NO_RUN | {"fmpKey": False}  # the page says the server holds no key
    assert "fakegfhalf" not in caplog.text


def test_serve_builds_a_worker_with_the_keys(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture, fmp: Fmp
) -> None:
    served = serve_env(monkeypatch, tmp_path)
    monkeypatch.setenv("FAIRBAND_FMP_KEY", KEY)
    built: list[str | None] = []

    def clients(
        keys: Keys, policy: Policy, *, limiter: RateLimiter | None = None
    ) -> tuple[Fmp, tuple[str, ...]]:
        built.append(keys.fmp)
        return fmp, (KEY,)

    monkeypatch.setattr(cli, "build_clients", clients)
    with caplog.at_level(logging.WARNING):
        assert cli.main(["serve", "--no-schedule"]) == 0  # a test's server runs no schedule
    assert built == [KEY]
    warned = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert warned == []  # with the FMP key, nothing is missing (spec 2026-11-19 8.10)
    response, body = served
    assert (response.status_code, response.json()) == (200, {"refreshId": 1})
    # The mock FMP's screener has no rows: the worker ran the refresh, and it failed on that.
    assert body["last"]["status"] == "failed"
    assert body["error"] == "ValueError: screener returned no rows"
    assert KEY not in caplog.text


# Wednesday 25 November 2026 at 10:00 in New York, inside the session: the clock ``serve`` runs on
# in the tests of its schedule, in place of the real one.
SESSION = datetime(2026, 11, 25, 15, 0, tzinfo=UTC)
QUOTE_ROWS = [{"symbol": "ACME", "price": 47.1, "change": -0.9, "volume": 10}]


class Handed:
    """What ``serve`` built, as a test of its schedule reads it: the keyword arguments it handed
    ``create_app``; each FMP client ``build_fmp`` made, with the policy and the limiter it was
    given; each call those clients made, as (the client's place among them, the path, the
    ``symbols`` asked); the clients closed, by place; and the answers of ``/api/prices`` while it
    served."""

    def __init__(self) -> None:
        self.kwargs: dict[str, Any] = {}
        self.built: list[tuple[Fmp, Policy, RateLimiter | None]] = []
        self.asked: list[tuple[int, str, str | None]] = []
        self.closed: list[int] = []
        self.prices: list[dict[str, Any]] = []


def serve_handing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    key: str | None,
    ticks: bool = False,
    listed: bool = True,
) -> Handed:
    """Point ``serve`` at a temporary store whose universe admits ACME and BOLT, ACME alone with a
    snapshot, on the clock ``SESSION``, with ``key`` as the FMP key, and its FMP clients on a mock
    transport that answers the quotes, no holidays and no filings. The full refresh that listed
    the universe ended at ``SESSION``, so with the default seven days none is due on any computer's
    clock. Its uvicorn asks ``/api/prices`` twice, the read the first starts joined between them,
    from a client that enters no lifespan, so no scheduler thread starts; with ``ticks`` it then
    runs one tick of the scheduler on the test's thread. Without ``listed`` the store is empty."""
    monkeypatch.setenv("FAIRBAND_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    if key is None:
        monkeypatch.delenv("FAIRBAND_FMP_KEY", raising=False)
    else:
        monkeypatch.setenv("FAIRBAND_FMP_KEY", key)
    monkeypatch.setattr(cli, "load_moat_table", lambda: MOAT)
    monkeypatch.setattr(cli, "utcnow", lambda: SESSION)
    with closing(connect(tmp_path / "data" / "fairband.db")) as conn:
        migrate(conn)
        if listed:
            run = create_refresh(
                conn, "full", None, "fairband-policy-v1", METHOD_VERSION, NOW, EMPTY_SETTINGS_HASH
            )
            insert_companies(
                conn,
                [
                    universe_row("ACME", run, "Acme", Decimal(2_000_000_000)),
                    universe_row("BOLT", run, "Bolt", Decimal(2_000_000_000)),
                ],
            )
            refused = refusal_result("ACME", "no universe deciles yet", load_policy(), NOW.date())
            insert_snapshot(conn, refused, run, clock=lambda: NOW)
            finish_refresh(conn, run, "done", SESSION)
    handed = Handed()
    real_build, real_create = cli.build_fmp, cli.create_app

    def build_fmp(
        keys: Keys, policy: Policy, *, limiter: RateLimiter | None = None, quiet: bool = False
    ) -> Fmp:
        place = len(handed.built)

        def answer(request: httpx.Request) -> httpx.Response:
            path = request.url.path
            handed.asked.append((place, path, request.url.params.get("symbols")))
            if path.endswith("/batch-quote-short"):
                return httpx.Response(200, json=QUOTE_ROWS)
            if path.endswith(("/holidays-by-exchange", "/sec-filings-financials")):
                return httpx.Response(200, json=[])
            return httpx.Response(404)

        transport = httpx.MockTransport(answer)
        client = real_build(keys, policy, transport=transport, limiter=limiter, quiet=quiet)
        close = client.close
        monkeypatch.setattr(client, "close", lambda: (handed.closed.append(place), close()))
        handed.built.append((client, policy, limiter))
        return client

    def create_app(*args: Any, **kwargs: Any) -> Any:
        handed.kwargs = kwargs
        return real_create(*args, **kwargs)

    def run_app(app: Any, **kwargs: Any) -> None:
        client = TestClient(app, base_url=HOST)  # no ``with``: no lifespan, no scheduler thread
        for _ in range(2):
            response = client.get("/api/prices", headers=POST)
            assert response.status_code == 200, response.text
            handed.prices.append(response.json())
            join_runs()  # the read the ask started
        if ticks:
            # The full refresh is not due and the record is not, inside the session: the tick
            # runs the results check, which finds no filing and starts nothing.
            assert handed.kwargs["scheduler"].tick() is None

    monkeypatch.setattr(cli, "build_fmp", build_fmp)
    monkeypatch.setattr(cli, "create_app", create_app)
    monkeypatch.setattr(uvicorn, "run", run_app)
    return handed


def test_serve_with_a_key_hands_the_app_live_prices_and_a_scheduler(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """With a key and no ``--no-schedule`` the app holds a scheduler and live prices (spec
    2026-11-27 automatic refresh, 4.1 and 4.2): ``/api/prices`` answers the prices the read of the
    first ask brought, for the latest universe's companies that hold a snapshot. The live
    prices' client makes one attempt, on the server's own limiter, so a 429 on a price read takes
    no hold that stalls a running refresh. The scheduler alone asks FMP for the holidays, on the
    pass-through's client; no request does. Its results check asks for the filings on the live
    prices' client (4.4). Both clients close as the server stops."""
    handed = serve_handing(monkeypatch, tmp_path, KEY, ticks=True)
    assert cli.main(["serve"]) == 0
    assert isinstance(handed.kwargs["scheduler"], Scheduler)
    live = handed.kwargs["live"]
    assert isinstance(live, LivePrices)
    [(passthrough_fmp, started, limiter), (live_fmp, one_try, shared)] = handed.built
    assert handed.kwargs["passthrough"]._fmp is passthrough_fmp and live._fmp is live_fmp
    # On the client the app was handed: one attempt, the server's own limiter.
    assert live._fmp._http._policy.attempts == 1 and started.refresh.attempts == 3
    assert live._fmp.limiter is passthrough_fmp.limiter is limiter is shared
    assert one_try.refresh == replace(started.refresh, attempts=1)
    assert live._hold_s == started.refresh.rate_limit_hold_s
    first, second = handed.prices
    assert (first["live"], first["prices"]) == (True, {})
    assert second == {
        "live": True,
        "at": SESSION.isoformat(),
        "day": "2026-11-25",
        "interval": 10,
        "prices": {"ACME": [47.1, -0.9]},
    }
    assert handed.asked == [
        (1, "/stable/batch-quote-short", "ACME"),  # BOLT holds no snapshot
        (0, "/stable/holidays-by-exchange", None),  # the scheduler's tick
        (1, "/stable/sec-filings-financials", None),  # and its results check
    ]
    assert handed.closed == [0, 1]


def test_serve_s_live_reads_write_no_info_line_and_httpx_logs_warnings_alone(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A read of the live prices every few seconds would fill the server's log (spec 2026-11-27
    automatic refresh, 4.2; the final review): ``serve`` builds the live prices' client quiet, so
    a read that answers writes no INFO line, nor does a call of the results check, which reads on
    it (4.4), and sets httpx's and httpcore's loggers to WARNING, so neither writes its own
    request line. The pass-through's client, built as a refresh's, still logs its try at INFO: the
    scheduler's ask of the holidays, once."""
    handed = serve_handing(monkeypatch, tmp_path, KEY, ticks=True)
    with caplog.at_level(logging.INFO):
        assert cli.main(["serve"]) == 0
    assert handed.prices[1]["prices"] == {"ACME": [47.1, -0.9]}  # the read ran and answered
    assert [path for _, path, _ in handed.asked].count("/stable/sec-filings-financials") == 1
    lines = [(r.name, r.getMessage()) for r in caplog.records if r.levelno >= logging.INFO]
    quiet = ("batch-quote-short", "sec-filings-financials")
    assert [line for line in lines if any(route in line[1] for route in quiet)] == []
    holidays = [name for name, message in lines if "holidays-by-exchange" in message]
    assert holidays == ["fairband.vendors"]
    for name in ("httpx", "httpcore"):
        assert logging.getLogger(name).level == logging.WARNING, name
    assert KEY not in caplog.text


def test_serve_on_an_empty_store_starts_the_first_pull_at_the_first_tick(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fmp: Fmp, gate: Gate
) -> None:
    """A new install has no full refresh on record: the first tick of the scheduler ``serve``
    builds starts one as its own (spec 2026-11-27 automatic refresh, 4.5), whose progress says so
    while it runs, on any computer's clock. The run reads the tests' FMP double, and its universe
    stage waits on the gate, as a fetch does."""
    handed = serve_handing(monkeypatch, tmp_path, KEY, listed=False)

    def clients(
        keys: Keys, policy: Policy, *, limiter: RateLimiter | None = None
    ) -> tuple[Fmp, tuple[str, ...]]:
        return fmp, (KEY,)

    monkeypatch.setattr(cli, "build_clients", clients)
    monkeypatch.setattr(run_module, "build_universe", gate.holding(run_module.build_universe))
    seen: list[Any] = []

    def run_app(app: Any, **kwargs: Any) -> None:
        client = TestClient(app, base_url=HOST)  # no ``with``: no lifespan, no scheduler thread
        seen.append(handed.kwargs["scheduler"].tick())
        gate.wait_entered(1)
        seen.append(current(client)["refresh"])
        gate.release.set()
        join_runs()

    monkeypatch.setattr(uvicorn, "run", run_app)
    assert cli.main(["serve"]) == 0
    tick, alive = seen
    assert tick == "full"
    assert (alive["id"], alive["kind"], alive["automatic"]) == (1, "full", True)
    assert handed.asked == [(0, "/stable/holidays-by-exchange", None)]  # the tick's calendar


@pytest.mark.parametrize(
    ("kind", "status", "stand"),
    [("price", "done", False), ("full", "done", False), ("price", "failed", True)],
)
def test_serve_s_live_prices_give_way_to_a_record_stored_after_their_read(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, kind: str, status: Finished, stand: bool
) -> None:
    """The live prices ``serve`` builds read the store for a record of the prices (spec
    2026-11-27 automatic refresh, 4.2): a price or full run that ended done, started after the
    read, ends what is held; one that did not end done leaves it."""
    handed = serve_handing(monkeypatch, tmp_path, KEY)
    assert cli.main(["serve"]) == 0
    live = handed.kwargs["live"]
    assert live.held().quotes == {"ACME": Quote(47.1, -0.9)}
    with closing(connect(tmp_path / "data" / "fairband.db")) as conn:
        started = SESSION + timedelta(minutes=1)
        run = create_refresh(
            conn, kind, None, "fairband-policy-v1", METHOD_VERSION, started, EMPTY_SETTINGS_HASH
        )
        finish_refresh(conn, run, status, started + timedelta(minutes=5))
    assert bool(live.held().quotes) is stand


@pytest.mark.parametrize(
    ("key", "argv", "clients"),
    [(KEY, ["serve", "--no-schedule"], 1), (None, ["serve"], 0)],
    ids=["no-schedule", "no-key"],
)
def test_serve_with_no_schedule_or_no_key_hands_the_app_neither(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    key: str | None,
    argv: list[str],
    clients: int,
) -> None:
    """With ``--no-schedule``, or with no FMP key, the app holds no scheduler and no live prices:
    ``/api/prices`` answers none and the server makes no FMP call that nobody asked for. With the
    flag the pass-through's client is the one built."""
    handed = serve_handing(monkeypatch, tmp_path, key)
    assert cli.main(argv) == 0
    assert (handed.kwargs["live"], handed.kwargs["scheduler"]) == (None, None)
    assert [answer["live"] for answer in handed.prices] == [False, False]
    assert handed.prices[1]["prices"] == {}
    assert len(handed.built) == clients and handed.asked == []


@pytest.mark.parametrize(("key", "held"), [(KEY, True), (None, False)], ids=["key", "no-key"])
def test_serve_tells_the_app_whether_it_holds_a_key(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, key: str | None, held: bool
) -> None:
    """``serve`` hands the app whether it read an FMP key, which the refresh's state answers, so
    the page can say that a store with no key needs ``fairband setup`` (spec 2026-11-27 automatic
    refresh, 4.6 point 15)."""
    handed = serve_handing(monkeypatch, tmp_path, key)
    assert cli.main(["serve", "--no-schedule"]) == 0
    assert handed.kwargs["has_fmp_key"] is held


def test_the_app_starts_its_scheduler_after_marking_the_stale_run_and_stops_it_as_it_closes(
    tmp_path: Path, db_path: Path, policy: Policy
) -> None:
    """The lifespan starts the scheduler once a run left ``running`` is marked ``interrupted``, so
    its first tick reads how that run ended, and stops it as the app closes."""
    with closing(connect(db_path)) as conn:
        create_refresh(
            conn, "price", None, "fairband-policy-v1", METHOD_VERSION, NOW, EMPTY_SETTINGS_HASH
        )
    seen: list[tuple[str, str | None]] = []

    class Double:
        """A scheduler that records each call, with the status of the newest run at its start."""

        def start(self) -> None:
            with closing(connect(db_path)) as conn:
                newest = latest_refresh(conn)
            seen.append(("start", None if newest is None else newest.status))

        def stop(self) -> None:
            seen.append(("stop", None))

    settings = Settings(tmp_path / "data", tmp_path / "config", db_path, DEFAULT_PORT)
    app = create_app(
        settings,
        policy,
        lambda: connect(db_path),
        clock=lambda: NOW,
        scheduler=Double(),  # type: ignore[arg-type]
    )
    with TestClient(app, base_url=HOST) as client:
        assert seen == [("start", "interrupted")]
        assert client.get("/api/refresh/current").status_code == 200
        assert seen == [("start", "interrupted")]
    assert seen == [("start", "interrupted"), ("stop", None)]
