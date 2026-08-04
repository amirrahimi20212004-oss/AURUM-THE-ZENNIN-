"""`RecoveryPolicy`/`next_recovery_step` (`docs/81` §9, "Recovery
Engine", ADR-0065)."""

import pytest

from aurum_core.decision_graph.recovery import (
    InvalidRecoveryPolicyError,
    RecoveryPolicy,
    RecoveryStep,
    next_recovery_step,
)


def test_recovery_policy_accepts_positive_max_attempts() -> None:
    assert RecoveryPolicy(max_attempts=1).max_attempts == 1


def test_recovery_policy_rejects_zero() -> None:
    with pytest.raises(InvalidRecoveryPolicyError):
        RecoveryPolicy(max_attempts=0)


def test_recovery_policy_rejects_negative() -> None:
    with pytest.raises(InvalidRecoveryPolicyError):
        RecoveryPolicy(max_attempts=-1)


# --- the milestone's own named ladder: retry -> alternative strategy -> retry -> fallback ---


def test_first_attempt_is_retry() -> None:
    step = next_recovery_step(attempts_so_far=0, policy=RecoveryPolicy(max_attempts=10))
    assert step.kind == "retry"
    assert step.attempt_number == 1


def test_second_attempt_is_alternative_strategy() -> None:
    step = next_recovery_step(attempts_so_far=1, policy=RecoveryPolicy(max_attempts=10))
    assert step.kind == "alternative_strategy"
    assert step.attempt_number == 2


def test_third_attempt_is_retry_again() -> None:
    step = next_recovery_step(attempts_so_far=2, policy=RecoveryPolicy(max_attempts=10))
    assert step.kind == "retry"
    assert step.attempt_number == 3


def test_fourth_attempt_is_fallback_provider() -> None:
    step = next_recovery_step(attempts_so_far=3, policy=RecoveryPolicy(max_attempts=10))
    assert step.kind == "fallback_provider"
    assert step.attempt_number == 4


def test_fifth_attempt_escalates_ladder_exhausted() -> None:
    step = next_recovery_step(attempts_so_far=4, policy=RecoveryPolicy(max_attempts=10))
    assert step.kind == "escalate"
    assert step.attempt_number == 5


# --- max_attempts bounds the whole ladder, no infinite loops --------------------------------


def test_max_attempts_of_one_allows_exactly_one_real_attempt() -> None:
    policy = RecoveryPolicy(max_attempts=1)
    first = next_recovery_step(attempts_so_far=0, policy=policy)
    second = next_recovery_step(attempts_so_far=1, policy=policy)
    assert first.kind != "escalate"
    assert second.kind == "escalate"


def test_max_attempts_of_two_allows_exactly_two_real_attempts() -> None:
    policy = RecoveryPolicy(max_attempts=2)
    first = next_recovery_step(attempts_so_far=0, policy=policy)
    second = next_recovery_step(attempts_so_far=1, policy=policy)
    third = next_recovery_step(attempts_so_far=2, policy=policy)
    assert first.kind != "escalate"
    assert second.kind != "escalate"
    assert third.kind == "escalate"


def test_recovery_always_terminates_regardless_of_how_high_attempts_so_far_climbs() -> (
    None
):
    """The structural "no infinite loops" guarantee -- calling this
    with an arbitrarily large `attempts_so_far` always terminates in
    `escalate`, never loops."""
    step = next_recovery_step(
        attempts_so_far=1_000_000, policy=RecoveryPolicy(max_attempts=3)
    )
    assert step.kind == "escalate"


def test_recovery_step_is_a_pure_function_of_its_inputs() -> None:
    policy = RecoveryPolicy(max_attempts=5)
    assert next_recovery_step(attempts_so_far=2, policy=policy) == next_recovery_step(
        attempts_so_far=2, policy=policy
    )


def test_negative_attempts_so_far_is_rejected() -> None:
    with pytest.raises(InvalidRecoveryPolicyError):
        next_recovery_step(attempts_so_far=-1, policy=RecoveryPolicy(max_attempts=3))


# --- immutability ------------------------------------------------------------------------


def test_recovery_policy_is_frozen() -> None:
    policy = RecoveryPolicy(max_attempts=1)
    with pytest.raises(AttributeError):
        policy.max_attempts = 2  # type: ignore[misc]


def test_recovery_step_is_a_recovery_step_instance() -> None:
    step = next_recovery_step(attempts_so_far=0, policy=RecoveryPolicy(max_attempts=1))
    assert isinstance(step, RecoveryStep)
