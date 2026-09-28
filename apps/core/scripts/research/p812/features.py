"""P812 features — the state of the world at 09:35, and nothing later.

Every value in this module is computed from information that exists at
the moment the rule takes its entry. There are exactly two sources:

  * the sessions strictly before today, for every instrument; and
  * today's opening range bar, 09:30-09:35, which has closed.

Today's daily bar is never read for today's features. That is the whole
discipline, and it is enforced structurally: `series` builds each
instrument's history as a forward walk in which day i can only see the
accumulators as they stood after day i-1, plus the opening bar handed to
it separately.

One substitution is forced and is named rather than hidden. The vendor
serves no volatility index - VIX, VIXY and VXX all return 404 - so the
brief's implied-volatility block is answered with realised analogues:
trailing realised volatility and its percentile in place of the VIX
level and its percentile, the ratio of five-day to twenty-day realised
volatility in place of the VIX trend, and the cross-sectional width of
this morning's opening ranges in place of an implied reading of today.
Realised volatility is backward-looking and carries no risk premium, so
these are weaker instruments than VIX would be; the ratio of realised to
implied volatility cannot be formed at all.
"""

from __future__ import annotations

import bisect
import math
from collections import deque
from datetime import date

# Windows, fixed before any result was seen. Each is the conventional
# choice for its quantity rather than a selected one: 14 for ATR, 20 and
# 50 and 200 for moving averages, 21 for a month, 252 for a year.
ATR_N = 14
SHORT_N = 5
MED_N = 20
LONG_N = 50
VLONG_N = 200
MONTH_N = 21
YEAR_N = 252
WARMUP = 260  # no trade is scored until a full year of history exists


class Window:
    """A trailing window that answers rank, mean, sd, max and min.

    The sorted mirror is maintained incrementally so that a percentile
    costs a bisect rather than a sort. `rank` is always asked before
    `push`, so a value is never ranked against itself.
    """

    __slots__ = ("n", "q", "s", "sq", "total")

    def __init__(self, n: int):
        self.n = n
        self.q: deque[float] = deque()
        self.s: list[float] = []
        self.total = 0.0
        self.sq = 0.0

    def push(self, x: float) -> None:
        if not math.isfinite(x):
            return
        self.q.append(x)
        bisect.insort(self.s, x)
        self.total += x
        self.sq += x * x
        if len(self.q) > self.n:
            old = self.q.popleft()
            del self.s[bisect.bisect_left(self.s, old)]
            self.total -= old
            self.sq -= old * old

    def __len__(self) -> int:
        return len(self.q)

    def rank(self, x: float) -> float:
        """Share of the window strictly below x, in [0, 1]."""
        if not self.s or not math.isfinite(x):
            return float("nan")
        return bisect.bisect_left(self.s, x) / len(self.s)

    def mean(self) -> float:
        return self.total / len(self.q) if self.q else float("nan")

    def sd(self) -> float:
        n = len(self.q)
        if n < 2:
            return float("nan")
        var = (self.sq - self.total * self.total / n) / (n - 1)
        return math.sqrt(var) if var > 0 else 0.0

    def hi(self) -> float:
        return self.s[-1] if self.s else float("nan")

    def lo(self) -> float:
        return self.s[0] if self.s else float("nan")

    def median(self) -> float:
        return self.s[len(self.s) // 2] if self.s else float("nan")


def _safe(a: float, b: float) -> float:
    return a / b if b else float("nan")


def _slope(values: list[float]) -> float:
    """Least-squares slope of log values per day, in percent."""
    n = len(values)
    if n < 3 or any(v <= 0 for v in values):
        return float("nan")
    ys = [math.log(v) for v in values]
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    num = sum((i - mx) * (y - my) for i, y in enumerate(ys))
    den = sum((i - mx) ** 2 for i in range(n))
    return 100.0 * num / den if den else float("nan")


def _efficiency(values: list[float]) -> float:
    """Kaufman's ratio: net move over the path taken to make it."""
    if len(values) < 3:
        return float("nan")
    path = sum(abs(values[i] - values[i - 1]) for i in range(1, len(values)))
    return abs(values[-1] - values[0]) / path if path else float("nan")


# ---------------------------------------------------------------- calendar

def _third_friday(y: int, m: int) -> date:
    fridays = [x for x in range(1, 22) if date(y, m, x).weekday() == 4]
    return date(y, m, fridays[2])


def calendar_features(day: str, prev_day: str | None) -> dict[str, float]:
    d = date.fromisoformat(day)
    opex = _third_friday(d.year, d.month)
    nxt = _third_friday(d.year + (d.month == 12), d.month % 12 + 1)
    to_opex = (opex - d).days
    if to_opex < 0:
        to_opex = (nxt - d).days
    # Reporting season: the weeks after a quarter closes, when the bulk of
    # US large-cap results land. A calendar proxy, not actual dates.
    q_end = date(d.year, ((d.month - 1) // 3) * 3 + 1, 1)
    weeks_into_quarter = (d - q_end).days / 7.0
    gap_days = (d - date.fromisoformat(prev_day)).days if prev_day else 1
    return {
        "cal_dow": float(d.weekday()),
        "cal_week_of_month": float((d.day - 1) // 7 + 1),
        "cal_month": float(d.month),
        "cal_quarter": float((d.month - 1) // 3 + 1),
        "cal_is_opex": 1.0 if d == opex else 0.0,
        "cal_days_to_opex": float(min(to_opex, 31)),
        "cal_opex_week": 1.0 if 0 <= to_opex <= 4 else 0.0,
        "cal_day_of_month": float(d.day),
        "cal_month_end_week": 1.0 if d.day >= 25 else 0.0,
        "cal_quarter_end_month": 1.0 if d.month in (3, 6, 9, 12) else 0.0,
        "cal_earnings_season": 1.0 if 1.5 <= weeks_into_quarter <= 6.5 else 0.0,
        "cal_days_since_last_session": float(min(gap_days, 10)),
        "cal_after_long_weekend": 1.0 if gap_days >= 3 else 0.0,
    }


# ------------------------------------------------------- per-instrument walk

def series(days) -> list[dict[str, float]]:
    """One instrument's feature rows, in order, one per session.

    A forward walk. At step i the accumulators hold days 0..i-1 only;
    today's opening bar is read directly from `days[i]` because it has
    closed by 09:35, and today's daily bar is never touched. The row is
    emitted, and only then is day i pushed into the accumulators.
    """
    atr = Window(ATR_N)
    ret_s, ret_m = Window(SHORT_N), Window(MED_N)
    gap_w, gap_abs_w = Window(MED_N), Window(YEAR_N)
    id_w = Window(MED_N)
    rng_w = Window(MONTH_N)
    hi_m, hi_y = Window(MONTH_N), Window(YEAR_N)
    atr_rank, rv_rank, orw_rank = Window(YEAR_N), Window(YEAR_N), Window(YEAR_N)
    closes: deque[float] = deque(maxlen=VLONG_N + 1)
    ma20 = Window(MED_N)
    ma50 = Window(LONG_N)
    ma200 = Window(VLONG_N)
    vol_w = Window(MED_N)
    ovol_w = Window(MED_N)
    since_cross = 0
    prev_above = None
    prev_day = None
    rows: list[dict[str, float]] = []

    for i, d in enumerate(days):
        e = d.entry
        f: dict[str, float] = {"_day": d.day, "_i": float(i)}
        prev_close = closes[-1] if closes else float("nan")

        # --- today's opening bar, closed at 09:35 -------------------------
        o_rng = d.o_high - d.o_low
        f["or_width_pct"] = 100.0 * _safe(o_rng, e)
        f["or_body_ratio"] = _safe(abs(d.o_close - d.o_open), o_rng)
        f["or_close_position"] = _safe(d.o_close - d.o_low, o_rng)
        f["or_volume_ratio"] = _safe(d.o_volume, ovol_w.median())
        f["or_width_rank252"] = orw_rank.rank(f["or_width_pct"])
        f["or_width_vs_atr"] = _safe(100.0 * _safe(o_rng, e), atr.mean())
        f["or_entry_vs_mid"] = 100.0 * _safe(e - (d.o_high + d.o_low) / 2.0, e)
        vwap = (d.o_high + d.o_low + d.o_close) / 3.0
        f["or_entry_vs_vwap"] = 100.0 * _safe(e - vwap, e)
        f["or_direction"] = float(d.direction)
        f["stop_pct"] = 100.0 * _safe(d.risk, e) if d.placed else float("nan")

        gap = 100.0 * _safe(d.o_open - prev_close, prev_close)
        f["gap_pct"] = gap
        f["gap_abs_pct"] = abs(gap)
        f["gap_rank252"] = gap_abs_w.rank(abs(gap))
        f["gap_vs_atr"] = _safe(abs(gap), atr.mean())
        f["gap_aligned"] = (
            1.0 if d.placed and math.isfinite(gap) and gap * d.direction > 0 else 0.0
        )
        f["or_extends_gap"] = (
            1.0 if d.placed and math.isfinite(gap)
            and gap * d.direction > 0 and abs(gap) > 0.05 else 0.0
        )

        # --- trailing volatility -----------------------------------------
        f["atr14_pct"] = atr.mean()
        f["atr_rank252"] = atr_rank.rank(atr.mean())
        rv20 = ret_m.sd() * math.sqrt(252) * 100.0 if len(ret_m) > 2 else float("nan")
        rv5 = ret_s.sd() * math.sqrt(252) * 100.0 if len(ret_s) > 2 else float("nan")
        f["rv20"] = rv20
        f["rv5"] = rv5
        f["rv20_rank252"] = rv_rank.rank(rv20)
        f["rv5_over_rv20"] = _safe(rv5, rv20)
        f["overnight_vol20"] = gap_w.sd()
        f["intraday_vol20"] = id_w.sd()
        f["overnight_share"] = _safe(gap_w.sd(), gap_w.sd() + id_w.sd())
        f["prev_day_range_pct"] = rng_w.q[-1] if len(rng_w) else float("nan")
        f["prev_week_range_pct"] = (
            100.0 * _safe(hi_m.hi() - hi_m.lo(), prev_close)
            if len(hi_m) >= 5 else float("nan")
        )

        # --- trend ---------------------------------------------------------
        f["dist_ma20_pct"] = 100.0 * _safe(prev_close - ma20.mean(), ma20.mean())
        f["dist_ma50_pct"] = 100.0 * _safe(prev_close - ma50.mean(), ma50.mean())
        f["dist_ma200_pct"] = 100.0 * _safe(prev_close - ma200.mean(), ma200.mean())
        f["dist_ma20_atr"] = _safe(f["dist_ma20_pct"], atr.mean())
        f["dist_ma200_atr"] = _safe(f["dist_ma200_pct"], atr.mean())
        f["above_ma200"] = (
            1.0 if math.isfinite(f["dist_ma200_pct"]) and f["dist_ma200_pct"] > 0
            else 0.0
        )
        cl = list(closes)
        f["slope20"] = _slope(cl[-MED_N:]) if len(cl) >= MED_N else float("nan")
        f["slope60"] = _slope(cl[-60:]) if len(cl) >= 60 else float("nan")
        f["efficiency20"] = _efficiency(cl[-MED_N:]) if len(cl) >= MED_N else float("nan")
        f["trend_duration"] = float(min(since_cross, 250))
        f["trend_aligned"] = (
            1.0 if d.placed and math.isfinite(f["dist_ma50_pct"])
            and f["dist_ma50_pct"] * d.direction > 0 else 0.0
        )

        # --- location ------------------------------------------------------
        f["dist_21d_high_pct"] = 100.0 * _safe(prev_close - hi_m.hi(), hi_m.hi())
        f["dist_21d_low_pct"] = 100.0 * _safe(prev_close - hi_m.lo(), hi_m.lo())
        f["dist_252d_high_pct"] = 100.0 * _safe(prev_close - hi_y.hi(), hi_y.hi())
        f["dist_252d_low_pct"] = 100.0 * _safe(prev_close - hi_y.lo(), hi_y.lo())
        f["range_position_21d"] = _safe(prev_close - hi_m.lo(), hi_m.hi() - hi_m.lo())
        f["range_position_252d"] = _safe(prev_close - hi_y.lo(), hi_y.hi() - hi_y.lo())
        f["volume_ratio20"] = _safe(vol_w.q[-1], vol_w.median()) if len(vol_w) else float("nan")

        f.update(calendar_features(d.day, prev_day))
        rows.append(f)

        # --- now, and only now, day i enters the accumulators --------------
        tr = max(
            d.d_high - d.d_low,
            abs(d.d_high - prev_close) if math.isfinite(prev_close) else 0.0,
            abs(d.d_low - prev_close) if math.isfinite(prev_close) else 0.0,
        )
        atr.push(100.0 * _safe(tr, d.d_close))
        atr_rank.push(atr.mean())
        if math.isfinite(prev_close) and prev_close:
            r = (d.d_close - prev_close) / prev_close
            ret_s.push(r)
            ret_m.push(r)
            gap_w.push(100.0 * (d.d_open - prev_close) / prev_close)
            gap_abs_w.push(abs(100.0 * (d.d_open - prev_close) / prev_close))
        id_w.push(100.0 * _safe(d.d_close - d.d_open, d.d_open))
        rv_rank.push(ret_m.sd() * math.sqrt(252) * 100.0 if len(ret_m) > 2 else float("nan"))
        orw_rank.push(f["or_width_pct"])
        rng_w.push(100.0 * _safe(d.d_high - d.d_low, d.d_close))
        hi_m.push(d.d_high)
        hi_m.push(d.d_low)
        hi_y.push(d.d_high)
        hi_y.push(d.d_low)
        closes.append(d.d_close)
        ma20.push(d.d_close)
        ma50.push(d.d_close)
        ma200.push(d.d_close)
        vol_w.push(d.d_volume)
        ovol_w.push(d.o_volume)
        above = d.d_close > ma50.mean() if len(ma50) >= LONG_N else None
        since_cross = 0 if (above is not None and above != prev_above) else since_cross + 1
        if above is not None:
            prev_above = above
        prev_day = d.day
    return rows


# ------------------------------------------------------------ cross-asset

def market_state(panel) -> dict[str, dict[str, float]]:
    """What the market looked like, per Eastern date, readable at 09:35.

    Two kinds of thing live here. The first is the state of the broad
    tape as of last night's close - its returns, its distance from trend,
    its drawdown, its realised volatility - which stands in for the VIX
    block the vendor cannot serve. The second is this morning's
    cross-section: how wide the opening ranges were across all fifteen
    instruments, and how many of them opened up. That second group is
    the only forward-looking reading available, and it is known at 09:35
    because every opening bar has closed by then.
    """
    from panel import MARKET

    out: dict[str, dict[str, float]] = {}

    # --- the broad tape, as of the previous close ------------------------
    mkt = panel.get(MARKET, [])
    closes: deque[float] = deque(maxlen=VLONG_N + 1)
    ret_m = Window(MED_N)
    rv_rank = Window(YEAR_N)
    ma200 = Window(VLONG_N)
    hi_y = Window(YEAR_N)
    prev_close = float("nan")
    for d in mkt:
        cl = list(closes)
        rv20 = ret_m.sd() * math.sqrt(252) * 100.0 if len(ret_m) > 2 else float("nan")
        row = {
            "mkt_ret1": 100.0 * _safe(prev_close - (cl[-2] if len(cl) > 1 else float("nan")),
                                      cl[-2] if len(cl) > 1 else float("nan")),
            "mkt_ret5": 100.0 * _safe(prev_close - (cl[-6] if len(cl) > 5 else float("nan")),
                                      cl[-6] if len(cl) > 5 else float("nan")),
            "mkt_ret20": 100.0 * _safe(prev_close - (cl[-21] if len(cl) > 20 else float("nan")),
                                       cl[-21] if len(cl) > 20 else float("nan")),
            "mkt_dist_ma200": 100.0 * _safe(prev_close - ma200.mean(), ma200.mean()),
            "mkt_rv20": rv20,
            "mkt_rv20_rank252": rv_rank.rank(rv20),
            "mkt_drawdown252": 100.0 * _safe(prev_close - hi_y.hi(), hi_y.hi()),
        }
        # Three regimes, defined causally and disjointly. Crisis takes
        # precedence over bear, and bear over bull, so every session
        # carries exactly one label.
        dd, rvr = row["mkt_drawdown252"], row["mkt_rv20_rank252"]
        below = math.isfinite(row["mkt_dist_ma200"]) and row["mkt_dist_ma200"] < 0
        crisis = (math.isfinite(dd) and dd < -15.0) or (
            math.isfinite(rvr) and rvr > 0.95)
        row["regime_crisis"] = 1.0 if crisis else 0.0
        row["regime_bear"] = 1.0 if (below and not crisis) else 0.0
        row["regime_bull"] = 1.0 if (not below and not crisis) else 0.0
        row["mkt_gap_pct"] = 100.0 * _safe(d.o_open - prev_close, prev_close)
        row["mkt_or_width_pct"] = 100.0 * _safe(d.o_high - d.o_low, d.entry)
        out[d.day] = row
        # accumulate only after the row is emitted
        if math.isfinite(prev_close) and prev_close:
            ret_m.push((d.d_close - prev_close) / prev_close)
        rv_rank.push(ret_m.sd() * math.sqrt(252) * 100.0 if len(ret_m) > 2 else float("nan"))
        closes.append(d.d_close)
        ma200.push(d.d_close)
        hi_y.push(d.d_high)
        prev_close = d.d_close

    # --- this morning's cross-section ------------------------------------
    by_day: dict[str, list] = {}
    for _sym, days in panel.items():
        for d in days:
            by_day.setdefault(d.day, []).append(d)
    widths_rank: dict[str, Window] = {}
    breadth_hist = Window(YEAR_N)
    width_hist = Window(YEAR_N)
    for day in sorted(by_day):
        group = by_day[day]
        ups = sum(1 for d in group if d.o_close > d.o_open)
        n = len(group)
        widths = [100.0 * _safe(d.o_high - d.o_low, d.entry) for d in group]
        widths = [w for w in widths if math.isfinite(w)]
        mean_w = sum(widths) / len(widths) if widths else float("nan")
        breadth = ups / n if n else float("nan")
        row = out.setdefault(day, {})
        row["open_breadth"] = breadth
        row["open_breadth_abs"] = abs(breadth - 0.5) * 2.0
        row["open_width_mean"] = mean_w
        row["open_width_rank252"] = width_hist.rank(mean_w)
        row["open_breadth_rank252"] = breadth_hist.rank(breadth)
        row["open_instruments"] = float(n)
        width_hist.push(mean_w)
        breadth_hist.push(breadth)
    _ = widths_rank
    return out


def attach_overnight(state: dict[str, dict[str, float]], nights) -> None:
    """Fold the overnight foreign-exchange record into the market state."""
    for day, row in state.items():
        night = nights.get(day)
        if night:
            row.update(night)
        else:
            for k in ("on_dollar_ret", "on_dollar_abs", "on_fx_range",
                      "on_fx_imbalance", "on_fx_efficiency", "on_fx_hours"):
                row[k] = float("nan")


# ------------------------------------------------------------- assembly

# The pre-registered split. Declared here, before any result was looked
# at, and never changed. Discovery is where a candidate may be found;
# validation is looked at once a candidate exists; the holdout is read
# exactly once, at the end, and nothing is chosen with it in view.
DISCOVERY = range(2008, 2017)
VALIDATION = range(2017, 2022)
HOLDOUT = range(2022, 2027)


def split_of(year: int) -> str:
    if year in DISCOVERY:
        return "discovery"
    if year in VALIDATION:
        return "validation"
    return "holdout"


def assemble(panel, nights=None) -> list[dict]:
    """One row per placed trade, with its outcome and its whole state.

    Rows before the warm-up are dropped, because a percentile against
    four sessions of history is not a percentile. Nothing else is
    filtered: every trade the frozen rule places is here, winners and
    losers alike.
    """
    from panel import UNIVERSE

    classes = dict(UNIVERSE)
    state = market_state(panel)
    if nights:
        attach_overnight(state, nights)
    rows: list[dict] = []
    for symbol, days in sorted(panel.items()):
        feats = series(days)
        for d, f in zip(days, feats, strict=True):
            if not d.placed or f["_i"] < WARMUP:
                continue
            row = dict(f)
            row.pop("_i", None)
            row.update(state.get(d.day, {}))
            row["_symbol"] = symbol
            row["_class"] = classes.get(symbol, "other")
            row["_year"] = int(d.day[:4])
            row["_month"] = d.day[:7]
            row["_split"] = split_of(int(d.day[:4]))
            row["_r"] = d.gross_r
            row["_exit"] = d.exit_reason
            row["_bars"] = float(d.bars_held)
            row["_entry"] = d.entry
            row["_risk"] = d.risk
            row["_direction"] = float(d.direction)
            rows.append(row)
    rows.sort(key=lambda r: (r["_day"], r["_symbol"]))
    return rows


def feature_names(rows: list[dict]) -> list[str]:
    """Every scored feature, in a stable order. Bookkeeping keys excluded."""
    if not rows:
        return []
    seen: dict[str, int] = {}
    for r in rows:
        for k, v in r.items():
            if k.startswith("_"):
                continue
            if isinstance(v, (int, float)):
                seen[k] = seen.get(k, 0) + (1 if math.isfinite(v) else 0)
    # A feature must be finite on at least half the rows to be scored at
    # all; anything sparser cannot carry a decile table.
    n = len(rows)
    return sorted(k for k, c in seen.items()
                  if c >= n // 2 and k not in EXCLUDED)


# Not market state. `open_instruments` counts how many of the fifteen
# were trading that morning, which rises as ETFs are launched, so it is
# a proxy for the calendar and for nothing else - and because the worst
# losses cluster in 2008, it produced the largest apparent effect in the
# whole study before it was removed.
EXCLUDED = {"open_instruments", "on_fx_hours"}
