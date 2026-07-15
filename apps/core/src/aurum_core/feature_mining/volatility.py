"""Volatility features (Milestone 21 task brief "Initial Feature
Library / Volatility"): True Range, ATR, Rolling Volatility, Historical
Volatility, Realized Volatility, Parkinson Volatility — six features,
exactly as named.

**Three genuinely distinct dispersion estimators, disclosed precisely**
(never conflated, the same discipline `execution_analysis`'s own
"execution quality vs edge retention" distinction already established):
*Rolling Volatility* is the sample standard deviation (ddof=1) of
simple returns; *Historical Volatility* is the sample standard
deviation of log returns, annualised by a disclosed fixed factor;
*Realized Volatility* is the root-mean-square of log returns (assumes
zero mean, no annualisation) — the classical realised-variance-style
estimator, a different formula shape from Historical Volatility's
mean-adjusted one.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.feature_mining.categories import FeatureCategory
from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    MarketBar,
    RawFeatureOutcome,
)
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import Feature, register_feature
from aurum_core.feature_mining.statistics import rolling_mean, rolling_stdev

_CATEGORY: FeatureCategory = "volatility"

DEFAULT_ATR_WINDOW = 14
DEFAULT_VOLATILITY_WINDOW = 20
ANNUALISATION_FACTOR = Decimal(252)
"""[FEATURE DEFAULT — CONFIGURABLE]. Historical Volatility's own
annualisation factor assumes one bar per trading day; a caller
computing over a different bar cadence supplies a different
`annualisation_factor` to `compute_historical_volatility` directly —
this constant only fixes what the v1 registered feature binds to."""


def _true_range(*, high: Decimal, low: Decimal, previous_close: Decimal) -> Decimal:
    return max(high - low, abs(high - previous_close), abs(low - previous_close))


def compute_true_range(context: FeatureComputationContext) -> RawFeatureOutcome:
    current, previous = context.bars[-1], context.bars[-2]
    value = _true_range(
        high=current.high, low=current.low, previous_close=previous.close
    )
    return (value, "OK", ())


def _true_range_series(bars: tuple[MarketBar, ...], *, window: int) -> list[Decimal]:
    relevant = bars[-(window + 1) :]
    return [
        _true_range(
            high=relevant[i].high,
            low=relevant[i].low,
            previous_close=relevant[i - 1].close,
        )
        for i in range(1, len(relevant))
    ]


def compute_atr(
    context: FeatureComputationContext, *, window: int = DEFAULT_ATR_WINDOW
) -> RawFeatureOutcome:
    true_ranges = _true_range_series(context.bars, window=window)
    value = rolling_mean(true_ranges)
    if value is None:
        return (None, "UNAVAILABLE", ("no true-range observations",))
    return (value, "OK", ())


def _simple_returns(bars: tuple[MarketBar, ...], *, window: int) -> list[Decimal]:
    relevant = bars[-(window + 1) :]
    return [
        (relevant[i].close - relevant[i - 1].close) / relevant[i - 1].close
        for i in range(1, len(relevant))
        if relevant[i - 1].close != 0
    ]


def _log_returns(bars: tuple[MarketBar, ...], *, window: int) -> list[Decimal]:
    relevant = bars[-(window + 1) :]
    return [
        (relevant[i].close / relevant[i - 1].close).ln()
        for i in range(1, len(relevant))
        if relevant[i - 1].close != 0 and relevant[i].close != 0
    ]


def compute_rolling_volatility(
    context: FeatureComputationContext, *, window: int = DEFAULT_VOLATILITY_WINDOW
) -> RawFeatureOutcome:
    returns = _simple_returns(context.bars, window=window)
    value = rolling_stdev(returns)
    if value is None:
        return (None, "UNAVAILABLE", ("fewer than 2 return observations",))
    return (value, "OK", ())


def compute_historical_volatility(
    context: FeatureComputationContext,
    *,
    window: int = DEFAULT_VOLATILITY_WINDOW,
    annualisation_factor: Decimal = ANNUALISATION_FACTOR,
) -> RawFeatureOutcome:
    returns = _log_returns(context.bars, window=window)
    stdev = rolling_stdev(returns)
    if stdev is None:
        return (None, "UNAVAILABLE", ("fewer than 2 return observations",))
    return (stdev * annualisation_factor.sqrt(), "OK", ())


def compute_realized_volatility(
    context: FeatureComputationContext, *, window: int = DEFAULT_VOLATILITY_WINDOW
) -> RawFeatureOutcome:
    returns = _log_returns(context.bars, window=window)
    if not returns:
        return (None, "UNAVAILABLE", ("no return observations",))
    mean_squared = sum((r**2 for r in returns), Decimal(0)) / Decimal(len(returns))
    return (mean_squared.sqrt(), "OK", ())


def compute_parkinson_volatility(
    context: FeatureComputationContext, *, window: int = DEFAULT_VOLATILITY_WINDOW
) -> RawFeatureOutcome:
    relevant = context.bars[-window:]
    log_hl_ratios = [
        (bar.high / bar.low).ln() for bar in relevant if bar.low != 0 and bar.high > 0
    ]
    if not log_hl_ratios:
        return (None, "UNAVAILABLE", ("no valid high/low observations",))
    n = Decimal(len(log_hl_ratios))
    sum_squared = sum((r**2 for r in log_hl_ratios), Decimal(0))
    value = (sum_squared / (Decimal(4) * n * Decimal(2).ln())).sqrt()
    return (value, "OK", ())


def _register_v1() -> None:
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-VOL-001",
                version="v1",
                category=_CATEGORY,
                description=(
                    "True Range: max(high-low, |high-prev_close|, |low-prev_close|) "
                    "over the latest bar and its immediate predecessor."
                ),
                warmup_length=2,
                required_inputs=("high", "low", "close"),
            ),
            compute=compute_true_range,
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-VOL-002",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Average True Range: rolling mean of True Range over the trailing "
                    f"{DEFAULT_ATR_WINDOW} bars."
                ),
                warmup_length=DEFAULT_ATR_WINDOW + 1,
                required_inputs=("high", "low", "close"),
            ),
            compute=lambda ctx: compute_atr(ctx, window=DEFAULT_ATR_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-VOL-003",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Rolling Volatility: sample standard deviation (ddof=1) of simple "
                    f"close-to-close returns over the trailing {DEFAULT_VOLATILITY_WINDOW} "
                    f"bars, unannualised."
                ),
                warmup_length=DEFAULT_VOLATILITY_WINDOW + 1,
                required_inputs=("close",),
            ),
            compute=lambda ctx: compute_rolling_volatility(
                ctx, window=DEFAULT_VOLATILITY_WINDOW
            ),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-VOL-004",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Historical Volatility: sample standard deviation (ddof=1) of log "
                    f"returns over the trailing {DEFAULT_VOLATILITY_WINDOW} bars, "
                    f"annualised by sqrt({ANNUALISATION_FACTOR}) (assumes one bar per "
                    f"trading day, a disclosed v1 simplification)."
                ),
                warmup_length=DEFAULT_VOLATILITY_WINDOW + 1,
                required_inputs=("close",),
            ),
            compute=lambda ctx: compute_historical_volatility(
                ctx, window=DEFAULT_VOLATILITY_WINDOW
            ),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-VOL-005",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Realized Volatility: root-mean-square of log returns over the "
                    f"trailing {DEFAULT_VOLATILITY_WINDOW} bars (assumes zero mean, "
                    f"unannualised) — distinct from Historical Volatility's "
                    f"mean-adjusted, annualised formula."
                ),
                warmup_length=DEFAULT_VOLATILITY_WINDOW + 1,
                required_inputs=("close",),
            ),
            compute=lambda ctx: compute_realized_volatility(
                ctx, window=DEFAULT_VOLATILITY_WINDOW
            ),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-VOL-006",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Parkinson Volatility (1980): sqrt(sum(ln(high/low)^2) / "
                    f"(4*n*ln(2))) over the trailing {DEFAULT_VOLATILITY_WINDOW} bars, "
                    f"unannualised."
                ),
                warmup_length=DEFAULT_VOLATILITY_WINDOW,
                required_inputs=("high", "low"),
            ),
            compute=lambda ctx: compute_parkinson_volatility(
                ctx, window=DEFAULT_VOLATILITY_WINDOW
            ),
        )
    )


_register_v1()
