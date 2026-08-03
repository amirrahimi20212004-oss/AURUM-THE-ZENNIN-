"""`Cause` and `Effect` (`docs/80` §4, ADR-0064) -- the two positional
roles one entity can play in a `CausalRelation`. **The distinction is
positional, not conceptual**: the same real-world entity is a `Cause`
in one relation and an `Effect` in another (B causes C, while B is
itself an effect of A) -- exactly the same "identical shape,
distinguished by position" discipline `aurum_core.knowledge_graph_
engine.properties.Property`/`Attribute` established (Milestone 61).

Both are open-vocabulary: `id` is a caller-assigned, stable identity
(mirroring `knowledge_graph_engine.Node.id`); `label` is an open
string, never a closed ontology.
"""

from dataclasses import dataclass


class InvalidEntityError(ValueError):
    """Raised when a caller-supplied `Cause`/`Effect` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Cause:
    """An entity in the causal model, in the "cause" position of one
    or more `CausalRelation`s."""

    id: str
    label: str

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise InvalidEntityError("Cause id must not be empty")
        if not self.label.strip():
            raise InvalidEntityError(f"Cause {self.id!r} label must not be empty")


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Effect:
    """An entity in the causal model, in the "effect" position of one
    or more `CausalRelation`s. Identical shape to `Cause`, deliberately
    -- see the module docstring for why these are two types rather
    than one reused in both positions."""

    id: str
    label: str

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise InvalidEntityError("Effect id must not be empty")
        if not self.label.strip():
            raise InvalidEntityError(f"Effect {self.id!r} label must not be empty")


def as_effect(cause: Cause) -> Effect:
    """`docs/80` §4. The same entity, reinterpreted in the effect
    position -- used wherever an id already known as a `Cause`
    (typically the sole entity registry a `CausalModel` keeps) needs to
    appear as the effect side of some other relation."""
    return Effect(id=cause.id, label=cause.label)


def as_cause(effect: Effect) -> Cause:
    """`docs/80` §4. The mirror of `as_effect`."""
    return Cause(id=effect.id, label=effect.label)


def entity_sort_key(entity: Cause | Effect) -> str:
    """`docs/80` §4. The canonical order `Cause`/`Effect` sequences are
    iterated in -- `id`, the one field guaranteed unique within a
    `CausalModel`'s own entity registry. Safe across the two types
    because it never compares them directly (`Cause`/`Effect` are
    never mixed in the same sequence in this package -- see `relations
    .py`'s own docstring for the analogous `Term`/`Entity` hazard this
    sidesteps by construction, not by an explicit sort-key workaround)."""
    return entity.id
