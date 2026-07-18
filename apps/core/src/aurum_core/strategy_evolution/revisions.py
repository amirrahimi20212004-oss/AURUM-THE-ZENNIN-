"""Revision recording (`docs/52` §5.2): `create_revision` computes its
own `revision_number` -- never caller-supplied, mirroring
`research.experiments.create_experiment`'s own disclosed precedent for
`trial_number` (ADR-0036 Context). A strategy's *first* recorded
revision advances its status `candidate` -> `draft`; every subsequent
revision is bookkeeping-only -- the same conditional-effect discipline
`lifecycle.py`/`repository.assemble_strategy` document (ADR-0036
Context). Legal any time before `archived`.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.strategy_evolution import events, repository
from aurum_core.strategy_evolution.lifecycle import LifecycleError


def create_revision(
    *,
    strategy_id: str,
    reason: str,
    at: datetime,
    parameter_reference: str | None = None,
    dataset_reference: str | None = None,
    revision_id: str | None = None,
) -> repository.StrategyRevision:
    """`docs/52` §5.2. `revision_number` is always
    `len(existing revisions) + 1` -- never a caller-supplied count."""
    current = repository.assemble_strategy(strategy_id)
    if current.status == "archived":
        raise LifecycleError(f"cannot revise an archived strategy {strategy_id!r}")

    existing = repository.list_revisions_by_strategy(strategy_id)
    revision_number = len(existing) + 1
    resolved_id = revision_id or new_id()

    repository.insert_revision(
        revision_id=resolved_id,
        strategy_id=strategy_id,
        revision_number=revision_number,
        reason=reason,
        parameter_reference=parameter_reference,
        dataset_reference=dataset_reference,
        created_at=at,
    )
    events.record_event(
        strategy_id=strategy_id,
        kind="REVISED",
        payload={
            "revision_id": resolved_id,
            "revision_number": revision_number,
            "reason": reason,
        },
        recorded_at=at,
    )
    return repository.assemble_revision(resolved_id)
