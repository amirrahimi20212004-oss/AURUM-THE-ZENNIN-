"""Propagation (`docs/80` §8, ADR-0064) -- `PropagationStep`/
`PropagationPath`, and the shared cycle-safe BFS primitive every
forward/backward algorithm in this package is built on: `cause_
propagation`, `dependency_expansion`, `transitive_causal_closure`.

**Cycle-safe by construction, not by special-casing.** A standard BFS
visited-set means every entity is *expanded* (its own outgoing/
incoming relations examined) at most once, so a causal loop (a cycle
in the relations themselves -- "causal loops," one of the milestone's
own named testing categories) can never cause an infinite walk: the
loop is simply never re-traversed past the first time each of its
entities is reached. This is the identical discipline `aurum_core.
knowledge_graph_engine.traversal` established for graph cycles
(Milestone 61) and `aurum_core.symbolic_reasoning.backward_chaining`
established for rule cycles (Milestone 60), applied here a third time.

Every algorithm is iterative (an explicit queue, never recursion), so
a deep causal chain can never raise `RecursionError`.
"""

from collections import deque
from dataclasses import dataclass

from aurum_core.causal_reasoning.model import CausalModel


class UnknownEntityError(ValueError):
    """Raised when an algorithm is asked to start from (or reach) an
    entity id the model does not contain."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PropagationStep:
    """One causal edge encountered during propagation. Always in the
    relation's own natural semantic direction (`cause_id` ->
    `effect_id`), regardless of whether the *traversal* that found it
    walked forward or backward -- so a `PropagationStep` never needs
    its own reader to know which direction it was discovered in to
    interpret it correctly."""

    relation_id: str
    cause_id: str
    effect_id: str


@dataclass(frozen=True, slots=True, kw_only=True)
class PropagationPath:
    """A sequence of `PropagationStep`s forming one complete path --
    `steps[0]` starts at the path's own source, `steps[-1]` ends at
    its target. Empty (`steps=()`) only for the degenerate case of a
    source that is also its own target with no intervening hop."""

    steps: tuple[PropagationStep, ...]


def propagate_with_predecessors(
    model: CausalModel, start_id: str, *, forward: bool
) -> tuple[tuple[PropagationStep, ...], dict[str, PropagationStep]]:
    """The one BFS both `cause_propagation`/`dependency_expansion` and
    every path-reconstructing algorithm in `influence.py`/`trace.py`
    share. `forward=True` walks `relations_from` (cause towards
    effect); `forward=False` walks `relations_to` (effect towards
    cause). Returns every step examined (in canonical, deterministic
    order -- `CausalModel.relations_from`/`relations_to` are already
    sorted) plus a predecessor map recording, for every entity other
    than `start_id`, the step that *first* discovered it -- the
    canonical (shortest, reproducible) path back to `start_id`."""
    if not model.has_entity(start_id):
        raise UnknownEntityError(f"model has no entity {start_id!r}")
    steps: list[PropagationStep] = []
    predecessor: dict[str, PropagationStep] = {}
    visited: set[str] = {start_id}
    queue: deque[str] = deque([start_id])
    while queue:
        current = queue.popleft()
        candidates = (
            model.relations_from(current) if forward else model.relations_to(current)
        )
        for relation in candidates:
            step = PropagationStep(
                relation_id=relation.id,
                cause_id=relation.cause.id,
                effect_id=relation.effect.id,
            )
            steps.append(step)
            next_id = relation.effect.id if forward else relation.cause.id
            if next_id not in visited:
                visited.add(next_id)
                predecessor[next_id] = step
                queue.append(next_id)
    return tuple(steps), predecessor


def reconstruct_path(
    predecessor: dict[str, PropagationStep],
    start_id: str,
    target_id: str,
    *,
    forward: bool,
) -> PropagationPath:
    """`docs/80` §8. Walks `predecessor` from `target_id` back to
    `start_id`, accumulating one step per hop -- then, **only for a
    forward walk**, reverses. The two directions are not mirror images
    here: walking a *forward* BFS's own predecessor chain moves
    against the causal direction (undoing cause-to-effect steps), so
    the accumulated list comes out target-to-source and needs
    reversing; walking a *backward* BFS's own predecessor chain moves
    *with* the causal direction (undoing effect-to-cause steps), so it
    already comes out source-to-target and reversing it would be
    wrong. `PropagationStep` itself is always cause-to-effect either
    way, regardless of which direction discovered it."""
    path_steps: list[PropagationStep] = []
    current = target_id
    while current != start_id:
        step = predecessor[current]
        path_steps.append(step)
        current = step.cause_id if forward else step.effect_id
    if forward:
        path_steps.reverse()
    return PropagationPath(steps=tuple(path_steps))


def cause_propagation(model: CausalModel, cause_id: str) -> tuple[PropagationStep, ...]:
    """`docs/80` §8. "Cause propagation": every causal edge reachable
    by following `cause -> effect` relations forward from `cause_id`,
    cycle-safe, in canonical order."""
    steps, _ = propagate_with_predecessors(model, cause_id, forward=True)
    return steps


def dependency_expansion(model: CausalModel, effect_id: str) -> tuple[str, ...]:
    """`docs/80` §8. "Dependency expansion": every entity id
    `effect_id` transitively depends on, sorted -- the mirror of
    `aurum_core.knowledge_graph_engine.traversal.ancestors`, walking
    `CausalRelation`s instead of `Edge`s."""
    steps, _ = propagate_with_predecessors(model, effect_id, forward=False)
    return tuple(sorted({step.cause_id for step in steps}))


def transitive_causal_closure(model: CausalModel) -> tuple[tuple[str, str], ...]:
    """`docs/80` §8. Every `(cause_id, effect_id)` pair such that
    `cause_id` can reach `effect_id` via one or more relations, across
    the *whole* model -- sorted, deduplicated. A pure reachability
    summary; use `influence.forward_influence_tracing` for the actual
    paths behind any one pair.

    **Includes a genuine self-pair `(x, x)` when `x` is part of a real
    causal loop** -- `steps` only ever records an *actual* relation
    traversal, never a fabricated zero-hop self-edge, so `x` appearing
    as some step's own `effect_id` can only happen via a real path
    leading back to it. Excluding it would silently drop a true
    finding about a causal loop, one of this package's own named
    testing categories."""
    pairs: set[tuple[str, str]] = set()
    for entity in model.entities:
        steps, _ = propagate_with_predecessors(model, entity.id, forward=True)
        for step in steps:
            pairs.add((entity.id, step.effect_id))
    return tuple(sorted(pairs))
