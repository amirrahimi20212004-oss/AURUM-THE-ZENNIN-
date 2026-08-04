"""`ExecutionContext` (`docs/81` §4, ADR-0065)."""

import pytest

from aurum_core.decision_graph.context import (
    ExecutionContext,
    JsonValue,
    UnknownContextKeyError,
    build_execution_context,
)


def test_build_execution_context_with_no_values_is_empty() -> None:
    context = build_execution_context()
    assert context.values == {}


def test_build_execution_context_with_values() -> None:
    context = build_execution_context({"a": 1, "b": "x"})
    assert context.get("a") == 1
    assert context.get("b") == "x"


def test_get_raises_for_unknown_key() -> None:
    context = build_execution_context()
    with pytest.raises(UnknownContextKeyError):
        context.get("missing")


def test_get_or_returns_default_for_unknown_key() -> None:
    context = build_execution_context()
    assert context.get_or("missing", "default") == "default"


def test_get_or_returns_actual_value_when_present() -> None:
    context = build_execution_context({"a": 1})
    assert context.get_or("a", "default") == 1


def test_has_true_for_known_key() -> None:
    context = build_execution_context({"a": 1})
    assert context.has("a")


def test_has_false_for_unknown_key() -> None:
    context = build_execution_context()
    assert not context.has("a")


def test_with_values_adds_new_keys() -> None:
    context = build_execution_context({"a": 1})
    updated = context.with_values({"b": 2})
    assert updated.get("a") == 1
    assert updated.get("b") == 2


def test_with_values_overwrites_existing_keys() -> None:
    context = build_execution_context({"a": 1})
    updated = context.with_values({"a": 2})
    assert updated.get("a") == 2


def test_with_values_does_not_mutate_the_original() -> None:
    context = build_execution_context({"a": 1})
    context.with_values({"a": 2})
    assert context.get("a") == 1


def test_with_values_returns_a_new_context() -> None:
    context = build_execution_context({"a": 1})
    updated = context.with_values({"b": 2})
    assert updated is not context


# --- JsonValue coverage ----------------------------------------------------------------------


def test_context_accepts_string_value() -> None:
    assert build_execution_context({"a": "x"}).get("a") == "x"


def test_context_accepts_int_value() -> None:
    assert build_execution_context({"a": 1}).get("a") == 1


def test_context_accepts_float_value() -> None:
    assert build_execution_context({"a": 1.5}).get("a") == 1.5


def test_context_accepts_bool_value() -> None:
    assert build_execution_context({"a": True}).get("a") is True


def test_context_accepts_none_value() -> None:
    assert build_execution_context({"a": None}).get("a") is None


def test_context_accepts_list_value() -> None:
    assert build_execution_context({"a": [1, 2, 3]}).get("a") == [1, 2, 3]


def test_context_accepts_dict_value() -> None:
    assert build_execution_context({"a": {"nested": 1}}).get("a") == {"nested": 1}


def test_context_accepts_nested_structures() -> None:
    value: dict[str, JsonValue] = {"a": [1, {"b": [2, 3]}, None]}
    assert build_execution_context(value).get("a") == value["a"]


# --- immutability and equality ----------------------------------------------------------------


def test_context_is_frozen() -> None:
    context = build_execution_context({"a": 1})
    with pytest.raises(AttributeError):
        context.values = {}  # type: ignore[misc]


def test_context_equality_is_structural() -> None:
    assert build_execution_context({"a": 1}) == build_execution_context({"a": 1})


def test_context_is_an_execution_context_instance() -> None:
    assert isinstance(build_execution_context(), ExecutionContext)
