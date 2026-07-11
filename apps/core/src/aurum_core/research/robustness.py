"""Deterministic, seeded robustness tools (task scope item 9): parameter
perturbation, execution-cost stress, delayed entry, missed trades,
Monte Carlo trade-order reshuffling, bootstrap confidence intervals.

Every function takes an explicit `SeededRng` — never creates its own —
so the caller controls and persists the one seed a whole robustness
campaign used (task requirement: "seeded randomness only, with the seed
persisted"; `research.experiments` records it).

**Candle-order perturbation is deliberately not implemented.** Trades
(R-multiples) are a reasonable, if imperfect, approximation of
exchangeable observations for Monte Carlo resampling — a candle series
is not: reshuffling raw OHLC bars breaks intraday continuity and
produces a price path with gaps and discontinuities that never happened,
which is not "perturbing a valid alternative history," it is fabricating
market data (P-11). Task scope item 9 itself qualifies this ("only
where mathematically valid") — for candles specifically, it is not.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.common.rng import SeededRng
from aurum_core.research.execution import CostModel, TradeResult
from aurum_core.research.metrics import max_drawdown


@dataclass(frozen=True, slots=True, kw_only=True)
class ConfidenceInterval:
    point_estimate: Decimal
    lower: Decimal
    upper: Decimal
    confidence_level: Decimal
    resample_count: int
    seed: int


def bootstrap_confidence_interval(
    values: Sequence[Decimal],
    *,
    rng: SeededRng,
    resample_count: int = 1000,
    confidence_level: Decimal = Decimal("0.95"),
) -> ConfidenceInterval:
    """Task scope item 9: "bootstrap confidence intervals" — resamples
    `values` with replacement `resample_count` times, seeded, and reports
    the empirical percentile interval of the resampled means."""
    if len(values) == 0:
        raise ValueError("values must be non-empty")
    if not (Decimal(0) < confidence_level < Decimal(1)):
        raise ValueError("confidence_level must be strictly between 0 and 1")

    point_estimate = sum(values, Decimal(0)) / Decimal(len(values))
    resample_means = []
    for _ in range(resample_count):
        resample = rng.choices_with_replacement(values, len(values))
        resample_means.append(sum(resample, Decimal(0)) / Decimal(len(resample)))
    resample_means.sort()

    alpha = (Decimal(1) - confidence_level) / Decimal(2)
    lower_idx = max(0, min(int(alpha * Decimal(resample_count)), resample_count - 1))
    upper_idx = max(
        0,
        min(
            int((Decimal(1) - alpha) * Decimal(resample_count)) - 1, resample_count - 1
        ),
    )

    return ConfidenceInterval(
        point_estimate=point_estimate,
        lower=resample_means[lower_idx],
        upper=resample_means[upper_idx],
        confidence_level=confidence_level,
        resample_count=resample_count,
        seed=rng.seed,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class MonteCarloDrawdownResult:
    original_max_drawdown_r: Decimal
    resampled_max_drawdowns: tuple[Decimal, ...]
    worst_case_drawdown_r: Decimal
    seed: int
    trial_count: int


def monte_carlo_trade_order_drawdown(
    r_multiples: Sequence[Decimal], *, rng: SeededRng, trial_count: int = 1000
) -> MonteCarloDrawdownResult:
    """Task scope item 9: "Monte Carlo trade-order reshuffling" — proves
    a strategy's realised max drawdown isn't an artifact of the one
    historical sequence trades happened to close in, by reshuffling
    already-closed, already-independent trade outcomes (not raw
    candles — see module docstring)."""
    if len(r_multiples) == 0:
        raise ValueError("r_multiples must be non-empty")
    original = max_drawdown(tuple(r_multiples))
    resampled = tuple(
        max_drawdown(tuple(rng.shuffled(r_multiples))) for _ in range(trial_count)
    )
    return MonteCarloDrawdownResult(
        original_max_drawdown_r=original,
        resampled_max_drawdowns=resampled,
        worst_case_drawdown_r=max(resampled),
        seed=rng.seed,
        trial_count=trial_count,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ParameterPerturbationResult:
    parameter_id: str
    base_value: Decimal
    perturbed_value: Decimal
    perturbation_fraction: Decimal
    seed: int


def perturb_parameter(
    *, parameter_id: str, base_value: Decimal, max_fraction: Decimal, rng: SeededRng
) -> ParameterPerturbationResult:
    """Task scope item 9: "parameter perturbation". Draws a uniform
    fraction in `[-max_fraction, +max_fraction)` and applies it
    multiplicatively — produces one perturbed *value*; the caller feeds
    it through a fresh backtest run and compares (docs/15 §5.3:
    "plateaus, not peaks" — this function does not itself judge whether
    the plateau holds, `research.validation` does)."""
    if max_fraction < 0:
        raise ValueError("max_fraction must be >= 0")
    draw = Decimal(str(rng.random()))
    fraction = (draw * Decimal(2) - Decimal(1)) * max_fraction
    perturbed = base_value * (Decimal(1) + fraction)
    return ParameterPerturbationResult(
        parameter_id=parameter_id,
        base_value=base_value,
        perturbed_value=perturbed,
        perturbation_fraction=fraction,
        seed=rng.seed,
    )


def stress_cost_model(
    cost_model: CostModel, *, stress_multiplier: Decimal
) -> CostModel:
    """Task scope item 9: "execution-cost stress" — spread/slippage
    scaled by `stress_multiplier` (e.g. `Decimal("2")` for a 2x-cost
    scenario); commission scaled the same way, in whichever mode
    (flat/rate) the input used."""
    if stress_multiplier < 0:
        raise ValueError("stress_multiplier must be >= 0")

    def _scale(value: DecimalValue) -> DecimalValue:
        return DecimalValue.from_decimal(
            value.to_decimal() * stress_multiplier, scale=value.scale
        )

    return CostModel(
        spread=_scale(cost_model.spread),
        slippage=_scale(cost_model.slippage),
        commission_flat=(
            _scale(cost_model.commission_flat)
            if cost_model.commission_flat is not None
            else None
        ),
        commission_rate=(
            _scale(cost_model.commission_rate)
            if cost_model.commission_rate is not None
            else None
        ),
    )


def simulate_missed_trades(
    trades: Sequence[TradeResult], *, miss_fraction: Decimal, rng: SeededRng
) -> tuple[TradeResult, ...]:
    """Task scope item 9: "missed trades" — randomly drops `miss_fraction`
    of `trades` (independently per trade), simulating that not every
    generated signal would actually have been caught/filled in practice
    (execution latency, operator absence, platform downtime)."""
    if not (Decimal(0) <= miss_fraction <= Decimal(1)):
        raise ValueError("miss_fraction must be within [0, 1]")
    return tuple(
        trade for trade in trades if Decimal(str(rng.random())) >= miss_fraction
    )
