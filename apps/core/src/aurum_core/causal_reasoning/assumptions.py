"""`Assumption` (`docs/80` §5, ADR-0064) -- a structural precondition a
`CausalRelation`/`Intervention`/`Counterfactual` may declare reliance
on. Purely descriptive: this package never evaluates whether an
assumption is *true* -- no probability, no statistical estimation, no
Bayesian inference. It only tracks which assumptions a piece of causal
reasoning declares ("assumption tracking," the milestone's own words)
and validates that every declared assumption id actually resolves to a
known `Assumption` ("assumption validation") -- a structural
consistency check, not an evaluation of truth.
"""

from dataclasses import dataclass


class InvalidAssumptionError(ValueError):
    """Raised when a caller-supplied `Assumption` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Assumption:
    """One declared precondition. `description` is an open string --
    never a closed vocabulary, never a truth value."""

    id: str
    description: str

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise InvalidAssumptionError("Assumption id must not be empty")
        if not self.description.strip():
            raise InvalidAssumptionError(
                f"Assumption {self.id!r} description must not be empty"
            )


def assumption_sort_key(assumption: Assumption) -> str:
    """`docs/80` §5. The canonical order `Assumption` sequences are
    iterated in -- `id`, the one field guaranteed unique within a
    `CausalModel`'s own assumption registry."""
    return assumption.id


def build_assumption(*, id: str, description: str) -> Assumption:
    """`docs/80` §5. The one constructor every caller should use."""
    return Assumption(id=id, description=description)
