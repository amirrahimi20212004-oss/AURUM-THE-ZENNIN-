"""research.autonomous_orchestrator -- the Autonomous Research
Orchestrator (Milestone 46, ADR-0048). **Extends** the existing
`research` schema/role (Milestone 3 onward) -- a third subpackage
alongside its own siblings `edge_lifecycle` (Milestone 44) and
`opportunity_ranking` (Milestone 45) -- no new bounded context. See the
top-level `aurum_core.research` README for full status.

**This subpackage coordinates the complete research lifecycle**: it
determines what research should be executed next based on existing
knowledge, opportunity rankings, edge health, and configurable research
priorities. It orchestrates research. It does not perform statistical
analysis, does not execute trades, does not allocate capital, and does
not generate market signals. No ML, no AI, no reinforcement learning,
no optimisation algorithms anywhere in this module.

The first subpackage in this arc to integrate with two sibling
subpackages simultaneously (`edge_lifecycle` and `opportunity_ranking`).
Deliberately, structurally separate from `aurum_core.research_scheduler`
(Milestone 26) and `aurum_core.research_orchestrator` (Milestone 36) --
neither imports this module, and this module imports neither of them.
See ADR-0048 Context for the full three-way disambiguation.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.research.autonomous_orchestrator.events import (
    ResearchTaskArchived,
    ResearchTaskCompleted,
    ResearchTaskCreated,
    ResearchTaskScheduled,
    ResearchTaskStarted,
    ResearchTaskSuperseded,
)
from aurum_core.research.autonomous_orchestrator.execution import (
    complete_task_execution,
    start_task_execution,
)
from aurum_core.research.autonomous_orchestrator.lifecycle import (
    ALL_EXECUTION_OUTCOMES,
    ALL_RESEARCH_TASK_EVENT_KINDS,
    ALL_RESEARCH_TASK_STATUSES,
    ExecutionOutcome,
    ResearchTaskEventKind,
    ResearchTaskLifecycleError,
    ResearchTaskStatus,
    is_valid_research_task_status,
)
from aurum_core.research.autonomous_orchestrator.monitoring import (
    compute_average_execution_duration,
    compute_completed_task_count,
    compute_edge_review_backlog,
    compute_failed_task_count,
    compute_opportunity_backlog,
    compute_queue_depth,
    compute_research_throughput,
    compute_validation_backlog,
    get_highest_priority_task,
    get_oldest_queued_task,
)
from aurum_core.research.autonomous_orchestrator.queue_management import (
    archive_task,
    compute_priority_score,
    compute_queue,
    count_historical_failures,
    schedule_task,
)
from aurum_core.research.autonomous_orchestrator.repository import (
    DuplicateResearchExecutionError,
    DuplicateResearchQueueEntryError,
    DuplicateResearchScheduleError,
    DuplicateResearchTaskError,
    ResearchExecution,
    ResearchExecutionHistory,
    ResearchQueue,
    ResearchSchedule,
    ResearchTask,
    assemble_research_execution,
    assemble_research_queue_entry,
    assemble_research_schedule,
    assemble_research_task,
    get_current_task_for_key,
    get_execution_for_task,
    get_latest_queue_entry_for_task,
    get_research_execution_row,
    get_research_queue_entry_row,
    get_research_schedule_row,
    get_research_task_row,
    get_schedule_for_task,
    list_all_research_tasks,
    list_current_queue,
    list_executions_by_edge,
    list_queue_snapshots_for_task,
    list_research_task_history,
    list_tasks_by_edge,
    list_tasks_by_opportunity,
    list_tasks_by_priority,
    list_tasks_by_status,
)
from aurum_core.research.autonomous_orchestrator.scheduling import (
    KNOWN_TASK_TYPES,
    ResearchTaskPriorityParameters,
    compute_age_in_days,
    compute_edge_health_urgency,
    compute_evidence_freshness_urgency,
    compute_historical_failure_urgency,
    compute_opportunity_rank_urgency,
    compute_overall_priority_score,
    compute_regime_change_urgency,
    compute_validation_age_urgency,
)
from aurum_core.research.autonomous_orchestrator.tasks import register_task

__all__ = [
    "ALL_EXECUTION_OUTCOMES",
    "ALL_RESEARCH_TASK_EVENT_KINDS",
    "ALL_RESEARCH_TASK_STATUSES",
    "KNOWN_TASK_TYPES",
    "DuplicateResearchExecutionError",
    "DuplicateResearchQueueEntryError",
    "DuplicateResearchScheduleError",
    "DuplicateResearchTaskError",
    "ExecutionOutcome",
    "ResearchExecution",
    "ResearchExecutionHistory",
    "ResearchQueue",
    "ResearchSchedule",
    "ResearchTask",
    "ResearchTaskArchived",
    "ResearchTaskCompleted",
    "ResearchTaskCreated",
    "ResearchTaskEventKind",
    "ResearchTaskLifecycleError",
    "ResearchTaskPriorityParameters",
    "ResearchTaskScheduled",
    "ResearchTaskStarted",
    "ResearchTaskStatus",
    "ResearchTaskSuperseded",
    "archive_task",
    "assemble_research_execution",
    "assemble_research_queue_entry",
    "assemble_research_schedule",
    "assemble_research_task",
    "complete_task_execution",
    "compute_age_in_days",
    "compute_average_execution_duration",
    "compute_completed_task_count",
    "compute_edge_health_urgency",
    "compute_edge_review_backlog",
    "compute_evidence_freshness_urgency",
    "compute_failed_task_count",
    "compute_historical_failure_urgency",
    "compute_opportunity_backlog",
    "compute_opportunity_rank_urgency",
    "compute_overall_priority_score",
    "compute_priority_score",
    "compute_queue",
    "compute_queue_depth",
    "compute_regime_change_urgency",
    "compute_research_throughput",
    "compute_validation_age_urgency",
    "compute_validation_backlog",
    "count_historical_failures",
    "get_current_task_for_key",
    "get_execution_for_task",
    "get_highest_priority_task",
    "get_latest_queue_entry_for_task",
    "get_oldest_queued_task",
    "get_research_execution_row",
    "get_research_queue_entry_row",
    "get_research_schedule_row",
    "get_research_task_row",
    "get_schedule_for_task",
    "is_valid_research_task_status",
    "list_all_research_tasks",
    "list_current_queue",
    "list_executions_by_edge",
    "list_queue_snapshots_for_task",
    "list_research_task_history",
    "list_tasks_by_edge",
    "list_tasks_by_opportunity",
    "list_tasks_by_priority",
    "list_tasks_by_status",
    "register_task",
    "schedule_task",
    "start_task_execution",
]
