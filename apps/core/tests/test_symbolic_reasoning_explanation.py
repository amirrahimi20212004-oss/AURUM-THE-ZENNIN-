"""`Explanation`/`InferenceResult` (`docs/78` §10, ADR-0062) -- the
proof-tree node, and the bundle of facts + proofs one inference run
establishes."""

import pytest

from aurum_core.symbolic_reasoning.explanation import (
    Explanation,
    InferenceResult,
    InvalidExplanationError,
)
from aurum_core.symbolic_reasoning.relations import build_fact, build_relation
from aurum_core.symbolic_reasoning.rules import build_rule
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

PARENT = Predicate(name="parent", arity=2)
ANCESTOR = Predicate(name="ancestor", arity=2)
ALICE = Entity(name="alice")
BOB = Entity(name="bob")
CAROL = Entity(name="carol")
X = Variable(name="?X")
Y = Variable(name="?Y")
Z = Variable(name="?Z")

FACT_AB = build_fact(build_relation(PARENT, ALICE, BOB))
FACT_BC = build_fact(build_relation(PARENT, BOB, CAROL))

LEAF_AB = Explanation(fact=FACT_AB, rule=None, premises=())
LEAF_BC = Explanation(fact=FACT_BC, rule=None, premises=())

BASE_RULE = build_rule(
    "ancestor_base", build_relation(ANCESTOR, X, Y), build_relation(PARENT, X, Y)
)
STEP_RULE = build_rule(
    "ancestor_step",
    build_relation(ANCESTOR, X, Z),
    build_relation(PARENT, X, Y),
    build_relation(ANCESTOR, Y, Z),
)


def _derived_ancestor_alice_bob() -> Explanation:
    fact = build_fact(build_relation(ANCESTOR, ALICE, BOB))
    return Explanation(fact=fact, rule=BASE_RULE, premises=(LEAF_AB,))


def _derived_ancestor_bob_carol() -> Explanation:
    fact = build_fact(build_relation(ANCESTOR, BOB, CAROL))
    return Explanation(fact=fact, rule=BASE_RULE, premises=(LEAF_BC,))


def _derived_ancestor_alice_carol() -> Explanation:
    """`ancestor(alice, carol)` via the transitive step rule, citing
    both `ancestor(alice, bob)` and `parent(bob, carol)` as premises --
    a two-level proof tree."""
    fact = build_fact(build_relation(ANCESTOR, ALICE, CAROL))
    return Explanation(
        fact=fact, rule=STEP_RULE, premises=(_derived_ancestor_alice_bob(), LEAF_BC)
    )


# --- construction and validation ----------------------------------------------------------


def test_leaf_explanation_has_no_rule_and_no_premises() -> None:
    assert LEAF_AB.rule is None
    assert LEAF_AB.premises == ()


def test_leaf_explanation_rejects_premises() -> None:
    with pytest.raises(InvalidExplanationError):
        Explanation(fact=FACT_AB, rule=None, premises=(LEAF_BC,))


def test_derived_explanation_requires_a_rule_and_at_least_one_premise() -> None:
    derived = _derived_ancestor_alice_bob()
    assert derived.rule == BASE_RULE
    assert derived.premises == (LEAF_AB,)


def test_derived_explanation_rejects_empty_premises() -> None:
    fact = build_fact(build_relation(ANCESTOR, ALICE, BOB))
    with pytest.raises(InvalidExplanationError):
        Explanation(fact=fact, rule=BASE_RULE, premises=())


def test_derived_explanation_error_names_the_rule() -> None:
    fact = build_fact(build_relation(ANCESTOR, ALICE, BOB))
    with pytest.raises(InvalidExplanationError, match="ancestor_base"):
        Explanation(fact=fact, rule=BASE_RULE, premises=())


# --- is_originating ----------------------------------------------------------------------


def test_is_originating_true_for_leaf() -> None:
    assert LEAF_AB.is_originating() is True


def test_is_originating_false_for_derived() -> None:
    assert _derived_ancestor_alice_bob().is_originating() is False


# --- originating_facts ---------------------------------------------------------------------


def test_originating_facts_of_a_leaf_is_itself() -> None:
    assert LEAF_AB.originating_facts() == (FACT_AB,)


def test_originating_facts_of_a_one_level_derivation() -> None:
    assert _derived_ancestor_alice_bob().originating_facts() == (FACT_AB,)


def test_originating_facts_of_a_two_level_derivation() -> None:
    explanation = _derived_ancestor_alice_carol()
    assert set(explanation.originating_facts()) == {FACT_AB, FACT_BC}


def test_originating_facts_deduplicates() -> None:
    """A proof citing the same leaf fact via two different branches
    reports it once."""
    explanation = Explanation(
        fact=build_fact(build_relation(ANCESTOR, ALICE, CAROL)),
        rule=STEP_RULE,
        premises=(LEAF_AB, LEAF_AB),
    )
    assert explanation.originating_facts() == (FACT_AB,)


def test_originating_facts_is_in_canonical_order() -> None:
    from aurum_core.symbolic_reasoning.relations import fact_sort_key

    explanation = _derived_ancestor_alice_carol()
    assert list(explanation.originating_facts()) == sorted(
        explanation.originating_facts(), key=fact_sort_key
    )


# --- rules_fired -------------------------------------------------------------------------


def test_rules_fired_empty_for_a_leaf() -> None:
    assert LEAF_AB.rules_fired() == ()


def test_rules_fired_of_a_one_level_derivation() -> None:
    assert _derived_ancestor_alice_bob().rules_fired() == (BASE_RULE,)


def test_rules_fired_of_a_two_level_derivation_includes_both_rules() -> None:
    explanation = _derived_ancestor_alice_carol()
    assert set(explanation.rules_fired()) == {BASE_RULE, STEP_RULE}


def test_rules_fired_deduplicates() -> None:
    """The same rule firing twice (at different points in a proof)
    reports it once."""
    inner = _derived_ancestor_bob_carol()
    outer_fact = build_fact(build_relation(ANCESTOR, ALICE, CAROL))
    explanation = Explanation(fact=outer_fact, rule=BASE_RULE, premises=(inner,))
    assert explanation.rules_fired() == (BASE_RULE,)


def test_rules_fired_is_in_canonical_order() -> None:
    from aurum_core.symbolic_reasoning.rules import rule_sort_key

    explanation = _derived_ancestor_alice_carol()
    assert list(explanation.rules_fired()) == sorted(
        explanation.rules_fired(), key=rule_sort_key
    )


# --- intermediate_conclusions ----------------------------------------------------------------


def test_intermediate_conclusions_empty_for_a_leaf() -> None:
    assert LEAF_AB.intermediate_conclusions() == ()


def test_intermediate_conclusions_empty_for_a_one_level_derivation() -> None:
    """The root's own fact is the "final conclusion," not an
    "intermediate" one -- and its only premise is a leaf."""
    assert _derived_ancestor_alice_bob().intermediate_conclusions() == ()


def test_intermediate_conclusions_of_a_two_level_derivation() -> None:
    """`ancestor(alice, bob)` is an intermediate conclusion on the way
    to the root `ancestor(alice, carol)` -- derived, but not the final
    answer."""
    explanation = _derived_ancestor_alice_carol()
    intermediate_facts = explanation.intermediate_conclusions()
    assert build_fact(build_relation(ANCESTOR, ALICE, BOB)) in intermediate_facts


def test_intermediate_conclusions_excludes_the_root_fact_even_if_derived() -> None:
    explanation = _derived_ancestor_alice_carol()
    assert explanation.fact not in explanation.intermediate_conclusions()


def test_intermediate_conclusions_excludes_leaf_facts() -> None:
    explanation = _derived_ancestor_alice_carol()
    assert FACT_AB not in explanation.intermediate_conclusions()
    assert FACT_BC not in explanation.intermediate_conclusions()


# --- equality, hashing, dataclass shape -----------------------------------------------------


def test_explanation_equality_by_value() -> None:
    assert Explanation(fact=FACT_AB, rule=None, premises=()) == LEAF_AB


def test_explanation_is_hashable() -> None:
    assert hash(LEAF_AB) == hash(LEAF_AB)


def test_explanation_is_frozen() -> None:
    with pytest.raises(AttributeError):
        LEAF_AB.rule = BASE_RULE  # type: ignore[misc]


def test_explanation_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Explanation(FACT_AB, None, ())  # type: ignore[misc]


def test_explanation_pickle_round_trip() -> None:
    import pickle

    explanation = _derived_ancestor_alice_carol()
    restored = pickle.loads(pickle.dumps(explanation))
    assert restored == explanation


# --- InferenceResult -----------------------------------------------------------------------


def test_inference_result_holds_facts_and_explanations() -> None:
    result = InferenceResult(
        facts=frozenset({FACT_AB}), explanations=((FACT_AB, LEAF_AB),)
    )
    assert result.facts == frozenset({FACT_AB})
    assert result.explanations == ((FACT_AB, LEAF_AB),)


def test_explanation_for_returns_the_matching_explanation() -> None:
    result = InferenceResult(
        facts=frozenset({FACT_AB}), explanations=((FACT_AB, LEAF_AB),)
    )
    assert result.explanation_for(FACT_AB) == LEAF_AB


def test_explanation_for_returns_none_when_absent() -> None:
    result = InferenceResult(
        facts=frozenset({FACT_AB}), explanations=((FACT_AB, LEAF_AB),)
    )
    assert result.explanation_for(FACT_BC) is None


def test_sorted_facts_is_canonically_ordered() -> None:
    from aurum_core.symbolic_reasoning.relations import fact_sort_key

    result = InferenceResult(
        facts=frozenset({FACT_AB, FACT_BC}),
        explanations=((FACT_AB, LEAF_AB), (FACT_BC, LEAF_BC)),
    )
    assert list(result.sorted_facts()) == sorted([FACT_AB, FACT_BC], key=fact_sort_key)


def test_inference_result_equality_by_value() -> None:
    first = InferenceResult(
        facts=frozenset({FACT_AB}), explanations=((FACT_AB, LEAF_AB),)
    )
    second = InferenceResult(
        facts=frozenset({FACT_AB}), explanations=((FACT_AB, LEAF_AB),)
    )
    assert first == second


def test_inference_result_is_hashable() -> None:
    result = InferenceResult(
        facts=frozenset({FACT_AB}), explanations=((FACT_AB, LEAF_AB),)
    )
    assert hash(result) == hash(result)


def test_inference_result_is_frozen() -> None:
    result = InferenceResult(facts=frozenset(), explanations=())
    with pytest.raises(AttributeError):
        result.facts = frozenset({FACT_AB})  # type: ignore[misc]


def test_inference_result_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        InferenceResult(frozenset(), ())  # type: ignore[misc]


def test_inference_result_empty_facts_and_explanations() -> None:
    result = InferenceResult(facts=frozenset(), explanations=())
    assert result.sorted_facts() == ()
    assert result.explanation_for(FACT_AB) is None
