"""`research.opportunity_ranking.opportunities.register_opportunity`
tests. Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle import register_edge
from aurum_core.research.opportunity_ranking.lifecycle import OpportunityRankingError
from aurum_core.research.opportunity_ranking.opportunities import register_opportunity
from aurum_core.research.opportunity_ranking.repository import (
    DuplicateOpportunityError,
    list_opportunity_lifecycle_events,
)

_NOW = datetime.now(UTC)


def _id(prefix: str = "opp-orank-opps-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_edge(*, regime_context: str | None = None) -> str:
    edge_id = _id("edge")
    register_edge(
        edge_id=edge_id, edge_type="correlation", at=_NOW, regime_context=regime_context
    )
    return edge_id


def test_register_opportunity_creates_row_in_pending_status() -> None:
    edge_id = _new_edge()
    opportunity_id = _id()
    opportunity = register_opportunity(
        opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW
    )
    assert opportunity.opportunity_id == opportunity_id
    assert opportunity.status == "pending"
    assert opportunity.edge_id == edge_id
    assert opportunity.created_at == _NOW


def test_register_opportunity_denormalizes_regime_context_from_edge_by_default() -> (
    None
):
    edge_id = _new_edge(regime_context="trending")
    opportunity = register_opportunity(edge_id=edge_id, at=_NOW)
    assert opportunity.regime_context == "trending"


def test_register_opportunity_accepts_explicit_regime_context_override() -> None:
    edge_id = _new_edge(regime_context="trending")
    opportunity = register_opportunity(
        edge_id=edge_id, at=_NOW, regime_context="range_bound"
    )
    assert opportunity.regime_context == "range_bound"


def test_register_opportunity_regime_context_none_when_edge_has_none() -> None:
    edge_id = _new_edge(regime_context=None)
    opportunity = register_opportunity(edge_id=edge_id, at=_NOW)
    assert opportunity.regime_context is None


def test_register_opportunity_generates_id_when_none_supplied() -> None:
    edge_id = _new_edge()
    opportunity = register_opportunity(edge_id=edge_id, at=_NOW)
    assert opportunity.opportunity_id
    assert opportunity.status == "pending"


def test_register_opportunity_fires_opportunity_created_event() -> None:
    edge_id = _new_edge()
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    history = list_opportunity_lifecycle_events(opportunity_id)
    assert len(history) == 1
    assert history[0].kind == "OpportunityCreated"
    assert history[0].payload == {"edge_id": edge_id}
    assert history[0].recorded_at == _NOW


def test_register_opportunity_rejects_duplicate_opportunity_id() -> None:
    edge_id = _new_edge()
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    with pytest.raises(DuplicateOpportunityError):
        register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)


def test_register_opportunity_raises_lookup_error_for_unknown_edge() -> None:
    with pytest.raises(LookupError):
        register_opportunity(edge_id=_id("unknown-edge"), at=_NOW)


def test_register_opportunity_rejects_retired_edge() -> None:
    from aurum_core.research.edge_lifecycle import retire_edge

    edge_id = _new_edge()
    retire_edge(edge_id=edge_id, at=_NOW, reason="no longer holds")
    with pytest.raises(OpportunityRankingError):
        register_opportunity(edge_id=edge_id, at=_NOW)


def test_register_opportunity_allows_multiple_opportunities_for_same_edge() -> None:
    edge_id = _new_edge()
    first = register_opportunity(edge_id=edge_id, at=_NOW)
    second = register_opportunity(edge_id=edge_id, at=_NOW)
    assert first.opportunity_id != second.opportunity_id
    assert first.edge_id == second.edge_id == edge_id


def test_register_opportunity_two_opportunities_are_independent() -> None:
    first_edge = _new_edge()
    second_edge = _new_edge()
    first = register_opportunity(edge_id=first_edge, at=_NOW)
    second = register_opportunity(edge_id=second_edge, at=_NOW)
    assert first.opportunity_id != second.opportunity_id
    assert first.edge_id != second.edge_id


def test_register_opportunity_accepts_explicit_id() -> None:
    edge_id = _new_edge()
    opportunity_id = _id("explicit")
    opportunity = register_opportunity(
        opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW
    )
    assert opportunity.opportunity_id == opportunity_id


def test_register_opportunity_created_at_matches_supplied_at() -> None:
    edge_id = _new_edge()
    at = _NOW.replace(microsecond=123000)
    opportunity = register_opportunity(edge_id=edge_id, at=at)
    assert opportunity.created_at == at


def test_register_opportunity_regime_context_override_accepts_blank_rejection() -> None:
    edge_id = _new_edge(regime_context="trending")
    with pytest.raises(ValueError, match="regime_context"):
        register_opportunity(edge_id=edge_id, at=_NOW, regime_context=" ")
