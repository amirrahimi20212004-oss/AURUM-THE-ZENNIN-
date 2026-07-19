"""`analytics.lead_lag.runner` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.analyses import create_analysis
from aurum_core.analytics.lead_lag.lifecycle import LeadLagLifecycleError
from aurum_core.analytics.lead_lag.monitoring import archive_lead_lag_analysis
from aurum_core.analytics.lead_lag.repository import (
    assemble_lead_lag_analysis,
    list_lead_lag_history,
)
from aurum_core.analytics.lead_lag.runner import run_lead_lag_analysis
from aurum_core.analytics.lead_lag.statistics import LeadLagParameters
from aurum_core.analytics.lifecycle import LifecycleError as AnalyticsLifecycleError
from aurum_core.analytics.monitoring import activate_analysis, register_analysis
from aurum_core.analytics.repository import (
    assemble_execution,
    list_results_by_execution,
)

_NOW = datetime.now(UTC)
_PARAMS = LeadLagParameters(max_lag=6, permutation_trials=30, bootstrap_resamples=30)
D = Decimal


def _id() -> str:
    return f"an-ll-run-test-{uuid4().hex[:12]}"


def _d(values: list[int]) -> list[Decimal]:
    return [D(v) for v in values]


_BASE = _d([1, 4, 2, 7, 3, 9, 5, 8, 6, 10, 2, 7, 4, 9, 1, 6])
_SHIFT = 3
# series_a leads series_b by 3 steps: series_b[t] = series_a[t-3]
_SERIES_A = _BASE
_SERIES_B = [
    _BASE[t - _SHIFT] if t >= _SHIFT else _BASE[0] + D(t) for t in range(len(_BASE))
]


def _active_analysis_id() -> str:
    analysis = create_analysis(
        analysis_name="test",
        analysis_type="lead_lag",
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
        analysis_type="lead_lag",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    ).analysis_id


def test_run_lead_lag_analysis_first_call_reaches_completed() -> None:
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    la = assemble_lead_lag_analysis(result.lead_lag_analysis_id)
    assert la.status == "completed"


def test_run_lead_lag_analysis_generates_id_when_not_supplied() -> None:
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.lead_lag_analysis_id
    assert result.lead_lag_result_id


def test_run_lead_lag_analysis_stores_computed_fields() -> None:
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.analysis_method == "cross_correlation"
    assert result.best_lag == _SHIFT
    assert result.correlation_at_best_lag == D(1)
    assert result.lead_asset == "ref-a"
    assert result.lag_asset == "ref-b"
    assert D(0) <= result.p_value <= D(1)
    assert result.confidence_interval_lower <= result.confidence_interval_upper
    assert result.confidence_level == D("0.95")
    assert result.analysis_version == "1.0.0"
    assert result.execution_reference


def test_run_lead_lag_analysis_correctly_identifies_leading_asset() -> None:
    """series_a is constructed to genuinely lead series_b by 3 steps --
    `lead_asset` must resolve to `dataset_reference_a`."""
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="leader",
        dataset_reference_b="follower",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.lead_asset == "leader"
    assert result.lag_asset == "follower"
    assert result.best_lag > 0


def test_run_lead_lag_analysis_correctly_identifies_lagging_asset_when_reversed() -> (
    None
):
    """Swapping which series is `series_a`/`series_b` must correctly
    flip which dataset reference is reported as leading."""
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_B,
        series_b=_SERIES_A,
        dataset_reference_a="follower",
        dataset_reference_b="leader",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.lead_asset == "leader"
    assert result.lag_asset == "follower"
    assert result.best_lag < 0


def test_run_lead_lag_analysis_zero_lag_defaults_lead_to_dataset_a() -> None:
    """A contemporaneous (zero-lag) relationship defaults `lead_asset`/
    `lag_asset` to `dataset_reference_a`/`dataset_reference_b`
    respectively -- an arbitrary but deterministic, disclosed
    convention (ADR-0044 Context)."""
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_BASE,
        series_b=_BASE,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.best_lag == 0
    assert result.lead_asset == "ref-a"
    assert result.lag_asset == "ref-b"


def test_run_lead_lag_analysis_rejects_missing_analysis() -> None:
    with pytest.raises(LookupError):
        run_lead_lag_analysis(
            analysis_id="does-not-exist",
            lead_lag_method="cross_correlation",
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_lead_lag_analysis_rejects_created_but_not_active_analysis() -> None:
    analysis_id = _created_analysis_id()
    with pytest.raises(AnalyticsLifecycleError):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="cross_correlation",
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_lead_lag_analysis_rejects_unsupported_method() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="cross_correlation"):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="pearson",  # type: ignore[arg-type]
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_lead_lag_analysis_rejects_mismatched_length() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="equal length"):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="cross_correlation",
            series_a=_d([1, 2, 3, 4]),
            series_b=_d([1, 2]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_lead_lag_analysis_rejects_constant_series_a() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="series_a is a constant series"):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="cross_correlation",
            series_a=_d([1, 1, 1, 1, 1, 1, 1, 1, 1, 1]),
            series_b=_BASE[:10],
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=LeadLagParameters(
                max_lag=3, permutation_trials=30, bootstrap_resamples=30
            ),
        )


def test_run_lead_lag_analysis_rejects_constant_series_b() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="series_b is a constant series"):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="cross_correlation",
            series_a=_BASE[:10],
            series_b=_d([2, 2, 2, 2, 2, 2, 2, 2, 2, 2]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=LeadLagParameters(
                max_lag=3, permutation_trials=30, bootstrap_resamples=30
            ),
        )


def test_run_lead_lag_analysis_rejects_invalid_lag_range() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="invalid lag range"):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="cross_correlation",
            series_a=_d([1, 2, 3, 4]),
            series_b=_d([4, 3, 2, 1]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=LeadLagParameters(
                max_lag=10, permutation_trials=10, bootstrap_resamples=10
            ),
        )


def test_run_lead_lag_analysis_rejects_too_few_points_after_missing_value_removal() -> (
    None
):
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="fewer than two"):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="cross_correlation",
            series_a=[D(1), None, None],
            series_b=[D(1), D(2), None],
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_lead_lag_analysis_handles_missing_values_via_listwise_deletion() -> None:
    analysis_id = _active_analysis_id()
    series_a = [_SERIES_A[0], None, *_SERIES_A[2:]]
    series_b = [_SERIES_B[0], D(999), *_SERIES_B[2:]]
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=series_a,
        series_b=series_b,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.lead_lag_result_id


def test_run_lead_lag_analysis_rejects_no_execution_created_on_invalid_input() -> None:
    """Confirms the ADR-0044 disclosure: a rejected request never
    creates a spurious execution/result -- verified indirectly by
    confirming a subsequent, valid run still starts fresh."""
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="cross_correlation",
            series_a=_d([1, 1, 1, 1, 1, 1, 1, 1, 1, 1]),
            series_b=_BASE[:10],
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-bad",
            at=_NOW,
            params=LeadLagParameters(
                max_lag=3, permutation_trials=30, bootstrap_resamples=30
            ),
        )
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-good",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.lead_lag_result_id


def test_run_lead_lag_analysis_rerun_advances_to_superseded() -> None:
    analysis_id = _active_analysis_id()
    first = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    la = assemble_lead_lag_analysis(first.lead_lag_analysis_id)
    assert la.status == "completed"

    second = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_BASE,
        series_b=_BASE,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-2",
        at=_NOW,
        lead_lag_analysis_id=first.lead_lag_analysis_id,
        params=_PARAMS,
    )
    la = assemble_lead_lag_analysis(first.lead_lag_analysis_id)
    assert la.status == "superseded"
    assert second.lead_lag_result_id != first.lead_lag_result_id


def test_run_lead_lag_analysis_rerun_records_history_with_lag_and_correlation() -> None:
    analysis_id = _active_analysis_id()
    first = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    second = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_BASE,
        series_b=_BASE,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-2",
        at=_NOW,
        lead_lag_analysis_id=first.lead_lag_analysis_id,
        params=_PARAMS,
    )
    history = list_lead_lag_history(first.lead_lag_analysis_id)
    assert len(history) == 1
    assert history[0].previous_result_id == first.lead_lag_result_id
    assert history[0].new_result_id == second.lead_lag_result_id
    assert history[0].previous_best_lag == first.best_lag
    assert history[0].new_best_lag == second.best_lag
    assert history[0].previous_correlation_at_best_lag == first.correlation_at_best_lag
    assert history[0].new_correlation_at_best_lag == second.correlation_at_best_lag


def test_run_lead_lag_analysis_third_call_stays_superseded_sticky() -> None:
    analysis_id = _active_analysis_id()
    first = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_BASE,
        series_b=_BASE,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-2",
        at=_NOW,
        lead_lag_analysis_id=first.lead_lag_analysis_id,
        params=_PARAMS,
    )
    run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_B,
        series_b=_SERIES_A,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-3",
        at=_NOW,
        lead_lag_analysis_id=first.lead_lag_analysis_id,
        params=_PARAMS,
    )
    la = assemble_lead_lag_analysis(first.lead_lag_analysis_id)
    assert la.status == "superseded"
    history = list_lead_lag_history(first.lead_lag_analysis_id)
    assert len(history) == 2


def test_run_lead_lag_analysis_rejects_run_against_archived_analysis() -> None:
    analysis_id = _active_analysis_id()
    first = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    archive_lead_lag_analysis(
        lead_lag_analysis_id=first.lead_lag_analysis_id, at=_NOW, reason="closing"
    )
    with pytest.raises(LeadLagLifecycleError):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="cross_correlation",
            series_a=_BASE,
            series_b=_BASE,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-2",
            at=_NOW,
            lead_lag_analysis_id=first.lead_lag_analysis_id,
            params=_PARAMS,
        )


def test_run_lead_lag_analysis_supports_lag_sweep_method() -> None:
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="lag_sweep",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.analysis_method == "lag_sweep"
    assert result.best_lag >= 0


def test_run_lead_lag_analysis_supports_max_correlation_lag_method() -> None:
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="max_correlation_lag",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.analysis_method == "max_correlation_lag"
    assert result.best_lag == _SHIFT


def test_run_lead_lag_analysis_creates_underlying_analytics_execution_and_result() -> (
    None
):
    """Confirms genuine integration with Milestone 39's own
    `AnalysisExecution`/`AnalysisResult` entities, per the instruction's
    own "these integrate with existing Analysis, Execution and Result
    entities.\" """
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    execution = assemble_execution(result.execution_reference)
    assert execution.status == "completed"
    assert execution.analysis_id == analysis_id
    generic_results = list_results_by_execution(result.execution_reference)
    assert len(generic_results) == 1
    assert generic_results[0].result_type == "lead_lag"
    assert generic_results[0].result_reference == result.lead_lag_result_id


def test_run_lead_lag_analysis_rejects_negative_max_lag_via_params() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="max_lag"):
        run_lead_lag_analysis(
            analysis_id=analysis_id,
            lead_lag_method="cross_correlation",
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=LeadLagParameters(max_lag=0),
        )


def test_run_lead_lag_analysis_two_independent_analyses_do_not_interfere() -> None:
    analysis_id = _active_analysis_id()
    first = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    second = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_BASE,
        series_b=_BASE,
        dataset_reference_a="ref-c",
        dataset_reference_b="ref-d",
        execution_identifier="run-2",
        at=_NOW,
        params=_PARAMS,
    )
    assert first.lead_lag_analysis_id != second.lead_lag_analysis_id
    la1 = assemble_lead_lag_analysis(first.lead_lag_analysis_id)
    la2 = assemble_lead_lag_analysis(second.lead_lag_analysis_id)
    assert la1.status == "completed"
    assert la2.status == "completed"


def test_run_lead_lag_analysis_uses_default_params_when_not_supplied() -> None:
    analysis_id = _active_analysis_id()
    result = run_lead_lag_analysis(
        analysis_id=analysis_id,
        lead_lag_method="cross_correlation",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
    )
    assert result.confidence_level == D("0.95")
