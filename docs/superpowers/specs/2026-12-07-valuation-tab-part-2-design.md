# The Valuation tab, part 2: design

Status: written 2026-12-07. Part 1 (`2026-12-05-valuation-tab-design.md`, its section 9) left
this part to its own plan, "with a mockup of one company of each route for the founder's look".
The founder said "start part 2" on 2026-12-06, looked at a mockup that works on a copy of his
store, and approved the short design on 2026-12-07 ("approved"). This document is that design
written out. His decisions are in section 2; every other choice is Claude's, marked *my call*
where it is more than a reading of part 1's design, and can be overturned as any other. This
design closes backlog row B-373. Built and accepted on 2026-12-07: section 12 gives the
build's rulings and the acceptance's readout.

No value moves, no rule changes, no route changes and no policy value is added. The method
stays `fairband-mechanical/1.11`, the review method `fairband-review/4`, the policy v20 and the
schema 014. The engine gains functions that read a result and the page gains words. So
`docs/method.md` changes in one paragraph, the one that says which results carry steps (14.6),
in the commit of the code it describes.

## 1. What this is

The Valuation tab shows each formula of a company's route with the company's numbers in it,
for Mature Growth and Mature Stable alone. A company of another stage shows its inputs and its
value, and no formula. On the copy of 6 Dec 2026 that is 301 of the 1,599 rows.

Part 2 adds the formulas panel for the three other routes:

1. **The revenue-growth route**, for High Growth and Young Growth (method 5a).
2. **The Decline route** (method 6a).
3. **The Start-up route** (method 6b), which gives no value. Its panel shows what the price
   needs.

On CRWD (High Growth, 6 Dec 2026) the panel's ten steps end at $29.24 a share, the figure of
the Value panel: a business worth $26,207.8M, of which $7,144.9M is the value today of the ten
years and $19,062.9M the value today of the years after them, and an owners' part of $30,763.5M
over 1,052.2M shares. On RVMD (Start-up) the panel says that the price pays $37,319.9M for the
business, that this needs a revenue of $45,793.4M in year 10, and that the net cash is $14.72
a share and covers 2.5 years of the burn.

## 2. The decisions

- **D1** (the founder, 2026-12-07, "approved", of the short design in the session): the engine
  gives each step's number and the page only words it, as part 1 does; the three routes' steps
  as sections 5.3 to 5.5 list them; the same year picker and table of the years; and the three
  calls below.
- **D2** (in D1): a company refused because its value is not above zero still shows its steps,
  with the result below zero and one sentence. Such a row keeps every figure (method 5a.1 and
  6a.1). 53 of the 301 rows are of this kind.
- **D3** (in D1): a company refused before the arithmetic shows no panel, as today. 30 of the
  301 rows, 18 of them "no moat class".
- **D4** (in D1): the words of the mockup were first drafts, set case by case from a census of
  the store. Section 5 states them as the build writes them; section 5.6 lists what this
  document changed from the mockup.
- The founder asked of RVMD "why for RVMD is says "Start-up: no value by design"?" (2026-12-07).
  So the Start-up panel's first sentence gives the reason (*my call*, 5.5).

## 3. Goals, non-goals, anti-goals

**Goals.**

- Every company whose result holds the years of its route shows its formulas: 271 of the 301
  rows on the copy of 6 Dec 2026.
- The last step equals the figure of the Value panel, to the cent, for every company that has
  a value.
- Each sentence is true of the company it is drawn on. The cases are counted on the store
  before the words are written (the lesson of part 1).

**Non-goals.**

- No new input, no change of an input's name or limits, and no change to the Inputs, Value or
  Warnings panels.
- No steps for a result refused before its arithmetic (D3).
- No change to the steps of Mature Growth and Mature Stable, their words or their record.
- The cross-check, the sensitivities, the implied growth, the margin the price needs and the
  implied decline rate (method 5a.10, 5a.11, 6a.9) are not in the panel. The distress signals
  (Altman Z″, Piotroski F; 6a.8) are not either: they decide no value.

**Anti-goals.**

- A page that calculates. Part 1 rejected it (its section 4).
- A sentence that is false for some company: "the analysts' growth" where the year holds the
  year before's, "falls" where the growth rises, a formula whose numbers do not give its result.
- A symbol of the method in a line: no r, g_T, K, N, d, m*, π, EBIT, NOPAT, FCFF or NCAV.

## 4. Approaches

1. **The engine reads the steps from the result; the page words them** (chosen). One function
   for each route takes the result and gives a record: the figures the result's intermediates
   already hold (the years' tables, the terminal value, the firm value, the bridge), and the few
   they do not (each year's value today, the loss a year uses, the value today of the years
   after the last one). The page holds the words. This is part 1's split.
2. **The engine rebuilds every year from the rebuild keys**, as part 1's mature steps do with
   the route's own year function. Part 1 had to: a mature result stores no year. These three
   routes store every year (method 5a.14, 6a.10, 6b.6), so a rebuild would be a second copy of
   figures the result already holds, with a way to drift from them. Rejected.
3. **The answer carries the intermediates and the page computes the rest.** The page would
   discount each year and walk the carried loss. Rejected by part 1's rule: the page computes
   nothing.
4. **The server writes the sentences.** The words would live in Python and the page would draw
   lines it does not know. Rejected: part 1 keeps the words on the page, with the tests of the
   words in the page's manner, and two homes for the words would be worse than one.

## 5. The rules

### 5.1 Which results carry steps

The answer's `steps` is the record of the review's result, the result under the overrides in
force, as in part 1 (its 5.8). It holds a record where the result holds its route's years:

| Route | The result | Steps |
|---|---|---|
| revenue-growth | valued | yes |
| revenue-growth | refused "value not positive under the reinvestment charge" | yes, not valued (D2) |
| decline | valued | yes |
| decline | refused "value not positive in the run-off" | yes, not valued (D2) |
| start-up | "Start-up: no value by design" | yes: what the price needs |
| any of the three | any other refusal | none (D3) |

A refused result names no route. So the engine tells the route by the intermediates the result
keeps, not by its `route` (the plan names the keys). A record says whether its result has a
value (`valued`); the page reads no refusal's text to decide.

The record of Mature Growth and Mature Stable stays as it is.

### 5.2 What the engine gives

One pure function for each route. It reads the result's intermediates and its cited inputs. It
computes only what they do not hold:

- each year's value today, the value today of the years after the last one, and their sum, at
  the result's own hurdle rate in its reporting currency (part 1's 5.5 and 5.10);
- the loss each year uses of the losses carried into it, by the method's tax rule (5a.6);
- on Decline and Start-up, the last year's profit after tax at the full tax rate
  (`revenue_growth.terminal_nopat`), which those results do not store;
- where each year's growth comes from;
- the diluted count, the count in force less the committed shares;
- the value a share in US dollars, as the route translates it.

It holds, and a test holds each on every route's test company, mechanical, under overrides,
under an owner's rate and for a foreign filer:

- **The last step equals the result's value a share**, for a valued result, exactly.
- For a result refused for its value: the last step is at or below zero and `valued` is false.
- For a Start-up result whose requirement is a revenue: the value of the business at that
  revenue equals what the price pays, within the search's tolerance.
- The years' values today plus the terminal's value today equal the result's firm value.
- Each year's tax equals (operating profit − the loss it uses) × the tax rate, nil in a loss
  year, and equals the result's own tax of that year.

A Start-up result names its moat class in its cited input alone, not in its intermediates; the
function reads the class there (the plan names how).

### 5.3 The revenue-growth route, ten steps

Method 5a.2 to 5a.9. Money is in the reporting currency. Each yearly step shows the picked
year.

1. **Revenue of year 1.** Year 1 is the next twelve months: the NTM revenue of the inputs. Its
   growth is the NTM revenue ÷ the revenue of the last twelve months − 1.
2. **Revenue growth of each year.** Years 2 and 3 take the analysts' growth, a year with none
   holding the growth of the year before. Years 4 and 5 grow at the growth held after year 3.
   Years 6 to 10 move in equal steps to the terminal growth in year 10: the terminal growth +
   (the growth held − the terminal growth) × (10 − year) ÷ 5.
3. **Revenue of each year.** The year before × (1 + growth).
4. **Operating margin of each year.** A straight line from the margin of the last twelve
   months to the target margin in the convergence year: the trailing margin + (the target margin
   − the trailing margin) × year ÷ 10. Later years keep the target margin.
5. **Operating profit and tax of each year.** Revenue × margin; the tax; the profit after tax.
6. **Reinvestment of each year.** Years 1 to 9: (the revenue of the next year − revenue) ÷
   sales to capital, nil before a fall. Year 10: the profit after tax of year 10 at the full
   tax rate × the terminal growth ÷ the terminal return. The terminal return by the moat's rule.
7. **Free cash flow of each year, and its value today.** Profit after tax − reinvestment; ÷
   (1 + hurdle rate) ^ year.
8. **Value of the years after year 10.** The profit after tax of year 10 at the full tax rate ×
   (1 + terminal growth) × (1 − terminal growth ÷ terminal return) ÷ (hurdle rate − terminal
   growth); and its value today.
9. **Value of the business, and the owners' part.** The ten years' value today + the value
   today after year 10; − debt − minority interest + cash.
10. **Value a share.** The owners' part ÷ (diluted shares + committed shares) + the value
    outside the business. For a foreign filer, then ÷ the rate, in US dollars.

The table of the years: year, revenue growth, revenue, operating margin, operating profit,
profit after tax, reinvestment, free cash flow, value today; a row for the years after year 10;
the total, "Value of the business".

The cases the words must cover, with the count on the copy of 6 Dec 2026 (128 rows with steps):

- **A year 2 or 3 with no analysts' growth** (15 in year 3, 1 in year 2): the opening names the years that take the
  analysts' growth and each year that holds the year before's.
- **Where the growth held comes from**: the growth of year 3 (73); Fairband's cap for a company
  of this size, with the cap and the growth of year 3 (54); the owner's or an agent's figure
  (1), with no clause.
- **A growth held below the terminal growth** (6): the years after "rise" to it, not "fall";
  equal to it, they "grow at the terminal growth".
- **The dollar ramp** (26; method 5a.4): the loss of the last twelve months is larger than the
  revenue, so the operating profit moves in money from the trailing operating profit to the
  target margin's share of the revenue of the convergence year. Step 4 is then "Operating profit
  and margin of each year", with the profit's formula and the margin as profit ÷ revenue, and
  step 5 "Tax of each year".
- **A convergence year before the last year** (a setting; none on the store): a second formula
  for the later years, the target margin × revenue. A convergence year past the last year: the
  ramp ends on the last year's revenue, and the words name that year.
- **A year with a loss** (100): the sentence on the carried loss; a loss year's tax line says
  the year makes a loss; a later year's shows the loss it uses.
- **A loss that still lowers the tax of year 10** (48): a sentence says the years after it pay
  the full tax rate, with the figure. **A year 10 with no profit** (12): it pays no tax.
- **A year before a fall in revenue** (5): the reinvestment is nil, and the line says why.
- **A year with a negative free cash flow** (120): one sentence, "Year 4 spends more than it
  earns. The value counts the shortfall."
- **A Wide moat** (none on the store): the return on new capital at the target margin, then the
  rule's two limits, as part 1 writes a Wide moat's rule.
- **A minority interest** (28), **committed shares** (1), **a value outside the business** (1),
  **another currency** (6): the lines read true with nil figures and with figures.
- **Refused for its value** (36): the steps as they are, and after step 10 "The value is not
  above zero, so Fairband gives no value for this company."

### 5.4 The Decline route, eleven steps

Method 6a.2 to 6a.7.

1. **Revenue of year 1.** As 5.3's step 1.
2. **Revenue growth of each year.** The analysts' years, then the decline rate fading in equal
   steps to zero in year 10: the decline rate × (10 − year) ÷ (10 − the analysts' last year).
3. **Revenue of each year.**
4. **Operating profit and tax of each year.** One operating margin in every year: the median of
   the last five fiscal years' margins, or the margin of the last twelve months. Then the tax
   and the profit after tax.
5. **Capital released and reinvested in each year.** A year whose revenue falls releases
   (the revenue of the year before − revenue) ÷ sales to capital × 60%; a year whose revenue
   grows reinvests (revenue − the revenue of the year before) ÷ sales to capital.
6. **Free cash flow of each year, and its value today.** Profit after tax − reinvestment +
   capital released.
7. **Value of the years after year 10.** The business neither grows nor shrinks: the profit
   after tax of year 10 at the full tax rate ÷ the hurdle rate; and its value today.
8. **Value as a going concern.** The value of the business; (− debt − minority interest + cash)
   ÷ (diluted shares + committed shares).
9. **The floor: net current assets.** (Current assets − total liabilities − minority interest)
   ÷ (diluted shares + committed shares). It applies where it is above zero and above the
   going-concern value.
10. **The chance of distress.** The interest cover, the rating it gives and the rating's chance
    of distress in ten years; the value a share in a distress sale, (60% × the value of the
    business + cash − debt − minority interest) ÷ (diluted shares + committed shares), not below
    zero.
11. **Value a share.** The value before distress × (1 − the chance) + the distress-sale value ×
    the chance + the value outside the business. For a foreign filer, then in US dollars.

The table: year, revenue growth, revenue, operating profit, profit after tax, reinvestment,
capital released, free cash flow, value today; the row after year 10; "Value of the business".

The cases (103 rows with steps):

- **The analysts' last year**: 3 (76), 4 (25), 5 (2), up to the last year (none): the opening
  names the years that take the analysts' growth, a run or single years, and each held year
  (22 in year 3, 2 in year 2); with the last year reached, "no year takes the decline rate".
- **No usable consensus** (6): year 1 shrinks at the decline rate from the revenue of the last
  twelve months, and years 1 to 3 shrink at it.
- **A decline rate of zero** (none): the revenue stays as it is after the analysts' years.
- **A year that grows** (92) and a year that does not fall or does not grow: each of step 5's
  two lines says nil and why.
- **The margin**: the median (103), with the count of the fiscal years it reads; the margin of
  the last twelve months (none).
- **A margin not above zero** (13): losses in every year; the years after year 10 pay no tax.
- **The floor**: no figure on the balance sheet (none); not above zero; above zero and not
  above the going-concern value (14); applies (7), and then step 11's value before distress is
  the floor.
- **The chance of distress**: the cash covers the debt, 0.0% (25); rated on the cover (78, from
  AAA to D), a company whose operating profit is not above zero rated D whatever the cover;
  no rating for want of an
  interest expense or of a debt line (none), and then no chance is charged, step 10 has no
  distress sale and step 11 adds no weighting.
- **A distress-sale value of zero** (32): the line ends "not below zero" and gives zero.
- **A going-concern value not above zero** (22) and **refused for its value** (17), as 5.3.
- **A minority interest** (48), **committed shares**, **a value outside**, **another currency**
  (8).

### 5.5 The Start-up route, eight steps

Method 6b.2 to 6b.4. The panel's title is "What the price needs", and it opens with: "Fairband
gives no value for a Start-up: its revenue history is too short for a forecast. These steps show
the revenue the company needs in year 10 for today's price to equal the value of the business."

1. **What the price pays for the business.** Market cap + debt + minority interest − cash.
2. **Revenue needed in year 10.** Fairband searches for the revenue of year 10 at which the
   business is worth the amount of step 1. Every later step runs at that revenue. The revenue
   moves to it in a straight line from the revenue of the last twelve months.
3. **Operating profit and tax of each year.** A straight line from the operating profit of the
   last twelve months to the target margin's share of the revenue of year 10; the tax.
4. **Reinvestment of each year.** As 5.3's step 6, at the mature peers' sales to capital.
5. **Free cash flow of each year, and its value today.**
6. **Value of the years after year 10.** As 5.3's step 8.
7. **Value of the business at that revenue.** The ten years' value today + the value today
   after year 10. It is the amount of step 1, and the panel says so.
8. **The cash beside it.** Net cash a share, (cash − debt − minority interest) ÷ (diluted
   shares + committed shares); the cash burned in the last twelve months and the years the cash
   covers it.

The table: year, revenue, operating profit, profit after tax, reinvestment, free cash flow,
value today; the row after year 10; "Value of the business at that revenue".

The cases (40 rows with steps):

- **The requirement is a revenue** (35): the eight steps.
- **Fairband cannot work out the revenue** (5): the engine's reason after a colon, "no revenue
  reaches the price" (3), "no sales-to-capital" (1), "no target margin: 1 mature peers" (1), "no
  statutory tax rate", "no market cap". The panel is then step 1, the sentence and the cash
  step, with no year picker and no table; without a market cap step 1 is absent too. The steps
  are numbered in the order shown.
- **The net cash covers the price** (none): step 1, "The net cash covers the price, so the
  price needs no revenue.", the cash step. The engine's ramp at a revenue of zero is not shown.
- **The business is worth the amount with no revenue in year 10** (none): step 1, a sentence
  that says so, the cash step.
- **No revenue of the last twelve months on file**: the line starts from zero and says why. A
  revenue of zero on file (29) reads as a figure.
- **No operating profit of the last twelve months**: the line starts from the last fiscal
  year's, and says so.
- **The burn**: burned and covered (38); not burning; burned with no cash figure on file, so no
  cover; no cash flow on file, so no burn. **No cash figure on file**: the cash counts as zero,
  and a sentence says so.
- **A Wide moat**, **a minority interest**, **committed shares**, **another currency** (5), as
  5.3.

### 5.6 The words

The rules of part 1 hold (its 6.4 and 10): plain words, the names of its 6.2 for an input, a
sentence where the mockup has one, pairs of FORMULA and NUMBERS (or YEAR n) with the result in
bold, and a negative figure in brackets after an operator. The plain words for the method's
terms: operating profit, profit after tax, free cash flow, value of the business, owners' part,
net current assets, interest cover, chance of distress.

The mockup's sources (`2026-12-07-valuation-tab-part-2-mockup/words.js`) are the reference for
each line this document does not spell out. This document changed these from the mockup:

1. Every division by the share count names "(diluted shares + committed shares)". The mockup
   wrote "shares" in the floor and the distress sale.
2. The sentence after a refused value is one sentence (D2). The mockup added "Change an input
   to see what would give one."
3. The record gives the loss a year uses, so the page takes no minimum of two figures, and the
   sentence on year 10's tax reads that figure.
4. A year 10 with no profit "makes no profit, so it pays no tax". The mockup said "makes a
   loss", false at zero.
5. Revenue-growth: a growth held equal to the terminal growth; the second formula where the
   convergence year is before the last year.
6. Decline: the opening names years that are not a run (year 3 held, year 4 the analysts');
   a decline rate of zero; the median's count of fiscal years; "interest expense", not
   "interest paid"; step 11 names the going-concern value or the floor, whichever stands; the
   floor "not above" the going-concern value.
7. Start-up: the opening sentence's reason; the two cases where the price needs no revenue,
   which the mockup drew as eight steps on a revenue of zero; the start of each line where a
   trailing figure is missing; the four cases of the burn; the cash not on file; the numbering.

One limit of part 1 stands here too: a year whose growth the owner or an agent set reads "takes
the analysts' growth" in step 2's opening (backlog B-380, which now covers these routes).

## 6. The page

- The panel stands where part 1 put it (its ruling R14), with part 1's classes and controls:
  the year select, year 4 at first; a click on a year's row; the open table with "Hide the
  years"; the last line on rounding. The picked year and the table's state are the tab's, shared
  by every route.
- The title is "How the value is calculated", and on a Start-up "What the price needs".
- A Start-up panel with no years has no year select, no table and no link.
- The tab's script reads `steps` as today. A record of one of the three routes draws the new
  lists; part 1's two draw as before.
- Nothing else on the tab changes. The Value panel still shows the refusal's sentence above a
  refused company's steps.

## 7. The documents

In the commit of the code each describes:

- `docs/method.md` 14.6: the paragraph on the Valuation tab says that a Mature Growth or Mature
  Stable result that values carries steps "and a result of another route carries none". It says
  instead which results of the three routes carry steps (5.1) and that those steps are read
  from the result's intermediates (5.2).
- `docs/backlog.md`: B-373 closed; the rows of section 10; B-380 widened.
- The Methodology page and the README say nothing of the formulas and stay.

## 8. Tests and acceptance

The tests mirror the package, as the plan lays out. They cover at least:

- The engine: the five statements of 5.2 on each route's test company; no steps for each
  refusal of D3; each case of 5.3 to 5.5 that changes a figure of the record.
- The route: the answer carries the record with camelCase keys; a trial that turns a refused
  value positive carries `valued`; the made-up answers of the page's tests hold exactly the keys
  the server's answers hold (part 1's test of the shapes).
- The page, in the manner of part 1's tests: each route's steps whole on one made-up company
  with year 4 picked; each case of 5.3 to 5.5 on its own made-up company; the table; the year
  pick; no symbol of the method in a line; the panel drawn on the server's own answers with a
  figure on each side of each sign.
- `tests/test_method_doc.py` for 14.6.

**Acceptance**, on a copy of the founder's store, on a scratch server started with
`--no-schedule`:

1. Two revalues of the one copy, by main and by the built code, leave every snapshot equal.
2. The census (`census.py` of the mockup, on the built answer's keys) reads every row of the
   four stages: each valued row's last step equals its stored value, each sum holds, and the
   count of rows with steps and without is the mockup's for the same copy.
3. Every one of those panels draws in a headless browser at years 1, 4 and 10 with no console
   error, no "undefined", "NaN" or "null" in its text and a figure on each side of each sign.
4. CRWD, TGT and RVMD open with the mockup's figures; a refused row (RIVN) shows its steps and
   the sentence; a foreign filer (LI) ends in US dollars; a dollar ramp (ABCL), a floor that
   applies (GME) and a Start-up with a reason (ACHR) read true.
5. On a refused row a trial of a higher target margin gives a value, and the last step is the
   Value panel's figure.
6. GOOG's panel reads as before part 2.

The founder then judges the tab in his browser before the merge.

## 9. Left to the builder

- The names of the records' fields and the layout of the engine's code among its modules.
- The split of the page's script, and how the three routes share part 1's panel.
- The exact words of a line this document gives in outline, in the mockup's manner and by 5.6.

## 10. Backlog rows this design adds

Found beside part 2 and not built in it:

- On a Decline company the tab lists Terminal growth, which the run-off does not read (method
  6a.10): a change of it moves nothing (TGT at 1% and at 4%: $82.36). And the route's operating
  margin is no input: B-384.
- Beside a Start-up's refusal the Value panel reads "on today's data, not saved": B-385.

## 11. The mockup and its census

The mockup is a throwaway working version: main at 9fedb0a with the steps of the three routes
read from the intermediates and the words in the page's script, run on a copy of the founder's
store of 6 Dec 2026. Its sources are in `2026-12-07-valuation-tab-part-2-mockup/`, with no data.

The census read the 302 rows of the four stages, one of them on Mature Growth by an agent's
stage, which has its panel since part 1. Of the other 301, 271 carry steps: 128 on the revenue-growth
route (36 of them refused for their value), 103 on Decline (17 refused) and 40 on Start-up (5
with a reason and no years). For every valued row the steps' value equals the stored value, and
for every row the sums hold: no mismatch. 30 rows carry none (D3): no moat class 18, no
sales-to-capital 3, incomplete NTM consensus 3, no target margin 2, no trailing revenue 2, no
diluted share count 2.

The store holds no company for some cases: a Wide moat on these routes, a Decline margin on the
last twelve months, a Decline row with no rating or no floor figure, a decline rate of zero, a
Start-up whose net cash covers the price. The tests draw those on made-up companies.

## 12. The build and the acceptance

**The build**, 7 December 2026, in nine tasks on the branch `worktree-valuation-tab-part-2`
(e2da203 to ebcc477, then the commit of the documents and of this readout). No version moved:
method 1.11, `fairband-review/4`, policy v20, schema 014. Each task passed a review of its own,
and one review read the whole branch at the end: no critical and no important finding, and four
minor ones. One commit repaired three of them (ebcc477, R8 to R10); the fourth is R12.

The build ruled at these points, each for the founder to overturn:

- R1 (5.2, 5.5): where the Start-up route leaves what the price pays uncomputed, for a missing
  input of the ramp, the record works it out as market cap + debt + minority interest − cash
  where the market cap is on file. So step 1 shows on a panel with a reason, as 5.5 draws it.
  Method 14.6 says so.
- R2 (5.5): a Start-up with no operating profit on file starts its ramp from zero, and step 3
  says "no operating profit is on file" (the record's `operatingIncomeSource` is "none").
- R3 (5.5): a price that net cash covers reads as such whatever input the route misses. The
  record's `needs` is "net-cash" first, then "unknown" with the route's reason, then "nothing",
  then "revenue".
- R4 (5.1): a Start-up record has no `valued` field. A Start-up never has a value, and `needs`
  names its case.
- R5 (5.2): the record reads the return on new capital from the intermediates, which hold it;
  it computes only what they do not hold.
- R6 (5.6): a negative figure that stands first before × or ÷ is in brackets on every route,
  the Decline fade's line included: "(−4.0%) × (10 − 6) ÷ (10 − 3)".
- R7 (5.4): on the trend at a decline rate of zero, step 1 says "The decline rate is 0.0%, so
  year 1 keeps the revenue of the last twelve months." and step 2 is one sentence, "The decline
  rate is 0.0%, so the revenue stays as it is in every year."
- R8 (5.3, 5.4): under an owner's setting of 3 high-growth years no year holds the growth, so
  step 2 says where the figure in the fade's formula comes from: "The formula below reads the
  growth held after year 3, which Fairband caps at …". A fade of one year reads "Year 4 grows
  at the terminal growth." One year left on the run-off after the analysts' years reads "Year 5
  neither grows nor shrinks."
- R9 (5.4): the words of the median end "on file": "the median of the 4 fiscal years, of the
  last five, that have a margin on file". A company with four fiscal years on file reaches the
  route by a stage change.
- R10 (7): method 14.6 states R1's figure.
- R11 (5.6): a figure that rounds to zero prints with no minus sign in every format of the
  panel. The words beside it still follow the sign of the figure in full. The copy held such a
  figure, a year's free cash flow a little below zero, which read "−$0.0M".
- R12: commit 9c218c0 rewrote two assertions of
  `test_the_formulas_panel_draws_the_server_s_answers` and its message does not name the test;
  the next commit's message does. The message stands as written.

Found beside the build:

- Part 1's `mature_steps` read a Wide moat's rule before it checked the route, and raised an
  error on a valued Wide result of a route on revenue. On main a trial of a Wide moat on a High
  Growth, Young Growth or Decline company answered an error. Commit fe69fa5 repaired it, with a
  test in the engine and a test of the route.
- The Screen's read slows far more than in proportion when several run at once: B-389.
- A scratch server on a copy with no `logos` folder fetches logos from the vendor's image host,
  which the first panel run of this acceptance did 62 times before it was stopped: B-390.
- The leftovers of the reviews: B-386 (the engine), B-387 (the page), B-388 (a reason's words).

**The acceptance**, 7 December 2026, on a copy of the founder's store made that day, on a
scratch server of the built code with `--no-schedule`, an empty configuration folder and no key.
Every step passed.

1. Two revalues of the one copy, by main's code (7aabbaf) and by the built code (ebcc477):
   1,599 snapshots compared and 1,599 equal; 181 reviews compared and 181 equal. No value, level,
   route or refusal moved.
2. The census read the 302 rows of the four stages. 271 carry steps on the three routes: 128 on
   revenue-growth (92 valued, 36 refused for their value), 103 on Decline (86 valued, 17
   refused) and 40 on Start-up (35 with the revenue the price needs, 5 with a reason and no
   years). 30 carry none: no moat class 18, no sales-to-capital 3, incomplete NTM consensus 3,
   no target margin 2, no trailing revenue 2, no diluted share count 2. These are the mockup's
   counts of 6 Dec 2026. The 27,781 sums of the records hold, and the last step of each of the
   178 valued rows equals its stored value.
3. Every panel of the 271 companies drew in a headless browser at years 1, 4 and 10: 803 panels,
   384 of ten steps, 309 of eleven, 105 of eight and 5 of two. No console error, no "undefined",
   "NaN" or "null", no minus zero, no symbol of the method, and a figure on each side of each
   sign.
4. CRWD ($29.24), TGT ($82.36) and RVMD (net cash of $14.72 a share) open with the mockup's
   figures, each row of the three tables equal. RIVN shows its ten steps to −$34.33 and the
   sentence. LI ends in US dollars ($16.92). ABCL shows the dollar ramp ($0.71). GME takes the
   floor ($1.56). ACHR shows two steps and its reason, "no revenue reaches the price".
5. On RIVN a trial of a target margin of 25% in place of 5.2% gives $7.67. The sentence of a
   value not above zero leaves, and the last step equals the Value panel's figure.
6. GOOG's panel reads the same on main's code and on the built code at years 1, 4 and 10, text
   for text.

The founder then judges the tab in his browser before the merge.
