# The Valuation Tab, Part 1: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The company page gains a sixth tab, Valuation, on which the owner follows a company's
calculation, changes its inputs, its stage, its moat class and its own hurdle rate and terminal
growth, and saves the result as the reviewed value.

**Architecture:** The engine calculates, and the owner's changes are overrides (the design's
approach A). The override rules take a principal: an owner's override needs no evidence, and two
new tags, the owner's alone, give one company its own hurdle rate and terminal growth, which
`value_company` puts into the policy before it restates the policy into the reporting currency.
A new pure function gives the steps of a mature result. Three new routes serve the tab: a read,
a trial that writes nothing, and Save, which stores the changes as overrides and runs the
recompute an override's write runs. The page's script draws what the server answers and
calculates nothing.

**Tech Stack:** Python 3.13, FastAPI, SQLite; plain ES5 scripts with the vendored React, no build
step; pytest on an injected clock; the page's scripts run in node through `tests/support/page.py`
and the `.mjs` drivers of `tests/web`.

**Spec:** `docs/superpowers/specs/2026-12-05-valuation-tab-design.md`, approved by the founder on
2026-12-06. Read it first; section numbers below are its. The mockup's sources, the reference for
the look, are in `docs/superpowers/specs/2026-12-05-valuation-tab-mockup/`. `docs/method.md`
states what runs today.

## Rulings and departures, for the founder

Each is Claude's call where the design leaves a choice to the builder or where the code showed a
better way, made while writing this plan on 2026-12-06. Each can be overturned before the build.

1. **A pair of rates that fails is a refusal, not an error.** The review applies the overrides
   one at a time (method 14.5). With an own hurdle rate of 4% and an own terminal growth of 1%
   under a terminal growth setting of 5%, the first step alone holds 4% against 5%. That step
   refuses, "the hurdle rate must be above the terminal growth", and its bridge line carries the
   refusal in place of an effect, as any step that refuses does. The second line carries the
   whole effect. The value is right; one bridge line reads as a refusal in this rare case.
2. **A rate's old value on the bridge is the setting**, in US dollar terms, read from the
   policy. `current_reading` gives none for a rate.
3. **The limits of the two rates are two constants in `fairband.policy`**, which the settings'
   check and the override rule both read (section 10, "without a second copy").
4. **The plain names live on the server.** The answer carries each input's name, its line and
   its group, and the server writes each refusal's sentence with the name. The page holds no
   name of an input.
5. **The groups of the Inputs panel** are the mockup's, with two more for the routes it did not
   draw: Company; Rates; Earnings, next twelve months (Mature Growth) or Earnings (Mature
   Stable) or Revenue, next twelve months (the other routes); Growth; Margin and capital;
   Return; Balance sheet; Shares and value outside the business.
6. **Save's moat step values the company again with `made=False`.** The one made review of a
   Save is its last step's (5.7). For a company that holds a review, the revalue first writes a
   reading on the new snapshot, as a refresh does; the made review then takes its place.
7. **Save with no change on a company with no value and no override writes nothing** and
   answers the tab. Review again answers 404 there; the tab's Save button is off in this state.
8. **The period of an owner's period-tied override** is the snapshot's trailing period end as
   ISO text, and the snapshot's data date where its result holds none.
9. **An empty reason** gives the ledger summary `<tag> applied` and a JUDGMENT entry with no
   reason in its note (Task 1).
10. **Save sends every unsaved value, a refused one too.** The server's 400 names each refusal
    and stores nothing; the owner corrects the value and saves again. The page does not send a
    change the stage in force leaves out.
11. **An input both set and reset in one body, or set twice, is a 400.** The page sends neither.
12. **The number check's word for a policy cite of an own rate** is `unresolved reference`, with
    the design's sentence as its detail.
13. **The tab's read carries `quote` and `dataDate`**, as every tab's read does, for the page's
    head and the tabs' row.
14. **Typing.** A ratio is typed in percent ("10" or "10%" is 10%). A share count is typed in
    millions. Money is typed in the reporting currency. An empty field is a reset. Text that is
    no number shows "Enter a number." and sends nothing.
15. **The words of the formulas for the cases of 5.10** are in Task 10.
16. **The names**, left to the builder by section 10: the modules `engine/rates.py`,
    `engine/steps.py`, `web/valuation_words.py`, `web/valuation.py`, `web/valuation_api.py`; the
    scripts `company_valuation.js` and `company_valuation_steps.js`; the driver
    `tests/web/valuation.mjs`; the backlog rows B-369 to B-373.
17. **One more step of acceptance, before the design's ten:** two revalues of one copy of the
    store, the old code then the new, show that no mechanical value moves.

## Global Constraints

- Work only in the worktree `.claude/worktrees/valuation-tab`, on the branch
  `worktree-valuation-tab`. Never edit the main checkout: the live server serves its page files.
- Never start a server on the live data folder (`~/.local/share/fairband`) and never send a write
  to the live server. A scratch server takes a scratch data folder, a spare port and
  `--no-schedule`: without the flag an empty store with a key starts 45,000 calls.
- No test calls a vendor or reads the real clock. Test fixtures are synthetic; no vendor answer
  is committed. The key is never printed, logged or stored. Fairband is public on GitHub: no
  private name in a fixture.
- The versions: `fairband.engine.METHOD_VERSION` stays `fairband-mechanical/1.11`; the policy
  stays `fairband-policy-v20`; the schema stays 014, with no migration; `REVIEW_METHOD` becomes
  `fairband-review/4` (Task 1).
- **No mechanical value moves.** With no override, `value_company` gives each result bit for
  bit as before; the golden fixtures do not change. A task whose diff changes a golden `value`
  stops.
- `docs/method.md`, the Methodology page and the playbook change in the same commit as the code
  they describe. Task 1 writes the row of method 11; each later task adds its own sentences.
- Every test is written first and seen to fail. A test that is removed or rewritten is named in
  the message of the commit that does it.
- Scripts stay in the files' own manner: `var`, `function`, no arrow functions, a block comment
  on each function that says what it does and why. The page's script holds no formula of the
  engine (the design's second anti-goal).
- The brand book holds on the page: no first person, sentence case, dates as `3 Dec 2026`, the
  unit in the figure, the accent colour for interaction only, no motion but the hover's colour.
- Exact names, words and values:
  - the tags `rate.required_return` (label `hurdle rate`, name "Hurdle rate", 4% to 20%) and
    `rate.terminal_growth` (label `terminal growth`, name "Terminal growth", 0% to 5%), unit
    `ratio`, every route, lasting, in the bridge's order right after `phase`;
  - the sentences: "the hurdle rate is the owner's alone"; "the terminal growth is the owner's
    alone"; "The hurdle rate stays above the terminal growth" (a typed pair); "the hurdle rate
    must be above the terminal growth" (the engine's refusal and the system's drop); "saving a
    valuation is the owner's" (403); "the data moved since the tab calculated" (409); "reset by
    the owner" (a reset's drop reason); "the company has its own hurdle rate: cite the review's
    bridge line" and "the company has its own terminal growth: cite the review's bridge line";
  - the routes `GET /api/companies/{symbol}/page/valuation`,
    `POST /api/companies/{symbol}/valuation/trial` and `PUT /api/companies/{symbol}/valuation`;
  - the plain names and lines of the design's table in 6.2, copied as written.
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

1. **A field that holds no number.** "abc", "1,5" and "--3" in a number field: the row shows
   "Enter a number.", no trial starts and Save does not send the field. An empty field is a
   reset. "10%" and " 10 " in a ratio field are 10% (Task 9).
2. **An answer that lands late.** A trial's answer that lands after a newer trial started is not
   drawn. An answer that lands after the owner opened another company is dropped, and the
   unsaved changes of the first company are gone (Task 9).
3. **Save pressed twice, or pressed while a trial is out.** One `PUT` leaves the page. Save
   waits for the trial out to land, and is off while a Save is out (Task 9).
4. **A company the route does not value.** A refused row, a Start-up row, an unclassified row
   and a row whose held review has no value: the read answers 200 with the refusal's sentence,
   `steps` is `null`, and no figure is divided by a missing value (Task 6).
5. **A body the page never sends.** A reset of an input with no applied override is ignored. A
   value that is a boolean, `null`, a list, or text for a number is that input's refusal in a
   trial and a 400 in Save, never a 500 and never stored (Tasks 6 and 7).

## The files

- `src/fairband/engine/rates.py` (new): the policy under a company's own rates, the pair rule,
  and the readers of a result's rates.
- `src/fairband/engine/steps.py` (new): the steps of a valued mature result.
- `src/fairband/engine/overrides.py`: the two tags, the principal in the rules, the owner's
  lifetime.
- `src/fairband/web/valuation_words.py` (new): each input's plain name, line and group, the
  page's order, and a refusal's sentence in plain names. Data and two small functions.
- `src/fairband/web/valuation.py` (new): the calculation (5.7) and the answer (5.8). No route.
- `src/fairband/web/valuation_api.py` (new): the three routes.
- `src/fairband/web/reviews_api.py`: the recompute at module level; an agent's drop of a rate.
- `src/fairband/web/moat_api.py`: the class's write as one function Save can call.
- `src/fairband/web/static/company_valuation.js` (new): the tab, its state, the Inputs panel and
  the Value panel. `company_valuation_steps.js` (new): the formulas panel and the Warnings
  panel.

---

### Task 1: An owner's override needs no evidence; the review method becomes 4

**Files:**
- Modify: `src/fairband/engine/overrides.py` (`check_override`, the module docstring),
  `src/fairband/engine/route_steps.py:317` (`_judgment`), `src/fairband/reports/render.py:547`
  (`_in_force`) and `:269` (the glossary's Review), `src/fairband/engine/review.py:32`,
  `docs/method.md` (14's opening, 14.1, 14.3, 14.5, 11, 13),
  `src/fairband/web/static/methodology.html`
- Test: `tests/engine/test_overrides.py`, `tests/engine/test_review.py`,
  `tests/reports/test_render.py`, `tests/test_method_doc.py`, `tests/web/test_reviews_api.py`,
  `tests/web/test_methodology.py`

**Interfaces:**
- Produces, in `fairband.engine.overrides`:

```python
def check_override(
    tag: str, value: float | str, route: Route, policy: Policy,
    evidence_kinds: Sequence[str], lifetime: Lifetime, cap: float | None,
    *, fx_rate: float = 1.0, currency: str = "USD", principal: Principal = "agent",
) -> tuple[State, str]: ...

def owner_lifetime(tag: OverrideTag) -> Lifetime:
    """``period-tied`` for an input that takes a period-tied override only, else ``lasting``."""
```

- [ ] **Step 1: Write the failing tests**

In `tests/engine/test_overrides.py`:

```python
@pytest.mark.parametrize(
    "tag,value,route",
    [
        ("growth.belief", 0.08, "mature-growth"),
        ("earnings.ntm", 12.0, "mature-growth"),  # an agent's needs a guidance record
        ("growth.belief", 0.55, "mature-growth"),  # above the 90th percentile of every class
        ("path.hold", 0.55, "revenue-growth"),
        ("phase", "Mature Stable", "mature-growth"),
    ],
)
def test_an_owners_override_needs_no_evidence(
    tag: str, value: float | str, route: Route, policy: Policy
) -> None:
    lifetime = owner_lifetime(cast(OverrideTag, tag))
    assert check_override(tag, value, route, policy, (), lifetime, 0.10, principal="owner") == (
        "applied",
        "",
    )
    assert check_override(tag, value, route, policy, (), lifetime, 0.10)[0] == "refused-evidence"


@pytest.mark.parametrize(
    "tag,value,route,lifetime,state",
    [
        ("moat.class", "Narrow", "mature-growth", "lasting", "refused-locked"),
        ("required_return", 0.10, "mature-growth", "lasting", "refused-locked"),
        ("price", 10.0, "mature-growth", "lasting", "refused-locked"),
        ("growth.rate", 0.1, "mature-growth", "lasting", "refused-not-input"),
        ("growth.belief", 0.08, "mature-stable", "lasting", "refused-route"),
        ("growth.belief", 0.61, "mature-growth", "lasting", "refused-unit"),
        ("balance.debt", 5e9, "decline", "lasting", "refused-unit"),  # period-tied only
        ("earnings.sbc", 0.0, "mature-growth", "period-tied", "applied"),
    ],
)
def test_every_other_rule_binds_the_owner_as_it_binds_an_agent(
    tag: str, value: float | str, route: Route, lifetime: Lifetime, state: State, policy: Policy
) -> None:
    owner = check_override(tag, value, route, policy, (), lifetime, None, principal="owner")
    agent = check_override(tag, value, route, policy, ["filing", "guidance"], lifetime, None)
    assert owner[0] == state and owner == agent


def test_the_owners_lifetime_follows_the_input() -> None:
    tied = {t for t, spec in TAGS.items() if spec.period_tied_only}
    assert {t for t in TAGS if owner_lifetime(t) == "period-tied"} == tied
    assert owner_lifetime("earnings.sbc") == "period-tied"  # a lasting nil is an agent's form
    assert owner_lifetime("earnings.ntm") == "lasting"
```

In `tests/engine/test_review.py`, beside the tests of the JUDGMENT entries:

```python
def test_an_owners_judgment_entry_names_the_owner_and_reads_an_empty_reason(
    policy: Policy, deciles: Deciles
) -> None:
    belief = Override(4, "growth.belief", 0.06, "owner", None, NOW, "")
    phase = Override(5, "phase", "Mature Growth", "owner", None, NOW, "")
    result = value_company(
        mature_growth_inputs(), deciles, policy, TODAY, {"growth.belief": belief, "phase": phase}
    )
    judged = {i.name: i for i in result.inputs if i.tag == "JUDGMENT"}
    assert judged["growth.belief"].provenance.source == "override 4, owner"
    assert judged["growth.belief"].note is None
    assert judged["phase"].note == "Mature Growth"
```

  Change `test_review.py:1003` and `tests/web/test_reviews_api.py:173` to `fairband-review/4`.
  In `tests/reports/test_render.py`: `:356` reads `fairband-review/4`; and, in the manner of its
  test of an override scaled at a split, one more on an override whose `reason` is `""`: the
  list's entry holds `"reason": ""`, its pair in force and the words of the scaling.
  In `tests/test_method_doc.py:871-897`: `REVIEW_METHOD == "fairband-review/4"`; the count of
  `` `fairband-review/4` `` is 4 (14's opening, 14.5, the register, the new row); the row of
  `fairband-review/3` stays and is counted once; 14.1 holds "An override is an agent's write or
  the owner's." and no longer "Only an agent adds or drops an override this round."; 14.3 holds
  "Rule 5 does not bind the owner".

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/engine/test_overrides.py tests/engine/test_review.py tests/reports/test_render.py tests/test_method_doc.py`
Expected: FAIL, `check_override` takes no `principal` and `owner_lifetime` is not defined.

- [ ] **Step 3: Give the rules a principal.** In `check_override`, after the lifetime rule, an
  owner's override is `("applied", "")`: the three evidence rules are an agent's. Add
  `owner_lifetime`. Every caller keeps the default.

- [ ] **Step 4: Read an empty reason well.** `_judgment` builds its note from the parts that
  exist: the word of a word input, the reason, the words of a scaling. A word and a reason join
  with `": "`; the scaling joins with `"; "`; with none of the three the note is `None`.
  `_in_force` in `render.py` reads its lead as `f"{row.reason}; "` with a reason and `""`
  without one.

- [ ] **Step 5: Set `REVIEW_METHOD = "fairband-review/4"`** and write the documents.
  `docs/method.md`: 14's opening, 14.5 and the glossary's Review cite `fairband-review/4`; 14.1
  reads "An override is an agent's write or the owner's. The owner's names the owner as its
  principal and no actor; its reason is optional and its evidence is empty. The owner writes
  through the Valuation tab's Save alone (14.6); the two override routes stay an agent's."; 14.3
  gains, after rule 5, "Rule 5 does not bind the owner: an owner's override needs no evidence,
  no guidance record for an NTM anchor and no filing for a belief above the 90th percentile.
  Every other rule binds the owner as written."; 11 gains the row
  `| 1.11, `fairband-review/4`, policy v20 | <the day of the merge> | The owner's override (the
  Valuation tab's design, 2026-12-05): an owner's override needs no evidence. No mechanical
  value moves. |`, to which each later task adds its sentence; the glossary's Override
  and Judgment name the owner beside an agent. `render.py:269` and the Methodology page take the
  same version string, and the page's "An agent adds and drops overrides; you read them"
  becomes "An agent adds and drops overrides. You change an input on the company's Valuation
  tab."

- [ ] **Step 6: Run the full check.** Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "Let an owner's override pass the rules without evidence, read an empty reason in a result's entries and a report's list, and name the review method fairband-review/4."
```

---

### Task 2: A company's own hurdle rate and terminal growth

**Files:**
- Create: `src/fairband/engine/rates.py`
- Modify: `src/fairband/policy/__init__.py`, `src/fairband/policy/settings.py:628-633`,
  `src/fairband/engine/overrides.py`, `src/fairband/engine/route.py:339-390`,
  `src/fairband/engine/review.py:81`, `docs/method.md` (4.1, 14.2, 14.3, 14.5, 11),
  `src/fairband/web/static/methodology.html`, `playbook/fairband-research/SKILL.md` and
  `reference/tools.md` (the overrides table and its counts)
- Test: `tests/engine/test_rates.py` (new), `tests/engine/test_overrides.py`,
  `tests/engine/test_review.py`, `tests/policy/test_settings.py`, `tests/test_method_doc.py`,
  `tests/test_playbook.py`, `tests/web/test_methodology.py`, `tests/web/test_sensitivity_api.py`

**Interfaces:**
- Produces, in `fairband.policy`:

```python
REQUIRED_RETURN_RANGE: tuple[float, float] = (0.04, 0.20)
TERMINAL_GROWTH_RANGE: tuple[float, float] = (0.0, 0.05)
```

- Produces, in `fairband.engine.overrides`: the two tags in `OverrideTag`, `BRIDGE_ORDER` (right
  after `"phase"`), `TAGS` (`_ALL`, `"ratio"`), `LABELS` and `INPUT_OF` (`"required_return"`,
  `"terminal_growth"`); and

```python
RATE_RANGES: dict[OverrideTag, tuple[float, float]]  # the two constants above, by tag
OWNERS_ALONE: dict[str, str] = {
    "rate.required_return": "the hurdle rate is the owner's alone",
    "rate.terminal_growth": "the terminal growth is the owner's alone",
}

def check_input(
    tag: str, value: float | str, route: Route, policy: Policy,
    *, fx_rate: float = 1.0, currency: str = "USD", principal: Principal = "agent",
) -> tuple[State, str]: ...
```

- Produces, in `fairband.engine.rates`:

```python
RATES_PAIR = "the hurdle rate must be above the terminal growth"

def setting_of(policy: Policy, tag: OverrideTag) -> float:
    """The policy's own figure for a rate tag, in US dollar terms."""

def under_rates(policy: Policy, overrides: Overrides) -> Policy:
    """``policy`` with each rate ``overrides`` holds in the setting's place; ``policy`` itself
    with neither. Every other field, the settings hash among them, stays."""

def pair_holds(policy: Policy, overrides: Overrides) -> bool:
    """Whether the terminal growth in force is below the hurdle rate in force."""
```

- [ ] **Step 1: Write the failing tests**

`tests/engine/test_rates.py`, with `OWNER = lambda tag, value, id=1: Override(id, tag, value,
"owner", None, NOW, "")` and the six fixture companies of `test_review.py` plus `fx_inputs`:

```python
RATES = [("rate.required_return", "required_return", 0.10), ("rate.terminal_growth", "terminal_growth", 0.02)]


@pytest.mark.parametrize("build", [*FIXTURES.values(), fx_inputs])
@pytest.mark.parametrize("tag,field,value", RATES)
def test_a_result_under_an_owners_rate_is_the_result_under_that_setting(
    build: Callable[[], CompanyInputs], tag: OverrideTag, field: str, value: float,
    policy: Policy, deciles: Deciles,
) -> None:
    inputs = build()
    own = value_company(inputs, deciles, policy, TODAY, {tag: OWNER(tag, value)})
    setting = value_company(inputs, deciles, replace(policy, **{field: value}), TODAY)
    assert (own.value, own.refusal, own.levels) == (setting.value, setting.refusal, setting.levels)
    assert own.intermediates == setting.intermediates
    assert own.settings_hash == policy.settings_hash and own.policy_version == policy.version
    cited = {(i.name, i.tag) for i in own.inputs}
    assert (tag, "JUDGMENT") in cited and (field, "RULE") not in cited


def test_the_mechanical_result_is_untouched(policy: Policy, deciles: Deciles) -> None:
    for build in FIXTURES.values():
        inputs = build()
        assert value_company(inputs, deciles, policy, TODAY, {}) == value_company(
            inputs, deciles, policy, TODAY
        )


def test_a_rate_is_a_bridge_line_right_after_the_phase(policy: Policy, deciles: Deciles) -> None:
    inputs = mature_growth_inputs()
    mechanical = value_company(inputs, deciles, policy, TODAY)
    review = review_company(
        inputs, deciles, policy, TODAY,
        [OWNER("growth.belief", 0.06, 2), OWNER("rate.required_return", 0.10, 1)], mechanical,
    )
    first = review.bridge[0]
    assert (first.tag, first.old, first.new) == ("rate.required_return", policy.required_return, 0.10)
    assert review.mechanical_value == mechanical.value
    assert sum(line.delta for line in review.bridge) == pytest.approx(
        review.result.value - mechanical.value
    )


def test_a_pair_that_fails_is_a_refusal_and_the_next_line_carries_the_effect(
    policy: Policy, deciles: Deciles
) -> None:
    high = replace(policy, terminal_growth=0.05)
    inputs = mature_growth_inputs()
    mechanical = value_company(inputs, deciles, high, TODAY)
    alone = value_company(inputs, deciles, high, TODAY, {"rate.required_return": OWNER("rate.required_return", 0.04)})
    assert (alone.value, alone.refusal) == (None, RATES_PAIR)
    review = review_company(
        inputs, deciles, high, TODAY,
        [OWNER("rate.required_return", 0.04, 1), OWNER("rate.terminal_growth", 0.01, 2)], mechanical,
    )
    r, g = review.bridge
    assert (r.delta, r.refusal) == (None, RATES_PAIR)
    assert g.delta == pytest.approx(review.result.value - mechanical.value)
```

In `tests/engine/test_overrides.py`:

```python
@pytest.mark.parametrize(
    "tag,value,answer",
    [
        ("rate.required_return", 0.10, ("applied", "")),
        ("rate.required_return", 0.04, ("applied", "")),
        ("rate.required_return", 0.039, ("refused-unit", "rate.required_return takes 4% to 20%")),
        ("rate.required_return", 0.201, ("refused-unit", "rate.required_return takes 4% to 20%")),
        ("rate.terminal_growth", 0.0, ("applied", "")),
        ("rate.terminal_growth", 0.051, ("refused-unit", "rate.terminal_growth takes 0% to 5%")),
        ("rate.terminal_growth", "3%", ("refused-unit", "rate.terminal_growth takes 0% to 5%")),
    ],
)
def test_the_two_rates_take_the_settings_limits_from_the_owner(
    tag: str, value: float | str, answer: tuple[State, str], policy: Policy
) -> None:
    for route in get_args(Route):
        assert check_override(tag, value, route, policy, (), "lasting", None, principal="owner") == answer


def test_the_two_rates_are_the_owners_alone(policy: Policy) -> None:
    for tag, sentence in OWNERS_ALONE.items():
        assert check_override(tag, 0.10, "mature-growth", policy, ["filing"], "lasting", None) == (
            "refused-locked",
            sentence,
        )
        assert check_input(tag, 0.10, "mature-growth", policy) == ("refused-locked", sentence)
    assert LOCKED["required_return"] == "r is a locked input: the hurdle rate"
```

  In `tests/policy/test_settings.py`: the two ranges of `check` are the two constants (a policy
  at each end passes, one step past each end raises the sentence as today).
  In `tests/web/test_sensitivity_api.py`: an axis of `rate.required_return` answers 400 with
  "the hurdle rate is the owner's alone".
  In `tests/test_method_doc.py:120`: `len(get_args(OverrideTag)) == 27`, and the section's
  sentence reads "twenty-seven". In `tests/test_playbook.py`: the table names the twenty-seven
  tags of `TAGS`; its counts read "Twenty-four of the table's twenty-seven inputs take an
  agent's override; the moat class is set by `moat_set`, and the hurdle rate and the terminal
  growth are the owner's alone". `tests/web/test_methodology.py:741` keeps "twenty-four".

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/engine/test_rates.py tests/engine/test_overrides.py tests/policy/test_settings.py`
Expected: FAIL, `fairband.engine.rates` is not a module.

- [ ] **Step 3: The limits and the tags.** Add the two constants to `fairband.policy` and read
  them in `settings.check`, its two sentences unchanged. In `overrides.py` add the tags to the
  six tables. `check_input` answers `("refused-locked", OWNERS_ALONE[tag])` for a rate tag
  unless `principal` is `"owner"`, after the `LOCKED` rule; `check_override` passes its
  `principal` on. `_unit_refusal` reads a rate's range from `RATE_RANGES`, never from
  `policy.override_ranges`. `current_reading` gives `None` for a rate tag: the setting is the
  policy's, and `rates.setting_of` gives it.

- [ ] **Step 4: The engine under a rate.** Write `rates.py`. In `value_company`, after the
  guard on the deciles and once `refuse` is defined: `rated = under_rates(policy, judged)`;
  where `rated.required_return > rated.terminal_growth` does not hold, `return
  refuse(RATES_PAIR)`. The one other change: `local` is `in_currency(rated,
  inputs.inflation_differential)`. `_valued` and `_refuse` keep the policy in force, so a
  result keeps its version and its settings hash. The first assertion stays on the policy in
  force. In `review_company` a rate's `old` is `setting_of(policy, o.tag)`.

- [ ] **Step 5: The documents.** `docs/method.md`: 14.2 gains the two rows and the sentence
  "The two rates are the owner's alone: an agent's override of either is refused
  `refused-locked`, and a sensitivity reading takes neither on an axis."; 14.2's locked list
  keeps `required_return` and `terminal_growth`; 14.5's order names the two after `phase`, and
  states ruling 1 in one sentence; 4.1 gains "A company may have its own hurdle rate or terminal
  growth, the owner's override of `rate.required_return` or `rate.terminal_growth` (14.2). The
  review runs the company as if the setting were that figure, restated into its reporting
  currency as the setting is (7). The mechanical value reads the setting."; the row of 11
  gains the two tags. The Methodology page's text that the two rates take no override reads:
  "The hurdle rate and the terminal growth take no override of an agent. You may give one
  company its own on its Valuation tab." The playbook's table gains the two rows, each marked
  "the owner's alone: an agent's override is refused".

- [ ] **Step 6: Run the full check.** Expected: PASS, and `git diff --stat tests/fixtures/golden`
  is empty.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "Give a company its own hurdle rate and terminal growth as two override tags of the owner alone, which the engine puts in the setting's place for that company's review."
```

---

### Task 3: A reader of a stored result takes the result's rates

**Files:**
- Modify: `src/fairband/engine/rates.py`, `src/fairband/engine/route.py:469` (`reprice`),
  `src/fairband/web/research_api.py:268` (`_required_return`),
  `src/fairband/reports/tables.py:338` (`_hurdle`), `docs/method.md` (4.1)
- Test: `tests/engine/test_rates.py`, `tests/engine/test_route.py`,
  `tests/web/test_price_needs_api.py`, `tests/reports/test_tables.py`,
  `tests/refresh/test_held.py`

**Interfaces:**
- Consumes: `under_rates`, the JUDGMENT entries named by the two tags (Task 2).
- Produces, in `fairband.engine.rates`:

```python
def policy_of(result: ValuationResult, policy: Policy) -> Policy:
    """``policy`` with each rate ``result`` was valued under, its JUDGMENT entries named by the
    two tags, in the setting's place; ``policy`` itself for a result that holds neither."""

def required_return_of(result: ValuationResult) -> float | None:
    """The hurdle rate ``result``'s route read, in its reporting currency: its RULE entry
    ``required_return``, or its JUDGMENT entry ``rate.required_return`` restated by the
    result's inflation differential; ``None`` for a result that cites neither."""
```

- [ ] **Step 1: Write the failing tests**

In `tests/engine/test_rates.py`, on the six fixture companies and `fx_inputs`, for each rate of
`RATES`, in the manner of the reprice tests of `tests/engine/test_route.py` (the fresh result at
a price is built as they build it):

```python
def test_a_reprice_under_an_owners_rate_is_the_fresh_result_at_that_price(...) -> None:
    judged = {tag: OWNER(tag, value)}
    held = value_company(inputs, deciles, policy, TODAY, judged)
    moved = reprice(held, price, inputs.price_date, policy)
    fresh = value_company(at_price(inputs, price), deciles, policy, TODAY, judged)
    assert moved.intermediates == fresh.intermediates
    assert (moved.value, moved.designation, moved.flags) == (fresh.value, fresh.designation, fresh.flags)


def test_the_hurdle_rate_a_result_read(policy: Policy, deciles: Deciles) -> None:
    own = {"rate.required_return": OWNER("rate.required_return", 0.10)}
    usd, sek = mature_growth_inputs(), fx_inputs()
    assert required_return_of(value_company(usd, deciles, policy, TODAY)) == policy.required_return
    assert required_return_of(value_company(usd, deciles, policy, TODAY, own)) == 0.10
    restated = in_currency(replace(policy, required_return=0.10), SEK_DIFFERENTIAL).required_return
    assert required_return_of(value_company(sek, deciles, policy, TODAY, own)) == restated
```

  In `tests/web/test_price_needs_api.py`: a company whose review holds an own hurdle rate reads
  the sentence `price_needs` gives at that rate, built by the test from the review's result and
  `required_return_of`.
  In `tests/reports/test_tables.py`: with an applied owner's `rate.required_return` of 0.10 in
  the store, the returns table's hurdle rate row reads 10.0% in each column; for a company in
  another currency it reads the rate restated by the latest snapshot's differential; with the
  override dropped it reads the setting again.
  In `tests/refresh/test_held.py`, in the manner of its tests of a carried review: a held review
  made under an own hurdle rate, carried onto a repriced snapshot, holds the intermediates of a
  fresh review at that price (the design's section 8, "The readers of 5.5").

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/engine/test_rates.py tests/reports/test_tables.py tests/web/test_price_needs_api.py tests/refresh/test_held.py`
Expected: FAIL, `policy_of` is not defined.

- [ ] **Step 3: Write the two readers and use them.** `reprice` begins with
  `policy = policy_of(result, policy)`: every `*_at_price` function, `long_runway` and the
  restatement then read the result's rates. `research_api._required_return` returns
  `required_return_of(result)`. `tables._hurdle` reads the company's applied
  `rate.required_return` (`store.overrides.applied_overrides`) in the policy's place where one
  stands, then restates as today. `docs/method.md` 4.1 gains: "A reader that rebuilds figures
  from a stored result takes the two rates from the result. The hurdle rate row of the returns
  table shows the rate in force for the company."

- [ ] **Step 4: Search for a reader this plan missed.** Run
  `grep -rn "required_return\|terminal_growth" src/fairband --include=*.py` and read each line
  outside `policy/`, `engine/secondary.py` and `store/secondary.py` (the secondary valuation
  keeps the settings' rates: the design's section 3). Each line either runs inside
  `value_company` or `reprice`, or is one of the three readers above. Name any other in the
  commit message and give it the result's rates, with a test.

- [ ] **Step 5: Run the full check.** Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "Read the two rates from the stored result in a reprice, in what the price needs and in the returns table's hurdle rate row."
```

---

### Task 4: The steps of a mature result

**Files:**
- Create: `src/fairband/engine/steps.py`
- Modify: `src/fairband/engine/mature_growth.py:129-146` (`_Year` and `_years` become `Year` and
  `year_by_year`; `years` is a local name in the module), `src/fairband/engine/route_mature_growth.py:594` (`_rebuilt` becomes `rebuilt`)
- Test: `tests/engine/test_steps.py` (new)

**Interfaces:**
- Consumes: `policy_of` (Task 3); `mature_growth.growth_rates`, `charge_growth`,
  `return_by_year`, `earnings_by_year`, `cash_to_equity`, `terminal_multiple`,
  `value_at_belief`, `year_by_year`; `route_mature_growth.rebuilt`; `route_steps.charge_for`.
- Produces, in `fairband.engine.steps`:

```python
Source = Literal["first", "analysts", "stand-in", "fade", "long-term", "terminal"]

@dataclass(frozen=True)
class StepYear:
    year: int
    growth: float | None        # the earnings growth into the year; None in year 1
    growth_source: Source       # "stand-in": the long-term growth stands in for a missing step
    earnings: float
    paid_growth: float          # the growth the year pays for: the next year's revenue growth
    paid_source: Source         # "stand-in": the earnings growth stands in for a revenue step
    return_on_capital: float | None  # None: an infinite return, which charges nothing
    kept: float                 # the share of the earnings kept; 0 with the charge off
    cash: float
    value_today: float

@dataclass(frozen=True)
class Steps:
    route: Literal["mature-growth", "mature-stable"]
    currency: str
    fx_rate: float              # units of the currency per USD; 1.0 for a USD row
    hurdle_rate: float          # in the reporting currency, the result's own
    terminal_growth: float
    year1: dict[str, float | bool | None]
    long_term_growth: float
    fade_years: int
    hold_years: int
    runway: int
    moat: Moat
    runway_return: float | None
    terminal_return: float
    charge_off: bool
    years: tuple[StepYear, ...]
    terminal_multiple: float
    terminal_value: float       # the earnings of the last year × the multiple
    terminal_today: float
    years_today: float
    total: float                # value_at_belief on the same path and charge
    diluted_shares: float
    committed_shares: float
    outside: float              # a share, in the reporting currency
    value_in_currency: float
    value: float                # in USD: the result's value a share
    no_growth_value: float | None  # Mature Stable alone: earnings ÷ the hurdle rate, a share

def mature_steps(result: ValuationResult, policy: Policy) -> Steps | None:
    """The steps of a valued Mature Growth or Mature Stable ``result`` under ``policy``, the
    policy in force; ``None`` for a result with no value or of another route."""
```

  `year1` holds, on Mature Growth: `ntm_eps` (the analysts' figure, `anchor.ntm_eps_raw`),
  `stock_pay` (`anchor.sbc_adjustment_per_share`), `one_time` (`ntm_nri`, nil without one),
  `guided` (the JUDGMENT entry `earnings.ntm`'s value, `None` without one), `cycle_gap` (nil
  without one), `earnings` (`ntm_net_income`). On Mature Stable: `net_income` (the DATA entry
  `net_income_ttm`), `one_time` (`nri_gap`, nil without one), `after_one_time` (`e_trailing`),
  `margin_scaled`, `ttm_margin`, `median_margin`, `after_margin` (`e_normalized` plus the cycle
  gap × the diluted shares), `cycle_gap`, `earnings` (`e_normalized`).

- [ ] **Step 1: Write the failing tests**

```python
CASES: list[tuple[str, Callable[[], CompanyInputs], list[Override]]] = [
    ("mechanical", mature_growth_inputs, []),
    ("mechanical", mature_stable_inputs, []),
    ("overrides", mature_growth_inputs, [OWNER("growth.belief", 0.06), OWNER("return.runway", 0.20, 2),
        OWNER("shares.committed", 5e6, 3), OWNER("value.outside", 1.5, 4), OWNER("earnings.cycle_gap", 0.4, 5)]),
    ("overrides", mature_stable_inputs, [OWNER("earnings.nri_gap", 0.3), OWNER("earnings.cycle_gap", 0.2, 2)]),
    ("own rates", mature_growth_inputs, [OWNER("rate.required_return", 0.10), OWNER("rate.terminal_growth", 0.02, 2)]),
    ("own rates", mature_stable_inputs, [OWNER("rate.required_return", 0.10)]),
    ("guided", mature_growth_inputs, [OWNER("earnings.ntm", 12.0)]),
    ("foreign", fx_inputs, []),
    ("foreign, own rate", fx_inputs, [OWNER("rate.required_return", 0.10)]),
]


@pytest.mark.parametrize("name,build,overrides", CASES)
def test_the_last_step_is_the_value_a_share(name, build, overrides, policy, deciles) -> None:
    inputs = build()
    mechanical = value_company(inputs, deciles, policy, TODAY)
    result = review_company(inputs, deciles, policy, TODAY, overrides, mechanical).result
    steps = mature_steps(result, policy)
    assert steps is not None and steps.value == result.value
    shares = steps.diluted_shares + steps.committed_shares
    assert steps.value_in_currency == steps.total / shares + steps.outside
    assert steps.years_today + steps.terminal_today == pytest.approx(steps.total, rel=1e-12)
    assert steps.years_today == pytest.approx(sum(y.value_today for y in steps.years), rel=1e-12)
    assert steps.years[0].earnings == steps.year1["earnings"]
    for before, y in zip(steps.years, steps.years[1:]):
        assert y.earnings == pytest.approx(before.earnings * (1 + y.growth), rel=1e-12)
    for y in steps.years:
        assert y.cash == pytest.approx(y.earnings * (1 - y.kept), rel=1e-12)
        assert y.value_today == pytest.approx(y.cash / (1 + steps.hurdle_rate) ** y.year, rel=1e-12)
```

  One test for each case of 5.10, each on a company the test builds from the fixtures in the
  manner of `tests/engine/test_mature_growth.py` and `test_route.py`, which already build them:
  the charge off (`charge_off` is true, `kept` is 0 in years 1 to N − 1 and above 0 in year N,
  and the last step is the value); a return that is one figure in every year (every
  `return_on_capital` equal to `terminal_return`); a missing analysts' step (year 2 or 3 has
  `growth_source == "stand-in"` and its growth is the long-term growth); a missing revenue step
  (`paid_source == "stand-in"` and `paid_growth` is the earnings growth of that year); a year
  that pays out less than nothing (`kept > 1` and `cash < 0`); the fade (years 4 to 3 +
  `fade_years` read `"fade"`, the later years `"long-term"`); the last year
  (`paid_source == "terminal"`, `paid_growth == terminal_growth`); Mature Stable (every year
  after the first reads `"terminal"`, `hold_years == 0`, `no_growth_value` is the result's
  `epv`); and `mature_steps` is `None` for a refused result and for a result of each other
  route.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/engine/test_steps.py`
Expected: FAIL, `fairband.engine.steps` is not a module.

- [ ] **Step 3: Write `mature_steps`.** The policy is `policy_of(result, policy)` restated by
  the result's `inflation_differential` (nil for a USD row). The path and the charge are
  `rebuilt(im, local)` on Mature Growth, and on Mature Stable
  `GrowthPath(e_normalized, (g_t, g_t), g_t, runway)` with
  `charge_for(runway_return.value, terminal_roic, charge_off, local, 0)`. The years come from
  `mature_growth.year_by_year`; `total` is `value_at_belief` on the same path and charge, so the last
  step is the engine's own sum; `value` is `value_in_currency / fx_rate`. The module holds no
  formula of its own beyond the per-year lines the tests state.

- [ ] **Step 4: Run the full check.** Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "Give the steps of a valued Mature Growth or Mature Stable result, each year's figures and the totals, with the last step equal to the value a share."
```

---

### Task 5: The system's drop of a rate, the recompute for every caller, and an agent beside the owner

**Files:**
- Modify: `src/fairband/refresh/reviews.py` (`_follow`, new `drop_failed_rates`),
  `src/fairband/web/reviews_api.py` (`recompute` leaves the closure; `delete_override`),
  `docs/method.md` (14.6)
- Test: `tests/refresh/test_reviews_follow.py`, `tests/web/test_reviews_api.py`

**Interfaces:**
- Consumes: `RATES_PAIR`, `pair_holds`, `OWNERS_ALONE`.
- Produces, in `fairband.refresh.reviews`:

```python
def drop_failed_rates(
    conn: sqlite3.Connection, rows: Sequence[OverrideRow], policy: Policy,
    snapshot_id: int, clock: Callable[[], datetime],
) -> list[tuple[OverrideRow, str]]:
    """Drop, by the system, each applied rate override among ``rows`` where the pair in force
    under ``policy`` does not hold, each with its ledger row and the reason ``RATES_PAIR``."""
```

- Produces, in `fairband.web.reviews_api`, the closure `recompute` as a function of the module:

```python
def recompute_review(
    conn: sqlite3.Connection, symbol: str, snapshot: SnapshotRow, current: Policy,
    tax: TaxTable, clock: Callable[[], datetime],
) -> tuple[int | None, _Dropped]: ...
```

- [ ] **Step 1: Write the failing tests**

In `tests/refresh/test_reviews_follow.py`, in the manner of its tests of the route's drop: a company
with an applied owner's `rate.required_return` of 0.045 (stored with `insert_override` and
`store.ledger.OWNER`) is followed under a policy whose terminal growth is 0.05. The override's
state is `dropped`, its `drop_reason` is `RATES_PAIR`, the ledger holds a row
`override-drop` of the system with the summary "rate.required_return dropped: the hurdle rate
must be above the terminal growth", and the review written holds no rate. A company with both
rates of its own, 0.045 and 0.01, keeps both under the same policy. And, for the lifetime
rule of 5.4: an owner's period-tied `shares.diluted` drops at a newer trailing period with "a
newer period is on file than the one the override corrected", and an owner's lasting
`earnings.ntm`, which cites no guidance record, stays when the base year moves on.

In `tests/web/test_reviews_api.py`, with a helper that stores an applied owner's override
through the store:

```python
def test_an_agent_replaces_an_owners_input(client: TestClient, db_path: Path) -> None:
    owners = _owners_override(db_path, "AAPL", "growth.belief", 0.06)
    written = _post(client, BELIEF_8)
    by_id = {o["id"]: o for o in _overrides(client)}
    assert by_id[owners]["state"] == "dropped"
    assert by_id[owners]["dropReason"] == f"replaced by override {written['override']['id']}"
    assert by_id[owners]["principal"] == "owner" and by_id[owners]["reason"] == ""


def test_an_agent_may_drop_an_owners_input_and_not_a_rate(client: TestClient, db_path: Path) -> None:
    belief = _owners_override(db_path, "AAPL", "growth.belief", 0.06)
    rate = _owners_override(db_path, "AAPL", "rate.required_return", 0.10)
    assert _drop(client, belief).status_code == 200
    refused = _drop(client, rate)
    assert (refused.status_code, refused.json()["detail"]) == (403, "the hurdle rate is the owner's alone")


def test_an_agents_rate_is_stored_refused(client: TestClient) -> None:
    body = BELIEF_8 | {"tag": "rate.required_return", "new": 0.10}
    r = client.post("/api/companies/AAPL/overrides", json=body, headers=AGENT)
    assert (r.status_code, r.json()["detail"]) == (400, "the hurdle rate is the owner's alone")
    assert r.json()["override"]["state"] == "refused-locked"
```

  And: a recompute on a company whose stored rate no longer passes the pair drops it and
  answers it in `dropped` with `RATES_PAIR`. `test_the_owner_neither_adds_nor_drops_an_override`
  stays as it is.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/refresh/test_reviews_follow.py tests/web/test_reviews_api.py`
Expected: FAIL, `drop_failed_rates` is not defined.

- [ ] **Step 3: Write the drop and use it.** `_follow` runs it on the overrides left after the
  route's drop and before the own tests. `recompute_review` is `recompute`'s body with `tax`
  and `clock` as parameters, and runs it after the route's drop; its three callers pass the
  two. `delete_override` answers 403 with `OWNERS_ALONE[found.tag]` for a rate tag, after the
  404 and the 409. `docs/method.md` 14.6 gains: "The system drops a company's own rate where the
  terminal growth in force is no longer below the hurdle rate in force, with the reason "the
  hurdle rate must be above the terminal growth". An agent may replace or drop an owner's
  override of an input, and neither of the two rates."

- [ ] **Step 4: Run the full check.** Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "Drop a company's own rate by the system when its pair no longer holds, refuse an agent's drop of a rate, and make the review's recompute a function every route can call."
```

---

### Task 6: The calculation, the read and the trial

**Files:**
- Create: `src/fairband/web/valuation_words.py`, `src/fairband/web/valuation.py`,
  `src/fairband/web/valuation_api.py`
- Modify: `src/fairband/web/app.py:715-719` (register the routes)
- Test: `tests/web/test_valuation_words.py`, `tests/web/test_valuation_api.py` (both new)

**Interfaces:**
- Consumes: `check_override(..., principal="owner")`, `owner_lifetime`, `pair_holds`,
  `setting_of`, `mature_steps`, `review_company`, `current_reading`;
  `reviews_api.snapshot_of`, `require_current`, `built_inputs`, `judged_route`;
  `refresh.reviews.engine_overrides`; `levels.standing_for`.
- Produces, in `fairband.web.valuation_words`:

```python
ROWS: tuple[tuple[str, str], ...]   # (tag, group) in the page's order; "moat" stands for the class
NAMES: dict[str, str]               # the design's table of 6.2, by tag
LINES: dict[str, str]
RARE: frozenset[str] = frozenset({"earnings.nri_gap", "earnings.sbc", "earnings.sbc_basis"})
PAIR = "The hurdle rate stays above the terminal growth"

def name_of(tag: str, route: Route | None) -> str:
    """The input's plain name on ``route``: `path.step_2` and `path.step_3` read "Earnings
    growth, year 2" and "year 3" on Mature Growth and "Revenue growth, year 2" and "year 3" on
    every other route; a tag with no name reads as itself."""

def in_plain_names(message: str, route: Route | None) -> str:
    """A rule's sentence with each tag in it replaced by its plain name: "Long-term growth
    takes −20% to 60%", "the Mature Stable route does not read Long-term growth"."""
```

- Produces, in `fairband.web.valuation`:

```python
@dataclass(frozen=True)
class SetItem:
    tag: str
    value: object               # judged by the rules: a number, a word, or what the body held
    reason: str = ""

@dataclass(frozen=True)
class Changes:
    moat: Moat | None = None
    sets: tuple[SetItem, ...] = ()
    resets: tuple[str, ...] = ()

@dataclass(frozen=True)
class Calculation:
    snapshot: SnapshotRow
    policy: Policy
    route: Route | None                       # the route in force, None for an unclassified row
    mechanical: ValuationResult               # under the class in force
    review: Review
    in_force: Mapping[str, Override]          # the overrides the review ran on, by tag
    stored: Mapping[str, OverrideRow]         # the store's applied rows among them, by tag
    refused: tuple[tuple[str, str], ...]      # (tag, the sentence in plain names)
    left_out: tuple[str, ...]                 # tags the route in force does not read
    moat: Moat | None                         # the class in force
    moat_changed: bool

def calculate(
    conn: sqlite3.Connection, symbol: str, changes: Changes, policy: Policy,
    tax: TaxTable, now: datetime,
) -> Calculation:
    """The design's 5.7 "The calculation" for ``symbol``, a main ticker, under ``policy``, the
    effective one. It writes nothing. Its 404 and 409s are the ones of step 1."""

def answer_json(conn: sqlite3.Connection, found: Calculation, today: date) -> dict[str, Any]:
    """The design's 5.8, in the shape below."""
```

- The answer, the same for the three routes (keys camelCase, a date as ISO text):

```
{ "symbol", "dataDate", "quote",
  "snapshot": { "id", "price", "priceDate", "currency", "fxRate" },
  "stage":    { "classified", "inForce", "route", "routeName" },
  "moat":     { "class", "source", "actor", "judgedOn", "reason", "changed" },
  "inputs":   [ { "tag", "name", "line", "group", "rare", "unit", "words", "range",
                  "fairband", "inForce", "override", "unsaved", "follows" } ],
  "value":    { "reviewed", "refusal", "mechanical", "mechanicalRefusal",
                "levels": { "buy", "fairLow", "fairHigh", "trim" }, "priceToValue", "designation" },
  "bridge":   [ { "tag", "name", "old", "new", "unit", "delta", "refusal",
                  "principal", "actor", "reason", "overrideId" } ],
  "steps":    null or the Steps record, its `years` a list,
  "flags":    [ { "code", "word", "sentence" } ],
  "held":     null or { "value", "madeAt", "same" },
  "ended":    [ { "tag", "name", "value", "unit", "reason", "at" } ],
  "refused":  [ { "tag", "name", "sentence" } ],
  "leftOut":  [ { "tag", "name" } ] }
```

  `inputs` holds the Stage row, the Moat class row (tag `moat`, its `words` the three classes,
  `fairband` null), the two rates, then the route's inputs in the order of `ROWS`. `unit` is the
  input's unit in the reporting currency (`unit_in`). `range` is `{low, high, lowOpen}` in that
  currency, `high` null for no bound, null for a word input. `override` is
  `{id, principal, actor, at, reason, lifetime}` of the store's applied row, null without one
  and for an unsaved change. `unsaved` is true where a `set` of this call is in force. `follows`
  is true where no override is in force on the input, `inForce` is not `fairband`, and a rate
  override is in force. `fairband` is `current_reading` on the mechanical result; for an input
  the mechanical route does not read, after a stage change, it is the reading on the engine's
  result under the `phase` override alone; for a rate it is the setting. `inForce` is the
  override's value where one is in force, else the reading on the calculation's result. `held.value` is the company's current review's value
  (`latest_review`), `held.madeAt` the held row's `made_at`, and `held.same` whether the
  calculation's reviewed value is that value to the cent, two missing values being the same.
  `ended` is the held row's `dropped`, each with its override's value and unit. `steps` is
  `mature_steps(review.result, policy)`.

- [ ] **Step 1: Write the failing tests**

`tests/web/test_valuation_words.py`: every tag of `TAGS` but `moat.class` has a name and a
line, each equal to the design's table (the test holds the table as a literal); `ROWS` holds
each of those tags once and `"moat"` once, with the Stage first; `name_of("path.step_2",
"mature-growth") == "Earnings growth, year 2"` and `"Revenue growth, year 2"` on
`"revenue-growth"` and `"decline"`; `in_plain_names("growth.belief takes −20% to 60%",
"mature-growth") == "Long-term growth takes −20% to 60%"`; `in_plain_names("the Mature Stable
route does not read growth.belief", "mature-stable")` names "Long-term growth"; a sentence with
no tag comes back as it is.

`tests/web/test_valuation_api.py`, on the fixtures of `tests/web/test_reviews_api.py`
(`client`, `db_path`, `AGENT`, and its `stored_inputs` fixture, moved to
`tests/support/web_app.py` so both files use it):

```python
def _read(client: TestClient, symbol: str = "AAPL") -> Any:
    r = client.get(f"/api/companies/{symbol}/page/valuation")
    assert r.status_code == 200, r.text
    return r.json()


def _trial(client: TestClient, body: dict[str, Any], symbol: str = "AAPL") -> Any:
    r = client.post(f"/api/companies/{symbol}/valuation/trial", json=body, headers=HEADER)
    assert r.status_code == 200, r.text
    return r.json()


def test_the_read_is_a_trial_with_no_change(client: TestClient) -> None:
    assert _read(client) == _trial(client, {})


TWO = [
    {"tag": "rate.required_return", "value": 0.10},
    {"tag": "growth.belief", "value": 0.06, "reason": "Capex guide"},
]


def test_a_trial_moves_the_value_and_writes_nothing(
    client: TestClient, db_path: Path, policy: Policy
) -> None:
    before = _dump(db_path)  # every row of overrides, reviews, held_reviews, snapshots, ledger
    shown = _trial(client, {"set": TWO})
    assert _dump(db_path) == before
    assert shown["value"]["mechanical"] == _read(client)["value"]["mechanical"]
    assert shown["value"]["reviewed"] != shown["value"]["mechanical"]
    assert [line["name"] for line in shown["bridge"]] == ["Hurdle rate", "Long-term growth"]
    assert all(line["principal"] == "owner" for line in shown["bridge"])
    by_tag = {i["tag"]: i for i in shown["inputs"]}
    assert by_tag["rate.required_return"]["fairband"] == policy.required_return
    assert by_tag["rate.required_return"]["inForce"] == 0.10
    assert by_tag["growth.belief"]["unsaved"] is True and by_tag["growth.belief"]["override"] is None
    assert shown["steps"]["value"] == shown["value"]["reviewed"]


def test_a_refused_value_is_named_and_left_out(client: TestClient) -> None:
    shown = _trial(client, {"set": [{"tag": "growth.belief", "value": 0.61}]})
    assert shown["refused"] == [{"tag": "growth.belief", "name": "Long-term growth",
                                 "sentence": "Long-term growth takes −20% to 60%"}]
    assert shown["value"] == _read(client)["value"]
```

  And one test for each of these, on the same fixtures:
  - the engine agrees: the reviewed value of the first trial above is
    `review_company` on `stored_inputs["AAPL"]` under the two owner's overrides;
  - a typed pair that fails (`rate.required_return` 0.04 with `rate.terminal_growth` 0.05):
    both are refused with "The hurdle rate stays above the terminal growth" and left out;
  - a stage change: `{"set": [{"tag": "phase", "value": "Mature Stable"}]}` on a company with
    an applied `growth.belief` lists Mature Stable's inputs, `stage.inForce` is "Mature
    Stable", `leftOut` names "Long-term growth", and the value is the engine's under the
    `phase` override alone;
  - a reset: an applied agent's override named in `reset` is out of the calculation, its row
    reads `override: null`, and the store still holds it applied; a reset of an input with no
    override changes nothing;
  - a changed moat class: `{"moat": "Narrow"}` gives `moat.changed` true, a mechanical value
    equal to the engine's on the inputs with the class Narrow, and levels on that class's
    margin of safety;
  - the row that follows: under an own hurdle rate above the runway return's floor case built
    as `tests/engine/test_roic.py` builds a floored return, `return.runway` reads
    `follows: true`, `override: null`, `inForce != fairband`;
  - Review Focus 4: HGCO's read (a refusal's row after a `phase` change to a route that
    refuses), AAL's read (refused) and a Start-up company's read each answer 200 with
    `value.reviewed` null, `value.refusal` the sentence, `steps` null; an unclassified company
    lists the Stage row alone with the two rates' rows absent;
  - Review Focus 5: a `value` of `true`, `null`, `[1]` and `"abc"` for `growth.belief` is that
    input's refusal, "Long-term growth takes −20% to 60%", with 200; the same tag twice in
    `set`, or in `set` and `reset`, answers 400;
  - the 404 for a symbol with no snapshot and the two 409s of `require_current` and
    `built_inputs`, each with its sentence;
  - a linked ticker's read is its company's (in the manner of `tests/web/test_share_classes.py`);
  - a company in another currency: its money inputs carry the currency's unit and range, and
    `snapshot.fxRate` and `steps.fxRate` are the snapshot's rate;
  - `held`: `null` for a company with no review; after an agent's override, `same` is true and
    `value` is the review's; `ended` names an override the system dropped since.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_valuation_words.py tests/web/test_valuation_api.py`
Expected: FAIL, the modules do not exist.

- [ ] **Step 3: Write `valuation_words.py`**: the design's table of 6.2 as two dictionaries,
  `ROWS` in the order of ruling 5 (Company: `phase`, `moat`; Rates: the two; Earnings:
  `earnings.ntm`, `earnings.ntm_nri`, `earnings.cycle_gap`, then the three of `RARE`;
  Revenue: `revenue.ntm`; Growth: `path.step_2`, `path.step_3`, `revenue.step_2`,
  `revenue.step_3`, `path.hold`, `growth.belief`, `decline.rate`; Margin and capital:
  `margin.target`, `capital.sales_to_capital`; Return: `return.runway`; Balance sheet: the
  three; Shares and value outside the business: the three), and the two functions. The group's
  title of the Earnings rows is "Earnings, next twelve months" on Mature Growth, "Earnings" on
  Mature Stable; of `revenue.ntm`, "Revenue, next twelve months".

- [ ] **Step 4: Write `calculate`**, in the design's four steps:
  1. `snapshot_of`, `require_current`, `built_inputs`.
  2. With a class other than the one in force: the inputs with `moat_class` that class,
     `moat_judged` true and the entry cited to the owner as of today, and `mechanical` is
     `value_company` on them; else `mechanical` is the snapshot's result.
  3. The overrides: `engine_overrides` of the store's applied rows, less the resets; each
     `set` judged by `check_override(tag, value, route, policy, (), owner_lifetime(tag), None,
     fx_rate=, currency=, principal="owner")` on the route in force (`judged_route`, with the
     `phase` of this call's `set` where it holds one) and, where it passes, put in the place of
     the one on its tag as an `Override` with no id, the owner as its principal and `now` as its
     time. A set that does not pass goes to `refused` with `in_plain_names`; but a set of an
     input of `TAGS` that the route in force does not read is not judged: it goes to
     `left_out`. Then the pair: where `pair_holds` fails, each rate this call set leaves and is
     refused with `PAIR`. Then the store's overrides the route in force does not read leave
     and go to `left_out` too.
  4. `review_company(inputs, deciles, policy, now.date(), overrides, mechanical)`.

- [ ] **Step 5: Write `answer_json` and the two routes.** `page_valuation` reads the page's
  ticker's quote as the other tabs do (`company_api._quote`, `page_fmp.head_quote`) and the
  company through `company_of`. The trial's body is a Pydantic model whose `set[].value` is
  `Any`, so the rules, not the parser, refuse a wrong value; a tag set twice, or set and reset,
  is a 400 "one value for each input". Neither route checks a principal. Register
  `add_valuation_routes(app, conn_factory, policy, taxed, table, clock)` in `app.py` after the
  moat routes.

- [ ] **Step 6: Run the full check.** Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "Serve the Valuation tab's calculation: a read of the company as the store stands and a trial of the owner's changes that writes nothing."
```

---

### Task 7: Save

**Files:**
- Modify: `src/fairband/web/valuation_api.py`, `src/fairband/web/moat_api.py:124-168` (the
  class's write as a function), `docs/method.md` (14.6)
- Test: `tests/web/test_valuation_api.py`, `tests/web/test_moat_api.py`

**Interfaces:**
- Consumes: `calculate`, `answer_json`, `Changes` (Task 6); `recompute_review` (Task 5);
  `insert_override`, `drop_override`, `set_review`, `applied_overrides`;
  `fairband.engine.held.trailing_end_of`.
- Produces, in `fairband.web.moat_api`, what `put_moat` does between its checks and its answer:

```python
def write_class(
    conn: sqlite3.Connection, company: str, moat_class: Moat, writer: Writer,
    reason: str | None, evidence: list[dict[str, Any]] | None, at: datetime,
    latest: SnapshotRow, current: Policy, tax: TaxTable, table: MoatTable,
    clock: Callable[[], datetime], *, made: bool = True,
) -> int:
    """Set the class, write the ledger row resting on ``latest``, value the company again
    (``revalue_company`` with ``made``) and point the moat row at the new snapshot; its id."""
```

- Produces the route `PUT /api/companies/{symbol}/valuation`, body
  `{ "moat"?, "set": [...], "reset": [...], "snapshot": <id> }`, and the constants
  `OWNERS_SAVE = "saving a valuation is the owner's"`,
  `DATA_MOVED = "the data moved since the tab calculated"`, `RESET = "reset by the owner"`.
  Its answer is the tab's answer with one more key, `dropped`: `[{id, tag, name, reason}]`.

- [ ] **Step 1: Write the failing tests** in `tests/web/test_valuation_api.py`:

```python
def _save(client: TestClient, body: dict[str, Any], symbol: str = "AAPL", headers=HEADER) -> Any:
    return client.put(f"/api/companies/{symbol}/valuation", json=body, headers=headers)


def test_save_stores_the_changes_and_makes_the_review(client: TestClient, db_path: Path) -> None:
    shown = _trial(client, {"set": TWO})
    saved = _save(client, {"set": TWO, "snapshot": shown["snapshot"]["id"]})
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["value"]["reviewed"] == shown["value"]["reviewed"]
    assert body["held"]["value"] == shown["value"]["reviewed"] and body["held"]["same"] is True
    applied = [o for o in _overrides(client) if o["state"] == "applied"]
    assert {(o["tag"], o["principal"], o["actor"], o["lifetime"], o["evidence"]) for o in applied} == {
        ("rate.required_return", "owner", None, "lasting", []),
        ("growth.belief", "owner", None, "lasting", []),
    }
    assert {o["reason"] for o in applied} == {"", "Capex guide"}
    review = client.get("/api/companies/AAPL/reviews/latest").json()
    assert review["value"] == shown["value"]["reviewed"] and review["kind"] == "made"
    assert sorted(review["overrideIds"]) == sorted(o["id"] for o in applied)
    assert all(o["reviewId"] == review["id"] for o in applied)
    assert _read(client) == {k: v for k, v in body.items() if k != "dropped"}
```

  And one test for each of these:
  - the mechanical value: the latest snapshot's id and value are as before the Save;
  - the ledger: one `override` row of the owner for each set, with the summary
    "growth.belief applied: Capex guide" and "rate.required_return applied", each resting on
    the snapshot;
  - a period-tied input: a Save of `shares.diluted` stores `lifetime` "period-tied", `period`
    the snapshot's trailing period end, and `corrected_value` the engine's reading; `old` is
    that reading; a rate's `old` is the setting;
  - a replacement: a Save of an input an agent set drops the agent's override, "replaced by
    override <n>", with its ledger row;
  - a reset: `{"reset": ["growth.belief"]}` drops the applied override with the reason "reset
    by the owner" and its ledger row; with none left the review is of the mechanical value
    with an empty bridge, and the company holds it;
  - Save with no change: the review is made again on the snapshot, with the ledger row "review
    made again on snapshot <id>" of the owner; on a company with no value and no override it
    writes nothing and answers 200 (ruling 7);
  - a stage change with an input the old stage read: the system drops that input, the answer's
    `dropped` names it with "the Mature Stable route does not read the input"; a body that
    sets the stage to Mature Stable and `growth.belief` answers 400, "the Mature Stable route
    does not read Long-term growth", and stores nothing;
  - a moat change with one input, in the manner of `tests/web/test_moat_api.py`: a new
    snapshot whose class is the new one and whose value moved; the moat table's row is the
    owner's; the ledger holds the moat row; the new override rests on the new snapshot and its
    `old` is the reading on it; exactly one review of kind `made` is on the new snapshot, and
    the company holds it; while a refresh runs the call answers 409 "a refresh is running: set
    the class when it ends" and nothing is stored;
  - one transaction: a Save whose second set is refused answers 400 with
    `{"detail": <the first sentence>, "refused": [{tag, name, sentence}, …]}`, and the store's
    tables and the ledger are as before; the same for a Save with a moat change and a refused
    set, and for a failure forced after the moat step (a monkeypatched `insert_override` that
    raises): no new snapshot stands;
  - the 409 on the data: a body whose `snapshot` is not the latest snapshot's id answers 409
    "the data moved since the tab calculated" and stores nothing; a body with no `snapshot`
    is a 422;
  - an agent's call answers 403 "saving a valuation is the owner's"; the owner's `POST
    …/overrides` still answers 403 "an override is an agent's write";
  - a linked ticker's Save acts on its company;
  - a Start-up company: a Save of `revenue.ntm` stores the override, and the review the
    company holds has no value and the route's refusal (6.6);
  - Review Focus 5: a `value` of `true` or `"abc"` for a number is in `refused` with 400 and
    nothing is stored.

  In `tests/web/test_moat_api.py`: its tests pass unchanged after the refactor.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_valuation_api.py`
Expected: FAIL, 405 on `PUT`.

- [ ] **Step 3: Lift the class's write** into `write_class`; `put_moat` calls it with
  `made=True`. Run `uv run pytest -q tests/web/test_moat_api.py tests/web/test_moat_control.py`.
  Expected: PASS.

- [ ] **Step 4: Write Save**, the design's seven steps in one immediate transaction:
  1. 403 for an agent. `company_of`, `snapshot_of`; 409 `DATA_MOVED` where the latest
     snapshot's id is not the body's; `require_current`; `built_inputs`. With a changed class,
     409 `REFRESH_RUNNING` while a refresh runs.
  2. `calculate` with the body's changes; where its `refused` is not empty, 400 as the tests
     state. A set among its `left_out` is a refusal in Save too, with the route rule's
     sentence in plain names: the page sends none.
  3. With a changed class: `write_class(..., made=False)`; the latest snapshot is then the new
     one, and the applied overrides are read again.
  4. Each reset that has an applied override: `drop_override` with `RESET`, and the ledger row
     `override-drop`, "<tag> dropped: reset by the owner".
  5. Each set: `insert_override` with the engine's reading on the latest snapshot as `old`
     (the setting for a rate), the unit in the reporting currency, the reason or `""`, no
     evidence, `owner_lifetime`, the period and the corrected value of ruling 8 for a
     period-tied input, state `applied`; its ledger row; then the drop of an applied override
     on the same tag, "replaced by override <n>", with its row, as `post_override` does.
  6. `recompute_review`; `set_review` for each override of step 5. With no change at all,
     this step alone runs, with Review again's ledger row.
  7. The answer: `answer_json(calculate(conn, company, Changes(), …))` with `dropped`.
  `docs/method.md` 14.6 gains: "Save on the Valuation tab is the fourth act that makes a review:
  it stores the owner's changes as overrides, drops each override the owner reset ("reset by the
  owner") and runs the recompute. A change of the moat class in a Save is the owner's moat write
  (4.9), and the company is valued again before the overrides are stored."

- [ ] **Step 5: Run the full check.** Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "Save a valuation: store the owner's changes as overrides in one transaction, with the moat class's write first, and make the review the company holds."
```

---

### Task 8: An agent's report on a company with its own rate, and the playbook

**Files:**
- Modify: `src/fairband/reports/check.py:514` (`_cite_failure`),
  `playbook/fairband-research/SKILL.md`, `playbook/fairband-research/reference/tools.md`,
  `playbook/fairband-research/reference/citations.md`, `docs/method.md` (16)
- Test: `tests/reports/test_check.py`, `tests/test_playbook.py`

**Interfaces:**
- Consumes: the bridge's tags of the company's current review (`store.reviews.latest_review`).
- Produces: two constants in `reports/check.py`, `OWN_HURDLE = "the company has its own hurdle
  rate: cite the review's bridge line"` and `OWN_GROWTH = "the company has its own terminal
  growth: cite the review's bridge line"`.

- [ ] **Step 1: Write the failing tests.** In `tests/reports/test_check.py`, in the manner of
  its tests of a `kill:` cite outside its section: on a company whose current review's bridge
  holds a line `rate.required_return`, a part `{"cite": "9%", "ref": "policy:required_return"}`
  gives the finding `(UNRESOLVED, OWN_HURDLE)`; a part that cites
  `review:<id>/bridge/<n>/new` with "10%" passes; `policy:terminal_growth` passes on that
  company and fails with `OWN_GROWTH` on one whose review holds `rate.terminal_growth`; on a
  company with no review, and on one whose rate override was dropped and whose review was made
  again, both policy cites pass. In `tests/test_playbook.py`: `SKILL.md` holds each sentence of
  Step 3 below.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/reports/test_check.py tests/test_playbook.py`
Expected: FAIL, the policy cite passes.

- [ ] **Step 3: Write the check and the playbook.** `_cite_failure` refuses the two cites
  before it resolves the ref. `SKILL.md` gains, where it describes the overrides: "The owner may
  hold overrides too, with or without a reason. Each is the owner's judgment: keep it unless the
  research supports another figure. Where you replace or drop one, say so in a sentence of the
  report's Valuation section. The hurdle rate and the terminal growth are the owner's alone. On
  a company with its own rate, state the rate in force and that the owner set it, and cite the
  review's bridge line, never `policy:required_return` or `policy:terminal_growth`: the number
  check refuses those." `reference/tools.md` says the same of `overrides`, `override_add` and
  `override_drop` in a sentence each; `reference/citations.md` names the two refused cites.
  `docs/method.md` 16 gains the rule in one sentence.

- [ ] **Step 4: Run the full check.** Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "Refuse a report's policy cite of a rate the company has as its own, and tell the agents' playbook how to read and replace an owner's override."
```

---

### Task 9: The page: the tab, the Inputs panel and the Value panel

**Files:**
- Create: `src/fairband/web/static/company_valuation.js`, `tests/web/valuation.mjs`,
  `tests/web/test_company_valuation.py`, `tests/support/valuation_answers.py`
- Modify: `src/fairband/web/static/company.js:36` (`TABS`) and its head comment,
  `src/fairband/web/static/index.html` (the styles, and the script after
  `company_research_records.js`), `tests/web/test_company_page.py` (the tabs' row holds six),
  `tests/web/test_company_research_records.py` (an empty reason)

**Interfaces:**
- Consumes: the answer of Task 6 and Save's of Task 7; `FairbandPage.companyPage`
  (`panel`, `money`, `day`, `percent`, `redraw`, `draw`), `FairbandPage.inputFigure`,
  `Fairband.ValueBridge`, `Fairband.PrincipalChip`, `FairbandPage.onShow.company` (the page's
  reload).
- Produces, on `FairbandPage.companyPage`: `draw.valuation(answer, detail)`;
  `valuationInputs(shown, draft)`; `valuationValue(shown, draft, status)`;
  `valuationField(text, unit)`, which gives `{ value }`, `{ empty: true }` or `{ error: 'Enter a
  number.' }`; and `valuation`, the tab's state for the tests: `{ symbol, draft, shown, out,
  status, year, open }`. `draft` is `{ moat, sets: { <tag>: { text, value, reason } },
  resets: [<tag>] }`; `shown` is the newest answer drawn, the read's before any trial.

- [ ] **Step 1: Write `tests/support/valuation_answers.py`**: three answers in the shape of
  Task 6, synthetic, of an invented company in the manner of `tests/support/page_answers.py`:
  `MATURE` (Mature Growth, three overrides of an agent, a held review whose value differs,
  `ended` with one entry, a `follows` row), `REFUSED` (no value, `steps` null) and `EUROS` (a
  company in another currency). A test in `tests/web/test_valuation_api.py` holds that each has
  exactly the keys of the server's answer, so the two cannot drift.

- [ ] **Step 2: Write the failing tests.** `tests/web/test_company_valuation.py` reads the
  trees the builders return (`support.page.node`), and drives the tab through
  `tests/web/valuation.mjs`, built as `tests/web/moat.mjs` is: a stub React, a fetch the
  driver answers only when a step says so, and timers the driver advances.

  The driver's steps: `open` (the page draws the tab on an answer), `type` (`tag`, `text`),
  `blur` (`tag`), `enter` (`tag`), `choose` (`tag`, `value`), `wait` (`ms`), `press` (`what`:
  `save`, `discard`, `reset:<tag>`, `reason:<tag>`), `answer` (`status`, `body`: the oldest
  request out lands), `leave` (`symbol`: the page opens another company). After each step the
  trace holds the requests made (method, path, body), each row's field text, its "Set by"
  text and its sentence, the headline figure and its state's words, the line under the bridge,
  whether Save and Discard are off, and the sentence above the buttons.

  The trees:
  - the tabs' row holds six tabs, the last "Valuation", after Research;
  - `valuationInputs(MATURE, {})`: the groups in order with their titles in caption; each row
    its name, its line, Fairband's figure, a field with the figure in force, and the row's
    hover its tag; an overridden row has the accent class on its field, the chip of its author
    with the author, the day and the reason on its hover, and Reset; the moat row has no Reset; the `follows` row reads "follows the hurdle rate" and
    has neither the accent class nor Reset; the three rare rows stand behind the closed line
    "Three more corrections of the earnings", open where one of them holds an override or a
    draft; a share count reads in millions ("12,368M"); a ratio in percent to one decimal;
  - `EUROS`: a money input carries its currency's code;
  - above the rows, `ended`'s line: "Ended since the review was made: Revenue growth, year 2
    (15.0%), 12 Dec 2026: the input the override corrected changed.";
  - `leftOut`'s line: "Ends with the stage change: Long-term growth, Return on new capital.";
  - `valuationValue`: the headline figure with "saved", "on today's data, not saved" or "with
    your changes, not saved" by the three cases of 6.3; the four levels and Price ÷ value with
    its word; the bridge through `ValueBridge` with the plain names, a reason cut to its first
    sentence and 150 characters, "No reason given" for an empty one; the line "The Screen's
    Reviewed column: $337.38, made 26 Nov 2026." or "The Screen's Reviewed column is empty.";
    on `REFUSED`, the refusal's sentence in place of the figure and the levels;
  - an unclassified company's answer draws the Stage row alone and "Set the stage first.";
  - in `tests/web/test_company_research_records.py`, a test that pins what stands: a review's
    bridge line of the owner with an empty reason reaches `ValueBridge` with the principal
    `owner` and the reason `""`, for which the component prints "No reason given", and the
    Overrides panel's row has an empty reason cell;
  - `valuationField`: `("10", "ratio")` and `("10%", "ratio")` give 0.10; `("12,368",
    "shares")` gives 12,368,000,000; `("", …)` gives `{ empty: true }`; `"abc"`, `"1,5"` on a
    ratio and `"--3"` give the error (Review Focus 1).

  The driver's traces:
  - a change starts a trial on blur, on Enter, on a choice in a select, and 300 ms after the
    last key and not before; the body holds the whole draft; while it is out the figures stay
    with the class `is-waiting` and nothing else changes;
  - a changed row reads "Owner" and "not saved" in "Set by", with the link "Add a reason"
    and Reset;
  - a refusal in the answer shows its sentence under its row and keeps the typed text;
  - an empty field on a row with an override sends the tag in `reset`; Reset does the same;
    Reset on an unsaved row drops the draft's entry and sends nothing for it;
  - a field that returns to the store's figure in force is no change and is not sent;
  - "Add a reason" opens the field "Reason or source, optional"; its text goes in the `set`;
  - Review Focus 2: of two trials out, the answer of the first lands last and is not drawn;
    after `leave`, an answer for the first company is dropped and its draft is gone;
  - Review Focus 3: Save pressed while a trial is out sends its `PUT` after the trial lands,
    with that answer's snapshot id; a second press while the `PUT` is out sends nothing;
  - Save sends `{ moat?, set, reset, snapshot }` without the tags of `leftOut`; a 200 clears
    the draft, shows "Saved. The Screen's Reviewed column shows $266.16." and calls the page's
    reload once; where the company is in another currency, the draft held a moat change and
    the saved figure is not the one shown, it shows "Saved at today's exchange rate. The
    Screen's Reviewed column shows $1,507.85.";
  - a 400 shows the server's `detail` above the buttons in the caution colour and keeps the
    draft; a 409 "the data moved since the tab calculated" reads the tab again, keeps the
    draft, runs a trial and shows the sentence;
  - Discard clears the draft and draws the read's answer; Save is off with nothing unsaved and
    `held.same` true; Discard is off with nothing unsaved;
  - a failed read (404, 409) draws the server's sentence in the tab's place, as the page's
    `failure` does for every tab.

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_company_valuation.py tests/web/test_company_page.py`
Expected: FAIL, the tabs' row holds five tabs.

- [ ] **Step 4: Write the tab.** Add `['valuation', 'Valuation']` to `TABS`. The script holds
  the state above in a closure, keyed by the company's symbol: another symbol clears it
  (6.6). It posts with the header the page's writes carry (`X-Fairband-Request`). Each request
  takes a number, and only the newest answer is drawn. The layout and the classes follow the
  mockup's `template.html`, its `mk-` rules moved into `index.html`'s styles under
  `app-valuation__` names on the tokens' variables; two columns, one under 1,100 px with the
  Value panel first; the Value panel stays in view while the left column scrolls. The script
  holds no name of an input and no formula: it reads `name`, `line`, `group`, `unit`, `range`
  and `words` from the answer.

- [ ] **Step 5: Look at the tab in a headless browser**, on a scratch copy of the store with
  `--no-schedule` on a spare port, in both themes and with the scrollbars shown: GOOG, a
  Mature Stable company, a company in another currency and a refused one, at 1,440 px and at
  1,000 px. Compare with the mockup's pictures. Correct what differs and say what was
  corrected in the commit message.

- [ ] **Step 6: Run the full check.** Expected: PASS, `tests/web/test_design_tokens.py` among
  them.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "Add the Valuation tab to the company page: the inputs with Fairband's figure and the figure in force, a trial after each change, the value with its bridge, Save and Discard."
```

---

### Task 10: The page: the formulas panel and the Warnings panel

**Files:**
- Create: `src/fairband/web/static/company_valuation_steps.js`
- Modify: `src/fairband/web/static/company_valuation.js` (the two panels under the Inputs
  panel), `src/fairband/web/static/index.html` (the styles and the script),
  `tests/web/valuation.mjs` (the step `year`), `tests/support/valuation_answers.py` (a Mature
  Stable answer, `STABLE`, and one answer for each case below)
- Test: `tests/web/test_company_valuation_steps.py` (new)

**Interfaces:**
- Consumes: `answer.steps`, the Steps record of Task 4; `answer.flags`; the names of
  `answer.inputs`.
- Produces, on `FairbandPage.companyPage`: `valuationSteps(steps, year, open, pick)`, which
  returns the panel or null without steps, and `valuationWarnings(flags)`.

The words. A formula line is the label FORMULA and words; a numbers line is the label NUMBERS
or YEAR n, the company's numbers, " = " and the result in ink at weight 600. No symbol of the
method stands in any line (no r, g_T, K or N). Mature Growth's eight steps, their titles and
formulas are the mockup's `stepsPanel`, copied; these are the lines the mockup does not have:

| Where | When | The words |
|---|---|---|
| Step 1, formula | a stock-pay adjustment above 0 | "(NTM earnings a share − stock pay a share − one-time item − mid-cycle correction) × diluted shares" |
| Step 1, formula | `year1.guided` is a number | "(guided NTM earnings a share − mid-cycle correction) × diluted shares" |
| Step 2, year line | `growth_source` is `stand-in` | "5.3%, the long-term growth: the analysts give no growth for year 2" |
| Step 4, sentence | every year's return is one figure | "The return is 9.0% in every year." |
| Step 4, year line | the return is null | "No return applies: growth needs no new capital." |
| Step 5, sentence | `charge_off` | "The company keeps nothing in years 1 to 11: its new capital earned no usable return. Year 12 pays for the terminal growth." |
| Step 5, growth line | `paid_source` is `stand-in` | "8.0%, the earnings growth of year 3: the analysts give no usable revenue growth for it" |
| Step 5, after the cash line | the year's cash is below 0 | "The growth of year 5 costs more than year 4 earns. The owners pay the difference." |
| Step 8, a last line | the currency is not USD | FORMULA "value a share in US dollars = value a share ÷ exchange rate"; NUMBERS "€1,395.20 ÷ 0.9254 = $1,507.85" |

Mature Stable, the same panel on its own path:

1. "Earnings": FORMULA "trailing net income − one-time items a share × diluted shares"; where
   `margin_scaled`, a second pair, "× median margin ÷ trailing margin"; where the cycle gap is
   not nil, a third, "− mid-cycle correction × diluted shares". Each pair's NUMBERS line ends
   with that stage's figure.
2. "Earnings growth of each year": the sentence "Year 1 is the earnings as they are. Every
   later year grows at the terminal growth."
3. "Earnings of each year", as Mature Growth's step 3.
4. "Return on new capital of each year": the sentence "The return falls in a straight line
   from year 1 to the terminal return in year 15."; the terminal return's pair and the year's
   pair as Mature Growth's step 4.
5. to 8. Mature Growth's steps 5 to 8, the growth paid for being the terminal growth in every
   year. Step 8 gains: FORMULA "no-growth value a share = earnings ÷ hurdle rate ÷ shares",
   with its numbers.

- [ ] **Step 1: Write the failing tests.** On `MATURE`: eight steps with the mockup's titles in
  order; with year 4 picked each yearly line reads "YEAR 4" and holds year 4's numbers from the
  record; the last step's result is the Value panel's headline figure; the table has the eight
  columns of 5.10, one row a year, the picked row with `is-picked`, the row "After year 15, ×
  <multiple>" and the Total; `open` false draws no table and the head's link reads "Show the
  years", true reads "Hide the years"; the panel's last line is "The page rounds each figure it
  shows. The calculation uses the figures in full." One test for each row of the table above,
  on its answer, with the words exact. On `STABLE`: the four titles and the no-growth line.
  On `REFUSED`: `valuationSteps` is null and the tab draws no formulas panel.
  `valuationWarnings`: each flag its word and its sentence; no panel without a flag.
  In the driver: `year` (`pick`: a choice in the select, or a click on a year's row) changes
  the picked year, sends no request, and the picked year stays across a trial; a year above
  the runway after a moat change falls to the last year.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_company_valuation_steps.py`
Expected: FAIL, `companyPage.valuationSteps` is not a function.

- [ ] **Step 3: Write the two panels.** The script formats and never computes: each number it
  prints is a field of the record, and a step's result is the record's figure, not the page's
  arithmetic on rounded figures. Year 4 is picked at first.

- [ ] **Step 4: Look at it in the headless browser**, as Task 9's Step 5: GOOG with year 4 and
  year 12 picked, a Mature Stable company, a company in another currency, a company with the
  charge off if the copy holds one (name it), in both themes.

- [ ] **Step 5: Run the full check.** Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "Show how a mature company's value is calculated on the Valuation tab, each formula with the company's numbers for the picked year, the table of the years and the warnings."
```

---

### Task 11: The documents, the backlog and the acceptance

**Files:**
- Modify: `docs/method.md` (5.8 and each sentence that says "an agent's" of an override where
  the owner's now counts; the row of 11 in full, with the day), `README.md` (the list of the
  company page's tabs), `docs/backlog.md`, the design's status and decision log
- Test: `tests/test_method_doc.py`, `tests/web/test_methodology.py`

- [ ] **Step 1: Read `docs/method.md` 14 once more from its opening to its end** against the
  code as built, and every `grep -n "an agent's\|An agent" docs/method.md` line that speaks of
  an override. Correct each sentence that the owner's override makes untrue. Complete the row
  of 11. The README names the Valuation tab where it lists the tabs, in an ordinary README's
  words.

- [ ] **Step 2: The backlog.** Close B-220 in Done with the design's answer. Add:
  - B-369: the secondary valuation under a company's own rates (the design's section 3);
  - B-370: the design system's `TaggedInput` says "A reason is required before this change is
    saved", against the founder's decision D2 (6.6);
  - B-371: an owner's sensitivity grid on the tab, and a rate on a reading's axis (5.5);
  - B-372: a question before unsaved changes are lost (6.6);
  - B-373: part 2, the formulas for High Growth, Young Growth, Decline and Start-up (9).
  Move the plan's deferred minors and parked findings there too.

- [ ] **Step 3: Run the full check.** Expected: PASS.

- [ ] **Step 4: The acceptance with the founder (section 8).** Every wait has a time limit, and
  each report gives exact numbers, the conclusion first. No step calls a vendor.
  1. Copy the live database with SQLite's backup API, the source opened `mode=ro`, into a
     scratch folder. Limit: 20 minutes.
  2. **Two revalues of the one copy** (ruling 17): the old code, exported with
     `git archive --output=<scratch>/old-src.tar main src`, then the new. Limit: 15 minutes
     each. Compare the snapshots company by company. Any mechanical value that moves stops the
     acceptance.
  3. Through a scratch server on port 8499 with `--no-schedule`, the design's ten steps in
     order, each read in the headless browser and through the API. For step 9, a price refresh
     needs a vendor: reprice the held review through `route.reprice` at another price in a
     script instead, and compare with a fresh review at that price, as Task 3's test does, on
     GOOG's stored inputs. For step 10, send the two agent's writes with the agent's headers.
  4. Record the readout in the design's decision log: each step, its figures, pass or fail.

- [ ] **Step 5: Commit** the documents with the readout.

```bash
git add -A
git commit -m "State the owner's override and the Valuation tab in the method, the README and the backlog, close B-220 and record the acceptance's readout in the design."
```

- [ ] **Step 6: The founder's look.** Give him the scratch server's address. He judges the tab
  in his browser. The merge, the push and the restart of `fairband.service` each wait for his
  word. A change of page files alone needs no restart.

---

## What this plan leaves out

- Part 2, the formulas panel for High Growth, Young Growth, Decline and Start-up (the design's
  section 9; B-373). Those stages have the whole tab but that panel after part 1.
- The secondary valuation under a company's own rates (B-369), an owner's sensitivity grid
  (B-371) and a question before unsaved changes are lost (B-372).
- Any change to the Screen, the drawer and the other five tabs beyond what follows from an
  owner's override being an override: their bridges name the owner, and an empty reason reads
  "No reason given".
