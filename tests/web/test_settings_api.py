"""The settings, policy and deciles routes (spec 2026-11-04 7.4 and 8.7), on the database of
``conftest.py``: three snapshots valued under the packaged policy at its defaults, listed in the
universe of one finished full refresh started at ``STARTED``."""

import json
from collections.abc import Callable
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from support.engine_companies import universe_deciles
from support.tickers import link
from support.web import HEADER, HOST, NOW, STARTED, _company, _settings

from fairband.engine import METHOD_VERSION
from fairband.engine.types import ValuationResult
from fairband.policy import Policy
from fairband.policy.settings import EMPTY_SETTINGS_HASH, SETTINGS, settings_hash
from fairband.store.companies import insert_companies
from fairband.store.db import connect, migrate
from fairband.store.refreshes import create_refresh, finish_refresh, save_deciles
from fairband.store.snapshots import insert_snapshot
from fairband.web.app import create_app

R_SOURCE = "design.md 6.2 (stocks method v1.7 section 3): required return r = 9%"
STALE = "settings: required_return: must be from 4% to 20%; reset it on the Settings page"
LINKED = ["AAPL.B", "AAPL.C"]  # two linked tickers of AAPL's company


def _setting(body: dict[str, Any], name: str) -> dict[str, Any]:
    found: dict[str, Any] = next(
        s for g in body["groups"] for s in g["settings"] if s["name"] == name
    )
    return found


def test_get_settings_shape(client: TestClient) -> None:
    body = client.get("/api/settings").json()
    assert set(body) == {"groups", "current", "valuedUnder"}
    assert [g["name"] for g in body["groups"]] == [
        "valuation",
        "flags",
        "validity",
        "universe",
        "refresh",
    ]
    assert [s["name"] for g in body["groups"] for s in g["settings"]] == [s.name for s in SETTINGS]
    r = next(s for s in body["groups"][0]["settings"] if s["name"] == "required_return")
    assert r == {
        "name": "required_return",
        "label": "Hurdle rate r",
        "description": r["description"],
        "unit": "fraction",
        "default": 0.09,
        "value": 0.09,
        "range": "4% to 20%, above g_T",
        "effect": "revalue",
        "source": R_SOURCE,
        "changed": False,
        "changedAt": None,
    }
    assert r["description"].startswith("The yearly return you require")
    assert body["current"] == {
        "policyVersion": "fairband-policy-v20",
        "settingsHash": EMPTY_SETTINGS_HASH,
    }
    assert body["valuedUnder"] == {
        "policyVersion": "fairband-policy-v20",
        "settingsHash": EMPTY_SETTINGS_HASH,
        "fullRefreshAt": STARTED.isoformat(),
        "universeChanged": False,
    }


def test_the_table_settings_serve_their_json_form(client: TestClient) -> None:
    body = client.get("/api/settings").json()
    runway = _setting(body, "runway_years")
    assert runway["default"] == runway["value"] == {"None": 5, "Narrow": 10, "Wide": 20}
    assert _setting(body, "fair_band")["value"] == [0.90, 1.10]
    assert _setting(body, "universe.cap_bands")["value"] == [
        [200e9, "Mega"],
        [10e9, "Large"],
        [2e9, "Mid"],
    ]
    workers = _setting(body, "refresh.workers")
    assert (workers["value"], workers["unit"], workers["effect"]) == (16, "count", "run")
    assert workers["source"].startswith("research.md D13")  # the refresh table's source line


def test_put_settings_all_or_none_and_the_notice(client: TestClient) -> None:
    r = client.put(
        "/api/settings",
        json={"changes": {"required_return": 0.1, "terminal_growth": 0.5}},
        headers=HEADER,
    )
    assert (
        r.status_code == 400
        and r.json()["detail"] == "required_return, terminal_growth: g_T must be below r"
    )
    assert client.get("/api/settings").json()["current"]["settingsHash"] == EMPTY_SETTINGS_HASH
    r = client.put(
        "/api/settings", json={"changes": {"required_return": 0.1}, "reason": "try"}, headers=HEADER
    )
    assert r.status_code == 200 and r.json()["current"]["settingsHash"] != EMPTY_SETTINGS_HASH
    assert r.json()["valuedUnder"]["settingsHash"] == EMPTY_SETTINGS_HASH  # the snapshots are older
    assert r.json() == client.get("/api/settings").json()  # the GET body
    assert r.json()["current"]["settingsHash"] == settings_hash({"required_return": 0.1})
    rr = _setting(r.json(), "required_return")
    assert (rr["value"], rr["default"], rr["changed"]) == (0.1, 0.09, True)
    assert rr["changedAt"] == NOW.isoformat()


def test_put_refuses_a_name_that_is_not_a_setting(client: TestClient) -> None:
    r = client.put("/api/settings", json={"changes": {"gone_value": 1}}, headers=HEADER)
    assert (r.status_code, r.json()) == (400, {"detail": "gone_value: not a setting"})
    r = client.put("/api/settings", json={"changes": {"fade_years": "five"}}, headers=HEADER)
    assert (r.status_code, r.json()) == (
        400,
        {"detail": "fade_years: 'five' is not a whole number"},
    )
    r = client.put("/api/settings", json={"reason": "none"}, headers=HEADER)
    assert (r.status_code, r.json()) == (400, {"detail": "changes: Field required"})


def test_a_put_of_the_removed_setting_is_refused(client: TestClient, db_path: Path) -> None:
    """Spec 2026-11-19 7.4 (Review Focus 2): policy v17 drops ``nri_flag_share``, so a save that
    names it is refused 400, never ignored, and writes nothing, the other change of the save
    included; the setting in its place saves."""
    changes = {"nri_flag_share": 0.05, "fade_years": 3}
    r = client.put("/api/settings", json={"changes": changes}, headers=HEADER)
    assert (r.status_code, r.json()) == (400, {"detail": "nri_flag_share: not a setting"})
    with closing(connect(db_path)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 0
    r = client.put(
        "/api/settings", json={"changes": {"one_time_items_share": 0.25}}, headers=HEADER
    )
    assert r.status_code == 200
    assert r.json()["current"]["settingsHash"] == settings_hash({"one_time_items_share": 0.25})
    shown = _setting(r.json(), "one_time_items_share")
    assert (shown["label"], shown["value"], shown["default"], shown["range"]) == (
        "One-time items, share of EPS",
        0.25,
        0.2,
        "1% to 50%",
    )
    assert shown["source"] == (
        "the founder, 2026-11-19: of four thresholds tested on 392 Mature Stable rows, 20% warns "
        "45% of rows and finds 89% of the large moves"
    )


def test_gurufocus_s_reuse_window_is_no_setting(client: TestClient, db_path: Path) -> None:
    """Spec 2026-11-19 8.9: policy v18 drops ``refresh.gf_reuse_days``, so the Settings form's
    refresh group ends at the FMP window, and a save that names it is refused 400 and writes
    nothing, the other change of the save included."""
    body = client.get("/api/settings").json()
    refresh = next(g["settings"] for g in body["groups"] if g["name"] == "refresh")
    assert [s["name"] for s in refresh] == [
        "refresh.workers",
        "refresh.fmp_calls_per_minute",
        "refresh.rate_limit_hold_s",
        "refresh.reuse_hours",
    ]
    changes = {"refresh.gf_reuse_days": 3, "fade_years": 3}
    r = client.put("/api/settings", json={"changes": changes}, headers=HEADER)
    assert (r.status_code, r.json()) == (400, {"detail": "refresh.gf_reuse_days: not a setting"})
    with closing(connect(db_path)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 0


def test_reset(client: TestClient) -> None:
    changes = {"required_return": 0.1, "fade_years": 3, "refresh.workers": 4}
    assert client.put("/api/settings", json={"changes": changes}, headers=HEADER).status_code == 200
    r = client.post("/api/settings/reset", json={"names": ["fade_years"]}, headers=HEADER)
    assert r.status_code == 200 and r.json() == client.get("/api/settings").json()
    assert [_setting(r.json(), n)["changed"] for n in changes] == [True, False, True]
    assert _setting(r.json(), "fade_years")["value"] == 5
    r = client.post("/api/settings/reset", json={}, headers=HEADER)  # no names: every setting
    assert r.status_code == 200
    assert not any(s["changed"] for g in r.json()["groups"] for s in g["settings"])
    assert r.json()["current"]["settingsHash"] == EMPTY_SETTINGS_HASH
    client.put("/api/settings", json={"changes": {"fade_years": 3}}, headers=HEADER)
    r = client.post("/api/settings/reset", headers=HEADER)  # no body at all: every setting too
    assert r.status_code == 200 and not _setting(r.json(), "fade_years")["changed"]


def test_put_needs_the_request_header(client: TestClient) -> None:
    r = client.put("/api/settings", json={"changes": {"required_return": 0.1}})
    assert (r.status_code, r.json()) == (403, {"detail": "missing X-Fairband-Request header"})
    assert client.post("/api/settings/reset", json={}).status_code == 403
    assert client.get("/api/settings").json()["current"]["settingsHash"] == EMPTY_SETTINGS_HASH


def test_a_universe_setting_changed_after_the_full_refresh(
    client: TestClient, db_path: Path, policy: Policy
) -> None:
    r = client.put(
        "/api/settings", json={"changes": {"universe.cap_floor_usd": 3e9}}, headers=HEADER
    )
    body = r.json()
    assert body["valuedUnder"]["universeChanged"] is True  # changed at NOW, after STARTED
    assert body["current"]["settingsHash"] == EMPTY_SETTINGS_HASH  # the universe is not hashed
    # The floor carries the Mid band's floor: the value is the effective policy's, and only the
    # floor, which the user changed, reads changed.
    bands = _setting(body, "universe.cap_bands")
    assert bands["value"] == [[200e9, "Mega"], [10e9, "Large"], [3e9, "Mid"]]
    assert bands["default"] == [[200e9, "Mega"], [10e9, "Large"], [2e9, "Mid"]]
    assert bands["changed"] is False
    assert _setting(body, "universe.cap_floor_usd")["changed"] is True

    later = datetime(2026, 11, 1, 10, 0, tzinfo=UTC)
    with closing(connect(db_path)) as conn:
        refresh_id = create_refresh(
            conn, "full", None, policy.version, METHOD_VERSION, later, EMPTY_SETTINGS_HASH
        )
        finish_refresh(conn, refresh_id, "done", later)
    under = client.get("/api/settings").json()["valuedUnder"]
    assert (under["fullRefreshAt"], under["universeChanged"]) == (later.isoformat(), False)


def test_a_universe_setting_reset_after_the_full_refresh(
    client_with_clock: Callable[[datetime], TestClient], db_path: Path, policy: Policy
) -> None:
    """The universe was built under the floor the reset removes; a reset deletes the row, so the
    change log, not the overlay, tells; a save back to the default does the same."""
    t1 = datetime(2026, 11, 2, 9, 0, tzinfo=UTC)
    floor = {"changes": {"universe.cap_floor_usd": 3e9}}
    assert client_with_clock(t1).put("/api/settings", json=floor, headers=HEADER).status_code == 200
    _full_refresh(db_path, policy, t1 + timedelta(hours=1))
    client = client_with_clock(t1 + timedelta(hours=2))
    assert client.get("/api/settings").json()["valuedUnder"]["universeChanged"] is False
    r = client.post(
        "/api/settings/reset", json={"names": ["universe.cap_floor_usd"]}, headers=HEADER
    )
    assert r.json()["valuedUnder"]["universeChanged"] is True
    assert not _setting(r.json(), "universe.cap_floor_usd")["changed"]  # no row left

    client.put("/api/settings", json=floor, headers=HEADER)
    _full_refresh(db_path, policy, t1 + timedelta(hours=3))
    client = client_with_clock(t1 + timedelta(hours=4))
    back = {"changes": {"universe.cap_floor_usd": 2e9}}  # the default: the row goes
    r = client.put("/api/settings", json=back, headers=HEADER)
    assert r.json()["valuedUnder"]["universeChanged"] is True
    other = client.put("/api/settings", json={"changes": {"fade_years": 3}}, headers=HEADER)
    assert other.json()["valuedUnder"]["universeChanged"] is True  # still, until a full refresh


def test_a_saved_threshold_leaves_the_screen_valued_under_the_settings_in_force(
    client: TestClient,
) -> None:
    """Spec 2026-11-23 thresholds, 5.3: a save of the margin of safety, the fair band or the trim
    multiple changes the value served and no settings hash, so the page has no revalue to ask
    for: what the screen was valued under is still what is in force. Each of the three says it
    takes effect at once."""
    safety = {"None": 0.45, "Narrow": 0.35, "Wide": 0.25}
    changes = {"trim_multiple": 1.2, "fair_band": [0.88, 1.12], "margin_of_safety": safety}
    r = client.put("/api/settings", json={"changes": changes}, headers=HEADER)
    assert r.status_code == 200
    body = r.json()
    assert body["current"]["settingsHash"] == EMPTY_SETTINGS_HASH
    assert body["valuedUnder"]["settingsHash"] == body["current"]["settingsHash"]
    for name, value in changes.items():
        found = _setting(body, name)
        assert (found["value"], found["changed"], found["effect"]) == (value, True, "at once")


def test_valued_under_counts_the_screens_snapshots_only(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """A full refresh under a higher floor admits AAPL alone; AAL and HGCO keep their snapshots
    under the old hash, two to one. A revalue under r = 10% values AAPL, the screen's one row,
    and the notice clears: the companies the universe dropped do not vote."""
    r = client.put("/api/settings", json={"changes": {"required_return": 0.1}}, headers=HEADER)
    current = r.json()["current"]["settingsHash"]
    later = datetime(2026, 11, 1, 10, 0, tzinfo=UTC)
    with closing(connect(db_path)) as conn:
        full = _full_refresh(db_path, policy, later)
        insert_companies(
            conn, [_company("AAPL", full, "Mature Growth Co", Decimal(150_000_000_000))]
        )
        revalue = create_refresh(
            conn, "revalue", None, policy.version, METHOD_VERSION, later, current
        )
        insert_snapshot(conn, replace(results["AAPL"], settings_hash=current), revalue)
        finish_refresh(conn, revalue, "done", later)
    assert [row["ticker"] for row in client.get("/api/screen").json()["rows"]] == ["AAPL"]
    under = client.get("/api/settings").json()["valuedUnder"]
    assert (under["policyVersion"], under["settingsHash"]) == (policy.version, current)


def test_valued_under_counts_a_company_once(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-12-02 share classes, 5.9: a revalue under r = 10% values AAPL, whose company
    lists AAPL.B and AAPL.C too, linked, each with a copy under the same hash. The three rows
    are one company against AAL's and HGCO's two under the old hash, so the screen is still
    valued under the old one."""
    r = client.put("/api/settings", json={"changes": {"required_return": 0.1}}, headers=HEADER)
    current = r.json()["current"]["settingsHash"]
    later = datetime(2026, 11, 1, 10, 0, tzinfo=UTC)
    aapl = replace(results["AAPL"], settings_hash=current)
    with closing(connect(db_path)) as conn:
        insert_companies(
            conn,
            [_company(s, 1, "Mature Growth Co", Decimal(150_000_000_000)) for s in LINKED],
        )
        link(conn, "AAPL", LINKED, "1001", 1)
        revalue = create_refresh(
            conn, "revalue", None, policy.version, METHOD_VERSION, later, current
        )
        source = insert_snapshot(conn, aapl, revalue)
        for symbol in LINKED:
            copy = replace(aapl, symbol=symbol)
            insert_snapshot(conn, copy, revalue, source_snapshot_id=source)
        finish_refresh(conn, revalue, "done", later)
    tickers = [row["ticker"] for row in client.get("/api/screen").json()["rows"]]
    assert tickers == ["AAL", "AAPL", "AAPL.B", "AAPL.C", "HGCO"]
    under = client.get("/api/settings").json()["valuedUnder"]
    assert (under["policyVersion"], under["settingsHash"]) == (policy.version, EMPTY_SETTINGS_HASH)


def _full_refresh(db_path: Path, policy: Policy, at: datetime) -> int:
    """A full refresh started and finished ``at``; its id."""
    with closing(connect(db_path)) as conn:
        refresh_id = create_refresh(
            conn, "full", None, policy.version, METHOD_VERSION, at, EMPTY_SETTINGS_HASH
        )
        finish_refresh(conn, refresh_id, "done", at)
    return refresh_id


def test_valued_under_before_any_snapshot_or_full_refresh(tmp_path: Path, policy: Policy) -> None:
    """Nothing valued yet: no versions to cite; and with no full refresh, any universe setting
    changed is a change the universe has not seen."""
    path = tmp_path / "empty.db"
    with closing(connect(path)) as conn:
        migrate(conn)
    app = create_app(_settings(tmp_path, path), policy, lambda: connect(path), clock=lambda: NOW)
    with TestClient(app, base_url=HOST) as c:
        assert c.get("/api/settings").json()["valuedUnder"] == {
            "policyVersion": None,
            "settingsHash": None,
            "fullRefreshAt": None,
            "universeChanged": False,
        }
        changes = {"universe.manual_exclusions": ["xyz"]}
        r = c.put("/api/settings", json={"changes": changes}, headers=HEADER)
        assert _setting(r.json(), "universe.manual_exclusions")["value"] == ["XYZ"]
        assert r.json()["valuedUnder"]["universeChanged"] is True


def test_a_stored_row_the_policy_refuses_is_a_409_until_reset(
    client: TestClient, db_path: Path
) -> None:
    client.put("/api/settings", json={"changes": {"fade_years": 3}}, headers=HEADER)
    with closing(connect(db_path)) as conn, conn:
        conn.execute(
            "INSERT INTO settings VALUES ('required_return', '0.5', ?)", (NOW.isoformat(),)
        )
    for path in ("/api/settings", "/api/policy", "/api/screen", "/api/groups?by=phase"):
        r = client.get(path)
        assert (r.status_code, r.json()) == (409, {"detail": STALE}), path
    assert client.get("/api/companies/AAPL").status_code == 409
    r = client.post("/api/settings/reset", json={"names": ["required_return"]}, headers=HEADER)
    assert r.status_code == 200
    assert _setting(r.json(), "fade_years")["changed"] is True  # the other row is kept
    assert client.get("/api/screen").status_code == 200


def test_a_stored_row_of_a_removed_setting_is_skipped(client: TestClient, db_path: Path) -> None:
    """Spec 2026-11-19 5 point 4 and 7.4: every read answers as if the row were not stored, and
    the next save deletes it."""
    client.put("/api/settings", json={"changes": {"fade_years": 3}}, headers=HEADER)
    with closing(connect(db_path)) as conn, conn:
        conn.execute("INSERT INTO settings VALUES ('gone_value', '1', ?)", (NOW.isoformat(),))
    for path in ("/api/settings", "/api/policy", "/api/screen", "/api/groups?by=phase"):
        assert client.get(path).status_code == 200, path
    assert client.get("/api/companies/AAPL").status_code == 200
    r = client.get("/api/settings")
    assert r.json()["current"]["settingsHash"] == settings_hash({"fade_years": 3})
    r = client.put("/api/settings", json={"changes": {"required_return": 0.1}}, headers=HEADER)
    assert r.status_code == 200
    with closing(connect(db_path)) as conn:
        names = [row[0] for row in conn.execute("SELECT name FROM settings ORDER BY name")]
    assert names == ["fade_years", "required_return"]


def test_policy_route_has_the_cited_values_and_no_table(client: TestClient) -> None:
    body = client.get("/api/policy").json()
    assert (body["version"], body["settingsHash"], body["changed"]) == (
        "fairband-policy-v20",
        EMPTY_SETTINGS_HASH,
        0,
    )
    assert body["values"]["required_return"] == {
        "value": 0.09,
        "unit": "fraction",
        "source": R_SOURCE,
        "setting": True,
        "changed": False,
    }
    # the edges are each row's own, by its moat class (spec 2026-11-23 thresholds, 5.2): the
    # page cites the margin of safety, the fair band and the trim multiple, no one set of edges
    assert "designation_edges" not in body["values"]
    assert body["values"]["fair_band"]["value"] == [0.90, 1.10]
    assert body["values"]["trim_multiple"]["value"] == 1.35
    assert body["values"]["wide_terminal_roic_cap"]["value"] == 0.13
    # the cap on the return without goodwill is a setting since 2026-11-15 (method 4.6, B-170)
    cap = body["values"]["return_without_goodwill_cap"]
    assert (cap["value"], cap["unit"], cap["setting"], cap["changed"]) == (
        0.25,
        "fraction",
        True,
        False,
    )
    read_only = {
        "peer_margin_min_years": 5,
        "z_distress": 1.1,
        "z_safe": 2.6,
        "f_score_low": 1,
        "implied_margin_bounds": [-0.5, 1.0],
        "inflation_max": 0.1,  # the Methodology page names the two bounds (spec 2026-11-10 10)
        "fx_stale_days": 7,
        # the stock-pay thresholds and the share-count band (spec 2026-11-13 7.1 and 8)
        "sbc_material_share": 0.02,
        "sbc_basis_tax_share": 0.5,
        "sbc_basis_gap_multiple": 10.0,
        "share_count_gap_band": [0.7, 1.3],
        "sheet_shift_multiple": 3.0,  # the note sheet-shift (spec 2026-11-13 12.5)
        "thin_revenue_step_max": 0.5,  # the thin revenue step (spec 2026-11-14 6.2)
        "warning_mark_min": 3,  # the mark's count of warnings (spec 2026-11-19 7.4)
    }
    for name, value in read_only.items():
        entry = body["values"][name]
        assert (entry["value"], entry["setting"], entry["changed"]) == (value, False, False), name
        assert entry["source"], name
    units = (body["values"]["inflation_max"]["unit"], body["values"]["fx_stale_days"]["unit"])
    assert units == ("fraction", "days")
    units = tuple(
        body["values"][name]["unit"]
        for name in (
            "sbc_material_share",
            "sbc_basis_tax_share",
            "sbc_basis_gap_multiple",
            "share_count_gap_band",
            "sheet_shift_multiple",
            "thin_revenue_step_max",
            "warning_mark_min",
        )
    )
    assert units == ("fraction", "fraction", "times", "times", "times", "fraction", "count")
    one_time = body["values"]["one_time_items_share"]
    assert (one_time["value"], one_time["unit"], one_time["setting"]) == (0.2, "fraction", True)
    assert "nri_flag_share" not in body["values"]
    # policy v18 drops the Moat Score's two thresholds and GuruFocus's window (spec 2026-11-19 8.9)
    for gone in ("moat_wide_min", "moat_narrow_min", "refresh.gf_reuse_days"):
        assert gone not in body["values"], gone
    assert set(body["values"]) == {s.name for s in SETTINGS} | set(read_only) | {
        "wide_terminal_roic_cap",
    }
    assert "base_rates" not in body["values"] and "synthetic_rating" not in body["values"]
    assert "key" not in json.dumps(body).lower()
    for table in ("excluded_industries", "symbol_exclude_patterns", "default_probability"):
        assert table not in json.dumps(body), table


def test_policy_route_follows_the_settings(client: TestClient) -> None:
    client.put("/api/settings", json={"changes": {"required_return": 0.1}}, headers=HEADER)
    body = client.get("/api/policy").json()
    assert body["changed"] == 1 and body["settingsHash"] == settings_hash({"required_return": 0.1})
    assert body["values"]["required_return"]["value"] == 0.1
    assert body["values"]["required_return"]["changed"] is True
    cap = body["values"]["wide_terminal_roic_cap"]  # r + the spread
    assert cap["value"] == 0.1 + 0.04 and cap["changed"] is True
    assert body["values"]["fair_band"]["changed"] is False


def test_deciles_route(client: TestClient, db_path: Path) -> None:
    r = client.get("/api/deciles")
    assert (r.status_code, r.json()) == (404, {"detail": "no deciles yet"})
    deciles = universe_deciles()
    with closing(connect(db_path)) as conn:
        save_deciles(conn, 1, deciles, NOW)
    r = client.get("/api/deciles")
    assert r.status_code == 200
    assert r.json() == {
        "edges": list(deciles.growth_edges),
        "words": {
            "Very High": [9, 10],
            "High": [7, 8],
            "Moderate": [5, 6],
            "Low": [3, 4],
            "Close to zero or negative": [1, 2],
        },
        "n": deciles.n_growth,
    }
    assert len(r.json()["edges"]) == 9
