"""`register_edge` -- the sole creation entry point this milestone's
own Repositories list names ("Register Edge," `docs/62` §5.2,
ADR-0046). Reaches only `candidate` -- every later status is reached
exclusively through `evidence.add_edge_evidence`/`health
.record_health_evaluation`/`monitoring.retire_edge`.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.research.edge_lifecycle import events, repository


def register_edge(
    *,
    edge_type: str,
    at: datetime,
    regime_context: str | None = None,
    edge_id: str | None = None,
) -> repository.Edge:
    """`docs/62` §5.2. Creates a new `Edge` in status `candidate` and
    fires `EdgeRegistered`."""
    resolved_edge_id = edge_id or new_id()
    repository.insert_edge(
        edge_id=resolved_edge_id,
        edge_type=edge_type,
        regime_context=regime_context,
        created_at=at,
    )
    events.record_event(
        edge_id=resolved_edge_id,
        kind="EdgeRegistered",
        payload={"edge_type": edge_type},
        recorded_at=at,
    )
    return repository.assemble_edge(resolved_edge_id)
