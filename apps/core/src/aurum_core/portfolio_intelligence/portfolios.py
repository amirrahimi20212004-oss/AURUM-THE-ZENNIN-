"""The one-shot creation entry point (`docs/55` §5.2): `create_portfolio`
reaches only the first status (`created`) -- every subsequent
transition lives in `monitoring.py`/`recommendations.py`, mirroring
every prior module's identical "create reaches the first status only"
split. Always registers -- there is no gate here.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.portfolio_intelligence import events, repository


def create_portfolio(
    *,
    name: str,
    base_currency: str,
    created_at: datetime,
    portfolio_id: str | None = None,
    notes: str | None = None,
) -> repository.Portfolio:
    """`docs/55` §5.2. Always registers -- no significance gate exists
    this milestone, mirroring every prior module's own `create_*` entry
    point."""
    resolved_id = portfolio_id or new_id()
    repository.insert_portfolio(
        portfolio_id=resolved_id,
        name=name,
        base_currency=base_currency,
        created_at=created_at,
        notes=notes,
    )
    events.record_event(
        portfolio_id=resolved_id,
        kind="CREATED",
        payload={"name": name, "base_currency": base_currency},
        recorded_at=created_at,
    )
    return repository.assemble_portfolio(resolved_id)
