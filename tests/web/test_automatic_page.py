"""The Automatic updates block of the Settings page (spec 2026-11-27 automatic refresh, 4.5): the
form of ``GET /api/schedule``, the switch Automatic updates, the Seconds between price updates, the
Days between full refreshes and the Time of day of the full refresh, each saved as it is made by
``PUT /api/schedule``. ``automatic.js``'s block runs in node
(``support.page``) on a state the test gives, and the tests read the tree it draws; its writes
are driven in node too, through ``tests/web/automatic.mjs``, which answers each save as a step
says, and read from the file; settings.js's wiring and the page's script order are read from the
files, as ``tests/web/test_agents_page.py`` reads the Agents section's."""

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from support.page import BUNDLE, NODE, STATIC, classed, elements, node, text
from support.web import _static_file

from fairband.schedule.values import read_schedule_file
from fairband.web.schedule_api import form_json

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

AUTOMATIC = STATIC / "automatic.js"
DRIVER = Path(__file__).parent / "automatic.mjs"
REFUSED = "price_seconds: must be a whole number from 5 to 300"
BROKEN = "schedule.json could not be read: the defaults apply."

FORM: dict[str, Any] = {
    "fileError": None,
    "fields": [
        {
            "name": "automatic",
            "label": "Automatic updates",
            "help": "…",
            "value": True,
            "default": True,
            "range": None,
        },
        {
            "name": "price_seconds",
            "label": "Seconds between price updates",
            "help": "…",
            "value": 30,
            "default": 10,
            "range": "5 to 300",
        },
    ],
}
# The full refresh's two values (spec 2026-11-27 automatic refresh, 4.5), after the first two in
# the file's order, and the form with all four, as the server answers it now.
FULL_FIELDS: list[dict[str, Any]] = [
    {
        "name": "full_days",
        "label": "Days between full refreshes",
        "help": "…",
        "value": 7,
        "default": 7,
        "range": "1 to 30",
    },
    {
        "name": "full_time",
        "label": "Time of day of the full refresh",
        "help": "…",
        "value": "02:00",
        "default": "02:00",
        "range": "00:00 to 23:59",
    },
]
FOUR: dict[str, Any] = FORM | {"fields": FORM["fields"] + FULL_FIELDS}
TIME_REFUSED = "full_time: must be a time as HH:MM, from 00:00 to 23:59"


def _state(form: dict[str, Any] | None, **given: Any) -> dict[str, Any]:
    """The block's state with ``form`` loaded and nothing in flight, typed or refused, but what
    ``given`` sets."""
    state: dict[str, Any] = {"form": form, "failed": None, "pending": {}, "text": {}, "error": {}}
    return state | given


def _section(form: dict[str, Any] | None, **given: Any) -> Any:
    """The tree the block draws on ``form`` and the state ``given``, as ``section`` draws the
    block's own."""
    return node("automatic.block", [_state(form, **given)], AUTOMATIC)


def _find(tree: Any, selector: str) -> list[dict[str, Any]]:
    """The elements of ``tree`` that ``selector`` names, a tag and its classes
    ("p.app-set__error", ".app-set__label", "h2"), in order."""
    tag, *names = selector.split(".")
    return [
        e
        for e in elements(tree)
        if (not tag or e.get("type") == tag)
        and set(names) <= set(str(e["props"].get("className") or "").split())
    ]


def _text(tree: Any, selector: str) -> str:
    """The text of the one element of ``tree`` that ``selector`` names."""
    [found] = _find(tree, selector)
    return text(found)


def _rows(tree: Any) -> list[dict[str, Any]]:
    """Each row as the reader sees it: its label, its control's kind and what it holds, the
    default, the range where it has one, and whether Reset stands."""
    rows = []
    for row in classed(tree, "app-set__row"):
        [control] = _find(row, "input")
        kind = control["props"]["type"]
        seen: dict[str, Any] = {"label": _text(row, ".app-set__label"), "control": kind}
        if kind == "checkbox":
            seen["checked"] = control["props"]["checked"]
        else:
            seen["value"] = control["props"]["value"]
        seen["meta"] = _text(row, "p.app-set__meta")
        ranges = _find(row, "p.app-set__range")
        if ranges:
            [seen["range"]] = [text(found) for found in ranges]
        seen["reset"] = bool(classed(row, "app-set__reset"))
        rows.append(seen)
    return rows


def _function(script: str, name: str) -> str:
    """The text of the script's ``function <name>(``, to its closing brace."""
    start = script.index(f"  function {name}(")
    return script[start : script.index("\n  }\n", start)]


def _in_order(within: str, *parts: str) -> None:
    """Each part is in ``within``, each after the one before it."""
    at = [within.index(part) for part in parts]
    assert at == sorted(at), [parts[i] for i in range(len(parts) - 1) if at[i] > at[i + 1]]


# ---------------------------------------------------------------------------------- the block


def test_the_block_draws_a_switch_and_a_number_with_their_defaults() -> None:
    tree = _section(FORM)
    assert _text(tree, "h2") == "Automatic updates"
    assert _rows(tree) == [
        {
            "label": "Automatic updates",
            "control": "checkbox",
            "checked": True,
            "meta": "default on",
            "reset": False,
        },
        {
            "label": "Seconds between price updates",
            "control": "text",
            "value": "30",
            "meta": "default 10",
            "range": "5 to 300",
            "reset": True,
        },
    ]


def test_each_row_is_laid_out_as_a_valuation_setting_s() -> None:
    """The block is a section of the Settings page under its own head, its rows in the valuation
    settings' markup: the label tied to the control, the server's line of help under it and tied
    to the control too; the switch the page's own checkbox, the number a field in the numeric
    style with its unit after it."""
    tree = _section(FORM)
    [section] = _find(tree, "section.app-set.app-automatic")
    assert section["props"]["aria-labelledby"] == "set-group-automatic"
    [head] = _find(tree, "h2.title.app-set__head")
    assert head["props"]["id"] == "set-group-automatic"
    switch, number = classed(tree, "app-set__row")
    for row, field in zip((switch, number), FORM["fields"], strict=True):
        [label] = _find(row, "label.body.app-set__label")
        [control] = _find(row, "input")
        assert label["props"]["htmlFor"] == control["props"]["id"]
        [what] = _find(row, "p.caption.app-set__what")
        assert text(what) == field["help"]
        assert control["props"]["aria-describedby"] == what["props"]["id"]
    [box] = _find(switch, "label.control.app-set__check")
    assert [e["props"]["type"] for e in _find(box, "input")] == ["checkbox"]
    [field] = _find(number, "input.control.app-field.app-set__num")
    assert field["props"]["inputMode"] == "numeric"
    [unit] = _find(number, "span.control.app-set__unit")
    assert text(unit).strip() == "seconds"
    # Each control and its unit's slot share one part, so the box's right edge and the number
    # field's line up with the valuation rows' fields.
    for row in (switch, number):
        [part] = _find(row, "span.app-set__part")
        [control] = _find(row, "input")
        assert len(_find(part, "span.control.app-set__unit.app-set__end")) == 1
        assert control in list(elements(part))
    assert text(_find(switch, "span.app-set__end")) == ""
    assert [text(button) for button in classed(number, "app-set__reset")] == ["Reset"]


def test_the_block_draws_four_rows_in_the_file_s_order() -> None:
    """The full refresh's two values follow the first two, in the file's order: the days a field
    with its unit, the time a field with none, each with its default beside it and its range."""
    tree = _section(FOUR)
    rows = _rows(tree)
    assert [row["label"] for row in rows] == [
        "Automatic updates",
        "Seconds between price updates",
        "Days between full refreshes",
        "Time of day of the full refresh",
    ]
    assert rows[2:] == [
        {
            "label": "Days between full refreshes",
            "control": "text",
            "value": "7",
            "meta": "default 7",
            "range": "1 to 30",
            "reset": False,
        },
        {
            "label": "Time of day of the full refresh",
            "control": "text",
            "value": "02:00",
            "meta": "default 02:00",
            "range": "00:00 to 23:59",
            "reset": False,
        },
    ]
    _, _, days, time = classed(tree, "app-set__row")
    [unit] = _find(days, "span.control.app-set__unit")
    assert text(unit).strip() == "days"
    assert text(_find(time, "span.app-set__end")) == ""


def test_the_time_is_a_text_field_and_not_a_numeric_one() -> None:
    """The control follows the type of the field's default: the time's, text, is a text field
    with no numeric keyboard, in the fields' style so their right edges line up; the seconds and
    the days, numbers, keep theirs."""
    _, seconds, days, time = classed(_section(FOUR), "app-set__row")
    for row in (seconds, days):
        [field] = _find(row, "input.control.app-field.app-set__num")
        assert (field["props"]["type"], field["props"]["inputMode"]) == ("text", "numeric")
    [field] = _find(time, "input.control.app-field.app-set__num")
    assert field["props"]["type"] == "text"
    assert field["props"].get("inputMode") is None


def test_a_broken_file_is_said_once_above_the_rows() -> None:
    tree = _section({**FORM, "fileError": BROKEN})
    assert _text(tree, "p.app-status--caution") == BROKEN
    drawn = list(elements(tree))
    [said] = _find(tree, "p.caption.app-status--caution")
    first = classed(tree, "app-set__row")[0]
    assert drawn.index(said) < drawn.index(first)
    assert not _find(_section(FORM), "p.app-status--caution")


def test_a_refusal_stands_under_its_field_and_the_field_shows_what_the_server_holds() -> None:
    """A refused save's sentence stands under the field it was made in, tied to it, which is
    marked; the field shows the value the server holds, not the one refused."""
    tree = _section(FORM, error={"price_seconds": REFUSED})
    switch, number = classed(tree, "app-set__row")
    assert not _find(switch, "p.app-set__error")
    [error] = _find(number, "p.caption.app-set__error")
    assert text(error) == REFUSED
    [field] = _find(number, "input")
    assert field["props"]["value"] == "30"
    assert field["props"]["aria-invalid"] == "true"
    assert field["props"]["aria-describedby"].split() == [
        "automatic-price_seconds-help",
        error["props"]["id"],
    ]
    [box] = _find(switch, "input")
    assert box["props"]["aria-invalid"] is None


def test_a_value_in_flight_shows_until_its_save_answers() -> None:
    """A tick or a number sent and not yet answered is what its control shows, and Reset stands
    by it: the box unticked off its default, the number at its default with no Reset."""
    pending = {"automatic": {"value": False}, "price_seconds": {"value": 10}}
    switch, number = _rows(_section(FORM, pending=pending))
    assert (switch["checked"], switch["reset"]) == (False, True)
    assert (number["value"], number["reset"]) == ("10", False)


def test_a_typed_number_stays_as_typed_until_it_is_saved() -> None:
    _, number = _rows(_section(FORM, text={"price_seconds": " 4"}))
    assert number["value"] == " 4"


def test_nothing_is_drawn_before_the_form_and_a_failed_load_says_why() -> None:
    assert _section(None) is None
    failed = "The Automatic updates section did not load: the server answered 500. " + (
        "Reload the page to try again."
    )
    tree = _section(None, failed=failed)
    assert _text(tree, "h2") == "Automatic updates"
    assert _text(tree, "p.caption.app-set__error") == failed
    assert not classed(tree, "app-set__row")
    script = _static_file("automatic.js")
    load = _function(script, "load")
    assert "P.getJson(ROUTE)" in load
    assert "var ROUTE = '/api/schedule';" in script
    assert "'The Automatic updates section did not load: ' + err.message + '. ' + AGAIN;" in load
    assert "if (request !== latest) return;" in load


# ---------------------------------------------------------------------------------- the writes


def test_a_change_is_saved_as_it_is_made_with_its_one_name() -> None:
    """A tick of the box saves at once; a text field's text is held as typed and saved at its
    change, as the field is left or Enter pressed, the spaces at its ends taken off: in a number
    field a whole number as its figure, and any other text as it stands, a time's always, for the
    server's rule to refuse in its own words. The control follows the type of the field's
    default: a number's field takes the numeric keyboard, a time's none. Each save puts the one
    name and its value, after the saves made before it, so a quick second change never lands
    first; taken, the form is the answer and the prices are asked for at once; refused, the
    sentence stands under the field and the value in flight goes, so the field shows the
    server's."""
    script = _static_file("automatic.js")
    control = _function(script, "control")
    _in_order(
        control,
        "if (typeof field.default === 'boolean') {",
        "type: 'checkbox',",
        "onChange: function (event) { save(held, field, event.target.checked, redraw); }",
        "var number = typeof field.default === 'number';",
        "type: 'text', inputMode: number ? 'numeric' : null,",
        "held.text[field.name] = event.target.value;",
        "onBlur: function () { commit(held, field, redraw); },",
        "if (event.key === 'Enter') commit(held, field, redraw);",
    )
    commit = _function(script, "commit")
    _in_order(
        commit,
        "var typed = held.text[field.name].trim();",
        "var number = typeof field.default === 'number';",
        "delete held.text[field.name];",
        "if (typed === String(shown(held, field))) redraw();",
        "else save(held, field, number && WHOLE.test(typed) ? Number(typed) : typed, redraw);",
    )
    assert "var UNITS = { price_seconds: ' seconds', full_days: ' days' };" in script
    assert "var WHOLE = /^\\d+$/;" in script
    save = _function(script, "save")
    _in_order(
        save,
        "changes[field.name] = value;",
        "held.pending[field.name] = mine;",
        "writes = writes.then(function () {",
        "return P.api.put(ROUTE, { changes: changes });",
        "if (r.ok) {",
        "held.form = r.body;",
        "if (P.prices) P.prices.ask();",
        "var detail = P.refusalDetail(r);",
        "held.error[field.name] = detail.indexOf(field.name + ': ') === 0 ? detail",
        ": P.refusal('Not saved', r);",
        "held.error[field.name] = 'Not saved: ' + err.message + '.';",
        "if (held.pending[field.name] === mine) delete held.pending[field.name];\n      redraw();",
    )
    assert "var changes = {};" in save
    assert script.count("P.api.put(") == 1


# ------------------------------------------------------------------------- the block, driven


def _drive(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The trace of ``tests/web/automatic.mjs`` on ``steps``, one entry a step."""
    assert NODE is not None
    done = subprocess.run(
        [NODE, str(DRIVER), str(BUNDLE), str(STATIC / "app.js"), str(AUTOMATIC)],
        input=json.dumps(steps),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    trace: list[dict[str, Any]] = json.loads(done.stdout)
    return trace


def _form(seconds: int, automatic: bool = True) -> dict[str, Any]:
    """The form as the server answers it with the file holding ``automatic`` and ``seconds``."""
    switch, number = FORM["fields"]
    return FORM | {"fields": [switch | {"value": automatic}, number | {"value": seconds}]}


def _loaded(seconds: int) -> list[dict[str, Any]]:
    """The view opens and the form lands with ``seconds``."""
    return [{"do": "load"}, {"do": "answer", "status": 200, "body": _form(seconds)}]


def _put(name: str, value: Any) -> list[Any]:
    return ["PUT", "/api/schedule", {"changes": {name: value}}]


def _seconds(entry: dict[str, Any]) -> dict[str, Any]:
    return dict(entry["rows"]["price_seconds"])


REFUSAL = {"do": "answer", "status": 400, "body": {"detail": REFUSED}}
LOST = {"do": "fail", "message": "Failed to fetch"}
NOT_SAVED = "Not saved: Failed to fetch."


@pytest.mark.parametrize("failure", [REFUSAL, LOST], ids=["refused", "network"])
def test_a_failed_save_that_a_later_save_overtook_never_shows(failure: dict[str, Any]) -> None:
    """Refused, then taken: the field at 30, 4 typed and Reset pressed with no Enter, as the
    press first leaves the field, which saves the 4, then saves the default. The 4 fails after the
    10 was made, and the 10 is taken: at the end the field shows 10, the server's, with no
    sentence and no mark, since the failed save was not the field's last."""
    trace = _drive(
        _loaded(30)
        + [
            {"do": "type", "name": "price_seconds", "text": "4"},
            {"do": "leave", "name": "price_seconds"},
            {"do": "reset", "name": "price_seconds"},
            failure,
            {"do": "answer", "status": 200, "body": _form(10)},
        ]
    )
    load, landed, typed, left, reset, failed, taken = trace
    assert load["fetched"] == [["GET", "/api/schedule", None]]
    assert _seconds(landed) == {"shows": "30", "invalid": None, "error": None, "reset": True}
    assert typed["fetched"] == [] and _seconds(typed)["shows"] == "4"
    assert left["fetched"] == [_put("price_seconds", 4)]
    # Reset's save waits for the 4's answer; its value shows meanwhile.
    assert (reset["fetched"], reset["inFlight"]) == ([], 1)
    assert reset["focused"] == "automatic-price_seconds"
    assert _seconds(reset) == {"shows": "10", "invalid": None, "error": None, "reset": False}
    assert failed["fetched"] == [_put("price_seconds", 10)]
    assert _seconds(failed) == {"shows": "10", "invalid": None, "error": None, "reset": False}
    assert _seconds(taken) == {"shows": "10", "invalid": None, "error": None, "reset": False}
    assert (taken["inFlight"], taken["asks"]) == (0, 1)


@pytest.mark.parametrize(
    ("failure", "sentence"), [(REFUSAL, REFUSED), (LOST, NOT_SAVED)], ids=["refused", "network"]
)
def test_a_failed_last_save_shows_its_sentence_over_the_server_s_value(
    failure: dict[str, Any], sentence: str
) -> None:
    """Taken, then refused: the field at 10, 30 saved with Enter, then 4. The 30 is taken, then
    the 4 fails: the field shows what the server holds, 30, marked, with the sentence under it."""
    trace = _drive(
        _loaded(10)
        + [
            {"do": "type", "name": "price_seconds", "text": "30"},
            {"do": "enter", "name": "price_seconds"},
            {"do": "type", "name": "price_seconds", "text": "4"},
            {"do": "enter", "name": "price_seconds"},
            {"do": "answer", "status": 200, "body": _form(30)},
            failure,
        ]
    )
    first, second, taken, failed = trace[3], trace[5], trace[6], trace[7]
    assert first["fetched"] == [_put("price_seconds", 30)]
    assert (second["fetched"], _seconds(second)["shows"]) == ([], "4")
    assert taken["fetched"] == [_put("price_seconds", 4)]
    assert (_seconds(taken)["shows"], _seconds(taken)["error"], taken["asks"]) == ("4", None, 1)
    assert _seconds(failed) == {"shows": "30", "invalid": "true", "error": sentence, "reset": True}
    assert (failed["inFlight"], failed["asks"]) == (0, 1)


def test_a_tick_saves_its_one_name_and_a_taken_save_asks_for_the_prices() -> None:
    """The box saves as it is ticked, the value shown at once; taken, the form is the answer and
    the prices are asked for, so the header follows the switch now."""
    trace = _drive(
        _loaded(10)
        + [
            {"do": "tick", "name": "automatic", "checked": False},
            {"do": "answer", "status": 200, "body": _form(10, automatic=False)},
        ]
    )
    ticked, taken = trace[2], trace[3]
    assert ticked["fetched"] == [_put("automatic", False)]
    assert ticked["rows"]["automatic"]["shows"] is False and ticked["asks"] == 0
    assert taken["rows"]["automatic"] == {
        "shows": False,
        "invalid": None,
        "error": None,
        "reset": True,
    }
    assert taken["asks"] == 1


def _four(**values: Any) -> dict[str, Any]:
    """The form of all four values as the server answers it, with ``values`` over FOUR's."""
    return FOUR | {
        "fields": [
            field | ({"value": values[field["name"]]} if field["name"] in values else {})
            for field in FOUR["fields"]
        ]
    }


def _loaded_four() -> list[dict[str, Any]]:
    """The view opens and the form of all four values lands, the full refresh's at their
    defaults."""
    return [{"do": "load"}, {"do": "answer", "status": 200, "body": FOUR}]


@pytest.mark.parametrize(("typed", "sent"), [(" 03:30 ", "03:30"), ("0330", "0330")])
def test_a_time_is_saved_as_text_when_the_reader_leaves_the_field(typed: str, sent: str) -> None:
    """The time is saved as typed, the spaces at its ends taken off, as the field is left: as
    text, even where it reads as a whole number, which the server's rule then refuses as a time
    in its own words. The value sent shows while its save is in flight."""
    trace = _drive(
        _loaded_four()
        + [
            {"do": "type", "name": "full_time", "text": typed},
            {"do": "leave", "name": "full_time"},
        ]
    )
    typing, left = trace[2], trace[3]
    assert typing["fetched"] == [] and typing["rows"]["full_time"]["shows"] == typed
    assert (left["fetched"], left["inFlight"]) == ([_put("full_time", sent)], 1)
    assert left["rows"]["full_time"]["shows"] == sent


def test_a_refused_time_shows_the_server_s_sentence() -> None:
    """A time the server refuses: its sentence stands under the time's field alone, marked, and
    the field shows what the server holds, as a number's refusal does."""
    trace = _drive(
        _loaded_four()
        + [
            {"do": "type", "name": "full_time", "text": "25:00"},
            {"do": "enter", "name": "full_time"},
            {"do": "answer", "status": 400, "body": {"detail": TIME_REFUSED}},
        ]
    )
    entered, refused = trace[3], trace[4]
    assert entered["fetched"] == [_put("full_time", "25:00")]
    assert refused["rows"]["full_time"] == {
        "shows": "02:00",
        "invalid": "true",
        "error": TIME_REFUSED,
        "reset": False,
    }
    for name in ("automatic", "price_seconds", "full_days"):
        assert (refused["rows"][name]["error"], refused["rows"][name]["invalid"]) == (None, None)


def test_the_days_are_saved_as_a_whole_number() -> None:
    trace = _drive(
        _loaded_four()
        + [
            {"do": "type", "name": "full_days", "text": "14"},
            {"do": "enter", "name": "full_days"},
            {"do": "answer", "status": 200, "body": _four(full_days=14)},
        ]
    )
    entered, taken = trace[3], trace[4]
    assert entered["fetched"] == [_put("full_days", 14)]
    assert taken["rows"]["full_days"] == {
        "shows": "14",
        "invalid": None,
        "error": None,
        "reset": True,
    }
    assert taken["asks"] == 1


def test_reset_saves_the_field_s_default() -> None:
    script = _static_file("automatic.js")
    row = _function(script, "row")
    _in_order(
        row,
        "shown(held, field) !== field.default ? h(F.Button, {",
        "size: 'sm', className: 'app-set__reset',",
        "onClick: function () { reset(held, field, id, redraw); }",
        "}, 'Reset') : null,",
        "control(held, field, id, error, redraw)),",
    )
    reset = _function(script, "reset")
    assert "save(held, field, field.default, redraw);" in reset


def test_the_block_holds_no_motion_and_no_style_of_its_own() -> None:
    script = _static_file("automatic.js")
    assert "transition" not in script and "animation" not in script
    assert "style:" not in script
    assert "app-automatic {" not in _static_file("index.html")


def test_the_block_reads_only_what_the_server_sends(tmp_path: Path) -> None:
    """Every name the script's code reads off the form or a field is one the server sends."""
    script = re.sub(r"/\*.*?\*/", "", _static_file("automatic.js"), flags=re.DOTALL)
    form = form_json(read_schedule_file(tmp_path))
    for pattern, sent in (
        (r"\bform\.(\w+)", set(form)),
        (r"\bfield\.(\w+)", set(form["fields"][0])),
    ):
        read = set(re.findall(pattern, script))
        assert read and read <= sent, read - sent


def test_the_block_hangs_on_the_page() -> None:
    script = _static_file("automatic.js")
    assert "P.automatic = { load: load, section: section, block: block };" in script
    assert "return block(state, redraw);" in _function(script, "section")


# --------------------------------------------------------------------- the page around it


def test_settings_draws_the_block_before_the_agents_section_and_loads_it_as_it_opens() -> None:
    script = _static_file("settings.js")
    view = _function(script, "View")
    assert (
        "return h(React.Fragment, null, valuation(), P.automatic.section(render), "
        "P.agents.section(render));"
    ) in view
    shown = script[script.index("P.onShow.settings = function () {") :]
    shown = shown[: shown.index("};")]
    _in_order(shown, "load();", "P.automatic.load(render);", "P.agents.load(render);")


def test_the_page_loads_automatic_js_after_agents_js_and_before_settings_js() -> None:
    html = _static_file("index.html")
    scripts = re.findall(r'<script src="/static/([\w.]+)"></script>', html)
    at = [scripts.index(name) for name in ("prices.js", "agents.js", "automatic.js", "settings.js")]
    assert at == sorted(at)
    assert scripts.index("automatic.js") == scripts.index("agents.js") + 1
