"""The CorrelationAnalysis lifecycle state machine (`docs/58` §3.2/§5.1,
ADR-0042). `archived` is reachable from every non-terminal status via
the *same* single `archive_correlation_analysis()` operation -- read as
a happy-path diagram, not an exhaustive transition enumeration,
mirroring the unbroken precedent every module since Milestone 26 has
established.

`superseded` is sticky -- there is no edge back to `completed` -- and is
reached only as a side effect of a *second-or-later* `run_correlation`
call against the same `correlation_analysis_id` (see
`correlation/runner.py`), a new variant of this arc's dual-role event
pattern: the same operation, called repeatedly, has an additional side
effect only from its second call onward (rather than a status
conditionally advanced by a *different* entity's event, as in
`portfolio_intelligence`/`decision_engine`).

Five event kinds are ADR-invented here, since this instruction's own
brief provides no Events section -- the first such gap since Milestone
26 (ADR-0042 Context/Consequences item 5).
"""

from typing import Literal, get_args

CorrelationAnalysisStatus = Literal[
    "pending", "running", "completed", "superseded", "archived"
]
ALL_CORRELATION_ANALYSIS_STATUSES: frozenset[str] = frozenset(
    get_args(CorrelationAnalysisStatus)
)

CorrelationEventKind = Literal[
    "CORRELATION_ANALYSIS_CREATED",
    "CORRELATION_RUN_STARTED",
    "CORRELATION_RUN_COMPLETED",
    "CORRELATION_SUPERSEDED",
    "CORRELATION_ANALYSIS_ARCHIVED",
]
ALL_CORRELATION_EVENT_KINDS: frozenset[str] = frozenset(get_args(CorrelationEventKind))

_CORRELATION_ANALYSIS_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"running", "archived"}),
    "running": frozenset({"completed", "archived"}),
    "completed": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}


class CorrelationLifecycleError(ValueError):
    """An illegal `CorrelationAnalysis` status transition was attempted
    -- "nothing may skip stages," enforced here, not merely documented
    (mirrors every prior module's identical discipline since
    `challenger.lifecycle`)."""


def is_valid_correlation_analysis_status(value: str) -> bool:
    return value in ALL_CORRELATION_ANALYSIS_STATUSES


def assert_legal_correlation_analysis_transition(
    current: CorrelationAnalysisStatus, target: CorrelationAnalysisStatus
) -> None:
    if target not in _CORRELATION_ANALYSIS_TRANSITIONS[current]:
        raise CorrelationLifecycleError(
            f"illegal correlation-analysis-status transition: {current!r} -> "
            f"{target!r} is not permitted (legal next states: "
            f"{sorted(_CORRELATION_ANALYSIS_TRANSITIONS[current]) or 'none — terminal'})"
        )
