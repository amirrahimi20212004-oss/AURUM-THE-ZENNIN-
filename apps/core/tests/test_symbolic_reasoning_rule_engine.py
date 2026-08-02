"""`RuleEngine` (`docs/78` §11, ADR-0062) -- evaluates one `Rule` at a
time against a fact snapshot."""

import pytest

from aurum_core.symbolic_reasoning.bindings import UnboundVariableError
from aurum_core.symbolic_reasoning.explanation import Explanation
from aurum_core.symbolic_reasoning.relations import build_fact, build_relation
from aurum_core.symbolic_reasoning.rule_engine import RuleEngine
from aurum_core.symbolic_reasoning.rules import build_rule
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

PARENT = Predicate(name="parent", arity=2)
MORTAL = Predicate(name="mortal", arity=1)
MAN = Predicate(name="man", arity=1)
SIBLING = Predicate(name="sibling", arity=2)
ALICE = Entity(name="alice")
BOB = Entity(name="bob")
CAROL = Entity(name="carol")
X = Variable(name="?X")
Y = Variable(name="?Y")
Z = Variable(name="?Z")

FACT_MAN_ALICE = build_fact(build_relation(MAN, ALICE))
FACT_AB = build_fact(build_relation(PARENT, ALICE, BOB))
FACT_BC = build_fact(build_relation(PARENT, BOB, CAROL))

MORTAL_RULE = build_rule(
    "mortal_from_man", build_relation(MORTAL, X), build_relation(MAN, X)
)
SIBLING_RULE = build_rule(
    "sibling_from_shared_parent",
    build_relation(SIBLING, Y, Z),
    build_relation(PARENT, X, Y),
    build_relation(PARENT, X, Z),
)


def _seed_explanations(facts: frozenset) -> dict:  # type: ignore[type-arg]
    return {fact: Explanation(fact=fact, rule=None, premises=()) for fact in facts}


# --- single-relation-body rule -----------------------------------------------------------


def test_apply_derives_a_fact_from_a_matching_body() -> None:
    facts = frozenset({FACT_MAN_ALICE})
    explanations = _seed_explanations(facts)
    results = RuleEngine().apply(MORTAL_RULE, facts, explanations)
    assert len(results) == 1
    derived_fact, explanation = results[0]
    assert derived_fact == build_fact(build_relation(MORTAL, ALICE))
    assert explanation.rule == MORTAL_RULE
    assert explanation.premises == (explanations[FACT_MAN_ALICE],)


def test_apply_derives_nothing_when_body_never_matches() -> None:
    facts = frozenset({FACT_AB})
    explanations = _seed_explanations(facts)
    results = RuleEngine().apply(MORTAL_RULE, facts, explanations)
    assert results == ()


def test_apply_with_empty_fact_set_derives_nothing() -> None:
    results = RuleEngine().apply(MORTAL_RULE, frozenset(), {})
    assert results == ()


def test_apply_derives_once_per_grounding() -> None:
    """Two facts satisfying `man(?X)` independently -> two derived
    facts."""
    fact_bob = build_fact(build_relation(MAN, BOB))
    facts = frozenset({FACT_MAN_ALICE, fact_bob})
    explanations = _seed_explanations(facts)
    results = RuleEngine().apply(MORTAL_RULE, facts, explanations)
    derived = {fact for fact, _ in results}
    assert derived == {
        build_fact(build_relation(MORTAL, ALICE)),
        build_fact(build_relation(MORTAL, BOB)),
    }


# --- multi-relation-body (conjunctive) rule ----------------------------------------------


def test_apply_conjunctive_rule_derives_from_a_join() -> None:
    """`sibling(?Y, ?Z) :- parent(?X, ?Y), parent(?X, ?Z)` has no
    inequality guard (this engine has no built-in negation/inequality),
    so it also derives the *reflexive* `sibling(bob, bob)`/
    `sibling(carol, carol)` -- correct Datalog semantics for a rule
    written this way, not an engine bug. The genuine cross pair
    `sibling(bob, carol)` (via the real join on the shared parent) is
    what this test exists to prove."""
    fact_ac = build_fact(build_relation(PARENT, ALICE, CAROL))
    facts_with_shared_parent = frozenset({FACT_AB, fact_ac})
    explanations = _seed_explanations(facts_with_shared_parent)
    results = RuleEngine().apply(SIBLING_RULE, facts_with_shared_parent, explanations)
    derived = {fact for fact, _ in results}
    assert derived == {
        build_fact(build_relation(SIBLING, BOB, BOB)),
        build_fact(build_relation(SIBLING, BOB, CAROL)),
        build_fact(build_relation(SIBLING, CAROL, BOB)),
        build_fact(build_relation(SIBLING, CAROL, CAROL)),
    }
    cross_pair = next(
        explanation
        for fact, explanation in results
        if fact == build_fact(build_relation(SIBLING, BOB, CAROL))
    )
    assert len(cross_pair.premises) == 2
    assert set(cross_pair.premises) == {explanations[FACT_AB], explanations[fact_ac]}


def test_apply_conjunctive_rule_without_a_shared_parent_derives_only_reflexive_pairs() -> (
    None
):
    """`alice` parents `bob`, `bob` parents `carol` -- no entity has
    two *distinct* recorded children, so the only derivable `sibling`
    facts are the reflexive ones each single parent-fact trivially
    satisfies against itself."""
    facts = frozenset({FACT_AB, FACT_BC})
    explanations = _seed_explanations(facts)
    results = RuleEngine().apply(SIBLING_RULE, facts, explanations)
    derived = {fact for fact, _ in results}
    assert derived == {
        build_fact(build_relation(SIBLING, BOB, BOB)),
        build_fact(build_relation(SIBLING, CAROL, CAROL)),
    }


# --- explanation construction --------------------------------------------------------------


def test_apply_derived_explanation_cites_the_original_premise_explanation() -> None:
    """The premise `Explanation` attached to a derived fact must be
    the *same* object already recorded for that premise fact -- never
    rebuilt -- so a proof always traces back through genuine prior
    justifications."""
    facts = frozenset({FACT_MAN_ALICE})
    custom_explanation = Explanation(fact=FACT_MAN_ALICE, rule=None, premises=())
    explanations = {FACT_MAN_ALICE: custom_explanation}
    results = RuleEngine().apply(MORTAL_RULE, facts, explanations)
    _, explanation = results[0]
    assert explanation.premises[0] is custom_explanation


def test_apply_raises_if_a_premise_fact_has_no_recorded_explanation() -> None:
    """Violates `apply`'s own documented precondition -- every fact in
    `facts` must already have an `explanations` entry."""
    facts = frozenset({FACT_MAN_ALICE})
    with pytest.raises(KeyError):
        RuleEngine().apply(MORTAL_RULE, facts, {})


# --- determinism and ordering ---------------------------------------------------------------


def test_apply_is_deterministic_regardless_of_facts_construction_order() -> None:
    fact_bob = build_fact(build_relation(MAN, BOB))
    facts_forward = frozenset({FACT_MAN_ALICE, fact_bob})
    facts_reversed = frozenset({fact_bob, FACT_MAN_ALICE})
    explanations = _seed_explanations(facts_forward)
    forward = RuleEngine().apply(MORTAL_RULE, facts_forward, explanations)
    reversed_result = RuleEngine().apply(MORTAL_RULE, facts_reversed, explanations)
    assert forward == reversed_result


def test_apply_result_order_matches_grounding_order() -> None:
    """Groundings come out in `matching.match_body`'s own canonical
    order -- `fact_sort_key` order of the body's first relation."""
    fact_bob = build_fact(build_relation(MAN, BOB))
    facts = frozenset({fact_bob, FACT_MAN_ALICE})
    explanations = _seed_explanations(facts)
    results = RuleEngine().apply(MORTAL_RULE, facts, explanations)
    assert [fact.relation.terms[0] for fact, _ in results] == [ALICE, BOB]


# --- rule evaluation is per-rule, not cumulative -------------------------------------------


def test_apply_does_not_consult_other_rules() -> None:
    """`RuleEngine.apply` only ever fires the one `Rule` it is given --
    it is `forward_chaining.py`'s job to iterate every rule to a fixed
    point, not `RuleEngine`'s."""
    facts = frozenset({FACT_MAN_ALICE})
    explanations = _seed_explanations(facts)
    mortal_results = RuleEngine().apply(MORTAL_RULE, facts, explanations)
    assert len(mortal_results) == 1
    sibling_results = RuleEngine().apply(SIBLING_RULE, facts, explanations)
    assert sibling_results == ()


def test_rule_engine_is_stateless_and_reusable() -> None:
    engine = RuleEngine()
    facts = frozenset({FACT_MAN_ALICE})
    explanations = _seed_explanations(facts)
    first = engine.apply(MORTAL_RULE, facts, explanations)
    second = engine.apply(MORTAL_RULE, facts, explanations)
    assert first == second


def test_rule_engine_instances_are_equal() -> None:
    assert RuleEngine() == RuleEngine()


def test_rule_engine_instances_are_hashable() -> None:
    assert hash(RuleEngine()) == hash(RuleEngine())


# --- an unreachable-in-practice defensive invariant ------------------------------------------


def test_apply_never_raises_unbound_variable_for_a_safe_rule() -> None:
    """`Rule.__post_init__` already rejects unsafe rules, so this
    should never fire for any `Rule` this engine ever sees -- proved
    negatively: applying a safe rule against facts that genuinely
    ground every body variable never raises."""
    facts = frozenset({FACT_MAN_ALICE})
    explanations = _seed_explanations(facts)
    try:
        RuleEngine().apply(MORTAL_RULE, facts, explanations)
    except UnboundVariableError:
        pytest.fail("a safe rule must never raise UnboundVariableError")
