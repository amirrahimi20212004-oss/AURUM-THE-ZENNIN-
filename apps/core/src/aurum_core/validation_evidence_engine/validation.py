"""The one-shot creation entry point (`docs/47` §5.2): `create_validation`
reaches only the **first** status (`pending`) -- every subsequent
transition lives in `monitoring.py`, mirroring `relationship_discovery.
discovery`(candidate only)/`hypothesis_engine.hypotheses`(proposed
only)'s identical split. Always registers -- there is no gate here;
the only real pass/fail decision this module makes is evidence
grading against already-computed scores, never a decision about
whether to run a validation at all (ADR-0031 Consequences item 2).
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.validation_evidence_engine import events, repository
from aurum_core.validation_evidence_engine.lifecycle import ValidationType


def create_validation(
    *,
    related_hypothesis_id: str,
    validation_type: ValidationType,
    created_at: datetime,
    validation_id: str | None = None,
    notes: str | None = None,
) -> repository.Validation:
    """`docs/47` §5.2. `related_hypothesis_id` is an opaque, stored-only
    reference -- never validated against `hypothesis_engine` (ADR-0031
    Context)."""
    resolved_id = validation_id or new_id()
    repository.insert_validation(
        validation_id=resolved_id,
        related_hypothesis_id=related_hypothesis_id,
        validation_type=validation_type,
        created_at=created_at,
        notes=notes,
    )
    events.record_event(
        validation_id=resolved_id,
        kind="CREATED",
        payload={
            "related_hypothesis_id": related_hypothesis_id,
            "validation_type": validation_type,
        },
        recorded_at=created_at,
    )
    return repository.assemble_validation(resolved_id)
