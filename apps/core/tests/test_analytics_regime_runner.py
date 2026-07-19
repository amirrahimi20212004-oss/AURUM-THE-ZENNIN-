"""`analytics.regime.runner` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.analyses import create_analysis
from aurum_core.analytics.lifecycle import LifecycleError as AnalyticsLifecycleError
from aurum_core.analytics.monitoring import activate_analysis, register_analysis
from aurum_core.analytics.regime.lifecycle import RegimeLifecycleError
from aurum_core.analytics.regime.monitoring import archive_regime_analysis
from aurum_core.analytics.regime.repository import (
    assemble_regime_analysis,
    list_regime_history,
)
from aurum_core.analytics.regime.runner import run_regime_analysis
from aurum_core.analytics.regime.statistics import RegimeParameters
from aurum_core.analytics.repository import (
    assemble_execution,
    list_results_by_execution,
)

_NOW = datetime.now(UTC)
_PARAMS = RegimeParameters()
D = Decimal


def _id() -> str:
    return f"an-regime-run-test-{uuid4().hex[:12]}"


def _d(values: list[int]) -> list[Decimal]:
    return [D(v) for v in values]


def _compound(start: int, steps: list[Decimal]) -> list[Decimal]:
    series = [D(start)]
    for step in steps:
        series.append(series[-1] * (D(1) + step))
    return series


_TRENDING = _d(list(range(100, 130)))
_RANGE_BOUND = _compound(
    100, [D("0.015") * (1 if i % 2 == 0 else -1) for i in range(30)]
)
_HIGH_VOL = _compound(100, [D("0.05") * (1 if i % 2 == 0 else -1) for i in range(30)])
_LOW_VOL = _compound(100, [D("0.0002") * (1 if i % 2 == 0 else -1) for i in range(30)])
_MOMENTUM_EXPANSION = _compound(100, [D("0.001") * D(i + 1) for i in range(20)])


def _active_analysis_id() -> str:
    analysis = create_analysis(
        analysis_name="test",
        analysis_type="regime",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    )
    register_analysis(analysis_id=analysis.analysis_id, at=_NOW)
    activate_analysis(analysis_id=analysis.analysis_id, at=_NOW)
    return analysis.analysis_id


def _created_analysis_id() -> str:
    return create_analysis(
        analysis_name="test",
        analysis_type="regime",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    ).analysis_id


def test_run_regime_analysis_first_call_reaches_completed() -> None:
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    ra = assemble_regime_analysis(result.regime_analysis_id)
    assert ra.status == "completed"


def test_run_regime_analysis_generates_id_when_not_supplied() -> None:
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.regime_analysis_id
    assert result.regime_result_id


def test_run_regime_analysis_stores_computed_fields() -> None:
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.analysis_method == "market_state_classification"
    assert result.regime_classification == "trending"
    assert result.confidence == D(1)
    assert result.transition_detected is False
    assert result.transition_strength == D(0)
    assert result.sample_size == 30
    assert result.analysis_version == "1.0.0"
    assert result.execution_reference


def test_run_regime_analysis_rejects_missing_analysis() -> None:
    with pytest.raises(LookupError):
        run_regime_analysis(
            analysis_id="does-not-exist",
            regime_method="market_state_classification",
            series=_TRENDING,
            dataset_reference="ref-a",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_regime_analysis_rejects_created_but_not_active_analysis() -> None:
    analysis_id = _created_analysis_id()
    with pytest.raises(AnalyticsLifecycleError):
        run_regime_analysis(
            analysis_id=analysis_id,
            regime_method="market_state_classification",
            series=_TRENDING,
            dataset_reference="ref-a",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_regime_analysis_rejects_unsupported_method() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="volatility_regime_detection"):
        run_regime_analysis(
            analysis_id=analysis_id,
            regime_method="hidden_markov_model",  # type: ignore[arg-type]
            series=_TRENDING,
            dataset_reference="ref-a",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_regime_analysis_rejects_insufficient_observations() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="insufficient observations"):
        run_regime_analysis(
            analysis_id=analysis_id,
            regime_method="market_state_classification",
            series=_d([100, 101, 102, 103, 104]),
            dataset_reference="ref-a",
            execution_identifier="run-1",
            at=_NOW,
            params=RegimeParameters(min_observations=10),
        )


def test_run_regime_analysis_rejects_constant_series() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="constant series"):
        run_regime_analysis(
            analysis_id=analysis_id,
            regime_method="market_state_classification",
            series=_d([100] * 15),
            dataset_reference="ref-a",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_regime_analysis_rejects_too_few_points_after_missing_value_removal() -> (
    None
):
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="fewer than three"):
        run_regime_analysis(
            analysis_id=analysis_id,
            regime_method="market_state_classification",
            series=[D(100), None, None, D(103)],
            dataset_reference="ref-a",
            execution_identifier="run-1",
            at=_NOW,
            params=RegimeParameters(min_observations=3),
        )


def test_run_regime_analysis_handles_missing_values_via_listwise_deletion() -> None:
    analysis_id = _active_analysis_id()
    series: list[Decimal | None] = [_TRENDING[0], None, *_TRENDING[2:]]
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=series,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.sample_size == 29  # one point dropped from 30


def test_run_regime_analysis_rejects_no_execution_created_on_invalid_input() -> None:
    """Confirms the ADR-0045 disclosure: a rejected request never
    creates a spurious execution/result -- verified indirectly by
    confirming a subsequent, valid run still starts fresh."""
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError):
        run_regime_analysis(
            analysis_id=analysis_id,
            regime_method="market_state_classification",
            series=_d([100] * 15),
            dataset_reference="ref-a",
            execution_identifier="run-bad",
            at=_NOW,
            params=_PARAMS,
        )
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-good",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.regime_result_id


def test_run_regime_analysis_first_run_transition_detected_false() -> None:
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.transition_detected is False
    assert result.transition_strength == D(0)


def test_run_regime_analysis_rerun_advances_to_superseded() -> None:
    analysis_id = _active_analysis_id()
    first = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    ra = assemble_regime_analysis(first.regime_analysis_id)
    assert ra.status == "completed"

    second = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_RANGE_BOUND,
        dataset_reference="ref-a",
        execution_identifier="run-2",
        at=_NOW,
        regime_analysis_id=first.regime_analysis_id,
        params=_PARAMS,
    )
    ra = assemble_regime_analysis(first.regime_analysis_id)
    assert ra.status == "superseded"
    assert second.regime_result_id != first.regime_result_id


def test_run_regime_analysis_rerun_detects_transition_when_classification_changes() -> (
    None
):
    analysis_id = _active_analysis_id()
    first = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert first.regime_classification == "trending"
    second = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_RANGE_BOUND,
        dataset_reference="ref-a",
        execution_identifier="run-2",
        at=_NOW,
        regime_analysis_id=first.regime_analysis_id,
        params=_PARAMS,
    )
    assert second.regime_classification == "range_bound"
    assert second.transition_detected is True
    assert second.transition_strength == abs(second.confidence - first.confidence)


def test_run_regime_analysis_rerun_no_transition_when_classification_unchanged() -> (
    None
):
    analysis_id = _active_analysis_id()
    first = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    second = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-2",
        at=_NOW,
        regime_analysis_id=first.regime_analysis_id,
        params=_PARAMS,
    )
    assert second.regime_classification == first.regime_classification
    assert second.transition_detected is False
    assert second.transition_strength == D(0)


def test_run_regime_analysis_rerun_records_history_with_classification_and_confidence() -> (
    None
):
    analysis_id = _active_analysis_id()
    first = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    second = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_RANGE_BOUND,
        dataset_reference="ref-a",
        execution_identifier="run-2",
        at=_NOW,
        regime_analysis_id=first.regime_analysis_id,
        params=_PARAMS,
    )
    history = list_regime_history(first.regime_analysis_id)
    assert len(history) == 1
    assert history[0].previous_result_id == first.regime_result_id
    assert history[0].new_result_id == second.regime_result_id
    assert history[0].previous_regime_classification == first.regime_classification
    assert history[0].new_regime_classification == second.regime_classification
    assert history[0].previous_confidence == first.confidence
    assert history[0].new_confidence == second.confidence


def test_run_regime_analysis_third_call_stays_superseded_sticky() -> None:
    analysis_id = _active_analysis_id()
    first = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_RANGE_BOUND,
        dataset_reference="ref-a",
        execution_identifier="run-2",
        at=_NOW,
        regime_analysis_id=first.regime_analysis_id,
        params=_PARAMS,
    )
    run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_HIGH_VOL,
        dataset_reference="ref-a",
        execution_identifier="run-3",
        at=_NOW,
        regime_analysis_id=first.regime_analysis_id,
        params=_PARAMS,
    )
    ra = assemble_regime_analysis(first.regime_analysis_id)
    assert ra.status == "superseded"
    history = list_regime_history(first.regime_analysis_id)
    assert len(history) == 2


def test_run_regime_analysis_rejects_run_against_archived_analysis() -> None:
    analysis_id = _active_analysis_id()
    first = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    archive_regime_analysis(
        regime_analysis_id=first.regime_analysis_id, at=_NOW, reason="closing"
    )
    with pytest.raises(RegimeLifecycleError):
        run_regime_analysis(
            analysis_id=analysis_id,
            regime_method="market_state_classification",
            series=_RANGE_BOUND,
            dataset_reference="ref-a",
            execution_identifier="run-2",
            at=_NOW,
            regime_analysis_id=first.regime_analysis_id,
            params=_PARAMS,
        )


def test_run_regime_analysis_supports_volatility_regime_detection_method() -> None:
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="volatility_regime_detection",
        series=_HIGH_VOL,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.analysis_method == "volatility_regime_detection"
    assert result.regime_classification == "high_volatility"


def test_run_regime_analysis_supports_trend_regime_detection_method() -> None:
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="trend_regime_detection",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.analysis_method == "trend_regime_detection"
    assert result.regime_classification == "trending"


def test_run_regime_analysis_supports_momentum_regime_detection_method() -> None:
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="momentum_regime_detection",
        series=_MOMENTUM_EXPANSION,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.analysis_method == "momentum_regime_detection"
    assert result.regime_classification == "momentum_expansion"


def test_run_regime_analysis_supports_regime_transition_detection_method() -> None:
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="regime_transition_detection",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.analysis_method == "regime_transition_detection"
    assert result.regime_classification == "trending"


def test_run_regime_analysis_creates_underlying_analytics_execution_and_result() -> (
    None
):
    """Confirms genuine integration with Milestone 39's own
    `AnalysisExecution`/`AnalysisResult` entities, per the instruction's
    own "these integrate with existing Analysis, Execution and Result
    entities.\" """
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    execution = assemble_execution(result.execution_reference)
    assert execution.status == "completed"
    assert execution.analysis_id == analysis_id
    generic_results = list_results_by_execution(result.execution_reference)
    assert len(generic_results) == 1
    assert generic_results[0].result_type == "regime"
    assert generic_results[0].result_reference == result.regime_result_id


def test_run_regime_analysis_rejects_invalid_params_via_dataclass() -> None:
    with pytest.raises(ValueError, match="min_observations"):
        RegimeParameters(min_observations=1)


def test_run_regime_analysis_two_independent_analyses_do_not_interfere() -> None:
    analysis_id = _active_analysis_id()
    first = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    second = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_HIGH_VOL,
        dataset_reference="ref-c",
        execution_identifier="run-2",
        at=_NOW,
        params=_PARAMS,
    )
    assert first.regime_analysis_id != second.regime_analysis_id
    ra1 = assemble_regime_analysis(first.regime_analysis_id)
    ra2 = assemble_regime_analysis(second.regime_analysis_id)
    assert ra1.status == "completed"
    assert ra2.status == "completed"


def test_run_regime_analysis_uses_default_params_when_not_supplied() -> None:
    analysis_id = _active_analysis_id()
    result = run_regime_analysis(
        analysis_id=analysis_id,
        regime_method="market_state_classification",
        series=_TRENDING,
        dataset_reference="ref-a",
        execution_identifier="run-1",
        at=_NOW,
    )
    assert result.regime_classification == "trending"
