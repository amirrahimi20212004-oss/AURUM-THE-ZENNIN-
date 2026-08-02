"""The atomic vocabulary (`docs/78` §4, ADR-0062) -- `Entity`,
`Variable`, `Predicate`, `is_ground`, `term_sort_key`."""

import pickle

import pytest

from aurum_core.symbolic_reasoning.terms import (
    Entity,
    InvalidTermError,
    Predicate,
    Term,
    Variable,
    is_ground,
    term_sort_key,
)

# --- Entity --------------------------------------------------------------------------


def test_entity_holds_its_name() -> None:
    assert Entity(name="alice").name == "alice"


@pytest.mark.parametrize("name", ["", " ", "   ", "\t", "\n"])
def test_entity_rejects_blank_name(name: str) -> None:
    with pytest.raises(InvalidTermError):
        Entity(name=name)


@pytest.mark.parametrize(
    "name", ["alice", "invoice-4471", "France", "x", "a" * 200, "with spaces", "123"]
)
def test_entity_accepts_nonblank_name(name: str) -> None:
    assert Entity(name=name).name == name


def test_entity_equality_is_by_value() -> None:
    assert Entity(name="alice") == Entity(name="alice")


def test_entity_inequality_by_name() -> None:
    assert Entity(name="alice") != Entity(name="bob")


def test_entity_is_not_equal_to_variable_with_same_name() -> None:
    assert Entity(name="x") != Variable(name="x")  # type: ignore[comparison-overlap]


def test_entity_is_hashable() -> None:
    assert hash(Entity(name="alice")) == hash(Entity(name="alice"))


def test_entity_usable_as_dict_key() -> None:
    mapping = {Entity(name="alice"): 1}
    assert mapping[Entity(name="alice")] == 1


def test_entity_usable_in_a_set() -> None:
    assert len({Entity(name="alice"), Entity(name="alice"), Entity(name="bob")}) == 2


def test_entity_is_frozen() -> None:
    entity = Entity(name="alice")
    with pytest.raises(AttributeError):
        entity.name = "bob"  # type: ignore[misc]


def test_entity_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Entity("alice")  # type: ignore[misc]


def test_entity_ordering_by_name() -> None:
    assert Entity(name="alice") < Entity(name="bob")


def test_entity_ordering_is_total() -> None:
    entities = [Entity(name=n) for n in ("carol", "alice", "bob")]
    assert sorted(entities) == [Entity(name=n) for n in ("alice", "bob", "carol")]


def test_entity_repr_mentions_name() -> None:
    assert "alice" in repr(Entity(name="alice"))


def test_entity_pickle_round_trip() -> None:
    entity = Entity(name="alice")
    restored = pickle.loads(pickle.dumps(entity))
    assert restored == entity
    assert hash(restored) == hash(entity)


# --- Variable --------------------------------------------------------------------------


def test_variable_holds_its_name() -> None:
    assert Variable(name="?X").name == "?X"


@pytest.mark.parametrize("name", ["", " ", "\t\n"])
def test_variable_rejects_blank_name(name: str) -> None:
    with pytest.raises(InvalidTermError):
        Variable(name=name)


@pytest.mark.parametrize("name", ["?X", "X", "var_1", "?Person"])
def test_variable_accepts_nonblank_name(name: str) -> None:
    assert Variable(name=name).name == name


def test_variable_equality_is_by_value() -> None:
    assert Variable(name="?X") == Variable(name="?X")


def test_variable_inequality_by_name() -> None:
    assert Variable(name="?X") != Variable(name="?Y")


def test_variable_is_hashable() -> None:
    assert hash(Variable(name="?X")) == hash(Variable(name="?X"))


def test_variable_usable_in_a_set() -> None:
    assert len({Variable(name="?X"), Variable(name="?X"), Variable(name="?Y")}) == 2


def test_variable_is_frozen() -> None:
    variable = Variable(name="?X")
    with pytest.raises(AttributeError):
        variable.name = "?Y"  # type: ignore[misc]


def test_variable_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Variable("?X")  # type: ignore[misc]


def test_variable_ordering_by_name() -> None:
    assert Variable(name="?A") < Variable(name="?B")


def test_variable_pickle_round_trip() -> None:
    variable = Variable(name="?X")
    restored = pickle.loads(pickle.dumps(variable))
    assert restored == variable
    assert hash(restored) == hash(variable)


def test_the_leading_question_mark_is_a_convention_not_enforced() -> None:
    """Any non-empty string is accepted for a `Variable` name."""
    assert Variable(name="X").name == "X"


# --- is_ground -----------------------------------------------------------------------


def test_is_ground_true_for_entity() -> None:
    assert is_ground(Entity(name="alice")) is True


def test_is_ground_false_for_variable() -> None:
    assert is_ground(Variable(name="?X")) is False


# --- term_sort_key ---------------------------------------------------------------------


def test_term_sort_key_orders_entities_before_variables() -> None:
    entity_key = term_sort_key(Entity(name="zzz"))
    variable_key = term_sort_key(Variable(name="aaa"))
    assert entity_key < variable_key


def test_term_sort_key_orders_entities_by_name() -> None:
    assert term_sort_key(Entity(name="a")) < term_sort_key(Entity(name="b"))


def test_term_sort_key_orders_variables_by_name() -> None:
    assert term_sort_key(Variable(name="?A")) < term_sort_key(Variable(name="?B"))


def test_term_sort_key_makes_mixed_sequence_sortable() -> None:
    """The bug `terms.py`'s own docstring documents: a bare
    `sorted(...)` over `Entity`/`Variable` raises `TypeError`, since
    Python's dataclass-generated `<` only compares same-type pairs."""
    terms: list[Term] = [
        Variable(name="?X"),
        Entity(name="bob"),
        Entity(name="alice"),
        Variable(name="?A"),
    ]
    sorted_terms = sorted(terms, key=term_sort_key)
    assert sorted_terms == [
        Entity(name="alice"),
        Entity(name="bob"),
        Variable(name="?A"),
        Variable(name="?X"),
    ]


def test_bare_sorting_a_mixed_term_sequence_raises() -> None:
    """The exact hazard `term_sort_key` exists to avoid, demonstrated:
    Python's dataclass `<` cannot compare an `Entity` to a `Variable`."""
    terms = [Entity(name="a"), Variable(name="?X")]
    with pytest.raises(TypeError):
        sorted(terms)  # type: ignore[type-var]


def test_term_sort_key_is_deterministic() -> None:
    entity = Entity(name="alice")
    assert term_sort_key(entity) == term_sort_key(entity)


# --- Predicate --------------------------------------------------------------------------


def test_predicate_holds_name_and_arity() -> None:
    predicate = Predicate(name="parent", arity=2)
    assert predicate.name == "parent"
    assert predicate.arity == 2


@pytest.mark.parametrize("name", ["", " ", "\t"])
def test_predicate_rejects_blank_name(name: str) -> None:
    with pytest.raises(InvalidTermError):
        Predicate(name=name, arity=1)


@pytest.mark.parametrize("arity", [0, -1, -100])
def test_predicate_rejects_non_positive_arity(arity: int) -> None:
    with pytest.raises(InvalidTermError):
        Predicate(name="p", arity=arity)


@pytest.mark.parametrize("arity", [1, 2, 3, 10, 100])
def test_predicate_accepts_positive_arity(arity: int) -> None:
    assert Predicate(name="p", arity=arity).arity == arity


def test_predicate_equality_by_name_and_arity() -> None:
    assert Predicate(name="p", arity=2) == Predicate(name="p", arity=2)


def test_predicate_inequality_by_arity() -> None:
    """Same name, different arity -- a different predicate schema."""
    assert Predicate(name="p", arity=1) != Predicate(name="p", arity=2)


def test_predicate_inequality_by_name() -> None:
    assert Predicate(name="p", arity=1) != Predicate(name="q", arity=1)


def test_predicate_is_hashable() -> None:
    assert hash(Predicate(name="p", arity=2)) == hash(Predicate(name="p", arity=2))


def test_predicate_usable_in_a_set() -> None:
    predicates = {
        Predicate(name="p", arity=1),
        Predicate(name="p", arity=2),
        Predicate(name="p", arity=1),
    }
    assert len(predicates) == 2


def test_predicate_is_frozen() -> None:
    predicate = Predicate(name="p", arity=1)
    with pytest.raises(AttributeError):
        predicate.arity = 2  # type: ignore[misc]


def test_predicate_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Predicate("p", 1)  # type: ignore[misc]


def test_predicate_ordering_by_name_then_arity() -> None:
    assert Predicate(name="a", arity=5) < Predicate(name="b", arity=1)
    assert Predicate(name="p", arity=1) < Predicate(name="p", arity=2)


def test_predicate_pickle_round_trip() -> None:
    predicate = Predicate(name="parent", arity=2)
    restored = pickle.loads(pickle.dumps(predicate))
    assert restored == predicate
    assert hash(restored) == hash(predicate)


def test_predicate_name_is_an_open_string() -> None:
    """Never a closed vocabulary -- any non-blank string names a valid
    predicate, including one no existing domain uses."""
    predicate = Predicate(name="an_entirely_novel_predicate_name", arity=3)
    assert predicate.name == "an_entirely_novel_predicate_name"
