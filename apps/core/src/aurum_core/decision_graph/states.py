"""`StateDefinition`/`StateHandler` (`docs/81` §5) -- every state in
this package's graphs must expose name/description/inputs/outputs/
success criteria/failure criteria/retry policy/timeout (the milestone's
own required fields, `execution_metrics` tracked separately as part of
the recorded `ExecutionTrace`, never declared metadata) as
`StateDefinition`, and supplies its own real work via a `StateHandler`
-- a pluggable `Protocol`, dependency-injected via `registry.
NodeRegistry`, never hardcoded and never given a reference to another
handler or to the engine itself ("no state may directly call another;
all transitions must be controlled by the graph," `docs/81` §5).
"""

from dataclasses import dataclass
from typing import Protocol

from aurum_core.decision_graph.context import ExecutionContext
from aurum_core.decision_graph.outcomes import StateOutcome


class InvalidStateDefinitionError(ValueError):
    """Raised when a caller-supplied `StateDefinition`/`RetryPolicy`/
    `Timeout` is internally inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class RetryPolicy:
    """`docs/81` §5. `max_attempts` includes the first, non-retry
    attempt -- `max_attempts=1` means "never retry.\" """

    max_attempts: int

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise InvalidStateDefinitionError(
                f"RetryPolicy.max_attempts must be >= 1, got {self.max_attempts}"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class Timeout:
    """`docs/81` §5. Wall-clock seconds one attempt is allowed --
    enforcement lives in `engine.py`; this is purely the declared
    budget every state must expose."""

    seconds: float

    def __post_init__(self) -> None:
        if self.seconds <= 0:
            raise InvalidStateDefinitionError(
                f"Timeout.seconds must be > 0, got {self.seconds}"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class StateDefinition:
    """`docs/81` §5. The full, milestone-required metadata contract
    every state exposes. **No `order=True`** -- `retry_policy`/
    `timeout` are nested dataclasses with no `<` of their own; use
    `state_definition_sort_key` wherever a sequence needs sorting, the
    same discipline every milestone since M60 has followed for a
    non-trivially-orderable field.

    `inputs`/`outputs` are field names the state reads/writes on the
    shared `ExecutionContext` -- documentation and a validation seam
    (`engine.py` checks every declared input is present before
    invoking the handler), never enforced against a typed schema (this
    package is domain-agnostic; a value's own shape is the concern of
    whichever real state plugs in)."""

    name: str
    description: str
    success_criteria: str
    failure_criteria: str
    retry_policy: RetryPolicy
    timeout: Timeout
    inputs: tuple[str, ...] = ()
    outputs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidStateDefinitionError("StateDefinition name must not be empty")
        if not self.description.strip():
            raise InvalidStateDefinitionError(
                f"StateDefinition {self.name!r} description must not be empty"
            )
        if not self.success_criteria.strip():
            raise InvalidStateDefinitionError(
                f"StateDefinition {self.name!r} success_criteria must not be empty"
            )
        if not self.failure_criteria.strip():
            raise InvalidStateDefinitionError(
                f"StateDefinition {self.name!r} failure_criteria must not be empty"
            )


def state_definition_sort_key(state: StateDefinition) -> str:
    """`docs/81` §5. The canonical order `StateDefinition` sequences
    are iterated in -- `name`, the one field guaranteed unique within
    an `ExecutionPlan`."""
    return state.name


def build_state_definition(
    *,
    name: str,
    description: str,
    success_criteria: str,
    failure_criteria: str,
    retry_policy: RetryPolicy,
    timeout: Timeout,
    inputs: tuple[str, ...] = (),
    outputs: tuple[str, ...] = (),
) -> StateDefinition:
    """`docs/81` §5. The one constructor every caller should use."""
    return StateDefinition(
        name=name,
        description=description,
        success_criteria=success_criteria,
        failure_criteria=failure_criteria,
        retry_policy=retry_policy,
        timeout=timeout,
        inputs=inputs,
        outputs=outputs,
    )


class StateHandler(Protocol):
    """`docs/81` §5/§11. The one interface real state work plugs into
    -- callable, receiving the current `ExecutionContext`, returning a
    `StateOutcome`. Never given a reference to another handler, the
    engine, or the registry -- "no state may directly call another" is
    true by construction, not merely by convention."""

    def __call__(self, context: ExecutionContext) -> StateOutcome: ...
