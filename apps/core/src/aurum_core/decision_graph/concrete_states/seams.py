"""`StateProvider`/`build_provider_backed_handler` (`docs/81` §11) --
the one generic factory every concrete state in `concrete.py` builds
its own `StateHandler` from: given a caller-supplied provider callable
(the real seam pluggable domain logic attaches to), wraps it into a
real `StateHandler` that turns any raised exception into a genuine
`StateOutcome` failure -- a plugin's own bug is a legitimate execution
failure the graph routes through Recover, never an uncaught crash that
would defeat the whole point of a graph-controlled execution engine.

**One shared seam shape, not thirteen distinct `Protocol`s.** This
package is domain-agnostic (`docs/81`'s own instruction never asks for
finance/forecasting/risk logic here) -- "context in, named outputs
out" is the one honest generic shape every state's own real work takes
at this foundation layer; the *meaningful* differentiation between
states lives in each one's own `StateDefinition` metadata (name,
description, criteria, declared inputs/outputs), not in a duplicated
Protocol per state.
"""

from collections.abc import Callable, Mapping

from aurum_core.decision_graph.context import ExecutionContext, JsonValue
from aurum_core.decision_graph.outcomes import (
    StateOutcome,
    build_failure_outcome,
    build_success_outcome,
)
from aurum_core.decision_graph.states import StateHandler

StateProvider = Callable[[ExecutionContext], Mapping[str, JsonValue]]
"""The one shape every concrete state's own pluggable seam takes:
given the current context, return the named outputs this state
contributes, or raise on genuine failure. Real domain logic (a real
data source, a real model selector, a real forecaster, a real risk
engine, ...) implements this; this package ships no default
implementation of any domain-specific one."""


def build_provider_backed_handler(provider: StateProvider) -> StateHandler:
    """`docs/81` §11. Wraps `provider` into a real `StateHandler`."""

    def handler(context: ExecutionContext) -> StateOutcome:
        try:
            outputs = provider(context)
        except Exception as exc:
            return build_failure_outcome(error=f"{type(exc).__name__}: {exc}")
        return build_success_outcome(outputs=outputs)

    return handler
