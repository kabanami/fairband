"""Build the Portfolio page's mockup: one self-contained page, the real ScreenTable on real rows.

Usage: build.py <repo> <screen.json> <out html>
Throwaway code. The page holds vendor data, so write it outside the repository or into a folder
git ignores. The shares, the costs and the cash are invented.
"""

import base64
import json
import re
import sys
from pathlib import Path

repo, screen_path, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
here = Path(__file__).parent
static = repo / "src/fairband/web/static"
ds = static / "design-system"

# Ticker, shares, average cost a share: all invented.
HOLDINGS = [
    ("MSFT", 120, 302.40),
    ("NVDA", 420, 96.15),
    ("GOOG", 180, 151.20),
    ("ASML", 30, 1012.00),
    ("TSM", 110, 188.75),
    ("META", 50, 498.30),
    ("AMZN", 120, 176.90),
    ("V", 60, 271.55),
    ("AZN", 110, 149.80),
    ("OMC", 180, 88.40),
    ("RELX", 300, 46.10),
    ("NVO", 250, 62.35),
    ("BA", 45, 204.60),
]
CASH = 24500.00

screen = json.loads(screen_path.read_text())
by_ticker = {r["ticker"]: r for r in screen["rows"]}
rows = []
for ticker, shares, cost in HOLDINGS:
    row = dict(by_ticker[ticker])
    assert row["price"] is not None, ticker
    row["shares"] = shares
    row["cost"] = cost
    rows.append(row)
print(len(rows), "rows")

# The bundle, with the portfolio's five columns before Price in the catalog.
bundle = (ds / "components/bundle.js").read_text()
mark = "    { key: 'price', head: 'Price', num: true, locked: true,"
assert bundle.count(mark) == 1
columns = """    { key: 'shares', head: 'Shares', num: true,
      cell: function (r) {
        if (r.shares == null) return noFigureCell();
        return h('td', { className: 'fb-num figure' }, Number(r.shares).toLocaleString('en-US'));
      } },
    { key: 'cost', head: 'Avg cost', num: true,
      cell: function (r) {
        if (r.cost == null) return noFigureCell();
        return h('td', { className: 'fb-num figure' }, money(r.cost));
      } },
    { key: 'costBasis', head: 'Cost basis', num: true,
      cell: function (r) {
        if (r.costBasis == null) return noFigureCell();
        return h('td', { className: 'fb-num figure' },
          '$' + Math.round(r.costBasis).toLocaleString('en-US'));
      } },
    { key: 'marketValue', head: 'Market value', num: true,
      cell: function (r) {
        if (r.marketValue == null) return noFigureCell();
        return h('td', { className: 'fb-num figure' },
          '$' + Math.round(r.marketValue).toLocaleString('en-US'));
      } },
    { key: 'weight', head: 'Weight', num: true,
      cell: function (r) {
        if (r.weight == null) return noFigureCell();
        return h('td', { className: 'fb-num figure' }, fixed(r.weight * 100, 1) + '%');
      } },
    { key: 'gainValue', head: 'Gain', num: true,
      cell: function (r) {
        if (r.gainValue == null) return noFigureCell();
        var shown = Math.round(Math.abs(r.gainValue));
        var sign = shown === 0 ? '' : r.gainValue > 0 ? '+' : '\u2212';
        return h('td', { className: 'fb-num figure' }, sign + '$' + shown.toLocaleString('en-US'));
      } },
    { key: 'gain', head: 'Gain %', num: true,
      cell: function (r) {
        if (r.gain == null) return noFigureCell();
        var shown = Math.abs(r.gain * 100).toFixed(1);
        var sign = shown === '0.0' ? '' : r.gain > 0 ? '+' : '\\u2212';
        return h('td', { className: 'fb-num figure' }, sign + shown + '%');
      } },
"""
bundle = bundle.replace(mark, columns + mark)
assert "function noFigureCell" in bundle and "function fixed" in bundle

fonts = (ds / "fonts/fonts.css").read_text()


def inline_font(match: re.Match[str]) -> str:
    data = (ds / "fonts" / match.group(1)).read_bytes()
    return "url(data:font/woff2;base64," + base64.b64encode(data).decode() + ")"


fonts = re.sub(r"url\(['\"]?\.?/?([\w.-]+\.woff2)['\"]?\)", inline_font, fonts)
assert "woff2;base64" in fonts
page = (static / "index.html").read_text()
page_css = page[page.index("<style>") + len("<style>") : page.index("</style>")]
css = "\n".join(
    [
        fonts,
        (ds / "tokens/tokens.css").read_text(),
        (ds / "components/bundle.css").read_text(),
        page_css,
        (here / "mock.css").read_text(),
    ]
)


def script(text: str) -> str:
    return "<script>\n" + text.replace("</script", "<\\/script") + "\n</script>"


html = "\n".join(
    [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Fairband mockup: the Portfolio page</title>",
        "<style>",
        css,
        "</style>",
        "</head>",
        "<body>",
        '<div class="mock-wrap">',
        '<div id="mock-ctl"></div>',
        '<main class="app-page">',
        '  <div id="header"></div>',
        '  <section id="portfolio"></section>',
        '  <section id="screen"></section>',
        "</main>",
        "</div>",
        script((static / "vendor/react.production.min.js").read_text()),
        script((static / "vendor/react-dom.production.min.js").read_text()),
        script(bundle),
        script(
            "window.MOCK_ROWS = "
            + json.dumps(rows)
            + ";\nwindow.MOCK_CASH = "
            + json.dumps(CASH)
            + ";\nwindow.MOCK_TODAY = "
            + json.dumps(rows[0]["priceDate"])
            + ";"
        ),
        script((here / "mock.js").read_text()),
        "</body>",
        "</html>",
    ]
)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(html)
print(out, len(html) // 1024, "KB")
