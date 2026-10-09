"""L2 depth snapshots (M92 Part 8).

Depth cannot be reconstructed after the fact, so the snapshot's job is to be a
faithful record. These tests pin the orientation checks: a book stored in the
wrong order yields an imbalance of the right magnitude and the wrong sign,
which is exactly the kind of error that survives a eyeball check.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.orderflow.depth import DepthSnapshot, depth_collapse

NOW = datetime(2026, 9, 12, tzinfo=UTC)


def _snap(bids, asks, *, at=NOW) -> DepthSnapshot:
    return DepthSnapshot(
        product="BTC-USD",
        captured_at=at,
        sequence=1,
        bids=tuple((Decimal(p), Decimal(s)) for p, s in bids),
        asks=tuple((Decimal(p), Decimal(s)) for p, s in asks),
    )


def test_touch_mid_and_spread() -> None:
    s = _snap([("100", "2"), ("99", "3")], [("101", "1"), ("102", "4")])
    assert s.best_bid == Decimal("100")
    assert s.best_ask == Decimal("101")
    assert s.mid == Decimal("100.5")
    assert s.spread == Decimal("1")


def test_bids_must_be_ordered_best_first() -> None:
    with pytest.raises(ValueError, match="bids must be ordered"):
        _snap([("99", "1"), ("100", "1")], [("101", "1")])


def test_asks_must_be_ordered_best_first() -> None:
    with pytest.raises(ValueError, match="asks must be ordered"):
        _snap([("100", "1")], [("102", "1"), ("101", "1")])


def test_a_crossed_book_is_refused() -> None:
    with pytest.raises(ValueError, match="crossed book"):
        _snap([("101", "1")], [("100", "1")])


def test_imbalance_sign_follows_the_heavier_side() -> None:
    heavy_bid = _snap([("100", "9")], [("101", "1")])
    heavy_ask = _snap([("100", "1")], [("101", "9")])
    assert heavy_bid.imbalance() == Decimal("0.8")
    assert heavy_ask.imbalance() == Decimal("-0.8")


def test_imbalance_is_none_on_an_empty_book() -> None:
    assert _snap([], []).imbalance() is None
    assert _snap([], []).mid is None
    assert _snap([], []).spread is None


def test_depth_respects_the_level_limit() -> None:
    s = _snap([("100", "1"), ("99", "1"), ("98", "1")], [("101", "5")])
    assert s.bid_depth() == Decimal("3")
    assert s.bid_depth(2) == Decimal("2")


def test_slope_is_size_per_unit_of_distance_from_mid() -> None:
    s = _snap([("100", "2"), ("98", "4")], [("101", "1")])
    # mid 100.5, furthest bid 98 -> distance 2.5, total size 6
    assert s.slope("bid") == pytest.approx(Decimal("6") / Decimal("2.5"))


def test_slope_needs_at_least_two_levels() -> None:
    assert _snap([("100", "1")], [("101", "1")]).slope("bid") is None


def test_depth_collapse_is_fractional_and_signed() -> None:
    a = _snap([("100", "5")], [("101", "5")])
    b = _snap([("100", "2")], [("101", "3")])  # 10 -> 5
    c = _snap([("100", "10")], [("101", "10")])  # 5 -> 20, depth grew
    out = depth_collapse([a, b, c])
    assert out[0] is None
    assert out[1] == pytest.approx(0.5)
    assert out[2] == pytest.approx(-3.0)


def test_from_coinbase_truncates_to_the_requested_levels() -> None:
    payload = {
        "sequence": 42,
        "bids": [[str(100 - i), "1", 1] for i in range(50)],
        "asks": [[str(101 + i), "1", 1] for i in range(50)],
    }
    s = DepthSnapshot.from_coinbase("BTC-USD", payload, NOW, levels=5)
    assert len(s.bids) == 5
    assert len(s.asks) == 5
    assert s.sequence == 42
    assert s.as_dict()["product"] == "BTC-USD"
