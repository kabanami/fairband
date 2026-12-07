# The Valuation tab's part 2: the mockup's sources

The sources of the mockup that works, which the founder looked at on 2026-12-07 ("approved"),
kept as the reference for the words of `../2026-12-07-valuation-tab-part-2-design.md`. They are
throwaway code, not product code: nothing here is imported, tested or shipped, and the build
writes its own code test-first. No data is in this folder.

| File | What it is |
|---|---|
| `other_steps.py` | The steps of the three routes on revenue, read from a result's intermediates: the body appended to `src/fairband/engine/steps.py` |
| `words.js` | The words of the three routes' panels: the block put before the comment "the panels" of `src/fairband/web/static/company_valuation_steps.js` |
| `census.py` | Reads every company of the four stages through the scratch server, checks each record's sums against the stored value and counts the cases the words must cover |
| `shots.mjs` | Draws the panel of the companies named, in a headless browser, and writes a picture and the panel's text |

To run it, on a scratch copy of main at 9fedb0a (never the main checkout: the live server reads
its page files from there):

1. Append `other_steps.py`'s body to `src/fairband/engine/steps.py`.
2. In `src/fairband/web/valuation.py`, import `other_steps` beside `mature_steps` and have
   `_steps` return `other_steps(found.review.result, found.policy)` where `mature_steps` gives
   `None`.
3. Put `words.js`'s body before the comment "the panels" of `company_valuation_steps.js`, and
   add as the second line of `valuationSteps`:
   `if (steps.route !== 'mature-growth' && steps.route !== STABLE) return otherSteps(steps, year, open, pick, inputs);`
4. Start `fairband serve --no-schedule` from that copy on port 8499, on a copy of the store
   made with SQLite's backup, with an empty configuration folder. Never start a server on the
   live data folder.
5. `python -I census.py <out.json>`; `node shots.mjs <out folder> 4 <symbol> ...`.

**The census's output, the pictures and the texts hold vendor data. Write them outside the
repository and never commit them.**

Where the design and these files disagree, the design is right. The differences it knows of
are its section 5.6: the sentences the design changed after the census, and the cases the
store did not hold, which the mockup words without a company to show them on.
