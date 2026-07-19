"""Deterministic, `Decimal`-only cointegration statistics (`docs/59` §9,
ADR-0043). No floats, no AI/ML anywhere in this module. OLS regression,
the Dickey-Fuller statistic, and the Monte Carlo null-distribution
simulation are each independently reimplemented here -- no import from
`analytics.correlation`, despite sharing a schema (ADR-0043 Context).

Engle-Granger's own critical values were originally derived by Monte
Carlo simulation of the null distribution (Engle & Granger, 1987) --
this module extends that same, historically authentic technique rather
than hardcoding a MacKinnon response-surface table, mirroring
`analytics.correlation`'s own "no closed-form special function exists
anywhere in this codebase" resolution (ADR-0043 Context). Every
simulated value stays `Decimal`-only via Rademacher (+-1) innovations
(`common.rng.SeededRng.choices_with_replacement`), never a float-valued
Gaussian draw.

Critically, the null simulated for `engle_granger` is a two-independent-
random-walk *spurious regression* null (simulate two independent random
walks, regress one on the other, Dickey-Fuller-test those residuals) --
correctly reproducing why Engle-Granger critical values are stricter
than plain unit-root ADF critical values. `residual_stationarity`'s own
null is a single-random-walk plain unit-root null, since it has no
first-stage regression to correct for (ADR-0043 Context).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Protocol, get_args, runtime_checkable

from aurum_core.common.rng import SeededRng

CointegrationMethod = Literal[
    "engle_granger", "residual_stationarity", "phillips_ouliaris"
]
ALL_COINTEGRATION_METHODS: frozenset[str] = frozenset(get_args(CointegrationMethod))

_NullSimulationMethod = Literal["engle_granger", "residual_stationarity"]


def is_valid_cointegration_method(value: str) -> bool:
    return value in ALL_COINTEGRATION_METHODS


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `analytics.correlation
    .CorrelationParameters`'s identical precedent (ADR-0043 Decision)."""

    null_simulations: int = 200
    bootstrap_resamples: int = 200
    confidence_level: Decimal = Decimal("0.95")
    significance_level: Decimal = Decimal("0.05")
    seed: int = 1337

    def __post_init__(self) -> None:
        if self.null_simulations < 1:
            raise ValueError("null_simulations must be a positive integer")
        if self.bootstrap_resamples < 1:
            raise ValueError("bootstrap_resamples must be a positive integer")
        if not (Decimal(0) < self.confidence_level < Decimal(1)):
            raise ValueError("confidence_level must be strictly between 0 and 1")
        if not (Decimal(0) < self.significance_level < Decimal(1)):
            raise ValueError("significance_level must be strictly between 0 and 1")


@dataclass(frozen=True, slots=True, kw_only=True)
class ConfidenceInterval:
    lower: Decimal
    upper: Decimal
    confidence_level: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class OlsResult:
    intercept: Decimal
    slope: Decimal
    residuals: tuple[Decimal, ...]


@runtime_checkable
class PhillipsOuliarisTest(Protocol):
    """`docs/59` Scope: framework-ready, zero concrete implementation --
    mirrors `relationship_discovery.CointegrationTest`/`HalfLifeEstimator`'s
    own precedent (ADR-0043 Context). `run_cointegration_analysis` raises
    a disclosed `NotImplementedError` for `cointegration_method=
    "phillips_ouliaris"` rather than silently no-op-ing."""

    def evaluate(
        self, series_a: Sequence[Decimal], series_b: Sequence[Decimal]
    ) -> Decimal: ...


def mean(series: Sequence[Decimal]) -> Decimal:
    if not series:
        raise ValueError("series must not be empty")
    return sum(series, Decimal(0)) / Decimal(len(series))


def clean_paired_series(
    series_a: Sequence[Decimal | None], series_b: Sequence[Decimal | None]
) -> tuple[tuple[Decimal, ...], tuple[Decimal, ...]]:
    """`docs/59` §9.5: listwise deletion -- any index where either series
    is `None` is dropped from both series before any statistic is
    computed. Requires equal length *before* deletion and at least four
    remaining paired points afterward (enough for a first-stage OLS plus
    at least two residual differences with a positive Dickey-Fuller
    degrees of freedom)."""
    if len(series_a) != len(series_b):
        raise ValueError(
            "series_a and series_b must have equal length before missing-value "
            f"removal, got {len(series_a)} and {len(series_b)}"
        )
    cleaned_a: list[Decimal] = []
    cleaned_b: list[Decimal] = []
    for a, b in zip(series_a, series_b, strict=True):
        if a is None or b is None:
            continue
        cleaned_a.append(a)
        cleaned_b.append(b)
    if len(cleaned_a) < 4:
        raise ValueError(
            "fewer than four paired observations remain after removing missing "
            f"values, got {len(cleaned_a)}"
        )
    return tuple(cleaned_a), tuple(cleaned_b)


def clean_single_series(series: Sequence[Decimal | None]) -> tuple[Decimal, ...]:
    """`docs/59` §9.5: the standalone-`residual_stationarity` equivalent
    of `clean_paired_series` -- drops `None` values and requires at
    least four remaining observations."""
    cleaned = tuple(value for value in series if value is not None)
    if len(cleaned) < 4:
        raise ValueError(
            "fewer than four observations remain after removing missing values, "
            f"got {len(cleaned)}"
        )
    return cleaned


def ols_regression(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal]
) -> OlsResult:
    """`docs/59` §9.1: Engle-Granger step one -- ordinary least squares
    regression of `series_b` on `series_a`. Raises `ValueError` if the
    regressor series has zero variance."""
    if len(series_a) != len(series_b):
        raise ValueError(
            f"series_a and series_b must have equal length, got {len(series_a)} "
            f"and {len(series_b)}"
        )
    if len(series_a) < 2:
        raise ValueError("series must have at least 2 paired points")
    mean_a, mean_b = mean(series_a), mean(series_b)
    numerator = sum(
        ((a - mean_a) * (b - mean_b) for a, b in zip(series_a, series_b, strict=True)),
        Decimal(0),
    )
    denominator = sum(((a - mean_a) ** 2 for a in series_a), Decimal(0))
    if denominator == 0:
        raise ValueError(
            "ols regression is undefined: the regressor series has zero variance"
        )
    slope = numerator / denominator
    intercept = mean_b - slope * mean_a
    residuals = tuple(
        b - intercept - slope * a for a, b in zip(series_a, series_b, strict=True)
    )
    return OlsResult(intercept=intercept, slope=slope, residuals=residuals)


def dickey_fuller_statistic(series: Sequence[Decimal]) -> Decimal:
    """`docs/59` §9.2: the (non-augmented) Dickey-Fuller regression
    statistic, through the origin, no lag terms -- a disclosed scope
    simplification (ADR-0043 Context). Shared by Engle-Granger step two
    (applied to the OLS residuals) and standalone Residual Stationarity
    Assessment (applied to the caller's series directly). Requires at
    least 4 points, so the regression retains a positive degrees of
    freedom (`len(series) - 3`)."""
    if len(series) < 4:
        raise ValueError(
            "series must have at least 4 points to compute a Dickey-Fuller "
            f"statistic, got {len(series)}"
        )
    lagged = series[:-1]
    diffs = tuple(series[i] - series[i - 1] for i in range(1, len(series)))
    denominator = sum((u**2 for u in lagged), Decimal(0))
    if denominator == 0:
        raise ValueError(
            "dickey-fuller statistic is undefined: series has zero variance"
        )
    rho = (
        sum((u * d for u, d in zip(lagged, diffs, strict=True)), Decimal(0))
        / denominator
    )
    residual_sq_sum = sum(
        (((d - rho * u) ** 2) for u, d in zip(lagged, diffs, strict=True)), Decimal(0)
    )
    degrees_of_freedom = Decimal(len(diffs) - 2)
    if degrees_of_freedom <= 0:
        raise ValueError(
            "series too short: at least 2 residual degrees of freedom required "
            "to compute a Dickey-Fuller statistic"
        )
    variance = residual_sq_sum / degrees_of_freedom
    standard_error = (variance / denominator).sqrt()
    if standard_error == 0:
        raise ValueError(
            "dickey-fuller statistic is undefined: zero standard error (a "
            "perfect, non-varying fit)"
        )
    return rho / standard_error


def _simulate_random_walk(rng: SeededRng, length: int) -> tuple[Decimal, ...]:
    """A single Rademacher (+-1) random walk of `length` steps -- the
    platform's only sanctioned randomness source (`SeededRng`), never a
    float-valued Gaussian draw (ADR-0043 Context)."""
    steps = rng.choices_with_replacement([Decimal("-1"), Decimal("1")], length)
    walk: list[Decimal] = []
    total = Decimal(0)
    for step in steps:
        total += step
        walk.append(total)
    return tuple(walk)


def simulate_null_distribution(
    method: _NullSimulationMethod,
    sample_size: int,
    *,
    params: CointegrationParameters | None = None,
) -> tuple[Decimal, ...]:
    """`docs/59` §9.3: seeded Monte Carlo simulation of the null
    distribution -- a two-independent-random-walk spurious-regression
    null for `engle_granger`, a single-random-walk unit-root null for
    `residual_stationarity`. Returns the sorted simulated statistics.
    A simulated trial that happens to be degenerate is skipped rather
    than raising (mirrors `analytics.correlation
    .bootstrap_confidence_interval`'s identical discipline)."""
    if method not in ("engle_granger", "residual_stationarity"):
        raise ValueError(
            "method must be one of 'engle_granger'/'residual_stationarity', "
            f"got {method!r}"
        )
    if sample_size < 4:
        raise ValueError(
            "sample_size must be at least 4 to simulate a null distribution, "
            f"got {sample_size}"
        )
    resolved_params = params or CointegrationParameters()
    rng = SeededRng(seed=resolved_params.seed)
    simulated: list[Decimal] = []
    for _ in range(resolved_params.null_simulations):
        try:
            if method == "engle_granger":
                walk_a = _simulate_random_walk(rng, sample_size)
                walk_b = _simulate_random_walk(rng, sample_size)
                ols = ols_regression(walk_a, walk_b)
                statistic = dickey_fuller_statistic(ols.residuals)
            else:
                walk = _simulate_random_walk(rng, sample_size)
                statistic = dickey_fuller_statistic(walk)
        except ValueError:
            continue
        simulated.append(statistic)
    if len(simulated) < 2:
        raise ValueError(
            "null simulation produced too few valid trials to derive critical "
            "values -- increase null_simulations or sample_size"
        )
    simulated.sort()
    return tuple(simulated)


def critical_values_from_null(
    simulated: Sequence[Decimal],
) -> tuple[Decimal, Decimal, Decimal]:
    """`docs/59` §9.3: empirical 1%/5%/10% percentiles of an already-
    sorted simulated null distribution."""
    count = len(simulated)

    def at(fraction: Decimal) -> Decimal:
        index = max(0, min(int(fraction * Decimal(count)), count - 1))
        return simulated[index]

    return at(Decimal("0.01")), at(Decimal("0.05")), at(Decimal("0.10"))


def p_value_from_null(
    simulated: Sequence[Decimal], observed_statistic: Decimal
) -> Decimal:
    """`docs/59` §9.3: empirical fraction of simulated null statistics
    `<=` the observed statistic -- more negative is stronger evidence
    against the unit-root null."""
    extreme_count = sum(1 for statistic in simulated if statistic <= observed_statistic)
    return Decimal(extreme_count) / Decimal(len(simulated))


def bootstrap_coefficient_confidence_interval(
    series_a: Sequence[Decimal],
    series_b: Sequence[Decimal],
    *,
    params: CointegrationParameters | None = None,
) -> ConfidenceInterval:
    """`docs/59` §9.4: extends `analytics.correlation
    .bootstrap_confidence_interval`'s pattern, applied to the OLS slope
    (the Engle-Granger cointegrating coefficient) instead of a
    correlation coefficient -- Engle-Granger only, `None` for the other
    two methods at the caller level."""
    resolved_params = params or CointegrationParameters()
    rng = SeededRng(seed=resolved_params.seed)
    n = len(series_a)
    resampled: list[Decimal] = []
    for _ in range(resolved_params.bootstrap_resamples):
        indices = rng.choices_with_replacement(range(n), n)
        resample_a = [series_a[i] for i in indices]
        resample_b = [series_b[i] for i in indices]
        try:
            resampled.append(ols_regression(resample_a, resample_b).slope)
        except ValueError:
            continue
    if len(resampled) < 2:
        raise ValueError(
            "bootstrap resampling produced too few valid resamples to compute a "
            "confidence interval -- the input series may be too small or too "
            "close to constant"
        )
    resampled.sort()
    resample_count = len(resampled)
    alpha = (Decimal(1) - resolved_params.confidence_level) / Decimal(2)
    lower_idx = max(0, min(int(alpha * Decimal(resample_count)), resample_count - 1))
    upper_idx = max(
        0,
        min(
            int((Decimal(1) - alpha) * Decimal(resample_count)) - 1, resample_count - 1
        ),
    )
    return ConfidenceInterval(
        lower=resampled[lower_idx],
        upper=resampled[upper_idx],
        confidence_level=resolved_params.confidence_level,
    )
