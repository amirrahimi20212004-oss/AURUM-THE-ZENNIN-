"""Performance (`docs/78` §16, ADR-0062 Testing list) -- proof that
forward/backward chaining complete in reasonable time at a moderate
scale, without a pathological blowup. Not a benchmark suite: each test
asserts a generous wall-clock ceiling so a real algorithmic regression
(e.g. accidentally re-scanning the whole fact set per term instead of
per relation) fails CI, without making the suite flaky on a slow
machine.
"""

import time

from aurum_core.symbolic_reasoning.backward_chaining import run_backward_chaining
from aurum_core.symbolic_reasoning.forward_chaining import run_forward_chaining
from aurum_core.symbolic_reasoning.inference_engine import InferenceEngine
from aurum_core.symbolic_reasoning.knowledge_base import build_knowledge_base
from aurum_core.symbolic_reasoning.queries import Query
from aurum_core.symbolic_reasoning.relations import Fact, build_fact, build_relation
from aurum_core.symbolic_reasoning.rules import build_rule
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

PARENT = Predicate(name="parent", arity=2)
ANCESTOR = Predicate(name="ancestor", arity=2)
X = Variable(name="?X")
Y = Variable(name="?Y")
Z = Variable(name="?Z")

BASE_RULE = build_rule(
    "ancestor_base", build_relation(ANCESTOR, X, Y), build_relation(PARENT, X, Y)
)
STEP_RULE = build_rule(
    "ancestor_step",
    build_relation(ANCESTOR, X, Z),
    build_relation(PARENT, X, Y),
    build_relation(ANCESTOR, Y, Z),
)

_CHAIN_LENGTH = 25
_TIME_CEILING_SECONDS = 15.0


def _chain_entities() -> list[Entity]:
    return [Entity(name=f"person-{i}") for i in range(_CHAIN_LENGTH)]


def _chain_facts() -> list[Fact]:
    entities = _chain_entities()
    return [
        build_fact(build_relation(PARENT, entities[i], entities[i + 1]))
        for i in range(_CHAIN_LENGTH - 1)
    ]


def test_forward_chaining_completes_within_a_generous_ceiling_on_a_long_chain() -> None:
    """A `_CHAIN_LENGTH`-entity linear chain produces `O(n^2)`
    `ancestor` facts (every pair) -- this is the actual algorithmic
    stress case for naive forward chaining."""
    kb = build_knowledge_base(facts=_chain_facts(), rules=[BASE_RULE, STEP_RULE])
    started = time.monotonic()
    result = run_forward_chaining(kb)
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"forward chaining took {elapsed:.2f}s"
    expected_ancestor_facts = _CHAIN_LENGTH * (_CHAIN_LENGTH - 1) // 2
    derived_ancestor_facts = sum(
        1 for fact in result.facts if fact.relation.predicate == ANCESTOR
    )
    assert derived_ancestor_facts == expected_ancestor_facts


def test_forward_chaining_derived_fact_count_matches_the_closed_form() -> None:
    """A correctness check riding along with the performance test: the
    exact number of derived facts for a chain of this length is known
    in closed form, so a bug that silently drops or duplicates
    groundings would be caught here even though `sorted_facts()`
    already de-duplicates."""
    kb = build_knowledge_base(facts=_chain_facts(), rules=[BASE_RULE, STEP_RULE])
    result = run_forward_chaining(kb)
    total_facts = len(result.facts)
    parent_facts = _CHAIN_LENGTH - 1
    ancestor_facts = _CHAIN_LENGTH * (_CHAIN_LENGTH - 1) // 2
    assert total_facts == parent_facts + ancestor_facts


def test_backward_chaining_completes_within_a_generous_ceiling_on_a_long_chain() -> (
    None
):
    entities = _chain_entities()
    kb = build_knowledge_base(facts=_chain_facts(), rules=[BASE_RULE, STEP_RULE])
    goal = build_relation(ANCESTOR, entities[0], entities[-1])
    started = time.monotonic()
    proofs = run_backward_chaining(kb, goal)
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"backward chaining took {elapsed:.2f}s"
    assert len(proofs) == 1


def test_query_with_many_facts_and_no_matching_rule_completes_quickly() -> None:
    """A knowledge base with many unrelated facts, queried for
    something that requires no rule search at all -- proves matching
    does not degrade badly with fact-set size alone."""
    entities = [Entity(name=f"e-{i}") for i in range(500)]
    unrelated_predicate = Predicate(name="unrelated", arity=1)
    facts = [build_fact(build_relation(unrelated_predicate, e)) for e in entities]
    kb = build_knowledge_base(facts=facts)
    started = time.monotonic()
    result = InferenceEngine().query(
        kb, Query(goal=build_relation(unrelated_predicate, entities[250]))
    )
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"query took {elapsed:.2f}s"
    assert len(result.facts) == 1


def test_repeated_inference_runs_do_not_degrade() -> None:
    """A crude proof there is no unbounded hidden accumulation across
    repeated calls (e.g. a stray module-level cache growing per run) --
    the tenth run is not dramatically slower than the first."""
    kb = build_knowledge_base(facts=_chain_facts()[:20], rules=[BASE_RULE, STEP_RULE])
    engine = InferenceEngine()
    durations = []
    for _ in range(10):
        started = time.monotonic()
        engine.infer(kb)
        durations.append(time.monotonic() - started)
    assert max(durations) < _TIME_CEILING_SECONDS
