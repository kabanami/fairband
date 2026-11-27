"""The Automatic updates block's routes (spec 2026-11-27 automatic refresh, 4.5):
``GET /api/schedule`` answers the form from ``schedule.json`` in the config folder, and
``PUT /api/schedule`` lays the owner's changes over the file as it is now and answers the form
again. The config folder is ``tmp_path / "config"``, the shared ``client``'s."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from support.web import HEADER

from fairband.web.identity import ACTOR_HEADER, PRINCIPAL_HEADER

URL = "/api/schedule"
AGENT = HEADER | {PRINCIPAL_HEADER: "agent", ACTOR_HEADER: "claude-opus-5-5"}
OWNERS = "the Automatic updates section is the owner's"


@pytest.fixture
def config(tmp_path: Path) -> Path:
    """The client's config folder, made."""
    folder = tmp_path / "config"
    folder.mkdir()
    return folder


def test_the_read_gives_each_field_with_its_default(client: TestClient) -> None:
    assert client.get("/api/schedule").json() == {
        "fileError": None,
        "fields": [
            {
                "name": "automatic",
                "label": "Automatic updates",
                "help": "Fairband reads prices and new data by itself. "
                "Off stops every automatic call to FMP.",
                "value": True,
                "default": True,
                "range": None,
            },
            {
                "name": "price_seconds",
                "label": "Seconds between price updates",
                "help": "How often the page asks for new prices "
                "while it is shown in trading hours.",
                "value": 10,
                "default": 10,
                "range": "5 to 300",
            },
        ],
    }


def test_a_write_lands_and_is_read_back(client: TestClient) -> None:
    put = client.put("/api/schedule", json={"changes": {"price_seconds": 5}}, headers=HEADER)
    assert put.status_code == 200
    assert put.json()["fields"][1]["value"] == 5
    assert client.get("/api/schedule").json()["fields"][1]["value"] == 5


def test_a_value_out_of_range_is_refused_in_its_own_words(client: TestClient) -> None:
    put = client.put("/api/schedule", json={"changes": {"price_seconds": 301}}, headers=HEADER)
    assert put.status_code == 400
    assert put.json()["detail"] == "price_seconds: must be a whole number from 5 to 300"


def test_a_broken_file_is_named_and_the_defaults_shown(client: TestClient, config: Path) -> None:
    (config / "schedule.json").write_text("{not json", encoding="utf-8")
    body = client.get("/api/schedule").json()
    assert body["fileError"] == "schedule.json could not be read: the defaults apply."
    assert [f["value"] for f in body["fields"]] == [True, 10]


def test_a_write_without_the_request_header_is_a_403_and_writes_nothing(
    client: TestClient, tmp_path: Path
) -> None:
    response = client.put(URL, json={"changes": {"automatic": False}}, headers={})
    assert (response.status_code, response.json()) == (
        403,
        {"detail": "missing X-Fairband-Request header"},
    )
    assert not (tmp_path / "config").exists()


def test_an_agents_write_is_a_403_and_writes_nothing(client: TestClient, tmp_path: Path) -> None:
    response = client.put(URL, json={"changes": {"automatic": False}}, headers=AGENT)
    assert (response.status_code, response.json()) == (403, {"detail": OWNERS})
    assert not (tmp_path / "config").exists()
