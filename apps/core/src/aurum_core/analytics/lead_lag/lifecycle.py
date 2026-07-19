"""The LeadLagAnalysis lifecycle state machine (`docs/60` §3.2/§5.1,
ADR-0044). `archived` is reachable from every non-terminal status via
the *same* single `archive_lead_lag_analysis()` operation -- read as a
happy-path diagram, not an exhaustive transition enumeration, mirroring
`analytics.correlation.lifecycle`/`analytics.cointegration.lifecycle`'s
identical shape.

`superseded` is sticky -- there is no edge back to `completed` -- and is
reached only as a side effect of a *second-or-later*
`run_lead_lag_analysis` call against the same `lead_lag_analysis_id`
(see `lead_lag/runner.py`), the same "repeated-call" dual-role event
variant `analytics.correlation` introduced.

Five event kinds are ADR-invented here, since this instruction's own
brief provides no Events section -- mirrors M40/M41's identical gap
(ADR-0044 Context).
"""

from typing import Literal, get_args

LeadLagAnalysisStatus = Literal[
    "pending", "running", "completed", "superseded", "archived"
]
ALL_LEAD_LAG_ANALYSIS_STATUSES: frozenset[str] = frozenset(
    get_args(LeadLagAnalysisStatus)
)

LeadLagEventKind = Literal[
    "LEAD_LAG_ANALYSIS_CREATED",
    "LEAD_LAG_RUN_STARTED",
    "LEAD_LAG_RUN_COMPLETED",
    "LEAD_LAG_SUPERSEDED",
    "LEAD_LAG_ANALYSIS_ARCHIVED",
]
ALL_LEAD_LAG_EVENT_KINDS: frozenset[str] = frozenset(get_args(LeadLagEventKind))

_LEAD_LAG_ANALYSIS_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"running", "archived"}),
    "running": frozenset({"completed", "archived"}),
    "completed": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}


class LeadLagLifecycleError(ValueError):
    """An illegal `LeadLagAnalysis` status transition was attempted --
    "nothing may skip stages," enforced here, not merely documented
    (mirrors every prior module's identical discipline)."""


def is_valid_lead_lag_analysis_status(value: str) -> bool:
    return value in ALL_LEAD_LAG_ANALYSIS_STATUSES


def assert_legal_lead_lag_analysis_transition(
    current: LeadLagAnalysisStatus, target: LeadLagAnalysisStatus
) -> None:
    if target not in _LEAD_LAG_ANALYSIS_TRANSITIONS[current]:
        raise LeadLagLifecycleError(
            f"illegal lead-lag-analysis-status transition: {current!r} -> "
            f"{target!r} is not permitted (legal next states: "
            f"{sorted(_LEAD_LAG_ANALYSIS_TRANSITIONS[current]) or 'none — terminal'})"
        )
