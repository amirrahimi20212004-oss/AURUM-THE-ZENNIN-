"""Domain model metadata inspection (`docs/77` §9, ADR-0061) -- a
lightweight projection of a `DomainModel` for browsing a registry
without materialising every equation/constraint's own callable.

Mirrors `feature_mining.metadata.FeatureMetadata`'s identical role: the
registry's own "metadata inspection" responsibility (the instruction's
own wording) returns this, not the full `DomainModel`, so a caller
enumerating a large registry never pays for deserialising evaluators it
has no intention of calling.
"""

from dataclasses import dataclass

from aurum_core.domain_models.model import DomainModel


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class DomainModelMetadata:
    """A summary view of one registered `DomainModel`. `order=True`
    sorts by `(identifier, name, domain_model_id)`, matching
    `DomainModel`'s own ordering exactly."""

    identifier: str
    name: str
    description: str
    domain_model_id: str
    variable_count: int
    equation_count: int
    constraint_count: int
    provenance: str
    confidence: str
    """`Decimal` rendered as `str` -- `DomainModelMetadata` is a
    read-only browsing view, not a value used in further arithmetic
    (which always happens against the full `DomainModel` via
    `executor.py`), so a plain string avoids importing `Decimal` into
    what is otherwise a purely descriptive, display-oriented shape."""


def summarise_domain_model(model: DomainModel) -> DomainModelMetadata:
    """`docs/77` §9. Every field copied directly from `model` -- never
    recomputed, so a summary can never drift from the model it
    describes."""
    return DomainModelMetadata(
        identifier=model.identifier,
        name=model.name,
        description=model.description,
        domain_model_id=model.domain_model_id,
        variable_count=len(model.variables),
        equation_count=len(model.equations),
        constraint_count=len(model.constraints),
        provenance=model.provenance,
        confidence=str(model.confidence),
    )
