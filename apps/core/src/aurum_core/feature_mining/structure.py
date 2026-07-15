"""Market Structure features (Milestone 21 task brief "Initial Feature
Library / Market Structure"): Range Percentile — one feature, exactly
as named. Deliberately minimal: this module is `intelligence.structure`'s
own independent, quarantined research-namespace counterpart (see
`docs/35` §import-boundary) — it does not attempt swing-point detection
or any of `intelligence.structure`'s own confirmed-swing/leg-geometry
concepts, which require a materially more involved, stateful algorithm
than a single-milestone baseline warrants.
"""

from __future__ import annotations

from aurum_core.feature_mining.categories import FeatureCategory
from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    RawFeatureOutcome,
)
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import Feature, register_feature
from aurum_core.feature_mining.statistics import percentile_rank

_CATEGORY: FeatureCategory = "market_structure"

DEFAULT_WINDOW = 20


def compute_range_percentile(
    context: FeatureComputationContext, *, window: int = DEFAULT_WINDOW
) -> RawFeatureOutcome:
    relevant = context.bars[-window:]
    ranges = [bar.high - bar.low for bar in relevant]
    value = percentile_rank(ranges, ranges[-1])
    if value is None:
        return (None, "UNAVAILABLE", ("empty window",))
    return (value, "OK", ())


def _register_v1() -> None:
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-STRUCT-001",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Range Percentile: the percentile (0-100) at which the current "
                    f"bar's range (high-low) sits within the trailing {DEFAULT_WINDOW} "
                    f"bars' own ranges."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("high", "low"),
            ),
            compute=lambda ctx: compute_range_percentile(ctx, window=DEFAULT_WINDOW),
        )
    )


_register_v1()
