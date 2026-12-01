# Automatic refresh, the mockup: sources

The sources of the mockup on which the founder decided how live prices look on the Screen
(`../2026-11-27-automatic-refresh-design.md`, 4.6 and its decision log), made on 2026-11-27. They
are throwaway code, not product code: nothing here is imported, tested or shipped. No data is in
this folder.

The page mockup is one self-contained file: the page's own fonts, tokens, styles and
`ScreenTable`, from the working tree, on real rows of the Screen, with a script of its own that
moves the prices by invented steps. The bundle is patched as it is built: a Day column after
Price, the move's direction on the price cell, and a hook that lets the mockup draw the Price vs
value cell. The meter sheet is a second file, three meters drawn as SVG.

| File | What it is |
|---|---|
| `make_data.py` | Writes `screen.json`, the live server's rows, and `quotes.json`, each company's last stored quote for its previous close, read from the live store opened read-only |
| `build.py` | Builds the page mockup from the working tree's page files and that data; `MOCK_ALL=1` takes every row of the Screen, for the timing |
| `mock.js`, `mock.css` | The mockup's script and rules: the bar of choices, the invented updates, the forms of the Price vs value cell |
| `meters_build.py`, `meters.js`, `meters.css` | The sheet of three meters with the band's word: a needle, blocks and a dial |
| `look.mjs` | Opens the built page in the cached Chromium, in both themes, under the reduced-motion setting, with the scrollbars shown; checks each version and saves a screenshot of each; with `LOOK_TIME=1` it times one update |
| `look_page.mjs` | The look at the built page of part 1, on the branch's server (below) |
| `look_data.mjs` | The look at the built page of parts 2 and 3, on an empty scratch store (below) |
| `add_company.py` | Copies one company's stored vendor answers into the look's scratch database, from the live store opened read-only, so its company page's Overview loads |

What the bar of choices held, and what the founder chose:

- **The highlight of a price that moved.** A, no colour, as approved on 2026-11-23; B, teal and
  terracotta on the Day figure and the arrow; C, on the tint too; D, on the price figure too.
  Chosen: C. On 2026-11-28, looking at the built Screen, the founder took the tint off the price
  and kept the arrow alone, 3 seconds, and chose a grey box behind the Price and the Day figure
  while live prices are shown (the design, 4.6 points 3 and 11).
- **The Price vs value cell.** The chip of today; a dial with the number; the number alone; the
  number in bold, with the word or with a dot where the price is under the buy level. Earlier
  builds held a dot, a bar and steps, and a needle. Chosen: the number alone.
- **The price set apart from the reviewed value.** A rule before it, bold, a darker ground.
  Chosen: none.
- **The update.** Every 5 seconds, every 60, off; one price falling 6.5%. Chosen for the product:
  10 seconds by default, a setting.

To see it:

```
uv run python -I docs/superpowers/specs/2026-11-27-automatic-refresh-mockup/make_data.py <scratch>
uv run python docs/superpowers/specs/2026-11-27-automatic-refresh-mockup/build.py . <scratch> <scratch>/page.html
uv run python docs/superpowers/specs/2026-11-27-automatic-refresh-mockup/meters_build.py . <scratch> <scratch>/meters.html
node docs/superpowers/specs/2026-11-27-automatic-refresh-mockup/look.mjs <scratch>/page.html <scratch>/shots
```

**The built pages, the data and the screenshots hold vendor data: companies' names, prices and
values. Write them outside the repository and never commit them.**

The measures the design quotes (10.4) came from this page built with `MOCK_ALL=1` and
`LOOK_TIME=1`: one update of all 1,558 rows took 0.30 seconds with the rows in place and 0.47
with the table sorted by Day; the 43 rows of the plain build took 0.015.

## The look at the built page

`look_page.mjs` is the look in a browser of part 1 as built (its plan's Task 10, Step 3): the
branch's own page, on a scratch database of the whole universe, served with `--no-schedule` and no
FMP key. Such a server holds no live price, so the script answers the page's `GET /api/prices`
itself: every row with a price, at its record's price moved 0.3% up, down or not at all at each
ask, and one answer with `live` false. It answers a company's logo 404 too, since the server would
fetch one it lacks from FMP's image host, so the look calls no vendor. It runs in both themes,
under the reduced-motion setting, with the scrollbars shown, at 1,600 and 1,366px wide, prints ok
or FAIL for each check and exits 1 on a FAIL. It checks:

- a price update draws an arrow alone before each price that moved, in its move's token, at full
  strength for 2.5 seconds, then fading in 0.5 and staying gone; no cell takes a tint, the price's
  least of all; 3.4 seconds on no arrow is left; the status line counts nothing, begins
  `prices HH:MM · ` and has the hover (the founder's decision of 2026-11-28, the design's 4.6
  point 3);
- the live box (4.6 point 11): the Price and the Day figure of every quoted row stand on it, the
  ink at 10%, and no other row's, on a plain, a hovered and a selected row; it stays as the
  arrows go, leaves every row but one at an answer that quotes one company, and comes back with
  the next; the rows of the records, read with `live` false or at a run's end on the scratch
  server, stand on none;
- the arrow of the row with the widest price stands inside its Price cell, also at the column's
  narrowest, 4px before the box, the cell's left padding 18px;
- after a run's end (the read controls.js makes, `FairbandPage.reload(true)`) a moved price takes
  its arrow and no tint, and Price vs value the grey tint of 1.2 seconds where its number changed;
- no row's height and no column's place changes as the arrows or the boxes come and go, nor
  between boxes with arrows and neither, and the arrow of a row scrolled under the header draws
  under it;
- the Day column stands right after Price, by default and once in a browser with a list of columns
  saved before it, and stays hidden after the reader hides it;
- Price vs value reads `0.85x`, two decimals, right-aligned, with the band's word on hover, and
  the Filters menu's PRICE VS VALUE narrows by the word;
- a table sorted by Day, either way, keeps its order true after each update;
- the header has no Refresh prices while prices are live, and has it with `live` false, when the
  page reads its rows again and the Screen shows the record's prices;
- the drawer's and the Overview's meter heads show the live price and "0.95 × the reviewed value"
  with no chip; the company page's head shows the prices' time with its hover and the day's change
  in its move's colour; the Overview's forward P/E is the row's;
- the Settings block saves a tick and a number, refuses a number out of range under its field,
  the sentence still there 4 seconds on, and Reset puts the default back.

To see it, with the scratch folder outside the repository, the server in one terminal and the
look in another:

```
uv run python -I docs/superpowers/specs/2026-11-23-refresh-experience-mockup/make_scratch.py <scratch>/data
uv run python -I docs/superpowers/specs/2026-11-27-automatic-refresh-mockup/add_company.py <scratch>/data ADBE
env -u FAIRBAND_FMP_KEY FAIRBAND_DATA_DIR=<scratch>/data XDG_CONFIG_HOME=<scratch>/config uv run fairband serve --port 8499 --no-schedule
node docs/superpowers/specs/2026-11-27-automatic-refresh-mockup/look_page.mjs <scratch>/shots
lsof -ti:8499 -sTCP:LISTEN | xargs -r kill
```

The scratch database holds no stored vendor answer, so a company page's Overview has no data:
`add_company.py` copies one company's from the live store, opened read-only, and the script opens
the first reviewed row whose Overview loads. The server's command points both folders at the
scratch one and unsets the key. `FAIRBAND_DATA_DIR` holds the scratch database, and
`XDG_CONFIG_HOME` matters as much: `schedule.json` lives in the config folder, so a scratch
server without it reads and writes the live server's, and the look's saves in the Settings block
would land there; `keys.toml` lives there too, so the scratch server holds no key. Never start a
server on the live data folder; `look_page.mjs` refuses to run against the live port 8470. The
Settings block's saves land in `<scratch>/config/fairband/schedule.json`, and the script puts
both values back at the end of each pass. `LOOK_ONLY` runs some of its four parts alone
(`LOOK_ONLY=screen,columns,company,settings`).

The first run, on 2026-11-27, found one fault of the page: the arrow of a row scrolled under the
Screen's sticky header drew over the column's name at each update, since an arrow fades by its
opacity, which paints it among the positioned boxes after the header's cells. The header's cells
now lie over the rows (`bundle.css`, a commit of its own, test first). The page's first ask of the
prices can land before its rows, which the scratch server reads at the records; a live server
gives them at its prices, so the script asks once more as each page loads. With the fix, all 140
checks passed. After the final review's fixes it ran again, with one check more in each of its
four passes (with `live` false the page reads its rows again, the Screen shows the record's
prices and the header has Refresh prices): all 144 checks passed. After the founder's two
changes of 2026-11-28, the live box and the arrow alone, its Screen pass checks the box, the
arrow's 3 seconds, the arrow's place beside the box at the widest price and a run's end read with
no tint on a price, and the old checks of the coloured tint and its 1.2 seconds are gone: all 216
checks passed. At 1,600 and 1,366px the widest price's arrow stood 1.97px inside the Price cell
at the column's narrowest, 4px before the box.

## The look at part 2

`look_data.mjs` is the look in a browser of part 2 as built (its plan's Task 8, Step 3), a script
of its own beside `look_page.mjs`, which needs a store of the whole universe and reads its rows
as it starts: part 2's page is looked at on an empty store. It finds the cached Playwright and
Chromium as `look_page.mjs` does, and runs in both themes, under the reduced-motion setting, with
the scrollbars shown, at 1,600 and 1,366px wide; it prints ok or FAIL for each check, then the
counts, and exits 1 on a FAIL. Its server is the branch's on an empty scratch data folder and a
scratch config folder with no keys file, on port 8497 with `--no-schedule`, so no vendor call is
possible; it calls FMP for nothing and answers no route of the server but the refresh's state. It
checks:

- the Settings block's four rows, in the file's order, with their labels, units, defaults and
  ranges; the two new rows at their defaults, a number field and a text field; the time field's
  right edge in line with the number fields';
- a save of each new row, at Enter, shown after a reload of the page and held by the server; a
  value each refuses, at Tab, with the server's sentence on that row alone and the saved value
  shown again; Reset puts both defaults back; no console error on the page but the browser's line
  for each of the two refused saves' 400s;
- with the store empty, the Screen draws "No snapshots yet. Run a refresh." and no table (since
  part 3, with `GET /api/refresh/current` stubbed to `fmpKey` true; below);
- with `GET /api/refresh/current` answered by the script with a `full` run alive that the
  scheduler started (`automatic` true), the Screen draws the first pull's sentence word for word
  and no table, the status line's run bar above it, nothing faded, no layer over the page and
  nothing inert; once the script answers that run ended `cancelled`, the Screen ends on the old
  sentence; no console error on the Screen.

To see it, with the scratch folder outside the repository: a small start script there sets
`FAIRBAND_DATA_DIR` and `XDG_CONFIG_HOME` to the scratch folders, takes `FAIRBAND_FMP_KEY` out of
the environment, refuses a config folder that holds `keys.toml`, and calls
`fairband.__main__.main(["serve", "--port", "8497", "--no-schedule"])`; then

```
uv run python <scratch>/start.py
node docs/superpowers/specs/2026-11-27-automatic-refresh-mockup/look_data.mjs <scratch>/shots
lsof -ti:8497 -sTCP:LISTEN | xargs -r kill
```

`look_data.mjs` refuses the live port 8470, and refuses to start where the scratch
`schedule.json` holds other values than the defaults of the full refresh. Its screenshots show no
company and no vendor figure; they stay outside the repository all the same.

The first run, on 2026-12-01, found no fault of the page: two of its checks were wrong. A second
load of the same address with a `#` is a move within the page and no reload, so a refusal's
sentence from the first new row still stood on its row as the second was refused; the script now
reloads the page. And the browser writes a console error for each answer of 400, which the
refused saves give on purpose; the script now counts those apart. With both mended, all 76
checks passed. The time field's right edge stood at the number fields' to the pixel at both
widths, and the run bar stood above the first pull's sentence.

## The look at part 3

Part 3's page is one sentence, the Screen's with no FMP key (the design, 4.6 point 15), so its
checks join `look_data.mjs`'s Screen pass rather than a script of their own: the smaller change,
and the pass's first check needed it, since its scratch server holds no key and so draws that
sentence where part 2 saw the old one. On the same scratch server the script now also checks:

- `GET /api/refresh/current` answers `fmpKey` false and no run, once;
- with the store empty and the server's own answers, the Screen draws "Fairband has no FMP key.
  Run fairband setup." and no table, `fairband setup` in a `code` element in the code font, IBM
  Plex Mono loaded, the rest of the sentence in another font; no console error;
- with `GET /api/refresh/current` stubbed to `fmpKey` true and no run, "No snapshots yet. Run a
  refresh.";
- with it stubbed to a `full` run alive and `fmpKey` false, the first pull's sentence, not the
  no-key one; the stubs of part 2's run carry `fmpKey` true, as a server with a key answers.

It ran on 2026-12-01 at the end of part 3's build, on port 8496 (`LOOK_BASE`), from a start
script as above on that port: all 89 checks passed, 12 of the Settings block and 10 of the Screen
in each of the four passes, and the server's answer once. The same start script's way, with the
null device as its standard input, ran `fairband setup` once on scratch folders: it said "Run
fairband setup in a terminal: it asks for your FMP key.", ended with 2 and wrote nothing. A real
run of `fairband setup`, or of `--remove`, can act on the machine's systemd, linger, registry and
`.wslconfig` whatever its folders, so it is no part of a look: the acceptance runs it, on the
founder's word (the design, 7 point 3).

Where the design and these files disagree, the design is right.
