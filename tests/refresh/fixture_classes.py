"""The share classes of the full-refresh tests (spec 2026-12-02 share classes, 5.2 to 5.4): the
universe of ``fixture_universe`` as the default screener answer, and a wider answer of the same
rows and eight more, each at a market cap of $3 billion and served every answer ``company`` gives:

- ACME.B, Acme Corp Class B: ACME's CIK and statements, the dividend 0.50 and the price 90:
  linked;
- AXLE.A, Axle Corp Class A: AXLE's, at the price 150,000: ``share class``, by the price;
- KRONZ, Kron Corp: KRON's, the dividend 0 and the price 20: ``share class``, by the price;
- MILD.B, Mild Corp Class B: MILD's, the dividend 3.53 against MILD's 2.36: ``share class``, by
  the dividend;
- NEWT.A, Newt Corp Class A: NEWT's, its annual income statement an empty list: ``share class``,
  by the statements;
- LONE.B, Lone Corp Class B: the CIK 1999, which no company holds: ``share class``, its company
  not in the universe;
- ACMEW, Acme Corp Warrants, and ACME-PA, Acme Corp Preferred A: not recorded, each meeting the
  name rule.

The six admitted companies' profiles hold the CIKs 1001 to 1006, in FMP's ten-digit form (FIRB's
1006), the price 100, the ``averageVolume`` 1,000,000 and the ``lastDividend`` 0.50, but KRON's 0
and MILD's 2.36. A class takes its company's profile with the changes above. Every ticker's quote
holds its profile's price. The router keys each answer by the symbol in FMP's form (``ACME-B``), as
the request names it.
"""

import json
from typing import Any

from fixture_universe import ADMITTED, SCREENER, B, company, listing, serve_universe
from vendor_double import Router

from fairband.vendors.fmp import to_fmp_symbol

CIKS = {
    "ACME": "1001",
    "AXLE": "1002",
    "KRON": "1003",
    "MILD": "1004",
    "NEWT": "1005",
    "FIRB": "1006",
}
LINKED = "ACME.B"
SHARE_CLASS = ("AXLE.A", "KRONZ", "MILD.B", "NEWT.A", "LONE.B")
WIDER = [
    listing("ACME-B", 3 * B, companyName="Acme Corp Class B"),
    listing("AXLE-A", 3 * B, companyName="Axle Corp Class A"),
    listing("KRONZ", 3 * B, companyName="Kron Corp"),
    listing("MILD-B", 3 * B, companyName="Mild Corp Class B"),
    listing("NEWT-A", 3 * B, companyName="Newt Corp Class A"),
    listing("LONE-B", 3 * B, companyName="Lone Corp Class B"),
    listing("ACMEW", 3 * B, companyName="Acme Corp Warrants"),
    listing("ACME-PA", 3 * B, companyName="Acme Corp Preferred A"),
]
_DIVIDENDS = {"KRON": 0.0, "MILD": 2.36}
_PRICE = 100.0
_DIVIDEND = 0.50
_VOLUME = 1_000_000


def serve_classes(router: Router) -> None:
    """Serve the default answer and every admitted company's answers as ``serve_universe`` does,
    the six profiles with their CIKs, and the wider answer with the eight classes' answers."""
    serve_universe(router)
    for symbol in ADMITTED:
        serve_ticker(router, symbol, symbol, _DIVIDENDS.get(symbol, _DIVIDEND), _PRICE)
    serve_ticker(router, "ACME.B", "ACME", _DIVIDEND, 90.0)
    serve_ticker(router, "AXLE.A", "AXLE", _DIVIDEND, 150_000.0)
    serve_ticker(router, "KRONZ", "KRON", 0.0, 20.0)
    serve_ticker(router, "MILD.B", "MILD", 3.53, _PRICE)
    serve_ticker(router, "NEWT.A", "NEWT", _DIVIDEND, _PRICE)
    router.symbol_bodies[("income-annual", "NEWT-A")] = b"[]"
    serve_ticker(router, "LONE.B", "ACME", _DIVIDEND, _PRICE, cik="1999")
    router.bodies["screener-wide"] = answer([*SCREENER, *WIDER])


def serve_ticker(
    router: Router,
    symbol: str,
    of: str,
    dividend: float,
    price: float,
    cik: str | None = None,
) -> None:
    """Serve ``symbol`` the answers of the admitted company ``of``, its CIK (else ``cik``), its
    profile with ``dividend``, ``price`` and the volume 1,000,000, and a quote at ``price``."""
    fmp = to_fmp_symbol(symbol)
    answers = {
        endpoint: body.replace(of.encode(), fmp.encode()) for endpoint, body in company(of).items()
    }
    number = int(CIKS[of] if cik is None else cik)
    profile = _changed(answers["profile"], cik=f"{number:010d}", price=price)
    profile = _changed(profile, lastDividend=dividend, averageVolume=_VOLUME)
    answers |= {"profile": profile, "quote": _changed(answers["quote"], price=price)}
    for endpoint, body in answers.items():
        router.symbol_bodies[(endpoint, fmp)] = body


def answer(rows: list[dict[str, Any]]) -> bytes:
    """A screener answer of ``rows``."""
    return json.dumps(rows).encode()


def _changed(body: bytes, **fields: Any) -> bytes:
    """A one-item answer with ``fields`` changed."""
    [row] = json.loads(body)
    return json.dumps([{**row, **fields}]).encode()
