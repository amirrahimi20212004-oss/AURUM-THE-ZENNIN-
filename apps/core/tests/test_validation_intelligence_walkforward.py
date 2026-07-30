"""Walk-Forward Validation (`docs/75` §6, ADR-0059) -- proof every
computation is reused from `research.validation_science
.scientific_tests`/`.scoring`, never recomputed, and that cross
-validation lives here alongside it as the fold-based sibling
question."""

from datetime import timedelta

import pytest

from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.scientific_tests import (
    run_cross_validation,
    run_rolling_window_validation,
    run_walk_forward_optimisation,
)
from aurum_core.research.validation_science.scoring import (
    compute_out_of_sample_performance,
)
from aurum_core.validation_intelligence.evidence import build_validation_evidence
from aurum_core.validation_intelligence.walkforward import run_walk_forward_validation
from support.validation_intelligence_fixtures import (
    NOW,
    D,
    make_hypothesis,
    make_series,
)

_HYP = make_hypothesis()
_ALTERNATING: list[str | None] = [str(v) for v in ([1, -1] * 10)]


def _evidence(
    in_sample: list[str | None], out_of_sample: list[str | None] | None = None
) -> ValidationEvidenceInput:
    return build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(in_sample),
        out_of_sample_observations=(
            make_series(out_of_sample, start_index=100) if out_of_sample else ()
        ),
    ).evidence


_DEFAULT_KWARGS = {
    "start": NOW,
    "end": NOW + timedelta(days=365),
    "train_span": timedelta(days=90),
    "test_span": timedelta(days=30),
    "rolling_window_size": 3,
    "fold_count": 4,
}


# --- reuse proofs ---------------------------------------------------------------


def test_walk_forward_windows_equal_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    expected = run_walk_forward_optimisation(
        start=NOW,
        end=NOW + timedelta(days=365),
        train_span=timedelta(days=90),
        test_span=timedelta(days=30),
    )
    assert result.walk_forward == expected


def test_rolling_window_equals_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    expected = run_rolling_window_validation(evidence.in_sample_returns, window_size=3)
    assert result.rolling_window == expected


def test_cross_validation_equals_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    expected = run_cross_validation(evidence.in_sample_returns, fold_count=4)
    assert result.cross_validation == expected


def test_out_of_sample_performance_equals_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING, _ALTERNATING)
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    expected = compute_out_of_sample_performance(evidence, target_sharpe_ratio=D("1.0"))
    assert result.out_of_sample_performance == expected


def test_out_of_sample_performance_target_sharpe_is_passed_through() -> None:
    evidence = _evidence(_ALTERNATING, _ALTERNATING)
    result = run_walk_forward_validation(
        evidence, target_sharpe_ratio=D("2.0"), **_DEFAULT_KWARGS  # type: ignore[arg-type]
    )
    expected = compute_out_of_sample_performance(evidence, target_sharpe_ratio=D("2.0"))
    assert result.out_of_sample_performance == expected


# --- counts ------------------------------------------------------------------------


def test_in_sample_count_matches_the_evidence() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    assert result.in_sample_count == len(_ALTERNATING)


def test_out_of_sample_count_matches_the_evidence() -> None:
    evidence = _evidence(_ALTERNATING, _ALTERNATING[:5])
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    assert result.out_of_sample_count == 5


def test_out_of_sample_count_is_zero_without_out_of_sample_observations() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    assert result.out_of_sample_count == 0


# --- structural guarantees inherited from research.walkforward ----------------------


def test_windows_are_structurally_train_test_separated() -> None:
    """`train_end == test_start` by construction -- inherited, never
    re-verified with a second check."""
    evidence = _evidence(_ALTERNATING)
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    for window in result.walk_forward.windows:
        assert window.train_end == window.test_start


def test_no_windows_when_the_range_is_too_short() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_walk_forward_validation(
        evidence,
        start=NOW,
        end=NOW + timedelta(days=5),
        train_span=timedelta(days=90),
        test_span=timedelta(days=30),
        rolling_window_size=3,
        fold_count=4,
    )
    assert result.walk_forward.windows == ()
    assert result.walk_forward.window_count == 0


# --- determinism and empty inputs ---------------------------------------------------


def test_result_is_deterministic() -> None:
    evidence = _evidence(_ALTERNATING)
    first = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    second = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    assert first == second


def test_result_is_frozen() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    with pytest.raises(AttributeError):
        result.in_sample_count = 0  # type: ignore[misc]


def test_empty_evidence_handled_gracefully() -> None:
    evidence = _evidence([])
    result = run_walk_forward_validation(evidence, **_DEFAULT_KWARGS)  # type: ignore[arg-type]
    assert result.in_sample_count == 0
    assert result.rolling_window.stability_score is None


@pytest.mark.parametrize("window_size", [1, 2, 5, 10])
def test_rolling_window_size_is_honoured(window_size: int) -> None:
    evidence = _evidence(_ALTERNATING)
    kwargs = {**_DEFAULT_KWARGS, "rolling_window_size": window_size}
    result = run_walk_forward_validation(evidence, **kwargs)  # type: ignore[arg-type]
    assert result.rolling_window.window_size == window_size


@pytest.mark.parametrize("fold_count", [1, 2, 4, 8])
def test_fold_count_is_honoured(fold_count: int) -> None:
    evidence = _evidence(_ALTERNATING)
    kwargs = {**_DEFAULT_KWARGS, "fold_count": fold_count}
    result = run_walk_forward_validation(evidence, **kwargs)  # type: ignore[arg-type]
    assert result.cross_validation.fold_count == fold_count
