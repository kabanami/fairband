"""A listed-only company never shows what a method made (spec 2026-12-30 listed-only companies, 5.5
and 5.8; ``web.listed_only.as_shown``), on the database of ``conftest.py``: AAPL and HGCO valued,
AAL refused on the Young Growth route with its phase, the three in Technology, and a ranking of
the Quality rank with a row for each (``ranked``), as a store holds them from a time a method
valued the company. Turned listed only by its row of the universe (``list_only``), as a full
refresh's universe stage leaves it before its value stage writes its snapshot, a company whose
newest snapshot a method made reads as an admitted company with no snapshot: its Screen row is the
placeholder, "not yet valued", its detail is the 404 of a company with no snapshot, and it is
among the valued of no group and in no count by phase. A snapshot the refresh writes for a
listed-only company shows as it is, with no Quality rank: a failure the refresh writes here, and
the refusal "no method for this industry" in ``test_app.py::test_a_listed_only_row_says_so``.
Every other company reads as it did."""

from contextlib import closing
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from support.quality import a_rank, seed
from support.web import NOW, TODAY
from support.web_app import list_only

from fairband.engine.quality import REASONS
from fairband.engine.route import refusal_result
from fairband.engine.types import ValuationResult
from fairband.policy import Policy
from fairband.store.companies import latest_company
from fairband.store.db import connect
from fairband.store.snapshots import insert_snapshot
from fairband.web.rows import placeholder_row

# What a method made, which a placeholder row reads none of: the value, the levels, the word, the
# phase and the Quality rank.
MADE = (
    "fairValue",
    "mechanical",
    "fairLow",
    "fairHigh",
    "buyLevel",
    "trimLevel",
    "priceToValue",
    "designation",
    "phase",
    "mechanicalPhase",
    "quality",
    "qualityParts",
    "qualityNote",
)


@pytest.fixture
def ranked(db_path: Path) -> None:
    """A ranking under the database's full refresh: AAPL ranked 73.4, HGCO 12.0, and AAL with the
    first reason."""
    with closing(connect(db_path)) as conn:
        seed(conn, 1, {"AAPL": a_rank(73.4), "HGCO": a_rank(12.0)}, {"AAL": REASONS[0]})


def _rows(client: TestClient) -> dict[str, dict[str, Any]]:
    response = client.get("/api/screen")
    assert response.status_code == 200, response.text
    return {row["ticker"]: row for row in response.json()["rows"]}


def _groups(client: TestClient, read: str, by: str) -> dict[str, dict[str, Any]]:
    """The groups of ``/api/<read>`` (``groups``, the Methodology page's; ``statistics``, the
    Statistics view's) by ``by``, by name."""
    response = client.get(f"/api/{read}", params={"by": by})
    assert response.status_code == 200, response.text
    return {group["name"]: group for group in response.json()["groups"]}


def _technology(client: TestClient, read: str) -> tuple[int, int]:
    """The count and the valued count of the Technology group of ``/api/<read>`` by sector."""
    group = _groups(client, read, "sector")["Technology"]
    return group["count"], group["valued"]


def _placeholder(db_path: Path, symbol: str) -> dict[str, Any]:
    """The placeholder row of ``symbol``'s listed-only company, on no watchlist: the row of an
    admitted company with no snapshot."""
    with closing(connect(db_path)) as conn:
        company = latest_company(conn, symbol)
    assert company is not None and company.listed_only
    return placeholder_row(company, [], None, listed_only=True)


def _no_snapshot(client: TestClient, symbol: str) -> None:
    """The company detail of ``symbol`` answers as for a company with no snapshot."""
    r = client.get(f"/api/companies/{symbol}")
    assert (r.status_code, r.json()) == (404, {"detail": f"no snapshot for {symbol}"})


@pytest.mark.usefixtures("ranked")
def test_a_valued_snapshot_of_a_listed_only_company_reads_as_none(
    client: TestClient, db_path: Path
) -> None:
    """AAPL valued and ranked, then turned listed only: its row is the placeholder, with no value,
    no levels, no word, no phase and no Quality rank, and ``listedOnly``; its sector's group, the
    Methodology page's and the Statistics view's, counts it with no value, one valued company
    fewer; the counts by phase hold it nowhere; and its detail answers as a company with no
    snapshot's. AAL's and HGCO's rows and details do not move."""
    before = _rows(client)
    assert before["AAPL"]["fairValue"] is not None and before["AAPL"]["quality"] == 73.4
    assert _technology(client, "groups") == (3, 2)
    assert _technology(client, "statistics") == (3, 2)
    others = {s: client.get(f"/api/companies/{s}").json() for s in ("AAL", "HGCO")}
    list_only(db_path, "AAPL")
    rows = _rows(client)
    aapl = rows["AAPL"]
    assert aapl == _placeholder(db_path, "AAPL")
    assert (aapl["refusal"], aapl["listedOnly"]) == ("not yet valued", True)
    assert all(aapl[key] is None for key in MADE)
    assert _technology(client, "groups") == (3, 1)
    assert _technology(client, "statistics") == (3, 1)
    for read in ("groups", "statistics"):
        assert sum(g["count"] for g in _groups(client, read, "phase").values()) == 2, read
    _no_snapshot(client, "AAPL")
    assert (rows["AAL"], rows["HGCO"]) == (before["AAL"], before["HGCO"])
    assert {s: client.get(f"/api/companies/{s}").json() for s in ("AAL", "HGCO")} == others


@pytest.mark.usefixtures("ranked")
def test_a_mechanical_refusal_of_a_listed_only_company_reads_as_none(
    client: TestClient, db_path: Path, results: dict[str, ValuationResult]
) -> None:
    """AAL refused on the Young Growth route, a refusal that carries its phase, and ranked with a
    reason, then turned listed only: its row is the placeholder, with no phase, no refusal of the
    route and no reason of the Quality rank; the counts by phase hold it nowhere; and its detail
    answers as a company with no snapshot's."""
    before = _rows(client)["AAL"]
    assert before["phase"] is not None and before["mechanicalPhase"] is not None
    assert (before["refusal"], before["qualityNote"]) == (results["AAL"].refusal, REASONS[0])
    list_only(db_path, "AAL")
    aal = _rows(client)["AAL"]
    assert aal == _placeholder(db_path, "AAL")
    assert all(aal[key] is None for key in MADE)
    for read in ("groups", "statistics"):
        assert sum(g["count"] for g in _groups(client, read, "phase").values()) == 2, read
    _no_snapshot(client, "AAL")


@pytest.mark.usefixtures("ranked")
@pytest.mark.parametrize(
    "reason",
    [
        "data fetch failed: income-annual",
        "data fetch incomplete: rate limited",
        "valuation failed: ValueError: no answer",
    ],
)
def test_a_failure_the_refresh_writes_shows_as_it_is(
    client: TestClient, db_path: Path, policy: Policy, reason: str
) -> None:
    """AAPL's newest snapshot is a refusal the refresh writes for a company it failed (spec
    2026-12-30 listed-only companies, 5.4: a failed fetch is recorded as today), at the price the
    store holds, as ``refresh.run`` writes it: turned listed only, AAPL's row and detail read that
    refusal at that price, with ``listedOnly`` and no Quality rank, though its row of the ranking
    stays on file."""
    failed = refusal_result("AAPL", reason, policy, TODAY, price=150.0, price_date=TODAY)
    with closing(connect(db_path)) as conn:
        insert_snapshot(conn, failed, 1, clock=lambda: NOW)
    list_only(db_path, "AAPL")
    row = _rows(client)["AAPL"]
    assert (row["listedOnly"], row["refusal"], row["price"]) == (True, reason, 150.0)
    assert (row["quality"], row["qualityParts"], row["qualityNote"]) == (None, None, None)
    detail = client.get("/api/companies/AAPL").json()
    assert (detail["company"]["listedOnly"], detail["result"]["refusal"]) == (True, reason)
    assert detail["quality"] is None
