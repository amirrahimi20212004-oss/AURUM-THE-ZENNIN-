"""`RecoveryPolicy`/`next_recovery_step` (`docs/81` §9, "Recovery
Engine") -- a deterministic recovery ladder: Attempt 1 -> Alternative
strategy -> Attempt 2 -> Fallback provider -> Escalate. "Maximum
retries must be configurable. No infinite loops." `next_recovery_step`
is a pure function of "how many recovery attempts so far" -- never a
`while True`, so termination is structural, not merely observed.
"""

from dataclasses import dataclass
from typing import Literal

RecoveryStepKind = Literal[
    "retry", "alternative_strategy", "fallback_provider", "escalate"
]


class InvalidRecoveryPolicyError(ValueError):
    """Raised when a caller-supplied `RecoveryPolicy` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class RecoveryPolicy:
    """`docs/81` §9. `max_attempts` bounds the *whole* ladder (retry +
    alternative-strategy + fallback-provider attempts combined), not
    just plain retries -- once exhausted, `next_recovery_step` always
    returns `"escalate"`, the structural "no infinite loops"
    guarantee."""

    max_attempts: int

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise InvalidRecoveryPolicyError(
                f"RecoveryPolicy.max_attempts must be >= 1, got {self.max_attempts}"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class RecoveryStep:
    kind: RecoveryStepKind
    attempt_number: int


_LADDER: tuple[RecoveryStepKind, ...] = (
    "retry",
    "alternative_strategy",
    "retry",
    "fallback_provider",
)
"""`docs/81` §9's own named ladder, literally: Attempt 1 (`retry`) ->
Alternative strategy -> Attempt 2 (`retry`) -> Fallback provider ->
Escalate (the implicit step once every prior one is exhausted, or once
`RecoveryPolicy.max_attempts` is reached, whichever comes first)."""


def next_recovery_step(*, attempts_so_far: int, policy: RecoveryPolicy) -> RecoveryStep:
    """`docs/81` §9. The one, pure, deterministic function this engine
    is -- given how many recovery attempts have already been made for
    the current failure, returns the next step. Once `attempts_so_far
    >= policy.max_attempts` or the ladder itself is exhausted, always
    returns `escalate`."""
    if attempts_so_far < 0:
        raise InvalidRecoveryPolicyError(
            f"attempts_so_far must be >= 0, got {attempts_so_far}"
        )
    if attempts_so_far >= policy.max_attempts or attempts_so_far >= len(_LADDER):
        return RecoveryStep(kind="escalate", attempt_number=attempts_so_far + 1)
    return RecoveryStep(
        kind=_LADDER[attempts_so_far], attempt_number=attempts_so_far + 1
    )
