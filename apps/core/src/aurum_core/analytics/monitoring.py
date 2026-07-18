"""Every Analysis/Execution lifecycle-driving operation after creation
(`docs/57` §5.3): registration, activation, deprecation, archival, and
execution completion/failure. Mirrors every prior module's exact split
(`analyses.create_analysis` reaches only `created`; everything else
lives here). No operation in this milestone is identity-gated -- a
disclosed absence, the second milestone in this arc with this property,
after `research_orchestrator` (M36), since none of `Analysis`'s five
statuses or `AnalysisExecution`'s four represents a human-gated
business verdict (ADR-0041 Context/Consequences item 6).
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.analytics import events, repository
from aurum_core.analytics.lifecycle import (
    assert_legal_analysis_transition,
    assert_legal_execution_transition,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    analysis_id: str
    status: str
    execution_count: int
    result_count: int


def register_analysis(*, analysis_id: str, at: datetime) -> repository.Analysis:
    """`docs/57` §5.3: `created` -> `registered`."""
    current = repository.assemble_analysis(analysis_id)
    assert_legal_analysis_transition(current.status, "registered")
    events.record_event(
        analysis_id=analysis_id, kind="REGISTERED", payload={}, recorded_at=at
    )
    return repository.assemble_analysis(analysis_id)


def activate_analysis(*, analysis_id: str, at: datetime) -> repository.Analysis:
    """`docs/57` §5.3: `registered` -> `active`."""
    current = repository.assemble_analysis(analysis_id)
    assert_legal_analysis_transition(current.status, "active")
    events.record_event(
        analysis_id=analysis_id, kind="ACTIVATED", payload={}, recorded_at=at
    )
    return repository.assemble_analysis(analysis_id)


def deprecate_analysis(*, analysis_id: str, at: datetime) -> repository.Analysis:
    """`docs/57` §5.3: `active` -> `deprecated`."""
    current = repository.assemble_analysis(analysis_id)
    assert_legal_analysis_transition(current.status, "deprecated")
    events.record_event(
        analysis_id=analysis_id, kind="DEPRECATED", payload={}, recorded_at=at
    )
    return repository.assemble_analysis(analysis_id)


def archive_analysis(
    *, analysis_id: str, at: datetime, reason: str
) -> repository.Analysis:
    """`docs/57` §5.3: any non-terminal status -> `archived`. Legal from
    every non-terminal status via this one operation -- mirrors every
    prior module's universal-terminal precedent. Also swept, at read
    time, into every execution under this analysis (`docs/57` §5.1
    Execution lifecycle; ADR-0041 Context/Consequences item 3) -- but
    never into results, which remain historical facts."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_analysis(analysis_id)
    assert_legal_analysis_transition(current.status, "archived")
    events.record_event(
        analysis_id=analysis_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_analysis(analysis_id)


def complete_execution(
    *, execution_id: str, at: datetime
) -> repository.AnalysisExecution:
    """`docs/57` §5.3: execution `running` -> `completed`."""
    current = repository.assemble_execution(execution_id)
    assert_legal_execution_transition(current.status, "completed")
    events.record_event(
        analysis_id=current.analysis_id,
        kind="EXECUTION_COMPLETED",
        payload={"execution_id": execution_id},
        recorded_at=at,
    )
    return repository.assemble_execution(execution_id)


def fail_execution(
    *, execution_id: str, at: datetime, reason: str
) -> repository.AnalysisExecution:
    """`docs/57` §5.3: execution `running` -> `failed`. Requires a
    non-empty `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_execution(execution_id)
    assert_legal_execution_transition(current.status, "failed")
    events.record_event(
        analysis_id=current.analysis_id,
        kind="EXECUTION_FAILED",
        payload={"execution_id": execution_id, "reason": reason},
        recorded_at=at,
    )
    return repository.assemble_execution(execution_id)


def summarize_monitoring(analysis_id: str) -> MonitoringSnapshot:
    """`docs/57` §5.3/§7: a read-only snapshot assembled from the event
    log plus the execution/result repositories, no separate monitoring
    table."""
    analysis = repository.assemble_analysis(analysis_id)
    executions = repository.list_executions_by_analysis(analysis_id)
    results = repository.list_results_by_analysis(analysis_id)
    return MonitoringSnapshot(
        analysis_id=analysis.analysis_id,
        status=analysis.status,
        execution_count=len(executions),
        result_count=len(results),
    )
