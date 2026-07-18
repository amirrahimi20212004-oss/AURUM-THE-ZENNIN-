"""Result recording (`docs/51` §5.3): `record_result` requires the
experiment to already be `completed` -- a disclosed, narrower reading
than `attach_evidence`'s "any time before archived," justified by the
instruction's own ordered Repositories list, which places "Record
result" immediately after "Complete experiment" and before "Attach
evidence"/"Review experiment" (ADR-0035 Context/Consequences item 5).
`ExperimentResult` has no lifecycle of its own -- multiple results per
experiment are legal (ADR-0035 Context).
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.research_registry import events, repository
from aurum_core.research_registry.classification import validate_confidence
from aurum_core.research_registry.evidence import EvidenceReference
from aurum_core.research_registry.lifecycle import LifecycleError


def record_result(
    *,
    experiment_id: str,
    outcome: str,
    confidence: Decimal,
    validation_status: str,
    summary: str,
    at: datetime,
    evidence_references: tuple[EvidenceReference, ...] = (),
    result_id: str | None = None,
) -> repository.ExperimentResult:
    """`docs/51` §5.3. `evidence_references` is an immutable snapshot of
    whatever references the caller already has in hand -- never revised
    afterward, since `ExperimentResult` has no event log (ADR-0035
    Context)."""
    validate_confidence(confidence)
    current = repository.assemble_experiment(experiment_id)
    if current.status != "completed":
        raise LifecycleError(
            f"record_result requires status 'completed', got {current.status!r}"
        )

    resolved_id = result_id or new_id()
    repository.insert_result(
        result_id=resolved_id,
        experiment_id=experiment_id,
        outcome=outcome,
        confidence=confidence,
        validation_status=validation_status,
        summary=summary,
        evidence_references=evidence_references,
        created_at=at,
    )
    events.record_event(
        experiment_id=experiment_id,
        kind="RESULT_RECORDED",
        payload={"result_id": resolved_id, "outcome": outcome},
        recorded_at=at,
    )
    return repository.assemble_result(resolved_id)
