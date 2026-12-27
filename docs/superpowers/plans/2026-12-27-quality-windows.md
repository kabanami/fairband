# The Quality rank's windows: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this
> plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. The founder chose the way on
> 2026-12-27: Claude builds it in one session, with one independent review of the whole branch at
> the end.

**Goal:** The Quality rank reads the return on capital over the last three kept years and
Stability over the last five, as `fairband-quality/2`.

**Architecture:** The record keeps the last five kept years in place of ten, and its return on
capital reads the last three of them. `rank_population` reads the record as it does today, so
Stability and the limits follow the record's five years with no change of the ranking's code. A
stored row of version 1 is no row, so there is no migration: a revalue of every company writes the
new records and the first ranking of version 2.

**Tech stack:** Python 3.13, uv, SQLite, the page's plain JavaScript.

**Spec:** `docs/superpowers/specs/2026-12-27-quality-windows-design.md`

## Global constraints

- `docs/method.md` 17 and the Methodology page change in the same commit as the engine
  (`CLAUDE.md`).
- No valuation moves: the method stays `fairband-mechanical/1.11` and the policy v20.
- The cash conversion, the gross profitability, the share change and the debt cover do not change,
  nor the five reasons, the parts, their weights, the Screen's column, its tooltip or the guard.
- Page text is written for equity investors. No red and no green.
- Every file a test reads as text is read with `encoding="utf-8"`.
- The live store is read only. A server on a copy runs with `--no-schedule`. No key is printed,
  copied or stored; a copy reaches FMP only through a link to the keys file, removed after.
- No merge, no push, no restart of `fairband.service` and no live revalue without the founder's
  word.
- Each commit: one imperative sentence, the full check of `CLAUDE.md` before it, and the
  `Co-Authored-By` line of the model that wrote it.

## Review focus

1. A company with exactly five kept years: its return reads the last three, its Stability all
   five, and it keeps its rank's place in the population.
2. A company whose last three kept years sum to a capital at or below zero: the case word
   `above` or `below`, never an infinity, though its five years' capital sums above zero.
3. A store that holds version 1's rows after the restart: every read answers no row, the Screen
   shows a dash, a scoped refresh makes no ranking, and a revalue of every company makes the
   first.
4. The company page's block where the answer still carries `years`: no "short record" line at
   any count.
5. The Methodology page's example and `docs/method.md` 17.7 state the same figures.

Each is pinned by a test of Task 1.

---

### Task 1: Version 2 of the rank

**Files:**
- Modify: `src/fairband/engine/quality.py`, `src/fairband/refresh/quality.py` (docstring),
  `src/fairband/web/quality.py` (docstring), `src/fairband/web/static/company_overview.js`,
  `src/fairband/web/static/methodology.html`, `src/fairband/mcp/server.py` (only where a
  description states a window), `docs/method.md` (17.1, 17.2, 17.3, 17.6, 17.7).
- Test: `tests/engine/test_quality.py`, `tests/store/test_quality_store.py`,
  `tests/refresh/test_quality_run.py`, `tests/web/test_quality_block.py`,
  `tests/web/test_quality_api.py`, `tests/test_method_doc.py`, `tests/web/test_methodology.py`,
  and the shared stand-ins in `tests/support/`.

**Interfaces, in `engine/quality.py`:**
- `QUALITY_VERSION = "fairband-quality/2"`.
- `RETURN_YEARS = 3`: the kept years the return on capital reads.
- `_RECORD_YEARS = 5`: the kept years a record holds, at most.
- `read_company` keeps `kept[-_RECORD_YEARS:]`. `return_on_capital` and `capital_case` read the
  last `RETURN_YEARS` of them, and are `None` where the record holds fewer than `MIN_YEARS`.
- `Record`, `KeptYear`, `Rank` and `Ranking` keep their fields. `rank_population`, `reason` and
  `REASONS` do not change.

- [ ] **Step 1: Write the failing tests** in `tests/engine/test_quality.py`:
  - `test_the_return_on_capital_reads_the_last_three_kept_years`: five kept years, NOPAT 10 on
    capital 100 in the first two and NOPAT 30 on capital 100 in the last three; the record's
    return is 0.30.
  - `test_a_record_holds_the_last_five_kept_years`: ten kept years in; `len(record.years) == 5`,
    and they are the newest five, oldest first.
  - `test_four_kept_years_give_no_return_and_the_first_reason`.
  - `test_three_years_of_capital_at_or_below_zero_give_the_case_word`: the last three kept years
    sum to a capital at or below zero while the five sum above it; `capital_case` is `"above"`
    with a NOPAT sum above zero, `"below"` otherwise, and `return_on_capital` is `None`.
  - `test_the_years_above_the_hurdle_count_out_of_five`: through `rank_population`.
  - Change `test_the_stored_fields_change_only_with_a_new_version` to version 2.
- [ ] **Step 2: Run them and see them fail.**
  `uv run pytest -q tests/engine/test_quality.py`
- [ ] **Step 3: Change `engine/quality.py`** to the interfaces above, with its docstrings.
- [ ] **Step 4: Bring the other tests to version 2:** each test that builds ten kept years or
  reads a ten-year return, the store's test that a row of another version is no row (a row of
  `fairband-quality/1` now), and the run's tests.
- [ ] **Step 5: The company page.** In `company_overview.js` the two definitions of the design's
  section 2, item 4, and no "short record" line. In `tests/web/test_quality_block.py`: the block
  draws no such line at a count of 5 and of 3, and the two definitions say "three years" and
  "five years".
- [ ] **Step 6: The documents, with version 1's worked numbers still in place.**
  `docs/method.md` 17.1 to 17.3 and 17.6 state the windows, the record's five years, the limits'
  years and the two new known limits of the design's section 5. The Methodology page's opening
  sentence, its list of the parts and its sentence on the periods say the same.
- [ ] **Step 7: Run the full check.** Do not commit yet: the worked numbers come from Task 2.

### Task 2: The acceptance on a copy, and the worked numbers

**Files:**
- Modify: `docs/method.md` (17.7), `src/fairband/web/static/methodology.html` (the example and
  its dated caption), `tests/test_method_doc.py`, `tests/web/test_methodology.py`,
  `docs/superpowers/specs/2026-12-27-quality-windows-design.md` (a part "Acceptance readout"),
  `docs/backlog.md`.

- [ ] **Step 1: Copy the live store** to the scratchpad with SQLite's backup API, the source
  opened `mode=ro`. Stop and report where the copy passes 30 minutes.
- [ ] **Step 2: A revalue of every company** on the copy with the working tree's code. Stop and
  report where it passes 20 minutes. It ends `done` and makes a ranking of version 2.
- [ ] **Step 3: Compare** the copy's ranking with the trial's set "J 3/5/10"
  (`~/fairband-leads/research/quality-windows-2026-12-27/trial2.json`): the same companies
  ranked, and each Quality and each part within 0.01. Count the reasons. Read the limits.
- [ ] **Step 4: Fastenal's worked numbers** from the copy into `docs/method.md` 17.7 and the
  Methodology page's example, each figure as the store holds it; the pins of
  `tests/test_method_doc.py` and the caption's date and version in
  `tests/web/test_methodology.py`.
- [ ] **Step 5: Run the full check and commit Tasks 1 and 2's code and documents together.**
  Message: "Read the Quality rank's return on capital over the last three kept years and its
  Stability over the last five, as fairband-quality/2, with section 17 of the method document,
  the Methodology page and the company page's texts."
- [ ] **Step 6: The look** in the cached Chromium on the copy, both themes: the Screen's column,
  and the block of Fastenal, of Estée Lauder and of a company with no rank. No page error. Save
  the pictures outside the repository.
- [ ] **Step 7: The readout and the backlog.** The design's "Acceptance readout" with the counts
  of steps 2, 3 and 6. A backlog question for the Cash conversion part (the design's section 5),
  and a row for each leftover. Commit the documents.

### Task 3: The review of the whole branch

- [ ] **Step 1:** One reviewer, an Opus 5.5 subagent at xhigh effort, reads the branch's diff
  against main with the design and this plan.
- [ ] **Step 2:** Correct what it finds that is critical or important, with a test first. A minor
  finding is corrected or goes to the backlog.
- [ ] **Step 3:** Run the full check. Then ask the founder's word for, in this order: the push of
  the branch for the Windows CI, the merge to main, the restart of `fairband.service`, a revalue
  of every company on the live store, and the push. Remove the worktree, the branch and the copy
  after the push.
