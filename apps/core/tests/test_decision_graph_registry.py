"""`NodeRegistry` (`docs/81` §11, "Plugin Ready", ADR-0065)."""

import pytest

from aurum_core.decision_graph.context import build_execution_context
from aurum_core.decision_graph.outcomes import build_success_outcome
from aurum_core.decision_graph.registry import (
    DuplicateHandlerError,
    NodeRegistry,
    UnknownHandlerError,
    build_node_registry,
)

_HANDLER_A = lambda ctx: build_success_outcome(outputs={"a": 1})  # noqa: E731
_HANDLER_B = lambda ctx: build_success_outcome(outputs={"b": 2})  # noqa: E731


def test_build_node_registry_empty() -> None:
    registry = build_node_registry()
    assert registry.names() == ()


def test_build_node_registry_with_handlers() -> None:
    registry = build_node_registry({"a": _HANDLER_A})
    assert registry.has("a")


def test_get_returns_the_registered_handler() -> None:
    registry = build_node_registry({"a": _HANDLER_A})
    handler = registry.get("a")
    outcome = handler(build_execution_context())
    assert outcome.outputs == {"a": 1}


def test_get_raises_for_unknown_name() -> None:
    registry = build_node_registry()
    with pytest.raises(UnknownHandlerError):
        registry.get("nope")


def test_has_true_for_registered() -> None:
    registry = build_node_registry({"a": _HANDLER_A})
    assert registry.has("a")


def test_has_false_for_unregistered() -> None:
    registry = build_node_registry()
    assert not registry.has("a")


def test_names_returns_sorted_registered_names() -> None:
    registry = build_node_registry({"c": _HANDLER_A, "a": _HANDLER_B})
    assert registry.names() == ("a", "c")


# --- with_handler (immutable mutator) ------------------------------------------------------


def test_with_handler_adds_a_new_handler() -> None:
    registry = build_node_registry()
    updated = registry.with_handler("a", _HANDLER_A)
    assert updated.has("a")


def test_with_handler_does_not_mutate_the_original() -> None:
    registry = build_node_registry()
    registry.with_handler("a", _HANDLER_A)
    assert not registry.has("a")


def test_with_handler_returns_a_new_registry() -> None:
    registry = build_node_registry()
    updated = registry.with_handler("a", _HANDLER_A)
    assert updated is not registry


def test_with_handler_rejects_a_duplicate_name() -> None:
    registry = build_node_registry({"a": _HANDLER_A})
    with pytest.raises(DuplicateHandlerError):
        registry.with_handler("a", _HANDLER_B)


def test_with_handler_rejects_empty_name() -> None:
    registry = build_node_registry()
    with pytest.raises(ValueError, match="empty"):
        registry.with_handler("", _HANDLER_A)


def test_with_handler_can_be_chained() -> None:
    registry = (
        build_node_registry()
        .with_handler("a", _HANDLER_A)
        .with_handler("b", _HANDLER_B)
    )
    assert registry.names() == ("a", "b")


# --- immutability, equality ------------------------------------------------------------------


def test_registry_is_frozen() -> None:
    registry = build_node_registry()
    with pytest.raises(AttributeError):
        registry.handlers = {}  # type: ignore[misc]


def test_registry_is_a_node_registry_instance() -> None:
    assert isinstance(build_node_registry(), NodeRegistry)
