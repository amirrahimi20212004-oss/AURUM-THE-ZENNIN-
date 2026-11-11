"""ONZ data layer — full-session (CME Globex) NQ 1-min grid for 2017-04 .. 2021-12 from the held Databento DEV file.

Trading day = 18:00 ET (previous calendar day) -> 17:00 ET, 1,380 one-minute slots. Minutes without a trade are
forward-filled flat bars flagged `T == False` (nothing can be decided or filled on them).
Contract handling: NQ.c.0 is the front contract until expiry. Sessions inside the roll window (the day before the
second Thursday of Mar/Jun/Sep/Dec through the third Friday; same rule as the earlier Aurum pipeline) and sessions
touching a Databento "degraded" date are EXCLUDED and split the timeline into segments. Nothing in the study may
span two segments, so no zone, sequence or trade crosses a contract roll.
Volatility unit U = mean true range of the 20 most recently COMPLETED regular-hours (09:30-16:00 ET) 15-min bars,
carried forward through the overnight session. Causal: the value at a minute uses only bars already closed.
No market outcome is computed here.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BARS = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst")
CACHE = Path("/home/user/aurum_data/onz_grid.npz")
DEGRADED = HERE.parent / "e1" / "dev_degraded_days.json"
NS = 1380                      # 1-min slots per trading day (18:00 -> 17:00 ET)
NB = 92                        # 15-min bars per trading day
RTH0, RTH1 = 930, 1320         # slots of 09:30 and 16:00 ET
ATR_N = 20
LAST_ALLOWED = pd.Timestamp("2021-12-31 23:59:59")


def second_thursday(year: int, month: int) -> pd.Timestamp:
    first = pd.Timestamp(year=year, month=month, day=1)
    return first + pd.Timedelta(days=(3 - first.weekday()) % 7 + 7)


def roll_window_mask(days: pd.DatetimeIndex) -> np.ndarray:
    excl = np.zeros(len(days), bool)
    for y in range(2017, 2022):
        for m in (3, 6, 9, 12):
            rd = second_thursday(y, m)
            excl |= (days >= rd - pd.Timedelta(days=1)) & (days <= rd + pd.Timedelta(days=8))
    return excl


@dataclass
class Grid:
    days: np.ndarray           # (G,) session dates (date of the 17:00 ET close)
    O: np.ndarray; H: np.ndarray; L: np.ndarray; C: np.ndarray      # (G*NS,) flattened, forward-filled
    T: np.ndarray              # (G*NS,) bool: minute has a trade
    U: np.ndarray              # (G*NS,) causal volatility unit
    seg: np.ndarray            # (G,) segment id, -1 = excluded session
    iid: np.ndarray            # (G,) instrument id
    o15: np.ndarray; h15: np.ndarray; l15: np.ndarray; c15: np.ndarray; t15: np.ndarray   # (G*NB,)

    @property
    def G(self):
        return len(self.days)

    def seg_bounds(self):
        """{segment id: (first global minute, last global minute)}"""
        out = {}
        for s in np.unique(self.seg[self.seg >= 0]):
            g = np.flatnonzero(self.seg == s)
            out[int(s)] = (int(g[0] * NS), int(g[-1] * NS + NS - 1))
        return out


def assemble(days, slot_g, slot_s, o, h, l, c, iid_g, excluded):
    """Build a Grid from per-bar arrays (session index, slot, OHLC). Used by build() and by the synthetic tests."""
    G = len(days)
    N = G * NS
    O = np.full(N, np.nan); Hh = np.full(N, np.nan); Ll = np.full(N, np.nan); Cc = np.full(N, np.nan)
    n = slot_g * NS + slot_s
    O[n], Hh[n], Ll[n], Cc[n] = o, h, l, c
    T = np.isfinite(Cc)
    # forward-fill closes; leading gaps of a session on a new instrument are back-filled from its first trade
    Cf = pd.Series(Cc).ffill().values
    for g in range(G):
        if g == 0 or iid_g[g] != iid_g[g - 1]:
            a, b = g * NS, g * NS + NS
            real = np.flatnonzero(T[a:b])
            if len(real) and real[0] > 0:
                Cf[a:a + real[0]] = O[a + real[0]]
    Cf = pd.Series(Cf).bfill().values
    for X in (O, Hh, Ll):
        X[~T] = Cf[~T]
    Cc = Cf
    # ---- 15-min bars (from real minutes only; empty bars are flat at the last close)
    t2 = T.reshape(G * NB, 15)
    t15 = t2.any(1)
    big = 1e18
    o2, h2, l2, c2 = O.reshape(-1, 15), Hh.reshape(-1, 15), Ll.reshape(-1, 15), Cc.reshape(-1, 15)
    first = np.argmax(t2, 1)
    o15 = np.where(t15, o2[np.arange(len(o2)), first], c2[:, -1])
    h15 = np.where(t15, np.where(t2, h2, -big).max(1), c2[:, -1])
    l15 = np.where(t15, np.where(t2, l2, big).min(1), c2[:, -1])
    c15 = c2[:, -1]
    # ---- volatility unit: last 20 completed RTH 15-min bars with trades
    j = np.arange(G * NB) % NB
    is_rth = (j >= RTH0 // 15) & (j < RTH1 // 15) & t15
    pc = np.r_[c15[0], c15[:-1]]
    tr = np.maximum(h15 - l15, np.maximum(np.abs(h15 - pc), np.abs(l15 - pc)))
    b = np.flatnonzero(is_rth)
    cs = np.r_[0.0, np.cumsum(tr[b])]
    k = np.arange(len(b))
    atr = np.where(k + 1 >= ATR_N, (cs[k + 1] - cs[np.maximum(k + 1 - ATR_N, 0)]) / ATR_N, np.nan)
    done_min = b * 15 + 14                                   # global minute at which each RTH bar is complete
    pos = np.searchsorted(done_min, np.arange(N), side="right") - 1
    U = np.where(pos >= 0, atr[np.clip(pos, 0, None)], np.nan) if len(b) else np.full(N, np.nan)
    # ---- segments: runs of consecutive non-excluded sessions on one instrument with no calendar gap > 4 days
    seg = np.full(G, -1)
    cur = -1
    dd = pd.DatetimeIndex(days)
    for g in range(G):
        if excluded[g]:
            continue
        new = (g == 0 or seg[g - 1] < 0 or iid_g[g] != iid_g[g - 1] or (dd[g] - dd[g - 1]).days > 4)
        cur += int(new)
        seg[g] = cur
    return Grid(np.asarray(days), O, Hh, Ll, Cc, T, U, seg, np.asarray(iid_g), o15, h15, l15, c15, t15)


def build(cache: bool = True) -> Grid:
    if cache and CACHE.exists():
        z = np.load(CACHE, allow_pickle=False)
        return Grid(**{k: z[k] for k in z.files})
    import databento as db
    a = db.DBNStore.from_file(str(BARS)).to_ndarray()
    t = pd.to_datetime(a["ts_event"].astype("int64"), utc=True).tz_convert("America/New_York")
    assert t.max().tz_localize(None) <= LAST_ALLOWED, "development data only: nothing after 2021 may be loaded"
    mins = np.asarray(t.hour * 60 + t.minute)
    slot = (mins - 1080) % 1440
    sess = t.tz_localize(None).normalize() + pd.to_timedelta((mins >= 1080).astype(int), unit="D")
    keep = slot < NS                                          # drops 35 stray 17:00 prints
    cnt = pd.Series(1, index=sess[keep]).groupby(level=0).sum()
    days = pd.DatetimeIndex(sorted(cnt[cnt >= 60].index))    # drops a 1-bar Sunday artefact
    gi = pd.Series(np.arange(len(days)), index=days)
    ok = keep & np.asarray(sess.isin(days))
    g = gi.reindex(sess[ok]).values.astype(int)
    px = lambda f: a[f][ok].astype("int64") / 1e9
    iid_bar = a["instrument_id"][ok].astype("int64")
    iid_g = pd.Series(iid_bar).groupby(g).agg(lambda x: x.mode().iloc[0]).reindex(np.arange(len(days))).values
    assert (pd.Series(iid_bar).groupby(g).nunique() == 1).all(), "a session mixes two contracts"
    bad = {pd.Timestamp(x["date"]) for x in json.load(open(DEGRADED))}
    degraded = np.array([(d in bad) or (d - pd.Timedelta(days=1) in bad) for d in days])
    excluded = roll_window_mask(days) | degraded
    grid = assemble(days.values.astype("datetime64[D]"), g, slot[ok], px("open"), px("high"), px("low"), px("close"),
                    iid_g, excluded)
    for s in np.unique(grid.seg[grid.seg >= 0]):             # one contract per segment
        assert len(set(grid.iid[grid.seg == s])) == 1
    if cache:
        np.savez_compressed(CACHE, **{k: getattr(grid, k) for k in grid.__dataclass_fields__})
    return grid


if __name__ == "__main__":
    gr = build(cache=False)
    np.savez_compressed(CACHE, **{k: getattr(gr, k) for k in gr.__dataclass_fields__})
    sb = gr.seg_bounds()
    j = np.arange(gr.G * NB) % NB
    rth = (j >= RTH0 // 15) & (j < RTH1 // 15) & gr.t15
    ovn = ~((j >= RTH0 // 15) & (j < RTH1 // 15)) & gr.t15
    rng = gr.h15 - gr.l15
    yrs = pd.DatetimeIndex(gr.days).year.values
    info = dict(
        sessions=int(gr.G), usable_sessions=int((gr.seg >= 0).sum()), excluded_sessions=int((gr.seg < 0).sum()),
        segments=len(sb), segment_sessions=[int((gr.seg == s).sum()) for s in sb],
        first_session=str(gr.days[0]), last_session=str(gr.days[-1]),
        share_minutes_with_trade=float(gr.T.mean()),
        share_minutes_with_trade_usable=float(gr.T.reshape(gr.G, NS)[gr.seg >= 0].mean()),
        median_U_by_year={int(y): float(np.nanmedian(gr.U.reshape(gr.G, NS)[yrs == y])) for y in np.unique(yrs)},
        mean_15m_range_rth_over_U=float(np.nanmean(rng[rth] / gr.U[np.flatnonzero(rth) * 15 + 14])),
        mean_15m_range_overnight_over_U=float(np.nanmean(rng[ovn] / gr.U[np.flatnonzero(ovn) * 15 + 14])),
    )
    json.dump(info, open(HERE / "data_inventory.json", "w"), indent=1)
    print(json.dumps(info, indent=1))
