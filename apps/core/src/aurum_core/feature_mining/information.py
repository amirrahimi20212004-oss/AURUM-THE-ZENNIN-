"""Information Theory features (Milestone 21). Same disclosure as
`entropy.py`: the task brief's "Initial Feature Library" section does
not enumerate concrete Information-Theory features, but "Feature
Categories" requires this module to support the category — this file
fulfils that with one genuinely working, purely descriptive baseline.

**Return Autocorrelation is a classical, closed-form statistic**
quantifying serial dependency in a return series — it measures whether
the past statistically informs the present, in the information-theory
sense of "information content," without predicting a direction or
generating a signal (task brief's own explicit "Do not implement
predictive logic")."""

from __future__ import annotations

from decimal import Decimal

from aurum_core.feature_mining.categories import FeatureCategory
from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    RawFeatureOutcome,
)
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import Feature, register_feature
from aurum_core.feature_mining.statistics import rolling_mean

_CATEGORY: FeatureCategory = "information_theory"

DEFAULT_WINDOW = 20


def compute_return_autocorrelation(
    context: FeatureComputationContext, *, window: int = DEFAULT_WINDOW
) -> RawFeatureOutcome:
    """Lag-1 autocorrelation: `sum((r_t - mean)*(r_t-1 - mean)) /
    sum((r_t - mean)^2)` over the trailing `window` returns. `None`
    (`UNAVAILABLE`) below three returns (two lagged pairs) or when the
    denominator is zero (a flat return series has no defined
    autocorrelation)."""
    relevant = context.bars[-(window + 1) :]
    returns = [
        (relevant[i].close - relevant[i - 1].close) / relevant[i - 1].close
        for i in range(1, len(relevant))
        if relevant[i - 1].close != 0
    ]
    if len(returns) < 3:
        return (None, "UNAVAILABLE", ("fewer than 3 return observations",))
    mean = rolling_mean(returns)
    assert mean is not None
    numerator = sum(
        ((returns[i] - mean) * (returns[i - 1] - mean) for i in range(1, len(returns))),
        Decimal(0),
    )
    denominator = sum(((r - mean) ** 2 for r in returns), Decimal(0))
    if denominator == 0:
        return (None, "UNAVAILABLE", ("zero variance in return series",))
    return (numerator / denominator, "OK", ())


def _register_v1() -> None:
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-INFO-001",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Return Autocorrelation (lag-1) over the trailing {DEFAULT_WINDOW} "
                    f"bars' simple returns."
                ),
                warmup_length=DEFAULT_WINDOW + 1,
                required_inputs=("close",),
            ),
            compute=lambda ctx: compute_return_autocorrelation(
                ctx, window=DEFAULT_WINDOW
            ),
        )
    )


_register_v1()
