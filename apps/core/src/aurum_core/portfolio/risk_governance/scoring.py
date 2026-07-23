"""Deterministic, `Decimal`-only risk-governance scoring (`docs/67`
§5.3/§9, ADR-0051). No floats, no seeded randomness, no ML, no
optimisation algorithm anywhere in this module -- every assessment is a
closed-form ratio over already-governed `capital_allocation` facts,
mirroring `capital_allocation.scoring`'s identical discipline one level
up the governance stack.

Six of nine assessment dimensions are read directly from, or derived
from a weighted average of, `Allocation.components` (themselves already
read directly from governed `research.*` facts by
`capital_allocation.scoring` one level below) -- never recomputed from
scratch, never caller-supplied. `leverage` is structurally trivial and
disclosed as such: no margin/leverage capability exists anywhere on
this platform (no broker integration, `docs/08`'s own `AccountState`
model has no margin field), so `total_allocated_weight` can never
exceed `1.0` by `capital_allocation`'s own weight-normalization
invariant -- the honest, disclosed result is a constant `1.0` score,
mirroring `intelligence.RegimeEngine`'s own Milestone 3-era "always
uncertain" precedent for a genuinely unreachable finding, not a
fabricated non-trivial one.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from aurum_core.portfolio.capital_allocation import Allocation, AllocationSnapshot

KNOWN_RISK_ASSESSMENT_DIMENSIONS: frozenset[str] = frozenset(
    {
        "capital_preservation",
        "diversification",
        "liquidity",
        "exposure",
        "concentration",
        "leverage",
        "volatility",
        "constraint_compliance",
        "portfolio_stability",
    }
)
"""Documentation only, per `docs/67` §5.3 -- never validated against by
`compute_base_assessment_scores`. Explicitly non-exhaustive: future
assessment dimensions are supported without any change to this module,
provided a matching weight key is configured (mirrors
`capital_allocation.scoring.KNOWN_ALLOCATION_INPUTS`'s identical
precedent)."""

KNOWN_RISK_CONSTRAINT_TYPES: frozenset[str] = frozenset(
    {
        "capital_preservation",
        "max_portfolio_drawdown",
        "max_position_size",
        "max_sector_exposure",
        "max_asset_exposure",
        "max_strategy_exposure",
        "max_correlated_exposure",
        "max_portfolio_volatility",
        "max_leverage",
        "cash_reserve_requirement",
        "liquidity_requirement",
        "risk_budget",
        "concentration_threshold",
    }
)
"""Documentation only, per `docs/67` §6 -- the instruction's own thirteen
named constraints, each independently configurable via
`RiskGovernanceParameters`."""


def _default_assessment_weights() -> dict[str, Decimal]:
    return {
        "capital_preservation": Decimal("0.15"),
        "diversification": Decimal("0.10"),
        "liquidity": Decimal("0.10"),
        "exposure": Decimal("0.10"),
        "concentration": Decimal("0.10"),
        "leverage": Decimal("0.05"),
        "volatility": Decimal("0.10"),
        "constraint_compliance": Decimal("0.20"),
        "portfolio_stability": Decimal("0.10"),
    }


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskGovernanceParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `capital_allocation
    .AllocationParameters`'s identical precedent (ADR-0051 Decision)."""

    version: str = "risk-governance-v1"
    assessment_weights: dict[str, Decimal] = field(
        default_factory=_default_assessment_weights
    )

    capital_preservation_ceiling: Decimal = Decimal("0.40")
    max_portfolio_drawdown_ceiling: Decimal = Decimal("0.50")
    max_position_size_ceiling: Decimal = Decimal("0.40")
    max_sector_exposure_ceiling: Decimal = Decimal("0.60")
    max_asset_exposure_ceiling: Decimal = Decimal("0.60")
    max_strategy_exposure_ceiling: Decimal = Decimal("0.60")
    max_correlated_exposure_ceiling: Decimal = Decimal("0.60")
    max_portfolio_volatility_ceiling: Decimal = Decimal("0.50")
    max_leverage_ceiling: Decimal = Decimal("1.00")
    cash_reserve_requirement_floor: Decimal = Decimal("0.05")
    liquidity_requirement_floor: Decimal = Decimal("0.20")
    risk_budget_ceiling: Decimal = Decimal("0.50")
    concentration_threshold_ceiling: Decimal = Decimal("0.60")

    approval_score_floor: Decimal = Decimal("0.70")
    rejection_score_floor: Decimal = Decimal("0.40")

    def __post_init__(self) -> None:
        if not self.assessment_weights:
            raise ValueError("assessment_weights must be a non-empty mapping")
        if any(weight < 0 for weight in self.assessment_weights.values()):
            raise ValueError("assessment_weights must each be non-negative")
        total = sum(self.assessment_weights.values(), Decimal(0))
        if total != Decimal(1):
            raise ValueError(f"assessment_weights must sum to exactly 1, got {total}")
        for name in (
            "capital_preservation_ceiling",
            "max_portfolio_drawdown_ceiling",
            "max_position_size_ceiling",
            "max_sector_exposure_ceiling",
            "max_asset_exposure_ceiling",
            "max_strategy_exposure_ceiling",
            "max_correlated_exposure_ceiling",
            "max_portfolio_volatility_ceiling",
            "max_leverage_ceiling",
            "risk_budget_ceiling",
            "concentration_threshold_ceiling",
        ):
            value = getattr(self, name)
            if not (Decimal(0) < value <= Decimal(1)):
                raise ValueError(f"{name} must be in (0, 1]")
        for name in ("cash_reserve_requirement_floor", "liquidity_requirement_floor"):
            value = getattr(self, name)
            if not (Decimal(0) <= value <= Decimal(1)):
                raise ValueError(f"{name} must be in [0, 1]")
        if not (Decimal(0) <= self.rejection_score_floor <= self.approval_score_floor):
            raise ValueError(
                "rejection_score_floor must be non-negative and at most "
                "approval_score_floor"
            )
        if self.approval_score_floor > Decimal(1):
            raise ValueError("approval_score_floor must be at most 1")


def default_risk_governance_parameters() -> RiskGovernanceParameters:
    return RiskGovernanceParameters()


def compute_largest_allocation_weight(allocations: Sequence[Allocation]) -> Decimal:
    if not allocations:
        return Decimal(0)
    return max(allocation.normalized_weight for allocation in allocations)


def _weighted_average_component(
    allocations: Sequence[Allocation], component_key: str, total_weight: Decimal
) -> Decimal:
    if total_weight == Decimal(0) or not allocations:
        return Decimal(0)
    weighted_sum = sum(
        (
            allocation.normalized_weight
            * allocation.components.get(component_key, Decimal(0))
            for allocation in allocations
        ),
        Decimal(0),
    )
    return weighted_sum / total_weight


def compute_base_assessment_scores(
    *,
    allocations: Sequence[Allocation],
    snapshot: AllocationSnapshot | None,
) -> dict[str, Decimal]:
    """`docs/67` §5.3. Eight of the nine named assessment dimensions --
    `constraint_compliance` is computed separately by
    `compute_constraint_compliance_score`, once constraint evaluation
    has actually run (ADR-0051 Context: it cannot be known before
    then)."""
    total_weight = (
        snapshot.total_allocated_weight
        if snapshot is not None
        else sum((a.normalized_weight for a in allocations), Decimal(0))
    )
    largest = compute_largest_allocation_weight(allocations)

    max_bucket_exposure = Decimal(0)
    if snapshot is not None:
        all_exposures = (
            list(snapshot.exposure_by_asset.values())
            + list(snapshot.exposure_by_sector.values())
            + list(snapshot.exposure_by_strategy.values())
        )
        if all_exposures:
            max_bucket_exposure = max(all_exposures)

    concentration_index = (
        snapshot.concentration_index if snapshot is not None else Decimal(0)
    )

    return {
        "capital_preservation": Decimal(1) - largest,
        "diversification": _weighted_average_component(
            allocations, "diversification_score", total_weight
        ),
        "liquidity": _weighted_average_component(
            allocations, "exposure_headroom_score", total_weight
        ),
        "exposure": Decimal(1) - max_bucket_exposure,
        "concentration": Decimal(1) - concentration_index,
        "leverage": Decimal(1),
        "volatility": _weighted_average_component(
            allocations, "statistical_stability", total_weight
        ),
        "portfolio_stability": _weighted_average_component(
            allocations, "regime_compatibility", total_weight
        ),
    }


def compute_constraint_compliance_score(
    *, breached_count: int, total_count: int
) -> Decimal:
    """`docs/67` §5.3. A closed-form completeness ratio -- mirrors
    `research.explainability`'s own Confidence completeness-ratio
    precedent (ADR-0049 Context), applied here to constraint compliance
    instead of section presence. `1` when there are no constraints to
    evaluate at all (vacuously compliant)."""
    if total_count <= 0:
        return Decimal(1)
    return Decimal(total_count - breached_count) / Decimal(total_count)


def compute_overall_governance_score(
    *, assessments: dict[str, Decimal], parameters: RiskGovernanceParameters
) -> Decimal:
    """`docs/67` §5.3. The tenth, composite score -- a weighted sum over
    all nine assessment dimensions using `parameters.assessment_weights`."""
    return sum(
        (
            assessments[name] * weight
            for name, weight in parameters.assessment_weights.items()
            if name in assessments
        ),
        Decimal(0),
    )
