"""`research.edge_lifecycle.health` tests -- `EdgeLifecycleParameters`
validation, the closed-form scoring helpers, and the full
`record_health_evaluation` promotion-rule branch matrix. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle.edges import register_edge
from aurum_core.research.edge_lifecycle.evidence import add_edge_evidence
from aurum_core.research.edge_lifecycle.health import (
    EdgeLifecycleParameters,
    compute_age_in_days,
    compute_durability,
    compute_health_score,
    compute_historical_persistence,
    compute_validation_success,
    record_health_evaluation,
)
from aurum_core.research.edge_lifecycle.lifecycle import EdgeLifecycleError
from aurum_core.research.edge_lifecycle.monitoring import retire_edge
from aurum_core.research.edge_lifecycle.repository import (
    assemble_edge,
    list_edge_health_history,
    list_edge_lifecycle_events,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id() -> str:
    return f"edge-lc-health-test-{uuid4().hex[:12]}"


def _new_edge(*, created_at: datetime = _NOW) -> str:
    edge_id = _id()
    register_edge(edge_id=edge_id, edge_type="correlation", at=created_at)
    return edge_id


def _to_validated(
    edge_id: str, *, params: EdgeLifecycleParameters | None = None
) -> None:
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        at=_NOW,
        params=params or EdgeLifecycleParameters(min_evidence_count=1),
    )


def _to_active(edge_id: str, *, at: datetime = _NOW) -> None:
    _to_validated(edge_id)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=at,
        params=EdgeLifecycleParameters(activation_threshold=D("0.1")),
    )


def _to_monitoring(edge_id: str, *, at: datetime = _NOW) -> None:
    _to_active(edge_id, at=at)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=at,
    )


# --- EdgeLifecycleParameters -----------------------------------------


def test_default_parameters_construct_without_error() -> None:
    params = EdgeLifecycleParameters()
    assert params.min_evidence_count == 2
    assert params.activation_threshold == D("0.6")
    assert params.weakening_threshold == D("0.4")
    assert params.weakening_persistence == 3
    assert params.retirement_threshold == D("0.2")
    assert params.evidence_reference_count == 5
    assert params.persistence_reference_days == D("90")


def test_default_weights_sum_to_exactly_one() -> None:
    params = EdgeLifecycleParameters()
    total = (
        params.confidence_weight
        + params.stability_weight
        + params.regime_consistency_weight
        + params.durability_weight
    )
    assert total == D(1)


def test_rejects_min_evidence_count_below_one() -> None:
    with pytest.raises(ValueError, match="min_evidence_count"):
        EdgeLifecycleParameters(min_evidence_count=0)


def test_rejects_activation_threshold_out_of_bounds() -> None:
    with pytest.raises(ValueError, match="activation_threshold"):
        EdgeLifecycleParameters(activation_threshold=D("0"))
    with pytest.raises(ValueError, match="activation_threshold"):
        EdgeLifecycleParameters(activation_threshold=D("1"))


def test_rejects_weakening_threshold_out_of_bounds() -> None:
    with pytest.raises(ValueError, match="weakening_threshold"):
        EdgeLifecycleParameters(weakening_threshold=D("0"))
    with pytest.raises(ValueError, match="weakening_threshold"):
        EdgeLifecycleParameters(weakening_threshold=D("1"))


def test_rejects_weakening_persistence_below_one() -> None:
    with pytest.raises(ValueError, match="weakening_persistence"):
        EdgeLifecycleParameters(weakening_persistence=0)


def test_rejects_retirement_threshold_out_of_bounds() -> None:
    with pytest.raises(ValueError, match="retirement_threshold"):
        EdgeLifecycleParameters(retirement_threshold=D("0"))
    with pytest.raises(ValueError, match="retirement_threshold"):
        EdgeLifecycleParameters(retirement_threshold=D("1"))


def test_rejects_evidence_reference_count_below_one() -> None:
    with pytest.raises(ValueError, match="evidence_reference_count"):
        EdgeLifecycleParameters(evidence_reference_count=0)


def test_rejects_non_positive_persistence_reference_days() -> None:
    with pytest.raises(ValueError, match="persistence_reference_days"):
        EdgeLifecycleParameters(persistence_reference_days=D("0"))
    with pytest.raises(ValueError, match="persistence_reference_days"):
        EdgeLifecycleParameters(persistence_reference_days=D("-1"))


def test_rejects_negative_weight() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        EdgeLifecycleParameters(confidence_weight=D("-0.1"), stability_weight=D("1.1"))


def test_rejects_weights_summing_to_less_than_one() -> None:
    with pytest.raises(ValueError, match="must sum to exactly 1"):
        EdgeLifecycleParameters(
            confidence_weight=D("0.1"),
            stability_weight=D("0.1"),
            regime_consistency_weight=D("0.1"),
            durability_weight=D("0.1"),
        )


def test_rejects_weights_summing_to_more_than_one() -> None:
    with pytest.raises(ValueError, match="must sum to exactly 1"):
        EdgeLifecycleParameters(
            confidence_weight=D("0.4"),
            stability_weight=D("0.4"),
            regime_consistency_weight=D("0.4"),
            durability_weight=D("0.4"),
        )


def test_accepts_weights_summing_to_exactly_one_via_alternate_split() -> None:
    params = EdgeLifecycleParameters(
        confidence_weight=D("0.4"),
        stability_weight=D("0.3"),
        regime_consistency_weight=D("0.2"),
        durability_weight=D("0.1"),
    )
    assert params.confidence_weight == D("0.4")


# --- compute_age_in_days -----------------------------------------


def test_compute_age_in_days_whole_days() -> None:
    start = _NOW
    at = _NOW + timedelta(days=10)
    assert compute_age_in_days(start=start, at=at) == D(10)


def test_compute_age_in_days_fractional_from_seconds() -> None:
    start = _NOW
    at = _NOW + timedelta(hours=12)
    assert compute_age_in_days(start=start, at=at) == D("0.5")


def test_compute_age_in_days_fractional_from_microseconds() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    at = start + timedelta(microseconds=43200 * 1_000_000)
    assert compute_age_in_days(start=start, at=at) == D("0.5")


def test_compute_age_in_days_zero_when_start_equals_at() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW) == D(0)


def test_compute_age_in_days_negative_when_at_precedes_start() -> None:
    start = _NOW
    at = _NOW - timedelta(days=1)
    assert compute_age_in_days(start=start, at=at) == D(-1)


# --- compute_validation_success -----------------------------------------


def test_compute_validation_success_saturates_at_one() -> None:
    params = EdgeLifecycleParameters(evidence_reference_count=5)
    assert compute_validation_success(supporting_evidence_count=10, params=params) == D(
        1
    )


def test_compute_validation_success_partial() -> None:
    params = EdgeLifecycleParameters(evidence_reference_count=5)
    assert compute_validation_success(supporting_evidence_count=2, params=params) == D(
        2
    ) / D(5)


def test_compute_validation_success_zero_evidence() -> None:
    params = EdgeLifecycleParameters(evidence_reference_count=5)
    assert compute_validation_success(supporting_evidence_count=0, params=params) == D(
        0
    )


# --- compute_historical_persistence -----------------------------------------


def test_compute_historical_persistence_saturates_at_one() -> None:
    params = EdgeLifecycleParameters(persistence_reference_days=D(90))
    persistence = compute_historical_persistence(
        edge_created_at=_NOW, at=_NOW + timedelta(days=200), params=params
    )
    assert persistence == D(1)


def test_compute_historical_persistence_partial() -> None:
    params = EdgeLifecycleParameters(persistence_reference_days=D(90))
    persistence = compute_historical_persistence(
        edge_created_at=_NOW, at=_NOW + timedelta(days=45), params=params
    )
    assert persistence == D("0.5")


def test_compute_historical_persistence_zero_when_age_non_positive() -> None:
    params = EdgeLifecycleParameters(persistence_reference_days=D(90))
    assert compute_historical_persistence(
        edge_created_at=_NOW, at=_NOW, params=params
    ) == D(0)
    assert compute_historical_persistence(
        edge_created_at=_NOW, at=_NOW - timedelta(days=1), params=params
    ) == D(0)


# --- compute_durability / compute_health_score -----------------------------------------


def test_compute_durability_is_even_blend() -> None:
    assert compute_durability(
        validation_success=D("0.8"), historical_persistence=D("0.4")
    ) == D("0.6")


def test_compute_durability_bounds() -> None:
    assert compute_durability(
        validation_success=D(0), historical_persistence=D(0)
    ) == D(0)
    assert compute_durability(
        validation_success=D(1), historical_persistence=D(1)
    ) == D(1)


def test_compute_health_score_worked_example() -> None:
    params = EdgeLifecycleParameters()
    score = compute_health_score(
        confidence=D("0.8"),
        stability=D("0.7"),
        regime_consistency=D("0.6"),
        durability=D("1"),
        params=params,
    )
    # 0.3*0.8 + 0.25*0.7 + 0.2*0.6 + 0.25*1 = 0.24+0.175+0.12+0.25 = 0.785
    assert score == D("0.785")


def test_compute_health_score_all_zero_inputs_is_zero() -> None:
    params = EdgeLifecycleParameters()
    score = compute_health_score(
        confidence=D(0),
        stability=D(0),
        regime_consistency=D(0),
        durability=D(0),
        params=params,
    )
    assert score == D(0)


def test_compute_health_score_all_one_inputs_is_one() -> None:
    params = EdgeLifecycleParameters()
    score = compute_health_score(
        confidence=D(1),
        stability=D(1),
        regime_consistency=D(1),
        durability=D(1),
        params=params,
    )
    assert score == D(1)


def test_compute_health_score_is_bounded_in_zero_one_for_worked_low_example() -> None:
    params = EdgeLifecycleParameters()
    validation_success = compute_validation_success(
        supporting_evidence_count=1, params=params
    )
    historical_persistence = compute_historical_persistence(
        edge_created_at=_NOW, at=_NOW + timedelta(days=1), params=params
    )
    durability = compute_durability(
        validation_success=validation_success,
        historical_persistence=historical_persistence,
    )
    score = compute_health_score(
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        durability=durability,
        params=params,
    )
    assert D(0) <= score <= D(1)
    assert score < params.retirement_threshold


# --- record_health_evaluation: basic behaviour -----------------------------------------


def test_record_health_evaluation_creates_row_version_one() -> None:
    edge_id = _new_edge()
    health = record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW,
    )
    assert health.edge_id == edge_id
    assert health.version == 1
    assert health.confidence == D("0.5")
    assert health.supporting_evidence_count == 0
    assert health.last_validation == _NOW


def test_record_health_evaluation_sequential_versions() -> None:
    edge_id = _new_edge()
    first = record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW,
    )
    second = record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.6"),
        stability=D("0.6"),
        regime_consistency=D("0.6"),
        at=_NOW + timedelta(seconds=1),
    )
    assert first.version == 1
    assert second.version == 2


def test_record_health_evaluation_counts_supporting_evidence() -> None:
    edge_id = _new_edge()
    add_edge_evidence(
        edge_id=edge_id, analysis_type="correlation", analysis_reference="r1", at=_NOW
    )
    add_edge_evidence(
        edge_id=edge_id, analysis_type="lead_lag", analysis_reference="r2", at=_NOW
    )
    health = record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW,
    )
    assert health.supporting_evidence_count == 2


def test_record_health_evaluation_fires_edge_health_updated_event() -> None:
    edge_id = _new_edge()
    health = record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW,
    )
    history = list_edge_lifecycle_events(edge_id)
    updated_events = [e for e in history if e.kind == "EdgeHealthUpdated"]
    assert len(updated_events) == 1
    assert updated_events[0].payload["edge_health_id"] == health.edge_health_id


def test_record_health_evaluation_raises_lookup_error_for_unknown_edge() -> None:
    with pytest.raises(LookupError):
        record_health_evaluation(
            edge_id=_id(),
            confidence=D("0.5"),
            stability=D("0.5"),
            regime_consistency=D("0.5"),
            at=_NOW,
        )


def test_record_health_evaluation_rejects_retired_edge() -> None:
    edge_id = _new_edge()
    retire_edge(edge_id=edge_id, at=_NOW, reason="done")
    with pytest.raises(EdgeLifecycleError):
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.5"),
            stability=D("0.5"),
            regime_consistency=D("0.5"),
            at=_NOW,
        )


@pytest.mark.parametrize("field", ["confidence", "stability", "regime_consistency"])
def test_record_health_evaluation_rejects_value_above_one(field: str) -> None:
    edge_id = _new_edge()
    kwargs = {
        "confidence": D("0.5"),
        "stability": D("0.5"),
        "regime_consistency": D("0.5"),
    }
    kwargs[field] = D("1.1")
    with pytest.raises(ValueError, match=field):
        record_health_evaluation(edge_id=edge_id, at=_NOW, **kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize("field", ["confidence", "stability", "regime_consistency"])
def test_record_health_evaluation_rejects_negative_value(field: str) -> None:
    edge_id = _new_edge()
    kwargs = {
        "confidence": D("0.5"),
        "stability": D("0.5"),
        "regime_consistency": D("0.5"),
    }
    kwargs[field] = D("-0.1")
    with pytest.raises(ValueError, match=field):
        record_health_evaluation(edge_id=edge_id, at=_NOW, **kwargs)  # type: ignore[arg-type]


def test_record_health_evaluation_accepts_boundary_values_zero_and_one() -> None:
    edge_id = _new_edge()
    health = record_health_evaluation(
        edge_id=edge_id,
        confidence=D(0),
        stability=D(1),
        regime_consistency=D(0),
        at=_NOW,
    )
    assert health.confidence == D(0)
    assert health.stability == D(1)


def test_record_health_evaluation_generates_id_when_none_supplied() -> None:
    edge_id = _new_edge()
    health = record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW,
    )
    assert health.edge_health_id


# --- record_health_evaluation: promotion rule branches -----------------------------------------


def test_validated_edge_activates_when_health_score_meets_threshold() -> None:
    edge_id = _new_edge()
    _to_validated(edge_id)
    assert assemble_edge(edge_id).status == "validated"
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
        params=EdgeLifecycleParameters(activation_threshold=D("0.1")),
    )
    assert assemble_edge(edge_id).status == "active"


def test_validated_edge_stays_validated_when_health_score_below_threshold() -> None:
    edge_id = _new_edge()
    _to_validated(edge_id)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
        params=EdgeLifecycleParameters(activation_threshold=D("0.9")),
    )
    assert assemble_edge(edge_id).status == "validated"


def test_validated_edge_activation_fires_edge_activated_event() -> None:
    edge_id = _new_edge()
    _to_validated(edge_id)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
        params=EdgeLifecycleParameters(activation_threshold=D("0.1")),
    )
    kinds = [e.kind for e in list_edge_lifecycle_events(edge_id)]
    assert "EdgeActivated" in kinds


def test_active_edge_first_health_evaluation_starts_monitoring() -> None:
    """docs/62 §5.4: the one ADR-invented rule -- the first health
    evaluation recorded against an Active edge automatically starts
    monitoring (ADR-0046 Context)."""
    edge_id = _new_edge()
    _to_active(edge_id)
    assert assemble_edge(edge_id).status == "active"
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
    )
    assert assemble_edge(edge_id).status == "monitoring"


def test_active_edge_monitoring_started_fires_exactly_once() -> None:
    edge_id = _new_edge()
    _to_active(edge_id)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW + timedelta(seconds=1),
    )
    kinds = [e.kind for e in list_edge_lifecycle_events(edge_id)]
    assert kinds.count("EdgeMonitoringStarted") == 1


def test_monitoring_edge_weakens_when_health_score_below_threshold() -> None:
    edge_id = _new_edge()
    _to_monitoring(edge_id)
    assert assemble_edge(edge_id).status == "monitoring"
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
        params=EdgeLifecycleParameters(weakening_threshold=D("0.9")),
    )
    assert assemble_edge(edge_id).status == "weakening"


def test_monitoring_edge_stays_monitoring_when_health_score_above_threshold() -> None:
    edge_id = _new_edge()
    _to_monitoring(edge_id)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
        params=EdgeLifecycleParameters(weakening_threshold=D("0.1")),
    )
    assert assemble_edge(edge_id).status == "monitoring"


def test_monitoring_edge_weakening_fires_edge_weakening_detected_event() -> None:
    edge_id = _new_edge()
    _to_monitoring(edge_id)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
        params=EdgeLifecycleParameters(weakening_threshold=D("0.9")),
    )
    kinds = [e.kind for e in list_edge_lifecycle_events(edge_id)]
    assert "EdgeWeakeningDetected" in kinds


def test_weakening_edge_requires_persistence_consecutive_weak_evaluations() -> None:
    edge_id = _new_edge()
    _to_monitoring(edge_id)
    # weakening_threshold=0.5, not 0.9: `_to_monitoring` itself already
    # recorded two earlier health evaluations (health_score ~= 0.7 each,
    # from the validated->active and active->monitoring transitions),
    # which the trailing-streak count below also scans over. A 0.9
    # threshold would count those two as "weak" as well and reach
    # `weakening_persistence` one call too early.
    weak_params = EdgeLifecycleParameters(
        weakening_threshold=D("0.5"), weakening_persistence=3
    )
    # First weak evaluation transitions monitoring -> weakening.
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "weakening"
    # Second consecutive weak evaluation: still not enough (need 3).
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW + timedelta(seconds=1),
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "weakening"
    # Third consecutive weak evaluation: now the review starts.
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW + timedelta(seconds=2),
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "under_review"


def test_weakening_edge_streak_resets_on_a_healthy_evaluation() -> None:
    edge_id = _new_edge()
    _to_monitoring(edge_id)
    # weakening_threshold=0.5 (not the higher 0.9 used elsewhere): with
    # only one piece of evidence and near-zero edge age, durability is
    # pinned near 0.1, capping the achievable health_score around 0.775
    # even at confidence=stability=regime_consistency=1 -- a threshold
    # of 0.9 would make it *impossible* for any evaluation to ever count
    # as "healthy", breaking this test's own premise.
    weak_params = EdgeLifecycleParameters(
        weakening_threshold=D("0.5"), weakening_persistence=3
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
        params=weak_params,
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW + timedelta(seconds=1),
        params=weak_params,
    )
    # A healthy evaluation interrupts the weak streak.
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.95"),
        stability=D("0.95"),
        regime_consistency=D("0.95"),
        at=_NOW + timedelta(seconds=2),
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "weakening"
    # Two more weak evaluations: only a streak of 2 since the reset, not
    # enough to cross weakening_persistence=3.
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW + timedelta(seconds=3),
        params=weak_params,
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW + timedelta(seconds=4),
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "weakening"


def test_weakening_edge_review_started_fires_edge_review_started_event() -> None:
    edge_id = _new_edge()
    _to_monitoring(edge_id)
    weak_params = EdgeLifecycleParameters(
        weakening_threshold=D("0.5"), weakening_persistence=1
    )
    # Call 1: monitoring -> weakening (the unconditional monitoring
    # branch). Call 2: weakening -> under_review, since with
    # weakening_persistence=1 a single trailing weak evaluation is
    # already enough (`EdgeReviewStarted` cannot fire on call 1 --
    # `current.status` there is still "monitoring", not "weakening").
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "weakening"
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW + timedelta(seconds=1),
        params=weak_params,
    )
    kinds = [e.kind for e in list_edge_lifecycle_events(edge_id)]
    assert "EdgeReviewStarted" in kinds
    assert assemble_edge(edge_id).status == "under_review"


def test_under_review_edge_retires_automatically_below_retirement_threshold() -> None:
    edge_id = _new_edge()
    _to_monitoring(edge_id)
    weak_params = EdgeLifecycleParameters(
        weakening_threshold=D("0.5"), weakening_persistence=1
    )
    # Calls 1-2 reach "under_review" exactly as in the test above; call
    # 3 uses the default retirement_threshold (0.2) -- the same
    # confidence=0.1 inputs yield health_score ~= 0.1, below it.
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
        params=weak_params,
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW + timedelta(seconds=1),
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "under_review"
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW + timedelta(seconds=2),
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "retired"
    retired_events = [
        e for e in list_edge_lifecycle_events(edge_id) if e.kind == "EdgeRetired"
    ]
    assert len(retired_events) == 1
    assert retired_events[0].payload["reason"].startswith("automatic")


def test_under_review_edge_stays_under_review_above_retirement_threshold() -> None:
    edge_id = _new_edge()
    _to_monitoring(edge_id)
    weak_params = EdgeLifecycleParameters(
        weakening_threshold=D("0.5"), weakening_persistence=1
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
        params=weak_params,
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW + timedelta(seconds=1),
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "under_review"
    # health_score ~= 0.4 with confidence=stability=regime_consistency
    # =0.5, above the default retirement_threshold (0.2).
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW + timedelta(seconds=2),
        params=weak_params,
    )
    assert assemble_edge(edge_id).status == "under_review"


def test_at_most_one_promotion_rule_fires_per_call() -> None:
    """Recording health against a `validated` edge that crosses the
    activation threshold fires `EdgeActivated` -- never also
    `EdgeMonitoringStarted`/`EdgeWeakeningDetected` in the same call,
    since only one branch of the if/elif chain can match."""
    edge_id = _new_edge()
    _to_validated(edge_id)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
        params=EdgeLifecycleParameters(activation_threshold=D("0.1")),
    )
    kinds = [e.kind for e in list_edge_lifecycle_events(edge_id)]
    promotion_kinds = [
        k
        for k in kinds
        if k
        in {
            "EdgeActivated",
            "EdgeMonitoringStarted",
            "EdgeWeakeningDetected",
            "EdgeReviewStarted",
            "EdgeRetired",
        }
    ]
    assert promotion_kinds == ["EdgeActivated"]


def test_candidate_edge_health_evaluation_fires_no_promotion_event() -> None:
    edge_id = _new_edge()
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
    )
    kinds = [e.kind for e in list_edge_lifecycle_events(edge_id)]
    assert kinds == ["EdgeRegistered", "EdgeHealthUpdated"]


def test_list_edge_health_history_orders_by_version() -> None:
    edge_id = _new_edge()
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW,
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.6"),
        stability=D("0.6"),
        regime_consistency=D("0.6"),
        at=_NOW + timedelta(seconds=1),
    )
    history = list_edge_health_history(edge_id)
    assert [h.version for h in history] == [1, 2]
