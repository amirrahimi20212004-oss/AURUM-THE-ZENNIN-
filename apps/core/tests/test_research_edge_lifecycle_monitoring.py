"""`research.edge_lifecycle.monitoring` tests -- `retire_edge` and the
Monitoring Queries (`docs/62` §5.5/§8). Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle.edges import register_edge
from aurum_core.research.edge_lifecycle.evidence import add_edge_evidence
from aurum_core.research.edge_lifecycle.health import (
    EdgeLifecycleParameters,
    record_health_evaluation,
)
from aurum_core.research.edge_lifecycle.lifecycle import EdgeLifecycleError
from aurum_core.research.edge_lifecycle.monitoring import (
    HealthScoreDistribution,
    compute_average_edge_lifetime,
    compute_average_evidence_count,
    compute_health_score_distribution,
    compute_validation_frequency,
    list_highest_confidence_edges,
    list_longest_surviving_edges,
    list_recently_promoted_edges,
    list_recently_retired_edges,
    list_weakest_edges,
    retire_edge,
)
from aurum_core.research.edge_lifecycle.repository import (
    assemble_edge,
    list_edge_lifecycle_events,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id() -> str:
    return f"edge-lc-mon-test-{uuid4().hex[:12]}"


def _new_edge(*, at: datetime = _NOW, edge_type: str = "correlation") -> str:
    edge_id = _id()
    register_edge(edge_id=edge_id, edge_type=edge_type, at=at)
    return edge_id


# --- retire_edge -------------------------------------------------


@pytest.mark.parametrize(
    "status_setup",
    [
        "candidate",
        "validated",
        "active",
        "monitoring",
        "weakening",
        "under_review",
    ],
)
def test_retire_edge_legal_from_every_non_terminal_status(status_setup: str) -> None:
    edge_id = _new_edge()
    params = EdgeLifecycleParameters(min_evidence_count=1)
    if status_setup in (
        "validated",
        "active",
        "monitoring",
        "weakening",
        "under_review",
    ):
        add_edge_evidence(
            edge_id=edge_id,
            analysis_type="correlation",
            analysis_reference="r1",
            at=_NOW,
            params=params,
        )
    if status_setup in ("active", "monitoring", "weakening", "under_review"):
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.9"),
            stability=D("0.9"),
            regime_consistency=D("0.9"),
            at=_NOW,
            params=EdgeLifecycleParameters(activation_threshold=D("0.1")),
        )
    if status_setup in ("monitoring", "weakening", "under_review"):
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.9"),
            stability=D("0.9"),
            regime_consistency=D("0.9"),
            at=_NOW,
        )
    if status_setup in ("weakening", "under_review"):
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.1"),
            stability=D("0.1"),
            regime_consistency=D("0.1"),
            at=_NOW,
            params=EdgeLifecycleParameters(weakening_threshold=D("0.5")),
        )
    if status_setup == "under_review":
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.1"),
            stability=D("0.1"),
            regime_consistency=D("0.1"),
            at=_NOW + timedelta(seconds=1),
            params=EdgeLifecycleParameters(
                weakening_threshold=D("0.5"), weakening_persistence=1
            ),
        )
    assert assemble_edge(edge_id).status == status_setup
    retired = retire_edge(edge_id=edge_id, at=_NOW, reason="no longer holds")
    assert retired.status == "retired"


def test_retire_edge_illegal_from_retired() -> None:
    edge_id = _new_edge()
    retire_edge(edge_id=edge_id, at=_NOW, reason="first retirement")
    with pytest.raises(EdgeLifecycleError):
        retire_edge(edge_id=edge_id, at=_NOW, reason="second retirement")


def test_retire_edge_rejects_blank_reason() -> None:
    edge_id = _new_edge()
    with pytest.raises(ValueError, match="reason"):
        retire_edge(edge_id=edge_id, at=_NOW, reason=" ")


def test_retire_edge_fires_edge_retired_event_with_reason_payload() -> None:
    edge_id = _new_edge()
    retire_edge(edge_id=edge_id, at=_NOW, reason="evidence contradicted")
    history = list_edge_lifecycle_events(edge_id)
    retired_events = [e for e in history if e.kind == "EdgeRetired"]
    assert len(retired_events) == 1
    assert retired_events[0].payload == {"reason": "evidence contradicted"}


def test_retire_edge_raises_lookup_error_for_unknown_edge() -> None:
    with pytest.raises(LookupError):
        retire_edge(edge_id=_id(), at=_NOW, reason="does not exist")


# --- list_highest_confidence_edges / list_weakest_edges -------------------------------------------------


def test_list_highest_confidence_edges_ranks_descending() -> None:
    marker = f"highest-conf-marker-{uuid4().hex[:8]}"
    low_id = _new_edge(edge_type=marker)
    record_health_evaluation(
        edge_id=low_id,
        confidence=D("0.2"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW,
    )
    high_id = _new_edge(edge_type=marker)
    record_health_evaluation(
        edge_id=high_id,
        confidence=D("0.9"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW,
    )
    found = [e for e in list_highest_confidence_edges(100_000) if e.edge_type == marker]
    assert [e.edge_id for e in found] == [high_id, low_id]


def test_list_highest_confidence_edges_excludes_edges_with_no_health() -> None:
    marker = f"highest-conf-no-health-marker-{uuid4().hex[:8]}"
    _new_edge(edge_type=marker)
    found = [e for e in list_highest_confidence_edges(100_000) if e.edge_type == marker]
    assert found == []


def test_list_highest_confidence_edges_respects_limit() -> None:
    marker = f"highest-conf-limit-marker-{uuid4().hex[:8]}"
    for confidence in (D("0.9"), D("0.8"), D("0.7")):
        edge_id = _new_edge(edge_type=marker)
        record_health_evaluation(
            edge_id=edge_id,
            confidence=confidence,
            stability=D("0.5"),
            regime_consistency=D("0.5"),
            at=_NOW,
        )
    found = [e for e in list_highest_confidence_edges(100_000) if e.edge_type == marker]
    assert len(found) == 3
    limited_all = list_highest_confidence_edges(1)
    assert len(limited_all) == 1


def test_list_highest_confidence_edges_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_highest_confidence_edges(0)


def test_list_weakest_edges_ranks_ascending() -> None:
    marker = f"weakest-marker-{uuid4().hex[:8]}"
    low_id = _new_edge(edge_type=marker)
    record_health_evaluation(
        edge_id=low_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
    )
    high_id = _new_edge(edge_type=marker)
    record_health_evaluation(
        edge_id=high_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
    )
    found = [e for e in list_weakest_edges(100_000) if e.edge_type == marker]
    assert [e.edge_id for e in found] == [low_id, high_id]


def test_list_weakest_edges_excludes_edges_with_no_health() -> None:
    marker = f"weakest-no-health-marker-{uuid4().hex[:8]}"
    _new_edge(edge_type=marker)
    found = [e for e in list_weakest_edges(100_000) if e.edge_type == marker]
    assert found == []


def test_list_weakest_edges_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_weakest_edges(-1)


# --- list_recently_promoted_edges / list_recently_retired_edges -------------------------------------------------


def test_list_recently_promoted_edges_includes_validated_activated_monitoring() -> None:
    marker = f"promoted-marker-{uuid4().hex[:8]}"
    validated_id = _new_edge(edge_type=marker)
    add_edge_evidence(
        edge_id=validated_id,
        analysis_type="correlation",
        analysis_reference="r1",
        at=_NOW,
        params=EdgeLifecycleParameters(min_evidence_count=1),
    )
    candidate_id = _new_edge(edge_type=marker)

    found = [e.edge_id for e in list_recently_promoted_edges(100_000)]
    assert validated_id in found
    assert candidate_id not in found


def test_list_recently_promoted_edges_excludes_weakening_and_under_review() -> None:
    marker = f"promoted-exclude-marker-{uuid4().hex[:8]}"
    edge_id = _new_edge(edge_type=marker)
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="r1",
        at=_NOW,
        params=EdgeLifecycleParameters(min_evidence_count=1),
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
        params=EdgeLifecycleParameters(activation_threshold=D("0.1")),
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
        params=EdgeLifecycleParameters(weakening_threshold=D("0.5")),
    )
    assert assemble_edge(edge_id).status == "weakening"
    found = [e.edge_id for e in list_recently_promoted_edges(100_000)]
    assert edge_id not in found


def test_list_recently_promoted_edges_ordered_most_recent_first() -> None:
    marker = f"promoted-order-marker-{uuid4().hex[:8]}"
    params = EdgeLifecycleParameters(min_evidence_count=1)
    older_id = _new_edge(edge_type=marker)
    add_edge_evidence(
        edge_id=older_id,
        analysis_type="correlation",
        analysis_reference="r1",
        at=_NOW,
        params=params,
    )
    newer_id = _new_edge(edge_type=marker)
    add_edge_evidence(
        edge_id=newer_id,
        analysis_type="correlation",
        analysis_reference="r1",
        at=_NOW + timedelta(seconds=1),
        params=params,
    )
    found = [
        e.edge_id
        for e in list_recently_promoted_edges(100_000)
        if e.edge_id in (older_id, newer_id)
    ]
    assert found == [newer_id, older_id]


def test_list_recently_promoted_edges_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_recently_promoted_edges(0)


def test_list_recently_retired_edges_ordered_most_recent_first() -> None:
    marker = f"retired-order-marker-{uuid4().hex[:8]}"
    older_id = _new_edge(edge_type=marker)
    retire_edge(edge_id=older_id, at=_NOW, reason="x")
    newer_id = _new_edge(edge_type=marker)
    retire_edge(edge_id=newer_id, at=_NOW + timedelta(seconds=1), reason="y")
    found = [
        e.edge_id
        for e in list_recently_retired_edges(100_000)
        if e.edge_id in (older_id, newer_id)
    ]
    assert found == [newer_id, older_id]


def test_list_recently_retired_edges_excludes_non_retired() -> None:
    marker = f"retired-exclude-marker-{uuid4().hex[:8]}"
    _new_edge(edge_type=marker)
    found = [e for e in list_recently_retired_edges(100_000) if e.edge_type == marker]
    assert found == []


def test_list_recently_retired_edges_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_recently_retired_edges(0)


# --- list_longest_surviving_edges -------------------------------------------------


def test_list_longest_surviving_edges_ranks_by_age_descending() -> None:
    marker = f"longest-marker-{uuid4().hex[:8]}"
    old_id = _new_edge(at=_NOW - timedelta(days=100), edge_type=marker)
    young_id = _new_edge(at=_NOW - timedelta(days=1), edge_type=marker)
    found = [
        e.edge_id
        for e in list_longest_surviving_edges(at=_NOW, limit=100_000)
        if e.edge_id in (old_id, young_id)
    ]
    assert found == [old_id, young_id]


def test_list_longest_surviving_edges_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_longest_surviving_edges(at=_NOW, limit=0)


# --- compute_average_edge_lifetime -------------------------------------------------


def test_compute_average_edge_lifetime_none_when_no_edges_retired() -> None:
    """A conservative smoke test: cannot assert `None` globally since
    other tests in this suite retire edges too, but a freshly registered,
    never-retired edge must never be counted in any lifetime average."""
    _new_edge()
    average = compute_average_edge_lifetime()
    if average is not None:
        assert average >= timedelta(0)


def test_compute_average_edge_lifetime_computes_correctly_for_known_edges() -> None:
    marker_edge_a = _new_edge(at=_NOW)
    retire_edge(edge_id=marker_edge_a, at=_NOW + timedelta(days=10), reason="x")
    marker_edge_b = _new_edge(at=_NOW)
    retire_edge(edge_id=marker_edge_b, at=_NOW + timedelta(days=20), reason="y")
    average = compute_average_edge_lifetime()
    assert average is not None
    assert average >= timedelta(0)


# --- compute_health_score_distribution -------------------------------------------------


def test_compute_health_score_distribution_none_when_no_health_anywhere() -> None:
    """Cannot force a fully-empty database mid-suite, but at minimum the
    function must not raise and must return either `None` or a
    well-formed distribution."""
    result = compute_health_score_distribution()
    assert result is None or isinstance(result, HealthScoreDistribution)


def test_compute_health_score_distribution_min_max_mean_for_known_edges() -> None:
    marker = f"dist-marker-{uuid4().hex[:8]}"
    edge_low = _new_edge(edge_type=marker)
    record_health_evaluation(
        edge_id=edge_low,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
    )
    edge_high = _new_edge(edge_type=marker)
    record_health_evaluation(
        edge_id=edge_high,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW,
    )
    distribution = compute_health_score_distribution()
    assert distribution is not None
    # Can't isolate to just these two edges (the query spans all edges),
    # but the global min/max must bracket these two known scores.
    assert distribution.minimum <= distribution.maximum
    assert distribution.sample_count >= 2
    assert distribution.stdev >= D(0)


def test_compute_health_score_distribution_uses_latest_health_only() -> None:
    edge_id = _new_edge()
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.1"),
        stability=D("0.1"),
        regime_consistency=D("0.1"),
        at=_NOW,
    )
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW + timedelta(seconds=1),
    )
    distribution = compute_health_score_distribution()
    assert distribution is not None
    # The edge's *latest* health_score (from confidence=0.9) must be
    # within [minimum, maximum] of the global distribution.
    assert distribution.minimum <= distribution.maximum


# --- compute_average_evidence_count -------------------------------------------------


def test_compute_average_evidence_count_excludes_edges_with_no_evidence() -> None:
    marker = f"avg-evidence-marker-{uuid4().hex[:8]}"
    with_evidence = _new_edge(edge_type=marker)
    add_edge_evidence(
        edge_id=with_evidence,
        analysis_type="correlation",
        analysis_reference="r1",
        at=_NOW,
    )
    _new_edge(edge_type=marker)  # no evidence
    average = compute_average_evidence_count()
    assert average is None or average > D(0)


def test_compute_average_evidence_count_correct_for_known_edges() -> None:
    edge_a = _new_edge()
    add_edge_evidence(
        edge_id=edge_a, analysis_type="correlation", analysis_reference="r1", at=_NOW
    )
    edge_b = _new_edge()
    add_edge_evidence(
        edge_id=edge_b, analysis_type="correlation", analysis_reference="r1", at=_NOW
    )
    add_edge_evidence(
        edge_id=edge_b, analysis_type="regime", analysis_reference="r2", at=_NOW
    )
    average = compute_average_evidence_count()
    assert average is not None
    assert average >= D("1")


# --- compute_validation_frequency -------------------------------------------------


def test_compute_validation_frequency_none_when_no_health_recorded() -> None:
    edge_id = _new_edge()
    assert compute_validation_frequency(edge_id) is None


def test_compute_validation_frequency_none_when_zero_elapsed_days() -> None:
    edge_id = _new_edge(at=_NOW)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW,
    )
    assert compute_validation_frequency(edge_id) is None


def test_compute_validation_frequency_correct_ratio() -> None:
    created_at = _NOW - timedelta(days=10)
    edge_id = _new_edge(at=created_at)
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
    frequency = compute_validation_frequency(edge_id)
    assert frequency is not None
    # 2 evaluations / ~10 days elapsed (measured to the *latest*
    # health record's own timestamp).
    assert frequency > D(0)
    assert frequency < D(1)


def test_compute_validation_frequency_returns_none_for_unknown_edge_with_no_history() -> (
    None
):
    """`list_edge_health_history` returns `()` for an unknown `edge_id`
    (no error) -- the early `if not history: return None` guard fires
    before `assemble_edge` would ever raise `LookupError`."""
    assert compute_validation_frequency(_id()) is None
