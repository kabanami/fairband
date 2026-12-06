"""The Valuation tab's read and trial (spec 2026-12-05 valuation tab, 5.7): the calculation of
``valuation``, on the company from any of its tickers (``agents_api.company_of``), answered in
one shape (``valuation.answer_json``) with the page's own ticker's quote, as the company page's
other tabs read it (``company_api``).

- ``GET /api/companies/{symbol}/page/valuation`` answers the tab on the store as it stands: the
  calculation with no change.
- ``POST /api/companies/{symbol}/valuation/trial`` takes the owner's changes, ``{moat, set,
  reset}``, and answers the same shape with those that pass the rules applied; a refused value
  does not fail the call. A tag set twice, or set and reset, is a 400, "one value for each
  input". A ``set`` item's ``value`` is any JSON value, so the input's rule, not the parser,
  refuses a wrong one.

Neither writes, and neither checks a principal: the page's read and trial are anyone's, and no MCP
tool calls the trial. The trial, a POST, carries ``X-Fairband-Request: 1`` as every POST does
(``app``). Each reads in one transaction, so the calculation and the answer see one store.
"""

import sqlite3
from collections import Counter
from collections.abc import Callable
from contextlib import closing
from datetime import datetime
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from fairband.policy import Moat, Policy
from fairband.policy.moat import MoatTable
from fairband.policy.tax import TaxTable
from fairband.store.db import transaction
from fairband.vendors import page_fmp
from fairband.web.agents_api import company_of
from fairband.web.company_api import _payload, _quote
from fairband.web.reports_api import checked_symbol
from fairband.web.settings_api import effective
from fairband.web.valuation import Changes, SetItem, answer_json, calculate

ONE_VALUE = "one value for each input"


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
    """Register the tab's read and trial; ``policy`` is the file's, which the user's settings
    overlay, and ``tax`` the table the inputs are built with. ``moat``, the moat table, is Save's
    (a changed class's revalue loads it): neither route here reads it."""

    def answered(symbol: str, changes: Changes) -> dict[str, Any]:
        page = checked_symbol(symbol)
        now = clock()
        with closing(conn_factory()) as conn, transaction(conn):
            company = company_of(conn, page)
            found = calculate(conn, company, changes, effective(conn, policy), tax, now)
            answer = answer_json(conn, found, now.date())
            quote = page_fmp.head_quote(_payload(_quote(conn, page)))
        return {"symbol": answer["symbol"], "dataDate": answer["dataDate"], "quote": quote} | answer

    @app.get("/api/companies/{symbol}/page/valuation")
    def page_valuation(symbol: str) -> dict[str, Any]:
        """The tab on the store as it stands (module docstring)."""
        return answered(symbol, Changes())

    @app.post("/api/companies/{symbol}/valuation/trial")
    def valuation_trial(symbol: str, body: ChangesBody) -> dict[str, Any]:
        """The tab with the owner's changes, written nowhere (module docstring)."""
        return answered(symbol, changes_of(body))
