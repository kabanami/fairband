"""The Valuation tab's read, trial and Save (spec 2026-12-05 valuation tab, 5.7): the calculation of
``valuation``, on the company from any of its tickers (``agents_api.company_of``), answered in
one shape (``valuation.answer_json``) with the page's own ticker's quote, as the company page's
other tabs read it (``company_api``), and, asked under another ticker of the company, at that
ticker's price (ruling R10).

- ``GET /api/companies/{symbol}/page/valuation`` answers the tab on the store as it stands: the
  calculation with no change.
- ``POST /api/companies/{symbol}/valuation/trial`` takes the owner's changes, ``{moat, set,
  reset}``, and answers the same shape with those that pass the rules applied; a refused value
  does not fail the call. A tag set twice, or set and reset, is a 400, "one value for each
  input". A ``set`` item's ``value`` is any JSON value, so the input's rule, not the parser,
  refuses a wrong one.
- ``PUT /api/companies/{symbol}/valuation`` is Save: the changes, ``snapshot``, the id of the
  snapshot the calculation it saves stood on, and ``overrides``, the ids of the overrides it
  stood on, the answer's ``snapshot.overrides`` (without either a 400 that names it, "snapshot:
  Field required" or "overrides: Field required", as the app answers every body its types
  refuse). It is the owner's: an agent's
  call answers 403, "saving a valuation is the owner's" (``OWNERS_SAVE``), as an override's
  write through ``reviews_api`` stays an agent's.

Neither the read nor the trial writes, and neither checks a principal: the page's read and trial
are anyone's, and no MCP tool calls the trial. The trial and Save carry ``X-Fairband-Request: 1``
as every write does (``app``). Each reads in one transaction, so the calculation and the answer
see one store. For a listed-only company the read and the trial answer 409, "<symbol> is listed
only: Fairband has no method for its industry" (``listed_only.require_method``), once the company
is known and before the calculation, whose own checks would answer "set its phase first" (spec
2026-12-30 listed-only companies, 5.6); Save answers it too, at step 1 (5.7).

Save runs the design's seven steps in one transaction that takes the write lock at once, so a
refusal or a failure at any step, after the moat step too, leaves every table and the ledger as
they were:

1. The 403; the body's 400, "one value for each input"; the listed-only company's 409; the
   company's latest snapshot, 404 without one, and 409, "the data moved since the tab
   calculated" (``DATA_MOVED``), where it is not the body's ``snapshot``, a refresh having run
   between the trial and Save, or where the company's applied overrides are not the body's
   ``overrides`` (``valuation.stood_on``), an agent's write or drop or a Save from another tab
   having landed between them with no new snapshot (the final review's I-1): Save would enter a
   figure the tab did not show, and a reset, which names a tag, could drop an override the owner
   never saw. Then the calculation's 409s (``require_current``, ``built_inputs``), and with a
   changed class, 409 while a refresh runs, the moat write's own sentence
   (``moat_api.REFRESH_RUNNING``).
2. The calculation with the changes (``valuation.calculate``). Any set it refuses, or leaves out
   as one the route in force does not read, fails the call: 400 with ``{detail, refused}``, the
   detail the first refusal's sentence and ``refused`` each ``{tag, name, sentence}`` in the
   body's order, the sentence in plain names (a left-out set's the route rule's, "the Mature
   Stable route does not read Long-term growth": the page sends none).
3. A changed class: the owner's moat write (``moat_api.write_class``) with no reason and no made
   review, its ledger row resting on the snapshot Save stood on, and the company valued again;
   the steps after it act on the new snapshot and the overrides then applied. An override applied
   before it and not after it is one the revalue's follow dropped by the system, with its reason.
4. Each reset that names an applied override drops it, "reset by the owner" (``RESET``), with the
   owner's ``override-drop`` row, "<tag> dropped: reset by the owner"; a reset of an input with
   no applied override is no change.
5. Each set is stored as the owner's applied override: the engine's reading of the input on the
   snapshot as its old value (a rate's the setting in force, ``rates.setting_of``), its unit in
   the reporting currency, the reason given or ``""``, no evidence, the lifetime the input's
   (``owner_lifetime``), and for a period-tied one the snapshot's trailing period end as its
   period, else its data date, and that reading as the value it corrected (the plan's ruling 8).
   Its ``override`` row reads "<tag> applied", and ": <the reason's gist>" after it where there is
   one. An applied override on the same tag, the owner's or an agent's, is then dropped,
   "replaced by override <n>", with its ``override-drop`` row, by the rule an agent's write
   follows (``reviews_api.replace_on_tag``).
6. Where the Save's stage, set or reset, moves the row to another route, each override left that
   the new route reads in another meaning than the route before did, a year 3 step stored as an
   earnings growth on Mature Growth put on a revenue route, is dropped by the system, "the
   <route> route reads the input in another meaning" (``valuation.ANOTHER_MEANING``), with its
   ledger row: ``valuation.in_another_meaning`` decides, the rule the trial's ``leftOut`` reads
   (the final review's I-2). Then one recompute (``reviews_api.recompute_review``): the system's
   drops, then the review written as a made review, which the company holds, and each override
   of step 5 cites it. With no change at all this step alone runs, with Review again's ledger
   row (``reviews_api.record_review_again``); on a company with no value, no override applied
   and no review it writes nothing (the plan's ruling 7).
7. The answer is the tab as the store now stands, the calculation with no change, with
   ``dropped``: each override the system dropped in the Save, in the moat step's revalue, then by
   the stage change and then in the recompute, ``{id, tag, name, reason}``, named on the route
   before the Save, the route that read it, as the trial's ``leftOut`` names one.

Every ledger row of Save is the owner's, but the system's drops, and rests on the latest
snapshot, but the moat write's, which rests on the snapshot before it.
"""

import sqlite3
from collections import Counter
from collections.abc import Callable, Sequence
from contextlib import closing
from datetime import datetime
from typing import Any, cast

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from fairband.engine.held import trailing_end_of
from fairband.engine.overrides import (
    RATE_RANGES,
    ROUTE_NAMES,
    TAGS,
    OverrideTag,
    check_input,
    current_reading,
    owner_lifetime,
    unit_in,
)
from fairband.engine.rates import setting_of
from fairband.engine.types import Route, money_of
from fairband.policy import Moat, Policy
from fairband.policy.moat import MoatTable
from fairband.policy.tax import TaxTable
from fairband.refresh.reviews import row_route, system_drop
from fairband.store.db import transaction
from fairband.store.ledger import Writer
from fairband.store.overrides import (
    OverrideRow,
    applied_overrides,
    drop_override,
    insert_override,
    override_row,
    set_review,
)
from fairband.store.refreshes import current_refresh
from fairband.store.reviews import held_row
from fairband.store.snapshots import SnapshotRow, latest_snapshot
from fairband.vendors import page_fmp
from fairband.web.agents_api import WriterOf, company_of, gist
from fairband.web.company_api import _payload, _quote
from fairband.web.listed_only import require_method
from fairband.web.moat_api import REFRESH_RUNNING, write_class
from fairband.web.reports_api import checked_symbol
from fairband.web.reviews_api import (
    recompute_review,
    record_override,
    record_review_again,
    replace_on_tag,
    snapshot_of,
)
from fairband.web.settings_api import effective
from fairband.web.valuation import (
    ANOTHER_MEANING,
    Calculation,
    Changes,
    SetItem,
    answer_json,
    calculate,
    in_another_meaning,
    stood_on,
)
from fairband.web.valuation_words import in_plain_names, name_of

ONE_VALUE = "one value for each input"
OWNERS_SAVE = "saving a valuation is the owner's"
DATA_MOVED = "the data moved since the tab calculated"
RESET = "reset by the owner"  # a reset's drop reason


class TrialItem(BaseModel):
    """One input's value; ``reason`` is Save's alone."""

    model_config = ConfigDict(extra="forbid")

    tag: str
    value: Any
    reason: str = ""


class ChangesBody(BaseModel):
    """The owner's changes, the trial's body and Save's (5.7); ``set``, a Python word, is the
    field's alias."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    moat: Moat | None = None
    sets: list[TrialItem] = Field(default_factory=list, alias="set")
    reset: list[str] = Field(default_factory=list)


class SaveBody(ChangesBody):
    """Save's body: the changes, the id of the snapshot the calculation it saves stood on and the
    ids of the overrides it stood on, the answer's ``snapshot.overrides`` (the final review's
    I-1)."""

    snapshot: int
    overrides: list[int]


def changes_of(body: ChangesBody) -> Changes:
    """The body as the calculation's changes; 400, ``ONE_VALUE``, where a tag is set twice or is
    both set and reset."""
    named = Counter([*(item.tag for item in body.sets), *body.reset])
    if any(count > 1 for count in named.values()):
        raise HTTPException(400, ONE_VALUE)
    return Changes(
        moat=body.moat,
        sets=tuple(SetItem(item.tag, item.value, item.reason) for item in body.sets),
        resets=tuple(body.reset),
    )


def add_valuation_routes(
    app: FastAPI,
    conn_factory: Callable[[], sqlite3.Connection],
    policy: Policy,
    tax: TaxTable,
    moat: MoatTable,
    clock: Callable[[], datetime],
) -> None:
    """Register the tab's read, trial and Save; ``policy`` is the file's, which the user's
    settings overlay, ``tax`` the table the inputs are built with, and ``moat`` the moat table a
    Save's changed class revalues the company on, which ``serve`` also hands every refresh."""

    def shown(
        conn: sqlite3.Connection, page: str, found: Calculation, now: datetime
    ) -> dict[str, Any]:
        """The answer of ``found``, with the quote of the page's own ticker, ``page``; where that
        is another ticker of the company, at its latest snapshot's price (ruling R10), the
        company's where it holds none."""
        own = None if page == found.snapshot.symbol else latest_snapshot(conn, page)
        answer = answer_json(conn, found, now.date(), own)
        quote = page_fmp.head_quote(_payload(_quote(conn, page)))
        return {"symbol": answer["symbol"], "dataDate": answer["dataDate"], "quote": quote} | answer

    def answered(symbol: str, changes: Changes) -> dict[str, Any]:
        """The calculation with ``changes`` on the company of ``symbol``, answered; it writes
        nothing."""
        page = checked_symbol(symbol)
        now = clock()
        with closing(conn_factory()) as conn, transaction(conn):
            company = company_of(conn, page)
            require_method(conn, company)
            found = calculate(conn, company, changes, effective(conn, policy), tax, now)
            return shown(conn, page, found, now)

    @app.get("/api/companies/{symbol}/page/valuation")
    def page_valuation(symbol: str) -> dict[str, Any]:
        """The tab on the store as it stands (module docstring)."""
        return answered(symbol, Changes())

    @app.post("/api/companies/{symbol}/valuation/trial")
    def valuation_trial(symbol: str, body: ChangesBody) -> dict[str, Any]:
        """The tab with the owner's changes, written nowhere (module docstring)."""
        return answered(symbol, changes_of(body))

    @app.put("/api/companies/{symbol}/valuation", response_model=None)
    def save_valuation(
        symbol: str, body: SaveBody, writer: WriterOf
    ) -> dict[str, Any] | JSONResponse:
        """Store the owner's changes and make the review the company holds, in one transaction
        (module docstring)."""
        if writer.principal != "owner":
            raise HTTPException(403, OWNERS_SAVE)
        changes = changes_of(body)
        page = checked_symbol(symbol)
        at = clock()
        with closing(conn_factory()) as conn, transaction(conn, immediate=True):
            company = company_of(conn, page)
            require_method(conn, company)
            snapshot = snapshot_of(conn, company)
            if snapshot.id != body.snapshot:
                raise HTTPException(409, DATA_MOVED)
            if stood_on(applied_overrides(conn, company)) != tuple(sorted(body.overrides)):
                raise HTTPException(409, DATA_MOVED)
            current = effective(conn, policy)
            found = calculate(conn, company, changes, current, tax, at)
            if found.moat_changed and current_refresh(conn) is not None:
                raise HTTPException(409, REFRESH_RUNNING)
            refused = _refusals(found, changes)
            if refused:
                detail = {"detail": refused[0]["sentence"], "refused": refused}
                return JSONResponse(detail, status_code=400)
            before = applied_overrides(conn, company)
            route_before = row_route(before, snapshot.result.phase.phase)
            if found.moat_changed:
                assert changes.moat is not None  # a changed class is one the body names
                write_class(
                    conn,
                    company,
                    changes.moat,
                    writer,
                    None,
                    None,
                    at,
                    snapshot,
                    current,
                    tax,
                    moat,
                    clock,
                    made=False,
                )
                snapshot = snapshot_of(conn, company)
            applied = applied_overrides(conn, company)
            dropped = _dropped_since(conn, before, applied)  # by the moat step's revalue
            reset = [o for o in applied if o.tag in changes.resets]
            for row in reset:
                drop_override(conn, row.id, RESET, at)
                summary = f"{row.tag} dropped: {RESET}"
                record_override(
                    conn, writer, at, "override-drop", company, row.id, snapshot, summary
                )
            stored = [
                _store(conn, writer, at, company, snapshot, current, item, applied)
                for item in changes.sets
            ]
            dropped += _drop_in_another_meaning(conn, company, route_before, stored, snapshot, at)
            holds = held_row(conn, company) is not None
            review_id, recomputed = recompute_review(conn, company, snapshot, current, tax, clock)
            dropped += recomputed
            if stored:
                # each was judged on the route the row now takes, so the recompute keeps it
                assert review_id is not None
                for override_id in stored:
                    set_review(conn, override_id, review_id)
            elif not found.moat_changed and not reset and (review_id is not None or holds):
                # no change: Review again, which writes nothing where there is nothing to review
                record_review_again(conn, writer, at, company, snapshot.id, review_id)
            after = calculate(conn, company, Changes(), current, tax, at)
            # each named on the route before the Save, the one that read it, as ``leftOut`` is
            dropped_json = [
                {"id": o.id, "tag": o.tag, "name": name_of(o.tag, route_before), "reason": why}
                for o, why in dropped
            ]
            return shown(conn, page, after, at) | {"dropped": dropped_json}


def _dropped_since(
    conn: sqlite3.Connection, before: Sequence[OverrideRow], applied: Sequence[OverrideRow]
) -> list[tuple[OverrideRow, str]]:
    """The overrides applied ``before`` the moat step that are no longer among ``applied``: those
    its revalue's follow dropped by the system (``refresh.reviews``), each with its stored drop
    reason; none without a moat step."""
    left = {o.id for o in applied}
    gone = []
    for o in before:
        if o.id not in left:
            row = override_row(conn, o.id)
            assert row is not None and row.drop_reason is not None  # dropped, never deleted
            gone.append((row, row.drop_reason))
    return gone


def _drop_in_another_meaning(
    conn: sqlite3.Connection,
    company: str,
    route_before: Route | None,
    stored: Sequence[int],
    snapshot: SnapshotRow,
    at: datetime,
) -> list[tuple[OverrideRow, str]]:
    """Drop, by the system, each applied override of ``company`` the Save's stage change ends
    (``valuation.in_another_meaning``, which the trial reads too): one the route the row now takes
    reads in another meaning than ``route_before``, the route in force before the Save, did, the
    overrides ``stored`` by the Save's sets aside, each with its ledger row resting on
    ``snapshot`` and the reason ``ANOTHER_MEANING`` naming the new route (module docstring, step
    6); the overrides so dropped, each with the reason."""
    applied = applied_overrides(conn, company)
    route = row_route(applied, snapshot.result.phase.phase)
    others = [o for o in applied if o.id not in stored]
    ended = in_another_meaning(others, route_before, route)
    if route is None or not ended:
        return []
    reason = ANOTHER_MEANING.format(route=ROUTE_NAMES[route])
    for override in ended:
        system_drop(conn, override, reason, snapshot.id, at)
    return [(o, reason) for o in ended]


def _refusals(found: Calculation, changes: Changes) -> list[dict[str, Any]]:
    """Each set of ``changes`` the calculation refused, with the rule's sentence in plain names,
    or left out as one the route in force does not read, with the route rule's sentence in plain
    names; in the body's order."""
    judged = dict(found.refused)
    out = []
    for item in changes.sets:
        if item.tag in judged:
            sentence = judged[item.tag]
        elif item.tag in found.left_out and found.route is not None:
            value = cast(float | str, item.value)
            _, rule = check_input(item.tag, value, found.route, found.policy, principal="owner")
            sentence = in_plain_names(rule, found.route)
        else:
            continue
        out.append({"tag": item.tag, "name": name_of(item.tag, found.route), "sentence": sentence})
    return out


def _store(
    conn: sqlite3.Connection,
    writer: Writer,
    at: datetime,
    company: str,
    snapshot: SnapshotRow,
    current: Policy,
    item: SetItem,
    applied: Sequence[OverrideRow],
) -> int:
    """Store ``item``, a set the rules passed, as the owner's applied override on ``snapshot``,
    with its ``override`` row, then drop the override among ``applied`` on its tag, "replaced by
    override <n>", with its ``override-drop`` row (module docstring, step 5); the new override's
    id."""
    tag = cast(OverrideTag, item.tag)
    result = snapshot.result
    old = setting_of(current, tag) if tag in RATE_RANGES else current_reading(result, tag)
    lifetime = owner_lifetime(tag)
    tied = lifetime == "period-tied"
    end = trailing_end_of(result)
    period = (snapshot.data_date if end is None else end).isoformat() if tied else None
    reason = item.reason if item.reason.strip() else ""
    override_id = insert_override(
        conn,
        company,
        tag,
        old,
        cast(float | str, item.value),
        unit_in(TAGS[tag].unit, money_of(result)[1]),
        reason,
        [],
        lifetime,
        period,
        old if tied else None,
        snapshot.id,
        writer,
        at,
        "applied",
        "",
    )
    summary = f"{tag} applied" if not reason else f"{tag} applied: {gist(reason)}"
    record_override(conn, writer, at, "override", company, override_id, snapshot, summary)
    replace_on_tag(conn, writer, at, company, tag, override_id, applied, snapshot)
    return override_id
