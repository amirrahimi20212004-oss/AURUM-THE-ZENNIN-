"""`CausalRelation`/`Dependency` (`docs/80` §6, ADR-0064) -- the one
atomic causal edge this package has, and its inverse ("depends-on")
view. **No `order=True` on either** -- both embed `Cause`/`Effect`
values rather than plain scalar fields; an explicit `relation_sort_key`
/`dependency_sort_key` keeps every sequence of either canonically
ordered without leaning on nested-dataclass default comparison, the
same discipline `aurum_core.knowledge_graph_engine` established for
`Relation`/`Fact` (Milestone 61) even where the nesting itself would
not have raised.

A direct self-loop (`cause.id == effect.id`) is structurally legal --
"causal loops" (the milestone's own named testing category) are a
first-class scenario this package reasons about correctly, not an
error to reject at construction.
"""

from dataclasses import dataclass

from aurum_core.causal_reasoning.entities import Cause, Effect


class InvalidCausalRelationError(ValueError):
    """Raised when a caller-supplied `CausalRelation` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class CausalRelation:
    """One atomic, asserted causal edge: `cause` structurally leads to
    `effect`, via `mechanism` (an open-string account of how/why --
    never a probability, never a magnitude). `assumption_ids`
    references zero or more `Assumption`s this relation's own validity
    depends on -- validated against a `CausalModel`'s own assumption
    registry by `validation.validate_assumptions`, not by
    `CausalRelation` itself (which cannot see the rest of the model)."""

    id: str
    cause: Cause
    effect: Effect
    mechanism: str
    assumption_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise InvalidCausalRelationError("CausalRelation id must not be empty")
        if not self.mechanism.strip():
            raise InvalidCausalRelationError(
                f"CausalRelation {self.id!r} mechanism must not be empty"
            )


def relation_sort_key(relation: CausalRelation) -> str:
    """`docs/80` §6. The canonical order `CausalRelation` sequences are
    iterated in -- `id`, the one field guaranteed unique within a
    `CausalModel`."""
    return relation.id


def build_causal_relation(
    *,
    id: str,
    cause: Cause,
    effect: Effect,
    mechanism: str,
    assumption_ids: tuple[str, ...] = (),
) -> CausalRelation:
    """`docs/80` §6. The one constructor every caller should use."""
    return CausalRelation(
        id=id,
        cause=cause,
        effect=effect,
        mechanism=mechanism,
        assumption_ids=assumption_ids,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class Dependency:
    """The "depends-on" view of one `CausalRelation`: `dependent`
    depends on `depends_on`, via the relation named by `relation_id`.
    Always derived from an existing `CausalRelation`
    (`dependency_from_relation`) -- never independently asserted, so a
    `Dependency` can never reference a relation the model does not
    actually have."""

    dependent: Effect
    depends_on: Cause
    relation_id: str


def dependency_sort_key(dependency: Dependency) -> tuple[str, str]:
    """`docs/80` §6. Canonical order: `dependent.id` then
    `depends_on.id`."""
    return (dependency.dependent.id, dependency.depends_on.id)


def dependency_from_relation(relation: CausalRelation) -> Dependency:
    """`docs/80` §6. The one constructor every caller should use --
    `Dependency` is always a derived projection of a `CausalRelation`,
    never built by hand."""
    return Dependency(
        dependent=relation.effect, depends_on=relation.cause, relation_id=relation.id
    )
