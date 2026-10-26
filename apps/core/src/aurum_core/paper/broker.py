"""Simulated Broker (docs/29 §2; ADR-0014 Part A). `PaperBroker` is a
stateful `pipeline.TradeSink` and `CandleClosed` subscriber — the same
shape as `research.execution.ExecutionSimulator` (backtest), extended
with real order acceptance/rejection, margin tracking, and an
append-only portfolio ledger. `build_paper_coordinator`/`run_paper_cycle`
wire a `PaperBroker` to a real `pipeline.UltronCoordinator` exactly as
`shadow.runner.build_shadow_coordinator`/`run_shadow_cycle` do (ADR-0013)
— a fourth execution model (P-03): never a real broker, never a network
client, never real money.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from aurum_contracts import CandleClosed

from aurum_core.common.clock import Clock
from aurum_core.common.eventbus import EventBus
from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.intelligence.sessions import classify_session
from aurum_core.paper import ledger, positions
from aurum_core.paper.events import record_paper_event
from aurum_core.paper.execution import (
    apply_entry_cost,
    apply_exit_cost,
    cost_model_from_assumptions,
    evaluate_order_acceptance,
    price_decimal,
    resolve_fill_candle,
    resolve_open_position,
    try_fill_entry,
)
from aurum_core.paper.session import get_session_status, halt_paper_session, utc_now
from aurum_core.pipeline import UltronCoordinator
from aurum_core.risk import RiskApproval, RiskEvaluator
from aurum_core.risk.account import CostAssumptions, InstrumentMetadata
from aurum_core.risk.sizing import margin_requirement
from aurum_core.strategies.framework import SetupCandidate, StrategyInterface

OrderStatus = Literal[
    "submitted", "accepted", "rejected", "filled", "cancelled", "expired"
]


def _record_order_event(
    *,
    session_id: str,
    correlation_id: str,
    order_id: str,
    kind: str,
    payload: dict[str, object],
    at: datetime,
) -> None:
    body = {"order_id": order_id, **payload}
    record_paper_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind=kind,
        payload=body,
        recorded_at=at,
    )


@dataclass(slots=True)
class _PendingOrder:
    order_id: str
    correlation_id: str
    candidate: SetupCandidate
    risk_approval: RiskApproval
    state: Literal["PENDING_ENTRY", "OPEN"] = "PENDING_ENTRY"
    position_id: str | None = None
    entry_fill_price: Decimal | None = None
    entry_time: datetime | None = None


class PaperBroker:
    """One instance per paper session — holds exactly the pending/open
    orders that session has produced. Never shared across sessions (no
    hidden global state, mirrors `ExecutionSimulator`'s own discipline)."""

    def __init__(
        self,
        *,
        session_id: str,
        provider: str,
        instrument_metadata: InstrumentMetadata,
        cost_assumptions: CostAssumptions,
        max_staleness_seconds: int,
        bus: EventBus,
    ) -> None:
        self._session_id = session_id
        self._provider = provider
        self._instrument_metadata = instrument_metadata
        self._cost_model = cost_model_from_assumptions(cost_assumptions)
        self._max_staleness_seconds = max_staleness_seconds
        self._pending: dict[str, _PendingOrder] = {}
        self._last_known_close_time: datetime | None = None
        self._last_known_close_price: Decimal | None = None
        bus.subscribe(CandleClosed, self._on_candle_closed)

    def handle_approved_candidate(
        self,
        *,
        correlation_id: str,
        candidate: SetupCandidate,
        risk_approval: RiskApproval,
    ) -> None:
        """`TradeSink` entry point (docs/29 §2.1). Evaluates acceptance
        (§2.2) before anything else — a rejected order never enters the
        DOC-11 fill state machine."""
        order_id = new_id()
        submitted_at = candidate.evaluation_time
        _record_order_event(
            session_id=self._session_id,
            correlation_id=correlation_id,
            order_id=order_id,
            kind="order_submitted",
            payload={
                "candidate_params_hash": risk_approval.candidate_params_hash,
                "strategy_id": candidate.strategy_id,
                "strategy_version": candidate.strategy_version,
                "direction": candidate.direction,
                "entry_type": candidate.entry_type,
                "entry_price": str(candidate.entry_price.to_decimal()),
                "stop_price": str(candidate.stop_price.to_decimal()),
                "target_price": str(candidate.target_price.to_decimal()),
                "size": str(risk_approval.approved_size.to_decimal()),
            },
            at=submitted_at,
        )

        rejection = evaluate_order_acceptance(
            evaluation_time=submitted_at,
            last_known_candle_close_time=self._last_known_close_time,
            max_staleness_seconds=self._max_staleness_seconds,
        )
        if rejection is not None:
            _record_order_event(
                session_id=self._session_id,
                correlation_id=correlation_id,
                order_id=order_id,
                kind="order_rejected",
                payload={"reason": rejection},
                at=submitted_at,
            )
            return

        _record_order_event(
            session_id=self._session_id,
            correlation_id=correlation_id,
            order_id=order_id,
            kind="order_accepted",
            payload={},
            at=submitted_at,
        )
        self._pending[risk_approval.candidate_params_hash] = _PendingOrder(
            order_id=order_id,
            correlation_id=correlation_id,
            candidate=candidate,
            risk_approval=risk_approval,
        )

    def cancel_order(
        self, *, candidate_params_hash: str, reason: str, at: datetime
    ) -> None:
        """docs/29 §2.3 — cancels a still-`ACCEPTED` (not yet filled)
        order. No-op if the order has already filled, expired, or does
        not exist for this broker (never raises for an unknown hash —
        `run_paper_cycle`'s halt path calls this for every pending order
        without first checking which ones are genuinely still pending)."""
        pending = self._pending.get(candidate_params_hash)
        if pending is None or pending.state != "PENDING_ENTRY":
            return
        require_utc(at, field_name="at")
        _record_order_event(
            session_id=self._session_id,
            correlation_id=pending.correlation_id,
            order_id=pending.order_id,
            kind="order_cancelled",
            payload={"reason": reason},
            at=at,
        )
        del self._pending[candidate_params_hash]

    def _on_candle_closed(self, event: CandleClosed) -> None:
        self._last_known_close_time = event.close_time
        self._last_known_close_price = price_decimal(event.close)
        for params_hash, pending in list(self._pending.items()):
            if event.candle_id == pending.candidate.trigger_candle_id:
                continue  # DOC-11 §10: never resolve against the candidate's own trigger candle

            if pending.state == "PENDING_ENTRY":
                if event.close_time > pending.candidate.entry_valid_until:
                    _record_order_event(
                        session_id=self._session_id,
                        correlation_id=pending.correlation_id,
                        order_id=pending.order_id,
                        kind="order_expired",
                        payload={"reason": "ENTRY_VALID_UNTIL_ELAPSED"},
                        at=event.close_time,
                    )
                    del self._pending[params_hash]
                    continue
                fill = try_fill_entry(pending.candidate, event)
                if fill is not None:
                    self._on_entry_filled(params_hash, pending, fill, event)
                    # DOC-11 §4.5 (doc-11-v2): the fill candle itself is
                    # checked for stop/target, resolved against the trader.
                    fill_resolution = resolve_fill_candle(pending.candidate, event)
                    if fill_resolution is not None:
                        outcome, raw_exit = fill_resolution
                        self._close_position(
                            params_hash,
                            pending,
                            outcome=outcome,
                            exit_price=apply_exit_cost(
                                pending.candidate.direction, raw_exit, self._cost_model
                            ),
                            closed_at=event.close_time,
                        )
                continue

            # OPEN
            resolution = resolve_open_position(pending.candidate, event)
            if resolution is not None:
                outcome, raw_exit = resolution
                exit_price = apply_exit_cost(
                    pending.candidate.direction, raw_exit, self._cost_model
                )
                self._close_position(
                    params_hash,
                    pending,
                    outcome=outcome,
                    exit_price=exit_price,
                    closed_at=event.close_time,
                )

    def _on_entry_filled(
        self,
        params_hash: str,
        pending: _PendingOrder,
        fill: Decimal,
        event: CandleClosed,
    ) -> None:
        entry_fill_price = apply_entry_cost(
            pending.candidate.direction, fill, self._cost_model
        )
        pending.state = "OPEN"
        pending.entry_fill_price = entry_fill_price
        pending.entry_time = event.close_time
        position_id = new_id()
        pending.position_id = position_id

        margin = margin_requirement(
            normalized_size=pending.risk_approval.approved_size.to_decimal(),
            instrument=self._instrument_metadata,
            entry_price=entry_fill_price,
        )

        _record_order_event(
            session_id=self._session_id,
            correlation_id=pending.correlation_id,
            order_id=pending.order_id,
            kind="order_filled",
            payload={"position_id": position_id, "fill_price": str(entry_fill_price)},
            at=event.close_time,
        )
        positions.record_position_opened(
            session_id=self._session_id,
            correlation_id=pending.correlation_id,
            order_id=pending.order_id,
            position_id=position_id,
            candidate_params_hash=params_hash,
            strategy_id=pending.candidate.strategy_id,
            strategy_version=pending.candidate.strategy_version,
            regime_record_ref=pending.candidate.regime_record_ref,
            provider=self._provider,
            market_session=classify_session(event.close_time),
            instrument=self._instrument_metadata.instrument,
            direction=pending.candidate.direction,
            average_price=entry_fill_price,
            stop_price=pending.candidate.stop_price.to_decimal(),
            target_price=pending.candidate.target_price.to_decimal(),
            size=pending.risk_approval.approved_size.to_decimal(),
            margin_reserved=margin,
            opened_at=event.close_time,
        )
        ledger.record_margin_reserved(
            session_id=self._session_id,
            correlation_id=pending.correlation_id,
            position_id=position_id,
            amount=margin,
            at=event.close_time,
        )

    def _close_position(
        self,
        params_hash: str,
        pending: _PendingOrder,
        *,
        outcome: positions.PositionOutcome,
        exit_price: Decimal,
        closed_at: datetime,
    ) -> None:
        """docs/29 §4.4 — `r_multiple` (and, by extension, comparability
        to a backtest `TradeResult.r_multiple`) is only ever computed for
        the two *numeric* outcomes (`CLOSED_STOP`/`CLOSED_TARGET`),
        mirroring `research.execution.ExecutionSimulator._finish`
        exactly: `UNRESOLVED_DATA_ENDED` still books a real (mark-to-
        market, never fabricated) currency P&L so the ledger stays
        balanced, but never a synthetic R-multiple against risk that was
        never actually realised (DOC-11 §8's "never coerced into a
        synthetic outcome")."""
        assert pending.entry_fill_price is not None
        assert pending.entry_time is not None
        assert pending.position_id is not None

        notional_units = (
            pending.risk_approval.approved_size.to_decimal()
            * self._instrument_metadata.contract_size.to_decimal()
        )
        raw_pnl_per_unit = (
            exit_price - pending.entry_fill_price
            if pending.candidate.direction == "long"
            else pending.entry_fill_price - exit_price
        )
        gross_realized_pnl = raw_pnl_per_unit * notional_units

        planned_stop_distance = abs(
            pending.candidate.entry_price.to_decimal()
            - pending.candidate.stop_price.to_decimal()
        )
        commission_per_unit = self._cost_model.commission_in_price_units(
            risk_per_unit=planned_stop_distance
        )
        commission_amount = commission_per_unit * notional_units
        net_realized_pnl = gross_realized_pnl - commission_amount

        r_multiple = None
        if outcome in ("CLOSED_STOP", "CLOSED_TARGET") and planned_stop_distance != 0:
            r_multiple = (
                raw_pnl_per_unit - commission_per_unit
            ) / planned_stop_distance
        holding_seconds = int((closed_at - pending.entry_time).total_seconds())

        positions.record_position_closed(
            session_id=self._session_id,
            correlation_id=pending.correlation_id,
            position_id=pending.position_id,
            outcome=outcome,
            exit_price=exit_price,
            closed_at=closed_at,
            holding_time_seconds=holding_seconds,
            gross_realized_pnl=gross_realized_pnl,
            commission=commission_amount,
            net_realized_pnl=net_realized_pnl,
            r_multiple=r_multiple,
        )
        ledger.record_realized_pnl(
            session_id=self._session_id,
            correlation_id=pending.correlation_id,
            position_id=pending.position_id,
            amount=gross_realized_pnl,
            at=closed_at,
        )
        ledger.record_commission(
            session_id=self._session_id,
            correlation_id=pending.correlation_id,
            position_id=pending.position_id,
            amount=commission_amount,
            at=closed_at,
        )
        margin = margin_requirement(
            normalized_size=pending.risk_approval.approved_size.to_decimal(),
            instrument=self._instrument_metadata,
            entry_price=pending.entry_fill_price,
        )
        ledger.record_margin_released(
            session_id=self._session_id,
            correlation_id=pending.correlation_id,
            position_id=pending.position_id,
            amount=margin,
            at=closed_at,
        )
        del self._pending[params_hash]

    def cancel_all_pending_orders(self, *, reason: str, at: datetime) -> None:
        """docs/29 §2.3/§2.4 — cancels every still-`ACCEPTED` order for
        this broker's session. The one deterministic trigger for this in
        this milestone: `run_paper_cycle`'s exception handler, before
        halting the session."""
        for params_hash in list(self._pending):
            self.cancel_order(candidate_params_hash=params_hash, reason=reason, at=at)

    def resolve_unresolved_at_end_of_data(
        self, *, starting_balance: Decimal, at: datetime
    ) -> None:
        """docs/29 §3 — mirrors
        `ExecutionSimulator.resolve_unresolved_at_end_of_data` exactly.
        A still-`PENDING_ENTRY` order (no position was ever opened)
        expires with reason `DATA_ENDED_BEFORE_ENTRY`; a still-`OPEN`
        position closes as `UNRESOLVED_DATA_ENDED`, marked to market at
        the broker's own last observed close price (a real, already-seen
        price — never a fabricated zero-move exit) — never coerced into
        a synthetic win/loss/expiry. Finishes with one final
        `mark_to_market` call so the session's last `equity_snapshot`
        reflects every position this call just closed, rather than
        going stale the instant data ends."""
        for params_hash, pending in list(self._pending.items()):
            if pending.state == "PENDING_ENTRY":
                _record_order_event(
                    session_id=self._session_id,
                    correlation_id=pending.correlation_id,
                    order_id=pending.order_id,
                    kind="order_expired",
                    payload={"reason": "DATA_ENDED_BEFORE_ENTRY"},
                    at=at,
                )
                del self._pending[params_hash]
                continue
            assert pending.entry_fill_price is not None
            exit_price = (
                self._last_known_close_price
                if self._last_known_close_price is not None
                else pending.entry_fill_price
            )
            self._close_position(
                params_hash,
                pending,
                outcome="UNRESOLVED_DATA_ENDED",
                exit_price=exit_price,
                closed_at=at,
            )
        self.mark_to_market(starting_balance=starting_balance, at=at)

    def mark_to_market(self, *, starting_balance: Decimal, at: datetime) -> None:
        """docs/29 §4.5 — one call per `CandleClosed` cycle (driven by
        `run_paper_cycle`, after the coordinator/broker have both
        processed the event). Computes floating P&L over every
        still-open position at the broker's latest known close price and
        records `equity_snapshot`/`drawdown_snapshot` events."""
        require_utc(at, field_name="at")
        contract_size = self._instrument_metadata.contract_size.to_decimal()
        floating_pnl = Decimal(0)
        if self._last_known_close_price is not None:
            for open_position in positions.list_open_positions(self._session_id):
                notional_units = open_position.size * contract_size
                raw_pnl_per_unit = (
                    self._last_known_close_price - open_position.average_price
                    if open_position.direction == "long"
                    else open_position.average_price - self._last_known_close_price
                )
                floating_pnl += raw_pnl_per_unit * notional_units

        balances = ledger.compute_balances(
            self._session_id, starting_balance=starting_balance
        )
        equity = balances.balance + floating_pnl
        ledger.record_equity_snapshot(
            session_id=self._session_id,
            balance=balances.balance,
            equity=equity,
            used_margin=balances.used_margin,
            floating_pnl=floating_pnl,
            at=at,
        )
        peak_equity = ledger.compute_peak_equity(
            self._session_id, starting_balance=starting_balance
        )
        ledger.record_drawdown_snapshot(
            session_id=self._session_id,
            equity=equity,
            peak_equity=max(peak_equity, equity),
            at=at,
        )


@dataclass(slots=True)
class PaperCoordinatorBundle:
    coordinator: UltronCoordinator
    broker: PaperBroker
    bus: EventBus


def build_paper_coordinator(
    *,
    session_id: str,
    clock: Clock,
    instrument: str,
    provider: str,
    dataset_manifest_id: str,
    strategy_registry: Mapping[str, StrategyInterface],
    risk_evaluator: RiskEvaluator,
    instrument_metadata: InstrumentMetadata,
    cost_assumptions: CostAssumptions,
    max_staleness_seconds: int,
    strategy_parameters: Mapping[str, Mapping[str, object]] | None = None,
) -> PaperCoordinatorBundle:
    """Wires an `UltronCoordinator` identical in every respect to a
    live/backtest/shadow one, with a `PaperBroker` (accepts/rejects/
    fills/cancels/expires simulated orders) as its `TradeSink` —
    subscribed to `CandleClosed` *before* the coordinator's own dispatch
    is wired (mirrors `research.backtest.run_backtest`'s exact
    subscription order, so a just-approved candidate is never evaluated
    against its own trigger candle, docs/29 §3)."""
    bus = EventBus()
    broker = PaperBroker(
        session_id=session_id,
        provider=provider,
        instrument_metadata=instrument_metadata,
        cost_assumptions=cost_assumptions,
        max_staleness_seconds=max_staleness_seconds,
        bus=bus,
    )
    coordinator = UltronCoordinator(
        clock=clock,
        bus=bus,
        dataset_manifest_id=dataset_manifest_id,
        instrument=instrument,
        strategy_registry=strategy_registry,
        risk_evaluator=risk_evaluator,
        trade_sink=broker,
        strategy_parameters=strategy_parameters,  # type: ignore[arg-type]
    )
    return PaperCoordinatorBundle(coordinator=coordinator, broker=broker, bus=bus)


def run_paper_cycle(
    *,
    session_id: str,
    coordinator: UltronCoordinator,
    broker: PaperBroker,
    starting_balance: Decimal,
    event: CandleClosed,
) -> None:
    """Drives exactly one `CandleClosed` through the coordinator (docs/29
    §1: "identical deterministic pipeline"), then marks the session's
    ledger to market (§4.5). Any exception the pipeline itself raises is
    caught here — recorded implicitly by the halt below, and every
    still-`ACCEPTED` order is cancelled before the session halts
    (docs/29 §2.3/§2.4) — mirrors `shadow.runner.run_shadow_cycle`
    exactly. A normal reject/expire/veto outcome is not an exception —
    only a genuine failure of a pipeline stage reaches this handler."""
    if get_session_status(session_id) != "running":
        raise RuntimeError(
            f"cannot run a paper cycle on session {session_id!r} "
            f"— session is not 'running'"
        )
    try:
        coordinator.handle_candle_closed(event)
        broker.mark_to_market(starting_balance=starting_balance, at=event.close_time)
    except Exception as exc:
        now = utc_now()
        broker.cancel_all_pending_orders(
            reason=f"UnexpectedPipelineException: {type(exc).__name__}: {exc}",
            at=now,
        )
        halt_paper_session(
            session_id=session_id,
            reason=f"UnexpectedPipelineException: {type(exc).__name__}: {exc}",
            at=now,
        )
        raise
