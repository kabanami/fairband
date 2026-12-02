"""``fairband setup`` and ``fairband setup --remove`` (spec 2026-11-27 automatic refresh, 4.7):
the one command of a new user's install, which puts the install's pieces together.

``run_setup`` acts in this order. Every question is asked before setup starts the server in this
terminal, starts one again or follows the download (a registration made at the question of the
start at login has started its server already), and the page opens last, after the progress, so
that the user's attention is not split between the page and the terminal:

0. Where the standard input is no terminal it asks nothing and ends with 2. Where a server
   already answers on the port and it is not the one the start at login runs, it ends with 1
   before any question: a second server would fail on the port, and the first would not read the
   new key. Windows gives no way to tell whose server answers, so there it is always one to stop,
   and the sentence says where: one started on Windows in Task Manager, one inside WSL there.
1. **The key.** Where ``FAIRBAND_FMP_KEY`` holds one, it asks none. Else, where the keys file
   holds a key, it asks before it replaces it, and a no keeps the file. Else, or on a yes, it asks
   for the key with the input hidden and for the plan, and asks FMP for one company's profile
   with that key: a key FMP refuses is asked again, three times at most; a key that could not be
   checked is taken. The plan is asked by its number in a list of the plans, said once: an empty
   answer is 1, Ultimate, and a plan's name in any case is taken too; any other answer says to
   type 1 or 2 and asks again, without the list. The key is written to the keys file alone: no
   sentence, question, command, log line or error carries it, and the environment's key is never
   copied there by itself. A keys file that cannot be read or written ends setup with 1, before
   anything else is changed.
2. **The start at login**, on a yes, where the system has one. The question names the logon:
   Windows' on Windows and on WSL, whose start at login is set for the Windows logon, and this
   computer's on Linux. One it cannot set is said, and the server starts in this terminal. Where
   the key comes from the environment it is not offered: a server started at login does not see
   the variable, and the server starts in this terminal. Where the system has no start at login,
   that alone is said, the environment's key or not. Where whether it is set cannot be asked (a
   Run key that cannot be read), that is said, and it is taken as not set.
3. **Claude Code**, before setup starts the server in this terminal, starts one again or follows
   the download, so that no question waits behind the download. Where the clone's folder is
   known, the two commands that register Fairband's tools and link the research playbook carry
   its path; they run on a yes where ``claude`` is on the path, the link's folder made first
   where it is missing, and are printed otherwise, the line that makes that folder before the
   link's. A registration or a link already there is said, and is no failure.
4. **The server.** Where the start at login ran a server before setup began, it is started again
   only where the keys file was written in this run, so that it reads the new key; else it keeps
   running, and no refresh under way is cut. A registration made in this run has started its
   server itself. Else the server starts as this terminal's child, its output in ``server.log``
   in the data folder, so that the terminal shows setup's lines alone. Setup then waits up to 60
   seconds for the port to answer, the port and not the registration, since a unit reads as
   active before its server has checked its port. It reads the refresh's state: a server that
   holds no FMP key (``fmpKey`` false) downloads nothing, which is said, and setup ends with 1.
   Where that read fails or the answer does not carry the word, the progress looks for it in each
   answer it reads until one does. No page is opened yet.
5. **The progress.** Where that first read holds no full run alive, setup says that it checks
   whether a download is due, which takes up to 90 seconds, since the terminal would otherwise
   be silent for that wait, with no page open. The server's scheduler ticks once as the server
   starts and then every minute, so a server that setup just started has most often begun a
   download that is due by that first read; the wait of 90 seconds for a full run to show covers
   the next tick of a server that ran before setup began. Setup reads the refresh's state every 2
   seconds. The first full run seen says that Fairband is fetching company data, that the page
   opens when the download ends and how long a full download takes on each plan; where the start
   at login runs the server, it then says what becomes of the download on this platform: on
   Windows it goes on with the terminal closed; on Linux while the user stays logged in, as
   systemd stops a user's services at the last logout where no linger keeps them; on WSL while
   one of its terminals stays open, as WSL stops the distribution once its last terminal closes.
   There alone, where the server runs apart from this terminal, it says after that sentence the
   address to open in the browser once the download ends, since a user who closes this terminal
   sees no page open: on WSL if this terminal is closed while another stays open, since the
   distribution stops with its last terminal; elsewhere if this terminal is closed. A full run
   alive is drawn as one line, its stage's count, a bar and its percent, written again in place
   on a terminal and printed every 30 seconds elsewhere, until no run is alive after a full one
   was seen; then the newest full run on record says how it ended. One that ended ``done`` ends
   with the complete line, drawn in place of the last, since a run may end between two reads; one
   that failed, was cancelled or was interrupted leaves its last line. Where no full run came in
   90 seconds, that no download started is said: the store holds its data already. A state that
   cannot be read keeps the last line and is read again; a server that answers nothing for a
   minute ends setup with 1.
   What the next start of Windows does on WSL is said by the registration's own sentences, which
   know what was changed (``.wslconfig``, linger, the Run value); the flow cannot tell.
6. **The page**, at each end of the progress but a server that holds no key or stopped
   answering: the browser opens the address, or the address is printed where it did not open.
   Then the last sentence: Fairband is ready, after a download that ended ``done`` or none in 90
   seconds; else how the first download ended, that the page's status line says why and that
   Fairband tries again by itself, and setup ends with 1 where the server runs apart.
7. Where the server is this terminal's child, setup waits for it and answers its code, and says
   how to start it again.

Ctrl-C or the end of the input at any question ends setup with 130. At a question the start at
login asks while it registers (on WSL, the one of ``.wslconfig``), part of it may already be set
(the unit, started, and linger), so the sentence says so and that ``fairband setup --remove``
takes it away. At the question of Claude Code no server runs in this terminal: where the start at
login runs one, as it did before setup began or as its registration in this run started it, the
sentence says that it goes on running, as below; else, setup having started none, that setup
stopped, and no more. Once the server is started the sentence says what becomes of it: one
started at login goes on running, on Linux while the user stays logged in and on WSL while one of
its terminals stays open, and the child stops with the terminal's Ctrl-C, which reaches it too;
setup waits for it to end and says how to start it again. Wherever setup waits for the child
after a failure, the sentence says that Ctrl-C stops it. A stop while the progress runs opens no
page.

``run_remove`` takes the start at login away, whatever its ``registered`` answers, so that a piece
left behind is taken away too. It asks nothing and touches no key.

A yes or a no (``confirm``): a question that ends ``[Y/n]: `` takes an empty answer as a yes, any
other an empty answer as a no; ``y`` and ``yes``, ``n`` and ``no`` in any case are read, and any
other answer asks again.

The flow acts on the machine through ``Parts`` alone, every one of which a test doubles.
"""

import shlex
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from fairband.config import DEFAULT_PORT, FMP_KEY_ENV, Settings, keys_path, load_keys
from fairband.install.keys_file import write_keys_file
from fairband.install.login import NotAvailable, StartAtLogin
from fairband.install.system import System
from fairband.install.systemd import UNIT, SystemdUnit
from fairband.install.windows import WindowsRun
from fairband.install.wsl import WslStart
from fairband.plans import PLANS, plan_named

ADDRESS = f"http://127.0.0.1:{DEFAULT_PORT}"
LOG = "server.log"

# What FMP said of a key: it answered with it, refused it, or could not be reached.
type KeyCheck = Literal["answered", "refused", "unreached"]
# What the key's step did: wrote the keys file, kept it, or left the key to the environment.
type _KeyStep = Literal["written", "kept", "environment"]

# The words of each stage of a run, as the page's run bar says them (controls.js, STAGE_WORDS).
STAGE_WORDS = {
    "universe": "reading the universe",
    "deciles": "ranking",
    "fetch": "fetching",
    "rates": "fetching exchange rates",
    "backfill": "reading stored statements",
    "value": "valuing",
    "quotes": "fetching prices",
    "fx": "quoting exchange rates",
    "reprice": "repricing",
    "moat": "reading the moat table",
    "done": "finishing",
}
# The stages in which the server counts every symbol done while none is: the page counts none.
_NOTHING_DONE = ("universe", "deciles")
_COUNTS = ("done", "failed", "remaining")

KEY_TRIES = 3
ANSWER_WAIT_S = 60  # how long the port is waited for, asked every second
READ_EVERY_S = 2  # the refresh's state is read this often
NO_RUN_S = 90  # with no full run seen by then, the store holds its data already
SILENT_S = 60  # a server that answers nothing this long has stopped
PRINT_EVERY_S = 30  # where the output is no terminal, the progress is printed this often

_YES = ("y", "yes")
_NO = ("n", "no")
_DEFAULT_YES = "[Y/n]: "

_NOT_A_TERMINAL = "Run fairband setup in a terminal: it asks for your FMP key."
_BUSY = f"A server already answers on port {DEFAULT_PORT}. Stop it, then run fairband setup again."
# A server inside WSL answers on Windows' localhost too, and is stopped there.
_BUSY_ON_WINDOWS = (
    f"A server already answers on port {DEFAULT_PORT}. Stop it, then run fairband setup again: a "
    "server started here shows in Task Manager as pythonw.exe, and one that runs inside WSL is "
    "stopped there."
)
_KEY_IN_ENVIRONMENT = f"{FMP_KEY_ENV} holds your FMP key, so setup asks for none."
_NO_LOGIN_FOR_ENVIRONMENT = (
    "A server that starts at login cannot read that variable: to start Fairband at login, unset "
    "it and run fairband setup again, which saves the key in the keys file."
)
_KEY_QUESTION = "FMP API key (the input is hidden): "
# The plan's question: its first line and a line for each plan said, then the question asked.
_PLAN_LIST = "Your FMP plan:"
_PLAN_QUESTION = "Type 1 or 2, then press Enter (Enter alone means 1): "
_PLAN_AGAIN = "Type 1 or 2."
_REFUSED = "FMP refused this key."
_UNREACHED = "FMP could not be reached, so the key was not checked."
_THREE_REFUSED = (
    "FMP refused three keys, so setup stops here; nothing was changed. Check the key and your plan "
    "at financialmodelingprep.com, then run fairband setup again."
)
_MEND = "Mend the keys file or move it away, then run fairband setup again."
_NO_LOGIN = "Fairband cannot start at login on this system."
# The start at login's question names the logon it starts at: Windows' on WSL too.
_LOGIN_QUESTION = {
    "windows": "Start Fairband when you log in to Windows? [Y/n]: ",
    "wsl": "Start Fairband when you log in to Windows? [Y/n]: ",
}
_LOGIN_QUESTION_HERE = "Start Fairband when you log in to this computer? [Y/n]: "
_STILL_AT_LOGIN = (
    "Fairband still starts at login, as set before; `uv run fairband setup --remove` takes that "
    "away."
)
_RESTARTED = "Fairband's server was started again, so it reads the keys file as it is now."
_KEEPS_RUNNING = "Fairband's server keeps running, as the keys file is unchanged."
_BY_HAND = f"Start the server by hand with `uv run fairband serve`, then open {ADDRESS}."
_HERE = "The server runs in this terminal. Keep it open; Ctrl-C stops Fairband."
_OPEN = f"Open {ADDRESS} in your browser."
_NO_KEY = (
    "The server holds no FMP key, so it downloads nothing. Run fairband setup again and give the "
    "key."
)
# What becomes of the download where the start at login runs the server, by platform: WSL stops
# the distribution once its last terminal closes, and systemd stops a user's services at the last
# logout, where no linger keeps them. What the next start of Windows does on WSL is said by the
# registration's own sentences, which know what was changed.
_DOWNLOAD = {
    "linux": "The download goes on while you stay logged in to this computer.",
    "wsl": "Keep one WSL terminal open until the download ends.",
    "windows": "The download goes on if you close this terminal.",
}
# The same at a Ctrl-C, for the server.
_STOPPED_GOES_ON = f"Setup stopped; Fairband's server goes on running at {ADDRESS}"
_GOES_ON_WHILE = {
    "linux": " while you stay logged in to this computer",
    "wsl": " while a WSL terminal stays open",
}
_BAR = 20  # the characters of the progress's bar
# Said while no full run was seen: setup waits up to ``NO_RUN_S`` for one to show, and the
# terminal would otherwise be silent for that wait, with no page open. The server's scheduler
# ticks once as the server starts and then every ``TICK_S`` (``fairband.schedule.scheduler``), so
# a server that setup just started has most often begun a download that is due by setup's first
# read; the wait covers the next tick of a server that ran before setup began.
_CHECKING = f"Checking whether a download is due. This takes up to {NO_RUN_S} seconds."
# Said when the first full run is seen, before its first line.
_FETCHING = "Fairband is fetching company data now. The page opens when the download ends."
_HOW_LONG = (
    "A full download takes about 20 to 30 minutes on the Ultimate plan and about 70 on Premium."
)
# Said where the server runs apart, after the platform's sentence of ``_DOWNLOAD``: a user who
# closes the terminal, as that sentence allows, would see no page open and have no address. On WSL
# the distribution stops with its last terminal, so the sentence speaks of this one and another.
_IF_CLOSED = f"If you close this terminal, open {ADDRESS} in your browser once the download ends."
_IF_CLOSED_ON = {
    "wsl": (
        f"If you close this one and keep another open, open {ADDRESS} in your browser once the "
        "download ends."
    ),
}
# Drawn in place of the last line where the run ended done: a run may end between two reads.
_COMPLETE = f"download complete  [{'#' * _BAR}] 100%"
_NO_DOWNLOAD = "No download started, so the data in the store is as it was."
_READY = f"Fairband is ready at {ADDRESS}"
_DONE = "done"  # the status of a run that ended well
_STILL_HERE = "Fairband runs in this terminal until Ctrl-C."
_STOPPED = "Setup stopped."
_STOPPED_REGISTERING = (
    "Setup stopped. Fairband may already be set to start at login; `uv run fairband setup "
    "--remove` takes that away."
)
# How the first download ended, where it did not end done, by the status of its run.
_ENDED_SO = {"failed": "failed", "cancelled": "was cancelled", "interrupted": "was interrupted"}
_STOPPED_WITH_CHILD = "Setup stopped, and so does the server it started in this terminal."
_FAIRBAND_STOPPED = "Fairband stopped."
_AGAIN = "Start it again with: uv run fairband serve"
# What the progress answers where a state says the server holds no key: no run's status.
_KEYLESS = "<no key>"
_PRESS_CTRL_C = "Press Ctrl-C to stop it."
_NOTHING_TO_REMOVE = (
    "Fairband cannot start at login on this system, so there is nothing to take away."
)
_CLAUDE_QUESTION = "Register Fairband's tools and its research playbook in Claude Code now? [Y/n]: "
_NO_CLAUDE = (
    "Claude Code was not found on the path. Once it is installed, run these commands to connect "
    "it to Fairband:"
)
_LATER = "To connect Claude Code to Fairband later, run these commands:"
_NO_CLONE = (
    "To connect Claude Code to Fairband, run these commands, with <repo> the absolute path of "
    "your clone of Fairband:"
)
_TOOLS_REGISTERED = "Fairband's tools are registered in Claude Code for your user."
_TOOLS_THERE = (
    "Claude Code already has Fairband's tools registered, so that registration is left as it is."
)
_ALREADY = "already exists"  # what ``claude mcp add`` says of a name it holds
_INDENT = "    "
# The README's two lines and docs/agents.md's junction, for a Fairband with no clone, and the
# line that makes the link's folder, which the link's line follows.
_MCP_LINE = "claude mcp add --scope user fairband -- uv run --directory <repo> fairband mcp"
_MKDIR_LINE = "mkdir -p ~/.claude/skills"
_LINK_LINE = "ln -s <repo>/playbook/fairband-research ~/.claude/skills/fairband-research"
_WINDOWS_MKDIR_LINE = r"mkdir %USERPROFILE%\.claude\skills"
_JUNCTION_LINE = (
    r"mklink /J %USERPROFILE%\.claude\skills\fairband-research <repo>\playbook\fairband-research"
)


@dataclass(frozen=True)
class Console:
    """The terminal setup talks through. ``say`` writes one line; ``ask`` asks one line, echoed,
    and ``ask_hidden`` one line not echoed; each raises ``KeyboardInterrupt`` on Ctrl-C and
    ``EOFError`` at the end of the input. ``interactive``: the standard input is a terminal.
    ``draw`` writes a line in place of the last line drawn; ``None`` where the standard output is
    no terminal."""

    say: Callable[[str], None]
    ask: Callable[[str], str]
    ask_hidden: Callable[[str], str]
    interactive: bool
    draw: Callable[[str], None] | None


@dataclass(frozen=True)
class Parts:
    """What the flow needs from outside, every one doubled in tests. ``login``: the start at
    login, ``None`` where the system has none. ``check_key(key, plan)``: what FMP says of the
    key. ``serving``: a server answers on the port. ``current``: the answer of
    ``GET /api/refresh/current``, ``None`` on a fault. ``start_here``: start the server as this
    terminal's child, writing its output to ``server_log``; it answers the wait for it, which
    answers its code, 130 where Ctrl-C ended it. ``open_page``: whether the browser opened the
    address. ``repo``: the clone's folder, where it holds the research playbook."""

    system: System
    console: Console
    settings: Settings
    login: StartAtLogin | None
    check_key: Callable[[str, str], KeyCheck]
    serving: Callable[[], bool]
    current: Callable[[], Mapping[str, Any] | None]
    start_here: Callable[[], Callable[[], int]]
    open_page: Callable[[str], bool]
    sleep: Callable[[float], None]
    repo: Path | None


def server_log(settings: Settings) -> Path:
    """The log of a server that has no terminal of its own: ``server.log`` in the data folder."""
    return settings.data_dir / LOG


def login_for(
    system: System, confirm: Callable[[str], bool], serving: Callable[[], bool]
) -> StartAtLogin | None:
    """The start at login of ``system``: a systemd user unit on Linux, a value of the Run key on
    Windows, both pieces and more on WSL, whose questions ``confirm`` asks; ``None`` elsewhere.
    ``serving`` tells the Windows start whether a server answers already."""
    if system.platform == "linux":
        return SystemdUnit(system)
    if system.platform == "wsl":
        return WslStart(system, confirm)
    if system.platform == "windows" and sys.platform == "win32":
        from fairband.install.windows import WinregRunKey, spawn_detached

        return WindowsRun(system, WinregRunKey(), spawn_detached, serving)
    return None


def confirm(console: Console, question: str) -> bool:
    """Ask ``question`` until its answer is a yes or a no, as the module's text says."""
    while True:
        answer = console.ask(question).strip().lower()
        if not answer:
            return question.endswith(_DEFAULT_YES)
        if answer in _YES:
            return True
        if answer in _NO:
            return False


def progress_line(refresh: Mapping[str, Any]) -> str:
    """The stage's words and the count of a run's ``refresh`` state, as the page's run bar counts,
    then a bar of 20 characters and the percent, both rounded down so that neither is full before
    the end: ``fetching 461 of 1,570  [#####...............]  29%``, the symbols done or failed of
    all the stage's; the words alone where the stage counts none. In the universe and deciles
    stages none is done. ASCII alone, so that a Windows console's code page writes it."""
    stage = str(refresh.get("stage") or "")
    words = STAGE_WORDS.get(stage, stage)
    done, failed, remaining = (int(refresh.get(name) or 0) for name in _COUNTS)
    total = done + failed + remaining
    if total == 0:
        return words
    if stage in _NOTHING_DONE:
        done = 0
    counted = done + failed
    filled = counted * _BAR // total
    bar = "#" * filled + "." * (_BAR - filled)
    return f"{words} {counted:,} of {total:,}  [{bar}] {counted * 100 // total:3d}%"


def run_setup(parts: Parts) -> int:
    """The setup of the module's text: 0 once done, or the code of the server started in this
    terminal; 1 where setup could not finish, 2 with no terminal, 130 on Ctrl-C."""
    console, login = parts.console, parts.login
    if not console.interactive:
        console.say(_NOT_A_TERMINAL)
        return 2
    ran_before = login is not None and login.serves()
    if parts.serving() and not ran_before:
        console.say(_BUSY_ON_WINDOWS if parts.system.platform == "windows" else _BUSY)
        return 1
    try:
        key = _the_key(parts)
        if key is None:
            return 1
        registered = _the_start_at_login(parts, offered=key != "environment")
    except _StoppedRegistering:
        console.say(_STOPPED_REGISTERING)
        return 130
    except (KeyboardInterrupt, EOFError):
        console.say(_STOPPED)
        return 130
    try:
        _claude_code(parts)
    except (KeyboardInterrupt, EOFError):
        # No server runs in this terminal yet. One runs apart from it where the start at login
        # served before setup began, or was registered in this run, which started it; else setup
        # has started none.
        console.say(_goes_on(parts) if ran_before or registered else _STOPPED)
        return 130
    child: Callable[[], int] | None = None
    try:
        if ran_before and login is not None:
            if key != "written":  # the server holds the key it would read again
                console.say(_KEEPS_RUNNING)
            else:
                try:
                    login.restart()
                except NotAvailable as refused:
                    console.say(str(refused))
                    console.say(_BY_HAND)
                    return 1
                console.say(_RESTARTED)
        elif not registered:
            child = parts.start_here()
            console.say(_HERE)
            console.say(f"The server's log is in {server_log(parts.settings)}.")
        if not _answers(parts):
            console.say(
                _waiting(
                    f"The server did not answer on port {DEFAULT_PORT} within {ANSWER_WAIT_S} "
                    f"seconds; {_log_place(parts, child)}.",
                    child,
                )
            )
            return _after(child, 1)
        first = parts.current()
        if isinstance(first, Mapping) and first.get("fmpKey") is False:
            console.say(_waiting(_NO_KEY, child))
            return _after(child, 1)
        status = _follow(parts, child is None, first)
        if status is None:
            console.say(
                _waiting(
                    f"The server stopped answering on port {DEFAULT_PORT} for a minute; "
                    f"{_log_place(parts, child)}.",
                    child,
                )
            )
            return _after(child, 1)
        if status == _KEYLESS:
            console.say(_waiting(_NO_KEY, child))
            return _after(child, 1)
        if not parts.open_page(ADDRESS):
            console.say(_OPEN)
        if status == _DONE:
            console.say(_READY)
        else:
            ended_so = _ENDED_SO.get(status, f"ended {status}")
            console.say(
                f"The first download {ended_so}. The status line of the page says why. "
                "Fairband tries again by itself."
            )
            if child is None:
                return 1
    except (KeyboardInterrupt, EOFError):
        if child is None:
            console.say(_goes_on(parts))
            return 130
        console.say(_STOPPED_WITH_CHILD)
        child()
        console.say(_AGAIN)
        return 130
    if child is None:
        return 0
    log = server_log(parts.settings)
    console.say(_STILL_HERE)
    code = child()
    if code in (0, 130):
        console.say(_FAIRBAND_STOPPED)
    else:
        console.say(f"Fairband's server ended with code {code}; its log is in {log}.")
    console.say(_AGAIN)
    return code


def run_remove(parts: Parts) -> int:
    """Take the start at login away and say what was done: 0, or 1 where it could not be."""
    if parts.login is None:
        parts.console.say(_NOTHING_TO_REMOVE)
        return 0
    try:
        said = parts.login.remove()
    except NotAvailable as refused:
        parts.console.say(str(refused))
        return 1
    for line in said:
        parts.console.say(line)
    return 0


def _the_key(parts: Parts) -> _KeyStep | None:
    """Step 1: what it did with the key; ``None`` where setup ends with 1."""
    console, settings = parts.console, parts.settings
    path = keys_path(settings)
    if parts.system.environ.get(FMP_KEY_ENV, "").strip():
        console.say(_KEY_IN_ENVIRONMENT)
        return "environment"
    try:
        held = load_keys(settings, env={}).fmp is not None
    except (ValueError, TypeError) as fault:  # each names the file and no value
        console.say(f"{fault}. {_MEND}")
        return None
    except OSError as fault:
        console.say(f"The keys file {path} could not be read ({type(fault).__name__}). {_MEND}")
        return None
    question = f"A keys file is already at {path}. Replace its FMP key? [y/N]: "
    if held and not confirm(console, question):
        return "kept"
    for _ in range(KEY_TRIES):
        key, plan = _ask_key(console), _ask_plan(console)
        check = parts.check_key(key, plan)
        if check == "refused":
            console.say(_REFUSED)
            continue
        if check == "unreached":
            console.say(_UNREACHED)
        try:
            written = write_keys_file(settings, key, plan)
        except ValueError as fault:  # names no value
            console.say(f"The keys file {path} was not written: {fault}.")
            return None
        except OSError as fault:
            console.say(f"The keys file {path} could not be written ({type(fault).__name__}).")
            return None
        console.say(f"Your FMP key is saved in {written}.")
        return "written"
    console.say(_THREE_REFUSED)
    return None


def _ask_key(console: Console) -> str:
    """The key, its spaces at its ends stripped; a blank one is asked again."""
    while True:
        key = console.ask_hidden(_KEY_QUESTION).strip()
        if key:
            return key


def _ask_plan(console: Console) -> str:
    """The plan's name, asked by its number in the list of ``PLANS``, which is said once: an
    empty answer is 1, Ultimate, and a plan's name in any case is taken too; any other answer is
    asked again, without the list."""
    numbered = {str(number): plan for number, plan in enumerate(PLANS.values(), 1)}
    console.say(_PLAN_LIST)
    for number, plan in numbered.items():
        console.say(f"  {number}. {plan.label}")
    while True:
        answer = console.ask(_PLAN_QUESTION).strip() or "1"
        chosen = numbered.get(answer) or plan_named(answer)
        if chosen is not None:
            return chosen.name
        console.say(_PLAN_AGAIN)


class _StoppedRegistering(Exception):
    """Ctrl-C, or the end of the input, at a question the start at login asked while it
    registered: part of it may be set already."""


def _the_start_at_login(parts: Parts, offered: bool) -> bool:
    """Step 2: whether the start at login was registered now. Not ``offered`` where the key comes
    from the environment, which a server started at login does not see: that is said, and the
    rest is as on a no. A stop at a question of the registration is ``_StoppedRegistering``."""
    console, login = parts.console, parts.login
    if login is None:
        console.say(_NO_LOGIN)
        return False
    if not offered:
        console.say(_NO_LOGIN_FOR_ENVIRONMENT)
        _say_if_still_registered(console, login)
        return False
    question = _LOGIN_QUESTION.get(parts.system.platform, _LOGIN_QUESTION_HERE)
    if not confirm(console, question):
        _say_if_still_registered(console, login)
        return False
    try:
        said = login.register(parts.settings)
    except NotAvailable as refused:
        console.say(str(refused))
        return False
    except (KeyboardInterrupt, EOFError):
        raise _StoppedRegistering from None
    for line in said:
        console.say(line)
    return True


def _say_if_still_registered(console: Console, login: StartAtLogin) -> None:
    """Say that the start at login set before stays, where it is set; where that cannot be
    asked, the sentence why, and nothing more, as for one not set."""
    try:
        still = login.registered()
    except NotAvailable as refused:
        console.say(str(refused))
        return
    if still:
        console.say(_STILL_AT_LOGIN)


def _answers(parts: Parts) -> bool:
    """Whether the port answers within ``ANSWER_WAIT_S`` seconds, asked every second."""
    for _ in range(ANSWER_WAIT_S):
        if parts.serving():
            return True
        parts.sleep(1)
    return parts.serving()


def _follow(parts: Parts, apart: bool, answer: Mapping[str, Any] | None) -> str | None:
    """Step 5's progress from ``answer``, the state read as the server answered, and how it
    ended: the status of the newest full run on record once no run is alive after a full one was
    seen, the complete line drawn where it is ``"done"``; ``"done"`` where none came in
    ``NO_RUN_S`` seconds, which is said; ``None`` where the server answered nothing for
    ``SILENT_S`` seconds; ``_KEYLESS`` where an answer says the server holds no key, each answer
    being looked at for it until one carries the word. Where ``answer`` holds no full run, that
    setup checks whether a download is due is said first. The first full run seen says what
    happens and how long it takes, and, where the server runs ``apart`` from this terminal, what
    becomes of the download on this platform and the address to open if the terminal is
    closed."""
    console = parts.console
    seen = key_said = False
    elapsed = silent = 0
    printed_at: int | None = None
    if _full_run(answer) is None:
        console.say(_CHECKING)
    while True:
        if answer is None:
            silent += READ_EVERY_S
            if silent >= SILENT_S:
                return None
        else:
            silent = 0
            if not key_said and "fmpKey" in answer:
                key_said = True
                if answer["fmpKey"] is False:
                    return _KEYLESS
            run = _full_run(answer)
            if run is not None:
                if not seen:
                    _say_the_download_begins(parts, apart)
                seen = True
                line = progress_line(run)
                if console.draw is not None:
                    console.draw(line)
                elif printed_at is None or elapsed - printed_at >= PRINT_EVERY_S:
                    console.say(line)
                    printed_at = elapsed
            elif seen and answer.get("refresh") is None:
                status = _ended(answer)
                if status == _DONE and console.draw is not None:
                    console.draw(_COMPLETE)
                elif status == _DONE:
                    console.say(_COMPLETE)
                return status
        if not seen and elapsed >= NO_RUN_S:
            console.say(_NO_DOWNLOAD)
            return _DONE
        parts.sleep(READ_EVERY_S)
        elapsed += READ_EVERY_S
        answer = parts.current()


def _full_run(answer: Mapping[str, Any] | None) -> Mapping[str, Any] | None:
    """The full run alive in ``answer``, a refresh state; ``None`` where it holds none."""
    run = None if answer is None else answer.get("refresh")
    return run if isinstance(run, Mapping) and run.get("kind") == "full" else None


def _say_the_download_begins(parts: Parts, apart: bool) -> None:
    """What the first full run seen says before its first line: that Fairband fetches company
    data, that the page opens when it ends and how long it takes; then, where the server runs
    ``apart`` from this terminal, what becomes of the download on this platform, where
    ``_DOWNLOAD`` holds a sentence for it, and the address to open once it ends if the terminal
    is closed, on WSL if this one is closed while another stays open."""
    parts.console.say(_FETCHING)
    parts.console.say(_HOW_LONG)
    if not apart:
        return
    platform = parts.system.platform
    becomes = _DOWNLOAD.get(platform)
    if becomes is not None:
        parts.console.say(becomes)
    parts.console.say(_IF_CLOSED_ON.get(platform, _IF_CLOSED))


def _ended(answer: Mapping[str, Any]) -> str:
    """How the newest full run on record of ``answer`` ended, from ``last`` and then ``recent``,
    the newest first; ``"done"`` where none is on record."""
    recent = answer.get("recent")
    for run in [answer.get("last"), *(recent if isinstance(recent, list) else [])]:
        if isinstance(run, Mapping) and run.get("kind") == "full":
            return str(run.get("status") or _DONE)
    return _DONE


def _log_place(parts: Parts, child: Callable[[], int] | None) -> str:
    """Where the server's log is: its file, for the child and on Windows; else systemd's
    journal."""
    if child is not None or parts.system.platform == "windows":
        return f"its log is in {server_log(parts.settings)}"
    return f"`journalctl --user -u {UNIT}` shows its log"


def _goes_on(parts: Parts) -> str:
    """The sentence of a stop where the start at login runs the server: it goes on running, on
    this platform while what keeps it lasts."""
    return f"{_STOPPED_GOES_ON}{_GOES_ON_WHILE.get(parts.system.platform, '')}."


def _waiting(sentence: str, child: Callable[[], int] | None) -> str:
    """``sentence``, and how to stop the server started in this terminal where setup is about to
    wait for it."""
    return sentence if child is None else f"{sentence} {_PRESS_CTRL_C}"


def _after(child: Callable[[], int] | None, code: int) -> int:
    """``code``, once the server started in this terminal, where there is one, has ended."""
    if child is not None:
        child()
    return code


def _claude_code(parts: Parts) -> None:
    """Step 3."""
    console, system, repo = parts.console, parts.system, parts.repo
    windows = system.platform == "windows"
    if repo is None:
        console.say(_NO_CLONE)
        lines = (
            (_MCP_LINE, _WINDOWS_MKDIR_LINE, _JUNCTION_LINE)
            if windows
            else (_MCP_LINE, _MKDIR_LINE, _LINK_LINE)
        )
        for line in lines:
            console.say(_INDENT + line)
        return
    target = repo / "playbook" / "fairband-research"
    link = system.home / ".claude" / "skills" / "fairband-research"
    register = [
        *("claude", "mcp", "add", "--scope", "user", "fairband", "--"),
        *("uv", "run", "--directory", str(repo), "fairband", "mcp"),
    ]
    linking = (
        ["cmd.exe", "/c", "mklink", "/J", str(link), str(target)]
        if windows
        else ["ln", "-s", str(target), str(link)]
    )
    shown = [_shown(words, windows) for words in (register, linking)]
    claude = system.which("claude")
    if claude is None or not confirm(console, _CLAUDE_QUESTION):
        # The line that makes the link's folder, which a new Claude Code may not hold yet.
        folder = (
            _shown(["cmd.exe", "/c", "mkdir", str(link.parent)], windows)
            if windows
            else _MKDIR_LINE
        )
        console.say(_NO_CLAUDE if claude is None else _LATER)
        for line in (shown[0], folder, shown[1]):
            console.say(_INDENT + line)
        return
    # Windows starts no .cmd file by its bare name, so claude runs there by the path found.
    ran = system.run([claude, *register[1:]] if windows else register, None)
    if ran.code == 0:
        console.say(_TOOLS_REGISTERED)
    elif _ALREADY in ran.out.lower():
        console.say(_TOOLS_THERE)
    else:
        console.say(
            f"The command `{shown[0]}` ended with code {ran.code}, so Fairband's tools are not "
            "registered in Claude Code; run it by hand to see why."
        )
    console.say(_linked(system, linking, shown[1], link, target))


def _linked(system: System, linking: list[str], shown: str, link: Path, target: Path) -> str:
    """Link the research playbook at ``link`` with the command ``linking``, where nothing is
    there yet, and answer the sentence of what was done."""
    if link.is_symlink() or link.exists():
        if _leads_to(link, target):
            return f"The research playbook is already linked at {link}."
        return (
            f"{link} is already there and does not lead to this clone's playbook, so it is left "
            "as it is."
        )
    try:
        link.parent.mkdir(parents=True, exist_ok=True)
    except OSError as fault:
        return (
            f"The folder {link.parent} could not be made ({type(fault).__name__}), so the "
            "research playbook is not linked."
        )
    ran = system.run(linking, None)
    if ran.code == 0:
        return f"The research playbook is linked at {link}."
    return (
        f"The command `{shown}` ended with code {ran.code}, so the research playbook is not "
        "linked; run it by hand to see why."
    )


def _leads_to(link: Path, target: Path) -> bool:
    """Whether ``link`` leads to the folder ``target``."""
    try:
        return link.resolve() == target.resolve()
    except (OSError, RuntimeError):
        return False


def _shown(words: list[str], windows: bool) -> str:
    """``words`` as one command line a user types: in Windows' quoting there, else a POSIX
    shell's."""
    return subprocess.list2cmdline(words) if windows else shlex.join(words)
