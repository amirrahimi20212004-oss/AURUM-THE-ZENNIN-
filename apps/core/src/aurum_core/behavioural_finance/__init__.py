"""behavioural_finance -- the Behavioural Finance Engine foundation
(Milestone 31, ADR-0033). Owns schema `behavioural_finance`. See
README.md for full status.

**This identifies, records, and manages evidence of behavioural market
phenomena as structured input for the Hypothesis Engine -- it never
generates a trading signal, executes a trade, or uses AI/ML/LLMs.** It
imports nothing beyond `common`; evidence references and
`related_relationships`/`related_hypotheses` are stored as opaque
pointers only, never dereferenced.

No naming collision existed at design time, so the bare module name is
kept (unlike `hypothesis_engine`/`validation_evidence_engine`/
`monte_carlo_scenario_engine`) -- see ADR-0033 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.behavioural_finance.classification import (
    KNOWN_BEHAVIOURAL_CATEGORIES,
    validate_confidence_score,
)
from aurum_core.behavioural_finance.events import (
    BehaviourAccepted,
    BehaviourArchived,
    BehaviourObserved,
    BehaviourRejected,
    BehaviourReviewed,
)
from aurum_core.behavioural_finance.evidence import (
    ALL_EVIDENCE_KINDS,
    EvidenceKind,
    EvidenceReference,
    associate_evidence,
)
from aurum_core.behavioural_finance.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_OBSERVATION_STATUSES,
    EventKind,
    LifecycleError,
    ObservationStatus,
    is_valid_observation_status,
)
from aurum_core.behavioural_finance.monitoring import (
    MonitoringSnapshot,
    accept_observation,
    archive_observation,
    reject_observation,
    review_observation,
    summarize_monitoring,
)
from aurum_core.behavioural_finance.observations import register_observation
from aurum_core.behavioural_finance.repository import (
    DuplicateObservationError,
    Observation,
    assemble_observation,
    get_observation_row,
    list_by_asset,
    list_by_category,
    list_by_hypothesis,
    list_by_market_regime,
    list_by_status,
    list_observations,
)

__all__ = [
    "ALL_EVENT_KINDS",
    "ALL_EVIDENCE_KINDS",
    "ALL_OBSERVATION_STATUSES",
    "KNOWN_BEHAVIOURAL_CATEGORIES",
    "BehaviourAccepted",
    "BehaviourArchived",
    "BehaviourObserved",
    "BehaviourRejected",
    "BehaviourReviewed",
    "DuplicateObservationError",
    "EventKind",
    "EvidenceKind",
    "EvidenceReference",
    "LifecycleError",
    "MonitoringSnapshot",
    "Observation",
    "ObservationStatus",
    "accept_observation",
    "archive_observation",
    "assemble_observation",
    "associate_evidence",
    "get_observation_row",
    "is_valid_observation_status",
    "list_by_asset",
    "list_by_category",
    "list_by_hypothesis",
    "list_by_market_regime",
    "list_by_status",
    "list_observations",
    "register_observation",
    "reject_observation",
    "review_observation",
    "summarize_monitoring",
    "validate_confidence_score",
]
