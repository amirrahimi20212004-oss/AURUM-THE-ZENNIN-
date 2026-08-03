"""`Cause`/`Effect` (`docs/80` §4, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.entities import (
    Cause,
    Effect,
    InvalidEntityError,
    as_cause,
    as_effect,
    entity_sort_key,
)

# --- construction and validation ------------------------------------------------------


def test_cause_constructs_with_id_and_label() -> None:
    cause = Cause(id="a", label="A")
    assert cause.id == "a"
    assert cause.label == "A"


def test_effect_constructs_with_id_and_label() -> None:
    effect = Effect(id="b", label="B")
    assert effect.id == "b"
    assert effect.label == "B"


def test_cause_rejects_empty_id() -> None:
    with pytest.raises(InvalidEntityError):
        Cause(id="", label="A")


def test_cause_rejects_blank_id() -> None:
    with pytest.raises(InvalidEntityError):
        Cause(id="   ", label="A")


def test_cause_rejects_empty_label() -> None:
    with pytest.raises(InvalidEntityError):
        Cause(id="a", label="")


def test_cause_rejects_blank_label() -> None:
    with pytest.raises(InvalidEntityError):
        Cause(id="a", label="   ")


def test_effect_rejects_empty_id() -> None:
    with pytest.raises(InvalidEntityError):
        Effect(id="", label="B")


def test_effect_rejects_empty_label() -> None:
    with pytest.raises(InvalidEntityError):
        Effect(id="b", label="")


def test_cause_error_message_names_the_type() -> None:
    with pytest.raises(InvalidEntityError, match="Cause"):
        Cause(id="", label="A")


def test_effect_error_message_names_the_type() -> None:
    with pytest.raises(InvalidEntityError, match="Effect"):
        Effect(id="", label="B")


def test_cause_label_error_message_names_the_id() -> None:
    with pytest.raises(InvalidEntityError, match="a"):
        Cause(id="a", label="")


def test_effect_label_error_message_names_the_id() -> None:
    with pytest.raises(InvalidEntityError, match="b"):
        Effect(id="b", label="")


# --- immutability ------------------------------------------------------------------------


def test_cause_is_frozen() -> None:
    cause = Cause(id="a", label="A")
    with pytest.raises(AttributeError):
        cause.id = "z"  # type: ignore[misc]


def test_effect_is_frozen() -> None:
    effect = Effect(id="b", label="B")
    with pytest.raises(AttributeError):
        effect.id = "z"  # type: ignore[misc]


def test_cause_has_no_dict_slots() -> None:
    cause = Cause(id="a", label="A")
    assert not hasattr(cause, "__dict__")


# --- equality and hashing ------------------------------------------------------------


def test_cause_equality_is_structural() -> None:
    assert Cause(id="a", label="A") == Cause(id="a", label="A")


def test_cause_inequality_on_different_label() -> None:
    assert Cause(id="a", label="A") != Cause(id="a", label="Different")


def test_cause_inequality_on_different_id() -> None:
    assert Cause(id="a", label="A") != Cause(id="b", label="A")


def test_cause_is_hashable() -> None:
    assert {Cause(id="a", label="A")} == {Cause(id="a", label="A")}


def test_cause_and_effect_with_same_fields_are_not_equal() -> None:
    """Different dataclass types are never equal, even with identical
    field values -- `Cause`/`Effect` are positionally distinguished."""
    assert Cause(id="a", label="A") != Effect(id="a", label="A")  # type: ignore[comparison-overlap]


# --- ordering (order=True) ------------------------------------------------------------


def test_cause_orders_by_id_then_label() -> None:
    assert Cause(id="a", label="Z") < Cause(id="b", label="A")


def test_cause_sorts_stably() -> None:
    causes = [
        Cause(id="c", label="C"),
        Cause(id="a", label="A"),
        Cause(id="b", label="B"),
    ]
    assert sorted(causes) == [
        Cause(id="a", label="A"),
        Cause(id="b", label="B"),
        Cause(id="c", label="C"),
    ]


# --- as_effect / as_cause round-tripping ----------------------------------------------


def test_as_effect_preserves_id_and_label() -> None:
    cause = Cause(id="a", label="A")
    effect = as_effect(cause)
    assert effect.id == "a"
    assert effect.label == "A"


def test_as_cause_preserves_id_and_label() -> None:
    effect = Effect(id="b", label="B")
    cause = as_cause(effect)
    assert cause.id == "b"
    assert cause.label == "B"


def test_as_effect_round_trips_through_as_cause() -> None:
    cause = Cause(id="a", label="A")
    assert as_cause(as_effect(cause)) == cause


def test_as_cause_round_trips_through_as_effect() -> None:
    effect = Effect(id="b", label="B")
    assert as_effect(as_cause(effect)) == effect


def test_as_effect_returns_an_effect_instance() -> None:
    assert isinstance(as_effect(Cause(id="a", label="A")), Effect)


def test_as_cause_returns_a_cause_instance() -> None:
    assert isinstance(as_cause(Effect(id="b", label="B")), Cause)


# --- entity_sort_key ---------------------------------------------------------------------


def test_entity_sort_key_of_cause_is_its_id() -> None:
    assert entity_sort_key(Cause(id="a", label="A")) == "a"


def test_entity_sort_key_of_effect_is_its_id() -> None:
    assert entity_sort_key(Effect(id="b", label="B")) == "b"


def test_entity_sort_key_sorts_a_mixed_cause_effect_free_sequence() -> None:
    causes = [Cause(id="c", label="C"), Cause(id="a", label="A")]
    assert sorted(causes, key=entity_sort_key) == [
        Cause(id="a", label="A"),
        Cause(id="c", label="C"),
    ]
