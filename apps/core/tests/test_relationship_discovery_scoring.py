"""`relationship_discovery.scoring` tests -- pure, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.relationship_discovery.scoring import (
    compute_confidence_score,
    compute_stability_score,
    compute_strength_score,
)


def test_compute_strength_score_clamps_to_one() -> None:
    assert compute_strength_score(Decimal("0.85")) == Decimal("0.85")
    assert compute_strength_score(Decimal("-0.85")) == Decimal("0.85")
    assert compute_strength_score(Decimal("1.5")) == Decimal("1")


def test_compute_stability_score_none_with_fewer_than_two_points() -> None:
    assert compute_stability_score(()) is None
    assert compute_stability_score((Decimal("0.5"),)) is None


def test_compute_stability_score_perfect_when_no_variance() -> None:
    history = (Decimal("0.8"), Decimal("0.8"), Decimal("0.8"))
    assert compute_stability_score(history) == Decimal("1")


def test_compute_stability_score_decreases_with_more_variance() -> None:
    stable = compute_stability_score(
        (Decimal("0.80"), Decimal("0.81"), Decimal("0.79"))
    )
    unstable = compute_stability_score((Decimal("0.2"), Decimal("0.9"), Decimal("0.1")))
    assert stable is not None
    assert unstable is not None
    assert stable > unstable
    assert Decimal("0") < unstable < stable <= Decimal("1")


def test_compute_confidence_score_grows_with_sample_size() -> None:
    small = compute_confidence_score(10)
    large = compute_confidence_score(1000)
    assert Decimal("0") < small < large < Decimal("1")


def test_compute_confidence_score_zero_at_zero_sample_size() -> None:
    assert compute_confidence_score(0) == Decimal("0")


def test_compute_confidence_score_rejects_negative_sample_size() -> None:
    with pytest.raises(ValueError, match="sample_size"):
        compute_confidence_score(-1)


def test_compute_confidence_score_rejects_non_positive_target() -> None:
    with pytest.raises(ValueError, match="target_sample_size"):
        compute_confidence_score(10, target_sample_size=0)
