"""The real pieces of setup's parts (spec 2026-11-27 automatic refresh, 4.7), each on a double:
the terminal on text streams, the key's check on httpx's mock transport, the refresh state's read
on a mock client, the server's start on a fake ``Popen`` and the browser on a recorder. No test
reads the terminal, calls ``getpass``, opens a browser, starts a process, opens a socket or calls
FMP."""

import io
import logging
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, ClassVar

import httpx
import pytest
from support.install import Machine

from fairband.install import real
from fairband.install.system import Ran

KEY = "sk-live-0123456789abcdef"
VENDOR_LOGGERS = ("fairband.vendors", "httpx", "httpcore")


class Screen(io.StringIO):
    """A text stream that says whether it is a terminal."""

    def __init__(self, terminal: bool, encoding: str = "utf-8") -> None:
        super().__init__()
        self._terminal = terminal
        self._encoding = encoding

    def isatty(self) -> bool:
        return self._terminal

    @property
    def encoding(self) -> str:
        return self._encoding


# ------------------------------------------------------------------------------------ the terminal


def test_a_terminal_draws_in_place_and_ends_the_line_before_it_says_or_asks() -> None:
    out = Screen(terminal=True)
    asked: list[str] = []

    def read_line(question: str) -> str:
        asked.append(question)
        return "y"

    console = real.terminal_console(Screen(terminal=True), out, read_line, read_line)
    assert console.interactive is True and console.draw is not None
    console.draw("fetching 9 of 10")
    console.draw("valuing 1")
    console.say("Fairband is ready")
    assert out.getvalue() == "\rfetching 9 of 10\rvaluing 1       \nFairband is ready\n"
    console.draw("x")
    assert console.ask("Go? ") == "y" and asked == ["Go? "]
    assert out.getvalue().endswith("\rx\n")
    assert console.ask_hidden("Key: ") == "y" and asked == ["Go? ", "Key: "]


def test_output_that_is_no_terminal_draws_nothing_and_input_that_is_none_is_not_interactive() -> (
    None
):
    console = real.terminal_console(Screen(terminal=False), Screen(terminal=False))
    assert console.interactive is False and console.draw is None
    assert real.terminal_console(None, Screen(terminal=True)).interactive is False


def test_a_character_the_output_cannot_write_is_escaped() -> None:
    out = Screen(terminal=False, encoding="ascii")
    console = real.terminal_console(Screen(terminal=True), out)
    console.say("Café")
    assert out.getvalue() == "Caf\\xe9\n"


# -------------------------------------------------------------------------------- the key's check


def check(handler: Callable[[httpx.Request], httpx.Response]) -> tuple[str, list[httpx.Request]]:
    """``check_key`` of ``KEY`` on Premium, with ``handler`` as FMP; its answer and the
    requests."""
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    return real.check_key(KEY, "premium", transport=httpx.MockTransport(answer)), seen


def test_a_key_fmp_answers_for_is_answered() -> None:
    answer, seen = check(lambda request: httpx.Response(200, json=[{"symbol": "AAPL"}]))
    assert answer == "answered"
    assert len(seen) == 1 and seen[0].url.path.endswith("/profile")
    assert seen[0].url.params["symbol"] == "AAPL" and seen[0].url.params["apikey"] == KEY


@pytest.mark.parametrize("status", [401, 403])
def test_a_key_fmp_refuses_is_refused(status: int) -> None:
    body = {"Error Message": "Invalid API KEY."}
    assert check(lambda request: httpx.Response(status, json=body))[0] == "refused"


def test_any_other_fault_is_unreached_after_one_try() -> None:
    answer, seen = check(lambda request: httpx.Response(503))
    assert answer == "unreached" and len(seen) == 1


def test_no_connection_is_unreached() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    assert check(refuse)[0] == "unreached"


def test_the_check_writes_no_log_line_and_puts_the_levels_back(
    caplog: pytest.LogCaptureFixture,
) -> None:
    before = [logging.getLogger(name).level for name in VENDOR_LOGGERS]
    caplog.set_level(logging.DEBUG)
    check(lambda request: httpx.Response(401, json={"Error Message": KEY}))
    check(lambda request: httpx.Response(200, json=[]))
    assert [record for record in caplog.records if record.name.startswith(VENDOR_LOGGERS)] == []
    assert KEY not in caplog.text
    assert [logging.getLogger(name).level for name in VENDOR_LOGGERS] == before


# ------------------------------------------------------------------------------- the refresh state


def client_of(
    handler: Callable[[httpx.Request], httpx.Response], seen: list[int]
) -> Callable[[int], httpx.Client]:
    """A stand-in for the loopback client of a port, its transport ``handler``."""

    def loopback(port: int) -> httpx.Client:
        seen.append(port)
        return httpx.Client(
            base_url=f"http://127.0.0.1:{port}", transport=httpx.MockTransport(handler)
        )

    return loopback


def test_the_refresh_state_is_the_server_s_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    answer = {"refresh": None, "fmpKey": True}
    ports: list[int] = []
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        return httpx.Response(200, json=answer)

    monkeypatch.setattr(real, "_loopback", client_of(handler, ports))
    assert real.refresh_state(8470) == answer
    assert ports == [8470] and paths == ["/api/refresh/current"]


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500, json={"detail": "x"}),
        httpx.Response(200, text="<html>"),
        httpx.Response(200, json=["a"]),
    ],
)
def test_a_state_that_is_no_answer_is_none(
    monkeypatch: pytest.MonkeyPatch, response: httpx.Response
) -> None:
    monkeypatch.setattr(real, "_loopback", client_of(lambda request: response, []))
    assert real.refresh_state(8470) is None


def test_a_server_that_does_not_answer_is_none(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    monkeypatch.setattr(real, "_loopback", client_of(refuse, []))
    assert real.refresh_state(8470) is None


# --------------------------------------------------------------------------- the server started here


class Child:
    """A fake ``Popen``: it keeps its words and options, and its ``wait`` plays ``waits``, an
    exception raised and a number answered."""

    made: ClassVar[list["Child"]] = []
    waits: ClassVar[list[int | BaseException]] = []

    def __init__(self, words: Sequence[str], **options: Any) -> None:
        self.words = list(words)
        self.options = options
        self.waited = 0
        Child.made.append(self)

    def wait(self) -> int:
        self.waited += 1
        step = Child.waits.pop(0)
        if isinstance(step, BaseException):
            raise step
        return step


@pytest.fixture
def child(monkeypatch: pytest.MonkeyPatch) -> type[Child]:
    Child.made, Child.waits = [], []
    monkeypatch.setattr(real.subprocess, "Popen", Child)
    return Child


def test_the_server_starts_as_this_terminal_s_child_and_writes_its_log(
    child: type[Child], tmp_path: Path
) -> None:
    python, log = tmp_path / "python", tmp_path / "data" / "server.log"
    child.waits = [0]
    wait = real.start_server(python, log)
    [made] = child.made
    assert made.words == [str(python), "-m", "fairband", "serve", "--log-file", str(log)]
    assert made.options == {"stdin": subprocess.DEVNULL}
    assert made.waited == 0 and wait() == 0 and made.waited == 1


def test_ctrl_c_in_the_wait_waits_for_the_child_and_answers_130(
    child: type[Child], tmp_path: Path
) -> None:
    child.waits = [KeyboardInterrupt(), KeyboardInterrupt(), 0]
    wait = real.start_server(tmp_path / "python", tmp_path / "server.log")
    assert wait() == 130 and child.made[0].waited == 3


def test_a_child_that_ends_by_itself_answers_its_code(child: type[Child], tmp_path: Path) -> None:
    child.waits = [1]
    assert real.start_server(tmp_path / "python", tmp_path / "server.log")() == 1


# ------------------------------------------------------------------------------------- the browser


@pytest.fixture
def browser(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The addresses ``webbrowser.open`` was asked, which opens them all."""
    asked: list[str] = []

    def open_(address: str) -> bool:
        asked.append(address)
        return True

    monkeypatch.setattr(real.webbrowser, "open", open_)
    return asked


def test_on_wsl_explorer_opens_the_page_whatever_its_code(
    machine: Machine, browser: list[str]
) -> None:
    machine.wsl()
    machine.found["explorer.exe"] = "/mnt/c/WINDOWS/explorer.exe"
    machine.answers[("explorer.exe",)] = Ran(1, "")
    assert real.open_page(machine.system(), "http://127.0.0.1:8470") is True
    assert machine.ran[-1] == ["explorer.exe", "http://127.0.0.1:8470"] and browser == []


@pytest.mark.parametrize("code", [126, 127])
def test_on_wsl_an_explorer_not_found_or_not_started_opens_nothing(
    machine: Machine, browser: list[str], code: int
) -> None:
    machine.wsl()
    machine.answers[("explorer.exe",)] = Ran(code, "")
    assert real.open_page(machine.system(), "http://127.0.0.1:8470") is False


def test_on_linux_with_no_display_no_browser_is_asked(machine: Machine, browser: list[str]) -> None:
    assert real.open_page(machine.system(), "http://127.0.0.1:8470") is False
    assert browser == []


@pytest.mark.parametrize("variable", ["DISPLAY", "WAYLAND_DISPLAY"])
def test_on_linux_with_a_display_the_browser_opens_the_page(
    machine: Machine, browser: list[str], variable: str
) -> None:
    machine.environ[variable] = ":0"
    assert real.open_page(machine.system(), "http://127.0.0.1:8470") is True
    assert browser == ["http://127.0.0.1:8470"]


def test_on_windows_the_browser_opens_the_page(machine: Machine, browser: list[str]) -> None:
    machine.windows()
    assert real.open_page(machine.system(), "http://127.0.0.1:8470") is True
    assert browser == ["http://127.0.0.1:8470"]


def test_a_browser_that_fails_is_false(machine: Machine, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(address: str) -> bool:
        raise OSError("no browser")

    machine.windows()
    monkeypatch.setattr(real.webbrowser, "open", fail)
    assert real.open_page(machine.system(), "http://127.0.0.1:8470") is False
