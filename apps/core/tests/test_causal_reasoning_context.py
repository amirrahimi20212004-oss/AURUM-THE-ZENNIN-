"""`ReasoningContext` (`docs/80` §17, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.context import (
    InvalidReasoningContextError,
    ReasoningContext,
    build_reasoning_context,
    reasoning_context_sort_key,
    with_active_assumption,
    without_active_assumption,
)

# --- construction and validation ------------------------------------------------------


def test_context_constructs_with_defaults() -> None:
    context = ReasoningContext(id="ctx-1", description="default")
    assert context.id == "ctx-1"
    assert context.description == "default"
    assert context.active_assumption_ids == ()


def test_context_constructs_with_active_assumptions() -> None:
    context = ReasoningContext(
        id="ctx-1", description="d", active_assumption_ids=("a", "b")
    )
    assert context.active_assumption_ids == ("a", "b")


def test_context_rejects_empty_id() -> None:
    with pytest.raises(InvalidReasoningContextError):
        ReasoningContext(id="", description="d")


def test_context_rejects_blank_id() -> None:
    with pytest.raises(InvalidReasoningContextError):
        ReasoningContext(id="   ", description="d")


def test_context_rejects_empty_description() -> None:
    with pytest.raises(InvalidReasoningContextError):
        ReasoningContext(id="ctx-1", description="")


def test_context_error_message_names_the_id() -> None:
    with pytest.raises(InvalidReasoningContextError, match="ctx-1"):
        ReasoningContext(id="ctx-1", description="")


# --- immutability ------------------------------------------------------------------------


def test_context_is_frozen() -> None:
    context = ReasoningContext(id="ctx-1", description="d")
    with pytest.raises(AttributeError):
        context.id = "z"  # type: ignore[misc]


# --- equality and ordering -----------------------------------------------------------------


def test_context_equality_is_structural() -> None:
    a = ReasoningContext(id="c", description="d", active_assumption_ids=("x",))
    b = ReasoningContext(id="c", description="d", active_assumption_ids=("x",))
    assert a == b


def test_context_is_hashable() -> None:
    context = ReasoningContext(id="c", description="d")
    assert {context} == {context}


# --- build_reasoning_context ----------------------------------------------------------------


def test_build_reasoning_context_constructs_equivalent_value() -> None:
    built = build_reasoning_context(id="c", description="d")
    assert built == ReasoningContext(id="c", description="d")


def test_build_reasoning_context_accepts_active_assumption_ids() -> None:
    built = build_reasoning_context(
        id="c", description="d", active_assumption_ids=("a",)
    )
    assert built.active_assumption_ids == ("a",)


# --- reasoning_context_sort_key -------------------------------------------------------------


def test_reasoning_context_sort_key_is_id() -> None:
    assert (
        reasoning_context_sort_key(ReasoningContext(id="ctx-9", description="d"))
        == "ctx-9"
    )


# --- with_active_assumption -----------------------------------------------------------------


def test_with_active_assumption_adds_a_new_assumption() -> None:
    context = build_reasoning_context(id="c", description="d")
    updated = with_active_assumption(context, "asm-1")
    assert updated.active_assumption_ids == ("asm-1",)


def test_with_active_assumption_appends_to_existing() -> None:
    context = build_reasoning_context(
        id="c", description="d", active_assumption_ids=("asm-1",)
    )
    updated = with_active_assumption(context, "asm-2")
    assert updated.active_assumption_ids == ("asm-1", "asm-2")


def test_with_active_assumption_is_a_no_op_if_already_present() -> None:
    context = build_reasoning_context(
        id="c", description="d", active_assumption_ids=("asm-1",)
    )
    updated = with_active_assumption(context, "asm-1")
    assert updated is context


def test_with_active_assumption_does_not_mutate_the_original() -> None:
    context = build_reasoning_context(id="c", description="d")
    with_active_assumption(context, "asm-1")
    assert context.active_assumption_ids == ()


def test_with_active_assumption_preserves_id_and_description() -> None:
    context = build_reasoning_context(id="c", description="d")
    updated = with_active_assumption(context, "asm-1")
    assert updated.id == "c"
    assert updated.description == "d"


# --- without_active_assumption --------------------------------------------------------------


def test_without_active_assumption_removes_an_assumption() -> None:
    context = build_reasoning_context(
        id="c", description="d", active_assumption_ids=("asm-1", "asm-2")
    )
    updated = without_active_assumption(context, "asm-1")
    assert updated.active_assumption_ids == ("asm-2",)


def test_without_active_assumption_is_a_no_op_if_absent() -> None:
    context = build_reasoning_context(
        id="c", description="d", active_assumption_ids=("asm-1",)
    )
    updated = without_active_assumption(context, "asm-9")
    assert updated.active_assumption_ids == ("asm-1",)


def test_without_active_assumption_does_not_mutate_the_original() -> None:
    context = build_reasoning_context(
        id="c", description="d", active_assumption_ids=("asm-1",)
    )
    without_active_assumption(context, "asm-1")
    assert context.active_assumption_ids == ("asm-1",)


def test_without_active_assumption_can_empty_the_set() -> None:
    context = build_reasoning_context(
        id="c", description="d", active_assumption_ids=("asm-1",)
    )
    updated = without_active_assumption(context, "asm-1")
    assert updated.active_assumption_ids == ()


def test_with_then_without_active_assumption_round_trips() -> None:
    context = build_reasoning_context(id="c", description="d")
    added = with_active_assumption(context, "asm-1")
    removed = without_active_assumption(added, "asm-1")
    assert removed.active_assumption_ids == ()
