"""TPI Stage II footprint measurements (STAGE_II_SPEC.md section 4). LOCKED: this module never opens a market-data
file. `open_orderflow` refuses unless an owner approval file exists (none has been created; execution is not
authorised). Every function below is pure and is exercised only by synthetic tests.

Trade arrays: ts (int64 ns, ts_recv order), px (float), sz (float), side ('B' buy aggressor, 'A' sell aggressor, 'N').
Book arrays: ts, bid, ask, bid_sz, ask_sz (state prevailing from ts).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

TICK = 0.25
APPROVAL = Path(__file__).resolve().parent / "APPROVAL_STAGE_II_EXECUTION.json"
NS = 1_000_000_000


def open_orderflow(path):
    if not APPROVAL.exists():
        raise PermissionError("Stage II execution is not authorised: no approval file; order-flow files may not be read")
    raise PermissionError("approval file present but execution loader intentionally not implemented in the design stage")


def exit_side(direction: int) -> str:
    """direction = exit direction (+1 buy, -1 sell). Returns the aggressor code."""
    return "B" if direction == 1 else "A"


def aggressive_volume(ts, side, sz, t0, t1, direction):
    m = (ts >= t0) & (ts < t1) & (side == exit_side(direction))
    return float(sz[m].sum())


def t_cross(ts, px, bar_t0, bar_t1, L, side):
    """First trade in the index bar at or beyond L - 1 tick on the exit side (upside failure: px <= L - tick)."""
    m = (ts >= bar_t0) & (ts < bar_t1)
    hit = (px <= L - TICK) if side == 1 else (px >= L + TICK)
    idx = np.flatnonzero(m & hit)
    return int(ts[idx[0]]) if len(idx) else None


def delta1(a_exit, expected):
    return float(np.log((a_exit + 1.0) / (expected + 1.0)))


def mid_change_ticks(bts, bid, ask, t0, t1, direction):
    """Signed change of the prevailing mid from t0 to t1, in ticks, in the exit direction."""
    def mid_at(t):
        i = np.searchsorted(bts, t, side="right") - 1
        return np.nan if i < 0 else (bid[i] + ask[i]) / 2
    return float(direction * (mid_at(t1) - mid_at(t0)) / TICK)


def omm_features(dmid_ticks, band, log_base_rate):
    """Frozen ordinary-movement-model design row: signed-move bins (<=-4..>=+4), |move|, time band dummies, baseline."""
    b = int(np.clip(np.round(dmid_ticks), -4, 4))
    bins = [1.0 if b == k else 0.0 for k in range(-4, 5)]
    bands = [1.0 if band == x else 0.0 for x in ("B_1100_1359", "C_1400_1559")]
    return np.array(bins + [abs(dmid_ticks)] + bands + [log_base_rate])


def spread_share_gt1(bts, bid, ask, t0, t1):
    """Time share of [t0, t1) with spread > 1 tick (state-prevailing, time-weighted)."""
    i0 = max(np.searchsorted(bts, t0, side="right") - 1, 0)
    pts = np.r_[t0, bts[(bts > t0) & (bts < t1)], t1]
    idx = np.r_[i0, np.flatnonzero((bts > t0) & (bts < t1))]
    dur = np.diff(pts).astype(float)
    wide = (ask[idx] - bid[idx]) > TICK + 1e-9
    return float((dur * wide).sum() / dur.sum()) if dur.sum() > 0 else np.nan


def min_hit_side_size(bts, bid_sz, ask_sz, t0, t1, direction):
    """Minimum displayed best size on the side the exit flow hits (sell exits hit the bid)."""
    m = (bts >= t0) & (bts < t1)
    s = bid_sz if direction == -1 else ask_sz
    return float(s[m].min()) if m.any() else np.nan


def localisation_log_ratio(ts, px, side_code, sz, bts, bid, ask, t0, t1, zones, direction):
    """log of (exit-direction aggressive volume per tick-second at zone prices) / (same at non-zone prices traversed).
    zones: list of (lo, hi) price intervals. Time at a price = time the prevailing mid (rounded to tick) sat there."""
    pts = np.r_[t0, bts[(bts > t0) & (bts < t1)], t1]
    i0 = max(np.searchsorted(bts, t0, side="right") - 1, 0)
    idx = np.r_[i0, np.flatnonzero((bts > t0) & (bts < t1))]
    mids = np.round(((bid[idx] + ask[idx]) / 2) / TICK) * TICK
    dur = np.diff(pts).astype(float) / NS
    inz = lambda p: any(lo - 1e-9 <= p <= hi + 1e-9 for lo, hi in zones)
    tz = sum(d for d, mm in zip(dur, mids) if inz(mm))
    tn = sum(d for d, mm in zip(dur, mids) if not inz(mm))
    m = (ts >= t0) & (ts < t1) & (side_code == exit_side(direction))
    vz = sum(s for p, s in zip(px[m], sz[m]) if inz(p))
    vn = sum(s for p, s in zip(px[m], sz[m]) if not inz(p))
    if tz <= 0 or tn <= 0:
        return np.nan
    return float(np.log(((vz + 1) / tz) / ((vn + 1) / tn)))


def zones_for(L, side, breach_bar_extreme, u30):
    """Frozen candidate invalidation zones (upside shown; downside mirrored)."""
    t = 2 * TICK
    if side == 1:
        return [(L - t, L), (breach_bar_extreme - t, breach_bar_extreme + t), (L - 0.5 * u30 - t, L - 0.5 * u30 + t)]
    return [(L, L + t), (breach_bar_extreme - t, breach_bar_extreme + t), (L + 0.5 * u30 - t, L + 0.5 * u30 + t)]
