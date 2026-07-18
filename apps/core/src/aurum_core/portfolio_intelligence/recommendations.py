"""Recommendation generation (`docs/55` §5.2): `generate_recommendation`
validates `portfolio_id` exists, requires at least one of
`alpha_candidate_id`/`strategy_id` (a recommendation must originate
from somewhere), and is legal only when the portfolio's own derived
status is `active`, `under_review`, or `approved` -- never `created`
(not yet activated) or `archived` (closed to new activity). The
`GENERATED` event this records is read, at assembly time, as also
advancing the *parent portfolio's* own status from `active` to
`under_review` on its first firing -- a cross-entity extension of
`strategy_evolution.REVISED`'s dual-role event pattern (ADR-0039
Context); no explicit portfolio-transition assertion is made here, since
that derivation lives entirely in `repository.assemble_portfolio`.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.portfolio_intelligence import events, repository
from aurum_core.portfolio_intelligence.lifecycle import LifecycleError

_ELIGIBLE_PORTFOLIO_STATUSES = frozenset({"active", "under_review", "approved"})


def generate_recommendation(
    *,
    portfolio_id: str,
    confidence: Decimal,
    recommendation_type: str,
    priority: int,
    created_at: datetime,
    alpha_candidate_id: str | None = None,
    strategy_id: str | None = None,
    notes: str | None = None,
    recommendation_id: str | None = None,
) -> repository.PortfolioRecommendation:
    """`docs/55` §5.2. Requires at least one of `alpha_candidate_id`/
    `strategy_id`; legal only when the portfolio is `active`,
    `under_review`, or `approved`."""
    if alpha_candidate_id is None and strategy_id is None:
        raise ValueError(
            "generate_recommendation requires at least one of "
            "alpha_candidate_id or strategy_id"
        )
    portfolio = repository.get_portfolio_row(portfolio_id)
    if portfolio is None:
        raise LookupError(f"no portfolio {portfolio_id!r}")
    current = repository.assemble_portfolio(portfolio_id)
    if current.status not in _ELIGIBLE_PORTFOLIO_STATUSES:
        raise LifecycleError(
            "generate_recommendation requires portfolio status in "
            f"{sorted(_ELIGIBLE_PORTFOLIO_STATUSES)}, got {current.status!r}"
        )

    resolved_id = recommendation_id or new_id()
    repository.insert_recommendation(
        recommendation_id=resolved_id,
        portfolio_id=portfolio_id,
        alpha_candidate_id=alpha_candidate_id,
        strategy_id=strategy_id,
        confidence=confidence,
        recommendation_type=recommendation_type,
        priority=priority,
        notes=notes,
        created_at=created_at,
    )
    events.record_event(
        portfolio_id=portfolio_id,
        kind="GENERATED",
        payload={"recommendation_id": resolved_id},
        recorded_at=created_at,
    )
    return repository.assemble_recommendation(resolved_id)
