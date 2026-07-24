"""`portfolio.decision_authorization.lifecycle` tests -- pure, no
database.
"""

import pytest

from aurum_core.portfolio.decision_authorization.lifecycle import (
    ALL_DECISION_EVENT_KINDS,
    ALL_DECISION_OUTCOMES,
    ALL_DECISION_STATUSES,
    DecisionLifecycleError,
    assert_legal_decision_transition,
    is_valid_decision_status,
    resolve_decision_status,
)

_ALL_PAIRS = [
    (current, target)
    for current in ALL_DECISION_STATUSES
    for target in ALL_DECISION_STATUSES
]

_LEGAL_PAIRS = [
    ("draft", "evaluated"),
    ("draft", "archived"),
    ("evaluated", "approved"),
    ("evaluated", "rejected"),
    ("evaluated", "superseded"),
    ("evaluated", "archived"),
    ("approved", "published"),
    ("approved", "superseded"),
    ("approved", "archived"),
    ("published", "superseded"),
    ("published", "archived"),
    ("superseded", "archived"),
    ("rejected", "archived"),
]


def test_all_seven_decision_statuses_registered() -> None:
    assert {
        "draft",
        "evaluated",
        "approved",
        "published",
        "superseded",
        "rejected",
        "archived",
    } == ALL_DECISION_STATUSES


def test_all_eight_decision_event_kinds_registered() -> None:
    assert {
        "DecisionCreated",
        "DecisionEvaluated",
        "DecisionApproved",
        "DecisionApprovedWithConditions",
        "DecisionRejected",
        "DecisionPublished",
        "DecisionSuperseded",
        "DecisionArchived",
    } == ALL_DECISION_EVENT_KINDS


def test_all_three_decision_outcomes_registered() -> None:
    assert {
        "approved",
        "approved_with_conditions",
        "rejected",
    } == ALL_DECISION_OUTCOMES


def test_is_valid_decision_status_true_for_known_status() -> None:
    for status in ALL_DECISION_STATUSES:
        assert is_valid_decision_status(status) is True


def test_is_valid_decision_status_false_for_unknown_status() -> None:
    assert is_valid_decision_status("not_a_status") is False


@pytest.mark.parametrize("current,target", _LEGAL_PAIRS)
def test_legal_decision_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_decision_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "current,target",
    [pair for pair in _ALL_PAIRS if pair not in _LEGAL_PAIRS],
)
def test_illegal_decision_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(DecisionLifecycleError):
        assert_legal_decision_transition(current, target)  # type: ignore[arg-type]


def test_decision_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(DecisionLifecycleError):
        assert_legal_decision_transition("archived", "draft")


def test_decision_archived_reachable_from_every_non_terminal_status() -> None:
    for status in (
        "draft",
        "evaluated",
        "approved",
        "published",
        "superseded",
        "rejected",
    ):
        assert_legal_decision_transition(status, "archived")


def test_evaluated_forks_into_approved_or_rejected() -> None:
    assert_legal_decision_transition("evaluated", "approved")
    assert_legal_decision_transition("evaluated", "rejected")


def test_evaluated_can_skip_directly_to_superseded() -> None:
    assert_legal_decision_transition("evaluated", "superseded")


def test_approved_can_skip_directly_to_superseded() -> None:
    assert_legal_decision_transition("approved", "superseded")


def test_approved_can_advance_to_published() -> None:
    assert_legal_decision_transition("approved", "published")


def test_published_can_be_superseded() -> None:
    assert_legal_decision_transition("published", "superseded")


def test_rejected_cannot_be_superseded() -> None:
    with pytest.raises(DecisionLifecycleError):
        assert_legal_decision_transition("rejected", "superseded")


def test_rejected_legal_next_state_is_only_archived() -> None:
    assert_legal_decision_transition("rejected", "archived")


def test_published_cannot_revert_to_approved() -> None:
    with pytest.raises(DecisionLifecycleError):
        assert_legal_decision_transition("published", "approved")


def test_approved_cannot_revert_to_evaluated() -> None:
    with pytest.raises(DecisionLifecycleError):
        assert_legal_decision_transition("approved", "evaluated")


def test_rejected_cannot_revert_to_evaluated() -> None:
    with pytest.raises(DecisionLifecycleError):
        assert_legal_decision_transition("rejected", "evaluated")


def test_draft_cannot_skip_directly_to_approved() -> None:
    with pytest.raises(DecisionLifecycleError):
        assert_legal_decision_transition("draft", "approved")


def test_draft_cannot_skip_directly_to_rejected() -> None:
    with pytest.raises(DecisionLifecycleError):
        assert_legal_decision_transition("draft", "rejected")


def test_draft_cannot_skip_directly_to_published() -> None:
    with pytest.raises(DecisionLifecycleError):
        assert_legal_decision_transition("draft", "published")


def test_superseded_cannot_revert_to_any_earlier_status() -> None:
    for target in ("draft", "evaluated", "approved", "published", "rejected"):
        with pytest.raises(DecisionLifecycleError):
            assert_legal_decision_transition("superseded", target)


def test_self_transition_is_always_illegal() -> None:
    for status in ALL_DECISION_STATUSES:
        with pytest.raises(DecisionLifecycleError):
            assert_legal_decision_transition(status, status)  # type: ignore[arg-type]


def test_number_of_legal_pairs_matches_expected_count() -> None:
    legal = [pair for pair in _ALL_PAIRS if pair in _LEGAL_PAIRS]
    assert len(legal) == 13


def test_number_of_illegal_pairs_matches_expected_count() -> None:
    illegal = [pair for pair in _ALL_PAIRS if pair not in _LEGAL_PAIRS]
    assert len(illegal) == len(_ALL_PAIRS) - 13


def test_illegal_transition_error_message_names_legal_next_states() -> None:
    with pytest.raises(DecisionLifecycleError, match="evaluated"):
        assert_legal_decision_transition("draft", "superseded")


def test_illegal_transition_from_archived_message_says_terminal() -> None:
    with pytest.raises(DecisionLifecycleError, match="terminal"):
        assert_legal_decision_transition("archived", "evaluated")


def test_decision_lifecycle_error_is_a_value_error() -> None:
    assert issubclass(DecisionLifecycleError, ValueError)


# --- resolve_decision_status -------------------------------------------------


def test_resolve_status_defaults_to_draft_with_no_events() -> None:
    assert resolve_decision_status(frozenset()) == "draft"


def test_resolve_status_evaluated_from_evaluated_event() -> None:
    assert (
        resolve_decision_status(frozenset({"DecisionCreated", "DecisionEvaluated"}))
        == "evaluated"
    )


def test_resolve_status_approved_from_decision_approved_event() -> None:
    fired = frozenset({"DecisionCreated", "DecisionEvaluated", "DecisionApproved"})
    assert resolve_decision_status(fired) == "approved"


def test_resolve_status_approved_from_approved_with_conditions_event() -> None:
    fired = frozenset(
        {"DecisionCreated", "DecisionEvaluated", "DecisionApprovedWithConditions"}
    )
    assert resolve_decision_status(fired) == "approved"


def test_resolve_status_rejected_from_decision_rejected_event() -> None:
    fired = frozenset({"DecisionCreated", "DecisionEvaluated", "DecisionRejected"})
    assert resolve_decision_status(fired) == "rejected"


def test_resolve_status_published_takes_priority_over_approved() -> None:
    fired = frozenset(
        {
            "DecisionCreated",
            "DecisionEvaluated",
            "DecisionApproved",
            "DecisionPublished",
        }
    )
    assert resolve_decision_status(fired) == "published"


def test_resolve_status_superseded_takes_priority_over_published() -> None:
    fired = frozenset(
        {
            "DecisionCreated",
            "DecisionEvaluated",
            "DecisionApproved",
            "DecisionPublished",
            "DecisionSuperseded",
        }
    )
    assert resolve_decision_status(fired) == "superseded"


def test_resolve_status_superseded_takes_priority_over_approved() -> None:
    fired = frozenset(
        {
            "DecisionCreated",
            "DecisionEvaluated",
            "DecisionApproved",
            "DecisionSuperseded",
        }
    )
    assert resolve_decision_status(fired) == "superseded"


def test_resolve_status_archived_takes_priority_over_everything() -> None:
    fired = frozenset(
        {
            "DecisionCreated",
            "DecisionEvaluated",
            "DecisionRejected",
            "DecisionArchived",
        }
    )
    assert resolve_decision_status(fired) == "archived"


def test_resolve_status_archived_after_published_and_superseded() -> None:
    fired = frozenset(
        {
            "DecisionCreated",
            "DecisionEvaluated",
            "DecisionApproved",
            "DecisionPublished",
            "DecisionSuperseded",
            "DecisionArchived",
        }
    )
    assert resolve_decision_status(fired) == "archived"


def test_resolve_status_unrelated_event_kinds_are_ignored() -> None:
    fired = frozenset({"DecisionCreated"})
    assert resolve_decision_status(fired) == "draft"
