# Share classes: one company, several tickers: design

Status: written 2026-12-02 on the founder's decisions of that day, quoted in the decision log
(section 8). The founder decided that a company has Fairband's own id above its tickers, with
the CIK and the ticker beside it; that the valuation, the review, the overrides, the report and
the moat class belong to that id; that Fairband values a company once and copies the valuation
record to each of its tickers; that tickers link by a simple rule on FMP's data and not by a
table kept by hand; and that the user removes a ticker through the settings. Every other choice
below is Claude's, marked *my call* where it is more than a reading of those decisions, and can
be overturned as any other. The founder approved the design on 2026-12-02 ("approved"). A
builder's read of the first draft (an Opus 5.5 subagent, 2026-12-02) found the gaps that
sections 5.1, 5.2, 5.4, 5.6, 5.7, 5.8, 5.11 and 5.13 now close. The build plan is
`docs/superpowers/plans/2026-12-02-share-classes.md`; its head lists ten rulings and departures
made while planning, among them that no table is rebuilt and that the ticker table gains a
`linked` column. Section 8's paragraph "The build" states them and what the build decided
otherwise, and sections 5.1, 5.7, 5.8, 5.10, 5.11 and 5.13 say what was built. The acceptance passed
and the work is live since 2026-12-03 (section 8, "The acceptance" and "Going live").

The universe rule changes and a company is no longer counted twice among the deciles and the
peers, so a value can move: the method becomes 1.11 and the policy v20, `docs/method.md` and the
Methodology page change in the same commit, and the store gains migration 014.

## 1. What this is

Fairband takes its list of companies from one FMP `company-screener` call. FMP gives one listing
a company by default: its parameter `includeAllShareClasses` is false unless asked, and Fairband
does not send it. Which listing FMP gives is FMP's choice, and it can change.

- **Alphabet.** The seven screener answers stored from 1 to 18 November 2026 hold GOOG. The
  answer of 1 December (refresh 206) holds GOOGL and no GOOG.
- Every record in the store is keyed by the ticker's text. So on 1 December Fairband saw a new
  company. GOOGL is refused "no moat class": the moat table holds Wide for GOOG and no row for
  GOOGL. Report 61, the held reviewed value of $337.38 (review 1010), three applied overrides and
  the Mag7 watchlist entry stay under GOOG, which the Screen no longer lists.
- The same loss follows a change of ticker with no second class at all. The store holds one:
  BKH (Black Hills Corporation) left the universe and HZN (Bright Horizon Energy Corporation)
  is in it, with BKH's CIK and statements. Neither had a record.

On 2 December 2026 GOOG was the one researched company lost this way, of 86 with a report.

After this work a company keeps its records whatever ticker a vendor lists it under, and the
Screen shows each equal share class of a company as a row with its own price against the
company's one value.

## 2. Goals, non-goals, anti-goals

Goals:

- A company's research records (section 5.7) belong to the company. A vendor's change of ticker,
  or a second class, moves none of them.
- Each equal share class of a company in the universe is a row on the Screen, with its own price,
  its own price ÷ value and word, and the company's value, levels, reviewed value, moat class and
  report.
- Fairband values a company once. Two tickers of a company can never show two values.
- Which tickers are equal classes is found by a rule on data Fairband fetches. The user corrects
  the rule's errors with the settings that exist.
- A company counts once wherever Fairband counts companies (section 5.9).

Non-goals:

- A class with different rights a share. Greif's Class B is paid 1.5 times its Class A's
  dividend; one Berkshire Class A share is 1,500 Class B shares. Such a class does not link, and
  gets no row (5.3). A ratio between classes is not built.
- A row of its own for a second ticker that does not link (CIG.C and PBR.A are rows today and
  leave, 5.3).
- A table of accepted tickers kept by hand.
- Telling a reused ticker from a company that changed its CIK. A ticker on file keeps its
  company, as its records keep their ticker today (5.1).

Anti-goals:

- A security that is not a common share shown with the common share's value. A warrant then
  reads as a bargain at the top of the Screen.
- A second valuation of a company from its second ticker's data.
- A record lost or left unreachable by the migration.

## 3. Terms

- **A company**: one row id of the company table (5.1). It owns the research records.
- **A ticker**: a listing's symbol in the exchange form (`BRK.B`), as today.
- **The main ticker**: the company's ticker that Fairband fetches the engine's data through and
  values (5.4). A company with one ticker has that one.
- **A linked ticker**: another ticker of the company that passed the link rule (5.3).
- **A copy**: a linked ticker's valuation record, made from the main ticker's by repricing (5.6).

## 4. Approaches

1. **Ask FMP for every class and treat each as a company.** The smallest change to the universe.
   It repeats the fault: GOOG keeps the report and GOOGL still reads "no moat class", and one
   business needs two moat classes, two reports and two reviews. It also admits about 38
   securities that are not common shares (section 8, the probe of 2 December).
2. **One row a company, the ticker chosen by Fairband and kept.** It stops the loss and shows no
   second class. The founder asked for both tickers.
3. **A company id above the ticker, the company valued once and its record copied to each
   ticker.** The founder's choice. The valuation record keeps its present form, a row a ticker
   with the value and the price, so the Screen, the drawer, the price refresh and the live prices
   read it as they do today.

Inside approach 3, the research records could stay keyed by the main ticker's text, every other
ticker resolving to it. That fails at the first change of main ticker (a rename), which is the
case this work exists for. So the records carry the company id (5.7).

## 5. The design

### 5.1 The company table

Two new tables (*my call* on the names and the columns beyond the founder's three; the plan's
rulings 1 and 9). `company_ids` gives the ids, so an id is never used twice. `tickers` holds one
row a ticker:

| Column | Meaning |
|---|---|
| `symbol` | the ticker, the primary key |
| `company_id` | Fairband's own id, a whole number, never reused |
| `cik` | the CIK of FMP's `profile` answer, as text, its digits with no leading zero; none where FMP gives none |
| `main` | whether the ticker is the company's main ticker; one a company |
| `linked` | whether the ticker passed the link rule at the newest full refresh (5.3) |
| `first_refresh_id`, `last_refresh_id` | the first and the newest full refresh that admitted it |

A ticker that is neither main nor linked is hidden: it names its company, and the Screen and the
refreshes leave it out.

A row is never deleted: a ticker that left the universe still names its company, so its records
and the old references in a report still resolve.

A ticker gets its row when Fairband first stores a profile for it, in any refresh, by these
rules. A write that names a ticker with no row (a note or a work item for a company never
fetched) gives it a row with a new company id and no CIK. *My call.*

1. A ticker on file keeps its company id, whatever its CIK reads now. The row's `cik` is updated
   where the profile gives one. A profile with no CIK leaves the CIK on file: it says nothing
   about the company (the build's ruling 7).
2. A new ticker whose CIK a company on file has joins that company. It is not its main ticker
   and not linked until a full refresh says so (5.2 to 5.4).
3. A new ticker with a CIK no company has, or with no CIK, gets a new company id and is its main
   ticker. On 2 December two of the 1,570 eligible companies had no CIK (RML, TXR); they stay in
   the universe.
4. A ticker on file with no CIK that gets a CIK another company has joins that company when it
   is the one ticker of its own; the two companies become one (5.7). *My call.*

The profile's `cik` is read nowhere today; the profile's parser gains it.

### 5.2 The universe: two screener answers

A full refresh makes two `company-screener` calls: today's request, and the same request with
`includeAllShareClasses=true`. *My call*, for this reason: the default answer is the list of
companies, as today; the wider answer only adds candidates for a second ticker. A ticker of the
wider answer alone that links to no company of the default answer is not admitted. Without this,
the wider answer adds listings with no common share in the universe at all (three preferred
issues of Brookfield Property Partners on 2 December).

Rules 1 to 6 of `docs/method.md` section 1 apply to both answers as today, with one more name
pattern, `\bwarrants?\b` (policy v20). No name in the eight stored screener answers matches it.
It removes the warrants whose name says so (CORZZ, RVMDW, BULLW on 2 December).

Then, on the profiles:

- A company is in the universe when one of its tickers is in the default answer and passes
  rules 1 to 6, the user's exclusion list set aside. So the default answer names the companies,
  and the user's exclusion of one ticker does not remove a company that has another.
- The company's tickers that can have a row are its tickers of either answer that pass rules 1
  to 6, the exclusion list included. One of them is the main ticker (5.4). Each other is a
  candidate. FMP's default answer itself held four such pairs on 2 December: SO with SONN, BIP
  with BIPI, CIG with CIG.C and PBR with PBR.A.
- A candidate that passes the link rule (5.3) is admitted as a linked ticker. One that fails is
  recorded not eligible with the reason `share class` and gets no screen row; so is a ticker of
  the wider answer alone whose CIK names no company of this universe.

A linked ticker takes the cap band of its own screener row.

### 5.3 The link rule

A candidate links to its company's main ticker when all three hold (the founder's rule, with the
third test added after the trial of 2 December):

1. **The same statements.** FMP serves an annual income statement for the candidate, and its
   newest fiscal year has the main ticker's period end, revenue and net income, each figure
   within 0.1%.
2. **The same dividend.** The profile's `lastDividend` of the two differs by no more than the
   larger of $0.005 and 1%.
3. **A close price.** The candidate's price is from 1 ÷ 1.5 to 1.5 times the main ticker's, both
   read from the profile answers of this refresh.

The three numbers (0.1%, 1% with $0.005, 1.5) are policy values of v20, their source this
design's trial.

On the wider answer of 2 December (64 candidates of 52 companies; section 8) the rule links 20,
all equal classes, and keeps out every warrant, preferred share, note, unit and right. It also
keeps out five real classes with unequal rights or data: GEF.B, BELFA, UHAL.B and CIG.C by the
dividend, PBR.A by the statements. Those get no row; the company keeps its main ticker's row.

The rule runs at every full refresh. A linked ticker that fails later leaves the universe at that
refresh; nothing of the company's is lost.

### 5.4 The main ticker

*My call.* At a full refresh a company's main ticker is, in this order:

1. its main ticker on file, while that ticker can have a row (5.2), in whichever of the two
   answers FMP lists it. So the main ticker does not move when FMP changes the class of its
   default answer again;
2. else its ticker of the default answer with the highest `averageVolume` in its profile;
3. else, when the user excluded every ticker of the default answer, the one of its other tickers
   with the highest `averageVolume`.

A tie goes to the first in the alphabet.

Which ticker is main changes no figure the owner reads, since the classes are equal; it decides
which ticker's data the engine reads.

### 5.5 The fetch

A linked ticker is fetched as every ticker is today, the same 29 calls, so its company page reads
its own stored answers with no change (5.10). The founder's ruling of 2026-12-02 (section 8): on
2 December it is 20 tickers, about 580 calls in a full refresh of about 45,000, and the page's
code stays as it is.

The engine reads none of a linked ticker's statements, estimates, earnings, peers or splits: a
company's value comes through its main ticker alone. So the pages of two tickers can show FMP's
statements a refresh apart; their value cannot differ.

A candidate needs its profile and one annual income statement before the link rule can run; a
candidate that fails is fetched no further. The order of the calls is the builder's.

### 5.6 Value once, copy to each ticker

The value stage values the main ticker of each company as it values a ticker today. Then, in the
same transaction, it writes a copy for each linked ticker: the main ticker's result repriced at
the linked ticker's own quote, as a price refresh reprices a stored snapshot today
(`engine.route.reprice`).

- The linked ticker's own: the price and its date, the price ÷ value and its word and every
  other figure `reprice` recomputes; and the price columns, read from its own closes, which
  `reprice` leaves as they were and the copy must set.
- The company's, copied as they are: the value, the levels, the phase, the route, the inputs,
  the flags (`share-count-gap` among them, read on the main ticker's quote), the data date and
  the validity window.

A copy names the snapshot it was made from in a new column of `snapshots` (*my call*:
`source_snapshot_id`, none on a valued row). Wherever Fairband asks whether a record rests on a
row's snapshot (a report that "counts", a review that is stale), a copy answers by its source.

Fairband never builds inputs for a linked ticker and never calls the engine's valuation for one.
A ticker that is neither its company's main ticker nor linked is not valued and has no screen
row, from the migration on (5.13).

The same holds for every act that values a company between refreshes: a scoped refresh, a
revalue and a moat class write name a company by any of its tickers, value its main ticker and
write the copies; a company's ticker that no full refresh linked gets none. A price refresh
reprices each ticker's newest record at its own quote, as today, and keeps a copy's source.

### 5.7 The research records belong to the company

These tables gain `company_id`, filled by the migration from each row's ticker: `moat_classes`,
`overrides`, `notes`, `findings`, `kill_criteria`, `news_items`, `guidance`, `derivations`,
`reports`, `judgments`, `work_items`, `ledger`, `secondary_valuations`, `sensitivities`,
`held_reviews`. Each keeps its `symbol` column: the ticker the record was written under.

- A read by a ticker returns the company's records, whichever ticker each was written under. A
  bulk read keyed by ticker (the Screen's reports, moat classes, held reviews and secondary
  valuations) returns the company's record under each of its tickers.
- A rule of one a company moves from the ticker to the company: one moat class (`moat_classes`),
  one held review (`held_reviews`) and a report's revision numbers (`reports`), each held by a
  unique index on the company; and a work item is refused while the company has one open
  (`work_items`).
- The main ticker's new snapshot carries the company's held review whichever of its tickers it
  was made under (the build's ruling 10).
- Every test that asks whether a record, a reference or a snapshot "is the company's" compares
  company ids, not ticker texts (the tests of `reports/refs.py`, `reports/check.py`,
  `store/research.py`, `store/reports.py` and the web routes that answer "no report 61 for
  GOOGL").
- The moat table's file stays keyed by ticker. A company's class is the owner's or an agent's
  row, else the file's row for its main ticker, else the file's row for another of its tickers,
  the first in symbol order. *My call* on the order.

`watchlist_entries` stays by ticker: a list holds rows of the Screen. `snapshots`, `reviews`,
`review_log`, `multiples_log`, `refresh_items`, `companies`, `vendor_responses`, `facts` and
`observations` stay by ticker. So does `results_candidates`, whose rows are written under the
company's main ticker, so one filing makes one candidate (5.9). A company's reviews and its review
log are still read as the company's: a read by a ticker lists the rows written under each of the
company's tickers, an earlier main ticker's included, and the reviews leave out a linked ticker's
copies (5.8), which repeat the main ticker's (the final review of the build).

When two companies become one (at the migration, or by rule 4 of 5.1), the records of both point
at the older id. Where one a company is allowed (*my call*): the newest made review is the held
one; the moat class written last by the owner or an agent stands; the reports' revisions are
numbered again in the order they were written; open work items stay open, so the company can
hold more than one, and the next post is refused while any is open. The founder's store has no
such case: on 2 December 37 CIKs hold more than one ticker on file, and of their tickers GOOG
alone holds a record.

### 5.8 The reviewed value on a linked ticker

A review is made on the main ticker's snapshot, by the acts that make one today. Whenever a
review row is written for a main ticker, by a refresh or by an act, the same transaction writes
its copy for each linked ticker whose newest snapshot is a copy of the same valuation: the same
value, levels, bridge and made review, resting on the linked ticker's own snapshot, with the
linked ticker's price ÷ value and word. A made review is copied as `held`, naming the made
review, since a company holds one made review (the plan's ruling 7); a reading is copied as a
reading. A copy writes no row of the review log and none of the ledger: the main ticker writes
the company's rows. The same holds when a price refresh carries the held review onto a linked
ticker's new record. *My call.*

So the Screen, the drawer and the live prices read a linked ticker's reviewed value as they read
any ticker's today. The held review is the company's (5.7); a price refresh carries it onto each
ticker's new record at that ticker's price.

### 5.9 Counting a company once

Main tickers alone enter: the deciles, the peers (a peer list is read as companies: a ticker of
the company itself is dropped and two tickers of one peer count once), the Screen's group
statistics, the refresh's calibration counts and the results check's probes.

The hourly results check reads a filing under any ticker of a company, or under its CIK where
the filing's symbol is on no row, as that company's filing, and refreshes the company.

### 5.10 The page

- **The Screen**: one row a ticker, as today; no mark on a linked row. The finder finds each by
  its ticker.
- **The drawer and the company page**: one for each ticker, as today. The valuation, the review,
  the report, the moat class and the notes are the company's and the same on both; the price,
  the chart and the price ÷ value are the ticker's own. The Research tab shows the company's
  reports and records, read through the main ticker, at the ticker's own price: its answer's
  `symbol` and `quote` are the ticker named's (the build's ruling 14). The other tabs read the
  ticker's own stored answers (5.5).
- *My call*, one addition: the company page's head names the company's other tickers that have a
  row on the Screen, the main ticker first, each a link to its page ("Also listed as GOOGL").
  Nothing is added to the drawer.
- A request from a linked ticker's row ("Request research") posts the company's work item.

### 5.11 The agents

Every MCP tool takes any ticker of a company. A write, and a read of the engine's data or of a
research record, acts on the company through its main ticker: an override rests on the main
ticker's snapshot, and a report is written under the main ticker. A report's reference may name
any of the company's tickers: a record written under any of them resolves for the company, and
a vendor figure is read as the tool that gave it reads it. A read of a ticker's own prices
(`price_history`, `multiples_history`) answers for the ticker named, and so do the six
pass-throughs to the vendor. The `company` tool answers the main ticker's read, which names the
main ticker (`mainTicker`) and the company's other tickers on the Screen (`otherTickers`).
Named by a hidden ticker with no snapshot of its own, it answers the route's 404, "no snapshot
for <ticker>" (the build's ruling 16). A work item's symbol is the main ticker's at posting.

A record written under an earlier main ticker stays as written, and its references still
resolve: the vendor data they name stays stored under that ticker.

The playbook says in one line that a company can have several tickers and that the tools answer
under its main ticker.

### 5.12 Settings: removing a ticker

No new setting. `universe.manual_exclusions` ("Excluded symbols") keeps any ticker out from the
next full refresh, a linked one included, and bringing it back is removing it from the list. An
excluded main ticker passes the company to its next ticker (5.4). The setting's sentence on the
Settings page says so.

The warning for a linked row whose price is far from the main ticker's, which I suggested and the
founder accepted before the trial, is not built: the price test of 5.3 keeps such a ticker out.
*My call.*

### 5.13 The method document, the versions and the store

- `docs/method.md`: section 1 (the two answers, the name pattern, the link rule, the main
  ticker), section 2 (the profile's `cik` and `lastDividend`), 4.9 (the class of a company),
  section 10 (the copy; the acts that name a company), section 11 (the new policy values),
  section 14 (the records are a company's) and the version table; the Methodology page and
  `docs/method-overview.md` with it.
- Method 1.11; policy v20 (the name pattern and the three link values). The review method does
  not change.
- Migration 014: the tables `company_ids` and `tickers` (5.1); `company_id` on the tables of 5.7;
  `source_snapshot_id` on `snapshots`. No table is rebuilt: a unique index on the company holds
  the rule of one in `held_reviews`, in `reports` with the revision, and in `moat_classes` for
  the owner's or an agent's rows (the plan's ruling 2). It fills the tickers: every ticker with a
  stored profile gets its CIK's company, the CIK of its newest profile that gives one, and a
  ticker with no profile or no CIK that a record or a snapshot names gets its own. Companies that
  become one follow 5.7. The fill is SQL in the migration, with no step in code.
- The main ticker at the migration (*my call*): among the company's tickers in the latest
  universe, one whose newest snapshot has a value before one that is refused, then the highest
  `averageVolume` of the stored profiles, then the alphabet; with none in the latest universe,
  the ticker with the newest snapshot, else the first in the alphabet. On the founder's store
  this gives GOOGL, SO, BIP, CIG and PBR. No ticker is linked until a full refresh, so SONN,
  BIPI, CIG.C and PBR.A leave the Screen at the migration (5.6).

### 5.14 Going live

1. Merge, then restart the server on the founder's word (`systemctl --user restart
   fairband.service`); migration 014 runs. SONN, BIPI, CIG.C and PBR.A leave the Screen.
2. A revalue of every company (the method changed, so a price refresh refuses the old records
   until then). GOOGL finds the company's moat class, is valued, and carries the held $337.38
   and report 61.
3. A full refresh, on his word or at the weekly time, brings GOOG back as a linked ticker with
   the other equal classes.

## 6. Left to the builder

- The order of the calls around the link rule, and how a candidate's profile and statement are
  stored before it is admitted.
- The table's name and column names, and the store helper that resolves a ticker to its company
  and to its main ticker.
- How a copy is written (one function called where a main ticker's snapshot or review is
  written), and what `refresh_items` says for a linked ticker.
- The words of the exclusion reason, the log lines and the setting's sentence.
- The tests' synthetic fixtures. No vendor data is committed.

## 7. How we know it works

Tests, on synthetic data:

- The link rule: an equal class links; a warrant with no dividend, a preferred share, a unit with
  no statements, a class with a different dividend and a class at 1,500 times the price do not.
- The company table's four rules, a rename among them: the main ticker leaves the answer, a new
  ticker with its CIK arrives, and the company's report, review, overrides and moat class show
  on the new ticker. FMP's change of its default class back again leaves the main ticker where
  it was. The user's exclusion of a main ticker passes the company to its other ticker.
- Two companies that become one, with a record of each kind that is one a company (5.7).
- The copy: two tickers of a company always show one value and one reviewed value, after a full
  refresh, a scoped refresh, a revalue, a price refresh, an override's write and drop, a moat
  class write and Review again; the engine values the company once in each.
- The migration, on a store with records under a ticker the latest universe lacks.
- A company counts once among the deciles, the peers and the statistics.

Acceptance, on a copy of the founder's store with `fairband serve --no-schedule`:

1. Two revalues of the one copy, the old code then the new: every value that moves is listed
   with its reason, a peer set that lost one of the four second tickers. A revalue reads the
   stored deciles, so those change at step 3 alone.
2. After the migration and the revalue: GOOGL reads Wide, has a value, holds $337.38 and shows
   report 61; `#company/GOOGL/research` opens it.
3. After a full refresh (about 45,000 calls, on his word): GOOG and GOOGL are two rows with one
   value and two prices, and GOOGL is still the main ticker; every linked ticker is an equal
   class; no warrant, preferred share, note or unit has a row; SONN, BIPI, CIG.C and PBR.A have
   none.
4. His own look at the Screen and at the two company pages.

## 8. Decision log

- **2026-12-02, the founder:** "Why are we not pulling both GOOG and GOOGL? some companies have
  mulitple tickers for different equity classes, why are we not pulling all of them".
- **The same day, the investigation** (read only): the cause and the figures of section 1.
- **The probe**, two live screener calls: 1,972 rows and 1,582 admitted as asked today; 2,321
  rows and 1,645 admitted with `includeAllShareClasses=true`. Of the 63 added, about 25 are
  second common classes and about 38 are other securities, sorted by eye.
- **The founder, on the id:** "or is it better to have our own ids, a CIK and the ticker all in
  the table?" Advised yes; "agreed."
- **The founder, on ownership:** "why not rather than belong to a ticker, it belongs to the id or
  CIK." And: "so the valuation record can cascade to every ticker under the company id, so that
  every ticker under that id has the value and the price." Both agreed.
- **The founder, on the rule:** "I think if the different tickers have the same statements and
  the same dividentd then they qualify no?" And: "we have a simple rule, and provide the user the
  option to remove the ticker (if they deem it does not make sense to keep), this can be done via
  settings".
- **The Screen and the pages:** I advised a row a ticker and a page a ticker with the same
  content; he asked no change. Mine until he says otherwise.
- **The trial of the rule**, 240 live calls: 52 companies with more than one admitted ticker, 64
  second tickers. FMP serves the common share's statements for 60 of the 64, warrants and notes
  included, so the first test removes little. The dividend test keeps out all 30 preferred
  shares, notes, units and rights. The two tests link 29: 20 equal classes (GOOG, FOXA, NWSA,
  HEI.A, LEN.B, BF.A, Z, FWONK, LBTYA, LBTYB, LLYVA, BATRK, BIO.B, CENTA, WLYB, MKC.V, TAP.A,
  MOG.B, RUSHB, WSO.B), whose prices are 0.73 to 1.23 times the main ticker's, and 9 warrants of
  companies that pay no dividend, at 0.00 to 0.54 times and one at 1.00 (CORZZ). The price test
  removes eight and the name pattern the ninth. The founder: "great".
- **The founder, on the fetch:** a first draft fetched a linked ticker in full, to leave the
  page's code alone. He asked: "I would think most of the calls would be covered by one ticker."
  A second draft fetched 8 calls a linked ticker and read the rest through the main ticker, at
  the cost of a change in about ten page routes. He then ruled: "keep things simple and just
  make the full 29 calls per ticker. I worry that this is a major code change. So I withdraw my
  suggestion." Section 5.5 is the first draft's again.
- **A correction of mine:** Liberty's tracking stocks do not share a CIK (Liberty Live has its
  own), so no case of one CIK with two businesses is known.
- **The build**, 2 and 3 December 2026, in ten tasks on the branch `worktree-share-classes`. The
  plan's head made ten rulings. (1) Two tables: `tickers`, a row a ticker, with a `linked` column
  beside the design's columns, and `company_ids`, which gives the ids, so an id is never used
  twice. (2) No table is rebuilt: a unique index on the company holds each rule of one a company.
  (3) The moat file's rows stay a row a ticker of the file; a company has one row of the owner's
  or an agent's, and the lookup's order is the design's. (4) A full refresh gains the stage
  `classes` after the universe's two screener calls: it fetches the profile of each ticker not on
  file, then the profile and the annual income statement of each ticker of a company with more
  than one; the link rule runs on those, and the fetch then reuses the answers stored. (5) Where
  either screener answer fails, the refresh fails and the last universe stands. (6) A ticker of
  the wider answer alone is recorded only as a linked ticker, or as not eligible with the reason
  `share class`. (7) The copy of a made review is a `held` row that names the made review, since
  a company holds one made review. (8) A linked ticker with no stored price gets no copy. (9) The
  CIK is stored without its leading zeros. (10) The names: the migration `014_share_classes.sql`,
  the modules `store/tickers.py`, `refresh/classes.py` and `refresh/copies.py`, the stage
  `classes`, "reading share classes" on the run bar, and the policy values
  `link_statement_tolerance`, `link_dividend_tolerance`, `link_dividend_floor` and
  `link_price_ratio`. The build decided these points otherwise than the design or the plan. A
  profile with no CIK leaves the CIK on file, and the migration reads a ticker's CIK from its
  newest profile that gives one, since a profile without a CIK says nothing about the company
  (5.1). The main ticker's new snapshot carries the company's held review whichever of its
  tickers it was made under, so the review made under GOOG stands on GOOGL (5.7). A copy holds the
  linked ticker's own closes and price facts, and a linked ticker whose main ticker a 429 left
  unfetched reads `failed`, "main ticker <symbol> not fetched" (5.6). A ticker that its own fetch
  puts in another company after the universe admitted it reads `skipped`, "share class", and its
  company is valued in its place. The Research tab of a linked ticker answers the ticker's own
  symbol and quote, and reads the company's reports and records through the main ticker (5.10).
  The Research tab finds a cited sensitivity reading by the company, not by the ticker's text. A
  report's reference may name any of the company's tickers, and the six pass-throughs to the
  vendor answer for the ticker named (5.11). The `company` tool named by a hidden ticker with no
  snapshot of its own answers the route's 404, "no snapshot for <ticker>" (5.11). A work item is
  refused while the company has one open, and a merge or the migration can leave it more than
  one (5.7). The fill of migration 014 is SQL alone (5.13). The rule that drafts the moat table
  reads each company once, through its main ticker, and a new version of the file does not draft
  a company the file names under another of its tickers (5.9). One point waits for the founder: the
  Screen's footer and the watchlist's head say "companies" over a count of rows, and a group's
  count is its companies while its filter shows a row for each linked ticker, about 20 rows in
  1,600. The test of the founder's case, the migration on a store with records under a ticker the
  latest universe lacks (section 7), passed on the built code at once.
- **The whole-branch review**, 3 December 2026 (an Opus 5.5 subagent, then one wave of fixes and
  one re-review). It found no critical point and three that the build then changed. A company's
  reviews and its review log are read under any of its tickers, the rows written under an earlier
  main ticker with them, and a linked ticker's copy is not listed a second time; before, GOOG's
  reviews did not show under GOOGL (5.7). The Research tab charts the closes, the band and the
  P/E series under the page's own ticker, and the export under the company's main ticker; before,
  both read the ticker the report was written under, so a report written under GOOG stopped at
  GOOG's last data (5.10). The playbook says which tools answer for the ticker named (5.11). The
  build's leftovers are B-345 to B-359 in the backlog.
- **The acceptance, steps 1 to 3**, 3 December 2026, on a copy of the live store (11.4 GB, the
  source opened read-only), with no vendor call. The old code (method 1.10, schema 013) revalued
  the copy: 1,570 records, 1,330 with a value, in 205 seconds. Migration 014 then ran in under a
  second, and the new code (method 1.11) revalued the same copy: 1,566 records, 1,329 with a
  value, in 202 seconds. Of the 1,566 companies in both, one record moved: GOOGL, from the refusal
  "no moat class" to a value on the Mature Growth route with the class Wide. In every other
  record each figure and each intermediate is equal; the name of the policy version on an input
  is the one difference. Four tickers have a record in the first revalue alone: SONN, BIPI, CIG.C
  and PBR.A, a second security of a company with no link (two of them had a value). So no value
  moved through a peer list. The migration left 1,808 tickers, 1,750 of them main, none linked
  and 58 hidden, in 37 companies of more than one ticker; a ticker becomes linked at the first
  full refresh. Through a scratch server on the copy: GOOGL reads Wide and holds the reviewed
  value made under GOOG, its company page shows the report's four revisions and its newest
  opens, its review list holds the reviews made under GOOG, and its three applied overrides
  stand; GOOG has no row until the first full refresh, and its page reads "Also listed as GOOGL";
  SONN, BIPI, CIG.C and PBR.A have no row; HZN has a row and BKH, its earlier ticker, none. No
  example of the Methodology page is Alphabet, so the examples' figures stand under 1.11. Step 4,
  a full refresh of the copy, and going live wait for the founder's word.
- **The founder's word and the acceptance, step 4**, 3 December 2026. The founder approved the
  full refresh of the copy, the merge, the restart, the revalue, the live full refresh and the
  push ("Yes to all"), and ruled on the count's word: "Change to rows". The Screen's footer and a
  watchlist's head now say "rows" over their counts of rows; the question of a group's count stays
  in B-359. His own figures stay in this document, since main already publishes figures of that
  kind (my call). The full refresh of the copy by the built code (refresh 235, method 1.11) took
  1,532 s and 45,839 calls. The `classes` stage made 228 of them in about 8 s: the two screener
  calls (1,973 and 2,322 rows), 117 profiles and 109 annual income statements. The universe
  admitted 1,598 tickers, 19 of them linked, and excluded 44 as "share class"; the store then held
  1,846 tickers, 1,756 main, 19 linked and 71 hidden. The 19 linked tickers are the trial's twenty
  less CENTA: FMP's wider answer of the day did not hold it, since the screener applies the floor
  of $2 billion to each ticker at its own price (B-361). No warrant, preferred share, note, unit
  or right has a row. The run valued 1,579 companies through their main tickers, 1,331 with a
  value, and made 19 copies. GOOG and GOOGL are two rows with one mechanical value ($346.37), one
  reviewed value ($337.38) and two prices ($288.49 and $291.63); GOOGL is the main ticker, GOOG's
  record is its copy, and GOOG is on the founder's list again. FOX and FOXA, and NWS and NWSA,
  read the same way. SONN, BIPI, CIG.C, PBR.A, GEF.B, BELFA and UHAL.B have no row. Five items
  failed: AGLT, LYCA, RML and TXR, for which FMP gave no annual statements, and RVTY on "database
  is locked". The store's 5-second wait for the write lock ran out once, in ten seconds in which
  the store took a third of its usual writes while the test suite ran on the same disk; no item of
  the store's earlier refreshes holds that reason (B-360). Through a scratch server the Screen's
  count reads "1,598 rows" and the list's head "7 rows".
- **Going live**, 3 December 2026, on the founder's word. A backup of the live store came first
  (`fairband-before-method-1.11-2026-12-03.db` in the data folder, schema 013). Main was
  fast-forwarded to the branch and `fairband.service` restarted; migration 014 ran at the start
  and left 1,808 tickers, 1,750 main and 58 hidden, with no broken reference, as on the copy. The
  revalue of every company (refresh 233) took 229 s: 1,566 records, none failed, 1,329 with a
  value, the copy's figures. The full refresh that followed at once (refresh 234) took 1,410 s:
  1,599 tickers, 19 of them linked, the copy's nineteen; 1,595 items valued and 4 failed, AGLT,
  LYCA, RML and TXR, for which FMP gave no annual statements. No item failed on a locked
  database. GOOG and GOOGL are two rows with one mechanical value ($346.11), the reviewed value
  ($337.38) and two prices ($288.49 and $291.63); GOOG is on the founder's list again and each
  page shows the report. SONN, BIPI, CIG.C and PBR.A have no row. The Screen's count reads
  "1,599 rows".
