"""Serialization (`docs/78` §16, ADR-0062 Testing list) -- every
public type in this package is a plain, frozen `dataclass` over
already-serializable fields (strings, tuples, frozensets of the same),
so Python's own `pickle` protocol round-trips every one of them without
any custom `__reduce__`/`__getstate__`. This file proves that
end-to-end for every type the milestone names, plus the composite
results (`InferenceResult`, proof-tree `Explanation`s) inference
actually produces.
"""

import pickle

from aurum_core.symbolic_reasoning.backward_chaining import run_backward_chaining
from aurum_core.symbolic_reasoning.bindings import EMPTY_BINDING, Binding
from aurum_core.symbolic_reasoning.explanation import Explanation, InferenceResult
from aurum_core.symbolic_reasoning.forward_chaining import run_forward_chaining
from aurum_core.symbolic_reasoning.inference_engine import InferenceEngine
from aurum_core.symbolic_reasoning.knowledge_base import (
    KnowledgeBase,
    build_knowledge_base,
)
from aurum_core.symbolic_reasoning.matching import Match, match_fact
from aurum_core.symbolic_reasoning.queries import Query, build_query
from aurum_core.symbolic_reasoning.relations import (
    Fact,
    Relation,
    build_fact,
    build_relation,
)
from aurum_core.symbolic_reasoning.rule_engine import RuleEngine
from aurum_core.symbolic_reasoning.rules import Rule, build_rule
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

BASE_RULE = build_rule(
    "ancestor_base", build_relation(ANCESTOR, X, Y), build_relation(PARENT, X, Y)
)
STEP_RULE = build_rule(
    "ancestor_step",
    build_relation(ANCESTOR, X, Z),
    build_relation(PARENT, X, Y),
    build_relation(ANCESTOR, Y, Z),
)


def _round_trip[T](value: T) -> T:
    result: T = pickle.loads(pickle.dumps(value))
    return result


# --- atomic vocabulary --------------------------------------------------------------------


def test_entity_round_trips() -> None:
    assert _round_trip(ALICE) == ALICE


def test_variable_round_trips() -> None:
    assert _round_trip(X) == X


def test_predicate_round_trips() -> None:
    assert _round_trip(PARENT) == PARENT


def test_relation_round_trips() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    assert _round_trip(relation) == relation


def test_relation_with_variables_round_trips() -> None:
    relation = build_relation(PARENT, X, Y)
    assert _round_trip(relation) == relation


def test_fact_round_trips() -> None:
    assert _round_trip(FACT_AB) == FACT_AB


# --- rules and knowledge base -------------------------------------------------------------


def test_rule_round_trips() -> None:
    assert _round_trip(BASE_RULE) == BASE_RULE


def test_recursive_rule_round_trips() -> None:
    assert _round_trip(STEP_RULE) == STEP_RULE


def test_knowledge_base_round_trips() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    restored = _round_trip(kb)
    assert restored == kb
    assert isinstance(restored, KnowledgeBase)
    assert restored.facts() == kb.facts()
    assert restored.rules() == kb.rules()


def test_empty_knowledge_base_round_trips() -> None:
    kb = build_knowledge_base()
    assert _round_trip(kb) == kb


# --- bindings and matches ------------------------------------------------------------------


def test_empty_binding_round_trips() -> None:
    assert _round_trip(EMPTY_BINDING) == EMPTY_BINDING


def test_extended_binding_round_trips() -> None:
    binding = EMPTY_BINDING.extend(X, ALICE).extend(Y, BOB)
    restored = _round_trip(binding)
    assert restored == binding
    assert isinstance(restored, Binding)


def test_match_round_trips() -> None:
    pattern = build_relation(PARENT, X, Y)
    match = match_fact(pattern, FACT_AB, EMPTY_BINDING)
    assert match is not None
    restored = _round_trip(match)
    assert restored == match
    assert isinstance(restored, Match)


# --- queries ---------------------------------------------------------------------------


def test_query_round_trips() -> None:
    query = build_query(build_relation(PARENT, X, Y))
    assert _round_trip(query) == query
    assert isinstance(_round_trip(query), Query)


# --- explanations and inference results -----------------------------------------------------


def test_leaf_explanation_round_trips() -> None:
    explanation = Explanation(fact=FACT_AB, rule=None, premises=())
    restored = _round_trip(explanation)
    assert restored == explanation
    assert restored.is_originating()


def test_derived_explanation_round_trips_with_nested_premises() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    result = run_forward_chaining(kb)
    explanation = result.explanation_for(
        build_fact(build_relation(ANCESTOR, ALICE, CAROL))
    )
    assert explanation is not None
    restored = _round_trip(explanation)
    assert restored == explanation
    assert restored.originating_facts() == explanation.originating_facts()
    assert restored.rules_fired() == explanation.rules_fired()


def test_inference_result_round_trips() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    result = run_forward_chaining(kb)
    restored = _round_trip(result)
    assert restored == result
    assert isinstance(restored, InferenceResult)
    assert restored.facts == result.facts


def test_forward_chaining_full_result_round_trips_end_to_end() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    result = InferenceEngine().infer(kb)
    restored = _round_trip(result)
    for fact in result.facts:
        assert restored.explanation_for(fact) == result.explanation_for(fact)


def test_backward_chaining_proofs_round_trip() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    goal = build_relation(ANCESTOR, ALICE, Z)
    proofs = run_backward_chaining(kb, goal)
    restored_proofs = _round_trip(proofs)
    assert restored_proofs == proofs


# --- stateless engine types --------------------------------------------------------------


def test_rule_engine_round_trips() -> None:
    engine = RuleEngine()
    assert _round_trip(engine) == engine


def test_inference_engine_round_trips() -> None:
    engine = InferenceEngine()
    assert _round_trip(engine) == engine


# --- round-tripped values are usable, not just equal --------------------------------------


def test_round_tripped_fact_is_usable_as_a_dict_key() -> None:
    restored = _round_trip(FACT_AB)
    assert {restored: "value"}[FACT_AB] == "value"


def test_round_tripped_knowledge_base_can_still_be_reasoned_over() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    restored_kb = _round_trip(kb)
    original_result = run_forward_chaining(kb)
    restored_result = run_forward_chaining(restored_kb)
    assert original_result == restored_result


def test_round_tripped_rule_is_still_a_valid_immutable_rule() -> None:
    restored = _round_trip(BASE_RULE)
    assert isinstance(restored, Rule)
    assert restored.name == "ancestor_base"


def test_round_tripped_relation_and_fact_are_distinguishable_types() -> None:
    relation = build_relation(PARENT, ALICE, BOB)
    fact = build_fact(relation)
    restored_relation = _round_trip(relation)
    restored_fact = _round_trip(fact)
    assert isinstance(restored_relation, Relation)
    assert isinstance(restored_fact, Fact)
