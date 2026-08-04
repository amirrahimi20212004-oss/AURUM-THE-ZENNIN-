"""`DependencyGraph` (`docs/81` §12, "Performance") -- models which
named states depend on which others' own outputs, so a *future*
milestone can safely parallelize independent branches (Market Data /
News / Macro Data / Options Data / Portfolio Data, the milestone's own
named example): "prepare dependency tracking for future parallel
execution... do not implement parallel execution yet." This module
only ever answers "what could safely run together" -- it never runs
anything concurrently itself.
"""

from dataclasses import dataclass


class InvalidDependencyGraphError(ValueError):
    """Raised when a caller-supplied `DependencyGraph` is internally
    inconsistent (an edge referencing an unknown state, or an
    unresolvable cycle) -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class DependencyEdge:
    """`state` depends on `depends_on` -- `state` may not (logically)
    run until `depends_on` has completed."""

    state: str
    depends_on: str


def dependency_edge_sort_key(edge: DependencyEdge) -> tuple[str, str]:
    """`docs/81` §12. Canonical order: `state` then `depends_on`."""
    return (edge.state, edge.depends_on)


@dataclass(frozen=True, slots=True, kw_only=True)
class DependencyGraph:
    """The full dependency model over a set of named states. `states`/
    `edges` are always stored in canonical order regardless of
    construction order, mirroring `CausalModel`'s own discipline
    (Milestone 62)."""

    states: tuple[str, ...]
    edges: tuple[DependencyEdge, ...]

    def dependencies_of(self, state: str) -> tuple[str, ...]:
        return tuple(sorted(e.depends_on for e in self.edges if e.state == state))

    def dependents_of(self, state: str) -> tuple[str, ...]:
        return tuple(sorted(e.state for e in self.edges if e.depends_on == state))

    def parallelizable_layers(self) -> tuple[tuple[str, ...], ...]:
        """`docs/81` §12. Kahn's-algorithm topological layering: layer
        0 is every state with no dependency at all, layer 1 is every
        state whose only dependencies are already in layer 0, and so
        on -- every state within one layer *could* run in parallel
        with every other state in that same layer, since none of them
        depends on another. Never executed in parallel here -- a
        purely structural report. Raises `InvalidDependencyGraphError`
        if the graph has an unresolvable cycle (a self-loop is one
        case of this: a state can never satisfy a dependency on
        itself)."""
        placed: set[str] = set()
        layers: list[tuple[str, ...]] = []
        while len(placed) < len(self.states):
            layer = tuple(
                sorted(
                    state
                    for state in self.states
                    if state not in placed
                    and set(self.dependencies_of(state)) <= placed
                )
            )
            if not layer:
                raise InvalidDependencyGraphError(
                    "dependency graph has an unresolvable cycle"
                )
            layers.append(layer)
            placed.update(layer)
        return tuple(layers)


def build_dependency_graph(
    *, states: tuple[str, ...], edges: tuple[DependencyEdge, ...] = ()
) -> DependencyGraph:
    """`docs/81` §12. The one constructor every caller should use --
    validates every edge references a known state, then validates the
    whole graph is acyclic (via `parallelizable_layers`'s own check),
    before returning."""
    known = set(states)
    for edge in edges:
        if edge.state not in known:
            raise InvalidDependencyGraphError(
                f"dependency edge references unknown state {edge.state!r}"
            )
        if edge.depends_on not in known:
            raise InvalidDependencyGraphError(
                f"dependency edge references unknown state {edge.depends_on!r}"
            )
    graph = DependencyGraph(
        states=tuple(sorted(states)),
        edges=tuple(sorted(edges, key=dependency_edge_sort_key)),
    )
    graph.parallelizable_layers()
    return graph
