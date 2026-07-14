"""`marketdata.providers.activation` tests (Milestone 15 Part F). Pure —
no database required, no network call, no real credential of any kind.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from aurum_core.common.config import Settings
from aurum_core.marketdata.providers.activation import (
    PreflightResult,
    WirePrecisionError,
    WireTimestampError,
    assert_wire_timestamp_is_unambiguous_utc,
    assert_wire_value_is_exact_decimal_string,
    compute_activation_state,
    credential_env_var_name,
    generate_activation_checklist,
    has_credential_configured,
    run_preflight_check,
)
from aurum_core.marketdata.providers.bootstrap import (
    FIXTURE_PROVIDER_ID,
    OANDA_PROVIDER_ID,
    build_provider_registry,
)
from aurum_core.marketdata.providers.registry import ProviderRegistry

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"
_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _registry() -> ProviderRegistry:
    return build_provider_registry(fixture_dir=_FIXTURE_DIR)


# --- credential env var names / presence -------------------------------


def test_credential_env_var_name_is_none_for_fixture() -> None:
    assert credential_env_var_name(FIXTURE_PROVIDER_ID) is None


def test_credential_env_var_name_is_none_for_unknown_provider() -> None:
    assert credential_env_var_name("not-a-real-provider") is None


@pytest.mark.parametrize(
    ("provider_id", "expected_env_var"),
    [
        ("london_strategic_edge", "AURUM_MARKETDATA_LSE_API_KEY"),
        ("oanda", "AURUM_MARKETDATA_OANDA_ACCOUNT_TOKEN"),
        ("twelve_data", "AURUM_MARKETDATA_TWELVE_DATA_API_KEY"),
        ("massive", "AURUM_MARKETDATA_MASSIVE_API_KEY"),
        ("finnhub", "AURUM_MARKETDATA_FINNHUB_API_KEY"),
    ],
)
def test_credential_env_var_name_matches_config_convention(
    provider_id: str, expected_env_var: str
) -> None:
    assert credential_env_var_name(provider_id) == expected_env_var


def test_has_credential_configured_is_false_by_default() -> None:
    settings = Settings()
    assert has_credential_configured(OANDA_PROVIDER_ID, settings=settings) is False


def test_has_credential_configured_is_true_when_set() -> None:
    settings = Settings(marketdata_oanda_account_token="not-a-real-secret")
    assert has_credential_configured(OANDA_PROVIDER_ID, settings=settings) is True


def test_has_credential_configured_never_exposes_the_value_itself() -> None:
    """The return type is `bool` — there is no code path in this
    function that could leak the credential string itself."""
    settings = Settings(marketdata_oanda_account_token="not-a-real-secret")
    result = has_credential_configured(OANDA_PROVIDER_ID, settings=settings)
    assert result is True
    assert not isinstance(result, str)


# --- activation state: never reaches "active"/"live" -------------------


def test_activation_state_for_fixture_needs_no_credential() -> None:
    assert (
        compute_activation_state(FIXTURE_PROVIDER_ID, settings=Settings())
        == "no_credential_required"
    )


def test_activation_state_is_not_configured_without_credential() -> None:
    assert (
        compute_activation_state(OANDA_PROVIDER_ID, settings=Settings())
        == "not_configured"
    )


def test_activation_state_is_credential_present_unverified_with_credential() -> None:
    settings = Settings(marketdata_oanda_account_token="not-a-real-secret")
    assert (
        compute_activation_state(OANDA_PROVIDER_ID, settings=settings)
        == "credential_present_unverified"
    )


def test_activation_state_vocabulary_never_includes_active_or_live() -> None:
    """Structural proof, not just documentation: no combination of
    inputs can ever produce anything beyond `credential_present_unverified`
    — the type itself has no "active"/"live"/"verified" member."""
    import typing

    from aurum_core.marketdata.providers.activation import ActivationState

    allowed = set(typing.get_args(ActivationState))
    assert allowed == {
        "no_credential_required",
        "not_configured",
        "credential_present_unverified",
    }


# --- exact-precision validation gate ------------------------------------


def test_precision_gate_accepts_a_valid_decimal_string() -> None:
    assert assert_wire_value_is_exact_decimal_string("1900.12") == "1900.12"


def test_precision_gate_rejects_a_float() -> None:
    with pytest.raises(WirePrecisionError, match="float"):
        assert_wire_value_is_exact_decimal_string(1900.12)


def test_precision_gate_rejects_an_int() -> None:
    with pytest.raises(WirePrecisionError):
        assert_wire_value_is_exact_decimal_string(1900)


def test_precision_gate_rejects_a_bool() -> None:
    with pytest.raises(WirePrecisionError):
        assert_wire_value_is_exact_decimal_string(True)


def test_precision_gate_rejects_a_non_numeric_string() -> None:
    with pytest.raises(WirePrecisionError):
        assert_wire_value_is_exact_decimal_string("not-a-number")


# --- timestamp/timezone validation gate ---------------------------------


def test_timestamp_gate_accepts_an_explicit_utc_offset() -> None:
    result = assert_wire_timestamp_is_unambiguous_utc("2026-01-05T12:00:00+00:00")
    assert result == _NOW


def test_timestamp_gate_accepts_a_non_utc_explicit_offset_and_converts() -> None:
    result = assert_wire_timestamp_is_unambiguous_utc("2026-01-05T07:00:00-05:00")
    assert result == _NOW


def test_timestamp_gate_rejects_a_naive_timestamp() -> None:
    with pytest.raises(WireTimestampError, match="no timezone"):
        assert_wire_timestamp_is_unambiguous_utc("2026-01-05T12:00:00")


def test_timestamp_gate_rejects_an_unparseable_string() -> None:
    with pytest.raises(WireTimestampError):
        assert_wire_timestamp_is_unambiguous_utc("not-a-timestamp")


# --- preflight check -----------------------------------------------------


def test_preflight_check_reports_failure_for_a_boundary_only_adapter() -> None:
    provider = _registry().get(OANDA_PROVIDER_ID)
    result = run_preflight_check(
        provider, instrument="XAU_USD", resolution="M1", at=_NOW
    )
    assert isinstance(result, PreflightResult)
    assert result.connection_succeeded is False
    assert result.raw_error is not None
    assert result.provider_id == OANDA_PROVIDER_ID


def test_preflight_check_succeeds_for_the_fully_functional_fixture_adapter() -> None:
    provider = _registry().get(FIXTURE_PROVIDER_ID)
    result = run_preflight_check(
        provider, instrument="XAU/USD", resolution="1m", at=_NOW
    )
    assert result.connection_succeeded is True
    assert result.raw_error is None


# --- human-readable checklist --------------------------------------------


def test_checklist_mentions_the_credential_env_var_and_activation_state() -> None:
    provider = _registry().get(OANDA_PROVIDER_ID)
    checklist = generate_activation_checklist(provider, settings=Settings())
    assert "AURUM_MARKETDATA_OANDA_ACCOUNT_TOKEN" in checklist
    assert "not_configured" in checklist


def test_checklist_for_fixture_states_no_credential_is_required() -> None:
    provider = _registry().get(FIXTURE_PROVIDER_ID)
    checklist = generate_activation_checklist(provider, settings=Settings())
    assert "no_credential_required" in checklist
    assert "none required" in checklist
