"""F1/F2 measurement library — book reconstruction, OFI, decision-time features, sweep detection, targets.

Implements F1F2_FROZEN_READY_SPEC.md §3, §4, §7.1–7.4 exactly. Contains NO hypothesis test and NO P&L: the primary
statistics, cross-fitting, negative controls and the executable simulation live in `f1f2_final.py`, which refuses
market data without an owner unlock. Stage A (`stage_a.py`) imports only this module.

Conventions: all times are int64 ns UTC on Databento's `ts_recv` clock. "before t" = ts_recv < t (strict, causal
predictors); "prevailing at tau" = last state with ts_recv <= tau (targets, fills).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

F_LAST, F_TOB, F_SNAPSHOT, F_MBP, F_BAD_TS_RECV, F_MAYBE_BAD_BOOK = 128, 64, 32, 16, 8, 4
UNDEF_PRICE = 2 ** 63 - 1
TICK = 0.25
NS = 1_000_000_000
L_NS = 250_000_000                      # base latency 0.25 s
H_S = 60                                # primary horizon
GRID_FIRST_S, GRID_LAST_S, GRID_STEP_S = 1800, 23270, 10     # 10:00:00 .. 15:57:50 ET
END_S = 23340                           # 15:59:00 ET: every target/exit must end by here
SESSION_S = 23400                       # 09:30-16:00
GAP_S, BAD_PAD_S = 5, 5
NORM_S = 1800                           # 30-min normalisers / thresholds
ET = "America/New_York"


def session_t0(date: str) -> int:
    return int(pd.Timestamp(f"{date} 09:30", tz=ET).tz_convert("UTC").value)


def grid(t0: int) -> np.ndarray:
    return t0 + NS * np.arange(GRID_FIRST_S, GRID_LAST_S + 1, GRID_STEP_S, dtype=np.int64)


def load_dbn(path) -> dict:
    import databento as db
    a = db.DBNStore.from_file(str(path)).to_ndarray()
    return {k: a[k] for k in ("ts_recv", "ts_event", "action", "side", "price", "size", "flags", "instrument_id",
                              "bid_px_00", "ask_px_00", "bid_sz_00", "ask_sz_00")}


def _merge(a, b):
    if len(a) == 0:
        return np.zeros(0, np.int64), np.zeros(0, np.int64)
    o = np.argsort(a, kind="stable"); a, b = a[o], b[o]
    A, Bv = [a[0]], [b[0]]
    for x, y in zip(a[1:], b[1:]):
        if x <= Bv[-1]:
            Bv[-1] = max(Bv[-1], y)
        else:
            A.append(x); Bv.append(y)
    return np.array(A, np.int64), np.array(Bv, np.int64)


@dataclass
class Session:
    date: str
    t0: int
    provenance: str                      # "synthetic" or "market"
    st_ts: np.ndarray = None
    bid: np.ndarray = None
    ask: np.ndarray = None
    bsz: np.ndarray = None
    asz: np.ndarray = None
    valid: np.ndarray = None
    tr_ts: np.ndarray = None
    tr_sz: np.ndarray = None
    tr_sgn: np.ndarray = None
    bad_a: np.ndarray = None
    bad_b: np.ndarray = None
    diag: dict = field(default_factory=dict)

    # ------------------------------------------------------------------ construction (§3)
    @classmethod
    def from_records(cls, rec: dict, date: str, provenance: str) -> "Session":
        s = cls(date=date, t0=session_t0(date), provenance=provenance)
        ts = np.asarray(rec["ts_recv"]).astype(np.int64)
        flags = np.asarray(rec["flags"]).astype(np.int64)
        n0 = len(ts)
        keep = (flags & F_BAD_TS_RECV) == 0
        s.diag["records"] = int(n0); s.diag["bad_ts_recv_dropped"] = int((~keep).sum())
        ts = ts[keep]
        if len(ts) and np.any(np.diff(ts) < 0):
            raise ValueError("records not sorted by ts_recv")
        g = lambda k: np.asarray(rec[k])[keep]
        inst = np.unique(g("instrument_id").astype(np.int64))
        s.diag["instrument_ids"] = inst.tolist()
        if len(inst) > 1:
            raise ValueError(f"contract roll / multiple instruments in session {date}: {inst.tolist()}")
        before = ts < s.t0
        s.diag["records_before_0930_dropped"] = int(before.sum())
        sel = ~before
        ts = ts[sel]; fl = flags[keep][sel]
        act = g("action").astype("U1")[sel]; side = g("side").astype("U1")[sel]
        size = g("size").astype(np.int64)[sel]
        bp = g("bid_px_00").astype(np.int64)[sel]; ap = g("ask_px_00").astype(np.int64)[sel]
        bs = g("bid_sz_00").astype(np.int64)[sel]; as_ = g("ask_sz_00").astype(np.int64)[sel]
        last = (fl & F_LAST) != 0
        s.st_ts = ts[last]
        sbp, sap = bp[last], ap[last]
        s.bsz, s.asz = bs[last].astype(float), as_[last].astype(float)
        defined = (sbp != UNDEF_PRICE) & (sap != UNDEF_PRICE)
        s.bid = np.where(defined, sbp, 0) / 1e9
        s.ask = np.where(defined, sap, 0) / 1e9
        s.valid = defined & (s.ask > s.bid) & (s.bsz > 0) & (s.asz > 0)
        tr = act == "T"
        s.tr_ts, s.tr_sz = ts[tr], size[tr].astype(float)
        s.tr_sgn = np.where(side[tr] == "B", 1.0, np.where(side[tr] == "A", -1.0, 0.0))
        s.diag["states"] = int(len(s.st_ts)); s.diag["valid_state_share"] = float(s.valid.mean()) if len(s.valid) else 0.0
        s.diag["trades"] = int(tr.sum())
        s.diag["unsigned_trade_volume_share"] = float(s.tr_sz[s.tr_sgn == 0].sum() / max(s.tr_sz.sum(), 1))
        # ---- invalid intervals: flagged records / book clears, invalid states, data gaps
        A, Bv = [], []
        vts = s.st_ts[s.valid]
        nxt_valid = lambda t: vts[np.searchsorted(vts, t, "right")] if np.searchsorted(vts, t, "right") < len(vts) else s.t0 + SESSION_S * NS
        flagged = ((fl & F_MAYBE_BAD_BOOK) != 0) | (act == "R")
        s.diag["maybe_bad_or_clear_records"] = int(flagged.sum())
        for t in ts[flagged]:
            A.append(t); Bv.append(nxt_valid(t) + BAD_PAD_S * NS)
        for t in s.st_ts[~s.valid]:
            A.append(t); Bv.append(nxt_valid(t))
        end = s.t0 + SESSION_S * NS
        edges = np.r_[s.t0, ts, end] if len(ts) else np.array([s.t0, end])
        gaps = np.flatnonzero(np.diff(edges) > GAP_S * NS)
        s.diag["gaps_over_5s"] = int(len(gaps))
        s.diag["gap_seconds_total"] = float(np.sum(np.diff(edges)[gaps]) / NS) if len(gaps) else 0.0
        for i in gaps:
            A.append(edges[i]); Bv.append(edges[i + 1])
        s.bad_a, s.bad_b = _merge(np.array(A, np.int64), np.array(Bv, np.int64))
        s._prep()
        return s

    def _prep(self):
        v = np.flatnonzero(self.valid)
        self._v = v
        if len(v) >= 2:
            i0, i1 = v[:-1], v[1:]
            b0, b1, a0, a1 = self.bid[i0], self.bid[i1], self.ask[i0], self.ask[i1]
            q0b, q1b, q0a, q1a = self.bsz[i0], self.bsz[i1], self.asz[i0], self.asz[i1]
            e = (np.where(b1 >= b0, q1b, 0) - np.where(b1 <= b0, q0b, 0)
                 - np.where(a1 <= a0, q1a, 0) + np.where(a1 >= a0, q0a, 0))
            e = np.where(i1 - i0 > 1, 0.0, e)          # pair spanning an invalid state contributes 0 (interval flagged)
            self.pair_ts = self.st_ts[i1]
            self.e = e.astype(float)
        else:
            self.pair_ts, self.e = np.zeros(0, np.int64), np.zeros(0)
        self._ce = np.r_[0.0, np.cumsum(self.e)]
        self._ctr = np.r_[0.0, np.cumsum(self.tr_sgn * self.tr_sz)]
        vt = self.st_ts[v]
        self._vt = vt
        dep = (self.bsz[v] + self.asz[v]) / 2
        hs = (self.ask[v] - self.bid[v]) / 2
        dt = np.diff(vt).astype(float)
        self._dep, self._hs = dep, hs
        self._cdep = np.r_[0.0, np.cumsum(dep[:-1] * dt)] if len(v) else np.zeros(1)
        self._chs = np.r_[0.0, np.cumsum(hs[:-1] * dt)] if len(v) else np.zeros(1)
        marks = self.t0 + NS * GRID_STEP_S * np.arange(SESSION_S // GRID_STEP_S + 1, dtype=np.int64)
        i, ok = self.state_before(marks)
        self._mark_mid = np.where(ok, (self.bid[i] + self.ask[i]) / 2, np.nan)

    # ------------------------------------------------------------------ lookups
    def state_before(self, t):
        """Last state with ts_recv < t (strict). Returns (index, book valid)."""
        t = np.asarray(t, np.int64)
        i = np.searchsorted(self.st_ts, t, "left") - 1
        ok = i >= 0
        ok = ok & self.valid[np.clip(i, 0, None)] if len(self.st_ts) else np.zeros_like(t, bool)
        return np.clip(i, 0, None), ok

    def state_at(self, t):
        """State prevailing at t (last with ts_recv <= t)."""
        t = np.asarray(t, np.int64)
        i = np.searchsorted(self.st_ts, t, "right") - 1
        ok = i >= 0
        ok = ok & self.valid[np.clip(i, 0, None)] if len(self.st_ts) else np.zeros_like(t, bool)
        return np.clip(i, 0, None), ok

    def clear(self, a, b):
        """True where [a, b] intersects no invalid interval."""
        a = np.asarray(a, np.int64); b = np.asarray(b, np.int64)
        if len(self.bad_a) == 0:
            return np.ones(a.shape, bool)
        j = np.searchsorted(self.bad_b, a, "left")
        jj = np.clip(j, 0, len(self.bad_a) - 1)
        return (j >= len(self.bad_a)) | (self.bad_a[jj] > b)

    def ofi(self, t, w_s):
        """Raw CKS OFI summed over pairs with t - W <= ts_recv < t."""
        t = np.asarray(t, np.int64)
        return self._ce[np.searchsorted(self.pair_ts, t, "left")] - self._ce[np.searchsorted(self.pair_ts, t - w_s * NS, "left")]

    def tsv(self, t, w_s):
        t = np.asarray(t, np.int64)
        return self._ctr[np.searchsorted(self.tr_ts, t, "left")] - self._ctr[np.searchsorted(self.tr_ts, t - w_s * NS, "left")]

    def _twmean(self, cum, val, t, w_s):
        """Time-weighted mean of a step function of valid states over [t - W, t)."""
        def integ(x):
            j = np.searchsorted(self._vt, x, "right") - 1
            jj = np.clip(j, 0, None)
            return np.where(j >= 0, cum[jj] + val[jj] * (x - self._vt[jj]), 0.0)
        t = np.asarray(t, np.int64)
        return (integ(t) - integ(t - w_s * NS)) / (w_s * NS)

    def s10(self, t):
        """SD of 10-s mid increments over the 180 marks in [t - 1800 s, t); marks use states before each mark."""
        t = np.asarray(t, np.int64)
        K = (t - self.t0) // (GRID_STEP_S * NS)
        out = np.full(t.shape, np.nan)
        inc = np.diff(self._mark_mid)
        for n, k in enumerate(np.atleast_1d(K)):
            if k >= 180:
                x = inc[k - 180:k]
                x = x[~np.isnan(x)]
                if len(x) >= 150:
                    out.flat[n] = x.std(ddof=1)
        return out


# ------------------------------------------------------------------ F1 decision-time features (§4.1–4.5)
def features(S: Session, t) -> pd.DataFrame:
    t = np.asarray(t, np.int64)
    mid_b = lambda x: (lambda i, ok: np.where(ok, (S.bid[i] + S.ask[i]) / 2, np.nan))(*S.state_before(x))
    i, ok = S.state_before(t)
    s10 = S.s10(t)
    D = S._twmean(S._cdep, S._dep, t, NORM_S)
    hs30 = S._twmean(S._chs, S._hs, t, NORM_S)
    m0, m10, m60, m300 = mid_b(t), mid_b(t - 10 * NS), mid_b(t - 60 * NS), mid_b(t - 300 * NS)
    f = pd.DataFrame({"t": t})
    f["r10"] = (m0 - m10) / s10
    f["r60b"] = (m10 - m60) / (s10 * math.sqrt(5))
    f["r300b"] = (m60 - m300) / (s10 * math.sqrt(24))
    f["s60"] = s10 * math.sqrt(6)
    f["log_s60"] = np.log(f["s60"])
    f["spread_ticks"] = np.where(ok, (S.ask[i] - S.bid[i]) / TICK, np.nan)
    f["half_spread"] = np.where(ok, (S.ask[i] - S.bid[i]) / 2, np.nan)
    f["hs30"] = hs30
    f["D"] = D
    f["log_D"] = np.log(np.where(D > 0, D, np.nan))
    f["tod"] = np.clip((t - S.t0 - GRID_FIRST_S * NS) // (3600 * NS), 0, 5)
    f["ofi60"] = S.ofi(t, 60) / D
    f["ofi10"] = S.ofi(t, 10) / D
    f["qi"] = np.where(ok, (S.bsz[i] - S.asz[i]) / (S.bsz[i] + S.asz[i]), np.nan)
    f["tsv60"] = S.tsv(t, 60) / D
    f["valid"] = (ok & S.clear(t - 300 * NS, t + 2 * L_NS + H_S * NS) & np.isfinite(s10) & (s10 > 0) & (D > 0)
                  & (t - S.t0 >= GRID_FIRST_S * NS) & (t + 2 * L_NS + H_S * NS <= S.t0 + END_S * NS)
                  & np.isfinite(f[["r10", "r60b", "r300b"]].values).all(1))
    return f


B1_COLS = ["r10", "r60b", "r300b", "log_s60", "spread_ticks", "log_D"]


def b1_matrix(f: pd.DataFrame) -> np.ndarray:
    D = np.eye(6)[f["tod"].astype(int).values][:, 1:]
    return np.column_stack([np.ones(len(f)), f[B1_COLS].values, D])


def targets(S: Session, t, h_s=H_S, lat=L_NS) -> pd.DataFrame:
    """OUTCOME side (§4.4, §6.1): mid change from t+L to t+L+h and executable prices. Not a test statistic."""
    t = np.asarray(t, np.int64)
    ie, oke = S.state_at(t + lat)
    ix, okx = S.state_at(t + 2 * lat + h_s * NS)
    i1, ok1 = S.state_at(t + lat + h_s * NS)
    g = pd.DataFrame({"t": t})
    g["mid_entry"] = np.where(oke, (S.bid[ie] + S.ask[ie]) / 2, np.nan)
    g["mid_h"] = np.where(ok1, (S.bid[i1] + S.ask[i1]) / 2, np.nan)
    g["y_pts"] = g["mid_h"] - g["mid_entry"]
    g["ask_entry"], g["bid_entry"] = np.where(oke, S.ask[ie], np.nan), np.where(oke, S.bid[ie], np.nan)
    g["entry_state_ts"] = S.st_ts[ie]
    g["bid_exit"], g["ask_exit"] = np.where(okx, S.bid[ix], np.nan), np.where(okx, S.ask[ix], np.nan)
    g["ok"] = oke & okx & ok1
    return g


# ------------------------------------------------------------------ F2 sweep detection (§7.1–7.4)
def sweeps(S: Session) -> pd.DataFrame:
    """Confirmed sweep events with decision-time features. Uses only records with ts_recv < decision times."""
    nsec = SESSION_S
    sec = (S.tr_ts - S.t0) // NS
    m = (sec >= 0) & (sec < nsec)
    Vb = np.bincount(sec[m], weights=np.where(S.tr_sgn[m] > 0, S.tr_sz[m], 0), minlength=nsec)[:nsec]
    Vs = np.bincount(sec[m], weights=np.where(S.tr_sgn[m] < 0, S.tr_sz[m], 0), minlength=nsec)[:nsec]
    bounds = S.t0 + NS * np.arange(nsec + 1, dtype=np.int64)      # end of second k = bounds[k+1]
    ib, okb = S.state_before(bounds)
    ask_end, bid_end = np.where(okb, S.ask[ib], np.nan), np.where(okb, S.bid[ib], np.nan)
    rows, k = [], NORM_S
    while k < nsec - 1:
        dbuy = ask_end[k + 1] - ask_end[k]          # ask at end of k minus ask at end of k-1
        dsel = bid_end[k] - bid_end[k + 1]
        cb, cs = dbuy >= 4 * TICK, dsel >= 4 * TICK
        if not (cb or cs):
            k += 1; continue
        Q = max(np.percentile(np.r_[Vb[k - NORM_S:k], Vs[k - NORM_S:k]], 99), 1.0)
        buy, sell = cb and Vb[k] >= Q, cs and Vs[k] >= Q
        if buy == sell:
            k += 1; continue
        d = 1 if buy else -1
        t = int(bounds[k + 1]); tc = t + 2 * NS
        if tc + 2 * L_NS + H_S * NS > S.t0 + END_S * NS:
            break
        ipre, okpre = S.state_before(np.array([bounds[k]]))
        ic, okc = S.state_before(np.array([tc]))
        it, okt = S.state_before(np.array([t]))
        ipre, ic, it = ipre[0], ic[0], it[0]
        ok = bool(okpre[0] and okc[0] and okt[0] and S.clear(np.array([t - 300 * NS]), np.array([tc + 2 * L_NS + H_S * NS]))[0])
        pre_sz = S.asz[ipre] if d > 0 else S.bsz[ipre]
        post_sz = S.asz[ic] if d > 0 else S.bsz[ic]
        disp = dbuy if d > 0 else dsel
        mid_c, mid_t = (S.bid[ic] + S.ask[ic]) / 2, (S.bid[it] + S.ask[it]) / 2
        rows.append(dict(k=k, t=t, tc=tc, dir=d, V=float(Vb[k] if d > 0 else Vs[k]), Q=float(Q), disp_ticks=disp / TICK,
                         RR=post_sz / pre_sz if pre_sz > 0 else np.nan, R2=d * (mid_c - mid_t) / disp,
                         spread_tc=(S.ask[ic] - S.bid[ic]) / TICK, valid=ok))
        k += 63                                       # refractory: next detection after t_c + 2L + 60 s
    ev = pd.DataFrame(rows, columns=["k", "t", "tc", "dir", "V", "Q", "disp_ticks", "RR", "R2", "spread_tc", "valid"])
    if len(ev):
        f = features(S, ev.tc.values)
        for c in ["ofi60"] + B1_COLS + ["tod", "s60", "half_spread", "hs30"]:
            ev[c] = f[c].values
        ev["valid"] = ev["valid"] & np.isfinite(ev[["ofi60"] + B1_COLS + ["s60"]].values).all(1) & np.isfinite(ev.RR) & (ev.RR > 0)
    return ev


def sweep_targets(S: Session, ev: pd.DataFrame) -> pd.DataFrame:
    """OUTCOME side for F2: signed mid change from t_c+L to t_c+L+60 s and executable prices."""
    g = targets(S, ev.tc.values)
    g["y_signed"] = ev["dir"].values * g["y_pts"].values
    return g
