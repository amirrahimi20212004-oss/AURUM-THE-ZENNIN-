"""Deterministic research metrics (task scope item 6; docs/15 §6).

All statistics are computed by this module alone — deterministic code,
never AI (P-04) — over `TradeResult`s (`research.execution`). Every
metric here is descriptive; none of them is a verdict (`research.validation`
owns verdicts) and none constitutes a profitability claim on its own
(P-14) — `ResearchMetrics` is deliberately a plain data bag, not a
pass/fail judgement.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.research.execution import TradeResult

_CLOSED_OUTCOMES = frozenset({"CLOSED_STOP", "CLOSED_TARGET"})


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
    )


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
