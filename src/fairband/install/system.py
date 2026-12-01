"""The install's view of the system (spec 2026-11-27 automatic refresh, 4.7): the one object
through which every act of ``fairband setup`` on the machine goes, so that a test gives a double
and no test acts on the real machine.

``System`` holds the platform, the environment, the home folder, the interpreter that runs setup,
the runner of a program and the program finder. ``this_system`` answers the real ones: it is the
one place that reads ``sys.platform``, ``os.environ``, ``platform.release()``, the home and this
interpreter, and its runner the one that starts a program.

``detect`` tells the platform from three facts: ``sys.platform``, the environment and the
kernel's release. WSL sets ``WSL_DISTRO_NAME`` in the environment of its programs, and its kernel
names Microsoft in its release (``microsoft`` in WSL2, ``Microsoft`` in WSL1).

The runner runs a list of words with no shell, its input closed, in the folder given or in this
process's own, and answers its exit code with its standard output and standard error together as
text. It waits for the program's exit, not for its output to close: the output goes to a temporary
file, not a pipe, so a program it leaves running does not hold the run until the limit. After
``RUN_LIMIT_S`` seconds the program is killed. The run never raises: a program that is not found
is code 127, and that alone; no word, a word that holds a NUL, a working folder that is no folder
(checked before the run) and a program that cannot start are 126; a program killed at the limit is
124 with its output so far. The output reads as UTF-16 where it starts with a UTF-16 byte order
mark, or as UTF-16-LE where its first bytes hold two NUL bytes or more at odd offsets and fewer at
even ones, as the UTF-16-LE with no mark that ``wsl.exe`` and ``cmd.exe /u`` write does; else as
UTF-8, so a NUL alone in UTF-8 stays UTF-8. A byte that does not decode is read as the replacement
character, and no byte is dropped.
"""

import codecs
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Literal, Protocol

Platform = Literal["linux", "wsl", "windows", "other"]

RUN_LIMIT_S = 30.0
# The first bytes of an output whose NUL bytes tell UTF-16-LE with no mark.
_SNIFF_BYTES = 64
# The least NUL bytes at odd offsets that tell it: one alone may be a NUL in UTF-8.
_LEAST_ODD_NULS = 2


@dataclass(frozen=True)
class Ran:
    """How a program ended: its exit code, 127 where the program is not found, and its standard
    output and standard error together."""

    code: int
    out: str


class RunKey(Protocol):
    """The user's Run key of Windows: a value by name, each a command that starts at logon."""

    def get(self, name: str) -> str | None: ...
    def put(self, name: str, command: str) -> None: ...
    def delete(self, name: str) -> bool: ...


@dataclass(frozen=True)
class System:
    """What setup reaches on the machine. ``run`` runs a list of words, the second argument the
    folder it runs in or ``None``, and never raises; ``which`` answers a program's path, or
    ``None`` where it finds none; ``python`` is the interpreter that runs setup."""

    platform: Platform
    environ: Mapping[str, str]
    home: Path
    python: Path
    run: Callable[[Sequence[str], Path | None], Ran]
    which: Callable[[str], str | None]


def detect(sys_platform: str, environ: Mapping[str, str], release: str) -> Platform:
    """``"windows"`` for ``win32``; for ``linux``, ``"wsl"`` where ``WSL_DISTRO_NAME`` is set or
    the kernel's ``release`` holds ``microsoft`` in any case, else ``"linux"``; ``"other"`` for
    any other system."""
    if sys_platform == "win32":
        return "windows"
    if sys_platform == "linux":
        wsl = bool(environ.get("WSL_DISTRO_NAME")) or "microsoft" in release.lower()
        return "wsl" if wsl else "linux"
    return "other"


def this_system() -> System:
    """The system setup runs on: its platform, ``os.environ``, the home folder, this interpreter,
    the runner of the module's text and ``shutil.which``."""
    return System(
        platform=detect(sys.platform, os.environ, platform.release()),
        environ=os.environ,
        home=Path.home(),
        python=Path(sys.executable),
        run=_run,
        which=shutil.which,
    )


def _run(words: Sequence[str], cwd: Path | None) -> Ran:
    """Run ``words`` as the module's text says, and answer how the program ended."""
    if not words or (cwd is not None and not cwd.is_dir()):
        return Ran(126, "")
    with tempfile.TemporaryFile() as output:
        try:
            ended = subprocess.run(
                list(words),
                shell=False,
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=subprocess.STDOUT,
                timeout=RUN_LIMIT_S,
                check=False,
            )
        except FileNotFoundError:
            return Ran(127, "")
        except subprocess.TimeoutExpired:
            return Ran(124, _text(output))
        except (OSError, ValueError):
            return Ran(126, "")
        return Ran(ended.returncode, _text(output))


def _text(output: IO[bytes]) -> str:
    """The whole of ``output`` as text, as ``_decoded`` reads it."""
    output.seek(0)
    return _decoded(output.read())


def _decoded(data: bytes) -> str:
    """``data`` as UTF-16 where it starts with a UTF-16 byte order mark, or as UTF-16-LE where its
    first ``_SNIFF_BYTES`` bytes hold two NUL bytes or more at odd offsets and fewer at even ones,
    as UTF-16-LE with no mark does where most letters are Latin (a letter whose low byte is zero,
    as U+4E00, puts its NUL at an even offset); else as UTF-8. A byte that does not decode is read
    as the replacement character."""
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16", errors="replace")
    head = data[:_SNIFF_BYTES]
    odd, even = head[1::2].count(b"\0"), head[0::2].count(b"\0")
    if odd >= _LEAST_ODD_NULS and odd > even:
        return data.decode("utf-16-le", errors="replace")
    return data.decode("utf-8", errors="replace")
