# Listed-only companies: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Banks, insurers, other financial companies and REITs get a Screen row and a company
page, with no phase, no value and no Quality rank, and no present company's figures move.

**Architecture:** A company's row of the universe names the method that values it: `mechanical`
or none. A company that is admitted and names none is listed only. The four readers that rank the
population take the mechanical companies alone, the engine refuses a listed-only company first of
all, and the server refuses every write of its research records.

**Tech stack:** Python 3.13, uv, SQLite, FastAPI, the page's plain JavaScript tested in node.

**Spec:** `docs/superpowers/specs/2026-12-30-listed-only-companies-design.md`. Read it whole
before any task. Where this plan and the spec disagree, the spec wins and the plan is corrected.

## Global constraints

- No valuation of a present row moves. The method stays `fairband-mechanical/1.11` and the
  Quality version `fairband-quality/2`. The policy becomes `fairband-policy-v21`. The schema
  goes to 019 and no further.
- `docs/method.md` and the Methodology page change in the same commit as the engine, the
  universe rule or a policy value (`CLAUDE.md`). Each task below names its lines.
- The new row of `docs/method.md` 11 starts with `| policy v21, method 1.11 |`. It must not
  start with `| 1.`: eight tests of `tests/test_method_doc.py` read the last `| 1.` row.
- The names, used by every task: `MECHANICAL = "mechanical"` (`fairband.engine.types`),
  `NO_METHOD = "no method for this industry"` (`fairband.engine.route`), `valued_by`,
  `listed_only`, the page's field `listedOnly`, the calibration's key `listed_only`.
- A company is listed only when its row is admitted and names no method:
  `eligible and valued_by is None`. An excluded row and a ticker with no row are mechanical, as
  today.
- Nothing is added to a page but the words "Listed only" in the run's details menu. Page text is
  written for equity investors. No red and no green.
- Every file a test reads as text is read with `encoding="utf-8"`.
- The live store is read only. A server on a copy runs with `--no-schedule`. No key is printed,
  copied or stored.
- No merge, no push, no restart of `fairband.service`, no live revalue and no live refresh
  without the founder's word.
- Each commit: one imperative sentence, the `Co-Authored-By` line of the model that wrote it,
  and before it the full check of `CLAUDE.md`, run so a failure shows (`set -o pipefail`, no
  pipe on the lint steps). A commit of documents alone runs the short check.
- Every dispatched subagent runs on Opus at xhigh effort.

## Review focus

1. **A company that turns listed only.** A mechanical company with an applied override, a held
   review and a Quality row, whose industry FMP moves to a listed-only one: its new snapshot is
   the refusal, no review follows it, its row shows no reviewed value, its records stay on file
   and the ranking deletes its Quality row. Pinned in Task 3.
2. **A listed-only company whose fetch failed.** Its row reads "data fetch failed: ...", its item
   reads `failed`, and the calibration counts it among the refusals and not under `listed_only`.
   Pinned in Task 3.
3. **A migrated store before its first full refresh.** Every admitted row names `mechanical`. A
   row excluded for its industry (JPM today) is not listed only: a scoped refresh values it as
   today and no write is refused. Pinned in Tasks 1 and 4.
4. **A linked ticker of a listed-only company.** Its row carries its main ticker's method, its
   copy carries the refusal at its own price, and a write through it is refused. Pinned in Tasks
   1, 3 and 4.
5. **A listed-only foreign filer.** The refusal carries the reporting currency, so the Estimates
   tab does not read yen as dollars. Pinned in Task 3.

---

### Task 1: Policy v21 and the method's name on the universe row

**Files:**
- Create: `src/fairband/policy/fairband-policy-v21.toml`,
  `src/fairband/store/migrations/019_valued_by.sql`
- Modify: `src/fairband/policy/__init__.py` (`_POLICY_FILE`, `UniversePolicy`, `_universe`),
  `src/fairband/engine/types.py`, `src/fairband/store/companies.py`,
  `src/fairband/refresh/universe.py`, `docs/method.md` (the head, section 1, section 11),
  `docs/method-overview.md` (lines 16 to 17 and its version line),
  `src/fairband/web/static/methodology.html` (lines 84 to 94)
- Test: `tests/policy/test_policy.py`, `tests/store/test_db.py`, `tests/store/test_companies.py`,
  `tests/refresh/test_universe.py`, `tests/refresh/fixture_universe.py`,
  `tests/test_method_doc.py`, `tests/web/test_methodology.py`, and each test file that names
  `fairband-policy-v20`

**Interfaces:**
- Produces, in `fairband.engine.types`: `MECHANICAL: Final = "mechanical"`.
- Produces, in `fairband.policy`: `UniversePolicy.listed_only_industries: tuple[str, ...]`, the
  field after `excluded_industries`.
- Produces, in `fairband.store.companies`:
  - `CompanyRow.valued_by: str | None = MECHANICAL`, the last field, so no present constructor
    changes;
  - `CompanyRow.listed_only`, a property: `self.eligible and self.valued_by is None`;
  - `latest_companies(conn, eligible_only=True, mains_only=False, mechanical_only=False)`: with
    `mechanical_only` the rows whose `valued_by` is `mechanical`.
- Produces, in `fairband.refresh.universe`: `UniverseResult.mechanical_mains: tuple[str, ...]`,
  the main tickers of the mechanical companies in `mains`' order. The listed-only companies are
  the main tickers of `mains` that it leaves out.

- [ ] **Step 1: Write the failing tests.**

In `tests/policy/test_policy.py`:

```python
def test_v21_splits_the_industries(policy: Policy) -> None:
    universe = policy.universe
    assert policy.version == "fairband-policy-v21"
    assert universe.excluded_industries == ("Shell Companies",)
    assert len(universe.listed_only_industries) == 26
    for name in ("Banks", "Insurance - Life", "REIT - Mortgage", "Asset Management"):
        assert name in universe.listed_only_industries
    assert "Shell Companies" not in universe.listed_only_industries
```

In `tests/refresh/test_universe.py`, with the file's `listing`, `build` and `rows_of` helpers:

- `test_a_listed_only_industry_is_admitted_with_no_method`: a listing `JPM` of
  `Banks - Diversified`. Its row: `eligible`, `exclusion_reason is None`, `valued_by is None`,
  `listed_only`, a cap band. The result: `JPM` in `admitted` and `mains`, not in
  `mechanical_mains`, and `excluded["industry"] == 0`.
- `test_a_shell_company_is_excluded`: reason `industry: Shell Companies`, not `eligible`, not
  `listed_only`, `excluded["industry"] == 1`.
- Rewrite `test_the_six_financial_industries_are_excluded` as
  `test_the_six_financial_industries_are_listed_only`, and
  `test_industry_excluded_whatever_its_case_and_dashes` for the listed-only match (`Banks—Regional`
  listed only, `Banking Software` mechanical).
- `test_the_admission_list_admits_a_symbol_from_an_excluded_industry`: the row's `valued_by` is
  `"mechanical"` and the symbol is in `mechanical_mains`.
- `test_a_symbol_on_both_lists_is_excluded`: unchanged, and it still passes.
- `test_a_linked_ticker_takes_its_main_ticker_s_method`: a listed-only company with a main and a
  linked ticker (the file's share-class fixtures): both rows `listed_only`, and the company is
  once in `mains`.

In `tests/store/test_db.py`, in the manner of `test_migration_018_adds_the_two_tables`:
`test_migration_019_names_the_method_on_every_admitted_row`: a store at 018 with one admitted and
one excluded row takes `019_valued_by.sql`; the admitted row reads `mechanical`, the excluded one
`NULL`. Add `"019_valued_by.sql"` to the file's list of migrations.

In `tests/store/test_companies.py`: `test_latest_companies_mechanical_only` (a mechanical and a
listed-only admitted row: the flag leaves the second out, with and without `mains_only`), and
`test_an_excluded_row_is_not_listed_only`.

In `tests/test_method_doc.py`: `test_policy_v18_drops_three_values` reads `fairband-policy-v21`,
"Policies v1 to v20 stay in the package unchanged" and "loads v21 only"; the `method-overview.md`
check reads v21. Add `test_the_method_states_the_listed_only_rule`: section 1 holds
`listed_only_industries`, "listed only" and `valued_by`, and section 11 holds a row that starts
`| policy v21, method 1.11 |`.

- [ ] **Step 2: Run them and see them fail.**

Run: `uv run pytest -q tests/policy/test_policy.py tests/refresh/test_universe.py tests/store/test_db.py tests/store/test_companies.py tests/test_method_doc.py`
Expected: FAIL, the policy still reads `fairband-policy-v20`.

- [ ] **Step 3: Write `fairband-policy-v21.toml`** as a copy of v20 with `version`,
  `excluded_industries = ["Shell Companies"]` and `listed_only_industries`, the other 26 entries
  of v20's list in v20's order. Rewrite the two comments over the lists: the first list is
  excluded outright (design.md 2), the second is admitted and listed with no value (spec
  2026-12-30, 5.1). Point `_POLICY_FILE` at it and load the new field.

- [ ] **Step 4: Write the migration.**

```sql
-- The method that values a company (spec 2026-12-30 listed-only companies, 5.2): 'mechanical',
-- or NULL. An admitted row with NULL is listed only. Every row admitted before this names
-- 'mechanical'; an excluded row names none.
ALTER TABLE companies ADD COLUMN valued_by TEXT;
UPDATE companies SET valued_by = 'mechanical' WHERE eligible;
```

- [ ] **Step 5: Change the store and the universe.**
  - `store/companies.py`: the field, the property, `insert_companies`, `_company`, and
    `mechanical_only` in `latest_companies` (`AND c.valued_by = 'mechanical'`).
  - `refresh/universe.py`: `_exclusion` reads `excluded_industries` as today. A new
    `_valued_by(row: ScreenerRow, universe: UniversePolicy) -> str | None` gives `MECHANICAL` for
    a symbol of `manual_admissions` or an industry off `listed_only_industries`, else `None`, by
    `_excluded_industry`'s match. `record_universe` writes the main ticker's answer on every
    admitted ticker of its company, `None` on every excluded row, and fills
    `UniverseResult.mechanical_mains`. The log line `manual admission: ...` stays.

- [ ] **Step 6: Change the documents.**
  - `docs/method.md`: the head's policy version and file; section 1, rule 4 as the spec's 5.2
    (the two lists, listed only, `valued_by`, the manual lists' meaning, a company's tickers
    carry its main ticker's method); the sentence on the packaged policies; section 11's new
    row, after the last row: listed-only companies, policy v21 splits the list, no value moves.
  - `docs/method-overview.md` 16 to 17: they are listed without a value.
  - `methodology.html` 84 to 94: "Banks, insurers, property trusts and similar financial
    companies are listed without a value, because they need methods of their own." No sentence
    over 25 words (`test_prose_sentences_are_short`).
  - Every other test file that names `fairband-policy-v20` reads v21.
  - `tests/refresh/fixture_universe.py`: its bank, insurer and REIT listings become admitted rows
    with no method. Until Tasks 2 and 3 the run still ranks and values them as any company, so
    the run's tests (`tests/refresh/test_run_full.py` and its `CALIBRATION`) change here only as
    far as the full check needs, and again in those tasks.

- [ ] **Step 7: Run the full check.** Expected: PASS.

- [ ] **Step 8: Commit.** "Admit the listed-only industries to the universe with no method named,
  under policy v21 and migration 019."

---

### Task 2: The four readers of the population

**Files:**
- Modify: `src/fairband/refresh/run.py` (`_full`), `src/fairband/refresh/peers.py:83`,
  `src/fairband/refresh/quality.py:105`, `scripts/build_moat_table.py:83`, `docs/method.md`
  (3.3, 4.9a, 5a.4, 17)
- Test: `tests/refresh/test_run_full.py`, `tests/refresh/test_peers.py`,
  `tests/refresh/test_quality_run.py`, `tests/policy/test_moat_script.py`,
  `tests/test_method_doc.py`

**Interfaces:**
- Consumes: `latest_companies(..., mechanical_only=True)`, `UniverseResult.mechanical_mains`
  (Task 1).
- Produces: nothing new. `calibration` still takes `universe.mains`; Task 3 changes its counts.

- [ ] **Step 1: Write the failing tests.**
  - `tests/refresh/test_run_full.py`,
    `test_the_deciles_leave_out_a_listed_only_company`: the fixture universe with one more
    listing of `Banks - Regional` whose statements would rank. The saved deciles equal those of
    the run without it, and the `deciles` stage counts the mechanical main tickers.
  - `tests/refresh/test_peers.py`: `test_a_listed_only_company_is_no_fmp_peer` and
    `test_the_industry_fallback_does_not_read_a_listed_only_company` (a mechanical company of
    `Financial - Credit Services` beside a listed-only one of the same industry that classifies
    Mature Stable: the fallback does not take it).
  - `tests/refresh/test_quality_run.py`: `test_the_ranking_leaves_out_a_listed_only_company` (it
    is not in the ranking's universe and the mechanical companies' ranks equal those without it)
    and `test_the_ranking_deletes_the_row_of_a_company_that_turned_listed_only`.
  - `tests/policy/test_moat_script.py`: `test_read_facts_leaves_out_a_listed_only_company`.
  - `tests/test_method_doc.py`: `test_the_method_names_the_mechanical_population`: 3.3, 5a.4, 17
    and 4.9a each say that the reader takes the mechanical companies alone.

- [ ] **Step 2: Run them and see them fail.**

- [ ] **Step 3: Change the four readers.** `_full` ranks the deciles over
  `universe.mechanical_mains`. The other three pass `mechanical_only=True`.

- [ ] **Step 4: Change `docs/method.md`** 3.3, 4.9a, 5a.4 and 17: the population is the
  mechanical companies; a listed-only company is no peer and has no Quality row.

- [ ] **Step 5: Run the full check.** Expected: PASS.

- [ ] **Step 6: Commit.** "Rank the deciles, the peers, the Quality rank and the moat table's
  draft over the mechanical companies alone."

---

### Task 3: The engine's refusal, the value stage and the calibration

**Files:**
- Modify: `src/fairband/engine/route.py` (`CompanyInputs`, `value_company`),
  `src/fairband/refresh/inputs.py:234`, `src/fairband/refresh/run.py` (`_value_symbol`,
  `_value_stage`, `calibration`), `src/fairband/__main__.py` (`_calibration_lines`),
  `docs/method.md` (3, 9, 10)
- Test: `tests/engine/test_route.py`, `tests/refresh/test_inputs.py`,
  `tests/refresh/test_run_full.py`, `tests/refresh/test_run_revalue.py`,
  `tests/refresh/test_reviews_follow.py`, `tests/test_method_doc.py`

**Interfaces:**
- Consumes: `MECHANICAL`, `CompanyRow.listed_only` (Task 1).
- Produces, in `fairband.engine.route`: `NO_METHOD = "no method for this industry"` and
  `CompanyInputs.valued_by: str | None = MECHANICAL`, among the fields with a default.
- Produces, in the calibration's dict: `"listed_only": int`.

- [ ] **Step 1: Write the failing tests.**

In `tests/engine/test_route.py`, beside `test_refuses_without_deciles`:

```python
def test_no_method_refuses_first_of_all(mg_inputs: CompanyInputs, policy: Policy) -> None:
    result = value_company(replace(mg_inputs, valued_by=None), None, policy, TODAY)
    assert result.refusal == NO_METHOD
    assert result.value is None and result.phase.phase is None
```

- `test_no_method_outranks_an_assembly_refusal_and_any_override`: inputs with a `refusal` of
  their own, deciles given and a `phase` override: the refusal is `NO_METHOD` and the phase is
  none.
- `test_a_no_method_refusal_carries_the_price_facts_and_the_currency`: on the file's SEK inputs
  (`in_sek`), `intermediates["currency"] == "SEK"`, `intermediates["price_facts"]` holds the
  52-week high, and `"multiples"` is not a key.

In `tests/refresh/test_inputs.py`: `test_a_listed_only_company_s_inputs_name_no_method`, and
`test_an_excluded_row_and_a_ticker_with_no_row_are_mechanical`.

In `tests/refresh/test_run_full.py`, on the fixture universe with a bank listing:
- `test_a_listed_only_company_is_refused_by_design`: its snapshot's refusal is `NO_METHOD`, its
  phase none, its item `valued`, no row of `quality` holds it, and the calibration reads
  `listed_only == 1` while `sum(phases) == total` and `valued + sum(refused) == total` hold.
- `test_a_listed_only_company_whose_assembly_raises_reads_no_method`: `build_inputs` patched to
  raise for it. The snapshot's refusal is `NO_METHOD`, the item `valued`, and one warning names
  the company and the fault.
- `test_a_listed_only_company_whose_fetch_failed_reads_the_failure` (review focus 2).
- `test_a_linked_ticker_of_a_listed_only_company_gets_its_copy` (review focus 4).
- `test_cli_full_refresh_prints_calibration`: one more line, `listed only: 1`.

In `tests/refresh/test_run_revalue.py`: `test_a_revalue_refuses_a_listed_only_company_again`.

In `tests/refresh/test_reviews_follow.py`,
`test_a_company_that_turns_listed_only_shows_no_review` (review focus 1): a company with an
applied override and a held review whose universe row turns listed only. After a revalue its
snapshot carries no review, the override and the review rows are still on file, and no
`SYSTEM` drop was written.

In `tests/test_method_doc.py`: section 9 holds the row `| no method for this industry |`.

- [ ] **Step 2: Run them and see them fail.**

- [ ] **Step 3: The engine.** In `value_company`, as the first statement after `judged` is set
  and above the deciles' check:

```python
    if inputs.valued_by is None:
        return _refuse(inputs, policy, today, Refused(NO_METHOD), None, None, judged)
```

- [ ] **Step 4: Assembly.** `build_inputs` passes
  `valued_by=None if company is not None and company.listed_only else MECHANICAL`.

- [ ] **Step 5: The value stage.**
  - `_value_symbol`: where `inputs.valued_by is None` it reads and writes no Quality record and
    calls no `follow_snapshot`. Everything else is as for any company.
  - `_value_stage`: where `_value_symbol` raises for a main ticker whose `latest_company` is
    listed only, a new method `_list_only(conn, refresh_id, main, reason)` writes, in one
    transaction, `refusal_result(main, NO_METHOD, policy, today, price=, price_date=)` from
    `latest_price`, its copies (`copy_snapshot(..., log=False)`) and the items `valued`, after
    `logger.warning("%s: listed only, assembly failed: %s", main, reason)`. The company counts
    as valued. Every other company fails as today.

- [ ] **Step 6: The calibration.** A snapshot whose refusal is `NO_METHOD` counts under
  `listed_only` and in no other count: `total` is `len(admitted)` less them, and `valued`,
  `refused`, `phases`, `flagged` and `flags` skip them. `universe.admitted` stays
  `len(admitted)`. `_calibration_lines` prints `listed only: <n>` where n is above zero. A
  stored calibration without the key reads as zero.

- [ ] **Step 7: Change `docs/method.md`.** Section 9: the new row, "the engine, first of all, for
  a company whose row names no method (section 1)". Section 3: the classifier does not run for
  it. Section 10: every kind of refresh refuses it the same way, it has no Quality record and no
  review, and the calibration counts it apart. Do not change the paragraph "A company counts
  once": `test_method_1_11_counts_a_company_once` pins it.

- [ ] **Step 8: Run the full check.** Expected: PASS.

- [ ] **Step 9: Commit.** "Refuse a listed-only company in the engine first of all, write it no
  Quality record and no review, and count it apart in the calibration."

---

### Task 4: Research is closed

**Files:**
- Create: `src/fairband/web/listed_only.py`, `tests/web/test_listed_only_writes.py`
- Modify: `src/fairband/web/agents_api.py`, `guidance_api.py`, `reviews_api.py`, `moat_api.py`,
  `valuation_api.py`, `reports_api.py`, `slides_api.py`, `sensitivity_api.py`, `docs/method.md`
  (section 1)
- Test: `tests/web/test_listed_only_writes.py`, `tests/web/test_share_classes.py`,
  `tests/mcp/test_server.py`

**Interfaces:**
- Consumes: `CompanyRow.listed_only`, `latest_company` (Task 1).
- Produces, in `fairband.web.listed_only`:

```python
LISTED_ONLY = "{symbol} is listed only: Fairband has no method for its industry"

def require_method(conn: sqlite3.Connection, company: str) -> None:
    """Raise HTTP 409 with ``LISTED_ONLY`` where ``company``, a main ticker, is listed only."""
```

  The sentence names the symbol in its exchange form (`exchange_symbol`).

- [ ] **Step 1: Write the failing tests** in `tests/web/test_listed_only_writes.py`. A fixture
  on the web tests' `db_path` sets `valued_by = NULL` on AAPL's universe row. One parametrized
  test, `test_a_research_write_is_refused`, over these eighteen calls, each with a body its
  route would otherwise take. It asserts the status 409, the detail
  `"AAPL is listed only: Fairband has no method for its industry"`, and that the ledger and the
  write's own table hold no new row:

  | Write | Route |
  |---|---|
  | work item | `POST /api/inbox` |
  | finding, kill criterion, news item | `agents_api.post_finding`, `post_kill_criterion`, `post_news_item` |
  | kill criterion's state | `PATCH /api/kill-criteria/{id}` |
  | guidance | `guidance_api.post_guidance` |
  | override, its drop | `reviews_api.post_override`, `delete_override` |
  | Review again | `reviews_api.review_again` |
  | secondary valuation | `reviews_api.post_secondary` |
  | moat class, the owner's return | `moat_api.put_moat`, `delete_moat` |
  | Save | `valuation_api.save_valuation` |
  | report, slides | `reports_api.submit`, `slides_api.submit` |
  | sensitivity grid | `sensitivity_api.post_sensitivity` |
  | Valuation tab's read and trial | `GET /page/valuation`, `POST /valuation/trial` |

  The rows by id (a kill criterion, an override, a report) are written while AAPL is mechanical,
  and the row turns listed only after.

  Also:
  - `test_the_open_writes_are_taken`: a note, a watchlist entry and a portfolio buy answer 200.
  - `test_derive_answers_for_a_listed_only_company`.
  - `test_an_excluded_row_refuses_nothing` (review focus 3): the row not `eligible`, `valued_by`
    `NULL`: an override's write is not answered 409.
  - In `tests/web/test_share_classes.py`,
    `test_a_write_through_a_linked_ticker_of_a_listed_only_company_is_refused` (review focus 4).
  - In `tests/mcp/test_server.py`, `test_a_listed_only_refusal_reaches_the_agent`: `override_add`
    answers `{"refused": <the sentence>, "status": 409}`.

- [ ] **Step 2: Run them and see them fail.**

- [ ] **Step 3: Write `require_method`** and call it in each route of the table, after the main
  ticker is known and before any write or vendor call: after `company_of` where the route calls
  it; after `main_ticker` in `put_moat`, `delete_moat`, `delete_override` and
  `reports_api.submit`; through the row's symbol in `move_kill_criterion`; before `_filed` in
  `slides_api.submit`, through the report's symbol; in `valuation_api.answered`, which the read
  and the trial share; and in `post_secondary` before the moat row's check.

- [ ] **Step 4: Change `docs/method.md`**, section 1: one paragraph. No research record is
  written for a listed-only company; the writes refused, the status, the sentence, the three
  writes that stay open.

- [ ] **Step 5: Run the full check.** Expected: PASS.

- [ ] **Step 6: Commit.** "Refuse every write of a listed-only company's research records with
  409 and one sentence."

---

### Task 5: The row, the detail and the counts by phase

**Files:**
- Modify: `src/fairband/web/rows.py` (`screen_row`, `placeholder_row`, `company_json`,
  `_named`), `src/fairband/web/static/methodology.html`, `docs/method.md` (section 10)
- Test: `tests/web/test_app.py`, `tests/web/test_rows.py`, `tests/web/test_groups.py`,
  `tests/web/test_statistics.py`, `tests/web/test_methodology.py`,
  `tests/support/page_answers.py`

**Interfaces:**
- Consumes: `CompanyRow.listed_only` (Task 1).
- Produces: `listedOnly: bool` on every Screen row, the placeholder's too, and in the detail's
  `company`. It is a plain field like `mechanicalPhase`, not a row key, so `COLUMNS` does not
  change. A row with no universe row reads `False`.

- [ ] **Step 1: Write the failing tests.**
  - `tests/web/test_app.py`: the three tests that compare whole dicts take the new field
    (`test_screen_rows_and_default_sort`, `test_screen_placeholder_row_not_yet_valued`,
    `test_company_detail`). Add `test_a_listed_only_row_says_so`: the row and the detail's
    `company` read `listedOnly` true, the row's phase, value and quality are none, and its
    `high52w` and `low52w` read the snapshot's price facts.
  - `tests/web/test_groups.py`,
    `test_the_phase_groups_leave_out_a_listed_only_company`: no group counts it, the
    `unclassified` group among them. `test_the_sector_groups_count_it_with_no_value`: its sector's
    `count` rises by one and its `valued` does not.
  - `tests/web/test_statistics.py`: the same pair for `statistics_rows`.
  - `tests/support/page_answers.py`: `DETAIL["company"]` gains `"listedOnly": False`.
  - `tests/web/test_methodology.py`: the universe paragraph holds "The counts on this page leave
    them out."

- [ ] **Step 2: Run them and see them fail.**

- [ ] **Step 3: Change `rows.py`.** The field in the three builders. In `_named`, for
  `by == "phase"` alone, the rows whose `listedOnly` is true are left out.

- [ ] **Step 4: Change the documents.** `methodology.html`: the sentence above, after Task 1's.
  `docs/method.md` 10: a new sentence after the paragraph "A company counts once", which stays
  as it is: the counts by phase leave a listed-only company out, and the groups by sector,
  industry and cap band count it as a row with no value.

- [ ] **Step 5: Run the full check.** Expected: PASS.

- [ ] **Step 6: Commit.** "Mark a listed-only row and leave it out of the counts by phase."

---

### Task 6: The page

**Files:**
- Modify: `src/fairband/web/static/app.js` (`sections`), `company.js` (`head`, `tabs`, `load`),
  `controls.js` (`detailsMenu`)
- Test: `tests/web/test_drawer_form.py`, `tests/web/test_company_page.py`,
  `tests/web/test_company_load.py`, `tests/web/test_app.py`

**Interfaces:**
- Consumes: `company.listedOnly` in the detail (Task 5), `listed_only` in the calibration
  (Task 3).
- Produces: `companyPage.tabs(symbol, tab, dataDate, listedOnly)`, the fourth argument optional.

- [ ] **Step 1: Write the failing tests**, each on `refused_detail()` with its refusal
  `"no method for this industry"` and `company.listedOnly` true.
  - `tests/web/test_drawer_form.py`,
    `test_a_listed_only_company_draws_no_request_research`: the refusal's paragraph is drawn
    where a refused row's is, the actions hold Company page alone, and the brief, the chart and
    the figures are drawn.
  - `tests/web/test_company_page.py`:
    `test_a_listed_only_head_draws_no_class_and_no_request` (no moat stamp, no chip, no control
    of the class, no Request research; Notes and the watchlists control are drawn) and
    `test_a_listed_only_company_has_four_tabs` (Overview, Financials, Estimates, Investor
    relations).
  - `tests/web/test_company_load.py`,
    `test_a_listed_only_company_s_valuation_hash_opens_the_overview`: the page asks no
    `/page/valuation`, and the hash ends `#company/JPM`. The same for `research`.
  - `tests/web/test_app.py`, beside `test_controls_js_one_line_status_and_details_menu`: the
    details menu draws "Listed only" with the count where `listed_only` is above zero, and no
    such row at zero or without the key.

- [ ] **Step 2: Run them and see them fail.**

- [ ] **Step 3: Change the three scripts.** One small function, `listedOnly(d)`, true where
  `d.company && d.company.listedOnly`, on `FairbandPage`. `sections` and `head` leave out their
  parts by it. `tabs` leaves out `research` and `valuation` by its fourth argument. In `load`,
  once the detail arrives for a listed-only company whose tab is one of the two,
  `P.show('company', symbol)` stands in for the tab's read.

- [ ] **Step 4: Run the full check.** Expected: PASS.

- [ ] **Step 5: Look at the page** in a headless browser on a scratch copy whose one bank's row
  is made listed only by hand: the Screen's row, the drawer, the head and the four tabs. This is
  a look, not a test; the real rows come in Task 8.

- [ ] **Step 6: Commit.** "Draw a listed-only company with no Request research, no moat class
  and four tabs."

---

### Task 7: The backlog

**Files:**
- Modify: `docs/backlog.md`

- [ ] **Step 1:** B-66's note says that these companies are listed with no value since this work
  and names the spec. Add, with the next free numbers, the spec's five backlog items (section
  6): the P/E columns of a listed-only row; BRK.A, a class that does not link; the Key statistics
  and FMP's statement form for a bank; a setting that switches the listing off; an agent's
  valuation of a financial company as a first form of B-66. Count the patches of the bundle in
  B-40 if Task 6 patched it.
- [ ] **Step 2:** `README.md` names no industry and needs no change. Confirm with
  `grep -n -i -E "bank|insur|REIT" README.md`: no line.
- [ ] **Step 3: Run the short check and commit.** "Move the listed-only companies' leftovers to
  the backlog."

---

### Task 8: Acceptance on a copy of the live store

The main session runs this task, not a subagent. Every wait has a time limit, and progress is
reported as exact numbers.

- [ ] **Step 1:** Read the age of the live store's last full refresh. Inside 20 hours, go on.
  Older, stop and ask the founder: step 3 would then call FMP for every company, about 46,000
  calls.
- [ ] **Step 2:** Copy the live store to a scratch directory with SQLite's backup, so the copy is
  whole. Start nothing on the live store.
- [ ] **Step 3:** From a checkout of `main`, run a full refresh on the copy (`fairband refresh`
  with no symbols, `FAIRBAND_DATA_DIR` set in a start script; the keys reached by a link,
  removed after). Save its universe, its deciles, each main ticker's newest snapshot
  (phase, route, value, the four levels, flags, refusal) and the Quality ranking with its five
  parts to a JSON file.
- [ ] **Step 4:** From the branch, run a full refresh on the same copy inside 24 hours of step
  3. Expected: about 11,000 new FMP calls. Save the same figures.
- [ ] **Step 5:** Compare. The deciles are equal. For every main ticker of step 3's universe
  every saved figure is equal. One difference stops the work: find its cause before anything
  else.
- [ ] **Step 6:** Count the listed-only rows by industry, the failed fetches among them, the
  companies whose assembly raised (the warnings of Task 3) and each stage's time.
- [ ] **Step 7:** Look at five pages in a headless browser on the copy, on a server started with
  `--no-schedule`: JPM, BRK.B, WELL, one insurer and MUFG. MUFG's Estimates read in yen.
- [ ] **Step 8:** Write the readout at the end of the spec, "Acceptance readout", with the
  counts. Commit with the short check: "Write the acceptance readout of the listed-only
  companies."

---

### Task 9: The review of the whole branch and going live

- [ ] **Step 1:** One reviewer on Opus at xhigh reads the whole branch against the spec and this
  plan's review focus. Correct what it finds, test first.
- [ ] **Step 2:** `grep -rn "read_text()" src tests scripts`: no call without an encoding.
- [ ] **Step 3:** Ask the founder's word, in one message, for: the push of the branch for the
  Windows CI, the merge, the restart of `fairband.service`, the revalue that follows it at once
  (policy v21; no FMP call), the full refresh that makes the rows (by hand, about 11,000 calls
  inside 24 hours of the last full refresh and about 57,000 outside it, or at its scheduled
  time), and the push to main.
- [ ] **Step 4:** After the live full refresh, read the live counts, add them to the readout,
  and say so to the founder.
