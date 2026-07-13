"""Performance Metrics (docs/29 §7; ADR-0014 Part F). Independently
computed from `paper`'s own closed positions and `equity_snapshot`/
`drawdown_snapshot` events — not a re-import of `research.metrics`
(that module operates on R-multiple-only `TradeResult`s with no
currency/equity concept; `shadow.metrics` already made the identical
"different data shape, independent but parallel implementation" choice
relative to `research.metrics` in Milestone 12). Formula *conventions*
(win rate, profit factor, expectancy, consecutive streaks) mirror
`research.metrics` exactly for cross-module vocabulary consistency.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.paper.events import list_paper_events
from aurum_core.paper.positions import PaperClosedPosition, list_closed_positions

_NUMERIC_OUTCOMES = frozenset({"CLOSED_STOP", "CLOSED_TARGET"})


@dataclass(frozen=True, slots=True, kw_only=True)
class PaperMetrics:
    trade_count: int
    """Every closed position, of any outcome — not just the numeric
    ones."""
    closed_trade_count: int
    """`CLOSED_STOP`/`CLOSED_TARGET` only — `UNRESOLVED_DATA_ENDED`
    positions have no defined win/loss."""
    equity_curve: tuple[tuple[datetime, Decimal], ...]
    balance_curve: tuple[tuple[datetime, Decimal], ...]
    max_drawdown: Decimal
    win_rate: Decimal | None
    profit_factor: Decimal | None
    expectancy: Decimal | None
    average_r: Decimal | None
    largest_win: Decimal | None
    largest_loss: Decimal | None
    max_consecutive_wins: int
    max_consecutive_losses: int
    average_trade_duration_seconds: Decimal | None


def empty_metrics() -> PaperMetrics:
    """A `PaperMetrics` for a group with no trades at all — every
    average/ratio field honestly `None`, never a fabricated zero.
    `paper.reports.generate_strategy_report` uses this for a
    `strategy_id` with no closed positions yet."""
    return PaperMetrics(
        trade_count=0,
        closed_trade_count=0,
        equity_curve=(),
        balance_curve=(),
        max_drawdown=Decimal(0),
        win_rate=None,
        profit_factor=None,
        expectancy=None,
        average_r=None,
        largest_win=None,
        largest_loss=None,
        max_consecutive_wins=0,
        max_consecutive_losses=0,
        average_trade_duration_seconds=None,
    )


def compute_equity_curve(session_id: str) -> tuple[tuple[datetime, Decimal], ...]:
    """docs/29 §7 — ordered `(at, equity)` from every `equity_snapshot`
    event, in recorded order."""
    events = list_paper_events(session_id, kind="equity_snapshot")
    return tuple(
        (event.recorded_at, Decimal(str(event.payload["equity"]))) for event in events
    )


def compute_balance_curve(
    session_id: str, *, starting_balance: Decimal
) -> tuple[tuple[datetime, Decimal], ...]:
    """docs/29 §7 — cumulative `balance` at each closed position's
    `closed_at`, in closing order."""
    closed = list_closed_positions(session_id)
    curve: list[tuple[datetime, Decimal]] = []
    running = starting_balance
    for position in closed:
        running += position.net_realized_pnl
        curve.append((position.closed_at, running))
    return tuple(curve)


def compute_metrics(session_id: str, *, starting_balance: Decimal) -> PaperMetrics:
    closed = list_closed_positions(session_id)
    numeric = [p for p in closed if p.outcome in _NUMERIC_OUTCOMES]

    win_rate = None
    profit_factor = None
    expectancy = None
    average_r = None
    largest_win = None
    largest_loss = None
    average_trade_duration_seconds = None

    if numeric:
        wins = [p for p in numeric if p.net_realized_pnl > 0]
        losses = [p for p in numeric if p.net_realized_pnl < 0]
        win_rate = Decimal(len(wins)) / Decimal(len(numeric))
        gross_profit = sum((p.net_realized_pnl for p in wins), Decimal(0))
        gross_loss = abs(sum((p.net_realized_pnl for p in losses), Decimal(0)))
        profit_factor = (gross_profit / gross_loss) if gross_loss != 0 else None
        largest_win = max((p.net_realized_pnl for p in numeric), default=None)
        largest_loss = min((p.net_realized_pnl for p in numeric), default=None)

        r_multiples = [p.r_multiple for p in numeric if p.r_multiple is not None]
        if r_multiples:
            average_r = sum(r_multiples, Decimal(0)) / Decimal(len(r_multiples))
            expectancy = average_r

        durations = [Decimal(p.holding_time_seconds) for p in numeric]
        if durations:
            average_trade_duration_seconds = sum(durations, Decimal(0)) / Decimal(
                len(durations)
            )

    max_consec_wins, max_consec_losses = _max_consecutive_streaks(numeric)

    return PaperMetrics(
        trade_count=len(closed),
        closed_trade_count=len(numeric),
        equity_curve=compute_equity_curve(session_id),
        balance_curve=compute_balance_curve(
            session_id, starting_balance=starting_balance
        ),
        max_drawdown=_max_drawdown_from_events(session_id),
        win_rate=win_rate,
        profit_factor=profit_factor,
        expectancy=expectancy,
        average_r=average_r,
        largest_win=largest_win,
        largest_loss=largest_loss,
        max_consecutive_wins=max_consec_wins,
        max_consecutive_losses=max_consec_losses,
        average_trade_duration_seconds=average_trade_duration_seconds,
    )


def _max_drawdown_from_events(session_id: str) -> Decimal:
    events = list_paper_events(session_id, kind="drawdown_snapshot")
    return max(
        (Decimal(str(e.payload["drawdown"])) for e in events), default=Decimal(0)
    )


def _max_consecutive_streaks(
    numeric: Sequence[PaperClosedPosition],
) -> tuple[int, int]:
    max_wins = 0
    max_losses = 0
    current_wins = 0
    current_losses = 0
    for position in numeric:
        if position.net_realized_pnl > 0:
            current_wins += 1
            current_losses = 0
        elif position.net_realized_pnl < 0:
            current_losses += 1
            current_wins = 0
        else:
            current_wins = 0
            current_losses = 0
        max_wins = max(max_wins, current_wins)
        max_losses = max(max_losses, current_losses)
    return max_wins, max_losses


def compute_strategy_breakdown(session_id: str) -> dict[str, PaperMetrics]:
    """docs/29 §7 — mirrors `research.metrics.compute_strategy_breakdown`'s
    exact grouping discipline, on `paper`'s own closed positions."""
    by_strategy: dict[str, list[PaperClosedPosition]] = {}
    for position in list_closed_positions(session_id):
        by_strategy.setdefault(position.strategy_id, []).append(position)
    return {
        strategy_id: _compute_metrics_for_group(group)
        for strategy_id, group in by_strategy.items()
    }


def compute_regime_breakdown(
    session_id: str, *, regime_by_ref: Mapping[str, str]
) -> dict[str, PaperMetrics]:
    """docs/29 §7 — mirrors `research.metrics.compute_regime_breakdown`'s
    exact "unknown when unresolved" discipline."""
    by_regime: dict[str, list[PaperClosedPosition]] = {}
    for position in list_closed_positions(session_id):
        label = "unknown"
        if position.regime_record_ref is not None:
            label = regime_by_ref.get(position.regime_record_ref, "unknown")
        by_regime.setdefault(label, []).append(position)
    return {
        label: _compute_metrics_for_group(group) for label, group in by_regime.items()
    }


def _compute_metrics_for_group(
    group: Sequence[PaperClosedPosition],
) -> PaperMetrics:
    """`compute_metrics` operates on a whole session's persisted events;
    breakdowns need the same formulas applied to an in-memory subset —
    this recomputes the trade-level statistics (win rate, profit factor,
    etc.) from the given `group` directly, without a second database
    read. Curve/drawdown fields are empty for a breakdown (they are only
    meaningful at the whole-session level, docs/29 §7's own scope)."""
    numeric = [p for p in group if p.outcome in _NUMERIC_OUTCOMES]
    win_rate = None
    profit_factor = None
    expectancy = None
    average_r = None
    largest_win = None
    largest_loss = None
    average_trade_duration_seconds = None

    if numeric:
        wins = [p for p in numeric if p.net_realized_pnl > 0]
        losses = [p for p in numeric if p.net_realized_pnl < 0]
        win_rate = Decimal(len(wins)) / Decimal(len(numeric))
        gross_profit = sum((p.net_realized_pnl for p in wins), Decimal(0))
        gross_loss = abs(sum((p.net_realized_pnl for p in losses), Decimal(0)))
        profit_factor = (gross_profit / gross_loss) if gross_loss != 0 else None
        largest_win = max((p.net_realized_pnl for p in numeric), default=None)
        largest_loss = min((p.net_realized_pnl for p in numeric), default=None)
        r_multiples = [p.r_multiple for p in numeric if p.r_multiple is not None]
        if r_multiples:
            average_r = sum(r_multiples, Decimal(0)) / Decimal(len(r_multiples))
            expectancy = average_r
        durations = [Decimal(p.holding_time_seconds) for p in numeric]
        if durations:
            average_trade_duration_seconds = sum(durations, Decimal(0)) / Decimal(
                len(durations)
            )

    max_consec_wins, max_consec_losses = _max_consecutive_streaks(numeric)
    return PaperMetrics(
        trade_count=len(group),
        closed_trade_count=len(numeric),
        equity_curve=(),
        balance_curve=(),
        max_drawdown=Decimal(0),
        win_rate=win_rate,
        profit_factor=profit_factor,
        expectancy=expectancy,
        average_r=average_r,
        largest_win=largest_win,
        largest_loss=largest_loss,
        max_consecutive_wins=max_consec_wins,
        max_consecutive_losses=max_consec_losses,
        average_trade_duration_seconds=average_trade_duration_seconds,
    )
