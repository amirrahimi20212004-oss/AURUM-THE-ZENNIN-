"""`derive_fact_id`/`derive_rule_id` (`docs/78` §15, ADR-0062) --
optional, human-loggable content-address labels built on
`edge_intelligence.identifiers.derive_identifier`."""

from aurum_core.symbolic_reasoning.identifiers import derive_fact_id, derive_rule_id
from aurum_core.symbolic_reasoning.relations import build_fact, build_relation
from aurum_core.symbolic_reasoning.rules import build_rule
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

PARENT = Predicate(name="parent", arity=2)
MORTAL = Predicate(name="mortal", arity=1)
MAN = Predicate(name="man", arity=1)
ALICE = Entity(name="alice")
BOB = Entity(name="bob")
X = Variable(name="?X")

FACT_AB = build_fact(build_relation(PARENT, ALICE, BOB))
MORTAL_RULE = build_rule(
    "mortal_from_man", build_relation(MORTAL, X), build_relation(MAN, X)
)


# --- derive_fact_id ----------------------------------------------------------------------


def test_derive_fact_id_has_the_fact_prefix() -> None:
    assert derive_fact_id(FACT_AB).startswith("fact-")


def test_derive_fact_id_is_deterministic() -> None:
    assert derive_fact_id(FACT_AB) == derive_fact_id(FACT_AB)


def test_derive_fact_id_differs_for_different_facts() -> None:
    other = build_fact(build_relation(PARENT, BOB, ALICE))
    assert derive_fact_id(FACT_AB) != derive_fact_id(other)


def test_derive_fact_id_differs_for_different_predicates() -> None:
    mortal_fact = build_fact(build_relation(MORTAL, ALICE))
    man_fact = build_fact(build_relation(MAN, ALICE))
    assert derive_fact_id(mortal_fact) != derive_fact_id(man_fact)


def test_derive_fact_id_is_stable_across_separately_constructed_equal_facts() -> None:
    first = build_fact(build_relation(PARENT, ALICE, BOB))
    second = build_fact(build_relation(PARENT, ALICE, BOB))
    assert derive_fact_id(first) == derive_fact_id(second)


def test_derive_fact_id_distinguishes_term_order() -> None:
    """`parent(alice, bob)` and `parent(bob, alice)` must not collide,
    the same "separator is load-bearing" concern
    `edge_intelligence.identifiers.derive_identifier` documents."""
    forward = build_fact(build_relation(PARENT, ALICE, BOB))
    backward = build_fact(build_relation(PARENT, BOB, ALICE))
    assert derive_fact_id(forward) != derive_fact_id(backward)


# --- derive_rule_id ----------------------------------------------------------------------


def test_derive_rule_id_has_the_rule_prefix() -> None:
    assert derive_rule_id(MORTAL_RULE).startswith("rule-")


def test_derive_rule_id_is_deterministic() -> None:
    assert derive_rule_id(MORTAL_RULE) == derive_rule_id(MORTAL_RULE)


def test_derive_rule_id_differs_for_different_rule_names() -> None:
    other = build_rule(
        "different_name", build_relation(MORTAL, X), build_relation(MAN, X)
    )
    assert derive_rule_id(MORTAL_RULE) != derive_rule_id(other)


def test_derive_rule_id_differs_for_different_bodies() -> None:
    other = build_rule(
        "mortal_from_man", build_relation(MORTAL, X), build_relation(PARENT, X, X)
    )
    assert derive_rule_id(MORTAL_RULE) != derive_rule_id(other)


def test_derive_rule_id_distinguishes_a_variable_from_an_entity_with_the_same_name() -> (
    None
):
    """`?X` and a hypothetical `Entity(name="X")` in the same term
    position must not collide onto the same identifier -- the `?`
    prefix disambiguation in `_relation_components`."""
    entity_x = Entity(name="X")
    rule_with_variable = build_rule(
        "r",
        build_relation(MORTAL, Variable(name="X")),
        build_relation(MAN, Variable(name="X")),
    )
    rule_with_entity = build_rule(
        "r", build_relation(MORTAL, entity_x), build_relation(MAN, entity_x)
    )
    assert derive_rule_id(rule_with_variable) != derive_rule_id(rule_with_entity)


def test_derive_rule_id_reflects_multi_relation_body() -> None:
    ancestor = Predicate(name="ancestor", arity=2)
    y = Variable(name="?Y")
    z = Variable(name="?Z")
    step_rule = build_rule(
        "ancestor_step",
        build_relation(ancestor, X, z),
        build_relation(PARENT, X, y),
        build_relation(ancestor, y, z),
    )
    assert derive_rule_id(step_rule).startswith("rule-")


# --- content-addressing: not structurally required, but still meaningful ------------------


def test_ids_are_not_needed_for_fact_equality() -> None:
    """A frozen `Fact` already has content-based equality without any
    id -- `derive_fact_id` is a convenience, never load-bearing for
    correctness."""
    first = build_fact(build_relation(PARENT, ALICE, BOB))
    second = build_fact(build_relation(PARENT, ALICE, BOB))
    assert first == second
    assert derive_fact_id(first) == derive_fact_id(second)
