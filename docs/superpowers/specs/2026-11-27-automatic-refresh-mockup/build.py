"""Build the mockup: one self-contained page, the real ScreenTable on real rows.

Usage: build.py <repo> <data dir> <out html>, with MOCK_ALL=1 for every row of the Screen.
Throwaway code. The page holds vendor data, so write it outside the repository.
"""

import base64
import json
import os
import re
import sys
from pathlib import Path

repo, mock, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
here = Path(__file__).parent
static = repo / "src/fairband/web/static"
ds = static / "design-system"

TICKERS = [
    "MSFT",
    "GOOG",
    "AMZN",
    "META",
    "NVDA",
    "AAPL",
    "AVGO",
    "QCOM",
    "CRM",
    "MU",
    "PLTR",
    "LRCX",
    "ASML",
    "TSM",
    "AMD",
    "V",
    "NOW",
    "ADSK",
    "NVO",
    "AZN",
    "NVS",
    "OMC",
    "RELX",
    "TTMI",
    "CLS",
    "ROAD",
    "RKLB",
    "SYM",
    "RELY",
    "ADBE",
    "ORCL",
    "COST",
    "KO",
    "PEP",
    "UNH",
    "NKE",
    "DIS",
    "PFE",
    "INTC",
    "CSCO",
    "TXN",
    "ACN",
    "LULU",
    "PYPL",
]


def once(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, (text.count(old), old[:60])
    return text.replace(old, new)


# The rows: the Screen's own, with the day's change from the last stored quote.
screen = json.loads((mock / "screen.json").read_text())
quotes = json.loads((mock / "quotes.json").read_text())
by_ticker = {r["ticker"]: r for r in screen["rows"]}
rows = []
if os.environ.get("MOCK_ALL"):
    TICKERS = [r["ticker"] for r in screen["rows"]]
for ticker in TICKERS:
    row = by_ticker.get(ticker)
    quote = quotes.get(ticker)
    if row is None or row.get("price") is None:
        continue
    row = dict(row)
    if quote and quote.get("previousClose"):
        row["previousClose"] = quote["previousClose"]
        row["dayChange"] = (row["price"] / quote["previousClose"] - 1) * 100
    else:
        row["dayChange"] = None
    rows.append(row)
print(len(rows), "rows")

# The bundle, with the Day column after Price and the move's direction on the price cell.
bundle = (ds / "components/bundle.js").read_text()
start = bundle.index("    { key: 'price', head: 'Price', num: true, locked: true,")
end = bundle.index("      } },\n", start) + len("      } },\n")
price_and_day = """    { key: 'price', head: 'Price', num: true, locked: true,
      cell: function (r) {
        var dir = r.priceMove ? (r.priceMove > 0 ? ' mock-up' : ' mock-down') : '';
        var day = r.dayChange == null || Math.abs(r.dayChange).toFixed(2) === '0.00' ? ''
          : r.dayChange > 0 ? ' mock-price--up' : ' mock-price--down';
        return h('td', { className: 'fb-num figure mock-price' + dir + day },
          r.priceMove ? h('span', { className: 'fb-screen__move' + dir, 'aria-hidden': 'true' },
            r.priceMove > 0 ? '\\u25B2' : '\\u25BC') : null,
          money(r.price));
      } },
    { key: 'dayChange', head: 'Day', num: true,
      cell: function (r) {
        var v = r.dayChange;
        if (v == null) {
          return h('td', { className: 'fb-num figure' },
            h('span', { className: 'fb-screen__none' }, '\\u2014'));
        }
        var shown = Math.abs(v).toFixed(2);
        var flat = shown === '0.00';
        var dir = flat ? ' mock-day--flat' : v > 0 ? ' mock-day--up' : ' mock-day--down';
        var sign = flat ? '' : v > 0 ? '+' : '\\u2212';
        return h('td', { className: 'fb-num figure mock-day' + dir }, sign + shown + '%');
      } },
"""
bundle = bundle[:start] + price_and_day + bundle[end:]

# The Price vs value cell asks the mockup for a meter first; none gives the chip of today.
at = bundle.index("{ key: 'designation', head: 'Price vs value',")
hook = "cell: function (r) {"
at = bundle.index(hook, at) + len(hook)
bundle = (
    bundle[:at]
    + "\n        if (window.MOCK && window.MOCK.meterCell) {"
    + " var meter = window.MOCK.meterCell(r); if (meter) return meter; }"
    + bundle[at:]
)

# The styles: the fonts inline, the tokens, the bundle's, the page's own block.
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
        "<title>Fairband mockup: live prices and the Day column</title>",
        "<style>",
        css,
        "</style>",
        "</head>",
        "<body>",
        '<div class="mock-wrap">',
        '<div id="mock-ctl"></div>',
        '<main class="app-page">',
        '  <div id="header"></div>',
        '  <div id="controls"></div>',
        '  <section id="screen"></section>',
        "</main>",
        "</div>",
        script((static / "vendor/react.production.min.js").read_text()),
        script((static / "vendor/react-dom.production.min.js").read_text()),
        script(bundle),
        script(
            "window.MOCK_ROWS = "
            + json.dumps(rows)
            + ";\nwindow.MOCK_LAST = "
            + json.dumps(screen.get("refresh"))
            + ";"
        ),
        script((here / "mock.js").read_text()),
        "</body>",
        "</html>",
    ]
)
out.write_text(html)
print(out, len(html) // 1024, "KB")
