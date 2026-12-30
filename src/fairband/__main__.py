"""Command line: ``python -m fairband serve | refresh | migrate | mcp | launch | setup``, or
``fairband`` (the console script)."""

import argparse
import logging
import signal
import socket
import sqlite3
import sys
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import closing, contextmanager
from dataclasses import replace
from datetime import datetime
from functools import partial
from pathlib import Path
from types import FrameType
from typing import Any

import uvicorn

from fairband import __version__
from fairband.config import (
    DEFAULT_PORT,
    Keys,
    MissingKey,
    Settings,
    keys_path,
    load_keys,
    load_settings,
    require,
    utcnow,
)
from fairband.engine.levels import moat_of, standing_for
from fairband.engine.types import PHASE_NUMBER
from fairband.install.flow import Parts, confirm, login_for, run_remove, run_setup, server_log
from fairband.install.real import (
    check_key,
    open_page,
    refresh_state,
    start_server,
    terminal_console,
)
from fairband.install.system import this_system
from fairband.launch.command import system_opener
from fairband.launch.run import run_launcher
from fairband.mcp.server import main as run_mcp
from fairband.policy import Policy, load_policy
from fairband.policy.moat import MoatTable, load_moat_table
from fairband.policy.tax import TaxTable, load_tax_table
from fairband.refresh.clients import build_clients, build_fmp
from fairband.refresh.passthrough import Passthrough
from fairband.refresh.run import KINDS, UNCLASSIFIED, Progress, Refresh
from fairband.refresh.worker import RefreshWorker
from fairband.schedule.prices import LivePrices
from fairband.schedule.results import ResultsCheck
from fairband.schedule.scheduler import Scheduler
from fairband.schedule.session import Sessions
from fairband.schedule.values import ScheduleFile, read_schedule_file
from fairband.store.companies import latest_companies
from fairband.store.db import connect, migrate
from fairband.store.refreshes import RefreshRunning, done_since, latest_refresh, mark_interrupted
from fairband.store.settings import effective_policy
from fairband.store.snapshots import SnapshotRow, latest_snapshot, snapshot_symbols
from fairband.vendors.fmp import Fmp
from fairband.vendors.http import VendorError
from fairband.vendors.limiter import RateLimiter
from fairband.vendors.logos import fetch_logo
from fairband.web.app import create_app

logger = logging.getLogger("fairband")

_HOST = "127.0.0.1"  # the screen is for this machine only (D11)
_PRIVATE_BITS = 0o077  # group and other
_PORT_ASK_S = 0.5  # how long ``port_taken`` waits for a listener to answer
_WAY_OUT = "Start the server, or run migrate, to mark an interrupted refresh."


def _symbol_list(text: str) -> list[str]:
    return [symbol.strip() for symbol in text.split(",") if symbol.strip()]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fairband", description="A local valuation screen for a value investor."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    serve = commands.add_parser("serve", help="serve the screen on 127.0.0.1")
    serve.add_argument("--port", type=int, default=DEFAULT_PORT)
    serve.add_argument(
        "--no-schedule",
        action="store_true",
        help="start no scheduled run and read no live price: the server calls FMP only when asked",
    )
    serve.add_argument(
        "--log-file",
        type=Path,
        help="append the server's output to this file, for a server started with no console",
    )

    refresh = commands.add_parser("refresh", help="fetch, classify and value companies")
    refresh.add_argument(
        "symbols",
        nargs="?",
        type=_symbol_list,
        help="comma-separated symbols, e.g. AAPL,MSFT; omit for the whole universe",
    )
    refresh.add_argument(
        "--kind",
        choices=KINDS,
        help="default: scoped when symbols are given, full otherwise; revalue: value the companies"
        " named, or every company, again from the stored facts, with no vendor call",
    )

    commands.add_parser(
        "migrate", help="apply the database migrations and mark interrupted refreshes"
    )

    mcp = commands.add_parser(
        "mcp", help="serve the agent's tools over stdio, calling the server on 127.0.0.1"
    )
    mcp.add_argument("--port", type=int, default=DEFAULT_PORT, help="the server's port")

    launch = commands.add_parser(
        "launch", help="start an agent in a window Fairband opened; the launcher's script calls it"
    )
    launch.add_argument("port", type=int, help="the server's port")
    launch.add_argument("launch_id", type=int, help="the launch's id")

    setup = commands.add_parser(
        "setup",
        help="ask for the FMP key, start Fairband at login, start the server, follow the first "
        "download and connect Claude Code",
    )
    setup.add_argument(
        "--remove",
        action="store_true",
        help="take the start at login away; the keys file and the data stay",
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    args = _build_parser().parse_args(argv)
    if args.command == "refresh" and args.kind is None:
        args.kind = "scoped" if args.symbols else "full"
    return args


def make_refresh(
    conn_factory: Callable[[], sqlite3.Connection],
    keys: Keys | None,
    tax: TaxTable,
    cancel: threading.Event,
    on_progress: Callable[[Progress], None],
    limiter: RateLimiter | None = None,
    moat: MoatTable | None = None,
) -> Refresh:
    """The server worker's next run: under the effective policy read now (the file and the stored
    overlay, spec 2026-11-04 8.8), so a setting saved since the last run is this one's, with an
    FMP client of its own built from that policy (the pace is a setting) on the plan the keys
    state. Given the server's ``limiter``, which the pass-through shares, the run paces it to that
    policy under the plan's cap (``Plan.pace``) and its FMP client
    takes its slots from it. Without an FMP key it builds no client and the run refuses every kind
    but a revalue. The run loads ``moat``, the table the server read as it started, the packaged
    file without one. ``Refresh.close`` closes the client. Raises ``ValueError`` when the stored
    settings no longer apply to the file."""
    with closing(conn_factory()) as conn:
        policy = effective_policy(conn)
    if keys is not None and keys.fmp is not None:
        if limiter is not None:
            limiter.set_pace(keys.plan.pace(policy.refresh.fmp_calls_per_minute))
        fmp, secrets = build_clients(keys, policy, limiter=limiter)
    else:
        fmp, secrets = None, ()

    def close() -> None:
        if fmp is not None:
            fmp.close()

    return Refresh(
        conn_factory, fmp, policy, tax, utcnow, cancel, on_progress, secrets, close, moat
    )


def port_taken(host: str, port: int) -> bool:
    """Whether a listener answers a connection on ``host`` and ``port`` within half a second.
    It asks by connecting, since a bind would itself hold the port for a moment, and never
    raises: a connection refused, timed out or failed is a port no one listens on."""
    try:
        with socket.create_connection((host, port), timeout=_PORT_ASK_S):
            return True
    except OSError:
        return False


def _serve(args: argparse.Namespace) -> int:
    """Apply the pending migrations, then serve the screen on 127.0.0.1 until interrupted. The
    server runs refreshes on its worker; each run reads the effective policy and builds its
    client as it starts (``make_refresh``). With an FMP key it also builds the agent's vendor
    pass-through, whose FMP calls run on the request threads, the FMP key the secret it scrubs.
    One limiter paces every FMP call of both: made at the pace of the effective policy as the
    server starts (the file's, when a stored setting no longer applies, which the worker then
    refuses), paced again by each run to the policy it runs under, and read by the pass-through,
    whose reuse window is the start's. Each pace is held under the cap of the plan the keys state
    (``fairband.plans``), read once as the server starts, and both clients are on that plan.
    Without an FMP key the worker runs a revalue only and refuses the other kinds, and the
    pass-through route answers 503. With or without one the app fetches a company's logo
    (``vendors.logos.fetch_logo``): FMP's image host takes no key, and the fetch goes through
    no limiter, since it counts against no quota. The app opens a research window through this
    machine's opener (``launch.command.system_opener``) and tells the window's launcher the port of
    ``--port``, the one uvicorn listens on. The app reads the policy file as its base. Each run
    loads the moat table the server read as it started, as it values under the tax table read
    then, and the app's moat class write loads and returns to the same table. When it starts, the
    app marks every ``running`` refresh interrupted; with no process lock in this cut, that
    includes one a command in another process is running at that moment. With an FMP key and
    without ``--no-schedule`` the app also holds the live prices and the scheduler (``_schedule``,
    spec 2026-11-27 automatic refresh, 4.1 and 4.2), which its lifespan starts and stops; the
    live prices read on an FMP client of their own, on the same limiter, built from the starting
    policy with one attempt, so a 429 on a price read raises at once and holds no running refresh
    back (``VendorHttp`` holds the limiter only before a retry), and quiet, so a read that answers,
    every few seconds while a page is shown, writes no INFO line; one that fails still does. With
    the flag, or with no key, the app holds neither: nothing ticks, no live price is read, and the
    server calls FMP only when a reader or an agent asks. httpx's and httpcore's loggers are set to
    WARNING first, so no request writes their line of its URL beside the client's own. The app is
    told whether a key was read (``has_fmp_key``), so the page can send a store with none to
    ``fairband setup``.

    Before all of it the server asks whether a listener answers on ``--port`` (``port_taken``):
    where one does, it logs so at ERROR and ends with 3 before the data folder is made, the store
    is opened or migrated or a refresh is marked interrupted, which a second server would
    otherwise do to the first's run before it failed to bind."""
    if port_taken(_HOST, args.port):
        logger.error(
            "port %d is taken: a Fairband server, or another program, already listens there",
            args.port,
        )
        return 3
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    settings = load_settings()
    policy, tax, moat = load_policy(), load_tax_table(), load_moat_table()
    with closing(connect(settings.db_path)) as conn:
        migrate(conn)
        try:
            started = effective_policy(conn, policy)
        except ValueError:
            started = policy

    def conn_factory() -> sqlite3.Connection:
        return connect(settings.db_path)

    keys = _keys(settings)
    limiter = RateLimiter(keys.plan.pace(started.refresh.fmp_calls_per_minute), utcnow, time.sleep)
    worker = RefreshWorker(
        lambda cancel, on_progress: make_refresh(
            conn_factory, keys, tax, cancel, on_progress, limiter, moat
        )
    )
    passthrough: Passthrough | None = None
    live_fmp: Fmp | None = None
    live: LivePrices | None = None
    scheduler: Scheduler | None = None
    if keys.fmp is None:
        logger.warning("%s; the server runs a revalue only", MissingKey("fmp"))
    else:
        fmp = build_fmp(keys, started, limiter=limiter)
        passthrough = Passthrough(fmp, conn_factory, started, utcnow, (keys.fmp,))
        if not args.no_schedule:
            # One attempt: a 429 on a price read raises at once and holds the limiter for no one.
            # Quiet: a read every few seconds writes no INFO line where it answers.
            one_try = replace(started, refresh=replace(started.refresh, attempts=1))
            live_fmp = build_fmp(keys, one_try, limiter=limiter, quiet=True)
            live, scheduler = _schedule(
                fmp, live_fmp, started, worker, conn_factory, settings.config_dir
            )
    app = create_app(
        settings,
        policy,
        conn_factory,
        worker,
        tax=tax,
        passthrough=passthrough,
        fetch_logo=fetch_logo,
        opener=system_opener(),
        port=args.port,
        moat=moat,
        live=live,
        scheduler=scheduler,
        has_fmp_key=keys.fmp is not None,
    )
    try:
        uvicorn.run(app, host=_HOST, port=args.port, log_level="info")
    finally:
        # A run still alive holds its client, so it closes with the process, which ends now:
        # closed here, it would fail the companies in flight. The cancel keeps the run from
        # starting another meanwhile; the next start marks its record interrupted. The server has
        # answered its last request and its lifespan stopped the scheduler, so the pass-through's
        # client and the live prices' close.
        worker.cancel()
        if passthrough is not None:
            passthrough.close()
        if live_fmp is not None:
            live_fmp.close()
    return 0


def _schedule(
    fmp: Fmp,
    live_fmp: Fmp,
    policy: Policy,
    worker: RefreshWorker,
    conn_factory: Callable[[], sqlite3.Connection],
    config_dir: Path,
) -> tuple[LivePrices, Scheduler]:
    """The live prices and the scheduler of a server with an FMP key that runs without
    ``--no-schedule`` (spec 2026-11-27 automatic refresh, 4.1 and 4.2). One ``Sessions`` over the
    pass-through's client ``fmp`` holds the session's calendar: the scheduler's tick asks it
    (``calendar``, which may call FMP) and the live prices read what it holds (``held``, no call),
    so no request asks FMP for it. The live prices read on ``live_fmp``, a 429 waiting the
    policy's ``rate_limit_hold_s``, for the latest universe's admitted companies that hold a
    snapshot, read at each read, and give way to the store's record of the prices
    (``_recorded_after``). The scheduler's results check (4.4) reads on ``live_fmp`` too: one
    try, and quiet, so a check writes no line for each call that answers. The scheduler reads the
    full refresh's time of day on the computer's clock. Both read ``schedule.json`` at each
    call."""
    sessions = Sessions(fmp, utcnow)

    def values() -> ScheduleFile:
        return read_schedule_file(config_dir)

    def symbols() -> list[str]:
        return _priced_symbols(conn_factory)

    def superseded(at: datetime) -> bool:
        return _recorded_after(conn_factory, at)

    live = LivePrices(
        live_fmp,
        symbols,
        sessions.held,
        values,
        superseded,
        utcnow,
        policy.refresh.rate_limit_hold_s,
    )
    results = ResultsCheck(live_fmp, worker, conn_factory, utcnow)
    # A server with no key builds no scheduler: this one holds a key.
    scheduler = Scheduler(
        worker, conn_factory, sessions.calendar, values, utcnow, has_key=True, results=results
    )
    return live, scheduler


def _recorded_after(conn_factory: Callable[[], sqlite3.Connection], at: datetime) -> bool:
    """Whether the store holds a record of the prices newer than live prices read at ``at``: a
    ``price`` or ``full`` run that ended ``done`` and started later (spec 2026-11-27 automatic
    refresh, 4.2)."""
    with closing(conn_factory()) as conn:
        return done_since(conn, ("price", "full"), at)


def _priced_symbols(conn_factory: Callable[[], sqlite3.Connection]) -> list[str]:
    """The companies the live prices read: the latest universe's admitted companies that hold a
    snapshot, in symbol order."""
    with closing(conn_factory()) as conn:
        admitted = latest_companies(conn)
        held = snapshot_symbols(conn)
    return [company.symbol for company in admitted if company.symbol in held]


def _refresh(args: argparse.Namespace) -> int:
    """A refresh in the foreground with its progress lines, then, for a scoped refresh or a
    revalue that names companies, one line per symbol from its latest snapshot, for a full one or
    a revalue of every company its calibration, and for a price one its counts on the status line:
    ``refresh 7: done · 1,800 repriced, 3 failed, 9 skipped``. A revalue reads no key and builds no
    vendor client. A ``VendorError`` or ``ValueError`` from the run (the screener failed or gave no
    rows) is one line, never a traceback: ``refresh <id>: failed: <message>``, or ``refresh
    failed: <message>`` when the run refused before its record existed. The run reads the
    effective policy (the file and the stored overlay) and the packaged moat table as it starts;
    stored settings that no longer apply to the file are one line naming the setting. Exits 0 when
    the refresh is done, 1 when not, 2 when it cannot start."""
    if args.symbols == []:
        return _usage("no symbols given: name them as AAPL,MSFT")
    if args.kind == "price" and args.symbols:
        return _usage("a price refresh takes no symbols: name none, or leave out --kind price")
    if args.kind == "scoped" and not args.symbols:
        return _usage("a scoped refresh needs symbols, e.g. AAPL,MSFT")
    if args.kind == "full" and args.symbols:
        return _usage("a full refresh takes no symbols: name none, or add --kind scoped")
    settings = load_settings()
    keys = None if args.kind == "revalue" else _keys(settings)
    if keys is not None:
        try:
            require(keys, "fmp")
        except MissingKey as exc:
            return _usage(str(exc))
    base, tax, moat = load_policy(), load_tax_table(), load_moat_table()
    with closing(connect(settings.db_path)) as conn:
        migrate(conn)
        try:
            policy = effective_policy(conn, base)
        except ValueError as exc:
            return _usage(str(exc))
    cancel = threading.Event()
    fmp, secrets = (None, ()) if keys is None else build_clients(keys, policy)
    started: list[int] = []
    refresh = Refresh(
        lambda: connect(settings.db_path),
        fmp,
        policy,
        tax,
        utcnow,
        cancel,
        _print_progress,
        secrets,
        moat=moat,
    )
    try:
        with _ctrl_c_cancels(cancel):
            refresh_id = refresh.run(args.kind, args.symbols, started.append)
    except RefreshRunning as exc:
        print(f"{exc}; try again when it has finished. {_WAY_OUT}", file=sys.stderr)
        return 1
    except (VendorError, ValueError) as exc:
        reason = refresh.describe(exc)  # the record's message, when the record exists
        print(f"refresh {started[0]}: failed: {reason}" if started else f"refresh failed: {reason}")
        return 1
    finally:
        if fmp is not None:
            fmp.close()
    with closing(connect(settings.db_path)) as conn:
        last = latest_refresh(conn)  # ours, unless another refresh has started since
        symbols = dict.fromkeys(args.symbols or ())
        rows = [(symbol, latest_snapshot(conn, symbol)) for symbol in symbols]
    ours = last if last is not None and last.id == refresh_id else None
    status = "unknown" if ours is None else ours.status
    message = None if ours is None else ours.message
    calibration = None if ours is None else ours.calibration
    line = f"refresh {refresh_id}: {status}" + (f": {message}" if message else "")
    if args.kind == "price" and calibration is not None:
        line += (
            f" · {calibration['repriced']:,} repriced, {calibration['failed']:,} failed,"
            f" {calibration['skipped']:,} skipped"
        )
    print(line)
    if args.kind in ("full", "revalue") and calibration is not None:
        for line in _calibration_lines(calibration):
            print(line)
    for symbol, snapshot in rows:
        print(_snapshot_line(symbol, snapshot, policy))
    return 0 if status == "done" else 1


@contextmanager
def _ctrl_c_cancels(cancel: threading.Event) -> Iterator[None]:
    """While the block runs, the first Ctrl-C sets ``cancel`` (the refresh ends ``cancelled``
    after the current company) and puts back Python's default handler, so a second Ctrl-C
    interrupts at once. Python runs signal handlers on the main thread only, so on any other
    thread this changes nothing. The handler in place before is restored at the end."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return

    def first_ctrl_c(signum: int, frame: FrameType | None) -> None:
        cancel.set()
        signal.signal(signal.SIGINT, signal.default_int_handler)

    previous = signal.signal(signal.SIGINT, first_ctrl_c)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, signal.default_int_handler if previous is None else previous)


def _usage(message: str) -> int:
    print(message, file=sys.stderr)
    return 2


def _keys(settings: Settings) -> Keys:
    """The vendor key, read after a warning when others can read the keys file."""
    _warn_if_others_can_read_keys(settings)
    return load_keys(settings)


def _warn_if_others_can_read_keys(settings: Settings) -> None:
    path = keys_path(settings)
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        return
    if mode & _PRIVATE_BITS:
        logger.warning(
            "%s has mode %04o: other users can read it; chmod 600 it", path, mode & 0o777
        )


def _print_progress(progress: Progress) -> None:
    print(
        f"{progress.stage}: {progress.done} done, {progress.failed} failed,"
        f" {progress.remaining} to go",
        flush=True,
    )


def _snapshot_line(symbol: str, snapshot: SnapshotRow | None, policy: Policy) -> str:
    """``AAPL  Mature Growth  value 189.40  near (1.05 × value)``, or the phase (``—`` without
    one) and the refusal reason. The word and the ratio are read on ``policy``, the one in force,
    and the edges of the row's own moat class (``levels.standing_for``; spec 2026-11-23
    thresholds, 5.2 and 5.3), as the screen's row reads them, not the word stored with the
    snapshot; the ratio is ``_ratio_figure``'s on those edges. A snapshot without a price, a
    value above zero or a class ends at its value."""
    if snapshot is None:
        return f"{symbol}  —  no snapshot yet"
    phase = snapshot.phase or "—"
    if snapshot.value is None:
        return f"{symbol}  {phase}  {snapshot.refusal}"
    line = f"{symbol}  {phase}  value {snapshot.value:.2f}"
    moat = moat_of(snapshot.result)
    if moat is None or snapshot.value <= 0:
        return line
    found = standing_for(snapshot.value, moat, snapshot.price, policy)
    if found.price_to_value is None or found.designation is None:
        return line
    ratio = _ratio_figure(found.price_to_value, policy.edges_for(moat))
    return f"{line}  {found.designation} ({ratio} × value)"


def _ratio_figure(ratio: float, edges: Sequence[float]) -> str:
    """Price ÷ value to two decimals, unless they would land on one of the designation ``edges``
    the ratio is not on (0.8499 would read 0.85, where ``near`` starts, beside ``below``); then
    three decimals, kept a thousandth off the edge (0.849, and 1.151 for 1.1501), so the figure
    stays inside the word's band. The drawer's caption does the same (``app.js``)."""
    two = f"{ratio:.2f}"
    edge = float(two)
    if ratio == edge or edge not in edges:
        return two
    three = float(f"{ratio:.3f}")
    three = min(three, edge - 0.001) if ratio < edge else max(three, edge + 0.001)
    return f"{three:.3f}"


def _calibration_lines(calibration: dict[str, Any]) -> list[str]:
    """``1,812 companies · 1,540 valued · 204 flagged by a classifier check``, a line per phase in
    life-cycle order, ``listed only: 318`` where the calibration counts listed-only companies (spec
    2026-12-30 listed-only companies, 5.5; a calibration stored before them holds no count, read
    as none), then each refusal reason with its count, the most frequent first."""
    phases, refused = calibration["phases"], calibration["refused"]
    total, valued, flagged = calibration["total"], calibration["valued"], calibration["flagged"]
    listed_only = calibration.get("listed_only", 0)
    lines = [f"{total:,} companies · {valued:,} valued · {flagged:,} flagged by a classifier check"]
    lines += [f"{phase}: {phases.get(phase, 0):,}" for phase in (*PHASE_NUMBER, UNCLASSIFIED)]
    if listed_only:
        lines.append(f"listed only: {listed_only:,}")
    by_count = sorted(refused.items(), key=lambda item: (-item[1], item[0]))
    lines += [f"{count:,} refused: {reason}" for reason, count in by_count]
    return lines


def _migrate(args: argparse.Namespace) -> int:
    """Apply the pending migrations, then mark ``interrupted`` the refreshes a server or a
    command that stopped left ``running``, as the server does when it starts. With no process
    lock in this cut, it also marks one another process is running at that moment."""
    with closing(connect(load_settings().db_path)) as conn:
        applied = migrate(conn)
        interrupted = mark_interrupted(conn, utcnow())
    for filename in applied:
        print(f"Applied {filename}")
    if not applied:
        print("No migrations to apply.")
    if interrupted:
        print(
            f"Marked {interrupted} running refresh{'' if interrupted == 1 else 'es'} interrupted."
        )
    return 0


def _mcp(args: argparse.Namespace) -> int:
    """Serve the agent's tools over stdio (``fairband.mcp.server``) until the host closes the
    pipe, each tool a call to the web server on ``--port``, which must be running: when it does
    not answer, each tool answers so in one sentence. Opens no database and reads no key; stdout
    carries the protocol alone, the log lines go to stderr."""
    run_mcp(args.port)
    return 0


def _launch(args: argparse.Namespace) -> int:
    """Run the launch ``launch_id`` of the server on ``port`` in this window
    (``fairband.launch.run``): start the agent, and report how it went. Opens no database and reads
    no key. httpx's and httpcore's loggers are set to WARNING first, so the window shows the
    launcher's own sentences and no request's log line."""
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    return run_launcher(args.port, args.launch_id)


def _setup(args: argparse.Namespace) -> int:
    """``fairband setup``, or with ``--remove`` the start at login taken away
    (``fairband.install.flow``; spec 2026-11-27 automatic refresh, 4.7), on this machine's parts
    (``_setup_parts``). httpx's and httpcore's loggers are set to WARNING first, so the reads of
    the refresh's state write no line in the terminal."""
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    parts = _setup_parts()
    return run_remove(parts) if args.remove else run_setup(parts)


def _setup_parts() -> Parts:
    """This machine's parts for setup: the system, the terminal, the folders, the start at login
    of this system, whose questions go through the terminal, the key's check with FMP, the port
    asked on 127.0.0.1, the refresh's state read over loopback, the server started as this
    terminal's child with its log in the data folder, the browser, the clock's sleep, and the
    clone's folder (``_clone``)."""
    system = this_system()
    settings = load_settings(env=system.environ, home=system.home)
    console = terminal_console(sys.stdin, sys.stdout)
    serving = partial(port_taken, _HOST, DEFAULT_PORT)
    return Parts(
        system=system,
        console=console,
        settings=settings,
        login=login_for(system, partial(confirm, console), serving),
        check_key=check_key,
        serving=serving,
        current=partial(refresh_state, DEFAULT_PORT),
        start_here=partial(start_server, system.python, server_log(settings)),
        open_page=partial(open_page, system),
        sleep=time.sleep,
        repo=_clone(),
    )


def _clone() -> Path | None:
    """The clone's folder, two above the package, where it holds the research playbook;
    ``None`` for a Fairband installed with no clone."""
    root = Path(__file__).resolve().parents[2]
    return root if (root / "playbook" / "fairband-research").is_dir() else None


_COMMANDS: dict[str, Callable[[argparse.Namespace], int]] = {
    "serve": _serve,
    "refresh": _refresh,
    "migrate": _migrate,
    "mcp": _mcp,
    "launch": _launch,
    "setup": _setup,
}


def _write_output_to(path: Path) -> None:
    """Make the file at ``path`` this process's standard output and standard error: opened for
    appending, in UTF-8, line buffered, its folder made where missing. The streams themselves are
    replaced: a server started at login on Windows runs under ``pythonw.exe``, where both are
    ``None`` and no descriptor exists to duplicate onto. Raises ``OSError`` when the folder or the
    file cannot be made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # Left open for the life of the process. A character UTF-8 cannot encode is escaped, as
    # Python's own standard error does, so no line is lost to it.
    log = path.open("a", encoding="utf-8", errors="backslashreplace", buffering=1)
    sys.stdout = sys.stderr = log


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.command == "serve" and args.log_file is not None:
        # Before logging is set up, so its handler writes to the file from the first line.
        try:
            _write_output_to(args.log_file)
        except OSError as exc:
            return _usage(f"cannot write the log file {args.log_file}: {exc}")
    # Once per process; a no-op when logging is configured already. The scrubbing filters of
    # fairband.vendors.http keep the keys out of httpx's and httpcore's records.
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    return _COMMANDS[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
