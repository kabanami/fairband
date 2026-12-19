# The quarter by segment: part 2 of the Slides view

Date: 2026-12-19. Status: approved by the founder, 2026-12-19. It is the short design that
`2026-12-17-slides-view-design.md` (below, "part 1") left for its section 8, and it settles the
three points that section names as not known. Part 1 holds everywhere this document is silent:
the frame, the styles, the check of a number, the write, the read, the view.

## 1. What this is

One more slide in a report's deck, The quarter by segment: the last quarter's revenue by product
line, each line's growth on the year before in the last three quarters, the change of that growth
in points and one word for it, Declining, Decelerating, Accelerating or Steady. The founder asked
for it on the mockup: "there is an important silde that you missed which shows the quarter result
broken by segment and the acceleration / deceleration numbers etc. That is an important slide"
(part 1, decision 3). Part 1 is live with thirteen slides; this slide makes fourteen.

The agent names the company's lines and where each stands in a filing's sheets. The server reads
every figure from the filings and does all the arithmetic. The agent cites no cell and writes no
figure of the table.

## 2. What part 1 decided

Part 1, section 8, binds this design:

- The agent names the lines; the server reads the figures and computes the growth, its change in
  points and the word.
- The word of a line: Declining where its growth is below zero; Decelerating where the growth
  fell 1.5 points or more from the quarter before; Accelerating where it rose 1.5 points or more
  and is 5% or more; else Steady.
- A line whose content changed shows "Line changed" and no change in points: the agent marks it.
- The map names its lines as The business slide names them where they are the same lines.
- A deck with no map has no such slide. The fields' key is `segments`, refused until now.

## 3. Goals, non-goals, anti-goals

Goals:

1. The slide of the mockup, its seventh, with the same columns and the same words.
2. Every figure on it is read from a filing on file and can be traced to its sheet and row.
3. A wrong map fails at the write with a sentence that says how to correct it. It does not
   produce a wrong figure.
4. A company whose filings do not carry the figures gets no such slide, and the rest of its deck
   is as today.

Non-goals:

- The segments by quarter on the Financials tab (B-236). Part 1 said that part 2 "stores what
  that item needs". It does not: the slide's figures are stored with the deck, for the deck
  (section 9). B-236 stays an item of its own. *My call.*
- A half-year by segment for a company that reports twice a year, and a year by segment for a
  company with an annual report alone (section 10).
- A request for the slides of a report on file (B-405). The three decks on the live store keep
  thirteen slides until an agent writes each a new deck.
- Segment figures from FMP's own segment routes, or from rules on the sheets' titles as the video
  repository reads them: part 1, section 7, weighed both and chose the map.

Anti-goals:

- A figure typed by the agent in the table.
- A figure read from the wrong row with no finding: a cost row, a region, a line of the same name
  in another table.
- A word, Accelerating or Decelerating, on a line whose two growths are not on one basis.

## 4. What a test on the stored filings showed

Before this design a throwaway reader was run on the live store, read only: 210 filing reports of
92 companies, FMP's `financial-reports-json` as `reports/filing_report.py` describes it. No code
of it is kept. Its results:

- **A column's span is always "N Months Ended"**, with 3, 6, 9 and 12 the common ones, and never
  weeks, also for a company whose year has 52 or 53 weeks. The title row holds a span once for
  the columns it covers: a null or a missing cell after it is the same span, a merged head, and
  an empty text is a column with no span. `filing_report.column` leaves a span out where the
  title row and the row `items` differ in length; read with the merged head it is known.
- **A filing holds three-month columns that are not its quarter's**: an earlier quarter, or a
  later period named in a note. So a quarter's column is found by the quarter's end date, not as
  the newest date in the report.
- **FMP names a quarter the same way in its statements and its filing reports.** The end date of
  the quarterly report's three-month columns equals the stored quarter's end, of the same fiscal
  year and period, in 103 of 103 quarters compared.
- **The annual report is stored twice**, as `FY` and as `Q4`, the same sheets. No report holds a
  fourth quarter alone: its figure is the annual report's twelve months less the third quarter
  report's nine months.
- **A line is found by two labels**: the row's own label, and the label of the head it stands
  under, a row with no figure that names the line's member ("Product A | Segment X"). Between
  the head and the row a second row with no figure often stands, the same under every head of the
  sheet ("Revenue", "Net revenue:", a `[Line Items]` row). A head is told from it by one rule: its
  label stands once among the sheet's rows with no figure.
- **The sheet's title is no key.** One company names the same table by two titles, one in the
  quarterly report and another in the annual report.
- **With head and row, the lines of seven companies of eight resolved** over three quarters, the
  fourth quarter by subtraction among them, and for the mockup's company the reader gave the
  mockup's own figures, the false acceleration of its changed line too.
- **Two failures, both visible.** One company's annual report writes a head's members in another
  order and with another word than its quarterly report, so its fourth quarter found no row. And
  one head and row stood in two sheets of a filing with two different figures.
- **Six of the 88 companies with a list of filing reports in the store have no quarterly report
  on it**: foreign filers with an annual report alone, or with none.

## 5. Approaches

Part 1 chose the way: a map by the agent, the read and the arithmetic by the server. Three points
were open. The first two are *my call*; the third was put to the founder, who approved (a).

**The map's form.** (a) Two labels a line, the row and its head, as text (chosen). The labels
hold from quarter to quarter, so the next report's agent copies the last deck's map; and they
carry over from a quarterly report to an annual report where the sheet's title does not. (b) A
`filing:` reference to one cell a line, as a report's cite is. It is exact in the newest filing
and says nothing of the others: the server would derive the labels from it and the failure of
section 4, a head written another way in the annual report, would have no remedy. (c) The sheet's
title and a row number. Neither holds between two filings.

**How a quarter's figure is found.** (a) By the stored quarter's end date and the span, the
fourth quarter by subtraction (chosen, section 7). (b) By the column's place, the first column
being the newest: wrong in a sheet that opens with the nine months. (c) The agent names the
column: one more thing to slip on, and section 4 shows that the server can find it.

**A company with no quarterly report on file.** (a) No such slide: the deck has thirteen
(recommended, section 10). (b) The agent types the table, each figure a cite of the report: about
thirty figures a deck that the report must hold, the way part 1 rejected for every company. (c) A
year by segment from the annual report: it adds one earlier year's growth to what The business
slide shows already.

## 6. The slide

It stands sixth, after The last quarter and before Outlook and reaction, so the two slides on the
quarter's result follow each other; a deck with it has fourteen slides and the later slides move
one place. *My call*: part 1 says "drawn after The last quarter", and the mockup had it seventh,
after the outlook.

The body is one grouped table, as the mockup drew it, and up to two notes under it.

| Column | Holds |
|---|---|
| Segment | the line's name |
| Revenue, the newest quarter | in millions of the reporting currency |
| Three quarters, the oldest first, under the head "Revenue growth on the year before" | the line's growth in each; the newest is heavier |
| Change, points | the newest growth less the growth of the quarter before |
| Growth is | the word |

- **The quarter** is the newest quarter on file that ended on or before the snapshot's last day: the
  later of its trailing period end and the date of its share count, the period end of the newest
  quarterly row it read, or of the newest annual row where that quarterly row holds no count; or the
  report's data date where the snapshot holds neither. The later of the two, since a snapshot whose
  trailing figures fell back to a fiscal year, where the stored quarters are not four in a row of 80
  to 100 days, where a company that reports half-years has not its last two 170 to 195 days apart,
  or where one of those periods is in another currency than the newest annual statement, holds that
  year's end as its trailing period end, while its share count is still the newest quarterly row's.
  It is the last bar of The last quarter's chart, which ends there too. The two quarters before it
  are the other two columns. A quarter's name is the stored period's, as on the Financials tab.
- **A group's band** holds the group's name. Where the map gives the group's own revenue row, its
  right side reads the revenue, "up" or "down" and the growth, or "flat" with no figure where the
  growth shows as 0%; where the map also gives the group's profit row, it adds the margin now
  "against" the margin a year before, named Operating margin, Gross margin or Pre-tax margin as
  the map says.
- **A growth** is the quarter's figure over the figure of the same quarter a year before, less
  one, both read from the one filing that reports the quarter, so both are on that filing's
  basis. It is a dash where either figure is missing or the earlier one is zero or below.
- **The change and the word** follow section 2, computed on the growths before rounding and shown
  to one decimal, with no ".0" (part 1, decision 4). Where the quarter before has no growth the
  change is a dash; the word is then Declining where the newest growth is below zero and nothing
  otherwise. *My call*: the mockup's script wrote Steady there, a word with no figure behind it.
- **A line marked changed** shows its growths, a dash for the change and "Line changed" for the
  word, in neutral ink. A figure of it that needs a subtraction, a fourth quarter's, is a dash
  too: the annual report may state the line on another basis than the third quarter's report,
  and the server cannot see that. The agent's mark is the one guard against it.
- **Colour** as on every slide: Accelerating and its change in `--move-up`, Decelerating and
  Declining and their change in `--move-down`, Steady in `--ink-muted`, each with its word.
- **A figure's hover** names its source on a figure read from a filing, a line's revenue and each
  of its growths and a group's revenue: the filing's form and period, the sheet's title and the
  row's label; a fourth quarter's names both filings. A group's growth, its margins and a line's
  change have no hover.
- **The foot** carries the currency line of every slide.

## 7. The fields

The key `segments` of the fields document, version `fairband-slides/1` as before: a deck without
the key is as valid as today.

| Field | Form |
|---|---|
| `title` | ≤ 125, as every slide's |
| `groups` | 1 to 3, each `name` ≤ 30; `revenue` optional, an address; `profit` optional, an address, given with `revenue` alone; `margin` optional, given with `profit` alone, one of `operating` (where left out), `gross`, `pre-tax`; `lines` 1 to 9, within the budget of ten rows below |
| a line | `name` ≤ 32; an address; `changed` optional, `true`: the line is new, or a business moved into or out of it, within the last five quarters |
| `intersegment` | optional, `true`: the lines hold sales between segments and add to more than the company's revenue |
| `notes` | 0 to 2, each `name` ≤ 20 and `text` ≤ 145 |

An address is where a row stands in a filing's sheets:

- `row`, required: the row's label as the sheet writes it.
- `heads`, 0 to 3 labels: the head the row stands under, as the quarterly report writes it, and
  as the annual report writes it where that differs. Left out, the row is taken under any head or
  none.
- `sheet`, optional, ≤ 80: words of the sheet's title, for a head and row that stand in two
  sheets with two figures.

A label is compared as `filing_report.served` serves it, and without regard to case. `sheet`
matches where the title holds it.

The counts are the mockup's with a margin. *My call*, where this design first asked for the most
lines in all: the map holds a budget of ten rows (`SEGMENT_ROWS`), as The business slide holds
one; a line takes a row, a group's band a row, and the notes, one or two, a row together, no note
no row. A map over the budget is a finding at `segments.groups` that states the budget, what
counts as a row and the map's count. A cap on the lines in all would refuse a company of seven
lines in three groups, an ordinary company. The builder measured the six maps of ten rows the way
part 1's Task 9 measured slides 1 to 6, under a two-line title with every text at its limit and
every group with its revenue and its margin, at 1366 and 1920 px wide in both themes with the
scrollbars shown, against a body of 475 px:

| Groups | Lines | Notes | Spare at 1366 px | Spare at 1920 px |
|---|---|---|---|---|
| 3 | 6 | 2 | 9 px | 12 px |
| 3 | 7 | 0 | 46 px | 49 px |
| 2 | 7 | 2 | 14 px | 17 px |
| 2 | 8 | 0 | 51 px | 54 px |
| 1 | 8 | 2 | 19 px | 22 px |
| 1 | 9 | 0 | 56 px | 59 px |

The least room to spare is 9 px, three groups with six lines among them and two notes, at
1366 px. A number in `title` or in a note's `text` passes by part 1's section 11 as on every
slide.
The table's figures, each revenue, growth, change and margin, join the server's figures of its
rule 3 for the whole deck, as the check keeps one set of them (`slides.py`): a bull point may
state a line's growth.

## 8. How the server reads a figure

**The filings.** The quarter of section 6 names a fiscal year and a period. The server reads FMP's
filing report of that year and period through the pass-through's kind `filing-report`, which
stores a report once and keeps it. Three quarters need three filings, or four where the fourth
quarter is the oldest of the three. A filing the store lacks is fetched at the write, one FMP call.

**A column.** A column's span is the title row's cell at the column, or the cell before it where
its own is null or missing; its date is the cell of the row `items`. A quarter's two columns are
those of three months whose dates are the quarter's end and the day a year before it, each within
12 days, the room a year of 52 or 53 weeks needs. Some sheets hold one span and date in several
columns, a column a member. Where a row's figures in such columns differ, the sheet gives no
figure for that row: the first column is never taken.

**The fourth quarter.** The annual report's two columns of twelve months, at the year's end and a
year before, less the third quarter report's two columns of nine months.

**A row.** In a sheet, a head is a row with no figure whose label stands once among the sheet's
rows with no figure; a figure row's head is the nearest head above it. An address finds every row
of the filing with its `row` label, under one of its `heads` where it gives any, in a sheet whose
title holds its `sheet` where it gives one, with a number in the column wanted. One figure, or
several equal ones, is the figure. Two different figures are a finding. None is no figure.

**The scale** is that of the sheet's own money's phrase in its title, in thousands, millions or
billions: "$ in Millions", "€ in Millions" or "kr in Thousands". A title may name its currency in a
part " - CODE (sign)", three capital letters and the text in the parentheses, with no space
("- USD ($) $ in Millions", "- DKK (kr) kr in Millions"); a part whose parenthesised text is a word
of four or more plain letters is none ("- NET (Details)"), and of several the last is the title's.
The sheet's money is its title's part, else the filing's, the part the most of the filing's titles
name. The scale is that of the first phrase whose word is the money's sign or its code, and units
where the title holds no phrase of it ("- USD ($) shares in Thousands", or "€ in Millions" in a
filing in dollars), so "employee in Thousands, $ in Millions" is millions. Where no title of the
filing names a currency, it is that of the first phrase that is not the shares' ("shares in
Thousands, $ in Millions" is millions; "shares in Thousands" alone is units), and units where there
is none.

## 9. The check, the store, the read

The write is part 1's, `slides_submit` and its `POST`. With `segments` in the document the check
reads the filings, and each failure is a finding of part 1's form, the deck refused whole:

- **No quarterly report.** FMP lists no filing report of the newest quarter, the server holds no FMP
  key, its plan does not serve the route, the store holds no quarter that ended by the day or the
  newest period that did is no quarter, or the filing holds no three-month column at the quarter's
  end: "leave `segments` out". For a newest fourth quarter that is either of its two filings: the
  annual report with its twelve months at the year's end, and the third quarter's report with its
  nine months. Where a report is not on file, or is on file and holds no column of its read, the
  finding names each such report by its fiscal year and period, as the filing tools take them, and
  the quarter as the store names it, in words true of both: "FMP holds no filing report of 2026 FY
  that 2026-Q4 can be read from: leave segments out". Where no quarter is found: "The report's last
  period on file is no quarter: leave segments out". A passing failure of the fetch, the
  pass-throughs busy or FMP's call failed, says to send the deck again, and so does a report stored
  between the write's first read and its transaction, so that nothing was fetched. Each is a fixed
  sentence, never a vendor's words, which may carry the call's key.
- **A line with no figure in the newest quarter**, at the line's path, or at a group's `revenue`
  or `profit`: no figure of the quarter's own, a missing figure of the year before alone being no
  finding and its growth a dash. The finding lists up to five rows of the filing that carry the
  `row` label, each with its head and its sheet's title, for the agent to choose from. A line
  marked changed in a newest fourth quarter still has the annual report's twelve months read for
  this finding and the next, though its figure there is a dash.
- **Two different figures** for one address in one filing, in any read, a quarter's own or its
  year before, at the line's path, with the same list: the agent adds `heads` or `sheet`.
- **A line with no row in an earlier filing that is on file**, no figure of that quarter's own,
  unless the line is marked `changed`, at the line's path, with the same list from that filing:
  the agent adds the head as that filing writes it, or marks a new line. Without this finding a
  head written another way in the annual report would leave a dash and no word, and nobody would
  learn of it.
- **A line whose newest revenue is zero or below**, or above the quarter's revenue, the stored
  quarter's, by over 1%: a wrong row or a wrong scale.
- **The lines add to more than the quarter's revenue** by over 1%, unless the document says
  `intersegment`: a line is counted twice or a row is not revenue. Less than the revenue is no
  finding: a map may leave small lines out, as The business slide may.

An earlier filing that FMP does not hold, or that holds no column of its span at the day, is no
finding: that quarter's column holds dashes. The findings and the number check's come in one
answer, these first.

**The store.** The server stores the table it computed with the deck, at the write: a new column
of `report_slides` in migration 017, JSON, each figure with the two cells it was read from, as
response id, sheet, row and column. The read serves it; it reads no filing. *My call*: a deck is
a record of its report, and a later change of a reading rule must not change a deck on file.

**The read and the view.** `GET /api/reports/{id}/slides` and the tool `slides` serve the slide's
table beside the fields. The page script draws it as section 6 says.

## 10. A company with no quarterly report

It gets no such slide, and the deck has thirteen. That holds for a foreign filer whose annual
report alone is on file, for a company with no filing report at all, and for one that reports
twice a year: its filings hold six-month columns and no three-month ones.

In the store today that is six companies of 88. The agent learns it from the list of filing
reports before it writes the map; a map sent anyway is refused by the first finding of section 9.

The founder confirmed this with the design's approval. The other two ways of section 5 stay
open as backlog items.

## 11. The playbook and the documents

- The playbook's step 13 gains the map: when to write one, how to read a row's head from a sheet,
  the names of The business slide, the last deck's map as the start (the tool `slides`), and when
  to mark a line changed: where a business moved into or out of the line within the last five
  quarters. Its fields reference gains section 7.
- The tool descriptions of `slides_submit` and `slides` name the slide.
- Part 1's design gains a line under its section 8 that points here. The backlog closes B-404
  and gains the items of section 13.

## 12. Tests and acceptance

Tests the builder must write, each on a synthetic filing report, a few sheets written by hand:

- a merged head: a span over two dates, with a null after it and with the cell missing;
- a quarter's column among three-month columns of other dates, an earlier and a later one;
- the dates of a 53-week year, six days off the stored quarter's end;
- the fourth quarter by subtraction, now and a year before;
- a head told from the repeated row under it; a row under no head;
- a head written two ways, found by the second of `heads`;
- two sheets with one head and row: equal figures pass, different figures are a finding, and
  `sheet` chooses;
- the scale of thousands and of millions in one filing;
- each finding of section 9 with its path and its list;
- the word at each threshold: a change of 1.4 and of 1.5 points, a growth of 4.9% and of 5%,
  a growth below zero with a rising change;
- a changed line, its fourth quarter a dash; a line with no row in an earlier filing, refused
  unmarked and stored when marked; an earlier filing that FMP does not hold;
- one span and date in two columns of a sheet, with equal figures and with different ones;
- lines that add to more than the revenue, refused, and stored with `intersegment`;
- a stored deck that reads the same after its filing's stored copy is replaced in the test;
- the slide in the frame at its most rows, at 1366 and 1920px wide, as part 1 measures.

Acceptance, on a copy of the live store with `fairband serve --no-schedule`: an agent writes
the map by the playbook for four companies: Intuit, the mockup's company; Adobe and Hims & Hers,
two of the three decks on the live store (the third, SK hynix, has no filing report and must be
refused with the first finding); and Nike, whose annual report writes its heads another way. Each
table is compared with the throwaway reader's output for that company, kept with the reader
outside the repository, beside the files of part 1's acceptance: it holds reports' figures. The
founder looks at the slides before the merge.

### Acceptance readout

Run on 19 Dec 2026 on the build's code after the acceptance's own corrections. The server ran from
the worktree with `--no-schedule` on port 8498, on a copy of the live store made by sqlite's
backup, which only reads the live file. Its start applied migration 017 to the copy, and the three
decks stored before read as before, with thirteen, thirteen and twelve slides. The decks, the
agents' logs, the comparisons, the screenshots and the PDFs show real companies and their figures,
so they stay outside the repository, in the acceptance's own folder.

**1. The full check passes** on that code: ruff, ruff's format check, mypy, and the tests, 8,094
passed and 8 skipped.

**2. The decks.** Four agents on Opus 5.5 at xhigh wrote by the playbook's step and its reference
alone, each through the copy's MCP server, in two rounds. Between the rounds the server, the step
and the reference were corrected on what the first round found.

| Company | Report | Written | Round | Sends | Findings of the slide | The slide as stored |
|---|---|---|---|---|---|---|
| Hims & Hers Health (HIMS) | 108 | the deck on file with `segments` added | 1 | 2 | 0 | one group, two lines, one marked changed |
| Intuit (INTU) | 37 | a whole deck | 1 | 2 | 0 | two groups with their bands, six lines, one marked changed; the middle quarter a fourth quarter, read by subtraction |
| Nike (NKE) | 92 | a whole deck | 1 | 3 | 1 | none: the map was refused and the deck stored without it |
| Nike (NKE) | 92 | the same deck and map | 2 | 1 | 0 | two groups, one with its band, five lines |
| Adobe (ADBE) | 103 | a whole deck | 2 | 2 | 0 | one group, two lines, one marked changed |

A second send of a stored deck stated the table's figures in the title, which the step says to
learn from the stored deck, or wrote a number at the report's own rounding for its footnote
(B-412). The write fetched the earlier quarters' filing reports that the copy lacked from FMP, a
few calls.

Two maps were sent to be refused, and were, each with the one finding of a missing report and
nothing stored. SK hynix (report 90): FMP holds no filing report of the company. Adobe (report
119, a deck on the live store, which the plan named): the report rests on a fourth quarter, and
the company had not filed its annual report, so the deck has no such slide until a new deck is
written after it (section 10, B-446). Report 103, the revision before that quarter's results, took
its place among the four.

**3. The comparison.** Each stored table was compared with the throwaway reader's own read of the
same filings: fifteen lines and three bands in the four decks. Every revenue, each of the three
growths, the change and the word agree.

**4. The page.** Part 1's `accept.mjs` on the four decks, at 1366 and 1920 px wide and in both
themes: 249 checks pass and none fails, and each of the eight PDFs holds fourteen pages. The sixth
slide of each deck was looked at.

**5. The reader on every filing on file.** The copy held 210 stored filing reports with 17,933
sheets. `spans`, `scale`, `figure_rows`, `holds`, `read` and `candidates` ran over them and none
raised.

**6. The scale, after the review of the whole branch.** The review found that a sheet's scale
was taken from another unit's phrase where one stood before the money's, which stores a revenue
1,000 times too small with no finding (section 8, the decision log). The rule that replaced it
was run over every sheet title then on the copy, 18,165 titles of 213 filing reports. It differs
from the rule before on 32 titles, each a correction, two of them one company's sheet of revenue
by segment, and the currency parts it read were six currencies and no other text. The four decks
were then sent once more, and each table came out equal to the one compared in 3; the page's
checks of 4 passed again, 249 of 249.

**The first round's findings**, each since settled in the server, the step or the reference:

- The quarter. The server took the newest stored quarter that ended on or before the report's
  data date. Nike's report is dated one day after a quarter's end and rests on the quarter before
  it; the store has since taken the new quarter. So the map of the report's quarter was refused,
  and The last quarter's chart drew a bar the report never read. Both now end by the last period
  the snapshot read (section 6, the decision log). On the copy the two rules name different
  quarters for 15 of the 122 reports, and the new rule's is the report's own in each.
- The finding of a missing report said "the newest quarter" and "quarterly report". Every writer
  read it as wrong or unclear: it named neither the quarter the server took nor the report it
  lacked, which for a fourth quarter is the annual one. It now names both.
- The tool's annotation said the write reaches no vendor. It now says it may.
- The step did not say where a fourth quarter's rows are read, and the reference's example was a
  fourth quarter with a sheet no quarterly report holds (the review of the documents).
- The reference did not show the form of a group's revenue and profit, name the commonest cases
  of a missing report, or say whether a purchase marks a line changed, what to do with a segment
  drawn anew, that the groups are one cut of the revenue, or which margin a segment's own profit
  measure is. Its sentence that the page footnotes each number was false of a figure of the
  table.

**The second round's findings**, each since settled:

- The reference named the snapshot's trailing period end, which no tool gives. It now says what an
  agent can see: the last quarter the report's own text discusses.
- A purchase had to be "a reason the filing gives". FMP's filing reports hold no management's
  discussion, so the reason stood in the report alone. The report's words now count.
- "A new line" read as a new business or a new disclosure. It is a line with no row in an earlier
  quarter's report.
- The review of the first round's change found the day too early for a company whose trailing
  figures fall back to a fiscal year, as those of a company with quarters of uneven length do in
  most quarters. The day is now the later of the trailing period end and the share count's date.

Seen on other slides and not part of this one: a number footnoted to another fact of its value
(B-412), and three fields of the outlook and the price slides the reference does not settle, which
go to the backlog with the build's other leftovers.

## 13. Left to the builder, and what stays open

Left to the builder: the map's budget of rows (section 7); the revenue's unit for a company whose
lines are under a million; the JSON's keys in the new column; the wording of each finding;
whether the check reads the filings on the request's thread or as the pass-through's other kinds
do.

Open after this part, each a backlog item: the half-year by segment; the year by segment for a
company with an annual report alone; a slide for a company whose quarterly report is not yet on
file when its report is written, the days between an earnings release and the filing.

## Decision log

- 2026-12-17, the founder, on the mockup: the quarter by segment "is an important slide" (part
  1, decision 3). Part 1 set the map, the word's rule and the changed line (its section 8).
- 2026-12-19, the founder, asked whether to write this design: "yes please". Asked whether B-404
  and B-405 are both part 2, Claude answered that part 2 is B-404 alone.
- 2026-12-19, Claude's calls in this design, for the founder to overturn: two labels a line as
  the map's form; the column by the stored quarter's end; the slide sixth; no word where the
  quarter before has no growth, but Declining; the group's margin by an optional profit row; the
  computed table stored with the deck; no storage for B-236; the lines' sum checked from above
  alone.
- 2026-12-19, a builder's read of this design by a fresh agent asked six questions. Claude
  settled each here: a line with no row in an earlier filing is a finding unless marked changed;
  the table's figures join the deck's one set of server figures; `intersegment` for lines that
  add to more than the revenue; a changed line's figure by subtraction is a dash; a sheet with
  one date in several columns of different figures gives none; the acceptance names its four
  companies and compares with the reader's kept output.
- 2026-12-19, put to the founder: a company with no quarterly report gets no such slide; and
  Claude's calls above, named one by one. The founder: "approved".
- 2026-12-19, Claude's calls while building this design, none put to the founder yet, each the
  founder's to overturn. The map holds a budget of ten rows, a group 1 to 9 lines (section 7), where
  the design first asked for the most lines in all: a cap of six lines in all, the most the measured
  frame holds with three groups and two notes, refused a company of seven lines in three groups. A
  note's `name` is read by the number check, as The business slide's is, so a number in it needs a
  figure it stands on. The scale is the money's after any currency's sign or word, never the shares'
  (section 8): a company that files in euros would otherwise read its lines a million times too
  small with no finding, since the checks catch a figure too large alone. "No figure" in the
  findings of the newest and of an earlier quarter is the quarter's own figure, and a missing figure
  of the year before alone leaves a dash. A newest fourth quarter needs both its filings, each with
  its column, else the first finding. An earlier filing on file that holds no column of its span at
  the day is read as one not on file, since the agent cannot repair a filing's columns. A changed
  line in a fourth quarter still has its annual report read for its findings, as the address is
  otherwise never checked there. The word's thresholds are met within 1e-9 of a point, so growths of
  11.5% and 10.0% read Accelerating beside "+1.5", and not Steady on a float's last bit. The write
  reads the filings in the request, through the pass-through as the filing reads do, before its
  transaction, and only for a deck that holds `segments` and whose form passes, so every other deck
  is answered as before. A failure of the fetch is a fixed sentence, never a vendor's words, which
  may carry the call's key. The map's findings and the numbers' come in one answer, the map's first.
  Each change in points is also given to the number check as a plain number, since the check reads
  "1.5 points" in words as a number with no unit (B-447). A group's growth that shows as 0% reads
  "flat", since "up 0%" claims a direction the figure does not show. A revenue is shown in whole
  millions, in tenths where the table's largest revenue is under 100 million.
- 2026-12-19, Claude's calls after the acceptance, in which agents wrote decks from the playbook
  alone, none put to the founder yet, each the founder's to overturn. The slide reads the quarters
  ended by the snapshot's last day, and The last quarter's chart ends there too, where both read to
  the data date before: a report dated a day after a quarter's end rests on the quarter before it,
  and a deck written weeks later, once the store held the new quarter, drew a quarter the report
  never saw and asked for its filing report, which the report's own map does not fit. The last day
  is the later of the snapshot's trailing period end and the date of its share count, the newest
  quarterly row it read, and not the trailing period end alone: a snapshot whose trailing figures
  fell back to a fiscal year, for a new listing, a missing quarter, a quarter in another currency or
  quarters of uneven length, holds that year's end, and the trailing end alone would draw that
  year's fourth quarter though the report discusses the quarters stored after it. Tried on a copy of
  a store, the later of the two gives the trailing end's quarter for every report there, and the
  right one for the company on the fallback. The financial record and the price slide stay by the
  data date. The finding of a missing report names each report FMP lacks and the quarter the server
  took, where it said "the newest quarter" before: every writer read the old sentence as wrong or
  unclear, since for a fourth quarter the report FMP lacks is often the annual one while the third
  quarter's is on file. Its words, "that 2026-Q4 can be read from", hold for a report on file whose
  copy holds no column of the period too, which the finding names among those lacking.
- 2026-12-19, Claude's call, not put to the founder yet, the founder's to overturn: a sheet's scale
  is that of its own money's phrase, the money named by the title's currency part (" - USD ($)"),
  else by the part the most of the filing's titles name; before, it was the first phrase not the
  shares'. A title can scale another unit before its money ("employee in Thousands, $ in Millions",
  "MWh in Millions, € in Billions, $ in Billions"), and the first phrase then read each line a
  thousand times too small with no finding, since the checks catch a revenue too large alone. A
  rule by the word's form cannot replace the part: a currency written in letters ("kr in Millions,
  $ in Billions" in a filing in kroner) cannot be told from a unit ("bbl", "MWh") by its form. Tried
  on every sheet title of a store's filings, about 18,000, the rule corrects every title the first
  phrase read wrongly and agrees with it on all others. Where two parts are named by as many titles,
  the first named is the filing's. A cell that is not finite, an infinity or a NaN, is no figure:
  an infinite growth would make the table one that JSON cannot store.
