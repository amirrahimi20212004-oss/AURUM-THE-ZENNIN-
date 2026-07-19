"""The RegimeAnalysis lifecycle state machine (`docs/61` §3.3/§5.1,
ADR-0045). `archived` is reachable from every non-terminal status via
the *same* single `archive_regime_analysis()` operation -- read as a
happy-path diagram, not an exhaustive transition enumeration, mirroring
`analytics.correlation.lifecycle`/`analytics.cointegration.lifecycle`/
`analytics.lead_lag.lifecycle`'s identical shape.

`superseded` is sticky -- there is no edge back to `completed` -- and is
reached only as a side effect of a *second-or-later*
`run_regime_analysis` call against the same `regime_analysis_id` (see
`regime/runner.py`), the same "repeated-call" dual-role event variant
`analytics.correlation` introduced.

Five event kinds are ADR-invented here, since this instruction's own
brief provides no Events section -- mirrors M40/M41/M42's identical gap
(ADR-0045 Context).
"""

from typing import Literal, get_args

RegimeAnalysisStatus = Literal[
    "pending", "running", "completed", "superseded", "archived"
]
ALL_REGIME_ANALYSIS_STATUSES: frozenset[str] = frozenset(get_args(RegimeAnalysisStatus))

RegimeEventKind = Literal[
    "REGIME_ANALYSIS_CREATED",
    "REGIME_RUN_STARTED",
    "REGIME_RUN_COMPLETED",
    "REGIME_SUPERSEDED",
    "REGIME_ANALYSIS_ARCHIVED",
]
ALL_REGIME_EVENT_KINDS: frozenset[str] = frozenset(get_args(RegimeEventKind))

_REGIME_ANALYSIS_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"running", "archived"}),
    "running": frozenset({"completed", "archived"}),
    "completed": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}


class RegimeLifecycleError(ValueError):
    """An illegal `RegimeAnalysis` status transition was attempted --
    "nothing may skip stages," enforced here, not merely documented
    (mirrors every prior module's identical discipline)."""


def is_valid_regime_analysis_status(value: str) -> bool:
    return value in ALL_REGIME_ANALYSIS_STATUSES


def assert_legal_regime_analysis_transition(
    current: RegimeAnalysisStatus, target: RegimeAnalysisStatus
) -> None:
    if target not in _REGIME_ANALYSIS_TRANSITIONS[current]:
        raise RegimeLifecycleError(
            f"illegal regime-analysis-status transition: {current!r} -> "
            f"{target!r} is not permitted (legal next states: "
            f"{sorted(_REGIME_ANALYSIS_TRANSITIONS[current]) or 'none — terminal'})"
        )
