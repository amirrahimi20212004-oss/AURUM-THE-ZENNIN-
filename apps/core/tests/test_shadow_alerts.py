"""`shadow.alerts` tests (`docs/19` §4/§7; ADR-0013 Part G): deterministic
alert **events** only — the (alert_type, severity) validation, and each
evaluator's threshold logic exactly as `docs/19` §4's table specifies.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.marketdata.providers.health import ProviderHealth
from aurum_core.marketdata.providers.latency import ProviderLatencyStatistics
from aurum_core.shadow.alerts import (
    Alert,
    evaluate_market_closed,
    evaluate_no_data,
    evaluate_provider_offline,
    evaluate_provider_slow,
    list_alerts,
    record_alert,
)
from aurum_core.shadow.session import start_shadow_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _new_session_id() -> str:
    session = start_shadow_session(
        provider="fixture",
        instrument=f"XAU/USD-ALERTS-{uuid4().hex[:8]}",
        strategy_versions={"fixture-strategy": "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-{uuid4().hex[:8]}",
        validation_gates_version="gates-v1-research-defaults",
        promotion_logic_version="v1",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        start_time=_AT,
    )
    return session.session_id


def _health(**overrides: object) -> ProviderHealth:
    kwargs: dict[str, object] = {
        "provider_id": "fixture",
        "state": "connected",
        "evaluated_at": _AT,
        "consecutive_failures": 0,
        "reason_codes": ("HEARTBEAT_WITHIN_TOLERANCE",),
        "last_success_at": _AT,
        "last_latency_ms": None,
    }
    kwargs.update(overrides)
    return ProviderHealth(**kwargs)  # type: ignore[arg-type]


def _latency(**overrides: object) -> ProviderLatencyStatistics:
    kwargs: dict[str, object] = {
        "provider_id": "fixture",
        "operation": "fetch_candles",
        "sample_count": 10,
        "p50_ms": Decimal("50"),
        "p95_ms": Decimal("120"),
        "p99_ms": Decimal("200"),
        "min_ms": Decimal("10"),
        "max_ms": Decimal("250"),
        "mean_ms": Decimal("60"),
    }
    kwargs.update(overrides)
    return ProviderLatencyStatistics(**kwargs)  # type: ignore[arg-type]


def test_alert_rejects_unknown_alert_type() -> None:
    with pytest.raises(ValueError, match="alert_type must be one of"):
        Alert(alert_type="SomethingMadeUp", severity="sev-1", reason="x", at=_AT)


def test_alert_rejects_unknown_severity() -> None:
    with pytest.raises(ValueError, match="severity must be one of"):
        Alert(
            alert_type="ProviderOffline",
            severity="sev-4",  # type: ignore[arg-type]
            reason="x",
            at=_AT,
        )


def test_alert_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        Alert(
            alert_type="ProviderOffline",
            severity="sev-1",
            reason="x",
            at=datetime(2026, 1, 8, 0, 0),
        )


def test_record_alert_and_list_alerts_round_trip() -> None:
    session_id = _new_session_id()
    record_alert(
        session_id=session_id,
        alert_type="EmergencyHalt",
        severity="sev-1",
        reason="operator-triggered halt",
        at=_AT,
    )
    alerts = list_alerts(session_id)
    assert len(alerts) == 1
    assert alerts[0].alert_type == "EmergencyHalt"
    assert alerts[0].severity == "sev-1"


def test_record_alert_rejects_invalid_alert_type_before_persisting() -> None:
    session_id = _new_session_id()
    with pytest.raises(ValueError, match="alert_type must be one of"):
        record_alert(
            session_id=session_id,
            alert_type="NotARealAlert",
            severity="sev-1",
            reason="x",
            at=_AT,
        )
    assert list_alerts(session_id) == ()


def test_evaluate_provider_offline_is_sev1_when_no_other_provider_is_healthy() -> None:
    alert = evaluate_provider_offline(
        provider_health=_health(
            state="disconnected", reason_codes=("heartbeat-stale",)
        ),
        other_providers_healthy=False,
    )
    assert alert is not None
    assert alert.alert_type == "ProviderOffline"
    assert alert.severity == "sev-1"


def test_evaluate_provider_offline_is_sev2_when_another_provider_is_healthy() -> None:
    alert = evaluate_provider_offline(
        provider_health=_health(
            state="disconnected", reason_codes=("heartbeat-stale",)
        ),
        other_providers_healthy=True,
    )
    assert alert is not None
    assert alert.severity == "sev-2"


def test_evaluate_provider_offline_returns_none_when_connected() -> None:
    alert = evaluate_provider_offline(
        provider_health=_health(state="connected"), other_providers_healthy=False
    )
    assert alert is None


def test_evaluate_provider_offline_returns_none_when_degraded() -> None:
    """Only `"disconnected"` triggers the alert — `"degraded"` is a
    distinct state `docs/19` §4 does not map to `ProviderOffline`."""
    alert = evaluate_provider_offline(
        provider_health=_health(state="degraded"), other_providers_healthy=False
    )
    assert alert is None


def test_evaluate_provider_slow_returns_none_within_tolerance() -> None:
    alert = evaluate_provider_slow(
        latency=_latency(p95_ms=Decimal("80")), tolerance_ms=Decimal("100"), at=_AT
    )
    assert alert is None


def test_evaluate_provider_slow_alerts_when_p95_exceeds_tolerance() -> None:
    alert = evaluate_provider_slow(
        latency=_latency(p95_ms=Decimal("5000")), tolerance_ms=Decimal("1000"), at=_AT
    )
    assert alert is not None
    assert alert.alert_type == "ProviderSlow"
    assert alert.severity == "sev-3"


def test_evaluate_no_data_returns_none_when_recent() -> None:
    alert = evaluate_no_data(
        last_candle_at=_AT - timedelta(minutes=1),
        now=_AT,
        expected_cadence=timedelta(minutes=5),
    )
    assert alert is None


def test_evaluate_no_data_alerts_when_gap_exceeds_cadence() -> None:
    alert = evaluate_no_data(
        last_candle_at=_AT - timedelta(hours=2),
        now=_AT,
        expected_cadence=timedelta(minutes=10),
    )
    assert alert is not None
    assert alert.alert_type == "NoData"
    assert alert.severity == "sev-2"


def test_evaluate_no_data_alerts_when_no_candle_has_ever_arrived() -> None:
    alert = evaluate_no_data(
        last_candle_at=None, now=_AT, expected_cadence=timedelta(minutes=10)
    )
    assert alert is not None
    assert alert.alert_type == "NoData"


def test_evaluate_market_closed_always_returns_an_alert() -> None:
    alert = evaluate_market_closed(session_label="weekend", at=_AT)
    assert alert.alert_type == "MarketClosed"
    assert alert.severity == "sev-3"
