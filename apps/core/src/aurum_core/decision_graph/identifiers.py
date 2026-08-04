"""Content-address identifiers (`docs/81` §6/§20) -- built on
`edge_intelligence.identifiers.derive_identifier`, the platform-wide
content-addressing primitive every milestone since M55 has reused.

**Genuinely structurally required here**, unlike most of this
primitive's prior reuses: an `ExecutionPlan`'s own hash is its whole
reason for existing -- "generate, freeze, store, hash, version" -- so
it must be a real content-derived fingerprint, never an opaque
`common.identifiers.new_id()` UUID (which would prove nothing about
the plan's own content, and would not detect a plan silently rewritten
after freezing).
"""

from aurum_core.decision_graph.states import StateDefinition
from aurum_core.edge_intelligence.identifiers import derive_identifier

_INPUTS_END = "|inputs-end|"
_OUTPUTS_END = "|outputs-end|"
"""Load-bearing sentinels, not decoration: without a marker between
`inputs`/`outputs`, two states whose `inputs=("a","b"), outputs=("c",)`
and `inputs=("a",), outputs=("b","c")` would flatten onto the identical
component sequence and hash identically -- the same "separator is
load-bearing" discipline `edge_intelligence.identifiers.derive_
identifier`'s own docstring documents, applied here one level up."""


def derive_plan_hash(states: tuple[StateDefinition, ...]) -> str:
    """`docs/81` §6. A stable content address over every state's own
    name, description, inputs, outputs, success/failure criteria,
    retry policy, and timeout, in plan order -- two plans with
    identical states in identical order always hash identically;
    changing anything about any state, or their order, changes the
    hash."""
    components: list[str] = []
    for state in states:
        components.append(state.name)
        components.append(state.description)
        components.extend(state.inputs)
        components.append(_INPUTS_END)
        components.extend(state.outputs)
        components.append(_OUTPUTS_END)
        components.append(state.success_criteria)
        components.append(state.failure_criteria)
        components.append(str(state.retry_policy.max_attempts))
        components.append(str(state.timeout.seconds))
    return derive_identifier("plan", *components)
