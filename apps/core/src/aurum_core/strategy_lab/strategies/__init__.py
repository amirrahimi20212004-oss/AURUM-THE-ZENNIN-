"""Signal generators. Importing this package registers every generator
in `base.GENERATORS`."""

from aurum_core.strategy_lab.strategies import (  # noqa: F401  (self-registration)
    baselines,
    breakouts,
    momentum,
    orb,
    oscillators,
    patterns,
    smc,
)
from aurum_core.strategy_lab.strategies.base import (
    GENERATORS,
    GeneratorSpec,
    Params,
    SignalSet,
    StrategyContext,
)

NON_GENERATOR_IMPLEMENTATIONS = frozenset(
    {"pairs_spread", "ml_meta_filter", "adaptive_selector"}
)
"""Catalogue `implementation_ref`s implemented outside the single-
instrument generator interface: `engine.pairs` (two-leg spread),
`ml.meta` (meta-labelling over other strategies' candidates) and
`ml.selector` (adaptive strategy selection)."""

KNOWN_IMPLEMENTATIONS = frozenset(GENERATORS) | NON_GENERATOR_IMPLEMENTATIONS

__all__ = [
    "GENERATORS",
    "KNOWN_IMPLEMENTATIONS",
    "NON_GENERATOR_IMPLEMENTATIONS",
    "GeneratorSpec",
    "Params",
    "SignalSet",
    "StrategyContext",
]
