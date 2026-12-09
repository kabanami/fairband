"""Record a transaction (spec 2026-12-09 portfolio, 11.1): the form's rows by kind, the parse of
the opening positions, the request and the confirmation's payload."""

from typing import Any

import pytest
from support.page import NODE, STATIC, node
from support.web import _static_file

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

FORM = STATIC / "portfolio_form.js"
# The two opening positions of design 11.1 and their cash, as the form holds them.
OPENING = {
    "holdings": "GOOG, 180, 151.20\nMSFT, 120, 302.40",
    "cash": "24,500",
    "date": "2026-12-09",
}
LINES = [
    {
        "kind": "opening",
        "date": "2026-12-09",
        "ticker": "GOOG",
        "shares": "180",
        "price": "151.20",
        "line": 1,
    },
    {
        "kind": "opening",
        "date": "2026-12-09",
        "ticker": "MSFT",
        "shares": "120",
        "price": "302.40",
        "line": 2,
    },
]
AGAIN = ". Confirm sends the same request again; it is recorded once."


def _function(script: str, name: str) -> str:
    """The text of the script's ``function <name>(``, to its closing brace."""
    start = script.index(f"  function {name}(")
    return script[start : script.index("\n  }\n", start)]


def _parse(text: str) -> Any:
    return node("portfolioForm.parse", [text], FORM)


def test_a_block_from_a_spreadsheet_reads_as_it_is() -> None:
    text = "Ticker\tShares\tAvg cost\n\nMSFT\t1,200\t$302.40\n  \nGOOG\t180\t$1,151.20\n"
    assert node("portfolioForm.parse", [text], FORM) == {
        "lines": [
            {"line": 3, "ticker": "MSFT", "shares": "1200", "price": "302.40"},
            {"line": 5, "ticker": "GOOG", "shares": "180", "price": "1151.20"},
        ],
        "error": None,
    }


def test_commas_and_spaces_separate_the_parts() -> None:
    assert _parse("GOOG, 180, 151.20\nMSFT 120 302.40") == {
        "lines": [
            {"line": 1, "ticker": "GOOG", "shares": "180", "price": "151.20"},
            {"line": 2, "ticker": "MSFT", "shares": "120", "price": "302.40"},
        ],
        "error": None,
    }
    # a line copied from Windows ends in a carriage return
    assert _parse("GOOG\t180\t151.20\r\nMSFT\t120\t302.40\r\n")["lines"][1] == {
        "line": 2,
        "ticker": "MSFT",
        "shares": "120",
        "price": "302.40",
    }


def test_a_ticker_is_upper_cased_and_one_on_two_lines_is_refused() -> None:
    assert _parse("msft, 120, 302.40")["lines"] == [
        {"line": 1, "ticker": "MSFT", "shares": "120", "price": "302.40"}
    ]
    assert (
        _parse("MSFT, 1, 2\nGOOG, 1, 2\nmsft, 3, 4")["error"]
        == "line 3: MSFT is on line 1 too: enter one line a holding"
    )


def test_a_line_of_another_form_names_itself() -> None:
    assert _parse("MSFT, 120")["error"] == (
        "line 1: a line is a ticker, its shares and its average cost"
    )
    assert _parse("GOOG, 180, 151.20\nMSFT 120 302.40 9")["error"] == (
        "line 2: a line is a ticker, its shares and its average cost"
    )
    assert _parse("")["error"] == "enter one line a holding at least"
    assert _parse("Ticker, Shares, Cost\n")["error"] == "enter one line a holding at least"


def test_each_kind_has_its_rows() -> None:
    trade = ["ticker", "shares", "price", "fee", "date", "note"]
    cash = ["amount", "date", "note"]
    expected = {
        "buy": trade,
        "sell": trade,
        "dividend": ["ticker", "amount", "date", "note"],
        "deposit": cash,
        "withdrawal": cash,
        "opening": ["holdings", "cash", "date"],
    }
    for kind, rows in expected.items():
        assert node("portfolioForm.fields", [kind], FORM) == rows, kind
    assert node("portfolioForm.KINDS", [], FORM) == [
        ["buy", "Buy"],
        ["sell", "Sell"],
        ["dividend", "Dividend"],
        ["deposit", "Deposit"],
        ["withdrawal", "Withdrawal"],
        ["opening", "Opening positions"],
    ]


def test_the_request_of_each_kind() -> None:
    def request(kind: str, values: dict[str, str]) -> Any:
        return node("portfolioForm.request", [kind, values], FORM)

    # a blank field is left out, and so is a field of another kind the form still holds
    buy = {
        "ticker": " MSFT ",
        "shares": "30",
        "price": "1,480.00",
        "fee": "",
        "date": "2027-01-15",
        "note": "  ",
        "amount": "5",
    }
    assert request("buy", buy) == [
        {"kind": "buy", "date": "2027-01-15", "ticker": "MSFT", "shares": "30", "price": "1480.00"}
    ]
    dividend = {"ticker": "MSFT", "amount": "$ 99.60", "date": "2027-02-20", "note": " Q1 "}
    assert request("dividend", dividend) == [
        {
            "kind": "dividend",
            "date": "2027-02-20",
            "ticker": "MSFT",
            "amount": "99.60",
            "note": "Q1",
        }
    ]
    # the date is the one field every row carries: a blank one is sent empty, and the server
    # refuses it in words
    assert request("deposit", {"amount": "100", "date": " "}) == [
        {"kind": "deposit", "date": "", "amount": "100"}
    ]
    assert request("opening", OPENING) == [
        {"kind": "opening", "date": "2026-12-09", "amount": "24500"},
        *LINES,
    ]
    assert request("opening", OPENING | {"cash": " "}) == LINES


def test_the_payload_is_what_the_server_stores() -> None:
    buy = {
        "kind": "buy",
        "date": "2027-01-15",
        "ticker": "msft",
        "shares": "30",
        "price": "480.00",
        "fee": "1.00",
    }
    assert node("portfolioForm.payload", [[buy]], FORM) == [
        ["kind", "buy"],
        ["ticker", "MSFT"],
        ["shares", "30"],
        ["price", "480.00"],
        ["fee", "1.00"],
        ["date", "2027-01-15"],
    ]
    dividend = {
        "kind": "dividend",
        "date": "2027-02-20",
        "ticker": "MSFT",
        "amount": "99.60",
        "note": "Q1",
    }
    assert node("portfolioForm.payload", [[dividend]], FORM) == [
        ["kind", "dividend"],
        ["ticker", "MSFT"],
        ["amount", "99.60"],
        ["date", "2027-02-20"],
        ["note", "Q1"],
    ]
    opening = [{"kind": "opening", "date": "2026-12-09", "amount": "24500"}, *LINES]
    assert node("portfolioForm.payload", [opening], FORM) == [
        ["date", "2026-12-09"],
        ["cash", "24500"],
        ["line 1", "GOOG 180 at 151.20"],
        ["line 2", "MSFT 120 at 302.40"],
    ]
    assert node("portfolioForm.payload", [LINES], FORM)[:2] == [
        ["date", "2026-12-09"],
        ["line 1", "GOOG 180 at 151.20"],
    ]


def test_the_form_opens_on_the_computer_s_date() -> None:
    assert node("portfolioForm.stamp", [2027, 1, 5], FORM) == "2027-01-05"
    # the date of the computer's own clock, at either end of its day, whatever its offset
    for hour in (0, 23):
        moment = {"$date": [2027, 0, 5, hour, 30]}
        assert node("portfolioForm.today", [moment], FORM) == "2027-01-05", hour
    script = _static_file("portfolio_form.js")
    assert "stamp(now.getFullYear(), now.getMonth() + 1, now.getDate())" in script
    assert "toISOString" not in script


def test_one_confirmation_keeps_one_key() -> None:
    script = _static_file("portfolio_form.js")
    assert script.count("Math.random()") == 1
    assert (
        "'pf-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 10)"
        in _function(script, "ask")
    )
    record = _function(script, "record")
    assert "if (state.pending) return;" in record
    assert "{ key: state.key, rows: state.rows }" in record


def test_an_answer_that_does_not_come_keeps_the_key() -> None:
    """Where no answer comes, or the server answers 500 or above, the write's fate is not known:
    the confirmation stays with its key and says so; an answered refusal alone goes back to the
    form (the controller's ruling R16)."""

    def outcome(*args: Any) -> Any:
        return node("portfolioForm.outcome", list(args), FORM)

    assert outcome(None, {"message": "Failed to fetch"}) == {
        "lost": "Not recorded yet: Failed to fetch" + AGAIN
    }
    for status in (500, 503):
        answer = {"ok": False, "status": status, "body": None}
        assert outcome(answer) == {
            "lost": f"Not recorded yet: the server answered {status}" + AGAIN
        }
    refused = {"ok": False, "status": 400, "body": {"detail": "JPM is not on Fairband's Screen"}}
    assert outcome(refused) == {"refused": "Not recorded: JPM is not on Fairband's Screen."}
    book = {"holdings": [], "totals": {"cash": 24500}, "transactions": 1}
    assert outcome({"ok": True, "status": 200, "body": {"rows": [], "portfolio": book}}) == {
        "book": book
    }
    script = _static_file("portfolio_form.js")
    for pin in (
        "'Not recorded yet: ' + err.message + AGAIN",
        "'Not recorded yet: the server answered ' + r.status + AGAIN",
        "var AGAIN = '. Confirm sends the same request again; it is recorded once.';",
    ):
        assert pin in script, pin
    # the key goes as the dialog closes, and nowhere else
    assert script.count("state.key = null") == 1
    assert "state.key = null;" in _function(script, "close")


def test_a_200_with_no_portfolio_is_an_answer_that_did_not_come() -> None:
    """A 200 whose body is not JSON, or holds no portfolio, says nothing of the write: the
    confirmation stays with its key and says so, as where no answer came (the controller's ruling
    R16); and no fault of the page's own code leaves the dialog confirming (the final review's
    I-3)."""

    def outcome(*args: Any) -> Any:
        return node("portfolioForm.outcome", list(args), FORM)

    lost = {"lost": "Not recorded yet: the server answered 200 with no portfolio" + AGAIN}
    assert outcome({"ok": True, "status": 200, "body": None}) == lost
    assert outcome({"ok": True, "status": 200, "body": {"rows": []}}) == lost
    script = _static_file("portfolio_form.js")
    assert "'Not recorded yet: the server answered ' + r.status + ' with no portfolio' +" in (
        _function(script, "outcome")
    )
    record = _function(script, "record")
    tail = record[record.rindex(".catch(function () {") :]
    assert tail.index("state.pending = false;") < tail.index("draw();")


def test_the_button_pressed_again_keeps_the_open_dialog() -> None:
    """The head's Record a transaction button can take the focus under the dialog's backdrop:
    pressed while the dialog is open, or while a write is in flight, it changes nothing, so a
    request whose answer did not come keeps its key and its step, and the form keeps what was
    typed (8.6, "One request is one write"; the final review's I-2)."""
    now = {"$date": [2027, 0, 15, 9, 30]}

    def opens(held: dict[str, Any], kind: str) -> Any:
        return node("portfolioForm.opens", [held, kind, now], FORM)

    opened = opens({"open": False}, "buy")
    assert opened == {
        "open": True,
        "kind": "buy",
        "values": {"date": "2027-01-15"},
        "step": "form",
        "rows": None,
        "key": None,
        "pending": False,
        "error": None,
        "lost": None,
        "matches": False,
        "active": 0,
        "focus": "#app-pf-form-kind",
    }
    rows = [{"kind": "buy", "date": "2027-01-15", "ticker": "MSFT", "shares": "30", "price": "1"}]
    lost = opened | {
        "step": "confirm",
        "rows": rows,
        "key": "pf-1",
        "lost": "Not recorded yet: Failed to fetch" + AGAIN,
        "focus": None,
    }
    assert opens(lost, "opening") == lost
    typed = opened | {"values": {"date": "2027-01-15", "ticker": "MSFT", "shares": "30"}}
    assert opens(typed, "opening") == typed
    assert opens(lost | {"pending": True, "lost": None}, "opening")["key"] == "pf-1"
    # closed, the dialog opens afresh, with no key
    closed = opens(lost | {"open": False, "key": None}, "opening")
    assert (closed["kind"], closed["step"], closed["key"], closed["lost"]) == (
        "opening",
        "form",
        None,
        None,
    )
    script = _static_file("portfolio_form.js")
    assert "if (held.pending || held.open) return held;" in _function(script, "opens")
    assert "var next = opens(state, kind, new Date());" in _function(script, "open")


def test_a_request_whose_fate_is_not_known_cannot_be_changed() -> None:
    """While a sent request's fate is not known, its write may stand under its key: Cancel and
    Escape on the confirmation close the dialog and the view reads the portfolio again, so the
    request is sent again as it is or not at all. Where its fate is known (none sent yet, or a
    refusal answered) they show the form again (the controller's ruling R17)."""

    def cancels(step: str, lost: str | None) -> Any:
        return node("portfolioForm.cancels", [step, lost], FORM)

    lost = "Not recorded yet: Failed to fetch" + AGAIN
    assert cancels("form", None) == "close"
    assert cancels("confirm", None) == "form"
    assert cancels("confirm", lost) == "close"
    script = _static_file("portfolio_form.js")
    cancel = _function(script, "cancel")
    assert "if (cancels(state.step, state.lost) === 'form') {" in cancel
    assert cancel.index("close();") < cancel.index("if (unknown) P.portfolio.load();")
    # the confirmation's Cancel and the dialog's Escape both go through it
    assert "onCancel: cancel" in script
    assert "cancel();" in _function(script, "Dialog")
    # a Confirm sends the rows Continue made, and the answer that did not come leaves them
    assert script.count("state.rows = ") == 1
    assert "state.rows = request(state.kind, values);" in _function(script, "ask")


def test_the_form_s_words() -> None:
    script = _static_file("portfolio_form.js")
    for pin in (
        "'Record a transaction'",
        "'Record this transaction'",
        "'Record these opening positions'",
        "'A transaction is never changed. To correct one, reverse it.'",
        "'one line a holding: ticker, shares, average cost'",
        "P.refusal('Not recorded', r)",
        "inputMode: 'decimal'",
        "price: 'a share'",
        "fee: 'optional'",
        "note: 'optional'",
        "cash: 'optional'",
    ):
        assert pin in script, pin


def test_the_panel_draws_the_form() -> None:
    """The portfolio's panel has one React root: its view draws the form's dialog last, and the
    form draws through it (the controller's ruling R15)."""
    script = _static_file("portfolio.js")
    assert "P.portfolioForm ? P.portfolioForm.view() : null" in _function(script, "View")
    assert "draw: draw" in script
