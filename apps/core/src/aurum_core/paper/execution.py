"""Execution rules extending DOC-11 for a simulated broker (docs/29 §2.2,
§3; ADR-0014 Part D). Entry-fill and exit (stop/target) mechanics are
**reused directly** from `research.execution` — DOC-11 §3/§4's rules are
not re-derived here, only imported (re-exported below so `paper.broker`
has one import site for every fill-rule primitive it needs). What is
genuinely new in this module: the two order-*acceptance* rejection
reasons a simulated broker can hit that a bounded backtest replay never
can (`MARKET_CLOSED`, `STALE_PRICE`, docs/29 §2.2), and a structural
`CostAssumptions` -> `CostModel` converter so `paper` never needs its own
duplicate cost type (`docs/08` §6 already declares the two structurally
identical).
"""

from datetime import datetime, timedelta
from typing import Literal

from aurum_core.common.time import require_utc
from aurum_core.intelligence.sessions import is_weekend_closure
from aurum_core.research.execution import (
    EXECUTION_MODEL_VERSION,
    CostModel,
    PositionOutcome,
    ResolutionCandle,
    apply_entry_cost,
    apply_exit_cost,
    price_decimal,
    resolve_fill_candle,
    resolve_open_position,
    try_fill_entry,
)
from aurum_core.risk.account import CostAssumptions

__all__ = [
    "EXECUTION_MODEL_VERSION",
    "CostModel",
    "PositionOutcome",
    "RejectionReason",
    "ResolutionCandle",
    "apply_entry_cost",
    "apply_exit_cost",
    "cost_model_from_assumptions",
    "evaluate_order_acceptance",
    "price_decimal",
    "resolve_fill_candle",
    "resolve_open_position",
    "try_fill_entry",
]

RejectionReason = Literal["MARKET_CLOSED", "STALE_PRICE"]


def evaluate_order_acceptance(
    *,
    evaluation_time: datetime,
    last_known_candle_close_time: datetime | None,
    max_staleness_seconds: int,
) -> RejectionReason | None:
    """docs/29 §2.2. Returns the rejection reason, or `None` if the
    order should be accepted. Both checks run on already-observed facts
    only — never a guess about the future, never a fabricated market
    condition."""
    require_utc(evaluation_time, field_name="evaluation_time")
    if is_weekend_closure(evaluation_time):
        return "MARKET_CLOSED"
    if last_known_candle_close_time is None:
        return "STALE_PRICE"
    require_utc(last_known_candle_close_time, field_name="last_known_candle_close_time")
    age = evaluation_time - last_known_candle_close_time
    if age > timedelta(seconds=max_staleness_seconds):
        return "STALE_PRICE"
    return None


def cost_model_from_assumptions(cost_assumptions: CostAssumptions) -> CostModel:
    """docs/29 §6.1 — `risk.account.CostAssumptions` (`docs/08` §6) and
    `research.execution.CostModel` (DOC-11 §5) are structurally
    identical by `docs/08`'s own declaration; this is the one place that
    equivalence is exercised, so `paper` reuses DOC-11's fill-cost
    functions directly instead of inventing a third cost type."""
    return CostModel(
        spread=cost_assumptions.spread,
        slippage=cost_assumptions.slippage,
        commission_flat=cost_assumptions.commission_flat,
        commission_rate=cost_assumptions.commission_rate,
    )
