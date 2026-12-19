# The Quarter by Segment (Slides, Part 2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A report's deck gains a fourteenth slide, The quarter by segment, whose lines an agent names by two labels of a filing's sheet and whose every figure the server reads from the stored filings.

**Architecture:** The fields document gains the key `segments`, a map of lines. At the write the server fetches the filing reports of the last three quarters through the pass-through, reads each line's figures by a pure reader, computes growth, its change and its word, and stores that table with the deck in a new column of `report_slides`. The read serves the stored table, and the page script draws one more slide.

**Tech Stack:** Python 3.13, FastAPI, pydantic, sqlite; plain JavaScript on the vendored React 18 and the design system's bundle; node and the cached Playwright Chromium for the look.

**Spec:** `docs/superpowers/specs/2026-12-19-slides-segments-design.md` (below, "the design"; section numbers are its own). It rests on part 1, `docs/superpowers/specs/2026-12-17-slides-view-design.md` ("part 1"), which holds wherever the design is silent. The model of the look is the function `segments` of `docs/superpowers/specs/2026-12-17-slides-view-mockup/mock.js` with its rules in `mock.css`.

## Global Constraints

- Work in a git worktree (`superpowers:using-git-worktrees`). The live server reads page files from the main checkout, so no unfinished file is saved under the main checkout's `src/fairband/web/static`.
- `uv run` for every command. Before every commit: `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q -n auto`. Run one test or one file without `-n auto`. Do not pipe a check through `tail` in an `&&` chain. A commit of documents alone runs the shorter check of `CLAUDE.md`.
- A commit message is one plain sentence in the imperative and ends with `Co-Authored-By: Claude <model> <noreply@anthropic.com>`, the model that wrote the change.
- No merge to main, no push and no restart of `fairband.service` without the founder's word. The repository is public.
- A server started for a check runs with `fairband serve --no-schedule`, on a scratch store or a copy of the live one, on a spare port.
- Never commit vendor data or a report on file: every sheet, deck and fixture of a test is synthetic, with invented labels and figures. Never print, log or store a key. The acceptance's outputs hold real figures and stay outside the repository.
- Every file a test reads as text is read with `encoding="utf-8"`: the CI runs on Windows too.
- The one vendor call of this plan is `Passthrough.fetch("filing-report", company, {"year": ..., "period": ...})`, made outside any transaction. No test calls a vendor.
- The exact names: the key `segments`; the slide's name "The quarter by segment", the sixth of `SLIDES`, after `quarter`; the words `Declining`, `Decelerating`, `Accelerating`, `Steady` and "Line changed"; a turn of 1.5 points and a floor of 5%; 12 days of tolerance on a column's date; the migration `017_slides_segments.sql` and its column `segments`; the version stays `fairband-slides/1`.
- The view writes nothing and computes no figure: the read gives every figure the page draws. The page formats only a figure's all-zero decimals away.
- Brand book: neutral by default; `--move-up` for a rise and `--move-down` for a fall, always with a sign or a word; sentence case; numbers in mono; borders, not shadows; no icons; no motion on this view.
- Page text is written for equity investors: simple, and it assumes finance knowledge.
- Dispatched subagents, reviewers included, run on Opus 5.5 at xhigh (the founder, 2026-11-10).

## Review Focus

1. **The quarterly report is not on file yet.** A report is often written between the earnings release and the filing. The write answers the finding "leave `segments` out" at `segments`, a 422, and never a 500. Test in Task 5 (`test_a_newest_quarter_with_no_filing_report_is_a_finding`).
2. **A sheet whose three-month columns hold other dates**, an earlier quarter or a later period: the column is found by the quarter's end, never by its place. Test in Task 1 (`test_the_quarter_s_column_is_found_by_its_date`).
3. **A year of 53 weeks and a leap day**: a column six days off the stored quarter's end is the quarter's, and the day a year before 29 February is 28 February. Test in Task 1 (`test_a_date_six_days_off_is_the_quarter_s`) and Task 3 (`test_the_day_a_year_before_a_leap_day`).
4. **A company that reports half-years, or in another currency**: no quarter is found and the write answers the first finding; a reporting currency's code stands in the revenue column's head and in the figures the number check reads. Test in Task 5 (`test_half_years_give_no_quarter`, `test_the_table_s_figures_carry_the_currency`).
5. **A deck stored before this part**: its column is null, it reads with thirteen slides and the numbers it had. And a deck with `segments` and without `outlook` and `claims` closes its numbers up. Test in Task 4 (`test_a_row_of_before_reads_with_no_table`) and Task 5 (`test_a_deck_without_the_key_reads_as_before`, `test_left_out_slides_close_up_around_the_segments`).

## File Map

| File | Responsibility |
|---|---|
| Create `src/fairband/reports/segments.py` | The reader of a filing report's sheets (columns, heads, a figure by address) and the slide's table (the quarters' figures, growth, change, word, findings). Pure: no store, no web |
| Modify `src/fairband/reports/slides.py` | The fields of `segments`; its place in `SLIDES`; its labels left out of the number check |
| Create `src/fairband/store/migrations/017_slides_segments.sql`; modify `src/fairband/store/slides.py` | The column and its read and write |
| Modify `src/fairband/web/slides_page.py`, `slides_api.py`, `app.py` | The quarters of a report, the fetch of the filings, the check's findings, the table's figures for the number check, the read |
| Modify `src/fairband/web/static/company_research_slides.js`, `static/index.html` | The slide's body and its rules |
| Modify `src/fairband/mcp/server.py`, `playbook/fairband-research/SKILL.md`, `reference/slides.md`, `reference/tools.md` | The tools' words, the playbook's step, the fields' reference |
| Create `tests/support/filing_sheets.py`, `tests/reports/test_segments.py`; modify `tests/support/slides.py`, `tests/support/slides_answers.py`, `tests/reports/test_slides.py`, `tests/store/test_slides.py`, `tests/store/test_db.py`, `tests/web/test_slides_api.py`, `tests/web/test_slides_page.py`, `tests/web/test_company_research_slides.py` | The tests of each part |
| Modify `docs/method.md`, `docs/agents.md`, `docs/backlog.md`, both designs | The documents |

---

### Task 1: The reader of a filing's sheets

**Files:**
- Create: `src/fairband/reports/segments.py`, `tests/support/filing_sheets.py`
- Test: `tests/reports/test_segments.py`

**Interfaces:**
- Consumes: `reports.filing_report.served` and the payload's form as that module's docstring states it (a sheet is a list of rows, a row an object of one key, its label, whose value is the list of its cells; the first row is the title and the spans; a row `items` among the first three holds the dates).
- Produces, in `reports/segments.py`:
  - `TOLERANCE_DAYS = 12`
  - `Filing` (frozen dataclass): `year: int`, `period: str` (`FY`, `Q1` to `Q3`), `response_id: int`, `report: Mapping[str, Any]`.
  - `Address` (frozen dataclass): `row: str`, `heads: tuple[str, ...] = ()`, `sheet: str | None = None`.
  - `Cell` (frozen dataclass): `response_id: int`, `sheet: str` (the sheet's served name, as a `filing:` ref names it), `row: int`, `col: int`.
  - `Read` (frozen dataclass): `value: float | None` (in units, the title's scale applied), `cell: Cell | None`, `clash: bool`.
  - `Candidate` (frozen dataclass): `head: str | None`, `title: str` (the sheet's title, its first row's label).
  - `spans(rows: Sequence[Any]) -> list[tuple[int, date] | None]`: a column's months and date; `None` for a column with no span or no date.
  - `scale(title: str) -> float`: 1e9, 1e6 or 1e3 for "$ in Billions", "$ in Millions", "$ in Thousands" in the title, without regard to case; else 1.0.
  - `figure_rows(rows: Sequence[Any]) -> list[tuple[int, str | None, str, list[Any]]]`: each row with a number in it as its index, its head, its served label and its cells.
  - `read(filing: Filing, address: Address, months: int, day: date) -> Read`
  - `candidates(filing: Filing, row: str, months: int, day: date) -> list[Candidate]`: the rows of that label with a number in the column wanted, under any head, in any sheet, five at most, each head and title once.
- Produces, in `tests/support/filing_sheets.py`:
  - `sheet(title: str, spans: Sequence[str | None], dates: Sequence[str], rows: Sequence[tuple[str, Sequence[Any]]]) -> list[dict[str, list[Any]]]`: the title row with `spans` as its cells, the row `items` with `dates`, then `rows`. A test that needs a missing trailing cell passes shorter `spans`.
  - `filing(year: int, period: str, response_id: int = 1, **sheets: list[dict[str, list[Any]]]) -> Filing`: a report with `symbol` `EXMP`; a keyword's underscores are the sheet name's spaces.

The rules, from the design's section 8:

- **A span.** A title cell reads `N Months Ended`. A column's span is its own title cell, or the cell before it where its own is `None` or missing. A title cell that is an empty text is a column with no span, and it ends the span before it. A date is the leading `Mon. DD, YYYY` of the `items` cell, which may hold more words after it.
- **A head.** A row with no figure is a row whose every cell is `""` or `None`. A head is such a row whose served label stands once among the sheet's rows with no figure. A figure row's head is the nearest head above it, `None` where none is above. The row `items` and the title row are neither.
- **A number** is an `int` or a `float` and no `bool`. A text cell, "[1]" among them, is no figure.
- **A read.** Over every sheet of the filing whose title holds `address.sheet` (where given, without regard to case): the figure rows whose label equals `address.row` and whose head is one of `address.heads` (where it gives any), labels compared as `served` serves them and without regard to case. In such a row, the cells of the columns whose span is `months` and whose date is within `TOLERANCE_DAYS` of `day`. Where one sheet holds two such columns with different figures in the row, that sheet gives nothing for the row. All figures found equal: `Read(value, the first cell, False)`. Two different: `Read(None, None, True)`. None: `Read(None, None, False)`.

- [ ] **Step 1: Write the failing tests** in `tests/reports/test_segments.py`, on sheets made with `sheet` and `filing`. `D1 = "Oct. 31, 2026"`, `D0 = "Oct. 31, 2025"`, `d1 = date(2026, 10, 31)`, `d0 = date(2025, 10, 31)`, `T = "Segments - Revenue by Product (Details) - USD ($) $ in Millions"`.

```python
def test_a_merged_head_carries_its_span() -> None:
    rows = sheet(T, ["3 Months Ended", None, "9 Months Ended"], [D1, D0, D1, D0], [])
    assert spans(rows) == [(3, d1), (3, d0), (9, d1), (9, d0)]


def test_an_empty_head_is_a_column_with_no_span() -> None:
    rows = sheet(T, ["3 Months Ended", ""], [D1, "Jul. 31, 2026"], [])
    assert spans(rows) == [(3, d1), None]


def test_a_head_stands_once_among_the_rows_with_no_figure() -> None:
    rows = sheet(T, ["3 Months Ended"], [D1, D0], [
        ("Revenue", ["", ""]), ("Revenues", [1000, 900]),
        ("Alpha | Tools", ["", ""]), ("Revenue", ["", ""]), ("Revenues", [600, 500]),
        ("Operating income:", ["", ""]), ("Segment income", [120, 100]),
    ])
    assert [(head, label) for _, head, label, _ in figure_rows(rows)] == [
        (None, "Revenues"), ("Alpha | Tools", "Revenues"), ("Operating income:", "Segment income"),
    ]


def test_the_quarter_s_column_is_found_by_its_date() -> None:
    dates = ["Jan. 31, 2027", D1, "Jul. 31, 2026", D0]
    f = filing(2027, "Q1", revenue=sheet(T, ["3 Months Ended"], dates, [("Sales", [9, 600, 7, 500])]))
    assert read(f, Address("Sales"), 3, d1).value == 600e6
    assert read(f, Address("Sales"), 3, d0).value == 500e6


def test_a_date_six_days_off_is_the_quarter_s() -> None:
    f = filing(2027, "Q1", revenue=sheet(T, ["3 Months Ended"], ["Oct. 25, 2026"], [("Sales", [600])]))
    assert read(f, Address("Sales"), 3, d1).value == 600e6
    assert read(f, Address("Sales"), 3, date(2026, 11, 7)).value is None  # thirteen days


def test_equal_figures_in_two_sheets_are_one_and_different_ones_clash() -> None: ...
def test_sheet_chooses_between_two_sheets() -> None: ...
def test_one_date_in_two_columns_of_different_figures_gives_no_figure() -> None: ...
def test_heads_left_out_takes_the_row_under_any_head() -> None: ...
def test_the_second_of_two_heads_finds_the_row() -> None: ...
def test_labels_are_compared_served_and_without_case() -> None: ...
def test_the_scale_is_the_title_s() -> None: ...           # thousands, millions, billions, none
def test_a_cell_that_is_no_number_is_no_figure() -> None: ...  # "[1]", "", None, True
def test_candidates_name_each_row_s_head_and_title_up_to_five() -> None: ...
def test_a_read_names_the_cell_it_was_read_from() -> None: ...  # Cell(response_id, sheet, row, col)
```

Each test left as a name asserts the rule of the same words above with one sheet or two.

- [ ] **Step 2: Run** `uv run pytest -q tests/reports/test_segments.py`. Expected: FAIL, the module is not there.
- [ ] **Step 3: Write** the reader and the two helpers of the tests' support.
- [ ] **Step 4: Run** the file again. Expected: PASS.
- [ ] **Step 5: Commit.** Message: `Read a line's figure from a filing report's sheets by its row and its head, the column found by its span and its date.`

---

### Task 2: The fields of `segments`

**Files:**
- Modify: `src/fairband/reports/slides.py`
- Test: `tests/reports/test_slides.py`; `tests/support/slides.py` (a synthetic map)

**Interfaces:**
- Consumes: `_Fields`, `_Slide`, `_text`, `_count`, `Note`, `_read_as`, `SLIDES`, `NAMES`, `OPTIONAL`, `Deck`, `read_fields` of `reports/slides.py`.
- Produces:
  - `SEGMENT_LINES = 9`, the most lines of a map in all (Task 6 measures it and may lower it).
  - `SegmentRow(_Fields)`: `row` ≤ 120; `heads`, 0 to 3 texts each ≤ 200, `[]` where left out; `sheet` ≤ 80, optional.
  - `SegmentLine(SegmentRow)`: adds `name` ≤ 32 and `changed: Literal[True] | None = None`.
  - `SegmentGroup(_Fields)`: `name` ≤ 30; `revenue: SegmentRow | None`; `profit: SegmentRow | None`; `margin: Literal["operating", "gross", "pre-tax"] | None`; `lines`, 1 to 6 `SegmentLine`.
  - `Segments(_Slide)`: `groups`, 1 to 3; `intersegment: Literal[True] | None = None`; `notes`, 0 to 2 `Note`, `[]` where left out.
  - `Deck.segments: Segments | None = None`, placed after `quarter`. `SLIDES` holds `"segments"` after `"quarter"`; `NAMES["segments"] = "The quarter by segment"`; `OPTIONAL` holds it.
  - `tests/support/slides.py`: `segments_fields() -> dict[str, Any]`, a map of two groups, one with `revenue` and `profit`, three lines in all, one `changed`, and one note.

The rules:

- `profit` is given with `revenue` alone, and `margin` with `profit` alone: each a finding of form at the group's path.
- More than `SEGMENT_LINES` lines in all is a finding of form at `segments.groups`.
- The key is no longer reserved: `_RESERVED` and its refusal go.
- The number check reads `title` and each note's `name` and `text`, as words, the note being The business slide's `Note`. It reads no other text of `segments`: a group's and a line's `name`, a `row`, a head and a `sheet` are labels, and a label may hold a number ("Suite 365"). Give those fields a validator of their own and have `_read_as` leave them out, as it leaves a choice of words out. *The plan's call.*

- [ ] **Step 1: Write the failing tests.**

```python
def test_a_deck_with_segments_reads() -> None:
    deck, findings = read_fields({**fields(), "segments": segments_fields()})
    assert findings == [] and deck is not None and deck.segments is not None
    assert deck.segments.groups[0].lines[0].heads  # a list, as written


def test_a_deck_without_segments_is_as_valid_as_before() -> None:
    deck, findings = read_fields(fields())
    assert findings == [] and deck is not None and deck.segments is None


def test_segments_stands_sixth() -> None:
    assert SLIDES.index("segments") == SLIDES.index("quarter") + 1 == 5
    assert NAMES["segments"] == "The quarter by segment" and "segments" in OPTIONAL


@pytest.mark.parametrize(("change", "where"), [
    (lambda s: s["groups"][0].pop("revenue"), "segments.groups[0]"),      # profit without revenue
    (lambda s: s["groups"][1].update(margin="gross"), "segments.groups[1]"),  # margin without profit
    (lambda s: s.update(groups=[group(4), group(4), group(4)]), "segments.groups"),  # twelve lines in all, each group within its six
    (lambda s: s["groups"][0]["lines"][0].update(heads=["a", "b", "c", "d"]), "segments.groups[0].lines[0].heads"),
    (lambda s: s.update(intersegment=False), "segments.intersegment"),
])
def test_a_map_of_the_wrong_form_is_a_finding(change, where) -> None:
    s = segments_fields(); change(s)
    deck, findings = read_fields({**fields(), "segments": s})
    assert deck is None and [f.where for f in findings] == [where]


def test_the_number_check_reads_the_title_and_the_notes_alone() -> None:
    s = segments_fields()
    s["groups"][0]["lines"][0].update(name="Suite 365", row="Revenue 365", heads=["Plan 2400 | Tools"])
    deck, _ = read_fields({**fields(), "segments": s})
    paths = [path for path, _, _ in texts(deck) if path.startswith("segments")]
    assert paths == ["segments.title", "segments.notes[0].name", "segments.notes[0].text"]
```

Change the tests that expect the reserved key's refusal: the key now reads.

- [ ] **Step 2: Run** `uv run pytest -q tests/reports/test_slides.py`. Expected: the new tests fail.
- [ ] **Step 3: Write** the models, the two rules and the labels' validator.
- [ ] **Step 4: Run** the file, then `uv run pytest -q tests/test_method_doc.py tests/test_playbook.py tests/web/test_slides_page.py tests/web/test_slides_api.py`. Where one of them reads the reserved key or the count of `SLIDES` from a document, change that document's sentence in this task; the rest of the documents is Task 7. Expected: PASS.
- [ ] **Step 5: Commit.** Message: `Add the fields of the quarter by segment to the slides' document: groups of lines, each a row and its heads in a filing's sheets.`

---

### Task 3: The slide's table

**Files:**
- Modify: `src/fairband/reports/segments.py`
- Test: `tests/reports/test_segments.py`

**Interfaces:**
- Consumes: Task 1's reader; `Segments`, `SegmentRow` of Task 2; `Finding` as `reports/slides.py` uses it (`where`, `what`, `detail`).
- Produces:
  - `TURN = 1.5` (points), `FLOOR = 0.05`.
  - `Quarter` (frozen dataclass): `year: int`, `period: str` (`Q1` to `Q4`), `end: date`, `stored: str` (the store's name, `2027-Q1`), `tick: str` (`Q1 27`), `revenue: float | None` (the stored quarter's revenue, in units).
  - `filings_needed(quarters: Sequence[Quarter]) -> list[tuple[int, str]]`: `(year, period)` for a first to third quarter; `(year, "FY")` and `(year, "Q3")` for a fourth; each once, in the quarters' order.
  - `year_before(day: date) -> date`: the same day a year before, 28 February for 29 February.
  - `growth(now: float | None, ago: float | None) -> float | None`: `now / ago - 1`; `None` where either is `None` or `ago <= 0`.
  - `word(growth: float | None, change: float | None) -> str | None`, `change` in points.
  - `table(segments: Segments, quarters: Sequence[Quarter], filings: Mapping[tuple[int, str], Filing]) -> tuple[list[Finding], dict[str, Any] | None]`: `quarters` the newest first, one to three; `filings` holds the filings on file among `filings_needed(quarters)`. The table is `None` where there is a finding.
  - `MISSING = "FMP holds no quarterly report of the newest quarter: leave segments out"`, the detail of the first finding of the design's section 9, which Task 5 uses too.

The rules, from the design's sections 6, 8 and 9:

- **A quarter's two figures.** A first to third quarter: the filing `(year, period)`, the columns of 3 months at `end` and at `year_before(end)`. A fourth quarter: the filing `(year, "FY")`, 12 months at `end` and a year before, less the filing `(year, "Q3")`, 9 months at the day 91 days before `end` and a year before that day; the tolerance covers a quarter of fourteen weeks. A fourth quarter needs all four reads.
- **The word.** `None` where the growth is `None`. `Declining` where the growth is below zero. Else `None` where the change is `None`. Else `Decelerating` where the change is −1.5 or below; `Accelerating` where it is 1.5 or above and the growth is 5% or more; else `Steady`. Growth and change are compared before any rounding.
- **A line marked changed** has no change and no word, and a figure of it that needs a subtraction is `None`: a fourth quarter's revenue and growth.
- **The findings**, each `Finding(where, what, detail)` with `where` the path (`segments`, `segments.groups[0].lines[1]`, `segments.groups[0].revenue`, `segments.groups[0].profit`):
  1. The newest quarter's filing is not in `filings`, or holds no column of 3 months at the quarter's end (12 months for a fourth quarter): at `segments`, detail `MISSING`.
  2. A row with no figure in the newest quarter, at its path. The detail lists `candidates` of the newest filing as `head` and `title`.
  3. A clash in any filing, at the row's path, with the same list from that filing.
  4. A line not marked `changed` with no figure in an earlier quarter whose filings are all in `filings`, at the line's path, with the list from the filing where the row was not found. An earlier quarter with a filing not in `filings` is no finding: its growth is `None`.
  5. A line whose newest revenue is zero or below, or above the newest quarter's `revenue` by over 1% where that is not `None`.
  6. The lines' newest revenues add to more than the newest quarter's `revenue` by over 1%, unless `segments.intersegment`: at `segments.groups`.
- **The table**, the keys the store, the read and the page share:

```python
{
    "quarters": [{"period": "2026-Q3", "tick": "Q3 26"}, ...],  # the oldest first
    "groups": [{
        "name": "Tools",
        "revenue": {"now": 3.1e9, "growth": 0.153, "source": "..."} | None,
        "margin": {"name": "Operating margin", "now": 0.76, "ago": 0.79} | None,
        "lines": [{
            "name": "Alpha",
            "revenue": 1.4e9 | None, "revenueSource": "..." | None,
            "growth": [0.224, 0.196, 0.189],    # a quarter each, the oldest first; None a dash
            "sources": ["...", "...", "..."],   # the same order; None where no figure
            "change": -0.7 | None, "word": "Steady" | None, "changed": False,
            "cells": [[response_id, sheet, row, col], ...],  # every cell read for the line
        }],
    }],
}
```

  A margin's name is `Operating margin`, `Gross margin` or `Pre-tax margin`. A margin is the profit over the revenue, now and a year before. A source is one sentence that names the filing (the quarterly report of a quarter, the annual report of a year), the sheet's title and the row's label with its head; a fourth quarter's names both filings.

- [ ] **Step 1: Write the failing tests**, the filings made with Task 1's helpers.

```python
@pytest.mark.parametrize(("growth", "change", "expected"), [
    (0.10, 1.5, "Accelerating"), (0.10, 1.4, "Steady"),
    (0.049, 2.0, "Steady"), (0.05, 1.5, "Accelerating"),
    (0.10, -1.5, "Decelerating"), (0.10, -1.4, "Steady"),
    (-0.01, 3.0, "Declining"), (-0.01, None, "Declining"),
    (0.10, None, None), (None, None, None),
])
def test_the_word(growth, change, expected) -> None:
    assert word(growth, change) == expected


def test_the_day_a_year_before_a_leap_day() -> None:
    assert year_before(date(2028, 2, 29)) == date(2027, 2, 28)


def test_the_filings_three_quarters_need() -> None:
    q = lambda y, p: Quarter(y, p, date(2000, 1, 1), f"{y}-{p}", p, None)
    assert filings_needed([q(2027, "Q2"), q(2027, "Q1"), q(2026, "Q4")]) == [
        (2027, "Q2"), (2027, "Q1"), (2026, "FY"), (2026, "Q3"),
    ]
    assert filings_needed([q(2026, "Q4"), q(2026, "Q3"), q(2026, "Q2")]) == [
        (2026, "FY"), (2026, "Q3"), (2026, "Q2"),
    ]


def test_a_fourth_quarter_is_the_year_less_nine_months() -> None:
    # the annual report: 12 months 4000 and 3400; the third quarter's: 9 months 2900 and 2500
    findings, built = table(one_line(), [Q4, Q3, Q2], FILINGS)
    line = built["groups"][0]["lines"][0]
    assert findings == [] and line["revenue"] == 1100e6
    assert line["growth"][-1] == pytest.approx(1100 / 900 - 1)


def test_a_changed_line_has_no_change_no_word_and_no_figure_by_subtraction() -> None: ...
def test_a_line_with_no_row_in_an_earlier_filing_is_a_finding_unless_changed() -> None: ...
def test_an_earlier_filing_not_on_file_leaves_a_dash() -> None: ...
def test_a_newest_quarter_with_no_filing_is_the_first_finding() -> None: ...   # where "segments", detail MISSING
def test_a_newest_filing_with_no_column_at_the_quarter_s_end_is_the_first_finding() -> None: ...
def test_a_row_with_no_figure_lists_the_candidates() -> None: ...
def test_two_different_figures_are_a_finding() -> None: ...
def test_a_revenue_of_zero_or_above_the_quarter_s_is_a_finding() -> None: ...
def test_lines_that_add_to_more_than_the_revenue() -> None: ...   # refused; stored with intersegment
def test_lines_that_add_to_less_are_no_finding() -> None: ...
def test_a_group_s_revenue_and_margin() -> None: ...             # the margin's three names
def test_the_table_s_keys() -> None: ...                         # exactly the keys above
def test_every_finding_comes_in_one_answer() -> None: ...        # two lines at fault give two findings
```

- [ ] **Step 2: Run** the file. Expected: the new tests fail.
- [ ] **Step 3: Write** the quarters' reads, the word, the findings and the table.
- [ ] **Step 4: Run** the file. Expected: PASS.
- [ ] **Step 5: Commit.** Message: `Compute the quarter by segment from the filings: each line's revenue, its growth in three quarters, the change in points and its word, with a finding for a map that does not resolve.`

---

### Task 4: The column

**Files:**
- Create: `src/fairband/store/migrations/017_slides_segments.sql`
- Modify: `src/fairband/store/slides.py`
- Test: `tests/store/test_slides.py`; the tests of `tests/store/test_db.py` that list the applied migrations

**Interfaces:**
- Produces:
  - The column `segments` of `report_slides`: text, JSON, null for a deck with no such slide.
  - `SlidesRow.segments: dict[str, Any] | None`.
  - `insert_slides(conn, report_id, version, fields, cites, writer, at, segments: Mapping[str, Any] | None = None) -> int`.

- [ ] **Step 1: Write the failing tests.**

```python
def test_a_deck_s_table_is_stored_and_read(conn, report_id) -> None:
    table = {"quarters": [{"period": "2026-Q3", "tick": "Q3 26"}], "groups": []}
    insert_slides(conn, report_id, VERSION, {"call": {}}, [], WRITER, AT, segments=table)
    assert latest_slides(conn, report_id).segments == table


def test_a_row_of_before_reads_with_no_table(conn, report_id) -> None:
    insert_slides(conn, report_id, VERSION, {"call": {}}, [], WRITER, AT)
    assert latest_slides(conn, report_id).segments is None
```

- [ ] **Step 2: Run** `uv run pytest -q tests/store/test_slides.py tests/store/test_db.py`. Expected: FAIL.
- [ ] **Step 3: Write** the migration, an `alter table ... add column`, and the row's read and write.
- [ ] **Step 4: Run** both files. Expected: PASS.
- [ ] **Step 5: Commit.** Message: `Store a deck's computed table of the quarter by segment in a new column of report_slides.`

---

### Task 5: The write and the read

**Files:**
- Modify: `src/fairband/web/slides_page.py`, `src/fairband/web/slides_api.py`, `src/fairband/web/app.py`
- Test: `tests/web/test_slides_api.py`, `tests/web/test_slides_page.py`

**Interfaces:**
- Consumes: `table`, `filings_needed`, `Quarter`, `Filing`, `MISSING` (Tasks 1 and 3); `Deck.segments` (Task 2); `insert_slides(..., segments=)`, `SlidesRow.segments` (Task 4); `Passthrough.fetch`, `Fetched`, `PassthroughBusy`, `NotServed`, `VendorError` as `web/filings_api.py` uses them; `stored_quarters`, `quarters_table`, `_QUARTER`, `_tick`, `text_figures`, `deck_json` of `web/slides_page.py`.
- Produces:
  - `add_slides_routes(app, conn_factory, policy, tax, clock, passthrough: Passthrough | None)`; `app.py` passes the pass-through it holds.
  - `slides_page.segment_quarters(conn, company: str, snapshot: SnapshotRow) -> list[Quarter]`: the newest three stored periods that ended on or before the snapshot's data date and that the store names as quarters (`_QUARTER`), the newest first, as far back as they follow each other with no gap. A period the store names otherwise, a half-year, is none.
  - `slides_page.segments_figures(table: Mapping[str, Any], currency: str | None) -> list[str]`: the table's figures as text, for rule 3 of part 1's number check, in the forms `text_figures` gives: each revenue in millions of the currency, each growth and margin in percent to one decimal with its sign, each change in percentage points with its sign.
  - The read: `deck_json` gives the slide of the key `segments` as `{"key", "n", "name", "fields", "server"}` with `server` the stored table and its `currency`; a deck with no stored table has no such slide, whatever its fields hold.

The write, in this order:

1. Read the report and the fields as today. A document with no `segments` takes today's path unchanged, and no filing is fetched.
2. With `segments`: before the write's transaction, on a connection that holds no transaction, find the company (`main_ticker`) and `segment_quarters`. No quarter: the finding at `segments` with the detail `MISSING`.
3. Fetch each of `filings_needed(quarters)` with `passthrough.fetch("filing-report", company, {"year": str(year), "period": period})`, outside any transaction. A stored copy is reused whatever its age, so a second write calls no vendor.
4. What a fetch gives:
   - A usable report: a `Filing` with the response's id.
   - FMP holds none (the stored row has an error, the pass-through's `unusable payload`): the newest quarter's is finding 1 of Task 3 through `table`; an earlier one is left out of `filings`.
   - No pass-through (the server has no FMP key), or the plan does not serve the route (`NotServed`): a finding at `segments` that says so and "leave `segments` out".
   - The pass-throughs are busy, or a vendor's failure (`PassthroughBusy`, `VendorError`): a finding at `segments` that says to send the deck again. No deck is stored with dashes that a passing failure left.
5. In the transaction, as today, then `table(deck.segments, quarters, filings)`. Its findings and the number check's findings go into one 422. The number check gets `segments_figures` of the table among the server's figures; with no table it gets none of them.
6. On success the table, with `currency`, is stored with the deck.

- [ ] **Step 1: Write the failing tests.** A fake pass-through answers `fetch` from a dict of `(year, period)` to a synthetic report and counts its calls; model it on the fake of `tests/web/test_filings_api.py`. The store of the tests holds stored quarters for the company, as `tests/web/test_slides_page.py` builds them.

```python
def test_a_deck_with_segments_is_stored_with_its_table(client, passthrough) -> None:
    answer = client.post(DECK, json={"fields": {**fields(), "segments": segments_fields()}}, headers=AGENT)
    assert answer.status_code == 201
    slide = next(s for s in client.get(DECK).json()["slides"] if s["key"] == "segments")
    assert slide["n"] == 6 and slide["name"] == "The quarter by segment"
    assert slide["server"]["groups"][0]["lines"][0]["word"] in WORDS


def test_a_deck_without_the_key_reads_as_before(client, passthrough) -> None:
    client.post(DECK, json={"fields": fields()}, headers=AGENT)
    assert [s["key"] for s in client.get(DECK).json()["slides"]] == [k for k in SLIDES if k != "segments"]
    assert passthrough.calls == []


def test_a_newest_quarter_with_no_filing_report_is_a_finding(client, passthrough) -> None:
    passthrough.absent.add(NEWEST)
    answer = client.post(DECK, json={"fields": {**fields(), "segments": segments_fields()}}, headers=AGENT)
    assert answer.status_code == 422
    assert [(f["where"], f["detail"]) for f in answer.json()["findings"]] == [("segments", MISSING)]


def test_half_years_give_no_quarter(...) -> None: ...            # the same finding, no fetch
def test_no_fmp_key_is_a_finding(...) -> None: ...               # the app built with passthrough=None
def test_a_plan_that_does_not_serve_the_route_is_a_finding(...) -> None: ...
def test_a_busy_pass_through_says_to_send_again(...) -> None: ...
def test_an_earlier_filing_fmp_does_not_hold_leaves_a_dash(...) -> None: ...
def test_the_filings_are_fetched_outside_the_write_s_transaction(...) -> None: ...  # the fake asserts conn.in_transaction is False
def test_a_second_write_reads_the_stored_filings(...) -> None: ...
def test_a_title_may_state_a_line_s_growth(...) -> None: ...     # rule 3: a figure of the table passes
def test_a_title_s_number_the_table_does_not_hold_is_a_finding(...) -> None: ...
def test_the_table_s_figures_carry_the_currency(...) -> None: ...  # "EUR 1,200 million" for a company in euros
def test_the_table_and_the_number_check_answer_together(...) -> None: ...  # one 422, both findings
def test_left_out_slides_close_up_around_the_segments(...) -> None: ...  # no outlook, no claims: n runs 1 to 12
def test_a_stored_deck_reads_the_same_after_its_filing_changes(...) -> None: ...  # the read reads no filing
def test_the_ledger_has_a_row_for_a_refused_map(...) -> None: ...
```

- [ ] **Step 2: Run** `uv run pytest -q tests/web/test_slides_api.py tests/web/test_slides_page.py`. Expected: the new tests fail.
- [ ] **Step 3: Write** `segment_quarters`, `segments_figures`, the write's two steps before its transaction, and the read.
- [ ] **Step 4: Run** both files. Expected: PASS.
- [ ] **Step 5: Commit.** Message: `Check a deck's map of segments against the filings at the write, fetched through the pass-through, and serve the stored table at the read.`

---

### Task 6: The slide

**Files:**
- Modify: `src/fairband/web/static/company_research_slides.js`, `src/fairband/web/static/index.html`; `src/fairband/reports/slides.py` (`SEGMENT_LINES`, where the measure lowers it)
- Test: `tests/web/test_company_research_slides.py`, `tests/web/test_slides_page.py` (the contract test); `tests/support/slides_answers.py`

**Interfaces:**
- Consumes: the slide `{key, n, name, fields, server}` of Task 5, `server` the table of Task 3 with `currency`; the builders of part 1's script: `band`, `cited`, `dash`, `percent`, `tidy`, `head`, `cell`, the classes `app-slides__dir--up` and `--down`.
- Produces:
  - `slides.segments = function (slide, deck)`, the body.
  - `tests/support/slides_answers.py`: `segments_slide() -> dict[str, Any]` and `answer_with_segments() -> dict[str, Any]`, the fourteen slides. `answer()` keeps its thirteen, so part 1's tests stand.

The body is the mockup's `segments`, with the design's section 6 where they differ:

- The table's head: a first row with "Revenue growth on the year before" over the quarters' columns; a second with `Segment`, `Revenue, <the newest tick>, <currency> million` (`$ million` for US dollars, the code before it otherwise), a column a quarter by its `tick`, `Change, points`, `Growth is`.
- A group's band, by `band`: the name, and at its right the group's revenue, "up" or "down" and its growth, then the margin's name, the margin now and "against <the margin a year before> a year before"; each part left out where the table has none.
- A line's row: the name; the revenue in millions with no decimals, or one decimal where the largest revenue of the table is under 100 million; each growth with its sign, the newest heavier; the change with its sign; the word. A `None` is `dash()`.
- The tone: `app-slides__dir--up` on the change and the word of `Accelerating`; `--down` on `Decelerating` and `Declining`; muted ink on `Steady`; "Line changed" in neutral ink, in the word's place, where `changed`.
- The hover: the revenue's `title` is `revenueSource`, each growth's its `sources` entry.
- The notes under the table by `cited`, the note's name in bold before its text, with `deck.notes`.

- [ ] **Step 1: Write the failing tests.**

```python
def test_the_quarter_by_segment() -> None:
    tree = _body("segments", answer_with_segments())
    assert [text(h) for h in classed(tree, "app-slides__th")] == [
        "Segment", "Revenue, Q1 27, $ million", "Q3 26", "Q4 26", "Q1 27", "Change, points", "Growth is",
    ]
    assert text(_one(tree, "app-slides__over")) == "Revenue growth on the year before"
    words = {text(w): w["props"]["className"] for w in classed(tree, "app-slides__word")}
    assert "app-slides__dir--up" in words["Accelerating"]
    assert "app-slides__dir--down" in words["Decelerating"] and "app-slides__dir--down" in words["Declining"]
    assert "app-slides__dir" not in words["Steady"] and "app-slides__dir" not in words["Line changed"]


def test_a_group_s_band_states_what_the_table_holds() -> None: ...   # with and without revenue and margin
def test_a_missing_figure_is_a_dash() -> None: ...
def test_a_changed_line_shows_line_changed_and_no_change() -> None: ...
def test_a_round_growth_shows_no_zero_decimals() -> None: ...        # +9%, not +9.0%
def test_a_figure_s_hover_names_its_filing() -> None: ...
def test_another_currency_stands_in_the_revenue_s_head() -> None: ... # "Revenue, Q1 27, EUR million"
def test_the_list_holds_fourteen_slides() -> None: ...                # the list, "6 / 14", Next from 5 to 6
```

And the contract test in `tests/web/test_slides_page.py`: the keys of `segments_slide()["server"]`, of a group and of a line equal those of `table(...)` on the synthetic filings, plus `currency`.

- [ ] **Step 2: Run** the page's tests. Expected: the new tests fail.
- [ ] **Step 3: Write** the body and its rules. The rules follow the mockup's `.sl-seg` and `.sl-t--grouped` rules in `mock.css`, under the names of part 1's page (`app-slides__`).
- [ ] **Step 4: Run** `uv run pytest -q tests/web/test_company_research_slides.py tests/web/test_slides_page.py`. Expected: PASS.
- [ ] **Step 5: Measure.** Serve the worktree on a scratch store with `--no-schedule`, answer the deck's read from the browser's own route with a deck at its most: a two-line title, three groups each with revenue and margin, `SEGMENT_LINES` lines with names at their limit, two notes at their limit. Open the slide in the cached Chromium at 1366 and 1920 px wide in both themes, with the scrollbars shown. The body fits its room with 8 px to spare. Where it does not, lower `SEGMENT_LINES` to the most that fits, change Task 2's test of it, and write the measured number in the design's section 7 (Task 7 commits the document).
- [ ] **Step 6: Commit.** Message: `Draw the quarter by segment: each line's revenue, its growth in three quarters, the change in points and the word.`

---

### Task 7: The tools, the playbook and the documents

**Files:**
- Modify: `src/fairband/mcp/server.py` (the descriptions of `slides_submit` and `slides`), `playbook/fairband-research/SKILL.md`, `playbook/fairband-research/reference/slides.md`, `playbook/fairband-research/reference/tools.md`
- Modify: `docs/method.md`, `docs/agents.md`, `docs/backlog.md`, `docs/superpowers/specs/2026-12-17-slides-view-design.md`, `docs/superpowers/specs/2026-12-19-slides-segments-design.md`
- Test: `tests/test_playbook.py`, `tests/test_method_doc.py`, `tests/mcp/` where a test reads a tool's description

What each says:

- **The playbook's step, The slides** gains the map. When to write it: the company's list of filing reports holds the newest quarter's, and the company reports revenue by line. How: open the sheet of the newest quarterly report that splits revenue by line; for each line copy the row's label and the label of its head, the row with no figure above it that names the line and stands once in the sheet, not the row repeated under every head; name each line as The business slide names it where it is the same line; start from the last deck's map (`slides` of the company's report before) and check that each line still stands. Add the head as the annual report writes it when a finding asks for it. Mark a line `changed` where it is new or a business moved into or out of it within the last five quarters, and say so in a note. Set `intersegment` where the lines hold sales between segments. A company with no quarterly report leaves `segments` out.
- **The fields' reference** (`reference/slides.md`) gains the design's section 7 as a row of its table, the address, the findings of section 9 with what to do for each, and the map in its one example, with invented labels. Its sentences on the reserved key and on thirteen slides change: up to fourteen.
- **`docs/method.md`**, the slides' part (16): the key, the server's read of the filings in four sentences (the column, the fourth quarter, the head, the scale), the word's rule, the findings, the stored table. **`docs/agents.md`** where it counts slides or names the reserved key.
- **The backlog**: B-404 moves to Done. New items: the half-year by segment; the year by segment for a company with an annual report alone; a deck written before the quarterly report is on file has no such slide until a new deck; and what the reviews of this plan leave open.
- **Part 1's design**, section 8: one line that part 2 is designed in `2026-12-19-slides-segments-design.md`. **The design**: the measured number of Task 6.

- [ ] **Step 1: Run** `uv run pytest -q tests/test_playbook.py tests/test_method_doc.py` and read what they hold of the slides. Write the failing expectations a changed sentence needs.
- [ ] **Step 2: Write** the documents and the tools' words.
- [ ] **Step 3: Run** the full check. Expected: PASS.
- [ ] **Step 4: Commit.** Message: `Tell an agent how to write the map of segments in the playbook's step and its reference, and state the quarter by segment in the method and the backlog.`

---

### Task 8: Acceptance

**Files:**
- Modify: `docs/superpowers/specs/2026-12-19-slides-segments-design.md` (a readout under section 12)

The design's section 12, on a copy of the live store, served from the worktree with `fairband serve --no-schedule` on a spare port. Every wait has a limit. Outputs show real companies and stay outside the repository.

- [ ] **Step 1: The full check passes.**
- [ ] **Step 2: Four decks.** An agent on Opus 5.5 at xhigh, connected to the scratch server's MCP, writes by the playbook's step alone: for Adobe and for Hims & Hers the deck on file with `segments` added; for Intuit and for Nike a deck of the newest report with `segments`. Record each refusal's findings and what the agent changed. For SK hynix a map is sent and must be refused with the first finding.
- [ ] **Step 3: Compare.** For each of the four, run the throwaway reader kept outside the repository (`spike.py`, beside part 1's kept files) for the deck's newest quarter and compare each line's revenue, three growths, change and word with the stored table. Every figure agrees; a difference is explained in the readout or corrected.
- [ ] **Step 4: Run part 1's `accept.mjs`** on the four decks at 1366 and 1920 px wide in both themes: every line `PASS`, fourteen pages in each PDF. Look at each deck's sixth slide.
- [ ] **Step 5: Write the readout** under the design's section 12: each deck's company and report, the findings of each refusal, the corrections, the comparison's result. No figure of a report in it. Commit. Message: `Accept the quarter by segment on four decks and record the readout.`
- [ ] **Step 6: The founder's look.** Give the scratch server's address and the four decks. Ask the founder's word for the merge, the restart of `fairband.service`, which applies migration 017, and the push. Do none of the three without it.
