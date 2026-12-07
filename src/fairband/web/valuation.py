"""The Valuation tab's calculation and its answer (spec 2026-12-05 valuation tab, 5.7 and 5.8): the
company's review on the store as it stands, with the owner's changes, a trial's, put in where they
pass the rules. It writes nothing; the read is the calculation with no change.

``calculate`` runs the design's four steps:

1. The company's latest snapshot, 404 without one; ``reviews_api.require_current``'s 409s; the
   inputs as ``reviews_api.built_inputs`` builds them, with its 409 where the store moved.
2. A class other than the one in force: the inputs with that class, judged and cited to the
   owner as of the day, as the moat write's revalue would read them, and the engine's result on
   them is the calculation's mechanical result; else the snapshot's result is.
3. The overrides: the store's applied ones on the snapshot's share basis
   (``refresh.reviews.engine_overrides``), less the resets, each ``set`` judged by the owner's
   rules (``check_override`` with the principal ``owner``) on the route in force and, where it
   passes, put in the place of the one on its tag, with no id, as of ``now``. The route in force
   is the one of this call's stage where it sets one, else the row's (``judged_route``). A set
   the rules refuse is named with its sentence in plain names; a set of an input the route in
   force does not read is not judged and is left out. Then the pair: where the terminal growth
   in force is not below the hurdle rate in force, each rate this call set leaves, the store's
   own back in its place, refused with ``PAIR``. Then the store's overrides the route in force
   does not read leave too, named as left out: a recompute would drop them (method 14.6). Then,
   where this call's stage, set or reset, moves the row to another route, the store's overrides
   the new route reads in another meaning than the route before did leave too, named as left out
   (``in_another_meaning``; the final review's I-2): Save drops them the same way.
4. ``review_company`` on the inputs, from the mechanical result, under the overrides left.

The calculation holds ``overrides``, the ids, sorted, of the company's overrides the store held
applied when it read them, those the route in force leaves out and those the changes reset among
them (``stood_on``): the answer carries them, and Save stands on them as it stands on the snapshot
(the final review's I-1).

The calculation also holds ``staged``, the engine's result under the stage in force alone where
its route is not the mechanical one: the answer reads on it Fairband's figure of an input the
mechanical route does not read, or reads in another meaning, its plain name on the two routes not
the same (a consensus step, the earnings growth on Mature Growth and the revenue growth on a
revenue route; 5.8 and ruling R5).

``answer_json`` gives the design's answer (5.8) in the shape the routes send
(``valuation_api``), every key camelCase, a date or a time as ISO text: the company and its
snapshot, with the overrides the calculation stood on, the stage, the moat class in force, the
inputs of the route in force in the page's order (``valuation_words.ROWS``), the value and its
levels on the class in force at the snapshot's price, the bridge, the steps of the review's result
(``steps_json``; ``engine.steps.steps_of``), the result's flags, the held review, the overrides the
system dropped since it was made, and the refused and left-out changes. A result carries steps
where it holds its route's years (spec 2026-12-07 valuation tab part 2, 5.1): a Mature Growth or
Mature Stable result that values; a revenue-growth or Decline result, valued or refused for its
value, whose record says which (``valued``); and a Start-up result, what its price needs. A result
refused before its arithmetic carries none. The route adds ``quote``,
the page's own ticker's. Asked under another ticker of the company, a linked share class, the
price, its date, and price ÷ value with its word are that ticker's: at its latest snapshot's
price, as the Screen's row of that ticker reads them (ruling R10); the snapshot's id, the symbol,
the values and the levels stay the company's. One input follows a rate, the runway return under
an owner's rate (5.5, 5.8 and ruling R6): its row reads ``follows`` where no override is in force
on it, a rate override is, and its figure in force is a number, the review reading it, other than
Fairband's figure. No other row follows.
"""

import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime
from typing import Any, cast

from fairband.engine.levels import moat_of, standing_for
from fairband.engine.overrides import (
    NO_BOUND,
    PHASES,
    RATE_RANGES,
    ROUTE_NAMES,
    TAGS,
    Override,
    OverrideTag,
    check_override,
    current_reading,
    owner_lifetime,
    range_in,
    route_of,
    unit_in,
)
from fairband.engine.rates import pair_holds, setting_of
from fairband.engine.review import Review, review_company
from fairband.engine.route import value_company
from fairband.engine.steps import steps_of
from fairband.engine.types import Phase, Provenance, Route, ValuationResult, money_of
from fairband.policy import Moat, Policy
from fairband.policy.tax import TaxTable
from fairband.refresh.reviews import engine_overrides, off_route, row_route
from fairband.store.moat import moat_row
from fairband.store.overrides import OverrideRow, applied_overrides, override_row
from fairband.store.reviews import held_row, latest_review
from fairband.store.snapshots import SnapshotRow
from fairband.web.reviews_api import (
    _camel_keys,
    built_inputs,
    judged_route,
    require_current,
    snapshot_of,
)
from fairband.web.valuation_words import (
    LINES,
    PAIR,
    RARE,
    ROWS,
    group_title,
    in_plain_names,
    name_of,
)

_MOATS: tuple[Moat, ...] = ("None", "Narrow", "Wide")
_LEVELS = ("buy", "fairLow", "fairHigh", "trim")
_FOLLOWS = "return.runway"  # the one input that follows a rate (module docstring)
# The system's drop reason of an override a stage change on the tab ends (``in_another_meaning``),
# the route named as the route drop names it (``refresh.reviews.OFF_ROUTE``).
ANOTHER_MEANING = "the {route} route reads the input in another meaning"


@dataclass(frozen=True)
class SetItem:
    tag: str
    value: object  # judged by the rules: a number, a word, or what the body held
    reason: str = ""


@dataclass(frozen=True)
class Changes:
    moat: Moat | None = None
    sets: tuple[SetItem, ...] = ()
    resets: tuple[str, ...] = ()


@dataclass(frozen=True)
class Calculation:
    snapshot: SnapshotRow
    policy: Policy
    route: Route | None  # the route in force, None for an unclassified row
    mechanical: ValuationResult  # under the class in force
    review: Review
    in_force: Mapping[str, Override]  # the overrides the review ran on, by tag
    stored: Mapping[str, OverrideRow]  # the store's applied rows among them, by tag
    refused: tuple[tuple[str, str], ...]  # (tag, the sentence in plain names)
    left_out: tuple[str, ...]  # tags the route in force does not read
    moat: Moat | None  # the class in force
    moat_changed: bool
    staged: ValuationResult  # under the stage in force alone (module docstring)
    overrides: tuple[int, ...]  # the store's applied overrides it stood on (``stood_on``)


def stood_on(applied: Sequence[OverrideRow]) -> tuple[int, ...]:
    """The ids, sorted, of ``applied``, a company's overrides the store holds applied: the set a
    calculation stands on beside its snapshot, which Save checks (the final review's I-1).
    Sorted, so two equal sets compare equal."""
    return tuple(sorted(o.id for o in applied))


def in_another_meaning(
    rows: Sequence[OverrideRow], before: Route | None, after: Route | None
) -> list[OverrideRow]:
    """The ``rows``, stored overrides, that a stage change on the tab ends (the final review's
    I-2): where ``before``, the route in force on the store as it stands, and ``after``, the route
    in force under the tab's changes, are two routes, each row ``after`` reads under another plain
    name than ``before`` reads it by (``name_of``), a consensus step, the earnings growth on Mature
    Growth and the revenue growth on a revenue route. The trial leaves them out and Save drops
    them, with ``ANOTHER_MEANING``, so the two agree. None where either route is ``None``, an
    unclassified row's, whose meaning is not known; and none that ``after`` does not read, which
    the route drop ends. A row the changes set is not among ``rows``: the owner's figure is in the
    new meaning and replaces it."""
    if before is None or after is None or before == after:
        return []
    return [
        o
        for o in rows
        if after in TAGS[cast(OverrideTag, o.tag)].routes
        and name_of(o.tag, before) != name_of(o.tag, after)
    ]


def calculate(
    conn: sqlite3.Connection,
    symbol: str,
    changes: Changes,
    policy: Policy,
    tax: TaxTable,
    now: datetime,
) -> Calculation:
    """The design's 5.7 "The calculation" for ``symbol``, a main ticker, under ``policy``, the
    effective one. It writes nothing. Its 404 and 409s are the ones of step 1."""
    today = now.date()
    snapshot = snapshot_of(conn, symbol)
    require_current(policy, snapshot)
    inputs, deciles = built_inputs(conn, snapshot, policy, tax, today)
    moat_changed = changes.moat is not None and changes.moat != inputs.moat_class
    if changes.moat is not None and moat_changed:
        owner = Provenance("owner", today, None, now)
        inputs = replace(
            inputs,
            moat_class=changes.moat,
            moat_judged=True,
            provenance=inputs.provenance | {"moat_class": owner},
            notes=inputs.notes | {"moat_class": changes.moat},
        )
        mechanical = value_company(inputs, deciles, policy, today)
    else:
        mechanical = snapshot.result

    resets = set(changes.resets)
    applied = applied_overrides(conn, symbol)
    kept = [o for o in applied if o.tag not in resets]
    base: dict[str, Override] = {
        o.tag: o for o in engine_overrides(conn, symbol, kept, snapshot.id)
    }
    base_rows: dict[str, OverrideRow] = {o.tag: o for o in kept}
    in_force: dict[str, Override] = dict(base)
    stored: dict[str, OverrideRow] = dict(base_rows)
    phase = next((s.value for s in changes.sets if s.tag == "phase"), None)
    classified = snapshot.result.phase.phase
    route = route_of(cast(Phase, phase)) if phase in PHASES else row_route(kept, classified)
    fx_rate, currency = money_of(snapshot.result)
    refused: list[tuple[str, str]] = []
    left_out: list[str] = []
    set_here: list[str] = []
    for item in changes.sets:
        if (
            route is not None
            and item.tag in TAGS
            and item.tag != "phase"
            and route not in TAGS[cast(OverrideTag, item.tag)].routes
        ):
            left_out.append(item.tag)
            continue
        judged = judged_route(item.tag, kept, snapshot, phase)
        if isinstance(judged, tuple):
            refused.append((item.tag, in_plain_names(judged[1], route)))
            continue
        lifetime = owner_lifetime(item.tag) if item.tag in TAGS else "lasting"
        value = cast(float | str, item.value)
        state, message = check_override(
            item.tag,
            value,
            judged,
            policy,
            (),
            lifetime,
            None,
            fx_rate=fx_rate,
            currency=currency,
            principal="owner",
        )
        if state != "applied":
            refused.append((item.tag, in_plain_names(message, route)))
            continue
        tag = cast(OverrideTag, item.tag)
        in_force[tag] = Override(None, tag, value, "owner", None, now, item.reason)
        stored.pop(tag, None)
        set_here.append(tag)

    if not pair_holds(policy, cast(Mapping[OverrideTag, Override], in_force)):
        for tag in [t for t in set_here if t in RATE_RANGES]:
            del in_force[tag]
            if tag in base:
                in_force[tag], stored[tag] = base[tag], base_rows[tag]
            refused.append((tag, PAIR))

    for row in off_route(route, list(stored.values())):
        del in_force[row.tag], stored[row.tag]
        if row.tag not in left_out:
            left_out.append(row.tag)
    store_route = row_route(applied, classified)
    for row in in_another_meaning(list(stored.values()), store_route, route):
        del in_force[row.tag], stored[row.tag]
        left_out.append(row.tag)

    review = review_company(inputs, deciles, policy, today, list(in_force.values()), mechanical)
    staged = mechanical
    stage = in_force.get("phase")
    if stage is not None and route is not None and route != row_route([], classified):
        staged = value_company(inputs, deciles, policy, today, {"phase": stage})
    return Calculation(
        snapshot=snapshot,
        policy=policy,
        route=route,
        mechanical=mechanical,
        review=review,
        in_force=in_force,
        stored=stored,
        refused=tuple(refused),
        left_out=tuple(left_out),
        moat=changes.moat if moat_changed else inputs.moat_class,
        moat_changed=moat_changed,
        staged=staged,
        overrides=stood_on(applied),
    )


def answer_json(
    conn: sqlite3.Connection, found: Calculation, today: date, priced: SnapshotRow | None = None
) -> dict[str, Any]:
    """The design's 5.8, in the shape of the module docstring; ``today`` the day a changed class
    is the owner's as of; ``priced`` the latest snapshot of the page's own ticker where it is
    another ticker of the company, whose price and date the answer reads (ruling R10), else
    ``None``, the company's snapshot's."""
    snapshot, review = found.snapshot, found.review
    at = snapshot if priced is None else priced
    fx_rate, currency = money_of(snapshot.result)
    applied = applied_overrides(conn, snapshot.symbol)
    store_route = row_route(applied, snapshot.result.phase.phase)
    return {
        "symbol": snapshot.symbol,
        "dataDate": snapshot.data_date.isoformat(),
        "snapshot": {
            "id": snapshot.id,
            "price": at.price,
            "priceDate": None if at.price_date is None else at.price_date.isoformat(),
            "currency": currency,
            "fxRate": fx_rate,
            "overrides": list(found.overrides),
        },
        "stage": _stage(found),
        "moat": _moat(conn, found, today),
        "inputs": _inputs(found, currency, fx_rate),
        "value": _value(found, at.price),
        "bridge": [
            {
                "tag": line.tag,
                "name": name_of(line.tag, found.route),
                "old": line.old,
                "new": line.new,
                "unit": unit_in(TAGS[line.tag].unit, currency),
                "delta": line.delta,
                "refusal": line.refusal,
                "principal": found.in_force[line.tag].principal,
                "actor": found.in_force[line.tag].actor,
                "reason": found.in_force[line.tag].reason,
                "overrideId": line.override_id,
            }
            for line in review.bridge
        ],
        "steps": _steps(found),
        "flags": [
            {"code": f.code, "word": f.word, "sentence": f.sentence} for f in review.result.flags
        ],
        "held": _held(conn, found),
        "ended": _ended(conn, found),
        "refused": [
            {"tag": tag, "name": name_of(tag, found.route), "sentence": sentence}
            for tag, sentence in found.refused
        ],
        "leftOut": [{"tag": tag, "name": name_of(tag, store_route)} for tag in found.left_out],
    }


def _stage(found: Calculation) -> dict[str, Any]:
    classified = found.snapshot.result.phase.phase
    stage = found.in_force.get("phase")
    return {
        "classified": classified,
        "inForce": classified if stage is None else stage.value,
        "route": found.route,
        "routeName": None if found.route is None else ROUTE_NAMES[found.route],
    }


def _moat(conn: sqlite3.Connection, found: Calculation, today: date) -> dict[str, Any]:
    """The class in force with its source, its author, its day and its reason: the owner's as of
    ``today`` for a changed class, else the moat table's row of the company."""
    if found.moat_changed:
        return {
            "class": found.moat,
            "source": "owner",
            "actor": None,
            "judgedOn": today.isoformat(),
            "reason": None,
            "changed": True,
        }
    row = moat_row(conn, found.snapshot.symbol)
    return {
        "class": found.moat,
        "source": None if row is None else row.source,
        "actor": None if row is None else row.actor,
        "judgedOn": None if row is None else row.judged_on.isoformat(),
        "reason": None if row is None else row.reason,
        "changed": False,
    }


def _inputs(found: Calculation, currency: str, fx_rate: float) -> list[dict[str, Any]]:
    """The rows of the route in force in the page's order: the Stage alone on an unclassified
    row (module docstring)."""
    rows = []
    for tag, group in ROWS:
        if tag == "moat":
            if found.route is not None:
                rows.append(_moat_input(found, group))
            continue
        spec = TAGS[cast(OverrideTag, tag)]
        if tag != "phase" and (found.route is None or found.route not in spec.routes):
            continue
        rows.append(_input(found, cast(OverrideTag, tag), group, currency, fx_rate))
    return rows


def _moat_input(found: Calculation, group: str) -> dict[str, Any]:
    return {
        "tag": "moat",
        "name": name_of("moat", found.route),
        "line": LINES["moat"],
        "group": group_title(group, found.route),
        "rare": False,
        "unit": "class",
        "words": list(_MOATS),
        "range": None,
        "fairband": None,
        "inForce": found.moat,
        "override": None,
        "unsaved": found.moat_changed,
        "follows": False,
    }


def _input(
    found: Calculation, tag: OverrideTag, group: str, currency: str, fx_rate: float
) -> dict[str, Any]:
    """One input's row: Fairband's figure, the figure in force, the store's override on it and
    whether it follows a rate, the runway return alone (module docstring; 5.8)."""
    spec = TAGS[tag]
    policy = found.policy
    override = found.in_force.get(tag)
    row = found.stored.get(tag)
    fairband = _fairband(found, tag)
    if override is not None:
        in_force: float | str | None = override.value
    elif tag in RATE_RANGES:
        in_force = setting_of(policy, tag)
    else:
        in_force = current_reading(found.review.result, tag)
    follows = (
        tag == _FOLLOWS
        and override is None
        and any(t in RATE_RANGES for t in found.in_force)
        and isinstance(in_force, int | float)
        and in_force != fairband
    )
    limits: dict[str, Any] | None = None
    if spec.words is None:
        low, high = range_in(tag, policy, fx_rate=fx_rate, currency=currency)
        limits = {"low": low, "high": None if high >= NO_BOUND else high, "lowOpen": spec.low_open}
    return {
        "tag": tag,
        "name": name_of(tag, found.route),
        "line": LINES[tag],
        "group": group_title(group, found.route),
        "rare": tag in RARE,
        "unit": unit_in(spec.unit, currency),
        "words": None if spec.words is None else list(spec.words),
        "range": limits,
        "fairband": fairband,
        "inForce": in_force,
        "override": None if row is None else _override(row),
        "unsaved": override is not None and override.id is None,
        "follows": follows,
    }


def _fairband(found: Calculation, tag: OverrideTag) -> float | str | None:
    """Fairband's figure of the input: the setting for a rate; the engine's reading on the
    mechanical result where the mechanical route reads the input in the meaning the route in force
    does, its plain name on the two the same; else, an input the mechanical route does not read
    or reads in another meaning (ruling R5), on the result under the stage in force alone."""
    if tag in RATE_RANGES:
        return setting_of(found.policy, tag)
    mechanical_route = row_route([], found.snapshot.result.phase.phase)
    if (
        mechanical_route is not None
        and mechanical_route in TAGS[tag].routes
        and name_of(tag, mechanical_route) == name_of(tag, found.route)
    ):
        return current_reading(found.mechanical, tag)
    return current_reading(found.staged, tag)


def _override(row: OverrideRow) -> dict[str, Any]:
    return {
        "id": row.id,
        "principal": row.principal,
        "actor": row.actor,
        "at": row.at.isoformat(),
        "reason": row.reason,
        "lifetime": row.lifetime,
    }


def _value(found: Calculation, price: float | None) -> dict[str, Any]:
    """The reviewed value or its refusal, the mechanical value or its, and the levels, price ÷
    value and its word on the class in force at ``price``; those ``None`` with no value above
    zero."""
    result = found.review.result
    moat = found.moat if found.moat is not None else moat_of(result)
    levels: dict[str, Any] = dict.fromkeys(_LEVELS)
    ratio, word = None, None
    if result.value is not None and result.value > 0 and moat is not None:
        standing = standing_for(result.value, moat, price, found.policy)
        found_levels = standing.levels
        levels = dict(
            zip(
                _LEVELS,
                (
                    found_levels.buy,
                    found_levels.fair_low,
                    found_levels.fair_high,
                    found_levels.trim,
                ),
                strict=True,
            )
        )
        ratio, word = standing.price_to_value, standing.designation
    return {
        "reviewed": result.value,
        "refusal": result.refusal,
        "mechanical": found.mechanical.value,
        "mechanicalRefusal": found.mechanical.refusal,
        "levels": levels,
        "priceToValue": ratio,
        "designation": word,
    }


def _steps(found: Calculation) -> dict[str, Any] | None:
    """The steps of the review's result: the result under the overrides in force (spec
    2026-12-07 valuation tab part 2, 5.1)."""
    return steps_json(found.review.result, found.policy)


def steps_json(result: ValuationResult, policy: Policy) -> dict[str, Any] | None:
    """The record of ``result``'s steps under ``policy``, the policy in force (``steps_of``), every
    key camelCase (ruling R1), ``years`` a list, an empty one for a Start-up record with no years;
    ``None`` for a result refused before its arithmetic, or a mature result with no value."""
    steps = steps_of(result, policy)
    return None if steps is None else cast(dict[str, Any], _camel_keys(asdict(steps)))


def _held(conn: sqlite3.Connection, found: Calculation) -> dict[str, Any] | None:
    """The company's held review: its value, the time it was made, and whether the calculation's
    reviewed value is that value to the cent, two missing values being the same; ``None`` where
    the company holds none."""
    held = held_row(conn, found.snapshot.symbol)
    if held is None:
        return None
    current = latest_review(conn, found.snapshot.symbol)
    value = None if current is None else current.value
    return {
        "value": value,
        "madeAt": held.made_at.isoformat(),
        "same": _cents(value) == _cents(found.review.result.value),
    }


def _cents(value: float | None) -> float | None:
    return None if value is None else round(value, 2)


def _ended(conn: sqlite3.Connection, found: Calculation) -> list[dict[str, Any]]:
    """The overrides the system dropped since the held review was made, each with its value and
    unit, named on the route of the held review."""
    held = held_row(conn, found.snapshot.symbol)
    if held is None or not held.dropped:
        return []
    current = latest_review(conn, found.snapshot.symbol)
    route = found.route if current is None else current.result.route
    out = []
    for entry in held.dropped:
        row = override_row(conn, int(entry["id"]))
        out.append(
            {
                "tag": entry["tag"],
                "name": name_of(str(entry["tag"]), route),
                "value": None if row is None else row.new,
                "unit": None if row is None else row.unit,
                "reason": entry["reason"],
                "at": entry["at"],
            }
        )
    return out
