"""Momentum features (Milestone 21 task brief "Initial Feature Library /
Momentum"): Rate of Change, Log Returns, Momentum — three features,
exactly as named. Purely descriptive measurements of already-realised
price change; never a predictive claim (P-14) and never a trade
signal (task brief's own explicit prohibition).
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.feature_mining.categories import FeatureCategory
from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    RawFeatureOutcome,
)
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import Feature, register_feature

_CATEGORY: FeatureCategory = "momentum"

DEFAULT_WINDOW = 10


def compute_rate_of_change(
    context: FeatureComputationContext, *, window: int = DEFAULT_WINDOW
) -> RawFeatureOutcome:
    current = context.bars[-1].close
    reference = context.bars[-(window + 1)].close
    if reference == 0:
        return (None, "UNAVAILABLE", ("reference close is zero",))
    return (((current - reference) / reference) * Decimal(100), "OK", ())


def compute_log_returns(context: FeatureComputationContext) -> RawFeatureOutcome:
    current, previous = context.bars[-1].close, context.bars[-2].close
    if current <= 0 or previous <= 0:
        return (None, "UNAVAILABLE", ("close must be positive to take a logarithm",))
    return ((current / previous).ln(), "OK", ())


def compute_momentum(
    context: FeatureComputationContext, *, window: int = DEFAULT_WINDOW
) -> RawFeatureOutcome:
    current = context.bars[-1].close
    reference = context.bars[-(window + 1)].close
    return (current - reference, "OK", ())


def _register_v1() -> None:
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-MOM-001",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Rate of Change: (close_t - close_t-{DEFAULT_WINDOW}) / "
                    f"close_t-{DEFAULT_WINDOW} * 100."
                ),
                warmup_length=DEFAULT_WINDOW + 1,
                required_inputs=("close",),
            ),
            compute=lambda ctx: compute_rate_of_change(ctx, window=DEFAULT_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-MOM-002",
                version="v1",
                category=_CATEGORY,
                description="Log Returns: ln(close_t / close_t-1), single-period.",
                warmup_length=2,
                required_inputs=("close",),
            ),
            compute=compute_log_returns,
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-MOM-003",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Momentum: close_t - close_t-{DEFAULT_WINDOW} (raw price "
                    f"difference, distinct from Rate of Change's percentage form)."
                ),
                warmup_length=DEFAULT_WINDOW + 1,
                required_inputs=("close",),
            ),
            compute=lambda ctx: compute_momentum(ctx, window=DEFAULT_WINDOW),
        )
    )


_register_v1()
