"""The start at login on WSL2 (spec 2026-11-27 automatic refresh, 4.7): the version of WSL, the
Windows places asked through ``cmd.exe`` and ``wslpath``, the merge of ``instanceIdleTimeout=-1``
into ``.wslconfig``, the Run key through ``reg.exe``, and the registration's register, restart,
serves and remove. Each test goes through the double ``Machine`` in its WSL form, whose drive C:
lies in the temporary home and whose ``reg.exe`` acts on a Run key in memory: no test runs a
program, Windows' or Linux's, or reads or writes the real ``.wslconfig``."""

import codecs
import os
import shlex
from pathlib import Path

import pytest
from support.install import Machine

from fairband.install.login import NotAvailable
from fairband.install.system import Ran
from fairband.install.systemd import unit_path
from fairband.install.wsl import (
    IDLE_LINE,
    RegExeRunKey,
    WslStart,
    windows_path,
    with_idle_off,
    wsl_version,
    wslconfig_path,
)

FOUNDERS = (
    "[wsl2]\r\nmemory=20GB\r\nswap=16GB\r\n\r\n[experimental]\r\nautoMemoryReclaim=gradual\r\n"
)
RUN = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
# wslg.exe knows --shell-type none, its exec mode, and not --exec, a word of wsl.exe alone.
WSLG_VALUE = '"C:\\Program Files\\WSL\\wslg.exe" -d Ubuntu --shell-type none -- /bin/true'
WSL_EXE_VALUE = "wsl.exe -d Ubuntu --exec /bin/true"
# cmd.exe with /d, so the user's AutoRun does not run.
ECHO_PROFILE = ("cmd.exe", "/d", "/u", "/c", "echo", "%USERPROFILE%")
ECHO_PROGRAM_FILES = ("cmd.exe", "/d", "/u", "/c", "echo", "%ProgramFiles%")
QUESTION = (
    "WSL stops this distribution, and Fairband in it, soon after its last terminal closes. This "
    "setting in {} keeps it running:\n\n    [general]\n    instanceIdleTimeout=-1\n\nThe change "
    "applies to every WSL distribution, at WSL's next full start. Make this change? [y/N]: "
)
# On WSL the unit's sentence says what it is, and the sentences after it when Fairband starts.
REGISTERED = (
    "The systemd user unit fairband.service is written, enabled and started, and starts Fairband's "
    "server with ~/fairband/.venv/bin/python."
)
LINGER = (
    "Linger is on for your user: systemd starts Fairband when this distribution starts, with no "
    "terminal open."
)
# Linger names the user `id -un` gives (the double's is ana): a WSL shell is in no logind session.
LINGER_FAILED = (
    "The command `loginctl enable-linger ana` ended with code 127, so linger was not turned on."
)
WITHOUT_LINGER = (
    "Without linger, Fairband starts only when a session of your user opens in this distribution, "
    "as a WSL terminal does, and stops when the last one closes."
)
LINGER_BY_HAND = (
    "To turn linger on by hand, run `loginctl enable-linger ana`, then run fairband setup again."
)
WRITTEN = (
    "{} now holds instanceIdleTimeout=-1 under [general], which WSL reads at its next full start: "
    "a restart of Windows, or `wsl --shutdown` in a Windows terminal, which closes every WSL "
    "window."
)
ALREADY = "{} already holds instanceIdleTimeout=-1 under [general]."
# The Run value, put where the line stands in .wslconfig: written now, or there already.
PUT_NOW = (
    "Windows will start the distribution Ubuntu, and Fairband in it, when you log on, from WSL's "
    "next full start (a restart of Windows): the value Fairband of your Run key runs `{}`."
)
PUT_THERE = (
    "Windows will start the distribution Ubuntu, and Fairband in it, when you log on: the value "
    "Fairband of your Run key runs `{}`."
)
# Where the line is not there, no Run value: the distribution would stop soon after logon.
NO_LOGON = [
    (
        "Fairband starts with this distribution, which is when a WSL terminal opens, and stops "
        "when its last terminal closes."
    ),
    (
        "To start it at the Windows logon with no terminal open, run fairband setup again and "
        "answer yes to the .wslconfig question."
    ),
]
DELETED = (
    "The value Fairband of your Run key is deleted, so Windows no longer starts the distribution "
    "at logon."
)
NOT_ASKED = (
    "The place of wslg.exe could not be asked, so the value names its usual one, "
    "C:\\Program Files\\WSL\\wslg.exe."
)
LEFT = "Linger and the line in .wslconfig are left as they are."


def yes(question: str) -> bool:
    return True


def wslconfig(machine: Machine) -> Path:
    return machine.profile / ".wslconfig"


# The merge of the line into .wslconfig.


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (None, "[general]\ninstanceIdleTimeout=-1\n"),
        (FOUNDERS, FOUNDERS + "\r\n[general]\r\ninstanceIdleTimeout=-1\r\n"),
        (
            "[general]\ninstanceIdleTimeout=15000\nx=1\n",
            "[general]\ninstanceIdleTimeout=-1\nx=1\n",
        ),
        ("[General]\nInstanceIdleTimeout = -1\n", None),
        (
            "[general]\nx=1\n[wsl2]\ninstanceIdleTimeout=5\n",
            "[general]\nx=1\ninstanceIdleTimeout=-1\n[wsl2]\ninstanceIdleTimeout=5\n",
        ),
        (
            "# a comment\n[wsl2]\nmemory=8GB",
            "# a comment\n[wsl2]\nmemory=8GB\n\n[general]\ninstanceIdleTimeout=-1\n",
        ),
    ],
)
def test_the_merge_keeps_every_other_line(before: str | None, after: str | None) -> None:
    assert with_idle_off(before) == after


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("", "[general]\ninstanceIdleTimeout=-1\n"),
        (
            "[general]\r\ninstanceIdleTimeout = 15000\r\nx=1\r\n",
            "[general]\r\ninstanceIdleTimeout=-1\r\nx=1\r\n",
        ),
        (
            "[general]\nx=1\n\n[wsl2]\nmemory=8GB\n",
            "[general]\nx=1\ninstanceIdleTimeout=-1\n\n[wsl2]\nmemory=8GB\n",
        ),
        (
            "[wsl2]\nmemory=8GB\n[general]",
            "[wsl2]\nmemory=8GB\n[general]\ninstanceIdleTimeout=-1\n",
        ),
        ("[wsl2]\nmemory=8GB\n\n", "[wsl2]\nmemory=8GB\n\n[general]\ninstanceIdleTimeout=-1\n"),
        (
            "instanceIdleTimeout=-1\n[ GENERAL ]\n# instanceIdleTimeout=-1\n",
            "instanceIdleTimeout=-1\n[ GENERAL ]\n# instanceIdleTimeout=-1\ninstanceIdleTimeout=-1\n",
        ),
        (
            "[general]\nx=1\n[wsl2]\n[general]\ninstanceIdleTimeout=0\n",
            "[general]\nx=1\n[wsl2]\n[general]\ninstanceIdleTimeout=-1\n",
        ),
        (
            "[general]\ninstanceIdleTimeout=-1\ninstanceIdleTimeout=60000\n",
            "[general]\ninstanceIdleTimeout=-1\ninstanceIdleTimeout=-1\n",
        ),
        ("[wsl2]\nmemory=8GB\n\n[GENERAL]\nx=1\nINSTANCEIDLETIMEOUT=-1\n", None),
    ],
    ids=[
        "an-empty-file-as-no-file",
        "a-value-replaced-in-place-keeps-the-crlf",
        "after-the-section-s-last-line-before-its-blank-lines",
        "a-general-that-ends-the-file-with-no-line-end",
        "a-file-that-ends-blank-takes-no-second-blank",
        "the-key-before-any-section-and-in-a-comment-is-not-general-s",
        "a-second-general-that-holds-the-key",
        "every-other-value-under-general-replaced",
        "already-there-in-another-case",
    ],
)
def test_the_merge_in_the_forms_wsl_reads(before: str, after: str | None) -> None:
    assert with_idle_off(before) == after


# The version of WSL and the Windows places.


@pytest.mark.parametrize(
    ("printed", "version"),
    [
        ("WSL version: 2.6.1.0\nKernel version: 6.6.87.2-1\n", (2, 6, 1)),
        (
            (
                "W\x00S\x00L\x00 \x00v\x00e\x00r\x00s\x00i\x00o\x00n\x00:\x00 \x002\x00.\x005\x00."
                "\x004\x00.\x000\x00"
            ),
            (2, 5, 4),
        ),
        ("", None),
    ],
)
def test_the_version_is_read_from_the_first_line(
    machine: Machine, printed: str, version: tuple[int, int, int] | None
) -> None:
    machine.wsl(version_output=printed)
    assert wsl_version(machine.system()) == version


@pytest.mark.parametrize(
    "printed",
    [
        "Copyright (c) Microsoft Corporation. All rights reserved.\r\n\r\nUsage: wsl.exe 1.2.3\r\n",
        "\ufeffWSL-Version: 2.6.1.0\r\n",
        "\r\n\r\nVersion de WSL : 2.6.1.0\r\n",
    ],
    ids=["an-old-wsl-s-help", "a-mark-and-german", "blank-lines-then-french"],
)
def test_the_version_is_the_first_line_s_whatever_the_language(
    machine: Machine, printed: str
) -> None:
    machine.wsl()
    machine.answers[("wsl.exe", "--version")] = Ran(255 if "Usage" in printed else 0, printed)
    expected = None if "Usage" in printed else (2, 6, 1)
    assert wsl_version(machine.system()) == expected
    assert machine.ran == [["wsl.exe", "--version"]]


def test_no_wsl_exe_is_no_version(machine: Machine) -> None:
    machine.wsl(without="wsl.exe")
    assert wsl_version(machine.system()) is None


def test_wslconfig_is_in_the_windows_profile_folder_asked_from_drive_c(machine: Machine) -> None:
    machine.wsl()
    assert wslconfig_path(machine.system()) == machine.profile / ".wslconfig"
    assert machine.ran == [list(ECHO_PROFILE), ["wslpath", "-u", "C:\\Users\\Owner"]]
    assert machine.ran_in == [Path("/mnt/c"), None]


def test_the_folder_is_the_last_line_cmd_exe_prints(machine: Machine) -> None:
    # Run from a Linux folder, cmd.exe first says that it takes no UNC path.
    machine.wsl()
    machine.answers[ECHO_PROFILE] = Ran(
        0,
        "'\\\\wsl.localhost\\Ubuntu\\home\\owner'\r\nCMD.EXE was started with the above path as "
        "the current directory.\r\nUNC paths are not supported.  Defaulting to Windows "
        "directory.\r\nC:\\Users\\Owner\r\n\r\n",
    )
    assert windows_path(machine.system(), "%USERPROFILE%") == machine.profile


def test_a_folder_of_letters_beyond_ascii_is_turned_whole(machine: Machine) -> None:
    machine.wsl()
    machine.answers[ECHO_PROFILE] = Ran(0, "C:\\Users\\\u4e00\u5000 Zoé\r\n")
    path = machine.home / "mnt" / "c" / "Users" / "\u4e00\u5000 Zoé"
    assert wslconfig_path(machine.system()) == path / ".wslconfig"
    assert machine.ran[1] == ["wslpath", "-u", "C:\\Users\\\u4e00\u5000 Zoé"]


@pytest.mark.parametrize(
    "answer",
    [Ran(0, "%USERPROFILE%\r\n"), Ran(0, "\r\n\r\n"), Ran(1, "C:\\Users\\Owner\r\n"), Ran(127, "")],
    ids=["the-variable-not-set", "empty", "a-failed-run", "no-cmd-exe"],
)
def test_a_profile_folder_that_cannot_be_asked_is_none(machine: Machine, answer: Ran) -> None:
    machine.wsl()
    machine.answers[ECHO_PROFILE] = answer
    assert wslconfig_path(machine.system()) is None
    assert machine.ran == [list(ECHO_PROFILE)]


@pytest.mark.parametrize(
    "answer",
    [Ran(1, "wslpath: C:\\Users\\Owner: Invalid argument\n"), Ran(0, "\n"), Ran(0, "mnt/c/x\n")],
    ids=["a-failed-run", "empty", "not-absolute"],
)
def test_a_folder_that_wslpath_cannot_turn_is_none(machine: Machine, answer: Ran) -> None:
    machine.wsl()
    machine.answers[("wslpath", "-u")] = answer
    assert wslconfig_path(machine.system()) is None


# The Run key through reg.exe.


def test_the_run_key_through_reg_exe_puts_gets_and_deletes_a_value(machine: Machine) -> None:
    machine.wsl()
    machine.run_key.put("Other", "other.exe")
    key = RegExeRunKey(machine.system())
    assert key.get("Fairband") is None
    key.put("Fairband", WSLG_VALUE)
    assert key.get("Fairband") == WSLG_VALUE
    assert key.delete("Fairband") is True and key.delete("Fairband") is False
    assert machine.run_key.values == {"Other": "other.exe"}
    query = ["reg.exe", "query", RUN, "/v", "Fairband"]
    assert machine.ran[:4] == [
        query,
        ["reg.exe", "add", RUN, "/v", "Fairband", "/t", "REG_SZ", "/d", WSLG_VALUE, "/f"],
        query,
        ["reg.exe", "delete", RUN, "/v", "Fairband", "/f"],
    ]


def test_a_value_reads_back_with_its_spaces_and_under_its_name_in_any_case(
    machine: Machine,
) -> None:
    machine.wsl()
    machine.answers[("reg.exe", "query")] = Ran(
        0,
        "\r\nHKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Run\r\n    fairband"
        '    REG_SZ    "C:\\a  b\\wslg.exe" -d  Ubuntu \r\n\r\n',
    )
    assert RegExeRunKey(machine.system()).get("Fairband") == '"C:\\a  b\\wslg.exe" -d  Ubuntu '


@pytest.mark.parametrize(
    ("act", "done"),
    [("query", "read"), ("add", "written"), ("delete", "deleted")],
)
def test_a_reg_exe_that_cannot_run_is_not_available_and_names_its_command_and_code(
    machine: Machine, act: str, done: str
) -> None:
    machine.wsl(without="reg.exe")
    key = RegExeRunKey(machine.system())
    acts = {
        "query": lambda: key.get("Fairband"),
        "add": lambda: key.put("Fairband", WSLG_VALUE),
        "delete": lambda: key.delete("Fairband"),
    }
    with pytest.raises(NotAvailable) as raised:
        acts[act]()
    assert str(raised.value) == (
        f"The command `reg.exe {act}` ended with code 127, so the value Fairband of your Run key "
        f"could not be {done}."
    )


def test_a_delete_that_fails_while_the_value_stays_is_not_available(machine: Machine) -> None:
    machine.wsl()
    machine.run_key.put("Fairband", WSLG_VALUE)
    machine.answers[("reg.exe", "delete")] = Ran(1, "ERROR: Access is denied.\r\n")
    with pytest.raises(NotAvailable, match="could not be deleted"):
        RegExeRunKey(machine.system()).delete("Fairband")
    assert machine.run_key.values == {"Fairband": WSLG_VALUE}


# register.


def test_register_does_the_four_steps_in_order(machine: Machine) -> None:
    machine.wsl(distribution="Ubuntu", wslconfig=FOUNDERS)
    asked: list[str] = []
    said = WslStart(machine.system(), lambda q: asked.append(q) or True).register(
        machine.settings()
    )
    programs = [argv[0] for argv in machine.ran]
    assert programs.index("systemctl") < programs.index("loginctl") < programs.index("reg.exe")
    assert ["loginctl", "enable-linger", "ana"] in machine.ran
    assert machine.wslconfig_text().endswith("[general]\r\ninstanceIdleTimeout=-1\r\n")
    assert "every WSL distribution" in asked[0] and "next full start" in asked[0]
    assert (
        machine.run_key.get("Fairband")
        == '"C:\\Program Files\\WSL\\wslg.exe" -d Ubuntu --shell-type none -- /bin/true'
    )
    assert ["wsl.exe", "--shutdown"] not in machine.ran and said


def test_linger_names_the_user_id_un_gives(machine: Machine) -> None:
    # A WSL shell is in no logind session, so `loginctl enable-linger` with no user named finds
    # no owner and ends with 1.
    machine.wsl(wslconfig=FOUNDERS)
    machine.answers[("id", "-un")] = Ran(0, "ana\n")
    said = WslStart(machine.system(), yes).register(machine.settings())
    named = machine.ran.index(["loginctl", "enable-linger", "ana"])
    assert machine.ran.index(["id", "-un"]) < named
    assert ["loginctl", "enable-linger"] not in machine.ran
    assert said[1] == LINGER


@pytest.mark.parametrize(
    ("printed", "name"),
    [("a.b\n", "a.b"), ("a-b\n", "a-b"), ("ana$\n", "ana$"), ("ana\r\n", "ana")],
    ids=["a-dot", "a-dash", "a-dollar-at-the-end", "a-crlf-end"],
)
def test_a_name_the_guard_accepts_reaches_loginctl_whole(
    machine: Machine, printed: str, name: str
) -> None:
    # A Linux user's name may hold dots and dashes after its first letter, and end with a dollar.
    machine.wsl(wslconfig=FOUNDERS)
    machine.answers[("id", "-un")] = Ran(0, printed)
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert [words for words in machine.ran if words[0] == "loginctl"] == [
        ["loginctl", "enable-linger", name]
    ]
    assert said[1] == LINGER


@pytest.mark.parametrize(
    ("answer", "why"),
    [
        (Ran(1, "id: cannot find name for user ID 1000\n"), "ended with code 1"),
        (Ran(0, ""), "gave no plain name"),
        (Ran(0, "-rf\n"), "gave no plain name"),
        (Ran(0, "two words\n"), "gave no plain name"),
    ],
    ids=["a-failed-run", "nothing", "a-word-that-starts-with-a-dash", "two-words"],
)
def test_a_user_s_name_that_cannot_be_read_turns_no_linger_on(
    machine: Machine, answer: Ran, why: str
) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    machine.answers[("id", "-un")] = answer
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert not any(words[0] == "loginctl" for words in machine.ran)
    assert said == [
        REGISTERED,
        f"Your user's name could not be read (`id -un` {why}), so linger was not turned on.",
        WITHOUT_LINGER,
        WRITTEN.format(wslconfig(machine)),
    ]
    assert not any(s.startswith("To turn linger on by hand") for s in said)
    assert machine.run_key.values == {}


def test_register_says_each_step_and_asks_with_the_path_and_the_lines(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    asked: list[str] = []
    said = WslStart(machine.system(), lambda q: asked.append(q) or True).register(
        machine.settings()
    )
    assert asked == [QUESTION.format(wslconfig(machine))]
    assert said == [
        REGISTERED,
        LINGER,
        WRITTEN.format(wslconfig(machine)),
        PUT_NOW.format(WSLG_VALUE),
    ]
    assert machine.wslconfig_text() == FOUNDERS + "\r\n[general]\r\ninstanceIdleTimeout=-1\r\n"
    assert not any("--shutdown" in words for words in machine.ran)


def test_with_no_systemd_session_register_does_nothing_else(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    machine.answers[("systemctl", "--user", "is-system-running")] = Ran(1, "offline\n")
    asked: list[str] = []
    with pytest.raises(NotAvailable, match="no systemd user session"):
        WslStart(machine.system(), lambda q: asked.append(q) or True).register(machine.settings())
    assert machine.ran == [["systemctl", "--user", "is-system-running"]]
    assert asked == [] and machine.wslconfig_text() == FOUNDERS and machine.run_key.values == {}


def test_a_no_leaves_wslconfig_and_puts_no_run_value(machine: Machine) -> None:
    # Without the line, a value that started the distribution at logon would see it stop again
    # about 15 seconds later, and cut a refresh that its first tick had begun.
    machine.wsl(distribution="Ubuntu", wslconfig=FOUNDERS)
    said = WslStart(machine.system(), lambda q: False).register(machine.settings())
    assert machine.wslconfig_text() == FOUNDERS and machine.run_key.values == {}
    assert not any(words[:2] == ["reg.exe", "add"] for words in machine.ran)
    assert said[-2:] == NO_LOGON


def test_the_sentences_of_a_no_name_the_file_and_say_when_fairband_runs(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    said = WslStart(machine.system(), lambda q: False).register(machine.settings())
    assert said == [REGISTERED, LINGER, f"{wslconfig(machine)} is left as it is.", *NO_LOGON]


def test_an_older_wsl_is_told_and_its_file_left(machine: Machine) -> None:
    machine.wsl(distribution="Ubuntu", version_output="WSL version: 2.4.13.0\n", wslconfig=FOUNDERS)
    said = WslStart(machine.system(), lambda q: True).register(machine.settings())
    assert machine.wslconfig_text() == FOUNDERS and any("2.5.4" in s for s in said)


def test_an_older_or_unknown_wsl_is_asked_nothing(machine: Machine) -> None:
    machine.wsl(version_output="WSL version: 2.5.3.0\n", wslconfig=FOUNDERS)
    asked: list[str] = []
    said = WslStart(machine.system(), lambda q: asked.append(q) or True).register(
        machine.settings()
    )
    assert said[2:] == [
        (
            "WSL 2.5.3 is older than 2.5.4, the first that can keep a distribution running with no "
            "terminal open, so .wslconfig is left as it is; `wsl --update` in a Windows terminal "
            "updates WSL."
        ),
        *NO_LOGON,
    ]
    machine.answers[("wsl.exe", "--version")] = Ran(127, "")
    said = WslStart(machine.system(), lambda q: asked.append(q) or True).register(
        machine.settings()
    )
    assert said[2:] == [
        "The version of WSL could not be read, so .wslconfig is left as it is.",
        *NO_LOGON,
    ]
    assert asked == [] and machine.wslconfig_text() == FOUNDERS and machine.run_key.values == {}


def test_wsl_2_5_4_is_asked(machine: Machine) -> None:
    machine.wsl(version_output="WSL version: 2.5.4.0\n", wslconfig=FOUNDERS)
    WslStart(machine.system(), yes).register(machine.settings())
    assert IDLE_LINE in machine.wslconfig_text()


def test_no_wslconfig_is_made_on_a_yes(machine: Machine) -> None:
    machine.wsl()
    WslStart(machine.system(), yes).register(machine.settings())
    assert machine.wslconfig_text() == "[general]\ninstanceIdleTimeout=-1\n"
    assert sorted(p.name for p in machine.profile.iterdir()) == [".wslconfig"]


def test_a_wslconfig_that_already_holds_the_line_is_not_asked(machine: Machine) -> None:
    # The file says what WSL reads at its next full start, not what it does now: the sentence
    # promises nothing of the present moment.
    machine.wsl(wslconfig="[general]\r\ninstanceIdleTimeout=-1\r\n")
    asked: list[str] = []
    said = WslStart(machine.system(), lambda q: asked.append(q) or True).register(
        machine.settings()
    )
    assert asked == [] and said[2:] == [
        ALREADY.format(wslconfig(machine)),
        PUT_THERE.format(WSLG_VALUE),
    ]
    assert machine.wslconfig_text() == "[general]\r\ninstanceIdleTimeout=-1\r\n"
    assert machine.run_key.values == {"Fairband": WSLG_VALUE}


def test_register_again_asks_nothing_and_puts_the_same_value(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    asked: list[str] = []
    start = WslStart(machine.system(), lambda q: asked.append(q) or True)
    start.register(machine.settings())
    written = machine.wslconfig_text()
    said = start.register(machine.settings())
    assert len(asked) == 1 and machine.wslconfig_text() == written
    assert machine.run_key.values == {"Fairband": WSLG_VALUE}
    assert said[-1] == PUT_THERE.format(WSLG_VALUE)


@pytest.mark.parametrize(
    ("version", "body", "answer"),
    [
        ("WSL version: 2.6.1.0\n", FOUNDERS.encode(), False),
        ("WSL version: 2.4.13.0\n", FOUNDERS.encode(), True),
        ("", FOUNDERS.encode(), True),
        ("WSL version: 2.6.1.0\n", b"[wsl2]\r\nmemory=\xff8GB\r\n", True),
    ],
    ids=["a-no", "an-older-wsl", "a-version-not-read", "a-file-not-utf-8"],
)
def test_where_the_line_is_not_there_a_value_an_older_setup_left_is_taken_away(
    machine: Machine, version: str, body: bytes, answer: bool
) -> None:
    machine.wsl(version_output=version)
    wslconfig(machine).write_bytes(body)
    machine.run_key.put("Fairband", WSLG_VALUE)
    machine.run_key.put("Other", "other.exe")
    said = WslStart(machine.system(), lambda q: answer).register(machine.settings())
    assert machine.run_key.values == {"Other": "other.exe"}
    assert said[-3:] == [DELETED, *NO_LOGON]


def test_an_older_value_that_cannot_be_deleted_is_said_with_the_line_to_delete_it(
    machine: Machine,
) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    machine.run_key.put("Fairband", WSLG_VALUE)
    machine.answers[("reg.exe", "delete")] = Ran(1, "ERROR: Access is denied.\r\n")
    said = WslStart(machine.system(), lambda q: False).register(machine.settings())
    assert said[3:] == [
        (
            "The command `reg.exe delete` ended with code 1, so the value Fairband of your Run key "
            "could not be deleted."
        ),
        f"To delete it by hand, run `reg delete {RUN} /v Fairband /f` in a Command Prompt.",
        *NO_LOGON,
    ]


def test_with_no_value_there_and_no_line_nothing_is_deleted_or_said_of_it(
    machine: Machine,
) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    machine.run_key.put("Other", "other.exe")
    said = WslStart(machine.system(), lambda q: False).register(machine.settings())
    assert not any(words[:2] == ["reg.exe", "delete"] for words in machine.ran)
    assert machine.run_key.values == {"Other": "other.exe"} and DELETED not in said


def test_a_byte_order_mark_is_kept(machine: Machine) -> None:
    machine.wsl()
    wslconfig(machine).write_bytes(codecs.BOM_UTF8 + FOUNDERS.encode())
    WslStart(machine.system(), yes).register(machine.settings())
    after = FOUNDERS + "\r\n[general]\r\ninstanceIdleTimeout=-1\r\n"
    assert wslconfig(machine).read_bytes() == codecs.BOM_UTF8 + after.encode()


@pytest.mark.parametrize(
    "body",
    [
        b"[wsl2]\r\nmemory=\xff8GB\r\n",
        codecs.BOM_UTF16_LE + "[wsl2]\r\nmemory=8GB\r\n".encode("utf-16-le"),
        "[wsl2]\r\nmemory=8GB\r\n".encode("utf-16-le"),
    ],
    ids=["latin-1", "utf-16-marked", "utf-16-unmarked"],
)
def test_a_wslconfig_that_is_not_utf_8_is_left_alone(machine: Machine, body: bytes) -> None:
    machine.wsl()
    wslconfig(machine).write_bytes(body)
    asked: list[str] = []
    said = WslStart(machine.system(), lambda q: asked.append(q) or True).register(
        machine.settings()
    )
    assert wslconfig(machine).read_bytes() == body and asked == []
    assert said[2:] == [
        f"{wslconfig(machine)} is not UTF-8 text, so it is left as it is.",
        *NO_LOGON,
    ]
    assert machine.run_key.values == {}


def test_a_wslconfig_that_cannot_be_read_is_a_sentence(machine: Machine) -> None:
    machine.wsl()
    wslconfig(machine).mkdir()
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said[2].startswith(f"{wslconfig(machine)} could not be read (")
    assert said[2].endswith("), so it is left as it is.")
    assert said[3:] == NO_LOGON and machine.run_key.values == {}


def test_a_wslconfig_that_is_a_symbolic_link_is_refused_and_left_alone(
    machine: Machine, tmp_path: Path
) -> None:
    # A write through a temporary file would put a regular file in the link's place.
    machine.wsl()
    target = tmp_path / "elsewhere.wslconfig"
    target.write_bytes(FOUNDERS.encode())
    try:
        wslconfig(machine).symlink_to(target)
    except OSError:
        pytest.skip("this system does not let the user make a symbolic link")
    asked: list[str] = []
    said = WslStart(machine.system(), lambda q: asked.append(q) or True).register(
        machine.settings()
    )
    assert said[2:] == [
        f"{wslconfig(machine)} is a symbolic link, so it is left as it is.",
        *NO_LOGON,
    ]
    assert wslconfig(machine).is_symlink() and target.read_bytes() == FOUNDERS.encode()
    assert asked == [] and machine.run_key.values == {}


def test_a_wslconfig_that_cannot_be_written_is_a_sentence_and_leaves_no_half_file(
    machine: Machine, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(source: object, target: object) -> None:
        raise PermissionError(13, "denied")

    machine.wsl(wslconfig=FOUNDERS)
    monkeypatch.setattr(os, "replace", refuse)
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said[2:] == [
        f"{wslconfig(machine)} could not be written (PermissionError), so it is left as it is.",
        *NO_LOGON,
    ]
    assert machine.wslconfig_text() == FOUNDERS
    assert sorted(p.name for p in machine.profile.iterdir()) == [".wslconfig"]
    assert machine.run_key.values == {}


def test_a_linger_that_fails_is_a_sentence_and_the_other_steps_run(machine: Machine) -> None:
    # With no linger the unit starts only with a session of the user, so no Run value is put: at
    # each logon it would start the distribution with no Fairband in it, or with one that a closed
    # session cuts. Linger's sentences say when Fairband starts; no later one says that Fairband
    # starts at logon.
    machine.wsl(wslconfig=FOUNDERS, without="loginctl")
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said == [
        REGISTERED,
        LINGER_FAILED,
        WITHOUT_LINGER,
        LINGER_BY_HAND,
        WRITTEN.format(wslconfig(machine)),
    ]
    assert IDLE_LINE in machine.wslconfig_text()
    assert machine.run_key.values == {}
    assert not any(words[:2] == ["reg.exe", "add"] for words in machine.ran)


def test_a_linger_that_fails_takes_an_older_run_value_away(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS, without="loginctl")
    machine.run_key.put("Fairband", WSLG_VALUE)
    machine.run_key.put("Other", "other.exe")
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert machine.run_key.values == {"Other": "other.exe"}
    assert said[-2:] == [WRITTEN.format(wslconfig(machine)), DELETED]


def test_a_linger_that_fails_and_a_no_say_nothing_after_linger_s_sentence_of_fairband(
    machine: Machine,
) -> None:
    machine.wsl(wslconfig=FOUNDERS, without="loginctl")
    machine.run_key.put("Fairband", WSLG_VALUE)
    said = WslStart(machine.system(), lambda q: False).register(machine.settings())
    assert said == [
        REGISTERED,
        LINGER_FAILED,
        WITHOUT_LINGER,
        LINGER_BY_HAND,
        f"{wslconfig(machine)} is left as it is.",
        DELETED,
    ]
    assert machine.run_key.values == {}


@pytest.mark.parametrize("missing", ["reg.exe", "wslg.exe", "cmd.exe"])
def test_a_missing_windows_piece_is_a_sentence_and_the_unit_stands(
    machine: Machine, missing: str
) -> None:
    machine.wsl(distribution="Ubuntu", wslconfig=FOUNDERS, without=missing)
    said = WslStart(machine.system(), lambda q: True).register(machine.settings())
    assert unit_path(machine.system()).exists() and said


def test_with_no_reg_exe_the_value_is_given_to_add_by_hand(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS, without="reg.exe")
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said[-2:] == [
        (
            "The command `reg.exe add` ended with code 127, so the value Fairband of your Run key "
            "could not be written."
        ),
        (
            "To start the distribution Ubuntu at logon all the same, run `reg add "
            f'{RUN} /v Fairband /t REG_SZ /d "\\"C:\\Program Files\\WSL\\wslg.exe\\" -d Ubuntu '
            '--shell-type none -- /bin/true" /f` in a Command Prompt.'
        ),
    ]
    assert IDLE_LINE in machine.wslconfig_text() and machine.run_key.values == {}


def test_with_no_wslg_exe_the_value_starts_wsl_exe_and_says_a_console_shows(
    machine: Machine,
) -> None:
    machine.wsl(wslconfig=FOUNDERS, without="wslg.exe")
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert machine.run_key.values == {"Fairband": WSL_EXE_VALUE}
    assert said[-2:] == [
        (
            "wslg.exe was not found, so the value starts the distribution with wsl.exe, whose "
            "console window will show for a moment at each logon."
        ),
        PUT_NOW.format(WSL_EXE_VALUE),
    ]


def test_with_no_cmd_exe_no_place_is_known_and_no_value_is_put(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS, without="cmd.exe")
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said[2:] == [
        "The Windows profile folder could not be found, so .wslconfig is left as it is.",
        *NO_LOGON,
    ]
    assert machine.wslconfig_text() == FOUNDERS and machine.run_key.values == {}


def test_with_every_windows_program_missing_no_value_is_asked_or_put(machine: Machine) -> None:
    # Windows programs switched off in WSL: nothing is said of wslg.exe, which was never asked,
    # and no line is given that would start wsl.exe and its console at each logon.
    machine.wsl(wslconfig=FOUNDERS, without=("reg.exe", "wslg.exe", "cmd.exe", "wsl.exe"))
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said == [
        REGISTERED,
        LINGER,
        "The version of WSL could not be read, so .wslconfig is left as it is.",
        *NO_LOGON,
    ]
    assert machine.wslconfig_text() == FOUNDERS and machine.run_key.values == {}
    assert unit_path(machine.system()).is_file()


@pytest.mark.parametrize(
    "answers",
    [
        {ECHO_PROGRAM_FILES: Ran(1, "")},
        {ECHO_PROGRAM_FILES: Ran(0, "%ProgramFiles%\r\n")},
        {("wslpath", "-u", "C:\\Program Files\\WSL\\wslg.exe"): Ran(1, "")},
    ],
    ids=["cmd-exe-fails", "the-variable-not-set", "wslpath-fails"],
)
def test_where_the_place_of_wslg_cannot_be_asked_the_value_names_its_usual_one(
    machine: Machine, answers: dict[tuple[str, ...], Ran]
) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    machine.answers |= answers
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert machine.run_key.values == {"Fairband": WSLG_VALUE}
    assert said[-2:] == [NOT_ASKED, PUT_NOW.format(WSLG_VALUE)]
    assert "was not found" not in "\n".join(said)


def test_where_the_place_of_wslg_cannot_be_asked_the_line_by_hand_names_its_usual_one(
    machine: Machine,
) -> None:
    machine.wsl(wslconfig=FOUNDERS, without="reg.exe")
    machine.answers[ECHO_PROGRAM_FILES] = Ran(1, "")
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said[-3:] == [
        NOT_ASKED,
        (
            "The command `reg.exe add` ended with code 127, so the value Fairband of your Run key "
            "could not be written."
        ),
        (
            "To start the distribution Ubuntu at logon all the same, run `reg add "
            f'{RUN} /v Fairband /t REG_SZ /d "\\"C:\\Program Files\\WSL\\wslg.exe\\" -d Ubuntu '
            '--shell-type none -- /bin/true" /f` in a Command Prompt.'
        ),
    ]


SET_BY_HAND = (
    f"`reg add {RUN} /v Fairband /t REG_SZ /d "
    '"\\"C:\\Program Files\\WSL\\wslg.exe\\" -d Ubuntu --shell-type none -- /bin/true" /f`'
)


def test_a_value_that_reads_back_otherwise_is_deleted_and_said_with_the_line_to_set_it(
    machine: Machine,
) -> None:
    # How WSL hands a quoted word to a Windows program is not tested here: the read-back is. A
    # value that reads back otherwise is deleted, as an unquoted path in it is ambiguous.
    machine.wsl(wslconfig=FOUNDERS)
    machine.run_key.put("Other", "other.exe")
    machine.answers[("reg.exe", "query")] = Ran(
        0, f"\r\n{RUN}\r\n    Fairband    REG_SZ    C:\\Program\r\n\r\n"
    )
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said[-1] == (
        f"The value Fairband of your Run key did not read back as the command meant, "
        f"`{WSLG_VALUE}`, so it is deleted: to set it by hand, run {SET_BY_HAND} in a Command "
        "Prompt."
    )
    assert machine.run_key.values == {"Other": "other.exe"}
    deleted = ["reg.exe", "delete", RUN, "/v", "Fairband", "/f"]
    assert machine.ran.index(deleted) > machine.ran.index(
        ["reg.exe", "add", RUN, "/v", "Fairband", "/t", "REG_SZ", "/d", WSLG_VALUE, "/f"]
    )


def test_a_value_that_reads_back_otherwise_and_cannot_be_deleted_says_both(
    machine: Machine,
) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    machine.answers[("reg.exe", "query")] = Ran(
        0, f"\r\n{RUN}\r\n    Fairband    REG_SZ    C:\\Program\r\n\r\n"
    )
    machine.answers[("reg.exe", "delete")] = Ran(1, "ERROR: Access is denied.\r\n")
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said[-3:] == [
        (
            "The value Fairband of your Run key did not read back as the command meant, "
            f"`{WSLG_VALUE}`."
        ),
        (
            "The command `reg.exe delete` ended with code 1, so the value Fairband of your Run key "
            "could not be deleted."
        ),
        f"To set it by hand, run {SET_BY_HAND} in a Command Prompt.",
    ]


@pytest.mark.parametrize("name", [None, "", "My Linux", 'a"b', "Ubuntu;x"])
def test_a_distribution_not_named_in_one_word_puts_no_value(
    machine: Machine, name: str | None
) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    if name is None:
        del machine.environ["WSL_DISTRO_NAME"]
    else:
        machine.environ["WSL_DISTRO_NAME"] = name
    said = WslStart(machine.system(), yes).register(machine.settings())
    assert said[-1] == (
        "This distribution's name could not be read from WSL_DISTRO_NAME, so Windows will not "
        "start it when you log on."
    )
    assert machine.run_key.values == {} and not any(w[0] == "reg.exe" for w in machine.ran)
    assert IDLE_LINE in machine.wslconfig_text()


def test_a_distribution_of_letters_digits_dots_underscores_and_dashes_is_taken(
    machine: Machine,
) -> None:
    machine.wsl(distribution="Ubuntu-24.04_b")
    WslStart(machine.system(), yes).register(machine.settings())
    assert machine.run_key.values == {
        "Fairband": (
            '"C:\\Program Files\\WSL\\wslg.exe" -d Ubuntu-24.04_b --shell-type none -- /bin/true'
        )
    }


# wslg.exe's own words, as Microsoft's source reads them (WslClient.cpp, WslgMain): it shows its
# usage text in a message box on any other word that starts with a dash.
WSLG_WORDS = {"-d", "--distribution", "-u", "--user", "--cd", "--shell-type", "--"}


def test_the_value_for_wslg_uses_only_words_wslg_exe_knows(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    WslStart(machine.system(), yes).register(machine.settings())
    value = machine.run_key.values["Fairband"]
    assert value == WSLG_VALUE
    words = shlex.split(value, posix=False)
    assert words[0] == '"C:\\Program Files\\WSL\\wslg.exe"'
    assert words[1:] == ["-d", "Ubuntu", "--shell-type", "none", "--", "/bin/true"]
    command = words[1 : words.index("--")]
    assert all(word in WSLG_WORDS for word in command if word.startswith("-"))


# restart, serves, registered and remove.


def test_restart_serves_and_registered_are_the_unit_s(machine: Machine) -> None:
    machine.wsl()
    start = WslStart(machine.system(), yes)
    assert not start.registered()
    start.register(machine.settings())
    assert start.registered()
    machine.answers[("systemctl", "--user", "is-active")] = Ran(0, "active\n")
    assert start.serves()
    machine.ran.clear()
    start.restart()
    assert machine.ran == [["systemctl", "--user", "restart", "fairband.service"]]


def test_remove_takes_the_unit_and_the_value_and_says_what_stays(machine: Machine) -> None:
    machine.wsl(distribution="Ubuntu", wslconfig=FOUNDERS)
    start = WslStart(machine.system(), lambda q: True)
    start.register(machine.settings())
    said = start.remove()
    assert not start.registered() and machine.run_key.get("Fairband") is None
    assert "Linger and the line in .wslconfig are left as they are." in said
    assert "instanceIdleTimeout=-1" in machine.wslconfig_text()


def test_remove_says_each_part_and_touches_neither_linger_nor_wslconfig(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    machine.run_key.put("Other", "other.exe")
    start = WslStart(machine.system(), yes)
    start.register(machine.settings())
    written = machine.wslconfig_text()
    ran = len(machine.ran)
    assert start.remove() == [
        (
            "Fairband will no longer start at login: the systemd user unit fairband.service is "
            "stopped, disabled and deleted."
        ),
        (
            "The value Fairband of your Run key is deleted, so Windows no longer starts the "
            "distribution at logon."
        ),
        LEFT,
    ]
    assert [words[0] for words in machine.ran[ran:]] == ["systemctl", "systemctl", "reg.exe"]
    assert machine.wslconfig_text() == written and machine.run_key.values == {"Other": "other.exe"}


def test_remove_with_nothing_registered_says_so(machine: Machine) -> None:
    machine.wsl()
    assert WslStart(machine.system(), yes).remove() == [
        "Fairband was not set to start at login.",
        LEFT,
    ]


def test_a_value_that_cannot_be_deleted_is_said_with_the_line_to_delete_it(
    machine: Machine,
) -> None:
    machine.wsl()
    start = WslStart(machine.system(), yes)
    start.register(machine.settings())
    machine.found.pop("reg.exe")
    said = start.remove()
    assert said[1:] == [
        (
            "The command `reg.exe delete` ended with code 127, so the value Fairband of your Run "
            "key could not be deleted."
        ),
        f"To delete it by hand, run `reg delete {RUN} /v Fairband /f` in a Command Prompt.",
        LEFT,
    ]
    assert not start.registered()


def test_the_key_is_in_no_value_no_sentence_no_question_and_no_file(machine: Machine) -> None:
    machine.wsl(wslconfig=FOUNDERS)
    machine.environ |= {"FAIRBAND_FMP_KEY": "SECRET"}
    asked: list[str] = []
    start = WslStart(machine.system(), lambda q: asked.append(q) or True)
    said = start.register(machine.settings()) + start.remove()
    everything = "\n".join(said + asked) + repr(machine.ran) + repr(machine.run_key.values)
    everything += machine.wslconfig_text()
    assert "SECRET" not in everything
