"""The ``setup`` command (spec 2026-11-27 automatic refresh, 4.7): ``fairband setup`` and
``fairband setup --remove`` build the real parts of this machine and hand them to the flow. The
flow is replaced here, so nothing is asked, started, opened or called: the test reads the parts
it was given, field by field, and calls none of them."""

import io
import logging
import os
import platform
import shutil
import sys
import time
from collections.abc import Iterator
from functools import partial
from pathlib import Path

import pytest

import fairband.__main__ as cli
from fairband.config import load_settings
from fairband.install import real
from fairband.install.flow import Parts, confirm, server_log
from fairband.install.system import _run, detect
from fairband.install.systemd import SystemdUnit
from fairband.install.windows import WindowsRun
from fairband.install.wsl import WslStart

QUIET = ("httpx", "httpcore")
LOGIN = {"linux": SystemdUnit, "wsl": WslStart, "windows": WindowsRun, "other": type(None)}


@pytest.fixture
def given(monkeypatch: pytest.MonkeyPatch) -> Iterator[dict[str, Parts]]:
    """The parts each of ``run_setup`` and ``run_remove``, both replaced, was given; standard
    input and output are no terminal; httpx's and httpcore's levels are put back after."""
    levels = {name: logging.getLogger(name).level for name in QUIET}
    seen: dict[str, Parts] = {}

    def setup(parts: Parts) -> int:
        seen["setup"] = parts
        return 7

    def remove(parts: Parts) -> int:
        seen["remove"] = parts
        return 5

    monkeypatch.setattr(cli, "run_setup", setup)
    monkeypatch.setattr(cli, "run_remove", remove)
    monkeypatch.setattr(sys, "stdin", io.StringIO())
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    yield seen
    for name, level in levels.items():
        logging.getLogger(name).setLevel(level)


def test_setup_hands_the_flow_this_machine_s_parts(given: dict[str, Parts]) -> None:
    assert cli.main(["setup"]) == 7
    assert list(given) == ["setup"]
    parts = given["setup"]
    system = parts.system
    assert system.platform == detect(sys.platform, os.environ, platform.release())
    assert system.environ is os.environ and system.home == Path.home()
    assert system.python == Path(sys.executable)
    assert system.run is _run and system.which is shutil.which
    assert parts.settings == load_settings(env=os.environ, home=Path.home())
    assert parts.console.interactive is False and parts.console.draw is None
    assert type(parts.login) is LOGIN[system.platform]
    assert parts.check_key is real.check_key
    assert isinstance(parts.serving, partial)
    assert parts.serving.func is cli.port_taken and parts.serving.args == ("127.0.0.1", 8470)
    assert isinstance(parts.current, partial)
    assert parts.current.func is real.refresh_state and parts.current.args == (8470,)
    assert isinstance(parts.start_here, partial)
    assert parts.start_here.func is real.start_server
    assert parts.start_here.args == (system.python, server_log(parts.settings))
    assert isinstance(parts.open_page, partial)
    assert parts.open_page.func is real.open_page and parts.open_page.args == (system,)
    assert parts.sleep is time.sleep
    assert parts.repo == Path(cli.__file__).resolve().parents[2]
    assert (parts.repo / "playbook" / "fairband-research").is_dir()


def test_setup_quiets_httpx_so_no_request_writes_its_line(given: dict[str, Parts]) -> None:
    for name in QUIET:
        logging.getLogger(name).setLevel(logging.NOTSET)
    cli.main(["setup"])
    assert [logging.getLogger(name).level for name in QUIET] == [logging.WARNING] * 2


def test_the_start_at_login_asks_its_questions_through_the_console(
    given: dict[str, Parts], monkeypatch: pytest.MonkeyPatch
) -> None:
    built: list[object] = []

    def login_for(system: object, asks: object, serving: object) -> None:
        built.append((asks, serving))

    monkeypatch.setattr(cli, "login_for", login_for)
    cli.main(["setup"])
    parts = given["setup"]
    [(asks, serving)] = built
    assert isinstance(asks, partial) and asks.func is confirm and asks.args == (parts.console,)
    assert serving is parts.serving


def test_setup_remove_hands_the_flow_the_same_parts(given: dict[str, Parts]) -> None:
    assert cli.main(["setup", "--remove"]) == 5
    assert list(given) == ["remove"]
    parts = given["remove"]
    assert parts.system.platform == detect(sys.platform, os.environ, platform.release())
    assert type(parts.login) is LOGIN[parts.system.platform]
