# The Quality rank's windows: design

Status: written 2026-12-27, the day the Quality rank went live
(`docs/superpowers/specs/2026-12-27-quality-rank-design.md`, "the first design" below). The
founder decided the three windows of section 2 from a trial on the live store. Every other choice
is Claude's, marked *my call*, and can be overturned as any other. This is a short design: a
change of three numbers of the rank and what follows from them. It waits for the founder's
approval.

No valuation moves. The method stays `fairband-mechanical/1.11` and the policy v20. The rank's
version becomes `fairband-quality/2`.

## 1. Why

The founder, 2026-12-27: "I am thinking the 10 year timeline is too long long for some of the
parts of the quality rank, some companies that have recent degredation might still look good due
to the its historical performance, I don't have an issue with cyclical companies looking good now
while they are in their cycle."

The first design read ten years for the level of the return, for Stability and for the cash
conversion (its section 3, item 4, on Claude's advice), to see a company through its cycle. The
founder does not need that reading, and it hides a fall. Estée Lauder earned 23%, 28% and 32% on its capital in fiscal 2017
to 2019, and 5.0%, −4.5% and 5.0% in the last three years. Its ten-year return is 10.7%, above
the 9% hurdle rate, so its Returns part ranks 84 and its Quality 61, four segments of five.

## 2. What changes

| Measure | `fairband-quality/1` | `fairband-quality/2` |
|---|---|---|
| Return on invested capital (Returns) | the last ten kept years | the last three kept years |
| Years above the hurdle rate, and the relative spread (Stability) | the last ten kept years | the last five kept years |
| Limits of the yearly return, the 5th and 95th percentiles | every company's last ten kept years | every company's last five kept years |
| Cash conversion | ten fiscal years, five at least | no change |
| Gross profitability, share change, debt cover | three, five and three fiscal years | no change |

The founder chose the three windows "3, 5, 10" (the return, Stability, the cash conversion), after
the trial's table and the seven largest technology companies under them: "yes let's make the
change". A kept year is a ROIC year of `docs/method.md` 4.5, as before.

What follows from the windows, each *my call*:

1. **The record keeps the last five kept years,** not ten. The return on capital reads the last
   three of them; Stability and the limits read all five, so the ranking's code reads the record
   as it does today.
2. **A company still needs five kept years for a rank.** The reason "fewer than five years of
   return on capital" and the four other reasons do not change, so the same companies are ranked.
3. **The company page's note "short record: n years" goes.** It marked a record of five to nine
   kept years. Every ranked company now has the five years the rank reads.
4. **The texts say the new periods.** The company page's definitions: "Return on invested capital
   and gross profit ÷ total assets, each over three years." and "The share of the last five years
   with a return on invested capital above the hurdle rate, and how little that return varies from
   year to year." The Methodology page's list of the parts and its sentence on the periods read
   the same way, and its opening sentence says "its last years" in place of "ten years".
   `docs/method.md` 17 states the windows.
5. **No migration.** A row of another version is no row (`store/quality.py`), and the value step
   writes a company's new record over its old one. After the restart the Screen's column shows a
   dash and the company page "No rank yet." until a revalue of every company ends, about ten
   minutes, as at the first start.
6. **The worked example stays Fastenal,** with its figures read again from the acceptance's copy.

## 3. What the trial showed

Run on 2026-12-27 on the live store, read only: each company's stored record and its annual
lines, ranked by the engine's own `rank_population` under each set of windows. The scripts and
the ranks are kept outside the repository. The set "10, 10, 10" gave the stored ranking on all
1,453 ranked companies.

63 ranked companies fit the founder's description: their return was above the hurdle rate over
the kept years before the last three, and in the last three it is below the hurdle rate and under
half of that earlier return. "Four or five segments" is a Quality above 60.

| Windows: return, Stability, cash conversion | Of the 63, with four or five segments | Companies that move more than 10 points | More than 20 |
|---|---|---|---|
| 10, 10, 10 (version 1) | 20 | 0 | 0 |
| 3, 10, 10 | 15 | 31 | 0 |
| 3, 5, 10 (chosen) | 10 | 142 | 8 |
| 3, 5, 5 | 8 | 269 | 69 |
| 10, 10, 5 | 22 | 176 | 28 |

Under the chosen set Estée Lauder's Returns part moves from 84 to 60, its Stability from 47 to 21
and its Quality from 61 to 47, three segments. The change works both ways: Dell 61 to 84, Airbnb
85 to 97, Exxon 53 to 64; S&P Global 62 to 46, Intel 20 to 8; Fastenal stays at 91. Of the 291
companies above 80 today, 37 leave that fifth. The seven the founder asked for: Apple 98 to 98,
Alphabet 94 to 93, Meta 94 to 91, NVIDIA 92 to 87, Microsoft 87 to 83, Amazon 68 to 63, Tesla 42
to 47; none changes its count of segments.

## 4. Approaches

1. **Shorter windows for the return and for Stability, the cash conversion as it is (chosen).**
   Gross profitability already reads three years, so the Returns part reads one period. MSCI and
   AQR's quality score measure variability over five years (the first design's sources, section
   12).
2. **The return alone at three years.** The smallest change: 31 companies move by more than 10
   points, and 15 of the 63 keep four or five segments.
3. **Every window shorter, the cash conversion at five years too.** It leaves 8 of the 63, and it
   moves 269 companies by more than 10 points. The cash conversion's shorter window alone moves
   176 companies and catches none of the 63: Walmart falls from 93 to 79 on that change alone.
4. **A measure of the change in the return,** as the growth part of AQR's quality score. Added to
   version 1's Returns it leaves 15 of the 63, as approach 2 does, and it adds a measure. Not
   advised and not chosen.

## 5. Known limits

- **10 of the 63 keep four or five segments.** The rank is the mean of five parts, and a fall in
  the return shows in two of them. The largest cause is the Cash conversion part: when profit
  falls more than cash, free cash flow ÷ net income rises. 25 of the 63 hold that part's top
  rank, Estée Lauder among them. No window corrects it; it is a question about that part's form,
  and it goes to the backlog.
- **More ties in the years above the hurdle rate.** Over five years 411 of the 1,453 companies
  have every year above it and share that measure's top rank; over ten years 230 do. The relative
  spread then decides more of Stability, and one weak year weighs more: NVIDIA's Stability moves
  from 92 to 78 on its 20% return of fiscal 2023.
- **A company at the top of its cycle ranks higher than over ten years.** The founder accepts it.

## 6. Non-goals

No change to the form of any measure, to the 100% limit, to the parts, their weights or their
names, to the Screen's column, its tooltip or the bar, or to when a ranking is made. No measure of
the change in the return. No history of ranks, and no stored copy of version 1's ranking.

## 7. Tests the builder must write

- The return on capital reads the last three kept years of a record of five, and a company whose
  three years differ from its earlier two shows it.
- A record holds five kept years at most, and the years above the hurdle rate count out of five.
- A company with four kept years keeps the reason "fewer than five years of return on capital".
- The version is `fairband-quality/2`, and a stored row of version 1 reads as no row.
- The company page's block draws no "short record" line, and its two definitions say three and
  five years.
- `docs/method.md` 17 and the Methodology page state the same windows and the same worked
  numbers.

## 8. Acceptance

1. The full check passes, and the branch's CI passes on Ubuntu and on Windows.
2. A copy of the live store, a revalue of every company with the branch's code. The ranking it
   makes equals the trial's ranking under "3, 5, 10" on every company, each Quality and each part
   within 0.01, or the readout says why not.
3. Fastenal's worked numbers are read from that copy into `docs/method.md` 17.7 and the
   Methodology page.
4. A look in the cached Chromium on the copy, in both themes: the Screen's column, and the block
   of Fastenal, of Estée Lauder and of a company with no rank.
5. On the founder's word and in this order: the merge to main, the restart of
   `fairband.service`, a revalue of every company on the live store, and the push.

## Decision log

The founder's words, 2026-12-27.

- The concern: quoted in section 1.
- After the trial's table and the advice of "3, 5, 10": "show me how the mag7 moves given the
  3,5,10 windows", then "yes let's make the change".
