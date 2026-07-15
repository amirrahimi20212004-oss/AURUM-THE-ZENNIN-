"""Liquidity features (Milestone 21 task brief "Initial Feature Library
/ Liquidity"): Spread, VWAP Distance — two features, exactly as named.

**Spread is a pass-through, never a fabricated estimate**: no confirmed
bid/ask feed exists for this platform (the same gap
`execution_analysis.models`'s own module docstring discloses for cost
data) — `MarketBar.spread` is optional, and this feature reports it
honestly `UNAVAILABLE` when absent rather than inferring one from
high/low range or any other proxy.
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

_CATEGORY: FeatureCategory = "liquidity"

DEFAULT_VWAP_WINDOW = 20


def compute_spread(context: FeatureComputationContext) -> RawFeatureOutcome:
    spread = context.bars[-1].spread
    if spread is None:
        return (None, "UNAVAILABLE", ("no spread supplied on the latest bar",))
    return (spread, "OK", ())


def compute_vwap_distance(
    context: FeatureComputationContext, *, window: int = DEFAULT_VWAP_WINDOW
) -> RawFeatureOutcome:
    relevant = context.bars[-window:]
    if any(bar.volume is None for bar in relevant):
        return (None, "UNAVAILABLE", ("volume missing on at least one bar in window",))
    total_volume = sum(
        (bar.volume for bar in relevant if bar.volume is not None), Decimal(0)
    )
    if total_volume == 0:
        return (None, "UNAVAILABLE", ("total volume in window is zero",))
    weighted_sum = sum(
        (
            ((bar.high + bar.low + bar.close) / Decimal(3)) * bar.volume
            for bar in relevant
            if bar.volume is not None
        ),
        Decimal(0),
    )
    vwap = weighted_sum / total_volume
    if vwap == 0:
        return (None, "UNAVAILABLE", ("VWAP is zero",))
    current_close = relevant[-1].close
    return ((current_close - vwap) / vwap, "OK", ())


def _register_v1() -> None:
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-LIQ-001",
                version="v1",
                category=_CATEGORY,
                description="Spread: the latest bar's own bid/ask spread, pass-through.",
                warmup_length=1,
                required_inputs=("spread",),
            ),
            compute=compute_spread,
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-LIQ-002",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"VWAP Distance: (close_t - VWAP) / VWAP, where VWAP is the "
                    f"volume-weighted average typical price ((high+low+close)/3) over "
                    f"the trailing {DEFAULT_VWAP_WINDOW} bars."
                ),
                warmup_length=DEFAULT_VWAP_WINDOW,
                required_inputs=("high", "low", "close", "volume"),
            ),
            compute=lambda ctx: compute_vwap_distance(ctx, window=DEFAULT_VWAP_WINDOW),
        )
    )


_register_v1()
