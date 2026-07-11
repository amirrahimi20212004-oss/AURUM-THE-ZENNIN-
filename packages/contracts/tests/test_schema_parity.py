"""Proves the canonical JSON Schema files and the Python binding agree.

This is what makes the Python dataclasses in `aurum_contracts.events` an
*explicitly declared* binding rather than an independent hand-written
guess: every event, once constructed and serialised, is validated
against its own schema file with a real JSON Schema validator
(`jsonschema`), including format checking (UTC/aware `date-time`
strings) and `additionalProperties: false` (unknown-field rejection at
the schema level, mirroring the dataclass's own TypeError behaviour).
"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from aurum_contracts.events import (
    CandleClosed,
    DataQualityChanged,
    NoTradeRecorded,
    RunCompleted,
    SystemHalted,
    SystemResumed,
    serialize_event,
)
from aurum_contracts.identifiers import (
    CandleId,
    CorrelationId,
    DataRegionRef,
    FingerprintRef,
    HaltId,
    RecordId,
)
from aurum_contracts.price import Price

_SCHEMAS_DIR = Path(__file__).resolve().parent.parent / "schemas"
_CLOSE_TIME = datetime(2026, 7, 10, 12, 5, tzinfo=UTC)

_CASES = [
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
    ),
    (
        "run_completed.v1.schema.json",
        RunCompleted(
            correlation_id=CorrelationId("run-1"),
            evaluation_time=_CLOSE_TIME,
            outcome="published",
            fingerprint_ref=FingerprintRef("fp-1"),
        ),
    ),
    (
        "no_trade_recorded.v1.schema.json",
        NoTradeRecorded(
            correlation_id=CorrelationId("run-1"),
            evaluation_time=_CLOSE_TIME,
            record_id=RecordId("rec-1"),
            reason_codes=("REGIME_INCOMPATIBLE",),
        ),
    ),
    (
        "system_halted.v1.schema.json",
        SystemHalted(
            halt_id=HaltId("halt-1"), occurred_at=_CLOSE_TIME, reasons=("FEED_STALE",)
        ),
    ),
    (
        "system_resumed.v1.schema.json",
        SystemResumed(
            halt_id=HaltId("halt-1"),
            occurred_at=_CLOSE_TIME,
            reasons=("FEED_RESTORED",),
        ),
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
    ),
]


def _load_schema(filename: str) -> dict[str, Any]:
    return json.loads((_SCHEMAS_DIR / filename).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


@pytest.mark.parametrize(("schema_filename", "event"), _CASES)
def test_serialised_event_validates_against_its_schema(
    schema_filename: str, event: object
) -> None:
    schema = _load_schema(schema_filename)
    payload = json.loads(serialize_event(event))  # type: ignore[arg-type]
    jsonschema.validate(
        instance=payload, schema=schema, format_checker=jsonschema.FormatChecker()
    )


@pytest.mark.parametrize(("schema_filename", "event"), _CASES)
def test_schema_rejects_unknown_field_same_as_binding(
    schema_filename: str, event: object
) -> None:
    schema = _load_schema(schema_filename)
    assert schema.get("additionalProperties") is False
    payload = json.loads(serialize_event(event))  # type: ignore[arg-type]
    payload["unexpected_extra_field"] = "nope"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=payload, schema=schema)


@pytest.mark.parametrize(("schema_filename", "event"), _CASES)
def test_schema_required_fields_match_binding_fields(
    schema_filename: str, event: object
) -> None:
    schema = _load_schema(schema_filename)
    payload = json.loads(serialize_event(event))  # type: ignore[arg-type]
    assert set(schema["required"]) == set(payload.keys())


def test_every_schema_file_is_covered_by_a_parity_case() -> None:
    covered = {filename for filename, _ in _CASES}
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
