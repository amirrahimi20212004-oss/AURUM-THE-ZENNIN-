"""Backward chaining (`docs/78` §13, ADR-0062) -- SLD-resolution-style
proof search, with cycle-guarded recursion."""

from aurum_core.symbolic_reasoning.backward_chaining import run_backward_chaining
from aurum_core.symbolic_reasoning.bindings import resolve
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
P = Predicate(name="p", arity=1)
Q = Predicate(name="q", arity=1)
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


def _chain_kb() -> KnowledgeBase:
    return build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD], rules=[BASE_RULE, STEP_RULE]
    )


# --- proving a fully-ground goal ----------------------------------------------------------


def test_proves_a_directly_asserted_fact() -> None:
    kb = build_knowledge_base(facts=[FACT_MAN_ALICE])
    goal = build_relation(MAN, ALICE)
    proofs = run_backward_chaining(kb, goal)
    assert len(proofs) == 1
    _, explanation = proofs[0]
    assert explanation.is_originating()


def test_fails_to_prove_an_absent_fact() -> None:
    kb = build_knowledge_base(facts=[FACT_MAN_ALICE])
    goal = build_relation(MAN, BOB)
    assert run_backward_chaining(kb, goal) == ()


def test_proves_a_directly_derivable_ground_goal() -> None:
    kb = build_knowledge_base(facts=[FACT_MAN_ALICE], rules=[MORTAL_RULE])
    goal = build_relation(MORTAL, ALICE)
    proofs = run_backward_chaining(kb, goal)
    assert len(proofs) == 1
    _, explanation = proofs[0]
    assert explanation.rule == MORTAL_RULE


def test_proves_a_recursively_derivable_ground_goal() -> None:
    kb = _chain_kb()
    goal = build_relation(ANCESTOR, ALICE, DANA)
    proofs = run_backward_chaining(kb, goal)
    assert len(proofs) == 1
    _, explanation = proofs[0]
    assert set(explanation.originating_facts()) == {FACT_AB, FACT_BC, FACT_CD}


def test_fails_to_prove_an_unentailed_recursive_goal() -> None:
    kb = _chain_kb()
    goal = build_relation(ANCESTOR, DANA, ALICE)
    assert run_backward_chaining(kb, goal) == ()


# --- proving a goal with variables (query enumeration) -----------------------------------


def test_proves_every_binding_for_a_partially_ground_goal() -> None:
    kb = _chain_kb()
    goal = build_relation(ANCESTOR, ALICE, Z)
    proofs = run_backward_chaining(kb, goal)
    resolved_second_args = {resolve(binding, Z) for binding, _ in proofs}
    assert resolved_second_args == {BOB, CAROL, DANA}


def test_proves_every_binding_for_a_fully_variable_goal() -> None:
    kb = _chain_kb()
    goal = build_relation(ANCESTOR, X, Z)
    proofs = run_backward_chaining(kb, goal)
    pairs = {(resolve(binding, X), resolve(binding, Z)) for binding, _ in proofs}
    assert pairs == {
        (ALICE, BOB),
        (ALICE, CAROL),
        (ALICE, DANA),
        (BOB, CAROL),
        (BOB, DANA),
        (CAROL, DANA),
    }


def test_variable_query_matching_facts_directly() -> None:
    kb = build_knowledge_base(facts=[FACT_AB, FACT_BC])
    goal = build_relation(PARENT, X, Y)
    proofs = run_backward_chaining(kb, goal)
    assert len(proofs) == 2


# --- query matching / variable substitution -----------------------------------------------


def test_each_proof_explanation_fact_is_ground() -> None:
    kb = _chain_kb()
    goal = build_relation(ANCESTOR, X, Z)
    proofs = run_backward_chaining(kb, goal)
    for _, explanation in proofs:
        assert all(
            explanation.fact.relation.terms[i] not in (X, Y, Z)
            for i in range(len(explanation.fact.relation.terms))
        )


def test_binding_resolves_every_goal_variable() -> None:
    kb = _chain_kb()
    goal = build_relation(ANCESTOR, ALICE, Z)
    proofs = run_backward_chaining(kb, goal)
    for binding, _ in proofs:
        resolved = resolve(binding, Z)
        assert resolved != Z


# --- cyclic rule protection ------------------------------------------------------------------


def test_directly_self_referential_rule_alone_proves_nothing() -> None:
    """`p(?X) :- p(?X)` with no base fact -- the cyclic branch is
    pruned, not raised, and there is no other way to prove it."""
    self_ref_rule = build_rule("self_ref", build_relation(P, X), build_relation(P, X))
    kb = build_knowledge_base(rules=[self_ref_rule])
    assert run_backward_chaining(kb, build_relation(P, ALICE)) == ()


def test_self_referential_rule_does_not_hang() -> None:
    """The real proof this must never infinite-loop or raise
    `RecursionError` -- if it does, the test itself times out/crashes."""
    self_ref_rule = build_rule("self_ref", build_relation(P, X), build_relation(P, X))
    kb = build_knowledge_base(rules=[self_ref_rule])
    result = run_backward_chaining(kb, build_relation(P, ALICE))
    assert result == ()


def test_self_referential_rule_still_succeeds_via_a_direct_fact() -> None:
    """A separate, non-cyclic proof path (a direct fact) succeeds even
    though the self-referential rule's own branch is pruned."""
    self_ref_rule = build_rule("self_ref", build_relation(P, X), build_relation(P, X))
    fact_p_alice = build_fact(build_relation(P, ALICE))
    kb = build_knowledge_base(facts=[fact_p_alice], rules=[self_ref_rule])
    proofs = run_backward_chaining(kb, build_relation(P, ALICE))
    assert len(proofs) >= 1
    assert any(explanation.is_originating() for _, explanation in proofs)


def test_mutually_recursive_rules_with_no_base_case_prove_nothing() -> None:
    """`p(?X) :- q(?X)` and `q(?X) :- p(?X)`, no facts -- a mutual
    cycle, still pruned without raising."""
    p_from_q = build_rule("p_from_q", build_relation(P, X), build_relation(Q, X))
    q_from_p = build_rule("q_from_p", build_relation(Q, X), build_relation(P, X))
    kb = build_knowledge_base(rules=[p_from_q, q_from_p])
    assert run_backward_chaining(kb, build_relation(P, ALICE)) == ()
    assert run_backward_chaining(kb, build_relation(Q, ALICE)) == ()


def test_data_cycle_in_a_recursive_rule_does_not_hang() -> None:
    """`parent(dana, alice)` closes the alice->bob->carol->dana chain
    into a cycle; backward-chaining `ancestor(alice, alice)` must
    terminate via the cycle guard rather than recursing forever."""
    cyclic_fact = build_fact(build_relation(PARENT, DANA, ALICE))
    kb = build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD, cyclic_fact], rules=[BASE_RULE, STEP_RULE]
    )
    proofs = run_backward_chaining(kb, build_relation(ANCESTOR, ALICE, ALICE))
    assert len(proofs) >= 1


def test_three_rule_cycle_does_not_hang() -> None:
    """`p(?X) :- q(?X)`, `q(?X) :- r(?X)`, `r(?X) :- p(?X)` -- a
    longer mutual cycle, still terminates."""
    r = Predicate(name="r", arity=1)
    p_from_q = build_rule("p_from_q", build_relation(P, X), build_relation(Q, X))
    q_from_r = build_rule("q_from_r", build_relation(Q, X), build_relation(r, X))
    r_from_p = build_rule("r_from_p", build_relation(r, X), build_relation(P, X))
    kb = build_knowledge_base(rules=[p_from_q, q_from_r, r_from_p])
    assert run_backward_chaining(kb, build_relation(P, ALICE)) == ()


# --- variable renaming apart ------------------------------------------------------------------


def test_rule_variables_do_not_leak_into_the_caller_binding() -> None:
    """The rule's own `?X` must never be confused with the goal's
    `?X` -- proving `ancestor(?X, dana)` (caller's `?X`) against
    `ancestor_step`'s body (which also uses `?X` internally) must not
    corrupt the caller's own binding for its `?X`."""
    kb = _chain_kb()
    goal = build_relation(ANCESTOR, X, DANA)
    proofs = run_backward_chaining(kb, goal)
    resolved = {resolve(binding, X) for binding, _ in proofs}
    assert resolved == {ALICE, BOB, CAROL}


def test_repeated_rule_application_does_not_collide_variable_names() -> None:
    """`ancestor_step` fires multiple times in one proof of
    `ancestor(alice, dana)` (a three-hop chain) -- each instantiation
    must get independently fresh variables or the proof would fail to
    find the deepest binding."""
    kb = _chain_kb()
    proofs = run_backward_chaining(kb, build_relation(ANCESTOR, ALICE, DANA))
    assert len(proofs) == 1


def test_two_sibling_goals_using_the_same_rule_do_not_collide() -> None:
    """A rule body with two goals that each independently invoke the
    *same* other rule (through different entities) must not have their
    variable renamings collide with each other."""
    grandparent = Predicate(name="grandparent", arity=2)
    both_ancestors_rule = build_rule(
        "both_ancestors",
        build_relation(grandparent, X, Z),
        build_relation(ANCESTOR, X, Y),
        build_relation(ANCESTOR, Y, Z),
    )
    kb = build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD],
        rules=[BASE_RULE, STEP_RULE, both_ancestors_rule],
    )
    proofs = run_backward_chaining(kb, build_relation(grandparent, ALICE, DANA))
    assert len(proofs) >= 1


# --- determinism -------------------------------------------------------------------------


def test_backward_chaining_is_deterministic_across_repeated_runs() -> None:
    kb = _chain_kb()
    goal = build_relation(ANCESTOR, ALICE, Z)
    assert run_backward_chaining(kb, goal) == run_backward_chaining(kb, goal)


def test_backward_chaining_result_independent_of_rule_declaration_order() -> None:
    kb_forward = build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD], rules=[BASE_RULE, STEP_RULE]
    )
    kb_reversed = build_knowledge_base(
        facts=[FACT_AB, FACT_BC, FACT_CD], rules=[STEP_RULE, BASE_RULE]
    )
    goal = build_relation(ANCESTOR, ALICE, Z)
    forward = run_backward_chaining(kb_forward, goal)
    reversed_result = run_backward_chaining(kb_reversed, goal)
    assert {resolve(b, Z) for b, _ in forward} == {
        resolve(b, Z) for b, _ in reversed_result
    }


# --- edge cases -----------------------------------------------------------------------------


def test_backward_chaining_against_an_empty_knowledge_base_proves_nothing() -> None:
    kb = build_knowledge_base()
    assert run_backward_chaining(kb, build_relation(MAN, ALICE)) == ()


def test_backward_chaining_a_ground_goal_whose_predicate_is_unknown() -> None:
    kb = _chain_kb()
    unknown = Predicate(name="unknown_predicate", arity=1)
    assert run_backward_chaining(kb, build_relation(unknown, ALICE)) == ()


def test_backward_chaining_proof_can_combine_a_direct_fact_and_a_rule() -> None:
    """Both `MORTAL_RULE` (via `MAN_ALICE`) and a direct fact can prove
    the same predicate for different entities -- both proof paths
    coexist without interference."""
    fact_mortal_bob = build_fact(build_relation(MORTAL, BOB))
    kb = build_knowledge_base(
        facts=[FACT_MAN_ALICE, fact_mortal_bob], rules=[MORTAL_RULE]
    )
    alice_proofs = run_backward_chaining(kb, build_relation(MORTAL, ALICE))
    bob_proofs = run_backward_chaining(kb, build_relation(MORTAL, BOB))
    assert len(alice_proofs) == 1
    assert len(bob_proofs) == 1
    assert bob_proofs[0][1].is_originating()
