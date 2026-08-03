"""`Assumption` (`docs/80` §5, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.assumptions import (
    Assumption,
    InvalidAssumptionError,
    assumption_sort_key,
    build_assumption,
)

# --- construction and validation ------------------------------------------------------


def test_assumption_constructs_with_id_and_description() -> None:
    assumption = Assumption(id="asm-1", description="the mechanism holds")
    assert assumption.id == "asm-1"
    assert assumption.description == "the mechanism holds"


def test_assumption_rejects_empty_id() -> None:
    with pytest.raises(InvalidAssumptionError):
        Assumption(id="", description="d")


def test_assumption_rejects_blank_id() -> None:
    with pytest.raises(InvalidAssumptionError):
        Assumption(id="   ", description="d")


def test_assumption_rejects_empty_description() -> None:
    with pytest.raises(InvalidAssumptionError):
        Assumption(id="asm-1", description="")


def test_assumption_rejects_blank_description() -> None:
    with pytest.raises(InvalidAssumptionError):
        Assumption(id="asm-1", description="   ")


def test_assumption_error_message_names_the_id() -> None:
    with pytest.raises(InvalidAssumptionError, match="asm-1"):
        Assumption(id="asm-1", description="")


# --- immutability ------------------------------------------------------------------------


def test_assumption_is_frozen() -> None:
    assumption = Assumption(id="asm-1", description="d")
    with pytest.raises(AttributeError):
        assumption.id = "z"  # type: ignore[misc]


def test_assumption_has_no_dict_slots() -> None:
    assumption = Assumption(id="asm-1", description="d")
    assert not hasattr(assumption, "__dict__")


# --- equality, hashing, ordering ---------------------------------------------------------


def test_assumption_equality_is_structural() -> None:
    assert Assumption(id="a", description="d") == Assumption(id="a", description="d")


def test_assumption_inequality_on_different_description() -> None:
    assert Assumption(id="a", description="d1") != Assumption(id="a", description="d2")


def test_assumption_is_hashable() -> None:
    assert {Assumption(id="a", description="d")} == {
        Assumption(id="a", description="d")
    }


def test_assumption_orders_by_id() -> None:
    assert Assumption(id="a", description="z") < Assumption(id="b", description="a")


# --- build_assumption --------------------------------------------------------------------


def test_build_assumption_constructs_equivalent_value() -> None:
    assert build_assumption(id="a", description="d") == Assumption(
        id="a", description="d"
    )


def test_build_assumption_validates_like_direct_construction() -> None:
    with pytest.raises(InvalidAssumptionError):
        build_assumption(id="", description="d")


# --- assumption_sort_key -------------------------------------------------------------------


def test_assumption_sort_key_is_id() -> None:
    assert assumption_sort_key(Assumption(id="asm-7", description="d")) == "asm-7"


def test_assumption_sort_key_sorts_a_sequence() -> None:
    assumptions = [
        Assumption(id="c", description="d"),
        Assumption(id="a", description="d"),
        Assumption(id="b", description="d"),
    ]
    assert [a.id for a in sorted(assumptions, key=assumption_sort_key)] == [
        "a",
        "b",
        "c",
    ]
