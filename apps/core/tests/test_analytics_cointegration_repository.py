"""`analytics.cointegration.repository` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.cointegration.events import record_event
from aurum_core.analytics.cointegration.repository import (
    DuplicateCointegrationAnalysisError,
    DuplicateCointegrationHistoryError,
    DuplicateCointegrationResultError,
    assemble_cointegration_analysis,
    assemble_cointegration_history,
    assemble_cointegration_result,
    get_latest_cointegration_result,
    insert_cointegration_analysis,
    insert_cointegration_history,
    insert_cointegration_result,
    list_cointegration_analyses_by_dataset,
    list_cointegration_analyses_by_method,
    list_cointegration_history,
    list_historical_cointegration_results,
    list_strongest_cointegration_relationships,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id() -> str:
    return f"an-coint-repo-test-{uuid4().hex[:12]}"


def _insert_analysis(
    *,
    cointegration_analysis_id: str,
    cointegration_method: str = "engle_granger",
    marker: str | None = None,
    dataset_reference_b: str | None = "ref-b",
) -> str:
    insert_cointegration_analysis(
        cointegration_analysis_id=cointegration_analysis_id,
        analysis_id="parent-an-1",
        cointegration_method=cointegration_method,
        dataset_reference_a=marker or "ref-a",
        dataset_reference_b=dataset_reference_b,
        created_at=_NOW,
    )
    return cointegration_analysis_id


def _insert_result(
    *,
    cointegration_result_id: str,
    cointegration_analysis_id: str,
    test_statistic: Decimal | None = None,
    cointegration_detected: bool = True,
) -> str:
    test_statistic = D("-5.0") if test_statistic is None else test_statistic
    insert_cointegration_result(
        cointegration_result_id=cointegration_result_id,
        cointegration_analysis_id=cointegration_analysis_id,
        test_method="engle_granger",
        test_statistic=test_statistic,
        p_value=D("0.01"),
        critical_value_1pct=D("-3.5"),
        critical_value_5pct=D("-3.0"),
        critical_value_10pct=D("-2.7"),
        cointegration_detected=cointegration_detected,
        confidence_interval_lower=D("1.5"),
        confidence_interval_upper=D("2.5"),
        confidence_level=D("0.95"),
        sample_size=20,
        analysis_version="1.0.0",
        execution_reference="exe-1",
        created_at=_NOW,
    )
    return cointegration_result_id


# --- CointegrationAnalysis -------------------------------------------------


def test_insert_cointegration_analysis_creates_row_with_no_events_yet() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    ca = assemble_cointegration_analysis(cointegration_analysis_id)
    assert ca.status == "pending"
    assert ca.analysis_id == "parent-an-1"
    assert ca.cointegration_method == "engle_granger"
    assert ca.dataset_reference_a == "ref-a"
    assert ca.dataset_reference_b == "ref-b"


def test_insert_cointegration_analysis_allows_null_dataset_reference_b() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(
        cointegration_analysis_id=cointegration_analysis_id,
        cointegration_method="residual_stationarity",
        dataset_reference_b=None,
    )
    ca = assemble_cointegration_analysis(cointegration_analysis_id)
    assert ca.dataset_reference_b is None


def test_insert_cointegration_analysis_rejects_duplicate_id() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    with pytest.raises(DuplicateCointegrationAnalysisError):
        _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)


def test_insert_cointegration_analysis_rejects_blank_dataset_reference_a() -> None:
    with pytest.raises(ValueError, match="dataset_reference_a"):
        insert_cointegration_analysis(
            cointegration_analysis_id=_id(),
            analysis_id="an-1",
            cointegration_method="engle_granger",
            dataset_reference_a=" ",
            dataset_reference_b="ref-b",
            created_at=_NOW,
        )


def test_insert_cointegration_analysis_rejects_blank_dataset_reference_b() -> None:
    with pytest.raises(ValueError, match="dataset_reference_b"):
        insert_cointegration_analysis(
            cointegration_analysis_id=_id(),
            analysis_id="an-1",
            cointegration_method="engle_granger",
            dataset_reference_a="ref-a",
            dataset_reference_b=" ",
            created_at=_NOW,
        )


def test_insert_cointegration_analysis_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_cointegration_analysis(
            cointegration_analysis_id=_id(),
            analysis_id="an-1",
            cointegration_method="engle_granger",
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_cointegration_analysis_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_cointegration_analysis(_id())


def test_cointegration_analysis_status_resolves_from_latest_event() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    assert (
        assemble_cointegration_analysis(cointegration_analysis_id).status == "pending"
    )

    record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    assert (
        assemble_cointegration_analysis(cointegration_analysis_id).status == "running"
    )

    record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_RUN_COMPLETED",
        payload={"cointegration_result_id": "res-1"},
        recorded_at=_NOW,
    )
    assert (
        assemble_cointegration_analysis(cointegration_analysis_id).status == "completed"
    )

    record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_SUPERSEDED",
        payload={"previous_result_id": "res-1", "new_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert (
        assemble_cointegration_analysis(cointegration_analysis_id).status
        == "superseded"
    )

    record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_ANALYSIS_ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert (
        assemble_cointegration_analysis(cointegration_analysis_id).status == "archived"
    )


def test_cointegration_analysis_status_is_monotonic_under_repeated_events() -> None:
    """Firing `COINTEGRATION_RUN_STARTED`/`COINTEGRATION_RUN_COMPLETED`
    again (as a re-run legitimately does) must never regress an
    already-`superseded` status back to `running`/`completed`
    (ADR-0043 Decision)."""
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_RUN_COMPLETED",
        payload={"cointegration_result_id": "res-1"},
        recorded_at=_NOW,
    )
    record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_SUPERSEDED",
        payload={"previous_result_id": "res-1", "new_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert (
        assemble_cointegration_analysis(cointegration_analysis_id).status
        == "superseded"
    )

    record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_RUN_COMPLETED",
        payload={"cointegration_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert (
        assemble_cointegration_analysis(cointegration_analysis_id).status
        == "superseded"
    )


def test_list_cointegration_analyses_by_method_filters() -> None:
    marker = f"method-marker-{uuid4().hex[:8]}"
    coint_id = _id()
    insert_cointegration_analysis(
        cointegration_analysis_id=coint_id,
        analysis_id="an-1",
        cointegration_method=marker,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )
    found = list_cointegration_analyses_by_method(marker)
    assert [a.cointegration_analysis_id for a in found] == [coint_id]


def test_list_cointegration_analyses_by_dataset_matches_either_side() -> None:
    marker = f"dataset-marker-{uuid4().hex[:8]}"
    id_a = _id()
    insert_cointegration_analysis(
        cointegration_analysis_id=id_a,
        analysis_id="an-1",
        cointegration_method="engle_granger",
        dataset_reference_a=marker,
        dataset_reference_b="unrelated",
        created_at=_NOW,
    )
    id_b = _id()
    insert_cointegration_analysis(
        cointegration_analysis_id=id_b,
        analysis_id="an-1",
        cointegration_method="engle_granger",
        dataset_reference_a="unrelated",
        dataset_reference_b=marker,
        created_at=_NOW,
    )
    found = {
        a.cointegration_analysis_id
        for a in list_cointegration_analyses_by_dataset(marker)
    }
    assert found == {id_a, id_b}


def test_insert_cointegration_analysis_accepts_unknown_cointegration_method_string() -> (
    None
):
    """The database layer itself does not validate `cointegration_method`
    against the closed vocabulary -- that gate lives in
    `statistics.is_valid_cointegration_method`/`runner
    .run_cointegration_analysis`, not in
    `insert_cointegration_analysis`."""
    cointegration_analysis_id = _id()
    insert_cointegration_analysis(
        cointegration_analysis_id=cointegration_analysis_id,
        analysis_id="an-1",
        cointegration_method="a_future_method",
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )
    assert (
        assemble_cointegration_analysis(cointegration_analysis_id).cointegration_method
        == "a_future_method"
    )


# --- CointegrationResult -------------------------------------------------


def test_insert_cointegration_result_creates_row() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    result_id = _id()
    _insert_result(
        cointegration_result_id=result_id,
        cointegration_analysis_id=cointegration_analysis_id,
    )
    result = assemble_cointegration_result(result_id)
    assert result.cointegration_analysis_id == cointegration_analysis_id
    assert result.test_method == "engle_granger"
    assert result.test_statistic == D("-5.0")
    assert result.p_value == D("0.01")
    assert result.critical_value_1pct == D("-3.5")
    assert result.critical_value_5pct == D("-3.0")
    assert result.critical_value_10pct == D("-2.7")
    assert result.cointegration_detected is True
    assert result.confidence_interval_lower == D("1.5")
    assert result.confidence_interval_upper == D("2.5")
    assert result.confidence_level == D("0.95")
    assert result.sample_size == 20
    assert result.analysis_version == "1.0.0"
    assert result.execution_reference == "exe-1"


def test_insert_cointegration_result_allows_null_confidence_interval() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(
        cointegration_analysis_id=cointegration_analysis_id,
        cointegration_method="residual_stationarity",
        dataset_reference_b=None,
    )
    result_id = _id()
    insert_cointegration_result(
        cointegration_result_id=result_id,
        cointegration_analysis_id=cointegration_analysis_id,
        test_method="residual_stationarity",
        test_statistic=D("-4.0"),
        p_value=D("0.02"),
        critical_value_1pct=D("-3.5"),
        critical_value_5pct=D("-3.0"),
        critical_value_10pct=D("-2.7"),
        cointegration_detected=True,
        confidence_interval_lower=None,
        confidence_interval_upper=None,
        confidence_level=None,
        sample_size=20,
        analysis_version="1.0.0",
        execution_reference="exe-1",
        created_at=_NOW,
    )
    result = assemble_cointegration_result(result_id)
    assert result.confidence_interval_lower is None
    assert result.confidence_interval_upper is None
    assert result.confidence_level is None


def test_insert_cointegration_result_rejects_duplicate_id() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    result_id = _id()
    _insert_result(
        cointegration_result_id=result_id,
        cointegration_analysis_id=cointegration_analysis_id,
    )
    with pytest.raises(DuplicateCointegrationResultError):
        _insert_result(
            cointegration_result_id=result_id,
            cointegration_analysis_id=cointegration_analysis_id,
        )


def test_insert_cointegration_result_rejects_sample_size_below_four() -> None:
    with pytest.raises(ValueError, match="sample_size"):
        insert_cointegration_result(
            cointegration_result_id=_id(),
            cointegration_analysis_id="ca-1",
            test_method="engle_granger",
            test_statistic=D("-5.0"),
            p_value=D("0.01"),
            critical_value_1pct=D("-3.5"),
            critical_value_5pct=D("-3.0"),
            critical_value_10pct=D("-2.7"),
            cointegration_detected=True,
            confidence_interval_lower=D("1.5"),
            confidence_interval_upper=D("2.5"),
            confidence_level=D("0.95"),
            sample_size=3,
            analysis_version="1.0.0",
            execution_reference="exe-1",
            created_at=_NOW,
        )


def test_assemble_cointegration_result_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_cointegration_result(_id())


def test_list_historical_cointegration_results_orders_by_created_at() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    first_id = _id()
    _insert_result(
        cointegration_result_id=first_id,
        cointegration_analysis_id=cointegration_analysis_id,
    )
    second_id = _id()
    _insert_result(
        cointegration_result_id=second_id,
        cointegration_analysis_id=cointegration_analysis_id,
    )
    found = list_historical_cointegration_results(cointegration_analysis_id)
    assert [r.cointegration_result_id for r in found] == [first_id, second_id]


def test_list_historical_cointegration_results_empty_when_none_recorded() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    assert list_historical_cointegration_results(cointegration_analysis_id) == ()


def test_get_latest_cointegration_result_returns_most_recent() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    _insert_result(
        cointegration_result_id=_id(),
        cointegration_analysis_id=cointegration_analysis_id,
    )
    latest_id = _id()
    _insert_result(
        cointegration_result_id=latest_id,
        cointegration_analysis_id=cointegration_analysis_id,
    )
    latest = get_latest_cointegration_result(cointegration_analysis_id)
    assert latest is not None
    assert latest.cointegration_result_id == latest_id


def test_get_latest_cointegration_result_returns_none_when_no_results() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    assert get_latest_cointegration_result(cointegration_analysis_id) is None


def test_list_strongest_cointegration_relationships_orders_by_absolute_statistic_desc() -> (
    None
):
    marker_analysis = _id()
    _insert_analysis(cointegration_analysis_id=marker_analysis)
    strong_id = _id()
    _insert_result(
        cointegration_result_id=strong_id,
        cointegration_analysis_id=marker_analysis,
        test_statistic=D("-9.5"),
    )
    weak_id = _id()
    _insert_result(
        cointegration_result_id=weak_id,
        cointegration_analysis_id=marker_analysis,
        test_statistic=D("-0.1"),
    )
    found = [
        r.cointegration_result_id
        for r in list_strongest_cointegration_relationships(limit=10_000)
        if r.cointegration_result_id in {strong_id, weak_id}
    ]
    assert found == [strong_id, weak_id]


def test_list_strongest_cointegration_relationships_rejects_non_positive_limit() -> (
    None
):
    with pytest.raises(ValueError, match="limit"):
        list_strongest_cointegration_relationships(limit=0)


def test_list_strongest_cointegration_relationships_respects_limit() -> None:
    found = list_strongest_cointegration_relationships(limit=1)
    assert len(found) <= 1


# --- CointegrationHistory -------------------------------------------------


def test_insert_cointegration_history_creates_row() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    previous_id = _id()
    _insert_result(
        cointegration_result_id=previous_id,
        cointegration_analysis_id=cointegration_analysis_id,
    )
    new_result_id = _id()
    _insert_result(
        cointegration_result_id=new_result_id,
        cointegration_analysis_id=cointegration_analysis_id,
    )
    history_id = _id()
    insert_cointegration_history(
        history_id=history_id,
        cointegration_analysis_id=cointegration_analysis_id,
        previous_result_id=previous_id,
        new_result_id=new_result_id,
        previous_test_statistic=D("-5.0"),
        new_test_statistic=D("-6.0"),
        previous_cointegration_detected=True,
        new_cointegration_detected=False,
        superseded_at=_NOW,
    )
    history = assemble_cointegration_history(history_id)
    assert history.cointegration_analysis_id == cointegration_analysis_id
    assert history.previous_result_id == previous_id
    assert history.new_result_id == new_result_id
    assert history.previous_test_statistic == D("-5.0")
    assert history.new_test_statistic == D("-6.0")
    assert history.previous_cointegration_detected is True
    assert history.new_cointegration_detected is False


def test_insert_cointegration_history_rejects_duplicate_id() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    history_id = _id()
    insert_cointegration_history(
        history_id=history_id,
        cointegration_analysis_id=cointegration_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_test_statistic=D("-5.0"),
        new_test_statistic=D("-6.0"),
        previous_cointegration_detected=True,
        new_cointegration_detected=True,
        superseded_at=_NOW,
    )
    with pytest.raises(DuplicateCointegrationHistoryError):
        insert_cointegration_history(
            history_id=history_id,
            cointegration_analysis_id=cointegration_analysis_id,
            previous_result_id="res-1",
            new_result_id="res-3",
            previous_test_statistic=D("-5.0"),
            new_test_statistic=D("-7.0"),
            previous_cointegration_detected=True,
            new_cointegration_detected=True,
            superseded_at=_NOW,
        )


def test_insert_cointegration_history_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="superseded_at"):
        insert_cointegration_history(
            history_id=_id(),
            cointegration_analysis_id="ca-1",
            previous_result_id="res-1",
            new_result_id="res-2",
            previous_test_statistic=D("-5.0"),
            new_test_statistic=D("-6.0"),
            previous_cointegration_detected=True,
            new_cointegration_detected=True,
            superseded_at=datetime(2024, 1, 1),
        )


def test_insert_cointegration_history_rejects_blank_history_id() -> None:
    with pytest.raises(ValueError, match="history_id"):
        insert_cointegration_history(
            history_id=" ",
            cointegration_analysis_id="ca-1",
            previous_result_id="res-1",
            new_result_id="res-2",
            previous_test_statistic=D("-5.0"),
            new_test_statistic=D("-6.0"),
            previous_cointegration_detected=True,
            new_cointegration_detected=True,
            superseded_at=_NOW,
        )


def test_assemble_cointegration_history_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_cointegration_history(_id())


def test_list_cointegration_history_orders_by_superseded_at() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    first_history_id = _id()
    insert_cointegration_history(
        history_id=first_history_id,
        cointegration_analysis_id=cointegration_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_test_statistic=D("-5.0"),
        new_test_statistic=D("-6.0"),
        previous_cointegration_detected=True,
        new_cointegration_detected=True,
        superseded_at=_NOW,
    )
    found = list_cointegration_history(cointegration_analysis_id)
    assert [h.history_id for h in found] == [first_history_id]


def test_list_cointegration_history_empty_when_none_recorded() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    assert list_cointegration_history(cointegration_analysis_id) == ()


def test_list_cointegration_history_multiple_links_ordered() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id=cointegration_analysis_id)
    first_history_id = _id()
    insert_cointegration_history(
        history_id=first_history_id,
        cointegration_analysis_id=cointegration_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_test_statistic=D("-5.0"),
        new_test_statistic=D("-6.0"),
        previous_cointegration_detected=True,
        new_cointegration_detected=True,
        superseded_at=_NOW,
    )
    second_history_id = _id()
    insert_cointegration_history(
        history_id=second_history_id,
        cointegration_analysis_id=cointegration_analysis_id,
        previous_result_id="res-2",
        new_result_id="res-3",
        previous_test_statistic=D("-6.0"),
        new_test_statistic=D("-7.0"),
        previous_cointegration_detected=True,
        new_cointegration_detected=False,
        superseded_at=_NOW,
    )
    found = list_cointegration_history(cointegration_analysis_id)
    assert [h.history_id for h in found] == [first_history_id, second_history_id]
