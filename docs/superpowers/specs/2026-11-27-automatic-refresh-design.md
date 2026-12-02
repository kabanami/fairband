# Automatic refresh: design

Status: written 2026-11-27 from a brainstorm with the founder that day, quoted in the decision log
(section 11) with the spelling corrected. The founder decided that no click should be needed for
data or for prices; that the first pull belongs to the installation; that prices 15 minutes late
are fine; and that the full refresh's period and time of day are settings with defaults. He agreed
to Claude's four recommendations as explained to him in everyday words: one rule that checks each
minute what is out of date, live prices with one record a day, an hourly check for companies with
new results, and a full refresh every seven days that is also the first pull. On a mockup of the
Screen he then decided how live prices look (4.6): an update every 10 seconds by default, a Day
column, teal and terracotta for a price's direction, price ÷ value as a plain number in place of
the chip, and a table that sorts again at each update. Every other choice below is Claude's,
marked *my call* where it is more than a reading of those decisions, and can be overturned as any
other. Backlog item B-332. The founder approved the design on 2026-11-27, after a second
reader's corrections (section 11). Part 1, the prices, is live since 2026-12-01. Part 2, the data,
built from the plan `docs/superpowers/plans/2026-12-01-automatic-refresh-data.md`, is live since
the same day; its acceptance (7, point 2) passed, and where the build departed from this document
the body now says what was built (the decision log, section 11). Part 3, the install, built from
the plan `docs/superpowers/plans/2026-12-01-automatic-refresh-install.md` on the branch
`worktree-automatic-refresh-install` and corrected from the plan
`docs/superpowers/plans/2026-12-02-setup-feedback-round.md`, was merged into main on 2026-12-02;
its acceptance (7, point 3) passed the same day, by the founder's own hands, and where the build
departed from this document the body says what was built (section 11).

No valuation moves. Nothing here changes the engine, the classifier, the universe rule or a policy
value, so the method version stays `fairband-mechanical/1.10` and the policy `fairband-policy-v19`.
`docs/method.md` and the Methodology page gain one paragraph (4.2) because the page now shows a
band word between two price refreshes. The schema goes to 013 for the results check's state
(4.4). No MCP tool is added, removed or changed.

On the points it covers, this design replaces the refresh experience design of 2026-11-23 (4.2,
"the direction, with no colour": a price's move now has a colour) and the classifier-designation
design's chip (7.3: price ÷ value is now a number). Three research reports stand behind the facts
in section 10; the mockup's sources are beside this file (section 12).

## 1. What this is

Today a reader presses **Refresh all** to pull every company (18 to 32 minutes on FMP's Ultimate
plan, about 68 on Premium) and **Refresh prices** to move the prices (about 23 seconds). A new
install opens on "No snapshots yet. Run a refresh." Nothing runs by itself: there is no timer in
`src/`.

After this work the server does both by itself. Four things happen with no press:

1. **Live prices.** While a page is shown in trading hours, the server reads every price from FMP
   every 10 seconds, a setting, and the page shows it, with the day's change and price ÷ value.
   Nothing is stored.
2. **The day's price record.** Once after each close, the price refresh of today runs and stores
   its snapshots.
3. **New results.** Each hour the server reads FMP's list of filings with financials and
   refreshes only the companies whose statements changed.
4. **The full refresh.** Every seven days at 02:00, both settings, the full refresh of today runs.
   With no full refresh on record it runs at once: that is the first pull of a new install.

A scheduler inside the server starts the last three (4.1). The first is driven by the page's own
asking (4.2). A `fairband setup` command asks for the key, starts the server at login and shows
the first pull's progress.

Why: "One issue I have with Fairband is the need for the user to click refresh all or refresh
prices. In other equity sites, this is seamless" (the founder, 2026-11-27).

## 2. Goals, non-goals, anti-goals

Goals:

- A reader never needs a refresh button to see current figures. While a page is shown in trading
  hours, a price on it is at most three intervals older than the newest one FMP serves (30
  seconds at the default).
- A company's new statements reach its value within 2 hours of FMP holding them, with no click.
- A new install reaches a valued Screen with one command and no press on the page.
- A server that was stopped, asleep or closed loses no work: what came due meanwhile runs when it
  next starts.
- The store grows no faster than under the founder's present habit (4.3, 4.5).
- On the Screen teal and terracotta on a price's figures say one thing: up or down today. The
  Stance chips keep their colours, each with its word.

Non-goals:

- No change to what a full, price, scoped or revalue run does, to its stages or to its record.
- No WebSocket, no server-sent events: the page keeps asking, as today (the refresh experience
  design, 2026-11-23).
- No pre-market or after-hours price. FMP's quote covers the regular session alone (10.1).
- No real-time price: 15 minutes late is fine (the founder).
- No bulk endpoint (section 3).
- No pruning of stored vendor answers (B-228 stays open), and no full refresh that skips
  unchanged data.
- No live exchange rate: a row in another currency moves with its rate once a day, at the record
  (4.2).
- No live figure but five: the price, the day's change, price ÷ value, P/E and forward P/E (4.2).
  The engine figures (the expected return, the implied growth, the implied margin, the implied
  decline rate, the required revenue) stay as of the last record. The market cap, the drawdown
  and the price changes over 1, 3 and 5 years stay as the last full refresh wrote them, as under
  a price refresh today (`docs/method.md`, 10).
- No rebuilt result outside a refresh: the engine's `reprice` runs in a price refresh alone.
- The company page's vendor blocks (the statistics, the chart's last bar, the estimates, the news)
  stay as the last refresh stored them, under their own data date.
- No start at login on macOS yet: it comes with the Mac coverage check.
- No automatic revalue after a change of settings, policy or method: Revalue now stays a press.
- No meter, chip or mark in the Price vs value column, no ground of its own for a column but the
  live box behind the Price and the Day figure (4.6 point 11), no group of columns that cannot be
  parted, no update that staggers its rows, and no table that draws only the rows in view (each
  tried or weighed on the mockup and set aside, 11).

Anti-goals:

- A valuation record for every update. One price refresh writes 1,558 snapshots, about 24 MB.
- Work the reader did not start that locks or fades his page.
- An FMP call nobody benefits from: a price update with no page shown, a full refresh on a
  scratch server of a check.
- A second process. A run in another process is marked interrupted when the server starts, and it
  paces its FMP calls on a limiter of its own.
- Two answers to where a price stands: the band word stays the engine's, exact on the levels, in
  every record, filter and tool (4.6 point 9).

## 3. Approaches

**Where the background work lives.** (a) A scheduler thread inside the server that starts runs on
the server's own `RefreshWorker`. (b) A timer of the operating system (cron, a systemd timer, the
Task Scheduler) that runs `fairband refresh` in a process of its own. (c) A second long-lived
process beside the server. Chosen: (a). It reuses the worker, the one-at-a-time rule, the limiter
and the page's run bar, and it is the same code on every system. (b) and (c) meet the two faults
named in the anti-goals, and (b) needs a different recipe on each system. The fault of (a), that
it runs only while the server runs, is answered by deciding from the stored records (4.1) and by
the start at login (4.7).

**How prices reach the page.** (a) The newest quote of each company held in the server's memory,
a small read of prices alone, the page computing the few figures that follow the price, and one
stored price refresh a day. (b) The same, with the server rebuilding every row's whole result at
each update by the engine's `reprice`. (c) The price refresh of today on a timer. Chosen: (a).
(b) was this design's first form, at one update a minute; at an update every 10 seconds, the
founder's choice, 1,558 results rebuilt each time is too much work, and the Screen's read is
2.3 MB. (c) stores about 24 MB a run and fades the tables for 23 seconds each time.

**How the server learns that a company has new data.** (a) FMP's list of filings with financials
(`sec-filings-financials`), then a small probe of the company's statements. (b) FMP's list of
newly stored statements (`latest-financial-statements`). (c) A full refresh every night. (d) The
bulk statement files, compared with the store. Chosen: (a). It is served on Premium and on
Ultimate, so there is one path. (b) says exactly when FMP stored a statement but is served on
Ultimate alone. (c) makes about 45,000 calls and stores about 0.9 GB a night. (d) is Ultimate
alone, each file holds about 70,000 companies of which the screen uses 2.7%, and FMP allows one
call per 10 seconds per endpoint.

**How the first pull runs.** (a) The scheduler's own rule: no full refresh on record, so one is
due now; a setup command stands around it. (b) The setup command runs `fairband refresh` in the
terminal and the server starts after it. (c) Bulk files for a faster first pull. Chosen: (a). A
user who starts the server by hand gets the same first pull, and the page shows its progress.
(b) keeps the user in a terminal for 20 to 70 minutes with no page; no comparable local app does
that (10.3). (c) covers 12 of the 29 calls, on Ultimate alone, for a gain of about 10 minutes
once.

**How the Screen says where a price stands.** (a) Price ÷ value as a number, "0.85x". (b) The
coloured chip of today. (c) A small meter, with the word or the number beside it. Chosen: (a),
the founder's, on the mockup. (b) uses teal and terracotta for cheap and expensive beside a price
and a day's change that use them for up and down. He saw five meters for (c), a dot, a bar,
steps, a needle and a dial, and set them aside for the number: "keeping things simple".

## 4. The design

### 4.1 The scheduler

- One daemon thread, started by `fairband serve` and by nothing else: not by `create_app`, not by
  `fairband mcp`, not by `fairband refresh`. `fairband serve --no-schedule` starts the server
  without it and with no live prices either (4.2): under the flag the server makes no FMP call
  that a reader or an agent did not ask for, whatever the switch says. Every scratch server of a
  check or a test runs with `--no-schedule` (section 6).
- It ticks once as the server starts and then every 60 seconds. A tick reads the wall clock and
  the stored records and asks three questions: is the full refresh due (4.5), is the day's price
  record due (4.3), is the results check due (4.4). It keeps no timer that counts a long wait, so
  a sleep, a reboot or a stopped server only delays what is due.
- It starts runs through the server's `RefreshWorker`, so the one-at-a-time rule holds: while any
  run is alive it starts no run, runs no results check and asks again at the next tick. It never
  cancels a run. The results check itself is no run: it runs on the scheduler's own thread, which
  it holds for a few minutes at most (4.4), and starts its `scoped` refresh on the worker.
- At most one run starts per tick. *My call* on the order where several are due: the full refresh
  first, since it also records the day's prices; else the day's price record; else the results
  check.
- After a run that did not end `done`, the scheduler reads the newest run of that kind on record,
  whoever started it, since the record does not say who did. The day's price record: ended
  `failed` or `interrupted`, it is due again 60 minutes after that end; started after the close
  and ended `cancelled`, that close is given up. The full refresh: ended `failed`, it is due
  again 60 minutes after that end; ended `cancelled`, it waits for the next time of day T (4.5);
  ended `interrupted`, nothing holds it back, since the server marks a run so only as it starts
  again, and an interrupted first pull is due again at that start (4.5). The scheduler counts its
  own tries in memory and stops at three: the price record's for one close, which it then gives
  up, and the full refresh's since the last T, after which it waits for the next T. A start that
  a running run refused is no try. A restart of the server starts the count again. So a wrong key
  gives three failed runs, not one a minute.
- The results check counts no tries: it is due 60 minutes after the last check ended, whatever
  that check met, and records the class of its fault (4.4). A check that raised, and so recorded
  nothing, is not run again for 60 minutes after its fault, kept in memory, so a fault at its last
  step does not repeat every vendor call each minute; a restart runs it again.
- Without an FMP key the scheduler starts nothing, as the worker refuses every kind but a revalue.
- The switch **Automatic updates** (4.5) off: the scheduler starts nothing and no live price is
  read. A tick reads the switch as it begins; a results check under way asks it again before each
  page of the list, each probe and its start, as it asks the server's stop (4.4), so a switch
  turned off during a check ends its calls and starts no refresh.
- The scheduler takes its clock and its wait as arguments, as the app takes `clock`, so a test
  runs it on a clock of its own.

### 4.2 Live prices

**The page asks, the server reads.** The page asks `GET /api/prices` on a cycle of its own, the
interval of 4.5 (10 seconds by default), only while it is shown, as its read of the refresh's
state is. The
server answers at once with the prices it holds. Where those are older than the interval and the
conditions below hold, the server then reads FMP, one read at a time, and the next ask gets the
new prices. So no timer runs in the server for prices: with no page shown, nobody asks and no call
is made. *My call.*

**When the server reads FMP.** All of: Automatic updates is on and the server runs without
`--no-schedule`; an FMP key is present; the regular session is open, or closed for less than 20
minutes (quotes run 15 minutes behind); the prices it holds are older than the interval. A read
is no refresh: it makes no record, and it may run while a refresh runs.

**The session.** The regular session runs Monday to Friday, 09:30 to 16:00 New York time, read
through `zoneinfo` and the dependency `tzdata`. The server asks FMP's closed days and early closes
(`holidays-by-exchange`, served on every plan) from 7 days before the New York day to 14 days after
it, once each New York day: it looks back so far because the day after a holiday the newest close
must still be read on the holiday's calendar. The scheduler's thread alone asks FMP for the
holidays (`Sessions.calendar`); a request reads the calendar the server holds (`Sessions.held`),
so no request asks FMP for the holidays. An ask of `/api/prices` still starts the read of the
prices where one is due, on a thread of its own, and a read with `live=1` calls FMP for
nothing. Where the call fails the server keeps the answer it holds while that still covers the
New York day, else takes the plain calendar, with no holiday and no early close, and asks again
an hour later. *My call.*

**The calls.** `batch-quote-short` with up to 1,000 symbols a call: two calls for 1,558
companies, about 30 KB. Each row gives the price and the day's change, from which the previous
close and the change in percent follow. The answers are not stored: no `vendor_responses` row, no
observation. An account that answers 401 (a bad or revoked key), 402 or 403 gets no live prices,
the server's log says so once, and the day's record still lands. The FMP client gains the call,
as it gains `holidays-by-exchange` and `sec-filings-financials` (4.4); none needs an entry in
`plans.py`. A live read takes its slots
from the server's one limiter. On an HTTP 429 it gives up with no retry, so it holds no running
refresh back, and the next read waits `rate_limit_hold_s`.

**The answer.** `/api/prices` gives the time the server read the prices, the interval, whether
live prices run at all, and for each company of the latest universe with a quote its price and
its day's change: about 50 KB. The server keeps a session's prices after its close until the
day's record is stored, a `price` or `full` run that ended `done` and started after the prices
were read, or until the next session opens, whichever comes first: so the page does not fall
back to the day before's record in the minutes before the day's own record lands, and shows that
record once it has. With no live prices (the switch off, `--no-schedule`, no key, a refused
account, or the session closed with no prices held from it, as after the day's record or a
restart in the evening) it says so and gives none; the page then reads its rows again once and
shows records, as today, and Refresh prices stands in the header again (4.6). The read can call
FMP, so it stands under the request header that guards the vendor reads (`web/app.py`).

**What the page computes.** From a row's new price the page writes five figures, and the price's
date, which becomes the session's day:

- the price and the day's change;
- price ÷ value, the price over the value the row shows, and the band word, by the engine's own
  comparison (`designation_for`): the ratio against the four edges the row's levels were read on.
  Those are the policy's edges as written for the row's class, or the stored levels over the
  value for a record with no class (`rows.record_standing`), and a level over its value misses a
  written edge by one step of a double for about four values in ten. So each row gains its four
  edges, and the page compares with them, never with the levels in dollars;
- P/E and forward P/E, on a valued row: the record's figure moved by the new price over the
  record's price, as a price refresh moves them. A refused row keeps its multiples, which are its
  valuation day's, as a price refresh leaves them.

Nothing else on a row follows the price. The engine figures need a solve for each company. The
market cap is the screener's figure of the last full refresh, and the drawdown and the price
changes over 1, 3 and 5 years are read on that refresh's daily closes; the row holds no price to
move them from, and no price refresh moves them today. A row in another currency keeps the rate
of its record: its value in dollars moves with the rate once a day. *My call*; a rate's move
inside a day is small beside a price's.

**The same figures from the server.** A read that carries `live=1` answers the five figures, the
price's date and the band word at the live price where the server holds one, by the same
arithmetic: the Screen's rows, the watchlist's rows and the statistics. The page sends it, so a
page that loads opens on live figures, and a server-side sort by one of those columns is right.
A test pins the page's arithmetic to the server's on one table of cases, edges included.

**One company in full.** The drawer and the company page show the same five figures for their
company from the row the page holds: the head's price and day's change, the number in words, the
large meter's price marker, P/E and forward P/E where the drawer draws them, and the Overview's
forward P/E (its P/E is the vendor's statistic, which stays as stored). Everything else
on them is the record's, as today: no result is rebuilt outside a refresh, so the Screen's
column, the drawer and the company page never show two figures for one thing. The company page's
vendor blocks stay as stored (non-goals).

**Who reads records.** A read without `live=1` answers the record, as today. The agents' tools
send none: a tool and every cite read records, and a research session takes its fresh price by
its scoped refresh, as today. *My call.*

**The limit of it.** The live prices live in memory. After a restart the page shows the last
record until the first read, a few seconds after a page asks. A record of the prices stored after
a read outranks it: inside a session the next ask reads again, and after the close the page shows
the record and its close from then on, however long it was hidden.

`docs/method.md` (section 10, the price refresh) and the Methodology page gain one paragraph: the
page shows, between two price refreshes, price ÷ value, the band word, P/E and forward P/E at the
newest quote, computed and not stored, and every other figure as the record holds it.

### 4.3 The day's price record

- Due when the last regular session closed 30 minutes ago or more, the next one has not opened,
  and no `price` or `full` run that ended `done` started later than 20 minutes after that close.
  Once the next session opens the record of that close is given up: a quote read then is no
  close, and the live prices cover the page until the day's own record.
- It is the price refresh of today, unchanged: its quotes and pairs stored, a snapshot for each
  company, the day's multiples logged, the held reviews carried.
- A server that was off at that time runs it at its next start, where the market is still closed:
  the quote then still answers the last close.
- Growth of the store: about 24 MB each trading day. The founder ran 14 price refreshes in the 17
  days to 27 Nov 2026, so this is his present habit.

### 4.4 New results

**The check.** Due once a `full` run that ended `done` is on record, and then when no check is on
record or 60 minutes passed since the last one ended. Before that the store holds no statement and
no deciles: after a first pull cancelled or failed past its universe, a check would confirm every
company with a filing and refresh each one to the refusal "no universe deciles yet". The first
check asks `sec-filings-financials` (served on Premium and on Ultimate) for New York's dates from
7 days back to New York's today; a later one from the day before the day the last check ended, at
most 7 days back. FMP lists a filing up to an hour after the SEC accepts it. As measured, a query
whose last day was 6 November held rows accepted until 21:31 on that day, and one day's rows all
carried that day as their `filingDate`; whether `from` and `to` are read against the acceptance
or the filing date was not separated. So from the day of the last check, a filing accepted late
in the evening and listed after midnight would be missed, and so would a filing a first check
after midnight missed when its call failed. It reads pages of 1,000 rows from page 0 until a page
holds fewer, 40 pages at most. Each row names a symbol in FMP's form (`BRK-B` for the store's
`BRK.B`), a form and the time the SEC accepted it, on New York's clock. A row for a company of the
latest universe, accepted later than the newest filing already on record for that company,
whatever its outcome, makes the company a **candidate**; a row with no symbol, no form or no such
time is passed over.

**The probe.** A filing is not yet a statement: FMP builds the statements from it "within 24 hours
of an earnings report" and writes the period again when the 10-Q follows. So each check probes
each candidate still waiting with the newest two rows of its quarterly and of its annual income
statement (two calls). A probed row whose period the store does not hold, or a held period with a
later filing date or a later accepted date than the stored row's, confirms the candidate. The
stored rows are those of the newest income statement a refresh stored for the company; a stored
row whose date is no text is passed over, and two dates are compared only where both are text. A
check probes 150 companies at most, the longest waiting first (one never probed, then the oldest
probe); the others wait for the next check, so one check holds the scheduler's thread for a few
minutes at most. Every candidate is probed once at least: one not confirmed is dropped once it was
probed and 72 hours passed since the SEC accepted its filing, so a filing found days late is
probed once and not dropped unseen; the next full refresh covers it. The probe stores nothing: no
vendor answer and no fact, since a probe's rows written as facts would become the newest facts the
engine reads. *My call* on the probe and on the 72 hours.

**A fault.** A vendor fault while the list is read ends the reading, and the check goes on with
the rows read before it. On a probe, a fault not tied to one company (no status, as a timeout, or
a 401, 403 or 429, which would meet every company after it) ends the probes of that check. Any
other status is that company's own: it is marked probed and not confirmed, and the probes go on,
so one company whose probe always fails holds back no other and is dropped as any other is. A
start of the refresh that is refused (a run alive, or a refusal before the run's record) leaves
the companies confirmed for the next check. The check is recorded with the class of its first
fault alone, since its words could carry a key, and the next is due 60 minutes after its end.

**The refresh.** The check ends by starting one `scoped` refresh of the confirmed companies, the
refresh of named companies that exists today: 29 calls a company, every call forced, valued on the
stored deciles. Nothing on the page fades under it, and the changed figures are marked as they
land, as after any scoped run; the status line names it as it names any scoped run, since the
record holds no mark of who started a run (4.6 point 1). A refresh that ends `done` makes its
companies `refreshed`; one that ends otherwise leaves them confirmed, and the next check sends
them again. A check under way as the server stops, which closes the client under it, or as the
switch goes off (4.1), asks that before each page of the list, each probe and once more before the
start: it then reads and probes no more and starts no refresh; the pages read before it give
their candidates, its confirmed companies wait for the next check, and its drop and its record
still run.

**A company under research waits.** A refresh with new data makes an agent's report on the older
data fail at its submit: "the review was made before the latest refresh: make it again"
(`web/reports_api.py`). The companies with new results are the likeliest to be under research. So
a confirmed company with a claimed work item stays out of the scoped refresh and stays confirmed
until the item is done, declined or dropped; the agent's own scoped refresh brings the new data
meanwhile. The full refresh holds no company back, as today. *My call*, on the founder's ruling
that an agent gets room (2026-11-16).

**The state.** The checks and the candidates are stored, so a restart loses none: schema 013,
`013_results_check.sql`, two tables. `results_checks` holds one row a check that ended: its start
and end, New York's dates it asked for, the filings FMP answered, the companies it probed and
confirmed, the scoped refresh it started and the class of its first fault. `results_candidates`
holds one row a filing that made a company a candidate, keyed by the company and the filing's
accepted time as FMP gives it, with its form, when it was first seen and last probed, its outcome
(`waiting`, `confirmed`, `refreshed` or `dropped`) and the scoped refresh a confirmed row went
into.

**What it does not see.** A change with no filing behind it: the analysts' estimates, the price
target, the ratings, the dividends, the news, the list of companies and the growth deciles. The
full refresh brings those (4.5).

### 4.5 The full refresh on a schedule, and the settings

**The rule.** A full refresh is due when no full refresh that ended `done` is on record, or once
the computer's local clock has reached the time of day **T** on the date of the last one's end
plus **N days**; from that moment it stays due until one ends `done`. Days are counted by the
calendar, so a run that ends at 02:25 is due again at 02:00 seven dates later, not a day after
that. A server that was off or asleep at T runs it at its next tick, whatever the time of day
then (the founder agreed to that rule, 2026-11-27): a laptop that sleeps each night would
otherwise never run it. The newest `full` run, whoever started it, holds it back where
it ended `failed` less than 60 minutes ago, or ended `cancelled` and no T came since its end;
one that ended `interrupted` holds nothing back (4.1).

**The computer's clock** is read as the offset it has at the tick, a fixed offset and not a zone
with rules: the standard library gives no portable name of the computer's zone, and no test may
read it. In a zone with a clock change, where the change falls between the last refresh's end and
the tick, a refresh that ended within an hour of midnight can be due one date early or late, and
a cancelled one can be held a day longer on the night of the change. The scheduler's count of
three tries since the last T (4.1) is kept as a wall time, a date and a time with no offset, so a
clock change does not start it again. With T at 02:30 and the clock jumping from 01:59 to 03:00,
the refresh starts at 03:00, once.

**The first pull.** A new install has no full refresh on record, so its first tick with a key
starts one. An interrupted first pull is due again at the next start and goes on from the answers
stored in the last 24 hours, as a full refresh does today.

**The settings.** Four values, on the Settings page in a block of their own, **Automatic
updates**, each with its default beside it and a way back to it:

| Setting | Default | Range |
|---|---|---|
| Automatic updates | on | on, off |
| Seconds between price updates | 10 | 5 to 300 |
| Days between full refreshes | 7 | 1 to 30 |
| Time of day of the full refresh | 02:00 | `HH:MM` on the computer's clock, 00:00 to 23:59 |

The founder asked for the last three ("Set the default at 10 seconds to begin with. I can change
that later in settings"). The switch is *my call*: one place to stop every automatic FMP call,
for a metered line or a plan near its cap.

**Where they are kept.** Not in the policy: they move no value and admit no company, and a new
policy value would mean a new policy version and a revalue after every upgrade. They are kept as
the agent launch values are, in a file of the configuration folder,
`~/.config/fairband/schedule.json`, read where they are used so a change takes effect at once,
with `GET` and `PUT /api/schedule` for the page. They enter no settings hash. *My call.* Their
names in the file are `automatic`, `price_seconds`, `full_days` and `full_time`; a file written
before the last two were added reads with their defaults. A file the server cannot use (no JSON
object, a name it does not know, a value that breaks a rule) reads as every default, and the
block says "schedule.json could not be read: the defaults apply." The switch alone survives such
a file: where it is a JSON object whose `automatic` is exactly `false`, every other value takes
its default, the switch stays off and the block says "schedule.json could not be read: the
defaults apply, and automatic updates stay off.", since the defaults would turn automatic updates
on and start a due full refresh of every company. A save in the block lays its change over what
that read answers, so it keeps the switch off.

**Growth of the store.** A full refresh stores about 0.9 GB. One a week is less than the present
habit: nine full refreshes ran in the 17 days to 18 Nov 2026.

### 4.6 The page

The founder decided points 3 to 10 on a mockup of the Screen (section 12), one at a time.

1. **A run the scheduler started fades and locks nothing.** The run's progress says, while the run
   is alive, that the scheduler started it; the worker knows, and the record gains no column.
   Under such a run of the whole screen the tables keep their ink, the status line draws the run
   bar and the header shows Cancel. An agent's or another tab's run of the whole screen fades the
   tables as today (the refresh experience design, 4.1): that rule stays. *My call.*
2. **Refresh prices leaves the header while live prices run; Refresh all stays.** *My call.* The
   button shows wherever no live prices run (4.2). A press of Refresh all is still wanted after a
   change of a universe setting.
3. **A price that moved is marked at each update by an arrow in the colour of its move.** An arrow
   stands before the figure, ▲ or ▼, teal for up, terracotta for down (the brand book's pair,
   never red against green; point 4 names the tokens), for 3 seconds: at full strength for 2.5,
   then it fades in 0.5 and stays gone until the page takes the marks off, 3.1 seconds on
   (`MARK_MS`). It runs under the system's reduced-motion setting too. The price's cell takes no
   ground at all, neither a colour nor the grey, at an update and after a run's end, and the
   figure stays in ink: the cell's tint in the move's colour, 1.2 seconds, which the mockup's
   version C gave it, is gone (the founder, 2026-11-28; section 11). No other cell is marked at
   an update, and the status line counts nothing. After a run ends a changed price takes its
   arrow and no tint, and the status line's count still counts it; a changed value, level or
   phase keeps the grey tint of 1.2 seconds, and so does the Price vs value cell where its number
   changed, whether or not its word did. *My call* on that last sentence. A price update still
   marks the price cell alone.
4. **A Day column.** The day's change in percent, two decimals with its sign and U+2212 for a
   minus: `+0.82%`, `−1.25%`. Teal above zero, terracotta below, `ink-muted` at `0.00%`. Two
   things follow for the design system, both *my call*:
   - **Two text tokens.** `chart-pos-3` and `chart-neg-3` are fills. As text they read at 4.4 to
     4.5 to 1 on the surface and at 3.7 to 4.0 on a hovered or a selected row, under the brand
     book's 4.5. So the figure, the arrow and the company page's change take two new tokens of
     the same hues, stepped until each holds 4.5 to 1 on the surface, the hovered row and the
     selected row in both themes; the tokens' test pins it (`tests/web/test_design_tokens.py`).
     Their tones differ a little from the mockup's. With the live box (point 11) each stepped
     once more in lightness, so it holds 4.5 to 1 on the box over those three grounds too, in
     both themes: `move-up` `#1db5a1` dark and `#006b58` light, `move-down` `#dc8c71` dark and
     `#9f4323` light (they were `#1aa391`, `#007a65`, `#d3704e` and `#a34524`). The price in
     `ink` and a flat change in `ink-muted` hold 4.5 to 1 on the box as well, and the test pins
     all four on it.
   - **Two decimals.** The brand book gives a percentage one decimal at most; a day's change is
     too small for that (0.04% would read 0.0%), so it carries two, and the brand book says so.

   The column stands after Price by default and can be hidden, moved and sorted by as any column:
   the row gains a key for it, which the server sorts by too. A reader with a saved list of
   columns gets it once, after Price; hidden later, it stays hidden. With no live price it shows
   the change the stored quote of the record's price carries, as the company page's head reads it
   today (`web/company_api.py`), or an em dash where the store holds none.
5. **Price vs value is a number.** The column shows price ÷ value as `0.85x`, always two decimals,
   with the brand book's suffix for a multiple, as the P/E columns write theirs, right-aligned,
   sorted by the ratio: no chip, no meter, no mark, no colour. The cell's hover
   gives the band's word (*my call*). The row keeps its band word, so the Filters menu's PRICE VS
   VALUE section filters by the five words as today.
6. **The chip leaves the large meter's head.** In the drawer, on the company page's Overview and
   on the Research tab's card, the head shows the price and the number in words, "0.95 × the
   reviewed value", two decimals always; the Research tab's record table shows the plain word.
   The large meter keeps its zones' colours: there a colour marks a part of the meter, not a
   figure. `BandMeter` and `ScreenTable` are the design system's, so each change is a
   `// fairband:` patch.
7. **Two decimals, and what they cost.** The rule that wrote 0.849 for 0.8499 kept a figure
   inside its word's band while the word stood beside it (`app.js`, `ratioFigure`). No word
   stands beside the figure now, so the rule goes from the page. A price a hair under a level
   then reads the level's own figure, 0.90x for 0.8996, while the filter counts it as Below: a
   few rows at a time. The command line's line keeps the rule, since it prints the word, and the
   detail keeps `designationEdges`, which the agents' `company` tool passes on. The tests that
   pin the chip and the three decimals change with it (`tests/web/test_app.py`,
   `tests/web/test_rows.py`, `tests/support/page_answers.py`).
8. **The table sorts again at each update.** Where it is sorted by a column that follows the
   price, a row takes its new place at once, with no sliding (the motion ruling). The server
   sorts today (`rows.py`), so for the five columns that follow the price the page orders the
   rows itself, by the server's rule: a row with no figure last in either direction, equal
   figures in ticker order in either direction. A test pins the two orders. An open drawer stays
   open as its row moves. The design system's note on `ScreenTable`, "sorting happens in the
   engine", gains this exception.
9. **The band word stays the engine's.** It follows the edges exactly (4.2), whatever the rounded
   figure reads. Rounding the ratio first and then
   choosing the word was weighed and set aside: the word would disagree with the dollar levels
   the row shows, and the engine's rule, every record and a method version would change.
10. **One update for all rows, every row drawn.** No stagger, since FMP answers every price in one
    reply, and no table that draws only the rows in view. Each update then costs the page about
    0.3 seconds, 0.5 where the rows move (10.4); the founder accepts that pause. Fixed column
    widths, which halve it, are added only if he asks after he has used the live page.
11. **Ticker and Price stay the only columns that cannot be hidden,** as today. No column has a
    ground of its own, with one exception: **the live box**. While live prices are shown, the
    Price and the Day figure of each row the page's last price answer quoted stand on one grey
    box, the ink at 10% over the row's ground, on a plain, a hovered and a selected row in both
    themes (the founder, 2026-11-28, the mockup's version A: one grey box for both columns, none
    in the change's colour). It means that the figure is a live quote: it holds through an
    update, a read of the rows served at the server's live prices, a sort, a filter and the
    marks taken off, also on a row whose price did not move, and it leaves with the live prices,
    at a read of the records, served at no held prices (`pricesAt` null): once the day's record
    is stored, once the switch is turned off, and after a restart of the server inside a
    session until its first read of the prices; the next answer of live prices brings it back.
    A row FMP gave no quote keeps its record's price and has no box, and an em dash has none.
    The box keeps one geometry painted or not and comes and leaves at once, with no motion, so
    no figure and no column moves; where it is painted the arrow stands 4px before it, 10px
    before the figure, and the Price cell's left padding is 18px in place of 12px on every row,
    so the arrow stays inside the cell at the widest price. It is `ScreenTable`'s, so it stands
    on the Screen and on a watchlist's table, not in the drawer or on the company page's head.
    The page alone sets a row key for it, `livePrice`; the server sends nothing new. No columns
    are held together.
12. **The status line names the prices' time.** While live prices are shown, in the session and
    after it until the day's record is stored (4.2), it begins `prices 14:32 · `, the time the
    server last read them in the reader's local time, before the last run's line. Its hover
    reads "Quotes run up to 15 minutes behind the market." One time for the page, no vendor's
    name (the brand book).
13. **The company page's head** has no such line, and today it writes "close <date>" under the
    price and draws the day's change only where the stored quote's price is the snapshot's
    (`company.js`). Under a live price it writes the same time in place of "close <date>", with
    the same hover, and draws the day's change from the live price in the Day column's two
    colours (the founder). The server holds a session's prices until the day's record is stored
    (4.2), so the time stays until that record lands; from then, and wherever it holds no live
    price, the page reads its rows again and the head reads "close <date>". A company FMP gave no
    quote in the last answer keeps "close <date>" and its stored change while the others are
    live: its row holds its record's price. After a run's end that moved the price, the arrow
    alone marks it, before it in the move's colour for 3 seconds, as on the Screen: the price
    takes no tint and no box (the founder, 2026-11-28).
14. **The marks follow what the reader saw.** A price update moves the baseline the end of a run
    is compared with (`app.js`, `marks`), so the end of a run marks and counts what that run
    changed against the figures last shown, live ones included. A run's end read served at live
    prices newer than the last update, or with no update yet on the page, moves the baseline to
    its own prices first, so no live move counts as the run's (the final review). The cost: in
    such a read a company with no live quote, whose stored price the run moved, shows its new
    price with no arrow, and the count leaves it out (B-334). After the day's price record, a
    read of the records, the count can read "no price changed": the reader had those prices
    already. *My call.*
15. **The first pull.** While the store holds no snapshot at all, the Screen draws one sentence and
    no table, so no 1,558 rows that read "not yet valued":
    - a full refresh alive: "Fairband is downloading the data of every company. The first download
      takes about 20 to 30 minutes on FMP's Ultimate plan and about 70 on Premium. The Screen
      fills when it ends.", over the status line's run bar;
    - no FMP key: "Fairband has no FMP key. Run `fairband setup`.", the command in a `code`
      element, in the code font. Every answer of `GET /api/refresh/current` says whether the
      server holds a key, `fmpKey`, true or false, with a run alive or none, from what `serve`
      read at its start (the keys file or `FAIRBAND_FMP_KEY`); the agents' `refresh_status`
      passes it on. The page takes a key as held before its first answer and where an answer
      lacks the word, so a page that loads on a server with a key never shows the sentence for a
      moment, and a read that fails keeps what the page knew. A full run alive draws the first
      pull's sentence whatever the key;
    - else today's "No snapshots yet. Run a refresh."

    The Screen is drawn again, with no read, as a run is first seen, or as a run of another kind
    is alive in its place, so its sentence follows the run's kind, and as `fmpKey` changes, so it
    follows the key; not as a run leaves. Every run that leaves, whatever its end, is followed by
    a read of the rows, and that read draws the table, or, where it brings no snapshot, the old
    sentence or the no-key one. So the first pull's sentence stays
    until the read at the run's end lands, and no second of "Run a refresh" at the end of the
    download reads as a failure. Once drawn, the first pull's sentence stays, whatever run is
    alive, until a read of the rows lands or fails, so neither another draw before the read nor
    a price record that follows the download inside one read of the refresh's state, whose end
    is then the first the page follows, brings back "Run a refresh". No new part, no lock. *My
    call.*
16. **The Settings block** of 4.5. A tick of the switch is saved at once, and a field's value as the
    reader leaves the field or presses Enter; each row shows the result of its newest save alone.
    The time of day is a text field with the number fields' style, so its right edge lines up
    with theirs, and a value the server refuses shows the server's sentence on its row.

The founder looks at the live page before each merge, as for any page change.

### 4.7 Setup and the start at login

As built (`src/fairband/install/`; the plan's rulings and the build's decisions are in section
11). `fairband setup`, run in a terminal after `uv sync`, acts in this order. Every question comes
before setup starts the server in the terminal, starts one again or follows the download (a
registration made at the question of the start at login has started its server already), and the
page opens last, after the progress, so that the user's attention is not split between the page
and the terminal (the founder, 2026-12-02):

0. Where its standard input is no terminal it asks nothing, says "Run fairband setup in a
   terminal: it asks for your FMP key." and ends with 2. Where a server already answers on port
   8470 and it is not the one the start at login runs, it says to stop it and ends with 1 before
   any question: a second server would fail on the port, and the first would not read a new key.
   Windows gives no way to tell whose server answers, nor to stop it, so there any server that
   answers is one to stop by hand: one started on Windows shows in Task Manager as `pythonw.exe`,
   and one that runs inside WSL, which answers on Windows' localhost too, is stopped there.
1. **The key.** It asks for the FMP key with the input hidden ("FMP API key (the input is
   hidden):"), and for the plan by its number: it says "Your FMP plan:", "1. Ultimate" and "2.
   Premium", then asks "Type 1 or 2, then press Enter (Enter alone means 1):". An empty answer is
   Ultimate, and a plan's name in any case is taken too; any other answer says "Type 1 or 2." and
   asks again, without the list. Then it asks FMP for one company's profile with that key, on one
   try. A key FMP refuses (a 401 or a 403) is asked again, three keys at most, after which setup
   ends with nothing changed; a key that could not be checked is taken, and that is said. The key
   and the plan are written to `~/.config/fairband/keys.toml` through a temporary file of mode 600
   from its first byte that takes the file's place whole, the folder made with mode 700 where it
   is missing; a file already there keeps its other names and loses its comments. With a key in
   the file, setup asks before it replaces it, and a no keeps the file. Where `FAIRBAND_FMP_KEY`
   holds a key, it asks none and writes nothing. No sentence, question, command, log line, unit,
   Run value or error carries the key.
2. **The start at login**, on a yes to "Start Fairband when you log in to Windows?" on Windows and
   on WSL2, or to "Start Fairband when you log in to this computer?" on Linux, where the system
   has one (below). One it cannot set is said, and the server starts in the terminal. Where the
   key comes from `FAIRBAND_FMP_KEY` it is not offered: a server started at login cannot read that
   variable, and no key is written into a unit or a Run value, so setup says to unset it and run
   setup again, which saves the key in the keys file. Where whether it is set cannot be asked (a
   Run key that cannot be read), that is said and it is taken as not set. A Ctrl-C at a question the
   registration asks (on WSL, the one of `.wslconfig`) says that Fairband may already be set to
   start at login and that `fairband setup --remove` takes that away.
3. **Claude Code**, the last question where `claude` is on the path and the clone's folder is
   known, before setup starts the server in the terminal, starts one again or follows the
   download: the two commands that register Fairband's tools and link the research playbook,
   with the clone's path where it is known, run on a yes where `claude` is on the path,
   `~/.claude/skills` made first where it is missing; else they are printed, the line that makes
   that folder before the link's. On Windows the link is a junction (`cmd.exe /c mklink /J`). A
   Ctrl-C at its question says that Fairband's server goes on running where the start at login
   runs one (it ran before setup began, or was registered in this run), and "Setup stopped."
   alone otherwise, since setup started none.
4. **The server.** A registration made in this run has started it. A server of the registration
   that ran before setup is started again only where setup wrote the keys file in this run, so it
   reads the new key; with the key kept it keeps running, since a restart cuts a refresh under
   way. Else the server starts as the terminal's child, its output in `server.log` in the data
   folder. Setup waits up to 60 seconds for the port, then reads the refresh's state: where the
   server holds no key (`fmpKey` false, 4.6 point 15) it says so and ends with 1. No page is
   opened yet. The scheduler ticks once as the server starts and then every minute (4.1), and its
   first tick starts a full refresh that is due, as the first pull of a new store is (4.5), so a
   server that setup just started has most often begun the download by setup's first read.
5. **The first download**, in the terminal alone. Where the first read of the state holds no full
   run, setup says "Checking whether a download is due. This takes up to 90 seconds.": setup
   waits up to 90 seconds for a full run to show, which covers the next tick of a server that ran
   before setup began, and the terminal would otherwise be silent for that wait, with no page
   open. The first full run seen says "Fairband is fetching company data now. The page opens when
   the download ends." and "A full download takes about 20 to 30 minutes on the Ultimate plan and
   about 70 on Premium."; then, where the server runs apart from the terminal, on every platform,
   "Keep this terminal open until the download ends.", since on WSL the distribution stops with
   its last terminal and elsewhere the page opens by itself only while setup runs. What the next
   start of Windows does is said by the registration's own sentences, which know what was
   changed. Setup draws the run's progress from
   `/api/refresh/current` as one line, counted as the page's run bar counts it, with a bar of 20
   characters and the percent, both rounded down, ASCII alone and at most 79 characters
   (`fetching 461 of 1,570  [#####...............]  29%`). A run that ended `done` ends on
   `download complete  [####################] 100%`, drawn in place of the last line, since a run
   may end between two reads and leave the last count short of the full one. Where no full run
   comes within 90 seconds (the store holds its data), setup says "No download started, so the
   data in the store is as it was." Where the server is the terminal's child, setup has said to
   keep the terminal open, and Ctrl-C stops both. A server that stops answering ends setup with
   1, with no page.
6. **The page.** Setup then opens the page in the browser (on WSL through `explorer.exe`), or
   prints the address, and says its last sentence: "Fairband is ready at http://127.0.0.1:8470"
   after a download that ended `done` or none within 90 seconds. One that failed, was cancelled or
   was interrupted is said so ("The first download failed. The status line of the page says why.
   Fairband tries again by itself."), is not called ready, and the scheduler tries again by
   itself (4.5).

The start at login, per system:

- **Linux:** a systemd user unit, `fairband.service` in `systemd/user` of the config folder
  (`$XDG_CONFIG_HOME` where it is absolute, else `~/.config`), enabled under `default.target` and
  started (`daemon-reload`, `enable --now`), where `systemctl --user is-system-running` answers
  `running` or `degraded`. A user service reads no profile and runs in the home folder, so the
  unit starts `-m fairband serve` with the interpreter that ran setup, by its absolute path, and
  carries the variables from which the server finds its folders, the data folder made absolute,
  and no other: never a key. A dollar sign in the interpreter's path, which systemd does not take
  in the program it starts, and a control character in any path or value, which systemd drops
  with its line, are refused with a sentence. `Restart=on-failure`, `RestartSec=5` and
  `RestartPreventExitStatus=3`, since `serve` ends with 3 where its port is taken; and under
  `[Unit]` `StartLimitIntervalSec=60` and `StartLimitBurst=5`, so a server that fails at every
  start, as from a deleted clone, is started five times a minute at most and then left failed.
  The sentence of the registration names the interpreter the unit starts, from `~` where it lies
  in the home, since setup run from a second clone points the start at login to that clone. Its
  log is systemd's journal (`journalctl --user -u fairband.service`).
- **Windows:** a value named `Fairband` in the user's Run key,
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, whose command Windows starts at logon:
  `pythonw.exe` beside the interpreter that ran setup, `-m fairband serve --log-file` and
  `server.log` in the data folder, made absolute. `pythonw.exe` opens no console window and has no
  standard output, so the server writes to that file. The Run key is the user's own, so no
  administrator's right is asked, and Task Manager's Startup apps can turn the start off. A
  command longer than 260 characters is refused with a sentence, not cut. The value carries no
  environment, so where setup's environment sets `FAIRBAND_DATA_DIR`, `XDG_DATA_HOME` or
  `XDG_CONFIG_HOME`, setup says that the account must set them too, or the server at logon opens
  another store. The command is also started at once, apart from setup, where no server answers,
  and asks to break away from any job setup runs in (`CREATE_BREAKAWAY_FROM_JOB`), tried once
  more without it where the job refuses, since a job of `uv` or of a terminal may end the server
  with its parent. The sentence of the registration names the `pythonw.exe` it starts.
- **WSL2:** the Linux unit and three pieces more, since WSL stops a distribution soon after its
  last terminal closes and systemd's services do not keep it alive (10.3):
  `loginctl enable-linger <user>`, with no root, the user named as `id -un` prints it, so the
  user's systemd starts the unit as the distribution boots (a WSL shell is in no logind session,
  so `loginctl` with no user named finds no owner and fails; a name that cannot be read, or that
  is not one word of a Linux user's name, runs no `loginctl`); `instanceIdleTimeout=-1` under
  `[general]` of `.wslconfig` in the Windows user's profile folder, which WSL reads from 2.5.4
  on, so setup reads `wsl.exe --version` first and on an older WSL, or one whose version it
  cannot read, leaves the file alone and says so; and a value of the user's Run key that runs
  `wslg.exe -d <distribution> --shell-type none -- /bin/true` at logon, `wslg.exe` being WSL's
  starter that opens no console. `wslg.exe` knows `-d` (`--distribution`), `-u` (`--user`),
  `--cd`, `--shell-type` and `--`, and shows its usage text in a message box on any other word
  that starts with a dash, so the value runs `/bin/true` through `--shell-type none`, its exec
  mode; `--exec` is a word of `wsl.exe` alone. Where `wslg.exe` is not found, the value is
  `wsl.exe -d <distribution> --exec /bin/true`, whose console shows for a moment; where its folder
  cannot be asked, it names its usual place, `C:\Program Files\WSL\wslg.exe`. WSL's init starts
  the distribution's systemd only when the first session of it is made, so a distribution that
  Windows only touches runs no unit: the value's command, that first session, is what starts
  Fairband at the logon. The line of `.wslconfig` applies to every distribution and takes effect
  at WSL's next full start, so setup shows the change and makes it on a second yes, keeps every
  other line and its line ends, leaves alone a file that is a symbolic link, and never runs
  `wsl --shutdown`. The Run value is put only where linger is on and that line stands after its
  step, there already or written now: without the line the distribution started at logon stops
  again about 15 seconds later and can cut a refresh its first tick began; without linger it
  starts the unit for no longer than the value's session lasts, or none. Where linger is on and
  the line is not there, no value is put, one an earlier setup left is deleted, and setup says
  that Fairband starts with the distribution, when a WSL terminal opens, and stops when its last
  terminal closes, and that setup run again with a yes to the question makes it start at the
  Windows logon. Where linger is not on, no value is put either, one an earlier setup left is
  deleted, and linger's sentences say why it is not on, that Fairband starts only with a session
  of the user, and, where the user's name was read, the command that turns it on by hand; no
  later sentence says that Fairband starts at logon. The unit also carries the `PATH` and
  `WSL_DISTRO_NAME` of setup's environment, which the user manager's lacks, so the server it
  starts finds `wt.exe` and opens the research window; a `PATH` with a control character is left
  out with a sentence, and `WSL_INTEROP`, one session's socket, is not carried. A unit that cannot
  be registered ends the step; any other piece that fails is a sentence, and the next is set.
  Windows' places are asked from inside WSL, through `cmd.exe /d /u /c echo` (no AutoRun), read as
  UTF-16 so a user name outside ASCII is kept, and `wslpath -u`; the Run value is put through
  `reg.exe` and read back, and one that reads back otherwise is deleted before the line to set it
  by hand is given, as an unquoted path in it is ambiguous.
- **macOS**, and a Linux with no systemd user session: no start at login; setup says so and does
  every other step.

`fairband setup --remove` takes the unit (`disable --now`, the file deleted, `daemon-reload`) and
the Run value away, each where it is there, and asks nothing. It leaves linger and
`.wslconfig` as they are, and says so: both are settings of the system, and `.wslconfig` is shared
by every distribution. On Windows a server that still runs is left running, and the sentence says
how to stop it. The keys file and the data stay.

`serve` gains two things for setup: it refuses a taken port before it opens the store, logs so and
ends with 3, so a second server marks no refresh of the first interrupted; and `--log-file PATH`
appends its output to that file, for a server with no console. The sentence of a missing key, in
the server's log at its start, from `fairband refresh` and in a refused refresh's notice, names
`fairband setup` first.

A server started by hand needs none of it: what is due runs at its start. The start at login ran
on a real machine first in the acceptance of 2026-12-02 (7, point 3; its readout is in 11), by the
founder's hands, on WSL2 (WSL 2.6.1.0) and on native Windows (10.0.26200.9974); it has not run on
a Linux without WSL, whose unit is the one WSL uses. Its tests run on doubles of the system.

### 4.8 What stays as it is

- The four kinds of run, their stages, their records and the price refresh's rules.
- The band word, its five bands and its exact rule (`engine/designation.py`).
- The Investor relations tab's lists and an agent's `transcript` and filing tools: read from FMP on
  request (B-252), no refresh stores them.
- The Stance column's chips in their colours: each carries its word, and it is the agent's.
- The work queue, the messages and every agent's write.
- A moat write and any other write that a running refresh refuses is refused under an automatic
  run too. The run bar says why.

## 5. The plans

Three plans, in this order. Each ends with the page live and the founder's word before the merge.

1. **Prices.** The scheduler (4.1) with `--no-schedule`, the live prices (4.2), the day's price
   record (4.3), the switch and the price interval with their file, their routes and the Settings
   block (4.5), and the page's points 1 to 14. The plan
   `docs/superpowers/plans/2026-11-27-automatic-refresh-prices.md`; live since 2026-12-01.
2. **Data.** The results check (4.4), the full refresh on a schedule with the first pull (4.5),
   the block's two other settings, the page's point 15 but its no-key sentence, schema 013. The
   plan `docs/superpowers/plans/2026-12-01-automatic-refresh-data.md`; live since 2026-12-01.
3. **Install.** `fairband setup`, the start at login on Linux, Windows and WSL2 (4.7), the
   README's Quickstart written again around it, and the Screen's no-key sentence of 4.6 point 15,
   which names the command. The plan
   `docs/superpowers/plans/2026-12-01-automatic-refresh-install.md`; built on the branch
   `worktree-automatic-refresh-install`, corrected after its acceptance's first five steps from
   the plan `docs/superpowers/plans/2026-12-02-setup-feedback-round.md`, and merged into main on
   2026-12-02; its acceptance (7, point 3) passed the same day.

## 6. Constraints

- **Keys.** The key is never printed, logged or stored outside `keys.toml`: not by setup, not in a
  unit file, not in a Run value, not in a command setup prints or runs, not in a progress line.
- **Vendor data.** No vendor answer in the repository; test fixtures are synthetic. The live
  prices' answers are not stored at all.
- **Tests make no vendor call and read no real clock.** The scheduler and the price read run on an
  injected clock and a vendor double.
- **Scratch servers.** A server started for a check, on a scratch store or a copy of the live one,
  runs with `--no-schedule`. Without it an empty store with a key starts 45,000 calls.
- **FMP's terms** forbid access "at frequencies… inconsistent with individual personal use". A
  read every 10 seconds, or every 5, for one user while his page is shown is a larger risk than
  one a minute; FMP decides, and the worst case is a restricted key. The founder accepts it
  (2026-11-27). The interval is a setting.
- **Plans.** Every call here is served on Premium and on Ultimate: `batch-quote-short`,
  `holidays-by-exchange`, `sec-filings-financials` and the calls of today's runs.
- **Windows** holds no time zone database for Python, so `tzdata` joins the dependencies and the
  session's hours are New York's through `zoneinfo` (the builder's choice, 4.2).
- **The brand book and the design system** change in the same commit as the page, each rule this
  design departs from named there: that where the price sits is said by a word (the Screen's
  column is a number, and the word stays in the filter and the hover); that a percentage carries
  one decimal at most (the day's change carries two); the two text tokens of 4.6 point 4; the
  colour of a price's move in the motion note; and `ScreenTable`'s note that sorting happens in
  the engine. The repository's archive holds patches the design system's own copy lacks (B-221);
  these join them.

## 7. Acceptance

Each plan is accepted on the founder's machine, the first two on a copy of his store before the
live one.

1. **Prices**, in a regular session: the Screen's price follows FMP's within three intervals with
   no press; the Day figure and price ÷ value move with it; the Price and the Day figure of the
   quoted rows stand on the live box in the session, and the boxes leave once the day's record is
   stored; a row that crosses a level joins or leaves the filter of its band; a table sorted by
   Day keeps its order true at each update; the snapshots' count does not grow during the session
   and grows by one a company after the close;
   with the page hidden for a minute the server makes no quote call; with the page hidden from the
   middle of the session until after the day's record, the page shown again shows the close and
   the header has Refresh prices again; the server's log stays small over the session, a price
   read that answers writing no line. The run also measures what the research could not: how far
   FMP's quote runs behind the market's clock, how often it changes, and the page's pause at an
   update in the founder's own browser.
2. **Data:** a company with a filing that day is refreshed by the hourly check with no press, and
   one with no new statement is not; on a copy whose last full refresh ended the day before, one
   day between full refreshes and a time of day two minutes ahead start a full refresh then (one
   that ended on an earlier date is due at once, 4.5); a store with no full refresh and a key
   starts one at the first tick. That
   last run costs about 45,000 calls and 1 GB, so it runs once, with the founder's word.
3. **Install**, on the founder's machine by his own hands, as he answered the plan's three
   questions on 2026-12-01, in the order of the plan's Task 8, step 4, which holds each step's
   expectations in full; the acceptance passes where every one of them holds. Where that step's
   expectations of what setup asks and shows differ from those below, set again after the
   corrections of 2026-12-02 (11), these hold. In short: first the machine's state is read and
   the server he runs by hand on port 8470 is stopped, since setup refuses to go on while a
   server it did not register answers there. On WSL2, `fairband setup` with `FAIRBAND_DATA_DIR`
   and `XDG_CONFIG_HOME` set to two empty folders, a no to the start at login and a no to the
   Claude Code question (a yes acts on his real home whatever the scratch folders) reaches a
   valued Screen with no press on the page, in this order: the questions (the key asked hidden
   and checked, the plan asked by its number, the start at login asked "when you log in to
   Windows"), with the keys file his alone in the scratch folder; the Claude Code question and,
   on the no, the commands printed; the server in the terminal with its log in the scratch data
   folder; the checking sentence, where the first read holds no run, then the two sentences of
   the download; the progress with its bar; the complete line; the page opened on Windows on the
   valued table; and the sentence that Fairband is ready; the key shows nowhere in the terminal.
   The first pull, about 45,000 calls and 1.2 GB, is seen there, since his own store is full
   ("ok option B"). Then on his own account, the two variables unset: setup keeps his keys file
   and, on his yes to the start at login, registers the unit, whose server answers and whose
   sentence names the interpreter it starts, turns linger on with `loginctl enable-linger` and
   the name `id -un` prints, adds on his yes a blank line, `[general]` and
   `instanceIdleTimeout=-1` to `.wslconfig` (the one line alone where `[general]` is there),
   every other line kept, and puts the Run value, read back as
   `"C:\Program Files\WSL\wslg.exe" -d <distribution> --shell-type none -- /bin/true`; then the
   Claude Code step. Where no full refresh is due, setup says the checking sentence, then after
   90 seconds that no download started, opens the page and says that Fairband is ready; where one
   is due, it says, after the checking sentence where the first read holds no run, the two
   sentences of the download and the sentence to keep this terminal open until the download
   ends, then the progress with its bar, the complete line, the page and ready. A restart of
   Windows, or `wsl --shutdown` and a sign-out,
   then a logon with no terminal opened: the page loads within a few minutes and still loads ten
   minutes later. Only that step shows the distribution staying up with no terminal: before WSL's
   next full start it stops after its last terminal closes, as setup says.
   `systemctl --user status fairband.service` and `wsl.exe --version` are recorded then, and with
   the unit's server running the Agents section's **Test** (or **Request research**) opens the
   research window; where it does not, the readout says so and this design documents the limit.
   `--remove` then takes the unit and the Run value away and stops the unit's server, and leaves
   linger and `.wslconfig`. On native Windows ("yes"), with every server in WSL stopped, since one
   answers on Windows' localhost too: a clone, `uv sync` and `fairband setup` in a Windows
   terminal with a yes to the start at login; the key asked hidden, the Run value and its
   sentence naming the `pythonw.exe` it starts, no console window that stays, `server.log`
   growing; the two sentences of the download, the sentence to keep this terminal open until the
   download ends and the progress with its bar; the terminal closed all the same in the middle of
   the first download, to see the server go on: `server.log` still growing and
   http://127.0.0.1:8470 still answering; the first pull to its end in a second
   store, the server still answering after setup has ended, the page loading after a sign-out
   and a sign-in with no terminal, and `--remove`, whose way to stop the server that still runs
   is tried in Task Manager. Last, he chooses the state he keeps: a start at login he keeps is
   set by setup run from the main checkout after the merge, since the unit and the Run value name
   the interpreter of the clone that ran setup; where he keeps none,
   `loginctl disable-linger <your user's name>` and the line taken out of `.wslconfig` by hand
   undo what `--remove` leaves. Native Linux is not tried ("no need to test on a Linux box"): the
   unit is the one WSL uses. A clean new Windows user is for later, before other people are told
   to install.

## 8. Left to the builder

- The shape of schema 013's table and the names of the new fields and routes.
- The probe's exact call (4.4).
- The values of the two text tokens (4.6 point 4), and how a saved list of columns is marked as
  having been given the Day column.
- Whether the highlight needs a second draw to end, or fades by itself.
- How a page that shows again gets live prices within one interval.

## 9. For the backlog, not this work

- A message in the owner's inbox when a company on a watchlist is valued again on new results.
- A full refresh that fetches only what changed, and the pruning of stored answers (B-228).
- The engine figures recomputed by the server during the day, once a minute.
- The price before the open and after the close; the chart's last bar from the live price.
- An automatic revalue after an upgrade that changes the policy or the method.
- The start at login on macOS.
- Fixed column widths for the Screen's table, if the pause at an update disturbs.

## 10. The research's facts

### 10.1 FMP (docs and 25 live calls, 2026-11-27, the market closed; 15 more, 2026-12-01)

- `batch-quote` answers about 1,000 symbols a call; the limit is the address's length (1,942
  symbols gave HTTP 414). Two calls cover 1,558 companies: 142 KB on the wire for `batch-quote`,
  30 KB for `batch-quote-short` (symbol, price, change, volume), about 1.2 seconds each. Premium
  serves both. A read every 10 seconds of a session with the short call is about 5,000 calls and
  75 MB a day, 1.6 GB a month, against 3,000 calls a minute and 150 GB in 30 days on the
  founder's plan (4.31 GB used); every 5 seconds, twice that.
- The quote covers the regular session alone; `batch-aftermarket-*` hold the rest. FMP's docs:
  "Nasdaq data is delayed by 15 minutes." How far a quote runs behind in a session, and how often
  it changes, were not measured.
- The WebSocket is on the Enterprise plan alone.
- `sec-filings-financials`: `from` and `to` required, at most 90 days, every filing with
  financials with the time the SEC accepted it; FMP's cycle is one hour; Starter and up. Measured
  in 15 live calls on 2026-12-01, for the build of part 2: `page` counts from 0; the rows come
  newest first, each `symbol` (in FMP's form, `BRK-B`), `formType`, `acceptedDate`
  (`YYYY-MM-DD HH:MM:SS`, New York's clock, from 06:00 to 22:00), `filingDate`, `cik`,
  `hasFinancials`, `link` and `finalLink`; a page holds 100 rows with no `limit` and 1,000 at
  most, a `limit` of 5,000 answering 1,000; a quiet day held 63 rows, a day of the November
  season about 2,500.
  `latest-financial-statements`: FMP's own `dateAdded`, about 25 days deep, Ultimate alone. FMP
  rewrites a period in place when the 10-Q follows the 8-K (seen on ADSK). The time from a release
  to FMP's statement was not measured.
- Bulk and Batch Delivery: Ultimate alone, CSV, about 70,000 rows a file, one call per 10 seconds
  per endpoint (a second call 3 seconds later gave HTTP 429), no "changed since" parameter; a bulk
  form exists for 12 of the 29 calls.
- `exchange-market-hours` and `holidays-by-exchange`: open or closed, with early closes, on every
  plan.

### 10.2 Other sites

- fiscal.ai, the founder's model, shows prices 15 minutes late too. Its statements arrive 3 to 7
  minutes after a release; FMP cannot match that.
- Quote pages and watchlists update by themselves at 1 second to 1 minute; a screener re-runs on a
  timer or on request. No site documents a tint on a changed figure or a live re-sort.
- A page on plain `http://localhost` is HTTP/1.1, where each open event stream takes one of the
  browser's six connections for the host. Chrome slows a hidden tab's timers to one a minute after
  five minutes. Asking on a timer, stopped while the page is hidden, fits best.

### 10.3 A server that stays running

- No comparable local app (Jellyfin, Home Assistant, Ghostfolio, Sonarr, Syncthing) holds the user
  in a terminal for a long first pull: the page opens and shows progress. Their schedulers live in
  the server.
- A start at login is the advised form on each system, not a system service. A Windows service
  runs in session 0 and could not open the research window.
- The founder's WSL before part 3's acceptance (2.6.1, systemd on, linger off) stopped a
  distribution after its last terminal closed. Microsoft: "systemd services will NOT keep your WSL
  instance alive." The four pieces of 4.7 are the documented way.
- The vendors' documents, read on 2026-12-01 for the plan of part 3 (its rulings 1 to 3), say
  what 4.7 rests on. Microsoft's, of WSL: `.wslconfig` reads `instanceIdleTimeout` under
  `[general]` from WSL 2.5.4, and at -1 no distribution is stopped when its last client ends;
  `wslg.exe` starts a program of a distribution with no console window. Microsoft's, of Windows:
  a logon task of the Task Scheduler for any user needs an administrator's rights, while a value
  in the user's own Run key needs none and shows in Task Manager's Startup apps, where the user
  can turn it off. systemd's `loginctl enable-linger`, with no user named, takes the owner of the
  caller's session and needs no root, and the user's manager then starts as the system boots.
  That holds in a desktop session; a WSL shell is in no logind session, so there the command with
  no user named ends with 1, while with the user's own name it ends with 0 and asks no password
  (both measured in part 3's acceptance on 2026-12-02; 11). Python's: `pythonw.exe` opens no
  console, and a program under it has no standard output. The plan's own reasoning, not a
  vendor's statement, set aside a shortcut in the Startup folder: made from Python, it needs the
  script host's COM object, whose future under the removal of VBScript Microsoft does not state.
  The build of part 3 tests the start at login on doubles; its acceptance (7, point 3) ran it on
  a real machine on 2026-12-02, on WSL2 and on native Windows, and not on a Linux without WSL (11).

### 10.4 The mockup's measures (headless Chromium on the founder's machine, 2026-11-27)

- One update of all 1,558 rows, from the new prices to the painted table: 0.30 seconds with the
  rows in place, 0.47 with every row moving; with the highlight off, 0.26 and 0.43. Writing only
  the changed cells: 0.37 and 0.74, no gain, since the browser lays out the whole table when a
  cell changes. Fixed column widths: 0.17 and 0.41. The 43 rows of one window: 0.015.
- A coloured price figure on the surface: 4.4 to 1 in the dark theme, 4.5 in the light; on the
  tint at its start 2.4 to 2.5; on a weaker tint 3.6 to 3.7. A figure in ink on the tint: 8.3.
- The Screen's read is 2.3 MB for 1,558 rows.
- Of the 1,344 companies with a band, 622 stand above 1.55 times their value and 59 below 0.45,
  the ends of the drawer's meter.

## 11. Decision log

The founder, 2026-11-27, on what this is:

- "One issue I have with Fairband is the need for the user to click refresh all or refresh prices.
  In other equity sites, this is seamless."
- "I am thinking the first pull of all companies should be done during the installation phase of
  Fairband vs. the user opening an empty page and having to click refresh all."
- "I would think a background process lives that pulls data from FMP if and when it's available and
  updates automatically."
- "Also for prices, other sites update prices without having to push a button. I am talking about
  non broker sites like fiscal.ai."
- "Prices being 15 minutes delayed is totally fine."
- "It seems websocket is only for the enterprise tier."
- On the full refresh every seven days: "I agree, let's have options in settings for when the
  weekly full refresh occurs enabling the user to change the 7 day clip and also change the time it
  occurs. We should have defaults."

The founder, the same day, on the mockup:

- On Claude's first call, no highlight at an update: "my view a price update needs a highlight,
  and it should show a price going up or down. Also, there needs to be a daily price percentage
  drop column in the screen. I also feel we should use color indicators for this."
- "My understanding is buy, hold, or trim are agent specific stances that I would think not change
  with price. What changes with price is the Price vs. Value." He is right; Claude had used the
  stance's words for the band word.
- "I like C and every 5 seconds." Later, on a price in colour too, the mockup's version D: "I
  agree with you on C."
- On the chip: "the colors are too much, and I want to move this column from being colored the
  same way as the prices and percentages." He asked for meters, saw a dot, a bar and steps ("I
  don't like any of the designs"), then a needle and a dial with the word or the number, chose
  the dial with the number, and then: "what about keeping things simple and just keeping the
  number for the screen, without the dial?"
- On a mark under the buy level (bold, a word, a dot): "no need for a symbol, just keep the number
  with no indicator."
- "I like the current screen value, i.e. 0.85x. Very clear and intuitive." On rounding first and
  choosing the word after, once he heard its cost: "ok fine".
- He chose a darker ground for the columns that follow the price, then took it back: "let's
  remove the dark column rule… I want things to be simple for the build and I don't want to add
  complication on column colors."
- On the sort, against Claude's advice that the order hold between updates: "ideally the rows
  move at every update based on their updated values."
- On a staggered update, his question: "fine, one update for all rows."
- On a table that draws only the rows in view: "I don't agree with your fix, we need to draw the
  whole page." On the pause that follows: "what is the issue if it costs 0.3 or 0.5? Is that a
  big deal to begin with?" It is not, and Claude said so.
- On the chip leaving the Research tab's card, and the day's change in colour on the company
  page's head: "Yes agree", twice.
- "Set the default at 10 seconds to begin with. I can change that later in settings if I don't
  like it. Proceed please."

Claude's rulings, each open to the founder: the scheduler inside the server; the page's asking
driving the price reads; live prices in memory with one stored price refresh a day; the tools
reading records alone; no live exchange rate; the results check on the filings list with a probe;
a company under research held out of that check's refresh; the settings kept outside the policy;
the switch; Refresh prices out of the header; the move's colours on a price cell after a run too;
the hover on the number; the first pull's sentence; the order of the three plans.

A builder's read of this document's first form, 2026-11-27 (an independent agent, with the
repository open), left seven questions; each is answered above. It found one contradiction: the
first draft said that an agent's run of the whole screen keeps the tables' ink, and it fades them
(`controls.js`; the refresh experience design, 4.1). 4.6 point 1 keeps that rule and exempts the
scheduler's runs alone.

A second builder's read, the same day, at the founder's word ("I suggest a reviewer agent read
the document again since we updated it"), tested 4.2 and 4.6 against the code and left nine
points; each is answered above. Three corrected Claude's own statements. Only P/E and forward P/E
can follow the price from a row: the market cap, the drawdown and the three price changes rest
on the last full refresh's figures, and no price refresh moves them (4.2). The founder: "I am
fine that they don't update with the price"; they are no backlog item. The band word is the
ratio against the policy's written edges, not against the levels over the value, so each row
gains its edges (4.2). And the draft made the open company's detail the engine's `reprice` while
its non-goals kept the engine figures as of the record: the detail now shows the row's five
figures and no result is rebuilt outside a refresh. The others: the two text tokens and the two
decimals against the brand book (4.6 point 4); a saved list of columns (point 4); `0.85x` with
the brand book's suffix (point 5); the day's record never taken once the next session is open
(4.3); the acceptance of the full refresh's time (7); a 429 on a live read (4.2).

The build of part 1, the prices, 2026-11-27, decided nine things this document did not say or
said otherwise; where the body covers one, it now says it. The session's hours come from FMP's
`holidays-by-exchange`, the closed days and the early closes from 7 days before the New York day
to 14 days after it, over New York's regular hours through `zoneinfo` and a new dependency,
`tzdata` (4.2, 6): `exchange-market-hours`, which the first form named, gives today's hours alone.
The 7 days back are there because the day after a holiday the newest close must still be read on
the holiday's calendar; a reviewer found the plan's first window, which began on the day itself,
wrong. The scheduler's thread alone asks FMP for the holidays (`Sessions.calendar`); a request
reads the calendar the server holds (`Sessions.held`), so no request asks FMP for the holidays:
an ask of `/api/prices` still starts the read of the prices where one is due, on a thread of its
own, and a read with `live=1` calls FMP for nothing. The server keeps the last session's prices
after its close, so the page does not fall back to the day before's record in the minutes before
the day's record lands (4.2, 4.6 point 13): the build first kept them until the next session
opened, and the final review found that they then hid the stored close all evening, all weekend
and the next morning wherever the page had last been shown before the close. They now stand
until a `price` or `full` run that ended `done` started after their read, or until the next
open, whichever comes first, and the page reads its rows again once as live prices turn off.
The Overview's forward
P/E follows the live price too, as the drawer's and the Screen's do, since the page never shows
two figures for one thing; 4.2 named the drawer alone. After a run's end the Price vs value cell
takes the grey tint where its number changed, not only where its word did; a price update still
marks the price cell alone (4.6 point 3). The company page's head colours the arrow before a price
that moved, and its tint stayed grey until the founder's decisions of 2026-11-28 below took it off
(4.6 point 13). The Settings block saves the number as the
reader leaves the field or presses Enter, and shows the result of the newest save alone (4.6 point
16). The agents' tools are unchanged in code, but two of their answers gain the keys the page's
reads gained: a Screen row carries `edges` and `dayChange`, and a running refresh's progress
carries `automatic`; after the final review the Screen's answer carries `pricesAt` too, the time
of the held prices it laid on its rows (null for a tool, which sends no `live=1`), by which the
page lays its last price answer on a read that lands after it at older prices, and moves the
baseline of a run's end to a read's own prices where they are newer than that answer or the page
holds none, so a run's count and tint take no live move as the run's; in such a read a stored
price that the run moved for a company with no live quote goes unmarked (4.6 point 14, B-334).
And the plan first wrote the rule for the day's record, that no session has opened since the
close, as a test against the first open after the tick, which is always later, so it would have
started a record inside the next session; it was corrected before the build, and 4.3 was right.
The founder then looked at the built Screen on a mockup and decided two changes on 2026-11-28.
The live box: "I want the price and day columns to be highlighted during trading, and the
highlight going away after the close." He chose the mockup's version A, one grey box for both
columns and none in the change's colour (4.6 point 11), and the two text tokens stepped once more
so they read on it (point 4). The arrow alone: "I don't like the background color change when a
price is updated (teal or terracotta), just use the up and down arrows, and increase how long it
stays slightly." The tint of the move's colour left the price's cell, at a live update and after
a run's end, and so did the grey there; the arrow stays 3 seconds, at full strength for 2.5 and
fading in 0.5, on the Screen, a watchlist and the company page's head, and every other changed
figure keeps the grey tint of 1.2 seconds (points 3 and 13). As built, the box leaves at any read
of the records, served at no held prices, the restart of the server inside a session included,
and comes back with the next answer of live prices: the task review found the brief's rule, every
row the last live answer quoted, too wide for a figure that is no longer a live quote (B-334).

Part 1's acceptance ran on Monday 2026-11-30, a regular session, on a copy of the founder's store
(7, point 1): the branch's server on the copy with the schedule at its defaults, a headless
Chromium on the Screen at the open and over the close, and the founder's own Chrome beside it.
Every point passed. Live prices came on 3 seconds after the open with no press, each of the 1,558
companies was quoted 10 seconds later, and the first moved prices showed 10 seconds after that. At
10 seconds between reads an update moved 915 of the 1,558 prices (the median of 120 updates) and
at 5 seconds 731 (of 59). The page's own figures at a live price equalled the server's rows at the
same prices on all 10,906 figures compared; 39 companies stood under another band word than at
their record, and one of them, tried in the filter, stood under its new word and not under the old
one. The boxes stood on the 3,116 cells of the quoted rows through the session, were still there 6
seconds after the record's end and gone 16 seconds after it, and Refresh prices came back with the
record. The snapshots' count was the same at the start and 5 minutes before the close, and 1,558
higher after the record, which the scheduler started 30 minutes and 12 seconds after the close and
which took 29 seconds. With the founder's page hidden for 100 seconds the server took no price
request. His tab, hidden from the middle of the session until after the record, showed the close,
no box and Refresh prices in the header; a page opened after the record showed the same, and the
company page's head "close 30 Nov 2026". The log grew to 173 KB in 8 hours and 13 minutes, all but
25 of its 2,459 lines request lines, with no line for a price read and the key hidden in every
line.

The measures the research could not take. FMP's quotes on the founder's plan run with the market,
not 15 minutes behind it: the first new prices came 9 seconds after the open, and the full quote's
`timestamp` was 1 to 2 seconds old at the median. Once the feed stood still for about 65 seconds,
and the page showed six updates with no change and no sign of it. The page shows a price about 12
seconds after the market at 10 seconds between reads and about 7 at 5, since an answer carries the
read before it (4.2). After the close FMP's prices went on moving for 2 minutes, stood still, and
moved again from 15 minutes 35 seconds to 18 minutes 5 seconds after it, up to 757 prices in one
read; the record held 26 prices other than the last live read's, and FMP's full quotes 17 minutes
after the record equalled it on all 1,558. So the two waits after the close, 20 minutes for the
reads and 30 for the record (4.2, 4.3), stay as they are though the feed is not late: a record
taken 15 minutes after the close would not hold the close. The page's pause at an update, in
headless Chromium with all rows drawn: 3 of the session's 180 updates watched had a task over 50
ms, the longest 89 ms, and over the close the longest was 95 ms. The founder, on the same page in
his own browser: "Everything looks ok and operating as it should". Two longer tasks came with the
record's run, 1,071 ms as the page first drew it, while the server valued the 1,558 companies on
the same machine, and 190 ms as the page read its rows again at the run's end; which of the page
and the machine's load caused the first was not separated.

Three things the run showed that this document does not say, none of them changed. A page shown
after hours in which no page asked first draws the read the server held, 4 hours and 44 minutes
old in the run, under that read's time in the status line, for one interval: the server reads
only when a page asks (4.2). One company's quote was ten days old at FMP, and its row stood on the
live box as a price of the day through the session, while its record kept the older date. And the
sentence "Quotes run up to 15 minutes behind the market" (the hover, the company page, the README,
the Methodology page) holds as a limit, while on the founder's plan the quotes are current. The
second stage that 7 names, the same session again on the live store, was not run. The founder
asked "We already did this no?", and Claude advised against the repeat: the merge is a
fast-forward of the code the copy ran, the copy held the live store's data, and the schedule's
defaults are the settings the copy ran at. On his word, "Merge and push", the live server
restarted on the merged code on 2026-12-01, six hours after the close, and its scheduler took the
record of that session at its first tick, with no press: 1,558 snapshots more in 24 seconds, one a
company. In a record taken that late one company's quote was of the hours after the close, and
its price took the date 2026-12-01, the quote's time read in UTC; on the copy, the record taken 30
minutes after the close held no such quote.

The build of part 2, the data, 2026-12-01, from the plan
`docs/superpowers/plans/2026-12-01-automatic-refresh-data.md`. The founder said "yes proceed" to the
writing of the plan and "go" to the build, which accepted the plan's six rulings as written; where
the body covers one, it now says it. (1) An interrupted full refresh is due again at once: 4.1 said
that a run that ended `interrupted` waits 60 minutes and 4.5 that an interrupted first pull is due
again at the next start, but the server marks a run so only as it starts again, so 4.1's hour would
begin at that start and 4.5 could never hold; 4.5 wins for the full refresh, and the price record
keeps part 1's rule (4.1, 4.5). (2) The 72 hours of 4.4 count from the SEC's acceptance, and every
candidate is probed once: a filing found days late is probed once and not 72 times, nor dropped
unseen. (3) A check probes 150 companies at most, the longest waiting first, the others at the next
check, so one check holds the scheduler's thread for a few minutes at most. (4) The no-key sentence
of 4.6 point 15 moves to part 3, which builds `fairband setup`, the command it names. (5) The status
line names a scoped run the results check started as it names any scoped run: the record holds no
mark of who started a run (4.6 point 1), and the line is how the reader sees that new results came.
(6) The names section 8 left to the builder: the values `full_days` and `full_time` of
`schedule.json`, the tables `results_checks` and `results_candidates`, and the FMP client's
`filings_with_financials`. The facts of `sec-filings-financials` were measured in 15 live calls the
same day (10.1): `page` from 0, the rows newest first with their eight fields, `acceptedDate` on New
York's clock between 06:00 and 22:00, 100 rows a page with no `limit` and 1,000 at most, 63 rows on
a quiet day and about 2,500 on a day of the November season; so a check asks for pages of 1,000
rows, 40 at most, room for 40,000 rows. The build then decided seven more things the plan did not
say or said otherwise; each is in the body. A check asks from the day before New York's day of the
last check's end, still 7 days back at most, not from the day of the last check: FMP lists a filing
up to an hour after the SEC accepts it, and a query whose last day was 6 November held rows
accepted until 21:31 on that day while one day's rows all carried that day as their `filingDate`
(whether `from` and `to` are read against the acceptance or the filing date was not separated), so
a filing accepted late in the evening and listed after midnight, or one a first check after
midnight missed when its call failed, would be missed (4.4). A check under way as the server stops
starts no refresh; its drop and its record still run, as the scheduler starts no run after its stop
(4.4). A check that raised, and so recorded nothing, is not run again for 60 minutes, kept in
memory, so a fault at its last step does not repeat every vendor call each minute (4.1). A vendor
fault on a probe ends the probes of that check only where it is not tied to one company, with no
status or a 401, 403 or 429; any other status is that company's own, which is marked probed and not
confirmed while the probes go on: as the plan wrote it, one company whose probe always fails
stopped every later check's probes, since it was never marked probed, sorted first and was never
dropped (4.4). The stored rows a probe is compared with pass over a row whose date is no text, and
the two dates are compared only where both are text, so an odd stored row cannot stop a check at
each tick (4.4). The scheduler reads the computer's clock as a fixed offset, not as a zone with
rules, since the standard library gives no portable name of the computer's zone and no test may
read it: in a zone with a clock change, where the change falls between the last refresh's end and
the tick, a refresh that ended within an hour of midnight can be due one date early or late, and a
cancelled one can be held a day longer on the night of the change; the count of three tries is kept
as a wall time, so a clock change does not start it again, which a review found it did as first
built (4.5). And the Screen is drawn again as a run is first seen and not as it leaves, so the
first pull's sentence stays until the read at the run's end lands: drawn again as the run left, as
the plan had it, it showed "No snapshots yet. Run a refresh." for a moment at the end of the
download, which reads as a failure (4.6 point 15). One fact for the merge: the live store's last
full refresh ended on 2026-11-18, so the live server starts a full refresh at its first tick on
this code, about 45,000 calls and 30 minutes. Part 2's acceptance (7, point 2) made vendor calls
with the schedule on at each step, so it waited for his word; its readout is the last paragraph
of this section.

The final review of part 2, 2026-12-01, found six faults, corrected before the merge; each is in
the body. (1) A full refresh is due once the clock has reached T on its due date, and stays due
until one ends `done`: as built from the plan, it was due only in the part of each day at or after
T, so a computer never on at 23:00 never ran one, against the rule the founder agreed (4.5). (2) No
results check is due before a full refresh ended `done`: after a first pull the reader cancelled,
or one that failed past its universe, a check confirmed every company with a filing and started
scoped refreshes of up to 150 companies an hour, each refused for want of deciles (4.4). (3) A
results check under way asks the switch with the server's stop: read once as the tick began, a
switch turned off during a check still let its probes run and its refresh of up to 150 companies
start, against 4.1's "the scheduler starts nothing" (4.1, 4.4). (4) A `schedule.json` the server
cannot use keeps the switch off where it holds `automatic` as `false`: every value took its
default, so a slip of the hand in another value turned automatic updates on and started a due full
refresh of about 45,000 calls (4.5). (5) The Screen keeps the first pull's sentence, once drawn,
until a read of the rows lands or fails: another draw before that read, or a price record that
followed the download inside one read of the refresh's state, showed "No snapshots yet. Run a
refresh." (4.6 point 15). (6) A check asks the stop before each page of FMP's list too: the server
that stops closes the client under the check, and a page read on it then raised past the vendor's
fault and logged a failed tick at the shutdown (4.4).

Part 2's acceptance ran on 2026-12-01 on the founder's word ("yes proceed"), with the market
closed, on two scratch stores with the schedule on and a scratch config folder whose keys file
was a link to his own (7, point 2). Every step passed. On a copy of his store, with 30 days
between full refreshes so that none was due, the first tick ran a results check with no press:
28 seconds and 109 calls, one page of 281 filings and the probes of the 54 companies of the
universe among them. It confirmed 45 and started one scoped refresh of those 45 as the
scheduler's own, 66 seconds and about 1,300 calls, every one valued; 5 stayed waiting and 4,
whose filing was more than 72 hours old, were dropped after their one probe. Of the refreshed
companies read afterwards, four held a new quarter and one the quarter it had, filed again a
week later. While that refresh ran the Screen kept its ink, drew no layer, and showed the run
bar and Cancel. The next check came 61 minutes after the first one's end, asked from the day
before, took 3 seconds and 11 calls, marked the 45 `refreshed` and started nothing. Then 13 days
between full refreshes and a time of day two minutes ahead, put through `PUT /api/schedule`:
the tick before that time started nothing, the tick 15 seconds after it started the full
refresh, with no press and no restart, and the Screen kept its ink. It was cancelled after 40
seconds and about 1,860 calls, and no tick of the next 56 minutes started another. On an empty
store with the key, the first pull started in the second the server answered, and a page opened
then drew its sentence within 8 seconds, over the run bar. The pull took 19 minutes 19 seconds,
about 45,500 calls and 1.2 GB; the sentence stood through it and for 3 seconds after its end, until
the read of the rows landed with 1,570 rows, 1,330 of them valued. The tick after it ran that
store's first check: 54 companies probed, none confirmed, no refresh. No line of either
server's log held the key unhidden, and the copy's page logged no error. On his word, "merge and
push", the live server restarted on the merged code the same day, took its store to schema 013,
and started the full refresh in the second it answered, its last one having ended on
2026-11-18: 23 minutes 17 seconds, 1,567 of 1,570 companies valued and 3 failed. The tick after
its end ran the live store's first results check, which probed 54 companies, confirmed none and
started nothing.

The build of part 3, the install, 2026-12-01, from the plan
`docs/superpowers/plans/2026-12-01-automatic-refresh-install.md`, on the branch
`worktree-automatic-refresh-install` (the commits f265dac to 316a90a, 6,358 tests, then the
documents and the look), merged into main on 2026-12-02. The plan made eight rulings, Claude's,
each open to the founder; the body now says each (4.7), and the documents they rest on are in
10.3. (1) Windows starts Fairband from a value of the user's Run key, not from a shortcut in the
Startup folder nor from a logon task: a shortcut made from Python needs the script host's COM
object, whose future under the removal of VBScript Microsoft does not state, a logon task for any
user needs an administrator's rights, and the Run value needs neither and serves Windows and WSL2
alike. (2) On WSL2 that value runs `wslg.exe`, which opens no console. (3) `instanceIdleTimeout`
goes under `[general]` of `.wslconfig`, from WSL 2.5.4, on a second yes, and setup never runs
`wsl --shutdown`. (4) Setup checks the key with one call before it writes it, so a wrong key does
not show as three failed downloads. (5) Setup refuses to go on where a server it did not register
answers: the server reads its key once, at its start, so it would not read the new one; and a
second server would have marked the first one's refresh interrupted before it failed, which
`serve`'s check of its port now prevents (4.7). (6) `--remove` takes the unit and the Run value away
and leaves linger and `.wslconfig`, settings of the system, the second shared by every
distribution, and says so. (7) A server with no console writes `server.log` in the data folder.
(8) macOS and a Linux with no systemd user session get no start at login, and setup does every
other step. The founder answered the plan's three questions on the acceptance the same day (7,
point 3). A clean account: "ok option B", the first pull on scratch folders and the start at
login on his own account, a new Windows user later. Native Windows: "yes". Native Linux: "no need
to test on a Linux box", and "The focus now is covering windows in its 2 flavors."

The build then decided what the plan did not say or said otherwise; each is in the body (4.7).
The unit carries `RestartPreventExitStatus=3`: `serve` ends with 3 where its port is taken, and
a restart every 5 seconds would never end. The unit refuses an interpreter's path
that holds a dollar sign or a control character, and carries the data folder as an absolute path,
since a user unit does not run in setup's folder. A Windows program's output is read as UTF-16
where it is UTF-16 (`wsl.exe`, `cmd.exe /u`), so a user name outside ASCII is kept. A server of the
registration is started again only where setup wrote the keys file in this run: a kept key
restarts nothing, since a restart interrupts a refresh under way. Where setup's environment holds
the folders' variables on Windows, setup says that the account must hold them too, since a Run
value carries no environment. The Claude Code step comes before the first download's progress, not
after it as 4.7 first ordered them, since the download takes 20 to 70 minutes and a user may close
the terminal; setup makes the folder that holds the playbook's link where it is missing. The end's
sentence follows how the first download ended: a failed one is not called ready. What setup says
of the download depends on the system, where 4.7 said the terminal could be closed after a yes: on
Windows it goes on if the terminal is closed; on Linux while the user stays logged in; on WSL the
user keeps one WSL terminal open until it ends, since WSL stops a distribution once its last
terminal closes. Where the key comes from `FAIRBAND_FMP_KEY` the start at login is not
offered, since a server started at login cannot read that variable and a key is never written into
a unit or a Run value; and where the server's state says it holds no key, setup says so and does
not say ready. On Windows setup refuses to go on where any server answers, since Windows gives no
way to tell whose it is or to stop it. The task review found that the acceptance as first written
expected the server on WSL to answer a minute after every terminal closed, before any restart,
which the build itself says fails until WSL's next full start, and did not stop the server run by
hand, which setup refuses to run beside; 7, point 3 and the plan's Task 8, step 4 now stop that
server first and look for a server with no terminal only after a restart of Windows and a logon.

The final review of the branch, the same day, found three important faults and a list of small ones,
corrected in one wave (cf3a41c, 6,387 tests, then the documents); each is in the body (4.7). (1) On
WSL the Run value is put only where `instanceIdleTimeout=-1` stands in `.wslconfig` after its step,
and one an earlier setup left is deleted otherwise, since without the line the distribution started
at logon stops about 15 seconds later and can cut a refresh its first tick began; each case's
sentences now say what is true of it, the unit's own sentence on WSL no longer says "Fairband will
start at login", and where linger fails no sentence after its own says that Fairband starts at
logon. (2) On WSL the unit carries setup's `PATH` and `WSL_DISTRO_NAME`, since the user manager has
neither and its server would find no `wt.exe` to open the research window. (3) The Windows start
asks to break away from setup's job and tries once more without it where the job refuses, since a
job of `uv` or of a terminal may end the server with its parent. (4) The acceptance gains the
research window under the unit's server, the unit's status and the WSL version after the restart,
the Windows terminal closed in the middle of the first download, and the start he keeps set from the
main checkout after the merge, with how to undo linger and the line of `.wslconfig`. (5) The unit
gains `StartLimitIntervalSec=60` and `StartLimitBurst=5`, since a server that fails at every start
was started again every 5 seconds without end. (6) Each registration's sentence names the
interpreter it starts, since setup run from a second clone points the start at login there without a
word. (7) A Ctrl-C at the `.wslconfig` question says that Fairband may already be set to start at
login and that `--remove` takes it away, since the unit is registered and started by then. (8) A Run
key that cannot be read where setup asks whether the start at login is set is said and taken as not
set, since its fault went uncaught. (9) Where the folder of `wslg.exe` cannot be asked, the value
names its usual place and says so, since "wslg.exe was not found" was untrue there and its line by
hand started `wsl.exe` and its console. (10) A `.wslconfig` that is a symbolic link is left alone,
since the write through a temporary file replaced the link with a file; a Run value that reads back
otherwise is deleted before the line to set it by hand, since an unquoted path in it is ambiguous;
and `cmd.exe` runs with `/d`, since it ran the user's AutoRun. (11) The test that writes the real
Run key runs in the CI alone, since it wrote the Run key of any Windows machine that ran the suite.
(12) "The first download failed." replaces "ended failed", which read badly; and on Windows the
sentence of a server that already answers says that one inside WSL is stopped there, since it named
`pythonw.exe` alone. The acceptance of part 3 (7, point 3) ran with the founder, by his own hands,
since it changes his machine and a full stop of WSL ends every terminal; its readout is in the
last four paragraphs of this section.

The acceptance of part 3 by the founder's hands, 2026-12-02, on WSL 2.6.1.0 and Windows
10.0.26200, found two faults in the start at login on WSL, corrected from the plan
`docs/superpowers/plans/2026-12-02-setup-feedback-round.md`, Task 1; each is in the body (4.7,
10.3). (1) `loginctl enable-linger`, run by setup with no user named, ended with code 1: with no
argument logind takes the owner of the caller's session, and a WSL shell is in none
(`/proc/self/cgroup` reads `0::/init.scope`, `XDG_SESSION_ID` is empty). On his machine
`loginctl enable-linger` with his user's name ended with code 0 and asked no password. Setup now
names the user `id -un` prints, and runs no `loginctl` where that name cannot be read or is not
one word of a Linux user's name, so a word that starts with a dash never reaches it. Where linger
is not on, setup says why and, where the name was read, the command that turns it on by hand,
puts no Run value and deletes one an earlier setup left (B-339's first leftover, now out of that
row), since the distribution started at logon would start the unit for no longer than the value's
session lasts, or none. (2) At the Windows logon a message box showed `wslg.exe`'s usage text,
and no server ran until a WSL terminal opened. Microsoft's public source of WSL
(`src/windows/common/WslClient.cpp`, `WslgMain`) gives the cause: `wslg.exe` accepts
`-d`/`--distribution`, `-u`/`--user`, `--cd`, `--shell-type <standard|login|none>` and `--` alone
and refuses any other word that starts with a dash, and `--exec` is a word of `wsl.exe` alone.
With the value `"C:\Program Files\WSL\wslg.exe" -d Ubuntu --shell-type none -- /bin/true`, set by
hand, a restart of Windows showed no message box, systemd started `fairband.service` 12 seconds
after WSL's kernel with no terminal opened, the server ran as one process for the 14 minutes
before the first terminal, and the **Test** button opened the research window; setup now puts
that form. The value with `wsl.exe`, where `wslg.exe` is not found, keeps `--exec /bin/true`,
which `wsl.exe` knows. The same source says, at the socket that starts the distribution's init,
that WSL's init starts systemd only when the first session is made, so a distribution that
Windows only touches runs no unit: the value's command, that first session, is what starts
Fairband at the logon.

The founder gave three requests at the same acceptance, 2026-12-02, on what setup asks and shows,
built from the same plan, Task 2 (`install/flow.py`); each is in the body (4.7). (1) The page and
the download: "the page should not open after answering the 'Start Fairband when you log in?
[Y/n]'. the loading of data should happen in the terminal with no page opened yet. the terminal
should mention it is fetching company data, and it should show the count or a progress bar"; "that
fetch should only be in the terminal, and the page should not open yet until after the setup is
complete ... its confusing to the user that you open a page, but the terminal still has setup
questions that need to be answered"; "you can show the count and a progress bar together if that
works"; and "the page should be opened after all answers in the terminal have been supplied so
that the user's attention is not split between the page and the terminal." 4.7 had opened the page
as soon as the server answered, so that it showed the first pull's sentence at once, and asked the
Claude Code question after it, before the download's long wait, which a user may not stay for. He
overruled that order. The Claude Code question now comes before setup starts the server in the
terminal, starts one again or follows the download (a registration made at the question of the
start at login has started its server already), so every question is answered first, and the page
opens once the progress has ended: on a download that ended, whatever its status, or on none
within 90 seconds; not where the server holds no key or stops answering, nor at a Ctrl-C. The
terminal says that Fairband is fetching company data, that the page opens when the download ends
and how long a full download takes on each plan, then draws the count with a bar of 20 characters
and the percent, both rounded down, ASCII alone and at most 79 characters, so the line fits an
80-column terminal and a Windows console's code page. On the sentences that then said what
becomes of the download on each platform and the address to open if the terminal was closed, he
asked: "why not say something simple like please keep this window open until the download is
complete or something to that effect?" Where the server runs apart from the terminal, setup now
says in their place, on every platform, after how long a full download takes, one sentence, "Keep
this terminal open until the download ends.", since on WSL the distribution stops with its last
terminal and elsewhere the page opens by itself only while setup runs. While no full run is seen it
says that setup checks whether a download is due, which takes up to 90 seconds: the scheduler ticks
once as the server starts and then every minute (4.1), so a server that setup just started has most
often begun a download that is due by setup's first read, and the wait of 90 seconds for a full run
to show covers the next tick of a server that ran before setup began; the terminal would otherwise
be silent for that wait, with no page open. Where none comes within 90 seconds it says that no
download started. A Ctrl-C at the Claude Code question says "Setup stopped." alone where no server
runs apart from setup, and that the server goes on running where the start at login runs one. The
same step showed the last line
stay at `valuing 1,553 of 1,576`, short of the full count, since the run ended between two reads:
a run that ended `done` now ends on `download complete  [####################] 100%`, drawn in
place of the last line. (2) On "Your FMP plan, ultimate or premium [ultimate]:": "its not clear
to the user what the input options are, is it possible to make it clear?" Setup now says the
plans as a numbered list and asks "Type 1 or 2, then press Enter (Enter alone means 1):"; a plan's
name is still taken in any case, and any other answer says "Type 1 or 2." and asks again, without
the list. (3) On "Start Fairband when you log in? [Y/n]:": "the question here is not clear ... Be
specific, say when you login to windows." The question now names Windows on Windows and on WSL2,
whose start at login is set for the Windows logon, and this computer on Linux.

Part 3's acceptance ran on 2026-12-02 on the founder's machine and, but for step 1, by his own hands
(7, point 3), in the eight steps of the plan's Task 8, step 4: Windows 10.0.26200.9974 and WSL
2.6.1.0, with WSL's kernel 6.6.87.2-1 and WSLg 1.0.66 (`wsl.exe --version`, read at step 4), and the
distribution `Ubuntu` with systemd 255. The two faults that steps 3 and 4 found, and the founder's
requests, are the two entries before this one. Step 4 passed at its second restart of Windows, and
steps 6 and 7 passed. Step 1: on his word Claude read that no refresh ran, his store's newest run,
221, having ended `done`, and stopped with SIGTERM the server he had started by hand on port 8470,
which ran apart from any terminal; the port was then free. Step 2, setup in a WSL terminal on two
empty scratch folders, with a no to the start at login and to the Claude Code question, ran the
first download in the order built then: run 1, a full refresh, ended `done` in 18 minutes 38 seconds
(03:05:41 to 03:24:19 UTC), and left a store of 1,278,935,040 bytes and a `server.log` of 6,928,527
bytes in the scratch data folder. The server held the key (`fmpKey` true), the keys file was of mode
600 in a folder of mode 700, and the key showed nowhere in the terminal, whose question showed
nothing typed. The terminal said where the key was saved, that the server ran in it and where its
log was; on the no it printed Claude Code's three commands (`claude mcp add`, `mkdir -p`, `ln -s`);
it drew the progress in place, said "Fairband is ready at http://127.0.0.1:8470" and that Fairband
ran in it until Ctrl-C, and at Ctrl-C "Fairband stopped." and "Start it again with: uv run fairband
serve". Its last progress line stayed at `valuing 1,553 of 1,576`, short of the full count, since
the read every 2 seconds missed the run's end, which the complete line now mends; and the page
opened before the download ended, which his first request changed. Step 3, setup on his own account
with the two variables unset, kept his keys file on a no to replacing its key; wrote, enabled and
started the unit, whose server answered on port 8470 on his store with its key and whose sentence
named the main checkout's interpreter from `~`; added on his yes a blank line, `[general]` and
`instanceIdleTimeout=-1` at the end of `.wslconfig`, every earlier line kept; put the Run value and
read it back; left Claude Code's registration, which `claude mcp add` said was there, and the
playbook's link, which was there too; and said ready with no download. Its `loginctl enable-linger`
ended with code 1 and `/var/lib/systemd/linger` stayed empty, so the Run value's sentence left out
"and Fairband in it"; on his word Claude then turned linger on with his user's name. The page opened
before the Claude Code question there too, as he said again.

Step 4, a restart of Windows and a logon with no terminal opened, failed at its first restart, about
09:10 (this step's times are the machine's local time, UTC+3): at the sign-in a message box showed
`wslg.exe`'s usage text, and no server ran until his
first WSL terminal. WSL's kernel started at 09:10:27 and its instance a second later with no
session; systemd started only at second 870 and `fairband.service` at second 876.75, at 09:25:03, 6
seconds after that terminal made the first session (`ps`, `dmesg`, `journalctl -b`,
`systemd-analyze`). On his word, with a limit agreed with him of one more restart, after which
Claude would advise taking the start at sign-in on WSL away if no server ran at the sign-in, Claude
ran `wslg.exe -d Ubuntu --shell-type none -- /bin/true` once from the WSL shell, which ended with
code 0 in 0.09 seconds with no output and no message box, and set the Run value to that command,
with `wslg.exe`'s full path, by hand with `reg.exe add /f`; it read back the same. The second
restart passed; in his words, "I performed the steps, all seems to be in place and working". WSL's
kernel started at 09:45:18 and `fairband.service` at second 12.89 (09:45:30); the server ran as one
process from then on, with no second start line in the journal, and no terminal was opened for 14
minutes. A `claude` process of the research launch started at 09:59:47, from the **Test** button, so
the unit's server opens the research window; his first terminal opened at 10:00:09. Step 5,
`fairband setup --remove`, by his hands before the corrections were built, passed. It said "Fairband
will no longer start at login: the systemd user unit fairband.service is stopped, disabled and
deleted. The value Fairband of your Run key is deleted, so Windows no longer starts the distribution
at logon. Linger and the line in .wslconfig are left as they are." Read after it, the unit's file
was gone and no server answered on port 8470, and his user's linger entry stayed; the Run key was
not read then, and at step 7 setup found the line of `.wslconfig` still there.
Between steps 5 and 6 the corrections of the two entries before this one were built from the plan
`docs/superpowers/plans/2026-12-02-setup-feedback-round.md` (the commits 4db2e99 to 2d6e0c0, 6,442
tests), and steps 6 and 7 ran on them.

Step 6, setup on native Windows in his Windows account, from a clone of the pushed branch at
2d6e0c0, passed, with one part not shown. In his words: "all worked as described, when I signed back
in and opened the browser, the server was still downloading the data". Setup asked the key hidden
and the plan by its number (he answered 1); said where the key was saved; asked "Start Fairband when
you log in to Windows? [Y/n]:" (he pressed Enter); and said that the Run value starts the
`pythonw.exe` of the clone's virtual environment, "which opens no console window", where its log is,
and "Task Manager's Startup apps can turn this start off." On a no to Claude Code it printed the
three commands (`claude mcp add`, `cmd.exe /c mkdir`, `cmd.exe /c mklink /J`); then it said
"Fairband is fetching company data now. The page opens when the download ends.", how long a full
download takes and "Keep this terminal open until the download ends.", and drew
`fetching 188 of 1,579  [##..................]  11%`. He closed the terminal on purpose, and the
page still loaded; after a sign-out and a sign-in with no terminal opened, the page loaded and the
download ran; and `--remove` said that the Run value was deleted and that a server that still runs
is ended as `pythonw.exe` in Task Manager, which worked. The store's own record, read from WSL: run
1, full, started at 13:45:46 UTC and was closed as interrupted in its fetch at 13:49:58 UTC by the
server the sign-in started, whose first tick started run 2, full, at 13:49:59 UTC; run 2 was still
marked running in its fetch when that server was ended at about 13:54 UTC, and the store held about
0.57 GB. Step 7, the state he keeps, ran at about 17:34 local time from the main checkout at
2d6e0c0, into which the branch had been merged by fast-forward on his word, and passed: he kept the
start at login on WSL, after he had turned linger off by hand (`loginctl disable-linger`) so that
setup had to turn it on. Setup asked "A keys file is already at ~/.config/fairband/keys.toml.
Replace its FMP key? [y/N]:" (no) and "Start Fairband when you log in to Windows? [Y/n]:" (yes);
wrote, enabled and started the unit, its sentence naming the main checkout's interpreter; said
"Linger is on for your user: systemd starts Fairband when this distribution starts, with no terminal
open."; said that `.wslconfig` already held the line under `[general]`, and asked nothing of it; and
put the Run value `"C:\Program Files\WSL\wslg.exe" -d Ubuntu --shell-type none -- /bin/true`, the
string that passed step 4's second restart, so no further restart was asked. On a no to Claude Code
it printed the three commands, then said "Checking whether a download is due. This takes up to 90
seconds." and "No download started, so the data in the store is as it was.", the store's newest full
refresh having ended `done` on 2026-12-01; it opened the page and said "Fairband is ready at
http://127.0.0.1:8470". Afterwards the page answered 200, his user's linger entry was there, the
unit's file was there, and one server ran, started at 17:34:19 from the main checkout's interpreter.
This step showed on a real machine for the first time linger turned on by setup with the user's
name, and the corrected order where no download is due: the check, no download, the page, ready.

What was not shown by hand. No download ran to its end under the corrected texts, so neither the
complete line nor the page that setup opens after a download was seen: step 2's download ran in the
order before the corrections, and step 6's was ended after about 9 minutes. No download ran to its
end on native Windows at all. The start at login was not tried on a Linux without WSL nor on a WSL
older than 2.6.1.0, and the Run value's `wsl.exe` form, which setup puts where `wslg.exe` is not
found, was not tried at all. Setup puts the Run value from WSL 2.5.4 on, and the source of
`wslg.exe` from 2.5.4 to 2.6.0 was not read, so whether it knows `--shell-type` there is not known.
The tests cover each of these on doubles of the system (`tests/install/`), which show what setup
says, writes and runs, not what a real system does with it. They are B-341's leftover (14), with two
checks that the build left to the acceptance and that it did not make.

## 12. The mockup

The founder decided 4.6 on a mockup: the page's own `ScreenTable`, fonts and tokens on 43 real
companies at their last stored prices, with invented price moves every few seconds, and a sheet
of three meters. Its sources are in `2026-11-27-automatic-refresh-mockup/`, with no data: the
built pages hold companies' prices and stay outside the repository. Where the design and those
files disagree, the design is right.
