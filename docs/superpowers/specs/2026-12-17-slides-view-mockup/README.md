# The Slides view's mockup: sources

The sources of the mockup the founder judged on 2026-12-17 (version 8: fourteen slides, the
operating margin as a line on the revenue bars, the quarterly charts, the outlook as a slide of
its own), kept as the reference for the look of `../2026-12-17-slides-view-design.md`. They are
throwaway code, not product code: nothing here is imported, tested or shipped. No data is in
this folder.

| File | What it is |
|---|---|
| `build.py` | Builds one self-contained page from the working tree's page files: the page's own fonts, tokens, styles, React and components, with one report and its company's stored figures, read from a bundle that the `fairband-video` repository's ingest wrote, and the slide fields from a fields file. It makes no call to a server. It prints the figures of the fields that the report does not cite in that form |
| `mock.js`, `mock.css` | The mockup's script and rules: the frame, the fourteen slides, the bar chart with a figure on each bar and a line over the bars, the list, Previous and Next, All slides, the bar above the page |
| `look.mjs` | Opens the built page in the cached Chromium with the scrollbars shown, saves a screenshot of each slide and of All slides, and reports each slide whose body is taller than its room. `node look.mjs <page.html> <shots folder> [dark|light] [width] [height]` |
| `accept.mjs` | The acceptance of the design's section 19, 3 and 4, not a source of the mockup: drives the Research tab of a running server in the cached Chromium at 1366 and 1920 px wide, in both themes, with the scrollbars shown; for each report given opens its Slides view, steps through the deck with Next, measures each slide's body against its room and its frame's width, and saves a screenshot of each slide; then prints the slides to PDF in each theme and counts the pages, one a slide, each of the frame's size. With `--worst`, the first report's deck read is answered in the browser from the file, the tests' worst-case answer (`PYTHONPATH=tests uv run python -c "import json; from support.slides_answers import answer; print(json.dumps(answer()))"`). It prints `PASS` or `FAIL` for each check and every script error, and no text of a deck. `node accept.mjs <server URL> <out folder> <symbol>/<report id> [...] [--worst <answer.json>]`, on a server started with `--no-schedule` on a copy of the store. The screenshots and the PDFs show real companies: the out folder must be outside the repository, and the script refuses one inside it |

The fields file is not here: the one the founder judged holds a report on file, written by hand
from it. Its form: a key a slide, as the design's section 10 gives them with the differences of
its section 18, and a key `_record` with the report's own figures that the bundle does not
hold: `phase`, `moat`, `stance`, `buy`, `fairLow`, `fairHigh`, `trimMultiple`, `grid` (the id
of the sensitivity grid), `aliases` (a slide's rounded figure to the report's form of it, for
the hover) and `statsLabel`.

To see it, with a bundle of the video repository (`data/runs/<run>/bundle.json`) and a fields
file for the same report:

```
uv run python -I docs/superpowers/specs/2026-12-17-slides-view-mockup/build.py . <bundle.json> <fields.json> <scratch>/slides.html
node docs/superpowers/specs/2026-12-17-slides-view-mockup/look.mjs <scratch>/slides.html <scratch>/shots dark 1920 1040
node docs/superpowers/specs/2026-12-17-slides-view-mockup/look.mjs <scratch>/slides.html <scratch>/shots light 1366 720
```

Open the HTML file in a browser.

**The bundle, the fields file, the built page and the screenshots hold vendor data and a report
on file: a company's name, its figures, the analysts' estimates. Write them outside the
repository, or into a folder git ignores, and never commit them.**

Where the design and these files disagree, the design is right; its section 18 lists the
differences. Earlier versions, which the founder saw and changed: thirteen slides with no
segment slide and every figure with its ".0" (version 1); one text style on most slides
(version 2); the thesis slide with no thesis in its title; the operating margin as a chart of its
own and the outlook inside the last-quarter slide; a row under the revenue chart with each
quarter's gap to the analysts' average, which he questioned twice and which left.
