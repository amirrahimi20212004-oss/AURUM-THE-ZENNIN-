"""Forward chaining (`docs/78` §12, ADR-0062) -- the naive fixed-point
algorithm."""

from aurum_core.symbolic_reasoning.explanation import InferenceResult
from aurum_core.symbolic_reasoning.forward_chaining import run_forward_chaining
from aurum_core.symbolic_reasoning.knowledge_base import (
    KnowledgeBase,
    build_knowledge_base,
)
from aurum_core.symbolic_reasoning.relations import build_fact, build_relation
from aurum_core.symbolic_reasoning.rules import build_rule
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

PARENT = Predicate(name="parent", arity=2)
ANCESTOR = Predicate(name="ancestor", arity=2)
MORTAL = Predicate(name="mortal", arity=1)
MAN = Predicate(name="man", arity=1)
ALICE = Entity(name="alice")
BOB = Entity(name="bob")
CAROL = Entity(name="carol")
DANA = Entity(name="dana")
X = Variable(name="?X")
Y = Variable(name="?Y")
Z = Variable(name="?Z")

FACT_AB = build_fact(build_relation(PARENT, ALICE, BOB))
FACT_BC = build_fact(build_relation(PARENT, BOB, CAROL))
FACT_CD = build_fact(build_relation(PARENT, CAROL, DANA))

BASE_RULE = build_rule(
    "ancestor_base", build_relation(ANCESTOR, X, Y), build_relation(PARENT, X, Y)
)
STEP_RULE = build_rule(
    "ancestor_step",
    build_relation(ANCESTOR, X, Z),
    build_relation(PARENT, X, Y),
    build_relation(ANCESTOR, Y, Z),
)


def _chain_kb() -> KnowledgeBase:
    return build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD], rules=[BASE_RULE, STEP_RULE]
    )


# --- basic behaviour ------------------------------------------------------------------


def test_forward_chaining_with_no_rules_returns_the_original_facts_unchanged() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC])
    result = run_forward_chaining(kb)
    assert result.facts == frozenset({FACT_AB, FACT_BC})


def test_forward_chaining_with_empty_knowledge_base_returns_nothing() -> None:
    result = run_forward_chaining(build_knowledge_base())
    assert result.facts == frozenset()


def test_forward_chaining_returns_an_inference_result() -> None:
    assert isinstance(run_forward_chaining(_chain_kb()), InferenceResult)


def test_forward_chaining_derives_the_direct_case() -> None:
    kb = _chain_kb()
    result = run_forward_chaining(kb)
    assert build_fact(build_relation(ANCESTOR, ALICE, BOB)) in result.facts


def test_forward_chaining_derives_the_recursive_case() -> None:
    """ "recursive rules" -- the two-hop `ancestor(alice, carol)` and
    three-hop `ancestor(alice, dana)` both require `ancestor_step`
    firing on its own prior output."""
    result = run_forward_chaining(_chain_kb())
    assert build_fact(build_relation(ANCESTOR, ALICE, CAROL)) in result.facts
    assert build_fact(build_relation(ANCESTOR, ALICE, DANA)) in result.facts


def test_forward_chaining_original_facts_are_preserved() -> None:
    result = run_forward_chaining(_chain_kb())
    assert FACT_AB in result.facts
    assert FACT_BC in result.facts
    assert FACT_CD in result.facts


def test_forward_chaining_derives_every_transitive_pair() -> None:
    result = run_forward_chaining(_chain_kb())
    expected_ancestor_pairs = {
        (ALICE, BOB),
        (ALICE, CAROL),
        (ALICE, DANA),
        (BOB, CAROL),
        (BOB, DANA),
        (CAROL, DANA),
    }
    actual = {
        (fact.relation.terms[0], fact.relation.terms[1])
        for fact in result.facts
        if fact.relation.predicate == ANCESTOR
    }
    assert actual == expected_ancestor_pairs


def test_forward_chaining_does_not_derive_a_non_entailed_fact() -> None:
    result = run_forward_chaining(_chain_kb())
    assert build_fact(build_relation(ANCESTOR, DANA, ALICE)) not in result.facts


# --- explanations ------------------------------------------------------------------------


def test_forward_chaining_originating_fact_has_a_leaf_explanation() -> None:
    result = run_forward_chaining(_chain_kb())
    explanation = result.explanation_for(FACT_AB)
    assert explanation is not None
    assert explanation.is_originating()


def test_forward_chaining_derived_fact_has_a_non_leaf_explanation() -> None:
    result = run_forward_chaining(_chain_kb())
    derived = build_fact(build_relation(ANCESTOR, ALICE, BOB))
    explanation = result.explanation_for(derived)
    assert explanation is not None
    assert not explanation.is_originating()
    assert explanation.rule == BASE_RULE


def test_forward_chaining_deep_derivation_traces_to_every_originating_fact() -> None:
    result = run_forward_chaining(_chain_kb())
    explanation = result.explanation_for(
        build_fact(build_relation(ANCESTOR, ALICE, DANA))
    )
    assert explanation is not None
    assert set(explanation.originating_facts()) == {FACT_AB, FACT_BC, FACT_CD}


def test_forward_chaining_deep_derivation_names_every_rule_fired() -> None:
    result = run_forward_chaining(_chain_kb())
    explanation = result.explanation_for(
        build_fact(build_relation(ANCESTOR, ALICE, DANA))
    )
    assert explanation is not None
    assert set(explanation.rules_fired()) == {BASE_RULE, STEP_RULE}


def test_forward_chaining_every_fact_has_an_explanation() -> None:
    result = run_forward_chaining(_chain_kb())
    for fact in result.facts:
        assert result.explanation_for(fact) is not None


# --- duplicate facts -----------------------------------------------------------------------


def test_forward_chaining_duplicate_input_facts_collapse() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_AB], rules=[BASE_RULE])
    result = run_forward_chaining(kb)
    assert len([f for f in result.facts if f == FACT_AB]) == 1


def test_forward_chaining_a_fact_derivable_two_ways_appears_once() -> None:
    """`FACT_AB` is both an original fact and re-derivable by
    `ancestor_base` applied to itself (`ancestor` vs `parent` are
    different predicates here, so no real collision -- this instead
    checks a fact independently entailed by two different rules
    collapses to one entry, using two base-rule-shaped rules over the
    same body relation)."""
    duplicate_rule = build_rule(
        "ancestor_base_duplicate",
        build_relation(ANCESTOR, X, Y),
        build_relation(PARENT, X, Y),
    )
    kb = build_knowledge_base(facts=[FACT_AB], rules=[BASE_RULE, duplicate_rule])
    result = run_forward_chaining(kb)
    derived = [
        f for f in result.facts if f == build_fact(build_relation(ANCESTOR, ALICE, BOB))
    ]
    assert len(derived) == 1


def test_forward_chaining_first_rule_in_canonical_order_owns_the_explanation() -> None:
    """When two rules can both derive the same fact for the first
    time, the one earlier in `rule_sort_key` order wins -- here
    `ancestor_base` (`a...`) precedes `ancestor_base_duplicate`
    (`a...duplicate`, alphabetically later)."""
    duplicate_rule = build_rule(
        "ancestor_base_zzz",
        build_relation(ANCESTOR, X, Y),
        build_relation(PARENT, X, Y),
    )
    kb = build_knowledge_base(facts=[FACT_AB], rules=[duplicate_rule, BASE_RULE])
    result = run_forward_chaining(kb)
    explanation = result.explanation_for(
        build_fact(build_relation(ANCESTOR, ALICE, BOB))
    )
    assert explanation is not None
    assert explanation.rule == BASE_RULE


# --- cyclic data (not cyclic rules) -----------------------------------------------------


def test_forward_chaining_terminates_on_a_data_cycle() -> None:
    """`dana -> alice -> bob -> carol -> dana` is a genuine cycle in
    the *data*; forward chaining's termination is structural (finite
    entity universe), so this must complete without hanging and every
    entity ends up an ancestor of every entity, including itself."""
    cyclic_fact = build_fact(build_relation(PARENT, DANA, ALICE))
    kb = build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD, cyclic_fact], rules=[BASE_RULE, STEP_RULE]
    )
    result = run_forward_chaining(kb)
    entities = (ALICE, BOB, CAROL, DANA)
    ancestor_pairs = {
        (fact.relation.terms[0], fact.relation.terms[1])
        for fact in result.facts
        if fact.relation.predicate == ANCESTOR
    }
    assert ancestor_pairs == {(a, b) for a in entities for b in entities}


def test_forward_chaining_self_referential_rule_alone_derives_nothing_new() -> None:
    """A directly self-referential rule with no base case derives
    nothing beyond what is already known."""
    p = Predicate(name="p", arity=1)
    self_ref_rule = build_rule("self_ref", build_relation(p, X), build_relation(p, X))
    kb = build_knowledge_base(facts=[], rules=[self_ref_rule])
    result = run_forward_chaining(kb)
    assert result.facts == frozenset()


# --- determinism -------------------------------------------------------------------------


def test_forward_chaining_is_deterministic_across_repeated_runs() -> None:
    kb = _chain_kb()
    assert run_forward_chaining(kb) == run_forward_chaining(kb)


def test_forward_chaining_result_independent_of_rule_declaration_order() -> None:
    kb_forward = build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD], rules=[BASE_RULE, STEP_RULE]
    )
    kb_reversed = build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD], rules=[STEP_RULE, BASE_RULE]
    )
    assert run_forward_chaining(kb_forward) == run_forward_chaining(kb_reversed)


def test_forward_chaining_result_independent_of_fact_declaration_order() -> None:
    kb_forward = build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD], rules=[BASE_RULE, STEP_RULE]
    )
    kb_reversed = build_knowledge_base(
        facts=[FACT_CD, FACT_BC, FACT_AB], rules=[BASE_RULE, STEP_RULE]
    )
    assert run_forward_chaining(kb_forward) == run_forward_chaining(kb_reversed)


def test_forward_chaining_sorted_facts_order_is_stable() -> None:
    kb = _chain_kb()
    first = run_forward_chaining(kb).sorted_facts()
    second = run_forward_chaining(kb).sorted_facts()
    assert first == second
