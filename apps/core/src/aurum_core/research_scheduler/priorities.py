"""Deterministic, closed-form priority scoring (`docs/44` §5.2, PS
register). No machine learning, no AI, no randomness anywhere in this
module. `research_freshness_days`/`time_since_last_execution_days` are
meant to be derived from this package's own job history (`queue.py`);
`edge_decay_detected`/`regime_changed` are optional, caller-supplied
signals -- this module never fetches either itself (ADR-0028 Decision:
"no market-specific assumptions" is satisfied by this package having no
import path to any market-facing module at all).
"""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class PriorityWeights:
    """`docs/44` §5.2 PS register -- disclosed, reasoned, unvalidated
    research-default round numbers, the same disclosure class `docs/09`
    RSK-08/09 and `docs/10` RP-xx already use for their own thresholds."""

    manual_weight: Decimal = Decimal("1")
    """PS-01."""
    freshness_weight: Decimal = Decimal("0.1")
    """PS-02, per day since the domain last had a job created."""
    staleness_weight: Decimal = Decimal("0.05")
    """PS-03, per day since the domain last completed a job."""
    edge_decay_bonus: Decimal = Decimal("50")
    """PS-04, flat bonus if `edge_decay_detected`."""
    regime_change_bonus: Decimal = Decimal("30")
    """PS-05, flat bonus if `regime_changed`."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PriorityFactors:
    manual_priority: Decimal
    research_freshness_days: Decimal
    time_since_last_execution_days: Decimal | None
    edge_decay_detected: bool = False
    regime_changed: bool = False


_DEFAULT_WEIGHTS = PriorityWeights()


def compute_effective_priority(
    factors: PriorityFactors, *, weights: PriorityWeights = _DEFAULT_WEIGHTS
) -> Decimal:
    """`docs/44` §5.2. Recomputed on demand every time -- never cached,
    so `time_since_last_execution_days`'s own natural growth is always
    honestly reflected (ADR-0028 Decision)."""
    score = weights.manual_weight * factors.manual_priority
    score += weights.freshness_weight * factors.research_freshness_days
    if factors.time_since_last_execution_days is not None:
        score += weights.staleness_weight * factors.time_since_last_execution_days
    if factors.edge_decay_detected:
        score += weights.edge_decay_bonus
    if factors.regime_changed:
        score += weights.regime_change_bonus
    return score
