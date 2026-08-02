"""`RuleEngine` (`docs/78` §11, ADR-0062) -- evaluates one `Rule` at a
time against a fact set: every way the rule's body is currently
satisfied, and the `Fact`/`Explanation` each such grounding derives.
Distinct from `forward_chaining.py`, which drives *all* rules to a
fixed point -- `RuleEngine` only ever looks at one rule and one fact
snapshot, and never iterates to convergence itself. This split is what
makes "rule evaluation" independently testable from "forward
chaining" (`docs/78` §14's own testing list keeps them separate).
"""

from collections.abc import Mapping
from dataclasses import dataclass

from aurum_core.symbolic_reasoning.bindings import EMPTY_BINDING, ground_entity
from aurum_core.symbolic_reasoning.explanation import Explanation
from aurum_core.symbolic_reasoning.matching import match_body
from aurum_core.symbolic_reasoning.relations import Fact, Relation, build_fact
from aurum_core.symbolic_reasoning.rules import Rule


@dataclass(frozen=True, slots=True, kw_only=True)
class RuleEngine:
    """Stateless -- carries no fields of its own. A frozen dataclass
    (rather than a bare function) because the milestone lists
    `RuleEngine` as one of its required types; every instance is
    interchangeable, so equality/hashing fall out for free."""

    def apply(
        self,
        rule: Rule,
        facts: frozenset[Fact],
        explanations: Mapping[Fact, Explanation],
    ) -> tuple[tuple[Fact, Explanation], ...]:
        """`docs/78` §11. Every `(derived_fact, explanation)` pair
        obtained by satisfying `rule`'s body against `facts` in every
        possible way, in canonical grounding order (`matching.
        match_body`'s own order). `explanations` must already have an
        entry for every fact in `facts` -- each premise's own
        `Explanation` is looked up from it, never rebuilt, so a
        derived fact's proof always cites the *original* justification
        for each premise rather than a copy. Raises `bindings.
        UnboundVariableError` only if `rule` violates its own safety
        invariant (unreachable in practice: `Rule.__post_init__`
        already rejects a rule whose head names a variable its body
        never binds, and every body variable that DOES get bound is
        bound to a ground `Entity`, because `facts` -- and therefore
        every `Match.binding` built from it -- is ground by
        construction)."""
        derived: list[tuple[Fact, Explanation]] = []
        for grounding in match_body(rule.body, facts, EMPTY_BINDING):
            final_binding = grounding[-1].binding
            head_terms = tuple(
                ground_entity(term, final_binding) for term in rule.head.terms
            )
            derived_relation = Relation(predicate=rule.head.predicate, terms=head_terms)
            derived_fact = build_fact(derived_relation)
            premises = tuple(explanations[match.fact] for match in grounding)
            explanation = Explanation(fact=derived_fact, rule=rule, premises=premises)
            derived.append((derived_fact, explanation))
        return tuple(derived)
