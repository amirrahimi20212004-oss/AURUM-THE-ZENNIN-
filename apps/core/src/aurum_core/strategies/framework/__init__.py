"""framework — `StrategyInterface`, the immutable `StrategyContext`,
`MarketViewLike`/`FeatureViewLike` structural types, and
`SetupCandidate`/`NoTrade` outputs (docs/03 §6; Milestone 4). No strategy
content lives here — see README.md.

Public interface — import from here, not the submodules directly.
"""

from aurum_core.strategies.framework.context import StrategyContext
from aurum_core.strategies.framework.outputs import (
    Direction,
    EntryType,
    NoTrade,
    SetupCandidate,
)
from aurum_core.strategies.framework.protocol import StrategyInterface
from aurum_core.strategies.framework.types import (
    CandleLike,
    FeatureViewLike,
    MarketViewLike,
    ServedFeatureValueLike,
)

__all__ = [
    "CandleLike",
    "Direction",
    "EntryType",
    "FeatureViewLike",
    "MarketViewLike",
    "NoTrade",
    "ServedFeatureValueLike",
    "SetupCandidate",
    "StrategyContext",
    "StrategyInterface",
]
