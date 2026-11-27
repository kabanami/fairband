"""The live prices' read (spec 2026-11-27 automatic refresh, 4.2): ``GET /api/prices`` answers what
the server holds, the interval of ``schedule.json`` and whether live prices run, starts the read
that is due, and stands under the request header that guards the vendor reads. The app is the web
tests' over their database, with ``live=`` a ``LivePrices`` over a stub client
(``support.live_prices``) whose clock stands inside the session of 25 November 2026."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from support.live_prices import Clock, Stub, Values, live_prices
from support.web import HEADER, HOST, NOW, _settings

from fairband.policy import Policy
from fairband.policy.moat import MoatTable
from fairband.schedule.prices import LivePrices
from fairband.store.db import connect
from fairband.web.app import create_app

# The symbols the read asks for, as the test passes them: the database's three companies.
SYMBOLS = ["AAPL", "AAL", "HGCO"]


@pytest.fixture
def stub() -> Stub:
    return Stub([{"symbol": "AAPL", "price": 201.5, "change": -1.25, "volume": 10}])


@pytest.fixture
def live(stub: Stub) -> LivePrices:
    return live_prices(stub, SYMBOLS, Clock(), Values())


def _client(
    tmp_path: Path, db_path: Path, policy: Policy, moat_file: MoatTable, live: LivePrices | None
) -> TestClient:
    """A client of the web tests' app over their database, with ``live``."""
    settings = _settings(tmp_path, db_path)
    app = create_app(
        settings, policy, lambda: connect(db_path), clock=lambda: NOW, moat=moat_file, live=live
    )
    return TestClient(app, base_url=HOST)


@pytest.fixture
def client(
    tmp_path: Path, db_path: Path, policy: Policy, moat_file: MoatTable, live: LivePrices
) -> Iterator[TestClient]:
    with _client(tmp_path, db_path, policy, moat_file, live) as made:
        yield made


@pytest.fixture
def client_without_live(
    tmp_path: Path, db_path: Path, policy: Policy, moat_file: MoatTable
) -> Iterator[TestClient]:
    with _client(tmp_path, db_path, policy, moat_file, None) as made:
        yield made


def test_the_read_stands_under_the_request_header(client: TestClient, stub: Stub) -> None:
    assert client.get("/api/prices").status_code == 403
    assert stub.asked == []


def test_the_read_answers_what_is_held(client: TestClient, live: LivePrices) -> None:
    live.read()
    assert client.get("/api/prices", headers=HEADER).json() == {
        "live": True,
        "at": "2026-11-25T15:00:00+00:00",
        "day": "2026-11-25",
        "interval": 10,
        "prices": {"AAPL": [201.5, -1.25]},
    }


def test_no_live_prices_answers_so(client_without_live: TestClient) -> None:
    assert client_without_live.get("/api/prices", headers=HEADER).json() == {
        "live": False,
        "at": None,
        "day": None,
        "interval": 10,
        "prices": {},
    }


def test_an_ask_starts_the_read_that_is_due(client: TestClient, stub: Stub) -> None:
    client.get("/api/prices", headers=HEADER)
    assert len(stub.asked) == 1


def test_the_interval_is_the_schedule_file_s_as_it_is_now(
    client: TestClient, tmp_path: Path
) -> None:
    config = tmp_path / "config"
    config.mkdir()
    (config / "schedule.json").write_text('{"price_seconds": 30}\n', encoding="utf-8")
    assert client.get("/api/prices", headers=HEADER).json()["interval"] == 30
