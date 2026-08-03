"""`CausalStore`/`CausalModelStore` (`docs/80` §21, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.entities import Cause
from aurum_core.causal_reasoning.model import build_causal_model
from aurum_core.causal_reasoning.store import CausalModelStore, build_causal_model_store

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")


def test_causal_model_store_current_model_returns_the_wrapped_model() -> None:
    model = build_causal_model(entities=(A,))
    store = build_causal_model_store(model)
    assert store.current_model() == model


def test_causal_model_store_with_model_returns_a_new_store() -> None:
    model = build_causal_model(entities=(A,))
    other_model = build_causal_model(entities=(B,))
    store = build_causal_model_store(model)
    updated_store = store.with_model(other_model)
    assert updated_store.current_model() == other_model


def test_causal_model_store_with_model_does_not_mutate_the_original() -> None:
    model = build_causal_model(entities=(A,))
    other_model = build_causal_model(entities=(B,))
    store = build_causal_model_store(model)
    store.with_model(other_model)
    assert store.current_model() == model


def test_causal_model_store_is_frozen() -> None:
    store = build_causal_model_store(build_causal_model(entities=(A,)))
    with pytest.raises(AttributeError):
        store.model = build_causal_model()  # type: ignore[misc]


def test_causal_model_store_is_a_causal_model_store_instance() -> None:
    store = build_causal_model_store(build_causal_model(entities=(A,)))
    assert isinstance(store, CausalModelStore)


def test_causal_model_store_equality_is_structural() -> None:
    model = build_causal_model(entities=(A,))
    first = build_causal_model_store(model)
    second = build_causal_model_store(model)
    assert first == second


def test_causal_model_store_satisfies_the_causal_store_protocol_shape() -> None:
    store = build_causal_model_store(build_causal_model(entities=(A,)))
    assert hasattr(store, "current_model")
    assert callable(store.current_model)


def test_causal_model_store_can_hold_an_empty_model() -> None:
    store = build_causal_model_store(build_causal_model())
    assert store.current_model() == build_causal_model()


def test_with_model_can_be_chained() -> None:
    store = build_causal_model_store(build_causal_model(entities=(A,)))
    final = store.with_model(build_causal_model(entities=(B,))).with_model(
        build_causal_model(entities=(A, B))
    )
    assert final.current_model().has_entity("a")
    assert final.current_model().has_entity("b")
