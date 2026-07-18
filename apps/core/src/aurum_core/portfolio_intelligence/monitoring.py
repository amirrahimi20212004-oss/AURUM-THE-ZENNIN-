"""Every Portfolio/Recommendation lifecycle-driving operation after
creation (`docs/55` §5.3): activation, review/accept/reject, and
archival. Mirrors every prior module's exact split
(`portfolios.create_portfolio` reaches only `created`; everything else
lives here). Only `accept_recommendation` is identity-gated
(`accepted_by`) -- the sole human-verdict-shaped operation this
milestone, restoring the precedent `research_orchestrator` (M36) was
the first to disclose an absence of.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.portfolio_intelligence import events, repository
from aurum_core.portfolio_intelligence.lifecycle import (
    assert_legal_portfolio_transition,
    assert_legal_recommendation_transition,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    portfolio_id: str
    status: str
    position_count: int
    recommendation_count: int


def activate_portfolio(*, portfolio_id: str, at: datetime) -> repository.Portfolio:
    """`docs/55` §5.3: `created` -> `active`."""
    current = repository.assemble_portfolio(portfolio_id)
    assert_legal_portfolio_transition(current.status, "active")
    events.record_event(
        portfolio_id=portfolio_id, kind="ACTIVATED", payload={}, recorded_at=at
    )
    return repository.assemble_portfolio(portfolio_id)


def archive_portfolio(
    *, portfolio_id: str, at: datetime, reason: str
) -> repository.Portfolio:
    """`docs/55` §5.3: any non-terminal status -> `archived`. Legal from
    every non-terminal status via this one operation -- mirrors every
    prior module's universal-terminal precedent. Also swept, at read
    time, into every recommendation under this portfolio (`docs/55` §5.1
    Recommendation lifecycle; ADR-0039 Context/Consequences item 3) --
    but never into positions, which remain historical facts."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_portfolio(portfolio_id)
    assert_legal_portfolio_transition(current.status, "archived")
    events.record_event(
        portfolio_id=portfolio_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_portfolio(portfolio_id)


def review_recommendation(
    *, recommendation_id: str, at: datetime
) -> repository.PortfolioRecommendation:
    """`docs/55` §5.3: recommendation `generated` -> `reviewed`."""
    current = repository.assemble_recommendation(recommendation_id)
    assert_legal_recommendation_transition(current.status, "reviewed")
    events.record_event(
        portfolio_id=current.portfolio_id,
        kind="REVIEWED",
        payload={"recommendation_id": recommendation_id},
        recorded_at=at,
    )
    return repository.assemble_recommendation(recommendation_id)


def accept_recommendation(
    *, recommendation_id: str, at: datetime, accepted_by: str
) -> repository.PortfolioRecommendation:
    """`docs/55` §5.3: recommendation `reviewed` -> `accepted`. Requires
    a non-empty `accepted_by` identity -- the only identity-gated
    operation this milestone. Read, at assembly time, as also advancing
    the *parent portfolio's* own status from `under_review` to
    `approved` on its first firing (ADR-0039 Context)."""
    if not accepted_by.strip():
        raise ValueError("accepted_by must be a non-empty string")
    current = repository.assemble_recommendation(recommendation_id)
    assert_legal_recommendation_transition(current.status, "accepted")
    events.record_event(
        portfolio_id=current.portfolio_id,
        kind="ACCEPTED",
        payload={"recommendation_id": recommendation_id, "accepted_by": accepted_by},
        recorded_at=at,
    )
    return repository.assemble_recommendation(recommendation_id)


def reject_recommendation(
    *, recommendation_id: str, at: datetime, reason: str
) -> repository.PortfolioRecommendation:
    """`docs/55` §5.3: recommendation `reviewed` -> `rejected`. Requires
    a non-empty `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_recommendation(recommendation_id)
    assert_legal_recommendation_transition(current.status, "rejected")
    events.record_event(
        portfolio_id=current.portfolio_id,
        kind="REJECTED",
        payload={"recommendation_id": recommendation_id, "reason": reason},
        recorded_at=at,
    )
    return repository.assemble_recommendation(recommendation_id)


def summarize_monitoring(portfolio_id: str) -> MonitoringSnapshot:
    """`docs/55` §5.3/§7: a read-only snapshot assembled from the event
    log plus the position/recommendation repositories, no separate
    monitoring table."""
    portfolio = repository.assemble_portfolio(portfolio_id)
    positions = repository.list_positions_by_portfolio(portfolio_id)
    recommendations = repository.list_recommendations_by_portfolio(portfolio_id)
    return MonitoringSnapshot(
        portfolio_id=portfolio.portfolio_id,
        status=portfolio.status,
        position_count=len(positions),
        recommendation_count=len(recommendations),
    )
