"""The company page's Valuation tab (spec 2026-12-05 valuation tab, 6.1 to 6.3 and 6.6): the
Inputs panel and the Value panel, read as the trees their builders return
(``companyPage.valuationInputs``, ``companyPage.valuationValue`` and ``companyPage.valuationField``,
company.js and company_valuation.js run in node after the bundle and app.js, ``support.page``),
the tab driven through ``valuation.mjs``: a trial after each change, only the newest answer
drawn, Save after the trial out, Save's answers and Discard; and the tab's columns as index.html
sets them (ruling R13).

The answers are ``support.valuation_answers``' made-up companies, in the server's shape. Every
company, figure and sentence is invented."""

import copy
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from support import valuation_answers as answers
from support.page import BUNDLE, NODE, STATIC, classed, elements, node, text

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

SCRIPTS = (
    STATIC / "company.js",
    STATIC / "company_valuation.js",
    STATIC / "company_valuation_steps.js",
)
DRIVER = Path(__file__).parent / "valuation.mjs"
TRIAL = "/api/companies/CRVN/valuation/trial"
SAVE = "/api/companies/CRVN/valuation"
# A linked ticker's page (ruling R10): the detail the page read under CRVNB, CRVN's other share
# class, whose answers name the main ticker, CRVN; the tab asks and saves under CRVNB.
LINKED = {"result": {"symbol": "CRVNB"}}
LINKED_TRIAL = "/api/companies/CRVNB/valuation/trial"
LINKED_SAVE = "/api/companies/CRVNB/valuation"
GROUPS = [
    "Company",
    "Rates",
    "Earnings, next twelve months",
    "Growth",
    "Return",
    "Shares and value outside the business",
]
# Each row the Inputs panel draws of MATURE, the rare three behind their line: its tag, its
# name, Fairband's figure and the figure in force in its field.
ROWS = [
    ("phase", "Stage", "Mature Growth", "Mature Growth"),
    ("moat", "Moat class", "—", "Wide"),
    ("rate.required_return", "Hurdle rate", "9.0%", "10.0%"),
    ("rate.terminal_growth", "Terminal growth", "3.0%", "3.0%"),
    ("earnings.ntm", "NTM earnings a share", "$13.82", "$13.82"),
    ("earnings.ntm_nri", "One-time item in the estimates", "$0.00", "$0.42"),
    ("earnings.cycle_gap", "Mid-cycle correction", "$0.00", "$0.00"),
    ("path.step_2", "Earnings growth, year 2", "13.4%", "13.4%"),
    ("path.step_3", "Earnings growth, year 3", "12.0%", "10.0%"),
    ("revenue.step_2", "Revenue growth, year 2", "11.8%", "11.8%"),
    ("revenue.step_3", "Revenue growth, year 3", "10.5%", "10.5%"),
    ("growth.belief", "Long-term growth", "5.3%", "6.0%"),
    ("return.runway", "Return on new capital", "47.2%", "14.0%"),
    ("shares.diluted", "Diluted shares", "12,368M", "12,368M"),
    ("shares.committed", "Committed shares", "0M", "0M"),
    ("value.outside", "Value outside the business", "$0.00", "$0.00"),
]
OVERRIDDEN = {
    "rate.required_return": answers.OWNERS_RATE,
    "earnings.ntm_nri": answers.ONE_TIME,
    "path.step_3": answers.STEP_3,
    "growth.belief": answers.BELIEF,
}
ENDED = (
    "Ended since the review was made: Revenue growth, year 2 (15.0%), 12 Dec 2026: the input the "
    "override corrected changed."
)
LEFT_OUT = "Ends with the stage change: Long-term growth, Return on new capital."
SAVED = "Saved. The Screen's Reviewed column shows $266.16."
DATA_MOVED = "the data moved since the tab calculated"
STOOD_ON = answers.MATURE["snapshot"]["overrides"]  # the overrides MATURE's figures stood on
EMPTY: dict[str, Any] = {"moat": None, "sets": {}, "resets": []}


def _page(helper: str, *args: Any) -> Any:
    """What ``companyPage.<helper>`` returns on ``args``."""
    return node("companyPage." + helper, list(args), *SCRIPTS)


def _mature(**changes: Any) -> dict[str, Any]:
    shown = copy.deepcopy(answers.MATURE)
    shown.update(changes)
    return shown


def _row(shown: dict[str, Any], tag: str) -> dict[str, Any]:
    [row] = [r for r in shown["inputs"] if r["tag"] == tag]
    return row


def _tried(base: dict[str, Any], tag: str, value: Any, reviewed: float) -> dict[str, Any]:
    """A trial's answer on ``base`` with the owner's ``value`` on ``tag``: the row unsaved, the
    bridge's line of the owner with no reason, and the reviewed value ``reviewed``."""
    shown = copy.deepcopy(base)
    row = _row(shown, tag)
    old = row["inForce"]
    row.update(inForce=value, override=None, unsaved=True)
    shown["value"]["reviewed"] = reviewed
    shown["bridge"].append(
        {
            "tag": tag,
            "name": row["name"],
            "old": old,
            "new": value,
            "unit": row["unit"],
            "delta": -2.0,
            "refusal": None,
            "principal": "owner",
            "actor": None,
            "reason": "",
            "overrideId": None,
        }
    )
    return shown


def _drive(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The trace of ``steps`` (``valuation.mjs``)."""
    assert NODE is not None
    scripts = (BUNDLE, STATIC / "app.js", *SCRIPTS)
    done = subprocess.run(
        [NODE, str(DRIVER), *(str(script) for script in scripts)],
        input=json.dumps(steps),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=60,
    )
    trace: list[dict[str, Any]] = json.loads(done.stdout)
    return trace


def _open(shown: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """The page's read of the tab, ``shown``, with the detail it read under the same ticker where
    another ticker's (the driver holds CRVN's until then)."""
    step = {"do": "open", "answer": shown}
    return step if detail is None else step | {"detail": detail}


def _type(tag: str, words: str) -> dict[str, Any]:
    return {"do": "type", "tag": tag, "text": words}


def _blur(tag: str) -> dict[str, Any]:
    return {"do": "blur", "tag": tag}


def _press(what: str) -> dict[str, Any]:
    return {"do": "press", "what": what}


def _answer(body: Any, status: int = 200, last: bool = False) -> dict[str, Any]:
    return {"do": "answer", "status": status, "body": body, "last": last}


def _wait(ms: int) -> dict[str, Any]:
    return {"do": "wait", "ms": ms}


def _trial(*sets: tuple[str, Any], reset: list[str] | None = None) -> list[Any]:
    body = {"set": [{"tag": tag, "value": value} for tag, value in sets], "reset": reset or []}
    return [["POST", TRIAL, body]]


def _local_day(at: str) -> str:
    """The day of a stored time in the reader's local time, as the page reads it."""
    found: str = node("localIso", [at])
    return found[:10]


# ------------------------------------------------------------------------------- the Inputs panel


def test_the_inputs_panel_draws_each_row_of_the_route() -> None:
    """The panel's head names the route; the groups stand in the answer's order, their titles in
    caption; each row its name, its line, Fairband's figure and a field with the figure in force,
    labelled by the name alone and described by the line, the row's hover its tag. A ratio
    reads in percent to one decimal, a share count in millions, money a share to cents; a word is
    a select of the input's words."""
    tree = _page("valuationInputs", answers.MATURE, EMPTY)
    [head] = [e for e in elements(tree) if e.get("type") == "h2"]
    assert text(head) == "Inputs"
    assert text(classed(tree, "app-company__panelhead")[0]).endswith("Mature Growth route")
    groups = classed(tree, "app-valuation__group")
    assert [text(g) for g in groups] == GROUPS
    assert all("caption" in g["props"]["className"].split() for g in groups)
    [headrow] = classed(tree, "app-valuation__headrow")
    assert [text(c) for c in headrow["props"]["children"]] == [
        "Input",
        "Fairband",
        "In force",
        "Set by",
        "",
    ]
    rows = classed(tree, "app-valuation__row")
    assert [r["props"]["title"] for r in rows] == [tag for tag, *_ in ROWS]
    for row, (tag, name, fairband, in_force) in zip(rows, ROWS, strict=True):
        shown = _row(answers.MATURE, tag)
        [label] = [e for e in elements(row) if e.get("type") == "label"]
        assert text(label) == name, tag
        [field] = [e for e in elements(row) if e.get("type") in ("input", "select")]
        assert label["props"]["htmlFor"] == field["props"]["id"]
        described = field["props"]["aria-describedby"]
        [line] = [e for e in elements(row) if e["props"].get("id") == described]
        assert text(line) == shown["line"], tag
        assert text(classed(row, "app-valuation__base")[0]) == fairband, tag
        assert field["props"]["value"] == in_force, tag
        if shown["words"] is not None:
            assert field["type"] == "select"
            options = [e for e in elements(field) if e.get("type") == "option"]
            assert [o["props"]["value"] for o in options] == shown["words"]
    [ratio] = [e for e in elements(rows[2]) if e.get("type") == "input"]
    assert ratio["props"]["title"] == "Takes 4.0% to 20.0%"


def test_an_override_s_row_has_the_accent_its_author_s_chip_and_reset() -> None:
    """A row with an override has the accent on its field, the chip of its author with the
    author, the day and the reason on its hover, and Reset. The moat row shows its class's author
    and has no Reset; the row that follows the hurdle rate says so and has neither the accent nor
    Reset; a row with no override has none of them."""
    tree = _page("valuationInputs", answers.MATURE, EMPTY)
    rows = {r["props"]["title"]: r for r in classed(tree, "app-valuation__row")}

    def chip(tag: str) -> dict[str, Any]:
        [who] = classed(rows[tag], "app-valuation__who")
        [found] = [e for e in elements(who) if "principal" in e["props"]]
        return found["props"]

    def reset(tag: str) -> bool:
        return any(text(e) == "Reset" for e in elements(rows[tag]) if e.get("type") == "button")

    for tag, override in OVERRIDDEN.items():
        assert "is-changed" in rows[tag]["props"]["className"].split(), tag
        props = chip(tag)
        assert (props["principal"], props["actor"], props["reason"]) == (
            override["principal"],
            override["actor"],
            override["reason"],
        )
        assert props["at"] == _local_day(override["at"])
        assert reset(tag), tag
    moat = chip("moat")
    assert (moat["principal"], moat["actor"], moat["at"], moat["reason"]) == (
        "agent",
        answers.AGENT,
        "2026-11-20",
        answers.MOAT_REASON,
    )
    assert not reset("moat") and "is-changed" not in rows["moat"]["props"]["className"]
    runway = rows["return.runway"]
    assert text(classed(runway, "app-valuation__who")[0]) == "follows the hurdle rate"
    assert not reset("return.runway") and "is-changed" not in runway["props"]["className"]
    plain = rows["earnings.ntm"]
    assert text(classed(plain, "app-valuation__who")[0]) == "" and not reset("earnings.ntm")
    assert "is-changed" not in plain["props"]["className"]


def test_a_row_the_draft_changes_reads_the_owner_not_saved_refused_or_not() -> None:
    """6.2 and ruling R4: a row whose field the draft changes reads Owner and "not saved", with
    the accent and Reset, whether the trial refused its value, which the answer marks with no
    override and not unsaved, or the text reads as no figure; the sentence stands under it."""
    sentence = "Terminal growth takes 0% to 5%"
    refused = _mature(
        refused=[{"tag": "rate.terminal_growth", "name": "Terminal growth", "sentence": sentence}]
    )
    for entry, said in (
        ({"text": "9", "value": 0.09, "reason": ""}, sentence),
        ({"text": "abc", "reason": ""}, "Enter a number."),
    ):
        draft = {**EMPTY, "sets": {"rate.terminal_growth": entry}}
        tree = _page("valuationInputs", refused, draft)
        [row] = [
            r
            for r in classed(tree, "app-valuation__row")
            if r["props"]["title"] == "rate.terminal_growth"
        ]
        [who] = classed(row, "app-valuation__who")
        [chip] = [e for e in elements(who) if "principal" in e["props"]]
        assert chip["props"]["principal"] == "owner"
        assert text(who) == "not savedAdd a reason"
        assert "is-changed" in row["props"]["className"].split()
        assert [text(e) for e in elements(row) if e.get("type") == "button"][-1] == "Reset"
        assert text(classed(row, "app-valuation__refusal")[0]) == said


def test_the_rare_rows_stand_behind_one_line_open_where_one_is_changed() -> None:
    """The three rare corrections stand behind the closed line "Three more corrections of the
    earnings", a button, last in their group; where one of them holds an override or a draft the
    rows are drawn and the line is plain. The line counts the rare rows the route has."""
    rare = ["earnings.nri_gap", "earnings.sbc", "earnings.sbc_basis"]
    tree = _page("valuationInputs", answers.MATURE, EMPTY)
    titles = [r["props"]["title"] for r in classed(tree, "app-valuation__row")]
    assert not set(rare) & set(titles)
    [line] = classed(tree, "app-valuation__more")
    [toggle] = [e for e in elements(line) if e.get("type") == "button"]
    assert text(toggle) == "▸ Three more corrections of the earnings"
    assert toggle["props"]["aria-expanded"] == "false"
    order = [e for e in elements(tree) if e in classed(tree, "app-valuation__row") or e is line]
    assert order.index(line) == titles.index("earnings.cycle_gap") + 1

    held = _mature()
    _row(held, "earnings.sbc")["override"] = answers.ONE_TIME
    drafted = {**EMPTY, "sets": {"earnings.nri_gap": {"text": "1", "value": 1, "reason": ""}}}
    for shown, draft in ((held, EMPTY), (answers.MATURE, drafted)):
        tree = _page("valuationInputs", shown, draft)
        titles = [r["props"]["title"] for r in classed(tree, "app-valuation__row")]
        assert titles[titles.index("earnings.cycle_gap") + 1 :][:3] == rare
        [line] = classed(tree, "app-valuation__more")
        assert text(line) == "Three more corrections of the earnings"
        assert [e for e in elements(line) if e.get("type") == "button"] == []

    one = _mature()
    one["inputs"] = [r for r in one["inputs"] if r["tag"] not in rare[1:]]
    [line] = classed(_page("valuationInputs", one, EMPTY), "app-valuation__more")
    assert text(line) == "▸ One more correction of the earnings"


def test_a_money_input_of_another_currency_carries_its_code() -> None:
    """A money input is in the reporting currency with its code: a figure a share to cents, a
    total in millions; a share count reads in millions."""
    drafted = {**EMPTY, "sets": {"earnings.nri_gap": {"text": "0", "value": 0, "reason": ""}}}
    tree = _page("valuationInputs", answers.EUROS, drafted)
    rows = {r["props"]["title"]: r for r in classed(tree, "app-valuation__row")}

    def shown(tag: str) -> tuple[str, Any]:
        [field] = [e for e in elements(rows[tag]) if e.get("type") in ("input", "select")]
        return text(classed(rows[tag], "app-valuation__base")[0]), field["props"]["value"]

    assert shown("earnings.ntm") == ("EUR 31.40", "EUR 31.40")
    assert shown("earnings.cycle_gap") == ("EUR 2.15", "EUR 2.15")
    assert shown("earnings.sbc") == ("EUR 412.5M", "EUR 412.5M")
    assert shown("shares.diluted") == ("389M", "389M")
    assert shown("value.outside") == ("EUR 0.00", "EUR 0.00")


def test_the_lines_above_the_rows() -> None:
    """Above the rows, what ended since the review was made, each with its value, its day and
    its reason; after a stage change, the inputs it leaves out."""
    tree = _page("valuationInputs", answers.MATURE, EMPTY)
    [ended] = classed(tree, "app-valuation__ended")
    assert text(ended) == ENDED
    assert classed(tree, "app-valuation__leftout") == []
    order = list(elements(tree))
    assert order.index(ended) < order.index(classed(tree, "app-valuation__headrow")[0])
    moved = _mature(
        ended=[],
        leftOut=[
            {"tag": "growth.belief", "name": "Long-term growth"},
            {"tag": "return.runway", "name": "Return on new capital"},
        ],
    )
    tree = _page("valuationInputs", moved, EMPTY)
    assert [text(e) for e in classed(tree, "app-valuation__leftout")] == [LEFT_OUT]
    assert classed(tree, "app-valuation__ended") == []


def test_an_unclassified_company_draws_the_stage_row_alone() -> None:
    unclassified = _mature(
        stage={"classified": None, "inForce": None, "route": None, "routeName": None},
        inputs=[_row(answers.MATURE, "phase") | {"fairband": None, "inForce": None}],
    )
    tree = _page("valuationInputs", unclassified, EMPTY)
    assert [r["props"]["title"] for r in classed(tree, "app-valuation__row")] == ["phase"]
    assert "Set the stage first." in [text(e) for e in classed(tree, "app-valuation__note")]
    assert text(classed(tree, "app-company__panelhead")[0]) == "Inputs"


# -------------------------------------------------------------------------------- the Value panel


def _value(shown: dict[str, Any], draft: dict[str, Any] = EMPTY, status: Any = None) -> Any:
    return _page("valuationValue", shown, draft, status)


def _bridge(tree: Any) -> dict[str, Any]:
    [found] = [e for e in elements(tree) if "overrides" in e["props"]]
    return found["props"]


def test_the_value_panel_on_today_s_data() -> None:
    """The headline figure with its state, the four levels and Price ÷ value with its word, the
    bridge with the inputs' plain names, each reason cut to its first sentence and 150 characters,
    and the line of the Screen's Reviewed column, whose figure differs."""
    tree = _value(answers.MATURE)
    [head] = [e for e in elements(tree) if e.get("type") == "h2"]
    assert text(head) == "Value a share"
    assert text(classed(tree, "app-company__panelhead")[0]).endswith(
        "price $281.75, close 14 Dec 2026"
    )
    [hero] = classed(tree, "app-valuation__hero")
    [cell] = [e for e in elements(hero) if "basis" in e["props"]]
    assert {k: cell["props"][k] for k in ("value", "basis", "emphasis", "align")} == {
        "value": answers.REVIEWED,
        "basis": "reviewed",
        "emphasis": "strong",
        "align": "left",
    }
    [state] = classed(tree, "app-valuation__state")
    assert text(state) == "on today's data, not saved"
    assert "is-unsaved" not in state["props"]["className"]
    [figures] = classed(tree, "app-valuation__figures")
    [drawn] = figures["props"]["children"]
    assert [child["props"].get("key") for child in drawn] == ["hero", "levels", "bridge"]
    pairs = [[text(c) for c in row["props"]["children"]] for row in classed(tree, "app-kv__row")]
    assert pairs == [
        ["Buy below", "$245.79"],
        ["Fair band", "$276.52 to $337.96"],
        ["Trim above", "$414.77"],
        ["Price ÷ value", "0.92, Near"],
    ]
    assert _bridge(tree) == {
        "mechanical": answers.MECHANICAL,
        "reviewed": answers.REVIEWED,
        "hero": False,
        "overrides": [
            {
                "tag": "Hurdle rate",
                "from": "9.0%",
                "to": "10.0%",
                "delta": -40.0,
                "principal": "owner",
                "actor": None,
                "reason": "",
            },
            {
                "tag": "One-time item in the estimates",
                "from": "$0.00",
                "to": "$0.42",
                "delta": -5.1,
                "principal": "agent",
                "actor": answers.AGENT,
                "reason": "The estimates hold the gain on the sale of the mapping unit.",
            },
            {
                "tag": "Earnings growth, year 3",
                "from": "12.0%",
                "to": "10.0%",
                "delta": -3.27,
                "principal": "agent",
                "actor": answers.AGENT,
                "reason": (
                    "The guidance for the year calls for slower growth in the second half, as the "
                    "largest customer moves its orders to the new plant and the analysts…"
                ),
            },
            {
                "tag": "Long-term growth",
                "from": "5.3%",
                "to": "6.0%",
                "delta": 9.5,
                "principal": "agent",
                "actor": answers.AGENT,
                "reason": "The new licences renew at a higher price for five years.",
            },
        ],
        "children": [],
    }
    drawn = text(node("Fairband.ValueBridge", [_bridge(tree)]))
    assert drawn.count("No reason given") == 1 and "Override — Hurdle rate 9.0% → 10.0%" in drawn
    [held] = classed(tree, "app-valuation__held")
    assert text(held) == "The Screen's Reviewed column: $337.38, made 26 Nov 2026."
    buttons = [(text(e), e["props"]["disabled"]) for e in elements(tree) if "variant" in e["props"]]
    assert buttons == [("Save as the reviewed value", False), ("Discard changes", True)]


def test_a_refused_line_of_the_bridge_draws_as_the_records_draw_one() -> None:
    """A line of the bridge whose step refused has no change in the value: it goes to ValueBridge
    as the Research tab's records hand it one, with no delta, and the bridge draws a dash in its
    value's place, not $0.00."""
    shown = _mature()
    shown["bridge"][1] |= {"delta": None, "refusal": "no positive forward anchor"}
    props = _bridge(_value(shown))
    assert props["overrides"][1] == {
        "tag": "One-time item in the estimates",
        "from": "$0.00",
        "to": "$0.42",
        "principal": "agent",
        "actor": answers.AGENT,
        "reason": "The estimates hold the gain on the sale of the mapping unit.",
    }
    drawn = node("Fairband.ValueBridge", [props])
    deltas = [
        text(e) for e in elements(drawn) if "fb-delta" in str(e["props"].get("className") or "")
    ]
    assert deltas == ["−$40.00", "—", "−$3.27", "+$9.50"]


def _pieces(said: str) -> list[str]:
    """The runs of ``said`` between its places to break: a space or a zero-width space."""
    return [piece for piece in re.split("[\u200b\\s]", said) if piece]


def test_a_long_run_of_a_reason_reaches_the_bridge_with_places_to_break() -> None:
    """Ruling R13: a reason's run with no space, a source's address or a token, reaches the bridge
    with a zero-width space after each / . - _ ? & = and every 24 characters of a run with none of
    them, so the bridge's narrow column wraps it: no run between two places to break is longer
    than 25 characters, and the words are the reason's first sentence as they were. A reason of
    words is drawn as it is; the chip of the Inputs panel keeps the whole reason, unchanged."""
    token = "x" * 147
    address = (
        "https://investors.example.com/static-files/annual_report_2026/"
        "ExhibitNinetyNineOneSegmentsAndGuidance.pdf?view=full&page=12"
    )
    assert len(address) == 123
    for reason in (token, address, "Source: " + address):
        shown = _mature()
        shown["bridge"][1]["reason"] = reason
        _row(shown, "earnings.ntm_nri")["override"]["reason"] = reason
        said = _bridge(_value(shown))["overrides"][1]["reason"]
        assert "\u200b" in said
        assert said.replace("\u200b", "") == reason
        assert max(len(piece) for piece in _pieces(said)) <= 25
        tree = _page("valuationInputs", shown, EMPTY)
        [row] = [
            r
            for r in classed(tree, "app-valuation__row")
            if r["props"]["title"] == "earnings.ntm_nri"
        ]
        [chip] = [e for e in elements(row) if "principal" in e["props"]]
        assert chip["props"]["reason"] == reason
    words = _bridge(_value(answers.MATURE))["overrides"][1]["reason"]
    assert words == "The estimates hold the gain on the sale of the mapping unit."


def test_a_long_run_is_cut_between_characters_never_inside_one() -> None:
    """Ruling R13: a run is counted and cut by characters, so a character outside the Basic
    Multilingual Plane, an emoji, two UTF-16 code units, is never split between its halves, which
    a browser draws as two replacement marks: "a" and 15 emoji, 31 code units but 16 characters,
    is drawn as it is; "a" and 40 emoji, 41 characters, is cut every 24 characters, each emoji
    whole."""
    for count, cut in ((15, False), (40, True)):
        reason = "a" + "\U0001f600" * count
        shown = _mature()
        shown["bridge"][1]["reason"] = reason
        said = _bridge(_value(shown))["overrides"][1]["reason"]
        assert not [c for c in said if "\ud800" <= c <= "\udfff"]
        assert said.replace("\u200b", "") == reason
        assert ("\u200b" in said) is cut
        assert max(len(piece) for piece in _pieces(said)) <= 24


def test_the_headline_s_three_states_and_the_held_line() -> None:
    """6.3: "saved" with nothing unsaved and the held review's figure, with no line under the
    bridge and Save off; "with your changes, not saved" with a change unsaved, in the caution
    colour; a company that holds no review says the column is empty."""
    same = _mature(held=answers.MATURE["held"] | {"same": True})
    tree = _value(same)
    assert text(classed(tree, "app-valuation__state")[0]) == "saved"
    assert classed(tree, "app-valuation__held") == []
    [save] = [e for e in elements(tree) if e["props"].get("variant") == "primary"]
    assert save["props"]["disabled"] is True

    draft = {
        **EMPTY,
        "sets": {"rate.terminal_growth": {"text": "2.5", "value": 0.025, "reason": ""}},
    }
    tree = _value(same, draft)
    [state] = classed(tree, "app-valuation__state")
    assert text(state) == "with your changes, not saved"
    assert "is-unsaved" in state["props"]["className"].split()
    assert text(classed(tree, "app-valuation__held")[0]) == (
        "The Screen's Reviewed column: $337.38, made 26 Nov 2026."
    )
    [save] = [e for e in elements(tree) if e["props"].get("variant") == "primary"]
    assert save["props"]["disabled"] is False

    tree = _value(_mature(held=None))
    assert text(classed(tree, "app-valuation__held")[0]) == "The Screen's Reviewed column is empty."
    assert text(classed(tree, "app-valuation__state")[0]) == "on today's data, not saved"


def test_a_refusal_stands_in_place_of_the_figure_and_the_levels() -> None:
    """6.3: the refusal's sentence in place of the figure, the levels and the bridge. With no
    review held and nothing unsaved, the Screen's Reviewed column is empty and stays so: the
    figure is the held review's, none, and Save is off; a change turns it on."""
    tree = _value(answers.REFUSED)
    [hero] = classed(tree, "app-valuation__hero")
    assert [text(e) for e in classed(hero, "app-refusal")] == [answers.REFUSAL]
    assert [e for e in elements(tree) if "basis" in e["props"]] == []
    assert classed(tree, "app-kv__row") == []
    assert [e for e in elements(tree) if "overrides" in e["props"]] == []
    [save] = [e for e in elements(tree) if e["props"].get("variant") == "primary"]
    assert save["props"]["disabled"] is True
    draft = {**EMPTY, "sets": {"margin.target": {"text": "20", "value": 0.2, "reason": ""}}}
    [save] = [
        e
        for e in elements(_value(answers.REFUSED, draft))
        if e["props"].get("variant") == "primary"
    ]
    assert save["props"]["disabled"] is False


def test_the_status_stands_above_the_buttons() -> None:
    tree = _value(answers.MATURE, EMPTY, {"text": DATA_MOVED, "caution": True})
    [status] = classed(tree, "app-valuation__status")
    assert text(status) == DATA_MOVED and "is-refused" in status["props"]["className"].split()
    order = list(elements(tree))
    [actions] = classed(tree, "app-valuation__actions")
    assert order.index(status) < order.index(actions)
    tree = _value(answers.MATURE, EMPTY, {"text": SAVED, "caution": False})
    [status] = classed(tree, "app-valuation__status")
    assert "is-refused" not in status["props"]["className"].split()


# -------------------------------------------------------------------------------- the field's text


@pytest.mark.parametrize(
    ("typed", "unit", "found"),
    [
        ("10", "ratio", {"value": 0.10}),
        ("10%", "ratio", {"value": 0.10}),
        (" 2.5 % ", "ratio", {"value": 0.025}),
        ("−2.5%", "ratio", {"value": -0.025}),
        ("1.1", "ratio", {"value": 0.011}),
        ("0.7", "ratio", {"value": 0.007}),
        ("5.3%", "ratio", {"value": 0.053}),
        ("12,368.5M", "shares", {"value": 12_368_500_000}),
        ("12,368", "shares", {"value": 12_368_000_000}),
        ("12,368M", "shares", {"value": 12_368_000_000}),
        ("$13.82", "USD a share", {"value": 13.82}),
        ("13.82", "USD a share", {"value": 13.82}),
        ("EUR 31.40", "EUR a share", {"value": 31.4}),
        ("$22,786M", "USD", {"value": 22_786_000_000}),
        ("1.38x", "multiple", {"value": 1.38}),
        ("", "ratio", {"empty": True}),
        ("   ", "shares", {"empty": True}),
        ("abc", "ratio", {"error": "Enter a number."}),
        ("1,5", "ratio", {"error": "Enter a number."}),
        ("--3", "ratio", {"error": "Enter a number."}),
        ("$5", "ratio", {"error": "Enter a number."}),
        ("5%", "shares", {"error": "Enter a number."}),
        ("EUR 5", "USD a share", {"error": "Enter a number."}),
        ("1.2.3", "multiple", {"error": "Enter a number."}),
    ],
)
def test_a_field_s_text_reads_as_its_unit(typed: str, unit: str, found: dict[str, Any]) -> None:
    """Review Focus 1: a ratio in percent, the sign optional; a share count and a total in
    millions, the M optional; money with its mark or its code, or none; a multiple with its x or
    none. An empty field is empty; any other text asks for a number. A ratio and a count in
    millions are read from their digits, so the number is the one typed, with no noise of a
    division ("1.1" is 0.011, not 0.011000000000000001)."""
    assert _page("valuationField", typed, unit) == found


# ------------------------------------------------------------------------------- the tab, driven


def test_a_change_starts_a_trial_on_blur_on_enter_on_a_choice_and_after_300_ms() -> None:
    """6.6: a key starts no trial; 300 ms after the last one a trial goes, with the whole draft;
    while it is out the figures wait, faint, and the changed row reads the owner's draft at once
    (6.2). A blur, Enter and a choice in a select each start one at once, the set in the rows'
    order, the moat class apart."""
    steps = [
        _open(answers.MATURE),
        _type("growth.belief", "6"),
        _type("growth.belief", "6.5"),
        _wait(299),
        _wait(1),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _type("path.step_2", "14"),
        {"do": "enter", "tag": "path.step_2"},
        {"do": "choose", "tag": "moat", "value": "Narrow"},
    ]
    opened, first, typed, early, timed, keyed, blurred, typed_step, entered, chosen = _drive(steps)
    assert opened["fetched"] == [] and opened["waiting"] is False
    for step in (first, typed, early, keyed, typed_step):
        assert step["fetched"] == []
    assert timed["fetched"] == _trial(("growth.belief", 0.065))
    assert timed["waiting"] is True
    assert timed["rows"]["growth.belief"]["field"] == "6.5"
    assert opened["rows"]["growth.belief"]["setBy"].startswith("◆Agent")
    assert timed["rows"]["growth.belief"]["setBy"] == "◆Ownernot savedAdd a reason"
    assert timed["headline"] == opened["headline"] == "$307.24"
    assert timed["state"] == "with your changes, not saved"
    assert blurred["fetched"] == _trial(("rate.terminal_growth", 0.025), ("growth.belief", 0.065))
    assert entered["fetched"] == _trial(
        ("rate.terminal_growth", 0.025), ("path.step_2", 0.14), ("growth.belief", 0.065)
    )
    [[method, path, body]] = chosen["fetched"]
    assert (method, path) == ("POST", TRIAL)
    assert body == {
        "moat": "Narrow",
        "set": entered["fetched"][0][2]["set"],
        "reset": [],
    }
    assert chosen["rows"]["moat"]["field"] == "Narrow"


def test_a_changed_row_reads_the_owner_not_saved() -> None:
    """The trial's answer lands: the changed row reads Owner and "not saved", with "Add a
    reason" and Reset, its field in the accent; the figures are the trial's and wait no more."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
    ]
    *_, landed = _drive(steps)
    row = landed["rows"]["rate.terminal_growth"]
    assert row["setBy"] == "◆Ownernot savedAdd a reason"
    assert (row["accent"], row["reset"], row["field"]) == (True, True, "2.5")
    assert (landed["headline"], landed["waiting"]) == ("$296.10", False)
    assert landed["state"] == "with your changes, not saved"
    assert landed["out"] == []


def test_a_refused_value_keeps_its_text_and_shows_the_rule_s_sentence() -> None:
    refused = _mature(
        refused=[
            {
                "tag": "growth.belief",
                "name": "Long-term growth",
                "sentence": "Long-term growth takes −20% to 60%",
            }
        ]
    )
    steps = [_open(answers.MATURE), _type("growth.belief", "70"), _blur("growth.belief")]
    steps += [_answer(refused)]
    *_, typed, landed = _drive(steps)
    assert typed["rows"]["growth.belief"]["sentence"] is None
    row = landed["rows"]["growth.belief"]
    assert (row["field"], row["sentence"]) == ("70", "Long-term growth takes −20% to 60%")
    bad = _drive([_open(answers.MATURE), _type("growth.belief", "abc"), _blur("growth.belief")])
    assert bad[-1]["rows"]["growth.belief"]["sentence"] == "Enter a number."
    assert bad[-1]["fetched"] == [] and bad[-1]["save"] is True


def test_an_empty_field_or_reset_sends_the_override_s_tag_in_reset() -> None:
    """An empty field on a row with an override sends its tag in ``reset`` and the field shows
    Fairband's figure; Reset does the same. Reset on an unsaved row drops the draft's entry and
    sends nothing for it, and with nothing left the tab shows the read again and asks nothing."""
    emptied = _drive([_open(answers.MATURE), _type("path.step_3", ""), _blur("path.step_3")])
    assert emptied[-1]["fetched"] == _trial(reset=["path.step_3"])
    assert emptied[-1]["rows"]["path.step_3"]["field"] == "12.0%"
    assert emptied[-1]["valuation"]["draft"] == {**EMPTY, "resets": ["path.step_3"]}
    pressed = _drive([_open(answers.MATURE), _press("reset:path.step_3")])
    assert pressed[-1]["fetched"] == _trial(reset=["path.step_3"])

    one = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    two = _tried(one, "path.step_2", 0.14, 290.0)
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(one),
        _type("path.step_2", "14"),
        _blur("path.step_2"),
        _answer(two),
        _press("reset:rate.terminal_growth"),
        _press("reset:path.step_2"),
    ]
    *_, both, dropped, none = _drive(steps)
    assert both["rows"]["path.step_2"]["reset"] is True
    assert dropped["fetched"] == _trial(("path.step_2", 0.14))
    assert "rate.terminal_growth" not in dropped["valuation"]["draft"]["sets"]
    assert none["fetched"] == [] and none["valuation"]["draft"] == EMPTY
    assert none["headline"] == "$307.24" and none["state"] == "on today's data, not saved"
    assert none["rows"]["path.step_2"]["field"] == "13.4%"


def test_a_field_back_at_the_store_s_figure_is_no_change() -> None:
    """A field that returns to the store's figure in force, as typed or as the field showed it,
    is no change: it is not sent, and where it was the draft's one change the tab shows the read
    again and drops the trial out."""
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "3"),
        _blur("rate.terminal_growth"),
        _type("growth.belief", "6.0%"),
        _blur("growth.belief"),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _type("rate.terminal_growth", "3.0%"),
        _blur("rate.terminal_growth"),
        _answer(_tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)),
    ]
    _, _, same, _, belief, _, sent, _, back, late = _drive(steps)
    assert same["fetched"] == [] and belief["fetched"] == []
    assert same["valuation"]["draft"] == EMPTY and belief["valuation"]["draft"] == EMPTY
    assert sent["fetched"] == _trial(("rate.terminal_growth", 0.025))
    assert back["fetched"] == [] and back["valuation"]["draft"] == EMPTY
    assert back["waiting"] is False and back["rows"]["rate.terminal_growth"]["field"] == "3.0%"
    assert late["headline"] == "$307.24" and late["rows"]["rate.terminal_growth"]["accent"] is False


def test_a_reason_goes_in_the_set() -> None:
    """ "Add a reason" opens one field under the row, "Reason or source, optional"; its text goes
    in the row's set, in the trial and in Save."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
        _press("reason:rate.terminal_growth"),
        _type("reason:rate.terminal_growth", "The new plant runs late."),
        _press("save"),
    ]
    *_, landed, opened, typed, saved = _drive(steps)
    assert landed["rows"]["rate.terminal_growth"]["reason"] is None
    assert opened["rows"]["rate.terminal_growth"]["reason"] == ["Reason or source, optional", ""]
    assert opened["rows"]["rate.terminal_growth"]["setBy"] == "◆Ownernot saved"
    assert typed["fetched"] == []
    item = {"tag": "rate.terminal_growth", "value": 0.025, "reason": "The new plant runs late."}
    body = {"set": [item], "reset": [], "snapshot": 61, "overrides": STOOD_ON}
    assert saved["fetched"] == [["PUT", SAVE, body]]


def test_only_the_newest_trial_is_drawn_and_leaving_drops_the_draft() -> None:
    """Review Focus 2: of two trials out, the first's answer, landing last, is not drawn. After
    the page opens another company, an answer for the first lands and is dropped, and its draft
    is gone."""
    first = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    second = _tried(answers.MATURE, "rate.terminal_growth", 0.02, 288.8)
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _type("rate.terminal_growth", "2"),
        _blur("rate.terminal_growth"),
        _answer(second, last=True),
        _answer(first),
    ]
    *_, newest, oldest = _drive(steps)
    assert newest["headline"] == oldest["headline"] == "$288.80"
    assert oldest["rows"]["rate.terminal_growth"]["field"] == "2"

    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        {"do": "leave", "symbol": "OTHR"},
        _answer(first),
    ]
    *_, left, late = _drive(steps)
    assert left["valuation"]["symbol"] == "OTHR" and left["valuation"]["draft"] == EMPTY
    assert left["valuation"]["out"] is None
    assert late["headline"] == "$307.24" and late["valuation"]["draft"] == EMPTY
    assert late["rows"]["rate.terminal_growth"]["field"] == "3.0%"


AWAY = {"do": "away"}  # the page leaves the company: another company, or another view


def test_leaving_the_company_drops_the_draft_and_what_is_out() -> None:
    """6.6: leaving the company, for another company on any tab or for another view, drops the
    unsaved changes without a question. A trial still out lands on nothing, a Save that waited on
    it never goes, and a Save's write out lands on nothing: no sentence, no reload of the page,
    which shows another company. Back on the company, the tab opens on its new read with no
    draft and asks nothing."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _press("save"),
        AWAY,
        _answer(tried),
        _open(_mature()),
    ]
    *_, pressed, away, late, back = _drive(steps)
    assert pressed["fetched"] == [] and pressed["valuation"]["waiting"] is True
    assert away["valuation"]["draft"] == EMPTY and away["valuation"]["waiting"] is False
    assert away["valuation"]["out"] is None and away["valuation"]["status"] is None
    assert late["fetched"] == [] and late["reloads"] == 0
    assert late["headline"] == "$307.24" and late["valuation"]["draft"] == EMPTY
    assert late["valuation"]["shown"] == answers.MATURE
    assert back["fetched"] == [] and back["valuation"]["draft"] == EMPTY
    assert back["headline"] == "$307.24" and back["state"] == "on today's data, not saved"
    assert back["rows"]["rate.terminal_growth"]["field"] == "3.0%"

    saved = _mature(held={"value": 296.1, "madeAt": "2026-12-15T10:00:00+00:00", "same": True})
    saved["dropped"] = []
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
        _press("save"),
        AWAY,
        _answer(saved),
    ]
    *_, putting, away, landed = _drive(steps)
    assert [method for method, *_ in putting["fetched"]] == ["PUT"]
    assert away["valuation"]["saving"] is False and away["status"] is None
    assert landed["reloads"] == 0 and landed["status"] is None
    assert landed["valuation"]["read"] == answers.MATURE
    assert landed["state"] == "on today's data, not saved"


def test_a_new_read_of_the_company_and_another_of_its_tabs_keep_the_draft() -> None:
    """6.6: the unsaved changes live while the company's page is open, across its tabs: the tab
    drawn again on the answer the page holds keeps the draft and asks nothing, and a new read of
    the company (a refresh's end, a note taken) keeps it and runs its trial on the new data."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
        {"do": "tab"},
        _open(_mature()),
    ]
    *_, landed, tab, reread = _drive(steps)
    assert tab["fetched"] == [] and tab["headline"] == landed["headline"] == "$296.10"
    assert tab["valuation"]["draft"] == landed["valuation"]["draft"] != EMPTY
    assert reread["fetched"] == _trial(("rate.terminal_growth", 0.025))
    assert reread["valuation"]["draft"] == landed["valuation"]["draft"]
    assert reread["rows"]["rate.terminal_growth"]["field"] == "2.5"


def test_save_waits_for_the_trial_out_and_goes_once() -> None:
    """Review Focus 3: Save pressed while a trial is out, or due, sends its PUT after the trial
    lands, with that answer's snapshot id; a second press while either is out sends nothing, and
    the fields are off from the press, so no change can reach the draft. A 200 clears the draft,
    takes its answer as the read, shows the Screen's new figure and has the page read again,
    once."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    tried["snapshot"]["id"] = 64
    saved = _mature(held={"value": 266.16, "madeAt": "2026-12-15T10:00:00+00:00", "same": True})
    saved["dropped"] = []
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _press("save"),
        _press("save"),
        _answer(tried),
        _press("save"),
        _answer(saved),
    ]
    *_, pressed, again, landed, third, done = _drive(steps)
    assert pressed["fetched"] == [] and again["fetched"] == []
    assert pressed["save"] is True and pressed["discard"] is True
    assert all(row["off"] for row in pressed["rows"].values())
    body = {
        "set": [{"tag": "rate.terminal_growth", "value": 0.025}],
        "reset": [],
        "snapshot": 64,
        "overrides": STOOD_ON,
    }
    assert landed["fetched"] == [["PUT", SAVE, body]]
    assert landed["rows"]["rate.terminal_growth"]["off"] is True
    assert third["fetched"] == []
    assert done["status"] == SAVED and done["caution"] is False
    assert done["reloads"] == 1 and done["valuation"]["draft"] == EMPTY
    assert done["state"] == "saved" and done["held"] is None
    assert done["valuation"]["read"] == saved
    assert not any(row["off"] for row in done["rows"].values())

    due = _drive(
        [
            _open(answers.MATURE),
            _type("rate.terminal_growth", "2.5"),
            _press("save"),
            _answer(tried),
        ]
    )
    assert due[2]["fetched"] == _trial(("rate.terminal_growth", 0.025))
    assert due[3]["fetched"] == [["PUT", SAVE, body]]


def test_save_s_200_reads_the_screen_s_rows_and_the_drawer_again_once() -> None:
    """Spec 6.6: after Save the head, the Overview and the Screen's row show the new review. A
    Save of overrides alone records no run for the page to follow, so its 200 has the Screen read
    its rows again (FairbandPage.reload) and the drawer its company where it shows it
    (reloadDetail, the page's ticker), once each, as the moat box's write does; a refusal, a 409
    and a write that lands after the page left the company read neither."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    saved = _mature(held={"value": 296.1, "madeAt": "2026-12-15T10:00:00+00:00", "same": True})
    saved["dropped"] = []
    start = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
        _press("save"),
    ]
    *_, pressed, done = _drive([*start, _answer(saved)])
    assert (pressed["screens"], pressed["details"]) == (0, [])
    assert (done["screens"], done["details"], done["reloads"]) == (1, ["CRVN"], 1)
    *_, refused = _drive([*start, _answer({"detail": "Terminal growth takes 0% to 5%"}, 400)])
    assert (refused["screens"], refused["details"]) == (0, [])
    *_, moved = _drive([*start, _answer({"detail": DATA_MOVED}, 409)])
    assert (moved["screens"], moved["details"], moved["reloads"]) == (0, [], 1)
    *_, late = _drive([*start, AWAY, _answer(saved)])
    assert (late["screens"], late["details"], late["reloads"]) == (0, [], 0)


def test_save_leaves_out_what_the_stage_change_ends() -> None:
    """Save sends ``{ moat?, set, reset, snapshot }`` without the tags the answer names as left
    out by the stage change, and the line above the rows names them."""
    young = copy.deepcopy(answers.REFUSED)
    young.update(symbol="CRVN", snapshot=answers.MATURE["snapshot"])
    young["stage"] |= {"classified": "Mature Growth", "inForce": "Young Growth"}
    _row(young, "phase").update(fairband="Mature Growth", inForce="Young Growth", unsaved=True)
    young["leftOut"] = [
        {"tag": "growth.belief", "name": "Long-term growth"},
        {"tag": "return.runway", "name": "Return on new capital"},
    ]
    steps = [
        _open(answers.MATURE),
        _type("growth.belief", "6.5"),
        _blur("growth.belief"),
        {"do": "choose", "tag": "phase", "value": "Young Growth"},
        _press("reset:path.step_3"),
        _answer(young, last=True),
        _press("save"),
    ]
    *_, chose, reset, landed, saved = _drive(steps)
    assert chose["fetched"] == _trial(("phase", "Young Growth"), ("growth.belief", 0.065))
    assert landed["leftOut"] == LEFT_OUT
    body = {"set": [{"tag": "phase", "value": "Young Growth"}], "reset": ["path.step_3"]}
    assert saved["fetched"] == [["PUT", SAVE, body | {"snapshot": 61, "overrides": STOOD_ON}]]
    assert reset["fetched"][0][2]["reset"] == ["path.step_3"]


def test_a_save_at_today_s_rate_says_so() -> None:
    """A company in another currency whose Save changed the moat class: where the saved figure
    is not the one shown, the sentence says the rate is today's (the standing money's form, ruling
    R2); the same in US dollars says Saved alone."""
    narrow = copy.deepcopy(answers.EUROS)
    narrow["moat"] |= {"class": "Narrow", "source": "owner", "changed": True}
    _row(narrow, "moat").update(inForce="Narrow", unsaved=True)
    saved = copy.deepcopy(narrow)
    saved["moat"]["changed"] = False
    _row(saved, "moat")["unsaved"] = False
    saved["value"]["reviewed"] = 1507.85
    saved["held"] = {"value": 1507.85, "madeAt": "2026-12-15T10:00:00+00:00", "same": True}
    saved["dropped"] = []
    steps = [
        _open(answers.EUROS),
        {"do": "choose", "tag": "moat", "value": "Narrow"},
        _answer(narrow),
        _press("save"),
        _answer(saved),
    ]
    *_, chose, landed, pressed, done = _drive(steps)
    assert chose["fetched"] == [
        ["POST", "/api/companies/ALDM/valuation/trial", {"moat": "Narrow", "set": [], "reset": []}]
    ]
    assert landed["rows"]["moat"]["setBy"] == "◆Ownernot saved"
    assert pressed["fetched"][0][2] == {
        "moat": "Narrow",
        "set": [],
        "reset": [],
        "snapshot": 63,
        "overrides": [],
    }
    assert done["status"] == (
        "Saved at today's exchange rate. The Screen's Reviewed column shows $1507.85."
    )
    dollars = _mature()
    dollars["moat"] |= {"class": "Narrow", "source": "owner", "changed": True}
    _row(dollars, "moat").update(inForce="Narrow", unsaved=True)
    kept = _mature(held={"value": 301.5, "madeAt": "2026-12-15T10:00:00+00:00", "same": True})
    steps = [
        _open(answers.MATURE),
        {"do": "choose", "tag": "moat", "value": "Narrow"},
        _answer(dollars),
        _press("save"),
        _answer(kept | {"dropped": []}),
    ]
    assert _drive(steps)[-1]["status"] == "Saved. The Screen's Reviewed column shows $301.50."


def test_a_refused_save_keeps_the_draft_and_a_moved_store_reads_again() -> None:
    """A 400 shows the server's sentence above the buttons in the caution colour and keeps the
    draft. A 409 reads the tab again, keeps the draft, shows its sentence, and the new read runs a
    trial of the draft on the new data; Save pressed then sends the new snapshot's id."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    start = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
        _press("save"),
    ]
    refusal = {"detail": "Terminal growth takes 0% to 5%", "refused": []}
    *_, refused = _drive([*start, _answer(refusal, 400)])
    assert (refused["status"], refused["caution"]) == ("Terminal growth takes 0% to 5%", True)
    assert refused["reloads"] == 0 and refused["save"] is False
    assert refused["valuation"]["draft"]["sets"]["rate.terminal_growth"]["value"] == 0.025

    moved = _mature()
    moved["snapshot"]["id"] = 70
    *_, conflict, again = _drive([*start, _answer({"detail": DATA_MOVED}, 409), _open(moved)])
    assert (conflict["status"], conflict["caution"], conflict["reloads"]) == (DATA_MOVED, True, 1)
    assert again["fetched"] == _trial(("rate.terminal_growth", 0.025))
    assert again["status"] == DATA_MOVED and again["waiting"] is True
    assert again["rows"]["rate.terminal_growth"]["field"] == "2.5"
    moved_tried = _tried(moved, "rate.terminal_growth", 0.025, 296.1)
    steps = [*start, _answer({"detail": DATA_MOVED}, 409), _open(moved), _answer(moved_tried)]
    *_, landed, pressed = _drive([*steps, _press("save")])
    assert landed["fetched"] == [] and landed["save"] is False
    body = {
        "set": [{"tag": "rate.terminal_growth", "value": 0.025}],
        "reset": [],
        "snapshot": 70,
        "overrides": STOOD_ON,
    }
    assert pressed["fetched"] == [["PUT", SAVE, body]]


def test_save_sends_the_overrides_it_stood_on_and_a_moved_set_reads_again() -> None:
    """The final review's I-1: Save sends, beside the snapshot's id, the ids of the overrides the
    answer shown stood on, its ``snapshot.overrides``. A 409 for an override an agent wrote since
    the trial, on the same snapshot, takes the path of a refresh's (6.6): the page reads the tab
    again, keeps the draft, shows the sentence above the buttons and runs a trial of the draft on
    the new read; Save pressed after its answer sends the new answer's list."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    start = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
        _press("save"),
    ]
    sets = [{"tag": "rate.terminal_growth", "value": 0.025}]
    *_, pressed = _drive(start)
    body = {"set": sets, "reset": [], "snapshot": 61, "overrides": [31, 32, 33, 34]}
    assert pressed["fetched"] == [["PUT", SAVE, body]]
    # an agent's long-term growth, override 35, replaced 34: the snapshot is the same
    moved = _mature()
    moved["snapshot"]["overrides"] = [31, 32, 33, 35]
    _row(moved, "growth.belief")["override"] = answers.BELIEF | {"id": 35}
    *_, conflict, again = _drive([*start, _answer({"detail": DATA_MOVED}, 409), _open(moved)])
    assert (conflict["status"], conflict["caution"], conflict["reloads"]) == (DATA_MOVED, True, 1)
    assert conflict["valuation"]["draft"]["sets"]["rate.terminal_growth"]["value"] == 0.025
    assert again["fetched"] == _trial(("rate.terminal_growth", 0.025))
    assert again["status"] == DATA_MOVED and again["waiting"] is True
    assert again["rows"]["rate.terminal_growth"]["field"] == "2.5"
    moved_tried = _tried(moved, "rate.terminal_growth", 0.025, 301.2)
    steps = [*start, _answer({"detail": DATA_MOVED}, 409), _open(moved), _answer(moved_tried)]
    *_, landed, second = _drive([*steps, _press("save")])
    assert landed["headline"] == "$301.20" and landed["status"] == DATA_MOVED
    assert second["fetched"] == [["PUT", SAVE, body | {"overrides": [31, 32, 33, 35]}]]


def test_a_linked_ticker_s_page_asks_and_saves_under_its_own_ticker() -> None:
    """Ruling R10: on a linked ticker's page the answers name the main ticker, CRVN, but the tab
    asks under the ticker the page read it under, CRVNB, so every answer it draws carries that
    ticker's price and Price ÷ value: the trial's POST and Save's PUT go under CRVNB, the drawer
    reads CRVNB again after the 200, and after a 409 the new read's trial and the second Save go
    under CRVNB too."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    saved = _mature(held={"value": 296.1, "madeAt": "2026-12-15T10:00:00+00:00", "same": True})
    saved["dropped"] = []
    start = [
        _open(answers.MATURE, LINKED),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
        _press("save"),
    ]
    sets = [{"tag": "rate.terminal_growth", "value": 0.025}]
    *_, asked, _, pressed, done = _drive([*start, _answer(saved)])
    assert asked["fetched"] == [["POST", LINKED_TRIAL, {"set": sets, "reset": []}]]
    body = {
        "set": sets,
        "reset": [],
        "snapshot": answers.MATURE["snapshot"]["id"],
        "overrides": STOOD_ON,
    }
    assert pressed["fetched"] == [["PUT", LINKED_SAVE, body]]
    assert (done["screens"], done["details"], done["reloads"]) == (1, ["CRVNB"], 1)
    assert done["valuation"]["symbol"] == "CRVNB" and done["valuation"]["draft"] == EMPTY

    moved = _mature()
    moved["snapshot"]["id"] = 70
    moved_tried = _tried(moved, "rate.terminal_growth", 0.025, 296.1)
    steps = [*start, _answer({"detail": DATA_MOVED}, 409), _open(moved), _answer(moved_tried)]
    *_, again, _, second = _drive([*steps, _press("save")])
    assert again["fetched"] == [["POST", LINKED_TRIAL, {"set": sets, "reset": []}]]
    assert second["fetched"] == [["PUT", LINKED_SAVE, body | {"snapshot": 70}]]


def test_a_linked_ticker_s_page_and_its_main_ticker_s_are_two_pages() -> None:
    """6.6 on a linked ticker: the tab's state is keyed by the ticker the page read it under, so
    CRVNB's page and CRVN's, two pages of one company, are two pages. Going from one to the other
    drops the draft and what is out, a trial asked on CRVNB's page that lands late is not drawn,
    and the next change asks under CRVN. A read under the other ticker starts the state again
    even where no hook of leaving ran; a new read under the same ticker keeps the draft."""
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    steps = [
        _open(answers.MATURE, LINKED),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        {"do": "leave", "symbol": "CRVN", "main": "CRVN"},
        _answer(tried),
        _type("rate.terminal_growth", "2"),
        _blur("rate.terminal_growth"),
    ]
    *_, left, late, _, asked = _drive(steps)
    assert left["valuation"]["symbol"] == "CRVN" and left["valuation"]["draft"] == EMPTY
    assert left["valuation"]["out"] is None
    assert late["headline"] == "$307.24" and late["valuation"]["draft"] == EMPTY
    assert late["rows"]["rate.terminal_growth"]["field"] == "3.0%"
    assert asked["fetched"] == _trial(("rate.terminal_growth", 0.02))

    start = [
        _open(answers.MATURE, LINKED),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
    ]
    *_, other = _drive([*start, _open(_mature(), {"result": {"symbol": "CRVN"}})])
    assert other["fetched"] == [] and other["valuation"]["draft"] == EMPTY
    assert other["valuation"]["symbol"] == "CRVN" and other["headline"] == "$307.24"
    *_, same = _drive([*start, _open(_mature())])
    body = {"set": [{"tag": "rate.terminal_growth", "value": 0.025}], "reset": []}
    assert same["fetched"] == [["POST", LINKED_TRIAL, body]]
    assert same["valuation"]["symbol"] == "CRVNB" and same["valuation"]["draft"] != EMPTY


def test_discard_draws_the_read_and_the_buttons_are_off_with_nothing_unsaved() -> None:
    tried = _tried(answers.MATURE, "rate.terminal_growth", 0.025, 296.1)
    steps = [
        _open(answers.MATURE),
        _type("rate.terminal_growth", "2.5"),
        _blur("rate.terminal_growth"),
        _answer(tried),
        _press("discard"),
    ]
    opened, *_, landed, discarded = _drive(steps)
    assert (opened["save"], opened["discard"]) == (False, True)
    assert (landed["save"], landed["discard"]) == (False, False)
    assert discarded["fetched"] == [] and discarded["valuation"]["draft"] == EMPTY
    assert discarded["headline"] == "$307.24" and discarded["discard"] is True
    assert discarded["rows"]["rate.terminal_growth"] == opened["rows"]["rate.terminal_growth"]
    same = _mature(held=answers.MATURE["held"] | {"same": True})
    [shown] = _drive([_open(same)])
    assert (shown["save"], shown["discard"], shown["state"]) == (True, True, "saved")


# ------------------------------------------------------------------------------------ the columns


def test_the_columns_hang_on_the_window_alone_and_one_column_stands_under_1248_px() -> None:
    """Ruling R13: the two columns' widths hang on the window alone, never on the company, the
    owner's typing or a trial's answer. The Value panel's column is at least 631px, the width that
    holds the widest standing bridge line whole with the panel's scrollbar (the longest input's
    name, the agent's chip and four-digit figures), and above it takes its share of the window;
    the panel is a size container again, so content wider than the column scrolls inside it and
    never widens it. The two columns stand from a 1,248px window, the least at which that column
    stands beside the inputs in their narrow rows, 538px; under it one column, the Value panel
    first and in the page's flow. The rows take their narrow form in an Inputs panel under the
    five columns at their least, 684px."""
    css = (STATIC / "index.html").read_text(encoding="utf-8")
    assert (
        "  .app-valuation {\n"
        "    display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(631px, 1fr);\n"
        "    gap: var(--space-4); align-items: start; margin-top: var(--space-4);\n"
        "  }\n"
    ) in css
    assert "container-type: normal" not in css and "min-content, 1fr" not in css
    assert (
        "  @media (width < 1248px) {\n"
        "    .app-valuation { grid-template-columns: minmax(0, 1fr); }\n"
        "    .app-valuation__side { position: static; order: -1; max-height: none; overflow: visible; }\n"
        "  }\n"
    ) in css
    assert css.count("@media (width < 1248px)") == 1
    assert "@media (width < 1265px)" not in css
    assert (
        "  @container (width < 684px) {\n    .app-valuation__headrow, .app-valuation__row {" in css
    )
