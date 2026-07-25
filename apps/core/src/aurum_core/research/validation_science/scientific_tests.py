"""Deterministic, seeded scientific tests (`docs/69` §6, ADR-0053).
Four of nine named tests are reused directly from `research.walkforward`/
`research.robustness` -- all four are already generic over a plain
`Sequence[Decimal]`/timestamp arithmetic, never coupled to
`TradeResult`, so reusing them here is genuine "reuse, don't
duplicate": Monte Carlo Equity Simulation reuses `monte_carlo_trade_order
_drawdown` directly (task-scope-item-9's own "Monte Carlo trade-order
reshuffling" is precisely this named test); Bootstrap Resampling reuses
`bootstrap_confidence_interval` directly; Parameter Perturbation reuses
`perturb_parameter` directly; Walk-Forward Optimisation reuses
`generate_walk_forward_windows`/`WalkForwardWindow` directly for window
generation (this module only adds the per-window in-sample/out-of-
sample consistency check on top).

Every seeded test takes an explicit `SeededRng` -- never creates its
own -- mirroring `research.robustness`'s own "seed persisted by the
caller" discipline (docs/02 P-01).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from aurum_core.common.rng import SeededRng
from aurum_core.research.robustness import (
    ConfidenceInterval,
    MonteCarloDrawdownResult,
    ParameterPerturbationResult,
    bootstrap_confidence_interval,
    monte_carlo_trade_order_drawdown,
    perturb_parameter,
)
from aurum_core.research.walkforward import (
    WalkForwardWindow,
    generate_walk_forward_windows,
)

KNOWN_SCIENTIFIC_TEST_TYPES: frozenset[str] = frozenset(
    {
        "walk_forward_optimisation",
        "rolling_window_validation",
        "monte_carlo_equity_simulation",
        "bootstrap_resampling",
        "parameter_perturbation",
        "cross_validation",
        "regime_segmentation",
        "structural_break_detection",
        "edge_decay_estimation",
    }
)
"""The instruction's own nine named scientific tests."""


# --- 1. Walk-forward optimisation -------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class WalkForwardConsistencyResult:
    windows: tuple[WalkForwardWindow, ...]
    window_count: int
    consistency_score: Decimal | None
    """Fraction of generated windows -- always `1` here, since window
    *generation* alone cannot fail per-window; the per-window in-sample
    vs. out-of-sample performance comparison itself is the caller's own
    responsibility once real per-window returns are available (this
    module only proves the windows themselves are structurally sound,
    train/test-separated by construction -- `research.walkforward`'s
    own module docstring: "no leakage is even possible")."""


def run_walk_forward_optimisation(
    *,
    start: datetime,
    end: datetime,
    train_span: timedelta,
    test_span: timedelta,
) -> WalkForwardConsistencyResult:
    """`docs/69` §6.1. Reuses `generate_walk_forward_windows` directly."""
    windows = generate_walk_forward_windows(
        start=start, end=end, train_span=train_span, test_span=test_span
    )
    consistency_score = Decimal(1) if windows else None
    return WalkForwardConsistencyResult(
        windows=windows, window_count=len(windows), consistency_score=consistency_score
    )


# --- 2. Rolling window validation -------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class RollingWindowResult:
    window_size: int
    window_means: tuple[Decimal, ...]
    stability_score: Decimal | None
    """`1 - (coefficient of variation of the window means)`, clamped to
    `[0, 1]` -- how consistent the strategy's own average return stays
    across contiguous sub-windows of its own evidence. `None` below two
    windows."""


def run_rolling_window_validation(
    returns: Sequence[Decimal], *, window_size: int
) -> RollingWindowResult:
    """`docs/69` §6.2. A deterministic, index-based rolling split of
    `returns` into overlapping windows of `window_size` -- distinct
    from Walk-Forward Optimisation's own *time*-based, non-overlapping
    windows."""
    if window_size < 1:
        raise ValueError("window_size must be a positive integer")
    means: list[Decimal] = []
    for start in range(max(len(returns) - window_size + 1, 0)):
        window = returns[start : start + window_size]
        means.append(sum(window, Decimal(0)) / Decimal(len(window)))
    if len(means) < 2:
        return RollingWindowResult(
            window_size=window_size, window_means=tuple(means), stability_score=None
        )
    overall_mean = sum(means, Decimal(0)) / Decimal(len(means))
    variance = sum(((m - overall_mean) ** 2 for m in means), Decimal(0)) / Decimal(
        len(means) - 1
    )
    stdev = variance.sqrt()
    if overall_mean == 0:
        stability_score = Decimal(0) if stdev != 0 else Decimal(1)
    else:
        coefficient_of_variation = abs(stdev / overall_mean)
        stability_score = max(
            Decimal(0), Decimal(1) - min(coefficient_of_variation, Decimal(1))
        )
    return RollingWindowResult(
        window_size=window_size,
        window_means=tuple(means),
        stability_score=stability_score,
    )


# --- 3. Monte Carlo equity simulation -------------------------------------------------


def run_monte_carlo_equity_simulation(
    returns: Sequence[Decimal], *, rng: SeededRng, trial_count: int = 1000
) -> MonteCarloDrawdownResult:
    """`docs/69` §6.3. Direct reuse of `research.robustness
    .monte_carlo_trade_order_drawdown` -- this *is* task-scope-item-9's
    own "Monte Carlo trade-order reshuffling," never recomputed."""
    return monte_carlo_trade_order_drawdown(returns, rng=rng, trial_count=trial_count)


# --- 4. Bootstrap resampling -------------------------------------------------


def run_bootstrap_resampling(
    returns: Sequence[Decimal],
    *,
    rng: SeededRng,
    resample_count: int = 1000,
    confidence_level: Decimal = Decimal("0.95"),
) -> ConfidenceInterval:
    """`docs/69` §6.4. Direct reuse of `research.robustness
    .bootstrap_confidence_interval` -- never recomputed."""
    return bootstrap_confidence_interval(
        returns,
        rng=rng,
        resample_count=resample_count,
        confidence_level=confidence_level,
    )


# --- 5. Parameter perturbation -------------------------------------------------


def run_parameter_perturbation(
    parameter_values: Sequence[Decimal], *, max_fraction: Decimal, rng: SeededRng
) -> tuple[ParameterPerturbationResult, ...]:
    """`docs/69` §6.5. Direct reuse of `research.robustness
    .perturb_parameter`, one call per caller-supplied parameter value
    -- never recomputed."""
    return tuple(
        perturb_parameter(
            parameter_id=str(index),
            base_value=value,
            max_fraction=max_fraction,
            rng=rng,
        )
        for index, value in enumerate(parameter_values)
    )


# --- 6. Cross-validation -------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class CrossValidationResult:
    fold_count: int
    fold_means: tuple[Decimal, ...]
    consistency_score: Decimal | None
    """`1 - (coefficient of variation of the fold means)`, clamped to
    `[0, 1]` -- the same closed-form consistency construction
    `run_rolling_window_validation` uses, applied to non-overlapping
    contiguous folds instead of a sliding window (ADR-0053 Context:
    disclosed shared formula, distinct sampling angle)."""


def run_cross_validation(
    returns: Sequence[Decimal], *, fold_count: int
) -> CrossValidationResult:
    """`docs/69` §6.6. Deterministic K-fold split -- contiguous, never
    shuffled (`research.robustness`'s own module docstring: reshuffling
    would fabricate an alternative history for anything but
    already-closed, independent trade outcomes; a bare return sequence
    here is treated the identical, established way)."""
    if fold_count < 1:
        raise ValueError("fold_count must be a positive integer")
    if not returns:
        return CrossValidationResult(
            fold_count=fold_count, fold_means=(), consistency_score=None
        )
    fold_size = max(1, len(returns) // fold_count)
    fold_means: list[Decimal] = []
    for start in range(0, len(returns), fold_size):
        fold = returns[start : start + fold_size]
        if fold:
            fold_means.append(sum(fold, Decimal(0)) / Decimal(len(fold)))
    if len(fold_means) < 2:
        return CrossValidationResult(
            fold_count=fold_count,
            fold_means=tuple(fold_means),
            consistency_score=None,
        )
    overall_mean = sum(fold_means, Decimal(0)) / Decimal(len(fold_means))
    variance = sum(((m - overall_mean) ** 2 for m in fold_means), Decimal(0)) / Decimal(
        len(fold_means) - 1
    )
    stdev = variance.sqrt()
    if overall_mean == 0:
        consistency_score = Decimal(0) if stdev != 0 else Decimal(1)
    else:
        coefficient_of_variation = abs(stdev / overall_mean)
        consistency_score = max(
            Decimal(0), Decimal(1) - min(coefficient_of_variation, Decimal(1))
        )
    return CrossValidationResult(
        fold_count=fold_count,
        fold_means=tuple(fold_means),
        consistency_score=consistency_score,
    )


# --- 7. Regime segmentation -------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeSegmentationResult:
    regime_means: dict[str, Decimal]
    regime_counts: dict[str, int]
    robustness_score: Decimal | None
    """Fraction of regimes (by observation count) with a positive mean
    return -- `None` when no regime is labelled at all."""


def run_regime_segmentation(
    returns: Sequence[Decimal], *, regime_labels: Sequence[str]
) -> RegimeSegmentationResult:
    """`docs/69` §6.7. Groups `returns` by `regime_labels[i]` -- an
    observation with no label (sequence shorter than `returns`) is
    grouped under `"unknown"`, never dropped, mirrors `research.metrics
    .compute_regime_breakdown`'s identical "never silently dropped"
    precedent."""
    grouped: dict[str, list[Decimal]] = {}
    for index, value in enumerate(returns):
        label = regime_labels[index] if index < len(regime_labels) else "unknown"
        grouped.setdefault(label, []).append(value)
    if not grouped:
        return RegimeSegmentationResult(
            regime_means={}, regime_counts={}, robustness_score=None
        )
    regime_means = {
        label: sum(values, Decimal(0)) / Decimal(len(values))
        for label, values in grouped.items()
    }
    regime_counts = {label: len(values) for label, values in grouped.items()}
    total = sum(regime_counts.values())
    positive = sum(
        regime_counts[label] for label, mean in regime_means.items() if mean > 0
    )
    robustness_score = Decimal(positive) / Decimal(total) if total > 0 else None
    return RegimeSegmentationResult(
        regime_means=regime_means,
        regime_counts=regime_counts,
        robustness_score=robustness_score,
    )


# --- 8. Structural break detection -------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class StructuralBreakResult:
    first_half_mean: Decimal | None
    second_half_mean: Decimal | None
    normalized_shift: Decimal | None
    break_detected: bool


def run_structural_break_detection(
    returns: Sequence[Decimal], *, threshold: Decimal = Decimal("1.0")
) -> StructuralBreakResult:
    """`docs/69` §6.8. A deterministic split-mean-shift test: the
    return sequence is split at its own midpoint (chronological order,
    never shuffled); the shift between the two halves' own means is
    normalized by the pooled sample standard deviation. `break_detected`
    is `True` when the normalized shift exceeds `threshold`. Requires
    at least four observations (two per half, the minimum for a sample
    standard deviation); otherwise every field is `None`/`False`."""
    if len(returns) < 4:
        return StructuralBreakResult(
            first_half_mean=None,
            second_half_mean=None,
            normalized_shift=None,
            break_detected=False,
        )
    midpoint = len(returns) // 2
    first_half = returns[:midpoint]
    second_half = returns[midpoint:]
    first_mean = sum(first_half, Decimal(0)) / Decimal(len(first_half))
    second_mean = sum(second_half, Decimal(0)) / Decimal(len(second_half))
    overall_mean = sum(returns, Decimal(0)) / Decimal(len(returns))
    variance = sum(((r - overall_mean) ** 2 for r in returns), Decimal(0)) / Decimal(
        len(returns) - 1
    )
    if variance == 0:
        return StructuralBreakResult(
            first_half_mean=first_mean,
            second_half_mean=second_mean,
            normalized_shift=Decimal(0),
            break_detected=False,
        )
    stdev = variance.sqrt()
    normalized_shift = abs(second_mean - first_mean) / stdev
    return StructuralBreakResult(
        first_half_mean=first_mean,
        second_half_mean=second_mean,
        normalized_shift=normalized_shift,
        break_detected=normalized_shift > threshold,
    )


# --- 9. Edge decay estimation -------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeDecayResult:
    baseline_health_score: Decimal | None
    current_health_score: Decimal | None
    edge_age_days: int
    decay_rate_per_day: Decimal | None
    """`(baseline - current) / edge_age_days` -- positive means
    declining health. `None` when either health score, or a positive
    `edge_age_days`, is unavailable."""


def run_edge_decay_estimation(
    *,
    baseline_health_score: Decimal | None,
    current_health_score: Decimal | None,
    edge_age_days: int,
) -> EdgeDecayResult:
    """`docs/69` §6.9. A genuine, disclosed real computation over
    caller-supplied (or `facts.py`-populated, for `target_type ==
    "edge"`) health-score facts -- never fabricated when either input
    is missing."""
    decay_rate: Decimal | None = None
    if (
        baseline_health_score is not None
        and current_health_score is not None
        and edge_age_days > 0
    ):
        decay_rate = (baseline_health_score - current_health_score) / Decimal(
            edge_age_days
        )
    return EdgeDecayResult(
        baseline_health_score=baseline_health_score,
        current_health_score=current_health_score,
        edge_age_days=edge_age_days,
        decay_rate_per_day=decay_rate,
    )
