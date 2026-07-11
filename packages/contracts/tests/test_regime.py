"""Proves `RegimeRecord` (DOC-17 §8; ADR-0002; ADR-0011; Milestone 3)
enforces totality/single-valuedness at the schema level, accepts Tier B
regimes structurally (ADR-0002 — engine-level exclusion is a separate,
`intelligence.regime` concern), and hashes/serialises deterministically.
"""

import dataclasses
from datetime import UTC, datetime, timedelta, timezone

import pytest

from aurum_contracts.decimal_value import DecimalValue
from aurum_contracts.identifiers import ClassificationRef, FeatureVectorRef
from aurum_contracts.regime import TIER_B_REGIMES, RegimeRecord, serialize_regime_record

_EVAL_TIME = datetime(2026, 7, 10, 12, 5, tzinfo=UTC)


def _make_record(**overrides: object) -> RegimeRecord:
    defaults: dict[str, object] = {
        "regime": "bull_trend",
        "taxonomy_version": "v1",
        "engine_version": "v1",
        "config_version": "v1",
        "feature_vector_schema_version": "v1",
        "evaluation_time": _EVAL_TIME,
        "feature_vector_ref": FeatureVectorRef("XAU/USD|2026-07-10T12:05:00+00:00|v1"),
        "condition_trace": ("NO_THRESHOLDS_CONFIGURED",),
        "scores": (),
        "previous_regime": None,
        "dwell_count": 0,
        "from_regime": None,
        "classification_ref": ClassificationRef(
            "XAU/USD|v1|2026-07-10T12:05:00+00:00|v1|v1"
        ),
    }
    defaults.update(overrides)
    return RegimeRecord(**defaults)  # type: ignore[arg-type]


# --- construction & taxonomy ------------------------------------------------


def test_regime_record_constructs_with_valid_fields() -> None:
    record = _make_record()
    assert record.regime == "bull_trend"


def test_tier_b_regimes_are_exactly_accumulation_and_distribution() -> None:
    assert frozenset({"accumulation", "distribution"}) == TIER_B_REGIMES


def test_schema_structurally_accepts_tier_b_regime() -> None:
    """ADR-0002: Tier B occupies a stable schema slot. The *contract*
    must not refuse it — only the engine refuses to ever produce it
    (a separate, intelligence.regime-level invariant, not this type's)."""
    record = _make_record(regime="accumulation")
    assert record.regime in TIER_B_REGIMES


def test_regime_record_rejects_invalid_regime() -> None:
    with pytest.raises(ValueError, match="regime"):
        _make_record(regime="not_a_real_regime")


def test_regime_record_is_immutable() -> None:
    record = _make_record()
    with pytest.raises(dataclasses.FrozenInstanceError):
        record.regime = "bear_trend"  # type: ignore[misc]


# --- from_regime / transition coupling --------------------------------------


def test_from_regime_requires_transition_regime() -> None:
    with pytest.raises(ValueError, match="from_regime"):
        _make_record(regime="bull_trend", from_regime="bear_trend")


def test_from_regime_is_valid_alongside_transition_regime() -> None:
    record = _make_record(regime="transition", from_regime="bull_trend")
    assert record.from_regime == "bull_trend"


def test_from_regime_none_is_valid_for_any_regime() -> None:
    record = _make_record(regime="bull_trend", from_regime=None)
    assert record.from_regime is None


def test_from_regime_rejects_invalid_regime_value() -> None:
    with pytest.raises(ValueError, match="from_regime"):
        _make_record(regime="transition", from_regime="not_a_real_regime")


def test_previous_regime_rejects_invalid_regime_value() -> None:
    with pytest.raises(ValueError, match="previous_regime"):
        _make_record(previous_regime="not_a_real_regime")


# --- scores ------------------------------------------------------------------


def test_scores_accepts_valid_pairs() -> None:
    record = _make_record(
        scores=(
            ("bull_trend", DecimalValue.from_str("0.80")),
            ("bear_trend", DecimalValue.from_str("0.10")),
        )
    )
    assert len(record.scores) == 2


def test_scores_rejects_duplicate_regime_entries() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        _make_record(
            scores=(
                ("bull_trend", DecimalValue.from_str("0.80")),
                ("bull_trend", DecimalValue.from_str("0.10")),
            )
        )


def test_scores_rejects_invalid_regime_id() -> None:
    with pytest.raises(ValueError, match="scores"):
        _make_record(scores=(("not_a_real_regime", DecimalValue.from_str("0.5")),))


# --- other structural validation --------------------------------------------


def test_dwell_count_rejects_negative() -> None:
    with pytest.raises(ValueError, match="dwell_count"):
        _make_record(dwell_count=-1)


def test_condition_trace_rejects_empty() -> None:
    with pytest.raises(ValueError, match="condition_trace"):
        _make_record(condition_trace=())


def test_rejects_naive_evaluation_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _make_record(evaluation_time=datetime(2026, 7, 10, 12, 5))


def test_rejects_non_utc_evaluation_time() -> None:
    non_utc = datetime(2026, 7, 10, 12, 5, tzinfo=timezone(timedelta(hours=1)))
    with pytest.raises(ValueError, match="must be UTC"):
        _make_record(evaluation_time=non_utc)


def test_rejects_empty_classification_ref() -> None:
    with pytest.raises(ValueError, match="classification_ref"):
        _make_record(classification_ref=ClassificationRef(""))


def test_rejects_empty_version_fields() -> None:
    for field_name in (
        "taxonomy_version",
        "engine_version",
        "config_version",
        "feature_vector_schema_version",
    ):
        with pytest.raises(ValueError, match=field_name):
            _make_record(**{field_name: ""})


# --- deterministic serialisation ---------------------------------------------


def test_serialize_regime_record_is_deterministic() -> None:
    a = _make_record()
    b = _make_record()
    assert a is not b
    assert serialize_regime_record(a) == serialize_regime_record(b)


def test_serialize_regime_record_encodes_datetime_losslessly() -> None:
    payload = serialize_regime_record(_make_record())
    assert "2026-07-10T12:05:00+00:00" in payload
