"""`Intervention`/`apply_intervention` (`docs/80` §11, ADR-0064) -- a
structural modification actually *applied* to a `CausalModel`: add or
remove an entity or relation, or invalidate an assumption. Distinct
from `Counterfactual` (`counterfactuals.py`) -- an `Intervention` is
applied for real, becoming part of a `ReasoningSession`'s own recorded
"intervention history" (the milestone's own words); a `Counterfactual`
is evaluated read-only, the model it was checked against left
untouched. The two share an identical shape (`validate_modification_
shape` below is the one place that shape's rules are defined), but
remain two distinct types, per the milestone's own required-type list.

**No `order=True`.** `target_id`/`new_entity`/`new_relation` are all
nullable (exactly one is set, depending on `kind`) -- the identical
hazard `aurum_core.knowledge_graph_engine.versioning.Version` (M61)
and `aurum_core.symbolic_reasoning.terms` (M60) each document their
own way: `None < "x"` raises `TypeError` in Python. `intervention_
sort_key` uses only `id`, always populated.
"""

from dataclasses import dataclass

from aurum_core.causal_reasoning.entities import Cause
from aurum_core.causal_reasoning.model import CausalModel
from aurum_core.causal_reasoning.relations import CausalRelation

KNOWN_MODIFICATION_KINDS = (
    "add_entity",
    "remove_entity",
    "add_relation",
    "remove_relation",
    "invalidate_assumption",
)
"""Documented for reference -- `kind` is an open string, never a
closed vocabulary; a caller-defined kind outside this tuple is legal,
it simply skips the extra field-presence validation
`validate_modification_shape` applies to these five known shapes.
`"invalidate_assumption"` answers "if assumption A changed" (the
milestone's own example): every `CausalRelation` whose own
`assumption_ids` names the target assumption is removed, since its
declared precondition no longer holds -- see `apply_intervention`."""


class InvalidInterventionError(ValueError):
    """Raised when a caller-supplied `Intervention` is internally
    inconsistent -- never silently repaired."""


def validate_modification_shape(
    *,
    type_name: str,
    id: str,
    kind: str,
    description: str,
    target_id: str | None,
    new_entity: Cause | None,
    new_relation: CausalRelation | None,
    error_type: type[ValueError],
) -> None:
    """`docs/80` §11. The one place `Intervention`'s and
    `Counterfactual`'s shared shape rules are defined -- both types'
    own `__post_init__` call this rather than duplicating it.
    `type_name` (`"Intervention"`/`"Counterfactual"`) and `error_type`
    let each caller keep its own distinct name in every raised message
    and its own distinct exception type."""
    if not id.strip():
        raise error_type(f"{type_name} id must not be empty")
    if not kind.strip():
        raise error_type(f"{type_name} kind must not be empty")
    if not description.strip():
        raise error_type(f"{type_name} {id!r} description must not be empty")
    if kind in ("remove_entity", "remove_relation", "invalidate_assumption"):
        if target_id is None:
            raise error_type(f"{type_name} {id!r} of kind {kind!r} requires target_id")
        if new_entity is not None or new_relation is not None:
            raise error_type(
                f"{type_name} {id!r} of kind {kind!r} must not carry "
                "new_entity/new_relation"
            )
    elif kind == "add_entity":
        if new_entity is None:
            raise error_type(
                f"{type_name} {id!r} of kind 'add_entity' requires new_entity"
            )
        if target_id is not None or new_relation is not None:
            raise error_type(
                f"{type_name} {id!r} of kind 'add_entity' must not carry "
                "target_id/new_relation"
            )
    elif kind == "add_relation":
        if new_relation is None:
            raise error_type(
                f"{type_name} {id!r} of kind 'add_relation' requires new_relation"
            )
        if target_id is not None or new_entity is not None:
            raise error_type(
                f"{type_name} {id!r} of kind 'add_relation' must not carry "
                "target_id/new_entity"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class Intervention:
    """One structural modification. Exactly one of `target_id` (for
    `"remove_entity"`/`"remove_relation"`/`"invalidate_assumption"`),
    `new_entity` (for `"add_entity"`), or `new_relation` (for
    `"add_relation"`) is set, for each of the five known kinds --
    validated at construction."""

    id: str
    kind: str
    description: str
    target_id: str | None = None
    new_entity: Cause | None = None
    new_relation: CausalRelation | None = None

    def __post_init__(self) -> None:
        validate_modification_shape(
            type_name="Intervention",
            id=self.id,
            kind=self.kind,
            description=self.description,
            target_id=self.target_id,
            new_entity=self.new_entity,
            new_relation=self.new_relation,
            error_type=InvalidInterventionError,
        )


def intervention_sort_key(intervention: Intervention) -> str:
    """`docs/80` §11. The canonical order `Intervention` sequences are
    iterated in -- `id`, the one field always populated."""
    return intervention.id


def build_intervention(
    *,
    id: str,
    kind: str,
    description: str,
    target_id: str | None = None,
    new_entity: Cause | None = None,
    new_relation: CausalRelation | None = None,
) -> Intervention:
    """`docs/80` §11. The one constructor every caller should use."""
    return Intervention(
        id=id,
        kind=kind,
        description=description,
        target_id=target_id,
        new_entity=new_entity,
        new_relation=new_relation,
    )


def apply_intervention(model: CausalModel, intervention: Intervention) -> CausalModel:
    """`docs/80` §11. "Intervention simulation": applies `intervention`
    to `model`, returning a *new* `CausalModel` -- `model` itself is
    untouched, the same immutability every mutator in this package
    follows. Deterministic and pure; raises `InvalidInterventionError`
    for a `kind` this function does not know how to apply."""
    if intervention.kind == "remove_entity":
        assert intervention.target_id is not None
        return model.without_entity(intervention.target_id)
    if intervention.kind == "remove_relation":
        assert intervention.target_id is not None
        return model.without_relation(intervention.target_id)
    if intervention.kind == "add_entity":
        assert intervention.new_entity is not None
        return model.with_entity(intervention.new_entity)
    if intervention.kind == "add_relation":
        assert intervention.new_relation is not None
        return model.with_relation(intervention.new_relation)
    if intervention.kind == "invalidate_assumption":
        assert intervention.target_id is not None
        assumption_id = intervention.target_id
        updated_model = model
        for relation in model.relations:
            if assumption_id in relation.assumption_ids:
                updated_model = updated_model.without_relation(relation.id)
        return updated_model
    raise InvalidInterventionError(
        f"cannot simulate Intervention {intervention.id!r}: unknown kind {intervention.kind!r}"
    )
