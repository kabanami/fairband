"""The install's double of the machine (spec 2026-11-27 automatic refresh, 4.7), which the install
tests share: ``Machine`` builds a ``System`` over a temporary home the test gives, runs no program
and reads nothing of the real machine.

A test sets the plain attributes, then asks ``system()`` for the ``System`` that the code under
test acts through and ``settings()`` for the folders that ``load_settings`` finds on the same
environment and home:

- ``platform``, ``environ`` and ``python``: the system's platform, its environment and the
  interpreter that runs setup. The machine is a Linux one with an empty environment by default.
- ``ran``: the words of every run, in order; ``ran_in``: the working folder of each, ``None``
  where none was given, in the same order.
- ``answers``: what a program answers, by its first words: one ``Ran``, or a list of one or more
  played in order, the last one repeated (the list is used up as it is played). The longest
  first words that match answer; a program with no answer answers ``Ran(0, "")`` where it is
  found (but for ``reg.exe`` and ``wslpath`` of the WSL form, played as below) and
  ``Ran(127, "")`` where it is not. By default a user session of systemd runs.
- ``found``: the programs ``which`` finds, each name to the path it answers; a run finds its
  program by the name or by that path. ``systemctl`` by default.
- ``run_key``: the user's Run key, in memory (``MemoryRunKey``).
- ``spawned``: the words of every server started apart from setup, in order; ``serving``: whether
  a server answers on the port. A test hands ``spawned.append`` and ``lambda: machine.serving`` to
  the code that takes them.
- ``windows(python, pythonw)``: makes the machine a Windows one whose interpreter is ``python``, a
  Windows path as text that the code reads as a Windows path on any system, with ``pythonw.exe``
  beside it, found by ``which`` under its whole path, or not.
- ``wsl(distribution, version_output, wslconfig, without)``: makes the machine a WSL one, its
  distribution named in ``WSL_DISTRO_NAME``. Drive C: lies in ``mnt/c`` of the temporary home:
  ``wslpath -u`` turns any path of a drive into its place there, and ``cmd.exe /d /u /c echo``
  names ``%USERPROFILE%`` ``C:\\Users\\Owner`` (``profile``) and ``%ProgramFiles%``
  ``C:\\Program Files``, where ``WSL\\wslg.exe`` stands (``wslg``). ``id -un`` prints the user's
  name ``ana`` (``USER``), so linger has a user to name. ``wsl.exe --version`` prints
  ``version_output``; ``.wslconfig`` in the profile folder holds ``wslconfig`` as UTF-8 bytes, its
  line ends kept, where one is given. ``reg.exe query``, ``add ... /f`` and ``delete ... /f`` of a
  value of the Run key act on ``run_key`` and print and end as ``reg.exe`` does. ``without`` names
  the program, or the programs, that are not there: ``reg.exe``, ``wslg.exe``, ``cmd.exe``,
  ``wsl.exe`` or ``loginctl``. ``wslconfig_text()`` reads ``.wslconfig`` back as text, its line
  ends as they are.
"""

import re
from collections.abc import Sequence
from pathlib import Path, PureWindowsPath

from fairband.config import Settings, load_settings
from fairband.install.system import Platform, Ran, System

# What ``wsl.exe --version`` of WSL 2.6.1 prints, read as text.
WSL_VERSION_OUTPUT = (
    "WSL version: 2.6.1.0\nKernel version: 6.6.87.2-1\nWSLg version: 1.0.66\nWindows version: "
    "10.0.26100.4652\n"
)
# The user's name ``id -un`` prints on the WSL form.
USER = "ana"
# The Run key as ``reg.exe`` is given it, and as its query prints it.
_REG_RUN_KEY = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
_REG_RUN_KEY_PRINTED = r"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run"
_REG_DONE = "The operation completed successfully.\r\n"
_REG_NONE = "ERROR: The system was unable to find the specified registry key or value.\r\n"
_REG_SYNTAX = "ERROR: Invalid syntax.\r\n"
# The programs of the WSL form, each with the path ``which`` answers.
_WSL_PROGRAMS = {
    "reg.exe": "/mnt/c/WINDOWS/system32/reg.exe",
    "cmd.exe": "/mnt/c/WINDOWS/system32/cmd.exe",
    "wsl.exe": "/mnt/c/Program Files/WSL/wsl.exe",
    "loginctl": "/usr/bin/loginctl",
    "wslpath": "/usr/bin/wslpath",
}


class MemoryRunKey:
    """The user's Run key in memory: ``values`` maps each name to its command."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    def get(self, name: str) -> str | None:
        return self.values.get(name)

    def put(self, name: str, command: str) -> None:
        self.values[name] = command

    def delete(self, name: str) -> bool:
        return self.values.pop(name, None) is not None


class Machine:
    """A machine over the temporary home ``home``, which the test makes. See the module's text for
    each attribute."""

    def __init__(self, home: Path) -> None:
        self.home = home
        self.platform: Platform = "linux"
        self.environ: dict[str, str] = {}
        self.python = home / "fairband" / ".venv" / "bin" / "python"
        self.ran: list[list[str]] = []
        self.ran_in: list[Path | None] = []
        self.answers: dict[tuple[str, ...], Ran | list[Ran]] = {
            ("systemctl", "--user", "is-system-running"): Ran(0, "running\n"),
        }
        self.found: dict[str, str] = {"systemctl": "/usr/bin/systemctl"}
        self.run_key = MemoryRunKey()
        self.spawned: list[Sequence[str]] = []
        self.serving = False
        # The WSL form's Windows profile folder and wslg.exe, as their Linux paths.
        self.profile = home / "mnt" / "c" / "Users" / "Owner"
        self.wslg = home / "mnt" / "c" / "Program Files" / "WSL" / "wslg.exe"

    def windows(
        self,
        python: str = r"C:\Users\Owner\fairband\.venv\Scripts\python.exe",
        pythonw: bool = True,
    ) -> None:
        """Make this a Windows machine whose interpreter is ``python``, with ``pythonw.exe`` beside
        it where ``pythonw`` is true: ``which`` finds it by its whole path then, as
        ``shutil.which`` finds a program given by its path where it stands there."""
        self.platform = "windows"
        self.python = Path(python)
        beside = str(PureWindowsPath(python).with_name("pythonw.exe"))
        if pythonw:
            self.found[beside] = beside
        else:
            self.found.pop(beside, None)

    def wsl(
        self,
        distribution: str = "Ubuntu",
        version_output: str = WSL_VERSION_OUTPUT,
        wslconfig: str | None = None,
        without: str | tuple[str, ...] = (),
    ) -> None:
        """Make this a WSL machine whose distribution is ``distribution``, as the module's text
        says; ``without`` names the program, or the programs, that are not there."""
        missing = {without} if isinstance(without, str) else set(without)
        self.platform = "wsl"
        self.environ["WSL_DISTRO_NAME"] = distribution
        self.profile.mkdir(parents=True, exist_ok=True)
        if wslconfig is not None:
            (self.profile / ".wslconfig").write_bytes(wslconfig.encode("utf-8"))
        if "wslg.exe" not in missing:
            self.wslg.parent.mkdir(parents=True, exist_ok=True)
            self.wslg.write_bytes(b"")
        for program, path in _WSL_PROGRAMS.items():
            if program not in missing:
                self.found[program] = path
        if "cmd.exe" not in missing:
            echo = ("cmd.exe", "/d", "/u", "/c", "echo")
            self.answers[(*echo, "%USERPROFILE%")] = Ran(0, "C:\\Users\\Owner\r\n")
            self.answers[(*echo, "%ProgramFiles%")] = Ran(0, "C:\\Program Files\r\n")
        if "wsl.exe" not in missing:
            self.answers[("wsl.exe", "--version")] = Ran(0, version_output)
        self.answers[("id", "-un")] = Ran(0, f"{USER}\n")

    def wslconfig_text(self) -> str:
        """``.wslconfig`` in the WSL form's profile folder, as text, its line ends as they are."""
        return (self.profile / ".wslconfig").read_bytes().decode("utf-8")

    def system(self) -> System:
        """The system of the attributes as they are now; its environment is a copy."""
        return System(
            platform=self.platform,
            environ=dict(self.environ),
            home=self.home,
            python=self.python,
            run=self.run,
            which=self.which,
        )

    def settings(self) -> Settings:
        """The folders ``load_settings`` finds on this machine's environment and home."""
        return load_settings(env=self.environ, home=self.home)

    def run(self, words: Sequence[str], cwd: Path | None) -> Ran:
        """Keep ``words`` in ``ran`` and ``cwd`` in ``ran_in``, and answer by the longest first
        words in ``answers``, else by ``found``: ``reg.exe`` and ``wslpath`` found by their names
        are played as the module's text says, any other program found answers ``Ran(0, "")``."""
        self.ran.append(list(words))
        self.ran_in.append(cwd)
        for length in range(len(words), 0, -1):
            answer = self.answers.get(tuple(words[:length]))
            if isinstance(answer, list):
                return answer.pop(0) if len(answer) > 1 else answer[0]
            if answer is not None:
                return answer
        found = bool(words) and (words[0] in self.found or words[0] in self.found.values())
        if not found:
            return Ran(127, "")
        if words[0] == "reg.exe":
            return self._reg(list(words))
        if words[0] == "wslpath":
            return self._wslpath(list(words))
        return Ran(0, "")

    def which(self, program: str) -> str | None:
        """The path ``found`` gives ``program``; ``None`` where it is not found."""
        return self.found.get(program)

    def _reg(self, words: list[str]) -> Ran:
        """``reg.exe query``, ``add`` and ``delete`` of a value of the Run key, on ``run_key``;
        any other form of the words is the syntax error ``reg.exe`` ends with."""
        if len(words) < 5 or words[2] != _REG_RUN_KEY or words[3] != "/v":
            return Ran(1, _REG_SYNTAX)
        act, name, rest = words[1], words[4], words[5:]
        if act == "query" and not rest:
            value = self.run_key.get(name)
            if value is None:
                return Ran(1, _REG_NONE)
            return Ran(0, f"\r\n{_REG_RUN_KEY_PRINTED}\r\n    {name}    REG_SZ    {value}\r\n\r\n")
        if (
            act == "add"
            and len(rest) == 5
            and rest[:3] == ["/t", "REG_SZ", "/d"]
            and rest[4] == "/f"
        ):
            self.run_key.put(name, rest[3])
            return Ran(0, _REG_DONE)
        if act == "delete" and rest == ["/f"]:
            return Ran(0, _REG_DONE) if self.run_key.delete(name) else Ran(1, _REG_NONE)
        return Ran(1, _REG_SYNTAX)

    def _wslpath(self, words: list[str]) -> Ran:
        """``wslpath -u`` of a path of a drive: its place in ``mnt`` of the temporary home."""
        windows = PureWindowsPath(words[2]) if len(words) == 3 and words[1] == "-u" else None
        if windows is None or not re.fullmatch(r"[A-Za-z]:", windows.drive) or not windows.root:
            return Ran(1, f"wslpath: {words[-1]}: Invalid argument\n")
        linux = self.home.joinpath("mnt", windows.drive[0].lower(), *windows.parts[1:])
        return Ran(0, f"{linux}\n")
