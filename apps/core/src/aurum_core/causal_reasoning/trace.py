"""`CausalTrace` (`docs/80` §10, ADR-0064) -- a reconstructed path
between two specific entities, and `backward_cause_tracing` -- every
*originating* cause (an entity with no incoming relations of its own)
that can reach a given effect. `causal_trace_reconstruction` is the
general, point-to-point counterpart -- the mirror of `aurum_core.
knowledge_graph_engine.traversal.shortest_path`, here over
`CausalRelation`s instead of `Edge`s.
"""

from dataclasses import dataclass

from aurum_core.causal_reasoning.model import CausalModel
from aurum_core.causal_reasoning.propagation import (
    PropagationPath,
    UnknownEntityError,
    propagate_with_predecessors,
    reconstruct_path,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class CausalTrace:
    """One reconstructed path from `source_id` to `target_id`. `path`
    is empty (`steps=()`) only when `source_id == target_id`."""

    source_id: str
    target_id: str
    path: PropagationPath


def trace_sort_key(trace: CausalTrace) -> tuple[str, str]:
    """`docs/80` §10. Canonical order: `source_id` then `target_id`."""
    return (trace.source_id, trace.target_id)


def causal_trace_reconstruction(
    model: CausalModel, source_id: str, target_id: str
) -> CausalTrace | None:
    """`docs/80` §10. "Causal trace reconstruction": the canonical
    path from `source_id` to `target_id`, or `None` if `target_id` is
    not reachable from `source_id`. Raises `UnknownEntityError` if
    either id is not a known entity."""
    if not model.has_entity(target_id):
        raise UnknownEntityError(f"model has no entity {target_id!r}")
    if source_id == target_id:
        if not model.has_entity(source_id):
            raise UnknownEntityError(f"model has no entity {source_id!r}")
        return CausalTrace(
            source_id=source_id, target_id=target_id, path=PropagationPath(steps=())
        )
    _, predecessor = propagate_with_predecessors(model, source_id, forward=True)
    if target_id not in predecessor:
        return None
    path = reconstruct_path(predecessor, source_id, target_id, forward=True)
    return CausalTrace(source_id=source_id, target_id=target_id, path=path)


def backward_cause_tracing(
    model: CausalModel, effect_id: str
) -> tuple[CausalTrace, ...]:
    """`docs/80` §10. "Backward cause tracing": every *originating*
    cause (an entity `model.relations_to` reports has no incoming
    relations of its own) that can reach `effect_id`, each as a
    `CausalTrace`, in canonical (`trace_sort_key`) order."""
    if not model.has_entity(effect_id):
        raise UnknownEntityError(f"model has no entity {effect_id!r}")
    steps, predecessor = propagate_with_predecessors(model, effect_id, forward=False)
    reached_ids = sorted({step.cause_id for step in steps})
    originating_ids = [rid for rid in reached_ids if not model.relations_to(rid)]
    traces = [
        CausalTrace(
            source_id=source_id,
            target_id=effect_id,
            path=reconstruct_path(predecessor, effect_id, source_id, forward=False),
        )
        for source_id in originating_ids
    ]
    return tuple(sorted(traces, key=trace_sort_key))
