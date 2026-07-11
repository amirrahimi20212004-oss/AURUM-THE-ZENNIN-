"""trend_pullback — spec: docs/14 (`0.1.0-PROPOSED`, §16 still unsigned).

Milestone 5 implements every rule in docs/14 exactly as written,
including its still-open items, as a **research-only** hypothesis
(task scope: run it through the Milestone 4 validation pipeline ahead
of approval, never as a live implementation). `STRATEGY_VERSION`
(`"0.1.0-research"`) and `registry.strategy_state_events`'s
`activation_state="research_only"` both say so structurally — nothing
here is live-eligible. See README.md and `strategy.py`'s module
docstring for the full detail.
"""

from aurum_core.strategies.trend_pullback.parameters import (
    PARAMETER_SPECS,
    PARAMETER_VERSION,
    ParameterSpec,
    default_parameter_values,
)
from aurum_core.strategies.trend_pullback.strategy import (
    STRATEGY_ID,
    STRATEGY_VERSION,
    TrendPullbackStrategy,
)

__all__ = [
    "PARAMETER_SPECS",
    "PARAMETER_VERSION",
    "STRATEGY_ID",
    "STRATEGY_VERSION",
    "ParameterSpec",
    "TrendPullbackStrategy",
    "default_parameter_values",
]
