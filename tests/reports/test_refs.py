"""The references a report cites (spec 2026-11-06 Tier 2, 13.2), each form resolved on the
``snapshots`` fixture of ``conftest.py``: AAPL (the Mature Growth golden renamed, a price of $150)
with ACME's synthetic statements, consensus, closes and ACME as its mature peer; AAL, refused."""

import json
import logging
import sqlite3
from dataclasses import replace
from datetime import UTC, date, datetime
from typing import Any

import pytest
from refresh.synthetic import NOW, bodies
from support.engine_companies import (
    decline_inputs,
    fx_inputs,
    judged_moat,
    mature_growth_inputs,
    on_quarter_sheet,
    universe_deciles,
    with_minority,
)
from support.payloads import store_payloads
from support.pe_history import closes_payload, store_pe_history, unit_quarters
from support.web import TODAY

from fairband.engine.overrides import Override
from fairband.engine.review import review_company
from fairband.engine.route import reprice, value_company
from fairband.engine.secondary import Drivers, Part, secondary_value
from fairband.engine.sensitivity import SensitivityGrid
from fairband.policy import Policy
from fairband.policy.moat import MoatEntry, MoatTable
from fairband.policy.settings import apply_overlay
from fairband.policy.tax import load_tax_table
from fairband.refresh.inputs import build_inputs
from fairband.refresh.inputs_statements import statements_for, stored_quarters
from fairband.reports.check import WRONG_UNIT, check_sections
from fairband.reports.filing_report import row_ref, served
from fairband.reports.refs import (
    KILL_FORM,
    NUMBER_FORM,
    NUMBERS,
    Resolved,
    Resolver,
    fixed_number,
    resolve,
    rests_on,
    same_snapshot,
    same_snapshot_rows,
    snapshots_of,
    unit_of,
)
from fairband.reports.tables import financial_tables, quarters_table
from fairband.store.currency import reporting_currency
from fairband.store.guidance import insert_guidance
from fairband.store.ledger import Writer
from fairband.store.moat import load_moat_file
from fairband.store.multiples import log_multiples
from fairband.store.research import add_finding, add_kill_criterion, set_kill_criterion
from fairband.store.reviews import insert_review, review_row
from fairband.store.secondary import insert_derivation, insert_secondary, secondary_row
from fairband.store.sensitivities import insert_sensitivity
from fairband.store.snapshots import SnapshotRow, insert_snapshot, snapshot_row
from fairband.store.tickers import main_ticker, place
from fairband.store.vendor import record_response

M = 1_000_000
AGENT = Writer("agent", "claude-opus-5-5", "claude-code/2.1")


def _resolve(conn: sqlite3.Connection, ref: str, policy: Policy) -> Resolved | None:
    return resolve(conn, "AAPL", ref, policy)


def test_snapshot_refs(conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]) -> None:
    sid = snapshots["AAPL"]
    stored = snapshot_row(conn, sid)
    assert stored is not None
    result, levels = stored.result, stored.result.levels
    assert result.value is not None and levels is not None
    s = f"snapshot:{sid}"
    expected = {
        f"{s}/value": (result.value, "per-share"),
        f"{s}/price": (150.0, "per-share"),
        f"{s}/price_to_value": (result.price_to_value, "multiple"),
        f"{s}/levels/buy": (levels.buy, "per-share"),
        f"{s}/levels/trim": (levels.trim, "per-share"),
        f"{s}/inputs/price": (150.0, "per-share"),
        f"{s}/inputs/revenue_ttm": (22_800 * M, "currency"),
        f"{s}/inputs/eps_ttm": (5.3, "per-share"),
        f"{s}/inputs/aggregate_roic": (result.intermediates["roic"]["aggregate"], "percent"),
        f"{s}/inputs/shares_diluted": (1_000 * M, "count"),
        f"{s}/inputs/moat_class": ("Wide", None),  # a word input: the word leading its note
        f"{s}/inputs/runway_years": (20.0, "years"),
        f"{s}/intermediates/belief/rate": (0.063, None),
        f"{s}/intermediates/growth_rates/0": (result.intermediates["growth_rates"][0], None),
        f"{s}/phase/phase": ("Mature Growth", None),
        f"{s}/phase/growth_3y": (result.phase.growth_3y, "percent"),
        f"{s}/phase/years_used": (11.0, "count"),
    }
    prices = {f"{s}/price", f"{s}/inputs/price"}  # a share price, written to cents
    for ref, (value, unit) in expected.items():
        resolved = Resolved(value, unit, None, sid, price=ref in prices)
        assert _resolve(conn, ref, policy) == resolved, ref
    assert _resolve(conn, f"{s}/inputs/dividends_ttm", policy) == Resolved(
        -1_000 * M, "currency", None, sid, outflow=True
    )
    for ref in (
        f"snapshot:{snapshots['AAL']}/value",  # another company's
        "snapshot:999/value",
        f"{s}/levels/nope",
        f"{s}/inputs/no_such_input",
        f"{s}/inputs/moat_score",  # no route cites GuruFocus's score since method 1.8
        f"{s}/intermediates/roic",  # a table, not a figure
        f"{s}/intermediates/no/such/path",
        f"{s}/phase/checks",
        f"{s}/value/extra",
        "snapshot:x/value",
        f"{s}",
        "nosuchform:1/value",
        "no colon",
    ):
        assert _resolve(conn, ref, policy) is None, ref


def test_a_ref_on_an_owner_s_moat_reads_its_word(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-19 8.5: on the owner's row of the moat table the input ``moat_class`` is a
    JUDGMENT noted with the reason after the class, "Wide: <reason>"; a ref on it reads the word
    leading the note, as it reads the file's RULE entry, with no unit."""
    aapl = snapshot_row(conn, snapshots["AAPL"])
    assert aapl is not None
    reason = "the ecosystem holds its users"
    owner = judged_moat(
        replace(mature_growth_inputs(), symbol="AAPL"), "Wide", "owner", NOW, reason
    )
    valued = value_company(owner, universe_deciles(), policy, TODAY)
    [moat] = [x for x in valued.inputs if x.name == "moat_class"]
    assert (moat.tag, moat.note) == ("JUDGMENT", f"Wide: {reason}")
    sid = insert_snapshot(conn, valued, aapl.refresh_id, clock=lambda: NOW)
    found = _resolve(conn, f"snapshot:{sid}/inputs/moat_class", policy)
    assert found == Resolved("Wide", None, None, sid)


@pytest.mark.parametrize("record", ["99999999999999999999", "²"])
@pytest.mark.parametrize(
    "form",
    [
        "snapshot:{}/value",
        "review:{}/value",
        "secondary:{}/value",
        "sensitivity:{}/0/0",
        "finding:{}",
        "guidance:{}/midpoint",
        "derived:{}",
        "response:{}/0/content",
        "filing:{}/S/1/0",
    ],
)
def test_an_id_no_row_can_have_names_nothing(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int], form: str, record: str
) -> None:
    """A made-up id past SQLite's integers, or a digit that is not an ASCII one, names no record:
    the ref resolves to nothing, as an unknown id does, and nothing is raised, so a report that
    cites it is refused for an unresolved reference and the server does not fail."""
    ref = form.format(record)
    resolver = Resolver(conn, "AAPL", policy)
    assert resolver.resolve(ref) is None
    assert resolver.describe(ref) == ref
    assert rests_on(conn, ref) is None


def test_a_digit_that_is_not_ascii_is_no_index(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """``str.isdigit`` takes "²" for a digit and ``int`` does not: a bridge line or a list item
    numbered so is absent, on a record that exists."""
    review_id = _review_id(conn, policy, snapshots["AAPL"])
    assert _resolve(conn, f"review:{review_id}/bridge/1/delta", policy) is not None
    assert _resolve(conn, f"review:{review_id}/bridge/²/delta", policy) is None
    stored = record_response(
        conn, "fmp", "news", {"symbol": "AAPL"}, "AAPL", 200, '[{"shares": 5}]', None, NOW
    )
    assert _resolve(conn, f"response:{stored}/0/shares", policy) == Resolved(5.0, None, None, None)
    assert _resolve(conn, f"response:{stored}/²/shares", policy) is None


def test_a_refused_snapshot_resolves_to_no_value(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    aal = snapshots["AAL"]
    assert resolve(conn, "AAL", f"snapshot:{aal}/value", policy) == Resolved(
        None, "per-share", None, aal
    )


def _review_id(
    conn: sqlite3.Connection, policy: Policy, snapshot_id: int, symbol: str = "AAPL"
) -> int:
    """AAPL's review under a belief of 8%, stored on ``snapshot_id`` under ``symbol``."""
    inputs = replace(mature_growth_inputs(), symbol="AAPL")
    deciles = universe_deciles()
    mechanical = value_company(inputs, deciles, policy, TODAY)
    belief = Override(7, "growth.belief", 0.08, "agent", "claude-opus-5-5", NOW, "guidance raised")
    review = review_company(inputs, deciles, policy, TODAY, [belief], mechanical)
    return insert_review(conn, review, symbol, snapshot_id, None, clock=lambda: NOW)


def test_review_refs(conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]) -> None:
    review_id = _review_id(conn, policy, snapshots["AAPL"])
    mechanical = snapshot_row(conn, snapshots["AAPL"])
    assert mechanical is not None and mechanical.value is not None
    r = f"review:{review_id}"
    value = _resolve(conn, f"{r}/value", policy)
    assert value is not None and isinstance(value.value, float)
    assert (value.unit, value.period, value.snapshot_id) == ("per-share", None, snapshots["AAPL"])
    delta = _resolve(conn, f"{r}/bridge/1/delta", policy)
    assert delta is not None and delta.unit == "per-share"
    assert delta.value == pytest.approx(value.value - mechanical.value, abs=1e-9)
    old = _resolve(conn, f"{r}/bridge/1/old", policy)
    assert old == Resolved(0.063, "percent", None, snapshots["AAPL"])
    assert _resolve(conn, f"{r}/bridge/1/new", policy) == Resolved(
        0.08, "percent", None, snapshots["AAPL"]
    )
    buy = _resolve(conn, f"{r}/levels/buy", policy)
    assert buy is not None and buy.unit == "per-share" and buy.value != mechanical.buy_level
    # the review's intermediates, by their path as a snapshot's are: the overridden belief, and
    # the growth the price needs under the review (a belief override moves the value, not it)
    belief = _resolve(conn, f"{r}/intermediates/belief/rate", policy)
    assert belief == Resolved(0.08, None, None, snapshots["AAPL"])
    growth = _resolve(conn, f"{r}/intermediates/implied_growth", policy)
    assert growth is not None and isinstance(growth.value, float) and growth.unit is None
    assert growth.value == pytest.approx(mechanical.result.intermediates["implied_growth"])
    for ref in (
        f"{r}/bridge/0/delta",
        f"{r}/bridge/2/delta",
        f"{r}/bridge/1/tag",
        f"{r}/intermediates",
        f"{r}/intermediates/no_such",
        f"{r}/intermediates/belief",  # a table, not a figure
        "review:99/value",
    ):
        assert _resolve(conn, ref, policy) is None, ref


def test_a_level_ref_reads_the_policy_in_force(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-23 thresholds, 5.3: a cited level is the figure the page shows, the record's
    value on the policy in force and the record's own moat class, whatever policy the record was
    valued under: a snapshot's and a review's class is its result's, a secondary valuation's the
    company's row of the moat table, and with no row its stored level. The value and price ÷
    value stay the stored figures."""
    sid = snapshots["AAPL"]
    review_id, secondary_id = _review_id(conn, policy, sid), _secondary_id(conn, policy, sid)
    stored, review = snapshot_row(conn, sid), review_row(conn, review_id)
    secondary = secondary_row(conn, secondary_id)
    assert stored is not None and review is not None and secondary is not None
    assert stored.value is not None and review.value is not None
    changed = apply_overlay(policy, {"trim_multiple": 1.2})
    trim = f"secondary:{secondary_id}/levels/trim"
    held = _resolve(conn, trim, changed)
    assert held is not None and held.value == secondary.trim_level  # no class known: as stored
    entry = MoatEntry("AAPL", "Wide", date(2026, 11, 19), "rule")
    table = MoatTable("fairband-moat-v1", date(2026, 11, 21), "a test", "4.9a", {"AAPL": entry})
    load_moat_file(conn, table, NOW)
    for ref, value in (
        (f"snapshot:{sid}/levels/trim", stored.value),
        (f"review:{review_id}/levels/trim", review.value),
        (trim, secondary.value_per_share),
    ):
        for read_under, multiple in ((changed, 1.2), (policy, 1.35)):
            found = _resolve(conn, ref, read_under)
            assert found is not None and found.unit == "per-share", ref
            assert found.value == pytest.approx(value * multiple), ref
    safety = {"None": 0.40, "Narrow": 0.30, "Wide": 0.15}
    wide = apply_overlay(policy, {"margin_of_safety": safety})
    for ref, value in (
        (f"snapshot:{sid}/levels/buy", stored.value),
        (f"review:{review_id}/levels/buy", review.value),
        (f"secondary:{secondary_id}/levels/buy", secondary.value_per_share),
    ):
        found = _resolve(conn, ref, wide)
        assert found is not None and found.value == pytest.approx(value * 0.85), ref  # Wide rows
    kept = _resolve(conn, f"review:{review_id}/value", changed)
    ratio = _resolve(conn, f"snapshot:{sid}/price_to_value", changed)
    assert kept is not None and ratio is not None
    assert (kept.value, ratio.value) == (review.value, stored.price_to_value)


def test_a_company_in_another_currency_resolves_its_rate_and_names_it(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-10 7.2 and 7.4 on FXCO, the company in SEK at 8.0 a dollar, here an ADR with a
    ratio of 5: an input in SEK resolves to the read's unit as one in USD does (a total
    ``currency``, a figure a share ``per-share``), so a bridge line of an override in SEK does too;
    the rate is a figure with no unit, the ADR ratio a multiple, the differential a percent; and
    the references list names the rate, its date, the currency, the differential, the value in the
    currency and the ratio in words, the ratio as found between FMP's two share counts (spec
    2026-11-19 6.2), not the ordinary shares an ADS stands for."""
    aapl = snapshot_row(conn, snapshots["AAPL"])
    assert aapl is not None
    inputs = replace(fx_inputs(), is_adr=True, adr_ratio=5.0)
    mechanical = value_company(inputs, universe_deciles(), policy, TODAY)
    sid = insert_snapshot(conn, mechanical, aapl.refresh_id, clock=lambda: NOW)
    outside = Override(9, "value.outside", 40.0, "agent", "claude-opus-5-5", NOW, "a stake")
    review = review_company(inputs, universe_deciles(), policy, TODAY, [outside], mechanical)
    review_id = insert_review(conn, review, "FXCO", sid, None, clock=lambda: NOW)
    resolver = Resolver(conn, "FXCO", policy)
    s = f"snapshot:{sid}"
    for ref, value, unit in (
        (f"{s}/inputs/fx_rate", 8.0, None),
        (f"{s}/inputs/adr_ratio", 5.0, "multiple"),
        (f"{s}/inputs/inflation_differential", 0.02, "percent"),
        (f"{s}/inputs/market_cap", 40_000e6, "currency"),
        (f"{s}/inputs/eps_ttm", 42.4, "per-share"),
        (f"{s}/intermediates/fx_rate", 8.0, None),
        (f"review:{review_id}/bridge/1/new", 40.0, "per-share"),
    ):
        found = resolver.resolve(ref)
        assert found is not None, ref
        assert (found.value, found.unit) == (pytest.approx(value), unit), ref
    assert resolver.resolve(f"{s}/intermediates/currency") == Resolved("SEK", None, None, sid)
    priced = "priced 31 Oct 2026"
    for path, words in (
        ("intermediates/value_in_currency", "the value a share in the reporting currency"),
        (
            "intermediates/fx_rate",
            "the exchange rate, units of the reporting currency per US dollar",
        ),
        ("inputs/fx_rate", "the exchange rate, units of the reporting currency per US dollar"),
        ("intermediates/fx_date", "the exchange rate's date"),
        ("intermediates/currency", "the reporting currency"),
        (
            "intermediates/inflation_differential",
            "the inflation differential against the US dollar",
        ),
        ("inputs/inflation_differential", "the inflation differential against the US dollar"),
        ("inputs/adr_ratio", "the ratio between FMP's stored share count and the quote's"),
    ):
        assert resolver.describe(f"{s}/{path}") == f"snapshot {sid}, {words}, {priced}", path
    assert resolver.describe(f"review:{review_id}/intermediates/fx_rate") == (
        f"review {review_id}, the exchange rate, units of the reporting currency per US dollar"
    )


def test_the_ten_year_median_margins_resolve_and_read_in_words(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-13 11: the playbook's cycle formula cites the ten-year median net margin as
    `snapshot:<id>/intermediates/margin_history/net/median`. AAPL's series with net income at
    three quarters of each year's operating income: the operating median is 23.25% and the net
    median 17.4375%, each over 10 years. The references list names each in words. On the fixture's
    own snapshot, whose series has no net income, the net margin is absent and its ref resolves
    to nothing, raising nothing."""
    aapl = snapshot_row(conn, snapshots["AAPL"])
    assert aapl is not None
    base = replace(mature_growth_inputs(), symbol="AAPL")
    assert all(fy.operating_income is not None for fy in base.series)
    series = tuple(
        replace(fy, net_income=0.75 * (fy.operating_income or 0.0)) for fy in base.series
    )
    mechanical = value_company(replace(base, series=series), universe_deciles(), policy, TODAY)
    sid = insert_snapshot(conn, mechanical, aapl.refresh_id, clock=lambda: NOW)
    resolver = Resolver(conn, "AAPL", policy)
    s = f"snapshot:{sid}/intermediates/margin_history"
    priced = "priced 30 Oct 2026"
    for path, value, words in (
        ("net/median", 0.174375, "the ten-year median net margin"),
        ("operating/median", 0.2325, "the ten-year median operating margin"),
        ("net/years", 10.0, "the fiscal years behind the ten-year median net margin"),
        ("operating/years", 10.0, "the fiscal years behind the ten-year median operating margin"),
    ):
        found = resolver.resolve(f"{s}/{path}")
        assert found is not None, path
        assert (found.value, found.snapshot_id) == (pytest.approx(value), sid), path
        assert resolver.describe(f"{s}/{path}") == f"snapshot {sid}, {words}, {priced}", path
    bare = f"snapshot:{snapshots['AAPL']}/intermediates/margin_history"
    assert resolver.resolve(f"{bare}/operating/median") is not None
    assert resolver.resolve(f"{bare}/net/median") is None
    assert resolver.resolve(f"{bare}/net/years") is None
    assert resolver.resolve(bare) is None  # a record, not a figure


def test_the_newest_sheet_and_the_floor_s_lines_resolve_and_read_in_words(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-13 12.2: the Decline row reads its floor from the newest balance sheet, here
    the quarter of 30 Sep 2026 with current assets of $900 m and liabilities of $500 m, and
    records the sheet's period beside debt and cash. The references list names each in words."""
    aapl = snapshot_row(conn, snapshots["AAPL"])
    assert aapl is not None
    dc = on_quarter_sheet(replace(decline_inputs(), symbol="AAPL"), 900e6, 500e6)
    mechanical = value_company(dc, universe_deciles(), policy, TODAY)
    assert mechanical.route == "decline"
    sid = insert_snapshot(conn, mechanical, aapl.refresh_id, clock=lambda: NOW)
    resolver = Resolver(conn, "AAPL", policy)
    priced = "priced 30 Oct 2026"
    for path, value, words in (
        (
            "inputs/floor_current_assets",
            900e6,
            "the total current assets the liquidation floor reads",
        ),
        (
            "inputs/floor_total_liabilities",
            500e6,
            "the total liabilities the liquidation floor reads",
        ),
        (
            "intermediates/balance_sheet/label",
            "fiscal 2026 Q3",
            "the period of the newest balance sheet",
        ),
        (
            "intermediates/balance_sheet/period_end",
            "2026-09-30",
            "the period end of the newest balance sheet",
        ),
    ):
        ref = f"snapshot:{sid}/{path}"
        found = resolver.resolve(ref)
        assert found is not None and (found.value, found.snapshot_id) == (value, sid), path
        assert resolver.describe(ref) == f"snapshot {sid}, {words}, {priced}", path
    assert resolver.describe(f"snapshot:{sid}/intermediates/balance_sheet/quarterly") == (
        f"snapshot {sid}, whether the newest balance sheet is a quarter's, {priced}"
    )
    # the fiscal year's lines Z″ and F read keep their own words
    assert resolver.describe(f"snapshot:{sid}/inputs/total_liabilities") == (
        f"snapshot {sid}, the total liabilities, {priced}"
    )


def test_the_minority_interest_resolves_and_reads_in_words(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-13 13: a Decline row whose newest balance sheet holds a minority interest of
    $50 m cites the line as an input and carries the figure the route subtracts; the references
    list names each in words."""
    aapl = snapshot_row(conn, snapshots["AAPL"])
    assert aapl is not None
    dc = with_minority(replace(decline_inputs(), symbol="AAPL"), 50e6)
    mechanical = value_company(dc, universe_deciles(), policy, TODAY)
    assert mechanical.route == "decline"
    sid = insert_snapshot(conn, mechanical, aapl.refresh_id, clock=lambda: NOW)
    resolver = Resolver(conn, "AAPL", policy)
    for path, words in (
        ("inputs/minority_interest", "the minority interest on the newest balance sheet"),
        ("intermediates/minority_interest", "the minority interest the route subtracts"),
    ):
        ref = f"snapshot:{sid}/{path}"
        found = resolver.resolve(ref)
        assert found is not None and (found.value, found.snapshot_id) == (50e6, sid), path
        assert resolver.describe(ref) == f"snapshot {sid}, {words}, priced 30 Oct 2026", path


def test_the_anchor_s_source_resolves_and_reads_in_words(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-13 9a: the playbook has an agent read where year 1 came from at
    `snapshot:<id>/intermediates/anchor/source`. The Mature Growth golden with fiscal 2027's Q2
    on 3 analysts and the quarter that completes fiscal 2027 on file at 1.60: fiscal 2027's
    quarters sum to 6.10 against its annual 6.00 on 12 analysts, so year 1 is the periods' 5.90
    corrected by 3/4 of −0.10. The references list names the source, the periods' sum and each
    figure of the correction in words."""
    aapl = snapshot_row(conn, snapshots["AAPL"])
    assert aapl is not None
    base = replace(mature_growth_inputs(), symbol="AAPL")
    q = base.quarter_estimates
    fifth = replace(q[3], period_end=date(2027, 12, 31), fiscal_period="Q4", eps=1.60)
    thin = replace(base, quarter_estimates=(*q[:2], replace(q[2], analysts=3), *q[3:], fifth))
    mechanical = value_company(thin, universe_deciles(), policy, TODAY)
    sid = insert_snapshot(conn, mechanical, aapl.refresh_id, clock=lambda: NOW)
    resolver = Resolver(conn, "AAPL", policy)
    s = f"snapshot:{sid}/intermediates/anchor"
    last = "the last fiscal year the NTM window reaches"
    for path, value, words in (
        (
            "source",
            "annual",
            "whether the NTM EPS is the periods' sum or corrected by the annual consensus",
        ),
        ("periods_sum", pytest.approx(5.90), "the sum of the NTM window's EPS means"),
        ("annual/fiscal_year", 2027.0, last),
        ("annual/eps", 6.00, f"the annual EPS mean of {last}"),
        (
            "annual/analysts",
            12.0,
            "the EPS analysts of the annual consensus that corrects the NTM EPS",
        ),
        (
            "annual/year_sum",
            pytest.approx(6.10),
            f"the sum of the EPS means of the periods of {last}",
        ),
        (
            "annual/share",
            0.75,
            "the NTM window's share of the periods of the last fiscal year it reaches",
        ),
        (
            "annual/correction",
            pytest.approx(-0.075),
            "the correction of the NTM EPS by the annual consensus",
        ),
    ):
        found = resolver.resolve(f"{s}/{path}")
        assert found is not None and (found.value, found.snapshot_id) == (value, sid), path
        assert resolver.describe(f"{s}/{path}") == f"snapshot {sid}, {words}, priced 30 Oct 2026"
    assert resolver.resolve(f"{s}/annual") is None  # a record, not a figure


def _secondary_id(
    conn: sqlite3.Connection, policy: Policy, snapshot_id: int, symbol: str = "AAPL"
) -> int:
    """Spec 20.1's one-part path, debt 200, cash 100, 100 shares, under ``symbol``."""
    part = Part("the business", (100.0, 105.0, 110.25, 115.7625, 121.550625), 0.03, None)
    valuation = secondary_value(
        parts=[part], debt=200.0, cash=100.0, shares=100.0, price=150.0, moat="Wide", policy=policy
    )
    return insert_secondary(
        conn,
        symbol,
        snapshot_id,
        [part],
        valuation,
        "the services segment",
        [{"kind": "filing", "ref": "10-K", "note": None}],
        "agent",
        "agent",
        policy.version,
        policy.settings_hash,
        None,
        AGENT,
        NOW,
    )


def test_secondary_refs(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    sid = snapshots["AAPL"]
    s = f"secondary:{_secondary_id(conn, policy, sid)}"
    expected = {
        f"{s}/value": (16.8242, "per-share"),
        f"{s}/firm_value": (1782.4206, "currency"),
        f"{s}/equity": (1682.4206, "currency"),
        f"{s}/debt": (200.0, "currency"),
        f"{s}/shares": (100.0, "count"),
        f"{s}/parts/1/pv/1": (91.7431, "currency"),
        f"{s}/parts/1/pv/5": (78.9996, "currency"),
        f"{s}/parts/1/fcff/2": (105.0, "currency"),
        f"{s}/parts/1/terminal_pv": (1356.1592, "currency"),
        f"{s}/parts/1/terminal_growth": (0.03, "percent"),
    }
    for ref, (value, unit) in expected.items():
        found = _resolve(conn, ref, policy)
        assert found is not None, ref
        assert (found.value, found.unit, found.snapshot_id) == (
            pytest.approx(value, abs=1e-4),
            unit,
            sid,
        ), ref
    for ref in (f"{s}/parts/2/pv/1", f"{s}/parts/1/pv/6", f"{s}/parts/1/pv/0", f"{s}/nope"):
        assert _resolve(conn, ref, policy) is None, ref


def _drivers_secondary_id(conn: sqlite3.Connection, policy: Policy, snapshot_id: int) -> int:
    """Spec 20.4's drivers: a trailing revenue of 1,000, the terminal return 12%, debt 200, cash
    100, 50 shares."""
    drivers = Drivers(3, (0.10, 0.08, 0.05), (0.20, 0.20, 0.20), 0.25, 2.0, 0.02)
    valuation = secondary_value(
        drivers=drivers,
        revenue_0=1000.0,
        roic_t=0.12,
        debt=200.0,
        cash=100.0,
        shares=50.0,
        price=150.0,
        moat="Wide",
        policy=policy,
    )
    return insert_secondary(
        conn,
        "AAPL",
        snapshot_id,
        (),
        valuation,
        "the cycle turns",
        [{"kind": "filing", "ref": "10-K", "note": None}],
        "agent",
        "agent",
        policy.version,
        policy.settings_hash,
        None,
        AGENT,
        NOW,
        revenue_0=1000.0,
        roic_t=0.12,
    )


def test_the_secondary_projection_and_grid_refs_resolve(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    sid = snapshots["AAPL"]
    s = f"secondary:{_drivers_secondary_id(conn, policy, sid)}"
    expected = {
        f"{s}/value": (39.888938, "per-share"),
        f"{s}/years/1/revenue": (1100.0, "currency"),
        f"{s}/years/2/ebit": (237.6, "currency"),
        f"{s}/years/3/nopat": (187.11, "currency"),
        f"{s}/years/1/reinvestment": (50.0, "currency"),
        f"{s}/years/2/fcff": (134.2, "currency"),
        f"{s}/years/3/pv": (121.549402, "currency"),
        f"{s}/drivers/years": (3.0, "count"),
        f"{s}/drivers/tax_rate": (0.25, "percent"),
        f"{s}/drivers/terminal_growth": (0.02, "percent"),
        f"{s}/drivers/sales_to_capital": (2.0, "multiple"),
        f"{s}/drivers/revenue_growth/2": (0.08, "percent"),
        f"{s}/drivers/operating_margin/3": (0.20, "percent"),
        f"{s}/grid/2/2": (39.888938, "per-share"),  # the centre, the value
        f"{s}/grid/1/1": (44.220636, "per-share"),  # g 1%, r 8%
        f"{s}/terminal_fcff": (159.0435, "currency"),
        f"{s}/terminal": (2272.05, "currency"),
        f"{s}/terminal_pv": (1754.439476, "currency"),
    }
    for ref, (value, unit) in expected.items():
        found = _resolve(conn, ref, policy)
        assert found is not None, ref
        assert (found.value, found.unit, found.snapshot_id) == (
            pytest.approx(value, abs=1e-4),
            unit,
            sid,
        ), ref
    unresolved = (
        "years/9/fcff",  # a three-year record
        "years/0/fcff",
        "years/1/nope",
        "years/1",
        "drivers/revenue_growth",  # a list, not a figure
        "drivers/revenue_growth/4",
        "drivers/tax_rate/1",
        "drivers/nope",
        "grid/4/1",
        "grid/1/0",
        "grid/1",
        "parts/1/pv/1",
    )
    for path in unresolved:
        assert _resolve(conn, f"{s}/{path}", policy) is None, path
    on_parts = f"secondary:{_secondary_id(conn, policy, sid)}"
    for path in ("years/1/fcff", "drivers/years", "drivers/tax_rate", "terminal_fcff", "terminal"):
        assert _resolve(conn, f"{on_parts}/{path}", policy) is None, path
    centre = _resolve(conn, f"{on_parts}/grid/2/2", policy)  # a parts record carries a grid
    assert centre is not None and centre.value == pytest.approx(16.8242, abs=1e-4)
    cites = [
        {"cite": "$0.25", "ref": f"{s}/drivers/tax_rate"},
        {"cite": "25.0%", "ref": f"{s}/drivers/tax_rate"},
    ]
    [finding] = check_sections(
        conn, "AAPL", sid, [{"heading": "Valuation", "parts": cites}], policy
    )
    assert (finding.where, finding.what) == ("section 1, part 1: $0.25", WRONG_UNIT)


def test_sensitivity_refs(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """A cell by its row and its column, each counted from 1; a refused cell holds no value. An
    axis value by its row or its column, in its input's unit, a word axis's word."""
    sid = snapshots["AAPL"]
    grid = SensitivityGrid((0.05, 0.08), (0.10, 0.20, 0.30), ((120.5, None, 140.0),) * 2, None)
    found = insert_sensitivity(
        conn, "AAPL", sid, None, "growth.belief", "return.runway", grid, "v", "h", AGENT, NOW
    )
    theirs = insert_sensitivity(
        conn, "AAL", snapshots["AAL"], None, "phase", "moat.class", grid, "v", "h", AGENT, NOW
    )
    moats = SensitivityGrid((0.05,), ("Wide", "Narrow"), ((120.0, 110.0),), None)
    words = insert_sensitivity(
        conn, "AAPL", sid, None, "growth.belief", "moat.class", moats, "v", "h", AGENT, NOW
    )
    s = f"sensitivity:{found}"
    assert _resolve(conn, f"{s}/1/1", policy) == Resolved(120.5, "per-share", None, sid)
    assert _resolve(conn, f"{s}/2/3", policy) == Resolved(140.0, "per-share", None, sid)
    assert _resolve(conn, f"{s}/1/2", policy) == Resolved(None, "per-share", None, sid)
    assert _resolve(conn, f"{s}/rows/1", policy) == Resolved(0.05, "percent", None, sid)
    assert _resolve(conn, f"{s}/rows/2", policy) == Resolved(0.08, "percent", None, sid)
    assert _resolve(conn, f"{s}/cols/3", policy) == Resolved(0.30, "percent", None, sid)
    assert _resolve(conn, f"sensitivity:{words}/cols/2", policy) == Resolved(
        "Narrow", None, None, sid
    )
    for ref in (
        f"{s}/0/1",
        f"{s}/3/1",
        f"{s}/1/4",
        f"{s}/1",
        f"{s}/1/1/1",
        f"{s}/x/1",
        f"{s}/rows/0",
        f"{s}/rows/3",
        f"{s}/cols/4",
        f"{s}/cols/x",
        f"{s}/rows",
        f"{s}/rows/1/1",
        f"{s}/axes/1",
        f"sensitivity:{theirs}/1/1",  # another company's
        f"sensitivity:{theirs}/rows/1",
        "sensitivity:999/1/1",
        "sensitivity:x/1/1",
    ):
        assert _resolve(conn, ref, policy) is None, ref
    assert rests_on(conn, f"{s}/1/1") == sid
    assert rests_on(conn, f"sensitivity:{theirs}/1/1") == snapshots["AAL"]
    assert rests_on(conn, "sensitivity:999/1/1") is None


def test_fact_refs(conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]) -> None:
    assert _resolve(conn, "fact:AAPL/revenue/2025", policy) == Resolved(
        2100 * M, "currency", "2025", None
    )
    assert _resolve(conn, "fact:aapl/revenue/2024", policy) == Resolved(
        2000 * M, "currency", "2024", None
    )
    eps = _resolve(conn, "fact:AAPL/eps_diluted/2025", policy)
    assert eps is not None and (eps.unit, eps.period) == ("per-share", "2025")
    assert eps.value == pytest.approx(3.15)
    assert _resolve(conn, "fact:AAPL/total_assets/2025", policy) == Resolved(
        1610 * M, "currency", "2025", None
    )
    for line, outflow in (("capex", True), ("dividends", True), ("cfi", False), ("cff", False)):
        found = _resolve(conn, f"fact:AAPL/{line}/2025", policy)
        assert found is not None and found.outflow is outflow, line
    capex_ttm = _resolve(conn, "fact:AAPL/capex/ttm", policy)
    assert capex_ttm is not None and capex_ttm.outflow
    shares = _resolve(conn, "fact:AAPL/shares_diluted/2025", policy)
    assert shares == Resolved(100 * M, "count", "2025", None)
    # the trailing figures: the last four quarters, as statements_for reads them
    trailing = statements_for(conn, "AAPL", "US", load_tax_table(), date.min).trailing
    assert trailing is not None and trailing.revenue is not None
    assert _resolve(conn, "fact:AAPL/revenue/ttm", policy) == Resolved(
        trailing.revenue, "currency", "ttm", None
    )
    for ref in (
        "fact:AAPL/revenue/2031",
        "fact:AAPL/goodwill/2025",
        "fact:AAPL/revenue",
        "fact:AAPL/total_assets/ttm",  # not a trailing figure
        "fact:AAPL/cadence/ttm",  # it places the trailing figures, as their period end does
        "fact:ACME/revenue/2025",  # another company's
        "fact:not a symbol/revenue/2025",
    ):
        assert _resolve(conn, ref, policy) is None, ref


def test_a_quarter_s_fact_resolves(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-11, 7.2: ``fact:<symbol>/<line>/<YYYY>-Q<n>`` reads a stored quarter's line as
    the quarters read serves it (ACME's synthetic quarters, the newest ending 2026-09-30 with
    revenue of $340 m), the line's unit, the label its period, an outflow line marked as the
    trailing one is."""
    resolver = Resolver(conn, "AAPL", policy)  # the quarters read once for every ref
    assert resolver.resolve("fact:AAPL/revenue/2026-Q3") == Resolved(
        340 * M, "currency", "2026-Q3", None
    )
    assert resolver.resolve("fact:aapl/revenue/2025-Q3") == Resolved(
        300 * M, "currency", "2025-Q3", None
    )
    eps = resolver.resolve("fact:AAPL/eps_diluted/2026-Q3")
    assert eps is not None and (eps.unit, eps.period) == ("per-share", "2026-Q3")
    assert eps.value == pytest.approx(0.49)
    for line, outflow in (("capex", True), ("buybacks", True), ("cfo", False)):
        found = resolver.resolve(f"fact:AAPL/{line}/2026-Q3")
        assert found is not None and found.outflow is outflow, line
    assert resolver.resolve("fact:AAPL/capex/2026-Q3") == Resolved(
        -24 * M, "currency", "2026-Q3", None, outflow=True
    )
    # the interest expense by its size; a line the quarter lacks holds no figure
    interest = resolver.resolve("fact:AAPL/interest_expense/2026-Q3")
    assert interest == Resolved(4 * M, "currency", "2026-Q3", None)
    assert resolver.resolve("fact:AAPL/sbc/2026-Q1") == Resolved(None, "currency", "2026-Q1", None)
    for quarter in stored_quarters(conn, "AAPL").periods:
        found = resolver.resolve(f"fact:AAPL/net_income/{quarter.period}")
        assert found is not None and found.value == quarter.net_income, quarter.period
    assert resolver.describe("fact:AAPL/revenue/2026-Q3") == (
        "the revenue line of Q3 of fiscal 2026 on file"
    )


def test_a_quarter_not_on_file_is_unresolved(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Review Focus 5: a label not on file, a line that is not a quarter's, a label not written
    ``<YYYY>-Q<n>`` and another company's quarter name nothing; nor does a quarter left out for its
    currency (CADQ's two oldest quarters, in CAD beside annual statements in USD)."""
    resolver = Resolver(conn, "AAPL", policy)
    for ref in (
        "fact:AAPL/revenue/1999-Q1",  # not on file
        "fact:AAPL/total_assets/2026-Q3",  # a balance sheet line, no quarter's
        "fact:AAPL/shares_diluted/2026-Q3",
        "fact:AAPL/period_end/2026-Q3",  # it places the quarter's figures
        "fact:AAPL/fiscal_period/2026-Q3",
        "fact:AAPL/revenue/2026Q3",  # the label has its dash
        "fact:AAPL/revenue/2026-q3",
        "fact:AAPL/revenue/2026-Q3/x",
        "fact:ACME/revenue/2026-Q3",  # another company's
    ):
        assert resolver.resolve(ref) is None, ref
    payloads = {e: p for e, p in bodies().items() if e != "earnings"}
    for row in payloads["income-quarter"][:2]:
        row["reportedCurrency"] = "CAD"
    store_payloads(conn, "CADQ", payloads, NOW)
    other = Resolver(conn, "CADQ", policy)
    assert other.resolve("fact:CADQ/revenue/2025-Q3") is None
    assert other.resolve("fact:CADQ/revenue/2025-Q4") is None
    assert other.resolve("fact:CADQ/revenue/2026-Q1") == Resolved(
        320 * M, "currency", "2026-Q1", None
    )


def test_any_stored_period_label_resolves(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """The final review's C.5: a stored period's label that is not of the quarter's form (a
    half-year FMP stores as ``H1``) resolves as the quarters read serves it, the label its period;
    a label not on file, and a year as digits alone not on file, name nothing."""
    payloads = {e: p for e, p in bodies(cadence="half-yearly").items() if e != "earnings"}
    newest = max(payloads["income-quarter"], key=lambda row: row["date"])
    newest["period"] = "H1"
    store_payloads(conn, "HALFQ", payloads, NOW)
    labels = [h.period for h in stored_quarters(conn, "HALFQ").periods]
    assert labels[-1] == "2026-H1"
    resolver = Resolver(conn, "HALFQ", policy)
    assert resolver.resolve("fact:HALFQ/revenue/2026-H1") == Resolved(
        330 * M, "currency", "2026-H1", None
    )
    assert resolver.describe("fact:HALFQ/revenue/2026-H1") == "the revenue line of 2026-H1 on file"
    for ref in ("fact:HALFQ/revenue/2026-H2", "fact:HALFQ/revenue/2031", "fact:HALFQ/revenue/H1"):
        assert resolver.resolve(ref) is None, ref


def test_table_refs(conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]) -> None:
    tables = financial_tables(conn, "AAPL", policy)
    resolver = Resolver(conn, "AAPL", policy)  # the tables computed once for every cell
    for table in tables:
        for row in table.rows:
            for cell in row.cells:
                ref = f"table:AAPL/{table.name}/{row.name}/{cell.period}"
                found = resolver.resolve(ref)
                outflow = row.name in ("capital_spending", "dividends", "buybacks")
                expected = Resolved(cell.value, cell.unit, cell.period, None, outflow=outflow)
                assert found == expected, ref
    growth = _resolve(conn, "table:AAPL/growth/revenue_growth/2025", policy)
    assert growth is not None and growth.value == pytest.approx(0.05)
    assert _resolve(conn, "table:AAPL/growth/revenue_growth/2019", policy) is None
    assert _resolve(conn, "table:AAPL/growth/nope/2025", policy) is None


def test_a_trailing_and_an_estimate_cell_resolve_and_read_in_words(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-15 6.5: a ``table:`` ref of a trailing or an estimate cell resolves by the
    column's period and reads its words; an estimate cell's words need no cell (Review Focus 4),
    so a cite of ``2026E`` still reads them once the consensus no longer holds fiscal 2026."""
    resolver = Resolver(conn, "AAPL", policy)
    trailing = "table:AAPL/growth/revenue_growth/ttm"
    estimate = "table:AAPL/growth/revenue_growth/2026E"
    margin = resolver.resolve("table:AAPL/growth/operating_margin/ttm")
    assert margin is not None and (margin.unit, margin.period) == ("percent", "ttm")
    assert margin.value == pytest.approx(260 / 1300)
    growth = resolver.resolve(estimate)
    assert growth is not None and (growth.unit, growth.period) == ("percent", "2026E")
    assert growth.value == pytest.approx(2200 / 2100 - 1)
    assert resolver.describe(trailing) == (
        "the growth table, revenue growth, the trailing twelve months"
    )
    words = "the growth table, revenue growth, fiscal 2026, the analysts' estimate"
    assert resolver.describe(estimate) == words
    moved = [{"symbol": "AAPL", "date": "2027-12-31", "revenueAvg": 2_420 * M, "epsAvg": 3.63}]
    store_payloads(conn, "AAPL", {"estimates-annual": moved}, NOW)
    later = Resolver(conn, "AAPL", policy)
    assert later.resolve(estimate) is None
    assert later.describe(estimate) == words


def test_a_resolver_reads_the_inputs_once_for_its_tables_and_its_consensus(
    conn: sqlite3.Connection,
    policy: Policy,
    snapshots: dict[str, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The tables' estimate columns read the consensus as an ``estimate:`` ref reads it, so a
    resolver hands its tables the consensus its own inputs hold: one that resolves a ``table:``,
    an ``estimate:`` and a ``close:`` ref builds the company's inputs once. The six tables are the
    same whether handed the consensus or reading it themselves."""
    built: list[str] = []

    def counted(*args: Any, **kwargs: Any) -> Any:
        built.append(args[1])
        return build_inputs(*args, **kwargs)

    monkeypatch.setattr("fairband.reports.refs.build_inputs", counted)
    monkeypatch.setattr("fairband.reports.tables.build_inputs", counted)
    resolver = Resolver(conn, "AAPL", policy)
    for ref in (
        "table:AAPL/growth/revenue/2026E",
        "estimate:AAPL/2026/revenue",
        "close:AAPL/2025-11-03",
    ):
        assert resolver.resolve(ref) is not None, ref
    assert built == ["AAPL"]
    held = build_inputs(conn, "AAPL", policy, load_tax_table(), date.min).annual_estimates
    handed = financial_tables(conn, "AAPL", policy, consensus=held)
    assert built == ["AAPL"]  # handed the consensus, the tables read no inputs
    assert handed == financial_tables(conn, "AAPL", policy)
    assert built == ["AAPL", "AAPL"]


def test_a_table_cell_resolves_when_the_consensus_cannot_be_read(
    conn: sqlite3.Connection,
    policy: Policy,
    snapshots: dict[str, int],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The fix wave's follow-up to the whole-branch review's M3: a resolver hands its tables the
    consensus its own inputs hold, and where reading those raises, as the refresh lets one
    company's assembly raise, it reads the tables with no consensus, as the tables' own read does:
    a fiscal, a trailing and a quarter cell resolve to their values, as before the tables read the
    consensus, an estimate cell names nothing, and one warning names the symbol and the
    exception's class, never its text. AAPL's fiscal 2025 revenue is $2,100 m; its four quarters to
    30 Sep 2026 earn $260 m on $1,300 m; its quarter to 30 Sep 2025 $60 m on $300 m."""

    def raising(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("https://vendor.example/stable?apikey=SECRET")

    monkeypatch.setattr("fairband.reports.refs.build_inputs", raising)
    monkeypatch.setattr("fairband.reports.tables.build_inputs", raising)
    resolver = Resolver(conn, "AAPL", policy)
    with caplog.at_level(logging.WARNING, logger="fairband.reports"):
        revenue = resolver.resolve("table:AAPL/growth/revenue/2025")
        margin = resolver.resolve("table:AAPL/growth/operating_margin/ttm")
        quarter = resolver.resolve("table:AAPL/quarters/operating_margin/2025-Q3")
        estimate = resolver.resolve("table:AAPL/growth/eps/2026E")
    assert revenue == Resolved(2_100 * M, "currency", "2025", None)
    assert margin is not None and margin.value == pytest.approx(260 / 1300)
    assert quarter is not None and quarter.value == pytest.approx(60 / 300)
    assert estimate is None
    [record] = caplog.records
    assert record.levelno == logging.WARNING and record.name == "fairband.reports"
    message = record.getMessage()
    assert "AAPL" in message and "RuntimeError" in message
    assert "SECRET" not in message and "vendor.example" not in message


def test_a_quarter_cell_resolves_and_reads_in_words(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-15 6.5: a ``table:`` ref of a quarter cell resolves through the table named
    ``quarters``, by the column's period, and reads "the quarters table, operating margin, Q3 of
    fiscal 2026". Every cell of the table resolves so, and its own ref, a ``fact:`` of a stored
    period's line or the cell's ``table:`` path, to the cell's value. AAPL holds ACME's five
    quarters to 30 Sep 2026: quarter i with operating income $60 m + $2 m × i on revenue
    $300 m + $10 m × i."""
    resolver = Resolver(conn, "AAPL", policy)
    margin = "table:AAPL/quarters/operating_margin/2026-Q3"
    found = resolver.resolve(margin)
    assert found is not None and (found.unit, found.period) == ("percent", "2026-Q3")
    assert found.value == pytest.approx(68 / 340)
    assert resolver.describe(margin) == "the quarters table, operating margin, Q3 of fiscal 2026"
    table = quarters_table(conn, "AAPL")
    assert len(table.columns) == 5
    for row in table.rows:
        for cell in row.cells:
            ref = f"table:AAPL/quarters/{row.name}/{cell.period}"
            assert resolver.resolve(ref) == Resolved(cell.value, cell.unit, cell.period, None), ref
            cited = resolver.resolve(cell.ref)
            assert cited is not None and cited.value == cell.value, cell.ref
            assert cited.period == cell.period, cell.ref
    # a period the table has no column for, a fiscal year among them, and a row it does not hold
    for ref in (
        "table:AAPL/quarters/operating_margin/2025-Q2",
        "table:AAPL/quarters/operating_margin/2025",
        "table:AAPL/quarters/net_margin/2026-Q3",
        "table:AAPL/growth/operating_margin/2026-Q3",
    ):
        assert resolver.resolve(ref) is None, ref


def test_a_resolver_reads_the_quarters_table_only_for_a_quarter_cell(
    conn: sqlite3.Connection,
    policy: Policy,
    snapshots: dict[str, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The quarters table is held apart from the six in the resolver's reads, so one that
    resolves no quarter cell does not build it, and one that resolves two builds it once. The
    stored periods are read once for a stored period's ``fact:`` ref, the six tables and the
    quarters table; the tables are the same whether handed them or reading them themselves."""
    built: list[str] = []
    read: list[str] = []

    def counted_table(*args: Any, **kwargs: Any) -> Any:
        built.append(args[1])
        return quarters_table(*args, **kwargs)

    def counted_read(*args: Any, **kwargs: Any) -> Any:
        read.append(args[1])
        return stored_quarters(*args, **kwargs)

    monkeypatch.setattr("fairband.reports.tables.quarters_table", counted_table)
    monkeypatch.setattr("fairband.reports.refs.stored_quarters", counted_read)
    monkeypatch.setattr("fairband.reports.tables.stored_quarters", counted_read)
    resolver = Resolver(conn, "AAPL", policy)
    for ref in (
        "table:AAPL/growth/revenue/2025",
        "table:AAPL/growth/operating_margin/ttm",
        "fact:AAPL/revenue/2026-Q3",
    ):
        assert resolver.resolve(ref) is not None, ref
    assert built == []
    for ref in ("table:AAPL/quarters/revenue/2026-Q3", "table:AAPL/quarters/eps/2025-Q3"):
        assert resolver.resolve(ref) is not None, ref
    assert (built, read) == (["AAPL"], ["AAPL"])
    held = stored_quarters(conn, "AAPL").periods
    assert quarters_table(conn, "AAPL", stored=held) == quarters_table(conn, "AAPL")
    handed = financial_tables(conn, "AAPL", policy, stored=held)
    assert handed == financial_tables(conn, "AAPL", policy)


def test_estimate_close_and_peer_refs(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    assert _resolve(conn, "estimate:AAPL/2026/eps", policy) == Resolved(
        3.3, "per-share", "2026", None
    )
    assert _resolve(conn, "estimate:AAPL/2027/revenue", policy) == Resolved(
        2420 * M, "currency", "2027", None
    )
    assert _resolve(conn, "estimate:AAPL/2026/analysts_eps", policy) == Resolved(
        9.0, "count", "2026", None
    )
    assert _resolve(conn, "close:AAPL/2025-11-03", policy) == Resolved(
        190.0, "per-share", "2025-11-03", None, price=True
    )
    margin = _resolve(conn, "peer:AAPL/ACME/margin", policy)
    assert margin is not None and margin.unit == "percent"
    assert margin.value == pytest.approx(0.2)  # ACME's ten-year operating margin
    market_cap = _resolve(conn, "peer:AAPL/ACME/market_cap", policy)
    assert market_cap == Resolved(4_000 * M, "currency", None, None)
    for ref in (
        "estimate:AAPL/2030/eps",
        "estimate:AAPL/2026/fiscal_year",
        "estimate:AAPL/2026/nope",
        "close:AAPL/2026-01-01",
        "peer:AAPL/AAL/margin",
        "peer:AAPL/ACME/nope",
    ):
        assert _resolve(conn, ref, policy) is None, ref


def test_an_estimate_ref_reads_the_newest_answer(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """FMP moved AAPL's fiscal 2027 a day, to 2027-12-30, in a newer answer with fewer analysts
    than the stored one's 8: the ref of fiscal 2027 resolves the newer figure, and fiscal 2026,
    which the newer answer leaves out, resolves nothing."""
    moved = [{"symbol": "AAPL", "date": "2027-12-30", "epsAvg": 3.5, "numAnalystsEps": 6}]
    store_payloads(conn, "AAPL", {"estimates-annual": moved}, NOW)
    assert _resolve(conn, "estimate:AAPL/2027/eps", policy) == Resolved(
        3.5, "per-share", "2027", None
    )
    assert _resolve(conn, "estimate:AAPL/2027/analysts_eps", policy) == Resolved(
        6.0, "count", "2027", None
    )
    assert _resolve(conn, "estimate:AAPL/2026/eps", policy) is None


def test_finding_and_derived_refs(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    source = {"kind": "filing", "ref": "10-K 2025, p. 41", "note": None}
    services = add_finding(
        conn,
        "AAPL",
        date(2025, 9, 27),
        "services grew",
        source,
        AGENT,
        NOW,
        value=0.112,
        unit="percent",
        period="2025",
    )
    bare = add_finding(conn, "AAPL", date(2025, 9, 27), "no figure", source, AGENT, NOW)
    theirs = add_finding(
        conn, "AAL", date(2025, 9, 27), "x", source, AGENT, NOW, value=1.0, unit="count"
    )
    assert _resolve(conn, f"finding:{services}", policy) == Resolved(0.112, "percent", "2025", None)
    assert _resolve(conn, f"finding:{bare}", policy) == Resolved(None, None, None, None)
    assert _resolve(conn, f"finding:{theirs}", policy) is None

    sid = snapshots["AAPL"]
    a, b = f"snapshot:{sid}/value", "fact:AAPL/revenue/2025"
    derived = insert_derivation(conn, "AAPL", "ratio", b, a, None, 3.5, "multiple", AGENT, NOW)
    on_facts = insert_derivation(
        conn, "AAPL", "growth", b, "fact:AAPL/revenue/2024", None, 0.05, "percent", AGENT, NOW
    )
    assert _resolve(conn, f"derived:{derived}", policy) == Resolved(3.5, "multiple", None, sid)
    assert _resolve(conn, f"derived:{on_facts}", policy) == Resolved(0.05, "percent", None, None)
    assert _resolve(conn, "derived:999", policy) is None
    assert rests_on(conn, f"derived:{derived}") == sid


def test_guidance_refs(conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]) -> None:
    """A guidance record's figures in the metric's unit, its step a percent, each of the record's
    period; another company's record names nothing, and a step not computed holds no figure."""

    def guided(
        symbol: str, metric: str, period: str, low: float, high: float, base: float | None = None
    ) -> int:
        said, source = "We guide.", "response:12/0/content"
        return insert_guidance(
            conn, symbol, metric, period, low, high, "gaap", TODAY, said, source, AGENT, NOW, base
        )

    revenue = guided("AAPL", "revenue", "2026", 100 * M, 110 * M, 100 * M)
    eps = guided("AAPL", "eps", "2026Q3", 1.5, 1.6)
    margin = guided("AAPL", "operating_margin", "2026", 0.30, 0.32)
    theirs = guided("AAL", "capex", "2026", 10 * M, 12 * M)
    g = f"guidance:{revenue}"
    usd = {"currency": "USD"}  # AAPL reports in US dollars: a money figure's currency
    assert _resolve(conn, f"{g}/low", policy) == Resolved(100 * M, "currency", "2026", None, **usd)
    assert _resolve(conn, f"{g}/high", policy) == Resolved(110 * M, "currency", "2026", None, **usd)
    midpoint = _resolve(conn, f"{g}/midpoint", policy)
    assert midpoint is not None and midpoint.value == pytest.approx(105 * M)
    step = _resolve(conn, f"{g}/step", policy)
    assert step is not None and step.value == pytest.approx(0.05)
    assert (step.unit, step.period, step.snapshot_id) == ("percent", "2026", None)
    assert step.currency is None  # a percent
    on_eps = f"guidance:{eps}"
    low = Resolved(1.5, "per-share", "2026Q3", None, **usd)
    assert _resolve(conn, f"{on_eps}/low", policy) == low
    assert _resolve(conn, f"{on_eps}/step", policy) == Resolved(None, "percent", "2026Q3", None)
    found = _resolve(conn, f"guidance:{margin}/midpoint", policy)
    assert found is not None and (found.unit, found.currency) == ("percent", None)
    for ref in (
        f"guidance:{theirs}/low",
        f"{g}/text",
        f"{g}",
        "guidance:999/low",
        "guidance:x/low",
    ):
        assert _resolve(conn, ref, policy) is None, ref
    assert rests_on(conn, f"{g}/low") is None  # a company fact, as a finding is
    cites = [
        {"cite": "$0.05", "ref": f"{g}/step"},
        {"cite": "5.0%", "ref": f"{g}/step"},
        {"cite": "$105,000,000", "ref": f"{g}/midpoint"},
    ]
    sid = snapshots["AAPL"]
    [finding] = check_sections(
        conn, "AAPL", sid, [{"heading": "Valuation", "parts": cites}], policy
    )
    assert (finding.where, finding.what) == ("section 1, part 1: $0.05", WRONG_UNIT)


def test_a_net_income_guidance_ref_reads_a_total(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-14 9: a net income record's figures are totals in the reporting currency, its
    step a percent: $1.1 bn to $1.3 bn over a 2026 actual of $1.0 bn, a midpoint of $1.2 bn and a
    step of 20%; the references list names it in words, and a report cites it as any total."""
    said, source = "We guide net income.", "response:12/0/content"
    low, high, base = 1.1e9, 1.3e9, 1e9
    record = insert_guidance(
        conn, "AAPL", "net_income", "2027", low, high, "gaap", TODAY, said, source, AGENT, NOW, base
    )
    g = f"guidance:{record}"
    low = Resolved(1.1e9, "currency", "2027", None, currency="USD")
    assert _resolve(conn, f"{g}/low", policy) == low
    midpoint = _resolve(conn, f"{g}/midpoint", policy)
    assert midpoint is not None and midpoint.value == pytest.approx(1.2e9)
    assert (midpoint.unit, midpoint.period, midpoint.currency) == ("currency", "2027", "USD")
    step = _resolve(conn, f"{g}/step", policy)
    assert step is not None and step.value == pytest.approx(0.2) and step.unit == "percent"
    words = Resolver(conn, "AAPL", policy).describe(f"{g}/midpoint")
    assert words == f"guidance record {record}: net income for fiscal 2027, the midpoint"
    cites = [
        {"cite": "$1,200,000,000", "ref": f"{g}/midpoint"},
        {"cite": "20.0%", "ref": f"{g}/step"},
    ]
    sections = [{"heading": "Valuation", "parts": cites}]
    assert check_sections(conn, "AAPL", snapshots["AAPL"], sections, policy) == []


def test_kill_refs(conn: sqlite3.Connection, policy: Policy) -> None:
    """Spec 2026-11-15 8.2: ``kill:<id>`` names a criterion's threshold with its unit, with no
    period and resting on no snapshot, open, triggered or retired alike, so a published report's
    references keep their words; a criterion with no threshold, one of another company and an id
    no criterion has name nothing, and each is its own description."""

    def criterion(symbol: str, threshold: float | None = None, unit: Any = None) -> int:
        return add_kill_criterion(
            conn, symbol, "a criterion", AGENT, NOW, threshold=threshold, unit=unit
        )

    growth = criterion("AAPL", 0.05, "percent")
    capex = criterion("AAPL", 50e9, "currency")
    triggered, retired = criterion("AAPL", 2.5, "multiple"), criterion("AAPL", 3.0, "years")
    set_kill_criterion(conn, triggered, "triggered", "it happened", NOW)
    set_kill_criterion(conn, retired, "retired", "the thesis changed", NOW)
    words, theirs = criterion("AAPL"), criterion("AAL", 0.05, "percent")
    resolver = Resolver(conn, "AAPL", policy)
    assert resolver.resolve(f"kill:{growth}") == Resolved(0.05, "percent", None, None)
    capex_threshold = Resolved(50e9, "currency", None, None, currency="USD")
    assert resolver.resolve(f" kill:{capex} ") == capex_threshold
    assert resolver.resolve(f"kill:{triggered}") == Resolved(2.5, "multiple", None, None)
    assert resolver.resolve(f"kill:{retired}") == Resolved(3.0, "years", None, None)
    for ref in (f"kill:{growth}", f"kill:{retired}"):
        assert resolver.describe(ref) == f"kill criterion {ref[5:]}, a threshold the author chose"
    for ref in (
        f"kill:{words}",
        f"kill:{theirs}",
        "kill:999",
        "kill:x",
        f"kill:{growth}/threshold",
        "kill:",
    ):
        assert resolver.resolve(ref) is None, ref
        assert resolver.describe(ref) == ref, ref
    assert rests_on(conn, f"kill:{growth}") is None
    assert snapshots_of(conn, f"kill:{growth}") == frozenset()
    assert KILL_FORM == "kill"


def test_a_record_s_money_figure_resolves_with_its_currency(
    conn: sqlite3.Connection,
    policy: Policy,
    snapshots: dict[str, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Spec 2026-11-15 9.3 on FXCO, whose snapshot names SEK, with ACME's statements in SEK: a
    finding's figure, a guidance record's low, high and midpoint and a kill criterion's threshold
    resolve with the record's currency where they are money, the stored code, else the reporting
    currency; a percent, a guidance step and every ref of another form with none, as before. The
    resolver reads the reporting currency once for all its refs."""
    aapl = snapshot_row(conn, snapshots["AAPL"])
    assert aapl is not None
    fxco = value_company(fx_inputs(), universe_deciles(), policy, TODAY)
    sid = insert_snapshot(conn, fxco, aapl.refresh_id, clock=lambda: NOW)
    statements = {e: p for e, p in bodies(currency="SEK").items() if e != "earnings"}
    store_payloads(conn, "FXCO", statements, NOW)
    source = {"kind": "filing", "ref": "20-F 2025, p. 41", "note": None}

    def finding(unit: Any, currency: str | None = None) -> str:
        figure = {"value": 2.0, "unit": unit, "currency": currency}
        found = add_finding(conn, "FXCO", TODAY, "a figure", source, AGENT, NOW, **figure)
        return f"finding:{found}"

    def guided(metric: str, low: float, currency: str | None = None) -> str:
        said, cited, high = "We guide.", "response:12/0/content", low * 1.1
        found = insert_guidance(
            conn,
            "FXCO",
            metric,
            "2026",
            low,
            high,
            "gaap",
            TODAY,
            said,
            cited,
            AGENT,
            NOW,
            low,
            currency=currency,
        )
        return f"guidance:{found}"

    def criterion(threshold: float, unit: Any, currency: str | None = None) -> str:
        figure = {"threshold": threshold, "unit": unit, "currency": currency}
        found = add_kill_criterion(conn, "FXCO", "a criterion", AGENT, NOW, **figure)
        return f"kill:{found}"

    dollars, kronor = guided("revenue", 100 * M, "USD"), guided("net_income", 50 * M)
    margin = guided("operating_margin", 0.30)
    expected = {
        finding("currency", "USD"): "USD",
        finding("per-share", "USD"): "USD",
        finding("currency", "EUR"): "EUR",
        finding("currency", "SEK"): "SEK",
        finding("currency"): "SEK",
        finding("per-share"): "SEK",
        finding("percent"): None,
        finding("count"): None,
        f"{dollars}/low": "USD",
        f"{dollars}/high": "USD",
        f"{dollars}/midpoint": "USD",
        f"{kronor}/midpoint": "SEK",
        f"{kronor}/step": None,  # a percent, the record's currency or not
        f"{margin}/midpoint": None,
        criterion(50 * M, "currency", "USD"): "USD",
        criterion(50 * M, "currency"): "SEK",
        criterion(0.05, "percent"): None,
        # every other form as before: the resolver knows the currency of a record alone
        "fact:FXCO/revenue/2025": None,
        f"snapshot:{sid}/inputs/market_cap": None,
        f"snapshot:{sid}/value": None,
    }
    read: list[str] = []

    def counted(conn: sqlite3.Connection, symbol: str) -> str:
        read.append(symbol)
        return reporting_currency(conn, symbol)

    monkeypatch.setattr("fairband.reports.refs.reporting_currency", counted)
    resolver = Resolver(conn, "FXCO", policy)
    for ref, currency in expected.items():
        found = resolver.resolve(ref)
        assert found is not None and found.value is not None, ref
        assert found.currency == currency, ref
    assert read == ["FXCO"]
    step = resolver.resolve(f"{kronor}/step")
    assert step is not None and step.value == pytest.approx(0.05)  # it steps, as before


def test_response_refs(conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]) -> None:
    payload = [{"symbol": "AAPL", "revenue": 391.0, "segment/name": "Services", "list": [1, 2]}]
    at = datetime(2026, 11, 1, tzinfo=UTC)
    response = record_response(
        conn, "fmp", "segments", {"symbol": "AAPL"}, "AAPL", 200, json.dumps(payload), None, at
    )
    other = record_response(
        conn, "fmp", "segments", {"symbol": "AAL"}, "AAL", 200, json.dumps(payload), None, at
    )
    assert _resolve(conn, f"response:{response}/0/revenue", policy) == Resolved(
        391.0, None, None, None
    )
    assert _resolve(conn, f"response:{response}/0/segment~1name", policy) == Resolved(
        "Services", None, None, None
    )
    for ref in (
        f"response:{response}/0/list",
        f"response:{response}/1/revenue",
        f"response:{response}",
        f"response:{other}/0/revenue",
        "response:999/0/revenue",
    ):
        assert _resolve(conn, ref, policy) is None, ref


def test_a_filing_ref_resolves_whatever_the_sheet_s_name_holds(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Review Focus 1 (spec 2026-11-11, 5.5 and 5.6): a cell of a stored filing report by its
    sheet's served name, its row and its column. The sheet's stored key holds a no-break space, a
    run of spaces, a slash, a tilde, an apostrophe, a comma, a percent sign, a question mark, a
    hash and an accent. A string cell resolves as it is served, the text the agent read, so a cite
    of a word fits it; a null cell holds no value."""
    key = "Rev\xa0by  Product/Region ~ O'Neil, 5% net? #1 é"
    raw_label = "Additional leases, primarily for warehouses,\xa0that have  not yet commenced"
    label = "Additional leases, primarily for warehouses, that have not yet commenced"
    title = {"Rev by Product (Detail) $ in Millions": ["3 Months Ended", "Lease term", ""]}
    report = {
        "symbol": "AAPL",
        "period": "Q1",
        "year": "2027",
        key: [title, {raw_label: [12.5, "1  year ", None]}],
    }
    params = {"symbol": "AAPL", "year": "2027", "period": "Q1"}
    at = datetime(2026, 11, 11, 9, 30, tzinfo=UTC)
    stored = record_response(
        conn, "fmp", "filing-report", params, "AAPL", 200, json.dumps(report), None, at
    )
    segments = record_response(
        conn, "fmp", "segments", {"symbol": "AAPL"}, "AAPL", 200, json.dumps(report), None, at
    )
    row = row_ref(stored, served(key), 1)
    assert row == f"filing:{stored}/Rev by Product~1Region ~0 O'Neil, 5% net? #1 é/1"
    assert _resolve(conn, f"{row}/0", policy) == Resolved(12.5, None, None, None)
    # stored "1  year ": the word as served
    assert _resolve(conn, f"{row}/1", policy) == Resolved("1 year", None, None, None)
    assert _resolve(conn, f"{row}/2", policy) == Resolved(None, None, None, None)
    assert resolve(conn, "AAL", f"{row}/0", policy) is None  # another company's resolver
    for ref in (
        f"{row_ref(segments, served(key), 1)}/0",  # a response of another endpoint
        f"{row_ref(stored, 'Nope', 1)}/0",  # a sheet that is not there
        f"{row_ref(stored, key, 1)}/0",  # the stored key, not the served name
        f"{row_ref(stored, served(key), 9)}/0",  # row 9
        f"{row}/9",  # col 9
        row,  # three parts
        f"{row}/0/0",  # five parts
        f"filing:{stored}/{served(key)}/1/0",  # the slash not escaped: five parts
        "filing:999/LEASES/1/0",
    ):
        assert _resolve(conn, ref, policy) is None, ref
    resolver = Resolver(conn, "AAPL", policy)
    # the final review's B.4: the column by its index and, where the sheet names it, its words
    cited = f"FMP filing report of fiscal 2027 Q1, {served(key)}: {label}"
    assert resolver.describe(f"{row}/0") == (
        f"{cited}, column 0 (3 Months Ended), observed 11 Nov 2026"
    )
    assert resolver.describe(f"{row}/2") == f"{cited}, column 2, observed 11 Nov 2026"
    assert resolver.describe(f"{row}/9") == f"{row}/9"  # a ref that names nothing is its own


def test_multiple_refs_resolve(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """A point of either P/E series by its date, with the date as its period, and a statistic of
    the ten years to the newest day by its name, each a multiple; the trailing series is the one of
    the newest usable stored answers of the P/E history, the forward one the log's. Every quarter
    holds a diluted EPS of 0.25, so a day's P/E is its close, but the year from 31 March 2021,
    a loss."""
    closes = {
        "2016-10-29": 30.0,  # a day before the ten years
        "2016-10-30": 20.0,
        "2021-06-30": 50.0,  # a loss
        "2026-10-29": 23.0,
        "2026-10-30": 24.0,
    }
    at = datetime(2026, 11, 1, tzinfo=UTC)
    older = {"closes": closes_payload("AAPL", {"2026-10-30": 99.0})}
    store_pe_history(conn, "AAPL", older, at.replace(day=1, month=10))
    quarters = unit_quarters("AAPL", losses=[date(2021, 3, 31)])
    store_pe_history(
        conn, "AAPL", {"closes": closes_payload("AAPL", closes), "quarters": quarters}, at
    )
    unread = {"closes": {"Error Message": "Limit Reach"}}  # newer, stored unusable: never read
    store_pe_history(conn, "AAPL", unread, at.replace(day=2), error="unusable payload: x")
    for day, pe_forward in (("2026-10-29", 21.5), ("2026-10-30", None), ("2026-10-31", 22.5)):
        log_multiples(
            conn, "AAPL", date.fromisoformat(day), 150.0, None, None, pe_forward, 1, 1, at
        )
    expected = {
        "multiple:AAPL/pe/2026-10-30": Resolved(24.0, "multiple", "2026-10-30", None),
        "multiple:AAPL/pe/2016-10-30": Resolved(20.0, "multiple", "2016-10-30", None),
        "multiple:AAPL/pe/avg_10y": Resolved(67 / 3, "multiple", None, None),
        "multiple:AAPL/pe/median_10y": Resolved(23.0, "multiple", None, None),
        "multiple:AAPL/pe/high_10y": Resolved(24.0, "multiple", None, None),
        "multiple:AAPL/pe/low_10y": Resolved(20.0, "multiple", None, None),
        "multiple:aapl/pe_forward/2026-10-31": Resolved(22.5, "multiple", "2026-10-31", None),
        "multiple:AAPL/pe_forward/avg_10y": Resolved(22.0, "multiple", None, None),
        "multiple:AAPL/pe_forward/low_10y": Resolved(21.5, "multiple", None, None),
    }
    for ref, resolved in expected.items():
        assert _resolve(conn, ref, policy) == resolved, ref
    for ref in (
        "multiple:AAPL/pe/2026-10-31",  # no row that day
        "multiple:AAPL/pe/2021-06-30",  # a loss
        "multiple:AAPL/pe/2016-10-29",  # before the ten years
        "multiple:AAPL/pe_forward/2026-10-30",  # no forward P/E that day
        "multiple:AAPL/pe/mean_10y",
        "multiple:AAPL/ps/avg_10y",
        "multiple:AAPL/pe",
        "multiple:AAPL/pe/avg_10y/1",
        "multiple:AAL/pe/avg_10y",  # another company's
    ):
        assert _resolve(conn, ref, policy) is None, ref
    # AAL has no stored series: its trailing refs name nothing, its forward statistics no figure.
    assert resolve(conn, "AAL", "multiple:AAL/pe/avg_10y", policy) is None
    assert resolve(conn, "AAL", "multiple:AAL/pe_forward/avg_10y", policy) == Resolved(
        None, "multiple", None, None
    )
    cites = [
        {"cite": "$22.33", "ref": "multiple:AAPL/pe/avg_10y"},
        {"cite": "22.33x", "ref": "multiple:AAPL/pe/avg_10y"},
        {"cite": "24.00", "ref": "multiple:AAPL/pe/2026-10-30", "period": "2026-10-30"},
    ]
    [finding] = check_sections(
        conn, "AAPL", snapshots["AAPL"], [{"heading": "Price", "parts": cites}], policy
    )
    assert (finding.where, finding.what) == ("section 1, part 1: $22.33", WRONG_UNIT)


def test_policy_refs(conn: sqlite3.Connection, policy: Policy) -> None:
    assert _resolve(conn, "policy:required_return", policy) == Resolved(
        policy.required_return, "percent", None, None
    )
    assert _resolve(conn, "policy:runway_years.Wide", policy) == Resolved(
        float(policy.runway_years["Wide"]), "years", None, None
    )
    assert _resolve(conn, "policy:fair_band.1", policy) == Resolved(
        policy.fair_band[1], "multiple", None, None
    )
    assert _resolve(conn, "policy:z_safe", policy) == Resolved(policy.z_safe, "score", None, None)
    for ref in ("policy:fair_band", "policy:no_such_value", "policy:runway_years.Huge"):
        assert _resolve(conn, ref, policy) is None, ref


def test_same_snapshot_on_a_reprice_and_a_revalue(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    cited = snapshot_row(conn, snapshots["AAPL"])
    assert cited is not None and cited.value is not None
    refresh_id = cited.refresh_id
    repriced = reprice(cited.result, 160.0, date(2026, 11, 2), policy)
    reprice_id = insert_snapshot(conn, repriced, refresh_id, clock=lambda: NOW)
    assert same_snapshot(conn, cited.id, reprice_id)
    assert same_snapshot(conn, cited.id, cited.id)
    assert not same_snapshot(conn, reprice_id, cited.id)  # the later is not the cited's reprice
    revalued = replace(repriced, value=cited.value + 1.0)
    revalue_id = insert_snapshot(conn, revalued, refresh_id, clock=lambda: NOW)
    assert not same_snapshot(conn, cited.id, revalue_id)
    later_data = replace(repriced, data_date=date(2026, 11, 2))
    assert not same_snapshot(
        conn, cited.id, insert_snapshot(conn, later_data, refresh_id, clock=lambda: NOW)
    )
    assert not same_snapshot(conn, snapshots["AAL"], cited.id)  # another company's
    assert not same_snapshot(conn, 999, cited.id)


def test_same_snapshot_rows_reads_two_tickers_of_one_company_as_one_valuation(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-12-02 share classes, 5.6: AAPL.B's copy of AAPL's snapshot, two tickers of one
    company with the five keys equal, is the same valuation in both orders of their ids; AAL's
    snapshot with the same keys, another company's, is not; and one ticker's older snapshot is not
    the cited one's, as before."""
    place(conn, "AAPL", "320193")
    place(conn, "AAPL.B", "320193")
    place(conn, "AAL", "6201")
    cited = snapshot_row(conn, snapshots["AAPL"])
    assert cited is not None

    def stored(symbol: str, price: float, source: int | None = None) -> SnapshotRow:
        result = reprice(replace(cited.result, symbol=symbol), price, date(2026, 11, 2), policy)
        snapshot_id = insert_snapshot(
            conn, result, cited.refresh_id, source_snapshot_id=source, clock=lambda: NOW
        )
        row = snapshot_row(conn, snapshot_id)
        assert row is not None
        return row

    copy, other = stored("AAPL.B", 140.0, cited.id), stored("AAL", 140.0)
    assert copy.company_id == cited.company_id is not None
    assert same_snapshot_rows(cited, copy) and same_snapshot_rows(copy, cited)
    assert not same_snapshot_rows(cited, other) and not same_snapshot_rows(other, cited)
    later = stored("AAPL", 160.0)
    assert same_snapshot_rows(cited, later) and not same_snapshot_rows(later, cited)
    revalued = replace(copy, id=copy.id + 100, value=(copy.value or 0.0) + 1.0)
    assert not same_snapshot_rows(cited, revalued)


def test_a_record_of_an_earlier_main_ticker_is_the_company_s(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-12-02 share classes, 5.11: OLDA is an earlier main ticker of AAPL's company, now
    hidden. Each record written under it that a ref names resolves for AAPL, the company's main
    ticker, as it does for OLDA, and is described; for AAL, another company, it names nothing and
    is its own description, as before. A ref to a vendor figure may name either ticker: OLDA's
    close is OLDA's own, its fact is the company's as AAPL reads it, and so is its peer."""
    place(conn, "AAPL", "320193")
    place(conn, "OLDA", "320193")
    assert main_ticker(conn, "OLDA") == "AAPL"
    aapl = snapshot_row(conn, snapshots["AAPL"])
    assert aapl is not None
    sid = insert_snapshot(
        conn, replace(aapl.result, symbol="OLDA"), aapl.refresh_id, clock=lambda: NOW
    )
    source = {"kind": "filing", "ref": "10-K 2025, p. 41", "note": None}
    grid = SensitivityGrid((0.05, 0.08), (0.10, 0.20), ((120.5, 130.0), (140.0, 150.0)), None)
    sheet = [{"Leases (Detail)": ["3 Months Ended"]}, {"Term": [12.5]}]
    report = {"symbol": "OLDA", "period": "Q1", "year": "2027", "LEASES": sheet}
    params = {"symbol": "OLDA", "year": "2027", "period": "Q1"}
    filing = record_response(
        conn, "fmp", "filing-report", params, "OLDA", 200, json.dumps(report), None, NOW
    )
    segments = json.dumps([{"symbol": "OLDA", "revenue": 391.0}])
    response = record_response(
        conn, "fmp", "segments", {"symbol": "OLDA"}, "OLDA", 200, segments, None, NOW
    )
    closes = {"price-history": closes_payload("OLDA", {"2026-10-29": 151.0})}
    store_payloads(conn, "OLDA", closes, NOW)
    reading = insert_sensitivity(
        conn, "OLDA", sid, None, "growth.belief", "return.runway", grid, "v", "h", AGENT, NOW
    )
    finding = add_finding(conn, "OLDA", date(2025, 9, 27), "x", source, AGENT, NOW)
    guidance = insert_guidance(
        conn, "OLDA", "eps", "2027", 6.25, 6.75, "gaap", date(2026, 10, 28), "We guide.",
        "response:3/0/content", AGENT, NOW, None,
    )  # fmt: skip
    criterion = add_kill_criterion(conn, "OLDA", "x", AGENT, NOW, threshold=0.4, unit="percent")
    ratio = insert_derivation(
        conn, "OLDA", "ratio", f"snapshot:{sid}/price", f"snapshot:{sid}/value", None, 1.17,
        None, AGENT, NOW,
    )  # fmt: skip
    refs = [
        f"snapshot:{sid}/value",
        f"review:{_review_id(conn, policy, sid, 'OLDA')}/bridge/1/new",
        f"secondary:{_secondary_id(conn, policy, sid, 'OLDA')}/value",
        f"sensitivity:{reading}/2/1",
        f"sensitivity:{reading}/rows/2",
        f"finding:{finding}",
        f"guidance:{guidance}/midpoint",
        f"kill:{criterion}",
        f"derived:{ratio}",
        f"response:{response}/0/revenue",
        f"{row_ref(filing, 'LEASES', 1)}/0",
    ]
    company = Resolver(conn, "AAPL", policy)
    own = Resolver(conn, "OLDA", policy)
    other = Resolver(conn, "AAL", policy)
    for ref in refs:
        assert company.resolve(ref) is not None and company.resolve(ref) == own.resolve(ref), ref
        assert company.describe(ref) != ref and company.describe(ref) == own.describe(ref), ref
        assert other.resolve(ref) is None and other.describe(ref) == ref, ref
    assert company.resolve("close:OLDA/2026-10-29") == Resolved(
        151.0, "per-share", "2026-10-29", None, price=True
    )
    assert company.resolve("close:AAPL/2026-10-30") == Resolved(
        150.0, "per-share", "2026-10-30", None, price=True
    )
    assert company.resolve("fact:OLDA/revenue/2025") == company.resolve("fact:AAPL/revenue/2025")
    assert company.resolve("fact:OLDA/revenue/2025") is not None
    peer = company.resolve("peer:AAPL/ACME/margin")
    assert peer is not None and company.resolve("peer:OLDA/ACME/margin") == peer
    assert own.resolve("peer:OLDA/ACME/margin") == peer  # the main ticker's peers
    for ref in ("close:OLDA/2026-10-29", "fact:OLDA/revenue/2025", "peer:OLDA/ACME/margin"):
        assert other.resolve(ref) is None, ref


@pytest.mark.parametrize(
    ("engine", "unit"),
    [
        ("USD", "currency"),
        ("EUR", "currency"),
        ("USD a share", "per-share"),
        ("ratio", "percent"),
        ("multiple", "multiple"),
        ("shares", "count"),
        ("fiscal years", "count"),
        ("years", "years"),
        ("score", "score"),
        ("class", None),
        ("date", None),
        (None, None),
    ],
)
def test_engine_units_map_onto_the_reads_units(engine: str | None, unit: str | None) -> None:
    assert unit_of(engine) == unit


def test_rests_on(conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]) -> None:
    review_id = _review_id(conn, policy, snapshots["AAPL"])
    assert rests_on(conn, f"snapshot:{snapshots['AAL']}/value") == snapshots["AAL"]
    assert rests_on(conn, f"review:{review_id}/value") == snapshots["AAPL"]
    assert rests_on(conn, "snapshot:999/value") is None
    assert rests_on(conn, "fact:AAPL/revenue/2025") is None
    assert rests_on(conn, "number:100") is None


@pytest.mark.parametrize(
    ("ref", "n"),
    [
        *[(f"number:{n}", n) for n in (0, 1, 12, 52, 100, 365, 1000, 1_000_000_000_000)],
        (" number:2 ", 2),
        ("number:13", None),
        ("number:1.5", None),
        ("number:1e6", None),
        ("number:1,000", None),
        ("number:-1", None),
        ("number:", None),
        ("number:10000000000000", None),
        ("number:0100", None),  # written another way
        ("number: 1", None),
        ("number:²", None),
        ("number", None),
        ("finding:1", None),
        ("1", None),
    ],
)
def test_fixed_number(ref: str, n: int | None) -> None:
    """Spec 2026-11-15 7.1: ``number:<n>`` names a number of the server's list, written in digits
    alone; anything else names none."""
    assert fixed_number(ref) == n


def test_the_list_of_fixed_numbers() -> None:
    assert frozenset(range(13)) | {52, 100, 365} | {10**k for k in range(3, 13)} == NUMBERS
    assert NUMBER_FORM == "number"


def test_a_number_is_no_ref_a_report_cites(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> None:
    """Spec 2026-11-15 7.3: ``number:`` is an operand of ``derive`` alone, which the resolver
    reads nothing by; its description is the ref itself."""
    resolver = Resolver(conn, "AAPL", policy)
    assert resolver.resolve("number:100") is None
    assert resolver.describe("number:100") == "number:100"


def test_snapshots_of(conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]) -> None:
    """Spec 2026-11-15 7.4: a derivation rests on every snapshot its operands rest on, through
    nested derivations; a number and a company fact rest on none."""
    aapl, aal = snapshots["AAPL"], snapshots["AAL"]
    review_id = _review_id(conn, policy, aapl)
    ours, theirs = f"snapshot:{aapl}/value", f"snapshot:{aal}/value"

    def derived(a: str, b: str) -> str:
        found = insert_derivation(conn, "AAPL", "sum", a, b, None, 1.0, None, AGENT, NOW)
        return f"derived:{found}"

    second = derived(ours, theirs)
    inner = derived("fact:AAPL/revenue/2025", theirs)
    nested = derived(ours, inner)
    deeper = derived(nested, nested)
    with_number = derived(ours, "number:2")
    on_facts = derived("fact:AAPL/revenue/2025", "number:1000000")
    assert snapshots_of(conn, second) == {aapl, aal}
    assert snapshots_of(conn, nested) == {aapl, aal}
    assert snapshots_of(conn, deeper) == {aapl, aal}
    assert snapshots_of(conn, with_number) == {aapl}
    assert snapshots_of(conn, on_facts) == frozenset()
    assert rests_on(conn, second) == aapl  # its answer as before: the first operand's
    assert rests_on(conn, nested) == aapl
    assert snapshots_of(conn, ours) == {aapl}
    assert snapshots_of(conn, f"review:{review_id}/value") == {aapl}
    for ref in ("fact:AAPL/revenue/2025", "number:100", "derived:999", "snapshot:999/value"):
        assert snapshots_of(conn, ref) == frozenset(), ref


@pytest.fixture
def described(
    conn: sqlite3.Connection, policy: Policy, snapshots: dict[str, int]
) -> dict[str, Any]:
    """The ids of AAPL's records a ref of each form names, and the policy's version."""
    sid = snapshots["AAPL"]
    source = {"kind": "filing", "ref": "10-K 2025, p. 41", "note": None}
    grid = SensitivityGrid((0.05, 0.08), (0.10, 0.20), ((120.5, 130.0), (140.0, 150.0)), None)
    revenue, rate = "fact:AAPL/revenue/2025", "policy:required_return"
    payload = json.dumps([{"symbol": "AAPL", "revenue": 391.0}])
    gf_payload = json.dumps({"summary": {"company_data": {"moat_score": 7}}})
    observed = datetime(2026, 11, 1, 14, 0, tzinfo=UTC)
    return {
        "snapshot": sid,
        "review": _review_id(conn, policy, sid),
        "parts": _secondary_id(conn, policy, sid),
        "drivers": _drivers_secondary_id(conn, policy, sid),
        "sensitivity": insert_sensitivity(
            conn, "AAPL", sid, None, "growth.belief", "return.runway", grid, "v", "h", AGENT, NOW
        ),
        "finding": add_finding(conn, "AAPL", date(2025, 9, 27), "services", source, AGENT, NOW),
        "guidance": insert_guidance(
            conn,
            "AAPL",
            "eps",
            "2027",
            6.25,
            6.75,
            "gaap",
            date(2026, 10, 28),
            "We guide.",
            "response:3/0/content",
            AGENT,
            NOW,
            None,
        ),
        "ratio": insert_derivation(
            conn, "AAPL", "ratio", revenue, f"snapshot:{sid}/value", None, 3.5, None, AGENT, NOW
        ),
        "cagr": insert_derivation(
            conn, "AAPL", "cagr", revenue, "fact:AAPL/revenue/2021", 4, 0.05, "percent", AGENT, NOW
        ),
        "scaled": insert_derivation(
            conn, "AAPL", "product", revenue, "number:1000000", None, 2.1e15, None, AGENT, NOW
        ),
        "complement": insert_derivation(
            conn, "AAPL", "difference", "number:1", rate, None, 0.91, None, AGENT, NOW
        ),
        "response": record_response(
            conn, "fmp", "segments", {"symbol": "AAPL"}, "AAPL", 200, payload, None, observed
        ),
        # an answer of the provider gf, stored before spec 2026-11-19 8.10 and read by no rule
        "gf_response": record_response(
            conn, "gf", "summary", {"symbol": "AAPL"}, "AAPL", 200, gf_payload, None, observed
        ),
        "version": policy.version,
        # another company's records, which name nothing for AAPL
        "aal": snapshots["AAL"],
        "their_sensitivity": insert_sensitivity(
            conn, "AAL", snapshots["AAL"], None, "phase", "moat.class", grid, "v", "h", AGENT, NOW
        ),
        "their_finding": add_finding(conn, "AAL", date(2025, 9, 27), "x", source, AGENT, NOW),
    }


@pytest.mark.parametrize(
    ("ref", "source"),
    [
        ("snapshot:{snapshot}/price", "snapshot {snapshot}, the price, priced 30 Oct 2026"),
        ("snapshot:{snapshot}/value", "snapshot {snapshot}, the value a share, priced 30 Oct 2026"),
        (
            "snapshot:{snapshot}/price_to_value",
            "snapshot {snapshot}, price ÷ value, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/levels/fair_low",
            "snapshot {snapshot}, the fair band's low, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/inputs/aggregate_roic",
            "snapshot {snapshot}, the ten-year aggregate ROIC, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/inputs/revenue_ttm",  # an input by its name in words
            "snapshot {snapshot}, the revenue TTM, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/intermediates/belief/rate",
            "snapshot {snapshot}, the belief, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/intermediates/multiples/pe_clean",
            "snapshot {snapshot}, the clean P/E, priced 30 Oct 2026",
        ),
        (  # method 1.10: the forward P/E on the analysts' EPS less the stock-pay charge
            "snapshot:{snapshot}/intermediates/multiples/pe_forward_after_sbc",
            "snapshot {snapshot}, the forward P/E after stock pay, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/intermediates/growth_rates/0",  # an intermediate by its path
            "snapshot {snapshot}, the growth rates 0, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/intermediates/charge/hold_years",
            "snapshot {snapshot}, the years the runway return holds, priced 30 Oct 2026",
        ),
        # the revenue steps the charge read, the consensus's as found and where each came from
        # (spec 2026-11-14 6.3), by the year's step, counted as the bridge labels count them
        (
            "snapshot:{snapshot}/intermediates/charge/revenue_steps/0",
            "snapshot {snapshot}, the revenue step 2 the charge reads, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/intermediates/charge/revenue_steps_found/1",
            "snapshot {snapshot}, the consensus revenue step 3 as found, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/intermediates/charge/revenue_step_source/1",
            (
                "snapshot {snapshot}, the source of the revenue step 3 the charge reads, priced 30 "
                "Oct 2026"
            ),
        ),
        (
            "review:{review}/intermediates/charge/revenue_steps/1",
            "review {review}, the revenue step 3 the charge reads",
        ),
        (
            "snapshot:{snapshot}/intermediates/runway_return/one_year",
            "snapshot {snapshot}, the newest year's marginal return, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/intermediates/runway_return/constant_margin",
            (
                "snapshot {snapshot}, the five-year marginal return at a constant margin, priced "
                "30 Oct 2026"
            ),
        ),
        (
            "snapshot:{snapshot}/intermediates/runway_return/without_goodwill/measure",
            (
                "snapshot {snapshot}, the return on capital without goodwill and intangibles, priced "
                "30 Oct 2026"
            ),
        ),
        ("snapshot:{snapshot}/phase/phase", "snapshot {snapshot}, the phase, priced 30 Oct 2026"),
        (
            "snapshot:{snapshot}/phase/growth_3y",
            "snapshot {snapshot}, the three-year revenue growth, priced 30 Oct 2026",
        ),
        (
            "snapshot:{snapshot}/phase/growth_decile",  # a classifier field by its name
            "snapshot {snapshot}, the classifier's growth decile, priced 30 Oct 2026",
        ),
        ("review:{review}/value", "review {review}, the value a share"),
        ("review:{review}/levels/buy", "review {review}, the buy level"),
        (
            "review:{review}/bridge/1/delta",
            "review {review}, bridge line 1 (belief), the change in the value a share",
        ),
        ("review:{review}/bridge/1/old", "review {review}, bridge line 1 (belief), the old figure"),
        ("review:{review}/bridge/1/new", "review {review}, bridge line 1 (belief), the new figure"),
        ("review:{review}/intermediates/belief/rate", "review {review}, the belief"),
        (  # the one a report cites, on the basis the agent set (method 5.9)
            "review:{review}/intermediates/multiples/pe_forward_after_sbc",
            "review {review}, the forward P/E after stock pay",
        ),
        (
            "review:{review}/intermediates/implied_growth",
            "review {review}, the growth the price needs",
        ),
        (
            "review:{review}/intermediates/growth_rates/0",  # an intermediate by its path
            "review {review}, the growth rates 0",
        ),
        (
            "review:{review}/intermediates/outside_value_per_share",  # written under the override
            "review {review}, the value outside the business",
        ),
        ("secondary:{parts}/value", "secondary valuation {parts}, the value a share"),
        ("secondary:{parts}/firm_value", "secondary valuation {parts}, the firm value"),
        ("secondary:{parts}/levels/trim", "secondary valuation {parts}, the trim level"),
        ("secondary:{parts}/grid/1/2", "secondary valuation {parts}, the grid, row 1 column 2"),
        (
            "secondary:{parts}/parts/1/pv/3",
            "secondary valuation {parts}, part 1, year 3 present value",
        ),
        ("secondary:{parts}/parts/1/fcff/2", "secondary valuation {parts}, part 1, year 2 FCFF"),
        ("secondary:{parts}/parts/1/value", "secondary valuation {parts}, part 1, its value"),
        (
            "secondary:{parts}/parts/1/terminal_growth",
            "secondary valuation {parts}, part 1, the terminal growth",
        ),
        ("secondary:{drivers}/years/3/fcff", "secondary valuation {drivers}, year 3 FCFF"),
        ("secondary:{drivers}/years/1/revenue", "secondary valuation {drivers}, year 1 revenue"),
        (
            "secondary:{drivers}/terminal_pv",
            "secondary valuation {drivers}, the terminal's present value",
        ),
        ("secondary:{drivers}/drivers/tax_rate", "secondary valuation {drivers}, the tax rate"),
        (
            "secondary:{drivers}/drivers/revenue_growth/2",
            "secondary valuation {drivers}, the revenue growth of year 2",
        ),
        ("sensitivity:{sensitivity}/1/2", "sensitivity {sensitivity}, row 1 column 2"),
        ("sensitivity:{sensitivity}/rows/1", "sensitivity {sensitivity}, the belief of row 1"),
        (
            "sensitivity:{sensitivity}/cols/2",
            "sensitivity {sensitivity}, the runway return of column 2",
        ),
        ("fact:AAPL/revenue/2025", "the revenue line of fiscal 2025 on file"),
        ("fact:AAPL/capex/ttm", "the capital spending line of the trailing twelve months on file"),
        ("fact:AAPL/eps_diluted/2024", "the diluted EPS line of fiscal 2024 on file"),
        ("fact:AAPL/eps_diluted/2026-Q3", "the diluted EPS line of Q3 of fiscal 2026 on file"),
        ("table:AAPL/growth/revenue_growth/2025", "the growth table, revenue growth, fiscal 2025"),
        (
            "table:AAPL/cash_flow/fcf_to_net_income/2025",
            "the cash flow table, FCF to net income, fiscal 2025",
        ),
        ("table:AAPL/quality/altman_z/2025", "the quality table, Altman's Z″, fiscal 2025"),
        (
            "table:AAPL/returns/aggregate_roic_ten_year/2025",
            "the returns table, ten-year aggregate ROIC, fiscal 2025",
        ),
        ("estimate:AAPL/2026/eps", "the consensus for fiscal 2026, EPS"),
        ("estimate:AAPL/2026-Q4/analysts_eps", "the consensus for Q4 of fiscal 2026, analysts EPS"),
        ("close:AAPL/2025-11-03", "the close of 3 Nov 2025"),
        ("multiple:AAPL/pe/2026-10-30", "the trailing P/E, 30 Oct 2026"),
        ("multiple:AAPL/pe_forward/avg_10y", "the forward P/E, the ten-year average"),
        ("multiple:AAPL/pe/low_10y", "the trailing P/E, the ten-year low"),
        ("peer:AAPL/ACME/margin", "ACME, margin"),
        ("peer:AAPL/ACME/sales_to_capital", "ACME, sales to capital"),
        ("finding:{finding}", "finding {finding}: 10-K 2025, p. 41"),
        (
            "guidance:{guidance}/midpoint",
            "guidance record {guidance}: EPS for fiscal 2027, the midpoint",
        ),
        ("guidance:{guidance}/low", "guidance record {guidance}: EPS for fiscal 2027, the low"),
        ("guidance:{guidance}/step", "guidance record {guidance}: EPS for fiscal 2027, the step"),
        (
            "derived:{ratio}",
            "derivation {ratio}: the ratio of fact:AAPL/revenue/2025 and snapshot:{snapshot}/value",
        ),
        (
            "derived:{cagr}",
            (
                "derivation {cagr}: the cagr of fact:AAPL/revenue/2025 and fact:AAPL/revenue/2021"
                " over 4 years"
            ),
        ),
        # a fixed number without its prefix, with separators (spec 2026-11-15 7.3)
        (
            "derived:{scaled}",
            "derivation {scaled}: the product of fact:AAPL/revenue/2025 and 1,000,000",
        ),
        (
            "derived:{complement}",
            "derivation {complement}: the difference of 1 and policy:required_return",
        ),
        ("response:{response}/0/revenue", "FMP segments, observed 1 Nov 2026"),
        # a provider with no words reads as stored: the cite still names its answer and day
        (
            "response:{gf_response}/summary/company_data/moat_score",
            "gf summary, observed 1 Nov 2026",
        ),
        ("policy:required_return", "policy required_return, {version}"),
        (" snapshot:{snapshot}/price ", "snapshot {snapshot}, the price, priced 30 Oct 2026"),
        # a ref that names nothing is its own description
        ("nosuchform:1/value", "nosuchform:1/value"),
        ("finding:999", "finding:999"),
        ("sensitivity:999/1/2", "sensitivity:999/1/2"),
        ("sensitivity:{sensitivity}/3/1", "sensitivity:{sensitivity}/3/1"),  # no third row
        ("sensitivity:{sensitivity}/cols/3", "sensitivity:{sensitivity}/cols/3"),  # two columns
        ("secondary:999/value", "secondary:999/value"),
        ("secondary:{parts}/years/1/fcff", "secondary:{parts}/years/1/fcff"),  # the drivers form's
        ("secondary:{drivers}/years/4/fcff", "secondary:{drivers}/years/4/fcff"),  # three years
        ("sensitivity:{their_sensitivity}/1/1", "sensitivity:{their_sensitivity}/1/1"),
        ("finding:{their_finding}", "finding:{their_finding}"),
        ("snapshot:{aal}/price", "snapshot:{aal}/price"),
    ],
)
def test_describe(
    conn: sqlite3.Connection, policy: Policy, described: dict[str, Any], ref: str, source: str
) -> None:
    """Each form's source in words, one sentence for the references list: a date or a name where
    one serves, the record's id where nothing else names it."""
    resolver = Resolver(conn, "AAPL", policy)
    assert resolver.describe(ref.format(**described)) == source.format(**described)
