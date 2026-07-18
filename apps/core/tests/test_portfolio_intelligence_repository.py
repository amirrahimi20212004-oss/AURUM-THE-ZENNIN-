"""`portfolio_intelligence.repository` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio_intelligence.events import record_event
from aurum_core.portfolio_intelligence.repository import (
    DuplicatePortfolioError,
    DuplicatePositionError,
    DuplicateRecommendationError,
    assemble_portfolio,
    assemble_position,
    assemble_recommendation,
    insert_portfolio,
    insert_position,
    insert_recommendation,
    list_active_portfolios,
    list_archived_portfolios,
    list_by_status,
    list_outstanding_reviews,
    list_portfolios,
    list_positions_by_portfolio,
    list_recommendations_by_alpha_candidate,
    list_recommendations_by_portfolio,
    list_recommendations_by_status,
    list_recommendations_by_strategy,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"pi-repo-test-{uuid4().hex[:12]}"


def test_insert_portfolio_creates_row_with_no_events_yet() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id,
        name="test portfolio",
        base_currency="USD",
        created_at=_NOW,
        notes="test note",
    )
    portfolio = assemble_portfolio(portfolio_id)
    assert portfolio.status == "created"
    assert portfolio.name == "test portfolio"
    assert portfolio.base_currency == "USD"
    assert portfolio.notes == "test note"


def test_insert_portfolio_rejects_duplicate_id() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    with pytest.raises(DuplicatePortfolioError):
        insert_portfolio(
            portfolio_id=portfolio_id, name="b", base_currency="EUR", created_at=_NOW
        )


def test_insert_portfolio_rejects_blank_name() -> None:
    with pytest.raises(ValueError, match="name"):
        insert_portfolio(
            portfolio_id=_id(), name="  ", base_currency="USD", created_at=_NOW
        )


def test_insert_portfolio_rejects_blank_base_currency() -> None:
    with pytest.raises(ValueError, match="base_currency"):
        insert_portfolio(
            portfolio_id=_id(), name="a", base_currency=" ", created_at=_NOW
        )


def test_insert_portfolio_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_portfolio(
            portfolio_id=_id(),
            name="a",
            base_currency="USD",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_portfolio_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_portfolio(_id())


def test_portfolio_status_resolves_from_latest_event() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    assert assemble_portfolio(portfolio_id).status == "created"

    record_event(
        portfolio_id=portfolio_id, kind="ACTIVATED", payload={}, recorded_at=_NOW
    )
    assert assemble_portfolio(portfolio_id).status == "active"

    record_event(
        portfolio_id=portfolio_id,
        kind="GENERATED",
        payload={"recommendation_id": "rec-1"},
        recorded_at=_NOW,
    )
    assert assemble_portfolio(portfolio_id).status == "under_review"

    record_event(
        portfolio_id=portfolio_id,
        kind="ACCEPTED",
        payload={"recommendation_id": "rec-1", "accepted_by": "reviewer"},
        recorded_at=_NOW,
    )
    assert assemble_portfolio(portfolio_id).status == "approved"

    record_event(
        portfolio_id=portfolio_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_portfolio(portfolio_id).status == "archived"


def test_portfolio_generated_before_active_does_not_advance_status() -> None:
    """`GENERATED` only bumps `active` -> `under_review`; firing before
    activation (a raw event, not reachable via the public API) leaves
    status at `created`."""
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    record_event(
        portfolio_id=portfolio_id,
        kind="GENERATED",
        payload={"recommendation_id": "rec-1"},
        recorded_at=_NOW,
    )
    assert assemble_portfolio(portfolio_id).status == "created"


def test_portfolio_accepted_before_under_review_does_not_advance_status() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    record_event(
        portfolio_id=portfolio_id, kind="ACTIVATED", payload={}, recorded_at=_NOW
    )
    record_event(
        portfolio_id=portfolio_id,
        kind="ACCEPTED",
        payload={"recommendation_id": "rec-1", "accepted_by": "reviewer"},
        recorded_at=_NOW,
    )
    assert assemble_portfolio(portfolio_id).status == "active"


def test_list_by_status_filters() -> None:
    marker = f"status-marker-{uuid4().hex[:8]}"
    created_id = _id()
    insert_portfolio(
        portfolio_id=created_id, name="a", base_currency=marker, created_at=_NOW
    )
    active_id = _id()
    insert_portfolio(
        portfolio_id=active_id, name="a", base_currency=marker, created_at=_NOW
    )
    record_event(portfolio_id=active_id, kind="ACTIVATED", payload={}, recorded_at=_NOW)

    created_only = [p for p in list_by_status("created") if p.base_currency == marker]
    assert [p.portfolio_id for p in created_only] == [created_id]

    active_only = [p for p in list_by_status("active") if p.base_currency == marker]
    assert [p.portfolio_id for p in active_only] == [active_id]


def test_list_active_portfolios_filters() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    record_event(
        portfolio_id=portfolio_id, kind="ACTIVATED", payload={}, recorded_at=_NOW
    )
    assert portfolio_id in {p.portfolio_id for p in list_active_portfolios()}


def test_list_archived_portfolios_filters() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    record_event(
        portfolio_id=portfolio_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert portfolio_id in {p.portfolio_id for p in list_archived_portfolios()}


def test_list_portfolios_with_no_filters_includes_created_portfolio() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    assert portfolio_id in {p.portfolio_id for p in list_portfolios()}


def test_insert_position_creates_row() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    position_id = _id()
    insert_position(
        position_id=position_id,
        portfolio_id=portfolio_id,
        asset_symbol="XAUUSD",
        position_direction="long",
        allocation_percentage=Decimal("5.0"),
        created_at=_NOW,
    )
    position = assemble_position(position_id)
    assert position.portfolio_id == portfolio_id
    assert position.asset_symbol == "XAUUSD"
    assert position.position_direction == "long"
    assert position.allocation_percentage == Decimal("5.0")
    assert position.status == "active"


def test_insert_position_rejects_duplicate_id() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    position_id = _id()
    insert_position(
        position_id=position_id,
        portfolio_id=portfolio_id,
        asset_symbol="XAUUSD",
        position_direction="long",
        allocation_percentage=Decimal("5.0"),
        created_at=_NOW,
    )
    with pytest.raises(DuplicatePositionError):
        insert_position(
            position_id=position_id,
            portfolio_id=portfolio_id,
            asset_symbol="EURUSD",
            position_direction="short",
            allocation_percentage=Decimal("2.0"),
            created_at=_NOW,
        )


def test_insert_position_rejects_blank_asset_symbol() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    with pytest.raises(ValueError, match="asset_symbol"):
        insert_position(
            position_id=_id(),
            portfolio_id=portfolio_id,
            asset_symbol=" ",
            position_direction="long",
            allocation_percentage=Decimal("5.0"),
            created_at=_NOW,
        )


def test_assemble_position_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_position(_id())


def test_position_status_resolves_from_parent_portfolio_event_log() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    position_id = _id()
    insert_position(
        position_id=position_id,
        portfolio_id=portfolio_id,
        asset_symbol="XAUUSD",
        position_direction="long",
        allocation_percentage=Decimal("5.0"),
        created_at=_NOW,
    )
    assert assemble_position(position_id).status == "active"

    record_event(
        portfolio_id=portfolio_id,
        kind="POSITION_REMOVED",
        payload={"position_id": position_id},
        recorded_at=_NOW,
    )
    assert assemble_position(position_id).status == "removed"


def test_position_events_scoped_to_correct_position_id() -> None:
    """A `POSITION_REMOVED` event for one position must not affect a
    sibling position's own derived status."""
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    position_a = _id()
    insert_position(
        position_id=position_a,
        portfolio_id=portfolio_id,
        asset_symbol="A",
        position_direction="long",
        allocation_percentage=Decimal("1.0"),
        created_at=_NOW,
    )
    position_b = _id()
    insert_position(
        position_id=position_b,
        portfolio_id=portfolio_id,
        asset_symbol="B",
        position_direction="short",
        allocation_percentage=Decimal("2.0"),
        created_at=_NOW,
    )
    record_event(
        portfolio_id=portfolio_id,
        kind="POSITION_REMOVED",
        payload={"position_id": position_a},
        recorded_at=_NOW,
    )
    assert assemble_position(position_a).status == "removed"
    assert assemble_position(position_b).status == "active"


def test_list_positions_by_portfolio_filters() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    position_id = _id()
    insert_position(
        position_id=position_id,
        portfolio_id=portfolio_id,
        asset_symbol="XAUUSD",
        position_direction="long",
        allocation_percentage=Decimal("5.0"),
        created_at=_NOW,
    )
    found = list_positions_by_portfolio(portfolio_id)
    assert [p.position_id for p in found] == [position_id]


def test_insert_recommendation_creates_row() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.8"),
        recommendation_type="increase_allocation",
        priority=1,
        created_at=_NOW,
    )
    recommendation = assemble_recommendation(recommendation_id)
    assert recommendation.portfolio_id == portfolio_id
    assert recommendation.alpha_candidate_id == "alpha-1"
    assert recommendation.strategy_id is None
    assert recommendation.confidence == Decimal("0.8")
    assert recommendation.recommendation_type == "increase_allocation"
    assert recommendation.priority == 1
    assert recommendation.status == "generated"


def test_insert_recommendation_rejects_duplicate_id() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    with pytest.raises(DuplicateRecommendationError):
        insert_recommendation(
            recommendation_id=recommendation_id,
            portfolio_id=portfolio_id,
            strategy_id="strat-1",
            confidence=Decimal("0.6"),
            recommendation_type="y",
            priority=2,
            created_at=_NOW,
        )


def test_insert_recommendation_rejects_blank_recommendation_type() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    with pytest.raises(ValueError, match="recommendation_type"):
        insert_recommendation(
            recommendation_id=_id(),
            portfolio_id=portfolio_id,
            alpha_candidate_id="alpha-1",
            confidence=Decimal("0.5"),
            recommendation_type=" ",
            priority=1,
            created_at=_NOW,
        )


def test_assemble_recommendation_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_recommendation(_id())


def test_recommendation_status_resolves_from_parent_portfolio_event_log() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "generated"

    record_event(
        portfolio_id=portfolio_id,
        kind="REVIEWED",
        payload={"recommendation_id": recommendation_id},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "reviewed"

    record_event(
        portfolio_id=portfolio_id,
        kind="ACCEPTED",
        payload={"recommendation_id": recommendation_id, "accepted_by": "reviewer"},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "accepted"


def test_recommendation_rejected_status_resolves() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    record_event(
        portfolio_id=portfolio_id,
        kind="REVIEWED",
        payload={"recommendation_id": recommendation_id},
        recorded_at=_NOW,
    )
    record_event(
        portfolio_id=portfolio_id,
        kind="REJECTED",
        payload={"recommendation_id": recommendation_id, "reason": "no"},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "rejected"


def test_recommendation_events_scoped_to_correct_recommendation_id() -> None:
    """A `REVIEWED` event for one recommendation must not affect a
    sibling recommendation's own derived status."""
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    rec_a = _id()
    insert_recommendation(
        recommendation_id=rec_a,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    rec_b = _id()
    insert_recommendation(
        recommendation_id=rec_b,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-2",
        confidence=Decimal("0.6"),
        recommendation_type="y",
        priority=2,
        created_at=_NOW,
    )
    record_event(
        portfolio_id=portfolio_id,
        kind="REVIEWED",
        payload={"recommendation_id": rec_a},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(rec_a).status == "reviewed"
    assert assemble_recommendation(rec_b).status == "generated"


def test_recommendation_swept_to_archived_by_portfolio_archival() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    record_event(
        portfolio_id=portfolio_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_recommendation(recommendation_id).status == "archived"


def test_list_recommendations_by_portfolio_filters() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    found = list_recommendations_by_portfolio(portfolio_id)
    assert [r.recommendation_id for r in found] == [recommendation_id]


def test_list_recommendations_by_status_filters() -> None:
    marker = f"status-marker-{uuid4().hex[:8]}"
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type=marker,
        priority=1,
        created_at=_NOW,
    )
    found = [
        r
        for r in list_recommendations_by_status("generated")
        if r.recommendation_type == marker
    ]
    assert [r.recommendation_id for r in found] == [recommendation_id]


def test_list_recommendations_by_strategy_filters() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    strategy_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        strategy_id=strategy_id,
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    found = list_recommendations_by_strategy(strategy_id)
    assert [r.recommendation_id for r in found] == [recommendation_id]


def test_list_recommendations_by_alpha_candidate_filters() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    alpha_candidate_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id=alpha_candidate_id,
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    found = list_recommendations_by_alpha_candidate(alpha_candidate_id)
    assert [r.recommendation_id for r in found] == [recommendation_id]


def test_list_outstanding_reviews_reflects_recommendation_progress() -> None:
    portfolio_id = _id()
    insert_portfolio(
        portfolio_id=portfolio_id, name="a", base_currency="USD", created_at=_NOW
    )
    recommendation_id = _id()
    insert_recommendation(
        recommendation_id=recommendation_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id="alpha-1",
        confidence=Decimal("0.5"),
        recommendation_type="x",
        priority=1,
        created_at=_NOW,
    )
    assert recommendation_id in {
        r.recommendation_id for r in list_outstanding_reviews()
    }

    record_event(
        portfolio_id=portfolio_id,
        kind="REVIEWED",
        payload={"recommendation_id": recommendation_id},
        recorded_at=_NOW,
    )
    assert recommendation_id not in {
        r.recommendation_id for r in list_outstanding_reviews()
    }
