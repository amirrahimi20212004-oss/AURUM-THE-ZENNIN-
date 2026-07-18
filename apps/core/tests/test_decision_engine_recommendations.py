"""`decision_engine.recommendations` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.decision_engine.decisions import create_decision
from aurum_core.decision_engine.lifecycle import LifecycleError
from aurum_core.decision_engine.monitoring import (
    accept_recommendation,
    approve_decision,
    archive_decision,
    begin_evaluation,
    review_recommendation,
)
from aurum_core.decision_engine.recommendations import generate_recommendation
from aurum_core.decision_engine.repository import assemble_decision

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"de-rec-test-{uuid4().hex[:12]}"


def _created_decision_id() -> str:
    return create_decision(
        decision_name="test",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
        decision_id=_id(),
    ).decision_id


def _evaluating_decision_id() -> str:
    decision_id = _created_decision_id()
    begin_evaluation(decision_id=decision_id, at=_NOW)
    return decision_id


def test_generate_recommendation_starts_generated() -> None:
    decision_id = _evaluating_decision_id()
    recommendation = generate_recommendation(
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="increase_allocation",
        suggested_allocation=Decimal("5.0"),
        created_at=_NOW,
    )
    assert recommendation.status == "generated"


def test_generate_recommendation_generates_id_when_not_supplied() -> None:
    decision_id = _evaluating_decision_id()
    recommendation = generate_recommendation(
        decision_id=decision_id,
        strategy_id="strat-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    assert recommendation.recommendation_id


def test_generate_recommendation_stores_fields() -> None:
    decision_id = _evaluating_decision_id()
    recommendation = generate_recommendation(
        decision_id=decision_id,
        portfolio_id="portfolio-1",
        alpha_candidate_id="alpha-2",
        strategy_id="strat-2",
        recommendation="new_position",
        suggested_allocation=Decimal("3.5"),
        created_at=_NOW,
        notes="high-conviction",
        recommendation_id=_id(),
    )
    assert recommendation.decision_id == decision_id
    assert recommendation.portfolio_id == "portfolio-1"
    assert recommendation.alpha_candidate_id == "alpha-2"
    assert recommendation.strategy_id == "strat-2"
    assert recommendation.recommendation == "new_position"
    assert recommendation.suggested_allocation == Decimal("3.5")
    assert recommendation.notes == "high-conviction"


def test_generate_recommendation_rejects_missing_decision() -> None:
    with pytest.raises(LookupError):
        generate_recommendation(
            decision_id="does-not-exist",
            alpha_candidate_id="alpha-1",
            recommendation="x",
            suggested_allocation=Decimal("1.0"),
            created_at=_NOW,
        )


def test_generate_recommendation_requires_at_least_one_origin() -> None:
    decision_id = _evaluating_decision_id()
    with pytest.raises(
        ValueError, match="portfolio_id, alpha_candidate_id, or strategy_id"
    ):
        generate_recommendation(
            decision_id=decision_id,
            recommendation="x",
            suggested_allocation=Decimal("1.0"),
            created_at=_NOW,
        )


def test_generate_recommendation_rejects_created_decision() -> None:
    """A decision still `created` (evaluation not yet begun) is not
    eligible."""
    decision_id = _created_decision_id()
    with pytest.raises(LifecycleError):
        generate_recommendation(
            decision_id=decision_id,
            alpha_candidate_id="alpha-1",
            recommendation="x",
            suggested_allocation=Decimal("1.0"),
            created_at=_NOW,
        )


def test_generate_recommendation_rejects_archived_decision() -> None:
    decision_id = _evaluating_decision_id()
    archive_decision(decision_id=decision_id, at=_NOW, reason="closing")
    with pytest.raises(LifecycleError):
        generate_recommendation(
            decision_id=decision_id,
            alpha_candidate_id="alpha-1",
            recommendation="x",
            suggested_allocation=Decimal("1.0"),
            created_at=_NOW,
        )


def test_generate_recommendation_legal_when_decision_already_recommended() -> None:
    """A second recommendation is legal while the decision is already
    `recommended` (ADR-0040 Context)."""
    decision_id = _evaluating_decision_id()
    generate_recommendation(
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    assert assemble_decision(decision_id).status == "recommended"
    second = generate_recommendation(
        decision_id=decision_id,
        alpha_candidate_id="alpha-2",
        recommendation="y",
        suggested_allocation=Decimal("2.0"),
        created_at=_NOW,
    )
    assert second.status == "generated"


def test_generate_recommendation_legal_when_decision_approved() -> None:
    """A recommendation is legal while the decision is already
    `approved` (ADR-0040 Context)."""
    decision_id = _evaluating_decision_id()
    first = generate_recommendation(
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    review_recommendation(recommendation_id=first.recommendation_id, at=_NOW)
    accept_recommendation(
        recommendation_id=first.recommendation_id, at=_NOW, accepted_by="reviewer"
    )
    approve_decision(decision_id=decision_id, at=_NOW, approved_by="approver")
    assert assemble_decision(decision_id).status == "approved"
    second = generate_recommendation(
        decision_id=decision_id,
        alpha_candidate_id="alpha-2",
        recommendation="y",
        suggested_allocation=Decimal("2.0"),
        created_at=_NOW,
    )
    assert second.status == "generated"


def test_generate_recommendation_first_firing_advances_decision_to_recommended() -> (
    None
):
    decision_id = _evaluating_decision_id()
    generate_recommendation(
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    assert assemble_decision(decision_id).status == "recommended"


def test_generate_recommendation_second_firing_does_not_regress_decision_status() -> (
    None
):
    decision_id = _evaluating_decision_id()
    generate_recommendation(
        decision_id=decision_id,
        alpha_candidate_id="alpha-1",
        recommendation="x",
        suggested_allocation=Decimal("1.0"),
        created_at=_NOW,
    )
    first = assemble_decision(decision_id).status
    generate_recommendation(
        decision_id=decision_id,
        alpha_candidate_id="alpha-2",
        recommendation="y",
        suggested_allocation=Decimal("2.0"),
        created_at=_NOW,
    )
    assert assemble_decision(decision_id).status == first == "recommended"
