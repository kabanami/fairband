"""The agents' records of the company detail and the research read (spec 2026-11-06 Tier 2, 16,
18.2 and 18.3).

``agent_records`` gives the company detail (``GET /api/companies/{symbol}``) the agents' records
that the drawer and the company page read, on the company's latest snapshot by the screen's rule
(``rows.counts_on``: a record counts on the snapshot it rests on or on a later one that reprices
it), each ``None`` without one:

- ``review``: the current review when it counts, ``{id, value, levels, priceToValue,
  designation, refusal, bridge, overrideCount, mechanical, flags}``; ``levels`` ``{buy, fairLow,
  fairHigh, trim}`` (``None`` on a refusal); price ÷ value and its word read as the secondary's
  are (below), so a refused row's drawer can draw a valued review's band against today's price;
  ``mechanical`` the value the bridge starts from; ``flags`` the review's own flags, ``{code,
  word, sentence}`` each, as the screen's row reads them where the review fills it (spec
  2026-11-13 8a), ``None`` on a refusal, which fills no row. Each bridge line is the stored step,
  ``{overrideId, tag, old, new, delta, refusal}``, with the input's label in a reader's words
  (``overrides.LABELS``), its unit (``overrides.TAGS``) in the review's reporting currency
  (``overrides.unit_in``: ``SEK a share`` for a money input of a row in SEK, spec 2026-11-10 7.3)
  and the override's reason and writer.
- ``secondary``: the newest secondary valuation when it counts, ``{id, form, valuePerShare,
  levels, priceToValue, designation, parts, drivers, createdAt, principal, actor}``: price ÷ value
  and its word at the latest snapshot's price on the effective policy's edges, as the snapshot's
  own are computed (``rows.standing``, as the screen's row reads it), ``None`` without levels or a
  positive price, so a refused row's drawer can draw the secondary's band against today's price;
  ``parts`` and ``drivers`` as the secondary read serves them (``reviews_api.secondary_json``), the
  parts form's parts with their values, or the drivers form's drivers.
- ``report``: the latest published report, ``{id, mode, stance, revision, createdAt, principal,
  actor, expired, summary, references}``, wherever it rests: ``expired`` when the window of its
  snapshot ended before today (``rows.window_ended``), ``summary`` its first section as submitted
  (``{heading, parts}``, the cites included) and ``references`` the refs that section cites, each
  with its number in the whole report's list (``render.references``), so a number there matches
  the report's own, as the Research tab numbers it. The MCP ``company`` tool carries the summary;
  no page draws it since the drawer's Summary left (the company page's design, 11), and the
  company page reads the rest.
- ``item``: the company's open work item, ``{id, state, mode, claimedBy, createdAt, launch}``,
  ``createdAt`` the time it was posted and ``launch`` its newest launch as
  ``GET /api/launches/{id}`` answers it (``launch_api.launch_json``, read at the time the detail
  is read), ``None`` without one (spec 2026-11-16 agent launch, 9).

Beside them it gives ``priceNeeds`` (``method.md`` 4.11): the sentences on what the price needs
when it is well above the value the meter draws, the review's when the review counts and has a
value, else the snapshot's; ``None`` otherwise. And ``moat`` (the company page's design, 7.2), the
moat class in force (method 4.9), ``"Wide"``, ``"Narrow"`` or ``"None"``: the class of the
company's row of the moat table, on a refused snapshot too, ``None`` without a row (spec 2026-11-19
8.6). Every write of a class values the company again, so a valued snapshot holds the row's class;
a snapshot refused before its route holds none, and the row still has one. And ``phase`` (spec
2026-11-23 refresh experience, 4.4), the engine's name of the phase the screen's row shows, which
the heads of the drawer and of the company page draw: the review's result's when the review has a
value, else the snapshot's (``rows.shown_phase``), ``None`` without one. The detail's ``result``
stays the snapshot's, with the classifier's phase, which the Research tab's evidence reads.

For a listed-only company (``store.companies.is_listed_only``) the detail reads none of its
review, its secondary valuation, its report and its moat class, as the Screen's row reads none
(spec 2026-12-30 listed-only companies, 5.7 and 5.8): they stay on file, unread while it is listed
only, and show again if it returns. The research read below stays open and answers its records as
any company's.

``GET /api/companies/{symbol}/research`` answers the company's research records (18.3,
``research_records``), which the drawer's Details listed until it left (the company page's design,
11) and the Research tab's read carries in its ``records`` (``company_api``; the Research tab's
design, 8.1), each record as its own read serves it: ``overrides``, ``guidance``,
``killCriteria``, ``newsItems``, ``notes`` and ``findings`` newest first, a finding, a guidance
record and a kill criterion's threshold with the currency of its money (``agents_api.money_json``;
spec 2026-11-15 8.1, 9.1); ``judgments``, the latest report's, in the order the agent gave them;
and ``ledger``, the company's twenty newest rows, newest first. A company with no snapshot is a
404, "no snapshot for <symbol>", as the detail answers; a symbol that is not one a 400. The read
takes any ticker of the company (spec 2026-12-02 share classes, 5.10): it reads the ticker as its
company's main ticker (``agents_api.company_of``) before anything else, and the snapshot it asks
for and its refusal are the main ticker's.
"""

import sqlite3
from collections.abc import Callable, Mapping
from contextlib import closing
from dataclasses import asdict
from datetime import date, datetime
from typing import Any

from fastapi import FastAPI, HTTPException

from fairband.engine.levels import Standing, moat_of
from fairband.engine.overrides import LABELS, TAGS, unit_in
from fairband.engine.price_needs import price_needs
from fairband.engine.rates import required_return_of
from fairband.engine.types import money_of
from fairband.policy import Moat, Policy
from fairband.policy.tax import TaxTable
from fairband.reports.render import references
from fairband.store.currency import reporting_currency
from fairband.store.guidance import guidance_for
from fairband.store.inbox import WorkItem, open_item
from fairband.store.launches import newest_launch
from fairband.store.ledger import entries
from fairband.store.moat import moat_row
from fairband.store.overrides import OverrideRow, overrides_for
from fairband.store.reports import ReportRow, latest_judgments, latest_report
from fairband.store.research import findings_for, kill_criteria_for, news_items_for, notes_for
from fairband.store.reviews import HeldRow, ReviewRow, held_row, latest_review
from fairband.store.secondary import SecondaryRow, latest_secondary
from fairband.store.snapshots import SnapshotRow, latest_snapshot, snapshot_rows
from fairband.web.agents_api import company_of, criterion_json, finding_json, record_json
from fairband.web.guidance_api import guidance_json
from fairband.web.launch_api import launch_json
from fairband.web.reviews_api import secondary_json
from fairband.web.rows import (
    counts_on,
    held_block,
    record_standing,
    rested_on,
    secondary_block,
    secondary_made_on,
    shown_phase,
    window_ended,
)

LEDGER_ROWS = 20  # the company's newest ledger rows the research read answers
# Each input's bridge label and unit by its tag as a stored bridge line names it.
_LABELS: dict[str, str] = {tag: label for tag, label in LABELS.items()}
_UNITS: dict[str, str] = {tag: spec.unit for tag, spec in TAGS.items()}


def agent_records(
    conn: sqlite3.Connection,
    snapshot: SnapshotRow,
    today: date,
    policy: Policy,
    tax: TaxTable,
    now: datetime,
    listed_only: bool = False,
) -> dict[str, Any]:
    """The detail's ``review``, ``priceNeeds``, ``moat``, ``phase``, ``secondary``, ``report`` and
    ``item`` (module docstring) on the company's latest ``snapshot``; ``policy`` is the effective
    one and ``tax`` the statements' table, by which the summary's references read their sources;
    ``today`` is the day the report's window is judged on and ``now`` the time the item's launch
    is read at. For a company ``listed_only``, its review, its secondary valuation, its report and
    its row of the moat table are not read: ``review``, ``secondary``, ``report`` and ``moat`` are
    ``None``, and ``priceNeeds`` and ``phase`` the snapshot's, as for a company with none. The
    records stay on file, unread while it is listed only (spec 2026-12-30 listed-only companies,
    5.7 and 5.8)."""
    symbol = snapshot.symbol
    review = None if listed_only else latest_review(conn, symbol)
    secondary = None if listed_only else latest_secondary(conn, symbol)
    report = None if listed_only else latest_report(conn, symbol)
    cited = snapshot_rows(conn, rested_on(snapshot, review, secondary, report))
    item = open_item(conn, symbol)
    table_moat = None if listed_only else _moat(conn, symbol)
    counted = review  # the review the company holds, whatever snapshot its copy stands on
    # A secondary valuation made where the route refused holds (spec 2026-11-23 held reviewed
    # value, 5.9), with its state. One made on a valued snapshot, from before the secondary route
    # refused such a call, is served while it counts on the latest snapshot, as before.
    made_on = secondary_made_on(snapshot, cited, secondary)
    shown = secondary is not None and (made_on is not None or counts_on(snapshot, cited, secondary))
    return {
        "review": (
            None
            if counted is None
            else _review(
                counted,
                {o.id: o for o in overrides_for(conn, symbol)},
                snapshot.price,
                policy,
                table_moat,
                held_row(conn, symbol),
                today,
            )
        ),
        "priceNeeds": _price_needs(snapshot, counted, policy, table_moat),
        "moat": table_moat,
        "phase": shown_phase(snapshot, counted),
        "secondary": (
            None
            if secondary is None or not shown
            else _secondary(secondary, snapshot.price, policy, table_moat)
            | {
                "held": (
                    None if made_on is None else secondary_block(made_on, snapshot, policy, today)
                )
            }
        ),
        "report": (
            None
            if report is None
            else _report(conn, report, window_ended(snapshot, cited, report, today), policy, tax)
        ),
        "item": None if item is None else _item(conn, item, now),
    }


def _item(conn: sqlite3.Connection, item: WorkItem, now: datetime) -> dict[str, Any]:
    """The open work item, with its newest launch read at ``now``, ``None`` without one."""
    newest = newest_launch(conn, item.id)
    return {
        "id": item.id,
        "state": item.state,
        "mode": item.mode,
        "claimedBy": item.claimed_by,
        "createdAt": item.posted_at.isoformat(),
        "launch": None if newest is None else launch_json(newest, item, now),
    }


def add_research_routes(app: FastAPI, conn_factory: Callable[[], sqlite3.Connection]) -> None:
    """Register the research read."""

    @app.get("/api/companies/{symbol}/research")
    def research(symbol: str) -> dict[str, Any]:
        """The company's research records (module docstring)."""
        with closing(conn_factory()) as conn:
            try:
                company = company_of(conn, symbol)
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from None
            if latest_snapshot(conn, company) is None:
                raise HTTPException(404, f"no snapshot for {company}")
            return research_records(conn, company)


def research_records(conn: sqlite3.Connection, company: str) -> dict[str, Any]:
    """The research read's eight lists of ``company``, a symbol in the store's form (module
    docstring)."""
    reporting = reporting_currency(conn, company)
    return {
        "overrides": [record_json(o) for o in overrides_for(conn, company)],
        "guidance": [guidance_json(g, reporting) for g in guidance_for(conn, company)],
        "judgments": [record_json(j) for j in latest_judgments(conn, company)],
        "killCriteria": [criterion_json(k, reporting) for k in kill_criteria_for(conn, company)],
        "newsItems": [record_json(n) for n in news_items_for(conn, company)],
        "notes": [record_json(n) for n in notes_for(conn, company)],
        "findings": [finding_json(f, reporting) for f in findings_for(conn, company)],
        "ledger": [record_json(e) for e in entries(conn, company, LEDGER_ROWS)],
    }


def _served(found: Standing | None) -> tuple[dict[str, float] | None, float | None, str | None]:
    """A record's standing as the detail serves it: its levels ``{buy, fairLow, fairHigh, trim}``,
    price ÷ value and the word; ``None`` for each without one."""
    if found is None:
        return None, None, None
    levels = found.levels
    served = {
        "buy": levels.buy,
        "fairLow": levels.fair_low,
        "fairHigh": levels.fair_high,
        "trim": levels.trim,
    }
    return served, found.price_to_value, found.designation


def _price_needs(
    snapshot: SnapshotRow, review: ReviewRow | None, policy: Policy, table_moat: Moat | None
) -> str | None:
    """What the price needs (``engine.price_needs``, ``method.md`` 4.11) of the value the meter
    draws: the counted ``review``'s when it has a value, read from the review's own result at
    its word at the latest snapshot's price, else the snapshot's; each with the required return
    its own result read (``rates.required_return_of``), a company's own hurdle rate where the
    review was valued under one, so a row charged at r in every year gives that reason. Each
    word is the one the row shows, read on ``policy`` (``rows.record_standing``). ``None`` for a
    held review whose copy took the plain move (``refresh.held``; its result holds
    ``held_as_made``): its figures that follow the price are as made, solved at an older price,
    and no sentence of the mechanical value stands in for the reviewed one."""
    if review is not None and review.value is not None:
        reviewed = review.result
        if "held_as_made" in reviewed.intermediates:
            return None
        moat = moat_of(reviewed) or table_moat
        _, _, word = _served(record_standing(review.value, moat, snapshot.price, policy, review))
        hurdle = required_return_of(reviewed)
        return price_needs(reviewed.route, reviewed.intermediates, word, hurdle)
    result = snapshot.result
    own = record_standing(snapshot.value, moat_of(result), snapshot.price, policy, snapshot)
    word = None if own is None else own.designation
    return price_needs(result.route, result.intermediates, word, required_return_of(result))


def _moat(conn: sqlite3.Connection, symbol: str) -> Moat | None:
    """The moat class in force (module docstring): the class of the company's row of the moat
    table, ``None`` without a row."""
    row = moat_row(conn, symbol)
    return None if row is None else row.moat


def _review(
    review: ReviewRow,
    overrides: Mapping[int, OverrideRow],
    price: float | None,
    policy: Policy,
    table_moat: Moat | None,
    held: HeldRow | None,
    today: date,
) -> dict[str, Any]:
    """The review, its levels and its designation at ``price``, the latest snapshot's, on
    ``policy`` and its own moat class (``rows.record_standing``, which the screen's row reads
    too, so the drawer and the row say one word), its flags when it has a value, and ``held``,
    the state of the review the company holds on ``today`` (``rows.held_block``, from ``held``,
    the company's stored facts)."""
    moat = moat_of(review.result) or table_moat
    levels, ratio, word = _served(record_standing(review.value, moat, price, policy, review))
    flags = None if review.value is None else [asdict(f) for f in review.result.flags]
    return {
        "id": review.id,
        "value": review.value,
        "levels": levels,
        "priceToValue": ratio,
        "designation": word,
        "refusal": review.refusal,
        "bridge": bridge_lines(review, overrides),
        "overrideCount": len(review.override_ids),
        "mechanical": review.mechanical_value,
        "flags": flags,
        "held": held_block(review, held, policy, today),
    }


def bridge_lines(review: ReviewRow, overrides: Mapping[int, OverrideRow]) -> list[dict[str, Any]]:
    """The review's bridge lines as the detail serves them (module docstring), each with its
    override of ``overrides``, the company's by id, in the review's reporting currency; the
    Research tab's read gives its reviews' lines so too (``company_api``)."""
    currency = money_of(review.result)[1]
    return [_line(line, overrides.get(line["override_id"]), currency) for line in review.bridge]


def _line(line: Mapping[str, Any], override: OverrideRow | None, currency: str) -> dict[str, Any]:
    """A bridge line with its input's label, its unit in the review's ``currency`` and its
    override's reason and writer."""
    tag = str(line["tag"])
    unit = _UNITS.get(tag)
    return {
        "overrideId": line["override_id"],
        "tag": tag,
        "label": _LABELS.get(tag, tag),
        "old": line["old"],
        "new": line["new"],
        "unit": None if unit is None else unit_in(unit, currency),
        "delta": line["delta"],
        "refusal": line["refusal"],
        "reason": None if override is None else override.reason,
        "principal": None if override is None else override.principal,
        "actor": None if override is None else override.actor,
    }


def _secondary(
    secondary: SecondaryRow, price: float | None, policy: Policy, table_moat: Moat | None
) -> dict[str, Any]:
    """The secondary valuation, its levels and its designation at ``price``, the latest
    snapshot's, on ``policy`` and the company's class in the moat table."""
    value = secondary.value_per_share
    levels, ratio, word = _served(record_standing(value, table_moat, price, policy, secondary))
    served = secondary_json(secondary)
    return {
        "id": secondary.id,
        "form": secondary.form,
        "valuePerShare": value,
        "levels": levels,
        "priceToValue": ratio,
        "designation": word,
        "parts": served["parts"],
        "drivers": served["drivers"],
        "createdAt": secondary.created_at.isoformat(),
        "principal": secondary.principal,
        "actor": secondary.actor,
    }


def _report(
    conn: sqlite3.Connection, report: ReportRow, expired: bool, policy: Policy, tax: TaxTable
) -> dict[str, Any]:
    first = report.sections[0] if report.sections else {}
    return {
        "id": report.id,
        "mode": report.mode,
        "stance": report.stance,
        "revision": report.revision,
        "createdAt": report.created_at.isoformat(),
        "principal": report.principal,
        "actor": report.actor,
        "expired": expired,
        "summary": {"heading": first.get("heading"), "parts": list(first.get("parts", []))},
        "references": references(conn, report, policy, tax, section=1),
    }
