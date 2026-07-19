"""`research.edge_lifecycle.lifecycle` tests -- pure, no database
required. Mirrors `test_analytics_regime_lifecycle.py`, extended to the
seven-state chain (`docs/62` §3.1, ADR-0046)."""

import pytest

from aurum_core.research.edge_lifecycle.lifecycle import (
    ALL_EDGE_EVENT_KINDS,
    ALL_EDGE_STATUSES,
    EdgeLifecycleError,
    assert_legal_edge_transition,
    is_valid_edge_status,
)

_LEGAL: dict[str, frozenset[str]] = {
    "candidate": frozenset({"validated", "retired"}),
    "validated": frozenset({"active", "retired"}),
    "active": frozenset({"monitoring", "retired"}),
    "monitoring": frozenset({"weakening", "retired"}),
    "weakening": frozenset({"under_review", "retired"}),
    "under_review": frozenset({"retired"}),
    "retired": frozenset(),
}

_LEGAL_PAIRS = [
    (current, target) for current, targets in _LEGAL.items() for target in targets
]
_ILLEGAL_PAIRS = [
    (current, target)
    for current in _LEGAL
    for target in ALL_EDGE_STATUSES
    if target != current and target not in _LEGAL[current]
]


def test_all_seven_edge_statuses_registered() -> None:
    assert {
        "candidate",
        "validated",
        "active",
        "monitoring",
        "weakening",
        "under_review",
        "retired",
    } == ALL_EDGE_STATUSES


def test_all_nine_edge_event_kinds_registered() -> None:
    assert {
        "EdgeRegistered",
        "EdgeValidated",
        "EdgeActivated",
        "EdgeMonitoringStarted",
        "EdgeWeakeningDetected",
        "EdgeReviewStarted",
        "EdgeRetired",
        "EdgeHealthUpdated",
        "EdgeEvidenceAdded",
    } == ALL_EDGE_EVENT_KINDS


def test_is_valid_edge_status_true_for_known_status() -> None:
    assert is_valid_edge_status("candidate")
    assert is_valid_edge_status("retired")


def test_is_valid_edge_status_false_for_unknown_status() -> None:
    assert not is_valid_edge_status("not_a_real_status")
    assert not is_valid_edge_status("")
    assert not is_valid_edge_status("Candidate")


@pytest.mark.parametrize(("current", "target"), _LEGAL_PAIRS)
def test_legal_edge_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_edge_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(("current", "target"), _ILLEGAL_PAIRS)
def test_illegal_edge_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(EdgeLifecycleError):
        assert_legal_edge_transition(current, target)  # type: ignore[arg-type]


def test_edge_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(EdgeLifecycleError, match="none — terminal"):
        assert_legal_edge_transition("retired", "candidate")


def test_edge_retired_reachable_from_every_non_terminal_status() -> None:
    for status in (
        "candidate",
        "validated",
        "active",
        "monitoring",
        "weakening",
        "under_review",
    ):
        assert_legal_edge_transition(status, "retired")


def test_edge_lifecycle_is_strictly_linear_no_skipping_stages() -> None:
    with pytest.raises(EdgeLifecycleError):
        assert_legal_edge_transition("candidate", "active")
    with pytest.raises(EdgeLifecycleError):
        assert_legal_edge_transition("validated", "monitoring")
    with pytest.raises(EdgeLifecycleError):
        assert_legal_edge_transition("active", "weakening")


def test_number_of_legal_pairs_matches_expected_count() -> None:
    # 2 + 2 + 2 + 2 + 2 + 1 + 0 = 11 legal directed edges in the chain.
    assert len(_LEGAL_PAIRS) == 11


def test_number_of_illegal_pairs_matches_expected_count() -> None:
    # 7 statuses, 6 possible non-self targets each = 42 ordered pairs;
    # 11 are legal, so 31 must be illegal.
    assert len(_ILLEGAL_PAIRS) == 31
