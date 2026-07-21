"""`research.explainability.lifecycle` tests -- pure, no database
required. Mirrors `test_research_autonomous_orchestrator_lifecycle.py`,
adapted to the four-state chain (`docs/65` §3/§5.1, ADR-0049)."""

import pytest

from aurum_core.research.explainability.lifecycle import (
    ALL_EXPLANATION_EVENT_KINDS,
    ALL_EXPLANATION_SECTION_TYPES,
    ALL_EXPLANATION_STATUSES,
    ALL_EXPLANATION_TARGET_TYPES,
    ExplanationLifecycleError,
    assert_legal_explanation_transition,
    is_valid_explanation_section_type,
    is_valid_explanation_status,
    is_valid_explanation_target_type,
)

_LEGAL: dict[str, frozenset[str]] = {
    "generated": frozenset({"published", "superseded", "archived"}),
    "published": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}

_LEGAL_PAIRS = [
    (current, target) for current, targets in _LEGAL.items() for target in targets
]
_ILLEGAL_PAIRS = [
    (current, target)
    for current in _LEGAL
    for target in ALL_EXPLANATION_STATUSES
    if target != current and target not in _LEGAL[current]
]


def test_all_four_explanation_statuses_registered() -> None:
    assert {
        "generated",
        "published",
        "superseded",
        "archived",
    } == ALL_EXPLANATION_STATUSES


def test_all_four_explanation_event_kinds_registered() -> None:
    assert {
        "ExplanationGenerated",
        "ExplanationPublished",
        "ExplanationSuperseded",
        "ExplanationArchived",
    } == ALL_EXPLANATION_EVENT_KINDS


def test_all_three_explanation_target_types_registered() -> None:
    assert {"edge", "opportunity", "research_task"} == ALL_EXPLANATION_TARGET_TYPES


def test_all_seven_explanation_section_types_registered() -> None:
    assert {
        "summary",
        "evidence",
        "health",
        "ranking",
        "scheduling",
        "historical_changes",
        "confidence",
    } == ALL_EXPLANATION_SECTION_TYPES


def test_is_valid_explanation_status_true_for_known_status() -> None:
    assert is_valid_explanation_status("generated")
    assert is_valid_explanation_status("archived")


def test_is_valid_explanation_status_false_for_unknown_status() -> None:
    assert not is_valid_explanation_status("not_a_real_status")
    assert not is_valid_explanation_status("")
    assert not is_valid_explanation_status("Generated")


def test_is_valid_explanation_target_type_true_for_known_type() -> None:
    assert is_valid_explanation_target_type("edge")
    assert is_valid_explanation_target_type("opportunity")
    assert is_valid_explanation_target_type("research_task")


def test_is_valid_explanation_target_type_false_for_unknown_type() -> None:
    assert not is_valid_explanation_target_type("not_a_real_target")
    assert not is_valid_explanation_target_type("")
    assert not is_valid_explanation_target_type("Edge")


def test_is_valid_explanation_section_type_true_for_known_type() -> None:
    assert is_valid_explanation_section_type("summary")
    assert is_valid_explanation_section_type("confidence")


def test_is_valid_explanation_section_type_false_for_unknown_type() -> None:
    assert not is_valid_explanation_section_type("not_a_real_section")
    assert not is_valid_explanation_section_type("")
    assert not is_valid_explanation_section_type("Summary")


@pytest.mark.parametrize(("current", "target"), _LEGAL_PAIRS)
def test_legal_explanation_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_explanation_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(("current", "target"), _ILLEGAL_PAIRS)
def test_illegal_explanation_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(ExplanationLifecycleError):
        assert_legal_explanation_transition(current, target)  # type: ignore[arg-type]


def test_explanation_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(ExplanationLifecycleError, match="none — terminal"):
        assert_legal_explanation_transition("archived", "generated")


def test_explanation_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("generated", "published", "superseded"):
        assert_legal_explanation_transition(status, "archived")


def test_generated_can_skip_directly_to_superseded() -> None:
    """`docs/65` §5.1: a still-unpublished explanation is immediately
    superseded if a newer generation for the same target arrives first
    -- mirrors `opportunity_ranking`'s `evaluated -> superseded`/
    `autonomous_orchestrator`'s `scheduled -> superseded` identical
    precedent (ADR-0049 Context)."""
    assert_legal_explanation_transition("generated", "superseded")


def test_published_cannot_skip_back_to_generated() -> None:
    with pytest.raises(ExplanationLifecycleError):
        assert_legal_explanation_transition("published", "generated")


def test_generated_cannot_skip_directly_to_published_and_back() -> None:
    assert_legal_explanation_transition("generated", "published")
    with pytest.raises(ExplanationLifecycleError):
        assert_legal_explanation_transition("published", "generated")


def test_superseded_cannot_revert_to_generated_or_published() -> None:
    with pytest.raises(ExplanationLifecycleError):
        assert_legal_explanation_transition("superseded", "generated")
    with pytest.raises(ExplanationLifecycleError):
        assert_legal_explanation_transition("superseded", "published")


def test_number_of_legal_pairs_matches_expected_count() -> None:
    # 3 + 2 + 1 + 0 = 6 legal directed edges in the chain.
    assert len(_LEGAL_PAIRS) == 6


def test_number_of_illegal_pairs_matches_expected_count() -> None:
    # 4 statuses, 3 possible non-self targets each = 12 ordered pairs;
    # 6 are legal, so 6 must be illegal.
    assert len(_ILLEGAL_PAIRS) == 6
