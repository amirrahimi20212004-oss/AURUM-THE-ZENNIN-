"""`shadow.monitoring` tests (`docs/19` §3; ADR-0013 Part D): provider
health/latency snapshots, missing/late-candle detection, per-stage
failure tracking, and `compute_operational_counts`'s tally-from-the-log
discipline (never a second counter that could drift). Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.marketdata.providers.health import ProviderHealth
from aurum_core.marketdata.providers.latency import ProviderLatencyStatistics
from aurum_core.shadow.events import record_research_approval, record_risk_veto
from aurum_core.shadow.monitoring import (
    FAILURE_STAGES,
    compute_operational_counts,
    record_candle_arrival,
    record_provider_health_snapshot,
    record_provider_latency_snapshot,
    record_stage_failure,
)
from aurum_core.shadow.session import start_shadow_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _new_session_id() -> str:
    session = start_shadow_session(
        provider="fixture",
        instrument=f"XAU/USD-MON-{uuid4().hex[:8]}",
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


def test_record_provider_health_snapshot_is_readable_via_operational_counts() -> None:
    session_id = _new_session_id()
    record_provider_health_snapshot(session_id=session_id, provider_health=_health())
    counts = compute_operational_counts(session_id)
    assert counts.provider_health_snapshots == 1


def test_record_provider_latency_snapshot_is_readable_via_operational_counts() -> None:
    session_id = _new_session_id()
    record_provider_latency_snapshot(session_id=session_id, latency=_latency(), at=_AT)
    counts = compute_operational_counts(session_id)
    assert counts.provider_latency_snapshots == 1


def test_record_candle_arrival_on_time_is_not_counted_as_late() -> None:
    session_id = _new_session_id()
    record_candle_arrival(
        session_id=session_id,
        candle_id="c1",
        close_time=_AT,
        received_at=_AT + timedelta(seconds=1),
        expected_cadence=timedelta(minutes=1),
    )
    counts = compute_operational_counts(session_id)
    assert counts.late_candles == 0


def test_record_candle_arrival_beyond_cadence_is_counted_as_late() -> None:
    session_id = _new_session_id()
    record_candle_arrival(
        session_id=session_id,
        candle_id="c1",
        close_time=_AT,
        received_at=_AT + timedelta(minutes=5),
        expected_cadence=timedelta(minutes=1),
    )
    counts = compute_operational_counts(session_id)
    assert counts.late_candles == 1


def test_record_candle_arrival_rejects_naive_close_time() -> None:
    session_id = _new_session_id()
    with pytest.raises(ValueError, match="timezone-aware"):
        record_candle_arrival(
            session_id=session_id,
            candle_id="c1",
            close_time=datetime(2026, 1, 8, 0, 0),
            received_at=_AT,
            expected_cadence=timedelta(minutes=1),
        )


def test_all_six_failure_stages_are_individually_tallied() -> None:
    session_id = _new_session_id()
    for stage in FAILURE_STAGES:
        record_stage_failure(
            session_id=session_id,
            correlation_id=None,
            stage=stage,
            error=f"{stage} boom",
            at=_AT,
        )
    counts = compute_operational_counts(session_id)
    assert counts.feature_failures == 1
    assert counts.regime_failures == 1
    assert counts.strategy_failures == 1
    assert counts.ranking_failures == 1
    assert counts.risk_failures == 1
    assert counts.validation_failures == 1


def test_record_stage_failure_rejects_unknown_stage() -> None:
    session_id = _new_session_id()
    with pytest.raises(ValueError, match="stage must be one of"):
        record_stage_failure(
            session_id=session_id,
            correlation_id=None,
            stage="execution",
            error="not a tracked stage",
            at=_AT,
        )


def test_operational_counts_tallies_approvals_and_vetoes_from_the_decision_log() -> (
    None
):
    """`docs/19` §3's "shadow approvals"/"shadow vetoes" are read from the
    Part C decision log itself, never a separate counter."""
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
    record_risk_veto(
        session_id=session_id,
        correlation_id="corr-2",
        candidate_params_hash="hash-2",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_AT,
    )
    record_risk_veto(
        session_id=session_id,
        correlation_id="corr-3",
        candidate_params_hash="hash-3",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_AT,
    )
    counts = compute_operational_counts(session_id)
    assert counts.shadow_approvals == 1
    assert counts.shadow_vetoes == 2


def test_operational_counts_is_scoped_per_session() -> None:
    session_a = _new_session_id()
    session_b = _new_session_id()
    record_provider_health_snapshot(session_id=session_a, provider_health=_health())
    counts_a = compute_operational_counts(session_a)
    counts_b = compute_operational_counts(session_b)
    assert counts_a.provider_health_snapshots == 1
    assert counts_b.provider_health_snapshots == 0
