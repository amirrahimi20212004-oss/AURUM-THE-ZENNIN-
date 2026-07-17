"""Closed vocabularies for the Research Scheduler & Orchestrator
(`docs/44` §3/§5.1, ADR-0028). New research-domain vocabulary this
milestone -- disclosed as an extension, not part of ADR-0025/`docs/41`'s
original language (ADR-0028 Context).
"""

from typing import Literal, get_args

ResearchDomain = Literal[
    "intraday_research",
    "systematic_macro_research",
    "statistical_arbitrage_research",
    "behavioural_finance_research",
    "relationship_discovery",
]
ALL_RESEARCH_DOMAINS: frozenset[str] = frozenset(get_args(ResearchDomain))

JobStatus = Literal[
    "pending", "scheduled", "running", "completed", "failed", "cancelled"
]
ALL_JOB_STATUSES: frozenset[str] = frozenset(get_args(JobStatus))

EventKind = Literal[
    "JOB_CREATED",
    "SCHEDULED",
    "STARTED",
    "COMPLETED",
    "FAILED",
    "CANCELLED",
    "RETRIED",
    "REPRIORITIZED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"scheduled", "cancelled"}),
    "scheduled": frozenset({"running", "cancelled"}),
    "running": frozenset({"completed", "failed", "cancelled"}),
    "failed": frozenset({"scheduled", "cancelled"}),
    "completed": frozenset(),
    "cancelled": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal job-status transition was attempted -- "nothing may
    skip stages," enforced here, not merely documented (mirrors
    `challenger.lifecycle`/`discovery.lifecycle`'s identical discipline)."""


def is_valid_research_domain(value: str) -> bool:
    return value in ALL_RESEARCH_DOMAINS


def is_valid_job_status(value: str) -> bool:
    return value in ALL_JOB_STATUSES


def assert_legal_transition(current: JobStatus, target: JobStatus) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal job-status transition: {current!r} -> {target!r} is not "
            f"permitted (legal next states: {sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
