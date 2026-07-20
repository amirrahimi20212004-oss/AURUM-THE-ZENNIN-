"""`research.autonomous_orchestrator.lifecycle` tests -- pure, no
database required. Mirrors `test_research_opportunity_ranking_lifecycle
.py`, adapted to the six-state chain (`docs/64` §3.1, ADR-0048)."""

import pytest

from aurum_core.research.autonomous_orchestrator.lifecycle import (
    ALL_EXECUTION_OUTCOMES,
    ALL_RESEARCH_TASK_EVENT_KINDS,
    ALL_RESEARCH_TASK_STATUSES,
    ResearchTaskLifecycleError,
    assert_legal_research_task_transition,
    is_valid_research_task_status,
)

_LEGAL: dict[str, frozenset[str]] = {
    "queued": frozenset({"scheduled", "archived"}),
    "scheduled": frozenset({"running", "superseded", "archived"}),
    "running": frozenset({"completed", "archived"}),
    "completed": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}

_LEGAL_PAIRS = [
    (current, target) for current, targets in _LEGAL.items() for target in targets
]
_ILLEGAL_PAIRS = [
    (current, target)
    for current in _LEGAL
    for target in ALL_RESEARCH_TASK_STATUSES
    if target != current and target not in _LEGAL[current]
]


def test_all_six_research_task_statuses_registered() -> None:
    assert {
        "queued",
        "scheduled",
        "running",
        "completed",
        "superseded",
        "archived",
    } == ALL_RESEARCH_TASK_STATUSES


def test_all_six_research_task_event_kinds_registered() -> None:
    assert {
        "ResearchTaskCreated",
        "ResearchTaskScheduled",
        "ResearchTaskStarted",
        "ResearchTaskCompleted",
        "ResearchTaskSuperseded",
        "ResearchTaskArchived",
    } == ALL_RESEARCH_TASK_EVENT_KINDS


def test_all_execution_outcomes_registered() -> None:
    assert {"success", "failure"} == ALL_EXECUTION_OUTCOMES


def test_is_valid_research_task_status_true_for_known_status() -> None:
    assert is_valid_research_task_status("queued")
    assert is_valid_research_task_status("archived")


def test_is_valid_research_task_status_false_for_unknown_status() -> None:
    assert not is_valid_research_task_status("not_a_real_status")
    assert not is_valid_research_task_status("")
    assert not is_valid_research_task_status("Queued")


@pytest.mark.parametrize(("current", "target"), _LEGAL_PAIRS)
def test_legal_research_task_transitions_are_permitted(
    current: str, target: str
) -> None:
    assert_legal_research_task_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(("current", "target"), _ILLEGAL_PAIRS)
def test_illegal_research_task_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(ResearchTaskLifecycleError):
        assert_legal_research_task_transition(current, target)  # type: ignore[arg-type]


def test_research_task_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(ResearchTaskLifecycleError, match="none — terminal"):
        assert_legal_research_task_transition("archived", "queued")


def test_research_task_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("queued", "scheduled", "running", "completed", "superseded"):
        assert_legal_research_task_transition(status, "archived")


def test_scheduled_can_skip_directly_to_superseded() -> None:
    """`docs/64` §5.1: a still-unstarted scheduled task is immediately
    superseded if a newer task sharing the same key is registered first
    -- mirrors `opportunity_ranking`'s identical `evaluated ->
    superseded` precedent (ADR-0048 Context)."""
    assert_legal_research_task_transition("scheduled", "superseded")


def test_completed_can_be_superseded() -> None:
    """A newer task for the same key supersedes an already-completed
    older one (ADR-0048 Context)."""
    assert_legal_research_task_transition("completed", "superseded")


def test_running_cannot_be_superseded() -> None:
    """`docs/64` §5.1: `running` is deliberately excluded from
    supersession -- superseding work already underway has no meaning
    here, since this module never interrupts execution it does not
    itself perform (ADR-0048 Context)."""
    with pytest.raises(ResearchTaskLifecycleError):
        assert_legal_research_task_transition("running", "superseded")


def test_queued_cannot_skip_directly_to_running_completed_or_superseded() -> None:
    with pytest.raises(ResearchTaskLifecycleError):
        assert_legal_research_task_transition("queued", "running")
    with pytest.raises(ResearchTaskLifecycleError):
        assert_legal_research_task_transition("queued", "completed")
    with pytest.raises(ResearchTaskLifecycleError):
        assert_legal_research_task_transition("queued", "superseded")


def test_number_of_legal_pairs_matches_expected_count() -> None:
    # 2 + 3 + 2 + 2 + 1 + 0 = 10 legal directed edges in the chain.
    assert len(_LEGAL_PAIRS) == 10


def test_number_of_illegal_pairs_matches_expected_count() -> None:
    # 6 statuses, 5 possible non-self targets each = 30 ordered pairs;
    # 10 are legal, so 20 must be illegal.
    assert len(_ILLEGAL_PAIRS) == 20
