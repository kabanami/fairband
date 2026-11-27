"""Build the meter specimen sheet: three meter designs with the band's word, no colour.

Usage: meters_build.py <repo> <data dir> <out html>
Throwaway code. The sheet names real companies and their price ÷ value, so write it outside the
repository.
"""

import base64
import json
import re
import sys
from pathlib import Path

repo, mock, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
here = Path(__file__).parent
ds = repo / "src/fairband/web/static/design-system"

# One real company for each state the meter must show.
WANTED = ["AVGO", "ADBE", "MSFT", "CRM", "AAPL", "AMD"]
screen = json.loads((mock / "screen.json").read_text())
by_ticker = {r["ticker"]: r for r in screen["rows"]}
rows = []
for ticker in WANTED:
    r = by_ticker[ticker]
    v = r["fairValue"]
    rows.append(
        {
            "ticker": ticker,
            "name": r["name"],
            "ratio": r["price"] / v,
            "band": r["designation"],
            "edges": [r["buyLevel"] / v, r["fairLow"] / v, r["fairHigh"] / v, r["trimLevel"] / v],
        }
    )
for r in rows:
    print(r["ticker"], round(r["ratio"], 2), r["band"], [round(e, 2) for e in r["edges"]])

fonts = (ds / "fonts/fonts.css").read_text()


def inline_font(match: re.Match[str]) -> str:
    data = (ds / "fonts" / match.group(1)).read_bytes()
    return "url(data:font/woff2;base64," + base64.b64encode(data).decode() + ")"


fonts = re.sub(r"url\(['\"]?\.?/?([\w.-]+\.woff2)['\"]?\)", inline_font, fonts)
tokens = (ds / "tokens/tokens.css").read_text()

CSS = (here / "meters.css").read_text()
JS = (here / "meters.js").read_text()

html = "\n".join(
    [
        "<!DOCTYPE html>",
        '<html lang="en" data-theme="dark">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Fairband mockup: three meters for Price vs value</title>",
        "<style>",
        fonts,
        tokens,
        CSS,
        "</style>",
        "</head>",
        "<body>",
        '<div id="sheet"></div>',
        "<script>",
        "window.METER_ROWS = " + json.dumps(rows) + ";",
        JS,
        "</script>",
        "</body>",
        "</html>",
    ]
)
out.write_text(html)
print(out, len(html) // 1024, "KB")
