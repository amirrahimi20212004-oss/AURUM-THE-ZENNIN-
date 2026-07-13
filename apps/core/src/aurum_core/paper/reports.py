"""Reports (docs/29 §8; ADR-0014 Part G). Every report is generated on
demand from already-persisted `paper_events` rows — never hand-assembled,
never a second bookkeeping path (mirrors `research.reports`/`shadow`'s
own reporting discipline exactly).
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from aurum_core.intelligence.sessions import week_open_utc
from aurum_core.paper.ledger import compute_balances, compute_max_drawdown
from aurum_core.paper.metrics import (
    PaperMetrics,
    compute_metrics,
    compute_strategy_breakdown,
    empty_metrics,
)
from aurum_core.paper.positions import (
    PaperClosedPosition,
    list_closed_positions,
    list_open_positions,
)
from aurum_core.paper.session import PaperSession, get_paper_session

_NUMERIC_OUTCOMES = frozenset({"CLOSED_STOP", "CLOSED_TARGET"})


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyReport:
    session_id: str
    day: date
    closed_positions: tuple[PaperClosedPosition, ...]
    realized_pnl: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class WeeklyReport:
    session_id: str
    week_start: datetime
    daily_reports: tuple[DailyReport, ...]
    total_realized_pnl: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class MonthlyReport:
    session_id: str
    year: int
    month: int
    daily_reports: tuple[DailyReport, ...]
    total_realized_pnl: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyReport:
    session_id: str
    strategy_id: str
    metrics: PaperMetrics


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioReport:
    session_id: str
    balance: Decimal
    equity: Decimal
    used_margin: Decimal
    free_margin: Decimal
    max_drawdown: Decimal
    open_position_count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class PaperTradingSummary:
    session: PaperSession
    metrics: PaperMetrics


def _closed_positions_on_day(
    session_id: str, day: date
) -> tuple[PaperClosedPosition, ...]:
    return tuple(
        p for p in list_closed_positions(session_id) if p.closed_at.date() == day
    )


def generate_daily_report(session_id: str, *, day: date) -> DailyReport:
    """docs/29 §8 — one calendar day (UTC), built from that day's closed
    positions (never a separate bookkeeping path)."""
    closed = _closed_positions_on_day(session_id, day)
    realized_pnl = sum(
        (p.net_realized_pnl for p in closed if p.outcome in _NUMERIC_OUTCOMES),
        Decimal(0),
    )
    return DailyReport(
        session_id=session_id,
        day=day,
        closed_positions=closed,
        realized_pnl=realized_pnl,
    )


def generate_weekly_report(session_id: str, *, reference: datetime) -> WeeklyReport:
    """docs/29 §8 — one `docs/07`-boundaried week
    (`intelligence.sessions.week_open_utc`, reused directly), built from
    seven daily reports."""
    week_start = week_open_utc(reference)
    daily_reports = tuple(
        generate_daily_report(session_id, day=(week_start + timedelta(days=i)).date())
        for i in range(7)
    )
    total = sum((d.realized_pnl for d in daily_reports), Decimal(0))
    return WeeklyReport(
        session_id=session_id,
        week_start=week_start,
        daily_reports=daily_reports,
        total_realized_pnl=total,
    )


def generate_monthly_report(session_id: str, *, year: int, month: int) -> MonthlyReport:
    """docs/29 §8 — one calendar month (UTC), built from that month's
    daily reports."""
    if not 1 <= month <= 12:
        raise ValueError(f"month must be between 1 and 12, got {month}")
    first_day = date(year, month, 1)
    next_month = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    days_in_month = (next_month - first_day).days
    daily_reports = tuple(
        generate_daily_report(session_id, day=first_day + timedelta(days=i))
        for i in range(days_in_month)
    )
    total = sum((d.realized_pnl for d in daily_reports), Decimal(0))
    return MonthlyReport(
        session_id=session_id,
        year=year,
        month=month,
        daily_reports=daily_reports,
        total_realized_pnl=total,
    )


def generate_strategy_report(session_id: str, *, strategy_id: str) -> StrategyReport:
    """docs/29 §8 — one `strategy_id`, built from
    `paper.metrics.compute_strategy_breakdown`. A `strategy_id` with no
    closed positions yet gets `empty_metrics()`, never a missing key
    error — the report always exists, it just may be empty."""
    breakdown = compute_strategy_breakdown(session_id)
    metrics = breakdown.get(strategy_id, empty_metrics())
    return StrategyReport(
        session_id=session_id, strategy_id=strategy_id, metrics=metrics
    )


def generate_portfolio_report(
    session_id: str, *, starting_balance: Decimal
) -> PortfolioReport:
    """docs/29 §8 — current `balance`/`equity`/`used_margin`/`drawdown`
    (docs/29 §4.5) plus open position count."""
    balances = compute_balances(session_id, starting_balance=starting_balance)
    return PortfolioReport(
        session_id=session_id,
        balance=balances.balance,
        equity=balances.equity,
        used_margin=balances.used_margin,
        free_margin=balances.free_margin,
        max_drawdown=compute_max_drawdown(session_id),
        open_position_count=len(list_open_positions(session_id)),
    )


def generate_paper_trading_summary(
    session_id: str, *, starting_balance: Decimal
) -> PaperTradingSummary:
    """docs/29 §8 — whole session: `paper.metrics`' full metric set plus
    session metadata."""
    session = get_paper_session(session_id)
    metrics = compute_metrics(session_id, starting_balance=starting_balance)
    return PaperTradingSummary(session=session, metrics=metrics)
