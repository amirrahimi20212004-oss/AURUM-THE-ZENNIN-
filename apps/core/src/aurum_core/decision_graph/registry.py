"""`NodeRegistry` (`docs/81` §11, "Plugin Ready") -- the dependency-
injection container every `StateHandler` registers into. "Future nodes
should register without modifying existing code... No hardcoded node
ordering" -- the registry itself has no notion of sequence at all,
only `name -> handler`; ordering is entirely `ExecutionPlan`'s own
concern (`plan.py`), kept deliberately separate so registering a new
handler never requires touching how any plan is built.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from aurum_core.decision_graph.states import StateHandler


class DuplicateHandlerError(ValueError):
    """Raised when `with_handler` is asked to register a `name` that
    already has a handler -- a plugin silently replacing another
    plugin's own registration is never legal here."""


class UnknownHandlerError(KeyError):
    """Raised when `get` is asked for a `name` no handler was ever
    registered under."""


@dataclass(frozen=True, slots=True, kw_only=True)
class NodeRegistry:
    """The immutable plugin registry. `with_handler` returns a *new*
    `NodeRegistry`, `self` untouched -- the same immutability every
    other value type in this package follows, extended here to a
    registry rather than treating registration as a mutable,
    imperative build step."""

    handlers: Mapping[str, StateHandler]

    def get(self, name: str) -> StateHandler:
        if name not in self.handlers:
            raise UnknownHandlerError(f"no handler registered for {name!r}")
        return self.handlers[name]

    def has(self, name: str) -> bool:
        return name in self.handlers

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self.handlers))

    def with_handler(self, name: str, handler: StateHandler) -> "NodeRegistry":
        """`docs/81` §11. A new `NodeRegistry` with `handler`
        registered under `name` -- `self` is untouched. Raises
        `DuplicateHandlerError` if `name` is already registered."""
        if not name.strip():
            raise ValueError("NodeRegistry handler name must not be empty")
        if name in self.handlers:
            raise DuplicateHandlerError(
                f"a handler named {name!r} is already registered"
            )
        return NodeRegistry(handlers={**self.handlers, name: handler})


def build_node_registry(
    handlers: Mapping[str, StateHandler] | None = None
) -> NodeRegistry:
    """`docs/81` §11. The one constructor every caller should use."""
    return NodeRegistry(handlers=dict(handlers) if handlers is not None else {})
