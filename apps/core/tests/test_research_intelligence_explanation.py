"""Explainability (`docs/76` §12, ADR-0060) -- the milestone's own
worked example (Observed/Frequency/Confidence/Reason), reused from
`hypothesis_generation.scoring`."""

from decimal import Decimal

import pytest

from aurum_core.research_intelligence.explanation import (
    ALL_CONFIDENCE_LABELS,
    confidence_label,
    explain_opportunity,
    render_explanation_lines,
)
from aurum_core.research_intelligence.ranking import rank_opportunities
from support.research_intelligence_fixtures import D, make_opportunity


@pytest.mark.parametrize(
    ("confidence", "expected"),
    [
        (D("0.9"), "high"),
        (D("0.7"), "high"),
        (D("0.5"), "medium"),
        (D("0.4"), "medium"),
        (D("0.2"), "low"),
        (D("0"), "low"),
    ],
)
def test_confidence_label_cascade(confidence: Decimal, expected: str) -> None:
    assert confidence_label(confidence) == expected


def test_confidence_label_never_produces_a_fourth_label() -> None:
    for raw in (D("-1"), D("0"), D("0.5"), D("1"), D("2")):
        assert confidence_label(raw) in ALL_CONFIDENCE_LABELS


def test_confidence_label_has_three_values() -> None:
    assert {"low", "medium", "high"} == ALL_CONFIDENCE_LABELS


# --- explain_opportunity ---------------------------------------------------------------


def test_explain_opportunity_observed_is_the_description() -> None:
    opportunity = make_opportunity(description="Repeated VWAP reclaim.")
    ranked = rank_opportunities((opportunity,))[0]
    explanation = explain_opportunity(ranked)
    assert explanation.observed == "Repeated VWAP reclaim."


def test_explain_opportunity_frequency_names_the_evidence_count() -> None:
    opportunity = make_opportunity(evidence_count=143)
    ranked = rank_opportunities((opportunity,))[0]
    explanation = explain_opportunity(ranked)
    assert "143" in explanation.frequency


def test_explain_opportunity_confidence_matches_the_opportunitys_own() -> None:
    opportunity = make_opportunity(confidence=D("0.9"))
    ranked = rank_opportunities((opportunity,))[0]
    explanation = explain_opportunity(ranked)
    assert explanation.confidence == confidence_label(opportunity.confidence)


def test_explain_opportunity_reason_is_the_dominant_components_explanation() -> None:
    opportunity = make_opportunity()
    ranked = rank_opportunities((opportunity,))[0]
    explanation = explain_opportunity(ranked)
    dominant = max(ranked.breakdown.components, key=lambda c: c.value * c.weight)
    assert explanation.reason == dominant.explanation


def test_explain_opportunity_score_breakdown_is_the_rankeds_own() -> None:
    opportunity = make_opportunity()
    ranked = rank_opportunities((opportunity,))[0]
    explanation = explain_opportunity(ranked)
    assert explanation.score_breakdown == ranked.breakdown


def test_explain_opportunity_is_deterministic() -> None:
    opportunity = make_opportunity()
    ranked = rank_opportunities((opportunity,))[0]
    assert explain_opportunity(ranked) == explain_opportunity(ranked)


# --- render_explanation_lines -----------------------------------------------------------


def test_render_explanation_lines_matches_the_worked_example_shape() -> None:
    opportunity = make_opportunity(
        description="Repeated VWAP reclaim.", evidence_count=143
    )
    ranked = rank_opportunities((opportunity,))[0]
    explanation = explain_opportunity(ranked)
    lines = render_explanation_lines(explanation)
    assert lines[0] == "Observed:"
    assert lines[1] == "Repeated VWAP reclaim."
    assert lines[2] == "Frequency:"
    assert "143" in lines[3]
    assert lines[4] == "Confidence:"
    assert lines[6] == "Reason:"


def test_render_explanation_lines_confidence_is_capitalised() -> None:
    opportunity = make_opportunity(confidence=D("0.9"))
    ranked = rank_opportunities((opportunity,))[0]
    explanation = explain_opportunity(ranked)
    lines = render_explanation_lines(explanation)
    assert lines[5] == "High."


def test_render_explanation_lines_has_eight_lines() -> None:
    opportunity = make_opportunity()
    ranked = rank_opportunities((opportunity,))[0]
    explanation = explain_opportunity(ranked)
    assert len(render_explanation_lines(explanation)) == 8


def test_render_explanation_lines_contains_no_markup() -> None:
    """Rendering-neutral -- plain strings only, a caller wraps these in
    Markdown/JSON/plain text."""
    opportunity = make_opportunity()
    ranked = rank_opportunities((opportunity,))[0]
    explanation = explain_opportunity(ranked)
    lines = render_explanation_lines(explanation)
    assert all("<" not in line and "{" not in line for line in lines)
