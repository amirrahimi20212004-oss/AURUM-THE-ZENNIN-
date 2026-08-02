"""`Relation`/`Fact` (`docs/78` §5, ADR-0062) -- a predicate applied to
terms, and its fully-ground special case."""

import pickle

import pytest

from aurum_core.symbolic_reasoning.relations import (
    Fact,
    InvalidRelationError,
    Relation,
    build_fact,
    build_relation,
    fact_sort_key,
    relation_sort_key,
    relation_variables,
)
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

PARENT = Predicate(name="parent", arity=2)
MORTAL = Predicate(name="mortal", arity=1)
ALICE = Entity(name="alice")
BOB = Entity(name="bob")
X = Variable(name="?X")
Y = Variable(name="?Y")


# --- Relation --------------------------------------------------------------------------


def test_relation_holds_predicate_and_terms() -> None:
    relation = Relation(predicate=PARENT, terms=(ALICE, BOB))
    assert relation.predicate == PARENT
    assert relation.terms == (ALICE, BOB)


def test_relation_rejects_too_few_terms() -> None:
    with pytest.raises(InvalidRelationError):
        Relation(predicate=PARENT, terms=(ALICE,))


def test_relation_rejects_too_many_terms() -> None:
    with pytest.raises(InvalidRelationError):
        Relation(predicate=PARENT, terms=(ALICE, BOB, ALICE))


def test_relation_accepts_exactly_matching_arity() -> None:
    relation = Relation(predicate=MORTAL, terms=(ALICE,))
    assert len(relation.terms) == 1


def test_relation_accepts_variables() -> None:
    relation = Relation(predicate=PARENT, terms=(X, Y))
    assert relation.terms == (X, Y)


def test_relation_accepts_mixed_ground_and_variable_terms() -> None:
    relation = Relation(predicate=PARENT, terms=(ALICE, Y))
    assert relation.terms == (ALICE, Y)


def test_relation_equality_by_value() -> None:
    assert Relation(predicate=PARENT, terms=(ALICE, BOB)) == Relation(
        predicate=PARENT, terms=(ALICE, BOB)
    )


def test_relation_inequality_by_terms() -> None:
    assert Relation(predicate=PARENT, terms=(ALICE, BOB)) != Relation(
        predicate=PARENT, terms=(BOB, ALICE)
    )


def test_relation_inequality_by_predicate() -> None:
    other = Predicate(name="sibling", arity=2)
    assert Relation(predicate=PARENT, terms=(ALICE, BOB)) != Relation(
        predicate=other, terms=(ALICE, BOB)
    )


def test_relation_is_hashable() -> None:
    assert hash(Relation(predicate=PARENT, terms=(ALICE, BOB))) == hash(
        Relation(predicate=PARENT, terms=(ALICE, BOB))
    )


def test_relation_with_entity_and_relation_with_variable_at_same_position_compare_unequal() -> (
    None
):
    """`==` between an `Entity` and a `Variable` returns `False`
    (dataclass equality checks `__class__` first), unlike `<`, which
    raises -- this is why `Relation` itself is safe to use as a dict/set
    key even without `order=True`."""
    ground = Relation(predicate=PARENT, terms=(ALICE, BOB))
    with_variable = Relation(predicate=PARENT, terms=(X, BOB))
    assert ground != with_variable


def test_relation_has_no_lt_operator() -> None:
    """`order=True` was deliberately removed -- see the module
    docstring. `Relation` does not support `<` at all."""
    first = Relation(predicate=PARENT, terms=(ALICE, BOB))
    second = Relation(predicate=PARENT, terms=(BOB, ALICE))
    with pytest.raises(TypeError):
        _ = first < second  # type: ignore[operator]


def test_relation_is_frozen() -> None:
    relation = Relation(predicate=PARENT, terms=(ALICE, BOB))
    with pytest.raises(AttributeError):
        relation.terms = (BOB, ALICE)  # type: ignore[misc]


def test_relation_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Relation(PARENT, (ALICE, BOB))  # type: ignore[misc]


def test_relation_pickle_round_trip() -> None:
    relation = Relation(predicate=PARENT, terms=(ALICE, BOB))
    restored = pickle.loads(pickle.dumps(relation))
    assert restored == relation
    assert hash(restored) == hash(relation)


def test_build_relation_uses_variadic_terms() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    assert relation == Relation(predicate=PARENT, terms=(ALICE, BOB))


def test_build_relation_validates_arity() -> None:
    with pytest.raises(InvalidRelationError):
        build_relation(PARENT, ALICE)


# --- relation_sort_key -------------------------------------------------------------------


def test_relation_sort_key_orders_by_predicate_name() -> None:
    a = build_relation(Predicate(name="a", arity=1), ALICE)
    b = build_relation(Predicate(name="b", arity=1), ALICE)
    assert relation_sort_key(a) < relation_sort_key(b)


def test_relation_sort_key_orders_by_arity_when_names_tie() -> None:
    smaller = build_relation(Predicate(name="p", arity=1), ALICE)
    larger = build_relation(Predicate(name="p", arity=2), ALICE, BOB)
    assert relation_sort_key(smaller) < relation_sort_key(larger)


def test_relation_sort_key_orders_by_term_keys() -> None:
    first = build_relation(PARENT, ALICE, BOB)
    second = build_relation(PARENT, BOB, ALICE)
    assert relation_sort_key(first) < relation_sort_key(second)


def test_relation_sort_key_sorts_entities_before_variables_in_terms() -> None:
    ground = build_relation(PARENT, ALICE, BOB)
    with_variable = build_relation(PARENT, X, BOB)
    assert relation_sort_key(ground) < relation_sort_key(with_variable)


def test_relation_sort_key_makes_mixed_relations_sortable() -> None:
    """The same hazard `term_sort_key` documents, one level up: a bare
    `sorted()` of `Relation`s whose terms differ in ground-ness would
    otherwise be unsortable."""
    relations = [
        build_relation(PARENT, X, BOB),
        build_relation(PARENT, ALICE, BOB),
        build_relation(MORTAL, ALICE),
    ]
    sorted_relations = sorted(relations, key=relation_sort_key)
    assert len(sorted_relations) == 3


def test_relation_sort_key_is_deterministic() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    assert relation_sort_key(relation) == relation_sort_key(relation)


# --- relation_variables ------------------------------------------------------------------


def test_relation_variables_empty_for_ground_relation() -> None:
    assert relation_variables(build_relation(PARENT, ALICE, BOB)) == ()


def test_relation_variables_returns_every_variable() -> None:
    assert relation_variables(build_relation(PARENT, X, Y)) == (X, Y)


def test_relation_variables_deduplicates() -> None:
    """`parent(?X, ?X)` mentions `?X` twice -- it is one distinct
    variable."""
    relation = build_relation(PARENT, X, X)
    assert relation_variables(relation) == (X,)


def test_relation_variables_preserves_first_occurrence_order() -> None:
    relation = build_relation(PARENT, Y, X)
    assert relation_variables(relation) == (Y, X)


def test_relation_variables_ignores_ground_terms() -> None:
    relation = build_relation(PARENT, ALICE, X)
    assert relation_variables(relation) == (X,)


# --- Fact --------------------------------------------------------------------------------


def test_fact_wraps_a_ground_relation() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    fact = Fact(relation=relation)
    assert fact.relation == relation


def test_fact_rejects_relation_with_a_variable() -> None:
    relation = build_relation(PARENT, X, BOB)
    with pytest.raises(InvalidRelationError):
        Fact(relation=relation)


def test_fact_rejects_relation_with_all_variables() -> None:
    relation = build_relation(PARENT, X, Y)
    with pytest.raises(InvalidRelationError):
        Fact(relation=relation)


def test_fact_equality_by_relation() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    assert Fact(relation=relation) == Fact(relation=relation)


def test_fact_is_hashable() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    assert hash(Fact(relation=relation)) == hash(Fact(relation=relation))


def test_fact_has_no_lt_operator() -> None:
    first = build_fact(build_relation(PARENT, ALICE, BOB))
    second = build_fact(build_relation(PARENT, BOB, ALICE))
    with pytest.raises(TypeError):
        _ = first < second  # type: ignore[operator]


def test_fact_is_frozen() -> None:
    fact = build_fact(build_relation(PARENT, ALICE, BOB))
    with pytest.raises(AttributeError):
        fact.relation = build_relation(PARENT, BOB, ALICE)  # type: ignore[misc]


def test_fact_is_keyword_only() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    with pytest.raises(TypeError):
        Fact(relation)  # type: ignore[misc]


def test_fact_pickle_round_trip() -> None:
    fact = build_fact(build_relation(PARENT, ALICE, BOB))
    restored = pickle.loads(pickle.dumps(fact))
    assert restored == fact
    assert hash(restored) == hash(fact)


def test_build_fact_from_ground_relation() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    assert build_fact(relation) == Fact(relation=relation)


def test_build_fact_rejects_ungrounded_relation() -> None:
    with pytest.raises(InvalidRelationError):
        build_fact(build_relation(PARENT, X, BOB))


def test_duplicate_facts_are_equal_and_collapse_in_a_set() -> None:
    """ "duplicate facts" (Milestone 60's own testing list): two facts
    built the same way are the same fact by value."""
    first = build_fact(build_relation(PARENT, ALICE, BOB))
    second = build_fact(build_relation(PARENT, ALICE, BOB))
    assert first == second
    assert len({first, second}) == 1


# --- fact_sort_key ---------------------------------------------------------------------


def test_fact_sort_key_delegates_to_relation_sort_key() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    fact = build_fact(relation)
    assert fact_sort_key(fact) == relation_sort_key(relation)


def test_fact_sort_key_orders_facts() -> None:
    first = build_fact(build_relation(PARENT, ALICE, BOB))
    second = build_fact(build_relation(PARENT, BOB, ALICE))
    assert fact_sort_key(first) < fact_sort_key(second)


def test_fact_sort_key_is_deterministic() -> None:
    fact = build_fact(build_relation(PARENT, ALICE, BOB))
    assert fact_sort_key(fact) == fact_sort_key(fact)


def test_facts_sortable_via_fact_sort_key() -> None:
    facts = [
        build_fact(build_relation(PARENT, BOB, ALICE)),
        build_fact(build_relation(PARENT, ALICE, BOB)),
        build_fact(build_relation(MORTAL, ALICE)),
    ]
    sorted_facts = sorted(facts, key=fact_sort_key)
    assert sorted_facts[0].relation.predicate == MORTAL
