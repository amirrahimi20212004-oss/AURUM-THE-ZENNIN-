"""P805 — every measurable condition around each ORB trade.

This module describes. It does not select, filter or optimise. Its only
job is to attach, to each of the 4,574 QQQ trades P804 measured, the
market conditions that surrounded it.

Two kinds of feature, kept strictly apart and labelled as such:

  PRE    knowable at 09:35, the moment the trade is placed. Built from
         sessions strictly before today, plus today's opening range,
         which has closed by then.
  INTRA  what happened after the entry. Descriptive only. An INTRA
         feature can explain a trade; it can never have selected it.

Mixing the two is how a description turns into an accidental filter, so
every feature carries its own label and the comparison reports them in
separate tables.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import Session
from rules import Trade

PRE = "PRE"
INTRA = "INTRA"

# Feature name -> (label, one-line description). The comparison reads
# this registry so nothing can be measured without being declared.
REGISTRY: dict[str, tuple[str, str]] = {
    # --- market structure, knowable at 09:35 ---
    "or_pct": (PRE, "opening range width as a fraction of the entry price"),
    "stop_pct": (PRE, "entry-to-stop distance as a fraction of the entry price"),
    "or_vs_median20": (PRE, "opening range against its own trailing 20-session median"),
    "or_vs_median250": (PRE, "opening range against its trailing 250-session median"),
    "or_pctile_250": (PRE, "percentile of the opening range in its trailing 250"),
    "atr14_pct": (PRE, "14-session ATR as a fraction of price, prior session"),
    "atr_pctile_250": (PRE, "percentile of that ATR in its trailing 250"),
    "rvol20": (PRE, "20-session close-to-close realised volatility, annualised"),
    "rvol_pctile_250": (PRE, "percentile of that volatility in its trailing 250"),
    "rvol5_over_rvol20": (
        PRE,
        "5-session over 20-session volatility, a vol-expansion ratio",
    ),
    "trend_200": (PRE, "prior close against its 200-session mean, as a fraction"),
    "trend_50": (PRE, "prior close against its 50-session mean, as a fraction"),
    "slope_20": (PRE, "20-session price slope, normalised by price"),
    "trend_duration": (
        PRE,
        "consecutive sessions on the same side of the 50-session mean",
    ),
    "efficiency_ratio_20": (
        PRE,
        "Kaufman efficiency: net move over total travel, 20 sessions",
    ),
    "autocorr_60": (PRE, "lag-1 autocorrelation of daily returns over 60 sessions"),
    "gap_pct": (PRE, "today's open against the prior close"),
    "gap_abs_pct": (PRE, "the same gap, unsigned"),
    "prior_day_return": (PRE, "prior session's open-to-close return"),
    "prior_day_range_pct": (
        PRE,
        "prior session's high-low range as a fraction of price",
    ),
    "prior_day_close_position": (
        PRE,
        "where the prior close sat inside the prior range, 0 to 1",
    ),
    "prior_2day_return": (PRE, "two-session return into today"),
    "week_to_date_return": (
        PRE,
        "return from the week's first session to the prior close",
    ),
    "dist_from_252d_high": (PRE, "drawdown from the trailing 252-session high"),
    "bb_width_pctile": (
        PRE,
        "percentile of 20-session Bollinger width, a compression gauge",
    ),
    "narrowest_of_7": (
        PRE,
        "1 if the opening range is the narrowest of the last seven",
    ),
    "or_volume_vs_median20": (
        PRE,
        "opening-bar volume against its trailing 20-session median",
    ),
    # --- what happened once the trade was on ---
    "mfe_r_in_trade": (
        INTRA,
        "maximum favourable excursion while the trade was open, in R",
    ),
    "mae_r_in_trade": (
        INTRA,
        "maximum adverse excursion while the trade was open, in R",
    ),
    "mfe_r_session": (INTRA, "favourable travel over the whole session, in R"),
    "mae_r_session": (INTRA, "adverse travel over the whole session, in R"),
    "bars_held": (INTRA, "five-minute bars from entry to exit"),
    "exit_hour": (INTRA, "Eastern hour in which the trade closed"),
    "day_range_r": (INTRA, "the session's whole high-low range, in R"),
    "day_range_pct": (INTRA, "the session's whole range as a fraction of price"),
    "expansion_ratio": (INTRA, "session range divided by the opening range"),
    "momentum_persistence": (INTRA, "share of held bars that closed the trade's way"),
    "breakout_distance_r": (
        INTRA,
        "how far past the opening-range extreme the session went, in R",
    ),
    "close_to_close_return": (INTRA, "the session's own open-to-close return"),
}

TEMPORAL = ("year", "month", "quarter", "day_of_week", "week_of_month")


@dataclass(frozen=True, slots=True)
class Observation:
    """One trade, with everything measured around it."""

    day: str
    direction: int
    gross_r: float
    exit_reason: str
    features: dict[str, float]
    temporal: dict[str, int]
    regimes: dict[str, str]


def _pctile(value: float, window: list[float]) -> float:
    if not window:
        return float("nan")
    below = sum(1 for v in window if v < value)
    return below / len(window)


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def _stdev(values: list[float]) -> float:
    if len(values) < 2:
        return float("nan")
    m = _mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def _week_of_month(d: date) -> int:
    return min(5, (d.day - 1) // 7 + 1)


def build(built: list[Session], trades: list[Trade]) -> list[Observation]:
    """Attach conditions to trades. Session i sees only sessions < i."""
    days = [s.day for s in built]
    at = {d: i for i, d in enumerate(days)}
    close = [s.bars[-1].close for s in built]
    high = [max(b.high for b in s.bars) for s in built]
    low = [min(b.low for b in s.bars) for s in built]
    sopen = [s.bars[0].open for s in built]
    orange = [s.bars[0].high - s.bars[0].low for s in built]
    ovol = [s.bars[0].volume for s in built]

    # True range needs the prior close, so index 0 has none.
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

    out: list[Observation] = []
    for trade in trades:
        i = at[trade.day]
        if i < 252:  # no full trailing year yet; nothing to compare against
            continue
        session = built[i]
        d = date.fromisoformat(trade.day)
        risk = trade.risk_per_share
        entry = trade.entry
        f: dict[str, float] = {}

        # ---- opening range and its own history ----
        or_hist20 = sorted(orange[i - 20 : i])
        or_hist250 = orange[i - 250 : i]
        f["or_pct"] = orange[i] / entry
        f["stop_pct"] = risk / entry
        f["or_vs_median20"] = orange[i] / or_hist20[len(or_hist20) // 2]
        srt250 = sorted(or_hist250)
        f["or_vs_median250"] = orange[i] / srt250[len(srt250) // 2]
        f["or_pctile_250"] = _pctile(orange[i], or_hist250)
        f["narrowest_of_7"] = 1.0 if orange[i] < min(orange[i - 7 : i]) else 0.0
        vol20 = sorted(ovol[i - 20 : i])
        med_vol = vol20[len(vol20) // 2]
        f["or_volume_vs_median20"] = ovol[i] / med_vol if med_vol > 0 else float("nan")

        # ---- volatility ----
        atr = _mean(tr[i - 14 : i])
        f["atr14_pct"] = atr / close[i - 1]
        atr_hist = [_mean(tr[j - 14 : j]) / close[j - 1] for j in range(i - 250, i)]
        f["atr_pctile_250"] = _pctile(f["atr14_pct"], atr_hist)
        r20 = rets[i - 20 : i]
        f["rvol20"] = _stdev(r20) * math.sqrt(252.0)
        rvol_hist = [
            _stdev(rets[j - 20 : j]) * math.sqrt(252.0) for j in range(i - 250, i)
        ]
        f["rvol_pctile_250"] = _pctile(f["rvol20"], rvol_hist)
        r5 = rets[i - 5 : i]
        s5, s20 = _stdev(r5), _stdev(r20)
        f["rvol5_over_rvol20"] = s5 / s20 if s20 > 0 else float("nan")
        m20, sd20 = _mean(close[i - 20 : i]), _stdev(close[i - 20 : i])
        bbw = (4.0 * sd20) / m20 if m20 > 0 else float("nan")
        bb_hist = [
            (4.0 * _stdev(close[j - 20 : j])) / _mean(close[j - 20 : j])
            for j in range(i - 250, i)
        ]
        f["bb_width_pctile"] = _pctile(bbw, bb_hist)

        # ---- trend ----
        sma200 = _mean(close[i - 200 : i])
        sma50 = _mean(close[i - 50 : i])
        f["trend_200"] = close[i - 1] / sma200 - 1.0
        f["trend_50"] = close[i - 1] / sma50 - 1.0
        f["slope_20"] = (close[i - 1] - close[i - 21]) / close[i - 21] / 20.0
        above = close[i - 1] > sma50
        run = 0
        for j in range(i - 1, max(251, i - 260), -1):
            if (close[j] > _mean(close[j - 50 : j])) != above:
                break
            run += 1
        f["trend_duration"] = float(run)
        travel = sum(abs(close[j] - close[j - 1]) for j in range(i - 20, i))
        f["efficiency_ratio_20"] = (
            abs(close[i - 1] - close[i - 21]) / travel if travel > 0 else float("nan")
        )
        r60 = rets[i - 60 : i]
        mr = _mean(r60)
        num = sum((r60[k] - mr) * (r60[k + 1] - mr) for k in range(len(r60) - 1))
        den = sum((x - mr) ** 2 for x in r60)
        f["autocorr_60"] = num / den if den > 0 else float("nan")

        # ---- gaps and recent structure ----
        f["gap_pct"] = sopen[i] / close[i - 1] - 1.0
        f["gap_abs_pct"] = abs(f["gap_pct"])
        f["prior_day_return"] = close[i - 1] / sopen[i - 1] - 1.0
        f["prior_day_range_pct"] = (high[i - 1] - low[i - 1]) / close[i - 1]
        span = high[i - 1] - low[i - 1]
        f["prior_day_close_position"] = (
            (close[i - 1] - low[i - 1]) / span if span > 0 else 0.5
        )
        f["prior_2day_return"] = close[i - 1] / close[i - 3] - 1.0
        wk_start = i - 1
        while wk_start > 252 and date.fromisoformat(days[wk_start]).weekday() != 0:
            wk_start -= 1
        f["week_to_date_return"] = close[i - 1] / close[wk_start] - 1.0
        f["dist_from_252d_high"] = close[i - 1] / max(high[i - 252 : i]) - 1.0

        # ---- what then happened ----
        rest = session.bars[1:]
        held = rest[: trade.bars_held]
        # Two different questions, kept apart. What the trade itself lived
        # through is bounded by its own exits and is near-definitional for
        # a target hit; what the session did is not.
        f["mfe_r_in_trade"] = (
            max(
                (b.high - entry) if trade.direction == 1 else (entry - b.low)
                for b in held
            )
            / risk
        )
        f["mae_r_in_trade"] = (
            min(
                (b.low - entry) if trade.direction == 1 else (entry - b.high)
                for b in held
            )
            / risk
        )
        f["mfe_r_session"] = (
            max(
                (b.high - entry) if trade.direction == 1 else (entry - b.low)
                for b in rest
            )
            / risk
        )
        f["mae_r_session"] = (
            min(
                (b.low - entry) if trade.direction == 1 else (entry - b.high)
                for b in rest
            )
            / risk
        )
        f["bars_held"] = float(trade.bars_held)
        f["exit_hour"] = float(rest[trade.bars_held - 1].eastern.hour)
        f["day_range_r"] = (high[i] - low[i]) / risk
        f["day_range_pct"] = (high[i] - low[i]) / entry
        f["expansion_ratio"] = (high[i] - low[i]) / orange[i]
        same = sum(1 for b in held if (b.close - b.open) * trade.direction > 0)
        f["momentum_persistence"] = same / len(held) if held else float("nan")
        extreme = (
            max(b.high for b in rest) - session.bars[0].high
            if trade.direction == 1
            else session.bars[0].low - min(b.low for b in rest)
        )
        f["breakout_distance_r"] = extreme / risk
        f["close_to_close_return"] = close[i] / sopen[i] - 1.0

        temporal = {
            "year": d.year,
            "month": d.month,
            "quarter": (d.month - 1) // 3 + 1,
            "day_of_week": d.weekday(),
            "week_of_month": _week_of_month(d),
        }
        regimes = {
            "trend": (
                "bull"
                if f["trend_200"] > 0.03
                else ("bear" if f["trend_200"] < -0.03 else "sideways")
            ),
            "volatility": (
                "high"
                if f["rvol_pctile_250"] >= 0.8
                else ("low" if f["rvol_pctile_250"] <= 0.2 else "middle")
            ),
            "crisis": "crisis" if f["dist_from_252d_high"] < -0.10 else "calm",
            "behaviour": (
                "trending" if f["efficiency_ratio_20"] >= 0.30 else "mean_reverting"
            ),
            "compression": (
                "compressed"
                if f["or_pctile_250"] <= 0.25
                else ("expanded" if f["or_pctile_250"] >= 0.75 else "normal")
            ),
        }
        out.append(
            Observation(
                day=trade.day,
                direction=trade.direction,
                gross_r=trade.gross_r,
                exit_reason=trade.exit_reason,
                features=f,
                temporal=temporal,
                regimes=regimes,
            )
        )
    return out
