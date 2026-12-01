"""The values of ``schedule.json`` (spec 2026-11-27 automatic refresh, 4.5): the switch
``automatic``, the seconds between price updates, the days between full refreshes and their time of
day, their defaults and rules, the sentence a file a hand broke reads as and the switch such a file
keeps off, and the write that lays changes over the file as it is now. Every file lives in a
temporary config folder."""

import os
from datetime import time
from pathlib import Path

import pytest

from fairband.schedule.values import (
    DEFAULTS,
    FILE_NAME,
    NAMES,
    ScheduleFile,
    check_value,
    read_schedule_file,
    time_of_day,
    write_schedule_file,
)

BROKE = "schedule.json could not be read: the defaults apply."
OFF = "schedule.json could not be read: the defaults apply, and automatic updates stay off."


def test_the_names_and_their_defaults() -> None:
    assert FILE_NAME == "schedule.json"
    assert NAMES == ("automatic", "price_seconds", "full_days", "full_time")
    assert DEFAULTS == {
        "automatic": True,
        "price_seconds": 10,
        "full_days": 7,
        "full_time": "02:00",
    }
    assert [check_value(name, DEFAULTS[name]) for name in NAMES] == [None, None, None, None]


def test_no_file_gives_the_defaults(tmp_path: Path) -> None:
    assert read_schedule_file(tmp_path) == ScheduleFile(
        {"automatic": True, "price_seconds": 10, "full_days": 7, "full_time": "02:00"}, None
    )


def test_no_config_folder_gives_the_defaults(tmp_path: Path) -> None:
    assert read_schedule_file(tmp_path / "missing") == ScheduleFile(DEFAULTS, None)


def test_a_value_the_file_lacks_takes_its_default(tmp_path: Path) -> None:
    (tmp_path / FILE_NAME).write_text('{"price_seconds": 30}', encoding="utf-8")
    found = read_schedule_file(tmp_path)
    assert found == ScheduleFile(DEFAULTS | {"price_seconds": 30}, None)
    assert list(found.values) == list(NAMES)


def test_a_write_keeps_the_other_value(tmp_path: Path) -> None:
    write_schedule_file(tmp_path, {"price_seconds": 30})
    write_schedule_file(tmp_path, {"automatic": False})
    assert read_schedule_file(tmp_path).values == DEFAULTS | {
        "automatic": False,
        "price_seconds": 30,
    }


def test_a_write_answers_the_file_as_written(tmp_path: Path) -> None:
    written = write_schedule_file(tmp_path, {"price_seconds": 300})
    assert written == ScheduleFile(DEFAULTS | {"price_seconds": 300}, None)
    assert read_schedule_file(tmp_path) == written


@pytest.mark.parametrize("value", [5, 300])
def test_the_ends_of_the_interval_are_kept(tmp_path: Path, value: int) -> None:
    write_schedule_file(tmp_path, {"price_seconds": value})
    assert read_schedule_file(tmp_path).values["price_seconds"] == value


@pytest.mark.parametrize("value", [4, 301, 10.5, "10", True, None])
def test_the_interval_is_a_whole_number_from_5_to_300(tmp_path: Path, value: object) -> None:
    with pytest.raises(ValueError, match="price_seconds: must be a whole number from 5 to 300"):
        write_schedule_file(tmp_path, {"price_seconds": value})


@pytest.mark.parametrize(
    ("name", "value"),
    [("full_days", 1), ("full_days", 30), ("full_time", "00:00"), ("full_time", "23:59")],
)
def test_the_ends_of_the_days_and_of_the_clock_are_kept(
    tmp_path: Path, name: str, value: object
) -> None:
    write_schedule_file(tmp_path, {name: value})
    assert read_schedule_file(tmp_path).values[name] == value


@pytest.mark.parametrize("value", [0, 31, 7.0, "7", True, None])
def test_the_days_are_a_whole_number_from_1_to_30(tmp_path: Path, value: object) -> None:
    with pytest.raises(ValueError, match="full_days: must be a whole number from 1 to 30"):
        write_schedule_file(tmp_path, {"full_days": value})


@pytest.mark.parametrize("value", ["24:00", "2:00", "02:60", "0200", "02:00:00", " 02:00", 2, None])
def test_the_time_is_hh_mm_of_a_24_hour_clock(tmp_path: Path, value: object) -> None:
    with pytest.raises(ValueError, match="full_time: must be a time as HH:MM, from 00:00 to 23:59"):
        write_schedule_file(tmp_path, {"full_time": value})


def test_time_of_day_reads_a_checked_value() -> None:
    assert time_of_day("02:00") == time(2, 0)
    assert time_of_day("23:59") == time(23, 59)


@pytest.mark.parametrize("value", [0, 1, "true", None])
def test_the_switch_is_true_or_false(tmp_path: Path, value: object) -> None:
    with pytest.raises(ValueError, match="automatic: must be true or false"):
        write_schedule_file(tmp_path, {"automatic": value})


def test_an_unknown_name_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="full_at: no such value"):
        write_schedule_file(tmp_path, {"full_at": "02:00"})


def test_a_write_writes_the_whole_file_and_makes_the_folder(tmp_path: Path) -> None:
    """Every name in the order of ``NAMES``, the default too, two spaces of indent and a newline
    at the end; no temporary file is left beside it."""
    config_dir = tmp_path / ".config" / "fairband"
    write_schedule_file(config_dir, {"automatic": False})
    text = (config_dir / FILE_NAME).read_text(encoding="utf-8")
    assert text == (
        '{\n  "automatic": false,\n  "price_seconds": 10,\n  "full_days": 7,\n'
        '  "full_time": "02:00"\n}\n'
    )
    assert os.listdir(config_dir) == [FILE_NAME]


def test_the_file_is_written_with_all_four_names_in_order(tmp_path: Path) -> None:
    write_schedule_file(tmp_path, {"full_time": "23:59", "full_days": 1})
    assert (tmp_path / FILE_NAME).read_text(encoding="utf-8") == (
        '{\n  "automatic": true,\n  "price_seconds": 10,\n  "full_days": 1,\n'
        '  "full_time": "23:59"\n}\n'
    )


def test_a_file_of_part_1_takes_the_two_defaults(tmp_path: Path) -> None:
    (tmp_path / FILE_NAME).write_text(
        '{"automatic": false, "price_seconds": 5}\n', encoding="utf-8"
    )
    read = read_schedule_file(tmp_path)
    assert read.error is None
    assert read.values == {
        "automatic": False,
        "price_seconds": 5,
        "full_days": 7,
        "full_time": "02:00",
    }


def test_a_refused_write_writes_nothing(tmp_path: Path) -> None:
    path = tmp_path / FILE_NAME
    path.write_text('{"price_seconds": 30}', encoding="utf-8")
    with pytest.raises(ValueError):
        write_schedule_file(tmp_path, {"automatic": False, "price_seconds": 4})
    assert path.read_text(encoding="utf-8") == '{"price_seconds": 30}'
    assert os.listdir(tmp_path) == [FILE_NAME]


def test_a_refused_write_with_no_file_makes_no_folder(tmp_path: Path) -> None:
    config_dir = tmp_path / "fairband"
    with pytest.raises(ValueError):
        write_schedule_file(config_dir, {"price_seconds": 301})
    assert not config_dir.exists()


@pytest.mark.parametrize("text", ["{not json", "[1, 2]", '{"price_seconds": 4}'])
def test_a_file_a_hand_broke_gives_the_defaults_and_one_sentence(tmp_path: Path, text: str) -> None:
    (tmp_path / "schedule.json").write_text(text, encoding="utf-8")
    found = read_schedule_file(tmp_path)
    assert found.values == DEFAULTS
    assert found.error == "schedule.json could not be read: the defaults apply."


@pytest.mark.parametrize(
    "text",
    [
        "",
        "null",
        '{"price_seconds": 301}',
        '{"price_seconds": "10"}',  # a string for a number
        '{"price_seconds": 10.0}',
        '{"price_seconds": true}',
        '{"automatic": 1}',
        '{"automatic": null}',
        '{"automatic": true, "price_second": 30}',  # a name the file does not know
        '{"price_seconds": ' + "1" * 5000 + "}",  # more digits than Python converts
        "[" * 100_000,  # nesting deeper than the decoder goes
    ],
)
def test_any_unusable_value_gives_every_default_and_the_sentence(tmp_path: Path, text: str) -> None:
    (tmp_path / FILE_NAME).write_text(text, encoding="utf-8")
    assert read_schedule_file(tmp_path) == ScheduleFile(DEFAULTS, BROKE)


@pytest.mark.parametrize(
    "text",
    [
        '{"automatic": false, "price_seconds": 30, "full_time": "2:00"}',
        '{"automatic": false, "price_second": 30}',  # a name the file does not know
    ],
)
def test_a_file_that_turns_the_switch_off_keeps_it_off_where_it_is_unusable(
    tmp_path: Path, text: str
) -> None:
    """A file the server cannot use whose ``automatic`` is ``false``: the switch alone survives,
    off, since the defaults would start a full refresh of every company, and its own sentence
    says so."""
    (tmp_path / FILE_NAME).write_text(text, encoding="utf-8")
    assert read_schedule_file(tmp_path) == ScheduleFile(DEFAULTS | {"automatic": False}, OFF)


@pytest.mark.parametrize(
    "text",
    ['{"automatic": "false", "price_seconds": 30}', '{"automatic": 0, "price_seconds": 30}'],
)
def test_a_switch_that_is_not_exactly_false_takes_every_default(tmp_path: Path, text: str) -> None:
    (tmp_path / FILE_NAME).write_text(text, encoding="utf-8")
    assert read_schedule_file(tmp_path) == ScheduleFile(DEFAULTS, BROKE)


def test_a_file_that_is_not_utf8_gives_the_defaults_and_the_sentence(tmp_path: Path) -> None:
    (tmp_path / FILE_NAME).write_bytes(b'{"automatic": "\xe9"}')
    assert read_schedule_file(tmp_path) == ScheduleFile(DEFAULTS, BROKE)


def test_a_folder_in_the_files_place_gives_the_defaults_and_the_sentence(tmp_path: Path) -> None:
    (tmp_path / FILE_NAME).mkdir()
    assert read_schedule_file(tmp_path) == ScheduleFile(DEFAULTS, BROKE)


def test_a_write_over_a_broken_file_starts_from_the_defaults(tmp_path: Path) -> None:
    (tmp_path / FILE_NAME).write_text('{"automatic": true, "price_seconds": 4}', encoding="utf-8")
    written = write_schedule_file(tmp_path, {"price_seconds": 30})
    assert written == ScheduleFile(DEFAULTS | {"price_seconds": 30}, None)
    assert read_schedule_file(tmp_path) == written


def test_a_write_over_a_broken_file_that_turned_the_switch_off_keeps_it_off(
    tmp_path: Path,
) -> None:
    """The write lays its changes over what the read answers, so a save in the Settings block
    after such a file writes the switch off."""
    (tmp_path / FILE_NAME).write_text('{"automatic": false, "price_seconds": 4}', encoding="utf-8")
    written = write_schedule_file(tmp_path, {"price_seconds": 30})
    assert written == ScheduleFile(DEFAULTS | {"automatic": False, "price_seconds": 30}, None)
    assert read_schedule_file(tmp_path) == written


def test_a_write_that_fails_to_replace_leaves_the_file_and_no_temporary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / FILE_NAME
    path.write_text('{"price_seconds": 30}', encoding="utf-8")

    def refuse(source: str, target: str) -> None:
        raise OSError("the disk refused")

    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(OSError, match="the disk refused"):
        write_schedule_file(tmp_path, {"automatic": False})
    assert path.read_text(encoding="utf-8") == '{"price_seconds": 30}'
    assert os.listdir(tmp_path) == [FILE_NAME]
