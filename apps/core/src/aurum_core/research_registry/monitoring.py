"""Every experiment lifecycle-driving operation after creation
(`docs/51` §5.3): starting, completing, reviewing, approving, rejecting,
and archiving. Mirrors every prior module's exact split
(`experiments.create_experiment` reaches only `created`; everything
else lives here).
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.research_registry import events, repository
from aurum_core.research_registry.lifecycle import assert_legal_transition


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    experiment_id: str
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    evidence_count: int


def start_experiment(
    *, experiment_id: str, at: datetime
) -> repository.ResearchExperiment:
    """`docs/51` §5.3: `created` -> `running`. Sets `started_at`."""
    current = repository.assemble_experiment(experiment_id)
    assert_legal_transition(current.status, "running")
    events.record_event(
        experiment_id=experiment_id, kind="STARTED", payload={}, recorded_at=at
    )
    return repository.assemble_experiment(experiment_id)


def complete_experiment(
    *, experiment_id: str, at: datetime
) -> repository.ResearchExperiment:
    """`docs/51` §5.3: `running` -> `completed`. Sets `completed_at`."""
    current = repository.assemble_experiment(experiment_id)
    assert_legal_transition(current.status, "completed")
    events.record_event(
        experiment_id=experiment_id, kind="COMPLETED", payload={}, recorded_at=at
    )
    return repository.assemble_experiment(experiment_id)


def review_experiment(
    *, experiment_id: str, at: datetime
) -> repository.ResearchExperiment:
    """`docs/51` §5.3: `completed` -> `reviewed`. Not identity-gated --
    only the positive verdict (`approve_experiment`) requires one,
    mirroring the unbroken precedent every prior module's own
    intermediate review step has already set."""
    current = repository.assemble_experiment(experiment_id)
    assert_legal_transition(current.status, "reviewed")
    events.record_event(
        experiment_id=experiment_id, kind="REVIEWED", payload={}, recorded_at=at
    )
    return repository.assemble_experiment(experiment_id)


def approve_experiment(
    *, experiment_id: str, at: datetime, approved_by: str
) -> repository.ResearchExperiment:
    """`docs/51` §5.3: `reviewed` -> `approved`. Human/programmatic-
    identity-gated, mirroring `challenger.promote_challenger`/
    `discovery.approve_research_unit`/`relationship_discovery.
    activate_relationship`/`hypothesis_engine.accept_hypothesis`/
    `behavioural_finance.accept_observation`'s identical human-gated-
    promotion pattern."""
    if not approved_by.strip():
        raise ValueError("approved_by must be a non-empty string")
    current = repository.assemble_experiment(experiment_id)
    assert_legal_transition(current.status, "approved")
    events.record_event(
        experiment_id=experiment_id,
        kind="APPROVED",
        payload={"approved_by": approved_by},
        recorded_at=at,
    )
    return repository.assemble_experiment(experiment_id)


def reject_experiment(
    *, experiment_id: str, at: datetime, reason: str
) -> repository.ResearchExperiment:
    """`docs/51` §5.3: `reviewed` -> `rejected`."""
    current = repository.assemble_experiment(experiment_id)
    assert_legal_transition(current.status, "rejected")
    events.record_event(
        experiment_id=experiment_id,
        kind="REJECTED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_experiment(experiment_id)


def archive_experiment(
    *, experiment_id: str, at: datetime, reason: str
) -> repository.ResearchExperiment:
    """`docs/51` §5.3: any non-terminal status -> `archived`. Legal
    from every non-terminal status via this one operation -- mirrors
    every prior module's universal-terminal precedent (ADR-0035
    Context)."""
    current = repository.assemble_experiment(experiment_id)
    assert_legal_transition(current.status, "archived")
    events.record_event(
        experiment_id=experiment_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_experiment(experiment_id)


def summarize_monitoring(experiment_id: str) -> MonitoringSnapshot:
    """`docs/51` §5.3: a read-only snapshot assembled from the event
    log, no separate monitoring table."""
    experiment = repository.assemble_experiment(experiment_id)
    return MonitoringSnapshot(
        experiment_id=experiment.experiment_id,
        status=experiment.status,
        started_at=experiment.started_at,
        completed_at=experiment.completed_at,
        evidence_count=len(experiment.evidence_references),
    )
