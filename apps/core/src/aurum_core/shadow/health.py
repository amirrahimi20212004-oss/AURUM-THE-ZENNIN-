"""Health Dashboard Infrastructure (`docs/19` §5; ADR-0013 Part E).
Deterministic, JSON-serialisable data structures only — **no frontend
is built this milestone**. Every structure here is a pure reduction
over a session's already-persisted `shadow_sessions`/`shadow_events`
state, safe to compute on demand.
"""

from dataclasses import dataclass

from aurum_core.shadow.alerts import Alert, list_alerts
from aurum_core.shadow.events import ShadowEvent, list_shadow_events
from aurum_core.shadow.session import (
    SessionStatus,
    ShadowSession,
    get_session_status,
    get_shadow_session,
)


def _latest(events: tuple[ShadowEvent, ...], *, kind: str) -> ShadowEvent | None:
    matching = [e for e in events if e.kind == kind]
    return matching[-1] if matching else None


@dataclass(frozen=True, slots=True, kw_only=True)
class CurrentRegimeStatus:
    regime: str | None
    classification_ref: str | None
    evaluated_at: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderStatus:
    provider_id: str
    state: str | None
    last_evaluated_at: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategiesEnabledStatus:
    strategy_versions: dict[str, str]


@dataclass(frozen=True, slots=True, kw_only=True)
class CurrentCandidateStatus:
    setup_id: str | None
    strategy_id: str | None
    direction: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class CurrentWinnerStatus:
    setup_id: str | None
    outcome: str | None
    """`"approved"` | `"vetoed"` | `None` (no candidate reached risk this
    cycle)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskStatus:
    last_decision: str | None
    """`"approved"` | `"vetoed"` | `None`."""
    last_reason_codes: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationStatus:
    last_stage: str | None
    last_verdict: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class PromotionStatus:
    last_recommendation: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class SystemHealthSnapshot:
    session_id: str
    session_status: SessionStatus
    current_regime: CurrentRegimeStatus
    strategies_enabled: StrategiesEnabledStatus
    current_candidate: CurrentCandidateStatus
    current_winner: CurrentWinnerStatus
    risk_status: RiskStatus
    validation_status: ValidationStatus
    promotion_status: PromotionStatus
    open_sev1_alerts: tuple[Alert, ...]
    open_sev2_alerts: tuple[Alert, ...]
    is_healthy: bool
    """`False` whenever the session is not `"running"`, or any Sev-1
    alert has been recorded — a deterministic reduction, never an
    inferred judgement."""


def compute_current_regime_status(
    events: tuple[ShadowEvent, ...]
) -> CurrentRegimeStatus:
    event = _latest(events, kind="regime_snapshot")
    if event is None:
        return CurrentRegimeStatus(
            regime=None, classification_ref=None, evaluated_at=None
        )
    return CurrentRegimeStatus(
        regime=str(event.payload.get("regime")),
        classification_ref=str(event.payload.get("classification_ref")),
        evaluated_at=event.recorded_at.isoformat(),
    )


def compute_provider_statuses(
    events: tuple[ShadowEvent, ...]
) -> tuple[ProviderStatus, ...]:
    latest_by_provider: dict[str, ShadowEvent] = {}
    for event in events:
        if (
            event.kind == "operational_metric"
            and event.payload.get("metric") == "provider_health"
        ):
            latest_by_provider[str(event.payload.get("provider_id"))] = event
    return tuple(
        ProviderStatus(
            provider_id=provider_id,
            state=str(event.payload.get("state")),
            last_evaluated_at=event.recorded_at.isoformat(),
        )
        for provider_id, event in sorted(latest_by_provider.items())
    )


def compute_strategies_enabled_status(
    session: ShadowSession,
) -> StrategiesEnabledStatus:
    return StrategiesEnabledStatus(strategy_versions=dict(session.strategy_versions))


def compute_current_candidate_status(
    events: tuple[ShadowEvent, ...],
) -> CurrentCandidateStatus:
    event = _latest(events, kind="candidate")
    if event is None:
        return CurrentCandidateStatus(setup_id=None, strategy_id=None, direction=None)
    return CurrentCandidateStatus(
        setup_id=str(event.payload.get("setup_id")),
        strategy_id=str(event.payload.get("strategy_id")),
        direction=str(event.payload.get("direction")),
    )


def compute_current_winner_status(
    events: tuple[ShadowEvent, ...]
) -> CurrentWinnerStatus:
    approval = _latest(events, kind="research_approval")
    veto = _latest(events, kind="risk_veto")
    candidates = [e for e in (approval, veto) if e is not None]
    if not candidates:
        return CurrentWinnerStatus(setup_id=None, outcome=None)
    latest = max(candidates, key=lambda e: (e.recorded_at, e.id))
    outcome = "approved" if latest.kind == "research_approval" else "vetoed"
    return CurrentWinnerStatus(
        setup_id=str(latest.payload.get("candidate_params_hash")), outcome=outcome
    )


def compute_risk_status(events: tuple[ShadowEvent, ...]) -> RiskStatus:
    approval = _latest(events, kind="research_approval")
    veto = _latest(events, kind="risk_veto")
    candidates = [e for e in (approval, veto) if e is not None]
    if not candidates:
        return RiskStatus(last_decision=None, last_reason_codes=())
    latest = max(candidates, key=lambda e: (e.recorded_at, e.id))
    if latest.kind == "research_approval":
        return RiskStatus(last_decision="approved", last_reason_codes=())
    return RiskStatus(
        last_decision="vetoed",
        last_reason_codes=tuple(str(r) for r in latest.payload.get("reason_codes", [])),
    )


def compute_validation_status(events: tuple[ShadowEvent, ...]) -> ValidationStatus:
    event = _latest(events, kind="validation_result")
    if event is None:
        return ValidationStatus(last_stage=None, last_verdict=None)
    return ValidationStatus(
        last_stage=str(event.payload.get("stage")),
        last_verdict=str(event.payload.get("verdict")),
    )


def compute_promotion_status(events: tuple[ShadowEvent, ...]) -> PromotionStatus:
    event = _latest(events, kind="promotion_recommendation")
    if event is None:
        return PromotionStatus(last_recommendation=None)
    return PromotionStatus(last_recommendation=str(event.payload.get("recommendation")))


def compute_system_health(session_id: str) -> SystemHealthSnapshot:
    """`docs/19` §5's top-level reduction — the one function a future
    dashboard would actually call."""
    session = get_shadow_session(session_id)
    status = get_session_status(session_id)
    events = list_shadow_events(session_id)
    alerts = list_alerts(session_id)
    sev1 = tuple(a for a in alerts if a.severity == "sev-1")
    sev2 = tuple(a for a in alerts if a.severity == "sev-2")

    return SystemHealthSnapshot(
        session_id=session_id,
        session_status=status,
        current_regime=compute_current_regime_status(events),
        strategies_enabled=compute_strategies_enabled_status(session),
        current_candidate=compute_current_candidate_status(events),
        current_winner=compute_current_winner_status(events),
        risk_status=compute_risk_status(events),
        validation_status=compute_validation_status(events),
        promotion_status=compute_promotion_status(events),
        open_sev1_alerts=sev1,
        open_sev2_alerts=sev2,
        is_healthy=(status == "running" and len(sev1) == 0),
    )
