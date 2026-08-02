"""`KnowledgeBase`/`KnowledgeSource` (`docs/78` §8, ADR-0062) -- the
immutable fact/rule store, and the Protocol reasoning algorithms
depend on instead of the concrete type."""

import pytest

from aurum_core.symbolic_reasoning.knowledge_base import (
    DuplicateRuleNameError,
    KnowledgeBase,
    KnowledgeSource,
    build_knowledge_base,
)
from aurum_core.symbolic_reasoning.relations import Fact, build_fact, build_relation
from aurum_core.symbolic_reasoning.rules import Rule, build_rule
from aurum_core.symbolic_reasoning.terms import Entity, Predicate, Variable

PARENT = Predicate(name="parent", arity=2)
MORTAL = Predicate(name="mortal", arity=1)
MAN = Predicate(name="man", arity=1)
ALICE = Entity(name="alice")
BOB = Entity(name="bob")
CAROL = Entity(name="carol")
X = Variable(name="?X")

FACT_AB = build_fact(build_relation(PARENT, ALICE, BOB))
FACT_BC = build_fact(build_relation(PARENT, BOB, CAROL))
RULE_MORTAL = build_rule(
    "mortal_from_man", build_relation(MORTAL, X), build_relation(MAN, X)
)


# --- construction ------------------------------------------------------------------------


def test_build_knowledge_base_with_no_args_is_empty() -> None:
    kb = build_knowledge_base()
    assert kb.facts() == frozenset()
    assert kb.rules() == ()


def test_build_knowledge_base_holds_facts() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC])
    assert kb.facts() == frozenset({FACT_AB, FACT_BC})


def test_build_knowledge_base_holds_rules() -> None:
    kb = build_knowledge_base(rules=[RULE_MORTAL])
    assert kb.rules() == (RULE_MORTAL,)


def test_build_knowledge_base_deduplicates_facts() -> None:
    """ "duplicate facts" -- the same fact supplied twice collapses to
    one, via `frozenset` membership."""
    kb = build_knowledge_base(facts=[FACT_AB, FACT_AB])
    assert len(kb.facts()) == 1


def test_build_knowledge_base_rejects_duplicate_rule_names() -> None:
    other_body = build_rule(
        "mortal_from_man", build_relation(MORTAL, X), build_relation(PARENT, X, X)
    )
    with pytest.raises(DuplicateRuleNameError):
        build_knowledge_base(rules=[RULE_MORTAL, other_body])


def test_build_knowledge_base_sorts_rules_canonically() -> None:
    a = build_rule("a_rule", build_relation(MORTAL, X), build_relation(MAN, X))
    z = build_rule("z_rule", build_relation(MORTAL, X), build_relation(MAN, X))
    kb = build_knowledge_base(rules=[z, a])
    assert kb.rules() == (a, z)


# --- facts() / rules() / sorted_facts() ---------------------------------------------------


def test_facts_returns_a_frozenset() -> None:
    kb = build_knowledge_base(facts=[FACT_AB])
    assert isinstance(kb.facts(), frozenset)


def test_rules_returns_a_tuple() -> None:
    kb = build_knowledge_base(rules=[RULE_MORTAL])
    assert isinstance(kb.rules(), tuple)


def test_sorted_facts_is_deterministic_order() -> None:
    kb = build_knowledge_base(facts=[FACT_BC, FACT_AB])
    first = kb.sorted_facts()
    second = kb.sorted_facts()
    assert first == second


def test_sorted_facts_contains_every_fact() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC])
    assert set(kb.sorted_facts()) == {FACT_AB, FACT_BC}


def test_has_fact_true_for_known_fact() -> None:
    kb = build_knowledge_base(facts=[FACT_AB])
    assert kb.has_fact(FACT_AB) is True


def test_has_fact_false_for_unknown_fact() -> None:
    kb = build_knowledge_base(facts=[FACT_AB])
    assert kb.has_fact(FACT_BC) is False


# --- immutability: with_fact / with_facts / with_rule -------------------------------------


def test_with_fact_returns_a_new_knowledge_base() -> None:
    kb = build_knowledge_base()
    updated = kb.with_fact(FACT_AB)
    assert updated is not kb


def test_with_fact_does_not_mutate_the_original() -> None:
    kb = build_knowledge_base()
    kb.with_fact(FACT_AB)
    assert kb.facts() == frozenset()


def test_with_fact_adds_the_fact() -> None:
    kb = build_knowledge_base()
    updated = kb.with_fact(FACT_AB)
    assert updated.has_fact(FACT_AB)


def test_with_fact_on_an_already_known_fact_is_a_no_op_on_size() -> None:
    kb = build_knowledge_base(facts=[FACT_AB])
    updated = kb.with_fact(FACT_AB)
    assert len(updated.facts()) == 1


def test_with_facts_adds_every_fact() -> None:
    kb = build_knowledge_base()
    updated = kb.with_facts([FACT_AB, FACT_BC])
    assert updated.facts() == frozenset({FACT_AB, FACT_BC})


def test_with_facts_does_not_mutate_the_original() -> None:
    kb = build_knowledge_base(facts=[FACT_AB])
    kb.with_facts([FACT_BC])
    assert kb.facts() == frozenset({FACT_AB})


def test_with_rule_returns_a_new_knowledge_base() -> None:
    kb = build_knowledge_base()
    updated = kb.with_rule(RULE_MORTAL)
    assert updated is not kb


def test_with_rule_does_not_mutate_the_original() -> None:
    kb = build_knowledge_base()
    kb.with_rule(RULE_MORTAL)
    assert kb.rules() == ()


def test_with_rule_adds_the_rule() -> None:
    kb = build_knowledge_base()
    updated = kb.with_rule(RULE_MORTAL)
    assert updated.rules() == (RULE_MORTAL,)


def test_with_rule_rejects_a_duplicate_name() -> None:
    kb = build_knowledge_base(rules=[RULE_MORTAL])
    other_body = build_rule(
        "mortal_from_man", build_relation(MORTAL, X), build_relation(PARENT, X, X)
    )
    with pytest.raises(DuplicateRuleNameError):
        kb.with_rule(other_body)


def test_with_rule_maintains_canonical_order() -> None:
    z = build_rule("z_rule", build_relation(MORTAL, X), build_relation(MAN, X))
    a = build_rule("a_rule", build_relation(MORTAL, X), build_relation(MAN, X))
    kb = build_knowledge_base(rules=[z]).with_rule(a)
    assert kb.rules() == (a, z)


def test_repeated_mutators_compose_without_side_effects() -> None:
    base = build_knowledge_base()
    branch_one = base.with_fact(FACT_AB)
    branch_two = base.with_fact(FACT_BC)
    assert branch_one.facts() == frozenset({FACT_AB})
    assert branch_two.facts() == frozenset({FACT_BC})
    assert base.facts() == frozenset()


# --- equality, hashing, dataclass shape -----------------------------------------------------


def test_knowledge_base_equality_by_facts_and_rules() -> None:
    first = build_knowledge_base(facts=[FACT_AB], rules=[RULE_MORTAL])
    second = build_knowledge_base(facts=[FACT_AB], rules=[RULE_MORTAL])
    assert first == second


def test_knowledge_base_equality_is_independent_of_rule_insertion_order() -> None:
    a = build_rule("a_rule", build_relation(MORTAL, X), build_relation(MAN, X))
    z = build_rule("z_rule", build_relation(MORTAL, X), build_relation(MAN, X))
    forward = build_knowledge_base(rules=[a, z])
    reversed_kb = build_knowledge_base(rules=[z, a])
    assert forward == reversed_kb


def test_knowledge_base_is_hashable() -> None:
    kb = build_knowledge_base(facts=[FACT_AB], rules=[RULE_MORTAL])
    assert hash(kb) == hash(kb)


def test_knowledge_base_is_frozen() -> None:
    kb = build_knowledge_base()
    with pytest.raises(AttributeError):
        kb._facts = frozenset()  # type: ignore[misc]


def test_knowledge_base_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        KnowledgeBase(frozenset(), ())  # type: ignore[misc]


# --- KnowledgeSource Protocol conformance -----------------------------------------------


def test_knowledge_base_conforms_to_knowledge_source_structurally() -> None:
    kb: KnowledgeSource = build_knowledge_base(facts=[FACT_AB], rules=[RULE_MORTAL])
    assert kb.facts() == frozenset({FACT_AB})
    assert kb.rules() == (RULE_MORTAL,)


class _FakeKnowledgeSource:
    """A minimal, independent `KnowledgeSource` implementation --
    proof that reasoning algorithms depending on the Protocol (not
    `KnowledgeBase`) can be satisfied by any conforming type,
    "concrete storage must remain replaceable" (the milestone's own
    words)."""

    def __init__(self, facts: frozenset[Fact], rules: tuple[Rule, ...]) -> None:
        self._facts = facts
        self._rules = rules

    def facts(self) -> frozenset[Fact]:
        return self._facts

    def rules(self) -> tuple[Rule, ...]:
        return self._rules


def test_a_non_knowledge_base_type_satisfies_the_protocol() -> None:
    fake: KnowledgeSource = _FakeKnowledgeSource(frozenset({FACT_AB}), (RULE_MORTAL,))
    assert fake.facts() == frozenset({FACT_AB})
    assert fake.rules() == (RULE_MORTAL,)


def test_fake_knowledge_source_is_not_a_knowledge_base() -> None:
    fake = _FakeKnowledgeSource(frozenset(), ())
    assert not isinstance(fake, KnowledgeBase)
