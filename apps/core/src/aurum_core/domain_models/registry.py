"""The Domain Model Registry (`docs/77` §9, ADR-0061) -- the in-memory
catalogue of every domain model this process knows about.

**No persistence** -- the instruction's own explicit constraint,
mirrored exactly from `feature_mining.registry.FeatureRegistry`'s
identical "in-code, entirely in-memory" precedent: this module owns no
schema, no table, no migration. A model's identity lives only as long
as the process that registered it.

`DomainModelProvider` lives here, not in `protocols.py`, because it is
the one Protocol in this package that names `DomainModel` directly --
placing it in the true-leaf `protocols.py` would create a cycle
(`protocols.py` -> `model.py` -> ... -> `protocols.py`). It has **zero
concrete implementations this milestone** -- the identical "ship the
seam, not the engine" precedent `research_intelligence.providers
.ResearchProvider` and `validation_evidence_engine.interfaces`
established, existing so a future domain-specific milestone (a concrete
financial or scientific model source) has one contract to implement
against.
"""

from typing import Protocol, runtime_checkable

from aurum_core.domain_models.metadata import (
    DomainModelMetadata,
    summarise_domain_model,
)
from aurum_core.domain_models.model import DomainModel


class DuplicateDomainModelError(ValueError):
    """Raised by `register` when a `DomainModel` with the same
    `domain_model_id` is already registered -- refuses silently
    overwriting, the identical discipline `feature_mining.registry
    .FeatureRegistry.register` establishes for `(feature_id, version)`.
    """


class UnknownDomainModelError(KeyError):
    """Raised by `lookup`/`metadata` for an identifier nothing has
    registered."""


@runtime_checkable
class DomainModelProvider(Protocol):
    """The shape a provider must satisfy to supply domain models --
    never imported or instantiated by anything in this milestone."""

    def provide_models(self) -> tuple[DomainModel, ...]: ...


class DomainModelRegistry:
    """A fresh, empty registry -- tests construct their own instance to
    exercise duplicate/lookup/enumeration behaviour in isolation; the
    module-level singleton (`get_registry()`) is what a real caller
    registers into."""

    def __init__(self) -> None:
        self._models: dict[str, DomainModel] = {}

    def register(self, model: DomainModel) -> None:
        if model.domain_model_id in self._models:
            raise DuplicateDomainModelError(
                f"a domain model with domain_model_id {model.domain_model_id!r} "
                "is already registered — a genuinely different model must use "
                "different variables or a different identifier/name, never "
                "overwrite this one"
            )
        self._models[model.domain_model_id] = model

    def lookup(self, domain_model_id: str) -> DomainModel:
        if domain_model_id not in self._models:
            raise UnknownDomainModelError(
                f"no domain model with domain_model_id {domain_model_id!r} is registered"
            )
        return self._models[domain_model_id]

    def enumerate(self) -> tuple[DomainModel, ...]:
        """`docs/77` §9. Every registered model, sorted -- so the result
        never depends on registration order."""
        return tuple(sorted(self._models.values()))

    def metadata(self, domain_model_id: str) -> DomainModelMetadata:
        """`docs/77` §9's own "metadata inspection" responsibility, for
        one model."""
        return summarise_domain_model(self.lookup(domain_model_id))

    def enumerate_metadata(self) -> tuple[DomainModelMetadata, ...]:
        """`docs/77` §9. Every registered model's own metadata, in the
        identical order `enumerate()` returns the full models."""
        return tuple(summarise_domain_model(m) for m in self.enumerate())

    def __len__(self) -> int:
        return len(self._models)


_REGISTRY = DomainModelRegistry()


def get_registry() -> DomainModelRegistry:
    """The single, process-wide registry a real caller registers real
    domain models into. Mirrors `feature_mining.registry.get_registry`
    exactly."""
    return _REGISTRY


def register_domain_model(model: DomainModel) -> None:
    """Convenience wrapper -- equivalent to
    `get_registry().register(model)`."""
    _REGISTRY.register(model)
