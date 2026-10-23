"""C3 governance primitives: FX-fix mask (both DST regimes) and partitions."""

from __future__ import annotations

import sys
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import c3_guard as g  # type: ignore[import-not-found]
import lse  # type: ignore[import-not-found]


@pytest.mark.parametrize(
    ("utc", "expect"),
    [
        (datetime(2018, 1, 15, 15, 25, tzinfo=UTC), False),  # winter: London = UTC
        (datetime(2018, 1, 15, 15, 30, tzinfo=UTC), True),
        (datetime(2018, 1, 15, 16, 25, tzinfo=UTC), True),
        (datetime(2018, 1, 15, 16, 30, tzinfo=UTC), False),
        (datetime(2018, 7, 16, 14, 25, tzinfo=UTC), False),  # summer: London = UTC+1
        (datetime(2018, 7, 16, 14, 30, tzinfo=UTC), True),
        (datetime(2018, 7, 16, 15, 25, tzinfo=UTC), True),
        (datetime(2018, 7, 16, 15, 30, tzinfo=UTC), False),
    ],
)
def test_mask_is_15_30_to_16_30_london_in_both_dst_regimes(
    utc: datetime, expect: bool
) -> None:
    assert g.masked(utc) is expect


def test_flat_requirement_fires_on_the_bar_before_the_mask() -> None:
    assert g.must_be_flat_by(datetime(2018, 1, 15, 15, 25, tzinfo=UTC)) is not None
    assert g.must_be_flat_by(datetime(2018, 1, 15, 15, 20, tzinfo=UTC)) is None


@pytest.mark.parametrize(
    ("s", "e"),
    [(date(2015, 6, 1), date(2015, 7, 1)), (date(2009, 1, 1), date(2016, 1, 2))],
)
def test_reserved_confirmation_set_is_refused(s: date, e: date) -> None:
    with pytest.raises(lse.ForbiddenPartitionError):
        g.check_partition(s, e, "discovery")


def test_consumed_window_refused_and_partitions_enforced() -> None:
    with pytest.raises(lse.ForbiddenPartitionError):
        g.check_partition(date(2023, 1, 1), date(2023, 2, 1), "validation")
    with pytest.raises(ValueError):
        g.check_partition(date(2019, 6, 1), date(2020, 6, 1), "discovery")
    g.check_partition(date(2016, 1, 1), date(2020, 1, 1), "discovery")
