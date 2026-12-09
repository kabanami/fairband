"""The portfolio's routes (spec 2026-12-09 portfolio, 12.1): the answers' shapes, the owner's
writes, all or none, and the price of a holding off the Screen. The fixture's AAPL (valued) and
AAL (refused) both stand on the Screen at $150.00 of 30 Oct 2026."""

from collections.abc import Callable
from contextlib import closing
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from support.payloads import split_rows, store_payloads
from support.portfolio import row
from support.web import HEADER

from fairband.portfolio.checks import local_today
from fairband.store.db import connect
from fairband.store.observations import ObservationRow, insert_observations
from fairband.store.transactions import append
from fairband.store.vendor import record_response
from fairband.web.identity import ACTOR_HEADER, PRINCIPAL_HEADER

NOW = datetime(2027, 3, 2, 12, 0, tzinfo=UTC)
AGENT = HEADER | {PRINCIPAL_HEADER: "agent", ACTOR_HEADER: "claude-opus-5-5"}
OPENING = [
    {"kind": "opening", "date": "2026-12-09", "amount": "10000"},
    {
        "kind": "opening",
        "date": "2026-12-09",
        "ticker": "AAPL",
        "shares": "10",
        "price": "120",
        "line": 1,
    },
]


@pytest.fixture
def portfolio(client_with_clock: Callable[[datetime], TestClient]) -> TestClient:
    return client_with_clock(NOW)


def _record(client: TestClient, key: str, rows: list[dict[str, Any]], **headers: str) -> Response:
    return client.post(
        "/api/portfolio/transactions", json={"key": key, "rows": rows}, headers=HEADER | headers
    )


def _reverse(client: TestClient, ident: int, key: str, **headers: str) -> Response:
    return client.post(
        f"/api/portfolio/transactions/{ident}/reversal", json={"key": key}, headers=HEADER | headers
    )


def test_a_request_writes_its_rows_and_answers_the_portfolio(portfolio: TestClient) -> None:
    answer = _record(portfolio, "k1", OPENING)
    assert answer.status_code == 200, answer.text
    body = answer.json()
    assert [r["id"] for r in body["rows"]] == [1, 2]
    [held] = body["portfolio"]["holdings"]
    assert held == {
        "ticker": "AAPL",
        "shares": 10,
        "cost": 120,
        "costBasis": 1200,
        "price": 150,
        "priceDate": "2026-10-30",
        "dayChange": None,
        "marketValue": 1500,
        "gainValue": 300,
        "gain": 0.25,
        "weight": pytest.approx(1500 / 11500),
        "offScreen": False,
    }
    totals = body["portfolio"]["totals"]
    assert (totals["cash"], totals["totalValue"], totals["costBasis"]) == (10000, 11500, 1200)
    assert body["portfolio"]["transactions"] == 2
    assert portfolio.get("/api/portfolio").json() == body["portfolio"]


def test_an_empty_portfolio(portfolio: TestClient) -> None:
    answer = portfolio.get("/api/portfolio")
    assert answer.status_code == 200, answer.text
    assert answer.json() == {
        "holdings": [],
        "totals": {
            "holdings": 0,
            "cash": 0,
            "totalValue": 0,
            "costBasis": 0,
            "gainValue": 0,
            "gain": None,
            "dayValue": 0,
            "day": None,
            "realised": 0,
            "dividends": 0,
        },
        "transactions": 0,
    }
    assert portfolio.get("/api/portfolio/transactions").json() == {"lines": []}


def test_a_repeated_key_writes_nothing_and_answers_the_first_rows(portfolio: TestClient) -> None:
    first = _record(portfolio, "k1", OPENING).json()
    deposit = [{"kind": "deposit", "date": "2027-03-01", "amount": "500"}]
    again = _record(portfolio, "k1", deposit)
    assert again.status_code == 200, again.text
    assert [r["id"] for r in again.json()["rows"]] == [1, 2]
    assert again.json()["rows"] == first["rows"]
    assert again.json()["portfolio"]["transactions"] == 2
    assert portfolio.get("/api/portfolio").json()["transactions"] == 2


def test_two_tabs_that_sell_every_share_write_one_sale(portfolio: TestClient) -> None:
    _record(portfolio, "k1", OPENING)
    sale = [
        {"kind": "sell", "date": "2027-03-02", "ticker": "AAPL", "shares": "10", "price": "150"}
    ]
    assert _record(portfolio, "a", sale).status_code == 200
    second = _record(portfolio, "b", sale)
    assert (second.status_code, second.json()) == (
        400,
        {"detail": "AAPL is not held on 2 Mar 2027"},
    )
    assert portfolio.get("/api/portfolio").json()["transactions"] == 3


def test_all_or_none_names_the_line(portfolio: TestClient) -> None:
    jpm = {
        "kind": "opening",
        "date": "2026-12-09",
        "ticker": "JPM",
        "shares": "5",
        "price": "200",
        "line": 2,
    }
    answer = _record(portfolio, "k1", [*OPENING, jpm])
    assert (answer.status_code, answer.json()) == (
        400,
        {"detail": "line 2: JPM is not on Fairband's Screen"},
    )
    empty = portfolio.get("/api/portfolio").json()
    assert (empty["holdings"], empty["transactions"]) == ([], 0)
    # nothing was written under the key either: the corrected request writes
    assert _record(portfolio, "k1", OPENING).json()["portfolio"]["transactions"] == 2


def test_a_refused_company_on_the_screen_may_be_held(portfolio: TestClient) -> None:
    aal = {"kind": "opening", "date": "2026-12-09", "ticker": "AAL", "shares": "4", "price": "20"}
    answer = _record(portfolio, "k1", [aal | {"line": 1}])
    assert answer.status_code == 200, answer.text
    [held] = answer.json()["portfolio"]["holdings"]
    assert (held["ticker"], held["price"], held["offScreen"]) == ("AAL", 150, False)


def test_a_date_after_the_computer_s_today_is_refused(portfolio: TestClient) -> None:
    deposit = [{"kind": "deposit", "date": "2027-03-04", "amount": "100"}]
    answer = _record(portfolio, "k1", deposit)
    assert (answer.status_code, answer.json()) == (400, {"detail": "4 Mar 2027 is after today"})


def test_a_blank_field_is_an_absent_field(portfolio: TestClient) -> None:
    """Ruling R8: an empty string, or spaces alone, is a field left out."""
    deposit = {"kind": "deposit", "date": "2027-03-01", "amount": "500", "ticker": "", "fee": "  "}
    answer = _record(portfolio, "k1", [deposit])
    assert answer.status_code == 200, answer.text
    [line] = answer.json()["rows"]
    assert (line["ticker"], line["fee"], line["cash"]) == (None, None, 500)


def test_an_agent_records_nothing(portfolio: TestClient) -> None:
    refused = {"detail": "recording a transaction is the owner's"}
    answer = _record(portfolio, "k1", OPENING, **AGENT)
    assert (answer.status_code, answer.json()) == (403, refused)
    _record(portfolio, "k2", OPENING)
    answer = _reverse(portfolio, 2, "r1", **AGENT)
    assert (answer.status_code, answer.json()) == (403, refused)
    after = portfolio.get("/api/portfolio").json()
    assert (after["transactions"], len(after["holdings"])) == (2, 1)


def test_a_write_without_the_header_is_refused(portfolio: TestClient) -> None:
    missing = {"detail": "missing X-Fairband-Request header"}
    answer = portfolio.post("/api/portfolio/transactions", json={"key": "k1", "rows": OPENING})
    assert (answer.status_code, answer.json()) == (403, missing)
    answer = portfolio.post("/api/portfolio/transactions/1/reversal", json={"key": "r1"})
    assert (answer.status_code, answer.json()) == (403, missing)


def test_a_reversal_takes_its_row_out_and_the_list_says_so(portfolio: TestClient) -> None:
    _record(portfolio, "k1", OPENING)
    answer = _reverse(portfolio, 2, "r1")
    assert answer.status_code == 200, answer.text
    assert answer.json()["portfolio"]["holdings"] == []
    assert answer.json()["portfolio"]["transactions"] == 1
    lines = portfolio.get("/api/portfolio/transactions").json()["lines"]
    today = local_today(NOW).isoformat()
    assert [(line["id"], line["reversedOn"]) for line in lines] == [(2, today), (1, None)]
    assert all(line["kind"] != "reversal" for line in lines)
    # the same request again writes nothing and answers
    assert _reverse(portfolio, 2, "r1").json() == answer.json()
    again = _reverse(portfolio, 2, "r2")
    assert (again.status_code, again.json()) == (
        400,
        {"detail": "transaction 2 is already reversed"},
    )


def test_an_unknown_id_is_404(portfolio: TestClient) -> None:
    answer = _reverse(portfolio, 99, "r1")
    assert (answer.status_code, answer.json()) == (404, {"detail": "no transaction 99"})


def test_the_list_is_newest_first_and_takes_a_limit(portfolio: TestClient) -> None:
    _record(portfolio, "k1", OPENING)
    trade = {"ticker": "AAPL", "fee": "1"}
    later = [
        trade | {"kind": "buy", "date": "2027-01-15", "shares": "5", "price": "140"},
        trade | {"kind": "sell", "date": "2026-12-20", "shares": "3", "price": "150"},
    ]
    written = _record(portfolio, "k2", later).json()["rows"]
    lines = portfolio.get("/api/portfolio/transactions").json()["lines"]
    assert [(line["id"], line["date"]) for line in lines] == [
        (3, "2027-01-15"),
        (4, "2026-12-20"),
        (2, "2026-12-09"),
        (1, "2026-12-09"),
    ]
    buy, sale = lines[0], lines[1]
    assert buy == {
        "id": 3,
        "kind": "buy",
        "date": "2027-01-15",
        "ticker": "AAPL",
        "shares": 5,
        "price": 140,
        "fee": 1,
        "amount": None,
        "note": None,
        "cash": -(5 * 140 + 1),
        "realised": None,
        "reversedOn": None,
    }
    # 3 × 150 − 1 − 3 × 120, the average cost before the sale
    assert (sale["cash"], sale["realised"]) == (3 * 150 - 1, 89)
    assert written == [buy, sale]
    assert portfolio.get("/api/portfolio/transactions?limit=1").json() == {"lines": [buy]}
    assert portfolio.get("/api/portfolio/transactions?limit=0").status_code == 400


def test_a_holding_off_the_screen_takes_its_stored_price(
    portfolio: TestClient, db_path: Path
) -> None:
    observed = datetime(2026, 11, 3, 21, 0, tzinfo=UTC)
    with closing(connect(db_path)) as conn:
        gone = row(1, "opening", date(2026, 12, 9), "GONE", shares="5", price="30.00")
        append(conn, "k1", [gone], NOW)
        payload = '[{"symbol": "GONE", "price": 42.5}]'
        found = record_response(
            conn, "fmp", "quote", {"symbol": "GONE"}, "GONE", 200, payload, None, observed
        )
        quote = ObservationRow(
            "GONE",
            "quote",
            None,
            "price",
            Decimal("42.50"),
            "currency",
            date(2026, 11, 3),
            observed,
            observed,
            found,
        )
        insert_observations(conn, [quote])
    [held] = portfolio.get("/api/portfolio").json()["holdings"]
    assert held["price"] == 42.5
    assert held["priceDate"] == "2026-11-03"
    assert held["offScreen"] is True
    assert held["marketValue"] == 212.5


def test_a_book_a_later_split_leaves_short_still_answers(
    portfolio: TestClient, db_path: Path
) -> None:
    """A 1-for-2 split of AAPL listed after its sale: the 10 shares held become 5 before the sale
    of 10, which the replay carries at zero shares; both reads answer."""
    with closing(connect(db_path)) as conn:
        bought = row(1, "opening", date(2026, 9, 1), "AAPL", shares="10", price="120")
        sold = row(2, "sell", date(2026, 10, 20), "AAPL", shares="10", price="150")
        append(conn, "k1", [bought, sold], NOW)
        split = split_rows("AAPL", (date(2026, 10, 1), 1.0, 2.0))
        store_payloads(conn, "AAPL", {"splits": split}, NOW)
    answer = portfolio.get("/api/portfolio")
    assert answer.status_code == 200, answer.text
    assert answer.json()["holdings"] == []
    listed = portfolio.get("/api/portfolio/transactions")
    assert listed.status_code == 200, listed.text
    lines = listed.json()["lines"]
    assert [line["kind"] for line in lines] == ["sell", "split", "opening"]
    assert lines[1] == {
        "kind": "split",
        "date": "2026-10-01",
        "ticker": "AAPL",
        "words": "1-for-2 reverse split",
        "before": 10,
        "after": 5,
    }
