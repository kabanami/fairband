"""The start at login on Windows (spec 2026-11-27 automatic refresh, 4.7): a value named
``Fairband`` in the user's Run key, ``HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\
CurrentVersion\\Run``, whose command Windows starts when the user logs on. The key is the user's
own, so no administrator's right is asked.

The command starts the server with ``pythonw.exe``, the windowed interpreter that stands beside
``python.exe`` (a virtual environment holds both in ``Scripts``): it opens no console window, and
under it the standard output and standard error are ``None``, so the server writes its output to
``server.log`` in the data folder (``serve --log-file``). ``pythonw.exe`` is looked for through
``System.which`` by its whole path, as ``shutil.which`` answers a program given by its path where
it stands there. A program of the Run key does not start in the folder setup runs in, so a data
folder named by a relative path is made absolute against setup's folder. Paths are read as
Windows paths whatever system reads them. ``register``'s sentence names the ``pythonw.exe`` the
value starts, from ``~`` where it lies in the home folder, since setup run from a second clone
points the start at login to that clone.

The value carries no variable: a Run value is one command line with no environment, and a wrapper
that set one would open a console window. The server started at logon reads the account's own
variables, and its key from the keys file. So where setup's environment names a folder of
Fairband's (``FAIRBAND_DATA_DIR``, ``XDG_DATA_HOME``, ``XDG_CONFIG_HOME``, each where it is not
empty), ``register`` says, after its other sentences, to set those variables for the account too,
or the server at logon would open another store; the sentence names them, never their values.

The words are written as one command line that Windows reads back word for word
(``subprocess.list2cmdline``). A value of the Run key holds a command of 260 characters at most,
so a longer one is refused with ``NotAvailable``, which gives its length and never its text, and
nothing is written.

Windows gives the registration no way to tell whose server answers on the port, nor to stop it.
So ``restart`` starts the command apart from setup only where no server answers; ``serves`` is
always false, so that setup treats a server that answers as one to stop by hand; and ``remove``
deletes the value and leaves a server that runs running, and says how to stop it.

``WinregRunKey``, the Run key through ``winreg``, and ``spawn_detached``, the start apart from
setup, are the real pieces, Windows' alone. A fault of theirs raises ``NotAvailable`` with one
sentence that names the act and the fault's class, never the fault's own words. The start asks to
break away from any job setup runs in, since a job of ``uv``, of its launcher or of an SSH session
may end the server with its parent; a job that does not allow it refuses the start with access
denied, and the start is then tried once more inside the job.
"""

import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import PureWindowsPath

from fairband.config import Settings, load_settings
from fairband.install.login import NotAvailable, StartAtLogin
from fairband.install.system import RunKey, System

RUN_NAME = "Fairband"
RUN_LIMIT = 260

_PYTHONW = "pythonw.exe"
_LOG = "server.log"
# The variables from which the server finds its folders, in the order the sentence names them.
_FOLDER_VARIABLES = ("FAIRBAND_DATA_DIR", "XDG_DATA_HOME", "XDG_CONFIG_HOME")
_CANNOT_REGISTER = "Fairband cannot start at login here"
_NOT_SET = "Fairband was not set to start at login."
_TURN_OFF = "Task Manager's Startup apps can turn this start off."
_REMOVED = (
    f"Fairband will no longer start when you log on to Windows: the value {RUN_NAME} of your "
    "Run key is deleted."
)
_LEFT_RUNNING = (
    "A Fairband server that still runs is left running: to stop it, end the process "
    f"{_PYTHONW} in Task Manager."
)


def windowed_python(system: System) -> PureWindowsPath:
    """``pythonw.exe`` beside the interpreter of ``system``, where ``system.which`` finds it by
    its whole path; else ``NotAvailable``."""
    python = PureWindowsPath(system.python)
    pythonw = python.with_name(_PYTHONW)
    if system.which(str(pythonw)) is None:
        raise NotAvailable(
            f"No {_PYTHONW} stands beside {_printable(str(python))}, so Fairband cannot start "
            "without a console window."
        )
    return pythonw


def launch_command(system: System, settings: Settings) -> list[str]:
    """The words that start the server with no console: ``pythonw.exe``, ``-m fairband serve``,
    and ``--log-file`` with ``server.log`` in the data folder of ``settings``, made absolute
    against the folder setup runs in where it is relative."""
    pythonw = windowed_python(system)
    data = settings.data_dir
    if not PureWindowsPath(data).is_absolute():
        data = data.absolute()
    log = PureWindowsPath(data) / _LOG
    return [str(pythonw), "-m", "fairband", "serve", "--log-file", str(log)]


def run_value(words: Sequence[str]) -> str:
    """``words`` as one Windows command line, as ``subprocess.list2cmdline`` writes it: a word that
    holds a space or a tab, and an empty word, in double quotes, and a double quote escaped with a
    backslash. ``NotAvailable`` where the line is longer than ``RUN_LIMIT`` characters."""
    value = subprocess.list2cmdline(words)
    if len(value) > RUN_LIMIT:
        raise NotAvailable(
            f"The command that starts Fairband is {len(value)} characters long, past the "
            f"{RUN_LIMIT} a value of the Run key holds, so {_CANNOT_REGISTER}."
        )
    return value


class WindowsRun(StartAtLogin):
    """The start at login as the value ``Fairband`` of the user's Run key ``key``. ``spawn``
    starts a command apart from setup; ``serving`` answers whether a server answers on the
    port."""

    def __init__(
        self,
        system: System,
        key: RunKey,
        spawn: Callable[[Sequence[str]], None],
        serving: Callable[[], bool],
    ) -> None:
        self._system = system
        self._key = key
        self._spawn = spawn
        self._serving = serving

    def registered(self) -> bool:
        """The Run key holds the value ``Fairband``."""
        return self._key.get(RUN_NAME) is not None

    def register(self, settings: Settings) -> list[str]:
        """Make the command and its value, put it under ``Fairband`` over any value there, then
        start that command where no server answers. A command that cannot be made raises
        ``NotAvailable`` before anything is put. Where setup's environment names a folder of
        Fairband's, the last sentence says to set those variables for the account too."""
        words = launch_command(self._system, settings)
        self._key.put(RUN_NAME, run_value(words))
        self._start(words)
        registered = (
            f"Fairband will start when you log on to Windows: the value {RUN_NAME} of your Run key "
            f"starts its server with {self._shown(words[0])}, which opens no console window."
        )
        said = [registered, f"The server writes its log to {_printable(words[-1])}.", _TURN_OFF]
        named = [name for name in _FOLDER_VARIABLES if self._system.environ.get(name)]
        if named:
            said.append(
                "Windows starts Fairband at logon with your account's own variables: set "
                f"{' and '.join(named)} there too (Settings, 'Edit environment variables for your "
                "account'), or the server will open another store."
            )
        return said

    def restart(self) -> None:
        """Start the command of the system's own settings where no server answers; where one
        does, nothing, since Windows gives no way to stop it."""
        settings = load_settings(env=self._system.environ, home=self._system.home)
        self._start(launch_command(self._system, settings))

    def serves(self) -> bool:
        """Always false: no server answering on the port is known to be this registration's."""
        return False

    def remove(self) -> list[str]:
        """Delete the value; a server that runs is left running. Where no value is there, the
        answer says so and nothing else is done."""
        if not self._key.delete(RUN_NAME):
            return [_NOT_SET]
        return [_REMOVED, _LEFT_RUNNING]

    def _start(self, words: Sequence[str]) -> None:
        if not self._serving():
            self._spawn(words)

    def _shown(self, program: str) -> str:
        """``program``, a Windows path, from ``~`` where it lies in the home folder, so a sentence
        always prints it."""
        path, home = PureWindowsPath(program), PureWindowsPath(self._system.home)
        shown = f"~\\{path.relative_to(home)}" if path.is_relative_to(home) else str(path)
        return _printable(shown)


def _printable(text: str) -> str:
    """``text`` with a character that is no UTF-8 written as its escape, so a sentence always
    prints."""
    return text.encode("utf-8", "backslashreplace").decode("utf-8")


if sys.platform == "win32":
    import winreg

    _RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def _not_available(what: str, act: str, fault: Exception) -> NotAvailable:
        """``NotAvailable`` with the sentence that ``what`` could not be ``act`` and the class of
        ``fault``, never its words."""
        return NotAvailable(f"{what} could not be {act} ({type(fault).__name__}).")

    def _open_run_key(access: int) -> winreg.HKEYType:
        """The user's Run key, opened for ``access``."""
        return winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, access)

    class WinregRunKey:
        """The user's Run key through ``winreg``: a value is put as ``REG_SZ``, a string that
        Windows reads as it stands, in the key opened with ``CreateKeyEx``, which makes it where a
        profile has none yet. ``get`` answers ``None`` and ``delete`` false where the value, or
        the key, is not there."""

        def get(self, name: str) -> str | None:
            try:
                with _open_run_key(winreg.KEY_READ) as key:
                    value, _ = winreg.QueryValueEx(key, name)
            except FileNotFoundError:
                return None
            except OSError as fault:
                raise _not_available(f"The value {name} of your Run key", "read", fault) from None
            return str(value)

        def put(self, name: str, command: str) -> None:
            try:
                with winreg.CreateKeyEx(
                    winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
                ) as key:
                    winreg.SetValueEx(key, name, 0, winreg.REG_SZ, command)
            except (OSError, ValueError) as fault:
                raise _not_available(
                    f"The value {name} of your Run key", "written", fault
                ) from None

        def delete(self, name: str) -> bool:
            try:
                with _open_run_key(winreg.KEY_SET_VALUE) as key:
                    winreg.DeleteValue(key, name)
            except FileNotFoundError:
                return False
            except OSError as fault:
                raise _not_available(
                    f"The value {name} of your Run key", "deleted", fault
                ) from None
            return True

    _DETACHED = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP

    def _popen(words: Sequence[str], flags: int) -> None:
        """Start ``words`` with the creation ``flags``, its three streams closed, no handle
        inherited."""
        subprocess.Popen(
            list(words),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
            close_fds=True,
        )

    def spawn_detached(words: Sequence[str]) -> None:
        """Start ``words`` apart from this process, so the server outlives setup: detached from
        its console, in a process group of its own, out of any job setup runs in; where the job
        refuses the breakaway with a permission fault, once more inside it."""
        try:
            try:
                _popen(words, _DETACHED | subprocess.CREATE_BREAKAWAY_FROM_JOB)
            except PermissionError:
                _popen(words, _DETACHED)
        except (OSError, ValueError) as fault:
            raise _not_available("Fairband's server", "started", fault) from None
