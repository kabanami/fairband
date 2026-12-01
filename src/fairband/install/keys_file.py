"""The keys file's writer (spec 2026-11-27 automatic refresh, 4.7): the text of ``keys.toml``,
which ``fairband.config`` reads, and the write that puts it in place.

``keys_text`` writes the FMP key as ``fmp`` under ``[keys]`` and its plan as ``plan`` under
``[fmp]``, the plan's own word as ``fairband.plans`` holds it, whatever the case and the space of
the word it is given. Given the text of a file already there, it keeps every other name of it, the
file being written again from the values ``tomllib`` reads, so the old file's comments are lost. A
keys file holds strings, numbers and booleans, at its top or in a table: those forms alone are
written, by hand, since ``tomllib`` only reads, and a value of another form (an array, a date, a
time, a table within a table) is refused. A string is a TOML basic string with its quotes,
backslashes and control characters escaped, so any key reads back the same.

``write_keys_file`` writes that text to a temporary file in the config folder, which
``tempfile.mkstemp`` makes with mode 600 from its first byte, and puts it in the keys file's place
whole. It makes the config folder where it is missing, with mode 700. On Windows a mode means
nothing and does no harm.

No error names a value: not the key, not a value of the old file, not a line of it.
"""

import os
import re
import tempfile
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from fairband.config import Settings, keys_path
from fairband.plans import PLAN_NAMES, plan_named

_NOT_TOML = "the keys file is not valid TOML"
# A name TOML writes bare; any other is written as a basic string.
_BARE_NAME = re.compile(r"[A-Za-z0-9_-]+")
# The characters a TOML basic string escapes by a short form; any other control character takes
# the form \uXXXX.
_SHORT_ESCAPES = {
    '"': '\\"',
    "\\": "\\\\",
    "\b": "\\b",
    "\t": "\\t",
    "\n": "\\n",
    "\f": "\\f",
    "\r": "\\r",
}


def keys_text(key: str, plan: str, before: str | None = None) -> str:
    """The keys file's whole text: ``key`` as ``fmp`` under ``[keys]`` and the plan that ``plan``
    names as ``plan`` under ``[fmp]``. With ``before``, the text of a file already there, every
    other table and name of it is kept in its order, as ``tomllib`` reads it, and its comments are
    lost: the file is written again from its values. A ``keys`` or an ``fmp`` of it that is no
    table gives way to the table, as the reader refuses the one and does not read the other.

    A word that names no plan, a key that holds a character no TOML file can hold, a ``before``
    that is no TOML and a value of ``before`` of a form not written are each a ``ValueError``,
    which names no value; the last names its table and its name."""
    found = plan_named(plan)
    if found is None:
        raise ValueError(f"the plan must be {PLAN_NAMES}")
    try:
        key.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("the key holds a character no TOML file can hold") from None
    document = _document(before)
    for table, name, value in (("keys", "fmp", key), ("fmp", "plan", found.name)):
        if not isinstance(document.get(table), dict):
            document[table] = {}
        document[table][name] = value
    top = {name: value for name, value in document.items() if not isinstance(value, dict)}
    blocks = [_lines(top, None)] if top else []
    blocks += [
        f"[{_name(name)}]\n{_lines(value, name)}"
        for name, value in document.items()
        if isinstance(value, dict)
    ]
    return "\n".join(blocks)


def write_keys_file(settings: Settings, key: str, plan: str) -> Path:
    """Write the text ``keys_text`` gives over the keys file, whose other names it keeps, and
    answer the file's path. The config folder is made where it is missing, with mode 700; one
    already there keeps its mode. The text goes to a temporary file in that folder, mode 600 from
    its first byte, which takes the keys file's place whole; on any failure it is removed. Each
    refusal of ``keys_text`` comes before anything is written, and an old file that is not UTF-8
    is refused as one that is no TOML."""
    path = keys_path(settings)
    text = keys_text(key, plan, _old_text(path))
    os.makedirs(settings.config_dir, mode=0o700, exist_ok=True)
    handle, name = tempfile.mkstemp(
        dir=settings.config_dir, prefix=f".{path.name}.", suffix=".part"
    )
    try:
        with os.fdopen(handle, "wb") as temporary:
            temporary.write(text.encode("utf-8"))
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    return path


def _old_text(path: Path) -> str | None:
    """The text of the keys file at ``path``; ``None`` without one."""
    try:
        body = path.read_bytes()
    except FileNotFoundError:
        return None
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(_NOT_TOML) from None


def _document(before: str | None) -> dict[str, Any]:
    """``before`` parsed; empty without it. Its error is in words of its own, never the parser's,
    which can quote the line."""
    if before is None:
        return {}
    try:
        return tomllib.loads(before)
    except tomllib.TOMLDecodeError:
        raise ValueError(_NOT_TOML) from None


def _lines(values: Mapping[str, Any], table: str | None) -> str:
    """One line ``name = value`` for each of ``values``, of the table ``table`` or of the top of
    the file where it is ``None``."""
    lines = []
    for name, value in values.items():
        where = name if table is None else f"{table}.{name}"
        lines.append(f"{_name(name)} = {_value(value, where)}\n")
    return "".join(lines)


def _value(value: object, where: str) -> str:
    """``value`` as TOML writes it: a string, a whole number, a number with a fraction or a
    boolean. Any other form is a ``ValueError`` that names ``where`` alone."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, str):
        return _string(value)
    raise ValueError(
        f"{where} in the keys file is an array, a date, a time or a table within a table, "
        "which the writer does not keep"
    )


def _name(name: str) -> str:
    """A name of a table or of a value: bare where TOML allows, else a basic string."""
    return name if _BARE_NAME.fullmatch(name) else _string(name)


def _string(text: str) -> str:
    """``text`` as a TOML basic string, its quotes, backslashes and control characters escaped."""
    return '"' + "".join(_escaped(char) for char in text) + '"'


def _escaped(char: str) -> str:
    if char in _SHORT_ESCAPES:
        return _SHORT_ESCAPES[char]
    if char < " " or char == "\x7f":
        return f"\\u{ord(char):04X}"
    return char
