"""The Strategy Lifecycle Manager (`docs/73` §9, ADR-0057) -- the five
recommendations, the full status x health matrix, and the structured
justification every recommendation carries.

The matrix is enumerated exhaustively (5 statuses x 4 health states =
20 cases) rather than sampled, because the milestone's whole point is
that an operator can predict what this module will say."""

from decimal import Decimal

import pytest

from aurum_core.edge_intelligence.health import (
    ALL_EDGE_HEALTH_STATES,
    EdgeHealthAssessment,
    EdgeHealthState,
    HealthCondition,
)
from aurum_core.edge_intelligence.identifiers import derive_recommendation_id
from aurum_core.edge_intelligence.recommendations import (
    ALL_LIFECYCLE_ACTIONS,
    LifecycleRecommendation,
    recommend_lifecycle_action,
)
from aurum_core.edge_intelligence.statuses import (
    ALL_EDGE_INTELLIGENCE_STATUSES,
    EdgeIntelligenceStatus,
)
from support.edge_intelligence_fixtures import D

_FULL_AGREEMENT = D("1")
"""Module-level singleton -- a `Decimal(...)` call in a default argument
trips ruff B008."""

_STATUSES: list[EdgeIntelligenceStatus] = [
    "candidate",
    "active",
    "watch",
    "quarantined",
    "retired",
]
_STATES: list[EdgeHealthState] = ["improving", "stable", "weakening", "broken"]


def _assessment(
    *, state: EdgeHealthState = "improving", confidence: Decimal = _FULL_AGREEMENT
) -> EdgeHealthAssessment:
    return EdgeHealthAssessment(
        assessment_id="hea-test",
        edge_id="edge-1",
        measurement_id="msr-test",
        state=state,
        conditions=(
            HealthCondition(name="negative_expectancy", holds=False, evidence="ok"),
        ),
        supporting_evidence=("evidence line",),
        deciding_rule="test_rule: for the test",
        confidence=confidence,
    )


def _recommend(
    *,
    state: EdgeHealthState = "improving",
    status: EdgeIntelligenceStatus = "active",
    confidence: Decimal = _FULL_AGREEMENT,
) -> LifecycleRecommendation:
    return recommend_lifecycle_action(
        assessment=_assessment(state=state, confidence=confidence),
        current_status=status,
    )


# --- the five actions --------------------------------------------------------------


def test_there_are_exactly_five_actions() -> None:
    assert {
        "promote",
        "continue",
        "watch",
        "quarantine",
        "retire",
    } == ALL_LIFECYCLE_ACTIONS


@pytest.mark.parametrize("status", _STATUSES)
@pytest.mark.parametrize("state", _STATES)
def test_every_matrix_cell_produces_a_known_action(
    status: EdgeIntelligenceStatus, state: EdgeHealthState
) -> None:
    """The full 5x4 matrix -- every cell is defined, none falls through."""
    assert _recommend(status=status, state=state).action in ALL_LIFECYCLE_ACTIONS


@pytest.mark.parametrize("state", _STATES)
def test_retired_edge_always_stays_retired(state: EdgeHealthState) -> None:
    """The most important cell in the matrix: nothing resurrects a
    retired edge."""
    recommendation = _recommend(status="retired", state=state)
    assert recommendation.action == "retire"


@pytest.mark.parametrize("status", ["candidate", "active", "watch", "quarantined"])
def test_broken_edge_is_always_retired(status: EdgeIntelligenceStatus) -> None:
    assert _recommend(status=status, state="broken").action == "retire"


@pytest.mark.parametrize("status", ["candidate", "active", "watch"])
def test_weakening_edge_is_quarantined(status: EdgeIntelligenceStatus) -> None:
    assert _recommend(status=status, state="weakening").action == "quarantine"


def test_weakening_while_quarantined_is_retired() -> None:
    """Review has already had its chance."""
    recommendation = _recommend(status="quarantined", state="weakening")
    assert recommendation.action == "retire"
    assert recommendation.deciding_rule.startswith("weakening_while_quarantined")


def test_recovering_from_quarantine_is_watched() -> None:
    assert _recommend(status="quarantined", state="improving").action == "watch"


def test_improving_candidate_with_high_agreement_is_promoted() -> None:
    recommendation = _recommend(
        status="candidate", state="improving", confidence=D("0.9")
    )
    assert recommendation.action == "promote"


@pytest.mark.parametrize("confidence", ["0", "0.5", "0.79"])
def test_improving_candidate_below_the_floor_is_watched(confidence: str) -> None:
    recommendation = _recommend(
        status="candidate", state="improving", confidence=D(confidence)
    )
    assert recommendation.action == "watch"


@pytest.mark.parametrize("confidence", ["0.8", "0.81", "1"])
def test_improving_candidate_at_or_above_the_floor_is_promoted(
    confidence: str,
) -> None:
    recommendation = _recommend(
        status="candidate", state="improving", confidence=D(confidence)
    )
    assert recommendation.action == "promote"


def test_stable_candidate_is_watched_not_promoted() -> None:
    assert _recommend(status="candidate", state="stable").action == "watch"


def test_healthy_active_edge_continues() -> None:
    assert _recommend(status="active", state="improving").action == "continue"


def test_healthy_watched_edge_stays_watched() -> None:
    assert _recommend(status="watch", state="improving").action == "watch"


def test_stable_active_edge_continues() -> None:
    assert _recommend(status="active", state="stable").action == "continue"


def test_promotion_never_happens_from_a_non_candidate() -> None:
    """Promotion is a candidate-only transition."""
    for status in ("active", "watch", "quarantined", "retired"):
        for state in _STATES:
            recommendation = _recommend(status=status, state=state, confidence=D("1"))
            assert recommendation.action != "promote", (status, state)


# --- justification -----------------------------------------------------------------


def test_justification_names_the_current_status() -> None:
    recommendation = _recommend(status="watch")
    assert any("watch" in line for line in recommendation.justification)


def test_justification_names_the_health_state() -> None:
    recommendation = _recommend(state="weakening")
    assert any("weakening" in line for line in recommendation.justification)


def test_justification_includes_the_assessment_evidence() -> None:
    recommendation = _recommend()
    assert "evidence line" in recommendation.justification


def test_justification_quotes_the_agreement() -> None:
    recommendation = _recommend(confidence=D("0.75"))
    assert any("0.75" in line for line in recommendation.justification)


def test_justification_is_never_empty() -> None:
    assert _recommend().justification


def test_deciding_rule_is_always_populated() -> None:
    for status in _STATUSES:
        for state in _STATES:
            assert _recommend(status=status, state=state).deciding_rule


# --- identity, echo, determinism ---------------------------------------------------


def test_recommendation_id_is_derived() -> None:
    recommendation = _recommend()
    assert recommendation.recommendation_id == derive_recommendation_id(
        edge_id="edge-1", assessment_id="hea-test"
    )


def test_recommendation_id_is_deterministic() -> None:
    assert _recommend().recommendation_id == _recommend().recommendation_id


@pytest.mark.parametrize("status", _STATUSES)
def test_recommendation_echoes_its_status(status: EdgeIntelligenceStatus) -> None:
    assert _recommend(status=status).current_status == status


@pytest.mark.parametrize("state", _STATES)
def test_recommendation_echoes_its_health_state(state: EdgeHealthState) -> None:
    assert _recommend(state=state).health_state == state


def test_recommendation_echoes_the_assessment_confidence() -> None:
    assert _recommend(confidence=D("0.42")).confidence == D("0.42")


def test_recommendation_is_deterministic() -> None:
    assert _recommend() == _recommend()


def test_recommendation_is_frozen() -> None:
    recommendation = _recommend()
    with pytest.raises(AttributeError):
        recommendation.action = "promote"  # type: ignore[misc]


def test_every_status_and_state_vocabulary_is_covered() -> None:
    """A guard on the test itself: if either vocabulary grows, the
    matrix above stops being exhaustive and this fails."""
    assert set(_STATUSES) == ALL_EDGE_INTELLIGENCE_STATUSES
    assert set(_STATES) == ALL_EDGE_HEALTH_STATES
