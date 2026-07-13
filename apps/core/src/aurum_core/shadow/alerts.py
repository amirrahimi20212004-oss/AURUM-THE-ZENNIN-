"""Alerts (`docs/19` §4/§7; ADR-0013 Part G). Deterministic alert
**events** only — no notification channel exists (B-12 open, out of
this milestone's scope: "These are events only. No notifications.").
Every alert is a `shadow.events` row (`kind="alert"`); the Sev mapping
here is exactly `docs/19` §4's table, never re-derived ad hoc.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Literal

from aurum_core.common.time import require_utc
from aurum_core.marketdata.providers.health import ProviderHealth
from aurum_core.marketdata.providers.latency import ProviderLatencyStatistics
from aurum_core.shadow.events import list_shadow_events, record_shadow_event

Severity = Literal["sev-1", "sev-2", "sev-3"]

_VALID_SEVERITIES = frozenset({"sev-1", "sev-2", "sev-3"})

_VALID_ALERT_TYPES = frozenset(
    {
        "ProviderOffline",
        "ProviderSlow",
        "FeatureFailure",
        "RiskEngineFailure",
        "ValidationFailure",
        "UnexpectedPipelineException",
        "MarketClosed",
        "NoData",
        "EmergencyHalt",
    }
)


@dataclass(frozen=True, slots=True, kw_only=True)
class Alert:
    alert_type: str
    severity: Severity
    reason: str
    at: datetime

    def __post_init__(self) -> None:
        if self.alert_type not in _VALID_ALERT_TYPES:
            raise ValueError(
                f"alert_type must be one of {sorted(_VALID_ALERT_TYPES)}, "
                f"got {self.alert_type!r}"
            )
        if self.severity not in _VALID_SEVERITIES:
            raise ValueError(
                f"severity must be one of {sorted(_VALID_SEVERITIES)}, got {self.severity!r}"
            )
        require_utc(self.at, field_name="at")


def record_alert(
    *, session_id: str, alert_type: str, severity: Severity, reason: str, at: datetime
) -> None:
    """The one write path for every alert, of every kind, from every
    `shadow` sub-module — validates the (alert_type, severity) pair
    against `docs/19` §4 before persisting."""
    alert = Alert(alert_type=alert_type, severity=severity, reason=reason, at=at)
    record_shadow_event(
        session_id=session_id,
        correlation_id=None,
        kind="alert",
        payload={
            "alert_type": alert.alert_type,
            "severity": alert.severity,
            "reason": alert.reason,
            "at": alert.at.isoformat(),
        },
        recorded_at=alert.at,
    )


def list_alerts(session_id: str) -> tuple[Alert, ...]:
    events = list_shadow_events(session_id, kind="alert")
    return tuple(
        Alert(
            alert_type=str(e.payload["alert_type"]),
            severity=str(e.payload["severity"]),  # type: ignore[arg-type]
            reason=str(e.payload["reason"]),
            at=e.recorded_at,
        )
        for e in events
    )


def evaluate_provider_offline(
    *, provider_health: ProviderHealth, other_providers_healthy: bool
) -> Alert | None:
    """`docs/19` §4: Sev-1 if no configured provider remains healthy,
    Sev-2 if at least one other provider is `connected`/`degraded`."""
    if provider_health.state != "disconnected":
        return None
    severity: Severity = "sev-2" if other_providers_healthy else "sev-1"
    return Alert(
        alert_type="ProviderOffline",
        severity=severity,
        reason="; ".join(provider_health.reason_codes),
        at=provider_health.evaluated_at,
    )


def evaluate_provider_slow(
    *, latency: ProviderLatencyStatistics, tolerance_ms: Decimal, at: datetime
) -> Alert | None:
    if latency.p95_ms <= tolerance_ms:
        return None
    return Alert(
        alert_type="ProviderSlow",
        severity="sev-3",
        reason=(
            f"p95 latency {latency.p95_ms}ms exceeds tolerance {tolerance_ms}ms "
            f"(provider={latency.provider_id}, operation={latency.operation})"
        ),
        at=at,
    )


def evaluate_no_data(
    *, last_candle_at: datetime | None, now: datetime, expected_cadence: timedelta
) -> Alert | None:
    require_utc(now, field_name="now")
    if last_candle_at is None:
        return Alert(
            alert_type="NoData",
            severity="sev-2",
            reason="no candle received yet",
            at=now,
        )
    require_utc(last_candle_at, field_name="last_candle_at")
    age = now - last_candle_at
    if age > expected_cadence:
        return Alert(
            alert_type="NoData",
            severity="sev-2",
            reason=(
                f"no candle since {last_candle_at.isoformat()} "
                f"({age} ago, exceeds cadence {expected_cadence})"
            ),
            at=now,
        )
    return None


def evaluate_market_closed(*, session_label: str, at: datetime) -> Alert:
    require_utc(at, field_name="at")
    return Alert(
        alert_type="MarketClosed",
        severity="sev-3",
        reason=f"session={session_label}",
        at=at,
    )
