"""`research.edge_lifecycle.repository` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle.events import record_event
from aurum_core.research.edge_lifecycle.repository import (
    DuplicateEdgeError,
    DuplicateEdgeEvidenceError,
    DuplicateEdgeHealthError,
    assemble_edge,
    assemble_edge_evidence,
    assemble_edge_health,
    get_edge_evidence_row,
    get_edge_health_row,
    get_edge_row,
    get_latest_edge_health,
    insert_edge,
    insert_edge_evidence,
    insert_edge_health,
    list_active_edges,
    list_all_edges,
    list_candidate_edges,
    list_edge_evidence,
    list_edge_health_history,
    list_edge_lifecycle_events,
    list_edges_by_analysis_reference,
    list_edges_by_confidence,
    list_edges_by_regime,
    list_edges_by_status,
    list_retired_edges,
    list_weakening_edges,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id() -> str:
    return f"edge-lc-repo-test-{uuid4().hex[:12]}"


def _insert(
    *,
    edge_id: str,
    edge_type: str = "correlation",
    regime_context: str | None = None,
    created_at: datetime | None = None,
) -> str:
    insert_edge(
        edge_id=edge_id,
        edge_type=edge_type,
        regime_context=regime_context,
        created_at=created_at or _NOW,
    )
    return edge_id


# --- Edge -------------------------------------------------


def test_insert_edge_creates_row_in_candidate_status() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    edge = assemble_edge(edge_id)
    assert edge.status == "candidate"
    assert edge.edge_type == "correlation"
    assert edge.regime_context is None


def test_insert_edge_rejects_duplicate_id() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    with pytest.raises(DuplicateEdgeError):
        _insert(edge_id=edge_id)


def test_insert_edge_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="edge_id"):
        insert_edge(
            edge_id=" ", edge_type="correlation", regime_context=None, created_at=_NOW
        )


def test_insert_edge_rejects_blank_edge_type() -> None:
    with pytest.raises(ValueError, match="edge_type"):
        insert_edge(edge_id=_id(), edge_type=" ", regime_context=None, created_at=_NOW)


def test_insert_edge_rejects_blank_regime_context_when_supplied() -> None:
    with pytest.raises(ValueError, match="regime_context"):
        insert_edge(
            edge_id=_id(), edge_type="correlation", regime_context=" ", created_at=_NOW
        )


def test_insert_edge_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_edge(
            edge_id=_id(),
            edge_type="correlation",
            regime_context=None,
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_edge_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_edge(_id())


def test_get_edge_row_returns_none_for_unknown_id() -> None:
    assert get_edge_row(_id()) is None


def test_edge_status_resolves_from_full_event_sequence() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    assert assemble_edge(edge_id).status == "candidate"

    record_event(edge_id=edge_id, kind="EdgeValidated", payload={}, recorded_at=_NOW)
    assert assemble_edge(edge_id).status == "validated"

    record_event(edge_id=edge_id, kind="EdgeActivated", payload={}, recorded_at=_NOW)
    assert assemble_edge(edge_id).status == "active"

    record_event(
        edge_id=edge_id, kind="EdgeMonitoringStarted", payload={}, recorded_at=_NOW
    )
    assert assemble_edge(edge_id).status == "monitoring"

    record_event(
        edge_id=edge_id, kind="EdgeWeakeningDetected", payload={}, recorded_at=_NOW
    )
    assert assemble_edge(edge_id).status == "weakening"

    record_event(
        edge_id=edge_id, kind="EdgeReviewStarted", payload={}, recorded_at=_NOW
    )
    assert assemble_edge(edge_id).status == "under_review"

    record_event(
        edge_id=edge_id,
        kind="EdgeRetired",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_edge(edge_id).status == "retired"


def test_edge_status_is_monotonic_under_repeated_events() -> None:
    """Firing `EdgeEvidenceAdded`/`EdgeHealthUpdated` again after
    `retired` must never regress the status back (ADR-0046
    Decision)."""
    edge_id = _id()
    _insert(edge_id=edge_id)
    record_event(edge_id=edge_id, kind="EdgeValidated", payload={}, recorded_at=_NOW)
    record_event(edge_id=edge_id, kind="EdgeActivated", payload={}, recorded_at=_NOW)
    record_event(
        edge_id=edge_id,
        kind="EdgeRetired",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_edge(edge_id).status == "retired"

    record_event(
        edge_id=edge_id, kind="EdgeEvidenceAdded", payload={}, recorded_at=_NOW
    )
    assert assemble_edge(edge_id).status == "retired"
    record_event(
        edge_id=edge_id, kind="EdgeHealthUpdated", payload={}, recorded_at=_NOW
    )
    assert assemble_edge(edge_id).status == "retired"


def test_edge_evidence_added_and_health_updated_events_do_not_affect_status() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    record_event(
        edge_id=edge_id, kind="EdgeEvidenceAdded", payload={}, recorded_at=_NOW
    )
    record_event(
        edge_id=edge_id, kind="EdgeHealthUpdated", payload={}, recorded_at=_NOW
    )
    assert assemble_edge(edge_id).status == "candidate"


def test_list_all_edges_orders_oldest_first() -> None:
    marker = f"all-edges-marker-{uuid4().hex[:8]}"
    first_id = _id()
    _insert(edge_id=first_id, edge_type=marker, created_at=_NOW)
    second_id = _id()
    _insert(edge_id=second_id, edge_type=marker, created_at=_NOW + timedelta(seconds=1))
    found = [e for e in list_all_edges() if e.edge_type == marker]
    assert [e.edge_id for e in found] == [first_id, second_id]


def test_list_edges_by_status_filters_correctly() -> None:
    marker = f"status-filter-marker-{uuid4().hex[:8]}"
    candidate_id = _id()
    _insert(edge_id=candidate_id, edge_type=marker)
    active_id = _id()
    _insert(edge_id=active_id, edge_type=marker)
    record_event(edge_id=active_id, kind="EdgeValidated", payload={}, recorded_at=_NOW)
    record_event(edge_id=active_id, kind="EdgeActivated", payload={}, recorded_at=_NOW)

    candidates = [e for e in list_candidate_edges() if e.edge_type == marker]
    actives = [e for e in list_active_edges() if e.edge_type == marker]
    assert [e.edge_id for e in candidates] == [candidate_id]
    assert [e.edge_id for e in actives] == [active_id]


def test_list_weakening_edges_filters_correctly() -> None:
    marker = f"weakening-filter-marker-{uuid4().hex[:8]}"
    weakening_id = _id()
    _insert(edge_id=weakening_id, edge_type=marker)
    for kind in (
        "EdgeValidated",
        "EdgeActivated",
        "EdgeMonitoringStarted",
        "EdgeWeakeningDetected",
    ):
        record_event(edge_id=weakening_id, kind=kind, payload={}, recorded_at=_NOW)
    found = [e for e in list_weakening_edges() if e.edge_type == marker]
    assert [e.edge_id for e in found] == [weakening_id]


def test_list_retired_edges_filters_correctly() -> None:
    marker = f"retired-filter-marker-{uuid4().hex[:8]}"
    retired_id = _id()
    _insert(edge_id=retired_id, edge_type=marker)
    record_event(
        edge_id=retired_id,
        kind="EdgeRetired",
        payload={"reason": "x"},
        recorded_at=_NOW,
    )
    found = [e for e in list_retired_edges() if e.edge_type == marker]
    assert [e.edge_id for e in found] == [retired_id]


def test_list_edges_by_status_empty_when_none_match() -> None:
    marker = f"unused-status-marker-{uuid4().hex[:8]}"
    assert [e for e in list_edges_by_status("weakening") if e.edge_type == marker] == []


# --- EdgeLifecycleEvent / history -------------------------------------------------


def test_list_edge_lifecycle_events_orders_by_insertion() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    record_event(
        edge_id=edge_id, kind="EdgeEvidenceAdded", payload={"i": 1}, recorded_at=_NOW
    )
    record_event(
        edge_id=edge_id, kind="EdgeEvidenceAdded", payload={"i": 2}, recorded_at=_NOW
    )
    history = list_edge_lifecycle_events(edge_id)
    assert [h.kind for h in history] == ["EdgeEvidenceAdded", "EdgeEvidenceAdded"]
    assert history[0].payload == {"i": 1}
    assert history[1].payload == {"i": 2}


def test_list_edge_lifecycle_events_empty_for_edge_with_no_events() -> None:
    """Note: `insert_edge` alone (bypassing `register_edge`) fires no
    event -- only the repository row exists."""
    edge_id = _id()
    _insert(edge_id=edge_id)
    assert list_edge_lifecycle_events(edge_id) == ()


# --- EdgeEvidence -------------------------------------------------


def test_insert_edge_evidence_creates_row() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    evidence_id = _id()
    insert_edge_evidence(
        edge_evidence_id=evidence_id,
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        recorded_at=_NOW,
    )
    evidence = assemble_edge_evidence(evidence_id)
    assert evidence.edge_id == edge_id
    assert evidence.analysis_type == "correlation"
    assert evidence.analysis_reference == "ref-1"


def test_insert_edge_evidence_rejects_duplicate_id() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    evidence_id = _id()
    insert_edge_evidence(
        edge_evidence_id=evidence_id,
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        recorded_at=_NOW,
    )
    with pytest.raises(DuplicateEdgeEvidenceError):
        insert_edge_evidence(
            edge_evidence_id=evidence_id,
            edge_id=edge_id,
            analysis_type="regime",
            analysis_reference="ref-2",
            recorded_at=_NOW,
        )


def test_insert_edge_evidence_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="edge_evidence_id"):
        insert_edge_evidence(
            edge_evidence_id=" ",
            edge_id="e-1",
            analysis_type="correlation",
            analysis_reference="ref-1",
            recorded_at=_NOW,
        )


def test_insert_edge_evidence_rejects_blank_analysis_type() -> None:
    with pytest.raises(ValueError, match="analysis_type"):
        insert_edge_evidence(
            edge_evidence_id=_id(),
            edge_id="e-1",
            analysis_type=" ",
            analysis_reference="ref-1",
            recorded_at=_NOW,
        )


def test_insert_edge_evidence_rejects_blank_analysis_reference() -> None:
    with pytest.raises(ValueError, match="analysis_reference"):
        insert_edge_evidence(
            edge_evidence_id=_id(),
            edge_id="e-1",
            analysis_type="correlation",
            analysis_reference=" ",
            recorded_at=_NOW,
        )


def test_insert_edge_evidence_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="recorded_at"):
        insert_edge_evidence(
            edge_evidence_id=_id(),
            edge_id="e-1",
            analysis_type="correlation",
            analysis_reference="ref-1",
            recorded_at=datetime(2024, 1, 1),
        )


def test_assemble_edge_evidence_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_edge_evidence(_id())


def test_get_edge_evidence_row_returns_none_for_unknown_id() -> None:
    assert get_edge_evidence_row(_id()) is None


def test_list_edge_evidence_orders_by_recorded_at() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    first_id = _id()
    insert_edge_evidence(
        edge_evidence_id=first_id,
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        recorded_at=_NOW,
    )
    second_id = _id()
    insert_edge_evidence(
        edge_evidence_id=second_id,
        edge_id=edge_id,
        analysis_type="lead_lag",
        analysis_reference="ref-2",
        recorded_at=_NOW + timedelta(seconds=1),
    )
    found = list_edge_evidence(edge_id)
    assert [e.edge_evidence_id for e in found] == [first_id, second_id]


def test_list_edge_evidence_empty_when_none_recorded() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    assert list_edge_evidence(edge_id) == ()


def test_list_edges_by_analysis_reference_joins_through_evidence() -> None:
    marker = f"analysis-ref-marker-{uuid4().hex[:8]}"
    edge_id = _id()
    _insert(edge_id=edge_id)
    insert_edge_evidence(
        edge_evidence_id=_id(),
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference=marker,
        recorded_at=_NOW,
    )
    found = list_edges_by_analysis_reference(marker)
    assert [e.edge_id for e in found] == [edge_id]


def test_list_edges_by_analysis_reference_empty_when_none_match() -> None:
    marker = f"unused-analysis-ref-marker-{uuid4().hex[:8]}"
    assert list_edges_by_analysis_reference(marker) == ()


def test_list_edges_by_analysis_reference_deduplicates_multiple_evidence_same_edge() -> (
    None
):
    marker = f"dedup-marker-{uuid4().hex[:8]}"
    edge_id = _id()
    _insert(edge_id=edge_id)
    insert_edge_evidence(
        edge_evidence_id=_id(),
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference=marker,
        recorded_at=_NOW,
    )
    insert_edge_evidence(
        edge_evidence_id=_id(),
        edge_id=edge_id,
        analysis_type="regime",
        analysis_reference=marker,
        recorded_at=_NOW,
    )
    found = list_edges_by_analysis_reference(marker)
    assert [e.edge_id for e in found] == [edge_id]


# --- Edge by regime -------------------------------------------------


def test_list_edges_by_regime_filters_correctly() -> None:
    marker = f"regime-marker-{uuid4().hex[:8]}"
    edge_id = _id()
    _insert(edge_id=edge_id, regime_context=marker)
    other_id = _id()
    _insert(edge_id=other_id, regime_context="some-other-regime")
    found = list_edges_by_regime(marker)
    assert [e.edge_id for e in found] == [edge_id]


def test_list_edges_by_regime_empty_when_none_match() -> None:
    marker = f"unused-regime-marker-{uuid4().hex[:8]}"
    assert list_edges_by_regime(marker) == ()


def test_list_edges_by_regime_excludes_null_regime_context() -> None:
    marker = f"regime-null-marker-{uuid4().hex[:8]}"
    _insert(edge_id=_id(), regime_context=None)
    assert list_edges_by_regime(marker) == ()


# --- EdgeHealth -------------------------------------------------


def test_insert_edge_health_creates_row() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    health_id = _id()
    insert_edge_health(
        edge_health_id=health_id,
        edge_id=edge_id,
        health_score=D("0.5"),
        confidence=D("0.5"),
        stability=D("0.5"),
        durability=D("0.5"),
        regime_consistency=D("0.5"),
        supporting_evidence_count=0,
        last_validation=_NOW,
        version=1,
        created_at=_NOW,
    )
    health = assemble_edge_health(health_id)
    assert health.edge_id == edge_id
    assert health.health_score == D("0.5")
    assert health.version == 1


def test_insert_edge_health_rejects_duplicate_id() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    health_id = _id()
    insert_edge_health(
        edge_health_id=health_id,
        edge_id=edge_id,
        health_score=D("0.5"),
        confidence=D("0.5"),
        stability=D("0.5"),
        durability=D("0.5"),
        regime_consistency=D("0.5"),
        supporting_evidence_count=0,
        last_validation=_NOW,
        version=1,
        created_at=_NOW,
    )
    with pytest.raises(DuplicateEdgeHealthError):
        insert_edge_health(
            edge_health_id=health_id,
            edge_id=edge_id,
            health_score=D("0.6"),
            confidence=D("0.6"),
            stability=D("0.6"),
            durability=D("0.6"),
            regime_consistency=D("0.6"),
            supporting_evidence_count=1,
            last_validation=_NOW,
            version=2,
            created_at=_NOW,
        )


def test_insert_edge_health_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="edge_health_id"):
        insert_edge_health(
            edge_health_id=" ",
            edge_id="e-1",
            health_score=D("0.5"),
            confidence=D("0.5"),
            stability=D("0.5"),
            durability=D("0.5"),
            regime_consistency=D("0.5"),
            supporting_evidence_count=0,
            last_validation=_NOW,
            version=1,
            created_at=_NOW,
        )


def test_insert_edge_health_rejects_version_below_one() -> None:
    with pytest.raises(ValueError, match="version"):
        insert_edge_health(
            edge_health_id=_id(),
            edge_id="e-1",
            health_score=D("0.5"),
            confidence=D("0.5"),
            stability=D("0.5"),
            durability=D("0.5"),
            regime_consistency=D("0.5"),
            supporting_evidence_count=0,
            last_validation=_NOW,
            version=0,
            created_at=_NOW,
        )


def test_insert_edge_health_rejects_naive_last_validation() -> None:
    with pytest.raises(ValueError, match="last_validation"):
        insert_edge_health(
            edge_health_id=_id(),
            edge_id="e-1",
            health_score=D("0.5"),
            confidence=D("0.5"),
            stability=D("0.5"),
            durability=D("0.5"),
            regime_consistency=D("0.5"),
            supporting_evidence_count=0,
            last_validation=datetime(2024, 1, 1),
            version=1,
            created_at=_NOW,
        )


def test_insert_edge_health_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_edge_health(
            edge_health_id=_id(),
            edge_id="e-1",
            health_score=D("0.5"),
            confidence=D("0.5"),
            stability=D("0.5"),
            durability=D("0.5"),
            regime_consistency=D("0.5"),
            supporting_evidence_count=0,
            last_validation=_NOW,
            version=1,
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_edge_health_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_edge_health(_id())


def test_get_edge_health_row_returns_none_for_unknown_id() -> None:
    assert get_edge_health_row(_id()) is None


def test_list_edge_health_history_orders_by_version() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    first_id = _id()
    insert_edge_health(
        edge_health_id=first_id,
        edge_id=edge_id,
        health_score=D("0.5"),
        confidence=D("0.5"),
        stability=D("0.5"),
        durability=D("0.5"),
        regime_consistency=D("0.5"),
        supporting_evidence_count=0,
        last_validation=_NOW,
        version=1,
        created_at=_NOW,
    )
    second_id = _id()
    insert_edge_health(
        edge_health_id=second_id,
        edge_id=edge_id,
        health_score=D("0.6"),
        confidence=D("0.6"),
        stability=D("0.6"),
        durability=D("0.6"),
        regime_consistency=D("0.6"),
        supporting_evidence_count=1,
        last_validation=_NOW,
        version=2,
        created_at=_NOW + timedelta(seconds=1),
    )
    found = list_edge_health_history(edge_id)
    assert [h.edge_health_id for h in found] == [first_id, second_id]


def test_list_edge_health_history_empty_when_none_recorded() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    assert list_edge_health_history(edge_id) == ()


def test_get_latest_edge_health_returns_highest_version() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    insert_edge_health(
        edge_health_id=_id(),
        edge_id=edge_id,
        health_score=D("0.5"),
        confidence=D("0.5"),
        stability=D("0.5"),
        durability=D("0.5"),
        regime_consistency=D("0.5"),
        supporting_evidence_count=0,
        last_validation=_NOW,
        version=1,
        created_at=_NOW,
    )
    latest_id = _id()
    insert_edge_health(
        edge_health_id=latest_id,
        edge_id=edge_id,
        health_score=D("0.9"),
        confidence=D("0.9"),
        stability=D("0.9"),
        durability=D("0.9"),
        regime_consistency=D("0.9"),
        supporting_evidence_count=2,
        last_validation=_NOW,
        version=2,
        created_at=_NOW + timedelta(seconds=1),
    )
    latest = get_latest_edge_health(edge_id)
    assert latest is not None
    assert latest.edge_health_id == latest_id


def test_get_latest_edge_health_returns_none_when_no_history() -> None:
    edge_id = _id()
    _insert(edge_id=edge_id)
    assert get_latest_edge_health(edge_id) is None


# --- Edges by confidence -------------------------------------------------


def test_list_edges_by_confidence_filters_and_sorts_descending() -> None:
    marker = f"confidence-marker-{uuid4().hex[:8]}"
    low_id = _id()
    _insert(edge_id=low_id, edge_type=marker)
    insert_edge_health(
        edge_health_id=_id(),
        edge_id=low_id,
        health_score=D("0.3"),
        confidence=D("0.3"),
        stability=D("0.5"),
        durability=D("0.5"),
        regime_consistency=D("0.5"),
        supporting_evidence_count=0,
        last_validation=_NOW,
        version=1,
        created_at=_NOW,
    )
    high_id = _id()
    _insert(edge_id=high_id, edge_type=marker)
    insert_edge_health(
        edge_health_id=_id(),
        edge_id=high_id,
        health_score=D("0.9"),
        confidence=D("0.9"),
        stability=D("0.5"),
        durability=D("0.5"),
        regime_consistency=D("0.5"),
        supporting_evidence_count=0,
        last_validation=_NOW,
        version=1,
        created_at=_NOW,
    )
    found = [e for e in list_edges_by_confidence(D("0.5")) if e.edge_type == marker]
    assert [e.edge_id for e in found] == [high_id]


def test_list_edges_by_confidence_excludes_edges_with_no_health() -> None:
    marker = f"confidence-no-health-marker-{uuid4().hex[:8]}"
    edge_id = _id()
    _insert(edge_id=edge_id, edge_type=marker)
    found = [e for e in list_edges_by_confidence(D("0")) if e.edge_type == marker]
    assert found == []


def test_list_edges_by_confidence_uses_latest_health_record() -> None:
    marker = f"confidence-latest-marker-{uuid4().hex[:8]}"
    edge_id = _id()
    _insert(edge_id=edge_id, edge_type=marker)
    insert_edge_health(
        edge_health_id=_id(),
        edge_id=edge_id,
        health_score=D("0.9"),
        confidence=D("0.9"),
        stability=D("0.5"),
        durability=D("0.5"),
        regime_consistency=D("0.5"),
        supporting_evidence_count=0,
        last_validation=_NOW,
        version=1,
        created_at=_NOW,
    )
    insert_edge_health(
        edge_health_id=_id(),
        edge_id=edge_id,
        health_score=D("0.2"),
        confidence=D("0.2"),
        stability=D("0.5"),
        durability=D("0.5"),
        regime_consistency=D("0.5"),
        supporting_evidence_count=0,
        last_validation=_NOW,
        version=2,
        created_at=_NOW + timedelta(seconds=1),
    )
    found_high = [
        e for e in list_edges_by_confidence(D("0.5")) if e.edge_type == marker
    ]
    found_low = [e for e in list_edges_by_confidence(D("0.1")) if e.edge_type == marker]
    assert found_high == []
    assert [e.edge_id for e in found_low] == [edge_id]
