"""The real pieces of ``fairband setup``'s ``Parts`` (spec 2026-11-27 automatic refresh, 4.7),
which ``fairband.__main__`` puts together. The flow imports none of them, so its tests run on
doubles.

- ``terminal_console``: the terminal. A question is read with ``input``, a hidden one with
  ``getpass.getpass``. A line drawn in place is written after a carriage return, padded with
  spaces over the line drawn before it, and the next line said or asked ends it first. A character
  the output's encoding cannot write is written as its escape, so no sentence fails to print.
- ``check_key``: asks FMP for one company's profile with the key typed, on one try, with the
  vendor client's loggers quieted for the call, so no line of it shows while setup runs. A 401 or
  a 403 is a refusal; any other fault is FMP not reached, and the key is then taken.
- ``refresh_state``: ``GET /api/refresh/current`` over loopback, with the client the launcher
  reads the server with; any fault, and any answer but a JSON object with a 200, is ``None``.
- ``start_server``: the server as this terminal's child, ``-m fairband serve --log-file``, its
  input closed. Ctrl-C in the terminal reaches it too; the wait for it waits until it has ended
  and then answers 130.
- ``open_page``: on WSL ``explorer.exe``, which answers a code other than 0 even where the browser
  opened, so one that was found and ran opened it. Elsewhere ``webbrowser``, but not on a Linux
  with no display, where it could start a browser of text in this terminal. Any fault is false.
"""

import getpass
import logging
import subprocess
import webbrowser
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any, TextIO

import httpx

from fairband.config import Keys
from fairband.install.flow import Console, KeyCheck
from fairband.install.system import System
from fairband.launch.run import _loopback
from fairband.plans import ULTIMATE, plan_named
from fairband.policy import load_policy
from fairband.refresh.clients import build_fmp
from fairband.vendors.fmp import Fmp
from fairband.vendors.http import VendorError

_PROBE = "AAPL"  # the company whose profile the key's check asks
_REFUSALS = (401, 403)
_VENDOR_LOGGERS = ("fairband.vendors", "httpx", "httpcore")
_QUIET = logging.CRITICAL + 1
_STATE = "/api/refresh/current"
_NOT_RUN = (126, 127)  # System.run: a program that could not start, and one not found
_DISPLAYS = ("DISPLAY", "WAYLAND_DISPLAY")


class _Terminal:
    """The output ``out`` with the line drawn in place on it, and the readers of a line."""

    def __init__(
        self,
        out: TextIO,
        read_line: Callable[[str], str],
        read_hidden: Callable[[str], str],
    ) -> None:
        self._out = out
        self._read_line = read_line
        self._read_hidden = read_hidden
        self._drawn = 0  # the length of the line drawn in place, 0 where none is

    def say(self, line: str) -> None:
        self._end_drawn()
        self._write(f"{line}\n")

    def ask(self, question: str) -> str:
        self._end_drawn()
        return self._read_line(self._printable(question))

    def ask_hidden(self, question: str) -> str:
        self._end_drawn()
        return self._read_hidden(self._printable(question))

    def draw(self, line: str) -> None:
        self._write("\r" + line.ljust(self._drawn))
        self._drawn = len(line)

    def _end_drawn(self) -> None:
        if self._drawn:
            self._write("\n")
            self._drawn = 0

    def _write(self, text: str) -> None:
        self._out.write(self._printable(text))
        self._out.flush()

    def _printable(self, text: str) -> str:
        encoding = getattr(self._out, "encoding", None) or "utf-8"
        return text.encode(encoding, "backslashreplace").decode(encoding)


def terminal_console(
    stdin: TextIO | None,
    stdout: TextIO,
    read_line: Callable[[str], str] = input,
    read_hidden: Callable[[str], str] = getpass.getpass,
) -> Console:
    """The console on ``stdout``, interactive where ``stdin`` is a terminal, drawing in place
    where ``stdout`` is one."""
    terminal = _Terminal(stdout, read_line, read_hidden)
    return Console(
        say=terminal.say,
        ask=terminal.ask,
        ask_hidden=terminal.ask_hidden,
        interactive=_is_terminal(stdin),
        draw=terminal.draw if _is_terminal(stdout) else None,
    )


def check_key(key: str, plan: str, transport: httpx.BaseTransport | None = None) -> KeyCheck:
    """What FMP says of ``key`` on ``plan``, as the module's text says; ``transport`` stands for
    FMP in a test."""
    base = load_policy()
    once = replace(base, refresh=replace(base.refresh, attempts=1))
    keys = Keys(fmp=key, plan=plan_named(plan) or ULTIMATE)
    fmp: Fmp | None = None
    with _quiet():
        try:
            fmp = build_fmp(keys, once, transport=transport)
            fmp.profile(_PROBE)
        except VendorError as fault:
            return "refused" if fault.status in _REFUSALS else "unreached"
        except Exception:  # noqa: BLE001 - any other fault: the key is not checked
            return "unreached"
        finally:
            if fmp is not None:
                fmp.close()
    return "answered"


def refresh_state(port: int) -> Mapping[str, Any] | None:
    """The answer of ``GET /api/refresh/current`` of the server on ``port``; ``None`` on a fault."""
    try:
        with _loopback(port) as client:
            response = client.get(_STATE)
            answer = response.json() if response.status_code == 200 else None
    except (httpx.HTTPError, ValueError):
        return None
    return answer if isinstance(answer, dict) else None


def start_server(python: Path, log: Path) -> Callable[[], int]:
    """Start the server with ``python`` as this terminal's child, its output to ``log``, and
    answer the wait for it: the server's code, or 130 where Ctrl-C reached the wait."""
    child = subprocess.Popen(
        [str(python), "-m", "fairband", "serve", "--log-file", str(log)],
        stdin=subprocess.DEVNULL,
    )

    def wait() -> int:
        stopped = False
        while True:
            try:
                code = child.wait()
            except KeyboardInterrupt:  # the child got it too: wait for its end
                stopped = True
                continue
            return 130 if stopped else code

    return wait


def open_page(system: System, address: str) -> bool:
    """Open ``address`` in the browser, as the module's text says: whether it was opened."""
    if system.platform == "wsl":
        return system.run(["explorer.exe", address], None).code not in _NOT_RUN
    if system.platform == "linux" and not any(system.environ.get(name) for name in _DISPLAYS):
        return False
    try:
        return webbrowser.open(address)
    except Exception:  # noqa: BLE001 - no browser, or one that failed
        return False


@contextmanager
def _quiet() -> Iterator[None]:
    """While the block runs, the vendor client's loggers write nothing; their levels are put
    back after."""
    loggers = [logging.getLogger(name) for name in _VENDOR_LOGGERS]
    levels = [logger.level for logger in loggers]
    for logger in loggers:
        logger.setLevel(_QUIET)
    try:
        yield
    finally:
        for logger, level in zip(loggers, levels, strict=True):
            logger.setLevel(level)


def _is_terminal(stream: TextIO | None) -> bool:
    try:
        return stream is not None and stream.isatty()
    except (OSError, ValueError):  # a stream closed or detached
        return False
