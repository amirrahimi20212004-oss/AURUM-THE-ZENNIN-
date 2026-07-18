"""`portfolio_intelligence.recommendations` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio_intelligence.lifecycle import LifecycleError
from aurum_core.portfolio_intelligence.monitoring import (
    accept_recommendation,
    activate_portfolio,
    archive_portfolio,
    review_recommendation,
)
from aurum_core.portfolio_intelligence.portfolios import create_portfolio
from aurum_core.portfolio_intelligence.recommendations import generate_recommendation
from aurum_core.portfolio_intelligence.repository import assemble_portfolio

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"pi-rec-test-{uuid4().hex[:12]}"


def _created_portfolio_id() -> str:
    return create_portfolio(
        name="test", base_currency="USD", created_at=_NOW, portfolio_id=_id()
    ).portfolio_id


def _active_portfolio_id() -> str:
    portfolio_id = _created_portfolio_id()
    activate_portfolio(portfolio_id=portfolio_id, at=_NOW)
    return portfolio_id


def test_generate_recommendation_starts_generated() -> None:
    portfolio_id = _active_portfolio_id()
    recommendation = generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.75"),
        recommendation_type="increase_allocation",
        priority=1,
        created_at=_NOW,
    )
    assert recommendation.status == "generated"


def test_generate_recommendation_generates_id_when_not_supplied() -> None:
    portfolio_id = _active_portfolio_id()
    recommendation = generate_recommendation(
        portfolio_id=portfolio_id,
        strategy_id="strat-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    assert recommendation.recommendation_id


def test_generate_recommendation_stores_fields() -> None:
    portfolio_id = _active_portfolio_id()
    recommendation = generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-2",
        strategy_id="strat-2",
        confidence=Decimal("0.9"),
        recommendation_type="new_position",
        priority=5,
        created_at=_NOW,
        notes="high-conviction",
        recommendation_id=_id(),
    )
    assert recommendation.portfolio_id == portfolio_id
    assert recommendation.alpha_candidate_id == "alpha-2"
    assert recommendation.strategy_id == "strat-2"
    assert recommendation.confidence == Decimal("0.9")
    assert recommendation.recommendation_type == "new_position"
    assert recommendation.priority == 5
    assert recommendation.notes == "high-conviction"


def test_generate_recommendation_rejects_missing_portfolio() -> None:
    with pytest.raises(LookupError):
        generate_recommendation(
            portfolio_id="does-not-exist",
            alpha_candidate_id="alpha-1",
            confidence=Decimal("0.5"),
            recommendation_type="x",
            priority=1,
            created_at=_NOW,
        )


def test_generate_recommendation_requires_at_least_one_origin() -> None:
    portfolio_id = _active_portfolio_id()
    with pytest.raises(ValueError, match="alpha_candidate_id or strategy_id"):
        generate_recommendation(
            portfolio_id=portfolio_id,
            confidence=Decimal("0.5"),
            recommendation_type="x",
            priority=1,
            created_at=_NOW,
        )


def test_generate_recommendation_rejects_created_portfolio() -> None:
    """A portfolio still `created` (never activated) is not eligible."""
    portfolio_id = _created_portfolio_id()
    with pytest.raises(LifecycleError):
        generate_recommendation(
            portfolio_id=portfolio_id,
            alpha_candidate_id="alpha-1",
            confidence=Decimal("0.5"),
            recommendation_type="x",
            priority=1,
            created_at=_NOW,
        )


def test_generate_recommendation_rejects_archived_portfolio() -> None:
    portfolio_id = _active_portfolio_id()
    archive_portfolio(portfolio_id=portfolio_id, at=_NOW, reason="closing")
    with pytest.raises(LifecycleError):
        generate_recommendation(
            portfolio_id=portfolio_id,
            alpha_candidate_id="alpha-1",
            confidence=Decimal("0.5"),
            recommendation_type="x",
            priority=1,
            created_at=_NOW,
        )


def test_generate_recommendation_accepted_when_portfolio_under_review() -> None:
    """A second recommendation is legal while the portfolio is already
    `under_review` (ADR-0039 Context)."""
    portfolio_id = _active_portfolio_id()
    generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    assert assemble_portfolio(portfolio_id).status == "under_review"
    second = generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-2",
        confidence=Decimal("0.6"),
        recommendation_type="y",
        priority=2,
        created_at=_NOW,
    )
    assert second.status == "generated"


def test_generate_recommendation_accepted_when_portfolio_approved() -> None:
    """A recommendation is legal while the portfolio is already
    `approved` (ADR-0039 Context)."""
    portfolio_id = _active_portfolio_id()
    first = generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    review_recommendation(recommendation_id=first.recommendation_id, at=_NOW)
    accept_recommendation(
        recommendation_id=first.recommendation_id, at=_NOW, accepted_by="reviewer"
    )
    assert assemble_portfolio(portfolio_id).status == "approved"
    second = generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-2",
        confidence=Decimal("0.6"),
        recommendation_type="y",
        priority=2,
        created_at=_NOW,
    )
    assert second.status == "generated"


def test_generate_recommendation_first_firing_advances_portfolio_to_under_review() -> (
    None
):
    portfolio_id = _active_portfolio_id()
    generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    assert assemble_portfolio(portfolio_id).status == "under_review"


def test_generate_recommendation_second_firing_does_not_regress_portfolio_status() -> (
    None
):
    portfolio_id = _active_portfolio_id()
    generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    first = assemble_portfolio(portfolio_id).status
    generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-2",
        confidence=Decimal("0.6"),
        recommendation_type="y",
        priority=2,
        created_at=_NOW,
    )
    assert assemble_portfolio(portfolio_id).status == first == "under_review"
