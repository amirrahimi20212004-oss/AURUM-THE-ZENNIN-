"""Recommendation generation (`docs/56` §5.2): `generate_recommendation`
validates `decision_id` exists, requires at least one of `portfolio_id`/
`alpha_candidate_id`/`strategy_id` (a recommendation must reference
something actionable), and is legal only when the decision's own
derived status is `evaluating`, `recommended`, or `approved` -- never
`created` (evaluation not yet begun), `rejected`, or `archived`. The
`GENERATED` event this records is read, at assembly time, as also
advancing the *parent Decision's* own status from `evaluating` to
`recommended` on its first firing -- a cross-entity extension of
`strategy_evolution.REVISED`/`portfolio_intelligence
.RecommendationGenerated`'s dual-role event pattern (ADR-0040 Context);
no explicit decision-transition assertion is made here, since that
derivation lives entirely in `repository.assemble_decision`.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.decision_engine import events, repository
from aurum_core.decision_engine.lifecycle import LifecycleError

_ELIGIBLE_DECISION_STATUSES = frozenset({"evaluating", "recommended", "approved"})


def generate_recommendation(
    *,
    decision_id: str,
    recommendation: str,
    suggested_allocation: Decimal,
    created_at: datetime,
    portfolio_id: str | None = None,
    alpha_candidate_id: str | None = None,
    strategy_id: str | None = None,
    notes: str | None = None,
    recommendation_id: str | None = None,
) -> repository.DecisionRecommendation:
    """`docs/56` §5.2. Requires at least one of `portfolio_id`/
    `alpha_candidate_id`/`strategy_id`; legal only when the decision is
    `evaluating`, `recommended`, or `approved`."""
    if portfolio_id is None and alpha_candidate_id is None and strategy_id is None:
        raise ValueError(
            "generate_recommendation requires at least one of "
            "portfolio_id, alpha_candidate_id, or strategy_id"
        )
    decision = repository.get_decision_row(decision_id)
    if decision is None:
        raise LookupError(f"no decision {decision_id!r}")
    current = repository.assemble_decision(decision_id)
    if current.status not in _ELIGIBLE_DECISION_STATUSES:
        raise LifecycleError(
            "generate_recommendation requires decision status in "
            f"{sorted(_ELIGIBLE_DECISION_STATUSES)}, got {current.status!r}"
        )

    resolved_id = recommendation_id or new_id()
    repository.insert_recommendation(
        recommendation_id=resolved_id,
        decision_id=decision_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id=alpha_candidate_id,
        strategy_id=strategy_id,
        recommendation=recommendation,
        suggested_allocation=suggested_allocation,
        notes=notes,
        created_at=created_at,
    )
    events.record_event(
        decision_id=decision_id,
        kind="GENERATED",
        payload={"recommendation_id": resolved_id},
        recorded_at=created_at,
    )
    return repository.assemble_recommendation(resolved_id)
