"""Position add/remove (`docs/55` §5.2/§5.3): `add_position` validates
`portfolio_id` exists -- the one same-module reference this entity has
-- and is legal for any non-archived portfolio status (a portfolio
under review or already approved may still gain new positions;
positions are never gated on the recommendation-review workflow).
`remove_position` requires the position's own derived status to be
`active` (`docs/55` §5.1 Position lifecycle)."""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.portfolio_intelligence import events, repository
from aurum_core.portfolio_intelligence.classification import is_valid_position_direction
from aurum_core.portfolio_intelligence.lifecycle import (
    LifecycleError,
    assert_legal_position_transition,
)


def add_position(
    *,
    portfolio_id: str,
    asset_symbol: str,
    position_direction: str,
    allocation_percentage: Decimal,
    created_at: datetime,
    position_id: str | None = None,
) -> repository.PortfolioPosition:
    """`docs/55` §5.2. Validates `portfolio_id` exists and
    `position_direction` is one of `long`/`short`; legal unless the
    portfolio has already been archived."""
    if not is_valid_position_direction(position_direction):
        raise ValueError(f"unknown position_direction {position_direction!r}")
    portfolio = repository.get_portfolio_row(portfolio_id)
    if portfolio is None:
        raise LookupError(f"no portfolio {portfolio_id!r}")
    current = repository.assemble_portfolio(portfolio_id)
    if current.status == "archived":
        raise LifecycleError(
            f"add_position requires a non-archived portfolio, got {current.status!r}"
        )

    resolved_id = position_id or new_id()
    repository.insert_position(
        position_id=resolved_id,
        portfolio_id=portfolio_id,
        asset_symbol=asset_symbol,
        position_direction=position_direction,
        allocation_percentage=allocation_percentage,
        created_at=created_at,
    )
    events.record_event(
        portfolio_id=portfolio_id,
        kind="POSITION_ADDED",
        payload={"position_id": resolved_id, "asset_symbol": asset_symbol},
        recorded_at=created_at,
    )
    return repository.assemble_position(resolved_id)


def remove_position(*, position_id: str, at: datetime) -> repository.PortfolioPosition:
    """`docs/55` §5.1: Position `active` -> `removed`."""
    current = repository.assemble_position(position_id)
    assert_legal_position_transition(current.status, "removed")
    events.record_event(
        portfolio_id=current.portfolio_id,
        kind="POSITION_REMOVED",
        payload={"position_id": position_id},
        recorded_at=at,
    )
    return repository.assemble_position(position_id)
