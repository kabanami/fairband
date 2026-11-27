"""The live prices (spec 2026-11-27 automatic refresh, 4.2): the newest price and day's change of
each company, held in memory and never stored: no ``vendor_responses`` row, no observation.

The page asks ``GET /api/prices`` on a cycle of its own while it is shown. ``LivePrices.ask``
answers what is held at once and, where a read is due and none runs, hands a read to ``spawn``, a
daemon thread of its own, so the next ask gets the new prices. No timer runs: with no page shown,
nobody asks and no call is made.

A read asks FMP's ``batch-quote-short`` for ``symbols()``, ``QUOTE_BATCH`` symbols a call, and
once every call has answered replaces what is held whole, with the read's time and its session's
day. A symbol leaves in FMP's form and comes back in it (``BRK-B``); its quote is held under the
symbol asked (``BRK.B``). A row of a symbol not asked, with no number for its price or its change,
or with a price of zero or less, is left out. Outside the session's live window
(``Calendar.live_day``) a read calls nothing.

A read is due where: there is a client (an FMP key, and a server run without ``--no-schedule``);
the switch ``automatic`` of ``schedule.json`` is on; FMP has not refused the account; the session
is open or closed for less than 20 minutes; nothing is held, or what is held is ``price_seconds``
old or older, or another day's; and the wait a 429 set has passed. One read runs at a time.

No read raises. A ``VendorError`` of 401 (a bad or revoked key), 402 or 403 refuses the account
until the server restarts, once in the log, and what is held goes with it. One of 429 waits ``hold_s`` seconds before the next read; the read
holds nothing on the shared limiter, so no running refresh loses time. Any other, an answer that is
no list and any other error leave what is held.

What is held stands until a session after its day opens, or until a ``price`` or ``full`` run that
ended ``done`` started after the read (``superseded``, which ``serve`` answers from the store), so
its record holds newer prices; whichever comes first. Then what is held goes, and an ask inside a
session reads again. Nothing is held while the switch is off. Live prices run (``live``) where a
read could run now or prices are held: so the last session's prices stay after its close until the
day's record is stored, a server restarted in the evening shows the records, and one restarted
inside a session says live with no price yet.
"""

import logging
import math
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from types import MappingProxyType
from typing import Any, TypeIs

from fairband.schedule.session import Calendar
from fairband.schedule.values import ScheduleFile
from fairband.vendors.fmp import Fmp, to_fmp_symbol
from fairband.vendors.http import VendorError

logger = logging.getLogger("fairband.schedule")

# The symbols of one ``batch-quote-short`` call.
QUOTE_BATCH = 1000
THREAD_NAME = "fairband-prices"

# A bad or revoked key, an account the plan does not serve, a forbidden one.
_REFUSED = frozenset({401, 402, 403})
_TOO_MANY_REQUESTS = 429


def day_change(price: float, change: float) -> float | None:
    """The day's change in percent: ``change`` over the previous close, ``price - change``;
    ``None`` where that close is zero or less."""
    previous = price - change
    if previous <= 0:
        return None
    return change / previous * 100


@dataclass(frozen=True)
class Quote:
    """A company's price and its change since the previous close, as FMP quotes them."""

    price: float
    change: float


@dataclass(frozen=True)
class Held:
    """What a read stored: its time, its session's day and each company's quote under the symbol
    asked. ``NOTHING`` holds no read."""

    at: datetime | None
    day: date | None
    quotes: Mapping[str, Quote]


NOTHING = Held(None, None, MappingProxyType({}))


def _thread(work: Callable[[], None]) -> None:
    """Run ``work`` on a daemon thread of its own: a read holds no request, and no server's stop
    waits for it."""
    threading.Thread(target=work, name=THREAD_NAME, daemon=True).start()


class LivePrices:
    """The live prices the server holds (see the module docstring). ``symbols`` gives the
    companies to read, ``calendar`` the session's calendar, ``values`` the schedule file as it is
    now, ``superseded`` whether a record of the prices was stored after a read at the time it is
    given, and ``clock`` the time; a 429 waits ``hold_s`` seconds. One lock, so the request threads
    and the read's thread may ask together; ``superseded`` is asked outside it."""

    def __init__(
        self,
        fmp: Fmp | None,
        symbols: Callable[[], Sequence[str]],
        calendar: Callable[[], Calendar],
        values: Callable[[], ScheduleFile],
        superseded: Callable[[datetime], bool],
        clock: Callable[[], datetime],
        hold_s: float,
        spawn: Callable[[Callable[[], None]], None] = _thread,
    ) -> None:
        self._fmp = fmp
        self._symbols = symbols
        self._calendar = calendar
        self._values = values
        self._superseded = superseded
        self._clock = clock
        self._hold_s = hold_s
        self._spawn = spawn
        self._lock = threading.Lock()
        self._held = NOTHING
        # A read handed to ``spawn`` or running; FMP's refusal of the account; the time a 429
        # holds the next read back to.
        self._reading = False
        self._refused = False
        self._wait_until: datetime | None = None

    def live(self) -> bool:
        """Whether live prices run: a read could run now, or prices are held."""
        now, calendar, automatic = self._clock(), self._calendar(), self._automatic()
        if self._live_day(now, calendar, automatic) is not None:
            return True
        return bool(self._held_at(now, calendar, automatic).quotes)

    def held(self) -> Held:
        """What the last read stored, until a session after its day opens or a record of the
        prices is stored after it; ``NOTHING`` from then, and while the switch is off."""
        return self._held_at(self._clock(), self._calendar(), self._automatic())

    def ask(self) -> Held:
        """What is held, at once; where a read is due and none runs, a read handed to ``spawn``
        first. What ``spawn`` raises is raised, and the next ask may hand a read again."""
        now, calendar, found = self._clock(), self._calendar(), self._values().values
        held = self._held_at(now, calendar, found["automatic"])
        day = self._live_day(now, calendar, found["automatic"])
        with self._lock:
            # Judged on what is stored now, so a read that ended since ``held`` was taken counts.
            if self._reading or day is None or not self._due(now, self._held, day, found):
                return held
            self._reading = True
        try:
            self._spawn(self._claimed)
        except BaseException:
            self._free()
            raise
        return held

    def read(self) -> None:
        """Read FMP now and hold its answer; nothing where a read runs or none may run now. It
        never raises."""
        with self._lock:
            if self._reading:
                return
            self._reading = True
        self._claimed()

    def _claimed(self) -> None:
        """The read, its place among the reads taken; the place is freed whatever it meets."""
        try:
            self._read()
        except Exception as exc:  # noqa: BLE001 - no read raises; what is held stays
            # The class alone: nothing a read meets is logged in words that could carry a key.
            logger.warning("live prices: a read failed with %s", type(exc).__name__)
        finally:
            self._free()

    def _read(self) -> None:
        """Ask FMP for every symbol in batches and hold the quotes once every batch answered."""
        fmp = self._fmp
        now = self._clock()
        day = self._live_day(now, self._calendar(), self._automatic())
        if fmp is None or day is None:
            return
        names = list(self._symbols())
        quotes: dict[str, Quote] = {}
        for start in range(0, len(names), QUOTE_BATCH):
            batch = names[start : start + QUOTE_BATCH]
            try:
                payload = fmp.quote_short(batch).json
            except VendorError as exc:
                self._failed(exc)
                return
            if not isinstance(payload, list):
                return
            quotes.update(_quotes(payload, batch))
        with self._lock:
            self._held = Held(now, day, MappingProxyType(quotes))

    def _failed(self, exc: VendorError) -> None:
        """A refusal refuses the account and drops what is held; a 429 sets the wait; any other
        failure leaves what is held."""
        with self._lock:
            if exc.status in _REFUSED:
                self._refused, self._held = True, NOTHING
            elif exc.status == _TOO_MANY_REQUESTS:
                self._wait_until = self._clock() + timedelta(seconds=self._hold_s)
        if exc.status in _REFUSED:
            logger.warning(
                "live prices: FMP refused the account (HTTP %d); none are read until the server "
                "restarts",
                exc.status,
            )

    def _free(self) -> None:
        """Free the read's place, so the next ask may hand a read."""
        with self._lock:
            self._reading = False

    def _due(self, now: datetime, held: Held, day: date, found: Mapping[str, Any]) -> bool:
        """Whether a read is due at ``now`` on the session's ``day``, over ``held``: the wait a
        429 set has passed, and nothing is held, or it is ``price_seconds`` old or another
        day's. Asked under the lock."""
        if self._wait_until is not None and now < self._wait_until:
            return False
        if held.at is None or held.day != day:
            return True
        return now - held.at >= timedelta(seconds=found["price_seconds"])

    def _live_day(self, now: datetime, calendar: Calendar, automatic: bool) -> date | None:
        """The session's day a read could run for at ``now``; ``None`` with no client, the switch
        off, the account refused or the session not in its live window."""
        if self._fmp is None or not automatic or self._refused:
            return None
        return calendar.live_day(now)

    def _held_at(self, now: datetime, calendar: Calendar, automatic: bool) -> Held:
        """What is held at ``now``: ``NOTHING`` with the switch off, once a session after the
        held day has opened, or once a record of the prices was stored after the read
        (``superseded``). A superseded read is dropped, unless a newer one has landed meanwhile,
        so the next ask judges a read due on nothing held."""
        with self._lock:
            held = self._held
        if not automatic or held.at is None:
            return NOTHING
        # A read runs inside its day's live window, so the first open after it is the open of
        # the session after its day.
        if calendar.next_open(held.at) <= now:
            return NOTHING
        if self._superseded(held.at):
            with self._lock:
                if self._held is held:
                    self._held = NOTHING
            return NOTHING
        return held

    def _automatic(self) -> bool:
        """The switch ``automatic`` of the schedule file as it is now."""
        return bool(self._values().values["automatic"])


def _quotes(rows: list[Any], asked: Sequence[str]) -> dict[str, Quote]:
    """The quotes of FMP's ``rows`` under the symbols ``asked``. A row of a symbol not asked, with
    no number for its price or its change, or with a price of zero or less, is left out."""
    by_fmp = {to_fmp_symbol(symbol): symbol for symbol in asked}
    quotes: dict[str, Quote] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        fmp_symbol, price, change = row.get("symbol"), row.get("price"), row.get("change")
        if not isinstance(fmp_symbol, str) or fmp_symbol not in by_fmp:
            continue
        if _number(price) and _number(change) and price > 0:
            quotes[by_fmp[fmp_symbol]] = Quote(float(price), float(change))
    return quotes


def _number(value: object) -> TypeIs[int | float]:
    """Whether ``value`` is a finite number; a bool is none."""
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)
