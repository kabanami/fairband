"""A census of the cases the three routes' words must cover, on the scratch server (reads only).

    python -I census.py <out.json>
"""

import collections
import json
import sys
import urllib.request

BASE = "http://127.0.0.1:8499/api/"


def get(path: str):
    request = urllib.request.Request(BASE + path, headers={"X-Fairband-Request": "1"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)


rows = get("screen?sort=ticker&dir=asc")["rows"]
wanted = [r for r in rows if r["phase"] in (1, 2, 3, 6) or r["route"] in ("revenue-growth", "decline", "start-up")]
print(len(wanted), "rows", flush=True)
cases = collections.Counter()
examples = collections.defaultdict(list)
bad = []
seen_company = set()


def note(case: str, symbol: str) -> None:
    cases[case] += 1
    if len(examples[case]) < 6:
        examples[case].append(symbol)


def close(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


for i, row in enumerate(wanted):
    symbol = row["ticker"]
    try:
        answer = get(f"companies/{symbol}/page/valuation")
    except Exception as error:  # noqa: BLE001
        bad.append((symbol, f"read failed: {error}"))
        continue
    s = answer["steps"]
    value = answer["value"]
    stage = answer["stage"]["inForce"]
    if s is None:
        note(f"no steps | {stage} | {(value['refusal'] or '')[:45]}", symbol)
        continue
    route = s["route"]
    note(f"{route} | steps", symbol)
    if route in ("mature-growth", "mature-stable"):
        continue
    if s["currency"] != "USD":
        note(f"{route} | currency not USD", symbol)
    if s.get("committedShares"):
        note(f"{route} | committed shares", symbol)
    if s.get("outside"):
        note(f"{route} | value outside", symbol)
    if answer["bridge"]:
        note(f"{route} | overrides in the bridge", symbol)
    years = s["years"]
    if years:
        total = s["yearsToday"] + s["terminalToday"]
        if not close(total, s["firmValue"]):
            bad.append((symbol, f"sum {total} against firm value {s['firmValue']}"))
        carried = 0.0
        for y in years:
            ebit = y["ebit"]
            if ebit < 0:
                tax = 0.0
                carried += -ebit
            else:
                tax = max(0.0, ebit - carried) * s["taxRate"]
                carried = max(0.0, carried - ebit)
            if not close(tax, y["tax"], 1e-6) and abs(tax - y["tax"]) > 1.0:
                bad.append((symbol, f"tax of year {y['year']}: walked {tax}, stored {y['tax']}"))
                break
        if any(y["ebit"] < 0 for y in years):
            note(f"{route} | a year with a loss", symbol)
        if years[-1]["carried"] > 0 or carried > 0:
            note(f"{route} | the loss outlasts year 9", symbol)
        if any(y["fcff"] < 0 for y in years):
            note(f"{route} | a year with negative free cash flow", symbol)
        if all(y["fcff"] < 0 for y in years):
            note(f"{route} | every year negative free cash flow", symbol)
    if route == "start-up":
        if s["reason"] is not None:
            note(f"start-up | reason: {s['reason'][:40]}", symbol)
        elif not years:
            note("start-up | no years and no reason", symbol)
        else:
            if not close(s["firmValue"], s["evPrice"], 1e-5):
                bad.append((symbol, f"firm {s['firmValue']} against EV {s['evPrice']}"))
        if s["evPrice"] is not None and s["evPrice"] <= 0:
            note("start-up | the net cash covers the price", symbol)
        if s["burn"] is None:
            note("start-up | not burning or no burn figure", symbol)
        if s["burnCoverYears"] is None and s["burn"] is not None:
            note("start-up | burn with no cover", symbol)
        if not s["cashKnown"]:
            note("start-up | cash unknown", symbol)
        if s["revenue0"] == 0:
            note("start-up | no revenue at all", symbol)
        if (s["operatingIncome0"] or 0) >= 0:
            note("start-up | trailing operating profit not negative", symbol)
        if s["moat"] == "Wide":
            note("start-up | Wide moat", symbol)
        continue
    # the two valued routes
    if s["valued"]:
        if value["reviewed"] is None or not close(s["value"], value["reviewed"], 1e-9):
            bad.append((symbol, f"steps value {s['value']} against {value['reviewed']}"))
    else:
        note(f"{route} | refused, steps kept: {(value['refusal'] or '')[:40]}", symbol)
        if s["value"] > 0:
            bad.append((symbol, f"refused with a positive steps value {s['value']}"))
    sources = [y["growthSource"] for y in years]
    for t in (2, 3):
        if sources[t - 1] == "held":
            note(f"{route} | year {t} held (no analysts' growth)", symbol)
    if any(years[i + 1]["revenue"] <= years[i]["revenue"] for i in range(len(years) - 1)):
        note(f"{route} | a year whose next revenue is not higher", symbol)
    if route == "revenue-growth":
        note(f"revenue-growth | hold source {s['holdSource']}", symbol)
        note(f"revenue-growth | ramp {s['ramp']}", symbol)
        note(f"revenue-growth | moat {s['moat']}", symbol)
        note(f"revenue-growth | sales to capital {s['salesToCapitalUsed']}", symbol)
        if s["heldRate"] < s["terminalGrowth"]:
            note("revenue-growth | held rate below the terminal growth", symbol)
        if s["marginStart"] > s["targetMargin"]:
            note("revenue-growth | trailing margin above the target", symbol)
        if s["targetMargin"] <= 0:
            note("revenue-growth | target margin not positive", symbol)
        if s["convergenceYear"] != 10 or s["runway"] != 10 or s["holdYears"] != 5:
            note("revenue-growth | years not 5, 5, 10", symbol)
        if years[-1]["ebit"] <= 0:
            note("revenue-growth | year 10 operating profit not positive", symbol)
        if s["equity"] <= 0:
            note("revenue-growth | owners' part not positive", symbol)
        if s["minority"]:
            note("revenue-growth | minority interest", symbol)
    else:
        note(f"decline | consensus years {s['consensusYears']}", symbol)
        if s["onTrend"]:
            note("decline | on the trend (no usable consensus)", symbol)
        note(f"decline | margin {s['marginUsed']}", symbol)
        if s["margin"] <= 0:
            note("decline | margin not positive", symbol)
        note(f"decline | sales to capital {s['salesToCapitalUsed']}", symbol)
        if s["declineRate"] == 0:
            note("decline | decline rate zero", symbol)
        if s["floor"] is None:
            note("decline | no floor figure", symbol)
        elif s["floorApplies"]:
            note("decline | the floor applies", symbol)
        elif s["floor"] > 0:
            note("decline | floor positive, below the going concern", symbol)
        if s["pi"] is None:
            note(f"decline | no chance of distress: {s['ratingNote']}", symbol)
        elif s["rating"] is None:
            note(f"decline | no rating, pi {s['pi']}: {s['ratingNote']}", symbol)
        else:
            note(f"decline | rated {s['rating']}", symbol)
            if (s["ratingEbit"] or 0) <= 0:
                note("decline | rated on an operating profit not above zero", symbol)
        if s["distress"] == 0:
            note("decline | distress-sale value zero", symbol)
        if s["goingConcern"] <= 0:
            note("decline | going concern not positive", symbol)
        if any(y["growth"] > 0 for y in years):
            note("decline | a year that grows", symbol)
        if all(y["growth"] >= 0 for y in years):
            note("decline | no year falls", symbol)
        if s["minority"]:
            note("decline | minority interest", symbol)
    if (i + 1) % 50 == 0:
        print(i + 1, "read", flush=True)

out = {
    "rows": len(wanted),
    "cases": dict(sorted(cases.items())),
    "examples": {k: v for k, v in sorted(examples.items())},
    "bad": bad,
}
with open(sys.argv[1], "w") as handle:
    json.dump(out, handle, indent=1)
print("done:", len(bad), "bad")
