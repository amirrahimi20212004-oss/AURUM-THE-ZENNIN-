"""Proves the five Phase 1 event contracts behave per docs/03 §5.4,
ADR-0006, and ADR-0007: immutable, versioned, self-validating,
deterministically serialisable, no unknown/missing/invalid fields
accepted."""

import dataclasses
from datetime import UTC, datetime, timedelta, timezone

import pytest

from aurum_contracts.events import (
    CandleClosed,
    DataQualityChanged,
    NoTradeRecorded,
    RegimeUpdated,
    RunCompleted,
    SystemHalted,
    SystemResumed,
    serialize_event,
)
from aurum_contracts.identifiers import (
    CandleId,
    ClassificationRef,
    CorrelationId,
    DataRegionRef,
    FeatureVectorRef,
    FingerprintRef,
    HaltId,
    RecordId,
)
from aurum_contracts.price import Price

_CLOSE_TIME = datetime(2026, 7, 10, 12, 5, tzinfo=UTC)


def _make_candle_closed(**overrides: object) -> CandleClosed:
    defaults: dict[str, object] = {
        "candle_id": CandleId("XAUUSD-5m-20260710T1205Z"),
        "timeframe": "5m",
        "open": Price.from_str("1900.00"),
        "high": Price.from_str("1905.00"),
        "low": Price.from_str("1899.00"),
        "close": Price.from_str("1903.50"),
        "close_time": _CLOSE_TIME,
    }
    defaults.update(overrides)
    return CandleClosed(**defaults)  # type: ignore[arg-type]


def _make_run_completed(**overrides: object) -> RunCompleted:
    defaults: dict[str, object] = {
        "correlation_id": CorrelationId("run-1"),
        "evaluation_time": _CLOSE_TIME,
        "outcome": "published",
        "fingerprint_ref": FingerprintRef("fp-1"),
    }
    defaults.update(overrides)
    return RunCompleted(**defaults)  # type: ignore[arg-type]


def _make_no_trade_recorded(**overrides: object) -> NoTradeRecorded:
    defaults: dict[str, object] = {
        "correlation_id": CorrelationId("run-1"),
        "evaluation_time": _CLOSE_TIME,
        "record_id": RecordId("rec-1"),
        "reason_codes": ("REGIME_INCOMPATIBLE",),
    }
    defaults.update(overrides)
    return NoTradeRecorded(**defaults)  # type: ignore[arg-type]


def _make_system_halted(**overrides: object) -> SystemHalted:
    defaults: dict[str, object] = {
        "halt_id": HaltId("halt-1"),
        "occurred_at": _CLOSE_TIME,
        "reasons": ("FEED_STALE",),
    }
    defaults.update(overrides)
    return SystemHalted(**defaults)  # type: ignore[arg-type]


def _make_system_resumed(**overrides: object) -> SystemResumed:
    defaults: dict[str, object] = {
        "halt_id": HaltId("halt-1"),
        "occurred_at": _CLOSE_TIME,
        "reasons": ("FEED_RESTORED",),
    }
    defaults.update(overrides)
    return SystemResumed(**defaults)  # type: ignore[arg-type]


def _make_data_quality_changed(**overrides: object) -> DataQualityChanged:
    defaults: dict[str, object] = {
        "data_region": DataRegionRef(
            "XAU/USD|L2|5m|2026-07-10T00:00:00+00:00/2026-07-10T12:00:00+00:00"
        ),
        "layer": "L2",
        "previous_state": "verified",
        "new_state": "suspect",
        "reasons": ("MISSING_INTERVAL",),
        "occurred_at": _CLOSE_TIME,
    }
    defaults.update(overrides)
    return DataQualityChanged(**defaults)  # type: ignore[arg-type]


def _make_regime_updated(**overrides: object) -> RegimeUpdated:
    defaults: dict[str, object] = {
        "regime": "bull_trend",
        "evaluation_time": _CLOSE_TIME,
        "feature_vector_ref": FeatureVectorRef("XAU/USD|2026-07-10T12:05:00+00:00|v1"),
        "classification_ref": ClassificationRef(
            "XAU/USD|v1|2026-07-10T12:05:00+00:00|v1|v1"
        ),
    }
    defaults.update(overrides)
    return RegimeUpdated(**defaults)  # type: ignore[arg-type]


_FACTORIES = (
    _make_candle_closed,
    _make_run_completed,
    _make_no_trade_recorded,
    _make_system_halted,
    _make_system_resumed,
    _make_data_quality_changed,
    _make_regime_updated,
)


# --- construction succeeds with valid, documented fields -------------------


def test_candle_closed_constructs_with_valid_fields() -> None:
    event = _make_candle_closed()
    assert event.event_type == "CandleClosed"
    assert event.open.as_decimal_string() == "1900.00"
    assert event.high.as_decimal_string() == "1905.00"
    assert event.low.as_decimal_string() == "1899.00"
    assert event.close.as_decimal_string() == "1903.50"


def test_run_completed_constructs_with_valid_fields() -> None:
    event = _make_run_completed(outcome="no_trade")
    assert event.event_type == "RunCompleted"
    assert event.outcome == "no_trade"


def test_no_trade_recorded_constructs_with_valid_fields() -> None:
    event = _make_no_trade_recorded()
    assert event.event_type == "NoTradeRecorded"


def test_system_halted_constructs_with_valid_fields() -> None:
    event = _make_system_halted()
    assert event.event_type == "SystemHalted"


def test_system_resumed_constructs_with_valid_fields() -> None:
    event = _make_system_resumed()
    assert event.event_type == "SystemResumed"


# --- schema-version presence & stable event_type --------------------------


@pytest.mark.parametrize("factory", _FACTORIES)
def test_every_event_has_a_schema_version(factory: object) -> None:
    event = factory()  # type: ignore[operator]
    assert event.schema_version == "1.0.0"


@pytest.mark.parametrize(
    ("factory", "expected_type"),
    [
        (_make_candle_closed, "CandleClosed"),
        (_make_run_completed, "RunCompleted"),
        (_make_no_trade_recorded, "NoTradeRecorded"),
        (_make_system_halted, "SystemHalted"),
        (_make_system_resumed, "SystemResumed"),
        (_make_data_quality_changed, "DataQualityChanged"),
        (_make_regime_updated, "RegimeUpdated"),
    ],
)
def test_every_event_has_a_stable_event_type(
    factory: object, expected_type: str
) -> None:
    event = factory()  # type: ignore[operator]
    assert event.event_type == expected_type


def test_event_type_mismatch_is_rejected() -> None:
    with pytest.raises(ValueError, match="event_type"):
        _make_candle_closed(event_type="RunCompleted")


def test_schema_version_mismatch_is_rejected() -> None:
    with pytest.raises(ValueError, match="schema_version"):
        _make_candle_closed(schema_version="9.9.9")


# --- immutability ------------------------------------------------------


def test_candle_closed_is_immutable() -> None:
    event = _make_candle_closed()
    with pytest.raises(dataclasses.FrozenInstanceError):
        event.candle_id = CandleId("different")  # type: ignore[misc]


def test_run_completed_is_immutable() -> None:
    event = _make_run_completed()
    with pytest.raises(dataclasses.FrozenInstanceError):
        event.outcome = "vetoed"  # type: ignore[misc]


def test_system_halted_is_immutable() -> None:
    event = _make_system_halted()
    with pytest.raises(dataclasses.FrozenInstanceError):
        event.halt_id = HaltId("different")  # type: ignore[misc]


# --- deterministic serialisation ----------------------------------------


def test_serialize_event_is_deterministic_across_equal_instances() -> None:
    a = _make_candle_closed()
    b = _make_candle_closed()
    assert a is not b
    assert serialize_event(a) == serialize_event(b)


def test_serialize_event_is_deterministic_across_repeated_calls() -> None:
    event = _make_run_completed()
    assert serialize_event(event) == serialize_event(event)


def test_serialize_event_encodes_datetime_losslessly() -> None:
    event = _make_candle_closed()
    payload = serialize_event(event)
    assert "2026-07-10T12:05:00+00:00" in payload


# --- missing required field rejection ------------------------------------


def test_candle_closed_rejects_missing_required_field() -> None:
    with pytest.raises(TypeError):
        CandleClosed(candle_id=CandleId("x"), timeframe="5m")  # type: ignore[call-arg]


def test_run_completed_rejects_missing_required_field() -> None:
    with pytest.raises(TypeError):
        RunCompleted(  # type: ignore[call-arg]
            correlation_id=CorrelationId("r"), outcome="published"
        )


def test_system_halted_rejects_missing_required_field() -> None:
    with pytest.raises(TypeError):
        SystemHalted(halt_id=HaltId("h"))  # type: ignore[call-arg]


# --- unknown-field rejection ----------------------------------------------


def test_candle_closed_rejects_unknown_field() -> None:
    with pytest.raises(TypeError):
        _make_candle_closed(unexpected_field="nope")


def test_no_trade_recorded_rejects_unknown_field() -> None:
    with pytest.raises(TypeError):
        _make_no_trade_recorded(not_a_real_field="nope")


# --- invalid identifier rejection -----------------------------------------


def test_candle_closed_rejects_empty_candle_id() -> None:
    with pytest.raises(ValueError, match="candle_id"):
        _make_candle_closed(candle_id=CandleId(""))


def test_run_completed_rejects_empty_correlation_id() -> None:
    with pytest.raises(ValueError, match="correlation_id"):
        _make_run_completed(correlation_id=CorrelationId(""))


def test_run_completed_rejects_whitespace_only_fingerprint_ref() -> None:
    with pytest.raises(ValueError, match="fingerprint_ref"):
        _make_run_completed(fingerprint_ref=FingerprintRef("   "))


def test_system_halted_rejects_empty_halt_id() -> None:
    with pytest.raises(ValueError, match="halt_id"):
        _make_system_halted(halt_id=HaltId(""))


def test_no_trade_recorded_rejects_empty_reason_codes() -> None:
    with pytest.raises(ValueError, match="reason_codes"):
        _make_no_trade_recorded(reason_codes=())


def test_system_halted_rejects_empty_reasons() -> None:
    with pytest.raises(ValueError, match="reasons"):
        _make_system_halted(reasons=())


# --- invalid enum rejection -------------------------------------------


def test_candle_closed_rejects_invalid_timeframe() -> None:
    with pytest.raises(ValueError, match="timeframe"):
        _make_candle_closed(timeframe="3m")


def test_run_completed_rejects_invalid_outcome() -> None:
    with pytest.raises(ValueError, match="outcome"):
        _make_run_completed(outcome="maybe")


# --- invalid OHLC relationship rejection (ADR-0003; no float involved) -----


def test_candle_closed_rejects_high_below_open() -> None:
    with pytest.raises(ValueError, match="high"):
        _make_candle_closed(high=Price.from_str("1899.50"))  # below open (1900.00)


def test_candle_closed_rejects_high_below_close() -> None:
    with pytest.raises(ValueError, match="high"):
        _make_candle_closed(high=Price.from_str("1901.00"))  # below close (1903.50)


def test_candle_closed_rejects_low_above_close() -> None:
    with pytest.raises(ValueError, match="low"):
        _make_candle_closed(low=Price.from_str("1904.00"))  # above close (1903.50)


def test_candle_closed_rejects_low_above_open() -> None:
    with pytest.raises(ValueError, match="low"):
        _make_candle_closed(
            open=Price.from_str("1900.00"), low=Price.from_str("1900.50")
        )


def test_candle_closed_accepts_doji_where_high_equals_low() -> None:
    """A flat candle (open == high == low == close) is valid — the
    relational checks use >=/<=, not strict inequalities."""
    flat = Price.from_str("1900.00")
    event = _make_candle_closed(open=flat, high=flat, low=flat, close=flat)
    assert event.high == event.low == event.open == event.close


def test_candle_closed_ohlc_comparison_is_exact_across_mismatched_scales() -> None:
    """1900.5 (scale=1) and 1900.50 (scale=2) are the same numeric value
    but different mantissa/scale pairs (ADR-0003 rule 4) — validation
    must compare them correctly via rescaling, never via float."""
    event = _make_candle_closed(
        open=Price.from_str("1900.5"),
        high=Price.from_str("1900.50"),
        low=Price.from_str("1900.5"),
        close=Price.from_str("1900.50"),
    )
    assert event.high.as_decimal_string() == "1900.50"


def test_candle_closed_rejects_non_positive_price() -> None:
    with pytest.raises(ValueError, match="mantissa must be a positive integer"):
        _make_candle_closed(low=Price(mantissa=0, scale=2))


# --- naive timestamp rejection ---------------------------------------------


def test_candle_closed_rejects_naive_close_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _make_candle_closed(close_time=datetime(2026, 7, 10, 12, 5))


def test_run_completed_rejects_naive_evaluation_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _make_run_completed(evaluation_time=datetime(2026, 7, 10, 12, 5))


def test_system_halted_rejects_naive_occurred_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _make_system_halted(occurred_at=datetime(2026, 7, 10, 12, 0))


# --- non-UTC timestamp rejection --------------------------------------------


def test_candle_closed_rejects_non_utc_close_time() -> None:
    non_utc = datetime(2026, 7, 10, 12, 5, tzinfo=timezone(timedelta(hours=1)))
    with pytest.raises(ValueError, match="must be UTC"):
        _make_candle_closed(close_time=non_utc)


def test_system_resumed_rejects_non_utc_occurred_at() -> None:
    non_utc = datetime(2026, 7, 10, 12, 5, tzinfo=timezone(timedelta(hours=-5)))
    with pytest.raises(ValueError, match="must be UTC"):
        _make_system_resumed(occurred_at=non_utc)


# --- DataQualityChanged (Milestone 2) --------------------------------------


def test_data_quality_changed_constructs_with_valid_fields() -> None:
    event = _make_data_quality_changed()
    assert event.event_type == "DataQualityChanged"
    assert event.layer == "L2"
    assert event.previous_state == "verified"
    assert event.new_state == "suspect"


def test_data_quality_changed_is_immutable() -> None:
    event = _make_data_quality_changed()
    with pytest.raises(dataclasses.FrozenInstanceError):
        event.new_state = "bad"  # type: ignore[misc]


def test_data_quality_changed_rejects_empty_data_region() -> None:
    with pytest.raises(ValueError, match="data_region"):
        _make_data_quality_changed(data_region=DataRegionRef(""))


def test_data_quality_changed_rejects_invalid_layer() -> None:
    with pytest.raises(ValueError, match="layer"):
        _make_data_quality_changed(layer="L4")


def test_data_quality_changed_rejects_invalid_previous_state() -> None:
    with pytest.raises(ValueError, match="previous_state"):
        _make_data_quality_changed(previous_state="unknown")


def test_data_quality_changed_rejects_invalid_new_state() -> None:
    with pytest.raises(ValueError, match="new_state"):
        _make_data_quality_changed(new_state="unknown")


def test_data_quality_changed_rejects_identical_previous_and_new_state() -> None:
    with pytest.raises(ValueError, match="must differ"):
        _make_data_quality_changed(previous_state="verified", new_state="verified")


def test_data_quality_changed_rejects_empty_reasons() -> None:
    with pytest.raises(ValueError, match="reasons"):
        _make_data_quality_changed(reasons=())


def test_data_quality_changed_rejects_naive_occurred_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _make_data_quality_changed(occurred_at=datetime(2026, 7, 10, 12, 5))


def test_data_quality_changed_rejects_non_utc_occurred_at() -> None:
    non_utc = datetime(2026, 7, 10, 12, 5, tzinfo=timezone(timedelta(hours=1)))
    with pytest.raises(ValueError, match="must be UTC"):
        _make_data_quality_changed(occurred_at=non_utc)


def test_data_quality_changed_rejects_missing_required_field() -> None:
    with pytest.raises(TypeError):
        DataQualityChanged(data_region=DataRegionRef("x"), layer="L2")  # type: ignore[call-arg]


def test_data_quality_changed_rejects_unknown_field() -> None:
    with pytest.raises(TypeError):
        _make_data_quality_changed(not_a_real_field="nope")


# --- RegimeUpdated (Milestone 3) --------------------------------------------


def test_regime_updated_constructs_with_valid_fields() -> None:
    event = _make_regime_updated()
    assert event.event_type == "RegimeUpdated"
    assert event.regime == "bull_trend"


def test_regime_updated_accepts_every_taxonomy_id_including_tier_b() -> None:
    """Schema-level: Tier B (accumulation/distribution) occupies a stable
    schema slot (ADR-0002) — the *contract* must accept it structurally.
    Only the engine (intelligence.regime) enforces it is never actually
    emitted; that is a separate, engine-level test."""
    for regime_id in (
        "bull_trend",
        "bear_trend",
        "bull_expansion",
        "bear_expansion",
        "balanced_range",
        "compression",
        "transition",
        "uncertain",
        "accumulation",
        "distribution",
    ):
        assert _make_regime_updated(regime=regime_id).regime == regime_id


def test_regime_updated_is_immutable() -> None:
    event = _make_regime_updated()
    with pytest.raises(dataclasses.FrozenInstanceError):
        event.regime = "bear_trend"  # type: ignore[misc]


def test_regime_updated_rejects_invalid_regime() -> None:
    with pytest.raises(ValueError, match="regime"):
        _make_regime_updated(regime="not_a_real_regime")


def test_regime_updated_rejects_naive_evaluation_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _make_regime_updated(evaluation_time=datetime(2026, 7, 10, 12, 5))


def test_regime_updated_rejects_non_utc_evaluation_time() -> None:
    non_utc = datetime(2026, 7, 10, 12, 5, tzinfo=timezone(timedelta(hours=1)))
    with pytest.raises(ValueError, match="must be UTC"):
        _make_regime_updated(evaluation_time=non_utc)


def test_regime_updated_rejects_empty_feature_vector_ref() -> None:
    with pytest.raises(ValueError, match="feature_vector_ref"):
        _make_regime_updated(feature_vector_ref=FeatureVectorRef(""))


def test_regime_updated_rejects_empty_classification_ref() -> None:
    with pytest.raises(ValueError, match="classification_ref"):
        _make_regime_updated(classification_ref=ClassificationRef(""))


def test_regime_updated_rejects_missing_required_field() -> None:
    with pytest.raises(TypeError):
        RegimeUpdated(regime="bull_trend", evaluation_time=_CLOSE_TIME)  # type: ignore[call-arg]


def test_regime_updated_rejects_unknown_field() -> None:
    with pytest.raises(TypeError):
        _make_regime_updated(not_a_real_field="nope")
