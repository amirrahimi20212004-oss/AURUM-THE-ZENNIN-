"""`InferenceEngine` (`docs/78` §14, ADR-0062) -- `infer` (forward) and
`query` (backward), both returning an `InferenceResult`."""

from aurum_core.symbolic_reasoning.explanation import InferenceResult
from aurum_core.symbolic_reasoning.forward_chaining import run_forward_chaining
from aurum_core.symbolic_reasoning.inference_engine import InferenceEngine
from aurum_core.symbolic_reasoning.knowledge_base import build_knowledge_base
from aurum_core.symbolic_reasoning.queries import Query, build_query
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
X = Variable(name="?X")
Y = Variable(name="?Y")
Z = Variable(name="?Z")

FACT_AB = build_fact(build_relation(PARENT, ALICE, BOB))
FACT_BC = build_fact(build_relation(PARENT, BOB, CAROL))
FACT_MAN_ALICE = build_fact(build_relation(MAN, ALICE))

BASE_RULE = build_rule(
    "ancestor_base", build_relation(ANCESTOR, X, Y), build_relation(PARENT, X, Y)
)
STEP_RULE = build_rule(
    "ancestor_step",
    build_relation(ANCESTOR, X, Z),
    build_relation(PARENT, X, Y),
    build_relation(ANCESTOR, Y, Z),
)
MORTAL_RULE = build_rule(
    "mortal_from_man", build_relation(MORTAL, X), build_relation(MAN, X)
)


# --- infer -------------------------------------------------------------------------------


def test_infer_delegates_to_run_forward_chaining() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    assert InferenceEngine().infer(kb) == run_forward_chaining(kb)


def test_infer_returns_an_inference_result() -> None:
    kb = build_knowledge_base(facts=[FACT_AB])
    assert isinstance(InferenceEngine().infer(kb), InferenceResult)


def test_infer_on_an_empty_knowledge_base() -> None:
    result = InferenceEngine().infer(build_knowledge_base())
    assert result.facts == frozenset()


# --- query -------------------------------------------------------------------------------


def test_query_returns_an_inference_result() -> None:
    kb = build_knowledge_base(facts=[FACT_MAN_ALICE], rules=[MORTAL_RULE])
    result = InferenceEngine().query(kb, build_query(build_relation(MORTAL, ALICE)))
    assert isinstance(result, InferenceResult)


def test_query_ground_goal_that_is_provable() -> None:
    kb = build_knowledge_base(facts=[FACT_MAN_ALICE], rules=[MORTAL_RULE])
    result = InferenceEngine().query(kb, Query(goal=build_relation(MORTAL, ALICE)))
    assert result.facts == frozenset({build_fact(build_relation(MORTAL, ALICE))})


def test_query_ground_goal_that_is_not_provable() -> None:
    kb = build_knowledge_base(facts=[FACT_MAN_ALICE], rules=[MORTAL_RULE])
    result = InferenceEngine().query(kb, Query(goal=build_relation(MORTAL, BOB)))
    assert result.facts == frozenset()


def test_query_variable_goal_returns_every_answer() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    result = InferenceEngine().query(kb, Query(goal=build_relation(ANCESTOR, ALICE, Z)))
    assert result.facts == frozenset(
        {
            build_fact(build_relation(ANCESTOR, ALICE, BOB)),
            build_fact(build_relation(ANCESTOR, ALICE, CAROL)),
        }
    )


def test_query_does_not_require_infer_to_have_run_first() -> None:
    kb = build_knowledge_base(facts=[FACT_MAN_ALICE], rules=[MORTAL_RULE])
    result = InferenceEngine().query(kb, Query(goal=build_relation(MORTAL, ALICE)))
    assert len(result.facts) == 1


def test_query_every_returned_fact_has_an_explanation() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    result = InferenceEngine().query(kb, Query(goal=build_relation(ANCESTOR, X, Z)))
    for fact in result.facts:
        assert result.explanation_for(fact) is not None


def test_query_does_not_compute_facts_unrelated_to_the_goal() -> None:
    """A query for `mortal(alice)` must not force derivation of
    unrelated facts a full `infer()` would have computed."""
    kb = build_knowledge_base(
        facts=[FACT_MAN_ALICE, FACT_AB, FACT_BC],
        rules=[MORTAL_RULE, BASE_RULE, STEP_RULE],
    )
    result = InferenceEngine().query(kb, Query(goal=build_relation(MORTAL, ALICE)))
    assert result.facts == frozenset({build_fact(build_relation(MORTAL, ALICE))})


def test_query_first_proof_wins_when_two_paths_establish_the_same_fact() -> None:
    """A fact both directly asserted and separately derivable by a
    rule -- deterministic first-wins semantics from `backward_chaining`
    own order (facts before rules)."""
    fact_mortal_alice = build_fact(build_relation(MORTAL, ALICE))
    kb = build_knowledge_base(
        facts=[FACT_MAN_ALICE, fact_mortal_alice], rules=[MORTAL_RULE]
    )
    result = InferenceEngine().query(kb, Query(goal=build_relation(MORTAL, ALICE)))
    explanation = result.explanation_for(fact_mortal_alice)
    assert explanation is not None
    assert explanation.is_originating()


# --- infer vs query consistency -----------------------------------------------------------


def test_query_answers_are_a_subset_of_infer_results() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    engine = InferenceEngine()
    all_facts = engine.infer(kb).facts
    query_facts = engine.query(kb, Query(goal=build_relation(ANCESTOR, X, Z))).facts
    assert query_facts <= all_facts


def test_query_and_infer_agree_on_a_specific_fact() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    engine = InferenceEngine()
    goal_fact = build_fact(build_relation(ANCESTOR, ALICE, CAROL))
    assert goal_fact in engine.infer(kb).facts
    query_result = engine.query(kb, Query(goal=build_relation(ANCESTOR, ALICE, CAROL)))
    assert goal_fact in query_result.facts


# --- equality, hashing, dataclass shape -----------------------------------------------------


def test_inference_engine_instances_are_equal() -> None:
    assert InferenceEngine() == InferenceEngine()


def test_inference_engine_instances_are_hashable() -> None:
    assert hash(InferenceEngine()) == hash(InferenceEngine())


def test_inference_engine_is_reusable_across_multiple_knowledge_bases() -> None:
    engine = InferenceEngine()
    first_kb = build_knowledge_base(facts=[FACT_AB])
    second_kb = build_knowledge_base(facts=[FACT_BC])
    assert engine.infer(first_kb).facts == frozenset({FACT_AB})
    assert engine.infer(second_kb).facts == frozenset({FACT_BC})
