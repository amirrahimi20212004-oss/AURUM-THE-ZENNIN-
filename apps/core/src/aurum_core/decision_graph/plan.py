"""`ExecutionPlan` (`docs/81` §6, "Immutable Plan") -- generated once,
before execution begins, then frozen, hashed, and versioned. No
downstream state may modify it; if a modification becomes necessary,
the milestone's own instruction is explicit: "Transition immediately
to Escalate. Never silently rewrite execution." Enforced here simply
by never exposing a mutator at all -- unlike every other value type in
this package, `ExecutionPlan` has no `with_*` method, so there is no
API surface through which a state could even attempt to rewrite it;
a caller wanting a *different* plan must build and freeze a wholly new
one, never edit an existing run's own plan in place.
"""

from dataclasses import dataclass

from aurum_core.decision_graph.identifiers import derive_plan_hash
from aurum_core.decision_graph.states import StateDefinition, state_definition_sort_key


class InvalidExecutionPlanError(ValueError):
    """Raised when a caller-supplied `ExecutionPlan` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionPlan:
    """`docs/81` §6. `states` is the ordered sequence of
    `StateDefinition`s this plan will execute, in the order given at
    construction -- unlike `CausalModel`'s own canonical re-sorting
    (Milestone 62), plan *order* is itself meaningful (it is the
    intended execution sequence), so `build_execution_plan` preserves
    caller order, never re-sorts it. `plan_id`/`version` are
    caller-supplied identity; `plan_hash` is always derived, never
    caller-supplied, so it can never be inconsistent with the plan's
    own actual content."""

    plan_id: str
    version: str
    states: tuple[StateDefinition, ...]
    plan_hash: str

    def __post_init__(self) -> None:
        if not self.plan_id.strip():
            raise InvalidExecutionPlanError("ExecutionPlan plan_id must not be empty")
        if not self.version.strip():
            raise InvalidExecutionPlanError(
                f"ExecutionPlan {self.plan_id!r} version must not be empty"
            )
        if not self.states:
            raise InvalidExecutionPlanError(
                f"ExecutionPlan {self.plan_id!r} must have at least one state"
            )
        names = [state.name for state in self.states]
        if len(set(names)) != len(names):
            raise InvalidExecutionPlanError(
                f"ExecutionPlan {self.plan_id!r} has more than one state with the "
                "same name"
            )

    def state_by_name(self, name: str) -> StateDefinition | None:
        for state in self.states:
            if state.name == name:
                return state
        return None

    def has_state(self, name: str) -> bool:
        return self.state_by_name(name) is not None

    def index_of(self, name: str) -> int | None:
        for index, state in enumerate(self.states):
            if state.name == name:
                return index
        return None

    def sorted_states(self) -> tuple[StateDefinition, ...]:
        """A canonically (by-name) sorted view, for callers that want
        one -- never used internally by execution, which always
        follows `states`' own declared order."""
        return tuple(sorted(self.states, key=state_definition_sort_key))


def build_execution_plan(
    *, plan_id: str, version: str, states: tuple[StateDefinition, ...]
) -> ExecutionPlan:
    """`docs/81` §6. The one constructor every caller should use --
    computes `plan_hash` from the plan's own content, so two plans
    with identical `states` in the identical order always hash
    identically, regardless of `plan_id`/`version`."""
    plan_hash = derive_plan_hash(states)
    return ExecutionPlan(
        plan_id=plan_id, version=version, states=states, plan_hash=plan_hash
    )
