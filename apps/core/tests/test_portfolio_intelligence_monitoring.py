"""`portfolio_intelligence.monitoring` tests. Requires a real Postgres
with migrations applied.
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
    reject_recommendation,
    review_recommendation,
    summarize_monitoring,
)
from aurum_core.portfolio_intelligence.portfolios import create_portfolio
from aurum_core.portfolio_intelligence.positions import add_position
from aurum_core.portfolio_intelligence.recommendations import generate_recommendation
from aurum_core.portfolio_intelligence.repository import (
    Portfolio,
    PortfolioRecommendation,
    assemble_portfolio,
    assemble_position,
    assemble_recommendation,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"pi-mon-test-{uuid4().hex[:12]}"


def _create() -> Portfolio:
    return create_portfolio(
        name="test", base_currency="USD", created_at=_NOW, portfolio_id=_id()
    )


def _create_active() -> Portfolio:
    portfolio = _create()
    return activate_portfolio(portfolio_id=portfolio.portfolio_id, at=_NOW)


def _generate(portfolio_id: str) -> PortfolioRecommendation:
    return generate_recommendation(
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )


def _reviewed(portfolio_id: str) -> PortfolioRecommendation:
    recommendation = _generate(portfolio_id)
    return review_recommendation(
        recommendation_id=recommendation.recommendation_id, at=_NOW
    )


def test_activate_requires_created_status() -> None:
    portfolio = _create_active()  # already "active"
    with pytest.raises(LifecycleError):
        activate_portfolio(portfolio_id=portfolio.portfolio_id, at=_NOW)


def test_activate_success() -> None:
    portfolio = _create()
    updated = activate_portfolio(portfolio_id=portfolio.portfolio_id, at=_NOW)
    assert updated.status == "active"


def test_archive_legal_from_every_non_terminal_status() -> None:
    created = _create()
    updated = archive_portfolio(
        portfolio_id=created.portfolio_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    active = _create_active()
    updated = archive_portfolio(
        portfolio_id=active.portfolio_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    under_review_portfolio = _create_active()
    _generate(under_review_portfolio.portfolio_id)
    updated = archive_portfolio(
        portfolio_id=under_review_portfolio.portfolio_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    approved_portfolio = _create_active()
    recommendation = _reviewed(approved_portfolio.portfolio_id)
    accept_recommendation(
        recommendation_id=recommendation.recommendation_id,
        at=_NOW,
        accepted_by="reviewer",
    )
    updated = archive_portfolio(
        portfolio_id=approved_portfolio.portfolio_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"


def test_archive_raises_when_already_archived() -> None:
    portfolio = _create()
    archive_portfolio(portfolio_id=portfolio.portfolio_id, at=_NOW, reason="first")
    with pytest.raises(LifecycleError):
        archive_portfolio(portfolio_id=portfolio.portfolio_id, at=_NOW, reason="second")


def test_archive_rejects_blank_reason() -> None:
    portfolio = _create()
    with pytest.raises(ValueError, match="reason"):
        archive_portfolio(portfolio_id=portfolio.portfolio_id, at=_NOW, reason="  ")


def test_archive_sweeps_every_recommendation_to_archived() -> None:
    portfolio = _create_active()
    generated = _generate(portfolio.portfolio_id)
    reviewed = _reviewed(portfolio.portfolio_id)
    accepted = _reviewed(portfolio.portfolio_id)
    accept_recommendation(
        recommendation_id=accepted.recommendation_id, at=_NOW, accepted_by="reviewer"
    )
    rejected = _reviewed(portfolio.portfolio_id)
    reject_recommendation(
        recommendation_id=rejected.recommendation_id, at=_NOW, reason="no"
    )

    archive_portfolio(portfolio_id=portfolio.portfolio_id, at=_NOW, reason="done")

    assert assemble_recommendation(generated.recommendation_id).status == "archived"
    assert assemble_recommendation(reviewed.recommendation_id).status == "archived"
    assert assemble_recommendation(accepted.recommendation_id).status == "archived"
    assert assemble_recommendation(rejected.recommendation_id).status == "archived"


def test_archive_does_not_sweep_positions() -> None:
    """Disclosed asymmetry with recommendations -- positions remain
    historical facts, unaffected by portfolio archival (ADR-0039
    Context/Consequences item 3)."""
    portfolio = _create_active()
    position = add_position(
        portfolio_id=portfolio.portfolio_id,
        asset_symbol="XAUUSD",
        position_direction="long",
        allocation_percentage=Decimal("5.0"),
        created_at=_NOW,
    )
    archive_portfolio(portfolio_id=portfolio.portfolio_id, at=_NOW, reason="done")
    assert assemble_position(position.position_id).status == "active"


def test_review_requires_generated_status() -> None:
    portfolio = _create_active()
    recommendation = _reviewed(portfolio.portfolio_id)  # already "reviewed"
    with pytest.raises(LifecycleError):
        review_recommendation(
            recommendation_id=recommendation.recommendation_id, at=_NOW
        )


def test_review_success() -> None:
    portfolio = _create_active()
    recommendation = _generate(portfolio.portfolio_id)
    updated = review_recommendation(
        recommendation_id=recommendation.recommendation_id, at=_NOW
    )
    assert updated.status == "reviewed"


def test_accept_requires_reviewed_status() -> None:
    portfolio = _create_active()
    recommendation = _generate(portfolio.portfolio_id)  # still "generated"
    with pytest.raises(LifecycleError):
        accept_recommendation(
            recommendation_id=recommendation.recommendation_id,
            at=_NOW,
            accepted_by="reviewer",
        )


def test_accept_success() -> None:
    portfolio = _create_active()
    recommendation = _reviewed(portfolio.portfolio_id)
    updated = accept_recommendation(
        recommendation_id=recommendation.recommendation_id,
        at=_NOW,
        accepted_by="reviewer",
    )
    assert updated.status == "accepted"


def test_accept_rejects_blank_accepted_by() -> None:
    portfolio = _create_active()
    recommendation = _reviewed(portfolio.portfolio_id)
    with pytest.raises(ValueError, match="accepted_by"):
        accept_recommendation(
            recommendation_id=recommendation.recommendation_id, at=_NOW, accepted_by=" "
        )


def test_accept_advances_portfolio_to_approved() -> None:
    portfolio = _create_active()
    recommendation = _reviewed(portfolio.portfolio_id)
    accept_recommendation(
        recommendation_id=recommendation.recommendation_id,
        at=_NOW,
        accepted_by="reviewer",
    )
    assert assemble_portfolio(portfolio.portfolio_id).status == "approved"


def test_reject_requires_reviewed_status() -> None:
    portfolio = _create_active()
    recommendation = _generate(portfolio.portfolio_id)  # still "generated"
    with pytest.raises(LifecycleError):
        reject_recommendation(
            recommendation_id=recommendation.recommendation_id, at=_NOW, reason="no"
        )


def test_reject_success() -> None:
    portfolio = _create_active()
    recommendation = _reviewed(portfolio.portfolio_id)
    updated = reject_recommendation(
        recommendation_id=recommendation.recommendation_id, at=_NOW, reason="no"
    )
    assert updated.status == "rejected"


def test_reject_rejects_blank_reason() -> None:
    portfolio = _create_active()
    recommendation = _reviewed(portfolio.portfolio_id)
    with pytest.raises(ValueError, match="reason"):
        reject_recommendation(
            recommendation_id=recommendation.recommendation_id, at=_NOW, reason=" "
        )


def test_reject_does_not_advance_portfolio() -> None:
    portfolio = _create_active()
    recommendation = _reviewed(portfolio.portfolio_id)
    reject_recommendation(
        recommendation_id=recommendation.recommendation_id, at=_NOW, reason="no"
    )
    assert assemble_portfolio(portfolio.portfolio_id).status == "under_review"


def test_summarize_monitoring_reflects_current_state() -> None:
    portfolio = _create_active()
    add_position(
        portfolio_id=portfolio.portfolio_id,
        asset_symbol="XAUUSD",
        position_direction="long",
        allocation_percentage=Decimal("5.0"),
        created_at=_NOW,
    )
    _generate(portfolio.portfolio_id)
    snapshot = summarize_monitoring(portfolio.portfolio_id)
    assert snapshot.status == "under_review"
    assert snapshot.position_count == 1
    assert snapshot.recommendation_count == 1
