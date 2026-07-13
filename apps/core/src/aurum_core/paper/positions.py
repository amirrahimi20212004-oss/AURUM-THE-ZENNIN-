"""Position Engine (docs/29 §5; ADR-0014 Part C). One append-only event
pair per position — `kind="position_opened"` / `kind="position_closed"`
— in the same generic `paper_events` table `paper.ledger` uses (docs/29
§4.1's "one table, derived state" discipline, applied to positions
instead of ledger totals). No separate table: an "open position" is a
`position_opened` event with no matching `position_closed` event for the
same `position_id`.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from aurum_core.common.time import require_utc
from aurum_core.paper.events import list_paper_events, record_paper_event
from aurum_core.strategies.framework import Direction

PositionOutcome = Literal["CLOSED_STOP", "CLOSED_TARGET", "UNRESOLVED_DATA_ENDED"]


@dataclass(frozen=True, slots=True, kw_only=True)
class PaperPosition:
    position_id: str
    session_id: str
    correlation_id: str
    order_id: str
    candidate_params_hash: str
    strategy_id: str
    strategy_version: str
    regime_record_ref: str | None
    provider: str
    market_session: str
    instrument: str
    direction: Direction
    average_price: Decimal
    """docs/29 §5: with partial fills not modelled, a position has
    exactly one fill, so this *is* the entry fill price — named
    `average_price`, not `entry_price`, so a future partial-fill
    extension would not need a field rename, only a computation
    change."""
    stop_price: Decimal
    target_price: Decimal
    size: Decimal
    margin_reserved: Decimal
    opened_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PaperClosedPosition:
    position_id: str
    session_id: str
    correlation_id: str
    order_id: str
    candidate_params_hash: str
    strategy_id: str
    strategy_version: str
    regime_record_ref: str | None
    provider: str
    market_session: str
    instrument: str
    direction: Direction
    average_price: Decimal
    stop_price: Decimal
    target_price: Decimal
    size: Decimal
    opened_at: datetime
    outcome: PositionOutcome
    exit_price: Decimal
    closed_at: datetime
    holding_time_seconds: int
    gross_realized_pnl: Decimal
    commission: Decimal
    net_realized_pnl: Decimal
    r_multiple: Decimal | None


def record_position_opened(
    *,
    session_id: str,
    correlation_id: str,
    order_id: str,
    position_id: str,
    candidate_params_hash: str,
    strategy_id: str,
    strategy_version: str,
    regime_record_ref: str | None,
    provider: str,
    market_session: str,
    instrument: str,
    direction: Direction,
    average_price: Decimal,
    stop_price: Decimal,
    target_price: Decimal,
    size: Decimal,
    margin_reserved: Decimal,
    opened_at: datetime,
) -> None:
    require_utc(opened_at, field_name="opened_at")
    record_paper_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="position_opened",
        payload={
            "position_id": position_id,
            "order_id": order_id,
            "candidate_params_hash": candidate_params_hash,
            "strategy_id": strategy_id,
            "strategy_version": strategy_version,
            "regime_record_ref": regime_record_ref,
            "provider": provider,
            "market_session": market_session,
            "instrument": instrument,
            "direction": direction,
            "average_price": str(average_price),
            "stop_price": str(stop_price),
            "target_price": str(target_price),
            "size": str(size),
            "margin_reserved": str(margin_reserved),
            "opened_at": opened_at.isoformat(),
        },
        recorded_at=opened_at,
    )


def record_position_closed(
    *,
    session_id: str,
    correlation_id: str,
    position_id: str,
    outcome: PositionOutcome,
    exit_price: Decimal,
    closed_at: datetime,
    holding_time_seconds: int,
    gross_realized_pnl: Decimal,
    commission: Decimal,
    net_realized_pnl: Decimal,
    r_multiple: Decimal | None,
) -> None:
    require_utc(closed_at, field_name="closed_at")
    record_paper_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="position_closed",
        payload={
            "position_id": position_id,
            "outcome": outcome,
            "exit_price": str(exit_price),
            "closed_at": closed_at.isoformat(),
            "holding_time_seconds": holding_time_seconds,
            "gross_realized_pnl": str(gross_realized_pnl),
            "commission": str(commission),
            "net_realized_pnl": str(net_realized_pnl),
            "r_multiple": str(r_multiple) if r_multiple is not None else None,
        },
        recorded_at=closed_at,
    )


def _position_from_opened_payload(payload: dict[str, object]) -> PaperPosition:
    return PaperPosition(
        position_id=str(payload["position_id"]),
        session_id=str(payload.get("session_id", "")),
        correlation_id=str(payload.get("correlation_id", "")),
        order_id=str(payload["order_id"]),
        candidate_params_hash=str(payload["candidate_params_hash"]),
        strategy_id=str(payload["strategy_id"]),
        strategy_version=str(payload["strategy_version"]),
        regime_record_ref=(
            str(payload["regime_record_ref"])
            if payload.get("regime_record_ref") is not None
            else None
        ),
        provider=str(payload["provider"]),
        market_session=str(payload["market_session"]),
        instrument=str(payload["instrument"]),
        direction=str(payload["direction"]),  # type: ignore[arg-type]
        average_price=Decimal(str(payload["average_price"])),
        stop_price=Decimal(str(payload["stop_price"])),
        target_price=Decimal(str(payload["target_price"])),
        size=Decimal(str(payload["size"])),
        margin_reserved=Decimal(str(payload["margin_reserved"])),
        opened_at=datetime.fromisoformat(str(payload["opened_at"])),
    )


def list_open_positions(session_id: str) -> tuple[PaperPosition, ...]:
    events = list_paper_events(session_id)
    opened: dict[str, dict[str, object]] = {}
    closed_ids: set[str] = set()
    for event in events:
        if event.kind == "position_opened":
            payload = dict(event.payload)
            payload["session_id"] = event.session_id
            payload["correlation_id"] = event.correlation_id
            opened[str(event.payload["position_id"])] = payload
        elif event.kind == "position_closed":
            closed_ids.add(str(event.payload["position_id"]))
    return tuple(
        _position_from_opened_payload(payload)
        for position_id, payload in opened.items()
        if position_id not in closed_ids
    )


def list_closed_positions(session_id: str) -> tuple[PaperClosedPosition, ...]:
    events = list_paper_events(session_id)
    opened: dict[str, dict[str, object]] = {}
    closed: list[tuple[str, str, dict[str, object]]] = []
    for event in events:
        if event.kind == "position_opened":
            payload = dict(event.payload)
            payload["session_id"] = event.session_id
            payload["correlation_id"] = event.correlation_id
            opened[str(event.payload["position_id"])] = payload
        elif event.kind == "position_closed":
            closed.append(
                (
                    str(event.payload["position_id"]),
                    event.correlation_id or "",
                    dict(event.payload),
                )
            )

    results = []
    for position_id, correlation_id, close_payload in closed:
        open_payload = opened.get(position_id)
        if open_payload is None:
            continue
        r_multiple_raw = close_payload.get("r_multiple")
        results.append(
            PaperClosedPosition(
                position_id=position_id,
                session_id=session_id,
                correlation_id=correlation_id,
                order_id=str(open_payload["order_id"]),
                candidate_params_hash=str(open_payload["candidate_params_hash"]),
                strategy_id=str(open_payload["strategy_id"]),
                strategy_version=str(open_payload["strategy_version"]),
                regime_record_ref=(
                    str(open_payload["regime_record_ref"])
                    if open_payload.get("regime_record_ref") is not None
                    else None
                ),
                provider=str(open_payload["provider"]),
                market_session=str(open_payload["market_session"]),
                instrument=str(open_payload["instrument"]),
                direction=str(open_payload["direction"]),  # type: ignore[arg-type]
                average_price=Decimal(str(open_payload["average_price"])),
                stop_price=Decimal(str(open_payload["stop_price"])),
                target_price=Decimal(str(open_payload["target_price"])),
                size=Decimal(str(open_payload["size"])),
                opened_at=datetime.fromisoformat(str(open_payload["opened_at"])),
                outcome=str(close_payload["outcome"]),  # type: ignore[arg-type]
                exit_price=Decimal(str(close_payload["exit_price"])),
                closed_at=datetime.fromisoformat(str(close_payload["closed_at"])),
                holding_time_seconds=int(str(close_payload["holding_time_seconds"])),
                gross_realized_pnl=Decimal(str(close_payload["gross_realized_pnl"])),
                commission=Decimal(str(close_payload["commission"])),
                net_realized_pnl=Decimal(str(close_payload["net_realized_pnl"])),
                r_multiple=(
                    Decimal(str(r_multiple_raw)) if r_multiple_raw is not None else None
                ),
            )
        )
    return tuple(results)


def get_position(
    session_id: str, position_id: str
) -> PaperPosition | PaperClosedPosition:
    for closed in list_closed_positions(session_id):
        if closed.position_id == position_id:
            return closed
    for open_position in list_open_positions(session_id):
        if open_position.position_id == position_id:
            return open_position
    raise LookupError(f"no position {position_id!r} in session {session_id!r}")
