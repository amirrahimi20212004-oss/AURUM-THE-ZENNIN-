"""Deterministic, `Decimal`-only ranking scoring (`docs/63` §5.3/§9,
ADR-0047). No floats, no seeded randomness, no ML, no Bayesian ranking,
no reinforcement learning, no optimisation algorithm anywhere in this
module.

`edge_health`/`statistical_confidence`/`relationship_stability` are
*read directly* from `edge_lifecycle`'s own already-computed
`EdgeHealth` facts by `evaluation.py`, never recomputed here --
`evidence_count`/`validation_frequency`/`historical_persistence` are
this module's own independently-owned saturating formulas over raw
`edge_lifecycle` data (reuse, not duplication), and
`regime_compatibility` is a closed-form comparison against a
caller-supplied "current regime" string (ADR-0047 Context).
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

KNOWN_RANKING_INPUTS: frozenset[str] = frozenset(
    {
        "edge_health",
        "statistical_confidence",
        "relationship_stability",
        "regime_compatibility",
        "historical_persistence",
        "validation_frequency",
        "evidence_count",
    }
)
"""Documentation only, per `docs/63` §3.2 -- never validated against by
`evaluate_opportunity`. Explicitly non-exhaustive: future ranking inputs
are supported without any change to this module, provided a matching
weight key is configured."""


def _default_weights() -> dict[str, Decimal]:
    return {
        "edge_health": Decimal("0.20"),
        "statistical_confidence": Decimal("0.20"),
        "relationship_stability": Decimal("0.15"),
        "regime_compatibility": Decimal("0.15"),
        "historical_persistence": Decimal("0.10"),
        "validation_frequency": Decimal("0.10"),
        "evidence_count": Decimal("0.10"),
    }


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityRankingParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `edge_lifecycle
    .EdgeLifecycleParameters`'s identical precedent (ADR-0047
    Decision)."""

    weights: dict[str, Decimal] = field(default_factory=_default_weights)
    evidence_count_reference: int = 5
    validation_frequency_reference: Decimal = Decimal("0.1")
    persistence_reference_days: Decimal = Decimal("90")

    def __post_init__(self) -> None:
        if not self.weights:
            raise ValueError("weights must be a non-empty mapping")
        if any(weight < 0 for weight in self.weights.values()):
            raise ValueError("weights must each be non-negative")
        total = sum(self.weights.values(), Decimal(0))
        if total != Decimal(1):
            raise ValueError(f"weights must sum to exactly 1, got {total}")
        if self.evidence_count_reference < 1:
            raise ValueError("evidence_count_reference must be a positive integer")
        if self.validation_frequency_reference <= 0:
            raise ValueError(
                "validation_frequency_reference must be a positive Decimal"
            )
        if self.persistence_reference_days <= 0:
            raise ValueError("persistence_reference_days must be a positive Decimal")


def compute_age_in_days(*, start: datetime, at: datetime) -> Decimal:
    """Exact `Decimal` elapsed-days computation from `timedelta`'s own
    integer `.days`/`.seconds`/`.microseconds` fields -- never via
    `.total_seconds()`, which returns a `float`. Independently owned,
    mirroring `edge_lifecycle.health.compute_age_in_days`'s identical
    formula (`docs/63` §9.2)."""
    delta = at - start
    total_seconds = (
        Decimal(delta.days) * Decimal(86400)
        + Decimal(delta.seconds)
        + Decimal(delta.microseconds) / Decimal(1_000_000)
    )
    return total_seconds / Decimal(86400)


def compute_evidence_count_score(
    *, evidence_count: int, params: OpportunityRankingParameters
) -> Decimal:
    """`docs/63` §9.2: a saturating function of the edge's own
    accumulated evidence count."""
    return min(
        Decimal(1),
        Decimal(evidence_count) / Decimal(params.evidence_count_reference),
    )


def compute_validation_frequency_score(
    *, validation_frequency: Decimal | None, params: OpportunityRankingParameters
) -> Decimal:
    """`docs/63` §9.2: a saturating function of the edge's own
    validation frequency (evaluations per elapsed day) -- `0` when no
    validation frequency could be computed (no health recorded yet)."""
    if validation_frequency is None:
        return Decimal(0)
    return min(Decimal(1), validation_frequency / params.validation_frequency_reference)


def compute_historical_persistence_score(
    *, edge_created_at: datetime, at: datetime, params: OpportunityRankingParameters
) -> Decimal:
    """`docs/63` §9.2: a saturating function of the edge's own age."""
    age_days = compute_age_in_days(start=edge_created_at, at=at)
    if age_days <= 0:
        return Decimal(0)
    return min(Decimal(1), age_days / params.persistence_reference_days)


def compute_regime_compatibility_score(
    *, edge_regime_context: str | None, current_regime_classification: str | None
) -> Decimal:
    """`docs/63` §9.2: full compatibility when the edge is
    regime-agnostic or the classifications match; an honest, disclosed
    neutral `0.5` when the current regime is itself unknown; zero on an
    outright mismatch (ADR-0047 Context)."""
    if edge_regime_context is None:
        return Decimal(1)
    if current_regime_classification is None:
        return Decimal("0.5")
    if edge_regime_context == current_regime_classification:
        return Decimal(1)
    return Decimal(0)


def compute_overall_score(
    *, components: dict[str, Decimal], weights: dict[str, Decimal]
) -> Decimal:
    """`docs/63` §9.3: a configurable-weight convex combination,
    provably bounded in `[0, 1]` since every component is itself
    bounded in `[0, 1]` and the weights are non-negative and sum to
    exactly 1. Caller must have already validated the two key sets
    match."""
    return sum((weights[key] * value for key, value in components.items()), Decimal(0))
