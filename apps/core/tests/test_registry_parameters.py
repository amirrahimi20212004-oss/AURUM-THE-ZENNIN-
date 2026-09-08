"""Parameter registry tests (ADR-0012, implements ADR-0005) —
`registry.parameters`/`parameter_versions`: idempotent registration,
versioned values, DecimalValue round-trip, and conflict detection
(Replayability P0, F6). Requires a real Postgres with migrations
applied.

Every parameter_id introduced by a conflict test is uuid-suffixed:
registration is idempotent on the key and this test DB is persistent
across runs, so a fixed literal id would silently reuse a previous
run's row (and its old field values) instead of exercising this run's
own registration. The same pattern
`test_marketdata_instrument_registry.py` established. The four
pre-existing `FP-900x` literals are left as they are — changing them is
not in F6's scope, and every assertion made against them holds on a
re-used row as well as a fresh one.
"""

import uuid

import pytest
from aurum_contracts import DecimalValue

from aurum_core.registry import (
    ParameterVersionConflictError,
    ensure_parameter,
    get_parameter,
    get_parameter_value,
    register_parameter_version,
)


def _unique_parameter_id() -> str:
    """A parameter_id no previous test run can have registered."""
    return f"FP-T{uuid.uuid4().hex[:12]}"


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
    """Idempotent on an *identical* re-registration only.

    Until F6 this test also asserted that re-registering `v1` with a
    different value silently kept the stored one — the exact
    silent-divergence F6 closes. That half now lives in
    `test_register_parameter_version_raises_on_conflicting_value`,
    inverted: it raises. `description` still varies freely (D3).
    """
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
        value=DecimalValue.from_str("20"),
        description="a different description is not a conflict",
    )
    assert first == second
    assert (
        get_parameter_value(parameter_id="FP-9003", version="v1").to_decimal()
        == DecimalValue.from_str("20").to_decimal()
    )


def test_register_parameter_version_raises_on_conflicting_value() -> None:
    parameter_id = _unique_parameter_id()
    ensure_parameter(
        parameter_id=parameter_id,
        display_alias="conflict_param",
        owner_module="intelligence",
        description="A test parameter.",
        unit="candles",
    )
    register_parameter_version(
        parameter_id=parameter_id,
        version="v1",
        value=DecimalValue.from_str("20"),
        description="initial",
    )
    with pytest.raises(ParameterVersionConflictError, match="Register a new version"):
        register_parameter_version(
            parameter_id=parameter_id,
            version="v1",
            value=DecimalValue.from_str("99"),
            description="a genuinely different value",
        )
    # Nothing was written: the stored value is untouched (P-06).
    assert (
        get_parameter_value(parameter_id=parameter_id, version="v1").to_decimal()
        == DecimalValue.from_str("20").to_decimal()
    )


def test_register_parameter_version_conflict_message_names_both_values() -> None:
    """Also pins D2: comparison is structural, so a scale-only change is
    a real conflict — `0.10` (mantissa 10, scale 2) and `0.100`
    (mantissa 100, scale 3) are different values even though both equal
    one tenth."""
    parameter_id = _unique_parameter_id()
    ensure_parameter(
        parameter_id=parameter_id,
        display_alias="scale_param",
        owner_module="intelligence",
        description="A test parameter.",
        unit="fraction",
    )
    register_parameter_version(
        parameter_id=parameter_id,
        version="v1",
        value=DecimalValue.from_str("0.10"),
        description="initial",
    )
    with pytest.raises(ParameterVersionConflictError) as excinfo:
        register_parameter_version(
            parameter_id=parameter_id,
            version="v1",
            value=DecimalValue.from_str("0.100"),
            description="same magnitude, different scale",
        )
    message = str(excinfo.value)
    assert "0.100" in message
    assert "mantissa=10," in message and "scale=2" in message
    assert "mantissa=100," in message and "scale=3" in message
    assert parameter_id in message


def test_register_parameter_version_accepts_a_genuinely_new_version() -> None:
    """The remedy the conflict message names must actually work."""
    parameter_id = _unique_parameter_id()
    ensure_parameter(
        parameter_id=parameter_id,
        display_alias="versioned_param",
        owner_module="intelligence",
        description="A test parameter.",
        unit="candles",
    )
    first = register_parameter_version(
        parameter_id=parameter_id,
        version="v1",
        value=DecimalValue.from_str("20"),
        description="initial",
    )
    second = register_parameter_version(
        parameter_id=parameter_id,
        version="v2",
        value=DecimalValue.from_str("99"),
        description="a new value under its own version",
    )
    assert first != second
    assert (
        get_parameter_value(parameter_id=parameter_id, version="v1").to_decimal()
        == DecimalValue.from_str("20").to_decimal()
    )
    assert (
        get_parameter_value(parameter_id=parameter_id, version="v2").to_decimal()
        == DecimalValue.from_str("99").to_decimal()
    )


def test_ensure_parameter_raises_on_conflicting_allowed_range() -> None:
    parameter_id = _unique_parameter_id()
    ensure_parameter(
        parameter_id=parameter_id,
        display_alias="bounded_param",
        owner_module="intelligence",
        description="A test parameter with bounds.",
        unit="candles",
        allowed_min=DecimalValue.from_str("1"),
        allowed_max=DecimalValue.from_str("500"),
    )
    with pytest.raises(ParameterVersionConflictError) as excinfo:
        ensure_parameter(
            parameter_id=parameter_id,
            display_alias="bounded_param",
            owner_module="intelligence",
            description="A test parameter with bounds.",
            unit="candles",
            allowed_min=DecimalValue.from_str("1"),
            allowed_max=DecimalValue.from_str("999"),
        )
    message = str(excinfo.value)
    assert "allowed_max" in message
    assert "allowed_min" not in message  # the matching bound is not reported
    # The stored bounds are untouched.
    row = get_parameter(parameter_id)
    assert row["allowed_max"].to_decimal() == DecimalValue.from_str("500").to_decimal()


def test_ensure_parameter_raises_on_conflicting_unit_or_owner_module() -> None:
    """Every differing field is reported at once, not just the first."""
    parameter_id = _unique_parameter_id()
    ensure_parameter(
        parameter_id=parameter_id,
        display_alias="drifting_param",
        owner_module="intelligence",
        description="A test parameter.",
        unit="candles",
    )
    with pytest.raises(ParameterVersionConflictError) as excinfo:
        ensure_parameter(
            parameter_id=parameter_id,
            display_alias="drifting_param",
            owner_module="risk",
            description="A test parameter.",
            unit="minutes",
        )
    message = str(excinfo.value)
    assert "owner_module" in message
    assert "unit" in message
    assert "display_alias" not in message  # the matching field is not reported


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
