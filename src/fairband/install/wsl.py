"""The start at login on WSL2 (spec 2026-11-27 automatic refresh, 4.7): Fairband's server runs in
a Linux distribution on a Windows machine. WSL stops a distribution about 15 seconds after its last
Windows client (a terminal, ``wsl.exe``) ends, and systemd's services do not keep it alive, so four
pieces start the server at the user's logon and keep it running:

1. the systemd user unit of ``fairband.install.systemd``;
2. ``loginctl enable-linger <user>``, with no root, the user named as ``id -un`` prints it: the
   user's systemd manager, and so the unit, starts when the distribution boots, with no login
   session open. The user is named because a WSL shell is in no logind session, so ``loginctl``
   with no user named finds no session's owner to take and ends with 1. A name that cannot be
   read, or that is not one word of a Linux user's name, runs no ``loginctl``, so a word that
   starts with a dash never reaches it;
3. ``instanceIdleTimeout=-1`` under ``[general]`` in ``.wslconfig`` in the Windows user's profile
   folder, which WSL reads from 2.5.4 on, at its next full start (a restart of Windows, or
   ``wsl --shutdown``): no distribution of that user is stopped when its last client ends. The
   file applies to every distribution, so ``register`` shows the change and makes it on the
   user's yes alone;
4. a value of the user's Run key that runs
   ``wslg.exe -d <distribution> --shell-type none -- /bin/true`` at logon. ``wslg.exe`` is WSL's
   own starter that opens no console; it stands in WSL's folder of the program files and is on no
   ``PATH``. It knows ``-d`` (``--distribution``), ``-u`` (``--user``), ``--cd``, ``--shell-type``
   and ``--``, and shows its usage text in a message box on any other word that starts with a
   dash, so the value runs ``/bin/true`` through ``--shell-type none``, its exec mode: ``--exec``
   is a word of ``wsl.exe`` alone. Where that folder was asked and ``wslg.exe`` is not there,
   ``wsl.exe -d <distribution> --exec /bin/true`` stands in its place, and its console window
   shows for a moment; where the folder cannot be asked, the value names its usual place,
   ``C:\\Program Files\\WSL\\wslg.exe``, which the WSL that reads the line of step 3 installs.
   WSL's init starts the distribution's systemd only when the first session of it is made, so a
   distribution that Windows only touches runs no unit: the value's command, that first session,
   is what starts Fairband at the logon.

The Run value is put only where linger is on and the line of step 3 stands in ``.wslconfig`` after
that step: it was there already, or it was written now. Without the line the distribution started
at logon stops again about 15 seconds later, and with linger the unit's server would start and be
cut with it, a refresh its first tick began among it. Without linger the distribution started at
logon starts the unit for no longer than the value's session lasts, which can cut a refresh too,
or starts none and holds memory to no purpose. So in every other case (linger not on, a no, a WSL
older than 2.5.4, a version that cannot be read, no profile folder, a file that is a symbolic link
or cannot be read or written) no value is put, and a value an earlier setup left is deleted where
the Run key can be read; where it cannot, nothing is said of it, as no value is known to be there
(a ``reg.exe`` WSL cannot run now, with Windows programs switched off, most likely put none
before). Each case says what is true of it: with linger and the line, that Windows starts the
distribution at logon, and Fairband in it, from WSL's next full start where the line was written
now; with linger and without the line, that Fairband starts with the distribution, when a WSL
terminal opens, and stops when its last terminal closes, and how setup run again makes it start
at logon. Where linger is not on, its own sentences say that Fairband starts only with a session
of the user and, where the user's name was read, how to turn linger on by hand; no later sentence
says that Fairband starts at logon.

Each step's failure is a sentence and the next step runs, but the unit's: with no unit nothing
else is done. ``setup`` never runs ``wsl --shutdown``, which ends every distribution and every
terminal. ``remove`` takes the unit and the Run value away and leaves linger and ``.wslconfig`` as
they are: either may serve another distribution or program.

Windows' places are asked from inside WSL. ``cmd.exe /d /u /c echo`` expands a variable and
prints it in UTF-16-LE, which keeps a user name of any letters, and runs no AutoRun command of
the user's (``/d``); it runs with drive C: as its folder, as from a folder of Linux it first says
that it takes no UNC path. ``wslpath -u`` turns the Windows path into a Linux one. The Run key is
reached through ``reg.exe``, each act a list of words with no shell. How WSL hands a word that
holds a double quote to a Windows program is not known here, so ``register`` reads the value back
and, where it is not the command meant, deletes it, since an unquoted path in it is ambiguous, and
gives the line to set it by hand.

``.wslconfig`` is read and written as bytes: UTF-8, its byte order mark kept where it has one. A
file that is not UTF-8 text, a NUL in it as UTF-16 has, is left alone, and so is a symbolic link,
which a write through a temporary file would replace with a regular file. The file is written
through a temporary file in its own folder that replaces it whole, so a fault leaves no half file.
WSL reads names of sections and keys whatever their case, and a key under another section than the
one it belongs to is not read there.
"""

import codecs
import os
import re
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path, PureWindowsPath
from typing import Literal

from fairband.config import Settings
from fairband.install.login import NotAvailable, StartAtLogin
from fairband.install.system import Ran, RunKey, System
from fairband.install.systemd import SystemdUnit
from fairband.install.windows import RUN_NAME, run_value

IDLE_LINE = "instanceIdleTimeout=-1"

# The first WSL that reads instanceIdleTimeout.
_IDLE_SINCE = (2, 5, 4)
_RUN_KEY = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
_GENERAL = "general"
_IDLE_KEY = "instanceidletimeout"
_IDLE_VALUE = "-1"
# Drive C: as WSL mounts it, the folder cmd.exe runs in.
_DRIVE_C = Path("/mnt/c")
# A distribution's name, as WSL allows it.
_DISTRIBUTION = re.compile(r"[A-Za-z0-9._-]+")
# A Linux user's name, which never starts with a dash, so loginctl takes no option for it.
_USER = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*\$?")
_VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")
_HEADER = re.compile(r"\[([^\]]*)\]\s*(?:[#;].*)?")
# A value as reg.exe query prints it: four spaces, its name, its type and its data, four apart.
_QUERIED = re.compile(r" {4}(.+?) {4}(REG_[A-Z0-9_]+) {4}(.*)")
_LINES = re.compile(r"[^\n]*\n|[^\n]+$")
# wslg.exe's usual place, for a value where its folder cannot be asked.
_USUAL_WSLG = r"C:\Program Files\WSL\wslg.exe"

# Whether the line stands in .wslconfig after its step: there already, written now, or not.
type _Idle = Literal["there", "written"] | None

_LINGER = (
    "Linger is on for your user: systemd starts Fairband when this distribution starts, with no "
    "terminal open."
)
_WITHOUT_LINGER = (
    "Without linger, Fairband starts only when a session of your user opens in this distribution, "
    "as a WSL terminal does, and stops when the last one closes."
)
_LEFT_SO = "so it is left as it is."
_NO_VERSION = "The version of WSL could not be read, so .wslconfig is left as it is."
_NO_PROFILE = "The Windows profile folder could not be found, so .wslconfig is left as it is."
# Where the line is not there, no Run value is put: what is true then, and how to change it.
_NO_LOGON = [
    (
        "Fairband starts with this distribution, which is when a WSL terminal opens, and stops "
        "when its last terminal closes."
    ),
    (
        "To start it at the Windows logon with no terminal open, run fairband setup again and "
        "answer yes to the .wslconfig question."
    ),
]
_CONSOLE = (
    "wslg.exe was not found, so the value starts the distribution with wsl.exe, whose console "
    "window will show for a moment at each logon."
)
_NOT_ASKED = (
    f"The place of wslg.exe could not be asked, so the value names its usual one, {_USUAL_WSLG}."
)
_NO_DISTRIBUTION = (
    "This distribution's name could not be read from WSL_DISTRO_NAME, so Windows will not start "
    "it when you log on."
)
_DELETED = (
    f"The value {RUN_NAME} of your Run key is deleted, so Windows no longer starts the "
    "distribution at logon."
)
_LEFT = "Linger and the line in .wslconfig are left as they are."


def wsl_version(system: System) -> tuple[int, int, int] | None:
    """The first three numbers of the first line ``wsl.exe --version`` prints; ``None`` where the
    program is not found or that line holds no version, as an old WSL's help. A NUL left in the
    text, as where UTF-16 was read as UTF-8, is dropped."""
    out = system.run(["wsl.exe", "--version"], None).out.replace("\0", "").lstrip("\ufeff")
    lines = [line for line in out.splitlines() if line.strip()]
    found = _VERSION.search(lines[0]) if lines else None
    if found is None:
        return None
    return int(found[1]), int(found[2]), int(found[3])


def windows_path(system: System, variable: str) -> Path | None:
    """The Linux path of the Windows place that ``variable`` names, such as ``%USERPROFILE%``:
    expanded by ``cmd.exe`` as ``_expanded`` does, then turned by ``wslpath -u``; ``None`` where
    either fails."""
    windows = _expanded(system, variable)
    return None if windows is None else _linux_path(system, windows)


def wslconfig_path(system: System) -> Path | None:
    """``.wslconfig`` in the Windows user's profile folder, as a Linux path; ``None`` where the
    folder cannot be asked."""
    profile = windows_path(system, "%USERPROFILE%")
    return None if profile is None else profile / ".wslconfig"


def with_idle_off(text: str | None) -> str | None:
    """``text``, the file's text or ``None`` for no file, with ``IDLE_LINE`` under ``[general]``;
    ``None`` where every ``instanceIdleTimeout`` there already holds ``-1``. Section and key names
    are matched whatever their case. A key of another value under ``[general]`` is replaced in its
    line; else the line goes after the last line of the first ``[general]`` that is not blank, or
    a new ``[general]`` ends the file after a blank line. Every other line is kept as it is, and
    the lines added end as the file's first line end is, ``\\r\\n`` or ``\\n``, and ``\\n`` in a
    file with none."""
    lines = _LINES.findall(text or "")
    end = next(
        ("\r\n" if line.endswith("\r\n") else "\n" for line in lines if line.endswith("\n")), "\n"
    )
    section: str | None = None
    in_first = False
    place: int | None = None  # the last line of the first [general] that is not blank
    keys: list[tuple[int, str]] = []
    for at, line in enumerate(lines):
        body = line.strip()
        header = _HEADER.fullmatch(body)
        if header is not None:
            section = header[1].strip().lower()
            in_first = section == _GENERAL and place is None
            if in_first:
                place = at
            continue
        if section != _GENERAL:
            continue
        if in_first and body:
            place = at
        name, equals, value = body.partition("=")
        if equals and not body.startswith(("#", ";")) and name.strip().lower() == _IDLE_KEY:
            keys.append((at, value.strip()))
    if keys:
        wrong = [at for at, value in keys if value != _IDLE_VALUE]
        if not wrong:
            return None
        for at in wrong:
            lines[at] = IDLE_LINE + lines[at][len(lines[at].rstrip("\r\n")) :]
    elif place is not None:
        if not lines[place].endswith("\n"):
            lines[place] += end
        lines.insert(place + 1, IDLE_LINE + end)
    else:
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += end
        if lines and lines[-1].strip():
            lines.append(end)
        lines += [f"[{_GENERAL}]{end}", IDLE_LINE + end]
    return "".join(lines)


class RegExeRunKey(RunKey):
    """The user's Run key through ``reg.exe``, from inside WSL: ``query``, ``add ... /f`` and
    ``delete ... /f`` of a value, each a list of words with no shell. ``get`` answers ``None`` and
    ``delete`` false where the value is not there (``reg.exe`` ends with 1). Any other end raises
    ``NotAvailable`` with one sentence that names the command and its code, never its output."""

    def __init__(self, system: System) -> None:
        self._system = system

    def get(self, name: str) -> str | None:
        ran = self._reg("query", name)
        if ran.code == 1:
            return None
        if ran.code != 0:
            raise _failed("query", ran.code, name, "read")
        for line in ran.out.splitlines():
            found = _QUERIED.fullmatch(line)
            if found is not None and found[1].casefold() == name.casefold():
                return found[3]
        return None

    def put(self, name: str, command: str) -> None:
        ran = self._reg("add", name, "/t", "REG_SZ", "/d", command, "/f")
        if ran.code != 0:
            raise _failed("add", ran.code, name, "written")

    def delete(self, name: str) -> bool:
        """Delete the value; where ``reg.exe`` ends with 1, false where the value is not there
        and ``NotAvailable`` where it still is."""
        ran = self._reg("delete", name, "/f")
        if ran.code == 0:
            return True
        if ran.code == 1 and self.get(name) is None:
            return False
        raise _failed("delete", ran.code, name, "deleted")

    def _reg(self, act: str, name: str, *words: str) -> Ran:
        return self._system.run(["reg.exe", act, _RUN_KEY, "/v", name, *words], None)


class WslStart(StartAtLogin):
    """The start at login on WSL2, through ``system``, as the module's text says. ``confirm`` asks
    the user a question and answers whether the answer was yes."""

    def __init__(self, system: System, confirm: Callable[[str], bool]) -> None:
        self._system = system
        self._confirm = confirm
        self._unit = SystemdUnit(system)
        self._key = RegExeRunKey(system)

    def registered(self) -> bool:
        """The unit's: its file is there."""
        return self._unit.registered()

    def register(self, settings: Settings) -> list[str]:
        """The unit, linger, the line of ``.wslconfig`` on a yes, then the Run value where linger
        is on and that line stands, else an earlier value taken away, in this order, each step's
        sentences in the answer in turn. The unit's ``NotAvailable`` goes out, and then nothing
        else is done; any other step's failure is a sentence, and the next step runs."""
        said = self._unit.register(settings)
        lingers, lingered = self._linger()
        idle, idled = self._idle_off()
        said += [*lingered, idled]
        if lingers and idle is not None:
            said += self._run_value(written=idle == "written")
        else:
            said += self._take_away()
            if lingers:  # else linger's own sentences say when Fairband starts
                said += _NO_LOGON
        return said

    def restart(self) -> None:
        """The unit's."""
        self._unit.restart()

    def serves(self) -> bool:
        """The unit's."""
        return self._unit.serves()

    def remove(self) -> list[str]:
        """The unit's ``remove``, whose ``NotAvailable`` goes out, then the Run value's delete,
        then the sentence that linger and ``.wslconfig`` stay."""
        said = self._unit.remove()
        said += self._delete()
        said.append(_LEFT)
        return said

    def _linger(self) -> tuple[bool, list[str]]:
        """Linger turned on for the user ``id -un`` names, and its sentences; false where the name
        cannot be read, or is not one word of a user's name, and no ``loginctl`` runs, or where
        ``loginctl`` failed."""
        ran = self._system.run(["id", "-un"], None)
        name = ran.out.strip()
        if ran.code != 0 or not _USER.fullmatch(name):
            why = f"ended with code {ran.code}" if ran.code != 0 else "gave no plain name"
            return False, [
                f"Your user's name could not be read (`id -un` {why}), so linger was not turned on.",
                _WITHOUT_LINGER,
            ]
        command = f"loginctl enable-linger {name}"
        ran = self._system.run(["loginctl", "enable-linger", name], None)
        if ran.code != 0:
            return False, [
                f"The command `{command}` ended with code {ran.code}, so linger was not turned on.",
                _WITHOUT_LINGER,
                f"To turn linger on by hand, run `{command}`, then run fairband setup again.",
            ]
        return True, [_LINGER]

    def _idle_off(self) -> tuple[_Idle, str]:
        """``.wslconfig`` with the idle line, where WSL reads it and the user says yes: whether
        the line stands there after this step, and the sentence that says what was done. A
        sentence of a file left as it is says why alone; what follows is said after it."""
        version = wsl_version(self._system)
        if version is None:
            return None, _NO_VERSION
        if version < _IDLE_SINCE:
            return None, (
                f"WSL {'.'.join(map(str, version))} is older than 2.5.4, the first that can keep "
                "a distribution running with no terminal open, so .wslconfig is left as it is; "
                "`wsl --update` in a Windows terminal updates WSL."
            )
        path = wslconfig_path(self._system)
        if path is None:
            return None, _NO_PROFILE
        if path.is_symlink():
            return None, f"{path} is a symbolic link, {_LEFT_SO}"
        try:
            data: bytes | None = path.read_bytes()
        except FileNotFoundError:
            data = None
        except OSError as fault:
            return None, f"{path} could not be read ({type(fault).__name__}), {_LEFT_SO}"
        mark = codecs.BOM_UTF8 if data is not None and data.startswith(codecs.BOM_UTF8) else b""
        text = None if data is None else _utf_8(data[len(mark) :])
        if data is not None and text is None:
            return None, f"{path} is not UTF-8 text, {_LEFT_SO}"
        merged = with_idle_off(text)
        if merged is None:
            return "there", f"{path} already holds {IDLE_LINE} under [general]."
        if not self._confirm(_question(path)):
            return None, f"{path} is left as it is."
        try:
            _replace(path, mark + merged.encode("utf-8"))
        except OSError as fault:
            return None, f"{path} could not be written ({type(fault).__name__}), {_LEFT_SO}"
        return "written", (
            f"{path} now holds {IDLE_LINE} under [general], which WSL reads at its next full "
            "start: a restart of Windows, or `wsl --shutdown` in a Windows terminal, which closes "
            "every WSL window."
        )

    def _run_value(self, written: bool) -> list[str]:
        """The Run value that starts the distribution, and Fairband in it, at logon, put and read
        back; run only where linger is on. Its sentence says from WSL's next full start where the
        line of ``.wslconfig`` was ``written`` now."""
        name = self._system.environ.get("WSL_DISTRO_NAME", "")
        if not _DISTRIBUTION.fullmatch(name):
            return [_NO_DISTRIBUTION]
        program, note = self._wslg()
        said = [] if note is None else [note]
        # --exec is a word of wsl.exe alone; wslg.exe runs a command through its exec mode.
        words = (
            [program, "-d", name, "--exec", "/bin/true"]
            if program == "wsl.exe"
            else [program, "-d", name, "--shell-type", "none", "--", "/bin/true"]
        )
        try:
            value = run_value(words)
        except NotAvailable as refused:
            return [*said, str(refused)]
        line = subprocess.list2cmdline(
            ["reg", "add", _RUN_KEY, "/v", RUN_NAME, "/t", "REG_SZ", "/d", value, "/f"]
        )
        try:
            self._key.put(RUN_NAME, value)
            put = self._key.get(RUN_NAME)
        except NotAvailable as refused:
            by_hand = (
                f"To start the distribution {name} at logon all the same, run `{line}` in a "
                "Command Prompt."
            )
            return [*said, str(refused), by_hand]
        if put != value:
            return [*said, *self._misread(value, line)]
        when = ", from WSL's next full start (a restart of Windows)" if written else ""
        started = (
            f"Windows will start the distribution {name}, and Fairband in it, when you log "
            f"on{when}: the value {RUN_NAME} of your Run key runs `{value}`."
        )
        return [*said, started]

    def _misread(self, value: str, line: str) -> list[str]:
        """The value put reads back otherwise than ``value``: it is deleted, as an unquoted path
        in it is ambiguous, and ``line`` sets it by hand."""
        misread = (
            f"The value {RUN_NAME} of your Run key did not read back as the command meant, "
            f"`{value}`"
        )
        try:
            self._key.delete(RUN_NAME)
        except NotAvailable as refused:
            return [
                f"{misread}.",
                str(refused),
                f"To set it by hand, run `{line}` in a Command Prompt.",
            ]
        return [
            f"{misread}, so it is deleted: to set it by hand, run `{line}` in a Command Prompt."
        ]

    def _take_away(self) -> list[str]:
        """Where no Run value is put, the one an earlier setup left, deleted; nothing where none is
        there, or where the Run key cannot be read and none is known to be there."""
        try:
            if self._key.get(RUN_NAME) is None:
                return []
        except NotAvailable:
            return []
        return self._delete()

    def _delete(self) -> list[str]:
        """The Run value deleted, and its sentence; where it cannot be, the line to delete it by
        hand."""
        try:
            return [_DELETED] if self._key.delete(RUN_NAME) else []
        except NotAvailable as refused:
            line = subprocess.list2cmdline(["reg", "delete", _RUN_KEY, "/v", RUN_NAME, "/f"])
            return [str(refused), f"To delete it by hand, run `{line}` in a Command Prompt."]

    def _wslg(self) -> tuple[str, str | None]:
        """The program the value starts, and the sentence said of it: ``wslg.exe`` in WSL's folder
        of the program files where it is there, and no sentence; ``wsl.exe`` where that folder was
        asked and it is not there; its usual place where the folder cannot be asked."""
        program_files = _expanded(self._system, "%ProgramFiles%")
        if program_files is None:
            return _USUAL_WSLG, _NOT_ASKED
        wslg = str(PureWindowsPath(program_files, "WSL", "wslg.exe"))
        linux = _linux_path(self._system, wslg)
        if linux is None:
            return _USUAL_WSLG, _NOT_ASKED
        return (wslg, None) if linux.is_file() else ("wsl.exe", _CONSOLE)


def _expanded(system: System, variable: str) -> str | None:
    """``variable`` as ``cmd.exe /d /u /c echo`` expands it, with no AutoRun, run from drive C::
    the last line it prints that is not blank; ``None`` where the run fails, the line is empty, or
    it still holds a ``%`` (the variable is not set)."""
    ran = system.run(["cmd.exe", "/d", "/u", "/c", "echo", variable], _DRIVE_C)
    line = _last_line(ran.out) if ran.code == 0 else ""
    return line if line and "%" not in line else None


def _linux_path(system: System, windows: str) -> Path | None:
    """The Linux path ``wslpath -u`` answers for the Windows path ``windows``; ``None`` where the
    run fails or answers no absolute path."""
    ran = system.run(["wslpath", "-u", windows], None)
    line = _last_line(ran.out) if ran.code == 0 else ""
    return Path(line) if line and Path(line).is_absolute() else None


def _last_line(out: str) -> str:
    """The last line of ``out`` that is not blank, stripped; empty where there is none."""
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    return lines[-1] if lines else ""


def _utf_8(data: bytes) -> str | None:
    """``data`` as UTF-8 text; ``None`` where it is not UTF-8 or holds a NUL, as UTF-16 does."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return None if "\0" in text else text


def _question(path: Path) -> str:
    """The question that shows the change to ``.wslconfig`` at ``path`` and what it reaches."""
    return (
        "WSL stops this distribution, and Fairband in it, soon after its last terminal closes. "
        f"This setting in {path} keeps it running:\n\n    [{_GENERAL}]\n    {IDLE_LINE}\n\n"
        "The change applies to every WSL distribution, at WSL's next full start. Make this "
        "change? [y/N]: "
    )


def _replace(path: Path, body: bytes) -> None:
    """Write ``body`` to a temporary file in the folder of ``path`` and put it in its place whole;
    on any failure the temporary file is removed."""
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".part")
    try:
        with os.fdopen(handle, "wb") as temporary:
            temporary.write(body)
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def _failed(act: str, code: int, name: str, done: str) -> NotAvailable:
    """``NotAvailable`` with the sentence that ``reg.exe act`` ended with ``code``, so the value
    ``name`` could not be ``done``."""
    return NotAvailable(
        f"The command `reg.exe {act}` ended with code {code}, so the value {name} of your Run key "
        f"could not be {done}."
    )
