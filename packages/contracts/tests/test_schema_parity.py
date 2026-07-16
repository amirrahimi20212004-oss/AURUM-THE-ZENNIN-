"""Proves the canonical JSON Schema files and the Python binding agree.

This is what makes the Python dataclasses in `aurum_contracts.events`
(and the sibling `feature_vector`/`regime` modules) an *explicitly
declared* binding rather than an independent hand-written guess: every
object, once constructed and serialised, is validated against its own
schema file with a real JSON Schema validator (`jsonschema`), including
format checking (UTC/aware `date-time` strings) and
`additionalProperties: false` (unknown-field rejection at the schema
level, mirroring the dataclass's own TypeError behaviour).
"""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from aurum_contracts.decimal_value import DecimalValue
from aurum_contracts.events import (
    CandleClosed,
    DataQualityChanged,
    DatasetCertificationCompleted,
    DatasetImported,
    DatasetRejected,
    DatasetSuperseded,
    NoTradeRecorded,
    RegimeUpdated,
    RunCompleted,
    SystemHalted,
    SystemResumed,
    serialize_event,
)
from aurum_contracts.feature_vector import (
    FeatureValueEntry,
    FeatureVector,
    serialize_feature_vector,
)
from aurum_contracts.identifiers import (
    CandleId,
    ClassificationRef,
    CorrelationId,
    DataRegionRef,
    DatasetId,
    FeatureId,
    FeatureVectorRef,
    FingerprintRef,
    HaltId,
    RecordId,
)
from aurum_contracts.price import Price
from aurum_contracts.regime import RegimeRecord, serialize_regime_record

_SCHEMAS_DIR = Path(__file__).resolve().parent.parent / "schemas"
_CLOSE_TIME = datetime(2026, 7, 10, 12, 5, tzinfo=UTC)

_CASES: list[tuple[str, object, Callable[[Any], str]]] = [
    (
        "candle_closed.v1.schema.json",
        CandleClosed(
            candle_id=CandleId("XAUUSD-5m-20260710T1205Z"),
            timeframe="5m",
            open=Price.from_str("1900.00"),
            high=Price.from_str("1905.00"),
            low=Price.from_str("1899.00"),
            close=Price.from_str("1903.50"),
            close_time=_CLOSE_TIME,
        ),
        serialize_event,
    ),
    (
        "run_completed.v1.schema.json",
        RunCompleted(
            correlation_id=CorrelationId("run-1"),
            evaluation_time=_CLOSE_TIME,
            outcome="published",
            fingerprint_ref=FingerprintRef("fp-1"),
        ),
        serialize_event,
    ),
    (
        "no_trade_recorded.v1.schema.json",
        NoTradeRecorded(
            correlation_id=CorrelationId("run-1"),
            evaluation_time=_CLOSE_TIME,
            record_id=RecordId("rec-1"),
            reason_codes=("REGIME_INCOMPATIBLE",),
        ),
        serialize_event,
    ),
    (
        "system_halted.v1.schema.json",
        SystemHalted(
            halt_id=HaltId("halt-1"), occurred_at=_CLOSE_TIME, reasons=("FEED_STALE",)
        ),
        serialize_event,
    ),
    (
        "system_resumed.v1.schema.json",
        SystemResumed(
            halt_id=HaltId("halt-1"),
            occurred_at=_CLOSE_TIME,
            reasons=("FEED_RESTORED",),
        ),
        serialize_event,
    ),
    (
        "data_quality_changed.v1.schema.json",
        DataQualityChanged(
            data_region=DataRegionRef(
                "XAU/USD|L2|5m|2026-07-10T00:00:00+00:00/2026-07-10T12:00:00+00:00"
            ),
            layer="L2",
            previous_state="verified",
            new_state="suspect",
            reasons=("MISSING_INTERVAL",),
            occurred_at=_CLOSE_TIME,
        ),
        serialize_event,
    ),
    (
        "regime_updated.v1.schema.json",
        RegimeUpdated(
            regime="bull_trend",
            evaluation_time=_CLOSE_TIME,
            feature_vector_ref=FeatureVectorRef("XAU/USD|2026-07-10T12:05:00+00:00|v1"),
            classification_ref=ClassificationRef(
                "XAU/USD|v1|2026-07-10T12:05:00+00:00|v1|v1"
            ),
        ),
        serialize_event,
    ),
    (
        "feature_vector.v1.schema.json",
        FeatureVector(
            instrument="XAU/USD",
            evaluation_time=_CLOSE_TIME,
            vector_schema_version="v1",
            entries=(
                FeatureValueEntry(
                    feature_id=FeatureId("F-VOL-001"),
                    definition_version="v1",
                    value=DecimalValue.from_str("1.23"),
                    status="OK",
                ),
                FeatureValueEntry(
                    feature_id=FeatureId("F-TIME-001"),
                    definition_version="v1",
                    value=None,
                    status="WARMUP",
                ),
            ),
            source_candle_ids=(CandleId("XAU/USD|5m|2026-07-10T12:05:00+00:00|v1"),),
            dataset_versions="v1",
        ),
        serialize_feature_vector,
    ),
    (
        "dataset_imported.v1.schema.json",
        DatasetImported(
            dataset_id=DatasetId("XAUUSD|5m|sample|rev-1"),
            canonical_instrument="XAU/USD",
            timeframe="5m",
            source_provider="sample",
            source_dataset_id="sample-xauusd-5m",
            source_revision="rev-1",
            row_count=100,
            imported_at=_CLOSE_TIME,
        ),
        serialize_event,
    ),
    (
        "dataset_certification_completed.v1.schema.json",
        DatasetCertificationCompleted(
            dataset_id=DatasetId("XAUUSD|5m|sample|rev-1"),
            certification_status="CERTIFIED",
            dataset_fingerprint=FingerprintRef("fp-dataset-1"),
            certified_at=_CLOSE_TIME,
        ),
        serialize_event,
    ),
    (
        "dataset_rejected.v1.schema.json",
        DatasetRejected(
            dataset_id=DatasetId("XAUUSD|5m|sample|rev-1"),
            reasons=("INVALID_OHLC",),
            rejected_at=_CLOSE_TIME,
        ),
        serialize_event,
    ),
    (
        "dataset_superseded.v1.schema.json",
        DatasetSuperseded(
            dataset_id=DatasetId("XAUUSD|5m|sample|rev-1"),
            superseded_by_dataset_id=DatasetId("XAUUSD|5m|sample|rev-2"),
            reason="corrected source revision",
            superseded_at=_CLOSE_TIME,
        ),
        serialize_event,
    ),
    (
        "regime_record.v1.schema.json",
        RegimeRecord(
            regime="transition",
            taxonomy_version="v1",
            engine_version="v1",
            config_version="v1",
            feature_vector_schema_version="v1",
            evaluation_time=_CLOSE_TIME,
            feature_vector_ref=FeatureVectorRef("XAU/USD|2026-07-10T12:05:00+00:00|v1"),
            condition_trace=("NO_THRESHOLDS_CONFIGURED",),
            scores=(("bull_trend", DecimalValue.from_str("0.00")),),
            previous_regime="bull_trend",
            dwell_count=0,
            from_regime="bull_trend",
            classification_ref=ClassificationRef(
                "XAU/USD|v1|2026-07-10T12:05:00+00:00|v1|v1"
            ),
        ),
        serialize_regime_record,
    ),
]


def _load_schema(filename: str) -> dict[str, Any]:
    return json.loads((_SCHEMAS_DIR / filename).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


@pytest.mark.parametrize(("schema_filename", "obj", "serialize"), _CASES)
def test_serialised_object_validates_against_its_schema(
    schema_filename: str, obj: object, serialize: Callable[[Any], str]
) -> None:
    schema = _load_schema(schema_filename)
    payload = json.loads(serialize(obj))
    jsonschema.validate(
        instance=payload, schema=schema, format_checker=jsonschema.FormatChecker()
    )


@pytest.mark.parametrize(("schema_filename", "obj", "serialize"), _CASES)
def test_schema_rejects_unknown_field_same_as_binding(
    schema_filename: str, obj: object, serialize: Callable[[Any], str]
) -> None:
    schema = _load_schema(schema_filename)
    assert schema.get("additionalProperties") is False
    payload = json.loads(serialize(obj))
    payload["unexpected_extra_field"] = "nope"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=payload, schema=schema)


@pytest.mark.parametrize(("schema_filename", "obj", "serialize"), _CASES)
def test_schema_required_fields_match_binding_fields(
    schema_filename: str, obj: object, serialize: Callable[[Any], str]
) -> None:
    schema = _load_schema(schema_filename)
    payload = json.loads(serialize(obj))
    assert set(schema["required"]) == set(payload.keys())


def test_every_schema_file_is_covered_by_a_parity_case() -> None:
    covered = {filename for filename, _, _ in _CASES}
    on_disk = {path.name for path in _SCHEMAS_DIR.glob("*.schema.json")}
    assert covered == on_disk


def test_price_defs_schema_matches_price_dataclass_fields() -> None:
    """Explicit structural check that candle_closed's $defs/price fragment
    has exactly the fields Price (aurum_contracts.price) declares — not
    just "validates one example", but "the schema's shape is the type's
    shape"."""
    schema = _load_schema("candle_closed.v1.schema.json")
    price_def = schema["$defs"]["price"]
    assert price_def["required"] == ["mantissa", "scale"]
    assert set(price_def["properties"].keys()) == {"mantissa", "scale"}
    assert price_def["additionalProperties"] is False
    for field in ("open", "high", "low", "close"):
        assert schema["properties"][field] == {"$ref": "#/$defs/price"}


def test_decimal_value_defs_schema_matches_decimal_value_dataclass_fields() -> None:
    """Same structural check as above, for DecimalValue (ADR-0010)."""
    schema = _load_schema("feature_vector.v1.schema.json")
    decimal_value_def = schema["$defs"]["decimal_value"]
    assert decimal_value_def["required"] == ["mantissa", "scale"]
    assert set(decimal_value_def["properties"].keys()) == {"mantissa", "scale"}
    assert decimal_value_def["additionalProperties"] is False
