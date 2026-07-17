"""research_scheduler -- the Research Scheduler & Orchestrator
foundation (Milestone 26, ADR-0028). Owns schema `research_scheduler`.
See README.md for full status.

**This decides *when* and *in what order* research work runs -- never
*what* research is worth doing.** It generates no hypotheses, proposes
no strategies, and makes no market-specific assumption anywhere in its
own code: it imports nothing beyond `common`. No AI, no ML, no
randomness anywhere in this package.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.research_scheduler.events import (
    ResearchJobCancelled,
    ResearchJobCompleted,
    ResearchJobFailed,
    ResearchJobScheduled,
    ResearchJobStarted,
)
from aurum_core.research_scheduler.executor import (
    ResearchJobExecutionError,
    ResearchJobExecutor,
    ResearchJobOutcome,
    run_job,
)
from aurum_core.research_scheduler.priorities import (
    PriorityFactors,
    PriorityWeights,
    compute_effective_priority,
)
from aurum_core.research_scheduler.queue import (
    ExternalSignals,
    cancel,
    dequeue,
    enqueue,
    inspect_queue,
    reprioritise,
    retry,
    schedule,
    start,
)
from aurum_core.research_scheduler.repository import (
    DuplicateJobError,
    ResearchJob,
    assemble_research_job,
    get_job_row,
)
from aurum_core.research_scheduler.scheduler import ResearchScheduler, SchedulerConfig
from aurum_core.research_scheduler.vocabulary import (
    ALL_EVENT_KINDS,
    ALL_JOB_STATUSES,
    ALL_RESEARCH_DOMAINS,
    EventKind,
    JobStatus,
    LifecycleError,
    ResearchDomain,
    is_valid_job_status,
    is_valid_research_domain,
)

__all__ = [
    "ALL_EVENT_KINDS",
    "ALL_JOB_STATUSES",
    "ALL_RESEARCH_DOMAINS",
    "DuplicateJobError",
    "EventKind",
    "ExternalSignals",
    "JobStatus",
    "LifecycleError",
    "PriorityFactors",
    "PriorityWeights",
    "ResearchDomain",
    "ResearchJob",
    "ResearchJobCancelled",
    "ResearchJobCompleted",
    "ResearchJobExecutionError",
    "ResearchJobExecutor",
    "ResearchJobFailed",
    "ResearchJobOutcome",
    "ResearchJobScheduled",
    "ResearchJobStarted",
    "ResearchScheduler",
    "SchedulerConfig",
    "assemble_research_job",
    "cancel",
    "compute_effective_priority",
    "dequeue",
    "enqueue",
    "get_job_row",
    "inspect_queue",
    "is_valid_job_status",
    "is_valid_research_domain",
    "reprioritise",
    "retry",
    "run_job",
    "schedule",
    "start",
]
