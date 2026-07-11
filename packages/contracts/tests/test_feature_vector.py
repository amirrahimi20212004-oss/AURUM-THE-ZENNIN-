"""Proves `FeatureVector`/`FeatureValueEntry` (DOC-18 §8; Milestone 3)
enforce FE-P12 (status/value mutual exclusion), reject duplicate
feature_id bindings, and hash deterministically."""

import dataclasses
from datetime import UTC, datetime, timedelta, timezone

import pytest

from aurum_contracts.decimal_value import DecimalValue
from aurum_contracts.feature_vector import FeatureValueEntry, FeatureVector
from aurum_contracts.identifiers import CandleId, FeatureId

_EVAL_TIME = datetime(2026, 7, 10, 12, 5, tzinfo=UTC)


def _ok_entry(feature_id: str = "F-VOL-001") -> FeatureValueEntry:
    return FeatureValueEntry(
        feature_id=FeatureId(feature_id),
        definition_version="v1",
        value=DecimalValue.from_str("1.23"),
        status="OK",
    )


def _make_vector(**overrides: object) -> FeatureVector:
    defaults: dict[str, object] = {
        "instrument": "XAU/USD",
        "evaluation_time": _EVAL_TIME,
        "vector_schema_version": "v1",
        "entries": (_ok_entry(),),
        "source_candle_ids": (CandleId("XAU/USD|5m|2026-07-10T12:05:00+00:00|v1"),),
        "dataset_versions": "v1",
    }
    defaults.update(overrides)
    return FeatureVector(**defaults)  # type: ignore[arg-type]


# --- FeatureValueEntry: FE-P12 status/value mutual exclusion ---------------


def test_ok_status_with_value_is_valid() -> None:
    entry = _ok_entry()
    assert entry.status == "OK"
    assert entry.value is not None


@pytest.mark.parametrize("status", ["WARMUP", "UNAVAILABLE", "DEGRADED", "CORRUPT"])
def test_non_ok_status_with_none_value_is_valid(status: str) -> None:
    entry = FeatureValueEntry(
        feature_id=FeatureId("F-VOL-001"),
        definition_version="v1",
        value=None,
        status=status,  # type: ignore[arg-type]
    )
    assert entry.value is None


def test_ok_status_with_none_value_is_rejected() -> None:
    """FE-P12: 'OK requires a real value' — no silent absence."""
    with pytest.raises(ValueError, match="FE-P12"):
        FeatureValueEntry(
            feature_id=FeatureId("F-VOL-001"),
            definition_version="v1",
            value=None,
            status="OK",
        )


def test_non_ok_status_with_value_is_rejected() -> None:
    """FE-P12: no invented value may accompany a non-OK status."""
    with pytest.raises(ValueError, match="FE-P12"):
        FeatureValueEntry(
            feature_id=FeatureId("F-VOL-001"),
            definition_version="v1",
            value=DecimalValue.from_str("1.0"),
            status="WARMUP",
        )


def test_int_and_str_values_are_valid_for_ok_status() -> None:
    count_entry = FeatureValueEntry(
        feature_id=FeatureId("F-STR-001"), definition_version="v1", value=3, status="OK"
    )
    assert count_entry.value == 3
    categorical_entry = FeatureValueEntry(
        feature_id=FeatureId("F-SES-001"),
        definition_version="v1",
        value="london",
        status="OK",
    )
    assert categorical_entry.value == "london"


def test_invalid_status_is_rejected() -> None:
    with pytest.raises(ValueError, match="status"):
        FeatureValueEntry(
            feature_id=FeatureId("F-VOL-001"),
            definition_version="v1",
            value=None,
            status="MAYBE",  # type: ignore[arg-type]
        )


def test_empty_feature_id_is_rejected() -> None:
    with pytest.raises(ValueError, match="feature_id"):
        FeatureValueEntry(
            feature_id=FeatureId(""), definition_version="v1", value=1, status="OK"
        )


# --- FeatureVector -----------------------------------------------------------


def test_feature_vector_constructs_with_valid_fields() -> None:
    vector = _make_vector()
    assert vector.instrument == "XAU/USD"
    assert len(vector.entries) == 1


def test_feature_vector_is_immutable() -> None:
    vector = _make_vector()
    with pytest.raises(dataclasses.FrozenInstanceError):
        vector.instrument = "EUR/USD"  # type: ignore[misc]


def test_feature_vector_rejects_duplicate_feature_id() -> None:
    """No consumer may calculate duplicate features — mirrored at the
    vector level: a schema version binds each feature_id exactly once."""
    with pytest.raises(ValueError, match="duplicate"):
        _make_vector(entries=(_ok_entry("F-VOL-001"), _ok_entry("F-VOL-001")))


def test_feature_vector_allows_distinct_feature_ids() -> None:
    vector = _make_vector(entries=(_ok_entry("F-VOL-001"), _ok_entry("F-VOL-002")))
    assert len(vector.entries) == 2


def test_feature_vector_rejects_empty_entries() -> None:
    with pytest.raises(ValueError, match="at least one"):
        _make_vector(entries=())


def test_feature_vector_rejects_naive_evaluation_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _make_vector(evaluation_time=datetime(2026, 7, 10, 12, 5))


def test_feature_vector_rejects_non_utc_evaluation_time() -> None:
    non_utc = datetime(2026, 7, 10, 12, 5, tzinfo=timezone(timedelta(hours=1)))
    with pytest.raises(ValueError, match="must be UTC"):
        _make_vector(evaluation_time=non_utc)


def test_feature_vector_rejects_empty_instrument() -> None:
    with pytest.raises(ValueError, match="instrument"):
        _make_vector(instrument="")


def test_feature_vector_rejects_empty_dataset_versions() -> None:
    with pytest.raises(ValueError, match="dataset_versions"):
        _make_vector(dataset_versions="")


# --- content_hash: deterministic, order-sensitive ---------------------------


def test_content_hash_is_deterministic_across_equal_instances() -> None:
    a = _make_vector()
    b = _make_vector()
    assert a is not b
    assert a.content_hash() == b.content_hash()


def test_content_hash_differs_when_entry_order_differs() -> None:
    """Canonical order is fixed by the vector schema version — a
    different order is a different (incorrectly-assembled) vector, and
    must hash differently, not be silently treated as equivalent."""
    a = _make_vector(entries=(_ok_entry("F-VOL-001"), _ok_entry("F-VOL-002")))
    b = _make_vector(entries=(_ok_entry("F-VOL-002"), _ok_entry("F-VOL-001")))
    assert a.content_hash() != b.content_hash()


def test_content_hash_differs_on_value_change() -> None:
    a = _make_vector()
    b = _make_vector(
        entries=(
            FeatureValueEntry(
                feature_id=FeatureId("F-VOL-001"),
                definition_version="v1",
                value=DecimalValue.from_str("9.99"),
                status="OK",
            ),
        )
    )
    assert a.content_hash() != b.content_hash()
