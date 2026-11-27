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

What the bar of choices held, and what the founder chose:

- **The highlight of a price that moved.** A, no colour, as approved on 2026-11-23; B, teal and
  terracotta on the Day figure and the arrow; C, on the tint too; D, on the price figure too.
  Chosen: C.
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

Where the design and these files disagree, the design is right.
