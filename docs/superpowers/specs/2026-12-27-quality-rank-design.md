# The Quality rank: design

Its windows changed the same day: version 2 of the rank reads the return on capital over three
years and Stability over five, where this design reads ten
(`docs/superpowers/specs/2026-12-27-quality-windows-design.md`). `docs/method.md` 17 states
what runs.

Status: written 2026-12-27 from the founder's brainstorm of 2026-12-19 to 2026-12-27, quoted in
the decision log. The founder decided that each company gets a mechanical quality rank rooted in
the literature; that the rank has five parts named Returns, Stability, Cash conversion, Dilution
and Safety; the three repairs of section 4.1; the look of the rank on the Screen and on the
company page (sections 10 and 11); the tooltips; and a section on the Methodology page. Every
other choice below is Claude's, marked *my call* where it is more than a reading of those
decisions, and can be overturned as any other. A builder's read of the first draft (an Opus 5.5
subagent, 2026-12-27) found the gaps that sections 8, 9, 10 and 12 now close. The founder
approved the design on 2026-12-27 ("Approved, proceed"). The build plan is
`docs/superpowers/plans/2026-12-27-quality-rank.md`. The design was built on 2026-12-27 in Tasks 1
to 8 of that plan, on the branch `quality-rank`: the decision log's part "The build" states what
the build decided beyond or against this text, and sections 8.3, 9, 10 and 11 say what was built.
The acceptance (section 15) ran on 2026-12-27 on a copy of the live store, and the part
"Acceptance readout" at the end gives its counts. A review of the whole branch ran on 2026-12-27
and found no critical and no important issue; its minor findings were corrected in the commit
after it, or are B-475 to B-479 in the backlog. On the founder's word of 2026-12-27 ("Merge and
push") the branch's CI passed on Ubuntu and on Windows, main took the branch, `fairband.service`
restarted and applied migration 018, and a revalue of every company made the first ranking of the
live store; the readout's last part gives its counts.

No valuation moves. The engine's routes, the classifier, the universe rule and the policy are not
touched, so the method stays `fairband-mechanical/1.11` and the policy v20. The rank has its own
version, `fairband-quality/1`. The store gains migration 018, two tables. `docs/method.md` gains
section 17 and the Methodology page a section, in the commit that adds the rank's code. No vendor
call is added.

## 1. What this is

Fairband says what a company is worth and how sure the value is. It does not say how good the
business is. The owner judges quality before price (his rule for a leads list, 2026-12-04), and
today he judges it from the moat class, a three-word class, and from his own reading.

The Quality rank is one number from 0 to 100 for each company: its place among all companies of
the universe on five parts of business quality, read from ten years of its financial statements.
100 is best. The Screen shows it as a bar of five segments, and the company page shows the number
and its five parts.

The rank is a signpost, as the mechanical value is. It reads the record, not the future: it does
not know the source of an advantage, the management or the runway ahead.

## 2. Goals

- One rank a company, computed by a rule with no judgment, the same way for every company.
- Each measure comes from a published source; a repair of ours is named as ours.
- The parts are shown, so a reader sees why a rank is high or low.
- The Screen can be sorted by it.

## 3. The founder's decisions

1. A mechanical quality rating for each ticker, "rooted in best practice and prominent
   literature".
2. The five parts are named Returns, Stability, Cash conversion, Dilution and Safety.
3. The three repairs of section 4.1: cash conversion as one measure limited to 100%; each yearly
   return limited, and its spread taken against the company's own average; a company at a limit
   takes the rank 100.
4. The windows of section 8.1: ten years for the record, five for dilution, three for safety.
5. Company page: a block "Quality" with five horizontal bars, not a spider chart. A part's bar
   and its number fade with its value over the widest range. The overall number does not fade.
   Every part has a tooltip that defines the part.
6. Screen: a bar of five segments in place of the number, each segment 20 points: 91 fills five.
   The bar's tooltip shows the number, and a sort on the column sorts on the number. In that
   tooltip the word Quality and its number are more pronounced, and the five parts are smaller
   and fainter.
7. The column's tooltip says that this is a quality ranking and names its parts.
8. The Methodology page gets a section on the rank.

He worked from this advice of Claude's and did not object to it: a percentile rank across all
companies, the parts weighted equally, Safety ranked inside the industry, the column named
"Quality", the position in the industry as a second figure, and "short record" for five to nine
years.

## 4. What two tests showed

### 4.1 The trial of 2026-12-27

On a data pull of 17 December 2026, 1,347 companies, the literature's eight measures gave odd
ranks in two parts. No code of the trial is in the repository.

- **Cash conversion.** The accruals measure, (net income − operating cash flow) ÷ total assets,
  rewards heavy depreciation: Visa turned 100% of its profit into free cash and ranked 30. The
  conversion ratio has no upper bound where the profit is small: Ford ranked 88. *Repair:* one
  measure, limited to 100%; the accruals measure is dropped.
- **Stability.** The standard deviation of the yearly return, in points, punishes a very high
  return. Apple has almost no capital, its yearly return ran from −7,109% to 1,243%, and it
  ranked 20. *Repair:* each yearly return is limited to the range that holds 90% of all yearly
  returns, and the spread is divided by the company's own average return.
- **Ties.** With the middle rank for a tie, a company with more cash flow than debt ranked 72 in
  Safety, because many peers tie with it. *Repair:* a company's rank is the share of companies it
  is at least as good as, so a company at a limit takes 100.

The spread against the company's own average is our repair. It has no source in the literature,
which takes the spread in points.

### 4.2 The probe of 2026-12-27

A throwaway script ran the method of section 8 on the live store, opened read-only, with no
vendor call. It read each company of the latest universe once.

- 1,571 companies. 1,453 get a rank. 117 have fewer than five years of return on capital, and 1
  has fewer than five years of cash flow.
- The limits of the yearly return are −51.5% and 48.7%, over 13,019 years.
- 748 years of 178 companies have capital at or below zero. 67 companies have a ten-year capital
  sum at or below zero.
- 493 companies, 34%, are at the conversion limit. 344 have a ten-year net income at or below
  zero.
- 1,198 companies have a record of ten years, and 255 of five to nine.
- Safety ranks 16 companies in their sector, since their industry holds fewer than three. 269
  companies have a debt cover at its limit of 1.
- The five segments of the Screen's bar hold 297, 291, 291, 290 and 284 companies.
- Assembly of one company's inputs took 1.3 seconds alone, and 0.4 seconds in six parallel reads.

| Company | Quality | Returns | Stability | Cash conversion | Dilution | Safety |
|---|---|---|---|---|---|---|
| Visa | 99 | 89 | 87 | 100 | 86 | 100 |
| Apple | 98 | 99 | 100 | 62 | 85 | 100 |
| Fastenal | 92 | 97 | 98 | 52 | 53 | 100 |
| NVIDIA | 92 | 100 | 92 | 47 | 61 | 100 |
| Microsoft | 87 | 86 | 93 | 45 | 60 | 100 |
| Caterpillar | 70 | 73 | 71 | 56 | 87 | 50 |
| Coca-Cola | 58 | 81 | 87 | 55 | 54 | 25 |
| Ford | 37 | 9 | 20 | 100 | 51 | 46 |
| Uber | 17 | 41 | 19 | 24 | 23 | 42 |
| Boeing | 4 | 6 | 27 | 24 | 17 | 11 |

The probe read every company against a hurdle of 9%. Section 8.2 reads a company in another
currency against the hurdle in its currency, so a foreign filer's Stability can differ a little.

## 5. Non-goals

- No value, level, designation or moat class reads the rank. The engine does not read it.
- No signals beside the rank in this version: no distress, manipulation or loss mark. The Altman
  Z″ and Piotroski F columns stay as they are. Fairband holds no Beneish M.
- No filter on the rank, no column in the Statistics view, no block in the Screen's drawer.
- No history of a company's rank. The ranking in force replaces the one before.
- No reference kind for the rank: a report cannot cite it in this version.
- No setting. No growth measure inside the rank.
- The portfolio's default columns do not change.

## 6. Anti-goals

- A rank that looks exact. It is shown as a whole number and as five segments.
- A rank that a reader takes for a judgment of the future. The Methodology section says what it
  cannot know.
- A rank that differs between two tickers of one company.
- A Screen that grows louder. The column is one small bar, in one colour.

## 7. Approaches

1. **Compute at the read.** The Screen's read computes every company's measures and ranks them.
   Nothing is stored. Assembly takes 0.4 to 1.3 seconds a company (4.2), so a read of the Screen
   takes minutes. Rejected.
2. **Keep the rank in the snapshot.** A snapshot is appended and never changed, and a rank
   depends on every other company. A scoped refresh of one company then leaves every other
   snapshot with a rank of an older population. Rejected.
3. **Rank at a full refresh only, as the deciles are.** Simple, but a company's rank waits for
   the next full refresh after its annual report.
4. **Measures at the value step, a ranking after every value stage** (chosen, *my call*). The
   value step already holds the company's inputs, so its measures cost one more read of its
   annual lines. The measures are kept in a table of their own, one row a company. After the
   value stage, the ranking reads every company's stored measures and ranks them: arithmetic on
   about 1,500 rows. A company's rank follows its statements at the refresh that reads them, and
   every rank on the page comes from one population.

## 8. The method

The rank's code is a pure module, `engine/quality.py`. One function reads a company: it gives
the company's record, each kept year's NOPAT and average capital with the company's inflation
differential, and the five measures that need no other company. One function ranks a population:
it finishes the two measures of Stability, which need the population's limits and the hurdle in
force, and forms the ranks. The module raises on nothing the data can hold: a missing line gives
no measure and a reason. Its numbers live in the code, as the moat rule's do (`docs/method.md`
4.9a), and none is a setting (*my call*). The one policy value it reads is `required_return`.

### 8.1 The measures

Seven measures in five parts. "Kept years" are the ROIC years of `docs/method.md` 4.5: the last
ten fiscal years that have a NOPAT and both capitals, at least five. A fiscal year's lines are
its annual statements' as `annual_lines` reads them.

| Part | Measure | Formula | Better |
|---|---|---|---|
| Returns | Return on capital | Σ NOPAT ÷ Σ average invested capital over the kept years | higher |
| Returns | Gross profitability | gross profit ÷ total assets, the mean of the last three fiscal years | higher |
| Stability | Years above the hurdle | the share of the kept years whose return is above the hurdle | higher |
| Stability | Relative spread | the standard deviation of the limited yearly returns ÷ their mean | lower |
| Cash conversion | Cash conversion | Σ (operating cash flow − capital spending − stock-based pay) ÷ Σ net income over the last ten fiscal years, at most 1 | higher |
| Dilution | Share change | ln(diluted shares of the newest fiscal year ÷ those of five years before) | lower |
| Safety | Debt cover | operating cash flow ÷ total debt, limited to −1 and 1, the mean of the last three fiscal years | higher |

### 8.2 The rules of each measure

- **Return on capital.** A capital sum at or below zero ranks above every company where the
  NOPAT sum is above zero, and below every company otherwise: the moat rule's reading (4.9a). No
  infinity is stored: the row holds a word for the case.
- **Gross profitability.** A year needs both lines and total assets above zero. The measure needs
  two of the three years.
- **Years above the hurdle.** The hurdle is the required return in the company's reporting
  currency, (1 + r) × (1 + d) − 1, with r the effective policy's `required_return` and d the
  company's inflation differential (`docs/method.md` 7.5); d is zero for a USD company and for a
  company with no differential on file (*my call*). A year with average capital at or below zero
  is above the hurdle where its NOPAT is above zero, and below it otherwise.
- **Relative spread.** The limits are the 5th and the 95th percentile, by the inclusive method
  the deciles use, of the yearly returns of every kept year with capital above zero of every
  ranked company. A yearly return outside the limits takes the nearer limit. A year with capital
  at or below zero takes the upper limit where its NOPAT is above zero, else the lower. The
  standard deviation is the population's. A mean at or below zero ranks below every company with
  a mean above zero.
- **Cash conversion.** A year needs its operating cash flow, its capital spending and its net
  income. Stock-based pay not presented counts as nil. Capital spending carries FMP's sign, so a
  year's free cash flow is the operating cash flow plus `capitalExpenditure`. The measure needs
  five years. A net income sum at or below zero ranks below every company with a sum above zero.
- **Share change.** The counts are the annual income statements' weighted-average diluted
  shares, as stored. The newest year is the newest fiscal year with a count above zero. Where
  the count five years before it is missing or not above zero, the measure reads four years
  back, else three, and scales the logarithm by 5 ÷ the years (*my call*).
- **Debt cover.** Total debt is short-term debt plus long-term debt of the fiscal year's balance
  sheet, a line not presented counting as nil. A year with no debt has a cover of 1. A year
  needs its operating cash flow and a balance sheet. The measure needs one year.

### 8.3 The ranking

A company is **ranked** when it has all seven measures. The ranked companies are the population,
and every rank is taken among them (*my call*: the trial ranked each measure among the companies
that had it).

    rank(x) = 100 × (members whose figure is no better than x's) ÷ (members)

So the best member has 100, and members with equal figures share the higher rank.

1. Each measure is ranked across the population, except the debt cover.
2. The debt cover is ranked inside the company's **group**: its industry where the industry
   holds three ranked companies or more, else its sector, else the population.
3. Returns is the rank, across the population, of the mean of its two measures' ranks.
   Stability is formed the same way. Cash conversion, Dilution and Safety are their one
   measure's rank.
4. Quality is the rank, across the population, of the mean of the five parts.

The ranks are worked out as exact fractions, so equal figures tie exactly, and stored unrounded,
as floats. The page rounds a rank to a whole number, half up.

A company's **position** is one plus the number of its group's companies with a higher Quality,
out of the group's size: "3rd of 15 in Industrial - Distribution".

### 8.4 A company with no rank

A company with a measures row and no rank has a reason, the first that holds:

1. "fewer than five years of return on capital"
2. "no gross profit or total assets on file"
3. "fewer than five years of cash flow and net income"
4. "no share count three years back"
5. "no operating cash flow or balance sheet in the last three years"

### 8.5 Known limits

- A split that FMP did not yet restate in the older fiscal years reads as dilution until it does.
- The sums of the return on capital and of the cash conversion read the fiscal years as stored,
  whatever their currency, as the ten-year aggregate ROIC does.
- A return on capital in a currency with high inflation ranks beside one in US dollars.
- A company with a financing arm has an operating cash flow far above its profit, so its Cash
  conversion is at the limit: Ford.
- A company with no debt has the top debt cover, whatever its cash flow.
- A zero that the vendor gives for stock-based pay is read as zero.

## 9. When a ranking is made, and what is stored

- **The measures.** The value step of a main ticker (`run._value_symbol`) reads the company
  (section 8) from the inputs it built and from the company's annual lines, and writes the
  record and the five measures in the snapshot's transaction, one row a company under its main
  ticker, the row before replaced. A refused company gets its row too: it needs statements, not
  a value. A company whose fetch or valuation fails writes no row, and its row on file stays.
- **The ranking.** A new stage, `quality`, follows the value stage of every refresh that values,
  unless a cancel stopped that stage. It reads the rows of the latest universe's companies, each
  once through its main ticker, finishes Stability on the effective policy's hurdle, ranks, and
  replaces every company's ranks in one transaction. It deletes the row of a company the latest
  universe no longer holds.
- **The guard.** A full refresh that ends `done` and a revalue of every company always make a
  ranking where the latest universe holds a company. A scoped refresh, a revalue of named
  companies (`run.revalue_company` among them) and a full refresh that a 429 stopped make one
  only where a ranking of the current version is on file, so a ranking never rests on a few
  companies. The deciles have the same rule (`docs/method.md` 3.3).
- A ranking reads only rows of the current version. A refresh that a cancel stops makes no
  ranking. A price refresh makes none. An override or a review moves no rank.
- Every refresh that values enters the stage `quality`, also where the guard makes no ranking,
  but one that a cancel stopped in its value stage, which ends there. The run bar shows the
  stage's own name: no word is added for it (decided at the plan).
- The record holds the cash conversion without its limit of 1. The ranking applies the limit, so
  the company's detail can show the raw figure (decided at the plan).
- **A company of several tickers** has one rank. A read under any of its tickers answers the
  company's.
- **Migration 018** adds two tables. `quality_rankings`: one row a ranking, with its refresh, its
  version, its time, the hurdle, the two limits and the counts of ranked and unranked companies;
  the newest row of the current version is the ranking in force. `quality`: one row a company
  under its main ticker, with its record, its measures, the years each used, its five part
  ranks, its Quality, its group and its position, its reason where it has no rank, the version,
  and the refresh that wrote the record. The earlier ranks of a company are not kept (*my call*).

Before the first ranking every row shows no rank. Going live runs a revalue of every company
(section 15).

## 10. The Screen

- **The row.** Three more fields on every row, a placeholder row and a linked ticker's too:
  `quality`, the exact rank or null, a row key, so `/api/screen` and the `screen` tool sort on
  it, rows with none last; `qualityParts`, the five part ranks by `returns`, `stability`,
  `cashConversion`, `dilution` and `safety`, or null; and `qualityNote`, the reason of 8.4 or
  null. The last two are no row keys.
- **The column.** Key `quality`, head "Quality", after Phase in the default list, which becomes
  ten columns. The reader's saved column list (`fairband.columns`) gains the column once, after
  Phase, or after Company where it has no Phase, else after Ticker, as it gained the Day column
  (`withDay`). The Columns menu offers it in every scope.
- **The cell.** A bar of five segments. With q the rank rounded to a whole number, the bar fills
  max(1, ⌈q ÷ 20⌉) segments: 91 fills five, 80 four, 65 four and 7 one. A filled segment is
  `chart-1`, an empty one `chart-mid`, and `hairline` on a hovered row, a pointed row and the open
  row. A segment is 14 by 8 px with a gap of 3 px, as the mockup draws it, and its corner is
  `radius-sm`, 3 px, where the mockup drew 2 px. The cell is an image named "Quality 73 of 100.
  Returns 98, Stability 20, Cash conversion 42, Dilution 85, Safety 65."
- **No rank.** An em dash, with the reason as its title (*my call*).
- **The tooltip.** The page draws it, since the browser's own tooltip has one style of text. It
  opens while the pointer is on the bar and closes when it leaves or the page scrolls, at once,
  with no transition. It has the look of the charts' tooltip (`fb-c__tip`: `surface-raised`, a
  1 px `border`, `radius-md`, `shadow-popover`). Its head is the word Quality, in `heading`, and
  the whole number, in `figure-lg`, the largest type of the tooltip, both in `ink`. Under a
  hairline, five rows: a part's name, in `label`, and its whole number, in `figure-sm`, both in
  `ink-muted`, fainter than the head. It stays inside the window.
  It is the Screen's first drawn tooltip; the page draws two others, the charts' and the
  Research tab's box of a cited number.
- **The column's help** (`COLUMN_HELP.quality`): "Quality rank among all ranked companies: 100
  is best, and each segment is 20 points. Equal parts: Returns, Stability, Cash conversion,
  Dilution and Safety." Every column's help has at most two sentences and 160 characters
  (`tests/web/test_column_help.py`), so the parts' definitions stand on the company page's rows
  and on the Methodology page (changed at the plan; the first text had 440 characters).

## 11. The company page

`/api/companies/{symbol}` gains `quality`: null where the company has no row, else the rank, the
five parts, the seven measures, the kept years, the group's name, kind, size and the position,
the reason, the version, and the population's size and the ranking's time where the company's
row carries the id of the ranking in force ("The build", 12). The MCP `company` tool carries it,
since it reads this route.

The Overview gains a block, "Quality", between Fairband value and Key statistics.

- **The head.** "Quality", and at the right, in caption: "rank among all companies, 100 is
  best".
- **The number.** The whole number, the block's largest figure, at full strength. Beside it two
  lines in caption: "at or above 91% of companies" and "3rd of 15 in Industrial -
  Distribution". A record of five to nine kept years adds a third: "short record: 7 years".
- **The parts.** Five rows in the order Returns, Stability, Cash conversion, Dilution, Safety,
  each under a hairline: the name, a thin bar on a `chart-mid` track, and the whole number. The
  bar's fill, in `chart-1`, is as wide as the whole number. The fill and the number take the
  strength 0.15 + 0.85 × n ÷ 100, n the whole number, written with two decimals. The name and
  the track do not fade.
- **The part's tooltip.** The browser's own, on the row (*my call*): the definition, then
  "Rank 52 of 100." The row's accessible name is the same sentence.
  - Returns: "Return on invested capital over ten years, and gross profit ÷ total assets over
    three years."
  - Stability: "The share of the last ten years with a return on invested capital above the
    hurdle rate, and how little that return varies from year to year."
  - Cash conversion: "Free cash flow after stock-based pay ÷ net income over ten years, counted
    up to 100%."
  - Dilution: "Change in the diluted share count over five years. A falling count ranks higher."
  - Safety: "Operating cash flow ÷ total debt over three years, ranked within the industry."
- **No rank.** The head and one line in body: "No rank: " and the reason. A company with no row,
  or with a row no ranking has read yet, which has no reason, has "No rank yet."

The pictures the founder judged are frames G and H of the mockup, kept outside the repository
with the trial's and the probe's scripts (`~/fairband-leads/research/quality-mockup-2026-12-27/`,
`final-overview-dark.png` and `final-screen2-dark.png`). They show real companies, so they are
not committed.

## 12. The documents

- **`docs/method.md`**: the head's table names the Quality version; a new section 17, "The
  Quality rank", states sections 8 and 9 of this design with worked numbers of one company read
  from the store; section 10 says which refresh makes a ranking; section 11 gains the row
  "`fairband-quality/1`, method 1.11, policy v20", which leads with the Quality version because
  eight tests read the last row that starts with "| 1." as the review method's; section 12
  gains the sources. Section 13 gains no term: the reports' glossary must equal it
  (`reports/render.py`), and no report cites the rank, so section 17 defines its own terms.
- **The Methodology page**: a section "The Quality rank" after "The flags": what the rank is and
  is not, the five parts and their measures, how a rank is formed, who has no rank, when it is
  made, and a worked example with a link to today's row. The example's figures are read again at
  a change of the Quality version.
- **The "quality warnings" keep their name** (*my call*). They are the twelve flags that say a
  value may be wrong, and they do not enter the rank. The rank's section of the Methodology page
  and section 17 of `docs/method.md` say so in one sentence each. A new name for them would
  change the agents' playbook, which an agent's host installs, and the glossary of every
  published report (`reports/render.py`), so it is a backlog item.
- **The brand book and `CLAUDE.md`**: one sentence, the founder's of 2026-12-27. In the Quality
  block a part's bar and its number fade with the part's rank, the one place a figure reads
  below 4.5:1, and the row's title and name carry the number. `ScreenTable.md` names the column,
  its cell and its tooltip. The archive is repacked with its README's note, as for the loading
  bar. The archive holds no copy of the app's bundle, so only these three documents change in
  it.
- **The sources** (the literature report of 2026-12-19 records how each was checked): Asness,
  Frazzini and Pedersen 2019 for a ranked composite of equal parts; Novy-Marx 2013 for gross
  profitability; McKinsey, Mauboussin and Morningstar for the return on capital against its
  cost; MSCI's quality index method for the 5% and 95% limits and for earnings variability;
  Buffett 1986 and 1992 for cash earnings after stock pay; Pontiff and Woodgate 2008 and Daniel
  and Titman 2006 for share issuance; FTSE Russell's ground rules for operating cash flow ÷
  debt, against the industry, limited to one. Ours, with no source: the spread against the
  company's own mean, the limit of 100% on the conversion, and the windows.
- **The backlog** gains the non-goals of section 5 that are worth a later look: the signals, a
  filter, the rank's history, a reference kind for reports, and a new name for the "quality
  warnings" and for the reports' "Quality scores", the group of the Altman Z″ and the Piotroski F
  on the Research tab and in the export.

## 13. Tests the builder must write

- Each measure on synthetic years: its formula, its window, and each rule of 8.2 (capital at or
  below zero, a net income sum at or below zero, the limit of 1, the fall back to four and three
  years, no debt, a missing line).
- The ranking: a tie at the top is 100; the limits of the yearly return; Stability on the hurdle
  in force at the ranking; the group's fall back to the sector and to the population; the mean
  of the parts; the position; each reason of 8.4 in its order.
- The run: the value step writes the row in the snapshot's transaction, for a refused company
  too; each refresh kind of section 9 makes or does not make a ranking, a full refresh a 429
  stopped among them; the guard; a failed company keeps its row; a company that left the
  universe; a cancel; a linked ticker reads its company's rank.
- The migration, and that the revalue of a store moves no snapshot value.
- The routes: the three row fields, the sort on `quality` with the rows of no rank last, the
  detail's `quality`, and the `screen` tool's answer.
- The page: the segments of 0, 7, 20, 21, 65, 80, 91 and 100; the dash and its title; the
  tooltip's head and rows; the saved list that gains the column once; the column's help; the
  block's number, lines, bars, strength and titles; the two states with no rank.
- The documents: `docs/method.md` names the version, the parts and every number of 8.1 to 8.3;
  the Methodology page has the section; the brand book and `CLAUDE.md` have the sentence.

## 14. Where the mockup differs

- The mockup's figures are the trial's, on the old measures: Fastenal's Cash conversion is 25
  there.
- Frame G's tooltip names the accruals measure, which is dropped.
- Frame G says "higher than 91% of companies". The page says "at or above", which is true for a
  tie.
- Frame H shows a dash for a refused company. The build ranks a refused company that has the
  statements.
- Frames A to F carry the old names, Durability and Cash backing.

## 15. Acceptance

1. The full check of `CLAUDE.md` passes, and the branch passes the Windows CI before a merge.
2. On a scratch copy of the live store, served with `--no-schedule`: a revalue of every company
   under main, then one under the branch. Every snapshot value of the second equals the first's.
3. The second revalue ranks about 1,450 companies. The ten companies of 4.2 are within 3 points
   of its table, or the readout explains the difference.
4. A scoped refresh of one company changes that company's measures and makes a new ranking. A
   price refresh makes none.
5. In the cached Chromium, in both themes, at 1366 and 1920 px wide: the Screen's column, its
   sort both ways, the tooltip on a row near the bottom, a row with no rank, and the company
   page's block for a ranked company, a short record and a company with no rank, against frames
   G and H.
6. The founder's own look, before the merge. Then, on his word: the merge, the restart of the
   live service, which takes migration 018, a revalue of every company, and the push.

## 16. Left to the builder

- The files' names and the tables' columns, but the tables' names, the row's three fields and
  the detail's `quality`.
- The classes and the type sizes of the bar, the tooltip and the block, inside the design
  system's tokens, to the look of frames G and H.
- Where the tooltip stands against the bar, and how it stays inside the window.
- The run bar's word for the new stage, where it names stages.
- The storage keys of the saved lists' mark.

## Decision log

The founder's words, 2026-12-27 unless dated.

- 2026-12-19, the rating's base: the tests are to be "rooted in best practice and prominent
  literature". Two research reports followed, kept outside the repository.
- The column's help and the Methodology page: "make sure the tool tip explains that this is a
  quality ranking, and show the different parts that this rank is composed of in the tool tip.
  Also add a section on this in the methodology page."
- The look, after the mockup's frames A to F: "I like using the bar, with the widest
  transparency range, but don't apply the transparency on the overall quality score, only on the
  subparts. Also, make sure you have tool tips on every part defining what each part is. Now on
  the screen, rather than just show the number, show a bar like this [a bar of three segments]
  but make it consist of 5 parts, and on the tooltip for the bar, show the actual number value,
  and when we sort on it, sort on the number."
- The segments: "like you interpreted it, 91 fills 5 segements etc."
- The Screen's tooltip: "have the quality and its score more pronounced, and the its parts with
  smaller font and more transparent or less pronounced." On frame H: "looks good now."
- The names: "use Cash conversion and Stability please".
- The three repairs of 4.1, shown with their effect on seven companies: "I agree with the
  suggested changes."
- The windows, after Claude's advice of ten years for the record, five for dilution and three
  for safety: "ok proceed".
- **The build**, 27 December 2026, in Tasks 1 to 8 of the plan, on the branch `quality-rank`. The
  build decided these points beyond or against the design's text, each read again in the code
  before it was written here; sections 8.3, 9, 10 and 11 now say what was built where their text
  said otherwise. The acceptance (section 15) ran after it, on 2026-12-27: see the part
  "Acceptance readout".
  - *The method (8).* (1) A fiscal year whose total debt is at or below zero counts as a year with
    no debt: its cover is 1 (`engine/quality.py`, `_debt_cover`). (2) A figure of the annual lines
    that `quality_years` reads (`refresh/quality.py`) reads as no line where it is not finite, an
    infinity or a NaN, so none of those lines can fail a company's valuation in the snapshot's
    transaction. The kept years' NOPAT and capital, which come from the ten-year ROIC, have no such
    check. (3) The ranks are worked out as exact fractions, so equal means tie exactly; the stored
    ranks are floats, unrounded (`rank_population`). (4) With fewer than two yearly returns in the
    population there are no limits: no return is limited, a year with capital at or below zero is
    left out of the spread, and a company with no year left has a spread of 0. (5) An empty industry
    or sector name is no group. (6) The newest year of the share change is the newest fiscal year
    with a count above zero, the largest year whatever the order of the years read. (7) The limits
    are the first and the last of the nineteen cuts that `statistics.quantiles(n=20,
    method="inclusive")` gives, the 5th and the 95th percentile; the plan's constants `LIMIT_LOW`
    and `LIMIT_HIGH` do not exist.
  - *The run and the store (9).* (8) A refresh that a cancel stops in its value stage ends there
    and enters no stage `quality`; every other refresh that values enters it. (9) The ranking's
    universe is the main tickers of the latest universe: a company valued outside it loses its
    row at the next ranking and shows "No rank yet.", and before any universe there is no company
    to rank, so a revalue of every company makes no ranking there. (10) The record is written
    right after the snapshot's insert, inside the snapshot's transaction, and a failure inside
    that transaction rolls the record back with the snapshot. (11) The Screen reads only the rank
    and the reason of each row (`store/quality.py`, `row_quality_by_ticker`); the company's
    detail reads the whole row (`quality_row`). The plan's `quality_by_ticker` does not exist.
    (12) The detail's `ranked` and `rankedAt` are set only where the company's row carries the id
    of the ranking in force, its `ranking_id`. A record rewritten during a value stage keeps its
    row's `ranking_id` until the next ranking, so until then the detail shows the size and the
    time of a ranking that read the company's previous record. (13) A placeholder row, a
    ticker not yet valued, always shows no rank, also where its company has one (B-470).
  - *The Screen (10).* (14) The tooltip's word Quality takes `heading` and its number
    `figure-lg`; a part's name takes `label`, in sentence case, and its number `figure-sm`. (15) A
    segment's corner is `radius-sm`, 3 px, not the mockup's 2 px: the brand book's rule of tokens
    only. (16) An empty segment is `chart-mid`, and takes `hairline` on a hovered row, a pointed
    row and the open row, whose grounds equal or nearly equal `chart-mid`. (17) The tooltip stands
    4 px under the bar where 160 px of room are left below it, else above it; it starts at the
    bar's left edge, or ends at its right edge where the bar's left edge is within 200 px of the
    window's right edge; it keeps 4 px inside the window's left and right edges; and it closes
    when the page scrolls. (18) A row with no rank and no reason draws the dash with no title. A
    rank with no parts is named by its number alone, and its tooltip is its head alone. (19) The
    bar's box is as high as its row less the hairline, so the pointer finds the row it is on.
    (20) A saved column list with no Phase gains the column after Company, else after Ticker.
  - *The company page (11).* (21) Three states with no rank: no row, or a row with no rank and no
    reason, both "No rank yet."; a reason gives "No rank: <reason>." (22) The position's line for
    a company whose group is the whole population: "3rd of 1,453 companies". (23) Each part's row
    has the role `group`, so its accessible name is read. (24) A part's row is 31 px high, as the
    rows of the Fairband value block above it; the approved picture drew 35 px. (25) The strength
    of a part reads the whole number: 0.15 + 0.85 × n ÷ 100, written with two decimals.
  - *The tests (13 and the plan).* (26) `tests/store/test_quality_store.py` and
    `tests/refresh/test_quality_run.py`, not the plan's `tests/store/test_quality.py` and
    `tests/refresh/test_quality.py`: two test files of one name in folders with no `__init__.py`
    stop pytest at collection. The saved-list tests are in `tests/web/test_header.py`, and a
    driver, `tests/web/quality_bar.mjs`, runs the bar's handlers. (27) The plan's Review Focus 1
    says `statistics.quantiles` raises on fewer than two points; on Python 3.13 it raises on no
    point. The code gives no limits below two returns either way.
  - *The documents (12).* The brand book, `CLAUDE.md`, `ScreenTable.md` and the archive's README
    took their words in Task 8, and `docs/method.md` 11's row names the stage `quality`. The
    "Quality scores" that section 12 placed on the Financials tab are the reports' group of the
    Altman Z″ and the Piotroski F, on the Research tab and in the export (`reports/charts.py`);
    section 12 now says so. The leftovers are B-460 to B-481 in the backlog, B-474 split from
    B-467 at Task 8's review, B-475 to B-479 from the review of the whole branch and B-480 and
    B-481 from the review of its corrections; B-221 and B-40 name the archive's and the bundle's
    new patches.
- After the merge, of the build's three questions for him (B-478, the column's help of 155
  characters; B-479, a rank below 0.5 shown as 0; B-471, the tooltip's number at weight 500): "I
  fine with what exists now". Each stays as built, and the three rows are in the backlog's Done.

## Acceptance readout

Run on 27 Dec 2026 on the build's code at `3c740b8`; no Python file under `src/fairband/` changed
after `e4507c7`. The store was a copy of the live one: 17.1 GB, copied in 237 s with SQLite's backup
API, the source opened `mode=ro`. The copy stood at migration 17 with 119,266 snapshots. The
copy, the scripts, the logs and the pictures show real companies and their figures, so they stay
outside the repository, in the acceptance's own folder. Fastenal's worked numbers in
`docs/method.md` 17.7 and on the Methodology page are the one exception (section 12).

**1. The full check passes** on the acceptance's commits: ruff, ruff's format check, mypy, and the
tests, 8,254 passed and 8 skipped. `grep -rn "read_text()" src tests` gives 5 lines, all in
`tests/install/`. The same 5 are on main at `6a6be91`, where the Windows CI passes, and the branch
adds none. The CI of the branch's push of 2026-12-27 passed on Ubuntu and on Windows.

**2. Two revalues of one copy: no snapshot value moves.** The base commit's code (`git archive
6a6be91 src`, method `fairband-mechanical/1.11`, migration 017) ran refresh 363, a revalue: done
in 447 s, 1,590 tickers valued. The branch's code, after `migrate` applied `018_quality.sql`, ran
refresh 364, a revalue: done in 395 s, 1,590 tickers valued. The two refreshes' snapshots were
compared ticker by ticker: 1,590 in each, none in one alone. Of a snapshot's 27 columns, 24 were
compared, all but `id`, `refresh_id` and `created_at`. 23 are equal on every ticker.
`source_snapshot_id` differs on the 19 linked tickers alone: it is the id of the main ticker's
snapshot of the same refresh, and all 19 point inside their own refresh in both.

**3. The ranking** (ranking 1, made by refresh 364):

- 1,571 companies with a record: 1,453 ranked, 118 with a reason, none with neither. The reasons:
  "fewer than five years of return on capital" 117 and "fewer than five years of cash flow and
  net income" 1; the other three, 0.
- The hurdle 0.09. The limits of a yearly return −0.5154 and 0.4866 (stored −0.5154121682406057
  and 0.4865725732661085).
- The companies by the bar's segments, one to five: 297, 291, 291, 290 and 284, each between 250
  and 330.
- The Safety group: an industry for 1,437 companies, a sector for 16, all companies for none.
- Seven companies show the whole number 0, their ranks below 0.5, and the top whole number is
  100.
- The 19 linked tickers read their main ticker's rank on the Screen's read
  (`row_quality_by_ticker`): 18 a rank, and one, LLYVA, whose main ticker is LLYVK, its main
  ticker's reason.
- The ten companies of 4.2: eight equal its table, and two figures differ, each within the plan's 3
  points. Fastenal's Quality is 91 against the table's 92: 91.47 in ranking 2, which the scoped
  refresh of part 4 made, and 91.53 in the probe. Coca-Cola's Stability is 88 against 87: 87.68 in
  ranking 2 and 87.47 in the probe. The cause is in the copy. The probe read every company against a
  flat hurdle of 9% (4.2), and the build reads each against the hurdle in its own currency (8.2).
  127 ranked companies have a differential other than zero, and 15 of them count a different number
  of years above the hurdle. Neither Fastenal's nor Coca-Cola's own figures move: both report in US
  dollars. Coca-Cola's rank on years above the hurdle is 100 under both hurdles. Its Stability moves
  because other companies' Stability averages cross its unchanged average: its average is at or
  above those of 1,271 of the 1,453 under the flat hurdle, and of 1,274 under the build's.
  Fastenal's five parts and their mean, 80.055, are the same under both. Under the flat hurdle that
  mean tied exactly with one other company's, also in US dollars. Under the build's hurdles that
  company's Stability is higher, its mean passes Fastenal's, and the tie ends: Fastenal's mean is at
  or above those of 1,330 of the 1,453 under the flat hurdle, and of 1,329 under the build's. Ranked
  with every differential set to zero, the copy's records, ranking 2's, give the probe's table on
  all ten companies, 91.53 and 87.47 included. The probe ranked the same 1,453 companies, each on
  the same measures as its record holds.

**4. A scoped refresh and a price refresh.** They ran with the live configuration's key, through
a link removed after; the run's log holds the code's placeholder `apikey=<key>` and no key.

- The scoped refresh of FAST, refresh 365: done in 42 s. It rewrote FAST's record (refresh 365)
  and made ranking 2. All 1,571 rows carry ranking 2: 1,453 ranked and 118 unranked, as before.
- The price refresh, refresh 366: done in 35 s, 1,590 quotes. It made no ranking, so the copy
  still holds 2, the newest by refresh 365, and FAST's record is unchanged: refresh 365, the same
  `recorded_at`.

**5. The worked numbers** of Fastenal, from ranking 2: `docs/method.md` 17.7 and the Methodology
page's example, Quality 91.47, shown as 91, and 3rd of 15 in Industrial - Distribution. The store
holds the parts and the Quality, not each measure's rank. A read-only script ranked the copy's
records with the engine's own functions: it gave the stored rank of every one of the 1,453
companies, field for field, and the limits, before it gave each measure's rank.

**6. The look,** in the cached Chromium 1255, on the copy, served with `--no-schedule` on port 8499
and stopped after. Both themes at 1366 and 1920 px wide, 900 px high. The controller had compared
the Screen's column and its tooltip with frame H during Task 6, after `8be37a7`, and the company
page's block with frame G during Task 7, at `4c58965`, on a scratch store with an invented ranking.
Four of the acceptance's pictures show the same drawing on the real data: the Screen in the light
theme at 1920, the tooltip near the window's bottom in the dark theme, Fastenal's page in the dark
theme at 1366 and Airbnb's block in the light theme. Two differences from the frames are known: a
part's row is 31 px high against the frame's 35 ("The build", 24), and the tooltip's number is
weight 500 against about 600 (B-471).

- No page error, and no answer of 400 or more from the server, in the four views.
- The Screen's columns: ticker, name, phase, quality, band, mechanical, reviewed, price,
  dayChange and designation.
- The sort: ascending starts at 0 (ACHR, ASTS, RIVN), descending at 100 (LOGI, QLYS, ADBE). The
  rows with no rank are last both ways, each a dash titled with its reason.
- The tooltip at the lowest bar, 26 px above the window's bottom, stands above the bar, inside the
  window.
- The company page: FAST, 91 and "3rd of 15 in Industrial - Distribution"; ABNB, 85 and "short
  record: 7 years"; ACI, "No rank: fewer than five years of cash flow and net income." The left
  column reads Company, Fairband value, Quality and Key statistics, with the real Overview drawn,
  and the two columns end on one pixel in every view.

**Live, 2026-12-27,** on the founder's word and in the order of section 15, items 1 and 6. The
CI of the branch's push passed on Ubuntu and on Windows. Main took the branch by a fast-forward,
and the full check passed there: 8,256 passed and 8 skipped. `fairband.service` restarted and
applied migration 018. Before the revalue the Screen's column showed a dash on each of its 1,590
rows and Fastenal's block "No rank yet.", with no page error. The revalue of every company,
refresh 363, ended `done` in 602 s with 1,590 snapshots and made ranking 1: 1,453 companies
ranked and 118 with a reason, 117 of them "fewer than five years of return on capital" and 1
"fewer than five years of cash flow and net income", none with neither, at the copy's limits and
hurdle. After it the Screen shows a bar on 1,471 of its 1,590 rows, and Fastenal reads as the
worked example does: Quality 91, 3rd of 15 in Industrial - Distribution, Returns 97, Stability 98,
Cash conversion 52, Dilution 53 and Safety 100, with no page error in either theme.
