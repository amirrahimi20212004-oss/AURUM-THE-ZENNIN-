"""`portfolio.risk_governance.lifecycle` tests -- pure, no database.
"""

import pytest

from aurum_core.portfolio.risk_governance.lifecycle import (
    ALL_RISK_GOVERNANCE_OUTCOMES,
    ALL_RISK_REVIEW_EVENT_KINDS,
    ALL_RISK_REVIEW_STATUSES,
    RiskReviewLifecycleError,
    assert_legal_risk_review_transition,
    is_valid_risk_review_status,
    resolve_risk_review_status,
)

_ALL_PAIRS = [
    (current, target)
    for current in ALL_RISK_REVIEW_STATUSES
    for target in ALL_RISK_REVIEW_STATUSES
]

_LEGAL_PAIRS = [
    ("draft", "evaluated"),
    ("draft", "archived"),
    ("evaluated", "approved"),
    ("evaluated", "rejected"),
    ("evaluated", "superseded"),
    ("evaluated", "archived"),
    ("approved", "superseded"),
    ("approved", "archived"),
    ("rejected", "archived"),
    ("superseded", "archived"),
]


def test_all_six_risk_review_statuses_registered() -> None:
    assert {
        "draft",
        "evaluated",
        "approved",
        "rejected",
        "superseded",
        "archived",
    } == ALL_RISK_REVIEW_STATUSES


def test_all_nine_risk_review_event_kinds_registered() -> None:
    assert {
        "RiskReviewCreated",
        "RiskReviewCompleted",
        "ConstraintEvaluated",
        "RiskViolationRecorded",
        "RiskApproved",
        "RiskApprovedWithWarnings",
        "RiskRejected",
        "RiskReviewSuperseded",
        "RiskReviewArchived",
    } == ALL_RISK_REVIEW_EVENT_KINDS


def test_all_three_governance_outcomes_registered() -> None:
    assert {
        "approved",
        "approved_with_warnings",
        "rejected",
    } == ALL_RISK_GOVERNANCE_OUTCOMES


def test_is_valid_risk_review_status_true_for_known_status() -> None:
    for status in ALL_RISK_REVIEW_STATUSES:
        assert is_valid_risk_review_status(status) is True


def test_is_valid_risk_review_status_false_for_unknown_status() -> None:
    assert is_valid_risk_review_status("not_a_status") is False


@pytest.mark.parametrize("current,target", _LEGAL_PAIRS)
def test_legal_risk_review_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_risk_review_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "current,target",
    [pair for pair in _ALL_PAIRS if pair not in _LEGAL_PAIRS],
)
def test_illegal_risk_review_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(RiskReviewLifecycleError):
        assert_legal_risk_review_transition(current, target)  # type: ignore[arg-type]


def test_risk_review_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(RiskReviewLifecycleError):
        assert_legal_risk_review_transition("archived", "draft")


def test_risk_review_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("draft", "evaluated", "approved", "rejected", "superseded"):
        assert_legal_risk_review_transition(status, "archived")


def test_evaluated_forks_into_approved_or_rejected() -> None:
    assert_legal_risk_review_transition("evaluated", "approved")
    assert_legal_risk_review_transition("evaluated", "rejected")


def test_evaluated_can_skip_directly_to_superseded() -> None:
    assert_legal_risk_review_transition("evaluated", "superseded")


def test_approved_can_be_superseded() -> None:
    assert_legal_risk_review_transition("approved", "superseded")


def test_rejected_cannot_be_superseded() -> None:
    with pytest.raises(RiskReviewLifecycleError):
        assert_legal_risk_review_transition("rejected", "superseded")


def test_rejected_legal_next_state_is_only_archived() -> None:
    assert_legal_risk_review_transition("rejected", "archived")


def test_approved_cannot_revert_to_evaluated() -> None:
    with pytest.raises(RiskReviewLifecycleError):
        assert_legal_risk_review_transition("approved", "evaluated")


def test_rejected_cannot_revert_to_evaluated() -> None:
    with pytest.raises(RiskReviewLifecycleError):
        assert_legal_risk_review_transition("rejected", "evaluated")


def test_draft_cannot_skip_directly_to_approved() -> None:
    with pytest.raises(RiskReviewLifecycleError):
        assert_legal_risk_review_transition("draft", "approved")


def test_draft_cannot_skip_directly_to_rejected() -> None:
    with pytest.raises(RiskReviewLifecycleError):
        assert_legal_risk_review_transition("draft", "rejected")


def test_superseded_cannot_revert_to_any_earlier_status() -> None:
    for target in ("draft", "evaluated", "approved", "rejected"):
        with pytest.raises(RiskReviewLifecycleError):
            assert_legal_risk_review_transition("superseded", target)


def test_self_transition_is_always_illegal() -> None:
    for status in ALL_RISK_REVIEW_STATUSES:
        with pytest.raises(RiskReviewLifecycleError):
            assert_legal_risk_review_transition(status, status)  # type: ignore[arg-type]


def test_number_of_legal_pairs_matches_expected_count() -> None:
    legal = [pair for pair in _ALL_PAIRS if pair in _LEGAL_PAIRS]
    assert len(legal) == 10


def test_number_of_illegal_pairs_matches_expected_count() -> None:
    illegal = [pair for pair in _ALL_PAIRS if pair not in _LEGAL_PAIRS]
    assert len(illegal) == len(_ALL_PAIRS) - 10


def test_illegal_transition_error_message_names_legal_next_states() -> None:
    with pytest.raises(RiskReviewLifecycleError, match="evaluated"):
        assert_legal_risk_review_transition("draft", "superseded")


def test_illegal_transition_from_archived_message_says_terminal() -> None:
    with pytest.raises(RiskReviewLifecycleError, match="terminal"):
        assert_legal_risk_review_transition("archived", "evaluated")


def test_risk_review_lifecycle_error_is_a_value_error() -> None:
    assert issubclass(RiskReviewLifecycleError, ValueError)


# --- resolve_risk_review_status -------------------------------------------------


def test_resolve_status_defaults_to_draft_with_no_events() -> None:
    assert resolve_risk_review_status(frozenset()) == "draft"


def test_resolve_status_evaluated_from_completed_event() -> None:
    assert (
        resolve_risk_review_status(
            frozenset({"RiskReviewCreated", "RiskReviewCompleted"})
        )
        == "evaluated"
    )


def test_resolve_status_approved_from_risk_approved_event() -> None:
    fired = frozenset({"RiskReviewCreated", "RiskReviewCompleted", "RiskApproved"})
    assert resolve_risk_review_status(fired) == "approved"


def test_resolve_status_approved_from_approved_with_warnings_event() -> None:
    fired = frozenset(
        {"RiskReviewCreated", "RiskReviewCompleted", "RiskApprovedWithWarnings"}
    )
    assert resolve_risk_review_status(fired) == "approved"


def test_resolve_status_rejected_from_risk_rejected_event() -> None:
    fired = frozenset({"RiskReviewCreated", "RiskReviewCompleted", "RiskRejected"})
    assert resolve_risk_review_status(fired) == "rejected"


def test_resolve_status_superseded_takes_priority_over_approved() -> None:
    fired = frozenset(
        {
            "RiskReviewCreated",
            "RiskReviewCompleted",
            "RiskApproved",
            "RiskReviewSuperseded",
        }
    )
    assert resolve_risk_review_status(fired) == "superseded"


def test_resolve_status_archived_takes_priority_over_everything() -> None:
    fired = frozenset(
        {
            "RiskReviewCreated",
            "RiskReviewCompleted",
            "RiskRejected",
            "RiskReviewArchived",
        }
    )
    assert resolve_risk_review_status(fired) == "archived"


def test_resolve_status_archived_after_superseded() -> None:
    fired = frozenset(
        {
            "RiskReviewCreated",
            "RiskReviewCompleted",
            "RiskApproved",
            "RiskReviewSuperseded",
            "RiskReviewArchived",
        }
    )
    assert resolve_risk_review_status(fired) == "archived"


def test_resolve_status_unrelated_event_kinds_are_ignored() -> None:
    fired = frozenset(
        {"RiskReviewCreated", "ConstraintEvaluated", "RiskViolationRecorded"}
    )
    assert resolve_risk_review_status(fired) == "draft"
