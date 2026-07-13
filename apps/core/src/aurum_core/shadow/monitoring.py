"""Operational Monitoring (`docs/19` §3; ADR-0013 Part D). Reuses
`marketdata.providers.health`/`.latency` computation directly rather
than reimplementing provider uptime/latency logic (Milestone 7); adds
the genuinely new pieces this milestone needs: missing/late-candle
detection and per-stage failure tracking, both persisted as
`shadow_events` rows (`kind="operational_metric"`).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from aurum_core.common.time import require_utc
from aurum_core.marketdata.providers.health import ProviderHealth
from aurum_core.marketdata.providers.latency import ProviderLatencyStatistics
from aurum_core.shadow.events import list_shadow_events, record_shadow_event

FAILURE_STAGES: frozenset[str] = frozenset(
    {"feature", "regime", "strategy", "ranking", "risk", "validation"}
)


def record_provider_health_snapshot(
    *, session_id: str, provider_health: ProviderHealth
) -> None:
    """`docs/19` §3 "provider uptime" — `provider_health` is computed by
    `marketdata.providers.health.evaluate_heartbeat` (Milestone 7,
    unchanged); this only persists the already-computed result into the
    session's own record."""
    record_shadow_event(
        session_id=session_id,
        correlation_id=None,
        kind="operational_metric",
        payload={
            "metric": "provider_health",
            "provider_id": provider_health.provider_id,
            "state": provider_health.state,
            "consecutive_failures": provider_health.consecutive_failures,
            "reason_codes": list(provider_health.reason_codes),
        },
        recorded_at=provider_health.evaluated_at,
    )


def record_provider_latency_snapshot(
    *, session_id: str, latency: ProviderLatencyStatistics, at: datetime
) -> None:
    """`docs/19` §3 "provider latency" — `latency` is computed by
    `marketdata.providers.latency.summarize_latency` (Milestone 7,
    unchanged)."""
    require_utc(at, field_name="at")
    record_shadow_event(
        session_id=session_id,
        correlation_id=None,
        kind="operational_metric",
        payload={
            "metric": "provider_latency",
            "provider_id": latency.provider_id,
            "operation": latency.operation,
            "sample_count": latency.sample_count,
            "p50_ms": str(latency.p50_ms),
            "p95_ms": str(latency.p95_ms),
            "p99_ms": str(latency.p99_ms),
        },
        recorded_at=at,
    )


def record_candle_arrival(
    *,
    session_id: str,
    candle_id: str,
    close_time: datetime,
    received_at: datetime,
    expected_cadence: timedelta,
) -> None:
    """`docs/19` §3 "missing candles / late candles" — a candle is
    `late` when it arrives more than one `expected_cadence` after its
    own `close_time` (a deterministic comparison of two already-observed
    timestamps, never a guess at *why* it was late). "Missing" candles
    are not directly detectable from a single arrival — they are the
    absence of an arrival, which `shadow.alerts.evaluate_no_data`
    detects from the caller's own polling loop, not from this function."""
    require_utc(close_time, field_name="close_time")
    require_utc(received_at, field_name="received_at")
    is_late = (received_at - close_time) > expected_cadence
    record_shadow_event(
        session_id=session_id,
        correlation_id=None,
        kind="operational_metric",
        payload={
            "metric": "candle_arrival",
            "candle_id": candle_id,
            "close_time": close_time.isoformat(),
            "received_at": received_at.isoformat(),
            "late": is_late,
        },
        recorded_at=received_at,
    )


def record_stage_failure(
    *, session_id: str, correlation_id: str | None, stage: str, error: str, at: datetime
) -> None:
    """`docs/19` §3 "feature/regime/strategy/ranking/risk/validation
    failures" — one call site per stage, called from wherever that
    stage's exception is actually caught (`shadow.runner` for the
    pipeline-wide case; a future finer-grained caller for per-stage
    detection)."""
    if stage not in FAILURE_STAGES:
        raise ValueError(
            f"stage must be one of {sorted(FAILURE_STAGES)}, got {stage!r}"
        )
    require_utc(at, field_name="at")
    record_shadow_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="operational_metric",
        payload={"metric": "stage_failure", "stage": stage, "error": error},
        recorded_at=at,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class OperationalCounts:
    """`docs/19` §3's full tracked-metric list, tallied from a session's
    own `shadow_events` — never a separate counter that could drift
    from the log itself."""

    provider_health_snapshots: int
    provider_latency_snapshots: int
    missing_candle_alerts: int
    late_candles: int
    feature_failures: int
    regime_failures: int
    strategy_failures: int
    ranking_failures: int
    risk_failures: int
    validation_failures: int
    shadow_approvals: int
    shadow_vetoes: int


def compute_operational_counts(session_id: str) -> OperationalCounts:
    events = list_shadow_events(session_id)
    provider_health = 0
    provider_latency = 0
    late_candles = 0
    stage_failures: dict[str, int] = dict.fromkeys(FAILURE_STAGES, 0)
    approvals = 0
    vetoes = 0
    missing_candle_alerts = 0

    for event in events:
        if event.kind == "operational_metric":
            metric = event.payload.get("metric")
            if metric == "provider_health":
                provider_health += 1
            elif metric == "provider_latency":
                provider_latency += 1
            elif metric == "candle_arrival" and event.payload.get("late"):
                late_candles += 1
            elif metric == "stage_failure":
                stage = str(event.payload.get("stage"))
                if stage in stage_failures:
                    stage_failures[stage] += 1
        elif event.kind == "alert" and event.payload.get("alert_type") == "NoData":
            missing_candle_alerts += 1
        elif event.kind == "research_approval":
            approvals += 1
        elif event.kind == "risk_veto":
            vetoes += 1

    return OperationalCounts(
        provider_health_snapshots=provider_health,
        provider_latency_snapshots=provider_latency,
        missing_candle_alerts=missing_candle_alerts,
        late_candles=late_candles,
        feature_failures=stage_failures["feature"],
        regime_failures=stage_failures["regime"],
        strategy_failures=stage_failures["strategy"],
        ranking_failures=stage_failures["ranking"],
        risk_failures=stage_failures["risk"],
        validation_failures=stage_failures["validation"],
        shadow_approvals=approvals,
        shadow_vetoes=vetoes,
    )
