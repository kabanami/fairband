"""The MCP server (spec 2026-11-06 Tier 2, 6, 7 and 15): ``fairband mcp``, a stdio process the
agent host starts. It holds no database connection and no key: every tool is one or two calls to
the web API (``FairbandClient``), tools only, no resources or prompts. The tools are spec 15's,
in its order (``TOOL_NAMES``), each with a one-sentence description and the arguments the spec
names. The filings access spec (2026-11-11, 6) adds ``quarters``, the stored quarters, after
``financials`` among the reads, and the filing reads, ``filings``, ``filing_report`` and
``filing_search``, after the pass-throughs: each is one call to its route (``quarters`` to
``fairband.web.reports_api``'s, the filing reads to ``fairband.web.filings_api``'s) and answers
the route's JSON. The moat table's spec (2026-11-19, 8.6) adds ``moat_set`` among the writes,
before ``override_add``: one ``PUT`` to the moat class's route (``fairband.web.moat_api``), the
class sent as ``class``, so the agent records its verdict and the company is valued again.
The four watchlist writes (B-402) come last: ``watchlist_create``, ``watchlist_rename``,
``watchlist_add`` and ``watchlist_remove``, each one call to its route
(``fairband.web.watchlists_api``) that answers the list. A list is named by its id, as
``watchlists`` gives it. No tool deletes a list: a deleted list does not come back, so the delete
is the page's. A list keeps no author, so these writes, unlike the others, are recorded under no
name. The slides view's spec (2026-12-17, 11, 12 and 15) adds ``slides`` after ``report``, the
read of a report's deck, and ``slides_submit`` after ``report_submit``, its write, each one call
to its route (``fairband.web.slides_api``).

Beside its sentence each tool carries its annotations, what it does to the store (``_READ``,
``_FETCH``, ``_WRITE``, ``_WRITE_FETCH``, ``_WRITE_ONCE``, ``_REPLACE`` and ``_REFRESH``), and each
argument its description in the input schema, so a host or a tool directory reads a tool's effect
and its arguments without the playbook. A tool is marked destructive only where no record keeps
what it replaced or removed, ``watchlist_rename`` and ``watchlist_remove``: every other write adds
a record or moves a state.

A tool answers the API's JSON, an object; ``watchlists``, whose route answers a list, answers it as
``{"watchlists": [...]}``. A refusal is ``{"refused": <the API's sentence>, "status":
<code>}`` with the rest of the API's answer beside it: a refused override's record, a rejected
report's findings. A server that does not answer is ``{"refused": <the client's sentence>}``,
``NOT_RUNNING``, or ``NO_ANSWER`` when the call reached it and timed out.

``identify(agent)`` keeps the model identifier the agent runs as for the MCP process, with the
client's name and version from the handshake (``clientInfo``), and every later call carries them
(``fairband.web.identity``); a write tool called before it answers ``{"refused": IDENTIFY_FIRST}``
and calls nothing. An identifier that is not printable ASCII answers ``{"refused": NOT_ASCII}``
and leaves the identity as it was; a client name or version that is not leaves the client out.
The reads and the vendor pass-throughs need no identity.

Spec 15 names the arguments; a record inside one (a part, an evidence item, a section's cite, a
judgment, a news item) may name its keys as the spec does (``terminal_growth``,
``kill_criterion_id``) or as the API does (``terminalGrowth``): each key is sent camelCase, as the
API reads them. ``slides_submit``'s fields are sent as written: the document's keys are its own,
``reasons_for``, and the check refuses a key it does not name. A symbol in a path is upper-cased
and must be letters, digits, dots and dashes with a letter or a digit among them, else the tool
answers ``{"refused": BAD_SYMBOL}`` and calls nothing: a slash or a dot segment (``..``) would
reach another route. A section is sent escaped, as one path segment. ``report`` without an id reads
the company's latest report: its revisions newest first, then the first whole; with none,
``{"refused": "no report for <symbol>", "status": 404}``. ``methodology`` without a section lists
the page's sections (``GET /api/methodology``).

Every tool takes any ticker of a company (spec 2026-12-02 share classes, 5.11), as its route does:
a write and a read of the company's data or records answer under its main ticker, and
``price_history``, ``multiples_history`` and the six pass-throughs (``transcript``, ``news``,
``segments``, ``insider_trades``, ``transcript_dates`` and ``dcf``) answer for the ticker named.
``company`` is two calls where the ticker named is not its company's main ticker: its read names
the main ticker (``mainTicker``), and the tool answers the main ticker's read, whose
``otherTickers`` lists the company's other tickers as the route gives them.

Two tools answer less than their route, since the route's answer overflows a host's result and is
saved to a file the agent then reads: ``multiples_history`` keeps the last point of each month of
each series (the daily series runs to about 2,500 points over ten years) and the statistics and
the rest of the series as the API answers them, every point with ``daily``; ``report_submit``
answers a published report's ``id``, ``symbol``, ``createdAt`` and ``workItemId`` alone, and
``report(symbol, id)`` reads it whole; a rejected report's findings are answered as the API
answers them.

The command's ``httpx.Client`` (``loopback``) reads no proxy or other setting from the
environment, so a proxy variable never takes a call meant for the loopback.
"""

import re
from collections.abc import Callable
from typing import Annotated, Any, Literal
from urllib.parse import quote

import httpx
from mcp.server.mcpserver import Context, MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field
from pydantic.alias_generators import to_camel

from fairband import __version__
from fairband.engine.overrides import Lifetime
from fairband.mcp.client import TIMEOUT_S, FairbandClient, Refused, ServerDown
from fairband.policy import Moat
from fairband.refresh.run import Kind
from fairband.store.inbox import Mode, State
from fairband.store.research import CriterionState, Unit
from fairband.web.identity import IDENTIFY_FIRST

BAD_SYMBOL = "a symbol is letters, digits, dots and dashes"
# A letter or a digit among them, so no symbol is a dot segment ("." or "..").
_SYMBOL = re.compile(r"[A-Z0-9.\-]*[A-Z0-9][A-Z0-9.\-]*")
INSTRUCTIONS = (
    "Call identify with the model identifier you run as before any write; every write is recorded"
    " under it."
)
TOOL_NAMES: tuple[str, ...] = (
    # 15.2, the reads
    "screen",
    "company",
    "financials",
    "quarters",  # spec 2026-11-11 filings access, 6 and 7.1
    "financial_tables",
    "estimates",
    "price_history",
    "multiples_history",
    "peers",
    "watchlists",
    "inbox_list",
    "reports",
    "report",
    "slides",  # spec 2026-12-17 slides view, 12
    "notes",
    "findings",
    "guidance",
    "overrides",
    "reviews",
    "secondary",
    "kill_criteria",
    "news_items",
    "ledger",
    "review_log",
    "policy",
    "methodology",
    "refresh_status",
    "portfolio",  # spec 2026-12-09 portfolio, 12.2
    "portfolio_transactions",
    # 15.3, the vendor pass-throughs
    "transcript",
    "news",
    "segments",
    "insider_trades",
    "transcript_dates",
    "dcf",
    # spec 2026-11-11 filings access, 6, the filing reads
    "filings",
    "filing_report",
    "filing_search",
    # 15.4, the writes
    "identify",
    "inbox_post",
    "inbox_claim",
    "inbox_complete",
    "inbox_decline",
    "note_add",
    "finding_add",
    "guidance_add",
    "moat_set",  # spec 2026-11-19 8.6
    "override_add",
    "override_drop",
    "review_again",  # spec 2026-11-23 held reviewed value, 5.6
    "secondary_valuation",
    "sensitivity",
    "derive",
    "report_submit",
    "slides_submit",  # spec 2026-12-17 slides view, 11
    "kill_criterion_add",
    "kill_criterion_set",
    "news_item_add",
    "refresh_start",
    "refresh_cancel",
    "watchlist_create",  # B-402
    "watchlist_rename",
    "watchlist_add",
    "watchlist_remove",
)

# What a tool does to the store, for a host that reads the annotations beside the sentence
# (module docstring). A read of the store changes nothing and calls no vendor.
_READ = ToolAnnotations(read_only_hint=True, open_world_hint=False)
# A read that fetches FMP's answer and stores it, so a report can cite it; a repeat inside the
# reuse window answers the stored copy.
_FETCH = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=True
)
# A write that adds a record or moves a state, with what was there before kept on record.
_WRITE = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False
)
# Such a write that may fetch FMP's answer and store it first: the slides' write reads the filing
# reports of a deck's quarter by segment.
_WRITE_FETCH = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=True
)
# Such a write whose repeat changes nothing more.
_WRITE_ONCE = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)
# A write with no record of what it replaced or removed: a watchlist keeps no author.
_REPLACE = ToolAnnotations(
    read_only_hint=False, destructive_hint=True, idempotent_hint=True, open_world_hint=False
)
# The refresh, which calls the vendor.
_REFRESH = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=True
)

# The arguments several tools share, each with the description its input schema carries.
Symbol = Annotated[
    str, Field(description="A ticker of the company, in any case, such as AAPL or brk.b.")
]
Evidence = Annotated[
    list[dict[str, Any]],
    Field(
        description="One evidence item or more, each {kind, ref, note}: kind is filing,"
        " transcript, url, vendor, base-rate, finding or guidance, and ref says where, such as"
        " 10-K 2025, Item 7, a URL, response:<id> for a stored vendor response, a finding's id"
        " or guidance:<id>."
    ),
]
Currency = Annotated[
    str | None,
    Field(
        description="Three capital letters, on a money figure that is not in the company's"
        " reporting currency; left out otherwise."
    ),
]
WatchlistId = Annotated[int, Field(description="The list's id, as watchlists gives it.")]
ReportId = Annotated[
    int, Field(description="The id of the report, as report_submit and reports answer it.")
]


def main(port: int) -> None:
    """Serve the tools over stdio against the web server on 127.0.0.1:``port`` until the host
    closes the pipe."""
    with loopback(port) as http:
        build_server(FairbandClient(http)).run("stdio")


def loopback(port: int) -> httpx.Client:
    """The client of the web server on 127.0.0.1:``port``: no proxy or other setting from the
    environment, and ``TIMEOUT_S``."""
    return httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=TIMEOUT_S, trust_env=False)


class _Unsent(Exception):
    """A call refused before it is sent: its sentence."""


_SERIES = ("pe", "peForward")  # the multiples history's series
_PUBLISHED = ("id", "symbol", "createdAt", "workItemId")  # what report_submit answers of a report


def _month_ends(answered: dict[str, Any]) -> dict[str, Any]:
    """The multiples history with each series' points thinned to the last point of each calendar
    month, oldest first as the points are; the refs stay, since the route serves every point. A
    refusal, or a series the read could not serve, stays as it is."""
    out = dict(answered)
    for name in _SERIES:
        series = out.get(name)
        if isinstance(series, dict) and isinstance(series.get("points"), list):
            kept: dict[str, Any] = {}
            for point in series["points"]:
                kept[str(point["day"])[:7]] = point  # a later point of the month replaces it
            out[name] = series | {"points": list(kept.values())}
    return out


def _published(answered: dict[str, Any]) -> dict[str, Any]:
    """A published report's answer cut to ``_PUBLISHED``; a refusal as it is."""
    report = answered.get("report")
    if not isinstance(report, dict):
        return answered
    return {"report": {key: report.get(key) for key in _PUBLISHED}}


def build_server(client: FairbandClient) -> MCPServer:
    """The server with spec 15's tools, each a call through ``client``."""
    server = MCPServer("fairband", version=__version__, instructions=INSTRUCTIONS)

    def answer(call: Callable[[], Any]) -> dict[str, Any]:
        """The call's JSON, or its refusal (module docstring)."""
        try:
            answered: dict[str, Any] = call()
        except Refused as exc:
            return {"refused": exc.detail, "status": exc.status, **exc.extra}
        except (ServerDown, _Unsent) as exc:
            return {"refused": str(exc)}
        return answered

    def write(call: Callable[[], Any]) -> dict[str, Any]:
        """The write's answer; refused, with no call, before ``identify``."""
        if not client.identified:
            return {"refused": IDENTIFY_FIRST}
        return answer(call)

    # 15.2, the reads

    @server.tool(
        description="The Screen's rows from the stored valuations, each with its fair value, band,"
        " buy and trim levels, price to value, designation, phase, flags and Quality rank from 0"
        " to 100, 100 best (`quality` and its five parts in `qualityParts`, each unrounded where"
        " the page shows its whole number, rounded half up, and the reason a company has none in"
        " `qualityNote`), sorted by a row key; start here to find or rank companies, then read one"
        " in full with company.",
        annotations=_READ,
    )
    def screen(
        sort: Annotated[
            str | None,
            Field(
                description="The row key to sort by, such as ticker (the default), fairValue,"
                " price, priceToValue, marketCap, quality or designation. Rows with no value for"
                " it come last; an unknown key is refused."
            ),
        ] = None,
        direction: Annotated[
            Literal["asc", "desc"] | None,
            Field(description="The order: asc (the default) or desc."),
        ] = None,
    ) -> dict[str, Any]:
        return answer(lambda: client.get("/api/screen", {"sort": sort, "dir": direction}))

    @server.tool(
        description="The company's latest snapshot in full: value, levels, inputs, intermediates,"
        " phase and flags; its universe row; its row of the moat table, the class in force and"
        " whose it is (`moatClass`); its Quality rank with its five parts, its measures and its"
        " group, or the reason it has none (`quality`, null for a company with no record); the"
        " reporting currency (`currency`), the ADR flag"
        " (`isAdr`), the whole number Fairband found between FMP's stored share count and the"
        " quote's (`adrRatio`, null where the counts agree) and the exchange rate and its date"
        " (`fxRate`, `fxDate`) its figures are read by; and the company brief, FMP's paragraph on"
        " what the company does; a company can have several tickers: the answer is its main"
        " ticker's (`mainTicker`), whichever you name, and `otherTickers` lists the others.",
        annotations=_READ,
    )
    def company(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: _main_read(client, symbol))

    @server.tool(
        description="The company's fiscal years, trailing figures and balance years from the"
        " stored annual statements, each figure with its fact: ref to cite; quarters gives the"
        " newest eight quarters and financial_tables the tables of a report's sections 4 and 5.",
        annotations=_READ,
    )
    def financials(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "financials")))

    @server.tool(
        description="The company's newest eight stored quarters, oldest first, by their fiscal"
        " label (2027-Q1), each line with its ref.",
        annotations=_READ,
    )
    def quarters(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "quarters")))

    @server.tool(
        description="The six tables of a report's section 4, with their columns (the five fiscal"
        " years, the trailing twelve months and the consensus years where a table has them),"
        " and the quarters table of section 5 (the newest eight stored periods), each cell with"
        " its ref to cite.",
        annotations=_READ,
    )
    def financial_tables(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "financial-tables")))

    @server.tool(
        description="The stored analyst consensus for the company by quarter and by fiscal year,"
        " each figure with its estimate: ref to cite; it reads the store alone, and"
        " financial_tables shows the consensus years beside the fiscal years.",
        annotations=_READ,
    )
    def estimates(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "estimates")))

    @server.tool(
        description="The company's stored daily closing prices, oldest first, each with its"
        " close: ref to cite; years keeps the latest years only, and multiples_history gives the"
        " P/E over time.",
        annotations=_READ,
    )
    def price_history(
        symbol: Symbol,
        years: Annotated[
            int | None,
            Field(description="Keep the latest this many years; every stored close when left out."),
        ] = None,
    ) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "price-history"), {"years": years}))

    @server.tool(
        description="The trailing P/E Fairband builds from FMP's daily closes and quarterly EPS"
        " and the forward P/E of its own log, over the ten years on file, the last point of each"
        " month (every daily point with daily), with their average, median, high and low, each"
        " with its ref.",
        annotations=_FETCH,
    )
    def multiples_history(
        symbol: Symbol,
        daily: Annotated[
            bool,
            Field(
                description="True answers every daily point, about 2,500 a series, which can"
                " overflow a host's result; false, the default, the last point of each month."
            ),
        ] = False,
    ) -> dict[str, Any]:
        answered = answer(lambda: client.get(_company(symbol, "multiples-history")))
        return answered if daily else _month_ends(answered)

    @server.tool(
        description="The company's mature peers with their figures, each with its peer: ref to"
        " cite, and where the list of peers came from; read it to set the company beside its"
        " peers in a report.",
        annotations=_READ,
    )
    def peers(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "peers")))

    @server.tool(
        description="The owner's watchlists, each with its name, its tickers and the id that"
        " watchlist_rename, watchlist_add and watchlist_remove name it by; read it before any of"
        " the three.",
        annotations=_READ,
    )
    def watchlists() -> dict[str, Any]:
        return answer(lambda: {"watchlists": client.get("/api/watchlists")})

    @server.tool(
        description="The work items, newest first, or those in one state: pending, claimed, done,"
        " declined or dropped.",
        annotations=_READ,
    )
    def inbox_list(
        state: Annotated[
            State | None,
            Field(description="Keep the items in this state alone; every item when left out."),
        ] = None,
    ) -> dict[str, Any]:
        return answer(lambda: client.get("/api/inbox", {"state": state}))

    @server.tool(
        description="The company's published reports, newest first, without their text.",
        annotations=_READ,
    )
    def reports(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "reports")))

    @server.tool(
        description="One published report whole, with its sections, judgments and appendixes:"
        " the one with the id given, or the company's latest when id is left out; reports lists"
        " the company's reports without their text.",
        annotations=_READ,
    )
    def report(
        symbol: Symbol,
        id: Annotated[
            int | None,
            Field(
                description="The report's id, as reports gives it; the company's latest report"
                " when left out."
            ),
        ] = None,
    ) -> dict[str, Any]:
        def read() -> Any:
            if id is not None:
                return client.get(f"/api/reports/{id}")
            listed = client.get(_company(symbol, "reports"))["reports"]
            if not listed:
                raise Refused(404, f"no report for {_symbol(symbol)}")
            return client.get(f"/api/reports/{listed[0]['id']}")

        return answer(read)

    @server.tool(
        description="Read the slides of a report: each slide's fields as written, with the figures"
        " and the series the page draws beside them, the quarter by segment's table as the write"
        " read it from the filing reports; a report with no slides says so.",
        annotations=_READ,
    )
    def slides(report_id: ReportId) -> dict[str, Any]:
        return answer(lambda: client.get(f"/api/reports/{report_id}/slides"))

    @server.tool(
        description="The notes written on the company with note_add, newest first, each with the"
        " override it is tied to, if any; a note is a free remark, and findings holds the facts a"
        " report can cite.",
        annotations=_READ,
    )
    def notes(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "notes")))

    @server.tool(
        description="The facts and figures recorded for the company from outside Fairband with"
        " finding_add, each with its source, date, value, unit and currency, cited in a report as"
        " finding:<id>; news_items holds the recorded news and guidance the company's own"
        " outlook.",
        annotations=_READ,
    )
    def findings(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "findings")))

    @server.tool(
        description="The company's guidance records, newest first, each with its midpoint, its"
        " step and the newer record that superseded it, if any.",
        annotations=_READ,
    )
    def guidance(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "guidance")))

    @server.tool(
        description="The company's overrides of the engine's inputs, newest first, each with its"
        " tag, its state (applied, dropped or one of the refusals) and whose it is, an agent's or"
        " the owner's; read it before override_add or override_drop to see what is in force.",
        annotations=_READ,
    )
    def overrides(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "overrides")))

    @server.tool(
        description="The company's reviews, newest first, each with its kind (made, held or"
        " reading) and its bridge, the change from the mechanical value by override, and `held`,"
        " the state of the review the company holds; review_log sets the reviews of every company"
        " beside the price.",
        annotations=_READ,
    )
    def reviews(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "reviews")))

    @server.tool(
        description="The company's secondary valuations, newest first, each a discounted cash"
        " flow or a sum of parts stored by secondary_valuation, with its value a share and levels"
        " in US dollars and the exchange rate it ran at (`fxRate`).",
        annotations=_READ,
    )
    def secondary(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "secondary")))

    @server.tool(
        description="The company's kill criteria, the events that would prove the view on it"
        " wrong, each with its state (open, triggered or retired) and, where it has one, its"
        " threshold, unit and currency; kill_criterion_add records one and kill_criterion_set"
        " moves its state.",
        annotations=_READ,
    )
    def kill_criteria(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "kill-criteria")))

    @server.tool(
        description="The dated news items recorded for the company with news_item_add or a"
        " report, each with its headline, source, text and the kill criterion it is tied to, if"
        " any; it reads the research record alone, where news fetches the vendor's recent stock"
        " news.",
        annotations=_READ,
    )
    def news_items(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_company(symbol, "news-items")))

    @server.tool(
        description="The ledger's newest rows, for one company or all: every write, who made it"
        " and what it rests on.",
        annotations=_READ,
    )
    def ledger(
        symbol: Annotated[
            str | None,
            Field(
                description="A ticker, to keep that company's rows alone; every company's when"
                " left out."
            ),
        ] = None,
        limit: Annotated[
            int | None,
            Field(description="The number of newest rows, 1 or more; 100 when left out."),
        ] = None,
    ) -> dict[str, Any]:
        return answer(lambda: client.get("/api/ledger", {"symbol": symbol, "limit": limit}))

    @server.tool(
        description="The review log, newest first, for one company or all: each review's"
        " mechanical and reviewed value beside the price, and the stance of the company's newest"
        " report at the time; reviews gives one company's reviews with their bridges.",
        annotations=_READ,
    )
    def review_log(
        symbol: Annotated[
            str | None,
            Field(
                description="A ticker, to keep that company's reviews alone; every company's when"
                " left out."
            ),
        ] = None,
    ) -> dict[str, Any]:
        return answer(lambda: client.get("/api/review-log", {"symbol": symbol}))

    @server.tool(
        description="The policy values in force, the settings the valuation engine reads such as"
        " the hurdle rate and the thresholds, the user's settings over the file's, each with its"
        " source; methodology explains in plain words what they do.",
        annotations=_READ,
    )
    def policy() -> dict[str, Any]:
        return answer(lambda: client.get("/api/policy"))

    @server.tool(
        description="One section of the Methodology page in plain words with the live values, or"
        " the list of sections when section is left out; call it without a section first and take"
        " a section's name from the list.",
        annotations=_READ,
    )
    def methodology(
        section: Annotated[
            str | None,
            Field(
                description="A section's name, as the list of sections gives it; the list itself"
                " when left out."
            ),
        ] = None,
    ) -> dict[str, Any]:
        path = "/api/methodology" if section is None else f"/api/methodology/{_segment(section)}"
        return answer(lambda: client.get(path))

    @server.tool(
        description="The running refresh's progress, or the last refresh's record when none runs.",
        annotations=_READ,
    )
    def refresh_status() -> dict[str, Any]:
        return answer(lambda: client.get("/api/refresh/current"))

    # spec 2026-12-09 portfolio, 12.2: the owner's portfolio, which a company's report does not read

    @server.tool(
        description="The owner's holdings, cash and totals at the stored prices, for a review of"
        " his portfolio he asked for.",
        annotations=_READ,
    )
    def portfolio() -> dict[str, Any]:
        return answer(lambda: client.get("/api/portfolio"))

    @server.tool(
        description="The owner's transactions, newest first, each with its effect on cash and a"
        " sale's realised gain, and the splits as lines.",
        annotations=_READ,
    )
    def portfolio_transactions(
        limit: Annotated[
            int | None,
            Field(
                description="Keep the newest this many transactions; the whole list when left out."
            ),
        ] = None,
    ) -> dict[str, Any]:
        return answer(lambda: client.get("/api/portfolio/transactions", {"limit": limit}))

    # 15.3, the vendor pass-throughs: fetched by the server, stored so a report can cite them

    @server.tool(
        description="The earnings call transcript of one fiscal quarter from FMP, stored so a"
        " report can cite it; take the year and the quarter from transcript_dates, and on FMP's"
        " Premium plan, which serves no earnings calls, it is refused.",
        annotations=_FETCH,
    )
    def transcript(
        symbol: Symbol,
        year: Annotated[
            int, Field(description="The call's fiscal year, as transcript_dates gives it.")
        ],
        quarter: Annotated[
            int,
            Field(description="The call's fiscal quarter, 1 to 4, as transcript_dates gives it."),
        ],
    ) -> dict[str, Any]:
        params = {"year": year, "quarter": quarter}
        return answer(lambda: client.get(_vendor("transcript", symbol), params))

    @server.tool(
        description="Recent stock news from FMP, 20 items or limit up to 100, stored so a report"
        " can cite it.",
        annotations=_FETCH,
    )
    def news(
        symbol: Symbol,
        limit: Annotated[
            int | None,
            Field(description="The number of items: 20 when left out, 100 at most."),
        ] = None,
    ) -> dict[str, Any]:
        return answer(lambda: client.get(_vendor("news", symbol), {"limit": limit}))

    @server.tool(
        description="Revenue by product and by region from FMP, stored so a report can cite it.",
        annotations=_FETCH,
    )
    def segments(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_vendor("segments", symbol)))

    @server.tool(
        description="The newest insider trades from FMP, 25 or limit up to 100, with tradeCount,"
        " the trades on file; stored so a report can cite them.",
        annotations=_FETCH,
    )
    def insider_trades(
        symbol: Symbol,
        limit: Annotated[
            int, Field(description="The number of newest trades: 25 by default, 100 at most.")
        ] = 25,
    ) -> dict[str, Any]:
        return answer(lambda: client.get(_vendor("insider-trades", symbol), {"limit": limit}))

    @server.tool(
        description="The fiscal year, quarter and date of every earnings call FMP has on file,"
        " newest first, stored so a report can cite it; call it before transcript to find the"
        " newest call, and on FMP's Premium plan, which serves no earnings calls, it is refused.",
        annotations=_FETCH,
    )
    def transcript_dates(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_vendor("transcript-dates", symbol)))

    @server.tool(
        description="FMP's discounted cash flow value and its levered one, read only where"
        " neither the route nor the review values the company, as a cross-check on the secondary"
        " valuation, stored so a report can cite it.",
        annotations=_FETCH,
    )
    def dcf(symbol: Symbol) -> dict[str, Any]:
        return answer(lambda: client.get(_vendor("dcf", symbol)))

    # spec 2026-11-11 filings access, 6, the filing reads: FMP's, fetched and stored by the server

    @server.tool(
        description="The company's filings from FMP, newest first, each with its form type, its"
        " dates and its links, over the last year and without the ownership forms unless"
        " from_date, to_date or forms say otherwise.",
        annotations=_FETCH,
    )
    def filings(
        symbol: Symbol,
        forms: Annotated[
            str | None,
            Field(
                description="A comma list of form types, matched whole in any case"
                " (10-K,10-Q,8-K), or all. Left out: every form but the ownership forms 3, 4, 5"
                " and 144 and their amendments, which insider_trades serves."
            ),
        ] = None,
        from_date: Annotated[
            str | None,
            Field(
                description="The window's first day, an ISO date; 365 days before to_date when"
                " left out."
            ),
        ] = None,
        to_date: Annotated[
            str | None,
            Field(description="The window's last day, an ISO date; today when left out."),
        ] = None,
        from_row: Annotated[
            int | None,
            Field(
                description="The first filing of the page, 0 when left out; pass the answer's"
                " nextRow for the next page."
            ),
        ] = None,
    ) -> dict[str, Any]:
        params = {"forms": forms, "from": from_date, "to": to_date, "fromRow": from_row}
        return answer(lambda: client.get(_company(symbol, "filings"), params))

    @server.tool(
        description="A 10-Q or a 10-K from FMP a part at a time, by the arguments given: the"
        " reports on file, a report's sheets (year and period), a sheet's rows (and sheet) or one"
        " cell's text (and row); cite a cell as its row's rowRef plus /<col>, never built by hand.",
        annotations=_FETCH,
    )
    def filing_report(
        symbol: Symbol,
        year: Annotated[
            int | None,
            Field(
                description="The report's fiscal year, from the list this tool answers without"
                " year and period; it goes with period."
            ),
        ] = None,
        period: Annotated[
            str | None,
            Field(
                description="FY for a 10-K, or Q1 to Q4 for a 10-Q, from the same list; it goes"
                " with year."
            ),
        ] = None,
        sheet: Annotated[
            str | None,
            Field(description="A sheet's name as the sheet list gives it, to read its rows."),
        ] = None,
        from_row: Annotated[
            int | None,
            Field(
                description="The first sheet or row of the page, 0 when left out; pass the"
                " answer's nextRow for the next page."
            ),
        ] = None,
        row: Annotated[
            int | None,
            Field(
                description="A row's index in the sheet, from 0, to read one cell's text; it"
                " needs sheet."
            ),
        ] = None,
        col: Annotated[
            int | None,
            Field(description="The cell's index in its row, from 0; 0 when left out."),
        ] = None,
        offset: Annotated[
            int | None,
            Field(
                description="Where in the cell's text the page starts, 0 when left out; pass the"
                " answer's nextOffset for the next page."
            ),
        ] = None,
    ) -> dict[str, Any]:
        params = {
            "year": year,
            "period": period,
            "sheet": sheet,
            "fromRow": from_row,
            "row": row,
            "col": col,
            "offset": offset,
        }
        return answer(lambda: client.get(_company(symbol, "filing-report"), params))

    @server.tool(
        description="The rows of one filing report from FMP whose label or a cell holds a text,"
        " case-blind, at most 20, each with an excerpt, its number cells and its rowRef; cite a"
        " cell as its row's rowRef plus /<col>, never built by hand.",
        annotations=_FETCH,
    )
    def filing_search(
        symbol: Symbol,
        year: Annotated[
            int, Field(description="The report's fiscal year, as filing_report lists it.")
        ],
        period: Annotated[
            str,
            Field(description="FY for a 10-K, or Q1 to Q4 for a 10-Q, as filing_report lists it."),
        ],
        text: Annotated[
            str,
            Field(
                description="The text to find, three characters or more, in any case; a number is"
                " found with or without its commas."
            ),
        ],
    ) -> dict[str, Any]:
        params = {"year": year, "period": period, "text": text}
        return answer(lambda: client.get(_company(symbol, "filing-report/search"), params))

    # 15.4, the writes

    @server.tool(
        description="Name the model identifier you run as, such as claude-opus-5-5; every write"
        " after it is recorded under it.",
        annotations=_WRITE_ONCE,
    )
    def identify(
        agent: Annotated[
            str,
            Field(
                description="The model identifier you run as, in printable ASCII, such as"
                " claude-opus-5-5."
            ),
        ],
        ctx: Context,
    ) -> dict[str, Any]:
        name, version = _client_info(ctx)
        try:
            client.identify(agent, name, version)
        except ValueError as exc:
            return {"refused": str(exc)}
        return {"agent": agent, "client": client.client}

    @server.tool(
        description="Post a work item that asks for research on a company, its mode valuation"
        " review or full report, its note the request in the requester's own words on one line"
        " with no commentary; it waits as pending until an agent takes it with inbox_claim.",
        annotations=_WRITE,
    )
    def inbox_post(
        symbol: Symbol,
        mode: Annotated[Mode, Field(description="The work asked for.")],
        note: Annotated[
            str,
            Field(
                description="The request in the requester's own words, on one line, with no"
                " commentary and without the mode."
            ),
        ] = "",
    ) -> dict[str, Any]:
        body = {"symbol": symbol, "mode": mode, "note": note}
        return write(lambda: client.post("/api/inbox", body))

    @server.tool(
        description="Claim the work item named, or the oldest pending one when none is named,"
        " under the identity you gave; naming an item another agent claimed takes it over, and"
        " inbox_complete or inbox_decline ends the claim.",
        annotations=_WRITE,
    )
    def inbox_claim(
        item_id: Annotated[
            int | None,
            Field(
                description="The work item's id, as inbox_list gives it; the oldest pending item"
                " when left out."
            ),
        ] = None,
    ) -> dict[str, Any]:
        return write(lambda: client.post("/api/inbox/claim", {"itemId": item_id}))

    @server.tool(
        description="Complete an open work item with the published report of its company that"
        " answers it, by the id report_submit gave; where no report can be published, use"
        " inbox_decline.",
        annotations=_WRITE,
    )
    def inbox_complete(
        item_id: Annotated[int, Field(description="The work item's id, as inbox_list gives it.")],
        report_id: Annotated[
            int,
            Field(
                description="The id of the published report of the item's company, as"
                " report_submit answers it."
            ),
        ],
    ) -> dict[str, Any]:
        body = {"action": "complete", "reportId": report_id}
        return write(lambda: client.patch(f"/api/inbox/{item_id}", body))

    @server.tool(
        description="Decline a work item with the reason, in place of inbox_complete, where the"
        " research cannot be done or no report can be published; the item's state becomes"
        " declined.",
        annotations=_WRITE,
    )
    def inbox_decline(
        item_id: Annotated[int, Field(description="The work item's id, as inbox_list gives it.")],
        reason: Annotated[
            str, Field(description="Why the work cannot be done, in a sentence of your own.")
        ],
    ) -> dict[str, Any]:
        body = {"action": "decline", "reason": reason}
        return write(lambda: client.patch(f"/api/inbox/{item_id}", body))

    @server.tool(
        description="Add a free remark to the company as a note, tied to an override when one is"
        " named; a note is not cited, so a fact or a figure a report needs goes to finding_add.",
        annotations=_WRITE,
    )
    def note_add(
        symbol: Symbol,
        text: Annotated[str, Field(description="The note's words.")],
        override_id: Annotated[
            int | None,
            Field(
                description="The id of the company's override the note is about, as overrides"
                " gives it; left out, the note stands alone."
            ),
        ] = None,
    ) -> dict[str, Any]:
        body = {"text": text, "overrideId": override_id}
        return write(lambda: client.post(_company(symbol, "notes"), body))

    @server.tool(
        description="Record a figure or a fact from outside Fairband with its source {kind, ref,"
        " note}, so a report can cite it.",
        annotations=_WRITE,
    )
    def finding_add(
        symbol: Symbol,
        as_of: Annotated[
            str,
            Field(description="The date the fact describes, an ISO date such as 2026-09-30."),
        ],
        text: Annotated[str, Field(description="The fact, in a sentence.")],
        source: Annotated[
            dict[str, Any],
            Field(
                description="Where the fact is from, {kind, ref, note}: kind is filing,"
                " transcript, url, vendor or base-rate, and ref says where, such as 10-K 2025,"
                " Item 7 or a URL."
            ),
        ],
        value: Annotated[
            float | None,
            Field(
                description="The figure in its unit: a percent as a fraction (0.112 is 11.2%),"
                " money in full. Left out for a fact with no figure."
            ),
        ] = None,
        unit: Annotated[
            Unit | None, Field(description="The value's unit; it goes with value.")
        ] = None,
        period: Annotated[
            str | None,
            Field(
                description="The period the figure covers: a fiscal year (2025), a quarter"
                " (2026-Q2) or ttm."
            ),
        ] = None,
        currency: Currency = None,
    ) -> dict[str, Any]:
        body = {
            "asOf": as_of,
            "text": text,
            "source": _camel(source),
            "value": value,
            "unit": unit,
            "period": period,
            "currency": currency,
        }
        return write(lambda: client.post(_company(symbol, "findings"), body))

    @server.tool(
        description="Record a figure the company guided on a call for a future period, low and"
        " high equal for a point, so an override or a report can cite it as guidance:<id>.",
        annotations=_WRITE,
    )
    def guidance_add(
        symbol: Symbol,
        metric: Annotated[
            str,
            Field(
                description="What was guided: revenue, eps, net_income, operating_margin,"
                " free_cash_flow, capex, revenue_growth or eps_growth."
            ),
        ],
        period: Annotated[
            str,
            Field(
                description="The future period guided: a fiscal year (2027) or a quarter (2027Q1,"
                " no dash)."
            ),
        ],
        low: Annotated[
            float,
            Field(
                description="The low end in the metric's unit: money in full, a percent as a"
                " fraction. Equal to high for a point."
            ),
        ],
        high: Annotated[float, Field(description="The high end, in the same unit as low.")],
        basis: Annotated[
            str, Field(description="The basis of the figure: gaap, adjusted or constant-currency.")
        ],
        as_of: Annotated[str, Field(description="The date of the call, an ISO date.")],
        text: Annotated[str, Field(description="The company's sentence, verbatim.")],
        source: Annotated[
            str,
            Field(description="Where it was said: the transcript's response:<id>, or a filing."),
        ],
        currency: Currency = None,
    ) -> dict[str, Any]:
        body = {
            "metric": metric,
            "period": period,
            "low": low,
            "high": high,
            "basis": basis,
            "asOf": as_of,
            "text": text,
            "source": source,
            "currency": currency,
        }
        return write(lambda: client.post(_company(symbol, "guidance"), body))

    @server.tool(
        description="Record your verdict on the company's moat class, Wide, Narrow or None, with"
        " your reason and evidence, also when you agree with the class in force; the company is"
        " valued again at once.",
        annotations=_WRITE,
    )
    def moat_set(
        symbol: Symbol,
        moat_class: Annotated[Moat, Field(description="Your verdict on the moat.")],
        reason: Annotated[
            str, Field(description="Why, in a sentence of your own; a blank reason is refused.")
        ],
        evidence: Evidence,
    ) -> dict[str, Any]:
        body = {"class": moat_class, "reason": reason, "evidence": _camel(evidence)}
        return write(lambda: client.put(_company(symbol, "moat"), body))

    @server.tool(
        description="Override one input of the company's valuation with a reason and evidence"
        " [{kind, ref, note}], in place of an applied override of the same tag; answers its state"
        " and, when applied, the review with its bridge and `dropped`, the overrides the system"
        " dropped because the row's route no longer reads them; the moat class is set with"
        " moat_set, and the two rates are the owner's alone.",
        annotations=_WRITE,
    )
    def override_add(
        symbol: Symbol,
        tag: Annotated[
            str,
            Field(
                description="The input's tag, from the overrides table of the research playbook,"
                " such as shares.diluted, earnings.sbc or revenue.step_2."
            ),
        ],
        new: Annotated[
            float | str,
            Field(
                description="The input's new value, in the unit the tag takes: a percent as a"
                " fraction, money in the reporting currency."
            ),
        ],
        reason: Annotated[str, Field(description="Why, in a sentence of your own.")],
        evidence: Evidence,
        lifetime: Annotated[
            Lifetime,
            Field(description="lasting, or period-tied, which corrects the period named alone."),
        ],
        period: Annotated[
            str | None,
            Field(
                description="The fiscal year a period-tied override corrects, such as 2025; left"
                " out on a lasting one."
            ),
        ] = None,
    ) -> dict[str, Any]:
        body = {
            "tag": tag,
            "new": new,
            "reason": reason,
            "evidence": _camel(evidence),
            "lifetime": lifetime,
            "period": period,
        }
        return write(lambda: client.post(_company(symbol, "overrides"), body))

    @server.tool(
        description="Drop an applied override, with the reason; the review is recomputed over the"
        " rest, and `dropped` names the overrides the system dropped with it because the row's"
        " route no longer reads them.",
        annotations=_WRITE,
    )
    def override_drop(
        override_id: Annotated[
            int, Field(description="The applied override's id, as overrides gives it.")
        ],
        reason: Annotated[str, Field(description="Why, in a sentence of your own.")],
    ) -> dict[str, Any]:
        return write(lambda: client.delete(f"/api/overrides/{override_id}", {"reason": reason}))

    @server.tool(
        description="Make the company's review on its latest snapshot, over the overrides still"
        " applied and with no change of an input; with none applied it enters the mechanical"
        " value as the reviewed value, the call for an agent that agrees with the mechanical"
        " value, since a report on a valued company needs a review.",
        annotations=_WRITE,
    )
    def review_again(symbol: Symbol) -> dict[str, Any]:
        return write(lambda: client.post(_company(symbol, "review"), {}))

    @server.tool(
        description="Value the company a second way by a standard discounted cash flow where"
        " neither the route nor the review values it; refused where either does; from drivers"
        " {years, revenue_growth[], operating_margin[], tax_rate, sales_to_capital,"
        " terminal_growth}, or a sum of parts [{name, fcff, terminal_growth, note}]; with a reason"
        " and evidence.",
        annotations=_WRITE,
    )
    def secondary_valuation(
        symbol: Symbol,
        reason: Annotated[str, Field(description="Why, in a sentence of your own.")],
        evidence: Annotated[
            list[dict[str, Any]],
            Field(
                description="One evidence item or more, each {kind, ref, note}, as an override's."
                " The item that backs a debt or a cash you pass adds figure, debt or cash, and"
                " one item at least names no figure."
            ),
        ],
        drivers: Annotated[
            dict[str, Any] | None,
            Field(
                description="The path's drivers, rates as fractions: years is 3 to 15, and"
                " revenue_growth and operating_margin hold an entry for each year. Pass drivers"
                " or parts, not both."
            ),
        ] = None,
        parts: Annotated[
            list[dict[str, Any]] | None,
            Field(
                description="A sum of parts in place of drivers, each {name, fcff,"
                " terminal_growth, note}: fcff lists the free cash flows of years one to N in"
                " the reporting currency."
            ),
        ] = None,
        debt: Annotated[
            float | None,
            Field(
                description="A debt figure of your own, in the reporting currency, with an"
                " evidence item that backs it."
            ),
        ] = None,
        cash: Annotated[
            float | None,
            Field(
                description="A cash figure of your own, in the reporting currency, with an"
                " evidence item that backs it."
            ),
        ] = None,
    ) -> dict[str, Any]:
        body = {
            "reason": reason,
            "evidence": _camel(evidence),
            "drivers": _camel(drivers),
            "parts": _camel(parts),
            "debt": debt,
            "cash": cash,
        }
        return write(lambda: client.post(_company(symbol, "secondary"), body))

    @server.tool(
        description="Compute and store a grid of the route's value a share across the values of"
        " two inputs, at most five by five, cited in a report as sensitivity:<id>/<i>/<j>;"
        " nothing is overridden, so use override_add to change an input and derive for arithmetic"
        " on stored figures.",
        annotations=_WRITE,
    )
    def sensitivity(
        symbol: Symbol,
        row_tag: Annotated[
            str,
            Field(
                description="The tag of the input on the rows, one of the overrides table that"
                " the company's route reads, such as earnings.cycle_gap; it differs from col_tag."
            ),
        ],
        row_values: Annotated[
            list[float | str],
            Field(
                description="One to five values of the row input, in the unit an override of its"
                " tag takes."
            ),
        ],
        col_tag: Annotated[
            str,
            Field(description="The tag of the input on the columns, as row_tag; the two differ."),
        ],
        col_values: Annotated[
            list[float | str],
            Field(
                description="One to five values of the column input, in the unit an override of"
                " its tag takes."
            ),
        ],
    ) -> dict[str, Any]:
        body = {
            "rowTag": row_tag,
            "rowValues": row_values,
            "colTag": col_tag,
            "colValues": col_values,
        }
        return write(lambda: client.post(_company(symbol, "sensitivities"), body))

    @server.tool(
        description="Compute figures from refs by ratio, difference, sum, product, growth or"
        " cagr, [{operation, a, b, years}], one operand of each may be a fixed number of the"
        " server's list written number:<n>, each stored to cite as derived:<id>; use it for a"
        " figure of a report that no read answers directly.",
        annotations=_WRITE,
    )
    def derive(
        symbol: Symbol,
        derivations: Annotated[
            list[dict[str, Any]],
            Field(
                description="One derivation or more, each {operation, a, b, years}: operation is"
                " ratio (a ÷ b), difference (a − b), sum, product, growth (a ÷ b − 1) or cagr"
                " over years; a and b are refs, or one of them number:<n>."
            ),
        ],
    ) -> dict[str, Any]:
        body = {"derivations": _camel(derivations)}
        return write(lambda: client.post(_company(symbol, "derivations"), body))

    @server.tool(
        description="Submit a report with every quantity cited, once the overrides, findings and"
        " derivations it cites are stored: published whole, it answers the report's id, symbol,"
        " time and work item (report reads it whole); rejected whole, each finding to fix.",
        annotations=_WRITE,
    )
    def report_submit(
        symbol: Symbol,
        mode: Annotated[
            Mode, Field(description="The kind of report, which sets the sections it must hold.")
        ],
        stance: Annotated[str, Field(description="Your stance: buy, hold, trim or avoid.")],
        sections: Annotated[
            list[dict[str, Any]],
            Field(
                description="The report's sections in the template's order, each {heading,"
                " parts}: a part is a plain string or a cite {cite, ref, period}."
            ),
        ],
        judgments: Annotated[
            list[dict[str, Any]],
            Field(
                description="Your judgments, each {judgment, decision, override_id}: judgment is"
                " phase, moat, belief, roic or target_margin."
            ),
        ],
        kill_criteria: Annotated[
            list[dict[str, Any]] | None,
            Field(
                description="Kill criteria with no threshold, each {text}; record one with a"
                " threshold through kill_criterion_add before this call."
            ),
        ] = None,
        news_items: Annotated[
            list[dict[str, Any]] | None,
            Field(
                description="News items to record with the report, each {date, headline, source,"
                " text, kill_criterion_id}."
            ),
        ] = None,
        work_item_id: Annotated[
            int | None,
            Field(description="The id of the work item the report answers, if there is one."),
        ] = None,
    ) -> dict[str, Any]:
        body = {
            "mode": mode,
            "stance": stance,
            "sections": _camel(sections),
            "judgments": _camel(judgments),
            "killCriteria": _camel(kill_criteria or []),
            "newsItems": _camel(news_items or []),
            "workItemId": work_item_id,
        }
        return _published(write(lambda: client.post(_company(symbol, "reports"), body)))

    @server.tool(
        description="Submit the slides of a published report, the fields of reference/slides.md"
        " with every number one the report cites, at its rounding or a coarser one, and for the"
        " quarter by segment a map of the company's lines, whose figures the server reads from the"
        " company's filing reports, which can take a few seconds: stored whole, it answers the"
        " deck's id; rejected whole, each finding to fix.",
        annotations=_WRITE_FETCH,
    )
    def slides_submit(
        report_id: ReportId,
        fields: Annotated[
            dict[str, Any],
            Field(
                description="The fields document of reference/slides.md, version fairband-slides/1."
            ),
        ],
        cites: Annotated[
            list[dict[str, Any]] | None,
            Field(
                description="Cites the report does not hold, each {cite, ref, period}; only while"
                " the report's snapshotId is the id of the snapshot company(symbol) answers, or a"
                " later one that reprices it (a price refresh that moved only the price: the same"
                " data date and value); after a new valuation of the company leave them out."
            ),
        ] = None,
    ) -> dict[str, Any]:
        # the fields as written: their keys are the document's own (``reasons_for``), not camelCase
        body = {"fields": fields, "cites": cites or []}
        return write(lambda: client.post(f"/api/reports/{report_id}/slides", body))

    @server.tool(
        description="Add an open kill criterion to the company, the event that would prove the"
        " view wrong, with one threshold the author chose and its unit when one is given, cited"
        " as kill:<id> in Risks and kill criteria alone; record one with a threshold before"
        " report_submit and leave it out of that call's kill_criteria.",
        annotations=_WRITE,
    )
    def kill_criterion_add(
        symbol: Symbol,
        text: Annotated[
            str, Field(description="The measurable event that would prove the view wrong.")
        ],
        threshold: Annotated[
            float | None,
            Field(
                description="The line the event crosses, where you chose one; it goes with unit."
            ),
        ] = None,
        unit: Annotated[
            Unit | None, Field(description="The threshold's unit; it goes with threshold.")
        ] = None,
        currency: Currency = None,
    ) -> dict[str, Any]:
        body = {"text": text, "threshold": threshold, "unit": unit, "currency": currency}
        return write(lambda: client.post(_company(symbol, "kill-criteria"), body))

    @server.tool(
        description="Move a kill criterion to open, triggered or retired, with the reason; take"
        " its id from kill_criteria, and a move to the state it is in is refused.",
        annotations=_WRITE,
    )
    def kill_criterion_set(
        id: Annotated[int, Field(description="The criterion's id, as kill_criteria gives it.")],
        state: Annotated[CriterionState, Field(description="The state to move it to.")],
        reason: Annotated[str, Field(description="Why, in a sentence of your own.")],
    ) -> dict[str, Any]:
        body = {"state": state, "reason": reason}
        return write(lambda: client.patch(f"/api/kill-criteria/{id}", body))

    @server.tool(
        description="Record a dated news item for the company with its headline, source and text,"
        " tied to a kill criterion when one is named; it writes the research record that"
        " news_items reads, where news fetches the vendor's headlines.",
        annotations=_WRITE,
    )
    def news_item_add(
        symbol: Symbol,
        date: Annotated[str, Field(description="The item's date, an ISO date.")],
        headline: Annotated[str, Field(description="The item's headline.")],
        source: Annotated[
            str,
            Field(description="A URL, or a stored vendor response as response:<id>."),
        ],
        text: Annotated[str, Field(description="What happened, in a sentence or two.")],
        kill_criterion_id: Annotated[
            int | None,
            Field(
                description="The id of the kill criterion the item bears on, as kill_criteria"
                " gives it; left out when it bears on none."
            ),
        ] = None,
    ) -> dict[str, Any]:
        body = {
            "date": date,
            "headline": headline,
            "source": source,
            "text": text,
            "killCriterionId": kill_criterion_id,
        }
        return write(lambda: client.post(_company(symbol, "news-items"), body))

    @server.tool(
        description="Start a refresh on the server: full, price, scoped with symbols, or revalue,"
        " which values the symbols given alone, or every company without them.",
        annotations=_REFRESH,
    )
    def refresh_start(
        kind: Annotated[
            Kind,
            Field(
                description="full fetches and values every company; price fetches prices alone;"
                " scoped fetches and values the symbols given; revalue values again from the stored"
                " data, with no vendor call."
            ),
        ],
        symbols: Annotated[
            list[str] | None,
            Field(
                description="The tickers of a scoped refresh, or the tickers a revalue is kept"
                " to; left out on full and price."
            ),
        ] = None,
    ) -> dict[str, Any]:
        body = {"kind": kind, "symbols": symbols}
        return write(lambda: client.post("/api/refresh", body))

    @server.tool(
        description="Ask the running refresh to stop after the companies in flight.",
        annotations=_WRITE_ONCE,
    )
    def refresh_cancel() -> dict[str, Any]:
        return write(lambda: client.post("/api/refresh/cancel", {}))

    # B-402: the owner's watchlists, which an agent makes and changes when he asks

    @server.tool(
        description="Make a watchlist the owner asked for, by its name, with the tickers given on"
        " it; refused whole where a list has the name or a ticker has no row on the Screen.",
        annotations=_WRITE,
    )
    def watchlist_create(
        name: Annotated[
            str,
            Field(
                description="The list's name, 1 to 60 characters; a name in use is refused,"
                " whatever the case of its letters."
            ),
        ],
        symbols: Annotated[
            list[str] | None,
            Field(
                description="The tickers to put on the list, each with a row on the Screen; an"
                " empty list when left out."
            ),
        ] = None,
    ) -> dict[str, Any]:
        body = {"name": name, "symbols": symbols or []}
        return write(lambda: client.post("/api/watchlists", body))

    @server.tool(
        description="Rename a watchlist, named by its id as watchlists gives it.",
        annotations=_REPLACE,
    )
    def watchlist_rename(
        watchlist_id: WatchlistId,
        name: Annotated[
            str,
            Field(description="The list's new name, 1 to 60 characters; a name in use is refused."),
        ],
    ) -> dict[str, Any]:
        return write(lambda: client.patch(f"/api/watchlists/{watchlist_id}", {"name": name}))

    @server.tool(
        description="Add tickers to a watchlist, named by its id as watchlists gives it; refused"
        " whole where a ticker has no row on the Screen, and a ticker already on the list stays"
        " as it is.",
        annotations=_WRITE_ONCE,
    )
    def watchlist_add(
        watchlist_id: WatchlistId,
        symbols: Annotated[
            list[str],
            Field(description="The tickers to add, each with a row on the Screen; all or none."),
        ],
    ) -> dict[str, Any]:
        body = {"symbols": symbols}
        return write(lambda: client.post(f"/api/watchlists/{watchlist_id}/symbols", body))

    @server.tool(
        description="Remove tickers from a watchlist, named by its id as watchlists gives it;"
        " refused whole where the list does not hold one of them.",
        annotations=_REPLACE,
    )
    def watchlist_remove(
        watchlist_id: WatchlistId,
        symbols: Annotated[
            list[str],
            Field(description="The tickers to take off, each on the list now; all or none."),
        ],
    ) -> dict[str, Any]:
        body = {"symbols": symbols}
        return write(lambda: client.delete(f"/api/watchlists/{watchlist_id}/symbols", body))

    return server


def _client_info(ctx: Context) -> tuple[str | None, str | None]:
    """The client's name and version from the handshake; ``None`` each without them."""
    try:
        params = ctx.request_context.session.client_params
    except ValueError:  # a call made in process, outside a request
        return None, None
    if params is None:
        return None, None
    return params.client_info.name, params.client_info.version


def _segment(text: str) -> str:
    """``text`` as one path segment: a slash, a query or a fragment in it is sent escaped."""
    return quote(text, safe="")


def _symbol(text: str) -> str:
    """``text`` upper-cased as a symbol; ``_Unsent(BAD_SYMBOL)`` outside the symbol characters
    (module docstring)."""
    symbol = text.upper()
    if not _SYMBOL.fullmatch(symbol):
        raise _Unsent(BAD_SYMBOL)
    return symbol


def _company(symbol: str, read: str = "") -> str:
    """The company's route, or the route of one of its records."""
    return f"/api/companies/{_symbol(symbol)}" + (f"/{read}" if read else "")


def _main_read(client: FairbandClient, symbol: str) -> Any:
    """The company read of ``symbol``, and where that read names another ticker as the company's
    main ticker (``mainTicker``), the read of that one, so the answer is the main ticker's
    whichever ticker is named (module docstring); a refusal of either read as it is."""
    named = _symbol(symbol)
    answered = client.get(_company(named))
    main = answered.get("mainTicker") if isinstance(answered, dict) else None
    if not isinstance(main, str) or main == named:
        return answered
    return client.get(_company(main))


def _vendor(kind: str, symbol: str) -> str:
    return f"/api/vendor/{kind}/{_symbol(symbol)}"


def _camel(value: Any) -> Any:
    """``value`` with every key of every record in it camelCase (module docstring)."""
    if isinstance(value, dict):
        return {to_camel(key): _camel(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_camel(item) for item in value]
    return value
