"""`ReasoningContext` (`docs/80` §17, ADR-0064) -- the scope one
reasoning operation runs under: which assumptions are currently
considered active. Threaded explicitly wherever it matters (e.g.
`validation.validate_assumptions` takes an `active_assumption_ids`
tuple directly) -- never read from a hidden global, so every result
stays reproducible from its own arguments alone.
"""

from dataclasses import dataclass


class InvalidReasoningContextError(ValueError):
    """Raised when a caller-supplied `ReasoningContext` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ReasoningContext:
    """One named scope: `active_assumption_ids` is the subset of a
    `CausalModel`'s own assumption registry this context currently
    treats as in force."""

    id: str
    description: str
    active_assumption_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise InvalidReasoningContextError("ReasoningContext id must not be empty")
        if not self.description.strip():
            raise InvalidReasoningContextError(
                f"ReasoningContext {self.id!r} description must not be empty"
            )


def reasoning_context_sort_key(context: ReasoningContext) -> str:
    """`docs/80` §17. The canonical order `ReasoningContext` sequences
    are iterated in."""
    return context.id


def build_reasoning_context(
    *, id: str, description: str, active_assumption_ids: tuple[str, ...] = ()
) -> ReasoningContext:
    """`docs/80` §17. The one constructor every caller should use."""
    return ReasoningContext(
        id=id, description=description, active_assumption_ids=active_assumption_ids
    )


def with_active_assumption(
    context: ReasoningContext, assumption_id: str
) -> ReasoningContext:
    """Returns a new `ReasoningContext` with `assumption_id` added to
    `active_assumption_ids`, or `context` itself unchanged if it was
    already present."""
    if assumption_id in context.active_assumption_ids:
        return context
    return ReasoningContext(
        id=context.id,
        description=context.description,
        active_assumption_ids=(*context.active_assumption_ids, assumption_id),
    )


def without_active_assumption(
    context: ReasoningContext, assumption_id: str
) -> ReasoningContext:
    """Returns a new `ReasoningContext` with `assumption_id` removed
    from `active_assumption_ids` -- the structural counterpart of "if
    assumption A changed" (the milestone's own counterfactual example)
    at the context level, rather than the model level."""
    remaining = tuple(a for a in context.active_assumption_ids if a != assumption_id)
    return ReasoningContext(
        id=context.id, description=context.description, active_assumption_ids=remaining
    )
