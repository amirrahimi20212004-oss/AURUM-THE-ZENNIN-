"""Signals, exit policies and cost models — the engine's inputs.

A strategy emits `Signal`s; an experiment pairs them with one
`ExitPolicy` and one `CostModel`. Keeping exits outside the strategy is
what lets the lab test 5-minute vs 120-minute vs session-close exits on
the *same* entries without re-deriving them (directive §5, §6, §19).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from aurum_core.strategy_lab.vocabulary import EntryType

TrailingKind = Literal["none", "atr"]


@dataclass(frozen=True, slots=True)
class Signal:
    """One trade decision made at the close of bar `decision_index`.

    The earliest possible fill is bar `decision_index + 1` (DOC-11 §3:
    the bar that produced the decision is already closed)."""

    decision_index: int
    direction: int
    """+1 long, -1 short."""
    entry_type: EntryType
    stop_price: float
    entry_price: float | None = None
    """Required for stop/limit entries; ignored for market entries."""
    target_price: float | None = None
    """Strategy-defined target, used only when the exit policy has no
    `target_r`."""
    valid_bars: int = 1
    """How many bars a stop/limit order rests before it expires."""
    tag: str = ""
    oco_group: str | None = None
    """Signals sharing a decision bar and an `oco_group` form a
    one-cancels-other bracket: the first to fill cancels the rest. If
    two fill on the same bar (OHLC cannot order them) the trade is
    marked ambiguous and the worse outcome is the conservative one."""
    annotations: tuple[tuple[str, float], ...] = ()
    """Facts the generator knew at the decision bar (e.g. opening-range
    size), carried to the conditional study by `signal_number`. Never
    read by the simulator."""

    def __post_init__(self) -> None:
        if self.direction not in (1, -1):
            raise ValueError("direction must be +1 or -1")
        if self.entry_type != "market" and self.entry_price is None:
            raise ValueError(f"{self.entry_type} entry needs entry_price")
        if self.valid_bars < 1:
            raise ValueError("valid_bars must be >= 1")


@dataclass(frozen=True, slots=True)
class ExitPolicy:
    """How every trade in an experiment leaves the market.

    All exits are optional and combine: the earliest one to trigger wins.
    A policy with no stop-independent exit at all (no target, no time,
    no session close) is allowed; trades then end at the stop or the end
    of data.
    """

    target_r: float | None = None
    max_hold_bars: int | None = None
    session_close: str | None = None
    """Session name from `data.sessions.SESSIONS`; exits at the open of
    the first bar at/after that session's end on the fill bar's date."""
    trailing: TrailingKind = "none"
    trailing_atr_multiple: float = 0.0
    partial_r: float | None = None
    partial_fraction: float = 0.0
    """A partial exit is modelled as an independent leg of the same
    trade with target `partial_r`; R is the weighted sum of the legs."""
    use_signal_target: bool = True
    signal_exit: bool = False
    """Exit at the next open after the strategy's own exit condition
    (`SignalSet.exit_long/exit_short`) first holds at a bar close."""

    def __post_init__(self) -> None:
        if self.target_r is not None and self.target_r <= 0:
            raise ValueError("target_r must be positive")
        if self.max_hold_bars is not None and self.max_hold_bars < 1:
            raise ValueError("max_hold_bars must be >= 1")
        if self.trailing == "atr" and self.trailing_atr_multiple <= 0:
            raise ValueError("an ATR trailing stop needs a positive multiple")
        if self.partial_r is not None and not 0 < self.partial_fraction < 1:
            raise ValueError("partial_fraction must be in (0, 1)")

    def label(self) -> str:
        parts = []
        if self.target_r is not None:
            parts.append(f"T{self.target_r:g}R")
        if self.max_hold_bars is not None:
            parts.append(f"H{self.max_hold_bars}")
        if self.session_close:
            parts.append(f"SC:{self.session_close}")
        if self.trailing == "atr":
            parts.append(f"TRL{self.trailing_atr_multiple:g}ATR")
        if self.partial_r is not None:
            parts.append(f"P{self.partial_fraction:g}@{self.partial_r:g}R")
        if self.signal_exit:
            parts.append("SIGX")
        return "+".join(parts) or "stop-only"


@dataclass(frozen=True, slots=True)
class CostModel:
    """Explicit execution costs, in price units. **No defaults** — the
    same rule DOC-11 §5 sets for the live simulator: any number here is
    an assumption about a venue and must be stated by whoever runs the
    experiment, and then appear in the result.

    `spread` is used only when the dataset has no bid/ask (L1). On L2
    data the bar's own measured spread is used and `spread` is ignored.
    """

    name: str
    spread: float
    slippage_per_side: float
    commission_per_side: float
    multiplier: float = 1.0
    """Scales all three for sensitivity runs (0 = frictionless,
    diagnostic only: never eligible for a verdict)."""
    assumption_source: str = "UNVALIDATED assumption"

    def __post_init__(self) -> None:
        for name in (
            "spread",
            "slippage_per_side",
            "commission_per_side",
            "multiplier",
        ):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must be non-negative")

    @property
    def is_frictionless(self) -> bool:
        return self.multiplier == 0 or (
            self.spread == 0
            and self.slippage_per_side == 0
            and self.commission_per_side == 0
        )

    def scaled(self, multiplier: float) -> CostModel:
        return CostModel(
            name=f"{self.name}x{multiplier:g}",
            spread=self.spread,
            slippage_per_side=self.slippage_per_side,
            commission_per_side=self.commission_per_side,
            multiplier=multiplier,
            assumption_source=self.assumption_source,
        )


FRICTIONLESS = CostModel(
    name="frictionless",
    spread=0.0,
    slippage_per_side=0.0,
    commission_per_side=0.0,
    multiplier=0.0,
    assumption_source="diagnostic only",
)
