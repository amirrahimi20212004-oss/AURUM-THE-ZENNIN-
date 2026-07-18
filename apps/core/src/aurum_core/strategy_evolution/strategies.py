"""The one-shot creation entry point (`docs/52` §5.2): `create_strategy`
reaches only the first status (`candidate`) -- every subsequent
transition lives in `revisions.py`/`monitoring.py`, mirroring every
prior module's identical "create reaches the first status only" split.
Always registers -- there is no gate here. `source_hypothesis`/
`source_relationship`/`experiment_id` are opaque, caller-supplied
strings, never dereferenced -- `parent_strategy_id`, by contrast, is
validated to exist within this same schema (ADR-0036 Context).
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.strategy_evolution import events, repository


def create_strategy(
    *,
    name: str,
    version: str,
    created_at: datetime,
    parent_strategy_id: str | None = None,
    source_hypothesis: str | None = None,
    source_relationship: str | None = None,
    experiment_id: str | None = None,
    strategy_id: str | None = None,
    notes: str | None = None,
) -> repository.Strategy:
    """`docs/52` §5.2. Always registers -- no significance gate exists
    this milestone, mirroring every prior module's own `create_*`
    entry point."""
    if (
        parent_strategy_id is not None
        and repository.get_strategy_row(parent_strategy_id) is None
    ):
        raise LookupError(f"no strategy {parent_strategy_id!r}")

    resolved_id = strategy_id or new_id()
    repository.insert_strategy(
        strategy_id=resolved_id,
        name=name,
        version=version,
        created_at=created_at,
        parent_strategy_id=parent_strategy_id,
        source_hypothesis=source_hypothesis,
        source_relationship=source_relationship,
        experiment_id=experiment_id,
        notes=notes,
    )
    events.record_event(
        strategy_id=resolved_id,
        kind="CREATED",
        payload={"name": name, "version": version},
        recorded_at=created_at,
    )
    return repository.assemble_strategy(resolved_id)
