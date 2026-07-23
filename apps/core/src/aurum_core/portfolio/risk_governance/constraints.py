"""Deterministic risk-constraint evaluation (`docs/67` §6, ADR-0051).
Every constraint here is *evaluated and reported*, never *enforced* --
unlike `capital_allocation.constraints`, this module never reshapes a
weight, never touches `capital_allocation`'s own tables. This is the
structural expression of the instruction's own governance philosophy:
"Risk decisions are independent" -- Risk Governance is a wholly
separate, read-only, second review of an already-final recommendation,
not a second capping pass over it.

Several named constraints deliberately share one underlying observed
value, differentiated only by their own independently-configured
threshold -- disclosed exactly as `research.regime`'s own "five named
methods reduce to two genuinely distinct decision procedures" precedent
(ADR-0045 Context) and `capital_allocation`'s own "two constraints
share the identical cash-based formula shape" precedent (ADR-0050
Context) already established: `capital_preservation`,
`max_portfolio_drawdown`, and `max_position_size` all observe the
single largest allocation's own weight -- a genuine, real portfolio
governance practice, since "how much could I lose on one bad bet" is
asked from three independently-configurable policy angles (a soft
preservation target, a drawdown-scenario ceiling, and a hard per-
position limit), not three different facts.
"""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.portfolio.risk_governance.facts import AllocationGovernanceContext
from aurum_core.portfolio.risk_governance.scoring import (
    RiskGovernanceParameters,
    compute_largest_allocation_weight,
)

_UNCLASSIFIED_REGIME = "unclassified"


@dataclass(frozen=True, slots=True, kw_only=True)
class ConstraintCheckResult:
    constraint_type: str
    target_reference: str
    limit_value: Decimal
    observed_value: Decimal
    breached: bool


def _exposure_bucket_checks(
    *, constraint_type: str, buckets: dict[str, Decimal], ceiling: Decimal
) -> tuple[ConstraintCheckResult, ...]:
    return tuple(
        ConstraintCheckResult(
            constraint_type=constraint_type,
            target_reference=bucket,
            limit_value=ceiling,
            observed_value=total,
            breached=total > ceiling,
        )
        for bucket, total in sorted(buckets.items())
        if total > Decimal(0)
    )


def _correlated_exposure_buckets(
    contexts: tuple[AllocationGovernanceContext, ...],
) -> dict[str, Decimal]:
    """Opportunities sharing the same `regime_context` are treated as
    "correlated" -- an already-governed `research.opportunity_ranking
    .Opportunity` fact, never a fabricated correlation matrix (which
    would require `aurum_core.analytics`, explicitly out of scope)."""
    totals: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
    for context in contexts:
        bucket = context.opportunity.regime_context or _UNCLASSIFIED_REGIME
        totals[bucket] += context.allocation.normalized_weight
    return dict(totals)


def evaluate_risk_constraints(
    *,
    allocation_contexts: tuple[AllocationGovernanceContext, ...],
    snapshot_exposure_by_asset: dict[str, Decimal],
    snapshot_exposure_by_sector: dict[str, Decimal],
    snapshot_exposure_by_strategy: dict[str, Decimal],
    concentration_index: Decimal,
    cash_reserve_weight: Decimal,
    parameters: RiskGovernanceParameters,
) -> tuple[ConstraintCheckResult, ...]:
    """`docs/67` §6. Evaluates all thirteen named constraints, returning
    one `ConstraintCheckResult` per opportunity-level check plus one per
    non-empty exposure bucket across asset/sector/strategy/regime-
    correlation. Every check is independently configurable via
    `parameters`; none of them alter any fact."""
    allocations = tuple(context.allocation for context in allocation_contexts)
    largest = compute_largest_allocation_weight(allocations)

    results: list[ConstraintCheckResult] = [
        ConstraintCheckResult(
            constraint_type="capital_preservation",
            target_reference="portfolio",
            limit_value=parameters.capital_preservation_ceiling,
            observed_value=largest,
            breached=largest > parameters.capital_preservation_ceiling,
        ),
        ConstraintCheckResult(
            constraint_type="max_portfolio_drawdown",
            target_reference="portfolio",
            limit_value=parameters.max_portfolio_drawdown_ceiling,
            observed_value=largest,
            breached=largest > parameters.max_portfolio_drawdown_ceiling,
        ),
        ConstraintCheckResult(
            constraint_type="max_position_size",
            target_reference="portfolio",
            limit_value=parameters.max_position_size_ceiling,
            observed_value=largest,
            breached=largest > parameters.max_position_size_ceiling,
        ),
    ]

    results.extend(
        _exposure_bucket_checks(
            constraint_type="max_sector_exposure",
            buckets=snapshot_exposure_by_sector,
            ceiling=parameters.max_sector_exposure_ceiling,
        )
    )
    results.extend(
        _exposure_bucket_checks(
            constraint_type="max_asset_exposure",
            buckets=snapshot_exposure_by_asset,
            ceiling=parameters.max_asset_exposure_ceiling,
        )
    )
    results.extend(
        _exposure_bucket_checks(
            constraint_type="max_strategy_exposure",
            buckets=snapshot_exposure_by_strategy,
            ceiling=parameters.max_strategy_exposure_ceiling,
        )
    )
    results.extend(
        _exposure_bucket_checks(
            constraint_type="max_correlated_exposure",
            buckets=_correlated_exposure_buckets(allocation_contexts),
            ceiling=parameters.max_correlated_exposure_ceiling,
        )
    )

    total_weight = sum((a.normalized_weight for a in allocations), Decimal(0))
    portfolio_volatility = Decimal(0)
    risk_budget = Decimal(0)
    if total_weight > Decimal(0):
        portfolio_volatility = (
            sum(
                (
                    a.normalized_weight
                    * (
                        Decimal(1)
                        - a.components.get("statistical_stability", Decimal(0))
                    )
                    for a in allocations
                ),
                Decimal(0),
            )
            / total_weight
        )
        risk_budget = sum(
            (
                a.normalized_weight
                * (Decimal(1) - a.components.get("edge_health", Decimal(0)))
                for a in allocations
            ),
            Decimal(0),
        )
        liquidity_headroom = (
            sum(
                (
                    a.normalized_weight
                    * a.components.get("exposure_headroom_score", Decimal(0))
                    for a in allocations
                ),
                Decimal(0),
            )
            / total_weight
        )
    else:
        liquidity_headroom = Decimal(0)

    results.append(
        ConstraintCheckResult(
            constraint_type="max_portfolio_volatility",
            target_reference="portfolio",
            limit_value=parameters.max_portfolio_volatility_ceiling,
            observed_value=portfolio_volatility,
            breached=portfolio_volatility > parameters.max_portfolio_volatility_ceiling,
        )
    )
    results.append(
        ConstraintCheckResult(
            constraint_type="max_leverage",
            target_reference="portfolio",
            limit_value=parameters.max_leverage_ceiling,
            observed_value=total_weight,
            breached=total_weight > parameters.max_leverage_ceiling,
        )
    )
    results.append(
        ConstraintCheckResult(
            constraint_type="cash_reserve_requirement",
            target_reference="portfolio",
            limit_value=parameters.cash_reserve_requirement_floor,
            observed_value=cash_reserve_weight,
            breached=cash_reserve_weight < parameters.cash_reserve_requirement_floor,
        )
    )
    results.append(
        ConstraintCheckResult(
            constraint_type="liquidity_requirement",
            target_reference="portfolio",
            limit_value=parameters.liquidity_requirement_floor,
            observed_value=liquidity_headroom,
            breached=liquidity_headroom < parameters.liquidity_requirement_floor,
        )
    )
    results.append(
        ConstraintCheckResult(
            constraint_type="risk_budget",
            target_reference="portfolio",
            limit_value=parameters.risk_budget_ceiling,
            observed_value=risk_budget,
            breached=risk_budget > parameters.risk_budget_ceiling,
        )
    )
    results.append(
        ConstraintCheckResult(
            constraint_type="concentration_threshold",
            target_reference="portfolio",
            limit_value=parameters.concentration_threshold_ceiling,
            observed_value=concentration_index,
            breached=concentration_index > parameters.concentration_threshold_ceiling,
        )
    )

    return tuple(results)


_FLOOR_CONSTRAINT_TYPES: frozenset[str] = frozenset(
    {"cash_reserve_requirement", "liquidity_requirement"}
)
"""Every other named constraint is a ceiling (breached when observed
exceeds the limit); these two are floors (breached when observed falls
below it) -- direction matters for `_breach_ratio`'s own sign."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ViolationRecord:
    constraint_type: str
    observed_value: Decimal
    threshold: Decimal
    severity: str
    recommendation: str


def _breach_ratio(result: ConstraintCheckResult) -> Decimal:
    """How far past its own threshold the observed value strayed, as a
    fraction of the threshold itself -- always non-negative for an
    actual breach, used only to grade severity, never to decide
    breached/not-breached (that decision is already made in `result
    .breached`)."""
    if result.limit_value == Decimal(0):
        return Decimal(0)
    if result.constraint_type in _FLOOR_CONSTRAINT_TYPES:
        return (result.limit_value - result.observed_value) / result.limit_value
    return (result.observed_value - result.limit_value) / result.limit_value


def _severity_for_ratio(ratio: Decimal) -> str:
    """`docs/67` §7: closed-form severity grading -- never a subjective
    judgement. `>50%` past threshold is `critical` (forces rejection
    regardless of overall score, per `decision.py`'s own "capital
    preservation always overrides expected return" enforcement)."""
    if ratio > Decimal("0.50"):
        return "critical"
    if ratio > Decimal("0.25"):
        return "high"
    if ratio > Decimal("0.10"):
        return "medium"
    return "low"


def _recommendation_for(result: ConstraintCheckResult) -> str:
    """A fixed, deterministic template per breach direction -- no
    natural-language generation, no LLM call (`docs/67` §1)."""
    if result.constraint_type in _FLOOR_CONSTRAINT_TYPES:
        return (
            f"Increase {result.constraint_type} for {result.target_reference} to at "
            f"least {result.limit_value} (observed {result.observed_value})."
        )
    return (
        f"Reduce {result.constraint_type} for {result.target_reference} to at most "
        f"{result.limit_value} (observed {result.observed_value})."
    )


def build_violations(
    results: tuple[ConstraintCheckResult, ...],
) -> tuple[ViolationRecord, ...]:
    """`docs/67` §7. One `ViolationRecord` per breached constraint check
    -- severity is a closed-form function of how far the observed value
    strayed past its own threshold, never a subjective judgement."""
    violations: list[ViolationRecord] = []
    for result in results:
        if not result.breached:
            continue
        ratio = _breach_ratio(result)
        violations.append(
            ViolationRecord(
                constraint_type=result.constraint_type,
                observed_value=result.observed_value,
                threshold=result.limit_value,
                severity=_severity_for_ratio(ratio),
                recommendation=_recommendation_for(result),
            )
        )
    return tuple(violations)
