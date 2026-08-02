"""`Rule` (`docs/78` §7, ADR-0062) -- a Horn-clause inference step."""

import pickle

import pytest

from aurum_core.symbolic_reasoning.relations import build_relation
from aurum_core.symbolic_reasoning.rules import (
    InvalidRuleError,
    Rule,
    build_rule,
    rule_sort_key,
)
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

PARENT = Predicate(name="parent", arity=2)
ANCESTOR = Predicate(name="ancestor", arity=2)
MORTAL = Predicate(name="mortal", arity=1)
MAN = Predicate(name="man", arity=1)
ALICE = Entity(name="alice")
X = Variable(name="?X")
Y = Variable(name="?Y")
Z = Variable(name="?Z")


def _mortal_rule() -> Rule:
    return build_rule(
        "mortal_from_man", build_relation(MORTAL, X), build_relation(MAN, X)
    )


# --- construction and validation ----------------------------------------------------------


def test_rule_holds_name_head_and_body() -> None:
    rule = _mortal_rule()
    assert rule.name == "mortal_from_man"
    assert rule.head == build_relation(MORTAL, X)
    assert rule.body == (build_relation(MAN, X),)


@pytest.mark.parametrize("name", ["", " ", "\t"])
def test_rule_rejects_blank_name(name: str) -> None:
    with pytest.raises(InvalidRuleError):
        build_rule(name, build_relation(MORTAL, X), build_relation(MAN, X))


def test_rule_rejects_empty_body() -> None:
    """ "A rule with no body is a Fact, not a Rule" -- the module's own
    words."""
    with pytest.raises(InvalidRuleError):
        Rule(name="r", head=build_relation(MORTAL, X), body=())


def test_rule_accepts_a_single_body_relation() -> None:
    rule = _mortal_rule()
    assert len(rule.body) == 1


def test_rule_accepts_a_multi_relation_body() -> None:
    rule = build_rule(
        "ancestor_step",
        build_relation(ANCESTOR, X, Z),
        build_relation(PARENT, X, Y),
        build_relation(ANCESTOR, Y, Z),
    )
    assert len(rule.body) == 2


def test_rule_accepts_a_ground_head() -> None:
    """A rule may conclude a ground fact outright, e.g. `mortal(alice)
    :- man(alice)` -- unusual, but not invalid; the head's own
    variables (none here) are trivially a subset of the body's."""
    rule = build_rule(
        "trivial", build_relation(MORTAL, ALICE), build_relation(MAN, ALICE)
    )
    assert rule.head == build_relation(MORTAL, ALICE)


# --- rule safety (head variables must appear in the body) --------------------------------


def test_rule_rejects_unsafe_head_variable() -> None:
    """A head variable the body never binds -- would let forward
    chaining "invent" an entity, breaking the finite-universe
    termination guarantee."""
    with pytest.raises(InvalidRuleError):
        build_rule("unsafe", build_relation(PARENT, X, Y), build_relation(MAN, X))


def test_rule_unsafe_error_names_the_variable() -> None:
    with pytest.raises(InvalidRuleError, match=r"\?Y"):
        build_rule("unsafe", build_relation(PARENT, X, Y), build_relation(MAN, X))


def test_rule_safe_when_every_head_variable_appears_somewhere_in_the_body() -> None:
    rule = build_rule(
        "ancestor_step",
        build_relation(ANCESTOR, X, Z),
        build_relation(PARENT, X, Y),
        build_relation(ANCESTOR, Y, Z),
    )
    assert rule.head.terms == (X, Z)


def test_rule_safe_when_head_variable_appears_in_a_later_body_relation() -> None:
    """Safety only requires appearing *somewhere* in the body, not the
    first relation specifically."""
    rule = build_rule(
        "r",
        build_relation(PARENT, X, Y),
        build_relation(MAN, X),
        build_relation(MAN, Y),
    )
    assert rule.head.terms == (X, Y)


def test_rule_rejects_multiple_unsafe_variables() -> None:
    with pytest.raises(InvalidRuleError):
        build_rule(
            "unsafe", build_relation(PARENT, X, Y), build_relation(MORTAL, ALICE)
        )


def test_rule_with_no_head_variables_is_always_safe() -> None:
    rule = build_rule("r", build_relation(MORTAL, ALICE), build_relation(MAN, ALICE))
    assert rule.head.terms == (ALICE,)


# --- equality, hashing, ordering, dataclass shape ------------------------------------------


def test_rule_equality_by_value() -> None:
    assert _mortal_rule() == _mortal_rule()


def test_rule_inequality_by_name() -> None:
    other = build_rule(
        "different_name", build_relation(MORTAL, X), build_relation(MAN, X)
    )
    assert _mortal_rule() != other


def test_rule_inequality_by_body() -> None:
    other = build_rule(
        "mortal_from_man", build_relation(MORTAL, X), build_relation(PARENT, X, Y)
    )
    assert _mortal_rule() != other


def test_rule_is_hashable() -> None:
    assert hash(_mortal_rule()) == hash(_mortal_rule())


def test_rule_usable_in_a_set() -> None:
    assert len({_mortal_rule(), _mortal_rule()}) == 1


def test_rule_is_frozen() -> None:
    rule = _mortal_rule()
    with pytest.raises(AttributeError):
        rule.name = "renamed"  # type: ignore[misc]


def test_rule_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Rule("r", build_relation(MORTAL, X), (build_relation(MAN, X),))  # type: ignore[misc]


def test_rule_pickle_round_trip() -> None:
    rule = _mortal_rule()
    restored = pickle.loads(pickle.dumps(rule))
    assert restored == rule
    assert hash(restored) == hash(rule)


# --- rule_sort_key: "rule ordering" ---------------------------------------------------------


def test_rule_sort_key_is_the_name() -> None:
    assert rule_sort_key(_mortal_rule()) == "mortal_from_man"


def test_rule_sort_key_orders_rules_by_name() -> None:
    a = build_rule("a_rule", build_relation(MORTAL, X), build_relation(MAN, X))
    z = build_rule("z_rule", build_relation(MORTAL, X), build_relation(MAN, X))
    assert rule_sort_key(a) < rule_sort_key(z)


def test_rules_sortable_by_rule_sort_key_regardless_of_construction_order() -> None:
    rules = [
        build_rule("c_rule", build_relation(MORTAL, X), build_relation(MAN, X)),
        build_rule("a_rule", build_relation(MORTAL, X), build_relation(MAN, X)),
        build_rule("b_rule", build_relation(MORTAL, X), build_relation(MAN, X)),
    ]
    ordered = sorted(rules, key=rule_sort_key)
    assert [r.name for r in ordered] == ["a_rule", "b_rule", "c_rule"]


def test_rule_sort_key_is_deterministic() -> None:
    rule = _mortal_rule()
    assert rule_sort_key(rule) == rule_sort_key(rule)


# --- build_rule ------------------------------------------------------------------------


def test_build_rule_variadic_body() -> None:
    rule = build_rule(
        "ancestor_step",
        build_relation(ANCESTOR, X, Z),
        build_relation(PARENT, X, Y),
        build_relation(ANCESTOR, Y, Z),
    )
    assert len(rule.body) == 2


def test_build_rule_is_equivalent_to_direct_construction() -> None:
    direct = Rule(
        name="r", head=build_relation(MORTAL, X), body=(build_relation(MAN, X),)
    )
    built = build_rule("r", build_relation(MORTAL, X), build_relation(MAN, X))
    assert direct == built


# --- recursive rule shape (structurally, not evaluated here) -------------------------------


def test_a_rule_may_reference_its_own_head_predicate_in_its_body() -> None:
    """Structurally valid -- `Rule` itself does not forbid recursion;
    forward/backward chaining are what actually handle it correctly
    (covered in their own test files)."""
    rule = build_rule(
        "ancestor_step",
        build_relation(ANCESTOR, X, Z),
        build_relation(PARENT, X, Y),
        build_relation(ANCESTOR, Y, Z),
    )
    assert rule.head.predicate == ANCESTOR
    assert any(relation.predicate == ANCESTOR for relation in rule.body)


def test_a_directly_self_referential_rule_is_structurally_valid() -> None:
    """`p(?X) :- p(?X)` is safe (the head variable appears in the
    body) even though it is logically vacuous -- that vacuousness is a
    backward-chaining concern (cyclic rule protection), not a
    construction-time error."""
    p = Predicate(name="p", arity=1)
    rule = build_rule("self_ref", build_relation(p, X), build_relation(p, X))
    assert rule.name == "self_ref"
