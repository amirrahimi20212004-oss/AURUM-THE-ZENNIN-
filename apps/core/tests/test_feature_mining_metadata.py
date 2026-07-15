"""`feature_mining.metadata` tests. Pure functions -- no database
required.
"""

import pytest

from aurum_core.feature_mining.metadata import (
    MetadataError,
    build_feature_metadata,
    compute_feature_definition_fingerprint,
)


def test_build_feature_metadata_defaults() -> None:
    metadata = build_feature_metadata(
        feature_id="FM-TEST-001",
        version="v1",
        category="volatility",
        description="A test feature.",
        warmup_length=5,
        required_inputs=("close",),
    )
    assert metadata.deterministic is True
    assert metadata.supported_instruments == ("*",)
    assert metadata.supported_timeframes == ("*",)
    assert metadata.evidence_grade is None
    assert metadata.reproducibility_fingerprint


def test_build_feature_metadata_rejects_unknown_category() -> None:
    with pytest.raises(MetadataError, match="category"):
        build_feature_metadata(
            feature_id="FM-TEST-002",
            version="v1",
            category="astrology",  # type: ignore[arg-type]
            description="test",
            warmup_length=5,
            required_inputs=(),
        )


def test_build_feature_metadata_rejects_unknown_required_input() -> None:
    with pytest.raises(MetadataError, match="required_inputs"):
        build_feature_metadata(
            feature_id="FM-TEST-003",
            version="v1",
            category="volatility",
            description="test",
            warmup_length=5,
            required_inputs=("moon_phase",),
        )


def test_build_feature_metadata_rejects_zero_warmup() -> None:
    with pytest.raises(MetadataError, match="warmup_length"):
        build_feature_metadata(
            feature_id="FM-TEST-004",
            version="v1",
            category="volatility",
            description="test",
            warmup_length=0,
            required_inputs=(),
        )


def test_fingerprint_is_stable_for_identical_definition() -> None:
    fingerprint_a = compute_feature_definition_fingerprint(
        feature_id="FM-TEST-005",
        version="v1",
        description="test",
        required_inputs=("close", "high"),
    )
    fingerprint_b = compute_feature_definition_fingerprint(
        feature_id="FM-TEST-005",
        version="v1",
        description="test",
        required_inputs=("high", "close"),
    )
    assert fingerprint_a == fingerprint_b


def test_fingerprint_differs_for_different_definitions() -> None:
    fingerprint_a = compute_feature_definition_fingerprint(
        feature_id="FM-TEST-006",
        version="v1",
        description="test",
        required_inputs=("close",),
    )
    fingerprint_b = compute_feature_definition_fingerprint(
        feature_id="FM-TEST-006",
        version="v2",
        description="test",
        required_inputs=("close",),
    )
    assert fingerprint_a != fingerprint_b
