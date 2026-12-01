# Automatic Refresh, Part 2: Data Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fairband's data stays current with no press: each hour the server finds the companies
that filed new results and refreshes them, and every seven days, a setting, it runs a full
refresh by itself, which on an empty store is the first pull.

**Architecture:** The scheduler of part 1 asks two more questions at each tick, in this order: is
the full refresh due, is the day's price record due, is the results check due. The full
refresh's rule is a pure function of the stored runs, two new values of `schedule.json` and the
computer's local clock. The results check is a new class, `ResultsCheck`: it reads FMP's
`sec-filings-financials`, keeps its candidates in two new tables (schema 013), probes each
candidate's newest income statement rows against the answers the store holds, and starts one
`scoped` refresh of the confirmed companies on the server's worker as the scheduler's own run.
It stores no vendor answer of its own. The page gains two rows in the Settings block and one
sentence on the Screen for the first pull.

**Tech Stack:** Python 3.13, FastAPI, SQLite, `zoneinfo`; plain ES5 scripts with the vendored
React, no build step; pytest tests on an injected clock and vendor doubles, the page's scripts
run in node through `tests/web/page.mjs`, `tests/web/automatic.mjs` and `tests/web/header.mjs`.

**Spec:** `docs/superpowers/specs/2026-11-27-automatic-refresh-design.md`. Read it first; section
numbers below are its. This plan builds its part 2 (section 5): 4.1 for the two new questions,
4.4, 4.5 with its two other settings, and 4.6 point 15. Part 1 is merged (the plan
`2026-11-27-automatic-refresh-prices.md`); its code is the base of every task here.

## Rulings and departures, for the founder

Each is Claude's call where the spec is silent or says two things, made while writing this plan
on 2026-12-01. Each can be overturned before the build.

1. **An interrupted full refresh is due again at once.** 4.1 says a run that ended `interrupted`
   waits 60 minutes; 4.5 says an interrupted first pull "is due again at the next start". The
   server marks a run `interrupted` only as it starts again, so 4.1's hour would begin at that
   start and 4.5 could never hold. 4.5 wins for the full refresh. The price record keeps part
   1's rule.
2. **The 72 hours of 4.4 count from the SEC's acceptance, and every candidate is probed once.**
   A candidate that is not confirmed leaves once it was probed and 72 hours passed since the SEC
   accepted its filing. So a filing found days late is probed once and not 72 times.
3. **A check probes 150 companies at most.** The others wait for the next check, the longest
   waiting first. One check then holds the scheduler's thread for a few minutes at most.
4. **The no-key sentence of 4.6 point 15 moves to part 3.** It names `fairband setup`, which
   part 3 builds. Part 2 builds the other two sentences.
5. **The status line names an automatic scoped run as it names any scoped run.** After a results
   check refreshed three companies the line reads as after an agent's scoped refresh today. The
   record holds no mark of who started a run (4.6 point 1), and the line is how the reader sees
   that new results came.
6. **The names**, left to the builder by section 8: the values `full_days` and `full_time`, the
   tables `results_checks` and `results_candidates`, the client method
   `filings_with_financials`.

One fact for the merge: the live store's last full refresh ended on 2026-11-18. So the live
server starts a full refresh at its first tick on this code, about 45,000 calls and 30 minutes.

## Global Constraints

- Work only in the worktree `.claude/worktrees/automatic-refresh-data`, on the branch
  `worktree-automatic-refresh-data`. Never edit the main checkout: the live server serves its
  page files.
- Never start a server on the live data folder (`~/.local/share/fairband`) and never send a write
  to the live server. A scratch server takes a scratch data folder, a spare port and
  `--no-schedule`: without the flag an empty store with a key starts 45,000 calls. The one
  exception is the acceptance of Task 8, on the founder's word.
- No test calls a vendor or reads the real clock or the computer's time zone. Test fixtures are
  synthetic; no vendor answer is committed. The key is never printed, logged or stored.
- No change to `fairband.engine.METHOD_VERSION`, to the policy file or its version, to an MCP
  tool or to an agent's write. The schema goes to 013 and no further. The four kinds of run,
  their stages and their records stay as they are; the `refreshes` table gains no column.
- The results check stores no vendor answer: not the filings list, not a probe. A probe's two
  rows written as facts would become the newest facts the engine reads.
- Scripts stay in the files' own manner: `var`, `function`, no arrow functions, a block comment
  on each function that says what it does and why.
- Every test is written first and seen to fail. A test that is removed or rewritten is named in
  the message of the commit that does it.
- Exact names, words and values:
  - the values `full_days` (default `7`, a whole number from 1 to 30) and `full_time` (default
    `"02:00"`, a time as `HH:MM` from `00:00` to `23:59`), after `automatic` and
    `price_seconds` in `NAMES`; their labels "Days between full refreshes" and "Time of day of
    the full refresh";
  - a full refresh is due when no `full` run that ended `done` is on record, or when the
    computer's local date is at least the date of the last one's end plus `full_days` and its
    local time is at or past `full_time`; a `full` run that ended `failed` holds it back 60
    minutes after its end; three tries by the scheduler, then it waits for the next
    `full_time`; a `full` run that ended `cancelled` holds it back until the next `full_time`
    after its end; `interrupted` holds nothing back;
  - a tick starts one run at most, in the order full refresh, day's price record, results check;
  - FMP's route `sec-filings-financials` with `from`, `to`, `page` (from 0) and `limit=1000`;
    its rows carry `symbol`, `formType`, `acceptedDate` (`YYYY-MM-DD HH:MM:SS`, New York's
    clock), `filingDate`, `cik`, `hasFinancials`, `link`, `finalLink`, the newest first;
  - the results check is due when 60 minutes passed since the last one ended, or none is on
    record; it asks from New York's day of the last check's end, at most 7 days back, to New
    York's today; it reads pages until one holds fewer than 1,000 rows, 40 pages at most;
  - the probe: `statement(symbol, "income", "quarter", 2)` and
    `statement(symbol, "income", "annual", 2)`;
  - the migration `013_results_check.sql`; the outcomes `waiting`, `confirmed`, `refreshed`,
    `dropped`;
  - the first pull's sentence: "Fairband is downloading the data of every company. The first
    download takes about 20 to 30 minutes on FMP's Ultimate plan and about 70 on Premium. The
    Screen fills when it ends."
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

1. **A filings row the check cannot use.** FMP writes `BRK-B` for `BRK.B`; a row can lack its
   symbol or its `acceptedDate`, or carry one that is no time; the answer can be an object and
   no list. The row for `BRK-B` must land on `BRK.B`, and each other case is passed over with no
   crash (Tasks 3 and 4).
2. **A probe that changes the store.** After a check the count of stored vendor answers and of
   facts is what it was before (Task 4).
3. **A fault in the middle of a check.** A 429, a timeout or a refused start: the candidates
   found so far stay, the check is recorded with the class of the fault, the next is due 60
   minutes later, and the tick does not raise (Tasks 4 and 6).
4. **The night the clock changes.** With `full_time` at 02:30 and the clock jumping from 01:59
   to 03:00, the refresh starts at 03:00, once. A refresh that ended at 02:25 is due again seven
   dates later at 02:00, not eight (Task 5).
5. **A company under research.** A confirmed company with a claimed work item is left out of the
   scoped refresh and stays confirmed; once its item is done, declined or dropped, the next
   check refreshes it (Task 4).

---

### Task 1: The two values of the full refresh

**Files:**
- Modify: `src/fairband/schedule/values.py`, `src/fairband/web/schedule_api.py`
- Test: `tests/schedule/test_values.py`, `tests/web/test_schedule_api.py`,
  `tests/support/live_prices.py`

**Interfaces:**
- Consumes: `check_value`, `read_schedule_file`, `write_schedule_file`, `NAMES`, `DEFAULTS`
  (part 1).
- Produces:
  - `NAMES = ("automatic", "price_seconds", "full_days", "full_time")`;
    `DEFAULTS` gains `"full_days": 7` and `"full_time": "02:00"`; `FULL_DAYS_RANGE = (1, 30)`.
  - `def time_of_day(text: str) -> datetime.time`: the time of a checked `full_time`.
  - `GET /api/schedule` answers four fields. The two new ones:
    `{"name": "full_days", "label": "Days between full refreshes", "help": ..., "value": 7,
    "default": 7, "range": "1 to 30"}` and `{"name": "full_time", "label": "Time of day of the
    full refresh", "help": ..., "value": "02:00", "default": "02:00", "range": "00:00 to
    23:59"}`.
  - `support.live_prices.Values` gains `full_days = 7` and `full_time = "02:00"` and answers
    all four names.

- [ ] **Step 1: Write the failing tests** in `tests/schedule/test_values.py`

```python
@pytest.mark.parametrize("value", [0, 31, 7.0, "7", True, None])
def test_the_days_are_a_whole_number_from_1_to_30(tmp_path: Path, value: object) -> None:
    with pytest.raises(ValueError, match="full_days: must be a whole number from 1 to 30"):
        write_schedule_file(tmp_path, {"full_days": value})


@pytest.mark.parametrize("value", ["24:00", "2:00", "02:60", "0200", "02:00:00", " 02:00", 2, None])
def test_the_time_is_hh_mm_of_a_24_hour_clock(tmp_path: Path, value: object) -> None:
    with pytest.raises(ValueError, match="full_time: must be a time as HH:MM, from 00:00 to 23:59"):
        write_schedule_file(tmp_path, {"full_time": value})


def test_a_file_of_part_1_takes_the_two_defaults(tmp_path: Path) -> None:
    (tmp_path / "schedule.json").write_text('{"automatic": false, "price_seconds": 5}\n')
    read = read_schedule_file(tmp_path)
    assert read.error is None
    assert read.values == {
        "automatic": False, "price_seconds": 5, "full_days": 7, "full_time": "02:00"
    }


def test_the_file_is_written_with_all_four_names_in_order(tmp_path: Path) -> None:
    write_schedule_file(tmp_path, {"full_time": "23:59", "full_days": 1})
    assert (tmp_path / "schedule.json").read_text() == (
        '{\n  "automatic": true,\n  "price_seconds": 10,\n  "full_days": 1,\n'
        '  "full_time": "23:59"\n}\n'
    )


def test_time_of_day_reads_a_checked_value() -> None:
    assert time_of_day("02:00") == time(2, 0)
    assert time_of_day("23:59") == time(23, 59)
```

In `tests/web/test_schedule_api.py`: the test that pins the whole form now pins four fields
with the labels and ranges above, and one new test puts `{"changes": {"full_time": "25:00"}}`
and expects 400 with `full_time: must be a time as HH:MM, from 00:00 to 23:59`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/schedule/test_values.py tests/web/test_schedule_api.py`
Expected: FAIL, `full_days: no such value` and a form of two fields.

- [ ] **Step 3: Add the two names, their rules and `time_of_day` to `values.py`, and their
  labels, help and ranges to `schedule_api.py`**

The help sentences: for `full_days`, "A full refresh reads every company's data again."; for
`full_time`, "By the computer's clock. A server that was off at that time runs it at its next
start." Rewrite the tests of part 1 that pin two names, two defaults or the file's text
(`test_values.py`, `test_schedule_api.py`) and name each in the commit message.

- [ ] **Step 4: Run the two files and see them pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/schedule/values.py src/fairband/web/schedule_api.py tests/schedule/test_values.py tests/web/test_schedule_api.py tests/support/live_prices.py
git commit -m "Add the days between full refreshes and their time of day to the schedule file and its form."
```

### Task 2: Schema 013 and the results check's records

**Files:**
- Create: `src/fairband/store/migrations/013_results_check.sql`, `src/fairband/store/results.py`
- Test: `tests/store/test_results.py`, `tests/store/test_db.py`

**Interfaces:**
- Consumes: `transaction`, `dump_stamp` and the stamp parser of `store/db.py`, as
  `store/refreshes.py` uses them.
- Produces, in `fairband.store.results`:

```python
Outcome = Literal["waiting", "confirmed", "refreshed", "dropped"]

@dataclass(frozen=True)
class CheckRow:
    id: int
    started_at: datetime
    finished_at: datetime
    asked_from: date
    asked_to: date
    filings: int          # the rows FMP answered
    probed: int           # the companies probed
    confirmed: int        # the companies this check confirmed
    refresh_id: int | None
    error: str | None     # the class of the fault that ended it early

@dataclass(frozen=True)
class Candidate:
    symbol: str
    accepted_at: str      # as FMP gives it: New York's clock, "YYYY-MM-DD HH:MM:SS"
    form: str
    first_seen_at: datetime
    last_probed_at: datetime | None
    outcome: Outcome
    refresh_id: int | None

def last_check(conn: sqlite3.Connection) -> CheckRow | None
def record_check(conn: sqlite3.Connection, check: CheckRow) -> int      # `check.id` is ignored
def newest_accepted(conn: sqlite3.Connection) -> dict[str, str]         # by symbol, any outcome
def add_candidates(
    conn: sqlite3.Connection, rows: Sequence[tuple[str, str, str]], seen_at: datetime
) -> int                                # (symbol, accepted_at, form); a key on record is kept
def candidates(conn: sqlite3.Connection, outcome: Outcome) -> list[Candidate]
def mark_probed(conn: sqlite3.Connection, symbol: str, at: datetime, confirmed: bool) -> None
def drop(conn: sqlite3.Connection, keys: Sequence[tuple[str, str]]) -> None
def set_refresh(conn: sqlite3.Connection, symbols: Sequence[str], refresh_id: int) -> None
def settle_refreshes(conn: sqlite3.Connection) -> None
```

  - `candidates` orders by `last_probed_at`, a row never probed first, then by `accepted_at`.
  - `mark_probed` writes `at` to every `waiting` row of the symbol and, where `confirmed`, makes
    them `confirmed`.
  - `drop` makes the `waiting` rows of the keys `(symbol, accepted_at)` `dropped`.
  - `set_refresh` writes the id to the `confirmed` rows of the symbols that hold none.
  - `settle_refreshes` reads the run of each `confirmed` row that holds an id: ended `done`, the
    row is `refreshed`; ended `failed`, `cancelled` or `interrupted`, or not on record, the id
    is taken off and the row stays `confirmed`; still `running`, the row stays as it is.

- [ ] **Step 1: Write the migration**

```sql
-- The results check (spec 2026-11-27 automatic refresh, 4.4): one row a check that ended, and
-- one row a filing that made a company a candidate.
CREATE TABLE results_checks (
    id INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    asked_from TEXT NOT NULL,   -- New York's dates asked of FMP
    asked_to TEXT NOT NULL,
    filings INTEGER NOT NULL,
    probed INTEGER NOT NULL,
    confirmed INTEGER NOT NULL,
    refresh_id INTEGER,         -- the scoped refresh the check started, or NULL
    error TEXT                  -- the class of the fault that ended it early, or NULL
);
CREATE TABLE results_candidates (
    symbol TEXT NOT NULL,
    accepted_at TEXT NOT NULL,  -- FMP's acceptedDate as given, New York's clock
    form TEXT NOT NULL,
    first_seen_at TEXT NOT NULL,
    last_probed_at TEXT,
    outcome TEXT NOT NULL,      -- waiting, confirmed, refreshed, dropped
    refresh_id INTEGER,         -- the scoped refresh a confirmed row went into, or NULL
    PRIMARY KEY (symbol, accepted_at)
);
CREATE INDEX results_candidates_outcome ON results_candidates (outcome, symbol);
```

- [ ] **Step 2: Write the failing tests** in `tests/store/test_results.py`, on a migrated
  temporary database (the `conn` fixture of `tests/schedule/test_scheduler.py`, copied)

```python
T0 = datetime(2026, 12, 1, 15, 0, tzinfo=UTC)


def test_no_check_on_record_answers_none(conn: sqlite3.Connection) -> None:
    assert last_check(conn) is None


def test_the_last_check_is_the_one_that_ended_last(conn: sqlite3.Connection) -> None:
    for hour in (0, 1):
        start = T0 + timedelta(hours=hour)
        record_check(conn, CheckRow(0, start, start + timedelta(minutes=2), date(2026, 11, 30),
                                    date(2026, 12, 1), 63, 4, 1, None, None))
    assert last_check(conn).finished_at == T0 + timedelta(hours=1, minutes=2)


def test_a_filing_on_record_is_not_added_again(conn: sqlite3.Connection) -> None:
    row = ("ACME", "2026-11-30 16:05:00", "8-K")
    assert add_candidates(conn, [row], T0) == 1
    assert add_candidates(conn, [row, ("ACME", "2026-12-01 07:00:00", "10-Q")], T0) == 1
    assert newest_accepted(conn) == {"ACME": "2026-12-01 07:00:00"}


def test_a_probe_that_confirms_moves_every_waiting_row_of_the_company(conn) -> None:
    add_candidates(conn, [("ACME", "2026-11-30 16:05:00", "8-K"),
                          ("ACME", "2026-12-01 07:00:00", "10-Q"),
                          ("BOLT", "2026-12-01 07:30:00", "10-Q")], T0)
    mark_probed(conn, "ACME", T0, confirmed=True)
    mark_probed(conn, "BOLT", T0, confirmed=False)
    assert [c.symbol for c in candidates(conn, "confirmed")] == ["ACME", "ACME"]
    assert [(c.symbol, c.last_probed_at) for c in candidates(conn, "waiting")] == [("BOLT", T0)]


def test_a_row_never_probed_comes_first(conn: sqlite3.Connection) -> None:
    add_candidates(conn, [("ACME", "2026-12-01 07:00:00", "10-Q")], T0)
    mark_probed(conn, "ACME", T0, confirmed=False)
    add_candidates(conn, [("BOLT", "2026-11-30 07:30:00", "10-Q")], T0)
    assert [c.symbol for c in candidates(conn, "waiting")] == ["BOLT", "ACME"]


@pytest.mark.parametrize(
    ("status", "outcome", "kept"),
    [("done", "refreshed", True), ("failed", "confirmed", False),
     ("cancelled", "confirmed", False), ("interrupted", "confirmed", False)],
)
def test_a_started_refresh_settles_its_rows_by_how_it_ended(conn, status, outcome, kept) -> None:
    add_candidates(conn, [("ACME", "2026-12-01 07:00:00", "10-Q")], T0)
    mark_probed(conn, "ACME", T0, confirmed=True)
    refresh_id = create_refresh(conn, "scoped", ["ACME"], POLICY, METHOD, T0, EMPTY_SETTINGS_HASH)
    set_refresh(conn, ["ACME"], refresh_id)
    settle_refreshes(conn)                       # the run is alive: nothing moves
    assert candidates(conn, "confirmed")[0].refresh_id == refresh_id
    finish_refresh(conn, refresh_id, status, T0)
    settle_refreshes(conn)
    (row,) = candidates(conn, outcome)
    assert (row.refresh_id == refresh_id) is kept


def test_drop_moves_the_waiting_rows_named(conn: sqlite3.Connection) -> None:
    add_candidates(conn, [("ACME", "2026-11-28 07:00:00", "8-K")], T0)
    drop(conn, [("ACME", "2026-11-28 07:00:00")])
    assert [c.symbol for c in candidates(conn, "dropped")] == ["ACME"]
```

In `tests/store/test_db.py`: add `013_results_check.sql` to `_ALL`, the two tables to
`_TABLES`, 13 to each list of applied versions, and correct the test that expects
`["012_forward_pe_as_stated.sql"]` from a migrate outside the monkeypatch, which now applies
013 too. Add one test, in the manner of the file's test for 011, that a store at 012 with a
finished run migrates to 013 and holds two empty tables.

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest -q tests/store/test_results.py tests/store/test_db.py`
Expected: FAIL, `No module named 'fairband.store.results'`.

- [ ] **Step 4: Write `store/results.py`**, each write in a `transaction`, stamps through
  `dump_stamp`, dates as ISO text.

- [ ] **Step 5: Run the two files and see them pass**, then the full check.

- [ ] **Step 6: Commit**

```bash
git add src/fairband/store/migrations/013_results_check.sql src/fairband/store/results.py tests/store/test_results.py tests/store/test_db.py
git commit -m "Add schema 013, the results check's checks and candidates, and their reads and writes."
```

### Task 3: FMP's list of filings and the check's three rules

**Files:**
- Modify: `src/fairband/vendors/fmp.py`
- Create: `src/fairband/schedule/results.py`
- Test: `tests/vendors/test_fmp.py`, `tests/schedule/test_results_rules.py`

**Interfaces:**
- Consumes: `Fmp._get`, `to_fmp_symbol` (`vendors/fmp.py`); `NEW_YORK` (`schedule/session.py`);
  `CheckRow` (Task 2).
- Produces:
  - `Fmp.filings_with_financials(self, start: date, end: date, page: int) -> VendorResponse`:
    `sec-filings-financials` with `from`, `to`, `page` and `limit` `"1000"`.
  - In `fairband.schedule.results`:

```python
PAGE_ROWS = 1000
MAX_PAGES = 40
DAYS_BACK = 7
CHECK_EVERY = timedelta(minutes=60)
DROP_AFTER = timedelta(hours=72)
PROBE_ROWS = 2
PROBES_A_CHECK = 150

def window(last: CheckRow | None, now: datetime) -> tuple[date, date]
def new_candidates(
    rows: Sequence[object], universe: Collection[str], newest: Mapping[str, str]
) -> list[tuple[str, str, str]]
def confirms(probe: object, stored: Sequence[Mapping[str, Any]]) -> bool
def past_drop(accepted_at: str, now: datetime) -> bool
```

  - `window`: New York's dates. The first is the day of `last.finished_at`, and `DAYS_BACK`
    days before the second where there is no last check or its day is older than that; the
    second is the day of `now`.
  - `new_candidates`: for each symbol of `universe` that `rows` name (in FMP's form, mapped back
    as `prices._quotes` maps a quote), its newest row whose `acceptedDate` is later than
    `newest[symbol]`, as `(symbol, acceptedDate, formType)`, ordered by symbol. A row that is
    no object, or lacks a symbol, a form or an `acceptedDate` of the form
    `YYYY-MM-DD HH:MM:SS`, is passed over.
  - `confirms`: whether `probe`, a statement's newest rows, holds a row whose `date` no row of
    `stored` has, or whose `filingDate` or `acceptedDate` is later than that of the stored row
    of the same `date`. A probe that is no list or holds no row with a `date` confirms nothing.
    An empty `stored` is confirmed by any dated probe row.
  - `past_drop`: whether `now` is `DROP_AFTER` or more after `accepted_at`, read on New York's
    clock.

- [ ] **Step 1: Write the failing tests**

In `tests/vendors/test_fmp.py`, one test, `test_filings_with_financials_asks_one_page_of_a_
thousand`, which captures the request as the file's test of `holidays` does:
`fmp.filings_with_financials(date(2026, 11, 30), date(2026, 12, 1), 2)` asks the route
`sec-filings-financials` once, with the params `{"from": "2026-11-30", "to": "2026-12-01",
"page": "2", "limit": "1000"}` beside the key.

In `tests/schedule/test_results_rules.py`:

```python
NOW = datetime(2026, 12, 1, 15, 0, tzinfo=UTC)          # 10:00 in New York


def _check(finished: datetime) -> CheckRow:
    return CheckRow(1, finished, finished, date(2026, 1, 1), date(2026, 1, 1), 0, 0, 0, None, None)


def test_the_first_check_asks_seven_days_back() -> None:
    assert window(None, NOW) == (date(2026, 11, 24), date(2026, 12, 1))


def test_a_check_asks_from_new_york_s_day_of_the_last_one() -> None:
    late = datetime(2026, 12, 1, 3, 30, tzinfo=UTC)      # 22:30 on 30 Nov in New York
    assert window(_check(late), NOW) == (date(2026, 11, 30), date(2026, 12, 1))


def test_a_server_off_for_a_month_asks_seven_days_back() -> None:
    assert window(_check(NOW - timedelta(days=30)), NOW)[0] == date(2026, 11, 24)


ROWS = [
    {"symbol": "ACME", "formType": "10-Q", "acceptedDate": "2026-12-01 07:00:00"},
    {"symbol": "ACME", "formType": "8-K", "acceptedDate": "2026-11-30 16:05:00"},
    {"symbol": "BRK-B", "formType": "10-Q", "acceptedDate": "2026-11-30 16:10:00"},
    {"symbol": "ZZZZ", "formType": "10-K", "acceptedDate": "2026-11-30 16:20:00"},
    {"symbol": "BOLT", "formType": "8-K", "acceptedDate": "2026-11-30 17:00:00"},
    {"symbol": None, "formType": "8-K", "acceptedDate": "2026-11-30 17:00:00"},
    {"symbol": "COIL", "formType": "8-K"},
    {"symbol": "COIL", "formType": "8-K", "acceptedDate": "yesterday"},
    "no row",
]
UNIVERSE = {"ACME", "BRK.B", "BOLT", "COIL"}


def test_a_company_s_newest_filing_makes_it_a_candidate() -> None:
    assert new_candidates(ROWS, UNIVERSE, {}) == [
        ("ACME", "2026-12-01 07:00:00", "10-Q"),
        ("BOLT", "2026-11-30 17:00:00", "8-K"),
        ("BRK.B", "2026-11-30 16:10:00", "10-Q"),
    ]


def test_a_filing_no_later_than_the_newest_handled_makes_none() -> None:
    newest = {"ACME": "2026-12-01 07:00:00", "BOLT": "2026-11-30 16:00:00"}
    assert [row[0] for row in new_candidates(ROWS, UNIVERSE, newest)] == ["BOLT", "BRK.B"]


STORED = [
    {"date": "2026-09-30", "filingDate": "2026-10-30", "acceptedDate": "2026-10-30 16:05:00"},
    {"date": "2026-06-30", "filingDate": "2026-07-30", "acceptedDate": "2026-07-30 16:05:00"},
]


@pytest.mark.parametrize(
    ("probe", "expected"),
    [
        (STORED, False),                                                     # nothing new
        ([{"date": "2026-12-31", "filingDate": "2027-01-28"}], True),        # a new period
        ([STORED[0] | {"filingDate": "2026-11-04"}], True),                  # filed again later
        ([STORED[0] | {"acceptedDate": "2026-10-30 18:00:00"}], True),       # the same day, later
        ([STORED[0] | {"filingDate": "2026-10-01"}], False),                 # an earlier date
        ([], False), ({"Error Message": "x"}, False), ([{"filingDate": "2027-01-28"}], False),
    ],
)
def test_a_probe_confirms_on_a_new_period_or_a_later_filing(probe: object, expected: bool) -> None:
    assert confirms(probe, STORED) is expected


def test_a_company_the_store_holds_nothing_of_is_confirmed_by_any_dated_row() -> None:
    assert confirms([{"date": "2026-09-30"}], []) is True


def test_a_candidate_is_past_its_drop_72_hours_after_the_acceptance() -> None:
    accepted = "2026-11-28 10:00:00"                     # 15:00 UTC on 28 Nov
    assert past_drop(accepted, NOW - timedelta(seconds=1)) is False
    assert past_drop(accepted, NOW) is True
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/vendors/test_fmp.py tests/schedule/test_results_rules.py`
Expected: FAIL, no `filings_with_financials` and no `fairband.schedule.results`.

- [ ] **Step 3: Add `filings_with_financials` to `Fmp`, with its entry in the module's
  docstring**

The entry, after the automatic refresh's calendar and in its manner, states what was measured on
2026-12-01 through 15 live calls: the fields above; `from` and `to` required; 100 rows a page
with no `limit` and 1,000 at most (a `limit` of 5,000 answers 1,000); `page` from 0; the newest
first; `acceptedDate` on New York's clock, from 06:00 to 22:00; one quiet day held 63 rows and
one day of the November season about 2,500; served on Premium and on Ultimate (spec 6).

- [ ] **Step 4: Write the four functions** in a new `schedule/results.py` whose docstring states
  the check's whole rule (spec 4.4 and rulings 2 and 3 above).

- [ ] **Step 5: Run the two files and see them pass**, then the full check.

- [ ] **Step 6: Commit**

```bash
git add src/fairband/vendors/fmp.py src/fairband/schedule/results.py tests/vendors/test_fmp.py tests/schedule/test_results_rules.py
git commit -m "Add FMP's list of filings with financials and the results check's rules for its dates, its candidates and its probe."
```

### Task 4: The results check

**Files:**
- Modify: `src/fairband/schedule/results.py`
- Test: `tests/schedule/test_results_check.py`, `tests/support/results.py` (the doubles)

**Interfaces:**
- Consumes: Task 2's functions; Task 3's rules and `Fmp.filings_with_financials`;
  `Fmp.statement(symbol, kind, period, limit)`; `RefreshWorker.start("scoped", symbols,
  automatic=True) -> int`, which raises `RefreshRunning` or `ValueError`;
  `latest_companies(conn)` (`store/companies.py`); `work_items(conn, "claimed")`
  (`store/inbox.py`); `latest_response` and `response_payload` (`store/vendor.py`);
  `STATEMENT_QUARTERS` and `STATEMENT_YEARS` (`refresh/fetch.py`); `VendorError`.
- Produces:

```python
def stored_rows(conn: sqlite3.Connection, symbol: str, period: Period) -> list[dict[str, Any]]

class ResultsCheck:
    def __init__(
        self,
        fmp: Fmp,
        worker: RefreshWorker,
        conn_factory: Callable[[], sqlite3.Connection],
        clock: Callable[[], datetime],
    ) -> None
    def due(self, now: datetime) -> bool
    def run(self, stopped: Callable[[], bool] = lambda: False) -> int | None
```

  - `stored_rows`: the rows of the newest income statement answer the store holds for the
    symbol and the period, as a refresh stored it (endpoint `income-quarter` or
    `income-annual`, the fetch's own params); an empty list where it holds none or the payload
    is no list.
  - `due`: no check on record, or `now` is `CHECK_EVERY` or more after the last one's end.
  - `run`, in this order, and it records one `results_checks` row at its end whatever happened:
    1. `settle_refreshes`.
    2. Read the pages of `window(last, now)` until one holds fewer than `PAGE_ROWS` rows,
       `MAX_PAGES` at most; an answer that is no list ends the reading.
    3. `add_candidates(new_candidates(rows, universe, newest_accepted))`, the universe being
       the symbols of `latest_companies(conn)`.
    4. Probe the companies of the `waiting` rows in the order `candidates` gives,
       `PROBES_A_CHECK` companies at most, a company once: the two statement calls, then
       `mark_probed(symbol, now, confirmed)` where either call's answer `confirms` against
       `stored_rows`. It asks `stopped()` before each company and ends the probes on a yes.
    5. `drop` the `waiting` rows that were probed and are `past_drop`.
    6. Start one scoped refresh of the companies of the `confirmed` rows that hold no refresh,
       but those with a claimed work item, with `automatic=True`, and `set_refresh`. No such
       company, no start.
    7. Answer the refresh's id, or `None`.
  - A `VendorError` in step 2 or 4 ends that step, and its class name is the row's `error`;
    the steps after it still run on what the store holds. A `RefreshRunning` or a `ValueError`
    from the start leaves the rows `confirmed` with no refresh, and `error` is its class name.
    `run` raises nothing of these.

- [ ] **Step 1: Write the doubles** in `tests/support/results.py`

- `Filings`, a stub of the client: `pages: list[object]` (the answers by page, an empty list
  past the last), `statements: dict[tuple[str, str], object]` (by symbol and period, an empty
  list where a test gives none), `fail: VendorError | None` with `fail_on: str | None`
  (`"filings"` or `"statement"`, the method that raises), and `asked`, every call in order as
  `("filings", start, end, page)` or `("statement", symbol, kind, period, limit)`. It answers
  a `VendorResponse` as `support.live_prices.Stub` builds one.
- `Worker(conn_factory)`: its `start` raises `fail` where a test sets one; else it writes a run
  on record with `create_refresh`, as the real worker does, keeps `(kind, symbols, automatic)`
  in `started` and answers the run's id. `status()` is as in `tests/schedule/test_scheduler.py`.
- `store_statement(conn, symbol, period, rows)`: stores an income statement answer under the
  fetch's own endpoint and params, so `stored_rows` is tested against the real key.
- `claim_item(conn, symbol) -> int` and `finish_item(conn, item)`: a work item posted and
  claimed, then done, through the functions of `store/inbox.py`.

- [ ] **Step 2: Write the failing tests** in `tests/schedule/test_results_check.py`

Each test seeds a migrated store with the universe `ACME`, `BOLT`, `BRK.B` (a helper that
writes a universe, as `tests/web/test_prices_api.py` seeds one) and the stored statement rows
`STORED` of Task 3 for each. The fixture `clock` starts at `at("2026-12-01T15:00:00")`, 10:00
in New York; `fmp` is a `Filings`, `worker` a `Worker`, `check` a `ResultsCheck` over them.
`check_of_200` is one over a universe of 200 companies and a page that names each.

```python
FILED = [{"symbol": "ACME", "formType": "10-Q", "acceptedDate": "2026-12-01 07:00:00"},
         {"symbol": "BOLT", "formType": "8-K", "acceptedDate": "2026-12-01 07:30:00"}]
NEW_QUARTER = [{"date": "2026-12-31", "filingDate": "2026-12-01"}]


def test_no_check_on_record_is_due_and_the_next_is_due_an_hour_after_its_end(check, clock) -> None:
    assert check.due(clock.now) is True
    check.run()
    assert check.due(clock.now + timedelta(minutes=59)) is False
    assert check.due(clock.now + timedelta(minutes=60)) is True


def test_a_confirmed_company_is_refreshed_and_one_with_no_new_statement_is_not(
    check, fmp, worker, conn
) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    refresh_id = check.run()
    assert refresh_id is not None
    assert worker.started == [("scoped", ["ACME"], True)]
    assert [c.symbol for c in candidates(conn, "waiting")] == ["BOLT"]
    row = last_check(conn)
    assert (row.filings, row.probed, row.confirmed, row.error) == (2, 2, 1, None)
    assert row.refresh_id == refresh_id == candidates(conn, "confirmed")[0].refresh_id


def test_a_check_reads_pages_until_a_short_one(check, fmp) -> None:
    full = [{"symbol": "ZZZZ", "formType": "8-K", "acceptedDate": "2026-12-01 07:00:00"}] * 1000
    fmp.pages = [full, full, FILED]
    check.run()
    assert [call[-1] for call in fmp.asked if call[0] == "filings"] == [0, 1, 2]


def test_a_check_stores_no_vendor_answer_and_no_fact(check, fmp, conn) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    before = [conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("vendor_responses", "facts")]
    check.run()
    assert before == [conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                      for t in ("vendor_responses", "facts")]


def test_a_company_under_research_waits_for_its_item(check, fmp, worker, conn, clock) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    item = claim_item(conn, "ACME")                     # a claimed work item for ACME
    assert check.run() is None and worker.started == []
    assert [c.symbol for c in candidates(conn, "confirmed")] == ["ACME"]
    finish_item(conn, item)                             # done, declined or dropped
    clock.now += timedelta(hours=1)
    assert check.run() is not None
    assert worker.started == [("scoped", ["ACME"], True)]


@pytest.mark.parametrize(("status", "starts"), [("failed", 2), ("done", 1)])
def test_a_refresh_that_failed_sends_its_companies_again(
    check, fmp, worker, conn, clock, status, starts
) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    refresh_id = check.run()
    finish_refresh(conn, refresh_id, status, clock.now)
    clock.now += timedelta(hours=1)
    fmp.pages = [[]]
    check.run()
    assert [symbols for _, symbols, _ in worker.started] == [["ACME"]] * starts


def test_a_candidate_not_confirmed_leaves_72_hours_after_its_acceptance(check, fmp, conn, clock) -> None:
    fmp.pages = [[{"symbol": "BOLT", "formType": "8-K", "acceptedDate": "2026-11-27 07:00:00"}]]
    check.run()                                          # found late: probed once, then dropped
    assert [c.symbol for c in candidates(conn, "dropped")] == ["BOLT"]
    assert [call for call in fmp.asked if call[0] == "statement"] == [
        ("statement", "BOLT", "income", "quarter", 2), ("statement", "BOLT", "income", "annual", 2)]


def test_a_check_probes_150_companies_and_the_longest_waiting_first(check_of_200, fmp, conn) -> None:
    check_of_200.run()
    assert len({call[1] for call in fmp.asked if call[0] == "statement"}) == 150


@pytest.mark.parametrize("method", ["filings", "statement"])
def test_a_vendor_fault_ends_its_step_and_is_recorded_by_its_class(check, fmp, conn, method) -> None:
    fmp.pages = [FILED]
    fmp.fail, fmp.fail_on = VendorError("429 for a key", 429, True), method
    assert check.run() is None
    row = last_check(conn)
    assert row.error == "VendorError" and "key" not in (row.error or "")


@pytest.mark.parametrize("refusal", [RefreshRunning(7), ValueError("stored settings")])
def test_a_refused_start_leaves_the_companies_confirmed(check, fmp, worker, conn, refusal) -> None:
    fmp.pages = [FILED]
    fmp.statements[("ACME", "quarter")] = NEW_QUARTER
    worker.fail = refusal
    assert check.run() is None
    (row,) = candidates(conn, "confirmed")
    assert row.refresh_id is None and last_check(conn).error == type(refusal).__name__


def test_a_stop_ends_the_probes(check, fmp) -> None:
    fmp.pages = [FILED]
    check.run(stopped=lambda: True)
    assert [call for call in fmp.asked if call[0] == "statement"] == []


def test_stored_rows_reads_the_answer_a_refresh_stored(conn) -> None:
    store_statement(conn, "ACME", "quarter", STORED)
    assert stored_rows(conn, "ACME", "quarter") == STORED
    assert stored_rows(conn, "ACME", "annual") == []
```

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest -q tests/schedule/test_results_check.py`
Expected: FAIL, `cannot import name 'ResultsCheck'`.

- [ ] **Step 4: Write `stored_rows` and `ResultsCheck`.** One connection a step, closed after
  it, so no connection is held across a vendor call. Log one INFO line a check that started a
  refresh, with the refresh's id and the number of companies, and no symbol of a fault's words.

- [ ] **Step 5: Run the file and see it pass**, then the full check.

- [ ] **Step 6: Commit**

```bash
git add src/fairband/schedule/results.py tests/schedule/test_results_check.py tests/support/results.py
git commit -m "Add the results check, which finds the companies with new statements and starts one scoped refresh of them."
```

### Task 5: The full refresh's rule

**Files:**
- Create: `src/fairband/schedule/full.py`
- Test: `tests/schedule/test_full.py`

**Interfaces:**
- Consumes: `latest_full_refresh(conn)` (the newest `full` run that ended `done`) and
  `latest_of_kind(conn, "full")` (`store/refreshes.py`); `RefreshRow`.
- Produces:

```python
RETRY_AFTER = timedelta(minutes=60)

def last_time(at: time, now: datetime) -> datetime
def full_refresh_due(conn: sqlite3.Connection, days: int, at: time, now: datetime) -> bool
def full_held_back(newest: RefreshRow | None, at: time, now: datetime) -> bool
```

  - `now` is aware and on the computer's local clock; the caller converts (Task 6).
  - `last_time`: the latest moment at the wall time `at`, of today or of yesterday on `now`'s
    clock, that is not after `now`.
  - `full_refresh_due`: no `full` run that ended `done` is on record; or `now`'s date is at
    least the date of the last one's end, read on `now`'s clock, plus `days`, and `now`'s time
    is at or past `at`.
  - `full_held_back`: the newest `full` run, whoever started it, ended `failed` less than 60
    minutes before `now`; or it ended `cancelled` and no `at` came since its end
    (`last_time(at, now)` is not after its end). A run that ended `interrupted`, `done` or is
    `None` holds nothing back.

- [ ] **Step 1: Write the failing tests** in `tests/schedule/test_full.py`, the store and `_run`
  as `tests/schedule/test_scheduler.py` has them; `ZONE = timezone(timedelta(hours=3))` and
  `def local(text: str) -> datetime` gives a time on it

```python
T = time(2, 0)


def test_a_store_with_no_full_refresh_is_due_at_any_time(conn) -> None:
    assert full_refresh_due(conn, 7, T, local("2026-12-01T00:10")) is True


def test_a_failed_first_pull_does_not_count_as_one(conn) -> None:
    _run(conn, "full", started=local("2026-12-01T00:10"), status="failed")
    assert full_refresh_due(conn, 7, T, local("2026-12-01T00:30")) is True


@pytest.mark.parametrize(
    ("now", "due"),
    [("2026-12-08T01:59", False), ("2026-12-08T02:00", True), ("2026-12-07T23:00", False),
     ("2026-12-09T01:00", False), ("2026-12-09T02:00", True), ("2026-12-20T14:00", True)],
)
def test_a_refresh_that_ended_at_02_25_is_due_seven_dates_later_at_02_00(conn, now, due) -> None:
    _run(conn, "full", started=local("2026-12-01T02:00"), status="done",
         finished=local("2026-12-01T02:25"))
    assert full_refresh_due(conn, 7, T, local(now)) is due


def test_the_end_s_date_is_read_on_the_local_clock(conn) -> None:
    # 23:30 UTC on 30 Nov is 02:30 on 1 Dec at UTC+3
    _run(conn, "full", started=at("2026-11-30T23:00:00"), status="done",
         finished=at("2026-11-30T23:30:00"))
    assert full_refresh_due(conn, 7, T, local("2026-12-07T02:00")) is False
    assert full_refresh_due(conn, 7, T, local("2026-12-08T02:00")) is True


def test_a_time_in_the_hour_the_clock_skips_starts_once_after_it(conn) -> None:
    _run(conn, "full", started=local("2026-12-01T02:00"), status="done")
    half_past = time(2, 30)
    assert full_refresh_due(conn, 7, half_past, local("2026-12-08T01:59")) is False
    assert full_refresh_due(conn, 7, half_past, local("2026-12-08T03:00")) is True
    _run(conn, "full", started=local("2026-12-08T03:00"), status="done")
    assert full_refresh_due(conn, 7, half_past, local("2026-12-08T03:01")) is False


def test_last_time_is_today_s_or_yesterday_s() -> None:
    assert last_time(T, local("2026-12-01T02:00")) == local("2026-12-01T02:00")
    assert last_time(T, local("2026-12-01T01:59")) == local("2026-11-30T02:00")


@pytest.mark.parametrize(
    ("status", "minutes", "held"),
    [("failed", 59, True), ("failed", 60, False), ("interrupted", 1, False), ("done", 1, False)],
)
def test_a_failed_run_holds_the_refresh_back_an_hour(conn, status, minutes, held) -> None:
    end = local("2026-12-01T02:10")
    _run(conn, "full", started=end, status=status)
    newest = latest_of_kind(conn, "full")
    assert full_held_back(newest, T, end + timedelta(minutes=minutes)) is held


def test_a_cancelled_run_holds_it_back_until_the_next_time_of_day(conn) -> None:
    _run(conn, "full", started=local("2026-12-01T02:10"), status="cancelled")
    newest = latest_of_kind(conn, "full")
    assert full_held_back(newest, T, local("2026-12-02T01:59")) is True
    assert full_held_back(newest, T, local("2026-12-02T02:00")) is False


def test_no_run_on_record_holds_nothing_back() -> None:
    assert full_held_back(None, T, local("2026-12-01T02:00")) is False
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/schedule/test_full.py`
Expected: FAIL, `No module named 'fairband.schedule.full'`.

- [ ] **Step 3: Write the three functions.** Dates and times are compared as wall values of
  `now`'s clock (`finished_at.astimezone(now.tzinfo)`); nothing asks the computer for its zone.

- [ ] **Step 4: Run the file and see it pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/schedule/full.py tests/schedule/test_full.py
git commit -m "Add the rule for when a full refresh is due and when a failed or cancelled one holds it back."
```

### Task 6: The scheduler asks three questions

**Files:**
- Modify: `src/fairband/schedule/scheduler.py`, `src/fairband/__main__.py`
- Test: `tests/schedule/test_scheduler.py`, `tests/web/test_refresh_api.py`

**Interfaces:**
- Consumes: `full_refresh_due`, `full_held_back`, `last_time` (Task 5); `time_of_day` (Task 1);
  `ResultsCheck.due` and `.run` (Task 4); part 1's `price_record_due` and price tries, unchanged.
- Produces:

```python
class Scheduler:
    def __init__(
        self,
        worker: RefreshWorker,
        conn_factory: Callable[[], sqlite3.Connection],
        calendar: Callable[[], Calendar],
        values: Callable[[], ScheduleFile],
        clock: Callable[[], datetime],
        has_key: bool,
        *,
        results: ResultsCheck | None = None,
        zone: tzinfo | None = None,
        tick_s: float = TICK_S,
    ) -> None
    def tick(self) -> str | None      # "full", "price", "scoped" or None
```

  - `zone` is the clock the full refresh's rule reads; `None` is the computer's own
    (`clock().astimezone()`), and every test gives one.
  - A tick, after part 1's first questions (the key, the switch, the calendar, a run alive):
    1. The full refresh: where `full_refresh_due` and not `full_held_back` and the scheduler
       made fewer than three tries since `last_time(full_time, now)`, start
       `worker.start("full", automatic=True)` and answer `"full"`. A `RefreshRunning` is no
       try; a `ValueError` is a try and is logged once for that time of day, as part 1 logs
       the price record's.
    2. Else the day's price record, as part 1 built it.
    3. Else, where `results` is given and `results.due(now)`: `results.run(stopped)` with the
       scheduler's own stop, and `"scoped"` where it answers an id.
  - The tries of the full refresh are counted in memory for one `last_time` at a time, so a new
    time of day and a restart each start the count again.
  - `_schedule` in `__main__.py` builds `ResultsCheck(live_fmp, worker, conn_factory, utcnow)`,
    on the quiet client that makes one try, and gives it to the `Scheduler`.

- [ ] **Step 1: Write the failing tests** in `tests/schedule/test_scheduler.py`

The file's `Worker` now keeps `(kind, symbols, automatic)` in `started`; its tests of part 1 that
read two-part entries are rewritten to three and named in the commit message. Each test of part
1 that expects a price run seeds a `full` run that ended `done` the day before its close
(`CLOSE - timedelta(days=1)`), so the full refresh is not due and the price record's own rule
is not touched. `ZONE = timezone(timedelta(hours=3))`; the fixture `scheduler` passes
`zone=ZONE`, and the fixture `scheduler_with(**more)` builds one with more keywords. A `Check`
double has `is_due: bool`, `answer: int | None`, `fail: Exception | None` and `runs: int`; its
`due(now)` answers `is_due`, and its `run(stopped)` counts, raises `fail` or answers `answer`.
The clock of `support.live_prices` starts at 15:00 UTC on 25 November 2026, 18:00 on `ZONE`.

```python
def test_an_empty_store_with_a_key_starts_the_first_pull(scheduler, worker) -> None:
    assert scheduler.tick() == "full"
    assert worker.started == [("full", None, True)]


def test_the_full_refresh_goes_before_the_price_record(scheduler, worker, clock, conn) -> None:
    clock.now = CLOSE + timedelta(minutes=30)            # the record is due too
    assert scheduler.tick() == "full"


def test_one_run_starts_a_tick_and_the_record_follows(scheduler, worker, clock, conn) -> None:
    clock.now = CLOSE + timedelta(minutes=30)
    scheduler.tick()
    _run(conn, "full", started=clock.now, status="failed")   # it failed: held back an hour
    clock.now += timedelta(minutes=1)
    assert scheduler.tick() == "price"


def test_the_full_refresh_starts_at_its_time_of_day(scheduler, worker, clock, conn, values) -> None:
    _run(conn, "full", started=at("2026-11-18T17:00:00"), status="done")
    values.full_days, values.full_time = 7, "20:00"      # 17:00 UTC at UTC+3
    clock.now = at("2026-11-25T16:59:00")
    assert scheduler.tick() != "full"
    clock.now = at("2026-11-25T17:00:00")
    assert scheduler.tick() == "full"


def test_three_failed_tries_wait_for_the_next_time_of_day(scheduler, worker, clock, conn) -> None:
    for n in range(3):
        assert scheduler.tick() == "full"
        _run(conn, "full", started=clock.now, status="failed")
        clock.now += timedelta(minutes=61)
    assert scheduler.tick() != "full"                    # three tries since the last 02:00
    clock.now += timedelta(days=1)
    assert scheduler.tick() == "full"


def test_an_interrupted_first_pull_starts_again_at_once(scheduler, worker, clock, conn) -> None:
    _run(conn, "full", started=clock.now, status="interrupted")
    assert scheduler.tick() == "full"


def test_a_cancelled_full_refresh_waits_for_the_next_time_of_day(scheduler, clock, conn) -> None:
    _run(conn, "full", started=clock.now, status="cancelled")
    assert scheduler.tick() != "full"
    clock.now += timedelta(days=1)
    assert scheduler.tick() == "full"


def test_the_results_check_runs_where_nothing_else_is_due(scheduler_with, clock, conn) -> None:
    check = Check(is_due=True, answer=9)
    scheduler = scheduler_with(results=check)
    _run(conn, "full", started=clock.now - timedelta(hours=1), status="done")
    assert scheduler.tick() == "scoped" and check.runs == 1


def test_a_check_that_starts_nothing_answers_none(scheduler_with, clock, conn) -> None:
    check = Check(is_due=True, answer=None)
    _run(conn, "full", started=clock.now - timedelta(hours=1), status="done")
    assert scheduler_with(results=check).tick() is None and check.runs == 1


def test_no_check_runs_while_a_run_is_alive_or_the_switch_is_off(scheduler_with, worker, values) -> None:
    check = Check(is_due=True, answer=9)
    scheduler = scheduler_with(results=check)
    worker.alive = True
    assert scheduler.tick() is None
    worker.alive, values.automatic = False, False
    assert scheduler.tick() is None and check.runs == 0


def test_a_check_that_raises_does_not_end_the_thread(scheduler_with, clock, conn, caplog) -> None:
    check = Check(is_due=True, answer=None, fail=RuntimeError("apikey=SECRET"))
    _run(conn, "full", started=clock.now - timedelta(hours=1), status="done")
    assert scheduler_with(results=check).tick() is None
    assert "SECRET" not in caplog.text and "RuntimeError" in caplog.text
```

In `tests/web/test_refresh_api.py`, the test that pins the FMP calls of one tick under `serve`
now expects the results check's call after them, `sec-filings-financials`, and is named in the
commit message. Add one test there: `serve` on an empty store with a key and no `--no-schedule`
starts a `full` run at the first tick whose progress carries `automatic` true.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/schedule/test_scheduler.py tests/web/test_refresh_api.py`
Expected: FAIL, `unexpected keyword argument 'results'`.

- [ ] **Step 3: Extend `Scheduler` and `_schedule`.** The module's docstring states the three
  questions, their order and the full refresh's tries. `price_record_due` and the price tries
  keep their code.

- [ ] **Step 4: Run the two files and see them pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/schedule/scheduler.py src/fairband/__main__.py tests/schedule/test_scheduler.py tests/web/test_refresh_api.py
git commit -m "Make the scheduler start the full refresh when it is due, before the day's price record, and run the results check after them."
```

### Task 7: The page: two rows of settings and the first pull's sentence

**Files:**
- Modify: `src/fairband/web/static/automatic.js`, `src/fairband/web/static/app.js`,
  `src/fairband/web/static/controls.js`
- Test: `tests/web/test_automatic_page.py`, `tests/web/automatic.mjs`,
  `tests/web/test_header.py`, `tests/web/header.mjs`, `tests/web/test_app.py`

**Interfaces:**
- Consumes: the four fields of `GET /api/schedule` (Task 1); the progress of
  `GET /api/refresh/current`, whose `refresh` carries `kind` and `automatic` (part 1).
- Produces:
  - `automatic.js`: a field whose `default` is a string is a text field with no numeric input
    mode, saved as typed with the spaces at its ends taken off, as the reader leaves it or
    presses Enter; `UNITS` gains `full_days: 'days'`.
  - `controls.js`: `FairbandPage.runningKind = function () {...}`: the kind of the run alive,
    or `null`. As a run is first seen and as it leaves, the Screen is drawn again where it
    holds no snapshot (`FairbandPage.redraw`, which `app.js` sets to its own draw with no read,
    added if it has none).
  - `app.js`: `function noSnapshot(rows)`: whether the Screen holds no snapshot at all, no row
    or every row's `refusal` equal to `"not yet valued"`; exported on `FairbandPage` for the
    tests. Where `noSnapshot` and the view is the Screen and not a list, the Screen draws no
    table and one sentence: the first pull's sentence of the Global Constraints where
    `runningKind()` is `'full'`, else "No snapshots yet. Run a refresh."

- [ ] **Step 1: Write the failing tests**

In `tests/web/test_automatic_page.py`, in the file's manner (the `section` run in node over a
state, the saves through `automatic.mjs`):

- `test_the_block_draws_four_rows_in_the_file_s_order`: the labels are "Automatic updates",
  "Seconds between price updates", "Days between full refreshes", "Time of day of the full
  refresh"; the third row's unit is "days" and its default reads 7; the fourth's default reads
  02:00.
- `test_the_time_is_a_text_field_and_not_a_numeric_one`: the fourth row's input has
  `type: 'text'` and no `inputMode: 'numeric'`; the second and third keep it.
- `test_a_time_is_saved_as_text_when_the_reader_leaves_the_field`: type ` 03:30 `, leave: one
  `PUT /api/schedule` with `{"changes": {"full_time": "03:30"}}`.
- `test_a_refused_time_shows_the_server_s_sentence`: the answer 400 "full_time: must be a time
  as HH:MM, from 00:00 to 23:59" is drawn on that row alone, as part 1 draws a refusal.
- `test_the_days_are_saved_as_a_whole_number`: type `14`, press Enter: `{"changes":
  {"full_days": 14}}`.

In `tests/web/test_app.py`, through `tests/web/page.mjs`:

- `test_no_snapshot_is_no_row_or_placeholders_alone`: `noSnapshot([])` is true; two rows with
  `refusal: "not yet valued"` true; one of them with `refusal: null` false.

In `tests/web/test_header.py`, through `tests/web/header.mjs`:

- `test_the_first_pull_draws_its_sentence_and_no_table`: the Screen's rows are 3 placeholders
  and the status answers a `full` run alive with `automatic` true: the Screen's text is the
  first pull's sentence, word for word, no `table` is drawn, the status line draws the run
  bar, nothing is faded and no layer locks the page.
- `test_the_sentence_comes_as_the_run_is_first_seen_and_goes_as_rows_land`: placeholders and
  no run: "No snapshots yet. Run a refresh."; the next status answer holds the `full` run: the
  first pull's sentence; the run ends and the rows read again hold snapshots: the table.
- `test_placeholders_with_no_run_draw_no_table`: 3 placeholders, no run: the old sentence and
  no table.
- `test_a_list_keeps_its_own_sentence`: on a watchlist with no company the sentence stays "No
  companies on this list yet."
- `test_an_automatic_full_run_and_scoped_run_fade_and_lock_nothing`: with rows that hold
  snapshots, a `full` run and then a `scoped` run, each with `automatic` true: the tables keep
  their ink, no layer is drawn, the header shows Cancel (4.6 point 1, which part 1 built and
  tested on a `price` run).

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_automatic_page.py tests/web/test_app.py tests/web/test_header.py`
Expected: FAIL, a block of four numeric rows and no `noSnapshot`.

- [ ] **Step 3: Change the three scripts.** A test of part 1 that pins the block's source text
  (`inputMode: 'numeric'` on every field) is rewritten and named in the commit message.

- [ ] **Step 4: Run the three files and see them pass**, then the full check.

- [ ] **Step 5: Commit**

```bash
git add src/fairband/web/static/automatic.js src/fairband/web/static/app.js src/fairband/web/static/controls.js tests/web
git commit -m "Draw the full refresh's two settings in the Settings block and the first pull's sentence on a Screen that holds no snapshot."
```

### Task 8: The documents, the look and the acceptance

**Files:**
- Modify: `README.md`, `docs/backlog.md`,
  `docs/superpowers/specs/2026-11-27-automatic-refresh-design.md`
- Test: the short check of `CLAUDE.md`

- [ ] **Step 1: The README.** In the Quickstart, the step that says to click **Refresh all** now
  says that the server starts the first download by itself once it has a key, and how long it
  takes. The paragraph on refreshing says: new results are found each hour and refreshed, a
  full refresh runs every 7 days at 02:00, both are settings, and **Refresh all** stays for a
  change of a universe setting. No sentence names `fairband setup` (part 3).

- [ ] **Step 2: The design and the backlog.** In the design's decision log, one paragraph "The
  build of part 2, the data" that states the six rulings at the head of this plan, the facts
  measured on `sec-filings-financials`, and anything the build decided otherwise. 4.4 and 4.5
  are corrected where the body says other than what was built. B-332's row says what part 2
  built and that part 3 is not started.

- [ ] **Step 3: The look, in a headless browser** on a scratch store with `--no-schedule`, in
  both themes: the Settings block's four rows, a save and a refusal of each new row; the first
  pull's sentence over the run bar, with the status of a `full` run given by a stub route.

- [ ] **Step 4: The acceptance with the founder (spec 7, point 2).** Each needs his word, since
  each makes vendor calls with the schedule on. On a copy of his store, port 8499, the scratch
  `schedule.json` written before the start with `full_time` 23 hours ahead:
  1. The first tick runs a results check. Read its `results_checks` row and the candidates: a
     company with a filing in the last days whose statements FMP holds is confirmed and
     refreshed by a scoped run with no press; one with no new statement stays `waiting` or is
     `dropped`. Count the calls in the log and the minutes the check took.
  2. Put `full_days` 1 and `full_time` two minutes ahead through `PUT /api/schedule`: the full
     refresh starts at that minute with no press and no restart. About 45,000 calls.
  3. On an empty store with the key: the first tick starts the first pull and the Screen shows
     its sentence until the rows land. About 45,000 calls and 1 GB; it runs once.
  4. After the merge, on his word: the live server starts a full refresh at its first tick,
     since its last one ended on 2026-11-18. Read the run and the Screen after it.
  5. Write the figures into the design's decision log as the readout, and into the memory note.

- [ ] **Step 5: Commit the documents**

```bash
git add README.md docs
git commit -m "Say in the README that the data refreshes by itself, and record part 2 of the automatic refresh."
```

---

## What this plan leaves to part 3

- `fairband setup`, the start at login, the Quickstart written again around them, and the
  Screen's sentence for a store with no FMP key (ruling 4).
