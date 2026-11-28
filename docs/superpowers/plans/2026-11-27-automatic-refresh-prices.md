# Automatic Refresh, Part 1: Prices Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** While a Fairband page is shown in trading hours its prices update by themselves every 10
seconds, a setting, with the day's change, price ÷ value, P/E and forward P/E; one price refresh
is stored after each close with no press; and the Screen shows a Day column, a price's move in
teal or terracotta and price ÷ value as a number.

**Architecture:** A new package `fairband.schedule` holds four things: the values of
`schedule.json`, the trading session's calendar, the live prices kept in memory, and a scheduler
thread that starts the day's price record on the server's own worker. The page's asking drives
the price reads: `GET /api/prices` answers what the server holds and starts one FMP read when
that is older than the interval. The server applies the live price to five figures of a row when a
read carries `live=1`; between two such reads a new script, `prices.js`, applies the small price
answer to the rows the page holds, by the same arithmetic. Nothing live is stored and no result is
rebuilt outside a refresh.

**Tech Stack:** Python 3.13, FastAPI, SQLite, `zoneinfo` with the new dependency `tzdata`; plain
ES5 scripts with the vendored React (`h = React.createElement`), no build step; pytest tests that
read the scripts as text, run their helpers in node through `tests/web/page.mjs`, and drive the
header through `tests/web/header.mjs`.

**Spec:** `docs/superpowers/specs/2026-11-27-automatic-refresh-design.md`. Read it first; section
numbers below are its. This plan builds its part 1 (section 5): 4.1 for the price record alone,
4.2, 4.3, the first two settings of 4.5, and 4.6 points 1 to 14. The mockup the founder decided
on is beside it (`2026-11-27-automatic-refresh-mockup/`); where the two disagree the spec is
right.

## Global Constraints

- Work only in the worktree `.claude/worktrees/automatic-refresh-prices`, on the branch
  `worktree-automatic-refresh-prices`. Never edit the main checkout: the live server serves its
  page files.
- Never start a server on the live data folder (`~/.local/share/fairband`) and never send a write
  to the live server. A scratch server takes a scratch data folder, a spare port and, from Task 5
  on, `--no-schedule`.
- No test calls a vendor or reads the real clock. Test fixtures are synthetic; no vendor answer is
  committed. The key is never printed, logged or stored.
- No change to `fairband.engine.METHOD_VERSION`, to the policy file or its version, to the schema
  (it stays at 012 in this part), to an MCP tool or to an agent's write. The four kinds of run,
  their stages and their records stay as they are. `engine.route.reprice` is called by the price
  refresh alone.
- Motion: no `transition` and no `animation` beyond the highlight of a changed figure, which
  exists (`fb-changed`, `fb-gone`, 1.2 s, ease-out). A row that takes a new place moves at once.
- Scripts stay in the files' own manner: `var`, `function`, no arrow functions, a block comment
  on each function that says what it does and why. Each change to `bundle.js`, `bundle.css` or
  `index.d.ts` is a `// fairband:` patch (`/* fairband: */`, `/** fairband: */`) that names the
  spec.
- Every test is written first and seen to fail. A test that is removed or rewritten is named in
  the message of the commit that does it.
- Exact names, words and values, copied from the spec:
  - the flag `fairband serve --no-schedule`; the file `~/.config/fairband/schedule.json`; its
    names `automatic` (default `true`) and `price_seconds` (default `10`, a whole number from 5
    to 300); the routes `GET` and `PUT /api/schedule`, `GET /api/prices`, and the parameter
    `live=1`;
  - FMP's routes `batch-quote-short` (up to 1,000 symbols a call) and `holidays-by-exchange`;
  - a live read is allowed while the regular session is open or closed for less than 20 minutes;
    the day's price record is due 30 minutes after a close, until the next open, while no `price`
    or `full` run that ended `done` started later than 20 minutes after that close; a run that
    failed is tried again 60 minutes after its end, three tries at most;
  - the five live figures: the price, the day's change, price ÷ value with its band word, P/E and
    forward P/E; the price's date becomes the session's day;
  - the status line's words `prices 14:32 · ` and the hover "Quotes run up to 15 minutes behind
    the market.";
  - the Day column: head `Day`, two decimals, `+0.82%`, `−1.25%` with U+2212, `0.00%` in
    `ink-muted`; the Price vs value cell: `0.85x`, two decimals always, its hover the band's
    word; the meter's head: "0.95 × the reviewed value", two decimals always;
  - the tokens `move-up` (dark `#1aa391`, light `#007a65`) and `move-down` (dark `#d3704e`, light
    `#a34524`); the tint `color-mix(in srgb, var(--chart-pos-3) 38%, transparent)` for up and the
    same of `--chart-neg-3` for down, 1.2 s, ease-out;
  - the Settings block `Automatic updates`, its switch `Automatic updates` and its field
    `Seconds between price updates`.
- Every dispatched subagent, reviewers included, runs on Opus 5.5 at xhigh (the founder,
  2026-11-10).
- Before every commit, from the worktree, with no pipe after a step:
  `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q`.
  A commit of documents alone runs the short check of `CLAUDE.md`.
- A commit message is one plain sentence in the imperative and ends with
  `Co-Authored-By: Claude <model> <noreply@anthropic.com>`, naming the model that wrote the
  change. Nothing is pushed without the founder's word.

## Review Focus

Each is pinned by a test in the task named.

1. **A symbol FMP writes its own way.** `BRK.B` leaves as `BRK-B` and comes back as `BRK-B`; its
   price must land on the row `BRK.B`, not be dropped (Task 3).
2. **A quote that gives no day's change.** A price of zero or less, or a change equal to the price
   (a previous close of zero): the row keeps the record's price in the first case and shows an em
   dash for the day in the second; nothing divides by zero (Tasks 3, 4 and 7).
3. **A `schedule.json` a hand broke.** Not JSON, a string for a number, 4 or 301 seconds: the
   defaults apply, the Settings block says so in one sentence, and prices still update (Tasks 1
   and 9).
4. **A 429 on a price read while a refresh runs.** The read gives up with no retry and no hold on
   the shared limiter, so the refresh loses no time; the next read waits (Task 3).
5. **A server restarted in the middle of a session.** `/api/prices` says live with no price yet;
   the page keeps the record's figures, blanks no cell and tints nothing until prices come (Tasks
   3 and 7).

---

### Task 1: The schedule's values and their routes

**Files:**
- Create: `src/fairband/schedule/__init__.py` (a one-line docstring), `src/fairband/schedule/values.py`
- Create: `src/fairband/web/schedule_api.py`
- Modify: `src/fairband/web/app.py` (beside `add_launch_settings_routes`, line 583)
- Test: `tests/schedule/__init__.py`, `tests/schedule/test_values.py`, `tests/web/test_schedule_api.py`

**Interfaces:**
- Consumes: the pattern of `src/fairband/launch/settings.py` (`read_launch_file`,
  `write_launch_file`, `_replace`) and of `web/launch_api.py` (`add_launch_settings_routes`,
  `WriterOf`, the refusal `OWNERS` for an agent).
- Produces:
  - `FILE_NAME = "schedule.json"`, `NAMES = ("automatic", "price_seconds")`,
    `DEFAULTS: dict[str, Any] = {"automatic": True, "price_seconds": 10}`
  - `@dataclass(frozen=True) class ScheduleFile: values: dict[str, Any]; error: str | None`
  - `check_value(name: str, value: object) -> str | None`
  - `read_schedule_file(config_dir: Path) -> ScheduleFile` (never raises)
  - `write_schedule_file(config_dir: Path, changes: Mapping[str, Any]) -> ScheduleFile` (raises
    `ValueError("<name>: <words>")`)
  - `add_schedule_routes(app: FastAPI, config_dir: Path) -> None`

- [ ] **Step 1: Write the failing tests of the file**

```python
def test_no_file_gives_the_defaults(tmp_path: Path) -> None:
    assert read_schedule_file(tmp_path) == ScheduleFile(
        {"automatic": True, "price_seconds": 10}, None
    )


def test_a_write_keeps_the_other_value(tmp_path: Path) -> None:
    write_schedule_file(tmp_path, {"price_seconds": 30})
    write_schedule_file(tmp_path, {"automatic": False})
    assert read_schedule_file(tmp_path).values == {"automatic": False, "price_seconds": 30}


@pytest.mark.parametrize("value", [4, 301, 10.5, "10", True, None])
def test_the_interval_is_a_whole_number_from_5_to_300(tmp_path: Path, value: object) -> None:
    with pytest.raises(ValueError, match="price_seconds: must be a whole number from 5 to 300"):
        write_schedule_file(tmp_path, {"price_seconds": value})


@pytest.mark.parametrize("value", [0, 1, "true", None])
def test_the_switch_is_true_or_false(tmp_path: Path, value: object) -> None:
    with pytest.raises(ValueError, match="automatic: must be true or false"):
        write_schedule_file(tmp_path, {"automatic": value})


def test_an_unknown_name_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="full_at: no such value"):
        write_schedule_file(tmp_path, {"full_at": "02:00"})


@pytest.mark.parametrize("text", ["{not json", "[1, 2]", '{"price_seconds": 4}'])
def test_a_file_a_hand_broke_gives_the_defaults_and_one_sentence(tmp_path: Path, text: str) -> None:
    (tmp_path / "schedule.json").write_text(text, encoding="utf-8")
    found = read_schedule_file(tmp_path)
    assert found.values == DEFAULTS
    assert found.error == "schedule.json could not be read: the defaults apply."
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/schedule/test_values.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'fairband.schedule'`

- [ ] **Step 3: Write `values.py`**

Follow `launch/settings.py` function for function: the file is read at every call, a value the
file lacks takes its default, a file with any unusable value gives every default and the one
sentence, and a write goes through a temporary file in the same folder and `os.replace`, making
the folder where it is missing. A `bool` is no whole number here.

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest -q tests/schedule/test_values.py`
Expected: PASS

- [ ] **Step 5: Write the failing tests of the routes**

In `tests/web/test_schedule_api.py`, with the client and the `tmp_path / "config"` folder as
`tests/web/test_launch_settings_api.py` builds them:

```python
def test_the_read_gives_each_field_with_its_default(client: TestClient) -> None:
    assert client.get("/api/schedule").json() == {
        "fileError": None,
        "fields": [
            {
                "name": "automatic",
                "label": "Automatic updates",
                "help": "Fairband reads prices and new data by itself. "
                "Off stops every automatic call to FMP.",
                "value": True,
                "default": True,
                "range": None,
            },
            {
                "name": "price_seconds",
                "label": "Seconds between price updates",
                "help": "How often the page asks for new prices while it is shown in trading hours.",
                "value": 10,
                "default": 10,
                "range": "5 to 300",
            },
        ],
    }


def test_a_write_lands_and_is_read_back(client: TestClient) -> None:
    put = client.put("/api/schedule", json={"changes": {"price_seconds": 5}}, headers=HEADER)
    assert put.status_code == 200
    assert put.json()["fields"][1]["value"] == 5
    assert client.get("/api/schedule").json()["fields"][1]["value"] == 5


def test_a_value_out_of_range_is_refused_in_its_own_words(client: TestClient) -> None:
    put = client.put("/api/schedule", json={"changes": {"price_seconds": 301}}, headers=HEADER)
    assert put.status_code == 400
    assert put.json()["detail"] == "price_seconds: must be a whole number from 5 to 300"


def test_a_broken_file_is_named_and_the_defaults_shown(client: TestClient, config: Path) -> None:
    (config / "schedule.json").write_text("{not json", encoding="utf-8")
    body = client.get("/api/schedule").json()
    assert body["fileError"] == "schedule.json could not be read: the defaults apply."
    assert [f["value"] for f in body["fields"]] == [True, 10]
```

Add two more in the manner of the launch settings' tests: a write without the request header
answers 403; an agent's write answers 403 with the launch settings' refusal `OWNERS`.

- [ ] **Step 6: Run, see them fail, write `schedule_api.py`, register it in `app.py`, run again**

Run: `uv run pytest -q tests/web/test_schedule_api.py`
Expected: FAIL with 404, then PASS

- [ ] **Step 7: Commit**

```bash
git add src/fairband/schedule tests/schedule src/fairband/web/schedule_api.py src/fairband/web/app.py tests/web/test_schedule_api.py
git commit -m "Keep the automatic updates' switch and the price interval in schedule.json, with a read and a write for the page"
```

---

### Task 2: The trading session's calendar

**Files:**
- Modify: `pyproject.toml` (dependency `tzdata`), `uv.lock` (by `uv lock`)
- Modify: `src/fairband/vendors/fmp.py` (one method and its line in the module's list of routes)
- Create: `src/fairband/schedule/session.py`
- Test: `tests/vendors/test_fmp.py` (one `_route` entry), `tests/schedule/test_session.py`

**Interfaces:**
- Consumes: `Fmp._get` (`vendors/fmp.py:313`), `VendorError`.
- Produces:
  - `Fmp.holidays(self, exchange: str, start: date, end: date) -> VendorResponse`, the route
    `holidays-by-exchange` with `{"exchange": exchange, "from": start.isoformat(), "to": end.isoformat()}`
  - `@dataclass(frozen=True) class Session: opens: datetime; closes: datetime` (aware, UTC)
  - `class Calendar` with `__init__(self, closed: frozenset[date] = frozenset(), early: Mapping[date, time] | None = None)`,
    `session_on(self, day: date) -> Session | None`,
    `live_day(self, now: datetime) -> date | None` (the session's day while it is open or closed
    for less than 20 minutes), `last_close(self, now: datetime) -> datetime` (the newest close
    at or before `now`), `next_open(self, now: datetime) -> datetime` (the first open after
    `now`)
  - `calendar_from(payload: object) -> Calendar`
  - `class Sessions` with `__init__(self, fmp: Fmp | None, clock: Callable[[], datetime])` and
    `calendar(self) -> Calendar`

- [ ] **Step 1: Add `tzdata` and the route**

Run `uv add tzdata`. Add `_route("holidays", lambda f: f.holidays("NASDAQ", date(2026, 11, 27), date(2026, 12, 11)), "holidays-by-exchange", {"exchange": "NASDAQ", "from": "2026-11-27", "to": "2026-12-11"})`
to `ROUTES` in `tests/vendors/test_fmp.py`, run `uv run pytest -q tests/vendors/test_fmp.py`
(FAIL: no attribute `holidays`), add the method and its line in the module docstring's list of
routes (checked 2026-11-27, every plan), run again (PASS).

- [ ] **Step 2: Write the failing tests of the calendar**

```python
def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


HOLIDAYS = [
    {"exchange": "NASDAQ", "date": "2026-11-26", "name": "Thanksgiving Day", "isClosed": True,
     "adjOpenTime": None, "adjCloseTime": None},
    {"exchange": "NASDAQ", "date": "2026-11-27", "name": "Thanksgiving (early close)",
     "isClosed": None, "adjOpenTime": None, "adjCloseTime": "13:00", "isFullyClosed": False},
]


def test_a_weekday_session_runs_0930_to_1600_in_new_york() -> None:
    assert Calendar().session_on(date(2026, 11, 25)) == Session(
        at("2026-11-25T14:30:00"), at("2026-11-25T21:00:00")
    )


def test_summer_time_moves_the_session_by_an_hour() -> None:
    assert Calendar().session_on(date(2026, 7, 1)) == Session(
        at("2026-07-01T13:30:00"), at("2026-07-01T20:00:00")
    )


def test_a_weekend_has_no_session() -> None:
    assert Calendar().session_on(date(2026, 11, 28)) is None


def test_fmp_s_answer_closes_a_holiday_and_ends_a_day_early() -> None:
    calendar = calendar_from(HOLIDAYS)
    assert calendar.session_on(date(2026, 11, 26)) is None
    assert calendar.session_on(date(2026, 11, 27)).closes == at("2026-11-27T18:00:00")


def test_an_answer_of_another_shape_gives_the_plain_calendar() -> None:
    assert calendar_from({"Error Message": "x"}).session_on(date(2026, 11, 26)) is not None


def test_live_reads_run_from_the_open_to_twenty_minutes_after_the_close() -> None:
    calendar = Calendar()
    assert calendar.live_day(at("2026-11-25T14:29:59")) is None
    assert calendar.live_day(at("2026-11-25T14:30:00")) == date(2026, 11, 25)
    assert calendar.live_day(at("2026-11-25T21:19:59")) == date(2026, 11, 25)
    assert calendar.live_day(at("2026-11-25T21:20:00")) is None


def test_the_last_close_and_the_next_open_skip_closed_days() -> None:
    calendar = calendar_from(HOLIDAYS)
    saturday = at("2026-11-28T12:00:00")
    assert calendar.last_close(saturday) == at("2026-11-27T18:00:00")
    assert calendar.next_open(saturday) == at("2026-11-30T14:30:00")
    assert calendar.last_close(at("2026-11-27T15:00:00")) == at("2026-11-25T21:00:00")
```

And of `Sessions`, with a stub in place of the client that counts its `holidays` calls and a
clock the test moves:

```python
def test_the_holidays_are_asked_once_a_new_york_day(stub, clock) -> None:
    sessions = Sessions(stub, clock)
    sessions.calendar()
    sessions.calendar()
    assert stub.calls == 1
    clock.now = at("2026-11-28T06:00:00")  # the next New York day
    sessions.calendar()
    assert stub.calls == 2


def test_a_failed_call_gives_the_plain_calendar_and_is_asked_again_an_hour_later(stub, clock) -> None:
    stub.fail = VendorError("down", 503, True)
    sessions = Sessions(stub, clock)
    assert sessions.calendar().session_on(date(2026, 11, 26)) is not None
    sessions.calendar()
    assert stub.calls == 1
    clock.now += timedelta(minutes=60)
    sessions.calendar()
    assert stub.calls == 2


def test_no_client_gives_the_plain_calendar() -> None:
    assert Sessions(None, lambda: at("2026-11-27T12:00:00")).calendar().session_on(date(2026, 11, 26))
```

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest -q tests/schedule/test_session.py`
Expected: FAIL, no module `fairband.schedule.session`

- [ ] **Step 4: Write `session.py`**

`ZoneInfo("America/New_York")` gives the hours' zone; the regular hours are 09:30 and 16:00. A
row of FMP's answer with `isClosed` true closes its date; a row with an `adjCloseTime` ends its
day then. `Sessions` asks from 7 days before the New York day to 14 days after it, so a close of
the last days keeps its holiday or its early hour, holds the answer for that day, and is safe to
call from several threads (one lock).

- [ ] **Step 5: Run them and see them pass, then commit**

Run: `uv run pytest -q tests/schedule/test_session.py tests/vendors/test_fmp.py`
Expected: PASS

```bash
git add pyproject.toml uv.lock src/fairband/vendors/fmp.py src/fairband/schedule/session.py tests/vendors/test_fmp.py tests/schedule/test_session.py
git commit -m "Read the trading session's hours, early closes and holidays into a calendar"
```

---

### Task 3: The live prices and their read

**Files:**
- Modify: `src/fairband/vendors/fmp.py` (one method, one docstring line)
- Create: `src/fairband/schedule/prices.py`
- Modify: `src/fairband/web/app.py` (`create_app` gains `live`; `_VENDOR_READS` gains
  `r"|/api/prices"`; the route)
- Test: `tests/vendors/test_fmp.py`, `tests/schedule/test_prices.py`, `tests/web/test_prices_api.py`

**Interfaces:**
- Consumes: `read_schedule_file` (Task 1), `Calendar` (Task 2), `to_fmp_symbol`
  (`vendors/fmp.py:139`), `latest_companies` (`store/companies.py`), `VendorError.status`.
- Produces:
  - `Fmp.quote_short(self, symbols: Sequence[str]) -> VendorResponse`, the route
    `batch-quote-short` with `{"symbols": "A,B"}` in FMP's form of each symbol
  - `QUOTE_BATCH = 1000`
  - `day_change(price: float, change: float) -> float | None`, the day's change in percent:
    `change / (price - change) * 100`, or `None` where `price - change` is zero or less
  - `@dataclass(frozen=True) class Quote: price: float; change: float`
  - `@dataclass(frozen=True) class Held: at: datetime | None; day: date | None; quotes: Mapping[str, Quote]`
  - `class LivePrices` with
    `__init__(self, fmp: Fmp | None, symbols: Callable[[], Sequence[str]], calendar: Callable[[], Calendar], values: Callable[[], ScheduleFile], clock: Callable[[], datetime], hold_s: float, spawn: Callable[[Callable[[], None]], None] = <a daemon thread>)`,
    `live(self) -> bool`, `held(self) -> Held`, `ask(self) -> Held`, `read(self) -> None`
  - `create_app(..., live: LivePrices | None = None)`
  - `GET /api/prices` answers
    `{"live": bool, "at": str | None, "day": str | None, "interval": int, "prices": {symbol: [price, change]}}`

**The rules `LivePrices` keeps (spec 4.2):**
- `read()` reads FMP for `symbols()` in batches of `QUOTE_BATCH` and replaces what is held, with
  `at = clock()` and `day = calendar().live_day(clock())`. A row with a price of zero or less, or
  with no number for its price, is left out. A symbol comes back in FMP's form and is stored under
  the form it was asked in.
- A read is due when: `fmp` is not `None`; `values().values["automatic"]` is true; the account was
  not refused; `calendar().live_day(clock())` is a day; nothing is held, or what is held is
  `price_seconds` old or older, or is another day's; and the clock is past the wait a 429 set.
- `ask()` returns `held()` at once and, where a read is due and none runs, hands `read` to
  `spawn`. One read at a time.
- A `VendorError` with status 402 or 403 refuses the account until the server restarts. One with
  429 sets the wait to `clock() + hold_s` seconds. Any other leaves what is held. No read raises.
- `held()` is what the last read stored, until a session after its day opens: from then it is
  the empty `Held`, and so it is while the switch is off.
- `live()` is true where a read could run now or `held()` holds prices: so the last session's
  prices stay on the page after its close, until the next open; a server restarted in the
  evening shows records; and one restarted inside a session says live with no price yet.

- [ ] **Step 1: The route**

Add `_route("quote_short", lambda f: f.quote_short(["ACME", "BRK.B"]), "batch-quote-short", {"symbols": "ACME,BRK-B"})`
to `ROUTES`, see it fail, add the method (it raises `ValueError` on no symbol, as `quote` does)
and its docstring line (checked 2026-11-27: symbol, price, change, volume; Premium and Ultimate),
see it pass.

- [ ] **Step 2: Write the failing tests of the prices**

Use a stub client whose `quote_short(symbols)` records each call and answers a `VendorResponse`
whose `json` is `stub.rows`, or raises `stub.fail`; `spawn=lambda work: work()` runs a read in
line; `clock` is an object the test moves; the calendar is `Calendar()` and the time
`2026-11-25T15:00:00` UTC, inside the session.

```python
def test_a_read_holds_each_price_under_the_symbol_asked(stub, live) -> None:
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
    ...  # build `live` over `names`
    live.read()
    assert [len(call) for call in stub.asked] == [1000, 558]


def test_a_price_of_zero_or_less_or_none_is_left_out(stub, live) -> None:
    stub.rows = [
        {"symbol": "ACME", "price": 0, "change": 0},
        {"symbol": "BRK-B", "price": None, "change": None},
    ]
    live.read()
    assert live.held().quotes == {}


def test_an_ask_inside_the_interval_reads_nothing(stub, live, clock) -> None:
    live.ask()
    clock.now += timedelta(seconds=9)
    live.ask()
    assert len(stub.asked) == 1
    clock.now += timedelta(seconds=1)
    live.ask()
    assert len(stub.asked) == 2


def test_an_ask_returns_what_is_held_before_the_new_read(stub, clock) -> None:
    pending: list[Callable[[], None]] = []
    live = ...  # with spawn=pending.append
    assert live.ask().quotes == {}
    assert len(pending) == 1
    live.ask()
    assert len(pending) == 1  # one read at a time


def test_no_read_outside_the_session_and_the_last_prices_stay(stub, live, clock) -> None:
    live.read()
    clock.now = at("2026-11-25T21:20:00")
    live.ask()
    assert len(stub.asked) == 1
    assert live.live() and live.held().quotes
    clock.now = at("2026-11-26T14:30:00")  # the next session opens: the plain calendar has no holiday
    assert live.held().quotes == {}


def test_a_restart_inside_a_session_says_live_with_no_price_yet(live) -> None:
    assert live.live() and live.held() == Held(None, None, {})


def test_the_switch_off_stops_the_reads_and_gives_nothing(stub, live, values) -> None:
    live.read()
    values.automatic = False
    live.ask()
    assert len(stub.asked) == 1
    assert not live.live() and live.held().quotes == {}


@pytest.mark.parametrize("status", [402, 403])
def test_an_account_that_is_refused_is_not_asked_again(stub, live, clock, status) -> None:
    stub.fail = VendorError("no", status, False)
    live.read()
    clock.now += timedelta(seconds=60)
    live.ask()
    assert len(stub.asked) == 1
    assert not live.live()


def test_a_429_waits_the_hold_and_takes_none_on_the_limiter(stub, live, clock) -> None:
    stub.fail = VendorError("slow down", 429, True)
    live.read()
    stub.fail = None
    clock.now += timedelta(seconds=59)
    live.ask()
    assert len(stub.asked) == 1
    clock.now += timedelta(seconds=1)
    live.ask()
    assert len(stub.asked) == 2


def test_no_key_means_no_live_prices() -> None:
    assert not LivePrices(None, ...).live()


def test_the_day_s_change_in_percent() -> None:
    assert day_change(47.1, -0.9) == pytest.approx(-1.875)
    assert day_change(45.0, -3.0) == pytest.approx(-6.25)


@pytest.mark.parametrize(("price", "change"), [(10.0, 10.0), (10.0, 12.0)])
def test_no_day_s_change_where_the_previous_close_is_zero_or_less(price: float, change: float) -> None:
    assert day_change(price, change) is None
```

- [ ] **Step 3: See them fail, write `prices.py`, see them pass**

Run: `uv run pytest -q tests/schedule/test_prices.py`

- [ ] **Step 4: Write the failing tests of the route**

In `tests/web/test_prices_api.py`, with an app built as `tests/support/web_app.py` builds one and
`live=` a `LivePrices` over the stub:

```python
def test_the_read_stands_under_the_request_header(client: TestClient) -> None:
    assert client.get("/api/prices").status_code == 403


def test_the_read_answers_what_is_held(client: TestClient, live: LivePrices) -> None:
    live.read()
    assert client.get("/api/prices", headers=HEADER).json() == {
        "live": True,
        "at": "2026-11-25T15:00:00+00:00",
        "day": "2026-11-25",
        "interval": 10,
        "prices": {"AAPL": [201.5, -1.25]},
    }


def test_no_live_prices_answers_so(client_without_live: TestClient) -> None:
    assert client_without_live.get("/api/prices", headers=HEADER).json() == {
        "live": False, "at": None, "day": None, "interval": 10, "prices": {},
    }


def test_an_ask_starts_the_read_that_is_due(client: TestClient, stub) -> None:
    client.get("/api/prices", headers=HEADER)
    assert len(stub.asked) == 1
```

The symbols `LivePrices` asks for, as `__main__` will wire them in Task 5, are the latest
universe's admitted companies that hold a snapshot; here the test passes its own list.

- [ ] **Step 5: See them fail, add the parameter, the guard and the route, see them pass, commit**

Run: `uv run pytest -q tests/web/test_prices_api.py tests/schedule tests/vendors/test_fmp.py`

```bash
git add src/fairband/vendors/fmp.py src/fairband/schedule/prices.py src/fairband/web/app.py tests
git commit -m "Hold the newest price of each company in memory and answer it to the page, with one FMP read when it is older than the interval"
```

---

### Task 4: A row at a live price

**Files:**
- Create: `src/fairband/web/day_change.py`
- Modify: `src/fairband/web/rows.py` (`ROW_KEYS` and `EXTRA_KEYS` gain `dayChange`;
  `_record_levels` and what it feeds gain `edges`; `placeholder_row`; a new `live_row`)
- Modify: `src/fairband/web/app.py` (`screen_rows`, `GET /api/screen`, `GET /api/statistics`,
  `GET /api/groups`)
- Test: `tests/web/test_rows.py`, `tests/web/test_day_change.py`, `tests/web/test_app.py`

**Interfaces:**
- Consumes: `Held`, `Quote`, `day_change` (Task 3); `designation_for`
  (`engine/designation.py`); `Policy.edges_for`; `observations`, `response_payload`
  (`store/vendor.py:130`), `page_fmp.quote_row` (`vendors/page_fmp.py:154`).
- Produces:
  - a row key `edges`: the four edges the row's word was read on, a list of four floats, or
    `None` where the row has no word. Not a sort key: it stays out of `ROW_KEYS`.
  - a row key `dayChange`: the day's change in percent, or `None`. A sort key.
  - `record_quotes(conn: sqlite3.Connection, symbols: Sequence[str]) -> dict[str, Quote]` in
    `day_change.py`: each company's newest stored quote, its price and its change
  - `live_row(row: dict[str, Any], quote: Quote, day: date) -> dict[str, Any]` in `rows.py`
  - `GET /api/screen`, `/api/statistics` and `/api/groups` take `live: bool = False`

**The rules:**
- `edges` is `policy.edges_for(<the class the levels were read on>)`, or the record's stored
  levels over its value where no class is known, for the record that fills the row: the
  snapshot, the review or the secondary valuation (`rows.py:298-317`, `record_standing`). The
  test of it is the word: `designation_for(price, fairValue, edges)[1] == designation`.
- A row's `dayChange` without a live price is `day_change` of its stored quote, only where that
  quote's price equals the row's price (the company page's own rule, `company.js:399`), else
  `None`. `record_quotes` reads, for each symbol, the greatest `response_id` of its `quote`
  observations of the field `price` with no period, then each distinct response's payload once.
  `app.py` keeps the result while the latest refresh's id is the same, so a Screen read costs no
  payload read between two refreshes.
- `live_row` returns the row with, at the quote: `price`; `priceDate` the day as ISO text;
  `dayChange`;
  `priceToValue` the price over `fairValue` and `designation` by `designation_for` on `edges`,
  where the row has `edges` and a `fairValue` above zero; `peReported` and `peForward` each moved
  by the new price over the old where it is a number. Every other key stays. A row with no price
  or a placeholder is returned as it is.
- With `live=1`, `screen_rows` applies `live_row` to each row whose symbol `live.held()` holds,
  before the sort and before the statistics. No read with `live=1` asks FMP.

- [ ] **Step 1: Write the failing tests of `edges`**

In `tests/web/test_rows.py`, beside
`test_a_mechanical_row_reads_its_levels_on_the_policy_in_force` and
`test_a_record_with_no_class_in_its_result_reads_the_tables_or_its_stored_levels`, with their
snapshots and fields:

```python
def test_a_row_carries_the_edges_its_word_was_read_on() -> None:
    row = screen_row(snapshot, None, TODAY, 0.6667, [], NO_AGENT_FIELDS, mark_min=3, policy=POLICY, moat=None)
    assert row["edges"] == list(POLICY.edges_for(moat_of(snapshot.result)))
    assert designation_for(row["price"], row["fairValue"], tuple(row["edges"]))[1] == row["designation"]


def test_a_row_a_review_fills_carries_the_review_s_edges() -> None:
    ...  # the review's class differs from the snapshot's: the edges are the review's class's


def test_a_record_with_no_class_carries_its_stored_levels_over_its_value() -> None:
    assert row["edges"] == [buy / value, low / value, high / value, trim / value]


def test_a_row_with_no_word_and_a_placeholder_carry_no_edges() -> None:
    assert refused_row["edges"] is None
    assert placeholder_row(company, [], None)["edges"] is None


def test_a_price_on_a_written_edge_reads_the_server_s_band() -> None:
    # 203.2 / 254 is one step of a double under 0.8: the word comes from the edges, not from
    # the dollar levels.
    row = ...  # a Wide row valued at 254.0, priced at 203.2
    assert row["edges"][0] == 0.8
    assert row["designation"] == designation_for(203.2, 254.0, tuple(row["edges"]))[1]
```

- [ ] **Step 2: See them fail, add `edges`, see them pass**

Run: `uv run pytest -q tests/web/test_rows.py`. The whole-row pins of `tests/web/test_app.py`
(the AAPL row at line 210) gain `edges` and, after Step 4, `dayChange`; `EXTRA_COLUMNS` (line
111) and the `columns` pin (line 347) gain `dayChange`.

- [ ] **Step 3: Write the failing tests of `live_row` and of the record's day change**

```python
ROW = {"ticker": "ACME", "price": 48.0, "priceDate": "2026-11-24", "dayChange": 0.5,
       "fairValue": 60.0, "priceToValue": 0.8, "designation": "below",
       "edges": [0.8, 0.9, 1.1, 1.35], "peReported": 24.0, "peForward": 12.0, "marketCap": 9e9}


def test_a_live_price_moves_five_figures_and_the_date() -> None:
    row = live_row(dict(ROW), Quote(45.0, -3.0), date(2026, 11, 25))
    assert row["price"] == 45.0 and row["priceDate"] == "2026-11-25"
    assert row["dayChange"] == pytest.approx(-6.25)
    assert row["priceToValue"] == pytest.approx(0.75) and row["designation"] == "well-below"
    assert row["peReported"] == pytest.approx(22.5) and row["peForward"] == pytest.approx(11.25)
    assert row["marketCap"] == 9e9


def test_a_refused_row_takes_the_price_and_keeps_its_nothing() -> None:
    row = live_row({**ROW, "fairValue": None, "priceToValue": None, "designation": None,
                    "edges": None, "peReported": None, "peForward": None}, Quote(45.0, -3.0), DAY)
    assert row["price"] == 45.0
    assert (row["priceToValue"], row["designation"], row["peReported"]) == (None, None, None)


def test_a_change_equal_to_the_price_gives_no_day_s_change() -> None:
    assert live_row(dict(ROW), Quote(45.0, 45.0), DAY)["dayChange"] is None


def test_a_row_with_no_price_stays_as_it_is() -> None:
    assert live_row({**ROW, "price": None}, Quote(45.0, -3.0), DAY)["price"] is None
```

In `tests/web/test_day_change.py`, on a store with two `quote` responses for one company (a
single `quote` and a later `batch-quote` with no symbol of its own), in the manner of the
store's vendor tests:

```python
def test_the_newest_stored_quote_gives_the_price_and_the_change(conn) -> None:
    assert record_quotes(conn, ["ACME", "NONE"]) == {"ACME": Quote(48.0, 0.24)}
```

- [ ] **Step 4: See them fail, write `live_row`, `day_change.py` and the row's `dayChange`, see them pass**

- [ ] **Step 5: Write the failing tests of the reads**

In `tests/web/test_app.py`, with a client whose app has `live=` a `LivePrices` that holds
`{"AAPL": Quote(<a price that crosses AAPL's band>, -2.0)}`:

```python
def test_the_screen_answers_records_without_the_parameter(client) -> None:
    assert _row(client.get("/api/screen").json(), "AAPL")["price"] == RECORD_PRICE


def test_live_1_answers_the_five_figures_at_the_live_price(client) -> None:
    row = _row(client.get("/api/screen?live=1").json(), "AAPL")
    assert row["price"] == LIVE_PRICE and row["priceDate"] == "2026-11-25"
    assert row["priceToValue"] == pytest.approx(LIVE_PRICE / row["fairValue"])


def test_the_server_sorts_by_the_day_s_change_with_the_empty_ones_last(client) -> None:
    rows = client.get("/api/screen?live=1&sort=dayChange&dir=asc").json()["rows"]
    days = [r["dayChange"] for r in rows]
    assert days == sorted(d for d in days if d is not None) + [None] * days.count(None)


def test_the_statistics_count_the_live_band(client) -> None:
    ...  # the group AAPL is in counts it below value with live=1 and not without
```

- [ ] **Step 6: See them fail, thread `live` through `screen_rows` and the three reads, see them pass, commit**

Run: `uv run pytest -q tests/web`

```bash
git add src/fairband/web tests/web
git commit -m "Give each Screen row its band edges and its day's change, and answer the five figures at the live price to a read that asks for them"
```

---

### Task 5: The scheduler, the day's price record and `--no-schedule`

**Files:**
- Modify: `src/fairband/store/refreshes.py` (two queries)
- Modify: `src/fairband/refresh/worker.py` (`start`, `_Run`, a new `automatic`)
- Create: `src/fairband/schedule/scheduler.py`
- Modify: `src/fairband/web/rows.py` (`progress_json`), `src/fairband/web/app.py` (`create_app`
  gains `scheduler`; the lifespan; `/api/refresh/current`)
- Modify: `src/fairband/__main__.py` (the flag; the wiring in `_serve`)
- Test: `tests/store/test_refreshes.py`, `tests/schedule/test_scheduler.py`,
  `tests/web/test_refresh_api.py`, `tests/test_package.py`

**Interfaces:**
- Consumes: `Calendar` (Task 2), `ScheduleFile` (Task 1), `LivePrices`, `Sessions` (Tasks 2, 3),
  `RefreshWorker`, `RefreshRunning`, `build_fmp` (`refresh/clients.py:38`).
- Produces:
  - `latest_of_kind(conn, kind: str) -> RefreshRow | None`, the newest run of a kind, whatever
    its status
  - `done_since(conn, kinds: Sequence[str], since: datetime) -> bool`, whether a run of one of
    the kinds that ended `done` started later than `since`
  - `RefreshWorker.start(self, kind, symbols=None, *, automatic: bool = False) -> int` and
    `RefreshWorker.automatic(self) -> bool`, true while the run that is alive was started so
  - `progress_json(progress, kind, symbols, automatic: bool = False)` gains the key `automatic`
  - `price_record_due(conn, calendar: Calendar, now: datetime) -> bool`
  - `class Scheduler` with
    `__init__(self, worker: RefreshWorker, conn_factory: Callable[[], sqlite3.Connection], calendar: Callable[[], Calendar], values: Callable[[], ScheduleFile], clock: Callable[[], datetime], has_key: bool)`,
    `tick(self) -> str | None` (the kind it started, or `None`), `start(self) -> None` (a daemon
    thread: a tick, then every 60 seconds), `stop(self) -> None`
  - `create_app(..., scheduler: Scheduler | None = None)`; the lifespan starts it after
    `mark_interrupted` and stops it as the app closes
  - `fairband serve --no-schedule`

**The rules (spec 4.1, 4.3):**
- `price_record_due`: with `close = calendar.last_close(now)`, true where
  `now >= close + 30 minutes`, `now < calendar.next_open(close)` (no session opened since that
  close), and `not done_since(conn, ("price", "full"), close + 20 minutes)`.
- A tick starts nothing where: the switch is off; there is no key; a run is alive
  (`worker.status()` is not `None`, or `worker.start` raises `RefreshRunning`); the record is not
  due; the newest `price` run ended `failed` or `interrupted` less than 60 minutes ago; the
  scheduler made three tries for this close; or the newest `price` run started after this close
  ended `cancelled`. A `ValueError` from `worker.start` counts as a try and is logged once.
- A tick never raises: what it meets is logged and the thread goes on.
- `_serve` builds, unless `--no-schedule`: a `Sessions` over the pass-through's client; a
  `LivePrices` over a second client made by `build_fmp` on the policy with
  `refresh.attempts` 1 and the same limiter, with `hold_s` the policy's `rate_limit_hold_s` and
  `symbols` the latest universe's admitted companies that hold a snapshot; and a `Scheduler`.
  With the flag it passes neither, so `/api/prices` answers no live prices and nothing ticks.

- [ ] **Step 1: Write the failing tests of the two queries**

In `tests/store/test_refreshes.py`, with `_start` and `finish_refresh`:

```python
def test_latest_of_kind_is_the_newest_whatever_its_status(conn) -> None:
    first = _start(conn, "price")
    finish_refresh(conn, first, "done", T1)
    full = _start(conn)
    finish_refresh(conn, full, "done", T1)
    second = _start(conn, "price")
    finish_refresh(conn, second, "failed", T1, "rate limited by FMP: stopped after 3 companies")
    assert latest_of_kind(conn, "price").id == second
    assert latest_of_kind(conn, "scoped") is None


def test_done_since_reads_the_start_and_the_status(conn) -> None:
    run = _start(conn, "price")  # started at T0
    assert not done_since(conn, ("price", "full"), T0 - timedelta(minutes=1))  # still running
    finish_refresh(conn, run, "done", T1)
    assert done_since(conn, ("price", "full"), T0 - timedelta(minutes=1))
    assert not done_since(conn, ("price", "full"), T0)
    assert not done_since(conn, ("full",), T0 - timedelta(minutes=1))
```

- [ ] **Step 2: See them fail, write the two queries, see them pass**

- [ ] **Step 3: Write the failing tests of the worker's flag and of the progress**

In `tests/web/test_refresh_api.py`, where the eight progress keys are pinned (line 198): the
answer gains `"automatic": False`, and a run started with `worker.start("price", automatic=True)`
answers `"automatic": True` while it is alive and nothing of it once it ended. This rewrites the
pin of the progress keys: name it in the commit.

- [ ] **Step 4: See them fail, add the keyword, `_Run.automatic`, `automatic()` and the JSON key, see them pass**

- [ ] **Step 5: Write the failing tests of the scheduler**

In `tests/schedule/test_scheduler.py`, on a migrated store (`tests/store`'s `conn` fixture and a
`conn_factory` over the same file), with a fake worker:

```python
class Worker:
    """A worker that records what it is asked to start; `alive` and `fail` shape its answers."""

    def __init__(self) -> None:
        self.started: list[tuple[str, bool]] = []
        self.alive = False
        self.fail: Exception | None = None

    def start(self, kind, symbols=None, *, automatic=False):
        if self.fail is not None:
            raise self.fail
        self.started.append((kind, automatic))
        return len(self.started)

    def status(self):
        return object() if self.alive else None


CLOSE = at("2026-11-25T21:00:00")


def test_the_record_is_due_thirty_minutes_after_the_close(conn) -> None:
    assert not price_record_due(conn, Calendar(), CLOSE + timedelta(minutes=29))
    assert price_record_due(conn, Calendar(), CLOSE + timedelta(minutes=30))


def test_the_record_is_given_up_once_the_next_session_opens(conn) -> None:
    assert price_record_due(conn, Calendar(), at("2026-11-26T14:29:00"))
    assert not price_record_due(conn, Calendar(), at("2026-11-26T14:30:00"))


def test_a_done_run_started_after_the_close_settles_it(conn) -> None:
    _run(conn, "price", started=CLOSE + timedelta(minutes=19), status="done")
    assert price_record_due(conn, Calendar(), CLOSE + timedelta(hours=2))
    _run(conn, "full", started=CLOSE + timedelta(minutes=21), status="done")
    assert not price_record_due(conn, Calendar(), CLOSE + timedelta(hours=2))


def test_a_tick_starts_the_record_as_the_scheduler_s_own(scheduler, worker, clock) -> None:
    clock.now = CLOSE + timedelta(minutes=30)
    assert scheduler.tick() == "price"
    assert worker.started == [("price", True)]


def test_nothing_starts_while_a_run_is_alive(scheduler, worker, clock) -> None:
    clock.now = CLOSE + timedelta(minutes=30)
    worker.alive = True
    assert scheduler.tick() is None
    worker.alive = False
    worker.fail = RefreshRunning(7)
    assert scheduler.tick() is None and worker.started == []


def test_the_switch_off_or_no_key_starts_nothing(...) -> None: ...


def test_a_failed_run_is_tried_again_an_hour_after_its_end_three_times_in_all(scheduler, worker, conn, clock) -> None:
    clock.now = CLOSE + timedelta(minutes=30)
    for tries in (1, 2, 3):
        assert scheduler.tick() == "price"
        _run(conn, "price", started=clock.now, status="failed", finished=clock.now + timedelta(seconds=5))
        clock.now += timedelta(minutes=59)
        assert scheduler.tick() is None
        clock.now += timedelta(minutes=2)
    assert scheduler.tick() is None  # three tries were made for this close
    assert len(worker.started) == 3


def test_a_cancelled_record_is_not_tried_again_for_that_close(...) -> None: ...


def test_a_refusal_before_any_record_counts_as_a_try(scheduler, worker, clock) -> None:
    clock.now = CLOSE + timedelta(minutes=30)
    worker.fail = ValueError("stored settings the policy refuses")
    assert scheduler.tick() is None
    assert scheduler.tick() is None  # and it does not raise


def test_a_tick_that_meets_an_error_does_not_raise(scheduler, clock) -> None: ...
```

- [ ] **Step 6: See them fail, write `scheduler.py`, see them pass**

Run: `uv run pytest -q tests/schedule/test_scheduler.py`

- [ ] **Step 7: Write the failing tests of the wiring**

```python
def test_serve_takes_no_schedule() -> None:  # tests/test_package.py
    assert parse_args(["serve"]).no_schedule is False
    assert parse_args(["serve", "--no-schedule"]).no_schedule is True
```

In `tests/web/test_refresh_api.py`, in the manner of `test_serve_builds_a_worker_with_the_keys`
(the patched `uvicorn.run` records the app): with a key and no flag the app holds a scheduler and
`/api/prices` can answer live prices; with `--no-schedule` it holds none and `/api/prices`
answers `"live": False`; with no key it holds none either. The live prices' client is built
on a policy whose `refresh.attempts` is 1 and on the server's own limiter, so a 429 on a price
read is no hold for a running refresh: assert both on the client the app was handed. And one
test of the lifespan: an app
made with a scheduler double sees `start()` after the stale `running` record was marked
`interrupted`, and `stop()` as the client closes.

- [ ] **Step 8: See them fail, add the flag and the wiring, see them pass, run the whole check, commit**

```bash
git add src tests
git commit -m "Start the day's price record from a scheduler inside the server, mark its run as automatic, and add serve --no-schedule; rewrite the pin of the progress keys in test_refresh_api.py"
```

---

### Task 6: The design system: two colours, the Day column, the number, the meter's head

**Files:**
- Modify: `docs/design-system/fairband-design-system_4.tar.gz` (members `tokens/tokens.json`,
  `tokens/tokens.css`, `docs/brand-book.md`, `docs/components/ScreenTable.md`,
  `docs/components/ValueCell.md`, `README.md`)
- Modify: `src/fairband/web/static/design-system/tokens/tokens.json`, `tokens.css` (built)
- Modify: `src/fairband/web/static/design-system/components/bundle.js`, `bundle.css`, `index.d.ts`
- Modify: `CLAUDE.md` (the motion sentence), `docs/backlog.md` (B-221, B-40's count)
- Test: `tests/web/test_design_tokens.py`, `tests/web/test_app.py`, `tests/web/test_end_signal.py`,
  `tests/web/test_band_meter.py`

**Interfaces:**
- Consumes: the row keys `dayChange`, `priceToValue`, `designation`, `priceMove`, `changed`.
- Produces, in the bundle:
  - the tokens `--move-up` and `--move-down`
  - a column `{ key: 'dayChange', head: 'Day', num: true }` after `price` in `COLUMNS`
  - the price cell's `td` and its arrow carry `fb-up` or `fb-down` where `r.priceMove` is 1 or -1
  - the `designation` column is `num: true`; its cell is `td.fb-num.figure` with
    `fixed(r.priceToValue, 2) + 'x'` and the band's word as its `title`, an em dash where the row
    has no word
  - `BandMeter` draws no chip in its head and takes no `designation`
  - the CSS classes `fb-up`, `fb-down`, `fb-day--up`, `fb-day--down`, `fb-day--flat`

**The archive's recipe** (`docs/superpowers/plans/2026-11-17-financials-tab-plan.md`, lines
566-602): unpack the archive into a folder outside the repository; edit; run the folder's
`python3 tokens/build_tokens.py`; pack it again under the same name with the members' order,
`--owner=0 --group=0` and no gzip time (`tar --sort=name` is not the order: list the members
before, `tar -tzf`, and pack in that order); copy its `tokens.json` and `tokens.css` over the
vendored two; check that `tar -tvzf` before and after differs in the changed members alone.

- [ ] **Step 1: Write the failing tests of the tokens**

In `tests/web/test_design_tokens.py`: a helper for the WCAG contrast of two hex colours (the
relative luminance, then `(L1 + 0.05) / (L2 + 0.05)`), reading each token's value per theme from
`tokens.json` and following an alias.

```python
@pytest.mark.parametrize("theme", ["dark", "light"])
@pytest.mark.parametrize("token", ["move-up", "move-down"])
@pytest.mark.parametrize("ground", ["surface", "surface-hover", "surface-selected"])
def test_a_price_s_move_reads_at_4_5_on_a_row_s_three_grounds(theme, token, ground) -> None:
    assert contrast(value(token, theme), value(ground, theme)) >= 4.5


def test_the_two_colours_and_their_usage() -> None:
    assert value("move-up", "dark") == "#1aa391" and value("move-up", "light") == "#007a65"
    assert value("move-down", "dark") == "#d3704e" and value("move-down", "light") == "#a34524"
    assert usage("move-up") == (
        "A price that is up on the day: the day's change, the arrow before a price that moved. "
        "Reads above 4.5:1 as text on `surface`, `surface-hover` and `surface-selected` in both "
        "themes. Says nothing about value."
    )


@pytest.mark.parametrize("theme", ["dark", "light"])
@pytest.mark.parametrize("fill", ["chart-pos-3", "chart-neg-3"])
def test_the_price_in_ink_reads_on_its_tint(theme, fill) -> None:
    tint = mix(value(fill, theme), value("surface", theme), 0.38)
    assert contrast(value("ink", theme), tint) >= 7.0
```

`move-down`'s usage is the same with "down" for "up". The two tokens stand after `stance-trim`
in `tokens.json`. Pin the changed sentences of the documents too, as the test pins the brand
book's chart sentence (line 155):

- `docs/brand-book.md`, in place of "Percentages carry one decimal at most.": "Percentages carry
  one decimal at most, but a price's change on the day, which carries two: `+0.82%`."
- `docs/brand-book.md`, in place of "Where the price sits is said in words — Buy, Hold, Trim —
  and by the zone it lands in, not by a glyph.": "Where the price sits is said by a number on the
  screen, price ÷ value, and by the zone it lands in on the meter; its word, Well below to Well
  above, is the filter's and the cell's hover. No glyph says it."
- `docs/brand-book.md`, at the end of the Colour paragraph: "A price's move has two text colours,
  `move-up` and `move-down`, teal and terracotta: on the day's change, on the arrow before a
  price that moved and, as a tint, on its cell. They say up or down today and nothing about
  value."
- `docs/components/ScreenTable.md`, in place of "Don't add a sparkline, a logo or a
  change-on-day column to the screen.": "Don't add a sparkline or a logo to the screen. The Day
  column is the one change on the day (the founder, 2026-11-27)."
- `docs/components/ScreenTable.md`, after "sorting happens in the engine, the only thing that
  knows how to order a column of values with different validity states.": "Between two reads the
  page orders the rows itself for the five columns that follow a live price, by the engine's
  rule."
- `docs/components/ValueCell.md`, after "Don't colour the figure itself by direction or size.":
  "The day's change is no value: it takes `move-up` or `move-down`."
- The archive's `README.md` gains one line on this patch, under its line on the patches of
  2026-11-16.

- [ ] **Step 2: See them fail, change the archive by the recipe, copy the two token files, see them pass**

Run: `uv run pytest -q tests/web/test_design_tokens.py tests/test_playbook.py`
Expected: PASS, with `test_the_vendored_tokens_are_the_archive_s` among them

- [ ] **Step 3: Write the failing tests of the bundle**

In `tests/web/test_end_signal.py`, with its `_cells` (it draws `Fairband.ScreenTable` and reads
each cell's classes and text) and `row`:

```python
def test_a_price_that_rose_takes_the_up_class_on_its_cell_and_its_arrow() -> None:
    cells = _cells([row("MGCO", changed={"price": True}, priceMove=1)], ["ticker", "price"])
    assert "fb-changed" in cells["price"]["class"] and "fb-up" in cells["price"]["class"]
    assert cells["price"]["arrow"] == {"text": "▲", "class": "fb-screen__move fb-up"}


def test_a_price_that_fell_takes_the_down_class() -> None: ...  # ▼, fb-down


def test_a_price_that_did_not_move_takes_neither() -> None: ...


@pytest.mark.parametrize(("value", "text", "cls"), [
    (0.82, "+0.82%", "fb-day--up"), (-1.25, "\u22121.25%", "fb-day--down"),
    (0.004, "0.00%", "fb-day--flat"), (-0.004, "0.00%", "fb-day--flat"), (None, "\u2014", None),
])
def test_the_day_column_writes_two_decimals_with_the_sign(value, text, cls) -> None:
    cell = _cells([row("MGCO", dayChange=value)], ["ticker", "price", "dayChange"])["dayChange"]
    assert cell["text"] == text and (cls is None or cls in cell["class"])


@pytest.mark.parametrize(("ratio", "text"), [(0.8499, "0.85x"), (0.8996, "0.90x"), (5.3912, "5.39x")])
def test_price_vs_value_is_a_number_with_two_decimals(ratio, text) -> None:
    cell = _cells([row("MGCO", priceToValue=ratio, designation="below")], ["ticker", "price", "designation"])["designation"]
    assert cell["text"] == text and cell["title"] == "Below" and "fb-num" in cell["class"]


def test_a_row_with_no_word_shows_an_em_dash_there() -> None: ...
```

In `tests/web/test_app.py`: `COLUMN_KEYS` holds `dayChange` right after `price`;
`DEFAULT_COLUMNS` is `['ticker','name','phase','band','mechanical','reviewed','price','dayChange','designation']`;
the `designation` head is right-aligned (`num: true`); `bundle.css` holds the two tint keyframes
with `color-mix(in srgb, var(--chart-pos-3) 38%, transparent)` and the same of `--chart-neg-3`,
`td.fb-changed.fb-up` and `td.fb-changed.fb-down` each `1.2s ease-out`, `.fb-screen__move.fb-up`
and `.fb-day--up` in `var(--move-up)`, the down pair in `var(--move-down)`, `.fb-day--flat` in
`var(--ink-muted)`; and no `.fb-designation` rule is left. In `tests/web/test_band_meter.py`: the
head draws the price and the gap and no chip, whatever `designation` it is handed.

These rewrite `test_bundle_designation_column_head_and_chip` (line 3831) and
`test_bundle_css_colours_the_five_designations` (lines 4060-4091), and raise the count of
`test_bundle_patches_marked`: name the three in the commit.

- [ ] **Step 4: See them fail, patch `bundle.js`, `bundle.css` and `index.d.ts`, see them pass**

`index.d.ts`: `ScreenRow` gains `dayChange?: number | null` and `edges?: number[] | null`;
`BandMeterProps` loses `designation`; the note on `sort` gains the page's order for the five
columns. `CLAUDE.md`'s motion sentence ends "…and the highlight of a changed figure, which on a
price takes the colour of its move (the founder, 2026-11-27)." `docs/backlog.md`: B-221 gains
this sixth patch (the two tokens and the five sentences), and B-40's count of patches moves.

- [ ] **Step 5: Run the whole check and commit**

```bash
git add docs/design-system CLAUDE.md docs/backlog.md src/fairband/web/static/design-system tests/web
git commit -m "Add the Day column, a price's move in teal or terracotta and price ÷ value as a number to the design system, and take the chip out of the meter's head; rewrite test_bundle_designation_column_head_and_chip and test_bundle_css_colours_the_five_designations"
```

---

### Task 7: The page follows the prices

**Files:**
- Create: `src/fairband/web/static/prices.js`
- Modify: `src/fairband/web/static/app.js` (`screenPath`, `loadColumns`, the new functions),
  `src/fairband/web/static/index.html` (the script tag after `controls.js`)
- Test: `tests/web/test_prices_page.py`, `tests/web/page.mjs` (the new helpers by name),
  `tests/web/test_header.py` (one trace with `prices.js` as an extra script)

**Interfaces:**
- Consumes: `/api/prices` (Task 3); the row keys `edges` and `dayChange` (Task 4); `fb-up`,
  `fb-down` through `priceMove` (Task 6); `unmarkLater`, `before`, `render`, `state.sort`
  (`app.js`).
- Produces, on `FairbandPage`:
  - `band(ratio, edges)`: the band's word, the engine's comparison
  - `priced(row, quote, day)`: the row at a quote `[price, change]`
  - `liveOrder(rows, sort)`: the rows in the server's order for a column that follows the price,
    else as they came
  - `applyPrices(body)`: lays an answer of `/api/prices` on every row the page holds
  - `prices`: `{ live(), at(), clock(date), ask() }`, and `onPrices`, a hook `controls.js` sets

**The rules (spec 4.2, 4.6 points 3, 8, 10, 14):**
- `priced` is `live_row` of Task 4, figure for figure: the price, `priceDate`, `dayChange`,
  `priceToValue`, `designation`, `peReported`, `peForward`. A row with no price, and a quote with
  a price of zero or less, give the row back as it is.
- `applyPrices` does, in one draw: `priced` on `state.rows`, on `state.list.rows` where the list
  holds rows of its own, and on `before.screen` and `before.list` where a baseline is held (so a
  run's end marks what the run changed); `changed: { price: true }` and `priceMove` on a row
  whose price moved, and nothing else marked; `liveOrder` where the sort's column is one of
  `price`, `dayChange`, `designation`, `peReported`, `peForward`; `render()`; `unmarkLater()`.
  It calls neither `load` nor `marks` nor `onChanged`, so no count moves.
- `liveOrder`: a row with no figure for the column comes last in either direction; equal figures
  stand in ticker order in either direction; the figure for `designation` is `priceToValue`.
- `screenPath` ends `&live=1`.
- `loadColumns`: a saved list that lacks `dayChange` gains it once, right after `price`; the page
  then stores `fairband.columns.day` as `'1'` and never adds it again.
- `prices.js` asks `GET /api/prices` with the header `X-Fairband-Request: 1` as the page loads
  where it is shown, then again `interval` seconds after each answer landed, never while the page
  is hidden, and at once when it shows again. An answer with `live` true and no price changes
  nothing. A failed ask is tried again after the last interval known, 10 seconds at first.
  `live()` and `at()` give the last answer's; `clock(date)` gives `HH:MM` of a `Date` in local
  time. After each answer it calls `applyPrices` and `onPrices`.

- [ ] **Step 1: Write the failing tests of the helpers**

In `tests/web/test_prices_page.py`, through `node` of `tests/support/page.py`:

```python
EDGES = [0.8, 0.9, 1.1, 1.35]
ROW = {"ticker": "ACME", "price": 48.0, "priceDate": "2026-11-24", "dayChange": 0.5,
       "fairValue": 60.0, "priceToValue": 0.8, "designation": "below", "edges": EDGES,
       "peReported": 24.0, "peForward": 12.0, "marketCap": 9e9}


@pytest.mark.parametrize(("ratio", "word"), [
    (0.7999999999999999, "well-below"), (0.8, "below"), (0.9, "near"), (1.1, "near"),
    (1.1000000000000003, "above"), (1.35, "well-above"),
])
def test_the_band_is_the_engine_s_comparison(ratio: float, word: str) -> None:
    assert node("band", [ratio, EDGES]) == word
    assert designation_for(ratio, 1.0, tuple(EDGES))[1] == word


def test_a_row_at_a_quote_is_the_server_s_live_row() -> None:
    assert node("priced", [ROW, [45.0, -3.0], "2026-11-25"]) == pytest.approx(
        live_row(dict(ROW), Quote(45.0, -3.0), date(2026, 11, 25))
    )


@pytest.mark.parametrize("quote", [[0, 0], [-1.0, 0.5]])
def test_a_price_of_zero_or_less_changes_nothing(quote) -> None:
    assert node("priced", [ROW, quote, "2026-11-25"]) == ROW


def test_a_change_equal_to_the_price_gives_no_day_s_change() -> None:
    assert node("priced", [ROW, [45.0, 45.0], "2026-11-25"])["dayChange"] is None


def test_the_page_s_order_is_the_server_s() -> None:
    rows = [{"ticker": t, "dayChange": d} for t, d in [("B", 1.0), ("A", 1.0), ("C", None), ("D", -2.0)]]
    for descending in (False, True):
        direction = "desc" if descending else "asc"
        page = node("liveOrder", [rows, {"column": "dayChange", "direction": direction}])
        server = sort_rows(sorted(rows, key=lambda r: r["ticker"]), "dayChange", descending, ())
        assert [r["ticker"] for r in page] == [r["ticker"] for r in server]


def test_another_column_keeps_the_order_as_it_came() -> None:
    assert node("liveOrder", [ROWS, {"column": "ticker", "direction": "asc"}]) == ROWS
```

And as text, in the manner of `tests/web/test_app.py`: `screenPath` ends `'&live=1'`;
`applyPrices` holds no call of `load(`, `marks(` or `onChanged(`; `index.html` loads `prices.js`
right after `controls.js`.

- [ ] **Step 2: See them fail, write the functions in `app.js`, see them pass**

- [ ] **Step 3: Write the failing tests of the cycle and of the saved columns**

One trace in `tests/web/test_header.py`, with `prices.js` handed to the harness as an extra
script, as the messages' tests hand theirs, so the other traces' counts of reads and waits stay
as they are (`extra=` below stands for that):

```python
def test_the_page_asks_for_prices_every_interval_and_never_while_hidden() -> None:
    steps = [
        LANDED, _screen(ROWS),
        {"do": "answer", "url": "/api/prices", "status": 200,
         "body": {"live": True, "at": "2026-11-25T15:00:00+00:00", "day": "2026-11-25",
                  "interval": 10, "prices": {"BBB": [9.5, -0.5]}}},
        TICK,
        {"do": "visibility", "hidden": True}, TICK,
        {"do": "visibility", "hidden": False},
    ]
    trace = _trace(steps, extra=["prices.js"])
    landed = trace[2]
    assert landed["marked"] == [["BBB", -1]]
    assert 10000 in landed["waits"]
    assert "/api/prices" in trace[3]["reads"]       # the tick asked again
    assert "/api/prices" not in trace[5]["reads"]   # hidden: the tick asked nothing
    assert "/api/prices" in trace[6]["reads"]       # shown again: asked at once
    assert landed["changes"] is None                # no count moved


def test_live_with_no_price_yet_blanks_nothing() -> None:
    ...  # "live": True, "prices": {}: the rows are the read's, nothing is marked
```

And the columns, in node, with a storage the harness is handed: a saved
`['ticker','name','price','designation']` loads as `['ticker','name','price','dayChange','designation']`
and sets `fairband.columns.day`; the same saved list with the marker set loads as it is; no saved
list loads the bundle's defaults.

- [ ] **Step 4: See them fail, write `prices.js`, `applyPrices`, the columns' marker and the script tag, see them pass**

Run: `uv run pytest -q tests/web/test_prices_page.py tests/web/test_header.py`

- [ ] **Step 5: Run the whole check and commit**

```bash
git add src/fairband/web/static tests/web
git commit -m "Ask the server for prices on a cycle of the page's own and lay each answer on the rows, with the price's move marked and the table in order"
```

---

### Task 8: The header, the status line, the drawer and the company page

**Files:**
- Modify: `src/fairband/web/static/controls.js` (`actions`, the status line, the fade)
- Modify: `src/fairband/web/static/app.js` (`meter`, `facts`, `gapText`, `ratioFigure`)
- Modify: `src/fairband/web/static/company.js` (`head`, `change`), `company_research.js`
  (`meter`), `company_research_records.js` (`content`), `index.html`
  (`.app-company__change`)
- Test: `tests/web/test_header.py`, `tests/web/header.mjs` (the trace gains `actions` and
  `statusTitle`), `tests/web/test_app.py`, `tests/web/test_company_load.py`,
  `tests/web/test_company_research_cards.py`, `tests/web/test_company_research_records.py`

**Interfaces:**
- Consumes: `P.prices.live()`, `P.prices.at()`, `P.prices.clock()`, `P.onPrices` (Task 7); the
  progress key `automatic` (Task 5); `P.rows()`; `BandMeter` without `designation` (Task 6).
- Produces: `P.shown(symbol)`, the row the page holds for a company, or `null`.

**The rules (spec 4.2 "One company in full", 4.6 points 1, 2, 6, 7, 12, 13):**
- `actions(alive)`: with no run alive, Refresh prices is drawn only where `P.prices` is missing
  or `P.prices.live()` is false; Refresh all always.
- The status line: where it draws the last run's line and `P.prices.live()` is true with a time,
  it begins with a `span` whose text is `prices ` and `P.prices.clock(...)` and whose `title` is
  "Quotes run up to 15 minutes behind the market.", then ` · `. Under a run's bar and on the
  company page it draws none. `controls.js` sets `P.onPrices` to its own redraw.
- The fade: `faded = alive && whole(state.running) && !state.running.automatic`.
- The Statistics view's read of `/api/statistics` ends `&live=1`, so its medians and shares are
  the Screen's.
- `gapText(ratio, of)` is `ratio.toFixed(2) + ' × ' + of`, or `''` with no ratio.
  `ratioFigure` and the `edges` argument leave the page. The command line's copy
  (`__main__.py`) and the detail's `designationEdges` stay.
- `meter(body, hero)`: in each of its five branches the price is the shown row's where the page
  holds one (`P.shown(body.symbol)`), else the detail's; the gap is that price over the branch's
  own value (the review's, the secondary valuation's or the mechanical one), where the price and
  the value are above zero; no branch hands `designation`.
- `facts()`: P/E and Forward P/E are the shown row's `peReported` and `peForward` where the page
  holds the row, else the detail's.
- The company page's `head`: the price is the shown row's where the page holds one. Where
  `P.prices.live()` is true and the row's `dayChange` is a number, the line under the price is
  the time of `P.prices.at()` with the same hover in place of `close <date>`, and the day's
  change is drawn from the row: the signed amount, the price less the previous close that the
  change in percent implies, and `(` the signed percent with two decimals `)`. The change takes
  `fb-day--up`, `fb-day--down` or `fb-day--flat`. With no live prices both are as today.
- The Research tab: `company_research.js`'s meter hands no `designation`; a record table's band
  word is plain text, with no chip.

- [ ] **Step 1: Write the failing tests**

`tests/web/test_header.py`, with `prices.js` as an extra script and an answer of `/api/prices`:

```python
def test_refresh_prices_leaves_the_header_while_live_prices_run() -> None:
    trace = _trace([LANDED, _screen(ROWS), _prices(live=True)], extra=["prices.js"])
    assert trace[-1]["actions"] == ["Refresh all"]


def test_refresh_prices_stands_where_no_live_prices_run() -> None:
    trace = _trace([LANDED, _screen(ROWS), _prices(live=False)], extra=["prices.js"])
    assert trace[-1]["actions"] == ["Refresh prices", "Refresh all"]


def test_the_status_line_names_the_prices_time_with_its_hover() -> None:
    trace = _trace([LANDED, _idle(None, RUN_66), _screen(ROWS), _prices(live=True)], extra=["prices.js"])
    assert re.match(r"prices \d\d:\d\d · price done ", trace[-1]["status"])
    assert trace[-1]["statusTitle"] == "Quotes run up to 15 minutes behind the market."


def test_a_run_the_scheduler_started_fades_nothing() -> None:
    trace = _trace([LANDED, _idle(_run(67, "price", automatic=True), RUN_66)])
    assert trace[-1]["recomputing"] is False


def test_an_agent_s_whole_run_still_fades_the_tables() -> None:
    trace = _trace([LANDED, _idle(_run(67, "price"), RUN_66)])
    assert trace[-1]["recomputing"] is True
```

The harness's trace gains `actions` (the header's buttons' names) and `statusTitle` where it
lacks them. `prices.clock` is tested in node on a `Date` made of local parts:
`clock(new Date(2026, 10, 25, 14, 32))` is `'14:32'` and `clock(new Date(2026, 10, 25, 9, 5))`
is `'09:05'`.

`tests/web/test_app.py`:

```python
@pytest.mark.parametrize(("ratio", "text"), [
    (0.9465, "0.95 × the reviewed value"), (0.8499, "0.85 × the reviewed value"), (None, ""),
])
def test_the_gap_is_two_decimals_always(ratio, text) -> None:
    assert node("gapText", [ratio, "the reviewed value"]) == text
```

and, as text: `ratioFigure` is gone from `app.js`; no branch of `meter` holds `designation:`;
each holds the shown row's price. These rewrite
`test_app_js_meter_states_the_ratio_and_has_no_scale`,
`test_app_js_keeps_the_ratio_figure_inside_the_band` (it goes: the rule left the page) and the
three tests that pin each branch's props in order (lines 2190-2312): name them in the commit.

`tests/web/test_company_load.py`, through `company_load.mjs`: with a row for the company at a
live price of 45.0 and a `dayChange` of -6.25, and live prices read at 14:32 local, the head's
price reads `$45.00`, the line under it reads `14:32` with the hover and no `close`, and the
change reads `−$3.00 (−6.25%)` with `fb-day--down`; with no live prices the head is as today
(`close 24 Nov 2026`).

`tests/web/test_company_research_cards.py` and `test_company_research_records.py`: the card's
meter is handed no `designation`; the record table's cell of kind `designation` draws the plain
word.

- [ ] **Step 2: See them fail, change the scripts, see them pass**

Run: `uv run pytest -q tests/web`

- [ ] **Step 3: Run the whole check and commit**

```bash
git add src/fairband/web/static tests/web
git commit -m "Show the prices' time in the status line, drop Refresh prices while prices are live, keep the tables' ink under the scheduler's run, and give the drawer and the company page the row's live figures with the number in two decimals; rewrite the meter's prop pins and remove test_app_js_keeps_the_ratio_figure_inside_the_band"
```

---

### Task 9: The Settings block

**Files:**
- Create: `src/fairband/web/static/automatic.js`
- Modify: `src/fairband/web/static/settings.js` (the view's fragment and `onShow.settings`),
  `src/fairband/web/static/index.html` (the script tag after `agents.js`)
- Test: `tests/web/test_automatic_page.py`

**Interfaces:**
- Consumes: `GET` and `PUT /api/schedule` (Task 1); `P.api.put`; the markup of `settings.js`'s
  `row()` (`app-set__row`, `app-set__text`, `app-set__label`, `app-set__what`, `app-set__edit`,
  `app-set__meta`, `app-set__reset`, `app-set__range`, `app-set__error`) and its native checkbox
  (`label.control.app-set__check`).
- Produces: `FairbandPage.automatic = { load(redraw), section(redraw) }`, drawn after the
  valuation's groups and before `P.agents.section`.

**The rules (spec 4.5):**
- The block is `section.app-set.app-automatic` under the head `Automatic updates`
  (`h2#set-group-automatic.title.app-set__head`). Its first row is a checkbox, its second a
  number field with the unit `seconds`. Each row shows the field's help, `default on` or
  `default 10`, the range `5 to 300` for the number, and a Reset button where its value is not
  the default.
- A change is saved as it is made (a tick of the box; the number field's change), by
  `PUT /api/schedule` with that one name. A refusal's sentence stands under the field and the
  field keeps what the server holds.
- A `fileError` is drawn once, above the rows, as `p.caption.app-status--caution`.
- No motion and no new control: the box is the page's own checkbox.

- [ ] **Step 1: Write the failing tests**

In `tests/web/test_automatic_page.py`, in node through `page.mjs` with `automatic.js` as an extra
script and a tree drawn from `section`:

```python
FORM = {"fileError": None, "fields": [
    {"name": "automatic", "label": "Automatic updates", "help": "…", "value": True,
     "default": True, "range": None},
    {"name": "price_seconds", "label": "Seconds between price updates", "help": "…", "value": 30,
     "default": 10, "range": "5 to 300"},
]}


def test_the_block_draws_a_switch_and_a_number_with_their_defaults() -> None:
    tree = _section(FORM)
    assert _text(tree, "h2") == "Automatic updates"
    assert _rows(tree) == [
        {"label": "Automatic updates", "control": "checkbox", "checked": True,
         "meta": "default on", "reset": False},
        {"label": "Seconds between price updates", "control": "text", "value": "30",
         "meta": "default 10", "range": "5 to 300", "reset": True},
    ]


def test_a_broken_file_is_said_once_above_the_rows() -> None:
    tree = _section({**FORM, "fileError": "schedule.json could not be read: the defaults apply."})
    assert _text(tree, "p.app-status--caution") == "schedule.json could not be read: the defaults apply."
```

And as text: a change puts `{ changes: { <name>: <value> } }` to `/api/schedule`; Reset puts the
field's default; the script holds no `transition` and no `animation`; `settings.js` draws
`P.automatic.section(render)` before `P.agents.section(render)` and loads it in
`onShow.settings`.

- [ ] **Step 2: See them fail, write `automatic.js`, wire it, see them pass**

- [ ] **Step 3: Run the whole check and commit**

```bash
git add src/fairband/web/static tests/web/test_automatic_page.py
git commit -m "Add the Automatic updates block to the Settings page, with the switch and the seconds between price updates"
```

---

### Task 10: The documents, the look and the acceptance

**Files:**
- Modify: `docs/method.md` (section 10), `src/fairband/web/static/methodology.html` (`#value`),
  `tests/test_method_doc.py`, `tests/web/test_methodology.py`
- Modify: `README.md`, `docs/backlog.md`
- Modify: `docs/superpowers/specs/2026-11-27-automatic-refresh-design.md` (its decision log: the
  readout)

- [ ] **Step 1: Write the failing tests of the two documents, then the words**

`docs/method.md`, section 10, a paragraph after the Price refresh's bullet, pinned by
`tests/test_method_doc.py` as its neighbours are:

> **Between two price refreshes** the page shows five figures at the newest quote the server
> holds, computed and not stored: the price, the day's change, price ÷ value with its band word,
> and P/E and forward P/E. The band word is 4.10's comparison on the row's own edges. Every other
> figure is the record's: the engine's figures, the market cap, the price columns and the
> exchange rate move at the next refresh that moves them. The agents' tools and every cite read
> records (spec 2026-11-27 automatic refresh, 4.2).

`methodology.html`, in `#value` after its sentence on the band, each sentence within the page's
25 words (`tests/web/test_methodology.py`):

> In trading hours the page shows prices that run up to 15 minutes behind the market. Price ÷
> value, its band and the two P/E figures follow them. Every other figure waits for the next
> refresh.

The method version stays `fairband-mechanical/1.10`: assert it in the test.

- [ ] **Step 2: The README and the backlog**

`README.md`: where it names the two refresh buttons, say that prices update by themselves while
the page is shown in trading hours, every 10 seconds, a setting on the Settings page; that one
price refresh is stored after each close; and that `fairband serve --no-schedule` turns both off.
The Quickstart's step 4 stays: the first pull is part 2's. `docs/backlog.md`: B-332's row says
that part 1 is built, with its commit, and names what the build left open.

- [ ] **Step 3: The look in a browser**

On a scratch store of the whole universe (the recipe of
`docs/superpowers/specs/2026-11-23-refresh-experience-mockup/README.md`), with the branch's
server on a spare port and `--no-schedule`, and Playwright answering `/api/prices` itself with
invented prices: in both themes, under `reducedMotion: 'reduce'`, with the scrollbars shown, at
1,600 and 1,366 px wide. Check and save a screenshot of each, outside the repository:

- a price update tints the price cell in the move's colour with its arrow, and 1.6 seconds on no
  tint and no arrow is left; no other cell tints; the status line counts nothing;
- the Day column stands after Price in a browser with a saved list of columns, once;
- Price vs value reads `0.85x`, right-aligned, with the word on hover; the Filters menu's
  PRICE VS VALUE still narrows by the word;
- a table sorted by Day keeps its order true after an update;
- the header has no Refresh prices while prices are live, and has it with `live` false;
- the status line begins `prices HH:MM · `;
- the drawer's and the Overview's meter head show the price and "0.95 × the reviewed value" with
  no chip, and the company page's head shows the time and the coloured change;
- the Settings block saves a tick and a number, and shows a refusal for 4 seconds;
- no row's height and no column's place changes as an arrow comes and goes.

- [ ] **Step 4: The acceptance with the founder (spec 7, point 1)**

This needs his word and a regular session. On a copy of his store first, then live:

1. Restart the live server on the merged code. The scheduler and the price reads start with it.
2. With the Screen shown: a price follows FMP's within three intervals with no press; the Day
   figure and price ÷ value move with it; a row that crosses a level joins or leaves its band's
   filter; the Price and the Day figure of the quoted rows stand on the live box in the session,
   and the boxes leave once the day's record is stored (spec 4.6 point 11; the founder,
   2026-11-28).
3. Count the snapshots at the start and at the end of the session: the count does not grow. After
   the close the count grows by one a company, with no press.
4. Hide the page for a minute: the server's log shows no quote call in that minute.
5. Hide the page from the middle of the session until after the day's record, then show it: the
   Screen and the company page's head show the close ("close <date>"), and the header has Refresh
   prices again (the final review's finding I1).
6. Look at the size of the server's log over the session: a price read that answers writes no
   line, so it grows by the runs' and the requests' lines alone (the finding I2).
7. Measure what the research could not: how far FMP's quote runs behind the market's clock, how
   often a quote changes between two reads at 10 and at 5 seconds, and the page's pause at an
   update in his own browser with all rows drawn.
8. Write the figures into the spec's decision log as the readout, and into the memory note.

- [ ] **Step 5: Commit the documents**

```bash
git add docs README.md src/fairband/web/static/methodology.html tests/test_method_doc.py tests/web/test_methodology.py
git commit -m "State in the method and on the Methodology page which figures follow a live price, and record part 1 of the automatic refresh"
```

---

## What this plan leaves to part 2 and part 3

- The results check, the full refresh on a schedule, the first pull and its sentence, the block's
  two other settings and schema 013 (part 2).
- `fairband setup`, the start at login and the Quickstart (part 3).
