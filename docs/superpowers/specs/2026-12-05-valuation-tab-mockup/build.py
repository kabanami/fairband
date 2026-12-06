"""Build the Valuation tab's mockup: one self-contained HTML file. A throwaway.

    python -I build.py <repo> <detail.json> <overrides.json> <logo file or ''> <logo type> \
        <out.html> <the day the held review was made, ISO>

The page holds the app's own fonts, tokens, components and styles, and one company's stored
figures. It holds vendor data: write it outside the repository or into a folder git ignores.
The mockup draws a Mature Growth company with a held review, and of the applied overrides it
draws the runway return, the committed shares and the value outside the business alone.
"""

import base64
import json
import re
import sys
from pathlib import Path

repo, detail_path, overrides_path, logo_path, logo_type, out = sys.argv[1:7]
static = Path(repo) / "src/fairband/web/static"
ds = static / "design-system"
here = Path(__file__).parent


def fonts() -> str:
    css = (ds / "fonts/fonts.css").read_text()

    def inline(match: re.Match[str]) -> str:
        name = match.group(1).split("/")[-1]
        data = base64.b64encode((ds / "fonts" / name).read_bytes()).decode()
        return f"url(data:font/woff2;base64,{data})"

    return re.sub(r"url\(['\"]?([^'\")]+\.woff2)['\"]?\)", inline, css)


def app_css() -> str:
    page = (static / "index.html").read_text()
    return page[page.index("<style>") + len("<style>") : page.index("</style>")]


def script(text: str) -> str:
    return text.replace("</script", "<\\/script")


detail = json.loads(Path(detail_path).read_text())
overrides = json.loads(Path(overrides_path).read_text())["overrides"]
result = detail["result"]
im = result["intermediates"]
company = detail["company"]
KEYS = {"return.runway": "R", "shares.committed": "committed", "value.outside": "outside"}
applied = [o for o in overrides if o["state"] == "applied"]
unknown = [o["tag"] for o in applied if o["tag"] not in KEYS]
assert not unknown, f"the mockup does not draw these overrides: {unknown}"
logo = None
if logo_path:
    logo = f"data:{logo_type};base64," + base64.b64encode(Path(logo_path).read_bytes()).decode()
moat = detail["moatClass"]
data = {
    "name": company["name"],
    "symbol": result["symbol"],
    "line": " · ".join(
        x for x in (company["exchange"], company["sector"], company["industry"]) if x
    ),
    "logo": logo,
    "price": result["price"],
    "priceDate": result["price_date"],
    "dataDate": result["data_date"],
    "today": detail["today"],
    "flags": result["flags"],
    "moat": {
        "value": moat["class"],
        "principal": moat["source"] if moat["source"] in ("agent", "owner") else "system",
        "actor": moat.get("actor"),
        "at": moat["judgedOn"],
        "reason": moat["reason"],
    },
    "base": {
        "stage": result["phase"]["phase"],
        "r": 0.09,
        "gT": 0.03,
        "eps": im["anchor"]["ntm_eps"],
        "g2": im["path_steps"][0],
        "g3": im["path_steps"][1],
        "h2": im["charge"]["revenue_steps"][0],
        "h3": im["charge"]["revenue_steps"][1],
        "belief": im["belief"]["rate"],
        "R": im["runway_return"]["value"],
        "shares": im["shares"],
        "sbc": im["sbc_ttm"],
        "sbcBasis": "includes" if im["sbc_basis"] == "includes-sbc" else "excludes",
    },
    "overrides": [
        {
            "key": KEYS[o["tag"]],
            "value": o["new"],
            "principal": o["principal"],
            "actor": o["actor"],
            "at": o["at"][:10],
            "reason": o["reason"],
        }
        for o in applied
    ],
    "held": {"value": detail["review"]["value"], "made": sys.argv[7]},
    "stored": {"mechanical": result["value"], "reading": detail["review"]["held"]["reading"]},
}
for name in ("required_return", "terminal_growth"):
    entry = next(i for i in result["inputs"] if i["name"] == name)
    data["base"]["r" if name == "required_return" else "gT"] = entry["value"]

page = (here / "template.html").read_text()
parts = {
    "/*__FONTS__*/": fonts(),
    "/*__TOKENS__*/": (ds / "tokens/tokens.css").read_text(),
    "/*__BUNDLE_CSS__*/": (ds / "components/bundle.css").read_text(),
    "/*__APP_CSS__*/": app_css(),
    "/*__REACT__*/": script((static / "vendor/react.production.min.js").read_text()),
    "/*__REACT_DOM__*/": script((static / "vendor/react-dom.production.min.js").read_text()),
    "/*__BUNDLE_JS__*/": script((ds / "components/bundle.js").read_text()),
    "/*__DATA__*/null": script(json.dumps(data)),
}
for mark, text in parts.items():
    assert page.count(mark) == 1, mark
    page = page.replace(mark, text)
Path(out).write_text(page)
print(f"wrote {out}: {len(page):,} characters")
