# The Valuation tab: design

Status: written 2026-12-05 on the founder's decisions of that day, quoted in the decision log
(section 2). The founder judged the look on a mockup that works (version 5: "I like it") and
chose to build in two parts. Every other choice below is Claude's, marked *my call* where it is
more than a reading of those decisions, and can be overturned as any other. This design answers
backlog question B-220 and ends the ruling of 2026-11-06 that the owner writes no override
(spec 2026-11-06 Tier 2, 10.1). A builder's read of the first draft (an Opus 5.5 subagent,
2026-12-05) found the gaps that sections 5.5, 5.7, 5.8, 5.9, 5.10 and 6.2 now close. The founder
approved the design on 2026-12-06 ("approved"). Part 1 is built on the branch
`worktree-valuation-tab` (2026-12-06; the plan is
`docs/superpowers/plans/2026-12-06-valuation-tab-part-1.md`), and its acceptance passed on a
copy of the founder's store (section 8, "The acceptance"); the merge, the restart and the push
wait for the founder's look at the tab. Where the build departed from this document is section
8's paragraph "The build": each departure is a ruling made during the build, for the founder to
overturn, and 6.1 states the measured widths.

No mechanical value moves, and no policy value is added. The rule of who writes an override
changes, and the engine reads two new inputs, the owner's alone. So `docs/method.md` (sections
4.1, 11 and 14), the Methodology page and the agents' playbook change in the same commit as the
code they describe, the review method becomes `fairband-review/4`, and the method stays
`fairband-mechanical/1.11`. The store needs no migration (*my call*, 5.2).

## 1. What this is

Today the company page shows the value and, on the Overview, the list of the agent's changes.
It does not show how the value is calculated, and the owner cannot change an input. Only an
agent writes an override (method 14.1). The owner sets the moat class and nothing else.

The Valuation tab is the sixth tab of the company page. It does three things.

1. **It shows the calculation.** Every input the company's route reads, with Fairband's own
   figure and the figure in force. Then each formula of the route, with the company's numbers in
   it, down to the value a share.
2. **It lets the owner change the calculation.** The owner changes any input the route reads, the
   stage, the moat class and, for this one company, the hurdle rate and the terminal growth. The
   tab calculates the value again after each change. Nothing is stored.
3. **It saves.** Save stores the changes and makes the result the company's reviewed value, the
   figure of the Screen's Reviewed column.

On GOOG, 4 Dec 2026: the mechanical value is $346.11. Three changes by an agent are in force,
and on today's data they give $307.24. The Screen shows $337.38, the review as made on 26 Nov.
The tab opens at $307.24 and says that the figure is not saved. With a hurdle rate of 10% and a
long-term growth of 6% the mockup's copy of the arithmetic gives $266.16; the engine's figure is
the reference. Save enters the figure shown as the reviewed value.

## 2. The decisions

The founder's, in his words (2026-12-05):

| # | Decision | His words |
|---|---|---|
| D1 | A Valuation tab that shows the mechanism, takes changes and saves them as the reviewed value; the stage and the moat change there too | "a new tab under the company page called valuation. It shows the valuation mechanism and allows the user to override / change values as they see fit. They can also save the updated valuation which updates the reviewed value. They can also change the company stage and moat." |
| D2 | No reason, source or name is compulsory for the owner | "the user does not have to provide reasons or name anything, they should have complete freedom to change anything. We can provide the option of entering reasons or sources or what ever else an agent typically provides, but it is not compulsory for the user." |
| D3 | The reported figures stay closed | "No for reported figures." |
| D4 | The margin of safety stays a setting | "No keep margin of safety a setting." |
| D5 | Of the settings, only the hurdle rate and the terminal growth open for one company | "just open the hurdle relate and terminal growth." |
| D6 | The runway years and the tax rate stay closed | "the user can change the moat class, so this in effect changes the runway. For the tax rate it's not with changing it." |
| D7 | An agent may replace the owner's value at a new research request | "Yes it's fine the agent can override this on a new research request." |
| D8 | The page shows the formulas and the calculations | "can we show the actual formulas and calculations so that the user can follow how the valuation is being calculated?" |
| D9 | The look is the mockup's version 5 | "I like it" |
| D10 | Two parts: the whole tab first, with the formulas of the two mature stages; the formulas of the other stages second | "two parts as you suggested" |

*My calls*, each for the founder to overturn. The section that carries each is in brackets.

1. The owner's change is stored as an override, the same record an agent writes, with the owner
   as its author (5.2).
2. The reported figures an agent may correct today, by a period-tied override, are open to the
   owner the same way: the share count, debt, cash, the minority interest and the trailing stock
   pay. D3 covers the figures locked for everyone: price, market cap, revenue, operating income
   and EPS (5.3).
3. The limits of each input bind the owner as they bind an agent. They stop a typing error
   (5.3).
4. The owner's change lasts until he resets it or an agent replaces it. A correction of a
   reported figure ends as an agent's does, when the company reports a newer period or the
   figure it corrected changes (5.4).
5. A company's own hurdle rate or terminal growth is stored only where the owner set one. Every
   other company reads the setting. The mechanical value stays on the setting; only the reviewed
   value moves (5.5).
6. The two rates stay locked for an agent, and an agent cannot drop the owner's (5.5, 5.9).
7. The owner writes through the tab's Save alone. The two override routes an agent uses stay
   the agent's (5.7).
8. An owner's value that breaks a limit is refused and not stored. An agent's refused override
   is stored as a record; the owner's is a typing error (5.7).
9. One optional text field, "Reason or source", for each change. The owner gets no form for an
   agent's evidence items (6.2).
10. The plain names and the one line under each input (6.2). The code names leave the page and
    stay on the hover.
11. The secondary valuation keeps the settings' rates (3, non-goals).
12. Where a company has its own hurdle rate, the hurdle rate row of the Financials tab's returns
    table and of a report's tables shows that rate (5.5).
13. A report on a company with its own rate may not cite the setting for that rate: the number
    check refuses the cite (5.9).
14. Save is refused when the company's data moved after the tab calculated. The tab then
    calculates again and the owner saves again (5.7).

## 3. Goals, non-goals, anti-goals

**Goals.**

- The owner follows the whole calculation of one company on one page, with its numbers.
- The owner changes any open input with no reason asked, sees the value move, and saves.
- The saved result is the reviewed value everywhere the reviewed value shows today.
- The tab, the Screen and a report can never disagree on a figure.

**Non-goals.**

- No change of the margin of safety, the runway years, the tax rate, the terminal return's rule,
  the fade years, the fair band, the trim multiple, the deciles or a locked reported figure.
- No form for evidence items, no owner's secondary valuation, no sensitivity grid on the tab,
  no history of the owner's unsaved trials.
- No change to the Screen, the drawer or the other five tabs, but what follows from an owner's
  override being an override: the bridge on the Overview and the Research tab names the owner.
- An owner's hurdle rate does not reach a secondary valuation (method 15), which an agent
  writes where the route refuses: it keeps the settings' rates (*my call*; backlog row).
- An agent gets no tool for the trial calculation. It has `sensitivity`.

**Anti-goals.** Each of these is a failure even if the tab works.

- A figure Save enters that differs from the figure the tab showed, with nothing said (5.7).
- A second copy of the engine's formulas in the page's script.
- An owner's change that moves the mechanical value. The moat class is the one exception, by
  the rule that stands today (method 4.9).
- A refusal because a reason is missing.
- A stored result valued at the owner's rate that a later reader reads at the setting's rate.

## 4. Approaches

Three ways were weighed. The founder took the first with its order (D10).

**A. The engine calculates; the owner's changes are overrides (chosen).** The tab sends the
changed inputs to the server. The engine runs the review on them and answers with the value,
the bridge and every step's numbers. Nothing is stored until Save. Save writes each change as
an override with the owner as its author and makes the review. One calculation serves the tab,
the Screen and the reports. The store's rules for an override already do the rest: one applied
override for each input, the bridge, the held value, Review again, the drop at a newer period.
The cost is a round trip to the local server after each change.

**B. The page calculates.** The mockup works this way: a copy of the Mature Growth arithmetic
in the page's script. It answers at once. But each of the five routes then has its formulas
twice, and each change of the method is made twice. A slip shows a figure on the tab that Save
does not enter. Rejected: it is the second anti-goal.

**C. The owner's valuation as a record of its own.** The owner's figures stored apart from the
overrides, with a value of their own. Rejected: two systems for one act. The bridge, the reports,
the held value and the agent's tools would each need to learn the second one.

**The order (D10).** Part 1 is the whole tab for every stage: the inputs, the changes, the
stage, the moat, the two rates, Save, and the formulas panel for Mature Growth and Mature
Stable. Those two stages are 1,278 of the Screen's 1,599 rows on 5 Dec 2026, and 81 of the 92
rows with a reviewed value. Part 2 is the formulas panel for High Growth, Young Growth, Decline
and Start-up (section 9). Each part is designed here; each gets its own plan.

## 5. The rules

### 5.1 Who writes an override

Method 14.1 says "Only an agent adds or drops an override this round." That sentence ends. An
override is an agent's write or the owner's. The record is the same: the input's tag, the old
and the new value, the unit, the lifetime, the principal, the time, the state.

### 5.2 The owner's override

- The principal is `owner`. There is no actor.
- The reason is optional. With none the record holds an empty reason, and a reader shows "No
  reason given", the words `ValueBridge` already has. The evidence is an empty list.
- The evidence rules of method 14.3, rule 5, do not apply: no evidence at all, no guidance
  record for an NTM anchor, no filing for a belief above the 90th percentile.
- The guidance checks that run before the rules do not apply: the owner cites no record.
- Every other rule applies as written: the locked inputs, the tag, the route, the value (5.3).
- The table `overrides` takes the record as it is: `reason` and `evidence` are `NOT NULL`, and
  an empty string and `[]` meet that. So no migration (*my call*; the builder confirms it).

Readers that print a reason must read an empty one well. Known today: the JUDGMENT entry's note
(`route_steps._judgment`), the report's override list (`reports/render.py`, which also matches a
note by the lead `"<reason>; "`), and the Research tab's review cards.

### 5.3 What the owner may change

Every input the route in force reads (method 14.2), the stage (`phase`), the moat class (5.6)
and the two rates (5.5). The route in force is the route of the stage in force.

The limits are the input's own, in the company's reporting currency (method 14.2, 14.3 rule 4).
A value outside them is refused with the rule's sentence, written with the input's plain name
(6.2): "Long-term growth takes −20% to 60%".

The locked list of method 14.2 stands for the owner too, the two rates aside: the runway years,
the fade years, the margin of safety, the fair band, the trim multiple, the terminal return, the
deciles, the growth word, and the reported price, market cap, revenue, operating income and EPS
(D3, D4, D6).

### 5.4 The lifetime

The owner chooses no lifetime. The server sets it from the input (*my call*):

- An input that takes a period-tied override only (`TagSpec.period_tied_only`: the two revenue
  steps, the stock pay, the one-time item in the NTM consensus, debt, cash, the minority
  interest, the two share counts) is period-tied. Its period is the trailing period end of the
  snapshot it is made on, and its corrected value is the engine's reading. It ends by the rule
  that stands: a newer period on file, or a changed reading (method 14.6).
- Every other input is lasting, the two NTM anchors included. It stays until the owner resets
  it or an agent replaces it. The value's window and the mark "a newer period is on file" on a
  held value (method 14.6) tell the owner when it is old.
- A lasting stock pay of 0 is an agent's form. The owner's stock pay is always period-tied.

### 5.5 The two rates

Two new inputs, on every route, the owner's alone:

| Tag | Plain name | Takes | Unit |
|---|---|---|---|
| `rate.required_return` | Hurdle rate | 4% to 20% | ratio |
| `rate.terminal_growth` | Terminal growth | 0% to 5% | ratio |

- The limits are the Settings page's own (`policy/settings.py`), read from there, so no policy
  value is added and the policy stays v20. The pair must pass the settings' pair rule on the two
  figures in force: the terminal growth is below the hurdle rate. The refusal names both, "The
  hurdle rate stays above the terminal growth".
- **What an owner's rate does.** The engine runs the company as if the setting were that figure.
  `value_company` swaps the two fields of the policy when the overrides hold the tags, before
  it restates the policy into the reporting currency (`in_currency`). So everything that reads r
  follows: the discount, the floor of the runway return, the cap of a Wide moat's terminal
  return, the terminal return of a Narrow or None moat, the no-growth value, what the price
  needs. The figure is in US dollar terms, as the setting is; a foreign filer's is restated by
  its differential as the setting's is (method 7).
- **The mechanical value does not move.** The rates are overrides, so the bridge carries one
  line for each: "hurdle rate 9.0% → 10.0%", with its effect in dollars. In the bridge's order
  they follow `phase` and come before every other input.
- **A result carries its rates.** A result valued under an owner's rate cites the figure as a
  JUDGMENT entry in place of the RULE entry `required_return` or `terminal_growth` (the rule of
  `INPUT_OF`). Every reader that rebuilds figures from a stored result takes the two rates from
  the result, never from the policy in force. Known readers: the price refresh's reprice of a
  held copy (`route.reprice` and each route's `*_at_price`), `price_needs` and
  `research_api._required_return`. One helper gives a result's rates; each reader uses it. This
  is the fifth anti-goal.
- **The hurdle rate row of the tables.** `reports/tables.py` reads no stored result: its
  `_hurdle` reads the policy's r, restated by the latest snapshot's differential. It reads the
  company's applied `rate.required_return` in the policy's place where one stands, restated the
  same way. So the returns table of the Financials tab and of a report, and each
  `table:<symbol>/returns/hurdle_rate/…` cite, show the rate in force for the company (*my
  call*).
- **What follows a rate.** A rate moves the engine's own reading of the runway return: its floor
  is r, and the return without goodwill stands only above r (method 4.6). So under an owner's
  rate the return in force can differ from Fairband's figure with no override on it. 5.8 and 6.2
  say how the tab shows that.
- **An agent.** An agent's override of either tag is refused `refused-locked`: "the hurdle rate
  is the owner's alone" and "the terminal growth is the owner's alone". The two names of method
  14.2's locked list, `required_return` and `terminal_growth`, keep their sentences. A
  sensitivity reading takes neither tag on an axis.
- **When the setting moves.** A company's own rate stays. Where the pair no longer passes (the
  owner raised the terminal growth setting to the company's own hurdle rate, say), the system
  drops the company's rate at the next recompute or refresh, with the reason "the hurdle rate
  must be above the terminal growth", as it drops an override off its route.

### 5.6 The stage and the moat class

- **The stage** is the `phase` override, an owner's. The rules that stand apply: the route
  follows it, and an applied override the new route does not read is dropped by the system with
  the reason "the <route> route does not read the input" (method 14.6). A stage change made on
  the tab also ends an override the new route reads in another meaning (section 8, R19).
- **The moat class** is no override. It is the moat table's, and the owner's write is the one
  the Overview's control makes today: no reason, the company valued again, a new snapshot, the
  mechanical value moved (method 4.9). The tab offers the three classes and no return to
  Fairband's class; the Overview keeps that.

### 5.7 The three routes

All three act on the company from any of its tickers (`company_of`), as an override's write does.

**`GET /api/companies/{symbol}/page/valuation`** answers the tab on the store as it stands.

**`POST /api/companies/{symbol}/valuation/trial`** takes changes and answers the same shape with
the changes applied. It writes nothing. It checks no principal, and no MCP tool calls it.

**`PUT /api/companies/{symbol}/valuation`** is Save. It is the owner's: an agent's call answers
403, "saving a valuation is the owner's". `POST …/overrides` and `DELETE /api/overrides/{id}`
stay an agent's, with their 403 for the owner.

The changes, the body of the trial and of Save:

```
{ "moat": "Narrow",                                       left out: the class as it stands
  "set":   [{"tag": "growth.belief", "value": 0.06, "reason": "…"}],
  "reset": ["return.runway"] }
```

`set` holds the stage, a rate or an input of the route in force; `reason` is optional and Save
alone reads it. `reset` names inputs whose applied override ends, the owner's or an agent's.
Save's body also holds `snapshot`, the id of the snapshot the calculation it saves stood on,
and `overrides`, the ids of the applied overrides it stood on, both of which every answer gives
(section 8, R19).

**The calculation**, the same for the read, the trial and Save's answer:

1. The latest snapshot, 404 without one; `require_current`'s 409s; the inputs as
   `built_inputs` builds them, with its 409.
2. A changed moat class: the inputs with that class, and the engine's result on them is the
   mechanical result of the calculation.
3. The overrides: the store's applied ones on the snapshot's share basis (`engine_overrides`),
   less the resets, with each `set` in the place of the one on its tag. Those the route in
   force does not read are left out and named in the answer.
4. `review_company` on them. Its result, bridge and levels are the answer's.

The read is the calculation with no change. It is computed at each call, so it stands on the
latest snapshot's price and data.

**A refused value in a trial** does not fail the call. The answer is 200; it names the input
and the rule's sentence, and the calculation leaves that change out. In **Save** any refused
value fails the whole call, 400, with every refusal named and nothing stored.

**Save**, in one transaction:

1. The checks of the calculation's step 1. Where the company's latest snapshot is not the
   body's `snapshot`, 409, "the data moved since the tab calculated": a refresh ran between the
   trial and Save. The same 409 where its applied overrides are not the body's `overrides`: an
   agent's write or drop, or another tab's Save, landed between them (section 8, R19). The tab
   then reads again, keeps the unsaved changes, runs a trial and shows
   the sentence above the buttons; the owner saves again. With a changed moat class, 409 while a
   refresh runs, the moat write's own sentence.
2. Every `set` is judged. A refusal ends the call.
3. A changed moat class: the owner's moat write as it stands today, with its ledger row and
   its revalue. The steps after it act on the new snapshot.
4. Each reset: the override is dropped, reason "reset by the owner", with its ledger row.
5. Each `set`: the override is stored applied, with the engine's reading on the snapshot as its
   old value and its ledger row. An applied override on the same tag is dropped, "replaced by
   override <n>", the rule that stands.
6. One recompute, the one an override's write runs: the system drops what the route does not
   read, and the review is written as a made review, which the company holds. With no override
   left it is the review of the mechanical value (the ruling of 2026-12-04).
7. The answer is the tab as the store now stands, with what the system dropped.

Save with no change is Review again: it runs step 6 alone, with Review again's ledger row.

One case is known where Save's figure is not the trial's. A trial values a company in another
currency at the snapshot's own exchange rate (`_at_its_rate`). A Save with a changed moat class
values it again at the store's rate, as the moat write does today. So the saved value in US
dollars moves by the rate's move since the snapshot. The answer carries the saved figure, and
where it is not the trial's the tab says so: "Saved at today's exchange rate. The Screen's
Reviewed column shows $1,507.85." (*my call*: the moat write stays as it is).
After a Save the company holds one made review, the last one written; how the moat step's own
review is kept from standing beside it is the builder's.

### 5.8 The answer

One shape for the three routes. The builder names the fields; it holds:

- The company: the main ticker, the snapshot's id and data date, the price and its date, the
  reporting currency and the rate, and the ids of the applied overrides the calculation stood on
  (section 8, R19).
- The stage: the classifier's and the one in force. The route in force. The moat class in
  force with its source, its author and its date.
- **The inputs** of the route in force, the stage and the two rates among them, in the page's
  order. For each: the tag, the unit, the words or the limits in the reporting currency,
  Fairband's figure, the figure in force, and the applied override where one stands (its id,
  principal, actor, time, reason and lifetime). Fairband's figure is the engine's reading on the
  mechanical result (`current_reading`); for an input the mechanical route does not read, after
  a stage change, it is the reading on the engine's result under the stage change alone. For a
  rate it is the setting. The figure in force is the override's value where one stands, the
  store's or the trial's; else the engine's reading on the result of the calculation. The two
  differ with no override on one input, the runway return under an owner's rate (5.5), and the
  answer marks that input as following the rate.
- **The value**: the reviewed value or the refusal, the mechanical value, the four levels,
  price ÷ value and its word, on the edges of the moat class in force.
- **The bridge**: each line's tag, old and new value, change a share or refusal, principal,
  actor and reason.
- **The steps** (5.10), for a mature route that values; none otherwise.
- **The flags** of the result shown.
- **The held review**: its value, the day it was made, and whether the calculation with no
  change gives the same value.
- **What ended**: each override inside the held review that the system dropped since it was
  made, with its input, its value, the reason and the day. The store holds these facts (method
  14.6). The owner sees which change is gone and may enter it again.
- For a trial: each refused value with its sentence, and each change the stage in force leaves
  out.

### 5.9 The agent's side

- An agent reads the owner's overrides as any others: `overrides` and `company` name the
  principal.
- An agent may replace an owner's override of an input by its own, with its reason and evidence
  (D7). The rule that stands does it: a new applied override on a tag drops the old one. An
  agent may drop one too, with a reason.
- The two rates are the exception (5.5). An agent's drop of either answers 403 with the
  sentence of 5.5.
- The playbook (`playbook/fairband-research/SKILL.md` and `reference/tools.md`) gains this: the
  owner may hold overrides, with or without a reason; each is the owner's judgment; keep it
  unless the research supports another figure; where the agent replaces or drops one, the
  report's Valuation section says so in a sentence; the two rates are the owner's, and a report
  on a company with its own rate states the rate in force and that the owner set it.
- A report cites an owner's override as any override: by its bridge line,
  `review:<id>/bridge/<n>/new`. No new form of cite is added. Where the review a report rests
  on holds a rate, the number check refuses a `policy:required_return` or a
  `policy:terminal_growth` cite, each for its own rate: "the company has its own hurdle rate:
  cite the review's bridge line" (*my call*: an agent cites the policy's rate by habit, and the
  report would then state 9% for a company valued at 10%). The playbook says the same.

### 5.10 The steps

The steps are the engine's own numbers for each line of the route's arithmetic, read from the
result the answer carries. The page holds the words and the formulas; it computes nothing.

The engine gains one pure function for each mature route that gives the steps of a valued
result. It rebuilds the path and the charge from the result's intermediates, as a price refresh
does (`route_mature_growth._rebuilt`), at the result's own rates (5.5), and walks the years with
the route's own year function (`mature_growth._years`). **The last step equals the result's
value a share.** A test holds that on both routes: mechanical, under overrides, under an owner's
rate, with the charge off, and for a foreign filer.

**Mature Growth** (method 4.6 to 4.8, 5.2 to 5.6), eight steps:

1. Earnings of year 1: (the analysts' NTM earnings a share − the stock-pay adjustment − the
   one-time item − the mid-cycle correction) × diluted shares. Under a guided NTM EPS: (the
   guided figure − the mid-cycle correction) × diluted shares.
2. Earnings growth of each year: the two analysts' steps; the fade in equal steps to the
   long-term growth over the fade years; the long-term growth after.
3. Earnings of each year: the year before × (1 + growth).
4. Return on new capital of each year: the terminal return by the moat's rule; the return held
   through the hold, then the straight line to the terminal return in the last year.
5. Cash to owners of each year: the revenue growth of the next year; kept for growth = that
   growth ÷ the return; cash = earnings × (1 − kept for growth).
6. Value today of each year's cash: cash ÷ (1 + hurdle rate) ^ year.
7. The years after the runway: the terminal multiple, and its value today.
8. Value a share: (the years' value today + the terminal's) ÷ (diluted shares + committed
   shares) + the value outside the business. For a foreign filer, then ÷ the rate, in US dollars.

Then the table of the years: year, earnings growth, earnings, revenue growth of the next year,
return on new capital, kept for growth, cash to owners, value today; a row for the years after
the runway; the total.

**Mature Stable** (method 6.1 to 6.3), the same steps on its own path:

1. Earnings, in the code's order (`route_mature_stable.value_mature_stable`): trailing net
   income − the one-time items × diluted shares; then × the median margin ÷ the trailing margin
   where the margin flag fires; then − the mid-cycle correction × diluted shares. The result
   stores the last figure (`e_normalized`) and not the one before the correction, which the
   steps function gives.
2. Growth: the terminal growth in every year; year 1 is the earnings as they are.
3. The return falls in a straight line from year 1 to the terminal return in the last year.
4. Steps 5 to 8 of Mature Growth. One more line: the no-growth value, earnings ÷ the hurdle rate.

The cases the words must cover, each on both routes where it can occur: the charge off (the
company keeps nothing in the runway years; method 4.6 rule 4); no runway return (the terminal
return in every year); a missing analysts' step (the long-term growth stands in); a missing or
thin revenue step (the earnings step stands in); a year that pays out less than nothing.

## 6. The page

### 6.1 The layout

The mockup's version 5, whose sources stand in `2026-12-05-valuation-tab-mockup/`. The tab is
the sixth, "Valuation", after Research. Two columns from a window of 1,248 px, the Value
column at least 631 px wide; one column under it, the value panel first (the build's ruling
R13, section 8, in place of the 1,100 px this section first said).

```
Overview  Financials  Estimates  Investor relations  Research  [Valuation]        data 3 Dec 2026
┌ Inputs ───────────────────── Mature Growth route ┐ ┌ Value a share ── price $281.75, 4 Dec ┐
│ INPUT              FAIRBAND  IN FORCE   SET BY     │ │ ƒ $307.24 REVIEWED  on today's data,  │
│ COMPANY                                            │ │                     not saved         │
│ Stage         Mature Growth [Mature Growth ▾]      │ │ Buy below                    $245.79  │
│ Moat class               –  [Wide ▾]  ◆ Agent …    │ │ Fair band         $276.51 to $337.96  │
│ RATES                                              │ │ Trim above                   $414.77  │
│ Hurdle rate           9.0%  [  9.0%]               │ │ Price ÷ value             0.92, Near  │
│ Terminal growth       3.0%  [  3.0%]               │ │ ƒ Mechanical value           $346.11  │
│ GROWTH                                             │ │ ◆ Return on new capital              │
│ Long-term growth      5.3%  [  5.3%]               │ │   47.2% → 21.4%   ◆ Agent    −$50.69  │
│  Yearly earnings growth after the analysts' years. │ │ …                                     │
│ RETURN                                             │ │ ƒ Reviewed value             $307.24  │
│ Return on new capital 47.2% [ 21.4%] ◆ Agent Reset │ │ The Screen's Reviewed column:         │
│ …                                                  │ │ $337.38, made 26 Nov 2026.            │
└────────────────────────────────────────────────────┘ │ [Save as the reviewed value] [Discard]│
┌ How the value is calculated ────── Hide the years ┐ └───────────────────────────────────────┘
│ Each formula shows the numbers of year [4 ▾]       │
│ 1. Earnings of year 1                              │
│ FORMULA  (NTM earnings a share − …) × diluted …    │
│ NUMBERS  ($13.82 − $0.00 − $0.00) × 12,368M = …    │
│ …                                                  │
│ YEAR  EARNINGS GROWTH  EARNINGS  …  VALUE TODAY    │
└────────────────────────────────────────────────────┘
┌ Warnings ──────────────────────────────────────────┐
```

### 6.2 The Inputs panel

One row for each input: its plain name with one line under it, Fairband's figure, a field with
the figure in force, who set it, and Reset. The code name is the row's hover.

- A row with an override has the accent border on its field. "Set by" shows the `◆` chip of
  the applied override, with its author, its day and its reason on the hover; an unsaved change
  shows `◆ Owner` and "not saved", with the link "Add a reason".
- "Add a reason" opens one text field under the row, "Reason or source, optional".
- Reset returns the row to Fairband's figure. It shows on a row with an override, applied or
  unsaved. The moat row has none (5.6).
- A row with no override whose figure in force is not Fairband's (5.8) has no accent border and
  no Reset. "Set by" reads "follows the hurdle rate". The page sends a `set` for a field only
  when the owner changed it.
- A refused value keeps the typed text and shows the rule's sentence under the row in the
  caution colour. The calculation leaves it out.
- The rows are grouped. Company: Stage, Moat class. Rates. Then the route's groups, in the
  method's step order. A mature route's three rare corrections (stock pay, its basis, the
  non-recurring gap) sit behind one closed line, "Three more corrections of the earnings", open
  when one of them is changed.
- A money input is in the reporting currency, with its code for a foreign filer. A share count
  reads in millions.
- After a stage change the list is the new route's. One line names each change the new stage
  leaves out, "Ends with the stage change: Long-term growth, Return on new capital."
- Above the rows, where the answer holds any: "Ended since the review was made: Revenue growth,
  year 2 (15.0%), 12 Dec 2026: the input the override corrected changed."

The names and the lines (*my call*; the mature routes' are the mockup's, which the founder saw):

| Tag | Name | The line under it |
|---|---|---|
| `phase` | Stage | Picks the route the calculation takes. |
| the moat class | Moat class | Sets the runway years and the margin of safety. |
| `rate.required_return` | Hurdle rate | The yearly return an owner requires. |
| `rate.terminal_growth` | Terminal growth | Yearly growth after the runway ends. |
| `earnings.ntm` | NTM earnings a share | The analysts' earnings for the next twelve months. |
| `earnings.ntm_nri` | One-time item in the estimates | A one-time item inside the estimates. It comes off. |
| `earnings.cycle_gap` | Mid-cycle correction | Brings a cyclical company's earnings to mid-cycle. |
| `path.step_2`, `path.step_3` | Earnings growth, year 2 and year 3 (Mature Growth); Revenue growth, year 2 and year 3 (the other routes) | The analysts' growth of the year. |
| `revenue.step_2`, `revenue.step_3` | Revenue growth, year 2 and year 3 | The analysts' revenue growth. The company pays for it. |
| `growth.belief` | Long-term growth | Yearly earnings growth after the analysts' years. |
| `return.runway` | Return on new capital | What the company earns on the money it keeps for growth. |
| `earnings.nri_gap` | One-time items in the reported earnings | One-time items a share, after tax. A net charge is negative. |
| `earnings.sbc` | Stock pay, last twelve months | The stock pay the calculation reads. |
| `earnings.sbc_basis` | Stock pay in the estimates | Whether the analysts' earnings include stock pay. |
| `shares.diluted` | Diluted shares | The share count the value is divided by. |
| `shares.committed` | Committed shares | Shares the company must still issue. |
| `value.outside` | Value outside the business | A stake or an asset for sale, a share, after tax. |
| `revenue.ntm` | NTM revenue | The analysts' revenue for the next twelve months. |
| `path.hold` | Growth held after year 3 | The yearly revenue growth held after the analysts' years. |
| `margin.target` | Target margin | The operating margin the company grows into. |
| `capital.sales_to_capital` | Sales to capital | Revenue added for each dollar of new capital. |
| `decline.rate` | Decline rate | The yearly fall of the revenue. |
| `balance.debt` | Debt | The newest balance sheet's debt. |
| `balance.cash` | Cash | The newest balance sheet's cash. |
| `balance.minority` | Minority interest | The share of the subsidiaries that outside owners hold. |

The bridge on this tab names an input by its plain name. The bridge elsewhere, the reports and
the agents' tools keep the labels of method 14.5.

### 6.3 The Value panel

- The reviewed figure of the calculation, as the one headline figure, with its state in words:
  "saved" when no change is unsaved and the figure is the held review's; "on today's data, not
  saved" when no change is unsaved and it differs; "with your changes, not saved".
- Buy below, Fair band, Trim above, Price ÷ value with its word.
- The bridge (`ValueBridge`): the mechanical value, a line for each change with its author and
  its effect, the reviewed value. A reason shows its first sentence, 150 characters at most;
  the whole reason is on the chip's hover.
- Where the route gives no value: the refusal's sentence in place of the figure and the levels.
- One line where the figure differs from the held review's: "The Screen's Reviewed column:
  $337.38, made 26 Nov 2026." For a company that holds none: "The Screen's Reviewed column is
  empty."
- "Save as the reviewed value", the primary button, off when nothing is unsaved and the figure
  is the held review's. "Discard changes", off with nothing unsaved.
- After Save: "Saved. The Screen's Reviewed column shows $266.16." A refusal of Save shows the
  server's sentence in the same place, in the caution colour.
- The panel stays in view while the left column scrolls.

### 6.4 The formulas panel

"How the value is calculated", for a mature route that values (5.10). For any other case the
panel is absent in part 1.

- Each step: its title; a sentence where the mockup has one; then pairs of lines, FORMULA in
  words and NUMBERS (or YEAR n) with the company's numbers and the result in bold.
- One year is picked, year 4 at first. Each yearly step shows that year's numbers. A select
  above the steps and a click on a year's row pick it; the picked row is marked as a selection
  (the tint and the accent edge).
- The table of the years is open. "Hide the years" closes it.
- A last line: "The page rounds each figure it shows. The calculation uses the figures in full."

### 6.5 The Warnings panel

The flags of the result shown, each with its word and its sentence, as the mockup draws them.

### 6.6 How it behaves

- The tab reads its route when it opens. A change of a field starts a trial when the field
  loses focus, on Enter, on a choice in a select, and 300 ms after the last key. While a trial
  runs the old figures stay, in the faint ink; nothing spins. Only the newest trial's answer is
  drawn.
- The unsaved changes live while the company's page is open, across its tabs. Leaving the
  company drops them without a question (*my call*).
- A 409 or a 404 of the read shows the server's sentence in the tab's place: "settings changed:
  run a revalue", "the store moved since snapshot 123: run a revalue", "no snapshot for X".
- After Save the company page reads its detail again, so the head, the Overview and the Screen's
  row show the new review.
- An unclassified company shows the Stage row alone, with the sentence "Set the stage first."
- A Start-up row gives no value by design. Its inputs are listed and saved as any others.
- The tab's script is a file of its own, `company_valuation.js`, registered as the other tabs
  are. Its rows are the page's own, in the page's styles; `TaggedInput` stays as it is and
  unused, since its text says a reason is required (backlog row).
- The brand book holds: no first person, sentence case, dates as `3 Dec 2026`, the unit in the
  figure, no motion but the hover's colour.

## 7. The documents

In the commit of the code each describes:

- `docs/method.md`: 14 (who writes an override; the owner's override; the two rates' rows in
  14.2 and their place in the bridge's order in 14.5; the owner's exemption in 14.3; Save as the
  fourth act that makes a review in 14.6; the system's drop of a rate in 14.6), 4.1 (the two
  rates may be a company's own), 5.8 and each section that says "an agent's" of an override
  where the owner's now counts too, 11 (a row: method 1.11, `fairband-review/4`, policy v20),
  13 (the glossary's Override and Judgment).
- The Methodology page: "Overrides and the reviewed value", whose text says "An agent adds and
  drops overrides; you read them" and that the hurdle rate and the terminal growth take no
  override.
- The playbook and its tools reference (5.9).
- `docs/backlog.md`: B-220 closed with this design's answer; the new rows of section 11.
- The README's list of the company page's tabs, where it names them.

## 8. Tests and acceptance

The tests mirror the package, as the plan lays out. They cover at least:

- The engine: an owner's override passes without evidence and fails each other rule as an
  agent's does; the two rates' limits and pair rule; an agent's rate refused; a result under a
  rate equals the result of the same inputs under a policy with that setting; the mechanical
  result unchanged bit for bit with no override; the steps' last line equals the value (5.10).
- The readers of 5.5: a held review under an owner's rate, repriced by a price refresh, reads
  the same figures as a fresh review at that price.
- The routes: the read equals a trial with no change; a trial writes nothing (the store's
  tables and the ledger are as before); Save's order and its one transaction (a refusal at any
  step leaves the store as it was); Save with no change is Review again; an agent's 403; a
  linked ticker acts on its company; the 409s.
- The lifetime rule of 5.4 for each kind of input; the system's drop of a rate (5.5).
- The page, in the `.mjs` manner of the other tabs: the rows, a trial after a change, a
  refusal's sentence, the states of the value panel, Save, Discard, the picked year.
- The documents' tests (`tests/test_method_doc.py`, `tests/test_playbook.py`,
  `tests/web/test_methodology.py`).

**Acceptance of part 1**, on a copy of the founder's store, on a scratch server started with
`--no-schedule`:

1. GOOG's tab opens at the review's reading on today's data with the mechanical value beside
   it, and the last step of the formulas equals the figure in the value panel.
2. A hurdle rate of 10% and a long-term growth of 6% move the value; Save enters it; the
   Screen's Reviewed column, the Overview and the Research tab's newest review show it, with
   two lines by the owner in the bridge; the mechanical value is as before.
3. Reset of both and Save returns the figure of step 1.
4. A moat class of Narrow with one input change saves in one act: a new snapshot, a mechanical
   value that moved, one held review.
5. A stage change to Mature Stable lists Mature Stable's inputs, names the changes it ends, and
   saves.
6. A value outside its limits shows its sentence and is not saved.
7. One company of each other stage opens: inputs and value, no formulas panel, no error.
8. A foreign filer (ASML) opens with its money inputs in euros and its value in dollars.
9. A price refresh after step 2 leaves the held review's figures consistent (5.5).
10. An agent's `override_add` on an input the owner set replaces it; on a rate it is refused.

The founder then judges the tab in his browser before the merge.

- **The build**, 6 December 2026, in eleven tasks on the branch `worktree-valuation-tab`
  (7de235c to 28db962, then the commit of the documents and of this readout). No version
  moved past the design's: method 1.11, `fairband-review/4`, policy v20, schema 014. The
  build departed from this document at these points, each a ruling of the build, for the
  founder to overturn. R3: an agent's override of a rate on an unclassified row is refused
  "the hurdle rate is the owner's alone", the rate's rule before the route's, as method
  14.3 orders its rules (5.5). R4: the answer's `held.same` compares the held review's value
  with the answer's own reviewed value, so on a trial it reads against the trial's figure
  (5.8). R5: an input whose plain name on the mechanical route differs from its name on the
  route in force (`path.step_2` and `path.step_3`, an EPS growth on Mature Growth and a
  revenue growth on the revenue routes) takes as Fairband's figure the reading under the
  stage change alone, so Reset returns its row to a figure of the same quantity (5.8). R6:
  an answer marks a row as following a rate on the runway return alone, where no override
  stands on it, a rate's override does, and its figure in force is a number other than
  Fairband's (5.8; B-378 holds the rows that follow another input). R8 with R9: the number
  check refuses the setting's figure of a rate the company holds as its own by every
  reference that resolves to it, the policy's, the snapshot's RULE input and a derivation
  of either, not by the policy's alone, and leaves the terminal return's references, other
  quantities, to B-375 (5.9). R10: on a linked ticker the tab's price, its date and price ÷
  value with its word are the page's own ticker's, as the page's head shows them, and the
  trial and Save go under that ticker, while the snapshot Save checks stays the main
  ticker's (5.7, 5.8). R13, which replaced R12: the two columns hang on the window alone,
  the Value column at least 631 px, the width that holds the bridge's widest line, two
  columns from a window of 1,248 px and one under it, content wider than the Value column
  scrolling inside that panel, and a long run of a reason given places to break (6.1; the
  mockup's 1,100 px cut the column of amounts at 1,280 and 1,366 px). R14: the formulas
  panel and the Warnings panel stand in the left column under the Inputs panel and change
  no column's width; a formula's lines wrap, and the table of the years scrolls sideways
  inside its own box where the column is narrower than the table (6.4). R15 and R16: the
  words of the formulas for the cases of 5.10 are each true of the record they are drawn
  on, step 2's opening follows the record's labels of years 2 and 3, and the steps record
  gains two figures a Wide moat's line needs, `wide_spread`, the spread above the hurdle
  rate, and `wide_basis`, the return the moat's rule read, so the page computes none (5.10,
  section 10). R19, the whole-branch review's two findings, in a last wave of fixes: Save
  stands on the overrides as it stands on the snapshot, an addition to 5.7's refusals. Every
  answer carries the ids of the company's overrides the store held applied when it was
  calculated, those the route in force leaves out and those a trial resets among them,
  sorted (`snapshot.overrides`); Save's body sends them back, a field as required as
  `snapshot`, and Save answers the same 409, "the data moved since the tab calculated",
  before any write, where the store's set is not the body's: an agent's write or drop, or a
  Save from another tab, having landed between the trial and Save with no new snapshot, Save
  would enter a figure the tab did not show, and a reset, which names a tag, could drop an
  override the owner never saw. The tab's path for a 409 stands as built (6.6). And a stage
  change on the tab ends a stored override the new route reads in another meaning, an
  addition to 5.6: where the stage set or reset in the changes moves the row to another
  route, a stored override whose plain name on the route before differs from its name on the
  route in force (`path.step_2` and `path.step_3`, an earnings growth on Mature Growth and a
  revenue growth on a revenue route) is left out of the trial and named under "Ends with the
  stage change" by its name on the route before, its row reading Fairband's figure of the new
  meaning (R5), and Save drops it by the system before its recompute, "the <route> route reads
  the input in another meaning", with its ledger row, and names it in `dropped`; one function
  decides for both, and an override the changes set on that input stays. A refresh and an
  agent's `phase` override keep the rule that stands (B-374). The leftovers are B-374 to
  B-383 in the backlog, with B-369 to B-373, the rows of section 11.
- **The acceptance**, 6 December 2026, on a copy of the founder's store (12.8 GB, 92,267
  snapshots, made that morning with SQLite's backup through a read-only connection), with
  an empty configuration folder, so no key and no vendor call. Two revalues of the one
  copy, first by the code of main (4287401) and then by the built code, each valued 1,599
  tickers with none failed: 1,580 companies, 1,332 with a value, in 303 and 211 seconds.
  The 1,599 snapshots of the second equal the first's in every column, every figure and
  every intermediate, so no mechanical value, level, route or refusal moved. Each wrote 181
  reviews (93 held copies, 88 readings) with the same values, which differ in the review
  method they cite alone. The ten steps then ran in order, by script, on a scratch server of
  the copy started with `--no-schedule`, each read through the API and in a headless browser
  of a 1,440 px window, and all ten passed; the scripts are not in the repository. (1) GOOG
  opens on GOOGL's snapshot at the reading $307.24 on today's data, beside the mechanical
  value $346.11 and the held review of 26 Nov, $337.38; the last of the eight steps is
  $307.24, the Value panel's figure. (2) A hurdle rate of 10% and a long-term growth of 6%
  give $266.16; Save answers "Saved. The Screen's Reviewed column shows $266.16."; the held
  review, the Screen's rows of GOOG and GOOGL, the Overview and the Research tab's newest
  review read $266.16, the bridge opening with the owner's two lines (hurdle rate 9.0% →
  10.0%, −$53.84; long-term growth 5.3% → 6.0%, +$12.78) before the agent's three; the
  mechanical value stays $346.11. (3) Reset of both and Save give $307.24 again, the two
  overrides dropped "reset by the owner". (4) MSFT's moat class Narrow with a long-term
  growth of 6% saves in one act: a new snapshot, the mechanical value from $500.15 to
  $400.63, one made review, $426.53, the trial's figure; no refresh ran. (5) MSFT's
  stage set to Mature Stable lists that route's inputs, no long-term growth and no NTM
  earnings among them, says "Ends with the stage change: Long-term growth." and saves at
  $249.45, the long-term growth dropped by the system. (6) A long-term growth of 70% on
  GOOG keeps "70" in its field with "Long-term growth takes −20% to 60%"; Save is
  refused 400 with that sentence, from the page and through the API, and the overrides
  and reviews are as they were. (7) AAOI (High Growth, $20.57), ARWR (Young Growth,
  $18.54), ADM (Decline, $30.65), ABVX (Start-up, no value by design), ALK (Mature
  Growth, refused: no positive forward anchor), FRVO (unclassified, an agent's stage
  of Young Growth, refused) and ALM (unclassified: the Stage row alone and "Set the stage
  first.") open with their inputs and their value or refusal, no formulas panel and no
  console error. (8) ASML's money inputs read in EUR (NTM earnings a share EUR 39.35, an
  agent's mid-cycle correction EUR 14.68) and its value in dollars, $882.27, the last step's
  figure. (9) Step 2's review, repriced by `route.reprice` at 1.1 times GOOGL's price on the
  next day, equals a fresh review at that price on the snapshot's inputs under the same
  five overrides: value $266.16, price ÷ value 1.179, "above", the 38 intermediates
  equal, the hurdle rate read 10% against the setting's 9%. (10) On MSFT an agent's `phase`
  override, through the route `override_add` calls, replaces the owner's stage, "replaced
  by override 265", and the tab's Stage row names the agent; its override of the hurdle
  rate is refused 400, "the hurdle rate is the owner's alone", and stored
  `refused-locked`. The browser logged two errors, both expected: the Overview's news call
  answered 503 for want of a key, and step 6's refused Save 400. One company first picked
  for step 7, AMBA, is outside the universe, its newest snapshot from before the revalues:
  its tab says "The company's data did not load: policy changed: run a revalue." (B-382).
- **The acceptance's rerun**, 6 December 2026, on the built code after the last wave of fixes
  (c3defa1, R19), on a fresh copy of the same store, with an empty configuration folder.
  Two revalues of the one copy, by main (4287401) and by c3defa1, each valued 1,599
  tickers with none failed: 1,580 companies, 1,332 with a value, in 297 and 228 seconds;
  the 1,599 snapshots of the second equal the first's in every column, so no mechanical
  value, level, route or refusal moved, and the 181 reviews each wrote differ in the review
  method they cite alone. The ten steps passed again with the figures above, the script's
  Save through the API in step 6 sending the new field. Two checks were added and passed.
  (11) On GOOG the tab stood on snapshot 94494 and the agent's overrides 4, 120 and 121; a
  trial of a 10% hurdle rate gave $257.25; an agent's long-term growth of 5% then landed
  through the agents' route, override 267, with no new snapshot; Save from the page answered
  409, the page showed "the data moved since the tab calculated" and kept "10" in the
  field, and the overrides and the reviews stayed as the agent left them. (12) ADBE, on
  Mature Growth, holds an agent's earnings growth of years 2 and 3 (7.333% and 6.1%); its
  stage set to High Growth moves it to the revenue route at $132.08, the page says "Ends
  with the stage change: Revenue growth, year 3, Earnings growth, year 2, Earnings growth,
  year 3." (the first, an agent's `revenue.step_3`, is one the new route does not read), and
  the two rows read Fairband's revenue growth, 7.3% and −1.7%, set by no one; Save answered
  200 at $132.08 with both steps dropped by the system, "the revenue-growth route reads the
  input in another meaning", and one made review, which the company holds. The browser logged
  three errors, all expected: the news call's 503, step 6's 400 and check 11's 409.

## 9. Part 2

The formulas panel for the other three routes, each with its steps function in the engine and
its words on the page, by the rules of 5.10 and 6.4:

- The revenue-growth route, for High Growth and Young Growth (method 5a): the revenue path, the
  margin path, tax, the reinvestment, the free cash flow, the terminal, the firm value, the
  equity and the value a share.
- The Decline route (method 6a): the run-off, the going-concern value, the liquidation floor,
  the distress probability and the weighted value.
- The Start-up route (method 6b): what the price needs, since the route gives no value.

Part 2 changes no rule and no route of section 5. Its plan is written after part 1 is live,
with a mockup of one company of each route for the founder's look.

## 10. Left to the builder

- The names of the answer's fields, and the code's layout among the modules.
- How the two rates' limits are read from the settings' checks without a second copy.
- How the Save keeps one made review (5.7).
- The page's class names and the split of its script.
- The words of each formula line beyond the mockup's, for the cases of 5.10, in the mockup's
  manner: plain words, the names of 6.2, no symbol of the method (no r, g_T, K or N).

## 11. Backlog rows this design adds

- The secondary valuation under a company's own rates (3): B-369.
- The external design system's `TaggedInput` text, "A reason is required before this change is
  saved", against D2 (6.6): B-370.
- An owner's sensitivity grid on the tab, and a rate on a sensitivity reading's axis (5.5):
  B-371.
- A question before unsaved changes are lost (6.6): B-372.
- Part 2 (9): B-373.
