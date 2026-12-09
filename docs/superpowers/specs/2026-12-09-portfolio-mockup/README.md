# The Portfolio page's mockup: sources

The sources of the mockup the founder judged on 2026-12-09 (version 6: the strip in teal for a
holding at a gain and terracotta for one at a loss, the cost basis, the gain in dollars and in
percent), kept as the reference for the look of
`../2026-12-09-portfolio-design.md`. They are throwaway code, not product code: nothing here is
imported, tested or shipped. No data is in this folder.

| File | What it is |
|---|---|
| `gather.py` | Writes `screen.json`, the running server's rows of the Screen |
| `build.py` | Builds one self-contained page from the working tree's page files and those rows: the page's own fonts, tokens, styles and `ScreenTable`, with the portfolio's seven columns patched into the bundle's catalog and 13 holdings whose shares, costs and cash are invented |
| `mock.js`, `mock.css` | The mockup's script and rules: the head, the strip, the table's sort, the bar above the page |
| `look.mjs` | Opens the built page in the cached Chromium, in both themes, with the scrollbars shown, and saves a screenshot of each |
| `accept.mjs` | The acceptance of the design's section 16, not a source of the mockup: drives the page of a running server in the cached Chromium at 1366 and 1920 px wide, in both themes, with the scrollbars shown; enters the worked example of 8.4 and these 13 invented holdings through the form once, at 1366 light, then drives the form to its confirmation and cancels it at each width and theme; calls the MCP tools `portfolio` and `portfolio_transactions` over stdio, prints `PASS` or `FAIL` for each check and saves screenshots. `node accept.mjs <server URL> <shots folder> [<MCP start script>]`, on a server started with `--no-schedule` and no keys file, on a new copy of the store. The screenshots show real companies: the shots folder must be outside the repository, and the script refuses one inside it |

To see it:

```
uv run python -I docs/superpowers/specs/2026-12-09-portfolio-mockup/gather.py <scratch>
uv run python -I docs/superpowers/specs/2026-12-09-portfolio-mockup/build.py . <scratch>/screen.json <scratch>/portfolio.html
node docs/superpowers/specs/2026-12-09-portfolio-mockup/look.mjs <scratch>/portfolio.html <scratch>/shots
```

Open the HTML file in a browser. `gather.py` needs the server running on port 8470.

**The gathered file, the built page and the screenshots hold vendor data: companies' names,
prices and values. Write them outside the repository, or into a folder git ignores, and never
commit them.**

Where the design and these files disagree, the design is right; its section 15 lists the
differences. Earlier versions, which the founder saw and did not choose: a pie with cash as its
last part (version 1, A), no chart (version 1, C), a colour for each holding and a colour by the
price against the value (version 3), and the strip in one colour (version 4), which he chose
first and then replaced by the two colours.
