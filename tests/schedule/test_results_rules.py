"""The results check's rules (spec 2026-11-27 automatic refresh, 4.4): New York's dates it asks
FMP for, the filings that make a company a candidate, the probe that confirms one and the time a
candidate not confirmed is dropped. Each is a pure function of its arguments; the time is given."""

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from support.results import STORED

from fairband.schedule.results import confirms, new_candidates, past_drop, window
from fairband.store.results import CheckRow

NOW = datetime(2026, 12, 1, 15, 0, tzinfo=UTC)  # 10:00 in New York


def _check(finished: datetime) -> CheckRow:
    return CheckRow(1, finished, finished, date(2026, 1, 1), date(2026, 1, 1), 0, 0, 0, None, None)


def test_the_first_check_asks_seven_days_back() -> None:
    assert window(None, NOW) == (date(2026, 11, 24), date(2026, 12, 1))


def test_a_check_asks_from_the_day_before_new_york_s_day_of_the_last_one() -> None:
    """FMP lists a filing up to an hour after the SEC accepts it, under the day of acceptance: the
    day before covers one accepted late on it and listed after midnight."""
    late = datetime(2026, 12, 1, 3, 30, tzinfo=UTC)  # 22:30 on 30 Nov in New York
    assert window(_check(late), NOW) == (date(2026, 11, 29), date(2026, 12, 1))


def test_the_day_before_the_last_check_is_capped_at_seven_days_back() -> None:
    last = datetime(2026, 11, 24, 15, 0, tzinfo=UTC)  # 10:00 on 24 Nov in New York
    assert window(_check(last), NOW) == (date(2026, 11, 24), date(2026, 12, 1))


def test_a_server_off_for_a_month_asks_seven_days_back() -> None:
    assert window(_check(NOW - timedelta(days=30)), NOW)[0] == date(2026, 11, 24)


ROWS = [
    {"symbol": "ACME", "formType": "10-Q", "acceptedDate": "2026-12-01 07:00:00"},
    {"symbol": "ACME", "formType": "8-K", "acceptedDate": "2026-11-30 16:05:00"},
    {"symbol": "BRK-B", "formType": "10-Q", "acceptedDate": "2026-11-30 16:10:00"},
    {"symbol": "ZZZZ", "formType": "10-K", "acceptedDate": "2026-11-30 16:20:00"},
    {"symbol": "BOLT", "formType": "8-K", "acceptedDate": "2026-11-30 17:00:00"},
    {"symbol": None, "formType": "8-K", "acceptedDate": "2026-11-30 17:00:00"},
    {"symbol": "COIL", "formType": "8-K"},
    {"symbol": "COIL", "formType": "8-K", "acceptedDate": "yesterday"},
    "no row",
]
UNIVERSE = {"ACME", "BRK.B", "BOLT", "COIL"}


def test_a_company_s_newest_filing_makes_it_a_candidate() -> None:
    assert new_candidates(ROWS, UNIVERSE, {}) == [
        ("ACME", "2026-12-01 07:00:00", "10-Q"),
        ("BOLT", "2026-11-30 17:00:00", "8-K"),
        ("BRK.B", "2026-11-30 16:10:00", "10-Q"),
    ]


def test_a_filing_no_later_than_the_newest_handled_makes_none() -> None:
    newest = {"ACME": "2026-12-01 07:00:00", "BOLT": "2026-11-30 16:00:00"}
    assert [row[0] for row in new_candidates(ROWS, UNIVERSE, newest)] == ["BOLT", "BRK.B"]


def test_a_filing_is_read_as_its_company_s() -> None:
    """Spec 2026-12-02 share classes, 5.9: ACME.B is a linked ticker of ACME, whose CIK is 1001.
    Filings under both with one acceptance make one candidate, ACME, the company's main ticker,
    and one handled under ACME.B is handled for ACME. A filing whose symbol is on no row of
    ``tickers`` is the company of its CIK, in FMP's ten-digit form or not; one whose symbol and
    CIK name no company of the universe makes none: MILD.B's company is MILD, whatever its CIK,
    and MILD is not in the universe."""
    mains = {"ACME": "ACME", "ACME.B": "ACME", "MILD.B": "MILD"}
    ciks = {"1001": "ACME", "1004": "MILD"}
    at = "2026-12-01 07:00:00"
    both = [
        {"symbol": "ACME-B", "formType": "10-Q", "acceptedDate": at},
        {"symbol": "ACME", "formType": "10-Q", "acceptedDate": at},
    ]
    assert new_candidates(both, UNIVERSE, {}, mains, ciks) == [("ACME", at, "10-Q")]
    assert new_candidates(both, UNIVERSE, {"ACME.B": at}, mains, ciks) == []
    by_cik = [{"symbol": "ACMEX", "cik": "0000001001", "formType": "8-K", "acceptedDate": at}]
    assert new_candidates(by_cik, UNIVERSE, {}, mains, ciks) == [("ACME", at, "8-K")]
    nobody = [
        {"symbol": "ZZZZ", "cik": "0000009999", "formType": "8-K", "acceptedDate": at},
        {"symbol": "MILD-B", "cik": "0000001001", "formType": "8-K", "acceptedDate": at},
        {"symbol": "QQQQ", "cik": "1004", "formType": "8-K", "acceptedDate": at},
    ]
    assert new_candidates(nobody, UNIVERSE, {}, mains, ciks) == []


@pytest.mark.parametrize(
    ("probe", "expected"),
    [
        (STORED, False),  # nothing new
        ([{"date": "2026-12-31", "filingDate": "2027-01-28"}], True),  # a new period
        ([STORED[0] | {"filingDate": "2026-11-04"}], True),  # filed again later
        ([STORED[0] | {"acceptedDate": "2026-10-30 18:00:00"}], True),  # the same day, later
        ([STORED[0] | {"filingDate": "2026-10-01"}], False),  # an earlier date
        ([], False),
        ({"Error Message": "x"}, False),
        ([{"filingDate": "2027-01-28"}], False),
    ],
)
def test_a_probe_confirms_on_a_new_period_or_a_later_filing(probe: object, expected: bool) -> None:
    assert confirms(probe, STORED) is expected


@pytest.mark.parametrize(
    ("probe", "stored", "expected"),
    [
        # A stored row whose date is no text is passed over, as a probe row with none is.
        ([{"date": "2026-12-31"}], [{"date": ["2026-09-30"]}, *STORED], True),
        (STORED, [{"date": ["2026-09-30"]}, *STORED], False),
        ([{"date": "2026-09-30"}], [{"date": {"y": 2026}}], True),
        # A filing or accepted date that is no text, in a probe row or a stored one, is not
        # compared.
        ([STORED[0] | {"filingDate": ["2026-11-04"], "acceptedDate": 7}], STORED, False),
        ([STORED[0]], [STORED[0] | {"filingDate": ["2026-10-01"], "acceptedDate": None}], False),
        ([STORED[0] | {"filingDate": "2026-11-04"}], [STORED[0] | {"filingDate": 20261030}], False),
    ],
)
def test_a_value_that_is_no_text_raises_nothing(
    probe: object, stored: list[dict[str, Any]], expected: bool
) -> None:
    assert confirms(probe, stored) is expected


def test_a_company_the_store_holds_nothing_of_is_confirmed_by_any_dated_row() -> None:
    assert confirms([{"date": "2026-09-30"}], []) is True


def test_a_candidate_is_past_its_drop_72_hours_after_the_acceptance() -> None:
    accepted = "2026-11-28 10:00:00"  # 15:00 UTC on 28 Nov
    assert past_drop(accepted, NOW - timedelta(seconds=1)) is False
    assert past_drop(accepted, NOW) is True
