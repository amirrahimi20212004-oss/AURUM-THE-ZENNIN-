"""Fact-gathering for the validation-science pipeline (`docs/69` §5.2,
ADR-0053) -- reads `research.edge_lifecycle`/`research.opportunity_ranking`
through their own public interfaces only, never a mutator, exactly the
same "reuse, don't duplicate" discipline `risk_governance.facts`/
`decision_authorization.facts` already established.

The *statistical* evidence a study is actually scored against (returns,
regime labels, bias attestations, parameter values) is always
caller-supplied, never fetched -- no sibling module anywhere in this
platform persists a return series shaped for Sharpe/Sortino/Calmar
computation at this level of abstraction (`docs/69` §5.2, ADR-0053
Context, mirrors `capital_allocation`'s own disclosed
`OpportunityClassification` caller-supplied-input precedent for an
analogous missing platform fact).
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from aurum_core.research.edge_lifecycle import Edge, EdgeHealth
from aurum_core.research.edge_lifecycle import assemble_edge as _assemble_edge
from aurum_core.research.edge_lifecycle import (
    get_latest_edge_health as _get_latest_edge_health,
)
from aurum_core.research.opportunity_ranking import Opportunity, OpportunityRanking
from aurum_core.research.opportunity_ranking import (
    assemble_opportunity as _assemble_opportunity,
)
from aurum_core.research.opportunity_ranking import (
    get_latest_ranking_for_opportunity as _get_latest_ranking_for_opportunity,
)

ValidationTargetType = str
"""Open string, documented via `KNOWN_VALIDATION_TARGET_TYPES` -- not a
closed `Literal`, since "every research hypothesis, trading edge, and
portfolio recommendation" (the instruction's own Purpose statement)
already names four heterogeneous target kinds, and a future target kind
must never require a schema change (mirrors `edge_lifecycle
.EdgeEvidence.analysis_type`'s own open-string precedent)."""

KNOWN_VALIDATION_TARGET_TYPES: frozenset[str] = frozenset(
    {"edge", "opportunity", "hypothesis", "portfolio_recommendation"}
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationEvidenceInput:
    """Every field a caller supplies to validate one target -- never
    fetched, per this module's own docstring. All sequence fields
    default to empty, never `None`, so downstream metric functions can
    treat "no evidence supplied" and "evidence supplied but empty"
    identically (both honestly report undefined metrics, never a
    fabricated zero)."""

    in_sample_returns: tuple[Decimal, ...] = ()
    out_of_sample_returns: tuple[Decimal, ...] = ()
    regime_labels: tuple[str, ...] = ()
    """Parallel to `in_sample_returns` -- `regime_labels[i]` is the
    regime active when `in_sample_returns[i]` was realised. Shorter
    than `in_sample_returns`, or empty, degrades gracefully (unlabelled
    observations are grouped under `"unknown"`, never dropped)."""
    instrument_labels: tuple[str, ...] = ()
    """Parallel to `in_sample_returns`, identically shaped and
    identically graceful-degrading as `regime_labels` -- `robustness
    .compute_instrument_robustness`'s own grouping input."""
    parameter_values: tuple[Decimal, ...] = ()
    trial_count: int = 1
    survivorship_safe: bool = True
    look_ahead_safe: bool = True
    selection_safe: bool = True
    optimisation_safe: bool = True
    publication_safe: bool = True
    walk_forward_start: datetime | None = None
    walk_forward_end: datetime | None = None
    walk_forward_train_span_days: int = 90
    walk_forward_test_span_days: int = 30
    edge_age_days: int = 0
    baseline_health_score: Decimal | None = None
    current_health_score: Decimal | None = None
    capacity_notional: Decimal | None = None
    turnover_count: int = 0
    average_holding_periods: tuple[Decimal, ...] = field(default_factory=tuple)
    market_exposure_fraction: Decimal | None = None
    """Fraction of the study's own evaluation window the strategy held
    a position -- genuinely unavailable to this module from a bare
    return sequence (no timestamped market data is read here), so it is
    always caller-supplied, never derived, mirroring `capital_allocation
    .OpportunityClassification`'s own disclosed precedent for an
    analogous missing platform fact."""
    liquidity_robustness_score: Decimal | None = None
    """`robustness.compute_liquidity_robustness`'s own value, direct
    pass-through -- real market-depth/order-book data is genuinely
    unavailable at this abstraction level (identical reasoning to
    `market_exposure_fraction`, immediately above)."""
    execution_robustness_score: Decimal | None = None
    """`robustness.compute_execution_robustness`'s own value, direct
    pass-through -- real fill-rate/slippage data is genuinely
    unavailable at this abstraction level (identical reasoning to
    `market_exposure_fraction`, above)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationTargetContext:
    target_type: str
    target_id: str
    edge: Edge | None
    edge_health: EdgeHealth | None
    opportunity: Opportunity | None
    opportunity_ranking: OpportunityRanking | None


def gather_validation_target_context(
    *, target_type: str, target_id: str
) -> ValidationTargetContext:
    """`docs/69` §5.2. Raises `ValueError` for an unrecognised
    `target_type`. Raises `LookupError` if a governed target (`edge`/
    `opportunity`) does not itself exist -- `hypothesis`/
    `portfolio_recommendation` targets are never dereferenced against a
    sibling module (research cannot import `portfolio` without cycling,
    and `research.hypotheses`' own registry is deliberately not
    required here, mirroring `risk_governance`'s own "opaque reference,
    never required to exist elsewhere" precedent for out-of-package
    targets)."""
    if target_type not in KNOWN_VALIDATION_TARGET_TYPES:
        raise ValueError(
            f"target_type must be one of {sorted(KNOWN_VALIDATION_TARGET_TYPES)}, "
            f"got {target_type!r}"
        )

    edge: Edge | None = None
    edge_health: EdgeHealth | None = None
    opportunity: Opportunity | None = None
    opportunity_ranking: OpportunityRanking | None = None

    if target_type == "edge":
        edge = _assemble_edge(target_id)
        edge_health = _get_latest_edge_health(target_id)
    elif target_type == "opportunity":
        opportunity = _assemble_opportunity(target_id)
        opportunity_ranking = _get_latest_ranking_for_opportunity(target_id)

    return ValidationTargetContext(
        target_type=target_type,
        target_id=target_id,
        edge=edge,
        edge_health=edge_health,
        opportunity=opportunity,
        opportunity_ranking=opportunity_ranking,
    )
