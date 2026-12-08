"""Preregistered signal definitions (MODEL_A/MODEL_B_SPECIFICATION.md). All causal."""
from __future__ import annotations

import numpy as np
import pandas as pd

from engine import ENTRY_FIRST, ENTRY_LAST, TICK, Market

RECLAIM_BARS = 10
CONS_FRAC = 0.35


def _rolling_any(x: np.ndarray, w: int) -> np.ndarray:
    c = np.cumsum(np.r_[0, x.astype(int)])
    i = np.arange(len(x))
    return (c[i + 1] - c[np.maximum(i + 1 - (w + 1), 0)]) > 0


def _reclaim_fixed(m: Market, si: int, level: float, side: int) -> int | None:
    """First reclaim bar for a fixed level. side=+1: low swept then close above (long)."""
    H, L, C = m.H[si], m.L[si], m.C[si]
    if np.isnan(level):
        return None
    swept = (L <= level - TICK) if side > 0 else (H >= level + TICK)
    recent = _rolling_any(swept, RECLAIM_BARS)
    trig = recent & ((C > level) if side > 0 else (C < level))
    idx = np.flatnonzero(trig)
    return int(idx[0]) if len(idx) else None


def _cons_levels(m: Market, si: int):
    hh, ll, ok = m.F["hh12"][si], m.F["ll12"][si], m.F["span_ok"][si]
    valid = (hh - ll <= CONS_FRAC * m.med20_range[si]) & (ok == 1)
    j = np.arange(390)
    q = j // 5 - 1
    hi = np.where(q >= 0, hh[np.clip(q, 0, None)], np.nan)
    lo = np.where(q >= 0, ll[np.clip(q, 0, None)], np.nan)
    v = np.where(q >= 0, valid[np.clip(q, 0, None)], False)
    return np.where(v, hi, np.nan), np.where(v, lo, np.nan)


def model_a_candidates(m: Market, variant: str, bias: np.ndarray) -> pd.DataFrame:
    rows = []
    pdh, pdl = m.prior(m.rth_high), m.prior(m.rth_low)
    for si in np.flatnonzero(m.tradeable):
        events = []  # (decision bar, dir)
        if variant in ("A1", "A4"):
            for lvl, side in ((pdl[si], 1), (m.on_low[si], 1), (pdh[si], -1), (m.on_high[si], -1)):
                r = _reclaim_fixed(m, si, lvl, side)
                if r is not None:
                    events.append((r, side))
        elif variant in ("A2", "A3"):
            chi, clo = _cons_levels(m, si)
            H, L, C = m.H[si], m.L[si], m.C[si]
            for side in (1, -1):
                lv = clo if side > 0 else chi
                if variant == "A2":
                    sweeps = np.flatnonzero(~np.isnan(lv) & ((L <= lv - TICK) if side > 0 else (H >= lv + TICK)))
                    for j in sweeps:
                        seg = C[j:j + RECLAIM_BARS + 1]
                        ok = np.flatnonzero(seg > lv[j]) if side > 0 else np.flatnonzero(seg < lv[j])
                        if len(ok):
                            events.append((int(j + ok[0]), side))
                            break
                else:
                    br = np.flatnonzero(~np.isnan(chi if side > 0 else clo) &
                                        ((C >= chi + TICK) if side > 0 else (C <= clo - TICK)))
                    if len(br):
                        events.append((int(br[0]), side))
        for dec, side in events:
            k = dec + 1
            if not (ENTRY_FIRST <= k <= ENTRY_LAST):
                continue
            if variant != "A4" and bias[si, dec] != side:
                continue
            rows.append((si, k, side))
    c = pd.DataFrame(rows, columns=["s", "k", "dir"]).drop_duplicates(["s", "k", "dir"])
    return c.sort_values(["s", "k"]).reset_index(drop=True)


def model_b_candidates(m: Market, variant: str, tol: float = 5.0) -> pd.DataFrame:
    F = m.F
    o, h, l, c, hh, ll, ok = (F[x] for x in ("open", "high", "low", "close", "hh12", "ll12", "span_ok"))
    rng = h - l
    pos = np.where(rng > 0, (c - l) / np.where(rng > 0, rng, 1), np.nan)
    q = np.arange(78)[None, :]
    window = (q >= 2) & (q <= 65)
    trade = m.tradeable[:, None]
    long_ = window & trade & (ok == 1) & (l <= ll) & (pos >= 0.6)
    short = window & trade & (ok == 1) & (h >= hh) & (pos <= 0.4)
    pv = {k: m.prior(v)[:, None] for k, v in m.vp.items()}
    pt = {k: m.prior(v)[:, None] for k, v in m.tp.items()}
    have = ~np.isnan(pv["poc"]) & ~np.isnan(pt["poc"])
    long_ &= have
    short &= have

    tol = np.broadcast_to(np.asarray(tol, float), (m.S,))[:, None] if np.ndim(tol) else tol

    def near(x, levels):
        return np.any([np.abs(x - levels[k]) <= tol for k in ("poc", "vah", "val")], axis=0)

    nb_l, nb_s = near(l, pv), near(h, pv)
    nt_l, nt_s = near(l, pt), near(h, pt)
    fa_l = (l < pv["val"]) & (c >= pv["val"]) & (c <= pv["vah"])
    fa_s = (h > pv["vah"]) & (c <= pv["vah"]) & (c >= pv["val"])
    filt = {"B-A": (1, 1), "B-B": (nb_l, nb_s), "B-Bt": (nt_l, nt_s), "B-E": (fa_l, fa_s),
            "B-F": (nb_l & fa_l, nb_s & fa_s)}[variant]
    fl = long_ & filt[0]
    fs = short & filt[1]
    rows = []
    for side, mask in ((1, fl), (-1, fs)):
        si, qq = np.nonzero(mask)
        for a, b in zip(si, qq):
            rows.append((int(a), int(5 * (b + 1)), side))
    cdf = pd.DataFrame(rows, columns=["s", "k", "dir"])
    cdf = cdf[(cdf.k >= 5) & (cdf.k <= 330)]
    return cdf.sort_values(["s", "k", "dir"]).drop_duplicates(["s", "k"]).reset_index(drop=True)


def model_b_signal_flags(m: Market, tol: float = 5.0) -> pd.DataFrame:
    """Base B-A candidates annotated with each filter flag (signal-level filter-value test)."""
    base = model_b_candidates(m, "B-A", tol)
    for v in ("B-B", "B-Bt", "B-E", "B-F"):
        f = model_b_candidates(m, v, tol)
        key = set(zip(f.s, f.k, f.dir))
        base[v] = [(a, b, d) in key for a, b, d in zip(base.s, base.k, base.dir)]
    return base


# --------------------------------------------------------------------------------------------
# v2 (interview addendum, 2026-11-08). Original definitions above are unchanged.
# --------------------------------------------------------------------------------------------
def model_a2_candidates(m: Market, variant: str, bias: np.ndarray, sh2: np.ndarray, sl2: np.ndarray) -> pd.DataFrame:
    """AV2-S: SHORT-ONLY sweep-and-reclaim of a sweepable high (prior-day RTH high, overnight high, or 60-min
    consolidation high) that lies inside the current 15m swing range [SL2, SH2] at decision time.
    AV2-SD: AV2-S and 15m swing bias DOWN. The QQQ options-level condition is NOT implemented (BLOCKED)."""
    rows = []
    pdh = m.prior(m.rth_high)
    for si in np.flatnonzero(m.tradeable):
        events = []
        for lvl in (pdh[si], m.on_high[si]):
            r = _reclaim_fixed(m, si, lvl, -1)
            if r is not None:
                events.append((r, lvl))
        chi, _ = _cons_levels(m, si)
        H, C = m.H[si], m.C[si]
        for j in np.flatnonzero(~np.isnan(chi) & (H >= chi + TICK)):
            ok = np.flatnonzero(C[j:j + RECLAIM_BARS + 1] < chi[j])
            if len(ok):
                events.append((int(j + ok[0]), chi[j]))
                break
        for dec, lvl in events:
            k = dec + 1
            if not (ENTRY_FIRST <= k <= ENTRY_LAST):
                continue
            if not (sl2[si, dec] <= lvl <= sh2[si, dec]):
                continue
            if variant == "AV2-SD" and bias[si, dec] != -1:
                continue
            rows.append((si, k, -1))
    c = pd.DataFrame(rows, columns=["s", "k", "dir"]).drop_duplicates(["s", "k"])
    return c.sort_values(["s", "k"]).reset_index(drop=True)


def model_b2_candidates(m: Market, level: str) -> pd.DataFrame:
    """Failed auctions on 5m RTH bars closing 09:45-15:00 (no 60-min-extreme or candle-shape condition).
    level='VA': trades beyond prior-day volume VAL (VAH) and closes back inside the value area -> long (short).
    level='PD': trades beyond prior-day RTH low (high) and closes back inside the prior range -> long (short).
    Order-flow / absorption confirmation is NOT implemented (BLOCKED)."""
    F = m.F
    h, l, c = F["high"], F["low"], F["close"]
    q = np.arange(78)[None, :]
    base = (q >= 2) & (q <= 65) & m.tradeable[:, None]
    vah, val = m.prior(m.vp["vah"])[:, None], m.prior(m.vp["val"])[:, None]
    pdh, pdl = m.prior(m.rth_high)[:, None], m.prior(m.rth_low)[:, None]
    have = ~np.isnan(vah) & ~np.isnan(pdh)
    base &= have
    if level == "VA":
        lo = base & (l < val) & (c >= val) & (c <= vah)
        sh = base & (h > vah) & (c <= vah) & (c >= val)
    else:
        lo = base & (l < pdl) & (c >= pdl)
        sh = base & (h > pdh) & (c <= pdh)
    rows = [(int(a), int(5 * (b + 1)), side) for side, mask in ((1, lo), (-1, sh)) for a, b in zip(*np.nonzero(mask))]
    d = pd.DataFrame(rows, columns=["s", "k", "dir"])
    d = d[(d.k >= ENTRY_FIRST) & (d.k <= ENTRY_LAST)]
    return d.sort_values(["s", "k", "dir"]).drop_duplicates(["s", "k"]).reset_index(drop=True)
