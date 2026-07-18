"""Every strategy lifecycle-driving operation after creation/revision
(`docs/52` §5.3): submitting for review, validating, promoting,
rejecting, and archiving. Mirrors every prior module's exact split
(`strategies.create_strategy` reaches only `candidate`; `revisions.
create_revision` reaches `draft` on the first call; everything else
lives here).
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.strategy_evolution import events, repository
from aurum_core.strategy_evolution.lifecycle import assert_legal_transition


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    strategy_id: str
    status: str
    revision_count: int
    evaluation_count: int
    evidence_count: int


def submit_for_review(*, strategy_id: str, at: datetime) -> repository.Strategy:
    """`docs/52` §5.3: `draft` -> `under_review`. A strategy cannot
    reach this status without at least one recorded revision (ADR-0036
    Context)."""
    current = repository.assemble_strategy(strategy_id)
    assert_legal_transition(current.status, "under_review")
    events.record_event(
        strategy_id=strategy_id, kind="SUBMITTED", payload={}, recorded_at=at
    )
    return repository.assemble_strategy(strategy_id)


def validate_strategy(*, strategy_id: str, at: datetime) -> repository.Strategy:
    """`docs/52` §5.3: `under_review` -> `validated`. Not identity-
    gated -- only the positive verdict (`promote_strategy`) requires
    one, mirroring the unbroken precedent every prior module's own
    intermediate review step has already set."""
    current = repository.assemble_strategy(strategy_id)
    assert_legal_transition(current.status, "validated")
    events.record_event(
        strategy_id=strategy_id, kind="VALIDATED", payload={}, recorded_at=at
    )
    return repository.assemble_strategy(strategy_id)


def promote_strategy(
    *, strategy_id: str, at: datetime, promoted_by: str
) -> repository.Strategy:
    """`docs/52` §5.3: `validated` -> `promoted`. Human/programmatic-
    identity-gated, mirroring every prior "acceptance"-shaped
    promotion in this codebase (`challenger.promote_challenger`,
    `discovery.approve_research_unit`, `relationship_discovery.
    activate_relationship`, `hypothesis_engine.accept_hypothesis`,
    `behavioural_finance.accept_observation`, `research_registry.
    approve_experiment`)."""
    if not promoted_by.strip():
        raise ValueError("promoted_by must be a non-empty string")
    current = repository.assemble_strategy(strategy_id)
    assert_legal_transition(current.status, "promoted")
    events.record_event(
        strategy_id=strategy_id,
        kind="PROMOTED",
        payload={"promoted_by": promoted_by},
        recorded_at=at,
    )
    return repository.assemble_strategy(strategy_id)


def reject_strategy(
    *, strategy_id: str, at: datetime, reason: str
) -> repository.Strategy:
    """`docs/52` §5.3: `validated` -> `rejected`."""
    current = repository.assemble_strategy(strategy_id)
    assert_legal_transition(current.status, "rejected")
    events.record_event(
        strategy_id=strategy_id,
        kind="REJECTED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_strategy(strategy_id)


def archive_strategy(
    *, strategy_id: str, at: datetime, reason: str
) -> repository.Strategy:
    """`docs/52` §5.3: any non-terminal status -> `archived`. Legal
    from every non-terminal status via this one operation -- mirrors
    every prior module's universal-terminal precedent (ADR-0036
    Context)."""
    current = repository.assemble_strategy(strategy_id)
    assert_legal_transition(current.status, "archived")
    events.record_event(
        strategy_id=strategy_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_strategy(strategy_id)


def summarize_monitoring(strategy_id: str) -> MonitoringSnapshot:
    """`docs/52` §5.3: a read-only snapshot assembled from the event
    log plus the revision/evaluation repositories, no separate
    monitoring table."""
    strategy = repository.assemble_strategy(strategy_id)
    revisions = repository.list_revisions_by_strategy(strategy_id)
    evaluations = repository.list_evaluations_by_strategy(strategy_id)
    return MonitoringSnapshot(
        strategy_id=strategy.strategy_id,
        status=strategy.status,
        revision_count=len(revisions),
        evaluation_count=len(evaluations),
        evidence_count=len(strategy.evidence_references),
    )
