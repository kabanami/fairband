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
  found and ``Ran(127, "")`` where it is not. By default a user session of systemd runs.
- ``found``: the programs ``which`` finds, each name to the path it answers; a run finds its
  program by the name or by that path. ``systemctl`` by default.
- ``run_key``: the user's Run key, in memory (``MemoryRunKey``).
- ``spawned``: the words of every server started apart from setup, in order; ``serving``: whether
  a server answers on the port. A test hands ``spawned.append`` and ``lambda: machine.serving`` to
  the code that takes them.
- ``windows(python, pythonw)``: makes the machine a Windows one whose interpreter is ``python``, a
  Windows path as text that the code reads as a Windows path on any system, with ``pythonw.exe``
  beside it, found by ``which`` under its whole path, or not.
"""

from collections.abc import Sequence
from pathlib import Path, PureWindowsPath

from fairband.config import Settings, load_settings
from fairband.install.system import Platform, Ran, System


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
        words in ``answers``, else by ``found``."""
        self.ran.append(list(words))
        self.ran_in.append(cwd)
        for length in range(len(words), 0, -1):
            answer = self.answers.get(tuple(words[:length]))
            if isinstance(answer, list):
                return answer.pop(0) if len(answer) > 1 else answer[0]
            if answer is not None:
                return answer
        found = bool(words) and (words[0] in self.found or words[0] in self.found.values())
        return Ran(0, "") if found else Ran(127, "")

    def which(self, program: str) -> str | None:
        """The path ``found`` gives ``program``; ``None`` where it is not found."""
        return self.found.get(program)
