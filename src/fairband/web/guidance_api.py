"""The guidance routes (spec 2026-11-06 Tier 2, 9, 15.4 and 16; ``method.md`` 14.9).

``POST /api/companies/{symbol}/guidance`` takes ``{metric, period, low, high, basis, asOf, text,
source, currency?}`` from an agent and answers 201 with the stored guidance record, its midpoint
and its step the server's (``fairband.store.guidance``). The owner's post answers 403, "a guidance
record is an agent's write". A value the record cannot take is a 400 with the store's sentence, in
the order of the fields: "metric is one of revenue, eps, ...", "period is a fiscal year or a
quarter (2026, 2026Q3)", "low is above high", "basis is one of gaap, adjusted or
constant-currency", "a guidance record needs its text", "a guidance record needs its source", "a
currency is three capital letters, not ...", "a currency goes with a money figure"; a low or a
high that is not a finite number is refused by the body's types, a 400 too. For a fiscal-year
revenue, EPS or net income record the server reads the actual of the fiscal year before the guided
one from the statements as ``fact:<symbol>/revenue/<year>``, ``fact:<symbol>/eps_diluted/<year>``
or ``fact:<symbol>/net_income/<year>`` resolves it (spec 2026-11-14 9); with no actual on file the
record takes no step, and neither does a record on a basis other than ``gaap``, whatever the
actual, nor one that names a currency other than that of the statement the actual is read from,
the year before's (``base_currency``; spec 2026-11-15 9.2), read for a ``gaap`` record that names
a currency and has an actual alone (``store.guidance``). The company needs no snapshot. The call's
date orders the records of one metric, period and basis (``store.guidance``): a record of a call
on or after the current one's supersedes it, whose ``supersededBy`` then names it, and a record of
an earlier call is stored already superseded. The write is a ``guidance`` ledger row resting on
the company's latest snapshot (none without one), its summary "<metric> <period>: <the text's
first line>". For a listed-only company the post is refused 409, "<symbol> is listed only:
Fairband has no method for its industry" (``listed_only.require_method``), after the owner's 403
and before the store's checks of the values (spec 2026-12-30 listed-only companies, 5.7).

``GET`` on the same path lists the company's records newest first, each as the post answers it,
under ``guidance``. A record's keys are camelCase; its ``currency`` is the one its money is in, the
stored code, else the company's reporting currency, none for a percent (``guidance_json``; spec
2026-11-15 9.1).

Both act on the company from any of its tickers (spec 2026-12-02 share classes, 5.10): the path's
ticker is read as its company's main ticker (``agents_api.company_of``) before anything else, so a
record is written under the main ticker, its actual read from the main ticker's statements and its
ledger row resting on the main ticker's latest snapshot, and the list is the company's.
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import date, datetime
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, FiniteFloat
from pydantic.alias_generators import to_camel

from fairband.policy import Policy
from fairband.policy.tax import TaxTable
from fairband.refresh.inputs_statements import series_for
from fairband.reports.refs import Resolver, fact_ref
from fairband.store.currency import reporting_currency
from fairband.store.db import transaction
from fairband.store.guidance import (
    UNITS,
    GuidanceRow,
    guidance_for,
    guidance_row,
    insert_guidance,
    year_before,
)
from fairband.store.ledger import record
from fairband.store.snapshots import latest_snapshot
from fairband.web.agents_api import WriterOf, company_of, gist, money_json
from fairband.web.listed_only import require_method
from fairband.web.reviews_api import agents_only
from fairband.web.settings_api import effective

GUIDANCE_WRITE = "a guidance record is an agent's write"
# The statement line a stepped metric's year before reads, by the engine's name (``fact:``).
_BASE_LINES = {"revenue": "revenue", "eps": "eps_diluted", "net_income": "net_income"}


class GuidancePost(BaseModel):
    """A guidance record as the agent gives it; the keys camelCase."""

    model_config = ConfigDict(alias_generator=to_camel)

    metric: str
    period: str
    low: FiniteFloat
    high: FiniteFloat
    basis: str
    as_of: date
    text: str
    source: str
    currency: str | None = None


def guidance_json(record: GuidanceRow, reporting: str) -> dict[str, Any]:
    """A guidance record as the API sends it, the currency of its money in the company's
    ``reporting`` currency (``agents_api.money_json``) by its metric's unit."""
    return money_json(record, UNITS[record.metric], reporting)


def add_guidance_routes(
    app: FastAPI,
    conn_factory: Callable[[], sqlite3.Connection],
    policy: Policy,
    tax: TaxTable,
    clock: Callable[[], datetime],
) -> None:
    """Register the guidance routes; ``policy`` is the file's, which the user's settings overlay,
    and ``tax`` the table the statements are read with."""

    @app.post("/api/companies/{symbol}/guidance", status_code=201)
    def post_guidance(symbol: str, body: GuidancePost, writer: WriterOf) -> dict[str, Any]:
        """Store the guidance record with its midpoint and step."""
        agents_only(writer, GUIDANCE_WRITE)
        at = clock()
        with closing(conn_factory()) as conn, transaction(conn, immediate=True):
            try:
                symbol = company_of(conn, symbol)
                require_method(conn, symbol)
                resolver = Resolver(conn, symbol, effective(conn, policy), tax)
                base = _base_actual(resolver, body.metric, body.period)
                # the base year's currency matters only to a gaap record that names its own and
                # has an actual to step from
                named = body.currency is not None and body.basis == "gaap" and base is not None
                base_in = _base_currency(conn, symbol, body.metric, body.period) if named else None
                guidance_id = insert_guidance(
                    conn,
                    symbol,
                    body.metric,
                    body.period,
                    body.low,
                    body.high,
                    body.basis,
                    body.as_of,
                    body.text,
                    body.source,
                    writer,
                    at,
                    base,
                    currency=body.currency,
                    base_currency=base_in,
                )
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from None
            found = guidance_row(conn, guidance_id)
            assert found is not None  # written in this transaction
            latest = latest_snapshot(conn, symbol)
            record(
                conn,
                writer,
                at,
                "guidance",
                symbol,
                "guidance",
                guidance_id,
                snapshot_id=None if latest is None else latest.id,
                summary=f"{found.metric} {found.period}: {gist(found.text)}",
            )
            return guidance_json(found, reporting_currency(conn, symbol))

    @app.get("/api/companies/{symbol}/guidance")
    def guidance(symbol: str) -> dict[str, Any]:
        with closing(conn_factory()) as conn:
            try:
                company = company_of(conn, symbol)
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from None
            reporting = reporting_currency(conn, company)
            return {"guidance": [guidance_json(g, reporting) for g in guidance_for(conn, company)]}


def _base_actual(resolver: Resolver, metric: str, period: str) -> float | None:
    """The actual a fiscal-year revenue, EPS or net income record steps from, the statement line
    of the year before as a ``fact:`` ref resolves it; ``None`` for any other record or with no
    figure on file."""
    year = year_before(metric, period)
    if year is None:
        return None
    found = resolver.resolve(fact_ref(resolver.symbol, _BASE_LINES[metric], str(year)))
    value = None if found is None else found.value
    return value if isinstance(value, float) else None


def _base_currency(conn: sqlite3.Connection, symbol: str, metric: str, period: str) -> str | None:
    """The currency of the statement the actual is read from (spec 2026-11-15 9.2): the income
    statement of the fiscal year before the guided one, as the fiscal-year series carries it (a
    year whose statement names none takes the year before's, and the oldest years with none the
    first currency named after them), not the newest statement's; ``None`` for any other record or
    with no such year on file."""
    year = year_before(metric, period)
    if year is None:
        return None
    return next((y.currency for y in series_for(conn, symbol) if y.year == year), None)
