"""`build_default_plan`/`build_default_transition_table` (`docs/81`
§2/§7) -- the canonical, frozen `ExecutionPlan` and `TransitionTable`
wiring the milestone's own thirteen required graph states together in
its own required order (Planning -> Data Collection -> Data Validation
-> Feature Engineering -> Model Selection -> Forecast Generation ->
Risk Analysis -> Monte Carlo Simulation -> Portfolio Impact -> Decision
Scoring -> Verification -> Final Recommendation -> Complete), with
every state's own failure routed to Recover -- the milestone's own
worked example ("Validation failed -> Recover"), made explicit for
every state rather than left to the engine's own implicit default.
"""

from aurum_core.decision_graph.concrete_states.concrete import (
    ALL_STATE_NAMES,
    STATE_DEFINITIONS,
)
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL
from aurum_core.decision_graph.plan import ExecutionPlan, build_execution_plan
from aurum_core.decision_graph.transitions import (
    TransitionRule,
    TransitionTable,
    build_transition_table,
)

_HAPPY_PATH: tuple[str, ...] = (
    "planning",
    "data_collection",
    "data_validation",
    "feature_engineering",
    "model_selection",
    "forecast_generation",
    "risk_analysis",
    "monte_carlo_simulation",
    "portfolio_impact",
    "decision_scoring",
    "verification",
    "final_recommendation",
    "complete",
)
"""`docs/81` §2. The thirteen required states, in the exact order the
milestone names them."""


def build_default_plan(
    *, plan_id: str = "default-research-plan", version: str = "1"
) -> ExecutionPlan:
    """`docs/81` §6. The one canonical, frozen plan every default
    `research_orchestrator` graph execution runs -- all sixteen states
    (`docs/81` §3), in `STATE_DEFINITIONS`'s own declared order."""
    return build_execution_plan(
        plan_id=plan_id, version=version, states=STATE_DEFINITIONS
    )


def build_default_transition_table() -> TransitionTable:
    """`docs/81` §7. The canonical rule set: each of the thirteen
    happy-path states' own success rule points to the next one in
    sequence (`complete`'s own success rule reaches `engine.
    COMPLETE_SENTINEL`); every state's own failure rule -- including
    the thirteen happy-path states' -- points to `"recover"`, the
    milestone's own worked example, made explicit rather than left to
    the engine's own implicit default."""
    rules: list[TransitionRule] = []
    for index, name in enumerate(_HAPPY_PATH):
        next_name = (
            _HAPPY_PATH[index + 1]
            if index + 1 < len(_HAPPY_PATH)
            else COMPLETE_SENTINEL
        )
        rules.append(TransitionRule(state=name, kind="success", next_state=next_name))
    for name in ALL_STATE_NAMES:
        if name in ("recover", "escalate", "abort"):
            continue
        rules.append(TransitionRule(state=name, kind="failure", next_state="recover"))
    return build_transition_table(tuple(rules))
