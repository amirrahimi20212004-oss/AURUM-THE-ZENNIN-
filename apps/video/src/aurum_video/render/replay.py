"""Historical market replay.

Three rules, each enforced in code rather than by convention:

1. **No candle before its time.** A candle becomes visible only once the
   replay clock has passed its *close*. A forming bar is never drawn,
   because drawing it would mean inventing the path inside it.
2. **No invented intrabar path.** A candle appears whole (it fades in);
   it never "grows" from open to close, which would assert an order of
   prices that OHLC does not record. An exit is placed on its bar, not at
   a moment inside it.
3. **Ambiguity is shown, not resolved.** A bar that touched both stop
   and target is flagged on screen; the experiment's own tie-break gives
   the outcome, and the flag says the data cannot.

`validate` checks a ledger against its candles before anything is drawn.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from ..contract import Candle, CandleSeries, DataOrigin, Trade
from .canvas import Canvas, ease_out, phase
from .theme import PALETTE

PRICE_TOLERANCE = 1e-9


@dataclass(frozen=True)
class ReplayClock:
    """Maps video seconds onto market time, linearly."""

    market_start: datetime
    market_end: datetime
    video_seconds: float

    def at(self, t: float) -> datetime:
        f = (
            0.0
            if t <= 0
            else 1.0 if t >= self.video_seconds else t / self.video_seconds
        )
        return self.market_start + (self.market_end - self.market_start) * f

    def video_time(self, ts: datetime) -> float:
        span = (self.market_end - self.market_start).total_seconds()
        return self.video_seconds * (ts - self.market_start).total_seconds() / span


def visible(series: CandleSeries, now: datetime) -> tuple[Candle, ...]:
    """Candles whose close is at or before `now`. The only accessor the
    drawing code uses, so lookahead cannot creep in through a shortcut."""
    return tuple(c for c in series.candles if c.closes_at <= now)


@dataclass(frozen=True)
class TradeView:
    trade: Trade
    entered: bool
    exited: bool


def trade_state(trade: Trade, bar: timedelta, now: datetime) -> TradeView:
    # Entry happens at the open of the entry bar, which is a known moment.
    # The exit happened somewhere inside its bar; we only know it once that
    # bar has closed.
    return TradeView(
        trade, entered=now >= trade.entry_ts, exited=now >= trade.exit_bar_ts + bar
    )


def touches(c: Candle, level: float) -> bool:
    return c.low - PRICE_TOLERANCE <= level <= c.high + PRICE_TOLERANCE


def _hit(c: Candle, level: float, direction: int, kind: str) -> bool:
    if kind == "stop":
        return (
            c.low <= level + PRICE_TOLERANCE
            if direction == 1
            else c.high >= level - PRICE_TOLERANCE
        )
    return (
        c.high >= level - PRICE_TOLERANCE
        if direction == 1
        else c.low <= level + PRICE_TOLERANCE
    )


def validate(series: CandleSeries, trades: tuple[Trade, ...]) -> list[str]:
    """Every way a ledger can disagree with its candles. Empty means none."""
    problems: list[str] = []
    by_ts = {c.ts: i for i, c in enumerate(series.candles)}
    for tr in trades:
        tag = f"{tr.symbol} {tr.entry_ts.isoformat()}"
        if tr.symbol != series.symbol:
            continue
        if tr.entry_ts not in by_ts:
            problems.append(f"{tag}: entry is not at a candle open")
            continue
        if tr.exit_bar_ts not in by_ts:
            problems.append(f"{tag}: exit bar not in series")
            continue
        i0, i1 = by_ts[tr.entry_ts], by_ts[tr.exit_bar_ts]
        if not touches(series.candles[i0], tr.entry_price):
            problems.append(f"{tag}: entry price outside its bar")
        exit_bar = series.candles[i1]
        if tr.exit_reason in ("stop", "target"):
            level = tr.stop if tr.exit_reason == "stop" else tr.target
            if level is None:
                problems.append(
                    f"{tag}: {tr.exit_reason} exit with no {tr.exit_reason} level"
                )
            elif not _hit(exit_bar, level, tr.direction, tr.exit_reason):
                problems.append(f"{tag}: exit bar never reached the {tr.exit_reason}")
        # Bars strictly between entry and exit must not have triggered an
        # exit the ledger did not record.
        for j in range(i0, i1):
            c = series.candles[j]
            for kind, level in (("stop", tr.stop), ("target", tr.target)):
                if level is not None and _hit(c, level, tr.direction, kind):
                    problems.append(
                        f"{tag}: {kind} reached at {c.ts.isoformat()} before the recorded exit"
                    )
        if tr.stop is not None and tr.target is not None:
            both = _hit(exit_bar, tr.stop, tr.direction, "stop") and _hit(
                exit_bar, tr.target, tr.direction, "target"
            )
            if both != tr.ambiguous:
                problems.append(
                    f"{tag}: ambiguity flag {tr.ambiguous} but bar says {both}"
                )
        if tr.stop is not None:
            risk = (tr.entry_price - tr.stop) * tr.direction
            if risk > 0:
                r = (tr.exit_price - tr.entry_price) * tr.direction / risk
                if abs(r - tr.r_multiple) > 1e-6:
                    problems.append(
                        f"{tag}: R {tr.r_multiple} disagrees with prices ({r:.6f})"
                    )
    return problems


# --- drawing -------------------------------------------------------------------------


@dataclass(frozen=True)
class Viewport:
    x0: float = 100
    x1: float = 830
    y0: float = 330
    y1: float = 1150
    window: int = 48  # candles on screen at once


def _price_range(cs: tuple[Candle, ...], extra: list[float]) -> tuple[float, float]:
    lo = min([c.low for c in cs] + extra)
    hi = max([c.high for c in cs] + extra)
    pad = (hi - lo) * 0.08 or abs(hi) * 0.001 or 1.0
    return lo - pad, hi + pad


def draw_replay(
    cv: Canvas,
    series: CandleSeries,
    trades: tuple[Trade, ...],
    clock: ReplayClock,
    t: float,
    vp: Viewport = Viewport(),  # noqa: B008 - immutable
) -> None:
    now = clock.at(t)
    shown = visible(series, now)
    if not shown:
        cv.text(
            (vp.x0 + vp.x1) / 2,
            (vp.y0 + vp.y1) / 2,
            "waiting for the first bar to close",
            "medium",
            36,
            PALETTE.muted,
            anchor="mm",
        )
        return
    window = shown[-max(12, min(vp.window, len(series.candles))) :]
    bar = series.candles[0].duration
    views = [trade_state(tr, bar, now) for tr in trades if tr.symbol == series.symbol]
    live = [v for v in views if v.entered and window[0].ts <= v.trade.exit_bar_ts]
    levels = [
        lv for v in live for lv in (v.trade.stop, v.trade.entry_price) if lv is not None
    ]
    # Smooth the camera: average the range over the last few bars so a new
    # extreme eases the scale rather than snapping it.
    ranges = [
        _price_range(
            window[max(0, len(window) - k - 12) : len(window) - k] or window, levels
        )
        for k in range(6)
    ]
    lo = sum(r[0] for r in ranges) / len(ranges)
    hi = sum(r[1] for r in ranges) / len(ranges)
    lo, hi = min(lo, *(c.low for c in window[-3:])), max(
        hi, *(c.high for c in window[-3:])
    )

    # slots follow the session's length (its shape, not its prices), capped
    slots = max(12, min(vp.window, len(series.candles)))
    slot = (vp.x1 - vp.x0) / slots

    def px(i: int) -> float:
        return vp.x0 + (i + 0.5) * slot

    def py(p: float) -> float:
        return vp.y1 - (p - lo) / (hi - lo) * (vp.y1 - vp.y0)

    # price gridlines with labels
    for k in range(5):
        p = lo + (hi - lo) * k / 4
        y = py(p)
        cv.line([(vp.x0, y), (vp.x1, y)], PALETTE.grid, 1.0, 2)
        cv.text(
            vp.x1 + 8,
            y,
            f"{p:,.2f}",
            "mono_medium",
            22,
            PALETTE.faint,
            anchor="lm",
            region="content",
        )

    index = {c.ts: i for i, c in enumerate(window)}
    for i, c in enumerate(window):
        # fade in over the first part of the bar *after* its close
        age = (now - c.closes_at).total_seconds() / max(bar.total_seconds(), 1)
        a = 0.25 + 0.75 * ease_out(phase(age, 0, 0.6))
        up = c.close >= c.open
        colour = PALETTE.green if up else PALETTE.red
        x = px(i)
        cv.line([(x, py(c.high)), (x, py(c.low))], colour, a * 0.9, 3)
        top, bottom = py(max(c.open, c.close)), py(min(c.open, c.close))
        if bottom - top < 2:
            bottom = top + 2
        cv.rect(x - slot * 0.34, top, x + slot * 0.34, bottom, colour, a, r=2)

    for v in live:
        tr = v.trade
        if tr.entry_ts not in index and tr.entry_ts > window[-1].ts:
            continue
        xi = px(index.get(tr.entry_ts, 0)) - slot / 2
        xe = (
            px(index[tr.exit_bar_ts]) + slot / 2
            if v.exited and tr.exit_bar_ts in index
            else px(len(window) - 1) + slot / 2
        )
        ent = py(tr.entry_price)
        if tr.stop is not None:
            cv.dashed(xi, py(tr.stop), xe, PALETTE.red, 0.9, 3)
            cv.text(
                xi + 6, py(tr.stop) + 6, "STOP", "bold", 22, PALETTE.red, anchor="lt"
            )
        if tr.target is not None and lo <= tr.target <= hi:
            cv.dashed(xi, py(tr.target), xe, PALETTE.green, 0.9, 3)
            cv.text(
                xi + 6,
                py(tr.target) - 6,
                "TARGET",
                "bold",
                22,
                PALETTE.green,
                anchor="lb",
            )
        cv.line([(xi, ent), (xe, ent)], PALETTE.gold, 0.8, 2)
        cv.circle(xi, ent, 9, PALETTE.gold)
        cv.text(xi + 14, ent - 10, "ENTRY", "bold", 22, PALETTE.gold, anchor="lb")
        if v.exited and tr.exit_bar_ts in index:
            xb = px(index[tr.exit_bar_ts])
            good = tr.r_multiple > 0
            colour = PALETTE.green if good else PALETTE.red
            # a band over the whole exit bar: the exit happened in here,
            # at a moment OHLC does not record
            cv.rect(xb - slot / 2, vp.y0, xb + slot / 2, vp.y1, colour, 0.12)
            cv.ring(xb, py(tr.exit_price), 12, colour, 1.0, 4)
            label = f"{tr.r_multiple:+.2f}R  {tr.exit_reason.upper()}"
            half = cv.measure(label, "mono", 28)[0] / 2 + 6
            cv.text(
                max(vp.x0 + half, min(xb, vp.x1 - half)),
                py(tr.exit_price) - 22,
                label,
                "mono",
                28,
                colour,
                anchor="mb",
            )
            if tr.ambiguous:
                cv.outline(
                    xb - slot / 2 - 4,
                    vp.y0,
                    xb + slot / 2 + 4,
                    vp.y1,
                    PALETTE.amber,
                    1.0,
                    3,
                )
                cv.text(
                    (vp.x0 + vp.x1) / 2,
                    vp.y0 - 18,
                    "STOP AND TARGET IN ONE BAR: ORDER UNKNOWN",
                    "bold",
                    24,
                    PALETTE.amber,
                    anchor="mb",
                )

    cv.text(
        vp.x0,
        vp.y1 + 34,
        f"{series.symbol} · {series.timeframe} · bar closes shown, never a forming bar",
        "medium",
        24,
        PALETTE.muted,
    )
    cv.text(
        vp.x0,
        vp.y1 + 66,
        now.strftime("%Y-%m-%d %H:%M UTC"),
        "mono_medium",
        26,
        PALETTE.text,
    )
    if series.origin is DataOrigin.TEST_FIXTURE:
        cv.text(
            (vp.x0 + vp.x1) / 2,
            (vp.y0 + vp.y1) / 2,
            "SYNTHETIC TEST FIXTURE",
            "display",
            50,
            PALETTE.amber,
            0.5,
            anchor="mm",
        )
        cv.text(
            (vp.x0 + vp.x1) / 2,
            (vp.y0 + vp.y1) / 2 + 60,
            "NOT MARKET DATA",
            "display",
            40,
            PALETTE.amber,
            0.5,
            anchor="mm",
        )
