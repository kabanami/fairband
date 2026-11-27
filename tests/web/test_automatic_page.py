"""The Automatic updates block of the Settings page (spec 2026-11-27 automatic refresh, 4.5): the
form of ``GET /api/schedule``, the switch Automatic updates and the Seconds between price updates,
each saved as it is made by ``PUT /api/schedule``. ``automatic.js``'s block runs in node
(``support.page``) on a state the test gives, and the tests read the tree it draws; its writes,
settings.js's wiring and the page's script order are read from the files, as
``tests/web/test_agents_page.py`` reads the Agents section's."""

import re
from pathlib import Path
from typing import Any

import pytest
from support.page import NODE, STATIC, classed, elements, node, text
from support.web import _static_file

from fairband.schedule.values import read_schedule_file
from fairband.web.schedule_api import form_json

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

AUTOMATIC = STATIC / "automatic.js"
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
    """A tick of the box saves at once; a number field's text is held as typed and saved at its
    change, as the field is left or Enter pressed: a whole number as its figure, any other text
    as it stands, for the server's rule to refuse in its own words. Each save puts the one name
    and its value, after the saves made before it, so a quick second change never lands first;
    taken, the form is the answer and the prices are asked for at once; refused, the sentence
    stands under the field and the value in flight goes, so the field shows the server's."""
    script = _static_file("automatic.js")
    control = _function(script, "control")
    _in_order(
        control,
        "type: 'checkbox',",
        "onChange: function (event) { save(held, field, event.target.checked, redraw); }",
        "type: 'text', inputMode: 'numeric',",
        "held.text[field.name] = event.target.value;",
        "onBlur: function () { commit(held, field, redraw); },",
        "if (event.key === 'Enter') commit(held, field, redraw);",
    )
    commit = _function(script, "commit")
    _in_order(
        commit,
        "var typed = held.text[field.name].trim();",
        "delete held.text[field.name];",
        "if (typed === String(shown(held, field))) redraw();",
        "else save(held, field, WHOLE.test(typed) ? Number(typed) : typed, redraw);",
    )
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
