# The Quality Rank Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Each company gets a mechanical Quality rank from 0 to 100 with five parts, shown on the Screen as a bar of five segments and on the company page as a block of five bars.

**Architecture:** A pure module, `engine/quality.py`, reads one company's record and ranks a population. The value step of every refresh that values writes the company's record to a table of its own, and a new stage, `quality`, ranks every stored record after the value stage. The Screen's rows and the company's detail read the stored ranks; the page computes nothing but a whole number and a count of segments.

**Tech Stack:** Python 3.13, FastAPI, sqlite; plain JavaScript on the vendored React 18 and the design system's bundle; node and the cached Playwright Chromium for the look.

**Spec:** `docs/superpowers/specs/2026-12-27-quality-rank-design.md` (below, "the design"; section numbers are its own). Read it first.

**Departures made while planning**, each written into the design in this plan's commit:

1. The column's help is two sentences of 155 characters. `test_every_column_has_its_sentences` holds every help to 160 characters and two sentences, so the browser's hover stays a few lines. The design's text had 440 characters; the parts' definitions stay on the company page's rows and on the Methodology page.
2. The row of `docs/method.md` section 11 leads with the Quality version, not with `1.11`. Eight tests read the last row that starts with `| 1.` as the row of `fairband-review/4`.
3. `docs/method.md` section 13 gains no term. `reports/render.py`'s `GLOSSARY` must equal that glossary, and no report cites the rank. Section 17 defines its own terms.
4. Every refresh that values enters the stage `quality`, also where the guard makes no ranking. The run bar shows the stage's own name: `STAGE_WORDS` gains no word.
5. The record holds the cash conversion without its limit. The ranking applies the limit of 1, so the company's detail can show the raw figure.
6. The archive holds no copy of the app's bundle. In it only the brand book, `ScreenTable.md` and the README's note change.

**Changed in the build.** The build changed some names and values of the tasks below, which are left as they were written: the constants `LIMIT_LOW` and `LIMIT_HIGH`, the read `quality_by_ticker` and the test files `tests/store/test_quality.py` and `tests/refresh/test_quality.py` do not exist, among others. The design's decision log, "The build", lists every change.

## Global Constraints

- Work in the worktree `.claude/worktrees/quality-rank`, branch `quality-rank`. The live server reads page files from the main checkout, so no file is saved under the main checkout.
- `uv run` for every command. Before every commit: `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q -n auto`. Run one test or one file without `-n auto`. Do not pipe a check through `tail` in an `&&` chain. A commit of documents alone runs the shorter check of `CLAUDE.md`.
- A commit message is one plain sentence in the imperative and ends with `Co-Authored-By: Claude <model> <noreply@anthropic.com>`, the model that wrote the change, and the session's line where the harness gives one.
- No merge to main, no push and no restart of `fairband.service` without the founder's word. The repository is public.
- A server started for a check runs with `fairband serve --no-schedule`, on a scratch store or a copy of the live one, on a spare port.
- Never commit vendor data: every fixture is synthetic. Never print, log or store a key. The acceptance's outputs hold real figures and stay outside the repository, except the worked numbers of one company in the two method documents.
- Every file a test reads as text is read with `encoding="utf-8"`: the CI runs on Windows too.
- No vendor call is added. No value, level, designation, flag or moat class changes: `METHOD_VERSION` stays `fairband-mechanical/1.11` and the policy stays v20.
- `docs/method.md` and the Methodology page change in the commit of every task that changes `engine/quality.py` or the run (Tasks 1, 2 and 4).
- The exact names: `QUALITY_VERSION = "fairband-quality/1"`; the parts `returns`, `stability`, `cash_conversion`, `dilution`, `safety` in Python and `returns`, `stability`, `cashConversion`, `dilution`, `safety` in JSON, shown as Returns, Stability, Cash conversion, Dilution, Safety; the stage `quality`; the tables `quality_rankings` and `quality`; the migration `018_quality.sql`; the row's fields `quality`, `qualityParts`, `qualityNote`; the detail's `quality`; the column's key `quality` and head "Quality".
- Page text is written for equity investors. On the Methodology page a sentence has 25 words or fewer, the new section holds no `<code>` element, and it does not say "P/E".
- Brand book: tokens only, no hard-coded colour or radius; sentence case; numbers in mono; no motion; no red and green.
- Dispatched subagents, reviewers included, run on Opus 5.5 at xhigh (the founder, 2026-11-10).

## Review Focus

1. **A population of one company, or of none, or with no yearly return.** `statistics.quantiles` raises on fewer than two points. A ranking of one company gives it 100 in every part, and a ranking of none is empty; neither raises. Tests in Task 2 (`test_one_company_ranks_alone`, `test_a_population_with_no_yearly_return_has_no_limits`, `test_no_company_gives_an_empty_ranking`).
2. **A store at migration 018 with no ranking yet**, the state right after the restart. Every row has `quality` null, a sort on `quality` answers 200, and the detail has `quality` null. Tests in Task 5 (`test_a_store_with_no_ranking_answers_no_rank`).
3. **A scoped refresh before any ranking**, and a refresh that a 429 or a cancel stopped. No ranking rests on a few companies, and the refresh ends as it did before. Tests in Task 4 (`test_a_scoped_refresh_with_no_ranking_on_file_makes_none`, `test_a_stopped_full_refresh_ranks_only_over_a_ranking_on_file`, `test_a_cancelled_refresh_makes_no_ranking`).
4. **A figure JSON cannot hold.** A capital sum at or below zero ranks above or below all companies. The record stores a word, never an infinity, and a record written and read back ranks the same. Test in Task 3 (`test_a_record_with_a_capital_case_reads_back_and_ranks_the_same`).
5. **A browser with no storage, or a saved list from before the column.** The page still draws, and a saved list gains the column once: a reader who then removes it does not get it back. Tests in Task 6 (`test_a_saved_list_gains_the_quality_column_once`, `test_a_removed_quality_column_stays_removed`, `test_the_columns_load_with_no_storage`).

## File Map

| File | Responsibility |
|---|---|
| Create `src/fairband/engine/quality.py` | The record of one company and the ranking of a population. Pure: no store, no web |
| Create `src/fairband/store/migrations/018_quality.sql`, `src/fairband/store/quality.py` | The two tables, their writes and reads |
| Create `src/fairband/refresh/quality.py`; modify `src/fairband/refresh/run.py` | A company's record from its inputs and its annual lines; the stage `quality` |
| Create `src/fairband/web/quality.py`; modify `src/fairband/web/rows.py`, `web/app.py`, `mcp/server.py` | The row's three fields, the detail's `quality`, the tools' words |
| Modify `static/design-system/components/bundle.js`, `bundle.css`, `index.d.ts`, `static/app.js` | The column, its bar and tooltip, its help, the default list, the saved list |
| Modify `static/company_overview.js`, `static/index.html` | The block and its rules |
| Modify `static/methodology.html`, `docs/method.md` | Section 17 and the page's section |
| Modify `CLAUDE.md`, `docs/design-system/fairband-design-system_4.tar.gz`, `docs/backlog.md`, the design | The brand book's sentence, `ScreenTable.md`, the README's note, the backlog |
| Create `tests/engine/test_quality.py`, `tests/store/test_quality.py`, `tests/refresh/test_quality.py`, `tests/web/test_quality_api.py`, `tests/web/test_quality_column.py`, `tests/web/test_quality_block.py`, `tests/support/quality.py`; modify the tests each task names | The tests |

---

### Task 1: A company's record

**Files:**
- Create: `src/fairband/engine/quality.py`
- Test: `tests/engine/test_quality.py`
- Modify: `docs/method.md`, `src/fairband/web/static/methodology.html`, `tests/test_method_doc.py`, `tests/web/test_methodology.py`, `tests/web/test_company_reads.py`, `tests/mcp/test_server.py`

**Interfaces:**
- Consumes: `fairband.engine.roic.RoicYear` (`year`, `nopat`, `average_capital`).
- Produces, in `engine/quality.py`:
  - `QUALITY_VERSION = "fairband-quality/1"`; `PARTS = ("returns", "stability", "cash_conversion", "dilution", "safety")`.
  - `MIN_YEARS = 5`, `CONVERSION_YEARS = 10`, `PROFIT_YEARS = 3`, `PROFIT_MIN = 2`, `SHARE_SPANS = (5, 4, 3)`, `COVER_YEARS = 3`, `COVER_MIN = -1.0`, `COVER_MAX = 1.0`.
  - `REASONS`: the five sentences of the design's 8.4, in its order, verbatim.
  - `QualityYear` (frozen dataclass): `year: int`, then, each `float | None = None`: `gross_profit`, `total_assets`, `cfo`, `capex` (FMP's sign), `stock_pay`, `net_income`, `shares_diluted`, `short_term_debt`, `long_term_debt`; and `balance: bool = False`, whether the year has an annual balance sheet.
  - `KeptYear` (frozen dataclass): `year: int`, `nopat: float`, `capital: float`.
  - `Record` (frozen dataclass): `years: tuple[KeptYear, ...]` (every kept year given, at most ten, oldest first); `differential: float`; `return_on_capital: float | None`; `capital_case: Literal["above", "below"] | None`; `gross_profitability: float | None`; `cash_conversion: float | None` (not limited); `conversion_loss: bool`; `conversion_years: int`; `share_change: float | None`; `share_span: int | None`; `debt_cover: float | None`.
  - `read_company(kept: Sequence[RoicYear], years: Sequence[QualityYear], differential: float) -> Record`. `years` is oldest first.
  - `reason(record: Record) -> str | None`: the first sentence of `REASONS` that holds, `None` for a company with every measure.

The rules are the design's 8.1 and 8.2. Three points the signature leaves open:
- With fewer than `MIN_YEARS` kept years `return_on_capital` and `capital_case` are both `None`. With a capital sum at or below zero `return_on_capital` is `None` and `capital_case` is `"above"` where the NOPAT sum is above zero, else `"below"`.
- With a net income sum at or below zero over `MIN_YEARS` years or more, `cash_conversion` is `None` and `conversion_loss` is true. With fewer years both are empty and `reason` gives `REASONS[2]`.
- `reason` reads: fewer than five kept years; `gross_profitability is None`; `cash_conversion is None and not conversion_loss`; `share_change is None`; `debt_cover is None`.

- [ ] **Step 1: Write the failing tests** in `tests/engine/test_quality.py`. Two helpers and the assertions:

```python
def kept(nopats: Sequence[float], capital: float = 100.0, first: int = 2016) -> list[RoicYear]:
    return [RoicYear(first + i, n, capital, n / capital if capital else None) for i, n in enumerate(nopats)]

def full(year: int, **changes: Any) -> QualityYear:
    lines = dict(gross_profit=40.0, total_assets=100.0, cfo=30.0, capex=-10.0, stock_pay=2.0,
                 net_income=20.0, shares_diluted=100.0, short_term_debt=10.0, long_term_debt=40.0,
                 balance=True)
    return QualityYear(year, **(lines | changes))

TEN = [full(y) for y in range(2016, 2026)]

def test_the_return_on_capital_is_the_ratio_of_the_sums() -> None:
    record = read_company(kept([10, 20, 30, 40, 50]), TEN, 0.0)
    assert record.return_on_capital == pytest.approx(0.30)
    assert record.years == tuple(KeptYear(2016 + i, n, 100.0) for i, n in enumerate([10.0, 20, 30, 40, 50]))
    assert reason(record) is None

def test_fewer_than_five_kept_years_give_the_first_reason() -> None:
    record = read_company(kept([10, 20, 30, 40]), TEN, 0.0)
    assert (record.return_on_capital, record.capital_case) == (None, None)
    assert reason(record) == "fewer than five years of return on capital"

@pytest.mark.parametrize(("nopat", "case"), [(5.0, "above"), (-5.0, "below"), (0.0, "below")])
def test_a_capital_sum_at_or_below_zero_is_a_case(nopat: float, case: str) -> None:
    record = read_company(kept([nopat] * 5, capital=-10.0), TEN, 0.0)
    assert (record.return_on_capital, record.capital_case) == (None, case)
    assert reason(record) is None

def test_gross_profitability_is_the_mean_of_the_last_three_years() -> None:
    years = TEN[:7] + [full(2023, gross_profit=30.0), full(2024, gross_profit=40.0), full(2025, gross_profit=50.0)]
    assert read_company(kept([20] * 5), years, 0.0).gross_profitability == pytest.approx(0.40)

def test_gross_profitability_needs_two_of_the_three_years() -> None:
    years = TEN[:7] + [full(2023, total_assets=0.0), full(2024, gross_profit=None), full(2025)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert record.gross_profitability is None
    assert reason(record) == "no gross profit or total assets on file"

def test_the_cash_conversion_reads_the_last_ten_years_with_no_limit() -> None:
    old = full(2015, net_income=1e9)
    record = read_company(kept([20] * 5), [old, *TEN], 0.0)
    assert record.cash_conversion == pytest.approx(0.9)        # (30 - 10 - 2) / 20
    assert (record.conversion_years, record.conversion_loss) == (10, False)
    rich = [full(y, cfo=60.0) for y in range(2016, 2026)]
    assert read_company(kept([20] * 5), rich, 0.0).cash_conversion == pytest.approx(2.4)

def test_stock_pay_not_presented_counts_as_nil() -> None:
    years = [full(y, stock_pay=None) for y in range(2016, 2026)]
    assert read_company(kept([20] * 5), years, 0.0).cash_conversion == pytest.approx(1.0)

def test_a_net_income_sum_at_or_below_zero_is_a_loss() -> None:
    years = [full(y, net_income=-5.0) for y in range(2016, 2026)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.cash_conversion, record.conversion_loss) == (None, True)
    assert reason(record) is None

def test_four_years_of_cash_flow_give_the_third_reason() -> None:
    years = [full(y, cfo=None) for y in range(2016, 2022)] + TEN[6:]
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.cash_conversion, record.conversion_loss, record.conversion_years) == (None, False, 4)
    assert reason(record) == "fewer than five years of cash flow and net income"

def test_the_share_change_reads_five_years_back() -> None:
    years = TEN[:9] + [full(2025, shares_diluted=110.0)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.share_change, record.share_span) == (pytest.approx(math.log(1.1)), 5)

def test_the_share_change_falls_back_to_four_years_and_scales() -> None:
    years = TEN[:4] + [full(2020, shares_diluted=None)] + TEN[5:9] + [full(2025, shares_diluted=110.0)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert (record.share_change, record.share_span) == (pytest.approx(math.log(1.1) * 5 / 4), 4)

def test_the_newest_year_of_the_share_change_is_the_newest_with_a_count() -> None:
    years = TEN[:8] + [full(2024, shares_diluted=110.0), full(2025, shares_diluted=None)]
    assert read_company(kept([20] * 5), years, 0.0).share_span == 5   # 2024 against 2019

def test_no_count_three_years_back_gives_the_fourth_reason() -> None:
    years = [full(y, shares_diluted=None) for y in range(2016, 2024)] + TEN[8:]
    record = read_company(kept([20] * 5), years, 0.0)
    assert record.share_change is None
    assert reason(record) == "no share count three years back"

def test_the_debt_cover_is_limited_year_by_year() -> None:
    years = TEN[:7] + [full(2023, cfo=25.0), full(2024, cfo=300.0), full(2025, cfo=-500.0)]
    # 25 / 50 = 0.5; 300 / 50 is limited to 1; -500 / 50 to -1
    assert read_company(kept([20] * 5), years, 0.0).debt_cover == pytest.approx(0.5 / 3)

def test_a_year_with_no_debt_has_a_cover_of_one() -> None:
    years = TEN[:7] + [full(y, short_term_debt=None, long_term_debt=0.0, cfo=-5.0) for y in (2023, 2024, 2025)]
    assert read_company(kept([20] * 5), years, 0.0).debt_cover == 1.0

def test_no_balance_sheet_in_three_years_gives_the_fifth_reason() -> None:
    years = TEN[:7] + [full(y, balance=False) for y in (2023, 2024, 2025)]
    record = read_company(kept([20] * 5), years, 0.0)
    assert record.debt_cover is None
    assert reason(record) == "no operating cash flow or balance sheet in the last three years"

def test_the_record_keeps_the_last_ten_kept_years_and_the_differential() -> None:
    record = read_company(kept([20] * 12, first=2014), TEN, 0.02)
    assert [y.year for y in record.years] == list(range(2016, 2026))
    assert record.differential == 0.02
```

- [ ] **Step 2: Run them to see them fail.** `uv run pytest -q tests/engine/test_quality.py`. Expected: an import error.
- [ ] **Step 3: Implement** the constants, the three dataclasses, `read_company` and `reason`. The module's docstring states the rules of the design's 8.1 and 8.2 in the code's terms.
- [ ] **Step 4: Run them to see them pass.**
- [ ] **Step 5: Write `docs/method.md`.** The head's table gains the row ``| Quality version | `fairband-quality/1` (`fairband.engine.quality.QUALITY_VERSION`) |`` after the policy's row. A new section, `## 17. The Quality rank`, after section 16, with `### 17.1 What it is` (the design's section 1 in four sentences: a rank of the record, no value reads it, its version, the "quality warnings" of section 8 do not enter it) and `### 17.2 The measures` (the design's 8.1 table and 8.2's rules, and `### 17.6 Known limits`, the design's 8.5). Section 11's table gains the row ``| `fairband-quality/1`, method 1.11, policy v20 | 2026-12-27 | The Quality rank (spec 2026-12-27 quality rank): ... No value moves. |``. Section 12 gains one row a source of the design's section 12. Do not use a word that `tests/test_method_doc.py` bans outside section 11.
- [ ] **Step 6: Pin the document.** In `tests/test_method_doc.py`:

```python
def test_section_17_names_the_quality_rank_s_measures() -> None:
    section = _section(17)
    assert f"`{QUALITY_VERSION}`" in section
    for word in ("Returns", "Stability", "Cash conversion", "Dilution", "Safety"):
        assert word in section, word
    for number in ("last ten fiscal years", "last three fiscal years", "five years before", "at least five"):
        assert number in section, number
    assert f"`{QUALITY_VERSION}`" in _section(11)
    assert not any(line.startswith("| 1.") and QUALITY_VERSION in line for line in _section(11).splitlines())
```

- [ ] **Step 7: Write the Methodology page's section.** In `methodology.html`, after `<section id="flags">` and before the section of the agents: `<section id="quality">` with `<h2 class="title">The Quality rank</h2>`, a paragraph on what the rank is and is not, and `<h3 class="heading">The five parts</h3>` with the parts and their measures as a list. Add `<li><a href="#methodology/quality">The Quality rank</a></li>` to the contents list after the flags' entry. The header comment of the file gains a line on the section. Update the two pinned lists of fourteen sections to fifteen, `quality` after `flags`: `tests/web/test_company_reads.py::test_the_methodology_sections_are_listed` and `SECTIONS` in `tests/mcp/test_server.py`. Add to `tests/web/test_methodology.py`:

```python
def test_the_quality_section_names_the_five_parts() -> None:
    section = _html().split('<section id="quality">')[1].split("</section>")[0]
    assert '<h2 class="title">The Quality rank</h2>' in section
    for word in ("Returns", "Stability", "Cash conversion", "Dilution", "Safety"):
        assert word in section, word
    assert "<code" not in section and "P/E" not in section
```

Use the file's own reader of the page in place of `_html()` if its name differs.

- [ ] **Step 8: Run the full check and commit.** Message: "Add the record of the Quality rank, a company's kept years and its five measures of ten, five and three fiscal years, with section 17 of the method document and the Methodology page's section."

---

### Task 2: The ranking

**Files:**
- Modify: `src/fairband/engine/quality.py`, `tests/engine/test_quality.py`, `docs/method.md`, `src/fairband/web/static/methodology.html`, `tests/test_method_doc.py`

**Interfaces:**
- Consumes: Task 1's `Record`, `reason`.
- Produces, in `engine/quality.py`:
  - `CONVERSION_MAX = 1.0`, `LIMIT_LOW = 0.05`, `LIMIT_HIGH = 0.95`, `GROUP_MIN = 3`.
  - `Rank` (frozen dataclass): `quality`, `returns`, `stability`, `cash_conversion`, `dilution`, `safety` (each `float`, above 0 and at most 100); `years_above: int`; `relative_spread: float | None` (`None` where the mean is at or below zero); `group: str`; `group_kind: Literal["industry", "sector", "all"]`; `group_size: int`; `position: int`.
  - `Ranking` (frozen dataclass): `ranks: dict[str, Rank]`; `reasons: dict[str, str]`; `hurdle: float`; `low: float | None`; `high: float | None`.
  - `rank_population(records: Mapping[str, Record], groups: Mapping[str, tuple[str, str]], hurdle: float) -> Ranking`. `groups` gives a symbol's `(industry, sector)`; a symbol it lacks has `("", "")`. `hurdle` is the policy's `required_return`.

The rules are the design's 8.2 (the two measures of Stability) and 8.3. Points the signature leaves open:
- The population is every record whose `reason` is `None`. The others go to `reasons`.
- `rank(x) = 100 × (members no better than x) ÷ (members)`. A capital case, a loss and a spread with a mean at or below zero rank below, or above, every real figure and tie among themselves.
- The limits are `statistics.quantiles(returns, n=20, method="inclusive")[0]` and `[-1]` over the yearly returns of the population's kept years with capital above zero. With fewer than two such returns both limits are `None`, no return is limited, and a year with capital at or below zero is left out of the spread; a company with no year left has a spread of 0.
- A company's hurdle is `(1 + hurdle) × (1 + record.differential) − 1`.
- The group is the industry where it holds `GROUP_MIN` members of the population or more, else the sector on the same test, else all (`group` is `""`). An empty industry or sector name is no group.
- `group` holds the group's name. `position` is one plus the members of the group with a higher `quality`.

- [ ] **Step 1: Write the failing tests.** A helper builds a record with every measure, to change one field at a time:

```python
def record(**changes: Any) -> Record:
    base = read_company(kept([20] * 5), TEN, 0.0)       # 20% in each of five years
    return replace(base, **changes)

def ranked(records: dict[str, Record], groups: dict[str, tuple[str, str]] | None = None) -> Ranking:
    return rank_population(records, groups or {}, 0.09)

def test_a_rank_is_the_share_of_companies_no_better() -> None:
    changes = {"A": 0.3, "B": 0.1, "C": 0.1, "D": -0.2}                     # a fall is better
    ranks = ranked({s: record(share_change=x) for s, x in changes.items()}).ranks
    assert [ranks[s].dilution for s in "ABCD"] == [25.0, 75.0, 75.0, 100.0]

def test_a_conversion_above_the_limit_ties_at_100() -> None:
    ranks = ranked({"A": record(cash_conversion=1.2), "B": record(cash_conversion=2.8),
                    "C": record(cash_conversion=0.5)}).ranks
    assert [ranks[s].cash_conversion for s in "ABC"] == [100.0, 100.0, pytest.approx(100 / 3)]

def test_a_loss_ranks_below_every_profit() -> None:
    ranks = ranked({"A": record(cash_conversion=None, conversion_loss=True),
                    "B": record(cash_conversion=-3.0), "C": record()}).ranks
    assert ranks["A"].cash_conversion < ranks["B"].cash_conversion < ranks["C"].cash_conversion

def test_the_capital_cases_rank_above_and_below_all() -> None:
    ranks = ranked({"A": record(return_on_capital=None, capital_case="above"),
                    "B": record(return_on_capital=9.0),
                    "C": record(return_on_capital=None, capital_case="below")}).ranks
    assert ranks["A"].returns > ranks["B"].returns > ranks["C"].returns

def test_the_hurdle_follows_the_currency() -> None:
    at_ten = tuple(KeptYear(2021 + i, 10.0, 100.0) for i in range(5))
    ranks = ranked({"USD": record(years=at_ten), "BRL": record(years=at_ten, differential=0.02)}).ranks
    assert (ranks["USD"].years_above, ranks["BRL"].years_above) == (5, 0)     # 9% and 11.18%

def test_a_year_with_no_capital_counts_by_its_profit() -> None:
    years = tuple(KeptYear(2021 + i, n, 0.0) for i, n in enumerate([5.0, 5.0, -5.0, 0.0, 5.0]))
    assert ranked({"A": record(years=years), "B": record()}).ranks["A"].years_above == 3

def test_the_limits_are_the_5th_and_95th_percentile_of_the_yearly_returns() -> None:
    wild = tuple(KeptYear(2021 + i, n, 100.0) for i, n in enumerate([20.0, 20.0, 20.0, 20.0, 900.0]))
    ranking = ranked({"A": record(years=wild), "B": record()})
    returns = [0.2] * 9 + [9.0]
    low, high = (statistics.quantiles(returns, n=20, method="inclusive")[i] for i in (0, -1))
    assert (ranking.low, ranking.high) == (pytest.approx(0.2), pytest.approx(5.04))
    assert (low, high) == (pytest.approx(ranking.low), pytest.approx(ranking.high))
    limited = [0.2, 0.2, 0.2, 0.2, high]                                      # 9.0 takes the upper limit
    assert ranking.ranks["A"].relative_spread == pytest.approx(statistics.pstdev(limited) / statistics.mean(limited))
    assert ranking.ranks["B"].relative_spread == 0.0

def test_a_year_with_no_capital_takes_a_limit_in_the_spread() -> None:
    odd = tuple(KeptYear(2021 + i, n, c) for i, (n, c) in enumerate([(20.0, 100.0)] * 4 + [(5.0, 0.0)]))
    wild = tuple(KeptYear(2021 + i, n, 100.0) for i, n in enumerate([20.0, 20.0, 20.0, 20.0, 900.0]))
    ranking = ranked({"A": record(years=odd), "B": record(years=wild)})
    limited = [0.2, 0.2, 0.2, 0.2, ranking.high]                              # a profit on no capital: the upper limit
    assert ranking.ranks["A"].relative_spread == pytest.approx(statistics.pstdev(limited) / statistics.mean(limited))

def test_a_population_with_no_yearly_return_has_no_limits() -> None:
    years = tuple(KeptYear(2021 + i, 5.0, 0.0) for i in range(5))
    ranking = ranked({"A": record(years=years)})
    assert (ranking.low, ranking.high) == (None, None)
    assert (ranking.ranks["A"].relative_spread, ranking.ranks["A"].stability) == (0.0, 100.0)

def test_a_mean_at_or_below_zero_ranks_last_in_the_spread() -> None:
    losses = tuple(KeptYear(2021 + i, -10.0, 100.0) for i in range(5))
    ranking = ranked({"A": record(years=losses), "B": record(), "C": record()})
    assert ranking.ranks["A"].relative_spread is None
    assert ranking.ranks["A"].stability < ranking.ranks["B"].stability

def test_safety_ranks_inside_the_industry_then_the_sector_then_all() -> None:
    groups = {"A": ("Steel", "Materials"), "B": ("Steel", "Materials"), "C": ("Steel", "Materials"),
              "D": ("Gold", "Materials"), "E": ("Airlines", "Industrials")}
    covers = {"A": 0.1, "B": 0.5, "C": 0.9, "D": 0.5, "E": 0.1}
    ranks = ranked({s: record(debt_cover=x) for s, x in covers.items()}, groups).ranks
    assert (ranks["B"].group, ranks["B"].group_kind, ranks["B"].group_size) == ("Steel", "industry", 3)
    assert ranks["B"].safety == pytest.approx(200 / 3)
    assert (ranks["D"].group, ranks["D"].group_kind, ranks["D"].group_size) == ("Materials", "sector", 4)
    assert ranks["D"].safety == 75.0
    assert (ranks["E"].group, ranks["E"].group_kind, ranks["E"].group_size) == ("", "all", 5)
    assert ranks["E"].safety == 40.0

def test_quality_is_the_rank_of_the_mean_of_the_five_parts() -> None:
    ranks = ranked({"A": record(share_change=-0.2, debt_cover=1.0), "B": record(share_change=0.1, debt_cover=1.0),
                    "C": record(share_change=0.3, debt_cover=0.1)}).ranks
    assert [ranks[s].quality for s in "ABC"] == [100.0, pytest.approx(200 / 3), pytest.approx(100 / 3)]

def test_the_position_counts_the_group_s_higher_ranks() -> None:
    groups = {s: ("Steel", "Materials") for s in "ABC"}
    ranks = ranked({"A": record(share_change=-0.2), "B": record(share_change=0.1),
                    "C": record(share_change=0.1)}, groups).ranks
    assert [ranks[s].position for s in "ABC"] == [1, 2, 2]

def test_a_company_with_a_reason_is_outside_the_population() -> None:
    ranking = ranked({"A": record(), "B": record(gross_profitability=None)})
    assert set(ranking.ranks) == {"A"} and ranking.ranks["A"].quality == 100.0
    assert ranking.reasons == {"B": "no gross profit or total assets on file"}

def test_one_company_ranks_alone() -> None:
    ranking = ranked({"A": record()})
    rank = ranking.ranks["A"]
    assert (rank.quality, rank.returns, rank.stability, rank.safety, rank.position) == (100.0, 100.0, 100.0, 100.0, 1)

def test_no_company_gives_an_empty_ranking() -> None:
    ranking = ranked({})
    assert (ranking.ranks, ranking.reasons, ranking.low, ranking.high, ranking.hurdle) == ({}, {}, None, None, 0.09)
```

- [ ] **Step 2: Run them to see them fail.**
- [ ] **Step 3: Implement** `Rank`, `Ranking`, `rank_population` and the four constants. Use `math.inf` inside the function for the cases; no `Rank` holds one.
- [ ] **Step 4: Run them to see them pass.**
- [ ] **Step 5: Write `docs/method.md`** `### 17.3 The ranking` (the design's 8.3 and the two Stability rules of 8.2, with the formula of a rank) and `### 17.4 A company with no rank` (the five reasons, verbatim). Add to `tests/test_method_doc.py`:

```python
def test_section_17_names_the_ranking_s_numbers_and_the_five_reasons() -> None:
    section = _section(17)
    for failure in REASONS:
        assert failure in section, failure
    for number in ("5th", "95th", "three ranked companies or more", "100 ×"):
        assert number in section, number
```

- [ ] **Step 6: Write the Methodology page.** The section gains `<h3 class="heading">How a rank is formed</h3>` (a percentile among the ranked companies, the equal parts, a tie at a limit takes 100, Safety inside the industry) and `<h3 class="heading">A company with no rank</h3>`. Extend `test_the_quality_section_names_the_five_parts` with the two headings.
- [ ] **Step 7: Run the full check and commit.** Message: "Rank a population on the Quality rank's five parts, each a percentile among the ranked companies, with the limits of the yearly return, the hurdle in the company's currency and Safety inside the industry, and state the ranking in the two method documents."

---

### Task 3: The store

**Files:**
- Create: `src/fairband/store/migrations/018_quality.sql`, `src/fairband/store/quality.py`, `tests/store/test_quality.py`, `tests/support/quality.py`
- Modify: `tests/store/test_db.py` (`_ALL`, `_TABLES`, each `applied_versions == [1..17]`), `tests/web/test_app.py:4920` (`list(range(1, 18))`), `tests/refresh/test_run_revalue.py:694-699` (the list of migrations)

**Interfaces:**
- Consumes: `Record`, `Rank`, `Ranking`, `QUALITY_VERSION` (Tasks 1 and 2); `store.db.transaction`; `store._codec.dump_stamp`, `load_stamp`, `dump_float`, `load_float`; `store.tickers.main_tickers`.
- Produces, the migration:

```sql
-- The Quality rank (spec 2026-12-27 quality rank, 9). quality_rankings: one row a ranking; the
-- newest row of the current version is the ranking in force. quality: one row a company, under
-- its main ticker: its record, written by the value step, and its rank, written by the ranking.
CREATE TABLE quality_rankings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    refresh_id INTEGER NOT NULL REFERENCES refreshes(id),
    version TEXT NOT NULL,
    hurdle TEXT NOT NULL,
    limit_low TEXT,                -- NULL with fewer than two yearly returns
    limit_high TEXT,
    ranked INTEGER NOT NULL,
    unranked INTEGER NOT NULL,
    made_at TEXT NOT NULL
);

CREATE TABLE quality (
    symbol TEXT PRIMARY KEY,       -- the company's main ticker
    version TEXT NOT NULL,
    refresh_id INTEGER NOT NULL REFERENCES refreshes(id),  -- the refresh that wrote the record
    record TEXT NOT NULL,          -- JSON of the record
    recorded_at TEXT NOT NULL,
    ranking_id INTEGER REFERENCES quality_rankings(id),    -- NULL before the company's first ranking
    rank TEXT,                     -- JSON of the rank, or NULL
    reason TEXT                    -- why the ranking gave no rank, or NULL
);
```

- Produces, in `store/quality.py`:
  - `RankingRow` (frozen dataclass): `id: int`, `refresh_id: int`, `version: str`, `hurdle: float`, `low: float | None`, `high: float | None`, `ranked: int`, `unranked: int`, `made_at: datetime`.
  - `QualityRow` (frozen dataclass): `symbol: str`, `refresh_id: int`, `record: Record`, `recorded_at: datetime`, `ranking_id: int | None`, `rank: Rank | None`, `reason: str | None`.
  - `save_record(conn: sqlite3.Connection, symbol: str, record: Record, refresh_id: int, at: datetime) -> None`: writes the row under `QUALITY_VERSION`. A row on file of the same version keeps its `ranking_id`, `rank` and `reason`; a row of another version loses them.
  - `records(conn: sqlite3.Connection, symbols: Sequence[str]) -> dict[str, Record]`: the records of `QUALITY_VERSION` among `symbols`.
  - `save_ranking(conn: sqlite3.Connection, ranking: Ranking, universe: Sequence[str], refresh_id: int, at: datetime) -> int`: in one transaction, the `quality_rankings` row; for each symbol of `ranking.ranks` its rank, with no reason; for each of `ranking.reasons` its reason, with no rank; and the delete of every row whose symbol is not in `universe`. Returns the ranking's id.
  - `ranking_in_force(conn: sqlite3.Connection) -> RankingRow | None`: the newest row of `QUALITY_VERSION`.
  - `quality_row(conn: sqlite3.Connection, symbol: str) -> QualityRow | None`: the row of `QUALITY_VERSION` under `symbol`.
  - `quality_by_ticker(conn: sqlite3.Connection) -> dict[str, QualityRow]`: every row of `QUALITY_VERSION` under its own symbol and under each ticker that `main_tickers` maps to it.
- Produces, in `tests/support/quality.py`:
  - `a_record(**changes: Any) -> Record`: ten kept years of NOPAT 20 on capital 100, differential 0, return 0.2, gross profitability 0.4, conversion 0.9 on ten years, share change 0.0 over five years, cover 0.5.
  - `a_rank(quality: float = 73.4, **changes: Any) -> Rank`: parts 98.2, 20.0, 42.0, 85.0 and 65.0 in the order of `PARTS`, `years_above` 10, `relative_spread` 0.1, group "Consumer Electronics" of kind `industry`, size 4, position 2.
  - `seed(conn: sqlite3.Connection, refresh_id: int, ranks: Mapping[str, Rank], reasons: Mapping[str, str] | None = None, at: datetime = NOW) -> int`: `save_record(a_record())` for every symbol, then `save_ranking` of a `Ranking` with those ranks and reasons, the hurdle 0.09 and no limits, the universe being those symbols. `NOW` is a fixed UTC time of the module.

JSON is written with `json.dumps(..., allow_nan=False)`.

- [ ] **Step 1: Write the failing tests** in `tests/store/test_quality.py`, on a migrated scratch connection with one refresh row, as `tests/store/test_moat.py` builds one:
  - `test_a_record_reads_back_as_written`: `records(conn, ["ACME"]) == {"ACME": a_record()}`.
  - `test_a_record_with_a_capital_case_reads_back_and_ranks_the_same`: for `a_record(return_on_capital=None, capital_case="above")` and two plain records, `rank_population` of the records read back equals `rank_population` of the records written.
  - `test_a_ranking_writes_ranks_and_reasons_and_is_in_force`: after `seed(conn, 1, {"ACME": a_rank()}, {"BOLT": REASONS[0]})`: `ranking_in_force(conn)` has `ranked == 1`, `unranked == 1` and `hurdle == 0.09`; `quality_row(conn, "ACME").rank == a_rank()` with no reason; `quality_row(conn, "BOLT")` has no rank and the reason.
  - `test_a_new_ranking_replaces_the_ranks`: a second `save_ranking` that gives ACME a reason leaves ACME with no rank.
  - `test_a_ranking_deletes_a_company_outside_the_universe`: after `save_ranking(..., universe=["ACME"], ...)` the row of BOLT is gone.
  - `test_a_new_record_keeps_the_rank_on_file`: `save_record` on a ranked row keeps its rank and `ranking_id`.
  - `test_a_row_of_another_version_is_not_read`: with the row's `version` set to `fairband-quality/0` by SQL, `records`, `quality_row`, `quality_by_ticker` and `ranking_in_force` (its row changed the same way) answer nothing; a `save_record` on it writes the current version with no rank.
  - `test_a_linked_ticker_reads_its_company_s_row`: with the ticker table linking `ACME.B` to `ACME`, as `tests/store` builds a linked ticker, `quality_by_ticker(conn)["ACME.B"] == quality_by_ticker(conn)["ACME"]`.
  - `test_migration_018_adds_the_two_tables` in `tests/store/test_db.py`, after the form of the test of 017.
- [ ] **Step 2: Run them to see them fail.**
- [ ] **Step 3: Implement** the migration, the module and the support file, and bring the pinned lists of migrations up to 18.
- [ ] **Step 4: Run them to see them pass,** then `uv run pytest -q tests/store tests/web/test_app.py tests/refresh/test_run_revalue.py`.
- [ ] **Step 5: Run the full check and commit.** Message: "Add migration 018 and the store of the Quality rank, a company's record under its main ticker and the ranking in force."

---

### Task 4: The run

**Files:**
- Create: `src/fairband/refresh/quality.py`, `tests/refresh/test_quality.py`
- Modify: `src/fairband/refresh/run.py` (`_full` after line 397, `_scoped` after 441, `_revalue` after 462, `_stopped` at 535-537, `revalue_company` after 805, `_value_symbol`); `docs/method.md`; `src/fairband/web/static/methodology.html`; `tests/test_method_doc.py`; the pinned stage lists of `tests/refresh/test_run_revalue.py` (:145, :312, :344, :379), `tests/refresh/test_run_full.py` (:193, :421, :640, :711) and `tests/refresh/test_run.py` (:315)

**Interfaces:**
- Consumes: Tasks 1 to 3; `refresh.inputs_statements.annual_lines`; `engine.roic.aggregate_roic`; `store.companies.latest_companies`; `CompanyInputs.capital_years` and `.inflation_differential`.
- Produces, in `refresh/quality.py`:
  - `quality_years(lines: Mapping[int, Mapping[str, Mapping[str, float | None]]]) -> tuple[QualityYear, ...]`: one `QualityYear` a fiscal year of `annual_lines`' answer, oldest first. The lines by FMP name: `grossProfit`, `netIncome` and `weightedAverageShsOutDil` of `income-annual`; `netCashProvidedByOperatingActivities`, `capitalExpenditure` and `stockBasedCompensation` of `cashflow-annual`; `totalAssets`, `shortTermDebt` and `longTermDebt` of `balance-annual`; `balance` is whether the year has a `balance-annual`.
  - `company_record(conn: sqlite3.Connection, symbol: str, inputs: CompanyInputs) -> Record`: `read_company(aggregate_roic(inputs.capital_years).by_year, quality_years(annual_lines(conn, symbol)), inputs.inflation_differential)`. `by_year` is the kept years of `docs/method.md` 4.5, the last ten, also where they are fewer than five.
  - `rank_universe(conn: sqlite3.Connection, policy: Policy, refresh_id: int, at: datetime, *, always: bool) -> int | None`: `None`, with nothing written, where `always` is false and `ranking_in_force(conn)` is `None`, or where the latest universe holds no company. Else it ranks the records of `latest_companies(conn, mains_only=True)` on `policy.required_return`, each company's group its row's `(industry or "", sector or "")`, saves the ranking with those companies as the universe, and returns its id. So a company valued outside the latest universe loses its row at the next ranking and shows "No rank yet."
- Produces, in `run.py`: `_value_symbol` builds the record after `build_inputs` and calls `save_record(conn, symbol, record, refresh_id, clock())` inside its transaction. `Refresh._quality_stage(self, conn: sqlite3.Connection, refresh_id: int, *, always: bool) -> None` enters the stage `quality` (`self._stage(conn, refresh_id, "quality", 0)`) and calls `rank_universe` with `self._policy` and `self._clock()`. It runs after a value stage that did not return `None`: with `always=True` in `_full`; `always=False` in `_scoped`; `always=names is None` in `_revalue`; `always=False` in `_stopped`, which keeps its value stage's answer to know a cancel. `revalue_company` calls `set_stage(conn, refresh_id, "quality")` and `rank_universe(conn, policy, refresh_id, clock(), always=False)` after `_value_symbol`.

- [ ] **Step 1: Write the failing tests** in `tests/refresh/test_quality.py`, on the fixtures of `tests/refresh/conftest.py` and the fixtures `env_fixture_universe`, `env_valued` and `env_with_deciles` of the three run test files (move one to `conftest.py` where a test here needs it):
  - `test_quality_years_reads_the_lines_by_their_names`: a hand-made answer of `annual_lines` for two years, one without a balance sheet, gives the two `QualityYear` rows field by field.
  - `test_a_full_refresh_writes_each_company_s_record_and_ranks`: after `env.refresh().run("full")`, every main ticker with a snapshot has a `quality_row`, each with a rank or a reason of `REASONS`; `ranking_in_force(conn).refresh_id` is the refresh's id; the stages the refresh went through end `..., "value", "quality", "done"`.
  - `test_a_refused_company_gets_its_record`: a company whose snapshot holds a refusal has a row.
  - `test_a_revalue_of_every_company_ranks_and_moves_no_value`: on `env_valued`, the snapshots' values after `run("revalue")` equal those before, and the ranking in force is the revalue's.
  - `test_a_scoped_refresh_with_no_ranking_on_file_makes_none`: on `env_with_deciles` with no ranking, `env.run(["ACME"])` writes ACME's record, `ranking_in_force(conn) is None`, and the refresh ends `done`.
  - `test_a_scoped_refresh_ranks_again_over_a_ranking_on_file`: after a full refresh, `env.run(["ACME"])` makes a ranking with the scoped refresh's id that still counts every company.
  - `test_a_revalue_of_named_companies_follows_the_guard`, and `test_revalue_company_ranks_over_a_ranking_on_file`, with its stages `["moat", "value", "quality", "done"]`.
  - `test_a_stopped_full_refresh_ranks_only_over_a_ranking_on_file`: the 429 of `test_full_refresh_rate_limited_saves_no_deciles`; with no ranking on file none is made, and with one on file a new one is, the refresh still ending `failed` with its message.
  - `test_a_cancelled_refresh_makes_no_ranking`: a cancel during the value stage leaves the ranking in force as it was.
  - `test_a_failed_company_keeps_its_row`: with one company's valuation raising, its row on file stays and it stays in the next ranking.
  - `test_a_company_that_left_the_universe_leaves_the_table`: after a second full refresh whose universe lacks a company, that company has no row.
  - `test_a_linked_ticker_s_valuation_writes_one_row`: on the fixture of `tests/refresh/fixture_classes.py`, the company has one row, under its main ticker.
- [ ] **Step 2: Run them to see them fail.**
- [ ] **Step 3: Implement** `refresh/quality.py` and the changes of `run.py`. Update the module docstring of `run.py` and the pinned stage lists: `quality` stands between `value` and `done`, and a refresh that a 429 stopped ends in the stage `quality`.
- [ ] **Step 4: Run them to see them pass,** then `uv run pytest -q tests/refresh tests/web/test_moat_api.py tests/install/test_flow.py`.
- [ ] **Step 5: Write `docs/method.md`.** `### 17.5 When a ranking is made, and what is stored`: the design's section 9. In section 10, one paragraph, `**The Quality ranking**`, placed right before the sentence "Snapshots are appended, never changed.": which refresh makes a ranking, and that a price refresh makes none. Do not put it between the Revalue item and "**Between two price refreshes**", and do not repeat the phrase "one snapshot per company and a copy of it for each of its linked tickers". Add to `tests/test_method_doc.py`:

```python
def test_the_method_states_when_a_quality_ranking_is_made() -> None:
    section = _section(17)
    for words in ("`quality_rankings`", "`quality`", "A price refresh makes none",
                  "only where a ranking of the current version is on file"):
        assert words in section, words
    assert "**The Quality ranking**" in _section(10)
```

- [ ] **Step 6: Write the Methodology page.** The section gains `<h3 class="heading">When it changes</h3>`: a refresh that reads a company's statements ranks all companies again, and a price refresh changes no rank.
- [ ] **Step 7: Run the full check and commit.** Message: "Write a company's Quality record at its valuation and rank every company in a new stage after the value stage, a scoped refresh, a named revalue and a refresh a 429 stopped only over a ranking on file, with the stage in the pinned stage lists and the two method documents."

---

### Task 5: The routes and the tools

**Files:**
- Create: `src/fairband/web/quality.py`, `tests/web/test_quality_api.py`
- Modify: `src/fairband/web/rows.py` (`EXTRA_KEYS`, `screen_row`, `placeholder_row`, the module docstring), `src/fairband/web/app.py` (`screen_rows`, the company route), `src/fairband/mcp/server.py` (the `screen` tool); `tests/support/web_app.py`; the pinned lists of `tests/web/test_app.py` (`EXTRA_COLUMNS`, `test_screen_rows_and_default_sort`, `test_screen_sort_nulls_last`, `test_screen_placeholder_row_not_yet_valued`, `test_company_detail`), `tests/web/test_share_classes.py` (`ONE`), `tests/support/page_answers.py` (`DETAIL`)

**Interfaces:**
- Consumes: `QualityRow`, `RankingRow`, `quality_by_ticker`, `quality_row`, `ranking_in_force` (Task 3); `main_ticker`.
- Produces, in `web/quality.py`:
  - `quality_fields(row: QualityRow | None) -> dict[str, Any]`: `{"quality", "qualityParts", "qualityNote"}`. `quality` is `row.rank.quality` or `None`; `qualityParts` is `{"returns", "stability", "cashConversion", "dilution", "safety"}` or `None`; `qualityNote` is `row.reason` or `None`.
  - `quality_json(row: QualityRow | None, ranking: RankingRow | None) -> dict[str, Any] | None`: `None` with no row. Else `{"rank", "parts", "reason", "measures", "years", "group", "ranked", "version", "rankedAt"}`: `rank` and `parts` as above; `measures` is `{"returnOnCapital", "capitalCase", "grossProfitability", "yearsAbove", "relativeSpread", "cashConversion", "conversionLoss", "conversionYears", "shareChange", "shareSpan", "debtCover"}`, the two measures of Stability `None` without a rank; `years` is the count of the record's kept years; `group` is `{"name", "kind", "size", "position"}` or `None` without a rank; `ranked` is the ranking's `ranked` or `None`; `rankedAt` its `made_at` in ISO or `None`.
- Produces, in `rows.py`: `"quality"` stands in `EXTRA_KEYS` right after `"moat"`. `screen_row` gains the keyword `quality: QualityRow | None = None` and its row gains the three fields. `placeholder_row`'s row gains `qualityParts` and `qualityNote`, both `None`.
- Produces, in `app.py`: `screen_rows` reads `quality_by_ticker(conn)` once, in the block that reads the moat classes, and gives each snapshot's row its ticker's. The company route answers `"quality": quality_json(quality_row(conn, main), ranking_in_force(conn))`, `main` the ticker's main ticker.
- Produces, in `mcp/server.py`: the `screen` tool's description names the Quality rank among a row's figures, in its one sentence, and its `sort` argument names `quality` among its examples. The `company` tool's description does not change.

- [ ] **Step 1: Write the failing tests** in `tests/web/test_quality_api.py`, on the fixtures of `tests/web/conftest.py`. A fixture `ranked` seeds `seed(conn, refresh_id, {"AAPL": a_rank(73.4), "HGCO": a_rank(12.0)}, {"AAL": REASONS[0]})` on `db_path`.
  - `test_a_row_carries_the_rank_its_parts_and_no_note`: AAPL's row has `quality == 73.4`, `qualityParts == {"returns": 98.2, "stability": 20.0, "cashConversion": 42.0, "dilution": 85.0, "safety": 65.0}` and `qualityNote is None`.
  - `test_a_row_with_no_rank_carries_the_reason`: AAL's row has `quality is None`, `qualityParts is None` and the reason.
  - `test_the_screen_sorts_on_the_rank_with_no_rank_last`: `/api/screen?sort=quality&dir=desc` gives AAPL, HGCO, AAL, and `dir=asc` gives HGCO, AAPL, AAL.
  - `test_quality_is_a_column_after_the_moat`: in the answer's `columns`, `quality` follows `moat`.
  - `test_a_store_with_no_ranking_answers_no_rank`: without the fixture, every row has the three fields `None`, the sort on `quality` answers 200, and `/api/companies/AAPL` has `quality is None`.
  - `test_the_company_s_detail_carries_the_rank`: with the fixture, `/api/companies/AAPL` has `quality` with `rank == 73.4`, the five parts, `years == 10`, `group == {"name": "Consumer Electronics", "kind": "industry", "size": 4, "position": 2}`, `ranked == 2`, `version == "fairband-quality/1"`, `measures["cashConversion"] == 0.9` and `measures["yearsAbove"] == 10`.
  - `test_the_detail_of_a_company_with_a_reason`: AAL's `quality` has `rank is None`, `parts is None`, `group is None` and the reason.
  - `test_a_linked_ticker_s_row_and_detail_carry_the_company_s_rank`: on the linked pair of `tests/web/test_share_classes.py`, both rows have the same three fields and both details the same `quality`.
  - `test_the_screen_tool_names_the_rank`: the tool's description holds "Quality rank" and still ends with a full stop with no ". " inside; its `sort` description holds "quality".
- [ ] **Step 2: Run them to see them fail.**
- [ ] **Step 3: Implement,** and bring the pinned lists up: `quality` after `moat` in `EXTRA_COLUMNS`; the three fields in the exact rows of `test_screen_rows_and_default_sort` and `test_screen_placeholder_row_not_yet_valued`; `qualityParts` and `qualityNote` in the two sets `fields`; `quality` in the key set of `test_company_detail`; the three fields in `ONE`; `"quality": None` in `DETAIL`.
- [ ] **Step 4: Run them to see them pass,** then `uv run pytest -q tests/web tests/mcp`.
- [ ] **Step 5: Run the full check and commit.** Message: "Carry the Quality rank on every Screen row, its number a row key that sorts, and on the company's detail, the rank of the company whichever of its tickers is named."

---

### Task 6: The Screen's column

**Files:**
- Create: `tests/web/test_quality_column.py`
- Modify: `src/fairband/web/static/design-system/components/bundle.js`, `bundle.css`, `index.d.ts`; `src/fairband/web/static/app.js`; `tests/web/header.mjs` (its output's `saved` gains `quality`, the mark's value); the pinned defaults: `tests/web/test_app.py` (`test_bundle_default_columns_end_with_designation`, `:4403`), `tests/web/test_header.py` (`SAVED`, `WITH_DAY`, `_defaults()`), `tests/web/test_column_help.py` (`DEFAULT_HELP`, the slice at `:124`), `tests/web/test_end_signal.py:42`, `tests/web/test_portfolio_columns.py:128`

**Interfaces:**
- Consumes: the row's `quality`, `qualityParts`, `qualityNote` (Task 5).
- Produces, in `bundle.js`, each marked `// fairband:` and exported on `Fairband`:
  - `formatRank(q)`: `Math.floor(q + 0.5)`, the whole number the page shows; `null` for `null`.
  - `qualitySegments(q)`: `Math.max(1, Math.ceil(formatRank(q) / 20))`; `0` for `null`.
  - `QUALITY_PARTS`: `[['returns', 'Returns'], ['stability', 'Stability'], ['cashConversion', 'Cash conversion'], ['dilution', 'Dilution'], ['safety', 'Safety']]`.
  - `qualityTipPlace(rect, win)`: where the tooltip stands. `rect` is the bar's `{ left, right, top, bottom }` and `win` the window's `{ width, height }`. It gives `{ left, top, above, end }`: `above` is true where `win.height - rect.bottom` is below 150, and `end` where `win.width - rect.left` is below 200; `left` is `rect.right` with `end`, else `rect.left`; `top` is `rect.top - 4` with `above`, else `rect.bottom + 4`.
  - `QualityTip(props)`, props `{ quality, parts, at }`: `div.fb-quality__tip`, with `is-above` and `is-end` from `at`, `role="tooltip"` and `style` `{ left, top }` from `at`; a head `div.fb-quality__tiphead` with `span.heading` "Quality" and `span.figure` the whole number; an `hr`; then five `div.fb-quality__part`, each a `span.caption` with the name and a `span.figure-sm` with the whole number.
  - `QualityBar(props)`, props `{ quality, parts }`: `span.fb-quality` with `role="img"` and the `aria-label` of the design's section 10; five `i.fb-quality__seg`, the first `qualitySegments(quality)` with `is-on`; `React.useState(null)` holds where the tooltip stands, set on `onMouseEnter` to `qualityTipPlace` of the bar's `getBoundingClientRect()` and the window's inner size, and cleared on `onMouseLeave`; with a place it draws `QualityTip`.
  - The `COLUMNS` entry after `moat`: key `quality`, head `'Quality'`, no `num`. Its cell is `td` with `QualityBar` for a row with a rank; else `td.body` whose `title` is the row's `qualityNote` and whose child is `span.fb-screen__none` with an em dash.
  - `DEFAULT_COLUMNS`: `['ticker', 'name', 'phase', 'quality', 'band', 'mechanical', 'reviewed', 'price', 'dayChange', 'designation']`. The reset's text is `'Reset to the default ten'`.
  - `COLUMN_HELP.quality`, after `moat`'s place in the table's order: "Quality rank among all ranked companies: 100 is best, and each segment is 20 points. Equal parts: Returns, Stability, Cash conversion, Dilution and Safety."
- Produces, in `bundle.css`: `.fb-quality` (inline-flex, a gap of 3px, the pointer's area padded to the row's height), `.fb-quality__seg` (14px by 8px, `var(--chart-mid)`, a radius of 2px), `.fb-quality__seg.is-on` (`var(--chart-1)`), `.fb-quality__tip` (`position: fixed`, `z-index` above the table's head, `pointer-events: none`, no transition, and the surface, border, radius, shadow and padding of `.fb-c__tip`), `.fb-quality__tip.is-above` and `.is-end` (a `transform` that moves the tooltip by its own height, or its own width), `.fb-quality__tiphead` and `.fb-quality__part` (a row, its ends apart; the part's two spans in `var(--ink-muted)`). The two sizes and the gap are the mockup's; every colour is a token.
- Produces, in `index.d.ts`: `ScreenRow` gains `quality?: number | null`, `qualityParts?: { returns: number; stability: number; cashConversion: number; dilution: number; safety: number } | null` and `qualityNote?: string | null`; the comment of `DEFAULT_COLUMNS` reads "the screen's default ten columns"; the six new exports are declared.
- Produces, in `app.js`: `QUALITY_KEY = 'fairband.columns.quality'`. `withQuality(columns)`: returns `columns` where the mark is `'1'`; else gives a list that lacks `quality` the column after `phase` (after `name` where it has no `phase`, else after `ticker`), stores the list under `COLUMNS_KEY` and sets the mark. `loadColumns` returns `withDay(withQuality(normalise(saved)))`. `keepColumns` sets the mark too. `withQuality` and `loadColumns` answer with no storage as `withDay` does.

- [ ] **Step 1: Write the failing tests** in `tests/web/test_quality_column.py`, with `node` of `tests/support/page.py`:
  - `test_the_segments_follow_the_whole_number`: `Fairband.qualitySegments` of 0, 0.2, 7, 20, 20.4, 20.5, 21, 65, 80, 80.5, 91 and 100 gives 1, 1, 1, 1, 1, 2, 2, 4, 4, 5, 5 and 5; of `None` gives 0.
  - `test_the_cell_draws_five_segments_and_its_name`: `Fairband.ScreenTable` with one row of `quality` 73.4 and the parts of Task 5, the columns `['ticker', 'quality', 'price']`: the cell holds five `i.fb-quality__seg`, four with `is-on`, in a `span` whose `role` is `img` and whose `aria-label` is "Quality 73 of 100. Returns 98, Stability 20, Cash conversion 42, Dilution 85, Safety 65."; the closed bar holds no `fb-quality__tip`.
  - `test_a_row_with_no_rank_draws_a_dash_with_its_reason`: the cell's `title` is the note and its text an em dash.
  - `test_the_tooltip_leads_with_the_number`: `Fairband.QualityTip` with the same props: the head's two texts are "Quality" and "73" in `heading` and `figure`; five rows follow, their names and numbers in the order of `QUALITY_PARTS`, each in `caption` and `figure-sm`.
  - `test_the_tooltip_stays_inside_the_window`: `Fairband.qualityTipPlace` of the bar `{left: 100, right: 182, top: 300, bottom: 308}` in a window of 1366 by 768 gives `{left: 100, top: 312, above: false, end: false}`; with `top` 700 and `bottom` 708 it gives `top` 696 and `above` true; with `left` 1250 and `right` 1332 it gives `left` 1332 and `end` true.
  - `test_the_head_carries_the_column_s_help`: the head of `quality` has the help's two sentences as its `title`.
  - `test_the_tooltip_s_rules_use_the_tokens`: the rules of `.fb-quality__seg`, `.fb-quality__seg.is-on` and `.fb-quality__tip` in `bundle.css` name `var(--chart-mid)`, `var(--chart-1)`, `var(--surface-raised)`, `var(--border)`, `var(--radius-md)` and `var(--shadow-popover)`, and hold no `#` colour.
  - `test_a_saved_list_gains_the_quality_column_once`, after `test_a_saved_list_of_columns_gains_the_day_column_once` in `tests/web/test_header.py`: a saved list `['ticker', 'name', 'phase', 'price', 'dayChange']` with the Day mark loads as `['ticker', 'name', 'phase', 'quality', 'price', 'dayChange']`, and the store then holds that list and the mark `'1'`.
  - `test_a_removed_quality_column_stays_removed`: with the mark `'1'` and a saved list without the column, the list loads as saved.
  - `test_a_list_from_before_both_columns_gains_both`: a saved `['ticker', 'name', 'phase', 'price']` with no mark loads with `quality` after `phase` and `dayChange` after `price`.
  - `test_the_columns_load_with_no_storage`: with the driver's storage raising on every read, the columns are the default ten.
- [ ] **Step 2: Run them to see them fail.**
- [ ] **Step 3: Implement,** and bring the pinned defaults up to ten: the lists, "default ten" in the reset's text and in `index.d.ts`, `DEFAULT_HELP` with the help of `quality` after `phase`.
- [ ] **Step 4: Run them to see them pass,** then `uv run pytest -q tests/web`.
- [ ] **Step 5: Look at it.** Serve the worktree on a scratch store with a seeded ranking (`tests/support/quality.py`'s `seed` on a copy made as the memory of the headless browser says), `--no-schedule`, on a spare port. In the cached Chromium, in both themes: the column after Phase, the tooltip on a row near the bottom of the window and near its right edge, a row with no rank. Compare with `~/fairband-leads/research/quality-mockup-2026-12-27/final-screen2-dark.png`. The fixed place must leave the table's scroll box: where an ancestor's `transform`, `filter` or `contain` holds the tooltip inside it, draw the tooltip through `ReactDOM.createPortal` on the body.
- [ ] **Step 6: Run the full check and commit.** Message: "Draw the Quality rank on the Screen as a bar of five segments of 20 points each, with a tooltip the page draws that leads with the number, the column after Phase in the default ten, and give a saved list the column once."

---

### Task 7: The company page's block

**Files:**
- Create: `tests/web/test_quality_block.py`
- Modify: `src/fairband/web/static/company_overview.js` (`overview`, a new `quality`, the export `C.quality`, the file's head comment), `src/fairband/web/static/index.html` (the rules, in the inline style, after the rules of `.app-kv`), `tests/support/page_answers.py`

**Interfaces:**
- Consumes: the detail's `quality` (Task 5); `Fairband.formatRank`, `Fairband.QUALITY_PARTS` (Task 6); `C.panel`.
- Produces, in `company_overview.js`: `quality(d)`, the block of the design's section 11, drawn in `overview` between `value(detail)` and `statistics(answer, detail)`:
  - `C.panel('Quality', h('span', { className: 'caption app-quality__note' }, 'rank among all companies, 100 is best'), [...])`.
  - With a rank: `div.app-quality__head` holding `span.figure-lg.app-quality__rank` with the whole number and `div.caption.app-quality__lines` with a `div` a line: "at or above 91% of companies"; the position, "3rd of 15 in Industrial - Distribution", or "3rd of 1,453 companies" for the kind `all`; and "short record: 7 years" where `years` is below ten.
  - Then five `div.app-quality__row`, each with `title` and `aria-label` the part's sentence of the design and "Rank 52 of 100.": `span.body.app-quality__name`; `span.app-quality__track` holding `i.app-quality__fill` with `style` `{ width: n + '%', opacity: s }`; and `span.figure.app-quality__num` with `style` `{ opacity: s }`. `n` is the part's whole number and `s` is `0.15 + 0.85 * n / 100`, written with two decimals.
  - With a reason and no rank: one `p.body`, "No rank: " and the reason and a full stop. With `d.quality` null: "No rank yet."
- Produces, in `index.html`: `.app-quality__head` (flex, a gap of `var(--space-3)`), `.app-quality__lines` (`var(--ink-muted)`), `.app-quality__row` (a grid of `128px 1fr 3ch`, a gap of `var(--space-3)`, a top border of `1px solid var(--hairline)`, the padding of `.app-kv__row`), `.app-quality__track` (6px high, `var(--chart-mid)`, `var(--radius-sm)`), `.app-quality__fill` (a block as high as the track, `var(--chart-1)`, `var(--radius-sm)`), `.app-quality__num` (aligned right).
- Produces, in `tests/support/page_answers.py`: `QUALITY`, a detail's `quality` with rank 91.4, parts 96.6, 98.0, 52.3, 51.0 and 100.0, `years` 10, group "Industrial - Distribution" of kind `industry`, size 15, position 3, and `ranked` 1453.

- [ ] **Step 1: Write the failing tests** in `tests/web/test_quality_block.py`, with `_page` as `tests/web/test_company_overview.py` has it:
  - `test_the_block_leads_with_the_number_at_full_strength`: the panel's title is "Quality" and its head's caption the design's; the number's text is "91" in `figure-lg`, with no `opacity` in its style; the two lines read "at or above 91% of companies" and "3rd of 15 in Industrial - Distribution".
  - `test_a_part_s_bar_and_number_fade_with_its_rank`: five rows named Returns, Stability, Cash conversion, Dilution, Safety; the third row's fill has `width` "52%" and `opacity` "0.59", and its number "52" has `opacity` "0.59"; the fifth row's opacity is "1.00"; no name and no track has an opacity. A row with the part at 0.4 has `width` "0%" and `opacity` "0.15".
  - `test_every_part_has_its_definition`: each row's `title` and `aria-label` are the design's sentence of the part, then "Rank 52 of 100." for the third.
  - `test_a_short_record_says_its_years`: with `years` 7, a third line "short record: 7 years"; with 10, none.
  - `test_the_position_among_all_companies`: with the kind `all` and size 1453, the line reads "3rd of 1,453 companies". The ordinals of 1, 2, 3, 4, 11, 12, 13, 21, 22, 23 and 101 are 1st, 2nd, 3rd, 4th, 11th, 12th, 13th, 21st, 22nd, 23rd and 101st.
  - `test_a_company_with_a_reason`: one paragraph, "No rank: fewer than five years of return on capital.", and no row.
  - `test_a_company_with_no_row`: "No rank yet."
  - `test_the_block_stands_between_the_value_and_the_statistics`: in `companyPage.draw.overview`'s left column the panels' titles are Company, Fairband value, Quality, Key statistics.
  - `test_the_block_s_rules_use_the_tokens`: the rules of `.app-quality__row`, `__track` and `__fill` in `index.html` name `var(--hairline)`, `var(--chart-mid)` and `var(--chart-1)`.
- [ ] **Step 2: Run them to see them fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run them to see them pass,** then `uv run pytest -q tests/web`.
- [ ] **Step 5: Look at it,** on the scratch server of Task 6, in both themes at 1366 and 1920 px wide: a ranked company, a short record, a company with a reason and one with no row, against `final-overview-dark.png` in the mockup's folder. The two columns of the Overview still end on one line.
- [ ] **Step 6: Run the full check and commit.** Message: "Show the Quality rank on the company page's Overview, the number at full strength over five bars whose fill and figure fade with the part's rank, each part with its definition as its title."

---

### Task 8: The brand book, the instructions and the backlog

**Files:**
- Modify: `docs/design-system/fairband-design-system_4.tar.gz` (its `docs/brand-book.md`, `docs/components/ScreenTable.md` and `README.md`), `CLAUDE.md`, `docs/backlog.md`, `tests/web/test_design_tokens.py` (`:320-321`, "default nine"), `tests/web/test_quality_block.py`
- Modify: the design, where the build decided otherwise

- [ ] **Step 1: Write the failing tests** in `tests/web/test_quality_block.py`, after `test_the_brand_book_allows_motion_in_four_places` and its neighbour in `tests/web/test_loading_bar.py`:

```python
FADE = (
    "In the company page's Quality block a part's bar and its number fade with the part's rank, "
    "from 15% of their strength at a rank of 0 to full strength at 100: the one place a figure "
    "reads below 4.5:1, so the row's title and its name carry the number, and the overall number "
    "does not fade (the founder, 2026-12-27)."
)

def test_the_brand_book_allows_the_fade_of_a_part() -> None:
    assert FADE in _brand_book()

def test_the_project_s_instructions_name_the_fade_of_a_part() -> None:
    assert FADE in " ".join((ROOT / "CLAUDE.md").read_text(encoding="utf-8").split())
```

`_brand_book()` reads the archive's `docs/brand-book.md` as `test_the_brand_book_allows_motion_in_four_places` reads it.
And, in `tests/web/test_design_tokens.py`: "default ten" twice in `ScreenTable.md` with "default nine" absent, and `ScreenTable.md` naming the Quality column: "a bar of five segments" and "the tooltip leads with the number".
- [ ] **Step 2: Run them to see them fail.**
- [ ] **Step 3: Write the documents.** In the brand book, `FADE` follows the sentence on 4.5:1 under Visual foundations, as one paragraph with it. In `CLAUDE.md`, `FADE` ends the paragraph on the brand book; the sentence on motion stays as it is. In `ScreenTable.md`: the default ten, and a paragraph on the Quality column, its cell, its dash and its tooltip. In the archive's `README.md`, a note "**Patched in the repository on 2026-12-27**" before "## New in this build", naming the three files and B-221. Pack the archive again by the recipe of `docs/superpowers/plans/2026-12-09-portfolio.md:1580-1585`: the same name, the members' order as `tar -tzf` lists it, `--owner=0 --group=0`, no gzip time; `tar -tvzf` before and after differs in the three members alone.
- [ ] **Step 4: Write the backlog.** New items from B-460, in Later: the three signals beside the rank (distress, manipulation, losses); a filter on the rank and a column in Statistics; the history of a company's rank; a reference kind so a report can cite the rank, with the glossary's terms; a new name for the "quality warnings" and for the Financials tab's "Quality scores"; a split that FMP did not yet restate reads as dilution.
- [ ] **Step 5: Bring the design up to the build:** a paragraph "The build" in its decision log for every choice that differs from its text.
- [ ] **Step 6: Run the full check and commit.** Message: "Allow the fade of a part's bar and number in the brand book and the project's instructions, name the Quality column in the design system's documents, and move the Quality rank's leftovers to the backlog."

---

### Task 9: Acceptance

**Files:**
- Modify: `docs/method.md` (`### 17.7 Worked numbers`), `src/fairband/web/static/methodology.html` (the worked example), `tests/web/test_methodology.py` (`EXAMPLES`, the examples' dates), `tests/test_method_doc.py`, the design ("Acceptance readout")

- [ ] **Step 1: Push the branch** for the Windows CI, on the founder's word, and wait for it to pass. `grep -rn "read_text()" src tests` gives no line.
- [ ] **Step 2: Two revalues of one copy.** Copy the live store to a scratch folder with SQLite's backup API, the source opened `mode=ro`. Export the base commit's code with `git archive 6a6be91 src` and unpack it in the scratch folder. A small script sets `FAIRBAND_DATA_DIR` in its process and calls `fairband.__main__.main(["refresh", "--kind", "revalue"])`: first with the base commit's `src` first on `sys.path`, then with the branch's, after `main(["migrate"])`. Compare the two refreshes' snapshots company by company: every column and every intermediate of the second equals the first's. Bound each wait: the copy of 9.6 GB took 9 minutes on 2026-11-24 and the live revalue of 1,566 companies 229 s on 2026-12-03; stop and report where the copy passes 30 minutes or a revalue 20.
- [ ] **Step 3: Read the ranking.** About 1,450 companies ranked. Count the companies by reason. The ten companies of the design's 4.2 are within 3 points of its table, or the readout says why not. Each of the five segments holds between 250 and 330 companies. A company with a linked ticker shows one rank on both rows.
- [ ] **Step 4: A scoped refresh and a price refresh** on the copy, with the key of the live configuration and one company: the scoped refresh writes that company's record and a new ranking; the price refresh writes neither.
- [ ] **Step 5: Write the worked numbers** of Fastenal from the copy, each figure as the store holds it, in `docs/method.md` 17.7 and as `<h3 class="heading">Worked example: Fastenal</h3>` on the Methodology page, with its dated caption and the link `<a href="#" data-find="FAST">Open today's row</a>`: the seven measures, their ranks, the five parts and the Quality. Add `FAST` to `EXAMPLES` in `tests/web/test_methodology.py`, and give the page's dated caption (`app-prose__asof`) and `test_the_examples_are_dated_to_methods_1_4_1_7_and_1_8` the example's own date and the Quality version. Pin 17.7's figures against the page's in `tests/test_method_doc.py`, as the other worked numbers are pinned.
- [ ] **Step 6: The look,** in the cached Chromium on the copy, in both themes, at 1366 and 1920 px wide: the Screen's column and its sort both ways; the tooltip near the window's bottom; a row with no rank; the block of a ranked company, a short record and a company with no rank. Save the pictures outside the repository.
- [ ] **Step 7: Write the readout** in the design, "Acceptance readout", with the counts of steps 2 to 4, and commit the documents.
- [ ] **Step 8: The founder's look.** Then, on his word and in this order: the merge to main, the restart of `fairband.service`, which takes migration 018, a revalue of every company on the live store, and the push. Remove the worktree and the scratch copy after the push.
