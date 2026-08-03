"""`ExplanationNode`/`ExplanationTree`/`Explanation` (`docs/80` §16,
ADR-0064) -- every inference this package produces must come with a
complete, reproducible account: a reasoning trace, supporting
assumptions, a causal chain, a dependency chain, intervention history,
affected entities, and a human-readable narrative (the milestone's own
seven required components, all present on `Explanation` below) -- plus
the recursive proof structure (`ExplanationTree`) they were built from.

**Cycle-safe by the same "currently visiting" discipline `aurum_core.
symbolic_reasoning.backward_chaining` established (Milestone 60)**,
not a visited-forever set: a node reappearing on its own *current
downward path* is pruned as a leaf (reported, not silently dropped,
and never raising) -- a causal loop explains as far as it can before
correctly stopping, rather than looping forever or crashing.
"""

from dataclasses import dataclass

from aurum_core.causal_reasoning.assumptions import Assumption, assumption_sort_key
from aurum_core.causal_reasoning.interventions import Intervention
from aurum_core.causal_reasoning.model import CausalModel
from aurum_core.causal_reasoning.propagation import UnknownEntityError
from aurum_core.causal_reasoning.relations import (
    CausalRelation,
    Dependency,
    dependency_from_relation,
    dependency_sort_key,
    relation_sort_key,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationNode:
    """One node in the recursive causal proof tree, for one entity.
    `relation_id` is the id of the `CausalRelation` connecting this
    entity to its own *parent* in the tree -- `None` only for the
    tree's own root, which has no parent. `children` are the entities
    that cause *this* one, recursively; empty for an originating cause
    (nothing causes it) or a cycle-guard prune (it is already being
    explained further up the current path)."""

    entity_id: str
    description: str
    relation_id: str | None
    children: tuple["ExplanationNode", ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationTree:
    """The whole recursive proof structure, rooted at one entity."""

    root: ExplanationNode


def _build_node(
    model: CausalModel, entity_id: str, relation_id: str | None, path: frozenset[str]
) -> ExplanationNode:
    entity = model.entity_by_id(entity_id)
    assert entity is not None
    if entity_id in path:
        return ExplanationNode(
            entity_id=entity_id,
            description=(
                f"{entity.label!r} is already being explained further up this chain "
                "(causal loop) -- not expanded again."
            ),
            relation_id=relation_id,
            children=(),
        )
    incoming = model.relations_to(entity_id)
    if not incoming:
        return ExplanationNode(
            entity_id=entity_id,
            description=f"{entity.label!r} has no recorded cause -- an originating fact.",
            relation_id=relation_id,
            children=(),
        )
    new_path = path | {entity_id}
    children = tuple(
        _build_node(model, relation.cause.id, relation.id, new_path)
        for relation in incoming
    )
    return ExplanationNode(
        entity_id=entity_id,
        description=(
            f"{entity.label!r} is caused by "
            f"{len(children)} upstream entit{'y' if len(children) == 1 else 'ies'}."
        ),
        relation_id=relation_id,
        children=children,
    )


def generate_explanation_tree(model: CausalModel, entity_id: str) -> ExplanationTree:
    """`docs/80` §16. "Explanation tree generation": the full,
    cycle-safe recursive proof tree for `entity_id`."""
    if not model.has_entity(entity_id):
        raise UnknownEntityError(f"model has no entity {entity_id!r}")
    return ExplanationTree(root=_build_node(model, entity_id, None, frozenset()))


@dataclass(frozen=True, slots=True, kw_only=True)
class Explanation:
    """The complete, reproducible account of one inference -- every
    field the milestone names explicitly."""

    reasoning_trace: tuple[str, ...]
    supporting_assumptions: tuple[Assumption, ...]
    causal_chain: tuple[CausalRelation, ...]
    dependency_chain: tuple[Dependency, ...]
    intervention_history: tuple[Intervention, ...]
    affected_entities: tuple[str, ...]
    narrative: str
    tree: ExplanationTree


def _walk_tree(
    model: CausalModel, root: ExplanationNode
) -> tuple[
    dict[str, None], dict[str, None], list[tuple[str, int]], list[tuple[str, int]]
]:
    """A single iterative (never recursive) walk of an already-built,
    already-bounded `ExplanationTree`, collecting everything
    `generate_explanation` needs in one pass: every relation id and
    entity id appearing anywhere in the tree, plus every leaf's own
    `(entity_id, depth)` -- split into genuine originating causes (no
    incoming relations at all) and cycle-guard prunes (a repeat of an
    ancestor). The root itself (`depth == 0`) is never classified as
    either -- it is the entity being explained, not one of its own
    upstream contributors."""
    relation_ids: dict[str, None] = {}
    entity_ids: dict[str, None] = {}
    originating: list[tuple[str, int]] = []
    cycle_points: list[tuple[str, int]] = []
    stack: list[tuple[ExplanationNode, int]] = [(root, 0)]
    while stack:
        node, depth = stack.pop()
        entity_ids.setdefault(node.entity_id, None)
        if node.relation_id is not None:
            relation_ids.setdefault(node.relation_id, None)
        if not node.children:
            if depth > 0:
                if model.relations_to(node.entity_id):
                    cycle_points.append((node.entity_id, depth))
                else:
                    originating.append((node.entity_id, depth))
        else:
            for child in reversed(node.children):
                stack.append((child, depth + 1))
    return relation_ids, entity_ids, originating, cycle_points


def _reasoning_trace_lines(
    model: CausalModel,
    entity_id: str,
    originating: list[tuple[str, int]],
    cycle_points: list[tuple[str, int]],
) -> tuple[str, ...]:
    entity = model.entity_by_id(entity_id)
    assert entity is not None
    lines = [f"Explaining {entity.label!r} ({entity_id})."]
    if not originating and not cycle_points:
        lines.append(f"{entity.label!r} has no recorded upstream cause.")
        return tuple(lines)
    for source_id, depth in sorted(originating):
        source = model.entity_by_id(source_id)
        assert source is not None
        lines.append(
            f"{source.label!r} ({source_id}) causally leads to {entity.label!r} "
            f"in {depth} step(s)."
        )
    for cycle_id, depth in sorted(cycle_points):
        cycle_entity = model.entity_by_id(cycle_id)
        assert cycle_entity is not None
        lines.append(
            f"{cycle_entity.label!r} ({cycle_id}) is part of a causal loop feeding into "
            f"{entity.label!r}, traced back {depth} step(s)."
        )
    return tuple(lines)


def _narrative(
    model: CausalModel,
    entity_id: str,
    originating: list[tuple[str, int]],
    cycle_points: list[tuple[str, int]],
    causal_chain: tuple[CausalRelation, ...],
    supporting_assumptions: tuple[Assumption, ...],
) -> str:
    entity = model.entity_by_id(entity_id)
    assert entity is not None
    if not originating and not cycle_points:
        return f"{entity.label} has no recorded cause in this model."
    source_labels = set()
    for source_id, _ in originating:
        source = model.entity_by_id(source_id)
        assert source is not None
        source_labels.add(source.label)
    for cycle_id, _ in cycle_points:
        cycle_entity = model.entity_by_id(cycle_id)
        assert cycle_entity is not None
        source_labels.add(cycle_entity.label)
    parts = [
        f"{entity.label} is causally explained by {', '.join(sorted(source_labels))}, "
        f"via {len(causal_chain)} relation(s)."
    ]
    if cycle_points:
        parts.append("Part of this reasoning passes through a causal loop.")
    if supporting_assumptions:
        descriptions = ", ".join(a.description for a in supporting_assumptions)
        parts.append(
            f"This relies on {len(supporting_assumptions)} assumption(s): {descriptions}."
        )
    return " ".join(parts)


def generate_explanation(
    model: CausalModel,
    entity_id: str,
    *,
    intervention_history: tuple[Intervention, ...] = (),
) -> Explanation:
    """`docs/80` §16. "Explanation generation": the complete
    `Explanation` for `entity_id` -- every originating cause, every
    relation and dependency along the way, every assumption any of
    those relations declare, every entity involved, a step-by-step
    reasoning trace, and a human-readable narrative, all derived
    purely from `model` (and the caller-supplied `intervention_history`,
    since a bare `CausalModel` carries no history of its own -- that
    lives on a `ReasoningSession`)."""
    if not model.has_entity(entity_id):
        raise UnknownEntityError(f"model has no entity {entity_id!r}")

    tree = generate_explanation_tree(model, entity_id)
    seen_relation_ids, affected_entity_ids, originating, cycle_points = _walk_tree(
        model, tree.root
    )

    causal_chain = tuple(
        sorted(
            (
                relation
                for relation in (model.relation_by_id(rid) for rid in seen_relation_ids)
                if relation is not None
            ),
            key=relation_sort_key,
        )
    )

    dependency_chain = tuple(
        sorted(
            (dependency_from_relation(relation) for relation in causal_chain),
            key=dependency_sort_key,
        )
    )

    seen_assumption_ids: dict[str, None] = {}
    for relation in causal_chain:
        for assumption_id in relation.assumption_ids:
            seen_assumption_ids.setdefault(assumption_id, None)
    supporting_assumptions = tuple(
        sorted(
            (
                assumption
                for assumption in model.assumptions
                if assumption.id in seen_assumption_ids
            ),
            key=assumption_sort_key,
        )
    )

    affected_entities = tuple(sorted(affected_entity_ids))

    return Explanation(
        reasoning_trace=_reasoning_trace_lines(
            model, entity_id, originating, cycle_points
        ),
        supporting_assumptions=supporting_assumptions,
        causal_chain=causal_chain,
        dependency_chain=dependency_chain,
        intervention_history=intervention_history,
        affected_entities=affected_entities,
        narrative=_narrative(
            model,
            entity_id,
            originating,
            cycle_points,
            causal_chain,
            supporting_assumptions,
        ),
        tree=tree,
    )
