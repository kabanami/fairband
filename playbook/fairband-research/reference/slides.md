# The slides

A published report has a second form, its slides: up to fourteen slides on the company page's
Research tab, in the order of an investor's questions, from the call to the risks and kill
criteria. You write their text into fixed fields of one JSON document, and the server checks every
number in it against the report, stores it and draws each slide with its charts and its own
figures: those of the records the report rests on, the financial record's from the statements on
file, and the quarter by segment's from the company's filing reports (below). The slides change no
value, no level and no record of the report.

`SKILL.md`, step 13, says when to write them. This file gives the fields, the numbers that pass,
the writing rules and an example deck that passes the check.

## The document

One JSON object of the version `fairband-slides/1`: the key `version`, then one key a slide, each
holding the slide's `title` and its fields. `slides_submit` sends it as you write it, so name the
keys exactly as the table below does, in snake_case (`reasons_for`), never camelCase. A key the
table does not name is refused, at any depth.

`segments`, `outlook` and `claims` may be left out: `segments` for a company whose quarterly
report of the last quarter is not on file or that reports no revenue by line, `outlook` for a
company that gives no outlook, `claims` for a call with no claims to weigh. Their slides are then
left out, so a deck holds eleven to fourteen slides. Every other slide is required, for a valuation
review as for a full report.

Each field is one of five kinds:

- A text: plain words, stripped of the spaces around it, not empty, and within its limit in
  characters.
- A label, on the quarter by segment alone: a row's label, a head's, words of a sheet's title, or
  the name of a group or a line, held as a text is. The number check reads no number in a label,
  so a name may hold one that no report cites ("Suite 365").
- A figure: one number as a report's cite writes one, and nothing else: its sign, `$` or a
  currency's code before it, the number, a scale word, and `%`, `x`, `percentage points` or
  `years` after it: `$12.50`, `9.0%`, `1.20x`, `+6.1%`, `$1.84 billion`, `EUR 1,200 million`. In a
  figure, `points` reads as `percentage points`: `+2.1 points`.
- A range: two figures joined by ` to `, the unit on each or on the second alone:
  `$7.00 to $7.20`, `$2,310 to $2,340 million`.
- A choice: one of the words the table lists (a step, a position), or a strength, 1, 2 or 3. A
  wait's `date` is a day, `2027-01-27`, or a month, `2027-01`.

## The slides and their fields

Limits are in characters. "1 to 3" is a list's count. The server draws the rest of each slide
from the records (the stance, the value, the levels, the price, the charts, the bridge, the grid,
the kill criteria's text and state) and the quarter by segment's table from the filings: write no
field for them.

| Key | The slide | Fields |
|---|---|---|
| every slide | | `title` ≤ 125, the slide's statement in one or two sentences |
| `call` | The call | `thesis` ≤ 320, in two or three sentences; `reasons_for`, 3 exactly, each ≤ 110; `main_risks`, 3 exactly, each ≤ 110; `needs` ≤ 150, optional, what the price needs in one sentence |
| `business` | The business | `period` ≤ 20, the period the revenues cover in words, below; `total`, a figure; `groups`, 1 to 3, each `name` ≤ 30, `revenue` a figure, `line` ≤ 60 optional, and `items`, 1 to 4 (7 lines in all at most), each `name` ≤ 32, `revenue` a figure, `growth` a figure optional, below, `driver` ≤ 85; `facts`, 0 to 3, each `figure` and `label` ≤ 75; `note`, optional, `name` ≤ 20 and `text` ≤ 145; thirteen rows at most, below |
| `moat` | Moat and phase | `sources`, all five of `brand`, `switching_costs`, `network_effect`, `cost_advantages` and `efficient_scale`, each `strength` 1, 2 or 3 and `text` ≤ 150; `decision` ≤ 220, the decision on the rating; `sets`, 0 to 3, each `figure` and `label` ≤ 30, a figure the rating sets in the value; `phase` ≤ 180 |
| `financials` | Financial record | the title alone |
| `quarter` | The last quarter | `period` ≤ 70, the quarter in words; `rows`, 2 to 5, each `name` ≤ 20, `now` a figure, `before` a figure, `change` a figure, optional, and `estimate` and `surprise`, two figures given together or not at all |
| `segments` | The quarter by segment | `groups`, 1 to 3, each `name` ≤ 30, a label; `revenue`, an address optional, the group's own revenue row; `profit`, an address optional, its profit row, given with `revenue` alone; `margin` optional, given with `profit` alone, one of `operating` (where left out), `gross` and `pre-tax`; and `lines`, 1 to 9, each `name` ≤ 32, a label, an address, and `changed` optional, `true`; `intersegment` optional, `true`; `notes`, 0 to 2, each `name` ≤ 20 and `text` ≤ 145; ten rows at most. An address is `row` ≤ 120, `heads`, 0 to 3, each ≤ 200, and `sheet` ≤ 80 optional, each a label: a line holds these keys beside its `name`, and a group's `revenue` and `profit` are each an object of them, `{"row": "Revenues", "heads": ["Tools segment"]}`. All below |
| `outlook` | Outlook and reaction | `groups`, 1 or 2, each `name` ≤ 32 and `rows`, 1 to 4 (6 in all at most), each `name` ≤ 24, the measure with its basis, `range` a range or a figure, the outlook now, `step` one of `Raised`, `Held`, `Cut` and `First given`, against the earlier outlook, `before` a range or a figure ≤ 24 optional, the earlier outlook, never with `First given`, and `against` a figure in percent or in points optional, the gap to the analysts' average, below; `feeds` ≤ 130 optional, what the outlook feeds in the value, a whole sentence; `move` a figure, the price's change on the next trading day, and `move_note` ≤ 100, a sentence on it, given together or not at all, below; `positives`, 0 to 3, each ≤ 40; `negatives`, 0 to 3, each ≤ 40 |
| `claims` | Management's claims | `frame` ≤ 130 optional, management's frame in its own words; `rows`, 1 to 5, each `position` one of `Accepted`, `Held open` and `Rejected`, `strength` 1, 2 or 3 (drawn as Possible, Plausible, Probable), `claim` ≤ 80, `shows` ≤ 95, what the figures show, `test` ≤ 80 |
| `bull` | The bull case | `points`, 2 to 4, each `head` ≤ 50, `text` ≤ 175 and `proof`, 0 to 2, each `figure` (a figure or a range) and `label` ≤ 40 |
| `bear` | The bear case | `points`, 2 to 5, the same form |
| `thesis` | The thesis | `model`, 2 to 5, each `judgment` ≤ 45, `takes` ≤ 115, what the model takes from it, `figure` and `label` ≤ 65, the figure in the model; `waits`, 0 to 2, each `date` and `what` ≤ 80, a dated event the view waits for; `to_buy` ≤ 90 optional, what would lead to a buy, below; `proved_wrong` ≤ 90, what would prove the thesis wrong |
| `valuation` | Valuation | `inputs`, 2 to 5, each `name` ≤ 52 and `figure`, and no more than the room the bridge leaves, below; `bridge_note` ≤ 85 optional; `grid_note` ≤ 70 optional; `moats`, 0 to 2, each `figure` and `label` ≤ 30, the value at another moat rating |
| `price` | Price against value | `needs` and `assumes`, two figures given together or not at all: the yearly growth the price needs and the growth the value assumes, of earnings, or of revenue on a company the report values on revenue; `growth_of`, `earnings` or `revenue`, optional, which of the two they are, given with them alone, `earnings` where left out; `year`, 0 to 5, each `label` ≤ 40 and `figure` (a figure or a range), a figure of the past year |
| `risks` | Risks and kill criteria | `risks`, 2 to 4, each `head` ≤ 32 and `text` ≤ 125; `criteria`, 0 to 6, each `id`, a kill criterion of this report, below, `event` ≤ 85 optional, a short form of its event, required where the criterion's own text runs past 85, below, `latest` a figure optional and `latest_label` ≤ 24 optional, its latest reading |

On The business slide, `period` is the period the revenues cover: a fiscal year, or the quarter
where the report splits a quarter alone. A line's `growth` is over the period the slide names
against the same period a year before; where the report holds none for a line, leave it out, and
the table shows a dash. `total`, each group's `revenue` and each line's `revenue` are amounts of
one currency: all `$`, all one code, or all with none. The server computes each group's and each
line's share of the total from them, and checks no sum, since a slide may leave small lines out.
The slide has room for thirteen rows; a group takes two, a line one, the note one, the facts two,
whether one fact or three. Three groups and seven lines fill it, and so do two groups, six lines,
the note and the facts; one more row is a finding at `business`. The moat's sources are drawn the
strongest first.

An outlook row states one measure for one period. Its `name` is the measure, its basis in it:
`Adjusted EPS`, `EPS as reported`. `range` is the outlook now, and `step` its step against the
earlier outlook of the same measure for the same period. The step follows the midpoint: a higher
midpoint is `Raised`, a lower one `Cut` and the same one `Held`, whatever the two ends did, so
`$1.68 to $1.82 billion` after `$1.72 to $1.78 billion` is `Held`. `before` is that earlier
outlook, a range or a figure, as the report gives it or as the superseded guidance record holds it
(`guidance(symbol)` lists it with its `supersededBy`): `guidance:<id>/low` and `/high`, made a cite
of the deck's own in `cites` where the report does not cite them and `cites` is open (below); where
neither holds it, leave `before` out. Where the report cites only the earlier midpoint and `cites`
is closed, `before` is that midpoint, `$1.75 billion`. Give it with `Raised` and `Cut` wherever it
is on file, and the slide writes "was" before it, `CUT was $1.70 to $1.80 billion`; never with
`First given`, which has no earlier outlook. With `Held`, give `before` only where the range changed
around the same midpoint, `HELD was $1.72 to $1.78 billion`; otherwise leave it out, as it would
repeat the outlook now. Write a range in the scale that keeps it short, `$2.28 to $2.32 billion`
rather than `$2,280 to $2,320 million`: a long `range` widens its column, which can move "was …"
under the step on every row, and `before` holds 24 characters.

`against` is the gap of the outlook, its midpoint for a range, to the analysts' average, never the
analysts' average itself: the percentage the report's guidance table gives under "Against the
analysts' average" (or "Against the consensus"), with its sign, `−2.5%`; in points for a margin,
`+0.4 points`. A gap of zero takes no sign, `0.0%`. An amount, a multiple or a plain number there
is a finding. Give it on every row the report gives a gap for, and leave it out where no estimate
is on file on the measure's basis; where no row gives one, the slide leaves out the column. Where
the report gives the analysts' average as an amount and no gap, compute the gap with `derive` and
cite it in `cites` while `cites` is open, and otherwise leave `against` out; never write the
amount. With more records than the six rows, give first the measures the value takes, then those
the report gives a gap for. A period already reported has no row, and neither has an outlook of
one side, `at least $420 million`, or one in words; either may be one of the points for or against.
A measure's basis belongs in the row's `name`, and a remark on the period, an extra week or a
purchase inside the figures, in the group's `name` or in `feeds`. A row has no room for words.

An outlook given in words alone has no slide: leave `outlook` out; the next day's move may then
stand in `price.year`. `feeds` is drawn under the outlook's table with no label, so write it as a
whole sentence. Where the report gives no move of the price on the next trading day, leave out
`move` and `move_note`: the slide leaves out "The price on the next trading day", and the points
for and against take its place. Where the report's stance is already buy, leave out `to_buy`: the
thesis slide leaves out its row "To buy". `needs` and `assumes` are each a yearly growth after
the analysts' forecast years, as the price slide's row says under them ("a year, after the
analysts' forecast years"): write the report's figures of that period. On a company the report
values on revenue, `needs` and `assumes` are revenue growth: write `"growth_of": "revenue"`, and
the price slide's row reads "Revenue growth" in place of "Earnings growth".

The kill criteria of this report, for its slides, are the ones it recorded in its `kill_criteria`
or cites as `kill:<id>`, and the company's others recorded at or before the report and not retired
at or before it, each in its state today: one retired after the report shows as retired, and a
triggered one counts in the set like any other and may be named. A valuation review so counts the
full report's criteria beside its own, unless retired at or before the review.
`kill_criteria(symbol)` lists them among the company's criteria, each with the report that recorded
it, its time and its state; `reports` gives the report's own time. `slides(report_id)` lists the
whole set under the risks slide's `server.criteria`. The risks slide draws all of the set up to
six, the oldest first; where the set passes six, it draws the ones you name in `criteria`, six at
most, and naming none is a finding at `risks.criteria`. A row holds 85 characters: give an `event`
to each criterion the slide draws whose own text runs past 85, else it is a finding, at the
criterion's entry in `criteria` where it is named there, else at `risks.criteria`.

The valuation slide's bridge, from the mechanical value to the reviewed value, is the server's,
from the review, as the report's Appendix A shows it. One change with a short label is drawn as
three steps; any other bridge as a line of the mechanical value and the reviewed value with its
changes listed under it, two to a row, and the list takes the room of inputs: at most 5 inputs
under a bridge of up to four changes, 4 under five to eight, 3 under nine to twelve, and 2 from
thirteen on. More inputs than the bridge leaves room for is a finding at `valuation.inputs`.
Where Fairband's own valuation gives no value, the valuation slide draws no bridge and has room
for 5 inputs. Leave `bridge_note` out then: one sent anyway is checked and stored like any field,
and not drawn.

The financial record slide draws the fiscal years that ended by the report's data date, read from
the statements on file when the deck is read, with the six figures of the newest of them. The
store keeps no statements by snapshot, so a year's figure completed or restated after the report
can differ from the report's text: write the slide's title on what the report says.

## The quarter by segment

The sixth slide, after The last quarter: the last quarter's revenue by line, each line's growth on
the same quarter a year before in the last three quarters, the change of that growth in points
from the quarter before, and a word for it. You write a map of the company's lines in `segments`;
at the write the server reads every figure from FMP's filing reports, fetching any the store
lacks, computes the table and stores it with the deck. You cite no cell and write no figure of the
table. `SKILL.md`, step 13, says when to write the map and how to read a sheet for it.

**The quarters.** The last quarter is the newest quarter the report's valuation read. Take it from
what you can see: it is the last quarter the report's own text discusses, the last bar of The last
quarter's chart on a deck of the report on file (`server.quarters` of `slides(report_id)`), and the
quarter a finding of a missing report names. The dates of the trailing figures in Appendix A are not
the test: for some companies they are a fiscal year's, and would give a quarter too old. The
server's rule, for a reader who wants it: the newest stored quarter that ended on or before the
later of the snapshot's trailing period end and the date of its share count, the period end of the
newest quarterly row the snapshot read, or of the newest annual row where that quarterly row holds
no count; or its data date where it holds neither. It compares each quarter's end with that day, so
a quarter that ended after it is none of the deck's, though it ended before the data date.
The slide reads the last quarter and the two quarters before it. A first to third quarter's figure
is in its quarterly report, the column of 3 months at the quarter's end. A fourth quarter's is the
annual report's 12 months at the year's end less the third quarter report's 9 months, so the server
reads both reports. A column counts where its span reads that many months and its date is within 12
days of the day, the room a year of 52 or 53 weeks needs. A sheet's first row names the spans
(`3 Months Ended`), each over its column and the ones after it with no span of their own, and its
row `items` the dates, so the sheet's `columns` may give a column's date alone. The figure a year
before is read from the same report's column a year earlier, so the two figures of a growth stand on
one basis. The server reads each sheet's scale from its title, the scale of the sheet's money: the
currency its title names in a part such as `- USD ($)`, else the one most of the report's titles
name, so `$ in Millions` on a sheet in dollars and `€ in Thousands` on one in euros, never the
shares' scale or another unit's (`employee in Thousands, $ in Millions` is millions); where no title
of the report names a currency, it takes the first scale that is not the shares'. You write no
scale. A company whose newest stored period is a half-year has no quarter to read.

**The address.** Each line names a row of the reports' sheets by these keys beside its `name`, and a
group's own `revenue` and `profit` each by an object of them (below, "The group's band"):

- `row`: the figure row's label, as the sheet writes it.
- `heads`: the label of the head the row stands under, as the quarterly report writes it, and as
  the annual report writes it where that differs, up to three. Left out, the row is taken under
  any head or none.
- `sheet`: words of the sheet's title, its `title` in the sheet list and not its `name`, for a
  row that stands under one head in two sheets with two figures. A sheet counts where its title
  holds the words. One address is read in every report of the three quarters, so take words that
  stand in that table's title in each: a company may title one table one way in its 10-Q and
  another in its 10-K.

A label is compared with every run of white space as one space and without regard to case, so copy
the `label` that `filing_report` serves. In a sheet, a head is a row with no figure, every cell
empty, whose label stands once among the sheet's rows with no figure; a figure row stands under the
nearest head above it, and one above every head stands under none. A row with no figure repeated
under every head ("Revenue", "Net revenue:", a `[Line Items]` row) is no head. The server takes
every figure row of the report that carries the `row` label, under one of the `heads` where you give
any, in a sheet whose title holds `sheet` where you give it, with a number in the column it reads.
One figure, or the same figure in several sheets, is the line's; two different figures are a
finding. A sheet whose columns share one span and date, a column a member, gives no figure for a
row whose figures differ across them: take the sheet in which the line is a row.

The sheet of revenue by product in the third quarter's report of fiscal 2026 of Example Corp, the
company of the example below, whose fiscal year ends in September, as
`filing_report("EXMP", 2026, "Q3", sheet)` serves its labels and cells: each row's label, then its
cells, the first two rows' on the line below.

```text
row 0  Revenue by Product (Details) - USD ($) $ in Millions
       "3 Months Ended", null, "9 Months Ended", null
row 1  items
       "Jun. 30, 2026", "Jun. 30, 2025", "Jun. 30, 2026", "Jun. 30, 2025"
row 2  Revenue from External Customer [Line Items]  "", "", "", ""
row 3  Total revenues                               405.2, 361.9, 1192.5, 1064.9
row 4  Subscriptions | Accounting Software          "", "", "", ""
row 5  Revenue from External Customer [Line Items]  "", "", "", ""
row 6  Total revenues                               373.0, 330.6, 1096.4, 971.6
row 7  Services | Accounting Software               "", "", "", ""
row 8  Revenue from External Customer [Line Items]  "", "", "", ""
row 9  Total revenues                               32.2, 31.3, 96.1, 93.3
```

Rows 4 and 7 are heads: no figure, each label once. Rows 2, 5 and 8 stand under every head, so none
is a head. Row 6 is Subscriptions' revenue: `"row": "Total revenues"`,
`"heads": ["Subscriptions | Accounting Software"]`. Row 3 stands under no head: the company's total.
`"row": "Total revenues"` with no `heads` would read rows 3, 6 and 9, three different figures. The
third quarter's figure is the 3 months, 373.0 against 330.6 a year before. The fourth quarter's is
the annual report's 12 months at 30 September less the 9 months here: 1,476.4 less 1,096.4, 380.0,
against 1,311.2 less 971.6, 339.6. With Services' 32.3 against 31.2, the lines add to the company's
412.3 against 370.8.

**The groups.** Name and group the lines as The business slide does where they are the same lines,
and as the newest report draws them. The groups are one cut of the company's revenue, by product or
by region, never two: the lines of all groups together may not add to over 1% above the quarter's
revenue (`lines above the revenue`), so two groups never cut one revenue twice. Set
`"intersegment": true` only where the lines hold sales between segments and so add to more than the
company's revenue. A segment the newest report draws for the first time is a line marked `changed`,
or is left out within the ten rows, and a note says it, as a note says where a group's band now
reads a narrower segment than The business slide's group of that name.

**The group's band.** A group's `revenue` and `profit` are each an address in an object,
`"revenue": {"row": "Revenues", "heads": ["Tools segment"]}`. `revenue` gives the group's revenue in
the last quarter and its growth; with `profit`, its margin now against the margin a year before,
named by `margin`: Operating margin, Gross margin or Pre-tax margin. Both are read in the last
quarter alone. A segment's own profit measure, an operating income or an EBIT before corporate
costs, is `operating`; where its margin is far from the company's own on The last quarter, a note
may say that it stands before corporate costs. Where the one group is the whole company, its revenue
repeats The last quarter's: leave out its `revenue` and `profit`, and the band holds the group's
name alone.

**The word.** A line's word follows its newest growth and the change from the quarter before:
Declining where the growth is below zero; Decelerating where it fell 1.5 points or more;
Accelerating where it rose 1.5 points or more and is 5% or more; else Steady. Where the quarter
before has no growth, the change is a dash, and the word is Declining or none. A line marked
`changed` shows its growths, no change and "Line changed" in the word's place; its figure of a
fourth quarter, which takes a subtraction, is a dash, since the annual report may state the line on
another basis than the third quarter's report. The mark is the one guard against a false
acceleration: mark a line `changed` where it is new, or a business moved into or out of it, a
purchase or a sale of a business among them where the report or a filing gives it as a reason for
the line's change in revenue, within the last five quarters, and say so in a note. A line is new
where an earlier quarter's report holds no row of it, which the finding
`no figure in an earlier quarter` says; a line that each of the three quarters' reports gives with
its figure a year before is not new, though the company began to disclose it within the last five
quarters, since each growth compares like with like.

**The budget.** The slide has room for ten rows: a group takes one row, a line one, and the notes
one together, one note or two; with no note, none. Three groups and six lines in all, with the
notes, fill it (3 + 6 + 1), and so does one group of nine lines with no note. One more row is a
finding of form at `segments.groups`, "10 rows at most: 11 (a group takes 1, a line 1, the notes
1)". The server checks the lines' sum from above alone, so leave the smallest lines out where the
company has more.

**The findings.** The server reads the map at the write, and a map that does not resolve rejects
the deck whole (422), its findings before the numbers', each `{where, what, detail}`. A finding
names a report by its fiscal year and period, "the quarterly report of Q3 2026" or "the annual
report of 2026": open it with `filing_report(symbol, 2026, "Q3")` or `filing_report(symbol, 2026,
"FY")`. It names the column it read as "its column of 3 months to 2026-09-30": the span and the day
the server asked for, a quarter's end or the day a year before; the report's own column may be
dated up to 12 days from it. Where it lists rows, each is a row of the report that carries the
`row` label with a figure in that column, by its head and its sheet's title, five at most.

| `what` | Where | The detail, in the server's words | What to do |
|---|---|---|---|
| `no quarterly report` | `segments` | "FMP holds no filing report of 2026 Q3 that 2026-Q3 can be read from: leave segments out", or for a fourth quarter "FMP holds no filing report of 2026 FY or 2026 Q3 that 2026-Q4 can be read from: leave segments out"; "The report's last period on file is no quarter: leave segments out"; "the server holds no FMP key to read a quarterly report with: leave segments out"; "FMP's plan does not serve filing reports: leave segments out" | Leave `segments` out and send the deck again. The first names each report the last quarter is read from that the server cannot read it from, by its fiscal year and period, and the quarter the server took: the report is not filed yet, or FMP's copy of it holds no column of the period (3 months at the quarter's end; for a fourth quarter the annual report's 12 months and the third quarter report's 9). The second comes where the store holds no quarter that ended by the day "The quarters" above gives, or the newest period that did is a half-year. |
| `a filing report not read` | `segments` | "the pass-throughs are busy: send the deck again"; "FMP's call for a filing report failed: send the deck again"; "the report was stored as the deck was read: send the deck again" | Send the deck again as it is. |
| `no figure in the newest quarter` | the line's path (`segments.groups[0].lines[1]`), or a group's `revenue` or `profit` | "the quarterly report of … holds no figure of the row "…" under "…" in its column of 3 months to …: add heads or sheet to name one of its rows of that label: under "…" in the sheet "…"; …"; where no row of that label has a figure in the column, it ends ", and no row of that label in a column of the quarter: write the row's label as the filing writes it" | Of the rows it lists, take the line's own and add its head to `heads`, beside the head the other reports write, or words of its sheet's title in `sheet`. With none listed, copy `row` again from the sheet, or take another sheet. For a fourth quarter the report it names is often the annual report, which may write the head another way. |
| `two different figures` | the line's or the group's path | "… holds two different figures of the row "…" in its column of …: add heads or sheet to name one of its rows of that label: …" | The address reads rows of two figures: add the line's head to `heads`, or, where one head and row stand in two sheets, words of the right sheet's title in `sheet`. |
| `no figure in an earlier quarter` | the line's path | "the annual report of … holds no figure of the row "…" under "…" in its column of 12 months to …: add the head as that filing writes it, or mark the line changed where it is new or a business moved into or out of it; its rows of that label: …"; with none listed, ", and no row of that label in a column of the quarter: mark the line changed where it is new or a business moved into or out of it" | Where that report writes the line's head another way, as an annual report often does, add the head it lists as another entry of `heads`. Where the line is new, or a business moved into or out of it, mark it `changed` and say so in a note. |
| `a revenue out of range` | the line's path | "the line's revenue in Q3 26, … million, is zero or below: a wrong row or a wrong scale"; or "… is over 1% above the company's revenue in the quarter, … million: a wrong row or a wrong scale" | The row is not the line's revenue: a cost row, a total, or a row of the same label in another table. Take the line's revenue row. |
| `lines above the revenue` | `segments.groups` | "the lines' revenues in Q3 26 add to … million, over 1% above the company's revenue in the quarter, … million: a line counted twice or a row that is not revenue; where the lines hold sales between segments, mark the map intersegment" | Take out a line counted twice, such as a group's total among its lines, or a row that is not revenue. Where the lines hold sales between segments, set `"intersegment": true`. |

A missing figure of the year before alone is no finding: that growth is a dash. Nor is an earlier
quarter whose report FMP does not hold, or holds with no column of its span at its day: that
quarter's column holds dashes. Where the map still fails after a second correction, leave `segments`
out and send the rest of the deck.

**The table's figures on the deck.** The table's figures count among the figures the server writes
on the deck (rule 3 below), so a title, a note or another slide's text may state one, at the
table's rounding or a coarser one. The server computes them, so you learn them from the deck: send
it, read the table back with `slides(report_id)`, under the slide's `server` (each revenue in
units, each growth and margin a fraction, `0.126` for 12.6%, each change in points, each list of
growths the oldest quarter first), and send the deck again with the figure. Write:

- a revenue, a group's or a line's in the last quarter, as an amount: `$1.48 billion` or
  `$1,476 million`, and in another reporting currency with its code and no `$`
  (`EUR 1,476 million`);
- a growth, or a margin now or a year before, in percent: `12.6%` or `13%`, `+12.6%` with a sign;
- a change in percentage points: `+1.5 percentage points` or `1.5pp` inside a sentence, `+1.5
  points` in a figure field.

A figure written with a sign must have the sign of the table's figure. The title and the notes, a
note's `name` among them, are read as words, as on every slide; a label gives no number.

## What a number may be

The check reads every number in a field of words by the report's own rule
(`reference/citations.md`, "What counts as a quantity": a year, a date and a one-digit integer are
no quantity), and takes each figure and each range field whole. A number passes in one of three
ways.

1. **A figure the report published, or a coarser rounding of one.** It passes against a cite of
   the report's sections in the same unit when the cite's number, rounded to the decimals and the
   scale word the slide writes, equals it: `9%` against the report's `9.0%`, `$120` against
   `$120.40`, `$18.4 billion` against `$18,448 million`. A plain number stands on a multiple or on
   years: "15.3 times" against `15.26x`. A finer figure than the report's does not pass: `$120.40`
   against the report's `$120`. A `$` stands on a `$` alone, so write `$` where the report's cite
   has it, and only there. No reference is read again: the report is a record, so a deck written a
   month later still passes on the report's own numbers. For a valuation review, the cites of the
   full report it reuses count as well.
2. **One of the document's own `cites`.** `slides_submit`'s `cites` is a list of
   `{cite, ref, period?}`, each written as a report's cite is (`reference/citations.md`) and
   checked by the report's cite check, as in the section Risks and kill criteria, so a `kill:`
   cite passes; then a number of the slides stands on it as in 1. This is the room for a figure
   the report does not hold, such as one more `derived:` figure. The cite check accepts a
   reference only on the company's latest snapshot or one the latest reprices, so `cites` serve a
   deck written at the end of the run that wrote the report. To tell whether `cites` is open, set
   the report's `snapshotId` (`reports` or `report`) against the id of the snapshot
   `company(symbol)` answers: the same id, or a later snapshot that reprices the report's, keeps
   it open. A snapshot reprices another when a price refresh moved only the price: the same data
   date, the same method and policy versions and settings, and the same value. Any new valuation
   of the company since, by a refresh that values it or a revalue, closes it, and a document with
   `cites` is then refused, "the report rests on snapshot <id> and the company's latest is
   snapshot <id>: a deck of this report holds no cites": leave `cites` out and write the deck on
   the report's figures and the server's alone. A valuation review does not carry over the own
   `cites` of the full report's deck: `slides` gives a number's footnote as text, not its `ref`,
   so where a figure you keep stood on one of them, make that cite again in the review's `cites`,
   with its reference.
3. **A figure the server itself writes on the slides, outside a chart,** at the rounding the slide
   shows or a coarser one: the value, the mechanical value, a level, the price, the price over the
   value and its gap in percent, the forward and the trailing P/E at the price and at the value, the
   forward P/E at each end of the fair band, each group's and each line's share of The business
   slide's total, the six figures of the newest fiscal year (free cash flow over net income, stock
   pay over revenue, net debt over EBITDA, interest coverage, Altman Z″, Piotroski F), the bridge's
   values and each line's change, a cell and an axis value of the sensitivity grid, a kill
   criterion's threshold, and the quarter by segment's table: each revenue, growth, change and
   margin, in the forms that section gives. So a title may say that the value is so many times the
   next twelve months' earnings, and a bull point may state a line's growth. Most of them are the
   report's own cites too; `slides` answers the others under each slide's `server` once a deck of
   the report is stored. A chart's figure is not among them.

Two more conditions hold on every number:

- **The sign.** A figure written with a sign, `+` or a minus, must have the sign of the figure it
  stands on: `+0.7%` does not stand on the report's `−0.7%`, in a field of words too, where the
  `+` stands directly before the number ("grew +0.7%"). A figure written with no sign is
  compared by its size, where the words carry the direction: "cut by 0.7%" stands on `−0.7%`. The
  report's own check refuses such an unsigned change, `wrong unit`, where the slides' check takes
  it by its size: in the report, write the cite with its sign (`−0.7%`).
- **The currency.** A figure written with a currency's code (`EUR 1,200 million`) stands on a
  figure that carries that code. The report names the currency in its text before a bare cite
  (`reference/citations.md`), and the check reads such a cite with that code. Where the code is
  the reporting currency of the report's snapshot and that currency is not the US dollar, the
  coded figure stands on a plain amount too. A figure with no code is compared by its number. On
  a company that reports in US dollars, write `$` and no code. On a company that reports in
  another currency, write an amount in that currency with its code and no `$`
  (`EUR 1,200 million`), and a figure in US dollars with `$`, as the report does: the price, the
  value a share, a level, a close, a cell of the grid and a record's figure in US dollars.

A number that stands on none of the three is a finding, `a number the report does not hold`, at
the field's path and the number (`call.thesis: $131`): "write a figure the report cites, at its
rounding or a coarser one, or name its reference in cites".

The page footnotes each number that stands on a cite, in a figure field as in a sentence, with a
cite of the same value. A number that stands on a figure of the server's alone (rule 3), such as a
figure of the quarter by segment's table written in a title or on another slide, has no footnote; on
the quarter by segment's slide, a line's revenue and growths and a group's revenue name, when the
pointer rests on them, the filing, the sheet and the row they were read from. Where several cites
hold a number, it takes the first by these steps, each breaking the ties of the one before:

1. a cite in the number's own unit word: percentage points (`points`, `pp` or
   `percentage points`) or percent (`%`);
2. a cite written as the number is written, before one it rounds;
3. one of the document's own `cites` before one of the report;
4. a cite with a sign for a number with a sign, and one with none for a number with none;
5. the report's order.

Where two facts are written the same, the footnote may name the other. Where two facts share a
value, write the sentence so the subject is plain.

## The answers

- **Stored.** The deck is stored whole, with the quarter by segment's table where it has one, and
  `slides_submit` answers `{id, reportId, createdAt}`. A second send for the same report adds a
  deck, and the newest one is the one the page draws. A send with `segments` reads the filing
  reports, so it can take a few seconds; a second send reads the stored copies.
- **Rejected (422).** Nothing is stored, and the answer lists every finding at once, each
  `{where, what, detail}`. The form comes first: while any field breaks the table above, every
  finding is `wrong form`, at the field's path (`bull.points[1].text`; the slide's key alone for a
  missing slide or a rule across its fields), the detail naming the rule ("at most 125
  characters: 131 written"). Once the form passes, the findings are the quarter by segment's
  first ("The quarter by segment" above), then the numbers' and the kill criteria's: `a number the
  report does not hold`, and a cite of `cites` that fails at
  `cites[<i>]: <cite>` with the report check's own failure; then, again `wrong form`, an `id` that
  is no kill criterion of this report at `risks.criteria[<i>].id`, more than six criteria with
  none named, a criterion shown whose text runs past a row with no `event`, and more inputs than
  the bridge leaves room for. Correct each one and send again.
- **Refused (400), one sentence.** "the fields are not a JSON object"; "the fields are not of the
  version fairband-slides/1"; "unknown key <path>", such as "unknown key call.subtitle"; and the
  sentence on `cites` above.
- **No report (404).** "no report <id>".

## The writing rules

The slides are the report in short, for a reader who has a minute a slide. No check reads what
the words say: the form check reads only the limits and the three title openings, and the number
check holds each number to a figure it may stand on, so what neither check reaches in the rules
below is yours to keep.

- **The title is the statement.** One or two sentences that say what the slide shows, 125
  characters at most: the server counts the characters, not the sentences. The bull case, the
  bear case and the thesis open with `The bull case: `, `The bear case: ` and `The thesis: `
  before their statement, the opening within the 125; the form check refuses a title that does
  not.
- **Plain words**, in the register of `reference/register.md`: a sentence a thought, no first
  person, and the method's terms as the register writes them for a reader.
- **The same name for a thing** on every slide.
- **A figure as the report cites it, or rounded further, never changed.** Small counts in words.
- **A comparison on one basis.** An estimate on the company's adjusted basis stands beside the
  adjusted result, not the reported one.
- **Nothing that only repeats another slide.**
- **The sign on a change.** In a figure field of a change, a surprise or a gap, write the sign
  (`+12.1%`, `−0.7%`): a figure with no sign passes against a figure of either sign, so a missing
  sign can hide a fall.
- **A signed figure without parentheses.** Inside a sentence write "grew +2.75%", not
  "(+2.75%)", which the check reads with its closing parenthesis and holds on no cite.
- **Percentage points in full.** Inside a sentence write "percentage points" in full, or `pp`:
  "6.2 points" inside a sentence is read as a plain 6.2 and is refused against the report's "6.2
  percentage points". In a figure field, `points` is read as percentage points.
- **An amount as the report's cites write one.** Inside a sentence write `$4.2 billion`, not
  `US$4.2 billion`, `€1.2 billion`, `EUR1.5bn` or `50 bps`. A currency's code before a number
  inside a sentence is not read, so the number alone is checked.
- **An amount in another currency.** An amount in a currency other than the reporting one, which
  the report names by its sign (`€`), is written with the number alone, and the words name its
  currency.

## An example

The deck of Example Corp (`EXMP`), the invented company of `reference/report-template.md`. It rests
on that full submission, whose section 2 holds in full what the template shortens: fiscal 2026's
revenue (`fact:EXMP/revenue/2026`), its two lines from FMP's segments (`response:907`) and each
line's growth (derivations 541 and 542). Its guidance table, in section 5, gives in figures what the
template's words shorten: the revenue outlook of the call of July, guidance record 15, which record
18 superseded, and each outlook's gap to the analysts' average, derivations 543 and 544, the
`growth` of the midpoint over the analysts' average estimate for fiscal 2027. The company gave an
outlook, so the deck has its `outlook`; the call's claims are left out, so it has no `claims`. Its
last quarter is the fourth of fiscal 2026, ended 30 September, whose annual report and third
quarter's report are on file and split revenue by product, so the deck has `segments`. The map names
the two lines as The business slide does, each by its row and its head in the third quarter report's
sheet of revenue by product (above), whose 3 months give the third quarter and whose 9 months, with
the annual report's 12, the fourth. The annual report writes each head with its members' tags, as
the first send's finding `no figure in the newest quarter` listed it, so each line gives that form
as its second head. Its one group is the whole company, so the group gives no `revenue`: its band
would repeat The last quarter's revenue.

The cites of the report the deck rests on, each as the report writes it:

```json
{
  "report_cites": [
    {"cite": "$283", "ref": "review:89/value"},
    {"cite": "$247", "ref": "snapshot:412/value"},
    {"cite": "$198", "ref": "review:89/levels/buy"},
    {"cite": "$1,604.8 million", "ref": "fact:EXMP/revenue/2026", "period": "2026"},
    {"cite": "$1,476.4 million", "ref": "response:907/0/data/Subscriptions"},
    {"cite": "$128.4 million", "ref": "response:907/0/data/Services"},
    {"cite": "12.6%", "ref": "derived:541"},
    {"cite": "3.1%", "ref": "derived:542"},
    {"cite": "31.2%", "ref": "table:EXMP/growth/operating_margin/2026", "period": "2026"},
    {"cite": "$412.3 million", "ref": "fact:EXMP/revenue/2026-Q4", "period": "2026-Q4"},
    {"cite": "$370.8 million", "ref": "fact:EXMP/revenue/2025-Q4", "period": "2025-Q4"},
    {"cite": "$405.1 million", "ref": "estimate:EXMP/2026-Q4/revenue", "period": "2026-Q4"},
    {"cite": "1.8%", "ref": "derived:531"},
    {"cite": "$1.74", "ref": "fact:EXMP/eps_diluted/2026-Q4", "period": "2026-Q4"},
    {"cite": "$1.52", "ref": "fact:EXMP/eps_diluted/2025-Q4", "period": "2025-Q4"},
    {"cite": "$1.68", "ref": "estimate:EXMP/2026-Q4/eps", "period": "2026-Q4"},
    {"cite": "3.6%", "ref": "derived:532"},
    {"cite": "33.0%", "ref": "table:EXMP/quarters/operating_margin/2026-Q4", "period": "2026-Q4"},
    {"cite": "30.9%", "ref": "table:EXMP/quarters/operating_margin/2025-Q4", "period": "2025-Q4"},
    {"cite": "2.1 percentage points", "ref": "derived:540"},
    {"cite": "$7.00", "ref": "guidance:17/low"},
    {"cite": "$7.20", "ref": "guidance:17/high"},
    {"cite": "$1.80 billion", "ref": "guidance:18/low"},
    {"cite": "$1.84 billion", "ref": "guidance:18/high"},
    {"cite": "$1.76 billion", "ref": "guidance:15/low"},
    {"cite": "$1.80 billion", "ref": "guidance:15/high"},
    {"cite": "$6.95", "ref": "estimate:EXMP/2027/eps", "period": "2027"},
    {"cite": "$1.79 billion", "ref": "estimate:EXMP/2027/revenue", "period": "2027"},
    {"cite": "+2.2%", "ref": "derived:543"},
    {"cite": "+1.7%", "ref": "derived:544"},
    {"cite": "+6.1%", "ref": "derived:534"},
    {"cite": "41.0%", "ref": "finding:124", "period": "2026-Q4"},
    {"cite": "7.1%", "ref": "review:89/bridge/2/old"},
    {"cite": "9.0%", "ref": "review:89/bridge/2/new"},
    {"cite": "$7.10", "ref": "guidance:17/midpoint"},
    {"cite": "9.0%", "ref": "policy:required_return"},
    {"cite": "5.9%", "ref": "review:89/intermediates/implied_growth"},
    {"cite": "$196.40", "ref": "snapshot:412/intermediates/price_facts/low_52w"},
    {"cite": "$268.10", "ref": "snapshot:412/intermediates/price_facts/high_52w"},
    {"cite": "12.4%", "ref": "snapshot:412/intermediates/price_facts/change_1y"},
    {"cite": "−12.5%", "ref": "snapshot:412/intermediates/price_facts/drawdown_from_peak"},
    {"cite": "30.0%", "ref": "kill:23"}
  ]
}
```

The deck, as `slides_submit(report_id, fields, cites?)` sends it. Its numbers are the report's
cites, some rounded further (`41%` for the report's `41.0%`, `30%` for `30.0%`); a change, a
surprise and an outlook's gap carry their signs; the margin's change is a figure in `points`; the
revenue outlook's row gives the outlook it raised. Kill criterion 23 is the report's: its section
11 cites it as `kill:23`. Every figure stands on the report, so `cites` is empty.

```json
{
  "fields": {
    "version": "fairband-slides/1",
    "call": {
      "title": "Hold: the price is below the value of $283 a share, but not far enough below it to buy.",
      "thesis": "Customers stay for years and now sign longer contracts, so revenue keeps compounding. The price counts on slower growth than that. The view waits for two quarters of churn under the new prices.",
      "reasons_for": [
        "Most revenue recurs each month.",
        "Customers rarely leave once their books run on the product.",
        "The company funds its growth from its own cash."
      ],
      "main_risks": [
        "Customers may leave under the new prices.",
        "A payroll rival bundles accounting into its own product.",
        "Small firms cut spending in a recession."
      ]
    },
    "business": {
      "title": "Subscriptions make almost all of the revenue, and they grow faster than services.",
      "period": "Fiscal 2026",
      "total": "$1,604.8 million",
      "groups": [
        {
          "name": "Accounting software",
          "revenue": "$1,604.8 million",
          "items": [
            {
              "name": "Subscriptions",
              "revenue": "$1,476.4 million",
              "growth": "+12.6%",
              "driver": "More customers, and higher prices for new ones"
            },
            {
              "name": "Services",
              "revenue": "$128.4 million",
              "growth": "+3.1%",
              "driver": "Setup and training sold with each new subscription"
            }
          ]
        }
      ]
    },
    "moat": {
      "title": "Switching costs give the company a narrow moat: rivals sell close substitutes.",
      "sources": {
        "brand": {
          "strength": 1,
          "text": "Known among small firms, but rivals sell close substitutes at lower prices."
        },
        "switching_costs": {
          "strength": 3,
          "text": "A customer must redo its books to move to a rival, so few leave."
        },
        "network_effect": {
          "strength": 1,
          "text": "Accountants who know the product recommend it, but users gain little from each other."
        },
        "cost_advantages": {
          "strength": 1,
          "text": "No cost edge: rivals build similar software at a similar cost."
        },
        "efficient_scale": {
          "strength": 1,
          "text": "The market is large enough for many rivals."
        }
      },
      "decision": "Narrow stands: switching costs are real, but rivals sell close substitutes.",
      "phase": "Mature Growth: revenue still grows fast for its size, and the operating margin is positive and rising."
    },
    "financials": {
      "title": "The operating margin reached 31.2% in fiscal 2026, and the company funds its growth from its own cash."
    },
    "quarter": {
      "title": "The fourth quarter beat the analysts' average on revenue and on EPS.",
      "period": "Q4 of fiscal 2026, against the same quarter a year before",
      "rows": [
        {
          "name": "Revenue",
          "now": "$412.3 million",
          "before": "$370.8 million",
          "estimate": "$405.1 million",
          "surprise": "+1.8%"
        },
        {
          "name": "EPS",
          "now": "$1.74",
          "before": "$1.52",
          "estimate": "$1.68",
          "surprise": "+3.6%"
        },
        {"name": "Operating margin", "now": "33.0%", "before": "30.9%", "change": "+2.1 points"}
      ]
    },
    "segments": {
      "title": "Subscriptions grew faster than services in each of the last three quarters.",
      "groups": [
        {
          "name": "Accounting software",
          "lines": [
            {
              "name": "Subscriptions",
              "row": "Total revenues",
              "heads": [
                "Subscriptions | Accounting Software",
                "Subscriptions [Member] | Accounting Software [Member]"
              ]
            },
            {
              "name": "Services",
              "row": "Total revenues",
              "heads": [
                "Services | Accounting Software",
                "Services [Member] | Accounting Software [Member]"
              ]
            }
          ]
        }
      ]
    },
    "outlook": {
      "title": "Management gave a first EPS outlook for fiscal 2027 and raised its revenue outlook.",
      "groups": [
        {
          "name": "Fiscal 2027",
          "rows": [
            {
              "name": "EPS as reported",
              "range": "$7.00 to $7.20",
              "step": "First given",
              "against": "+2.2%"
            },
            {
              "name": "Revenue",
              "range": "$1.80 to $1.84 billion",
              "step": "Raised",
              "before": "$1.76 to $1.80 billion",
              "against": "+1.7%"
            }
          ]
        }
      ],
      "feeds": "The EPS midpoint replaces the analysts' average as the earnings the value starts from.",
      "move": "+6.1%",
      "move_note": "The price rose on the next trading day, with the outlook above the analysts' average.",
      "positives": [
        "Multi-year contracts rose in bookings.",
        "EPS outlook above the analysts' average."
      ],
      "negatives": [
        "New customers are no longer counted.",
        "Payroll's growth was not given."
      ]
    },
    "bull": {
      "title": "The bull case: customers stay, sign for longer and pay more each year.",
      "points": [
        {
          "head": "Customers sign for longer",
          "text": "New customers now take multi-year contracts, so revenue holds up better in the coming years.",
          "proof": [{"figure": "41%", "label": "Multi-year share of new bookings, Q4"}]
        },
        {
          "head": "Prices rise with little resistance",
          "text": "The product sits at the centre of a small firm's books, so the new price list met little resistance."
        }
      ]
    },
    "bear": {
      "title": "The bear case: close substitutes and a payroll rival can take the next customers.",
      "points": [
        {
          "head": "Close substitutes",
          "text": "Rivals sell similar products at lower prices, and the new price list has had one quarter to show its cost."
        },
        {
          "head": "A payroll rival",
          "text": "A payroll rival that bundles accounting at no extra charge could win the next generation of small firms."
        }
      ]
    },
    "thesis": {
      "title": "The thesis: longer contracts keep revenue compounding, and the price counts on less.",
      "model": [
        {
          "judgment": "Customers sign for longer",
          "takes": "The growth the value assumes after the analysts' forecast years rises.",
          "figure": "9.0%",
          "label": "Growth after the forecast years, from 7.1%"
        },
        {
          "judgment": "Rivals sell close substitutes",
          "takes": "The rating stays narrow, so the discount a buyer asks for stays wide.",
          "figure": "$198",
          "label": "The price at which the discount is wide enough to buy"
        }
      ],
      "waits": [
        {
          "date": "2027-01-27",
          "what": "The next earnings report: churn in the first quarter of the new prices"
        }
      ],
      "to_buy": "A price at or below $198, or churn that stays flat under the new prices.",
      "proved_wrong": "Revenue falls year on year in two quarters in a row."
    },
    "valuation": {
      "title": "The guidance and the longer contracts lift the value from $247 to $283 a share.",
      "inputs": [
        {"name": "EPS of the next twelve months, the guidance midpoint", "figure": "$7.10"},
        {"name": "Yearly return investors require", "figure": "9.0%"}
      ],
      "bridge_note": "Most of the rise comes from the growth the longer contracts support.",
      "grid_note": "The price is below every value in the grid."
    },
    "price": {
      "title": "The price counts on slower growth than the value assumes.",
      "needs": "5.9%",
      "assumes": "9.0%",
      "growth_of": "earnings",
      "year": [
        {"label": "Range over the past year", "figure": "$196.40 to $268.10"},
        {"label": "Change over one year", "figure": "+12.4%"},
        {"label": "Drop from the last peak", "figure": "−12.5%"}
      ]
    },
    "risks": {
      "title": "Churn under the new prices is the risk that decides the view.",
      "risks": [
        {
          "head": "Churn under the new prices",
          "text": "Customers may leave under the new prices, and one quarter is too short to judge it."
        },
        {
          "head": "A recession",
          "text": "Small firms cut software spending first when the economy turns."
        }
      ],
      "criteria": [
        {
          "id": 23,
          "event": "Multi-year contracts fall below 30% of new bookings",
          "latest": "41%",
          "latest_label": "Q4 of fiscal 2026"
        }
      ]
    }
  },
  "cites": []
}
```
