"""Deterministic, `Decimal`-only prioritisation (`docs/64` §5.3/§9,
ADR-0048). No floats, no seeded randomness, no ML, no reinforcement
learning, no optimisation algorithm anywhere in this module.

Every urgency component is its own closed-form score in `[0, 1]` --
higher always means "more deserving of research attention now," a
deliberate, disclosed inversion of `opportunity_ranking`'s own
"higher = better" convention for the same underlying facts (edge
health, evidence age). Opportunity Rank, Edge Health, Validation Age,
and Evidence Freshness are read directly from `edge_lifecycle`/
`opportunity_ranking`'s own already-computed facts; Regime Change is
caller-supplied (reusing `research_scheduler`'s own identical,
already-disclosed precedent); Historical Failure Count is computed
internally from this module's own accumulated `ResearchExecution`
history. Every absent input contributes exactly `0`, never a fabricated
default (ADR-0048 Context).
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

KNOWN_TASK_TYPES: frozenset[str] = frozenset(
    {
        "validation",
        "revalidation",
        "edge_review",
        "opportunity_review",
        "analytics_refresh",
        "research_archive",
    }
)
"""Documentation only, per `docs/64` §3.2 -- never validated against by
`register_task`. Explicitly non-exhaustive: future task types are
supported without any change to this module."""


def _default_weights() -> dict[str, Decimal]:
    return {
        "opportunity_rank": Decimal("0.25"),
        "edge_health": Decimal("0.20"),
        "validation_age": Decimal("0.20"),
        "evidence_freshness": Decimal("0.15"),
        "regime_change": Decimal("0.10"),
        "historical_failure_count": Decimal("0.10"),
    }


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTaskPriorityParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `opportunity_ranking
    .OpportunityRankingParameters`'s identical precedent (ADR-0048
    Decision)."""

    weights: dict[str, Decimal] = field(default_factory=_default_weights)
    validation_age_reference_days: Decimal = Decimal("90")
    evidence_freshness_reference_days: Decimal = Decimal("90")
    historical_failure_reference_count: int = 5

    def __post_init__(self) -> None:
        if not self.weights:
            raise ValueError("weights must be a non-empty mapping")
        if any(weight < 0 for weight in self.weights.values()):
            raise ValueError("weights must each be non-negative")
        total = sum(self.weights.values(), Decimal(0))
        if total != Decimal(1):
            raise ValueError(f"weights must sum to exactly 1, got {total}")
        if self.validation_age_reference_days <= 0:
            raise ValueError("validation_age_reference_days must be a positive Decimal")
        if self.evidence_freshness_reference_days <= 0:
            raise ValueError(
                "evidence_freshness_reference_days must be a positive Decimal"
            )
        if self.historical_failure_reference_count < 1:
            raise ValueError(
                "historical_failure_reference_count must be a positive integer"
            )


def compute_age_in_days(*, start: datetime, at: datetime) -> Decimal:
    """Exact `Decimal` elapsed-days computation from `timedelta`'s own
    integer `.days`/`.seconds`/`.microseconds` fields -- never via
    `.total_seconds()`, which returns a `float`. Independently owned,
    mirroring `edge_lifecycle.health.compute_age_in_days`/
    `opportunity_ranking.scoring.compute_age_in_days`'s identical
    formula (`docs/64` §9.1)."""
    delta = at - start
    total_seconds = (
        Decimal(delta.days) * Decimal(86400)
        + Decimal(delta.seconds)
        + Decimal(delta.microseconds) / Decimal(1_000_000)
    )
    return total_seconds / Decimal(86400)


def compute_opportunity_rank_urgency(*, rank: int | None) -> Decimal:
    """`docs/64` §9.1: reciprocal-rank urgency -- `0` when the task's
    own opportunity is not currently ranked at all."""
    if rank is None:
        return Decimal(0)
    return Decimal(1) / Decimal(rank)


def compute_edge_health_urgency(*, health_score: Decimal | None) -> Decimal:
    """`docs/64` §9.1: a weaker edge is more urgent to review -- `0`
    when no health has been recorded (an honest absence of signal, not
    a fabricated maximal urgency)."""
    if health_score is None:
        return Decimal(0)
    return Decimal(1) - health_score


def compute_validation_age_urgency(
    *,
    last_validation: datetime | None,
    at: datetime,
    params: ResearchTaskPriorityParameters,
) -> Decimal:
    """`docs/64` §9.1: a saturating function of elapsed time since last
    validation -- `0` when never validated."""
    if last_validation is None:
        return Decimal(0)
    age_days = compute_age_in_days(start=last_validation, at=at)
    if age_days <= 0:
        return Decimal(0)
    return min(Decimal(1), age_days / params.validation_age_reference_days)


def compute_evidence_freshness_urgency(
    *,
    latest_evidence_at: datetime | None,
    at: datetime,
    params: ResearchTaskPriorityParameters,
) -> Decimal:
    """`docs/64` §9.1: a saturating function of evidence staleness --
    `0` when no evidence has ever been recorded."""
    if latest_evidence_at is None:
        return Decimal(0)
    staleness_days = compute_age_in_days(start=latest_evidence_at, at=at)
    if staleness_days <= 0:
        return Decimal(0)
    return min(Decimal(1), staleness_days / params.evidence_freshness_reference_days)


def compute_regime_change_urgency(*, regime_changed: bool) -> Decimal:
    """`docs/64` §9.1: caller-supplied, reusing `research_scheduler`'s
    own identical, already-disclosed precedent (no live "current
    regime" query exists anywhere in this platform)."""
    return Decimal(1) if regime_changed else Decimal(0)


def compute_historical_failure_urgency(
    *, failure_count: int, params: ResearchTaskPriorityParameters
) -> Decimal:
    """`docs/64` §9.1: a saturating function of this module's own
    accumulated `ResearchExecution` failure history for the task's own
    edge."""
    return min(
        Decimal(1),
        Decimal(failure_count) / Decimal(params.historical_failure_reference_count),
    )


def compute_overall_priority_score(
    *, urgencies: dict[str, Decimal], weights: dict[str, Decimal]
) -> Decimal:
    """`docs/64` §9.2: a configurable-weight convex combination,
    provably bounded in `[0, 1]` since every urgency is itself bounded
    in `[0, 1]` and the weights are non-negative and sum to exactly 1."""
    return sum((weights[key] * value for key, value in urgencies.items()), Decimal(0))
