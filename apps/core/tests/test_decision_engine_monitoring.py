"""`decision_engine.monitoring` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.decision_engine.decisions import create_decision
from aurum_core.decision_engine.evidence import attach_evidence
from aurum_core.decision_engine.lifecycle import LifecycleError
from aurum_core.decision_engine.monitoring import (
    accept_recommendation,
    approve_decision,
    archive_decision,
    begin_evaluation,
    decline_recommendation,
    reject_decision,
    review_recommendation,
    summarize_monitoring,
)
from aurum_core.decision_engine.recommendations import generate_recommendation
from aurum_core.decision_engine.repository import (
    Decision,
    DecisionRecommendation,
    assemble_decision,
    assemble_evidence,
    assemble_recommendation,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"de-mon-test-{uuid4().hex[:12]}"


def _create() -> Decision:
    return create_decision(
        decision_name="test",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
        decision_id=_id(),
    )


def _create_evaluating() -> Decision:
    decision = _create()
    return begin_evaluation(decision_id=decision.decision_id, at=_NOW)


def _generate(decision_id: str) -> DecisionRecommendation:
    return generate_recommendation(
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )


def _reviewed(decision_id: str) -> DecisionRecommendation:
    recommendation = _generate(decision_id)
    return review_recommendation(
        recommendation_id=recommendation.recommendation_id, at=_NOW
    )


def test_begin_evaluation_requires_created_status() -> None:
    decision = _create_evaluating()  # already "evaluating"
    with pytest.raises(LifecycleError):
        begin_evaluation(decision_id=decision.decision_id, at=_NOW)


def test_begin_evaluation_success() -> None:
    decision = _create()
    updated = begin_evaluation(decision_id=decision.decision_id, at=_NOW)
    assert updated.status == "evaluating"


def test_approve_decision_requires_recommended_status() -> None:
    decision = _create_evaluating()  # still "evaluating", no recommendation yet
    with pytest.raises(LifecycleError):
        approve_decision(decision_id=decision.decision_id, at=_NOW, approved_by="x")


def test_approve_decision_success() -> None:
    decision = _create_evaluating()
    _generate(decision.decision_id)
    updated = approve_decision(
        decision_id=decision.decision_id, at=_NOW, approved_by="approver"
    )
    assert updated.status == "approved"


def test_approve_decision_rejects_blank_approved_by() -> None:
    decision = _create_evaluating()
    _generate(decision.decision_id)
    with pytest.raises(ValueError, match="approved_by"):
        approve_decision(decision_id=decision.decision_id, at=_NOW, approved_by=" ")


def test_approve_decision_does_not_require_recommendation_accepted() -> None:
    """Decision approval and recommendation acceptance are deliberately
    independent axes (ADR-0040 Context) -- approval only requires the
    decision itself is `recommended`."""
    decision = _create_evaluating()
    recommendation = _generate(decision.decision_id)
    updated = approve_decision(
        decision_id=decision.decision_id, at=_NOW, approved_by="approver"
    )
    assert updated.status == "approved"
    assert assemble_recommendation(recommendation.recommendation_id).status == (
        "generated"
    )


def test_reject_decision_requires_recommended_status() -> None:
    decision = _create_evaluating()  # still "evaluating"
    with pytest.raises(LifecycleError):
        reject_decision(decision_id=decision.decision_id, at=_NOW, reason="no")


def test_reject_decision_success() -> None:
    decision = _create_evaluating()
    _generate(decision.decision_id)
    updated = reject_decision(
        decision_id=decision.decision_id, at=_NOW, reason="low confidence"
    )
    assert updated.status == "rejected"


def test_reject_decision_rejects_blank_reason() -> None:
    decision = _create_evaluating()
    _generate(decision.decision_id)
    with pytest.raises(ValueError, match="reason"):
        reject_decision(decision_id=decision.decision_id, at=_NOW, reason=" ")


def test_archive_decision_legal_from_every_non_terminal_status() -> None:
    created = _create()
    updated = archive_decision(
        decision_id=created.decision_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    evaluating = _create_evaluating()
    updated = archive_decision(
        decision_id=evaluating.decision_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    recommended = _create_evaluating()
    _generate(recommended.decision_id)
    updated = archive_decision(
        decision_id=recommended.decision_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    approved = _create_evaluating()
    _generate(approved.decision_id)
    approve_decision(decision_id=approved.decision_id, at=_NOW, approved_by="approver")
    updated = archive_decision(decision_id=approved.decision_id, at=_NOW, reason="done")
    assert updated.status == "archived"

    rejected = _create_evaluating()
    _generate(rejected.decision_id)
    reject_decision(decision_id=rejected.decision_id, at=_NOW, reason="no")
    updated = archive_decision(decision_id=rejected.decision_id, at=_NOW, reason="done")
    assert updated.status == "archived"


def test_archive_decision_raises_when_already_archived() -> None:
    decision = _create()
    archive_decision(decision_id=decision.decision_id, at=_NOW, reason="first")
    with pytest.raises(LifecycleError):
        archive_decision(decision_id=decision.decision_id, at=_NOW, reason="second")


def test_archive_decision_rejects_blank_reason() -> None:
    decision = _create()
    with pytest.raises(ValueError, match="reason"):
        archive_decision(decision_id=decision.decision_id, at=_NOW, reason="  ")


def test_archive_decision_sweeps_every_recommendation_to_archived() -> None:
    decision = _create_evaluating()
    generated = _generate(decision.decision_id)
    reviewed = _reviewed(decision.decision_id)
    accepted = _reviewed(decision.decision_id)
    accept_recommendation(
        recommendation_id=accepted.recommendation_id, at=_NOW, accepted_by="reviewer"
    )
    declined = _reviewed(decision.decision_id)
    decline_recommendation(
        recommendation_id=declined.recommendation_id, at=_NOW, reason="no"
    )

    archive_decision(decision_id=decision.decision_id, at=_NOW, reason="done")

    assert assemble_recommendation(generated.recommendation_id).status == "archived"
    assert assemble_recommendation(reviewed.recommendation_id).status == "archived"
    assert assemble_recommendation(accepted.recommendation_id).status == "archived"
    assert assemble_recommendation(declined.recommendation_id).status == "archived"


def test_archive_decision_does_not_sweep_evidence() -> None:
    """Disclosed asymmetry with recommendations -- evidence remains a
    historical fact, unaffected by decision archival (ADR-0040
    Context/Consequences item 4)."""
    decision = _create_evaluating()
    evidence = attach_evidence(
        decision_id=decision.decision_id,
        source_module="alpha_discovery",
        source_reference="ref-1",
        evidence_type="signal_strength",
        weight=Decimal("0.5"),
        created_at=_NOW,
    )
    archive_decision(decision_id=decision.decision_id, at=_NOW, reason="done")
    assert assemble_evidence(evidence.evidence_id).status == "attached"


def test_review_recommendation_requires_generated_status() -> None:
    decision = _create_evaluating()
    recommendation = _reviewed(decision.decision_id)  # already "reviewed"
    with pytest.raises(LifecycleError):
        review_recommendation(
            recommendation_id=recommendation.recommendation_id, at=_NOW
        )


def test_review_recommendation_success() -> None:
    decision = _create_evaluating()
    recommendation = _generate(decision.decision_id)
    updated = review_recommendation(
        recommendation_id=recommendation.recommendation_id, at=_NOW
    )
    assert updated.status == "reviewed"


def test_accept_recommendation_requires_reviewed_status() -> None:
    decision = _create_evaluating()
    recommendation = _generate(decision.decision_id)  # still "generated"
    with pytest.raises(LifecycleError):
        accept_recommendation(
            recommendation_id=recommendation.recommendation_id,
            at=_NOW,
            accepted_by="reviewer",
        )


def test_accept_recommendation_success() -> None:
    decision = _create_evaluating()
    recommendation = _reviewed(decision.decision_id)
    updated = accept_recommendation(
        recommendation_id=recommendation.recommendation_id,
        at=_NOW,
        accepted_by="reviewer",
    )
    assert updated.status == "accepted"


def test_accept_recommendation_rejects_blank_accepted_by() -> None:
    decision = _create_evaluating()
    recommendation = _reviewed(decision.decision_id)
    with pytest.raises(ValueError, match="accepted_by"):
        accept_recommendation(
            recommendation_id=recommendation.recommendation_id, at=_NOW, accepted_by=" "
        )


def test_accept_recommendation_does_not_advance_decision() -> None:
    """Decision approval is a direct operation, unlike
    `portfolio_intelligence`'s purely side-effect-derived `approved`
    status -- accepting a recommendation never itself advances the
    parent decision (ADR-0040 Context/Consequences item 2)."""
    decision = _create_evaluating()
    recommendation = _reviewed(decision.decision_id)
    accept_recommendation(
        recommendation_id=recommendation.recommendation_id,
        at=_NOW,
        accepted_by="reviewer",
    )
    assert assemble_decision(decision.decision_id).status == "recommended"


def test_decline_recommendation_requires_reviewed_status() -> None:
    decision = _create_evaluating()
    recommendation = _generate(decision.decision_id)  # still "generated"
    with pytest.raises(LifecycleError):
        decline_recommendation(
            recommendation_id=recommendation.recommendation_id, at=_NOW, reason="no"
        )


def test_decline_recommendation_success() -> None:
    decision = _create_evaluating()
    recommendation = _reviewed(decision.decision_id)
    updated = decline_recommendation(
        recommendation_id=recommendation.recommendation_id, at=_NOW, reason="no"
    )
    assert updated.status == "declined"


def test_decline_recommendation_rejects_blank_reason() -> None:
    decision = _create_evaluating()
    recommendation = _reviewed(decision.decision_id)
    with pytest.raises(ValueError, match="reason"):
        decline_recommendation(
            recommendation_id=recommendation.recommendation_id, at=_NOW, reason=" "
        )


def test_decline_recommendation_does_not_advance_decision() -> None:
    decision = _create_evaluating()
    recommendation = _reviewed(decision.decision_id)
    decline_recommendation(
        recommendation_id=recommendation.recommendation_id, at=_NOW, reason="no"
    )
    assert assemble_decision(decision.decision_id).status == "recommended"


def test_summarize_monitoring_reflects_current_state() -> None:
    decision = _create_evaluating()
    attach_evidence(
        decision_id=decision.decision_id,
        source_module="alpha_discovery",
        source_reference="ref-1",
        evidence_type="signal_strength",
        weight=Decimal("0.5"),
        created_at=_NOW,
    )
    _generate(decision.decision_id)
    snapshot = summarize_monitoring(decision.decision_id)
    assert snapshot.status == "recommended"
    assert snapshot.evidence_count == 1
    assert snapshot.recommendation_count == 1
