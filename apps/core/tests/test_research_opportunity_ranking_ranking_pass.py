"""`research.opportunity_ranking.ranking_pass` tests --
`archive_opportunity` and `rank_opportunities`. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle import add_edge_evidence, register_edge
from aurum_core.research.edge_lifecycle import (
    record_health_evaluation as record_edge_health,
)
from aurum_core.research.opportunity_ranking.evaluation import evaluate_opportunity
from aurum_core.research.opportunity_ranking.events import record_event
from aurum_core.research.opportunity_ranking.lifecycle import OpportunityRankingError
from aurum_core.research.opportunity_ranking.opportunities import register_opportunity
from aurum_core.research.opportunity_ranking.ranking_pass import (
    archive_opportunity,
    rank_opportunities,
)
from aurum_core.research.opportunity_ranking.repository import (
    assemble_opportunity,
    insert_opportunity,
    list_opportunity_lifecycle_events,
    list_opportunity_ranking_history,
    list_ranking_snapshots,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "opp-orank-rp-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_edge_with_health(
    *, confidence: Decimal | None = None, at: datetime | None = None
) -> str:
    resolved_confidence = confidence if confidence is not None else D("0.8")
    resolved_at = at if at is not None else _NOW
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=resolved_at)
    add_edge_evidence(
        edge_id=edge_id,
        analysis_type="correlation",
        analysis_reference="r1",
        at=resolved_at,
    )
    record_edge_health(
        edge_id=edge_id,
        confidence=resolved_confidence,
        stability=D("0.7"),
        regime_consistency=D("0.6"),
        at=resolved_at,
    )
    return edge_id


def _new_evaluated_opportunity(
    *, confidence: Decimal | None = None, at: datetime | None = None
) -> str:
    resolved_at = at if at is not None else _NOW
    edge_id = _new_edge_with_health(confidence=confidence, at=resolved_at)
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=resolved_at)
    evaluate_opportunity(opportunity_id=opportunity_id, at=resolved_at)
    return opportunity_id


# --- archive_opportunity -------------------------------------------------


@pytest.mark.parametrize(
    "status_setup", ["pending", "evaluated", "ranked", "superseded"]
)
def test_archive_opportunity_legal_from_every_non_terminal_status(
    status_setup: str,
) -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    if status_setup in ("evaluated", "ranked", "superseded"):
        evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    if status_setup == "ranked":
        rank_opportunities(at=_NOW)
    if status_setup == "superseded":
        sibling_id = _id()
        register_opportunity(
            opportunity_id=sibling_id, edge_id=edge_id, at=_NOW + timedelta(seconds=1)
        )
        evaluate_opportunity(opportunity_id=sibling_id, at=_NOW + timedelta(seconds=1))
    assert assemble_opportunity(opportunity_id).status == status_setup
    archived = archive_opportunity(
        opportunity_id=opportunity_id, at=_NOW, reason="no longer relevant"
    )
    assert archived.status == "archived"


def test_archive_opportunity_illegal_from_archived() -> None:
    opportunity_id = _new_evaluated_opportunity()
    archive_opportunity(opportunity_id=opportunity_id, at=_NOW, reason="first")
    with pytest.raises(OpportunityRankingError):
        archive_opportunity(opportunity_id=opportunity_id, at=_NOW, reason="second")


def test_archive_opportunity_rejects_blank_reason() -> None:
    opportunity_id = _new_evaluated_opportunity()
    with pytest.raises(ValueError, match="reason"):
        archive_opportunity(opportunity_id=opportunity_id, at=_NOW, reason=" ")


def test_archive_opportunity_fires_opportunity_archived_event_with_reason_payload() -> (
    None
):
    opportunity_id = _new_evaluated_opportunity()
    archive_opportunity(opportunity_id=opportunity_id, at=_NOW, reason="stale evidence")
    history = list_opportunity_lifecycle_events(opportunity_id)
    archived_events = [e for e in history if e.kind == "OpportunityArchived"]
    assert len(archived_events) == 1
    assert archived_events[0].payload == {"reason": "stale evidence"}


def test_archive_opportunity_raises_lookup_error_for_unknown_opportunity() -> None:
    with pytest.raises(LookupError):
        archive_opportunity(opportunity_id=_id("unknown"), at=_NOW, reason="x")


# --- rank_opportunities: empty / basic -------------------------------------------------


def test_rank_opportunities_excludes_a_still_pending_opportunity() -> None:
    """The shared test database is persistent, so `result` cannot be
    asserted empty in isolation -- this checks the one fact that must
    hold regardless of accumulated state: a never-evaluated opportunity
    is never included in any pass."""
    edge_id = _new_edge_with_health()
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    assert assemble_opportunity(opportunity_id).status == "pending"
    result = rank_opportunities(at=_NOW)
    assert opportunity_id not in [r.opportunity_id for r in result]


def test_rank_opportunities_with_nothing_eligible_at_all_returns_empty_tuple() -> None:
    """A conservative smoke test: cannot force a fully-empty database
    mid-suite, but the function must never raise and must return a
    tuple even when the eligible set happens to be empty."""
    result = rank_opportunities(at=_NOW)
    assert isinstance(result, tuple)


def test_rank_opportunities_includes_a_newly_evaluated_opportunity_exactly_once() -> (
    None
):
    """The shared test database accumulates opportunities across every
    prior test in this run, so a freshly-evaluated opportunity cannot
    be asserted rank 1 in isolation -- only that it appears exactly
    once, with a valid positive rank."""
    opportunity_id = _new_evaluated_opportunity()
    result = rank_opportunities(at=_NOW)
    found = [r for r in result if r.opportunity_id == opportunity_id]
    assert len(found) == 1
    assert found[0].rank >= 1


def test_rank_opportunities_advances_status_to_ranked() -> None:
    opportunity_id = _new_evaluated_opportunity()
    rank_opportunities(at=_NOW)
    assert assemble_opportunity(opportunity_id).status == "ranked"


def test_rank_opportunities_fires_opportunity_ranked_event() -> None:
    opportunity_id = _new_evaluated_opportunity()
    result = rank_opportunities(at=_NOW)
    ranking = next(r for r in result if r.opportunity_id == opportunity_id)
    history = list_opportunity_lifecycle_events(opportunity_id)
    ranked_events = [e for e in history if e.kind == "OpportunityRanked"]
    assert len(ranked_events) == 1
    assert (
        ranked_events[0].payload["opportunity_ranking_id"]
        == ranking.opportunity_ranking_id
    )
    assert ranked_events[0].payload["rank"] == ranking.rank


def test_rank_opportunities_copies_overall_score_and_confidence() -> None:
    edge_id = _new_edge_with_health(confidence=D("0.85"))
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    result = rank_opportunities(at=_NOW)
    ranking = next(r for r in result if r.opportunity_id == opportunity_id)
    assert ranking.overall_score == score.overall_score
    assert ranking.confidence == D("0.85")
    assert ranking.edge_id == edge_id
    assert ranking.evaluation_timestamp == score.created_at


def test_rank_opportunities_sorts_by_overall_score_descending() -> None:
    low_id = _new_evaluated_opportunity(confidence=D("0.1"))
    high_id = _new_evaluated_opportunity(confidence=D("0.99"))
    result = rank_opportunities(at=_NOW)
    ids_in_order = [
        r.opportunity_id for r in result if r.opportunity_id in (low_id, high_id)
    ]
    assert ids_in_order == [high_id, low_id]


def test_rank_opportunities_assigns_distinct_ranks_ordered_by_score() -> None:
    """Ranks need not be contiguous for just these three ids -- other
    accumulated opportunities can interleave -- but each of the three
    must get its own distinct rank, ordered consistently with score."""
    high_id = _new_evaluated_opportunity(confidence=D("0.9"))
    mid_id = _new_evaluated_opportunity(confidence=D("0.5"))
    low_id = _new_evaluated_opportunity(confidence=D("0.1"))
    result = rank_opportunities(at=_NOW)
    ranks_by_id = {r.opportunity_id: r.rank for r in result}
    assert len({ranks_by_id[high_id], ranks_by_id[mid_id], ranks_by_id[low_id]}) == 3
    assert ranks_by_id[high_id] < ranks_by_id[mid_id] < ranks_by_id[low_id]


def test_rank_opportunities_tie_break_by_opportunity_id_ascending() -> None:
    edge_a = _new_edge_with_health(confidence=D("0.5"))
    edge_b = _new_edge_with_health(confidence=D("0.5"))
    opp_a = "aaa-" + uuid4().hex[:8]
    opp_b = "zzz-" + uuid4().hex[:8]
    register_opportunity(opportunity_id=opp_b, edge_id=edge_b, at=_NOW)
    register_opportunity(opportunity_id=opp_a, edge_id=edge_a, at=_NOW)
    evaluate_opportunity(opportunity_id=opp_b, at=_NOW)
    evaluate_opportunity(opportunity_id=opp_a, at=_NOW)
    result = rank_opportunities(at=_NOW)
    ranks_by_id = {r.opportunity_id: r.rank for r in result}
    assert ranks_by_id[opp_a] < ranks_by_id[opp_b]


def test_rank_opportunities_excludes_pending_superseded_archived() -> None:
    pending_edge = _new_edge_with_health()
    pending_id = _id()
    register_opportunity(opportunity_id=pending_id, edge_id=pending_edge, at=_NOW)

    superseded_edge = _new_edge_with_health()
    superseded_id = _id()
    register_opportunity(opportunity_id=superseded_id, edge_id=superseded_edge, at=_NOW)
    evaluate_opportunity(opportunity_id=superseded_id, at=_NOW)
    newer_id = _id()
    register_opportunity(
        opportunity_id=newer_id, edge_id=superseded_edge, at=_NOW + timedelta(seconds=1)
    )
    evaluate_opportunity(opportunity_id=newer_id, at=_NOW + timedelta(seconds=1))

    archived_id = _new_evaluated_opportunity()
    archive_opportunity(opportunity_id=archived_id, at=_NOW, reason="x")

    result = rank_opportunities(at=_NOW)
    result_ids = {r.opportunity_id for r in result}
    assert pending_id not in result_ids
    assert superseded_id not in result_ids
    assert archived_id not in result_ids


# --- rank_opportunities: repeatability and versioning -------------------------------------------------


def test_rank_opportunities_repeatable_across_passes() -> None:
    opportunity_id = _new_evaluated_opportunity()
    rank_opportunities(at=_NOW)
    rank_opportunities(at=_NOW + timedelta(seconds=1))
    history = list_opportunity_lifecycle_events(opportunity_id)
    ranked_events = [e for e in history if e.kind == "OpportunityRanked"]
    assert len(ranked_events) == 2
    assert assemble_opportunity(opportunity_id).status == "ranked"


def test_rank_opportunities_ranking_version_increments() -> None:
    first_id = _new_evaluated_opportunity()
    first_pass = rank_opportunities(at=_NOW)
    first_version = next(
        r.ranking_version for r in first_pass if r.opportunity_id == first_id
    )

    second_id = _new_evaluated_opportunity()
    second_pass = rank_opportunities(at=_NOW + timedelta(seconds=1))
    second_version = next(
        r.ranking_version for r in second_pass if r.opportunity_id == second_id
    )
    assert second_version > first_version


def test_rank_opportunities_writes_fresh_snapshot_each_pass_for_same_opportunity() -> (
    None
):
    opportunity_id = _new_evaluated_opportunity()
    rank_opportunities(at=_NOW)
    rank_opportunities(at=_NOW + timedelta(seconds=1))
    snapshots = list_ranking_snapshots(opportunity_id)
    assert len(snapshots) == 2
    assert snapshots[0].opportunity_ranking_id != snapshots[1].opportunity_ranking_id


def test_rank_opportunities_produces_no_history_on_first_pass() -> None:
    opportunity_id = _new_evaluated_opportunity()
    rank_opportunities(at=_NOW)
    assert list_opportunity_ranking_history(opportunity_id) == ()


def test_rank_opportunities_produces_history_from_second_pass_onward() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    first_pass = rank_opportunities(at=_NOW)
    first_ranking = next(r for r in first_pass if r.opportunity_id == opportunity_id)

    # Force a rank/score change by adding a competing, higher-scored
    # opportunity before the second pass.
    _new_evaluated_opportunity(confidence=D("0.99"))
    second_pass = rank_opportunities(at=_NOW + timedelta(seconds=1))
    second_ranking = next(r for r in second_pass if r.opportunity_id == opportunity_id)

    history = list_opportunity_ranking_history(opportunity_id)
    assert len(history) == 1
    entry = history[0]
    assert entry.previous_opportunity_ranking_id == first_ranking.opportunity_ranking_id
    assert entry.new_opportunity_ranking_id == second_ranking.opportunity_ranking_id
    assert entry.previous_rank == first_ranking.rank
    assert entry.new_rank == second_ranking.rank
    assert entry.previous_overall_score == first_ranking.overall_score
    assert entry.new_overall_score == second_ranking.overall_score
    assert entry.new_ranking_version == second_ranking.ranking_version


def test_rank_opportunities_skips_evaluated_opportunity_with_no_score_row() -> None:
    """A real, pre-existing platform gotcha, the same class as
    `market_universe.list_relationships_by_asset_class`/
    `research_orchestrator.list_outstanding_dependencies`: an
    "evaluated"-status opportunity with no `OpportunityScore` row
    (reachable only via a raw event-log write, never via
    `evaluate_opportunity`'s own normal path) must be skipped, not
    crash the whole platform-wide ranking pass."""
    edge_id = _new_edge_with_health()
    malformed_id = _id("malformed")
    insert_opportunity(
        opportunity_id=malformed_id,
        edge_id=edge_id,
        regime_context=None,
        created_at=_NOW,
    )
    record_event(
        opportunity_id=malformed_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_opportunity(malformed_id).status == "evaluated"

    real_id = _new_evaluated_opportunity()
    result = rank_opportunities(at=_NOW)
    result_ids = {r.opportunity_id for r in result}
    assert malformed_id not in result_ids
    assert real_id in result_ids


def test_rank_opportunities_return_value_itself_is_ordered_by_rank_ascending() -> None:
    _new_evaluated_opportunity(confidence=D("0.9"))
    _new_evaluated_opportunity(confidence=D("0.6"))
    _new_evaluated_opportunity(confidence=D("0.3"))
    result = rank_opportunities(at=_NOW)
    ranks = [r.rank for r in result]
    assert ranks == sorted(ranks)
    assert len(ranks) == len(set(ranks))
