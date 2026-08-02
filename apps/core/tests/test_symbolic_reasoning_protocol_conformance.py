"""Protocol conformance (`docs/78` §16, ADR-0062 Testing list) --
"reasoning algorithms must depend only upon abstract interfaces" (the
milestone's own words). `test_symbolic_reasoning_boundaries.py` proves
this *statically* (no reasoning module even mentions `KnowledgeBase`
by name); this file proves it *dynamically*: forward chaining, backward
chaining, and `InferenceEngine` all produce correct results against an
independent `KnowledgeSource` implementation that shares no code with
`KnowledgeBase` at all.
"""

from dataclasses import dataclass

from aurum_core.symbolic_reasoning.backward_chaining import run_backward_chaining
from aurum_core.symbolic_reasoning.forward_chaining import run_forward_chaining
from aurum_core.symbolic_reasoning.inference_engine import InferenceEngine
from aurum_core.symbolic_reasoning.knowledge_base import (
    KnowledgeBase,
    KnowledgeSource,
    build_knowledge_base,
)
from aurum_core.symbolic_reasoning.queries import Query
from aurum_core.symbolic_reasoning.relations import Fact, build_fact, build_relation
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


@dataclass(frozen=True, slots=True)
class _ListBackedKnowledgeSource:
    """A `KnowledgeSource` implementation deliberately shaped nothing
    like `KnowledgeBase` -- plain lists internally, no `with_fact`/
    `with_rule` mutators, no duplicate-name validation, rules supplied
    in whatever order the caller likes (unsorted). If any reasoning
    module secretly depended on `KnowledgeBase`-specific behaviour
    (its internal `_facts`/`_rules` field names, its canonical-sort-at-
    construction guarantee), this type would expose it."""

    fact_list: list[Fact]
    rule_list: list[Rule]

    def facts(self) -> frozenset[Fact]:
        return frozenset(self.fact_list)

    def rules(self) -> tuple[Rule, ...]:
        return tuple(self.rule_list)


def _fake_source() -> _ListBackedKnowledgeSource:
    return _ListBackedKnowledgeSource(
        fact_list=[FACT_BC, FACT_AB], rule_list=[STEP_RULE, BASE_RULE]
    )


# --- structural conformance ----------------------------------------------------------------


def test_fake_source_is_not_a_knowledge_base() -> None:
    assert not isinstance(_fake_source(), KnowledgeBase)


def test_fake_source_satisfies_the_knowledge_source_protocol_shape() -> None:
    source: KnowledgeSource = _fake_source()
    assert isinstance(source.facts(), frozenset)
    assert isinstance(source.rules(), tuple)


# --- forward chaining against a non-KnowledgeBase source -----------------------------------


def test_forward_chaining_produces_correct_results_against_the_fake_source() -> None:
    fake = _fake_source()
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC], rules=[BASE_RULE, STEP_RULE])
    fake_result = run_forward_chaining(fake)
    real_result = run_forward_chaining(kb)
    assert fake_result == real_result


def test_forward_chaining_derives_the_transitive_fact_via_the_fake_source() -> None:
    fake = _fake_source()
    result = run_forward_chaining(fake)
    assert build_fact(build_relation(ANCESTOR, ALICE, CAROL)) in result.facts


def test_forward_chaining_via_fake_source_does_not_depend_on_its_rule_order() -> None:
    """The fake supplies rules in reverse (`[STEP_RULE, BASE_RULE]`)
    and does *not* canonically sort them the way `KnowledgeBase` does
    -- proving `forward_chaining.run_forward_chaining` itself is
    robust to whatever order `.rules()` happens to return, not merely
    benefiting from `KnowledgeBase`'s own sorting."""
    unsorted_fake = _ListBackedKnowledgeSource(
        fact_list=[FACT_AB, FACT_BC], rule_list=[STEP_RULE, BASE_RULE]
    )
    sorted_fake = _ListBackedKnowledgeSource(
        fact_list=[FACT_AB, FACT_BC], rule_list=[BASE_RULE, STEP_RULE]
    )
    assert run_forward_chaining(unsorted_fake) == run_forward_chaining(sorted_fake)


# --- backward chaining against a non-KnowledgeBase source ----------------------------------


def test_backward_chaining_proves_a_goal_via_the_fake_source() -> None:
    fake = _fake_source()
    goal = build_relation(ANCESTOR, ALICE, CAROL)
    proofs = run_backward_chaining(fake, goal)
    assert len(proofs) == 1


def test_backward_chaining_fails_correctly_via_the_fake_source() -> None:
    fake = _fake_source()
    goal = build_relation(ANCESTOR, CAROL, ALICE)
    assert run_backward_chaining(fake, goal) == ()


# --- InferenceEngine against a non-KnowledgeBase source -------------------------------------


def test_inference_engine_infer_accepts_the_fake_source() -> None:
    fake = _fake_source()
    result = InferenceEngine().infer(fake)
    assert build_fact(build_relation(ANCESTOR, ALICE, CAROL)) in result.facts


def test_inference_engine_query_accepts_the_fake_source() -> None:
    fake = _fake_source()
    result = InferenceEngine().query(
        fake, Query(goal=build_relation(ANCESTOR, ALICE, Z))
    )
    assert build_fact(build_relation(ANCESTOR, ALICE, BOB)) in result.facts
    assert build_fact(build_relation(ANCESTOR, ALICE, CAROL)) in result.facts


# --- a second, minimal conforming source (duck typing, no shared base) ----------------------


class _EmptySource:
    """No dataclass, no shared base class with `_ListBackedKnowledgeSource`
    or `KnowledgeBase` at all -- pure duck typing is what `Protocol`
    permits, and this proves it works down to the minimal case."""

    def facts(self) -> frozenset[Fact]:
        return frozenset()

    def rules(self) -> tuple[Rule, ...]:
        return ()


def test_a_second_unrelated_conforming_type_also_works() -> None:
    source: KnowledgeSource = _EmptySource()
    result = InferenceEngine().infer(source)
    assert result.facts == frozenset()
