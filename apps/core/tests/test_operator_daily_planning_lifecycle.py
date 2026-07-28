"""`operator.daily_planning.lifecycle` tests -- pure, no database."""

import pytest

from aurum_core.operator.daily_planning.lifecycle import (
    ALL_DAILY_PLAN_EVENT_KINDS,
    ALL_DAILY_PLAN_STATUSES,
    DailyPlanLifecycleError,
    assert_legal_daily_plan_transition,
    is_valid_daily_plan_status,
    resolve_daily_plan_status,
)


def test_all_five_statuses_registered() -> None:
    assert {"draft", "generated", "published", "superseded", "archived"} == (
        ALL_DAILY_PLAN_STATUSES
    )


def test_all_eight_event_kinds_registered() -> None:
    assert {
        "DailyPlanCreated",
        "DailyPlanGenerated",
        "DailyPlanPublished",
        "DailyPlanSuperseded",
        "DailyPlanArchived",
        "DailyPlanAcknowledged",
        "WatchlistPriorityChanged",
        "DailyPlanningEvidenceRecorded",
    } == ALL_DAILY_PLAN_EVENT_KINDS


@pytest.mark.parametrize(
    "status,expected",
    [
        ("draft", True),
        ("generated", True),
        ("published", True),
        ("superseded", True),
        ("archived", True),
        ("bogus", False),
        ("", False),
    ],
)
def test_is_valid_daily_plan_status(status: str, expected: bool) -> None:
    assert is_valid_daily_plan_status(status) is expected


@pytest.mark.parametrize(
    "current,target",
    [
        ("draft", "generated"),
        ("draft", "archived"),
        ("generated", "published"),
        ("generated", "superseded"),
        ("generated", "archived"),
        ("published", "superseded"),
        ("published", "archived"),
        ("superseded", "archived"),
    ],
)
def test_legal_transitions_do_not_raise(current: str, target: str) -> None:
    assert_legal_daily_plan_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "current,target",
    [
        ("draft", "published"),
        ("draft", "superseded"),
        ("generated", "draft"),
        ("published", "draft"),
        ("published", "generated"),
        ("superseded", "draft"),
        ("superseded", "generated"),
        ("superseded", "published"),
        ("archived", "draft"),
        ("archived", "generated"),
        ("archived", "published"),
        ("archived", "superseded"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(DailyPlanLifecycleError):
        assert_legal_daily_plan_transition(current, target)  # type: ignore[arg-type]


def test_archived_is_terminal_message() -> None:
    with pytest.raises(DailyPlanLifecycleError, match="terminal status"):
        assert_legal_daily_plan_transition("archived", "draft")


def test_illegal_transition_message_names_legal_next_states() -> None:
    with pytest.raises(DailyPlanLifecycleError, match=r"legal next states"):
        assert_legal_daily_plan_transition("draft", "superseded")


@pytest.mark.parametrize(
    "fired_kinds,expected_status",
    [
        (frozenset(), "draft"),
        (frozenset({"DailyPlanGenerated"}), "generated"),
        (frozenset({"DailyPlanGenerated", "DailyPlanPublished"}), "published"),
        (
            frozenset(
                {"DailyPlanGenerated", "DailyPlanPublished", "DailyPlanSuperseded"}
            ),
            "superseded",
        ),
        (
            frozenset(
                {
                    "DailyPlanGenerated",
                    "DailyPlanPublished",
                    "DailyPlanSuperseded",
                    "DailyPlanArchived",
                }
            ),
            "archived",
        ),
        (frozenset({"DailyPlanGenerated", "DailyPlanArchived"}), "archived"),
        (frozenset({"DailyPlanCreated"}), "draft"),
    ],
)
def test_resolve_daily_plan_status(
    fired_kinds: frozenset[str], expected_status: str
) -> None:
    assert resolve_daily_plan_status(fired_kinds) == expected_status


def test_resolve_daily_plan_status_ignores_informational_kinds() -> None:
    fired = frozenset(
        {
            "DailyPlanGenerated",
            "DailyPlanAcknowledged",
            "WatchlistPriorityChanged",
            "DailyPlanningEvidenceRecorded",
        }
    )
    assert resolve_daily_plan_status(fired) == "generated"


def test_archived_wins_over_every_other_status_bearing_kind() -> None:
    fired = frozenset(
        {
            "DailyPlanGenerated",
            "DailyPlanPublished",
            "DailyPlanSuperseded",
            "DailyPlanArchived",
        }
    )
    assert resolve_daily_plan_status(fired) == "archived"


def test_generated_skip_to_superseded_is_legal() -> None:
    assert_legal_daily_plan_transition("generated", "superseded")


@pytest.mark.parametrize(
    "status",
    ["draft", "generated", "published", "superseded", "archived"],
)
def test_self_transitions_are_always_illegal(status: str) -> None:
    with pytest.raises(DailyPlanLifecycleError):
        assert_legal_daily_plan_transition(status, status)  # type: ignore[arg-type]
