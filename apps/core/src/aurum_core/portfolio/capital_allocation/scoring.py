"""Deterministic, `Decimal`-only allocation scoring (`docs/66` §5.3/§9,
ADR-0050). No floats, no seeded randomness, no ML, no genetic
algorithms, no reinforcement learning, no nonlinear or stochastic
optimisation anywhere in this module -- every score is a closed-form
weighted composite over already-governed facts, mirroring
`research.opportunity_ranking.scoring`'s identical discipline one level
up the research-to-portfolio stack.

Six of seven components are read directly from, or derived from a
single caller-supplied context about, already-governed facts:
`opportunity_rank_score` (reciprocal of `OpportunityRanking.rank`),
`opportunity_confidence` (`OpportunityRanking.confidence`), `edge_health`
(`EdgeHealth.health_score`), `statistical_stability`
(`EdgeHealth.stability`), and `regime_compatibility`
(`OpportunityScore.components["regime_compatibility"]`) are read
directly, never recomputed (mirrors `opportunity_ranking.evaluation`'s
own "read directly from edge_lifecycle" precedent one level up).
`diversification_score` is this module's own closed-form formula over
the allocation pool's own edge-type composition. `exposure_headroom_score`
is this module's own closed-form formula over caller-supplied existing
open positions, matched by the caller-supplied `OpportunityClassification
.instrument` -- never a fabricated currency-normalised exposure ratio
(ADR-0050 Context: no account balance or capital reference is available
to this module, mirroring `portfolio.exposure`'s own "no position-
lifecycle tracking" precedent)."""

from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal

from aurum_core.portfolio.capital_allocation.facts import OpportunityAllocationFacts
from aurum_core.risk import OpenExposure

KNOWN_ALLOCATION_INPUTS: frozenset[str] = frozenset(
    {
        "opportunity_rank_score",
        "opportunity_confidence",
        "edge_health",
        "statistical_stability",
        "regime_compatibility",
        "diversification_score",
        "exposure_headroom_score",
    }
)
"""Documentation only, per `docs/66` §5.4 -- never validated against by
`compute_allocation_score`. Explicitly non-exhaustive: future allocation
factors are supported without any change to this module, provided a
matching weight key is configured (`docs/66`'s own "must support future
allocation factors without schema modification" requirement)."""


def _default_weights() -> dict[str, Decimal]:
    return {
        "opportunity_rank_score": Decimal("0.20"),
        "opportunity_confidence": Decimal("0.20"),
        "edge_health": Decimal("0.15"),
        "statistical_stability": Decimal("0.15"),
        "regime_compatibility": Decimal("0.10"),
        "diversification_score": Decimal("0.10"),
        "exposure_headroom_score": Decimal("0.10"),
    }


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `opportunity_ranking
    .OpportunityRankingParameters`'s identical precedent (ADR-0050
    Decision)."""

    version: str = "capital-allocation-v1"
    weights: dict[str, Decimal] = field(default_factory=_default_weights)
    min_cash_reserve_weight: Decimal = Decimal("0.10")
    max_allocation_weight: Decimal = Decimal("0.35")
    min_allocation_weight: Decimal = Decimal("0.01")
    max_exposure_by_asset: Decimal = Decimal("0.60")
    max_exposure_by_sector: Decimal = Decimal("0.60")
    max_exposure_by_strategy: Decimal = Decimal("0.60")
    max_portfolio_concentration_hhi: Decimal = Decimal("0.60")

    def __post_init__(self) -> None:
        if not self.weights:
            raise ValueError("weights must be a non-empty mapping")
        if any(weight < 0 for weight in self.weights.values()):
            raise ValueError("weights must each be non-negative")
        total = sum(self.weights.values(), Decimal(0))
        if total != Decimal(1):
            raise ValueError(f"weights must sum to exactly 1, got {total}")
        if not (Decimal(0) <= self.min_cash_reserve_weight <= Decimal(1)):
            raise ValueError("min_cash_reserve_weight must be in [0, 1]")
        if not (Decimal(0) < self.max_allocation_weight <= Decimal(1)):
            raise ValueError("max_allocation_weight must be in (0, 1]")
        if not (Decimal(0) <= self.min_allocation_weight < self.max_allocation_weight):
            raise ValueError(
                "min_allocation_weight must be non-negative and below "
                "max_allocation_weight"
            )
        for name in (
            "max_exposure_by_asset",
            "max_exposure_by_sector",
            "max_exposure_by_strategy",
            "max_portfolio_concentration_hhi",
        ):
            value = getattr(self, name)
            if not (Decimal(0) < value <= Decimal(1)):
                raise ValueError(f"{name} must be in (0, 1]")


def default_allocation_parameters() -> AllocationParameters:
    return AllocationParameters()


def compute_diversification_scores(
    pool: tuple[OpportunityAllocationFacts, ...],
) -> dict[str, Decimal]:
    """`docs/66` §5.4. A closed-form penalty against concentration in a
    single edge type: `1 / count_sharing_this_opportunity's_own_edge_type`
    -- an opportunity whose edge type is the only one of its kind in the
    pool scores `1` (no penalty); one of four sharing the same edge type
    scores `1/4`. Keyed by `opportunity_id`."""
    edge_type_counts = Counter(facts.edge.edge_type for facts in pool)
    return {
        facts.opportunity.opportunity_id: (
            Decimal(1) / Decimal(edge_type_counts[facts.edge.edge_type])
        )
        for facts in pool
    }


def compute_exposure_headroom_scores(
    pool: tuple[OpportunityAllocationFacts, ...],
    *,
    existing_positions: tuple[OpenExposure, ...] = (),
) -> dict[str, Decimal]:
    """`docs/66` §5.4. `1 / (1 + count_of_existing_open_positions_for_
    this_opportunity's_own_classified_instrument)` -- a purely count-
    based closed-form headroom measure, deliberately not a currency-
    normalised exposure ratio, since no account balance or total-capital
    reference is available to this module (ADR-0050 Context). An
    opportunity whose instrument has no existing open position scores
    `1` (full headroom); every additional existing position for that
    same instrument halves it again."""
    position_counts_by_instrument: Counter[str] = Counter(
        position.instrument for position in existing_positions
    )
    return {
        facts.opportunity.opportunity_id: (
            Decimal(1)
            / Decimal(
                1 + position_counts_by_instrument[facts.classification.instrument]
            )
        )
        for facts in pool
    }


def compute_allocation_score(
    facts: OpportunityAllocationFacts,
    *,
    diversification_score: Decimal,
    exposure_headroom_score: Decimal,
    parameters: AllocationParameters,
) -> tuple[Decimal, dict[str, Decimal]]:
    """`docs/66` §5.3. Returns `(allocation_score, components)` --
    `components` is the full, open `dict[str, Decimal]` persisted
    verbatim onto the `Allocation` row's own JSONB `components` column,
    the same "must support future allocation factors without schema
    modification" architecture `research.opportunity_ranking
    .OpportunityScore.components` already established."""
    components: dict[str, Decimal] = {
        "opportunity_rank_score": Decimal(1) / Decimal(facts.ranking.rank),
        "opportunity_confidence": facts.ranking.confidence,
        "edge_health": facts.edge_health.health_score,
        "statistical_stability": facts.edge_health.stability,
        "regime_compatibility": facts.score.components.get(
            "regime_compatibility", Decimal(0)
        ),
        "diversification_score": diversification_score,
        "exposure_headroom_score": exposure_headroom_score,
    }
    allocation_score = sum(
        (
            components[name] * weight
            for name, weight in parameters.weights.items()
            if name in components
        ),
        Decimal(0),
    )
    return allocation_score, components


def compute_recommended_weights(
    scores_by_opportunity: dict[str, Decimal],
    *,
    cash_reserve_weight: Decimal,
) -> dict[str, Decimal]:
    """`docs/66` §5.3/§7. Proportional allocation of the investable pool
    (`1 - cash_reserve_weight`) by relative `allocation_score` -- a
    single closed-form division, not an iterative or optimisation-based
    method. Falls back to an equal split across the pool when every
    score is exactly `0` (avoids division by zero without fabricating a
    ranking among equally-scoreless opportunities)."""
    if not scores_by_opportunity:
        return {}
    investable_weight = Decimal(1) - cash_reserve_weight
    total_score = sum(scores_by_opportunity.values(), Decimal(0))
    if total_score == Decimal(0):
        equal_share = investable_weight / Decimal(len(scores_by_opportunity))
        return dict.fromkeys(scores_by_opportunity, equal_share)
    return {
        opportunity_id: (score / total_score) * investable_weight
        for opportunity_id, score in scores_by_opportunity.items()
    }
