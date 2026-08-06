"""research_orchestrator -- the Research Orchestrator foundation
(Milestone 36, ADR-0038; execution backend added Milestone 63A,
ADR-0065). Owns schema `research_orchestrator`. See README.md for full
status.

**This is the deterministic coordinator of Aurum's research pipeline:
it owns research workflows, stage progression, dependency tracking, and
execution state.** It never executes research, calculates statistics,
generates hypotheses, or makes trading decisions itself. It imports
nothing beyond `common` and (optionally, Milestone 63A) `decision_graph`.

Deliberately separate from `research_scheduler` (Milestone 26,
self-titled "Research Scheduler & Orchestrator Foundation," a flat
job-priority queue with no step ordering or dependency concept) and
`challenger.run_challenger_validation` (an imperative, non-persisted,
fixed-sequence orchestration) -- see ADR-0038 Context.

**`execution.run_workflow_via_graph` (Milestone 63A) is a purely
additive, optional execution entry point** -- it drives a workflow's
own already-registered steps through `aurum_core.decision_graph`'s
state machine, replaying the result into this package's own
pre-existing bookkeeping calls. Every function this package has always
had remains fully usable standalone, completely unchanged; see
`execution.py`'s own module docstring for the full account.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.research_orchestrator.classification import KNOWN_SOURCE_MODULES
from aurum_core.research_orchestrator.dependencies import add_dependency
from aurum_core.research_orchestrator.events import (
    StepCompleted,
    StepStarted,
    WorkflowArchived,
    WorkflowCompleted,
    WorkflowCreated,
    WorkflowFailed,
    WorkflowPaused,
    WorkflowQueued,
    WorkflowStarted,
)
from aurum_core.research_orchestrator.execution import (
    PlanStepMismatchError,
    build_workflow_decision_provenance,
    build_workflow_execution_report,
    explain_workflow_execution,
    replay_workflow_execution,
    run_workflow_via_graph,
)
from aurum_core.research_orchestrator.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_STEP_STATUSES,
    ALL_WORKFLOW_STATUSES,
    EventKind,
    LifecycleError,
    StepStatus,
    WorkflowStatus,
    is_step_status_satisfied,
    is_valid_step_status,
    is_valid_workflow_status,
)
from aurum_core.research_orchestrator.monitoring import (
    MonitoringSnapshot,
    WorkflowProgress,
    archive_workflow,
    complete_step,
    complete_workflow,
    compute_workflow_progress,
    fail_workflow,
    pause_workflow,
    queue_workflow,
    start_step,
    start_workflow,
    summarize_monitoring,
)
from aurum_core.research_orchestrator.repository import (
    DuplicateDependencyError,
    DuplicateStepError,
    DuplicateWorkflowError,
    ResearchWorkflow,
    WorkflowDependency,
    WorkflowStep,
    assemble_dependency,
    assemble_step,
    assemble_workflow,
    get_dependency_row,
    get_step_row,
    get_workflow_row,
    list_by_priority,
    list_by_status,
    list_completed,
    list_dependencies_by_workflow,
    list_failed,
    list_long_running,
    list_outstanding_dependencies,
    list_running,
    list_steps_by_workflow,
    list_workflows,
)
from aurum_core.research_orchestrator.steps import add_workflow_step
from aurum_core.research_orchestrator.workflows import create_workflow

__all__ = [
    "ALL_EVENT_KINDS",
    "ALL_STEP_STATUSES",
    "ALL_WORKFLOW_STATUSES",
    "KNOWN_SOURCE_MODULES",
    "DuplicateDependencyError",
    "DuplicateStepError",
    "DuplicateWorkflowError",
    "EventKind",
    "LifecycleError",
    "MonitoringSnapshot",
    "PlanStepMismatchError",
    "ResearchWorkflow",
    "StepCompleted",
    "StepStarted",
    "StepStatus",
    "WorkflowArchived",
    "WorkflowCompleted",
    "WorkflowCreated",
    "WorkflowDependency",
    "WorkflowFailed",
    "WorkflowPaused",
    "WorkflowProgress",
    "WorkflowQueued",
    "WorkflowStarted",
    "WorkflowStatus",
    "WorkflowStep",
    "add_dependency",
    "add_workflow_step",
    "archive_workflow",
    "assemble_dependency",
    "assemble_step",
    "assemble_workflow",
    "build_workflow_decision_provenance",
    "build_workflow_execution_report",
    "complete_step",
    "complete_workflow",
    "compute_workflow_progress",
    "create_workflow",
    "explain_workflow_execution",
    "fail_workflow",
    "get_dependency_row",
    "get_step_row",
    "get_workflow_row",
    "is_step_status_satisfied",
    "is_valid_step_status",
    "is_valid_workflow_status",
    "list_by_priority",
    "list_by_status",
    "list_completed",
    "list_dependencies_by_workflow",
    "list_failed",
    "list_long_running",
    "list_outstanding_dependencies",
    "list_running",
    "list_steps_by_workflow",
    "list_workflows",
    "pause_workflow",
    "queue_workflow",
    "replay_workflow_execution",
    "run_workflow_via_graph",
    "start_step",
    "start_workflow",
    "summarize_monitoring",
]
