"""The start at login on Windows (spec 2026-11-27 automatic refresh, 4.7): the launch command, the
Run value and its limit, and the registration's register, restart, serves and remove. Each test
goes through the double ``Machine``, whose Windows paths are text the code reads as Windows paths
on any system, with a Run key in memory and a list of the servers spawned, so no test reads or
writes the real registry or starts a process. The tests of ``WinregRunKey`` and
``spawn_detached`` run on Windows alone: one puts, gets and deletes a value of the real Run key
under a name of its own, and runs where the variable ``CI`` is set, in the CI alone; the others
stand doubles in for ``winreg`` and ``subprocess.Popen``."""

import os
import subprocess
import sys
import uuid
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path, PureWindowsPath
from typing import Self

import pytest
from support.install import Machine, MemoryRunKey
from support.system import needs_windows

from fairband.install.login import NotAvailable
from fairband.install.system import RunKey
from fairband.install.windows import (
    RUN_LIMIT,
    RUN_NAME,
    WindowsRun,
    launch_command,
    run_value,
    windowed_python,
)

TAIL = ["-m", "fairband", "serve"]  # " -m fairband serve": 18 characters on the command line


def run_on(machine: Machine, key: RunKey | None = None) -> WindowsRun:
    return WindowsRun(
        machine.system(),
        machine.run_key if key is None else key,
        machine.spawned.append,
        lambda: machine.serving,
    )


# The launch command and the Run value.


def test_the_launcher_runs_with_no_console_and_writes_a_log(machine: Machine) -> None:
    machine.windows(python=r"C:\Users\First Last\fairband\.venv\Scripts\python.exe")
    words = launch_command(machine.system(), machine.settings())
    assert words[0].endswith(r"Scripts\pythonw.exe") and words[1:4] == ["-m", "fairband", "serve"]
    assert words[4] == "--log-file" and words[5].endswith("server.log")
    value = run_value(words)
    assert value.startswith('"C:\\Users\\First Last\\fairband\\.venv\\Scripts\\pythonw.exe" -m')


def test_the_whole_command_starts_pythonw_with_the_log_in_the_data_folder(
    machine: Machine,
) -> None:
    machine.windows(python=r"C:\py\python.exe")
    machine.environ |= {"FAIRBAND_DATA_DIR": r"D:\fair band"}
    words = launch_command(machine.system(), machine.settings())
    assert words == [r"C:\py\pythonw.exe", *TAIL, "--log-file", r"D:\fair band\server.log"]
    assert run_value(words) == (
        r'C:\py\pythonw.exe -m fairband serve --log-file "D:\fair band\server.log"'
    )


def test_a_relative_data_folder_is_made_absolute_against_setup_s_folder(
    machine: Machine, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A program of the Run key does not start in setup's folder: a relative log would not open.
    monkeypatch.chdir(tmp_path)
    machine.windows()
    machine.environ |= {"FAIRBAND_DATA_DIR": "store"}
    words = launch_command(machine.system(), machine.settings())
    assert words[5] == str(PureWindowsPath(Path.cwd() / "store") / "server.log")


def test_pythonw_is_the_one_beside_the_interpreter(machine: Machine) -> None:
    machine.windows(python=r"C:\Program Files\Python313\python.exe")
    assert windowed_python(machine.system()) == PureWindowsPath(
        r"C:\Program Files\Python313\pythonw.exe"
    )


def test_no_pythonw_is_said_in_a_sentence(machine: Machine) -> None:
    machine.windows(python=r"C:\py\python.exe", pythonw=False)
    with pytest.raises(NotAvailable, match="pythonw.exe"):
        launch_command(machine.system(), machine.settings())


def test_the_sentence_of_no_pythonw_names_the_interpreter(machine: Machine) -> None:
    machine.windows(python=r"C:\py\python.exe", pythonw=False)
    with pytest.raises(NotAvailable) as raised:
        windowed_python(machine.system())
    assert str(raised.value) == (
        r"No pythonw.exe stands beside C:\py\python.exe, so Fairband cannot start without a "
        "console window."
    )


def test_a_command_past_260_characters_is_refused_whole(machine: Machine) -> None:
    with pytest.raises(NotAvailable, match="260"):
        run_value(["C:\\" + "d" * 250 + "\\pythonw.exe", "-m", "fairband", "serve"])


def test_the_refusal_gives_the_count_and_the_limit_and_never_the_command() -> None:
    with pytest.raises(NotAvailable) as raised:
        run_value(["C:\\" + "d" * 250 + "\\pythonw.exe", *TAIL])
    assert str(raised.value) == (
        "The command that starts Fairband is 283 characters long, past the 260 a value of the "
        "Run key holds, so Fairband cannot start at login here."
    )


def test_a_command_of_260_characters_is_taken_and_one_of_261_is_not() -> None:
    program = "C:\\" + "d" * 227 + "\\pythonw.exe"
    assert len(run_value([program, *TAIL])) == RUN_LIMIT == 260
    with pytest.raises(NotAvailable, match="261 characters"):
        run_value(["C:\\" + "d" * 228 + "\\pythonw.exe", *TAIL])


def test_a_word_with_a_space_is_quoted_and_a_quote_escaped_as_windows_reads_them() -> None:
    words = [r"C:\a b\pythonw.exe", "-m", 'say "hi"', 'x"y', ""]
    assert run_value(words) == r'"C:\a b\pythonw.exe" -m "say \"hi\"" x\"y ""'


# register, restart, serves and remove.


def test_register_puts_the_value_and_starts_the_server_once(machine: Machine) -> None:
    machine.windows()
    run = WindowsRun(
        machine.system(), machine.run_key, machine.spawned.append, lambda: machine.serving
    )
    run.register(machine.settings())
    assert machine.run_key.get("Fairband") == run_value(
        launch_command(machine.system(), machine.settings())
    )
    assert len(machine.spawned) == 1
    machine.serving = True
    run.restart()
    assert len(machine.spawned) == 1  # a server answers: none is started


def test_register_starts_the_command_it_put_and_says_so(machine: Machine) -> None:
    machine.windows()
    words = launch_command(machine.system(), machine.settings())
    said = run_on(machine).register(machine.settings())
    assert machine.run_key.values == {RUN_NAME: run_value(words)}
    assert machine.spawned == [words]
    assert said == [
        (
            "Fairband will start when you log on to Windows: the value Fairband of your Run key "
            "starts its server with C:\\Users\\Owner\\fairband\\.venv\\Scripts\\pythonw.exe, which "
            "opens no console window."
        ),
        f"The server writes its log to {words[5]}.",
        "Task Manager's Startup apps can turn this start off.",
    ]


def test_the_sentence_shows_an_interpreter_in_the_home_folder_from_tilde(machine: Machine) -> None:
    # Setup run from a second clone points the start at login to that clone: the sentence says so.
    machine.windows(python=r"C:\Users\Owner\second clone\.venv\Scripts\python.exe")
    system = replace(machine.system(), home=Path(r"C:\Users\Owner"))
    run = WindowsRun(system, machine.run_key, machine.spawned.append, lambda: machine.serving)
    assert run.register(machine.settings())[0] == (
        "Fairband will start when you log on to Windows: the value Fairband of your Run key "
        "starts its server with ~\\second clone\\.venv\\Scripts\\pythonw.exe, which opens no "
        "console window."
    )


VARIABLES = (
    "Windows starts Fairband at logon with your account's own variables: set {} there too "
    "(Settings, 'Edit environment variables for your account'), or the server will open another "
    "store."
)


def test_register_names_no_variable_where_setup_s_environment_names_no_folder(
    machine: Machine,
) -> None:
    machine.windows()
    machine.environ |= {
        "XDG_DATA_HOME": "",
        "FAIRBAND_FMP_KEY": "SECRET",
        "FAIRBAND_FMP_PLAN": "premium",
        "PATH": r"C:\Windows",
    }
    said = run_on(machine).register(machine.settings())
    assert len(said) == 3 and not any("variables" in s for s in said)


@pytest.mark.parametrize(
    ("environ", "names"),
    [
        ({"FAIRBAND_DATA_DIR": r"D:\store one"}, "FAIRBAND_DATA_DIR"),
        (
            {"XDG_CONFIG_HOME": r"D:\config two", "XDG_DATA_HOME": r"D:\data three"},
            "XDG_DATA_HOME and XDG_CONFIG_HOME",
        ),
        (
            {"XDG_CONFIG_HOME": r"D:\c", "XDG_DATA_HOME": r"D:\d", "FAIRBAND_DATA_DIR": r"D:\f"},
            "FAIRBAND_DATA_DIR and XDG_DATA_HOME and XDG_CONFIG_HOME",
        ),
    ],
)
def test_register_names_the_folders_variables_the_account_must_hold_too(
    machine: Machine, environ: dict[str, str], names: str
) -> None:
    # A Run value is one command line with no environment; the server at logon reads the
    # account's own variables. The sentence names the variables, never their values.
    machine.windows()
    machine.environ |= environ
    said = run_on(machine).register(machine.settings())
    assert said[3:] == [VARIABLES.format(names)]
    value = machine.run_key.values[RUN_NAME]
    assert not any(name in value for name in ("FAIRBAND_DATA_DIR", "XDG_DATA_HOME", "XDG_CONFIG"))


def test_register_where_a_server_answers_puts_the_value_and_starts_none(machine: Machine) -> None:
    machine.windows()
    machine.serving = True
    run_on(machine).register(machine.settings())
    assert RUN_NAME in machine.run_key.values and machine.spawned == []


def test_register_again_puts_the_new_value_over_the_old(machine: Machine) -> None:
    machine.windows()
    machine.run_key.put(RUN_NAME, r"C:\old\pythonw.exe -m fairband serve")
    run_on(machine).register(machine.settings())
    words = launch_command(machine.system(), machine.settings())
    assert machine.run_key.values == {RUN_NAME: run_value(words)}


@pytest.mark.parametrize(
    ("python", "pythonw", "said"),
    [
        (r"C:\py\python.exe", False, "pythonw.exe"),
        ("C:\\" + "d" * 250 + "\\python.exe", True, "260"),
    ],
)
def test_a_command_that_cannot_be_made_puts_nothing_and_starts_nothing(
    machine: Machine, python: str, pythonw: bool, said: str
) -> None:
    machine.windows(python=python, pythonw=pythonw)
    machine.run_key.put(RUN_NAME, "the old value")
    with pytest.raises(NotAvailable, match=said):
        run_on(machine).register(machine.settings())
    assert machine.run_key.values == {RUN_NAME: "the old value"} and machine.spawned == []


def test_a_value_that_cannot_be_put_starts_no_server(machine: Machine) -> None:
    class RefusingRunKey(MemoryRunKey):
        def put(self, name: str, command: str) -> None:
            raise NotAvailable("The value Fairband could not be written to your Run key.")

    machine.windows()
    with pytest.raises(NotAvailable, match="could not be written"):
        run_on(machine, RefusingRunKey()).register(machine.settings())
    assert machine.spawned == []


def test_restart_starts_the_launch_command_where_no_server_answers(machine: Machine) -> None:
    machine.windows()
    run = run_on(machine)
    run.restart()
    assert machine.spawned == [launch_command(machine.system(), machine.settings())]
    assert machine.run_key.values == {}
    machine.serving = True
    run.restart()
    assert len(machine.spawned) == 1


def test_a_restart_with_no_pythonw_is_not_available_and_starts_nothing(machine: Machine) -> None:
    machine.windows(pythonw=False)
    with pytest.raises(NotAvailable, match="pythonw.exe"):
        run_on(machine).restart()
    assert machine.spawned == []


@pytest.mark.parametrize("serving", [False, True])
def test_serves_is_false_whatever_answers_on_the_port(machine: Machine, serving: bool) -> None:
    # Windows gives the registration no way to tell whose server answers, nor to stop it.
    machine.windows()
    run = run_on(machine)
    run.register(machine.settings())
    machine.serving = serving
    assert run.serves() is False


def test_registered_is_whether_the_run_key_holds_the_value(machine: Machine) -> None:
    machine.windows()
    run = run_on(machine)
    machine.run_key.put("Other", "other.exe")
    assert not run.registered()
    run.register(machine.settings())
    assert run.registered()
    run.remove()
    assert not run.registered() and machine.run_key.values == {"Other": "other.exe"}


def test_remove_deletes_the_value_and_leaves_the_server(machine: Machine) -> None:
    machine.windows()
    run = WindowsRun(
        machine.system(), machine.run_key, machine.spawned.append, lambda: machine.serving
    )
    run.register(machine.settings())
    said = run.remove()
    assert machine.run_key.get("Fairband") is None and any("still runs" in s for s in said)


def test_remove_says_the_value_is_gone_and_how_to_stop_the_server(machine: Machine) -> None:
    machine.windows()
    run = run_on(machine)
    run.register(machine.settings())
    assert run.remove() == [
        (
            "Fairband will no longer start when you log on to Windows: the value Fairband of "
            "your Run key is deleted."
        ),
        (
            "A Fairband server that still runs is left running: to stop it, end the process "
            "pythonw.exe in Task Manager."
        ),
    ]
    assert len(machine.spawned) == 1


def test_remove_with_no_value_says_so_and_does_nothing_else(machine: Machine) -> None:
    machine.windows()
    machine.run_key.put("Other", "other.exe")
    assert run_on(machine).remove() == ["Fairband was not set to start at login."]
    assert machine.run_key.values == {"Other": "other.exe"} and machine.spawned == []


def test_the_key_is_in_no_value_no_sentence_and_no_command(machine: Machine) -> None:
    machine.windows()
    machine.environ |= {"FAIRBAND_FMP_KEY": "SECRET"}
    run = run_on(machine)
    said = run.register(machine.settings()) + run.remove()
    machine.run_key.put("After", "kept")
    run.register(machine.settings())
    everything = repr(machine.run_key.values) + repr(machine.spawned) + "\n".join(said)
    assert "SECRET" not in everything


# The real Run key and the real start, on Windows alone.


# It writes the real Run key of the machine that runs it, so it runs in the CI alone.
@pytest.mark.skipif(
    sys.platform != "win32" or not os.environ.get("CI"),
    reason="it writes the real Run key: it runs on Windows where CI is set, in the CI alone",
)
def test_the_real_run_key_puts_gets_and_deletes_a_value_of_its_own() -> None:
    from fairband.install.windows import WinregRunKey

    key = WinregRunKey()
    name = f"FairbandTest{uuid.uuid4().hex}"  # never Fairband, the user's own value
    command = r'"C:\no such folder\pythonw.exe" -m fairband serve'
    try:
        assert key.get(name) is None
        key.put(name, command)
        assert key.get(name) == command
        assert key.delete(name) is True
        assert key.get(name) is None and key.delete(name) is False
    finally:
        key.delete(name)


@needs_windows
def test_a_fault_of_the_registry_is_not_available_and_names_its_class(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import winreg

    from fairband.install.windows import WinregRunKey

    def refuse(*_: object) -> None:
        raise PermissionError(13, "denied")

    # Both openers refuse, so no act of the test reaches the real Run key.
    monkeypatch.setattr(winreg, "OpenKey", refuse)
    monkeypatch.setattr(winreg, "CreateKeyEx", refuse)
    key = WinregRunKey()
    acts: list[Callable[[], object]] = [
        lambda: key.get("FairbandTest"),
        lambda: key.put("FairbandTest", "x"),
        lambda: key.delete("FairbandTest"),
    ]
    for act in acts:
        with pytest.raises(NotAvailable, match=r"\(PermissionError\)") as raised:
            act()
        assert "denied" not in str(raised.value)


@needs_windows
def test_a_profile_with_no_run_key_reads_none_and_makes_the_key_to_put(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import winreg

    from fairband.install.windows import WinregRunKey

    made: list[tuple[object, ...]] = []
    written: list[tuple[object, ...]] = []

    class MadeKey:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *_: object) -> None:
            return None

    def no_key(*_: object) -> None:
        raise FileNotFoundError(2, "no key")

    def create(*args: object) -> MadeKey:
        made.append(args)
        return MadeKey()

    def set_value(*args: object) -> None:
        written.append(args[1:])

    # Every function of winreg an act reaches is a double: nothing reaches the real Run key.
    monkeypatch.setattr(winreg, "OpenKey", no_key)
    monkeypatch.setattr(winreg, "CreateKeyEx", create)
    monkeypatch.setattr(winreg, "SetValueEx", set_value)
    key = WinregRunKey()
    assert key.get("FairbandTest") is None and key.delete("FairbandTest") is False
    key.put("FairbandTest", "x")
    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    assert made == [(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE)]
    assert written == [("FairbandTest", 0, winreg.REG_SZ, "x")]


def detached(flags: int) -> dict[str, object]:
    """The options of a start apart from setup, with ``flags`` as its creation flags."""
    return {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "creationflags": flags,
        "close_fds": True,
    }


@needs_windows
def test_spawn_detached_starts_the_words_apart_out_of_any_job_with_no_streams(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A job of uv, of its launcher or of an SSH session may end the server with its parent.
    from fairband.install.windows import spawn_detached

    started: list[tuple[object, dict[str, object]]] = []

    def popen(args: object, **options: object) -> None:
        started.append((args, options))

    monkeypatch.setattr(subprocess, "Popen", popen)
    spawn_detached((r"C:\py\pythonw.exe", *TAIL))
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    flags |= subprocess.CREATE_BREAKAWAY_FROM_JOB
    assert started == [([r"C:\py\pythonw.exe", *TAIL], detached(flags))]


@needs_windows
def test_a_job_that_refuses_the_breakaway_is_started_in_once_more_without_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A job that does not allow a child to break away refuses the start with access denied.
    from fairband.install.windows import spawn_detached

    started: list[tuple[object, dict[str, object]]] = []

    def popen(args: object, **options: object) -> None:
        started.append((args, options))
        if len(started) == 1:
            raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(subprocess, "Popen", popen)
    spawn_detached((r"C:\py\pythonw.exe", *TAIL))
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    words = [r"C:\py\pythonw.exe", *TAIL]
    assert started == [
        (words, detached(flags | subprocess.CREATE_BREAKAWAY_FROM_JOB)),
        (words, detached(flags)),
    ]


@needs_windows
def test_a_start_refused_twice_is_not_available_and_names_its_class(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from fairband.install.windows import spawn_detached

    tries: list[object] = []

    def popen(args: object, **options: object) -> None:
        tries.append(options["creationflags"])
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(subprocess, "Popen", popen)
    with pytest.raises(NotAvailable) as raised:
        spawn_detached([r"C:\py\pythonw.exe", *TAIL])
    assert str(raised.value) == "Fairband's server could not be started (PermissionError)."
    assert len(tries) == 2


@needs_windows
def test_a_start_that_fails_is_not_available_and_names_its_class(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from fairband.install.windows import spawn_detached

    tries: list[object] = []

    def popen(args: object, **options: object) -> None:
        tries.append(args)
        raise FileNotFoundError(2, "gone", r"C:\py\pythonw.exe")

    monkeypatch.setattr(subprocess, "Popen", popen)
    with pytest.raises(NotAvailable) as raised:
        spawn_detached([r"C:\py\pythonw.exe", *TAIL])
    assert str(raised.value) == "Fairband's server could not be started (FileNotFoundError)."
    assert len(tries) == 1  # a fault other than a permission's is not tried again
