"""The CointegrationAnalysis lifecycle state machine (`docs/59` §3.2/§5.1,
ADR-0043). `archived` is reachable from every non-terminal status via the
*same* single `archive_cointegration_analysis()` operation -- read as a
happy-path diagram, not an exhaustive transition enumeration, mirroring
`analytics.correlation.lifecycle`'s identical shape.

`superseded` is sticky -- there is no edge back to `completed` -- and is
reached only as a side effect of a *second-or-later*
`run_cointegration_analysis` call against the same
`cointegration_analysis_id` (see `cointegration/runner.py`), the same
"repeated-call" dual-role event variant `analytics.correlation`
introduced.

Five event kinds are ADR-invented here, since this instruction's own
brief provides no Events section -- mirrors M40's identical gap
(ADR-0043 Context).
"""

from typing import Literal, get_args

CointegrationAnalysisStatus = Literal[
    "pending", "running", "completed", "superseded", "archived"
]
ALL_COINTEGRATION_ANALYSIS_STATUSES: frozenset[str] = frozenset(
    get_args(CointegrationAnalysisStatus)
)

CointegrationEventKind = Literal[
    "COINTEGRATION_ANALYSIS_CREATED",
    "COINTEGRATION_RUN_STARTED",
    "COINTEGRATION_RUN_COMPLETED",
    "COINTEGRATION_SUPERSEDED",
    "COINTEGRATION_ANALYSIS_ARCHIVED",
]
ALL_COINTEGRATION_EVENT_KINDS: frozenset[str] = frozenset(
    get_args(CointegrationEventKind)
)

_COINTEGRATION_ANALYSIS_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"running", "archived"}),
    "running": frozenset({"completed", "archived"}),
    "completed": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}


class CointegrationLifecycleError(ValueError):
    """An illegal `CointegrationAnalysis` status transition was attempted
    -- "nothing may skip stages," enforced here, not merely documented
    (mirrors every prior module's identical discipline)."""


def is_valid_cointegration_analysis_status(value: str) -> bool:
    return value in ALL_COINTEGRATION_ANALYSIS_STATUSES


def assert_legal_cointegration_analysis_transition(
    current: CointegrationAnalysisStatus, target: CointegrationAnalysisStatus
) -> None:
    if target not in _COINTEGRATION_ANALYSIS_TRANSITIONS[current]:
        raise CointegrationLifecycleError(
            f"illegal cointegration-analysis-status transition: {current!r} -> "
            f"{target!r} is not permitted (legal next states: "
            f"{sorted(_COINTEGRATION_ANALYSIS_TRANSITIONS[current]) or 'none — terminal'})"
        )
