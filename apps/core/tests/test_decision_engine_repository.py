"""`decision_engine.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.decision_engine.events import record_event
from aurum_core.decision_engine.repository import (
    DuplicateDecisionError,
    DuplicateEvidenceError,
    DuplicateRecommendationError,
    assemble_decision,
    assemble_evidence,
    assemble_recommendation,
    insert_decision,
    insert_evidence,
    insert_recommendation,
    list_active_decisions,
    list_approved_decisions,
    list_archived_decisions,
    list_decisions,
    list_decisions_by_priority,
    list_decisions_by_status,
    list_evidence_by_decision,
    list_evidence_by_source_module,
    list_recommendations_awaiting_review,
    list_recommendations_by_decision,
    list_rejected_decisions,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"de-repo-test-{uuid4().hex[:12]}"


def test_insert_decision_creates_row_with_no_events_yet() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="test decision",
        decision_type="x",
        priority=3,
        overall_confidence=Decimal("0.7"),
        evidence_grade="grade_b",
        created_at=_NOW,
        notes="test note",
    )
    decision = assemble_decision(decision_id)
    assert decision.status == "created"
    assert decision.decision_name == "test decision"
    assert decision.decision_type == "x"
    assert decision.priority == 3
    assert decision.overall_confidence == Decimal("0.7")
    assert decision.evidence_grade == "grade_b"
    assert decision.notes == "test note"


def test_insert_decision_rejects_duplicate_id() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateDecisionError):
        insert_decision(
            decision_id=decision_id,
            decision_name="b",
            decision_type="y",
            priority=2,
            overall_confidence=Decimal("0.6"),
            evidence_grade="grade_c",
            created_at=_NOW,
        )


def test_insert_decision_rejects_blank_name() -> None:
    with pytest.raises(ValueError, match="decision_name"):
        insert_decision(
            decision_id=_id(),
            decision_name="  ",
            decision_type="x",
            priority=1,
            overall_confidence=Decimal("0.5"),
            evidence_grade="grade_b",
            created_at=_NOW,
        )


def test_insert_decision_rejects_blank_decision_type() -> None:
    with pytest.raises(ValueError, match="decision_type"):
        insert_decision(
            decision_id=_id(),
            decision_name="a",
            decision_type=" ",
            priority=1,
            overall_confidence=Decimal("0.5"),
            evidence_grade="grade_b",
            created_at=_NOW,
        )


def test_insert_decision_rejects_blank_evidence_grade() -> None:
    with pytest.raises(ValueError, match="evidence_grade"):
        insert_decision(
            decision_id=_id(),
            decision_name="a",
            decision_type="x",
            priority=1,
            overall_confidence=Decimal("0.5"),
            evidence_grade=" ",
            created_at=_NOW,
        )


def test_insert_decision_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_decision(
            decision_id=_id(),
            decision_name="a",
            decision_type="x",
            priority=1,
            overall_confidence=Decimal("0.5"),
            evidence_grade="grade_b",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_decision_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_decision(_id())


def test_decision_status_resolves_from_latest_event() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    assert assemble_decision(decision_id).status == "created"

    record_event(
        decision_id=decision_id, kind="EVALUATION_STARTED", payload={}, recorded_at=_NOW
    )
    assert assemble_decision(decision_id).status == "evaluating"

    record_event(
        decision_id=decision_id,
        kind="GENERATED",
        payload={"recommendation_id": "rec-1"},
        recorded_at=_NOW,
    )
    assert assemble_decision(decision_id).status == "recommended"

    record_event(
        decision_id=decision_id,
        kind="APPROVED",
        payload={"approved_by": "approver"},
        recorded_at=_NOW,
    )
    assert assemble_decision(decision_id).status == "approved"

    record_event(
        decision_id=decision_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_decision(decision_id).status == "archived"


def test_decision_generated_before_evaluating_does_not_advance_status() -> None:
    """`GENERATED` only bumps `evaluating` -> `recommended`; firing
    before evaluation begins (a raw event, not reachable via the public
    API) leaves status at `created`."""
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="GENERATED",
        payload={"recommendation_id": "rec-1"},
        recorded_at=_NOW,
    )
    assert assemble_decision(decision_id).status == "created"


def test_decision_rejected_status_resolves() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    record_event(
        decision_id=decision_id, kind="EVALUATION_STARTED", payload={}, recorded_at=_NOW
    )
    record_event(
        decision_id=decision_id,
        kind="GENERATED",
        payload={"recommendation_id": "rec-1"},
        recorded_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="REJECTED",
        payload={"reason": "no"},
        recorded_at=_NOW,
    )
    assert assemble_decision(decision_id).status == "rejected"


def test_list_by_status_filters() -> None:
    marker = f"status-marker-{uuid4().hex[:8]}"
    created_id = _id()
    insert_decision(
        decision_id=created_id,
        decision_name="a",
        decision_type=marker,
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    evaluating_id = _id()
    insert_decision(
        decision_id=evaluating_id,
        decision_name="a",
        decision_type=marker,
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    record_event(
        decision_id=evaluating_id,
        kind="EVALUATION_STARTED",
        payload={},
        recorded_at=_NOW,
    )

    created_only = [
        d for d in list_decisions_by_status("created") if d.decision_type == marker
    ]
    assert [d.decision_id for d in created_only] == [created_id]

    evaluating_only = [
        d for d in list_decisions_by_status("evaluating") if d.decision_type == marker
    ]
    assert [d.decision_id for d in evaluating_only] == [evaluating_id]


def test_list_decisions_by_priority_filters() -> None:
    marker = f"priority-marker-{uuid4().hex[:8]}"
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type=marker,
        priority=42,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    found = [d for d in list_decisions_by_priority(42) if d.decision_type == marker]
    assert [d.decision_id for d in found] == [decision_id]


def test_list_active_decisions_excludes_archived() -> None:
    active_id = _id()
    insert_decision(
        decision_id=active_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    archived_id = _id()
    insert_decision(
        decision_id=archived_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    record_event(
        decision_id=archived_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    active_ids = {d.decision_id for d in list_active_decisions()}
    assert active_id in active_ids
    assert archived_id not in active_ids


def test_list_approved_decisions_filters() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="APPROVED",
        payload={"approved_by": "approver"},
        recorded_at=_NOW,
    )
    assert decision_id in {d.decision_id for d in list_approved_decisions()}


def test_list_rejected_decisions_filters() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="REJECTED",
        payload={"reason": "no"},
        recorded_at=_NOW,
    )
    assert decision_id in {d.decision_id for d in list_rejected_decisions()}


def test_list_archived_decisions_filters() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert decision_id in {d.decision_id for d in list_archived_decisions()}


def test_list_decisions_with_no_filters_includes_created_decision() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    assert decision_id in {d.decision_id for d in list_decisions()}


def test_insert_evidence_creates_row() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    evidence_id = _id()
    insert_evidence(
        evidence_id=evidence_id,
        decision_id=decision_id,
        source_module="alpha_discovery",
        source_reference="ref-1",
        evidence_type="signal_strength",
        weight=Decimal("0.8"),
        created_at=_NOW,
    )
    evidence = assemble_evidence(evidence_id)
    assert evidence.decision_id == decision_id
    assert evidence.source_module == "alpha_discovery"
    assert evidence.source_reference == "ref-1"
    assert evidence.evidence_type == "signal_strength"
    assert evidence.weight == Decimal("0.8")
    assert evidence.status == "attached"


def test_insert_evidence_rejects_duplicate_id() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    evidence_id = _id()
    insert_evidence(
        evidence_id=evidence_id,
        decision_id=decision_id,
        source_module="alpha_discovery",
        source_reference="ref-1",
        evidence_type="signal_strength",
        weight=Decimal("0.8"),
        created_at=_NOW,
    )
    with pytest.raises(DuplicateEvidenceError):
        insert_evidence(
            evidence_id=evidence_id,
            decision_id=decision_id,
            source_module="market_universe",
            source_reference="ref-2",
            evidence_type="correlation",
            weight=Decimal("0.4"),
            created_at=_NOW,
        )


def test_insert_evidence_rejects_blank_source_module() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    with pytest.raises(ValueError, match="source_module"):
        insert_evidence(
            evidence_id=_id(),
            decision_id=decision_id,
            source_module=" ",
            source_reference="ref-1",
            evidence_type="signal_strength",
            weight=Decimal("0.8"),
            created_at=_NOW,
        )


def test_assemble_evidence_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_evidence(_id())


def test_evidence_status_is_always_attached() -> None:
    """`DecisionEvidence` has no lifecycle diagram of its own -- its
    status is fixed at `"attached"` for its entire life (ADR-0040
    Context)."""
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    evidence_id = _id()
    insert_evidence(
        evidence_id=evidence_id,
        decision_id=decision_id,
        source_module="alpha_discovery",
        source_reference="ref-1",
        evidence_type="signal_strength",
        weight=Decimal("0.8"),
        created_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_evidence(evidence_id).status == "attached"


def test_list_evidence_by_decision_filters() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    evidence_id = _id()
    insert_evidence(
        evidence_id=evidence_id,
        decision_id=decision_id,
        source_module="alpha_discovery",
        source_reference="ref-1",
        evidence_type="signal_strength",
        weight=Decimal("0.8"),
        created_at=_NOW,
    )
    found = list_evidence_by_decision(decision_id)
    assert [e.evidence_id for e in found] == [evidence_id]


def test_list_evidence_by_source_module_filters() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    marker = f"source-marker-{uuid4().hex[:8]}"
    evidence_id = _id()
    insert_evidence(
        evidence_id=evidence_id,
        decision_id=decision_id,
        source_module=marker,
        source_reference="ref-1",
        evidence_type="signal_strength",
        weight=Decimal("0.8"),
        created_at=_NOW,
    )
    found = list_evidence_by_source_module(marker)
    assert [e.evidence_id for e in found] == [evidence_id]


def test_insert_recommendation_creates_row() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="increase_allocation",
        suggested_allocation=Decimal("5.0"),
        created_at=_NOW,
    )
    recommendation = assemble_recommendation(recommendation_id)
    assert recommendation.decision_id == decision_id
    assert recommendation.alpha_candidate_id == "alpha-1"
    assert recommendation.portfolio_id is None
    assert recommendation.strategy_id is None
    assert recommendation.recommendation == "increase_allocation"
    assert recommendation.suggested_allocation == Decimal("5.0")
    assert recommendation.status == "generated"


def test_insert_recommendation_rejects_duplicate_id() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    with pytest.raises(DuplicateRecommendationError):
        insert_recommendation(
            recommendation_id=recommendation_id,
            decision_id=decision_id,
            strategy_id="strat-1",
            recommendation="y",
            suggested_allocation=Decimal("2.0"),
            created_at=_NOW,
        )


def test_insert_recommendation_rejects_blank_recommendation() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    with pytest.raises(ValueError, match="recommendation"):
        insert_recommendation(
            recommendation_id=_id(),
            decision_id=decision_id,
            alpha_candidate_id="alpha-1",
            recommendation=" ",
            suggested_allocation=Decimal("1.0"),
            created_at=_NOW,
        )


def test_assemble_recommendation_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_recommendation(_id())


def test_recommendation_status_resolves_from_parent_decision_event_log() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "generated"

    record_event(
        decision_id=decision_id,
        kind="REVIEWED",
        payload={"recommendation_id": recommendation_id},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "reviewed"

    record_event(
        decision_id=decision_id,
        kind="ACCEPTED",
        payload={"recommendation_id": recommendation_id, "accepted_by": "reviewer"},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "accepted"


def test_recommendation_declined_status_resolves() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="REVIEWED",
        payload={"recommendation_id": recommendation_id},
        recorded_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="DECLINED",
        payload={"recommendation_id": recommendation_id, "reason": "no"},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "declined"


def test_recommendation_events_scoped_to_correct_recommendation_id() -> None:
    """A `REVIEWED` event for one recommendation must not affect a
    sibling recommendation's own derived status."""
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    rec_a = _id()
    insert_recommendation(
        recommendation_id=rec_a,
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    rec_b = _id()
    insert_recommendation(
        recommendation_id=rec_b,
        decision_id=decision_id,
        alpha_candidate_id="alpha-2",
        recommendation="y",
        suggested_allocation=Decimal("2.0"),
        created_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="REVIEWED",
        payload={"recommendation_id": rec_a},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(rec_a).status == "reviewed"
    assert assemble_recommendation(rec_b).status == "generated"


def test_recommendation_swept_to_archived_by_decision_archival() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    record_event(
        decision_id=decision_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "archived"


def test_list_recommendations_by_decision_filters() -> None:
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    found = list_recommendations_by_decision(decision_id)
    assert [r.recommendation_id for r in found] == [recommendation_id]


def test_list_recommendations_awaiting_review_reflects_recommendation_progress() -> (
    None
):
    decision_id = _id()
    insert_decision(
        decision_id=decision_id,
        decision_name="a",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    assert recommendation_id in {
        r.recommendation_id for r in list_recommendations_awaiting_review()
    }

    record_event(
        decision_id=decision_id,
        kind="REVIEWED",
        payload={"recommendation_id": recommendation_id},
        recorded_at=_NOW,
    )
    assert recommendation_id not in {
        r.recommendation_id for r in list_recommendations_awaiting_review()
    }
