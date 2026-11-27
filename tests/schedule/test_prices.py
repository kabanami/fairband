"""The live prices held in memory (spec 2026-11-27 automatic refresh, 4.2): a read of FMP's
``batch-quote-short`` in batches of 1,000, held under the symbols asked; when an ask starts a read;
what a refused account, a 429 and any other failure do; how long what is held stands, until the
next open or a record of the prices stored after the read; and the day's change. The client is a
stub, the clock one the test moves, the calendar the plain one, the store's runs a database the
test adds to and a read runs in line (``support.live_prices``)."""

import logging
import sqlite3
import threading
from collections.abc import Callable, Sequence
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from support.live_prices import (
    HOLD_S,
    NOW,
    Clock,
    Records,
    Stub,
    Values,
    at,
    in_line,
    live_prices,
    never,
)

from fairband.schedule.prices import (
    QUOTE_BATCH,
    THREAD_NAME,
    Held,
    LivePrices,
    Quote,
    day_change,
)
from fairband.schedule.session import Calendar
from fairband.store.refreshes import Finished
from fairband.vendors.http import VendorError

SYMBOLS = ["ACME", "BRK.B"]
ROWS: list[dict[str, object]] = [{"symbol": "ACME", "price": 47.1, "change": -0.9, "volume": 10}]


@pytest.fixture
def stub() -> Stub:
    return Stub(list(ROWS))


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def values() -> Values:
    return Values()


@pytest.fixture
def records(tmp_path: Path) -> Records:
    return Records(tmp_path / "f.db")


@pytest.fixture
def live(stub: Stub, clock: Clock, values: Values, records: Records) -> LivePrices:
    return live_prices(stub, SYMBOLS, clock, values, records=records)


def test_a_read_holds_each_price_under_the_symbol_asked(stub: Stub, live: LivePrices) -> None:
    stub.rows = [
        {"symbol": "ACME", "price": 47.1, "change": -0.9, "volume": 10},
        {"symbol": "BRK-B", "price": 500.0, "change": 2.5, "volume": 10},
    ]
    live.read()
    held = live.held()
    assert held.quotes == {"ACME": Quote(47.1, -0.9), "BRK.B": Quote(500.0, 2.5)}
    assert (held.at, held.day) == (at("2026-11-25T15:00:00"), date(2026, 11, 25))
    assert stub.asked == [["ACME", "BRK.B"]]


def test_a_thousand_symbols_go_in_one_call_and_the_next_in_another() -> None:
    names = [f"S{i}" for i in range(1558)]
    stub = Stub([])
    live = live_prices(stub, names, Clock(), Values())
    live.read()
    assert QUOTE_BATCH == 1000
    assert [len(call) for call in stub.asked] == [1000, 558]
    assert [name for call in stub.asked for name in call] == names


def test_a_price_of_zero_or_less_or_none_is_left_out(stub: Stub, live: LivePrices) -> None:
    stub.rows = [
        {"symbol": "ACME", "price": 0, "change": 0},
        {"symbol": "BRK-B", "price": None, "change": None},
    ]
    live.read()
    assert live.held().quotes == {}


def test_a_row_of_a_symbol_not_asked_or_with_no_number_for_its_change_is_left_out(
    stub: Stub, live: LivePrices
) -> None:
    stub.rows = [
        {"symbol": "ZZZZ", "price": 5.0, "change": 0.1},
        {"symbol": "ACME", "price": 47.1, "change": None},
        {"symbol": "BRK-B", "price": "500", "change": 2.5},
        ["BRK-B", 500.0, 2.5],
        {"symbol": "BRK-B", "price": 500.0, "change": 2.5},
    ]
    live.read()
    assert live.held().quotes == {"BRK.B": Quote(500.0, 2.5)}


def test_an_ask_inside_the_interval_reads_nothing(
    stub: Stub, live: LivePrices, clock: Clock
) -> None:
    live.ask()
    clock.now += timedelta(seconds=9)
    live.ask()
    assert len(stub.asked) == 1
    clock.now += timedelta(seconds=1)
    live.ask()
    assert len(stub.asked) == 2


def test_an_ask_returns_what_is_held_before_the_new_read(stub: Stub, clock: Clock) -> None:
    pending: list[Callable[[], None]] = []
    live = live_prices(stub, SYMBOLS, clock, Values(), spawn=pending.append)
    assert live.ask().quotes == {}
    assert len(pending) == 1
    live.ask()
    assert len(pending) == 1  # one read at a time
    pending.pop()()
    assert live.held().quotes == {"ACME": Quote(47.1, -0.9)}
    assert live.ask().quotes == {"ACME": Quote(47.1, -0.9)}


def test_a_read_runs_on_a_daemon_thread_of_its_own(
    stub: Stub, clock: Clock, values: Values
) -> None:
    gate = threading.Event()

    def symbols() -> Sequence[str]:
        gate.wait(timeout=5)  # the read waits here until the test has seen its thread
        return SYMBOLS

    live = LivePrices(stub, symbols, Calendar, values, never, clock, HOLD_S)  # type: ignore[arg-type]
    live.ask()
    [thread] = [thread for thread in threading.enumerate() if thread.name == THREAD_NAME]
    assert thread.daemon and live.held().quotes == {}
    gate.set()
    thread.join(timeout=5)
    assert live.held().quotes == {"ACME": Quote(47.1, -0.9)}


def test_a_spawn_that_fails_frees_the_read_for_the_next_ask(stub: Stub, clock: Clock) -> None:
    tries: list[Callable[[], None]] = []

    def no_thread(work: Callable[[], None]) -> None:
        tries.append(work)
        raise RuntimeError("can't start new thread")

    live = live_prices(stub, SYMBOLS, clock, Values(), spawn=no_thread)
    with pytest.raises(RuntimeError):
        live.ask()
    with pytest.raises(RuntimeError):
        live.ask()
    assert len(tries) == 2


def test_no_read_outside_the_session_and_the_last_prices_stay(
    stub: Stub, live: LivePrices, clock: Clock, records: Records
) -> None:
    """The last prices stay between the close and the day's record: a record still running at
    16:40 leaves them. With no record stored, they stay until the next session opens."""
    live.read()
    clock.now = at("2026-11-25T21:20:00")
    live.ask()
    assert len(stub.asked) == 1
    assert live.live() and live.held().quotes
    records.run("price", RECORD, status=None)
    clock.now = at("2026-11-25T21:40:00")
    assert live.live() and live.held().quotes
    # The next session opens: the plain calendar has no holiday.
    clock.now = at("2026-11-26T14:30:00")
    assert live.held().quotes == {}


# The day's price record starts at 16:30 in New York, and the evening's ask comes at 19:00.
RECORD = at("2026-11-25T21:30:00")
EVENING = at("2026-11-26T00:00:00")


@pytest.mark.parametrize("kind", ["price", "full"])
def test_a_record_stored_after_the_read_ends_the_held_prices(
    stub: Stub, live: LivePrices, clock: Clock, records: Records, kind: str
) -> None:
    """A read at 15:00 in New York and a price or full run started at 16:30 that ended done: its
    record holds newer prices, so an ask at 19:00 answers none, live prices no longer run, and
    nothing is read."""
    clock.now = at("2026-11-25T20:00:00")
    live.read()
    records.run(kind, RECORD)
    clock.now = EVENING
    assert live.ask() == Held(None, None, {})
    assert live.held() == Held(None, None, {})
    assert not live.live()
    assert len(stub.asked) == 1


@pytest.mark.parametrize(
    ("started", "status"),
    [
        (at("2026-11-25T19:00:00"), "done"),  # 14:00 in New York, before the read
        (RECORD, "failed"),
        (RECORD, "cancelled"),
        (RECORD, None),  # still running
    ],
    ids=["before-the-read", "failed", "cancelled", "running"],
)
def test_a_run_before_the_read_or_not_done_leaves_the_held_prices(
    stub: Stub,
    live: LivePrices,
    clock: Clock,
    records: Records,
    started: datetime,
    status: Finished | None,
) -> None:
    clock.now = at("2026-11-25T20:00:00")
    live.read()
    records.run("price", started, status)
    clock.now = EVENING
    assert live.ask().quotes == {"ACME": Quote(47.1, -0.9)}
    assert live.live()


def test_inside_a_session_a_superseded_read_is_read_again_at_the_next_ask(
    stub: Stub, live: LivePrices, clock: Clock, records: Records
) -> None:
    """A record stored inside the session after the read (a price refresh pressed by an agent):
    the next ask holds nothing and reads again, inside the interval."""
    live.read()
    records.run("price", NOW + timedelta(seconds=2))
    clock.now = NOW + timedelta(seconds=5)
    assert live.ask() == Held(None, None, {})
    assert len(stub.asked) == 2
    assert live.held().at == NOW + timedelta(seconds=5)


def test_a_read_outside_the_session_calls_nothing(
    stub: Stub, live: LivePrices, clock: Clock
) -> None:
    clock.now = at("2026-11-25T21:20:00")
    live.read()
    assert stub.asked == [] and live.held() == Held(None, None, {})


def test_a_restart_inside_a_session_says_live_with_no_price_yet(live: LivePrices) -> None:
    assert live.live() and live.held() == Held(None, None, {})


def test_the_switch_off_stops_the_reads_and_gives_nothing(
    stub: Stub, live: LivePrices, values: Values
) -> None:
    live.read()
    values.automatic = False
    live.ask()
    assert len(stub.asked) == 1
    assert not live.live() and live.held().quotes == {}


@pytest.mark.parametrize("status", [401, 402, 403])
def test_an_account_that_is_refused_is_not_asked_again(
    stub: Stub, live: LivePrices, clock: Clock, status: int
) -> None:
    stub.fail = VendorError("no", status, False)
    live.read()
    clock.now += timedelta(seconds=60)
    live.ask()
    assert len(stub.asked) == 1
    assert not live.live()


def test_a_bad_or_revoked_key_is_a_refusal_logged_once(
    stub: Stub, live: LivePrices, clock: Clock, caplog: pytest.LogCaptureFixture
) -> None:
    """The final review: a bad or revoked key answers 401 at every read. It refuses the account
    as a 402 or a 403 does, so the page no longer says live with no time, and the log says so once,
    whatever is asked after."""
    stub.fail = VendorError("no", 401, False)
    with caplog.at_level(logging.WARNING, logger="fairband.schedule"):
        live.read()
        for _ in range(3):
            clock.now += timedelta(seconds=10)
            live.ask()
            live.read()
    refused = "live prices: FMP refused the account (HTTP 401); none are read until the server"
    assert [(r.levelno, r.getMessage()) for r in caplog.records] == [
        (logging.WARNING, refused + " restarts")
    ]
    assert len(stub.asked) == 1 and not live.live()


def test_a_refused_account_drops_the_prices_it_held(
    stub: Stub, live: LivePrices, clock: Clock
) -> None:
    live.read()
    stub.fail = VendorError("no", 403, False)
    clock.now += timedelta(seconds=10)
    live.ask()
    assert len(stub.asked) == 2
    assert not live.live() and live.held() == Held(None, None, {})


def test_a_429_waits_the_hold_and_takes_none_on_the_limiter(
    stub: Stub, live: LivePrices, clock: Clock
) -> None:
    stub.fail = VendorError("slow down", 429, True)
    live.read()
    stub.fail = None
    clock.now += timedelta(seconds=59)
    live.ask()
    assert len(stub.asked) == 1
    clock.now += timedelta(seconds=1)
    live.ask()
    assert len(stub.asked) == 2


def test_another_failure_leaves_what_is_held(stub: Stub, live: LivePrices, clock: Clock) -> None:
    live.read()
    first = live.held()
    stub.fail = VendorError("down", 503, True)
    clock.now += timedelta(seconds=10)
    live.ask()
    assert len(stub.asked) == 2
    assert live.held() == first and live.live()
    clock.now += timedelta(seconds=10)
    live.ask()
    assert len(stub.asked) == 3


def test_an_answer_that_is_no_list_leaves_what_is_held(
    stub: Stub, live: LivePrices, clock: Clock
) -> None:
    live.read()
    first = live.held()
    stub.rows = {"Error Message": "x"}  # type: ignore[assignment]
    clock.now += timedelta(seconds=10)
    live.ask()
    assert len(stub.asked) == 2 and live.held() == first


def test_no_read_raises_and_the_next_ask_reads_again(stub: Stub, clock: Clock) -> None:
    calls: list[int] = []

    def symbols() -> Sequence[str]:
        calls.append(1)
        if len(calls) == 1:
            raise sqlite3.OperationalError("database is locked")
        return SYMBOLS

    live = LivePrices(
        stub,  # type: ignore[arg-type]
        symbols,
        Calendar,
        Values(),
        never,
        clock,
        HOLD_S,
        in_line,
    )
    live.read()
    assert live.held() == Held(None, None, {})
    live.ask()
    assert len(calls) == 2 and live.held().quotes == {"ACME": Quote(47.1, -0.9)}


def test_no_key_means_no_live_prices() -> None:
    assert not LivePrices(None, lambda: SYMBOLS, Calendar, Values(), never, Clock(), HOLD_S).live()


def test_the_day_s_change_in_percent() -> None:
    assert day_change(47.1, -0.9) == pytest.approx(-1.875)
    assert day_change(45.0, -3.0) == pytest.approx(-6.25)


@pytest.mark.parametrize(("price", "change"), [(10.0, 10.0), (10.0, 12.0)])
def test_no_day_s_change_where_the_previous_close_is_zero_or_less(
    price: float, change: float
) -> None:
    assert day_change(price, change) is None
