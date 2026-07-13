"""Portfolio Ledger (docs/29 §4; ADR-0014 Part B). Every ledger fact —
cash movement, margin change, realised P&L, commission, fee, swap,
equity/drawdown/daily-P&L snapshots — is one append-only `paper_events`
row (`paper.events.record_paper_event`). **Nothing here is ever a
mutable running total**: `balance`/`equity`/`used_margin`/`drawdown` are
always a reduction over a session's own event log, computed on demand —
docs/29 §4.1's "one generic table, derived current state" discipline,
mirroring `shadow.session.get_session_status`'s "latest event wins"
pattern generalised to a running sum.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from aurum_core.common.time import require_utc
from aurum_core.paper.events import PaperEvent, list_paper_events, record_paper_event
from aurum_core.paper.positions import PaperClosedPosition, list_closed_positions

_LEDGER_KINDS = frozenset(
    {
        "cash_movement",
        "margin_reserved",
        "margin_released",
        "realized_pnl",
        "commission",
        "fee",
        "swap",
        "equity_snapshot",
        "drawdown_snapshot",
        "daily_pnl_snapshot",
    }
)


def record_cash_movement(
    *, session_id: str, amount: Decimal, reason: str, at: datetime
) -> None:
    """docs/29 §4.2 — currently only ever called once per session, at
    the initial deposit (`paper.session.start_paper_session`'s caller is
    responsible for calling this once the session exists); exposed
    generally so a future top-up/withdrawal has somewhere to record
    itself without inventing a new kind."""
    require_utc(at, field_name="at")
    record_paper_event(
        session_id=session_id,
        correlation_id=None,
        kind="cash_movement",
        payload={"amount": str(amount), "reason": reason},
        recorded_at=at,
    )


def record_margin_reserved(
    *,
    session_id: str,
    correlation_id: str,
    position_id: str,
    amount: Decimal,
    at: datetime,
) -> None:
    require_utc(at, field_name="at")
    if amount < 0:
        raise ValueError("amount must be >= 0")
    record_paper_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="margin_reserved",
        payload={"position_id": position_id, "amount": str(amount)},
        recorded_at=at,
    )


def record_margin_released(
    *,
    session_id: str,
    correlation_id: str,
    position_id: str,
    amount: Decimal,
    at: datetime,
) -> None:
    require_utc(at, field_name="at")
    if amount < 0:
        raise ValueError("amount must be >= 0")
    record_paper_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="margin_released",
        payload={"position_id": position_id, "amount": str(amount)},
        recorded_at=at,
    )


def record_realized_pnl(
    *,
    session_id: str,
    correlation_id: str,
    position_id: str,
    amount: Decimal,
    at: datetime,
) -> None:
    """docs/29 §4.4 — `amount` is the *gross* realised P&L (signed,
    currency, before commission); `record_commission` is a separate
    entry, never netted into this one, so each ledger line has exactly
    one meaning."""
    require_utc(at, field_name="at")
    record_paper_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="realized_pnl",
        payload={"position_id": position_id, "amount": str(amount)},
        recorded_at=at,
    )


def record_commission(
    *,
    session_id: str,
    correlation_id: str,
    position_id: str,
    amount: Decimal,
    at: datetime,
) -> None:
    require_utc(at, field_name="at")
    if amount < 0:
        raise ValueError("amount must be >= 0")
    record_paper_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="commission",
        payload={"position_id": position_id, "amount": str(amount)},
        recorded_at=at,
    )


def record_fee(
    *,
    session_id: str,
    position_id: str | None,
    amount: Decimal,
    reason: str,
    at: datetime,
) -> None:
    """docs/29 §4.6 — structure only. `paper.broker` never calls this
    autonomously with a non-zero, self-computed amount; it exists so a
    caller with a genuine fee figure has somewhere honest to record it."""
    require_utc(at, field_name="at")
    record_paper_event(
        session_id=session_id,
        correlation_id=None,
        kind="fee",
        payload={"position_id": position_id, "amount": str(amount), "reason": reason},
        recorded_at=at,
    )


def record_swap_charge(
    *, session_id: str, position_id: str, amount: Decimal, nights: int, at: datetime
) -> None:
    """docs/29 §4.6 — structure only. `paper.broker` never calls this
    autonomously; no confirmed overnight-rollover rate exists for any
    broker Aurum has evaluated (mirrors DOC-11 §5's spread/slippage/
    commission "no built-in default" discipline)."""
    require_utc(at, field_name="at")
    if nights < 0:
        raise ValueError("nights must be >= 0")
    record_paper_event(
        session_id=session_id,
        correlation_id=None,
        kind="swap",
        payload={"position_id": position_id, "amount": str(amount), "nights": nights},
        recorded_at=at,
    )


def record_equity_snapshot(
    *,
    session_id: str,
    balance: Decimal,
    equity: Decimal,
    used_margin: Decimal,
    floating_pnl: Decimal,
    at: datetime,
) -> None:
    require_utc(at, field_name="at")
    record_paper_event(
        session_id=session_id,
        correlation_id=None,
        kind="equity_snapshot",
        payload={
            "balance": str(balance),
            "equity": str(equity),
            "used_margin": str(used_margin),
            "floating_pnl": str(floating_pnl),
        },
        recorded_at=at,
    )


def record_drawdown_snapshot(
    *, session_id: str, equity: Decimal, peak_equity: Decimal, at: datetime
) -> None:
    drawdown = max(Decimal(0), peak_equity - equity)
    require_utc(at, field_name="at")
    record_paper_event(
        session_id=session_id,
        correlation_id=None,
        kind="drawdown_snapshot",
        payload={
            "equity": str(equity),
            "peak_equity": str(peak_equity),
            "drawdown": str(drawdown),
        },
        recorded_at=at,
    )


def record_daily_pnl_snapshot(
    *, session_id: str, day: date, realized_pnl_that_day: Decimal, at: datetime
) -> None:
    require_utc(at, field_name="at")
    record_paper_event(
        session_id=session_id,
        correlation_id=None,
        kind="daily_pnl_snapshot",
        payload={
            "day": day.isoformat(),
            "realized_pnl_that_day": str(realized_pnl_that_day),
        },
        recorded_at=at,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class LedgerBalances:
    """docs/29 §4.5's derived (never stored) current-state reductions."""

    balance: Decimal
    used_margin: Decimal
    equity: Decimal
    """`balance + floating_pnl`, where `floating_pnl` is supplied by the
    caller's most recent `equity_snapshot` (mark-to-market requires the
    latest known price, which only `paper.broker` — the `CandleClosed`
    subscriber — has; this reduction reuses the snapshot rather than
    re-deriving mark-to-market itself)."""
    floating_pnl: Decimal
    free_margin: Decimal


def compute_balances(session_id: str, *, starting_balance: Decimal) -> LedgerBalances:
    """docs/29 §4.5. `balance` = starting balance + net realised P&L
    (realised_pnl minus commission) over every closed position;
    `used_margin` = reserved minus released; `equity`/`floating_pnl` come
    from the latest `equity_snapshot` event (or zero/`balance` if none
    has been recorded yet — a freshly-started session)."""
    events = list_paper_events(session_id)
    balance = starting_balance
    used_margin = Decimal(0)
    floating_pnl = Decimal(0)
    equity = starting_balance
    for event in events:
        if event.kind == "realized_pnl":
            balance += Decimal(str(event.payload["amount"]))
        elif event.kind == "commission":
            balance -= Decimal(str(event.payload["amount"]))
        elif event.kind == "margin_reserved":
            used_margin += Decimal(str(event.payload["amount"]))
        elif event.kind == "margin_released":
            used_margin -= Decimal(str(event.payload["amount"]))
        elif event.kind == "equity_snapshot":
            equity = Decimal(str(event.payload["equity"]))
            floating_pnl = Decimal(str(event.payload["floating_pnl"]))
    free_margin = equity - used_margin
    return LedgerBalances(
        balance=balance,
        used_margin=used_margin,
        equity=equity,
        floating_pnl=floating_pnl,
        free_margin=free_margin,
    )


def compute_max_drawdown(session_id: str) -> Decimal:
    """docs/29 §4.5 — maximum peak-to-trough drop over every recorded
    `drawdown_snapshot`, in recorded order."""
    events = list_paper_events(session_id, kind="drawdown_snapshot")
    return max(
        (Decimal(str(e.payload["drawdown"])) for e in events), default=Decimal(0)
    )


def compute_peak_equity(session_id: str, *, starting_balance: Decimal) -> Decimal:
    """docs/29 §4.5 — the highest `equity` value any `equity_snapshot`
    this session has recorded so far, or `starting_balance` if none has
    been recorded yet. `paper.broker.PaperBroker.mark_to_market` reads
    this before appending the *new* snapshot, so a session's very first
    mark-to-market compares against its own starting balance, never an
    undefined peak."""
    events = list_paper_events(session_id, kind="equity_snapshot")
    return max(
        (Decimal(str(e.payload["equity"])) for e in events), default=starting_balance
    )


def list_trade_history(session_id: str) -> tuple[PaperClosedPosition, ...]:
    """docs/29 §4.2 — "trade history" is not a distinct ledger kind; it
    is `paper.positions.list_closed_positions`, re-exported here so
    Part B's own vocabulary has a home without a second copy of position
    data."""
    return list_closed_positions(session_id)


def list_ledger_events(session_id: str) -> tuple[PaperEvent, ...]:
    """Every ledger-kind event for `session_id`, in recorded order —
    excludes order/position-lifecycle/session-status events, which have
    their own listing functions (`paper.broker`/`.positions`/`.session`)."""
    return tuple(e for e in list_paper_events(session_id) if e.kind in _LEDGER_KINDS)
