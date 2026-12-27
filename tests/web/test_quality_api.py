"""The Quality rank on the web (spec 2026-12-27 quality rank, 10 and 11) on the database of
``conftest.py``: AAPL, AAL and HGCO, each with one snapshot, and no ranking on file, the state of
a store at migration 018 before its first ranking. ``ranked`` seeds a ranking through the store
(``support.quality.seed``): AAPL ranked 73.4 and HGCO 12.0, with ``a_rank``'s parts, and AAL with
the first reason. Every Screen row carries the rank, its five parts and the reason
(``quality``, ``qualityParts``, ``qualityNote``), the rank a row key that sorts; the company's
detail carries ``quality``, its company's under any of its tickers; and the MCP ``screen`` and
``company`` tools name the rank."""

from contextlib import closing
from datetime import timedelta
from pathlib import Path
from typing import Any

import anyio
import pytest
from fastapi.testclient import TestClient
from mcp import Client
from support.quality import NOW, a_rank, a_record, seed
from support.share_classes import add_linked_ticker

from fairband.engine.quality import QUALITY_VERSION, REASONS
from fairband.engine.types import ValuationResult
from fairband.mcp.client import FairbandClient
from fairband.mcp.server import build_server
from fairband.policy import Policy
from fairband.store.db import connect
from fairband.store.quality import save_record
from fairband.store.refreshes import latest_refresh

PARTS = {
    "returns": 98.2,
    "stability": 20.0,
    "cashConversion": 42.0,
    "dilution": 85.0,
    "safety": 65.0,
}
FIELDS = ("quality", "qualityParts", "qualityNote")


@pytest.fixture
def ranked(db_path: Path) -> None:
    """A ranking of the three companies under the database's full refresh (module docstring)."""
    with closing(connect(db_path)) as conn:
        refresh = latest_refresh(conn)
        assert refresh is not None
        seed(conn, refresh.id, {"AAPL": a_rank(73.4), "HGCO": a_rank(12.0)}, {"AAL": REASONS[0]})


def _rows(client: TestClient) -> dict[str, dict[str, Any]]:
    response = client.get("/api/screen")
    assert response.status_code == 200, response.text
    return {row["ticker"]: row for row in response.json()["rows"]}


def _tickers(client: TestClient, query: str) -> list[str]:
    response = client.get(f"/api/screen{query}")
    assert response.status_code == 200, response.text
    return [row["ticker"] for row in response.json()["rows"]]


def _quality(client: TestClient, symbol: str) -> Any:
    response = client.get(f"/api/companies/{symbol}")
    assert response.status_code == 200, response.text
    return response.json()["quality"]


@pytest.mark.usefixtures("ranked")
def test_a_row_carries_the_rank_its_parts_and_no_note(client: TestClient) -> None:
    aapl = _rows(client)["AAPL"]
    assert aapl["quality"] == 73.4
    assert aapl["qualityParts"] == PARTS
    assert aapl["qualityNote"] is None


@pytest.mark.usefixtures("ranked")
def test_a_row_with_no_rank_carries_the_reason(client: TestClient) -> None:
    aal = _rows(client)["AAL"]
    assert (aal["quality"], aal["qualityParts"]) == (None, None)
    assert aal["qualityNote"] == REASONS[0] == "fewer than five years of return on capital"


@pytest.mark.usefixtures("ranked")
def test_the_screen_sorts_on_the_rank_with_no_rank_last(client: TestClient) -> None:
    assert _tickers(client, "?sort=quality&dir=desc") == ["AAPL", "HGCO", "AAL"]
    assert _tickers(client, "?sort=quality&dir=asc") == ["HGCO", "AAPL", "AAL"]


def test_quality_is_a_column_after_the_moat(client: TestClient) -> None:
    columns = client.get("/api/screen").json()["columns"]
    assert columns[columns.index("moat") + 1] == "quality"


def test_a_store_with_no_ranking_answers_no_rank(client: TestClient) -> None:
    """The state right after the restart at migration 018: no row and no ranking on file."""
    rows = _rows(client)
    assert sorted(rows) == ["AAL", "AAPL", "HGCO"]
    for symbol, row in rows.items():
        assert [row[key] for key in FIELDS] == [None, None, None], symbol
    assert len(_tickers(client, "?sort=quality&dir=desc")) == 3
    assert _quality(client, "AAPL") is None


@pytest.mark.usefixtures("ranked")
def test_the_company_s_detail_carries_the_rank(client: TestClient) -> None:
    """The rank and its parts as the row has them, the record's measures and kept years, the
    group it is placed in, the ranking's population and time, and the rank's version."""
    quality = _quality(client, "AAPL")
    assert set(quality) == {
        "rank",
        "parts",
        "reason",
        "measures",
        "years",
        "group",
        "ranked",
        "version",
        "rankedAt",
    }
    assert (quality["rank"], quality["parts"], quality["reason"]) == (73.4, PARTS, None)
    assert quality["years"] == 10
    assert quality["group"] == {
        "name": "Consumer Electronics",
        "kind": "industry",
        "size": 4,
        "position": 2,
    }
    assert quality["ranked"] == 2
    assert quality["version"] == QUALITY_VERSION == "fairband-quality/1"
    assert quality["rankedAt"] == NOW.isoformat() == "2026-12-27T09:30:00+00:00"
    # ``a_record``'s measures, and the two of Stability the rank holds
    assert quality["measures"] == {
        "returnOnCapital": 0.2,
        "capitalCase": None,
        "grossProfitability": 0.4,
        "yearsAbove": 10,
        "relativeSpread": 0.1,
        "cashConversion": 0.9,
        "conversionLoss": False,
        "conversionYears": 10,
        "shareChange": 0.0,
        "shareSpan": 5,
        "debtCover": 0.5,
    }


@pytest.mark.usefixtures("ranked")
def test_the_detail_of_a_company_with_a_reason(client: TestClient) -> None:
    """No rank, no parts and no group, the reason, and the record's measures without the two of
    Stability, which only a rank holds."""
    quality = _quality(client, "AAL")
    assert (quality["rank"], quality["parts"], quality["group"]) == (None, None, None)
    assert quality["reason"] == REASONS[0]
    assert (quality["measures"]["yearsAbove"], quality["measures"]["relativeSpread"]) == (
        None,
        None,
    )
    assert quality["measures"]["cashConversion"] == 0.9
    assert (quality["years"], quality["ranked"]) == (10, 2)


def test_a_company_recorded_after_the_ranking_has_no_rank_yet(
    db_path: Path, client: TestClient
) -> None:
    """HGCO's record is written after a ranking of AAPL and AAL, which never read it: its detail
    has no rank, no reason and no group, and neither the size nor the time of that ranking."""
    with closing(connect(db_path)) as conn:
        refresh = latest_refresh(conn)
        assert refresh is not None
        seed(conn, refresh.id, {"AAPL": a_rank(73.4)}, {"AAL": REASONS[0]})
        save_record(conn, "HGCO", a_record(), refresh.id, NOW + timedelta(hours=1))
    quality = _quality(client, "HGCO")
    assert [quality[key] for key in ("rank", "reason", "group", "ranked", "rankedAt")] == [
        None,
        None,
        None,
        None,
        None,
    ]
    assert quality["years"] == 10
    assert _quality(client, "AAPL")["ranked"] == 1


def test_a_linked_ticker_s_row_and_detail_carry_the_company_s_rank(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult], client: TestClient
) -> None:
    """AAPL.B, a second ticker of AAPL's company (``support.share_classes``): the ranking names the
    company once, under its main ticker AAPL, and both tickers' rows and details carry its rank."""
    with closing(connect(db_path)) as conn:
        add_linked_ticker(conn, policy, results)
        refresh = latest_refresh(conn)
        assert refresh is not None
        seed(conn, refresh.id, {"AAPL": a_rank(73.4), "HGCO": a_rank(12.0)}, {"AAL": REASONS[0]})
    rows = _rows(client)
    main, linked = rows["AAPL"], rows["AAPL.B"]
    assert [linked[key] for key in FIELDS] == [main[key] for key in FIELDS] == [73.4, PARTS, None]
    by_main, by_linked = _quality(client, "AAPL"), _quality(client, "AAPL.B")
    assert by_linked == by_main and by_main["rank"] == 73.4


def test_the_screen_and_company_tools_name_the_rank(client: TestClient) -> None:
    """The ``screen`` tool's one sentence names the rank among a row's figures, and says the rank
    and its parts are unrounded where the page shows each as its whole number, rounded half up;
    its ``sort`` argument names ``quality`` among the keys it sorts by. The ``company`` tool's one
    sentence says its answer carries the detail's ``quality`` (the whole-branch review,
    2026-12-27)."""

    async def listed() -> list[Any]:
        async with Client(build_server(FairbandClient(client))) as session:
            return (await session.list_tools()).tools

    tools = {tool.name: tool for tool in anyio.run(listed)}
    screen = tools["screen"]
    description = screen.description or ""
    assert "Quality rank" in description
    assert (
        "(`quality` and its five parts in `qualityParts`, each unrounded where the page shows its"
        " whole number, rounded half up, and the reason a company has none in `qualityNote`)"
    ) in description
    assert "quality" in screen.input_schema["properties"]["sort"]["description"]
    company = tools["company"].description or ""
    assert (
        "; its Quality rank with its five parts, its measures and its group, or the reason it has"
        " none (`quality`, null for a company with no record);"
    ) in company
    for one in (description, company):
        assert one.endswith(".") and ". " not in one
