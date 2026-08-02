"""`KnowledgeBase` (`docs/78` §8, ADR-0062) -- the immutable fact/rule
store reasoning runs against, plus the `KnowledgeSource` Protocol that
lets `matching.py`/`forward_chaining.py`/`backward_chaining.py` depend
on an abstract accessor shape rather than this concrete type ("concrete
storage must remain replaceable" -- the milestone's own words).
`KnowledgeSource` lives here, not in a separate `protocols.py`, the
same layering choice `aurum_core.domain_models` made for
`DomainModelProvider` (Milestone 59) to avoid a module that exists only
to be imported by everything else and imports nothing back.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from aurum_core.symbolic_reasoning.relations import Fact, fact_sort_key
from aurum_core.symbolic_reasoning.rules import Rule, rule_sort_key


class DuplicateRuleNameError(ValueError):
    """Raised when two rules in the same `KnowledgeBase` share a
    `name` -- rule names must be unique so explanation rendering and
    `rule_sort_key` ordering are unambiguous."""


class KnowledgeSource(Protocol):
    """`docs/78` §8. What a reasoning algorithm is allowed to depend
    on: a fixed set of facts and a canonically-ordered sequence of
    rules. `KnowledgeBase` below is the only implementation today, but
    nothing in `matching.py`/`forward_chaining.py`/`backward_chaining.py`
    is permitted to import `KnowledgeBase` by name -- only this
    Protocol."""

    def facts(self) -> frozenset[Fact]:
        """Every fact currently known, unordered (a `frozenset` --
        callers needing a canonical order use `sorted_facts`)."""

    def rules(self) -> tuple[Rule, ...]:
        """Every rule currently known, already in canonical
        (`rule_sort_key`) order."""


@dataclass(frozen=True, slots=True, kw_only=True)
class KnowledgeBase:
    """The concrete, immutable `KnowledgeSource`. Never mutated in
    place -- `with_fact`/`with_facts`/`with_rule` each return a new
    `KnowledgeBase`, leaving `self` untouched. Facts collapse
    automatically on duplicate insertion (`frozenset` membership, not
    count) -- adding the same `Fact` twice is a no-op, not an error."""

    _facts: frozenset[Fact]
    _rules: tuple[Rule, ...]

    def facts(self) -> frozenset[Fact]:
        return self._facts

    def rules(self) -> tuple[Rule, ...]:
        return self._rules

    def sorted_facts(self) -> tuple[Fact, ...]:
        """`docs/78` §8. Facts in canonical (`fact_sort_key`) order --
        the deterministic iteration order forward chaining and
        explanation rendering use; `facts()` itself makes no ordering
        promise (it is a `frozenset`)."""
        return tuple(sorted(self._facts, key=fact_sort_key))

    def has_fact(self, fact: Fact) -> bool:
        return fact in self._facts

    def with_fact(self, fact: Fact) -> "KnowledgeBase":
        """`docs/78` §8. A new `KnowledgeBase` with `fact` added --
        `self` is untouched."""
        return KnowledgeBase(_facts=self._facts | {fact}, _rules=self._rules)

    def with_facts(self, facts: Iterable[Fact]) -> "KnowledgeBase":
        """`docs/78` §8. A new `KnowledgeBase` with every fact in
        `facts` added -- `self` is untouched."""
        return KnowledgeBase(_facts=self._facts | frozenset(facts), _rules=self._rules)

    def with_rule(self, rule: Rule) -> "KnowledgeBase":
        """`docs/78` §8. A new `KnowledgeBase` with `rule` added,
        re-sorted into canonical order -- raises `DuplicateRuleNameError`
        if a rule with the same name already exists. `self` is
        untouched."""
        if any(existing.name == rule.name for existing in self._rules):
            raise DuplicateRuleNameError(
                f"a rule named {rule.name!r} already exists in this KnowledgeBase"
            )
        return KnowledgeBase(
            _facts=self._facts,
            _rules=tuple(sorted((*self._rules, rule), key=rule_sort_key)),
        )


def build_knowledge_base(
    facts: Iterable[Fact] = (), rules: Iterable[Rule] = ()
) -> KnowledgeBase:
    """`docs/78` §8. The one constructor every caller should use --
    validates rule-name uniqueness and establishes canonical rule order
    in one step."""
    rule_tuple = tuple(rules)
    seen_names: set[str] = set()
    for rule in rule_tuple:
        if rule.name in seen_names:
            raise DuplicateRuleNameError(
                f"a rule named {rule.name!r} already exists in this KnowledgeBase"
            )
        seen_names.add(rule.name)
    return KnowledgeBase(
        _facts=frozenset(facts),
        _rules=tuple(sorted(rule_tuple, key=rule_sort_key)),
    )
