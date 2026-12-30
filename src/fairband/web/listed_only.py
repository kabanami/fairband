"""The listed-only companies on the web (spec 2026-12-30 listed-only companies, 5.5, 5.7 and 5.8;
``method.md`` sections 1 and 10): the refusal of their research writes, and what their reads show.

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

A listed-only company never shows what a method made (``as_shown``): no Quality rank, and no
snapshot but one the refresh writes for such a company. A full refresh records its universe before
it values, so a company that turns listed only keeps the snapshot a method made while it was
valued until the value stage writes its refusal, and where a cancel, a fault or a 429 stops the
refresh in between, until the next refresh that values it. Read through ``as_shown``, it reads as
an admitted company with no snapshot meanwhile. The two reads that show a company's snapshot and
its Quality rank call it: the Screen's rows, which the watchlists, the portfolio, the Statistics
view, the groups and the agents' ``screen`` tool read, and the company detail, which the drawer,
the company page's head and the agents' ``company`` tool read. It writes nothing.
"""

import sqlite3

from fastapi import HTTPException

from fairband.engine.route import NO_METHOD
from fairband.policy.settings import exchange_symbol
from fairband.refresh.run import FAILED_HEADS
from fairband.store.companies import is_listed_only
from fairband.store.snapshots import SnapshotRow

LISTED_ONLY = "{symbol} is listed only: Fairband has no method for its industry"


def require_method(conn: sqlite3.Connection, company: str) -> None:
    """Raise HTTP 409 with ``LISTED_ONLY`` where ``company``, a main ticker, is listed only, the
    sentence naming it in its exchange form (spec 2026-12-30 listed-only companies, 5.7)."""
    if is_listed_only(conn, company):
        raise HTTPException(409, LISTED_ONLY.format(symbol=exchange_symbol(company)))


def as_shown[Q](
    listed_only: bool, snapshot: SnapshotRow | None, quality: Q | None
) -> tuple[SnapshotRow | None, Q | None]:
    """A company's newest ``snapshot`` and its row of the Quality rank, ``quality``, as a read
    shows them (module docstring): as they are where the company is not ``listed_only``. A
    listed-only company, its main ticker's row of the universe deciding, shows no Quality rank,
    and its snapshot only where the refresh writes it for such a company: the refusal
    ``NO_METHOD``, or a failure the refresh writes (``refresh.run.FAILED_HEADS``), so a company
    whose fetch failed still reads "data fetch failed: ..." (spec 2026-12-30 listed-only
    companies, 5.4). Any other snapshot, one a method made, a refusal of a route among them,
    is none."""
    if not listed_only:
        return snapshot, quality
    refusal = None if snapshot is None else snapshot.result.refusal
    written = refusal is not None and (refusal == NO_METHOD or refusal.startswith(FAILED_HEADS))
    return (snapshot if written else None), None
