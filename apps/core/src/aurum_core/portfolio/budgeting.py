"""Capital budgeting (`docs/42` §6, PIE-04/05/06) -- closed-form
inverse-volatility weighting only. **No mean-variance optimisation, no
quadratic programming, no iterative solver, no ML** (PIE-06:
"explicitly closed-form only... until an ADR justifies otherwise").

With exactly one eligible strategy, `w = 1` and the assigned
`risk_per_trade_fraction` equals `PortfolioParameters.
total_allocatable_risk_fraction` (PF-01) exactly -- which is itself
deliberately set equal to `RSK-01`'s own default (`docs/42` §6). This is
the identity that proves this milestone changes no existing behaviour
by default; asserted directly by test.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from aurum_contracts import DecimalValue

_BUDGET_SCALE = 8


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationWeights:
    weights: dict[str, Decimal]
    """Sums to exactly 1 over its own keys (verified by `__post_init__`)."""
    equal_weight_fallback_used_for: tuple[str, ...]
    """Strategies whose volatility was `None`/zero and therefore received
    an equal share of the residual weight instead of an inverse-volatility
    share -- disclosed, never silently blended in as if it were a real
    volatility-derived weight."""

    def __post_init__(self) -> None:
        if not self.weights:
            raise ValueError("weights must be non-empty")
        total = sum(self.weights.values(), Decimal(0))
        if abs(total - Decimal(1)) > Decimal("1e-18"):
            raise ValueError(f"weights must sum to 1, got {total}")


def compute_inverse_volatility_weights(
    volatility_by_strategy: Mapping[str, Decimal | None],
) -> AllocationWeights:
    """`docs/42` §6: `w_i = (1/sigma_i) / sum_j(1/sigma_j)`. Strategies
    with `None` or zero volatility (insufficient trade history) form a
    separate fallback group that equally splits whatever weight remains
    after every volatility-backed strategy takes its inverse-volatility
    share -- never a division by zero, never a fabricated volatility."""
    if not volatility_by_strategy:
        raise ValueError("volatility_by_strategy must be non-empty")

    with_volatility = {
        sid: sigma
        for sid, sigma in volatility_by_strategy.items()
        if sigma is not None and sigma > 0
    }
    fallback_ids = tuple(
        sid for sid in volatility_by_strategy if sid not in with_volatility
    )

    if not with_volatility:
        # Every strategy lacks a usable volatility figure -- equal weight
        # across all of them is the only non-arbitrary choice.
        equal = Decimal(1) / Decimal(len(volatility_by_strategy))
        equal_weights = dict.fromkeys(volatility_by_strategy, equal)
        return AllocationWeights(
            weights=equal_weights, equal_weight_fallback_used_for=fallback_ids
        )

    inverse_sum = sum(
        (Decimal(1) / sigma for sigma in with_volatility.values()), Decimal(0)
    )
    fallback_count = len(fallback_ids)
    # Reserve an equal per-strategy share for the fallback group sized as
    # if it were one more "average" participant -- a disclosed, simple
    # convention (never zero, never crowding out the volatility-backed
    # group entirely) rather than an invented weighting scheme.
    fallback_total_share = (
        Decimal(fallback_count) / Decimal(len(volatility_by_strategy))
        if fallback_count
        else Decimal(0)
    )
    volatility_total_share = Decimal(1) - fallback_total_share

    weights: dict[str, Decimal] = {}
    for sid, sigma in with_volatility.items():
        weights[sid] = volatility_total_share * (Decimal(1) / sigma) / inverse_sum
    if fallback_count:
        per_fallback = fallback_total_share / Decimal(fallback_count)
        for sid in fallback_ids:
            weights[sid] = per_fallback

    return AllocationWeights(
        weights=weights, equal_weight_fallback_used_for=fallback_ids
    )


def apply_correlation_adjustment(
    weights: AllocationWeights,
    *,
    correlations: Mapping[tuple[str, str], Decimal | None],
) -> AllocationWeights:
    """`docs/42` §4, PIE-01 "correlation-aware allocation": a closed-form,
    single-pass haircut -- each strategy's weight is scaled down by its
    own average *positive* pairwise correlation with every other
    eligible strategy (anti-correlation is never treated as a bonus,
    only clamped to zero penalty), then the whole vector is renormalised
    back to sum to 1. **Not a solver** -- one pass, no iteration to
    convergence, consistent with PIE-06's "closed-form only." With a
    single strategy there are no pairs, the average correlation is 0,
    and this function is a no-op (preserves `docs/42` §6's single-
    strategy identity)."""
    penalised: dict[str, Decimal] = {}
    for strategy_id, weight in weights.weights.items():
        pairwise = [
            value
            for (left, right), value in correlations.items()
            if value is not None and strategy_id in (left, right)
        ]
        average_correlation = (
            sum(pairwise, Decimal(0)) / Decimal(len(pairwise))
            if pairwise
            else Decimal(0)
        )
        penalty = max(Decimal(0), average_correlation)
        penalised[strategy_id] = weight * (Decimal(1) - penalty)

    total = sum(penalised.values(), Decimal(0))
    if total == 0:
        # Every strategy fully (anti-)correlated away to zero -- keep the
        # unadjusted weights rather than divide by zero or return an
        # all-zero allocation.
        return weights
    renormalised = {sid: value / total for sid, value in penalised.items()}
    return AllocationWeights(
        weights=renormalised,
        equal_weight_fallback_used_for=weights.equal_weight_fallback_used_for,
    )


def assign_capital_budgets(
    weights: AllocationWeights, *, total_allocatable_risk_fraction: DecimalValue
) -> dict[str, DecimalValue]:
    """`docs/42` §6, PIE-05: `risk_per_trade_fraction_i = PF-01 * w_i`."""
    total = total_allocatable_risk_fraction.to_decimal()
    return {
        strategy_id: DecimalValue.from_decimal(total * weight, scale=_BUDGET_SCALE)
        for strategy_id, weight in weights.weights.items()
    }
