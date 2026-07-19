"""`analytics.lead_lag.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.lead_lag.events import record_event
from aurum_core.analytics.lead_lag.repository import (
    DuplicateLeadLagAnalysisError,
    DuplicateLeadLagHistoryError,
    DuplicateLeadLagResultError,
    assemble_lead_lag_analysis,
    assemble_lead_lag_history,
    assemble_lead_lag_result,
    get_latest_lead_lag_result,
    insert_lead_lag_analysis,
    insert_lead_lag_history,
    insert_lead_lag_result,
    list_historical_lead_lag_results,
    list_lead_lag_analyses_by_dataset,
    list_lead_lag_analyses_by_method,
    list_lead_lag_history,
    list_strongest_lagging_relationships,
    list_strongest_leading_relationships,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id() -> str:
    return f"an-ll-repo-test-{uuid4().hex[:12]}"


def _insert_analysis(
    *,
    lead_lag_analysis_id: str,
    lead_lag_method: str = "cross_correlation",
    marker: str | None = None,
) -> str:
    insert_lead_lag_analysis(
        lead_lag_analysis_id=lead_lag_analysis_id,
        analysis_id="parent-an-1",
        lead_lag_method=lead_lag_method,
        dataset_reference_a=marker or "ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )
    return lead_lag_analysis_id


def _insert_result(
    *,
    lead_lag_result_id: str,
    lead_lag_analysis_id: str,
    best_lag: int = 3,
    correlation_at_best_lag: Decimal | None = None,
    created_at: datetime | None = None,
) -> str:
    correlation_at_best_lag = (
        D("0.5") if correlation_at_best_lag is None else correlation_at_best_lag
    )
    insert_lead_lag_result(
        lead_lag_result_id=lead_lag_result_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        analysis_method="cross_correlation",
        lead_asset="ref-a",
        lag_asset="ref-b",
        best_lag=best_lag,
        correlation_at_best_lag=correlation_at_best_lag,
        p_value=D("0.01"),
        sample_size=20,
        confidence_interval_lower=D("0.2"),
        confidence_interval_upper=D("0.8"),
        confidence_level=D("0.95"),
        analysis_version="1.0.0",
        execution_reference="exe-1",
        created_at=created_at or _NOW,
    )
    return lead_lag_result_id


# --- LeadLagAnalysis -------------------------------------------------


def test_insert_lead_lag_analysis_creates_row_with_no_events_yet() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    la = assemble_lead_lag_analysis(lead_lag_analysis_id)
    assert la.status == "pending"
    assert la.analysis_id == "parent-an-1"
    assert la.lead_lag_method == "cross_correlation"
    assert la.dataset_reference_a == "ref-a"
    assert la.dataset_reference_b == "ref-b"


def test_insert_lead_lag_analysis_rejects_duplicate_id() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    with pytest.raises(DuplicateLeadLagAnalysisError):
        _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)


def test_insert_lead_lag_analysis_rejects_blank_dataset_reference_a() -> None:
    with pytest.raises(ValueError, match="dataset_reference_a"):
        insert_lead_lag_analysis(
            lead_lag_analysis_id=_id(),
            analysis_id="an-1",
            lead_lag_method="cross_correlation",
            dataset_reference_a=" ",
            dataset_reference_b="ref-b",
            created_at=_NOW,
        )


def test_insert_lead_lag_analysis_rejects_blank_dataset_reference_b() -> None:
    with pytest.raises(ValueError, match="dataset_reference_b"):
        insert_lead_lag_analysis(
            lead_lag_analysis_id=_id(),
            analysis_id="an-1",
            lead_lag_method="cross_correlation",
            dataset_reference_a="ref-a",
            dataset_reference_b=" ",
            created_at=_NOW,
        )


def test_insert_lead_lag_analysis_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_lead_lag_analysis(
            lead_lag_analysis_id=_id(),
            analysis_id="an-1",
            lead_lag_method="cross_correlation",
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_lead_lag_analysis_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_lead_lag_analysis(_id())


def test_lead_lag_analysis_status_resolves_from_latest_event() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    assert assemble_lead_lag_analysis(lead_lag_analysis_id).status == "pending"

    record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_lead_lag_analysis(lead_lag_analysis_id).status == "running"

    record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_RUN_COMPLETED",
        payload={"lead_lag_result_id": "res-1"},
        recorded_at=_NOW,
    )
    assert assemble_lead_lag_analysis(lead_lag_analysis_id).status == "completed"

    record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_SUPERSEDED",
        payload={"previous_result_id": "res-1", "new_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert assemble_lead_lag_analysis(lead_lag_analysis_id).status == "superseded"

    record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_ANALYSIS_ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_lead_lag_analysis(lead_lag_analysis_id).status == "archived"


def test_lead_lag_analysis_status_is_monotonic_under_repeated_events() -> None:
    """Firing `LEAD_LAG_RUN_STARTED`/`LEAD_LAG_RUN_COMPLETED` again (as
    a re-run legitimately does) must never regress an already-
    `superseded` status back to `running`/`completed` (ADR-0044
    Decision)."""
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_RUN_COMPLETED",
        payload={"lead_lag_result_id": "res-1"},
        recorded_at=_NOW,
    )
    record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_SUPERSEDED",
        payload={"previous_result_id": "res-1", "new_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert assemble_lead_lag_analysis(lead_lag_analysis_id).status == "superseded"

    record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_RUN_COMPLETED",
        payload={"lead_lag_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert assemble_lead_lag_analysis(lead_lag_analysis_id).status == "superseded"


def test_list_lead_lag_analyses_by_method_filters() -> None:
    marker = f"method-marker-{uuid4().hex[:8]}"
    ll_id = _id()
    insert_lead_lag_analysis(
        lead_lag_analysis_id=ll_id,
        analysis_id="an-1",
        lead_lag_method=marker,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )
    found = list_lead_lag_analyses_by_method(marker)
    assert [a.lead_lag_analysis_id for a in found] == [ll_id]


def test_list_lead_lag_analyses_by_dataset_matches_either_side() -> None:
    marker = f"dataset-marker-{uuid4().hex[:8]}"
    id_a = _id()
    insert_lead_lag_analysis(
        lead_lag_analysis_id=id_a,
        analysis_id="an-1",
        lead_lag_method="cross_correlation",
        dataset_reference_a=marker,
        dataset_reference_b="unrelated",
        created_at=_NOW,
    )
    id_b = _id()
    insert_lead_lag_analysis(
        lead_lag_analysis_id=id_b,
        analysis_id="an-1",
        lead_lag_method="cross_correlation",
        dataset_reference_a="unrelated",
        dataset_reference_b=marker,
        created_at=_NOW,
    )
    found = {a.lead_lag_analysis_id for a in list_lead_lag_analyses_by_dataset(marker)}
    assert found == {id_a, id_b}


def test_insert_lead_lag_analysis_accepts_unknown_method_string() -> None:
    """The database layer itself does not validate `lead_lag_method`
    against the closed vocabulary -- that gate lives in `statistics
    .is_valid_lead_lag_method`/`runner.run_lead_lag_analysis`, not in
    `insert_lead_lag_analysis`."""
    lead_lag_analysis_id = _id()
    insert_lead_lag_analysis(
        lead_lag_analysis_id=lead_lag_analysis_id,
        analysis_id="an-1",
        lead_lag_method="a_future_method",
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )
    assert (
        assemble_lead_lag_analysis(lead_lag_analysis_id).lead_lag_method
        == "a_future_method"
    )


# --- LeadLagResult -------------------------------------------------


def test_insert_lead_lag_result_creates_row() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    result_id = _id()
    _insert_result(
        lead_lag_result_id=result_id, lead_lag_analysis_id=lead_lag_analysis_id
    )
    result = assemble_lead_lag_result(result_id)
    assert result.lead_lag_analysis_id == lead_lag_analysis_id
    assert result.analysis_method == "cross_correlation"
    assert result.lead_asset == "ref-a"
    assert result.lag_asset == "ref-b"
    assert result.best_lag == 3
    assert result.correlation_at_best_lag == D("0.5")
    assert result.p_value == D("0.01")
    assert result.sample_size == 20
    assert result.confidence_interval_lower == D("0.2")
    assert result.confidence_interval_upper == D("0.8")
    assert result.confidence_level == D("0.95")
    assert result.analysis_version == "1.0.0"
    assert result.execution_reference == "exe-1"


def test_insert_lead_lag_result_rejects_duplicate_id() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    result_id = _id()
    _insert_result(
        lead_lag_result_id=result_id, lead_lag_analysis_id=lead_lag_analysis_id
    )
    with pytest.raises(DuplicateLeadLagResultError):
        _insert_result(
            lead_lag_result_id=result_id, lead_lag_analysis_id=lead_lag_analysis_id
        )


def test_insert_lead_lag_result_rejects_sample_size_below_two() -> None:
    with pytest.raises(ValueError, match="sample_size"):
        insert_lead_lag_result(
            lead_lag_result_id=_id(),
            lead_lag_analysis_id="ll-1",
            analysis_method="cross_correlation",
            lead_asset="ref-a",
            lag_asset="ref-b",
            best_lag=0,
            correlation_at_best_lag=D("0.5"),
            p_value=D("0.05"),
            sample_size=1,
            confidence_interval_lower=D("0.2"),
            confidence_interval_upper=D("0.8"),
            confidence_level=D("0.95"),
            analysis_version="1.0.0",
            execution_reference="exe-1",
            created_at=_NOW,
        )


def test_assemble_lead_lag_result_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_lead_lag_result(_id())


def test_lead_lag_result_supports_negative_best_lag() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    result_id = _id()
    _insert_result(
        lead_lag_result_id=result_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        best_lag=-4,
    )
    result = assemble_lead_lag_result(result_id)
    assert result.best_lag == -4


def test_list_historical_lead_lag_results_orders_by_created_at() -> None:
    """Uses distinct, strictly increasing timestamps -- `created_at`
    ties have no defined relative order in Postgres without a
    secondary sort key, so asserting order requires genuinely distinct
    values, not two inserts sharing the same frozen `_NOW`."""
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    first_id = _id()
    _insert_result(
        lead_lag_result_id=first_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        created_at=_NOW,
    )
    second_id = _id()
    _insert_result(
        lead_lag_result_id=second_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        created_at=_NOW + timedelta(seconds=1),
    )
    found = list_historical_lead_lag_results(lead_lag_analysis_id)
    assert [r.lead_lag_result_id for r in found] == [first_id, second_id]


def test_list_historical_lead_lag_results_empty_when_none_recorded() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    assert list_historical_lead_lag_results(lead_lag_analysis_id) == ()


def test_get_latest_lead_lag_result_returns_most_recent() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    _insert_result(
        lead_lag_result_id=_id(),
        lead_lag_analysis_id=lead_lag_analysis_id,
        created_at=_NOW,
    )
    latest_id = _id()
    _insert_result(
        lead_lag_result_id=latest_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        created_at=_NOW + timedelta(seconds=1),
    )
    latest = get_latest_lead_lag_result(lead_lag_analysis_id)
    assert latest is not None
    assert latest.lead_lag_result_id == latest_id


def test_get_latest_lead_lag_result_returns_none_when_no_results() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    assert get_latest_lead_lag_result(lead_lag_analysis_id) is None


def test_list_strongest_leading_relationships_orders_by_absolute_correlation_desc() -> (
    None
):
    marker_analysis = _id()
    _insert_analysis(lead_lag_analysis_id=marker_analysis)
    strong_id = _id()
    _insert_result(
        lead_lag_result_id=strong_id,
        lead_lag_analysis_id=marker_analysis,
        best_lag=2,
        correlation_at_best_lag=D("-0.95"),
    )
    weak_id = _id()
    _insert_result(
        lead_lag_result_id=weak_id,
        lead_lag_analysis_id=marker_analysis,
        best_lag=1,
        correlation_at_best_lag=D("0.1"),
    )
    found = [
        r.lead_lag_result_id
        for r in list_strongest_leading_relationships(limit=10_000)
        if r.lead_lag_result_id in {strong_id, weak_id}
    ]
    assert found == [strong_id, weak_id]


def test_list_strongest_leading_relationships_excludes_negative_best_lag() -> None:
    marker_analysis = _id()
    _insert_analysis(lead_lag_analysis_id=marker_analysis)
    lagging_id = _id()
    _insert_result(
        lead_lag_result_id=lagging_id,
        lead_lag_analysis_id=marker_analysis,
        best_lag=-5,
        correlation_at_best_lag=D("0.99"),
    )
    found = [
        r.lead_lag_result_id for r in list_strongest_leading_relationships(limit=10_000)
    ]
    assert lagging_id not in found


def test_list_strongest_lagging_relationships_orders_by_absolute_correlation_desc() -> (
    None
):
    marker_analysis = _id()
    _insert_analysis(lead_lag_analysis_id=marker_analysis)
    strong_id = _id()
    _insert_result(
        lead_lag_result_id=strong_id,
        lead_lag_analysis_id=marker_analysis,
        best_lag=-2,
        correlation_at_best_lag=D("-0.9"),
    )
    weak_id = _id()
    _insert_result(
        lead_lag_result_id=weak_id,
        lead_lag_analysis_id=marker_analysis,
        best_lag=-1,
        correlation_at_best_lag=D("0.2"),
    )
    found = [
        r.lead_lag_result_id
        for r in list_strongest_lagging_relationships(limit=10_000)
        if r.lead_lag_result_id in {strong_id, weak_id}
    ]
    assert found == [strong_id, weak_id]


def test_list_strongest_lagging_relationships_excludes_positive_best_lag() -> None:
    marker_analysis = _id()
    _insert_analysis(lead_lag_analysis_id=marker_analysis)
    leading_id = _id()
    _insert_result(
        lead_lag_result_id=leading_id,
        lead_lag_analysis_id=marker_analysis,
        best_lag=5,
        correlation_at_best_lag=D("0.99"),
    )
    found = [
        r.lead_lag_result_id for r in list_strongest_lagging_relationships(limit=10_000)
    ]
    assert leading_id not in found


def test_list_strongest_leading_relationships_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_strongest_leading_relationships(limit=0)


def test_list_strongest_lagging_relationships_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_strongest_lagging_relationships(limit=-1)


def test_list_strongest_leading_relationships_respects_limit() -> None:
    found = list_strongest_leading_relationships(limit=1)
    assert len(found) <= 1


def test_list_strongest_lagging_relationships_respects_limit() -> None:
    found = list_strongest_lagging_relationships(limit=1)
    assert len(found) <= 1


# --- LeadLagHistory -------------------------------------------------


def test_insert_lead_lag_history_creates_row() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    previous_id = _id()
    _insert_result(
        lead_lag_result_id=previous_id, lead_lag_analysis_id=lead_lag_analysis_id
    )
    new_result_id = _id()
    _insert_result(
        lead_lag_result_id=new_result_id, lead_lag_analysis_id=lead_lag_analysis_id
    )
    history_id = _id()
    insert_lead_lag_history(
        history_id=history_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        previous_result_id=previous_id,
        new_result_id=new_result_id,
        previous_best_lag=3,
        new_best_lag=4,
        previous_correlation_at_best_lag=D("0.5"),
        new_correlation_at_best_lag=D("0.6"),
        superseded_at=_NOW,
    )
    history = assemble_lead_lag_history(history_id)
    assert history.lead_lag_analysis_id == lead_lag_analysis_id
    assert history.previous_result_id == previous_id
    assert history.new_result_id == new_result_id
    assert history.previous_best_lag == 3
    assert history.new_best_lag == 4
    assert history.previous_correlation_at_best_lag == D("0.5")
    assert history.new_correlation_at_best_lag == D("0.6")


def test_insert_lead_lag_history_rejects_duplicate_id() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    history_id = _id()
    insert_lead_lag_history(
        history_id=history_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_best_lag=3,
        new_best_lag=4,
        previous_correlation_at_best_lag=D("0.5"),
        new_correlation_at_best_lag=D("0.6"),
        superseded_at=_NOW,
    )
    with pytest.raises(DuplicateLeadLagHistoryError):
        insert_lead_lag_history(
            history_id=history_id,
            lead_lag_analysis_id=lead_lag_analysis_id,
            previous_result_id="res-1",
            new_result_id="res-3",
            previous_best_lag=3,
            new_best_lag=5,
            previous_correlation_at_best_lag=D("0.5"),
            new_correlation_at_best_lag=D("0.7"),
            superseded_at=_NOW,
        )


def test_insert_lead_lag_history_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="superseded_at"):
        insert_lead_lag_history(
            history_id=_id(),
            lead_lag_analysis_id="ll-1",
            previous_result_id="res-1",
            new_result_id="res-2",
            previous_best_lag=3,
            new_best_lag=4,
            previous_correlation_at_best_lag=D("0.5"),
            new_correlation_at_best_lag=D("0.6"),
            superseded_at=datetime(2024, 1, 1),
        )


def test_insert_lead_lag_history_rejects_blank_history_id() -> None:
    with pytest.raises(ValueError, match="history_id"):
        insert_lead_lag_history(
            history_id=" ",
            lead_lag_analysis_id="ll-1",
            previous_result_id="res-1",
            new_result_id="res-2",
            previous_best_lag=3,
            new_best_lag=4,
            previous_correlation_at_best_lag=D("0.5"),
            new_correlation_at_best_lag=D("0.6"),
            superseded_at=_NOW,
        )


def test_assemble_lead_lag_history_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_lead_lag_history(_id())


def test_list_lead_lag_history_orders_by_superseded_at() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    first_history_id = _id()
    insert_lead_lag_history(
        history_id=first_history_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_best_lag=3,
        new_best_lag=4,
        previous_correlation_at_best_lag=D("0.5"),
        new_correlation_at_best_lag=D("0.6"),
        superseded_at=_NOW,
    )
    found = list_lead_lag_history(lead_lag_analysis_id)
    assert [h.history_id for h in found] == [first_history_id]


def test_list_lead_lag_history_empty_when_none_recorded() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    assert list_lead_lag_history(lead_lag_analysis_id) == ()


def test_get_lead_lag_analysis_row_returns_none_for_unknown_id() -> None:
    from aurum_core.analytics.lead_lag.repository import get_lead_lag_analysis_row

    assert get_lead_lag_analysis_row(_id()) is None


def test_get_lead_lag_result_row_returns_none_for_unknown_id() -> None:
    from aurum_core.analytics.lead_lag.repository import get_lead_lag_result_row

    assert get_lead_lag_result_row(_id()) is None


def test_get_lead_lag_history_row_returns_none_for_unknown_id() -> None:
    from aurum_core.analytics.lead_lag.repository import get_lead_lag_history_row

    assert get_lead_lag_history_row(_id()) is None


def test_list_lead_lag_analyses_by_method_empty_when_none_match() -> None:
    marker = f"unused-method-marker-{uuid4().hex[:8]}"
    assert list_lead_lag_analyses_by_method(marker) == ()


def test_list_lead_lag_analyses_by_dataset_empty_when_none_match() -> None:
    marker = f"unused-dataset-marker-{uuid4().hex[:8]}"
    assert list_lead_lag_analyses_by_dataset(marker) == ()


def test_list_lead_lag_history_multiple_links_ordered() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id=lead_lag_analysis_id)
    first_history_id = _id()
    insert_lead_lag_history(
        history_id=first_history_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_best_lag=3,
        new_best_lag=4,
        previous_correlation_at_best_lag=D("0.5"),
        new_correlation_at_best_lag=D("0.6"),
        superseded_at=_NOW,
    )
    second_history_id = _id()
    insert_lead_lag_history(
        history_id=second_history_id,
        lead_lag_analysis_id=lead_lag_analysis_id,
        previous_result_id="res-2",
        new_result_id="res-3",
        previous_best_lag=4,
        new_best_lag=-2,
        previous_correlation_at_best_lag=D("0.6"),
        new_correlation_at_best_lag=D("0.7"),
        superseded_at=_NOW + timedelta(seconds=1),
    )
    found = list_lead_lag_history(lead_lag_analysis_id)
    assert [h.history_id for h in found] == [first_history_id, second_history_id]
