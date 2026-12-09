# The portfolio: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give Fairband a Portfolio view: the owner records his transactions, and the page draws
his holdings and his cash from them in the Screen's own table, under a head of six figures and a
one-line strip, with the list of his transactions on a second tab and two MCP read tools for an
agent's review (backlog B-60, B-61, B-62).

**Architecture:** One new table, `transactions` (migration 015), append-only by two triggers. One
new package of pure arithmetic, `src/fairband/portfolio/`, from the rows and the splits to the
positions and the figures, with no store and no clock inside. One store module, four routes in
`src/fairband/web/portfolio_api.py`, owner only, and two MCP reads. On the page the one
`ScreenTable` learns a third view: `app.js`'s boolean `state.onList` becomes a view mode,
`state.table`, one of `'screen'`, `'list'` and `'portfolio'`; the bundle learns a column's scope;
`portfolio.js` draws the head, the strip, the tabs and the list, and `portfolio_form.js` the
dialog that records a transaction.

**Tech Stack:** Python 3.13, FastAPI, SQLite, `Decimal`; plain ES5 page scripts with the vendored
React and the design system's bundle; pytest, with node for the page's helpers
(`tests/web/page.mjs`, `tests/web/header.mjs`).

**Spec:** `docs/superpowers/specs/2026-12-09-portfolio-design.md` (the design). Section numbers
below are the design's. The mockup's sources are in
`docs/superpowers/specs/2026-12-09-portfolio-mockup/`.

---

## Global Constraints

- Every command runs through `uv run`. A server started for a check runs
  `fairband serve --no-schedule`, on a scratch store, on a spare port, with no keys file.
- Before every commit that touches `src/`, `tests/`, `pyproject.toml` or `uv.lock`, run the full
  check and see it pass:
  `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest -q -n auto`
- A commit of documents alone (Markdown files and files under `docs/`) runs the short check in
  its place:
  `uv run ruff check . && uv run ruff format --check . && uv run pytest -q tests/test_method_doc.py tests/test_playbook.py tests/reports/test_render.py tests/web/test_design_tokens.py tests/policy/test_moat.py`
- One test or one file runs without `-n auto`. A check is never piped through `tail` in an `&&`
  chain; where its output is cut, `set -o pipefail` first.
- The test code in this plan gives the names, the arguments and the assertions; `ruff format`
  lays out its long lines, and a test's imports are the ones its body names.
- A commit message is one plain sentence in the imperative, in `git log`'s style, and ends with
  `Co-Authored-By: Claude <model> <noreply@anthropic.com>` naming the model that wrote it, then
  the `Claude-Session:` line where the session gives one, as the log's last commits do. A commit
  that rewrites a test names it: "…, and rewrite test_x to read …".
- Work in a git worktree on a branch (`git worktree add ../fairband-portfolio -b portfolio`),
  never in the main checkout, which the live server reads its page files from.
- Never print, log or store a key. Never commit vendor data or a real transaction: every fixture
  is synthetic, and the acceptance's screenshots and gathered rows stay outside the repository.
- No vendor call is added. No new CSS rule holds a `transition` or an `animation`.
- No merge, no restart of `fairband.service` and no push without the founder's word.
- The texts the design gives are copied verbatim: the refusals of 8.6, the seven hovers of 10.3,
  the head's labels and sentence (10.2), the off-Screen hover (10.5), the form's words (11.1), the
  list's words (11.2) and "Reset to the default fourteen". The new sentences this plan writes are
  in the task that writes them and are copied as written.
- Page code is plain ES5: `var`, `function`, `h = React.createElement`, no arrow, no `let`, no
  template string. Every line of `app.js`, `controls.js`, `watchlists.js`, `portfolio.js` and
  `portfolio_form.js` is 100 characters at most (`test_the_page_s_scripts_keep_their_lines_to_a_hundred`
  gains the two new names in Task 9).
- Arithmetic is `Decimal` everywhere on the server. A number enters and leaves the store as
  decimal text; a request carries each entered number as a string; the routes answer JSON
  numbers.

## Rulings this plan makes

The design leaves these to the builder (17) or does not settle them. Each can be overturned.

1. **The view mode.** `state.onList` (a boolean) becomes `state.table`: `'screen'`, `'list'` or
   `'portfolio'`; `onList(on)` becomes `tableView(table)`, exported as `tableView`. The watchlist
   page's own state stays `state.list`; the portfolio's is `state.portfolio`. Every pinned line
   that moves is named in Task 7 with its test and its new text.
2. **The sort on the portfolio is the page's**, for every column, the Screen's included: the
   holdings are a few tens of rows the page already holds, and `/api/screen` sorts the whole
   universe. The rule is `liveOrder`'s and the server's `sort_rows`: the figure a column sorts
   by (`band` by `fairLow`, `designation` by `priceToValue`, `entered` by `enteredAt`,
   `agentStance` by the rank of its word in `buy`, `hold`, `trim`, `avoid`, `watchlists` by the
   number of lists), a row with none last either way, equal figures by ticker, strings compared as
   the server compares them; a holding off the Screen last of all, by ticker.
3. **The header with seven views**: the one-line header wraps below 1060px (980), the finder
   hides below 1180px (1100) and the views wrap onto two lines below 530px (450), each 80px
   wider for the word Portfolio and its gap. Task 7 measures each in the cached Chromium; a
   measure that differs stands in place of the figure here, rounded up to 10px, and the tests
   take it.
4. **The panel.** `<section id="portfolio" hidden>` stands between `#watchlists` and `#screen`,
   its own height, as the watchlist page's head does. On the Transactions tab `#screen` hides
   and the panel takes the class `app-pf--list`, which lets it fill the page and scroll.
5. **The package's modules**: `entries.py` (the records), `positions.py` (the replay of 8.3 to
   8.5), `figures.py` (the figures of 9) and `checks.py` (the reading and the checks of 8.6).
6. **An opening position with a ticker keeps its average cost in `price`.** The table has no
   column of its own for it; the list shows it under Price.
7. **Ids.** The route takes the write lock (`transaction(conn, immediate=True)`), reads the rows,
   numbers the new ones from `next_id`, checks the whole sequence and appends, all in that one
   transaction. Two tabs that confirm at once are put in order by the lock.
8. **The request's numbers are strings**: the page sends the text the owner typed, trimmed,
   with `$`, `,` and spaces taken out; the server reads plain decimal text with an optional sign
   and refuses anything else.
9. **A refused row of opening positions names its line** by the `line` its request row carries
   ("line 3: …"). The page refuses two things before a request: a line that is not three parts,
   and a ticker on two lines. Every other refusal is the server's.
10. **"Today"** for a write is `local_today(clock())`, the computer's own date; the list's
    reversal date is that day too.
11. **A reversed row's line** keeps its own cash effect as entered and no realised gain: it is out
    of every figure.
12. **Off the Screen.** A holding whose ticker has no Screen row, or a row with no price, takes
    `latest_price`; `offScreen` is true where it has no row.
13. **The empty portfolio.** With no transaction in force, the head is the sentence and the button,
    the strip is not drawn and the Holdings tab draws nothing in the table's place. A portfolio of
    cash alone draws the head, no strip and the table's bar with "0 rows".
14. **The confirmation's titles and notes**, which the design does not word: "Record this
    transaction", "Record these opening positions" and "Reverse this transaction"; the note under
    the first two, "A transaction is never changed. To correct one, reverse it.", under the third,
    "The transaction stays in the list, marked reversed, and leaves every figure." A refused write
    leads with "Not recorded" or "Not reversed" (`FairbandPage.refusal`).
15. **The store test's file is `tests/store/test_owner_transactions.py`**:
    `tests/store/test_transactions.py` exists and tests the store's database transactions.

## Review Focus

Five inputs or failures most likely to bite the owner that design 13 does not list, each with the
test that holds it:

1. **A block pasted from a spreadsheet**: a header line, blank lines, `$` and thousands
   separators in tab-separated cells. Task 9,
   `test_a_block_from_a_spreadsheet_reads_as_it_is`.
2. **A lower-case ticker, and one ticker on two lines.** Task 9,
   `test_a_ticker_is_upper_cased_and_one_on_two_lines_is_refused`.
3. **A date typed `15/01/2027`**, or `2027-02-30`. Task 2,
   `test_a_row_is_refused_with_its_sentence` (its first two date cases).
4. **Confirm pressed again after a slow answer, or the form open in two tabs.** Task 4,
   `test_a_repeated_key_writes_nothing_and_answers_the_first_rows` and
   `test_two_tabs_that_sell_every_share_write_one_sale`; Task 9,
   `test_one_confirmation_keeps_one_key`.
5. **A total value of zero or below** (withdrawals beyond the cash): no weight, no share and no
   division by zero, on the server and on the page. Task 2,
   `test_a_total_of_zero_or_below_gives_no_weight_and_no_share`; Task 8,
   `test_the_head_and_the_strip_with_cash_far_below_zero`.

The strip with sixty holdings (Task 8, `test_sixty_holdings_fill_the_line`) and a holding with no
day change (Task 2, `test_a_holding_with_no_day_change_adds_nothing`) are tested too.

## Files

| File | Task | What it holds |
|---|---|---|
| `src/fairband/portfolio/__init__.py` | 1 | the package's docstring |
| `src/fairband/portfolio/entries.py` | 1 | `Kind`, `Transaction`, `Split`, `split_of` |
| `src/fairband/portfolio/positions.py` | 1 | `Position`, `Line`, `Short`, `Book`, `replay` |
| `src/fairband/portfolio/checks.py` | 2 | `RowText`, `Refusal`, `local_today`, `read_row`, `check_request`, `check_reversal` |
| `src/fairband/portfolio/figures.py` | 2 | `HoldingPrice`, `Holding`, `Totals`, `priced` |
| `src/fairband/store/migrations/015_transactions.sql` | 3 | the table and its two triggers |
| `src/fairband/store/transactions.py` | 3 | `all_transactions`, `request_rows`, `next_id`, `append` |
| `src/fairband/web/portfolio_api.py` | 4 | the four routes |
| `src/fairband/mcp/server.py` | 5 | `portfolio`, `portfolio_transactions` |
| `src/fairband/web/static/design-system/components/bundle.js`, `bundle.css`, `index.d.ts` | 6, 7 | the seven columns, the scope, the pointer, the header's widths |
| `src/fairband/web/static/app.js` | 7, 8 | the view mode, the portfolio's columns and sort, the pointer |
| `src/fairband/web/static/controls.js` | 7 | the seventh view, its tabs and its address |
| `src/fairband/web/static/portfolio.js` | 7, 8 | the figures, the head, the strip, the tabs, the list |
| `src/fairband/web/static/portfolio_form.js` | 9 | Record a transaction |
| `src/fairband/web/static/index.html` | 7, 8, 9 | the panel, the scripts, the rules |
| `tests/portfolio/test_positions.py`, `test_checks.py`, `test_figures.py` | 1, 2 | the arithmetic |
| `tests/store/test_owner_transactions.py` | 3 | the store |
| `tests/web/test_portfolio_api.py` | 4 | the routes |
| `tests/web/test_portfolio_columns.py` | 6 | the bundle's seven columns and scope |
| `tests/web/test_portfolio_page.py` | 7, 8 | the view, the figures, the head, the strip, the list |
| `tests/web/test_portfolio_form.py` | 9 | the form |

`tests/portfolio/` has no `__init__.py`, as `tests/store/` has none; no basename above repeats one
in `tests/` (checked: `find tests -name 'test_positions.py' -o …`).

---

## Task 1: The records and the replay (8.1 to 8.5)

**Files:**
- Create: `src/fairband/portfolio/__init__.py`, `src/fairband/portfolio/entries.py`,
  `src/fairband/portfolio/positions.py`
- Test: `tests/portfolio/test_positions.py`

**Interfaces:**
- Consumes: `fairband.refresh.inputs_splits.SplitRow` (`date`, `numerator`, `denominator` as
  floats).
- Produces:

Every record is a frozen dataclass; its fields in this order, a field with `= None` defaulting
to `None`:

```python
# entries.py
Kind = Literal["opening", "buy", "sell", "dividend", "deposit", "withdrawal", "reversal"]
KINDS: tuple[Kind, ...]  # in that order
# One stored row (8.1, 8.7). `price` is a buy's or a sale's price a share, and an opening
# position's average cost (ruling 6).
Transaction(id: int, kind: Kind, trade_date: date, symbol: str | None = None,
            shares: Decimal | None = None, price: Decimal | None = None,
            fee: Decimal | None = None, amount: Decimal | None = None,
            note: str | None = None, reverses: int | None = None)
Split(symbol: str, date: date, numerator: Decimal, denominator: Decimal)
    .ratio -> Decimal   # numerator ÷ denominator
    .pair -> str        # "10-for-1", "1-for-3": each count with no ".0"
    .words -> str       # "2-for-1 split", "1-for-3 reverse split"
def split_of(symbol: str, row: SplitRow) -> Split: ...  # Decimal(str(row.numerator)), …

# positions.py
Position(symbol: str, shares: Decimal, cost_basis: Decimal)
    .average_cost -> Decimal  # cost_basis ÷ shares, at full precision
# A line of the list (11.2), oldest first: a row (a reversal has none) or a split. `cash` is the
# row's effect on cash, signed, None where it has none; `realised` a sale's in force;
# `reversed_on` the date of the reversal that names the row; `before` and `after` a split's
# shares held before it and after it.
Line(trade_date: date, row: Transaction | None = None, split: Split | None = None,
     cash: Decimal | None = None, realised: Decimal | None = None,
     reversed_on: date | None = None, before: Decimal | None = None,
     after: Decimal | None = None)
Short(sale: Transaction, held: Decimal)
# `positions` by ticker, shares above zero; `short` the first sale, in order, that sells more
# than is held; `unearned` the first dividend whose ticker was held on no day up to it.
Book(positions: tuple[Position, ...], cash: Decimal, realised: Decimal, dividends: Decimal,
     lines: tuple[Line, ...], short: Short | None, unearned: Transaction | None)
def replay(rows: Sequence[Transaction], splits: Mapping[str, Sequence[Split]],
           price_dates: Mapping[str, date | None]) -> Book: ...
```

The replay's rules, each from the design: rows in force are neither a reversal nor reversed;
they are read by date, then id (8.3); each kind moves shares, cost basis and cash as 8.1's table
says; a sale's realised gain is shares × price − fee − shares × the average cost before it, and
it takes shares × that average cost off the cost basis (8.4); a position whose shares reach zero
leaves with a cost basis of zero; a split of a ticker counts where its date is on or before the
ticker's price date (`price_dates`, 8.5), and before the first row dated on or after it, it
multiplies the shares held by its ratio and rounds them to six decimals
(`quantize(Decimal("0.000001"))`); its line is written only where shares were held before it. A
sale of more shares than are held is the book's `short` (with `held` zero for a ticker not held);
the replay then carries that position at zero shares and zero cost. A dividend counts where the
ticker was held on some day on or before its date, else it is the book's `unearned`; either way
its amount is cash and `dividends`. No rounding anywhere else.

- [ ] **Step 1: Write the failing tests**

```python
"""The portfolio's arithmetic (spec 2026-12-09 portfolio, 8.1 to 8.5): the worked example of 8.4
row by row, to the cent, and each rule of the replay."""

from datetime import date
from decimal import Decimal

import pytest

from fairband.portfolio.entries import Split, Transaction, split_of
from fairband.portfolio.positions import replay
from fairband.refresh.inputs_splits import SplitRow

CENT, FOUR = Decimal("0.01"), Decimal("0.0001")
D9, J15, F10, M1 = date(2026, 12, 9), date(2027, 1, 15), date(2027, 2, 10), date(2027, 3, 1)


def row(
    ident: int, kind: str, day: date, symbol: str | None = None, *, shares: str | None = None,
    price: str | None = None, fee: str | None = None, amount: str | None = None,
    reverses: int | None = None,
) -> Transaction:
    """A row whose figures are written as the owner types them."""
    def number(text: str | None) -> Decimal | None:
        return None if text is None else Decimal(text)
    return Transaction(ident, kind, day, symbol, number(shares), number(price), number(fee),
                       number(amount), None, reverses)  # type: ignore[arg-type]


EXAMPLE = [
    row(1, "opening", D9, amount="24500.00"),
    row(2, "opening", D9, "MSFT", shares="120", price="302.40"),
    row(3, "buy", J15, "MSFT", shares="30", price="480.00", fee="1.00"),
    row(4, "sell", F10, "MSFT", shares="50", price="500.00", fee="1.00"),
]
SPLIT = split_of("MSFT", SplitRow(M1, 2.0, 1.0))
AT = {"MSFT": M1}


@pytest.mark.parametrize(
    ("rows", "splits", "shares", "basis", "average", "cash"),
    [
        (1, (), None, None, None, "24500.00"),
        (2, (), "120", "36288.00", "302.4000", "24500.00"),
        (3, (), "150", "50689.00", "337.9267", "10099.00"),
        (4, (), "100", "33792.67", "337.9267", "35098.00"),
        (4, (SPLIT,), "200", "33792.67", "168.9633", "35098.00"),
    ],
)
def test_the_worked_example_row_by_row(rows, splits, shares, basis, average, cash) -> None:
    book = replay(EXAMPLE[:rows], {"MSFT": splits}, AT)
    if shares is None:
        assert book.positions == ()
    else:
        [held] = book.positions
        assert (held.symbol, held.shares) == ("MSFT", Decimal(shares))
        assert held.cost_basis.quantize(CENT) == Decimal(basis)
        assert held.average_cost.quantize(FOUR) == Decimal(average)
    assert book.cash.quantize(CENT) == Decimal(cash)
```

and, each in this file:

- `test_the_split_s_figures_read_from_their_text`: `SPLIT.ratio == Decimal("2")`,
  `SPLIT.pair == "2-for-1"`, `SPLIT.words == "2-for-1 split"`, and
  `split_of("X", SplitRow(M1, 1.0, 3.0)).words == "1-for-3 reverse split"`.
- `test_the_sale_s_realised_gain_is_at_the_average_cost_before_it`: on `EXAMPLE`,
  `book.realised.quantize(CENT) == Decimal("8102.67")`, the sale's line's `realised` the same and
  its `cash == Decimal("24999.00")`.
- `test_a_sale_of_every_share_leaves_no_holding`: `EXAMPLE[:3]` and a sale of 150 at 500.00 →
  `positions == ()`, `cash == Decimal("85099.00")`.
- `test_two_tickers_keep_their_own_cost`: `EXAMPLE` and an opening of GOOG, 180 at 151.20 →
  the symbols are `("GOOG", "MSFT")` and GOOG's cost basis is `Decimal("27216.00")`.
- `test_a_split_counts_from_its_date`, parametrized on the buy's date: an opening of 100 MSFT at
  10.00 on 2027-02-01, a buy of 10 at 20.00 on the date, `SPLIT` on 2027-03-01 → 210 shares for a
  buy on 2027-03-01 (already in the new shares), 220 for a buy on 2027-02-28.
- `test_a_reverse_split_then_a_sale_of_33_333333_leaves_no_holding`: an opening of 100 X, a
  1-for-3 split on M1, `price_dates` `{"X": M1}` → 33.333333 shares; a sale of 33.333333 on
  2027-03-02 → `positions == ()`.
- `test_a_split_after_the_price_date_changes_nothing`: `EXAMPLE` with `SPLIT` and
  `{"MSFT": date(2027, 2, 28)}` → 100 shares, and no split line.
- `test_a_reversal_leaves_out_both_rows`, parametrized on one row of each kind but reversal
  (opening cash, opening MSFT, buy, sale, dividend, deposit, withdrawal) placed after `EXAMPLE[:2]`
  with id 9, and a reversal id 10 dated 2027-03-02 naming it → the book's positions and cash equal
  `replay(EXAMPLE[:2], {}, AT)`'s, the row's line has `reversed_on == date(2027, 3, 2)` and no
  line has a reversal for its row.
- `test_a_past_dated_buy_changes_a_later_sale_s_realised_gain`: `EXAMPLE` and a buy of 50 at
  200.00 dated 2027-01-01, id 5 → `realised.quantize(CENT) == Decimal("9826.75")`.
- `test_cash_may_fall_below_zero`: a buy of 10 at 100.00, fee 1.00, alone →
  `cash == Decimal("-1001.00")`.
- `test_a_sale_of_more_than_is_held_is_the_book_s_short`: an opening of 10 and a sale of 15 →
  `short.sale.id == 2` and `short.held == 10`; a sale of a ticker never held →
  `short.held == 0`; `EXAMPLE` → `short is None`.
- `test_a_dividend_needs_its_ticker_held_on_or_before_its_date`: `EXAMPLE[:3]`, a sale of 150 on
  F10 and a dividend of 75.00 on M1 → `unearned is None`, `dividends == Decimal("75.00")`, the
  dividend's line's cash +75.00; a dividend on AAPL, never held → `unearned` is it; a dividend on
  MSFT dated 2026-12-01, before its opening → `unearned` is it.
- `test_the_lines_read_oldest_first_and_carry_each_row_s_cash`: `EXAMPLE` with `SPLIT` →
  `[line.row.kind if line.row else "split" for line in book.lines] ==
  ["opening", "opening", "buy", "sell", "split"]`; the cash effects are `24500.00`, `None`,
  `-14401.00`, `24999.00`, `None`; the split's line has `before == 100`, `after == 200`; a deposit
  of 500.00 reads +500.00, a withdrawal of 200.00 −200.00.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/portfolio/test_positions.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'fairband.portfolio'`.

- [ ] **Step 3: Write the package**

The package's docstring: "The owner's portfolio (spec 2026-12-09 portfolio): the transactions he
records, the positions and the cash they give, and the figures at a price. Pure functions: no
store and no clock inside." `entries.py`, then `positions.py`, by the interfaces and the rules
above.

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest -q tests/portfolio/test_positions.py`
Expected: PASS.

- [ ] **Step 5: Run the full check and commit**

Message: "Add the portfolio's records and the replay that gives the positions, the cash, the
realised gains and the list's lines from the owner's transactions and the stored splits."

---

## Task 2: The checks of a write (8.6) and the figures at a price (9)

**Files:**
- Create: `src/fairband/portfolio/checks.py`, `src/fairband/portfolio/figures.py`
- Test: `tests/portfolio/test_checks.py`, `tests/portfolio/test_figures.py`

**Interfaces:**
- Consumes: Task 1's `Transaction`, `Split`, `Book`, `replay`;
  `fairband.policy.settings.exchange_symbol`.
- Produces:

Frozen dataclasses again, written as in Task 1:

```python
# checks.py
# A row of a request as the page sends it: each number the text the owner typed.
RowText(kind: str, date: str, ticker: str | None = None, shares: str | None = None,
        price: str | None = None, fee: str | None = None, amount: str | None = None,
        note: str | None = None, line: int | None = None)
class Refusal(ValueError):
    """One sentence of 8.6; `str()` leads it with "line N: " where the row has a line."""
    def __init__(self, sentence: str, line: int | None = None) -> None: ...
def local_today(now: datetime, zone: tzinfo | None = None) -> date: ...
    # now.astimezone(zone).date(): the computer's own date where zone is None
def read_row(given: RowText, ident: int, today: date) -> Transaction: ...
def check_request(held: Sequence[Transaction],
                  new: Sequence[tuple[Transaction, int | None]],  # each row with its line
                  splits: Mapping[str, Sequence[Split]],
                  price_dates: Mapping[str, date | None],
                  on_screen: Collection[str]) -> None: ...  # tickers whose row has a price
def check_reversal(held: Sequence[Transaction], target: int,
                   splits: Mapping[str, Sequence[Split]],
                   price_dates: Mapping[str, date | None]) -> Transaction: ...
    # the row reversed; KeyError(target) where no row has that id

# figures.py
HoldingPrice(price: Decimal | None, price_date: date | None,
             day_change: Decimal | None,  # the Screen row's, in percent
             off_screen: bool)
# `gain_share` gain ÷ cost basis; `weight` market value ÷ total value, None where the total is
# 0 or less; `day` shares × (price − previous close), 0 with no day change.
Holding(symbol: str, shares: Decimal, average_cost: Decimal, cost_basis: Decimal,
        price: Decimal | None, price_date: date | None, day_change: Decimal | None,
        market_value: Decimal | None, gain: Decimal | None, gain_share: Decimal | None,
        weight: Decimal | None, day: Decimal, off_screen: bool)
# `day_share` day ÷ (total value − day), None where that is 0 or less.
Totals(holdings: Decimal, cash: Decimal, total_value: Decimal, cost_basis: Decimal,
       gain: Decimal, gain_share: Decimal | None, day: Decimal, day_share: Decimal | None,
       realised: Decimal, dividends: Decimal)
def priced(book: Book,
           prices: Mapping[str, HoldingPrice]) -> tuple[tuple[Holding, ...], Totals]: ...
```

A holding with no price has no market value, gain or weight and adds nothing to Holdings or to
the gain; its cost basis still counts in Cost basis. The previous close is
price ÷ (1 + day change ÷ 100).

**The sentences.** `read_row` refuses, in this order, with these words, `{kind}` being "an opening
position", "a buy", "a sale", "a dividend", "a deposit" or "a withdrawal" and a date written
`f"{d.day} {d:%b %Y}"`:

| Case | Sentence |
|---|---|
| a kind not in the six | `a transaction is an opening position, a buy, a sale, a dividend, a deposit or a withdrawal` |
| a field the kind needs, missing (an opening position with a ticker, shares or a price is a holding; else it is cash) | `{kind} needs a ticker` · `{kind} needs shares` · `{kind} needs a price` · `{kind} needs an amount` · `an opening position needs its average cost` |
| a field the kind does not take | `{kind} takes no ticker` (or `shares`, `price`, `fee`, `amount`) |
| a date not written `YYYY-MM-DD`, or no calendar date | `a date is written as 2027-01-15` |
| a date after today | `{date} is after today` |
| a number that is not digits with one point and an optional sign | `{text!r} is not a number` |
| shares, price, amount at or below zero; a fee below zero | `shares are above zero` · `a price is above zero` (an opening position: `an average cost is above zero`) · `an amount is above zero` · `a fee is zero or above` |
| shares with more than six decimals; money with more than four | `shares take at most six decimals` · `money takes at most four decimals` |
| a ticker that is no symbol | `exchange_symbol`'s own: `'BRK B' is not a symbol` |
| a note over 200 characters (blank is none) | `a note is at most 200 characters` |

`check_request` refuses, each led by the failing new row's line where it has one:

| Case | Sentence |
|---|---|
| no row | `a request records one transaction at least` |
| a buy or an opening position whose ticker is not in `on_screen` | `JPM is not on Fairband's Screen` |
| an opening position dated before a split of its ticker that counts | `NVDA split 10-for-1 on 10 Jun 2024, after this date: enter today's shares and cost under today's date` |
| a sale of a ticker not held on its date (`short.held == 0`) | `MSFT is not held on 1 Dec 2026` |
| a sale that sells more than is held, the new row's or a later one's | `the sale of MSFT on 10 Feb 2027 sells 100 shares where 90 are held` |
| a dividend whose ticker was held on no day up to it | `AAPL was not held on or before 1 Mar 2027` |

`check_reversal` refuses: `a reversal is never reversed: record the transaction again`;
`transaction 2 is already reversed`; and, where the sequence without the row has a `short` or an
`unearned`, `reverse the sale of 10 Feb 2027 first` or `reverse the dividend of 1 Mar 2027 first`.
Shares in a sentence are written `f"{d.normalize():,f}"`.

- [ ] **Step 1: Write the failing tests**

`tests/portfolio/test_checks.py`:

```python
"""What a write must pass (spec 2026-12-09 portfolio, 8.6), each refusal with its sentence."""

from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from fairband.portfolio.checks import (
    Refusal, RowText, check_request, check_reversal, local_today, read_row,
)
from fairband.portfolio.entries import Split, Transaction

TODAY = date(2027, 3, 2)
NOTE = "x" * 201


@pytest.mark.parametrize(
    ("given", "sentence"),
    [
        (RowText("buy", "15/01/2027", "MSFT", "30", "480.00"), "a date is written as 2027-01-15"),
        (RowText("buy", "2027-02-30", "MSFT", "30", "480.00"), "a date is written as 2027-01-15"),
        (RowText("buy", "2027-03-03", "MSFT", "30", "480.00"), "3 Mar 2027 is after today"),
        (
            RowText("reversal", "2027-01-15"),
            "a transaction is an opening position, a buy, a sale, a dividend, a deposit or a"
            " withdrawal",
        ),
        (RowText("buy", "2027-01-15", "MSFT", "30"), "a buy needs a price"),
        (RowText("sell", "2027-01-15", None, "30", "480.00"), "a sale needs a ticker"),
        (RowText("opening", "2027-01-15", "MSFT", "30"), "an opening position needs its average cost"),
        (RowText("opening", "2027-01-15"), "an opening position needs an amount"),
        (RowText("deposit", "2027-01-15", "MSFT", amount="100"), "a deposit takes no ticker"),
        (RowText("dividend", "2027-01-15", "MSFT", "3", amount="9"), "a dividend takes no shares"),
        (RowText("opening", "2027-01-15", "MSFT", "3", "9", fee="1"), "an opening position takes no fee"),
        (RowText("buy", "2027-01-15", "MSFT", "0", "480.00"), "shares are above zero"),
        (RowText("buy", "2027-01-15", "MSFT", "-5", "480.00"), "shares are above zero"),
        (RowText("buy", "2027-01-15", "MSFT", "5", "0"), "a price is above zero"),
        (RowText("opening", "2027-01-15", "MSFT", "5", "0"), "an average cost is above zero"),
        (RowText("deposit", "2027-01-15", amount="0"), "an amount is above zero"),
        (RowText("buy", "2027-01-15", "MSFT", "5", "9", fee="-1"), "a fee is zero or above"),
        (RowText("buy", "2027-01-15", "MSFT", "1.1234567", "9"), "shares take at most six decimals"),
        (RowText("buy", "2027-01-15", "MSFT", "1", "480.12345"), "money takes at most four decimals"),
        (RowText("buy", "2027-01-15", "MSFT", "12x", "9"), "'12x' is not a number"),
        (RowText("buy", "2027-01-15", "BRK B", "1", "9"), "'BRK B' is not a symbol"),
        (RowText("deposit", "2027-01-15", amount="9", note=NOTE), "a note is at most 200 characters"),
    ],
)
def test_a_row_is_refused_with_its_sentence(given: RowText, sentence: str) -> None:
    with pytest.raises(Refusal) as refused:
        read_row(given, 1, TODAY)
    assert str(refused.value) == sentence
```

and in the same file:

- `test_read_row_reads_each_kind`, parametrized: `RowText("buy", "2027-01-15", "msft", "30",
  "480.00", "1.00", note="  first lot ")` → `Transaction(7, "buy", J15, "MSFT", Decimal("30"),
  Decimal("480.00"), Decimal("1.00"), None, "first lot")`; an opening position with a ticker keeps
  its cost in `price`; an opening of cash keeps `amount`; a blank note is `None`.
- `test_a_refusal_names_its_line`: `str(Refusal("JPM is not on Fairband's Screen", 3)) ==
  "line 3: JPM is not on Fairband's Screen"`.
- `test_today_is_the_date_on_the_computer_s_clock`: `local_today(datetime(2026, 12, 9, 22, 30,
  tzinfo=UTC), timezone(timedelta(hours=3))) == date(2026, 12, 10)` and with
  `timezone(timedelta(hours=-5))` `date(2026, 12, 9)`.
- `test_a_buy_names_a_ticker_on_the_screen_with_a_price`: a buy of JPM, line None, with
  `on_screen={"MSFT"}` → "JPM is not on Fairband's Screen"; an opening of JPM on line 2 →
  "line 2: JPM is not on Fairband's Screen"; a buy of MSFT passes.
- `test_an_opening_dated_before_a_split_is_refused_and_a_buy_is_not`: NVDA's
  `Split("NVDA", date(2024, 6, 10), Decimal("10"), Decimal("1"))`, price date 2027-03-01: an
  opening dated 2024-06-07 → "NVDA split 10-for-1 on 10 Jun 2024, after this date: enter today's
  shares and cost under today's date"; a buy dated 2024-06-07 passes; an opening dated 2024-06-07
  with the price date 2024-06-07 (the split not yet counted) passes.
- `test_a_sale_names_a_ticker_held_on_its_date`: held, an opening of 100 MSFT on D9; a sale dated
  2026-12-01 → "MSFT is not held on 1 Dec 2026".
- `test_a_past_dated_sale_that_leaves_a_later_sale_short_is_refused`: held, an opening of 100 on
  D9 and a sale of 100 on F10; new, a sale of 10 on J15 → "the sale of MSFT on 10 Feb 2027 sells
  100 shares where 90 are held".
- `test_a_dividend_after_the_sale_of_every_share_is_accepted_and_one_never_held_is_not`: the
  second → "AAPL was not held on or before 1 Mar 2027".
- `test_cash_below_zero_is_accepted`: a buy with no deposit passes.
- `test_a_request_with_no_row_is_refused` → "a request records one transaction at least".
- `test_the_reversal_rules`, parametrized: an id no row has → `KeyError`; a reversal's id → "a
  reversal is never reversed: record the transaction again"; a reversed row → "transaction 2 is
  already reversed"; the buy a later sale needs → "reverse the sale of 10 Feb 2027 first"; the
  opening a dividend needs → "reverse the dividend of 1 Mar 2027 first"; a deposit → passes and
  answers that row.

`tests/portfolio/test_figures.py`:

```python
"""The figures at a price (spec 2026-12-09 portfolio, 9), held to the worked example of 8.4."""

def test_the_worked_example_at_a_price() -> None:
    book = replay(EXAMPLE, {"MSFT": (SPLIT,)}, AT)
    [held], totals = priced(book, {"MSFT": HoldingPrice(Decimal("250.00"), M1, Decimal("1.25"), False)})
    assert held.market_value == Decimal("50000.00")
    assert held.gain.quantize(CENT) == Decimal("16207.33")
    assert held.gain_share.quantize(FOUR) == Decimal("0.4796")
    assert held.weight.quantize(FOUR) == Decimal("0.5876")
    assert (totals.holdings, totals.cash.quantize(CENT)) == (Decimal("50000.00"), Decimal("35098.00"))
    assert totals.total_value.quantize(CENT) == Decimal("85098.00")
    assert totals.cost_basis.quantize(CENT) == Decimal("33792.67")
    assert totals.day.quantize(CENT) == Decimal("617.28")
    assert totals.day_share.quantize(FOUR) == Decimal("0.0073")
    assert totals.realised.quantize(CENT) == Decimal("8102.67")
```

(`EXAMPLE`, `SPLIT`, `AT`, `CENT` and `FOUR` as in `test_positions.py`, written again in this file.)
And:

- `test_a_holding_with_no_day_change_adds_nothing`: the same with `day_change=None` →
  `held.day == 0` and `totals.day == 0`.
- `test_a_total_of_zero_or_below_gives_no_weight_and_no_share`: the example and a withdrawal of
  95,098.00 on M1 → total value −10,000.00, `held.weight is None`, `totals.day_share is None`,
  `totals.gain_share` still 0.4796.
- `test_a_holding_off_the_screen_keeps_its_stored_price`:
  `HoldingPrice(Decimal("42.5"), date(2026, 11, 3), None, True)` → `off_screen` true and the
  market value at 42.5.
- `test_a_holding_with_no_price_counts_in_no_figure`: `HoldingPrice(None, None, None, True)` →
  `market_value is None`, `weight is None`, Holdings 0, Cost basis its cost basis.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/portfolio`
Expected: FAIL, `ImportError` on `fairband.portfolio.checks`.

- [ ] **Step 3: Write `checks.py` and `figures.py`**, by the interfaces, the sentences and the
  rules above.

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest -q tests/portfolio`
Expected: PASS.

- [ ] **Step 5: Run the full check and commit**

Message: "Add the checks a transaction must pass, each refusal in one sentence, and the figures
of the holdings and the portfolio at a price."

---

## Task 3: The table and the store (8.2, 8.7)

**Files:**
- Create: `src/fairband/store/migrations/015_transactions.sql`,
  `src/fairband/store/transactions.py`, `tests/store/test_owner_transactions.py`
- Modify: `tests/store/test_db.py`, `tests/web/test_app.py:4852`,
  `tests/refresh/test_run_revalue.py:694`

**Interfaces:**
- Consumes: `fairband.store.db.transaction`, `fairband.store._codec` (`dump_decimal`,
  `load_decimal`, `dump_date`, `load_date`, `dump_stamp`); Task 1's `Transaction`.
- Produces:

```python
def all_transactions(conn: sqlite3.Connection) -> list[Transaction]: ...  # by trade date, then id
def request_rows(conn: sqlite3.Connection, key: str) -> list[Transaction]: ...  # by place
def next_id(conn: sqlite3.Connection) -> int: ...  # one above the greatest id; 1 on none
def append(
    conn: sqlite3.Connection, key: str, rows: Sequence[Transaction], at: datetime
) -> list[Transaction]: ...
```

`append` runs in `transaction(conn, immediate=True)`, so it joins a caller's: where `key` has rows
it writes nothing and answers them; else it inserts each row with its own id, its place in
`rows` (0, 1, …) and `recorded_at = at`, and answers `rows`.

The migration, whole:

```sql
-- The owner's transactions (spec 2026-12-09 portfolio, 8.2 and 8.7). One row a transaction he
-- records, never changed and never deleted: a correction is a reversal, a row that names the row
-- it reverses. A request's rows share its key, each at its place, so a request sent twice writes
-- once. Each entered number is decimal text. The table is keyed by ticker, as watchlist_entries
-- is: a holding is of one share class.
CREATE TABLE transactions (
    id INTEGER PRIMARY KEY,
    recorded_at TEXT NOT NULL,
    request_key TEXT NOT NULL,
    place INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (
        kind IN ('opening', 'buy', 'sell', 'dividend', 'deposit', 'withdrawal', 'reversal')
    ),
    trade_date TEXT NOT NULL,
    symbol TEXT,
    shares TEXT,
    price TEXT,       -- a buy's or a sale's price a share; an opening position's average cost
    fee TEXT,
    amount TEXT,
    note TEXT,
    reverses INTEGER REFERENCES transactions (id),
    UNIQUE (request_key, place)
);
CREATE UNIQUE INDEX transactions_reverses ON transactions (reverses);
CREATE TRIGGER transactions_never_changed BEFORE UPDATE ON transactions
BEGIN
    SELECT RAISE(ABORT, 'a transaction is never changed');
END;
CREATE TRIGGER transactions_never_deleted BEFORE DELETE ON transactions
BEGIN
    SELECT RAISE(ABORT, 'a transaction is never deleted');
END;
```

- [ ] **Step 1: Write the failing tests, and move the pins of the migrations**

`tests/store/test_owner_transactions.py` (the `conn` fixture of `tests/store/conftest.py`, migrated):

- `test_a_request_s_rows_read_by_date_then_id`: append rows 1 (2027-01-15), 2 (2026-12-09) and 3
  (2026-12-09) under one key → `[t.id for t in all_transactions(conn)] == [2, 3, 1]`, and
  `next_id(conn) == 4`.
- `test_numbers_are_stored_as_the_text_entered`:
  `conn.execute("SELECT shares, price, fee FROM transactions").fetchone() == ("30", "480.00", "1.00")`.
- `test_a_repeated_request_key_writes_nothing_and_answers_the_first_rows`: a second `append` under
  the key with other rows answers the first rows and the table still holds them alone.
- `test_an_update_and_a_delete_abort`: `pytest.raises(sqlite3.IntegrityError, match="a
  transaction is never changed")` on `UPDATE transactions SET note = 'x'`, and `match="a
  transaction is never deleted"` on `DELETE FROM transactions`.
- `test_a_row_is_reversed_once`: two reversals naming one id → the second append raises
  `sqlite3.IntegrityError`.
- `test_rows_inside_a_caller_s_transaction_join_it`: `append` inside `transaction(conn,
  immediate=True)` that then raises leaves no row.

In `tests/store/test_db.py`: `_ALL` gains `"015_transactions.sql"`; `_TABLES` gains
`"transactions"`; the eight `applied_versions(conn) == [1, …, 14]` read `[1, …, 15]`
(`test_empty_db_migrates` and the seven `test_migration_0NN_…` that migrate to the end);
`test_cli_migrate`'s list ends `"Applied 015_transactions.sql"`; and a new test:

```python
def test_migration_015_adds_the_transactions_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection
) -> None:
    """A store at 014 takes 015: the table, empty, with its two triggers and the unique index on
    the row a reversal names (spec 2026-12-09 portfolio, 8.7)."""
    folder = _migrations_dir(tmp_path, {})
    for filename in _ALL[1:14]:
        (folder / filename).write_bytes(_packaged(filename))
    with monkeypatch.context() as patched:
        patched.setattr(db, "_MIGRATIONS", folder)
        assert migrate(conn) == _ALL[:14]
    assert migrate(conn) == ["015_transactions.sql"]
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
    assert {"transactions", "transactions_reverses", "transactions_never_changed",
            "transactions_never_deleted"} <= names
    assert conn.execute("SELECT count(*) FROM transactions").fetchone()[0] == 0
```

`tests/web/test_app.py:4852` (`test_serve_cli_parses_port`) reads `[1, …, 15]`;
`tests/refresh/test_run_revalue.py:694`
(`test_the_migration_keeps_the_records_of_a_company_whose_ticker_changed`) reads
`migrate(conn) == ["014_share_classes.sql", "015_transactions.sql"]`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/store/test_owner_transactions.py tests/store/test_db.py`
Expected: FAIL (no module `fairband.store.transactions`; `_ALL` one longer than the files).

- [ ] **Step 3: Write the migration and the module**

- [ ] **Step 4: Run them and see them pass**, then
  `uv run pytest -q tests/web/test_app.py::test_serve_cli_parses_port tests/refresh/test_run_revalue.py`.

- [ ] **Step 5: Run the full check and commit**

Message: "Add migration 015, the owner's transactions, append-only by two triggers, and the store
module that appends a request's rows once and reads them in order, and rewrite test_empty_db_migrates,
the seven migration tests that read the applied versions, test_cli_migrate, test_serve_cli_parses_port
and test_the_migration_keeps_the_records_of_a_company_whose_ticker_changed to read migration 015."

---

## Task 4: The four routes (12.1)

**Files:**
- Create: `src/fairband/web/portfolio_api.py`, `tests/web/test_portfolio_api.py`
- Modify: `src/fairband/web/app.py` (one line after `add_watchlist_routes(app, conn_factory, clock)`)

**Interfaces:**
- Consumes: Tasks 1 to 3; `screen_rows` in `create_app`; `latest_price` (`refresh/inputs.py`);
  `splits_for` (`refresh/inputs_splits.py`); `WriterOf` (`web/agents_api.py`).
- Produces:

```python
OWNERS_RECORD = "recording a transaction is the owner's"

class RowBody(BaseModel):
    kind: str
    date: str
    ticker: str | None = None
    shares: str | None = None
    price: str | None = None
    fee: str | None = None
    amount: str | None = None
    note: str | None = None
    line: int | None = None

class RecordBody(BaseModel):
    key: Annotated[str, Field(min_length=1, max_length=64)]
    rows: Annotated[list[RowBody], Field(max_length=500)]

class ReversalBody(BaseModel):
    key: Annotated[str, Field(min_length=1, max_length=64)]

def add_portfolio_routes(
    app: FastAPI,
    conn_factory: Callable[[], sqlite3.Connection],
    clock: Callable[[], datetime],
    rows_of: Callable[[date], list[dict[str, Any]]],
) -> None: ...
```

Registered in `create_app` as
`add_portfolio_routes(app, conn_factory, clock, lambda today: screen_rows(today)[0])`: the Screen's
rows at the stored prices (no live quotes), read before any write lock is taken. The read is
the Screen's own, of the whole universe: about 1.7 s on the live store, so each of the four
routes costs that. It is accepted for this build, measured in Task 11 and kept as B-396.

The answers, every number a JSON number:

- `GET /api/portfolio` → `{"holdings": [...], "totals": {...}, "transactions": n}`, a holding
  `{"ticker", "shares", "cost", "costBasis", "price", "priceDate", "dayChange", "marketValue",
  "gainValue", "gain", "weight", "offScreen"}` by ticker, `gain` and `weight` fractions; the
  totals `{"holdings", "cash", "totalValue", "costBasis", "gainValue", "gain", "dayValue", "day",
  "realised", "dividends"}`; `transactions` the rows in force (neither a reversal nor reversed).
  The price dates the replay reads are each ticker's Screen row's, else `latest_price`'s.
- `GET /api/portfolio/transactions?limit=` → `{"lines": [...]}`, newest first (by date, then id,
  descending; a split after the rows of its date), `limit` newest lines where given, a line
  `{"id", "kind", "date", "ticker", "shares", "price", "fee", "amount", "note", "cash",
  "realised", "reversedOn"}` or a split's `{"kind": "split", "date", "ticker", "words",
  "before", "after"}`.
- `POST /api/portfolio/transactions` → 200 `{"rows": [...], "portfolio": {...}}`, the rows in the
  line's form; a repeated key answers the first request's rows and writes nothing.
- `POST /api/portfolio/transactions/{id}/reversal` → 200 `{"portfolio": {...}}`; 404
  `no transaction {id}`.
- A refusal of 8.6 is 400 with its sentence; an agent is 403 `OWNERS_RECORD` on both writes.

- [ ] **Step 1: Write the failing tests**

```python
"""The portfolio's routes (spec 2026-12-09 portfolio, 12.1): the answers' shapes, the owner's
writes, all or none, and the price of a holding off the Screen. The fixture's AAPL (valued) and
AAL (refused) both stand on the Screen at $150.00 of 30 Oct 2026."""

NOW = datetime(2027, 3, 2, 12, 0, tzinfo=UTC)
AGENT = HEADER | {PRINCIPAL_HEADER: "agent", ACTOR_HEADER: "claude-opus-5-5"}
OPENING = [
    {"kind": "opening", "date": "2026-12-09", "amount": "10000"},
    {"kind": "opening", "date": "2026-12-09", "ticker": "AAPL", "shares": "10", "price": "120",
     "line": 1},
]


@pytest.fixture
def portfolio(client_with_clock: Callable[[datetime], TestClient]) -> TestClient:
    return client_with_clock(NOW)


def _record(client: TestClient, key: str, rows: list[dict[str, Any]], **headers: str) -> Response:
    return client.post("/api/portfolio/transactions", json={"key": key, "rows": rows},
                       headers=HEADER | headers)


def test_a_request_writes_its_rows_and_answers_the_portfolio(portfolio: TestClient) -> None:
    answer = _record(portfolio, "k1", OPENING)
    assert answer.status_code == 200, answer.text
    body = answer.json()
    assert [r["id"] for r in body["rows"]] == [1, 2]
    [held] = body["portfolio"]["holdings"]
    assert held == {
        "ticker": "AAPL", "shares": 10, "cost": 120, "costBasis": 1200, "price": 150,
        "priceDate": "2026-10-30", "dayChange": None, "marketValue": 1500, "gainValue": 300,
        "gain": 0.25, "weight": pytest.approx(1500 / 11500), "offScreen": False,
    }
    totals = body["portfolio"]["totals"]
    assert (totals["cash"], totals["totalValue"], totals["costBasis"]) == (10000, 11500, 1200)
    assert body["portfolio"]["transactions"] == 2
    assert portfolio.get("/api/portfolio").json() == body["portfolio"]
```

and:

- `test_an_empty_portfolio`: `GET /api/portfolio` → holdings `[]`, every total 0 (`gain` and
  `day` `None`), `transactions` 0; `GET /api/portfolio/transactions` → `{"lines": []}`.
- `test_a_repeated_key_writes_nothing_and_answers_the_first_rows`: `_record` twice under "k1",
  the second with a deposit → the same ids, and `transactions` still 2.
- `test_two_tabs_that_sell_every_share_write_one_sale`: after `OPENING`, two sales of 10 AAPL at
  150 dated 2027-03-02 under keys "a" and "b" → the first 200, the second 400 with
  `{"detail": "AAPL is not held on 2 Mar 2027"}`.
- `test_all_or_none_names_the_line`: `OPENING` and an opening of JPM on line 2 → 400
  `{"detail": "line 2: JPM is not on Fairband's Screen"}`, and the portfolio is still empty.
- `test_a_refused_company_on_the_screen_may_be_held`: an opening of AAL passes.
- `test_a_date_after_the_computer_s_today_is_refused`: a deposit dated 2027-03-04 → 400 "4 Mar
  2027 is after today" (the day after tomorrow in UTC, so after today in every zone).
- `test_an_agent_records_nothing`: `_record(…, **AGENT)` and a reversal under `AGENT` → 403
  `{"detail": "recording a transaction is the owner's"}`.
- `test_a_write_without_the_header_is_refused`: a post with no header → 403
  `{"detail": "missing X-Fairband-Request header"}`.
- `test_a_reversal_takes_its_row_out_and_the_list_says_so`: after `OPENING`, reverse 2 →
  holdings `[]`; the list's lines are row 2 with `"reversedOn": "2027-03-02"` then row 1, and no
  line has the kind `reversal`; a second reversal of 2 → 400 "transaction 2 is already reversed".
- `test_an_unknown_id_is_404`: reversal of 99 → 404 `{"detail": "no transaction 99"}`.
- `test_the_list_is_newest_first_and_takes_a_limit`: three rows → dates descending, ties by id
  descending; `?limit=1` → the newest alone; a buy's line carries `cash` −(shares × price + fee)
  and a sale's `realised`.
- `test_a_holding_off_the_screen_takes_its_stored_price`: through the store (`append`), an
  opening of 5 GONE at 30.00; through `record_response` and `insert_observations`, a quote of
  GONE, field `price`, 42.50, `as_of` 2026-11-03 → its holding has `"price": 42.5`,
  `"priceDate": "2026-11-03"`, `"offScreen": True`, `"marketValue": 212.5`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_portfolio_api.py`
Expected: FAIL, 404 on `/api/portfolio`.

- [ ] **Step 3: Write `portfolio_api.py` and register it**

The module's docstring names the four routes, the owner-only writes and the design. Each write:
`writer.principal != "owner"` → 403 first; then `rows_of(clock().date())`; then, in
`closing(conn_factory())` and `transaction(conn, immediate=True)`, `request_rows`, the rows, the
splits of every ticker in them (`split_of(symbol, s) for s in splits_for(conn, symbol)`), the
checks and `append`. A `Refusal` is a 400 with `str(refusal)`, a `KeyError` a 404.

- [ ] **Step 4: Run them and see them pass**

- [ ] **Step 5: Run the full check and commit**

Message: "Add the portfolio's four routes: the holdings and the totals at the stored prices, the
list of transactions, a request's rows written all or none by the owner alone, and a reversal."

---

## Task 5: The two MCP reads (12.2)

**Files:**
- Modify: `src/fairband/mcp/server.py`, `tests/mcp/test_server.py`,
  `playbook/fairband-research/reference/tools.md`, `docs/agents.md`, `README.md`

**Interfaces:**
- Consumes: Task 4's two GET routes.
- Produces: the tools `portfolio()` and `portfolio_transactions(limit: int | None = None)`, after
  `refresh_status` in `TOOL_NAMES` and in the server, before the vendor reads.

```python
    @server.tool(
        description="The owner's holdings, cash and totals at the stored prices, for a review of"
        " his portfolio he asked for."
    )
    def portfolio() -> dict[str, Any]:
        return answer(lambda: client.get("/api/portfolio"))

    @server.tool(
        description="The owner's transactions, newest first, each with its effect on cash and a"
        " sale's realised gain, and the splits as lines."
    )
    def portfolio_transactions(limit: int | None = None) -> dict[str, Any]:
        return answer(lambda: client.get("/api/portfolio/transactions", {"limit": limit}))
```

- [ ] **Step 1: Move the pins**

In `tests/mcp/test_server.py`: `SPEC_TOOLS` and `TOOL_NAMES`'s order gain `"portfolio"`,
`"portfolio_transactions"` after `"refresh_status"`; `READS` gains
`"portfolio": ({}, "/api/portfolio")` and
`"portfolio_transactions": ({"limit": 5}, "/api/portfolio/transactions?limit=5")` after
`refresh_status`'s; the count reads `assert len(TOOL_NAMES) == 58` with the comment's end
"…: 56; the portfolio's two reads (spec 2026-12-09 portfolio, 12.2): 58". `answers[-9:]` stays:
the nine vendor reads still close `READS`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/mcp/test_server.py tests/test_playbook.py`
Expected: FAIL (`TOOL_NAMES == SPEC_TOOLS`; `test_the_skill_names_every_tool` passes until Step 3).

- [ ] **Step 3: Write the tools and the documents**

- `tools.md`, after `refresh_status()`:
  - "`portfolio()`: the owner's holdings, his cash and the totals at the stored prices. A holding
    gives its ticker, `shares`, its average cost (`cost`), `costBasis`, `price` and `priceDate`,
    `marketValue`, the gain in dollars (`gainValue`) and as a share of the cost basis (`gain`),
    its `weight` in the portfolio, cash included, and `offScreen`, true where the company has
    left the Screen and the price is the newest Fairband stores. The totals add the sum of the
    realised gains and of the dividends. A company's report does not read it: call it only when
    the owner asks for a review of his portfolio."
  - "`portfolio_transactions(limit?)`: the owner's transactions, newest first, each with its
    effect on cash and a sale's realised gain, a reversed one with the date of its reversal, and
    each split that changed a holding as a line of its own; `limit` keeps the newest. A company's
    report does not read it either."
- `docs/agents.md:72-73`: "The tools: 58" and "Twenty-eight read the store (the screen, …, the
  policy, the Methodology page and the owner's portfolio and its transactions)".
- `README.md`: "58 MCP tools" in the diagram, "Exposes 58 tools", "The 58 tools" and "Stored
  data reads (28)", whose sentence ends "… policy settings, methodology docs, and the owner's
  portfolio".

- [ ] **Step 4: Run them and see them pass**

- [ ] **Step 5: Run the full check and commit**

Message: "Add the MCP reads portfolio and portfolio_transactions, which a company's report does
not call, list them in the tools reference and bring the tool counts to 58, and rewrite
test_every_spec_tool_is_registered to count 58."

---

## Task 6: The table's seven columns and its scope (10.3, 10.5)

**Files:**
- Modify: `src/fairband/web/static/design-system/components/bundle.js`, `bundle.css`,
  `index.d.ts`, `tests/web/test_column_help.py`, `tests/web/test_app.py`
- Test: `tests/web/test_portfolio_columns.py`

**Interfaces:**
- Produces, in the bundle, each a `// fairband:` patch naming the design's section:
  - seven catalog entries after `impliedDeclineRate`, each `scope: 'portfolio'`, `num: true`:
    `shares` "Shares" (`shareCount`), `cost` "Avg cost" (`money`), `costBasis` "Cost basis"
    (`wholeMoney`), `marketValue` "Market value" (`wholeMoney`), `gainValue` "Gain"
    (`signedWholeMoney`), `gain` "Gain %" (`signedPercent`), `weight` "Weight" (`percent`); a
    row with no figure draws `noFigureCell()`;
  - `COLUMN_HELP` gains the seven hovers of 10.3, verbatim, at its end in that order;
  - `var PORTFOLIO_COLUMNS = ['ticker', 'name', 'shares', 'cost', 'price', 'dayChange',
    'costBasis', 'marketValue', 'gainValue', 'gain', 'weight', 'fairValue', 'designation',
    'agentStance'];`
  - in `ScreenTable`, `function inScope(c) { return !c.scope || c.scope === p.scope; }`: the
    `shown` list's filter becomes `return c && all.indexOf(c) === i && inScope(c);`; the Columns
    menu's list stays
    `shown.concat(COLUMNS.filter(function (c) { return shown.indexOf(c) === -1; }))` and gains
    `.filter(inScope)` on the next line before `.map`;
  - the reset: `onClick` hands `(p.scope === 'portfolio' ? PORTFOLIO_COLUMNS :
    DEFAULT_COLUMNS).slice()`, and its words are
    `p.scope === 'portfolio' ? 'Reset to the default fourteen'` then, on the next line,
    `: 'Reset to the default nine')`;
  - the row: `className: cx(r.selected && 'is-selected', r.pointed && 'is-pointed')`,
    `onMouseEnter: p.onPoint ? function () { p.onPoint(r); } : null,`
    `onMouseLeave: p.onPoint ? function () { p.onPoint(null); } : null,`;
  - the Price cell: `r.offScreen && 'fb-screen__old'` in its class list and `title: r.offScreen ?
    'Price of ' + readable(r.priceDate) + ': the company is no longer on the Screen' : null`;
  - four helpers by `fmtCount`: `wholeMoney` (`$36,288`), `signedWholeMoney` (`+$20,938`,
    `−$1,831`, `$0` for anything that rounds to 0), `signedPercent` (`+57.7%`, `−19.9%`, `0.0%`
    for anything that reads 0.0), `shareCount` (up to six decimals, the zeros after the last digit
    dropped, the whole part grouped: `1,200`, `33.333333`); exported as `formatWholeMoney`,
    `formatSignedWholeMoney`, `formatSignedPercent`, `formatShares`, with `PORTFOLIO_COLUMNS`.
- `bundle.css`: `.fb-screen .fb-table td.fb-screen__old { color: var(--caution); }` and
  `.fb-table tbody tr.is-pointed td { background: var(--surface-hover); }`, after the rule of
  `tr.is-selected`.
- `index.d.ts`: `ScreenRow` gains `shares`, `cost`, `costBasis`, `marketValue`, `gainValue`,
  `gain`, `weight` (`number | null`, each optional), `offScreen?: boolean`, `pointed?: boolean`;
  `ScreenTableProps` gains `scope?: 'portfolio'` and `onPoint?: (row: ScreenRow | null) => void`,
  each with its doc comment; the five exports are declared.

- [ ] **Step 1: Write the failing tests**

`tests/web/test_portfolio_columns.py`, through `support.page.node`:

```python
HELD = {"ticker": "MSFT", "name": "Microsoft", "price": 476.88, "shares": 120, "cost": 302.4,
        "costBasis": 36288, "marketValue": 57225.6, "gainValue": 20937.6, "gain": 0.577,
        "weight": 0.135}
SEVEN = ["shares", "cost", "costBasis", "marketValue", "gainValue", "gain", "weight"]


def _cells(row: dict[str, Any], scope: str | None = "portfolio") -> dict[str, str]:
    props = {"rows": [row], "columns": ["ticker", *SEVEN]} | ({"scope": scope} if scope else {})
    tree = node("Fairband.ScreenTable", [props])
    heads = [e["props"]["data-key"] for e in elements(tree) if e.get("type") == "th"]
    cells = [e for e in elements(tree) if e.get("type") == "td"]
    return {key: text(cell) for key, cell in zip(heads, cells, strict=True)}


def test_the_seven_cells_on_a_holding() -> None:
    assert _cells(HELD) == {
        "ticker": "MSFT", "shares": "120", "cost": "$302.40", "costBasis": "$36,288",
        "marketValue": "$57,226", "gainValue": "+$20,938", "gain": "+57.7%", "weight": "13.5%",
    }
```

and:

- `test_a_row_with_none_of_the_portfolio_s_fields_draws_an_em_dash_in_each`.
- `test_a_loss_reads_with_its_minus_sign_and_no_figure_reads_minus_zero`: gainValue −1831.4 →
  "−$1,831", gain −0.199 → "−19.9%", gainValue −0.4 → "$0", gain −0.0004 → "0.0%".
- `test_shares_keep_up_to_six_decimals`: 33.333333 → "33.333333", 1200 → "1,200", 0.5 → "0.5".
- `test_a_column_of_the_portfolio_is_drawn_under_its_scope_alone`: `_cells(HELD, scope=None)` →
  `{"ticker": "MSFT"}`; the bundle's text holds
  `"shown.concat(COLUMNS.filter(function (c) { return shown.indexOf(c) === -1; }))\n"` followed by
  `.filter(inScope)` before `.map(function (c) {`.
- `test_the_portfolio_s_default_is_fourteen_and_its_reset_says_so`:
  `node("Fairband.PORTFOLIO_COLUMNS", [])` is the list above; the bundle holds
  `'Reset to the default fourteen'` and `: 'Reset to the default nine')`.
- `test_a_price_off_the_screen_is_old`: `{"ticker": "GONE", "price": 42.5, "priceDate":
  "2026-11-03", "offScreen": True}` → the price cell's class list holds `fb-screen__old` and its
  title is "Price of 3 Nov 2026: the company is no longer on the Screen".
- `test_a_pointed_row_is_marked`: a row with `pointed` → its `tr` class `is-pointed`; the bundle
  holds the two `onPoint` lines above.

Rewrite `tests/web/test_column_help.py`'s `_heads` to draw the catalog under
`"scope": "portfolio"`, where every column draws, so `test_each_head_carries_its_sentences` reads
the seven heads too; `test_every_column_has_its_sentences` passes as it stands with the seven
sentences in catalog order. Rewrite `tests/web/test_app.py:3939` to
`assert ": 'Reset to the default nine')" in bundle and "default eight" not in bundle`.
`test_app.py`'s `EXTRA_COLUMNS` does not move: it lists the Screen route's row keys, and the
seven are the page's.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_portfolio_columns.py tests/web/test_column_help.py`

- [ ] **Step 3: Patch the bundle, its CSS and its types**

- [ ] **Step 4: Run them, and the bundle's tests, and see them pass**

Run: `uv run pytest -q tests/web/test_portfolio_columns.py tests/web/test_column_help.py tests/web/test_app.py tests/web/test_ticker_link.py tests/web/test_end_signal.py`

- [ ] **Step 5: Run the full check and commit**

Message: "Give ScreenTable the portfolio's seven columns, drawn and offered under its scope alone,
a default of fourteen with its reset, the old price of a holding off the Screen and the row under
the pointer, and rewrite _heads in test_column_help.py to draw the catalog under the portfolio's
scope and the reset's pin in test_app.py to read the Screen's words after the portfolio's."

---

## Task 7: The Portfolio view and its table (10.1, 10.3, 10.5)

**Files:**
- Create: `src/fairband/web/static/portfolio.js`, `tests/web/test_portfolio_page.py`
- Modify: `app.js`, `controls.js`, `index.html`, `bundle.css`, `tests/web/header.mjs`,
  `tests/web/test_app.py`, `tests/web/test_watchlist_page.py`, `tests/web/test_industry_filter.py`,
  `tests/web/test_header.py`, `tests/web/test_finder.py`, `tests/web/test_methodology.py`

**Interfaces:**
- Consumes: Task 4's `GET /api/portfolio`; Task 6's scope and columns.
- Produces:
  - `app.js`: `state.table` (`'screen'`, `'list'`, `'portfolio'`), `state.portfolio = { sort:
    { column: 'weight', direction: 'desc' }, query: '', filters: F.EMPTY_FILTERS, columns:
    loadPortfolioColumns(), pointed: null }`, `tableView(table)`, `tableRows()`,
    `PORTFOLIO_COLUMNS_KEY = 'fairband.portfolio.columns'`; on `FairbandPage`, `tableView` in
    `onList`'s place and `SORT_KEYS`.
  - `portfolio.js`: `FairbandPage.portfolio = { rowsOf, order, held, view, load }` (Task 8 adds
    to it) and `FairbandPage.onShow.portfolio = load`.
  - `controls.js`: `P.portfolioTab` (`'holdings'` or `'transactions'`), `keepPortfolioTab(word)`,
    `tableOf(tab)`.

**portfolio.js's figures.** `rowsOf(book, rows)`: one row a holding, in the book's order: the
holding's Screen row (by ticker, from the rows the page holds, live prices laid on them) with the
holding's `shares`, `cost` and `costBasis` over it; where the Screen has no row, `{ ticker, name:
'', price, priceDate, offScreen: true }` from the holding; then on each,
`marketValue = shares × price` (none without a price above zero), `gainValue = marketValue −
costBasis`, `gain = gainValue ÷ costBasis`, and `weight = marketValue ÷ (Σ marketValue +
book.totals.cash)`, none where that total is zero or less. `order(rows, sort)` by the plan's
ruling 2, reading `P.SORT_KEYS`. `held(rows, sort, pointed)`: `null` while the book or the rows
are out, else `order(rowsOf(book, rows), sort)` with `pointed: true` on the pointed ticker.
`view(book, rows, sort, pointed)` gives `{ rows, totals, parts }` from one `rowsOf` (Task 8 adds
`totals` and `parts`). `load()` reads `/api/portfolio` (and, on the Transactions tab,
`/api/portfolio/transactions`, Task 8), keeps the book and calls `P.redraw()`; a failed read
keeps the sentence "The portfolio did not load: <reason>. Reload the page to try again.", which
the head shows (Task 8).

**app.js's view mode.** `tableView(table)`: no change, no work; leaving the Screen keeps its
scroller's place in `state.screenTop` (only then, so a turn from the list to the portfolio keeps
the Screen's); turning to the list reads its rows where its sort needs (`loadList`); then
`render()`. `tableRows()`: the list's `listed()`, the portfolio's
`page.portfolio.held(state.rows, state.portfolio.sort, state.portfolio.pointed)`, else
`state.rows`. Under the portfolio, `render()` hands the table `scope: 'portfolio'`, the
portfolio's columns, no `onQueryChange` and no `onFiltersChange` (no FIND, no Filters), and draws
nothing in its place while `all` is empty (the plan's ruling 13). `setColumns` keeps the
portfolio's list under `PORTFOLIO_COLUMNS_KEY` while the portfolio shows; `loadPortfolioColumns`
reads it through `normalise`, else `F.PORTFOLIO_COLUMNS.slice()`. `sortBy` reads the list's rows
again (`loadList`) on the list, the Screen's (`load`) on the Screen, and nothing on the portfolio.
`toTop` focuses FIND only where it stands:
`var q = document.getElementById('fb-q');` then `if (q) q.focus();`.

**The pinned lines that move**, each with its test and its new text:

| Test | Old | New |
|---|---|---|
| `test_watchlist_page.py::test_the_table_draws_a_list_with_its_own_find_filters_and_sort` | `listRows: listRows, onList: onList, selectList: selectList,` | `listRows: listRows, tableView: tableView, selectList: selectList,` |
| same | `function shown() { return state.onList ? state.list : state; }` | `function shown() { return state.table === 'screen' ? state : state[state.table]; }` |
| same | `key: state.onList ? 'list' : 'screen',` | `key: state.table,` |
| same | `listFilter: state.onList ? false : undefined,` | `listFilter: state.table === 'list' ? false : undefined,` |
| same | `top: state.onList ? 0 : state.screenTop,` | `top: state.table === 'screen' ? state.screenTop : 0,` |
| `test_a_failed_read_of_the_list_leaves_the_screen_its_table` | `} else if (state.onList && state.list.error) {…` | `} else if (state.table === 'list' && state.list.error) {\n      main = note(state.list.error);` |
| `test_show_reads_the_lists_id` | `panels[id].hidden = id !== tab && !(id === 'screen' && tab === 'watchlists');` | `panels[id].hidden = id !== tab && !(id === 'screen' && table !== null);` |
| same | `if (tab === 'screen' \|\| tab === 'watchlists') P.onList(tab === 'watchlists');` and `show.index("P.onList(tab === 'watchlists');")` | `if (table) P.tableView(table);` and `show.index("P.tableView(table);")` |
| `test_a_steady_view_draws_nothing_more_and_the_screen_s_place_is_used_once` | `if (on === state.onList) return;` in `onList`; `list: state.onList,` | `if (table === state.table) return;` in `tableView`; `list: state.table !== 'screen',` |
| `test_app.py::test_app_js_find_and_filters` | `var all = state.onList ? listed() : state.rows;` | `var all = tableRows();` |
| `test_industry_filter.py::test_the_page_hands_the_table_the_industries_and_keeps_the_listed_filters` | `shown().filters = listedFilters(filters, (state.onList ? listed() : state.rows) \|\| []);` | `shown().filters = listedFilters(filters, tableRows() \|\| []);` |
| `test_app.py::test_page_opens_the_view_the_hash_names` | `var VIEWS = ['screen', 'watchlists', 'statistics', 'methodology', 'settings', 'inbox', 'company'];` and the hidden line | `var VIEWS = ['screen', 'watchlists', 'portfolio', 'statistics', 'methodology', 'settings',\n    'inbox', 'company'];` and the new hidden line |
| `test_app.py::test_header_has_the_six_views`, renamed `test_header_has_the_seven_views` | the views list; the four hidden sections | the list with `{ id: 'portfolio', label: 'Portfolio' },` on its own line after Watchlists; `portfolio` among the hidden sections |
| `test_app.py::test_index_scrolls_the_new_panels_and_the_header_wraps_at_phone_width` | `below 980px`, `@media (width < 980px) {`, `@media (width < 450px) {` | `below 1060px`, `@media (width < 1060px) {`, `@media (width < 530px) {` (or the measures, ruling 3), and "the seven views" in its docstring |
| `test_app.py::test_app_js_back_to_top` | `document.getElementById('fb-q').focus();` | `var q = document.getElementById('fb-q');` and `if (q) q.focus();` |
| `test_app.py::test_static_design_system_served_offline` | the scripts' list | `"/static/portfolio.js"` after `"/static/watchlists.js"` |
| `test_finder.py::test_the_finder_alone_gives_way_in_a_tight_header_and_hides_where_it_has_no_room` | `@media (width < 1100px) { .app-finder { display: none; } }` | `@media (width < 1180px) { .app-finder { display: none; } }` |
| `test_header.py::test_the_menu_is_in_the_founders_order` | the six views | `["portfolio", "Portfolio"]` after Watchlists |
| `tests/web/header.mjs:222` | `HIDDEN` | gains `'portfolio'` after `'watchlists'` |
| `test_methodology.py:34` | `PANELS` | gains `"portfolio"` |

The comments that name `onList` in `app.js` (lines 24, 317, 444, 1037, 1312) and `controls.js`
(line 445) say `tableView` and the three views.

**controls.js.** `VIEWS` as in the table; the header's views as in the table; in `show`, after
`var turned = …`, `var paged = tab === 'portfolio' && keepPortfolioTab(section);`, the address
gains `(tab === 'portfolio' && P.portfolioTab === 'transactions' ? '/transactions' : '') +` on its
own line before the watchlist's, the early return gains `&& !paged`, and the panels read
`var table = tableOf(tab);` then the new hidden line and `if (table) P.tableView(table);`.
`keepPortfolioTab(word)` is `keepInboxTab`'s twin: `'transactions'` for the word transactions,
else `'holdings'`, true when it is not the tab kept. `tableOf(tab)`: `'screen'` for the Screen,
`'list'` for the watchlist page, `'portfolio'` for the portfolio on its Holdings tab, else `null`.
`P.portfolioTab = 'holdings';` beside `P.inboxTab = 'messages';`. `followRuns` reads the portfolio
again at a run's end where it shows:
`if (state.tab === 'portfolio' && P.onShow.portfolio) P.onShow.portfolio();`.

**index.html.** `<section id="portfolio" hidden></section>` after `#watchlists`'s;
`#portfolio { flex: none; padding: var(--space-2) var(--space-6); }` after `#watchlists`'s rule;
`<script src="/static/portfolio.js"></script>` after `watchlists.js`'s; the finder's media query
and its comment ("the seven views") at 1180px; the views' wrap at 530px and its comment.
`bundle.css`: the header's wrap at 1060px and its comment ("the seven views with the Inbox
count").

- [ ] **Step 1: Write the failing tests and move the pins of the table above**

`tests/web/test_portfolio_page.py`:

```python
"""The Portfolio view (spec 2026-12-09 portfolio, 10.1, 10.3, 10.5): the holdings drawn through
the Screen's table, their figures from each row's price, the page's sort and the view's address.
The helpers run in node (``support.page``) with portfolio.js loaded after app.js."""

PORTFOLIO = STATIC / "portfolio.js"
# The worked example of 8.4 after its split, as GET /api/portfolio answers it.
BOOK = {
    "holdings": [{"ticker": "MSFT", "shares": 200, "cost": 168.96333333333334,
                  "costBasis": 33792.666666666664, "price": 250, "priceDate": "2027-03-01",
                  "dayChange": 1.25, "offScreen": False}],
    "totals": {"cash": 35098},
    "transactions": 4,
}
ROWS = [{"ticker": "MSFT", "name": "Microsoft", "price": 250.0, "dayChange": 1.25,
         "fairValue": 300.0}]


def test_a_holding_s_figures_follow_its_row_s_price() -> None:
    [row] = node("portfolio.rowsOf", [BOOK, ROWS], PORTFOLIO)
    assert (row["shares"], row["name"], row["fairValue"]) == (200, "Microsoft", 300.0)
    assert row["marketValue"] == 50000
    assert row["gainValue"] == pytest.approx(16207.3333, abs=1e-3)
    assert row["gain"] == pytest.approx(0.479611, abs=1e-6)
    assert row["weight"] == pytest.approx(50000 / 85098)
    [live] = node("portfolio.rowsOf", [BOOK, [ROWS[0] | {"price": 260.0}]], PORTFOLIO)
    assert (live["marketValue"], live["weight"]) == (52000, pytest.approx(52000 / 87098))
```

and:

- `test_a_holding_with_no_row_is_old_and_last`: a book of MSFT and GONE (no Screen row, price
  42.5 of 2026-11-03, `offScreen` true) → GONE's row has `name == ""`, `offScreen` true, its
  figures at 42.5, and `portfolio.order` puts it last under every sort, by ticker among two such.
- `test_the_page_s_sort`, parametrized on (column, direction, expected tickers) over four rows
  AAA to DDD: `weight` desc; `name` asc; `designation` asc by `priceToValue`, a row with none
  last both ways; `agentStance` asc by the rank buy, hold, trim, avoid; equal figures by ticker.
- `test_held_waits_for_the_book_and_the_rows`: `portfolio.held` with no book loaded → `None`.
- `test_the_table_turns_to_the_portfolio`: the pins of app.js's render under the portfolio:
  `"scope: portfolio ? 'portfolio' : undefined,"`, `"onQueryChange: portfolio ? undefined : setQuery,"`,
  `"onFiltersChange: portfolio ? undefined : setFilters,"`,
  `"var PORTFOLIO_COLUMNS_KEY = 'fairband.portfolio.columns';"`, and
  `"sort: { column: 'weight', direction: 'desc' }"` in the state's portfolio.
- `test_the_view_s_address_names_its_tab`, through `tests/web/header.mjs` (`_trace` from
  `test_header.py`, `extra=("portfolio.js",)`): `#portfolio/transactions`, then `#portfolio/zzz`,
  then the header's Portfolio → the hashes `#portfolio/transactions`, `#portfolio`, `#portfolio`;
  each step's urls hold `/api/portfolio`.
- `test_the_seventh_view_s_panel_stands_above_the_screen_s`: `index.html` holds
  `'<section id="portfolio" hidden></section>'` between `#watchlists`'s and `#screen`'s, and
  `controls.js`'s `tableOf` returns `'portfolio'` only for `tab === 'portfolio' &&
  P.portfolioTab === 'holdings'`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_portfolio_page.py tests/web/test_watchlist_page.py tests/web/test_app.py tests/web/test_header.py`

- [ ] **Step 3: Write portfolio.js, change app.js, controls.js, index.html and bundle.css**

- [ ] **Step 4: Measure the header** in the cached Chromium on a scratch server (Task 11's way):
  at each breakpoint's width and 1px under it, with a two-figure Inbox count, the header holds
  one line above it and wraps below, and the page never scrolls sideways; at 1366 and 1920 the
  header is one line with the finder. Where a measure differs from ruling 3, set it and the tests.

- [ ] **Step 5: Run the page's tests and see them pass**, then the full check, and commit

Message: "Add the Portfolio view, which draws the owner's holdings through the Screen's table with
their figures at each row's price, a sort of its own and a column list of its own, turn the
table's two views into a view mode, and rewrite the pins of state.onList and onList in
test_watchlist_page.py, test_app.py and test_industry_filter.py, test_header_has_the_six_views as
test_header_has_the_seven_views, test_page_opens_the_view_the_hash_names,
test_index_scrolls_the_new_panels_and_the_header_wraps_at_phone_width, test_app_js_back_to_top,
test_static_design_system_served_offline, the finder's width test, test_the_menu_is_in_the_founders_order,
header.mjs's HIDDEN and test_methodology.py's PANELS to read the seventh view."

---

## Task 8: The head, the strip, the tabs and the list (10.2, 10.4, 11.2)

**Files:**
- Modify: `portfolio.js`, `app.js`, `index.html`, `tests/web/test_portfolio_page.py`

**Interfaces:**
- Consumes: Task 7's `held`, `view`, `P.portfolioTab`; Task 4's list route and reversal route.
- Produces: in `portfolio.js`, `totals(rows, cash)`, `parts(rows, totals)`, `facts(totals)`,
  `cells(line)` and `draw()`, chained on `P.onRender` (`var before = P.onRender;` then
  `P.onRender = function () { if (before) before(); draw(); };`, so `watchlists.js`'s `follow`
  still runs; `company.js` chains after it); in `app.js`, `point(ticker)` (keeps
  `state.portfolio.pointed` and draws), the table's `onPoint: portfolio ? function (r) { point(r
  ? r.ticker : null); } : undefined,`, and on `FairbandPage` `point` and
  `pointed: function () { return state.portfolio.pointed; }`.

**The head** (`facts`), in the panel's root above the tabs, a `dl.app-pf__facts` of six
`div.app-pf__fact`, each `dt.label` over `dd.figure`, then `div.app-pf__actions` with the
primary Button "Record a transaction" (it opens the form, Task 9, on Buy; on Opening positions
while the portfolio holds no transaction):

| dt | dd | sub (`span.app-pf__sub`) | dd's class |
|---|---|---|---|
| Total value | `formatWholeMoney(totalValue)`, `figure-lg` | none | |
| Holdings | `formatWholeMoney(holdings)` | its share of the total, `percent`, none where the total is 0 or less | |
| Cash | `formatWholeMoney(cash)`, a minus where below zero | its share, as Holdings' | |
| Day | `formatSignedWholeMoney(dayValue)` | the day's percent, two decimals with its sign (`+0.46%`) | `app-pf__up`, `app-pf__down`, or `app-pf__flat` where the percent reads 0.00 |
| Cost basis | `formatWholeMoney(costBasis)` | none | |
| Gain | `formatSignedWholeMoney(gainValue)` | `formatSignedPercent(gain)` | none: ink |

`totals(rows, cash)` sums the rows `rowsOf` gives, by section 9: Holdings the market values,
Total value plus cash, Cost basis the cost bases, Gain Holdings − Cost basis and its share of
the cost basis, Day Σ shares × (price − price ÷ (1 + dayChange ÷ 100)) over rows with a day
change and its share of (total value − day), none where that is zero or less. With no transaction
in force (`book.transactions === 0`) the head is
`p.body` "No transaction yet. Record your opening positions to start." and the button.

**The strip** (`parts`), under the facts, `div.app-pf-strip` with `role: 'img'` and
`'aria-label': 'The portfolio by holding, cash included'`; not drawn with no holding. Its parts:
the holdings with a market value, largest first, then cash where it is above zero; each part's
share is of the total value, or, with cash at zero or below, of the holdings. A part is
`div.app-pf-seg` (`--loss` where its `gainValue` is below zero, `--cash` for cash, `--bare` under
3%), `style: { flex: share + ' 1 0' }`, its words `MSFT` then `span.app-pf-seg__p` `13.5%` at 5.5%
or more, the ticker alone at 3% or more, none under; its title
`'MSFT: $57,226, 13.5% of the portfolio, gain +57.7%'`, cash's `'Cash: $24,500, 5.8% of the
portfolio'`. The pointer on a part calls `P.point(ticker)` (cash: `'cash'`) and leaving it
`P.point(null)`; every part but the pointed one takes `is-dim` while one is pointed, from
`P.pointed()`, which a row under the pointer sets too.

**The tabs**: `div.app-pf__tabs` `role: 'tablist'`, `'aria-label': 'Portfolio'`, two
`button.control.app-pf__tab` `role: 'tab'`, Holdings and Transactions, `aria-selected` by
`P.portfolioTab`, each `onClick: function () { P.show('portfolio', id); }`. The panel takes
`app-pf--list` on the Transactions tab.

**The list** (`cells`, 11.2) on the Transactions tab, in `div.app-pf__list` under the tabs: an
`fb-table` with the heads Date, Kind, Ticker, Shares, Price, Fee, Cash, Realised gain, Note and an
empty last head. Date `F.formatDate`; Kind Opening, Buy, Sell, Dividend, Deposit, Withdrawal;
Ticker a link to `P.companyHref({ ticker: … })` with the class `app-pf__ticker`, an em dash for
cash; Shares `F.formatShares`; Price and Fee with their cents and up to four decimals, grouped
(`$1,480.00`), an em dash for none; Cash signed with its cents (`−$14,401.00`), an em dash for
none; Realised gain signed with its cents, a sale's alone; Note; the last cell Reverse
(`F.Button` `size: 'sm'`, `variant: 'quiet'`), or, on a reversed row, `reversed 2 Mar 2027` with
the row's class `app-pf__reversed`. A split's line: its date, an empty Kind, its ticker, and one
cell over Shares to Note, "2-for-1 split: 100 shares become 200" (`words` and the two counts by
`F.formatShares`), no button. No line: `p.body` "No transaction yet.". Reverse opens the
`ConfirmDialog` of the plan's ruling 14 in an `.app-dialog`, its payload the row's date, kind,
ticker, shares, price, fee and amount, Escape and a press beside it closing it alone
(`preventDefault`, as `watchlists.js`'s dialog); Confirm posts
`/api/portfolio/transactions/<id>/reversal` with `{ key }`, one write at a time, the key made as
the dialog opens and kept until it closes; a refusal stands under the list in caution,
`P.refusal('Not reversed', r)`; after any answer the book and the list are read again and the
page draws.

**index.html**, the rules of the mockup's `mock.css` with `app-pf` for `pf`, and no
`transition` or `animation`:

```css
  /* The portfolio's head (spec 2026-12-09 portfolio, 10.2 and 10.4): six figures, each a label
     over its figure, the button at the row's end, the strip under them, and the two tabs; on the
     Transactions tab the panel fills the page and scrolls with the list. */
  #portfolio.app-pf--list { flex: 1; min-height: 0; overflow: auto; padding-bottom: var(--space-4); }
  .app-pf { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-3) var(--space-8); }
  .app-pf__facts { display: flex; flex-wrap: wrap; gap: var(--space-3) var(--space-8); margin: 0; }
  .app-pf__fact { margin: 0; }
  .app-pf__fact dt { color: var(--ink-muted); text-transform: uppercase; }
  .app-pf__fact dd { margin: 2px 0 0; color: var(--ink); white-space: nowrap; }
  .app-pf__sub { margin-left: var(--space-2); color: var(--ink-muted); }
  .app-pf__fact dd.app-pf__up, .app-pf__up .app-pf__sub { color: var(--move-up); }
  .app-pf__fact dd.app-pf__down, .app-pf__down .app-pf__sub { color: var(--move-down); }
  .app-pf__fact dd.app-pf__flat, .app-pf__flat .app-pf__sub { color: var(--ink-muted); }
  .app-pf__actions { display: flex; gap: var(--space-2); margin-left: auto; align-self: flex-start; }
  .app-pf-strip { display: flex; gap: 2px; width: 100%; height: 24px; margin-top: var(--space-3); }
  .app-pf-seg {
    min-width: 0; overflow: hidden; display: flex; align-items: center; padding: 0 6px;
    box-sizing: border-box; background: var(--chart-pos-3); color: var(--ink-inverse);
    white-space: nowrap; font: 600 11px/1 var(--font-mono); letter-spacing: 0.04em;
  }
  .app-pf-seg:first-child { border-radius: var(--radius-sm) 0 0 var(--radius-sm); }
  .app-pf-seg:last-child { border-radius: 0 var(--radius-sm) var(--radius-sm) 0; }
  .app-pf-seg--cash { background: var(--chart-context); color: var(--surface); }
  .app-pf-seg--loss { background: var(--chart-neg-3); }
  .app-pf-seg.is-dim { opacity: 0.3; }
  .app-pf-seg__p { margin-left: 6px; font-weight: 400; }
  .app-pf-seg--bare { padding: 0; }
```

then the tabs' two rules with `.app-inbox__tab`'s values under `.app-pf__tabs` and `.app-pf__tab`
(with its `:hover`, `[aria-selected="true"]` and `:focus-visible`), and
`.app-pf__list .fb-table thead th { position: static; }`,
`.app-pf__reversed td { color: var(--ink-faint); }`,
`.app-pf__error { margin: var(--space-2) 0 0; color: var(--caution); }`.

- [ ] **Step 1: Write the failing tests**, in `tests/web/test_portfolio_page.py`:

```python
def test_the_head_holds_the_worked_example() -> None:
    rows = node("portfolio.rowsOf", [BOOK, ROWS], PORTFOLIO)
    totals = node("portfolio.totals", [rows, 35098], PORTFOLIO)
    facts = node("portfolio.facts", [totals], PORTFOLIO)
    assert [f[:3] for f in facts] == [
        ["Total value", "$85,098", None],
        ["Holdings", "$50,000", "58.8%"],
        ["Cash", "$35,098", "41.2%"],
        ["Day", "+$617", "+0.73%"],
        ["Cost basis", "$33,793", None],
        ["Gain", "+$16,207", "+48.0%"],
    ]
    assert facts[3][3] == "up" and facts[5][3] is None
```

(`facts` gives `[label, figure, sub, tone]`, the tone `"up"`, `"down"`, `"flat"` or `None`.)
And:

- `test_a_live_price_moves_the_rows_the_head_and_the_strip_in_one_view`: `portfolio.view` at
  price 250, then at 260 → the row's market value, its weight, the totals' Total value and the
  MSFT part's share all move, from one call each.
- `test_the_strip_s_labels_and_its_two_colours`: holdings at shares of 13.5%, 4%, 2% and a part
  at a gain of exactly 0 → labels `["MSFT", "13.5%"]`, `["NVDA"]`, `[]`; the zero-gain part is not
  `--loss`, a part at a loss is; cash last with `--cash`.
- `test_the_strip_with_no_cash_fills_by_the_holdings`: cash 0 and cash −100 → no cash part, the
  shares sum to 1 over the holdings.
- `test_sixty_holdings_fill_the_line`: sixty equal holdings and cash → 61 parts whose shares sum
  to 1, each holding `--bare` with no words, and the rule `.app-pf-seg` holds `min-width: 0;`.
- `test_the_head_and_the_strip_with_cash_far_below_zero`: one holding of 50,000 and cash −60,000
  → Total value `−$10,000`, Holdings' and Cash's sub `None`, the row's weight `None`, the one part's
  share 1.
- `test_the_head_with_no_transaction_is_one_sentence`: the draw's text pins
  `'No transaction yet. Record your opening positions to start.'` and the button's
  `'Record a transaction'`.
- `test_the_list_s_cells`: `portfolio.cells` on a buy (`−$14,401.00`, `$480.00`, `$1.00`), a sale
  (`+$24,999.00` and realised `+$8,102.67`), an opening of cash (`+$24,500.00`, Ticker `—`), a
  reversed row (`reversed 2 Mar 2027`) and a split (`2-for-1 split: 100 shares become 200`).
- `test_the_tabs_and_the_reverse_dialog`: the pins `role: 'tablist', 'aria-label': 'Portfolio'`,
  `'Record this transaction'` is not in portfolio.js (it is the form's), `'Reverse this
  transaction'` is, and the dialog's `onKeyDown` calls `event.preventDefault()`.
- `test_no_new_rule_moves`: the rules of `index.html` whose selector holds `app-pf` hold neither
  `transition` nor `animation`.
- `test_the_head_follows_every_draw`: portfolio.js holds `var before = P.onRender;` and
  `if (before) before();` before `draw();`.

- [ ] **Step 2: Run them and see them fail**

- [ ] **Step 3: Write the head, the strip, the tabs and the list; add the pointer to app.js**

- [ ] **Step 4: Run them and see them pass**

- [ ] **Step 5: Run the full check and commit**

Message: "Draw the portfolio's head of six figures, the strip of its holdings and cash in the two
colours of a gain and a loss, its two tabs and the list of transactions with Reverse, each figure
from the rows the table draws at their live prices."

---

## Task 9: Record a transaction (11.1)

**Files:**
- Create: `src/fairband/web/static/portfolio_form.js`, `tests/web/test_portfolio_form.py`
- Modify: `index.html`, `tests/web/test_app.py` (`test_static_design_system_served_offline`),
  `tests/web/test_watchlist_page.py` (`test_the_page_s_scripts_keep_their_lines_to_a_hundred`)

**Interfaces:**
- Consumes: Task 4's `POST /api/portfolio/transactions`; `P.finder.matches`; Task 8's book
  reload.
- Produces: `FairbandPage.portfolioForm = { open, KINDS, fields, parse, request, payload, stamp,
  today }`.

```js
  /* The six kinds, in the select's order, each its value and its word. */
  var KINDS = [['buy', 'Buy'], ['sell', 'Sell'], ['dividend', 'Dividend'], ['deposit', 'Deposit'],
    ['withdrawal', 'Withdrawal'], ['opening', 'Opening positions']];
```

- `fields(kind)`: the rows under Kind: buy and sell `['ticker', 'shares', 'price', 'fee', 'date',
  'note']`; dividend `['ticker', 'amount', 'date', 'note']`; deposit and withdrawal `['amount',
  'date', 'note']`; opening `['holdings', 'cash', 'date']`. The labels: Ticker, Shares, Price,
  Fee, Amount, Date, Note, Holdings, Cash; the hints: Price "a share", Fee "optional", Note
  "optional", Cash "optional", Holdings "one line a holding: ticker, shares, average cost".
- `parse(text)` → `{ lines: [{ line, ticker, shares, price }], error }`: the text's lines counted
  from 1, blank ones skipped; a line with a tab split on tabs, else on runs of commas and white
  space; `$`, `,` and spaces taken out of each number part; the ticker upper-cased; the first
  line that is not blank skipped as a header where neither its second nor its third part reads
  as a number; a line that is not three parts → `line 2: a line is a ticker, its shares and its
  average cost`; a ticker on an earlier line → `line 3: MSFT is on line 1 too: enter one line a
  holding`; no line → `enter one line a holding at least`.
- `request(kind, values)` → the request's rows: the text of each field trimmed, a number field
  with `$`, `,` and spaces taken out, a blank field left out; Opening positions gives the Cash
  row first (`{ kind: 'opening', date, amount }`, where Cash is not blank) and a row a line with
  its `line`.
- `payload(rows)` → the `ConfirmDialog`'s pairs, each field as the server will store it:
  `[['kind', 'buy'], ['ticker', 'MSFT'], ['shares', '30'], ['price', '480.00'], ['fee', '1.00'],
  ['date', '2027-01-15']]`; for opening positions `['date', …]`, `['cash', '24500']` and one pair
  a line, `['line 1', 'GOOG 180 at 151.20']`.
- `stamp(year, month, day)` → `'2027-01-05'`, each part padded; `today(now)` →
  `stamp(now.getFullYear(), now.getMonth() + 1, now.getDate())`: the computer's own date, the
  form's default, never the UTC date `toISOString` gives.

**The dialog.** `.app-dialog` over the page, in the portfolio panel's root, holding
`form.app-pf-form` with the title `h4.title` "Record a transaction", one
`div.app-pf-form__row` a field (`label.body` and a text field with `inputMode: 'decimal'` for a
number, a `textarea` with 6 rows for Holdings, `select` for Kind), its hint `span.caption`;
the ticker field lists up to eight matches under it in the bundle's menu frame from
`P.finder.matches(source, text)`, the source the Screen's rows (`P.rows()`) or, for a sale and a
dividend, the holdings' rows; Cancel and Continue (`type: 'submit'`) at its foot. Continue sends
nothing: it shows the `ConfirmDialog` of the plan's ruling 14 in its place, and makes the
request's key (`'pf-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2,
10)`), kept until the dialog closes, so a Confirm pressed again sends the same key. Confirm
posts; while it runs the dialog reads `state: 'confirming'` and no second post starts. A refusal
closes the confirmation, shows the form with what was typed and, under it, `p.caption` with the
class `app-pf-form__error`, `P.refusal('Not recorded', r)`. Success closes the dialog, takes the
answer's portfolio as the book, reads the list again on the Transactions tab and draws. Escape
closes the dialog alone (`preventDefault`); the Kind select takes the focus as it opens, and the
button that opened it takes it back as it closes. CSS:

```css
  .app-pf-form {
    box-sizing: border-box; width: min(560px, 100%); padding: var(--space-4);
    background: var(--surface-raised); border: 1px solid var(--border);
    border-radius: var(--radius-md);
  }
  .app-pf-form__row {
    display: grid; grid-template-columns: 7rem minmax(0, 1fr); gap: var(--space-1) var(--space-4);
    align-items: baseline; margin-bottom: var(--space-2);
  }
  .app-pf-form__row .caption { grid-column: 2; color: var(--ink-muted); }
  .app-pf-form__error { margin: var(--space-2) 0 0; color: var(--caution); }
  .app-pf-form__foot { display: flex; justify-content: flex-end; gap: var(--space-2); }
```

and the fields in the Settings fields' look (mono, `surface-sunken`, `border`, `radius-md`).

- [ ] **Step 1: Write the failing tests**

```python
"""Record a transaction (spec 2026-12-09 portfolio, 11.1): the form's rows by kind, the parse of
the opening positions, the request and the confirmation's payload."""

FORM = STATIC / "portfolio_form.js"


def test_a_block_from_a_spreadsheet_reads_as_it_is() -> None:
    text = "Ticker\tShares\tAvg cost\n\nMSFT\t1,200\t$302.40\n  \nGOOG\t180\t$1,151.20\n"
    assert node("portfolioForm.parse", [text], FORM) == {
        "lines": [
            {"line": 3, "ticker": "MSFT", "shares": "1200", "price": "302.40"},
            {"line": 5, "ticker": "GOOG", "shares": "180", "price": "1151.20"},
        ],
        "error": None,
    }
```

And:

- `test_commas_and_spaces_separate_the_parts`: `"GOOG, 180, 151.20\nMSFT 120 302.40"` → two
  lines.
- `test_a_ticker_is_upper_cased_and_one_on_two_lines_is_refused`: `"msft, 120, 302.40"` → ticker
  `MSFT`; `"MSFT, 1, 2\nGOOG, 1, 2\nmsft, 3, 4"` → error `line 3: MSFT is on line 1 too: enter one
  line a holding`.
- `test_a_line_of_another_form_names_itself`: `"MSFT, 120"` → `line 1: a line is a ticker, its
  shares and its average cost`; `""` → `enter one line a holding at least`.
- `test_each_kind_has_its_rows`: `portfolioForm.fields` for each of the six, as above, and
  `portfolioForm.KINDS`'s words in the select's order.
- `test_the_request_of_each_kind`: a buy with Fee blank → one row with no `fee`; `"1,480.00"` →
  `"1480.00"`; opening positions with Cash `"24,500"` → the Cash row first, then a row a line with
  its `line`; with Cash blank, no Cash row.
- `test_the_payload_is_what_the_server_stores`: the pairs above.
- `test_the_form_opens_on_the_computer_s_date`: `node("portfolioForm.stamp", [2027, 1, 5], FORM)
  == "2027-01-05"`; portfolio_form.js holds
  `stamp(now.getFullYear(), now.getMonth() + 1, now.getDate())` and no `toISOString` (the harness
  hands a helper JSON alone, so no `Date` reaches `today`).
- `test_one_confirmation_keeps_one_key`: portfolio_form.js makes the key in the function that
  shows the confirmation and nowhere else (`.count("Math.random()") == 1`), and its post sends
  `state.key`.
- `test_the_form_s_words`: the pins "Record a transaction", "Record this transaction", "Record
  these opening positions", "A transaction is never changed. To correct one, reverse it.",
  "one line a holding: ticker, shares, average cost", "Not recorded", `inputMode: 'decimal'`.

`test_static_design_system_served_offline`'s list gains `"/static/portfolio_form.js"` after
`"/static/portfolio.js"`; `test_the_page_s_scripts_keep_their_lines_to_a_hundred` reads
`("app.js", "controls.js", "watchlists.js", "portfolio.js", "portfolio_form.js")`.

- [ ] **Step 2: Run them and see them fail**

- [ ] **Step 3: Write portfolio_form.js, its script tag after portfolio.js's and its rules**

- [ ] **Step 4: Run them and see them pass**

- [ ] **Step 5: Run the full check and commit**

Message: "Add Record a transaction, a dialog in two steps whose form reads a block of opening
positions as a spreadsheet gives it and whose confirmation sends one request once, and rewrite
test_static_design_system_served_offline and test_the_page_s_scripts_keep_their_lines_to_a_hundred
to read portfolio_form.js."

---

## Task 10: The documents (14)

**Files:**
- Modify: `docs/design-system/fairband-design-system_4.tar.gz` (rebuilt in place),
  `tests/web/test_design_tokens.py`, `docs/method.md`, `README.md`, `docs/backlog.md`,
  `docs/superpowers/specs/2026-12-09-portfolio-mockup/README.md`

**The archive's recipe** (`docs/superpowers/plans/2026-11-17-financials-tab-plan.md`, lines
566-602, as the automatic refresh's plan restates it): unpack the archive into a folder outside
the repository; edit; pack it again under the same name with the members' order (list them
first with `tar -tzf` and pack in that order, not `--sort=name`), `--owner=0 --group=0` and no
gzip time; check that `tar -tvzf` before and after differs in the changed members alone. No token
changes, so `tokens/build_tokens.py` is not run and the vendored token files are not copied.

The archive's changes:

- `docs/charts.md`, the first paragraph ends: "One chart stands off a report: the portfolio's
  strip, the owner's holdings and cash as parts of one line; see *The portfolio's strip*."
- `docs/charts.md`, a section after *Polarity uses the status pair*, before *Marks*:

```markdown
## The portfolio's strip

One chart stands off a company report: the strip on the portfolio's page, which splits the
owner's portfolio into its holdings and its cash on one line. It is a part of a whole, so it has
no axis and no scale.

- One line, 24px high, the full width of the portfolio's head. The holdings stand largest first,
  then cash, each as wide as its share of the total value, with a 2px gap in `surface` between
  two parts. With cash at zero or below there is no cash part, and the holdings fill the line.
- A holding at a gain or at breakeven is `chart-pos-3`; a holding at a loss is `chart-neg-3`: the
  polarity pair, above or below what the owner paid. Both carry `ink-inverse`, as step 3 of each
  arm does. Cash is `chart-context` with its text in `surface`. The colour says gain or loss
  against the cost, never the price against the value.
- A part of 5.5% or more shows its ticker and its share; one of 3% or more its ticker; a smaller
  one nothing. Every part's hover names it with its market value, its share and its gain.
- No legend: the hover and the table's Gain columns under the strip say what the colours mean.
- The pointer on a part dims the others and marks the holding's row, at once, with no
  transition.
```

- `docs/brand-book.md`, the Charts paragraph's first sentence becomes "Charts live on a company
  report, never on the screen; one chart stands off a report, the portfolio's strip
  ([Charts](charts.md))." The pinned sentence after it stays as it is.
- `docs/brand-book.md`, the words table gains two rows after `the screen`'s:
  `| holding | position | a company the owner holds shares of, computed from his transactions |`
  and
  `| transaction | trade, ledger row | a dated row the owner records: an opening position, a buy, a sale, a dividend, a deposit or a withdrawal; never changed, and corrected by a reversal |`.
- `docs/components/ScreenTable.md`, after the paragraph on `dense`: "`scope` names the view that
  draws the table. A catalog column may carry a scope: it is drawn, and offered in the Columns
  menu, only under that scope. The Screen and a watchlist pass none. The portfolio passes
  `portfolio`, which offers its seven columns (shares, average cost, cost basis, market value,
  gain, gain % and weight) beside every other, starts from its own default fourteen and resets to
  them. `onPoint` hears the pointer enter and leave a row, and a row with `pointed` is marked as
  the row under the pointer."
- The archive's `README.md`, after the paragraph of 2026-11-27: "**Patched in the repository on
  2026-12-09** (the portfolio's design, 14): `docs/charts.md` gains *The portfolio's strip* and
  names it in its first paragraph; `docs/brand-book.md` names it in its Charts paragraph and adds
  `holding` and `transaction` to the words; `docs/components/ScreenTable.md` gains a column's
  scope and `onPoint`. The artifact does not hold these either (backlog B-221)."

Outside the archive:

- `docs/method.md` section 8: "…on the screen and on a watchlist, and the Columns menu's row…"
  becomes "…on the screen, on a watchlist and on the portfolio page, and the Columns menu's
  row…". No version changes.
- `README.md`: the Web interface bullet names "a portfolio page"; a paragraph after the four
  parts: "**Portfolio:** Record your transactions (opening positions, buys, sells, dividends,
  deposits and withdrawals) and Fairband computes your holdings and cash from them. The
  portfolio page shows each holding in the screener's table with its cost basis, market value,
  gain and weight beside its fair value, and a strip that splits the portfolio by holding. The
  transactions stay in your local database; nothing is sent anywhere."
- `docs/backlog.md`: B-60, B-61 and B-62 leave *Portfolio (new files)* for *Done*, each closed by
  "the portfolio's build (spec `docs/superpowers/specs/2026-12-09-portfolio-design.md`)"; B-221
  gains the seventh patch's sentence ("The seventh, held since 2026-12-09, is the portfolio's
  (B-60; its design, 14): …"); new rows in *Portfolio (new files)*, the next ids after the
  highest (B-390): B-391 a broker's file import of transactions; B-392 the portfolio's value over
  time and any return over time; B-393 a transaction an agent proposes for the owner to confirm
  (`ProposalCard`); B-394 a split Fairband learns late (B-190) leaves a holding at its old shares
  and its new price until a full or a scoped refresh; B-395 a holding off the Screen keeps its
  last stored price, which no refresh renews; B-396 the portfolio's routes build the Screen's
  rows of the whole universe at each call (about 1.7 s on the live store) where a read of the
  holdings' own rows would do; and the build's leftovers after them.
- The mockup's `README.md` table gains the acceptance script's row (Task 11).

- [ ] **Step 1: Write the failing tests** in `tests/web/test_design_tokens.py`:

```python
def test_the_chart_rules_name_the_portfolio_s_strip() -> None:
    """charts.md names the strip in its first paragraph and has its section between Polarity and
    Marks; the polarity pair, the context grey and the label rule stand in it (spec 2026-12-09
    portfolio, 14)."""
    charts = _member("docs/charts.md").decode("utf-8")
    first = charts[: charts.index("\n## ")]
    assert "One chart stands off a report: the portfolio's strip" in first
    heading = "\n## The portfolio's strip\n"
    assert charts.count(heading) == 1
    assert (
        charts.index("\n## Polarity uses the status pair\n")
        < charts.index(heading)
        < charts.index("\n## Marks\n")
    )
    start = charts.index(heading) + 1
    section = charts[start : charts.index("\n## ", start)]
    for words in ("`chart-pos-3`", "`chart-neg-3`", "`chart-context`", "`ink-inverse`",
                  "5.5% or more", "3% or more", "24px"):
        assert words in section, words
```

and `test_the_brand_book_names_the_strip_and_the_two_words` (the Charts sentence; the two rows
whole), `test_screen_table_says_what_a_scope_is` (the paragraph's first two sentences), and
`test_the_archive_s_readme_notes_the_portfolio_s_patch` (the note after 2026-11-27's and before
"## New in this build", naming `docs/charts.md`, `docs/brand-book.md`,
`docs/components/ScreenTable.md` and B-221).

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest -q tests/web/test_design_tokens.py`

- [ ] **Step 3: Change the archive by the recipe and the four documents**

- [ ] **Step 4: Run them and see them pass**, with `tests/test_playbook.py`, which reads the brand
  book.

- [ ] **Step 5: Run the full check (the test file is under `tests/`) and commit**

Message: "Name the portfolio's strip in the design system's chart rules, its brand book and its
words, give ScreenTable.md a column's scope, say in method 8 that the portfolio page carries the
column hovers, describe the Portfolio view in the README, and close B-60, B-61 and B-62 with
B-391 to B-396 for what the build leaves out."

---

## Task 11: The acceptance (16)

**Files:**
- Create: `docs/superpowers/specs/2026-12-09-portfolio-mockup/accept.mjs`
- Modify: the design's readout (a section "Acceptance readout" at its end) and the mockup's
  `README.md`

`accept.mjs` drives the cached Chromium as `look.mjs` does (the scrollbars shown,
`reducedMotion: 'reduce'`), against a server URL it is given, and writes its screenshots to a
folder it is given, outside the repository. It holds no data but the worked example of 8.4 and
the mockup's invented opening positions (`build.py`'s `HOLDINGS` and `CASH`). It prints each
check as `PASS name` or `FAIL name: why`, and exits 1 on a failure.

The scratch server, on a copy of the live store with its logos (B-390), no key and no schedule:

```
S=$(mktemp -d) && mkdir -p "$S/data" "$S/config/fairband"
uv run python -I -c "import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d)" ~/.local/share/fairband/fairband.db "$S/data/fairband.db"
cp -r ~/.local/share/fairband/logos "$S/data/" 2>/dev/null || true
env -u FAIRBAND_FMP_KEY FAIRBAND_DATA_DIR="$S/data" XDG_CONFIG_HOME="$S/config" uv run fairband serve --no-schedule --port 8471
```

(run in the background with a time limit; the server applies migration 015 to the copy as it
starts; the live store is only read.)

- [ ] **Step 1: The full check passes** (16.1).
- [ ] **Step 2: `node accept.mjs http://127.0.0.1:8471 <scratch>/shots`**, at 1366 and 1920 px,
  in both themes (16.2 to 16.5):
  1. the worked example entered through the form, row by row (the split stands in for a scoped
     refresh's: the script checks the figures before the split, and after it where the copy
     holds a split of the ticker it uses, else it says so), gives the cash, cost basis, shares
     and realised gain of 8.4 on the page and in the list;
  2. the mockup's opening positions entered as one block give the mockup's thirteen rows, its
     cost bases and its cash, and the head's Cash `$24,500`;
  3. a block with a line of two parts and a line of a ticker not on the Screen each shows its
     sentence with its line;
  4. a reversal takes its row out of the head, the table and the strip, and the list marks it;
  5. a live price answered through the browser's own route (`page.route` on `/api/prices`, an
     answer of the shape `tests/web/test_prices_page.py` uses) moves a holding's Market value,
     its Weight, the head's Total value and the strip's part in one draw;
  6. `GET /api/portfolio` and the MCP tool `portfolio` (through `fairband mcp --port 8471`)
     answer the figures the page shows;
  7. the Screen and a watchlist draw their Columns menu with no portfolio column, and a saved
     `fairband.columns` set before the visit is unchanged after it;
  8. the header is one line with the finder at 1366 and 1920, and the breakpoints of Task 7
     hold;
  9. the time of `GET /api/portfolio`, the second of two calls, in seconds (B-396): a figure for
     the readout, with no limit to pass.
- [ ] **Step 3: Write the readout** in the design: each check's result, the widths, the
  screenshots' folder (outside the repository), and anything the founder should look at.
- [ ] **Step 4: Run the short check and commit** the script, the readout and the README's row.
  Message: "Add the portfolio's acceptance script beside the mockup's sources and its readout."
- [ ] **Step 5: The founder's look** (16.6). The scratch server stays up, emptied of the
  script's rows by a new copy of the store, and he is given its address. He enters positions
  there, invented or his own; the scratch store is deleted after, so his own entries are made
  again on the live store after the merge. Then, each on his word alone: the merge into main,
  `systemctl --user restart fairband.service` (which applies migration 015 to the live store),
  and the push. Then the scratch store, the worktree and the branch go, and the ledger's
  deferred items move into `docs/backlog.md`.

---

## What this plan leaves out

Everything the design's section 4 leaves out (a broker's file, the value over time, an agent's
proposal, a holding outside the universe, more than one portfolio, tax lots, a playbook for a
review), and: a stored position of any kind; a highlight on a portfolio figure at a live price
(10.3's call); a portfolio column on the Screen or a watchlist; a row in `ledger` for a
transaction (8.6's call); a server sort of the portfolio; a split the vendor lists late (B-190,
B-394).

## Self-Review

**Coverage of the design.** 8.1 to 8.5: Task 1. 8.6: Task 2 (every sentence), Task 4 (the 403,
the key, all or none). 8.7: Task 3. 9: Task 2 (server), Task 7 and 8 (page), both held to the
worked example. 10.1: Task 7. 10.2: Task 8. 10.3: Tasks 6 and 7. 10.4: Task 8. 10.5: Tasks 4, 6
and 7. 11.1: Task 9. 11.2: Tasks 4 and 8. 12.1: Task 4. 12.2: Task 5. 13: each bullet has its
tests in the task that owns it; "the pins a new view, a new script, a new column and a new table
move" are Task 3's and Task 7's tables. 14: Tasks 5 and 10. 16: Task 11. 17: rulings 1 to 4 and
the classes of Tasks 8 and 9.

**Gaps found and fixed in this review.** The store's test file name clashed with
`tests/store/test_transactions.py` (ruling 15). The decision log's list of pins missed
`tests/refresh/test_run_revalue.py:694`, `test_cli_migrate`'s list and `_TABLES` (Task 3), the
finder's width pin in `test_finder.py`, `test_app_js_back_to_top`'s FIND focus, which the
portfolio has no field for, and the scripts' list in `test_static_design_system_served_offline`
(Task 7). `test_app.py`'s `EXTRA_COLUMNS`, which the log names, does not move (Task 6).
`test_column_help.py`'s `_heads` draws the catalog with no scope and would lose the seven (Task 6).
`watchlists.js` sets `P.onRender` without chaining, so `portfolio.js` loads after it and chains
(Task 8). A future-dated split listed ahead would have refused every opening position until its
day: the refusal reads only splits that count (Task 2). A Confirm pressed twice is held by the key
made once a confirmation (Task 9), two tabs by the write lock (ruling 7).

**Type consistency.** `Transaction`, `Split`, `Book`, `Line`, `HoldingPrice`, `Holding`,
`Totals`, `RowText` and `Refusal` are named once and used under those names in every later task;
the JSON keys of Task 4 are the page's row keys of Tasks 6 to 8 (`shares`, `cost`, `costBasis`,
`marketValue`, `gainValue`, `gain`, `weight`, `offScreen`).
