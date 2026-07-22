"""`portfolio.capital_allocation.lifecycle` tests -- pure, no database.
"""

import pytest

from aurum_core.portfolio.capital_allocation.lifecycle import (
    ALL_ALLOCATION_EVENT_KINDS,
    ALL_ALLOCATION_STATUSES,
    AllocationLifecycleError,
    assert_legal_allocation_transition,
    is_valid_allocation_status,
)

_ALL_PAIRS = [
    (current, target)
    for current in ALL_ALLOCATION_STATUSES
    for target in ALL_ALLOCATION_STATUSES
]

_LEGAL_PAIRS = [
    ("draft", "calculated"),
    ("draft", "archived"),
    ("calculated", "published"),
    ("calculated", "superseded"),
    ("calculated", "archived"),
    ("published", "superseded"),
    ("published", "archived"),
    ("superseded", "archived"),
]


def test_all_five_allocation_statuses_registered() -> None:
    assert {
        "draft",
        "calculated",
        "published",
        "superseded",
        "archived",
    } == ALL_ALLOCATION_STATUSES


def test_all_six_allocation_event_kinds_registered() -> None:
    assert {
        "AllocationSetRegistered",
        "AllocationCalculated",
        "AllocationConstraintApplied",
        "AllocationPublished",
        "AllocationSuperseded",
        "AllocationArchived",
    } == ALL_ALLOCATION_EVENT_KINDS


def test_is_valid_allocation_status_true_for_known_status() -> None:
    for status in ALL_ALLOCATION_STATUSES:
        assert is_valid_allocation_status(status) is True


def test_is_valid_allocation_status_false_for_unknown_status() -> None:
    assert is_valid_allocation_status("not_a_status") is False


@pytest.mark.parametrize("current,target", _LEGAL_PAIRS)
def test_legal_allocation_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_allocation_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "current,target",
    [pair for pair in _ALL_PAIRS if pair not in _LEGAL_PAIRS],
)
def test_illegal_allocation_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(AllocationLifecycleError):
        assert_legal_allocation_transition(current, target)  # type: ignore[arg-type]


def test_allocation_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(AllocationLifecycleError):
        assert_legal_allocation_transition("archived", "draft")


def test_allocation_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("draft", "calculated", "published", "superseded"):
        assert_legal_allocation_transition(status, "archived")


def test_calculated_can_skip_directly_to_superseded() -> None:
    assert_legal_allocation_transition("calculated", "superseded")


def test_published_cannot_skip_back_to_calculated() -> None:
    with pytest.raises(AllocationLifecycleError):
        assert_legal_allocation_transition("published", "calculated")


def test_draft_cannot_skip_directly_to_published() -> None:
    with pytest.raises(AllocationLifecycleError):
        assert_legal_allocation_transition("draft", "published")


def test_draft_cannot_skip_directly_to_superseded() -> None:
    with pytest.raises(AllocationLifecycleError):
        assert_legal_allocation_transition("draft", "superseded")


def test_superseded_cannot_revert_to_draft_calculated_or_published() -> None:
    for target in ("draft", "calculated", "published"):
        with pytest.raises(AllocationLifecycleError):
            assert_legal_allocation_transition("superseded", target)


def test_number_of_legal_pairs_matches_expected_count() -> None:
    legal = [pair for pair in _ALL_PAIRS if pair in _LEGAL_PAIRS]
    assert len(legal) == 8


def test_number_of_illegal_pairs_matches_expected_count() -> None:
    illegal = [pair for pair in _ALL_PAIRS if pair not in _LEGAL_PAIRS]
    assert len(illegal) == len(_ALL_PAIRS) - 8


def test_illegal_transition_error_message_names_legal_next_states() -> None:
    with pytest.raises(AllocationLifecycleError, match="published"):
        assert_legal_allocation_transition("calculated", "draft")


def test_illegal_transition_from_archived_message_says_terminal() -> None:
    with pytest.raises(AllocationLifecycleError, match="terminal"):
        assert_legal_allocation_transition("archived", "calculated")


def test_allocation_lifecycle_error_is_a_value_error() -> None:
    assert issubclass(AllocationLifecycleError, ValueError)


def test_self_transition_is_always_illegal() -> None:
    for status in ALL_ALLOCATION_STATUSES:
        with pytest.raises(AllocationLifecycleError):
            assert_legal_allocation_transition(status, status)  # type: ignore[arg-type]


def test_draft_legal_next_states_are_exactly_calculated_and_archived() -> None:
    assert_legal_allocation_transition("draft", "calculated")
    assert_legal_allocation_transition("draft", "archived")
    with pytest.raises(AllocationLifecycleError):
        assert_legal_allocation_transition("draft", "superseded")


def test_calculated_legal_next_states_are_published_superseded_archived() -> None:
    for target in ("published", "superseded", "archived"):
        assert_legal_allocation_transition("calculated", target)


def test_published_legal_next_states_are_superseded_and_archived() -> None:
    for target in ("superseded", "archived"):
        assert_legal_allocation_transition("published", target)


def test_superseded_legal_next_state_is_only_archived() -> None:
    assert_legal_allocation_transition("superseded", "archived")


def test_all_allocation_statuses_are_lowercase_strings() -> None:
    for status in ALL_ALLOCATION_STATUSES:
        assert status == status.lower()


def test_all_allocation_event_kinds_start_with_allocation() -> None:
    for kind in ALL_ALLOCATION_EVENT_KINDS:
        assert kind.startswith("Allocation")


def test_allocation_status_and_event_kind_counts() -> None:
    assert len(ALL_ALLOCATION_STATUSES) == 5
    assert len(ALL_ALLOCATION_EVENT_KINDS) == 6


def test_draft_is_the_only_status_reachable_by_no_transition() -> None:
    reachable_targets = {target for _, target in _LEGAL_PAIRS}
    assert "draft" not in reachable_targets


def test_archived_is_the_only_terminal_status() -> None:
    terminal = [
        status
        for status in ALL_ALLOCATION_STATUSES
        if status not in {current for current, _ in _LEGAL_PAIRS}
    ]
    assert terminal == ["archived"]
