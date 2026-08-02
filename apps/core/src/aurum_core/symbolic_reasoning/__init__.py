"""`aurum_core.symbolic_reasoning` -- the Symbolic Reasoning Engine
(`docs/78`, ADR-0062). A domain-agnostic, deterministic inference
substrate over facts, predicates, relations, and logical rules, sitting
between the knowledge layer and the hypothesis layer:

```
Research Intelligence -> Knowledge Extraction -> Knowledge Graph ->
Symbolic Reasoning Engine -> Hypothesis Generation -> Planning ->
Decision Systems
```

**Infrastructure only.** It contains no financial, scientific,
mathematical, economic, biological, legal, or machine-learning
knowledge -- `Entity.name` and `Predicate.name` are open strings, never
a closed vocabulary. Every later milestone that needs to reason over
facts (Knowledge Extraction, Domain Models, Causal Knowledge Graphs,
Research Intelligence, Hypothesis Generation, Autonomous Scientists)
supplies its own facts, predicates, and rules; this package supplies
only the reasoning.

**Deliberately Datalog-shaped, not full Prolog**: terms are atomic
(`terms.py`) -- no function symbols, no nested terms -- which keeps the
entity universe finite and makes forward chaining's termination
structural, not empirical (`forward_chaining.py`). Backward chaining
(`backward_chaining.py`) can still recurse into an equivalent goal
indefinitely (a self-referential rule, or a data cycle), so it carries
its own explicit cycle guard: a repeated *resolved* goal on the current
proof stack prunes that branch rather than raising.

**No randomness, no probabilistic or Bayesian inference, no neural
networks, no optimisation, no SAT/SMT solver, no external theorem
prover, no LLM integration, no search beyond explicit rule traversal.**
`Rule`s are pure data (`rules.py`); `KnowledgeBase` is immutable
(`knowledge_base.py`) -- every mutator returns a new instance. Every
`Fact`/`Relation`/`Rule` sequence that must be iterated in a user-
visible order goes through an explicit `*_sort_key` function
(`term_sort_key`, `relation_sort_key`, `fact_sort_key`, `rule_sort_key`)
rather than relying on dataclass ordering or `frozenset`/`dict`
iteration order, so identical inputs always produce identical outputs
-- including explanation text, not only the final answer.

Every derived fact carries a complete `Explanation` proof tree
(originating facts, rules fired, intermediate conclusions, final
conclusion) -- nothing here can be inferred without traceability.

See the module-level docstrings for the full design; this file only
re-exports the public interface.
"""

from aurum_core.symbolic_reasoning.backward_chaining import (
    BackwardChainingDepthExceededError,
    Proof,
    run_backward_chaining,
)
from aurum_core.symbolic_reasoning.bindings import (
    EMPTY_BINDING,
    Binding,
    UnboundVariableError,
    ground_entity,
    resolve,
    substitute,
    unify,
)
from aurum_core.symbolic_reasoning.explanation import (
    Explanation,
    InferenceResult,
    InvalidExplanationError,
)
from aurum_core.symbolic_reasoning.forward_chaining import (
    ForwardChainingLimitExceededError,
    run_forward_chaining,
)
from aurum_core.symbolic_reasoning.identifiers import derive_fact_id, derive_rule_id
from aurum_core.symbolic_reasoning.inference_engine import InferenceEngine
from aurum_core.symbolic_reasoning.knowledge_base import (
    DuplicateRuleNameError,
    KnowledgeBase,
    KnowledgeSource,
    build_knowledge_base,
)
from aurum_core.symbolic_reasoning.matching import (
    Match,
    match_all,
    match_body,
    match_fact,
    match_relation,
)
from aurum_core.symbolic_reasoning.queries import Query, build_query
from aurum_core.symbolic_reasoning.relations import (
    Fact,
    InvalidRelationError,
    Relation,
    build_fact,
    build_relation,
    fact_sort_key,
    relation_sort_key,
    relation_variables,
)
from aurum_core.symbolic_reasoning.rule_engine import RuleEngine
from aurum_core.symbolic_reasoning.rules import (
    InvalidRuleError,
    Rule,
    build_rule,
    rule_sort_key,
)
from aurum_core.symbolic_reasoning.terms import (
    Entity,
    InvalidTermError,
    Predicate,
    Term,
    Variable,
    is_ground,
    term_sort_key,
)

__all__ = [
    "EMPTY_BINDING",
    "BackwardChainingDepthExceededError",
    "Binding",
    "DuplicateRuleNameError",
    "Entity",
    "Explanation",
    "Fact",
    "ForwardChainingLimitExceededError",
    "InferenceEngine",
    "InferenceResult",
    "InvalidExplanationError",
    "InvalidRelationError",
    "InvalidRuleError",
    "InvalidTermError",
    "KnowledgeBase",
    "KnowledgeSource",
    "Match",
    "Predicate",
    "Proof",
    "Query",
    "Relation",
    "Rule",
    "RuleEngine",
    "Term",
    "UnboundVariableError",
    "Variable",
    "build_fact",
    "build_knowledge_base",
    "build_query",
    "build_relation",
    "build_rule",
    "derive_fact_id",
    "derive_rule_id",
    "fact_sort_key",
    "ground_entity",
    "is_ground",
    "match_all",
    "match_body",
    "match_fact",
    "match_relation",
    "relation_sort_key",
    "relation_variables",
    "resolve",
    "rule_sort_key",
    "run_backward_chaining",
    "run_forward_chaining",
    "substitute",
    "term_sort_key",
    "unify",
]
