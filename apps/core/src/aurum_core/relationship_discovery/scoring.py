"""Deterministic, closed-form scoring (`docs/45` §5.4). No machine
learning, no AI, no randomness. Relationship-type-agnostic by design --
callers are responsible for supplying `metric_value` already on a
comparable, bounded scale (ADR-0029 Decision); this module never
branches on `RelationshipType`.
"""

from collections.abc import Sequence
from decimal import Decimal

from aurum_core.relationship_discovery.statistics import stdev

_ONE = Decimal(1)
_DEFAULT_TARGET_SAMPLE_SIZE = 100


def compute_strength_score(metric_value: Decimal) -> Decimal:
    """`min(abs(metric_value), 1)` -- correlation-family metrics are
    already naturally bounded to `[-1, 1]`; other normalized metrics
    (e.g. a z-scored spread) are clamped defensively."""
    return min(abs(metric_value), _ONE)


def compute_stability_score(history: Sequence[Decimal]) -> Decimal | None:
    """`1 / (1 + stdev(history))` over a caller-supplied rolling history
    of the same metric. `None` (never a fabricated confident score) if
    fewer than two points exist -- insufficient history is honestly
    disclosed, mirroring `edge`/`probability`'s own
    below-minimum-sample-size `None` convention."""
    if len(history) < 2:
        return None
    return _ONE / (_ONE + stdev(history))


def compute_confidence_score(
    sample_size: int, *, target_sample_size: int = _DEFAULT_TARGET_SAMPLE_SIZE
) -> Decimal:
    """`sample_size / (sample_size + target_sample_size)` -- a
    closed-form, monotonically-increasing-with-evidence heuristic,
    bounded to `(0, 1)`. Explicitly **not** a true statistical p-value
    or confidence interval; no such computation exists in this module
    (ADR-0029 Decision)."""
    if sample_size < 0:
        raise ValueError(f"sample_size must be >= 0, got {sample_size}")
    if target_sample_size <= 0:
        raise ValueError(f"target_sample_size must be > 0, got {target_sample_size}")
    return Decimal(sample_size) / Decimal(sample_size + target_sample_size)


__all__ = [
    "compute_confidence_score",
    "compute_stability_score",
    "compute_strength_score",
]
