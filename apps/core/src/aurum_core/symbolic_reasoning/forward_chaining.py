"""Forward chaining (`docs/78` §12, ADR-0062) -- the naive fixed-point
algorithm: repeatedly apply every rule (in canonical order) against the
*previous pass's* fact set, adding whatever comes out new, until a full
pass adds nothing. **Termination is structural, not empirical.** This
engine has no compound terms (`terms.py`'s own scope note), so a
`Fact`'s possible term values are drawn from a fixed, finite universe
of `Entity`s already mentioned somewhere in the initial facts or rules
-- inference can recombine those entities into new relations, but can
never invent a new one. The fact set therefore has a hard upper bound
(`|entities| ^ max_arity * |predicates|`), it only ever grows
(`newly_derived` is additive, nothing is ever retracted), and a
strictly growing, upper-bounded sequence must reach a fixed point.
`_MAX_ITERATIONS` below is a defensive backstop for that guarantee,
not a substitute for it.

This is intentionally **naive**, not semi-naive, evaluation: within one
pass, every rule sees the *same* fact snapshot from the start of that
pass, even if an earlier rule in this same pass already derived
something new -- new facts only become visible to every rule starting
the *next* pass. This costs some extra passes for long dependency
chains (bounded by the chain's own depth, still far under
`_MAX_ITERATIONS` for any realistic rule set) in exchange for a fixed-
point loop simple enough to read start to finish.
"""

from aurum_core.symbolic_reasoning.explanation import Explanation, InferenceResult
from aurum_core.symbolic_reasoning.knowledge_base import KnowledgeSource
from aurum_core.symbolic_reasoning.relations import Fact, fact_sort_key
from aurum_core.symbolic_reasoning.rule_engine import RuleEngine

_MAX_ITERATIONS = 10_000


class ForwardChainingLimitExceededError(RuntimeError):
    """Raised only if forward chaining fails to reach a fixed point
    within `_MAX_ITERATIONS` passes -- a defensive guard the module
    docstring's own termination argument says should be unreachable;
    it exists in case a future change to this package's term model
    (e.g. reintroducing compound terms) ever invalidates that
    argument."""


def run_forward_chaining(kb: KnowledgeSource) -> InferenceResult:
    """`docs/78` §12. Runs every rule in `kb.rules()` (already in
    canonical order) against `kb.facts()` repeatedly until a full pass
    derives no new fact, then returns every fact known -- original and
    derived -- each paired with a complete `Explanation`. Within a
    pass, the first rule (canonical order) to derive a previously-
    unknown fact owns that fact's `Explanation`; every later rule or
    grounding that re-derives the same fact this run is ignored, so
    the result is identical regardless of how many redundant ways a
    fact happens to be provable."""
    engine = RuleEngine()
    explanations: dict[Fact, Explanation] = {
        fact: Explanation(fact=fact, rule=None, premises=()) for fact in kb.facts()
    }
    current_facts: frozenset[Fact] = frozenset(explanations)
    rules = kb.rules()
    for _ in range(_MAX_ITERATIONS):
        newly_derived: dict[Fact, Explanation] = {}
        for rule in rules:
            for derived_fact, explanation in engine.apply(
                rule, current_facts, explanations
            ):
                if (
                    derived_fact not in explanations
                    and derived_fact not in newly_derived
                ):
                    newly_derived[derived_fact] = explanation
        if not newly_derived:
            return InferenceResult(
                facts=frozenset(explanations),
                explanations=tuple(
                    sorted(
                        explanations.items(), key=lambda pair: fact_sort_key(pair[0])
                    )
                ),
            )
        explanations.update(newly_derived)
        current_facts = frozenset(explanations)
    raise ForwardChainingLimitExceededError(
        f"forward chaining did not reach a fixed point within {_MAX_ITERATIONS} passes"
    )
