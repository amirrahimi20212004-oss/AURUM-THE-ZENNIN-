"""P818 — one pass down the tape that produces every feature at once.

Phases 4 to 8 all need the same rolling history: prior returns, prior
ranges, prior volumes, last week's extremes. Computing that history
once and handing it to each phase is the difference between a feature
layer that takes minutes and one that takes hours, and — more
importantly — it means every phase agrees about what "yesterday" was.

**Causality is enforced structurally, not by inspection.** The rolling
state is updated *after* the session's features are emitted, never
before. A feature therefore cannot see its own session's outcome even
if a phase module asks for it, because at the moment the module runs,
the state object does not contain today. That is a weaker guarantee
than reading every function and a much more reliable one: P812's
leakage survived several readings and would not have survived this
ordering.
"""

from __future__ import annotations

from datetime import date
from math import log

import events
import liquidity
import micro
import overnight
import volatility
from engine import _or_stats, true_range

WINDOW = 20             # the rolling comparison window, in sessions
REF_OR_BARS = 6         # 30 minutes at five-minute bars, P815's reference


class Rolling:
    """History as of the start of a session. Updated only after it emits."""

    def __init__(self):
        self.trs: list[float] = []
        self.returns: list[float] = []
        self.or_vols: list[float] = []
        self.or_ranges: list[float] = []
        self.first_vols: list[float] = []
        self.ohlc: list[tuple[float, float, float, float]] = []
        self.day_vols: list[float] = []
        self.rolling_rv5: list[float] = []
        self.prev_high: float | None = None
        self.prev_low: float | None = None
        self.week: tuple[int, int] | None = None
        self.week_hi: float | None = None
        self.week_lo: float | None = None
        self.last_week: tuple[float, float] | None = None
        self.month: str | None = None
        self.month_hi: float | None = None
        self.month_lo: float | None = None
        self.last_month: tuple[float, float] | None = None
        self.gaps: list[tuple[float, int]] = []

    def snapshot(self, s) -> dict:
        n = len(self.trs)
        atr14 = sum(self.trs[-14:]) / min(14, n) if n else None
        h = {
            "atr14": atr14,
            "returns": self.returns,
            "rolling_rv5": self.rolling_rv5,
            "prev_high": self.prev_high,
            "prev_low": self.prev_low,
            "prev_session_volume": self.day_vols[-1] if self.day_vols else None,
        }
        if self.last_week:
            h["week_high"], h["week_low"] = self.last_week
        if self.last_month:
            h["month_high"], h["month_low"] = self.last_month
        if len(self.or_vols) >= 5:
            w = sorted(self.or_vols[-WINDOW:])
            h["median_or_volume"] = w[len(w) // 2]
        if len(self.or_ranges) >= 5:
            w = sorted(self.or_ranges[-WINDOW:])
            h["median_or_range"] = w[len(w) // 2]
        if self.first_vols:
            w = self.first_vols[-WINDOW:]
            h["mean_first_bar_volume"] = sum(w) / len(w)
        if len(self.ohlc) >= WINDOW:
            w = self.ohlc[-WINDOW:]
            h["parkinson20"] = volatility.parkinson([x[1] for x in w],
                                                    [x[2] for x in w])
            h["gk20"] = volatility.garman_klass(*zip(*w, strict=True))
        # The gap-fill prior: among prior sessions with a same-signed
        # gap of similar size, how often the previous close was traded
        # back to inside the opening range.
        if self.gaps:
            g = (s.o[0] - s.prev_close) / s.prev_close if s.prev_close else None
            if g is not None:
                lo_, hi_ = 0.5 * abs(g), 2.0 * abs(g)
                like = [f for gg, f in self.gaps
                        if gg * g > 0 and lo_ <= abs(gg) <= hi_]
                if len(like) >= 10:
                    h["gap_fill_prior"] = sum(like) / len(like)
        return h

    def update(self, s, nb: int, feats: dict):
        hi, lo = max(s.h), min(s.l)
        c = s.c[-1]
        self.trs.append(true_range(s, s.prev_close))
        if s.prev_close and s.prev_close > 0 and c > 0:
            self.returns.append(log(c / s.prev_close))
        if len(self.returns) >= 5:
            self.rolling_rv5.append(volatility.realized(self.returns[-5:])
                                    or 0.0)
        or_hi, or_lo, _v, _a = _or_stats(s, nb)
        self.or_ranges.append(or_hi - or_lo)
        self.or_vols.append(sum(s.v[i] for i in range(nb)))
        self.first_vols.append(s.v[0])
        self.ohlc.append((s.o[0], hi, lo, c))
        self.day_vols.append(sum(s.v))
        self.prev_high, self.prev_low = hi, lo

        y, m, d = int(s.day[:4]), int(s.day[5:7]), int(s.day[8:10])
        iso = date(y, m, d).isocalendar()
        wk = (iso[0], iso[1])
        if self.week is None:
            self.week, self.week_hi, self.week_lo = wk, hi, lo
        elif wk != self.week:
            self.last_week = (self.week_hi, self.week_lo)
            self.week, self.week_hi, self.week_lo = wk, hi, lo
        else:
            self.week_hi = max(self.week_hi, hi)
            self.week_lo = min(self.week_lo, lo)
        mo = s.day[:7]
        if self.month is None:
            self.month, self.month_hi, self.month_lo = mo, hi, lo
        elif mo != self.month:
            self.last_month = (self.month_hi, self.month_lo)
            self.month, self.month_hi, self.month_lo = mo, hi, lo
        else:
            self.month_hi = max(self.month_hi, hi)
            self.month_lo = min(self.month_lo, lo)

        g = feats.get("on_gap")
        if g is not None:
            self.gaps.append((g, feats.get("on_gap_filled_in_or") or 0))
            if len(self.gaps) > 500:
                del self.gaps[:100]


def features(sessions, *, nb: int = REF_OR_BARS) -> list[dict]:
    """Every Phase 4-8 feature for every session, in date order."""
    cal = events.panel_derived([s.day for s in sessions])
    roll = Rolling()
    out = []
    for s in sessions:
        hist = roll.snapshot(s)
        f: dict[str, object] = {"_symbol": s.symbol, "_day": s.day}
        f.update(micro.features(s, nb, hist))
        f.update(overnight.features(s, nb, hist))
        f.update(liquidity.features(s, nb, hist))
        f.update(volatility.features(s, nb, hist))
        f.update(events.deterministic(s.day))
        f.update(cal[s.day])
        out.append(f)
        roll.update(s, nb, f)
    return out


ALL_NAMES = (micro.NAMES + overnight.NAMES + liquidity.NAMES
             + volatility.NAMES + events.NAMES)
