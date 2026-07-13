"""shadow — observation-only shadow-trading pipeline orchestration
(ADR-0013; `docs/19`). Owns schema `shadow`. Runs the identical
deterministic pipeline against live (or live-representative) market
data using `common.clock.RealClock`, records every candidate, veto,
approval, regime classification, validation result, and promotion
recommendation, and never submits an order or publishes a signal. See
README.md for full status.

Public interface — import from here, not the submodules directly.
"""

from aurum_core.shadow.alerts import (
    Alert,
    Severity,
    evaluate_market_closed,
    evaluate_no_data,
    evaluate_provider_offline,
    evaluate_provider_slow,
    list_alerts,
    record_alert,
)
from aurum_core.shadow.comparison import record_historical_comparison
from aurum_core.shadow.events import (
    DECISION_KINDS,
    DecisionKind,
    ShadowEvent,
    list_shadow_events,
    list_shadow_events_by_correlation,
    record_candidate,
    record_no_trade,
    record_promotion_recommendation,
    record_rejected_candidate,
    record_research_approval,
    record_risk_veto,
    record_shadow_event,
    record_validation_result,
)
from aurum_core.shadow.health import (
    CurrentCandidateStatus,
    CurrentRegimeStatus,
    CurrentWinnerStatus,
    PromotionStatus,
    ProviderStatus,
    RiskStatus,
    StrategiesEnabledStatus,
    SystemHealthSnapshot,
    ValidationStatus,
    compute_system_health,
)
from aurum_core.shadow.metrics import (
    DailyShadowMetrics,
    compute_daily_shadow_metrics,
    compute_provider_usage,
)
from aurum_core.shadow.monitoring import (
    FAILURE_STAGES,
    OperationalCounts,
    compute_operational_counts,
    record_candle_arrival,
    record_provider_health_snapshot,
    record_provider_latency_snapshot,
    record_stage_failure,
)
from aurum_core.shadow.runner import (
    ShadowCoordinatorBundle,
    ShadowRunObserver,
    ShadowTradeSink,
    build_shadow_coordinator,
    run_shadow_cycle,
)
from aurum_core.shadow.session import (
    SessionStatus,
    ShadowSession,
    complete_shadow_session,
    compute_shadow_session_fingerprint,
    get_session_status,
    get_shadow_session,
    halt_shadow_session,
    record_session_status_change,
    start_shadow_session,
    utc_now,
)

__all__ = [
    "DECISION_KINDS",
    "FAILURE_STAGES",
    "Alert",
    "CurrentCandidateStatus",
    "CurrentRegimeStatus",
    "CurrentWinnerStatus",
    "DailyShadowMetrics",
    "DecisionKind",
    "OperationalCounts",
    "PromotionStatus",
    "ProviderStatus",
    "RiskStatus",
    "SessionStatus",
    "Severity",
    "ShadowCoordinatorBundle",
    "ShadowEvent",
    "ShadowRunObserver",
    "ShadowSession",
    "ShadowTradeSink",
    "StrategiesEnabledStatus",
    "SystemHealthSnapshot",
    "ValidationStatus",
    "build_shadow_coordinator",
    "complete_shadow_session",
    "compute_daily_shadow_metrics",
    "compute_operational_counts",
    "compute_provider_usage",
    "compute_shadow_session_fingerprint",
    "compute_system_health",
    "evaluate_market_closed",
    "evaluate_no_data",
    "evaluate_provider_offline",
    "evaluate_provider_slow",
    "get_session_status",
    "get_shadow_session",
    "halt_shadow_session",
    "list_alerts",
    "list_shadow_events",
    "list_shadow_events_by_correlation",
    "record_alert",
    "record_candidate",
    "record_candle_arrival",
    "record_historical_comparison",
    "record_no_trade",
    "record_promotion_recommendation",
    "record_provider_health_snapshot",
    "record_provider_latency_snapshot",
    "record_rejected_candidate",
    "record_research_approval",
    "record_risk_veto",
    "record_session_status_change",
    "record_shadow_event",
    "record_stage_failure",
    "record_validation_result",
    "run_shadow_cycle",
    "start_shadow_session",
    "utc_now",
]
