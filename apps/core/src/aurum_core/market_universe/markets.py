"""The one-shot market registration entry point (`docs/50` §5.2):
`register_market` reaches the only Market state this milestone provides
-- there is no further transition operation (ADR-0034 Consequences item
5). Always registers when the caller-supplied fields are syntactically
valid -- there is no gate here.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.market_universe import events, repository
from aurum_core.market_universe.lifecycle import MarketStatus


def register_market(
    *,
    symbol: str,
    name: str,
    asset_class: str,
    exchange: str,
    currency: str,
    country: str,
    created_at: datetime,
    sector: str | None = None,
    industry: str | None = None,
    status: MarketStatus = "active",
    market_id: str | None = None,
) -> repository.Market:
    """`docs/50` §5.2. `asset_class`/`exchange`/`currency`/`country` are
    opaque, caller-supplied strings -- never validated against a closed
    vocabulary (ADR-0034 Context)."""
    resolved_id = market_id or new_id()
    normalized_symbol = repository.insert_market(
        market_id=resolved_id,
        symbol=symbol,
        name=name,
        asset_class=asset_class,
        exchange=exchange,
        currency=currency,
        country=country,
        created_at=created_at,
        sector=sector,
        industry=industry,
    )
    events.record_market_event(
        market_id=resolved_id,
        kind="REGISTERED",
        payload={
            "symbol": normalized_symbol,
            "name": name,
            "asset_class": asset_class,
            "status": status,
        },
        recorded_at=created_at,
    )
    return repository.assemble_market(resolved_id)
