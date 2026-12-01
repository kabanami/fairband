"""The results check (spec 2026-11-27 automatic refresh, 4.4): between two full refreshes, the
companies of the universe with new results, found in FMP's list of filings and confirmed by a probe
of their statements; and the check's rules, which call nothing and read no clock.

The check is due when ``CHECK_EVERY`` (60 minutes) passed since the last one ended. It asks FMP's
``sec-filings-financials`` for New York's dates from the day the last check ended, at most
``DAYS_BACK`` (7) days back, to today (``window``), in pages of ``PAGE_ROWS`` (1,000) rows from
page 0 until a page holds fewer, ``MAX_PAGES`` (40) at most. Each row names a symbol in FMP's form
(``BRK-B``, which the store holds as ``BRK.B``), a form and ``acceptedDate``, the time the SEC
accepted the filing on New York's clock, ``YYYY-MM-DD HH:MM:SS``, whose text order is its time
order. A company of the latest universe whose newest filing was accepted later than the newest one
already handled for it is a candidate, with that filing (``new_candidates``); a row with no symbol,
no form or no such time is passed over.

A filing is not yet a statement: FMP builds the statements from it within a day and writes the
period again when the 10-Q follows. So the check probes a candidate with the newest
``PROBE_ROWS`` (2) rows of its quarterly and of its annual income statement, two calls. A probe
confirms the candidate where it holds a period the store does not hold, or a held period with a
later filing date or accepted date than the stored row's (``confirms``). A check probes
``PROBES_A_CHECK`` (150) companies at most, the longest waiting first; the others wait for the next
check. Every candidate is probed once at least: one not confirmed is dropped once it was probed and
``DROP_AFTER`` (72 hours) passed since the SEC accepted its filing (``past_drop``), and the next
full refresh covers it.

The check ends by starting one scoped refresh of the confirmed companies, but those with a claimed
work item: a refresh with new data makes an agent's report on the older data fail at its submit, so
such a company stays confirmed and out of the refresh until its item is done, declined or dropped.
The checks and the candidates are stored (``fairband.store.results``), so a restart loses none.
"""

from collections.abc import Collection, Mapping, Sequence
from datetime import UTC, date, datetime, timedelta
from typing import Any, TypeIs

from fairband.schedule.session import NEW_YORK
from fairband.store.results import CheckRow
from fairband.vendors.fmp import FILINGS_FINANCIALS_LIMIT, to_fmp_symbol

# The rows of a full page, as ``Fmp.filings_with_financials`` asks for them; a page with fewer is
# the last.
PAGE_ROWS = FILINGS_FINANCIALS_LIMIT
# The pages a check reads at most, 40,000 rows; one day of the November season held about 2,500.
MAX_PAGES = 40
# A check asks FMP at most this many days back from New York's today.
DAYS_BACK = 7
# A check is due this long after the last one ended.
CHECK_EVERY = timedelta(minutes=60)
# A probed candidate not confirmed is dropped this long after the SEC accepted its filing.
DROP_AFTER = timedelta(hours=72)
# The newest rows of each income statement, quarterly and annual, that a probe asks for.
PROBE_ROWS = 2
# The companies a check probes at most.
PROBES_A_CHECK = 150

# FMP's ``acceptedDate``: New York's clock.
_ACCEPTED = "%Y-%m-%d %H:%M:%S"


def window(last: CheckRow | None, now: datetime) -> tuple[date, date]:
    """New York's first and last dates the check at ``now`` asks FMP for: from the day the
    ``last`` check ended, or ``DAYS_BACK`` days back where there is none or it ended before that,
    to today."""
    today = now.astimezone(NEW_YORK).date()
    earliest = today - timedelta(days=DAYS_BACK)
    if last is None:
        return earliest, today
    return max(last.finished_at.astimezone(NEW_YORK).date(), earliest), today


def new_candidates(
    rows: Sequence[object], universe: Collection[str], newest: Mapping[str, str]
) -> list[tuple[str, str, str]]:
    """The candidates in FMP's ``rows``, ordered by symbol: for each symbol of ``universe`` the
    rows name in FMP's form, its newest filing accepted later than ``newest[symbol]``, the newest
    already handled, as ``(symbol, acceptedDate, formType)``. A row that is no object, or has no
    symbol, no form or no ``acceptedDate`` of the form ``YYYY-MM-DD HH:MM:SS``, is passed over."""
    by_fmp = {to_fmp_symbol(symbol): symbol for symbol in universe}
    found: dict[str, tuple[str, str]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        fmp_symbol, form, accepted = row.get("symbol"), row.get("formType"), row.get("acceptedDate")
        if not isinstance(fmp_symbol, str) or fmp_symbol not in by_fmp:
            continue
        if not isinstance(form, str) or not form or not _accepted(accepted):
            continue
        symbol = by_fmp[fmp_symbol]
        handled = newest.get(symbol)
        if handled is not None and accepted <= handled:
            continue
        if symbol not in found or accepted > found[symbol][0]:
            found[symbol] = (accepted, form)
    return [(symbol, *found[symbol]) for symbol in sorted(found)]


def confirms(probe: object, stored: Sequence[Mapping[str, Any]]) -> bool:
    """Whether ``probe``, the newest rows of a statement as FMP answers them, shows results the
    store lacks over ``stored``, the rows of that statement it holds: a row whose ``date`` no
    stored row has, or whose ``filingDate`` or ``acceptedDate`` is later than that of the stored
    row of its ``date``, where both are text. An answer that is no list, and a row with no
    ``date``, confirm nothing."""
    if not isinstance(probe, list):
        return False
    held = {row.get("date"): row for row in stored}
    for row in probe:
        if not isinstance(row, dict) or not isinstance(row.get("date"), str):
            continue
        before = held.get(row["date"])
        if before is None:
            return True
        if _later(row, before, "filingDate") or _later(row, before, "acceptedDate"):
            return True
    return False


def past_drop(accepted_at: str, now: datetime) -> bool:
    """Whether ``now`` is ``DROP_AFTER`` or more after ``accepted_at``, a time of New York's clock
    of the form ``new_candidates`` keeps."""
    accepted = datetime.strptime(accepted_at, _ACCEPTED).replace(tzinfo=NEW_YORK)
    return now.astimezone(UTC) - accepted.astimezone(UTC) >= DROP_AFTER


def _accepted(value: object) -> TypeIs[str]:
    """Whether ``value`` is a time of the form ``YYYY-MM-DD HH:MM:SS``, padded, whose text order is
    its time order."""
    if not isinstance(value, str):
        return False
    try:
        return datetime.strptime(value, _ACCEPTED).strftime(_ACCEPTED) == value
    except ValueError:
        return False


def _later(row: Mapping[str, Any], before: Mapping[str, Any], key: str) -> bool:
    """Whether ``row``'s ``key`` is later than ``before``'s, both text of one form."""
    new, old = row.get(key), before.get(key)
    return isinstance(new, str) and isinstance(old, str) and new > old
