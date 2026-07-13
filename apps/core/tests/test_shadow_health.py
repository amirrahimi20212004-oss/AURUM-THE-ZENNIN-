"""`shadow.health` tests (`docs/19` §5; ADR-0013 Part E): every Health
Dashboard data structure is a pure, deterministic reduction over a
session's own `shadow_sessions`/`shadow_events` state — empty-session
defaults, latest-wins semantics, and `is_healthy`'s exact definition
(`status == "running"` and zero open Sev-1 alerts). Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from aurum_core.shadow.alerts import record_alert
from aurum_core.shadow.events import (
    record_candidate,
    record_promotion_recommendation,
    record_research_approval,
    record_risk_veto,
    record_shadow_event,
    record_validation_result,
)
from aurum_core.shadow.health import compute_system_health
from aurum_core.shadow.session import halt_shadow_session, start_shadow_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _new_session_id(*, strategy_versions: dict[str, str] | None = None) -> str:
    session = start_shadow_session(
        provider="fixture",
        instrument=f"XAU/USD-HEALTH-{uuid4().hex[:8]}",
        strategy_versions=strategy_versions or {"fixture-strategy": "v1"},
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


def test_fresh_session_has_empty_status_structures_and_is_healthy() -> None:
    session_id = _new_session_id()
    snapshot = compute_system_health(session_id)
    assert snapshot.session_status == "running"
    assert snapshot.current_regime.regime is None
    assert snapshot.current_candidate.setup_id is None
    assert snapshot.current_winner.outcome is None
    assert snapshot.risk_status.last_decision is None
    assert snapshot.validation_status.last_stage is None
    assert snapshot.promotion_status.last_recommendation is None
    assert snapshot.open_sev1_alerts == ()
    assert snapshot.open_sev2_alerts == ()
    assert snapshot.is_healthy is True


def test_strategies_enabled_status_reflects_the_sessions_declared_versions() -> None:
    session_id = _new_session_id(strategy_versions={"strat-a": "v1", "strat-b": "v2"})
    snapshot = compute_system_health(session_id)
    assert snapshot.strategies_enabled.strategy_versions == {
        "strat-a": "v1",
        "strat-b": "v2",
    }


def test_current_regime_status_reflects_the_latest_regime_snapshot() -> None:
    session_id = _new_session_id()
    record_shadow_event(
        session_id=session_id,
        correlation_id="corr-1",
        kind="regime_snapshot",
        payload={"regime": "bull_trend", "classification_ref": "ref-1"},
        recorded_at=_AT,
    )
    record_shadow_event(
        session_id=session_id,
        correlation_id="corr-2",
        kind="regime_snapshot",
        payload={"regime": "uncertain", "classification_ref": "ref-2"},
        recorded_at=_AT + timedelta(minutes=5),
    )
    snapshot = compute_system_health(session_id)
    assert snapshot.current_regime.regime == "uncertain"
    assert snapshot.current_regime.classification_ref == "ref-2"


def test_current_candidate_status_reflects_the_latest_candidate() -> None:
    session_id = _new_session_id()
    record_candidate(
        session_id=session_id,
        correlation_id="corr-1",
        setup_id="setup-1",
        strategy_id="strat-a",
        strategy_version="v1",
        direction="long",
        entry_price="1900.00",
        stop_price="1895.00",
        target_price="1910.00",
        regime_reference=None,
        feature_vector_reference=None,
        evaluation_time=_AT,
    )
    snapshot = compute_system_health(session_id)
    assert snapshot.current_candidate.setup_id == "setup-1"
    assert snapshot.current_candidate.strategy_id == "strat-a"
    assert snapshot.current_candidate.direction == "long"


def test_current_winner_and_risk_status_reflect_a_research_approval() -> None:
    session_id = _new_session_id()
    record_research_approval(
        session_id=session_id,
        correlation_id="corr-1",
        candidate_params_hash="hash-1",
        risk_profile_version="rp-v1",
        approved_size="1.0000",
        approved_r_multiple="2.0000",
        calculation_fingerprint="fp-1",
        evaluation_time=_AT,
    )
    snapshot = compute_system_health(session_id)
    assert snapshot.current_winner.outcome == "approved"
    assert snapshot.risk_status.last_decision == "approved"
    assert snapshot.risk_status.last_reason_codes == ()


def test_current_winner_and_risk_status_reflect_a_risk_veto() -> None:
    session_id = _new_session_id()
    record_risk_veto(
        session_id=session_id,
        correlation_id="corr-1",
        candidate_params_hash="hash-1",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_AT,
    )
    snapshot = compute_system_health(session_id)
    assert snapshot.current_winner.outcome == "vetoed"
    assert snapshot.risk_status.last_decision == "vetoed"
    assert snapshot.risk_status.last_reason_codes == ("MAX_OPEN_RISK",)


def test_current_winner_reflects_whichever_of_approval_or_veto_is_most_recent() -> None:
    session_id = _new_session_id()
    record_risk_veto(
        session_id=session_id,
        correlation_id="corr-1",
        candidate_params_hash="hash-1",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_AT,
    )
    record_research_approval(
        session_id=session_id,
        correlation_id="corr-2",
        candidate_params_hash="hash-2",
        risk_profile_version="rp-v1",
        approved_size="1.0000",
        approved_r_multiple="2.0000",
        calculation_fingerprint="fp-1",
        evaluation_time=_AT + timedelta(minutes=5),
    )
    snapshot = compute_system_health(session_id)
    assert snapshot.current_winner.outcome == "approved"
    assert snapshot.risk_status.last_decision == "approved"


def test_validation_and_promotion_status_reflect_the_latest_events() -> None:
    session_id = _new_session_id()
    record_validation_result(
        session_id=session_id,
        correlation_id="corr-1",
        stage="VG-01",
        verdict="pass",
        reasons=(),
        evaluation_time=_AT,
    )
    record_promotion_recommendation(
        session_id=session_id,
        correlation_id="corr-1",
        recommendation="continue_research",
        reasons=("INSUFFICIENT_SAMPLE_SIZE",),
        evaluation_time=_AT,
    )
    snapshot = compute_system_health(session_id)
    assert snapshot.validation_status.last_stage == "VG-01"
    assert snapshot.validation_status.last_verdict == "pass"
    assert snapshot.promotion_status.last_recommendation == "continue_research"


def test_is_healthy_is_false_when_a_sev1_alert_has_been_recorded() -> None:
    session_id = _new_session_id()
    record_alert(
        session_id=session_id,
        alert_type="UnexpectedPipelineException",
        severity="sev-1",
        reason="boom",
        at=_AT,
    )
    snapshot = compute_system_health(session_id)
    assert snapshot.is_healthy is False
    assert len(snapshot.open_sev1_alerts) == 1


def test_is_healthy_stays_true_for_sev2_and_sev3_alerts_alone() -> None:
    session_id = _new_session_id()
    record_alert(
        session_id=session_id, alert_type="NoData", severity="sev-2", reason="x", at=_AT
    )
    record_alert(
        session_id=session_id,
        alert_type="ProviderSlow",
        severity="sev-3",
        reason="x",
        at=_AT,
    )
    snapshot = compute_system_health(session_id)
    assert snapshot.is_healthy is True
    assert len(snapshot.open_sev2_alerts) == 1


def test_is_healthy_is_false_once_the_session_is_halted() -> None:
    session_id = _new_session_id()
    halt_shadow_session(session_id=session_id, reason="manual halt", at=_AT)
    snapshot = compute_system_health(session_id)
    assert snapshot.session_status == "halted"
    assert snapshot.is_healthy is False
