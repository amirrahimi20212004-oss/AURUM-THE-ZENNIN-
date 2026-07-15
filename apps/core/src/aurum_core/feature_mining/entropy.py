"""Entropy features (Milestone 21). The task brief's own "Initial
Feature Library" section does not enumerate concrete Entropy-category
features (only Volatility/Momentum/Statistics/Volume/Liquidity/Market
Structure/Temporal are named there), but the "Feature Categories"
section separately requires this module to "support deterministic
feature registration under categories including... Entropy" — this file
fulfils that with one genuinely working, honestly-scoped baseline
feature, going beyond the literal initial-library enumeration rather
than leaving the category an empty, untestable shell.

**Return Distribution Entropy** is a closed-form, non-machine-learning
statistic (task brief: "Machine-learning free") — Shannon entropy in
bits over a fixed-width bucketing of already-realised returns, computed
via `Decimal.ln()` (never `float`/`math.log`), mirroring `discovery.
feature_importance.compute_mutual_information_bits`'s own
"discretise, then apply Shannon's formula via Decimal.ln()" pattern —
independently reimplemented here (no import path to `discovery`
exists or should)."""

from __future__ import annotations

from decimal import Decimal

from aurum_core.feature_mining.categories import FeatureCategory
from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    RawFeatureOutcome,
)
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import Feature, register_feature

_CATEGORY: FeatureCategory = "entropy"

DEFAULT_WINDOW = 20
DEFAULT_BUCKET_WIDTH = Decimal("0.001")
_LN2 = Decimal(2).ln()


def _bucket_label(value: Decimal, *, bucket_width: Decimal) -> Decimal:
    return (value / bucket_width).to_integral_value(
        rounding="ROUND_FLOOR"
    ) * bucket_width


def compute_return_distribution_entropy(
    context: FeatureComputationContext,
    *,
    window: int = DEFAULT_WINDOW,
    bucket_width: Decimal = DEFAULT_BUCKET_WIDTH,
) -> RawFeatureOutcome:
    relevant = context.bars[-(window + 1) :]
    returns = [
        (relevant[i].close - relevant[i - 1].close) / relevant[i - 1].close
        for i in range(1, len(relevant))
        if relevant[i - 1].close != 0
    ]
    if len(returns) < 2:
        return (None, "UNAVAILABLE", ("fewer than 2 return observations",))
    counts: dict[Decimal, int] = {}
    for r in returns:
        label = _bucket_label(r, bucket_width=bucket_width)
        counts[label] = counts.get(label, 0) + 1
    n = Decimal(len(returns))
    entropy_bits = Decimal(0)
    for count in counts.values():
        probability = Decimal(count) / n
        entropy_bits -= probability * (probability.ln() / _LN2)
    return (entropy_bits, "OK", ())


def _register_v1() -> None:
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-ENT-001",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Return Distribution Entropy: Shannon entropy (bits) of simple "
                    f"returns over the trailing {DEFAULT_WINDOW} bars, discretised into "
                    f"fixed-width buckets of {DEFAULT_BUCKET_WIDTH}."
                ),
                warmup_length=DEFAULT_WINDOW + 1,
                required_inputs=("close",),
            ),
            compute=lambda ctx: compute_return_distribution_entropy(
                ctx, window=DEFAULT_WINDOW, bucket_width=DEFAULT_BUCKET_WIDTH
            ),
        )
    )


_register_v1()
