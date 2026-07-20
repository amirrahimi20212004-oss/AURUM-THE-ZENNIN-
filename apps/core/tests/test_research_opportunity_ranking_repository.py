"""`research.opportunity_ranking.repository` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle import register_edge
from aurum_core.research.opportunity_ranking.events import record_event
from aurum_core.research.opportunity_ranking.repository import (
    DuplicateOpportunityError,
    DuplicateOpportunityRankingError,
    DuplicateOpportunityRankingHistoryError,
    DuplicateOpportunityScoreError,
    assemble_opportunity,
    assemble_opportunity_ranking,
    assemble_opportunity_ranking_history,
    assemble_opportunity_score,
    get_current_opportunity_for_edge,
    get_latest_ranking_for_opportunity,
    get_latest_ranking_version,
    get_opportunity_ranking_history_row,
    get_opportunity_ranking_row,
    get_opportunity_row,
    get_opportunity_score_for_opportunity,
    get_opportunity_score_row,
    insert_opportunity,
    insert_opportunity_ranking,
    insert_opportunity_ranking_history,
    insert_opportunity_score,
    list_all_opportunities,
    list_all_ranking_history_for_version,
    list_current_rankings,
    list_opportunities_by_confidence,
    list_opportunities_by_edge,
    list_opportunities_by_regime,
    list_opportunities_by_status,
    list_opportunity_lifecycle_events,
    list_opportunity_ranking_history,
    list_ranking_snapshots,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "opp-orank-repo-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_edge(*, regime_context: str | None = None) -> str:
    edge_id = _id("edge")
    register_edge(
        edge_id=edge_id, edge_type="correlation", at=_NOW, regime_context=regime_context
    )
    return edge_id


def _insert(
    *,
    opportunity_id: str,
    edge_id: str | None = None,
    regime_context: str | None = None,
    created_at: datetime | None = None,
) -> str:
    insert_opportunity(
        opportunity_id=opportunity_id,
        edge_id=edge_id or _new_edge(),
        regime_context=regime_context,
        created_at=created_at or _NOW,
    )
    return opportunity_id


# --- Opportunity -------------------------------------------------


def test_insert_opportunity_creates_row_in_pending_status() -> None:
    opportunity_id = _id()
    edge_id = _new_edge()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    opportunity = assemble_opportunity(opportunity_id)
    assert opportunity.status == "pending"
    assert opportunity.edge_id == edge_id
    assert opportunity.regime_context is None


def test_insert_opportunity_rejects_duplicate_id() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    with pytest.raises(DuplicateOpportunityError):
        _insert(opportunity_id=opportunity_id)


def test_insert_opportunity_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="opportunity_id"):
        insert_opportunity(
            opportunity_id=" ", edge_id="e-1", regime_context=None, created_at=_NOW
        )


def test_insert_opportunity_rejects_blank_edge_id() -> None:
    with pytest.raises(ValueError, match="edge_id"):
        insert_opportunity(
            opportunity_id=_id(), edge_id=" ", regime_context=None, created_at=_NOW
        )


def test_insert_opportunity_rejects_blank_regime_context_when_supplied() -> None:
    with pytest.raises(ValueError, match="regime_context"):
        insert_opportunity(
            opportunity_id=_id(), edge_id="e-1", regime_context=" ", created_at=_NOW
        )


def test_insert_opportunity_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_opportunity(
            opportunity_id=_id(),
            edge_id="e-1",
            regime_context=None,
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_opportunity_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_opportunity(_id())


def test_get_opportunity_row_returns_none_for_unknown_id() -> None:
    assert get_opportunity_row(_id()) is None


def test_opportunity_status_resolves_from_full_event_sequence() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    assert assemble_opportunity(opportunity_id).status == "pending"

    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_opportunity(opportunity_id).status == "evaluated"

    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityRanked",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_opportunity(opportunity_id).status == "ranked"

    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunitySuperseded",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_opportunity(opportunity_id).status == "superseded"

    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityArchived",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_opportunity(opportunity_id).status == "archived"


def test_opportunity_status_is_monotonic_under_repeated_events() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityArchived",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_opportunity(opportunity_id).status == "archived"

    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityRanked",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_opportunity(opportunity_id).status == "archived"


def test_opportunity_created_event_does_not_affect_status() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityCreated",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_opportunity(opportunity_id).status == "pending"


def test_list_all_opportunities_orders_oldest_first() -> None:
    edge_id = _new_edge()
    first_id = _id()
    _insert(opportunity_id=first_id, edge_id=edge_id, created_at=_NOW)
    second_id = _id()
    _insert(
        opportunity_id=second_id,
        edge_id=edge_id,
        created_at=_NOW + timedelta(seconds=1),
    )
    found = [
        o for o in list_all_opportunities() if o.opportunity_id in (first_id, second_id)
    ]
    assert [o.opportunity_id for o in found] == [first_id, second_id]


def test_list_opportunities_by_status_filters_correctly() -> None:
    pending_id = _id()
    _insert(opportunity_id=pending_id)
    evaluated_id = _id()
    _insert(opportunity_id=evaluated_id)
    record_event(
        opportunity_id=evaluated_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW,
    )

    pendings = [
        o
        for o in list_opportunities_by_status("pending")
        if o.opportunity_id in (pending_id, evaluated_id)
    ]
    evaluateds = [
        o
        for o in list_opportunities_by_status("evaluated")
        if o.opportunity_id in (pending_id, evaluated_id)
    ]
    assert [o.opportunity_id for o in pendings] == [pending_id]
    assert [o.opportunity_id for o in evaluateds] == [evaluated_id]


def test_list_opportunities_by_edge_filters_correctly() -> None:
    edge_a = _new_edge()
    edge_b = _new_edge()
    opp_a = _id()
    _insert(opportunity_id=opp_a, edge_id=edge_a)
    opp_b = _id()
    _insert(opportunity_id=opp_b, edge_id=edge_b)
    found = list_opportunities_by_edge(edge_a)
    assert [o.opportunity_id for o in found] == [opp_a]


def test_list_opportunities_by_edge_empty_when_none_match() -> None:
    assert list_opportunities_by_edge(_id("unused-edge")) == ()


def test_list_opportunities_by_edge_orders_oldest_first() -> None:
    edge_id = _new_edge()
    first_id = _id()
    _insert(opportunity_id=first_id, edge_id=edge_id, created_at=_NOW)
    second_id = _id()
    _insert(
        opportunity_id=second_id,
        edge_id=edge_id,
        created_at=_NOW + timedelta(seconds=1),
    )
    found = list_opportunities_by_edge(edge_id)
    assert [o.opportunity_id for o in found] == [first_id, second_id]


def test_list_opportunities_by_regime_filters_correctly() -> None:
    marker = f"regime-marker-{uuid4().hex[:8]}"
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id, regime_context=marker)
    other_id = _id()
    _insert(opportunity_id=other_id, regime_context="some-other-regime")
    found = list_opportunities_by_regime(marker)
    assert [o.opportunity_id for o in found] == [opportunity_id]


def test_list_opportunities_by_regime_empty_when_none_match() -> None:
    marker = f"unused-regime-marker-{uuid4().hex[:8]}"
    assert list_opportunities_by_regime(marker) == ()


def test_get_current_opportunity_for_edge_returns_none_when_none_current() -> None:
    edge_id = _new_edge()
    _insert(opportunity_id=_id(), edge_id=edge_id)  # still pending
    assert get_current_opportunity_for_edge(edge_id=edge_id) is None


def test_get_current_opportunity_for_edge_returns_evaluated_opportunity() -> None:
    edge_id = _new_edge()
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW,
    )
    current = get_current_opportunity_for_edge(edge_id=edge_id)
    assert current is not None
    assert current.opportunity_id == opportunity_id


def test_get_current_opportunity_for_edge_returns_most_recently_created() -> None:
    edge_id = _new_edge()
    older_id = _id()
    _insert(opportunity_id=older_id, edge_id=edge_id, created_at=_NOW)
    record_event(
        opportunity_id=older_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW,
    )
    newer_id = _id()
    _insert(
        opportunity_id=newer_id, edge_id=edge_id, created_at=_NOW + timedelta(seconds=1)
    )
    record_event(
        opportunity_id=newer_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW + timedelta(seconds=1),
    )
    current = get_current_opportunity_for_edge(edge_id=edge_id)
    assert current is not None
    assert current.opportunity_id == newer_id


def test_get_current_opportunity_for_edge_respects_exclude() -> None:
    edge_id = _new_edge()
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW,
    )
    current = get_current_opportunity_for_edge(
        edge_id=edge_id, exclude_opportunity_id=opportunity_id
    )
    assert current is None


def test_get_current_opportunity_for_edge_excludes_superseded_and_archived() -> None:
    edge_id = _new_edge()
    superseded_id = _id()
    _insert(opportunity_id=superseded_id, edge_id=edge_id)
    record_event(
        opportunity_id=superseded_id,
        kind="OpportunitySuperseded",
        payload={},
        recorded_at=_NOW,
    )
    archived_id = _id()
    _insert(opportunity_id=archived_id, edge_id=edge_id)
    record_event(
        opportunity_id=archived_id,
        kind="OpportunityArchived",
        payload={"reason": "x"},
        recorded_at=_NOW,
    )
    assert get_current_opportunity_for_edge(edge_id=edge_id) is None


# --- OpportunityLifecycleEvent -------------------------------------------------


def test_list_opportunity_lifecycle_events_orders_by_insertion() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityEvaluated",
        payload={"i": 1},
        recorded_at=_NOW,
    )
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityRanked",
        payload={"i": 2},
        recorded_at=_NOW,
    )
    history = list_opportunity_lifecycle_events(opportunity_id)
    assert [h.kind for h in history] == ["OpportunityEvaluated", "OpportunityRanked"]
    assert history[0].payload == {"i": 1}


def test_list_opportunity_lifecycle_events_empty_for_opportunity_with_no_events() -> (
    None
):
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    assert list_opportunity_lifecycle_events(opportunity_id) == ()


# --- OpportunityScore -------------------------------------------------


def _components() -> dict[str, Decimal]:
    return {
        "edge_health": D("0.5"),
        "statistical_confidence": D("0.5"),
        "relationship_stability": D("0.5"),
        "regime_compatibility": D("0.5"),
        "historical_persistence": D("0.5"),
        "validation_frequency": D("0.5"),
        "evidence_count": D("0.5"),
    }


def _weights() -> dict[str, Decimal]:
    return {
        "edge_health": D("0.2"),
        "statistical_confidence": D("0.2"),
        "relationship_stability": D("0.15"),
        "regime_compatibility": D("0.15"),
        "historical_persistence": D("0.1"),
        "validation_frequency": D("0.1"),
        "evidence_count": D("0.1"),
    }


def test_insert_opportunity_score_creates_row() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    score_id = _id("score")
    insert_opportunity_score(
        opportunity_score_id=score_id,
        opportunity_id=opportunity_id,
        components=_components(),
        weights=_weights(),
        overall_score=D("0.5"),
        created_at=_NOW,
    )
    score = assemble_opportunity_score(score_id)
    assert score.opportunity_id == opportunity_id
    assert score.overall_score == D("0.5")
    assert score.components == _components()
    assert score.weights == _weights()


def test_insert_opportunity_score_rejects_duplicate_id() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    score_id = _id("score")
    insert_opportunity_score(
        opportunity_score_id=score_id,
        opportunity_id=opportunity_id,
        components=_components(),
        weights=_weights(),
        overall_score=D("0.5"),
        created_at=_NOW,
    )
    with pytest.raises(DuplicateOpportunityScoreError):
        insert_opportunity_score(
            opportunity_score_id=score_id,
            opportunity_id=opportunity_id,
            components=_components(),
            weights=_weights(),
            overall_score=D("0.6"),
            created_at=_NOW,
        )


def test_insert_opportunity_score_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="opportunity_score_id"):
        insert_opportunity_score(
            opportunity_score_id=" ",
            opportunity_id="o-1",
            components=_components(),
            weights=_weights(),
            overall_score=D("0.5"),
            created_at=_NOW,
        )


def test_insert_opportunity_score_rejects_empty_components() -> None:
    with pytest.raises(ValueError, match="components"):
        insert_opportunity_score(
            opportunity_score_id=_id("score"),
            opportunity_id="o-1",
            components={},
            weights={},
            overall_score=D("0.5"),
            created_at=_NOW,
        )


def test_insert_opportunity_score_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_opportunity_score(
            opportunity_score_id=_id("score"),
            opportunity_id="o-1",
            components=_components(),
            weights=_weights(),
            overall_score=D("0.5"),
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_opportunity_score_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_opportunity_score(_id())


def test_get_opportunity_score_row_returns_none_for_unknown_id() -> None:
    assert get_opportunity_score_row(_id()) is None


def test_get_opportunity_score_for_opportunity_returns_none_when_unevaluated() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    assert get_opportunity_score_for_opportunity(opportunity_id) is None


def test_get_opportunity_score_for_opportunity_returns_the_one_score() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    score_id = _id("score")
    insert_opportunity_score(
        opportunity_score_id=score_id,
        opportunity_id=opportunity_id,
        components=_components(),
        weights=_weights(),
        overall_score=D("0.5"),
        created_at=_NOW,
    )
    found = get_opportunity_score_for_opportunity(opportunity_id)
    assert found is not None
    assert found.opportunity_score_id == score_id


# --- OpportunityRanking -------------------------------------------------


def test_insert_opportunity_ranking_creates_row() -> None:
    opportunity_id = _id()
    edge_id = _new_edge()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    ranking_id = _id("ranking")
    insert_opportunity_ranking(
        opportunity_ranking_id=ranking_id,
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=1,
        overall_score=D("0.7"),
        confidence=D("0.8"),
        ranking_version=1,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )
    ranking = assemble_opportunity_ranking(ranking_id)
    assert ranking.opportunity_id == opportunity_id
    assert ranking.edge_id == edge_id
    assert ranking.rank == 1
    assert ranking.overall_score == D("0.7")
    assert ranking.confidence == D("0.8")
    assert ranking.ranking_version == 1


def test_insert_opportunity_ranking_rejects_duplicate_id() -> None:
    opportunity_id = _id()
    edge_id = _new_edge()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    ranking_id = _id("ranking")
    insert_opportunity_ranking(
        opportunity_ranking_id=ranking_id,
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=1,
        overall_score=D("0.7"),
        confidence=D("0.8"),
        ranking_version=1,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )
    with pytest.raises(DuplicateOpportunityRankingError):
        insert_opportunity_ranking(
            opportunity_ranking_id=ranking_id,
            opportunity_id=opportunity_id,
            edge_id=edge_id,
            rank=2,
            overall_score=D("0.6"),
            confidence=D("0.7"),
            ranking_version=2,
            evaluation_timestamp=_NOW,
            created_at=_NOW,
        )


def test_insert_opportunity_ranking_rejects_rank_below_one() -> None:
    with pytest.raises(ValueError, match="rank"):
        insert_opportunity_ranking(
            opportunity_ranking_id=_id("ranking"),
            opportunity_id="o-1",
            edge_id="e-1",
            rank=0,
            overall_score=D("0.7"),
            confidence=D("0.8"),
            ranking_version=1,
            evaluation_timestamp=_NOW,
            created_at=_NOW,
        )


def test_insert_opportunity_ranking_rejects_ranking_version_below_one() -> None:
    with pytest.raises(ValueError, match="ranking_version"):
        insert_opportunity_ranking(
            opportunity_ranking_id=_id("ranking"),
            opportunity_id="o-1",
            edge_id="e-1",
            rank=1,
            overall_score=D("0.7"),
            confidence=D("0.8"),
            ranking_version=0,
            evaluation_timestamp=_NOW,
            created_at=_NOW,
        )


def test_insert_opportunity_ranking_rejects_naive_evaluation_timestamp() -> None:
    with pytest.raises(ValueError, match="evaluation_timestamp"):
        insert_opportunity_ranking(
            opportunity_ranking_id=_id("ranking"),
            opportunity_id="o-1",
            edge_id="e-1",
            rank=1,
            overall_score=D("0.7"),
            confidence=D("0.8"),
            ranking_version=1,
            evaluation_timestamp=datetime(2024, 1, 1),
            created_at=_NOW,
        )


def test_assemble_opportunity_ranking_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_opportunity_ranking(_id())


def test_get_opportunity_ranking_row_returns_none_for_unknown_id() -> None:
    assert get_opportunity_ranking_row(_id()) is None


def test_list_ranking_snapshots_orders_by_ranking_version() -> None:
    opportunity_id = _id()
    edge_id = _new_edge()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    first_id = _id("ranking")
    insert_opportunity_ranking(
        opportunity_ranking_id=first_id,
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=1,
        overall_score=D("0.7"),
        confidence=D("0.8"),
        ranking_version=1,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )
    second_id = _id("ranking")
    insert_opportunity_ranking(
        opportunity_ranking_id=second_id,
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=2,
        overall_score=D("0.6"),
        confidence=D("0.7"),
        ranking_version=2,
        evaluation_timestamp=_NOW,
        created_at=_NOW + timedelta(seconds=1),
    )
    found = list_ranking_snapshots(opportunity_id)
    assert [r.opportunity_ranking_id for r in found] == [first_id, second_id]


def test_list_ranking_snapshots_empty_when_none_recorded() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    assert list_ranking_snapshots(opportunity_id) == ()


def test_get_latest_ranking_for_opportunity_returns_highest_version() -> None:
    opportunity_id = _id()
    edge_id = _new_edge()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    insert_opportunity_ranking(
        opportunity_ranking_id=_id("ranking"),
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=1,
        overall_score=D("0.7"),
        confidence=D("0.8"),
        ranking_version=1,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )
    latest_id = _id("ranking")
    insert_opportunity_ranking(
        opportunity_ranking_id=latest_id,
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=1,
        overall_score=D("0.9"),
        confidence=D("0.9"),
        ranking_version=2,
        evaluation_timestamp=_NOW,
        created_at=_NOW + timedelta(seconds=1),
    )
    latest = get_latest_ranking_for_opportunity(opportunity_id)
    assert latest is not None
    assert latest.opportunity_ranking_id == latest_id


def test_get_latest_ranking_for_opportunity_returns_none_when_no_history() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    assert get_latest_ranking_for_opportunity(opportunity_id) is None


def test_get_latest_ranking_version_increases_with_new_rankings() -> None:
    before = get_latest_ranking_version()
    opportunity_id = _id()
    edge_id = _new_edge()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    insert_opportunity_ranking(
        opportunity_ranking_id=_id("ranking"),
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=1,
        overall_score=D("0.7"),
        confidence=D("0.8"),
        ranking_version=before + 1,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )
    assert get_latest_ranking_version() == before + 1


def test_list_current_rankings_returns_only_latest_version() -> None:
    opportunity_id = _id()
    edge_id = _new_edge()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    version = get_latest_ranking_version() + 1
    ranking_id = _id("ranking")
    insert_opportunity_ranking(
        opportunity_ranking_id=ranking_id,
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=1,
        overall_score=D("0.9"),
        confidence=D("0.9"),
        ranking_version=version,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )
    current = list_current_rankings()
    assert ranking_id in [r.opportunity_ranking_id for r in current]
    assert all(r.ranking_version == version for r in current)


def test_list_opportunities_by_confidence_filters_and_sorts_descending() -> None:
    edge_id = _new_edge()
    version = get_latest_ranking_version() + 1
    low_opp = _id()
    _insert(opportunity_id=low_opp, edge_id=edge_id)
    insert_opportunity_ranking(
        opportunity_ranking_id=_id("ranking"),
        opportunity_id=low_opp,
        edge_id=edge_id,
        rank=1,
        overall_score=D("0.3"),
        confidence=D("0.3"),
        ranking_version=version,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )
    high_opp = _id()
    _insert(opportunity_id=high_opp, edge_id=edge_id)
    insert_opportunity_ranking(
        opportunity_ranking_id=_id("ranking"),
        opportunity_id=high_opp,
        edge_id=edge_id,
        rank=2,
        overall_score=D("0.9"),
        confidence=D("0.9"),
        ranking_version=version,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )
    found = [
        o
        for o in list_opportunities_by_confidence(D("0.5"))
        if o.opportunity_id in (low_opp, high_opp)
    ]
    assert [o.opportunity_id for o in found] == [high_opp]


# --- OpportunityRankingHistory -------------------------------------------------


def test_insert_opportunity_ranking_history_creates_row() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    history_id = _id("history")
    insert_opportunity_ranking_history(
        opportunity_ranking_history_id=history_id,
        opportunity_id=opportunity_id,
        previous_opportunity_ranking_id="r-1",
        new_opportunity_ranking_id="r-2",
        previous_rank=2,
        new_rank=1,
        previous_overall_score=D("0.4"),
        new_overall_score=D("0.6"),
        new_ranking_version=2,
        recorded_at=_NOW,
    )
    history = assemble_opportunity_ranking_history(history_id)
    assert history.opportunity_id == opportunity_id
    assert history.previous_rank == 2
    assert history.new_rank == 1
    assert history.previous_overall_score == D("0.4")
    assert history.new_overall_score == D("0.6")
    assert history.new_ranking_version == 2


def test_insert_opportunity_ranking_history_rejects_duplicate_id() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    history_id = _id("history")
    insert_opportunity_ranking_history(
        opportunity_ranking_history_id=history_id,
        opportunity_id=opportunity_id,
        previous_opportunity_ranking_id="r-1",
        new_opportunity_ranking_id="r-2",
        previous_rank=2,
        new_rank=1,
        previous_overall_score=D("0.4"),
        new_overall_score=D("0.6"),
        new_ranking_version=2,
        recorded_at=_NOW,
    )
    with pytest.raises(DuplicateOpportunityRankingHistoryError):
        insert_opportunity_ranking_history(
            opportunity_ranking_history_id=history_id,
            opportunity_id=opportunity_id,
            previous_opportunity_ranking_id="r-1",
            new_opportunity_ranking_id="r-3",
            previous_rank=2,
            new_rank=1,
            previous_overall_score=D("0.4"),
            new_overall_score=D("0.7"),
            new_ranking_version=3,
            recorded_at=_NOW,
        )


def test_insert_opportunity_ranking_history_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="opportunity_ranking_history_id"):
        insert_opportunity_ranking_history(
            opportunity_ranking_history_id=" ",
            opportunity_id="o-1",
            previous_opportunity_ranking_id="r-1",
            new_opportunity_ranking_id="r-2",
            previous_rank=2,
            new_rank=1,
            previous_overall_score=D("0.4"),
            new_overall_score=D("0.6"),
            new_ranking_version=2,
            recorded_at=_NOW,
        )


def test_insert_opportunity_ranking_history_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="recorded_at"):
        insert_opportunity_ranking_history(
            opportunity_ranking_history_id=_id("history"),
            opportunity_id="o-1",
            previous_opportunity_ranking_id="r-1",
            new_opportunity_ranking_id="r-2",
            previous_rank=2,
            new_rank=1,
            previous_overall_score=D("0.4"),
            new_overall_score=D("0.6"),
            new_ranking_version=2,
            recorded_at=datetime(2024, 1, 1),
        )


def test_assemble_opportunity_ranking_history_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_opportunity_ranking_history(_id())


def test_get_opportunity_ranking_history_row_returns_none_for_unknown_id() -> None:
    assert get_opportunity_ranking_history_row(_id()) is None


def test_list_opportunity_ranking_history_orders_by_new_ranking_version() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    first_id = _id("history")
    insert_opportunity_ranking_history(
        opportunity_ranking_history_id=first_id,
        opportunity_id=opportunity_id,
        previous_opportunity_ranking_id="r-1",
        new_opportunity_ranking_id="r-2",
        previous_rank=2,
        new_rank=1,
        previous_overall_score=D("0.4"),
        new_overall_score=D("0.6"),
        new_ranking_version=2,
        recorded_at=_NOW,
    )
    second_id = _id("history")
    insert_opportunity_ranking_history(
        opportunity_ranking_history_id=second_id,
        opportunity_id=opportunity_id,
        previous_opportunity_ranking_id="r-2",
        new_opportunity_ranking_id="r-3",
        previous_rank=1,
        new_rank=1,
        previous_overall_score=D("0.6"),
        new_overall_score=D("0.65"),
        new_ranking_version=3,
        recorded_at=_NOW + timedelta(seconds=1),
    )
    found = list_opportunity_ranking_history(opportunity_id)
    assert [h.opportunity_ranking_history_id for h in found] == [first_id, second_id]


def test_list_opportunity_ranking_history_empty_when_none_recorded() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    assert list_opportunity_ranking_history(opportunity_id) == ()


def test_list_all_ranking_history_for_version_filters_correctly() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    # A version number derived from a fresh uuid, never a hardcoded
    # literal -- the shared test database is persistent across repeated
    # runs of this exact file, so a fixed literal accumulates duplicate
    # rows across dev-loop re-runs (the same class of gotcha documented
    # for raw-SQL constraint tests generally).
    version = uuid4().int % 1_000_000_000
    history_id = _id("history")
    insert_opportunity_ranking_history(
        opportunity_ranking_history_id=history_id,
        opportunity_id=opportunity_id,
        previous_opportunity_ranking_id="r-1",
        new_opportunity_ranking_id="r-2",
        previous_rank=2,
        new_rank=1,
        previous_overall_score=D("0.4"),
        new_overall_score=D("0.6"),
        new_ranking_version=version,
        recorded_at=_NOW,
    )
    found = list_all_ranking_history_for_version(version)
    assert [h.opportunity_ranking_history_id for h in found] == [history_id]


def test_list_all_ranking_history_for_version_empty_when_none_match() -> None:
    unused_version = uuid4().int % 1_000_000_000
    assert list_all_ranking_history_for_version(unused_version) == ()


def test_list_all_ranking_history_for_version_accumulates_multiple_entries() -> None:
    version = uuid4().int % 1_000_000_000
    for i in range(3):
        opportunity_id = _id()
        _insert(opportunity_id=opportunity_id)
        insert_opportunity_ranking_history(
            opportunity_ranking_history_id=_id("history"),
            opportunity_id=opportunity_id,
            previous_opportunity_ranking_id=f"r-{i}-old",
            new_opportunity_ranking_id=f"r-{i}-new",
            previous_rank=i + 2,
            new_rank=i + 1,
            previous_overall_score=D("0.4"),
            new_overall_score=D("0.6"),
            new_ranking_version=version,
            recorded_at=_NOW,
        )
    found = list_all_ranking_history_for_version(version)
    assert len(found) == 3


# --- additional Opportunity status filters -------------------------------------------------


def test_list_opportunities_by_status_ranked_filters_correctly() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityRanked",
        payload={},
        recorded_at=_NOW,
    )
    found = [
        o
        for o in list_opportunities_by_status("ranked")
        if o.opportunity_id == opportunity_id
    ]
    assert [o.opportunity_id for o in found] == [opportunity_id]


def test_list_opportunities_by_status_superseded_filters_correctly() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityEvaluated",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunitySuperseded",
        payload={},
        recorded_at=_NOW,
    )
    found = [
        o
        for o in list_opportunities_by_status("superseded")
        if o.opportunity_id == opportunity_id
    ]
    assert [o.opportunity_id for o in found] == [opportunity_id]


def test_list_opportunities_by_status_archived_filters_correctly() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityArchived",
        payload={"reason": "x"},
        recorded_at=_NOW,
    )
    found = [
        o
        for o in list_opportunities_by_status("archived")
        if o.opportunity_id == opportunity_id
    ]
    assert [o.opportunity_id for o in found] == [opportunity_id]


def test_list_opportunities_by_status_never_includes_an_unrelated_id() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)  # stays "pending"
    found = [
        o
        for o in list_opportunities_by_status("archived")
        if o.opportunity_id == opportunity_id
    ]
    assert found == []


# --- precision round-trip -------------------------------------------------


def test_assemble_opportunity_score_preserves_decimal_precision() -> None:
    opportunity_id = _id()
    _insert(opportunity_id=opportunity_id)
    score_id = _id("score")
    precise_components = {
        "edge_health": D("0.123456789012345"),
        "statistical_confidence": D("0.987654321098765"),
    }
    precise_weights = {"edge_health": D("0.6"), "statistical_confidence": D("0.4")}
    insert_opportunity_score(
        opportunity_score_id=score_id,
        opportunity_id=opportunity_id,
        components=precise_components,
        weights=precise_weights,
        overall_score=D("0.5"),
        created_at=_NOW,
    )
    score = assemble_opportunity_score(score_id)
    assert score.components == precise_components
    assert score.weights == precise_weights


def test_list_ranking_snapshots_reflects_three_consecutive_versions() -> None:
    opportunity_id = _id()
    edge_id = _new_edge()
    _insert(opportunity_id=opportunity_id, edge_id=edge_id)
    base_version = get_latest_ranking_version()
    ids = []
    for i in range(3):
        ranking_id = _id("ranking")
        insert_opportunity_ranking(
            opportunity_ranking_id=ranking_id,
            opportunity_id=opportunity_id,
            edge_id=edge_id,
            rank=1,
            overall_score=D("0.5") + D(i) / D(100),
            confidence=D("0.5"),
            ranking_version=base_version + i + 1,
            evaluation_timestamp=_NOW,
            created_at=_NOW + timedelta(seconds=i),
        )
        ids.append(ranking_id)
    found = list_ranking_snapshots(opportunity_id)
    assert [r.opportunity_ranking_id for r in found] == ids
