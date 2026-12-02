# Share Classes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A company keeps its records whatever ticker FMP lists it under, and each equal share
class of a company is a row on the Screen with its own price against the company's one value.

**Architecture:** A new table, `tickers`, gives every ticker a company id of Fairband's own, with
the CIK of FMP's profile beside it. The fifteen research tables gain `company_id` and are read
by it; the valuation records stay a row a ticker. A full refresh asks FMP's screener twice,
groups the tickers by company, keeps or picks a main ticker and links each other ticker by a
rule on the stored profile and income statement. The value stage values a company once, through
its main ticker, and writes each linked ticker a copy: the main ticker's result repriced at the
linked ticker's own quote.

**Tech Stack:** Python 3.13, FastAPI, SQLite; plain ES5 scripts with the vendored React, no build
step; pytest on an injected clock and the vendor double of `tests/refresh/vendor_double.py`; the
page's scripts run in node through the `.mjs` drivers of `tests/web`.

**Spec:** `docs/superpowers/specs/2026-12-02-share-classes-design.md`, approved by the founder on
2026-12-02. Read it first; section numbers below are its. `docs/method.md` states what runs
today.

## Rulings and departures, for the founder

Each is Claude's call where the design leaves a choice to the builder or where the code showed a
better way, made while writing this plan on 2026-12-02. Each can be overturned before the build.

1. **Two tables, and one more column.** The design's table is `tickers`. It gains a column the
   design does not list, `linked`: between the migration and the first full refresh four tickers
   are in the stored universe and are neither main nor linked, and a column says so plainly. A
   second table, `company_ids`, gives the ids, so an id is never used twice.
2. **No table is rebuilt.** The design says `moat_classes`, `held_reviews` and `reports` are
   rebuilt for their keys. A unique index on the company does the same work. No earlier
   migration rebuilt a table, and a rebuild under enforced foreign keys can fail on a real
   store. `company_id` is filled by the migration and by every write, and a test of each write
   holds that.
3. **The moat file's rows stay a row a ticker of the file.** A company has one judged row (the
   owner's or an agent's). The lookup's order is the design's: the judged row, else the file's
   row for the main ticker, else the file's row for another of its tickers.
4. **The order of a full refresh.** The universe stage makes the two screener calls. A new
   stage, `classes`, fetches the profile of each ticker not on file, then the profile and the
   annual income statement of each ticker of a company that has more than one. The link rule
   runs on those, and the universe is recorded. The fetch then runs as today on the main and
   the linked tickers, and reuses the answers already stored. A candidate that fails costs 2
   calls. A first pull makes the calls it makes today, in another order.
5. **If either screener answer fails, the refresh fails** and the last universe stands. A
   universe built on the default answer alone would remove every linked ticker.
6. **A ticker of the wider answer alone is recorded only when it passes the rules:** as a
   linked ticker, or not eligible with the reason `share class`. The wider answer's preferred
   shares, notes and units that fail a rule are not recorded and not counted, so the
   calibration's counts by reason stay those of the default answer.
7. **The copy of a made review is a `held` row** that names the made review. The design says
   "the same kind". A company holds one made review, and a second `made` row would take its
   place.
8. **A linked ticker with no stored price gets no copy** at that valuation. Its row shows its
   earlier record, or nothing.
9. **The CIK is stored without its leading zeros,** so FMP's two forms of one number compare
   equal.
10. **The names**, left to the builder by section 6: the migration `014_share_classes.sql`; the
    modules `store/tickers.py`, `refresh/classes.py` and `refresh/copies.py`; the stage
    `classes`, on the run bar "reading share classes"; the policy values
    `link_statement_tolerance`, `link_dividend_tolerance`, `link_dividend_floor` and
    `link_price_ratio`.

One fact for the merge, from 5.14: the method version changes, so after the restart a price
refresh refuses every record until a revalue of every company ran. GOOG returns to the Screen at
the first full refresh after that, not before.

## Global Constraints

- Work only in the worktree `.claude/worktrees/share-classes`, on the branch
  `worktree-share-classes`. Never edit the main checkout: the live server serves its page files.
- Never start a server on the live data folder (`~/.local/share/fairband`) and never send a write
  to the live server. A scratch server takes a scratch data folder, a spare port and
  `--no-schedule`: without the flag an empty store with a key starts 45,000 calls. The one
  exception is the acceptance of Task 10, on the founder's word.
- No test calls a vendor or reads the real clock. Test fixtures are synthetic; no vendor answer
  is committed. The key is never printed, logged or stored. Fairband is public on GitHub: no
  private name in a fixture.
- The versions: `fairband.engine.METHOD_VERSION` is `fairband-mechanical/1.11`; the policy is
  `fairband-policy-v20`; the schema goes to 014 and no further; the review method does not
  change. Policies v1 to v19 stay in the package unchanged.
- `docs/method.md` and the Methodology page change in the same commit as any change to the
  engine, the classifier, the universe rule or a policy value. Task 1 writes the 1.11 row of
  section 11; each later task adds its own sentences to that row and to its sections.
- Migration 014 is one file. Tasks 2, 3, 4 and 6 each add to it. A scratch store made before
  Task 6 is deleted, not migrated again.
- Fairband never builds inputs for a linked ticker and never calls `value_company` for one
  (5.6). A test of each act holds that (Task 6).
- Every test is written first and seen to fail. A test that is removed or rewritten is named in
  the message of the commit that does it.
- Scripts stay in the files' own manner: `var`, `function`, no arrow functions, a block comment
  on each function that says what it does and why.
- Exact names, words and values:
  - the tables `tickers` (`symbol` the primary key, `company_id`, `cik`, `main`, `linked`,
    `first_refresh_id`, `last_refresh_id`) and `company_ids` (`id`); a row of `tickers` is never
    deleted;
  - **the convention:** a ticker with no row in `tickers` stands alone. It is its own main
    ticker, has no linked ticker and no company id, and gets a row when Fairband first stores a
    profile for it or at the first write that names it;
  - a ticker has a row on the Screen when the latest universe admits it and it is its company's
    main ticker or a linked one, or has no row in `tickers`. A ticker with a row that is neither
    is **hidden**;
  - policy v20, in `[values.universe.value]`: `name_exclude_patterns` gains `'\bwarrants?\b'` as
    its last entry; `link_statement_tolerance = 0.001`, `link_dividend_tolerance = 0.01`,
    `link_dividend_floor = 0.005`, `link_price_ratio = 1.5`;
  - the screener's second call sends `includeAllShareClasses=true` and is stored under the
    endpoint `screener` with the params `{"includeAllShareClasses": "true"}`; the first keeps
    `{}`, so the stored answers stay reusable;
  - the link rule (5.3), on the main ticker `m` and the candidate `c`:
    1. both hold a newest annual income statement row; the two dates are equal; revenue and net
       income each hold `abs(m - c) <= 0.001 * max(abs(m), abs(c))`;
    2. `abs(dm - dc) <= max(0.005, 0.01 * max(dm, dc))` on the profiles' `lastDividend`, a
       missing one read as 0;
    3. both profile prices are numbers above zero and `1 / 1.5 <= pc / pm <= 1.5`;
  - the main ticker at a full refresh (5.4), among the company's tickers that can have a row:
    the main ticker on file before the refresh; else the one of the default answer with the
    highest `averageVolume`; else the one of the others with the highest; a tie goes to the
    first in the alphabet; a missing `averageVolume` reads as 0;
  - the exclusion reason `share class`; the stage `classes`; the run bar's words
    `reading share classes`;
  - a linked ticker's item of a refresh ends `valued` as a main ticker's does; a hidden ticker
    named in a scoped refresh or a revalue gets the item `skipped` with `share class`;
  - the company page's head: "Also listed as GOOGL", each ticker a link to its page;
  - the setting's sentence for "Excluded symbols": "Symbols kept out of the universe whatever
    their size or industry. A company with another share class stays, through that class."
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

1. **A CIK FMP writes in another form.** `"0001652044"`, `"1652044"` and the number `1652044`
   are one company. An empty text, `null`, a text that is not digits and a profile with no
   `cik` give no CIK, and the ticker is a company of its own with no crash (Task 2).
2. **One of the two screener answers fails or is unusable.** A 500 or an empty list on the wider
   call: the refresh ends `failed`, no row of this universe is recorded, `tickers` is as it was
   and the Screen shows the last universe (Task 5).
3. **The main ticker's fetch fails and the linked ticker's does not.** Both rows read the
   refusal `data fetch failed`. Fairband does not value the company from the linked ticker's
   data (Task 6).
4. **A linked ticker with no stored price when its company is valued.** The main ticker is
   valued, the linked ticker gets no copy and nothing raises (Task 6).
5. **Two fetch threads store the profiles of two new tickers of one CIK at the same moment.**
   One company and one main ticker, not two (Task 2).

## The files

- `src/fairband/store/tickers.py` (new): the ticker table's reads and writes, and the merge.
- `src/fairband/refresh/classes.py` (new): the link rule and the main ticker's choice, pure
  functions with no database and no vendor.
- `src/fairband/refresh/copies.py` (new): a linked ticker's copy of a snapshot and of a review,
  and the list of a company's tickers for a refresh.
- `src/fairband/refresh/universe.py`: the two answers, and the universe recorded by company.
- `src/fairband/refresh/run.py`: the `classes` stage; the value stage values main tickers.
- The store modules of the fifteen tables: each write carries the company, each read is by it.
- The web routes: each route that acts on a company resolves its ticker with `main_ticker`.

---

### Task 1: Method 1.11 and policy v20

**Files:**
- Create: `src/fairband/policy/fairband-policy-v20.toml`
- Modify: `src/fairband/policy/__init__.py:76` (`_POLICY_FILE`), `:102` (`UniversePolicy`),
  `:457` (`_universe`); `src/fairband/engine/__init__.py:7`; `docs/method.md`;
  `docs/method-overview.md`; `src/fairband/web/static/methodology.html`; the golden fixtures
  and every test that cites a version (the commits `86e833d` and `aef799a` show the two sets)
- Test: `tests/policy/test_policy.py`, `tests/refresh/test_universe.py`,
  `tests/test_method_doc.py`

**Interfaces:**
- Produces, in `fairband.policy`:

```python
@dataclass(frozen=True)
class UniversePolicy:
    # the eight fields of v19, unchanged, then:
    link_statement_tolerance: float  # 0.001
    link_dividend_tolerance: float   # 0.01
    link_dividend_floor: float       # 0.005, in the profile's currency
    link_price_ratio: float          # 1.5
```

- [ ] **Step 1: Write the failing tests**

```python
def test_v20_adds_the_warrant_pattern_and_the_four_link_values(policy: Policy) -> None:
    universe = policy.universe
    assert policy.version == "fairband-policy-v20"
    assert universe.name_exclude_patterns[-1] == r"\bwarrants?\b"
    assert (
        universe.link_statement_tolerance,
        universe.link_dividend_tolerance,
        universe.link_dividend_floor,
        universe.link_price_ratio,
    ) == (0.001, 0.01, 0.005, 1.5)
```

  In `tests/refresh/test_universe.py`, in the manner of its name-pattern tests: a listing named
  `Acme Corp Warrants` and one named `Acme Corp Warrant` are recorded not eligible with
  `name pattern`; one named `Warrantee Group Inc` is admitted.
  In `tests/test_method_doc.py`: every assertion on `fairband-mechanical/1.10` reads `1.11`;
  every one on `fairband-policy-v19` reads `v20`; "Policies v1 to v19 stay in the package
  unchanged" and "The engine loads v20 only."

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/policy/test_policy.py tests/refresh/test_universe.py tests/test_method_doc.py`
Expected: FAIL, the policy still reads `fairband-policy-v19`.

- [ ] **Step 3: Write `fairband-policy-v20.toml`** as a copy of v19 with the two changes of
  Global Constraints and no other. The `source` of `[values.universe]` gains: "the warrant name
  pattern and the four link values: spec 2026-12-02 share classes 5.2 and 5.3, the trial of
  2026-12-02". Point `_POLICY_FILE` at it and read the four values in `_universe` with `_num`.

- [ ] **Step 4: Set `METHOD_VERSION` to `fairband-mechanical/1.11`** and write the documents:
  `docs/method.md` header and version table; section 1's name rule gains the pattern; section 4
  names `fairband-policy-v20.toml`; section 11 gains the four values and a 1.11 row under
  policy v20, after the last row and in the table's manner, that says the name rule gains
  `\bwarrants?\b` and that no value moves by it (no name in the eight stored screener answers
  matches). The Methodology page and `docs/method-overview.md` take the same version strings
  and the pattern.

- [ ] **Step 5: Make the golden fixtures again** by the recipe of
  `tests/fixtures/golden/README.md`. Read the diff: the version strings and the hashes move and
  no `value` does. Add the README's entry for this change in its manner.

- [ ] **Step 6: Run the full check**

Run: `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "Add the warrant name pattern and the four link values under policy v20 and method 1.11."
```

---

### Task 2: Schema 014 and the ticker table

**Files:**
- Create: `src/fairband/store/migrations/014_share_classes.sql`, `src/fairband/store/tickers.py`
- Modify: `src/fairband/vendors/normalize_fmp_observations.py` and the names
  `fairband.vendors.normalize_fmp` gives; `src/fairband/refresh/fetch.py:333` (`_store`);
  `src/fairband/store/companies.py` (`latest_companies`)
- Test: `tests/store/test_tickers.py` (new), `tests/store/test_db.py` (`_TABLES`, `_ALL` and
  the fill), `tests/store/test_companies.py`, `tests/vendors/test_normalize_fmp.py`,
  `tests/refresh/test_fetch.py`

**Interfaces:**
- Consumes: `transaction` of `store/db.py`; `latest_response` and `response_payload` of
  `store/vendor.py`.
- Produces:

```python
# fairband.vendors.normalize_fmp
def cik_text(value: object) -> str | None    # the digits with no leading zero; else None
def profile_cik(payload: Any) -> str | None  # cik_text of the profile object's `cik`

# fairband.store.tickers
@dataclass(frozen=True)
class TickerRow:
    symbol: str
    company_id: int
    cik: str | None
    main: bool
    linked: bool
    first_refresh_id: int | None
    last_refresh_id: int | None

def ticker_row(conn: sqlite3.Connection, symbol: str) -> TickerRow | None
def company_id_of(conn: sqlite3.Connection, symbol: str) -> int | None  # a read: makes no row
def ensure_company(conn: sqlite3.Connection, symbol: str) -> int
def main_ticker(conn: sqlite3.Connection, symbol: str) -> str
def linked_tickers(conn: sqlite3.Connection, symbol: str) -> list[str]
def company_tickers(conn: sqlite3.Connection, company_id: int) -> list[TickerRow]
def hidden_tickers(conn: sqlite3.Connection) -> set[str]
def same_company(conn: sqlite3.Connection, one: str, other: str) -> bool
def place(conn: sqlite3.Connection, symbol: str, cik: str | None) -> TickerRow
def rule_classes(
    conn: sqlite3.Connection, rulings: Mapping[int, tuple[str, Sequence[str]]], refresh_id: int
) -> None

# fairband.store.companies
def latest_companies(
    conn: sqlite3.Connection, eligible_only: bool = True, mains_only: bool = False
) -> list[CompanyRow]
```

  - `cik_text` takes a text or a whole number; a `bool`, a text with a character that is no
    digit, an empty text and a number of zeros alone give `None`.
  - `ensure_company`: the ticker's company id; a ticker with no row gets one with a new id, no
    CIK, `main` true.
  - `main_ticker` gives the symbol itself, and `linked_tickers` an empty list, for a ticker with
    no row. `linked_tickers` is in symbol order. `company_tickers` gives the main ticker first,
    then the others in symbol order.
  - `same_company`: equal texts, or two rows with one company id.
  - `place` is rules 1 to 3 of 5.1 (Task 4 adds rule 4). A ticker on file keeps its company and
    takes the CIK given. A new ticker whose CIK a row holds joins that company, not main and
    not linked. Any other new ticker gets a new company id and is its main ticker.
  - `rule_classes` is a full refresh's ruling, by company id: its main ticker and its linked
    tickers. It sets `linked` to 0 on every row of the table first. Then, for each company, it
    sets `main` to 0 on the company's tickers, to 1 on the main ticker, `linked` to 1 on each
    linked ticker, and on the main and the linked tickers `last_refresh_id` to `refresh_id` and
    `first_refresh_id` where it is empty.
  - `latest_companies` with `eligible_only` leaves out the hidden tickers; with `mains_only` it
    also leaves out the linked ones. A ticker with no row in `tickers` stays in both.

- [ ] **Step 1: Write the migration's two tables**

```sql
-- Share classes (spec 2026-12-02): a company above its tickers. One row a ticker; a row is
-- never deleted, so a ticker that left the universe still names its company.
CREATE TABLE company_ids (id INTEGER PRIMARY KEY AUTOINCREMENT);
CREATE TABLE tickers (
    symbol TEXT PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES company_ids (id),
    cik TEXT,                           -- FMP's profile, digits with no leading zero
    main INTEGER NOT NULL DEFAULT 0,    -- the ticker the engine reads the company through
    linked INTEGER NOT NULL DEFAULT 0,  -- passed the link rule at the newest full refresh
    first_refresh_id INTEGER,           -- the first full refresh that admitted it
    last_refresh_id INTEGER             -- the newest
);
CREATE INDEX tickers_company ON tickers (company_id);
CREATE INDEX tickers_cik ON tickers (cik);
CREATE UNIQUE INDEX tickers_main ON tickers (company_id) WHERE main = 1;
```

- [ ] **Step 2: Write the fill, in the same file, in SQL.** The rules, in this order:
  1. **The tickers:** every symbol with a usable stored profile, and every symbol that
     `snapshots` or one of the fifteen tables of 5.7 names. A usable profile is the response of
     the highest id for the symbol with `provider = 'fmp'`, `endpoint = 'profile'`,
     `http_status = 200`, no error and a payload that `json_valid` accepts.
  2. **The CIK:** `json_extract(payload, '$[0].cik')`, else `'$.cik'`; trimmed, its leading
     zeros removed; none where that leaves an empty text or a character that is no digit.
  3. **The ids:** one for each CIK, in the order of the CIK's first ticker by symbol; then one
     for each ticker with no CIK, in symbol order.
  4. **The main ticker (5.13):** a company's one ticker; else, among its tickers that the
     latest universe admits (the `companies` rows of the greatest `refresh_id`, `eligible = 1`),
     first one whose newest snapshot has a value, then the highest `averageVolume` of the usable
     profile (none reads as 0), then the alphabet. With none in the latest universe: the ticker
     with the newest snapshot, else the first in the alphabet.
  5. `linked` is 0 on every row. `first_refresh_id` and `last_refresh_id` are the least and the
     greatest id of the `full` refreshes whose `companies` row admits the ticker.

- [ ] **Step 3: Write the failing tests of the fill** in `tests/store/test_db.py`, on a store
  built at schema 013 as the file's tests of migration 012 build one at 011. The rows before
  the migration: profiles `ALFA` with `"cik": "0000001001"`, `ALFB` with `"cik": "1001"`,
  `BETA` with `"cik": "0000002002"`, `GAMA` with no `cik`, `EPSI` with a payload that is not
  JSON and a snapshot; a snapshot of `DELT` and no profile; the latest universe admits `ALFA`, `ALFB`, `BETA`
  and `GAMA`; `ALFA`'s newest snapshot is refused and `ALFB`'s has a value.

```python
def test_014_gives_each_ticker_its_company(migrated: sqlite3.Connection) -> None:
    rows = {r["symbol"]: r for r in migrated.execute("SELECT * FROM tickers")}
    assert rows["ALFA"]["company_id"] == rows["ALFB"]["company_id"]
    assert rows["ALFA"]["cik"] == rows["ALFB"]["cik"] == "1001"
    assert (rows["ALFA"]["main"], rows["ALFB"]["main"]) == (0, 1)  # the valued one
    assert len({rows[s]["company_id"] for s in ("ALFB", "BETA", "GAMA", "DELT", "EPSI")}) == 5
    assert rows["GAMA"]["cik"] is None and rows["EPSI"]["cik"] is None
    assert all(rows[s]["main"] == 1 for s in ("BETA", "GAMA", "DELT", "EPSI"))
    assert all(r["linked"] == 0 for r in rows.values())
```

  Two more, each on its own rows: with both snapshots valued, the higher `averageVolume` is
  main; with neither ticker in the latest universe, the one with the newest snapshot is main.
  `_TABLES` gains `tickers` and `company_ids`; `_ALL` gains `014_share_classes.sql`.

- [ ] **Step 4: Write the failing tests of the store** in `tests/store/test_tickers.py`

```python
def test_a_new_cik_makes_a_company_and_its_main_ticker(conn: sqlite3.Connection) -> None:
    row = place(conn, "ALFA", "1001")
    assert (row.cik, row.main, row.linked) == ("1001", True, False)


def test_a_new_ticker_of_a_cik_on_file_joins_hidden(conn: sqlite3.Connection) -> None:
    alfa, alfb = place(conn, "ALFA", "1001"), place(conn, "ALFB", "1001")
    assert alfb.company_id == alfa.company_id
    assert (alfb.main, alfb.linked) == (False, False)
    assert hidden_tickers(conn) == {"ALFB"}
    assert main_ticker(conn, "ALFB") == "ALFA" and same_company(conn, "ALFA", "ALFB")


def test_a_ticker_on_file_keeps_its_company_whatever_its_cik_reads(conn: sqlite3.Connection) -> None:
    alfa = place(conn, "ALFA", "1001")
    place(conn, "BETA", "2002")
    again = place(conn, "ALFA", "2002")
    assert (again.company_id, again.cik) == (alfa.company_id, "2002")


def test_a_ticker_with_no_cik_is_a_company_of_its_own(conn: sqlite3.Connection) -> None:
    assert place(conn, "GAMA", None).company_id != place(conn, "DELT", None).company_id


def test_a_ticker_with_no_row_stands_alone(conn: sqlite3.Connection) -> None:
    assert ticker_row(conn, "NONE") is None and company_id_of(conn, "NONE") is None
    assert main_ticker(conn, "NONE") == "NONE" and linked_tickers(conn, "NONE") == []
    assert same_company(conn, "NONE", "NONE") and not same_company(conn, "NONE", "ELSE")
    assert ticker_row(conn, "NONE") is None  # the reads made no row


def test_ensure_company_gives_a_row_once(conn: sqlite3.Connection) -> None:
    first = ensure_company(conn, "NOTE")
    assert ensure_company(conn, "NOTE") == first
    assert ticker_row(conn, "NOTE") == TickerRow("NOTE", first, None, True, False, None, None)


def test_a_ruling_sets_main_and_linked_and_clears_the_rest(conn: sqlite3.Connection) -> None:
    alfa = place(conn, "ALFA", "1001")
    place(conn, "ALFB", "1001")
    place(conn, "ALFC", "1001")
    rule_classes(conn, {alfa.company_id: ("ALFB", ["ALFA"])}, 7)
    assert main_ticker(conn, "ALFA") == "ALFB" and linked_tickers(conn, "ALFB") == ["ALFA"]
    assert hidden_tickers(conn) == {"ALFC"}
    assert ticker_row(conn, "ALFA").first_refresh_id == 7
    rule_classes(conn, {alfa.company_id: ("ALFB", [])}, 8)
    assert linked_tickers(conn, "ALFB") == [] and ticker_row(conn, "ALFB").first_refresh_id == 7
    assert ticker_row(conn, "ALFB").last_refresh_id == 8
```

  In `tests/store/test_companies.py`: a universe that admits `ALFA`, `ALFB` and `BETA`, with
  `ALFA` and `ALFB` placed under one CIK and `BETA` with no row. `latest_companies(conn)` gives
  `ALFA` and `BETA`; after `rule_classes` links `ALFB` it gives all three, and with
  `mains_only=True` `ALFA` and `BETA`.

- [ ] **Step 5: Write the failing tests of the profile** (Review Focus 1 and 5)

```python
@pytest.mark.parametrize(
    ("value", "cik"),
    [
        ("0001652044", "1652044"),
        ("1652044", "1652044"),
        (" 0001652044 ", "1652044"),
        (1652044, "1652044"),
        ("", None),
        (None, None),
        ("N/A", None),
        ("0000000000", None),
        (True, None),
        (16520.5, None),
    ],
)
def test_a_cik_in_any_form(value: object, cik: str | None) -> None:
    assert cik_text(value) == cik
    assert profile_cik([{"symbol": "ALFA", "cik": value}]) == cik


def test_a_profile_with_no_cik_gives_none() -> None:
    assert profile_cik([{"symbol": "ALFA"}]) is None and profile_cik([]) is None
```

  In `tests/refresh/test_fetch.py`: after `fetch_company` stores a profile that holds
  `"cik": "0000001001"`, `ticker_row(conn, "ACME").cik == "1001"`; a profile with no `cik` gives
  a row with none; an unusable profile payload gives no row.
  And the two threads: two connections of one database file, two threads released together by
  a `threading.Barrier`, each storing through `fetch_company` the profile of a new ticker,
  `ACME` and `ACMB`, both with the CIK `1001`. Then
  `SELECT COUNT(DISTINCT company_id), SUM(main) FROM tickers` gives `(1, 1)`.

- [ ] **Step 6: Run them and see them fail**

Run: `uv run pytest -q tests/store/test_tickers.py tests/store/test_db.py tests/store/test_companies.py tests/vendors/test_normalize_fmp.py tests/refresh/test_fetch.py`
Expected: FAIL, `fairband.store.tickers` does not exist.

- [ ] **Step 7: Implement.** `_store` calls `place(conn, symbol, profile_cik(response.json))`
  for the endpoint `profile` with a usable payload, inside its transaction and after
  `record_response`: the insert takes the write lock, so the read `place` makes is under it.
  `ensure_company` and `place` take a new id with one `INSERT INTO company_ids DEFAULT VALUES`.

- [ ] **Step 8: Run the full check, then commit**

```bash
git add -A
git commit -m "Give every ticker a company of Fairband's own in schema 014, placed by the CIK of its stored profile."
```

---

### Task 3: The research records carry the company

**Files:**
- Modify: `src/fairband/store/migrations/014_share_classes.sql` (add to it);
  `src/fairband/store/overrides.py`, `research.py`, `guidance.py`, `secondary.py`,
  `sensitivities.py`, `ledger.py`, `reports.py` (the judgments), `reviews.py:344`
  (`latest_secondary_value`)
- Test: the test file of each module in `tests/store/`, `tests/store/test_db.py`

The eleven tables of this task: `overrides`, `notes`, `findings`, `kill_criteria`,
`news_items`, `guidance`, `derivations`, `judgments`, `ledger`, `secondary_valuations`,
`sensitivities`. Task 4 takes the four with a rule of one a company.

**Interfaces:**
- Consumes: `ensure_company`, `company_id_of`, `same_company` (Task 2).
- Produces: no new name. Every function keeps its signature and its row type; a row's `symbol`
  is the ticker the record was written under.
  - **A write** (`insert_override`, `add_note`, `add_finding`, `add_kill_criterion`,
    `add_news_item`, `insert_guidance`, `insert_secondary`, `insert_derivation`,
    `insert_sensitivity`, `insert_judgments`, `ledger.record`) stores
    `company_id = ensure_company(conn, symbol)` beside `symbol`. A ledger row that names no
    ticker stores none.
  - **A read by a ticker** (`applied_overrides`, `overrides_for`, `notes_for`, `findings_for`,
    `kill_criteria_for`, `news_items_for`, `guidance_for`, `latest_secondary`,
    `secondaries_for`, `latest_secondary_value`, `latest_judgments`, `ledger.entries`,
    `ledger.entry_count`) reads `WHERE company_id = ?` on `company_id_of(conn, symbol)`, in the
    order it has today, and gives nothing for a ticker with no row.
  - **A bulk read keyed by ticker** (`latest_secondaries`) gives a company's record under each
    of its tickers in `tickers`.
  - **A test that a record is the company's** (`research.py` `_has_override` and the tests at
    lines 141 and 292; `reports.py` `_has_override`) holds on `same_company`.

- [ ] **Step 1: Add to the migration,** once for each of the eleven tables:

```sql
ALTER TABLE overrides ADD COLUMN company_id INTEGER;
UPDATE overrides
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = overrides.symbol);
CREATE INDEX overrides_company ON overrides (company_id);
```

- [ ] **Step 2: Write the failing tests.** A fixture shared by the store tests, in
  `tests/store/conftest.py`:

```python
@pytest.fixture
def pair(conn: sqlite3.Connection) -> tuple[str, str]:
    """Two tickers of one company, ALFA its main ticker, and BETA, another company."""
    place(conn, "ALFA", "1001")
    place(conn, "ALFB", "1001")
    place(conn, "BETA", "2002")
    return "ALFA", "ALFB"
```

  For each of the eleven tables, in its module's test file and with the makers that file
  already uses, one test of this form:

```python
def test_a_note_written_under_one_ticker_reads_under_the_other(conn, pair) -> None:
    note_id = add_note(conn, "ALFB", ...)
    assert [(n.id, n.symbol) for n in notes_for(conn, "ALFA")] == [(note_id, "ALFB")]
    assert notes_for(conn, "BETA") == [] and notes_for(conn, "NONE") == []
```

  And these:

```python
ELEVEN = (
    "overrides", "notes", "findings", "kill_criteria", "news_items", "guidance",
    "derivations", "judgments", "ledger", "secondary_valuations", "sensitivities",
)


@pytest.mark.parametrize("table", ELEVEN)
def test_every_write_fills_the_company(written: sqlite3.Connection, table: str) -> None:
    """``written`` holds one row of each table, each made by its module's write."""
    count = written.execute(
        f"SELECT COUNT(*) FROM {table} WHERE symbol IS NOT NULL AND company_id IS NULL"
    ).fetchone()[0]
    assert count == 0
```

  A finding written under `ALFB` that cites an override written under `ALFA` is accepted; one
  that cites `BETA`'s is refused with the refusal it has today. `latest_secondaries(conn)` holds
  the one record under both `ALFA` and `ALFB`.
  In `tests/store/test_db.py`: rows of each table at 013 under `ALFA` and `ALFB` hold one
  `company_id` after the migration, `BETA`'s another, and a ledger row with no symbol none.

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest -q tests/store`
Expected: FAIL, `no such column: company_id`.

- [ ] **Step 4: Implement** the three rules of Interfaces in the seven modules.

- [ ] **Step 5: Run the full check, then commit**

```bash
git add -A
git commit -m "Store the company on eleven research tables and read each by it, so a record written under one ticker reads under every ticker of its company."
```

---

### Task 4: One a company, and two companies that become one

**Files:**
- Modify: `src/fairband/store/migrations/014_share_classes.sql` (add to it);
  `src/fairband/store/moat.py`, `reviews.py` (the held review, `latest_stance`), `reports.py`,
  `inbox.py`, `tickers.py` (`place` rule 4, `merge`)
- Test: `tests/store/test_moat_store.py`, `test_reviews.py`, `test_reports.py`, `test_inbox.py`,
  `test_tickers.py`, `test_db.py`

**Interfaces:**
- Consumes: Task 2's names.
- Produces, with every signature kept:
  - **The moat class** (`store/moat.py`). A company has one judged row at most, the owner's or
    an agent's; the file's rows stay a row a ticker of the file and hold no company id.
    - `moat_row(conn, symbol)`: the company's judged row; else the file's row of its main
      ticker; else the file's row of another of its tickers, the first in symbol order. A ticker
      with no row in `tickers` reads its own row, as today.
    - `moat_classes(conn)`: the class in force under each ticker of `tickers`, and under each
      symbol of `moat_classes` with no row in `tickers`.
    - `set_moat`: `previous` is the class `moat_row` gives before the write; the write removes
      the company's judged row under another ticker and stores `ensure_company`'s id.
    - `file_moat`: removes the company's judged row, writes the file's row for each ticker of
      the company that the file names, and gives the row then in force; `KeyError` where the
      file names none of them.
    - `set_snapshot`: on the row in force.
    - `load_moat_file` does not change.
  - **The held review** (`store/reviews.py`). `hold_review` writes the company's one row in
    place of its row under any ticker; `clear_held`, `held_row` and `set_held_state` act on the
    company's row; `held_rows` gives it under each of the company's tickers.
  - **The report** (`store/reports.py`). `insert_report` numbers a revision after the company's
    greatest; `latest_report`, `reports_for` and `latest_stance` read the company's;
    `latest_reports` gives the company's newest under each of its tickers.
  - **The work item** (`store/inbox.py`). `post_item` stores `main_ticker(conn, symbol)` as the
    item's symbol and raises `ItemOpen` where the company has an open item under any ticker;
    `open_item` reads the company's.
  - **The merge** (`store/tickers.py`):

```python
def merge(conn: sqlite3.Connection, joining: int, into: int) -> int
```

    The two companies become one, and the id that stays is the smaller. Every row of `tickers`
    and of the fifteen tables that holds the other id takes it. The main ticker is `into`'s;
    the tickers of `joining` are neither main nor linked. Where one a company is allowed: the
    held review with the newest `made_at` stays; the judged moat row with the newest `at`
    stays; the reports' revisions are numbered again from 1 in the order of `id`; open work
    items stay open. It gives the id that stays. `company_ids` keeps the other, so it is never
    given again.
  - `place` gains rule 4: a ticker on file with no CIK, the one ticker of its company, that
    gets a CIK another company holds, merges into that company.

- [ ] **Step 1: Add to the migration** for `moat_classes`, `held_reviews`, `reports` and
  `work_items`: the column and the fill of Task 3 (for `moat_classes`, on the rows whose
  `source` is not `file` alone), then the rules of one a company for a store where two tickers
  of one company each hold a record, then:

```sql
CREATE UNIQUE INDEX held_reviews_company ON held_reviews (company_id);
CREATE UNIQUE INDEX moat_classes_judged ON moat_classes (company_id) WHERE source <> 'file';
CREATE UNIQUE INDEX reports_company_revision ON reports (company_id, revision);
CREATE INDEX work_items_company ON work_items (company_id);
```

  The rules are the merge's: the newest `made_at`, the newest `at`, the revisions from 1 in the
  order of `id`. Number the revisions in two passes, the first to negative numbers: `reports`
  keeps its `UNIQUE (symbol, revision)`, and one pass can meet its own rows.

- [ ] **Step 2: Write the failing tests** on Task 3's `pair`; `table` makes a moat table of
  the entries given, as the file's tests make one, and `owner` is the owner's writer.

```python
def test_a_judged_class_reads_under_every_ticker(conn, pair, owner) -> None:
    set_moat(conn, "ALFB", "Narrow", owner, None, None, AT)
    assert moat_row(conn, "ALFA").moat == "Narrow"
    assert moat_classes(conn)["ALFA"] == moat_classes(conn)["ALFB"] == "Narrow"
    set_moat(conn, "ALFA", "Wide", owner, None, None, AT)
    judged = conn.execute(
        "SELECT symbol, class FROM moat_classes WHERE source <> 'file'"
    ).fetchall()
    assert [tuple(r) for r in judged] == [("ALFA", "Wide")]
    assert moat_row(conn, "ALFB").previous == "Narrow"


def test_the_files_row_of_the_main_ticker_comes_before_another_tickers(conn, pair) -> None:
    load_moat_file(conn, table({"ALFB": "Wide"}), AT)
    assert moat_row(conn, "ALFA").moat == "Wide"  # the file names the other ticker alone
    load_moat_file(conn, table({"ALFA": "Narrow", "ALFB": "Wide"}), AT)
    assert moat_row(conn, "ALFB").moat == "Narrow"  # ALFA is the main ticker


def test_back_to_the_file_gives_the_companys_file_class(conn, pair, owner) -> None:
    files = table({"ALFB": "Wide"})
    load_moat_file(conn, files, AT)
    set_moat(conn, "ALFA", "None", owner, None, None, AT)
    assert file_moat(conn, "ALFA", files, AT).moat == "Wide"
    with pytest.raises(KeyError):
        file_moat(conn, "BETA", files, AT)
```

  The held review: `hold_review(conn, "ALFB", 1, AT)` then `hold_review(conn, "ALFA", 2, AT)`
  leave one row; `held_row(conn, "ALFB").review_id == 2`; `held_rows(conn)` holds it under both;
  `clear_held(conn, "ALFB")` leaves none under either.
  The report: a report under `ALFA`, then one under `ALFB`, hold revisions 1 and 2;
  `latest_report(conn, "ALFA").revision == 2`; `latest_reports(conn)` holds it under both.
  The work item: `post_item` under `ALFB` stores the symbol `ALFA`; a second post under `ALFA`
  raises `ItemOpen`; `open_item(conn, "ALFB")` gives it.

- [ ] **Step 3: Write the failing test of the merge** (5.7, and section 7's third point)

```python
def test_two_companies_become_one(conn: sqlite3.Connection, records) -> None:
    """``records(symbol, day)`` writes, under the ticker and on the day: a made review that
    the company holds, a judged moat class, a report and an open work item."""
    gama = ensure_company(conn, "GAMA")  # a write named it before any profile: no CIK
    records("GAMA", date(2026, 11, 1))
    records("GAMA", date(2026, 11, 2), report_alone=True)  # GAMA's second report
    alfa = place(conn, "ALFA", "1001").company_id
    newest = records("ALFA", date(2026, 11, 20))
    row = place(conn, "GAMA", "1001")  # rule 4
    assert row.company_id == min(gama, alfa) == company_id_of(conn, "ALFA")
    assert main_ticker(conn, "GAMA") == "ALFA" and hidden_tickers(conn) == {"GAMA"}
    assert held_row(conn, "GAMA").review_id == newest.review_id
    assert moat_row(conn, "GAMA").moat == newest.moat
    assert [(r.symbol, r.revision) for r in reports_for(conn, "ALFA")] == [
        ("GAMA", 1), ("GAMA", 2), ("ALFA", 3),
    ]
    assert len(work_items(conn, "pending")) == 2
    with pytest.raises(ItemOpen):
        post_item(conn, "ALFA", ...)
    assert ensure_company(conn, "NEWX") > max(gama, alfa)  # the id that went is not given again
```

  `reports_for`'s order in that assertion is the order of writing; assert in the order the
  function gives today. A ticker with no CIK whose company holds two tickers does not merge:
  rule 1 applies and it keeps its company.
  In `tests/store/test_db.py`: a store at 013 where `ALFA` and `ALFB`, one CIK, each hold a held
  review, a judged class and a report has after the migration one held review (the newest
  made), one judged class (the newest) and the revisions 1 and 2.

- [ ] **Step 4: Run them and see them fail**

Run: `uv run pytest -q tests/store`
Expected: FAIL.

- [ ] **Step 5: Implement, run the full check, then commit**

```bash
git add -A
git commit -m "Make the moat class, the held review, the report's revisions and the open work item one a company, and merge two companies that turn out to be one."
```

---

### Task 5: The universe: two answers, the classes stage and the link rule

**Files:**
- Create: `src/fairband/refresh/classes.py`, `tests/refresh/fixture_classes.py`,
  `tests/refresh/test_classes.py`
- Modify: `src/fairband/vendors/fmp.py` (`screener`);
  `src/fairband/vendors/normalize_fmp_observations.py`; `src/fairband/refresh/universe.py`;
  `src/fairband/refresh/fetch.py` (`fetch_company`); `src/fairband/refresh/run.py` (`_full`,
  `_fetch_stage`); `src/fairband/web/static/controls.js:74` (`STAGE_WORDS`);
  `tests/refresh/vendor_double.py`; `docs/method.md` and the Methodology page
- Test: `tests/refresh/test_classes.py`, `test_universe.py`, `test_run_full.py`,
  `tests/vendors/test_fmp.py`, `test_normalize_fmp.py`, the test of the run bar's words

**Interfaces:**
- Consumes: Task 1's four values; Task 2's `place`, `rule_classes`, `company_id_of`,
  `ticker_row`.
- Produces:

```python
# fairband.vendors.fmp
def screener(self, all_classes: bool = False) -> VendorResponse

# fairband.vendors.normalize_fmp
@dataclass(frozen=True)
class ProfileListing:
    cik: str | None
    price: float | None
    last_dividend: float    # a missing one reads 0.0
    average_volume: float   # a missing one reads 0.0

def profile_listing(payload: Any) -> ProfileListing | None  # None with no profile object
def newest_income(payload: Any) -> tuple[date, float, float] | None
# the row of the latest `date`: (date, revenue, netIncome); None where no row holds all three

# fairband.refresh.classes: no database, no vendor
@dataclass(frozen=True)
class ClassFacts:
    symbol: str
    in_default: bool
    listing: ProfileListing | None
    income: tuple[date, float, float] | None

def links(main: ClassFacts, candidate: ClassFacts, universe: UniversePolicy) -> bool
def main_of(tickers: Sequence[ClassFacts], on_file: str | None) -> str

# fairband.refresh.fetch
PROFILE = frozenset({"profile"})
CLASS_CALLS = frozenset({"profile", "income-annual"})
def fetch_company(conn, fmp, symbol, policy, now, secrets, force=False,
                  only: Collection[str] | None = None) -> FetchOutcome

# fairband.refresh.universe
@dataclass(frozen=True)
class Listing:
    observed_at: datetime             # the default answer's
    rows: Mapping[str, ScreenerRow]   # the default answer's rows that pass the silent filters,
                                      # then the wider answer's others that pass them
    default: frozenset[str]           # the tickers of `rows` the default answer holds
    reasons: Mapping[str, str | None] # `_exclusion`'s reason by ticker; None passes
    beside_list: frozenset[str]       # the tickers that pass with the exclusion list set aside
    mains_on_file: frozenset[str]     # the main tickers of `tickers` as the listing was read
    skipped: int                      # as today, on the default answer

@dataclass(frozen=True)
class UniverseResult:
    refresh_id: int
    admitted: tuple[str, ...]  # main and linked tickers; a company's main before its linked
    mains: tuple[str, ...]
    excluded: dict[str, int]   # gains "share class"

def list_universe(conn, fmp, policy, now, secrets) -> Listing
def unplaced(conn, listing: Listing) -> list[str]
def class_groups(conn, listing: Listing) -> list[str]
def record_universe(conn, listing: Listing, policy: Policy, refresh_id: int) -> UniverseResult
def build_universe(conn, fmp, policy, refresh_id, now, secrets) -> UniverseResult
```

  - `links` and `main_of` are the rule and the order of Global Constraints. `main_of` gives
    `on_file` when it is among `tickers`.
  - `list_universe` reads each answer as `_screener` reads today's, each under its own params
    and its own reuse. A `VendorError` on either propagates; either payload with no rows is
    stored with its error and raises `ValueError("screener returned no rows")`.
  - **The named tickers** are those whose company must be known: the tickers of `default` in
    `beside_list`, and the tickers outside `default` whose reason is `None`.
  - `unplaced`: the named tickers with no CIK in `tickers`. `class_groups`: the named tickers
    of each company that holds more than one of them.
  - `record_universe` makes no vendor call. It groups the named tickers by company
    (`company_id_of`; a ticker with no row stands alone) and, in one transaction, writes the
    `companies` rows and calls `rule_classes`:
    1. a company is in the universe when one of its tickers is in `default` and in
       `beside_list`;
    2. its tickers that can have a row are those whose reason is `None`; the main ticker is
       `main_of` over them, `on_file` the company's ticker in `mains_on_file`;
    3. each other is a candidate: `links` against the main ticker, on the newest stored
       `profile` and `income-annual` answers of the two; a pass is admitted, with the cap band
       of its own screener row; a fail is recorded not eligible with `share class`;
    4. a ticker outside `default` whose reason is `None` and whose company is not in the
       universe is recorded not eligible with `share class`;
    5. a ticker of `default` with a reason is recorded with it, as today; a ticker outside
       `default` with a reason is not recorded and not counted.
  - `build_universe` is the three steps for a caller with no threads: `list_universe`, the
    calls of `unplaced` then of `class_groups` one ticker at a time (`fetch_company` with
    `only`), `record_universe`.
  - `Refresh._fetch_stage` takes `only: frozenset[str] | None = None`. With it the stage is
    named `classes`, writes no item and no refusal, and counts a symbol whose call failed and
    no more.

- [ ] **Step 1: Write the failing tests of the rule** in `tests/refresh/test_classes.py`

```python
END = date(2025, 12, 31)


def facts(symbol, price, dividend, income=(END, 1_000e6, 100e6), in_default=False, volume=0.0):
    listing = None if price is None else ProfileListing("1001", price, dividend, volume)
    return ClassFacts(symbol, in_default, listing, income)


MAIN = facts("ALFA", 100.0, 0.50, in_default=True)
PAYS_NONE = facts("ALFA", 100.0, 0.0, in_default=True)
GREIF = facts("ALFA", 100.0, 2.36, in_default=True)


@pytest.mark.parametrize(
    ("main", "candidate", "linked"),
    [
        (MAIN, facts("ALFB", 90.0, 0.50), True),                               # an equal class
        (MAIN, facts("ALFB", 150.0, 0.505, (END, 1_001e6, 100.1e6)), True),    # each edge
        (MAIN, facts("ALFB", 100.0 / 1.5, 0.50), True),
        (PAYS_NONE, facts("ALFW", 20.0, 0.0), False),            # a warrant with no dividend
        (MAIN, facts("ALFP", 100.0, 1.75), False),               # a preferred share
        (MAIN, facts("ALFU", 100.0, 0.50, income=None), False),  # a unit with no statements
        (GREIF, facts("ALFB", 100.0, 3.53), False),              # a class paid 1.5 times
        (MAIN, facts("ALFB", 150_000.0, 0.50), False),           # a class at 1,500 times
        (MAIN, facts("ALFB", 151.0, 0.50), False),
        (MAIN, facts("ALFB", 100.0, 0.506), False),
        (MAIN, facts("ALFB", 100.0, 0.50, (END, 1_002e6, 100e6)), False),
        (MAIN, facts("ALFB", 100.0, 0.50, (date(2025, 9, 30), 1_000e6, 100e6)), False),
        (MAIN, facts("ALFB", 0.0, 0.50), False),
        (MAIN, facts("ALFB", None, 0.50), False),
        (facts("ALFA", None, 0.50), facts("ALFB", 100.0, 0.50), False),
    ],
)
def test_the_link_rule(main, candidate, linked, policy) -> None:
    assert links(main, candidate, policy.universe) is linked


def test_the_main_ticker_on_file_stays_whichever_answer_lists_it() -> None:
    wide = facts("ALFA", 100.0, 0.5, volume=1.0)
    default = facts("ALFB", 100.0, 0.5, in_default=True, volume=9.0)
    assert main_of([default, wide], "ALFA") == "ALFA"
    assert main_of([default, wide], "GONE") == "ALFB"   # the default answer's
    assert main_of([default, wide], None) == "ALFB"


def test_the_highest_volume_then_the_alphabet() -> None:
    a = facts("ALFB", 1.0, 0.0, in_default=True, volume=5.0)
    b = facts("ALFA", 1.0, 0.0, in_default=True, volume=5.0)
    c = facts("ALFC", 1.0, 0.0, in_default=True, volume=7.0)
    assert main_of([a, b], None) == "ALFA" and main_of([a, b, c], None) == "ALFC"
    assert main_of([facts("ALFZ", 1.0, 0.0, volume=1.0), facts("ALFY", 1.0, 0.0)], None) == "ALFZ"
```

- [ ] **Step 2: Write the fixture** `tests/refresh/fixture_classes.py`, on
  `fixture_universe` (`SCREENER`, `listing`, `company`, `serve_universe`). `serve_classes(router)`
  serves the default answer as `serve_universe` does and a wider answer of the same rows and
  these, each with a market cap of $3 billion and every answer `company` gives:

  | Ticker | Name | Its profile and statement | The outcome |
  |---|---|---|---|
  | `ACME.B` | Acme Corp Class B | ACME's CIK and statements, dividend 0.50, price 90 | linked |
  | `AXLE.A` | Axle Corp Class A | AXLE's, price 150,000 | `share class`, the price |
  | `KRONZ` | Kron Corp | KRON's, dividend 0, price 20 | `share class`, the price |
  | `MILD.B` | Mild Corp Class B | MILD's, dividend 3.53 | `share class`, the dividend |
  | `NEWT.A` | Newt Corp Class A | NEWT's, `income-annual` an empty list | `share class`, the statements |
  | `LONE.B` | Lone Corp Class B | the CIK `1999`, which no company holds | `share class` |
  | `ACMEW` | Acme Corp Warrants | | not recorded: the name |
  | `ACME-PA` | Acme Corp Preferred A | | not recorded: the symbol |

  The five admitted companies' profiles gain the CIKs `1001` to `1005`, the price 100, the
  `averageVolume` 1,000,000 and the `lastDividend` 0.50, but KRON 0 and MILD 2.36.
  `tests/refresh/vendor_double.py`: the router answers the screener call that sends
  `includeAllShareClasses=true` with `bodies["screener-wide"]`, and with the default answer's
  body where a test set none. So every earlier test keeps its universe.

- [ ] **Step 3: Write the failing tests of the universe** in `tests/refresh/test_universe.py`

```python
def test_the_universe_links_the_equal_class_alone(env, router) -> None:
    serve_classes(router)
    result = build(env)  # build_universe on the env's connection, client, policy and clock
    assert set(result.mains) == set(ADMITTED)
    assert sorted(result.admitted) == ["ACME", "ACME.B", "AXLE", "KRON", "MILD", "NEWT"]
    assert result.admitted.index("ACME") < result.admitted.index("ACME.B")
    assert result.excluded["share class"] == 5
    rows = {c.symbol: c for c in latest_companies(env.connect(), eligible_only=False)}
    assert rows["ACME.B"].eligible and rows["ACME.B"].cap_band == "Mid"
    for symbol in ("AXLE.A", "KRONZ", "MILD.B", "NEWT.A", "LONE.B"):
        assert (rows[symbol].eligible, rows[symbol].exclusion_reason) == (False, "share class")
    assert "ACMEW" not in rows and "ACME-PA" not in rows
    assert linked_tickers(env.connect(), "ACME") == ["ACME.B"]


def test_a_candidate_that_fails_is_fetched_no_further(env, router) -> None:
    serve_classes(router)
    env.refresh("full")
    assert endpoints_of(env, "MILD.B") == {"profile", "income-annual"}
    assert endpoints_of(env, "ACME.B") == endpoints_of(env, "ACME")  # the same 29 calls
```

  `endpoints_of(env, symbol)` is the set of the endpoints of the answers stored for the
  symbol. And, each a test of its own, on two full refreshes with the clock moved past the
  reuse window between them:
  - **A change of ticker.** The first answers hold `ACME`; a note and a judged moat class are
    written under it. The second answers hold `ACMX` with ACME's CIK and no `ACME`. Then
    `main_ticker(conn, "ACME") == "ACMX"`, `notes_for(conn, "ACMX")` holds the note and
    `moat_row(conn, "ACMX")` the class.
  - **FMP changes its default class back.** The second default answer holds `ACME.B` and not
    `ACME`; the wider one holds both. `main_ticker(conn, "ACME.B") == "ACME"` and both are
    admitted.
  - **The user excludes the main ticker.** With `manual_exclusions = ("ACME",)`: `ACME` is
    recorded with `manual exclusion`, `ACME.B` is admitted and is the main ticker. With the list
    empty again at the next refresh: `ACME.B` stays main and `ACME` is linked.
  - **The wider answer fails** (Review Focus 2), once with a 500 and once with `[]`: the run
    ends `failed`; `latest_companies` gives the first refresh's rows; `tickers` reads as before.
  - **A 429 in the classes stage:** the run ends `failed` with `rate_limited`'s message and no
    `companies` row of its id.

- [ ] **Step 4: Run them and see them fail**

Run: `uv run pytest -q tests/refresh/test_classes.py tests/refresh/test_universe.py tests/refresh/test_run_full.py`
Expected: FAIL, `fairband.refresh.classes` does not exist.

- [ ] **Step 5: Implement the vendor reads, `classes.py` and `universe.py`,** then `_full`:

```python
self._stage(conn, refresh_id, "universe", 0)
listing = list_universe(conn, fmp, self._policy, self._clock(), self._secrets)
classes = self._classes_stage(conn, fmp, refresh_id, listing)
if classes.limited_by is not None:
    return "failed", rate_limited(classes.limited_by, 0), None
if self._cancel.is_set():
    return "cancelled", None, None
universe = record_universe(conn, listing, self._policy, refresh_id)
symbols = universe.admitted
# from here as today
```

  `_classes_stage` runs `_fetch_stage` twice: on `unplaced` with `only=PROFILE`, then on
  `class_groups` with `only=CLASS_CALLS`; it reads `class_groups` after the first ended. The
  fetch that follows reuses the answers the stage stored, as any fetch reuses a fresh answer.
  `STAGE_WORDS` gains `classes: 'reading share classes'`.

- [ ] **Step 6: Write the documents.** `docs/method.md` section 1: the two answers, the rule of
  a company in the universe, the link rule with its three tests, the main ticker's order and
  the reason `share class`. Section 2: the profile's `cik`, `lastDividend`, `price` and
  `averageVolume`, and the annual income statement the rule reads. Section 11: the 1.11 row
  gains this task's sentence. The Methodology page says the same in its own words.

- [ ] **Step 7: Run the full check, then commit**

```bash
git add -A
git commit -m "Ask the screener for every share class, link a company's equal classes by their statements, dividend and price, and keep its main ticker."
```

---

### Task 6: Value once, copy to each ticker

**Files:**
- Create: `src/fairband/refresh/copies.py`, `tests/refresh/test_copies.py`
- Modify: `src/fairband/store/migrations/014_share_classes.sql` (add to it);
  `src/fairband/store/snapshots.py`; `src/fairband/refresh/run.py` (`_value_stage`,
  `_value_symbol`, `_fail`, `_scoped`, `_revalue`, `_revalue_symbols`, `revalue_company`);
  `src/fairband/refresh/reviews.py` (`write_review`, `_write_refusal`, `follow_snapshot`);
  `src/fairband/refresh/held.py` (`carry_held`, `_moved`); `src/fairband/refresh/run_price.py`;
  `src/fairband/reports/refs.py:589` (`same_snapshot_rows`); `src/fairband/web/app.py`
  (`screen_rows`); `docs/method.md` section 10
- Test: `tests/refresh/test_copies.py`, `test_run_price.py`, `test_run_revalue.py`,
  `tests/store/test_snapshots.py`, `tests/reports/test_refs.py`

**Interfaces:**
- Consumes: `main_ticker`, `linked_tickers`, `ticker_row`, `hidden_tickers`;
  `engine.route.reprice`; `route_steps.price_facts_for`; `inputs.latest_price` and
  `inputs.stored_closes`.
- Produces:

```python
# fairband.store.snapshots
class SnapshotRow:  # two more fields, each with a default, after `result`
    source_snapshot_id: int | None = None  # on a copy: the main ticker's snapshot
    company_id: int | None = None          # read from `tickers`; None with no row

def insert_snapshot(conn, result, refresh_id, *, source_snapshot_id: int | None = None,
                    clock=utcnow) -> int

# fairband.refresh.held
def moved(previous: ReviewRow, snapshot: SnapshotRow, rho: float, policy: Policy) -> Review

# fairband.refresh.copies
NO_PRICE = "no price"

def company_symbols(conn: sqlite3.Connection, names: Sequence[str]) -> tuple[str, ...]
def copy_snapshot(conn, result: ValuationResult, snapshot_id: int, refresh_id: int,
                  policy: Policy, today: date, clock) -> dict[str, int]
def copy_review(conn, review_id: int, policy: Policy, refresh_id: int | None,
                clock) -> dict[str, int]
```

  - `company_symbols`: for each name in order, its company's main ticker, then its linked
    tickers in symbol order; a ticker with no row stays itself; a hidden ticker gives its
    company's and not itself; a repeat is dropped.
  - `copy_snapshot` writes, in the caller's transaction, a copy of the main ticker's `result`
    for each linked ticker that holds a stored price (`latest_price`), and gives the copies'
    ids by ticker. The copy is `reprice` of the result under the linked ticker's symbol, at its
    price and price date; where the result holds `price_facts`, the copy's are
    `price_facts_for` on the linked ticker's own closes. It is inserted with
    `source_snapshot_id=snapshot_id` and its multiples are logged as a main ticker's are. Its
    flags are the result's, but the one `reprice` reads again on the price. A ticker with no
    stored price gets none.
  - `copy_review` writes, in the caller's transaction, the main ticker's review `review_id` for
    each linked ticker whose newest snapshot is a copy of the same valuation as the review's
    snapshot (`same_snapshot_rows`): `moved(row, that_snapshot, 1.0, policy)`, inserted on that
    snapshot with the kind `held` where the row's kind is `made` and the row's kind otherwise,
    and `made_id=row.held_id`. It writes no row of the review log and none of the ledger.
  - `same_snapshot_rows(cited, latest)`: one id is true. One symbol is today's rule. Two
    symbols of one company (`company_id` equal and not `None`) are true where the five keys
    are equal, whichever id is greater. Any other pair is false.

- The acts:
  - **The value stage** values a symbol that is a main ticker or has no row. A linked ticker
    takes its record from its main ticker's valuation and is never valued; it counts in the
    stage's numbers as its main ticker does.
  - `_value_symbol`, after the snapshot and its multiples: `copy_snapshot`, then
    `follow_snapshot`; each linked ticker with a copy gets the item `valued`, and one with no
    stored price `failed` with `NO_PRICE` unless its item already reads `failed`.
  - `write_review` and `_write_refusal` call `copy_review` on the review they wrote.
    `follow_snapshot` calls it on the review `carry_held` wrote.
  - `_fail` for a main ticker writes the refusal, its copies, and gives each linked ticker the
    item `failed` with the same reason. For a linked ticker it writes no snapshot and marks
    the item alone.
  - `_scoped` and `_revalue` pass their names through `company_symbols`; `_scoped` passes the
    fetched symbols through it once more before the value stage. A hidden name gets the item
    `skipped` with `share class`. `revalue_company` values `main_ticker(conn, symbol)`, names
    it in its record and gives its snapshot's id.
  - `_revalue_symbols`, `PriceRefresh._symbols` and the Screen's rows leave the hidden tickers
    out of their list of every ticker with a snapshot, the list they read before any universe.
  - **A price refresh** reprices each ticker's newest record at its own quote and inserts it
    with the record's `source_snapshot_id`. `carry_held` on a ticker that is not its company's
    main ticker writes no row of the review log.

- [ ] **Step 1: Add to the migration**

```sql
-- A linked ticker's copy names the main ticker's snapshot it was made from (spec 5.6).
ALTER TABLE snapshots ADD COLUMN source_snapshot_id INTEGER;
```

- [ ] **Step 2: Write the failing tests** in `tests/refresh/test_copies.py`, on
  `fixture_classes` after `env.refresh("full")`

```python
def test_a_linked_ticker_shows_the_companys_value_at_its_own_price(env) -> None:
    main, copy = env.snapshot("ACME"), env.snapshot("ACME.B")
    assert copy.source_snapshot_id == main.id and main.source_snapshot_id is None
    assert copy.company_id == main.company_id
    for key in ("value", "buy_level", "fair_low", "fair_high", "trim_level", "phase", "route",
                "data_date", "valid_until", "refusal", "method_version", "settings_hash"):
        assert getattr(copy, key) == getattr(main, key), key
    assert (main.price, copy.price) == (100.0, 90.0)
    assert copy.price_to_value == pytest.approx(90.0 / main.value)
    assert ("ACME.B", "valued", None) in env.items(env.last().id)


def test_the_engine_values_a_company_once_in_every_act(env, built, valued) -> None:
    """``built`` and ``valued`` hold the symbol of each call to ``build_inputs`` and to
    ``value_company`` from the test's start, after the fixture's full refresh."""
    env.run(["ACME.B"])                       # a scoped refresh that names the linked ticker
    env.refresh("revalue")
    env.refresh("revalue", symbols=["ACME.B"])
    revalue_linked(env, "ACME.B")             # revalue_company on the env's own values
    env.refresh("price")
    assert "ACME.B" not in built and "ACME.B" not in valued
    assert valued.count("ACME") == 4          # none by the price refresh
```

  The reviewed value, with an override applied on `ACME` as `test_reviews_follow.py` applies
  one, after each of: the full refresh, a scoped refresh, a revalue, `revalue_company`, a price
  refresh, and `write_review` on the main ticker's newest snapshot (an override's write):

```python
def same_reviewed_value(conn) -> None:
    main, copy = latest_review(conn, "ACME"), latest_review(conn, "ACME.B")
    assert copy.value == main.value and copy.override_ids == main.override_ids
    assert copy.bridge == main.bridge and copy.held_id == main.held_id
    assert copy.kind == ("held" if main.kind == "made" else main.kind)
    assert copy.snapshot_id == latest_snapshot(conn, "ACME.B").id
    assert held_row(conn, "ACME.B").review_id == main.held_id
    assert review_log(conn, "ACME.B") == []
```

  A price refresh: both tickers hold a new snapshot at their own quote; `ACME.B`'s keeps the
  `source_snapshot_id` it had; `same_reviewed_value` holds.
  Review Focus 3: with ACME's `quote` answering 500 and ACME.B's answering, both newest
  snapshots are refusals that start `data fetch failed`, `valued.symbols` is empty and ACME.B's
  item reads `failed`.
  Review Focus 4: with every stored quote of `ACME.B` removed before a revalue, `ACME` is
  valued, `ACME.B` holds no snapshot of that refresh, its item reads `failed` with `no price`
  and the run ends `done`.
  A scoped refresh that names the hidden `MILD.B` fetches and values `MILD`, and `MILD.B`'s
  item reads `skipped` with `share class`.
  In `tests/reports/test_refs.py`: two snapshots of `ACME` and `ACME.B` with equal keys are the
  same in both orders of their ids; two of different companies with equal keys are not; one
  symbol with an older `latest` is not, as today.

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest -q tests/refresh/test_copies.py tests/refresh/test_run_price.py tests/refresh/test_run_revalue.py tests/reports/test_refs.py`
Expected: FAIL, `fairband.refresh.copies` does not exist.

- [ ] **Step 4: Implement.** The reads of `store/snapshots.py` join `tickers` for `company_id`.
  `held._moved` becomes `moved`; read the module's docstring before `copy_review` calls it.

- [ ] **Step 5: Write `docs/method.md` section 10:** the copy and what it holds of its own; the
  acts that name a company by any ticker; a linked ticker's reviewed value. The 1.11 row gains
  this task's sentence; the Methodology page says the same.

- [ ] **Step 6: Run the full check, then commit**

```bash
git add -A
git commit -m "Value a company once through its main ticker and write each linked ticker a copy at its own price, its review with it."
```

---

### Task 7: A company counts once

**Files:**
- Modify: `src/fairband/refresh/run.py` (`_full`, `_revalue`); `src/fairband/refresh/peers.py`
  (`peer_figures`); `src/fairband/web/rows.py` (the group statistics) and
  `src/fairband/web/app.py` (`screen_rows`); `src/fairband/schedule/results.py`
  (`new_candidates`, `ResultsCheck`); `docs/method.md`
- Test: `tests/refresh/test_run_full.py`, `test_peers.py`, `tests/web/test_statistics.py`,
  `test_groups.py`, `tests/schedule/test_results_rules.py`, `test_results_check.py`

**Interfaces:**
- Consumes: `UniverseResult.mains`, `latest_companies(mains_only=True)`, `main_ticker`,
  `SnapshotRow.source_snapshot_id`, `cik_text`.
- Produces, with every signature kept:
  - **The deciles:** `deciles_for_universe(conn, universe.mains, refresh_id)`.
  - **The calibration** counts the main tickers and their snapshots, those with no
    `source_snapshot_id`.
  - **The peers:** each symbol of FMP's list is read as `main_ticker(conn, peer)`; one equal to
    the company's own main ticker is dropped; a company counts at its first place and once.
    The universe the peers and the industry's companies are read from is the main tickers'.
  - **The statistics** of the Screen's groups read the rows of main tickers. The row's payload
    gains no key: `screen_rows` hands the statistics the rows it counts.
  - **The results check:** a filing's company is the one of its symbol, else the one whose
    `tickers.cik` is `cik_text` of the filing's `cik`; a filing that names neither is passed
    over as today. A candidate is written under the company's main ticker, one a filing; the
    probes and the scoped refresh name main tickers.

- [ ] **Step 1: Write the failing tests,** on `fixture_classes`
  - `tests/refresh/test_run_full.py`: the stored deciles after a full refresh with `ACME.B`
    linked equal those of a full refresh of `fixture_universe` alone; the calibration's total
    is 5.
  - `tests/refresh/test_peers.py`: with KRON's stored peers `["ACME.B", "ACME", "AXLE"]`,
    `peer_figures(conn, "KRON", ...)` holds ACME once and AXLE; with ACME's stored peers
    `["ACME.B", "KRON"]` it holds KRON alone.
  - `tests/web/test_statistics.py` and `test_groups.py`: a group that holds a company with a
    linked ticker counts it once, and its medians are those of the group without the linked
    row.
  - `tests/schedule/test_results_rules.py`: filings rows for `ACME.B` and for `ACME` with one
    `acceptedDate` give one candidate, `ACME`; a row whose symbol is on no row of `tickers` and
    whose `cik` is `"0000001001"` gives `ACME`; a row whose symbol and CIK name no company
    gives none.
  - `tests/schedule/test_results_check.py`: a confirmed candidate starts one scoped refresh
    whose items hold `ACME` and `ACME.B`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/refresh/test_run_full.py tests/refresh/test_peers.py tests/web/test_statistics.py tests/web/test_groups.py tests/schedule`
Expected: FAIL.

- [ ] **Step 3: Implement,** and write in `docs/method.md` where it states the deciles, the
  peers and the calibration that each counts a company once; the 1.11 row gains this task's
  sentence, which says a peer set can change by it. The Methodology page says the same.

- [ ] **Step 4: Run the full check, then commit**

```bash
git add -A
git commit -m "Count a company once among the deciles, the peers, the group statistics, the calibration and the results check."
```

---

### Task 8: The routes and the page

**Files:**
- Modify: the route modules of `src/fairband/web/` named below; `src/fairband/web/app.py`
  (`GET /api/companies/{symbol}`, `screen_rows`); `src/fairband/policy/settings.py:461`;
  `src/fairband/web/static/company.js` (the head)
- Test: `tests/web/test_share_classes.py` (new), `tests/web/test_company_page.py`,
  `tests/web/test_settings_api.py`, `tests/policy/test_settings.py`

**Interfaces:**
- Consumes: `main_ticker`, `company_tickers`, `same_company`; `copy_snapshot`, `copy_review`.
- Produces:
  - **A route that acts on the company** resolves its `{symbol}` with `main_ticker` before
    anything else, and its answer names the main ticker:

    | Module | Routes under `/api/companies/{symbol}` |
    |---|---|
    | `agents_api.py` | `notes`, `findings`, `kill-criteria`, `news-items`, `ledger` |
    | `moat_api.py` | `moat` |
    | `guidance_api.py` | `guidance` |
    | `reviews_api.py` | `overrides`, `review`, `reviews`, `reviews/latest`, `secondary`, `derivations` |
    | `sensitivity_api.py` | `sensitivities` |
    | `reports_api.py` | `financials`, `quarters`, `financial-tables`, `estimates`, `peers`, `reports` |
    | `research_api.py` | `research` |
    | `filings_api.py` | `filings`, `filing-report`, `filing-report/search` |
    | `company_api.py` | `page/research` |

  - **A route that answers for the ticker named** does not change: `GET
    /api/companies/{symbol}`, `price-history`, `multiples-history`, `band-history`, `logo`, the
    other `page/` routes, `/api/vendor/{kind}/{symbol}` and the watchlists' routes.
  - `GET /api/companies/{symbol}` gains `mainTicker`, the company's main ticker, and
    `otherTickers`, the company's other tickers that have a row on the Screen, the main ticker
    first.
  - A test that a record is the company's, in a route, holds on `same_company`:
    `agents_api.py:484` (`_require_report`), `reports_api.py:569`, `reviews_api.py:1051`,
    `company_api.py:691`.
  - The page: the company page's head shows "Also listed as" and each ticker of `otherTickers`
    as a link to `#company/<ticker>`, in the head's small type and with no new colour; nothing
    where the list is empty. The drawer gains nothing.

- [ ] **Step 1: Write the failing tests** in `tests/web/test_share_classes.py`. A fixture on
  the web tests' database: `AAPL` and a second ticker `AAPL.B` placed under one CIK, `AAPL.B`
  admitted by the universe, linked by `rule_classes`, with a stored quote of its own and its
  copy written by `copy_snapshot`.

```python
ONE = ("value", "buyLevel", "fairLow", "fairHigh", "trimLevel", "moat")  # the row's own names


def rows(client) -> tuple[dict, dict]:
    by_symbol = {r["symbol"]: r for r in client.get("/api/screen").json()["rows"]}
    return by_symbol["AAPL"], by_symbol["AAPL.B"]


def test_two_tickers_of_a_company_show_one_value_and_two_prices(client) -> None:
    main, linked = rows(client)
    assert all(main[key] == linked[key] for key in ONE)
    assert main["price"] != linked["price"]
    assert linked["priceToValue"] == pytest.approx(linked["price"] / linked["value"])


def test_an_act_on_the_linked_ticker_acts_on_the_company(client) -> None:
    made = client.post("/api/companies/AAPL.B/overrides", json=OVERRIDE)
    assert made.status_code == 201 and made.json()["symbol"] == "AAPL"
    main, linked = rows(client)
    assert main["reviewedValue"] is not None and main["reviewedValue"] == linked["reviewedValue"]
    listed = client.get("/api/companies/AAPL.B/overrides").json()
    assert [o["id"] for o in listed["overrides"]] == [made.json()["id"]]
    # the override dropped under AAPL: neither row shows a reviewed value
    # PUT /api/companies/AAPL.B/moat: both rows show the class
    # POST /api/companies/AAPL.B/review: both rows show one reviewed value


def test_the_company_read_names_the_other_tickers(client) -> None:
    linked = client.get("/api/companies/AAPL.B").json()
    assert (linked["mainTicker"], linked["otherTickers"]) == ("AAPL", ["AAPL"])
    assert linked["symbol"] == "AAPL.B"  # the ticker's own record and price
    assert client.get("/api/companies/AAPL").json()["otherTickers"] == ["AAPL.B"]
    assert client.get("/api/companies/AAL").json()["otherTickers"] == []
```

  Write each key and each body with the names the route gives today; the three comment lines
  are three assertions of the same form. A request for research from `AAPL.B`'s row posts an
  item whose symbol is `AAPL`. `GET /api/companies/AAPL.B/price-history` answers with
  `AAPL.B`'s closes. A report of `AAPL` opens under `/api/companies/AAPL.B/page/research`, and
  a report of `AAL` asked under `AAPL.B` is refused as it is today under `AAPL`.
  In `tests/web/test_company_page.py`, through the file's node driver: the head of `AAPL.B`'s
  page holds the text "Also listed as" and a link to `#company/AAPL`; the head of `AAL`'s holds
  neither.
  In `tests/policy/test_settings.py`: the sentence of `universe.manual_exclusions` is the one
  of Global Constraints.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_share_classes.py tests/web/test_company_page.py tests/policy/test_settings.py`
Expected: FAIL.

- [ ] **Step 3: Implement.**

- [ ] **Step 4: Look at the page in a headless browser,** on a scratch store with
  `--no-schedule`, in both themes and with the scrollbars shown: the Screen with the two rows,
  each drawer, each company page's head and its Research tab. The brand book's rules hold: no
  cite, no chip, no motion.

- [ ] **Step 5: Run the full check, then commit**

```bash
git add -A
git commit -m "Act on the company from any of its tickers in the routes, and name a company's other tickers in the head of its page."
```

---

### Task 9: The agents

**Files:**
- Modify: `src/fairband/mcp/server.py` (`company`, the tools' descriptions);
  `src/fairband/reports/refs.py` (`:785`, `:815` to `:1256`); `src/fairband/reports/check.py`
  (`:535`, `:565`, `:594`); `playbook/fairband-research/SKILL.md`
- Test: `tests/mcp/test_server.py`, `tests/reports/test_refs.py`, `tests/reports/test_check.py`,
  `tests/test_playbook.py`

**Interfaces:**
- Consumes: Task 8's routes; `same_company`.
- Produces:
  - Every tool takes any ticker of a company: Task 8's routes resolve it. The `company` tool
    reads the answer's `mainTicker` and, where it is another ticker, reads again under it; its
    answer holds `mainTicker` and `otherTickers`. `price_history` and `multiples_history`
    answer for the ticker named.
  - The `company` tool's description gains: "A company can have several tickers: the answer is
    its main ticker's (`mainTicker`), whichever you name, and `otherTickers` lists the others."
  - Every test of `reports/refs.py` and `reports/check.py` that a record, a reference or a
    snapshot is the company's holds on `same_company`. A reference to a record written under
    an earlier main ticker of the company resolves and passes; one to another company's is
    refused as today.
  - The playbook, after the line that names the `company` tool: "A company can have several
    tickers. The tools answer under its main ticker, whichever of its tickers you name."

- [ ] **Step 1: Write the failing tests**
  - `tests/mcp/test_server.py`: `company("AAPL.B")` answers with the symbol `AAPL`, the
    `mainTicker` `AAPL` and `otherTickers` `["AAPL.B"]`; `note_add("AAPL.B", ...)` writes a note
    that `notes("AAPL")` lists; `price_history("AAPL.B")` holds `AAPL.B`'s closes;
    `inbox_post("AAPL.B", ...)` posts an item whose symbol is `AAPL`.
  - `tests/reports/test_refs.py` and `test_check.py`: a report submitted under `AAPL.B` is
    stored under `AAPL` with the next revision of the company; a report of `AAPL` whose
    references name a snapshot and an override written under `OLDA`, an earlier main ticker of
    the same company, passes the check; the same references in a report of `AAL` are refused
    with the refusal they have today.
  - `tests/test_playbook.py`: the playbook holds the sentence above.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/mcp tests/reports tests/test_playbook.py`
Expected: FAIL.

- [ ] **Step 3: Implement, run the full check, then commit**

```bash
git add -A
git commit -m "Let every MCP tool take any ticker of a company and check a report's references by the company."
```

---

### Task 10: The store's shape, the documents and the acceptance

**Files:**
- Modify: `tests/refresh/test_run_revalue.py`; `README.md`; `docs/backlog.md`; `docs/method.md`
  (4.9 and 14); `src/fairband/web/static/methodology.html`;
  `docs/superpowers/specs/2026-12-02-share-classes-design.md`
- Test: `tests/refresh/test_run_revalue.py`; the full check

- [ ] **Step 1: Write the test of the founder's case** (section 7: "the migration, on a store
  with records under a ticker the latest universe lacks"). A store at schema 013: `OLDA` left
  the latest universe and holds a held review, an applied override, two reports and a watchlist
  entry; the moat file names `OLDA` Wide and has no `NEWA`; `NEWA`, with OLDA's CIK and
  statements, is in the latest universe and its newest snapshot is refused `no moat class`; a
  second pair, `PAIR` and `PAIR.C`, share a CIK and are both in the latest universe, `PAIR`
  valued. The store is built as Task 2's migration tests build one; `watchlist_symbols` reads
  the entries of the one list. After `migrate` and a revalue of every company:

```python
assert main_ticker(conn, "OLDA") == "NEWA"
new = latest_snapshot(conn, "NEWA")
assert new.refusal is None and new.value is not None
assert moat_row(conn, "NEWA").moat == "Wide"
assert held_row(conn, "NEWA").review_id == held_before.review_id
assert latest_report(conn, "NEWA").revision == 2
assert [c.symbol for c in latest_companies(conn)] == ["NEWA", "PAIR"]  # PAIR.C is hidden
assert watchlist_symbols(conn) == ["OLDA"]                             # a list holds tickers
assert latest_snapshot(conn, "PAIR.C").refresh_id < revalue_id        # not valued again
```

- [ ] **Step 2: Run it and see it pass,** or repair what it finds in the task that owns it.

- [ ] **Step 3: Write the documents.**
  - `docs/method.md`: 4.9, a company's class and the lookup's order; section 14, the records
    are a company's and an agent's tools answer under the main ticker. Read the whole document
    against the code once more.
  - The Methodology page: the same; its examples' figures are read again in Step 5.
  - `README.md`, in the paragraph on the universe, one sentence in ordinary engineering
    language: "A company with several equal share classes, such as GOOG and GOOGL, has one row
    per ticker and a single value."
  - `docs/backlog.md`: this work as done under the next free B number; B-143's line no longer
    says FOX and FOXA each have two rows; new rows for what the design leaves out: a class
    with other rights a share (a ratio), a reused ticker against a changed CIK, and the
    far-price warning.
  - The design's decision log: one paragraph "The build" that states the ten rulings at the
    head of this plan and anything the build decided otherwise; 5.1, 5.7 and 5.13 are corrected
    where they say other than what was built.

- [ ] **Step 4: Run the full check, then commit**

```bash
git add -A
git commit -m "Test the migration on a company whose ticker changed, and state share classes in the method, the README and the backlog."
```

- [ ] **Step 5: The acceptance with the founder (section 7).** Each step that calls a vendor
  needs his word. Every wait has a time limit, and each report gives exact numbers, the
  conclusion first.
  1. Copy the live database with SQLite's backup API, the source opened `mode=ro`, into a
     scratch folder. Limit: 20 minutes.
  2. **Two revalues of the one copy.** First the old code, exported with
     `git archive --output=<scratch>/old-src.tar main src` and run with its `src` first on
     `sys.path`, at schema 013. Then the new code: `migrate`, then a revalue. Limit: 15 minutes
     each. Compare the two refreshes' snapshots company by company. List every value that moves
     with its reason: GOOGL, now valued, and a company whose peer set lost one of SONN, BIPI,
     CIG.C and PBR.A. Any other move stops the acceptance.
  3. On the copy after step 2, through a scratch server on port 8499 with `--no-schedule`:
     GOOGL reads Wide, has a value, holds $337.38 and shows report 61;
     `#company/GOOGL/research` opens it; SONN, BIPI, CIG.C and PBR.A have no row. Read the
     Methodology page's examples against this revalue and correct a figure that moved.
  4. **A full refresh of the copy, on his word:** about 45,000 calls. Limit: 60 minutes. Then:
     GOOG and GOOGL are two rows with one value and two prices, and GOOGL is the main ticker;
     the linked tickers are read against the trial's twenty; no warrant, preferred share, note
     or unit has a row; SONN, BIPI, CIG.C and PBR.A have none. Report the `classes` stage's
     calls and seconds.
  5. His own look at the Screen and at the two company pages.
  6. Write the figures into the design's decision log as the readout, and into the memory
     note. Commit the documents with the short check.

- [ ] **Step 6: Going live (5.14), each on his word.** Merge; restart with
  `systemctl --user restart fairband.service`, which runs migration 014; a revalue of every
  company; a full refresh, then or at the weekly time; the push. Delete the worktree, the
  branch and the scratch folders after the push.

---

## What this plan leaves out

- A class with other rights a share and a ratio between classes (the design's non-goals).
- The warning for a linked row whose price is far from the main ticker's (5.12).
- Fewer calls for a linked ticker: it is fetched in full, the founder's ruling of 2026-12-02.
