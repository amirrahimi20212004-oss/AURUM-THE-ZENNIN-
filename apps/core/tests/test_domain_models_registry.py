"""The Domain Model Registry (`docs/77` §9, ADR-0061) -- in-memory,
no persistence."""

from decimal import Decimal

import pytest

from aurum_core.domain_models.model import DomainModel
from aurum_core.domain_models.registry import (
    DomainModelProvider,
    DomainModelRegistry,
    DuplicateDomainModelError,
    UnknownDomainModelError,
    get_registry,
    register_domain_model,
)
from support.domain_models_fixtures import make_simple_cost_model, make_variable

D = Decimal


def test_fresh_registry_is_empty() -> None:
    registry = DomainModelRegistry()
    assert len(registry) == 0
    assert registry.enumerate() == ()


def test_register_adds_a_model() -> None:
    registry = DomainModelRegistry()
    model = make_simple_cost_model()
    registry.register(model)
    assert len(registry) == 1


def test_register_rejects_duplicate_domain_model_id() -> None:
    registry = DomainModelRegistry()
    model = make_simple_cost_model()
    registry.register(model)
    with pytest.raises(DuplicateDomainModelError):
        registry.register(model)


def test_lookup_returns_the_registered_model() -> None:
    registry = DomainModelRegistry()
    model = make_simple_cost_model()
    registry.register(model)
    assert registry.lookup(model.domain_model_id) == model


def test_lookup_raises_for_unknown_id() -> None:
    registry = DomainModelRegistry()
    with pytest.raises(UnknownDomainModelError):
        registry.lookup("nonexistent")


def test_enumerate_returns_every_registered_model_sorted() -> None:
    registry = DomainModelRegistry()
    model = make_simple_cost_model()
    registry.register(model)
    assert registry.enumerate() == (model,)


def test_enumerate_is_stable_regardless_of_registration_order() -> None:
    from aurum_core.domain_models.model import build_domain_model

    registry_a = DomainModelRegistry()
    registry_b = DomainModelRegistry()

    x = make_variable(identifier="x", name="X")
    model_1 = build_domain_model(
        identifier="a",
        name="A",
        description="d",
        variables=(x,),
        provenance="p",
        confidence=D("0.5"),
    )
    model_2 = build_domain_model(
        identifier="b",
        name="B",
        description="d",
        variables=(x,),
        provenance="p",
        confidence=D("0.5"),
    )

    registry_a.register(model_1)
    registry_a.register(model_2)
    registry_b.register(model_2)
    registry_b.register(model_1)

    assert registry_a.enumerate() == registry_b.enumerate()


def test_metadata_returns_a_summary_of_one_model() -> None:
    registry = DomainModelRegistry()
    model = make_simple_cost_model()
    registry.register(model)
    metadata = registry.metadata(model.domain_model_id)
    assert metadata.domain_model_id == model.domain_model_id


def test_metadata_raises_for_unknown_id() -> None:
    registry = DomainModelRegistry()
    with pytest.raises(UnknownDomainModelError):
        registry.metadata("nonexistent")


def test_enumerate_metadata_matches_enumerate_order() -> None:
    registry = DomainModelRegistry()
    model = make_simple_cost_model()
    registry.register(model)
    metadata_list = registry.enumerate_metadata()
    models = registry.enumerate()
    assert [m.domain_model_id for m in metadata_list] == [
        m.domain_model_id for m in models
    ]


def test_len_reflects_registration_count() -> None:
    registry = DomainModelRegistry()
    assert len(registry) == 0
    registry.register(make_simple_cost_model())
    assert len(registry) == 1


# --- module-level singleton -----------------------------------------------------------


def test_get_registry_returns_the_same_instance_every_time() -> None:
    assert get_registry() is get_registry()


def test_register_domain_model_registers_into_the_singleton() -> None:
    from aurum_core.domain_models.model import build_domain_model

    x = make_variable(identifier="unique_singleton_var", name="X")
    model = build_domain_model(
        identifier="singleton_test_model_59",
        name="Singleton Test",
        description="d",
        variables=(x,),
        provenance="p",
        confidence=D("0.5"),
    )
    register_domain_model(model)
    assert get_registry().lookup(model.domain_model_id) == model


# --- DomainModelProvider Protocol -------------------------------------------------------


def test_domain_model_provider_is_runtime_checkable() -> None:
    class StubProvider:
        def provide_models(self) -> tuple[DomainModel, ...]:
            return (make_simple_cost_model(),)

    assert isinstance(StubProvider(), DomainModelProvider)


def test_an_incomplete_implementation_does_not_satisfy_the_protocol() -> None:
    class Empty:
        pass

    assert not isinstance(Empty(), DomainModelProvider)


def test_two_different_registries_are_independent() -> None:
    """Test isolation: constructing a fresh `DomainModelRegistry` never
    shares state with another instance or the module singleton."""
    registry_a = DomainModelRegistry()
    registry_b = DomainModelRegistry()
    registry_a.register(make_simple_cost_model())
    assert len(registry_a) == 1
    assert len(registry_b) == 0


def test_register_two_genuinely_different_models() -> None:
    from aurum_core.domain_models.model import build_domain_model

    registry = DomainModelRegistry()
    x = make_variable(identifier="unique_x_for_two_model_test", name="X")
    model_1 = build_domain_model(
        identifier="model_one",
        name="Model One",
        description="d",
        variables=(x,),
        provenance="p",
        confidence=D("0.5"),
    )
    model_2 = build_domain_model(
        identifier="model_two",
        name="Model Two",
        description="d",
        variables=(x,),
        provenance="p",
        confidence=D("0.5"),
    )
    registry.register(model_1)
    registry.register(model_2)
    assert len(registry) == 2
    assert {m.identifier for m in registry.enumerate()} == {"model_one", "model_two"}


def test_enumerate_metadata_of_an_empty_registry_is_empty() -> None:
    registry = DomainModelRegistry()
    assert registry.enumerate_metadata() == ()


def test_registry_repr_does_not_crash() -> None:
    """Not a public API guarantee, just a sanity check that nothing in
    the registry's own `__init__` breaks default object repr."""
    registry = DomainModelRegistry()
    assert "DomainModelRegistry" in repr(registry)


def test_register_then_lookup_round_trips_the_exact_model() -> None:
    registry = DomainModelRegistry()
    model = make_simple_cost_model()
    registry.register(model)
    assert registry.lookup(model.domain_model_id) is model


def test_metadata_variable_count_matches_the_registered_model() -> None:
    registry = DomainModelRegistry()
    model = make_simple_cost_model()
    registry.register(model)
    assert registry.metadata(model.domain_model_id).variable_count == len(
        model.variables
    )


def test_enumerate_metadata_length_matches_enumerate_length() -> None:
    registry = DomainModelRegistry()
    registry.register(make_simple_cost_model())
    assert len(registry.enumerate_metadata()) == len(registry.enumerate())


def test_a_concrete_provider_can_be_exercised_directly() -> None:
    """No implementation ships this milestone (module docstring), but
    the Protocol must genuinely be usable by a future adapter."""

    class StubProvider:
        def __init__(self, models: tuple[DomainModel, ...]) -> None:
            self._models = models

        def provide_models(self) -> tuple[DomainModel, ...]:
            return self._models

    model = make_simple_cost_model()
    provider = StubProvider((model,))
    assert provider.provide_models() == (model,)
