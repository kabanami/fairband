"""The start at login on Linux (spec 2026-11-27 automatic refresh, 4.7): a systemd user unit,
``fairband.service`` in systemd's ``user`` folder of the config folder, enabled under
``default.target`` so that it starts with the user's session.

A user service reads no login shell's profile, and its ``PATH`` may lack the folder of ``uv``'s
programs. So the unit names the interpreter that runs setup by its absolute path and starts the
server as ``-m fairband serve``, and it carries the variables of setup's environment from which
the server finds its folders, ``FAIRBAND_DATA_DIR``, ``XDG_DATA_HOME`` and ``XDG_CONFIG_HOME``,
each where it is set and not empty, and no other: never a key. Each value is written in double
quotes, as systemd reads it: a double quote and a backslash take a backslash before them, a
percent sign is doubled, and on the command line a dollar sign is doubled too, since systemd
expands a variable there and not in an ``Environment=`` line. A line end cannot be carried, so a
path or a value that holds one is refused with ``NotAvailable``.

A server that fails is started again 5 seconds later, but not one that ends with code 3, as
``serve`` does where its port is taken: no restart mends that, and with no such exception systemd
would start it every 5 seconds without end, under the count of its start limit. The unit then
stays failed, and ``systemctl --user status`` shows why.

Every act goes through ``System.run``, as ``systemctl --user``. ``is-system-running`` prints
``running`` where the user's session is well and ``degraded`` where one of its units failed, both
a session to start in, and exits with a code other than 0 for ``degraded``: the printed word is
read, not the code. A command of ``register``, ``restart`` or ``remove`` that ends with a code
other than 0 raises ``NotAvailable`` with one sentence that names the command and its code, never
its output, which can hold a path of the user's home; what was written before it stays.
"""

from pathlib import Path

from fairband.config import Settings
from fairband.install.login import NotAvailable, StartAtLogin
from fairband.install.system import Ran, System

UNIT = "fairband.service"

_VARIABLES = ("FAIRBAND_DATA_DIR", "XDG_DATA_HOME", "XDG_CONFIG_HOME")
_NO_SESSION = "This system has no systemd user session, so Fairband cannot start at login here."
_SESSION_WORDS = {"running", "degraded"}
_NOT_SET = "Fairband was not set to start at login."
_REGISTERED = (
    f"Fairband will start at login: the systemd user unit {UNIT} is written, enabled and started."
)
_REMOVED = (
    f"Fairband will no longer start at login: the systemd user unit {UNIT} is stopped, disabled "
    "and deleted."
)
_CANNOT_REGISTER = "Fairband cannot start at login here"


def unit_path(system: System) -> Path:
    """``systemd/user/fairband.service`` in the config folder: ``XDG_CONFIG_HOME`` where it is an
    absolute path, else ``.config`` in the home folder."""
    config = Path(system.environ.get("XDG_CONFIG_HOME", ""))
    if not config.is_absolute():
        config = system.home / ".config"
    return config / "systemd" / "user" / UNIT


def unit_text(system: System, settings: Settings) -> str:
    """The unit's text, as the module's text says, ending with a line end. The server it starts
    finds the folders of ``settings`` again from the variables it carries; ``settings`` itself
    adds nothing to the text. ``RestartPreventExitStatus=3`` keeps systemd from starting again a
    server that ended for a taken port. A path or a value that holds a line end is
    ``NotAvailable``."""
    python = _quoted(system.python.as_posix(), "The path of this Python", command_line=True)
    lines = [
        "[Unit]",
        "Description=Fairband",
        "",
        "[Service]",
        f"ExecStart={python} -m fairband serve",
    ]
    for name in _VARIABLES:
        value = system.environ.get(name, "")
        if value:
            assignment = _quoted(f"{name}={value}", f"The value of {name}", command_line=False)
            lines.append(f"Environment={assignment}")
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
        With no session, ``NotAvailable`` and nothing written."""
        if not _SESSION_WORDS & _lines(self._systemctl("is-system-running").out):
            raise NotAvailable(_NO_SESSION)
        text = unit_text(self._system, settings)
        path = unit_path(self._system)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        self._must("daemon-reload", then=_CANNOT_REGISTER)
        self._must("enable", "--now", UNIT, then=_CANNOT_REGISTER)
        return [_REGISTERED]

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
        path.unlink()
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


def _lines(out: str) -> set[str]:
    """The lines ``out`` prints, each stripped."""
    return {line.strip() for line in out.splitlines()}


def _quoted(text: str, what: str, *, command_line: bool) -> str:
    """``text`` in double quotes as systemd reads it, the module's text says how; ``what`` names
    it in the sentence of a line end."""
    if "\n" in text or "\r" in text:
        raise NotAvailable(
            f"{what} holds a line end, which a systemd unit cannot carry, so {_CANNOT_REGISTER}."
        )
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
    if command_line:
        escaped = escaped.replace("$", "$$")
    return f'"{escaped}"'
