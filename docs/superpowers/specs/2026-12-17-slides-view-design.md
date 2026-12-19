# The Slides view of a report: design

Status: written 2026-12-17 from the founder's brainstorm of that day, quoted in the decision log.
The founder decided that Fairband gains the presentation form of a report that his other
repository, `fairband-video`, draws; that an agent writes its text and the server draws it
(way A of section 7); and, on a mockup of thirteen and then fourteen slides, the points of
section 3. He said of the last mockup "for now all looks good". Every other choice below is
Claude's, marked *my call* where it is more than a reading of those decisions, and can be
overturned as any other. The founder approved this design on 2026-12-17. Part 1 was built on the
branch `worktree-slides-view` (2026-12-17 and 2026-12-18) from the plan
`docs/superpowers/plans/2026-12-17-slides-view.md` and accepted (section 19). On the founder's
word of 2026-12-18 it is merged to main and live: the service restarted that day and took
migration 016. Sections 10 and 11 say what the build decided,
and the decision log's entry of 2026-12-18 lists its rulings, for the founder to overturn.

No valuation moves. Nothing here touches the engine, the classifier, the universe rule or a
policy value, so the method version and the policy do not change. A report, its twelve sections,
`report_submit` and the Markdown export stay as they are. The schema gains one table (016). The
server gains one check, two routes and two MCP tools. The Research tab gains one view. The
design system's bar chart gains two options. The playbook gains one step. No vendor call is
added in part 1.

## 1. What this is

A full report is twelve sections of prose, each number a cite. It is complete and it is long.
The founder's repository `fairband-video` turns a report into fifteen slides for a video, and he
finds that form "very easy to follow and understand and is to the point as opposed to the
research page". That repository reads Fairband over HTTP, drafts the slides by rules and leaves
the rewriting of the draft to an agent. A comparison of its drafts with its final slides shows
where the quality comes from: on the one company whose slides were not rewritten the two agree
in 247 of 250 strings, and on three that were rewritten in 91 to 141 of about 260. The part the
founder likes is the rewrite.

After this work each report has a second form, in Fairband itself. The agent that wrote the
report writes short text into fixed fields: a title a slide, three reasons, five claims. The
server checks every number of those fields against the report and draws a fixed set of slides in
Fairband's own design system, with the charts and the tables it holds on file.

```
[ Report | Slides | Records ]   HOLD  full report  revision 2  22 Nov 2026  ◆ Agent …      [Full window] [Save as PDF]

SLIDES                       ┌──────────────────────────────────────────────────────────────────────────┐
 The call               1    │ 05  THE LAST QUARTER                                                     │
 The business           2    │ Revenue beat the analysts' average, and adjusted EPS beat it by more.    │
 Moat and phase         3    │                                                                          │
 Financial record       4    │ Revenue and operating margin  by fiscal quarter   EPS, reported          │
▌The last quarter       5    │ ▪ REVENUE  ━ OPERATING MARGIN                                            │
 Outlook and reaction   6    │   ▂ █ ▂ ▂ ▃ █ ▃ ▃   (a figure on each bar,     ▁ █ ▁ ▁ ▂ █ ▁ ▂           │
 Management's claims    7    │    a figure on each point of the line)                                   │
 The bull case          8    │ ▓ THE QUARTER AGAINST EXPECTATIONS ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ │
 The bear case          9    │              THE QUARTER  A YEAR BEFORE  CHANGE  ANALYSTS' AVERAGE  SURPRISE │
 The thesis            10    │ Revenue      …            …              +…%     …                  +…%  │
 Valuation             11    │ EPS, adjusted …           …              +…%     …                  +…%  │
 Price against value   12    │                                                                          │
 Risks and kill …      13    │ SYM  Company · report of 22 Nov 2026 · model                    5 / 13   │
                             └──────────────────────────────────────────────────────────────────────────┘
                              [Previous] [Next]  5 / 13
```

## 2. Goals

1. A reader takes a report's call, its reasons and its figures from about a dozen slides, in the
   order of an investor's questions: what is the call, what is the business, is it protected,
   what do the figures show, what happened last quarter, what are the two cases, what is the
   thesis, what is it worth, what would prove it wrong.
2. Each slide's title is a statement, not a topic: it says what the slide shows.
3. Every number on a slide is a number of the report or of a record on file. No slide holds a
   figure that Fairband cannot trace.
4. The look is the same for every company: one frame, one set of slides, one style.
5. A new report gets its slides with no extra request.
6. The slides print one a page, so the browser's Save as PDF gives a deck.

## 3. The founder's decisions

Each is his word of 2026-12-17 on the mockup (section 18); the decision log quotes him.

1. **The form.** The presentation form of the video repository comes into Fairband as a version
   of the research report.
2. **Way A.** The agent writes the text into fixed fields; the server draws the slides, fills
   the charts and the tables from stored data and checks every figure.
3. **The quarter by segment is an important slide**: the quarter's revenue by segment, with the
   growth of each line and whether that growth rose or fell (part 2, section 8).
4. **No ".0" on a round figure.** 9%, not 9.0%.
5. **The forward P/E at the fair value** stands on the slides: the value a share over the
   earnings a share of the next twelve months.
6. **Heads stand apart from text.** A section's head and a category's head are told from normal
   text at a glance, the same way on every slide, and the texts have room between them.
7. **One colour language on every slide**: one colour for a rise or a point for, another for a
   fall or a point against.
8. **No figures in a row in one line.** A name and its figure take a line.
9. **The thesis slide ties each judgment to the figure it puts in the model**, as the video's
   thesis slide does, and its title carries the thesis statement, as the bull and the bear
   titles carry theirs.
10. **The operating margin is a line on the revenue chart**, as the video draws it, by year and
    by quarter.
11. **The last-quarter slide has the quarterly charts**: revenue with the margin, and EPS.
12. **A chart carries no comparison that it does not draw.** A row of each quarter's gap to the
    analysts' average under the revenue chart was questioned twice and removed.

## 4. Non-goals

- A video, narration, a voice or motion. The slides stand still.
- A PDF or a PowerPoint file made by the server. The browser prints the page.
- A change to the report: its sections, its check, its export and `docs/method.md` 16.1 to 16.9
  stay.
- Slides for the reports on file without a request. A report gets slides when an agent writes
  them (section 15).
- A new mode of work item. A request for the slides of a report on file is made to an agent in
  words; the Inbox and the Request research menu do not change. *My call*; an Inbox mode is a
  backlog item.
- Editing a slide on the page.
- The stance and the levels hidden, as the video hides them for a public audience. Fairband's
  page shows them, as the report does.
- The segments by quarter on the Financials tab (B-236). Part 2 stores what that item needs and
  does not draw it there.

## 5. Anti-goals

- A slide with a number that the report does not hold and no record holds.
- A slide whose text an agent may lay out freely: a second design system grows from that.
- A deck that differs in form from company to company.
- A field so long that a slide overflows its frame, or type made smaller to fit it.
- Text that repeats the report's paragraphs. A slide's text is a rewrite, short and plain.
- A chart with a second measure anywhere but the one case of section 14.
- A comparison of two figures on two bases, such as a reported EPS against an analysts' average
  on the company's adjusted basis.

## 6. Constraints

- The brand book holds: neutral by default; `caution` and `critical` for aging and expired
  alone; sentence case; numbers in mono; borders, not shadows; no icons, a word beside a colour;
  no motion on this view. Its rule of one measure per chart gains one exception (section 14).
- Colour: the tokens `--move-up` and `--move-down`, which the Portfolio page uses for a gain and
  a loss (the founder, 2026-12-09), mean on a slide a rise or a point for, and a fall or a point
  against. A figure with neither is ink or `--ink-muted`.
- `docs/method.md` 16: an agent's arithmetic goes through `derive`; a number an agent writes is
  a stored value. The slides keep that rule with a lighter form of the check (section 11).
- Never commit vendor data: the tests' decks are synthetic, and the mockup's fields file, which
  holds a report on file, stays out of the repository (section 18).
- The page stays plain JavaScript on the vendored React and the design system's bundle. The
  bundle is edited in place, each change marked `fairband:` (B-40, B-221).
- The view writes nothing and computes no figure of its own: the server's read gives each figure
  the page draws.

## 7. Approaches

Three ways to produce the slides were weighed.

- **A, the agent writes the text and the server draws the slides** (chosen by the founder). The
  agent fills fixed fields. The server holds the layout, the charts, the tables and the check.
  The text is the agent's rewrite, which is the part the founder likes, and every company's deck
  has one look. The cost: a new write, a schema of fields with limits, and a step of the
  playbook; a report on file has no slides until an agent writes them.
- **B, the server builds everything by rules.** No agent, and every report on file gets slides
  at once. The video repository's draft is this way, in about 8,900 lines, with branches for
  single companies; where its slides read well an agent or a person rewrote them. The text would
  be the weak part.
- **C, the agent writes the whole page.** The most freedom. The look would differ from report to
  report and the server could not check the numbers.

Within A, three further choices, each *my call*.

**Where the fields are written.** A tool of their own, `slides_submit`, after the report is
published (chosen); or new arguments of `report_submit`. The Research tab's design of 2026-11-17
named the second "way C" and the founder left it out. A tool of its own leaves `report_submit`,
its check and the export untouched, lets a report on file get slides, and keeps a refused deck
from holding a report back.

**How a number in a field is checked.** A field is plain text, and each number in it must be a
valid cite of a reference that the report already cites (chosen, section 11); or a field is a
list of parts with a cite object a number, as a report's section is. The second repeats for
about a hundred small fields the references the agent wrote once, and catches no slip that the
first lets through: the slip in view is a number that is not the report's.

**Where the segments by quarter come from** (part 2). Fairband stores none (B-236). The video
repository reads them from the filings' sheets by rules on the sheets' titles and the rows'
labels. Its ten runs on file show the result: six clean, three with regions mixed into the
product lines, one with regions alone and one empty. Three ways: port those rules (cheap for the
agent, wrong for about four companies in ten, and no one can correct it); have the agent cite
every cell (right, and about fifty cites and derivations a deck); or have the agent name the
sheet and the rows once and the server read the cells of each quarter's filing and do the
arithmetic (chosen, outlined in section 8). The third needs a design of its own.

## 8. The parts and the order of the work

The work is two parts, each with a plan of its own.

**Part 1, this design in full: the deck of thirteen slides.** The fields and their check, the
table, the two tools, the read, the view, the chart's two options, the playbook's step, the
documents. Slide numbers in this design are part 1's.

**Part 2: the quarter by segment**, the slide of decision 3, drawn after The last quarter, which
makes the deck fourteen. It waits for a short design of its own, written after part 1 is live,
because three things are not known today: the form of the agent's "map" (the sheet and the row
labels of a company's segment lines, their display names and their groups), how the server finds
a quarter's column and a fourth quarter's figure in a filing's sheets (the video repository
takes the year less nine months), and what a company that files no quarterly sheets gets. What
is decided now, so part 1 does not block it:

- The agent names the lines; the server reads the figures and computes the growth, its change in
  points and the word. The agent cites no cell.
- The word of a line: Declining where its growth is below zero; Decelerating where the growth
  fell 1.5 points or more from the quarter before; Accelerating where it rose 1.5 points or more
  and is 5% or more; else Steady. This is the video repository's rule, with Steady for its
  "Stabilizing".
- A line whose content changed between two quarters shows "Line changed" and no change in
  points: the agent marks it. In the mockup's company one line lost a business to a line of its
  own, and its growth read as a false acceleration of 5.5 points.
- The map names its lines as The business slide names them where they are the same lines.
- A deck with no map has no such slide: the fields document of part 1 reserves the key
  `segments` and refuses it until part 2.

Until part 2 the claims slide and the bull and bear slides carry the segments' figures that the
report cites, as its text does.

Part 2 is designed in `2026-12-19-slides-segments-design.md` and built.

## 9. The slides

Thirteen slides in a fixed order. A slide is a title and a body in a frame of 1200 × 675 px. The
table gives what each body holds and where it comes from: **F** a field the agent writes
(section 10), **R** a record or a series on file, read as the Research tab reads it today, **S**
a figure the server computes from records for the slide.

| # | Slide | The body |
|---|---|---|
| 1 | The call | F: the thesis in two or three sentences; three reasons for; three main risks; one sentence of what the price needs. R: the stance, the reviewed value and its basis, the meter with the levels of the report's call (`research_page.report_call`), the price and the three dates. S: the price over the value; the forward P/E at the value and at the price. |
| 2 | The business | F: the revenue of a period, the last fiscal year or the quarter where the report splits a quarter alone, by product line in one to three groups, each group with its revenue, each line with its revenue, its growth on the same period a year before where the report gives one (a dash where not) and one sentence of what drives it; up to three facts; a note. S: each group's and each line's share of the period's total, as a strip and a column. The growth's column reads "Year on year", true of a year and of a quarter. |
| 3 | Moat and phase | F: the five sources of a moat, each with a strength of 1 to 3 and a sentence; the decision on the rating; up to three figures the rating sets in the value; a sentence on the phase. R: the report's moat class and phase. |
| 4 | Financial record | R: by fiscal year, revenue as bars with the operating margin as a line (section 14), free cash flow as bars, the ROIC against the hurdle rate; six figures of the last fiscal year: free cash flow over net income, stock pay over revenue, net debt over EBITDA, interest coverage, Altman Z″, Piotroski F. F: the title alone. |
| 5 | The last quarter | R: by quarter, up to eight, revenue as bars with the operating margin as a line, and reported EPS as bars. F: the period in words; the table of the quarter against expectations, two to five rows. |
| 6 | Outlook and reaction | F: management's outlook in one or two groups of rows; one sentence of what the outlook feeds in the value; the price's change on the next trading day and one sentence on it, where the report gives one; up to three points for and three against. |
| 7 | Management's claims | F: management's frame in its own words; one to five claims, each with the report's position (Accepted, Held open or Rejected), what the figures show, the test and the strength of the evidence. |
| 8 | The bull case | F: two to four points, each a head, a sentence or two and up to two proof figures. |
| 9 | The bear case | F: two to five points, the same form. |
| 10 | The thesis | F: two to five rows, each a judgment, what the model takes from it, and the figure in the model with its label; up to two dated events the view waits for; what would lead to a buy, where the stance is not already buy; what would prove the thesis wrong. |
| 11 | Valuation | R: the bridge from the mechanical value to the reviewed value; the sensitivity grid the report cites. S: the forward P/E at the value, at the two ends of the fair band and at the price. F: two to five inputs of the value by name and figure; a note on the bridge; a note on the grid; up to two values at another moat rating. |
| 12 | Price against value | R: the price against the band by quarter; the trailing P/E against its ten-year average. S: a table, each row at the price and at the value: a share, the forward P/E, the trailing P/E. F: a fourth row of that table, the yearly growth the price needs against the growth the value assumes, of earnings or, on a company the report values on revenue, of revenue, two figures of the report; up to five name and figure pairs of the past year. |
| 13 | Risks and kill criteria | F: two to four main risks, each a head and a sentence; for a kill criterion, a short form of its event and its latest reading. R: the report's kill criteria, those it recorded or cites and the company's others in force at its time: the text, the line and the state. |

Rules that hold on every slide:

- **The title is the statement.** The bull, the bear and the thesis titles open with "The bull
  case:", "The bear case:" and "The thesis:".
- **A head is a band**: capitals on `--surface-sunken`, the width of its block. A table's group
  row is the same band, with the group's own figures at its right.
- **A figure the row is about is heavier**; a figure it is compared with is `--ink-muted`.
- **A signed change, a direction word, a point for or against** takes the colours of section 6,
  always with its sign or its word.
- **A round figure shows no ".0"** (decision 4): a figure whose decimals are all zeros is
  printed without them, 9.0% as 9% and $291.00 as $291, in the fields' text and in the server's
  figures alike. A figure with any other decimal keeps what it has: $12.50 and 1.20x stay. A
  range's two ends lose their zero decimals only where neither end has another, and otherwise
  both keep what they have, so $12.00 to $12.50 stays whole and never reads $12 to $12.50.
- **A figure of a field has the report's source in its hover**: the footnote of each reference
  it matched. No footnote mark stands on a slide.
- **A part with nothing to show is left out**, and its neighbours take its room: a chart with no
  series (a company whose P/E history nobody opened, B-266), the meter and the bridge of a
  report on a refused snapshot, the grid of a report that cites none. A slide whose fields the
  document leaves out (section 10) is left out and the numbers close up.
- **A chart stops at the report's data date**: a period that ended after it is not drawn, so a
  deck's charts agree with its titles when a later quarter is on file. *My call.*
- **Words for a period come from the stored periods**, as on the Financials tab: a company that
  reports twice a year has half-years where this design says quarters.
- **A company in another currency, or an ADR**: the value, the levels and the price are in US
  dollars and the statements' figures in the reporting currency, as on the Research tab today.
  Each slide's foot carries the tab's own line of what the figures are in
  (`FairbandPage.currencyLine`), so a printed deck states it, and a chart of money names its
  currency in its head. A field writes such an amount as the report does: the currency's code
  before the number and no `$`.

## 10. The fields

One JSON document a report, `fields`, of the version `fairband-slides/1`. A key a slide; a slide
has its `title` and the fields below. Limits are in characters and come from the mockup, where
each fits its place at the longest; the builder tunes a limit that the worst-case deck of
section 16 shows to be wrong. "Figure" is a field that holds one number as a report's cite
writes one and nothing else: its sign, `$` or a currency's code, the number, a scale word, and
`%`, `x`, "percentage points" or "years" (the report check's own reading, `check.py` `_CITE`,
with "points" read as "percentage points"). "Range" holds two figures joined by " to ", the
unit on each or on the second alone.

| Key | Fields |
|---|---|
| every slide | `title` ≤ 125, one or two sentences |
| `call` | `thesis` ≤ 320; `reasons_for` 3 × ≤ 110; `main_risks` 3 × ≤ 110; `needs` ≤ 150, optional |
| `business` | `period` ≤ 20, a fiscal year, or the quarter where the report splits a quarter alone; `total` figure; `groups` 1 to 3, each `name` ≤ 30, `revenue` figure, `line` ≤ 60 optional and `items` 1 to 4 (7 in all at most), each `name` ≤ 32, `revenue` figure, `growth` figure optional, over the period against the same period a year before, `driver` ≤ 85; `facts` 0 to 3, each `figure`, `label` ≤ 75; `note` optional: `name` ≤ 20, `text` ≤ 145; 13 rows at most, a group counting 2, a line 1, the note 1 and the facts 2 |
| `moat` | `sources`, the five keys `brand`, `switching_costs`, `network_effect`, `cost_advantages` and `efficient_scale` (the report template's five sources), each `strength` 1, 2 or 3 and `text` ≤ 150, drawn the strongest first and equal ones in that order; `decision` ≤ 220; `sets` 0 to 3, each `figure`, `label` ≤ 30; `phase` ≤ 180 |
| `financials` | the title alone |
| `quarter` | `period` ≤ 70; `rows` 2 to 5, each `name` ≤ 20, `now` figure, `before` figure, `change` figure optional, and `estimate` and `surprise`, two figures given together or not at all |
| `outlook` | `groups` 1 or 2, each `name` ≤ 32 and `rows` 1 to 4 (6 in all at most), each `name` ≤ 24, the measure with its basis, `range` or figure, the outlook now, `step` one of Raised, Held, Cut, First given, against the earlier outlook, `before` range or figure ≤ 24 optional, the earlier outlook of the same measure for the same period, given on no row First given, `against` figure in percent or in percentage points optional, the gap of the outlook, its midpoint for a range, to the analysts' average; `feeds` ≤ 130 optional; `move` figure and `move_note` ≤ 100, given together or not at all; `positives` 0 to 3 × ≤ 40; `negatives` 0 to 3 × ≤ 40 |
| `claims` | `frame` ≤ 130, optional; `rows` 1 to 5, each `position` one of Accepted, Held open, Rejected, `strength` 1, 2 or 3 (drawn as Possible, Plausible, Probable), `claim` ≤ 80, `shows` ≤ 95, `test` ≤ 80 |
| `bull` | `points` 2 to 4, each `head` ≤ 50, `text` ≤ 175, `proof` 0 to 2, each `figure` or range, `label` ≤ 40 |
| `bear` | `points` 2 to 5, the same form |
| `thesis` | `model` 2 to 5, each `judgment` ≤ 45, `takes` ≤ 115, `figure`, `label` ≤ 65; `waits` 0 to 2, each `date` (a day or a month) and `what` ≤ 80; `to_buy` ≤ 90 optional; `proved_wrong` ≤ 90 |
| `valuation` | `inputs` 2 to 5, each `name` ≤ 52, `figure`, and no more than the room the bridge leaves: 5 under a bridge of up to four changes, 4 under five to eight, 3 under nine to twelve, 2 from thirteen on; `bridge_note` ≤ 85 optional; `grid_note` ≤ 70 optional; `moats` 0 to 2, each `figure`, `label` ≤ 30 |
| `price` | `needs` and `assumes`, two figures given together or not at all; `growth_of` optional, `earnings` (where left out) or `revenue`, given with them alone, the row's name "Earnings growth" or "Revenue growth"; `year` 0 to 5, each `label` ≤ 40, `figure` or range |
| `risks` | `risks` 2 to 4, each `head` ≤ 32, `text` ≤ 125; `criteria` 0 to 6, each `id` of a kill criterion of this report (below), `event` ≤ 85 optional, required where the criterion's own text runs past 85, `latest` figure optional, `latest_label` ≤ 24 optional |
| `segments` | reserved for part 2; refused |

The limits of slides 1 to 6 and The business slide's 13 rows are the build's measure (Task 9,
2026-12-18): each body fits its room under a two-line title, at 1366 and 1920px wide and with 8px
to spare, with every field at its limit and every count at its most, The business slide at the
tallest composition its rows allow (two groups of 4 and 3 lines and the facts); one row more
does not fit. The limits of slides 7 to 13 are the same measure (Task 10), with the grid at its
five by five and six kill criteria: the risks slide holds six rows of them. The report's kill
criteria, for its slides, are those it recorded or cites as `kill:<id>` and the company's others
recorded at or before it and not retired at or before it, each in its state today, the oldest
first (`slides_page.slide_criteria`, the read's and the check's one set); the Research tab's cards
keep the report's own. The slide shows every kill criterion of the report up to six; a report with
more names in `criteria` the ones the slide shows, and a document that names none for it is a
finding of form at `risks.criteria`. A row
holds 85 characters of a criterion, its `event` where the document gives one, else its own text:
a criterion the slide shows, all the report's up to six and the ones `criteria` names beyond,
whose own text runs past 85 and that has no `event` is a finding of form, at its entry in
`criteria` where it is named there and at `risks.criteria` where it is not. The valuation slide
walks a bridge of one change whose label has 20 characters or fewer in three steps, as the
mockup, its words "one change: " and the label; the label stays on one line with values of nine
characters and a change of ten, the steps 16px either side of their hairlines. Every other bridge,
of none, of one change with a longer label (today "one-time item in the NTM consensus" alone) or
of two or more, takes the compact form: a line of the mechanical value and the reviewed value,
each figure with its words beside it, and under it the changes, two columns across the left
column, down the first and then the second, each its signed figure and its label on one line, no
label cut or wrapped; a label's column is at least as wide as its longest label. The compact form
keeps 14px above a band of the left column and 10px under it. The list takes the room of inputs by
its rows, half the changes rounded up: by the same measure (the second round on Task 10's
concerns), with every field at its limit, the bridge note, one label of 34 characters, the others
of 20, changes of ten characters and values of nine, the slide holds 5 inputs under up to two rows
(four changes), 4 under three or four rows (eight), 3 under five or six (twelve) and 2 under seven
or eight (sixteen); from nine rows, seventeen changes, even 2 run past the room. More inputs than
the bridge leaves room for is a finding of form at `valuation.inputs` ("the report's bridge has 5
changes and the slide has room for 4 inputs").

`outlook` and `claims` may be left out, for a company that gives no outlook, or one in words
alone, and a call with no claims table; their slides are then left out. Without `move` and
`move_note` the outlook leaves out "The price on the next trading day" and the points take its
place; a row with `before` shows "was" and the earlier outlook after its step; with no `against`
on any row the outlook's table leaves out its column "Against the analysts' average"; without
`to_buy` the thesis leaves out its row "To buy"; a line with no `growth` shows a dash. Every other
key is required, also for a valuation review, whose agent starts from the fields of the full
report's deck (section 15). A key the table does not name is refused.

The writing rules, which the playbook states and no check enforces but the one on a figure, which
the number check of section 11 holds: plain words; a sentence a thought; the same name for a
thing on every slide; a figure as the report cites it or rounded further, never changed; a
comparison on one basis (an estimate on the company's adjusted basis stands beside the adjusted
result, not the reported one); nothing that only repeats another slide.

## 11. The write and its check

`POST /api/reports/{id}/slides` with `{fields, cites?}`, and the tool `slides_submit(report_id,
fields, cites?)`, a write that needs `identify` first, as `kill_criterion_add` does.

**What a number may be.** The check finds the quantities of every text field by the report's own
rule (`reports/check.py`, `quantities`: not a year, a date or a one-digit integer), a `+` written
directly before a quantity read as its sign, as a figure field's is, where the `+` follows no
letter, digit, point, comma, slash or currency sign ("grew +0.7%", not "R&D+12.5%" or "3+6.25%"),
and takes each figure and range field whole. A quantity passes when one of these holds:

1. **It is a figure the report published, or a coarser rounding of one.** The report's sections
   hold each cite as text with its reference. The quantity passes against a cite of the same
   unit when the cite's number, rounded to the decimals and the scale word the quantity is
   written in, equals it: `9%` against the report's `9.0%`, `$120` against `$120.40`, `$18.4
   billion` against `$18,448 million`. A finer figure than the report's does not pass. No
   reference is read again: a report is a record, while a stored estimate, a trailing figure or
   a ratio's history moves after it, so a deck written a month later would be refused on the
   report's own numbers. For a valuation review the cites of the full report it reuses count as
   well. This comparison is new code: the report's test (`rounded_equal`) holds each unit to its
   own decimals, a percent to one and a price to cents, and has no coarser form.
2. **It is one of the document's own `cites`**, a list of `{cite, ref, period?}`, each checked by
   the report's cite check as it is (`_cite_failure`), then matched as in 1. This is the room
   for a figure the report does not hold, such as one more `derived:` figure. That check accepts
   a reference only on the company's latest snapshot and its current review, so `cites` serve a
   deck written at the end of the run that wrote the report, the usual case. Where the report's
   snapshot is no longer the company's latest, a document with `cites` is refused with one
   sentence, and the deck rests on the report's figures and the server's alone. *My call*: the
   other way, a check that reads the store as of the report's day, is a second resolver.
3. **It is a figure the server itself writes on this deck outside a chart**, at the rounding the
   slide shows or a coarser one: the value, a level, the price, a multiple, a share, the price
   over the value and its gap in percent, a cell of the grid (the R and S figures of section 9
   that stand as text). So a title may say that the value is so many times the earnings of the
   next twelve months.

A figure written with a sign, `+` or a minus, must have the sign of the figure it stands on:
`+0.7%` does not stand on the report's `−0.7%`. A figure written with no sign is compared by its
size, where the words carry the direction: "cut by 0.7%" stands on `−0.7%`. *My call*: the check
guards the number; it cannot read the sentence.

**The other checks.** The report exists. The document's keys, counts, limits and words are those
of section 10. A `risks.criteria` id is a kill criterion of this report, of the set of section
10. A `waits.date` is a date. On The business slide `total`, each group's `revenue` and each
line's `revenue` are amounts of one currency that the server can read, for the shares; no sum is
checked, since a slide may leave small lines out. An outlook row whose `step` is First given gives
no `before`, its `before` holds 24 characters as a text holds its limit, and a row's `against` is
in percent or in percentage points.

**The answers.** 404 for an unknown report. 400 with one sentence for a document that is not of
the version or holds an unknown key. 422 with `{findings: [{where, what, detail}]}` for every
other failure, all of them in one answer, `where` the field's path (`bull.points[2].text`), as
`report_submit` answers a failed number check; the ledger gets a row "rejected: n findings" and
nothing is stored. On success `{id, reportId, createdAt}`.

**The table.** Migration `016_slides.sql`: `report_slides` with the report's id, the version,
the fields and the cites as JSON, each cite with the source sentence the check resolved, the
writer (principal, actor, client) and the time. A second
submit for a report adds a row and the newest row is the deck; the ledger has a row a submit.
Nothing is deleted.

## 12. The read

`GET /api/reports/{id}/slides` answers the deck, and the tool `slides(report_id)` passes it on,
so an agent can read a deck back and start a review's deck from the full report's:

- the report's line (symbol, mode, revision, time, writer), the deck's writer and time;
- the slides in order, each with its key, its name, its fields and its R and S parts as figures
  ready to draw: the page formats nothing but a figure's trailing zeros;
- for each figure of a field, the footnotes it matched (section 9): the match of section 11
  made again at the read against the report's cites, whose list of references the Report view
  generates at each read today (`render.references`), and against the deck's stored `cites`; a
  figure takes the first cite by five steps, each breaking the ties of the one before: its own
  unit word, percentage points or percent; its own rounding before one it rounds; the deck's own
  cite before the report's; its own sign, or none where it has none; then the report's order.

A report with no deck answers 404 with a body the page tells from an unknown report. The read
uses the stored records and the series the Research tab reads today (the financial tables, the
quarters, the price, band and multiples histories, the sensitivity grid) and makes no vendor
call. `GET /api/companies/{symbol}/page/research` gains, on each revision of its `reports` list,
whether it has a deck; the view reads the deck when it opens.

The forward P/E at the price is the report's snapshot's own, `intermediates/multiples/pe_forward`:
the price over the analysts' earnings a share for the next twelve months, with no charge for
stock pay, the figure the Screen shows (the founder, 2026-11-24). The forward P/E at the value
(decision 5), and at each end of the fair band, is that figure times the level over the
snapshot's price, so every forward P/E of a deck has one denominator. The trailing P/E is
`intermediates/multiples/pe_reported`, and at the value the same product. A snapshot with no
such multiple (a Mature Stable, a Decline or a Start-up row has no forward P/E; a loss has no
trailing one) gives none, and its row or figure is left out, as the Screen's Forward P/E
column, which reads the same stored figure (`web/rows.py`, `peForward`), is empty on those
rows. *My call*: the slides state no multiple that the Screen does not; a forward P/E for those
routes is a change of the engine's multiples, not of this view.

## 13. The view

The Research tab's bar offers three views: Report, Slides, Records. Slides is the tab's state, as
Records is, not a route.

- **The frame.** A slide is 1200 × 675 CSS px, drawn at that size and scaled as a whole to the
  panel's width, so a slide's lines break the same at every width. Under it: Previous, Next and
  "5 / 13". The left and right arrow keys move a slide.
- **The list** at the left, in the place of the Report view's section list: the slides' names
  and numbers, the current one marked.
- **All slides.** A switch between one slide and all of them, one under the other.
- **Full window.** The frame alone on the screen, as large as it fits, the arrow keys still
  moving; Esc leaves.
- **Save as PDF.** The browser's print. Print draws every slide, one a page, on a page of the
  frame's proportion, in the theme on screen with its grounds, and nothing else of the page: a
  named page for the slides, so the Report view's print keeps its own page.
- **A report with no deck.** One sentence in the panel: the report has no slides, and an agent
  writes them with a report. No button.
- **Below 980 px** the list stands above the frame, as the tab's one column does today.
- The bar keeps the report's line in the Slides view, as the sketch of section 1 and the mockup
  show: the stance, the mode, the revision, the date, the writer and valid until. The reports
  on file, where a company has several, stand under the slides' names in the list at the left,
  as they stand under the Report view's sections. At the bar's right Full window and Save as
  PDF stand in the place of Footnote marks and Download .md, which are the Report view's. The
  currency line under the bar stays.

## 14. The chart

`HistoryBars` gains two options, each a `fairband:` patch of `bundle.js`, `bundle.css` and
`index.d.ts`, with the docs and the tests that the earlier patches (`by`, `inverse`) changed:

- **A figure on each bar**, where it prints one on the last bar that is no estimate today: a
  printed slide has no hover. With this option the chart draws no axis of values and no grid,
  since each bar states its value; the last bar's figure is heavier.
- **A second measure as a line over the bars**: a value a point, on a linear scale of its own
  with no axis, whose zero is the bars' baseline; each point carries its figure in a small box
  on the chart's ground; a legend of two names stands under the title. The line is `--chart-2`
  with a ring of the ground under it, so it reads over a bar. A point below zero, a quarter or
  a year at an operating loss, is drawn under the baseline: the bars' room shrinks to leave the
  line as much room below as its lowest point needs, at most two fifths of the plot, and the
  line's scale follows. *My call.*

The brand book's rule stays for every other chart: "One measure per chart. Never two y-scales on
one plot". The exception is the founder's decision 10 and is this one case: on a slide, the
operating margin over the revenue bars. It is written into `CLAUDE.md`'s brand book paragraph
with his date, as the earlier exceptions are. The archive in `docs/design-system/` is an export
of the artifact and is not edited; the vendored copy holds no documents. So the two options and
the exception's words for the artifact's `charts.md` and `HistoryBars.md` join B-221 and B-40.
The two harms the rule names are met as far as one chart can: no second axis invites a reading
of the line against the bars' scale, and the two scales have their zero on one baseline.

## 15. The playbook

`playbook/fairband-research/SKILL.md` gains a step between The report and Complete the work
item, "The slides", with `slides_submit` and `slides` in `tools.md` and a reference file of the
fields, their limits and one example document that passes the check.

- After `report_submit` answers the report's id, the agent writes the fields from the report it
  has just written and sends them. A refusal lists every finding; the agent corrects and sends
  again. A deck that still fails after a second correction is left: the report stands without
  slides and the agent says so in its last message.
- A valuation review reads the deck of the full report it reuses (`slides`), keeps the fields
  that still hold and rewrites the rest.
- Asked in words for the slides of a report on file, the agent reads the report (`report`) and
  does this step alone.
- The step states the writing rules of section 10 and the three kinds of number that pass.

## 16. Tests the builder must write

- The check: each rule of sections 10 and 11 with a document that passes and one that fails,
  the finding's `where` and words; a figure rounded further passes, in each unit and across a
  scale word, and a finer or a changed one fails; a report's figure still passes after the
  store's value for its reference changed; a figure of the reused full report passes in a
  review's deck; `cites` checked as a report's, and refused for a report whose snapshot is no
  longer the latest; an amount in another currency.
- The store and the routes: a submit, a second submit, the newest wins; the answers of section
  11; the ledger rows; migration 016 on a store of schema 015.
- The read: each slide's R and S parts on a synthetic company; a part left out when its record
  is missing; a chart cut at the report's data date; the two forward P/Es on one denominator.
- The tools: `slides_submit` refused before `identify`; the two names in `TOOL_NAMES`, in
  `tools.md` and with every argument described, as the tests of the 62 tools assert today.
- The playbook: the new step among `STEPS`, and its example document passes the check.
- The bundle: the two options drawn in node (`tests/web/test_report_charts.py`), a line with a
  point below zero among them, and their patch text and types pinned (`tests/web/test_app.py`),
  as for `by` and `inverse`.
- The page: the view's switch, the list, a slide of each kind from a synthetic deck, the empty
  state, the print rule.
- A synthetic worst-case deck, every field at its limit and every count at its most, for the
  look of section 19.

## 17. The documents

- `docs/method.md` 16 gains a subsection on the slides: what they are, the fields' check and its
  three kinds of number. The method version does not change.
- `CLAUDE.md`: the brand book paragraph gains the exception of section 14.
- `docs/agents.md` and `README.md`: the count of tools, 62 today, becomes 64, and the counts of
  their groups follow. `playbook/fairband-research/reference/tools.md` lists the two.
- `docs/backlog.md`: B-240 is met on the slides and stays open for the Report view; new items
  for part 2, for an Inbox mode that requests slides, and for the finding that a report's table
  of the quarter against expectations may set a reported EPS beside an adjusted estimate (found
  in the mockup's report; the playbook's template is the place to correct it).
- The Methodology page does not change.

## 18. Where the mockup differs

The mockup's sources are in `2026-12-17-slides-view-mockup/` beside this file; its README says
how to build it. Its fields file is not in the repository, since it holds a report on file.

- Its fields were written by hand from one report; the limits of section 10 are their lengths
  with a margin.
- Its own number check (`build.py` prints it) finds about fifteen figures of the fields that
  the report does not cite in that form: a group's revenue, a change in points, a grid's lowest
  cell, a level, a P/E, a figure without its sign. In the build each passes by rule 1 at
  another rounding or by rule 3, or the agent makes it with `derive` and names it in `cites`.
  Two of them, the trailing P/E at the value and the price's gap to the value, are Claude's
  arithmetic in the mockup and the server's in the build.
- It has fourteen slides: its seventh, The quarter by segment, is part 2. It reads that slide's
  figures from the video repository's stored bundle.
- It draws the bar chart with the line in its own script; the build patches `HistoryBars`.
- It finds a figure's source by the figure's text alone; the build uses the references that
  passed the check.
- It trims a figure's trailing zeros in the drawn page; the build trims where it formats.
- Its outlook slide and its quarter table hold the figures as text; so does the build.
- Its Full window button does nothing.
- Its keys are in camel case and some differ (`for`, `against`, `must`, `why`, `facts` of the
  price slide); section 10's names are the build's.
- Its outlook's rows held a `note` of free words after the step, the earlier outlook or the size
  of the change, and a signed percentage against the analysts' average. The build's row has no
  free words: `before`, the earlier outlook as a range or a figure of 24 characters at most,
  drawn after the step with "was", and `against` in percent or in percentage points (decision
  log, 2026-12-18).
- Its outlook slide's side column is 372px wide and its two columns stand 36px apart; the
  build's are 352px and 28px, the room "was" and an earlier outlook of 24 characters need on the
  step's line (decision log, 2026-12-18).

## 19. Acceptance

1. The full check of CLAUDE.md passes.
2. On a copy of the live store, served with `--no-schedule` on a spare port: an agent, by the
   playbook's step alone, writes the decks of three reports on file: a full report of a company
   with an outlook and a claims table, a valuation review, and a report on a refused snapshot.
   Each passes the check within two corrections. The readout records each refusal's findings.
   At least one of the three rests on a snapshot that is still its company's latest, so its
   deck may use `cites`; where the copy holds no such report, one research run on the copy
   writes one. One further deck is of a company that reports in another currency.
3. In the cached Chromium, in both themes, with the scrollbars shown, at 1366 and 1920 px wide:
   no slide of the three decks and none of the worst-case deck overflows its frame (a script
   measures each slide's body against its room, as the mockup's `look.mjs` does), and no script
   error.
4. Print: Save as PDF of one deck gives one slide a page, every page whole, in each theme.
5. On each of the three decks the slide's forward P/E at the price equals the snapshot's
   `pe_forward`, the figure the report cites, and the P/E at the value times the price equals
   the P/E at the price times the value.
6. The Report and Records views, the report's print and Download .md are as before.
7. The founder's own look at the three decks before the merge. The live service takes migration
   016 at its restart, on his word.

## 20. Left to the builder

- The files and their names, but the table's name, the routes' and the tools'.
- The read's JSON shape, within section 12.
- The classes, the spacing and the exact sizes of the frame's parts: the mockup is the model.
- How the frame scales (the mockup uses CSS `zoom`), the focus rules of the arrow keys, and the
  Full window mechanism.
- The exact words of each finding and of the empty state.
- The limits of section 10, where the worst-case deck shows one to be wrong.
- Which stored rows give the six figures of the Financial record slide; the mockup's `mock.js`
  names the ones it reads.
- Whether a slide's hover names one footnote or each that matched.

## Decision log

- 2026-12-17, the founder: "I want you to look at a sister repo called fairband-video, I like
  the presentation style version of the research reports, as they are very easy to follow and
  understand and is to the point as opposed to the research page. I am wondering if we can add
  this presentation style generation as a version of the research report. Also, I am wondering
  whether this should be deterministic or an agent skill to produce it."
- 2026-12-17, Claude compared the video repository's rule-built drafts with its final slides
  (section 1) and advised a mix: the agent writes short text into fixed fields, the server draws
  and checks. On "would the agent automatically generate the slides when researching, or should
  it be a seperate request?" Claude advised the last step of each research run, and a request
  for the reports on file alone. On PDF or page Claude advised the page, with the browser's
  print for a PDF.
- 2026-12-17, the founder: "while there are a lot of very good elements in the video repo, I am
  not a hundred percent happy with the design. Show a mock up on what the set of slides would be
  and how they would look like?" Claude built the mockup in Fairband's design system.
- 2026-12-17, the founder on version 1: "there is an important silde that you missed which shows
  the quarter result broken by segment and the acceleration / deceleration numbers etc. That is
  an important slide. Also, the numbers are all 3.0 and 9.0 etc. there is no need to show the .0
  if its a round number. This is causing space to be tight. Also, I think there is an estimated
  Forward PE based on the fair value, I don't see in the slide. Also the slide does not have
  enough space between text or even style distinction, in the segements slides, I could not
  distinguish segement catogory from a segment" (decisions 3 to 6).
- 2026-12-17, the founder on version 2: "I like the fixes, but please make it consistent across
  the slides. For some its hard to distiguish the text because you are using 1 bland style, the
  percentage colors you used in the fixed slides, use it for other slides where relevant.
  Dsitinguish category or section headlines from normal text. Please review all the slides and
  do apply improvements where relevant. Also on slide 12, look at where numbers are jumbled
  together. Also how does slide 12 relate to slide 11 if at all? Also slide 10, how does this
  translate to assumed numbers and figures that are plugged into the model? I think this was
  done in the fairband-video slides" (decisions 6 to 9). Claude made the valuation slide say how
  the value is built and the next slide set the price against it.
- 2026-12-17, the founder: "one issue with the thesis slide, you see how in the bull and bear
  cases you had the statement in the title? where is the thesis statement? should it not be in
  the title as well?" (decision 9).
- 2026-12-17, the founder: "the operating margins should be a line in the same revenue graph
  (similar to the way the fairband video portrays it). Also the quarterly consenses graphs are
  missing" (decisions 10 and 11). Claude told him that the line breaks the brand book's rule of
  one measure per chart and that the brand book needs the exception; he let it stand. The
  quarterly charts took the room of the outlook, which became a slide of its own.
- 2026-12-17, the founder on a row Claude had added under the revenue chart: "what does
  'Surprise' mean on slide 5? why is it in that place on the slide?" and then "your label
  suggests a comparison, there is no comparison in the chart". Claude removed the row
  (decision 12).
- 2026-12-17, the founder asked why The business slide lacks a line that the segment slide
  has. The two cover two periods and the company changed its lines between them; the slide
  gained a note. Claude's reading for part 2: the map names its lines as The business slide
  does.
- 2026-12-17, the founder: "ok I think for now all looks good". Claude laid out ways A, B and C
  and advised A. The founder: "yes".
- 2026-12-17, Claude's calls while writing this design, none put to the founder before it: a
  tool of its own for the fields; plain text with the check of section 11; the segment slide as
  part 2 by a map; no Inbox mode; the charts cut at the report's data date; print in the theme
  on screen; the limits of section 10.
- 2026-12-17, a builder's read of this design by a fresh agent asked six questions. Claude
  answered each from the code and from the founder's words: a slide's figure is checked against
  the report's published figures, not against the store's value of the day (section 11, 1);
  `cites` serve a report whose snapshot is still the latest (section 11, 2); the currency line
  on each slide's foot (section 9); no forward P/E where the Screen has none (section 12); a
  margin below zero under the baseline (section 14); ".0" alone is dropped, as he said, "if its
  a round number" (section 9).
- 2026-12-17, the founder on this design, with Claude's six calls listed for him: "approved".
- 2026-12-17, while writing the plan Claude corrected two sentences against the code: the page
  has no revision menu, so in the Slides view the reports on file stand in the list at the
  left (section 13); and the report check reads "percentage points", so a field's "points" is
  read as that (section 10).
- 2026-12-18, Claude's rulings during the build of part 1, none put to the founder yet, each his to
  overturn. The limits of section 10 were cut by measure: with every field at its limit under a
  two-line title, slides overflowed their room of 475px (the call's body measured 584px, the
  business's 730px). The rule: a title keeps 125 characters and two lines; each slide fits with 8px
  to spare at 1366 and 1920px wide in both themes; a text's limit is cut before a part that carries
  data; no type is made smaller. The business slide holds 13 rows, a group counting 2, a line 1,
  the note 1 and the facts 2. The risks slide holds six kill criteria, and a report with more names
  the ones it shows; a criterion shown whose own text runs past 85 characters needs an `event`,
  since 218 of the 451 criteria on file run past 85. The valuation slide's bridge has two forms,
  the mockup's walk for one change whose label has 20 characters or fewer and a compact form for
  every other bridge, and the inputs are capped by the bridge's count of changes: 5 under up to
  four changes, 4 under five to eight, 3 under nine to twelve and 2 from thirteen on, though from
  seventeen changes even 2 run past the room; of the 117 reports on file with a review, 53 have
  three changes or more, and the walk as first built held two. The form check holds the three title
  openings of section 9. A figure written with a sign must have the sign of the figure it stands on
  (section 11), since `+0.7%` for the report's `−0.7%` is a number the report does not hold. A
  round figure shows no ".0" on the design system's charts too, by their `tidy` option, and a bar's
  figure reads "8.7B" and "4B", while an EPS bar keeps its cents ("0.70").
- 2026-12-18, the acceptance's findings (section 19), from the first four decks two agents wrote
  on a copy of the founder's store, and Claude's rulings on them, each his to overturn. The risks
  slide shows the report's own kill criteria and the company's others recorded at or before the
  report and not retired at or before it, each in its state today, and the check takes the same
  set: on the copy 29 of the 123 reports lacked 2 to 9 such criteria, 10 of them have more than
  six under the rule and so name the six their slide shows, and a valuation review that records
  none showed no criterion at all. A number's footnote is a cite of the deck's own first, then a
  cite of the report at the number's own rounding, then one it rounds, since a whole percent took
  the cite of the half above it though one of the whole was on file; two facts of one value stay
  one footnote (B-412). The entry after the second send, below, replaced this order.
  A line's growth on The business slide is optional and shows a dash, since a report may hold a
  growth for none of its lines and an agent wrote a two-year figure to fill one. The price slide's
  growth row names its growth, earnings or revenue (`growth_of`), since a company valued on
  revenue sets revenue growth against the price. The outlook's move on the next trading day and
  its note, and the thesis's "To buy", are optional, since a report may give no move and a stance
  may already be buy.
- 2026-12-18, after the second send of the four decks, Claude's rulings on what it found, each the
  founder's to overturn. A number's footnote takes the order of section 12: a cite in the number's
  own unit word, then one at its own rounding, then the deck's own before the report's, then one
  signed as the number is, then the report's order. On the real decks, a change in percentage
  points took the footnote of a percent of the same number, and a signed change took that of an
  unsigned fact of the same digits. The number check stays as it is (B-416). The financial record
  draws the fiscal years that ended by the report's data date from the statements on file when the
  deck is read, since the store keeps no statements by snapshot; a year's figure completed or
  restated after the report can differ from the report's text, and the reference says so (B-417).
- 2026-12-18, after the final review, Claude's ruling, the founder's to overturn: a `+` in a
  field of words is the figure's sign where it is written directly before the figure and not
  after a letter, a digit, a point, a comma, a slash or a currency sign, as a minus is read, so
  "grew +0.7%" must have the sign of the figure it stands on, while a sum ("a + b"), "R&D+12.5%"
  and "10+ years" carry none; the page colours the figure and finds its footnote by the same
  reading.
- 2026-12-18, the founder, on the outlook slide of three of the acceptance's decks: "slide 6 for
  the first 3 presentations is a bit confusing espicially the management outlook section of the
  slide, what is it saying". On those decks, which agents wrote from the playbook alone, a row's
  free `note` stood after the step under the head "Against the earlier outlook", and the agents
  filled it with a label of the measure's basis, a remark on the period or the step said again,
  so the slide read "CUT Adjusted basis"; no row gave the earlier outlook, though each report held
  it, in a superseded guidance record or in two findings; and `against` was left out where the
  report gave the gap to the analysts' average as a percentage, so the column was dashes, while on
  another deck it held the analysts' average itself, an amount, under the head "Against the
  analysts' average". The cause: the reference named `note` and `against` with their limits and
  never said what they state, while the mockup he approved had the earlier outlook or the size of
  the change in the note and a signed percentage in `against`. Claude's ruling, the founder's to
  overturn: `note` leaves, and a row takes no free words, so a document that holds it is refused
  as any unknown key is; `before`, the earlier outlook of the same measure for the same period, a
  range or a figure, checked and footnoted as `range` is and given on no row First given, is drawn
  after the step word with "was"; `against` is a figure in percent or in percentage points, the
  gap of the outlook, its midpoint for a range, to the analysts' average, and a slide where no row
  gives one leaves out the column; a measure's basis stands in the row's name, and a remark on the
  period in the group's name or in `feeds`. `before` holds 24 characters, as a text holds its
  limit: the old note's 22 bounded the step's cell, and "was" with an earlier outlook of 24, such
  as `$2,280 to $2,320 million`, stands on the step's line on every row of the worst case once the
  side column gives 20px (352px for 372) and the gap between the columns 8px (28px for 36); a row's
  padding is the quarter slide's 6px, and a wrapped "was" starts flush with the step word. The
  version stays `fairband-slides/1`: the view is not merged and no live store holds a deck.
- 2026-12-18, the founder, on B-441: the page took the zero decimals off each figure alone, so a
  range whose one end is round read unevenly, `$12.00 to $12.50` as "$12 to $12.50". Claude
  recommended that a range keep the decimals of both its ends where either end needs them, and
  lose them on both only where neither end has another; the founder answered "ok proceed". The
  rule holds wherever the page draws a range: a figure or a range field drawn whole, and two
  figures of the server's drawn as a range, the call's "Close to the value" and the valuation's
  multiples and prices across the band. A single figure, a bar's figure and a table's cell keep
  decision 4 as it was, and the page adds no decimal. Claude's ruling, the founder's to overturn,
  on a field of words: two figures of one unit, on each end or on the second alone, joined by
  " to ", a currency's code before the second or not, are a range, as a range field's are; two
  figures with other words between them or of two units are two figures, so "grew 8.5% to
  $2.0 billion" keeps decision 4.

## Acceptance readout

Run on 18 Dec 2026 on the build's code after the acceptance's own corrections. The server ran from
the worktree with `--no-schedule` on port 8498, on a copy of the live store made by sqlite's
backup, which only reads the live file. The browser was the cached Chromium, with the scrollbars
shown and reduced motion. The decks, the agents' logs, the screenshots and the PDFs show real
companies and their figures, so they stay outside the repository, in the acceptance's own folder.

**1. The full check passes** on that code: ruff, ruff's format check, mypy, and the tests, 7,828
passed and 8 skipped.

**2. The decks.** Two agents on Opus 5.5 at xhigh wrote the decks by the playbook's step alone,
each through the copy's MCP server, in two rounds. Between the rounds the step, the reference and
the server were corrected on what the first round found.

| Deck | Company | Report | Kind | Stored sends | Corrections |
|---|---|---|---|---|---|
| 1 | Adobe (ADBE) | 119 | full report, with an outlook and a claims table | 2 | 0 |
| 2 | Adobe (ADBE) | 123 | valuation review of report 119, written on the copy | 2 | 0 |
| 3 | Hims & Hers Health (HIMS) | 108 | full report on a refused snapshot | 2 | 0 |
| 4 | SK hynix (SKHY) | 90 | full report of a company that reports in KRW, an ADR | 2 | 0 |

Every send was stored at once: eight in all, no correction. One more send was a probe, made after
deck 2 was stored. It named a criterion of the full report on the review's risks slide and was
refused, as the rule of that day said. That refusal is one of the first round's findings below.
Report 123 rested on the company's latest snapshot when its deck was sent, so it used the
document's own `cites`, and the check accepted them. The other three reports rest on older
snapshots, and their decks hold no `cites`, as the step says.

**The first round's findings**, each since settled in the reference, the step or the server
unless a backlog item is named:

- The risks slide drew only the criteria the report recorded itself. It now draws the company's
  criteria in force at the report's time. Before, a valuation review that records none drew no
  criterion.
- The business slide asked for a fiscal year and a growth on every line. A report may split only
  a quarter, or hold a growth of another period or none, so one writer put a two-year growth
  beside a year's revenue. The period may now be a quarter, and a line's growth covers the slide's
  period or is left out.
- The outlook required the price's move on the next trading day, which a report may not give. An
  outlook in words alone had no place. The move is now optional and may stand among the past
  year's figures, and an outlook in words alone has no slide.
- The price slide named its growth row earnings growth on a company valued on revenue. The deck
  now names which growth it is.
- "What would lead to a buy" was required on a report whose stance is already buy. It is now
  optional.
- A report with no mechanical value left the writer to guess at the bridge. The reference now
  says that no bridge is drawn.
- The writers could not tell whether `cites` was open, nor what "a snapshot the latest reprices"
  means. The reference and the tool's description now say how to tell.
- A number was footnoted to another fact of the same value, and a number stood on a figure at an
  exact half (B-412, B-413).
- A review's kept figure can pass on the full report's cites after the review has changed it. The
  step now asks the writer to check each one.
- The report's own check refuses an unsigned change that the slides' check takes by its size. The
  reference now says so.
- After `review_again`, an agent cannot read the review's intermediates (B-414).

**The second round's findings:**

- A change in percentage points was footnoted to a percent of the same number, and a signed
  change to an unsigned fact of the same digits. The footnote's order is now final (section 12,
  B-416). On the copy, the change in points and the signed quarterly changes now take the
  footnotes of the facts they are.
- The reference said "thirteen slides" where a deck holds up to thirteen. It read a triggered
  criterion as one the slide must show. It did not say where the read lists the whole set, what
  becomes of a bridge note with no bridge, or how many inputs fit then. Its footnote paragraph
  was hard to follow. It said the financial record draws the records the report rests on, which
  is not true of the statements (B-417). Each is corrected.
- Still open, with no item: a figure the report states as "more than" a number passes as that
  number, so its label must carry the "more than".

**3. The fit.** `accept.mjs` ran on the tests' synthetic worst case and on the four decks. The
worst case was answered in the browser in place of the read of report 121, which has no deck. The
script ran at 1366 and 1920 px wide, in both themes. It printed 287 checks, every one `PASS`, and a
line before and after them, with no script error and no request but a GET, in 78 seconds. Every
slide's body fits its room and every frame its width. A look at each slide of deck 1 in each theme,
and at the risks and valuation slides of all four, found nothing out of place. The empty parts were
left out as section 9 says: deck 1's outlook had no move, deck 2's thesis had no "To buy", deck 3
had no bridge and no forward P/E, and deck 4 had no outlook, so twelve slides. After the final
review's corrections, on code whose full check gave 7,838 passed and 8 skipped, the script ran
again on the same five: 287 checks, every one `PASS`, once The business slide's growth column was
headed "Year on year", since "Growth, year on year" pushed each of the worst case's drivers onto a
second line.

**4. Print.** Save as PDF gives one page a slide, each 1200 × 675, in each theme, for the worst
case and every deck.

**5. The multiples.** On decks 1, 2 and 4, the forward P/E at the price is the snapshot's
`pe_forward`, on the call, valuation and price slides alike. The P/E at the value times the price
equals the P/E at the price times the value, to twelve places. Deck 3's snapshot has no such
multiple, and its rows are left out.

**6. The other views are as before.** The page's tests of the Research tab, the report read and
the render pass. For one look, the same script opened deck 1's report twice, once with the
branch's page files and once with main's served in their place, against the same server. The
Download .md was byte for byte the same. The print's layout was the same to the pixel in both
themes, and so was its count of pages. On screen, the Report and Records views differ only where
the bar gains its Slides button.

**No vendor call.** A deck's read reads the store alone. Since the server's last start, the log
holds 24 deck reads, among them the four called on their own, the accept run's and the look at
the other views, and no vendor line and no write. The vendor lines before that came from the
Report view's charts, which read the price history and the statements through the vendor where
the copy's are stale, and from the writers' own research run.

**7. The founder's look** comes before the merge. Its first finding, on 18 Dec 2026, was the
outlook slide of decks 1 to 3: the table did not say how the outlook had changed, nor how it stood
against the analysts' average (the decision log, 2026-12-18). The founder also asked why deck 4 has no
such slide: its company gave no outlook in figures, and an outlook in words alone has no slide.

After the correction, one agent on Opus 5.5 at xhigh wrote the `outlook` of the three decks again
from the reference alone, through the copy's MCP server. The server stored every send and refused
none; the writer sent deck 2 a second time, for a footnote on another slide. Each row now gives
the earlier outlook where the report cites one, and the gap to the analysts' average where the
report gives one; on one row the earlier outlook is its midpoint alone, all the report cites
(B-439). The writer logged twelve doubts: six took a sentence in the reference (the step of a
narrowed range, the earlier midpoint alone, more records than rows, a gap of zero, a period already
reported, an outlook of one side), four went to the backlog (B-438 to B-440) and two needed no
change.

A review then found that the earlier outlook, with no limit, could wrap under its step and pass
the frame's height. It now holds 24 characters, and the worst case writes it at that limit: every
"was …" stands on its step's line. `accept.mjs` ran again on the worst case and on the four decks:
287 checks passed and none failed. The full check passes on that code: 7,869 tests passed and 8
skipped. A long `range` can still wrap "was …" on every row, which B-422 holds with its measure.

The founder's second answer, the same day, was on a range's decimals (the decision log,
2026-12-18; B-441): a range now keeps the decimals of both its ends where either end needs them.
On the four decks two ranges read differently, an outlook's range on decks 1 and 2 and a range of
multiples on deck 2, and a comparison of the screenshots, pixel by pixel, found no other change.
`accept.mjs` ran again on the worst case and on the four decks: 287 checks passed and none failed.
The full check passes on that code: 7,898 tests passed and 8 skipped. What the two reviews of this
change left open is in B-442 and B-443.

**Merged and live, 2026-12-18.** On the founder's word ("Merge, restart, push") main moved to the
branch's head by a fast-forward of 43 commits, and the full check passed on main: 7,898 tests
passed and 8 skipped. The live service restarted at 15:42 UTC and took migration 016: the live
store holds the table `report_slides` with no row, since no report on file has a deck yet (B-405).
The live page loads with no error, and the Slides view of a report on file says that the report
has no slides. A session open before the restart serves the slides' two tools only after its
`fairband` MCP process starts again.

The CI of that push passed on Ubuntu and failed on Windows in one test, which read the slides'
script as text with no encoding; the test now reads it as UTF-8, and the CI of the next push
passed on both. The same day, on the founder's word, the decks of three reports on file went from
the acceptance's copy to the live service as written (decks 1, 3 and 4 of the acceptance, under
their writer's model identifier and the client `acceptance-copy/1`), and the live page draws each
with no error. Deck 2's report, a valuation review written on the copy, is not on the live store.
The copy, its server and the branch are deleted.
