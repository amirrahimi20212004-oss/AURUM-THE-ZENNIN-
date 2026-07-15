"""Closed-but-extensible feature-category vocabulary (Milestone 21 task
brief "Feature Categories"). Mirrors `discovery.vocabulary`'s own
convention exactly: a plain `Literal` plus a `frozenset` of its valid
values, never a class hierarchy — a category is a value the registry
validates against, not something a feature computes differently based
on which one it declares.

**Twelve named categories; only nine carry a v1 feature in this
milestone's initial library** (Volatility, Momentum, Statistical,
Volume, Liquidity, Market Structure, Temporal, Entropy, Information
Theory). `Trend`, `Cross Instrument`, and `Regime Dependent` are
registered, valid categories with **zero** v1 features — reserved for
future work, mirroring `docs/18` §14's own "Intermarket... disabled
until feeds confirmed" / "reserved, no v1 entries" precedent exactly:
a category existing in the vocabulary is not a promise every category
ships a feature this milestone."""

from typing import Literal

FeatureCategory = Literal[
    "trend",
    "momentum",
    "volatility",
    "liquidity",
    "volume",
    "market_structure",
    "temporal",
    "information_theory",
    "entropy",
    "statistical",
    "cross_instrument",
    "regime_dependent",
]

ALL_FEATURE_CATEGORIES: frozenset[str] = frozenset(
    {
        "trend",
        "momentum",
        "volatility",
        "liquidity",
        "volume",
        "market_structure",
        "temporal",
        "information_theory",
        "entropy",
        "statistical",
        "cross_instrument",
        "regime_dependent",
    }
)

RESERVED_CATEGORIES: frozenset[str] = frozenset(
    {"trend", "cross_instrument", "regime_dependent"}
)
"""Categories with zero v1 features registered — see module docstring.
Not a different kind of category (the registry treats every category in
`ALL_FEATURE_CATEGORIES` identically); this set exists only so tests and
documentation can state the v1 gap honestly rather than by omission."""


def is_valid_feature_category(value: str) -> bool:
    return value in ALL_FEATURE_CATEGORIES
