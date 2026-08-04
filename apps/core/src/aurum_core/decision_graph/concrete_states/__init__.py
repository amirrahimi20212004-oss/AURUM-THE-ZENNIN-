"""Concrete graph states (`docs/81` §3) -- the thirteen required states
(Planning, Data Collection, Data Validation, Feature Engineering, Model
Selection, Forecast Generation, Risk Analysis, Monte Carlo Simulation,
Portfolio Impact, Decision Scoring, Verification, Final Recommendation,
Complete) plus the three failure states (Recover, Escalate, Abort),
built on the generic `decision_graph` engine. See `seams.py` for the
one shared provider seam every state's own real domain logic plugs
into, and `default_plan.py` for the canonical `ExecutionPlan`/
`TransitionTable` wiring them together in the milestone's own required
order.
"""

from aurum_core.decision_graph.concrete_states.concrete import (
    ALL_STATE_NAMES,
    STATE_DEFINITIONS,
    build_registry,
)
from aurum_core.decision_graph.concrete_states.default_plan import (
    build_default_plan,
    build_default_transition_table,
)
from aurum_core.decision_graph.concrete_states.seams import (
    StateProvider,
    build_provider_backed_handler,
)

__all__ = [
    "ALL_STATE_NAMES",
    "STATE_DEFINITIONS",
    "StateProvider",
    "build_default_plan",
    "build_default_transition_table",
    "build_provider_backed_handler",
    "build_registry",
]
