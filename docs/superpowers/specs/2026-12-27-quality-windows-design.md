# The Quality rank's windows: design

Status: written 2026-12-27, the day the Quality rank went live
(`docs/superpowers/specs/2026-12-27-quality-rank-design.md`, "the first design" below). The
founder decided the three windows of section 2 from a trial on the live store. Every other choice
is Claude's, marked *my call*, and can be overturned as any other. This is a short design: a
change of three numbers of the rank and what follows from them. The founder approved it on
2026-12-27 ("approved, proceed"). It is built, merged and live since that day: the "Acceptance
readout" at the end gives the counts.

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
- On this design: "approved, proceed".

The build's calls, Claude's, 2026-12-27.

- `docs/method.md` section 11 has a row for `fairband-quality/2`, beside section 17: the table is
  the history of the versions.
- The Methodology page opens with "read from the last three to ten years of its financial
  statements", the exact span of the seven measures.
- The company's detail keeps its field `years` in the page's read and in the agent's company
  tool. No page reads it since the "short record" line left; B-483 asks whether it stays.

## Acceptance readout

The build, 2026-12-27, on the branch `quality-windows`. The numbers follow section 8's.

1. **The full check.** ruff, the format check and mypy clean; 8,266 tests passed and 8 skipped.
   The CI of the branch passed on Ubuntu and on Windows at `5974c73`, with 8,267 tests.
2. **The copy.** A copy of the live store of 2026-12-27 (17.1 GB, migration 018, refreshes to
   363, ranking 1 of version 1). A revalue of every company with the branch's code is refresh
   364: `done` in 453 seconds, 1,590 snapshots. Its ranking, ranking 2, is of
   `fairband-quality/2`: 1,453 companies ranked and 118 with a reason, 117 "fewer than five years
   of return on capital" and 1 "fewer than five years of cash flow and net income", the same
   counts as ranking 1. The limits of a yearly return are −62.4% and 51.4% (−51.5% and 48.7%
   over ten years). All 1,571 rows are of version 2, and none of version 1 is left. Against the
   trial's ranking under "3, 5, 10": the same 1,453 companies ranked, and the largest difference
   of a Quality or a part is 0.
3. **Fastenal.** Its return on capital over 2023 to 2025 is 29.0% and ranks 87.54 (27.3% and
   88.78 over ten years); 5 of 5 years above the hurdle; a relative spread of 0.040, ranked
   96.49; Returns 96.70, Stability 96.83; Quality 91.12 (91.47 under version 1), 3rd of 15 in
   its industry. The engine's ranking of the copy's records equals the stored rank in every
   field. `docs/method.md` 17.7 and the Methodology page state these figures.
4. **The look.** The cached Chromium on a server on the copy, port 8499, `--no-schedule`, no key,
   in both themes at 1920 px. The Screen: 1,590 rows, 1,471 bars. Fastenal's block: 91, Returns
   97, Stability 97, Cash conversion 52, Dilution 53, Safety 100, with the two new hover texts.
   Estée Lauder's: 47, Returns 60, Stability 21, Cash conversion 100, Dilution 56, Safety 25
   (61, 84 and 47 for its Quality, Returns and Stability under version 1). Albertsons (ACI):
   "No rank: fewer than five years of cash flow and net income." No page error. Two reads
   answered 503, the news of two companies, which needs the key the copy does not have. The
   pictures are outside the repository.
5. **The merge, the restart, the live revalue and the push**, on the founder's word ("proceed
   with full sequence"): see "Live" below.

**The review of the whole branch** (one Opus 5.5 reviewer, 2026-12-27) found no critical fault and
one important gap, a missing test: a refresh of a few companies over rows and a ranking of
version 1 makes no ranking. The test is added; it fails on a guard that does not read the
version. Six small points are corrected: two comments and three long lines, the spread's 1.13
points in `docs/method.md` 17.7, the windows' design in section 12's row, "over the last three
years" for the gross profit on the Methodology page, and the backlog's order. The reviewer
counted the ranked companies whose capital of the last three kept years sums at or below zero:
30 with a profit, which take the return's top rank, and 43 without, which take its lowest; 21
and 46 over ten years on the live store. It is the moat rule's reading, which stays.

**Live, 2026-12-27.** Main took the branch by fast-forward at `5974c73`. The live server
restarted at 22:53 on the founder's clock, with no refresh and no agent launch under way, and
needed no migration. Until the revalue ended the Screen showed a dash in the Quality column and
the company page "No rank yet.", with no page error. The revalue of every company is refresh
364: `done` in 616 seconds, 1,590 snapshots, and no value differs from refresh 363's. Its
ranking, ranking 2 of the live store, is of `fairband-quality/2`: 1,453 companies ranked and 118
with a reason, limits −62.4% and 51.4%. Every Quality and every part equals the copy's, with a
largest difference of 0. All 1,571 rows are of version 2. The look at the live page in both
themes: 1,471 bars on 1,590 rows, Fastenal 91 and Estée Lauder 47 with the parts of the copy, no
page error and no read that answered 400 or more.
