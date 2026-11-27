"""The web tests' fixtures, shared with the MCP tests from ``support.web_app``: the packaged
policy, the engine's three test companies valued under it (AAPL, AAL and HGCO), the moat table
the database loads and the app reads (``moat_file``), a migrated database that lists them in the
universe of one finished full refresh, clients of an app over that database, and a secondary
valuation and an agent's moat verdict on each company's snapshot for the tests that submit a
report. And from ``support.vendor``, the vendor double, a ``Passthrough`` over FMP on it and a
client of an app with that pass-through; a module's own fixture of one of these names (an
``fmp``) stands for it in that module. After each test the levels of httpx's and httpcore's
loggers are put back, since ``serve``, which several tests run, sets them to WARNING."""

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
    secondaries,
    verdicts,
)

QUIETED = ("httpx", "httpcore")


@pytest.fixture(autouse=True)
def quieted_loggers() -> Iterator[None]:
    """The levels of httpx's and httpcore's loggers as the test found them, put back after it."""
    levels = {name: logging.getLogger(name).level for name in QUIETED}
    yield
    for name, level in levels.items():
        logging.getLogger(name).setLevel(level)
