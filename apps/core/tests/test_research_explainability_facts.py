"""`research.explainability.facts` tests. Requires a real Postgres with
migrations applied. Every `gather_*_facts` function is the sole point
of contact with the corresponding sibling -- read-only, never a mutator
(ADR-0049 Context).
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
    add_edge_evidence,
    record_health_evaluation,
    register_edge,
)
from aurum_core.research.explainability.facts import (
    gather_edge_facts,
    gather_opportunity_facts,
    gather_research_task_facts,
)
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "facts-test") -> str:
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


def _new_bare_opportunity() -> tuple[str, str]:
    edge_id = _new_healthy_edge()
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    return edge_id, opportunity_id


def _new_ranked_opportunity() -> tuple[str, str]:
    edge_id, opportunity_id = _new_bare_opportunity()
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    rank_opportunities(at=_NOW)
    return edge_id, opportunity_id


def _new_bare_task() -> str:
    edge_id = _new_bare_edge()
    task_id = _id("task")
    register_task(
        research_task_id=task_id, task_type="validation", at=_NOW, edge_id=edge_id
    )
    return task_id


def _new_executed_task() -> str:
    task_id = _new_bare_task()
    schedule_task(research_task_id=task_id, at=_NOW)
    start_task_execution(research_task_id=task_id, at=_NOW + timedelta(seconds=1))
    complete_task_execution(
        research_task_id=task_id,
        at=_NOW + timedelta(minutes=1),
        outcome="success",
    )
    return task_id


# --- gather_edge_facts -------------------------------------------------


def test_gather_edge_facts_raises_lookup_error_for_unknown_edge() -> None:
    with pytest.raises(LookupError):
        gather_edge_facts(_id("unknown-edge"))


def test_gather_edge_facts_returns_edge_with_no_health_or_evidence() -> None:
    edge_id = _new_bare_edge()
    facts = gather_edge_facts(edge_id)
    assert facts.edge.edge_id == edge_id
    assert facts.health is None
    assert facts.evidence == ()
    assert len(facts.events) >= 1


def test_gather_edge_facts_returns_latest_health() -> None:
    edge_id = _new_healthy_edge()
    facts = gather_edge_facts(edge_id)
    assert facts.health is not None
    assert facts.health.confidence == D("0.8")


def test_gather_edge_facts_returns_recorded_evidence() -> None:
    edge_id = _new_bare_edge()
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="ref-1",
        at=_NOW,
    )
    add_edge_evidence(
        edge_id=edge_id, analysis_type="regime", analysis_reference="ref-2", at=_NOW
    )
    facts = gather_edge_facts(edge_id)
    assert len(facts.evidence) == 2
    assert {e.analysis_reference for e in facts.evidence} == {"ref-1", "ref-2"}


def test_gather_edge_facts_events_include_registration() -> None:
    edge_id = _new_bare_edge()
    facts = gather_edge_facts(edge_id)
    assert any(event.kind == "EdgeRegistered" for event in facts.events)


# --- gather_opportunity_facts -------------------------------------------------


def test_gather_opportunity_facts_raises_lookup_error_for_unknown_opportunity() -> None:
    with pytest.raises(LookupError):
        gather_opportunity_facts(_id("unknown-opp"))


def test_gather_opportunity_facts_returns_opportunity_with_no_score_or_ranking() -> (
    None
):
    _, opportunity_id = _new_bare_opportunity()
    facts = gather_opportunity_facts(opportunity_id)
    assert facts.opportunity.opportunity_id == opportunity_id
    assert facts.score is None
    assert facts.ranking is None
    assert len(facts.events) >= 1


def test_gather_opportunity_facts_returns_score_after_evaluation() -> None:
    _, opportunity_id = _new_bare_opportunity()
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    facts = gather_opportunity_facts(opportunity_id)
    assert facts.score is not None
    assert facts.score.opportunity_id == opportunity_id
    assert facts.ranking is None


def test_gather_opportunity_facts_returns_ranking_after_ranking_pass() -> None:
    _, opportunity_id = _new_ranked_opportunity()
    facts = gather_opportunity_facts(opportunity_id)
    assert facts.ranking is not None
    assert facts.ranking.opportunity_id == opportunity_id
    assert facts.ranking.rank >= 1


def test_gather_opportunity_facts_events_include_creation() -> None:
    _, opportunity_id = _new_bare_opportunity()
    facts = gather_opportunity_facts(opportunity_id)
    assert any(event.kind == "OpportunityCreated" for event in facts.events)


# --- gather_research_task_facts -------------------------------------------------


def test_gather_research_task_facts_raises_lookup_error_for_unknown_task() -> None:
    with pytest.raises(LookupError):
        gather_research_task_facts(_id("unknown-task"))


def test_gather_research_task_facts_returns_task_with_no_schedule_or_execution() -> (
    None
):
    task_id = _new_bare_task()
    facts = gather_research_task_facts(task_id)
    assert facts.task.research_task_id == task_id
    assert facts.schedule is None
    assert facts.execution is None
    assert len(facts.history) >= 1


def test_gather_research_task_facts_returns_schedule_after_scheduling() -> None:
    task_id = _new_bare_task()
    schedule_task(research_task_id=task_id, at=_NOW)
    facts = gather_research_task_facts(task_id)
    assert facts.schedule is not None
    assert facts.schedule.research_task_id == task_id
    assert facts.execution is None


def test_gather_research_task_facts_returns_execution_after_completion() -> None:
    task_id = _new_executed_task()
    facts = gather_research_task_facts(task_id)
    assert facts.execution is not None
    assert facts.execution.outcome == "success"


def test_gather_research_task_facts_history_includes_created_event() -> None:
    task_id = _new_bare_task()
    facts = gather_research_task_facts(task_id)
    assert any(event.kind == "ResearchTaskCreated" for event in facts.history)


# --- additional coverage -------------------------------------------------


def test_gather_edge_facts_edge_field_matches_registered_type() -> None:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="cointegration", at=_NOW)
    facts = gather_edge_facts(edge_id)
    assert facts.edge.edge_type == "cointegration"


def test_gather_opportunity_facts_opportunity_references_correct_edge() -> None:
    edge_id, opportunity_id = _new_bare_opportunity()
    facts = gather_opportunity_facts(opportunity_id)
    assert facts.opportunity.edge_id == edge_id


def test_gather_research_task_facts_task_references_correct_edge() -> None:
    edge_id = _new_bare_edge()
    task_id = _id("task")
    register_task(
        research_task_id=task_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    facts = gather_research_task_facts(task_id)
    assert facts.task.edge_id == edge_id


def test_gather_edge_facts_evidence_empty_tuple_when_none_recorded() -> None:
    edge_id = _new_bare_edge()
    facts = gather_edge_facts(edge_id)
    assert isinstance(facts.evidence, tuple)
    assert len(facts.evidence) == 0


def test_gather_research_task_facts_schedule_and_execution_independent_of_evidence() -> (
    None
):
    task_id = _new_executed_task()
    facts = gather_research_task_facts(task_id)
    assert facts.schedule is not None
    assert facts.execution is not None
    assert facts.schedule.research_task_id == task_id
    assert facts.execution.research_task_id == task_id
