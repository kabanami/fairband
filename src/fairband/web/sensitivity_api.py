"""The sensitivity reading's routes (spec 2026-11-06 Tier 2, 13.8 and 16; ``method.md`` 14.8).

``POST /api/companies/{symbol}/sensitivities`` takes ``{rowTag, rowValues, colTag, colValues}``
from an agent and answers 201 with the stored reading: the route's value a share on the
company's latest snapshot under its applied overrides, with the two inputs set to each pair of
the values given (``engine.sensitivity``). The owner's post answers 403, "a sensitivity reading
is an agent's write". The refusals, in this order: an axis with no value or more than five, 400
"an axis holds one to five values"; the same input on both axes, 400 "the two tags differ"; a
listed-only company, 409 "<symbol> is listed only: Fairband has no method for its industry"
(``listed_only.require_method``; spec 2026-12-30 listed-only companies, 5.6 and 5.7); no
snapshot, 404; ``require_current``'s 409s ("settings changed: run a revalue" and its two
siblings); then each value as an override of it would be refused by the input's own rules
(``overrides.check_input``: a locked input, a tag that is not an input, a route that does not
read it, a value outside its words or its range), 400 with the rule's sentence, judged on the
route the row takes (``reviews_api.judged_route``: an applied ``phase`` override counts, and with
the phase on one axis the other input is judged on the route of each of its phases); last, the
store moved since the snapshot, 409 (``reviews_api.built_inputs``). The evidence rules and the
lifetime do not apply: a reading changes no input. Nothing is overridden and no review is
recomputed. The applied overrides reach the engine as a review's do, on the snapshot's share basis
after a split (``refresh.reviews.engine_overrides``, spec 2026-11-14 7), so a reading and the
review read the same figure.

The reading is stored with the snapshot, the current review's id (``null`` for a company
with no review), the writer, the policy version and the settings hash, with a ``sensitivity`` ledger
row resting on the snapshot, its summary "<row tag> by <column tag>, a grid of <n> rows and <m>
columns". The answer and ``GET /api/sensitivities/{id}`` (404 without it) carry its fields
camelCase, the pair in force as ``current``, ``[i, j]`` counted from 1 as the ref
``sensitivity:<id>/<i>/<j>`` counts the row and the column, ``null`` when no pair is in force;
and the words the report's Markdown writes the reading's table in (``charts.reading_axes``), which
the Research tab draws its grid with (spec 18.4): ``title``, "Sensitivity 7: the belief by the
runway return", ``rowLabel`` and ``colLabel``, each input's label, and ``rowWords`` and
``colWords``, each value as a cite of it reads, a money input's in the snapshot's reporting
currency with its code (spec 2026-11-10 7.4). Beside its ``symbol``, the ticker it was written
under, each names ``mainTicker``, the main ticker of that ticker's company
(``store.tickers.main_ticker``): the Research tab draws a reading a report cites where it is the
report's company's, the report's ``mainTicker`` the same (spec 2026-12-02 share classes, 5.11).

The post acts on the company from any of its tickers (spec 2026-12-02 share classes, 5.10): the
path's ticker is read as its company's main ticker (``agents_api.company_of``) before anything
else, so the reading is read on the main ticker's latest snapshot and stored under it, never on a
linked ticker's copy, whose inputs Fairband never builds.
"""

import sqlite3
from collections.abc import Callable, Sequence
from contextlib import closing
from datetime import datetime
from typing import Any, cast

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, FiniteFloat
from pydantic.alias_generators import to_camel

from fairband.engine.overrides import OverrideTag, check_input
from fairband.engine.sensitivity import axes_refusal, sensitivity_grid
from fairband.engine.types import money_of
from fairband.policy import Policy
from fairband.policy.tax import TaxTable
from fairband.refresh.reviews import engine_overrides
from fairband.reports.charts import reading_axes
from fairband.reports.check import READ_AGAIN
from fairband.store.db import transaction
from fairband.store.ledger import record
from fairband.store.overrides import OverrideRow, applied_overrides
from fairband.store.reviews import held_row, latest_review
from fairband.store.sensitivities import insert_sensitivity, sensitivity_row
from fairband.store.snapshots import SnapshotRow, snapshot_row
from fairband.store.tickers import main_ticker
from fairband.web.agents_api import WriterOf, company_of, record_json
from fairband.web.listed_only import require_method
from fairband.web.reviews_api import (
    agents_only,
    built_inputs,
    counted,
    judged_route,
    require_current,
    snapshot_of,
)
from fairband.web.settings_api import effective

READINGS_WRITE = "a sensitivity reading is an agent's write"


class SensitivityPost(BaseModel):
    """The two axes, each an input's tag and its values; the keys camelCase."""

    model_config = ConfigDict(alias_generator=to_camel)

    row_tag: str
    row_values: list[FiniteFloat | str]
    col_tag: str
    col_values: list[FiniteFloat | str]


def add_sensitivity_routes(
    app: FastAPI,
    conn_factory: Callable[[], sqlite3.Connection],
    policy: Policy,
    tax: TaxTable,
    clock: Callable[[], datetime],
) -> None:
    """Register the sensitivity routes; ``policy`` is the file's, which the user's settings
    overlay, and ``tax`` the table the inputs are built with."""

    @app.post("/api/companies/{symbol}/sensitivities", status_code=201)
    def post_sensitivity(symbol: str, body: SensitivityPost, writer: WriterOf) -> dict[str, Any]:
        """Read the route's value at each pair of the two axes' values and store the grid."""
        agents_only(writer, READINGS_WRITE)
        refusal = axes_refusal(body.row_tag, body.row_values, body.col_tag, body.col_values)
        if refusal is not None:
            raise HTTPException(400, refusal)
        at = clock()
        with closing(conn_factory()) as conn, transaction(conn, immediate=True):
            symbol = company_of(conn, symbol)
            require_method(conn, symbol)
            snapshot = snapshot_of(conn, symbol)
            current = effective(conn, policy)
            require_current(current, snapshot)
            held = held_row(conn, symbol)
            if held is not None and held.read_again_at is not None:
                # the grid runs over the overrides applied today: its centre would not be the
                # held value (spec 2026-11-23 held reviewed value, 5.8)
                raise HTTPException(409, READ_AGAIN)
            applied = applied_overrides(conn, symbol)
            refused = _refusal(body, applied, snapshot, current)
            if refused is not None:
                raise HTTPException(400, refused)
            inputs, deciles = built_inputs(conn, snapshot, current, tax, at.date())
            grid = sensitivity_grid(
                inputs,
                deciles,
                current,
                at.date(),
                {o.tag: o for o in engine_overrides(conn, symbol, applied, snapshot.id)},
                cast(OverrideTag, body.row_tag),
                body.row_values,
                cast(OverrideTag, body.col_tag),
                body.col_values,
            )
            review = latest_review(conn, symbol)
            sensitivity_id = insert_sensitivity(
                conn,
                symbol,
                snapshot.id,
                None if review is None else review.id,
                body.row_tag,
                body.col_tag,
                grid,
                current.version,
                current.settings_hash,
                writer,
                at,
            )
            rows = counted(len(grid.rows), "row")
            cols = counted(len(grid.cols), "column")
            record(
                conn,
                writer,
                at,
                "sensitivity",
                symbol,
                "sensitivities",
                sensitivity_id,
                snapshot_id=snapshot.id,
                summary=f"{body.row_tag} by {body.col_tag}, a grid of {rows} and {cols}",
            )
            return _read(conn, sensitivity_id)

    @app.get("/api/sensitivities/{sensitivity_id}")
    def sensitivity(sensitivity_id: int) -> dict[str, Any]:
        with closing(conn_factory()) as conn:
            return _read(conn, sensitivity_id)


def _read(conn: sqlite3.Connection, sensitivity_id: int) -> dict[str, Any]:
    """The reading as the API sends it, with its company's main ticker, a money axis in its
    snapshot's currency; 404 without it."""
    found = sensitivity_row(conn, sensitivity_id)
    if found is None:
        raise HTTPException(404, f"no sensitivity {sensitivity_id}")
    snapshot = snapshot_row(conn, found.snapshot_id)
    axes = reading_axes(found, "USD" if snapshot is None else money_of(snapshot.result)[1])
    return record_json(found) | {
        "mainTicker": main_ticker(conn, found.symbol),
        "title": axes.title,
        "rowLabel": axes.row_label,
        "colLabel": axes.col_label,
        "rowWords": list(axes.rows),
        "colWords": list(axes.cols),
    }


def _refusal(
    body: SensitivityPost, applied: Sequence[OverrideRow], snapshot: SnapshotRow, policy: Policy
) -> str | None:
    """The sentence of the first input rule a value of the two axes breaks, the row's values
    first, each on the route the row takes (module docstring); ``None`` when every value passes."""
    axes = ((body.row_tag, body.row_values), (body.col_tag, body.col_values))
    phases: Sequence[float | str | None] = next(
        (values for tag, values in axes if tag == "phase"), [None]
    )
    rate, currency = money_of(snapshot.result)  # a money range in the row's currency
    for tag, values in axes:
        for value in values:
            for phase in [value] if tag == "phase" else phases:
                route = judged_route(tag, applied, snapshot, phase)
                if isinstance(route, tuple):  # an unclassified row: the refusal's sentence
                    return route[1]
                state, message = check_input(
                    tag, value, route, policy, fx_rate=rate, currency=currency
                )
                if state != "applied":
                    return message
    return None
