"""``fairband setup`` and its ``--remove`` (spec 2026-11-27 automatic refresh, 4.7), on doubles:
the machine of ``support.install``, a console that plays the lines a user types, a start at login
that records its acts, a refresh state that plays its answers, a browser that is not opened and a
sleep that only counts. No test reads the terminal, opens a browser, starts a process, opens a
socket or calls FMP."""

import re
import shlex
import subprocess
from collections.abc import Callable, Iterator, Mapping
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from support.install import Machine
from support.system import needs_windows

from fairband.config import Settings, keys_path, load_keys
from fairband.install.flow import (
    STAGE_WORDS,
    Console,
    KeyCheck,
    Parts,
    confirm,
    login_for,
    progress_line,
    run_remove,
    run_setup,
)
from fairband.install.keys_file import write_keys_file
from fairband.install.login import NotAvailable, StartAtLogin
from fairband.install.system import Platform, Ran
from fairband.install.systemd import SystemdUnit
from fairband.install.windows import WindowsRun
from fairband.install.wsl import WslStart

KEY = "sk-live-0123456789abcdef"
ADDRESS = "http://127.0.0.1:8470"
READY = f"Fairband is ready at {ADDRESS}"
CONTROLS = Path(__file__).parents[2] / "src" / "fairband" / "web" / "static" / "controls.js"
NO_RUN: dict[str, Any] = {"refresh": None, "fmpKey": True}
CLAUDE_QUESTION = "Register Fairband's tools and its research playbook in Claude Code now? [Y/n]: "
LATER = "To connect Claude Code to Fairband later, run these commands:"
# What becomes of the download, and of the server at a Ctrl-C, where the start at login runs it.
DOWNLOAD = {
    "linux": "The download goes on while you stay logged in to this computer.",
    # What the next start of Windows does is the registration's own sentences to say.
    "wsl": "Keep one WSL terminal open until the download ends.",
    "windows": "The download goes on if you close this terminal.",
}
GOES_ON = {
    "linux": (
        f"Setup stopped; Fairband's server goes on running at {ADDRESS} while you stay logged in "
        "to this computer."
    ),
    "wsl": (
        f"Setup stopped; Fairband's server goes on running at {ADDRESS} while a WSL terminal "
        "stays open."
    ),
    "windows": f"Setup stopped; Fairband's server goes on running at {ADDRESS}.",
}
NO_KEY = (
    "The server holds no FMP key, so it downloads nothing. Run fairband setup again and give the "
    "key."
)
AGAIN = "Start it again with: uv run fairband serve"
MKDIR = "    mkdir -p ~/.claude/skills"
KEY_QUESTION = "FMP API key (the input is hidden): "
# The plan's question: these three lines said, then the question asked.
PLAN_LINES = ["Your FMP plan:", "  1. Ultimate", "  2. Premium"]
PLAN_QUESTION = "Type 1 or 2, then press Enter (Enter alone means 1): "
TYPE_1_OR_2 = "Type 1 or 2."
LOGIN_QUESTION = {
    "linux": "Start Fairband when you log in to this computer? [Y/n]: ",
    "wsl": "Start Fairband when you log in to Windows? [Y/n]: ",
    "windows": "Start Fairband when you log in to Windows? [Y/n]: ",
}
HERE = "The server runs in this terminal. Keep it open; Ctrl-C stops Fairband."
# What the progress says while no full run was seen, at the first one seen, and at the ends.
CHECKING = "Checking whether a download is due. This takes up to 90 seconds."
FETCHING = "Fairband is fetching company data now. The page opens when the download ends."
HOW_LONG = (
    "A full download takes about 20 to 30 minutes on the Ultimate plan and about 70 on Premium."
)
# Where the server runs apart, after the platform's sentence: the terminal may be closed. On WSL
# the distribution stops with its last terminal, so the sentence speaks of this one and another.
IF_CLOSED = f"If you close this terminal, open {ADDRESS} in your browser once the download ends."
IF_CLOSED_ON_WSL = (
    f"If you close this one and keep another open, open {ADDRESS} in your browser once the "
    "download ends."
)
COMPLETE = "download complete  [####################] 100%"
NO_DOWNLOAD = "No download started, so the data in the store is as it was."
OPEN = f"Open {ADDRESS} in your browser."
FETCHING_0_OF_10 = "fetching 0 of 10  [....................]   0%"
FETCHING_5_OF_10 = "fetching 5 of 10  [##########..........]  50%"


def if_closed(platform: str) -> str:
    """The sentence of a terminal closed, said after the platform's where the server runs
    apart."""
    return IF_CLOSED_ON_WSL if platform == "wsl" else IF_CLOSED


def did_not_end_done(ended_so: str) -> str:
    """The last sentence of a first download that did not end done."""
    return (
        f"The first download {ended_so}. The status line of the page says why. Fairband tries "
        "again by itself."
    )


def full_at(done: int, remaining: int, stage: str = "fetch") -> dict[str, Any]:
    """The refresh state's answer while a full run is alive at ``stage``."""
    run = {"kind": "full", "stage": stage, "done": done, "failed": 0, "remaining": remaining}
    return {"refresh": run, "fmpKey": True}


def ended(*runs: tuple[str, str]) -> dict[str, Any]:
    """The refresh state's answer with no run alive, its newest runs on record each a kind and a
    status, the newest first: ``last`` and ``recent``, as the server answers."""
    records = [
        {"id": 9 - n, "kind": kind, "status": status} for n, (kind, status) in enumerate(runs)
    ]
    return {"refresh": None, "fmpKey": True, "last": records[0], "recent": records}


def after(parts: "Setup", line: str, count: int) -> list[str]:
    """The ``count`` lines said after ``line``, where it is first said."""
    at = parts.printed.index(line)
    return parts.printed[at + 1 : at + 1 + count]


def key_lines(machine: Machine) -> list[str]:
    """What the key's step says and asks where the key is typed and the plan is an empty
    answer."""
    saved = f"Your FMP key is saved in {keys_path(machine.settings())}."
    return [KEY_QUESTION, *PLAN_LINES, PLAN_QUESTION, saved]


def claude_lines(parts: "Setup", machine: Machine) -> list[str]:
    """The Claude Code question on a no, and the commands printed after it."""
    assert parts.repo is not None
    target = parts.repo / "playbook" / "fairband-research"
    return [
        CLAUDE_QUESTION,
        LATER,
        "    " + shlex.join(mcp_add(parts.repo)),
        MKDIR,
        "    " + shlex.join(["ln", "-s", str(target), str(skills_link(machine))]),
    ]


class Login:
    """A start at login that records its acts in ``calls`` (``register``, ``restart``,
    ``remove``; not the questions ``registered`` and ``serves``) and makes the machine's server
    answer where it starts one, unless ``starts`` is false. ``refuses`` makes an act raise."""

    def __init__(self, machine: Machine) -> None:
        self.machine = machine
        self.calls: list[str] = []
        self.is_registered = False
        self.is_serving = False
        self.starts = True
        self.refusals: dict[str, NotAvailable] = {}

    def refuses(self, refusal: NotAvailable, act: str = "register") -> None:
        self.refusals[act] = refusal

    def registered(self) -> bool:
        return self.is_registered

    def register(self, settings: Settings) -> list[str]:
        self._act("register")
        self.is_registered = True
        self._start()
        return ["Fairband will start at login."]

    def restart(self) -> None:
        self._act("restart")
        self._start()

    def serves(self) -> bool:
        return self.is_serving

    def remove(self) -> list[str]:
        self._act("remove")
        self.is_registered = False
        return ["Fairband will no longer start at login."]

    def _act(self, act: str) -> None:
        self.calls.append(act)
        if act in self.refusals:
            raise self.refusals[act]

    def _start(self) -> None:
        if self.starts:
            self.is_serving = self.machine.serving = True


class Setup:
    """The parts of one setup over ``machine``, each a double, built by ``build``.

    - ``answers``: the lines the user types, in order (``console_answers``); an exception among
      them is raised where its line would be read, and a question asked after the last is the end
      of the input. ``printed``: everything said, every question and every line drawn; ``asked``:
      every question; ``hidden_questions``: those asked with the input hidden; ``drawn``: the
      lines drawn in place, where ``terminal`` is true.
    - ``login``: the start at login's double; ``login_here``: the start at login the parts carry,
      ``login`` unless a test gives another, or ``None`` for a system with none.
    - ``checks``: what FMP answers of each key in turn, the last repeated
      (``check_key_answers``); ``checked``: each key and plan asked.
    - ``states``: the refresh state's answers in turn, the last repeated (``plays``).
    - ``started_here``: the servers started as this terminal's child, which answer on the port
      unless ``child_serves`` is false; ``child_code``: what the wait for one answers
      (``child_exits_with``); ``waited``: the waits for it.
    - ``opens``: whether the browser opens; ``opened``: the addresses asked.
    - ``read_at``, ``started_at`` and ``opened_at``: for each read of the refresh state, each
      server started here and each page opened, the number of lines in ``printed`` before it, so
      a test reads where among the lines it came.
    - ``slept``: the seconds slept, counted and not slept."""

    def __init__(self, machine: Machine, repo: Path) -> None:
        self.machine = machine
        self.repo: Path | None = repo
        self.answers: list[str | BaseException] = []
        self.printed: list[str] = []
        self.asked: list[str] = []
        self.hidden_questions: list[str] = []
        self.drawn: list[str] = []
        self.interactive = True
        self.terminal = True
        self.login = Login(machine)
        self.login_here: StartAtLogin | None = self.login
        self.checks: list[KeyCheck] = ["answered"]
        self.checked: list[tuple[str, str]] = []
        self.states: list[Mapping[str, Any] | None | BaseException] = [NO_RUN]
        self.started_here = 0
        self.child_serves = True
        self.child_code = 0
        self.waited = 0
        self.opens = True
        self.opened: list[str] = []
        self.read_at: list[int] = []
        self.started_at: list[int] = []
        self.opened_at: list[int] = []
        self.slept = 0.0

    def console_answers(self, *answers: str | BaseException) -> None:
        self.answers = list(answers)

    def check_key_answers(self, *checks: KeyCheck) -> None:
        self.checks = list(checks)

    def plays(self, states: list[Mapping[str, Any] | None | BaseException]) -> None:
        self.states = list(states)

    def child_exits_with(self, code: int) -> None:
        self.child_code = code

    def build(self) -> Parts:
        console = Console(
            say=self.printed.append,
            ask=self._ask,
            ask_hidden=self._ask_hidden,
            interactive=self.interactive,
            draw=self._draw if self.terminal else None,
        )
        return Parts(
            system=self.machine.system(),
            console=console,
            settings=self.machine.settings(),
            login=self.login_here,
            check_key=self._check_key,
            serving=lambda: self.machine.serving,
            current=self._current,
            start_here=self._start_here,
            open_page=self._open_page,
            sleep=self._sleep,
            repo=self.repo,
        )

    def said(self) -> str:
        return "\n".join(self.printed)

    def _ask(self, question: str) -> str:
        self.asked.append(question)
        self.printed.append(question)
        if not self.answers:
            raise EOFError
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    def _ask_hidden(self, question: str) -> str:
        self.hidden_questions.append(question)
        return self._ask(question)

    def _draw(self, line: str) -> None:
        self.drawn.append(line)
        self.printed.append(line)

    def _check_key(self, key: str, plan: str) -> KeyCheck:
        self.checked.append((key, plan))
        return self.checks.pop(0) if len(self.checks) > 1 else self.checks[0]

    def _current(self) -> Mapping[str, Any] | None:
        self.read_at.append(len(self.printed))
        state = self.states.pop(0) if len(self.states) > 1 else self.states[0]
        if isinstance(state, BaseException):
            raise state
        return state

    def _start_here(self) -> Callable[[], int]:
        self.started_at.append(len(self.printed))
        self.started_here += 1
        if self.child_serves:
            self.machine.serving = True
        return self._wait

    def _wait(self) -> int:
        self.waited += 1
        return self.child_code

    def _open_page(self, address: str) -> bool:
        self.opened_at.append(len(self.printed))
        self.opened.append(address)
        return self.opens

    def _sleep(self, seconds: float) -> None:
        self.slept += seconds


@pytest.fixture
def parts(machine: Machine, tmp_path: Path) -> Iterator[Setup]:
    """A setup on a Linux machine where Claude Code and ``ln`` are on the path, the clone in
    ``fairband`` of the temporary folder. Every line typed must be read by a question."""
    repo = tmp_path / "fairband"
    (repo / "playbook" / "fairband-research").mkdir(parents=True)
    machine.found["claude"] = "/usr/bin/claude"
    machine.found["ln"] = "/usr/bin/ln"
    setup = Setup(machine, repo)
    yield setup
    assert setup.answers == [], "a line was typed that no question read"


def files_outside_the_keys_file(machine: Machine) -> list[Path]:
    """Every file under the machine's home but the keys file."""
    keys = keys_path(machine.settings())
    return [path for path in machine.home.rglob("*") if path.is_file() and path != keys]


def mcp_add(repo: Path | str) -> list[str]:
    return [
        "claude",
        "mcp",
        "add",
        "--scope",
        "user",
        "fairband",
        "--",
        "uv",
        "run",
        "--directory",
        str(repo),
        "fairband",
        "mcp",
    ]


def skills_link(machine: Machine) -> Path:
    return machine.home / ".claude" / "skills" / "fairband-research"


def symlink_or_skip(link: Path, target: Path) -> None:
    """``link`` made a symbolic link to ``target``; the test is skipped where this system does not
    let the user make one (Windows without the right)."""
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("this system does not let the user make a symbolic link")


# ------------------------------------------------------------------------------ the whole setup


def test_a_whole_setup_keeps_the_key_in_the_keys_file_alone(parts: Setup, machine: Machine) -> None:
    class Started(SystemdUnit):
        """The real unit, whose enable --now starts a server that answers."""

        def register(self, settings: Settings) -> list[str]:
            said = super().register(settings)
            machine.serving = True
            return said

    parts.login_here = Started(machine.system())
    parts.console_answers(KEY, "premium", "y", "n")  # the key, the plan, login, Claude
    parts.plays([None, full_at(0, 1570), full_at(461, 1109), NO_RUN])
    assert run_setup(parts.build()) == 0
    keys = load_keys(machine.settings(), env={})
    assert keys.fmp == KEY and keys.plan.name == "premium"
    everything = parts.said() + repr(machine.ran) + repr(machine.run_key.values)
    everything += "".join(path.read_text() for path in files_outside_the_keys_file(machine))
    assert KEY not in everything
    assert (machine.home / ".config" / "systemd" / "user" / "fairband.service").is_file()
    assert parts.hidden_questions == [KEY_QUESTION]
    assert parts.drawn == [
        "fetching 0 of 1,570  [....................]   0%",
        "fetching 461 of 1,570  [#####...............]  29%",
        COMPLETE,
    ]
    assert READY in parts.printed
    assert parts.opened == [ADDRESS]


def test_a_whole_setup_says_its_sentences_in_order(parts: Setup, machine: Machine) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(0, 10), ended(("full", "done"))])
    assert run_setup(parts.build()) == 0
    assert parts.printed == [
        *key_lines(machine),
        LOGIN_QUESTION["linux"],
        "Fairband will start at login.",
        *claude_lines(parts, machine),
        FETCHING,
        HOW_LONG,
        DOWNLOAD["linux"],
        IF_CLOSED,
        FETCHING_0_OF_10,
        COMPLETE,
        READY,
    ]
    # Every question is asked before the state is first read, and the page opens after the
    # progress's last line, before READY.
    assert parts.read_at[0] == parts.printed.index(FETCHING)
    assert parts.opened == [ADDRESS] and parts.opened_at == [parts.printed.index(READY)]


@pytest.mark.parametrize("platform", ["linux", "wsl", "windows"])
def test_what_becomes_of_the_download_follows_the_platform(
    parts: Setup, machine: Machine, platform: str
) -> None:
    if platform == "wsl":
        machine.wsl()
    elif platform == "windows":
        machine.windows()
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(0, 10), ended(("full", "done"))])
    assert run_setup(parts.build()) == 0
    assert after(parts, DOWNLOAD[platform], 4) == [
        if_closed(platform),
        FETCHING_0_OF_10,
        COMPLETE,
        READY,
    ]
    assert [line for line in parts.printed if "download goes on" in line or "Keep one" in line] == [
        DOWNLOAD[platform]
    ]
    assert "start of Windows" not in parts.said() and "by itself" not in parts.said()


def test_a_setup_with_the_server_here_says_its_sentences_in_order(
    parts: Setup, machine: Machine
) -> None:
    parts.console_answers(KEY, "", "n", "y")
    parts.plays([full_at(0, 10), ended(("full", "done"))])
    assert run_setup(parts.build()) == 0
    log = machine.settings().data_dir / "server.log"
    assert parts.printed == [
        *key_lines(machine),
        LOGIN_QUESTION["linux"],
        CLAUDE_QUESTION,
        "Fairband's tools are registered in Claude Code for your user.",
        f"The research playbook is linked at {skills_link(machine)}.",
        HERE,
        f"The server's log is in {log}.",
        FETCHING,
        HOW_LONG,
        FETCHING_0_OF_10,
        COMPLETE,
        READY,
        "Fairband runs in this terminal until Ctrl-C.",
        "Fairband stopped.",
        AGAIN,
    ]
    # The server stops with this terminal, so no address is given for a terminal closed.
    assert IF_CLOSED not in parts.printed
    # Every question is asked before the server starts; the page opens before READY.
    assert parts.started_at == [parts.printed.index(HERE)]
    assert parts.read_at[0] == parts.printed.index(FETCHING)
    assert parts.opened == [ADDRESS] and parts.opened_at == [parts.printed.index(READY)]


# ------------------------------------------------------------------------- a server that answers


def test_a_server_that_already_answers_stops_setup_before_any_question(
    parts: Setup, machine: Machine
) -> None:
    machine.serving = True
    assert run_setup(parts.build()) == 1
    assert parts.asked == [] and "Stop it, then run fairband setup again." in parts.printed[-1]
    assert "A server already answers on port 8470." in parts.printed[-1]
    assert not keys_path(machine.settings()).exists() and parts.login.calls == []


def test_on_windows_the_stop_says_where_to_end_the_server(parts: Setup, machine: Machine) -> None:
    machine.windows()
    machine.serving = True
    assert run_setup(parts.build()) == 1
    # A server inside WSL answers on Windows' localhost too: it is stopped there, not in Task
    # Manager.
    assert parts.printed == [
        (
            "A server already answers on port 8470. Stop it, then run fairband setup again: a "
            "server started here shows in Task Manager as pythonw.exe, and one that runs inside "
            "WSL is stopped there."
        )
    ]


def test_a_server_the_registration_started_is_restarted_for_the_new_key(
    parts: Setup, machine: Machine
) -> None:
    machine.serving, parts.login.is_serving, parts.login.is_registered = True, True, True
    parts.console_answers(KEY, "", "y", "n")
    assert run_setup(parts.build()) == 0
    assert "restart" in parts.login.calls
    assert "Fairband's server was started again, so it reads the keys file as it is now." in (
        parts.printed
    )


def test_a_registration_made_in_this_run_is_not_started_again(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    assert run_setup(parts.build()) == 0
    assert parts.login.calls == ["register"] and parts.started_here == 0


KEEPS_RUNNING = "Fairband's server keeps running, as the keys file is unchanged."


def test_a_kept_key_with_a_server_of_the_registration_running_restarts_nothing(
    parts: Setup, machine: Machine
) -> None:
    write_keys_file(machine.settings(), "old-key", "ultimate")
    machine.serving, parts.login.is_serving, parts.login.is_registered = True, True, True
    parts.console_answers("", "n", "n")  # keep the key, no new login, no Claude
    assert run_setup(parts.build()) == 0
    assert parts.login.calls == [] and parts.started_here == 0
    assert KEEPS_RUNNING in parts.printed
    assert "Fairband's server was started again" not in parts.said()


def test_a_key_from_the_environment_with_a_server_of_the_registration_restarts_nothing(
    parts: Setup, machine: Machine
) -> None:
    machine.environ["FAIRBAND_FMP_KEY"] = KEY
    machine.serving, parts.login.is_serving, parts.login.is_registered = True, True, True
    parts.console_answers("n")
    assert run_setup(parts.build()) == 0
    assert parts.login.calls == [] and parts.started_here == 0
    assert KEEPS_RUNNING in parts.printed


def test_a_restart_that_fails_says_how_to_start_by_hand_and_ends_with_1(
    parts: Setup, machine: Machine
) -> None:
    machine.serving, parts.login.is_serving, parts.login.is_registered = True, True, True
    parts.login.refuses(NotAvailable("The command `x` ended with code 5."), act="restart")
    parts.console_answers(KEY, "", "n", "n")  # Claude Code is asked before the restart
    assert run_setup(parts.build()) == 1
    assert parts.printed[-2:] == [
        "The command `x` ended with code 5.",
        f"Start the server by hand with `uv run fairband serve`, then open {ADDRESS}.",
    ]
    assert parts.started_here == 0


# -------------------------------------------------------------------------------------- the key


def test_a_key_fmp_refuses_is_asked_again_and_never_written(parts: Setup, machine: Machine) -> None:
    parts.check_key_answers("refused", "answered")
    parts.console_answers("wrong", "", KEY, "", "n", "n")
    assert run_setup(parts.build()) == 0
    assert load_keys(machine.settings(), env={}).fmp == KEY and "wrong" not in parts.said()
    assert parts.checked == [("wrong", "ultimate"), (KEY, "ultimate")]
    assert "FMP refused this key." in parts.printed


def test_three_keys_fmp_refuses_end_setup_with_nothing_written(
    parts: Setup, machine: Machine
) -> None:
    parts.check_key_answers("refused")
    parts.console_answers("one", "", "two", "", "three", "")
    assert run_setup(parts.build()) == 1
    assert parts.printed[-1] == (
        "FMP refused three keys, so setup stops here; nothing was changed. Check the key and your "
        "plan at financialmodelingprep.com, then run fairband setup again."
    )
    assert not keys_path(machine.settings()).exists() and parts.login.calls == []


def test_a_key_fmp_could_not_check_is_said_and_taken(parts: Setup, machine: Machine) -> None:
    parts.check_key_answers("unreached")
    parts.console_answers(KEY, "", "n", "n")
    assert run_setup(parts.build()) == 0
    assert "FMP could not be reached, so the key was not checked." in parts.printed
    assert load_keys(machine.settings(), env={}).fmp == KEY


def test_a_blank_key_and_a_plan_fmp_does_not_sell_are_asked_again(
    parts: Setup, machine: Machine
) -> None:
    parts.console_answers("   ", f"  {KEY}\t", "gold", " Premium ", "n", "n")
    assert run_setup(parts.build()) == 0
    keys = load_keys(machine.settings(), env={})
    assert keys.fmp == KEY and keys.plan.name == "premium"
    assert parts.hidden_questions == [KEY_QUESTION] * 2
    assert parts.asked.count(PLAN_QUESTION) == 2 and parts.printed.count(TYPE_1_OR_2) == 1
    assert parts.checked == [(KEY, "premium")]


@pytest.mark.parametrize(
    ("answers", "plan"),
    [
        (("",), "ultimate"),
        (("1",), "ultimate"),
        ((" 2 ",), "premium"),
        (("PREMIUM",), "premium"),
        (("ultimate",), "ultimate"),
        # Each wrong answer is followed by a 2.
        (("0", "2"), "premium"),
        (("3", "2"), "premium"),
        (("1.", "2"), "premium"),
        (("two", "2"), "premium"),
    ],
)
def test_the_plan_is_asked_by_number(
    parts: Setup, machine: Machine, answers: tuple[str, ...], plan: str
) -> None:
    parts.console_answers(KEY, *answers, "y", "n")
    assert run_setup(parts.build()) == 0
    # The list is said once, its lines not asked; a wrong answer asks the last line again.
    assert after(parts, KEY_QUESTION, 4) == [*PLAN_LINES, PLAN_QUESTION]
    assert parts.printed.count(PLAN_LINES[0]) == 1 and not set(PLAN_LINES) & set(parts.asked)
    assert parts.asked.count(PLAN_QUESTION) == len(answers)
    wrong = len(answers) - 1
    assert parts.printed.count(TYPE_1_OR_2) == wrong
    if wrong:
        assert after(parts, TYPE_1_OR_2, 1) == [PLAN_QUESTION]
    assert load_keys(machine.settings(), env={}).plan.name == plan
    assert parts.checked == [(KEY, plan)]


def test_a_keys_file_already_there_is_kept_on_a_no(parts: Setup, machine: Machine) -> None:
    write_keys_file(machine.settings(), "old-key", "ultimate")
    parts.console_answers("", "n", "n")  # keep the key, no login, no Claude
    assert run_setup(parts.build()) == 0
    assert load_keys(machine.settings(), env={}).fmp == "old-key" and parts.hidden_questions == []
    path = keys_path(machine.settings())
    assert parts.asked[0] == f"A keys file is already at {path}. Replace its FMP key? [y/N]: "


def test_a_keys_file_already_there_is_replaced_on_a_yes(parts: Setup, machine: Machine) -> None:
    write_keys_file(machine.settings(), "old-key", "ultimate")
    parts.console_answers("yes", KEY, "", "n", "n")
    assert run_setup(parts.build()) == 0
    assert load_keys(machine.settings(), env={}).fmp == KEY


def test_a_keys_file_that_is_no_toml_ends_setup_naming_its_path(
    parts: Setup, machine: Machine
) -> None:
    path = keys_path(machine.settings())
    path.parent.mkdir(parents=True)
    path.write_text('fmp = "old-key\n')
    assert run_setup(parts.build()) == 1
    assert parts.printed == [
        (
            f"{path} is not valid TOML. Mend the keys file or move it away, then run fairband "
            "setup again."
        )
    ]
    assert "old-key" in path.read_text() and parts.login.calls == []


def test_a_keys_file_the_writer_does_not_keep_ends_setup_naming_its_path(
    parts: Setup, machine: Machine
) -> None:
    path = keys_path(machine.settings())
    path.parent.mkdir(parents=True)
    path.write_text('[keys]\nfmp = "old-key"\nlist = ["kept"]\n')
    parts.console_answers("y", KEY, "")
    assert run_setup(parts.build()) == 1
    assert parts.printed[-1].startswith(f"The keys file {path} was not written: keys.list ")
    assert KEY not in parts.said() and "old-key" not in parts.said()
    assert parts.login.calls == [] and "old-key" in path.read_text()


def test_a_key_in_the_environment_is_not_asked(parts: Setup, machine: Machine) -> None:
    machine.environ["FAIRBAND_FMP_KEY"] = KEY
    parts.console_answers("n")  # Claude Code alone: no start at login is offered
    assert run_setup(parts.build()) == 0
    assert parts.hidden_questions == [] and KEY not in parts.said()
    assert parts.printed[:9] == [
        "FAIRBAND_FMP_KEY holds your FMP key, so setup asks for none.",
        (
            "A server that starts at login cannot read that variable: to start Fairband at login, "
            "unset it and run fairband setup again, which saves the key in the keys file."
        ),
        *claude_lines(parts, machine),
        HERE,
        f"The server's log is in {machine.settings().data_dir / 'server.log'}.",
    ]
    assert parts.asked == [CLAUDE_QUESTION]
    assert parts.login.calls == [] and parts.started_here == 1
    assert not keys_path(machine.settings()).exists()
    assert KEY not in repr(machine.ran) and KEY not in repr(machine.run_key.values)


def test_a_key_in_the_environment_on_a_system_with_no_start_at_login_says_there_is_none(
    parts: Setup, machine: Machine
) -> None:
    machine.platform = "other"
    machine.environ["FAIRBAND_FMP_KEY"] = KEY
    parts.login_here = None
    parts.console_answers("n")
    assert run_setup(parts.build()) == 0
    assert parts.printed[:2] == [
        "FAIRBAND_FMP_KEY holds your FMP key, so setup asks for none.",
        "Fairband cannot start at login on this system.",
    ]
    assert "unset it" not in parts.said() and parts.started_here == 1


# ----------------------------------------------------------------------------- the start at login


def test_no_start_at_login_runs_the_server_in_this_terminal(parts: Setup) -> None:
    parts.console_answers(KEY, "", "n", "n")
    parts.child_exits_with(0)
    assert run_setup(parts.build()) == 0
    assert parts.started_here == 1 and any("Keep it open" in line for line in parts.printed)
    assert "The server runs in this terminal. Keep it open; Ctrl-C stops Fairband." in (
        parts.printed
    )
    assert parts.login.calls == [] and parts.waited == 1


def test_a_system_with_no_start_at_login_says_so_and_runs_the_server_here(parts: Setup) -> None:
    parts.login_here = None
    parts.console_answers(KEY, "", "n")
    assert run_setup(parts.build()) == 0
    assert "Fairband cannot start at login on this system." in parts.printed
    assert not any(question.startswith("Start Fairband when") for question in parts.asked)
    assert parts.started_here == 1


@pytest.mark.parametrize(
    ("platform", "question"),
    [
        ("windows", "Start Fairband when you log in to Windows? [Y/n]: "),
        ("wsl", "Start Fairband when you log in to Windows? [Y/n]: "),
        ("linux", "Start Fairband when you log in to this computer? [Y/n]: "),
    ],
)
def test_the_login_question_names_windows_or_this_computer(
    parts: Setup, machine: Machine, platform: str, question: str
) -> None:
    if platform == "wsl":
        machine.wsl()
    elif platform == "windows":
        machine.windows()
    parts.console_answers(KEY, "", "y", "n")
    assert run_setup(parts.build()) == 0
    assert parts.asked == [KEY_QUESTION, PLAN_QUESTION, question, CLAUDE_QUESTION]


def test_an_empty_answer_to_the_start_at_login_is_a_yes(parts: Setup) -> None:
    parts.console_answers(KEY, "", "", "n")
    assert run_setup(parts.build()) == 0
    assert parts.login.calls == ["register"] and parts.started_here == 0


def test_a_no_where_the_start_at_login_was_set_before_says_it_stays(parts: Setup) -> None:
    parts.login.is_registered = True
    parts.console_answers(KEY, "", "no", "n")
    assert run_setup(parts.build()) == 0
    assert parts.login.calls == [] and parts.started_here == 1
    assert (
        "Fairband still starts at login, as set before; `uv run fairband setup --remove` takes "
        "that away." in parts.printed
    )


def test_a_start_at_login_this_system_lacks_is_said_and_setup_goes_on(parts: Setup) -> None:
    parts.login.refuses(
        NotAvailable(
            "This system has no systemd user session, so Fairband cannot start at login here."
        )
    )
    parts.console_answers(KEY, "", "y", "n")
    assert run_setup(parts.build()) == 0
    assert any("no systemd user session" in line for line in parts.printed)
    assert parts.started_here == 1


UNREADABLE = "The value Fairband of your Run key could not be read (PermissionError)."


class Unreadable(Login):
    """A start at login whose ``registered`` cannot be asked, as a Run key that cannot be read."""

    def registered(self) -> bool:
        raise NotAvailable(UNREADABLE)


@pytest.mark.parametrize(
    ("environment", "answers"),
    [(False, (KEY, "", "n", "n")), (True, ("n",))],
    ids=["a-no-to-the-start-at-login", "a-key-from-the-environment"],
)
def test_a_registration_that_cannot_be_asked_is_said_and_taken_as_none(
    parts: Setup, machine: Machine, environment: bool, answers: tuple[str, ...]
) -> None:
    if environment:
        machine.environ["FAIRBAND_FMP_KEY"] = KEY
    parts.login_here = Unreadable(machine)
    parts.console_answers(*answers)
    assert run_setup(parts.build()) == 0
    assert UNREADABLE in parts.printed and "Fairband still starts at login" not in parts.said()
    assert parts.started_here == 1


# ------------------------------------------------------------------------------------- on WSL
# The whole setup on the WSL form of the machine, with the real start at login of WSL: what the
# registration says of the next start of Windows, and what the flow says of the download, read
# together.

# No "Fairband will start at login": after a no to .wslconfig it starts with a WSL terminal.
WSL_REGISTERED = (
    "The systemd user unit fairband.service is written, enabled and started, and starts Fairband's "
    "server with ~/fairband/.venv/bin/python."
)
WSL_LINGER = (
    "Linger is on for your user: systemd starts Fairband when this distribution starts, with no "
    "terminal open."
)
WSL_QUESTION = (
    "WSL stops this distribution, and Fairband in it, soon after its last terminal closes. This "
    "setting in {} keeps it running:\n\n    [general]\n    instanceIdleTimeout=-1\n\nThe change "
    "applies to every WSL distribution, at WSL's next full start. Make this change? [y/N]: "
)
STOPPED_REGISTERING = (
    "Setup stopped. Fairband may already be set to start at login; `uv run fairband setup "
    "--remove` takes that away."
)


class StartedWsl(WslStart):
    """The real start at login of WSL, whose unit's ``enable --now`` starts a server that
    answers."""

    def __init__(self, machine: Machine, ask: Callable[[str], bool]) -> None:
        super().__init__(machine.system(), ask)
        self.machine = machine

    def register(self, settings: Settings) -> list[str]:
        said = super().register(settings)
        self.machine.serving = True
        return said


def on_wsl(parts: Setup, machine: Machine) -> Parts:
    """The parts of ``parts`` with the real start at login of WSL, its questions asked through
    the setup's console."""
    built = parts.build()
    return replace(built, login=StartedWsl(machine, partial(confirm, built.console)))


def test_a_whole_setup_on_wsl_with_a_yes_to_wslconfig_says_its_sentences_in_order(
    parts: Setup, machine: Machine
) -> None:
    machine.wsl(wslconfig="[wsl2]\r\nmemory=8GB\r\n")
    wslconfig = machine.profile / ".wslconfig"
    parts.console_answers(KEY, "", "y", "y", "n")  # the key, the plan, login, .wslconfig, Claude
    parts.plays([full_at(0, 10), ended(("full", "done"))])
    assert run_setup(on_wsl(parts, machine)) == 0
    value = '"C:\\Program Files\\WSL\\wslg.exe" -d Ubuntu --shell-type none -- /bin/true'
    assert parts.printed == [
        *key_lines(machine),
        LOGIN_QUESTION["wsl"],
        # The registration asks its question, then the flow says what it did.
        WSL_QUESTION.format(wslconfig),
        WSL_REGISTERED,
        WSL_LINGER,
        (
            f"{wslconfig} now holds instanceIdleTimeout=-1 under [general], which WSL reads at its "
            "next full start: a restart of Windows, or `wsl --shutdown` in a Windows terminal, "
            "which closes every WSL window."
        ),
        (
            "Windows will start the distribution Ubuntu, and Fairband in it, when you log on, from "
            "WSL's next full start (a restart of Windows): the value Fairband of your Run key runs "
            f"`{value}`."
        ),
        *claude_lines(parts, machine),
        FETCHING,
        HOW_LONG,
        DOWNLOAD["wsl"],
        IF_CLOSED_ON_WSL,
        FETCHING_0_OF_10,
        COMPLETE,
        READY,
    ]
    assert parts.read_at[0] == parts.printed.index(FETCHING)
    assert parts.opened_at == [parts.printed.index(READY)]
    assert machine.run_key.values == {"Fairband": value}


def test_a_whole_setup_on_wsl_with_a_no_to_wslconfig_says_its_sentences_in_order(
    parts: Setup, machine: Machine
) -> None:
    machine.wsl(wslconfig="[wsl2]\r\nmemory=8GB\r\n")
    wslconfig = machine.profile / ".wslconfig"
    parts.console_answers(KEY, "", "y", "n", "n")  # the key, the plan, login, .wslconfig, Claude
    parts.plays([full_at(0, 10), ended(("full", "done"))])
    assert run_setup(on_wsl(parts, machine)) == 0
    assert parts.printed == [
        *key_lines(machine),
        LOGIN_QUESTION["wsl"],
        # The registration asks its question, then the flow says what it did.
        WSL_QUESTION.format(wslconfig),
        WSL_REGISTERED,
        WSL_LINGER,
        f"{wslconfig} is left as it is.",
        (
            "Fairband starts with this distribution, which is when a WSL terminal opens, and stops "
            "when its last terminal closes."
        ),
        (
            "To start it at the Windows logon with no terminal open, run fairband setup again and "
            "answer yes to the .wslconfig question."
        ),
        *claude_lines(parts, machine),
        FETCHING,
        HOW_LONG,
        DOWNLOAD["wsl"],
        IF_CLOSED_ON_WSL,
        FETCHING_0_OF_10,
        COMPLETE,
        READY,
    ]
    assert parts.read_at[0] == parts.printed.index(FETCHING)
    assert parts.opened_at == [parts.printed.index(READY)]
    assert machine.run_key.values == {}


# ------------------------------------------------------------------------ the progress and the page


def test_a_store_that_holds_its_data_is_ready_after_90_seconds_with_no_run(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([NO_RUN] * 60)
    assert run_setup(parts.build()) == 0 and 90 <= parts.slept <= 95
    assert parts.printed[-3:] == [CHECKING, NO_DOWNLOAD, READY] and parts.drawn == []
    assert parts.opened == [ADDRESS] and parts.opened_at == [len(parts.printed) - 1]


def test_a_first_download_that_ended_done_is_ready(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(5, 5), ended(("full", "done"))])
    assert run_setup(parts.build()) == 0
    assert parts.printed[-1] == READY


def test_the_page_opens_only_after_the_download_ended(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(0, 30), full_at(10, 20), full_at(20, 10), ended(("full", "done"))])
    assert run_setup(parts.build()) == 0
    # Three reads held the run and the fourth none; the page opened after the last read, once,
    # before READY.
    assert len(parts.read_at) == 4 and parts.opened == [ADDRESS]
    assert parts.read_at[-1] <= parts.opened_at[0] == parts.printed.index(READY)


def test_claude_code_is_asked_before_the_server_starts_in_this_terminal(parts: Setup) -> None:
    parts.console_answers(KEY, "", "n", "n")
    assert run_setup(parts.build()) == 0
    assert parts.started_here == 1
    assert parts.printed.index(CLAUDE_QUESTION) < parts.started_at[0]
    assert parts.asked[-1] == CLAUDE_QUESTION


@pytest.mark.parametrize("terminal", [True, False], ids=["drawn", "said"])
def test_a_run_that_ended_between_two_reads_ends_with_the_complete_line(
    parts: Setup, terminal: bool
) -> None:
    parts.terminal = terminal
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(1553, 23, stage="value"), ended(("full", "done"))])
    assert run_setup(parts.build()) == 0
    lines = ["valuing 1,553 of 1,576  [###################.]  98%", COMPLETE]
    assert parts.drawn == (lines if terminal else [])
    assert after(parts, DOWNLOAD["linux"], 4) == [IF_CLOSED, *lines, READY]


def test_a_download_that_failed_leaves_its_last_line_and_opens_the_page(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(5, 5), ended(("full", "failed"))])
    assert run_setup(parts.build()) == 1
    assert parts.drawn == [FETCHING_5_OF_10] and COMPLETE not in parts.printed
    assert parts.printed[-2:] == [FETCHING_5_OF_10, did_not_end_done("failed")]
    assert parts.opened == [ADDRESS] and parts.opened_at == [len(parts.printed) - 1]


def test_a_run_already_alive_at_the_first_read_is_not_preceded_by_the_checking_sentence(
    parts: Setup,
) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(0, 10), ended(("full", "done"))])
    assert run_setup(parts.build()) == 0
    assert CHECKING not in parts.printed and parts.printed[parts.read_at[0]] == FETCHING


@pytest.mark.parametrize(
    ("platform", "login"),
    [("linux", "y"), ("wsl", "y"), ("windows", "y"), ("other", "y"), ("linux", "n")],
    ids=["linux", "wsl", "windows", "no-platform-sentence", "the-server-here"],
)
def test_the_first_full_run_seen_says_what_happens_and_how_long_it_takes(
    parts: Setup, machine: Machine, platform: Platform, login: str
) -> None:
    if platform == "wsl":
        machine.wsl()
    elif platform == "windows":
        machine.windows()
    else:
        machine.platform = platform
    parts.console_answers(KEY, "", login, "n")
    # The first read fails and the second holds no run: setup checks whether a download is due.
    parts.plays([None, NO_RUN, full_at(0, 10), full_at(5, 5), ended(("full", "done"))])
    assert run_setup(parts.build()) == 0
    # Where the server runs apart: the platform's sentence, where it has one, then the address.
    becomes = [*([DOWNLOAD[platform]] if platform in DOWNLOAD else []), if_closed(platform)]
    said = [CHECKING, FETCHING, HOW_LONG, *(becomes if login == "y" else [])]
    assert after(parts, CHECKING, len(said)) == [*said[1:], FETCHING_0_OF_10]
    known = (*said, *DOWNLOAD.values(), IF_CLOSED, IF_CLOSED_ON_WSL)
    assert [line for line in parts.printed if line in known] == said


@pytest.mark.parametrize(
    ("status", "ended_so"),
    [("failed", "failed"), ("cancelled", "was cancelled"), ("interrupted", "was interrupted")],
)
def test_a_first_download_that_did_not_end_done_says_so_and_ends_with_1(
    parts: Setup, status: str, ended_so: str
) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(5, 5), ended(("full", status))])
    assert run_setup(parts.build()) == 1
    assert parts.printed[-1] == did_not_end_done(ended_so)
    assert READY not in parts.printed


def test_with_the_server_here_a_download_that_failed_still_waits_for_it(
    parts: Setup, machine: Machine
) -> None:
    parts.console_answers(KEY, "", "n", "n")
    parts.plays([full_at(5, 5), ended(("full", "failed"))])
    parts.child_exits_with(0)
    assert run_setup(parts.build()) == 0
    assert parts.printed[-4:] == [
        did_not_end_done("failed"),
        "Fairband runs in this terminal until Ctrl-C.",
        "Fairband stopped.",
        AGAIN,
    ]
    assert parts.waited == 1


def test_a_server_with_no_fmp_key_ends_setup_with_no_progress_and_no_ready(
    parts: Setup,
) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([{"refresh": None, "fmpKey": False}])
    assert run_setup(parts.build()) == 1
    assert parts.printed[-1] == NO_KEY
    assert READY not in parts.printed and parts.drawn == [] and parts.slept == 0
    assert parts.opened == []


def test_a_server_here_with_no_fmp_key_says_how_to_stop_it_and_is_waited_for(
    parts: Setup,
) -> None:
    parts.console_answers(KEY, "", "n", "n")
    parts.plays([{"refresh": None, "fmpKey": False}])
    assert run_setup(parts.build()) == 1
    assert parts.printed[-1] == f"{NO_KEY} Press Ctrl-C to stop it."
    assert parts.waited == 1 and READY not in parts.printed


def test_a_state_with_no_word_of_the_key_counts_as_a_key_held(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([{"refresh": None}])
    assert run_setup(parts.build()) == 0
    assert parts.printed[-1] == READY


def test_a_first_read_that_fails_leaves_the_key_to_the_next_answer_that_says(
    parts: Setup,
) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([None, {"refresh": None}, {"refresh": None, "fmpKey": False}])
    assert run_setup(parts.build()) == 1
    assert parts.printed[-1] == NO_KEY
    assert READY not in parts.printed and parts.drawn == [] and parts.opened == []


def test_the_newest_full_run_is_read_past_a_run_of_another_kind(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    price = {"refresh": {"kind": "price", "stage": "quotes", "done": 1, "failed": 0}}
    parts.plays([full_at(5, 5), price, ended(("price", "done"), ("full", "interrupted"))])
    assert run_setup(parts.build()) == 1
    assert parts.printed[-1] == did_not_end_done("was interrupted")
    assert parts.drawn == [FETCHING_5_OF_10]


def test_a_run_of_another_kind_is_not_drawn(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    price = {
        "refresh": {"kind": "price", "stage": "quotes", "done": 1, "failed": 0, "remaining": 9}
    }
    parts.plays([price])
    assert run_setup(parts.build()) == 0
    assert parts.drawn == [] and READY in parts.printed


def test_with_no_terminal_the_progress_is_printed_every_30_seconds(parts: Setup) -> None:
    parts.terminal = False
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([*(full_at(n, 100 - n) for n in range(40)), NO_RUN])
    assert run_setup(parts.build()) == 0
    lines = [line for line in parts.printed if line.startswith(("fetching", "download"))]
    assert lines == [
        "fetching 0 of 100  [....................]   0%",
        "fetching 15 of 100  [###.................]  15%",
        "fetching 30 of 100  [######..............]  30%",
        COMPLETE,
    ]


def test_a_full_run_is_followed_to_its_end_past_90_seconds(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([*(full_at(n, 100 - n) for n in range(100)), NO_RUN])
    assert run_setup(parts.build()) == 0
    assert parts.drawn[-2:] == ["fetching 99 of 100  [###################.]  99%", COMPLETE]
    assert parts.slept == 200


def test_faults_between_answers_do_not_add_up_to_a_silent_server(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(1, 9), *[None] * 20, full_at(2, 8), *[None] * 20, NO_RUN])
    assert run_setup(parts.build()) == 0
    assert READY in parts.printed


def test_a_fault_of_the_state_keeps_the_last_line_and_asks_again(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(1, 9), None, None, full_at(2, 8), NO_RUN])
    assert run_setup(parts.build()) == 0
    assert parts.drawn == [
        "fetching 1 of 10  [##..................]  10%",
        "fetching 2 of 10  [####................]  20%",
        COMPLETE,
    ]


def test_a_page_the_browser_did_not_open_prints_the_address(parts: Setup) -> None:
    parts.opens = False
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(0, 10), ended(("full", "done"))])
    assert run_setup(parts.build()) == 0
    assert parts.printed[-3:] == [COMPLETE, OPEN, READY]


def test_a_registered_server_that_never_answers_ends_with_1_and_names_its_log(
    parts: Setup,
) -> None:
    parts.login.starts = False
    parts.console_answers(KEY, "", "y", "n")
    assert run_setup(parts.build()) == 1
    assert parts.slept == 60 and parts.opened == []
    assert parts.printed[-1] == (
        "The server did not answer on port 8470 within 60 seconds; "
        "`journalctl --user -u fairband.service` shows its log."
    )


def test_a_server_here_that_never_answers_names_its_log_and_is_waited_for(
    parts: Setup, machine: Machine
) -> None:
    parts.child_serves = False
    parts.console_answers(KEY, "", "n", "n")
    assert run_setup(parts.build()) == 1
    log = machine.settings().data_dir / "server.log"
    assert parts.printed[-1] == (
        f"The server did not answer on port 8470 within 60 seconds; its log is in {log}. Press "
        "Ctrl-C to stop it."
    )
    assert parts.waited == 1


def test_on_windows_a_registered_server_s_log_is_its_file(parts: Setup, machine: Machine) -> None:
    machine.windows()
    parts.login.starts = False
    parts.console_answers(KEY, "", "y", "n")
    assert run_setup(parts.build()) == 1
    log = machine.settings().data_dir / "server.log"
    assert parts.printed[-1].endswith(f"; its log is in {log}.")


def test_a_server_that_stops_answering_for_a_minute_ends_with_1(parts: Setup) -> None:
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(5, 5), None])
    assert run_setup(parts.build()) == 1
    assert parts.printed[-1] == (
        "The server stopped answering on port 8470 for a minute; "
        "`journalctl --user -u fairband.service` shows its log."
    )


def test_a_server_here_that_stops_answering_says_how_to_stop_it_and_is_waited_for(
    parts: Setup, machine: Machine
) -> None:
    parts.console_answers(KEY, "", "n", "n")
    parts.plays([full_at(5, 5), None])
    assert run_setup(parts.build()) == 1
    log = machine.settings().data_dir / "server.log"
    assert parts.printed[-1] == (
        f"The server stopped answering on port 8470 for a minute; its log is in {log}. Press "
        "Ctrl-C to stop it."
    )
    assert parts.waited == 1


# -------------------------------------------------------------------------------------- Ctrl-C


@pytest.mark.parametrize("platform", ["linux", "wsl", "windows"])
def test_ctrl_c_while_following_leaves_a_registered_server_running(
    parts: Setup, machine: Machine, platform: str
) -> None:
    if platform == "wsl":
        machine.wsl()
    elif platform == "windows":
        machine.windows()
    parts.console_answers(KEY, "", "y", "n")
    parts.plays([full_at(1, 9), KeyboardInterrupt()])
    assert run_setup(parts.build()) == 130
    assert parts.printed[-1] == GOES_ON[platform]


def test_ctrl_c_while_following_stops_the_server_in_this_terminal(parts: Setup) -> None:
    parts.console_answers(KEY, "", "n", "n")
    parts.plays([full_at(0, 10), KeyboardInterrupt()])
    assert run_setup(parts.build()) == 130
    assert parts.drawn == [FETCHING_0_OF_10]
    assert parts.printed[-2:] == [
        "Setup stopped, and so does the server it started in this terminal.",
        AGAIN,
    ]
    assert parts.waited == 1 and parts.opened == []


@pytest.mark.parametrize("stop", [KeyboardInterrupt(), EOFError()], ids=["ctrl-c", "end-of-input"])
def test_ctrl_c_at_the_question_of_claude_code_with_no_server_started_says_setup_stopped(
    parts: Setup, stop: BaseException
) -> None:
    parts.console_answers(KEY, "", "n", stop)
    assert run_setup(parts.build()) == 130
    assert parts.printed[-2:] == [CLAUDE_QUESTION, "Setup stopped."]
    assert parts.started_here == 0 and parts.waited == 0 and parts.read_at == []


@pytest.mark.parametrize("stop", [KeyboardInterrupt(), EOFError()], ids=["ctrl-c", "end-of-input"])
@pytest.mark.parametrize("platform", ["linux", "wsl", "windows"])
@pytest.mark.parametrize("server", ["registered-now", "served-before"])
def test_ctrl_c_at_the_question_of_claude_code_ends_with_130(
    parts: Setup, machine: Machine, platform: str, server: str, stop: BaseException
) -> None:
    if platform == "wsl":
        machine.wsl()
    elif platform == "windows":
        machine.windows()
    if server == "served-before":  # the start at login ran a server before setup began
        machine.serving, parts.login.is_serving, parts.login.is_registered = True, True, True
    parts.console_answers(KEY, "", "y" if server == "registered-now" else "n", stop)
    assert run_setup(parts.build()) == 130
    assert parts.printed[-2:] == [CLAUDE_QUESTION, GOES_ON[platform]]
    # Setup stops before it starts, restarts or reads any server.
    assert parts.login.calls == (["register"] if server == "registered-now" else [])
    assert parts.started_here == 0 and parts.read_at == []


def test_ctrl_c_at_the_key_stops_setup_and_changes_nothing(parts: Setup, machine: Machine) -> None:
    parts.console_answers(KeyboardInterrupt())
    assert run_setup(parts.build()) == 130
    assert parts.printed[-1] == "Setup stopped."
    assert not keys_path(machine.settings()).exists() and parts.login.calls == []


def test_the_end_of_the_input_at_a_question_stops_setup(parts: Setup) -> None:
    parts.console_answers(KEY)
    assert run_setup(parts.build()) == 130
    assert parts.printed[-1] == "Setup stopped."


def test_ctrl_c_at_the_question_of_the_start_at_login_changes_nothing(parts: Setup) -> None:
    parts.console_answers(KEY, "", KeyboardInterrupt())
    assert run_setup(parts.build()) == 130
    assert parts.printed[-1] == "Setup stopped." and parts.login.calls == []


@pytest.mark.parametrize("stop", [KeyboardInterrupt(), EOFError()], ids=["ctrl-c", "end-of-input"])
def test_a_stop_at_the_wslconfig_question_says_how_to_take_the_start_at_login_away(
    parts: Setup, machine: Machine, stop: BaseException
) -> None:
    # By then the unit is registered and started, and linger is on.
    machine.wsl(wslconfig="[wsl2]\r\nmemory=8GB\r\n")
    parts.console_answers(KEY, "", "y", stop)
    assert run_setup(on_wsl(parts, machine)) == 130
    assert parts.printed[-1] == STOPPED_REGISTERING
    assert (machine.home / ".config" / "systemd" / "user" / "fairband.service").is_file()
    assert parts.started_here == 0


def test_a_stop_while_the_start_at_login_registers_says_how_to_take_it_away(
    parts: Setup, machine: Machine
) -> None:
    class Stopped(Login):
        def register(self, settings: Settings) -> list[str]:
            self.calls.append("register")
            self.is_registered = True
            raise KeyboardInterrupt

    parts.login_here = Stopped(machine)
    parts.console_answers(KEY, "", "y")
    assert run_setup(parts.build()) == 130
    assert parts.printed[-1] == STOPPED_REGISTERING


# ---------------------------------------------------------------------- the server in this terminal


def test_the_server_here_is_waited_for_and_its_code_answered(
    parts: Setup, machine: Machine
) -> None:
    parts.console_answers(KEY, "", "n", "n")
    parts.child_exits_with(1)
    assert run_setup(parts.build()) == 1
    log = machine.settings().data_dir / "server.log"
    assert parts.printed[-3:] == [
        "Fairband runs in this terminal until Ctrl-C.",
        f"Fairband's server ended with code 1; its log is in {log}.",
        AGAIN,
    ]


def test_a_server_here_stopped_by_ctrl_c_says_fairband_stopped(parts: Setup) -> None:
    parts.console_answers(KEY, "", "n", "n")
    parts.child_exits_with(130)
    assert run_setup(parts.build()) == 130
    assert parts.printed[-2:] == ["Fairband stopped.", AGAIN]


# ---------------------------------------------------------------------------------- Claude Code


def test_the_two_commands_carry_the_clone_s_path_and_run_on_a_yes(
    parts: Setup, machine: Machine
) -> None:
    machine.found["claude"] = "/usr/bin/claude"
    parts.console_answers(KEY, "", "n", "y")
    parts.child_exits_with(0)
    link = skills_link(machine)
    assert not (machine.home / ".claude").exists()
    run_setup(parts.build())
    assert parts.repo is not None
    assert mcp_add(parts.repo) in machine.ran
    target = parts.repo / "playbook" / "fairband-research"
    assert ["ln", "-s", str(target), str(link)] in machine.ran
    assert link.parent.is_dir()  # made with its parents before the link
    assert not any(words[0] == "mkdir" for words in machine.ran)
    assert "Fairband's tools are registered in Claude Code for your user." in parts.printed
    assert f"The research playbook is linked at {link}." in parts.printed


def test_without_claude_on_the_path_the_two_commands_are_printed(
    parts: Setup, machine: Machine
) -> None:
    del machine.found["claude"]
    parts.console_answers(KEY, "", "y")
    assert run_setup(parts.build()) == 0
    assert parts.repo is not None
    target = parts.repo / "playbook" / "fairband-research"
    intro = (
        "Claude Code was not found on the path. Once it is installed, run these commands to "
        "connect it to Fairband:"
    )
    assert after(parts, "Fairband will start at login.", 5) == [
        intro,
        "    " + shlex.join(mcp_add(parts.repo)),
        MKDIR,
        "    " + shlex.join(["ln", "-s", str(target), str(skills_link(machine))]),
        CHECKING,
    ]
    assert not any(words[0] in ("claude", "ln") for words in machine.ran)


def test_on_a_no_the_two_commands_are_printed_and_nothing_runs(
    parts: Setup, machine: Machine
) -> None:
    parts.console_answers(KEY, "", "y", "n")
    assert run_setup(parts.build()) == 0
    assert after(parts, CLAUDE_QUESTION, 1) == [LATER]
    assert after(parts, LATER, 3)[1] == MKDIR
    assert not any(words[0] in ("claude", "ln") for words in machine.ran)
    assert not skills_link(machine).parent.exists()


def test_with_no_clone_the_readme_s_two_lines_are_printed(parts: Setup, machine: Machine) -> None:
    parts.repo = None
    parts.console_answers(KEY, "", "y")
    assert run_setup(parts.build()) == 0
    assert after(parts, "Fairband will start at login.", 5) == [
        (
            "To connect Claude Code to Fairband, run these commands, with <repo> the absolute "
            "path of your clone of Fairband:"
        ),
        "    claude mcp add --scope user fairband -- uv run --directory <repo> fairband mcp",
        MKDIR,
        "    ln -s <repo>/playbook/fairband-research ~/.claude/skills/fairband-research",
        CHECKING,
    ]
    assert not any(words[0] in ("claude", "ln") for words in machine.ran)


def test_on_windows_with_no_clone_the_lines_of_docs_agents_md_are_printed(
    parts: Setup, machine: Machine
) -> None:
    machine.windows()
    parts.repo = None
    parts.console_answers(KEY, "", "y")
    assert run_setup(parts.build()) == 0
    assert after(parts, "Fairband will start at login.", 4)[2:] == [
        r"    mkdir %USERPROFILE%\.claude\skills",
        (
            r"    mklink /J %USERPROFILE%\.claude\skills\fairband-research "
            r"<repo>\playbook\fairband-research"
        ),
    ]


def test_on_windows_the_link_is_a_junction_and_claude_runs_by_its_path(
    parts: Setup, machine: Machine
) -> None:
    machine.windows()
    machine.found["claude"] = r"C:\Users\Owner\.local\bin\claude.exe"
    machine.found["cmd.exe"] = r"C:\WINDOWS\system32\cmd.exe"
    parts.console_answers(KEY, "", "n", "y")
    assert run_setup(parts.build()) == 0
    assert parts.repo is not None
    target = parts.repo / "playbook" / "fairband-research"
    link = skills_link(machine)
    assert [r"C:\Users\Owner\.local\bin\claude.exe", *mcp_add(parts.repo)[1:]] in machine.ran
    assert ["cmd.exe", "/c", "mklink", "/J", str(link), str(target)] in machine.ran
    assert link.parent.is_dir()


def test_on_windows_the_printed_link_is_the_junction_s_command(
    parts: Setup, machine: Machine
) -> None:
    machine.windows()
    parts.console_answers(KEY, "", "n", "n")
    assert run_setup(parts.build()) == 0
    assert parts.repo is not None
    target = parts.repo / "playbook" / "fairband-research"
    link = skills_link(machine)
    mklink = ["cmd.exe", "/c", "mklink", "/J", str(link), str(target)]
    assert after(parts, LATER, 3) == [
        "    " + subprocess.list2cmdline(mcp_add(parts.repo)),
        "    " + subprocess.list2cmdline(["cmd.exe", "/c", "mkdir", str(link.parent)]),
        "    " + subprocess.list2cmdline(mklink),
    ]


def test_a_registration_and_a_link_already_there_are_said_and_do_not_fail(
    parts: Setup, machine: Machine
) -> None:
    assert parts.repo is not None
    link = skills_link(machine)
    symlink_or_skip(link, parts.repo / "playbook" / "fairband-research")
    machine.answers[("claude", "mcp", "add")] = Ran(
        1, "MCP server fairband already exists in user config\n"
    )
    parts.console_answers(KEY, "", "y", "")
    assert run_setup(parts.build()) == 0
    assert after(parts, CLAUDE_QUESTION, 2) == [
        (
            "Claude Code already has Fairband's tools registered, so that registration is left as "
            "it is."
        ),
        f"The research playbook is already linked at {link}.",
    ]
    assert not any(words[0] == "ln" for words in machine.ran)


def test_a_link_that_leads_elsewhere_is_left_as_it_is(
    parts: Setup, machine: Machine, tmp_path: Path
) -> None:
    other = tmp_path / "other"
    other.mkdir()
    link = skills_link(machine)
    symlink_or_skip(link, other)
    parts.console_answers(KEY, "", "y", "y")
    assert run_setup(parts.build()) == 0
    assert after(parts, CLAUDE_QUESTION, 2)[1] == (
        f"{link} is already there and does not lead to this clone's playbook, so it is left as it "
        "is."
    )
    assert link.resolve() == other.resolve()


def test_a_command_that_fails_names_itself_and_its_code(parts: Setup, machine: Machine) -> None:
    machine.answers[("claude", "mcp", "add")] = Ran(1, "error: something else\n")
    machine.answers[("ln",)] = Ran(1, "ln: failed\n")
    parts.console_answers(KEY, "", "y", "y")
    assert run_setup(parts.build()) == 0
    assert parts.repo is not None
    link_words = ["ln", "-s", str(parts.repo / "playbook" / "fairband-research")]
    link_words.append(str(skills_link(machine)))
    assert after(parts, CLAUDE_QUESTION, 2) == [
        (
            f"The command `{shlex.join(mcp_add(parts.repo))}` ended with code 1, so Fairband's "
            "tools are not registered in Claude Code; run it by hand to see why."
        ),
        (
            f"The command `{shlex.join(link_words)}` ended with code 1, so the research playbook "
            "is not linked; run it by hand to see why."
        ),
    ]
    assert "something else" not in parts.said()


def test_input_that_is_no_terminal_asks_nothing(parts: Setup) -> None:
    parts.interactive = False
    assert run_setup(parts.build()) == 2 and parts.asked == []
    assert parts.printed == ["Run fairband setup in a terminal: it asks for your FMP key."]


# ------------------------------------------------------------------------------------- --remove


def test_remove_asks_nothing_and_touches_no_key(parts: Setup, machine: Machine) -> None:
    write_keys_file(machine.settings(), "old-key", "ultimate")
    assert run_remove(parts.build()) == 0
    assert parts.asked == [] and parts.login.calls == ["remove"]
    assert load_keys(machine.settings(), env={}).fmp == "old-key"
    assert parts.printed == ["Fairband will no longer start at login."]


def test_remove_where_the_platform_has_no_start_at_login_says_so(parts: Setup) -> None:
    parts.login_here = None
    assert run_remove(parts.build()) == 0
    assert parts.printed == [
        "Fairband cannot start at login on this system, so there is nothing to take away."
    ]


def test_remove_that_is_not_available_says_its_sentence_and_ends_with_1(parts: Setup) -> None:
    parts.login.refuses(NotAvailable("The unit could not be deleted."), act="remove")
    assert run_remove(parts.build()) == 1
    assert parts.printed == ["The unit could not be deleted."]


# ------------------------------------------------------------------------------- the pure parts


@pytest.mark.parametrize(
    ("refresh", "line"),
    [
        (
            {"stage": "fetch", "done": 460, "failed": 1, "remaining": 1109},
            "fetching 461 of 1,570  [#####...............]  29%",
        ),
        (
            {"stage": "value", "done": 5, "failed": 0, "remaining": 0},
            "valuing 5 of 5  [####################] 100%",
        ),
        # Never 100 before the end: the bar and the percent are rounded down.
        (
            {"stage": "fetch", "done": 1569, "failed": 0, "remaining": 1},
            "fetching 1,569 of 1,570  [###################.]  99%",
        ),
        # The page's rule: in these two stages the server counts every symbol done, and none is.
        (
            {"stage": "universe", "done": 1570, "failed": 0, "remaining": 0},
            "reading the universe 0 of 1,570  [....................]   0%",
        ),
        (
            {"stage": "deciles", "done": 1570, "failed": 0, "remaining": 0},
            "ranking 0 of 1,570  [....................]   0%",
        ),
        # A stage that counts none: its words alone.
        ({"stage": "universe", "done": 0, "failed": 0, "remaining": 0}, "reading the universe"),
        ({"stage": "starting", "done": 0, "failed": 0, "remaining": 0}, "starting"),
    ],
)
def test_the_progress_line(refresh: dict[str, Any], line: str) -> None:
    assert progress_line(refresh) == line


@pytest.mark.parametrize("stage", list(STAGE_WORDS))
def test_no_progress_line_is_wider_than_79_characters(stage: str) -> None:
    # Wider than the terminal, a line wraps and the next one drawn no longer replaces it.
    line = progress_line({"stage": stage, "done": 999_999, "failed": 0, "remaining": 0})
    assert len(line) <= 79 and line.isascii()


def test_the_stage_words_are_the_page_s() -> None:
    table = re.search(r"var STAGE_WORDS = \{(.*?)\};", CONTROLS.read_text(), re.DOTALL)
    assert table is not None
    assert dict(re.findall(r"(\w+): '([^']*)'", table[1])) == STAGE_WORDS


@pytest.mark.parametrize(
    ("question", "answers", "said"),
    [
        ("Go? [Y/n]: ", [""], True),
        ("Go? [y/N]: ", [""], False),
        ("Go? [y/N]: ", ["Y"], True),
        ("Go? [y/N]: ", [" yes "], True),
        ("Go? [Y/n]: ", ["NO"], False),
        ("Go? [Y/n]: ", ["n"], False),
        ("Go? [y/N]: ", ["sure", "maybe", "YES"], True),
    ],
)
def test_a_yes_or_a_no(question: str, answers: list[str], said: bool) -> None:
    asked: list[str] = []

    def ask(text: str) -> str:
        asked.append(text)
        return answers[len(asked) - 1]

    console = Console(say=lambda line: None, ask=ask, ask_hidden=ask, interactive=True, draw=None)
    assert confirm(console, question) is said
    assert asked == [question] * len(answers)


@pytest.mark.parametrize(
    ("platform", "kind"),
    [("linux", SystemdUnit), ("wsl", WslStart), ("other", type(None))],
)
def test_login_for_each_system(machine: Machine, platform: Platform, kind: type) -> None:
    if platform == "wsl":
        machine.wsl()
    machine.platform = platform
    found = login_for(machine.system(), lambda question: False, lambda: False)
    assert type(found) is kind


@needs_windows
def test_login_for_windows_is_the_run_key(machine: Machine) -> None:
    machine.windows()
    assert type(login_for(machine.system(), lambda question: False, lambda: False)) is WindowsRun
