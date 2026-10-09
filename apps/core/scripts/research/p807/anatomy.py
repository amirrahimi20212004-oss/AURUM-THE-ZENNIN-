"""P807 — the anatomy of a session, both sides at once.

The wide and narrow sides of a trade are taken on the *same session*. That
one fact does most of the methodological work here: every session-level
state a hypothesis might name — volatility, trend, regime, order flow, the
auction's shape — is identical for both sides by construction, and cannot
explain a difference between them.

Only three things differ within a session: the direction, the stop
distance and the target distance. And all three follow from a single
number, which this module makes explicit.

    loc = (entry - range low) / (range high - range low)

The opening range is [L, H] and the entry is the open of the second bar.
A long risks entry-to-L, a short risks H-to-entry, and the two sum to the
range width exactly. So `loc` *is* the stop asymmetry: the long's stop is
`loc` of the range away, the short's is `1 - loc`, and the wider side is
long whenever loc exceeds one half. Nothing else is involved.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p806"))

from data import Session
from forced import LONG, SHORT, run_forced, signal_direction
from rules import Trade

# Every variable the brief asks for, with what it is and when it is known.
# "PRIOR" uses only sessions before today. "OPEN" is known at 09:35, when
# the trade is placed. "SESSION" is only known afterwards and is used to
# explain, never to select.
VARIABLES: dict[str, tuple[str, str]] = {
    "opening_range_pct": ("OPEN", "opening range width over the entry price"),
    "loc": ("OPEN", "entry's position inside the opening range, 0 to 1"),
    "stop_asymmetry": ("OPEN", "|loc - 0.5| x 2, zero when the stops are equal"),
    "wide_stop_pct": ("OPEN", "the wider side's stop, over the entry price"),
    "narrow_stop_pct": ("OPEN", "the narrower side's stop, over the entry price"),
    "gap_pct": ("OPEN", "today's open against the prior close"),
    "overnight_return": ("OPEN", "the same gap, the brief's name for it"),
    "overnight_vol_20": ("PRIOR", "20-session standard deviation of overnight gaps"),
    "prior_day_return": ("PRIOR", "prior session open to close"),
    "prior_day_trend": ("PRIOR", "prior close against the 20-session mean"),
    "prior_day_imbalance": (
        "PRIOR",
        "prior close's position in the prior range, -1 to 1",
    ),
    "prior_range_expansion": ("PRIOR", "prior range over the 20-session median range"),
    "prior_directional_efficiency": (
        "PRIOR",
        "prior net move over prior total bar travel",
    ),
    "atr14_pct": ("PRIOR", "14-session ATR over price"),
    "realized_vol_20": ("PRIOR", "20-session close-to-close volatility, annualised"),
    "trend_persistence": (
        "PRIOR",
        "consecutive sessions the 20-session mean has risen",
    ),
    "autocorr_60": ("PRIOR", "lag-1 autocorrelation of daily returns, 60 sessions"),
    "volume_open_vs_median": ("OPEN", "opening bar volume over its 20-session median"),
    "volume_imbalance": (
        "OPEN",
        "opening bar volume signed by the bar's own direction",
    ),
    "range_location_weekly": (
        "PRIOR",
        "prior close's position in the trailing 5-session range",
    ),
    "range_location_monthly": (
        "PRIOR",
        "prior close's position in the trailing 21-session range",
    ),
    "session_vol": ("SESSION", "standard deviation of this session's bar-to-bar moves"),
    "session_range_pct": ("SESSION", "this session's high-low range over the entry"),
}


@dataclass(frozen=True, slots=True)
class Anatomy:
    """One session, with both sides of the trade and the state around it."""

    day: str
    wide: Trade
    narrow: Trade
    wide_is_long: bool
    rule_direction: int
    rule_took_the_wider_stop: bool
    variables: dict[str, float]

    @property
    def rule(self) -> Trade:
        return self.wide if self.rule_took_the_wider_stop else self.narrow


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def _stdev(values: list[float]) -> float:
    if len(values) < 2:
        return float("nan")
    m = _mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def _position(value: float, low: float, high: float) -> float:
    span = high - low
    return (value - low) / span if span > 0 else 0.5


def build(built: list[Session]) -> list[Anatomy]:
    """Both sides of every session that can carry both, with its context."""
    close = [s.bars[-1].close for s in built]
    high = [max(b.high for b in s.bars) for s in built]
    low = [min(b.low for b in s.bars) for s in built]
    sopen = [s.bars[0].open for s in built]
    ovol = [s.bars[0].volume for s in built]
    tr = [float("nan")] + [
        max(
            high[i] - low[i],
            abs(high[i] - close[i - 1]),
            abs(low[i] - close[i - 1]),
        )
        for i in range(1, len(built))
    ]
    rets = [float("nan")] + [
        close[i] / close[i - 1] - 1.0 for i in range(1, len(built))
    ]
    gaps = [float("nan")] + [
        sopen[i] / close[i - 1] - 1.0 for i in range(1, len(built))
    ]

    out: list[Anatomy] = []
    for i, session in enumerate(built):
        if i < 252:
            continue
        direction = signal_direction(session)
        if direction == 0:
            continue
        long_trade = run_forced(session, LONG)
        short_trade = run_forced(session, SHORT)
        if isinstance(long_trade, str) or isinstance(short_trade, str):
            continue

        opening = session.bars[0]
        entry = long_trade.entry
        span = opening.high - opening.low
        if span <= 0:
            continue
        loc = _position(entry, opening.low, opening.high)
        wide_is_long = long_trade.risk_per_share > short_trade.risk_per_share
        wide = long_trade if wide_is_long else short_trade
        narrow = short_trade if wide_is_long else long_trade

        v: dict[str, float] = {}
        v["opening_range_pct"] = span / entry
        v["loc"] = loc
        v["stop_asymmetry"] = abs(loc - 0.5) * 2.0
        v["wide_stop_pct"] = wide.risk_per_share / entry
        v["narrow_stop_pct"] = narrow.risk_per_share / entry
        v["gap_pct"] = gaps[i]
        v["overnight_return"] = gaps[i]
        v["overnight_vol_20"] = _stdev(gaps[i - 20 : i])
        v["prior_day_return"] = close[i - 1] / sopen[i - 1] - 1.0
        v["prior_day_trend"] = close[i - 1] / _mean(close[i - 21 : i - 1]) - 1.0
        v["prior_day_imbalance"] = (
            _position(close[i - 1], low[i - 1], high[i - 1]) - 0.5
        ) * 2.0
        prior_ranges = sorted(high[j] - low[j] for j in range(i - 21, i - 1))
        med = prior_ranges[len(prior_ranges) // 2]
        v["prior_range_expansion"] = (
            (high[i - 1] - low[i - 1]) / med if med > 0 else 1.0
        )
        travel = sum(abs(b.close - b.open) for b in built[i - 1].bars)
        v["prior_directional_efficiency"] = (
            abs(close[i - 1] - sopen[i - 1]) / travel if travel > 0 else 0.0
        )
        v["atr14_pct"] = _mean(tr[i - 14 : i]) / close[i - 1]
        v["realized_vol_20"] = _stdev(rets[i - 20 : i]) * math.sqrt(252.0)
        run = 0
        for j in range(i - 1, max(251, i - 60), -1):
            if _mean(close[j - 20 : j]) <= _mean(close[j - 21 : j - 1]):
                break
            run += 1
        v["trend_persistence"] = float(run)
        r60 = rets[i - 60 : i]
        m60 = _mean(r60)
        num = sum((r60[k] - m60) * (r60[k + 1] - m60) for k in range(len(r60) - 1))
        den = sum((x - m60) ** 2 for x in r60)
        v["autocorr_60"] = num / den if den > 0 else 0.0
        vols = sorted(ovol[i - 20 : i])
        median_vol = vols[len(vols) // 2]
        v["volume_open_vs_median"] = ovol[i] / median_vol if median_vol > 0 else 1.0
        v["volume_imbalance"] = v["volume_open_vs_median"] * (
            1.0 if opening.close >= opening.open else -1.0
        )
        v["range_location_weekly"] = _position(
            close[i - 1], min(low[i - 5 : i]), max(high[i - 5 : i])
        )
        v["range_location_monthly"] = _position(
            close[i - 1], min(low[i - 21 : i]), max(high[i - 21 : i])
        )
        steps = [
            session.bars[k].close - session.bars[k - 1].close
            for k in range(1, len(session.bars))
        ]
        v["session_vol"] = _stdev(steps) / entry
        v["session_range_pct"] = (high[i] - low[i]) / entry

        out.append(
            Anatomy(
                day=session.day,
                wide=wide,
                narrow=narrow,
                wide_is_long=wide_is_long,
                rule_direction=direction,
                rule_took_the_wider_stop=(direction == LONG) == wide_is_long,
                variables=v,
            )
        )
    return out


def era(day: str) -> str:
    year = date.fromisoformat(day).year
    return f"{year}"
