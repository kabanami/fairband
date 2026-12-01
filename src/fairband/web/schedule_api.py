"""The Automatic updates block's routes (spec 2026-11-27 automatic refresh, 4.5): the form of
``schedule.json`` in the config folder (``fairband.schedule.values``), and its save. The file is
not the ``settings`` table: the routes read and write no database and move no settings hash.

``GET /api/schedule`` reads the file at each request and answers the form: ``fileError``, the
sentence of a file the server cannot use, whose fields then read the defaults, or ``None``; and
``fields``, one for each name in the file's order, with its label, line of help, value, default and
range (``None`` for the switch). The read is a GET and needs no ``X-Fairband-Request`` header; a
bad file is a 200 with ``fileError``, never a 500.

``PUT /api/schedule`` with ``{"changes": {<name>: <value>}}`` lays the changes over the file as it
is now, not as the form read it, writes the whole file and answers the form again. It applies
every change or none, and like every write needs the ``X-Fairband-Request`` header (``app``, D11).
Two 400s come first, from FastAPI's reading of the request: an agent's request with no
``X-Fairband-Actor`` header (``identity.writer_of``), and a body of the wrong shape. Then its
refusals, the first that applies in this order, each with nothing written:

- a request with the agent's principal header: 403, "the Automatic updates section is the
  owner's", before the file is read;
- a name not in the file: 400, "<name>: no such value";
- a value that breaks a rule: 400, "<name>: <words>", the schedule file's sentence.
"""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from fairband.schedule.values import (
    DEFAULTS,
    FULL_DAYS_RANGE,
    NAMES,
    PRICE_SECONDS_RANGE,
    ScheduleFile,
    read_schedule_file,
    write_schedule_file,
)
from fairband.web.launch_api import WriterOf

OWNERS = "the Automatic updates section is the owner's"
# Each name's label and line of help, in the order of ``NAMES``.
_FIELDS: dict[str, tuple[str, str]] = {
    "automatic": (
        "Automatic updates",
        "Fairband reads prices and new data by itself. Off stops every automatic call to FMP.",
    ),
    "price_seconds": (
        "Seconds between price updates",
        "How often the page asks for new prices while it is shown in trading hours.",
    ),
    "full_days": (
        "Days between full refreshes",
        "A full refresh reads every company's data again.",
    ),
    "full_time": (
        "Time of day of the full refresh",
        "By the computer's clock. A server that was off at that time runs it at its next start.",
    ),
}
_RANGES = {
    "price_seconds": "{} to {}".format(*PRICE_SECONDS_RANGE),
    "full_days": "{} to {}".format(*FULL_DAYS_RANGE),
    "full_time": "00:00 to 23:59",
}


class SchedulePut(BaseModel):
    changes: dict[str, Any]


def form_json(found: ScheduleFile) -> dict[str, Any]:
    """The form of the schedule file ``found``."""
    return {
        "fileError": found.error,
        "fields": [
            {
                "name": name,
                "label": _FIELDS[name][0],
                "help": _FIELDS[name][1],
                "value": found.values[name],
                "default": DEFAULTS[name],
                "range": _RANGES.get(name),
            }
            for name in NAMES
        ],
    }


def add_schedule_routes(app: FastAPI, config_dir: Path) -> None:
    """Register the Automatic updates block's read and save over the schedule file in
    ``config_dir``."""

    @app.get("/api/schedule")
    def get_schedule() -> dict[str, Any]:
        return form_json(read_schedule_file(config_dir))

    @app.put("/api/schedule")
    def put_schedule(payload: SchedulePut, writer: WriterOf) -> dict[str, Any]:
        """Apply the changes over the file as it is now, all or none."""
        if writer.principal == "agent":
            raise HTTPException(403, OWNERS)
        try:
            written = write_schedule_file(config_dir, payload.changes)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        return form_json(written)
