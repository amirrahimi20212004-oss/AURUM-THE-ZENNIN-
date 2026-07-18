"""`strategy_evolution.evaluations` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.strategy_evolution.evaluations import record_evaluation
from aurum_core.strategy_evolution.lifecycle import LifecycleError
from aurum_core.strategy_evolution.monitoring import submit_for_review
from aurum_core.strategy_evolution.repository import Strategy
from aurum_core.strategy_evolution.revisions import create_revision
from aurum_core.strategy_evolution.strategies import create_strategy

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"se-eval-test-{uuid4().hex[:12]}"


def _create() -> Strategy:
    return create_strategy(
        name="test", version="1.0", created_at=_NOW, strategy_id=_id()
    )


def _create_under_review() -> Strategy:
    strategy = _create()
    create_revision(strategy_id=strategy.strategy_id, reason="x", at=_NOW)
    return submit_for_review(strategy_id=strategy.strategy_id, at=_NOW)


def test_record_evaluation_requires_under_review_status() -> None:
    strategy = _create()  # still "candidate"
    with pytest.raises(LifecycleError):
        record_evaluation(
            strategy_id=strategy.strategy_id,
            result="supports_promotion",
            confidence=Decimal("0.6"),
            summary="d",
            at=_NOW,
        )


def test_record_evaluation_rejects_draft_status() -> None:
    strategy = _create()
    create_revision(strategy_id=strategy.strategy_id, reason="x", at=_NOW)
    with pytest.raises(LifecycleError):
        record_evaluation(
            strategy_id=strategy.strategy_id,
            result="x",
            confidence=Decimal("0.5"),
            summary="d",
            at=_NOW,
        )


def test_record_evaluation_success() -> None:
    strategy = _create_under_review()
    evaluation = record_evaluation(
        strategy_id=strategy.strategy_id,
        result="supports_promotion",
        confidence=Decimal("0.85"),
        summary="Strong result",
        at=_NOW,
        validation_reference="val-1",
        monte_carlo_reference="mc-1",
        behavioural_reference="bf-1",
    )
    assert evaluation.strategy_id == strategy.strategy_id
    assert evaluation.result == "supports_promotion"
    assert evaluation.confidence == Decimal("0.85")
    assert evaluation.summary == "Strong result"
    assert evaluation.validation_reference == "val-1"
    assert evaluation.monte_carlo_reference == "mc-1"
    assert evaluation.behavioural_reference == "bf-1"


def test_record_evaluation_rejects_out_of_range_confidence() -> None:
    strategy = _create_under_review()
    with pytest.raises(ValueError, match="confidence"):
        record_evaluation(
            strategy_id=strategy.strategy_id,
            result="x",
            confidence=Decimal("1.5"),
            summary="d",
            at=_NOW,
        )


def test_record_evaluation_rejects_blank_result() -> None:
    strategy = _create_under_review()
    with pytest.raises(ValueError, match="result"):
        record_evaluation(
            strategy_id=strategy.strategy_id,
            result="  ",
            confidence=Decimal("0.5"),
            summary="d",
            at=_NOW,
        )


def test_record_evaluation_rejects_blank_summary() -> None:
    strategy = _create_under_review()
    with pytest.raises(ValueError, match="summary"):
        record_evaluation(
            strategy_id=strategy.strategy_id,
            result="x",
            confidence=Decimal("0.5"),
            summary=" ",
            at=_NOW,
        )


def test_multiple_evaluations_per_strategy_are_legal() -> None:
    strategy = _create_under_review()
    first = record_evaluation(
        strategy_id=strategy.strategy_id,
        result="a",
        confidence=Decimal("0.5"),
        summary="first pass",
        at=_NOW,
    )
    second = record_evaluation(
        strategy_id=strategy.strategy_id,
        result="b",
        confidence=Decimal("0.9"),
        summary="second pass",
        at=_NOW,
    )
    assert first.evaluation_id != second.evaluation_id
