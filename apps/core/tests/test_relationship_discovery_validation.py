"""`relationship_discovery.validation` tests -- pure, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.relationship_discovery.validation import (
    ValidationParameters,
    validate_relationship_candidate,
)


def test_passes_when_both_thresholds_met() -> None:
    result = validate_relationship_candidate(
        metric_value=Decimal("0.8"), sample_size=50
    )
    assert result.passed
    assert result.reasons == ()


def test_fails_on_sample_size_alone() -> None:
    result = validate_relationship_candidate(metric_value=Decimal("0.8"), sample_size=5)
    assert not result.passed
    assert any("sample_size" in reason for reason in result.reasons)


def test_fails_on_strength_alone() -> None:
    result = validate_relationship_candidate(
        metric_value=Decimal("0.1"), sample_size=50
    )
    assert not result.passed
    assert any("metric_value" in reason for reason in result.reasons)


def test_fails_on_both_and_reports_both_reasons() -> None:
    result = validate_relationship_candidate(metric_value=Decimal("0.1"), sample_size=5)
    assert not result.passed
    assert len(result.reasons) == 2


def test_negative_metric_value_uses_absolute_value() -> None:
    result = validate_relationship_candidate(
        metric_value=Decimal("-0.8"), sample_size=50
    )
    assert result.passed


def test_boundary_values_pass() -> None:
    params = ValidationParameters(
        min_sample_size=30, min_strength_threshold=Decimal("0.6")
    )
    result = validate_relationship_candidate(
        metric_value=Decimal("0.6"), sample_size=30, params=params
    )
    assert result.passed


def test_custom_parameters_are_respected() -> None:
    params = ValidationParameters(
        min_sample_size=100, min_strength_threshold=Decimal("0.9")
    )
    result = validate_relationship_candidate(
        metric_value=Decimal("0.8"), sample_size=50, params=params
    )
    assert not result.passed
    assert len(result.reasons) == 2


def test_validation_parameters_rejects_invalid_min_sample_size() -> None:
    with pytest.raises(ValueError, match="min_sample_size"):
        ValidationParameters(min_sample_size=0)


def test_validation_parameters_rejects_out_of_range_threshold() -> None:
    with pytest.raises(ValueError, match="min_strength_threshold"):
        ValidationParameters(min_strength_threshold=Decimal("1.5"))
    with pytest.raises(ValueError, match="min_strength_threshold"):
        ValidationParameters(min_strength_threshold=Decimal("-0.1"))
