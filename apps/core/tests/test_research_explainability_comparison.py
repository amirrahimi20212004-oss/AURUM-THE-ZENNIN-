"""`research.explainability.comparison` tests. `build_comparison`/
`comparison_to_section_content` are pure (no database); `compare_explanations`
requires a real Postgres with migrations applied (`docs/65` §5.5,
ADR-0049).
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.explainability.comparison import (
    build_comparison,
    compare_explanations,
    comparison_to_section_content,
)
from aurum_core.research.explainability.generation import generate_explanation
from aurum_core.research.explainability.repository import list_sections_for_explanation

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "cmp-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


# --- build_comparison (pure) -------------------------------------------------


def test_build_comparison_edge_score_change_from_health_section() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={"health": {"health_score": "0.5", "confidence": "0.6"}},
        new_sections={"health": {"health_score": "0.7", "confidence": "0.6"}},
        old_evidence=[],
        new_evidence=[],
        old_target_status="active",
        new_target_status="active",
        at=_NOW,
    )
    assert comparison.score_changes == {"score": D("0.2")}
    assert comparison.health_changes == {"health_score": D("0.2")}
    assert comparison.ranking_changes == {}
    assert comparison.scheduling_changes == {}


def test_build_comparison_opportunity_ranking_takes_priority_over_health() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="opportunity",
        target_id="opp-1",
        old_sections={"ranking": {"rank": "3", "overall_score": "0.4"}},
        new_sections={"ranking": {"rank": "1", "overall_score": "0.6"}},
        old_evidence=[],
        new_evidence=[],
        old_target_status="ranked",
        new_target_status="ranked",
        at=_NOW,
    )
    assert comparison.score_changes == {"score": D("0.2")}
    assert comparison.ranking_changes == {"overall_score": D("0.2"), "rank": D("-2")}


def test_build_comparison_opportunity_falls_back_to_health_overall_score() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="opportunity",
        target_id="opp-1",
        old_sections={"health": {"overall_score": "0.3"}},
        new_sections={"health": {"overall_score": "0.5"}},
        old_evidence=[],
        new_evidence=[],
        old_target_status="evaluated",
        new_target_status="evaluated",
        at=_NOW,
    )
    assert comparison.score_changes == {"score": D("0.2")}
    assert comparison.health_changes == {"overall_score": D("0.2")}


def test_build_comparison_research_task_scheduling_score_and_skips_non_numeric() -> (
    None
):
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="research_task",
        target_id="task-1",
        old_sections={
            "scheduling": {"priority_score": "0.2", "execution_outcome": "success"}
        },
        new_sections={
            "scheduling": {"priority_score": "0.5", "execution_outcome": "failure"}
        },
        old_evidence=[],
        new_evidence=[],
        old_target_status="scheduled",
        new_target_status="completed",
        at=_NOW,
    )
    assert comparison.score_changes == {"score": D("0.3")}
    assert comparison.scheduling_changes == {"priority_score": D("0.3")}
    assert "execution_outcome" not in comparison.scheduling_changes


def test_build_comparison_missing_section_on_one_side_yields_no_score_change() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={},
        new_sections={"health": {"health_score": "0.5"}},
        old_evidence=[],
        new_evidence=[],
        old_target_status="candidate",
        new_target_status="active",
        at=_NOW,
    )
    assert comparison.score_changes == {}
    assert comparison.health_changes == {}


def test_build_comparison_unchanged_numeric_value_is_excluded() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={"health": {"health_score": "0.5"}},
        new_sections={"health": {"health_score": "0.5"}},
        old_evidence=[],
        new_evidence=[],
        old_target_status="active",
        new_target_status="active",
        at=_NOW,
    )
    assert comparison.health_changes == {}
    assert comparison.score_changes == {}


def test_build_comparison_lifecycle_transitions_reflects_both_statuses() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={},
        new_sections={},
        old_evidence=[],
        new_evidence=[],
        old_target_status="active",
        new_target_status="monitoring",
        at=_NOW,
    )
    assert comparison.lifecycle_transitions == ("active", "monitoring")


def test_build_comparison_new_and_removed_evidence() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={},
        new_sections={},
        old_evidence=[("correlation", "ref-a", D("0.5"))],
        new_evidence=[
            ("correlation", "ref-b", D("0.5")),
            ("regime", "ref-c", D("0.2")),
        ],
        old_target_status="active",
        new_target_status="active",
        at=_NOW,
    )
    assert comparison.new_evidence == ("ref-b", "ref-c")
    assert comparison.removed_evidence == ("ref-a",)


def test_build_comparison_no_evidence_overlap_change_when_identical() -> None:
    evidence = [("correlation", "ref-a", D("0.5"))]
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={},
        new_sections={},
        old_evidence=evidence,
        new_evidence=evidence,
        old_target_status="active",
        new_target_status="active",
        at=_NOW,
    )
    assert comparison.new_evidence == ()
    assert comparison.removed_evidence == ()


def test_build_comparison_result_carries_target_identity() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={},
        new_sections={},
        old_evidence=[],
        new_evidence=[],
        old_target_status="active",
        new_target_status="active",
        at=_NOW,
    )
    assert comparison.old_explanation_id == "e-old"
    assert comparison.new_explanation_id == "e-new"
    assert comparison.target_type == "edge"
    assert comparison.target_id == "edge-1"
    assert comparison.compared_at == _NOW


# --- comparison_to_section_content (pure) -------------------------------------------------


def test_comparison_to_section_content_includes_all_change_categories() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="opportunity",
        target_id="opp-1",
        old_sections={"ranking": {"rank": "3", "overall_score": "0.4"}},
        new_sections={"ranking": {"rank": "1", "overall_score": "0.6"}},
        old_evidence=[("correlation", "ref-a", D("0.5"))],
        new_evidence=[("regime", "ref-b", D("0.5"))],
        old_target_status="ranked",
        new_target_status="ranked",
        at=_NOW,
    )
    content = comparison_to_section_content(comparison)
    assert content["old_explanation_id"] == "e-old"
    assert content["new_explanation_id"] == "e-new"
    assert content["lifecycle_transition_from"] == "ranked"
    assert content["lifecycle_transition_to"] == "ranked"
    assert content["new_evidence_count"] == "1"
    assert content["removed_evidence_count"] == "1"
    assert content["score_change_score"] == "0.2"
    assert content["ranking_change_rank"] == "-2"
    assert content["ranking_change_overall_score"] == "0.2"


def test_comparison_to_section_content_all_values_are_strings() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={"health": {"health_score": "0.5"}},
        new_sections={"health": {"health_score": "0.9"}},
        old_evidence=[],
        new_evidence=[],
        old_target_status="active",
        new_target_status="active",
        at=_NOW,
    )
    content = comparison_to_section_content(comparison)
    assert all(isinstance(v, str) for v in content.values())


# --- compare_explanations (DB-backed) -------------------------------------------------


def _new_edge_explanation(*, with_health: bool = False) -> tuple[str, str]:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    if with_health:
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.5"),
            stability=D("0.5"),
            regime_consistency=D("0.5"),
            at=_NOW,
        )
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    return edge_id, explanation.explanation_id


def test_compare_explanations_raises_lookup_error_for_unknown_old_id() -> None:
    _, new_id = _new_edge_explanation()
    with pytest.raises(LookupError):
        compare_explanations(_id("unknown"), new_id, _NOW)


def test_compare_explanations_raises_lookup_error_for_unknown_new_id() -> None:
    _, old_id = _new_edge_explanation()
    with pytest.raises(LookupError):
        compare_explanations(old_id, _id("unknown"), _NOW)


def test_compare_explanations_rejects_different_targets() -> None:
    _, first_id = _new_edge_explanation()
    _, second_id = _new_edge_explanation()
    with pytest.raises(ValueError, match="same"):
        compare_explanations(first_id, second_id, _NOW)


def test_compare_explanations_succeeds_for_same_target_different_versions() -> None:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    first = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5"),
        stability=D("0.5"),
        regime_consistency=D("0.5"),
        at=_NOW + timedelta(seconds=1),
    )
    second = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=2)
    )
    comparison = compare_explanations(
        first.explanation_id, second.explanation_id, _NOW + timedelta(seconds=3)
    )
    assert comparison.target_type == "edge"
    assert comparison.target_id == edge_id
    # `first` has no "health" section at all (no EdgeHealth existed yet at
    # generation time) -- per `test_build_comparison_missing_section_on_one_
    # side_yields_no_score_change`'s own documented, deliberate "never
    # synthesize a from-nothing baseline" behavior, a section appearing for
    # the first time yields no numeric delta, not a fabricated one.
    assert comparison.health_changes == {}
    second_sections = {
        section.section_type: section.content
        for section in list_sections_for_explanation(second.explanation_id)
    }
    assert "health_score" in second_sections["health"]


def test_compare_explanations_is_reproducible() -> None:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    first = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    second = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=1)
    )
    at = _NOW + timedelta(seconds=2)
    result_a = compare_explanations(first.explanation_id, second.explanation_id, at)
    result_b = compare_explanations(first.explanation_id, second.explanation_id, at)
    assert result_a == result_b


# --- additional coverage -------------------------------------------------


def test_build_comparison_negative_delta_is_correctly_signed() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={"health": {"health_score": "0.9"}},
        new_sections={"health": {"health_score": "0.3"}},
        old_evidence=[],
        new_evidence=[],
        old_target_status="active",
        new_target_status="weakening",
        at=_NOW,
    )
    assert comparison.score_changes == {"score": D("-0.6")}
    assert comparison.health_changes == {"health_score": D("-0.6")}


def test_build_comparison_multiple_health_fields_all_reported() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={"health": {"health_score": "0.5", "stability": "0.4"}},
        new_sections={"health": {"health_score": "0.6", "stability": "0.2"}},
        old_evidence=[],
        new_evidence=[],
        old_target_status="active",
        new_target_status="active",
        at=_NOW,
    )
    assert comparison.health_changes == {
        "health_score": D("0.1"),
        "stability": D("-0.2"),
    }


def test_build_comparison_no_evidence_on_either_side_yields_no_changes() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={},
        new_sections={},
        old_evidence=[],
        new_evidence=[],
        old_target_status="active",
        new_target_status="active",
        at=_NOW,
    )
    assert comparison.new_evidence == ()
    assert comparison.removed_evidence == ()


def test_comparison_to_section_content_omits_score_change_when_absent() -> None:
    comparison = build_comparison(
        old_explanation_id="e-old",
        new_explanation_id="e-new",
        target_type="edge",
        target_id="edge-1",
        old_sections={},
        new_sections={},
        old_evidence=[],
        new_evidence=[],
        old_target_status="active",
        new_target_status="active",
        at=_NOW,
    )
    content = comparison_to_section_content(comparison)
    assert not any(key.startswith("score_change_") for key in content)


def test_compare_explanations_reflects_new_and_removed_evidence_across_versions() -> (
    None
):
    from aurum_core.research.explainability.generation import EvidenceInput

    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    first = generate_explanation(
        target_type="edge",
        target_id=edge_id,
        at=_NOW,
        evidence=[
            EvidenceInput(
                analysis_type="correlation",
                analysis_reference="ref-old",
                contribution_score=D("0.5"),
            )
        ],
    )
    second = generate_explanation(
        target_type="edge",
        target_id=edge_id,
        at=_NOW + timedelta(seconds=1),
        evidence=[
            EvidenceInput(
                analysis_type="regime",
                analysis_reference="ref-new",
                contribution_score=D("0.5"),
            )
        ],
    )
    comparison = compare_explanations(
        first.explanation_id, second.explanation_id, _NOW + timedelta(seconds=2)
    )
    assert comparison.new_evidence == ("ref-new",)
    assert comparison.removed_evidence == ("ref-old",)


def test_compare_explanations_lifecycle_transitions_match_recorded_statuses() -> None:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    first = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.9"),
        regime_consistency=D("0.9"),
        at=_NOW + timedelta(seconds=1),
    )
    second = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=2)
    )
    comparison = compare_explanations(
        first.explanation_id, second.explanation_id, _NOW + timedelta(seconds=3)
    )
    assert comparison.lifecycle_transitions == (
        first.target_status_at_generation,
        second.target_status_at_generation,
    )


def test_compare_explanations_rejects_same_target_type_different_target_id() -> None:
    first_id = _id("edge-a")
    second_id = _id("edge-b")
    register_edge(edge_id=first_id, edge_type="correlation", at=_NOW)
    register_edge(edge_id=second_id, edge_type="correlation", at=_NOW)
    first = generate_explanation(target_type="edge", target_id=first_id, at=_NOW)
    second = generate_explanation(target_type="edge", target_id=second_id, at=_NOW)
    with pytest.raises(ValueError, match="same"):
        compare_explanations(first.explanation_id, second.explanation_id, _NOW)
