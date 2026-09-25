"""P804 Phase 1 — the published 5-minute ORB rule, reconstructed verbatim.

Source: Zarattini, C. and Aziz, A. (2023), "Can Day Trading Really Be
Profitable? Evidence of Sustainable Long-term Profits from Opening Range
Breakout (ORB) Day Trading Strategy vs. Benchmark in the US Stock
Market", SSRN 4416622.

No modifications. No enhancements. No optimisation. No parameter search.
Every number below is the paper's own. The only additions are in
`UNSTATED`: decisions the paper leaves unspecified, which any executable
reconstruction must make. Each one is resolved in the direction that
makes the strategy look worse, and each is recorded here rather than
buried in the code.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from data import Session

# --------------------------------------------------------------------------
# The rule, as published.
# --------------------------------------------------------------------------

PUBLISHED: dict[str, str] = {
    "opening_range": (
        "The first 5-minute interval of the regular session (09:30-09:35 Eastern)."
    ),
    "direction": (
        "If the instrument rises during that first interval, buy. If it "
        "falls, sell short. Rise/fall is the first candle's close against "
        "its own open."
    ),
    "entry": "At the open of the second 5-minute interval (09:35 Eastern).",
    "stop": (
        "The low of the first 5-minute interval for a long; the high of the "
        "first interval for a short."
    ),
    "target": "Ten times the entry-to-stop distance.",
    "time_exit": (
        "Liquidate at market close if neither the stop nor the target is reached."
    ),
    "sizing": (
        "Risk 1% of current capital on the stop-out; position size capped "
        "at four times account leverage."
    ),
    "costs": (
        "USD 0.0005 per share commission. The paper assumes no bid-ask "
        "spread and no slippage."
    ),
    "sample": "2016-01-01 to 2023-02-17, QQQ (and a TQQQ variant).",
}

TARGET_MULTIPLE = 10.0
# The minimum quotable increment in US equities. A stop nearer the entry
# than one tick is not a stop: entry and stop sit inside the same quote.
MIN_STOP_DISTANCE = 0.01
RISK_FRACTION = 0.01
MAX_LEVERAGE = 4.0
PAPER_COMMISSION_PER_SHARE = 0.0005

# The paper's own headline numbers, for the replication audit to be scored
# against. Not inputs to anything.
PAPER_RESULT: dict[str, float] = {
    "win_rate": 0.24,
    "expectancy_r": 0.13,
    "trades": 1795.0,
    "sharpe": 1.13,
    "max_drawdown": 0.22,
    "total_return": 6.75,
}

# --------------------------------------------------------------------------
# What the paper does not say, and what this reconstruction does instead.
# --------------------------------------------------------------------------

UNSTATED: list[dict[str, str]] = [
    {
        "question": "The first candle closes exactly at its open. Long or short?",
        "decision": "No trade.",
        "why": "The rule keys on a rise or a fall. Neither happened.",
        "direction_of_bias": "neutral — removes a coin flip, not an edge",
    },
    {
        "question": "The first candle's high equals its low. Stop distance is zero.",
        "decision": "No trade.",
        "why": "A zero stop distance makes the R-multiple undefined and the "
        "position size infinite.",
        "direction_of_bias": "neutral",
    },
    {
        "question": "Stop and target are both inside the same 5-minute bar. Which first?",
        "decision": "The stop.",
        "why": "Five-minute OHLC does not record the path. Assuming the "
        "target first would manufacture wins that the data cannot support.",
        "direction_of_bias": "against the strategy",
    },
    {
        "question": "Price gaps through the stop rather than touching it.",
        "decision": "Fill at the stop price, not the gapped price.",
        "why": "This is the paper's own implicit assumption and it flatters "
        "the strategy. It is kept so the replication tests the paper's "
        "rule rather than a stricter one; the cost of relaxing it is "
        "measured separately in the cost sensitivity.",
        "direction_of_bias": "for the strategy — deliberately, and flagged",
    },
    {
        "question": "Which bar is 'market close'?",
        "decision": "The close of the last regular-hours 5-minute bar.",
        "why": "The vendor tape ends at 15:55 Eastern. That bar's close is "
        "the last observable regular-session price.",
        "direction_of_bias": "neutral",
    },
    {
        "question": "Early-close days and days with missing bars.",
        "decision": "Excluded entirely, and counted.",
        "why": "A half day has a different close convention; a day with a "
        "hole has an unknown path. Neither is repaired.",
        "direction_of_bias": "neutral — reported as an exclusion count",
    },
    {
        "question": "The opening range is narrower than one cent.",
        "decision": "No trade.",
        "why": "A stop closer to the entry than the minimum quotable "
        "increment cannot be placed: the two prices are the same quote. "
        "Leaving these in lets an unplaceable trade carry an arbitrarily "
        "large R-multiple in either direction.",
        "direction_of_bias": "neutral — it removes both large wins and "
        "large losses; the measured effect on QQQ is 7 trades of 4,581",
    },
    {
        "question": "What starting capital does the compounding path begin from?",
        "decision": "USD 100,000.",
        "why": "The paper reports a compounded percentage return but never "
        "states the base. 100,000 is the smallest round figure that makes "
        "whole-share flooring negligible on a 4x-leveraged ETF position "
        "and comfortably clears the US pattern-day-trader minimum.",
        "direction_of_bias": "neutral at this size; a smaller account "
        "would be worse, never better",
    },
    {
        "question": "Position size is a fractional number of shares.",
        "decision": "Floor to whole shares. A floor to zero is a skipped trade.",
        "why": "Shares are not divisible. The R-multiple statistics are "
        "unaffected; the equity path is.",
        "direction_of_bias": "against the strategy",
    },
]


# --------------------------------------------------------------------------
# Execution.
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Trade:
    """One day's ORB trade, in both R-space and equity space."""

    symbol: str
    day: str
    direction: int  # +1 long, -1 short
    entry: float
    stop: float
    target: float
    risk_per_share: float
    exit_price: float
    exit_reason: str  # "stop" | "target" | "close"
    bars_held: int
    gross_r: float
    range_pct: float  # opening range width as a fraction of entry price

    def net_r(self, round_trip_cost_per_share: float) -> float:
        """R-multiple after a round-trip cost expressed in price per share.

        cost_r is the round trip in price divided by the stop distance in
        price. A tighter stop does not reduce risk; it multiplies cost.
        """
        return self.gross_r - round_trip_cost_per_share / self.risk_per_share

    def cost_r(self, round_trip_cost_per_share: float) -> float:
        return round_trip_cost_per_share / self.risk_per_share


NO_TRADE_FLAT = "flat_opening_range"
NO_TRADE_ZERO_RANGE = "zero_range"
NO_TRADE_SUB_TICK = "stop_inside_one_tick"


def run_session(session: Session) -> Trade | str:
    """The published rule on one trading day. Returns a Trade or a reason."""
    opening = session.opening_range
    if opening.close > opening.open:
        direction = 1
    elif opening.close < opening.open:
        direction = -1
    else:
        return NO_TRADE_FLAT

    rest = session.bars[1:]
    if not rest:
        return NO_TRADE_FLAT
    entry = rest[0].open
    stop = opening.low if direction == 1 else opening.high
    risk = (entry - stop) * direction
    if 0.0 < risk < MIN_STOP_DISTANCE:
        return NO_TRADE_SUB_TICK
    if risk <= 0.0:
        # The entry has already passed the stop level at the open of the
        # second bar. The published rule offers no instruction; the trade
        # is unplaceable.
        return NO_TRADE_ZERO_RANGE
    target = entry + direction * TARGET_MULTIPLE * risk

    exit_price = rest[-1].close
    reason = "close"
    held = len(rest)
    for index, bar in enumerate(rest, start=1):
        hit_stop = bar.low <= stop if direction == 1 else bar.high >= stop
        hit_target = bar.high >= target if direction == 1 else bar.low <= target
        if hit_stop:
            exit_price, reason, held = stop, "stop", index
            break
        if hit_target:
            exit_price, reason, held = target, "target", index
            break

    return Trade(
        symbol=session.symbol,
        day=session.day,
        direction=direction,
        entry=entry,
        stop=stop,
        target=target,
        risk_per_share=risk,
        exit_price=exit_price,
        exit_reason=reason,
        bars_held=held,
        gross_r=(exit_price - entry) * direction / risk,
        range_pct=(opening.high - opening.low) / entry,
    )


def shares_for(equity: float, trade: Trade) -> int:
    """The paper's sizing: 1% of current capital, capped at 4x leverage."""
    by_risk = RISK_FRACTION * equity / trade.risk_per_share
    by_leverage = MAX_LEVERAGE * equity / trade.entry
    return math.floor(min(by_risk, by_leverage))


def leverage_capped(equity: float, trade: Trade) -> bool:
    """True when the 4x cap, not the 1% risk rule, sets the position size."""
    return (
        MAX_LEVERAGE * equity / trade.entry
        < RISK_FRACTION * equity / trade.risk_per_share
    )
