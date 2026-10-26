"""`ExecutionSimulator` — DOC-11's deterministic fill/exit model,
implemented as a stateful `pipeline.TradeSink` (docs/02 P-03: this is
the one place backtest processing legitimately diverges from live,
which would hand an approved candidate to a Signal Publisher instead).

Event-driven by construction: rather than fetching future candles
itself (which would require `research` to import `marketdata`, not
permitted — docs/03 §4), this subscribes to the *same* `CandleClosed`
stream the coordinator consumes, resolving pending entries/exits one
candle at a time as they arrive — exactly DOC-11 §10's no-look-ahead
guarantee, expressed as an event subscription instead of a bounded
`MarketView` read (the two are equivalent here: neither can ever see a
candle before its own `CandleClosed` event fires).
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal, Protocol

from aurum_contracts import CandleClosed, DecimalValue, Price

from aurum_core.common.eventbus import EventBus
from aurum_core.risk import RiskApproval
from aurum_core.strategies.framework import Direction, SetupCandidate

PositionOutcome = Literal[
    "CLOSED_TARGET", "CLOSED_STOP", "EXPIRED_UNFILLED", "UNRESOLVED_DATA_ENDED"
]

EXECUTION_MODEL_VERSION = "doc-11-v2"
"""DOC-11's own version — recorded on every experiment (task scope item
5: "execution-model version") and required before docs/15 §5.6 will
count a run's costs as real (never frictionless-by-omission).

`doc-11-v2` (DOC-11 §4.5) resolves stop/target on the fill candle
itself; `doc-11-v1` skipped that candle entirely, so a stop-entry whose
own bar also reached the stop survived it — an optimistic gap in a model
documented as conservative by construction (docs/84 §9 F3)."""

LEGACY_EXECUTION_MODEL_VERSION = "doc-11-v1"
"""Kept only so a `doc-11-v1` experiment already on record can be replayed
bit-for-bit and compared with its v2 rerun. Never the default."""

SUPPORTED_EXECUTION_MODEL_VERSIONS = (
    EXECUTION_MODEL_VERSION,
    LEGACY_EXECUTION_MODEL_VERSION,
)


class ResolutionCandle(Protocol):
    """Structural match for `CandleClosed` (and any other OHLC-shaped
    event) — deliberately narrower than `strategies.framework.CandleLike`
    (no `instrument`/`open_time`), since fill resolution only ever needs
    price levels and the close instant. Members are `@property` (read-only)
    so `CandleClosed` — a frozen dataclass — structurally satisfies this."""

    @property
    def candle_id(self) -> str: ...
    @property
    def open(self) -> Price: ...
    @property
    def high(self) -> Price: ...
    @property
    def low(self) -> Price: ...
    @property
    def close(self) -> Price: ...
    @property
    def close_time(self) -> datetime: ...


def price_decimal(price: Price) -> Decimal:
    """Public — reused directly by `paper.execution` (Milestone 13) so
    the DOC-11 `Price`-to-`Decimal` conversion has exactly one
    implementation, not a duplicate."""
    return Decimal(price.mantissa).scaleb(-price.scale)


def _decimal(value: DecimalValue) -> Decimal:
    return value.to_decimal()


@dataclass(frozen=True, slots=True, kw_only=True)
class CostModel:
    """DOC-11 §5. No component has a built-in default — a caller must
    always decide explicitly; `is_frictionless` flags a run that opted
    into all-zero costs (permitted only as a docs/15 §5.6 diagnostic,
    never a verdict input — `research.validation` enforces that)."""

    spread: DecimalValue
    slippage: DecimalValue
    commission_flat: DecimalValue | None = None
    commission_rate: DecimalValue | None = None

    def __post_init__(self) -> None:
        if self.commission_flat is not None and self.commission_rate is not None:
            raise ValueError(
                "commission_flat and commission_rate are mutually exclusive — "
                "a run must pick exactly one commission mode (DOC-11 §5)"
            )

    @property
    def is_frictionless(self) -> bool:
        zero = Decimal(0)
        commission_zero = (
            self.commission_flat is None or self.commission_flat.to_decimal() == zero
        ) and (
            self.commission_rate is None or self.commission_rate.to_decimal() == zero
        )
        return (
            self.spread.to_decimal() == zero
            and self.slippage.to_decimal() == zero
            and commission_zero
        )

    def commission_in_price_units(self, *, risk_per_unit: Decimal) -> Decimal:
        if self.commission_flat is not None:
            return self.commission_flat.to_decimal()
        if self.commission_rate is not None:
            return self.commission_rate.to_decimal() * risk_per_unit
        return Decimal(0)


@dataclass(frozen=True, slots=True, kw_only=True)
class TradeResult:
    correlation_id: str
    candidate_params_hash: str
    strategy_id: str
    strategy_version: str
    regime_record_ref: str | None
    """Copied verbatim from the originating `SetupCandidate.regime_record_ref`
    (Milestone 11 Part C "regime breakdown") — no new lookup, no new
    persistence: the candidate already carried this reference, this
    just doesn't discard it. `None` when the strategy evaluated without
    one (the same honest-absence case `SetupCandidate` itself allows)."""
    direction: Direction
    outcome: PositionOutcome
    entry_fill_price: Decimal | None
    exit_price: Decimal | None
    entry_time: datetime | None
    exit_time: datetime | None
    r_multiple: Decimal | None
    mae: Decimal | None
    mfe: Decimal | None
    is_frictionless: bool
    source_candle_ids: tuple[str, ...]


@dataclass(slots=True)
class _PendingTrade:
    correlation_id: str
    candidate: SetupCandidate
    state: Literal["PENDING_ENTRY", "OPEN"] = "PENDING_ENTRY"
    entry_fill_price: Decimal | None = None
    entry_time: datetime | None = None
    mae: Decimal | None = None
    mfe: Decimal | None = None
    source_candle_ids: list[str] = field(default_factory=list)


def try_fill_entry(
    candidate: SetupCandidate, candle: ResolutionCandle
) -> Decimal | None:
    """DOC-11 §3. Returns the fill price if `candle` triggers entry,
    `None` otherwise. Never consulted for the trigger candle itself
    (structural guarantee lives in `ExecutionSimulator._on_candle_closed`,
    not here)."""
    open_ = price_decimal(candle.open)
    high = price_decimal(candle.high)
    low = price_decimal(candle.low)
    entry = _decimal(candidate.entry_price)

    if candidate.entry_type == "market":
        return open_

    if candidate.direction == "long":
        if candidate.entry_type == "stop":
            return max(entry, open_) if high >= entry else None
        return entry if low < entry else None  # limit
    if candidate.entry_type == "stop":
        return min(entry, open_) if low <= entry else None
    return entry if high > entry else None  # limit


def resolve_open_position(
    candidate: SetupCandidate, candle: ResolutionCandle
) -> tuple[Literal["CLOSED_STOP", "CLOSED_TARGET"], Decimal] | None:
    """DOC-11 §4. Stop-priority (§4.1) is enforced by checking `stop_hit`
    first and returning immediately — target is never even considered
    once the stop condition is true, regardless of whether both are
    within this candle's range."""
    open_ = price_decimal(candle.open)
    high = price_decimal(candle.high)
    low = price_decimal(candle.low)
    stop = _decimal(candidate.stop_price)
    target = _decimal(candidate.target_price)

    if candidate.direction == "long":
        if low <= stop:
            return "CLOSED_STOP", (open_ if open_ <= stop else stop)
        if high >= target:
            return "CLOSED_TARGET", target
        return None
    if high >= stop:
        return "CLOSED_STOP", (open_ if open_ >= stop else stop)
    if low <= target:
        return "CLOSED_TARGET", target
    return None


def resolve_fill_candle(
    candidate: SetupCandidate, candle: ResolutionCandle
) -> tuple[Literal["CLOSED_STOP", "CLOSED_TARGET"], Decimal] | None:
    """DOC-11 §4.5 (`doc-11-v2`). Exit resolution on the candle that
    filled the entry. OHLC cannot say whether a level was touched before
    or after the fill, so every case is resolved against the trader:

    - `market`: the fill is the candle's open, so the whole candle is
      post-fill and §4 applies unchanged (`resolve_open_position`).
    - `stop` / `limit`: the stop is assumed hit *after* the fill whenever
      the candle's range reaches it (stop-priority, §4.1), exiting at the
      stop level — the candle's open preceded the fill, so §4.2's gap rule
      cannot apply to it.
    - The target is credited only where geometry proves it came after the
      fill: for a `stop` entry the target lies beyond the entry level, so
      any path reaching it crossed (filled) the entry first. For a `limit`
      entry the target may have traded before price came back to fill,
      so it is never credited on the fill candle.
    """
    if candidate.entry_type == "market":
        return resolve_open_position(candidate, candle)
    high = price_decimal(candle.high)
    low = price_decimal(candle.low)
    stop = _decimal(candidate.stop_price)
    target = _decimal(candidate.target_price)
    if candidate.direction == "long":
        if low <= stop:
            return "CLOSED_STOP", stop
        if candidate.entry_type == "stop" and high >= target:
            return "CLOSED_TARGET", target
        return None
    if high >= stop:
        return "CLOSED_STOP", stop
    if candidate.entry_type == "stop" and low <= target:
        return "CLOSED_TARGET", target
    return None


def apply_entry_cost(
    direction: Direction, price: Decimal, cost_model: CostModel
) -> Decimal:
    adjustment = cost_model.spread.to_decimal() + cost_model.slippage.to_decimal()
    return price + adjustment if direction == "long" else price - adjustment


def apply_exit_cost(
    direction: Direction, price: Decimal, cost_model: CostModel
) -> Decimal:
    adjustment = cost_model.slippage.to_decimal()
    return price - adjustment if direction == "long" else price + adjustment


def _update_excursion(
    direction: Direction,
    entry: Decimal,
    candle: ResolutionCandle,
    mae: Decimal | None,
    mfe: Decimal | None,
) -> tuple[Decimal, Decimal]:
    high = price_decimal(candle.high)
    low = price_decimal(candle.low)
    if direction == "long":
        adverse = entry - low
        favourable = high - entry
    else:
        adverse = high - entry
        favourable = entry - low
    new_mae = adverse if mae is None else max(mae, adverse)
    new_mfe = favourable if mfe is None else max(mfe, favourable)
    return new_mae, new_mfe


def _update_excursion_fill_candle(
    candidate: SetupCandidate, entry: Decimal, candle: ResolutionCandle
) -> tuple[Decimal, Decimal]:
    """Excursions on the fill candle (`doc-11-v2`). MAE uses the whole
    range — a pre-fill extreme can only overstate adverse excursion,
    which is the conservative side. MFE uses only levels provably reached
    after the fill: the whole range for `market`, the favourable extreme
    for `stop` (beyond the entry level), and only the close for `limit`."""
    if candidate.entry_type != "limit":
        return _update_excursion(candidate.direction, entry, candle, None, None)
    mae, _ = _update_excursion(candidate.direction, entry, candle, None, None)
    close = price_decimal(candle.close)
    favourable = close - entry if candidate.direction == "long" else entry - close
    return mae, favourable


class ExecutionSimulator:
    """One instance per backtest run — holds exactly the pending/open
    trades that run has produced. Never shared across runs (no hidden
    global state, task scope item 2)."""

    def __init__(
        self,
        *,
        cost_model: CostModel,
        bus: EventBus,
        execution_model_version: str = EXECUTION_MODEL_VERSION,
    ) -> None:
        if execution_model_version not in SUPPORTED_EXECUTION_MODEL_VERSIONS:
            raise ValueError(
                f"unknown execution model version {execution_model_version!r}; "
                f"supported: {SUPPORTED_EXECUTION_MODEL_VERSIONS}"
            )
        self._cost_model = cost_model
        self._execution_model_version = execution_model_version
        self._pending: dict[str, _PendingTrade] = {}
        self._completed: list[TradeResult] = []
        bus.subscribe(CandleClosed, self._on_candle_closed)

    @property
    def execution_model_version(self) -> str:
        return self._execution_model_version

    @property
    def completed_trades(self) -> tuple[TradeResult, ...]:
        return tuple(self._completed)

    def handle_approved_candidate(
        self,
        *,
        correlation_id: str,
        candidate: SetupCandidate,
        risk_approval: RiskApproval,
    ) -> None:
        self._pending[risk_approval.candidate_params_hash] = _PendingTrade(
            correlation_id=correlation_id, candidate=candidate
        )

    def _on_candle_closed(self, event: CandleClosed) -> None:
        for params_hash, pending in list(self._pending.items()):
            if event.candle_id == pending.candidate.trigger_candle_id:
                continue  # DOC-11 §10: never resolve against the candidate's own trigger candle

            if pending.state == "PENDING_ENTRY":
                if event.close_time > pending.candidate.entry_valid_until:
                    self._finish(params_hash, pending, outcome="EXPIRED_UNFILLED")
                    continue
                fill = try_fill_entry(pending.candidate, event)
                if fill is not None:
                    pending.state = "OPEN"
                    pending.entry_fill_price = apply_entry_cost(
                        pending.candidate.direction, fill, self._cost_model
                    )
                    pending.entry_time = event.close_time
                    pending.source_candle_ids.append(event.candle_id)
                    if self._execution_model_version != LEGACY_EXECUTION_MODEL_VERSION:
                        self._resolve_fill_candle(params_hash, pending, event)
                continue

            # OPEN
            pending.source_candle_ids.append(event.candle_id)
            assert pending.entry_fill_price is not None
            pending.mae, pending.mfe = _update_excursion(
                pending.candidate.direction,
                pending.entry_fill_price,
                event,
                pending.mae,
                pending.mfe,
            )
            resolution = resolve_open_position(pending.candidate, event)
            if resolution is not None:
                outcome, raw_exit = resolution
                exit_price = apply_exit_cost(
                    pending.candidate.direction, raw_exit, self._cost_model
                )
                self._finish(
                    params_hash,
                    pending,
                    outcome=outcome,
                    exit_price=exit_price,
                    exit_time=event.close_time,
                )

    def _resolve_fill_candle(
        self, params_hash: str, pending: _PendingTrade, event: CandleClosed
    ) -> None:
        assert pending.entry_fill_price is not None
        pending.mae, pending.mfe = _update_excursion_fill_candle(
            pending.candidate, pending.entry_fill_price, event
        )
        resolution = resolve_fill_candle(pending.candidate, event)
        if resolution is None:
            return
        outcome, raw_exit = resolution
        self._finish(
            params_hash,
            pending,
            outcome=outcome,
            exit_price=apply_exit_cost(
                pending.candidate.direction, raw_exit, self._cost_model
            ),
            exit_time=event.close_time,
        )

    def resolve_unresolved_at_end_of_data(self) -> None:
        """Call once the replay/backtest is over — any position still
        `OPEN` or `PENDING_ENTRY` did not resolve within the available
        data (DOC-11 §8: `UNRESOLVED_DATA_ENDED`), never coerced into a
        synthetic win/loss/expiry."""
        for params_hash, pending in list(self._pending.items()):
            self._finish(params_hash, pending, outcome="UNRESOLVED_DATA_ENDED")

    def _finish(
        self,
        params_hash: str,
        pending: _PendingTrade,
        *,
        outcome: PositionOutcome,
        exit_price: Decimal | None = None,
        exit_time: datetime | None = None,
    ) -> None:
        r_multiple = None
        if outcome in ("CLOSED_STOP", "CLOSED_TARGET"):
            assert pending.entry_fill_price is not None and exit_price is not None
            risk_per_unit = abs(
                _decimal(pending.candidate.entry_price)
                - _decimal(pending.candidate.stop_price)
            )
            raw_pnl = (
                exit_price - pending.entry_fill_price
                if pending.candidate.direction == "long"
                else pending.entry_fill_price - exit_price
            )
            commission = self._cost_model.commission_in_price_units(
                risk_per_unit=risk_per_unit
            )
            r_multiple = (raw_pnl - commission) / risk_per_unit

        self._completed.append(
            TradeResult(
                correlation_id=pending.correlation_id,
                candidate_params_hash=params_hash,
                strategy_id=pending.candidate.strategy_id,
                strategy_version=pending.candidate.strategy_version,
                regime_record_ref=pending.candidate.regime_record_ref,
                direction=pending.candidate.direction,
                outcome=outcome,
                entry_fill_price=pending.entry_fill_price,
                exit_price=exit_price,
                entry_time=pending.entry_time,
                exit_time=exit_time,
                r_multiple=r_multiple,
                mae=pending.mae,
                mfe=pending.mfe,
                is_frictionless=self._cost_model.is_frictionless,
                source_candle_ids=tuple(pending.source_candle_ids),
            )
        )
        del self._pending[params_hash]
