"""strategy_evolution -- the Strategy Evolution Engine foundation
(Milestone 34, ADR-0036). Owns schema `strategy_evolution`. See
README.md for full status.

**This manages the complete deterministic lifecycle of candidate
research strategies -- creation, revision, evaluation, review,
validation, promotion, rejection, and archival.** It never discovers a
strategy, optimises a parameter, generates alpha, runs a backtest, or
uses AI itself. It imports nothing beyond `common`; related-entity
references and evidence references are stored as opaque pointers only,
never dereferenced (except `parent_strategy_id`, validated to exist
within this same schema).

Deliberately separate from `aurum_core.strategies` (real executable
strategy code), `registry.strategies` (a deployment version/
activation-state catalogue for that real code), `challenger`
(champion/challenger promotion via real backtest execution), and
`discovery` (an eight-stage research-unit promotion lifecycle fused to
a registered hypothesis) -- see ADR-0036 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.strategy_evolution.classification import validate_confidence
from aurum_core.strategy_evolution.evaluations import record_evaluation
from aurum_core.strategy_evolution.events import (
    EvaluationRecorded,
    EvidenceAttached,
    StrategyArchived,
    StrategyCreated,
    StrategyPromoted,
    StrategyRejected,
    StrategyRevised,
    StrategySubmitted,
    StrategyValidated,
)
from aurum_core.strategy_evolution.evidence import (
    KNOWN_EVIDENCE_KINDS,
    EvidenceReference,
    attach_evidence,
)
from aurum_core.strategy_evolution.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_STRATEGY_STATUSES,
    EventKind,
    LifecycleError,
    StrategyStatus,
    is_valid_strategy_status,
)
from aurum_core.strategy_evolution.monitoring import (
    MonitoringSnapshot,
    archive_strategy,
    promote_strategy,
    reject_strategy,
    submit_for_review,
    validate_strategy,
)
from aurum_core.strategy_evolution.repository import (
    DuplicateEvaluationError,
    DuplicateRevisionError,
    DuplicateStrategyError,
    Strategy,
    StrategyEvaluation,
    StrategyRevision,
    assemble_evaluation,
    assemble_revision,
    assemble_strategy,
    get_evaluation_row,
    get_revision_row,
    get_strategy_row,
    list_archived,
    list_awaiting_review,
    list_by_experiment,
    list_by_hypothesis,
    list_by_relationship,
    list_by_status,
    list_evaluations_by_strategy,
    list_latest_revisions,
    list_promoted,
    list_rejected,
    list_revisions_by_strategy,
    list_strategies,
)
from aurum_core.strategy_evolution.revisions import create_revision
from aurum_core.strategy_evolution.strategies import create_strategy

__all__ = [
    "ALL_EVENT_KINDS",
    "ALL_STRATEGY_STATUSES",
    "KNOWN_EVIDENCE_KINDS",
    "DuplicateEvaluationError",
    "DuplicateRevisionError",
    "DuplicateStrategyError",
    "EvaluationRecorded",
    "EventKind",
    "EvidenceAttached",
    "EvidenceReference",
    "LifecycleError",
    "MonitoringSnapshot",
    "Strategy",
    "StrategyArchived",
    "StrategyCreated",
    "StrategyEvaluation",
    "StrategyPromoted",
    "StrategyRejected",
    "StrategyRevised",
    "StrategyRevision",
    "StrategyStatus",
    "StrategySubmitted",
    "StrategyValidated",
    "archive_strategy",
    "assemble_evaluation",
    "assemble_revision",
    "assemble_strategy",
    "attach_evidence",
    "create_revision",
    "create_strategy",
    "get_evaluation_row",
    "get_revision_row",
    "get_strategy_row",
    "is_valid_strategy_status",
    "list_archived",
    "list_awaiting_review",
    "list_by_experiment",
    "list_by_hypothesis",
    "list_by_relationship",
    "list_by_status",
    "list_evaluations_by_strategy",
    "list_latest_revisions",
    "list_promoted",
    "list_rejected",
    "list_revisions_by_strategy",
    "list_strategies",
    "promote_strategy",
    "record_evaluation",
    "reject_strategy",
    "submit_for_review",
    "validate_confidence",
    "validate_strategy",
]
