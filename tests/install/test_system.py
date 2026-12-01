"""The install's view of the system (spec 2026-11-27 automatic refresh, 4.7): the platform told
from three facts, the platform of the machine the tests run on, the runner every act on the
machine goes through, and the double of the machine that the install's tests share. The runner's
tests run this Python alone, so no test starts another program, and no test reads the real
environment."""

import codecs
import sys
import time
from pathlib import Path

import pytest
from support.install import Machine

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


@pytest.mark.parametrize(
    "words",
    [[], [sys.executable, "-c", "pass", "a\0b"]],
    ids=["no-word", "nul-in-a-word"],
)
def test_no_word_or_a_word_that_holds_a_nul_is_126(words: list[str]) -> None:
    assert _run(words, None) == Ran(126, "")


def test_a_working_folder_that_is_no_folder_is_126_not_127(tmp_path: Path) -> None:
    # 127 means the program alone: a missing folder, or a file, is no program not found.
    (tmp_path / "a-file").write_text("", encoding="utf-8")
    for folder in (tmp_path / "missing", tmp_path / "a-file"):
        assert _run([sys.executable, "-c", "pass"], folder) == Ran(126, "")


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


@pytest.mark.parametrize(
    ("written", "read"),
    [
        # wsl.exe writes UTF-16-LE with no mark.
        ("WSL version: 2.6.1.0\r\n".encode("utf-16-le"), "WSL version: 2.6.1.0\r\n"),
        ("C:\\Users\\Zoé\\Жанна\r\n".encode("utf-16-le"), "C:\\Users\\Zoé\\Жанна\r\n"),
        (codecs.BOM_UTF16_LE + "marked é".encode("utf-16-le"), "marked é"),
        (codecs.BOM_UTF16_BE + "marked é".encode("utf-16-be"), "marked é"),
        ("plain é Жанна\n".encode(), "plain é Жанна\n"),
        # A NUL at an even offset: no UTF-16 of this form, so UTF-8, and no NUL dropped.
        (b"\x00\xffa\x00", "\x00\ufffda\x00"),
    ],
    ids=["wsl-exe", "utf-16-le-beyond-latin-1", "le-mark", "be-mark", "utf-8", "neither"],
)
def test_the_output_reads_as_utf_16_where_it_is_and_else_as_utf_8(
    written: bytes, read: str
) -> None:
    script = f"import sys; sys.stdout.buffer.write({written!r})"
    assert _run([sys.executable, "-c", script], None) == Ran(0, read)


@pytest.mark.parametrize(
    ("written", "read"),
    [
        # Each of the two letters, U+4E00 and U+5000, puts a NUL at an even offset; the eleven
        # NULs of the other letters, at odd offsets, outnumber them.
        ("C:\\Users\\\u4e00\u5000\r\n".encode("utf-16-le"), "C:\\Users\\\u4e00\u5000\r\n"),
        ("plain é Жанна\n".encode(), "plain é Жанна\n"),
        # One NUL in UTF-8, at an even offset and at an odd one: no UTF-16, and the NUL is kept.
        ("é\0x\n".encode(), "é\0x\n"),
        ("a\0é\n".encode(), "a\0é\n"),
        # Bytes of every value, their NUL at an even offset and at an odd one.
        (bytes(range(256)), bytes(range(256)).decode("utf-8", errors="replace")),
        (b"x" + bytes(range(256)), (b"x" + bytes(range(256))).decode("utf-8", errors="replace")),
    ],
    ids=[
        "letters-whose-low-byte-is-zero",
        "plain-utf-8",
        "one-nul-at-an-even-offset",
        "one-nul-at-an-odd-offset",
        "every-byte-nul-even",
        "every-byte-nul-odd",
    ],
)
def test_utf_16_is_told_by_its_nul_bytes_at_odd_offsets_outnumbering_those_at_even_ones(
    written: bytes, read: str
) -> None:
    script = f"import sys; sys.stdout.buffer.write({written!r})"
    assert _run([sys.executable, "-c", script], None) == Ran(0, read)


# The double of the machine, which the install's tests share.


def test_the_double_keeps_each_run_s_words_and_working_folder(tmp_path: Path) -> None:
    machine = Machine(tmp_path)
    machine.run(["systemctl", "--user", "daemon-reload"], None)
    machine.run(["cmd.exe", "/c", "echo"], tmp_path)
    assert machine.ran == [["systemctl", "--user", "daemon-reload"], ["cmd.exe", "/c", "echo"]]
    assert machine.ran_in == [None, tmp_path]


def test_the_double_plays_a_list_of_answers_in_order_and_repeats_the_last(
    tmp_path: Path,
) -> None:
    machine = Machine(tmp_path)
    machine.answers[("systemctl", "--user", "is-active")] = [
        Ran(3, "activating\n"),
        Ran(0, "active\n"),
    ]
    words = ["systemctl", "--user", "is-active", "fairband.service"]
    played = [machine.run(words, None).out for _ in range(3)]
    assert played == ["activating\n", "active\n", "active\n"]


def test_the_double_finds_a_program_by_its_name_and_runs_it_by_name_or_path(
    tmp_path: Path,
) -> None:
    machine = Machine(tmp_path)
    assert machine.which("systemctl") == "/usr/bin/systemctl"
    machine.found["wsl.exe"] = "/mnt/c/Windows/System32/wsl.exe"
    assert machine.which("wsl.exe") == "/mnt/c/Windows/System32/wsl.exe"
    assert machine.which("schtasks.exe") is None
    assert machine.run(["wsl.exe", "--version"], None) == Ran(0, "")
    assert machine.run(["/mnt/c/Windows/System32/wsl.exe"], None) == Ran(0, "")
    assert machine.run(["schtasks.exe"], None) == Ran(127, "")
