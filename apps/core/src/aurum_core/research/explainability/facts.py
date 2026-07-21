"""Fact-gathering for each of the three supported target types (`docs/65`
§5.2, ADR-0049) -- every function here calls only `assemble_*`/`get_*`/
`list_*` on the corresponding sibling, never a mutator. This is the
structural expression of "explanations describe decisions, they never
make them": `generate_explanation` reads through exactly one of these
three functions and never touches `edge_lifecycle`/`opportunity_ranking`/
`autonomous_orchestrator` anywhere else.

Raises `LookupError` (via the underlying `assemble_*` call) if the
target does not exist -- the same "reject, never silently substitute"
discipline every prior milestone's own registration entry point uses.
"""

from dataclasses import dataclass

from aurum_core.research import (
    autonomous_orchestrator,
    edge_lifecycle,
    opportunity_ranking,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeFacts:
    edge: edge_lifecycle.Edge
    health: edge_lifecycle.EdgeHealth | None
    evidence: tuple[edge_lifecycle.EdgeEvidence, ...]
    events: tuple[edge_lifecycle.EdgeLifecycleEvent, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityFacts:
    opportunity: opportunity_ranking.Opportunity
    score: opportunity_ranking.OpportunityScore | None
    ranking: opportunity_ranking.OpportunityRanking | None
    events: tuple[opportunity_ranking.OpportunityLifecycleEvent, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTaskFacts:
    task: autonomous_orchestrator.ResearchTask
    schedule: autonomous_orchestrator.ResearchSchedule | None
    execution: autonomous_orchestrator.ResearchExecution | None
    history: tuple[autonomous_orchestrator.ResearchExecutionHistory, ...]


def gather_edge_facts(edge_id: str) -> EdgeFacts:
    edge = edge_lifecycle.assemble_edge(edge_id)
    return EdgeFacts(
        edge=edge,
        health=edge_lifecycle.get_latest_edge_health(edge_id),
        evidence=edge_lifecycle.list_edge_evidence(edge_id),
        events=edge_lifecycle.list_edge_lifecycle_events(edge_id),
    )


def gather_opportunity_facts(opportunity_id: str) -> OpportunityFacts:
    opportunity = opportunity_ranking.assemble_opportunity(opportunity_id)
    return OpportunityFacts(
        opportunity=opportunity,
        score=opportunity_ranking.get_opportunity_score_for_opportunity(opportunity_id),
        ranking=opportunity_ranking.get_latest_ranking_for_opportunity(opportunity_id),
        events=opportunity_ranking.list_opportunity_lifecycle_events(opportunity_id),
    )


def gather_research_task_facts(research_task_id: str) -> ResearchTaskFacts:
    task = autonomous_orchestrator.assemble_research_task(research_task_id)
    return ResearchTaskFacts(
        task=task,
        schedule=autonomous_orchestrator.get_schedule_for_task(research_task_id),
        execution=autonomous_orchestrator.get_execution_for_task(research_task_id),
        history=autonomous_orchestrator.list_research_task_history(research_task_id),
    )
