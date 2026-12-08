"""Two-model research engine: causal features, vectorised bracket simulator, signals, controls.

Conventions
-----------
* RTH grid: 390 one-minute bars per session, index k = minutes since 09:30 ET. Bar k is usable only
  after its close, so a decision at bar k's close enters at the open of bar k+1.
* Short trades are simulated as longs on negated prices (H' = -L, L' = -H, O' = -O), so every rule
  is written once.
* Ties inside one bar are resolved pessimistically by default (stop first); `optimistic=True` gives
  the opposite bound.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from data import add_sessions, load_raw, roll_dates

TICK = 0.25
NBAR = 390
TE = 385          # time-exit bar: 15:55 open
ENTRY_FIRST, ENTRY_LAST = 5, 330   # 09:35 .. 15:00 entry-bar opens
SPLITS = {"DEV": ("2017-04-03", "2021-12-31"), "VAL": ("2022-01-01", "2023-12-31"),
          "HOLDOUT": ("2024-01-01", "2026-11-06")}


@dataclass
class Costs:
    commission_usd: float = 4.50      # per contract round turn
    point_value: float = 20.0         # NQ
    entry_ticks: float = 1.0
    stop_ticks: float = 1.0
    spike_extra_ticks: float = 1.0
    time_exit_ticks: float = 1.0

    @property
    def commission_pts(self) -> float:
        return self.commission_usd / self.point_value


ZERO = Costs(0.0, 20.0, 0.0, 0.0, 0.0, 0.0)
BASE = Costs()
STRESS = Costs(5.50, 20.0, 2.0, 2.0, 2.0, 2.0)
MNQ = Costs(1.50, 2.0)


# --------------------------------------------------------------------------------------------
# Market container
# --------------------------------------------------------------------------------------------
class Market:
    def __init__(self, d: pd.DataFrame | None = None):
        d = add_sessions(load_raw()) if d is None else d
        self.d = d
        self._spike(d)
        self._grid(d)
        self._session_meta(d)
        self._overnight(d)
        self._bias15(d)
        self._five_min(d)
        self._profiles()

    # ---- spike flag on the continuous stream (range >= 3x median of prior 20 bars)
    def _spike(self, d):
        rng = d.high - d.low
        med = rng.rolling(20, min_periods=10).median().shift(1)
        d["spike"] = (rng >= 3 * med) & med.notna() & (med > 0)

    def _grid(self, d):
        r = d[d.rth].copy()
        cnt = r.groupby("gday").size()
        good = cnt[cnt >= 380].index.sort_values()
        self.days = pd.DatetimeIndex(good)
        self.S = len(good)
        si = pd.Series(np.arange(self.S), index=good)
        r = r[r.gday.isin(good)]
        r["si"] = r.gday.map(si).values
        r["k"] = (r.mins - 570).values
        shape = (self.S, NBAR)
        out = {}
        for col in ("open", "high", "low", "close", "volume", "spike"):
            a = np.full(shape, np.nan)
            a[r.si.values, r.k.values] = r[col].values.astype(float)
            out[col] = a
        # missing minutes: flat bar at previous close, zero volume
        c = pd.DataFrame(out["close"]).ffill(axis=1).bfill(axis=1).values
        miss = np.isnan(out["open"])
        for col in ("open", "high", "low"):
            out[col][miss] = c[miss]
        out["close"] = c
        out["volume"][miss] = 0.0
        out["spike"][miss] = 0.0
        self.O, self.H, self.L, self.C = out["open"], out["high"], out["low"], out["close"]
        self.V, self.SPK = out["volume"], out["spike"].astype(bool)
        tp = (self.H + self.L + self.C) / 3
        cv = np.cumsum(self.V, axis=1)
        self.VWAP = np.where(cv > 0, np.cumsum(tp * self.V, axis=1) / np.where(cv > 0, cv, 1), self.C)

    def _session_meta(self, d):
        days = self.days
        rolls = roll_dates(2017, 2026)
        excl = np.zeros(self.S, bool)
        for rd in rolls:
            excl |= (days >= rd - pd.Timedelta(days=1)) & (days <= rd + pd.Timedelta(days=8))
        self.roll_excluded = excl
        prev_ok = np.zeros(self.S, bool)
        prev_ok[1:] = (days[1:] - days[:-1]).days <= 4
        self.prev_ok = prev_ok
        self.rth_high = self.H.max(axis=1)
        self.rth_low = self.L.min(axis=1)
        rng = pd.Series(self.rth_high - self.rth_low)
        self.med20_range = rng.rolling(20, min_periods=10).median().shift(1).values
        self.split = np.array(["NONE"] * self.S, dtype=object)
        for name, (a, b) in SPLITS.items():
            self.split[(days >= a) & (days <= b)] = name
        self.tradeable = (~excl) & prev_ok & ~np.isnan(self.med20_range)

    def _overnight(self, d):
        on = d[(d.mins >= 1080) | (d.mins < 570)]
        g = on.groupby("gday").agg(on_high=("high", "max"), on_low=("low", "min"))
        g = g.reindex(self.days)
        self.on_high, self.on_low = g.on_high.values, g.on_low.values

    # ---- 15-minute swing bias (pivots k=3, confirmed after 3 closed bars)
    def _bias15(self, d):
        s = d.set_index("time_et")[["open", "high", "low", "close"]]
        b = s.resample("15min", label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
        h, l = b.high.values, b.low.values
        n = len(b)
        t_open = b.index.values
        hh = np.lib.stride_tricks.sliding_window_view(h, 7)
        ll = np.lib.stride_tricks.sliding_window_view(l, 7)
        cen_h, cen_l = hh[:, 3], ll[:, 3]
        is_sh = (cen_h > np.delete(hh, 3, axis=1).max(axis=1))
        is_sl = (cen_l < np.delete(ll, 3, axis=1).min(axis=1))
        idx = np.arange(3, n - 3)
        # confirmation time = close of bar i+3 = open(i+3) + 15 min
        conf = t_open[idx + 3] + np.timedelta64(15, "m")
        self.sh_t, self.sh_p = conf[is_sh], cen_h[is_sh]
        self.sl_t, self.sl_p = conf[is_sl], cen_l[is_sl]

    def bias_at(self, si: int, k: int) -> int:
        """Bias known at the close of RTH bar k of session si (decision time)."""
        T = (self.days[si] + pd.Timedelta(minutes=570 + k + 1)).tz_localize("America/New_York").to_datetime64()
        return self._bias_T(T)

    def _bias_T(self, T) -> int:
        a = np.searchsorted(self.sh_t, T, side="right")
        b = np.searchsorted(self.sl_t, T, side="right")
        if a < 2 or b < 2:
            return 0
        up = self.sh_p[a - 1] > self.sh_p[a - 2] and self.sl_p[b - 1] > self.sl_p[b - 2]
        dn = self.sh_p[a - 1] < self.sh_p[a - 2] and self.sl_p[b - 1] < self.sl_p[b - 2]
        return 1 if up else (-1 if dn else 0)

    def bias_grid(self) -> np.ndarray:
        """Bias for every (session, k) decision time. Vectorised via searchsorted."""
        base = (self.days + pd.Timedelta(minutes=571)).tz_localize("America/New_York")
        T = (base.values[:, None] + (np.arange(NBAR) * np.timedelta64(1, "m"))[None, :])
        T = T.astype(self.sh_t.dtype)
        a = np.searchsorted(self.sh_t, T, side="right")
        b = np.searchsorted(self.sl_t, T, side="right")
        ok = (a >= 2) & (b >= 2)
        a1, a2 = np.clip(a - 1, 0, None), np.clip(a - 2, 0, None)
        b1, b2 = np.clip(b - 1, 0, None), np.clip(b - 2, 0, None)
        up = (self.sh_p[a1] > self.sh_p[a2]) & (self.sl_p[b1] > self.sl_p[b2])
        dn = (self.sh_p[a1] < self.sh_p[a2]) & (self.sl_p[b1] < self.sl_p[b2])
        return np.where(ok & up, 1, np.where(ok & dn, -1, 0))

    # ---- 5-minute stream features (CONS for Model A; local-extreme rejection for Model B)
    def _five_min(self, d):
        s = d.set_index("time_et")[["open", "high", "low", "close"]]
        f = s.resample("5min", label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
        span_ok = (f.index.to_series().diff(11).dt.total_seconds() <= 65 * 60).values
        f["hh12"] = f.high.rolling(12).max()
        f["ll12"] = f.low.rolling(12).min()
        f["span_ok"] = span_ok
        tl = f.index.tz_localize(None)
        f["date"] = tl.normalize()
        f["mins"] = tl.hour * 60 + tl.minute
        f = f[(f.mins >= 570) & (f.mins < 960) & f.date.isin(self.days)]
        si = pd.Series(np.arange(self.S), index=self.days)
        f["si"] = f.date.map(si).values
        f["j"] = ((f.mins - 570) // 5).values           # 5m bar index 0..77
        shape = (self.S, 78)
        self.F = {}
        for col in ("open", "high", "low", "close", "hh12", "ll12", "span_ok"):
            a = np.full(shape, np.nan)
            a[f.si.values, f.j.values] = f[col].values.astype(float)
            self.F[col] = a

    # ---- prior-day volume and TPO profiles
    def _profiles(self):
        S = self.S
        self.vp = {k: np.full(S, np.nan) for k in ("poc", "vah", "val")}
        self.tp = {k: np.full(S, np.nan) for k in ("poc", "vah", "val")}
        for si in range(S):
            poc, vah, val = volume_profile(self.H[si], self.L[si], self.V[si])
            self.vp["poc"][si], self.vp["vah"][si], self.vp["val"][si] = poc, vah, val
            poc, vah, val = tpo_profile(self.H[si], self.L[si])
            self.tp["poc"][si], self.tp["vah"][si], self.tp["val"][si] = poc, vah, val

    def prior(self, arr: np.ndarray) -> np.ndarray:
        out = np.full(self.S, np.nan)
        out[1:] = arr[:-1]
        out[~self.prev_ok] = np.nan
        return out


def _value_area(counts: np.ndarray, lo: float, frac: float = 0.70) -> tuple[float, float, float]:
    n = len(counts)
    total = counts.sum()
    mid = (n - 1) / 2
    mx = counts.max()
    cand = np.flatnonzero(counts == mx)
    p = int(cand[np.argmin(np.abs(cand - mid))])
    a, b = p, p
    acc = counts[p]
    while acc < frac * total and (a > 0 or b < n - 1):
        up = counts[b + 1:b + 3].sum() if b < n - 1 else -1.0
        dn = counts[max(a - 2, 0):a].sum() if a > 0 else -1.0
        if up >= dn:
            step = min(2, n - 1 - b)
            acc += counts[b + 1:b + 1 + step].sum()
            b += step
        else:
            step = min(2, a)
            acc += counts[a - step:a].sum()
            a -= step
    return lo + p * TICK, lo + b * TICK, lo + a * TICK


def volume_profile(h: np.ndarray, l: np.ndarray, v: np.ndarray):
    """Uniform-in-range allocation of each 1m bar's volume to 0.25-pt bins (approximation)."""
    lo, hi = np.nanmin(l), np.nanmax(h)
    n = int(round((hi - lo) / TICK)) + 1
    ia = np.rint((l - lo) / TICK).astype(int)
    ib = np.rint((h - lo) / TICK).astype(int)
    w = v / (ib - ia + 1)
    diff = np.zeros(n + 1)
    np.add.at(diff, ia, w)
    np.add.at(diff, ib + 1, -w)
    counts = np.cumsum(diff)[:n]
    return _value_area(counts, lo)


def tpo_profile(h: np.ndarray, l: np.ndarray):
    lo, hi = np.nanmin(l), np.nanmax(h)
    n = int(round((hi - lo) / TICK)) + 1
    diff = np.zeros(n + 1)
    for p in range(13):
        sl = slice(p * 30, (p + 1) * 30)
        ia = int(round((np.nanmin(l[sl]) - lo) / TICK))
        ib = int(round((np.nanmax(h[sl]) - lo) / TICK))
        diff[ia] += 1
        diff[ib + 1] -= 1
    counts = np.cumsum(diff)[:n]
    return _value_area(counts, lo)


# --------------------------------------------------------------------------------------------
# Vectorised simulator
# --------------------------------------------------------------------------------------------
INF = 10_000


def _first(mask: np.ndarray) -> np.ndarray:
    any_ = mask.any(axis=1)
    return np.where(any_, mask.argmax(axis=1), INF)


def _gather(m: Market, s, k, dirn):
    """Transformed (long-equivalent) matrices for columns 0..TE, masked before entry bar."""
    sgn = dirn.astype(float)[:, None]
    O = m.O[s, :TE + 1] * sgn
    H = np.where(sgn > 0, m.H[s, :TE + 1], -m.L[s, :TE + 1])
    L = np.where(sgn > 0, m.L[s, :TE + 1], -m.H[s, :TE + 1])
    spk = m.SPK[s, :TE + 1]
    cols = np.arange(TE + 1)[None, :]
    live = (cols >= k[:, None]) & (cols < TE)
    return O, H, L, spk, live


def _stop_fill(O, spk, idx, level, c: Costs):
    rows = np.arange(len(idx))
    j = np.clip(idx, 0, TE)
    op = O[rows, j]
    px = np.minimum(op, level) - c.stop_ticks * TICK - spk[rows, j] * c.spike_extra_ticks * TICK
    return px


REF_PRICE = 25_000.0


def scale_factor(m, s):
    """Trader-era geometry (hypothesis N1): prior RTH close / 25,000. Causal (prior session only)."""
    prior_close = np.full(m.S, np.nan)
    prior_close[1:] = m.C[:-1, -1]
    return prior_close[s] / REF_PRICE


def _pts(x):
    return np.maximum(np.round(x / TICK) * TICK, 2 * TICK)


def simulate_a(m: Market, s, k, dirn, stop=25.0, target=40.0, c: Costs = BASE, optimistic=False,
               batch=20000, scale=False):
    """Model A bracket: stop, break-even on +1R touch (next-bar effective), through-fill target."""
    stop = np.broadcast_to(np.asarray(stop, float), (len(s),)).copy()
    target = np.broadcast_to(np.asarray(target, float), (len(s),)).copy()
    if scale:
        f = scale_factor(m, s)
        stop, target = _pts(stop * f), _pts(target * f)
    res = {key: [] for key in ("r", "exit_k", "reason", "event")}
    for a in range(0, len(s), batch):
        sl_ = slice(a, a + batch)
        r, ek, why, ev = _sim_a(m, s[sl_], k[sl_], dirn[sl_], stop[sl_], target[sl_], c, optimistic)
        res["r"].append(r); res["exit_k"].append(ek); res["reason"].append(why); res["event"].append(ev)
    return {key: np.concatenate(v) if v else np.array([]) for key, v in res.items()}


def _sim_a(m, s, k, dirn, S, T, c, optimistic):
    optimistic = np.bool_(optimistic)
    O, H, L, spk, live = _gather(m, s, k, dirn)
    rows = np.arange(len(s))
    e = O[rows, k] + c.entry_ticks * TICK
    E = e[:, None]
    Sm, Tm = S[:, None], T[:, None]
    s0 = _first(live & (L <= E - Sm))
    b = _first(live & (H >= E + Sm))
    t = _first(live & (H >= E + Tm + TICK))
    cols = np.arange(TE + 1)[None, :]
    s1 = _first(live & (cols > b[:, None]) & (L <= E))
    n = len(s)
    reason = np.full(n, "time", dtype=object)
    exit_k = np.full(n, TE)
    px = O[rows, TE] - c.time_exit_ticks * TICK
    # phase 1
    stop1 = (s0 < b) | ((s0 == b) & (s0 < INF) & ~(optimistic & (t == b)))
    tgt1 = (t == b) & (b < INF) & ~stop1
    # phase 2 (break-even active from b+1)
    p2 = (b < INF) & ~stop1 & ~tgt1
    tgt2 = p2 & (t < INF) & ((t < s1) | ((t == s1) & optimistic))
    be2 = p2 & (s1 < INF) & ~tgt2
    sp = _stop_fill(O, spk, s0, e - S, c)
    bp = _stop_fill(O, spk, s1, e, c)
    px = np.where(stop1, sp, px); exit_k = np.where(stop1, s0, exit_k); reason[stop1] = "stop"
    tg = tgt1 | tgt2
    px = np.where(tg, e + T, px); exit_k = np.where(tg, t, exit_k); reason[tg] = "target"
    px = np.where(be2, bp, px); exit_k = np.where(be2, s1, exit_k); reason[be2] = "breakeven"
    r = (px - e - c.commission_pts) / S
    # event: +1R touch before -1R touch (symmetric bracket, pessimistic tie -> loss)
    u = b
    dn = s0
    event = np.where((u < INF) | (dn < INF), np.where(u < dn, 1, 0), -1)
    return r, exit_k, reason, event


def simulate_b(m: Market, s, k, dirn, stop=12.5, runner="vwap", c: Costs = BASE, optimistic=False,
               batch=20000, scale=False):
    stop = np.broadcast_to(np.asarray(stop, float), (len(s),)).copy()
    if scale:
        stop = _pts(stop * scale_factor(m, s))
    res = {key: [] for key in ("r", "exit_k", "reason", "event")}
    for a in range(0, len(s), batch):
        sl_ = slice(a, a + batch)
        r, ek, why, ev = _sim_b(m, s[sl_], k[sl_], dirn[sl_], stop[sl_], runner, c, optimistic)
        res["r"].append(r); res["exit_k"].append(ek); res["reason"].append(why); res["event"].append(ev)
    return {key: np.concatenate(v) if v else np.array([]) for key, v in res.items()}


def _sim_b(m, s, k, dirn, S, runner, c, optimistic):
    optimistic = np.bool_(optimistic)
    O, H, L, spk, live = _gather(m, s, k, dirn)
    rows = np.arange(len(s))
    n = len(s)
    e = O[rows, k] + c.entry_ticks * TICK
    E = e[:, None]
    Sm = S[:, None]
    s0 = _first(live & (L <= E - Sm))
    p = _first(live & (H >= E + Sm + TICK))
    touch = _first(live & (H >= E + Sm))
    cols = np.arange(TE + 1)[None, :]
    timepx = O[rows, TE] - c.time_exit_ticks * TICK
    sp = _stop_fill(O, spk, s0, e - S, c)
    both_stop = (s0 < p) | ((s0 == p) & (s0 < INF) & ~optimistic)
    half_then_stop = (s0 == p) & (s0 < INF) & optimistic
    partial = (p < INF) & ~both_stop & ~half_then_stop
    # runner target
    vw = m.VWAP[s, np.clip(p, 0, NBAR - 1)] * dirn
    t2 = np.where((runner == "vwap") & (vw >= e + S), np.ceil(vw / TICK) * TICK, e + 2 * S)
    s1 = _first(live & (cols > p[:, None]) & (L <= E))
    t2i = _first(live & (cols > p[:, None]) & (H >= t2[:, None] + TICK))
    r2_tgt = partial & (t2i < INF) & ((t2i < s1) | ((t2i == s1) & optimistic))
    r2_be = partial & (s1 < INF) & ~r2_tgt
    bp = _stop_fill(O, spk, s1, e, c)
    h1 = np.where(both_stop, sp, np.where(half_then_stop | partial, e + S, timepx))
    h2 = np.where(both_stop | half_then_stop, sp,
                  np.where(r2_tgt, t2, np.where(r2_be, bp, timepx)))
    exit_k = np.where(both_stop | half_then_stop, s0,
                      np.where(r2_tgt, t2i, np.where(r2_be, s1, TE)))
    reason = np.full(n, "time", dtype=object)
    reason[both_stop] = "stop"; reason[half_then_stop] = "partial+stop"
    reason[r2_tgt] = "partial+runner"; reason[r2_be] = "partial+be"
    reason[partial & ~r2_tgt & ~r2_be] = "partial+time"
    r = (0.5 * (h1 - e) + 0.5 * (h2 - e) - c.commission_pts) / S
    event = np.where((touch < INF) | (s0 < INF), np.where(touch < s0, 1, 0), -1)
    return r, exit_k, reason, event


# --------------------------------------------------------------------------------------------
# Sequencing: one position at a time, max trades per session
# --------------------------------------------------------------------------------------------
def sequence(m: Market, cands: pd.DataFrame, sim, max_trades: int, **kw) -> pd.DataFrame:
    """cands: columns s, k (entry bar), dir, sorted. Simulates every candidate independently, then
    keeps those whose entry is after the previous kept trade's exit (exits are path-determined)."""
    if cands.empty:
        return cands.assign(r=[], exit_k=[], reason=[], event=[])
    out = sim(m, cands.s.values, cands.k.values, cands.dir.values, **kw)
    c = cands.copy()
    for key, v in out.items():
        c[key] = v
    keep = np.zeros(len(c), bool)
    last_s, last_exit, count = -1, -1, 0
    for i, (si, ki, ek) in enumerate(zip(c.s.values, c.k.values, c.exit_k.values)):
        if si != last_s:
            last_s, last_exit, count = si, -1, 0
        if ki > last_exit and count < max_trades:
            keep[i] = True
            last_exit, count = ek, count + 1
    return c[keep].reset_index(drop=True)


# --------------------------------------------------------------------------------------------
# v2 (interview addendum, 2026-11-08). Original functions above are unchanged.
# --------------------------------------------------------------------------------------------
def range_grid(m: Market):
    """Last confirmed 15m swing high (SH2) and swing low (SL2) known at each RTH bar close."""
    base = (m.days + pd.Timedelta(minutes=571)).tz_localize("America/New_York")
    T = (base.values[:, None] + (np.arange(NBAR) * np.timedelta64(1, "m"))[None, :]).astype(m.sh_t.dtype)
    a = np.searchsorted(m.sh_t, T, side="right")
    b = np.searchsorted(m.sl_t, T, side="right")
    sh2 = np.where(a >= 1, m.sh_p[np.clip(a - 1, 0, None)], np.nan)
    sl2 = np.where(b >= 1, m.sl_p[np.clip(b - 1, 0, None)], np.nan)
    return sh2, sl2


def simulate_b2(m: Market, s, k, dirn, stop=12.5, main_target=None, main_frac=0.8, be_r=1.0,
                c: Costs = BASE, optimistic=False, batch=20000):
    """Model B v2 (interview exits): fixed stop; break-even once +be_r*R is touched (next-bar effective);
    `main_frac` of the position exits at `main_target` points (default 4R) on a through-fill; the
    remainder runs to the break-even stop or the 15:55 time exit."""
    n = len(s)
    stop = np.broadcast_to(np.asarray(stop, float), (n,)).copy()
    mt = 4.0 * stop if main_target is None else np.broadcast_to(np.asarray(main_target, float), (n,)).copy()
    res = {key: [] for key in ("r", "exit_k", "reason", "event", "hit4r")}
    for a in range(0, n, batch):
        sl_ = slice(a, a + batch)
        out = _sim_b2(m, s[sl_], k[sl_], dirn[sl_], stop[sl_], mt[sl_], main_frac, be_r, c, np.bool_(optimistic))
        for key, v in zip(res, out):
            res[key].append(v)
    return {key: np.concatenate(v) if v else np.array([]) for key, v in res.items()}


def _sim_b2(m, s, k, dirn, S, MT, frac, be_r, c, optimistic):
    O, H, L, spk, live = _gather(m, s, k, dirn)
    rows = np.arange(len(s))
    n = len(s)
    e = O[rows, k] + c.entry_ticks * TICK
    E = e[:, None]
    cols = np.arange(TE + 1)[None, :]
    s0 = _first(live & (L <= E - S[:, None]))
    b = _first(live & (H >= E + be_r * S[:, None]))
    p = _first(live & (H >= E + MT[:, None] + TICK))
    s1 = _first(live & (cols > b[:, None]) & (L <= E))
    timepx = O[rows, TE] - c.time_exit_ticks * TICK
    sp = _stop_fill(O, spk, s0, e - S, c)
    bp = _stop_fill(O, spk, s1, e, c)
    # phase 1: original stop active through bar b
    stop1 = (s0 < b) | ((s0 == b) & (s0 < INF) & ~(optimistic & (p == b)))
    part_then_stop = (s0 == b) & (s0 < INF) & optimistic & (p == b)
    alive = (b < INF) & ~stop1 & ~part_then_stop
    # phase 2: break-even active from b+1; main target vs BE stop
    part = alive & (p < INF) & ((p == b) | (p < s1) | ((p == s1) & optimistic))
    be_full = alive & ~part & (s1 < INF)
    # runner after partial: BE stop after max(p, b) or time
    after = np.maximum(p, b)
    s2 = _first(live & (cols > after[:, None]) & (L <= E))
    rp = _stop_fill(O, spk, s2, e, c)
    run_be = part & (s2 < INF)
    h_main = np.where(stop1, sp, np.where(part_then_stop | part, e + MT, np.where(be_full, bp, timepx)))
    h_run = np.where(stop1 | part_then_stop, sp,
                     np.where(part, np.where(run_be, rp, timepx), np.where(be_full, bp, timepx)))
    exit_k = np.where(stop1 | part_then_stop, s0, np.where(part, np.where(run_be, s2, TE), np.where(be_full, s1, TE)))
    reason = np.full(n, "time", dtype=object)
    reason[stop1] = "stop"; reason[part_then_stop] = "main+stop"; reason[be_full] = "breakeven"
    reason[part & run_be] = "main+runner_be"; reason[part & ~run_be] = "main+runner_time"
    r = (frac * (h_main - e) + (1 - frac) * (h_run - e) - c.commission_pts) / S
    event = np.where((b < INF) | (s0 < INF), np.where(b < s0, 1, 0), -1)
    return r, exit_k, reason, event, part | part_then_stop
