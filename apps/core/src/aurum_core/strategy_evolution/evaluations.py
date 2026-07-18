"""Evaluation recording (`docs/52` §5.2): `record_evaluation` requires
the strategy to already be `under_review` -- a disclosed, narrower
reading justified by the instruction's own ordered Repositories list,
which places "Record evaluation" immediately after "Submit for review"
and before "Validate" (mirrors `research_registry.record_result`'s
identical `completed`-only gate, ADR-0035 Consequences item 5).
`StrategyEvaluation` has no lifecycle of its own -- multiple
evaluations per strategy are legal (ADR-0036 Context).
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.strategy_evolution import events, repository
from aurum_core.strategy_evolution.classification import validate_confidence
from aurum_core.strategy_evolution.lifecycle import LifecycleError


def record_evaluation(
    *,
    strategy_id: str,
    result: str,
    confidence: Decimal,
    summary: str,
    at: datetime,
    validation_reference: str | None = None,
    monte_carlo_reference: str | None = None,
    behavioural_reference: str | None = None,
    evaluation_id: str | None = None,
) -> repository.StrategyEvaluation:
    """`docs/52` §5.2. `validation_reference`/`monte_carlo_reference`/
    `behavioural_reference` are opaque, cross-module pointers, never
    dereferenced."""
    validate_confidence(confidence)
    current = repository.assemble_strategy(strategy_id)
    if current.status != "under_review":
        raise LifecycleError(
            f"record_evaluation requires status 'under_review', got {current.status!r}"
        )

    resolved_id = evaluation_id or new_id()
    repository.insert_evaluation(
        evaluation_id=resolved_id,
        strategy_id=strategy_id,
        result=result,
        confidence=confidence,
        summary=summary,
        validation_reference=validation_reference,
        monte_carlo_reference=monte_carlo_reference,
        behavioural_reference=behavioural_reference,
        created_at=at,
    )
    events.record_event(
        strategy_id=strategy_id,
        kind="EVALUATION_RECORDED",
        payload={"evaluation_id": resolved_id, "result": result},
        recorded_at=at,
    )
    return repository.assemble_evaluation(resolved_id)
