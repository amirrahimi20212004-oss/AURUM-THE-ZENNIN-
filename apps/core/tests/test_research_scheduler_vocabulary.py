"""`research_scheduler.vocabulary` tests -- pure, no database required."""

import pytest

from aurum_core.research_scheduler.vocabulary import (
    ALL_EVENT_KINDS,
    ALL_JOB_STATUSES,
    ALL_RESEARCH_DOMAINS,
    LifecycleError,
    assert_legal_transition,
)


def test_all_five_research_domains_registered() -> None:
    assert {
        "intraday_research",
        "systematic_macro_research",
        "statistical_arbitrage_research",
        "behavioural_finance_research",
        "relationship_discovery",
    } == ALL_RESEARCH_DOMAINS


def test_all_six_job_statuses_registered() -> None:
    assert {
        "pending",
        "scheduled",
        "running",
        "completed",
        "failed",
        "cancelled",
    } == ALL_JOB_STATUSES


def test_all_eight_event_kinds_registered() -> None:
    assert {
        "JOB_CREATED",
        "SCHEDULED",
        "STARTED",
        "COMPLETED",
        "FAILED",
        "CANCELLED",
        "RETRIED",
        "REPRIORITIZED",
    } == ALL_EVENT_KINDS


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "scheduled"),
        ("pending", "cancelled"),
        ("scheduled", "running"),
        ("scheduled", "cancelled"),
        ("running", "completed"),
        ("running", "failed"),
        ("running", "cancelled"),
        ("failed", "scheduled"),
        ("failed", "cancelled"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "running"),
        ("pending", "completed"),
        ("scheduled", "pending"),
        ("scheduled", "completed"),
        ("running", "pending"),
        ("running", "scheduled"),
        ("completed", "pending"),
        ("completed", "failed"),
        ("cancelled", "pending"),
        ("failed", "running"),
        ("failed", "completed"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_statuses_have_no_legal_next_state() -> None:
    for terminal in ("completed", "cancelled"):
        with pytest.raises(LifecycleError, match="none — terminal"):
            assert_legal_transition(terminal, "pending")
