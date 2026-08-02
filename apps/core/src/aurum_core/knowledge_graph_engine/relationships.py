"""`Relationship` (`docs/79` §7, ADR-0063) -- the named type of
connection an `Edge` carries, e.g. `"parent_of"`, `"causes"`,
`"part_of"`. Open vocabulary, domain-agnostic by construction -- this
package assigns no meaning to any particular name, the same "open
string, never a closed vocabulary" discipline `terms.Predicate.name`
established in `aurum_core.symbolic_reasoning` (Milestone 60). Unlike
`Predicate`, a `Relationship` carries no arity -- every `Edge` in this
package connects exactly two nodes (`source_id`, `target_id`), so
there is nothing for an arity to describe.
"""

from dataclasses import dataclass


class InvalidRelationshipError(ValueError):
    """Raised when a caller-supplied `Relationship` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Relationship:
    """The named type of connection between two nodes. Two
    `Relationship`s with the same `name` are the same relationship
    type (value equality)."""

    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidRelationshipError("Relationship name must not be empty")


def build_relationship(name: str) -> Relationship:
    """`docs/79` §7. The one constructor every caller should use."""
    return Relationship(name=name)
