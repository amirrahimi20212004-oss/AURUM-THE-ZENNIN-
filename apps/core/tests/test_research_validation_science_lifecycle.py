"""`research.validation_science.lifecycle` tests -- pure, no database."""

import pytest

from aurum_core.research.validation_science.lifecycle import (
    ALL_VALIDATION_EVENT_KINDS,
    ALL_VALIDATION_OUTCOMES,
    ALL_VALIDATION_STATUSES,
    ValidationLifecycleError,
    assert_legal_validation_transition,
    is_valid_validation_status,
    resolve_validation_status,
)

_ALL_PAIRS = [
    (current, target)
    for current in ALL_VALIDATION_STATUSES
    for target in ALL_VALIDATION_STATUSES
]

_LEGAL_PAIRS = [
    ("draft", "evaluated"),
    ("draft", "archived"),
    ("evaluated", "validated"),
    ("evaluated", "conditionally_validated"),
    ("evaluated", "rejected"),
    ("evaluated", "superseded"),
    ("evaluated", "archived"),
    ("validated", "expired"),
    ("validated", "superseded"),
    ("validated", "archived"),
    ("conditionally_validated", "expired"),
    ("conditionally_validated", "superseded"),
    ("conditionally_validated", "archived"),
    ("rejected", "archived"),
    ("expired", "archived"),
    ("superseded", "archived"),
]


def test_all_eight_validation_statuses_registered() -> None:
    assert {
        "draft",
        "evaluated",
        "validated",
        "conditionally_validated",
        "rejected",
        "expired",
        "superseded",
        "archived",
    } == ALL_VALIDATION_STATUSES


def test_all_eight_validation_event_kinds_registered() -> None:
    assert {
        "ValidationCreated",
        "ValidationCompleted",
        "ValidationPassed",
        "ValidationConditionallyPassed",
        "ValidationRejected",
        "ValidationExpired",
        "ValidationSuperseded",
        "ValidationArchived",
    } == ALL_VALIDATION_EVENT_KINDS


def test_all_three_validation_outcomes_registered() -> None:
    assert {
        "validated",
        "conditionally_validated",
        "rejected",
    } == ALL_VALIDATION_OUTCOMES


def test_expired_is_not_a_validation_outcome() -> None:
    assert "expired" not in ALL_VALIDATION_OUTCOMES


def test_is_valid_validation_status_true_for_known_status() -> None:
    for status in ALL_VALIDATION_STATUSES:
        assert is_valid_validation_status(status) is True


def test_is_valid_validation_status_false_for_unknown_status() -> None:
    assert is_valid_validation_status("not_a_status") is False


@pytest.mark.parametrize("current,target", _LEGAL_PAIRS)
def test_legal_validation_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_validation_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "current,target",
    [pair for pair in _ALL_PAIRS if pair not in _LEGAL_PAIRS],
)
def test_illegal_validation_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition(current, target)  # type: ignore[arg-type]


def test_validation_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("archived", "draft")


def test_validation_archived_reachable_from_every_non_terminal_status() -> None:
    for status in (
        "draft",
        "evaluated",
        "validated",
        "conditionally_validated",
        "rejected",
        "expired",
        "superseded",
    ):
        assert_legal_validation_transition(status, "archived")


def test_evaluated_forks_three_ways() -> None:
    assert_legal_validation_transition("evaluated", "validated")
    assert_legal_validation_transition("evaluated", "conditionally_validated")
    assert_legal_validation_transition("evaluated", "rejected")


def test_evaluated_can_skip_directly_to_superseded() -> None:
    assert_legal_validation_transition("evaluated", "superseded")


def test_validated_can_expire() -> None:
    assert_legal_validation_transition("validated", "expired")


def test_conditionally_validated_can_expire() -> None:
    assert_legal_validation_transition("conditionally_validated", "expired")


def test_rejected_cannot_expire() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("rejected", "expired")


def test_rejected_cannot_be_superseded() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("rejected", "superseded")


def test_rejected_legal_next_state_is_only_archived() -> None:
    assert_legal_validation_transition("rejected", "archived")


def test_expired_legal_next_state_is_only_archived() -> None:
    assert_legal_validation_transition("expired", "archived")


def test_expired_cannot_revert_to_validated() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("expired", "validated")


def test_validated_cannot_revert_to_evaluated() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("validated", "evaluated")


def test_conditionally_validated_cannot_revert_to_evaluated() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("conditionally_validated", "evaluated")


def test_rejected_cannot_revert_to_evaluated() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("rejected", "evaluated")


def test_draft_cannot_skip_directly_to_validated() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("draft", "validated")


def test_draft_cannot_skip_directly_to_conditionally_validated() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("draft", "conditionally_validated")


def test_draft_cannot_skip_directly_to_rejected() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("draft", "rejected")


def test_draft_cannot_skip_directly_to_expired() -> None:
    with pytest.raises(ValidationLifecycleError):
        assert_legal_validation_transition("draft", "expired")


def test_superseded_cannot_revert_to_any_earlier_status() -> None:
    for target in (
        "draft",
        "evaluated",
        "validated",
        "conditionally_validated",
        "rejected",
        "expired",
    ):
        with pytest.raises(ValidationLifecycleError):
            assert_legal_validation_transition("superseded", target)


def test_self_transition_is_always_illegal() -> None:
    for status in ALL_VALIDATION_STATUSES:
        with pytest.raises(ValidationLifecycleError):
            assert_legal_validation_transition(status, status)  # type: ignore[arg-type]


def test_number_of_legal_pairs_matches_expected_count() -> None:
    legal = [pair for pair in _ALL_PAIRS if pair in _LEGAL_PAIRS]
    assert len(legal) == 16


def test_number_of_illegal_pairs_matches_expected_count() -> None:
    illegal = [pair for pair in _ALL_PAIRS if pair not in _LEGAL_PAIRS]
    assert len(illegal) == len(_ALL_PAIRS) - 16


def test_illegal_transition_error_message_names_legal_next_states() -> None:
    with pytest.raises(ValidationLifecycleError, match="evaluated"):
        assert_legal_validation_transition("draft", "superseded")


def test_illegal_transition_from_archived_message_says_terminal() -> None:
    with pytest.raises(ValidationLifecycleError, match="terminal"):
        assert_legal_validation_transition("archived", "evaluated")


def test_validation_lifecycle_error_is_a_value_error() -> None:
    assert issubclass(ValidationLifecycleError, ValueError)


# --- resolve_validation_status -------------------------------------------------


def test_resolve_status_defaults_to_draft_with_no_events() -> None:
    assert resolve_validation_status(frozenset()) == "draft"


def test_resolve_status_evaluated_from_completed_event() -> None:
    fired = frozenset({"ValidationCreated", "ValidationCompleted"})
    assert resolve_validation_status(fired) == "evaluated"


def test_resolve_status_validated_from_validation_passed_event() -> None:
    fired = frozenset({"ValidationCreated", "ValidationCompleted", "ValidationPassed"})
    assert resolve_validation_status(fired) == "validated"


def test_resolve_status_conditionally_validated_from_conditionally_passed_event() -> (
    None
):
    fired = frozenset(
        {"ValidationCreated", "ValidationCompleted", "ValidationConditionallyPassed"}
    )
    assert resolve_validation_status(fired) == "conditionally_validated"


def test_resolve_status_rejected_from_validation_rejected_event() -> None:
    fired = frozenset(
        {"ValidationCreated", "ValidationCompleted", "ValidationRejected"}
    )
    assert resolve_validation_status(fired) == "rejected"


def test_resolve_status_expired_takes_priority_over_validated() -> None:
    fired = frozenset(
        {
            "ValidationCreated",
            "ValidationCompleted",
            "ValidationPassed",
            "ValidationExpired",
        }
    )
    assert resolve_validation_status(fired) == "expired"


def test_resolve_status_expired_takes_priority_over_conditionally_validated() -> None:
    fired = frozenset(
        {
            "ValidationCreated",
            "ValidationCompleted",
            "ValidationConditionallyPassed",
            "ValidationExpired",
        }
    )
    assert resolve_validation_status(fired) == "expired"


def test_resolve_status_superseded_takes_priority_over_expired() -> None:
    fired = frozenset(
        {
            "ValidationCreated",
            "ValidationCompleted",
            "ValidationPassed",
            "ValidationExpired",
            "ValidationSuperseded",
        }
    )
    assert resolve_validation_status(fired) == "superseded"


def test_resolve_status_superseded_takes_priority_over_validated() -> None:
    fired = frozenset(
        {
            "ValidationCreated",
            "ValidationCompleted",
            "ValidationPassed",
            "ValidationSuperseded",
        }
    )
    assert resolve_validation_status(fired) == "superseded"


def test_resolve_status_archived_takes_priority_over_everything() -> None:
    fired = frozenset(
        {
            "ValidationCreated",
            "ValidationCompleted",
            "ValidationRejected",
            "ValidationArchived",
        }
    )
    assert resolve_validation_status(fired) == "archived"


def test_resolve_status_archived_after_expired_and_superseded() -> None:
    fired = frozenset(
        {
            "ValidationCreated",
            "ValidationCompleted",
            "ValidationPassed",
            "ValidationExpired",
            "ValidationSuperseded",
            "ValidationArchived",
        }
    )
    assert resolve_validation_status(fired) == "archived"


def test_resolve_status_unrelated_event_kinds_are_ignored() -> None:
    fired = frozenset({"ValidationCreated"})
    assert resolve_validation_status(fired) == "draft"


def test_resolve_status_rejected_ignores_expired_priority_since_never_cofired() -> None:
    fired = frozenset(
        {"ValidationCreated", "ValidationCompleted", "ValidationRejected"}
    )
    assert resolve_validation_status(fired) == "rejected"
