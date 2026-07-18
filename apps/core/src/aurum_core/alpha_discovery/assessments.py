"""Assessment recording (`docs/53` §5.2): `record_assessment` is legal
any time before `archived` -- a disclosed divergence from
`strategy_evolution.record_evaluation`'s stricter `under_review`-only
gate, justified by this instruction's own Repositories list, which
places "Record assessment" *before* "Submit for review" (the opposite
ordering from Milestone 34's), so gating to `under_review` would
contradict the instruction's own implied sequence (ADR-0037 Context/
Consequences item 3). `AlphaAssessment` has no lifecycle of its own --
multiple assessments per candidate are legal.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.alpha_discovery import events, repository
from aurum_core.alpha_discovery.classification import validate_confidence
from aurum_core.alpha_discovery.lifecycle import LifecycleError
from aurum_core.common.identifiers import new_id


def record_assessment(
    *,
    alpha_candidate_id: str,
    assessment_result: str,
    confidence: Decimal,
    summary: str,
    at: datetime,
    validation_reference: str | None = None,
    monte_carlo_reference: str | None = None,
    behavioural_reference: str | None = None,
    assessment_id: str | None = None,
) -> repository.AlphaAssessment:
    """`docs/53` §5.2. `validation_reference`/`monte_carlo_reference`/
    `behavioural_reference` are opaque, cross-module pointers, never
    dereferenced."""
    validate_confidence(confidence)
    current = repository.assemble_candidate(alpha_candidate_id)
    if current.status == "archived":
        raise LifecycleError(
            f"cannot record an assessment for an archived alpha candidate "
            f"{alpha_candidate_id!r}"
        )

    resolved_id = assessment_id or new_id()
    repository.insert_assessment(
        assessment_id=resolved_id,
        alpha_candidate_id=alpha_candidate_id,
        assessment_result=assessment_result,
        confidence=confidence,
        summary=summary,
        validation_reference=validation_reference,
        monte_carlo_reference=monte_carlo_reference,
        behavioural_reference=behavioural_reference,
        created_at=at,
    )
    events.record_event(
        alpha_candidate_id=alpha_candidate_id,
        kind="ASSESSMENT_RECORDED",
        payload={"assessment_id": resolved_id, "assessment_result": assessment_result},
        recorded_at=at,
    )
    return repository.assemble_assessment(resolved_id)
