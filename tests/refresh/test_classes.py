"""The link rule of a share class and the order of a company's main ticker (spec 2026-12-02 share
classes, 5.3 and 5.4), on facts made here: no database and no vendor."""

from datetime import date

import pytest

from fairband.policy import Policy
from fairband.refresh.classes import ClassFacts, links, main_of
from fairband.vendors.normalize_fmp import ProfileListing

END = date(2025, 12, 31)


def facts(
    symbol: str,
    price: float | None,
    dividend: float,
    income: tuple[date, float, float] | None = (END, 1_000e6, 100e6),
    in_default: bool = False,
    volume: float = 0.0,
) -> ClassFacts:
    """A ticker's facts: its profile, none where ``price`` is ``None``, and its newest annual
    income statement row."""
    listing = None if price is None else ProfileListing("1001", price, dividend, volume)
    return ClassFacts(symbol, in_default, listing, income)


MAIN = facts("ALFA", 100.0, 0.50, in_default=True)
PAYS_NONE = facts("ALFA", 100.0, 0.0, in_default=True)
GREIF = facts("ALFA", 100.0, 2.36, in_default=True)


@pytest.mark.parametrize(
    ("main", "candidate", "linked"),
    [
        (MAIN, facts("ALFB", 90.0, 0.50), True),  # an equal class
        (MAIN, facts("ALFB", 150.0, 0.505, (END, 1_001e6, 100.1e6)), True),  # each edge
        (MAIN, facts("ALFB", 100.0 / 1.5, 0.50), True),
        (PAYS_NONE, facts("ALFW", 20.0, 0.0), False),  # a warrant with no dividend
        (MAIN, facts("ALFP", 100.0, 1.75), False),  # a preferred share
        (MAIN, facts("ALFU", 100.0, 0.50, income=None), False),  # a unit with no statements
        (GREIF, facts("ALFB", 100.0, 3.53), False),  # a class paid 1.5 times
        (MAIN, facts("ALFB", 150_000.0, 0.50), False),  # a class at 1,500 times
        (MAIN, facts("ALFB", 151.0, 0.50), False),
        (MAIN, facts("ALFB", 100.0, 0.506), False),
        (MAIN, facts("ALFB", 100.0, 0.50, (END, 1_002e6, 100e6)), False),
        (MAIN, facts("ALFB", 100.0, 0.50, (date(2025, 9, 30), 1_000e6, 100e6)), False),
        (MAIN, facts("ALFB", 0.0, 0.50), False),
        (MAIN, facts("ALFB", None, 0.50), False),
        (facts("ALFA", None, 0.50), facts("ALFB", 100.0, 0.50), False),
    ],
)
def test_the_link_rule(
    main: ClassFacts, candidate: ClassFacts, linked: bool, policy: Policy
) -> None:
    assert links(main, candidate, policy.universe) is linked


def test_a_net_loss_is_compared_by_its_size(policy: Policy) -> None:
    """The statements' test reads the larger of the two in size: two losses of 100 and 100.1
    million are within 0.1% of each other, as two profits are."""
    universe = policy.universe
    loss = (END, 1_000e6, -100e6)
    main = facts("ALFA", 100.0, 0.0, loss, in_default=True)
    assert links(main, facts("ALFB", 100.0, 0.0, (END, 1_000e6, -100.1e6)), universe)
    assert not links(main, facts("ALFB", 100.0, 0.0, (END, 1_000e6, -100.2e6)), universe)
    assert not links(main, facts("ALFB", 100.0, 0.0, (END, 1_000e6, 100e6)), universe)


def test_the_main_ticker_on_file_stays_whichever_answer_lists_it() -> None:
    wide = facts("ALFA", 100.0, 0.5, volume=1.0)
    default = facts("ALFB", 100.0, 0.5, in_default=True, volume=9.0)
    assert main_of([default, wide], "ALFA") == "ALFA"
    assert main_of([default, wide], "GONE") == "ALFB"  # the default answer's
    assert main_of([default, wide], None) == "ALFB"


def test_the_highest_volume_then_the_alphabet() -> None:
    a = facts("ALFB", 1.0, 0.0, in_default=True, volume=5.0)
    b = facts("ALFA", 1.0, 0.0, in_default=True, volume=5.0)
    c = facts("ALFC", 1.0, 0.0, in_default=True, volume=7.0)
    assert main_of([a, b], None) == "ALFA" and main_of([a, b, c], None) == "ALFC"
    assert main_of([facts("ALFZ", 1.0, 0.0, volume=1.0), facts("ALFY", 1.0, 0.0)], None) == "ALFZ"


def test_a_ticker_with_no_profile_reads_no_volume() -> None:
    """A missing profile reads an ``averageVolume`` of 0, so a ticker with one comes first."""
    assert main_of([facts("ALFA", None, 0.0), facts("ALFB", 1.0, 0.0, volume=1.0)], None) == "ALFB"
