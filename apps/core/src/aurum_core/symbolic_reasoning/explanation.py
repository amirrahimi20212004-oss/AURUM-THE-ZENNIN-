"""`Explanation` and `InferenceResult` (`docs/78` §10, ADR-0062) -- the
proof-tree node type every inference produces, and the bundle of every
fact an inference run establishes together with its proof. Nothing in
this package may hand back a derived fact without one of these
attached ("nothing may be inferred without traceability," the
milestone's own words).
"""

from dataclasses import dataclass

from aurum_core.symbolic_reasoning.relations import Fact, fact_sort_key
from aurum_core.symbolic_reasoning.rules import Rule, rule_sort_key


class InvalidExplanationError(ValueError):
    """Raised when a caller-supplied `Explanation` is internally
    inconsistent: an originating fact (`rule=None`) may not cite
    premises, and a derived fact (`rule` set) must cite at least one."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Explanation:
    """One proof-tree node. A **leaf** (`rule=None`, `premises=()`) is
    an originating fact -- asserted directly into a `KnowledgeBase`,
    never derived. An **internal node** (`rule` set) is a derived fact:
    `rule` is the rule that concluded it, `premises` the `Explanation`
    of every fact that satisfied `rule`'s body, in the rule's own body
    order -- recursively, itself a leaf or an internal node. Walking
    `premises` to their own leaves is the "dependency tracing" the
    milestone asks for; the full recursive structure is the "proof
    tree."
    """

    fact: Fact
    rule: Rule | None
    premises: tuple["Explanation", ...]

    def __post_init__(self) -> None:
        if self.rule is None and self.premises:
            raise InvalidExplanationError(
                "an originating fact (rule=None) must not cite premises"
            )
        if self.rule is not None and not self.premises:
            raise InvalidExplanationError(
                f"a fact derived by rule {self.rule.name!r} must cite at least one premise"
            )

    def is_originating(self) -> bool:
        """`docs/78` §10. `True` for a leaf -- a fact asserted directly,
        never derived."""
        return self.rule is None

    def originating_facts(self) -> tuple[Fact, ...]:
        """`docs/78` §10. Every leaf fact this proof ultimately rests
        on, in canonical (`fact_sort_key`) order, de-duplicated -- the
        "originating facts" the milestone's explanation-tree
        requirement names explicitly."""
        seen: dict[Fact, None] = {}
        _collect_originating_facts(self, seen)
        return tuple(sorted(seen, key=fact_sort_key))

    def rules_fired(self) -> tuple[Rule, ...]:
        """`docs/78` §10. Every distinct rule anywhere in this proof
        tree, in canonical (`rule_sort_key`) order -- the "rules fired"
        the milestone's explanation-tree requirement names explicitly."""
        seen: dict[Rule, None] = {}
        _collect_rules_fired(self, seen)
        return tuple(sorted(seen, key=rule_sort_key))

    def intermediate_conclusions(self) -> tuple[Fact, ...]:
        """`docs/78` §10. Every derived (non-leaf) fact anywhere in this
        proof tree *excluding* the tree's own final conclusion, in
        canonical order -- the "intermediate conclusions" the
        milestone's explanation-tree requirement names explicitly. The
        tree's own "final conclusion" is simply `self.fact`."""
        seen: dict[Fact, None] = {}
        _collect_intermediate_conclusions(self, seen, is_root=True)
        return tuple(sorted(seen, key=fact_sort_key))


def _collect_originating_facts(
    explanation: Explanation, seen: dict[Fact, None]
) -> None:
    if explanation.is_originating():
        seen.setdefault(explanation.fact, None)
        return
    for premise in explanation.premises:
        _collect_originating_facts(premise, seen)


def _collect_rules_fired(explanation: Explanation, seen: dict[Rule, None]) -> None:
    if explanation.rule is not None:
        seen.setdefault(explanation.rule, None)
    for premise in explanation.premises:
        _collect_rules_fired(premise, seen)


def _collect_intermediate_conclusions(
    explanation: Explanation, seen: dict[Fact, None], *, is_root: bool
) -> None:
    if not explanation.is_originating() and not is_root:
        seen.setdefault(explanation.fact, None)
    for premise in explanation.premises:
        _collect_intermediate_conclusions(premise, seen, is_root=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class InferenceResult:
    """`docs/78` §10. The full result of one inference run (a
    forward-chaining pass over a whole `KnowledgeBase`, or a backward-
    chained query answer): every fact established, each paired with its
    own `Explanation`. `explanations` is a tuple of pairs, not a
    `Mapping` -- keeps this type trivially value-equal and hashable
    like everything else in this package, at the cost of `O(n)`
    lookup via `explanation_for`, which is acceptable at this
    package's scale (a `Mapping` field would also block the automatic
    `__hash__`/`__eq__` frozen dataclasses otherwise get for free)."""

    facts: frozenset[Fact]
    explanations: tuple[tuple[Fact, Explanation], ...]

    def explanation_for(self, fact: Fact) -> Explanation | None:
        for known_fact, explanation in self.explanations:
            if known_fact == fact:
                return explanation
        return None

    def sorted_facts(self) -> tuple[Fact, ...]:
        """`docs/78` §10. `facts` in canonical (`fact_sort_key`) order
        -- `facts` itself makes no ordering promise (it is a
        `frozenset`)."""
        return tuple(sorted(self.facts, key=fact_sort_key))
