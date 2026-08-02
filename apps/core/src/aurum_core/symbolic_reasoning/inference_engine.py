"""`InferenceEngine` (`docs/78` §14, ADR-0062) -- the top-level entry
point: `infer` runs forward chaining to a fixed point over a whole
`KnowledgeSource`; `query` backward-chains to answer one `Query`. Both
return an `InferenceResult`, so a caller never needs to know which
chaining direction actually answered its question, and every derived
fact either can produce carries a complete `Explanation` regardless of
which direction found it.
"""

from dataclasses import dataclass

from aurum_core.symbolic_reasoning.backward_chaining import run_backward_chaining
from aurum_core.symbolic_reasoning.explanation import Explanation, InferenceResult
from aurum_core.symbolic_reasoning.forward_chaining import run_forward_chaining
from aurum_core.symbolic_reasoning.knowledge_base import KnowledgeSource
from aurum_core.symbolic_reasoning.queries import Query
from aurum_core.symbolic_reasoning.relations import Fact, fact_sort_key


@dataclass(frozen=True, slots=True, kw_only=True)
class InferenceEngine:
    """Stateless -- carries no fields of its own, the same reason
    `RuleEngine` is a frozen dataclass with none: the milestone lists
    it as a required type, and every instance is interchangeable, so
    equality/hashing fall out for free."""

    def infer(self, kb: KnowledgeSource) -> InferenceResult:
        """`docs/78` §14. Forward-chains `kb` to a fixed point --
        every fact the knowledge base entails (original and derived),
        each with a complete `Explanation`."""
        return run_forward_chaining(kb)

    def query(self, kb: KnowledgeSource, query: Query) -> InferenceResult:
        """`docs/78` §14. Backward-chains to answer `query.goal` --
        every distinct ground instantiation of it that is provable,
        each with a complete `Explanation`. Does not require `infer`
        to have already been run, and does not compute any fact
        `infer` would eventually derive but this specific goal never
        needed. When two proof paths establish the exact same ground
        fact (e.g. it is both an asserted fact and separately
        derivable by a rule), the first one found -- in
        `backward_chaining`'s own deterministic order -- is the
        `Explanation` kept."""
        proofs = run_backward_chaining(kb, query.goal)
        facts: dict[Fact, Explanation] = {}
        for _binding, explanation in proofs:
            if explanation.fact not in facts:
                facts[explanation.fact] = explanation
        return InferenceResult(
            facts=frozenset(facts),
            explanations=tuple(
                sorted(facts.items(), key=lambda pair: fact_sort_key(pair[0]))
            ),
        )
