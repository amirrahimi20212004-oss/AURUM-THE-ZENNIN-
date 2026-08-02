"""`Query` (`docs/78` §13, ADR-0062) -- a goal relation to prove."""

import pickle

import pytest

from aurum_core.symbolic_reasoning.queries import Query, build_query
from aurum_core.symbolic_reasoning.relations import build_relation
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

MAN = Predicate(name="man", arity=1)
ALICE = Entity(name="alice")
X = Variable(name="?X")


def test_query_holds_its_goal() -> None:
    goal = build_relation(MAN, ALICE)
    assert Query(goal=goal).goal == goal


def test_query_accepts_a_ground_goal() -> None:
    goal = build_relation(MAN, ALICE)
    assert Query(goal=goal).goal.terms == (ALICE,)


def test_query_accepts_a_variable_goal() -> None:
    goal = build_relation(MAN, X)
    assert Query(goal=goal).goal.terms == (X,)


def test_build_query_is_equivalent_to_direct_construction() -> None:
    goal = build_relation(MAN, ALICE)
    assert build_query(goal) == Query(goal=goal)


def test_query_equality_by_value() -> None:
    goal = build_relation(MAN, ALICE)
    assert Query(goal=goal) == Query(goal=goal)


def test_query_inequality_by_goal() -> None:
    assert Query(goal=build_relation(MAN, ALICE)) != Query(goal=build_relation(MAN, X))


def test_query_is_hashable() -> None:
    goal = build_relation(MAN, ALICE)
    assert hash(Query(goal=goal)) == hash(Query(goal=goal))


def test_query_is_frozen() -> None:
    query = build_query(build_relation(MAN, ALICE))
    with pytest.raises(AttributeError):
        query.goal = build_relation(MAN, X)  # type: ignore[misc]


def test_query_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Query(build_relation(MAN, ALICE))  # type: ignore[misc]


def test_query_pickle_round_trip() -> None:
    query = build_query(build_relation(MAN, ALICE))
    restored = pickle.loads(pickle.dumps(query))
    assert restored == query
