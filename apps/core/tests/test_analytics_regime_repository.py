"""`analytics.regime.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.regime.events import record_event
from aurum_core.analytics.regime.repository import (
    DuplicateRegimeAnalysisError,
    DuplicateRegimeHistoryError,
    DuplicateRegimeResultError,
    RegimeDuration,
    assemble_regime_analysis,
    assemble_regime_history,
    assemble_regime_result,
    compute_regime_duration,
    get_latest_regime_result,
    insert_regime_analysis,
    insert_regime_history,
    insert_regime_result,
    list_historical_regime_results,
    list_regime_analyses_by_dataset,
    list_regime_analyses_by_method,
    list_regime_history,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id() -> str:
    return f"an-regime-repo-test-{uuid4().hex[:12]}"


def _insert_analysis(
    *,
    regime_analysis_id: str,
    regime_method: str = "market_state_classification",
    marker: str | None = None,
) -> str:
    insert_regime_analysis(
        regime_analysis_id=regime_analysis_id,
        analysis_id="parent-an-1",
        regime_method=regime_method,
        dataset_reference=marker or "ref-a",
        created_at=_NOW,
    )
    return regime_analysis_id


def _insert_result(
    *,
    regime_result_id: str,
    regime_analysis_id: str,
    regime_classification: str = "trending",
    confidence: Decimal | None = None,
    transition_detected: bool = False,
    transition_strength: Decimal | None = None,
    created_at: datetime | None = None,
) -> str:
    confidence = D("0.8") if confidence is None else confidence
    transition_strength = D("0") if transition_strength is None else transition_strength
    insert_regime_result(
        regime_result_id=regime_result_id,
        regime_analysis_id=regime_analysis_id,
        analysis_method="market_state_classification",
        regime_classification=regime_classification,
        confidence=confidence,
        transition_detected=transition_detected,
        transition_strength=transition_strength,
        sample_size=20,
        analysis_version="1.0.0",
        execution_reference="exe-1",
        created_at=created_at or _NOW,
    )
    return regime_result_id


# --- RegimeAnalysis -------------------------------------------------


def test_insert_regime_analysis_creates_row_with_no_events_yet() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    ra = assemble_regime_analysis(regime_analysis_id)
    assert ra.status == "pending"
    assert ra.analysis_id == "parent-an-1"
    assert ra.regime_method == "market_state_classification"
    assert ra.dataset_reference == "ref-a"


def test_insert_regime_analysis_rejects_duplicate_id() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    with pytest.raises(DuplicateRegimeAnalysisError):
        _insert_analysis(regime_analysis_id=regime_analysis_id)


def test_insert_regime_analysis_rejects_blank_dataset_reference() -> None:
    with pytest.raises(ValueError, match="dataset_reference"):
        insert_regime_analysis(
            regime_analysis_id=_id(),
            analysis_id="an-1",
            regime_method="market_state_classification",
            dataset_reference=" ",
            created_at=_NOW,
        )


def test_insert_regime_analysis_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_regime_analysis(
            regime_analysis_id=_id(),
            analysis_id="an-1",
            regime_method="market_state_classification",
            dataset_reference="ref-a",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_regime_analysis_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_regime_analysis(_id())


def test_regime_analysis_status_resolves_from_latest_event() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    assert assemble_regime_analysis(regime_analysis_id).status == "pending"

    record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_regime_analysis(regime_analysis_id).status == "running"

    record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_RUN_COMPLETED",
        payload={"regime_result_id": "res-1"},
        recorded_at=_NOW,
    )
    assert assemble_regime_analysis(regime_analysis_id).status == "completed"

    record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_SUPERSEDED",
        payload={"previous_result_id": "res-1", "new_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert assemble_regime_analysis(regime_analysis_id).status == "superseded"

    record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_ANALYSIS_ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_regime_analysis(regime_analysis_id).status == "archived"


def test_regime_analysis_status_is_monotonic_under_repeated_events() -> None:
    """Firing `REGIME_RUN_STARTED`/`REGIME_RUN_COMPLETED` again (as a
    re-run legitimately does) must never regress an already-
    `superseded` status back to `running`/`completed` (ADR-0045
    Decision)."""
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_RUN_COMPLETED",
        payload={"regime_result_id": "res-1"},
        recorded_at=_NOW,
    )
    record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_SUPERSEDED",
        payload={"previous_result_id": "res-1", "new_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert assemble_regime_analysis(regime_analysis_id).status == "superseded"

    record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_RUN_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_RUN_COMPLETED",
        payload={"regime_result_id": "res-2"},
        recorded_at=_NOW,
    )
    assert assemble_regime_analysis(regime_analysis_id).status == "superseded"


def test_list_regime_analyses_by_method_filters() -> None:
    marker = f"method-marker-{uuid4().hex[:8]}"
    regime_id = _id()
    insert_regime_analysis(
        regime_analysis_id=regime_id,
        analysis_id="an-1",
        regime_method=marker,
        dataset_reference="ref-a",
        created_at=_NOW,
    )
    found = list_regime_analyses_by_method(marker)
    assert [a.regime_analysis_id for a in found] == [regime_id]


def test_list_regime_analyses_by_dataset_filters() -> None:
    marker = f"dataset-marker-{uuid4().hex[:8]}"
    regime_id = _id()
    insert_regime_analysis(
        regime_analysis_id=regime_id,
        analysis_id="an-1",
        regime_method="market_state_classification",
        dataset_reference=marker,
        created_at=_NOW,
    )
    found = list_regime_analyses_by_dataset(marker)
    assert [a.regime_analysis_id for a in found] == [regime_id]


def test_insert_regime_analysis_accepts_unknown_method_string() -> None:
    """The database layer itself does not validate `regime_method`
    against the closed vocabulary -- that gate lives in `statistics
    .is_valid_regime_method`/`runner.run_regime_analysis`, not in
    `insert_regime_analysis`."""
    regime_analysis_id = _id()
    insert_regime_analysis(
        regime_analysis_id=regime_analysis_id,
        analysis_id="an-1",
        regime_method="a_future_method",
        dataset_reference="ref-a",
        created_at=_NOW,
    )
    assert (
        assemble_regime_analysis(regime_analysis_id).regime_method == "a_future_method"
    )


# --- RegimeResult -------------------------------------------------


def test_insert_regime_result_creates_row() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    result_id = _id()
    _insert_result(regime_result_id=result_id, regime_analysis_id=regime_analysis_id)
    result = assemble_regime_result(result_id)
    assert result.regime_analysis_id == regime_analysis_id
    assert result.analysis_method == "market_state_classification"
    assert result.regime_classification == "trending"
    assert result.confidence == D("0.8")
    assert result.transition_detected is False
    assert result.transition_strength == D("0")
    assert result.sample_size == 20
    assert result.analysis_version == "1.0.0"
    assert result.execution_reference == "exe-1"


def test_insert_regime_result_rejects_duplicate_id() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    result_id = _id()
    _insert_result(regime_result_id=result_id, regime_analysis_id=regime_analysis_id)
    with pytest.raises(DuplicateRegimeResultError):
        _insert_result(
            regime_result_id=result_id, regime_analysis_id=regime_analysis_id
        )


def test_insert_regime_result_rejects_sample_size_below_three() -> None:
    with pytest.raises(ValueError, match="sample_size"):
        insert_regime_result(
            regime_result_id=_id(),
            regime_analysis_id="ra-1",
            analysis_method="market_state_classification",
            regime_classification="trending",
            confidence=D("0.8"),
            transition_detected=False,
            transition_strength=D("0"),
            sample_size=2,
            analysis_version="1.0.0",
            execution_reference="exe-1",
            created_at=_NOW,
        )


def test_assemble_regime_result_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_regime_result(_id())


def test_regime_result_supports_transition_detected_true() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    result_id = _id()
    _insert_result(
        regime_result_id=result_id,
        regime_analysis_id=regime_analysis_id,
        transition_detected=True,
        transition_strength=D("0.3"),
    )
    result = assemble_regime_result(result_id)
    assert result.transition_detected is True
    assert result.transition_strength == D("0.3")


def test_list_historical_regime_results_orders_by_created_at() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    first_id = _id()
    _insert_result(
        regime_result_id=first_id,
        regime_analysis_id=regime_analysis_id,
        created_at=_NOW,
    )
    second_id = _id()
    _insert_result(
        regime_result_id=second_id,
        regime_analysis_id=regime_analysis_id,
        created_at=_NOW + timedelta(seconds=1),
    )
    found = list_historical_regime_results(regime_analysis_id)
    assert [r.regime_result_id for r in found] == [first_id, second_id]


def test_list_historical_regime_results_empty_when_none_recorded() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    assert list_historical_regime_results(regime_analysis_id) == ()


def test_get_latest_regime_result_returns_most_recent() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    _insert_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        created_at=_NOW,
    )
    latest_id = _id()
    _insert_result(
        regime_result_id=latest_id,
        regime_analysis_id=regime_analysis_id,
        created_at=_NOW + timedelta(seconds=1),
    )
    latest = get_latest_regime_result(regime_analysis_id)
    assert latest is not None
    assert latest.regime_result_id == latest_id


def test_get_latest_regime_result_returns_none_when_no_results() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    assert get_latest_regime_result(regime_analysis_id) is None


# --- compute_regime_duration -------------------------------------------------


def test_compute_regime_duration_none_when_no_results() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    assert compute_regime_duration(regime_analysis_id) is None


def test_compute_regime_duration_single_result() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    _insert_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        regime_classification="trending",
        created_at=_NOW,
    )
    duration = compute_regime_duration(regime_analysis_id)
    assert isinstance(duration, RegimeDuration)
    assert duration.regime_classification == "trending"
    assert duration.run_count == 1
    assert duration.started_at == _NOW


def test_compute_regime_duration_counts_consecutive_trailing_same_classification() -> (
    None
):
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    _insert_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        regime_classification="range_bound",
        created_at=_NOW,
    )
    second_started_at = _NOW + timedelta(seconds=1)
    _insert_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        regime_classification="trending",
        created_at=second_started_at,
    )
    _insert_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        regime_classification="trending",
        created_at=_NOW + timedelta(seconds=2),
    )
    _insert_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        regime_classification="trending",
        created_at=_NOW + timedelta(seconds=3),
    )
    duration = compute_regime_duration(regime_analysis_id)
    assert duration is not None
    assert duration.regime_classification == "trending"
    assert duration.run_count == 3
    assert duration.started_at == second_started_at


# --- RegimeHistory -------------------------------------------------


def test_insert_regime_history_creates_row() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    previous_id = _id()
    _insert_result(regime_result_id=previous_id, regime_analysis_id=regime_analysis_id)
    new_result_id = _id()
    _insert_result(
        regime_result_id=new_result_id, regime_analysis_id=regime_analysis_id
    )
    history_id = _id()
    insert_regime_history(
        history_id=history_id,
        regime_analysis_id=regime_analysis_id,
        previous_result_id=previous_id,
        new_result_id=new_result_id,
        previous_regime_classification="trending",
        new_regime_classification="range_bound",
        previous_confidence=D("0.8"),
        new_confidence=D("0.6"),
        superseded_at=_NOW,
    )
    history = assemble_regime_history(history_id)
    assert history.regime_analysis_id == regime_analysis_id
    assert history.previous_result_id == previous_id
    assert history.new_result_id == new_result_id
    assert history.previous_regime_classification == "trending"
    assert history.new_regime_classification == "range_bound"
    assert history.previous_confidence == D("0.8")
    assert history.new_confidence == D("0.6")


def test_insert_regime_history_rejects_duplicate_id() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    history_id = _id()
    insert_regime_history(
        history_id=history_id,
        regime_analysis_id=regime_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_regime_classification="trending",
        new_regime_classification="range_bound",
        previous_confidence=D("0.8"),
        new_confidence=D("0.6"),
        superseded_at=_NOW,
    )
    with pytest.raises(DuplicateRegimeHistoryError):
        insert_regime_history(
            history_id=history_id,
            regime_analysis_id=regime_analysis_id,
            previous_result_id="res-1",
            new_result_id="res-3",
            previous_regime_classification="trending",
            new_regime_classification="high_volatility",
            previous_confidence=D("0.8"),
            new_confidence=D("0.7"),
            superseded_at=_NOW,
        )


def test_insert_regime_history_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="superseded_at"):
        insert_regime_history(
            history_id=_id(),
            regime_analysis_id="ra-1",
            previous_result_id="res-1",
            new_result_id="res-2",
            previous_regime_classification="trending",
            new_regime_classification="range_bound",
            previous_confidence=D("0.8"),
            new_confidence=D("0.6"),
            superseded_at=datetime(2024, 1, 1),
        )


def test_insert_regime_history_rejects_blank_history_id() -> None:
    with pytest.raises(ValueError, match="history_id"):
        insert_regime_history(
            history_id=" ",
            regime_analysis_id="ra-1",
            previous_result_id="res-1",
            new_result_id="res-2",
            previous_regime_classification="trending",
            new_regime_classification="range_bound",
            previous_confidence=D("0.8"),
            new_confidence=D("0.6"),
            superseded_at=_NOW,
        )


def test_assemble_regime_history_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_regime_history(_id())


def test_list_regime_history_orders_by_superseded_at() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    first_history_id = _id()
    insert_regime_history(
        history_id=first_history_id,
        regime_analysis_id=regime_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_regime_classification="trending",
        new_regime_classification="range_bound",
        previous_confidence=D("0.8"),
        new_confidence=D("0.6"),
        superseded_at=_NOW,
    )
    found = list_regime_history(regime_analysis_id)
    assert [h.history_id for h in found] == [first_history_id]


def test_list_regime_history_empty_when_none_recorded() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    assert list_regime_history(regime_analysis_id) == ()


def test_list_regime_history_multiple_links_ordered() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    first_history_id = _id()
    insert_regime_history(
        history_id=first_history_id,
        regime_analysis_id=regime_analysis_id,
        previous_result_id="res-1",
        new_result_id="res-2",
        previous_regime_classification="trending",
        new_regime_classification="range_bound",
        previous_confidence=D("0.8"),
        new_confidence=D("0.6"),
        superseded_at=_NOW,
    )
    second_history_id = _id()
    insert_regime_history(
        history_id=second_history_id,
        regime_analysis_id=regime_analysis_id,
        previous_result_id="res-2",
        new_result_id="res-3",
        previous_regime_classification="range_bound",
        new_regime_classification="high_volatility",
        previous_confidence=D("0.6"),
        new_confidence=D("0.9"),
        superseded_at=_NOW + timedelta(seconds=1),
    )
    found = list_regime_history(regime_analysis_id)
    assert [h.history_id for h in found] == [first_history_id, second_history_id]


def test_get_regime_analysis_row_returns_none_for_unknown_id() -> None:
    from aurum_core.analytics.regime.repository import get_regime_analysis_row

    assert get_regime_analysis_row(_id()) is None


def test_get_regime_result_row_returns_none_for_unknown_id() -> None:
    from aurum_core.analytics.regime.repository import get_regime_result_row

    assert get_regime_result_row(_id()) is None


def test_get_regime_history_row_returns_none_for_unknown_id() -> None:
    from aurum_core.analytics.regime.repository import get_regime_history_row

    assert get_regime_history_row(_id()) is None


def test_list_regime_analyses_by_method_empty_when_none_match() -> None:
    marker = f"unused-method-marker-{uuid4().hex[:8]}"
    assert list_regime_analyses_by_method(marker) == ()


def test_list_regime_analyses_by_dataset_empty_when_none_match() -> None:
    marker = f"unused-dataset-marker-{uuid4().hex[:8]}"
    assert list_regime_analyses_by_dataset(marker) == ()


def test_insert_regime_result_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="regime_result_id"):
        insert_regime_result(
            regime_result_id=" ",
            regime_analysis_id="ra-1",
            analysis_method="market_state_classification",
            regime_classification="trending",
            confidence=D("0.8"),
            transition_detected=False,
            transition_strength=D("0"),
            sample_size=20,
            analysis_version="1.0.0",
            execution_reference="exe-1",
            created_at=_NOW,
        )


def test_insert_regime_analysis_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="regime_analysis_id"):
        insert_regime_analysis(
            regime_analysis_id=" ",
            analysis_id="an-1",
            regime_method="market_state_classification",
            dataset_reference="ref-a",
            created_at=_NOW,
        )


def test_compute_regime_duration_resets_when_classification_changes_at_tail() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id=regime_analysis_id)
    _insert_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        regime_classification="trending",
        created_at=_NOW,
    )
    _insert_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        regime_classification="trending",
        created_at=_NOW + timedelta(seconds=1),
    )
    latest_started_at = _NOW + timedelta(seconds=2)
    _insert_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        regime_classification="high_volatility",
        created_at=latest_started_at,
    )
    duration = compute_regime_duration(regime_analysis_id)
    assert duration is not None
    assert duration.regime_classification == "high_volatility"
    assert duration.run_count == 1
    assert duration.started_at == latest_started_at
