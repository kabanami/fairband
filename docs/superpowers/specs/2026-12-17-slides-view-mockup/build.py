"""Build the mockup of the Research tab's Slides view: one self-contained page.

    python -I build.py <repo> <video bundle.json> <fields.json> <out.html>

The page's own fonts, tokens, styles, React and components, with one company's report and stored
figures (read from the video repository's ingested bundle, so no call goes to the running server)
and the slide fields an agent would write (the fields file, with the report's own levels under
its key `_record`). Throwaway code. The page holds vendor data
and a report on file: write it outside the repository or into a folder git ignores.
"""

import base64
import json
import re
import sys
from pathlib import Path

repo, bundle_path, fields_path, out = (Path(a) for a in sys.argv[1:5])
here = Path(__file__).parent
static = repo / "src/fairband/web/static"
ds = static / "design-system"

bundle = json.loads(bundle_path.read_text())
fields = json.loads(fields_path.read_text())
report = bundle["report"]
record = fields["_record"]
appendix = report["appendixA"]
snapshot = appendix["snapshot"]

# Each cited figure of the report with its footnote: the hover of a figure on a slide.
notes = {r["ref"]: f"[{r['n']}] {r['source']}" for r in report["references"]}
sources: dict[str, str] = {}
for section in report["sections"]:
    for part in section["parts"]:
        if isinstance(part, dict):
            sources.setdefault(part["cite"].lstrip("+"), notes.get(part["ref"], part["ref"]))


def slim(table: dict) -> dict:
    return {
        "name": table["name"],
        "columns": table["columns"],
        "rows": {
            row["name"]: {"unit": row["unit"], "cells": [c["value"] for c in row["cells"]]}
            for row in table["rows"]
        },
    }


tables = {t["name"]: slim(t) for t in bundle["financialTables"]["body"]["tables"]}

# The price a calendar quarter each, with the band in force at the quarter's end (charts.js).
closes = bundle["priceHistory"]["body"]["closes"]
marks = bundle["bandHistory"]["body"]["points"]
quarters: dict[str, dict] = {}
for c in closes:
    year, month = int(c["date"][:4]), int(c["date"][5:7])
    q = (month - 1) // 3 + 1
    end = f"{year}-{['03-31', '06-30', '09-30', '12-31'][q - 1]}"
    close = c["close"]["value"] if isinstance(c["close"], dict) else c["close"]
    quarters[f"{year}-Q{q}"] = {"period": f"Q{q} {str(year)[2:]}", "end": end, "price": close}
band = []
for q in quarters.values():
    held = [m for m in marks if m["day"] <= q["end"]]
    point = held[-1] if held else None
    band.append(
        {
            "period": q["period"],
            "price": q["price"],
            "fairLow": point["fairLow"] if point else None,
            "fairHigh": point["fairHigh"] if point else None,
        }
    )

# The trailing P/E, the last reading of each month.
pe = bundle["multiplesHistory"]["body"]["pe"]
monthly: dict[str, dict] = {}
for p in pe["points"]:
    monthly[p["day"][:7]] = {"period": p["day"][:7], "value": p["value"]}

grid = next(s["body"] for s in bundle["sensitivities"] if s["body"]["id"] == record["grid"])
research = bundle["research"]["body"]
company = bundle["company"]["company"]

data = {
    "company": {k: company[k] for k in ("symbol", "name", "exchange", "sector", "industry")},
    "phase": record["phase"],
    "moat": record["moat"],
    "report": {
        "stance": record["stance"],
        "mode": report["mode"],
        "revision": report["revision"],
        "createdAt": report["createdAt"],
        "actor": report["actor"],
        "principal": report["principal"],
        "references": len(report["references"]),
    },
    "snapshot": {k: snapshot[k] for k in ("dataDate", "priceDate", "validUntil", "price")},
    # The reviewed value and its levels as the report cites them; the trim level is not cited in
    # the report and is the policy's multiple of the value at the time.
    "value": {
        "mechanical": appendix["bridge"]["mechanicalValue"],
        "reviewed": appendix["bridge"]["reviewedValue"],
        "buy": record["buy"],
        "fairLow": record["fairLow"],
        "fairHigh": record["fairHigh"],
        "trim": record["trimMultiple"] * appendix["bridge"]["reviewedValue"],
        "bridge": appendix["bridge"]["lines"],
    },
    "tables": tables,
    "band": band,
    "pe": {"series": list(monthly.values()), "average": pe["stats"]["avg10y"]["value"]},
    "grid": {
        k: grid[k]
        for k in ("title", "rowWords", "colWords", "cells", "current", "rowLabel", "colLabel")
    },
    "kill": [
        {"id": k["id"], "text": k["text"], "state": k["state"]} for k in research["killCriteria"]
    ],
    "sources": sources,
    "aliases": record["aliases"],
    "statsLabel": record["statsLabel"],
    "fields": fields,
}

# A segment each: the newest quarter's revenue, the growth on the year before in each quarter on
# file, the change of that growth in points and its word (the video repository's rule: a change
# of 1.5 points or more either way, and growth of 5% or more to accelerate).
seg_quarters = bundle["quarterlySegments"]
newest_quarter = seg_quarters[-1]
groups = []
for division in newest_quarter["divisions"]:
    rows = []
    for seg in newest_quarter["segments"]:
        if seg.get("parentSegment") != division["name"]:
            continue
        growth = []
        for q in seg_quarters:
            hit = next((x for x in q["segments"] if x["name"] == seg["name"]), None)
            growth.append(round(hit["yoyGrowth"] * 100, 1) if hit else None)
        shift = round(growth[-1] - growth[-2], 1) if growth[-2] is not None else None
        if growth[-1] < 0:
            word = "Declining"
        elif shift is not None and shift <= -1.5:
            word = "Decelerating"
        elif shift is not None and shift >= 1.5 and growth[-1] >= 5:
            word = "Accelerating"
        else:
            word = "Steady"
        rows.append(
            {
                "name": seg["name"],
                "revenue": seg["revenue"] / 1e6,
                "growth": growth,
                "shift": shift,
                "word": word,
            }
        )
    groups.append(
        {
            "name": division["name"],
            "revenue": division["revenue"] / 1e6,
            "growth": round((division["revenue"] / division["priorYearRevenue"] - 1) * 100, 1),
            "margin": round(division["operatingMargin"] * 100, 1),
            "marginBefore": round(division["priorYearOperatingMargin"] * 100, 1),
            "rows": rows,
        }
    )
data["segments"] = {
    "periods": [f"{q['quarter']} {q['year']}" for q in seg_quarters],
    "groups": groups,
}
# The stored quarters: revenue, the operating margin, the reported EPS, and the analysts' average
# revenue for the quarter. No estimate of EPS: the analysts' EPS is on the company's adjusted
# basis and the stored EPS is the reported one.
estimate = {q["period"]: q for q in bundle["estimates"]["body"]["quarters"]}
data["quarters"] = [
    {
        "period": f"{q['fiscalPeriod']} {str(q['fiscalYear'])[2:]}",
        "label": f"{q['fiscalPeriod']} fiscal {q['fiscalYear']}",
        "revenue": q["revenue"]["value"],
        "margin": q["operatingIncome"]["value"] / q["revenue"]["value"],
        "eps": q["epsDiluted"]["value"],
        "estimate": estimate[q["period"]]["revenue"]["value"] if q["period"] in estimate else None,
    }
    for q in bundle["quarters"]["body"]["quarters"]
]
# The analysts' earnings a share for the next twelve months, as the report's value reads them.
data["value"]["ntmEps"] = float(fields["valuation"]["inputs"][0]["figure"].lstrip("$"))

fonts = (ds / "fonts/fonts.css").read_text()


def inline_font(match: re.Match[str]) -> str:
    font = (ds / "fonts" / match.group(1)).read_bytes()
    return "url(data:font/woff2;base64," + base64.b64encode(font).decode() + ")"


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
        "<title>Fairband mockup: the Research tab's Slides view</title>",
        "<style>",
        css,
        "</style>",
        "</head>",
        "<body>",
        '<div id="mock"></div>',
        script((static / "vendor/react.production.min.js").read_text()),
        script((static / "vendor/react-dom.production.min.js").read_text()),
        script((ds / "components/bundle.js").read_text()),
        script("window.MOCK = " + json.dumps(data, separators=(",", ":")) + ";"),
        script((here / "mock.js").read_text()),
        "</body>",
        "</html>",
    ]
)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(html, encoding="utf-8")

# The mockup's own number check: each figure of a slide field that the report does not cite.
number = re.compile(r"[−-]?\$?\d[\d,]*(?:\.\d+)?(?:%|x| billion| million| points| years)?")
missing: list[str] = []


def walk(node: object) -> None:
    if isinstance(node, str):
        for found in number.findall(node):
            bare = found.strip()
            if re.fullmatch(r"\d{4}|\d{1,2}|20\d\d-\d\d(-\d\d)?", bare) or bare in sources:
                continue
            if bare not in missing:
                missing.append(bare)
    elif isinstance(node, dict):
        for key, value in node.items():
            if not key.startswith("_"):
                walk(value)
    elif isinstance(node, list):
        for value in node:
            walk(value)


walk(fields)
print(out, len(html) // 1024, "KB;", len(sources), "cited figures in the report")
print("figures of the slide fields the report does not cite in that form:", missing or "none")
