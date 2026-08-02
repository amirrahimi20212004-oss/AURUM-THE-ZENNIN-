"""Pattern matching (`docs/78` §9, ADR-0062) -- `match_relation`,
`match_fact`, `match_all`, `match_body`."""

import pytest

from aurum_core.symbolic_reasoning.bindings import EMPTY_BINDING
from aurum_core.symbolic_reasoning.matching import (
    Match,
    match_all,
    match_body,
    match_fact,
    match_relation,
)
from aurum_core.symbolic_reasoning.relations import build_fact, build_relation
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

PARENT = Predicate(name="parent", arity=2)
MORTAL = Predicate(name="mortal", arity=1)
SIBLING = Predicate(name="sibling", arity=2)
ALICE = Entity(name="alice")
BOB = Entity(name="bob")
CAROL = Entity(name="carol")
X = Variable(name="?X")
Y = Variable(name="?Y")

FACT_ALICE_BOB = build_fact(build_relation(PARENT, ALICE, BOB))
FACT_BOB_CAROL = build_fact(build_relation(PARENT, BOB, CAROL))
FACTS = [FACT_ALICE_BOB, FACT_BOB_CAROL]


# --- match_relation ----------------------------------------------------------------------


def test_match_relation_ground_pattern_matches_identical_fact() -> None:
    pattern = build_relation(PARENT, ALICE, BOB)
    result = match_relation(pattern, FACT_ALICE_BOB.relation, EMPTY_BINDING)
    assert result == EMPTY_BINDING


def test_match_relation_ground_pattern_fails_on_different_fact() -> None:
    pattern = build_relation(PARENT, ALICE, CAROL)
    assert match_relation(pattern, FACT_ALICE_BOB.relation, EMPTY_BINDING) is None


def test_match_relation_fails_on_predicate_mismatch() -> None:
    pattern = build_relation(MORTAL, ALICE)
    other = build_relation(SIBLING, ALICE, BOB)
    assert match_relation(pattern, other, EMPTY_BINDING) is None


def test_match_relation_variable_pattern_binds() -> None:
    pattern = build_relation(PARENT, X, BOB)
    result = match_relation(pattern, FACT_ALICE_BOB.relation, EMPTY_BINDING)
    assert result is not None
    assert result.get(X) == ALICE


def test_match_relation_fully_variable_pattern_binds_all_terms() -> None:
    pattern = build_relation(PARENT, X, Y)
    result = match_relation(pattern, FACT_ALICE_BOB.relation, EMPTY_BINDING)
    assert result is not None
    assert result.get(X) == ALICE
    assert result.get(Y) == BOB


def test_match_relation_respects_repeated_variable_consistency() -> None:
    """`p(?X, ?X)` only matches a fact whose two terms are equal."""
    same = build_fact(build_relation(SIBLING, ALICE, ALICE))
    different = build_fact(build_relation(SIBLING, ALICE, BOB))
    pattern = build_relation(SIBLING, X, X)
    assert match_relation(pattern, same.relation, EMPTY_BINDING) is not None
    assert match_relation(pattern, different.relation, EMPTY_BINDING) is None


def test_match_relation_uses_the_supplied_binding_as_a_starting_point() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE)
    pattern = build_relation(PARENT, X, BOB)
    result = match_relation(pattern, FACT_ALICE_BOB.relation, binding)
    assert result is not None
    assert result.get(X) == ALICE


def test_match_relation_fails_when_supplied_binding_conflicts() -> None:
    binding = EMPTY_BINDING.extend(X, CAROL)
    pattern = build_relation(PARENT, X, BOB)
    assert match_relation(pattern, FACT_ALICE_BOB.relation, binding) is None


# --- match_fact --------------------------------------------------------------------------


def test_match_fact_returns_a_match_on_success() -> None:
    pattern = build_relation(PARENT, X, BOB)
    result = match_fact(pattern, FACT_ALICE_BOB, EMPTY_BINDING)
    assert isinstance(result, Match)
    assert result.fact == FACT_ALICE_BOB
    assert result.pattern == pattern
    assert result.binding.get(X) == ALICE


def test_match_fact_returns_none_on_failure() -> None:
    pattern = build_relation(PARENT, ALICE, CAROL)
    assert match_fact(pattern, FACT_ALICE_BOB, EMPTY_BINDING) is None


def test_match_is_frozen() -> None:
    match = match_fact(build_relation(PARENT, X, Y), FACT_ALICE_BOB, EMPTY_BINDING)
    assert match is not None
    with pytest.raises(AttributeError):
        match.fact = FACT_BOB_CAROL  # type: ignore[misc]


def test_match_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Match(build_relation(PARENT, X, Y), FACT_ALICE_BOB, EMPTY_BINDING)  # type: ignore[misc]


def test_match_equality_by_value() -> None:
    pattern = build_relation(PARENT, X, Y)
    first = match_fact(pattern, FACT_ALICE_BOB, EMPTY_BINDING)
    second = match_fact(pattern, FACT_ALICE_BOB, EMPTY_BINDING)
    assert first == second


def test_match_is_hashable() -> None:
    pattern = build_relation(PARENT, X, Y)
    match = match_fact(pattern, FACT_ALICE_BOB, EMPTY_BINDING)
    assert match is not None
    assert hash(match) == hash(match)


# --- match_all ---------------------------------------------------------------------------


def test_match_all_returns_every_matching_fact() -> None:
    pattern = build_relation(PARENT, X, Y)
    matches = match_all(pattern, FACTS, EMPTY_BINDING)
    assert len(matches) == 2


def test_match_all_returns_empty_tuple_when_nothing_matches() -> None:
    pattern = build_relation(PARENT, CAROL, ALICE)
    assert match_all(pattern, FACTS, EMPTY_BINDING) == ()


def test_match_all_filters_by_ground_argument() -> None:
    pattern = build_relation(PARENT, ALICE, Y)
    matches = match_all(pattern, FACTS, EMPTY_BINDING)
    assert len(matches) == 1
    assert matches[0].binding.get(Y) == BOB


def test_match_all_is_deterministic_regardless_of_input_order() -> None:
    """`match_all` sorts internally via `fact_sort_key` -- the
    caller's own iteration order (or a `frozenset`'s hash-dependent
    order) must not leak into the result order."""
    pattern = build_relation(PARENT, X, Y)
    forward = match_all(pattern, [FACT_ALICE_BOB, FACT_BOB_CAROL], EMPTY_BINDING)
    reversed_input = match_all(pattern, [FACT_BOB_CAROL, FACT_ALICE_BOB], EMPTY_BINDING)
    assert forward == reversed_input


def test_match_all_accepts_a_frozenset_of_facts() -> None:
    pattern = build_relation(PARENT, X, Y)
    matches = match_all(pattern, frozenset(FACTS), EMPTY_BINDING)
    assert len(matches) == 2


def test_match_all_order_matches_fact_sort_key() -> None:
    from aurum_core.symbolic_reasoning.relations import fact_sort_key

    pattern = build_relation(PARENT, X, Y)
    matches = match_all(pattern, FACTS, EMPTY_BINDING)
    assert [m.fact for m in matches] == sorted(FACTS, key=fact_sort_key)


# --- match_body: conjunctive matching -----------------------------------------------------


def test_match_body_empty_body_yields_one_trivial_result() -> None:
    assert match_body((), FACTS, EMPTY_BINDING) == ((),)


def test_match_body_single_relation_matches_like_match_all() -> None:
    pattern = build_relation(PARENT, X, Y)
    body_results = match_body((pattern,), FACTS, EMPTY_BINDING)
    all_results = match_all(pattern, FACTS, EMPTY_BINDING)
    assert len(body_results) == len(all_results)
    assert all(len(grounding) == 1 for grounding in body_results)


def test_match_body_two_relation_conjunction_joins_on_shared_variable() -> None:
    """`parent(?X, ?Y), parent(?Y, ?Z)` over the alice->bob->carol
    chain has exactly one satisfying grounding."""
    z = Variable(name="?Z")
    body = (build_relation(PARENT, X, Y), build_relation(PARENT, Y, z))
    results = match_body(body, FACTS, EMPTY_BINDING)
    assert len(results) == 1
    grounding = results[0]
    assert len(grounding) == 2
    final_binding = grounding[-1].binding
    assert final_binding.get(X) == ALICE
    assert final_binding.get(Y) == BOB
    assert final_binding.get(z) == CAROL


def test_match_body_conjunction_with_no_satisfying_join_is_empty() -> None:
    body = (build_relation(PARENT, X, Y), build_relation(PARENT, X, Y))
    unsatisfiable_body = (build_relation(PARENT, X, Y), build_relation(PARENT, Y, X))
    assert match_body(unsatisfiable_body, FACTS, EMPTY_BINDING) == ()
    assert len(match_body(body, FACTS, EMPTY_BINDING)) == 2


def test_match_body_result_order_is_canonical() -> None:
    body = (build_relation(PARENT, X, Y),)
    forward = match_body(body, [FACT_ALICE_BOB, FACT_BOB_CAROL], EMPTY_BINDING)
    reversed_input = match_body(body, [FACT_BOB_CAROL, FACT_ALICE_BOB], EMPTY_BINDING)
    assert forward == reversed_input


def test_match_body_with_ground_relations_only_checks_membership() -> None:
    body = (build_relation(PARENT, ALICE, BOB),)
    assert len(match_body(body, FACTS, EMPTY_BINDING)) == 1
    body_absent = (build_relation(PARENT, CAROL, ALICE),)
    assert match_body(body_absent, FACTS, EMPTY_BINDING) == ()


def test_match_body_three_relation_conjunction() -> None:
    """`parent(?X,?Y), parent(?Y,?Z)` extended with a third relation
    that must also hold under the same binding."""
    z = Variable(name="?Z")
    body = (
        build_relation(PARENT, X, Y),
        build_relation(PARENT, Y, z),
        build_relation(PARENT, ALICE, Y),
    )
    results = match_body(body, FACTS, EMPTY_BINDING)
    assert len(results) == 1
    assert len(results[0]) == 3
