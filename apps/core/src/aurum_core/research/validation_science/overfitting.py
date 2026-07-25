"""Deterministic, seeded overfitting analysis (`docs/69` §10, ADR-0053)
-- five named metrics. `Probability of Backtest Overfitting` and
`Deflated Sharpe Ratio` are disclosed, closed-form *simplifications* of
their literature namesakes (Bailey & Lopez de Prado): the full
Combinatorially-Symmetric Cross-Validation (CSCV) procedure behind PBO
requires many independently-generated trial return paths, and the full
Deflated Sharpe Ratio requires the normal quantile function `Φ⁻¹`,
which this platform's `Decimal`-only, float-free arithmetic
(ADR-0003/ADR-0010) has no correctly-rounded implementation of -- each
simplification is disclosed on its own function, never silently
presented as the literal textbook formula. `White's Reality Check` is
computed for real via seeded bootstrap (the platform's own established
`SeededRng.choices_with_replacement` primitive, `research.robustness`'s
own precedent). `Edge Stability Index` reuses `scientific_tests
.run_rolling_window_validation` directly -- not recomputed. `Parameter
Stability Score` reuses the same coefficient-of-variation-based
stability construction `scientific_tests.run_rolling_window_validation`/
`run_cross_validation` already use (ADR-0053 Context: disclosed shared
formula, applied to the caller's own near-optimal parameter set instead
of a return series -- `research.robustness.perturb_parameter`'s own
"plateaus, not peaks" precedent, docs/15 §5.3).
"""

from collections.abc import Sequence
from decimal import Decimal

from aurum_core.common.rng import SeededRng
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.metrics import (
    compute_sharpe_ratio as _compute_sharpe_ratio,
)
from aurum_core.research.validation_science.scientific_tests import (
    run_rolling_window_validation as _run_rolling_window_validation,
)

KNOWN_OVERFITTING_METRIC_TYPES: frozenset[str] = frozenset(
    {
        "probability_of_backtest_overfitting",
        "deflated_sharpe_ratio",
        "whites_reality_check",
        "edge_stability_index",
        "parameter_stability_score",
    }
)
"""The instruction's own five named overfitting metrics."""

_STABILITY_MIN_N = 2
_EDGE_STABILITY_WINDOW_FRACTION = Decimal("0.25")


def compute_probability_of_backtest_overfitting(
    evidence: ValidationEvidenceInput,
) -> Decimal | None:
    """Disclosed degradation-based proxy (module docstring): the
    fraction of in-sample Sharpe lost out-of-sample, clamped to
    `[0, 1]`. `None` when either series is too short for a Sharpe
    ratio, or the in-sample Sharpe is not positive (no in-sample edge
    exists for the study to have overfit to)."""
    is_sharpe = _compute_sharpe_ratio(evidence.in_sample_returns)
    oos_sharpe = _compute_sharpe_ratio(evidence.out_of_sample_returns)
    if is_sharpe is None or oos_sharpe is None or is_sharpe <= 0:
        return None
    degradation = (is_sharpe - oos_sharpe) / is_sharpe
    return min(max(degradation, Decimal(0)), Decimal(1))


def compute_deflated_sharpe_ratio(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Disclosed variance-inflation-only simplification (module
    docstring): the in-sample Sharpe ratio divided by `sqrt(trial_count)`
    -- a closed-form multiplicity deflation, the same direction of
    correction `bias.detect_multiple_testing`'s Bonferroni adjustment
    applies, without requiring a normal quantile function. `None` when
    the in-sample Sharpe ratio itself is undefined."""
    sharpe = _compute_sharpe_ratio(evidence.in_sample_returns)
    if sharpe is None:
        return None
    trial_count = Decimal(max(evidence.trial_count, 1))
    return sharpe / trial_count.sqrt()


def compute_whites_reality_check(
    returns: Sequence[Decimal], *, rng: SeededRng, trial_count: int = 1000
) -> Decimal | None:
    """A real, seeded bootstrap test of the null hypothesis "this
    strategy has no genuine edge": `returns` is demeaned (forcing the
    null world's own sample mean to exactly zero), then resampled with
    replacement `trial_count` times via `SeededRng
    .choices_with_replacement` (`research.robustness`'s own established
    bootstrap primitive); the reported value is the fraction of those
    null-world resample means that reach or exceed the *actual*
    observed mean -- a low value means the observed edge is unlikely to
    have arisen by chance alone. `None` for an empty sequence."""
    if not returns:
        return None
    observed_mean = sum(returns, Decimal(0)) / Decimal(len(returns))
    demeaned = tuple(r - observed_mean for r in returns)
    exceed_count = 0
    for _ in range(trial_count):
        resample = rng.choices_with_replacement(demeaned, len(demeaned))
        resample_mean = sum(resample, Decimal(0)) / Decimal(len(resample))
        if resample_mean >= observed_mean:
            exceed_count += 1
    return Decimal(exceed_count) / Decimal(trial_count)


def compute_edge_stability_index(returns: Sequence[Decimal]) -> Decimal | None:
    """Direct reuse of `scientific_tests.run_rolling_window_validation`
    -- never recomputed. Window size is a fixed quarter of the sample
    (minimum one observation)."""
    if not returns:
        return None
    window_size = max(1, int(len(returns) * _EDGE_STABILITY_WINDOW_FRACTION))
    result = _run_rolling_window_validation(returns, window_size=window_size)
    return result.stability_score


def compute_parameter_stability_score(
    parameter_values: Sequence[Decimal],
) -> Decimal | None:
    """`1 - (coefficient of variation of parameter_values)`, clamped to
    `[0, 1]` -- the same closed-form consistency construction
    `scientific_tests.run_rolling_window_validation`/`run_cross_validation`
    already use (module docstring), applied to the caller's own
    near-optimal parameter set: a tightly clustered set (a "plateau")
    scores near `1`; a widely dispersed set (a narrow "peak") scores
    near `0`. `None` below two values."""
    if len(parameter_values) < _STABILITY_MIN_N:
        return None
    mean = sum(parameter_values, Decimal(0)) / Decimal(len(parameter_values))
    variance = sum(((v - mean) ** 2 for v in parameter_values), Decimal(0)) / Decimal(
        len(parameter_values) - 1
    )
    stdev = variance.sqrt()
    if mean == 0:
        return Decimal(0) if stdev != 0 else Decimal(1)
    coefficient_of_variation = abs(stdev / mean)
    return max(Decimal(0), Decimal(1) - min(coefficient_of_variation, Decimal(1)))


def compute_all_overfitting_metrics(
    evidence: ValidationEvidenceInput, *, rng: SeededRng
) -> dict[str, Decimal | None]:
    """`docs/69` §10. Always all five named metrics, computed over
    `evidence`."""
    return {
        "probability_of_backtest_overfitting": compute_probability_of_backtest_overfitting(
            evidence
        ),
        "deflated_sharpe_ratio": compute_deflated_sharpe_ratio(evidence),
        "whites_reality_check": compute_whites_reality_check(
            evidence.in_sample_returns, rng=rng
        ),
        "edge_stability_index": compute_edge_stability_index(
            evidence.in_sample_returns
        ),
        "parameter_stability_score": compute_parameter_stability_score(
            evidence.parameter_values
        ),
    }
