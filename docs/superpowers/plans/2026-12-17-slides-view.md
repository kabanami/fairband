# The Slides View of a Report (Part 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A report gains a second form, thirteen slides in the Research tab, whose text an agent writes into fixed fields and whose every number the server checks against the report.

**Architecture:** The agent sends one JSON document of fields to `POST /api/reports/{id}/slides` (the tool `slides_submit`). The server checks its form and its numbers, stores it in `report_slides`, and at `GET /api/reports/{id}/slides` answers it with the charts' series and the figures it computes. A new script draws the slides from that one read; it computes no figure.

**Tech Stack:** Python 3.13, FastAPI, pydantic, sqlite; plain JavaScript on the vendored React 18 and the design system's bundle; node and the cached Playwright Chromium for page tests.

**Spec:** `docs/superpowers/specs/2026-12-17-slides-view-design.md` (the design). Section numbers below are the design's. Its mockup's sources are in `docs/superpowers/specs/2026-12-17-slides-view-mockup/`; `mock.js` and `mock.css` are the model of the look, and the design's section 18 lists where the build differs. This plan is part 1 of the design's section 8: thirteen slides. Part 2, the quarter by segment, has a design of its own later.

## Global Constraints

- Work in a git worktree (`superpowers:using-git-worktrees`). The live server reads page files from the main checkout, so no unfinished file is saved under the main checkout's `src/fairband/web/static`.
- `uv run` for every command. Before every commit: `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q -n auto`. Run one test or one file without `-n auto`. Do not pipe a check through `tail` in an `&&` chain.
- A commit message is one plain sentence in the imperative and ends with `Co-Authored-By: Claude <model> <noreply@anthropic.com>`, the model that wrote the change.
- No merge to main, no push and no restart of `fairband.service` without the founder's word. The repository is public.
- A server started for a check runs with `fairband serve --no-schedule`, on a scratch store or a copy of the live one, on a spare port.
- Never commit vendor data or a report on file: every test deck and fixture is synthetic. Never print, log or store a key.
- The exact names: the version `fairband-slides/1`; the table `report_slides`; the routes `POST` and `GET /api/reports/{id}/slides`; the tools `slides_submit` and `slides`; the frame 1200 × 675 CSS px; the slide keys and field names of the design's section 10.
- Part 1 adds no vendor call. The read uses stored records alone.
- The page stays plain JavaScript on the vendored React and the bundle. A change of `design-system/components/bundle.js`, `bundle.css` or `index.d.ts` is marked `fairband:` as the earlier patches are.
- The view writes nothing and computes no figure: the read gives every figure the page draws. The page formats only a figure's all-zero decimals away ("9.0%" as "9%"; "$12.50" stays).
- Brand book: neutral by default; `--move-up` for a rise or a point for and `--move-down` for a fall or a point against, always with a sign or a word; sentence case; numbers in mono; borders, not shadows; no icons; no motion on this view.
- Page text is written for equity investors: simple, and it assumes finance knowledge.
- Dispatched subagents, reviewers included, run on Opus 5.5 at xhigh (the founder, 2026-11-10).

## Review Focus

1. **A report on a refused snapshot** (no value, no levels, no multiple, no bridge, no grid): every slide draws, each missing part is left out and its neighbours take its room. Test in Task 4 (`test_a_refused_snapshot_gives_no_value_parts`) and Tasks 9 and 10 (`test_a_part_with_nothing_to_show_is_left_out`).
2. **A range with its unit on the second figure alone, and signs**: "$2,310 to $2,340 million", "−0.7%" with the minus sign or a hyphen, "+12.1%". Test in Task 3 (`test_a_range_takes_the_second_figure_s_unit`, the `same_figure` table).
3. **A company in another currency or reporting half-years**: "EUR 1,200 million" in a field, a `$` on it refused, half-years where the slide says quarters, the currency line on each slide's foot. Test in Task 3 (`test_an_amount_in_another_currency`), Task 4 (`test_half_years_are_named_as_stored`) and Task 8 (`test_the_foot_carries_the_currency_line`).
4. **A deck without `outlook` and `claims`**: eleven slides, the numbers close up, the list, "n / N", the arrow keys and print follow. Test in Task 8 (`test_left_out_slides_close_the_numbers`).
5. **Data newer than the report**: a fiscal year or a quarter that ended after the report's data date is on no chart; an old revision opened from the revision menu shows its own deck. Test in Task 4 (`test_a_period_after_the_data_date_is_not_served`) and Task 8 (`test_another_revision_reads_its_own_deck`).

## File Map

| File | Responsibility |
|---|---|
| Create `src/fairband/store/migrations/016_slides.sql` | The table `report_slides` |
| Create `src/fairband/store/slides.py` | The table's row, its insert and its reads |
| Create `src/fairband/reports/slides.py` | The fields document: its models and limits, its form check, the comparison of a figure with a cite, the number check |
| Create `src/fairband/web/slides_page.py` | The server's parts of a deck: the series, the computed figures, the figures as text for the check, the footnotes, the read's JSON |
| Create `src/fairband/web/slides_api.py` | The two routes and their ledger rows |
| Modify `src/fairband/web/app.py`, `src/fairband/web/company_api.py` | Register the routes; `hasSlides` on the Research tab's revisions |
| Modify `src/fairband/mcp/server.py` | The tools `slides` and `slides_submit` |
| Modify `playbook/fairband-research/SKILL.md`, `reference/tools.md`; create `reference/slides.md` | The step "The slides", the fields' reference with one example |
| Modify `src/fairband/web/static/design-system/components/bundle.js`, `bundle.css`, `index.d.ts` | `HistoryBars`: a figure on each bar, a second measure as a line |
| Create `src/fairband/web/static/company_research_slides.js` | The Slides view: the frame, the list, the thirteen slides |
| Modify `src/fairband/web/static/company_research.js`, `static/index.html` | The third view of the bar; the view's rules and its print rules; the script tag |
| Create `tests/support/slides.py` | The tests' synthetic decks |
| Create `tests/store/test_slides.py`, `tests/reports/test_slides.py`, `tests/web/test_slides_page.py`, `tests/web/test_slides_api.py`, `tests/web/test_company_research_slides.py`, `tests/web/slides.mjs` | The tests of each part |
| Modify `docs/method.md`, `CLAUDE.md`, `docs/agents.md`, `README.md`, `docs/backlog.md` | The documents of the design's section 17 |

---

### Task 1: The table and its store

**Files:**
- Create: `src/fairband/store/migrations/016_slides.sql`, `src/fairband/store/slides.py`
- Test: `tests/store/test_slides.py`; modify the tests of `tests/store/test_db.py` that list the applied migrations

**Interfaces:**
- Consumes: `store.reports.insert_report`, `store.ledger.Writer`, `store.db` (`transaction`, `inserted_id`, `dump_stamp` and its reader, as `store/reports.py` uses them).
- Produces:
  - `SlidesRow` (frozen dataclass): `id: int`, `report_id: int`, `version: str`, `fields: dict[str, Any]`, `cites: tuple[dict[str, Any], ...]`, `principal: Principal`, `actor: str | None`, `client: str | None`, `created_at: datetime`.
  - `insert_slides(conn, report_id: int, version: str, fields: Mapping[str, Any], cites: Sequence[Mapping[str, Any]], writer: Writer, at: datetime) -> int`
  - `latest_slides(conn, report_id: int) -> SlidesRow | None` (the row with the highest id for the report).
  - `reports_with_slides(conn, report_ids: Iterable[int]) -> set[int]`

- [ ] **Step 1: Write the failing tests** in `tests/store/test_slides.py`. A fixture `report_id` stores one report with `insert_report`, as `tests/store/test_reports.py` does.

```python
WRITER = Writer("agent", "claude-opus-5-5", "claude-code/2.1")
V = "fairband-slides/1"


def test_the_newest_row_is_the_deck(conn: sqlite3.Connection, report_id: int) -> None:
    first = insert_slides(conn, report_id, V, {"call": {"title": "One"}}, [], WRITER, NOW)
    cite = {"cite": "9%", "ref": "derived:1", "source": "A ratio."}
    later = NOW + timedelta(minutes=1)
    second = insert_slides(conn, report_id, V, {"call": {"title": "Two"}}, [cite], WRITER, later)
    row = latest_slides(conn, report_id)
    assert row is not None and row.id == second > first
    assert (row.version, row.fields, row.cites) == (V, {"call": {"title": "Two"}}, (cite,))
    assert (row.principal, row.actor, row.client) == ("agent", "claude-opus-5-5", "claude-code/2.1")
    assert row.created_at == later
    assert conn.execute("SELECT COUNT(*) FROM report_slides").fetchone()[0] == 2


def test_a_report_with_no_deck_has_none(conn: sqlite3.Connection, report_id: int) -> None:
    assert latest_slides(conn, report_id) is None
    assert reports_with_slides(conn, [report_id]) == set()


def test_the_reports_that_have_a_deck_are_named(conn: sqlite3.Connection, report_id: int) -> None:
    insert_slides(conn, report_id, V, {}, [], WRITER, NOW)
    assert reports_with_slides(conn, [report_id, report_id + 99]) == {report_id}
    assert reports_with_slides(conn, []) == set()
```

- [ ] **Step 2: Run them.** `uv run pytest -q tests/store/test_slides.py`. Expected: an import error for `fairband.store.slides`.

- [ ] **Step 3: Write the migration.** `016_slides.sql`, with a head comment in the style of `015_transactions.sql` that names the design (spec 2026-12-17 slides view, 11):

```sql
CREATE TABLE report_slides (
    id INTEGER PRIMARY KEY,
    report_id INTEGER NOT NULL REFERENCES reports (id),
    version TEXT NOT NULL,
    fields TEXT NOT NULL,      -- the fields document, JSON
    cites TEXT NOT NULL,       -- JSON: [{cite, ref, period?, source}]
    principal TEXT NOT NULL,
    actor TEXT,
    client TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX report_slides_report ON report_slides (report_id, id);
```

- [ ] **Step 4: Write `store/slides.py`** with the interfaces above, JSON written with `allow_nan=False` as `insert_report` writes its sections.

- [ ] **Step 5: Change the migration tests.** In `tests/store/test_db.py`, each test that lists the applied versions or the packaged files gains 16 and `016_slides.sql`. Add one test that a store of schema 015 with one report takes 016 and keeps the report.

- [ ] **Step 6: Run** `uv run pytest -q tests/store`. Expected: all pass.

- [ ] **Step 7: Commit.** Message: `Add the table report_slides, schema 016, and its store: a report's slide fields, a row a submit, the newest row the deck.`

---

### Task 2: The fields document and its form

**Files:**
- Create: `src/fairband/reports/slides.py`, `tests/support/slides.py`
- Test: `tests/reports/test_slides.py`

**Interfaces:**
- Consumes: `reports.check.Finding`.
- Produces, in `reports/slides.py`:
  - `VERSION = "fairband-slides/1"`
  - `SLIDES: tuple[str, ...] = ("call", "business", "moat", "financials", "quarter", "outlook", "claims", "bull", "bear", "thesis", "valuation", "price", "risks")`, the deck's order.
  - `NAMES: dict[str, str]`: `The call`, `The business`, `Moat and phase`, `Financial record`, `The last quarter`, `Outlook and reaction`, `Management's claims`, `The bull case`, `The bear case`, `The thesis`, `Valuation`, `Price against value`, `Risks and kill criteria`.
  - `OPTIONAL = frozenset({"outlook", "claims"})`
  - `MOAT_SOURCES = ("brand", "switching_costs", "network_effect", "cost_advantages", "efficient_scale")`
  - `WRONG_FORM = "wrong form"`, a `Finding.what`.
  - `class Refused(ValueError)`: a refusal in one sentence, the route's 400.
  - `class Deck(BaseModel)`: one attribute a slide key, each a model of that slide's fields, `outlook` and `claims` `None` when left out. Every model forbids an unknown key.
  - `read_fields(fields: Mapping[str, object]) -> tuple[Deck | None, list[Finding]]`
- Produces, in `tests/support/slides.py`:
  - `deck(**slides: Any) -> dict[str, Any]`: the smallest valid fields document, with `version`, every required slide at its lowest counts and no `outlook` or `claims`; its only numbers are `$150.00` (in `call.thesis`) and the figure fields that `FIGURES` names. A keyword replaces a slide; `None` removes it.
  - `FIGURES: dict[str, str]`: the figure fields the smallest deck must fill (`business.total`, each `revenue` and `growth`, `quarter.rows[*].now` and `before`, `outlook.move` when given, `thesis.model[*].figure`, `valuation.inputs[*].figure`), each set to `$150.00`.
  - `outlook_with(range_text: str) -> dict[str, Any]`: the smallest `outlook`, its first row's `range` the text given.
  - `worst() -> dict[str, Any]`: every optional slide and field present, every count at its most, every text at its limit in words of five letters, every figure `$150.00`; its five claims are two Accepted, two Held open and one Rejected; its outlook's rows use each of the four steps; its three business groups hold 3, 2 and 2 lines.

- [ ] **Step 1: Write the failing tests.** The limits are the design's section 10, verbatim.

```python
def test_the_smallest_deck_is_read() -> None:
    read, findings = read_fields(deck())
    assert findings == [] and read is not None
    assert read.outlook is None and read.claims is None
    assert read.call.title == deck()["call"]["title"]


def test_the_worst_case_deck_is_read() -> None:
    read, findings = read_fields(worst())
    assert findings == [] and read is not None
    assert len(read.bear.points) == 5 and len(read.claims.rows) == 5


@pytest.mark.parametrize(
    ("change", "sentence"),
    [
        ({"version": "fairband-slides/2"}, "the fields are not of the version fairband-slides/1"),
        ({"segments": {}}, "the key segments is reserved for the quarter by segment"),
        ({"appendix": {}}, "unknown key appendix"),
    ],
)
def test_a_document_of_another_form_is_refused(change: dict[str, Any], sentence: str) -> None:
    with pytest.raises(Refused, match=re.escape(sentence)):
        read_fields(deck() | change)


def test_an_unknown_key_inside_a_slide_is_refused() -> None:
    fields = deck()
    fields["bull"]["points"][0]["proofs"] = []
    with pytest.raises(Refused, match=re.escape("unknown key bull.points[0].proofs")):
        read_fields(fields)


def test_every_failure_of_form_is_a_finding() -> None:
    fields = deck()
    fields["call"]["title"] = "w" * 126  # the limit is 125
    fields["call"]["reasons_for"] = ["One.", "Two."]  # three exactly
    fields["bull"]["points"] = [fields["bull"]["points"][0]] * 5  # 2 to 4
    del fields["risks"]
    fields["moat"]["sources"]["brand"]["strength"] = 4
    read, findings = read_fields(fields)
    assert read is None
    assert {(f.where, f.what) for f in findings} == {
        ("call.title", WRONG_FORM),
        ("call.reasons_for", WRONG_FORM),
        ("bull.points", WRONG_FORM),
        ("risks", WRONG_FORM),
        ("moat.sources.brand.strength", WRONG_FORM),
    }
    by_where = {f.where: f.detail for f in findings}
    assert by_where["call.title"] == "at most 125 characters: 126 written"
    assert by_where["bull.points"] == "2 to 4: 5 written"
    assert by_where["risks"] == "the slide is required"


@pytest.mark.parametrize(
    ("path", "value", "where"),
    [
        (("quarter", "rows", 0, "estimate"), "$150.00", "quarter.rows[0]"),  # no surprise
        (("price", "needs"), "9.0%", "price"),  # no assumes
        (("thesis", "waits"), [{"date": "soon", "what": "The results."}], "thesis.waits[0].date"),
        (("business", "total"), "about $150", "business.total"),  # not one figure
        (("valuation", "inputs", 0, "figure"), "$1 to $2", "valuation.inputs[0].figure"),
        (("business", "total"), "EUR 150", "business"),  # the lines are in dollars
    ],
)
def test_the_rules_across_fields(path: tuple[Any, ...], value: Any, where: str) -> None:
    fields = deck()
    node: Any = fields
    for step in path[:-1]:
        node = node[step]
    node[path[-1]] = value
    _, findings = read_fields(fields)
    assert [f.where for f in findings] == [where]


def test_the_counts_across_groups() -> None:
    fields = worst()
    fields["business"]["groups"][0]["items"].append(fields["business"]["groups"][0]["items"][0])
    _, findings = read_fields(fields)
    assert [(f.where, f.detail) for f in findings] == [("business.groups", "7 lines at most: 8")]


def test_a_date_is_a_day_or_a_month() -> None:
    fields = deck()
    fields["thesis"]["waits"] = [
        {"date": "2027-02-25", "what": "The results."},
        {"date": "2027-05", "what": "The tax season's count."},
    ]
    assert read_fields(fields)[1] == []
```

- [ ] **Step 2: Run them.** `uv run pytest -q tests/reports/test_slides.py`. Expected: an import error.

- [ ] **Step 3: Write the models** in `reports/slides.py`: one pydantic model a slide and one a repeated part, field names and limits from the design's section 10. A text is stripped and not empty. A "figure" is one number as `reports.check._parsed` reads it, after a leading currency code (`[A-Z]{3}` and a space) is taken off and `points` is read as `percentage points`; a "range" is two figures joined by ` to `. `moat.sources` is a model with the five keys of `MOAT_SOURCES`. The rules across fields: `estimate` with `surprise`; `needs` with `assumes`; at most 7 lines in all on The business slide and 6 rows in all on the outlook; on The business slide `total`, each group's `revenue` and each line's `revenue` carry one currency mark (`$`, one code, or none), a finding at `business` with the detail `the revenues are amounts of one currency`; `waits.date` is `YYYY-MM-DD` or `YYYY-MM`; `risks.criteria` ids are integers (their check against the report is Task 3's). The form check also holds the three title openings: the bull, the bear and the thesis titles open with `The bull case: `, `The bear case: ` and `The thesis: ` before their statement, the 125 counting the opening (a ruling of the build, the design's section 9).

- [ ] **Step 4: Write `read_fields`.** It raises `Refused` for a document that is not a mapping, for another `version`, for the key `segments` and for the first unknown key at any depth (`unknown key <path>`). Every other failure is one `Finding(where, WRONG_FORM, detail)`, `where` the path in the form `bull.points[2].text` (the slide's key alone for a missing slide or a rule across its fields). The details the tests pin are exact; another is pydantic's message.

- [ ] **Step 5: Run** `uv run pytest -q tests/reports/test_slides.py`. Expected: all pass. Then `uv run mypy src`.

- [ ] **Step 6: Commit.** Message: `Add the slide fields document of version fairband-slides/1, its limits and its form check, each failure a finding at the field's path.`

---

### Task 3: The number check

**Files:**
- Modify: `src/fairband/reports/slides.py`
- Test: `tests/reports/test_slides.py`

**Interfaces:**
- Consumes: `Deck`, `Refused` (Task 2); `reports.check`: `quantities`, `_parsed`, `_within`, `check_sections`, `Finding`, `HEADINGS`; `reports.refs`: `Resolver`, `same_snapshot`; `store.reports.ReportRow`.
- Produces:
  - `NOT_THE_REPORTS = "a number the report does not hold"`
  - `same_figure(written: str, cite: str) -> bool`
  - `texts(deck: Deck) -> Iterator[tuple[str, str, bool]]`: each text of the deck with its path, `True` for a figure or range field (taken whole), `False` for words (read by `quantities`). It leaves out `strength`, `position`, `step`, `date` and `risks.criteria[*].id`.
  - `check_deck(conn, report: ReportRow, reused: ReportRow | None, deck: Deck, cites: Sequence[Mapping[str, object]], server: Sequence[str], criteria: Collection[int], latest_id: int, policy: Policy, tax: TaxTable | None) -> tuple[list[Finding], list[dict[str, Any]]]`: the findings, and the cites each with its `source`. `server` is the server's figures as text (Task 4); `criteria` the ids of the report's kill criteria.
  - `published(sections: Sequence[Mapping[str, object]]) -> list[Mapping[str, object]]`: every cite part of a report's sections, in order.
  - `figures_of(text: str, whole: bool) -> list[str]`: the figures of one text: a figure field's one, a range's two (the first takes the second's scale word and suffix when it has none), or the `quantities` of words, each with a `+` written directly before it as its sign.

The comparison, the design's section 11 rule 1. Both texts are read with `_parsed` after the currency code is taken off and `points` is read as `percentage points`; a `+` stays, the figure's sign, as a minus does.

1. **The unit.** The two suffixes are equal; or the written one has none and the cite's is `x` or `years` ("15.3 times" against `15.26x`). A `$` never matches a figure without one.
2. **No finer than the cite.** `written.scale / 10**written.decimals >= cite.scale / 10**cite.decimals`.
3. **The number.** `_within(written.number / written.scale, cite.number / written.scale, written.decimals)`.
4. **The sign.** A written figure with a sign has the cite's sign (`+` is positive); one with no sign is compared on absolute values.

- [ ] **Step 1: Write the failing tests.**

```python
@pytest.mark.parametrize(
    ("written", "cite", "same"),
    [
        ("9%", "9.0%", True),
        ("$120", "$120.40", True),
        ("$123", "$120.40", False),
        ("$18.4 billion", "$18,448 million", True),
        ("$18,448 million", "$18.4 billion", False),  # finer than the report
        ("12.3x", "12.34x", True),
        ("15.3", "15.26x", True),  # "15.3 times"
        ("10", "10 years", True),
        ("9%", "9.0x", False),
        ("0.7%", "−0.7%", True),  # the words carry the direction
        ("−0.7%", "-0.7%", True),
        ("+0.7%", "−0.7%", False),
        ("+12.1%", "12.1%", True),
        ("6.2 points", "6.2 percentage points", True),
        ("EUR 1,200 million", "1,200,000,000", True),
        ("$1,200 million", "1,200,000,000", False),
        ("about 9%", "9.0%", False),  # not one number
    ],
)
def test_a_figure_against_a_cite(written: str, cite: str, same: bool) -> None:
    assert same_figure(written, cite) is same
```

The tests of `check_deck` run on the `conn`, `snapshots` and `policy` fixtures of `tests/reports/conftest.py`. A helper `_report(conn, sid, *parts)` stores a full report of AAPL with `insert_report`, its first section's parts `parts`; `_run(conn, report, fields, **kw)` reads the fields and calls `check_deck` with `server=()`, `cites=()`, `criteria=()` and `latest_id=sid` unless given.

```python
def test_the_report_s_figures_pass_and_another_fails(conn, snapshots) -> None:
    sid = snapshots["AAPL"]
    report = _report(conn, sid, {"cite": "$150.00", "ref": f"snapshot:{sid}/price"})
    assert _run(conn, report, deck())[0] == []
    fields = deck()
    fields["call"]["thesis"] = "The value is $131 a share against a price of $150."
    findings, _ = _run(conn, report, fields)
    assert [(f.where, f.what) for f in findings] == [("call.thesis: $131", NOT_THE_REPORTS)]


def test_a_report_s_figure_passes_whatever_the_store_holds_now(conn, snapshots) -> None:
    gone = {"cite": "$4,210 million", "ref": "estimate:AAPL/2099-Q1/revenue"}  # resolves nowhere
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"}, gone)
    fields = deck()
    fields["call"]["thesis"] = "Analysts expected $4.2 billion; the price is $150."
    assert _run(conn, report, fields)[0] == []


def test_a_review_s_deck_may_use_the_full_report_s_figures(conn, snapshots) -> None:
    sid = snapshots["AAPL"]
    full = _report(conn, sid, {"cite": "18.5%", "ref": "x:1"}, {"cite": "$150.00", "ref": "x:2"})
    review = _report(conn, sid, {"cite": "$150.00", "ref": "x:2"}, mode="valuation review")
    fields = deck()
    fields["call"]["thesis"] = "Growth of 18.5% at a price of $150."
    assert _run(conn, review, fields)[0] != []
    assert _run(conn, review, fields, reused=full)[0] == []


def test_a_range_takes_the_second_figure_s_unit(conn, snapshots) -> None:
    low = {"cite": "$2,310 million", "ref": "x:1"}
    high = {"cite": "$2,340 million", "ref": "x:2"}
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:3"}, low, high)
    fields = deck(outlook=outlook_with("$2,310 to $2,340 million"))
    assert _run(conn, report, fields)[0] == []


def test_an_amount_in_another_currency(conn, snapshots) -> None:
    report = _report(
        conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"},
        "Revenue of EUR ", {"cite": "1,200,000,000", "ref": "x:2"},
    )
    fields = deck()
    fields["valuation"]["inputs"][0]["figure"] = "EUR 1,200 million"
    assert _run(conn, report, fields)[0] == []
    fields["valuation"]["inputs"][0]["figure"] = "$1,200 million"
    assert [f.where for f in _run(conn, report, fields)[0]] == [
        "valuation.inputs[0].figure: $1,200 million",
    ]


def test_the_server_s_figures_pass(conn, snapshots) -> None:
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"})
    fields = deck()
    fields["valuation"]["title"] = "The value is 15.3 times the earnings of the next twelve months."
    assert _run(conn, report, fields)[0] != []
    assert _run(conn, report, fields, server=["15.26x"])[0] == []


def test_a_cite_of_the_document_is_checked_as_a_report_s(conn, snapshots) -> None:
    sid = snapshots["AAPL"]
    report = _report(conn, sid, {"cite": "$150.00", "ref": f"snapshot:{sid}/price"})
    fields = deck()
    fields["call"]["thesis"] = "The value is $128 a share against a price of $150."
    good = {"cite": "$127.68", "ref": f"snapshot:{sid}/value"}
    findings, stored = _run(conn, report, fields, cites=[good])
    assert findings == [] and stored[0]["source"]
    bad = {"cite": "$128.68", "ref": f"snapshot:{sid}/value"}
    findings, _ = _run(conn, report, fields, cites=[bad])
    assert findings[0].where == "cites[0]: $128.68"


def test_an_older_report_s_deck_holds_no_cites(conn, snapshots) -> None:
    sid = snapshots["AAPL"]
    report = _report(conn, sid, {"cite": "$150.00", "ref": f"snapshot:{sid}/price"})
    cite = {"cite": "$127.68", "ref": f"snapshot:{sid}/value"}
    with pytest.raises(Refused, match="a deck of this report holds no cites"):
        _run(conn, report, deck(), cites=[cite], latest_id=sid + 1)  # a later snapshot


def test_a_kill_criterion_of_another_report_is_a_finding(conn, snapshots) -> None:
    report = _report(conn, snapshots["AAPL"], {"cite": "$150.00", "ref": "x:1"})
    fields = deck()
    fields["risks"]["criteria"] = [{"id": 999, "event": "Growth falls below the line."}]
    assert [f.where for f in _run(conn, report, fields)[0]] == ["risks.criteria[0].id"]
```

- [ ] **Step 2: Run them.** `uv run pytest -q tests/reports/test_slides.py`. Expected: the new tests fail on the missing names.

- [ ] **Step 3: Write `same_figure` and `texts`.**

- [ ] **Step 4: Write `check_deck`.** In order:
  1. With `cites` and `not same_snapshot(conn, report.snapshot_id, latest_id)`: raise `Refused(f"the report rests on snapshot {report.snapshot_id} and the company's latest is snapshot {latest_id}: a deck of this report holds no cites")`.
  2. Check the cites with the report's check unchanged: `check_sections(conn, report.symbol, latest_id, [{"heading": HEADINGS[10], "parts": list(cites)}], policy, tax)`, each finding's `where` rewritten from `section 1, part <j>: <cite>` to `cites[<j-1>]: <cite>`. Give each cite its `source`, `Resolver(conn, report.symbol, policy, tax).describe(ref)`.
  3. The candidates: every cite part of `report.sections`, of `reused.sections` when given, the document's cites, and `server`.
  4. For each of `texts(deck)` and each of its `figures_of`: a quantity that is `same_figure` as no candidate is `Finding(f"{path}: {quantity}", NOT_THE_REPORTS, "write a figure the report cites, at its rounding or a coarser one, or name its reference in cites")`.
  5. Each `risks.criteria[i].id` that is not in `criteria` is `Finding(f"risks.criteria[{i}].id", WRONG_FORM, f"{id} is no kill criterion of this report")`.

- [ ] **Step 5: Run** `uv run pytest -q tests/reports/test_slides.py`. Expected: all pass. Then `uv run mypy src`.

- [ ] **Step 6: Commit.** Message: `Check each number of a slide field against the figures the report published, at their rounding or a coarser one, the document's own cites and the figures the server writes.`

---

### Task 4: The server's parts of a deck

**Files:**
- Create: `src/fairband/web/slides_page.py`
- Test: `tests/web/test_slides_page.py`

**Interfaces:**
- Consumes: `store.slides.SlidesRow`; `reports/slides.py` (`Deck`, `SLIDES`, `NAMES`, `same_figure`, `texts`, `figures_of`, `published`); `web.research_page` (`report_call`, `of_report`); `reports.tables.financial_tables`; the stored quarters (`stored_quarters`, as `reports_api.quarters` reads them); `reports.charts` (the reads of `_band`, `_multiples` and `_sensitivities`, as numbers); `reports.render` (`appendix_a`, `references`); `web.sensitivity_api._read`; `reports.check.shown`.
- Produces:
  - `server_parts(conn, report: ReportRow, policy: Policy, tax: TaxTable) -> dict[str, Any]`, keyed by slide key, the shape below.
  - `text_figures(parts: Mapping[str, Any]) -> list[str]`: the server's figures that stand as text, each as `check.shown` writes it, for the check's rule 3.
  - `shares(business: Mapping[str, Any]) -> dict[str, Any]`: `{"groups": [{"share": float, "items": [float, ...]}]}`, each revenue over `total`; `None` in the place of an amount it cannot read.
  - `deck_json(conn, report: ReportRow, row: SlidesRow, policy: Policy, tax: TaxTable) -> dict[str, Any]`, the read's answer.

The shape of `server_parts` (camelCase, as the API's other answers; a part with nothing on file is `None`):

```
call:       report_call(...)'s keys, and
            peForward {atPrice, atValue}, peReported {atPrice, atValue}, gap (1 − price ÷ value)
moat:       {moat, phase}                       the report's moat class and phase number
financials: {currency, years [{period, revenue, operatingMargin, freeCashFlow, roic, hurdle}],
             stats {period, fcfToNetIncome, stockPayToRevenue, netDebtToEbitda,
                    interestCoverage, altmanZ, piotroskiF}}
quarter:    {currency, quarters [{period, label, revenue, operatingMargin, eps}]}
valuation:  {bridge (Appendix A's, None with no review), grid (the sensitivity read's JSON, None),
             peForward {atValue, atFairLow, atFairHigh, atPrice}}
price:      {band [{period, price, fairLow, fairHigh}], pe {points [{period, value}], average},
             table [{name, atPrice, atValue}]}   three rows: a share, forward P/E, trailing P/E
risks:      {criteria [...]}                    as the kill-criteria read answers each
```

The rules, each from the design's sections 9 and 12:
- The report's snapshot, review and secondary are the report's own rows (`report.snapshot_id`, `review_id`, `secondary_id`), not the company's latest.
- `peForward.atPrice` is the snapshot result's `intermediates["multiples"]["pe_forward"]` and `peReported.atPrice` its `pe_reported`; at a level it is that figure × the level ÷ the snapshot's price. With no such multiple, no value or no price the figure is `None`.
- `years`: the fiscal years as reported of the financial tables (no trailing column, no estimate), at most the last five, each ended on or before the snapshot's data date. `stats` reads the newest of those years.
- `quarters`: the stored periods, at most the newest eight ended on or before the data date, `period` and `label` in the stored period's own words (a half-year where the company reports half-years), `operatingMargin` the operating income over the revenue.
- `band`: each calendar quarter's last close of the five years to the snapshot's price date, with the fair band in force at the quarter's end, as `charts._band` reads it.
- `pe`: the stored trailing P/E series up to the price date, the last reading of each month, and the stored ten-year average. `None` where no series is stored (B-266).
- `grid`: the first sensitivity reading the report's sections cite.
- The moat class is the review result's (`rates.moat_of`), else the snapshot result's; the phase is the result's.
- No vendor call.

`deck_json` answers:

```
{report: {...the revisions list's entry...}, slidesAt, slidesBy {principal, actor}, version,
 slides: [{key, n, name, fields, server, shares?}],      in SLIDES order, a left-out key skipped
 notes: {"<path>": {"<quantity>": "<footnote>"}}}
```

`notes` makes the check's match again: for each quantity of `texts`, the first candidate it is `same_figure` as; a published cite gives `[n] source` from `references(conn, report, policy, tax)`, a document's cite its stored `source`, a server figure nothing.

- [ ] **Step 1: Write the failing tests** on the database of `tests/web/conftest.py` (AAPL, the Mature Growth golden with a price of $150 and a value of $127.68; AAL, refused; HGCO), with the helpers of `tests/support/reports.py`. The file's fixtures, each written in it: `conn` (the test database's connection, opened as `tests/web/test_reports_api.py` opens it); `aapl_report` and `aal_report` (the `ReportRow` of a report published on AAPL and on AAL's refused snapshot, as that file's `_refused_body` does); `aapl_deck_row` (the `SlidesRow` of `deck()` stored for `aapl_report`); `later_year` (stores for AAPL one fiscal year and one quarter that ended after the snapshot's data date, and names them); `half_year_report` (a report of a company whose stored periods are half-years, stored as the tests of the half-year window store theirs); `POLICY` and `TAX` as the app under test has them.

```python
def test_the_call_and_the_multiples(conn, aapl_report) -> None:
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    call = parts["call"]
    assert (call["price"], call["value"]) == (150.0, pytest.approx(127.68))
    at_price = call["peForward"]["atPrice"]
    assert call["peForward"]["atValue"] == pytest.approx(at_price * call["value"] / 150.0)
    assert parts["valuation"]["peForward"]["atPrice"] == at_price
    assert call["gap"] == pytest.approx(1 - 150.0 / call["value"])
    assert [row["name"] for row in parts["price"]["table"]] == [
        "A share", "Forward P/E", "Trailing P/E",
    ]


def test_the_text_figures_are_written_as_cites(conn, aapl_report) -> None:
    figures = text_figures(server_parts(conn, aapl_report, POLICY, TAX))
    assert {"$150.00", "$127.68"} <= set(figures)
    assert all(same_figure(f, f) for f in figures)


def test_a_refused_snapshot_gives_no_value_parts(conn, aal_report) -> None:
    parts = server_parts(conn, aal_report, POLICY, TAX)
    assert parts["call"]["value"] is None and parts["call"]["peForward"]["atValue"] is None
    assert parts["valuation"]["bridge"] is None and parts["valuation"]["grid"] is None
    assert parts["financials"]["years"]  # the statements are on file


def test_a_period_after_the_data_date_is_not_served(conn, aapl_report, later_year) -> None:
    # later_year stores one more fiscal year and one more quarter, ended after the data date
    parts = server_parts(conn, aapl_report, POLICY, TAX)
    assert later_year.year not in [y["period"] for y in parts["financials"]["years"]]
    assert later_year.quarter not in [q["period"] for q in parts["quarter"]["quarters"]]


def test_half_years_are_named_as_stored(conn, half_year_report) -> None:
    quarters = server_parts(conn, half_year_report, POLICY, TAX)["quarter"]["quarters"]
    assert all(q["period"].startswith("H") for q in quarters)


def test_the_shares_of_the_business() -> None:
    business = {
        "total": "$200 million",
        "groups": [
            {"revenue": "$120 million", "items": [{"revenue": "$70 million"}, {"revenue": "$0.05 billion"}]},
            {"revenue": "EUR 80", "items": [{"revenue": "n/a"}]},
        ],
    }
    found = shares(business)
    assert found["groups"][0] == {"share": pytest.approx(0.6), "items": [pytest.approx(0.35), pytest.approx(0.25)]}
    assert found["groups"][1]["items"] == [None]


def test_the_read_s_answer(conn, aapl_report, aapl_deck_row) -> None:
    answer = deck_json(conn, aapl_report, aapl_deck_row, POLICY, TAX)
    assert [s["key"] for s in answer["slides"]] == [k for k in SLIDES if k not in ("outlook", "claims")]
    assert [s["n"] for s in answer["slides"]] == list(range(1, 12))
    assert answer["slides"][0]["name"] == "The call"
    assert answer["slides"][0]["server"]["price"] == 150.0
    note = answer["notes"]["call.thesis"]["$150.00"]
    assert note.startswith("[1] ")
```

- [ ] **Step 2: Run them.** `uv run pytest -q tests/web/test_slides_page.py`. Expected: an import error.

- [ ] **Step 3: Write `server_parts`, `text_figures` and `shares`.** Where `reports/charts.py` reads a series into words (`_band`, `_multiples`), move the read into a function that answers numbers and have both callers use it, so the export's tables and the slides read one series.

- [ ] **Step 4: Write `deck_json`.**

- [ ] **Step 5: Run** `uv run pytest -q tests/web/test_slides_page.py tests/reports/test_charts.py tests/reports/test_render.py`. Expected: all pass.

- [ ] **Step 6: Commit.** Message: `Add the server's parts of a deck: the series up to the report's data date, the multiples at the price, the value and the band's ends, the shares, and each figure's footnote.`

---

### Task 5: The routes

**Files:**
- Create: `src/fairband/web/slides_api.py`
- Modify: `src/fairband/web/app.py` (beside `add_report_routes`), `src/fairband/web/company_api.py` (the read `page_research`), `docs/method.md`
- Test: `tests/web/test_slides_api.py`; `tests/web/test_company_page_api.py` (the research read)

**Interfaces:**
- Consumes: Tasks 1 to 4; `web.agents_api.WriterOf`; `store.ledger.record`; `web.reports_api.Cite`; `store.snapshots.latest_snapshot`; `store.reports.report_row`.
- Produces:
  - `add_slides_routes(app, conn_factory, policy: Policy, tax: TaxTable, clock) -> None`
  - `POST /api/reports/{report_id}/slides`, body `{"fields": {...}, "cites": [{cite, ref, period?}]}`, `cites` optional. 201 `{"id", "reportId", "createdAt"}`.
  - `GET /api/reports/{report_id}/slides`: `deck_json`'s answer.
  - Each entry of `reports` in the answer of `GET /api/companies/{symbol}/page/research` gains `hasSlides: bool`.

The answers of the POST, in order: 404 `no report <id>`; 400 with `Refused`'s sentence; 422 `{"findings": [{where, what, detail}]}` for the form's findings, or for the numbers' findings, with one ledger row `rejected: <n> finding(s)` of kind `slides` on the report's company and snapshot, and nothing stored. On success one row of `report_slides` and one ledger row of kind `slides`, `ref_table` `report_slides`, summary `slides of <mode> revision <revision>`. `reused` is the report row `report.reuses_full_report_of` names. `latest_id` is the company's latest snapshot's id. `criteria` is the ids of the kill criteria the report's cards draw (`research_page.of_report`). `server` is `text_figures(server_parts(...))`. The whole write is one immediate transaction, as `reports_api.submit`.

The GET: 404 `no report <id>` for an unknown report; 404 with the detail `{"reason": "no slides", "reportId": <id>}` for a report with no deck.

- [ ] **Step 1: Write the failing tests** with the fixtures and helpers `tests/web/test_reports_api.py` uses (`client`, `published`, `body`, `snapshot_id`, `AGENT`, `_ledger`).

```python
def _post(client: TestClient, report_id: int, fields: dict[str, Any], **more: Any) -> Any:
    posted = {"fields": fields, **more}
    return client.post(f"/api/reports/{report_id}/slides", json=posted, headers=AGENT)


def test_a_clean_deck_is_stored_and_read(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    r = _post(client, report_id, deck())
    assert r.status_code == 201 and r.json()["reportId"] == report_id
    read = client.get(f"/api/reports/{report_id}/slides").json()
    assert read["slides"][0]["fields"]["title"] == deck()["call"]["title"]
    assert read["slidesBy"] == {"principal": "agent", "actor": "claude-opus-5-5"}
    assert "slides of full report revision 1" in [e["summary"] for e in _ledger(client)]


def test_the_newest_submit_is_the_deck(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    _post(client, report_id, deck())
    second = deck()
    second["call"]["title"] = "The second title."
    assert _post(client, report_id, second).status_code == 201
    read = client.get(f"/api/reports/{report_id}/slides").json()
    assert read["slides"][0]["fields"]["title"] == "The second title."


def test_a_rejection_stores_nothing_but_the_ledger_row(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    fields = deck()
    fields["call"]["thesis"] = "The value is $131 a share against a price of $150."
    r = _post(client, report_id, fields)
    assert r.status_code == 422
    assert r.json()["findings"][0]["where"] == "call.thesis: $131"
    assert client.get(f"/api/reports/{report_id}/slides").status_code == 404
    assert "rejected: 1 finding" in [e["summary"] for e in _ledger(client)]


def test_the_refusals(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    assert _post(client, 999, deck()).status_code == 404
    r = _post(client, report_id, deck() | {"version": "fairband-slides/2"})
    assert (r.status_code, r.json()["detail"]) == (
        400, "the fields are not of the version fairband-slides/1",
    )
    wrong = deck()
    wrong["call"]["title"] = "w" * 126
    assert _post(client, report_id, wrong).json()["findings"][0]["where"] == "call.title"


def test_a_deck_may_write_a_figure_the_server_draws(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    _post(client, report_id, deck())
    read = client.get(f"/api/reports/{report_id}/slides").json()
    at_value = read["slides"][0]["server"]["peForward"]["atValue"]  # the report cites no such figure
    fields = deck()
    fields["valuation"]["title"] = f"The value is {at_value:.1f} times the next year's earnings."
    assert _post(client, report_id, fields).status_code == 201
    fields["valuation"]["title"] = f"The value is {at_value + 3:.1f} times the next year's earnings."
    assert _post(client, report_id, fields).status_code == 422


def test_a_write_needs_a_writer(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    r = client.post(f"/api/reports/{report_id}/slides", json={"fields": deck()})
    assert r.status_code == client.post("/api/companies/AAPL/kill-criteria", json={"text": "x"}).status_code


def test_a_report_with_no_deck_and_an_unknown_report(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    r = client.get(f"/api/reports/{report_id}/slides")
    assert (r.status_code, r.json()["detail"]) == (404, {"reason": "no slides", "reportId": report_id})
    assert client.get("/api/reports/999/slides").json()["detail"] == "no report 999"


def test_the_research_read_says_which_revisions_have_a_deck(client: TestClient) -> None:
    report_id = published(client, body(snapshot_id(client)))["id"]
    read = client.get("/api/companies/AAPL/page/research").json()
    assert [r["hasSlides"] for r in read["reports"]] == [False]
    _post(client, report_id, deck())
    read = client.get("/api/companies/AAPL/page/research").json()
    assert [r["hasSlides"] for r in read["reports"]] == [True]
```

- [ ] **Step 2: Run them.** `uv run pytest -q tests/web/test_slides_api.py`. Expected: 404s from the missing routes.

- [ ] **Step 3: Write `slides_api.py`, register it in `app.py`, add `hasSlides`** (one call of `reports_with_slides` for the revisions).

- [ ] **Step 4: Write `docs/method.md` 16.10, "The slides".** What a deck is; that it changes no value; the form check; the three kinds of number that pass, in the design's section 11's words; the limit on `cites`; the answers. The method version does not change. Run `uv run pytest -q tests/test_method_doc.py` and change what it pins about section 16's subsections.

- [ ] **Step 5: Run** `uv run pytest -q tests/web/test_slides_api.py tests/web/test_company_page_api.py tests/test_method_doc.py`, then the full check. Expected: all pass.

- [ ] **Step 6: Commit.** Message: `Take a report's slide fields at POST /api/reports/{id}/slides, checked and stored whole or rejected whole with every finding, and answer the deck at GET, with hasSlides on the Research tab's revisions.`

---

### Task 6: The tools and the playbook's step

**Files:**
- Modify: `src/fairband/mcp/server.py`, `playbook/fairband-research/SKILL.md`, `playbook/fairband-research/reference/tools.md`, `docs/agents.md`, `README.md`
- Create: `playbook/fairband-research/reference/slides.md`
- Test: `tests/mcp/test_server.py`, `tests/test_playbook.py`

**Interfaces:**
- Consumes: the two routes (Task 5); `reports.slides.read_fields`, `check_deck` (the example's test).
- Produces:
  - Tool `slides(report_id: int)`, annotations `_READ`, after `report` in `TOOL_NAMES`. One sentence: "Read the slides of a report: each slide's fields as written, with the figures and the series the page draws beside them; a report with no slides says so."
  - Tool `slides_submit(report_id: int, fields: dict[str, Any], cites: list[dict[str, Any]] | None = None)`, annotations `_WRITE`, after `report_submit`. One sentence: "Submit the slides of a published report, the fields of reference/slides.md with every number one the report cites, at its rounding or a coarser one: stored whole, it answers the deck's id; rejected whole, each finding to fix." It posts `{"fields": fields, "cites": cites or []}` through `write`, and answers a rejection as `report_submit` does (`_published`).
  - `len(TOOL_NAMES) == 64`.
  - The playbook has fourteen steps: 13 is "The slides", 14 is "Complete the work item".

- [ ] **Step 1: Change the tests.** In `tests/mcp/test_server.py`: the length 64, the two names in their places, and

```python
def test_the_slides_tools(server, api_calls) -> None:  # the fixtures the neighbouring tool tests use
    refused = call(server, "slides_submit", report_id=1, fields={"version": "fairband-slides/1"})
    assert "identify" in refused["refused"]  # a write before identify, as kill_criterion_add's
    call(server, "identify", model="claude-opus-5-5")
    call(server, "slides_submit", report_id=7, fields={"version": "fairband-slides/1"})
    assert api_calls[-1] == ("POST", "/api/reports/7/slides", {"fields": {"version": "fairband-slides/1"}, "cites": []})
    call(server, "slides", report_id=7)
    assert api_calls[-1][:2] == ("GET", "/api/reports/7/slides")
```

Write it with the helpers the file's tests of `kill_criterion_add` and `report` use. In `tests/test_playbook.py`: `STEPS` gains `13: ("slides_submit", "slides", "report")` and the old 13 becomes 14; the comment and every assertion that counts thirteen steps count fourteen; and

```python
def test_the_slides_reference_states_the_fields_and_its_example_passes() -> None:
    text = (REFERENCE / "slides.md").read_text()
    for key in SLIDES:
        assert f"`{key}`" in text
    assert "fairband-slides/1" in text
    blocks = [json.loads(b) for b in _fenced(text, "json")]
    cited = [c["cite"] for c in blocks[-2]["report_cites"]]  # the example report's cites
    read, findings = read_fields(blocks[-1]["fields"])  # the example deck
    assert findings == [] and read is not None
    for path, written, whole in texts(read):
        for q in figures_of(written, whole):
            assert any(same_figure(q, c) for c in cited), (path, q)
```

`_fenced(text, language)` gives the fenced blocks of a language in order; use the file's own helper where it has one. Compare figure by figure with `figures_of`, as `check_deck` does:

- [ ] **Step 2: Run them.** `uv run pytest -q tests/mcp/test_server.py tests/test_playbook.py`. Expected: the changed tests fail.

- [ ] **Step 3: Add the two tools** in `build_server`, each argument with its description: `report_id` "The id of the report, as report_submit and reports answer it."; `fields` "The fields document of reference/slides.md, version fairband-slides/1."; `cites` "Cites the report does not hold, each {cite, ref, period}; only while the report's snapshot is the company's latest."

- [ ] **Step 4: Write `reference/slides.md`.** Its parts: what the slides are, in three sentences; the table of fields and limits of the design's section 10; the three kinds of number that pass and the limit on `cites`, with the examples of section 11; the writing rules of section 10's last paragraph, among them "an estimate on the company's adjusted basis stands beside the adjusted result, not the reported one"; and one example on the playbook's invented company (the one `report-template.md`'s example uses): its last two `json` blocks are `{"report_cites": [{cite, ref}, ...]}`, the cites of the example's report that the deck rests on, and `{"fields": {...}, "cites": []}`, the whole example deck.

- [ ] **Step 5: Write step 13 in `SKILL.md`**, from the design's section 15: after `report_submit` answers the report's id, write the fields from the report just written and send them with `slides_submit`; correct on a refusal and send again; after a second failed correction leave the deck and say so in the last message; a valuation review starts from `slides` of the full report it reuses; asked in words for the slides of a report on file, read it with `report` and do this step alone. Renumber "Complete the work item" to 14 and every reference to it. Add the two tools to `tools.md` in the server's order.

- [ ] **Step 6: Change the counts.** `docs/agents.md` and `README.md` say 62 tools and count their groups: 64, with one more read and one more write. Every place that says thirteen steps says fourteen.

- [ ] **Step 7: Run** `uv run pytest -q tests/mcp tests/test_playbook.py`, then the full check. Expected: all pass.

- [ ] **Step 8: Commit.** Message: `Give an agent the tools slides_submit and slides, and the playbook a fourteenth step, The slides, with the fields' reference and an example that passes the check.`

---

### Task 7: `HistoryBars`: a figure on each bar and a line over the bars

**Files:**
- Modify: `src/fairband/web/static/design-system/components/bundle.js` (`HistoryBars`, lines 2539 to 2637), `bundle.css` (the chart family, 990 to 1117), `index.d.ts` (`BarPoint`, `HistoryBarsProps`, 834 to 862)
- Test: `tests/web/test_report_charts.py`, `tests/web/test_app.py` (`test_the_bundle_draws_what_the_report_charts_need`)

**Interfaces:**
- Produces, on `Fairband.HistoryBars`:
  - `values?: boolean`: a figure on each bar (`text.fb-c__barvalue`, the last bar that is no estimate also `fb-c__barvalue--last`); with it the chart draws no `Grid`, no value axis and no `fb-c__capvalue`.
  - `BarPoint.line?: number`: the second measure's value at the bar. Where a point has one, the chart draws the line: `path.fb-c__overhalo` under `path.fb-c__over`, a `circle.fb-c__overdot` a point, and above each point a `rect.fb-c__overbox` with `text.fb-c__overvalue`.
  - `name?: string` and `lineName?: string`: the two names of the legend (`ul.fb-c__legend` with `span.fb-c__key.fb-c__key--bar` and `span.fb-c__key.fb-c__key--over`), drawn where the line is.
  - `lineFormat?: (value: number) => string`, `compact` when absent.

The line's scale (the design's section 14): linear, no axis, its zero on the bars' baseline. `top` is twice the largest line value (at least a value above zero). `lo` is how far the lowest line value is below zero, 0 when none is. The baseline stands `below = min(0.4, lo / (lo + top))` of the plot's height above the plot's bottom, and the bars scale to the room above it. One pixel of the line is worth `max(top / above, lo / under)`, `above` and `under` the two rooms in pixels. A series with a bar below zero draws no line: the index.d.ts comment says so.

Constraints of the tests on this function (`tests/web/test_app.py`): `_function(bundle, "HistoryBars")` ends at the first line that is exactly two spaces and `}`, so a nested helper is indented deeper or stands outside; the function holds no `series[n - 1]`; the pinned strings of the cap value, the accessible name, the classes, the tooltip and the table twin stay as they are. Each change is marked `// fairband:` in `bundle.js` and `/* fairband: ... */` in `bundle.css`, with `(spec 2026-12-17 slides view, 14)`. `bundle.css` gains no `@media print`. The line is `var(--chart-2)`; the halo, the box and the dot's ring are `var(--surface-raised)`; the figures are `var(--ink)`, the earlier bars' figures `var(--ink-muted)`.

- [ ] **Step 1: Write the failing tests** in `tests/web/test_report_charts.py`, with the file's `_draw`, `classed` and `text`.

```python
LINED = [
    {"period": "2023", "value": 100.0, "line": 20.0},
    {"period": "2024", "value": 120.0, "line": 25.0},
    {"period": "2025", "value": 150.0, "line": 30.0},
    {"period": "2026E", "value": 170.0, "kind": "estimate"},
]


def test_a_figure_stands_on_each_bar() -> None:
    tree = _draw(series=LINED, values=True)
    values = classed(tree, "fb-c__barvalue")
    assert [text(v) for v in values] == ["100", "120", "150", "170"]
    assert ["fb-c__barvalue--last" in v["props"]["className"] for v in values] == [
        False, False, True, False,
    ]
    assert classed(tree, "fb-c__capvalue") == [] and classed(tree, "fb-c__grid") == []


def test_without_the_option_the_chart_is_as_before() -> None:
    tree = _draw(series=[{k: v for k, v in p.items() if k != "line"} for p in LINED])
    assert len(classed(tree, "fb-c__capvalue")) == 1 and classed(tree, "fb-c__barvalue") == []
    assert classed(tree, "fb-c__over") == [] and classed(tree, "fb-c__legend") == []


def test_the_second_measure_is_a_line_over_the_bars() -> None:
    tree = _draw(series=LINED, values=True, name="Revenue", lineName="Operating margin")
    assert len(classed(tree, "fb-c__over")) == 1 and len(classed(tree, "fb-c__overhalo")) == 1
    assert [text(v) for v in classed(tree, "fb-c__overvalue")] == ["20", "25", "30"]
    dots = classed(tree, "fb-c__overdot")
    assert [d["props"]["cy"] for d in dots] == sorted((d["props"]["cy"] for d in dots), reverse=True)
    [legend] = classed(tree, "fb-c__legend")
    assert text(legend) == "RevenueOperating margin"
    assert len(classed(legend, "fb-c__key--bar")) == len(classed(legend, "fb-c__key--over")) == 1


def test_a_point_below_zero_is_drawn_under_the_baseline() -> None:
    lined = [dict(LINED[0], line=-90.0), LINED[1], LINED[2]]
    tree = _draw(series=lined, values=True, height=200)
    [zero] = classed(tree, "fb-c__zero")
    base = zero["props"]["y1"]
    low, mid, high = (d["props"]["cy"] for d in classed(tree, "fb-c__overdot"))
    assert low > base > mid > high
    top, bottom = 12, 12 + 200  # the plot's top and bottom as HistoryBars lays them out (T, B)
    assert base >= top + 0.6 * (bottom - top) - 0.5  # at most two fifths under the baseline
    assert all(b["props"]["d"] for b in classed(tree, "fb-c__bar"))


def test_a_bar_below_zero_draws_no_line() -> None:
    lined = [dict(LINED[0], value=-10.0), LINED[1]]
    assert classed(_draw(series=lined, values=True), "fb-c__over") == []
```

In `tests/web/test_app.py`, `test_the_bundle_draws_what_the_report_charts_need` gains: the two `// fairband:` comments' opening words in `_function(bundle, "HistoryBars")`; the fields `values`, `name`, `lineName`, `lineFormat` in `HistoryBarsProps` and `line` in `BarPoint`, each with a `fairband:` doc comment; `var(--chart-2)` in a `fb-c__over` rule of `bundle.css`.

- [ ] **Step 2: Run them.** `uv run pytest -q tests/web/test_report_charts.py`. Expected: the five new tests fail.

- [ ] **Step 3: Patch `HistoryBars`, the rules and the types.** The table twin gains the line's column where there is one.

- [ ] **Step 4: Run** `uv run pytest -q tests/web/test_report_charts.py tests/web/test_app.py tests/web/test_company_financials_chart.py`. Expected: all pass, the earlier chart tests unchanged.

- [ ] **Step 5: Commit.** Message: `Give HistoryBars a figure on each bar and a second measure as a line over the bars, its zero on the bars' baseline, for the slides alone.`

---

### Task 8: The view's frame

**Files:**
- Create: `src/fairband/web/static/company_research_slides.js`, `tests/web/test_company_research_slides.py`, `tests/support/slides_answers.py`
- Modify: `src/fairband/web/static/company_research.js` (`bar` 131-156, `Research` 927-974), `src/fairband/web/static/index.html` (the script tag after `company_research_records.js`, line 2087; a block of rules after the Research tab's, which end at 1787; the one `@media print` block, 1970-2042; the one `@media (width < 980px)` block of the tab)
- Modify tests: `tests/web/test_company_research.py` (`test_the_view_is_report_first_and_a_press_shows_records`, the `SCRIPTS` tuple), `tests/web/test_company_research_cards.py` and `tests/web/test_company_research_records.py` (`SCRIPTS`), `tests/web/test_app.py` (`test_static_design_system_served_offline`, the exact list of scripts)

**Interfaces:**
- Consumes: the read of Task 5 (`deck_json`'s shape); `hasSlides` on `answer.reports`; `P.research` (`bar`, `Research`), `C.redraw`, `P.currencyLine`, `P.when`, `F.Button`, `F.PrincipalChip`.
- Produces, as `P.researchSlides` (an IIFE as `company_research_records.js`):
  - `deck(report, entry)`: the deck of a report from a cache by report id outside the component: `{none: true}` where `entry.hasSlides` is false (no request), `{loading: true}` while the read is out, `{error: words}`, or `{body}`. The first call for a report sends `GET /api/reports/<id>/slides` with the header `X-Fairband-Request: 1` and calls `C.redraw()` when it lands.
  - `actions(act)`: the bar's right side in this view: the buttons `Full window` and `Save as PDF`. It reads the slides' state from `act.slidesState` and changes it with `act.slides(next)`.
  - `draw(answer, detail, state, act)`: the view's body.
  - `slide(slide, deck, foot)`: one frame. `slides`: a map from a slide's key to the function that draws its body, `(slide, deck) -> element`; Tasks 9 and 10 fill it, and a key with no function draws the title alone.
  - `tidy(text)`: a figure's all-zero decimals taken off.
  - `NONE = 'This report has no slides. An agent writes the slides when it writes a report.'`
- In `company_research.js`: the view is one of `'report'`, `'slides'`, `'records'`. `Research` holds the slides' state `{at: 0, all: false, full: false}` and gives `act.slidesState` and `act.slides(next)` to read and change it. In the Slides view the root has the class `app-research--slides`.
- `tests/support/slides_answers.py`: `answer(**server) -> dict` (the read's answer for an invented company, NOVA, Nova Works Inc., thirteen slides, the fields `tests.support.slides.worst()`, every server part filled with invented figures: a value of 120, a price of 100, levels 84, 108, 132 and 162, a forward P/E of 20 at the price and 24 at the value); `small()` (eleven slides, the fields of `deck()`); `refused()` (no value, no levels, no multiple, no bridge, no grid, no P/E series); `research(has_slides=True, shown=7)` (the tab's answer of `tests/support/research_answers.py`, its shown report's id `shown`, with `hasSlides` on its revisions).

The DOM of the view:

```
div.app-slides(.app-slides--all)(.app-slides--full)
  nav.app-slides__list[aria-label="The slides"]         the names and numbers, the current is-on;
                                                        under them the group "Reports on file", as the
                                                        Report view's list draws it
  div.app-slides__main
    section.app-slides__frame(.is-on)[data-slide=<key>] × N    every slide, always in the DOM
      p.app-slides__eyebrow        "05" and the slide's name
      h2.app-slides__title
      div.app-slides__body
      p.app-slides__foot           symbol, company, "report of <day>", the writer; the currency line; "5 / 13"
    div.app-slides__nav            Previous, Next, span.app-slides__count "5 / 13", the switch One slide | All slides
```

Every frame is in the DOM on every draw. One slide: a rule hides each frame that is not `is-on`. All slides and print: every frame shows. So print needs no listener. A frame is 1200 × 675 CSS px and is scaled as a whole to the panel's width; each chart inside takes an explicit `width`, so a hidden frame measures nothing.

- [ ] **Step 1: Write the failing tests** in `tests/web/test_company_research_slides.py`, with `SCRIPTS` the tab's six scripts and the new one, and the helpers `_research`, `_drive`, `_mount`, `_press`, `_one`, `_rule` and `_media` as `tests/web/test_company_research.py` defines them. `ACT = {"today": TODAY}`; `PRESS_SLIDES = _press("app-research__view", "Slides")` and `PRESS_RECORDS` the same for the Records button; `_research_slides(helper, *args)` is `node("researchSlides." + helper, list(args), *SCRIPTS)`.

```python
def test_the_bar_offers_three_views() -> None:
    tree = _research("bar", research(), "slides", False, ACT)
    views = classed(tree, "app-research__view")
    assert [(text(v), v["props"]["aria-selected"]) for v in views] == [
        ("Report", "false"), ("Slides", "true"), (RECORDS_VIEW, "false"),
    ]
    assert _one(tree, "app-research__line")  # the report's line stays
    assert [text(b) for b in classed(tree, "fb-btn")] == ["Full window", "Save as PDF"]


def test_a_report_with_no_deck_says_so_and_reads_nothing() -> None:
    trace = _drive({}, [_mount(research(has_slides=False)), PRESS_SLIDES])
    assert text(_one(trace[-1]["tree"], "app-slides__none")) == NONE
    assert not [u for u in trace[-1]["fetched"] if u.endswith("/slides")]


def test_the_deck_is_read_once_with_the_page_s_header() -> None:
    replies = {"/api/reports/7/slides": {"status": 200, "body": answer()}}
    steps = [_mount(research()), PRESS_SLIDES, {"do": "land"}, PRESS_RECORDS, PRESS_SLIDES]
    trace = _drive({}, steps, replies)
    asked = [u for u in trace[-1]["fetched"] if u.endswith("/slides")]
    assert asked == ["/api/reports/7/slides"]
    assert trace[-1]["headers"]["/api/reports/7/slides"]["X-Fairband-Request"] == "1"
    assert len(classed(trace[-1]["tree"], "app-slides__frame")) == 13


def test_the_list_the_frames_and_the_steps() -> None:
    tree = _slides(answer(), {"at": 0, "all": False, "full": False})
    names = classed(_one(tree, "app-slides__list"), "app-slides__link")
    assert text(names[0]) == "The call1" and text(names[12]) == "Risks and kill criteria13"
    on = [f["props"]["data-slide"] for f in classed(tree, "app-slides__frame") if "is-on" in f["props"]["className"]]
    assert on == ["call"]
    assert text(_one(tree, "app-slides__count")) == "1 / 13"
    previous, following = (b for b in classed(tree, "fb-btn") if text(b) in ("Previous", "Next"))
    assert previous["props"]["disabled"] and not following["props"].get("disabled")
    last = _slides(answer(), {"at": 12, "all": False, "full": False})
    assert text(_one(last, "app-slides__count")) == "13 / 13"


def test_left_out_slides_close_the_numbers() -> None:
    tree = _slides(small(), {"at": 0, "all": False, "full": False})
    frames = classed(tree, "app-slides__frame")
    assert [f["props"]["data-slide"] for f in frames] == [k for k in SLIDES if k not in ("outlook", "claims")]
    assert [text(_one(f, "app-slides__eyebrow"))[:2] for f in frames] == [f"{n:02d}" for n in range(1, 12)]
    assert text(_one(tree, "app-slides__count")) == "1 / 11"


def test_all_slides_and_full_window_are_classes_of_the_view() -> None:
    assert "app-slides--all" in _slides(answer(), {"at": 0, "all": True, "full": False})["props"]["className"]
    assert "app-slides--full" in _slides(answer(), {"at": 0, "all": False, "full": True})["props"]["className"]


def test_the_foot() -> None:
    frame = classed(_slides(answer(), {"at": 0, "all": False, "full": False}), "app-slides__frame")[4]
    foot = text(_one(frame, "app-slides__foot"))
    assert foot.startswith("NOVA") and "Nova Works Inc." in foot and foot.endswith("5 / 13")


def test_the_foot_carries_the_currency_line() -> None:
    line = "Statements in EUR. Value and price in USD, per ADS."
    tree = _slides(answer(), {"at": 0, "all": False, "full": False}, currency=line)
    assert all(line in text(_one(f, "app-slides__foot")) for f in classed(tree, "app-slides__frame"))


def test_another_revision_reads_its_own_deck() -> None:
    replies = {"/api/reports/7/slides": {"status": 200, "body": answer()},
               "/api/reports/8/slides": {"status": 200, "body": small()}}
    first = _drive({}, [_mount(research()), PRESS_SLIDES, {"do": "land"}], replies)
    second = _drive({}, [_mount(research(shown=8)), PRESS_SLIDES, {"do": "land"}], replies)
    assert len(classed(first[-1]["tree"], "app-slides__frame")) == 13
    assert len(classed(second[-1]["tree"], "app-slides__frame")) == 11


def test_a_round_figure_shows_no_zero_decimals() -> None:
    assert _research_slides("tidy", "9.0% and $291.00, $12.50, 1.20x, 10.05") == (
        "9% and $291, $12.50, 1.20x, 10.05"
    )


def test_the_keys_and_print_are_wired_as_text() -> None:
    script = (STATIC / "company_research_slides.js").read_text()
    assert "document.addEventListener('keydown'" in script
    for key in ("'ArrowLeft'", "'ArrowRight'", "'Escape'"):
        assert key in script
    assert "window.print()" in script


def test_print_draws_every_slide_one_a_page() -> None:
    page = (STATIC / "index.html").read_text()
    assert page.count("@page slides { size: 1200px 675px; margin: 0; }") == 1
    printed = _media("print")
    assert ".app-research--slides .app-slides__frame { display: block; page: slides;" in printed
    assert "break-after: page;" in printed and "print-color-adjust: exact;" in printed
    assert ".app-research--slides :is(.app-slides__list, .app-slides__nav) { display: none" in printed


def test_below_980_px_the_list_stands_above_the_frame() -> None:
    assert ".app-slides { grid-template-columns: minmax(0, 1fr); }" in _media("(width < 980px)")
```

`_slides(answer, state, currency="")` draws `researchSlides.draw` with the tab's answer, the deck `answer` placed in the cache, and `act.currency`.

- [ ] **Step 2: Run them.** `uv run pytest -q tests/web/test_company_research_slides.py`. Expected: every test fails on the missing script.

- [ ] **Step 3: Write the script's frame** (`deck`, `actions`, `draw`, `slide`, `tidy`, the scale to the panel's width, the key listener in one `useEffect`: the left and right arrows move a slide where the view is Slides and the focus is in no field, Esc leaves Full window). Full window is a class that fixes the frame over the page at the largest scale that fits; it uses no Fullscreen API.

- [ ] **Step 4: Change `company_research.js`.** Export the builder of the group "Reports on file" from `P.research` so the slides' list draws the same group. `bar`: the third button, between Report and Records; the report's line and the currency line in the Report and the Slides views; `P.researchSlides.actions` in the place of Footnote marks and Download .md in the Slides view. `Research`: the state of the slides, the class `app-research--slides`, and the body by the view: Slides, Records or Report (line 967 sends every view that is not Report to Records today). With no report, the Slides view says "No report yet." as the Report view does.

- [ ] **Step 5: Write the rules** in `index.html`: a block headed `/* The Research tab's Slides view (spec 2026-12-17 slides view, 9 and 13)` after the Research tab's rules, the frame's rules ported from the mockup's `mock.css` (`sl-` becomes `app-slides__`); the `@page slides` rule; inside the one print block the rules the test pins, with the tab's other views hidden in this view; inside the one `(width < 980px)` block the one-column rule. In the print block no font is under 11px and no rule names `white-space`. Add the script tag after `company_research_records.js`.

- [ ] **Step 6: Change the pinned tests**: three views in `test_the_view_is_report_first_and_a_press_shows_records`; the new script in the three `SCRIPTS` tuples and in the exact list of `test_static_design_system_served_offline`.

- [ ] **Step 7: Run** `uv run pytest -q tests/web/test_company_research_slides.py tests/web/test_company_research.py tests/web/test_company_research_cards.py tests/web/test_company_research_records.py tests/web/test_app.py`. Expected: all pass.

- [ ] **Step 8: Commit.** Message: `Add the Slides view to the Research tab: a third view of the bar, the deck read once a report, the frame, the list, the steps, All slides, Full window and a print of one slide a page.`

---

### Task 9: Slides 1 to 6

**Files:**
- Modify: `src/fairband/web/static/company_research_slides.js`, `src/fairband/web/static/index.html` (the slides' rules)
- Test: `tests/web/test_company_research_slides.py`, `tests/web/test_slides_page.py` (the contract test)

**Interfaces:**
- Consumes: `P.researchSlides.slides` (Task 8), each function `(slide, deck) -> element` with `slide = {key, n, name, fields, server, shares}` and `deck.notes`; `F.BandMeter`, `F.BasisChip`, `F.PhaseBadge`, `F.HistoryBars` with the options of Task 7, `F.SpreadChart`, `F.formatMoney`, `F.formatPercent`, `F.formatDate`.
- Produces: the bodies `call`, `business`, `moat`, `financials`, `quarter`, `outlook`, and the builders the later slides share:
  - `band(words, tone, side)`: a head as a band (`div.app-slides__band`, with `app-slides__band--up` or `--down` and the side's text at its right).
  - `cited(path, text, notes)`: a text with each quantity in `span.figure`, its `title` the footnote `notes[path][quantity]` where there is one, and `tidy` applied.
  - `signed(text)`: the class `app-slides__dir--up` for a figure that opens with `+`, `--down` for one that opens with a minus sign or a hyphen, none else.

The model is the mockup's `mock.js`: `call`, `business`, `moat`, `financials`, `quarter` and `outlook` there, one function each, with these differences (the design's section 18): the figures come from `slide.server` and `slide.shares`; the fields' names are the design's section 10; a figure's hover is its footnote from `deck.notes`; the charts are `F.HistoryBars` with `values` and `line`; a chart of money has the currency as its `unit`; no figure is worked out in the script. The words of every head, label and column are the mockup's. The moat's sources read Brand, Switching costs, Network effect, Cost advantages and Efficient scale. Each design-system component stands in a wrapper of the view's own class, which the tests read: `app-slides__meter`, `app-slides__phase`, `app-slides__grid`; a chart's root is the bundle's `fb-c`.

- [ ] **Step 1: Write the failing tests.** `_body(key, deck=None)` draws `researchSlides.slides[key]` for the slide of that key of `answer()` (or of `deck`).

```python
def test_the_call() -> None:
    tree = _body("call")
    heads = [text(b) for b in classed(tree, "app-slides__band")]
    assert heads[:2] == ["Reasons for", "Main risks"]
    assert heads[2].startswith("Reviewed value a share") and heads[2].lower().endswith("hold")
    assert text(_one(tree, "app-slides__value")).startswith("$120")
    pairs = {text(_one(p, "app-slides__label")): text(_one(p, "app-slides__figure")) for p in classed(tree, "app-slides__pair")}
    assert pairs == {
        "Buy at or below": "$84",
        "Close to the value": "$108 to $132",
        "Forward P/E at the value": "24x",
        "Forward P/E at the price": "20x",
    }
    assert len(classed(tree, "app-slides__meter")) == 1


def test_a_part_with_nothing_to_show_is_left_out() -> None:
    tree = _body("call", refused())
    assert classed(tree, "app-slides__meter") == [] and classed(tree, "app-slides__pair") == []
    assert classed(_body("valuation", refused()), "app-slides__bridge") == []  # Task 10 keeps it green
    assert classed(_body("price", refused()), "fb-c") == []


def test_a_figure_of_a_field_has_its_footnote() -> None:
    deck = answer()
    deck["notes"] = {"call.thesis": {"$150.00": "[1] The price, 20 Nov 2026."}}
    [figure] = [f for f in classed(_body("call", deck), "figure") if text(f) == "$150"]
    assert figure["props"]["title"] == "[1] The price, 20 Nov 2026."


def test_the_business() -> None:
    tree = _body("business")
    groups = classed(tree, "app-slides__band")
    assert len(groups) == len(answer()["slides"][1]["fields"]["groups"])
    assert "%" in text(groups[0])  # the group's share, the server's
    assert len(classed(tree, "app-slides__strip-part")) == 7  # a part a line
    assert len(classed(tree, "app-slides__note")) == 1


def test_the_moat_s_sources_stand_the_strongest_first() -> None:
    deck = answer()
    sources = deck["slides"][2]["fields"]["sources"]
    for key, strength in zip(MOAT_SOURCES, (2, 3, 1, 2, 3)):
        sources[key]["strength"] = strength
    names = [text(n) for n in classed(_body("moat", deck), "app-slides__source-name")]
    assert names == ["Switching costs", "Efficient scale", "Brand", "Cost advantages", "Network effect"]
    assert len(classed(_body("moat", deck), "app-slides__phase")) == 1


def test_the_financial_record() -> None:
    tree = _body("financials")
    assert len(classed(tree, "fb-c")) == 3
    assert len(classed(tree, "fb-c__over")) == 1  # the margin, on the revenue chart alone
    assert [text(l) for l in classed(tree, "app-slides__stat-label")] == [
        "free cash flow over net income", "stock pay over revenue", "net debt over EBITDA",
        "interest coverage", "Altman Z″", "Piotroski F, of 9",
    ]


def test_the_last_quarter() -> None:
    tree = _body("quarter")
    assert len(classed(tree, "fb-c")) == 2
    assert [text(h) for h in classed(tree, "app-slides__th")] == [
        "", "The quarter", "A year before", "Change", "Analysts' average", "Surprise",
    ]
    rows = classed(tree, "app-slides__tr")
    assert len(rows) == 5 and "app-slides__dir--up" in str(rows[0])


def test_the_outlook_s_steps_take_their_tone() -> None:
    tree = _body("outlook")
    tones = {text(s): s["props"]["className"] for s in classed(tree, "app-slides__step")}
    assert "app-slides__dir--up" in tones["Raised"] and "app-slides__dir--down" in tones["Cut"]
    assert "app-slides__dir" not in tones["Held"] and "app-slides__dir" not in tones["First given"]
    assert [text(b) for b in classed(tree, "app-slides__band")][-2:] == ["For", "Against"]
```

And the contract test in `tests/web/test_slides_page.py`: for each slide key, the keys of the fixture's `server` part (`support.slides_answers.answer()`) equal the keys of `server_parts(...)[key]` on the test database, so the page's fixture cannot drift from the server.

- [ ] **Step 2: Run them.** Expected: the slide tests fail.

- [ ] **Step 3: Write the six bodies and their rules.**

- [ ] **Step 4: Run** `uv run pytest -q tests/web/test_company_research_slides.py tests/web/test_slides_page.py`. Expected: all pass but the two lines of `test_a_part_with_nothing_to_show_is_left_out` that name slides of Task 10; mark that test `xfail(strict=True)` until Task 10 removes the mark.

- [ ] **Step 5: Look at it.** Build the fixture's deck into a page as the mockup's `build.py` does, or serve the worktree on a scratch store with `--no-schedule` and answer the deck's read from the browser's own route with `answer()`; open slides 1 to 6 in the cached Chromium at 1366 and 1920 px wide in both themes, with the scrollbars shown. No slide's body is taller than its room.

- [ ] **Step 6: Commit.** Message: `Draw slides 1 to 6: the call, the business, the moat and the phase, the financial record, the last quarter, and the outlook with the price's reaction.`

---

### Task 10: Slides 7 to 13

**Files:**
- Modify: `src/fairband/web/static/company_research_slides.js`, `src/fairband/web/static/index.html`
- Test: `tests/web/test_company_research_slides.py`

**Interfaces:**
- Consumes: the builders of Task 9; `F.SensitivityGrid`, `F.BandHistory`, `F.MultipleHistory`.
- Produces: the bodies `claims`, `bull`, `bear`, `thesis`, `valuation`, `price`, `risks`. The model is the mockup's functions of the same names, with the differences Task 9 names. The claims' groups stand in the order Accepted, Held open, Rejected, each with its count; a strength of 3, 2 or 1 reads Probable, Plausible or Possible. A kill criterion's row reads its event from the field `event` where the agent wrote one, else from the criterion's own text.

- [ ] **Step 1: Write the failing tests.**

```python
def test_the_claims_stand_by_the_report_s_position() -> None:
    tree = _body("claims")
    heads = [text(b) for b in classed(tree, "app-slides__band")]
    assert heads == [
        "Accepted2 claims, taken as true",
        "Held open2 claims, open until the test",
        "Rejected1 claim, not taken as true",
    ]
    assert {text(w) for w in classed(tree, "app-slides__strength-word")} <= {"Probable", "Plausible", "Possible"}
    assert len(classed(tree, "app-slides__frame-quote")) == 1


def test_a_case_s_points_carry_their_proof() -> None:
    for key, most in (("bull", 4), ("bear", 5)):
        tree = _body(key)
        assert len(classed(tree, "app-slides__point")) == most
        assert len(classed(tree, "app-slides__proof")) == most * 2


def test_the_thesis_ties_each_judgment_to_its_figure() -> None:
    tree = _body("thesis")
    assert [text(h) for h in classed(tree, "app-slides__th")] == [
        "The judgment", "What the model takes", "The figure in the model",
    ]
    assert len(classed(tree, "app-slides__tr")) == 5 and len(classed(tree, "app-slides__wait")) == 2


def test_the_valuation() -> None:
    tree = _body("valuation")
    assert len(classed(tree, "app-slides__bridge")) == 1 and len(classed(tree, "app-slides__grid")) == 1
    figures = [text(f) for f in classed(_one(tree, "app-slides__pe"), "app-slides__figure")]
    assert figures == ["24x", "21.6x to 26.4x", "20x"]
    assert len(classed(tree, "app-slides__input")) == 5


def test_the_price_against_the_value() -> None:
    tree = _body("price")
    assert len(classed(tree, "fb-c")) == 2
    names = [text(n) for n in classed(tree, "app-slides__row-name")]
    assert names == ["A share", "Forward P/E", "Trailing P/E", "Earnings growth"]
    no_growth = answer()
    del no_growth["slides"][11]["fields"]["needs"], no_growth["slides"][11]["fields"]["assumes"]
    assert len(classed(_body("price", no_growth), "app-slides__row-name")) == 3


def test_the_risks_and_the_kill_criteria() -> None:
    tree = _body("risks")
    assert len(classed(tree, "app-slides__risk")) == 4
    assert [text(h) for h in classed(tree, "app-slides__th")] == ["The event", "The line", "Latest", "State"]
    rows = classed(tree, "app-slides__tr")
    assert len(rows) == len(answer()["slides"][12]["server"]["criteria"])
    assert "Growth falls below the line." in text(rows[0])  # the field's short form of the event
```

Set the fixture's forward P/E at the band's ends to 21.6 and 26.4 and the wording of its first criterion's `event` to the test's.

- [ ] **Step 2: Run them.** Expected: the new tests fail.

- [ ] **Step 3: Write the seven bodies and their rules.** Remove the `xfail` mark of Task 9's test.

- [ ] **Step 4: Run** `uv run pytest -q tests/web/test_company_research_slides.py`, then the full check. Expected: all pass.

- [ ] **Step 5: Look at it**, as Task 9's step 5, slides 7 to 13 and All slides, with `answer()`, `small()` and `refused()`.

- [ ] **Step 6: Commit.** Message: `Draw slides 7 to 13: management's claims, the two cases, the thesis, the valuation, the price against the value, and the risks with the kill criteria.`

---

### Task 11: The documents

**Files:**
- Modify: `CLAUDE.md`, `docs/backlog.md`, `docs/superpowers/specs/2026-12-17-slides-view-design.md` (its Status line alone)

A commit of documents alone: run the short check of `CLAUDE.md`.

- [ ] **Step 1: `CLAUDE.md`.** In the Brand book paragraph, after the sentences on motion, one sentence: a chart draws one measure, with one exception (the founder, 2026-12-17): on a slide the operating margin is a line over the revenue bars, with no second axis and its zero on the bars' baseline.

- [ ] **Step 2: `docs/backlog.md`.** With the next free ids, one item each: part 2, the quarter by segment (the design's section 8); an Inbox mode that requests the slides of a report on file; the report template's table of the quarter against expectations, which may set a reported EPS beside an estimate on the adjusted basis; the checks no node test makes (the keys, Full window, the scale). B-240: met on the slides, open for the Report view. B-221: the two options of `HistoryBars` and the exception's words for the artifact's `charts.md` and `HistoryBars.md`. B-40: its count of patches in each of the three files, counted again.

- [ ] **Step 3: The design's Status line**: built, with the plan's path.

- [ ] **Step 4: Run** the short check. Expected: all pass.

- [ ] **Step 5: Commit.** Message: `Record the founder's exception to one measure a chart, and the slides' leftovers in the backlog.`

---

### Task 12: Acceptance

**Files:**
- Create: `docs/superpowers/specs/2026-12-17-slides-view-mockup/accept.mjs`; change that folder's `README.md` (one row)
- Modify: `docs/superpowers/specs/2026-12-17-slides-view-design.md` (a readout under section 19)

The design's section 19, on a copy of the live store, served from the worktree with `fairband serve --no-schedule` on a spare port. Every wait has a limit. Screenshots and PDFs show real companies: `accept.mjs` refuses a folder inside the repository.

`node accept.mjs <server URL> <out folder> <symbol>/<report id> [...] [--worst <answer.json>]`. For each report, at 1366 and 1920 px wide, in both themes, with the scrollbars shown: open `#company/<symbol>/research/<id>`, press Slides, and for each slide press Next and compare the body's height with its room; print `PASS` or `FAIL` a check and save a screenshot a slide. Then `page.pdf({preferCSSPageSize: true, printBackground: true})` in each theme and count the pages: one a slide. With `--worst`, answer the first report's deck read from the file through the browser's own route and run the same checks. Report every script error.

- [ ] **Step 1: The full check passes** (section 19, 1).

- [ ] **Step 2: Write `accept.mjs`** on the model of the mockup's `look.mjs` and the portfolio mockup's `accept.mjs`. Write the worst-case answer with `PYTHONPATH=tests uv run python -c "import json; from support.slides_answers import answer; print(json.dumps(answer()))"`.

- [ ] **Step 3: The three decks** (section 19, 2). An agent on Opus 5.5 at xhigh, connected to the scratch server's MCP, writes the decks by the playbook's step alone: a full report of a company with an outlook and a claims table; a valuation review; a report on a refused snapshot; and a report of a company that reports in another currency. At least one rests on a snapshot that is still its company's latest; where the copy holds none, the agent first writes one report there. Record each refusal's findings and the number of corrections. A deck that needs more than two corrections is a finding against the playbook's step or the check: correct the cause, not the deck.

- [ ] **Step 4: Run `accept.mjs`** on the four decks and the worst case (section 19, 3 and 4). Every line is `PASS`. Look at each screenshot of one deck in each theme.

- [ ] **Step 5: The multiples** (section 19, 5): on each deck `peForward.atPrice` equals the snapshot's `pe_forward`, and `atValue × price` equals `atPrice × value`.

- [ ] **Step 6: The other views** (section 19, 6): the Report view, the Records view, the report's print and Download .md are as before, by the page's tests and one look.

- [ ] **Step 7: Write the readout** under the design's section 19: each deck's company and report, the findings of each refusal, the corrections, the checks' results. Commit `accept.mjs`, the README's row and the readout. Message: `Accept the slides view on four decks and the worst case, and record the readout.`

- [ ] **Step 8: The founder's look** (section 19, 7). Give him the scratch server's address and the four decks. Ask his word for the merge, the restart of `fairband.service`, which applies migration 016, and the push. Do none of the three without it.
