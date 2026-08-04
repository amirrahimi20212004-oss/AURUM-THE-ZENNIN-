"""`StateOutcome` (`docs/81` §4/§5) -- the result one state handler
returns after running: whether it succeeded, the named outputs it
produced, the metrics it recorded, and (on failure) an error message.
This is the *only* channel a state's own real work communicates
through -- handlers never call each other and never mutate shared
state directly ("no state may directly call another," `docs/81` §5).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from aurum_core.decision_graph.context import JsonValue


class InvalidStateOutcomeError(ValueError):
    """Raised when a caller-supplied `StateOutcome` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class StateOutcome:
    """One state's own reported result. A successful outcome never
    carries an `error`; a failed outcome always does -- validated here
    so a caller can never construct an ambiguous outcome."""

    success: bool
    outputs: Mapping[str, JsonValue] = field(default_factory=dict)
    metrics: Mapping[str, JsonValue] = field(default_factory=dict)
    error: str | None = None

    def __post_init__(self) -> None:
        if self.success and self.error is not None:
            raise InvalidStateOutcomeError(
                "a successful StateOutcome must not carry an error"
            )
        if not self.success and not (self.error and self.error.strip()):
            raise InvalidStateOutcomeError(
                "a failed StateOutcome must carry a non-empty error"
            )


def build_success_outcome(
    *,
    outputs: Mapping[str, JsonValue] | None = None,
    metrics: Mapping[str, JsonValue] | None = None,
) -> StateOutcome:
    """`docs/81` §4. The one constructor for a successful outcome."""
    return StateOutcome(
        success=True,
        outputs=dict(outputs) if outputs is not None else {},
        metrics=dict(metrics) if metrics is not None else {},
    )


def build_failure_outcome(
    *,
    error: str,
    outputs: Mapping[str, JsonValue] | None = None,
    metrics: Mapping[str, JsonValue] | None = None,
) -> StateOutcome:
    """`docs/81` §4. The one constructor for a failed outcome."""
    return StateOutcome(
        success=False,
        error=error,
        outputs=dict(outputs) if outputs is not None else {},
        metrics=dict(metrics) if metrics is not None else {},
    )
