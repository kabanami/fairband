# The Valuation Tab, Part 2: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The Valuation tab shows each formula with the company's numbers for the three routes
that have none today: the revenue-growth route (High Growth and Young Growth), the Decline route
and the Start-up route, which shows what the price needs.

**Architecture:** The engine gains one pure function for each route. It reads a result's
intermediates, which hold every year of these routes, and gives a typed record of the steps. It
computes only what the result does not hold. The tab's answer carries the record, and a second
page script holds the three routes' words and draws them in part 1's panel. The page formats
and never computes.

**Tech Stack:** Python 3.13, FastAPI, SQLite; plain ES5 scripts with the vendored React, no build
step; pytest; the page's scripts run in node through `tests/support/page.py` and
`tests/web/valuation.mjs`.

**Spec:** `docs/superpowers/specs/2026-12-07-valuation-tab-part-2-design.md`, approved by the
founder on 2026-12-07. Read it first; section numbers below are its. Part 1's design,
`docs/superpowers/specs/2026-12-05-valuation-tab-design.md`, holds the rules this part follows
(its 5.10, 6.4 and 10). The mockup's sources, the reference for the words, are in
`docs/superpowers/specs/2026-12-07-valuation-tab-part-2-mockup/`: throwaway code, read for its
words and never copied without its test. `docs/method.md` 5a, 6a and 6b state the three routes.

## Rulings, for the founder

Each is Claude's call where the design leaves a choice to the builder, made while writing this
plan on 2026-12-07. Each can be overturned before the build.

1. **Three typed records in one new module**, `engine/steps_revenue.py`, one for each route,
   with the engine's own names for its figures (`ebit`, `nopat`, `fcff`). One function,
   `steps.steps_of`, gives the record of any result.
2. **The route of a refused result is told by what it keeps**: `revenue_path` with
   `fcff_by_year` (revenue-growth), `runoff_path` with `fcff_by_year` (Decline), `requirement`
   (Start-up). A result refused before its arithmetic keeps no year and gets no record.
3. **A Start-up record names its case** (`needs`): a revenue, nothing because the net cash
   covers the price, nothing because the business is worth the amount with no revenue, or
   unknown with the engine's reason. Its years are empty in all but the first.
4. **The page's words for the three routes are one new script**,
   `company_valuation_revenue.js`. Part 1's script keeps the panel's frame and shares its line
   helpers. Its own lists and its tests do not change.
5. **The page tests draw the engine's own records.** Each case is a change to one of the
   engine's test companies (`support.engine_companies`), valued by the engine, so each line
   multiplies out and the engine's tests and the page's tests share the cases
   (`tests/support/revenue_cases.py`). Part 1 built its records by hand, since a mature result
   stores no year.
6. **The method's paragraph on the tab's steps (14.6) changes in Task 5**, the commit in which
   the answer starts to carry the new records.
7. **The panel's frame is built before the answer carries the new records** (Task 4, then
   Task 5), so no commit leaves a page that draws a record it has no words for.
8. **The acceptance repeats part 1's two revalues** of one copy of the store: the build touches
   two engine modules, and the check costs ten minutes.

## Global Constraints

- Work only in the worktree `.claude/worktrees/valuation-tab-part-2`, on the branch
  `worktree-valuation-tab-part-2`. Never edit the main checkout: the live server serves its page
  files.
- Never start a server on the live data folder (`~/.local/share/fairband`) and never send a
  write to the live server. A scratch server takes a scratch data folder, a spare port (8499),
  an empty configuration folder and `--no-schedule`.
- No test calls a vendor or reads the real clock. Test fixtures are synthetic; no vendor answer
  is committed. Fairband is public on GitHub: no key, no vendor figure and no private name in a
  commit.
- **No value moves and no version moves.** `METHOD_VERSION` stays `fairband-mechanical/1.11`,
  `REVIEW_METHOD` `fairband-review/4`, the policy `fairband-policy-v20`, the schema 014. No
  route, rule or policy value changes, and the golden fixtures do not change. A task whose diff
  changes a golden `value` stops.
- Part 1's record (`engine.steps.Steps`), its words and its tests' expected lines do not change.
  A task that must rewrite an expected line of `tests/web/test_company_valuation_steps.py` stops.
- The page computes nothing: each number it prints is a field of the record, and a step's result
  is the record's figure (part 1's design, 4 and 5.10). It may choose words by a field's sign or
  by comparing two fields.
- No symbol of the method stands in a line the page draws: no r, g_T, K, N, d, m*, π, EBIT,
  NOPAT, FCFF or NCAV (3). The plain words: operating profit, profit after tax, free cash flow,
  value of the business, owners' part, net current assets, interest cover, chance of distress.
- An input is named by the answer's own name for it (`namesOf(inputs)`, part 1's 6.2), in lower
  case inside a line: hurdle rate, terminal growth, NTM revenue, growth held after year 3,
  target margin, sales to capital, decline rate, debt, cash, minority interest, diluted shares,
  committed shares, value outside the business.
- Every division by the share count is written "÷ (diluted shares + committed shares)" with both
  figures (5.6).
- Scripts stay in the files' own manner: `var`, `function`, no arrow functions, a block comment
  on each function that says what it does and why.
- The brand book holds on the page: no first person, sentence case, the unit in the figure, no
  motion.
- `docs/method.md` changes in the same commit as the code it describes (Task 5).
- Every test is written first and seen to fail. A test that is removed or rewritten is named in
  the message of the commit that does it.
- Every dispatched subagent, reviewers included, runs on Opus 5.5 at xhigh (the founder,
  2026-11-10).
- Before every commit, from the worktree, with no pipe after a step:
  `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q -n auto`.
  A commit of documents alone runs the short check of `CLAUDE.md`.
- A commit message is one plain sentence in the imperative and ends with
  `Co-Authored-By: Claude <model> <noreply@anthropic.com>`, naming the model that wrote the
  change. Nothing is pushed, merged or restarted without the founder's word.

## Review Focus

Each is pinned by a test in the task named.

1. **A panel with no years, then a company with years.** A Start-up answer with no years draws
   no year select. The picked year of the tab stays a year from 1 up, so the next company's
   panel draws year 4 and not year 0 (Task 8).
2. **A trial that turns a refused value positive, and back.** The panel stays, the sentence
   "The value is not above zero…" leaves and returns, and the picked year stays (Task 6).
3. **A stage change with a late year picked.** With year 12 picked on a mature company, a trial
   that moves the stage to High Growth draws year 10, the last year of that route (Task 6).
4. **A figure of zero, and a negative figure after an operator.** No line reads "−$0M" or
   "−0.0%", and a negative figure after ×, ÷, + or − stands in brackets (Tasks 6 and 7).
5. **A record of a route the page has no words for.** `valuationSteps` returns no panel and
   throws nothing (Task 4).

## The files

- `src/fairband/engine/steps_revenue.py` (new): the records and the three functions.
- `src/fairband/engine/steps.py`: `steps_of`; its two private readers move out (Task 1).
- `src/fairband/engine/types.py`: `cited`. `src/fairband/engine/rates.py`: `local_policy`.
  `src/fairband/engine/overrides.py`: `class_word`. `src/fairband/engine/requirement.py`:
  `RAMP_YEARS`. Each is a private name made public, with no change of behaviour.
- `src/fairband/web/valuation.py`: `steps_json`, which the answer and the tests' support use.
- `src/fairband/web/static/company_valuation_steps.js`: the panel's frame takes a route's lists.
- `src/fairband/web/static/company_valuation_revenue.js` (new): the three routes' words.
- `tests/support/revenue_cases.py` (new): each case as a result. `tests/support/valuation_panel.py`
  (new): the panel tests' formats and readers, moved from part 1's test file.
  `tests/support/valuation_answers_revenue.py` (new): an answer on each case.
- `tests/engine/test_steps_revenue.py`, `tests/web/test_company_valuation_revenue.py` (new).

---

### Task 1: The engine: the steps of the revenue-growth route

**Files:**
- Create: `src/fairband/engine/steps_revenue.py`, `tests/support/revenue_cases.py`
- Modify: `src/fairband/engine/types.py`, `src/fairband/engine/rates.py`,
  `src/fairband/engine/steps.py` (it imports the two readers; no behaviour changes)
- Test: `tests/engine/test_steps_revenue.py` (new), `tests/engine/test_types.py`,
  `tests/engine/test_rates_engine.py`

**Interfaces:**
- Produces, in `fairband.engine.types`: `cited(result: ValuationResult, name: str, tag: Tag) ->
  float | None`, today's `steps._cited` moved as it is.
- Produces, in `fairband.engine.rates`: `local_policy(result: ValuationResult, policy: Policy) ->
  Policy`: the policy `result` was valued under (`policy_of`), restated into its reporting
  currency by its `inflation_differential` where it is `rated`, as `mature_steps` does inline
  today.
- Produces, in `fairband.engine.steps_revenue`:
  `GrowthSource = Literal["first", "analysts", "held", "hold", "trend", "fade"]`, the frozen
  dataclasses `RevenueGrowthYear` and `RevenueGrowthSteps` below, and
  `revenue_growth_steps(result: ValuationResult, policy: Policy) -> RevenueGrowthSteps | None`.
- Produces, in `tests/support/revenue_cases.py`: `TODAY = date(2026, 10, 31)`;
  `reviewed(inputs: CompanyInputs, *overrides: Override, policy: Policy | None = None) ->
  ValuationResult`, the review's result under the owner's overrides on `universe_deciles()` and
  `policy`, `load_policy()` by default, as `tests/engine/test_steps.py::_review` makes it;
  `AT_5` and `AT_12`, the default policy with a `margin_convergence_year` of 5 and of 12; and
  one function for each case named in this plan, returning `CompanyInputs` (Tasks 2 and 3 add
  theirs).

`RevenueGrowthYear`: `year: int`, `growth: float`, `growth_source: GrowthSource`, `revenue`,
`margin`, `ebit`, `loss_used`, `tax`, `nopat`, `reinvestment`, `fcff`, `value_today`, each a
`float`.

`RevenueGrowthSteps`, money in the reporting currency but `value`:

| Field | Type | From |
|---|---|---|
| `route` | `Literal["revenue-growth"]` | |
| `valued` | `bool` | `result.value is not None` |
| `currency`, `fx_rate` | `str`, `float` | `types.money_of(result)` |
| `hurdle_rate`, `terminal_growth` | `float` | `local_policy`'s `required_return`, `terminal_growth` |
| `runway` | `int` | the count of `revenue_by_year` |
| `revenue0`, `ntm_revenue` | `float` | `revenue_path` |
| `hold_years`, `fade_years` | `int` | `revenue_path.high_growth_years`, `.fade_years` |
| `held_rate` | `float` | `revenue_path.hold`, else `path_steps[1]` |
| `hold_source` | `Literal["input", "cap", "year-3"]` | `input` where the result cites the JUDGMENT `path.hold`; else `cap` where `revenue_path.hold` is a number; else `year-3` |
| `cap` | `float \| None` | `path.cap` |
| `margin_start`, `target_margin` | `float` | `margin_path.start`, `.target` |
| `ramp` | `Literal["margin", "dollars"]` | `margin_path.ramp` |
| `convergence_year` | `int` | `local_policy`'s `margin_convergence_year` |
| `ramp_year` | `int` | `min(convergence_year, runway)` |
| `operating_income0` | `float` | `margin_start × revenue0` |
| `tax_rate`, `sales_to_capital` | `float` | `tax_rate`, `sales_to_capital.value` |
| `moat` | `Moat` | `moat` |
| `wide_spread` | `float \| None` | `local_policy`'s `wide_terminal_roic_spread` on a Wide moat, else `None` |
| `return_on_new_capital` | `float` | `revenue_growth.return_on_new_capital(target_margin, tax_rate, sales_to_capital)` |
| `terminal_return` | `float` | `terminal_roic` |
| `years` | `tuple[RevenueGrowthYear, ...]` | the `_by_year` lists, `growth_rates`, `margin_path.by_year` |
| `terminal_nopat`, `terminal_value` | `float` | the intermediates' |
| `terminal_today`, `years_today` | `float` | `terminal_value ÷ (1 + r) ^ runway`; the sum of the years' `value_today`, added in year order |
| `firm_value`, `debt`, `cash`, `equity` | `float` | the intermediates' |
| `minority` | `float` | `minority_interest`, nil without it |
| `diluted_shares`, `committed_shares` | `float` | `shares − shares_committed`; `shares_committed`, nil without it |
| `outside` | `float` | `outside_value_per_share`, nil without it |
| `value_in_currency`, `value` | `float` | `value_per_share + outside`; that `÷ fx_rate` |

A year's `growth_source`: year 1 `first`; years 2 and 3 `held` where `path.held` says so, else
`analysts`; years 4 to `hold_years` `hold`; later years `fade`. A year's `loss_used` is the part
of the losses carried into it that the year uses: nil in a loss year, else the smaller of the
carried loss and its `ebit`, the carried loss walked as `revenue_growth.tax_and_nopat` walks it.
A year's `value_today` is `fcff ÷ (1 + hurdle_rate) ^ year`.

The function returns `None` unless the intermediates hold both `revenue_path` and
`fcff_by_year` (ruling 2).

The cases, in `revenue_cases.py`, each a change to `high_growth_inputs()` (`hg`, its trailing
figures `t`, its annual estimates `a`):

| Function | The change | What it gives |
|---|---|---|
| `growth_wide()` | `moat_class="Wide"` | terminal return 13%, return on new capital 20.76% |
| `growth_year_3_held()` | `a[2]` with no revenue | year 3 holds year 2's growth |
| `growth_both_held()` | `a[1]` with no revenue | years 2 and 3 hold year 1's growth |
| `growth_falling()` | `a[2]` with a revenue of 15,000e6 | year 3 at −6.25%, the growth held is year 3's, below the terminal growth |
| `growth_dollar_ramp()` | `t.operating_income=-15_000e6` | the dollar ramp; refused for its value |
| `growth_deep_loss()` | `t.operating_income=-5_000e6` | losses that outlast year 9; a value of 5.92 |

- [ ] **Step 1: Write the failing tests** in `tests/engine/test_steps_revenue.py`:

```python
GROWTH = [
    ("mechanical", high_growth_inputs, []),
    ("mechanical", young_growth_inputs, []),
    ("overrides", high_growth_inputs, [OWNER("path.hold", 0.10), OWNER("shares.committed", 5e6, 2),
                                       OWNER("value.outside", 1.5, 3), OWNER("balance.minority", 50e6, 4)]),
    ("own rates", high_growth_inputs, [OWNER("rate.required_return", 0.10), OWNER("rate.terminal_growth", 0.02, 2)]),
    ("foreign", lambda: in_sek(high_growth_inputs()), []),
    ("foreign, own rate", lambda: in_sek(high_growth_inputs()), [OWNER("rate.required_return", 0.10)]),
    ("deep loss", growth_deep_loss, []),
    ("wide", growth_wide, []),
]

@pytest.mark.parametrize("name,build,overrides", GROWTH)
def test_the_last_step_of_the_revenue_growth_route_is_the_value_a_share(name, build, overrides):
    result = reviewed(build(), *overrides)
    s = revenue_growth_steps(result, load_policy())
    im = result.intermediates
    assert s is not None and s.valued and s.value == result.value
    assert s.years_today + s.terminal_today == pytest.approx(im["firm_value"], rel=1e-12)
    assert s.equity == s.firm_value - s.debt - s.minority + s.cash
    count = s.diluted_shares + s.committed_shares
    assert s.value_in_currency == pytest.approx(s.equity / count + s.outside, rel=1e-12)
    assert [y.tax for y in s.years] == im["tax_by_year"]
    for before, y in zip(s.years, s.years[1:]):
        assert y.revenue == pytest.approx(before.revenue * (1 + y.growth), rel=1e-12)
    for y in s.years:
        taxed = 0.0 if y.ebit < 0 else (y.ebit - y.loss_used) * s.tax_rate
        assert y.tax == pytest.approx(taxed, abs=1e-6) and y.fcff == y.nopat - y.reinvestment
        assert y.value_today == pytest.approx(y.fcff / (1 + s.hurdle_rate) ** y.year, rel=1e-12)
```

  And one test for each of these, on the record's fields:
  - `test_each_year_names_where_its_growth_comes_from`: on HGCO the sources are `first`,
    `analysts`, `analysts`, `hold`, `hold` and five `fade`; `hold_source == "cap"`, `cap == 0.15`
    and `held_rate == 0.15`. On `growth_year_3_held()` year 3 is `held`; on `growth_both_held()`
    years 2 and 3 are. On `growth_falling()` `hold_source == "year-3"` and `held_rate` is year 3's
    growth, below `terminal_growth`. Under `OWNER("path.hold", 0.10)` `hold_source == "input"`.
  - `test_the_rates_are_the_results_own_in_its_currency`: under the owner's 10% and 2%,
    `hurdle_rate == 0.10` and `terminal_growth == 0.02`; for the company in SEK the two are the
    restated rates of `in_currency(policy, SEK_DIFFERENTIAL)` and `currency == "SEK"`.
  - `test_a_wide_moat_s_terminal_return`: `moat == "Wide"`, `wide_spread == 0.04`,
    `terminal_return == 0.13`, `return_on_new_capital == pytest.approx(0.207639, abs=1e-6)`; on
    HGCO `wide_spread is None` and `terminal_return == hurdle_rate`.
  - `test_the_dollar_ramp`: `ramp == "dollars"`, `operating_income0 == -15_000e6`,
    `ramp_year == 10`, each year's `margin == ebit / revenue`.
  - `test_the_convergence_year_is_the_policy_s`: HGCO under `AT_5` gives `convergence_year == 5`,
    `ramp_year == 5` and the target margin from year 5; under `AT_12`, `convergence_year == 12`,
    `ramp_year == 10` and a year 10 margin below the target. Each record's last step is its
    result's value.
  - `test_a_loss_that_outlasts_year_9`: on `growth_deep_loss()` the last year's `loss_used > 0`
    and `terminal_nopat == pytest.approx(last.ebit * (1 - tax_rate))`, which is not `last.nopat`.
  - `test_a_result_refused_for_its_value_keeps_its_steps`: on `growth_dollar_ramp()` and under
    `OWNER("margin.target", -0.05)` the result's `value is None`, `route is None`, and the record
    has `valued is False`, `value <= 0` and ten years; under the second, `terminal_nopat ==
    years[-1].ebit < 0`.
  - `test_no_steps_without_the_years`: `None` for `replace(high_growth_inputs(), peers=())`
    (refused "no target margin: 0 mature peers") and for MGCO, MSCO, DCCO and SUCO.
  - In `test_types.py`, `test_cited_reads_a_cited_input_by_name_and_tag`; in
    `test_rates_engine.py`, `test_the_local_policy_is_the_result_s_own_restated`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/engine/test_steps_revenue.py tests/engine/test_types.py tests/engine/test_rates_engine.py`
Expected: FAIL, `No module named 'fairband.engine.steps_revenue'`.

- [ ] **Step 3: Write `cited`, `local_policy` and the module.** `steps.py` imports the two and
  loses its own copies. The module's docstring says what the record reads and the three things
  it computes (5.2). Private helpers that Tasks 2 and 3 use: the walk of the loss used, the
  discounting, the count and the money.

- [ ] **Step 4: Run the tests, then `uv run pytest -q tests/engine`.** Expected: PASS, with
  `tests/engine/test_steps.py` unchanged.

- [ ] **Step 5: Run the full check and commit**

```bash
git add -A
git commit -m "Give the steps of a revenue-growth result, read from its intermediates, with the value today of each year, the loss each year uses and where each year's growth comes from."
```

---

### Task 2: The engine: the steps of the Decline route

**Files:**
- Modify: `src/fairband/engine/steps_revenue.py`, `tests/support/revenue_cases.py`
- Test: `tests/engine/test_steps_revenue.py`

**Interfaces:**
- Consumes: Task 1's helpers, `cited`, `local_policy`, `reviewed`.
- Produces: the frozen dataclasses `DeclineYear` and `DeclineSteps`, and
  `decline_steps(result: ValuationResult, policy: Policy) -> DeclineSteps | None`.

`DeclineYear`: `RevenueGrowthYear`'s fields without `margin`, with `release: float` after
`reinvestment`.

`DeclineSteps`: `route: Literal["decline"]`, and `valued`, `currency`, `fx_rate`, `hurdle_rate`,
`runway`, `tax_rate`, `sales_to_capital`, `years`, `terminal_value`, `terminal_today`,
`years_today`, `firm_value`, `debt`, `minority`, `cash`, `diluted_shares`, `committed_shares`,
`outside`, `value_in_currency` and `value` as in Task 1, and:

| Field | Type | From |
|---|---|---|
| `revenue0` | `float` | `runoff_path.revenue0` |
| `ntm_revenue` | `float \| None` | `runoff_path.ntm_revenue`; `None`: the path is on the trend |
| `consensus_years` | `int` | `runoff_path.consensus_years` |
| `decline_rate` | `float` | `runoff_path.d` |
| `margin` | `float` | `margin.value` |
| `margin_basis` | `Literal["median", "trailing"]` | `margin.used` |
| `margin_years` | `int` | the count of `margin.margins` |
| `recovery` | `float` | `runoff_recovery` |
| `terminal_nopat` | `float` | `revenue_growth.terminal_nopat(the last year's ebit, tax_rate)` |
| `going_concern` | `float` | `going_concern_per_share` |
| `current_assets`, `total_liabilities` | `float \| None` | the cited DATA `floor_current_assets`, `floor_total_liabilities` |
| `floor` | `float \| None` | `ncav_per_share` |
| `floor_applies` | `bool` | `floor` is a number above zero and above `going_concern` |
| `floored` | `float` | `floored_per_share` |
| `rating` | `str \| None` | `rating.rating` |
| `rating_ebit`, `interest`, `coverage` | `float`, `float \| None`, `float \| None` | `rating.ebit`, `.interest`, `.coverage` |
| `chance` | `float \| None` | `rating.pi`; `None`: no rating |
| `rating_note` | `str \| None` | `rating.note` |
| `distress_fraction`, `distress` | `float` | `distress_sale_fraction`, `distress_per_share` |

A year's `growth_source`: years after `consensus_years` `fade`; else, on the trend, `trend`;
else year 1 `first`, and a later year `held` where `runoff_path.steps` holds `None` for it, else
`analysts`. `None` unless the intermediates hold `runoff_path` and `fcff_by_year`.

The cases, each a change to `decline_inputs()` (`dc`), which is method 6a.12's row:

| Function | The change | What it gives |
|---|---|---|
| `decline_net_cash()` | `cash=250e6` | "no net debt", a chance of 0 |
| `decline_no_interest()` | `dc.trailing` with `interest_expense=None` | no rating, "no interest expense on file" |
| `decline_no_debt_line()` | `debt=None` | no rating, "no debt line on file" |
| `decline_floor()` | `dc.sheet` with `total_current_assets=1_100e6` | the floor 6.00 applies |
| `decline_no_floor()` | `dc.sheet` with `total_liabilities=None` | no floor |
| `decline_on_trend()` | `quarter_estimates=()` | no usable consensus |
| `decline_year_5()` | two more annual estimates, fiscal 2030 at +1% and 2031 at +2% on 6 revenue analysts each | the analysts reach year 5 |
| `decline_year_3_held()` | the fiscal 2029 estimate with no revenue | year 3 holds year 2's growth; the analysts end at year 3 |
| `decline_year_4_alone()` | the fiscal 2028 estimate with no revenue, and a fiscal 2030 at +1% on 6 revenue analysts | years 2 and 3 hold year 1's growth; year 4 takes the analysts' |
| `decline_losses()` | each fiscal year's operating income −3% of its revenue | rated D, a value of 0, refused |
| `decline_losses_net_cash()` | the same with `cash=250e6` | a value of −1.91, refused |
| `decline_trailing_margin()` | the first three fiscal years with no operating income | the margin of the last twelve months |
| `decline_four_margins()` | the first fiscal year with no operating income | the median of four margins |

- [ ] **Step 1: Write the failing tests.**
  - `test_the_last_step_of_the_decline_route_is_the_value_a_share`, parametrised over DCCO
    mechanical; under `OWNER("decline.rate", 0.0)`, `OWNER("shares.committed", 5e6, 2)`,
    `OWNER("value.outside", 1.5, 3)` and `OWNER("balance.minority", 50e6, 4)`; under an owner's
    hurdle rate of 10%; in SEK; and each case above that has a value. It holds `s.value ==
    result.value`; the sum against `firm_value` as in Task 1; each year's tax as in Task 1 and
    `fcff == nopat - reinvestment + release`; `terminal_value == pytest.approx(terminal_nopat /
    hurdle_rate)`; `floored == (floor if floor_applies else going_concern)`; and
    `value_in_currency == pytest.approx(weighted + outside)`, `weighted` being `floored` where
    `chance is None`, else `floored * (1 - chance) + distress * chance`.
  - `test_the_decline_route_s_worked_numbers` (method 6a.12, to 1e-4): `going_concern` 5.0748,
    `distress` 2.6449, `chance` 0.05, `rating` "A-", `coverage` 4.0, `floor` −2.0,
    `floor_applies` false, `value` 4.9533, `margin_basis` "median", `margin_years` 5,
    `consensus_years` 3, `decline_rate` −0.04, `current_assets` 300e6, `total_liabilities` 500e6.
  - `test_each_year_of_the_run_off_names_where_its_growth_comes_from`: DCCO gives `first`,
    `analysts`, `analysts` and seven `fade`; `decline_on_trend()` three `trend` and
    `ntm_revenue is None`; `decline_year_5()` `analysts` in years 4 and 5 and
    `consensus_years == 5`; `decline_year_3_held()` `held` in year 3 and `consensus_years == 3`;
    `decline_year_4_alone()` `held` in years 2 and 3, `analysts` in year 4 and
    `consensus_years == 4`.
  - `test_the_floor`: `decline_floor()` gives `floor == 6.0`, `floor_applies` and
    `floored == 6.0`; `decline_no_floor()` gives `floor is None`, `total_liabilities is None` and
    `floor_applies is False`.
  - `test_the_chance_of_distress`: the three cases' `rating_note`, `chance` and `rating`
    (`chance == 0.0` with the note "no net debt"; `chance is None` with each of the two other
    notes).
  - `test_a_run_off_refused_for_its_value_keeps_its_steps`: `decline_losses()` gives `valued is
    False`, `value == 0.0`, `rating == "D"`, `chance == 1.0`, `rating_ebit < 0` and
    `terminal_nopat < 0`; `decline_losses_net_cash()` gives `value < 0`.
  - `test_the_margin_of_the_last_twelve_months`: `margin_basis == "trailing"` and
    `margin_years == 2`; on `decline_four_margins()` `margin_basis == "median"` and
    `margin_years == 4`.
  - `test_no_decline_steps_without_the_years`: `None` for a DCCO with no peers and no capital
    years (refused "no sales-to-capital") and for the companies of the other routes.

- [ ] **Step 2: Run them and see them fail.**
  Run: `uv run pytest -q tests/engine/test_steps_revenue.py`
  Expected: FAIL, `cannot import name 'decline_steps'`.

- [ ] **Step 3: Write the two dataclasses and `decline_steps`.**

- [ ] **Step 4: Run the tests.** Expected: PASS.

- [ ] **Step 5: Run the full check and commit**

```bash
git add -A
git commit -m "Give the steps of a Decline result: the run-off's years, the going-concern value, the floor and whether it applies, the rating and the chance of distress, and the distress-sale value."
```

---

### Task 3: The engine: the steps of the Start-up route, and the steps of any result

**Files:**
- Modify: `src/fairband/engine/steps_revenue.py`, `src/fairband/engine/steps.py`,
  `src/fairband/engine/overrides.py` (`_class_word` becomes `class_word`),
  `src/fairband/engine/requirement.py` (`_RAMP_YEARS` becomes `RAMP_YEARS`),
  `tests/support/revenue_cases.py`
- Test: `tests/engine/test_steps_revenue.py`, `tests/engine/test_steps.py`

**Interfaces:**
- Consumes: Tasks 1 and 2.
- Produces, in `steps_revenue`: the frozen dataclasses `StartUpYear` and `StartUpSteps`, and
  `start_up_steps(result: ValuationResult, policy: Policy) -> StartUpSteps | None`.
- Produces, in `fairband.engine.steps`: `AnySteps = Steps | RevenueGrowthSteps | DeclineSteps |
  StartUpSteps` and `steps_of(result: ValuationResult, policy: Policy) -> AnySteps | None`:
  `mature_steps`, then the three in the order revenue-growth, Decline, Start-up, the first that
  gives a record.

`StartUpYear`: `year`, `revenue`, `ebit`, `loss_used`, `tax`, `nopat`, `reinvestment`, `fcff`,
`value_today`.

`StartUpSteps`: `route: Literal["start-up"]`, and `currency`, `fx_rate`, `hurdle_rate`,
`terminal_growth`, `debt`, `minority`, `cash`, `diluted_shares`, `committed_shares` as before,
and:

| Field | Type | From |
|---|---|---|
| `runway` | `int` | `requirement.RAMP_YEARS`, 10 |
| `market_cap` | `float \| None` | `market_cap` |
| `cash_known` | `bool` | `cash_known` |
| `price_pays` | `float \| None` | `requirement.ev_price` |
| `needs` | `Literal["revenue", "net-cash", "nothing", "unknown"]` | below |
| `reason` | `str \| None` | `requirement.reason` |
| `required_revenue` | `float \| None` | `requirement.revenue_y10` |
| `revenue0`, `operating_income0` | `float` | `requirement.revenue_0`, `.operating_income_0` |
| `revenue0_on_file` | `bool` | the cited DATA `revenue_ttm` holds a number |
| `operating_income_source` | `Literal["trailing", "fiscal-year"]` | `fiscal-year` where the result cites `operating_income_fy` |
| `target_margin`, `sales_to_capital`, `tax_rate` | `float \| None` | the requirement's `target_margin.value`, `sales_to_capital.value`, `tax_rate` |
| `moat` | `Moat` | `overrides.class_word(result)`, the class the result cites: a Start-up's intermediates hold none (the design's 5.2) |
| `wide_spread` | `float \| None` | as Task 1 |
| `return_on_new_capital` | `float \| None` | as Task 1, `None` where one of its three figures is |
| `terminal_return` | `float \| None` | `requirement.terminal_roic` |
| `years` | `tuple[StartUpYear, ...]` | the requirement's `path`; empty unless `needs == "revenue"` |
| `terminal_nopat`, `terminal_value`, `terminal_today`, `years_today`, `firm_value` | `float \| None` | as Task 2's, `firm_value` the sum of the two values today; `None` unless `needs == "revenue"` |
| `net_cash_per_share` | `float` | `cash_floor` |
| `burn` | `float \| None` | `burn` |
| `burn_cover_years` | `float \| None` | `burn_cover_years` where it is a number |
| `burn_state` | `Literal["burning", "not burning", "unknown"]` | `burning` with a burn; `not burning` where the route says so; else `unknown` |

`needs`: `unknown` with a reason; else `net-cash` where `price_pays <= 0`; else `nothing` where
`required_revenue == 0`; else `revenue`. `None` unless the intermediates hold `requirement`.

The cases, each a change to `start_up_inputs()` (`su`), which is method 6b.7's row:

| Function | The change | What it gives |
|---|---|---|
| `start_up_net_cash()` | `market_cap=250.0` | `net-cash`: the price pays −50 |
| `start_up_worth_it()` | `market_cap=310.0`, a trailing operating income of 50.0 | `nothing`: the price pays 10 |
| `start_up_no_peers()` | `peers=()` | `unknown`, "no target margin: 0 mature peers" |
| `start_up_no_market_cap()` | `market_cap=None` | `unknown`, "no market cap", no `price_pays` |
| `start_up_out_of_reach()` | under `OWNER("margin.target", -0.05)` | `unknown`, "no revenue reaches the price" |
| `start_up_not_burning()` | a trailing operating cash flow of 15.0 | `not burning` |
| `start_up_no_cash()` | `cash=None` | a burn of 75 with no cover; `cash_known` false |
| `start_up_no_trailing()` | `trailing=None` | no revenue on file; the fiscal year's operating income; burn `unknown` |
| `start_up_wide()` | `moat_class="Wide"` | terminal return 13%, a revenue of 1,514.51 |

- [ ] **Step 1: Write the failing tests.**
  - `test_the_business_at_the_revenue_needed_is_worth_what_the_price_pays`, on SUCO, on
    `start_up_wide()`, in SEK, with a minority interest of 100 (`with_minority`), under
    `OWNER("shares.committed", 10.0)` and under `OWNER("rate.required_return", 0.10)`:
    `needs == "revenue"`, `firm_value == pytest.approx(price_pays, rel=1e-8)`, `years_today + terminal_today ==
    firm_value`, ten years, each year's tax and `value_today` as in Task 1, `years[-1].revenue ==
    pytest.approx(required_revenue)`, and `terminal_value == requirement["terminal_value"]`.
  - `test_the_start_up_route_s_worked_numbers` (method 6b.7, to 0.01): `price_pays` 1,700,
    `required_revenue` 1,725.73, `net_cash_per_share` 3.00, `burn` 75, `burn_cover_years` 4.0,
    `burn_state` "burning", `moat` "None", `revenue0_on_file`, `operating_income_source`
    "trailing"; on `start_up_wide()` `moat == "Wide"`, `terminal_return == 0.13` and
    `required_revenue` 1,514.51.
  - `test_the_price_needs_no_revenue`: each of the two cases' `needs`, `years == ()` and every
    terminal field `None`.
  - `test_a_requirement_the_route_cannot_work_out`: the three cases' `needs == "unknown"` and
    `reason`; with no market cap `price_pays is None`.
  - `test_the_burn_and_the_cash`: the three cases' `burn_state`, `burn`, `burn_cover_years` and
    `cash_known`; `start_up_no_trailing()` gives `revenue0_on_file is False` and
    `operating_income_source == "fiscal-year"`.
  - In `test_steps.py`, `test_the_steps_of_any_result`: `steps_of` gives a record whose `route`
    is `mature-growth`, `mature-stable`, `revenue-growth`, `revenue-growth`, `decline` and
    `start-up` for MGCO, MSCO, HGCO, YGCO, DCCO and SUCO, and `None` for a result refused before
    its arithmetic.

- [ ] **Step 2: Run them and see them fail.**
  Run: `uv run pytest -q tests/engine/test_steps_revenue.py tests/engine/test_steps.py`
  Expected: FAIL, `cannot import name 'start_up_steps'`.

- [ ] **Step 3: Write the two dataclasses, `start_up_steps` and `steps_of`.**

- [ ] **Step 4: Run the tests.** Expected: PASS.

- [ ] **Step 5: Run the full check and commit**

```bash
git add -A
git commit -m "Give the steps of a Start-up result, what the price pays, the revenue it needs with the ramp at that revenue or why it needs none, the net cash a share and the burn, and one function for the steps of any result."
```

---

### Task 4: The page: the panel's frame takes a route's lists

**Files:**
- Modify: `src/fairband/web/static/company_valuation_steps.js`,
  `tests/web/test_company_valuation_steps.py` (its formats and readers move out)
- Create: `tests/support/valuation_panel.py`
- Test: `tests/web/test_company_valuation_steps.py`

**Interfaces:**
- Produces, on `FairbandPage.companyPage`:
  - `valuationLines`: `{ namesOf, formatsOf, points, span, formula, numbers, said, step, par }`,
    part 1's helpers as they are, and the new `par(text)`, which puts a figure that starts with
    a minus in brackets.
  - `valuationRoutes`: an object, empty here, in which a script registers a route:
    `valuationRoutes['<route>'] = function (c, pick) { return { title: <string>, lines: [<step
    or sentence>, ...], table: <element or null> }; }`. `c` is the context part 1 builds: `s`
    the record, `y` the picked year, `yr` that year's record or `null` without years, `f` the
    formats, `name` the names, `label` "Year n".
  - `valuationSteps(steps, year, open, pick, inputs)` as today for the two mature routes. For
    another route it draws the registered function's answer in the same frame, and returns
    `null` where none is registered. With no years the frame has no year line, no table and no
    link.
- Produces, in `tests/support/valuation_panel.py`: `pct`, `money`, `total`, `shares`, `dec2`,
  `NBSP`, `Line`, `panel(shown, year=4, opened=True, scripts=SCRIPTS)`, `read(panel)` and
  `step(shown, n, year=4, scripts=SCRIPTS)`, today's `_panel`, `_read` and `_step` and the five
  formats of `test_company_valuation_steps.py`, which imports them.

- [ ] **Step 1: Write the failing tests** in `tests/web/test_company_valuation_steps.py`, each
  with a stub route that the test writes to `tmp_path` as one more script:
  - `test_a_registered_route_draws_in_the_panel_s_frame`: a record `{route: "stub", years: [ten
    years], runway: 10, currency: "USD", fxRate: 1}` draws the stub's title in the head, its
    lines in `app-valuation__list`, the year select with ten options and year 4 picked, the link
    "Hide the years", the stub's table, and the last line on rounding.
  - `test_a_record_with_no_years_has_no_year_line_no_table_and_no_link`.
  - `test_a_record_of_an_unknown_route_draws_no_panel` (Review Focus 5): `null`, and no throw.

- [ ] **Step 2: Run them and see them fail.**
  Run: `uv run pytest -q tests/web/test_company_valuation_steps.py`
  Expected: FAIL: the stub's record throws in `valuationSteps`.

- [ ] **Step 3: Split `valuationSteps`** into the frame and the two mature routes' lists, export
  the helpers and add the registry. Every expected line of part 1's tests stays as it is.

- [ ] **Step 4: Run `uv run pytest -q tests/web`.** Expected: PASS, no expected line changed.
  The answer carries no record of another route yet, so the page reads as before.

- [ ] **Step 5: Run the full check and commit**

```bash
git add -A
git commit -m "Let the formulas panel's frame draw the lists a route registers, share its line helpers with a second script, draw no panel for a route with no words and no year line for a record with no years, and move the panel tests' formats and readers to support.valuation_panel."
```

---

### Task 5: The answer carries the steps of the three routes

**Files:**
- Modify: `src/fairband/web/valuation.py` (`_steps`, the module docstring), `docs/method.md`
  (14.6, the paragraph that opens "The company page's Valuation tab")
- Test: `tests/web/test_valuation_api.py`, `tests/test_method_doc.py`

**Interfaces:**
- Consumes: `steps.steps_of`.
- Produces, in `fairband.web.valuation`: `steps_json(result: ValuationResult, policy: Policy) ->
  dict[str, Any] | None`, the record of `steps_of` with every key camelCase and `years` a list,
  `None` without a record. `_steps(found)` returns `steps_json(found.review.result,
  found.policy)`.

The method's paragraph. Its sentence "On a Mature Growth or Mature Stable result that values,
the answer carries the steps …" stays to its end at "(`wide_spread`, `wide_basis`; 4.7)." The
last sentence, "The steps move no figure, and a result of another route carries none.", becomes:

> A result of the revenue-growth route, the Decline route or the Start-up route carries its
> steps too (spec 2026-12-07 valuation tab part 2, 5.1 and 5.2; `engine.steps_revenue`), read
> from the years its intermediates hold (5a.14, 6a.10, 6b.6), with each year's value today, the
> loss each year uses of the losses carried into it (5a.6) and the value today of the years after
> the last one computed at the result's own rates: on a valued result from the revenue of year 1
> to the value a share, whose last step equals the result's value a share; on a result refused
> "value not positive under the reinvestment charge" or "value not positive in the run-off", which
> keeps its figures (5a.1, 6a.1), the same steps to a figure at or below zero; and on a Start-up
> result what the price needs (6b.2 to 6b.4), the value of the business at the revenue needed
> equal to what the price pays. A result refused before its arithmetic carries none. The steps
> move no figure.

- [ ] **Step 1: Write the failing tests.**
  - `test_the_answer_carries_the_steps_of_each_route`: HGCO reads `steps.route ==
    "revenue-growth"`, `steps.valued` and `steps.value == value.reviewed`; DCCO and SUCO, stored
    as `test_a_refusal_reads_with_its_sentence_and_no_steps` stores SUCO, read `decline` with
    `steps.value == value.reviewed` and `start-up` with `steps.needs == "revenue"`. Every key of
    each record, of each of its years too, is camelCase, and `years` is a list.
  - `test_a_trial_that_refuses_the_value_keeps_the_steps`: on HGCO a trial of a target margin of
    −5% reads `value.reviewed is None`, `value.refusal == "value not positive under the
    reinvestment charge"`, `steps.valued is False` and `steps.value <= 0`; a trial of a target
    margin of 30% after it reads `steps.valued` and `steps.value == value.reviewed`; the read
    after both is valued as before, and the store is as it was.
  - Rewrite `test_a_refusal_reads_with_its_sentence_and_no_steps` as
    `test_a_refusal_before_the_arithmetic_reads_with_no_steps`: HGCO under the owner's Mature
    Growth, AAL and UNCL read as today with `steps is None`; SUCO reads its refusal with no value
    and no levels, and `steps.route == "start-up"`.
  - In the test of the shapes, add the reads of HGCO, DCCO and SUCO to the server's answers, so
    Tasks 6 to 8's made-up answers are held to them.
  - In `tests/test_method_doc.py`, the new
    `test_the_method_states_the_steps_of_the_three_routes_on_revenue` pins the new sentences:
    `engine.steps_revenue`, the two refusals' texts, "the same steps to a figure at or below
    zero", "equal to what the price pays" and "A result refused before its arithmetic carries
    none." `test_the_method_states_the_valuation_tab_and_its_steps` stays as it is.

- [ ] **Step 2: Run them and see them fail.**
  Run: `uv run pytest -q tests/web/test_valuation_api.py tests/test_method_doc.py`
  Expected: FAIL, `steps` is `None` for HGCO.

- [ ] **Step 3: Write `steps_json` and the paragraph.**

- [ ] **Step 4: Run the tests, then `uv run pytest -q tests/web`.** Expected: PASS. Until
  Tasks 6 to 8 the page draws no panel for the three routes' records, which Task 4 pins.

- [ ] **Step 5: Run the full check and commit**

```bash
git add -A
git commit -m "Have the Valuation tab's answer carry the steps of a revenue-growth, a Decline and a Start-up result, state it in method 14.6, and rewrite test_a_refusal_reads_with_its_sentence_and_no_steps as test_a_refusal_before_the_arithmetic_reads_with_no_steps, a Start-up row now carrying its steps."
```

---

### Task 6: The page: the revenue-growth route's ten steps

**Files:**
- Create: `src/fairband/web/static/company_valuation_revenue.js`,
  `tests/support/valuation_answers_revenue.py`, `tests/web/test_company_valuation_revenue.py`
- Modify: `src/fairband/web/static/index.html` (the script, after
  `company_valuation_steps.js`), `tests/web/test_app.py` (the list of static scripts),
  `tests/web/test_valuation_api.py` (the shapes; the panel on the server's answers),
  `tests/web/test_company_valuation_steps.py` (the scripts' order in the page)

**Interfaces:**
- Consumes: `valuationLines`, `valuationRoutes` (Task 4); `steps_json` (Task 5); the cases of
  `revenue_cases.py`.
- Produces, in `company_valuation_revenue.js`: `valuationRoutes['revenue-growth']`, and inside
  the script the shared pieces Tasks 7 and 8 use: `taxed(c)`, `terminalOf(c, s2cName)`,
  `reinvested(c, s2cName, opening)`, `flow(c, words, figures)`, `fullRate(c)`, `afterGrowth(c)`,
  `business(c)`, `count(c)`, `inDollars(c)`, `refusedLine(s)`, `analystsYears(c, upTo)`,
  `yearOne(c)`, `revenueOf(c)` and `table(c, pick, columns, total)`.
- Produces, in `tests/support/valuation_answers_revenue.py`:
  `answer(result: ValuationResult, policy: Policy | None = None) -> dict[str, Any]`, an answer in
  the server's shape drawn on `steps_json(result, policy)`, `load_policy()` by default: its
  `inputs` the rows of the record's route built as `valuation_answers._row` builds one, its
  reviewed value the record's where it is valued, else none with the result's refusal. The
  answers: `HIGH_GROWTH`; `GROWTH_WIDE`; `HELD_3`; `HELD_BOTH`; `FALLING`; `HOLD_INPUT` (the
  owner's `path.hold` of 10%); `HOLD_AT_TERMINAL` (of 3%); `DOLLAR_RAMP`; `DEEP_LOSS`; `NO_PROFIT`
  (the owner's target margin of −5%); `MARGIN_AT_5`, `DOLLAR_RAMP_AT_5` and `DOLLAR_RAMP_AT_12`
  (under `AT_5` and `AT_12`); `EXTRAS` (committed shares, a value outside and a minority
  interest); `IN_SEK`; and `ALL`.
  The test of the shapes holds `ALL` to the server's keys as it holds `valuation_answers.ALL`.

The words. A formula line is the label FORMULA; a numbers line the label NUMBERS, or YEAR n for
the picked year. In the examples the figures are HGCO's style, not its numbers; each test
builds its expected line from the record with `support.valuation_panel`'s formats. A sales to
capital reads "1.15x" in a numbers line and "1.15" in a sentence.

| Step | The lines |
|---|---|
| 1. Revenue of year 1 | "Year 1 is the next twelve months." FORMULA "NTM revenue"; NUMBERS "$12,400M, the NTM revenue in the inputs". FORMULA "growth of year 1 = NTM revenue ÷ revenue of the last twelve months − 1"; NUMBERS "$12,400M ÷ $10,000M − 1 = 24.0%" |
| 2. Revenue growth of each year | One sentence of three parts (below). FORMULA "years 6 to 10: terminal growth + (growth held after year 3 − terminal growth) × (10 − year) ÷ 5". The year's line (below) |
| 3. Revenue of each year | FORMULA "revenue of the year before × (1 + revenue growth)"; YEAR 1 "$12,400M, from step 1"; another year "$19,200M × (1 + 15.0%) = $22,080M" |
| 4. Operating margin of each year | "The margin moves in a straight line from the margin of the last twelve months, −9.0%, to the target margin in year 10." and, where the convergence year is before the last year, " Later years keep the target margin." FORMULA "trailing margin + (target margin − trailing margin) × year ÷ 10"; YEAR 4 "−9.0% + (20.0% − (−9.0%)) × 4 ÷ 10 = 2.6%". The 10 is the convergence year, and a year after it reads the line at the convergence year: with a convergence year of 5, YEAR 7 "−9.0% + (20.0% − (−9.0%)) × 5 ÷ 5 = 20.0%" |
| 5. Operating profit and tax of each year | FORMULA "operating profit = revenue × operating margin"; YEAR 4 "$22,080M × 2.6% = $574.1M". Then the tax lines (below) |
| 6. Reinvestment of each year | "The company pays for the revenue the next year adds, at the sales to capital in the inputs: 2.50 of revenue for each 1 of new capital. Year 10 pays for the terminal growth at the terminal return." The terminal return's lines (below). FORMULA "years 1 to 9: (revenue of the next year − revenue) ÷ sales to capital"; YEAR 4 "($25,392M − $22,080M) ÷ 2.50x = $1,324.8M", or "$0M: the revenue of year 5 is not higher"; no year line with year 10 picked. FORMULA "year 10: profit after tax of year 10 at the full tax rate × terminal growth ÷ terminal return"; YEAR 10 "$5,790.2M × 3.0% ÷ 9.0% = $1,930.1M" |
| 7. Free cash flow of each year, and its value today | FORMULA "free cash flow = profit after tax − reinvestment"; the year's numbers. Where it is below zero: "Year 4 spends more than it earns. The value counts the shortfall." FORMULA "value today = free cash flow ÷ (1 + hurdle rate) ^ year"; the year's numbers |
| 8. Value of the years after year 10 | The sentence on year 10's tax, where one applies (below). FORMULA "profit after tax of year 10 at the full tax rate × (1 + terminal growth) × (1 − terminal growth ÷ terminal return) ÷ (hurdle rate − terminal growth)"; NUMBERS. FORMULA "value today = that value ÷ (1 + hurdle rate) ^ 10"; NUMBERS |
| 9. Value of the business, and the owners’ part | FORMULA "value of the business = value today of the 10 years + value today after year 10"; NUMBERS. FORMULA "owners’ part = value of the business − debt − minority interest + cash"; NUMBERS |
| 10. Value a share | FORMULA "owners’ part ÷ (diluted shares + committed shares) + value outside the business"; NUMBERS "$23,733.7M ÷ (100M + 0M) + $0.00 = $237.34". In another currency: FORMULA "value a share in US dollars = value a share ÷ exchange rate"; NUMBERS. Not valued: "The value is not above zero, so Fairband gives no value for this company." |

Step 2's sentence:

| Part | When | The words |
|---|---|---|
| The analysts | both years `analysts` | "Years 2 and 3 take the analysts’ growth." |
| | year 3 `held` | "Year 2 takes the analysts’ growth. The analysts give no growth for year 3, which holds the growth of the year before." |
| | year 2 `held`, year 3 `analysts` | "Year 3 takes the analysts’ growth. The analysts give no growth for year 2, which holds the growth of the year before." |
| | both `held` | "The analysts give no growth for years 2 and 3, which hold the growth of year 1." |
| The hold | `hold_source` `year-3` | "Years 4 and 5 grow at the growth held after year 3, which is the growth of year 3." |
| | `cap` | "Years 4 and 5 grow at the growth held after year 3, which Fairband caps at 15.0% for a company of this size: the growth of year 3 is 20.0%." |
| | `input` | "Years 4 and 5 grow at the growth held after year 3." |
| The fade | the held rate above the terminal growth | "Years 6 to 10 fall in equal steps to the terminal growth in year 10." |
| | below it | "Years 6 to 10 rise in equal steps to the terminal growth in year 10." |
| | equal to it | "Years 6 to 10 grow at the terminal growth." |

Step 2's year line, by the year's source: `first` "24.0%, from step 1"; `analysts` "23.1%, the
revenue growth of year 2 in the inputs"; `held` "23.1%, the growth of year 2: the analysts give
no growth for year 3"; `hold` "15.0%, the growth held after year 3 in the inputs"; `fade` "3.0% +
(15.0% − 3.0%) × (10 − 7) ÷ 5 = 10.2%".

The tax lines. Where a year of the record has a loss: "A year with a loss pays no tax. The loss
is carried forward and comes off later profits before they are taxed." and FORMULA "tax =
(operating profit − losses carried forward) × tax rate"; else FORMULA "tax = operating profit ×
tax rate". The year's line: a loss year "$0M: year 4 makes a loss"; with a loss in the record
"($574.1M − $574.1M) × 21.0% = $0M", the second figure the year's `lossUsed`; else "$574.1M ×
21.0% = $120.6M". Then FORMULA "profit after tax = operating profit − tax" and the year's
numbers.

The terminal return's lines. A Narrow moat: "On a Narrow moat the terminal return is the hurdle
rate, 9.0%."; no moat: "With no moat the terminal return is the hurdle rate, 9.0%." A Wide moat:
FORMULA "return on new capital at the target margin = target margin × (1 − tax rate) × sales to
capital"; NUMBERS "20.0% × (1 − 21.0%) × 1.31x = 20.8%"; FORMULA "terminal return, Wide moat =
that return, at least the hurdle rate, at most the hurdle rate + 4 points"; NUMBERS "20.8%, at
least 9.0%, at most 9.0% + 4.0% = 13.0%".

The sentence on year 10's tax. Where year 10's operating profit is not above zero: "Year 10
makes no profit, so it pays no tax: −$1,758.6M." Else, where year 10 uses a carried loss:
"Losses carried forward still lower the tax of year 10. The years after it pay the full tax
rate: $7,329.4M × (1 − 21.0%) = $5,790.2M." Else none.

The dollar ramp. Step 4 is "Operating profit and margin of each year": "The loss of the last
twelve months is larger than the revenue. So the operating profit moves in money, in a straight
line from −$15,000M to the target margin’s share of the revenue of year 10." FORMULA "operating
profit = trailing operating profit + (target margin × revenue of year 10 − trailing operating
profit) × year ÷ 10"; the year's numbers; where the convergence year is before the last year, a
second FORMULA "years 6 to 10: target margin × revenue", and a later year's numbers follow it.
The revenue's year is the record's `rampYear`, and the divisor is the convergence year: with a
convergence year of 12 the line ends "× year ÷ 12" on the revenue of year 10. Then FORMULA
"operating margin = operating profit ÷ revenue" and the year's numbers. Step 5 is then "Tax of
each year", the tax lines alone.

The table: Year, Revenue growth, Revenue, Operating margin, Operating profit, Profit after tax,
Reinvestment, Free cash flow, Value today; one row a year, the picked row `is-picked`; the row
"After year 10" with the terminal value under Free cash flow and its value today under Value
today; the total "Value of the business".

- [ ] **Step 1: Write the failing tests** in `tests/web/test_company_valuation_revenue.py`, in
  the manner of `test_the_eight_steps_with_year_4_picked`: every expected line built from the
  record.
  - `test_the_ten_steps_with_year_4_picked` on `HIGH_GROWTH`: the ten titles in order, every
    line of every step, each result in its own `b` element, and the last step's result
    `money(shown["value"]["reviewed"])`.
  - `test_year_1_and_year_10` on `HIGH_GROWTH`: step 2's and step 3's year 1 lines; step 6 with
    year 10 picked has the one year line.
  - `test_the_table_of_the_ten_years`: the nine heads, ten rows, the picked row, the two last
    rows; closed, no table and the link "Show the years".
  - One test for each row of step 2's table, on `HIGH_GROWTH`, `HELD_3`, `HELD_BOTH`, `FALLING`,
    `HOLD_INPUT` and `HOLD_AT_TERMINAL`, and one for each kind of year line. The row "year 2
    `held`, year 3 `analysts`" is drawn on `HELD_BOTH` with year 3's `growthSource` set to
    `analysts` by the test: the engine gives it under an override alone.
  - `test_the_tax_lines_with_losses` on `DEEP_LOSS` (a loss year picked, and a later year), and
    `test_the_sentence_on_year_10_s_tax` on `DEEP_LOSS` and `NO_PROFIT`.
  - `test_a_year_before_a_fall_reinvests_nothing` on `FALLING`.
  - `test_the_terminal_return_on_a_wide_moat` on `GROWTH_WIDE`, with no moat on `HIGH_GROWTH`,
    and on a Narrow moat on `HIGH_GROWTH` with the record's `moat` set by the test.
  - `test_a_convergence_year_before_and_after_the_last_year`: step 4 on `MARGIN_AT_5` at years 4
    and 7; on `DOLLAR_RAMP_AT_5` the second formula and a later year's numbers; on
    `DOLLAR_RAMP_AT_12` the revenue of year 10 and "÷ 12".
  - `test_the_dollar_ramp_s_two_steps` on `DOLLAR_RAMP`, and
    `test_a_refused_value_shows_its_steps_and_one_sentence` on it: step 10's last line, and a
    negative owners' part in brackets (Review Focus 4).
  - `test_committed_shares_a_value_outside_and_a_minority_interest` on `EXTRAS`;
    `test_a_company_in_another_currency_ends_in_us_dollars` on `IN_SEK`.
  - `test_no_figure_reads_minus_zero_and_no_symbol_of_the_method_stands_in_a_line`
    (Review Focus 4), parametrised over `ALL` at years 1, 4 and 10: no "−$0M", "−0.0%" or "−0M";
    none of the Global Constraints' symbols as a word.
  - Through `valuation.mjs`: `test_a_trial_that_turns_the_value_keeps_the_panel_and_the_year`
    (Review Focus 2: `DOLLAR_RAMP` shown with year 7 picked, then a trial answering
    `HIGH_GROWTH`, then one answering `DOLLAR_RAMP`: the sentence is there, gone, there, and the
    select reads 7 each time); `test_a_stage_change_with_year_12_picked_draws_year_10`
    (Review Focus 3: `valuation_answers.MATURE` with year 12, then a trial answering
    `HIGH_GROWTH`).
  - In `test_valuation_api.py`, `test_the_formulas_panel_draws_the_server_s_answers` gains
    HGCO's read and a trial of a −5% target margin on it.

- [ ] **Step 2: Run them and see them fail.**
  Run: `uv run pytest -q tests/web/test_company_valuation_revenue.py`
  Expected: FAIL: no panel is drawn for the route.

- [ ] **Step 3: Write the script and register it in the page.** Read the mockup's `words.js`
  for a line this task does not spell out; where the two differ, this task is right (the
  design's 5.6).

- [ ] **Step 4: Look at it in the headless browser**, on a scratch server of a copy of the
  store (the Global Constraints): a High Growth company at years 1, 4 and 10, a company on the
  dollar ramp, a refused one and one in another currency, at 1,440 px, in both themes. Name the
  companies in the report. The controller supplies the scratch server; an implementer without
  one says so and does not start one on the live data.

- [ ] **Step 5: Run the full check and commit**

```bash
git add -A
git commit -m "Show how a High Growth or a Young Growth company's value is calculated on the Valuation tab, ten steps from the revenue of year 1 to the value a share with the table of the years, and the same steps under one sentence where the value is not above zero."
```

---

### Task 7: The page: the Decline route's eleven steps

**Files:**
- Modify: `src/fairband/web/static/company_valuation_revenue.js`,
  `tests/support/valuation_answers_revenue.py`, `tests/web/test_company_valuation_revenue.py`,
  `tests/web/test_valuation_api.py`

**Interfaces:**
- Consumes: Task 6's shared pieces; `decline_steps`' record; Task 2's cases.
- Produces: `valuationRoutes['decline']`; the answers `DECLINE`, `NET_CASH`, `NO_INTEREST`,
  `NO_DEBT_LINE`, `FLOOR`, `NO_FLOOR`, `ON_TREND`, `YEAR_5`, `YEAR_3_HELD`, `YEAR_4_ALONE`,
  `ZERO_RATE` (the owner's decline rate of 0), `LOSSES`, `LOSSES_NET_CASH`, `TRAILING_MARGIN`,
  `FOUR_MARGINS`,
  `DECLINE_EXTRAS` (committed shares, a value outside and a minority interest) and
  `DECLINE_IN_SEK`, added to `ALL`.

| Step | The lines |
|---|---|
| 1. Revenue of year 1 | Task 6's step 1. On the trend: "The analysts give no usable revenue. Year 1 shrinks at the decline rate from the revenue of the last twelve months." FORMULA "revenue of the last twelve months × (1 + decline rate)"; NUMBERS "$1,000M × (1 + (−4.0%)) = $960M" |
| 2. Revenue growth of each year | One sentence of two parts (below). FORMULA "years 4 to 10: decline rate × (10 − year) ÷ (10 − 3)", the 3 the analysts' last year and the 4 the year after it; absent where the analysts reach year 10. The year's line (below) |
| 3. Revenue of each year | Task 6's step 3 |
| 4. Operating profit and tax of each year | "The operating margin is the same in every year: 8.0%, the median of the last 5 fiscal years." With fewer than five margins read: "…, the median of the 4 fiscal years, of the last five, that have a margin." On the trailing margin: "…: 8.0%, the margin of the last twelve months." FORMULA "operating profit = revenue × operating margin"; the year's numbers. Task 6's tax lines |
| 5. Capital released and reinvested in each year | "A year whose revenue falls needs less capital, and the company gets back 60% of it. A year whose revenue grows pays for the added revenue." FORMULA "capital released = (revenue of the year before − revenue) ÷ sales to capital × 60%"; YEAR 4 "($912.7M − $881.4M) ÷ 2.00x × 60% = $9.4M", or "$0M: the revenue of year 4 does not fall". FORMULA "reinvestment = (revenue − revenue of the year before) ÷ sales to capital"; the year's numbers, or "$0M: the revenue of year 4 does not grow". Year 1's year before is the last twelve months |
| 6. Free cash flow of each year, and its value today | Task 6's step 7 with FORMULA "free cash flow = profit after tax − reinvestment + capital released" |
| 7. Value of the years after year 10 | "After year 10 the business neither grows nor shrinks." Task 6's sentence on year 10's tax. FORMULA "profit after tax of year 10 at the full tax rate ÷ hurdle rate"; NUMBERS. The value today's pair |
| 8. Value as a going concern | Task 6's pair of the value of the business. FORMULA "going-concern value a share = (value of the business − debt − minority interest + cash) ÷ (diluted shares + committed shares)"; NUMBERS |
| 9. The floor: net current assets | With no figure: "The newest balance sheet does not give the net current assets, so no floor applies." Else: "What the owners would keep if the company sold its current assets and paid every liability." FORMULA "floor a share = (current assets − total liabilities − minority interest) ÷ (diluted shares + committed shares)"; NUMBERS; then one of "The floor is above the going-concern value, so the value takes the floor, $6.00.", "The floor is not above zero, so it does not apply.", "The floor is not above the going-concern value, so it does not apply." |
| 10. The chance of distress | Below |
| 11. Value a share | "The value before distress is the going-concern value, $5.07." or "The value before distress is the floor, $6.00." FORMULA "value before distress × (1 − chance of distress) + distress-sale value × chance of distress + value outside the business"; NUMBERS "$5.07 × (1 − 5.0%) + $2.64 × 5.0% + $0.00 = $4.95". With no chance: FORMULA "value before distress + value outside the business"; NUMBERS. Then Task 6's US dollar pair and its sentence for a value not above zero |

Step 2's sentence. First part: on the trend, "Years 1 to 3 shrink at the decline rate."; else
the years from 2 to the analysts' last year that take the analysts' growth, a run as "Years 2 to
4", two years as "Years 2 and 3", years that are not a run joined by "and" ("Years 2 and 4"),
one year "Year 2", then "take the analysts’ growth." ("takes" for one year); and for each held
year Task 6's sentence. Second part: "From year 4 the decline rate, −4.0%, fades in equal steps
to zero in year 10."; with a decline rate of zero, "The decline rate is 0.0%, so the revenue
stays as it is from year 4."; where the analysts reach year 10, "The analysts reach year 10, so
no year takes the decline rate."

Step 2's year line: `first` and `held` as Task 6; `trend` "−4.0%, the decline rate"; `analysts`
in year 2 or 3 as Task 6, in a later year "1.0%, the analysts’ growth of year 4"; `fade` "−4.0%
× (10 − 6) ÷ (10 − 3) = −2.3%".

Step 10. With no chance: "Fairband cannot rate the company’s debt (no interest expense on
file), so it charges no chance of distress.", the bracket the record's note, and no other line.
With the note "no net debt": "The cash covers the debt, so the chance of distress is 0.0%."
Else: FORMULA "interest cover = revenue of the last twelve months × operating margin ÷ interest
expense of the last twelve months"; NUMBERS "$1,000M × 8.0% ÷ $20M = 4.00"; then "A cover of
4.00 rates A-: a 5.0% chance of distress in ten years.", or, where the rating's operating
profit is not above zero, "An operating profit that is not above zero rates D: a 100.0% chance
of distress in ten years." Then, wherever there is a chance: FORMULA "value a share in a
distress sale = (60% × value of the business + cash − debt − minority interest) ÷ (diluted
shares + committed shares), not below zero"; NUMBERS. A chance under 1% and above zero reads
with two decimals ("0.07%"); any other with one.

The table: Year, Revenue growth, Revenue, Operating profit, Profit after tax, Reinvestment,
Capital released, Free cash flow, Value today; the row "After year 10"; "Value of the
business".

- [ ] **Step 1: Write the failing tests**: `test_the_eleven_steps_with_year_4_picked` on
  `DECLINE`, every line; the table; one test for each case of the tables above on its answer
  (the trend; the first part on `DECLINE`, `YEAR_5`, `YEAR_3_HELD` and `YEAR_4_ALONE`, and
  "Years 2 and 4" on `YEAR_4_ALONE` with year 2's `growthSource` set to `analysts` by the test;
  the three forms of the second part, the third on `YEAR_5` with `consensusYears` set to 10 and
  every later year's source to `analysts` by the test; each year line; the three margins'
  sentences, on `DECLINE`, `FOUR_MARGINS` and `TRAILING_MARGIN`; a year that grows and a year
  that falls in step 5; the four forms of step 9; the four forms of step 10 and the two-decimal
  chance, on a record whose chance the test sets to 0.0007; the two forms of step 11's formula
  and of its opening; the refused value on `LOSSES`, with the sentence on year 10's tax in step
  7 and a distress-sale value of zero in step 10, and on `LOSSES_NET_CASH` a negative value
  before distress in brackets; `DECLINE_EXTRAS`; another currency); `ALL`'s new answers in the
  test of minus zero and symbols. In `test_valuation_api.py`, the panel on the server's answer
  of DCCO.

- [ ] **Step 2: Run them and see them fail.**
  Run: `uv run pytest -q tests/web/test_company_valuation_revenue.py`
  Expected: FAIL: no panel is drawn for the route.

- [ ] **Step 3: Write the route's lists.**

- [ ] **Step 4: Look at it in the headless browser**, as Task 6's Step 4: a Decline company at
  years 1, 4 and 10, one whose floor applies, one with net cash, one refused, one in another
  currency.

- [ ] **Step 5: Run the full check and commit**

```bash
git add -A
git commit -m "Show how a Decline company's value is calculated on the Valuation tab, eleven steps from the run-off's revenue to the going-concern value, the floor, the chance of distress and the value a share."
```

---

### Task 8: The page: what the price of a Start-up needs

**Files:**
- Modify: `src/fairband/web/static/company_valuation_revenue.js`,
  `tests/support/valuation_answers_revenue.py`, `tests/web/test_company_valuation_revenue.py`,
  `tests/web/test_valuation_api.py`

**Interfaces:**
- Consumes: Task 6's shared pieces; `start_up_steps`' record; Task 3's cases.
- Produces: `valuationRoutes['start-up']`; the answers `START_UP`, `START_UP_WIDE`,
  `NET_CASH_COVERS`, `WORTH_IT`, `NO_PEERS`, `NO_MARKET_CAP`, `OUT_OF_REACH`, `NOT_BURNING`,
  `NO_CASH`, `NO_TRAILING`, `START_UP_EXTRAS` (committed shares and a minority interest) and
  `START_UP_IN_SEK`, added to `ALL`.

The panel's title is "What the price needs". Its first line, before step 1, in every case:
"Fairband gives no value for a Start-up: its revenue history is too short for a forecast. These
steps show the revenue the company needs in year 10 for today’s price to equal the value of the
business."

With `needs` `revenue`, eight steps:

| Step | The lines |
|---|---|
| 1. What the price pays for the business | FORMULA "market cap + debt + minority interest − cash"; NUMBERS "$2,000M + $0M + $0M − $300M = $1,700M" |
| 2. Revenue needed in year 10 | "Fairband searches for the revenue of year 10 at which the business is worth the amount of step 1. Every step below runs at that revenue. The revenue moves in a straight line to it from the revenue of the last twelve months, $0M." With no revenue on file the last sentence ends "…in a straight line to it from zero: no revenue of the last twelve months is on file." YEAR 10 "revenue needed = $1,725.7M". FORMULA "trailing revenue + (revenue of year 10 − trailing revenue) × year ÷ 10"; the year's numbers |
| 3. Operating profit and tax of each year | "The operating profit moves in a straight line from the operating profit of the last twelve months, −$50M, to the target margin’s share of the revenue of year 10." From the fiscal year: "…from the operating profit of the last fiscal year, −$50M, to the target margin’s share of the revenue of year 10: the last twelve months give none." FORMULA "starting operating profit + (target margin × revenue of year 10 − starting operating profit) × year ÷ 10"; the year's numbers. Task 6's tax lines |
| 4. Reinvestment of each year | Task 6's step 6 with the opening "The company pays for the revenue the next year adds, at the mature peers’ sales to capital: 1.50 of revenue for each 1 of new capital. Year 10 pays for the terminal growth at the terminal return." |
| 5. Free cash flow of each year, and its value today | Task 6's step 7 |
| 6. Value of the years after year 10 | Task 6's step 8 |
| 7. Value of the business at that revenue | Task 6's pair of the value of the business; then "This is the amount of step 1, so the search of step 2 ends at this revenue." |
| 8. The cash beside it | FORMULA "net cash a share = (cash − debt − minority interest) ÷ (diluted shares + committed shares)"; NUMBERS. With no cash figure on file: "No cash figure is on file, so the cash counts as zero." The burn's sentence (below) |

The burn's sentence: `burning` with a cover, "The company burned $75M in the last twelve
months. Its cash covers 4.0 years of that."; `burning` with no cover, "The company burned $75M
in the last twelve months. No cash figure is on file, so no cover is given."; `not burning`,
"The company did not burn cash in the last twelve months."; `unknown`, "The cash flow of the
last twelve months is not on file, so no burn is shown."

With another `needs` the panel has no years: the first line; step 1 where `pricePays` is a
number; one sentence; then the step "The cash beside it", numbered next after step 1, or 1
without it. The sentence: `net-cash`, "The net cash covers the price, so the price needs no
revenue."; `nothing`, "The business is worth this amount or more with no revenue in year 10, so
the price needs no revenue."; `unknown`, "Fairband cannot work out the revenue the price needs:
no revenue reaches the price.", the words after the colon the record's reason.

The table: Year, Revenue, Operating profit, Profit after tax, Reinvestment, Free cash flow,
Value today; the row "After year 10"; "Value of the business at that revenue".

- [ ] **Step 1: Write the failing tests**: `test_the_eight_steps_of_what_the_price_needs` on
  `START_UP`, the title, the first line and every line; the table; one test for each other
  `needs` (its lines, the numbering, no year select, no table, no link); each form of step 2's
  and step 3's sentence; the four burn sentences and the cash not on file; a Wide moat's
  terminal return in step 4; `START_UP_EXTRAS`; another currency;
  `test_a_panel_with_no_years_leaves_the_picked_year_alone` through `valuation.mjs` (Review
  Focus 1: `NO_PEERS` shown, then `valuation_answers.MATURE`: its select reads 4); `ALL`'s new
  answers in the test of minus zero and symbols. In `test_valuation_api.py`, the panel on the
  server's answer of SUCO.

- [ ] **Step 2: Run them and see them fail.**
  Run: `uv run pytest -q tests/web/test_company_valuation_revenue.py`
  Expected: FAIL: no panel is drawn for the route.

- [ ] **Step 3: Write the route's lists.**

- [ ] **Step 4: Look at it in the headless browser**, as Task 6's Step 4: a Start-up company at
  years 1, 4 and 10, and one whose requirement has a reason.

- [ ] **Step 5: Run the full check and commit**

```bash
git add -A
git commit -m "Show what the price of a Start-up needs on the Valuation tab: what the price pays for the business, the revenue it needs in year 10 with the ramp at that revenue, or why it needs none, and the net cash a share with the burn."
```

---

### Task 9: The documents, the backlog and the acceptance

**Files:**
- Modify: `docs/backlog.md`, the design's status paragraph and a new closing section "The
  build and the acceptance"

- [ ] **Step 1: The backlog.** Move B-373 to Done with the commits that closed it. In B-380's
  row, say that the opening of step 2 on the three routes reads the same way (the design's 5.6).
  Move the plan's deferred minors and parked findings there, one row per file or theme.

- [ ] **Step 2: Run the full check.** Expected: PASS.

- [ ] **Step 3: The acceptance (the design's section 8).** Every wait has a time limit, and each
  report gives exact numbers, the conclusion first. No step calls a vendor.
  1. Copy the live database with SQLite's backup API, the source opened `mode=ro`, into a
     scratch folder. Limit: 20 minutes.
  2. Two revalues of the one copy, by main and by the built code, with the scripts kept outside
     the repository from part 1's acceptance. Limit: 15 minutes each. Any snapshot that differs
     stops the acceptance.
  3. The census: the mockup's `census.py`, its keys changed to the built record's, on a scratch
     server of the copy on port 8499 with `--no-schedule` and an empty configuration folder.
     Each valued row's last step equals its stored value, each sum holds, and the counts of rows
     with steps and without are stated beside the mockup's of 6 Dec 2026 (271 and 30). Limit:
     25 minutes.
  4. Every panel of the census's rows drawn in the headless browser at years 1, 4 and 10: no
     console error, no "undefined", "NaN" or "null" in a panel's text, a figure on each side of
     each sign. Limit: 40 minutes.
  5. The design's steps 4 to 6: CRWD, TGT, RVMD, RIVN, LI, ABCL, GME and ACHR read; a trial of a
     higher target margin on RIVN; GOOG's panel as before.
  6. Record the readout in the design's closing section: each step, its figures, pass or fail,
     and each ruling the build made.

- [ ] **Step 4: Commit** the documents with the readout.

```bash
git add -A
git commit -m "Close B-373 in the backlog, widen B-380 to the three routes and record the build's rulings and the acceptance's readout in the design of the Valuation tab's part 2."
```

- [ ] **Step 5: The founder's look.** Give him the scratch server's address. He judges the tab
  in his browser. Ask for the merge and the restart of `fairband.service` together: between the
  two the live page would draw new page files against the old server. The push waits for his
  word too.

---

## What this plan leaves out

- A panel for a company refused before its arithmetic (the design's D3).
- The Decline route's Terminal growth row and its margin as an input (B-384), and the Value
  panel's line beside a Start-up's refusal (B-385).
- The step-2 opening under an owner's or an agent's growth step (B-380).
- The cross-check, the sensitivities, the figures at the price and the distress signals (the
  design's non-goals).
