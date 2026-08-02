"""`Binding` and unification (`docs/78` §6, ADR-0062) -- the
substitution a `Variable` resolves to, and the deterministic algorithm
that builds one up by matching two `Term`s.

**A `Binding` maps `Variable -> Term`, not `Variable -> Entity`.**
Matching a rule/query pattern against a *fact* only ever binds a
variable to a ground `Entity` (every `Fact` term is ground by
construction). But matching a goal against a *rule's head* during
backward chaining can bind one variable to another -- both sides may
still be unresolved at that point. `resolve` follows a binding chain
until it reaches either a ground `Entity` or a still-unbound
`Variable`; nothing here ever requires an occurs-check, because this
engine has no compound terms (`terms.py`'s own scope note) -- a
variable can never unify with a structure containing itself.
"""

from dataclasses import dataclass

from aurum_core.symbolic_reasoning.terms import Entity, Term, Variable


@dataclass(frozen=True, slots=True, kw_only=True)
class Binding:
    """An immutable substitution. `entries` is an ordered tuple of
    `(Variable, Term)` pairs -- insertion order, not sorted, since a
    `Binding`'s own construction order is itself part of what makes two
    separately-built bindings for the same logical substitution
    compare unequal only when they genuinely differ (two bindings with
    the same pairs in a different order are *not* required to compare
    equal by this type; callers needing that compare via
    `resolved_pairs`, sorted, instead)."""

    entries: tuple[tuple[Variable, Term], ...] = ()

    def get(self, variable: Variable) -> Term | None:
        """`docs/78` §6. The term this variable is directly bound to --
        may itself be another `Variable`; callers wanting the fully
        chased value use `resolve`, not this."""
        for bound_variable, term in reversed(self.entries):
            if bound_variable == variable:
                return term
        return None

    def extend(self, variable: Variable, term: Term) -> "Binding":
        """`docs/78` §6. A new `Binding` with one additional pair --
        never mutates `self`."""
        return Binding(entries=(*self.entries, (variable, term)))


EMPTY_BINDING = Binding()
"""The starting point for every unification -- no variables bound."""


def resolve(binding: Binding, term: Term) -> Term:
    """`docs/78` §6. Follows `term`'s own binding chain until reaching
    either a ground `Entity` or a `Variable` with no binding of its
    own. A local `set` tracks visited variables purely as a defensive
    cycle guard (`unify` itself never creates a binding cycle, since a
    variable is never bound to a term containing itself in a
    compound-term-free engine) -- membership testing only, never
    iterated, so this does not touch the platform's own "no direct set
    iteration" determinism rule."""
    visited: set[Variable] = set()
    current = term
    while isinstance(current, Variable):
        if current in visited:
            return current
        visited.add(current)
        next_term = binding.get(current)
        if next_term is None:
            return current
        current = next_term
    return current


def unify(term1: Term, term2: Term, binding: Binding) -> Binding | None:
    """`docs/78` §6. The one unification algorithm this engine has.
    Resolves both terms first, then: two equal ground `Entity`s unify
    trivially; two different ground `Entity`s never unify (`None`); an
    unresolved `Variable` against anything else extends the binding;
    the same unresolved `Variable` against itself unifies trivially
    without adding a new entry."""
    resolved1 = resolve(binding, term1)
    resolved2 = resolve(binding, term2)
    if isinstance(resolved1, Variable) and isinstance(resolved2, Variable):
        if resolved1 == resolved2:
            return binding
        return binding.extend(resolved1, resolved2)
    if isinstance(resolved1, Variable):
        return binding.extend(resolved1, resolved2)
    if isinstance(resolved2, Variable):
        return binding.extend(resolved2, resolved1)
    return binding if resolved1 == resolved2 else None


def substitute(term: Term, binding: Binding) -> Term:
    """`docs/78` §6. `resolve`, named for its use at the call site that
    turns a rule head or query pattern into a (hopefully ground) result
    -- an alias, not a different algorithm."""
    return resolve(binding, term)


class UnboundVariableError(ValueError):
    """Raised by `ground_entity` when a term resolves to a `Variable`
    still unbound -- the caller expected a fully ground result and did
    not get one."""


def ground_entity(term: Term, binding: Binding) -> Entity:
    """`docs/78` §6. Resolves `term` and requires the result to be a
    ground `Entity` -- raises `UnboundVariableError` otherwise. Used
    wherever a result *must* be ground (building a derived `Fact` from
    a successfully-unified rule head)."""
    resolved = resolve(binding, term)
    if isinstance(resolved, Variable):
        raise UnboundVariableError(
            f"variable {resolved.name!r} is still unbound after resolution"
        )
    return resolved
