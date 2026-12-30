"""The agent routes (spec 2026-11-06 Tier 2, sections 7 to 9 and 16): the work inbox, the research
records and the ledger.

``GET /api/inbox`` writes nothing (spec 2026-11-25 owner's inbox, 8): it lists the items newest
first, or those in ``state``, each with ``reportRevision``, the revision of the report a done
item was completed with (``None`` without a report or its row; 18.5, plan 4), ``declinedBy``, the
principal that wrote a declined item's decline, ``owner`` or ``agent``, from the newest ledger
row of kind ``decline`` that names it (``None`` for an item not declined or with no such row;
spec 2026-11-25 owner's inbox, 7.2), and ``launch``, an open item's newest launch as
``GET /api/launches/{id}`` answers it (``launch_api.launch_json``, read at the clock's time),
``None`` without one and for an item that is closed. Every open tab makes this read every 30
seconds, so it runs a fixed number of queries whatever the number of items, beside one for each
open item's launch, and parses no stored result and no report's sections. Beside the items
it answers ``launchReady``, whether launching is set up, as the company detail does: the launch
file in the config folder, read at each request (``launch.settings``). The Inbox view's row draws
Open Claude Code and the launch's line from the two (B-210). ``POST /api/inbox`` posts an item
for the company, its origin the writer's principal and its snapshot the company's latest.
``POST /api/inbox/claim`` claims the named item, or the oldest pending one when it names none or
has no body, for the agent; ``PATCH /api/inbox/{id}`` completes it with a published report of its
company, or declines it with a reason. Each company's notes, findings, kill criteria and news
items are read and written under ``/api/companies/{symbol}/``;
a finding may name the currency of its money figure, and answers the one it is in
(``money_json``; spec 2026-11-15 9.1), and a kill criterion may hold one threshold the author
chose, with its unit and, for money, its currency, answered alike (``criterion_json``; 8.1).
``PATCH /api/kill-criteria/{id}`` moves a criterion's state with a reason. ``/api/ledger`` and
``/api/companies/{symbol}/ledger`` read the ledger newest first.

Each acts on the company from any of its tickers (spec 2026-12-02 share classes, 5.10): the
ticker a post or a path names is read as its company's main ticker (``company_of``) before
anything else, so an item, a note, a finding, a kill criterion and a news item are written under
the main ticker, and the company's reads and their refusals name it. A complete takes a published
report of the item's company written under any of its tickers (``store.tickers.same_company``).

Every write names its writer by the identity headers (``fairband.web.identity``) and is a ledger
row, written in the same transaction as the record: the writer, the kind of write, the company,
the record by table and id, the latest snapshot of the company's main ticker (``None`` without
one), which the row names, whichever of its tickers the record was written under, and, for a work
item's write, the item. A write answers with the record as it now is (a create with 201), its keys
camelCase. The refusals follow ``watchlists_api``: a bad value is a 400, a missing record a 404,
and a second open item for a company, a state the item cannot move from or a kill criterion moved
to the state it is in a 409, each with the sentence the writer can act on. A work item, a finding,
a kill criterion, its move and a news item for a listed-only company are a 409 too, "<symbol> is
listed only: Fairband has no method for its industry" (``listed_only.require_method``), asked once
the company's main ticker is known, a move's from its criterion's ticker; a note is taken (spec
2026-12-30 listed-only companies, 5.7).
"""

import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import fields
from datetime import date, datetime
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from fairband.launch.settings import read_launch_file
from fairband.policy.settings import exchange_symbol
from fairband.store.currency import currency_of, reporting_currency
from fairband.store.db import transaction
from fairband.store.guidance import GuidanceRow
from fairband.store.inbox import (
    OPEN_STATES,
    ItemOpen,
    Mode,
    Origin,
    State,
    WorkItem,
    WrongState,
    claim_item,
    complete_item,
    decline_item,
    decliners,
    oldest_pending,
    post_item,
    work_item,
    work_items,
)
from fairband.store.launches import newest_launch
from fairband.store.ledger import Principal, Writer, entries, record
from fairband.store.reports import report_row, revisions_by_id
from fairband.store.research import (
    AlreadyInState,
    CriterionState,
    FindingRow,
    KillCriterionRow,
    SourceKind,
    Unit,
    add_finding,
    add_kill_criterion,
    add_news_item,
    add_note,
    finding_row,
    findings_for,
    kill_criteria_for,
    kill_criterion_row,
    news_item_row,
    news_items_for,
    note_row,
    notes_for,
    set_kill_criterion,
)
from fairband.store.snapshots import latest_snapshot
from fairband.store.tickers import main_ticker, same_company
from fairband.web.identity import writer_of
from fairband.web.launch_api import launch_json
from fairband.web.listed_only import require_method

_GIST = 80  # the longest summary taken from a record's text

WriterOf = Annotated[Writer, Depends(writer_of)]


class _Body(BaseModel):
    """A request body, its keys camelCase."""

    model_config = ConfigDict(alias_generator=to_camel)


class InboxPost(_Body):
    symbol: str
    mode: Mode
    note: str = ""


class InboxClaim(_Body):
    item_id: int | None = None


class InboxMove(_Body):
    action: Literal["complete", "decline"]
    report_id: int | None = None
    reason: str | None = None


class NotePost(_Body):
    text: str
    override_id: int | None = None


class Source(_Body):
    kind: SourceKind
    ref: str
    note: str | None = None


class FindingPost(_Body):
    as_of: date
    text: str
    source: Source
    value: float | None = None
    unit: Unit | None = None
    period: str | None = None
    currency: str | None = None


class KillCriterionText(_Body):
    """A kill criterion as a report's own list takes it: text alone (spec 2026-11-15 8.1)."""

    text: str


class KillCriterionPost(KillCriterionText):
    threshold: float | None = None
    unit: Unit | None = None
    currency: str | None = None


class KillCriterionMove(_Body):
    state: CriterionState
    reason: str


class NewsItemPost(_Body):
    day: date = Field(alias="date")
    headline: str
    source: str
    text: str
    kill_criterion_id: int | None = None


def record_json(row: Any) -> dict[str, Any]:
    """A store row as the API sends it: each field under its camelCase name, a date or a time as
    ISO text."""
    return {to_camel(f.name): _plain(getattr(row, f.name)) for f in fields(row)}


def money_json(
    row: FindingRow | GuidanceRow | KillCriterionRow, unit: str | None, reporting: str
) -> dict[str, Any]:
    """A finding, a guidance record or a kill criterion whose figure is of ``unit`` as the API
    sends it (``record_json``), its ``currency`` the one that figure is in
    (``store.currency.currency_of``): the stored code, else ``reporting``, the company's reporting
    currency (``store.currency.reporting_currency``); ``None`` for a figure that is not money
    (spec 2026-11-15 9.1). Every answer of each of the three reads its currency here."""
    return record_json(row) | {"currency": currency_of(row.currency, unit, reporting)}


def criterion_json(criterion: KillCriterionRow, reporting: str) -> dict[str, Any]:
    """A kill criterion with its threshold, if it holds one, and the currency of a money
    threshold in the company's ``reporting`` currency (``money_json``; spec 2026-11-15 8.1)."""
    return money_json(criterion, criterion.unit, reporting)


def finding_json(finding: FindingRow, reporting: str) -> dict[str, Any]:
    """A finding, its source as one ``{kind, ref, note}``, as it was written, and the currency of
    its money in the company's ``reporting`` currency (``money_json``)."""
    plain = money_json(finding, finding.unit, reporting)
    source = {key: plain.pop(f"source{key.title()}") for key in ("kind", "ref", "note")}
    return plain | {"source": source}


@contextmanager
def _refusals(missing: str, symbol: str | None = None) -> Iterator[None]:
    """The store's refusals as answers: a second open item, a state the record cannot move from or
    a kill criterion moved to the state it is in 409, a bad value 400, a missing ``missing`` 404,
    named as the company's when the record cites it for ``symbol``."""
    try:
        yield
    except (ItemOpen, WrongState, AlreadyInState) as exc:
        raise HTTPException(409, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None
    except KeyError as exc:
        company = "" if symbol is None else f" for {exchange_symbol(symbol)}"
        raise HTTPException(404, f"no {missing} {exc.args[0]}{company}") from None


def inbox_items_json(
    conn: sqlite3.Connection, state: State | None, at: datetime
) -> list[dict[str, Any]]:
    """The inbox read's items, newest first, or those in ``state``, each with its own fields (the
    module docstring), the launch read at ``at``: the items, the done items' report revisions and
    the declines' writers in one query each, and each open item's newest launch in one of its
    own."""
    items = work_items(conn, state)
    found = revisions_by_id(conn, [i.report_id for i in items if i.report_id is not None])
    declined = decliners(conn)
    return [
        record_json(i)
        | {
            "reportRevision": None if i.report_id is None else found.get(i.report_id),
            "declinedBy": _declined_by(i, declined),
            "launch": _open_launch(conn, i, at),
        }
        for i in items
    ]


def _declined_by(item: WorkItem, declined: dict[int, Writer]) -> Principal | None:
    """The principal that wrote a declined item's decline; ``None`` for an item not declined, and
    for one whose decline has no ledger row."""
    writer = declined.get(item.id) if item.state == "declined" else None
    return None if writer is None else writer.principal


def _open_launch(conn: sqlite3.Connection, item: WorkItem, now: datetime) -> dict[str, Any] | None:
    """An open item's newest launch read at ``now``; ``None`` without one, and for an item that
    is closed."""
    newest = newest_launch(conn, item.id) if item.state in OPEN_STATES else None
    return None if newest is None else launch_json(newest, item, now)


def add_agent_routes(
    app: FastAPI,
    conn_factory: Callable[[], sqlite3.Connection],
    clock: Callable[[], datetime],
    config_dir: Path,
) -> None:
    """Register the agent routes; ``config_dir`` holds the launch file the inbox read asks
    whether launching is set up."""

    @app.get("/api/inbox")
    def inbox(state: State | None = None) -> dict[str, Any]:
        """The items, newest first (``inbox_items_json``), and whether launching is set up."""
        at = clock()
        with closing(conn_factory()) as conn:
            return {
                "launchReady": read_launch_file(config_dir).ready,
                "items": inbox_items_json(conn, state, at),
            }

    @app.post("/api/inbox", status_code=201)
    def post(body: InboxPost, writer: WriterOf) -> dict[str, Any]:
        at = clock()
        origin: Origin = "agent" if writer.principal == "agent" else "owner"
        with (
            closing(conn_factory()) as conn,
            _refusals("work item"),
            transaction(conn, immediate=True),
        ):
            symbol = company_of(conn, body.symbol)
            require_method(conn, symbol)
            snapshot = latest_snapshot(conn, symbol)
            snapshot_id = None if snapshot is None else snapshot.id
            item_id = post_item(conn, symbol, body.mode, body.note, snapshot_id, origin, writer, at)
            item = work_item(conn, item_id)
            _record_post(conn, writer, at, item)
            return record_json(item)

    @app.post("/api/inbox/claim")
    def claim(writer: WriterOf, body: InboxClaim | None = None) -> dict[str, Any]:
        """Claim the named item, or the oldest pending one, for the agent; naming a claimed item
        takes it over. A claim with no body names none, as an empty one."""
        if writer.actor is None:  # the owner's: only an agent claims
            raise HTTPException(400, "a claim is an agent's write")
        at = clock()
        with (
            closing(conn_factory()) as conn,
            _refusals("work item"),
            transaction(conn, immediate=True),
        ):
            named = None if body is None else body.item_id
            before = oldest_pending(conn) if named is None else work_item(conn, named)
            if before is None:
                raise HTTPException(404, "no pending work item")
            item = claim_item(conn, before.id, writer.actor, at)
            summary = f"claimed by {item.claimed_by}"
            if before.state == "claimed" and before.claimed_by != item.claimed_by:
                summary += f", taken over from {before.claimed_by}"
            _record_item(conn, writer, at, "claim", item, summary)
            return record_json(item)

    @app.patch("/api/inbox/{item_id}")
    def move(item_id: int, body: InboxMove, writer: WriterOf) -> dict[str, Any]:
        """Complete the open item with a published report of its company, or decline it."""
        at = clock()
        with (
            closing(conn_factory()) as conn,
            _refusals("work item"),
            transaction(conn, immediate=True),
        ):
            if body.action == "complete":
                if body.report_id is None:
                    raise ValueError("a complete needs a report id")
                _require_report(conn, body.report_id, work_item(conn, item_id).symbol)
                item = complete_item(conn, item_id, body.report_id, at)
                summary = f"completed with report {body.report_id}"
            else:
                item = decline_item(conn, item_id, body.reason or "", at)
                summary = f"declined: {gist(body.reason or '')}"
            _record_item(conn, writer, at, body.action, item, summary)
            return record_json(item)

    @app.get("/api/companies/{symbol}/notes")
    def notes(symbol: str) -> dict[str, Any]:
        with closing(conn_factory()) as conn, _refusals("note"):
            company = company_of(conn, symbol)
            return {"notes": [record_json(n) for n in notes_for(conn, company)]}

    @app.post("/api/companies/{symbol}/notes", status_code=201)
    def post_note(symbol: str, body: NotePost, writer: WriterOf) -> dict[str, Any]:
        """Record the note; an override it names must be the company's."""
        at = clock()
        with (
            closing(conn_factory()) as conn,
            _refusals("note"),
            transaction(conn, immediate=True),
        ):
            company = company_of(conn, symbol)
            with _refusals("override", company):
                note_id = add_note(conn, company, body.text, writer, at, body.override_id)
            note = note_row(conn, note_id)
            assert note is not None  # written in this transaction
            _record(conn, writer, at, "note", note.symbol, "notes", note.id, gist(note.text))
            return record_json(note)

    @app.get("/api/companies/{symbol}/findings")
    def findings(symbol: str) -> dict[str, Any]:
        with closing(conn_factory()) as conn, _refusals("finding"):
            company = company_of(conn, symbol)
            found = findings_for(conn, company)
            reporting = reporting_currency(conn, company)
            return {"findings": [finding_json(f, reporting) for f in found]}

    @app.post("/api/companies/{symbol}/findings", status_code=201)
    def post_finding(symbol: str, body: FindingPost, writer: WriterOf) -> dict[str, Any]:
        at = clock()
        source = body.source.model_dump()
        with (
            closing(conn_factory()) as conn,
            _refusals("finding"),
            transaction(conn, immediate=True),
        ):
            company = company_of(conn, symbol)
            require_method(conn, company)
            finding_id = add_finding(
                conn,
                company,
                body.as_of,
                body.text,
                source,
                writer,
                at,
                value=body.value,
                unit=body.unit,
                period=body.period,
                currency=body.currency,
            )
            finding = finding_row(conn, finding_id)
            assert finding is not None  # written in this transaction
            summary = gist(finding.text)
            _record(conn, writer, at, "finding", finding.symbol, "findings", finding.id, summary)
            return finding_json(finding, reporting_currency(conn, finding.symbol))

    @app.get("/api/companies/{symbol}/kill-criteria")
    def kill_criteria(symbol: str) -> dict[str, Any]:
        with closing(conn_factory()) as conn, _refusals("kill criterion"):
            company = company_of(conn, symbol)
            found = kill_criteria_for(conn, company)
            reporting = reporting_currency(conn, company)
            return {"killCriteria": [criterion_json(k, reporting) for k in found]}

    @app.post("/api/companies/{symbol}/kill-criteria", status_code=201)
    def post_kill_criterion(
        symbol: str, body: KillCriterionPost, writer: WriterOf
    ) -> dict[str, Any]:
        at = clock()
        with (
            closing(conn_factory()) as conn,
            _refusals("kill criterion"),
            transaction(conn, immediate=True),
        ):
            company = company_of(conn, symbol)
            require_method(conn, company)
            criterion_id = add_kill_criterion(
                conn,
                company,
                body.text,
                writer,
                at,
                threshold=body.threshold,
                unit=body.unit,
                currency=body.currency,
            )
            criterion = kill_criterion_row(conn, criterion_id)
            assert criterion is not None  # written in this transaction
            _record_criterion(conn, writer, at, criterion, gist(criterion.text))
            return criterion_json(criterion, reporting_currency(conn, criterion.symbol))

    @app.patch("/api/kill-criteria/{criterion_id}")
    def move_kill_criterion(
        criterion_id: int, body: KillCriterionMove, writer: WriterOf
    ) -> dict[str, Any]:
        """Move the criterion to ``state`` for ``reason``."""
        at = clock()
        with (
            closing(conn_factory()) as conn,
            _refusals("kill criterion"),
            transaction(conn, immediate=True),
        ):
            found = kill_criterion_row(conn, criterion_id)
            if found is not None:  # else the move's 404
                require_method(conn, main_ticker(conn, found.symbol))
            criterion = set_kill_criterion(conn, criterion_id, body.state, body.reason, at)
            summary = f"{criterion.state}: {gist(body.reason)}"
            _record_criterion(conn, writer, at, criterion, summary)
            return criterion_json(criterion, reporting_currency(conn, criterion.symbol))

    @app.get("/api/companies/{symbol}/news-items")
    def news_items(symbol: str) -> dict[str, Any]:
        with closing(conn_factory()) as conn, _refusals("news item"):
            company = company_of(conn, symbol)
            return {"newsItems": [record_json(n) for n in news_items_for(conn, company)]}

    @app.post("/api/companies/{symbol}/news-items", status_code=201)
    def post_news_item(symbol: str, body: NewsItemPost, writer: WriterOf) -> dict[str, Any]:
        """Record the news item; a kill criterion it names must be the company's."""
        at = clock()
        with (
            closing(conn_factory()) as conn,
            _refusals("news item"),
            transaction(conn, immediate=True),
        ):
            company = company_of(conn, symbol)
            require_method(conn, company)
            with _refusals("kill criterion", company):
                item_id = add_news_item(
                    conn,
                    company,
                    body.day,
                    body.headline,
                    body.source,
                    body.text,
                    writer,
                    at,
                    body.kill_criterion_id,
                )
            item = news_item_row(conn, item_id)
            assert item is not None  # written in this transaction
            summary = gist(item.headline)
            _record(conn, writer, at, "news-item", item.symbol, "news_items", item.id, summary)
            return record_json(item)

    @app.get("/api/ledger")
    def ledger(
        symbol: str | None = None, limit: Annotated[int, Query(ge=1)] = 100
    ) -> dict[str, Any]:
        """The newest ``limit`` ledger rows, newest first: the company's, or every one."""
        with closing(conn_factory()) as conn, _refusals("ledger row"):
            company = None if symbol is None else company_of(conn, symbol)
            return {"entries": [record_json(e) for e in entries(conn, company, limit)]}

    @app.get("/api/companies/{symbol}/ledger")
    def company_ledger(symbol: str, limit: Annotated[int, Query(ge=1)] = 100) -> dict[str, Any]:
        """The company's newest ``limit`` ledger rows, newest first."""
        return ledger(symbol, limit)


def company_of(conn: sqlite3.Connection, text: str) -> str:
    """The main ticker of the company of the ticker ``text`` names, in the store's form (spec
    2026-12-02 share classes, 5.10; ``store.tickers.main_ticker``), the ticker itself where it
    stands alone: a route that acts on the company reads it before anything else, so the record
    is written, and the company read, under the ticker the engine values it through.
    ``ValueError`` for text that is not a symbol."""
    return main_ticker(conn, exchange_symbol(text))


def _require_report(conn: sqlite3.Connection, report_id: int, symbol: str) -> None:
    """A complete names a published report of the item's company, written under any of its
    tickers (``same_company``): 404 for any other."""
    found = report_row(conn, report_id)
    if found is None or not same_company(conn, found.symbol, symbol):
        raise HTTPException(404, f"no report {report_id} for {symbol}")


def _record_post(conn: sqlite3.Connection, writer: Writer, at: datetime, item: WorkItem) -> None:
    summary = f"{item.mode} posted" + (f": {gist(item.note)}" if item.note.strip() else "")
    _record_item(conn, writer, at, "work-item", item, summary)


def _record_item(
    conn: sqlite3.Connection,
    writer: Writer,
    at: datetime,
    kind: str,
    item: WorkItem,
    summary: str,
) -> None:
    """The ledger row of a write to the work item, which it also rests on."""
    _record(conn, writer, at, kind, item.symbol, "work_items", item.id, summary, item.id)


def _record_criterion(
    conn: sqlite3.Connection,
    writer: Writer,
    at: datetime,
    criterion: KillCriterionRow,
    summary: str,
) -> None:
    """The ledger row of a write to the kill criterion."""
    table = "kill_criteria"
    _record(conn, writer, at, "kill-criterion", criterion.symbol, table, criterion.id, summary)


def _record(
    conn: sqlite3.Connection,
    writer: Writer,
    at: datetime,
    kind: str,
    symbol: str,
    ref_table: str,
    ref_id: int,
    summary: str,
    work_item_id: int | None = None,
) -> None:
    """The write's ledger row, in the caller's transaction, naming the company's main ticker
    and resting on its latest snapshot, whichever of the company's tickers the record was written
    under (spec 2026-12-02 share classes, 5.10): a linked ticker's latest is a copy."""
    symbol = main_ticker(conn, symbol)
    snapshot = latest_snapshot(conn, symbol)
    record(
        conn,
        writer,
        at,
        kind,
        symbol,
        ref_table,
        ref_id,
        snapshot_id=None if snapshot is None else snapshot.id,
        work_item_id=work_item_id,
        summary=summary,
    )


def gist(text: str) -> str:
    """The text's first line, cut to ``_GIST`` characters, for a ledger summary."""
    lines = text.strip().splitlines()
    line = lines[0] if lines else ""
    return line if len(line) <= _GIST else line[: _GIST - 1] + "…"


def _plain(value: Any) -> Any:
    """A date or a time as ISO text; anything else as it is."""
    return value.isoformat() if isinstance(value, date) else value
