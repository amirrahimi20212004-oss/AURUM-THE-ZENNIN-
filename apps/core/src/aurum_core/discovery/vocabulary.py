"""Closed-but-extensible vocabularies for the Research Discovery
Framework (Milestone 20 task brief "Supported Hypothesis Categories",
"Instrument Scope (Version 1)", "Promotion Workflow"). Each vocabulary
here is a plain `Literal` plus a `frozenset` of its valid values,
exactly the convention `edge.orb.OrbVariant`/`ALL_ORB_VARIANTS` already
established -- a closed vocabulary is a value the code can validate
against, never a class hierarchy or a plugin registry.

**Instrument Scope is an explicit architectural constraint (task brief):
"Version 1 officially supports ONLY: Forex, Metals, Indices. Do NOT
implement any logic specific to: Stocks, Equities, ETFs, Options,
Crypto-specific behaviour."** `InstrumentClass` below is deliberately a
three-value closed set for that reason -- adding a fourth asset class
later is a new literal value and a new migration-free set entry, never
a refactor of any function that already accepts `InstrumentClass`
(every function here already treats it as an opaque validated label,
never branches on which one it is).

**The framework must NEVER assume any trading concept is true** (task
brief "Research Philosophy": Fibonacci, Harmonic patterns, Market
profile, Ordinal patterns, Permutation entropy, Volume spread analysis,
Hawkes process, Pattern clustering are all named only as illustrative
examples of a `hypothesis_type`/feature under test, never as something
this module computes or endorses)."""

from typing import Literal

HypothesisCategory = Literal[
    "trend_continuation",
    "mean_reversion",
    "breakout",
    "failed_breakout",
    "volatility",
    "liquidity",
    "structural",
    "execution",
    "feature_interaction",
    "probability_calibration",
]

ALL_HYPOTHESIS_CATEGORIES: frozenset[str] = frozenset(
    {
        "trend_continuation",
        "mean_reversion",
        "breakout",
        "failed_breakout",
        "volatility",
        "liquidity",
        "structural",
        "execution",
        "feature_interaction",
        "probability_calibration",
    }
)
"""Task brief "Supported Hypothesis Categories". "The framework must be
extensible" -- extending this set is the only change a genuinely new
category ever requires; no function in this package branches on which
category a research unit declares."""

InstrumentClass = Literal["forex", "metals", "indices"]

ALL_INSTRUMENT_CLASSES: frozenset[str] = frozenset({"forex", "metals", "indices"})
"""Task brief "Instrument Scope (Version 1)" -- a closed set by explicit
design, not an oversight. Stocks/Equities/ETFs/Options/Crypto are
deliberately absent; adding one later is a new literal value and a new
frozenset entry here, never a refactor of `research_unit.py`,
`feature_importance.py`, or `validation.py`, none of which branch on
which instrument class a sample belongs to."""

PromotionStatus = Literal[
    "draft",
    "backtested",
    "validated",
    "shadow",
    "candidate",
    "approved",
    "archived",
    "rejected",
]

ALL_PROMOTION_STATUSES: frozenset[str] = frozenset(
    {
        "draft",
        "backtested",
        "validated",
        "shadow",
        "candidate",
        "approved",
        "archived",
        "rejected",
    }
)
"""Task brief "Promotion Workflow" -- the exact eight named stages. See
`discovery.lifecycle` for the legal-transition graph enforced over
these; this module states the vocabulary only, never the graph."""


def is_valid_hypothesis_category(value: str) -> bool:
    return value in ALL_HYPOTHESIS_CATEGORIES


def is_valid_instrument_class(value: str) -> bool:
    return value in ALL_INSTRUMENT_CLASSES


def is_valid_promotion_status(value: str) -> bool:
    return value in ALL_PROMOTION_STATUSES
