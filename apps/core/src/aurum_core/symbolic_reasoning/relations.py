"""`Relation` (`docs/78` §5, ADR-0062) -- a `Predicate` applied to a
tuple of `Term`s, the shape a rule body/head or a query goal takes.
`Fact` is the special case of a `Relation` that is fully ground (every
term an `Entity`, no `Variable`) -- what a `KnowledgeBase` actually
stores and what forward chaining derives.
"""

from dataclasses import dataclass

from aurum_core.symbolic_reasoning.terms import (
    Predicate,
    Term,
    Variable,
    is_ground,
    term_sort_key,
)


class InvalidRelationError(ValueError):
    """Raised when a caller-supplied `Relation`/`Fact` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Relation:
    """One predicate application. **No `order=True`** -- `terms` is a
    `tuple[Term, ...]`, and comparing a bare `Entity` against a bare
    `Variable` at the same tuple position raises `TypeError` (see
    `terms.term_sort_key`'s own docstring); use `relation_sort_key`
    below wherever a `Relation`/`Fact` sequence needs sorting."""

    predicate: Predicate
    terms: tuple[Term, ...]

    def __post_init__(self) -> None:
        if len(self.terms) != self.predicate.arity:
            raise InvalidRelationError(
                f"predicate {self.predicate.name!r} has arity "
                f"{self.predicate.arity}, but {len(self.terms)} term(s) "
                "were supplied"
            )


def relation_sort_key(
    relation: Relation,
) -> tuple[str, int, tuple[tuple[int, str], ...]]:
    """`docs/78` §5. A canonical, always-comparable sort key -- by
    `(predicate.name, predicate.arity, term keys)`, each term key from
    `terms.term_sort_key`, never raw tuple comparison of `terms`
    itself."""
    return (
        relation.predicate.name,
        relation.predicate.arity,
        tuple(term_sort_key(t) for t in relation.terms),
    )


def build_relation(predicate: Predicate, *terms: Term) -> Relation:
    """`docs/78` §5. The one constructor every caller should use --
    validates arity in one step."""
    return Relation(predicate=predicate, terms=terms)


def relation_variables(relation: Relation) -> tuple[Variable, ...]:
    """`docs/78` §5. Every distinct `Variable` a relation mentions, in
    first-occurrence order -- used by rule/query validation to check
    that a rule's head introduces no variable its body never bound."""
    seen: dict[Variable, None] = {}
    for term in relation.terms:
        if isinstance(term, Variable):
            seen.setdefault(term, None)
    return tuple(seen)


@dataclass(frozen=True, slots=True, kw_only=True)
class Fact:
    """One ground `Relation`. **No `order=True`**, the identical reason
    `Relation` has none -- use `fact_sort_key` wherever a `Fact`
    sequence needs sorting."""

    relation: Relation

    def __post_init__(self) -> None:
        if not all(is_ground(term) for term in self.relation.terms):
            raise InvalidRelationError(
                f"Fact must be fully ground; relation "
                f"{self.relation.predicate.name!r} has an unbound Variable term"
            )


def fact_sort_key(fact: Fact) -> tuple[str, int, tuple[tuple[int, str], ...]]:
    """`docs/78` §5. `relation_sort_key` applied to `fact.relation` --
    `Fact` carries no field of its own that isn't already in `relation`."""
    return relation_sort_key(fact.relation)


def build_fact(relation: Relation) -> Fact:
    """`docs/78` §5. The one constructor every caller should use --
    raises `InvalidRelationError` for a relation that still contains a
    `Variable`, rather than silently accepting a non-fact."""
    return Fact(relation=relation)
