# Listed-only companies: design

Status: written 2026-12-30 and approved by the founder that day ("yes proceed"), after a builder
check whose corrections are in (section 8). Built on 2026-12-30, and merged and live since
2026-12-31 (section 9, part 7). The founder decided the scope ("just
have the listing and the company overview data"), that REITs enter the same way, that these rows
carry no Request research, that the pages show the vendor's figures as they come, and that no
filter or button hides the rows (2026-12-30: "We already can filter by industry"). He also said
that a later step will give these companies phases and valuations, "so the design should take
that into account" (section 5.9). Every other choice is Claude's, marked *my call*, and can be
overturned as any other.

No valuation of a present row moves. The method stays `fairband-mechanical/1.11` and the Quality
version `fairband-quality/2`. The policy becomes v21. The store gains migration 019.

## 1. What this is

Fairband leaves banks, insurers, other financial companies and REITs out of its universe, because
the method cannot value them (`docs/method.md` 1, rule 4). The founder, 2026-12-30: "one
limitation currently with fairband is we are not pulling financial / insurance companies".

One company as the example. Today the full refresh records JPM as excluded, with the reason
`industry: Banks - Diversified`, and fetches nothing for it. The Screen has no JPM row, its
company page answers 404, a watchlist does not take it, and the portfolio refuses a buy: "JPM is
not on Fairband's Screen".

After this work JPM has a row: its name, sector, industry, size, price and day's change. In the
place of the value band one sentence stands. It has no phase, no value and no Quality rank. Its
company page opens. A watchlist and the portfolio take it.

The size, on the latest universe of the live store (refresh 359, read 2026-12-30): 1,590 tickers
admitted and 376 listings excluded by industry. 287 of the 376 are in the sector Financial
Services, in 14 industries, and 89 are REITs, in 9 industries. No Shell Company is above the
floor. The largest are BRK.B, JPM, BAC, HSBC, MS, RY, WFC, GS, MUFG, AXP and WELL.

## 2. Goals, non-goals, anti-goals

Goals:

1. A company of a listed-only industry (section 3) has a row on the Screen, a company page, and
   a place in the watchlists and the portfolio.
2. It carries no phase, no value of any kind and no Quality rank, and one sentence says why.
3. No present company's phase, value, levels, flags or Quality rank moves by this work.
4. A later method for these companies adds to this step and reworks none of it, and it moves no
   present company either (section 5.9).

Non-goals:

- A method for financial companies or REITs (B-66 stays where it is).
- The sorting of these companies into kinds: bank, insurer, fee business, REIT. FMP's industry
  names do not sort them: Corebridge and Equitable, two insurers, and Ares Capital are filed as
  `Asset Management`, and PayPal as `Financial - Credit Services`. The method's own work must
  sort them, so this step names no kind.
- A valuation by an agent: no review, no secondary valuation and no report for these companies
  in this step.
- A filter, a button or a setting that hides or switches off these rows.
- A change to the vendor's figures on the Financials tab or in the Key statistics. They show as
  they come (section 5.8).

Anti-goals:

- A present company's phase, value or Quality rank that moves because 376 companies entered a
  ranking (section 5.3).
- A value for a bank from the ordinary routes. The store holds the proof that they misread one:
  the ordinary route valued COF at $744 against a price of $210.77, and GS at $1,843 against
  $898.72 (method 0.6, refresh 12).
- A row that reads as a fault. "Not valued by design" must not look like "data fetch failed".

## 3. Terms

- **Valued by.** The name of the method that values a company, on its row of the universe.
  Today one method exists, `mechanical`, the method of `docs/method.md`.
- **Listed only.** A company the universe admits and no method values yet: its row names no
  method. *My word.*
- **Listed-only industry.** An FMP industry on the policy's new list `listed_only_industries`.
- **Mechanical company.** A company the mechanical method values: the 1,590 tickers of today.

## 4. Approaches

Three ways were considered.

**A. Admitted, with the method named on the row.** A listed-only company is an admitted row of
the universe (`eligible`) whose new field, `valued_by`, names no method. Every reader of the
admitted universe gets it with no change: the Screen, the company page, the watchlists, the
portfolio, the price refresh, the live prices, the agents' reads. The readers that rank the
population take the mechanical companies alone. The cost: a ranking that forgets the field moves
values with no visible sign. Section 7 proves that none does.

**B. Excluded, and shown beside the universe.** The row stays excluded, and each page reader
adds the listed-only rows to the admitted ones. The rankings need no change. The cost: about
twice as many places change, and each forgotten one leaves the company off one page. It also
keeps two meanings of "the universe" in the code.

**C. Refused by the engine.** The company passes through assembly, the step that reads a
company's stored data into the engine's inputs, and the engine refuses it before the classifier.
One place decides for every path to a value. Assembly also gives the row its plain figures: the
reporting currency, the 52-week high and low and the price changes. The cost:
assembly can raise on a bank's statements, and the row would then read "valuation failed".

The founder left the how to Claude. A and C are chosen together: A for the universe and the
rankings, C for the refusal. The first draft took A alone and wrote a bare refusal in the
refresh. The builder check of 2026-12-30 showed what that loses. The Screen reads the 52-week
figures and the price changes from the snapshot the engine writes, and the Estimates tab
reads the reporting currency there, so MUFG's yen estimates would read as dollars. A fallback
meets C's cost (section 5.5).

## 5. The design

### 5.1 The policy

Policy v21 splits rule 4's list in two. Neither is a setting.

- `listed_only_industries`: every entry of v20's `excluded_industries` except `Shell Companies`.
  That is the ten bank and insurance names, the ten REIT names and the six financial names
  (`Asset Management`, `Financial - Capital Markets`, `Financial - Credit Services`,
  `Financial - Mortgages`, `Financial - Conglomerates`,
  `Investment - Banking & Investment Services`).
- `excluded_industries`: `Shell Companies` alone. A SPAC stays out of the universe, as design.md
  2 has it. *My call*: a SPAC is not an operating company, and none is above the floor today.

Both lists match as today: case and dash style ignored, and an industry that starts with an
entry and a space matches too. Every other v20 value is unchanged.

### 5.2 The universe

Rule 4 becomes two rules.

- A listing whose industry is on `excluded_industries` is excluded, with the reason
  `industry: <industry>`, as today.
- A listing whose industry is on `listed_only_industries` is admitted with no method named:
  listed only. Every other admitted listing is valued by `mechanical`.

The manual lists keep their meaning. A symbol on `manual_admissions` (V, MA, GPN, and the user's
own) is valued by `mechanical` whatever its industry. A symbol on `manual_exclusions` is excluded
whatever else holds. Rules 1 to 3, 5 and 6 are unchanged.

A listed-only company's tickers are ruled as any company's: the `classes` stage places each
ticker in its company, one ticker is the main ticker, and a candidate links by the three tests of
the link rule or is recorded `share class` with no row. So BRK.B gets a row and BRK.A, whose
price fails the close-price test, gets none. That is today's rule for every company, and it is a
known limit here (section 6, backlog).

The field is the company's, read from its main ticker's row of the latest universe. Migration
019 adds `companies.valued_by`, a method's name or empty, `mechanical` for every admitted row
written before it. It is a name and not a yes or no, so a later method adds its own name beside
`mechanical` (section 5.9). A ticker with no row of the universe is mechanical, as today.

`UniverseResult` gives the mechanical main tickers apart from all main tickers, so the
listed-only companies are the difference. Its count of the listings excluded by industry no
longer holds them.

Two things act at different times after the merge:

- The listed-only rows come with the first full refresh, since a full refresh alone builds a
  universe.
- Policy v21 acts at the restart. Until a revalue or a full refresh runs under it, the price
  refresh fails every row "policy changed: run a revalue" and the review writes answer 409, as
  after every change of the policy. So a revalue follows the restart (section 7).

### 5.3 The four readers of the population

Four places read the whole population and let one company's figures act on another's. Each is
the mechanical method's own, and it reads the mechanical companies alone: the rows whose
`valued_by` is `mechanical`, and not "every row that is not listed only". This is the part that
keeps goal 3, today and when a second method comes.

1. **The deciles** (`method.md` 3.3; `refresh/deciles.py`): ranked over the mechanical main
   tickers.
2. **The peers** (5a.4; `refresh/peers.py`): a company that is not mechanical is no peer. It
   is dropped from FMP's peer list as a company the universe does not list is dropped today, and
   the industry fallback does not read it. Without this the fallback of a company in
   `Financial - Credit Services`, where V, MA and GPN are valued today, would read AXP, COF,
   PYPL and SOFI.
3. **The Quality rank** (section 17; `refresh/quality.py`): ranked over the mechanical main
   tickers. A listed-only company has no record and no row. A row it holds from a time it was
   valued is deleted by the ranking, as the row of a company that left the universe is today.
4. **The moat table's draft** (4.9a; `scripts/build_moat_table.py`): the script reads the
   mechanical main tickers. So the next packaged moat file drafts no class for a bank, and a
   bank counts in no industry group of the draft.

### 5.4 The fetch

A listed-only ticker is fetched in full, all twenty-nine calls, as every admitted ticker is.
*My call*: the Financials tab, the Estimates tab, the price chart and the portfolio's splits read
them, and one rule for every ticker is simpler than a second list of calls. A failed fetch is
recorded as today, "data fetch failed: ...", with its item `failed`.

The cost: 376 × 29 = 10,904 calls on 1,590 × 29 = 46,110, so 24% more for a full refresh. The
first full refresh also asks one profile for each new ticker in the `classes` stage, which the
fetch then reuses.

The `rates` stage, the price refresh, the live prices and the watch for new results take a
listed-only company as any admitted company.

### 5.5 The value stage

A listed-only company passes the value stage as any company does: assembly builds its inputs and
the engine refuses it first of all (section 5.6). So its snapshot carries what a row refused
before the classifier carries, where its data gives them: the price, the reporting currency and
the price facts (the 52-week high and low, the 1-, 3- and 5-year changes, the drawdown). Its
linked tickers get their copies and its item reads `valued`.

It carries no P/E and no forward P/E. Only a route computes them, on the EPS record it builds,
and no route runs here (section 6, backlog).

Three things differ from a mechanical company:

- No Quality record is written (section 5.3).
- No review follows the snapshot. A company that held a review or an override when it turned
  listed only keeps them on file, and its row shows no reviewed value (section 5.7).
- Where assembly raises on its data, the stage writes the bare refusal (`refusal_result`) with
  the same reason and the stored price, and logs the fault as a warning. The row reads "no
  method for this industry" and never "valuation failed". The trial of section 7 names each such
  company. *My call.*

A scoped refresh and a revalue treat the company the same way.

The calibration counts these companies apart, under a key of their own: not in its total, not
among the valued, the refusals or the phases. The run's summary on the page and in the CLI gives
the count in one line.

### 5.6 One refusal, in the engine

The reason is `no method for this industry`, a new row of `method.md` 9. *My call* on the words.
The row's industry stands beside it on every page, so the reason does not repeat it.

`value_company` refuses with it first of all, before it asks for the deciles and before the
classifier, when the company's inputs name no method. Assembly reads the name from the company's
row of the universe: a row that is admitted and names no method. A ticker with no row, and one
whose row is excluded, is mechanical, as today. No override changes the refusal, a `phase`
override included.

So every path that reaches the engine answers it: the refresh's value stage, a scoped refresh, a
revalue, a review, a reading, the sensitivity grid and the Valuation tab's read and trial.

Three of the web's routes ask rule checks of their own before the engine, and one of those
answers "set its phase first" for a row with no phase. So the sensitivity grid's write and the
Valuation tab's read and trial (`GET /page/valuation`, `POST /valuation/trial`) take the check of
section 5.7 first, with its sentence. The engine's refusal stands under them.

It is a check of the method named and not of the industry: when a method takes a company, both
checks let it through with no change.

Two agents' reads do not run the engine, and they stay open: `dcf`, FMP's own two DCF figures,
and `derive`, arithmetic on stored figures.

### 5.7 Research is closed

For a listed-only company every write of the research records is refused, from the page and over
MCP alike, with HTTP 409 and one sentence,
`<SYMBOL> is listed only: Fairband has no method for its industry`. The check stands after the
company is known and before any write or vendor call:

- a work item for the company (Request research, `inbox_post`);
- an override's write and its drop, a moat class's write and the owner's return of it, Review
  again, and the Valuation tab's Save;
- a secondary valuation. Today the missing moat row refuses it first, with "set the moat class
  first: moat_set"; the new check comes before that one, so the sentence is the right one;
- a report, and its slides;
- a finding, a guidance record, a kill criterion's write and its change of state, and a news
  item. Their one place on the page is the Research tab, which does not show (section 5.8), so
  one written would never be read.

*My call*: this is the founder's "no Request research" held on the server too, so an agent asked
by hand cannot value a bank by a form made for other companies. 409 is the status the server
gives a write that the record's state refuses. Three writes stay open: the owner's notes, the
watchlists and the portfolio's transactions.

The reads stay open: an agent reads a listed-only company's listing, statements, estimates,
filings, transcripts, prices and news as any company's.

A company that changes side at a full refresh keeps what it holds. A mechanical company that FMP
moves to a listed-only industry keeps its reports, reviews and overrides on file, unread while it
is listed only, and they show again if it returns.

### 5.8 The page

Nothing is added to a page. For a listed-only company three things are left out: Request
research, the moat class, and two tabs.

**The Screen's row.** Every column whose figure is no part of a valuation shows as on any row:
the ticker, the name, the sector and industry, the cap, the price and the day's change, the
distances from the 52-week high and low, the price changes and the watchlists. The value, the
price to value, the designation, the phase, the Quality bar, the Reviewed column, the stance and
the two P/E columns are empty (section 5.5).

**The filters** need no change, by the founder's decision. A row that lacks a field matches no
filter of that field, so a tick on any phase, designation or Quality band hides these rows. The
industry menu gains the 23 industries.

**The drawer** is today's drawer of a refused row, less Request research:

```
JPMorgan Chase & Co.   JPM                      Notes   Close
Financial Services · Banks - Diversified
JPMorgan Chase & Co. operates as a financial services company ...

no method for this industry

[ the price chart, 1Y ]

P/E  —        Forward P/E  —        (the Trading rows)

[ Company page ]
```

The sentence is the refusal as stored, drawn where every refused row's is drawn today. A foreign
filer or an ADR keeps its line that says what its figures are in.

**The company page's head** keeps the logo, the name, the ticker, the caption line, the price
and the day's change, Notes and the watchlists control. It draws no phase badge, since there is
no phase, and no moat stamp, no chip of a class, no control of the class and no Request
research.

**The tabs.** Four show: Overview, Financials, Estimates and Investor relations, each as for any
company. The Research and Valuation tabs do not show, and a link to either opens the Overview.
*My call.*

**The counts by phase.** The Methodology page and the Statistics view count the companies by
phase (`group_rows`, `statistics_rows`, `/api/groups`). A listed-only company is in none of those
counts. It is not "unclassified": that word's sentence on the Methodology page says "Their
figures cannot support one", which is false here. The groups by sector, by industry and by cap
band count it as a row with no value. The Methodology page's count of the companies of the
latest run is the mechanical companies', and its changed sentence (section 5.10) says that the
counts leave these companies out. The page gives no count of them: that would add a figure and
its plumbing to a page that needs neither. *My call.*

**The vendor's figures** show as they come, with no cite and no mark, as the brand book has it
for vendor reference data. Two things will read oddly, and this step accepts both: FMP's
statement form does not fit a bank or an insurer (on 2026-11-25 Corebridge's revenue read $2.889
billion, its interest income alone), and operating margin, net debt and the enterprise multiples
mean little for these companies.

**The watchlists and the portfolio** take a listed-only ticker with no change to their code:
both read the Screen's rows. A holding in one reads as a holding in any refused row does today.

### 5.9 Room for a later method

The founder, 2026-12-30: a later step will give these companies phases and valuations. This step
is built so that step adds and reworks nothing. What this step gives it:

- **The companies are in place.** Their rows, pages, watchlist entries, holdings and notes exist
  under the same company and ticker. A method that arrives fills the empty columns of the same
  row: the phase, the value, the levels, the designation.
- **The data is on file.** The full fetch of section 5.4 stores every statement answer whole
  from the first refresh on. So the later work can measure its method on the live store, and the
  `backfill` stage can write new statement lines (book equity, net interest income, dividends to
  common) from the stored answers with no new call.
- **One switch a company.** `valued_by` names the method. A later method adds its name, the
  universe writes it on the companies it takes, and the value stage sends each company to the
  method its row names. A company it does not take stays listed only.
- **The gates open by themselves.** The refusal of 5.6, the refused writes of 5.7 and the two
  hidden tabs of 5.8 hang on "no method named". They need no change when a method takes a
  company.
- **The rankings stay apart.** The deciles, the peers, the Quality rank and the moat table's
  draft read the mechanical
  companies by name (section 5.3). A later method ranks its own companies among themselves if it
  ranks at all. So its arrival moves no mechanical company, by the same proof as section 7.

What this step leaves to that work, on purpose: the kinds and how a company is sorted into one
(section 2), the routes and their phases, the method's own version, and whether the policy's
list splits by kind.

### 5.10 The documents

In the same commit as the engine's change, by CLAUDE.md's rule:

- `docs/method.md`: section 1 (rule 4, the two lists, the method named), 3.3, 5a.4, section 9 (the
new
  reason), section 10, section 11 (a row: method unchanged at 1.11, policy v21, no value moves),
  section 17 (the ranking's population).
- The Methodology page: its sentence "Banks, insurers, property trusts and similar financial
  companies are left out" becomes that they are listed without a value. Its examples' figures
  are not read again, since the method version does not change.
- The README, where it describes what the Screen holds, in the README's own plain wording. The
  screenshots stay.
- `docs/backlog.md`: B-66's note, and the items of section 6.

## 6. Left to the builder

- Whether the refused writes of section 5.7 share one check, and where it stands.
- The names in the code (`valued_by`, its value `mechanical`, the parameter of
  `latest_companies`, the field of the engine's inputs), so long as the field is a method's name
  and not a yes or no.
- Whether assembly skips the parts a listed-only company never uses, the peers among them.
- The calibration's new keys and the words of the run's summary.
- How the two hidden tabs and the head's parts are left out, and the tests in node for it.

To the backlog, not built here:

- The Screen's and the drawer's P/E and forward P/E for a listed-only row. They need the EPS
  record a route builds, with its share basis and its currency, so a plain division would
  misread an ADR.
- BRK.A: a class that does not link has no row, so a holder of it cannot enter it.
- The Key statistics that mean little for a bank or an insurer, and FMP's statement form for
  them.
- A setting that switches the listing off, for a user on a slower FMP plan.
- An agent's valuation of a financial company, as a cheaper first form of B-66.

## 7. How we know it works

Tests first, each failing before its code:

1. The universe names no method for a listed-only industry, excludes a Shell Company, names
   `mechanical` for a symbol of `manual_admissions` and excludes one of `manual_exclusions`.
2. The deciles of a universe with listed-only companies equal the deciles of the same universe
   without them.
3. A listed-only company is no peer, on FMP's list and in the industry fallback.
4. The Quality ranking leaves it out and deletes a row it held. The moat table's script does not
   read it.
5. The engine refuses a company whose inputs name no method, before the deciles and the
   classifier and under any override, and the refusal carries the currency and the price facts.
6. The value stage writes no Quality record and no review, copies to a linked ticker, and writes
   the bare refusal with a warning where assembly raises.
7. The sensitivity grid's write and the Valuation tab's read and trial answer the sentence of
   section 5.7. `derive` answers as for any company.
8. Each write of section 5.7 is refused with 409 and its sentence, and writes nothing. A note, a
   watchlist entry and a portfolio buy are taken. A company whose row is excluded is not
   refused.
9. The counts by phase leave the company out.
10. The Screen's row, the drawer, the head and the tabs of a listed-only company, in node and in
    a headless browser, and a foreign filer's estimates in its own currency.

Then the trial on one copy of the live store, on a server started with `--no-schedule`: old code
and new code on the same copy, never against stored snapshots.

1. Main's code runs a full refresh on the copy. This gives the universe, the deciles, the
   snapshots and the Quality ranking before.
2. The branch's code runs a full refresh on the same copy inside the 24 hours of the reuse
   window. The screener's answers and every present company's calls are reused, so the 376 alone
   are fetched: about 11,000 calls.
3. The readout compares the two. The deciles are equal. For every main ticker of the first
   universe the phase, the route, the value, the levels, the flags, the refusal and the Quality
   rank with its five parts are equal. Any difference stops the merge.
4. The readout counts the listed-only rows by industry, the failed fetches among them and the
   time each stage took, and names each company whose assembly raised.
5. A look at five pages in a headless browser: JPM, BRK.B, WELL (a REIT), an insurer, and MUFG
   (a foreign filer).

Then the branch is pushed for the Windows CI before the merge. The merge, the restart of the
live server and the push to main each wait for the founder's word. Going live has two steps
after the restart:

1. A revalue at once, since policy v21 acts at the restart (section 5.2). It makes no FMP call.
2. A full refresh, which makes the listed-only rows: started by hand on the founder's word, or
   at its scheduled time. By hand it costs about 11,000 calls inside the reuse window of the
   last full refresh and about 57,000 outside it.

## 8. Decision log

| Date | Who | Decision |
|---|---|---|
| 2026-12-30 | founder | Financial and insurance companies enter the population with the listing and the company overview data, with no phase, no mechanical valuation and no Quality assessment. |
| 2026-12-30 | founder | Agreed to Claude's recommendation: REITs enter the same way; no Request research on these rows; the vendor's figures show as they come. |
| 2026-12-30 | founder | No button or filter that hides them: "We already can filter by industry so the user can filter them out anytime." |
| 2026-12-30 | founder | A later step will add phases and valuations for these companies, and the design takes that into account (5.9). |
| 2026-12-30 | Claude | Approaches A and C together, the method's name on the row in place of a yes or no, the two policy lists, the full fetch, the refusal's words, research closed (5.7), the two hidden tabs, the counts by phase, no method version change. Each marked *my call* above. |
| 2026-12-30 | Claude | The plan's corrections, from two readings of the code: a refusal carries no P/E, so the two P/E columns are empty on these rows (backlog); the sensitivity grid's write and the Valuation tab's read and trial take the check of 5.7, since their own rule checks answer before the engine; the refusal's status is 409; no review follows a listed-only snapshot; the Methodology page gives no count of these companies. |
| 2026-12-30 | Claude | The builder check's corrections: the engine refuses, so the row keeps its price facts and its currency; the moat table's draft is a fourth reader of the population; `dcf` and `derive` stay open; every research record's write is refused; a revalue follows the restart. |
| 2026-12-30 | Claude | The build's rulings: a price refresh and a failed fetch rest no held review on a listed-only snapshot; a listed-only row and detail show no figure of a review and no moat class, and the records stay on file; the moat file's count of the universe reads the mechanical companies alone; the Methodology page's list of refusals gains one line. |
| 2026-12-30 | Claude | The trial's corrections (section 9): migration 019 forgets each main ticker that migration 014 chose and no full refresh under the share classes ruled; the calibration tells a listed-only company by its universe row, so one whose fetch failed is in no other count; "Listed only" is a section of its own in the run's details menu. |

## 9. Acceptance readout

Run on 30 Dec 2026, on copies of the live store, by scripts kept outside the repository. The live
store was read only: one copy by SQLite's backup, 17,244,577,792 bytes in 217 seconds,
`quick_check` ok. Each refresh ran from a `git archive` of its commit, on a copy, and reached the
FMP key by a link its script removed at the end. The logs mask the key.

**The three runs.**

| Run | Code | Start to end, UTC | Time | FMP calls | Rate-limit answers |
|---|---|---|---|---|---|
| 1, the old code | `main` at `4f04d7b`, policy v20 | 08:55:56 to 09:24:33 | 28 min 37 s | 46,156 | 0 |
| 2, the new code | `1a7e047`, policy v21 | 09:49:38 to 10:08:53 | 19 min 15 s | 11,122 | 0 |
| 3, the final code | `0b8cc8b`, policy v21 | 11:03:04 to 11:18:58 | 15 min 54 s | 11,038 | 0 |

Run 2 ran on run 1's store. Run 3 ran on a second copy of run 1's store, so it went through
migration 019 and the first full refresh after it, as the live store will. The three runs made
68,316 calls. No assembly of a listed-only company raised in run 2 or run 3. After `0b8cc8b` the
branch changes documents and, in `58da5b9`, what the page reads for a listed-only company (6,
below). That commit adds one constant to the refresh's module and changes no refresh.

In run 3 the vendor calls (the universe, the share classes, the fetch and the rates) ended 4 min
12 s after the refresh's start. The value stage wrote its snapshots from 7 min 5 s to 15 min 27 s.

**What run 2 found, and the corrections.** Run 2 compared equal to run 1 (below), and its pages
showed two faults.

1. Four listed-only companies stood under a note's ticker, and their common share was left out as
   `share class`: Apollo (APOS for APO), Brookfield (BNH for BN), KKR (KKRS for KKR) and
   Affiliated Managers Group (MGRE, with three more notes linked to it, for AMG). The cause is in
   the store's history. Migration 014 gave every company on file a main ticker. For a company no
   universe admitted then, its rule was a guess: the ticker with the newest snapshot. The universe
   keeps a main ticker on file, so the guess won over the common share. Migration 019 now forgets
   each main ticker whose newest full refresh started before migration 014 was applied. On the
   second copy it forgot 166 of 1,771; the oldest full refresh a main ticker still names is 234,
   the first under the share classes. The next full refresh then rules each such company's main
   ticker by the default answer and the volume.
2. One listed-only company's fetch failed (BNH, a note with no statements), and the calibration
   counted it as a company of the run: the Screen read 1,570 companies beside the Methodology
   page's 1,569. The calibration now tells a listed-only company by its universe row (5.5).

Run 3 is the proof of both. Its listed-only set differs from run 2's in these rows alone: AMG,
APO, BN and KKR are main tickers; APOS, BNH, KKRS, MGRE, MGR, MGRB and MGRD are left out as
`share class`.

**1. No present company moves: passes.** Run 3 against run 1, zero differences:

- The deciles are equal: 1,503 companies ranked on growth and 1,303 on margin in both.
- The 1,588 tickers run 1 admitted are run 3's mechanical tickers, and their snapshots are equal
  on 18 fields: the phase, the route, the value, the four levels, the flags, the refusal, the
  price and its date, the data date, the designation, the price to value, both stances, the
  method version and whether the row is a copy.
- The 1,569 Quality rows are equal: the rank with its parts, the reason and the record. Both
  rankings hold 1,451 ranked and 118 unranked companies, with equal limits.
- The calibration is equal: 1,569 companies, 1,326 valued, 633 flagged, 20 unclassified, 243
  refused.

**2. The listed-only companies.** Run 3 lists 372 companies, each under one ticker, none linked.
All 372 read "no method for this industry". None has a value, a phase or a Quality row, and no
fetch failed among them. Financial Services holds 283 and Real Estate 89.

| Industry | Companies | Industry | Companies |
|---|---|---|---|
| Banks - Regional | 97 | REIT - Residential | 11 |
| Asset Management | 41 | Insurance - Brokers | 10 |
| Financial - Capital Markets | 27 | Insurance - Diversified | 10 |
| Insurance - Property & Casualty | 26 | Insurance - Specialty | 8 |
| Banks - Diversified | 19 | REIT - Office | 8 |
| Financial - Credit Services | 19 | REIT - Hotel & Motel | 7 |
| REIT - Retail | 18 | REIT - Diversified | 6 |
| Insurance - Life | 13 | Insurance - Reinsurance | 5 |
| REIT - Industrial | 12 | Investment - Banking & Investment Services | 5 |
| REIT - Specialty | 12 | REIT - Mortgage | 4 |
| REIT - Healthcare Facilities | 11 | Financial - Mortgages | 2 |
| | | Financial - Conglomerates | 1 |

The universe went from 1,569 admitted companies to 1,941, and from 1,588 admitted tickers to
1,960. Of the 376 tickers run 1 left out for their industry, run 3 admits 372 and leaves out 3 as
`share class` and 1 for its name. It records 55 more tickers of these companies, preferred shares
and notes of the wider answer, as `share class`. No shell company stood in either universe.

The companies the plan named read as designed. JPM, BRK.B, WELL, MUFG, PGR, AXP and PYPL read the
refusal. V and MA keep their values, by the admissions list. GPN and SPGI stay mechanical.

**3. The counts agree.** The Screen's line reads "1,326 of 1,569 valued · 5 failed" and its
details read "Listed only 372" in a section of its own, Unclassified 20. The Methodology page
reads 1,569 companies and Unclassified 20. The command line prints `listed only: 372` after the
phases.

**4. The pages: pass.** In the cached Chromium at 1440 × 900, light theme, with the scrollbars
shown and reduced motion, on the worktree's server at `2747e07` with `--no-schedule` and no keys
file, on run 3's store:

- The company pages of JPM, BRK.B, WELL, PGR and MUFG draw four tabs, no moat class and no
  Request research. JPM's Financials, Estimates and Investor relations draw; the earnings calls
  answer 503, since the server holds no key. MUFG's consensus reads in yen.
- A link to `#company/JPM/valuation` or `#company/JPM/research` lands on the Overview, and the
  address becomes `#company/JPM`.
- A listed-only row reads dashes for the phase, the Quality rank, the band and both values, with
  its price and the day's move. Its drawer reads the refusal and one button, Company page.
- KKR, APO, BN and AMG stand under their common share. KKRS has no row.
- AAPL is unchanged: six tabs, its class, its reviewed value and Request research. GPN, a
  mechanical company the engine refuses, is unchanged too.
- The browser's console holds no error but that 503.

**5. The checks.** The full check of `CLAUDE.md` passes on `2747e07`, the code of run 3 and the
pages above: 8,367 tests pass and 8 are skipped. It passes on `58da5b9`, the branch's last change
of code: 8,373 pass and 8 are skipped.

**6. The whole-branch review's correction: passes.** The review found that a listed-only company
showed an older snapshot a method had made, from a full refresh's universe stage to its value
stage, and for as long as a stopped refresh left it. On the store as the live one stands, 94 of
the 372 companies hold such a snapshot from early November: 78 with a value (COF at $744.22
among them), 15 a refusal with a phase and 1 a refusal with none. Since `58da5b9` such a company
shows no Quality rank and no snapshot but the listed-only refusal or a failure the refresh wrote;
any other reads as none (5.8; `web/listed_only.py`, `as_shown`). The check on real data: a copy
of run 3's store with the 372 companies' snapshots of that run removed, so COF's newest snapshot
is the old value. On the worktree's server at `6ffb10d`, all 372 rows read "not yet valued", none
carries a value, a phase or a Quality field, COF's detail answers "no snapshot for COF", and
AAPL's value is unchanged.

**7. Live, 2026-12-31.** The CI passed on `97a2e05` on Ubuntu and on Windows. Before the live
steps, a rehearsal on a copy of the live store ran the old code's revalue and then the new
code's, which applies migration 019 first: 1,590 snapshots were equal on 18 fields and 1,571
Quality rows were equal. Then, on the founder's word:

- `main` moved to `97a2e05` and the server restarted. Migration 019 ran at the start, and 1,605
  main tickers stayed on file.
- A revalue of every company (run 376, 10 minutes) left the Screen's 1,580 rows with every value,
  level, phase, moat class and Quality rank they had.
- A full refresh (run 377, 11 min 13 s) made 11,002 vendor calls with no rate-limit answer,
  since the answers of the night's scheduled refresh were still fresh. The universe holds 1,580
  mechanical rows and 371 listed-only companies: 282 in Financial Services and 89 in Real
  Estate. All 371 read "no method for this industry", and none carries a value or a phase. Five
  mechanical companies failed their fetch, the same five as in the run before.
- The 1,580 rows of before are equal after it on 25 fields, the value, the levels, the phase,
  the Quality rank, the price and the two P/E among them.
- On the live pages the status line reads "1,322 of 1,561 valued · 5 failed", Details reads
  "Listed only 371", the Methodology page counts 1,561 companies, and KKR, Apollo, Brookfield
  and Affiliated Managers Group show under their common share. The browser's console holds no
  error.

**Open after the readout.** The Overview of a listed-only company draws the "Mechanical" chip
above "no method for this industry", and its Quality block reads "No rank yet.", as for any
refused company. The founder looked at the live pages on 2026-12-31 and keeps both as built
(B-492, closed). The drawer's P/E reads a dash while the Key statistics show the vendor's
(B-485). The status line's count of failed companies leaves out a listed-only company's failed
fetch; the run bar's count of failed items holds it.
