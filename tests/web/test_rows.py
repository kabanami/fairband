"""The agents' fields on the screen's rows (spec 2026-11-06 Tier 2, 16 and 18.1), on the database of
``conftest.py``: AAPL valued on the Mature Growth route, AAL refused for its target margin and HGCO
valued on the revenue growth route, each with one snapshot. A row's ``reviewed`` is its current
review's value when the review rests on the row's snapshot or one the snapshot reprices; else, on a
row the route refused, its newest secondary valuation's value a share by the same rule, the
fallback standing in there (spec 11); else ``None``; ``overrides`` counts the overrides inside that
review; ``agentStance`` and ``covered`` read the latest published report. Where ``reviewed`` is
filled, the row's band, levels, price ÷ value and designation are the filling record's, the word at
the latest price on the effective edges, and ``mechanical`` stays the engine's value (18.1, plan
3). Where a review fills ``reviewed``, the row's flag words and its count of quality warnings are
the review's; a secondary valuation has no flags, so a row it fills keeps the snapshot's (spec
2026-11-13 8a). The row's ``warnings`` and ``marked`` read the snapshot's flags alone, never a
review's (spec 2026-11-19 7.5). Where a review fills ``reviewed``, the row's ``phase`` is the
review's result's; ``mechanicalPhase`` is always the snapshot's (spec 2026-11-23 refresh
experience, 4.4)."""

import sqlite3
from collections.abc import Callable, Mapping
from contextlib import closing
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from support.engine_companies import (
    fx_inputs,
    mature_growth_inputs,
    universe_deciles,
    young_growth_inputs,
)
from support.tickers import link
from support.web import HEADER, HOST, NOW, TODAY, _settings, universe_row
from support.web_app import list_only

from fairband.engine.designation import designation_for
from fairband.engine.flags import flag_count
from fairband.engine.levels import moat_of, standing_for, validity_state
from fairband.engine.overrides import Override
from fairband.engine.review import Review, review_company
from fairband.engine.route import NO_METHOD, CompanyInputs, reprice, value_company
from fairband.engine.secondary import Part, secondary_value
from fairband.engine.types import PHASE_NUMBER, Flag, Phase, ValuationResult
from fairband.policy import Moat, Policy
from fairband.policy.settings import apply_overlay
from fairband.schedule.prices import Quote
from fairband.store.db import connect, transaction
from fairband.store.ledger import OWNER, Writer
from fairband.store.moat import moat_row
from fairband.store.multiples import log_snapshot, multiples_log_for
from fairband.store.overrides import drop_override, insert_override
from fairband.store.reports import insert_report
from fairband.store.reviews import (
    ReviewRow,
    clear_held,
    held_row,
    insert_review,
    latest_review,
    set_held_state,
)
from fairband.store.secondary import SecondaryRow, insert_secondary, secondary_row
from fairband.store.snapshots import (
    SnapshotRow,
    insert_snapshot,
    latest_snapshot,
    snapshot_row,
)
from fairband.web.app import create_app
from fairband.web.rows import (
    NO_AGENT_FIELDS,
    agent_fields,
    live_row,
    placeholder_row,
    screen_row,
    shown_phase,
    sort_rows,
)

AGENT = Writer("agent", "claude-opus-5-5", "claude-code/2.1")
PUBLISHED = datetime(2026, 11, 1, 8, 0, tzinfo=UTC)
SECTIONS = [{"heading": "Summary", "parts": ["The business."]}]
NO_AGENT = (None, 0, None, None)  # reviewed, overrides, agentStance, covered
# The row's band, levels, price ÷ value and word: the filling record's where ``reviewed`` is set.
LEVELS = (
    "fairValue",
    "fairLow",
    "fairHigh",
    "buyLevel",
    "trimLevel",
    "priceToValue",
    "designation",
)


def _rows(client: TestClient, query: str = "") -> dict[str, dict[str, Any]]:
    response = client.get(f"/api/screen{query}")
    assert response.status_code == 200, response.text
    return {row["ticker"]: row for row in response.json()["rows"]}


def _tickers(client: TestClient, query: str) -> list[str]:
    return list(_rows(client, query))


def _agents(row: dict[str, Any]) -> tuple[Any, ...]:
    return (row["reviewed"], row["overrides"], row["agentStance"], row["covered"])


def _levels(row: dict[str, Any]) -> dict[str, Any]:
    """The row's band, levels, price ÷ value and word."""
    return {key: row[key] for key in LEVELS}


def _engines(snapshot: SnapshotRow) -> dict[str, Any]:
    """The engine's band, levels, price ÷ value and word: the snapshot's own."""
    figures = (snapshot.value, snapshot.fair_low, snapshot.fair_high, snapshot.buy_level)
    rest = (snapshot.trim_level, snapshot.price_to_value, snapshot.designation)
    return dict(zip(LEVELS, figures + rest, strict=True))


def _record(
    record: ReviewRow | SecondaryRow,
    value: float,
    price: float,
    policy: Policy,
    table_moat: Moat | None = None,
) -> dict[str, Any]:
    """The band, levels, price ÷ value and word a row shows for ``record``, whose value is
    ``value``, at ``price``: on ``policy`` and the record's own moat class, a review's result's,
    else ``table_moat``, the company's class in the moat table, which a secondary valuation
    reads (spec 2026-11-23 thresholds, 5.3)."""
    moat = (moat_of(record.result) if isinstance(record, ReviewRow) else None) or table_moat
    assert moat is not None
    return _in_force(value, moat, price, policy)


def _table_moat(db_path: Path, symbol: str) -> Moat | None:
    """The class of the company's row of the moat table, none without a row."""
    with closing(connect(db_path)) as conn:
        row = moat_row(conn, symbol)
    return None if row is None else row.moat


def _phased(result: ValuationResult, phase: Phase | None) -> ValuationResult:
    """``result`` with its phase ``phase``, as a ``phase`` override sets a review's."""
    return replace(result, phase=replace(result.phase, phase=phase))


def _review(
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    phase: Phase | None = None,
) -> tuple[int, float]:
    """An applied growth.belief override of AAPL at 8% and the review it produced on AAPL's
    latest snapshot, its result's phase ``phase`` where one is given, the route's otherwise; the
    override's id and the review's value."""
    with closing(connect(db_path)) as conn:
        snapshot = latest_snapshot(conn, "AAPL")
        assert snapshot is not None
        override_id = insert_override(
            conn,
            "AAPL",
            "growth.belief",
            results["AAPL"].intermediates["belief"]["rate"],
            0.08,
            "ratio",
            "guidance raised",
            [{"kind": "transcript", "ref": "Q3 call", "note": ""}],
            "lasting",
            None,
            None,
            snapshot.id,
            AGENT,
            NOW,
            "applied",
            "",
        )
        belief = Override(override_id, "growth.belief", 0.08, "agent", AGENT.actor, NOW, "raised")
        inputs = replace(mature_growth_inputs(), symbol="AAPL")
        review = review_company(
            inputs, universe_deciles(), policy, TODAY, [belief], results["AAPL"]
        )
        if phase is not None:
            review = replace(review, result=_phased(review.result, phase))
        insert_review(conn, review, "AAPL", snapshot.id, None, clock=lambda: NOW)
    value = review.result.value
    assert value is not None and value != results["AAPL"].value
    return override_id, value


def _aal_review(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult], margin: float | None
) -> float | None:
    """An applied margin.target override of AAL, whose route refused for its target margin, and
    the review on AAL's snapshot: valued at ``margin``, else refused; the review's value."""
    with closing(connect(db_path)) as conn:
        snapshot_id = _latest(db_path, "AAL")
        override_id = insert_override(
            conn,
            "AAL",
            "margin.target",
            None,
            0.2 if margin is None else margin,
            "ratio",
            "the peers by hand",
            [{"kind": "filing", "ref": "10-K 2025", "note": ""}],
            "lasting",
            None,
            None,
            snapshot_id,
            AGENT,
            NOW,
            "applied",
            "",
        )
        refused = results["AAL"]
        if margin is None:
            result = replace(refused, refusal="the reviewed margin is refused")
            review = Review(result, None, (), (override_id,))
        else:
            target = Override(override_id, "margin.target", margin, "agent", AGENT.actor, NOW, "")
            inputs = replace(young_growth_inputs(), symbol="AAL", peers=())
            review = review_company(inputs, universe_deciles(), policy, TODAY, [target], refused)
        insert_review(conn, review, "AAL", snapshot_id, None, clock=lambda: NOW)
    return review.result.value


def snapshot_of(db_path: Path, snapshot_id: int) -> SnapshotRow:
    with closing(connect(db_path)) as conn:
        found = snapshot_row(conn, snapshot_id)
    assert found is not None
    return found


def _latest(db_path: Path, symbol: str) -> int:
    """The id of the company's latest snapshot."""
    return _newest(db_path, symbol).id


def _newest(db_path: Path, symbol: str) -> SnapshotRow:
    """The company's latest snapshot."""
    with closing(connect(db_path)) as conn:
        snapshot = latest_snapshot(conn, symbol)
    assert snapshot is not None
    return snapshot


def _current_review(db_path: Path, symbol: str) -> ReviewRow:
    """The company's current review."""
    with closing(connect(db_path)) as conn:
        review = latest_review(conn, symbol)
    assert review is not None
    return review


def _refused_review(
    db_path: Path,
    results: dict[str, ValuationResult],
    override_id: int,
    phase: Phase | None = None,
) -> None:
    """A newer review of AAPL on its latest snapshot, with ``override_id`` inside, that
    refused; its result's phase ``phase`` where one is given, the engine's otherwise."""
    mechanical = results["AAPL"]
    refused = replace(
        mechanical if phase is None else _phased(mechanical, phase),
        value=None,
        levels=None,
        price_to_value=None,
        designation=None,
        refusal="the reviewed belief is refused",
    )
    review = Review(refused, mechanical.value, (), (override_id,))
    with closing(connect(db_path)) as conn:
        insert_review(conn, review, "AAPL", _latest(db_path, "AAPL"), None, clock=lambda: NOW)


def _report(
    db_path: Path,
    symbol: str,
    stance: str,
    writer: Writer = AGENT,
    at: datetime = PUBLISHED,
    snapshot_id: int | None = None,
) -> None:
    """A published valuation review of ``symbol`` on ``snapshot_id``, its latest by default."""
    with closing(connect(db_path)) as conn:
        insert_report(
            conn,
            symbol,
            "valuation review",
            stance,
            SECTIONS,
            None,
            _latest(db_path, symbol) if snapshot_id is None else snapshot_id,
            None,
            None,
            None,
            writer,
            at,
        )


def _secondary(
    db_path: Path, policy: Policy, symbol: str, snapshot_id: int, fcff: tuple[float, ...]
) -> int:
    """A secondary valuation of ``symbol`` on ``snapshot_id``, one part on ``fcff`` over a billion
    shares; its id."""
    part = Part("the business", fcff, 0.0, None)
    valuation = secondary_value(
        parts=[part], debt=0.0, cash=0.0, shares=1e9, price=150.0, moat="Wide", policy=policy
    )
    with closing(connect(db_path)) as conn:
        return insert_secondary(
            conn,
            symbol,
            snapshot_id,
            [part],
            valuation,
            "a second view",
            [{"kind": "filing", "ref": "10-K 2025", "note": None}],
            "none",
            "none",
            policy.version,
            policy.settings_hash,
            None,
            AGENT,
            NOW,
        )


def _snapshot(db_path: Path, result: ValuationResult) -> None:
    """A later snapshot of the company under the fixture's refresh."""
    with closing(connect(db_path)) as conn:
        insert_snapshot(conn, result, 1, clock=lambda: NOW)


def test_the_rows_carry_the_agents_fields(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    _, value = _review(db_path, policy, results)
    _report(db_path, "AAPL", "hold")
    rows = _rows(client)
    covered = {"at": "2026-11-01T08:00:00+00:00", "actor": "claude-opus-5-5", "expired": False}
    assert _agents(rows["AAPL"]) == (value, 1, "hold", covered)
    # the fair value follows the reviewed value; the Mechanical column keeps the engine's (plan 3)
    assert (rows["AAPL"]["mechanical"], rows["AAPL"]["fairValue"]) == (results["AAPL"].value, value)
    for symbol in ("AAL", "HGCO"):
        assert _agents(rows[symbol]) == NO_AGENT, symbol
    # a numeric column: the reviewed row first either way, the rows with none after it
    assert _tickers(client, "?sort=reviewed") == ["AAPL", "AAL", "HGCO"]
    assert _tickers(client, "?sort=reviewed&dir=desc") == ["AAPL", "AAL", "HGCO"]


def test_an_owners_report_names_the_owner(client: TestClient, db_path: Path) -> None:
    """A report the owner published names no model: the mark's title names the principal."""
    _report(db_path, "HGCO", "avoid", writer=OWNER)
    covered = _rows(client)["HGCO"]["covered"]
    assert covered == {"at": "2026-11-01T08:00:00+00:00", "actor": "owner", "expired": False}


def test_a_review_on_an_older_snapshot_is_still_the_rows_reviewed_value(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """The review the company holds fills the row through a reprice and through a revalue alike
    (spec 2026-11-23 held reviewed value, section 2), with the new mechanical value beside it."""
    _, value = _review(db_path, policy, results)
    cited = results["AAPL"]
    assert cited.value is not None
    repriced = reprice(cited, 160.0, date(2026, 11, 2), policy)
    _snapshot(db_path, repriced)
    aapl = _rows(client)["AAPL"]
    assert (aapl["reviewed"], aapl["overrides"], aapl["price"]) == (value, 1, 160.0)  # a reprice
    _snapshot(db_path, replace(repriced, value=cited.value + 1.0))  # a revalue
    aapl = _rows(client)["AAPL"]
    assert (aapl["reviewed"], aapl["overrides"], aapl["mechanical"]) == (
        value,
        1,
        cited.value + 1.0,
    )


def test_a_cleared_review_leaves_no_reviewed_value(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-11-23 held reviewed value, 5.1: a dropped override alone does not end the review
    the company holds, as a refresh's drop does not; the row is mechanical again once the held
    review is cleared, as an agent's drop of the last override clears it."""
    override_id, value = _review(db_path, policy, results)
    with closing(connect(db_path)) as conn:
        drop_override(conn, override_id, "guidance withdrawn", NOW)
    assert _rows(client)["AAPL"]["reviewed"] == value
    with closing(connect(db_path)) as conn:
        clear_held(conn, "AAPL")
    assert _agents(_rows(client)["AAPL"]) == NO_AGENT


def test_a_held_row_reads_expired_early_and_keeps_its_number(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-11-23 held reviewed value, 5.3 and 5.7: a reviewed row's freshness is its held
    review's state. With a reason stored it reads expired, with ``expiredEarly``, so the filter
    that hides expired rows hides it, and it keeps its number. The detail's review gives the
    state, the day, the sentences and the reading; with no reason the state is the window's."""
    _, value = _review(db_path, policy, results)
    row = _rows(client)["AAPL"]
    assert (row["reviewed"], row["expiredEarly"]) == (value, False)
    block = client.get("/api/companies/AAPL").json()["review"]["held"]
    assert (block["state"], block["reasons"], block["earlyAt"]) == (row["freshness"], [], None)
    with closing(connect(db_path)) as conn:
        held = held_row(conn, "AAPL")
        assert held is not None
        facts = replace(
            held,
            newer_period=date(2026, 12, 26),
            reading_value=value * 2,
            early_at=date(2026, 11, 14),
        )
        set_held_state(conn, facts)
    row = _rows(client)["AAPL"]
    assert (row["reviewed"], row["freshness"], row["expiredEarly"]) == (value, "expired", True)
    assert client.get("/api/companies/AAPL").json()["review"]["held"] == {
        "state": "expired-early",
        "earlyAt": "2026-11-14",
        "reasons": [
            "The company has reported a newer period (to 26 Dec 2026).",
            f"Computed again on today's data, the review gives ${value * 2:,.2f} (+100%).",
        ],
        "reading": value * 2,
        "readingRefusal": None,
        "readingLine": None,
        "validUntil": row["validUntil"],
    }


def test_a_held_review_shows_whatever_snapshot_its_newest_copy_stands_on(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-11-23 held reviewed value, section 2: the Reviewed column shows the value of the
    company's last made review, whatever a refresh computes. A snapshot of other figures written
    with no copy of the held review on it, as before the first refresh after the migration or
    after a carry that failed, does not hide the held value: the row and the detail show it, at
    the latest price, beside the new mechanical value."""
    _, value = _review(db_path, policy, results)
    cited = results["AAPL"]
    assert cited.value is not None
    _snapshot(db_path, replace(cited, value=cited.value + 1.0, price=140.0))
    row = _rows(client)["AAPL"]
    assert (row["reviewed"], row["mechanical"], row["price"]) == (value, cited.value + 1.0, 140.0)
    assert row["priceToValue"] == pytest.approx(140.0 / value)
    detail = client.get("/api/companies/AAPL").json()
    assert detail["review"]["value"] == value and detail["review"]["held"]["reasons"] == []


def test_a_reviewed_row_s_window_is_its_held_review_s(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 5.2 and 5.7: the row's "valid until" is the window of the snapshot the review was
    made on, which its copies keep, whatever the latest snapshot's window is; a row no review
    fills keeps the snapshot's window and state, and is never expired early."""
    _review(db_path, policy, results)
    with closing(connect(db_path)) as conn:
        review = latest_review(conn, "AAPL")
        assert review is not None
        ended = (NOW.date() - timedelta(days=1)).isoformat()
        conn.execute(
            "UPDATE reviews SET result = json_set(result, '$.valid_until', ?) WHERE id = ?",
            (ended, review.id),
        )
        conn.commit()
    rows = _rows(client)
    snapshot = _newest(db_path, "AAPL")
    assert snapshot.valid_until.isoformat() != ended
    held = rows["AAPL"]
    assert (held["validUntil"], held["freshness"], held["expiredEarly"]) == (
        ended,
        "expired",
        False,
    )
    plain = rows["HGCO"]
    other = _newest(db_path, "HGCO")
    assert plain["reviewed"] is None and plain["expiredEarly"] is False
    assert plain["validUntil"] == other.valid_until.isoformat()
    assert plain["freshness"] == validity_state(
        other.data_date, other.valid_until, NOW.date(), policy.aging_fraction
    )


def test_a_secondary_stands_in_where_the_route_refuses(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """Spec 11: a secondary valuation stands in on the row where the route refuses, the fallback.
    One made before plan 3 on a valued snapshot stays on file and fills nothing: a valued row
    with a secondary and no review has no reviewed value."""
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
        hgco = secondary_row(conn, secondaries["HGCO"])
    assert secondary is not None and hgco is not None and results["AAL"].value is None
    _, value = _review(db_path, policy, results)
    rows = _rows(client)
    aal = rows["AAL"]
    assert (aal["reviewed"], aal["overrides"], aal["mechanical"]) == (
        secondary.value_per_share,
        0,
        None,
    )
    assert results["HGCO"].value is not None and hgco.value_per_share > 0
    assert _agents(rows["HGCO"]) == NO_AGENT  # the route values the row: the fallback fills nothing
    assert (rows["AAPL"]["reviewed"], rows["AAPL"]["overrides"]) == (value, 1)  # the review leads
    # a reprice keeps it, and so does a refresh that replaces its snapshot with other data: it
    # holds until a newer one or a made review that values the company (spec 2026-11-23 held
    # reviewed value, 5.9)
    refused = results["AAL"]
    _snapshot(db_path, replace(refused, price=140.0))
    assert _rows(client)["AAL"]["reviewed"] == secondary.value_per_share
    _snapshot(db_path, replace(refused, data_date=date(2026, 11, 2)))
    stays = _rows(client)["AAL"]
    assert (stays["reviewed"], stays["expiredEarly"]) == (secondary.value_per_share, False)
    made_on = snapshot_of(db_path, secondary.snapshot_id)
    assert stays["validUntil"] == made_on.valid_until.isoformat()  # the window of its making
    held = client.get("/api/companies/AAL").json()["secondary"]["held"]
    assert (held["state"], held["reasons"], held["reading"]) == (stays["freshness"], [], None)


def test_a_secondary_valuation_expires_early_when_the_route_values_the_company(
    client: TestClient,
    db_path: Path,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """Spec 5.9 and 7: the route now values AAL, whose row a secondary valuation filled. The
    secondary still fills the Reviewed column, expired early, and its detail names the route's
    value; the Mechanical column shows that value."""
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
    assert secondary is not None
    valued = replace(results["HGCO"], symbol="AAL")
    assert valued.value is not None
    _snapshot(db_path, valued)
    row = _rows(client)["AAL"]
    assert (row["reviewed"], row["mechanical"]) == (secondary.value_per_share, valued.value)
    assert (row["freshness"], row["expiredEarly"]) == ("expired", True)
    held = client.get("/api/companies/AAL").json()["secondary"]["held"]
    assert held["state"] == "expired-early"
    assert held["reasons"][-1] == f"The route now values the company, at ${valued.value:,.2f}."


def test_a_secondary_valuation_expires_early_at_a_newer_period(
    client: TestClient,
    db_path: Path,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """Spec 5.9: a newer period on file than the one the secondary valuation was made on expires
    it early, by the review's first sentence; the row keeps the figure."""
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
        assert secondary is not None
        conn.execute(
            "UPDATE snapshots SET result = json_set(result, '$.intermediates.trailing_end',"
            " '2026-09-30') WHERE id = ?",
            (secondary.snapshot_id,),
        )
        conn.commit()
    refused = results["AAL"]
    later = replace(refused, intermediates=refused.intermediates | {"trailing_end": "2026-12-31"})
    _snapshot(db_path, later)
    row = _rows(client)["AAL"]
    assert (row["reviewed"], row["expiredEarly"]) == (secondary.value_per_share, True)
    held = client.get("/api/companies/AAL").json()["secondary"]["held"]
    assert held["reasons"] == ["The company has reported a newer period (to 31 Dec 2026)."]


def test_a_refused_review_on_a_valued_row_leaves_no_reviewed_value(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """The current review on the latest snapshot refused, so it has no value, and the route
    valued the row: the secondary valuation on that snapshot, made before plan 3, is not the
    cell's value; the fallback stands in only where the route refused."""
    override_id, _ = _review(db_path, policy, results)
    _refused_review(db_path, results, override_id)
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAPL"])
    assert secondary is not None and secondary.value_per_share > 0
    mechanical = results["AAPL"].value
    aapl = _rows(client)["AAPL"]
    assert (aapl["reviewed"], aapl["overrides"], aapl["mechanical"]) == (None, 0, mechanical)


def test_on_a_refused_row_a_valued_review_leads_the_secondary(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """AAL's route refused and its secondary valuation counts: a valued review fills the cell with
    its value and its override; a newer review that refuses leaves the secondary to stand in, with
    no override inside it."""
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
    assert secondary is not None and results["AAL"].value is None
    value = _aal_review(db_path, policy, results, 0.2)
    assert value is not None and value != secondary.value_per_share
    aal = _rows(client)["AAL"]
    assert (aal["reviewed"], aal["overrides"], aal["mechanical"]) == (value, 1, None)
    # the levels follow the record that fills the cell (18.1, plan 3)
    assert _levels(aal) == _record(_current_review(db_path, "AAL"), value, 150.0, policy)
    assert _aal_review(db_path, policy, results, None) is None
    aal = _rows(client)["AAL"]
    assert (aal["reviewed"], aal["overrides"]) == (secondary.value_per_share, 0)
    table = _table_moat(db_path, "AAL")
    assert _levels(aal) == _record(secondary, secondary.value_per_share, 150.0, policy, table)


def test_a_counting_review_sets_the_rows_levels(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 18.1, plan 3: where the review fills Reviewed, the row's band, levels, price ÷ value
    and designation are the review's, the word at the latest price on the effective edges and
    never the word stored with the review; the Mechanical column, the moat and the intermediates
    stay the engine's. Repriced at $115, the review's $143.32 reads below, where the mechanical
    $127.68 reads near and the review was stored near at $150. The research read says the same
    word."""
    _, value = _review(db_path, policy, results)
    review = _current_review(db_path, "AAPL")
    aapl = _rows(client)["AAPL"]
    assert _levels(aapl) == _record(review, value, 150.0, policy)
    assert (aapl["reviewed"], aapl["mechanical"]) == (value, results["AAPL"].value)
    _snapshot(db_path, reprice(results["AAPL"], 115.0, date(2026, 11, 2), policy))
    latest = _newest(db_path, "AAPL")
    aapl = _rows(client)["AAPL"]
    assert _levels(aapl) == _record(review, value, 115.0, policy)
    assert (review.designation, latest.designation, aapl["designation"]) == (
        "near",
        "near",
        "below",
    )
    assert (aapl["mechanical"], aapl["price"]) == (latest.value, 115.0)
    im = latest.result.intermediates
    assert (aapl["moat"], aapl["impliedGrowth"]) == (im["moat"], im["implied_growth"])
    found = client.get("/api/companies/AAPL").json()["review"]
    assert (found["priceToValue"], found["designation"]) == (
        aapl["priceToValue"],
        aapl["designation"],
    )


def test_a_refused_review_leaves_the_engines_levels(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """Plan 3, Review Focus 3: a newer review that refused on a valued row fills nothing, so the
    row's band, levels and word are the engine's again; the secondary made before plan 3 on that
    snapshot fills nothing either."""
    override_id, value = _review(db_path, policy, results)
    assert _rows(client)["AAPL"]["fairValue"] == value
    _refused_review(db_path, results, override_id)
    aapl = _rows(client)["AAPL"]
    assert (aapl["reviewed"], aapl["overrides"]) == (None, 0)
    assert _levels(aapl) == _engines(_newest(db_path, "AAPL"))
    assert aapl["fairValue"] == aapl["mechanical"] == results["AAPL"].value


def test_a_refused_rows_secondary_sets_the_levels(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """Spec 18.1, plan 3: on AAL's refused row the secondary valuation fills Reviewed, and the
    row's band, levels and word are its own, the word at the latest price: below at $150, the
    price it was made at, and above once a reprice to $200 puts the price at 1.12 × its $178.24,
    over the band's 1.10.
    The Mechanical column stays empty and the refusal stays; the research read says the same
    word."""
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
    assert secondary is not None
    value, table = secondary.value_per_share, _table_moat(db_path, "AAL")
    refused = results["AAL"]
    aal = _rows(client)["AAL"]
    assert _levels(aal) == _record(secondary, value, 150.0, policy, table)
    assert aal["designation"] == secondary.designation == "below"
    assert (aal["mechanical"], aal["refusal"], aal["moat"]) == (None, refused.refusal, table)
    _snapshot(db_path, replace(refused, price=200.0))  # a reprice
    aal = _rows(client)["AAL"]
    assert _levels(aal) == _record(secondary, value, 200.0, policy, table)
    assert (aal["designation"], aal["mechanical"]) == ("above", None)
    found = client.get("/api/companies/AAL").json()["secondary"]
    assert (found["priceToValue"], found["designation"]) == (
        aal["priceToValue"],
        aal["designation"],
    )


def test_the_rows_word_reads_the_effective_edges(
    client: TestClient, secondaries: dict[str, int]
) -> None:
    """The row's word reads the settings' edges at once, as the drawer's does: AAL's secondary at
    0.84 × its value is below under the default edges and near under a fair band from 0.6, every
    margin of safety at 45% so each class's edges still ascend."""
    assert _rows(client)["AAL"]["designation"] == "below"
    safety = {"None": 0.45, "Narrow": 0.45, "Wide": 0.45}
    changes = {"fair_band": [0.6, 1.15], "margin_of_safety": safety}
    assert client.put("/api/settings", json={"changes": changes}, headers=HEADER).status_code == 200
    detail = client.get("/api/companies/AAL").json()
    assert detail["designationEdges"] == [1 - 0.45, 0.6, 1.15, 1.35]
    assert _rows(client)["AAL"]["designation"] == detail["secondary"]["designation"] == "near"


def test_a_revalued_row_returns_to_the_engines_levels(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """AAL's secondary valuation fills its refused row; a revalue then values the row, its mature
    peers found. The secondary still fills Reviewed, expired early (spec 2026-11-23 held reviewed
    value, 5.9), with its own band, and Mechanical shows the engine's new value. AAPL's held
    review keeps its row the same way through a snapshot of other data."""
    assert _rows(client)["AAL"]["reviewed"] is not None
    inputs = replace(young_growth_inputs(), symbol="AAL")
    valued = value_company(inputs, universe_deciles(), policy, TODAY)
    assert valued.value is not None
    _snapshot(db_path, valued)
    aal = _rows(client)["AAL"]
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
    assert secondary is not None
    assert (aal["reviewed"], aal["mechanical"]) == (secondary.value_per_share, valued.value)
    assert (aal["freshness"], aal["expiredEarly"]) == ("expired", True)
    moat = _table_moat(db_path, "AAL")
    assert moat is not None and aal["fairValue"] == secondary.value_per_share
    assert _levels(aal) == _in_force(secondary.value_per_share, moat, valued.price, policy)
    _, value = _review(db_path, policy, results)
    assert _rows(client)["AAPL"]["fairValue"] == value
    cited = results["AAPL"]
    assert cited.value is not None
    _snapshot(db_path, replace(cited, value=cited.value + 1.0))  # a revalue
    aapl = _rows(client)["AAPL"]
    # the held review keeps the row: its value and band, with the engine's new value beside it
    assert (aapl["reviewed"], aapl["mechanical"]) == (value, cited.value + 1.0)
    assert aapl["fairLow"] == pytest.approx(value * policy.fair_band[0])


def test_a_review_that_changes_the_phase_sets_the_rows_phase(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-11-23 refresh experience, 4.4: where a review fills Reviewed, the row's phase is
    the review's result's, Mature Stable where the engine's is Mature Growth, and
    ``mechanicalPhase`` keeps the snapshot's, the classifier's. The route stays the mechanical
    row's (18.1). A row no review fills shows its snapshot's phase in both."""
    assert results["AAPL"].phase.phase == "Mature Growth"
    _review(db_path, policy, results, phase="Mature Stable")
    rows = _rows(client)
    row = rows["AAPL"]
    assert row["phase"] == PHASE_NUMBER["Mature Stable"]
    assert row["mechanicalPhase"] == PHASE_NUMBER["Mature Growth"]
    assert row["route"] == "mature-growth"
    assert rows["HGCO"]["phase"] == rows["HGCO"]["mechanicalPhase"] == PHASE_NUMBER["High Growth"]
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    assert shown_phase(snapshot, review) == "Mature Stable"
    assert shown_phase(snapshot, None) == "Mature Growth"
    fields = agent_fields(snapshot, review, None, None, {}, TODAY, policy, None)
    assert fields["phase"] == "Mature Stable"


def test_a_refused_review_leaves_the_snapshots_phase(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 4.4: a newer review that refused fills nothing, so the row's phase is the snapshot's,
    whatever phase the refusal's result carries."""
    override_id, _ = _review(db_path, policy, results, phase="Mature Stable")
    _refused_review(db_path, results, override_id, phase="Mature Stable")
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    assert review.value is None and review.result.phase.phase == "Mature Stable"
    row = _rows(client)["AAPL"]
    assert row["reviewed"] is None
    assert row["phase"] == row["mechanicalPhase"] == PHASE_NUMBER["Mature Growth"]
    assert shown_phase(snapshot, review) == "Mature Growth"
    assert agent_fields(snapshot, review, None, None, {}, TODAY, policy, None)["phase"] is None


def test_an_unclassified_row_takes_its_reviews_phase(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 4.4: a snapshot with no phase shows the phase of the review that fills its row, and
    its ``mechanicalPhase`` stays empty."""
    _snapshot(db_path, _phased(results["AAPL"], None))
    _review(db_path, policy, results, phase="Young Growth")
    row = _rows(client)["AAPL"]
    assert (row["phase"], row["mechanicalPhase"]) == (PHASE_NUMBER["Young Growth"], None)


def test_a_secondary_valuation_changes_no_phase(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """Spec 4.4: a secondary valuation has no phase and changes none. On AAL's refused row it
    fills Reviewed, and the row's phase stays the snapshot's, Young Growth."""
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
    assert secondary is not None
    row = _rows(client)["AAL"]
    assert row["reviewed"] == secondary.value_per_share
    assert row["phase"] == row["mechanicalPhase"] == PHASE_NUMBER["Young Growth"]
    fields = agent_fields(_newest(db_path, "AAL"), None, secondary, None, {}, TODAY, policy, None)
    assert fields["reviewed"] == secondary.value_per_share and fields["phase"] is None
    assert NO_AGENT_FIELDS["phase"] is None


# The row's fields that a review, a secondary valuation or a report fills or sets: the agents'
# fields, and the band, levels, word, edges, flags, phase and window the filling record sets.
FILLED = (
    *LEVELS,
    "reviewed",
    "overrides",
    "agentStance",
    "covered",
    "edges",
    "flags",
    "flagCount",
    "phase",
    "freshness",
    "validUntil",
    "expiredEarly",
    "marked",
)


def _turned_listed_only(db_path: Path, policy: Policy, inputs: CompanyInputs) -> SnapshotRow:
    """The company of ``inputs`` turned listed only, as a full refresh leaves it (spec 2026-12-30
    listed-only companies, 5.2 and 5.5): its universe rows name no method and its newest
    snapshot is the engine's refusal "no method for this industry". That snapshot."""
    refused = value_company(replace(inputs, valued_by=None), None, policy, TODAY)
    assert refused.refusal == NO_METHOD
    _snapshot(db_path, refused)
    list_only(db_path, inputs.symbol)
    return _newest(db_path, inputs.symbol)


def _mechanical_again(db_path: Path, *symbols: str) -> None:
    """Every universe row of ``symbols`` names the mechanical method again, as a full refresh
    writes them once the vendor moves the company back to an industry the method values (spec
    2026-12-30 listed-only companies, 5.7)."""
    marks = ", ".join("?" for _ in symbols)
    with closing(connect(db_path)) as conn, transaction(conn):
        conn.execute(
            f"UPDATE companies SET valued_by = 'mechanical' WHERE symbol IN ({marks})", symbols
        )


def _records(db_path: Path, policy: Policy, results: dict[str, ValuationResult]) -> float:
    """AAPL's review with an override inside (``_review``) and its published report, a hold;
    AAPL's reviewed value. AAL, which the route refused, holds the fixture's secondary
    valuation on its snapshot (``secondaries``)."""
    _, value = _review(db_path, policy, results)
    _report(db_path, "AAPL", "hold")
    return value


def _both_listed_only(db_path: Path, policy: Policy) -> dict[str, SnapshotRow]:
    """AAPL and AAL turned listed only (``_turned_listed_only``); their refusals, by symbol."""
    aapl = replace(mature_growth_inputs(), symbol="AAPL")
    aal = replace(young_growth_inputs(), symbol="AAL", peers=())
    return {
        "AAPL": _turned_listed_only(db_path, policy, aapl),
        "AAL": _turned_listed_only(db_path, policy, aal),
    }


def test_a_listed_only_row_reads_no_figure_of_a_review_and_its_records_stay(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """Spec 2026-12-30 listed-only companies, 5.7 and 5.8: a company keeps what it holds when it
    turns listed only, unread. AAPL's row shows its held review and its report's stance, and
    AAL's the secondary valuation standing in; once both are listed only, each row reads none of
    them, in the form of a row with no agent's record: no reviewed value, no override, no stance,
    no coverage mark, and the band, word, flags, phase and window of its own snapshot, the
    refusal. The records are not touched: made mechanical again, the rows read them again."""
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
    assert secondary is not None
    value = _records(db_path, policy, results)
    before = _rows(client)
    assert _agents(before["AAPL"])[:3] == (value, 1, "hold")
    assert before["AAL"]["reviewed"] == secondary.value_per_share
    refusals = _both_listed_only(db_path, policy)
    rows = _rows(client)
    for symbol, snapshot in refusals.items():
        row = rows[symbol]
        assert (row["listedOnly"], row["refusal"]) == (True, NO_METHOD), symbol
        assert _agents(row) == NO_AGENT, symbol
        plain = screen_row(
            snapshot,
            None,
            NOW.date(),
            policy.aging_fraction,
            [],
            NO_AGENT_FIELDS,
            mark_min=policy.warning_mark_min,
            policy=policy,
            moat=row["moat"],
        )
        assert {key: row[key] for key in FILLED} == {key: plain[key] for key in FILLED}, symbol
        assert row["validUntil"] == snapshot.valid_until.isoformat()
    _mechanical_again(db_path, "AAPL", "AAL")
    again = _rows(client)
    assert _agents(again["AAPL"])[:3] == (value, 1, "hold")
    assert again["AAL"]["reviewed"] == secondary.value_per_share
    assert (again["AAPL"]["listedOnly"], again["AAL"]["listedOnly"]) == (False, False)


def test_a_listed_only_detail_reads_no_review_no_secondary_and_no_report(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """Spec 2026-12-30 listed-only companies, 5.7 and 5.8: the detail of a company turned listed
    only says so in its ``company``, and reads none of the review it holds, its secondary
    valuation or its report: no review, no held state, no secondary, no report, no sentence on
    what the price needs, the refusal's phase, and no mark. Made mechanical again, the detail
    reads them again."""
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
    assert secondary is not None
    value = _records(db_path, policy, results)
    _both_listed_only(db_path, policy)
    for symbol in ("AAPL", "AAL"):
        detail = client.get(f"/api/companies/{symbol}").json()
        assert detail["company"]["listedOnly"] is True, symbol
        assert detail["result"]["refusal"] == NO_METHOD, symbol
        found = (detail["review"], detail["secondary"], detail["report"], detail["priceNeeds"])
        assert found == (None, None, None, None), symbol
        assert (detail["phase"], detail["marked"]) == (None, False), symbol
    _mechanical_again(db_path, "AAPL", "AAL")
    aapl = client.get("/api/companies/AAPL").json()
    assert (aapl["company"]["listedOnly"], aapl["review"]["value"]) == (False, value)
    assert aapl["report"]["stance"] == "hold" and aapl["review"]["held"] is not None
    aal = client.get("/api/companies/AAL").json()
    assert aal["secondary"]["valuePerShare"] == secondary.value_per_share


def test_a_listed_only_company_shows_no_moat_class_and_keeps_it(
    client: TestClient, db_path: Path, policy: Policy
) -> None:
    """Spec 2026-12-30 listed-only companies, 5.8: the moat class is part of a valuation, so a
    listed-only company shows none, as a company with no row of the moat table shows none. AAPL
    holds the file's class, Wide. Turned listed only, its row's ``moat`` is empty, and its detail's
    ``moat``, ``moatClass`` and the edges of its class (``designationEdges``) read as for a
    company with no row. A placeholder row shows none either. The row of the moat table is not
    touched: made mechanical again, AAPL reads its class, its row and its edges again."""
    with closing(connect(db_path)) as conn:
        held = moat_row(conn, "AAPL")
    assert held is not None and held.moat == "Wide"
    before = client.get("/api/companies/AAPL").json()
    assert before["moatClass"]["class"] == before["moat"] == "Wide"
    _turned_listed_only(db_path, policy, replace(mature_growth_inputs(), symbol="AAPL"))
    assert _rows(client)["AAPL"]["moat"] is None
    detail = client.get("/api/companies/AAPL").json()
    found = (detail["moat"], detail["moatClass"], detail["designationEdges"])
    assert found == (None, None, None)
    company = universe_row("NEWC", 1, "New Co", Decimal(3_000_000_000))
    assert placeholder_row(company, [], "Wide", True)["moat"] is None
    assert placeholder_row(company, [], "Wide")["moat"] == "Wide"
    with closing(connect(db_path)) as conn:
        assert moat_row(conn, "AAPL") == held
    _mechanical_again(db_path, "AAPL")
    assert _rows(client)["AAPL"]["moat"] == "Wide"
    again = client.get("/api/companies/AAPL").json()
    assert (again["moat"], again["moatClass"]) == ("Wide", before["moatClass"])
    assert again["designationEdges"] == list(policy.edges_for("Wide"))


def test_a_linked_ticker_reads_its_main_ticker_s_listed_only(
    client: TestClient, db_path: Path, policy: Policy
) -> None:
    """Spec 2026-12-30 listed-only companies, 5.2 and 5.8: a linked ticker's row and detail read
    whether the company is listed only from its main ticker's row. HGCO linked to AAPL shows the
    company's report; once a full refresh leaves AAPL listed only, AAPL's row naming no method and
    the newest snapshot of each ticker the refusal "no method for this industry", HGCO's own row
    still naming the mechanical method, HGCO reads listed only and shows no stance, no report and
    no moat class."""
    with closing(connect(db_path)) as conn:
        link(conn, "AAPL", ["HGCO"], "1001", 1)
    _report(db_path, "AAPL", "hold")
    assert _rows(client)["HGCO"]["agentStance"] == "hold"  # the company's, under each ticker
    _turned_listed_only(db_path, policy, replace(mature_growth_inputs(), symbol="AAPL"))
    _snapshot(db_path, replace(_newest(db_path, "AAPL").result, symbol="HGCO"))  # its copy
    hgco = _rows(client)["HGCO"]
    assert hgco["refusal"] == NO_METHOD
    assert (hgco["listedOnly"], hgco["agentStance"], hgco["covered"]) == (True, None, None)
    assert hgco["moat"] is None  # the company's class, Wide, stays on file
    detail = client.get("/api/companies/HGCO").json()
    assert (detail["company"]["listedOnly"], detail["report"]) == (True, None)
    assert (detail["moat"], detail["moatClass"]) == (None, None)
    assert detail["company"]["symbol"] == "HGCO"  # the ticker's own row, the company's answer


def _in_force(value: float, moat: Moat, price: float | None, policy: Policy) -> dict[str, Any]:
    """The band, levels, price ÷ value and word of ``value`` on ``moat`` at ``price`` under
    ``policy``, as ``standing_for`` gives them."""
    s = standing_for(value, moat, price, policy)
    figures = (value, s.levels.fair_low, s.levels.fair_high, s.levels.buy, s.levels.trim)
    return dict(zip(LEVELS, (*figures, s.price_to_value, s.designation), strict=True))


def _mechanical(snapshot: SnapshotRow, policy: Policy) -> dict[str, Any]:
    return _levels(
        screen_row(
            snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=policy, moat=None
        )
    )


def test_agent_fields_read_the_policy_and_the_price_they_are_given(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-11-23 thresholds, 5.3: ``agent_fields`` reads the record's levels and word on the
    policy its caller passes, the effective one, at the latest snapshot's price, on the record's
    own moat class; without a positive price the band and levels stand with no price ÷ value or
    word. ``screen_row`` writes them over the snapshot's and keeps the mechanical value, no
    ``levels`` key of its own; a row with no agent's record reads the snapshot's value the same
    way (``NO_AGENT_FIELDS``). The levels carry the edges the word is read on, the policy's for
    the record's class, which a price does not move (spec 2026-11-27 automatic refresh, 4.2)."""
    _, value = _review(db_path, policy, results)
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    moat = moat_of(review.result)
    assert moat is not None
    changed = apply_overlay(policy, {"trim_multiple": 1.2, "fair_band": [0.95, 1.05]})
    fields = agent_fields(snapshot, review, None, None, {}, TODAY, changed, None)
    edges = {"edges": list(changed.edges_for(moat))}
    assert fields["levels"] == _in_force(value, moat, 150.0, changed) | edges
    assert fields["levels"]["trimLevel"] == pytest.approx(value * 1.2)
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], fields, mark_min=3, policy=changed, moat=None
    )
    assert _levels(row) | {"edges": row["edges"]} == fields["levels"]
    assert row["mechanical"] == snapshot.value
    assert "levels" not in row
    for price in (None, 0.0):
        unpriced = agent_fields(
            replace(snapshot, price=price), review, None, None, {}, TODAY, changed, None
        )
        assert unpriced["levels"] == fields["levels"] | {"priceToValue": None, "designation": None}
    assert NO_AGENT_FIELDS["levels"] is None


def test_a_mechanical_row_reads_its_levels_on_the_policy_in_force(
    db_path: Path, policy: Policy
) -> None:
    """Spec 2026-11-23 thresholds, 5.3: a mechanical row's levels, price ÷ value and word come
    from its stored value, its moat class and the policy in force, not from the figures stored
    when it was valued: a changed trim multiple and band show with no revalue, and the value
    stays. Under the policy it was valued with, the figures are the stored ones. A row with no
    price has its levels and no word."""
    snapshot = _newest(db_path, "AAPL")
    value, moat = snapshot.value, moat_of(snapshot.result)
    assert value is not None and moat is not None
    assert _mechanical(snapshot, policy) == _engines(snapshot)
    changed = apply_overlay(policy, {"trim_multiple": 1.2, "fair_band": [0.95, 1.05]})
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=changed, moat=None
    )
    assert row["trimLevel"] == pytest.approx(value * 1.2)
    assert (row["fairLow"], row["fairHigh"]) == pytest.approx((value * 0.95, value * 1.05))
    assert row["fairValue"] == row["mechanical"] == value
    assert _levels(row) == _in_force(value, moat, snapshot.price, changed)
    unpriced = _mechanical(replace(snapshot, price=None), policy)
    assert unpriced == _engines(snapshot) | {"priceToValue": None, "designation": None}


def test_the_screen_and_the_log_carry_the_forward_pe_and_never_the_one_after_stock_pay(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Method 5.9 under 1.10: where a row's stock-pay adjustment is above zero its two forward
    P/Es differ. The Screen's Forward P/E column and the multiples log carry the first, the price
    over the analysts' EPS as they state it."""
    found = results["AAPL"]
    two = {**found.intermediates["multiples"], "pe_forward": 25.4, "pe_forward_after_sbc": 26.8}
    charged = replace(found, intermediates={**found.intermediates, "multiples": two})
    _snapshot(db_path, charged)
    snapshot = _newest(db_path, "AAPL")
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=policy, moat=None
    )
    assert row["peForward"] == 25.4
    with closing(connect(db_path)) as conn:
        log_snapshot(conn, charged, snapshot.id, 1, NOW)
        assert multiples_log_for(conn, "AAPL")[-1].pe_forward == 25.4


def _year_s_row(
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    high: float | None,
    low: float | None,
    price: float | None = 150.0,
) -> dict[str, Any]:
    """AAPL's row on a later snapshot at ``price`` whose 52-week high and low are ``high`` and
    ``low``."""
    found = results["AAPL"]
    facts = {**found.intermediates["price_facts"], "high_52w": high, "low_52w": low}
    _snapshot(db_path, replace(found, intermediates={**found.intermediates, "price_facts": facts}))
    snapshot = replace(_newest(db_path, "AAPL"), price=price)
    return screen_row(
        snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=policy, moat=None
    )


def test_a_row_says_how_far_its_price_is_from_its_52_week_high_and_low(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """The founder, 2026-12-04: a sort by the 52-week high orders dollar levels, which compares
    no two companies, so the row carries the price against each level, price ÷ level − 1, a
    fraction: $150 under a high of $200 is −25%, and over a low of $120, +25%. The two levels
    stay as they were."""
    row = _year_s_row(db_path, policy, results, 200.0, 120.0)
    assert row["fromHigh52w"] == pytest.approx(-0.25)
    assert row["fromLow52w"] == pytest.approx(0.25)
    assert (row["high52w"], row["low52w"]) == (200.0, 120.0)


def test_a_price_past_a_52_week_level_reads_on_its_other_side(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """The levels are the closes' of the valuation's day, so a later price can stand over the
    high or under the low: the figure crosses zero and is not held at it."""
    row = _year_s_row(db_path, policy, results, 120.0, 160.0)
    assert row["fromHigh52w"] == pytest.approx(0.25)
    assert row["fromLow52w"] == pytest.approx(-0.0625)


@pytest.mark.parametrize(
    ("high", "low", "price"), [(None, None, 150.0), (0.0, 0.0, 150.0), (200.0, 120.0, None)]
)
def test_a_row_with_no_level_or_no_price_has_no_distance(
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    high: float | None,
    low: float | None,
    price: float | None,
) -> None:
    """No close on file, so no level; a level of zero, which nothing divides by; or no price."""
    row = _year_s_row(db_path, policy, results, high, low, price)
    assert (row["fromHigh52w"], row["fromLow52w"]) == (None, None)


def test_a_row_valued_under_an_older_policy_reads_the_policy_in_force(
    db_path: Path, policy: Policy
) -> None:
    """Review Focus: a snapshot valued under policy v18, whose stored levels are v18's, shows
    v19's levels and word before any revalue."""
    snapshot = _newest(db_path, "AAPL")
    value, moat = snapshot.value, moat_of(snapshot.result)
    assert value is not None and moat is not None
    old = replace(
        snapshot,
        policy_version="fairband-policy-v18",
        buy_level=value * 0.75,
        fair_low=value * 0.85,
        fair_high=value * 1.15,
        trim_level=value * 1.5,
        designation="near",
    )
    assert _mechanical(old, policy) == _in_force(value, moat, snapshot.price, policy)
    assert _mechanical(old, policy)["trimLevel"] == pytest.approx(value * 1.35)


def test_a_reviewed_row_reads_well_below_from_its_own_buy_level(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-11-23 thresholds, 5.2: at 0.78 × the review's value a Wide row is under its buy
    level and reads Well below; a Narrow row reads Below."""
    _, value = _review(db_path, policy, results)
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    priced = replace(snapshot, price=0.78 * value)
    for moat, word in (("Wide", "well-below"), ("Narrow", "below")):
        result = replace(review.result, intermediates=review.result.intermediates | {"moat": moat})
        fields = agent_fields(
            priced, replace(review, result=result), None, None, {}, TODAY, policy, None
        )
        assert fields["levels"]["designation"] == word, moat
        assert fields["levels"]["buyLevel"] == pytest.approx(
            value * (1 - policy.margin_of_safety[moat])  # type: ignore[index]
        )


def test_a_record_with_no_class_in_its_result_reads_the_tables_or_its_stored_levels(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Review Focus: a result with no ``moat`` among its intermediates reads its levels on the
    moat table's class; with no class at all the reader gives the record's stored levels, and the
    word the price has against them, and does not raise."""
    _, value = _review(db_path, policy, results)
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    bare = {k: v for k, v in review.result.intermediates.items() if k != "moat"}
    unclassed = replace(review, result=replace(review.result, intermediates=bare))
    changed = apply_overlay(policy, {"trim_multiple": 1.2})
    on_table = agent_fields(snapshot, unclassed, None, None, {}, TODAY, changed, "Narrow")
    edges = {"edges": list(changed.edges_for("Narrow"))}
    assert on_table["levels"] == _in_force(value, "Narrow", 150.0, changed) | edges
    stored = agent_fields(snapshot, unclassed, None, None, {}, TODAY, changed, None)["levels"]
    assert (stored["buyLevel"], stored["fairLow"], stored["fairHigh"], stored["trimLevel"]) == (
        review.buy_level,
        review.fair_low,
        review.fair_high,
        review.trim_level,
    )
    assert stored["priceToValue"] == 150.0 / value
    assert review.fair_low is not None and review.fair_high is not None
    assert review.fair_low <= 150.0 <= review.fair_high and stored["designation"] == "near"


def _word_on_edges(row: dict[str, Any]) -> str:
    """The word the row's price has against its value on the row's own edges, by the engine's
    comparison: the word the page reads at a live price."""
    return designation_for(row["price"], row["fairValue"], tuple(row["edges"]))[1]


def test_a_row_carries_the_edges_its_word_was_read_on(db_path: Path, policy: Policy) -> None:
    """Spec 2026-11-27 automatic refresh, 4.2: a row carries the four edges its word was read on,
    so a price that moves is read against them, never against the levels in dollars. A
    mechanical row's are the policy's edges for its snapshot's class, on the policy in force."""
    snapshot = _newest(db_path, "AAPL")
    moat = moat_of(snapshot.result)
    assert moat is not None
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=policy, moat=None
    )
    assert row["edges"] == list(policy.edges_for(moat))
    assert _word_on_edges(row) == row["designation"] == "above"
    changed = apply_overlay(policy, {"fair_band": [0.95, 1.05]})
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=changed, moat=None
    )
    assert row["edges"] == [0.8, 0.95, 1.05, 1.35] == list(changed.edges_for(moat))
    assert _word_on_edges(row) == row["designation"]


def test_a_row_a_review_fills_carries_the_review_s_edges(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """A review that fills the row reads its word on its own class's edges: here Narrow, where
    the snapshot's class is Wide, so the row's edges are Narrow's."""
    _, value = _review(db_path, policy, results)
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    assert moat_of(snapshot.result) == "Wide"
    im = review.result.intermediates | {"moat": "Narrow"}
    narrow = replace(review, result=replace(review.result, intermediates=im))
    fields = agent_fields(snapshot, narrow, None, None, {}, TODAY, policy, None)
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], fields, mark_min=3, policy=policy, moat=None
    )
    assert row["edges"] == list(policy.edges_for("Narrow")) != list(policy.edges_for("Wide"))
    assert row["fairValue"] == value
    assert _word_on_edges(row) == row["designation"]


def test_a_row_a_secondary_valuation_fills_carries_its_table_class_s_edges(
    client: TestClient, policy: Policy, secondaries: dict[str, int]
) -> None:
    """On AAL's refused row the secondary valuation fills Reviewed and reads its word on the
    class of the company's row of the moat table, None: the row's edges are that class's."""
    aal = _rows(client)["AAL"]
    assert aal["reviewed"] is not None and aal["moat"] == "None"
    assert aal["edges"] == list(policy.edges_for("None"))
    assert _word_on_edges(aal) == aal["designation"] == "below"


def test_a_record_with_no_class_carries_its_stored_levels_over_its_value(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """A record no class is known for reads its word on its stored levels over its value
    (``stored_standing``): those four ratios are its edges."""
    _, value = _review(db_path, policy, results)
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    bare = {k: v for k, v in review.result.intermediates.items() if k != "moat"}
    unclassed = replace(review, result=replace(review.result, intermediates=bare))
    fields = agent_fields(snapshot, unclassed, None, None, {}, TODAY, policy, None)
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], fields, mark_min=3, policy=policy, moat=None
    )
    buy, low, high, trim = review.buy_level, review.fair_low, review.fair_high, review.trim_level
    assert buy is not None and low is not None and high is not None and trim is not None
    assert row["edges"] == [buy / value, low / value, high / value, trim / value]
    assert _word_on_edges(row) == row["designation"] == "near"


def test_a_row_with_no_word_and_a_placeholder_carry_no_edges(db_path: Path, policy: Policy) -> None:
    """A refused row with nothing to fill it has no value and so no word and no edges; a
    company not yet valued has no row of its own to read one on."""
    refused_row = screen_row(
        _newest(db_path, "AAL"),
        None,
        TODAY,
        0.6667,
        [],
        NO_AGENT_FIELDS,
        mark_min=3,
        policy=policy,
        moat="None",
    )
    assert refused_row["designation"] is None
    assert refused_row["edges"] is None
    company = universe_row("NEWC", 1, "New Co", Decimal(3_000_000_000))
    assert placeholder_row(company, [], None)["edges"] is None


def test_a_price_on_a_written_edge_reads_the_server_s_band(db_path: Path, policy: Policy) -> None:
    """203.2 ÷ 254 is one step of a double under 0.8, so a Wide row valued at $254.00 and priced
    at its buy level in dollars, $203.20, reads Well below: the word comes from the edges, not
    from the dollar levels, and the row's edges give it."""
    snapshot = _newest(db_path, "AAPL")
    assert moat_of(snapshot.result) == "Wide"
    on_edge = replace(snapshot, value=254.0, price=203.2)
    row = screen_row(
        on_edge, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=policy, moat=None
    )
    assert row["buyLevel"] == row["price"] == 203.2
    assert row["edges"][0] == 0.8
    assert row["designation"] == designation_for(203.2, 254.0, tuple(row["edges"]))[1]
    assert row["designation"] == "well-below"


# A valued row as the screen answers it, before a live price (spec 2026-11-27 automatic refresh,
# 4.2): $48 on its $60 value at 0.8, Below on its Wide edges, and the day a live quote is read on.
ROW = {
    "ticker": "ACME",
    "price": 48.0,
    "priceDate": "2026-11-24",
    "dayChange": 0.5,
    "fairValue": 60.0,
    "priceToValue": 0.8,
    "designation": "below",
    "edges": [0.8, 0.9, 1.1, 1.35],
    "peReported": 24.0,
    "peForward": 12.0,
    "high52w": 50.0,
    "low52w": 40.0,
    "fromHigh52w": -0.04,
    "fromLow52w": 0.2,
    "marketCap": 9e9,
}
DAY = date(2026, 11, 25)
# The figures a live price moves.
LIVE_KEYS = (
    "price",
    "priceDate",
    "dayChange",
    "priceToValue",
    "designation",
    "peReported",
    "peForward",
    "fromHigh52w",
    "fromLow52w",
)


def test_a_live_price_moves_seven_figures_and_the_date() -> None:
    """At $45, $3 down on the day: the price, the day's change over the previous close of $48,
    price ÷ value and its word on the row's edges, the two P/Es by 45 ÷ 48, and the price against
    its 52-week high of $50 and low of $40 (the founder, 2026-12-04); the price's date becomes
    the session's day, and every other figure stays the record's, the two levels among them."""
    row = live_row(dict(ROW), Quote(45.0, -3.0), date(2026, 11, 25))
    assert row["price"] == 45.0 and row["priceDate"] == "2026-11-25"
    assert row["dayChange"] == pytest.approx(-6.25)
    assert row["priceToValue"] == pytest.approx(0.75) and row["designation"] == "well-below"
    assert row["peReported"] == pytest.approx(22.5) and row["peForward"] == pytest.approx(11.25)
    assert row["fromHigh52w"] == pytest.approx(-0.1)
    assert row["fromLow52w"] == pytest.approx(0.125)
    assert row["marketCap"] == 9e9
    assert {k: v for k, v in row.items() if k not in LIVE_KEYS} == {
        k: v for k, v in ROW.items() if k not in LIVE_KEYS
    }


def test_a_refused_row_takes_the_price_and_keeps_its_nothing() -> None:
    row = live_row(
        {
            **ROW,
            "fairValue": None,
            "priceToValue": None,
            "designation": None,
            "edges": None,
            "peReported": None,
            "peForward": None,
        },
        Quote(45.0, -3.0),
        DAY,
    )
    assert row["price"] == 45.0
    assert (row["priceToValue"], row["designation"], row["peReported"]) == (None, None, None)
    assert row["peForward"] is None


def test_a_live_price_over_the_52_week_high_reads_above_it() -> None:
    """The high is the record's, the highest close up to its day, so a live price can pass it:
    $55 on a high of $50 is +10%, a new high, and is not held at zero."""
    row = live_row(dict(ROW), Quote(55.0, 7.0), DAY)
    assert row["fromHigh52w"] == pytest.approx(0.1)
    assert row["fromLow52w"] == pytest.approx(0.375)


def test_a_row_with_no_52_week_level_keeps_its_nothing_at_a_live_price() -> None:
    """A row with no close on file has no level to read a price against."""
    bare = {**ROW, "high52w": None, "low52w": None, "fromHigh52w": None, "fromLow52w": None}
    row = live_row(bare, Quote(45.0, -3.0), DAY)
    assert row["price"] == 45.0
    assert (row["fromHigh52w"], row["fromLow52w"]) == (None, None)


def test_a_change_equal_to_the_price_gives_no_day_s_change() -> None:
    """A previous close of zero: no day's change, and nothing divides by zero (Review Focus 2)."""
    assert live_row(dict(ROW), Quote(45.0, 45.0), DAY)["dayChange"] is None


def test_a_row_with_no_price_stays_as_it_is() -> None:
    """A row with no price has no price to move its figures from, and a placeholder has none."""
    assert live_row({**ROW, "price": None}, Quote(45.0, -3.0), DAY)["price"] is None
    unpriced = {**ROW, "price": None}
    assert live_row(unpriced, Quote(45.0, -3.0), DAY) == unpriced
    company = universe_row("NEWC", 1, "New Co", Decimal(3_000_000_000))
    placeholder = placeholder_row(company, [], None)
    assert live_row(placeholder, Quote(45.0, -3.0), DAY) == placeholder


def test_a_row_s_day_change_is_its_stored_quote_s_at_the_row_s_price(
    db_path: Path, policy: Policy
) -> None:
    """Spec 4.6 point 4: with no live price the row's day's change is the one the company's
    newest stored quote carries, where that quote's price is the row's, as the company page's
    head reads it; else none, and none where the quote has no previous close above zero."""
    snapshot = _newest(db_path, "AAPL")
    assert snapshot.price == 150.0

    def day(quote: Quote | None) -> Any:
        return screen_row(
            snapshot,
            None,
            TODAY,
            0.6667,
            [],
            NO_AGENT_FIELDS,
            mark_min=3,
            policy=policy,
            moat=None,
            quote=quote,
        )["dayChange"]

    assert day(Quote(150.0, 1.5)) == pytest.approx(1.5 / 148.5 * 100)
    assert day(Quote(151.0, 1.5)) is None  # another price's change
    assert day(Quote(150.0, 150.0)) is None
    assert day(None) is None
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=policy, moat=None
    )
    assert row["dayChange"] is None


@pytest.mark.parametrize("price", [0.0, -1.0])
def test_a_quote_at_zero_or_less_leaves_the_row_as_it_is(price: float) -> None:
    """Review Focus 2: a quote with no price above zero keeps the record's price and figures."""
    assert live_row(dict(ROW), Quote(price, 0.5), DAY) == ROW


def test_a_live_row_reads_the_word_the_server_reads_at_that_price(
    db_path: Path, policy: Policy
) -> None:
    """The row at a live price reads the word the engine gives that price on the record: AAPL's
    snapshot at $150 reads Above, and at $100 its live row reads what its record would read at
    $100, Well below."""
    snapshot = _newest(db_path, "AAPL")
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=policy, moat=None
    )
    at_100 = screen_row(
        replace(snapshot, price=100.0),
        None,
        TODAY,
        0.6667,
        [],
        NO_AGENT_FIELDS,
        mark_min=3,
        policy=policy,
        moat=None,
    )
    live = live_row(row, Quote(100.0, -2.0), DAY)
    assert (row["designation"], live["designation"]) == ("above", "well-below")
    assert (live["priceToValue"], live["designation"]) == (
        at_100["priceToValue"],
        at_100["designation"],
    )


def test_a_row_in_another_currency_reads_its_levels_on_the_dollar_value(
    db_path: Path, policy: Policy
) -> None:
    """Review Focus: a company in another currency has its levels in force on the value in US
    dollars, the snapshot's own value, not on the route's value in the currency."""
    _snapshot(db_path, value_company(fx_inputs(), universe_deciles(), policy, TODAY))
    snapshot = _newest(db_path, "FXCO")
    value, moat = snapshot.value, moat_of(snapshot.result)
    assert value is not None and moat is not None
    assert snapshot.result.intermediates["value_in_currency"] != value
    row = _mechanical(snapshot, policy)
    assert row["buyLevel"] == pytest.approx(value * (1 - policy.margin_of_safety[moat]))
    assert row == _in_force(value, moat, snapshot.price, policy)


def test_a_counting_review_sets_the_rows_flags(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-11-13 8a: where a review fills the row, the row's flag words and its count of
    quality warnings are the review's; a row with no agent's record keeps the snapshot's."""
    _review(db_path, policy, results)
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    assert flag_count(snapshot.result.flags) == 1
    settled = replace(review, result=replace(review.result, flags=()))
    fields = agent_fields(snapshot, settled, None, None, {}, TODAY, policy, None)
    assert fields["flags"] == ()
    row = screen_row(
        snapshot, None, TODAY, 0.6667, [], fields, mark_min=3, policy=policy, moat=None
    )
    assert (row["flags"], row["flagCount"]) == ([], 0)
    kept = screen_row(
        snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=policy, moat=None
    )
    assert kept["flags"] == [f.word for f in snapshot.result.flags] and kept["flagCount"] == 1
    assert NO_AGENT_FIELDS["flags"] is None


def test_the_screen_reads_a_counting_reviews_flags(
    client: TestClient, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """Spec 2026-11-13 8a, through the screen: AAPL's row holds its stored review's flag words and
    count. AAL's refused row, which a review values, holds the review's seven flags and two
    warnings in place of its snapshot's three notes and none, so the sort by warnings moves it
    from first to between AAPL's one and HGCO's three."""
    assert _tickers(client, "?sort=flagCount") == ["AAL", "AAPL", "HGCO"]
    _review(db_path, policy, results)
    _aal_review(db_path, policy, results, 0.2)
    rows = _rows(client)
    for symbol in ("AAPL", "AAL"):
        flags = _current_review(db_path, symbol).result.flags
        assert (rows[symbol]["flags"], rows[symbol]["flagCount"]) == (
            [f.word for f in flags],
            flag_count(flags),
        ), symbol
    assert (len(results["AAL"].flags), flag_count(results["AAL"].flags)) == (3, 0)
    assert (len(rows["AAL"]["flags"]), rows["AAL"]["flagCount"]) == (7, 2)
    assert _tickers(client, "?sort=flagCount") == ["AAPL", "AAL", "HGCO"]


def test_a_refused_review_leaves_the_engines_flags(
    client: TestClient,
    db_path: Path,
    policy: Policy,
    results: dict[str, ValuationResult],
    secondaries: dict[str, int],
) -> None:
    """Spec 2026-11-13 8a: a newer review that refused on a valued row fills nothing, so the
    row's flags and count are the snapshot's, whatever flags the refusal carries; the secondary
    made before plan 3 on that snapshot fills nothing either."""
    override_id, _ = _review(db_path, policy, results)
    _refused_review(db_path, results, override_id)
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    assert review.value is None
    bare = replace(review, result=replace(review.result, flags=()))
    fields = agent_fields(snapshot, bare, None, None, {}, TODAY, policy, None)
    assert fields["flags"] is None
    engines = ([f.word for f in snapshot.result.flags], flag_count(snapshot.result.flags))
    assert engines[1] == 1
    for row in (
        screen_row(snapshot, None, TODAY, 0.6667, [], fields, mark_min=3, policy=policy, moat=None),
        _rows(client)["AAPL"],
    ):
        assert (row["flags"], row["flagCount"]) == engines


def test_a_refused_rows_secondary_leaves_the_engines_flags(
    client: TestClient, db_path: Path, policy: Policy, secondaries: dict[str, int]
) -> None:
    """Spec 2026-11-13 8a: on AAL's refused row the secondary valuation fills Reviewed and has no
    flags, so the row's flags and count stay the snapshot's: three notes and no warning."""
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
    assert secondary is not None
    snapshot = _newest(db_path, "AAL")
    fields = agent_fields(snapshot, None, secondary, None, {}, TODAY, policy, None)
    assert (fields["reviewed"], fields["flags"]) == (secondary.value_per_share, None)
    engines = ([f.word for f in snapshot.result.flags], flag_count(snapshot.result.flags))
    assert (len(engines[0]), engines[1]) == (3, 0)
    for row in (
        screen_row(snapshot, None, TODAY, 0.6667, [], fields, mark_min=3, policy=policy, moat=None),
        _rows(client)["AAL"],
    ):
        assert (row["flags"], row["flagCount"]) == engines


def test_the_row_reads_the_snapshots_flags_not_the_reviews(
    db_path: Path, policy: Policy, results: dict[str, ValuationResult], secondaries: dict[str, int]
) -> None:
    """Spec 2026-11-19 7.5: ``warnings`` are the plain words of the snapshot's quality warnings,
    whatever flags a counting review holds, where ``flags`` and ``flagCount`` read the review's;
    ``marked`` holds on a mechanical value with ``mark_min`` warnings or more and no reviewed
    value. A review that fills the row takes the mark away, a refused review fills nothing and
    leaves it, two warnings under three have none, and a refused row has none whatever its
    warnings, a secondary standing in or not."""
    _review(db_path, policy, results)
    snapshot, review = _newest(db_path, "AAPL"), _current_review(db_path, "AAPL")
    assert [f.code for f in snapshot.result.flags] == ["value-spread"]
    three = (
        Flag("heavy-capex", "Heavy capex", ""),
        Flag("fcf-sign", "Free cash flow disagrees", ""),  # a note
        Flag("negative-fcf", "Negative free cash flow", ""),
        Flag("equity-raise", "Equity raise", ""),
    )
    words = ["heavy capital spending", "negative free cash flow", "new shares issued"]

    def row(found: SnapshotRow, fields: Mapping[str, Any], mark_min: int = 3) -> dict[str, Any]:
        return screen_row(
            found, None, TODAY, 0.6667, [], fields, mark_min=mark_min, policy=policy, moat=None
        )

    def mark(found: SnapshotRow, fields: Mapping[str, Any], mark_min: int = 3) -> tuple[Any, Any]:
        """The row's ``warnings`` and ``marked``."""
        drawn = row(found, fields, mark_min)
        return drawn["warnings"], drawn["marked"]

    # a counting review with three warnings: the row's flags are its, the warnings the snapshot's
    warned_review = replace(review, result=replace(review.result, flags=three))
    fields = agent_fields(snapshot, warned_review, None, None, {}, TODAY, policy, None)
    drawn = row(snapshot, fields)
    assert (drawn["flags"], drawn["flagCount"]) == ([f.word for f in three], 3)
    assert mark(snapshot, fields) == (["value sensitive to its inputs"], False)

    # the snapshot with three warnings: marked alone, unmarked under a review that fills the row,
    # still marked under a review that refused, which fills nothing
    warned = replace(snapshot, result=replace(snapshot.result, flags=three))
    assert mark(warned, NO_AGENT_FIELDS) == (words, True)
    settled = replace(review, result=replace(review.result, flags=()))
    filled = agent_fields(warned, settled, None, None, {}, TODAY, policy, None)
    assert row(warned, filled)["flags"] == [] and mark(warned, filled) == (words, False)
    refused = agent_fields(
        warned, replace(settled, value=None), None, None, {}, TODAY, policy, None
    )
    assert refused["reviewed"] is None and mark(warned, refused) == (words, True)
    # the cut-off is the caller's, and two warnings are under three
    assert mark(warned, NO_AGENT_FIELDS, mark_min=4) == (words, False)
    two = replace(snapshot, result=replace(snapshot.result, flags=three[:3]))
    assert mark(two, NO_AGENT_FIELDS) == (words[:2], False)

    # a refused row: its warnings read, and no mark, a secondary standing in or not
    aal = _newest(db_path, "AAL")
    refused_row = replace(aal, result=replace(aal.result, flags=three))
    assert refused_row.value is None
    with closing(connect(db_path)) as conn:
        secondary = secondary_row(conn, secondaries["AAL"])
    stood_in = agent_fields(refused_row, None, secondary, None, {}, TODAY, policy, None)
    assert stood_in["reviewed"] is not None
    for standing_in in (NO_AGENT_FIELDS, stood_in):
        assert mark(refused_row, standing_in) == (words, False)


def test_a_secondary_at_or_below_zero_fills_no_reviewed_value(
    client: TestClient, db_path: Path, policy: Policy
) -> None:
    """The record stays on file; the cell shows an em dash and "Has a review", which keeps
    a row whose ``reviewed`` is set, does not keep it."""
    loss = _secondary(db_path, policy, "AAL", _latest(db_path, "AAL"), (-5e9,) * 3)
    with closing(connect(db_path)) as conn:
        found = secondary_row(conn, loss)
    assert found is not None and found.value_per_share < 0
    assert _agents(_rows(client)["AAL"]) == NO_AGENT


def test_the_rows_read_the_agents_records_in_a_fixed_number_of_queries(
    tmp_path: Path, db_path: Path, policy: Policy, results: dict[str, ValuationResult]
) -> None:
    """The reviews, the secondary valuations, the reports and the snapshots they rest on are read
    in one query each for all the rows: covering three companies on older snapshots costs the
    screen what covering one does. The secondary stands in on AAL's refused row alone. A first
    read keeps the newest stored quotes, which no read between two refreshes reads again
    (``tests/web/test_app.py``), so the two reads counted are alike."""
    first = {symbol: _latest(db_path, symbol) for symbol in results}
    for result in results.values():
        _snapshot(db_path, replace(result, price=140.0))  # a price refresh: each record is older
    statements: list[str] = []

    def traced() -> sqlite3.Connection:
        conn = connect(db_path)
        conn.set_trace_callback(statements.append)
        return conn

    app = create_app(_settings(tmp_path, db_path), policy, traced, clock=lambda: NOW)
    client = TestClient(app, base_url=HOST)

    def cover(symbol: str) -> None:
        _secondary(db_path, policy, symbol, first[symbol], tuple(x * 1e8 for x in (100.0,) * 5))
        _report(db_path, symbol, "hold", snapshot_id=first[symbol])

    def read() -> tuple[int, dict[str, dict[str, Any]]]:
        """The screen's rows and the number of statements reading them took."""
        statements.clear()
        found = _rows(client)
        return len(statements), found

    read()
    cover("AAL")
    one, rows = read()
    assert rows["AAL"]["reviewed"] is not None and rows["AAL"]["covered"] is not None
    cover("AAPL")
    cover("HGCO")
    three, rows = read()
    for symbol in results:
        assert rows[symbol]["covered"] is not None, symbol
    assert [s for s in results if rows[s]["reviewed"] is not None] == ["AAL"]
    assert three == one
    cited = [s for s in statements if "WHERE s.id IN (SELECT value FROM json_each" in s]
    one_read = (  # the three older snapshots in one read, each with its company id
        "SELECT s.*, t.company_id AS company_id FROM snapshots s"
        " LEFT JOIN tickers t ON t.symbol = s.symbol"
        f" WHERE s.id IN (SELECT value FROM json_each('{sorted(first.values())}'))"
    )
    assert cited == [one_read]
    client.close()


def test_covered_expires_with_the_window(
    client_with_clock: Callable[[datetime], TestClient],
    db_path: Path,
    results: dict[str, ValuationResult],
) -> None:
    """The mark fades when the window of the snapshot the report rests on ends, whatever the
    company's later snapshots say."""
    _report(db_path, "AAPL", "buy")
    assert results["AAPL"].valid_until == date(2027, 1, 28)
    last_day = client_with_clock(datetime(2027, 1, 28, 23, 59, tzinfo=UTC))
    after = client_with_clock(datetime(2027, 1, 29, 0, 0, tzinfo=UTC))
    assert _rows(last_day)["AAPL"]["covered"]["expired"] is False
    assert _rows(after)["AAPL"]["covered"]["expired"] is True
    later = date(2027, 4, 28)
    _snapshot(db_path, replace(results["AAPL"], data_date=date(2027, 1, 27), valid_until=later))
    assert _rows(after)["AAPL"]["covered"]["expired"] is True
    assert _rows(after)["AAPL"]["agentStance"] == "buy"


def test_sort_by_stance_orders_the_words(client: TestClient, db_path: Path, policy: Policy) -> None:
    """The policy's words in its order, buy first; a row without a report last either way."""
    assert policy.stance_words == ("buy", "hold", "trim", "avoid")
    rows = [
        {"ticker": ticker, "agentStance": stance}
        for ticker, stance in (
            ("A", "avoid"),
            ("B", None),
            ("C", "trim"),
            ("D", "buy"),
            ("E", "hold"),
        )
    ]
    ascending = sort_rows(rows, "agentStance", False, policy.stance_words)
    assert [r["ticker"] for r in ascending] == ["D", "E", "C", "A", "B"]
    descending = sort_rows(rows, "agentStance", True, policy.stance_words)
    assert [r["ticker"] for r in descending] == ["A", "C", "E", "D", "B"]
    _report(db_path, "AAPL", "trim")
    _report(db_path, "HGCO", "buy")
    assert _tickers(client, "?sort=agentStance") == ["HGCO", "AAPL", "AAL"]
    assert _tickers(client, "?sort=agentStance&dir=desc") == ["AAPL", "HGCO", "AAL"]
