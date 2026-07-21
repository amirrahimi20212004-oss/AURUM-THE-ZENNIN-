"""`research.explainability.sections` tests -- pure, no database
required. Every builder takes an already-constructed sibling value
object directly, so fixtures are built in-memory without touching any
repository (`docs/65` §5.3, ADR-0049)."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.research.autonomous_orchestrator import (
    ResearchExecution,
    ResearchSchedule,
    ResearchTask,
)
from aurum_core.research.edge_lifecycle import Edge, EdgeHealth
from aurum_core.research.explainability.sections import (
    APPLICABLE_OPTIONAL_SECTIONS,
    build_confidence_section,
    build_edge_health_section,
    build_edge_summary_section,
    build_evidence_section,
    build_opportunity_health_section,
    build_opportunity_summary_section,
    build_ranking_section,
    build_research_task_summary_section,
    build_scheduling_section,
)
from aurum_core.research.opportunity_ranking import (
    Opportunity,
    OpportunityRanking,
    OpportunityScore,
)

_NOW = datetime(2026, 1, 1, tzinfo=UTC)
D = Decimal


def _edge(status: str = "active") -> Edge:
    return Edge(
        edge_id="edge-1",
        edge_type="correlation",
        regime_context=None,
        status=status,  # type: ignore[arg-type]
        created_at=_NOW,
    )


def _edge_health() -> EdgeHealth:
    return EdgeHealth(
        edge_health_id="health-1",
        edge_id="edge-1",
        health_score=D("0.7"),
        confidence=D("0.8"),
        stability=D("0.6"),
        durability=D("0.5"),
        regime_consistency=D("0.9"),
        supporting_evidence_count=3,
        last_validation=_NOW,
        version=1,
        created_at=_NOW,
    )


def _opportunity(status: str = "ranked") -> Opportunity:
    return Opportunity(
        opportunity_id="opp-1",
        edge_id="edge-1",
        regime_context=None,
        status=status,  # type: ignore[arg-type]
        created_at=_NOW,
    )


def _opportunity_score() -> OpportunityScore:
    return OpportunityScore(
        opportunity_score_id="score-1",
        opportunity_id="opp-1",
        components={"edge_health": D("0.7"), "evidence_count": D("0.3")},
        weights={"edge_health": D("0.6"), "evidence_count": D("0.4")},
        overall_score=D("0.55"),
        created_at=_NOW,
    )


def _opportunity_ranking() -> OpportunityRanking:
    return OpportunityRanking(
        opportunity_ranking_id="rank-1",
        opportunity_id="opp-1",
        edge_id="edge-1",
        rank=3,
        overall_score=D("0.55"),
        confidence=D("0.8"),
        ranking_version=2,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )


def _task(status: str = "scheduled") -> ResearchTask:
    return ResearchTask(
        research_task_id="task-1",
        task_type="validation",
        edge_id="edge-1",
        opportunity_id=None,
        status=status,  # type: ignore[arg-type]
        created_at=_NOW,
    )


def _schedule() -> ResearchSchedule:
    return ResearchSchedule(
        research_schedule_id="sched-1",
        research_task_id="task-1",
        priority_score=D("0.42"),
        queue_position=5,
        scheduled_at=_NOW,
        created_at=_NOW,
    )


def _execution(outcome: str = "success") -> ResearchExecution:
    return ResearchExecution(
        research_execution_id="exec-1",
        research_task_id="task-1",
        started_at=_NOW,
        completed_at=_NOW,
        duration_seconds=D("12.5"),
        outcome=outcome,
        failure_reason=None,
        created_at=_NOW,
    )


# --- summary sections -------------------------------------------------


def test_build_edge_summary_section_contains_target_identity() -> None:
    content = build_edge_summary_section(_edge())
    assert content["target_type"] == "edge"
    assert content["target_id"] == "edge-1"
    assert content["target_status"] == "active"
    assert "edge-1" in content["text"]
    assert "correlation" in content["text"]


def test_build_opportunity_summary_section_contains_target_identity() -> None:
    content = build_opportunity_summary_section(_opportunity())
    assert content["target_type"] == "opportunity"
    assert content["target_id"] == "opp-1"
    assert content["target_status"] == "ranked"
    assert "opp-1" in content["text"]
    assert "edge-1" in content["text"]


def test_build_research_task_summary_section_contains_target_identity() -> None:
    content = build_research_task_summary_section(_task())
    assert content["target_type"] == "research_task"
    assert content["target_id"] == "task-1"
    assert content["target_status"] == "scheduled"
    assert "task-1" in content["text"]
    assert "validation" in content["text"]


def test_summary_sections_are_all_strings() -> None:
    for content in (
        build_edge_summary_section(_edge()),
        build_opportunity_summary_section(_opportunity()),
        build_research_task_summary_section(_task()),
    ):
        assert all(isinstance(value, str) for value in content.values())


# --- health sections -------------------------------------------------


def test_build_edge_health_section_contains_all_health_fields() -> None:
    content = build_edge_health_section(_edge_health())
    assert content["health_score"] == "0.7"
    assert content["confidence"] == "0.8"
    assert content["stability"] == "0.6"
    assert content["durability"] == "0.5"
    assert content["regime_consistency"] == "0.9"
    assert content["supporting_evidence_count"] == "3"
    assert content["health_version"] == "1"


def test_build_opportunity_health_section_contains_overall_score_and_components() -> (
    None
):
    content = build_opportunity_health_section(_opportunity_score())
    assert content["overall_score"] == "0.55"
    assert content["component_edge_health"] == "0.7"
    assert content["component_evidence_count"] == "0.3"


def test_build_opportunity_health_section_handles_empty_components() -> None:
    score = OpportunityScore(
        opportunity_score_id="score-2",
        opportunity_id="opp-1",
        components={},
        weights={},
        overall_score=D("0"),
        created_at=_NOW,
    )
    content = build_opportunity_health_section(score)
    assert content == {"overall_score": "0"}


# --- ranking section -------------------------------------------------


def test_build_ranking_section_contains_all_ranking_fields() -> None:
    content = build_ranking_section(_opportunity_ranking())
    assert content["rank"] == "3"
    assert content["overall_score"] == "0.55"
    assert content["confidence"] == "0.8"
    assert content["ranking_version"] == "2"


# --- scheduling section -------------------------------------------------


def test_build_scheduling_section_with_schedule_only() -> None:
    content = build_scheduling_section(_schedule(), None)
    assert content["priority_score"] == "0.42"
    assert content["queue_position"] == "5"
    assert "scheduled_at" in content
    assert "execution_outcome" not in content


def test_build_scheduling_section_with_execution_only() -> None:
    content = build_scheduling_section(None, _execution())
    assert content["execution_outcome"] == "success"
    assert content["execution_duration_seconds"] == "12.5"
    assert "priority_score" not in content


def test_build_scheduling_section_with_both() -> None:
    content = build_scheduling_section(_schedule(), _execution(outcome="failure"))
    assert content["priority_score"] == "0.42"
    assert content["execution_outcome"] == "failure"


def test_build_scheduling_section_with_neither_is_empty() -> None:
    assert build_scheduling_section(None, None) == {}


def test_build_scheduling_section_handles_none_queue_position() -> None:
    schedule = ResearchSchedule(
        research_schedule_id="sched-2",
        research_task_id="task-1",
        priority_score=D("0.1"),
        queue_position=None,
        scheduled_at=_NOW,
        created_at=_NOW,
    )
    content = build_scheduling_section(schedule, None)
    assert content["queue_position"] == ""


# --- evidence section -------------------------------------------------


def test_build_evidence_section_reports_count_and_top_contributor() -> None:
    evidence = [
        ("correlation", "ref-a", D("0.2")),
        ("cointegration", "ref-b", D("0.9")),
        ("lead_lag", "ref-c", D("0.5")),
    ]
    content = build_evidence_section(evidence)
    assert content["evidence_count"] == "3"
    assert content["top_analysis_type"] == "cointegration"
    assert content["top_analysis_reference"] == "ref-b"
    assert content["top_contribution_score"] == "0.9"


def test_build_evidence_section_single_entry() -> None:
    content = build_evidence_section([("regime", "ref-only", D("1"))])
    assert content["evidence_count"] == "1"
    assert content["top_analysis_reference"] == "ref-only"


def test_build_evidence_section_tie_break_is_stable_first_entry_wins() -> None:
    evidence = [
        ("correlation", "ref-first", D("0.5")),
        ("cointegration", "ref-second", D("0.5")),
    ]
    content = build_evidence_section(evidence)
    assert content["top_analysis_reference"] == "ref-first"


# --- confidence section -------------------------------------------------


def test_build_confidence_section_zero_of_three_applicable() -> None:
    content = build_confidence_section(
        present_optional_sections=frozenset(),
        applicable_optional_sections=frozenset(
            {"evidence", "health", "historical_changes"}
        ),
    )
    assert content["confidence_score"] == "0"
    assert content["sections_present"] == "0"
    assert content["sections_applicable"] == "3"


def test_build_confidence_section_all_applicable_present() -> None:
    applicable = frozenset({"evidence", "health", "historical_changes"})
    content = build_confidence_section(
        present_optional_sections=applicable, applicable_optional_sections=applicable
    )
    assert content["confidence_score"] == "1"


def test_build_confidence_section_partial_ratio_for_edge_shape() -> None:
    applicable = APPLICABLE_OPTIONAL_SECTIONS["edge"]
    present = frozenset({"health"})
    content = build_confidence_section(
        present_optional_sections=present, applicable_optional_sections=applicable
    )
    assert content["confidence_score"] == str(D(1) / D(3))


def test_build_confidence_section_partial_ratio_for_opportunity_shape() -> None:
    applicable = APPLICABLE_OPTIONAL_SECTIONS["opportunity"]
    present = frozenset({"health", "ranking"})
    content = build_confidence_section(
        present_optional_sections=present, applicable_optional_sections=applicable
    )
    assert content["confidence_score"] == str(D(2) / D(4))


def test_build_confidence_section_ignores_non_applicable_present_sections() -> None:
    """A present section outside the applicable universe for this target
    type (should never happen in practice, but the ratio must not exceed
    1 even if it did) does not inflate the ratio."""
    applicable = frozenset({"evidence"})
    present = frozenset({"evidence", "ranking"})
    content = build_confidence_section(
        present_optional_sections=present, applicable_optional_sections=applicable
    )
    assert content["confidence_score"] == "1"


def test_build_confidence_section_empty_applicable_universe_is_full_confidence() -> (
    None
):
    content = build_confidence_section(
        present_optional_sections=frozenset(), applicable_optional_sections=frozenset()
    )
    assert content["confidence_score"] == "1"


def test_build_confidence_section_reports_present_and_applicable_counts() -> None:
    content = build_confidence_section(
        present_optional_sections=frozenset({"evidence", "health"}),
        applicable_optional_sections=frozenset({"evidence", "health", "ranking"}),
    )
    assert content["sections_present"] == "2"
    assert content["sections_applicable"] == "3"


# --- additional summary/target-status coverage -------------------------------------------------


@pytest.mark.parametrize(
    "status",
    [
        "candidate",
        "validated",
        "active",
        "monitoring",
        "weakening",
        "under_review",
        "retired",
    ],
)
def test_build_edge_summary_section_reflects_every_edge_status(status: str) -> None:
    content = build_edge_summary_section(_edge(status=status))
    assert content["target_status"] == status
    assert status in content["text"]


@pytest.mark.parametrize(
    "status", ["pending", "evaluated", "ranked", "superseded", "archived"]
)
def test_build_opportunity_summary_section_reflects_every_opportunity_status(
    status: str,
) -> None:
    content = build_opportunity_summary_section(_opportunity(status=status))
    assert content["target_status"] == status


@pytest.mark.parametrize(
    "status", ["queued", "scheduled", "running", "completed", "superseded", "archived"]
)
def test_build_research_task_summary_section_reflects_every_task_status(
    status: str,
) -> None:
    content = build_research_task_summary_section(_task(status=status))
    assert content["target_status"] == status


def test_build_edge_health_section_handles_zero_supporting_evidence_count() -> None:
    health = EdgeHealth(
        edge_health_id="health-zero",
        edge_id="edge-1",
        health_score=D("0"),
        confidence=D("0"),
        stability=D("0"),
        durability=D("0"),
        regime_consistency=D("0"),
        supporting_evidence_count=0,
        last_validation=_NOW,
        version=1,
        created_at=_NOW,
    )
    content = build_edge_health_section(health)
    assert content["supporting_evidence_count"] == "0"


def test_build_opportunity_health_section_single_component() -> None:
    score = OpportunityScore(
        opportunity_score_id="score-single",
        opportunity_id="opp-1",
        components={"edge_health": D("1")},
        weights={"edge_health": D("1")},
        overall_score=D("1"),
        created_at=_NOW,
    )
    content = build_opportunity_health_section(score)
    assert content == {"overall_score": "1", "component_edge_health": "1"}


def test_build_ranking_section_rank_one() -> None:
    ranking = OpportunityRanking(
        opportunity_ranking_id="rank-top",
        opportunity_id="opp-1",
        edge_id="edge-1",
        rank=1,
        overall_score=D("0.99"),
        confidence=D("1"),
        ranking_version=1,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )
    content = build_ranking_section(ranking)
    assert content["rank"] == "1"


def test_build_evidence_section_many_entries_still_reports_single_top() -> None:
    evidence = [(f"type-{i}", f"ref-{i}", D(i) / D(10)) for i in range(1, 8)]
    content = build_evidence_section(evidence)
    assert content["evidence_count"] == "7"
    assert content["top_analysis_reference"] == "ref-7"


def test_build_evidence_section_zero_contribution_scores() -> None:
    evidence = [("correlation", "ref-a", D("0")), ("regime", "ref-b", D("0"))]
    content = build_evidence_section(evidence)
    assert content["top_contribution_score"] == "0"


# --- APPLICABLE_OPTIONAL_SECTIONS -------------------------------------------------


def test_applicable_optional_sections_has_exactly_three_target_types() -> None:
    assert set(APPLICABLE_OPTIONAL_SECTIONS) == {"edge", "opportunity", "research_task"}


def test_applicable_optional_sections_edge_shape() -> None:
    assert APPLICABLE_OPTIONAL_SECTIONS["edge"] == frozenset(
        {"evidence", "health", "historical_changes"}
    )


def test_applicable_optional_sections_opportunity_shape() -> None:
    assert APPLICABLE_OPTIONAL_SECTIONS["opportunity"] == frozenset(
        {"evidence", "health", "ranking", "historical_changes"}
    )


def test_applicable_optional_sections_research_task_shape() -> None:
    assert APPLICABLE_OPTIONAL_SECTIONS["research_task"] == frozenset(
        {"evidence", "scheduling", "historical_changes"}
    )


def test_applicable_optional_sections_never_include_summary_or_confidence() -> None:
    for applicable in APPLICABLE_OPTIONAL_SECTIONS.values():
        assert "summary" not in applicable
        assert "confidence" not in applicable


@pytest.mark.parametrize("target_type", ["edge", "opportunity", "research_task"])
def test_applicable_optional_sections_never_include_own_incompatible_sections(
    target_type: str,
) -> None:
    applicable = APPLICABLE_OPTIONAL_SECTIONS[target_type]
    if target_type != "opportunity":
        assert "ranking" not in applicable
    if target_type != "research_task":
        assert "scheduling" not in applicable
