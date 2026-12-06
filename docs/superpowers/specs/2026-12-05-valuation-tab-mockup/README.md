# The Valuation tab's mockup: sources

The sources of the mockup the founder judged on 2026-12-05 (version 5: "I like it"), kept as the
reference for the look of `../2026-12-05-valuation-tab-design.md`. They are throwaway code, not
product code: nothing here is imported, tested or shipped, and the build does not copy from them
without thought. No data is in this folder.

| File | What it is |
|---|---|
| `template.html` | The page: a company's head and its six tabs for their place, and the Valuation tab that works: the Inputs panel, the Value panel with its bridge, the formulas panel with the table of the years, and the Warnings panel |
| `gather.py` | Gathers one company's detail, overrides and logo from the running server |
| `build.py` | Puts the gathered answers into the template and writes one self-contained HTML file |

To see it:

```
uv run python -I docs/superpowers/specs/2026-12-05-valuation-tab-mockup/gather.py GOOG <scratch>/data
uv run python -I docs/superpowers/specs/2026-12-05-valuation-tab-mockup/build.py \
    . <scratch>/data/detail.json <scratch>/data/overrides.json <scratch>/data/logo.bin image/png \
    <scratch>/valuation.html 2026-11-26
```

Open the HTML file in a browser. `gather.py` needs the server running on port 8470. The last
argument is the day the company's held review was made.

**The gathered files and the HTML hold vendor data. Write them outside the repository, or into a
folder git ignores, and never commit them.**

Where the design and these files disagree, the design is right. The differences it knows of:

- The page calculates. It holds a copy of the Mature Growth route's arithmetic, which gives
  GOOG's stored mechanical value and its review's reading to the cent. The product's page
  calculates nothing: the engine does (the design's section 4).
- It draws one company, GOOG, on the Mature Growth route, with the three overrides GOOG held on
  2026-12-04. The head's line "Also listed as GOOGL" is written into the page.
- A change of stage shows a sentence and calculates nothing. The three rare corrections of the
  earnings are closed fields. Save stores nothing.
- The limits of the two rates are wider than the design's (its section 5.5).
- The bar above the page, with its four buttons, is the mockup's own.
