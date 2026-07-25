"""Deterministic robustness assessment (`docs/69` §9, ADR-0053) -- seven
named dimensions plus an Overall Robustness Score (eight
`ValidationScore` rows). `Regime Robustness` and `Instrument Robustness`
both directly reuse `scientific_tests.run_regime_segmentation` -- that
function already groups a return sequence by an arbitrary parallel
label sequence, so applying it once to `regime_labels` and once to
`instrument_labels` is genuine reuse, not two near-duplicate
implementations. `Liquidity Robustness` and `Execution Robustness` are
genuinely unavailable at this abstraction level (no order-book/fill or
market-depth data is read here) -- both are direct, disclosed
caller-attestation pass-throughs on `ValidationEvidenceInput`, the same
established pattern `metrics.compute_exposure`/`compute_capacity_estimate`
already use. `Market`, `Time`, and `Volatility` robustness are each
computed for real from the caller's own return evidence.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.metrics import (
    compute_sharpe_ratio as _compute_sharpe_ratio,
)
from aurum_core.research.validation_science.scientific_tests import (
    run_regime_segmentation as _run_regime_segmentation,
)
from aurum_core.research.validation_science.scientific_tests import (
    run_rolling_window_validation as _run_rolling_window_validation,
)

KNOWN_ROBUSTNESS_DIMENSION_TYPES: frozenset[str] = frozenset(
    {
        "market",
        "time",
        "instrument",
        "volatility",
        "liquidity",
        "regime",
        "execution",
        "overall",
    }
)
"""The instruction's own seven named dimensions, plus `"overall"`."""

_TIME_ROBUSTNESS_WINDOW_FRACTION = Decimal("0.25")
_VOLATILITY_ROBUSTNESS_MIN_N = 4


def compute_market_robustness(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Out-of-sample Sharpe as a fraction of in-sample Sharpe, clamped
    to `[0, 1]` -- how much of the edge measured in-sample survives on
    genuinely unseen market data. `None` when either series is too
    short for a Sharpe ratio, or the in-sample Sharpe is not positive
    (no in-sample edge whose generalisation could be assessed)."""
    is_sharpe = _compute_sharpe_ratio(evidence.in_sample_returns)
    oos_sharpe = _compute_sharpe_ratio(evidence.out_of_sample_returns)
    if is_sharpe is None or oos_sharpe is None or is_sharpe <= 0:
        return None
    return min(max(oos_sharpe / is_sharpe, Decimal(0)), Decimal(1))


def compute_time_robustness(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Direct reuse of `scientific_tests.run_rolling_window_validation`
    over `in_sample_returns` -- consistency of performance across
    contiguous sub-periods of the study's own evidence window."""
    returns = evidence.in_sample_returns
    if not returns:
        return None
    window_size = max(1, int(len(returns) * _TIME_ROBUSTNESS_WINDOW_FRACTION))
    return _run_rolling_window_validation(
        returns, window_size=window_size
    ).stability_score


def compute_instrument_robustness(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Direct reuse of `scientific_tests.run_regime_segmentation`,
    grouped by `instrument_labels` instead of `regime_labels` -- the
    function is already generic over an arbitrary parallel label
    sequence."""
    return _run_regime_segmentation(
        evidence.in_sample_returns, regime_labels=evidence.instrument_labels
    ).robustness_score


def compute_volatility_robustness(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Splits `in_sample_returns` by each observation's own absolute
    deviation from the sample mean (a realised-volatility proxy) into a
    calmer half and a more volatile half; reports the volatile half's
    own mean return as a fraction of the calmer half's mean return,
    clamped to `[0, 1]` -- does profitability persist during the
    strategy's own most volatile observations, relative to its calmest.
    `None` below four observations, or when the calmer half's mean
    return is not positive (no calm-period baseline to compare
    against)."""
    returns = evidence.in_sample_returns
    if len(returns) < _VOLATILITY_ROBUSTNESS_MIN_N:
        return None
    mean = sum(returns, Decimal(0)) / Decimal(len(returns))
    ordered = sorted(returns, key=lambda r: abs(r - mean))
    midpoint = len(ordered) // 2
    calm, volatile = ordered[:midpoint], ordered[midpoint:]
    calm_mean = sum(calm, Decimal(0)) / Decimal(len(calm))
    volatile_mean = sum(volatile, Decimal(0)) / Decimal(len(volatile))
    if calm_mean <= 0:
        return None
    return min(max(volatile_mean / calm_mean, Decimal(0)), Decimal(1))


def compute_liquidity_robustness(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Direct pass-through of `ValidationEvidenceInput
    .liquidity_robustness_score` -- genuinely unavailable at this
    abstraction level (module docstring)."""
    return evidence.liquidity_robustness_score


def compute_regime_robustness(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Direct reuse of `scientific_tests.run_regime_segmentation`,
    grouped by `regime_labels`."""
    return _run_regime_segmentation(
        evidence.in_sample_returns, regime_labels=evidence.regime_labels
    ).robustness_score


def compute_execution_robustness(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Direct pass-through of `ValidationEvidenceInput
    .execution_robustness_score` -- genuinely unavailable at this
    abstraction level (module docstring)."""
    return evidence.execution_robustness_score


@dataclass(frozen=True, slots=True, kw_only=True)
class RobustnessAssessment:
    market: Decimal | None
    time: Decimal | None
    instrument: Decimal | None
    volatility: Decimal | None
    liquidity: Decimal | None
    regime: Decimal | None
    execution: Decimal | None
    overall: Decimal | None

    def as_dict(self) -> dict[str, Decimal | None]:
        return {
            "market": self.market,
            "time": self.time,
            "instrument": self.instrument,
            "volatility": self.volatility,
            "liquidity": self.liquidity,
            "regime": self.regime,
            "execution": self.execution,
            "overall": self.overall,
        }


def compute_all_robustness_scores(
    evidence: ValidationEvidenceInput,
) -> RobustnessAssessment:
    """`docs/69` §9. Always all seven named dimensions, plus their
    unweighted mean as the Overall Robustness Score (`None` only when
    every dimension is itself `None`)."""
    market = compute_market_robustness(evidence)
    time = compute_time_robustness(evidence)
    instrument = compute_instrument_robustness(evidence)
    volatility = compute_volatility_robustness(evidence)
    liquidity = compute_liquidity_robustness(evidence)
    regime = compute_regime_robustness(evidence)
    execution = compute_execution_robustness(evidence)
    dimensions = (market, time, instrument, volatility, liquidity, regime, execution)
    available = [d for d in dimensions if d is not None]
    overall = (
        sum(available, Decimal(0)) / Decimal(len(available)) if available else None
    )
    return RobustnessAssessment(
        market=market,
        time=time,
        instrument=instrument,
        volatility=volatility,
        liquidity=liquidity,
        regime=regime,
        execution=execution,
        overall=overall,
    )
