"""`research.autonomous_orchestrator.queue_management` tests --
`compute_priority_score`, `compute_queue`, `schedule_task`,
`archive_task`. Requires a real Postgres with migrations applied.

Deliberately keeps most tasks edge-only (no `opportunity_id`) --
`opportunity_rank` then contributes `0` (a legitimate, fast path) --
since the shared persistent test database has accumulated hundreds of
opportunities across every prior milestone's own test runs, making
`list_current_rankings()` genuinely expensive. Only a handful of
dedicated tests below actually rank a real opportunity.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.autonomous_orchestrator.lifecycle import (
    ResearchTaskLifecycleError,
)
from aurum_core.research.autonomous_orchestrator.queue_management import (
    archive_task,
    compute_priority_score,
    compute_queue,
    count_historical_failures,
    schedule_task,
)
from aurum_core.research.autonomous_orchestrator.repository import (
    assemble_research_task,
    list_queue_snapshots_for_task,
    list_research_task_history,
)
from aurum_core.research.autonomous_orchestrator.scheduling import (
    ResearchTaskPriorityParameters,
)
from aurum_core.research.autonomous_orchestrator.tasks import register_task
from aurum_core.research.edge_lifecycle import add_edge_evidence, register_edge
from aurum_core.research.edge_lifecycle import (
    record_health_evaluation as record_edge_health,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "task-auto-qm-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_bare_task(*, task_type: str = "analytics_refresh", at: datetime = _NOW) -> str:
    task_id = _id()
    register_task(research_task_id=task_id, task_type=task_type, at=at)
    return task_id


def _new_edge_with_health(
    *,
    confidence: Decimal | None = None,
    stability: Decimal | None = None,
    health_at: datetime = _NOW,
) -> str:
    resolved_confidence = confidence if confidence is not None else D("0.5")
    resolved_stability = stability if stability is not None else D("0.5")
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=health_at)
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="r1",
        at=health_at,
    )
    record_edge_health(
        edge_id=edge_id,
        confidence=resolved_confidence,
        stability=resolved_stability,
        regime_consistency=D("0.5"),
        at=health_at,
    )
    return edge_id


# --- compute_priority_score -------------------------------------------------


def test_compute_priority_score_bare_task_is_zero() -> None:
    task_id = _new_bare_task()
    task = assemble_research_task(task_id)
    score = compute_priority_score(task=task, at=_NOW)
    assert score == D(0)


def test_compute_priority_score_reads_edge_health_directly() -> None:
    edge_id = _new_edge_with_health(confidence=D("0.9"), stability=D("0.9"))
    task_id = _id()
    task = register_task(
        research_task_id=task_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    score = compute_priority_score(task=task, at=_NOW)
    assert score > D(0)


def test_compute_priority_score_regime_change_contributes() -> None:
    task_id = _new_bare_task()
    task = assemble_research_task(task_id)
    without = compute_priority_score(task=task, at=_NOW, regime_changed=False)
    with_change = compute_priority_score(task=task, at=_NOW, regime_changed=True)
    assert with_change > without
    assert (
        with_change - without
        == ResearchTaskPriorityParameters().weights["regime_change"]
    )


def test_compute_priority_score_bounded_in_zero_one() -> None:
    edge_id = _new_edge_with_health(confidence=D("0.1"), stability=D("0.1"))
    task_id = _id()
    task = register_task(
        research_task_id=task_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    score = compute_priority_score(task=task, at=_NOW, regime_changed=True)
    assert D(0) <= score <= D(1)


def test_compute_priority_score_worked_example_matches_manual_computation() -> None:
    created_at = _NOW - timedelta(days=90)
    edge_id = _new_edge_with_health(
        confidence=D("0.8"),
        stability=D("0.6"),
        health_at=created_at + timedelta(days=45),
    )
    task_id = _id()
    task = register_task(
        research_task_id=task_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    params = ResearchTaskPriorityParameters()
    score = compute_priority_score(task=task, at=_NOW, params=params)

    from aurum_core.research.edge_lifecycle import get_latest_edge_health

    health = get_latest_edge_health(edge_id)
    assert health is not None
    manual_edge_health_urgency = D(1) - health.health_score
    manual_validation_age_urgency = min(
        D(1),
        (_NOW - health.last_validation).days / params.validation_age_reference_days,
    )
    # opportunity_rank=0 (no opportunity_id), regime_change=0 (default
    # False), historical_failure_count=0 (no prior executions).
    manual_score = (
        params.weights["edge_health"] * manual_edge_health_urgency
        + params.weights["validation_age"] * manual_validation_age_urgency
        + params.weights["evidence_freshness"] * manual_validation_age_urgency
    )
    assert score == manual_score


# --- count_historical_failures -------------------------------------------------


def test_count_historical_failures_zero_when_no_edge_id() -> None:
    assert count_historical_failures(edge_id=None, exclude_research_task_id="x") == 0


def test_count_historical_failures_zero_when_no_executions() -> None:
    edge_id = _new_edge_with_health()
    assert count_historical_failures(edge_id=edge_id, exclude_research_task_id="x") == 0


# --- compute_queue -------------------------------------------------


def test_compute_queue_includes_a_freshly_registered_task() -> None:
    task_id = _new_bare_task()
    entries = compute_queue(at=_NOW)
    assert task_id in [e.research_task_id for e in entries]


def test_compute_queue_excludes_non_queued_tasks() -> None:
    task_id = _new_bare_task()
    schedule_task(research_task_id=task_id, at=_NOW)
    entries = compute_queue(at=_NOW)
    assert task_id not in [e.research_task_id for e in entries]


def test_compute_queue_orders_by_priority_score_descending() -> None:
    low_id = _new_bare_task()
    high_edge = _new_edge_with_health(confidence=D("0.01"), stability=D("0.01"))
    high_id = _id()
    register_task(
        research_task_id=high_id, task_type="edge_review", at=_NOW, edge_id=high_edge
    )
    entries = compute_queue(at=_NOW)
    ids_in_order = [
        e.research_task_id for e in entries if e.research_task_id in (low_id, high_id)
    ]
    assert ids_in_order == [high_id, low_id]


def test_compute_queue_tie_break_by_research_task_id_ascending() -> None:
    # Deliberately distinct task_types (not sharing a supersession key)
    # so both tasks genuinely coexist in "queued" status -- both bare
    # (no edge_id/opportunity_id), so both score exactly 0 and the
    # research_task_id tie-break alone decides their relative order.
    task_a = "aaa-" + uuid4().hex[:8]
    task_b = "zzz-" + uuid4().hex[:8]
    register_task(research_task_id=task_b, task_type="analytics_refresh", at=_NOW)
    register_task(research_task_id=task_a, task_type="research_archive", at=_NOW)
    entries = compute_queue(at=_NOW)
    positions = {e.research_task_id: e.queue_position for e in entries}
    assert positions[task_a] < positions[task_b]


def test_compute_queue_writes_fresh_snapshot_each_pass() -> None:
    task_id = _new_bare_task()
    compute_queue(at=_NOW)
    compute_queue(at=_NOW + timedelta(seconds=1))
    snapshots = list_queue_snapshots_for_task(task_id)
    assert len(snapshots) == 2
    assert snapshots[0].research_queue_id != snapshots[1].research_queue_id


def test_compute_queue_queue_version_increments_across_passes() -> None:
    task_a = _new_bare_task()
    first_pass = compute_queue(at=_NOW)
    first_version = next(
        e.queue_version for e in first_pass if e.research_task_id == task_a
    )

    task_b = _new_bare_task()
    second_pass = compute_queue(at=_NOW + timedelta(seconds=1))
    second_version = next(
        e.queue_version for e in second_pass if e.research_task_id == task_b
    )
    assert second_version > first_version


def test_compute_queue_returns_empty_tuple_type_when_nothing_new() -> None:
    result = compute_queue(at=_NOW)
    assert isinstance(result, tuple)


def test_compute_queue_task_type_denormalized() -> None:
    task_id = _new_bare_task(task_type="revalidation")
    entries = compute_queue(at=_NOW)
    entry = next(e for e in entries if e.research_task_id == task_id)
    assert entry.task_type == "revalidation"


# --- schedule_task -------------------------------------------------


def test_schedule_task_advances_status_to_scheduled() -> None:
    task_id = _new_bare_task()
    schedule_task(research_task_id=task_id, at=_NOW)
    assert assemble_research_task(task_id).status == "scheduled"


def test_schedule_task_fires_research_task_scheduled_event() -> None:
    task_id = _new_bare_task()
    schedule = schedule_task(research_task_id=task_id, at=_NOW)
    history = list_research_task_history(task_id)
    scheduled_events = [h for h in history if h.kind == "ResearchTaskScheduled"]
    assert len(scheduled_events) == 1
    assert scheduled_events[0].payload == {
        "research_schedule_id": schedule.research_schedule_id
    }


def test_schedule_task_recomputes_priority_fresh() -> None:
    task_id = _new_bare_task()
    schedule = schedule_task(research_task_id=task_id, at=_NOW, regime_changed=True)
    assert (
        schedule.priority_score
        == ResearchTaskPriorityParameters().weights["regime_change"]
    )


def test_schedule_task_queue_position_none_without_prior_queue_pass() -> None:
    task_id = _new_bare_task()
    schedule = schedule_task(research_task_id=task_id, at=_NOW)
    assert schedule.queue_position is None


def test_schedule_task_queue_position_populated_after_queue_pass() -> None:
    task_id = _new_bare_task()
    compute_queue(at=_NOW)
    schedule = schedule_task(research_task_id=task_id, at=_NOW + timedelta(seconds=1))
    assert schedule.queue_position is not None


def test_schedule_task_raises_lookup_error_for_unknown_task() -> None:
    with pytest.raises(LookupError):
        schedule_task(research_task_id=_id("unknown"), at=_NOW)


def test_schedule_task_rejects_non_queued_task() -> None:
    task_id = _new_bare_task()
    schedule_task(research_task_id=task_id, at=_NOW)
    with pytest.raises(ResearchTaskLifecycleError):
        schedule_task(research_task_id=task_id, at=_NOW + timedelta(seconds=1))


def test_schedule_task_supersedes_prior_current_task_for_same_key() -> None:
    edge_id = _new_edge_with_health()
    first_id = _id()
    register_task(
        research_task_id=first_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    second_id = _id()
    register_task(
        research_task_id=second_id,
        task_type="edge_review",
        at=_NOW + timedelta(seconds=1),
        edge_id=edge_id,
    )
    # first_id is already superseded by register_task's own supersession
    # -- scheduling second_id must not error on an already-superseded
    # first_id (get_current_task_for_key naturally excludes it).
    schedule_task(research_task_id=second_id, at=_NOW + timedelta(seconds=2))
    assert assemble_research_task(first_id).status == "superseded"


def test_schedule_task_generates_id_when_none_supplied() -> None:
    task_id = _new_bare_task()
    schedule = schedule_task(research_task_id=task_id, at=_NOW)
    assert schedule.research_schedule_id


# --- archive_task -------------------------------------------------


@pytest.mark.parametrize("status_setup", ["queued", "scheduled"])
def test_archive_task_legal_from_non_terminal_status(status_setup: str) -> None:
    task_id = _new_bare_task()
    if status_setup == "scheduled":
        schedule_task(research_task_id=task_id, at=_NOW)
    assert assemble_research_task(task_id).status == status_setup
    archived = archive_task(
        research_task_id=task_id, at=_NOW, reason="no longer relevant"
    )
    assert archived.status == "archived"


def test_archive_task_illegal_from_archived() -> None:
    task_id = _new_bare_task()
    archive_task(research_task_id=task_id, at=_NOW, reason="first")
    with pytest.raises(ResearchTaskLifecycleError):
        archive_task(research_task_id=task_id, at=_NOW, reason="second")


def test_archive_task_rejects_blank_reason() -> None:
    task_id = _new_bare_task()
    with pytest.raises(ValueError, match="reason"):
        archive_task(research_task_id=task_id, at=_NOW, reason=" ")


def test_archive_task_fires_research_task_archived_event_with_reason_payload() -> None:
    task_id = _new_bare_task()
    archive_task(research_task_id=task_id, at=_NOW, reason="stale")
    history = list_research_task_history(task_id)
    archived_events = [h for h in history if h.kind == "ResearchTaskArchived"]
    assert len(archived_events) == 1
    assert archived_events[0].payload == {"reason": "stale"}


def test_archive_task_raises_lookup_error_for_unknown_task() -> None:
    with pytest.raises(LookupError):
        archive_task(research_task_id=_id("unknown"), at=_NOW, reason="x")


def test_archive_task_legal_from_completed() -> None:
    edge_id = _new_edge_with_health()
    task_id = _id()
    register_task(
        research_task_id=task_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    schedule_task(research_task_id=task_id, at=_NOW)
    from aurum_core.research.autonomous_orchestrator.execution import (
        complete_task_execution,
        start_task_execution,
    )

    start_task_execution(research_task_id=task_id, at=_NOW)
    complete_task_execution(
        research_task_id=task_id, at=_NOW + timedelta(minutes=1), outcome="success"
    )
    archived = archive_task(
        research_task_id=task_id, at=_NOW + timedelta(minutes=2), reason="done"
    )
    assert archived.status == "archived"


def test_archive_task_legal_from_running() -> None:
    edge_id = _new_edge_with_health()
    task_id = _id()
    register_task(
        research_task_id=task_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    schedule_task(research_task_id=task_id, at=_NOW)
    from aurum_core.research.autonomous_orchestrator.execution import (
        start_task_execution,
    )

    start_task_execution(research_task_id=task_id, at=_NOW)
    archived = archive_task(
        research_task_id=task_id, at=_NOW + timedelta(minutes=1), reason="x"
    )
    assert archived.status == "archived"


# --- dedicated opportunity-rank integration tests -------------------------------------------------


def test_compute_priority_score_opportunity_rank_reads_real_rank() -> None:
    from aurum_core.research.opportunity_ranking import (
        evaluate_opportunity,
        rank_opportunities,
        register_opportunity,
    )

    edge_id = _new_edge_with_health(confidence=D("0.9"), stability=D("0.9"))
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    rank_opportunities(at=_NOW)

    task_id = _id()
    task = register_task(
        research_task_id=task_id,
        task_type="opportunity_review",
        at=_NOW,
        opportunity_id=opportunity_id,
    )
    score = compute_priority_score(task=task, at=_NOW)
    assert score > D(0)


def test_compute_priority_score_evidence_freshness_reads_real_evidence() -> None:
    created_at = _NOW - timedelta(days=90)
    edge_id = _new_edge_with_health(health_at=created_at + timedelta(days=1))
    task_id = _id()
    task = register_task(
        research_task_id=task_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    params = ResearchTaskPriorityParameters(
        weights={
            "opportunity_rank": D(0),
            "edge_health": D(0),
            "validation_age": D(0),
            "evidence_freshness": D(1),
            "regime_change": D(0),
            "historical_failure_count": D(0),
        }
    )
    score = compute_priority_score(task=task, at=_NOW, params=params)
    assert score > D(0)


def test_compute_priority_score_opportunity_rank_zero_when_not_ranked() -> None:
    from aurum_core.research.opportunity_ranking import register_opportunity

    edge_id = _new_edge_with_health()
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    # never evaluated/ranked
    task_id = _id()
    task = register_task(
        research_task_id=task_id,
        task_type="opportunity_review",
        at=_NOW,
        opportunity_id=opportunity_id,
    )
    score_without_edge_signal = compute_priority_score(
        task=task,
        at=_NOW,
        params=ResearchTaskPriorityParameters(
            weights={
                "opportunity_rank": D(1),
                "edge_health": D(0),
                "validation_age": D(0),
                "evidence_freshness": D(0),
                "regime_change": D(0),
                "historical_failure_count": D(0),
            }
        ),
    )
    assert score_without_edge_signal == D(0)
