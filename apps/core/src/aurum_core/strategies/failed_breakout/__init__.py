"""failed_breakout — spec: docs/24 (`0.1.0-PROPOSED`, §16 still unsigned).

Milestone 6 implements every rule in docs/24 exactly as written,
including its still-open items, as a **research-only** hypothesis
(task scope: run it through the Milestone 4 validation pipeline ahead
of approval, never as a live implementation). `STRATEGY_VERSION`
(`"0.1.0-research"`) and `registry.strategy_state_events`'s
`activation_state="research_only"` both say so structurally — nothing
here is live-eligible. See README.md and `strategy.py`'s module
docstring for the full detail.
"""

from aurum_core.strategies.failed_breakout.parameters import (
    PARAMETER_SPECS,
    PARAMETER_VERSION,
    ParameterSpec,
    default_parameter_values,
)
from aurum_core.strategies.failed_breakout.strategy import (
    STRATEGY_ID,
    STRATEGY_VERSION,
    FailedBreakoutStrategy,
)

__all__ = [
    "PARAMETER_SPECS",
    "PARAMETER_VERSION",
    "STRATEGY_ID",
    "STRATEGY_VERSION",
    "FailedBreakoutStrategy",
    "ParameterSpec",
    "default_parameter_values",
]
