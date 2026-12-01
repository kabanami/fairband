"""The install's double of the machine (spec 2026-11-27 automatic refresh, 4.7), which the install
tests share: ``Machine`` builds a ``System`` over a temporary home the test gives, runs no program
and reads nothing of the real machine.

A test sets the plain attributes, then asks ``system()`` for the ``System`` that the code under
test acts through and ``settings()`` for the folders that ``load_settings`` finds on the same
environment and home:

- ``platform``, ``environ`` and ``python``: the system's platform, its environment and the
  interpreter that runs setup. The machine is a Linux one with an empty environment by default.
- ``ran``: every list of words run, in order.
- ``answers``: what a program answers, by its first words. The longest first words that match
  answer; a program with no answer answers ``Ran(0, "")`` where it is in ``found`` and
  ``Ran(127, "")`` where it is not. By default a user session of systemd runs.
- ``found``: the programs ``which`` finds; ``systemctl`` by default.
- ``run_key``: the user's Run key, in memory (``MemoryRunKey``).
"""

from collections.abc import Sequence
from pathlib import Path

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
        self.answers: dict[tuple[str, ...], Ran] = {
            ("systemctl", "--user", "is-system-running"): Ran(0, "running\n"),
        }
        self.found: set[str] = {"systemctl"}
        self.run_key = MemoryRunKey()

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
        """Keep ``words`` in ``ran`` and answer by the longest first words in ``answers``, else by
        ``found``."""
        self.ran.append(list(words))
        for length in range(len(words), 0, -1):
            answer = self.answers.get(tuple(words[:length]))
            if answer is not None:
                return answer
        return Ran(0, "") if words and words[0] in self.found else Ran(127, "")

    def which(self, program: str) -> str | None:
        """``/usr/bin/`` and ``program`` where it is in ``found``; ``None`` where it is not."""
        return f"/usr/bin/{program}" if program in self.found else None
