"""`Query` (`docs/78` §13, ADR-0062) -- a single, possibly-variable-
containing `Relation` the caller wants proved against a `KnowledgeBase`,
answered by backward chaining (`backward_chaining.run_backward_
chaining`, via `InferenceEngine.query`).
"""

from dataclasses import dataclass

from aurum_core.symbolic_reasoning.relations import Relation


@dataclass(frozen=True, slots=True, kw_only=True)
class Query:
    """What `InferenceEngine.query` answers. `goal` may be fully
    ground (a yes/no question: "is this specific fact true?") or
    contain `Variable`s (an enumeration question: "for which bindings
    is this true?") -- both are answered the same way, by backward
    chaining."""

    goal: Relation


def build_query(relation: Relation) -> Query:
    """`docs/78` §13. The one constructor every caller should use --
    named for symmetry with `build_relation`/`build_fact`/`build_rule`,
    even though `Query` has nothing left to validate beyond what
    `Relation` already validated at its own construction."""
    return Query(goal=relation)
