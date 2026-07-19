"""`analytics.correlation.repository` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.correlation.events import record_event
from aurum_core.analytics.correlation.repository import (
    DuplicateCorrelationAnalysisError,
    DuplicateCorrelationHistoryError,
    DuplicateCorrelationResultError,
    assemble_correlation_analysis,
    assemble_correlation_history,
    assemble_correlation_result,
    get_latest_correlation_result,
    insert_correlation_analysis,
    insert_correlation_history,
    insert_correlation_result,
    list_correlation_analyses_by_dataset,
    list_correlation_analyses_by_method,
    list_correlation_history,
    list_historical_correlation_results,
    list_strongest_correlations,
    list_weakest_correlations,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id() -> str:
    return f"an-corr-repo-test-{uuid4().hex[:12]}"


def _insert_analysis(
    *,
    correlation_analysis_id: str,
    correlation_method: str = "pearson",
    marker: str | None = None,
) -> str:
    insert_correlation_analysis(
        correlation_analysis_id=correlation_analysis_id,
        analysis_id="parent-an-1",
        correlation_method=correlation_method,
        dataset_reference_a=marker or "ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )
    return correlation_analysis_id


def _insert_result(
    *,
    correlation_result_id: str,
    correlation_analysis_id: str,
    coefficient: Decimal | None = None,
) -> str:
    coefficient = D("0.5") if coefficient is None else coefficient
    insert_correlation_result(
        correlation_result_id=correlation_result_id,
        correlation_analysis_id=correlation_analysis_id,
        correlation_method="pearson",
        correlation_coefficient=coefficient,
        p_value=D("0.05"),
        sample_size=10,
        confidence_interval_lower=D("0.2"),
        confidence_interval_upper=D("0.8"),
        confidence_level=D("0.95"),
        analysis_version="1.0.0",
        execution_reference="exe-1",
        created_at=_NOW,
    )
    return correlation_result_id


# --- CorrelationAnalysis -------------------------------------------------


def test_insert_correlation_analysis_creates_row_with_no_events_yet() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    ca = assemble_correlation_analysis(correlation_analysis_id)
    assert ca.status == "pending"
    assert ca.analysis_id == "parent-an-1"
    assert ca.correlation_method == "pearson"
    assert ca.dataset_reference_a == "ref-a"
    assert ca.dataset_reference_b == "ref-b"


def test_insert_correlation_analysis_rejects_duplicate_id() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    with pytest.raises(DuplicateCorrelationAnalysisError):
        _insert_analysis(correlation_analysis_id=correlation_analysis_id)


def test_insert_correlation_analysis_rejects_blank_dataset_reference_a() -> None:
    with pytest.raises(ValueError, match="dataset_reference_a"):
        insert_correlation_analysis(
            correlation_analysis_id=_id(),
            analysis_id="an-1",
            correlation_method="pearson",
            dataset_reference_a=" ",
            dataset_reference_b="ref-b",
            created_at=_NOW,
        )


def test_insert_correlation_analysis_rejects_blank_dataset_reference_b() -> None:
    with pytest.raises(ValueError, match="dataset_reference_b"):
        insert_correlation_analysis(
            correlation_analysis_id=_id(),
            analysis_id="an-1",
            correlation_method="pearson",
            dataset_reference_a="ref-a",
            dataset_reference_b=" ",
            created_at=_NOW,
        )


def test_insert_correlation_analysis_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_correlation_analysis(
            correlation_analysis_id=_id(),
            analysis_id="an-1",
            correlation_method="pearson",
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_correlation_analysis_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_correlation_analysis(_id())


def test_correlation_analysis_status_resolves_from_latest_event() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    assert assemble_correlation_analysis(correlation_analysis_id).status == "pending"

    record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_correlation_analysis(correlation_analysis_id).status == "running"

    record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_RUN_COMPLETED",
        payload={"correlation_result_id": "res-1"},
        recorded_at=_NOW,
    )
    assert assemble_correlation_analysis(correlation_analysis_id).status == "completed"

    record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_SUPERSEDED",
        payload={"previous_result_id": "res-1", "new_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert assemble_correlation_analysis(correlation_analysis_id).status == "superseded"

    record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_ANALYSIS_ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_correlation_analysis(correlation_analysis_id).status == "archived"


def test_correlation_analysis_status_is_monotonic_under_repeated_events() -> None:
    """Firing `CORRELATION_RUN_STARTED`/`CORRELATION_RUN_COMPLETED`
    again (as a re-run legitimately does) must never regress an
    already-`superseded` status back to `running`/`completed`
    (ADR-0042 Decision)."""
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_RUN_COMPLETED",
        payload={"correlation_result_id": "res-1"},
        recorded_at=_NOW,
    )
    record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_SUPERSEDED",
        payload={"previous_result_id": "res-1", "new_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert assemble_correlation_analysis(correlation_analysis_id).status == "superseded"

    # Re-fire STARTED and COMPLETED again, as a genuine re-run does.
    record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_RUN_COMPLETED",
        payload={"correlation_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert assemble_correlation_analysis(correlation_analysis_id).status == "superseded"


def test_list_correlation_analyses_by_method_filters() -> None:
    marker = f"method-marker-{uuid4().hex[:8]}"
    pearson_id = _id()
    insert_correlation_analysis(
        correlation_analysis_id=pearson_id,
        analysis_id="an-1",
        correlation_method=marker,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )
    found = list_correlation_analyses_by_method(marker)
    assert [a.correlation_analysis_id for a in found] == [pearson_id]


def test_list_correlation_analyses_by_dataset_matches_either_side() -> None:
    marker = f"dataset-marker-{uuid4().hex[:8]}"
    id_a = _id()
    insert_correlation_analysis(
        correlation_analysis_id=id_a,
        analysis_id="an-1",
        correlation_method="pearson",
        dataset_reference_a=marker,
        dataset_reference_b="unrelated",
        created_at=_NOW,
    )
    id_b = _id()
    insert_correlation_analysis(
        correlation_analysis_id=id_b,
        analysis_id="an-1",
        correlation_method="pearson",
        dataset_reference_a="unrelated",
        dataset_reference_b=marker,
        created_at=_NOW,
    )
    found = {
        a.correlation_analysis_id for a in list_correlation_analyses_by_dataset(marker)
    }
    assert found == {id_a, id_b}


# --- CorrelationResult -------------------------------------------------


def test_insert_correlation_result_creates_row() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    result_id = _id()
    _insert_result(
        correlation_result_id=result_id, correlation_analysis_id=correlation_analysis_id
    )
    result = assemble_correlation_result(result_id)
    assert result.correlation_analysis_id == correlation_analysis_id
    assert result.correlation_method == "pearson"
    assert result.correlation_coefficient == D("0.5")
    assert result.p_value == D("0.05")
    assert result.sample_size == 10
    assert result.confidence_interval_lower == D("0.2")
    assert result.confidence_interval_upper == D("0.8")
    assert result.confidence_level == D("0.95")
    assert result.analysis_version == "1.0.0"
    assert result.execution_reference == "exe-1"


def test_insert_correlation_result_rejects_duplicate_id() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    result_id = _id()
    _insert_result(
        correlation_result_id=result_id, correlation_analysis_id=correlation_analysis_id
    )
    with pytest.raises(DuplicateCorrelationResultError):
        _insert_result(
            correlation_result_id=result_id,
            correlation_analysis_id=correlation_analysis_id,
        )


def test_insert_correlation_result_rejects_sample_size_below_two() -> None:
    with pytest.raises(ValueError, match="sample_size"):
        insert_correlation_result(
            correlation_result_id=_id(),
            correlation_analysis_id="ca-1",
            correlation_method="pearson",
            correlation_coefficient=D("0.5"),
            p_value=D("0.05"),
            sample_size=1,
            confidence_interval_lower=D("0.2"),
            confidence_interval_upper=D("0.8"),
            confidence_level=D("0.95"),
            analysis_version="1.0.0",
            execution_reference="exe-1",
            created_at=_NOW,
        )


def test_assemble_correlation_result_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_correlation_result(_id())


def test_list_historical_correlation_results_orders_by_created_at() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    first_id = _id()
    _insert_result(
        correlation_result_id=first_id, correlation_analysis_id=correlation_analysis_id
    )
    second_id = _id()
    _insert_result(
        correlation_result_id=second_id, correlation_analysis_id=correlation_analysis_id
    )
    found = list_historical_correlation_results(correlation_analysis_id)
    assert [r.correlation_result_id for r in found] == [first_id, second_id]


def test_get_latest_correlation_result_returns_most_recent() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    _insert_result(
        correlation_result_id=_id(), correlation_analysis_id=correlation_analysis_id
    )
    latest_id = _id()
    _insert_result(
        correlation_result_id=latest_id, correlation_analysis_id=correlation_analysis_id
    )
    latest = get_latest_correlation_result(correlation_analysis_id)
    assert latest is not None
    assert latest.correlation_result_id == latest_id


def test_get_latest_correlation_result_returns_none_when_no_results() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    assert get_latest_correlation_result(correlation_analysis_id) is None


def test_list_strongest_correlations_orders_by_absolute_coefficient_desc() -> None:
    marker_analysis = _id()
    _insert_analysis(correlation_analysis_id=marker_analysis)
    strong_id = _id()
    _insert_result(
        correlation_result_id=strong_id,
        correlation_analysis_id=marker_analysis,
        coefficient=D("-0.95"),
    )
    weak_id = _id()
    _insert_result(
        correlation_result_id=weak_id,
        correlation_analysis_id=marker_analysis,
        coefficient=D("0.1"),
    )
    found = [
        r.correlation_result_id
        for r in list_strongest_correlations(limit=10_000)
        if r.correlation_result_id in {strong_id, weak_id}
    ]
    assert found == [strong_id, weak_id]


def test_list_weakest_correlations_orders_by_absolute_coefficient_asc() -> None:
    marker_analysis = _id()
    _insert_analysis(correlation_analysis_id=marker_analysis)
    strong_id = _id()
    _insert_result(
        correlation_result_id=strong_id,
        correlation_analysis_id=marker_analysis,
        coefficient=D("-0.95"),
    )
    weak_id = _id()
    _insert_result(
        correlation_result_id=weak_id,
        correlation_analysis_id=marker_analysis,
        coefficient=D("0.1"),
    )
    found = [
        r.correlation_result_id
        for r in list_weakest_correlations(limit=10_000)
        if r.correlation_result_id in {strong_id, weak_id}
    ]
    assert found == [weak_id, strong_id]


def test_list_strongest_correlations_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_strongest_correlations(limit=0)


def test_list_weakest_correlations_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_weakest_correlations(limit=-1)


def test_list_strongest_correlations_respects_limit() -> None:
    found = list_strongest_correlations(limit=1)
    assert len(found) <= 1


# --- CorrelationHistory -------------------------------------------------


def test_insert_correlation_history_creates_row() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    previous_id = _id()
    _insert_result(
        correlation_result_id=previous_id,
        correlation_analysis_id=correlation_analysis_id,
    )
    new_id_ = _id()
    _insert_result(
        correlation_result_id=new_id_, correlation_analysis_id=correlation_analysis_id
    )
    history_id = _id()
    insert_correlation_history(
        history_id=history_id,
        correlation_analysis_id=correlation_analysis_id,
        previous_result_id=previous_id,
        new_result_id=new_id_,
        previous_coefficient=D("0.5"),
        new_coefficient=D("0.6"),
        superseded_at=_NOW,
    )
    history = assemble_correlation_history(history_id)
    assert history.correlation_analysis_id == correlation_analysis_id
    assert history.previous_result_id == previous_id
    assert history.new_result_id == new_id_
    assert history.previous_coefficient == D("0.5")
    assert history.new_coefficient == D("0.6")


def test_insert_correlation_history_rejects_duplicate_id() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    history_id = _id()
    insert_correlation_history(
        history_id=history_id,
        correlation_analysis_id=correlation_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_coefficient=D("0.5"),
        new_coefficient=D("0.6"),
        superseded_at=_NOW,
    )
    with pytest.raises(DuplicateCorrelationHistoryError):
        insert_correlation_history(
            history_id=history_id,
            correlation_analysis_id=correlation_analysis_id,
            previous_result_id="res-1",
            new_result_id="res-3",
            previous_coefficient=D("0.5"),
            new_coefficient=D("0.7"),
            superseded_at=_NOW,
        )


def test_insert_correlation_history_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="superseded_at"):
        insert_correlation_history(
            history_id=_id(),
            correlation_analysis_id="ca-1",
            previous_result_id="res-1",
            new_result_id="res-2",
            previous_coefficient=D("0.5"),
            new_coefficient=D("0.6"),
            superseded_at=datetime(2024, 1, 1),
        )


def test_assemble_correlation_history_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_correlation_history(_id())


def test_list_correlation_history_orders_by_superseded_at() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    first_history_id = _id()
    insert_correlation_history(
        history_id=first_history_id,
        correlation_analysis_id=correlation_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_coefficient=D("0.5"),
        new_coefficient=D("0.6"),
        superseded_at=_NOW,
    )
    found = list_correlation_history(correlation_analysis_id)
    assert [h.history_id for h in found] == [first_history_id]


def test_list_correlation_history_empty_when_none_recorded() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    assert list_correlation_history(correlation_analysis_id) == ()


def test_list_correlation_history_multiple_links_ordered() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    first_history_id = _id()
    insert_correlation_history(
        history_id=first_history_id,
        correlation_analysis_id=correlation_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_coefficient=D("0.5"),
        new_coefficient=D("0.6"),
        superseded_at=_NOW,
    )
    second_history_id = _id()
    insert_correlation_history(
        history_id=second_history_id,
        correlation_analysis_id=correlation_analysis_id,
        previous_result_id="res-2",
        new_result_id="res-3",
        previous_coefficient=D("0.6"),
        new_coefficient=D("0.7"),
        superseded_at=_NOW,
    )
    found = list_correlation_history(correlation_analysis_id)
    assert [h.history_id for h in found] == [first_history_id, second_history_id]


def test_insert_correlation_history_rejects_blank_history_id() -> None:
    with pytest.raises(ValueError, match="history_id"):
        insert_correlation_history(
            history_id=" ",
            correlation_analysis_id="ca-1",
            previous_result_id="res-1",
            new_result_id="res-2",
            previous_coefficient=D("0.5"),
            new_coefficient=D("0.6"),
            superseded_at=_NOW,
        )


def test_insert_correlation_analysis_accepts_unknown_correlation_method_string() -> (
    None
):
    """The database layer itself does not validate `correlation_method`
    against the closed vocabulary -- that gate lives in
    `statistics.is_valid_correlation_method`/`runner.run_correlation`,
    not in `insert_correlation_analysis`."""
    correlation_analysis_id = _id()
    insert_correlation_analysis(
        correlation_analysis_id=correlation_analysis_id,
        analysis_id="an-1",
        correlation_method="a_future_method",
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )
    assert (
        assemble_correlation_analysis(correlation_analysis_id).correlation_method
        == "a_future_method"
    )


def test_list_historical_correlation_results_empty_when_none_recorded() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id=correlation_analysis_id)
    assert list_historical_correlation_results(correlation_analysis_id) == ()
