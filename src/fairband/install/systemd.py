"""The start at login on Linux (spec 2026-11-27 automatic refresh, 4.7): a systemd user unit,
``fairband.service`` in systemd's ``user`` folder of the config folder, enabled under
``default.target`` so that it starts with the user's session.

A user service reads no login shell's profile, its ``PATH`` may lack the folder of ``uv``'s
programs, and it runs in the home folder. So the unit names the interpreter that runs setup by its
absolute path and starts the server as ``-m fairband serve``, and it carries the variables of
setup's environment from which the server finds its folders, and no other: never a key.
``FAIRBAND_DATA_DIR``, where it is set and not empty, is carried as the data folder of the
settings made absolute against the folder setup runs in, so a relative name opens the same store.
``XDG_DATA_HOME`` and ``XDG_CONFIG_HOME`` are carried as they are given where they are absolute
paths and left out where they are not, as ``load_settings`` ignores a relative one. A unit holds
the paths of Linux, so a path is written and judged absolute as Linux does. On WSL alone the unit
also carries ``PATH`` and ``WSL_DISTRO_NAME`` as setup's environment holds them, where they are
not empty: the user manager's ``PATH`` holds no Windows folder and its environment no
``WSL_DISTRO_NAME``, and without them the server finds no ``wt.exe`` and cannot open the research
window. ``WSL_INTEROP`` is not carried: it names one session's socket. The interpreter the unit
starts is named in ``register``'s sentence, since setup run from a second clone points the start
at login to that clone.

Each value is written in double quotes, as systemd reads it: a double quote and a backslash take a
backslash before them and a percent sign is doubled. systemd drops without a word a line that
holds a control character, a line end or a tab among them, so a path or a value that holds one is
refused with ``NotAvailable``; but a ``PATH`` that holds one is left out, and ``register`` says
so, since the server runs without it. systemd substitutes variables in a command's arguments and
not in its program, where ``$$`` would stay two dollars and the service would not start, so a
dollar sign in the interpreter's path is refused too; in an ``Environment=`` line a dollar sign has
no meaning and stays as it is.

A server that fails is started again 5 seconds later, but not one that ends with code 3, as
``serve`` does where its port is taken: no restart mends that. A server that fails at every start,
as from a deleted clone or a keys file it cannot read, is started five times within 60 seconds at
most (``StartLimitIntervalSec``, ``StartLimitBurst``); with no such limit reached at a restart
every 5 seconds, systemd would start it without end. The unit then stays failed, and
``systemctl --user status`` shows why.

Every act goes through ``System.run``, as ``systemctl --user``. ``is-system-running`` prints
``running`` where the user's session is well and ``degraded`` where one of its units failed, both
a session to start in, and exits with a code other than 0 for ``degraded``: the printed word is
read, not the code. A command of ``register``, ``restart`` or ``remove`` that ends with a code
other than 0 raises ``NotAvailable`` with one sentence that names the command and its code, never
its output, which can hold a path of the user's home; what was written before it stays. A unit
file or its folder that cannot be written, and a unit file that cannot be deleted, raise
``NotAvailable`` with one sentence that names the file, from ``~`` where it lies in the home, and
the fault's class, never the fault's own words.
"""

import re
from pathlib import Path, PurePosixPath

from fairband.config import Settings
from fairband.install.login import NotAvailable, StartAtLogin
from fairband.install.system import Ran, System

UNIT = "fairband.service"

_XDG_VARIABLES = ("XDG_DATA_HOME", "XDG_CONFIG_HOME")
# On WSL alone: the folders where the server finds wt.exe, and the distribution it names.
_PATH = "PATH"
_DISTRIBUTION = "WSL_DISTRO_NAME"
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_NO_SESSION = "This system has no systemd user session, so Fairband cannot start at login here."
_SESSION_WORDS = {"running", "degraded"}
_NOT_SET = "Fairband was not set to start at login."
_PATH_LEFT_OUT = (
    "Your PATH holds a control character, which a systemd unit cannot carry, so the unit leaves it "
    "out: the server it starts may not find wt.exe, which opens the research window."
)
_REMOVED = (
    f"Fairband will no longer start at login: the systemd user unit {UNIT} is stopped, disabled "
    "and deleted."
)
_CANNOT_REGISTER = "Fairband cannot start at login here"
_PYTHON = "The path of this Python"
_DOLLAR = (
    f"{_PYTHON} holds a dollar sign, which systemd does not take in the program it starts, so "
    f"{_CANNOT_REGISTER}."
)


def unit_path(system: System) -> Path:
    """``systemd/user/fairband.service`` in the config folder: ``XDG_CONFIG_HOME`` where it is an
    absolute path, else ``.config`` in the home folder."""
    config = Path(system.environ.get("XDG_CONFIG_HOME", ""))
    if not config.is_absolute():
        config = system.home / ".config"
    return config / "systemd" / "user" / UNIT


def unit_text(system: System, settings: Settings) -> str:
    """The unit's text, as the module's text says, ending with a line end: the interpreter of
    ``system``, the data folder of ``settings`` where the environment names one, the absolute XDG
    folders of the environment, and on WSL its ``PATH``, where it holds no control character, and
    ``WSL_DISTRO_NAME``. ``RestartPreventExitStatus=3`` keeps systemd from starting again a server
    that ended for a taken port, and the start limit ends the starts of one that fails at each. A
    path or another value that holds a control character, and an interpreter's path that holds a
    dollar sign, are ``NotAvailable``."""
    python = system.python.as_posix()
    _refuse_control(python, _PYTHON)
    if "$" in python:
        raise NotAvailable(_DOLLAR)
    lines = [
        "[Unit]",
        "Description=Fairband",
        "StartLimitIntervalSec=60",
        "StartLimitBurst=5",
        "",
        "[Service]",
        f"ExecStart={_quoted(python)} -m fairband serve",
    ]
    for name, value in _carried(system, settings):
        _refuse_control(value, f"The value of {name}")
        lines.append(f"Environment={_quoted(f'{name}={value}')}")
    lines += [
        "Restart=on-failure",
        "RestartSec=5",
        "RestartPreventExitStatus=3",
        "",
        "[Install]",
        "WantedBy=default.target",
    ]
    return "\n".join(lines) + "\n"


class SystemdUnit(StartAtLogin):
    """The start at login as a systemd user unit, through ``system``."""

    def __init__(self, system: System) -> None:
        self._system = system

    def registered(self) -> bool:
        """The unit file is there."""
        return unit_path(self._system).is_file()

    def register(self, settings: Settings) -> list[str]:
        """Where the user has a systemd session, write the unit's text over its file, then
        ``daemon-reload`` and ``enable --now``; a unit already there is so brought up to date.
        With no session, ``NotAvailable`` and nothing written. The text is encoded before
        anything is written, so a text that is no UTF-8 writes nothing. The sentence names the
        interpreter the unit starts, and on WSL leaves when Fairband starts to the sentences of
        the start at login's other pieces; a second one says where a ``PATH`` was left out."""
        if not _SESSION_WORDS & _lines(self._systemctl("is-system-running").out):
            raise NotAvailable(_NO_SESSION)
        text = unit_text(self._system, settings)
        path = unit_path(self._system)
        try:
            body = text.encode("utf-8")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        except (OSError, UnicodeEncodeError) as fault:
            raise NotAvailable(
                f"The unit file {self._shown(path)} could not be written "
                f"({type(fault).__name__}), so {_CANNOT_REGISTER}."
            ) from None
        self._must("daemon-reload", then=_CANNOT_REGISTER)
        self._must("enable", "--now", UNIT, then=_CANNOT_REGISTER)
        python = self._shown(self._system.python)
        # On WSL the start at login's other pieces, and their sentences, say when Fairband starts.
        registered = (
            f"The systemd user unit {UNIT} is written, enabled and started, and starts Fairband's "
            f"server with {python}."
            if self._system.platform == "wsl"
            else f"Fairband will start at login: the systemd user unit {UNIT} is written, enabled "
            f"and started, and starts its server with {python}."
        )
        return [registered, _PATH_LEFT_OUT] if _path_left_out(self._system) else [registered]

    def restart(self) -> None:
        """``restart``, which starts the unit's server, or starts it again."""
        self._must("restart", UNIT, then="Fairband's server did not start")

    def serves(self) -> bool:
        """``is-active`` prints ``active``."""
        return "active" in _lines(self._systemctl("is-active", UNIT).out)

    def remove(self) -> list[str]:
        """``disable --now``, delete the unit file, then ``daemon-reload``. Where no file is there,
        nothing runs and the answer says so."""
        path = unit_path(self._system)
        if not path.is_file():
            return [_NOT_SET]
        self._must("disable", "--now", UNIT, then="Fairband's start at login is not removed")
        try:
            path.unlink()
        except OSError as fault:
            raise NotAvailable(
                f"The unit file {self._shown(path)} could not be deleted "
                f"({type(fault).__name__}); the unit is stopped and disabled."
            ) from None
        self._must("daemon-reload", then="systemd forgets the deleted unit only at its next reload")
        return [_REMOVED]

    def _systemctl(self, *words: str) -> Ran:
        return self._system.run(["systemctl", "--user", *words], None)

    def _must(self, *words: str, then: str) -> None:
        """Run ``systemctl --user`` and ``words``; a code other than 0 is ``NotAvailable`` with the
        command, its code and ``then``."""
        ran = self._systemctl(*words)
        if ran.code != 0:
            command = " ".join(["systemctl", "--user", *words])
            raise NotAvailable(f"The command `{command}` ended with code {ran.code}, so {then}.")

    def _shown(self, path: Path) -> str:
        """``path`` as a sentence shows it: from ``~`` where it lies in the home folder, a
        character that is no UTF-8 written as its escape, so the sentence always prints."""
        home = self._system.home
        inside = path.is_relative_to(home)
        shown = f"~/{path.relative_to(home).as_posix()}" if inside else path.as_posix()
        return shown.encode("utf-8", "backslashreplace").decode("utf-8")


def _carried(system: System, settings: Settings) -> list[tuple[str, str]]:
    """The variables the unit carries, each name with its value: ``FAIRBAND_DATA_DIR`` as the data
    folder of ``settings`` made absolute against the folder setup runs in, where the environment
    names it; each XDG folder as given, where it is an absolute path; and on WSL ``PATH``, where it
    holds no control character, and ``WSL_DISTRO_NAME``, each where it is not empty."""
    carried = []
    if system.environ.get("FAIRBAND_DATA_DIR"):
        data = settings.data_dir
        if not PurePosixPath(data.as_posix()).is_absolute():
            data = data.absolute()
        carried.append(("FAIRBAND_DATA_DIR", data.as_posix()))
    for name in _XDG_VARIABLES:
        value = system.environ.get(name, "")
        if PurePosixPath(value).is_absolute():
            carried.append((name, value))
    if system.platform == "wsl":
        path = system.environ.get(_PATH, "")
        if path and not _path_left_out(system):
            carried.append((_PATH, path))
        if distribution := system.environ.get(_DISTRIBUTION, ""):
            carried.append((_DISTRIBUTION, distribution))
    return carried


def _path_left_out(system: System) -> bool:
    """On WSL, setup's ``PATH`` holds a control character, which no unit can carry."""
    return system.platform == "wsl" and bool(_CONTROL.search(system.environ.get(_PATH, "")))


def _lines(out: str) -> set[str]:
    """The lines ``out`` prints, each stripped."""
    return {line.strip() for line in out.splitlines()}


def _refuse_control(text: str, what: str) -> None:
    """``NotAvailable`` where ``text`` holds a control character; ``what`` names it."""
    if _CONTROL.search(text):
        raise NotAvailable(
            f"{what} holds a control character, such as a line end or a tab, which a systemd unit "
            f"cannot carry, so {_CANNOT_REGISTER}."
        )


def _quoted(text: str) -> str:
    """``text`` in double quotes as systemd reads it: a double quote and a backslash take a
    backslash before them, and a percent sign is doubled."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
    return f'"{escaped}"'
