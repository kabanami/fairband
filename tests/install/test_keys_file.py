"""The keys file's writer (spec 2026-11-27 automatic refresh, 4.7): the text of ``keys.toml``, the
FMP key under ``[keys]`` and its plan under ``[fmp]``, every other name of a file already there
kept, and the write that makes the file the user's alone from its first byte. Every file lives in
the config folder of a temporary home, and every key is an invented string."""

import os
import stat
import tomllib
from pathlib import Path

import pytest
from support.system import needs_linux_file_modes

from fairband.config import Settings, load_keys
from fairband.install.keys_file import keys_text, write_keys_file
from fairband.plans import plan_named

KEY = "k\"ey\\with-odd'chars"


def test_the_written_file_reads_back_the_same_key_and_plan(settings: Settings) -> None:
    path = write_keys_file(settings, KEY, "Premium ")
    keys = load_keys(settings, env={})
    assert keys.fmp == KEY and keys.plan == plan_named("premium")
    assert path == settings.config_dir / "keys.toml"


@needs_linux_file_modes
def test_the_file_is_the_user_s_alone_from_its_first_byte(settings: Settings) -> None:
    path = write_keys_file(settings, "abc", "ultimate")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert list(path.parent.iterdir()) == [path]  # no temporary file is left


def test_other_tables_of_a_file_already_there_are_kept(settings: Settings) -> None:
    settings.config_dir.mkdir(parents=True)
    (settings.config_dir / "keys.toml").write_text(
        '[keys]\nfmp = "old"\nother = "x"\n', encoding="utf-8"
    )
    write_keys_file(settings, "new", "ultimate")
    data = tomllib.loads((settings.config_dir / "keys.toml").read_text(encoding="utf-8"))
    assert data["keys"] == {"fmp": "new", "other": "x"} and data["fmp"]["plan"] == "ultimate"


def test_a_plan_the_code_does_not_know_writes_nothing(settings: Settings) -> None:
    with pytest.raises(ValueError, match="ultimate or premium"):
        write_keys_file(settings, "abc", "starter")
    assert not (settings.config_dir / "keys.toml").exists()
    assert not settings.config_dir.exists()  # not even the folder


def test_an_unreadable_file_s_error_names_no_value(settings: Settings) -> None:
    with pytest.raises(ValueError) as raised:
        keys_text("abc", "ultimate", before='[keys]\nfmp = "SECRET')
    assert "SECRET" not in str(raised.value)
    assert str(raised.value) == "the keys file is not valid TOML"
    assert raised.value.__suppress_context__  # a traceback shows not the parser's error


@pytest.mark.parametrize(
    "key",
    ["one\ntwo\tthrée", "a\r\nb\x00c\x1fd\x7fe\bf\fg"],
    ids=["line-end-tab-non-ascii", "control-characters"],
)
def test_a_key_of_any_characters_reads_back_the_same(settings: Settings, key: str) -> None:
    write_keys_file(settings, key, "ultimate")
    assert load_keys(settings, env={}).fmp == key


@pytest.mark.parametrize("word", ["premium", " Premium ", "PREMIUM"])
def test_a_new_file_states_the_key_and_the_plan_s_own_word(word: str) -> None:
    assert keys_text("abc", word) == '[keys]\nfmp = "abc"\n\n[fmp]\nplan = "premium"\n'


def test_every_other_name_of_a_file_already_there_is_kept_and_its_comments_are_lost() -> None:
    before = (
        "# a comment of the user's\n"
        'top = "t"\n'
        "count = 7\n"
        "\n"
        "[keys]\n"
        'fmp = "old"\n'
        'other = "x"\n'
        "\n"
        "[fmp]\n"
        'plan = "Premium"\n'
        "note = 3\n"
        "\n"
        "[extra]\n"
        "on = true\n"
        "off = false\n"
        "ratio = 1.5\n"
        "big = 1e16\n"
        "small = 1e-7\n"
        "far = -inf\n"
        "most = 9223372036854775807\n"
        '"odd name" = "a quote \\" and a backslash \\\\"\n'
        '"" = "an empty name"\n'
        "\n"
        "[empty]\n"
    )
    text = keys_text("new", "ultimate", before)
    data = tomllib.loads(text)
    assert data == {
        "top": "t",
        "count": 7,
        "keys": {"fmp": "new", "other": "x"},
        "fmp": {"plan": "ultimate", "note": 3},
        "extra": {
            "on": True,
            "off": False,
            "ratio": 1.5,
            "big": 1e16,
            "small": 1e-7,
            "far": float("-inf"),
            "most": 9223372036854775807,
            "odd name": 'a quote " and a backslash \\',
            "": "an empty name",
        },
        "empty": {},
    }
    assert list(data) == ["top", "count", "keys", "fmp", "extra", "empty"]
    assert "comment" not in text


@pytest.mark.parametrize(
    ("before", "where"),
    [
        ('[extra]\nlist = ["SECRET"]\n', "extra.list"),
        ("[extra]\nwhen = 2026-12-01\n", "extra.when"),
        ("[extra]\nwhen = 2026-12-01T02:00:00Z\n", "extra.when"),
        ("[extra]\nwhen = 02:00:00\n", "extra.when"),
        ('[extra]\ninner = { secret = "SECRET" }\n', "extra.inner"),
        ('[extra.inner]\nsecret = "SECRET"\n', "extra.inner"),
        ('[[extra]]\nsecret = "SECRET"\n', "extra"),
        ('top = ["SECRET"]\n', "top"),
    ],
    ids=[
        "array",
        "date",
        "date-and-time",
        "time",
        "inline-table",
        "table-in-a-table",
        "array-of-tables",
        "top-level-array",
    ],
)
def test_a_value_of_a_form_the_writer_does_not_keep_names_its_place_never_its_value(
    before: str, where: str
) -> None:
    with pytest.raises(ValueError) as raised:
        keys_text("abc", "ultimate", before)
    assert str(raised.value).startswith(f"{where} in the keys file ")
    for value in ("SECRET", "2026-12-01", "02:00"):
        assert value not in str(raised.value)


@pytest.mark.parametrize("line", ['keys = "SECRET"', 'fmp = "SECRET"'], ids=["keys", "fmp"])
def test_a_keys_or_fmp_name_that_is_no_table_gives_way_to_the_table(line: str) -> None:
    """A ``keys`` that is no table, which the reader refuses, and an ``fmp`` that is no table, a
    key put outside ``[keys]`` say, which the reader does not read, give way to the tables the
    writer writes, so a file that holds either is mended."""
    text = keys_text("new", "premium", f"{line}\nother = 1\n")
    assert tomllib.loads(text) == {"other": 1, "keys": {"fmp": "new"}, "fmp": {"plan": "premium"}}
    assert "SECRET" not in text


def test_a_key_no_toml_file_can_hold_is_refused_without_its_character(settings: Settings) -> None:
    with pytest.raises(ValueError) as raised:
        write_keys_file(settings, "kk\udc80zz", "ultimate")
    assert "\udc80" not in str(raised.value) and "\\udc80" not in str(raised.value)
    assert "kk" not in str(raised.value) and "zz" not in str(raised.value)
    assert raised.value.__suppress_context__  # nor the encoder's, which holds the key
    assert not (settings.config_dir / "keys.toml").exists()


def test_a_file_already_there_that_is_not_utf_8_is_refused_without_its_bytes(
    settings: Settings,
) -> None:
    settings.config_dir.mkdir(parents=True)
    path = settings.config_dir / "keys.toml"
    path.write_bytes(b'[keys]\nfmp = "SECRET\xff"\n')
    with pytest.raises(ValueError) as raised:
        write_keys_file(settings, "new", "ultimate")
    assert str(raised.value) == "the keys file is not valid TOML"
    assert raised.value.__suppress_context__  # nor the decoder's, which quotes the byte
    assert path.read_bytes() == b'[keys]\nfmp = "SECRET\xff"\n'


def test_a_write_that_fails_to_replace_leaves_the_file_and_no_temporary(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings.config_dir.mkdir(parents=True)
    path = settings.config_dir / "keys.toml"
    path.write_text('[keys]\nfmp = "old"\n', encoding="utf-8")

    def refuse(source: str, target: Path) -> None:
        raise OSError("the disk refused")

    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(OSError, match="the disk refused"):
        write_keys_file(settings, "new", "ultimate")
    assert path.read_text(encoding="utf-8") == '[keys]\nfmp = "old"\n'
    assert os.listdir(settings.config_dir) == ["keys.toml"]


@needs_linux_file_modes
def test_a_folder_already_there_keeps_its_mode_and_an_old_file_others_could_read_is_shut(
    settings: Settings,
) -> None:
    settings.config_dir.mkdir(parents=True)
    settings.config_dir.chmod(0o755)
    path = settings.config_dir / "keys.toml"
    path.write_text('[keys]\nfmp = "old"\n', encoding="utf-8")
    path.chmod(0o644)
    write_keys_file(settings, "new", "ultimate")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(settings.config_dir.stat().st_mode) == 0o755
