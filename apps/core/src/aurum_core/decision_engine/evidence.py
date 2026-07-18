"""Evidence attachment (`docs/56` §5.2): `attach_evidence` validates
`decision_id` exists -- the one same-module reference this entity has
-- and is legal for any decision status except `created` (evaluation
must have begun) and `archived` (closed to new activity) -- the
instruction's own Repositories ordering places "Begin evaluation"
before "Attach evidence" (ADR-0040 Context).
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.decision_engine import events, repository
from aurum_core.decision_engine.lifecycle import LifecycleError

_INELIGIBLE_DECISION_STATUSES = frozenset({"created", "archived"})


def attach_evidence(
    *,
    decision_id: str,
    source_module: str,
    source_reference: str,
    evidence_type: str,
    weight: Decimal,
    created_at: datetime,
    evidence_id: str | None = None,
) -> repository.DecisionEvidence:
    """`docs/56` §5.2. Legal unless the decision is still `created` or
    already `archived`."""
    decision = repository.get_decision_row(decision_id)
    if decision is None:
        raise LookupError(f"no decision {decision_id!r}")
    current = repository.assemble_decision(decision_id)
    if current.status in _INELIGIBLE_DECISION_STATUSES:
        raise LifecycleError(
            "attach_evidence requires an in-progress decision, got "
            f"{current.status!r}"
        )

    resolved_id = evidence_id or new_id()
    repository.insert_evidence(
        evidence_id=resolved_id,
        decision_id=decision_id,
        source_module=source_module,
        source_reference=source_reference,
        evidence_type=evidence_type,
        weight=weight,
        created_at=created_at,
    )
    events.record_event(
        decision_id=decision_id,
        kind="EVIDENCE_ATTACHED",
        payload={"evidence_id": resolved_id},
        recorded_at=created_at,
    )
    return repository.assemble_evidence(resolved_id)
