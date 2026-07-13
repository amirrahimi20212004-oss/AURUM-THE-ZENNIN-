"""Account/instrument/portfolio/cost data model (`docs/08`, Milestone
10). Every type here is an **explicit input** `risk` never fetches
itself — `risk` may import only `common`, `registry`, `audit` (docs/03
§4), has no broker connection, and no other module in this platform has
one either (`docs/08` §1/§2). Callers (a research/backtest harness
today) construct these from `docs/08` §3.1/§4.1's synthetic research
defaults or their own fixtures — nothing here silently applies a
default when a value is omitted.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from aurum_contracts import DecimalValue

from aurum_core.common.time import require_utc

Direction = Literal["long", "short"]
TradingState = Literal["active", "restricted", "halted"]

_VALID_TRADING_STATES = frozenset({"active", "restricted", "halted"})
_VALID_DIRECTIONS = frozenset({"long", "short"})

_CURRENCY_SCALE = 2
"""Scale used for every derived (never-stored) currency sum in this
module — matches the two-decimal-place convention every synthetic
`docs/08` §3.1/§4.1 currency figure already uses."""


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class AccountState:
    """`docs/08` §3. A point-in-time snapshot — never mutated, never
    fetched by `risk` itself."""

    account_id: str
    account_currency: str
    account_balance: DecimalValue
    account_equity: DecimalValue
    unrealised_pnl: DecimalValue
    realised_pnl_today: DecimalValue
    daily_start_equity: DecimalValue
    used_margin: DecimalValue
    leverage: DecimalValue
    trading_state: TradingState
    as_of: datetime

    def __post_init__(self) -> None:
        _require_nonempty(self.account_id, field_name="account_id")
        _require_nonempty(self.account_currency, field_name="account_currency")
        if self.trading_state not in _VALID_TRADING_STATES:
            raise ValueError(
                f"trading_state must be one of {sorted(_VALID_TRADING_STATES)}, "
                f"got {self.trading_state!r}"
            )
        require_utc(self.as_of, field_name="as_of")

    @property
    def free_margin(self) -> DecimalValue:
        """`docs/08` §3: treated as identical to "available_margin" —
        no real broker margin API exists to justify a distinct figure
        (B-04)."""
        value = self.account_equity.to_decimal() - self.used_margin.to_decimal()
        return DecimalValue.from_decimal(value, scale=self.account_equity.scale)


@dataclass(frozen=True, slots=True, kw_only=True)
class InstrumentMetadata:
    """`docs/08` §4. Static per-instrument broker/contract facts."""

    instrument: str
    contract_size: DecimalValue
    tick_size: DecimalValue
    min_size: DecimalValue
    max_size: DecimalValue
    size_increment: DecimalValue
    margin_requirement_rate: DecimalValue

    def __post_init__(self) -> None:
        _require_nonempty(self.instrument, field_name="instrument")
        if self.contract_size.to_decimal() <= 0:
            raise ValueError("contract_size must be positive")
        if self.tick_size.to_decimal() <= 0:
            raise ValueError("tick_size must be positive")
        if self.min_size.to_decimal() <= 0:
            raise ValueError("min_size must be positive")
        if self.size_increment.to_decimal() <= 0:
            raise ValueError("size_increment must be positive")
        if self.max_size.to_decimal() < self.min_size.to_decimal():
            raise ValueError("max_size must be >= min_size")
        if self.margin_requirement_rate.to_decimal() <= 0:
            raise ValueError("margin_requirement_rate must be positive")

    @property
    def tick_value(self) -> DecimalValue:
        """`docs/08` §4: `tick_size * contract_size`, assuming a linear
        instrument quoted in the account's own currency (no FX
        conversion step — disclosed simplification)."""
        value = self.tick_size.to_decimal() * self.contract_size.to_decimal()
        return DecimalValue.from_decimal(value, scale=self.tick_size.scale)


@dataclass(frozen=True, slots=True, kw_only=True)
class OpenExposure:
    """`docs/08` §5. One currently-open position, as known to the
    caller — `risk` does not itself track position lifecycle."""

    strategy_id: str
    direction: Direction
    instrument: str
    approved_cash_risk: DecimalValue
    opened_at: datetime

    def __post_init__(self) -> None:
        _require_nonempty(self.strategy_id, field_name="strategy_id")
        _require_nonempty(self.instrument, field_name="instrument")
        if self.direction not in _VALID_DIRECTIONS:
            raise ValueError(
                f"direction must be one of {sorted(_VALID_DIRECTIONS)}, "
                f"got {self.direction!r}"
            )
        if self.approved_cash_risk.to_decimal() < 0:
            raise ValueError("approved_cash_risk must be >= 0")
        require_utc(self.opened_at, field_name="opened_at")


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioState:
    """`docs/08` §5. An explicit, caller-supplied snapshot of currently
    open risk exposure and today's/this week's realised outcomes —
    never autonomously derived by `risk` (no position-lifecycle ledger
    exists anywhere in this platform yet)."""

    as_of: datetime
    open_positions: tuple[OpenExposure, ...]
    weekly_start_equity: DecimalValue
    weekly_realised_pnl: DecimalValue
    full_risk_losses_today: int

    def __post_init__(self) -> None:
        require_utc(self.as_of, field_name="as_of")
        if self.full_risk_losses_today < 0:
            raise ValueError("full_risk_losses_today must be >= 0")

    @property
    def position_count(self) -> int:
        return len(self.open_positions)

    @property
    def total_open_cash_risk(self) -> DecimalValue:
        return self._sum_where(lambda _: True)

    def open_cash_risk_by_strategy(self, strategy_id: str) -> DecimalValue:
        return self._sum_where(lambda p: p.strategy_id == strategy_id)

    def open_cash_risk_by_direction(self, direction: Direction) -> DecimalValue:
        return self._sum_where(lambda p: p.direction == direction)

    def open_cash_risk_by_instrument(self, instrument: str) -> DecimalValue:
        return self._sum_where(lambda p: p.instrument == instrument)

    def has_duplicate_exposure(
        self, *, strategy_id: str, direction: Direction, instrument: str
    ) -> bool:
        return any(
            p.strategy_id == strategy_id
            and p.direction == direction
            and p.instrument == instrument
            for p in self.open_positions
        )

    def _sum_where(self, predicate: Callable[[OpenExposure], bool]) -> DecimalValue:
        total = sum(
            (
                p.approved_cash_risk.to_decimal()
                for p in self.open_positions
                if predicate(p)
            ),
            start=Decimal(0),
        )
        return DecimalValue.from_decimal(total, scale=_CURRENCY_SCALE)


@dataclass(frozen=True, slots=True, kw_only=True)
class CostAssumptions:
    """`docs/08` §6. Structural mirror of `research.execution.CostModel`
    (DOC-11 §5) — restated here because `risk` cannot import `research`
    (docs/03 §4)."""

    spread: DecimalValue
    slippage: DecimalValue
    as_of: datetime
    commission_flat: DecimalValue | None = None
    commission_rate: DecimalValue | None = None

    def __post_init__(self) -> None:
        if self.commission_flat is not None and self.commission_rate is not None:
            raise ValueError(
                "commission_flat and commission_rate are mutually exclusive "
                "(docs/08 §6 / DOC-11 §5)"
            )
        require_utc(self.as_of, field_name="as_of")
