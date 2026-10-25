"""Closed vocabularies for the Strategy Research Laboratory (P835).

Every status word the directive uses is a closed `Literal` here, so a
typo cannot silently create a new state, and every lifecycle that can
move has an explicit legal-transition table — the same discipline
`research_scheduler.vocabulary`/`discovery.lifecycle` already use.
"""

from __future__ import annotations

from typing import Literal, get_args

ProvenanceClass = Literal["A", "B", "C", "D", "E"]
"""How much of a strategy's rule set is known from its source.

A — exact source rules available and verified against the source.
B — partially specified: the source names some rules, others are missing.
C — research reconstruction: Aurum wrote the rules; the source supplied
    at most a name or a concept. Always labelled as a reconstruction.
D — original Aurum hypothesis (no external source).
E — blocked by unavailable data (the rules may be known, but the data
    level the rules need does not exist here).
"""

PROVENANCE_CLASS_MEANING: dict[str, str] = {
    "A": "exact source rules available (verified against the source)",
    "B": "partially specified by the source",
    "C": "research reconstruction (rules written by Aurum)",
    "D": "original Aurum hypothesis",
    "E": "blocked by unavailable data",
}

SourceVerification = Literal["VERIFIED", "UNVERIFIED", "INACCESSIBLE"]
"""Whether the cited source page/document was actually read in a
session. `INACCESSIBLE` is recorded when an attempt was made and failed
(network policy, paywall, 404) — never silently treated as verified."""

ContentType = Literal[
    "complete_strategy",
    "partial_setup",
    "indicator_explanation",
    "general_concept",
    "educational_article",
    "marketing_content",
    "unclassified",
]
"""Directive §4 classification for a source article. Only
`complete_strategy` and `partial_setup` can ever become executable."""

DataLevel = Literal["L1", "L2", "L3", "L4", "L5"]
"""Minimum data a strategy needs.

L1 OHLC candles; L2 historical bid/ask; L3 trades/ticks (with aggressor
side where relevant); L4 order-book depth; L5 options/gamma data.
Levels are ordered: a dataset at L2 satisfies an L1 requirement, never
the reverse.
"""

DATA_LEVEL_ORDER: dict[str, int] = {"L1": 1, "L2": 2, "L3": 3, "L4": 4, "L5": 5}
"""L5 is not a superset of L4 in reality (options data says nothing
about futures depth); the ordering is only used for the L1 <= L2 <= L3
<= L4 price-data chain. `data_level_satisfies` treats L5 separately."""


def data_level_satisfies(available: DataLevel, required: DataLevel) -> bool:
    """True when a dataset at `available` can serve a strategy needing
    `required`. L5 (options) is an orthogonal axis: only an L5 dataset
    satisfies an L5 requirement, and an L5 dataset alone satisfies no
    price-data requirement."""
    if required == "L5" or available == "L5":
        return available == required
    return DATA_LEVEL_ORDER[available] >= DATA_LEVEL_ORDER[required]


ImplementationStatus = Literal[
    "implemented",
    "partially_implemented",
    "not_implemented",
    "blocked",
    "existing_aurum_module",
]

DataReadiness = Literal["ready", "partial", "blocked", "unknown"]

ReproducibilityStatus = Literal[
    "deterministic_verified", "deterministic_unverified", "not_applicable"
]

ResearchStatus = Literal[
    "UNTESTED",
    "BLOCKED",
    "INCONCLUSIVE",
    "FAILED",
    "PROMISING",
    "VALIDATED",
]
"""Directive §25. `VALIDATED` means the pre-registered independent
validation requirements were met on a holdout a named human unlocked —
never a synonym for profitable. `UNTESTED` is added for the honest
starting state of every registered strategy."""

RESEARCH_STATUSES: frozenset[str] = frozenset(get_args(ResearchStatus))

_LEGAL_STATUS_TRANSITIONS: dict[str, frozenset[str]] = {
    "UNTESTED": frozenset({"BLOCKED", "INCONCLUSIVE", "FAILED", "PROMISING"}),
    "BLOCKED": frozenset({"UNTESTED", "INCONCLUSIVE", "FAILED", "PROMISING"}),
    "INCONCLUSIVE": frozenset({"BLOCKED", "INCONCLUSIVE", "FAILED", "PROMISING"}),
    # A failure can be revisited only by new evidence (another
    # instrument, a justified replication) — never re-labelled by fiat.
    "FAILED": frozenset({"FAILED", "INCONCLUSIVE", "PROMISING"}),
    "PROMISING": frozenset({"FAILED", "INCONCLUSIVE", "PROMISING", "VALIDATED"}),
    # VALIDATED is not terminal: a later holdout-independent check can
    # still contradict it. It can never go back to PROMISING silently.
    "VALIDATED": frozenset({"FAILED", "VALIDATED"}),
}


class StatusTransitionError(ValueError):
    """An illegal research-status transition was attempted."""


def require_legal_status_transition(current: str, new: str) -> None:
    if current not in _LEGAL_STATUS_TRANSITIONS:
        raise StatusTransitionError(f"unknown current status {current!r}")
    if new not in RESEARCH_STATUSES:
        raise StatusTransitionError(f"unknown new status {new!r}")
    if new not in _LEGAL_STATUS_TRANSITIONS[current]:
        raise StatusTransitionError(
            f"illegal research-status transition {current} -> {new}"
        )


SourceOrigin = Literal["real_market", "sample", "synthetic"]
"""Identical vocabulary to `marketdata.dataset_contract.SourceOrigin`
(re-declared, not imported: this module may import only `common`).
Only `real_market` data can ever produce research evidence."""

ContractType = Literal["futures", "cfd", "spot", "index_cash", "etf", "unknown"]
"""Never silently equate a CFD with a future (directive §12): a
dataset's contract type is part of its identity and appears in every
result row."""

ExperimentState = Literal[
    "QUEUED", "RUNNING", "SUCCEEDED", "FAILED", "CANCELLED", "SKIPPED_DUPLICATE"
]

_LEGAL_EXPERIMENT_TRANSITIONS: dict[str, frozenset[str]] = {
    "QUEUED": frozenset({"RUNNING", "CANCELLED"}),
    # RUNNING -> QUEUED is the crash-recovery / retry path.
    "RUNNING": frozenset({"SUCCEEDED", "FAILED", "QUEUED", "CANCELLED"}),
    "SUCCEEDED": frozenset(),
    "FAILED": frozenset(),
    "CANCELLED": frozenset(),
    "SKIPPED_DUPLICATE": frozenset(),
}


def require_legal_experiment_transition(current: str, new: str) -> None:
    allowed = _LEGAL_EXPERIMENT_TRANSITIONS.get(current)
    if allowed is None:
        raise StatusTransitionError(f"unknown experiment state {current!r}")
    if new not in allowed:
        raise StatusTransitionError(f"illegal experiment transition {current} -> {new}")


Direction = Literal["long", "short"]
EntryType = Literal["market", "stop", "limit"]

ExitReason = Literal[
    "stop",
    "target",
    "time",
    "session_close",
    "trailing_stop",
    "signal_exit",
    "data_ended",
    "expired_unfilled",
]

Family = Literal[
    "ict_smc",
    "indicator",
    "candlestick_price_action",
    "momentum_volatility_orderflow",
    "other_tsg",
    "raschke",
    "nasdaq_opening",
    "ftse_monday",
    "flow_vwap_options",
    "quant",
    "intraday_five",
    "existing_aurum",
    "baseline_control",
]
FAMILIES: tuple[str, ...] = get_args(Family)
