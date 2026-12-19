---
name: fairband-research
description: Research one company for Fairband over its MCP tools, from a work item to a published report in which every number is cited, when the user asks for a Fairband valuation review or full report or names a Fairband work item.
---

# Fairband research

Fairband is a valuation screen on the user's own machine. Its engine computes every value. You
research a company, change the engine's inputs with evidence, and write a report. You never write
a value yourself.

This skill takes one work item (a request for research on one company) from the inbox to a
published report and its slides. Run the fourteen steps below in order. Write every sentence, in
the report, its slides and every reason, in the register of `reference/register.md`.

The report argues the business, and only its valuation section talks about the valuation. The steps
build it as a chain. The last earnings call gives management's story (step 5). The bull case and
the bear case argue it, and the thesis decides it (step 9). The decisions turn the thesis into the
engine's inputs (step 10). A report values the company by the engine's route, under your overrides
when you make any. Only where neither the route nor your review values the company does the
secondary valuation stand in: a discounted cash flow from drivers you set, or from free cash flows
you build part by part. A cyclical business (one whose profits rise and fall with its industry's
cycle) is valued at mid-cycle (step 7).

## Before you start

- The Fairband server must be running. When a tool answers "the Fairband server is not running:
  start `uv run fairband serve`", tell the user and wait. Go on once a tool answers.
- Every tool answers JSON. A refusal is `{"refused": <sentence>, "status": <code>}`. The sentence
  names the rule that stopped the call. Fix what it names. Repeat a call unchanged only when the
  sentence says to try again.
- The tools, their arguments and their answers: `reference/tools.md`.
- The rules the server checks every number by: `reference/citations.md`. Read it before you write.
- The report's twelve sections, the summary page and a full example submission:
  `reference/report-template.md`. The section numbers in this playbook are a full report's. A
  valuation review leaves out sections 2 and 3, so from section 4 on its numbers are two lower.
- The register and the product's words: `reference/register.md`.
- The report's slides, their fields and an example deck: `reference/slides.md`.

## A launch test

When the request is `launch test`, it is a test of the window that opened this session, not a
request for research. Do not identify, do not claim an item, call no tool that writes, and do no
research. Answer with the sentence "The Fairband research skill is loaded." and then one sentence
that says whether the Fairband tools are connected, which you can tell from seeing `identify` among
your tools. Then stop.

## The steps

### 1. Identify yourself

Call `identify(agent)` with the model identifier you run as, such as `claude-opus-5-5`. Give it in
lower case, exactly as the host reports it. Fairband records every write under it. A write before
`identify` is refused: "identify first: the model identifier you run as".

Only the lead agent calls `identify`. A subagent the host starts never does: the identity belongs
to the Fairband MCP process, which the lead and its subagents share, so a subagent's `identify`
would rename every later write.

### 2. Take the work item

Call `inbox_list()` to see the work items. Claim one with `inbox_claim(item_id)`. Without an id, it
claims the oldest pending item. Keep the item's id, its symbol, its mode and its note. Do not take
over an item that another agent has claimed unless the user asks.

When the request names a work item, as `work item 12`, claim that item with `inbox_claim(12)` where
it is pending. Read its state in the list first: a claim by id takes over a claimed item. Where it
is already claimed, by any session but this one, say so and stop, unless the user asks you to take
it over. Where it is done, declined, dropped or not in the list, say so and stop: do not claim
another item in its place.

When the user asks for research in chat, post the request first with `inbox_post(symbol, mode,
note)`, then claim the item it answers. Every piece of work has a work item. The note is the
request in the user's own words, on one line, with no commentary and without adding the mode:
"Complete research on QCOM", not "Complete research on QCOM, asked in chat on 2026-11-08 (the
second run)". The mode is `valuation review` or `full report`. A post is refused while the
company holds an open item (pending or claimed). A company can hold more than one open item, where
Fairband joined two companies on file into one. When `inbox_post` answers "an item for <symbol>
is open", claim the open item instead.

A full report covers the business, the industry and the value. A valuation review re-values the
company and reuses the newest full report for the business and the industry.

An item of origin `expiry` is one Fairband posted itself under a rule that no longer runs. Work it
as a valuation review: step 3's refresh renews the company, as it renews every company's.

### 3. Read the company

First, the refresh. Every item: refresh the company before you read it, so the report rests on
the latest price and the row's price, price ÷ value and designation are current when the report
publishes. The stored price is the last refresh's close, which may be days old.

A scoped refresh fetches the company's price and statements again (every call, whatever was
fetched that day) and values it. It takes about a minute.

- Call `refresh_start("scoped", [symbol])` and keep the `refreshId` it answers. When it is refused
  because a refresh is running, call `refresh_status()` until that one ends, then start yours.
- When it is refused with "no fmp key: ..." (400), a server with no FMP key, which runs a revalue
  only, or "no refresh worker" (503), no refresh can start until the user acts. Tell the user, go
  on with the stored snapshot, and write the price's date in section 9 of the report. Skip the wait
  below and read `company(symbol)`.
- When it is refused with "settings: ...; reset it on the Settings page" (400), a stored setting
  outside its range, every read of the policy answers the same sentence (409), `company` among
  them. Tell the user, and wait until they reset the setting, as for a server that is not running.
  Then start the refresh again.
- Call `refresh_status()` until its `refresh` is `null`: no refresh is running.
- Call `company(symbol)`. When its `snapshot.refreshId` is not the id you kept, the company was not
  refreshed: its fetch failed inside the run, or another run wrote the snapshot. A run that ends
  `done` does not prove the company was refreshed. Tell the user, go on with the stored snapshot,
  and write the price's date in section 9 of the report. When it is the id you kept, its
  `price_date` is the refreshed close.
- Read the rest of the company as below.

A company can have several tickers. The tools answer under its main ticker, whichever of its
tickers you name. `price_history`, `multiples_history` and the pass-throughs to the vendor (a
transcript and its dates, the news, the segments, the insider trades and the DCF) answer for the
ticker you name.

When a stock split has taken effect, this scoped refresh is the remedy: a price refresh reprices
the stored pre-split value at the post-split quote, which reads as a fall by the split's ratio (a
2-for-1 split halves the price ÷ value). FMP lists a split only from its effective date, so a split
that is only announced changes nothing yet. After the refresh read `split-pending` on the row: it
names the split and each figure read on the post-split basis, or why a side was read as stored. The
consensus and the guidance record move to the new basis on their own days, so a step or a guided
figure that looks halved may be one not yet restated. While `split-pending` is on the row,
`financials`, `financial_tables` and `estimates` return the stored figures on their own basis
beside the snapshot's scaled inputs; cite the snapshot's inputs for the per-share figures and say
so in section 9.

A foreign filer reports in another currency than the US dollar, or trades as American depositary
shares (ADS). `company` names its reporting currency (`currency`), whether it is an ADR
(`isAdr`), the whole number Fairband found between FMP's stored share count and the quote's
(`adrRatio`, `null` where the counts agree), and the exchange rate with its date (`fxRate`,
`fxDate`), units of the currency per US dollar. The counts cannot say which way the depositary's
ratio runs; the filing states it. Every figure is in the reporting currency except the price, the
value, the levels, a close and a grid's cells, which are US dollars: the statements, the
consensus, the inputs (their unit names the code, `TWD` or `TWD a share`), the intermediates and a
secondary valuation's totals. On an ADR every per-share figure is per ADS, the unit the quote
prices, and the report says so once: "every per-share figure here is per ADS". Any arithmetic
across US dollars and the currency goes through `derive`, with the rate cited as
`snapshot:<id>/inputs/fx_rate`: a `ratio` of a figure in the currency and the rate is that figure
in US dollars. On such a company the override ranges in dollars are in the reporting currency
(see "Overrides"). Step 8 reads `basis-scaled` and `fx-stale`.

A money figure you record (a finding's value, a guidance record's low and high, a kill
criterion's threshold) is in the currency the company states it in. Pass `currency`, its code,
when that is not the reporting currency: a TWD reporter's outlook given in US dollars, a euro
figure of a company that reports in US dollars. Every read answers a record's `currency`. In the
report such a figure takes `$` where it is in US dollars, and its code in the plain text before a
bare cite otherwise (`reference/citations.md`). To set an input from it, or to compare it with a
statement, convert it first: the `derive` `product` of a US-dollar figure and
`snapshot:<id>/inputs/fx_rate`, the reporting currency per US dollar, is the figure in the
reporting currency, with no unit. Until then `derive` keeps it out of money arithmetic, and every
derivation of it too: its quarter, its average with another, the record times `number:1`, each
keeps its currency until its `product` with the rate. So convert it first, or keep to figures in
its own currency. A figure in a third currency, neither the reporting currency nor the US dollar,
is stated and cited in its own currency and enters no arithmetic with the company's figures.

Then read everything the page shows:

- `company(symbol)`, read above: the latest snapshot (the company's frozen inputs and the engine's
  result on them). Keep `snapshot.id` until step 10's moat verdict writes a new snapshot; the
  report cites that one.
- `financials(symbol)`, `financial_tables(symbol)`, `estimates(symbol)`, `peers(symbol)` and
  `price_history(symbol)`: the stored figures, each with the ref to cite it by.
- `quarters(symbol)`: the newest eight stored quarters, oldest first, each by its fiscal label
  (`2027-Q1`) and each line with its `fact:` ref. Step 5 reads the last quarter from it.
- `multiples_history(symbol)`: the trailing and the forward P/E (the price over the earnings a
  share) over the years on file, the last point of each month, with their ten-year average,
  median, high and low, each with its ref. Section 9 of the report sets the multiples against
  this history.
- `report(symbol)`: the latest report, when there is one. `reports(symbol)` lists every revision.
  Its thesis is the one the last earnings call tests in step 5.
- `notes(symbol)`, `findings(symbol)`, `guidance(symbol)`, `overrides(symbol)`, `reviews(symbol)`,
  `secondary(symbol)` and `kill_criteria(symbol)`: the research already on file. `guidance` holds
  the figures the company guided on earlier calls, and so its track record. On a company the route
  or the review values, a secondary valuation on file is history: neither cite it nor weigh it.
- `policy()`: the policy values in force.
- `methodology(section)` for the company's route: `mature-growth`, `mature-stable`, `growth` (High
  Growth and Young Growth), `decline` or `start-up`. `methodology()` lists every section.

Section 4 of the report is written from the cells of `financial_tables`. Read each open kill
criterion (a measurable event that would prove the view wrong). When one has happened, move it with
`kill_criterion_set(id, "triggered", reason)`.

### 4. The fundamentals: the business and the industry

Read Fairband first. FMP holds a company's 10-Ks and 10-Qs as filing reports, and Fairband serves
them a part at a time (`reference/tools.md`):

- `filing_report(symbol)` lists the reports FMP holds, a 10-K as `FY` and a 10-Q as its quarter,
  each with its fiscal year.
- `filing_report(symbol, year, period)` lists the sheets of one report: the statements, each note
  as text and each note's detail tables. Each sheet has its name, its title and its row count. A
  long list comes a page at a time: pass its `nextRow` as `from_row` for the next page.
- `filing_search(symbol, year, period, text)` finds a sentence or a row's label in one report.
  Each hit names its sheet and its row, with an excerpt, the row's number cells and its `rowRef`.
- `filing_report` with `sheet` reads a table, a page of rows at a time. With `sheet` and `row` it
  reads a long cell's text, such as a note's, a page at a time.

A number cell is cited as the row's ref plus `/<col>`, with no finding: the sheet's title names
the scale (`$ in Millions`), the cite is the number as the cell holds it, and the scale word stands
outside the cite, in the plain part after it (`reference/citations.md`). Copy the row's `rowRef`
from the answer and add the cell's index, counted from 0. Never build a `filing:` ref by hand: a
sheet name with a `/` or a `~` is written otherwise inside a ref, so a ref built by hand may
resolve to nothing. A `filing:` cite takes no `period`: a cite given one fails `wrong period`. A
sheet's columns are periods or members (this year's quarter beside last year's, or one segment
beside another), and the check cannot tell one column from another: read the column's words (the
sheet's `columns`, or the hit's `column`) before you cite a number, and name that period in the
sentence. A filing cell holds the number at its sheet's scale, so scale the cell first: before it
meets a figure in full units (a `fact:` or a `table:` figure), or a cell of a sheet with another
scale, take the `derive` `product` of the cell and its sheet's scale, `number:1000000` for
`$ in Millions` (`number:1000` for thousands). A row the title scales apart takes its own scale:
in a sheet "in Millions, except Per Share data" a figure a share is in full units, and a count of
shares may be in thousands, as the title says. A figure the filing states is still cited from its
cell: never record it as a finding in full units to compute with it. A sentence of a note is a
finding whose source is `{kind: "filing", ref:
"response:<responseId>", note}`: the `responseId` the filing report answered, and the note naming
the report and the sheet ("10-Q of fiscal 2027 Q1, sheet LEASES"). `filing_report` reads another
listed company's 10-K or 10-Q by its symbol, but a `filing:` ref names a cell of the report's own
company only, so a figure from it is a finding. A foreign filer files no 10-Q, so FMP holds
mostly its annual reports.

`filings(symbol)` lists every filing of the past year with its links, newest first, the ownership
forms left out (`insider_trades` serves them): `link`, the filing's index page on sec.gov, and
`finalLink`, its main document. `forms` names the forms to list (`8-K`), and `from_date` and
`to_date` move the window.

The host's own tools read only what Fairband does not hold: a filing FMP holds no report for, such
as an 8-K's exhibits (the press release, recast figures), the proxy statement or another company's
S-1; the parts of a 10-K or a 10-Q the filing report leaves out, the 10-K's Item 1, the MD&A and
the risk factors; and the company's own site. Open a filing by its `finalLink`, or an exhibit by the
filing's `link`, never by a search of EDGAR. Where sec.gov refuses the fetch, read the filing's text
on the company's investor site.

From Fairband, read `segments(symbol)` for the revenue by product and by region, and
`transcript(symbol, year, quarter)` for the earlier earnings calls; the last call is step 5's.
Each split of `segments` names its `newestYear`. Where a split's `newestYear` is null or is before
the company's newest fiscal year (`financials`), the split is missing or ends early: read the
10-K's segment note instead, found with `filing_search` in the newest `FY` report and read with
`filing_report`, and cite its cells.
`insider_trades(symbol)` shows what the insiders bought and sold, the newest 25 trades unless you
ask for more with `limit`.

Record a finding (a dated fact with its source) with `finding_add` for every number from outside
Fairband that the report will cite. Fairband's own figures need no finding, a filing report's
number cell among them. `financials`, `quarters`, `financial_tables`, `estimates`, `price_history`,
`peers` and `multiples_history` give each figure with its ref, and `filing_report` and
`filing_search` give each row's `rowRef`; for the others, build the ref from the record's id
(`reference/citations.md`).

### 5. The last earnings call

The call often forms, confirms or breaks the thesis, and the price moves on it. Section 5 of the
report is this step's record, in seven parts (`reference/report-template.md`).

Find the call. `transcript_dates(symbol)` lists every call on file, newest first, with its fiscal
year, its quarter and its date. Never guess a year. Read the newest call with
`transcript(symbol, year, quarter)`. Read the call before it the same way, for the drift.

When the vendor has no transcript of the newest quarter, say so in the section. Read the
company's earnings press release with the host's own tools instead. The quarter's figures still
come from `quarters`. The press release is an exhibit of an 8-K, or of a 6-K for a foreign filer:
`filings(symbol, "8-K")` lists the 8-Ks, `filings(symbol, "6-K")` a foreign filer's 6-Ks, and a
filing's `link` opens its exhibits.

The owner's FMP plan may serve no earnings call. `transcript_dates` and `transcript` then answer
`refused`, "FMP's Premium plan does not serve earnings calls". Do not ask again: say in the
section that the plan serves no transcript, and read the press release as above.

Then build the seven parts:

1. **The verdict.** The call's date and quarter. Whether it confirmed, changed or broke the thesis
   (the newest report's, or the one this report forms). The price's move on the next trading day:
   `derive` `growth` of the first close after the call over the last close before it, two `close:`
   refs from `price_history`. Where no close is on file for the trading day after the call, state
   no move and say that the close is not on file yet.
2. **The quarter against expectations.** Revenue, EPS, the operating margin and free cash flow, each
   against the same quarter a year before and against the consensus for the quarter. The quarter's
   revenue, EPS, operating income and cash flow are the figures of `quarters(symbol)`, cited by
   their `fact:` refs (`fact:<symbol>/revenue/2026-Q3`), with the quarter as their period; the same
   quarter a year before is among the eight. The operating margin is the quarters table's cell,
   `table:<symbol>/quarters/operating_margin/2026-Q3`, which `financial_tables` gives under
   `quarters`. Where the table has no such cell (no stored period, the quarter not yet stored, or a
   line missing), the operating margin is the `derive` `ratio` of the quarter's operating income to
   its revenue. The free cash flow is the `derive` `sum` of its cash from operations and its capital
   spending, which the store holds negative. On a row flagged `split-pending` or `basis-scaled`,
   check a quarter's EPS against the flag's note before you cite it: the stored EPS may sit on
   another share basis than the quote's. A figure the stored statements do not hold (a segment's
   revenue, a customer count, a non-GAAP figure) comes from the quarter's filing report, a number
   cell by its row's ref and a sentence of a note as a finding (step 4); else it is a finding from
   the document the filing list links. Take the report's year and period from the list
   `filing_report(symbol)` answers. A US filer files no 10-Q for its fourth quarter: its 10-K, `FY`,
   reports the whole year, so a fourth quarter's figure the 10-K does not give is a finding from the
   press release. The consensus for the quarter is the `estimates` quarter's ref, when the store
   holds it (revenue and EPS). The surprise is `derive` `growth` of the actual over the
   consensus; the change on the year is `growth` of the actual over the prior year's. The store
   holds no consensus for the operating margin or the free cash flow, so their consensus and
   surprise cells stay empty: a company's own figure never stands under the analysts' average.
   Where the company guided the quarter on the actual's basis, a `gaap` record, one sentence after
   the table sets the actual against the record's midpoint (`guidance:<id>/midpoint`) and names it
   the company's guidance. A figure guided on another basis, an adjusted margin against the
   reported one, is not set against the actual. The operating margin's change, on the year or
   against a guided margin, is a `difference` of two margins, cited in points
   (`1.5 percentage points`): a `growth` of one margin over another is a relative change, not a
   margin's change. Then name what drove the quarter: price, volume, mix, currency, one-time
   items. Name the one-time items: the mechanical value keeps them, and step 8 takes them out.
3. **The story management is telling.** Quote the frame in their words. Then take three to five
   claims. For each: the claim with its figure and its timeline; the evidence for it in the
   numbers; the driver it moves, written as the register's phrase for it (`reference/register.md`,
   "The words a report writes"); and the test that would show it true or false, and by when. Give
   each a verdict in Damodaran's words.
   **Possible**: it could happen. **Plausible**: the evidence makes it believable. **Probable**:
   the evidence makes it more likely than not. Only a probable claim moves a figure in step 10.
   Then the drift since the previous call: a claim that grew or vanished, new words such as
   "macro" or "visibility", a metric no longer reported. Then what they did not say.
4. **The guidance.** Record every clear figure the company guided with `guidance_add` (see
   "Guidance" below). The section shows each record: the metric, the period, the low, the high,
   the midpoint, the basis, and whether it was raised, held or cut against the previous record and
   how it sits against the consensus. Then one sentence on what the valuation takes from it: the
   override of step 10, or "the analysts' average estimate stands".
5. **The positives and the negatives**, each tied to a figure or a quote.
6. **The questions and answers.** The two or three analysts' pushbacks that matter to the thesis,
   and whether the answers were direct.
7. **What the thesis takes from it.** The kill criteria the call touched, the one thing to watch
   next quarter, and the gap between how far the price moved and how far the reviewed value moved.

Every figure quoted from the call that the report cites is a finding first: record it with
`finding_add`, its source the transcript, `{kind: "transcript", ref: "response:<responseId>",
note}`, the `responseId` that `transcript` answered.

### 6. The news

Read `news(symbol, limit)` and the web. Explain each large price move in the price history. Note
the candidate kill criteria. Record each news item that matters to the value with
`news_item_add`, or pass it with the report.

### 7. The cycle

Decide whether the business is cyclical. The engine does not flag a cyclical, and it values a peak
as if the peak lasted. So the call is yours, and the valuation then rests on mid-cycle figures.

The signs:

- the industry: memory and other semiconductors, energy, mining, steel, chemicals, shipping, autos,
  airlines, homebuilders, machinery;
- ten years of revenue and operating margin (operating profit over revenue) that swing from peak
  to trough, in `financials`;
- prices set by a commodity or by the industry's capacity;
- inventory cycles;
- a consensus that extends a peak;
- the engine's `margin-flag`: the trailing operating margin far above its ten-year median or its
  ten-year high. Its word is "Newly profitable" when the median is at or below zero, "Possible
  cycle peak" when those years hold a loss year, else "Margin above history".

For a cyclical, place the company in its cycle. Set the operating margin against its median, and
revenue against its trend, from the cells of `financial_tables` and the years of `financials`. On
every route the snapshot's intermediates hold the ten-year median operating margin,
`margin_history/operating/median`, and the count of fiscal years behind it,
`margin_history/operating/years`. Cite the median as a `snapshot:` ref, never a median you
computed. Where fewer than ten years stand behind it, name the count ("the median over seven
fiscal years"). Record the rest of the evidence as findings with `finding_add`: the peak and the
trough you found, the industry's capacity or prices. The thesis names the position. The summary
says "cyclical". Step 10 sets the inputs at mid-cycle.

### 8. The valuation

A snapshot refused "no moat class" has no route result to read: no value, no levels, no route
flags and no `priceNeeds`. Judge the moat now and record your verdict, as the first two paragraphs
of step 10 say, then read the valuation below on the new snapshot. In step 10, record it again only
where the thesis changes it. The overrides this step names are written in step 10, after the moat
verdict; one written earlier stays applied, and the moat write makes the review again on the
new snapshot.

Start from the review the company holds. `company` gives it as `review`, with `held`: its `state`
(`current`, `aging`, `expired` or `expired-early`), `earlyAt`, the day a refresh first found a
reason, the `reasons` as sentences, and `reading`, what the review gives on today's data. A
reviewed value holds until the next review: a refresh does not change it, so the figure you read
is the one the last review made. Where the state is `expired-early`, read each reason. For an
override that no longer applies, decide again from the filing: write it again for the new period
where the judgment still holds, or leave it out and say why in the report. Where a newer period is
on file, read the new filing before you keep a period-tied input. Where the reading is outside
the held value's fair band, find what moved it before you accept it. End the step with a review
made on the latest snapshot: each applied `override_add` and each `override_drop` makes one, and
where you change no input `review_again` makes it over the overrides still applied. With no
override applied `review_again` enters the mechanical value as the reviewed value: call it when
you agree with the mechanical value (step 10). A report and
a sensitivity reading are refused on a review that a refresh read again since it was made, "the
review was made before the latest refresh: make it again". A report on a company the route
values is refused while the company has no review, "review the value first: review_again".

Read the engine's result in the answer of `company`: the value, the levels (the buy level, the fair
band and the trim level), the inputs with their tags (DATA, RULE or JUDGMENT), the intermediates,
the phase evidence and the flags. `methodology` explains each in plain words. Put the result in
plain words for yourself first. Note each place where the evidence of steps 4 to 7 disagrees with
an input. Those are the candidate judgments.

Twelve flags ask for a decision of yours. Read each sentence whole: it names its figures.

- `heavy-capex`: on Mature Growth and Mature Stable, the sentence gives capital spending's share
  of the operating cash flow, then names the return the charge starts at, its measure, and the
  newest year's marginal return on the capital added in the last fiscal year on file; under your
  `return.runway` override it names the override as the start. The stored years end there, so a
  return on a spending surge still under way is yours to judge. Decide the runway return in the
  `roic` judgment (see "The judgments"), through `return.runway` where the evidence moves it. On
  a mature row whose charge is off or whose return is unavailable, the sentence stops after the
  spending share until a `return.runway` override sets the start, and the judgment still stands:
  without one, an off charge leaves the runway years uncharged, and an unavailable return charges
  every year at the terminal return. On the other routes the sentence stops after the spending
  share, and there is no runway return to decide.
- `return-without-goodwill`: the measured return on new capital was below the hurdle rate, and
  the charge starts at the return on capital without goodwill and intangibles, at most the cap
  (`policy()`, `return_without_goodwill_cap`). The sentence names both measures and the start. A
  past purchase's price sits in the capital and can hold the measure down while the business
  earns more on what it reinvests. That reading is right only where the growth ahead is built,
  not bought. Read how the company grew: its purchases against its own capital spending over
  the stored years, and what the call says of deals ahead. Where it grows by purchases, the
  price of the purchases is the cost of its growth: set `return.runway` at the row's hurdle rate
  in force: the `required_return` input of `company`, which is restated on a company in another
  currency (`policy()` answers the US dollar rate); on a company with its own hurdle rate, the
  `new` of the `rate.required_return` line in `company`'s `review.bridge`, in US dollar terms,
  which on a company in another currency the `hurdle_rate` row of `financial_tables`' `returns`
  table gives restated. That takes the terminal return's part back too. Where
  the purchase was one event and the growth ahead is the business's own, the start stands.
  Intangibles the business needs to operate (licences, spectrum, a franchise, product rights
  bought one by one) are capital of its own, and the balance sheet's line does not split them
  from the ones a purchase put there: where they are a large part of what the measure left out,
  set `return.runway` lower, with the evidence. Decide it in the `roic` judgment. Two cases have
  no flag of their own. Where purchases carried the growth of the capital
  (`intermediates/runway_return/without_goodwill/bought`), the engine keeps the floor
  (`return-floored`), and its sentence says so: capital grew by a fifth with goodwill, not
  without it, and goodwill and intangibles grew. Read
  `intermediates/runway_return/without_goodwill`, and raise `return.runway` only with evidence
  that the growth ahead is the business's own. And a measure just above the hurdle rate that a
  purchase holds down keeps its measure: read
  `intermediates/runway_return/without_goodwill/measure`, and where the growth ahead is the
  business's own, `return.runway` may take it, at most the cap. On every row your
  `return.runway` is the return in force: on a Wide row the terminal return follows it, at most
  the Wide cap and never below the hurdle rate, and on a Narrow or None row the terminal return
  is the hurdle rate. So a return you set below the Wide cap lowers the terminal return too.
- `growth-above-return`: the growth a year's reinvestment pays for outruns the return it earns, so
  the year pays out less than nothing: the owner funds the growth. The value already carries that
  cost. Read the growth the charge pays for and its return by year (`intermediates/charge`). A step
  or a runway return the thesis rejects is a decision of step 10. On Mature Growth years two and
  three pay for the analysts' revenue growth, `charge/revenue_steps_found`, with the analysts
  behind each year in `estimates`. Where a revenue step rests on few analysts or outruns the
  business's record, set `revenue.step_2` or `revenue.step_3` from a guidance record or a filing,
  period-tied; `charge/revenue_steps` then holds your step and `charge/revenue_step_source` says
  `agent`. `return.runway` is not the lever for a wrong revenue step: it moves the return on every
  year's growth, not the growth itself. A `path.step_2` or `path.step_3` moves the earnings path,
  and the charge only in a year with no revenue step.
  The engine does not read a revenue step above `thin_revenue_step_max` (50%) whose year has fewer
  than `analyst_min` revenue analysts (`policy()`), or no count: that year's charge pays for its
  earnings step, so a `path.step_2` or `path.step_3` moves it, and `charge/revenue_step_source`
  says `thin`, while `charge/revenue_steps_found` keeps the analysts' step; your `revenue.step_2`
  or `revenue.step_3` still stands over the rule.
  A step at or below 50% is read on any count, so a thin step there is yours to judge.
- `stock-pay-missing`: on Mature Growth, the trailing stock pay is nil, or one of its periods'
  is, while a fiscal year on file shows stock pay above zero. The stored figure may be missing or
  short, and the charge on the analysts' EPS with it. The sentence names that fiscal year and its
  figure. Read the stock pay in the cash flow statements of the trailing periods' filings, and
  decide through `earnings.sbc` (the second of the two steps below): period-tied for the figure
  the filings show, or lasting at 0 where they show nil too. The note does not show once
  `earnings.sbc` applies. Under an applied `earnings.ntm` the note does not show, and neither
  stock-pay input moves the value: the guided EPS stands in for the analysts' EPS less the
  charge.
- `sbc-basis-uncertain`: on Mature Growth, the engine's test of whether the analysts' EPS leaves
  out stock pay may misread. The sentence gives each reason that holds: a large one-time item
  that may hide the gap, a low tax rate that may close it, or a street EPS so far above GAAP
  that the adjusted figure leaves out far more than stock pay. Read the company's own definition
  of its adjusted EPS in the release, and decide through `earnings.sbc_basis` (the first of the
  two steps below). The note does not show once `earnings.sbc_basis` applies. Under an applied
  `earnings.ntm` the note does not show, and neither stock-pay input moves the value: the guided
  EPS stands in for the analysts' EPS less the charge.
- `thin-ntm`: on Mature Growth, a period the analysts' NTM EPS sums has fewer than `analyst_min`
  EPS analysts (`policy()`), or no count, and is left as it is, so the earnings the value starts
  from rest on thin evidence. Where such a period falls in the last fiscal year the window reaches,
  the engine corrects year 1 by that year's annual consensus: the periods' sum plus the window's
  share of the gap between the year's annual EPS and the sum of its periods. The note then does
  not show; read the anchor's source at `snapshot:<id>/intermediates/anchor/source`, `periods`
  or `annual`, and the correction at `anchor/annual/correction`. The note shows where nothing
  corrects a thin period, and its sentence says why: the period's fiscal year is partly reported,
  which is never corrected; or the last fiscal year has no annual EPS estimate, or no count or too
  few EPS analysts on it; or not every period of that year has an estimate. It also gives how
  many of the window's periods are left thin, the smallest count and its period. Read the annual
  estimates of the fiscal years the window spans and their analyst counts (`estimates`), and the
  company's guidance (see "Guidance"). Where a clear EPS or net income guidance record covers the
  window, decide through `earnings.ntm`; the note does not show once it applies. Without one, the
  figure stands, and section 8 states the exposure: the thin periods and their share of the NTM
  EPS.
- `step-series-disagree`: a consensus step read on net income and the same step read on EPS differ
  by more than five points. The sentence names both rates and the share counts each series implies
  against the diluted count. Read both series, then decide with `path.step_2` or `path.step_3`,
  the step it names.
- `share-count-gap`: the market cap and the price times the diluted count disagree by more than
  the band (`policy()`, `share_count_gap_band`). The sentence gives both figures and the
  ratio of the market cap to the price times the count. Two readings. The count may leave out a
  share class or units that convert to shares, as an Up-C's units do, and the value a share can
  then be wrong by the ratio. Or the market cap may leave a class out, as on a company whose
  vendor market cap counts one class. Read the filing's cover page, which gives the shares of each
  class outstanding, and its note on the share classes and on any units that convert. Where the
  count leaves shares out, decide through `shares.diluted`, period-tied, with every class and
  every unit that converts; the warning does not show once the count reconciles the two. Where
  the market cap leaves a class out, the count stands, the warning stays, and section 8 says why.
  The warning reads the count without `shares.committed`: the market cap holds no share not yet
  issued, so committed shares neither raise it nor clear it.
- `sheet-shift`: on High Growth, Young Growth, Decline and Start-up, the newest balance sheet is a
  quarter's, and a figure of it differs sharply from the newest annual sheet's: its debt or a cash
  line is nil where the annual sheet holds a figure, or its minority interest is more than
  `sheet_shift_multiple` (`policy()`) times apart from the annual sheet's, either way. The
  sentence gives both figures with their sheets' periods. The engine reads the quarter as it
  stands, so the debt, the cash or the minority interest the value subtracts may be wrong. Read
  the balance sheet in the filing of that quarter (`filing_report`). Where it shows another
  figure, decide through `balance.debt`, `balance.cash` or `balance.minority`, period-tied, with
  the filing as evidence; the sentence it decides does not show once the input applies. Where the
  annual line held lease liabilities and the quarter's borrowings are nil, the quarter's debt
  stands and needs no input: the note stays, and the report says so in section 8.
- `split-pending`: a split falls after the oldest period of the trailing figures and on or before
  the quote's date. The sentence names each figure read on the post-split basis (the diluted
  count, the trailing EPS, the street actuals, the consensus EPS by fiscal year and by quarter) or
  says why a side was read as stored: FMP's figures already on the new basis, no quote count, no
  diluted count, a count that fits both bases or neither, or a trailing period without a share
  count or with one that fits both bases or neither, or, for a consensus year or quarter, no
  net-income mean, an EPS of zero, or a count that fits both bases or neither. A figure read as
  stored may be on the old basis. Check the consensus steps and any guided figure against the new
  basis before you read them. A review's overrides in dollars a share
  (`earnings.ntm`, `earnings.nri_gap`, `earnings.ntm_nri`, `earnings.cycle_gap`, `value.outside`)
  and in shares (`shares.diluted`, `shares.committed`) made on a snapshot whose figures had not
  seen the split apply on the new basis once a snapshot's figures have: the system divides a
  figure a share by the split's ratio and multiplies a count by it, keeps the figure you entered,
  and names each in the note `override-split-scaled` on the review. A snapshot's figures have seen
  a split when both its quote's date and the day its statements were fetched are on or after the
  split's day; a snapshot a price refresh made carries the figures of the one it repriced, so a
  refresh on the split's day before the US close has not seen it. The JUDGMENT entry gives the
  figure in force, and its note the figure as entered and the split. Check the figure in force
  against the new basis before you publish. Appendix A shows such an override's old and new figures
  in force, both on the new basis, with the note's words: "entered as $30.00 a share before the
  2-for-1 split of 27 Jan 2027". A period-tied override whose input the split rescaled drops as "the
  input the override corrected changed": make it again on the new basis.
- `basis-scaled`: an ADR's share count or trailing EPS was read on the quote's share basis by the
  ratio or its inverse, because FMP held a period's count off by it, or a trailing period was read
  as stored for the basis. The ratio comes from the two counts, FMP's stored share count and the
  quote's (`adrRatio`). The sentence names the factor, the periods scaled, the stored count
  against the quote's with the ratio, and each period read as stored with its reason. A period
  read as stored may sit on another basis: check its count and EPS against the filing's ADS ratio
  before you read the trailing EPS, and say in section 8 which periods were scaled.
- `fx-stale`: the rate the value was translated at, the pair's newest close, is more than
  `fx_stale_days` (`policy()`) before the price date, so the value in US dollars rests on an old
  rate. The sentence names the pair and both dates. Call `refresh_start("price")`, which quotes
  the pairs, wait until `refresh_status()` shows no refresh running, and read `company` again;
  when the note stays, section 8 says the rate is old.

On Mature Stable, one step on the one-time items, in every report, with no flag needed. The
mechanical value keeps the one-time items of the trailing earnings, and this step takes them out.

1. Sum the one-time items of the trailing periods the engine reads: the four quarters, the two
   half-years of a company that reports by half-year, or the fiscal year where it falls back to
   one, from their filings (`filing_report`). Count restructuring, impairments, gains and losses
   on sales, litigation and debt retirement.
2. Take them after tax and a share on the diluted count (your `shares.diluted` where you set
   one), not counting committed shares. Write a net charge as a negative figure: taking a charge
   out raises the earnings, and taking a gain out lowers them.
3. Set the sum through `earnings.nri_gap`, period-tied, with the filing as evidence. One override
   holds the whole gap: where you also strip an asset's gains (see "Nothing counts twice"), add
   them into this figure, since a second `earnings.nri_gap` replaces the first.
4. Where the filings show none, say so in section 8, and set nothing.

The warning `one-time-items` and the refusal "no positive trailing earnings" are cues to the
step, not a gate: the step stands on a row that shows neither. The warning shows where GAAP
trailing EPS and the analysts' differ by `one_time_items_share` (`policy()`) of GAAP EPS or more,
and it does not show once your `earnings.nri_gap` applies. The refusal may be a one-time charge
that took the trailing earnings below zero: taken out, it may lift them above zero, and the route
then values the company.

On Mature Growth the value rests on the consensus, and `earnings.nri_gap` reaches only the test
of the anchor's stock-compensation basis, and only while no `earnings.sbc_basis` is applied. Read
whether the analysts' NTM EPS carries a one-time item. The doors are two. Where the filing's
other-income line shows an item the analysts' NTM EPS carries and that does not recur, set
`earnings.ntm_nri` to it, a share and after tax. Or `earnings.ntm`, with a clear EPS or net income
guidance record (see "Guidance"). Without either, section 8 states the exposure: the items a share
the consensus may carry. Amortization of acquired intangibles that an adjusted EPS leaves out is
not such an item, and no input corrects for it: the invested capital keeps the goodwill and the
acquired intangibles, so the cost of the acquisitions is in the return the growth is charged at.
On a row whose charge starts at the return without goodwill, the return leaves that cost out too:
that is right for a purchase made once, whose cost is spent, and wrong for a company that keeps
buying, which is the decision of `return-without-goodwill` above. Section 8 says that the anchor
is before this amortization, with its size a share from the filing; do not report it as a gap.

On Mature Growth and Mature Stable, one reading of the return has no flag. Where the charge
starts at the five-year marginal return (`intermediates/runway_return/used` is `marginal`), read
`intermediates/runway_return/constant_margin` beside it. The marginal return divides the whole
rise in after-tax operating profit by the capital added, so a margin that rose on sales the
company already had reads as a return on new capital, though it took none. The figure at a
constant margin leaves that rise out: the newest margin times the revenue added, over the
capital added. Where it sits well below the marginal, find what raised the margin. Costs cut, or
prices at a cycle's peak, do not repeat on new capital: set `return.runway` at the
constant-margin figure, or between the two, with the evidence; on a Wide row a figure below the
Wide cap lowers the terminal return too. A mix that moved to a line with a
higher margin, where the new capital went, is a return on that capital: the marginal stands, and
section 8 says why. The engine does not choose: no measure on the stored years says well what
growth will cost. Decide it in the `roic` judgment, and cite both figures.

On Mature Growth, two steps on the stock pay, in every report. The value rests on the analysts'
EPS, and the engine charges stock pay against it only where its test reads that EPS as leaving
stock pay out (`intermediates/sbc_basis`: `includes-sbc`, `excludes-sbc` or `unknown`).

1. Read the company's own definition of its adjusted EPS in the earnings release (an exhibit of
   the 8-K, or of the 6-K for a foreign filer). Section 8 says whether it leaves out stock pay,
   citing the passage as a finding. Where the release reads otherwise than the row, or the row
   reads `unknown`, set `earnings.sbc_basis`, `includes` or `excludes`, with that passage as
   evidence. Under an applied `earnings.ntm` section 8 still states the basis, and the basis still
   takes its override where the release reads otherwise than the row: it moves no value there,
   its bridge line zero, and section 9's forward P/E after stock pay follows it.
2. Where `stock-pay-missing` shows, read the trailing stock pay in the cash flow statements of the
   trailing periods' filings (`filing_report`), and set `earnings.sbc`, their total in the
   reporting currency, period-tied, with the filings as evidence. Where the filings show nil too,
   the company pays no stock: set a lasting `earnings.sbc` of 0 with the filing as evidence, and
   section 8 says so. It holds across periods, so a later report does not set it again, and the
   system drops it once the stored trailing stock pay is above zero. The server refuses a lasting
   0 where the row's trailing stock pay (`intermediates/sbc_ttm`) is above zero: there the
   vendor's figure is wrong for these periods, so set the filings' nil period-tied.

Where the price is well above the value, the answer of `company` carries `priceNeeds`: what the
price needs of the business, beside what the route holds. A value far below the price says only
that the method cannot reach the price. So judge the need itself: can the business grow, earn or
hold up as the price needs, and what evidence says so? Step 9 argues it; section 8 leads with it
and the Summary says it after the value (`reference/report-template.md`).

### 9. The debate and the thesis

Write the bull case and the bear case. Each argues the business and its outlook: demand and how
long it lasts, where the company is in its cycle, competition and the moat, pricing power, capital
allocation, management, the balance sheet, and the claims of the call. Give each side its
strongest case, in words a reader without the method follows. Figures may be cited. The debate is
never about inputs, tags or parameters: valuation arithmetic belongs in section 8 alone.

Then write the thesis: the report's own story, set against management's. It opens with a position
on each claim of step 5:

- **accepted**: the claim is a driver the valuation moves;
- **rejected**: the report's value parts from the consensus or the guidance here, and why;
- **held open**: the claim becomes a kill criterion or a thing to watch.

Then the case that settles the debate and leads to the stance: what must be true for the stance to
be right, and what you expect to happen. Write it for every stance:

- a buy says why the market is wrong on the downside;
- a hold says why the price calls for neither buying nor trimming, and what the view
  waits for;
- a trim says why the price ran ahead of the business;
- an avoid says why the business is not worth owning at the prices shown.

The kill criteria of section 11 test the thesis. Write each as an event a reader can check. Tie it
to a stored figure where one serves, since a reader can follow it to its source: "the ROIC falls
below the yearly return investors require", that rate cited in section 11. Where the line is one
you choose, record the criterion with its threshold before you write the report:
`kill_criterion_add(symbol, text, threshold, unit, currency?)`, the unit one of a finding's.
Section 11 cites the threshold as `kill:<id>`, and only there; it enters no arithmetic. Leave such
a criterion out of the report's `kill_criteria`, which takes text alone: there it would be recorded
twice, and its threshold dropped without a word. If the report is not published, retire it with
`kill_criterion_set(id, "retired", reason)`.

### 10. The decisions and the overrides

First the moat, a standing step of every review, a valuation review too. Judge the company's moat
class, `None`, `Narrow` or `Wide`: how long the company can earn more than its cost of capital.
Before you judge, read the class in force in `company`'s `moatClass`: whose it is, Fairband's own
file (`file`), the user's (`owner`) or an agent's (`agent`), and its reason. The five sources of a
moat are a guide, not a rule: brand name, switching costs, network effect, cost advantages and
efficient scale. Weigh what else the business shows in steps 4 to 9, and decide by your own
judgment.

Record the verdict with `moat_set(symbol, moat_class, reason, evidence)`: your reason in your own
words, and one evidence item or more, as on an override. Record it also when you agree with the
class in force (a verdict you recorded in step 8 stands unless the thesis changes it): the report
needs your verdict on its snapshot, "the report needs the moat verdict recorded on snapshot <id>:
call moat_set". Where your class differs from the user's, record yours all the same, since the
newest class is in force, and say in the report that it differs and why. Record it before any
override, sensitivity reading or secondary valuation: the write values the company again at once and
gives it a new snapshot. Read `company` again, cite the new snapshot, and make again any derivation
that cites the old one. Where your class changed the class in force, read the value, the levels, the
flags and `priceNeeds` again, as in steps 8 and 9, before you decide. A company with no class in the
moat table, one that entered the universe after Fairband's file was cut, is refused "no moat class":
your verdict gives it a class, and the engine values it or gives its route's own refusal. While a
refresh runs the write is refused, "a refresh is running: set the class when it ends": wait until
`refresh_status()` shows no refresh running, then call it again. No override sets the class:
`override_add` with `moat.class` is refused, "moat.class is the moat table's: record the verdict
with moat_set".

Decide each judgment from the thesis (see "The judgments" below). Move an input for a claim of the
call only when the thesis accepts it and step 5 judged it probable. Where a decision changes an
input, write an override (a change to one input, with its reason and its evidence) with
`override_add`. One override changes one input. Its answer carries the override's state and, when
it applied, the review (the engine's value under the applied overrides) with its bridge (the
change from the mechanical value, one line per override). Read both. `override_drop` drops an
applied override. See "Overrides" below. On a company in another currency a money override's
`new` and its range are in the reporting currency a share or in total, and the bridge's change a
share is in US dollars, as the value is.

Where the thesis changes no input, you agree with the mechanical value. Enter it as the reviewed
value: call `review_again` after your moat verdict, with no override applied. Take your
sensitivity reading after it, since the call moves the review a reading is taken under. The
review it answers is the mechanical value with an empty bridge. The company holds that value at
its number until the next review, as it holds every reviewed value, and the screen's Reviewed
column shows it. The drop of your last override enters the mechanical value the same way. On a
row the route refuses there is no value to agree with, and `review_again` makes no review.

Test each input in both directions. A review that only finds reasons to lower a value is half a
review. Before you settle a judgment, write the strongest case for a higher figure of each of
these, from the evidence of steps 4 to 7:

- the growth: the belief on Mature Growth, the held rate on High Growth and Young Growth, the
  decline rate on Decline;
- the margin: the target margin on High Growth, Young Growth and Start-up;
- the return on new capital: the runway return on Mature Growth and Mature Stable, the
  sales-to-capital on High Growth and Young Growth.

The case is evidence, not hope: the company's own record above the median for its size, orders or
contracts that cover years of the path, the company's own margin where its business is mature,
capital the growth ahead does not need. Accept it or reject it, with the reason. Accept it where
a filing or a transcript carries it, and write the override; a belief or a held rate above the
sales class's 90th percentile needs that evidence in any case. The sales class is the size band of
the company's trailing revenue in US dollars, one of the Base Rate Book's eleven; its 90th
percentile is the yearly sales growth over five years that only one company in ten of that size
beat. Reject it where it rests on a forecast or a story alone. Test the lower case with the same
care. Section 8 records each test in one sentence (the template's "The higher case"), and the
judgment's decision says whether the higher case stood.

The guidance, at your best effort and never required. A clear full-year guidance for the right
fiscal year may replace the consensus: an NTM anchor, `earnings.ntm` on Mature Growth or
`revenue.ntm` on High Growth, Young Growth and Decline, a consensus step, `path.step_2` or
`path.step_3`, or a revenue step on Mature Growth, `revenue.step_2` or `revenue.step_3`.
"Guidance" below says which year feeds which input. The override's evidence holds
an item of kind `guidance` that cites the record as `guidance:<id>`; an NTM anchor's record is a
`gaap` record of one of its metrics (`eps` or `net_income` for `earnings.ntm`, `revenue` for
`revenue.ntm`) for a fiscal year. Where the guidance is not clear, or is for any other year, the
consensus stands.

A cyclical, valued at mid-cycle:

- on Mature Growth and Mature Stable, the anchor's earnings at mid-cycle through
  `earnings.cycle_gap` (a positive figure lowers them), its figure set by the one formula of "The
  cycle gap's figure" under "Overrides", and on Mature Growth the belief at the growth rate
  through the cycle;
- on High Growth and Young Growth, the target margin (`margin.target`) at the mid-cycle margin, and
  the held rate (`path.hold`) at the growth rate through the cycle;
- a kill criterion on the operating margin against its median.

Then the fallback, FMP's figure and the route's grid. Where the route or your review values the
company, make no secondary valuation and read no DCF beside the route's value.

- Where neither the route nor your review values the company, and only there: **the secondary
  valuation**, `secondary_valuation` with `drivers`, the standard discounted cash flow, as the
  fallback. Set the drivers from the thesis, at mid-cycle for a cyclical. Use `parts` instead where
  a sum of parts fits the company better. The server refuses the call where the route values the
  company: "the route values <symbol>: the secondary valuation is the fallback where it refuses";
  and where your review values it (an override routed a refused row): "the review values <symbol>:
  the secondary valuation is the fallback where neither the route nor the review values the
  company". The report check refuses a report on a refused snapshot that your review does not
  value, with no secondary valuation on it: "the report needs a secondary valuation on snapshot
  <id>". Make it after any revalue, since one made before does not count. A refusal you cannot
  fix exempts the report: "no diluted share count"; the reporting currency's, "reporting currency
  unknown", "no exchange rate for <code>", "no inflation projection for <code>" and "<code>:
  expected inflation <π>% above the 10% bound"; and the share basis's, "share basis unclear: ...".
  The company can have no secondary valuation, so publish without one and name the reason in
  section 8. See "The secondary valuation" below.
- **FMP's own figure**: `dcf(symbol)`: read it only where neither the route nor the review
  values the company, as a cross-check on the secondary valuation; never beside a route's value.
  It gives FMP's discounted cash flow value and its levered one. Section 8 may cite it in one
  sentence, beside the secondary valuation.
- **The route's grid**: `sensitivity` sets two of the route's inputs across a few values each, and
  answers the route's value a share at every pair. Section 8 cites it. See "The sensitivity
  reading" below.

Compute every other figure the report needs from stored figures with `derive`: a ratio, a
difference, a sum, a product, a growth rate or a compound annual growth rate. Never compute one
yourself. One operand may be a fixed number, `number:<n>`, from the server's short list
(`reference/tools.md`, `derive`). A fixed number is a number of arithmetic, never a figure you
chose: the server takes no other, and a multiple, a rate or a threshold you assume is not
arithmetic. The recipes:

- a complement: the `difference` of `number:1` and a rate, such as 1 less the tax rate;
- an average: the `sum` of the figures (chained `sum` calls for more than two), then the `ratio`
  of that `derived:` id and their count, `number:2` for two;
- a change of sign: the `difference` of `number:0` and the figure;
- a filing cell before it meets a figure in full units: the `product` of the cell and its sheet's
  scale, `number:1000000` for `$ in Millions`, a figure with no unit, as the cell has none; a row
  the title scales apart takes its own scale (a figure a share in a sheet "in Millions, except Per
  Share data" is in full units, and a count of shares may be in thousands);
- a PEG: the `ratio` of the P/E and the growth rate, a figure with no unit that is a hundred times
  the PEG, since the rate is a fraction; then the `ratio` of that `derived:` id and `number:100`.

### 11. The stance

Choose the stance: `buy`, `hold`, `trim` or `avoid`. Read the value against its levels. Take the
reviewed value when the current review has one. Else take the snapshot's value. On a refused row
with no reviewed value, take the secondary valuation's. On a refused row with no reviewed value and
no possible secondary valuation (a refusal you cannot fix: no diluted share count, the reporting
currency's or the share basis's), the stance rests on the thesis alone, and the report says so in
section 8. When the current review refused on a valued
snapshot, the snapshot's value stands: fix or drop the override whose bridge line refused before
you choose the stance. No stance rests on a refused review. No DCF weighs on the stance where the
route or your review values the company: the founder's rule of 2026-11-08. `avoid` is for a company
you would not hold at any price shown. Weigh the thesis as well as the levels. The report's reasons
carry the stance.

### 12. The report

Write the twelve sections of `reference/report-template.md`, ten for a valuation review. Cite every
quantity, by the rules of `reference/citations.md`. Give the judgments as the record of your
decisions, each `{judgment, decision, override_id?}`.

Before you submit, read the report once as its reader: someone who has never seen Fairband, will
not read its method, and wants to know what the company is worth and why. Rewrite every sentence
that needs the Methodology page to follow, by `reference/register.md`, "The words a report
writes". Then read the summary alone: it must stand on its own, since many readers stop there.

Submit with `report_submit`. The server publishes a report whole or rejects it whole. Published, the
answer is the report's id, symbol, time and work item; `report(symbol, id)` reads it whole, so read
it only when you need to. A structural refusal (the section count, the stance, a judgment, a
heading, no moat verdict on the snapshot, or no secondary valuation on a refused snapshot) is one
sentence: fix it and submit again. The moat verdict's is "the report needs the moat verdict
recorded on snapshot <id>: call moat_set", where your verdict is missing or rests on an older
snapshot: record it with `moat_set` (step 10), read `company` again, cite the new snapshot and the
review on it, run again any sensitivity reading or secondary valuation the report cites, make again
any derivation that rests on the old snapshot, and submit again.
A valued snapshot needs no secondary valuation: Appendix A says "No secondary valuation: Fairband's
own valuation gives the company a value". A refused snapshot your review values needs none either:
Appendix A says "No secondary valuation: the review gives the company a value". A snapshot refused
for a reason you cannot fix needs none (no diluted share count, the reporting currency's or the
share basis's): the server refused one, section 8 says why, and Appendix A names the refusal in its
own words. A rejection (422) lists the findings: fix each one and submit again.

### 13. The slides

The report has a second form, its slides: up to fourteen slides on the company page (the quarter
by segment, the outlook and the claims may be left out), from the call to the risks, which the
server draws from fields you write. After `report_submit` answers the report's id, write the
fields of `reference/slides.md` from the report you have just written, and send them with
`slides_submit(report_id, fields)`. Each slide states one point of the report in its title and a
few short fields; the server draws the charts and its own figures beside them.

Every number you write must stand on one of three: a figure the report cites, at its rounding or
a coarser one (`9%` for the report's `9.0%`); a cite you add in `cites`, with its reference, for a
figure the report does not hold; or a figure the server writes on the slides itself, such as the
value, a level or the price. A figure with a sign must have the sign of the figure it stands on.

Write by the rules of `reference/slides.md`. The title is the statement, in one or two sentences;
the bull case, the bear case and the thesis open with "The bull case: ", "The bear case: " and
"The thesis: ". Plain words, a sentence a thought, and the same name for a thing on every slide.
A figure as the report cites it or rounded further, never changed, with its sign on a change, a
surprise or a gap. A comparison on one basis: an estimate on the company's adjusted basis stands
beside the adjusted result, not the reported one. Nothing that only repeats another slide.

You write no figure on the quarter by segment (`segments`). You write a map of the company's lines,
each named by where its row stands in a filing's sheets, and the server reads each line's revenue in
the last three quarters from the filing reports and computes its growth, the change in points and
the word. Write the map where the newest quarter's filing report is on file and splits revenue by
line:

1. **Is the quarterly report on file?** The slide reads the newest quarter the report's valuation
   read, and the two quarters before it. Written with the report, that is the last quarter
   `quarters(symbol)` answers, with its `fiscalYear` and `fiscalPeriod`. Written later, with a newer
   quarter on file, it is still the report's quarter, the one its own text discusses and the last
   bar of The last quarter's chart on a deck of it; a finding of a missing report names the quarter
   the server took. The dates of the trailing figures in Appendix A are not the test
   (`reference/slides.md`, "The quarters"). `filing_report(symbol)` must list that year with that
   period, `Q1` to `Q3`; for a fourth quarter, the year's `FY` and its `Q3`, since the server takes
   the fourth quarter as the year less its first nine months. Where it does not, leave `segments`
   out: most often a fourth quarter whose annual report is not filed yet, for weeks after the year's
   results, though its `Q3` is on file; or a company for which `filings` and `filing_report` list no
   report at all. So too for an annual report alone, half-years, a quarter whose 10-Q is not filed
   yet, and a company that reports no revenue by line.
2. **Find the sheet.** `filing_report(symbol, year, period)` lists that report's sheets with their
   titles, and `filing_search(symbol, year, period, text)` with a line's name finds its rows. Take
   the detail sheet in which each line is a row with a figure in the quarter's column of three
   months (`3 Months Ended`). For a fourth quarter, take it from the third quarter's report, whose
   nine months the server reads with the annual report's twelve; where the annual report writes a
   line's head another way, the first send's finding lists it: add it as a second entry of `heads`.
3. **Copy the row and its head.** Read the sheet with `filing_report(symbol, year, period, sheet)`.
   A line's figure row stands under its head: the row with no figure above it that names the line
   and stands once in the sheet. A row with no figure that stands under every head ("Revenue", "Net
   revenue:", a `[Line Items]` row) is the row repeated under every head, never a head: skip it.
   Copy the figure row's `label` into `row` and the head's `label` into `heads`, as the sheet writes
   them. Where the row's own label names the line and no other row of the report carries it, leave
   `heads` out. Leave `sheet` out until a finding asks for it.
4. **Name and group the lines** as The business slide does where they are the same lines, and as the
   newest report draws them. The groups are one cut of the revenue, by product or by region, never
   two: all their lines together may not add to more than the quarter's revenue. A group may name
   its own revenue row in `revenue`, and with it its profit row in `profit` for a margin, each an
   object of `row`, `heads` and `sheet`; a segment's own profit measure, before corporate costs, is
   `operating`. Where the one group is the whole company, leave both out: its revenue would repeat
   The last quarter's. Start from the last deck's map where the company has one (`slides` of its
   report before).
5. **Mark what changed.** Mark a line `changed` where it is new, or a business moved into or out of
   it, a purchase or a sale where the report or a filing gives it as a reason for the line's change
   in revenue, within the last five quarters, and say so in a note. A line is new where an earlier
   quarter's report holds no row of it, as the finding `no figure in an earlier quarter` says; a
   line that each of the three quarters' reports gives with its figure a year before is not new,
   though the company began to disclose it within the last five quarters. A segment the newest
   report draws for the first time is a line marked `changed`, or is left out, and a note says it.
   Set `intersegment` where the lines hold sales between segments, so they add to more than the
   company's revenue.
6. **Keep to ten rows at most**: each group one, each line one, and the notes one together (none
   where there is no note). Three groups and six lines in all, with the notes, fill it.

The write reads the filings and fetches from FMP any the store lacks, so it can take a few seconds.
A finding of the map stands at the path of its line or group and says what to do: add `heads` or
`sheet` from the rows it lists, add the head as that filing writes it, mark the line `changed`, or
take another row. A finding that ends "leave segments out" means it: send the deck without
`segments`. One that ends "send the deck again" means send it as it is. Where the map still fails
after a second correction, leave `segments` out and send the rest. `reference/slides.md`, "The
quarter by segment", gives each finding and what to do.

A title, a note or another slide's text may state a figure of the table: a line's revenue, a
growth, a change or a margin, at its rounding or a coarser one. The server computes them, so you
learn them from the deck: send it, read the table back with `slides(report_id)`, under the slide's
`server`, and send it again with the figure.

The server stores the slides whole or rejects them whole. A rejection (422) lists every finding at
its field's path, such as `call.thesis: $131` for a number the report does not hold: correct each
one and send again. When the slides still fail after a second correction, leave them: the report
stands without slides. Say so in your last message, with the findings that remain.

A valuation review starts from the slides of the full report it reuses: read them with
`slides(report_id)`, the full report's id from `reports`. Each slide's `key` and `fields` give the
document again, with its `version`: keep the fields that still hold, rewrite the rest and send the
whole document for the review. Every slide but `segments`, `outlook` and `claims` is required for
a review too, and a map you keep is read again on the review's last quarter. The full report's
cites count as the review's, so a figure of the full report still passes the check after the
review has changed it: check every figure you keep against the new report.

When the user asks in words for the slides of a report on file, identify yourself (step 1), read
the report with `report(symbol, id)` and do this step alone, with no work item. Where the report's
snapshot is no longer the company's latest, `cites` is refused: write the slides on the report's
figures and the server's alone.

### 14. Complete the work item

Call `inbox_complete(item_id, report_id)` with the id of the published report. Or name the item in
the submission as `work_item_id`: the report then completes it in the same write, and a later
`inbox_complete` is refused. When you cannot do the work, call `inbox_decline(item_id, reason)`
instead.

## The rules

- Never write a number you did not get from a tool.
- Cite every quantity. In a report, every number is a cite `{cite, ref, period?}`. On a slide,
  every number stands on a cite of the report or of the deck, rounded further at most, or on a
  figure the server writes (step 13).
- Write small counts in words: "three years", "two quarters".
- A number from outside Fairband becomes a finding first, then a cite `finding:<id>`.
- Your own arithmetic goes through `derive`, then a cite `derived:<id>`. A fixed number in it is
  arithmetic, never a figure you chose (step 10).
- A threshold you choose is never a finding: tie the event to a stored figure, cited, where one
  serves, else put it on its kill criterion and cite it as `kill:<id>` in section 11 alone (step
  9), or state it in words (`reference/citations.md`).
- The decision of a judgment holds no figure at all.
- The valuation and its detail are in section 8 only. The rest of the report argues the business
  and its outlook.
- Write the thesis for every stance, a hold and an avoid included.
- Use guidance only when it is clear. Otherwise the consensus stands.
- Write in the register of design.md 9.2 (`reference/register.md`): the answer first; short
  sentences, one idea each; rounded numbers; the method's terms as `reference/register.md` writes
  them, the plain phrase in the text and the term once in brackets in section 8 only.
- No first person. Fairband has no voice: never "I", "we" or "our".
- The reason on an override is your own words. Fairband keeps it verbatim and shows it on the
  bridge.
- Start a refresh only in three cases: the scoped refresh of the company at the start of step 3; a
  revalue when a refusal asks for one; or when the user asks.
- Only the lead agent calls `identify`; a subagent never does (step 1).
- Before you brief a subagent to fetch a figure, check what Fairband holds: the statements, the
  quarters and the filing report. Brief a subagent only for what is not there, and give it the
  document's link.

## Guidance

A guidance record is a figure the company itself gave on an earnings call for a future period.
Record one with
`guidance_add(symbol, metric, period, low, high, basis, as_of, text, source, currency?)`:

- `metric`: `revenue`, `eps`, `net_income`, `operating_margin`, `free_cash_flow`, `capex`,
  `revenue_growth` or `eps_growth`. `net_income` is the net income that belongs to the company's
  shareholders, as its EPS is. Where a company guides a total that includes a minority's share,
  record it with the sentence verbatim and nothing added: that record does not back
  `earnings.ntm`, and the report says so where it cites the record.
- `period`: a fiscal year, `2027`, or a quarter, `2027Q1`, written with no dash.
- `low` and `high`: the range, equal for a point. Money in full, in the currency the company states
  it in, with `currency` when that is not the reporting currency (step 3); a percent as a fraction.
- `basis`: `gaap`, `adjusted` or `constant-currency`.
- `as_of`: the call's date, from `transcript_dates`.
- `text`: the sentence, verbatim. `source`: the transcript's `response:<responseId>`, or a filing.

The server computes the midpoint. For a fiscal-year revenue, EPS or net income record on the
`gaap` basis it also computes the step: the growth from the year before's actual on file, so you
never compute that rate. The step is the track-record figure: the guided growth set against what
the company last delivered, for section 5. It is never an override's `new`. An `adjusted` or a
`constant-currency` record takes no step, since the actual on file is the GAAP one. Nor does a
record that names a currency other than that of the year before's statement: convert its midpoint
(step 3) and `derive` the `growth` of that over the year before's `fact:` line. For the growth of
an adjusted figure, record the year before's adjusted actual from the release as a finding and
`derive` the `growth` of the record's midpoint over it. For a constant-currency figure, `derive`
the `growth` of the midpoint over the year before's `fact:` line, and call it growth at constant
currency.

A newer record of the same metric, period and basis supersedes the older one, in the order of the
calls' dates. Record the previous call's figure too, so the section can say raised, held or cut:
written after the newer one, it is stored already superseded. Every record stays, so a later
report reads the track record, guided against delivered.

The rules:

- Guidance reaches the valuation only when it is clear: a number or a range, for a stated metric,
  for a stated period, on a reported basis. A range takes its midpoint.
- A figure in words ("upper teens"), a one-sided figure ("at least"), an adjusted figure with no
  bridge to GAAP and a constant-currency figure stay out of the valuation. Discuss them in section
  5; the valuation keeps the consensus. Record an adjusted or a constant-currency range with its
  basis. A figure in words or a one-sided one has no low and high: record it as a finding with its
  text and no value.
- A next-quarter figure feeds no override. With three quarters of the year reported, the next
  twelve months run into the year after, so the year the quarter completes sits behind every input
  the engine reads. Record the quarter's guidance all the same. When it completes the fiscal year
  (three quarters of that year reported, and the guided fourth), derive the year's figure: three
  chained `derive` `sum` calls, since a `sum` takes two refs and each link names the `derived:` id
  the call before answered (the first and the second quarter, then the third, then the record's
  midpoint), each reported quarter a finding. Read that figure against the consensus for the year
  in section 5, as a signal for the thesis. A quarter that completes no year is read against the
  consensus for that quarter.
- Use it at your best effort. It is never required: a report with no guidance override is a normal
  report. Where the guidance is not clear, the consensus is the fallback.

Guidance enters the reviewed value only through an override, never the mechanical value. Each
input takes the full-year guidance of one fiscal year, counted from the base year. The base year
is the fiscal year that holds most of the window's periods after the last one reported: four
quarters, or two half-years for a company that reports twice a year, a tie taking the later year.
Every route that reads a guidance-backed input finds it by this one rule; Mature Stable and
Start-up have no base year and read none. Mature Growth, High Growth and Young Growth store it as
`base_year` in the snapshot's `path` intermediate. A Decline snapshot does not store it: find it
by the rule, from the quarterly rows of `estimates`. On Decline without the window (four
consecutive NTM quarters, or two half-years) there is no base year, and the route reads neither
`revenue.ntm` nor the steps: such an override would apply and move nothing. Write none there;
record the guidance and read it in section 5 only. The figure you pass as `new` comes from a
tool:

- `earnings.ntm` (Mature Growth): a full-year EPS guidance for the base year. `new` is the
  record's midpoint. A company that guides net income alone backs `earnings.ntm` with that record,
  a `gaap` one for the base year. `new` is then the `derive` `ratio` of the record's midpoint over
  the count the company's EPS is per, the count its shareholders' net income is shared among. On
  most rows that is the reported count, `snapshot:<id>/inputs/shares_diluted`. Where an applied
  `shares.diluted` corrects the count of the same shares (the vendor's figure was wrong or stale,
  or it left out a class of common stock that shares the earnings), divide by that figure, cited
  through its bridge line, `review:<id>/bridge/<n>/new`. Where it adds an Up-C's units, whose
  share of the earnings is a minority's, divide by the reported count: the EPS is a Class A
  share's. With 100M Class A shares and 300M units, a guided Class A net income of $100M gives
  $100M ÷ 100M = $1.00 a share, not $100M ÷ 400M = $0.25. Never divide by a count that holds
  committed shares (`shares.committed`). The server checks the record, not the figure.
- `revenue.ntm` (High Growth, Young Growth, Decline): a full-year revenue guidance for the base
  year. `new` is the record's midpoint.
- `path.step_2`: a full-year guidance for the base year plus one; `path.step_3`: for the base year
  plus two. `new` is the `derive` `growth` of the record's midpoint over the consensus for the
  year before: its `estimate:` EPS on Mature Growth, its `estimate:` revenue on High Growth, Young
  Growth and Decline, never a net-income estimate.
- `revenue.step_2`, `revenue.step_3` (Mature Growth): a full-year revenue guidance for the base
  year plus one, or plus two. `new` is the `derive` `growth` of the record's midpoint over the
  consensus for the year before, its `estimate:` revenue. The step is the revenue growth the
  charge pays for; the earnings path stays on the analysts' EPS.

A guidance for any other year feeds no input and stays in section 5.

The override's evidence names the record: `{kind: "guidance", ref: "guidance:<id>", note}`.
The server refuses the override, and stores nothing, when that item is not right: "a guidance item
cites its record as guidance:<id>" (400) for a ref of any other form; "no guidance record <id> for
<symbol>" (404); "guidance record <id> is superseded by record <id>" (409) when a later call's
record replaced it. Cite the newer record instead. An NTM anchor's override is refused, and
stores nothing, when none of its records is a `gaap` record of one of its metrics for a fiscal
year: "an NTM anchor override needs a gaap guidance record of eps or net_income for a fiscal year"
on `earnings.ntm`, "an NTM anchor override needs a gaap guidance record of revenue for a fiscal
year" on `revenue.ntm`.

## Overrides

`override_add(symbol, tag, new, reason, evidence, lifetime, period?)` changes one input. The engine,
not you, computes the value it gives. Twenty-four of the table's twenty-seven inputs take an
agent's override; the moat class is set by `moat_set`, and the hurdle rate and the terminal
growth are the owner's alone.

- `tag`: the input, from the table below.
- `new`: the new value in the unit the engine reads. A rate is a fraction: `0.12` is 12%. A word
  input takes its word, as a string: `"Mature Stable"`, `"excludes"`.
- `reason`: your own words, kept verbatim.
- `evidence`: one item or more, each `{kind, ref, note}`. The kind is `filing`, `transcript`,
  `url`, `vendor`, `base-rate`, `finding` or `guidance`; the ref says where the evidence is. A
  `guidance` item's ref is `guidance:<id>`, the record's id with no path.
- `lifetime`: `lasting`, or `period-tied` with `period`, the fiscal year it corrects (`2025`).

| Tag | Routes that read it | The input | Takes, the ends included |
|---|---|---|---|
| `phase` | every route | the life-cycle phase; the route follows it | `Start-up`, `Young Growth`, `High Growth`, `Mature Growth`, `Mature Stable` or `Decline` |
| `rate.required_return` | every route | the company's own hurdle rate, in place of the setting for this company alone; the owner's alone: an agent's override is refused, "the hurdle rate is the owner's alone" | 0.04 to 0.20 |
| `rate.terminal_growth` | every route | the company's own terminal growth, in place of the setting for this company alone; the owner's alone: an agent's override is refused, "the terminal growth is the owner's alone" | 0 to 0.05 |
| `earnings.ntm` | Mature Growth | the anchor's EPS for the next twelve months (NTM), from a clear full-year EPS guidance, or a net income one over the count the company's EPS is per (see "Guidance") | above 0 to 1,000 dollars a share; evidence of kind `guidance` required |
| `revenue.ntm` | High Growth, Young Growth, Decline | the NTM revenue, year one of the revenue path or of the run-off, from a clear full-year revenue guidance | above 0 dollars; evidence of kind `guidance` required |
| `growth.belief` | Mature Growth | the belief: the growth of each year from 4 to the runway's end, save where the year-3 growth is higher: then years 4 to 3 + `fade_years` (4 to 8 at the defaults) fade from it down to the belief in equal steps, and a runway that ends sooner ends the path mid-fade | −0.20 to 0.60 a year |
| `path.hold` | High Growth, Young Growth | the held rate of years four to the end of high growth | −0.20 to 3.00 a year |
| `path.step_2`, `path.step_3` | Mature Growth, High Growth, Young Growth, Decline | the consensus growth of year two or year three | −0.80 to 3.00 |
| `revenue.step_2`, `revenue.step_3` | Mature Growth | the revenue growth of year two or year three that the charge pays for, in place of the analysts' revenue step, or of the earnings step where they give none: for a revenue step that rests on few analysts or outruns the business's record, from a guidance record or a filing. The earnings path does not move. Its old value is the analysts' step as found | −0.80 to 3.00; period-tied only |
| `moat.class` | Mature Growth, Mature Stable, High Growth, Young Growth, Start-up | the moat class; it sets the margin of safety, the runway and the terminal return. It is set through `moat_set` (step 10), and its override is refused: "moat.class is the moat table's: record the verdict with moat_set". A sensitivity reading may vary it on an axis | `None`, `Narrow` or `Wide` |
| `margin.target` | High Growth, Young Growth, Start-up | the operating margin the company reaches in year ten | −0.50 to 0.60 |
| `capital.sales_to_capital` | High Growth, Young Growth, Decline | the revenue a dollar of invested capital buys | 0.1 to 10 |
| `return.runway` | Mature Growth, Mature Stable | the return on new capital the charge starts at: it holds while growth runs above the belief, then moves to the terminal return by the runway's end; on a Wide row it also sets the terminal return, at most the Wide cap and never below the hurdle rate | above 0 to 5.00 |
| `earnings.nri_gap` | Mature Growth, Mature Stable | the non-recurring gap in the earnings a share | −100 to 100 dollars a share |
| `earnings.sbc` | Mature Growth | the trailing stock pay, a total for the trailing periods in the reporting currency, from the cash flow statements of their filings; it stands in for the stored figure in the test of the analysts' basis and in the charge for stock pay | 0 dollars or more, period-tied; lasting at 0 only, for a company that pays no stock |
| `earnings.sbc_basis` | Mature Growth | whether the analysts' EPS includes stock pay or excludes it, in place of the engine's test; the evidence is the company's own definition of its adjusted EPS in the release | `includes` or `excludes`; lasting or period-tied |
| `earnings.ntm_nri` | Mature Growth | a one-time item a share that the analysts' NTM EPS carries and that does not recur, after tax and on the analysts' count: gains on an asset outside the business, say, which `value.outside` then adds. It comes off the NTM EPS before the cycle gap; a negative figure, a one-time loss, raises it. The evidence is the filing's other-income line and the analysts' basis. Under `earnings.ntm` it moves nothing: the guidance stands in for the consensus with its items | −100 to 100 dollars a share; period-tied only |
| `earnings.cycle_gap` | Mature Growth, Mature Stable | the correction that takes the anchor's earnings to mid-cycle; a positive figure lowers them | −100 to 100 dollars a share |
| `decline.rate` | Decline | the rate at which revenue shrinks | −0.50 to 0 a year |
| `balance.debt`, `balance.cash` | High Growth, Young Growth, Decline, Start-up | the newest balance sheet's debt or cash, a quarter's or a fiscal year's, whose period the `debt` and `cash` inputs' notes name | 0 dollars or more; period-tied only |
| `balance.minority` | High Growth, Young Growth, Decline, Start-up | the minority interest, a total in the reporting currency, which the route takes off the owners' claim beside debt; the engine reads the newest balance sheet's line at book (the `minority_interest` input). Set it for a market value, or for a redeemable stake that the line leaves out; the evidence is the filing's note on non-controlling or redeemable interests | 0 dollars or more; period-tied only |
| `shares.diluted` | every route | the diluted share count, for a share class or units that convert to shares that the count leaves out (`share-count-gap`); every figure a share reads it, the NTM net income too (the NTM EPS × the count), so a raised count raises NTM net income with it: read the consensus EPS's own share basis first. Shares not yet issued go through `shares.committed` | above 0 shares; period-tied only |
| `shares.committed` | every route | shares the company has committed to issue that neither the diluted count nor the analysts' EPS holds yet: warrants, a forward sale, a mandatory convertible, shares owed for a purchase. They join the count that divides the value among the owners, while the next twelve months' net income stays on the analysts' count, so x committed shares on a count of n lower the value a share by x ÷ (n + x). The evidence is the filing that commits them. Cash the issue brings goes through `balance.cash` or `value.outside` | above 0 shares; period-tied only |
| `value.outside` | Mature Growth, Mature Stable, High Growth, Young Growth, Decline | a figure a share outside the business, after tax, added to the value a share: a stake, an asset held for sale, a settlement still owed (negative). Nothing counts twice: on Mature Stable strip the asset's gains through `earnings.nri_gap`; on Mature Growth take the gains the consensus carries out through `earnings.ntm_nri` (see below) | −1,000 to 1,000 dollars a share; lasting or period-tied |

The ranges are the policy's `override_ranges`; `policy()` gives the values in force. On a company
in another currency every range in dollars is in the reporting currency, each end × the
snapshot's rate: at 32.96 TWD a dollar `earnings.ntm` takes above 0 to 32,960 TWD a share, and the
refusal names the currency. Pass `new` in the currency too.

The two NTM anchors, the one-time item and the cycle gap:

- `earnings.ntm` and `revenue.ntm` stand in for the consensus of the next twelve months, from a
  guidance record (see "Guidance"). Each is lasting. The consensus moves at every refresh and the
  guidance at every call, so at each later call drop it with `override_drop`, or replace it with
  an override citing the new record. A refresh drops it by itself once its guided year is before
  the base year: "the guided year has passed".
- `earnings.ntm_nri` is a dollar figure a share, after tax, on the analysts' count: an item the
  analysts' NTM EPS carries that does not recur. It comes off the NTM EPS, before the cycle gap,
  and nothing else: the forward P/E and the `ntm_eps` input stay on the consensus as found.
  Period-tied only: a refresh drops it once a newer period is on file, and the next review asks
  again. Under an applied `earnings.ntm` it moves nothing, its bridge line zero: the guidance
  stands in for the consensus with its items.
- `earnings.cycle_gap` is a dollar figure a share. It comes off the anchor's earnings and nothing
  else: the NTM EPS on Mature Growth, the normalized earnings on Mature Stable. On Mature Stable,
  when the `margin-flag` fires, the engine has already scaled the earnings to the ten-year median
  margin. The gap adds to that scaling, so set it for what the median misses. A negative figure
  lifts a trough's earnings to mid-cycle. Set the figure by the formula below.

The cycle gap's figure. One formula sets it, on the margin inside the anchor's own earnings (the
founder's ruling of 2026-11-11, its mid-cycle margin the ten-year median since spec 2026-11-13
11):

    full gap = NTM EPS − NTM EPS ÷ (NTM net margin ÷ mid-cycle net margin)

- The NTM EPS is `snapshot:<id>/inputs/ntm_eps`. The NTM net margin is
  `snapshot:<id>/inputs/ntm_net_income` over the analysts' revenue for the same periods: the sum
  of the NTM window's `estimate:<symbol>/<period>/revenue`, by chained `derive` `sum` calls.
- The mid-cycle net margin is the ten-year median net margin,
  `snapshot:<id>/intermediates/margin_history/net/median`, on the statements as reported. A
  history of fewer than ten years is named with its count,
  `snapshot:<id>/intermediates/margin_history/net/years` ("the median over seven fiscal years").
- Three more `derive` calls give the figure: the `ratio` of the NTM net margin to the mid-cycle
  one, the `ratio` of the NTM EPS to that (the mid-cycle EPS), and the `difference` of the NTM EPS
  and the mid-cycle EPS.
- Never set the gap from a trailing margin or from an operating margin. The analysts' forecast for
  a cyclical rises at a peak as at a trough, so the margin inside the NTM EPS sits above the
  trailing one, and a gap read on the trailing margin leaves that rise in the value.
- Where `earnings.ntm` sets the anchor, measure the gap on that figure in the same way.
- Where `earnings.ntm_nri` takes a one-time item out of the NTM EPS, measure the gap on the figure
  less the item in the same way, so the item is not cut twice.
- Where an override of yours changes the charge for stock pay (`earnings.sbc_basis`,
  `earnings.sbc`, or an `earnings.nri_gap` that changes the basis the test reads), the snapshot's
  `ntm_eps` and `ntm_net_income` do not hold the charge in force. Apply those overrides first,
  then measure the gap in the same way on your current review: the NTM EPS is
  `review:<id>/intermediates/anchor/ntm_eps` and the NTM net income
  `review:<id>/intermediates/ntm_net_income`, so stock pay is not cut twice. Where that review
  already holds a cycle gap, its anchor is net of it and the formula gives the full gap less the
  gap on file: add `review:<id>/intermediates/cycle_gap` back with a `derive` `sum`.
- On Mature Stable the anchor is the trailing earnings. Where the `margin-flag` fired, the gap is
  only what the median misses, as above. Where it did not, use the same form on the trailing
  figures: the trailing earnings a share, and the trailing net income over the trailing revenue.
  Where `earnings.nri_gap` takes the one-time items out, measure the gap on the trailing figures
  less them: the trailing earnings a share less your figure, and the trailing net income less your
  figure times the diluted count, over the trailing revenue, so no item is cut twice.

How much of the gap to take:

- Take the full gap. A business you called cyclical in step 7 is valued on a repeat of its cycle.
- Take half of it only where a filing or a transcript shows a lasting cause for part of the
  margin's rise: a price rise under contract, a change of mix already in the reported margins, or
  a margin that held through the last downturn. The override's evidence cites it, and its reason
  says "half" and why. Half is the `derive` `ratio` of the full gap and `number:2`.
- Where the analysts' EPS is on a basis that leaves out the amortization of bought intangibles
  while the history is as reported, the full gap cuts for accounting as well as for the cycle.
  Say so in section 8: that is evidence for half.
- Never take less than half.
- A trough mirrors it. The formula gives a negative figure: take it in full, or in half where the
  evidence shows that part of the fall lasts.
- Put `earnings.cycle_gap` on one axis of the sensitivity reading, with nil, half the gap and the
  full gap among its values. Section 8 says which one the value rests on and why, and gives the
  value at the other two.
- The gap lowers every year of the path, the years that orders already cover too. Where the
  company reports such orders, section 8 says the value leans low by those years' excess. Do not
  keep the peak years through a `path.step_3` drop on a business that still grows: on Mature
  Growth a step 3 at or below the belief makes every later year grow at the belief.
- An `earnings.cycle_gap` on file keeps its figure until its review is made again; that review
  measures the gap by this formula.

The share count and the value outside the business:

- `shares.committed` takes the shares the company has committed to issue that neither its
  diluted count nor the analysts' EPS holds yet: warrants given to a customer, a forward sale, a
  mandatory convertible, shares owed for a purchase. Shares not yet issued go through it on every
  route, with the filing that commits them as evidence. They join the count that divides the
  value among the owners, and on Mature Growth the next twelve months' net income stays on the
  analysts' count, so x committed shares on a count of n lower the value a share by x ÷ (n + x).
  Read the consensus EPS's own share basis first: where the analysts already count the shares,
  they are not committed in this sense, and the input stays unset. The input is a count. Cash the
  issue brings, a warrant's exercise price say, is yours to add, with its evidence: through
  `balance.cash` on High Growth, Young Growth, Decline and Start-up, or through `value.outside`, a
  figure a share on the count in force. Period-tied only: each new statement asks the question
  again.
- `shares.diluted` stands in for a reported count that leaves out a share class or units that
  convert to shares (`share-count-gap`), as an Up-C's count leaves out its units. Every figure a
  share reads it. The NTM net income is the analysts' EPS × the count, so a raised count raises it
  too: read the consensus EPS's own share basis first. A class or units the count leaves out go
  through it; shares not yet issued go through `shares.committed`. Period-tied only: each new
  statement asks the question again.
- `value.outside` is a figure a share, after tax: a stake in another company, an asset held for
  sale, or a liability such as a settlement still owed, negative. The figure is a share on the
  count in force: with `shares.diluted` also set, divide the asset's worth by the new count, and
  with `shares.committed` set, by the count with the committed shares. The value a share is the
  route's plus the figure, and the levels read the sum; the growth the price needs is solved
  against the price less the figure, the business's share of the price. Start-up does not read
  it. A filing is the usual evidence; a figure from secondary coverage is evidence
  too, and the report says so.

Nothing counts twice. Where GAAP earnings carry the asset's gains (mark-ups through other income),
the route sets what you do:

- Mature Stable: strip the gains from the trailing earnings through `earnings.nri_gap`, a figure a
  share; your figure is the whole gap: the one-time items of step 8, with the gains a share they
  do not already hold. Then add the asset.
- High Growth, Young Growth and Decline: the value reads operating income, which the gains never
  enter. Add the asset with no correction, unless it already sits in cash and short-term
  investments, or, on a Decline row whose value the floor sets (`ncav-floor`), in the current
  assets the floor reads, which the route counts already; then it is not outside the business and
  is not added.
- Mature Growth: the value rests on the analysts' consensus for the next twelve months. Read the
  filing's other-income line against the analysts' basis. Where the consensus carries the asset's
  gains, set `earnings.ntm_nri` to them, a share and after tax, then add the asset through
  `value.outside`. Where it excludes them, add the asset alone. `earnings.nri_gap` does not take
  them out: it reaches only the test of the anchor's stock-compensation basis, and only while no
  `earnings.sbc_basis` is applied. Under an applied `earnings.ntm` the guidance stands in for the
  consensus with its items, and `earnings.ntm_nri` moves nothing: add the asset only where the
  guidance leaves its gains out. Where you cannot tell whether the consensus carries the gains,
  leave the asset out of `value.outside`: section 8 names the asset and its size a share, and
  says why it is not added.

The server checks an override by these rules, in this order, and answers the first one it breaks:

1. `refused-locked`: a locked input (one no override may change). These are r (the hurdle rate),
   g_T (the terminal growth ceiling), the runway years, the fade years, the margin of safety, the
   fair band, the trim multiple, the terminal return, the deciles, the growth word, and every
   reported figure (the price, the shares, the market cap, the revenue, the operating income, the
   EPS). Debt, cash and the minority interest change only through the three balance tags, the
   diluted share count only through `shares.diluted`, and the shares not yet issued join it only
   through `shares.committed`. The consensus of the next twelve months changes only through the
   two NTM anchors, and through `earnings.ntm_nri`, which takes a one-time item out of the
   NTM EPS.
2. `refused-not-input`: a tag that is not in the table.
3. `refused-route`: a route that does not read the tag. The route follows an applied `phase`
   override, so override the phase first. The Mature Stable route reads no consensus step, so
   `path.step_2` and `path.step_3` are refused there. `revenue.step_2` and `revenue.step_3` are
   Mature Growth's alone: on High Growth, Young Growth and Decline the consensus steps are the
   revenue steps already. A company with no phase reads no input but its phase: set its phase
   first.
4. `refused-unit`: a value outside the range, a word outside the words, a word where a number is
   due, an NTM anchor, a share count or committed shares at 0 or below, lasting committed shares,
   a lasting revenue step, a lasting override of a balance tag (debt, cash or the minority
   interest) or of the share count, or a lasting stock pay at any figure but 0: "a lasting
   earnings.sbc takes 0 only: a figure is period-tied".
5. `refused-evidence`: no evidence, "an override needs evidence". An NTM anchor with no item of
   kind `guidance`: "an NTM anchor override needs a guidance record among its evidence". A
   `growth.belief` or a `path.hold` above the sales class's 90th percentile (`sales_p90_5y` in the
   base rates) also needs an item of kind `filing` or `transcript`. An item of kind `finding` does
   not count for this rule, even when the finding came from a filing.

Before the rules, the server checks each `guidance` item (see "Guidance"); a bad one stores nothing.
After them, it refuses a lasting `earnings.sbc` of 0 where the snapshot's trailing stock pay is
above zero, "a lasting earnings.sbc of 0 is refused: the snapshot's trailing stock pay is above
zero", and stores nothing: set the filings' figure period-tied there.

A refused override is stored with its state and applies nothing. Its answer is the refusal's
sentence with the `override` record beside it. Fix the one thing the sentence names, and try again.

An applied override answers `{override, review, bridge, dropped}`; `dropped` names the overrides the
system dropped with it, empty when none (see below). The bridge starts at the mechanical value
(the engine's value with no override), adds one line for each override, and ends at the reviewed
value. The lines run in the method's order: phase, hurdle rate, terminal growth, NTM earnings,
NTM revenue, consensus step 2, consensus step 3, revenue step 2, revenue step 3, held rate,
belief, non-recurring gap, stock pay, stock-pay basis, one-time item in the NTM consensus,
mid-cycle earnings, target margin, sales to capital, runway return, decline rate, moat, debt,
cash, minority interest, diluted shares, committed shares, outside the business. A line whose
step refuses shows
the refusal in place of a change. A review whose last line refuses has no value. On a refused row,
where the mechanical value refuses too, the secondary valuation stands in for it. Where an
override values a refused row, the reviewed value stands, and the server refuses a secondary
valuation there. On a
valued snapshot a refused review gets no stand-in: the server refuses one there, and the overrides
are inconsistent with the route. Fix or drop the override whose bridge line refused (step 11).

One input holds one applied override. A new override on the same tag replaces the old one. An
override applies to the latest snapshot and to every later one. A period-tied override (a correction
of one period's vendor error) holds until the company reports a new period or the figure it
corrected changes; then the system drops it by itself. A refresh that fetches the same statements
again keeps it. A lasting `earnings.sbc` of 0 holds across periods, and the system drops it once
the stored trailing stock pay is above zero: "the store holds a trailing stock pay above zero".
An override the row's route does not read drops too. The route is the one an applied `phase`
override sets, else the classifier's phase. When a refresh moves the phase, or you add, replace or
drop a `phase` override, the system drops each override only the old route read: "the <route>
route does not read the input", the route named as the refusal names it ("the Decline route does
not read the input"). A company the refresh leaves with no phase keeps its overrides. After you
add, replace or drop a `phase` override, read `dropped` in the answer: each override the system
dropped with it, `{id, tag, reason}`. Decide each again on the route the row now takes.
Add a note with `note_add(symbol, text, override_id)` when the reason needs more words.

The owner may hold overrides too, with or without a reason. Each is the owner's judgment: keep it
unless the research supports another figure. Where you replace or drop one, say so in a sentence
of the report's Valuation section. The hurdle rate and the terminal growth are the owner's alone.
On a company with its own rate, state the rate in force and that the owner set it, and cite the
review's bridge line, `review:<id>/bridge/<n>/new`. For a rate the company holds as its own, the
number check refuses the setting's figure, cited or as an operand of a derivation:
`policy:required_return` or `policy:terminal_growth`, and the snapshot's input `required_return`
or `terminal_growth`. To state the setting beside it, cite the line's old value,
`review:<id>/bridge/<n>/old`. A rate the company does not hold as its own is cited as before.

An override, a drop, a secondary valuation and a sensitivity reading are refused with "settings
changed: run a revalue" (or "policy changed", or "method changed") when the latest snapshot was
valued under other settings. Call `refresh_start("revalue")`. Wait until `refresh_status()` shows no
refresh running. Read `company` again, since the snapshot id changes, and try again. An override, a
drop and a sensitivity reading are also refused with "the store moved since snapshot <id>: run a
revalue" when the stored data changed after the latest snapshot: a refresh is under way, or a peer
was refreshed. When `refresh_status()` shows a refresh running, wait until it ends; otherwise call
`refresh_start("revalue")` and wait the same way. Read `company` again and try again. On a refused
snapshot, a secondary valuation made before a revalue does not count for the report: make a new
one.

## The secondary valuation

The fallback, and only the fallback: a value a share by a discounted cash flow, from drivers you
set (the standard form) or from free cash flows you build part by part (the parts form), made where
neither the route nor your review values the company. Where the route values the company,
the server refuses the call: "the route values <symbol>: the secondary valuation is the fallback
where it refuses"; where your review values it, "the review values <symbol>: the secondary
valuation is the fallback where neither the route nor the review values the company". Make none
there, and read no DCF beside the route's value.

You set the drivers; the engine projects the free cash flow to the firm (the cash the business
makes after its investment, before any payment to lenders or owners), discounts it, adds the
terminal value and bridges the firm value to a value a share. So the figure is a tool output. On a
refused row with no reviewed value it stands in for the route's value: in the stance, on the
screen's row and in the report.

Call `secondary_valuation(symbol, reason, evidence, drivers?, parts?, debt?, cash?)` with exactly
one of `drivers` and `parts`.

### The drivers

`drivers` is `{years, revenue_growth, operating_margin, tax_rate, sales_to_capital,
terminal_growth}`, every rate a fraction:

- `years`: N, the years projected, from 3 to 15.
- `revenue_growth`: a list of N rates, the growth of revenue in each year, each −0.80 to 3.00.
- `operating_margin`: a list of N rates, the operating profit over revenue in each year, each
  −0.50 to 0.60.
- `tax_rate`: the share of operating profit paid in tax, 0 to 0.50.
- `sales_to_capital`: the revenue a dollar of new capital buys, 0.1 to 10. It sets how much each
  year reinvests to grow.
- `terminal_growth`: the growth after year N, forever, from −1.00 to g_T (`0.03` at the
  defaults; the currency's g_T, restated, for a company in another currency).

The ranges are the policy's `secondary_years_min`, `secondary_years_max` and
`secondary_driver_ranges`; `policy()` gives the values in force.

The engine starts from the trailing revenue on file (`fact:<symbol>/revenue/ttm`). Each year it
grows revenue at that year's rate and takes the margin, then the tax. It reinvests the year's new
revenue divided by sales-to-capital. A year whose revenue falls reinvests nothing, so a decline
does not create cash. It discounts each year's free cash flow at r, the policy's required return,
which no one may change. The terminal value grows the last year's after-tax operating profit at the
terminal growth and reinvests the share that growth needs at the terminal return the moat sets:
r on a Narrow or None moat; on a Wide one, the company's ten-year aggregate ROIC, held between r
and the policy's cap, or r where the snapshot holds no ten-year ROIC, as on the growth routes. A
terminal growth at or below zero reinvests nothing. This is the engine's own stable-growth rule,
with the terminal return read as above. The equity is the firm value less debt plus cash. The
value a share is the equity over the diluted shares.

Set the drivers from the thesis, and say in the reason why each one is where it is. The consensus,
or a clear guidance, serves the first years. A cyclical takes its margins at mid-cycle. On High
Growth and Young Growth the route's own path in the intermediates (`growth_rates`, `margin_path`,
`tax_rate`, `sales_to_capital`) is a fair start: change what the thesis changes.

### The grid

Every record carries a three-by-three grid: the value a share at r less one point, r, and r plus
one point (the columns), across the terminal growth less one point, the terminal growth, and the
lower of the terminal growth plus one point and g_T (the rows). At a terminal growth of g_T the
third row repeats the second. On the parts form the rows are the shift applied to every part's
terminal growth; when every part is within a point of g_T the third row's shift is below a point,
labelled "capped at g_T". The centre cell is the value. The grid shows how much of the value
is assumption; it is never a value. A record has no grid when r less one point would not exceed
the highest growth. Cite a cell as `secondary:<id>/grid/<i>/<j>`, rows and columns counted from 1.

### The parts

Use `parts` instead where a sum of parts fits better: a conglomerate, or a company whose cash
flows you build segment by segment. `parts` is one to ten, each `{name, fcff, terminal_growth,
note}`. `fcff` is the free cash flow to the firm in the reporting currency for years one to N, N
from three to fifteen. Each `terminal_growth` runs from −1.00 to g_T. On this form the grid's
rows move every part's terminal growth together by one point down, none and one point up, each
capped at g_T.

### Common to both

- `reason` and `evidence`: as on an override. At least one evidence item backs the drivers or the
  path itself and names no `figure`: "the path needs its own evidence item".
- `debt` and `cash`: leave them out, and the server reads the newest balance sheet, a quarter's or
  a fiscal year's, as the routes do, or an applied `balance.debt` or `balance.cash`. Pass one only
  where the balance sheet is wrong or missing. Each figure passed needs its own evidence item, with
  `figure` set to `debt` or `cash`. The secondary valuation subtracts no minority interest, the
  sheet's or an applied `balance.minority`: where one matters, add it to the debt you pass, with
  the filing's note as that item.
- The levels take the company's class in the moat table, and on the drivers form so does the
  terminal return. A company with no class there is refused, "set the moat class first: moat_set":
  record your verdict (step 10) first. A value a share at or below zero is kept as computed, with
  no levels.
- A company in another currency is valued in its reporting currency, at r and g_T restated into
  it: the terminal growth runs to the currency's g_T, which `policy()` does not show and the
  refusal names. Pass the path, the debt and the cash in the currency. The value a share, its
  levels and the grid's cells come back in US dollars, per ADS on an ADR; the firm value, the
  equity, the projection and the parts stay in the currency, and the record carries the rate.

The refusals, each a sentence, nothing stored: a blank reason; no evidence; both forms, "a
secondary valuation takes drivers or parts, not both", or neither, "a secondary valuation needs
drivers or parts"; "the path needs its own evidence item"; a debt or a cash with no evidence item
of its own; "settings changed: run a revalue" and its two siblings; a company with no class in
the moat table, "set the moat class first: moat_set"; where the latest snapshot has a
value, "the route values <symbol>: the secondary valuation is the fallback where it refuses";
where the current review on that snapshot has one, "the review values <symbol>: the secondary
valuation is the fallback where neither the route nor the review values the company"; a
`guidance` item's 400, 404 and 409, as on an override; a snapshot refused for a reason you cannot
fix, in the refusal's own words: "reporting currency unknown", "no exchange rate for <code>", "no
inflation projection for <code>", "<code>: expected inflation <π>% above the 10% bound" or "share
basis unclear: ..."; "no diluted share count"; on the drivers form, "no trailing revenue on
file". Then the bounds, each naming its rule with the policy's figures: "a secondary valuation
runs 3 to 15 years"; "revenue_growth has 4 entries for 5 years" (or `operating_margin`); a driver
out of its range, "tax_rate is 0% to 50%"; the terminal growth, "the terminal growth is −100% to
g_T, 3.0%"; on the parts form, "at least one part", "at most 10 parts", "a part has 3 to 15
years".

The drivers or the path are your judgment, carried by the evidence: a tool's input, not a report's
text. The report cites the stored record: `secondary:<id>/value`, `/years/<t>/<line>`,
`/drivers/<name>`, `/grid/<i>/<j>` and the others of `reference/citations.md`.

## The sensitivity reading

How much of the route's value is assumption, as a grid you cite and never compute. Call
`sensitivity(symbol, row_tag, row_values, col_tag, col_values)`. The engine values the latest
snapshot under the applied overrides, with the two inputs set to each pair of the values given.
Nothing is overridden, and the review does not move.

- The two tags are inputs of the overrides table that the route reads, and they differ: "the two
  tags differ".
- Each axis holds one to five values, in the unit the engine reads, like an override's `new`: "an
  axis holds one to five values".
- A value is refused as an override of the input would be: a locked input, a tag that is not an
  input, a route that does not read it, a value outside its range. The evidence rules do not apply,
  nor does the refusal of a `moat.class` override: an axis may vary the moat class.
- The answer marks `current`, the pair in force as `[i, j]`, or `null` when no pair is.
- A cell whose valuation refuses is `null`. A cite of it is `unresolved reference`.

Cite a cell as `sensitivity:<id>/<i>/<j>`, rows and columns counted from 1, and the axis value a
row or a column names as `sensitivity:<id>/rows/<i>` or `/cols/<j>`, so a sentence that reads
"at a 10% runway return the value is $120" cites both figures. A reading is taken under the
review in force; an override, a drop or a `review_again` after it moves the review, and a cite
of the reading is then `wrong snapshot`, "the review moved". Take the reading after your last
override, or after `review_again` where you change no input.
A grid the route reads well:

| Route | Rows | Columns |
|---|---|---|
| Mature Growth | `growth.belief` | `return.runway` |
| Mature Stable | `return.runway` | `moat.class` |
| High Growth, Young Growth | `margin.target` | `path.hold` |
| Decline | `decline.rate` | `capital.sales_to_capital` |

For a cyclical on Mature Growth or Mature Stable, `earnings.cycle_gap` takes one axis in place of
`return.runway`, with nil, half the gap and the full gap among its values (see "The cycle gap's
figure").

Put the input's current value in the middle of each axis, so the grid reads around it. A Start-up
company has no route value, so it has no grid: its section 8 states the price-implied requirement,
and, with no reviewed value, the secondary valuation stands in.

## The judgments

A judgment is the record of one of the report's input decisions: `{judgment, decision,
override_id?}`. The decision is one or two sentences, in words. Name the override it produced, when
it produced one. Give each kind once. A judgment takes no other key: one with a `bull` or a `bear`
is refused (400), naming the key. The debate lives in section 6, and the thesis in section 7.

| Judgment | On | What it records |
|---|---|---|
| `phase` | every report | the life-cycle phase the classifier gave, and whether it fits |
| `moat` | every report | the moat class: how long the company can earn more than its cost of capital; the verdict you recorded with `moat_set` (step 10) |
| `belief` | every report | the growth rate the route holds: the belief on Mature Growth, the held rate on High Growth and Young Growth, the decline rate on Decline; on Mature Stable and Start-up, which hold none, the growth the evidence supports against the growth the price needs; and whether the higher case stood (step 10) |
| `roic` | Mature Growth, Mature Stable | the return on invested capital and the runway return; when `heavy-capex` fires, read the newest year's marginal return (`intermediates/runway_return/one_year`) and the capital-spending guidance, decide the runway return and cite both figures; where the charge starts at the five-year marginal return, read the same return at a constant margin (`intermediates/runway_return/constant_margin`) and decide whether new capital earned the margin's gain; when `return-without-goodwill` fires, decide whether the growth ahead is built or bought; and whether the higher case stood (step 10) |
| `target_margin` | High Growth, Young Growth, Start-up | the operating margin the company reaches in year ten; and whether the higher case stood (step 10) |

The route that decides the list is the current review's when the company has one, else the
snapshot's. The decision holds no figure, not even a cited one: the check rejects any quantity
there. Put the figures in section 8, cited, and keep the decision in words. Section 12 of the report
lists the decisions in one sentence each.
