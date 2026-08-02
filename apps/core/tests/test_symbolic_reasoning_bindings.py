"""`Binding` and unification (`docs/78` §6, ADR-0062)."""

import pickle

import pytest

from aurum_core.symbolic_reasoning.bindings import (
    EMPTY_BINDING,
    Binding,
    UnboundVariableError,
    ground_entity,
    resolve,
    substitute,
    unify,
)
from aurum_core.symbolic_reasoning.terms import Entity, Variable

ALICE = Entity(name="alice")
BOB = Entity(name="bob")
X = Variable(name="?X")
Y = Variable(name="?Y")
Z = Variable(name="?Z")


# --- Binding ---------------------------------------------------------------------------


def test_empty_binding_has_no_entries() -> None:
    assert EMPTY_BINDING.entries == ()


def test_empty_binding_get_returns_none() -> None:
    assert EMPTY_BINDING.get(X) is None


def test_extend_returns_a_new_binding() -> None:
    extended = EMPTY_BINDING.extend(X, ALICE)
    assert extended is not EMPTY_BINDING
    assert EMPTY_BINDING.entries == ()


def test_extend_does_not_mutate_the_original() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    binding.extend(Y, BOB)
    assert binding.get(Y) is None


def test_get_returns_the_bound_term() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    assert binding.get(X) == ALICE


def test_get_returns_none_for_unbound_variable() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    assert binding.get(Y) is None


def test_get_returns_the_most_recent_binding_for_a_variable() -> None:
    """`get` walks `entries` in reverse -- the last `extend` for a
    given variable wins, matching how a binding is actually built up
    (never overwriting, only appending)."""
    binding = EMPTY_BINDING.extend(X, ALICE).extend(X, BOB)
    assert binding.get(X) == BOB


def test_binding_is_frozen() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    with pytest.raises(AttributeError):
        binding.entries = ()  # type: ignore[misc]


def test_binding_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Binding(())  # type: ignore[misc]


def test_binding_equality_by_entries() -> None:
    first = EMPTY_BINDING.extend(X, ALICE)
    second = EMPTY_BINDING.extend(X, ALICE)
    assert first == second


def test_binding_is_hashable() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    assert hash(binding) == hash(binding)


def test_binding_pickle_round_trip() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE).extend(Y, BOB)
    restored = pickle.loads(pickle.dumps(binding))
    assert restored == binding


# --- resolve ---------------------------------------------------------------------------


def test_resolve_ground_entity_returns_itself() -> None:
    assert resolve(EMPTY_BINDING, ALICE) == ALICE


def test_resolve_unbound_variable_returns_itself() -> None:
    assert resolve(EMPTY_BINDING, X) == X


def test_resolve_variable_bound_to_entity() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    assert resolve(binding, X) == ALICE


def test_resolve_chases_variable_to_variable_chain() -> None:
    binding = EMPTY_BINDING.extend(X, Y).extend(Y, ALICE)
    assert resolve(binding, X) == ALICE


def test_resolve_chases_a_multi_hop_chain() -> None:
    binding = EMPTY_BINDING.extend(X, Y).extend(Y, Z).extend(Z, ALICE)
    assert resolve(binding, X) == ALICE


def test_resolve_stops_at_an_unbound_variable_mid_chain() -> None:
    binding = EMPTY_BINDING.extend(X, Y)
    assert resolve(binding, X) == Y


def test_resolve_defends_against_a_binding_cycle() -> None:
    """`unify` itself never creates a cycle (no compound terms means no
    occurs-check is needed), but `resolve` still defends against one
    directly-constructed cyclic `Binding` rather than looping forever."""
    binding = EMPTY_BINDING.extend(X, Y).extend(Y, X)
    assert resolve(binding, X) in (X, Y)


# --- unify: entity vs entity -------------------------------------------------------------


def test_unify_equal_entities_succeeds_trivially() -> None:
    result = unify(ALICE, ALICE, EMPTY_BINDING)
    assert result == EMPTY_BINDING


def test_unify_different_entities_fails() -> None:
    assert unify(ALICE, BOB, EMPTY_BINDING) is None


# --- unify: variable vs entity ------------------------------------------------------------


def test_unify_unbound_variable_with_entity_binds_it() -> None:
    result = unify(X, ALICE, EMPTY_BINDING)
    assert result is not None
    assert result.get(X) == ALICE


def test_unify_entity_with_unbound_variable_binds_it() -> None:
    result = unify(ALICE, X, EMPTY_BINDING)
    assert result is not None
    assert result.get(X) == ALICE


def test_unify_variable_already_bound_to_the_same_entity_succeeds() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    result = unify(X, ALICE, binding)
    assert result == binding


def test_unify_variable_already_bound_to_a_different_entity_fails() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    assert unify(X, BOB, binding) is None


# --- unify: variable vs variable -----------------------------------------------------------


def test_unify_two_unbound_variables_binds_one_to_the_other() -> None:
    result = unify(X, Y, EMPTY_BINDING)
    assert result is not None
    assert resolve(result, X) == resolve(result, Y)


def test_unify_a_variable_with_itself_succeeds_without_new_binding() -> None:
    result = unify(X, X, EMPTY_BINDING)
    assert result == EMPTY_BINDING


def test_unify_propagates_grounding_across_bound_variables() -> None:
    """Binding `?X` to `?Y`, then grounding `?Y`, makes `?X` resolve to
    the same ground entity."""
    step1 = unify(X, Y, EMPTY_BINDING)
    assert step1 is not None
    step2 = unify(Y, ALICE, step1)
    assert step2 is not None
    assert resolve(step2, X) == ALICE


def test_unify_two_variables_both_already_bound_to_the_same_entity_succeeds() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE).extend(Y, ALICE)
    result = unify(X, Y, binding)
    assert result is not None


def test_unify_two_variables_bound_to_different_entities_fails() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE).extend(Y, BOB)
    assert unify(X, Y, binding) is None


# --- unify: sequential term-by-term (as relation matching uses it) -------------------------


def test_unify_sequence_of_terms_threading_the_binding() -> None:
    step1 = unify(X, ALICE, EMPTY_BINDING)
    assert step1 is not None
    step2 = unify(Y, BOB, step1)
    assert step2 is not None
    assert step2.get(X) == ALICE
    assert step2.get(Y) == BOB


def test_unify_fails_partway_through_a_sequence() -> None:
    step1 = unify(X, ALICE, EMPTY_BINDING)
    assert step1 is not None
    assert unify(X, BOB, step1) is None


def test_unify_repeated_variable_must_bind_consistently() -> None:
    """`p(?X, ?X)` unified against `p(alice, bob)` must fail -- the
    second occurrence of `?X` is already bound to `alice` by the time
    the third term is reached."""
    step1 = unify(X, ALICE, EMPTY_BINDING)
    assert step1 is not None
    assert unify(X, BOB, step1) is None


def test_unify_repeated_variable_succeeds_when_consistent() -> None:
    step1 = unify(X, ALICE, EMPTY_BINDING)
    assert step1 is not None
    step2 = unify(X, ALICE, step1)
    assert step2 is not None


# --- substitute ------------------------------------------------------------------------


def test_substitute_is_an_alias_for_resolve() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    assert substitute(X, binding) == resolve(binding, X)


def test_substitute_ground_term_returns_itself() -> None:
    assert substitute(ALICE, EMPTY_BINDING) == ALICE


# --- ground_entity ---------------------------------------------------------------------


def test_ground_entity_returns_a_bound_entity() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    assert ground_entity(X, binding) == ALICE


def test_ground_entity_returns_a_ground_term_unchanged() -> None:
    assert ground_entity(ALICE, EMPTY_BINDING) == ALICE


def test_ground_entity_raises_for_unbound_variable() -> None:
    with pytest.raises(UnboundVariableError):
        ground_entity(X, EMPTY_BINDING)


def test_ground_entity_raises_for_a_variable_bound_to_another_unbound_variable() -> (
    None
):
    binding = EMPTY_BINDING.extend(X, Y)
    with pytest.raises(UnboundVariableError):
        ground_entity(X, binding)


def test_ground_entity_error_message_names_the_variable() -> None:
    with pytest.raises(UnboundVariableError, match=r"\?X"):
        ground_entity(X, EMPTY_BINDING)


def test_ground_entity_chases_a_multi_hop_chain_to_ground() -> None:
    binding = EMPTY_BINDING.extend(X, Y).extend(Y, ALICE)
    assert ground_entity(X, binding) == ALICE
