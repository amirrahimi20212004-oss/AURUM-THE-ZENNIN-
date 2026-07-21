"""Deterministic section-content builders (`docs/65` §5.3, ADR-0049).
Every function here is pure -- takes already-gathered facts, returns a
`dict[str, str]` (the same Decimal-as-string-in-JSONB convention every
other module's `components`/event `payload` already uses) -- no I/O, no
randomness, no natural-language generation. Section *applicability*
(which of these a given target type/available-fact combination actually
uses) is decided by `generation.py`, not here.

"Historical Changes" section content is deliberately not built here --
it is `comparison.comparison_to_section_content`'s own responsibility,
since it must already know `ExplanationComparison`'s shape intimately
(ADR-0049 Context).
"""

from collections.abc import Sequence
from decimal import Decimal

from aurum_core.research.autonomous_orchestrator import (
    ResearchExecution,
    ResearchSchedule,
    ResearchTask,
)
from aurum_core.research.edge_lifecycle import Edge, EdgeHealth
from aurum_core.research.opportunity_ranking import (
    Opportunity,
    OpportunityRanking,
    OpportunityScore,
)

APPLICABLE_OPTIONAL_SECTIONS: dict[str, frozenset[str]] = {
    "edge": frozenset({"evidence", "health", "historical_changes"}),
    "opportunity": frozenset({"evidence", "health", "ranking", "historical_changes"}),
    "research_task": frozenset({"evidence", "scheduling", "historical_changes"}),
}
"""`docs/65` §9.1: the applicable-section universe used both to decide
which sections `generate_explanation` may build for a target type and
as `Confidence`'s own per-target-type denominator."""


def build_edge_summary_section(edge: Edge) -> dict[str, str]:
    return {
        "target_type": "edge",
        "target_id": edge.edge_id,
        "target_status": edge.status,
        "text": (
            f"Edge {edge.edge_id} ({edge.edge_type}) is currently "
            f"'{edge.status}'. Registered {edge.created_at.isoformat()}."
        ),
    }


def build_opportunity_summary_section(opportunity: Opportunity) -> dict[str, str]:
    return {
        "target_type": "opportunity",
        "target_id": opportunity.opportunity_id,
        "target_status": opportunity.status,
        "text": (
            f"Opportunity {opportunity.opportunity_id} (edge "
            f"{opportunity.edge_id}) is currently '{opportunity.status}'. "
            f"Created {opportunity.created_at.isoformat()}."
        ),
    }


def build_research_task_summary_section(task: ResearchTask) -> dict[str, str]:
    return {
        "target_type": "research_task",
        "target_id": task.research_task_id,
        "target_status": task.status,
        "text": (
            f"Research task {task.research_task_id} ({task.task_type}) is "
            f"currently '{task.status}'. Created {task.created_at.isoformat()}."
        ),
    }


def build_edge_health_section(health: EdgeHealth) -> dict[str, str]:
    return {
        "health_score": str(health.health_score),
        "confidence": str(health.confidence),
        "stability": str(health.stability),
        "durability": str(health.durability),
        "regime_consistency": str(health.regime_consistency),
        "supporting_evidence_count": str(health.supporting_evidence_count),
        "health_version": str(health.version),
    }


def build_opportunity_health_section(score: OpportunityScore) -> dict[str, str]:
    content = {"overall_score": str(score.overall_score)}
    for key, value in score.components.items():
        content[f"component_{key}"] = str(value)
    return content


def build_ranking_section(ranking: OpportunityRanking) -> dict[str, str]:
    return {
        "rank": str(ranking.rank),
        "overall_score": str(ranking.overall_score),
        "confidence": str(ranking.confidence),
        "ranking_version": str(ranking.ranking_version),
    }


def build_scheduling_section(
    schedule: ResearchSchedule | None, execution: ResearchExecution | None
) -> dict[str, str]:
    content: dict[str, str] = {}
    if schedule is not None:
        content["priority_score"] = str(schedule.priority_score)
        content["queue_position"] = (
            str(schedule.queue_position) if schedule.queue_position is not None else ""
        )
        content["scheduled_at"] = schedule.scheduled_at.isoformat()
    if execution is not None:
        content["execution_outcome"] = execution.outcome
        content["execution_duration_seconds"] = str(execution.duration_seconds)
    return content


def build_evidence_section(
    evidence: Sequence[tuple[str, str, Decimal]],
) -> dict[str, str]:
    """`docs/65` §1: "What evidence contributed most?" -- the top entry
    by `contribution_score`, ties broken by insertion order (`sorted` is
    stable). `evidence` is `(analysis_type, analysis_reference,
    contribution_score)` triples."""
    ordered = sorted(evidence, key=lambda item: item[2], reverse=True)
    top_type, top_reference, top_score = ordered[0]
    return {
        "evidence_count": str(len(ordered)),
        "top_analysis_type": top_type,
        "top_analysis_reference": top_reference,
        "top_contribution_score": str(top_score),
    }


def build_confidence_section(
    *,
    present_optional_sections: frozenset[str],
    applicable_optional_sections: frozenset[str],
) -> dict[str, str]:
    """`docs/65` §9.1: a closed-form completeness ratio against only the
    sections structurally applicable to this target type -- never a
    fixed universal denominator (ADR-0049 Context)."""
    if not applicable_optional_sections:
        confidence_score = Decimal(1)
    else:
        present = present_optional_sections & applicable_optional_sections
        confidence_score = Decimal(len(present)) / Decimal(
            len(applicable_optional_sections)
        )
    return {
        "confidence_score": str(confidence_score),
        "sections_present": str(len(present_optional_sections)),
        "sections_applicable": str(len(applicable_optional_sections)),
    }
