"""The atomic vocabulary of this engine (`docs/78` §4, ADR-0062):
`Entity` (a ground constant), `Variable` (an unbound placeholder), and
`Predicate` (a named, fixed-arity relation schema). `Term` is the union
either can be -- what a `Relation`'s own arguments are drawn from.

**Deliberately atomic, never compound.** This is a Datalog-shaped
engine, not full first-order Prolog: there are no function symbols and
no nested terms, so a term is always either a ground `Entity` or a
`Variable` -- never `f(g(X))`. This is a disclosed scope decision
(ADR-0062 Context), not an oversight: it is exactly what keeps the
entity universe finite and forward chaining's termination guarantee
structural rather than merely empirical.

Every type here is domain-agnostic by construction: `Entity.name` and
`Predicate.name` are open strings, never a closed vocabulary -- this
package must reason over facts from *any* domain, and knows the
meaning of none of them.
"""

from dataclasses import dataclass

_MIN_ARITY = 1


class InvalidTermError(ValueError):
    """Raised when a caller-supplied `Entity`/`Variable`/`Predicate` is
    internally inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Entity:
    """A ground constant -- a named individual in the domain being
    reasoned over (`"socrates"`, `"france"`, `"invoice-4471"`). Two
    `Entity`s with the same name are the same entity (value equality),
    the same "content is identity" discipline every other type in this
    package follows."""

    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidTermError("Entity name must not be empty")


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Variable:
    """An unbound placeholder used in rule bodies/heads and queries
    (conventionally `"?X"`, but any non-empty string is accepted --
    the leading `?` is a caller convention, not enforced here)."""

    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidTermError("Variable name must not be empty")


Term = Entity | Variable
"""One argument position in a `Relation` -- either a ground constant or
an unbound placeholder to be resolved by unification."""


def is_ground(term: Term) -> bool:
    """`docs/78` §4. `True` for an `Entity`, `False` for a `Variable` --
    named for the standard logic-programming term ("ground" = contains
    no variables)."""
    return isinstance(term, Entity)


def term_sort_key(term: Term) -> tuple[int, str]:
    """`docs/78` §4. A canonical, always-comparable sort key for a
    `Term` -- **required**, not a convenience: `Entity` and `Variable`
    are two distinct dataclasses, so Python's own generated `<` on
    either only compares same-type pairs and returns `NotImplemented`
    across the two, which becomes a real `TypeError` the moment a
    caller ever sorts a bare, mixed-type sequence of terms directly
    (e.g. `sorted(relation.terms)`). Every module downstream that sorts
    anything containing `Term`s (`relations.py`, `rules.py`,
    `bindings.py`, ...) uses this key explicitly instead of relying on
    `Term`'s own comparison -- `Entity`s sort before `Variable`s, each
    group then by name."""
    return (0, term.name) if isinstance(term, Entity) else (1, term.name)


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Predicate:
    """A named, fixed-arity relation schema (`"parent"`/2,
    `"mortal"`/1) -- what a `Relation` applies to a tuple of `Term`s.
    `name` is an open string, `arity` the fixed number of arguments
    every `Relation`/`Fact` naming this predicate must supply."""

    name: str
    arity: int

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidTermError("Predicate name must not be empty")
        if self.arity < _MIN_ARITY:
            raise InvalidTermError(
                f"Predicate arity must be >= {_MIN_ARITY}, got {self.arity}"
            )
