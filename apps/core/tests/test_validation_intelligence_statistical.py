"""Statistical Validation (`docs/75` §5, ADR-0059) -- the sample-size
gate this milestone adds, and proof that every other computation is the
already-shipped `research.validation_science`/`research.robustness`
implementation, never a second one."""

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.research.robustness import bootstrap_confidence_interval
from aurum_core.research.validation_science.bias import detect_all_biases
from aurum_core.research.validation_science.metrics import (
    compute_all_validation_metrics,
)
from aurum_core.validation_intelligence.evidence import build_validation_evidence
from aurum_core.validation_intelligence.statistical import (
    DEFAULT_MINIMUM_SAMPLE_SIZE,
    check_sample_size,
    run_statistical_validation,
)
from support.validation_intelligence_fixtures import D, make_hypothesis, make_series

_HYP = make_hypothesis()
_ALTERNATING: list[str | None] = [str(v) for v in ([1, -1] * 20)]


def _evidence(magnitudes: list[str | None]) -> object:
    return build_validation_evidence(
        _HYP, in_sample_observations=make_series(magnitudes)
    ).evidence


# --- sample size check ---------------------------------------------------------------


def test_default_minimum_sample_size_is_thirty() -> None:
    assert DEFAULT_MINIMUM_SAMPLE_SIZE == 30


@pytest.mark.parametrize("count", [0, 1, 10, 29])
def test_below_floor_fails(count: int) -> None:
    evidence = _evidence([str(v) for v in range(count)])
    check = check_sample_size(evidence)  # type: ignore[arg-type]
    assert not check.passed


@pytest.mark.parametrize("count", [30, 31, 100])
def test_at_or_above_floor_passes(count: int) -> None:
    evidence = _evidence([str(v) for v in range(count)])
    check = check_sample_size(evidence)  # type: ignore[arg-type]
    assert check.passed


def test_sample_size_matches_the_return_count() -> None:
    evidence = _evidence(_ALTERNATING)
    check = check_sample_size(evidence)  # type: ignore[arg-type]
    assert check.sample_size == len(_ALTERNATING)


def test_custom_minimum_is_honoured() -> None:
    evidence = _evidence(["1", "2", "3"])
    check = check_sample_size(evidence, minimum=2)  # type: ignore[arg-type]
    assert check.passed
    assert check.minimum_required == 2


def test_zero_minimum_is_rejected() -> None:
    with pytest.raises(ValueError, match="positive"):
        check_sample_size(_evidence(["1"]), minimum=0)  # type: ignore[arg-type]


def test_negative_minimum_is_rejected() -> None:
    with pytest.raises(ValueError, match="positive"):
        check_sample_size(_evidence(["1"]), minimum=-1)  # type: ignore[arg-type]


def test_sample_size_check_is_frozen() -> None:
    check = check_sample_size(_evidence(["1"]))  # type: ignore[arg-type]
    with pytest.raises(AttributeError):
        check.passed = True  # type: ignore[misc]


# --- reuse proofs: every statistic equals the shipped computation -------------------


def test_metrics_equal_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_statistical_validation(evidence, rng=SeededRng(seed=1))  # type: ignore[arg-type]
    assert result.metrics == compute_all_validation_metrics(evidence)  # type: ignore[arg-type]


def test_bias_findings_equal_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_statistical_validation(evidence, rng=SeededRng(seed=1))  # type: ignore[arg-type]
    assert result.bias_findings == detect_all_biases(evidence)  # type: ignore[arg-type]


def test_confidence_interval_equals_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_statistical_validation(
        evidence, rng=SeededRng(seed=7), resample_count=100  # type: ignore[arg-type]
    )
    expected = bootstrap_confidence_interval(
        evidence.in_sample_returns, rng=SeededRng(seed=7), resample_count=100  # type: ignore[attr-defined]
    )
    assert result.confidence_interval == expected


# --- confidence interval determinism -------------------------------------------------


def test_confidence_interval_is_none_for_empty_evidence() -> None:
    """`bootstrap_confidence_interval` itself refuses an empty sequence
    -- reporting no interval is honest, not a caught exception."""
    evidence = _evidence([])
    result = run_statistical_validation(evidence, rng=SeededRng(seed=1))  # type: ignore[arg-type]
    assert result.confidence_interval is None


def test_confidence_interval_is_deterministic_given_the_same_seed() -> None:
    evidence = _evidence(_ALTERNATING)
    first = run_statistical_validation(evidence, rng=SeededRng(seed=99))  # type: ignore[arg-type]
    second = run_statistical_validation(evidence, rng=SeededRng(seed=99))  # type: ignore[arg-type]
    assert first.confidence_interval == second.confidence_interval


def test_confidence_interval_differs_across_seeds() -> None:
    """Confirms the seed genuinely participates -- not a hardcoded
    result independent of its own input."""
    evidence = _evidence(_ALTERNATING)
    first = run_statistical_validation(evidence, rng=SeededRng(seed=1))  # type: ignore[arg-type]
    second = run_statistical_validation(evidence, rng=SeededRng(seed=2))  # type: ignore[arg-type]
    assert first.confidence_interval != second.confidence_interval


def test_confidence_level_is_passed_through() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_statistical_validation(
        evidence, rng=SeededRng(seed=1), confidence_level=D("0.90")  # type: ignore[arg-type]
    )
    assert result.confidence_interval is not None
    assert result.confidence_interval.confidence_level == D("0.90")


# --- the whole result ------------------------------------------------------------


def test_result_is_deterministic() -> None:
    evidence = _evidence(_ALTERNATING)
    first = run_statistical_validation(evidence, rng=SeededRng(seed=5))  # type: ignore[arg-type]
    second = run_statistical_validation(evidence, rng=SeededRng(seed=5))  # type: ignore[arg-type]
    assert first == second


def test_result_is_frozen() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_statistical_validation(evidence, rng=SeededRng(seed=1))  # type: ignore[arg-type]
    with pytest.raises(AttributeError):
        result.metrics = {}  # type: ignore[misc]


@pytest.mark.parametrize("statistic", ["sharpe_ratio", "win_rate", "expectancy"])
def test_metrics_carry_named_statistic(statistic: str) -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_statistical_validation(evidence, rng=SeededRng(seed=1))  # type: ignore[arg-type]
    assert statistic in result.metrics


def test_there_are_fourteen_metrics() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_statistical_validation(evidence, rng=SeededRng(seed=1))  # type: ignore[arg-type]
    assert len(result.metrics) == 14


def test_there_are_seven_bias_findings() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_statistical_validation(evidence, rng=SeededRng(seed=1))  # type: ignore[arg-type]
    assert len(result.bias_findings) == 7
