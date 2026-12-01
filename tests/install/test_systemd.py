"""The start at login on Linux (spec 2026-11-27 automatic refresh, 4.7): a systemd user unit, its
text and its place, and its register, restart, serves and remove. Each test goes through the
double ``Machine`` over a temporary home, so no test runs ``systemctl`` or writes under the real
home."""

import re
from pathlib import Path

import pytest
from support.install import Machine

from fairband.install.login import NotAvailable
from fairband.install.system import Ran
from fairband.install.systemd import UNIT, SystemdUnit, unit_path, unit_text

SESSION = ("systemctl", "--user", "is-system-running")
RELOAD = ["systemctl", "--user", "daemon-reload"]
ENABLE = ["systemctl", "--user", "enable", "--now", "fairband.service"]
DISABLE = ["systemctl", "--user", "disable", "--now", "fairband.service"]
RESTART = ["systemctl", "--user", "restart", "fairband.service"]
IS_ACTIVE = ["systemctl", "--user", "is-active", "fairband.service"]
# The double's interpreter lies in its home, so the sentence shows it from ~.
REGISTERED = (
    "Fairband will start at login: the systemd user unit fairband.service is written, enabled and "
    "started, and starts its server with ~/fairband/.venv/bin/python."
)


# The unit's text and its place.


def test_the_unit_quotes_a_path_with_a_space_and_names_no_key(machine: Machine) -> None:
    machine.python = Path("/home/first last/fairband/.venv/bin/python")
    machine.environ |= {"FAIRBAND_DATA_DIR": "/data/f b", "FAIRBAND_FMP_KEY": "SECRET"}
    text = unit_text(machine.system(), machine.settings())
    assert 'ExecStart="/home/first last/fairband/.venv/bin/python" -m fairband serve' in text
    assert 'Environment="FAIRBAND_DATA_DIR=/data/f b"' in text
    assert "SECRET" not in text and "FAIRBAND_FMP_KEY" not in text
    assert "Restart=on-failure" in text and "WantedBy=default.target" in text


def test_the_whole_text_carries_the_three_folders_variables_and_no_other(
    machine: Machine,
) -> None:
    machine.python = Path("/opt/fairband/.venv/bin/python")
    machine.environ |= {
        "XDG_CONFIG_HOME": "/c",
        "XDG_DATA_HOME": "/d",
        "FAIRBAND_DATA_DIR": "/f",
        "FAIRBAND_FMP_PLAN": "premium",
        "PATH": "/usr/bin",
    }
    assert unit_text(machine.system(), machine.settings()) == (
        "[Unit]\n"
        "Description=Fairband\n"
        "StartLimitIntervalSec=60\n"
        "StartLimitBurst=5\n"
        "\n"
        "[Service]\n"
        'ExecStart="/opt/fairband/.venv/bin/python" -m fairband serve\n'
        'Environment="FAIRBAND_DATA_DIR=/f"\n'
        'Environment="XDG_DATA_HOME=/d"\n'
        'Environment="XDG_CONFIG_HOME=/c"\n'
        "Restart=on-failure\n"
        "RestartSec=5\n"
        "RestartPreventExitStatus=3\n"
        "\n"
        "[Install]\n"
        "WantedBy=default.target\n"
    )


def test_a_server_that_keeps_failing_is_started_five_times_a_minute_at_most(
    machine: Machine,
) -> None:
    # A deleted clone or a malformed keys file fails at every start: with no start limit reached
    # at RestartSec=5, systemd would start it every 5 seconds without end.
    lines = unit_text(machine.system(), machine.settings()).splitlines()
    unit = lines[lines.index("[Unit]") + 1 : lines.index("[Service]")]
    assert unit == ["Description=Fairband", "StartLimitIntervalSec=60", "StartLimitBurst=5", ""]


# On WSL the unit carries the PATH and the distribution's name of setup's environment: the user
# manager's PATH holds no Windows folder and its environment no WSL_DISTRO_NAME, so a server it
# starts would find no wt.exe and the research window would not open.
WSL_PATH = "/home/u/fairband/.venv/bin:/usr/bin:/mnt/c/Program Files (x86)/Tool 100%:/mnt/c/WINDOWS"


def test_on_wsl_the_unit_carries_path_and_the_distribution_s_name(machine: Machine) -> None:
    machine.wsl()
    machine.environ |= {
        "PATH": WSL_PATH,
        "WSL_INTEROP": "/run/WSL/12_interop",
        "XDG_CONFIG_HOME": "/c",
    }
    lines = unit_text(machine.system(), machine.settings()).splitlines()
    assert [line for line in lines if line.startswith("Environment=")] == [
        'Environment="XDG_CONFIG_HOME=/c"',
        (
            'Environment="PATH=/home/u/fairband/.venv/bin:/usr/bin:/mnt/c/Program Files (x86)/'
            'Tool 100%%:/mnt/c/WINDOWS"'
        ),
        'Environment="WSL_DISTRO_NAME=Ubuntu"',
    ]


def test_on_linux_the_unit_carries_neither_path_nor_a_distribution_s_name(
    machine: Machine,
) -> None:
    machine.environ |= {"PATH": WSL_PATH, "WSL_DISTRO_NAME": "Ubuntu"}
    assert "Environment=" not in unit_text(machine.system(), machine.settings())


def test_on_wsl_an_empty_path_and_no_distribution_s_name_give_no_line(machine: Machine) -> None:
    machine.wsl()
    machine.environ |= {"PATH": "", "WSL_DISTRO_NAME": ""}
    assert "Environment=" not in unit_text(machine.system(), machine.settings())


def test_on_wsl_a_path_with_a_control_character_is_left_out_and_said(machine: Machine) -> None:
    machine.wsl()
    machine.environ["PATH"] = "/usr/bin\n/mnt/c/WINDOWS"
    said = SystemdUnit(machine.system()).register(machine.settings())
    text = unit_path(machine.system()).read_text(encoding="utf-8")
    assert "PATH=" not in text and 'Environment="WSL_DISTRO_NAME=Ubuntu"\n' in text
    assert said == [
        (
            "The systemd user unit fairband.service is written, enabled and started, and starts "
            "Fairband's server with ~/fairband/.venv/bin/python."
        ),
        (
            "Your PATH holds a control character, which a systemd unit cannot carry, so the unit "
            "leaves it out: the server it starts may not find wt.exe, which opens the research "
            "window."
        ),
    ]


@pytest.mark.parametrize("environ", [{}, {"FAIRBAND_DATA_DIR": "/f", "XDG_CONFIG_HOME": "/c"}])
def test_a_server_that_ends_with_3_for_a_taken_port_is_not_started_again(
    machine: Machine, environ: dict[str, str]
) -> None:
    # serve ends with 3 where its port is taken, which no restart mends: the unit stays failed.
    machine.environ |= environ
    lines = unit_text(machine.system(), machine.settings()).splitlines()
    service = lines[lines.index("[Service]") + 1 : lines.index("[Install]")]
    after = service[service.index("RestartSec=5") + 1]
    assert after == "RestartPreventExitStatus=3"


def test_a_variable_that_is_empty_or_unset_gives_no_line(machine: Machine) -> None:
    machine.environ |= {"XDG_DATA_HOME": ""}
    assert "Environment=" not in unit_text(machine.system(), machine.settings())


def test_quotes_backslashes_and_percent_signs_are_escaped_as_systemd_asks(
    machine: Machine,
) -> None:
    # Both lines expand %, and the doubled sign is the sign itself; an Environment= line gives $
    # no meaning, so it stays as it is.
    machine.python = Path('/opt/a "b" 100%x/python')
    machine.environ |= {"XDG_DATA_HOME": '/d "q" \\s 5% $HOME'}
    text = unit_text(machine.system(), machine.settings())
    assert 'ExecStart="/opt/a \\"b\\" 100%%x/python" -m fairband serve\n' in text
    assert 'Environment="XDG_DATA_HOME=/d \\"q\\" \\\\s 5%% $HOME"\n' in text


def test_a_dollar_sign_in_the_path_of_the_python_is_refused_and_nothing_is_written(
    machine: Machine,
) -> None:
    # systemd substitutes variables in a command's arguments, not in its program, where $$ stays
    # two dollars: the service would fail to start.
    machine.python = Path("/opt/a$b/python")
    with pytest.raises(NotAvailable) as raised:
        SystemdUnit(machine.system()).register(machine.settings())
    assert str(raised.value) == (
        "The path of this Python holds a dollar sign, which systemd does not take in the program "
        "it starts, so Fairband cannot start at login here."
    )
    assert not unit_path(machine.system()).exists()
    assert machine.ran == [list(SESSION)]


@pytest.mark.parametrize(
    ("python", "environ", "named"),
    [
        ("/opt/a\nb/python", {}, "The path of this Python"),
        ("/opt/a\tb/python", {}, "The path of this Python"),
        ("/opt/a\x7fb/python", {}, "The path of this Python"),
        ("/opt/python", {"XDG_DATA_HOME": "/d\r"}, "The value of XDG_DATA_HOME"),
        # XDG_DATA_HOME, not XDG_CONFIG_HOME, which places the unit: no case reaches past the home.
        ("/opt/python", {"XDG_DATA_HOME": "/d\x1b"}, "The value of XDG_DATA_HOME"),
        ("/opt/python", {"FAIRBAND_DATA_DIR": "/f\tg"}, "The value of FAIRBAND_DATA_DIR"),
    ],
    ids=["line-end", "tab", "delete", "carriage-return", "escape", "tab-in-the-data-folder"],
)
def test_a_control_character_is_refused_and_nothing_is_written(
    machine: Machine, python: str, environ: dict[str, str], named: str
) -> None:
    # systemd drops a line that holds one without a word.
    machine.python = Path(python)
    machine.environ |= environ
    with pytest.raises(NotAvailable) as raised:
        SystemdUnit(machine.system()).register(machine.settings())
    assert str(raised.value) == (
        f"{named} holds a control character, such as a line end or a tab, which a systemd unit "
        "cannot carry, so Fairband cannot start at login here."
    )
    assert not unit_path(machine.system()).exists()
    assert machine.ran == [list(SESSION)]


def test_a_relative_data_folder_is_carried_made_absolute_against_setup_s_folder(
    machine: Machine, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A user unit runs in the home folder, so the relative name would open another store.
    monkeypatch.chdir(tmp_path)
    machine.environ |= {"FAIRBAND_DATA_DIR": "store/fairband"}
    absolute = (Path.cwd() / "store" / "fairband").as_posix()
    text = unit_text(machine.system(), machine.settings())
    assert f'Environment="FAIRBAND_DATA_DIR={absolute}"\n' in text


def test_a_relative_xdg_folder_is_left_out_as_load_settings_ignores_it(machine: Machine) -> None:
    machine.environ |= {"XDG_DATA_HOME": "rel/data", "XDG_CONFIG_HOME": "rel/config"}
    assert "Environment=" not in unit_text(machine.system(), machine.settings())
    machine.environ |= {"XDG_DATA_HOME": "/d"}
    assert 'Environment="XDG_DATA_HOME=/d"\n' in unit_text(machine.system(), machine.settings())
    assert "XDG_CONFIG_HOME" not in unit_text(machine.system(), machine.settings())


def test_the_unit_lives_in_systemd_s_user_folder_of_the_config_folder(machine: Machine) -> None:
    beside_home = machine.home / ".config" / "systemd" / "user" / UNIT
    assert unit_path(machine.system()) == beside_home
    machine.environ["XDG_CONFIG_HOME"] = "relative/config"
    assert unit_path(machine.system()) == beside_home
    machine.environ["XDG_CONFIG_HOME"] = str(machine.home / "elsewhere")
    assert unit_path(machine.system()) == machine.home / "elsewhere" / "systemd" / "user" / UNIT


# Register.


def test_register_writes_the_unit_and_enables_it(machine: Machine) -> None:
    unit = SystemdUnit(machine.system())
    said = unit.register(machine.settings())
    assert unit_path(machine.system()).read_text() == unit_text(
        machine.system(), machine.settings()
    )
    assert machine.ran[-2:] == [
        ["systemctl", "--user", "daemon-reload"],
        ["systemctl", "--user", "enable", "--now", "fairband.service"],
    ]
    assert unit.registered() and said


def test_register_and_remove_say_what_they_did(machine: Machine) -> None:
    unit = SystemdUnit(machine.system())
    assert unit.register(machine.settings()) == [REGISTERED]
    assert unit.remove() == [
        (
            "Fairband will no longer start at login: the systemd user unit "
            "fairband.service is stopped, disabled and deleted."
        )
    ]


def test_the_sentence_names_an_interpreter_outside_the_home_by_its_whole_path(
    machine: Machine,
) -> None:
    # Setup run from a second clone points the start at login to that clone: the sentence says so.
    machine.python = Path("/opt/second clone/.venv/bin/python")
    assert SystemdUnit(machine.system()).register(machine.settings()) == [
        (
            "Fairband will start at login: the systemd user unit fairband.service is written, "
            "enabled and started, and starts its server with /opt/second clone/.venv/bin/python."
        )
    ]


@pytest.mark.parametrize(
    "answer",
    [Ran(1, "Failed to connect to bus: No medium found\n"), Ran(127, ""), Ran(1, "offline\n")],
)
def test_no_user_session_registers_nothing(machine: Machine, answer: Ran) -> None:
    machine.answers[("systemctl", "--user", "is-system-running")] = answer
    with pytest.raises(NotAvailable, match="no systemd user session"):
        SystemdUnit(machine.system()).register(machine.settings())
    assert not unit_path(machine.system()).exists()


def test_the_sentence_of_no_user_session(machine: Machine) -> None:
    machine.answers[SESSION] = Ran(1, "offline\n")
    with pytest.raises(NotAvailable) as raised:
        SystemdUnit(machine.system()).register(machine.settings())
    assert str(raised.value) == (
        "This system has no systemd user session, so Fairband cannot start at login here."
    )
    assert machine.ran == [list(SESSION)]


def test_a_degraded_session_is_a_session(machine: Machine) -> None:
    machine.answers[("systemctl", "--user", "is-system-running")] = Ran(1, "degraded\n")
    SystemdUnit(machine.system()).register(machine.settings())


def test_register_again_writes_the_text_again_and_runs_the_same_commands(
    machine: Machine,
) -> None:
    unit = SystemdUnit(machine.system())
    unit.register(machine.settings())
    first = list(machine.ran)
    path = unit_path(machine.system())
    path.write_text("[Unit]\nDescription=an older text\n", encoding="utf-8")
    machine.ran.clear()
    unit.register(machine.settings())
    assert machine.ran == first == [list(SESSION), RELOAD, ENABLE]
    assert path.read_text(encoding="utf-8") == unit_text(machine.system(), machine.settings())


@pytest.mark.parametrize(
    ("failing", "command", "ran"),
    [
        (
            ("systemctl", "--user", "daemon-reload"),
            "systemctl --user daemon-reload",
            [list(SESSION), RELOAD],
        ),
        (
            ("systemctl", "--user", "enable"),
            "systemctl --user enable --now fairband.service",
            [list(SESSION), RELOAD, ENABLE],
        ),
    ],
)
def test_a_command_that_fails_in_register_names_itself_and_its_code_and_the_unit_stays(
    machine: Machine, failing: tuple[str, ...], command: str, ran: list[list[str]]
) -> None:
    output = f"Failed to read {machine.home / '.config' / 'systemd' / 'user' / UNIT}\n"
    machine.answers[failing] = Ran(5, output)
    with pytest.raises(NotAvailable) as raised:
        SystemdUnit(machine.system()).register(machine.settings())
    assert str(raised.value) == (
        f"The command `{command}` ended with code 5, so Fairband cannot start at login here."
    )
    assert str(machine.home) not in str(raised.value)
    assert unit_path(machine.system()).is_file()
    assert machine.ran == ran  # the failing command is the last that ran


# A write or a delete that fails names the unit's file and the fault's class alone.

WRITE_FAILED = re.compile(
    r"The unit file ~/\.config/systemd/user/fairband\.service could not be written "
    r"\((\w+Error)\), so Fairband cannot start at login here\."
)


def test_a_folder_that_cannot_be_made_is_not_available(machine: Machine) -> None:
    # A file stands where systemd's folder would be.
    (machine.home / ".config").mkdir()
    (machine.home / ".config" / "systemd").write_text("", encoding="utf-8")
    with pytest.raises(NotAvailable) as raised:
        SystemdUnit(machine.system()).register(machine.settings())
    assert WRITE_FAILED.fullmatch(str(raised.value))
    assert raised.value.__suppress_context__
    assert machine.ran == [list(SESSION)]


def test_a_unit_file_that_cannot_be_written_is_not_available(machine: Machine) -> None:
    # A folder stands where the unit's file would be.
    unit_path(machine.system()).mkdir(parents=True)
    with pytest.raises(NotAvailable) as raised:
        SystemdUnit(machine.system()).register(machine.settings())
    assert WRITE_FAILED.fullmatch(str(raised.value))
    assert machine.ran == [list(SESSION)]


def test_a_text_that_is_no_utf_8_writes_nothing_and_is_not_available(machine: Machine) -> None:
    # A path of bytes that are not UTF-8 reaches Python as a lone surrogate.
    machine.python = Path("/opt/\udcff/python")
    with pytest.raises(NotAvailable) as raised:
        SystemdUnit(machine.system()).register(machine.settings())
    assert str(raised.value) == (
        "The unit file ~/.config/systemd/user/fairband.service could not be written "
        "(UnicodeEncodeError), so Fairband cannot start at login here."
    )
    assert not unit_path(machine.system()).exists()


def test_a_unit_file_that_cannot_be_deleted_is_not_available(
    machine: Machine, monkeypatch: pytest.MonkeyPatch
) -> None:
    unit = SystemdUnit(machine.system())
    unit.register(machine.settings())

    def refuse(path: Path, missing_ok: bool = False) -> None:
        raise PermissionError(13, "Permission denied", str(path))

    monkeypatch.setattr(Path, "unlink", refuse)
    with pytest.raises(NotAvailable) as raised:
        unit.remove()
    assert str(raised.value) == (
        "The unit file ~/.config/systemd/user/fairband.service could not be deleted "
        "(PermissionError); the unit is stopped and disabled."
    )
    assert machine.ran[-1] == DISABLE


# Restart and serves.


def test_restart_restarts_the_unit(machine: Machine) -> None:
    SystemdUnit(machine.system()).restart()
    assert machine.ran == [RESTART]


def test_a_restart_that_fails_names_the_command_and_its_code(machine: Machine) -> None:
    machine.answers[("systemctl", "--user", "restart")] = Ran(1, "Unit not found.\n")
    with pytest.raises(NotAvailable) as raised:
        SystemdUnit(machine.system()).restart()
    assert str(raised.value) == (
        "The command `systemctl --user restart fairband.service` ended with code 1, so "
        "Fairband's server did not start."
    )


@pytest.mark.parametrize(
    ("answer", "serves"),
    [
        (Ran(0, "active\n"), True),
        (Ran(3, "inactive\n"), False),
        (Ran(3, "activating\n"), False),
        (Ran(3, "failed\n"), False),
        (Ran(1, "Failed to connect to bus: No medium found\n"), False),
        (Ran(127, ""), False),
    ],
)
def test_serves_reads_the_printed_word(machine: Machine, answer: Ran, serves: bool) -> None:
    machine.answers[("systemctl", "--user", "is-active")] = answer
    assert SystemdUnit(machine.system()).serves() is serves
    assert machine.ran == [IS_ACTIVE]


# Remove.


def test_remove_disables_deletes_and_reloads_and_says_so_where_nothing_is_there(
    machine: Machine,
) -> None:
    unit = SystemdUnit(machine.system())
    assert unit.remove() == ["Fairband was not set to start at login."] and machine.ran == []
    unit.register(machine.settings())
    unit.remove()
    assert not unit.registered()
    assert machine.ran[-2:] == [
        ["systemctl", "--user", "disable", "--now", "fairband.service"],
        ["systemctl", "--user", "daemon-reload"],
    ]


def test_a_disable_that_fails_leaves_the_unit_registered(machine: Machine) -> None:
    unit = SystemdUnit(machine.system())
    unit.register(machine.settings())
    machine.answers[("systemctl", "--user", "disable")] = Ran(1, "Failed to connect to bus\n")
    with pytest.raises(NotAvailable) as raised:
        unit.remove()
    assert str(raised.value) == (
        "The command `systemctl --user disable --now fairband.service` ended with code 1, so "
        "Fairband's start at login is not removed."
    )
    assert unit.registered()
    assert machine.ran[-1] == DISABLE


def test_a_reload_that_fails_after_the_delete_says_so(machine: Machine) -> None:
    unit = SystemdUnit(machine.system())
    unit.register(machine.settings())
    machine.answers[("systemctl", "--user", "daemon-reload")] = Ran(1, "")
    with pytest.raises(NotAvailable) as raised:
        unit.remove()
    assert str(raised.value) == (
        "The command `systemctl --user daemon-reload` ended with code 1, so systemd forgets the "
        "deleted unit only at its next reload."
    )
    assert not unit.registered()
    assert machine.ran[-2:] == [DISABLE, RELOAD]
