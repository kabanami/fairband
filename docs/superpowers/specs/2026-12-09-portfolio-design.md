# The portfolio: design

Status: written 2026-12-09 from the founder's brainstorm of that day, quoted in the decision log.
The founder decided that an existing portfolio enters as opening positions and that later
transactions follow them in the same table; that the page is the Screen's table on his holdings;
that the breakdown is a one-line strip with cash as its last part, a holding at a gain in one
colour and a holding at a loss in another; that the table
shows the cost basis and the gain in dollars beside the gain in percent; that every holding is a
company of Fairband's universe; and he accepted the five defaults of section 3 with "proceed".
Every other choice below is Claude's, marked *my call* where it is more than a reading of those
decisions, and can be overturned as any other. It builds backlog items B-60, B-61 and B-62.

No valuation moves. Nothing here touches the engine, the classifier, the universe rule or a
policy value, so the method version and the policy do not change. The schema gains one table
(015). The server gains one module of arithmetic, four routes and two MCP read tools. The page
gains one view. No vendor call is added.

## 1. What this is

Fairband values companies and holds no record of what the owner owns. The owner reads his
holdings at his broker and their values in Fairband, on two pages. The original design decided
the portfolio layer on 2026-10-27 (`docs/legacy/design.md`, 10): a table of the transactions the
owner reports, positions and cash computed from it, market value at each refresh, a review by an
agent on request, and no strategy. The founder deferred it on 2026-10-31.

After this work Fairband has a Portfolio view. The owner records his transactions; Fairband
computes his holdings and his cash from them and draws them in the Screen's own table, each
holding beside its value, its price against that value and its stance.

```
Fairband   Screen  Watchlists  Portfolio  Statistics  Methodology  Settings  Inbox

TOTAL VALUE  HOLDINGS         CASH           DAY             COST BASIS  GAIN
$422,405     $397,905 94.2%   $24,500 5.8%   +$1,933 +0.46%  $288,460    +$109,445 +37.9%     [Record a transaction]
[ Holdings | Transactions ]
[MSFT 13.5%     ][NVDA 12.9%    ][GOOG 11.9%   ][ASML 9.4% ][TSM 8.8%][META 7.8%][AMZN 7.4%][V 6.2%][AZN][OMC][RELX][][][Cash 5.8%]
                                                                                                  13 rows  [Columns ▾]
TICKER  COMPANY    SHARES  AVG COST  PRICE    DAY     COST BASIS  MARKET VALUE  GAIN      GAIN %  WEIGHT ▼  FAIR VALUE  PRICE VS VALUE  STANCE
MSFT ◆  Microsoft  120     $302.40   $476.88  +3.99%  $36,288     $57,226       +$20,938  +57.7%  13.5%     $517.63     0.92x           HOLD
BA      Boeing     45      $204.60   $163.92  −0.65%  $9,207      $7,376        −$1,831   −19.9%  1.7%      —           —               —
```

The mockup the founder judged is version 6, the sources in
`2026-12-09-portfolio-mockup/` beside this file. Where this text and the mockup disagree, this
text is right; section 15 lists the differences.

## 2. Goals

1. The owner enters an existing portfolio in one step, with no history.
2. Each later buy, sell, deposit, withdrawal and dividend is one more row.
3. The page shows every holding with its shares, its cost and its market value beside Fairband's
   value for the company.
4. The page shows the split between the holdings and cash at a glance.
5. The figures follow the live prices as the Screen's do.
6. An agent can read the portfolio over MCP when the owner asks for a review.

## 3. The founder's decisions

1. **Opening positions, then transactions.** "so you are suggesting an opening position for
   existing portfolio, then transactions for new transactions on that portfolio correct?" Yes:
   the opening positions are the first rows of the same table.
2. **The strip.** "I like B, the strip". Its colours say whether the owner gains or loses on the
   holding: "the color shows the if the user is profiting or losing from that position for a
   specific ticker", and "breakeven can have the positive color as well no need to complicate
   things". He first chose one colour and then replaced it by the two.
3. **The cost basis.** "I see the market value, but not the purchase value or original value."
   A column and a figure in the head.
4. **The gain in dollars**, beside the gain in percent, as two columns.
5. **Holdings of Fairband's universe alone.** Asked whether he holds a bank, an insurer, a REIT,
   a fund or a share not listed in the US: "no".
6. **The five defaults**, accepted with "proceed":
   - the kinds: opening position, buy, sell, deposit, withdrawal, dividend; an optional fee on a
     buy and a sell, counted in the cost basis; a dividend adds cash and no gain;
   - a sale uses the average cost, the list of transactions shows each sale's realised gain, and
     the page shows the gain on what is still held;
   - a split changes the shares and the average cost with no entry from the owner;
   - one portfolio, in US dollars;
   - an agent reads the portfolio over MCP and writes no transaction.

## 4. Non-goals

- A file import from a broker.
- A chart or a record of the portfolio's value over time, and any return over time.
- A transaction an agent proposes for the owner to confirm (the design system's `ProposalCard`).
- A holding outside Fairband's universe: a bank, an insurer, a REIT, a fund, a share not listed
  in the US.
- More than one portfolio or account, and any currency but US dollars.
- Tax lots. The cost is the average cost.
- A playbook for a portfolio review. The agent gets the read tools and no rules.

## 5. Anti-goals

- **No strategy.** No sleeves, no size bounds, no concentration rule, no warning on a weight
  (`docs/legacy/design.md`, 10; the founder, 2026-10-27).
- **A company report never reads the holdings.** The research playbook does not call the two new
  tools (`docs/legacy/design.md`, 7; the "Your position" section was dropped on 2026-10-27).
- **No stored position.** The transactions are the only record, so no figure on the page can
  differ from them.
- **The owner's transactions never leave his machine.** The repository is public: no real
  transaction in a fixture, a document or a screenshot.

## 6. Constraints

- **The name "ledger" is taken**: the table `ledger`, `store/ledger.py`, `GET /api/ledger` and
  the MCP tool `ledger` are the record of every write. The new table is `transactions`.
- **One table with a bar stands in the document.** FIND has the fixed id `fb-q`, so the page
  holds one `ScreenTable` (the watchlist page's design, 5). The portfolio draws through it, as a
  watchlist does. No second copy of the table, the drawer or the bar.
- **The Columns menu is one shared list today.** `ScreenTable` offers every catalog column on
  every view, and one saved list (`fairband.columns`) serves the Screen and a watchlist.
- **The server sorts the Screen.** `GET /api/screen?sort=` refuses a key it does not know with
  400. A figure the page computes from the price sorts in the page, as the live columns do
  (`liveOrder` in `app.js`).
- **Prices reach the admitted universe alone.** A price refresh and the live prices quote the
  latest universe's admitted companies that hold a snapshot. Splits arrive with a full refresh
  (every 7 days by default) or a scoped one, never with a price refresh.
- **Charts stay off the Screen** by the brand book (`charts.md`), which also gives one series
  hue. `tests/web/test_design_tokens.py` pins parts of that text.
- **Motion is allowed in three places** (CLAUDE.md). The strip and the head add none.
- **No native date or number field exists on the page.** Every field is text with `inputMode`.
- **Applied migrations are frozen by checksum.** The new table is migration 015.

## 7. Approaches

**The page.** Three ways were weighed.

- **A, a third view of the Screen's table** (chosen). The portfolio draws through the one
  `ScreenTable` and the one drawer, as a watchlist does; a script of its own draws the head. The
  table, the drawer, the live prices and the Columns menu come with it. The cost: the shared
  table learns seven columns that one view offers, so the catalog needs a scope (section 10.3).
- **B, a page with a table of its own.** The layout is free. The cost: a second copy of the sort,
  the columns, the drawer and the live prices, and a second FIND id. The watchlist page's design
  rejected the same way for the same reason.
- **C, a watchlist with shares.** A list holds tickers; a portfolio is computed from
  transactions. The two differ in what is stored, so this would bend the watchlists' store.

The founder's word on A, B and C: he handed the choice to Claude with "proceed" after the
message that named A as Claude's pick.

**The data.** Two ways.

- **The transactions alone are stored, and the positions are computed at each read** (chosen).
  A portfolio has tens to a few hundred rows, so the cost is nothing, and no stored position can
  differ from the transactions.
- **A positions table kept in step by each write.** Faster to read and able to drift.

## 8. The transactions

### 8.1 The kinds

| Kind | Fields | Shares | Cost basis | Cash |
|---|---|---|---|---|
| `opening`, with a ticker | ticker, shares, cost a share, date | + shares | + shares × cost | none |
| `opening`, with no ticker | amount, date | | | + amount |
| `buy` | ticker, shares, price, fee, date | + shares | + shares × price + fee | − shares × price − fee |
| `sell` | ticker, shares, price, fee, date | − shares | − shares × average cost | + shares × price − fee |
| `deposit` | amount, date | | | + amount |
| `withdrawal` | amount, date | | | − amount |
| `dividend` | ticker, amount, date | | | + amount |
| `reversal` | the row it reverses | | | |

Every kind takes an optional note of at most 200 characters. The fee is optional and zero when
left out. The amount of a dividend is the cash received.

*My call:* a transaction has no required reason. The brand book says that recording a trade
"has a principal and a reason" (`values-and-provenance.md`). The founder saved the owner's moat
class without a reason on 2026-11-19, and a reason on every buy is a cost at each entry. The
note is the place for one.

### 8.2 Append-only, and a correction

No row changes and no row is deleted (`docs/legacy/design.md`, 10). The store enforces it: two
triggers on `transactions` abort an `UPDATE` and a `DELETE`.

A correction is a `reversal`: a row that names the row it reverses. The computation leaves both
out. The owner then records the right transaction. A row is reversed at most once, and a
reversal is never reversed: to bring a transaction back, record it again.

### 8.3 The order

The rows are read in the order of their date, then of their id. A transaction may carry a past
date, so that the owner can record what he forgot.

### 8.4 The arithmetic

For each ticker the computation keeps the shares and the cost basis, and for the portfolio the
cash. The average cost is the cost basis ÷ the shares. The table of 8.1 gives each kind's
effect. A sale's realised gain is shares × price − fee − shares × average cost, at the average
cost before the sale. A position whose shares reach zero leaves the holdings.

The arithmetic runs in `Decimal`, at full precision; a figure is rounded where it is shown and
nowhere before. The store keeps each entered number as decimal text, as the store keeps its
other numbers.

A worked example, which the tests pin (section 13):

| Date | Row | Shares | Cost basis | Average cost | Cash |
|---|---|---|---|---|---|
| 2026-12-09 | opening, cash 24,500.00 | | | | 24,500.00 |
| 2026-12-09 | opening, MSFT 120 at 302.40 | 120 | 36,288.00 | 302.40 | 24,500.00 |
| 2027-01-15 | buy 30 at 480.00, fee 1.00 | 150 | 50,689.00 | 337.9267 | 10,099.00 |
| 2027-02-10 | sell 50 at 500.00, fee 1.00 | 100 | 33,792.67 | 337.9267 | 35,098.00 |
| 2027-03-01 | a 2-for-1 split | 200 | 33,792.67 | 168.9633 | 35,098.00 |

The sale's realised gain is 50 × 500.00 − 1.00 − 50 × 337.9267 = 8,102.67.

### 8.5 A split

A split comes from the splits Fairband already stores (`splits_for` in
`refresh/inputs_splits.py`: each split's date with its numerator and its denominator, new shares
for old, as floats; the arithmetic reads each from its text into `Decimal`). A split dated D
multiplies the shares held from the rows dated before D by numerator ÷ denominator. The cost
basis stays, so the average cost falls by the ratio. A row dated D or later is already in the
new shares. No row is stored for a split; the list of transactions shows it as a line of its own
(11.2).

A split counts once its date is on or before the date of the holding's price, the engine's own
rule (`pending_splits` in the same file). So a split listed ahead of its day changes nothing
until the first price of that day stands in the store.

*My call:* the shares after a split are rounded to six decimals, the most an entered count
takes. So after a 1-for-3 split of 100 shares the holding is 33.333333 shares, and a sale of
33.333333 empties it.

A known limit: Fairband learns a split at a full or a scoped refresh. A split that the vendor
lists only on its day, or later (B-190), leaves the holding at the old share count and the new
price until that refresh, so its market value reads too low by the ratio. A scoped refresh of
the ticker corrects it. Cash paid in place of a fractional share after a reverse split is not
modelled: the owner records it as a sale of the fraction. The page reads the portfolio when the
view opens, after each write and at the end of each refresh run; on the day of a split, between
two of these, a holding can show its old shares at its new price.

### 8.6 What a write must pass

The server checks each write and refuses it with one sentence. Nothing is written unless every
row of a request passes.

- The kind is one of 8.1, and the row carries its kind's fields and no other.
- The date is a calendar date, not after today. *My call:* today is the date on the computer's
  own clock, the one the schedule reads for the time of the full refresh, not the UTC date of
  the store's records: the form's own default must never be refused.
- Shares, price and amount are above zero. A fee is zero or above. Shares take at most six
  decimals, money at most four.
- A ticker reads as a symbol (`exchange_symbol`).
- **A buy and an opening position** name a ticker that has a row on the Screen, and the row
  carries a price, of whatever date. Any other ticker is refused: "JPM is not on Fairband's
  Screen".
- **An opening position is not dated before a split of its ticker that counts** by 8.5 (*my
  call*; a split listed ahead of its day refuses nothing). A broker shows
  the shares and the average cost of today, after every split. A line of these figures under an
  older date would have its shares multiplied again. The refusal says what to do: "NVDA split
  10-for-1 on 10 Jun 2024, after this date: enter today's shares and cost under today's date".
  A buy dated before a split is accepted, in the shares and at the price of its day.
- **A sale** names a ticker held on its date.
- **A dividend** names a ticker held at some time on or before its date (*my call*): a dividend
  is paid weeks after the shares that earn it are counted, and the owner may have sold all of
  them by then.
- **No share count falls below zero** at any point of the whole sequence, with the new row in
  its place. So a sale of more than is held is refused, and so is a past-dated sale that leaves
  a later sale short.
- **A reversal** names a row that exists, is not a reversal and is not reversed. It is refused
  where the sequence without the row breaks the rule before: "reverse the sale of 10 Feb 2027
  first".
- **One request is one write.** Each request carries a key the page makes; a second request
  with the same key writes nothing and answers the first one's rows. So a click repeated after
  a slow answer records no second transaction.

*My call:* cash may fall below zero. An owner who records a buy and no deposit must not be
refused. The Cash figure then reads with its minus sign.

A write is the owner's alone. A request under an agent's identity is refused with 403,
"recording a transaction is the owner's", as the Valuation tab's Save refuses one.

*My call:* a transaction writes no row to the `ledger` table. The `transactions` table is its
own append-only record with its time, and a watchlist or a settings change writes none either.

### 8.7 The table

Migration 015, `transactions`: `id`; `recorded_at`, the time of the write; `request_key`, with
its place in the request, unique together; `kind`; `trade_date`; `symbol`; `shares`, `price`,
`fee` and `amount` as decimal text; `note`; `reverses`, the id of the row a reversal names,
unique. The table is keyed by ticker and holds no company id, as `watchlist_entries` is: a
holding is of one share class, and GOOG and GOOGL have two prices.

## 9. The figures

For each holding, from its shares, its cost basis and its price:

- **Market value**: shares × price.
- **Gain**: market value − cost basis. **Gain %**: gain ÷ cost basis.
- **Weight**: market value ÷ total value.

For the portfolio:

- **Holdings**: the sum of the market values. **Total value**: holdings + cash.
- **Cost basis**: the sum of the cost bases. **Gain**: holdings − cost basis, and its share of
  the cost basis.
- **Day**: the sum over the holdings of shares × (price − previous close), where the previous
  close is price ÷ (1 + the row's day change ÷ 100): the row gives the change in percent. Its
  percent is that sum ÷ (total value − that sum). A holding with no day change adds nothing. A
  holding bought today counts as held since the previous close.

Dividends and realised gains are in no figure of the page (the founder's default: the page shows
the gain on what is still held).

**The price** of a holding is its Screen row's price, live while live prices are shown. A
holding whose company left the Screen has no row: it takes the newest price Fairband stores for
the ticker (`latest_price` in `refresh/inputs.py`) with that price's date, and the page shows
the price as old (10.5). The owner entered such a holding while the ticker had a row, so a
stored price exists.

**Two places compute the price figures**, by the same formulas: the server, at the stored
prices, for the MCP tool; and the page, from each row's price, so that a figure follows a live
price in the same draw as the Price cell. The page already works so: at each live price it
scales the P/E and price ÷ value of a row in the browser (`priced` in `app.js`). The shares, the
cost basis and the cash come from the server alone. The tests hold both to the worked example.

## 10. The page

### 10.1 The view

A seventh view, `portfolio`, at `#portfolio`, after Watchlists in the header (*my call*). The
header's finder stays, as on every view but the Screen. The view has two parts, chosen by two
tabs in the look of the Inbox's (*my call*; the mockup had a button, Trades):

- **Holdings**, at `#portfolio`: the head and the Screen's table on the holdings.
- **Transactions**, at `#portfolio/transactions`: the head and the list of 11.2 in the table's
  place.

The address is written with replace, as a watchlist's is.

*My call:* the page says "transaction" for every row and "Record a transaction" on its button.
The mockup said "Record a trade" and "Trades"; a deposit and a dividend are not trades, and the
founder's own word in the brainstorm was "transactions".

### 10.2 The head

One row of six figures, each a label over its figure, then the button at the row's end:

| Label | Figure |
|---|---|
| Total value | `$422,405`, in `figure-lg` |
| Holdings | `$397,905` and its share, `94.2%` |
| Cash | `$24,500` and its share, `5.8%` |
| Day | `+$1,933` and `+0.46%`, in `move-up` or `move-down` as the Screen's Day column, a flat day in `ink-muted` as there |
| Cost basis | `$288,460` |
| Gain | `+$109,445` and `+37.9%`, in ink |

Money in the head and in the three money columns has no cents and a thousands separator. A
percentage has one decimal, the day's two, as the brand book rules.

*My call:* the gain has its sign and no colour. `move-up` and `move-down` "say up or down today
and nothing about value" (the brand book), and Fairband has no red and green.

The head redraws at each draw of the table, so its figures follow the live prices. It adds no
highlight of its own.

**With no transaction**, the head is one sentence, "No transaction yet. Record your opening
positions to start.", and the button, which opens the form on Opening positions.

### 10.3 The table

The Screen's table and drawer on the holdings, one row a holding, as the mockup draws it. A row
opens the Screen's drawer on the same view. The ticker and the name link to the company page.
The bar keeps the count, "13 rows", and the Columns menu. It has no FIND and no Filters (*my
call*: a portfolio is a few tens of rows).

Seven new columns, with the hover of each (`COLUMN_HELP`):

| Key | Head | Cell | Hover |
|---|---|---|---|
| `shares` | Shares | `120` | The shares you hold, from your transactions. |
| `cost` | Avg cost | `$302.40` | Your average cost a share. |
| `costBasis` | Cost basis | `$36,288` | What you paid for the shares you hold: shares times your average cost. |
| `marketValue` | Market value | `$57,226` | Shares times the price. |
| `gainValue` | Gain | `+$20,938` | Market value less cost basis. Dividends are not counted. |
| `gain` | Gain % | `+57.7%` | The gain as a share of the cost basis. Dividends are not counted. |
| `weight` | Weight | `13.5%` | Market value as a share of the portfolio, cash included. |

**The seven columns are the portfolio's alone.** A catalog entry may carry a scope, and
`ScreenTable` takes the scope of the view that draws it: a scoped column is drawn and offered in
the Columns menu only under its scope. The Screen and a watchlist pass none, so their menu and
their saved list do not change.

**The portfolio keeps a column list of its own** (*my call*), saved in the browser under a key of
its own, since its default differs from the Screen's nine: Ticker, Company, Shares, Avg cost,
Price, Day, Cost basis, Market value, Gain, Gain %, Weight, Fair value, Price vs value, Stance.
Every Screen column stays on offer in its menu. The menu's reset returns this default and
reads "Reset to the default fourteen"; the Screen's keeps "Reset to the default nine", which two
tests pin.

**The sort** starts on Weight, largest first, and is not saved. Every column sorts, in the
page: a Screen column by the figure the Screen's own sort reads for it, the seven by their
figure, a missing figure last and ties by ticker. The rows stay in order at each live price.

*My call:* at a live price the seven figures change with no highlight. The arrow before the
price is the mark, as on the Screen, where the founder kept the arrow alone on 2026-11-28.

### 10.4 The strip

One line, 24 px high, the full width of the head, under the figures. Its parts are the holdings,
largest first, then cash, each as wide as its share of the total value, with a 2 px gap in
`surface` between two parts.

- A holding whose gain is zero or above has its part in `chart-pos-3`; a holding at a loss has it
  in `chart-neg-3`. Both carry their text in `ink-inverse`, as step 3 of each arm does. The cash
  part is `chart-context` with its text in `surface`. The gain is section 9's: market value less
  cost basis, at the row's price, so a part can change its colour at a live price.
- *My call:* the two colours are the brand book's pair for above and below a line (`charts.md`,
  "Polarity uses the status pair"), not `chart-1`. The founder asked for "the current color" for
  a gain; `chart-pos-3` is the teal one step deeper, and the mockup's version 6 draws it.
- The strip has no legend (*my call*): the hover of a part names its gain, and the Gain columns
  stand under it.
- A part of 5.5% or more shows its ticker and its share, `MSFT 13.5%`. A part of 3% or more
  shows its ticker. A smaller part shows nothing.
- The hover of a part names it with its market value, its share and its gain in percent.
- The pointer on a part dims the other parts and marks the holding's row in the table; the
  pointer on a row dims the other parts. The change is at once, with no transition.
- With cash at zero or below, the strip has no cash part and the parts fill the line by their
  shares of the holdings.

The strip is not drawn with no holding.

### 10.5 A holding with no value, and one with no row

A holding whose company Fairband refuses to value (BA in the mockup) keeps its price and the
seven figures; Fair value, Price vs value and Stance show the em dash, as on the Screen.

A holding whose company left the Screen stands last by ticker, whatever the sort, as a
watchlist's symbol with no row does. It shows its ticker, its shares, its costs and the figures
at the stored price of 9. Its Price cell is in `caution`, the brand book's colour of an aging
figure, and its hover says "Price of 3 Nov 2026: the company is no longer on the Screen". The
owner can still record its sale.

## 11. The forms

### 11.1 Record a transaction

The button opens a dialog over the page (`.app-dialog`), in two steps.

**Step 1, the form.** Rows of a label and a field, as the Settings page's. The first field is
the kind, a select; the rows under it are the kind's own.

```
Record a transaction
Kind        [ Buy ▾ ]          Buy · Sell · Dividend · Deposit · Withdrawal · Opening positions
Ticker      [ MSFT        ]    matches from the Screen's rows under the field
Shares      [ 30          ]
Price       [ 480.00      ]    a share
Fee         [             ]    optional
Date        [ 2027-01-15  ]    today when the form opens
Note        [             ]    optional
                               [Cancel] [Continue]
```

- A dividend has Ticker, Amount, Date and Note. A deposit and a withdrawal have Amount, Date and
  Note.
- Every field is a text field; a number has `inputMode: 'decimal'`. The date is written
  `2027-01-15`.
- The ticker field shows up to 8 matches from the Screen's rows, by the finder's own matching
  (`matches` in `finder.js`). For a sale and a dividend it matches the holdings alone.
- **Opening positions** replaces the rows by a text area, a Cash field and the Date:

```
Kind        [ Opening positions ▾ ]
Holdings    [ GOOG, 180, 151.20          ]    one line a holding: ticker, shares, average cost
            [ MSFT, 120, 302.40          ]
Cash        [ 24500       ]    optional
Date        [ 2026-12-09  ]
```

  A line's parts are separated by a comma, a tab or spaces, so a block copied from a spreadsheet
  reads as it is. The lines are the shares and the average cost as the broker shows them on the
  date of the form, which is today's unless the owner changes it. The opening positions may be
  recorded more than once.

**Step 2, the confirmation.** Continue sends nothing. It shows the design system's
`ConfirmDialog` with the transaction as its payload, each field as the server will store it, and
for opening positions each line. The brand book names a trade as a write the dialog is for.
Confirm sends the request. A refusal shows as one sentence in `caution` under the form, with the
line's number for a line of opening positions, and the form keeps what was typed.

Escape closes the dialog alone; a second Escape closes the drawer (the watchlist page's ruling).
One write runs at a time.

### 11.2 The list of transactions

A plain table (`fb-table`), as the Inbox's, newest first: by date, then by id, descending.

| Column | Holds |
|---|---|
| Date | `15 Jan 2027` |
| Kind | Buy, Sell, Dividend, Deposit, Withdrawal, Opening |
| Ticker | a link to the company page; an em dash for cash |
| Shares, Price, Fee | as entered |
| Cash | the row's effect on cash, signed: `−$14,401.00` |
| Realised gain | a sale's alone, signed, in ink |
| Note | the note |
| | Reverse, a small button |

- Money in this list has its cents: these are the entered figures.
- Reverse opens the `ConfirmDialog` with the row as its payload, then writes the reversal.
- A reversed row stays in the list in `ink-faint` with the word "reversed" and the date of its
  reversal, and has no button. The reversal has no line of its own.
- A split stands as a line of its own at its date: "2-for-1 split: 100 shares become 200". It
  has no button.
- With no transaction the list is one sentence, "No transaction yet."

## 12. The server and the tools

### 12.1 The routes

| Route | Answers |
|---|---|
| `GET /api/portfolio` | the holdings, the cash and the totals of section 9 at the stored prices |
| `GET /api/portfolio/transactions` | the list of 11.2: each row with its cash effect, a sale's realised gain, its reversed state, and the splits as lines |
| `POST /api/portfolio/transactions` | writes the rows of one request, all or none; answers them and the new portfolio |
| `POST /api/portfolio/transactions/{id}/reversal` | writes the reversal; answers the new portfolio |

A holding in `GET /api/portfolio` carries its ticker, shares, average cost, cost basis, price,
price date, market value, gain, gain %, weight and whether its price is the stored one of a
company off the Screen. The totals carry the holdings, the cash, the total value, the cost
basis, the gain, and also the sum of the realised gains and the sum of the dividends, which no
page shows and an agent may want.

The two writes take the request header as every write does, and refuse an agent (8.6). A refusal
of 8.6 is a 400 with its sentence, an unknown id a 404.

The arithmetic of 8 and 9 is one module of pure functions, from the rows and the splits to the
positions, with no store and no clock inside, so that the tests reach every rule directly.

### 12.2 The MCP tools

Two read tools, with the reads and before the vendor reads; the server then has 58 tools.

- `portfolio()`: `GET /api/portfolio`.
- `portfolio_transactions(limit)`: `GET /api/portfolio/transactions`.

No write tool. The research playbook's `tools.md` lists both and says that a company's report
does not read them.

## 13. Tests the builder must write

- **The arithmetic**: the worked example of 8.4, row by row, to the cent; a sale of every share;
  two tickers; a split on a transaction's own date and the day after; a reverse split; each
  refusal of 8.6 with its sentence; a reversal of each kind; a past-dated row that changes a
  later sale's realised gain; cash below zero; a split dated after the holding's price date
  changes nothing; an opening position dated before a split is refused and a buy is not; a
  dividend after the sale of every share is accepted and one on a ticker never held is not; a
  1-for-3 split of 100 shares, then a sale of 33.333333, leaves no holding.
- **The store**: migration 015 on a store at 014; an `UPDATE` and a `DELETE` abort; a repeated
  request key writes nothing.
- **The routes**: each answer's shape; the 403 for an agent; the 403 without the header; all or
  none for a request of several rows, with the line named.
- **The tools**: the two reads call their routes; the lists and the counts the tests pin.
- **The page**: the seven cells on a row with and without the portfolio's fields; the scope
  (the Screen's menu and a watchlist's do not offer the seven; the portfolio's offers every
  column); the page's figures against the worked example; a live price moves Market value,
  Weight and the head in one draw; the strip's three label rules, its two colours with a gain of
  exactly zero in the gain's, and its form with no cash; the
  form's rows for each kind; the parse of the opening lines; a refusal's sentence; the tabs and
  their addresses.
- **The pins a new view, a new script, a new column and a new table move**: the readers' list is
  in the decision log.

## 14. The documents

- **The brand book's archive** (`docs/design-system/fairband-design-system_4.tar.gz`, rebuilt in
  place by the recipe of the automatic refresh's plan): `charts.md` gains a short section, the
  portfolio's strip, as the one chart off a company report: parts of a whole on one line, a
  gain in `chart-pos-3` and a loss in `chart-neg-3`, cash in `chart-context`, labels inside a
  part by the rule of 10.4. Its
  first paragraph and the brand book's Charts paragraph name the exception. The words table
  gains `holding` and `transaction`. `ScreenTable.md` gains the scope. The archive's README
  gains its "Patched in the repository" paragraph, and B-221 the patch.
- **`docs/method.md`**: section 8's sentence on the column hovers names the portfolio page. No
  version changes.
- **`README.md`**: a short paragraph on the Portfolio view and the tool counts, in ordinary
  open-source words, with no screenshot.
- **`docs/agents.md` and the playbook's `tools.md`**: the two tools and the counts.
- **`docs/backlog.md`**: B-60, B-61 and B-62 close; new rows for a broker's file import, the
  value over time, a transaction an agent proposes, a split learned late, and a holding off the
  Screen whose price no refresh renews.

## 15. Where the mockup differs

- The mockup's button reads "Record a trade" and a second button "Trades"; the page has
  "Record a transaction" and the two tabs (10.1).
- The mockup's two buttons open nothing. Section 11 is drawn in no mockup.
- The mockup computes every figure in its own script from invented shares and costs.
- The mockup's table is sorted in its own script and has no drawer.
- The bar above the page, with the theme's two buttons, is the mockup's own.

## 16. Acceptance

1. The full check of CLAUDE.md passes.
2. On a scratch store with the whole universe, served with `--no-schedule` and no key, in the
   cached Chromium, in both themes, with the scrollbars shown, at 1366 and 1920 px wide: the
   worked example of 8.4 entered through the form gives its figures on the page; the opening
   positions of the mockup entered as one block give the mockup's head and table; a refused
   line names itself; a reversal takes its row out of the figures.
3. A live price, answered by the browser's own route, moves a holding's Market value, its
   Weight, the head and the strip in one draw.
4. The two tools answer the same figures as the page.
5. The Screen and a watchlist draw as before: their Columns menu offers no new column, and a
   saved column list of theirs is unchanged.
6. The founder's own look, on his opening positions, before the merge. The live service takes
   migration 015 at its restart, on his word.

## 17. Left to the builder

- The files and their names, but the table's name and the routes'.
- How the one table learns a third view: a general view mode in place of `state.onList`, or the
  portfolio as a kind of list. The Screen's and the watchlist's behaviour stays.
- How a Screen column sorts on the portfolio: the server's order through `/api/screen`, as a
  watchlist's, or the page's.
- The exact rules of the header's widths with seven views.
- The classes, the spacing of the head and the dialog's width.

## Decision log

- 2026-10-27, the founder: "Keep the portfolio part simple, yes there is a transaction ledger,
  and prices / value of portfolio are updated on every refresh. Park the whole porfolio strategy
  side. I can ask an agent anytime to review the portfolio and provide advice, not need to put a
  set strategy." (`docs/legacy/design.md`, 10.)
- 2026-12-09, the founder asked whether an existing portfolio means transactions one by one.
  Claude advised opening positions, pasted as one block; a broker's file import later. He
  confirmed the reading (section 3, 1).
- 2026-12-09, the founder asked for a mockup and for a pie chart with the cash position. Claude
  showed three forms: a pie, a strip and no chart, and advised the pie. The founder: "I like B,
  the strip." Claude agreed: the same reading in a third of the height, and no limit on the
  number of holdings.
- 2026-12-09, the founder asked for the purchase value. Version 2 added the cost basis.
- 2026-12-09, the founder asked whether the gain should also stand in absolute value, and
  whether the strip should have one colour or one a holding. Claude: yes to the first, one
  colour to the second, and showed three colour forms, the third (by price against value) an
  idea of Claude's. The founder: "no I think its fine with one color." The third form is not
  built and is not on the backlog.
- 2026-12-09, the founder, after the design was written: "should we have the current color for a
  position that is positive and another color for a position that is negative? maybe an another
  color for a position that is breakeven?" Claude: yes to the two, no to a third, since an exact
  breakeven almost never happens, a band is one more rule and a grey part reads as cash; and one
  caution, that the colour then reads the price against the cost and not against the value
  (NVO in the mockup: a loss of 34.7% on the cost at 0.91 of its value). The founder: "Yes the
  color shows the if the user is profiting or losing from that position for a specific ticker",
  and "breakeven can have the positive color as well no need to complicate things." Versions 5
  and 6 of the mockup draw it.
- 2026-12-09, asked whether he holds anything Fairband does not value: "no".
- 2026-12-09, Claude listed five defaults and what the build leaves out. The founder: "proceed".
- 2026-12-09, the readers' findings on the code, which the plan needs:
  - a new view moves `VIEWS` and the header's list in `controls.js`, `show()`'s hidden rule and
    hash clause, the sections and two CSS rules in `index.html`, and the tests
    `test_header_has_the_six_views`, `test_page_opens_the_view_the_hash_names`,
    `test_index_scrolls_the_new_panels…`, `test_the_menu_is_in_the_founders_order`,
    `test_the_view_is_one_of_controls_js_s`, `tests/web/header.mjs`'s `HIDDEN` and
    `tests/web/test_methodology.py`'s `PANELS`;
  - `state.onList` and its lines in `render()` are pinned by `tests/web/test_watchlist_page.py`;
  - a new column moves `tests/web/test_column_help.py` (a sentence of at most 160 characters and
    two sentences, in catalog order, and a cell that draws on a bare row), `index.d.ts` and
    `test_app.py`'s `EXTRA_COLUMNS`; the reset's words, "Reset to the default nine", are pinned
    by `tests/web/test_app.py` and `tests/web/test_column_help.py`;
  - a new script in `index.html` meets the tests of the scripts' order, which name exact
    neighbours, and the tests that scan every script for forbidden names;
  - `P.onRender` is one slot, chained by hand (`company.js` keeps the one before); `P.onPrices`
    is `controls.js`'s;
  - a new table moves `_ALL` and the nine `[1, …, 14]` lists in `tests/store/test_db.py` and
    `tests/web/test_app.py`;
  - a new MCP read moves `TOOL_NAMES`, `SPEC_TOOLS`, the count of 56, `READS` before the nine
    vendor reads, `tools.md` in the server's order, and the counts in `docs/agents.md` and
    `README.md`, which no test pins;
  - `ledger.record` with a symbol makes a ticker row for an unknown ticker; no transaction calls
    it (8.6).
- 2026-12-09, a fresh reader read this document as its builder. It found five places where a
  builder would have to guess, and Claude settled each as its own call: an opening position
  dated before a split (8.6), the calendar of "today" and the day a split starts to count (8.5,
  8.6), the meaning of a row "with a price" (8.6), a dividend after a full sale (8.6), and the
  shares after a reverse split (8.5). It found four statements about the code false, corrected
  here: the row's day change is in percent (9); `splits_for` gives a numerator and a denominator
  as floats (8.5); the bundle's count of `// fairband:` comments is a floor, which a new column
  does not move; and the Screen draws a flat day in `ink-muted` (10.2). It also named the
  reset's pinned words (10.3).
- 2026-12-09, the plan's writer read the code for each task and found this log wrong in places.
  `tests/web/test_app.py`'s `EXTRA_COLUMNS` does not move: it lists the Screen route's row keys,
  and the seven columns are the page's. The list of pins above misses
  `tests/refresh/test_run_revalue.py`'s list of migrations, `tests/store/test_db.py`'s `_TABLES`
  and `test_cli_migrate`, `tests/web/test_finder.py`'s width of the finder,
  `test_static_design_system_served_offline`'s list of scripts, `test_app_js_back_to_top` (the
  portfolio has no FIND field for `toTop` to focus) and `test_column_help.py`'s `_heads`, which
  draws with no scope. `tests/store/test_transactions.py` exists and tests the store's database
  transactions, so the new store test has another name. The plan names each with its new text.
  Two rules changed with it: an opening position is refused before a split that counts alone
  (8.6), and every column of the portfolio sorts in the page (10.3). One cost is accepted: each
  portfolio route builds the Screen's rows of the whole universe, about 1.7 s on the live store.
- 2026-12-09, the build: eleven tasks by subagents, each with its review, then one review of the
  whole branch and one round of corrections. Where the plan, this document and the code did not
  agree, Claude ruled as the build's controller. Each ruling stands until the founder overturns
  it:
  1. The work ran in the harness's own worktree, `.claude/worktrees/portfolio`, not the plan's
     `../fairband-portfolio`.
  2. The worked example's fixtures stand once, in `tests/support/portfolio.py`.
  3. The tool `portfolio_transactions` sends no `limit` where its argument is none.
  4. A write's answer is the page's book (`FairbandPage.portfolio.keep`), with no second read
     of the portfolio; the head's button opens the form on Opening positions while the
     portfolio holds no transaction, and on Buy after.
  5. The mockup's README row for the acceptance script was written with the script.
  6. The backlog's rows for what this document leaves out are B-391 to B-396; the build's own
     leftovers are B-397 to B-400.
  7. A test that pins a line of the page's source is the house's way for page code, not a fault.
  8. The route reads a request's field that is empty, or spaces alone, as absent.
  9. A day change of −100% or below counts as no day change, on the server and on the page: the
     previous close would divide by zero.
  10. The row under the pointer is painted as the hover paints it, on the row and before the
      open row's rule. The plan's rule painted the cells, which hid an open row's colour and its
      accent line.
  11. With no holding the Holdings tab draws nothing in the table's place, with cash or
      without. The plan asked for the table's bar with "0 rows".
  12. The header's three widths stand 10px above their measures: it wraps below 1060px, the
      finder hides below 1180px and the views wrap below 530px.
  13. On the page a holding whose Screen row has no price takes the stored price and its date
      from the server's answer.
  14. The Watchlists column sorts on the portfolio as it does on the Screen, by each row's list
      of ids. The plan said by their number.
  15. The form is drawn inside the portfolio panel, by the panel's own draw.
  16. Where a write's answer does not come, or the server answers 500 or above, the
      confirmation stays open with the same key and says "Not recorded yet". Confirm sends the
      same request, which is recorded once.
  17. In that state Cancel and Escape close the dialog and read the portfolio again. They do
      not go back to the form, so no changed request is sent under a key whose first write may
      stand. The owner loses what he typed in that one case.
  18. The acceptance entered 8.4's example with its dates one year back, since the server
      refuses a date after today.
  19. A fault the acceptance showed was corrected in the round of corrections, and the script
      ran again after it.
  20. The acceptance's writes happen once, at 1366px in the light theme. At each of the four
      looks the form, a refusal and a reversed row's mark are driven with no write.
  21. The review of the whole branch started beside the last task's second review.
  22. The round of corrections took the whole-branch review's four findings: the Columns
      menu's reach, an open form pressed again, an answer of 200 with no portfolio, and a test
      that failed east of UTC+12. It took four small ones too: the strip's hover says "of the
      holdings" where cash is at zero or below, the README says a connected agent can read the
      portfolio, the pointed holding is cleared as the view shows, and one comment. The other
      points are B-397 to B-400.

  Three of the builders' own choices stand with them: a press beside the form does not close
  it, so a typed block is not lost to a stray click; cash alone passes as opening positions;
  and the Columns menu's height reads its own scroller on every view, so the Screen's menu and
  a watchlist's changed with the portfolio's (the Screen's reaches 26px lower, a watchlist's no
  longer runs 34px below its frame). The routes' cost measured 0.51 s and 0.55 s on a copy of
  the live store (B-396).

## Acceptance readout

Run on 9 Dec 2026 by `2026-12-09-portfolio-mockup/accept.mjs`, on the build's code after the fix
wave, at `83a92bc` (no file under `src/` or `tests/` has changed since). The server ran from the
worktree with `--no-schedule` and no keys file, on port 8471, on a new copy of the live store:
12.9 GB, copied in 46 seconds by sqlite's backup, which only reads the live file, its logos beside
it. The browser was the cached Chromium, with the scrollbars shown and reduced motion. The run
took 84 seconds, and all 36 lines pass. The full check of 16.1 passes on that code: 7,500 tests
pass and 8 are skipped.

**The dates.** The server refuses a date after today, and 8.4 dates its rows in 2027. The script
enters the example one year earlier, in the same order and with the same amounts: the two opening
rows on 9 Dec 2025, the buy on 15 Jan 2026 and the sale on 10 Feb 2026. No figure of 8.4 reads a
date.

**The order and the looks.** The writes run once, in a page of 1366 × 768 in the light theme:
checks 0, 1, 4, 2 and 3, in that order. Check 4 runs before 2 because it reverses the example's
rows: the example and the mockup's block both hold MSFT and the cash, so they cannot stand in one
portfolio. Then a page of each look (1366 × 768 and 1920 × 1080, light and dark) runs, with no
write: 6 (the page's figures), 8 (the header), 5 (a live price), 1 (the form and its confirmation,
cancelled), 3 (a refused block) and 4 (the reversed rows' mark). Last come the two tools, 7 (with
the Columns menu of the three views at both sizes), the breakpoints and 9. Check 0 refuses a store
that holds a transaction, so each run needs a new copy.

**1. The worked example, through the form, at 1366 light: passes.** After each row the head, the
table, the list and the route agree with 8.4:

| After | Shares | Avg cost | Cost basis | Cash | In the list |
|---|---|---|---|---|---|
| the cash | | | $0 | $24,500 | Cash +$24,500.00 |
| MSFT's opening | 120 | $302.40 | $36,288 | $24,500 | Price $302.40, Cash — |
| the buy | 150 | $337.93 | $50,689 | $10,099 | Cash −$14,401.00 |
| the sale | 100 | $337.93 | $33,793 | $35,098 | Cash +$24,999.00, Realised gain +$8,102.67 |

The route gives the same figures to the cent: an average cost of 337.9267, a cost basis of
33,792.67 after the sale, and a realised gain of 8,102.67. Each confirmation listed the pairs the
script compares one by one: the cash's date and `24500.00`; MSFT's opening as `line 1`, `MSFT 120
at 302.40`; the buy's and the sale's kind, ticker, shares, price, fee and date. The form opened
on Opening positions for the first row and on Buy for the second, third and fourth. Its Date held
today's date each time it opened. After the first write, the focus stood on the head's new Record
a transaction button. The list holds no split of MSFT after 9 Dec 2025, so the split's row of 8.4
is not checked here; the tests pin it.

**1. The form at each look: passes, in all four.** The form opened on Buy and today's date. With
a buy of MSFT typed in, the form stood whole in the window: at 403,115 to 963,512 in 1366 × 768,
and at 680,162 to 1240,558 in 1920 × 1080. After Continue, the confirmation stood whole in it too,
at 453,115 to 913,381 and at 730,162 to 1190,427, and listed the buy's six pairs. Its Cancel went
back to the form with the ticker kept; the form's Cancel closed it. No request was sent.

**4. A reversal, at 1366 light: passes.** The four rows were reversed through the list's Reverse,
the sale first. After the sale's reversal, the head, the table and the route are back at the
buy's figures, and the strip has two parts, MSFT's at its new share. After the buy's,
they are at the opening's, and the strip still has two parts. After MSFT's opening, MSFT leaves
the table and the strip, and the head reads Cash $24,500 and Cost basis $0. After the cash's, the
head is the sentence of an empty portfolio again. Each reversed line stays in the list, reads
"reversed 9 Dec 2026" and has no button.

**4. The reversed rows at each look: passes, in all four.** On the Transactions tab, the four
reversed lines read "reversed 9 Dec 2026" and carry no button. Each of their 40 cells, and the
link of each of their 3 tickers, is drawn in the theme's ink-faint. The 14 lines in force carry
Reverse.

**2. The mockup's opening positions as one block, at 1366 light: passes.** Every row of the
example was reversed, so the form opened on Opening positions again. The 13 lines were entered as
a spreadsheet gives them: a head line, then tabs between the cells. Cash was typed `$24,500` and the
Date left at today's. The confirmation's 15 pairs, compared one by one, were today's date, the
cash `24500`, and lines 2 to 14, each `ticker shares at cost` as the server will store it: ASML's
cost was typed `1,012.00` and its pair reads `1012.00`; every other line reads as typed. The page
shows 13 rows, "13 rows" in the bar and the fourteen default columns. Each row's shares, average
cost and cost basis are the mockup's. The head reads Cash $24,500 and Cost basis $288,460.

**3. A refused line, at 1366 light: passes.** A line of two parts showed "Not recorded: line 2: a
line is a ticker, its shares and its average cost." under the form, and no request was sent. A
block with JPM on its third line: the server answered 400, the form showed "Not recorded: line 3:
JPM is not on Fairband's Screen." and kept the three lines, and nothing was written.

**3. A refused line at each look: passes, in all four.** The block of two parts showed the same
sentence, no confirmation opened, and no request was sent.

**5. A live price: passes, in all four looks.** The browser's own route answered the live prices
with MSFT at its stored price plus 10%. In the first frame that drew the new Price, MSFT's Market
value, its Weight, the head's Total value and MSFT's part of the strip were all at the new price.
That frame came two frames after the page asked, in each look.

**6. The page's figures: passes, in all four looks.** The table draws the default fourteen columns
in their order. The 13 rows, in the order of the route's weights, show the route's seven figures
and price; the head shows its six figures; and the strip's 14 parts have the route's order,
widths, words and hovers, and the colour of a loss where the route has one.

**6. The two tools: pass.** The script called them over one stdio session, through `fairband mcp
--port 8471`, started by a small Python script with the same scratch settings. The tool
`portfolio` answered the route's figures exactly, and they are the figures of the page of 1366
light. The tool `portfolio_transactions` answered the route's 18 lines exactly, 4 of them
reversed. Its lines, in their order, are the cells of the list of 1366 light, its marks included.

**7. The Screen's and a watchlist's columns, at 1366 light: pass.** Their Columns menu offers 48
columns, none of the seven, and keeps "Reset to the default nine". A saved column list was set
before the visit. The Screen and a watchlist drew it, and it read the same after the visit, in
which the portfolio's Weight was turned off and the default brought back. The portfolio's menu
offers all 55 columns and resets to the fourteen, under its own key. Its "Reset to the default
fourteen" was pressed with the browser's own click, the menu scrolled to it.

**7. The reach of the Columns menu, on the Screen, a watchlist and the portfolio at both sizes:
passes.** Each menu ends 10px above the visible bottom of the table's frame. Scrolled to its end,
its last row and its reset stand inside the frame, and the reset is what the browser finds under
its own middle. The menu takes its scroller's height less the bar's and 24px (`--scroller-height`,
which the page measures), wherever the scroller starts:

| View | Window | The menu opens | It ends | Its reset ends | The frame ends |
|---|---|---|---|---|---|
| Screen | 1366 × 768 | 122px | 742px | 733px | 752px |
| Screen | 1920 × 1080 | 122px | 1054px | 1045px | 1064px |
| A watchlist | 1366 × 768 | 201px | 742px | 733px | 752px |
| A watchlist | 1920 × 1080 | 201px | 1054px | 1045px | 1064px |
| Portfolio | 1366 × 768 | 260px | 727px | 718px | 737px |
| Portfolio | 1920 × 1080 | 260px | 1054px | 1045px | 1064px |

At 1366 the portfolio's frame ends 15px higher, above the sideways scrollbar of its fourteen
columns. In the run before the fix wave, on `1c4e20c`, the portfolio's reset ended 108px below
its frame at 1366 × 768 and 93px below at 1920 × 1080, and a watchlist's 34px below at
1366 × 768. The screenshots are `7-<view>-<width>x<height>-columns.png`, one for each line of the
table.

**8. The header: passes, in all four looks.** The header is one line, 45px high, with the finder
at 220px, and the page does not scroll sideways. The breakpoints of Task 7 hold, measured on the
portfolio at 1366 dark:

| Window | Header | Finder | Views |
|---|---|---|---|
| 1920, 1366, 1180 | one line, 45px | drawn | on the header's line |
| 1179, 1060 | one line, 45px | hidden | on the header's line |
| 1059 | 89px | hidden | on a line of their own |
| 530 | 89px | hidden | on a line of their own, not wrapped |
| 529 | 89px | hidden | wrapped |

Nothing scrolls sideways at any of these widths. At 1366, the fourteen columns make the table
1436px wide in a frame of 1303px: the table scrolls sideways inside its frame, and the page does
not. At 1920 the table fills its frame, 1872px.

**9. The route's time: 0.51 s for `GET /api/portfolio`, 0.55 s for
`GET /api/portfolio/transactions`.** Each is the second of two calls, with 13 holdings, 18 lines
and the 1,599 rows of the Screen.

No page raised a script error. No request was stopped, and no answer of 400 or above came but the
refusal of check 3.

**The screenshots** are in `/tmp/claude-1000/s/708848813400/scratchpad/t11/shots`, outside the
repository: 59 files. At 1366 light: the empty head, each form and confirmation of the writes, the
head, the table and the list after them, each reversal's dialog, and both refusals. At each of the
four looks: the Holdings tab, the live price, the strip under the pointer, the buy's form and its
confirmation, the refused block and the Transactions tab. Then the Columns menus of the three
views at both sizes, and the header at 1059 and 529. They show real companies and are not
committed.

**For the founder's look**, what a script cannot judge:

- The head and the strip on his own positions: the six figures' spacing, and the strip's words
  where a part is narrow.
- The tabs' place under the strip, and their gap above the table's bar.
- The form's frame against the confirmation's: the form is wider, so the dialog changes width
  between the two steps.
- Under the pointer, the dimmed parts of the strip in the dark theme: their words are hard to
  read.
- Avg cost and Price have no thousands separator ($1012.00 for ASML's invented cost), as the
  Screen's Price has none; Cost basis, Market value and Gain have one.
- The Screen's Columns menu reaches 26px lower than before, to 10px above the table's frame, as
  every view's menu now does.
