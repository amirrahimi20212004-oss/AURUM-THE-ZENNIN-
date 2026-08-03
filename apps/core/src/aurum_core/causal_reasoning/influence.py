"""`Influence`/`forward_influence_tracing` (`docs/80` §9, ADR-0064) --
for a given cause, every downstream effect it transitively influences,
each paired with the actual (canonical, shortest) `PropagationPath`
that reaches it. The richer, path-carrying counterpart to
`propagation.cause_propagation`'s own flat edge listing.
"""

from dataclasses import dataclass

from aurum_core.causal_reasoning.entities import Cause, Effect, as_effect
from aurum_core.causal_reasoning.model import CausalModel
from aurum_core.causal_reasoning.propagation import (
    PropagationPath,
    UnknownEntityError,
    propagate_with_predecessors,
    reconstruct_path,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class Influence:
    """One discovered `source -> ... -> target` influence, via
    `path`. `source`/`target` are never the same entity -- an entity
    does not influence itself in this package's own vocabulary, even
    when a causal loop makes it reachable from itself (that case is
    reported by `propagation.transitive_causal_closure`'s own
    self-pair, not by `Influence`, which always names a distinct
    downstream target)."""

    source: Cause
    target: Effect
    path: PropagationPath


def influence_sort_key(influence: Influence) -> str:
    """`docs/80` §9. Canonical order: `target.id`."""
    return influence.target.id


def forward_influence_tracing(
    model: CausalModel, cause_id: str
) -> tuple[Influence, ...]:
    """`docs/80` §9. "Forward influence tracing": one `Influence` per
    entity transitively reachable from `cause_id`, in canonical
    (`influence_sort_key`) order. Raises `propagation.UnknownEntityError`
    for an unknown `cause_id`."""
    source = model.entity_by_id(cause_id)
    if source is None:
        raise UnknownEntityError(f"model has no entity {cause_id!r}")

    steps, predecessor = propagate_with_predecessors(model, cause_id, forward=True)
    reached_ids = sorted({step.effect_id for step in steps} - {cause_id})
    influences = []
    for target_id in reached_ids:
        target_entity = model.entity_by_id(target_id)
        assert target_entity is not None
        path = reconstruct_path(predecessor, cause_id, target_id, forward=True)
        influences.append(
            Influence(source=source, target=as_effect(target_entity), path=path)
        )
    return tuple(influences)
