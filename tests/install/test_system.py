"""The install's view of the system (spec 2026-11-27 automatic refresh, 4.7): the platform told
from three facts, the platform of the machine the tests run on, and the runner every act on the
machine goes through. The runner's tests run this Python alone, so no test starts another
program, and no test reads the real environment."""

import sys
import time
from pathlib import Path

import pytest

from fairband.install.system import Platform, Ran, _run, detect, this_system


@pytest.mark.parametrize(
    ("sys_platform", "environ", "release", "expected"),
    [
        ("win32", {}, "", "windows"),
        ("linux", {"WSL_DISTRO_NAME": "Ubuntu"}, "", "wsl"),
        ("linux", {}, "6.6.87.2-microsoft-standard-WSL2", "wsl"),
        ("linux", {}, "4.4.0-19041-Microsoft", "wsl"),  # WSL1 writes the word with a capital
        ("linux", {}, "6.8.0", "linux"),
        ("darwin", {}, "", "other"),
    ],
)
def test_the_platform_is_told_from_three_facts(
    sys_platform: str, environ: dict[str, str], release: str, expected: Platform
) -> None:
    assert detect(sys_platform, environ, release) == expected


def test_this_system_is_of_the_platform_the_tests_run_on() -> None:
    expected = {"win32": {"windows"}, "linux": {"linux", "wsl"}}.get(sys.platform, {"other"})
    assert this_system().platform in expected


# The runner of ``this_system``, on this Python alone.


def test_the_runner_answers_the_exit_code_and_both_outputs_together() -> None:
    script = (
        "import sys; sys.stdout.write('out'); sys.stdout.flush(); "
        "sys.stderr.write('fault'); sys.exit(3)"
    )
    assert _run([sys.executable, "-c", script], None) == Ran(3, "outfault")


def test_the_runner_passes_each_word_whole_with_no_shell() -> None:
    script = "import sys; sys.stdout.write(repr(sys.argv[1:]))"
    words = [sys.executable, "-c", script, "$HOME; echo x", "two words", "'q'"]
    assert _run(words, None) == Ran(0, repr(["$HOME; echo x", "two words", "'q'"]))


def test_the_runner_runs_in_the_folder_it_is_given(tmp_path: Path) -> None:
    assert _run([sys.executable, "-c", "open('here', 'w').close()"], tmp_path) == Ran(0, "")
    assert (tmp_path / "here").is_file()


def test_a_program_that_is_not_found_is_127() -> None:
    assert _run(["fairband-no-such-program"], None) == Ran(127, "")


def test_a_run_past_the_limit_is_124_with_its_output_so_far(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The limit, shortened so the test does not wait 30 seconds, is read at each run.
    monkeypatch.setattr("fairband.install.system.RUN_LIMIT_S", 2.0)
    script = "import sys, time; sys.stdout.write('begun'); sys.stdout.flush(); time.sleep(30)"
    assert _run([sys.executable, "-c", script], None) == Ran(124, "begun")


def test_the_runner_answers_at_the_programs_exit_not_its_outputs_end() -> None:
    # The child starts a grandchild that inherits its output and sleeps 5 seconds, then writes
    # and exits at once, as a program may leave another running. The run answers at the child's
    # exit, not when the grandchild lets go of the output; the grandchild ends by itself.
    sleeper = "import time; time.sleep(5)"
    script = (
        "import os, subprocess, sys; "
        f"subprocess.Popen([sys.executable, '-c', {sleeper!r}]); "
        "sys.stdout.write('started'); sys.stdout.flush(); os._exit(0)"
    )
    started = time.monotonic()
    assert _run([sys.executable, "-c", script], None) == Ran(0, "started")
    assert time.monotonic() - started < 3


def test_bytes_that_are_not_utf_8_are_replaced_and_nul_bytes_dropped() -> None:
    # A Windows program may write UTF-16: with its NUL bytes dropped, its text reads.
    script = r"import sys; sys.stdout.buffer.write(b'a\xffb ' + 'ok'.encode('utf-16-le'))"
    assert _run([sys.executable, "-c", script], None) == Ran(0, "a�b ok")
