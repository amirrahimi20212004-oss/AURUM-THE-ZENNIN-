"""Deterministic feature-importance evaluation (Milestone 20 task brief
"Feature Importance"): Information Coefficient, Mutual Information,
Conditional Expectancy, Bin Analysis, Feature Stability, Regime
Dependence, Time Stability, Cross-Instrument Stability -- explicitly
**not** machine-learning feature importance (no gradient boosting
splits, no permutation-importance-over-a-fitted-model, no SHAP; every
statistic below is a closed-form reduction over `FeatureExperiment.
samples`, exactly like `research.metrics`/`edge.metrics`).

Every function operates over a `FeatureExperiment` and a `feature_id`
drawn from that experiment's own `feature_ids` -- never a feature this
module invents or fetches itself (`feature_experiments.py`'s own
"vocabulary, not detector" discipline, applied here to *evaluating* a
feature rather than defining one).

`None` is returned, never a fabricated number, whenever a statistic is
undefined for the given sample (fewer than two observations, zero
variance, too few distinct buckets) -- the same "never compute a metric
from insufficient evidence" discipline (P-11/P-14) every other metrics
module in this platform already follows.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.discovery.feature_experiments import FeatureExperiment, FeatureSample

_SAMPLE_STDEV_MIN_N = 2
_LN2 = Decimal(2).ln()


def _require_feature_id(experiment: FeatureExperiment, feature_id: str) -> None:
    if feature_id not in experiment.feature_ids:
        raise ValueError(
            f"feature_id {feature_id!r} is not one of this experiment's own "
            f"feature_ids {experiment.feature_ids}"
        )


def _rank(values: Sequence[Decimal]) -> list[Decimal]:
    """1-indexed ranks, average rank assigned across ties -- the
    standard tie-handling convention that keeps a Pearson correlation of
    ranks equivalent to Spearman's rank correlation even with repeated
    values."""
    n = len(values)
    order = sorted(range(n), key=lambda i: values[i])
    ranks = [Decimal(0)] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[order[j + 1]] == values[order[i]]:
            j += 1
        average_rank = Decimal(i + j + 2) / Decimal(2)
        for k in range(i, j + 1):
            ranks[order[k]] = average_rank
        i = j + 1
    return ranks


def _pearson_correlation(
    xs: Sequence[Decimal], ys: Sequence[Decimal]
) -> Decimal | None:
    n = len(xs)
    if n < _SAMPLE_STDEV_MIN_N:
        return None
    mean_x = sum(xs, Decimal(0)) / Decimal(n)
    mean_y = sum(ys, Decimal(0)) / Decimal(n)
    covariance = sum(
        ((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True)), Decimal(0)
    )
    variance_x = sum(((x - mean_x) ** 2 for x in xs), Decimal(0))
    variance_y = sum(((y - mean_y) ** 2 for y in ys), Decimal(0))
    if variance_x == 0 or variance_y == 0:
        return None
    return covariance / (variance_x.sqrt() * variance_y.sqrt())


def _information_coefficient_over(
    samples: Sequence[FeatureSample], *, feature_id: str
) -> Decimal | None:
    """Spearman rank correlation between a feature's value and the
    realised outcome -- the standard "Information Coefficient" of
    quantitative research, computed here as a Pearson correlation of
    ranks (`_rank`), never fit or optimised."""
    if len(samples) < _SAMPLE_STDEV_MIN_N:
        return None
    feature_values = [s.feature_values[feature_id] for s in samples]
    outcomes = [s.outcome_r for s in samples]
    return _pearson_correlation(_rank(feature_values), _rank(outcomes))


def compute_information_coefficient(
    experiment: FeatureExperiment, *, feature_id: str
) -> Decimal | None:
    _require_feature_id(experiment, feature_id)
    return _information_coefficient_over(experiment.samples, feature_id=feature_id)


def compute_information_coefficient_over_samples(
    samples: Sequence[FeatureSample], *, feature_id: str
) -> Decimal | None:
    """Public entry point for callers holding a raw sample list rather
    than a full `FeatureExperiment` (`discovery.validation`'s
    cross-timeframe/permutation-testing methods, which group or reshuffle
    samples outside any one experiment's own bookkeeping)."""
    return _information_coefficient_over(samples, feature_id=feature_id)


def _bucket_label(value: Decimal, *, bucket_width: Decimal) -> str:
    """Floor-bucketed label -- identical convention to `research.metrics.
    compute_r_multiple_distribution`: each bucket's own lower bound as a
    decimal string, stable and sortable as text."""
    bucket_index = (value / bucket_width).to_integral_value(rounding="ROUND_FLOOR")
    return str(bucket_index * bucket_width)


@dataclass(frozen=True, slots=True, kw_only=True)
class BinResult:
    bucket_label: str
    sample_count: int
    mean_outcome_r: Decimal
    win_rate: Decimal | None


def compute_bin_analysis(
    experiment: FeatureExperiment,
    *,
    feature_id: str,
    bucket_width: Decimal = Decimal("1"),
) -> tuple[BinResult, ...]:
    """Task brief "Bin Analysis": a deterministic histogram of realised
    outcomes, grouped by which fixed-width bucket the feature's own
    value fell into -- no assumption that the relationship is linear
    (unlike `compute_information_coefficient`), just an honest count and
    mean per bucket."""
    _require_feature_id(experiment, feature_id)
    if bucket_width <= 0:
        raise ValueError("bucket_width must be positive")
    buckets: dict[str, list[Decimal]] = {}
    for sample in experiment.samples:
        label = _bucket_label(
            sample.feature_values[feature_id], bucket_width=bucket_width
        )
        buckets.setdefault(label, []).append(sample.outcome_r)
    results = []
    for label, outcomes in sorted(buckets.items(), key=lambda kv: Decimal(kv[0])):
        wins = sum(1 for r in outcomes if r > 0)
        results.append(
            BinResult(
                bucket_label=label,
                sample_count=len(outcomes),
                mean_outcome_r=sum(outcomes, Decimal(0)) / Decimal(len(outcomes)),
                win_rate=(Decimal(wins) / Decimal(len(outcomes)) if outcomes else None),
            )
        )
    return tuple(results)


def compute_conditional_expectancy(
    experiment: FeatureExperiment,
    *,
    feature_id: str,
    bucket_width: Decimal = Decimal("1"),
) -> dict[str, Decimal]:
    """Task brief "Conditional Expectancy": mean realised outcome given
    the feature fell into each bucket -- derived from `compute_bin_analysis`,
    never a second, independent computation that could silently drift
    from it."""
    return {
        b.bucket_label: b.mean_outcome_r
        for b in compute_bin_analysis(
            experiment, feature_id=feature_id, bucket_width=bucket_width
        )
    }


def compute_mutual_information_bits(
    experiment: FeatureExperiment,
    *,
    feature_id: str,
    feature_bucket_width: Decimal = Decimal("1"),
    outcome_bucket_width: Decimal = Decimal("0.5"),
) -> Decimal | None:
    """Task brief "Mutual Information" -- **not** a machine-learning
    method: classical empirical mutual information between the feature's
    own bucket and the outcome's own bucket,
    `sum(p(x,y) * log2(p(x,y) / (p(x)*p(y))))`, both discretised by fixed
    -width bucketing (identical scheme to `compute_bin_analysis`). Uses
    `Decimal.ln()` throughout (never `float`/`math.log`, ADR-0003/
    ADR-0010) -- `log2(z) = ln(z) / ln(2)`. `None` with fewer than two
    distinct buckets on either axis (no variation to measure information
    against)."""
    _require_feature_id(experiment, feature_id)
    if feature_bucket_width <= 0 or outcome_bucket_width <= 0:
        raise ValueError("bucket widths must be positive")
    samples = experiment.samples
    total = len(samples)
    if total == 0:
        return None

    joint_counts: dict[tuple[str, str], int] = {}
    x_counts: dict[str, int] = {}
    y_counts: dict[str, int] = {}
    for sample in samples:
        x_label = _bucket_label(
            sample.feature_values[feature_id], bucket_width=feature_bucket_width
        )
        y_label = _bucket_label(sample.outcome_r, bucket_width=outcome_bucket_width)
        joint_counts[(x_label, y_label)] = joint_counts.get((x_label, y_label), 0) + 1
        x_counts[x_label] = x_counts.get(x_label, 0) + 1
        y_counts[y_label] = y_counts.get(y_label, 0) + 1

    if len(x_counts) < 2 or len(y_counts) < 2:
        return None

    mutual_information = Decimal(0)
    total_decimal = Decimal(total)
    for (x_label, y_label), joint_count in joint_counts.items():
        p_xy = Decimal(joint_count) / total_decimal
        p_x = Decimal(x_counts[x_label]) / total_decimal
        p_y = Decimal(y_counts[y_label]) / total_decimal
        mutual_information += p_xy * ((p_xy / (p_x * p_y)).ln() / _LN2)
    return mutual_information


def compute_feature_stability(
    experiment: FeatureExperiment, *, feature_id: str
) -> Decimal | None:
    """Task brief "Feature Stability": splits the experiment's samples
    into chronological halves (by `observed_at`) and compares each
    half's own Information Coefficient. This module's own definition
    (disclosed, arbitrary but fixed, the same convention `edge.metrics`'
    composite scores already use): `max(0, 1 - abs(ic_first - ic_second)
    / 2)` -- a Spearman correlation's own range is `[-1, 1]`, so `2` is
    the largest possible disagreement between two halves. `None` when
    either half has fewer than two samples or an undefined IC."""
    _require_feature_id(experiment, feature_id)
    ordered = sorted(experiment.samples, key=lambda s: s.observed_at)
    midpoint = len(ordered) // 2
    first_half, second_half = ordered[:midpoint], ordered[midpoint:]
    ic_first = _information_coefficient_over(first_half, feature_id=feature_id)
    ic_second = _information_coefficient_over(second_half, feature_id=feature_id)
    if ic_first is None or ic_second is None:
        return None
    return max(Decimal(0), Decimal(1) - abs(ic_first - ic_second) / Decimal(2))


def group_samples_by(
    experiment: FeatureExperiment, *, key: str
) -> dict[str, list[FeatureSample]]:
    groups: dict[str, list[FeatureSample]] = {}
    for sample in experiment.samples:
        label = getattr(sample, key)
        label = label if label is not None else "unknown"
        groups.setdefault(label, []).append(sample)
    return groups


def compute_regime_dependence(
    experiment: FeatureExperiment, *, feature_id: str
) -> dict[str, Decimal | None]:
    """Task brief "Regime Dependence": the Information Coefficient
    computed independently within each `FeatureSample.regime` group
    (`"unknown"` for samples with no recorded regime, never silently
    dropped) -- large disagreement across regimes means the feature's
    apparent edge is regime-specific, not universal."""
    _require_feature_id(experiment, feature_id)
    return {
        label: _information_coefficient_over(group, feature_id=feature_id)
        for label, group in group_samples_by(experiment, key="regime").items()
    }


def compute_cross_instrument_stability(
    experiment: FeatureExperiment, *, feature_id: str
) -> dict[str, Decimal | None]:
    """Task brief "Cross-Instrument Stability": the Information
    Coefficient computed independently within each
    `FeatureSample.instrument_class` group. Version 1's instrument scope
    (`discovery.vocabulary.ALL_INSTRUMENT_CLASSES`) already constrains
    which labels can appear here (enforced at `FeatureSample`
    construction, not re-checked in this module)."""
    _require_feature_id(experiment, feature_id)
    return {
        label: _information_coefficient_over(group, feature_id=feature_id)
        for label, group in group_samples_by(experiment, key="instrument_class").items()
    }


def compute_time_stability(
    experiment: FeatureExperiment, *, feature_id: str, fold_count: int = 3
) -> Decimal | None:
    """Task brief "Time Stability": splits the experiment's samples into
    `fold_count` chronologically contiguous folds (by `observed_at`) and
    reports how much the Information Coefficient varies across them.
    This module's own definition: `max(0, 1 - (max(fold_ic) -
    min(fold_ic)) / 2)`, the same disclosed range-based convention
    `compute_feature_stability` uses for two folds, generalised to `n`.
    `None` with fewer than two folds producing a computable IC."""
    _require_feature_id(experiment, feature_id)
    if fold_count < 2:
        raise ValueError("fold_count must be >= 2")
    ordered = sorted(experiment.samples, key=lambda s: s.observed_at)
    n = len(ordered)
    if n == 0:
        return None
    fold_size = max(1, n // fold_count)
    fold_ics: list[Decimal] = []
    for start in range(0, n, fold_size):
        fold = ordered[start : start + fold_size]
        ic = _information_coefficient_over(fold, feature_id=feature_id)
        if ic is not None:
            fold_ics.append(ic)
    if len(fold_ics) < _SAMPLE_STDEV_MIN_N:
        return None
    return max(Decimal(0), Decimal(1) - (max(fold_ics) - min(fold_ics)) / Decimal(2))
