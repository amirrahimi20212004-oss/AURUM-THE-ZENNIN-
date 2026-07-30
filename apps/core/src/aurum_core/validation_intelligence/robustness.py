"""Robustness Testing (`docs/75` §7, ADR-0059).

Every dimension the milestone names -- different assets, different
volatility regimes, different market phases, parameter perturbation,
stress testing -- is reused directly from `research.validation_science
.robustness` (the seven-dimension `RobustnessAssessment`, itself
generic over instrument/regime/liquidity/execution labels a caller
supplies) and `.scientific_tests` (Monte Carlo trade-order reshuffling
for stress testing, regime segmentation for different market phases,
structural break detection for market-phase changes, edge decay
estimation for stability across time). Nothing here recomputes a
dimension score a second time.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.common.rng import SeededRng
from aurum_core.research.robustness import MonteCarloDrawdownResult
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.robustness import (
    RobustnessAssessment,
    compute_all_robustness_scores,
)
from aurum_core.research.validation_science.scientific_tests import (
    EdgeDecayResult,
    RegimeSegmentationResult,
    StructuralBreakResult,
    run_edge_decay_estimation,
    run_monte_carlo_equity_simulation,
    run_regime_segmentation,
    run_structural_break_detection,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class RobustnessTestResult:
    """`docs/75` §7. Every dimension the milestone names, together."""

    assessment: RobustnessAssessment
    monte_carlo: MonteCarloDrawdownResult | None
    """`None` when there are no in-sample returns to reshuffle --
    `research.robustness.monte_carlo_trade_order_drawdown` itself
    refuses an empty sequence, and reporting "no result" is the honest
    outcome rather than a caught exception papering over one."""
    regime_segmentation: RegimeSegmentationResult
    structural_break: StructuralBreakResult
    edge_decay: EdgeDecayResult


def run_robustness_testing(
    evidence: ValidationEvidenceInput,
    *,
    rng: SeededRng,
    trial_count: int = 1000,
    structural_break_threshold: Decimal = Decimal("1.0"),
) -> RobustnessTestResult:
    """`docs/75` §7. `edge_decay` reads the same caller-supplied health
    scores/age `evidence` already carries -- never a fresh fetch."""
    assessment = compute_all_robustness_scores(evidence)
    monte_carlo = (
        run_monte_carlo_equity_simulation(
            evidence.in_sample_returns, rng=rng, trial_count=trial_count
        )
        if evidence.in_sample_returns
        else None
    )
    regime_segmentation = run_regime_segmentation(
        evidence.in_sample_returns, regime_labels=evidence.regime_labels
    )
    structural_break = run_structural_break_detection(
        evidence.in_sample_returns, threshold=structural_break_threshold
    )
    edge_decay = run_edge_decay_estimation(
        baseline_health_score=evidence.baseline_health_score,
        current_health_score=evidence.current_health_score,
        edge_age_days=evidence.edge_age_days,
    )
    return RobustnessTestResult(
        assessment=assessment,
        monte_carlo=monte_carlo,
        regime_segmentation=regime_segmentation,
        structural_break=structural_break,
        edge_decay=edge_decay,
    )
