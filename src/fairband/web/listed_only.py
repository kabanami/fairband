"""The refusal of a listed-only company's research writes (spec 2026-12-30 listed-only companies,
5.7; ``method.md`` section 1).

A listed-only company is one whose row of the universe is admitted and names no method
(``store.companies.is_listed_only``). Fairband writes it no research record: each route that
writes one, from the page and over MCP alike, calls ``require_method`` once the company's main
ticker is known and before any write or vendor call, and answers 409 with ``LISTED_ONLY``. They are
a work item, a finding, a guidance record, a kill criterion and its change of state, a news item,
an override and its drop, Review again, a secondary valuation, a moat class and the owner's return
of it, the Valuation tab's Save, a report, its slides and a sensitivity reading. The Valuation
tab's read and trial take the check too, before their own rule checks (5.6). The owner's notes, the
watchlists and the portfolio's transactions stay open, and so do the reads and a derivation.

It is a check of the method the row names and not of its industry, so it lets a company through
with no change once a method takes it (5.9). A row the universe excluded names no method either
and is not listed only, and nor is a ticker with no row of the universe: a write for either is
taken as before (5.2).
"""

import sqlite3

from fastapi import HTTPException

from fairband.policy.settings import exchange_symbol
from fairband.store.companies import is_listed_only

LISTED_ONLY = "{symbol} is listed only: Fairband has no method for its industry"


def require_method(conn: sqlite3.Connection, company: str) -> None:
    """Raise HTTP 409 with ``LISTED_ONLY`` where ``company``, a main ticker, is listed only, the
    sentence naming it in its exchange form (spec 2026-12-30 listed-only companies, 5.7)."""
    if is_listed_only(conn, company):
        raise HTTPException(409, LISTED_ONLY.format(symbol=exchange_symbol(company)))
