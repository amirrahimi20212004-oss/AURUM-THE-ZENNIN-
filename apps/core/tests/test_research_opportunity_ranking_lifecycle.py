"""`research.opportunity_ranking.lifecycle` tests -- pure, no database
required. Mirrors `test_research_edge_lifecycle_lifecycle.py`, adapted
to the five-state chain (`docs/63` §3.1, ADR-0047)."""

import pytest

from aurum_core.research.opportunity_ranking.lifecycle import (
    ALL_OPPORTUNITY_EVENT_KINDS,
    ALL_OPPORTUNITY_STATUSES,
    OpportunityRankingError,
    assert_legal_opportunity_transition,
    is_valid_opportunity_status,
)

_LEGAL: dict[str, frozenset[str]] = {
    "pending": frozenset({"evaluated", "archived"}),
    "evaluated": frozenset({"ranked", "superseded", "archived"}),
    "ranked": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}

_LEGAL_PAIRS = [
    (current, target) for current, targets in _LEGAL.items() for target in targets
]
_ILLEGAL_PAIRS = [
    (current, target)
    for current in _LEGAL
    for target in ALL_OPPORTUNITY_STATUSES
    if target != current and target not in _LEGAL[current]
]


def test_all_five_opportunity_statuses_registered() -> None:
    assert {
        "pending",
        "evaluated",
        "ranked",
        "superseded",
        "archived",
    } == ALL_OPPORTUNITY_STATUSES


def test_all_five_opportunity_event_kinds_registered() -> None:
    assert {
        "OpportunityCreated",
        "OpportunityEvaluated",
        "OpportunityRanked",
        "OpportunitySuperseded",
        "OpportunityArchived",
    } == ALL_OPPORTUNITY_EVENT_KINDS


def test_is_valid_opportunity_status_true_for_known_status() -> None:
    assert is_valid_opportunity_status("pending")
    assert is_valid_opportunity_status("archived")


def test_is_valid_opportunity_status_false_for_unknown_status() -> None:
    assert not is_valid_opportunity_status("not_a_real_status")
    assert not is_valid_opportunity_status("")
    assert not is_valid_opportunity_status("Pending")


@pytest.mark.parametrize(("current", "target"), _LEGAL_PAIRS)
def test_legal_opportunity_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_opportunity_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(("current", "target"), _ILLEGAL_PAIRS)
def test_illegal_opportunity_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(OpportunityRankingError):
        assert_legal_opportunity_transition(current, target)  # type: ignore[arg-type]


def test_opportunity_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(OpportunityRankingError, match="none — terminal"):
        assert_legal_opportunity_transition("archived", "pending")


def test_opportunity_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("pending", "evaluated", "ranked", "superseded"):
        assert_legal_opportunity_transition(status, "archived")


def test_evaluated_can_skip_directly_to_superseded() -> None:
    """`docs/63` §5.1: a still-unranked opportunity is immediately
    superseded if a newer opportunity for the same edge is evaluated
    first -- the one deliberate direct-skip beyond a strictly linear
    chain (ADR-0047 Context)."""
    assert_legal_opportunity_transition("evaluated", "superseded")


def test_pending_cannot_skip_directly_to_ranked_or_superseded() -> None:
    with pytest.raises(OpportunityRankingError):
        assert_legal_opportunity_transition("pending", "ranked")
    with pytest.raises(OpportunityRankingError):
        assert_legal_opportunity_transition("pending", "superseded")


def test_number_of_legal_pairs_matches_expected_count() -> None:
    # 2 + 3 + 2 + 1 + 0 = 8 legal directed edges in the chain.
    assert len(_LEGAL_PAIRS) == 8


def test_number_of_illegal_pairs_matches_expected_count() -> None:
    # 5 statuses, 4 possible non-self targets each = 20 ordered pairs;
    # 8 are legal, so 12 must be illegal.
    assert len(_ILLEGAL_PAIRS) == 12
