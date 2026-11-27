"""The record's day's change (spec 2026-11-27 automatic refresh, 4.6 point 4): with no live price
the Screen's Day column shows the change the company's newest stored quote carries, where that
quote's price is the row's, as the company page's head reads it (``company_api._quote``).

A quote's change is no observation: it lives in the stored answer's payload alone. So
``record_quotes`` finds each company's newest stored quote through its ``quote`` observations of
the field ``price`` with no period (``store.observations.newest_response_id``), one company at a
time, then reads each answer they cite once: a full or scoped refresh stores one ``quote`` answer
a company, under its symbol; a price refresh stores a ``batch-quote`` answer for up to 100
companies under no symbol, which the observations alone tie to each. The company's row of the
answer is found in either form of its symbol (``page_fmp.quote_row``) and read as the company
page's head reads it (``page_fmp.head_quote``): a quote with no number for its price or its change
is none.
"""

import json
import sqlite3
from collections.abc import Sequence
from typing import Any

from fairband.schedule.prices import Quote
from fairband.store.observations import newest_response_id
from fairband.store.vendor import response_payload
from fairband.vendors import page_fmp


def record_quotes(conn: sqlite3.Connection, symbols: Sequence[str]) -> dict[str, Quote]:
    """Each of ``symbols``' newest stored quote, its price and its change, by symbol; a company
    with none stored, or whose stored row gives no number for either, is left out."""
    cited: dict[int, list[str]] = {}
    for symbol in symbols:
        found = newest_response_id(conn, symbol, "quote", "price")
        if found is not None:
            cited.setdefault(found, []).append(symbol)
    quotes: dict[str, Quote] = {}
    for response_id, named in cited.items():
        payload = _parsed(response_payload(conn, response_id))
        for symbol in named:
            head = page_fmp.head_quote(page_fmp.quote_row(payload, symbol))
            price, change = head["price"], head["change"]
            if price is not None and change is not None:
                quotes[symbol] = Quote(float(price), float(change))
    return quotes


def _parsed(text: str | None) -> Any:
    """A stored payload parsed; ``None`` without one, or when it does not parse."""
    try:
        return None if text is None else json.loads(text)
    except ValueError:
        return None
