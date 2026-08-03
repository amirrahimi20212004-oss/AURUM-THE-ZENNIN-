"""`CausalModel` (`docs/80` §7, ADR-0064) -- the immutable collection
of entities, causal relations, and assumptions every algorithm in this
package operates over. Never mutated in place: every modification
(`with_entity`, `with_relation`, ...) returns a *new* `CausalModel`,
leaving `self` untouched -- the same discipline `knowledge_graph_
engine.Graph` established (Milestone 61).

**Referential integrity is `CausalModel`'s own responsibility.** A
`CausalRelation` alone cannot see the rest of the model, so
`CausalModel.__post_init__` checks every relation's `cause`/`effect`
resolves to a known entity, and every `assumption_ids` entry resolves
to a known `Assumption` -- a dangling reference can never exist inside
a valid `CausalModel`.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from aurum_core.causal_reasoning.assumptions import Assumption, assumption_sort_key
from aurum_core.causal_reasoning.entities import Cause, entity_sort_key
from aurum_core.causal_reasoning.relations import (
    CausalRelation,
    Dependency,
    dependency_from_relation,
    dependency_sort_key,
    relation_sort_key,
)


class InvalidCausalModelError(ValueError):
    """Raised when a caller-supplied `CausalModel` is internally
    inconsistent: a duplicate entity/relation/assumption id, a
    dangling `cause`/`effect` reference, or a relation naming an
    unknown assumption id -- never silently repaired or dropped."""


@dataclass(frozen=True, slots=True, kw_only=True)
class CausalModel:
    """The immutable causal model value. `entities`/`relations`/
    `assumptions` are always stored in canonical
    (`entity_sort_key`/`relation_sort_key`/`assumption_sort_key`)
    order -- declaration order never affects a `CausalModel`'s own
    identity or its `__eq__`."""

    entities: tuple[Cause, ...]
    relations: tuple[CausalRelation, ...]
    assumptions: tuple[Assumption, ...]

    def __post_init__(self) -> None:
        entity_ids = [entity.id for entity in self.entities]
        if len(set(entity_ids)) != len(entity_ids):
            raise InvalidCausalModelError(
                "CausalModel has more than one entity with the same id"
            )
        relation_ids = [relation.id for relation in self.relations]
        if len(set(relation_ids)) != len(relation_ids):
            raise InvalidCausalModelError(
                "CausalModel has more than one CausalRelation with the same id"
            )
        assumption_ids = [assumption.id for assumption in self.assumptions]
        if len(set(assumption_ids)) != len(assumption_ids):
            raise InvalidCausalModelError(
                "CausalModel has more than one Assumption with the same id"
            )
        known_entity_ids = set(entity_ids)
        known_assumption_ids = set(assumption_ids)
        for relation in self.relations:
            if relation.cause.id not in known_entity_ids:
                raise InvalidCausalModelError(
                    f"CausalRelation {relation.id!r} references unknown cause id "
                    f"{relation.cause.id!r}"
                )
            if relation.effect.id not in known_entity_ids:
                raise InvalidCausalModelError(
                    f"CausalRelation {relation.id!r} references unknown effect id "
                    f"{relation.effect.id!r}"
                )
            for assumption_id in relation.assumption_ids:
                if assumption_id not in known_assumption_ids:
                    raise InvalidCausalModelError(
                        f"CausalRelation {relation.id!r} references unknown assumption "
                        f"id {assumption_id!r}"
                    )

    def entity_by_id(self, entity_id: str) -> Cause | None:
        for entity in self.entities:
            if entity.id == entity_id:
                return entity
        return None

    def relation_by_id(self, relation_id: str) -> CausalRelation | None:
        for relation in self.relations:
            if relation.id == relation_id:
                return relation
        return None

    def assumption_by_id(self, assumption_id: str) -> Assumption | None:
        for assumption in self.assumptions:
            if assumption.id == assumption_id:
                return assumption
        return None

    def has_entity(self, entity_id: str) -> bool:
        return self.entity_by_id(entity_id) is not None

    def has_relation(self, relation_id: str) -> bool:
        return self.relation_by_id(relation_id) is not None

    def relations_from(self, entity_id: str) -> tuple[CausalRelation, ...]:
        """`docs/80` §7. Every relation whose `cause` is `entity_id`,
        in canonical (`relation_sort_key`) order."""
        return tuple(
            sorted(
                (r for r in self.relations if r.cause.id == entity_id),
                key=relation_sort_key,
            )
        )

    def relations_to(self, entity_id: str) -> tuple[CausalRelation, ...]:
        """`docs/80` §7. Every relation whose `effect` is `entity_id`,
        in canonical (`relation_sort_key`) order."""
        return tuple(
            sorted(
                (r for r in self.relations if r.effect.id == entity_id),
                key=relation_sort_key,
            )
        )

    def dependencies(self) -> tuple[Dependency, ...]:
        """`docs/80` §7. The full "depends-on" view -- one `Dependency`
        per `CausalRelation`, in canonical (`dependency_sort_key`)
        order."""
        return tuple(
            sorted(
                (dependency_from_relation(relation) for relation in self.relations),
                key=dependency_sort_key,
            )
        )

    def with_entity(self, entity: Cause) -> "CausalModel":
        """`docs/80` §7. A new `CausalModel` with `entity` added
        (replacing any existing entity of the same id) -- `self` is
        untouched."""
        remaining = tuple(e for e in self.entities if e.id != entity.id)
        return build_causal_model(
            entities=(*remaining, entity),
            relations=self.relations,
            assumptions=self.assumptions,
        )

    def with_relation(self, relation: CausalRelation) -> "CausalModel":
        """`docs/80` §7. A new `CausalModel` with `relation` added
        (replacing any existing relation of the same id) -- `self` is
        untouched. Raises `InvalidCausalModelError` if `relation`
        references an entity or assumption this model does not
        contain."""
        remaining = tuple(r for r in self.relations if r.id != relation.id)
        return build_causal_model(
            entities=self.entities,
            relations=(*remaining, relation),
            assumptions=self.assumptions,
        )

    def with_assumption(self, assumption: Assumption) -> "CausalModel":
        """`docs/80` §7. A new `CausalModel` with `assumption` added
        (replacing any existing assumption of the same id) -- `self`
        is untouched."""
        remaining = tuple(a for a in self.assumptions if a.id != assumption.id)
        return build_causal_model(
            entities=self.entities,
            relations=self.relations,
            assumptions=(*remaining, assumption),
        )

    def without_entity(self, entity_id: str) -> "CausalModel":
        """`docs/80` §7. A new `CausalModel` with the entity
        `entity_id` removed, along with every relation that referenced
        it (cascading removal -- a dangling relation is never a legal
        `CausalModel` state). `self` is untouched."""
        remaining_entities = tuple(e for e in self.entities if e.id != entity_id)
        remaining_relations = tuple(
            r
            for r in self.relations
            if r.cause.id != entity_id and r.effect.id != entity_id
        )
        return build_causal_model(
            entities=remaining_entities,
            relations=remaining_relations,
            assumptions=self.assumptions,
        )

    def without_relation(self, relation_id: str) -> "CausalModel":
        """`docs/80` §7. A new `CausalModel` with the relation
        `relation_id` removed -- `self` is untouched."""
        remaining = tuple(r for r in self.relations if r.id != relation_id)
        return build_causal_model(
            entities=self.entities, relations=remaining, assumptions=self.assumptions
        )


def build_causal_model(
    *,
    entities: Iterable[Cause] = (),
    relations: Iterable[CausalRelation] = (),
    assumptions: Iterable[Assumption] = (),
) -> CausalModel:
    """`docs/80` §7. The one constructor every caller should use --
    canonically sorts `entities`/`relations`/`assumptions` and
    validates uniqueness plus referential integrity in one step."""
    return CausalModel(
        entities=tuple(sorted(entities, key=entity_sort_key)),
        relations=tuple(sorted(relations, key=relation_sort_key)),
        assumptions=tuple(sorted(assumptions, key=assumption_sort_key)),
    )
