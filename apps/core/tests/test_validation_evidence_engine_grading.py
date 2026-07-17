"""`validation_evidence_engine.grading` tests -- pure, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.validation_evidence_engine.grading import (
    GradingThresholds,
    compute_evidence_grade,
)

_DEFAULT_THRESHOLDS = GradingThresholds()


def _grade(
    *,
    statistical: str,
    robustness: str,
    confidence: str,
    sample_size: int,
    thresholds: GradingThresholds = _DEFAULT_THRESHOLDS,
) -> str:
    return compute_evidence_grade(
        statistical_score=Decimal(statistical),
        robustness_score=Decimal(robustness),
        confidence_score=Decimal(confidence),
        sample_size=sample_size,
        thresholds=thresholds,
    )


def test_grade_a_at_default_thresholds() -> None:
    assert (
        _grade(
            statistical="0.95", robustness="0.95", confidence="0.95", sample_size=200
        )
        == "grade_a"
    )


def test_grade_b_at_default_thresholds() -> None:
    assert (
        _grade(statistical="0.8", robustness="0.8", confidence="0.8", sample_size=100)
        == "grade_b"
    )


def test_grade_c_at_default_thresholds() -> None:
    assert (
        _grade(statistical="0.65", robustness="0.65", confidence="0.65", sample_size=50)
        == "grade_c"
    )


def test_grade_d_at_default_thresholds() -> None:
    assert (
        _grade(statistical="0.45", robustness="0.45", confidence="0.45", sample_size=30)
        == "grade_d"
    )


def test_rejected_below_grade_d() -> None:
    assert (
        _grade(statistical="0.3", robustness="0.9", confidence="0.9", sample_size=100)
        == "rejected"
    )


def test_rejected_when_sample_size_too_small_despite_strong_scores() -> None:
    assert (
        _grade(statistical="0.99", robustness="0.99", confidence="0.99", sample_size=5)
        == "rejected"
    )


def test_composite_is_weakest_link_not_average() -> None:
    """Two strong scores must not mask one weak score -- the composite
    is `min(...)`, never an average (ADR-0031 Decision)."""
    weak_link = _grade(
        statistical="0.3", robustness="0.99", confidence="0.99", sample_size=200
    )
    # average would be ~0.76 (grade_b), but the true weakest-link
    # composite (0.3) is well below even grade_d's floor.
    assert weak_link == "rejected"


def test_exact_boundary_values_pass_at_that_grade() -> None:
    thresholds = GradingThresholds()
    assert (
        _grade(
            statistical=str(thresholds.grade_b_min_score),
            robustness=str(thresholds.grade_b_min_score),
            confidence=str(thresholds.grade_b_min_score),
            sample_size=thresholds.grade_b_min_sample_size,
        )
        == "grade_b"
    )


def test_custom_thresholds_are_respected() -> None:
    strict = GradingThresholds(
        grade_a_min_score=Decimal("0.99"),
        grade_a_min_sample_size=1000,
        grade_b_min_score=Decimal("0.95"),
        grade_b_min_sample_size=500,
        grade_c_min_score=Decimal("0.9"),
        grade_c_min_sample_size=200,
        grade_d_min_score=Decimal("0.8"),
        grade_d_min_sample_size=100,
    )
    assert (
        _grade(
            statistical="0.85",
            robustness="0.85",
            confidence="0.85",
            sample_size=150,
            thresholds=strict,
        )
        == "grade_d"
    )


def test_thresholds_reject_out_of_range_score() -> None:
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        GradingThresholds(grade_a_min_score=Decimal("1.5"))
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        GradingThresholds(grade_d_min_score=Decimal("-0.1"))


def test_thresholds_reject_non_monotonic_scores() -> None:
    with pytest.raises(ValueError, match="monotonically non-increasing"):
        GradingThresholds(
            grade_a_min_score=Decimal("0.5"), grade_b_min_score=Decimal("0.9")
        )


def test_thresholds_reject_negative_sample_size() -> None:
    with pytest.raises(ValueError, match="sample-size thresholds must be >= 0"):
        GradingThresholds(grade_d_min_sample_size=-1)


def test_thresholds_reject_non_monotonic_sample_sizes() -> None:
    with pytest.raises(
        ValueError, match="sample-size thresholds must be monotonically"
    ):
        GradingThresholds(grade_a_min_sample_size=10, grade_b_min_sample_size=100)
