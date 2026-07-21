"""`research.explainability.generation.generate_explanation` tests.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.autonomous_orchestrator import (
    complete_task_execution,
    register_task,
    schedule_task,
    start_task_execution,
)
from aurum_core.research.edge_lifecycle import (
    record_health_evaluation,
    register_edge,
)
from aurum_core.research.explainability.generation import (
    EvidenceInput,
    generate_explanation,
)
from aurum_core.research.explainability.repository import (
    list_evidence_for_explanation,
    list_explanation_history,
    list_sections_for_explanation,
)
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "gen-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_bare_edge() -> str:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    return edge_id


def _new_healthy_edge() -> str:
    edge_id = _new_bare_edge()
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.8"),
        stability=D("0.7"),
        regime_consistency=D("0.9"),
        at=_NOW,
    )
    return edge_id


def _new_bare_opportunity() -> str:
    edge_id = _new_healthy_edge()
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    return opportunity_id


def _new_ranked_opportunity() -> str:
    opportunity_id = _new_bare_opportunity()
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    rank_opportunities(at=_NOW)
    return opportunity_id


def _new_bare_task() -> str:
    edge_id = _new_bare_edge()
    task_id = _id("task")
    register_task(
        research_task_id=task_id, task_type="validation", at=_NOW, edge_id=edge_id
    )
    return task_id


def _new_scheduled_task() -> str:
    task_id = _new_bare_task()
    schedule_task(research_task_id=task_id, at=_NOW)
    return task_id


# --- input validation -------------------------------------------------


def test_generate_explanation_rejects_invalid_target_type() -> None:
    with pytest.raises(ValueError, match="target_type"):
        generate_explanation(
            target_type="not_a_target",  # type: ignore[arg-type]
            target_id="whatever",
            at=_NOW,
        )


def test_generate_explanation_rejects_blank_evidence_analysis_type() -> None:
    edge_id = _new_bare_edge()
    with pytest.raises(ValueError, match="analysis_type"):
        generate_explanation(
            target_type="edge",
            target_id=edge_id,
            at=_NOW,
            evidence=[
                EvidenceInput(
                    analysis_type=" ",
                    analysis_reference="ref",
                    contribution_score=D("0.5"),
                )
            ],
        )


def test_generate_explanation_rejects_blank_evidence_analysis_reference() -> None:
    edge_id = _new_bare_edge()
    with pytest.raises(ValueError, match="analysis_reference"):
        generate_explanation(
            target_type="edge",
            target_id=edge_id,
            at=_NOW,
            evidence=[
                EvidenceInput(
                    analysis_type="correlation",
                    analysis_reference=" ",
                    contribution_score=D("0.5"),
                )
            ],
        )


@pytest.mark.parametrize("score", [D("-0.1"), D("1.1")])
def test_generate_explanation_rejects_out_of_range_contribution_score(
    score: Decimal,
) -> None:
    edge_id = _new_bare_edge()
    with pytest.raises(ValueError, match="contribution_score"):
        generate_explanation(
            target_type="edge",
            target_id=edge_id,
            at=_NOW,
            evidence=[
                EvidenceInput(
                    analysis_type="correlation",
                    analysis_reference="ref",
                    contribution_score=score,
                )
            ],
        )


def test_generate_explanation_rejects_naive_datetime() -> None:
    edge_id = _new_bare_edge()
    with pytest.raises(ValueError):
        generate_explanation(
            target_type="edge", target_id=edge_id, at=datetime(2026, 1, 1)
        )


def test_generate_explanation_raises_lookup_error_for_unknown_edge() -> None:
    with pytest.raises(LookupError):
        generate_explanation(target_type="edge", target_id=_id("unknown"), at=_NOW)


def test_generate_explanation_raises_lookup_error_for_unknown_opportunity() -> None:
    with pytest.raises(LookupError):
        generate_explanation(
            target_type="opportunity", target_id=_id("unknown"), at=_NOW
        )


def test_generate_explanation_raises_lookup_error_for_unknown_research_task() -> None:
    with pytest.raises(LookupError):
        generate_explanation(
            target_type="research_task", target_id=_id("unknown"), at=_NOW
        )


# --- edge target -------------------------------------------------


def test_generate_explanation_edge_creates_generated_status() -> None:
    edge_id = _new_bare_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    assert explanation.status == "generated"
    assert explanation.target_type == "edge"
    assert explanation.target_id == edge_id
    assert explanation.version == 1


def test_generate_explanation_edge_captures_target_status_at_generation() -> None:
    edge_id = _new_bare_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    assert explanation.target_status_at_generation == "candidate"


def test_generate_explanation_edge_always_has_summary_and_confidence_sections() -> None:
    edge_id = _new_bare_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    section_types = {
        s.section_type
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "summary" in section_types
    assert "confidence" in section_types


def test_generate_explanation_edge_no_health_omits_health_section() -> None:
    edge_id = _new_bare_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    section_types = {
        s.section_type
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "health" not in section_types


def test_generate_explanation_edge_with_health_includes_health_section() -> None:
    edge_id = _new_healthy_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "health" in sections
    assert sections["health"]["confidence"] == "0.8"


def test_generate_explanation_edge_never_has_ranking_or_scheduling_section() -> None:
    edge_id = _new_healthy_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    section_types = {
        s.section_type
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "ranking" not in section_types
    assert "scheduling" not in section_types


def test_generate_explanation_edge_fires_explanation_generated_event() -> None:
    edge_id = _new_bare_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    history = list_explanation_history(explanation.explanation_id)
    assert any(h.kind == "ExplanationGenerated" for h in history)
    generated = next(h for h in history if h.kind == "ExplanationGenerated")
    assert generated.payload == {
        "target_type": "edge",
        "target_id": edge_id,
        "version": 1,
    }


def test_generate_explanation_edge_confidence_ratio_health_only() -> None:
    """Applicable-for-edge = {evidence, health, historical_changes}; only
    `health` present on a first generation -> 1/3 (`docs/65` §9.1)."""
    edge_id = _new_healthy_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert sections["confidence"]["confidence_score"] == str(D(1) / D(3))


# --- opportunity target -------------------------------------------------


def test_generate_explanation_opportunity_no_score_omits_health_and_ranking() -> None:
    opportunity_id = _new_bare_opportunity()
    explanation = generate_explanation(
        target_type="opportunity", target_id=opportunity_id, at=_NOW
    )
    section_types = {
        s.section_type
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "health" not in section_types
    assert "ranking" not in section_types


def test_generate_explanation_opportunity_with_score_includes_health_section() -> None:
    opportunity_id = _new_bare_opportunity()
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    explanation = generate_explanation(
        target_type="opportunity", target_id=opportunity_id, at=_NOW
    )
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "health" in sections
    assert "overall_score" in sections["health"]
    assert "ranking" not in sections


def test_generate_explanation_opportunity_with_ranking_includes_ranking_section() -> (
    None
):
    opportunity_id = _new_ranked_opportunity()
    explanation = generate_explanation(
        target_type="opportunity", target_id=opportunity_id, at=_NOW
    )
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "ranking" in sections
    assert "rank" in sections["ranking"]


def test_generate_explanation_opportunity_never_has_scheduling_section() -> None:
    opportunity_id = _new_ranked_opportunity()
    explanation = generate_explanation(
        target_type="opportunity", target_id=opportunity_id, at=_NOW
    )
    section_types = {
        s.section_type
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "scheduling" not in section_types


# --- research_task target -------------------------------------------------


def test_generate_explanation_research_task_no_schedule_omits_scheduling_section() -> (
    None
):
    task_id = _new_bare_task()
    explanation = generate_explanation(
        target_type="research_task", target_id=task_id, at=_NOW
    )
    section_types = {
        s.section_type
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "scheduling" not in section_types


def test_generate_explanation_research_task_with_schedule_includes_scheduling_section() -> (
    None
):
    task_id = _new_scheduled_task()
    explanation = generate_explanation(
        target_type="research_task", target_id=task_id, at=_NOW
    )
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "scheduling" in sections
    assert "priority_score" in sections["scheduling"]


def test_generate_explanation_research_task_with_execution_includes_outcome() -> None:
    task_id = _new_scheduled_task()
    start_task_execution(research_task_id=task_id, at=_NOW + timedelta(seconds=1))
    complete_task_execution(
        research_task_id=task_id, at=_NOW + timedelta(minutes=1), outcome="success"
    )
    explanation = generate_explanation(
        target_type="research_task", target_id=task_id, at=_NOW + timedelta(minutes=2)
    )
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert sections["scheduling"]["execution_outcome"] == "success"


def test_generate_explanation_research_task_never_has_health_or_ranking_section() -> (
    None
):
    task_id = _new_scheduled_task()
    explanation = generate_explanation(
        target_type="research_task", target_id=task_id, at=_NOW
    )
    section_types = {
        s.section_type
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "health" not in section_types
    assert "ranking" not in section_types


# --- evidence -------------------------------------------------


def test_generate_explanation_with_evidence_creates_evidence_section_and_rows() -> None:
    edge_id = _new_bare_edge()
    evidence = [
        EvidenceInput(
            analysis_type="correlation",
            analysis_reference="ref-a",
            contribution_score=D("0.3"),
        ),
        EvidenceInput(
            analysis_type="regime",
            analysis_reference="ref-b",
            contribution_score=D("0.9"),
        ),
    ]
    explanation = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW, evidence=evidence
    )
    rows = list_evidence_for_explanation(explanation.explanation_id)
    assert len(rows) == 2
    assert {r.analysis_reference for r in rows} == {"ref-a", "ref-b"}
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert sections["evidence"]["evidence_count"] == "2"
    assert sections["evidence"]["top_analysis_reference"] == "ref-b"


def test_generate_explanation_without_evidence_omits_evidence_section_and_rows() -> (
    None
):
    edge_id = _new_bare_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    assert list_evidence_for_explanation(explanation.explanation_id) == ()
    section_types = {
        s.section_type
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "evidence" not in section_types


# --- supersession and versioning -------------------------------------------------


def test_generate_explanation_second_call_supersedes_first_for_same_target() -> None:
    edge_id = _new_bare_edge()
    from aurum_core.research.explainability.repository import assemble_explanation

    first = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    second = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=1)
    )
    assert assemble_explanation(first.explanation_id).status == "superseded"
    assert second.status == "generated"
    assert second.version == 2


def test_generate_explanation_fires_explanation_superseded_on_prior() -> None:
    edge_id = _new_bare_edge()
    first = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    second = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=1)
    )
    history = list_explanation_history(first.explanation_id)
    superseded = [h for h in history if h.kind == "ExplanationSuperseded"]
    assert len(superseded) == 1
    assert superseded[0].payload == {
        "superseded_by_explanation_id": second.explanation_id
    }


def test_generate_explanation_first_generation_has_no_historical_changes_section() -> (
    None
):
    edge_id = _new_bare_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    section_types = {
        s.section_type
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert "historical_changes" not in section_types


def test_generate_explanation_second_generation_has_historical_changes_section() -> (
    None
):
    edge_id = _new_bare_edge()
    generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    second = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=1)
    )
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(second.explanation_id)
    }
    assert "historical_changes" in sections
    assert sections["historical_changes"]["lifecycle_transition_from"] == "candidate"


def test_generate_explanation_does_not_supersede_across_different_targets() -> None:
    edge_a = _new_bare_edge()
    edge_b = _new_bare_edge()
    from aurum_core.research.explainability.repository import assemble_explanation

    explanation_a = generate_explanation(target_type="edge", target_id=edge_a, at=_NOW)
    generate_explanation(target_type="edge", target_id=edge_b, at=_NOW)
    assert assemble_explanation(explanation_a.explanation_id).status == "generated"


def test_generate_explanation_does_not_supersede_across_different_target_types() -> (
    None
):
    """Same raw id string reused across two different target types must
    not collide -- the key is `(target_type, target_id)`, not `target_id`
    alone."""
    from aurum_core.research.explainability.repository import assemble_explanation

    edge_id = _new_bare_edge()
    task_id = _new_bare_task()
    edge_explanation = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW
    )
    generate_explanation(target_type="research_task", target_id=task_id, at=_NOW)
    assert assemble_explanation(edge_explanation.explanation_id).status == "generated"


def test_generate_explanation_accepts_custom_explanation_id() -> None:
    edge_id = _new_bare_edge()
    custom_id = _id("custom-explanation")
    explanation = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW, explanation_id=custom_id
    )
    assert explanation.explanation_id == custom_id


def test_generate_explanation_generates_id_when_none_supplied() -> None:
    edge_id = _new_bare_edge()
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    assert explanation.explanation_id


# --- additional coverage -------------------------------------------------


def test_generate_explanation_third_generation_supersedes_second_not_first() -> None:
    from aurum_core.research.explainability.repository import assemble_explanation

    edge_id = _new_bare_edge()
    first = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    second = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=1)
    )
    third = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=2)
    )
    assert assemble_explanation(first.explanation_id).status == "superseded"
    assert assemble_explanation(second.explanation_id).status == "superseded"
    assert assemble_explanation(third.explanation_id).status == "generated"
    assert third.version == 3


def test_generate_explanation_opportunity_confidence_ratio_with_score_and_ranking() -> (
    None
):
    """Applicable-for-opportunity = {evidence, health, ranking,
    historical_changes}; `health` and `ranking` present on a first
    generation -> 2/4."""
    opportunity_id = _new_ranked_opportunity()
    explanation = generate_explanation(
        target_type="opportunity", target_id=opportunity_id, at=_NOW
    )
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert sections["confidence"]["confidence_score"] == str(D(2) / D(4))


def test_generate_explanation_research_task_confidence_ratio_with_scheduling() -> None:
    """Applicable-for-research_task = {evidence, scheduling,
    historical_changes}; only `scheduling` present -> 1/3."""
    task_id = _new_scheduled_task()
    explanation = generate_explanation(
        target_type="research_task", target_id=task_id, at=_NOW
    )
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert sections["confidence"]["confidence_score"] == str(D(1) / D(3))


def test_generate_explanation_research_task_confidence_ratio_all_applicable_present() -> (
    None
):
    task_id = _new_scheduled_task()
    explanation = generate_explanation(
        target_type="research_task",
        target_id=task_id,
        at=_NOW,
        evidence=[
            EvidenceInput(
                analysis_type="correlation",
                analysis_reference="ref",
                contribution_score=D("1"),
            )
        ],
    )
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert sections["confidence"]["confidence_score"] == str(D(2) / D(3))


def test_generate_explanation_single_evidence_entry_is_its_own_top_contributor() -> (
    None
):
    edge_id = _new_bare_edge()
    explanation = generate_explanation(
        target_type="edge",
        target_id=edge_id,
        at=_NOW,
        evidence=[
            EvidenceInput(
                analysis_type="lead_lag",
                analysis_reference="only-ref",
                contribution_score=D("0.3"),
            )
        ],
    )
    sections = {
        s.section_type: s.content
        for s in list_sections_for_explanation(explanation.explanation_id)
    }
    assert sections["evidence"]["top_analysis_reference"] == "only-ref"
    assert sections["evidence"]["evidence_count"] == "1"


def test_generate_explanation_opportunity_captures_target_status_at_generation() -> (
    None
):
    opportunity_id = _new_ranked_opportunity()
    explanation = generate_explanation(
        target_type="opportunity", target_id=opportunity_id, at=_NOW
    )
    assert explanation.target_status_at_generation == "ranked"


def test_generate_explanation_research_task_captures_target_status_at_generation() -> (
    None
):
    task_id = _new_scheduled_task()
    explanation = generate_explanation(
        target_type="research_task", target_id=task_id, at=_NOW
    )
    assert explanation.target_status_at_generation == "scheduled"


def test_generate_explanation_summary_section_present_for_every_target_type() -> None:
    edge_id = _new_bare_edge()
    opportunity_id = _new_bare_opportunity()
    task_id = _new_bare_task()
    for target_type, target_id in (
        ("edge", edge_id),
        ("opportunity", opportunity_id),
        ("research_task", task_id),
    ):
        explanation = generate_explanation(target_type=target_type, target_id=target_id, at=_NOW)  # type: ignore[arg-type]
        section_types = {
            s.section_type
            for s in list_sections_for_explanation(explanation.explanation_id)
        }
        assert "summary" in section_types
        assert "confidence" in section_types


def test_generate_explanation_evidence_rows_snapshot_caller_supplied_scores() -> None:
    edge_id = _new_bare_edge()
    explanation = generate_explanation(
        target_type="edge",
        target_id=edge_id,
        at=_NOW,
        evidence=[
            EvidenceInput(
                analysis_type="cointegration",
                analysis_reference="ref-x",
                contribution_score=D("0.42"),
            )
        ],
    )
    rows = list_evidence_for_explanation(explanation.explanation_id)
    assert len(rows) == 1
    assert rows[0].contribution_score == D("0.42")
