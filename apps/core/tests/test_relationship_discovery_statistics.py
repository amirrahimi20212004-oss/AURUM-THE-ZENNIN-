"""`relationship_discovery.statistics` tests -- pure, no database
required.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

import pytest

from aurum_core.relationship_discovery.statistics import (
    CointegrationTest,
    CointegrationTestResult,
    HalfLifeEstimator,
    lagged_correlation,
    mean,
    pearson_correlation,
    rolling_correlation,
    spearman_correlation,
    spread_statistics,
    stdev,
    zscore,
    zscore_series,
)


def _decimals(values: list[int | str]) -> tuple[Decimal, ...]:
    return tuple(Decimal(str(v)) for v in values)


def test_mean_and_stdev_known_values() -> None:
    series = _decimals([1, 2, 3, 4, 5])
    assert mean(series) == Decimal("3")
    assert stdev(series) == Decimal("2.5").sqrt()  # sample variance = 10/4 = 2.5


def test_mean_rejects_empty_series() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        mean(())


def test_stdev_rejects_fewer_than_two_points() -> None:
    with pytest.raises(ValueError, match="at least 2 points"):
        stdev(_decimals([1]))


def test_pearson_correlation_perfect_positive() -> None:
    a = _decimals([1, 2, 3, 4, 5])
    b = _decimals([2, 4, 6, 8, 10])
    assert pearson_correlation(a, b) == Decimal("1")


def test_pearson_correlation_perfect_negative() -> None:
    a = _decimals([1, 2, 3, 4, 5])
    b = _decimals([10, 8, 6, 4, 2])
    assert pearson_correlation(a, b) == Decimal("-1")


def test_pearson_correlation_rejects_mismatched_lengths() -> None:
    with pytest.raises(ValueError, match="equal length"):
        pearson_correlation(_decimals([1, 2, 3]), _decimals([1, 2]))


def test_pearson_correlation_rejects_zero_variance() -> None:
    with pytest.raises(ValueError, match="zero variance"):
        pearson_correlation(_decimals([1, 1, 1]), _decimals([1, 2, 3]))


def test_spearman_correlation_perfect_monotonic_nonlinear() -> None:
    a = _decimals([1, 2, 3, 4, 5])
    b = _decimals([1, 4, 9, 16, 25])  # squares: monotonic, not linear
    assert spearman_correlation(a, b) == Decimal("1")
    assert pearson_correlation(a, b) != Decimal("1")


def test_spearman_correlation_handles_ties() -> None:
    a = _decimals([1, 1, 2, 3])
    b = _decimals([1, 1, 2, 3])
    assert spearman_correlation(a, b) == Decimal("1")


def test_rolling_correlation_window_count_and_values() -> None:
    a = _decimals([1, 2, 3, 4, 5])
    b = _decimals([2, 4, 6, 8, 10])
    result = rolling_correlation(a, b, window=3)
    assert len(result) == 3  # 5 - 3 + 1
    assert all(value == Decimal("1") for value in result)


def test_rolling_correlation_rejects_window_too_large() -> None:
    with pytest.raises(ValueError, match="must not exceed"):
        rolling_correlation(_decimals([1, 2, 3]), _decimals([1, 2, 3]), window=5)


def test_rolling_correlation_rejects_window_below_two() -> None:
    with pytest.raises(ValueError, match="window must be >= 2"):
        rolling_correlation(_decimals([1, 2, 3]), _decimals([1, 2, 3]), window=1)


def test_lagged_correlation_shifts_series_b_forward() -> None:
    a = _decimals([1, 2, 3, 4])
    # b is a's values shifted forward by one place, plus a leading 0
    b = _decimals([0, 1, 2, 3])
    assert lagged_correlation(a, b, lag=1) == Decimal("1")


def test_lagged_correlation_rejects_lag_too_large() -> None:
    with pytest.raises(ValueError, match="must be less than series length"):
        lagged_correlation(_decimals([1, 2, 3]), _decimals([1, 2, 3]), lag=3)


def test_zscore_known_value() -> None:
    series = _decimals([1, 2, 3, 4, 5])
    assert zscore(Decimal("3"), series) == Decimal("0")


def test_zscore_rejects_zero_variance_series() -> None:
    with pytest.raises(ValueError, match="zero variance"):
        zscore(Decimal("1"), _decimals([1, 1, 1]))


def test_zscore_series_matches_pointwise_zscore() -> None:
    series = _decimals([1, 2, 3, 4, 5])
    scored = zscore_series(series)
    assert len(scored) == len(series)
    assert scored[2] == Decimal("0")  # the mean itself


def test_spread_statistics_known_values() -> None:
    a = _decimals([10, 12, 14])
    b = _decimals([5, 5, 5])
    stats = spread_statistics(a, b)
    assert stats.mean == Decimal("7")
    assert stats.minimum == Decimal("5")
    assert stats.maximum == Decimal("9")
    assert stats.current == Decimal("9")


def test_spread_statistics_rejects_mismatched_lengths() -> None:
    with pytest.raises(ValueError, match="equal length"):
        spread_statistics(_decimals([1, 2]), _decimals([1, 2, 3]))


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubCointegrationTest:
    """A structural conformance stub -- proves the `CointegrationTest`
    Protocol is a usable, injectable seam even though this module ships
    zero concrete implementations (ADR-0029 Context)."""

    def test(
        self, series_a: Sequence[Decimal], series_b: Sequence[Decimal]
    ) -> CointegrationTestResult:
        return CointegrationTestResult(
            is_cointegrated=None, test_statistic=None, notes="stub"
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubHalfLifeEstimator:
    def estimate(self, spread_series: Sequence[Decimal]) -> Decimal | None:
        return None


def test_cointegration_test_protocol_is_structurally_satisfiable() -> None:
    stub: CointegrationTest = _StubCointegrationTest()
    assert isinstance(stub, CointegrationTest)


def test_half_life_estimator_protocol_is_structurally_satisfiable() -> None:
    stub: HalfLifeEstimator = _StubHalfLifeEstimator()
    assert isinstance(stub, HalfLifeEstimator)
