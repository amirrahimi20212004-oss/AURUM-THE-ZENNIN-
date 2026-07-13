"""Deterministic research metrics (task scope item 6; docs/15 §6;
Milestone 11 Part C robustness metrics).

All statistics are computed by this module alone — deterministic code,
never AI (P-04) — over `TradeResult`s (`research.execution`). Every
metric here is descriptive; none of them is a verdict (`research.validation`
owns verdicts) and none constitutes a profitability claim on its own
(P-14) — `ResearchMetrics` is deliberately a plain data bag, not a
pass/fail judgement.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from aurum_core.research.execution import TradeResult

_CLOSED_OUTCOMES = frozenset({"CLOSED_STOP", "CLOSED_TARGET"})
_SAMPLE_STDEV_MIN_N = 2
"""Sample standard deviation (ddof=1) is undefined for fewer than two
observations — `sharpe_ratio` is `None` below this, never a fabricated
zero-variance value."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchMetrics:
    trade_count: int
    """Every `TradeResult`, of any outcome — not just closed trades."""
    closed_trade_count: int
    win_rate: Decimal | None
    average_r: Decimal | None
    expectancy: Decimal | None
    profit_factor: Decimal | None
    max_drawdown_r: Decimal | None
    average_holding_bars: Decimal | None
    exposure: Decimal | None
    max_consecutive_wins: int
    max_consecutive_losses: int
    r_multiples: tuple[Decimal, ...]
    average_mae: Decimal | None
    average_mfe: Decimal | None
    expired_unfilled_count: int
    unresolved_data_ended_count: int
    no_trade_count: int
    risk_veto_count: int
    sharpe_ratio: Decimal | None
    """Mean(R) / sample-stdev(R) over closed trades' R-multiples —
    "Sharpe, if inputs already exist" (task scope item 6): `r_multiples`
    is already computed for every other metric here, so this reuses it
    rather than requiring a new return-series input. Not a claim of
    annualised risk-adjusted return (no trade-frequency/annualisation
    factor is applied) — a per-trade dispersion ratio only. `None` below
    `_SAMPLE_STDEV_MIN_N` observations or when the sample stdev is zero."""
    recovery_factor: Decimal | None
    """Sum(R) / max_drawdown_r — how many multiples of its own worst
    peak-to-trough drawdown the strategy's net R has recovered. `None`
    when `max_drawdown_r` is `None` or zero (nothing to divide by)."""


def compute_metrics(
    trades: Sequence[TradeResult],
    *,
    total_bars_in_range: int | None = None,
    no_trade_count: int = 0,
    risk_veto_count: int = 0,
) -> ResearchMetrics:
    """Never treats win rate alone as quality (task scope item 6) — it
    is one field among many, and `research.validation` never gates on
    it in isolation."""
    closed = [t for t in trades if t.outcome in _CLOSED_OUTCOMES]
    r_multiples = tuple(t.r_multiple for t in closed if t.r_multiple is not None)

    win_rate = None
    average_r = None
    expectancy = None
    profit_factor = None
    max_drawdown_r = None
    average_mae = None
    average_mfe = None
    average_holding_bars = None

    sharpe_ratio = None
    recovery_factor = None

    if r_multiples:
        wins = [r for r in r_multiples if r > 0]
        losses = [r for r in r_multiples if r < 0]
        win_rate = Decimal(len(wins)) / Decimal(len(r_multiples))
        average_r = sum(r_multiples, Decimal(0)) / Decimal(len(r_multiples))
        expectancy = average_r  # net-of-cost mean R *is* expectancy in R-space
        gross_profit = sum(wins, Decimal(0))
        gross_loss = abs(sum(losses, Decimal(0)))
        profit_factor = (gross_profit / gross_loss) if gross_loss != 0 else None
        max_drawdown_r = max_drawdown(r_multiples)
        sharpe_ratio = compute_sharpe_ratio(r_multiples)
        net_r = sum(r_multiples, Decimal(0))
        recovery_factor = (
            net_r / max_drawdown_r
            if max_drawdown_r is not None and max_drawdown_r != 0
            else None
        )

    maes = [t.mae for t in closed if t.mae is not None]
    if maes:
        average_mae = sum(maes, Decimal(0)) / Decimal(len(maes))
    mfes = [t.mfe for t in closed if t.mfe is not None]
    if mfes:
        average_mfe = sum(mfes, Decimal(0)) / Decimal(len(mfes))

    holding_bars = [len(t.source_candle_ids) for t in closed]
    if holding_bars:
        average_holding_bars = Decimal(sum(holding_bars)) / Decimal(len(holding_bars))

    exposure = None
    if total_bars_in_range is not None and total_bars_in_range > 0:
        bars_in_market = sum(len(t.source_candle_ids) for t in trades)
        exposure = Decimal(bars_in_market) / Decimal(total_bars_in_range)

    max_consec_wins, max_consec_losses = _max_consecutive_streaks(closed)

    return ResearchMetrics(
        trade_count=len(trades),
        closed_trade_count=len(closed),
        win_rate=win_rate,
        average_r=average_r,
        expectancy=expectancy,
        profit_factor=profit_factor,
        max_drawdown_r=max_drawdown_r,
        average_holding_bars=average_holding_bars,
        exposure=exposure,
        max_consecutive_wins=max_consec_wins,
        max_consecutive_losses=max_consec_losses,
        r_multiples=r_multiples,
        average_mae=average_mae,
        average_mfe=average_mfe,
        expired_unfilled_count=sum(
            1 for t in trades if t.outcome == "EXPIRED_UNFILLED"
        ),
        unresolved_data_ended_count=sum(
            1 for t in trades if t.outcome == "UNRESOLVED_DATA_ENDED"
        ),
        no_trade_count=no_trade_count,
        risk_veto_count=risk_veto_count,
        sharpe_ratio=sharpe_ratio,
        recovery_factor=recovery_factor,
    )


def compute_sharpe_ratio(r_multiples: Sequence[Decimal]) -> Decimal | None:
    """Mean(R) / sample-stdev(R) (ddof=1) — see `ResearchMetrics.sharpe_ratio`.
    `Decimal.sqrt()` (no `float` anywhere, ADR-0003/ADR-0010). `None`
    below `_SAMPLE_STDEV_MIN_N` observations or when every R-multiple is
    identical (zero variance — a ratio against zero is undefined, never
    reported as infinite or zero)."""
    if len(r_multiples) < _SAMPLE_STDEV_MIN_N:
        return None
    n = Decimal(len(r_multiples))
    mean = sum(r_multiples, Decimal(0)) / n
    variance = sum(((r - mean) ** 2 for r in r_multiples), Decimal(0)) / (n - 1)
    if variance == 0:
        return None
    stdev = variance.sqrt()
    return mean / stdev


def compute_strategy_breakdown(
    trades: Sequence[TradeResult],
) -> dict[str, ResearchMetrics]:
    """Part C "strategy breakdown" — `ResearchMetrics` computed
    independently per `strategy_id`, using this same module's own
    `compute_metrics` (never a second computation path). Pure grouping
    over already-available `TradeResult.strategy_id` — no new input."""
    by_strategy: dict[str, list[TradeResult]] = {}
    for trade in trades:
        by_strategy.setdefault(trade.strategy_id, []).append(trade)
    return {
        strategy_id: compute_metrics(group)
        for strategy_id, group in by_strategy.items()
    }


def compute_regime_breakdown(
    trades: Sequence[TradeResult], *, regime_by_ref: Mapping[str, str]
) -> dict[str, ResearchMetrics]:
    """Part C "regime breakdown" — `ResearchMetrics` computed
    independently per regime *label* (e.g. `"bull_trend"`), grouping on
    `TradeResult.regime_record_ref` resolved through the caller-supplied
    `regime_by_ref` mapping. Resolving a `classification_ref` to its
    `regime` label requires a database read (`intelligence.get_regime_record_by_ref`)
    — kept out of this module deliberately, so `research.metrics` stays
    pure/no-I/O; the caller (`research.reports`/a validation-report
    builder) does that one read per distinct ref and passes the result
    in. A trade whose ref is missing from the mapping, or which has no
    `regime_record_ref` at all (a strategy that ran with `regime_record_ref=None`),
    is grouped under `"unknown"` — never silently dropped."""
    by_regime: dict[str, list[TradeResult]] = {}
    for trade in trades:
        label = "unknown"
        if trade.regime_record_ref is not None:
            label = regime_by_ref.get(trade.regime_record_ref, "unknown")
        by_regime.setdefault(label, []).append(trade)
    return {label: compute_metrics(group) for label, group in by_regime.items()}


def compute_r_multiple_distribution(
    r_multiples: Sequence[Decimal], *, bucket_width: Decimal = Decimal("0.5")
) -> dict[str, int]:
    """Part D "trade distributions" — a deterministic histogram of
    closed-trade R-multiples. Each R-multiple is floored to the bucket
    it falls in (`bucket_width` wide, e.g. `[-0.5, 0.0)`, `[0.0, 0.5)`,
    ...); bucket labels are the bucket's own lower bound as a decimal
    string, so the result is stable and sorts correctly as text. No
    randomness, no binning library — plain `Decimal` floor division."""
    if bucket_width <= 0:
        raise ValueError("bucket_width must be positive")
    counts: dict[str, int] = {}
    for r in r_multiples:
        bucket_index = (r / bucket_width).to_integral_value(rounding="ROUND_FLOOR")
        bucket_lower = bucket_index * bucket_width
        label = str(bucket_lower)
        counts[label] = counts.get(label, 0) + 1
    return counts


def serialise_metrics(metrics: ResearchMetrics | None) -> dict[str, Any]:
    """JSON-safe serialisation of a `ResearchMetrics` — every `Decimal`
    as its exact string form, never a `float` round-trip. The single
    canonical serialisation `research.experiments.create_experiment`
    (persistence) and `research.reports` (aggregate reporting) both use,
    so a report can never drift from what was actually persisted."""
    if metrics is None:
        return {}
    return {
        "trade_count": metrics.trade_count,
        "closed_trade_count": metrics.closed_trade_count,
        "win_rate": str(metrics.win_rate) if metrics.win_rate is not None else None,
        "average_r": str(metrics.average_r) if metrics.average_r is not None else None,
        "expectancy": (
            str(metrics.expectancy) if metrics.expectancy is not None else None
        ),
        "profit_factor": (
            str(metrics.profit_factor) if metrics.profit_factor is not None else None
        ),
        "max_drawdown_r": (
            str(metrics.max_drawdown_r) if metrics.max_drawdown_r is not None else None
        ),
        "average_holding_bars": (
            str(metrics.average_holding_bars)
            if metrics.average_holding_bars is not None
            else None
        ),
        "exposure": str(metrics.exposure) if metrics.exposure is not None else None,
        "max_consecutive_wins": metrics.max_consecutive_wins,
        "max_consecutive_losses": metrics.max_consecutive_losses,
        "r_multiples": [str(r) for r in metrics.r_multiples],
        "average_mae": (
            str(metrics.average_mae) if metrics.average_mae is not None else None
        ),
        "average_mfe": (
            str(metrics.average_mfe) if metrics.average_mfe is not None else None
        ),
        "expired_unfilled_count": metrics.expired_unfilled_count,
        "unresolved_data_ended_count": metrics.unresolved_data_ended_count,
        "no_trade_count": metrics.no_trade_count,
        "risk_veto_count": metrics.risk_veto_count,
        "sharpe_ratio": (
            str(metrics.sharpe_ratio) if metrics.sharpe_ratio is not None else None
        ),
        "recovery_factor": (
            str(metrics.recovery_factor)
            if metrics.recovery_factor is not None
            else None
        ),
    }


def max_drawdown(r_multiples: tuple[Decimal, ...]) -> Decimal:
    """Maximum peak-to-trough drop in cumulative R, in trade sequence
    order (chronological — trades are already produced in the order the
    execution simulator closed them)."""
    cumulative = Decimal(0)
    peak = Decimal(0)
    max_dd = Decimal(0)
    for r in r_multiples:
        cumulative += r
        peak = max(peak, cumulative)
        max_dd = max(max_dd, peak - cumulative)
    return max_dd


def _max_consecutive_streaks(closed: Sequence[TradeResult]) -> tuple[int, int]:
    max_wins = 0
    max_losses = 0
    current_wins = 0
    current_losses = 0
    for trade in closed:
        if trade.r_multiple is None:
            continue
        if trade.r_multiple > 0:
            current_wins += 1
            current_losses = 0
        elif trade.r_multiple < 0:
            current_losses += 1
            current_wins = 0
        else:
            current_wins = 0
            current_losses = 0
        max_wins = max(max_wins, current_wins)
        max_losses = max(max_losses, current_losses)
    return max_wins, max_losses
