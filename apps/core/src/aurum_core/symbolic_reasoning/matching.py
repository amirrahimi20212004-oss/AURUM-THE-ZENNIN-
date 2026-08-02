"""Pattern matching (`docs/78` §9, ADR-0062) -- unifying one `Relation`
pattern (a rule body relation or a query goal, may contain `Variable`s)
against a `Fact`, and against every candidate fact in a collection.

**Never iterate a `frozenset[Fact]` directly for anything
order-sensitive.** Python salts string hashing per process by default
(PEP 456) unless `PYTHONHASHSEED` is fixed, so a bare `for fact in
some_frozenset` can visit facts in a different order on two separate
runs of the very same program, over the very same facts. That is
invisible for the *result* of forward/backward chaining (the derived
fact set is a mathematical fixed point, independent of visitation
order) but fatal for the *explanation trace* -- "identical inputs must
always produce identical outputs" (the milestone's own words) includes
the explanation text, not just the final answer. Every function below
sorts via `relations.fact_sort_key` before iterating.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from aurum_core.symbolic_reasoning.bindings import Binding, unify
from aurum_core.symbolic_reasoning.relations import Fact, Relation, fact_sort_key


@dataclass(frozen=True, slots=True, kw_only=True)
class Match:
    """`docs/78` §9. One successful pairing of a `pattern` relation
    against a `fact` -- `binding` is the (possibly-extended) `Binding`
    produced by unifying every term position. The leaf-level evidence
    an `Explanation`'s "originating facts" are built from."""

    pattern: Relation
    fact: Fact
    binding: Binding


def match_relation(
    pattern: Relation, fact_relation: Relation, binding: Binding
) -> Binding | None:
    """`docs/78` §9. Unifies `pattern` against `fact_relation` term by
    term under `binding`, short-circuiting the moment any term pair
    fails to unify. A predicate mismatch fails immediately without
    attempting unification -- two relations naming different predicates
    can never match regardless of their terms. Predicate equality
    already guarantees equal arity (`Relation.__post_init__`), so the
    per-term walk below can never run out of terms on one side; `zip`
    is still `strict=True` as a defensive invariant check, not because
    it is expected to ever fire."""
    if pattern.predicate != fact_relation.predicate:
        return None
    current = binding
    for pattern_term, fact_term in zip(pattern.terms, fact_relation.terms, strict=True):
        result = unify(pattern_term, fact_term, current)
        if result is None:
            return None
        current = result
    return current


def match_fact(pattern: Relation, fact: Fact, binding: Binding) -> Match | None:
    """`docs/78` §9. `match_relation` against a specific `Fact`,
    wrapped as a `Match` on success."""
    result = match_relation(pattern, fact.relation, binding)
    if result is None:
        return None
    return Match(pattern=pattern, fact=fact, binding=result)


def match_all(
    pattern: Relation, facts: Iterable[Fact], binding: Binding
) -> tuple[Match, ...]:
    """`docs/78` §9. Every `Match` obtained by unifying `pattern`
    against each fact in `facts`, in canonical (`fact_sort_key`) order
    -- the deterministic enumeration every caller needing "all the ways
    this pattern currently holds" uses, rather than filtering
    `facts` inline."""
    matches: list[Match] = []
    for fact in sorted(facts, key=fact_sort_key):
        match = match_fact(pattern, fact, binding)
        if match is not None:
            matches.append(match)
    return tuple(matches)


def match_body(
    body: tuple[Relation, ...], facts: Iterable[Fact], binding: Binding
) -> tuple[tuple[Match, ...], ...]:
    """`docs/78` §9. Every complete way to satisfy the whole
    conjunction `body` against `facts`, each result a `tuple[Match,
    ...]` with exactly one `Match` per relation in `body`, in `body`
    order. Enumerated as nested canonical loops -- the first relation's
    `match_all` outer, each subsequent relation's `match_all` (under
    the binding accumulated so far) inner -- so the overall order is
    itself canonical and reproducible, the same "conjunctive join"
    every rule body and multi-goal `Query` needs. `body=()` yields
    exactly one empty-tuple result (the trivial, already-satisfied
    conjunction), which is what lets this recurse to a base case."""
    if not body:
        return ((),)
    first, *rest = body
    results: list[tuple[Match, ...]] = []
    for match in match_all(first, facts, binding):
        for rest_matches in match_body(tuple(rest), facts, match.binding):
            results.append((match, *rest_matches))
    return tuple(results)
