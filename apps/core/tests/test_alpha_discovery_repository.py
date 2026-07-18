"""`alpha_discovery.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.alpha_discovery.events import record_event
from aurum_core.alpha_discovery.repository import (
    DuplicateAlphaCandidateError,
    DuplicateAssessmentError,
    DuplicateEvidenceError,
    assemble_assessment,
    assemble_candidate,
    assemble_evidence,
    insert_assessment,
    insert_candidate,
    insert_evidence,
    list_approved,
    list_archived,
    list_assessments_by_candidate,
    list_awaiting_review,
    list_by_hypothesis,
    list_by_relationship,
    list_by_status,
    list_by_strategy,
    list_candidates,
    list_evidence_by_candidate,
    list_recently_validated,
    list_rejected,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ad-repo-test-{uuid4().hex[:12]}"


def test_insert_candidate_creates_row_with_no_events_yet() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id,
        name="test candidate",
        signal_type="momentum",
        created_at=_NOW,
        source_hypothesis="hyp-1",
        notes="test note",
    )
    candidate = assemble_candidate(candidate_id)
    assert candidate.status == "discovered"
    assert candidate.name == "test candidate"
    assert candidate.source_hypothesis == "hyp-1"
    assert candidate.notes == "test note"
    assert candidate.confidence_score is None
    assert candidate.validated_at is None


def test_insert_candidate_rejects_duplicate_id() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    with pytest.raises(DuplicateAlphaCandidateError):
        insert_candidate(
            alpha_candidate_id=candidate_id, name="b", signal_type="y", created_at=_NOW
        )


def test_insert_candidate_rejects_blank_name() -> None:
    with pytest.raises(ValueError, match="name"):
        insert_candidate(
            alpha_candidate_id=_id(), name="  ", signal_type="x", created_at=_NOW
        )


def test_insert_candidate_rejects_blank_signal_type() -> None:
    with pytest.raises(ValueError, match="signal_type"):
        insert_candidate(
            alpha_candidate_id=_id(), name="a", signal_type=" ", created_at=_NOW
        )


def test_insert_candidate_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_candidate(
            alpha_candidate_id=_id(),
            name="a",
            signal_type="x",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_candidate_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_candidate(_id())


def test_status_and_confidence_resolve_from_latest_event() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    record_event(
        alpha_candidate_id=candidate_id,
        kind="DISCOVERED",
        payload={"confidence_score": "0.4"},
        recorded_at=_NOW,
    )
    candidate = assemble_candidate(candidate_id)
    assert candidate.status == "discovered"
    assert candidate.confidence_score == Decimal("0.4")

    record_event(
        alpha_candidate_id=candidate_id,
        kind="REVIEWED",
        payload={"confidence_score": "0.6"},
        recorded_at=_NOW,
    )
    candidate = assemble_candidate(candidate_id)
    assert candidate.status == "candidate"
    assert candidate.confidence_score == Decimal("0.6")

    record_event(
        alpha_candidate_id=candidate_id, kind="SUBMITTED", payload={}, recorded_at=_NOW
    )
    assert assemble_candidate(candidate_id).status == "under_review"

    record_event(
        alpha_candidate_id=candidate_id,
        kind="VALIDATED",
        payload={"confidence_score": "0.8"},
        recorded_at=_NOW,
    )
    candidate = assemble_candidate(candidate_id)
    assert candidate.status == "validated"
    assert candidate.confidence_score == Decimal("0.8")
    assert candidate.validated_at is not None

    record_event(
        alpha_candidate_id=candidate_id,
        kind="APPROVED",
        payload={"approved_by": "tester"},
        recorded_at=_NOW,
    )
    assert assemble_candidate(candidate_id).status == "approved"

    record_event(
        alpha_candidate_id=candidate_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    candidate = assemble_candidate(candidate_id)
    assert candidate.status == "archived"
    assert candidate.confidence_score == Decimal("0.8")  # unchanged by ARCHIVED


def test_assessment_recorded_event_never_changes_status() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    record_event(
        alpha_candidate_id=candidate_id,
        kind="ASSESSMENT_RECORDED",
        payload={"assessment_id": "a-1", "assessment_result": "x"},
        recorded_at=_NOW,
    )
    assert assemble_candidate(candidate_id).status == "discovered"


def test_evidence_attached_event_never_changes_status() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    record_event(
        alpha_candidate_id=candidate_id,
        kind="EVIDENCE_ATTACHED",
        payload={"evidence_id": "e-1", "evidence_type": "market_universe"},
        recorded_at=_NOW,
    )
    assert assemble_candidate(candidate_id).status == "discovered"


def test_list_by_status_filters() -> None:
    marker = f"status-marker-{uuid4().hex[:8]}"
    discovered_id = _id()
    insert_candidate(
        alpha_candidate_id=discovered_id, name="a", signal_type=marker, created_at=_NOW
    )
    candidate_status_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_status_id,
        name="a",
        signal_type=marker,
        created_at=_NOW,
    )
    record_event(
        alpha_candidate_id=candidate_status_id,
        kind="REVIEWED",
        payload={},
        recorded_at=_NOW,
    )

    discovered_only = [
        c for c in list_by_status("discovered") if c.signal_type == marker
    ]
    assert [c.alpha_candidate_id for c in discovered_only] == [discovered_id]

    candidate_only = [c for c in list_by_status("candidate") if c.signal_type == marker]
    assert [c.alpha_candidate_id for c in candidate_only] == [candidate_status_id]


def test_list_by_strategy_filters() -> None:
    marker = f"strat-{uuid4().hex[:8]}"
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id,
        name="a",
        signal_type="x",
        created_at=_NOW,
        source_strategy=marker,
    )
    found = list_by_strategy(marker)
    assert [c.alpha_candidate_id for c in found] == [candidate_id]


def test_list_by_hypothesis_filters() -> None:
    marker = f"hyp-{uuid4().hex[:8]}"
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id,
        name="a",
        signal_type="x",
        created_at=_NOW,
        source_hypothesis=marker,
    )
    found = list_by_hypothesis(marker)
    assert [c.alpha_candidate_id for c in found] == [candidate_id]


def test_list_by_relationship_filters() -> None:
    marker = f"rel-{uuid4().hex[:8]}"
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id,
        name="a",
        signal_type="x",
        created_at=_NOW,
        source_relationship=marker,
    )
    found = list_by_relationship(marker)
    assert [c.alpha_candidate_id for c in found] == [candidate_id]


def test_list_recently_validated_filters_by_cutoff() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    record_event(
        alpha_candidate_id=candidate_id, kind="VALIDATED", payload={}, recorded_at=_NOW
    )
    assert candidate_id in {c.alpha_candidate_id for c in list_recently_validated(_NOW)}

    future_cutoff = datetime(2999, 1, 1, tzinfo=UTC)
    assert candidate_id not in {
        c.alpha_candidate_id for c in list_recently_validated(future_cutoff)
    }


def test_list_approved_filters() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    record_event(
        alpha_candidate_id=candidate_id,
        kind="APPROVED",
        payload={"approved_by": "tester"},
        recorded_at=_NOW,
    )
    assert candidate_id in {c.alpha_candidate_id for c in list_approved()}


def test_list_rejected_filters() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    record_event(
        alpha_candidate_id=candidate_id,
        kind="REJECTED",
        payload={"reason": "insufficient"},
        recorded_at=_NOW,
    )
    assert candidate_id in {c.alpha_candidate_id for c in list_rejected()}


def test_list_archived_filters() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    record_event(
        alpha_candidate_id=candidate_id,
        kind="ARCHIVED",
        payload={"reason": "shelved"},
        recorded_at=_NOW,
    )
    assert candidate_id in {c.alpha_candidate_id for c in list_archived()}


def test_list_awaiting_review_filters() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    record_event(
        alpha_candidate_id=candidate_id, kind="REVIEWED", payload={}, recorded_at=_NOW
    )
    record_event(
        alpha_candidate_id=candidate_id, kind="SUBMITTED", payload={}, recorded_at=_NOW
    )
    assert candidate_id in {c.alpha_candidate_id for c in list_awaiting_review()}


def test_list_candidates_with_no_filters_includes_created_candidate() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    assert candidate_id in {c.alpha_candidate_id for c in list_candidates()}


def test_insert_evidence_creates_row() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    evidence_id = _id()
    insert_evidence(
        evidence_id=evidence_id,
        alpha_candidate_id=candidate_id,
        evidence_type="market_universe",
        reference="mu-1",
        summary="test summary",
        created_at=_NOW,
    )
    evidence = assemble_evidence(evidence_id)
    assert evidence.alpha_candidate_id == candidate_id
    assert evidence.evidence_type == "market_universe"
    assert evidence.reference == "mu-1"
    assert evidence.summary == "test summary"


def test_insert_evidence_rejects_duplicate_id() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    evidence_id = _id()
    insert_evidence(
        evidence_id=evidence_id,
        alpha_candidate_id=candidate_id,
        evidence_type="a",
        reference="r",
        summary="s",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateEvidenceError):
        insert_evidence(
            evidence_id=evidence_id,
            alpha_candidate_id=candidate_id,
            evidence_type="b",
            reference="r2",
            summary="s2",
            created_at=_NOW,
        )


def test_insert_evidence_rejects_blank_reference() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    with pytest.raises(ValueError, match="reference"):
        insert_evidence(
            evidence_id=_id(),
            alpha_candidate_id=candidate_id,
            evidence_type="a",
            reference=" ",
            summary="s",
            created_at=_NOW,
        )


def test_assemble_evidence_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_evidence(_id())


def test_list_evidence_by_candidate_filters() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    evidence_id = _id()
    insert_evidence(
        evidence_id=evidence_id,
        alpha_candidate_id=candidate_id,
        evidence_type="a",
        reference="r",
        summary="s",
        created_at=_NOW,
    )
    found = list_evidence_by_candidate(candidate_id)
    assert [e.evidence_id for e in found] == [evidence_id]


def test_insert_assessment_creates_row() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    assessment_id = _id()
    insert_assessment(
        assessment_id=assessment_id,
        alpha_candidate_id=candidate_id,
        assessment_result="supports_alpha",
        confidence=Decimal("0.65"),
        summary="test summary",
        validation_reference="val-1",
        monte_carlo_reference="mc-1",
        behavioural_reference="bf-1",
        created_at=_NOW,
    )
    assessment = assemble_assessment(assessment_id)
    assert assessment.alpha_candidate_id == candidate_id
    assert assessment.assessment_result == "supports_alpha"
    assert assessment.confidence == Decimal("0.65")
    assert assessment.validation_reference == "val-1"


def test_insert_assessment_rejects_duplicate_id() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    assessment_id = _id()
    insert_assessment(
        assessment_id=assessment_id,
        alpha_candidate_id=candidate_id,
        assessment_result="a",
        confidence=Decimal("0.5"),
        summary="s",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateAssessmentError):
        insert_assessment(
            assessment_id=assessment_id,
            alpha_candidate_id=candidate_id,
            assessment_result="b",
            confidence=Decimal("0.6"),
            summary="s2",
            created_at=_NOW,
        )


def test_insert_assessment_rejects_blank_assessment_result() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    with pytest.raises(ValueError, match="assessment_result"):
        insert_assessment(
            assessment_id=_id(),
            alpha_candidate_id=candidate_id,
            assessment_result=" ",
            confidence=Decimal("0.5"),
            summary="s",
            created_at=_NOW,
        )


def test_assemble_assessment_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_assessment(_id())


def test_list_assessments_by_candidate_filters() -> None:
    candidate_id = _id()
    insert_candidate(
        alpha_candidate_id=candidate_id, name="a", signal_type="x", created_at=_NOW
    )
    assessment_id = _id()
    insert_assessment(
        assessment_id=assessment_id,
        alpha_candidate_id=candidate_id,
        assessment_result="a",
        confidence=Decimal("0.5"),
        summary="s",
        created_at=_NOW,
    )
    found = list_assessments_by_candidate(candidate_id)
    assert [a.assessment_id for a in found] == [assessment_id]
