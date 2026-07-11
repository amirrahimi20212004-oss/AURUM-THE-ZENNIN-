"""Parameter registry tests (ADR-0012, implements ADR-0005) —
`registry.parameters`/`parameter_versions`: idempotent registration,
versioned values, DecimalValue round-trip. Requires a real Postgres
with migrations applied.
"""

import pytest
from aurum_contracts import DecimalValue

from aurum_core.registry import (
    ensure_parameter,
    get_parameter,
    get_parameter_value,
    register_parameter_version,
)


def test_ensure_parameter_is_idempotent() -> None:
    first = ensure_parameter(
        parameter_id="FP-9001",
        display_alias="test_param",
        owner_module="intelligence",
        description="A test parameter.",
        unit="candles",
    )
    second = ensure_parameter(
        parameter_id="FP-9001",
        display_alias="test_param",
        owner_module="intelligence",
        description="A different description is ignored on the no-op path.",
        unit="candles",
    )
    assert first == second == "FP-9001"


def test_get_parameter_round_trips_allowed_range() -> None:
    ensure_parameter(
        parameter_id="FP-9002",
        display_alias="test_param_2",
        owner_module="intelligence",
        description="A test parameter with bounds.",
        unit="candles",
        allowed_min=DecimalValue.from_str("1"),
        allowed_max=DecimalValue.from_str("500"),
    )
    row = get_parameter("FP-9002")
    assert row["allowed_min"].to_decimal() == DecimalValue.from_str("1").to_decimal()
    assert row["allowed_max"].to_decimal() == DecimalValue.from_str("500").to_decimal()


def test_get_parameter_raises_for_unknown() -> None:
    with pytest.raises(LookupError):
        get_parameter("FP-9999")


def test_register_parameter_version_requires_existing_parameter() -> None:
    with pytest.raises(LookupError, match="ensure_parameter first"):
        register_parameter_version(
            parameter_id="FP-9998",
            version="v1",
            value=DecimalValue.from_str("20"),
            description="orphan version",
        )


def test_register_parameter_version_is_idempotent() -> None:
    ensure_parameter(
        parameter_id="FP-9003",
        display_alias="test_param_3",
        owner_module="intelligence",
        description="A test parameter.",
        unit="candles",
    )
    first = register_parameter_version(
        parameter_id="FP-9003",
        version="v1",
        value=DecimalValue.from_str("20"),
        description="initial",
    )
    second = register_parameter_version(
        parameter_id="FP-9003",
        version="v1",
        value=DecimalValue.from_str("99"),  # ignored on the no-op path
        description="a different value is ignored",
    )
    assert first == second
    assert (
        get_parameter_value(parameter_id="FP-9003", version="v1").to_decimal()
        == DecimalValue.from_str("20").to_decimal()
    )


def test_get_parameter_value_raises_for_unknown_version() -> None:
    ensure_parameter(
        parameter_id="FP-9004",
        display_alias="test_param_4",
        owner_module="intelligence",
        description="A test parameter.",
        unit="candles",
    )
    with pytest.raises(LookupError):
        get_parameter_value(parameter_id="FP-9004", version="v99")


def test_feature_engine_rolling_lookback_parameter_is_registered_and_valued() -> None:
    """Proves ADR-0012's own worked example — `FeatureEngine`'s rolling
    lookback — is a real registry entry, not a literal."""
    from aurum_core.intelligence.engine import (
        DEFAULT_ROLLING_LOOKBACK,
        ROLLING_LOOKBACK_PARAMETER_ID,
        ROLLING_LOOKBACK_PARAMETER_VERSION,
        bootstrap_feature_registry,
    )

    bootstrap_feature_registry()
    value = get_parameter_value(
        parameter_id=ROLLING_LOOKBACK_PARAMETER_ID,
        version=ROLLING_LOOKBACK_PARAMETER_VERSION,
    )
    assert int(value.to_decimal()) == DEFAULT_ROLLING_LOOKBACK
