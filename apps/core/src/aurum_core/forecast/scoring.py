"""Distributional scoring — the three metrics the platform did not have.

**What already exists, and is deliberately not reimplemented here.**
`edge.calibration` computes Brier score, expected and maximum calibration
error, reliability buckets, calibration ratio and both probability and
confidence drift, over `EdgeObservation`s, and 166 tests cover it. Every
one of those is a **binary** statistic — win or loss — and every one
remains the single source of truth for binary calibration.

This module adds only what is missing, and what is missing is exactly the
**distributional** half: metrics that score a whole probability vector
rather than one probability of one binary event. `probability.calibration`
already established the pattern for the other direction — a thin
re-export with a written rationale rather than a second implementation —
and this module is its mirror: new metrics, no duplication.

* **Log loss** — the proper scoring rule for a categorical forecast.
  Penalises confident wrongness far harder than Brier does.
* **CRPS** — the distributional generalisation of Brier, over an ordered
  outcome space. Meaningful only when outcomes have an order (magnitude
  buckets, direction with a neutral middle); refused otherwise rather
  than silently computing a number that depends on dict insertion order.
* **PIT** — the probability integral transform. Under a well-calibrated
  forecaster the PIT values of many forecasts are uniform on `[0, 1]`;
  systematic deviation is the signature of a mis-shaped distribution
  rather than a merely inaccurate one.

Exact `Decimal` arithmetic, except where a logarithm is unavoidable.
"""

from __future__ import annotations

import math
from decimal import Decimal

from aurum_core.forecast.models import Forecast, Resolution

LOG_LOSS_CLAMP = Decimal("0.000001")
"""A forecast assigning probability zero to what then happened has
infinite log loss. Clamping keeps the metric finite and comparable.
**This is a real limitation, disclosed rather than hidden**: a producer
that says "impossible" and is wrong is capped at the clamp's penalty
instead of being penalised without bound. Callers comparing producers
that differ in how often they assign zero should read the clamp count,
not only the mean."""


class ScoringError(ValueError):
    """A score was requested that cannot be honestly computed."""


def _observed(forecast: Forecast, resolution: Resolution) -> str:
    if resolution.forecast_id != forecast.forecast_id:
        raise ScoringError("resolution does not belong to this forecast")
    if resolution.outcome != "resolved":
        raise ScoringError(
            "an unresolvable forecast has no score; it is counted, not scored"
        )
    observed = resolution.observed_outcome or ""
    if observed not in forecast.probabilities:
        raise ScoringError(
            f"observed outcome {observed!r} is not among the forecast's own outcomes "
            f"{sorted(forecast.probabilities)}; the forecast did not cover what happened"
        )
    return observed


def compute_log_loss(forecast: Forecast, resolution: Resolution) -> Decimal:
    """`-ln p` for the probability assigned to what actually happened."""
    observed = _observed(forecast, resolution)
    p = max(forecast.probabilities[observed], LOG_LOSS_CLAMP)
    return Decimal(str(-math.log(float(p))))


def compute_multiclass_brier(forecast: Forecast, resolution: Resolution) -> Decimal:
    """Multi-class Brier: the summed squared error across every outcome.

    Reduces to `edge.calibration.compute_brier_score`'s binary form when
    the distribution has two outcomes, which is why that function stays
    the single source of truth for the binary case and this one is only
    reached for three or more.
    """
    observed = _observed(forecast, resolution)
    total = Decimal(0)
    for outcome, p in forecast.probabilities.items():
        realised = Decimal(1) if outcome == observed else Decimal(0)
        total += (p - realised) ** 2
    return total


def compute_crps(
    forecast: Forecast, resolution: Resolution, *, outcome_order: tuple[str, ...]
) -> Decimal:
    """CRPS over an explicitly ordered outcome space.

    `outcome_order` is required and must name exactly the forecast's own
    outcomes. It is not inferred: dict order would make the metric depend
    on how a producer happened to build its distribution, and sorting
    alphabetically would put `"large"` before `"small"`. An ordering that
    matters must be stated by the caller who knows it.
    """
    observed = _observed(forecast, resolution)
    if set(outcome_order) != set(forecast.probabilities):
        raise ScoringError(
            "outcome_order must name exactly the forecast's outcomes; got "
            f"{sorted(outcome_order)} against {sorted(forecast.probabilities)}"
        )
    if len(outcome_order) < 2:
        raise ScoringError("CRPS needs at least two ordered outcomes")
    total = Decimal(0)
    cumulative_forecast = Decimal(0)
    cumulative_observed = Decimal(0)
    for outcome in outcome_order:
        cumulative_forecast += forecast.probabilities[outcome]
        if outcome == observed:
            cumulative_observed = Decimal(1)
        total += (cumulative_forecast - cumulative_observed) ** 2
    return total


def compute_pit(
    forecast: Forecast, resolution: Resolution, *, outcome_order: tuple[str, ...]
) -> Decimal:
    """Probability integral transform value for one resolved forecast.

    For a discrete distribution the PIT is randomised in the literature to
    achieve exact uniformity. **This implementation does not randomise**,
    because randomising would make the platform's own scoring
    non-deterministic, which costs more than the residual lumpiness is
    worth. It returns the midpoint of the probability interval the
    observed outcome occupies — the standard deterministic substitute —
    and a uniformity test over these values is therefore approximate for
    coarse distributions and accurate for fine ones.
    """
    observed = _observed(forecast, resolution)
    if set(outcome_order) != set(forecast.probabilities):
        raise ScoringError("outcome_order must name exactly the forecast's outcomes")
    below = Decimal(0)
    for outcome in outcome_order:
        if outcome == observed:
            return below + forecast.probabilities[outcome] / Decimal(2)
        below += forecast.probabilities[outcome]
    raise ScoringError("observed outcome not found in outcome_order")


def pit_histogram(values: list[Decimal], *, bucket_count: int = 10) -> list[int]:
    """Counts of PIT values per equal-width bucket over `[0, 1]`.

    A well-calibrated producer gives a flat histogram. A U shape means the
    distributions are too narrow, a hump means too wide, and a slope means
    biased. **This returns counts, never a verdict** — reading the shape is
    the researcher's job, in the same spirit as `edge.calibration`'s "no
    recommendations, only observations".
    """
    if bucket_count < 1:
        raise ScoringError("bucket_count must be at least 1")
    counts = [0] * bucket_count
    width = Decimal(1) / Decimal(bucket_count)
    for v in values:
        if v < 0 or v > 1:
            raise ScoringError(f"PIT value {v} outside [0, 1]")
        index = min(int(v / width), bucket_count - 1)
        counts[index] += 1
    return counts
