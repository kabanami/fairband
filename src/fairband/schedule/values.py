"""The schedule file (spec 2026-11-27 automatic refresh, 4.5): the values of the Settings page's
block Automatic updates, in ``schedule.json`` in the config folder beside ``keys.toml``. It is not
the ``settings`` table, whose rows overlay the policy and feed the settings hash: a schedule value
moves no value and admits no company.

The file is one JSON object: ``automatic``, true or false, the switch that stops every automatic
call to FMP; ``price_seconds``, a whole number from 5 to 300, the seconds between the page's price
updates; ``full_days``, a whole number from 1 to 30, the days between full refreshes; and
``full_time``, the full refresh's time of day by the computer's clock, text of ``HH:MM`` from
``00:00`` to ``23:59``, which ``time_of_day`` reads. A name left out has its default, and no file
is every default: a file written before the last two names were added reads with their defaults.

``read_schedule_file`` reads the file at each call and keeps no copy, so a change takes effect at
once, and it never raises. A file the server cannot use answers every default and one sentence,
whatever the fault: the file cannot be read, is not UTF-8 or not JSON, holds no object, holds a
name it does not know, or holds a value that breaks a rule of ``check_value``. The switch alone
survives such a file: where it is a JSON object whose ``automatic`` is exactly ``false``, the read
answers every default but the switch, which stays off, and its own sentence says so, since the
defaults would turn automatic updates on, and with them a full refresh of every company that is
due. A switch of any other value (the text ``"false"``, ``0``) takes every default.

``write_schedule_file`` lays its changes over what ``read_schedule_file`` answers: the file as it
is now, or, where the server cannot use the file, the defaults with the switch as that read keeps
it, so a save in the Settings block after a file that turned the switch off keeps it off. It
checks every name and writes the whole file: every name in the order of ``NAMES``, defaults too,
two spaces of indent and a newline at the end, through a temporary file in the same folder that
replaces the old one whole. It makes the config folder where it is missing. A change it refuses
writes nothing.
"""

import json
import os
import re
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import time
from pathlib import Path
from typing import Any

FILE_NAME = "schedule.json"
# The file's order and the form's.
NAMES = ("automatic", "price_seconds", "full_days", "full_time")
DEFAULTS: dict[str, Any] = {
    "automatic": True,
    "price_seconds": 10,
    "full_days": 7,
    "full_time": "02:00",
}
# The seconds between price updates: the least and the most, both kept.
PRICE_SECONDS_RANGE = (5, 300)
# The days between full refreshes: the least and the most, both kept.
FULL_DAYS_RANGE = (1, 30)

_BROKEN = f"{FILE_NAME} could not be read: the defaults apply."
# The sentence of such a file that turned the switch off, which stays off.
_BROKEN_OFF = f"{FILE_NAME} could not be read: the defaults apply, and automatic updates stay off."


@dataclass(frozen=True)
class ScheduleFile:
    """The schedule file's values, one for each of ``NAMES``, and ``error``: the sentence of a file
    the server cannot use, whose values are then the defaults, the switch off where that file
    turned it off; ``None`` for a file it can use and for no file."""

    values: dict[str, Any]
    error: str | None


def check_value(name: str, value: object) -> str | None:
    """The rule that ``value`` breaks at ``name``, as the words that follow ``<name>: ``; ``None``
    when it breaks none. A name not in ``NAMES`` is a ``KeyError``."""
    return _RULES[name](value)


def read_schedule_file(config_dir: Path) -> ScheduleFile:
    """The schedule file in ``config_dir`` as it is now: its values, every default where there is
    no file, or every default and the one sentence where the server cannot use it; but where that
    file is a JSON object whose ``automatic`` is ``false``, the switch stays off, with a sentence
    that says so. It never raises."""
    try:
        data = (config_dir / FILE_NAME).read_bytes()
    except FileNotFoundError:
        return ScheduleFile(values=dict(DEFAULTS), error=None)
    except OSError:
        return ScheduleFile(values=dict(DEFAULTS), error=_BROKEN)
    document = _document(data)
    values = _values(document)
    if values is not None:
        return ScheduleFile(values=values, error=None)
    if isinstance(document, dict) and document.get("automatic") is False:
        return ScheduleFile(values=DEFAULTS | {"automatic": False}, error=_BROKEN_OFF)
    return ScheduleFile(values=dict(DEFAULTS), error=_BROKEN)


def write_schedule_file(config_dir: Path, changes: Mapping[str, Any]) -> ScheduleFile:
    """Lay ``changes`` over what ``read_schedule_file`` answers, the file as it is now or the
    defaults where the server cannot use it, the switch kept off where that read keeps it off,
    and write the whole file. A name not in ``NAMES`` and a value that breaks a rule are each a
    ``ValueError`` of ``<name>: <words>``, and nothing is written."""
    for name in changes:
        if name not in NAMES:
            raise ValueError(f"{name}: no such value")
    values = read_schedule_file(config_dir).values | dict(changes)
    for name in NAMES:
        rule = check_value(name, values[name])
        if rule is not None:
            raise ValueError(f"{name}: {rule}")
    _replace(config_dir, _file_text(values).encode("utf-8"))
    return ScheduleFile(values=values, error=None)


def time_of_day(text: str) -> time:
    """The time of a ``full_time`` that ``check_value`` passed, ``HH:MM``."""
    hours, minutes = text.split(":")
    return time(int(hours), int(minutes))


def _document(data: bytes) -> object:
    """The JSON document of the file's bytes ``data``; ``None``, as for ``null``, where they are
    not UTF-8 or not JSON."""
    try:
        return json.loads(data.decode("utf-8"))
    # Not UTF-8, not JSON, or a number of more digits than Python converts, each a ValueError; or
    # nesting deeper than the decoder goes.
    except (ValueError, RecursionError):
        return None


def _values(document: object) -> dict[str, Any] | None:
    """The file's value for each of ``NAMES``, the default where ``document`` holds none; ``None``
    where it is no object, holds a name not in ``NAMES`` or a value that breaks a rule."""
    if not isinstance(document, dict) or any(key not in NAMES for key in document):
        return None
    values = {name: document.get(name, DEFAULTS[name]) for name in NAMES}
    if any(check_value(name, value) is not None for name, value in values.items()):
        return None
    return values


def _file_text(values: Mapping[str, Any]) -> str:
    """The whole file: every name in the order of ``NAMES``, two spaces of indent and a newline at
    the end."""
    return json.dumps({name: values[name] for name in NAMES}, indent=2) + "\n"


def _replace(config_dir: Path, body: bytes) -> None:
    """Write ``body`` to a temporary file in ``config_dir`` and put it in the schedule file's place
    whole; on any failure the temporary file is removed."""
    config_dir.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=config_dir, prefix=f".{FILE_NAME}.", suffix=".part")
    try:
        with os.fdopen(handle, "wb") as temporary:
            temporary.write(body)
        os.replace(name, config_dir / FILE_NAME)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def _switch(value: object) -> str | None:
    return None if isinstance(value, bool) else "must be true or false"


def _whole_number(value: object, least: int, most: int) -> str | None:
    # A bool is an int to Python; here it is no whole number.
    if isinstance(value, int) and not isinstance(value, bool) and least <= value <= most:
        return None
    return f"must be a whole number from {least} to {most}"


def _price_seconds(value: object) -> str | None:
    return _whole_number(value, *PRICE_SECONDS_RANGE)


def _full_days(value: object) -> str | None:
    return _whole_number(value, *FULL_DAYS_RANGE)


def _full_time(value: object) -> str | None:
    # Two ASCII digits each side and nothing more: no space, no seconds, no line's end.
    if isinstance(value, str) and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        return None
    return "must be a time as HH:MM, from 00:00 to 23:59"


_RULES: dict[str, Callable[[object], str | None]] = {
    "automatic": _switch,
    "price_seconds": _price_seconds,
    "full_days": _full_days,
    "full_time": _full_time,
}
