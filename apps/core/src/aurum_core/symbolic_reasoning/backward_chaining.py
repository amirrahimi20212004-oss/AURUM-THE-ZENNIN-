"""Backward chaining (`docs/78` §13, ADR-0062) -- SLD-resolution-style
proof search: to prove a goal, either match it directly against a
known fact, or find a rule whose head unifies with it and prove that
rule's whole body, recursively. Unlike forward chaining
(`forward_chaining.py`), termination here is **not** structurally
guaranteed by the finite entity universe alone -- a goal can recurse
into an equivalent goal indefinitely (a directly self-referential rule
`p(?X) :- p(?X)`, or two rules mutually invoking each other, or even a
*data* cycle such as `parent(a, b)` and `parent(b, a)` under a
transitive-closure rule). This module's cycle guard is what makes
those terminate.

**Cyclic rule protection prunes a branch; it never raises.** When the
*resolved* goal currently being proved reappears on its own proof
stack, that specific derivation attempt simply fails (contributes no
results) -- it does not raise an exception, because a different,
non-cyclic proof of the same goal (e.g. a direct fact) may still
succeed, and the caller should see that success, not an error.

**Rule variables are renamed apart on every instantiation.** A goal
being proved and a rule's own head/body can both mention a variable
named `?X` while meaning entirely different things -- the rule's `?X`
belongs to that one rule application, not to the caller's proof state.
`_rename_apart` gives every variable in a rule a fresh, globally unique
name (`name#<id>`) each time the rule is tried, using an explicit `int`
counter threaded through the recursive search (never a hidden mutable
global) so the whole run stays reproducible: the same knowledge base
and the same goal always produce the same sequence of counter values,
because the traversal order producing them is itself canonical (facts
via `matching.match_all`'s `fact_sort_key` order, rules via
`kb.rules()`'s already-canonical `rule_sort_key` order).
"""

from collections.abc import Mapping

from aurum_core.symbolic_reasoning.bindings import (
    EMPTY_BINDING,
    Binding,
    ground_entity,
    resolve,
)
from aurum_core.symbolic_reasoning.explanation import Explanation
from aurum_core.symbolic_reasoning.knowledge_base import KnowledgeSource
from aurum_core.symbolic_reasoning.matching import match_all, match_relation
from aurum_core.symbolic_reasoning.relations import (
    Relation,
    build_fact,
    build_relation,
    relation_variables,
)
from aurum_core.symbolic_reasoning.rules import Rule, build_rule
from aurum_core.symbolic_reasoning.terms import Variable

_MAX_DEPTH = 500

Proof = tuple[Binding, Explanation]
"""One successful way to prove a goal: the `Binding` in effect at
success, and the `Explanation` proving it."""


class BackwardChainingDepthExceededError(RuntimeError):
    """Raised only if a proof search recurses past `_MAX_DEPTH`
    distinct (non-cyclic) goals on one branch -- the cycle guard
    already prevents *repeating* a goal, so this can only fire on a
    proof chain long enough to visit `_MAX_DEPTH` genuinely different
    goals, which realistic rule sets and knowledge bases should never
    approach; it exists to turn a pathological case into a clear error
    rather than a `RecursionError`."""


def run_backward_chaining(kb: KnowledgeSource, goal: Relation) -> tuple[Proof, ...]:
    """`docs/78` §13. Every distinct way `goal` (which may itself
    contain `Variable`s, e.g. a query pattern) can be proved true
    against `kb`, each a `Proof` -- ordered deterministically: fact-
    matches (`matching.match_all` order) before rule-derivations
    (`kb.rules()` order), consistent with the "fact matching before
    rule search" division `_prove` and `RuleEngine.apply` share by
    construction."""
    results, _ = _prove(kb, goal, EMPTY_BINDING, (), 0)
    return results


def _prove(
    kb: KnowledgeSource,
    goal: Relation,
    binding: Binding,
    goal_stack: tuple[Relation, ...],
    next_id: int,
) -> tuple[tuple[Proof, ...], int]:
    if len(goal_stack) >= _MAX_DEPTH:
        raise BackwardChainingDepthExceededError(
            f"backward chaining exceeded the maximum proof depth of {_MAX_DEPTH}"
        )
    resolved_goal = _resolve_relation(goal, binding)
    if resolved_goal in goal_stack:
        return (), next_id
    new_stack = (*goal_stack, resolved_goal)

    results: list[Proof] = []
    for match in match_all(goal, kb.facts(), binding):
        results.append(
            (match.binding, Explanation(fact=match.fact, rule=None, premises=()))
        )

    for rule in kb.rules():
        renamed_rule, next_id = _rename_apart(rule, next_id)
        head_binding = match_relation(goal, renamed_rule.head, binding)
        if head_binding is None:
            continue
        body_results, next_id = _prove_body(
            kb, renamed_rule.body, head_binding, new_stack, next_id
        )
        for body_binding, premise_explanations in body_results:
            head_terms = tuple(
                ground_entity(term, body_binding) for term in renamed_rule.head.terms
            )
            derived_relation = build_relation(renamed_rule.head.predicate, *head_terms)
            derived_fact = build_fact(derived_relation)
            explanation = Explanation(
                fact=derived_fact, rule=rule, premises=premise_explanations
            )
            results.append((body_binding, explanation))

    return tuple(results), next_id


def _prove_body(
    kb: KnowledgeSource,
    body: tuple[Relation, ...],
    binding: Binding,
    goal_stack: tuple[Relation, ...],
    next_id: int,
) -> tuple[tuple[tuple[Binding, tuple[Explanation, ...]], ...], int]:
    """Proves every relation in `body`, in order, threading the
    binding from one to the next -- the conjunctive-join counterpart of
    `matching.match_body`, except each step is a full recursive `_prove`
    (may itself apply rules) rather than a plain fact match."""
    if not body:
        return ((binding, ()),), next_id
    first, *rest = body
    first_results, next_id = _prove(kb, first, binding, goal_stack, next_id)
    combined: list[tuple[Binding, tuple[Explanation, ...]]] = []
    for first_binding, first_explanation in first_results:
        rest_results, next_id = _prove_body(
            kb, tuple(rest), first_binding, goal_stack, next_id
        )
        for rest_binding, rest_explanations in rest_results:
            combined.append((rest_binding, (first_explanation, *rest_explanations)))
    return tuple(combined), next_id


def _resolve_relation(relation: Relation, binding: Binding) -> Relation:
    """The `matching.Relation` a goal currently *means* once `binding`
    is applied to every term -- what the cycle guard compares, so that
    two syntactically different goal expressions that already resolve
    to the same relation are correctly recognised as the same goal."""
    resolved_terms = tuple(resolve(binding, term) for term in relation.terms)
    return build_relation(relation.predicate, *resolved_terms)


def _rename_apart(rule: Rule, next_id: int) -> tuple[Rule, int]:
    """A copy of `rule` with every one of its own variables replaced by
    a fresh, globally unique `Variable` (`name#<next_id>`) -- consumes
    exactly one id per rule instantiation (shared by every variable in
    that one head+body, since the *original* names already
    distinguish them from each other within the rule)."""
    suffix = f"#{next_id}"
    mapping: dict[Variable, Variable] = {
        variable: Variable(name=f"{variable.name}{suffix}")
        for variable in _rule_variables(rule)
    }
    renamed_head = _rename_relation(rule.head, mapping)
    renamed_body = tuple(_rename_relation(relation, mapping) for relation in rule.body)
    return build_rule(rule.name, renamed_head, *renamed_body), next_id + 1


def _rule_variables(rule: Rule) -> tuple[Variable, ...]:
    seen: dict[Variable, None] = {}
    for variable in relation_variables(rule.head):
        seen.setdefault(variable, None)
    for relation in rule.body:
        for variable in relation_variables(relation):
            seen.setdefault(variable, None)
    return tuple(seen)


def _rename_relation(
    relation: Relation, mapping: Mapping[Variable, Variable]
) -> Relation:
    renamed_terms = tuple(
        mapping[term] if isinstance(term, Variable) else term for term in relation.terms
    )
    return build_relation(relation.predicate, *renamed_terms)
