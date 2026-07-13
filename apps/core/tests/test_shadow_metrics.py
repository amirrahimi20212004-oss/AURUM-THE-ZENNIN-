"""`shadow.metrics` tests (`docs/19` §3; ADR-0013 Part H): daily
research-metrics aggregation computed purely from a session's own
`shadow_events` — day filtering, approval-rate's "None means nothing to
divide" discipline, and usage tallies. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from aurum_core.marketdata.providers.health import ProviderHealth
from aurum_core.shadow.events import (
    record_candidate,
    record_research_approval,
    record_risk_veto,
    record_shadow_event,
)
from aurum_core.shadow.metrics import (
    compute_daily_shadow_metrics,
    compute_provider_usage,
)
from aurum_core.shadow.monitoring import record_provider_health_snapshot
from aurum_core.shadow.session import start_shadow_session

_DAY = datetime(2026, 1, 8, 12, 0, tzinfo=UTC)
_NEXT_DAY = _DAY + timedelta(days=1)


def _new_session_id() -> str:
    session = start_shadow_session(
        provider="fixture",
        instrument=f"XAU/USD-METRICS-{uuid4().hex[:8]}",
        strategy_versions={"fixture-strategy": "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-{uuid4().hex[:8]}",
        validation_gates_version="gates-v1-research-defaults",
        promotion_logic_version="v1",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        start_time=_DAY,
    )
    return session.session_id


def _candidate(session_id: str, *, strategy_id: str, at: datetime) -> None:
    record_candidate(
        session_id=session_id,
        correlation_id=f"corr-{uuid4().hex[:8]}",
        setup_id=f"setup-{uuid4().hex[:8]}",
        strategy_id=strategy_id,
        strategy_version="v1",
        direction="long",
        entry_price="1900.00",
        stop_price="1895.00",
        target_price="1910.00",
        regime_reference=None,
        feature_vector_reference=None,
        evaluation_time=at,
    )


def test_compute_daily_shadow_metrics_counts_only_events_on_the_given_day() -> None:
    session_id = _new_session_id()
    _candidate(session_id, strategy_id="strat-a", at=_DAY)
    _candidate(session_id, strategy_id="strat-a", at=_NEXT_DAY)
    metrics = compute_daily_shadow_metrics(session_id, day=_DAY.date())
    assert metrics.opportunities == 1
    metrics_next_day = compute_daily_shadow_metrics(session_id, day=_NEXT_DAY.date())
    assert metrics_next_day.opportunities == 1


def test_approval_rate_is_none_when_no_approvals_or_vetoes_occurred() -> None:
    session_id = _new_session_id()
    _candidate(session_id, strategy_id="strat-a", at=_DAY)
    metrics = compute_daily_shadow_metrics(session_id, day=_DAY.date())
    assert metrics.approvals == 0
    assert metrics.vetoes == 0
    assert metrics.approval_rate is None


def test_approval_rate_is_computed_from_approvals_and_vetoes() -> None:
    session_id = _new_session_id()
    record_research_approval(
        session_id=session_id,
        correlation_id="corr-1",
        candidate_params_hash="hash-1",
        risk_profile_version="rp-v1",
        approved_size="1.0000",
        approved_r_multiple="2.0000",
        calculation_fingerprint="fp-1",
        evaluation_time=_DAY,
    )
    record_risk_veto(
        session_id=session_id,
        correlation_id="corr-2",
        candidate_params_hash="hash-2",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_DAY,
    )
    record_risk_veto(
        session_id=session_id,
        correlation_id="corr-3",
        candidate_params_hash="hash-3",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_DAY,
    )
    metrics = compute_daily_shadow_metrics(session_id, day=_DAY.date())
    assert metrics.approvals == 1
    assert metrics.vetoes == 2
    assert metrics.approval_rate == Decimal(1) / Decimal(3)


def test_strategy_usage_tallies_candidates_by_strategy_id() -> None:
    session_id = _new_session_id()
    _candidate(session_id, strategy_id="strat-a", at=_DAY)
    _candidate(session_id, strategy_id="strat-a", at=_DAY)
    _candidate(session_id, strategy_id="strat-b", at=_DAY)
    metrics = compute_daily_shadow_metrics(session_id, day=_DAY.date())
    assert metrics.strategy_usage == {"strat-a": 2, "strat-b": 1}


def test_regime_usage_tallies_regime_snapshot_events() -> None:
    session_id = _new_session_id()
    record_shadow_event(
        session_id=session_id,
        correlation_id="corr-1",
        kind="regime_snapshot",
        payload={"regime": "bull_trend"},
        recorded_at=_DAY,
    )
    record_shadow_event(
        session_id=session_id,
        correlation_id="corr-2",
        kind="regime_snapshot",
        payload={"regime": "uncertain"},
        recorded_at=_DAY,
    )
    record_shadow_event(
        session_id=session_id,
        correlation_id="corr-3",
        kind="regime_snapshot",
        payload={"regime": "uncertain"},
        recorded_at=_DAY,
    )
    metrics = compute_daily_shadow_metrics(session_id, day=_DAY.date())
    assert metrics.regime_usage == {"bull_trend": 1, "uncertain": 2}


def test_risk_veto_reason_usage_tallies_every_reason_code_across_vetoes() -> None:
    session_id = _new_session_id()
    record_risk_veto(
        session_id=session_id,
        correlation_id="corr-1",
        candidate_params_hash="hash-1",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK", "DAILY_LOSS_LIMIT"),
        evaluation_time=_DAY,
    )
    record_risk_veto(
        session_id=session_id,
        correlation_id="corr-2",
        candidate_params_hash="hash-2",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_DAY,
    )
    metrics = compute_daily_shadow_metrics(session_id, day=_DAY.date())
    assert metrics.risk_veto_reason_usage == {"MAX_OPEN_RISK": 2, "DAILY_LOSS_LIMIT": 1}


def test_compute_provider_usage_tallies_health_and_latency_events_by_provider() -> None:
    session_id = _new_session_id()
    record_provider_health_snapshot(
        session_id=session_id,
        provider_health=ProviderHealth(
            provider_id="fixture-a",
            state="connected",
            evaluated_at=_DAY,
            consecutive_failures=0,
            reason_codes=("HEARTBEAT_WITHIN_TOLERANCE",),
            last_success_at=_DAY,
            last_latency_ms=None,
        ),
    )
    record_provider_health_snapshot(
        session_id=session_id,
        provider_health=ProviderHealth(
            provider_id="fixture-b",
            state="connected",
            evaluated_at=_DAY,
            consecutive_failures=0,
            reason_codes=("HEARTBEAT_WITHIN_TOLERANCE",),
            last_success_at=_DAY,
            last_latency_ms=None,
        ),
    )
    usage = compute_provider_usage(session_id)
    assert usage == {"fixture-a": 1, "fixture-b": 1}


def test_compute_daily_shadow_metrics_on_an_empty_session_has_zero_counts() -> None:
    session_id = _new_session_id()
    metrics = compute_daily_shadow_metrics(session_id, day=date(2026, 1, 1))
    assert metrics.opportunities == 0
    assert metrics.approvals == 0
    assert metrics.vetoes == 0
    assert metrics.approval_rate is None
    assert metrics.strategy_usage == {}
    assert metrics.regime_usage == {}
