"""The web tests' fixtures, shared with the MCP tests from ``support.web_app``: the packaged
policy, the engine's three test companies valued under it (AAPL, AAL and HGCO), the moat table
the database loads and the app reads (``moat_file``), a migrated database that lists them in the
universe of one finished full refresh, clients of an app over that database, and a secondary
valuation and an agent's moat verdict on each company's snapshot for the tests that submit a
report, and the inputs the override routes build (``stored_inputs``), which a module whose routes
build inputs asks for on each of its tests. And from ``support.vendor``, the vendor double, a ``Passthrough`` over FMP on it and a
client of an app with that pass-through; a module's own fixture of one of these names (an
``fmp``) stands for it in that module. After each test the levels of httpx's and httpcore's
loggers are put back, since ``serve``, which several tests run, sets them to WARNING; and while
it runs, ``serve`` finds its port free whatever listens on the machine, since uvicorn's ``run`` is
replaced in each of those tests and nothing binds the port."""

import logging
from collections.abc import Iterator

import pytest
from support.vendor import fmp, on_premium, passthrough, vendor, with_passthrough  # noqa: F401
from support.web_app import (  # noqa: F401
    client,
    client_with_clock,
    db_path,
    moat_file,
    policy,
    results,
    reviewed,
    secondaries,
    stored_inputs,
    verdicts,
)

import fairband.__main__ as cli

QUIETED = ("httpx", "httpcore")


@pytest.fixture(autouse=True)
def quieted_loggers() -> Iterator[None]:
    """The levels of httpx's and httpcore's loggers as the test found them, put back after it."""
    levels = {name: logging.getLogger(name).level for name in QUIETED}
    yield
    for name, level in levels.items():
        logging.getLogger(name).setLevel(level)


@pytest.fixture(autouse=True)
def serve_s_port_is_free(monkeypatch: pytest.MonkeyPatch) -> None:
    """``serve``'s check of its port answers free: the tests of ``serve`` do not depend on what
    listens on the machine that runs them, such as a live server on the default port."""
    monkeypatch.setattr(cli, "port_taken", lambda host, port: False)
