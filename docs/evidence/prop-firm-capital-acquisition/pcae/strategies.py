"""Pre-registered strategies S0-S3 (STRATEGY_PREREGISTRATION.md) on NQ.F 1-minute bars.

Bar-based, next-bar-open entries, stop-first on ambiguous bars, MNQ costs in index points.
Each trade records gross/net points, risk (R in points), net R, and its MAE/MFE in R, so the
account engine can replay real floating-loss paths.
"""

from __future__ import annotations

import math
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "us100-lse-proxy-screen"))

TICK = 0.25
COMMISSION = 0.62  # MNQ ~ $1.24 round trip / $2 per point
SPLITS = (("discovery", date(1900, 1, 1), date(2021, 12, 31)), ("validation", date(2022, 1, 1), date(2023, 12, 31)),
          ("holdout", date(2024, 1, 1), date(2026, 9, 30)))


@dataclass
class Trade:
    strategy: str
    date: str
    split: str
    direction: int
    entry_minute: int
    entry_ref: float
    entry_fill: float
    stop: float
    target: float | None
    exit_minute: int
    exit_ref: float
    exit_fill: float
    exit_reason: str
    r_points: float
    gross_points: float
    net_points: float
    net_r: float
    mae_r: float
    mfe_r: float
    ambiguous: bool


def split_of(d: date) -> str:
    return next(n for n, a, b in SPLITS if a <= d <= b)


def load_sessions(candles: Path):
    import lse_screen as L  # reuse the audited NQ.F loader and session builder

    k = L.load_candles(candles)
    audit = L.audit_candles(k)
    if not audit["passed"]:
        raise SystemExit(f"NQ.F audit failed: {audit['problems']}")
    sessions = [s for s in L.build_bar_sessions(k) if s.eligible]
    # V20: mean RTH range of the previous 20 eligible sessions (known before the session opens)
    rngs: list[float] = []
    for s in sessions:
        s.V = float(np.mean(rngs[-20:])) if len(rngs) >= 20 else None
        rngs.append(s.rng)
    return sessions, audit


def _walk(bars, i0: int, d: int, entry_fill: float, stop: float, target: float | None, cm: float):
    """From entry bar i0 to exit. Returns (exit_minute, exit_ref, exit_fill, reason, mae_pts, mfe_pts, ambiguous)."""
    mae = mfe = 0.0
    for j in range(i0, len(bars)):
        b = bars[j]
        if b.m >= 955:
            return b.m, b.bo, b.bo - d * TICK * cm, "time", mae, mfe, False
        lo_move = (b.bl - entry_fill) * d if d > 0 else (entry_fill - b.bh)
        hi_move = (b.bh - entry_fill) * d if d > 0 else (entry_fill - b.bl)
        stop_hit = b.bl <= stop if d > 0 else b.bh >= stop
        tgt_hit = target is not None and (b.bh >= target + TICK if d > 0 else b.bl <= target - TICK)
        if stop_hit:
            ref = min(b.bo, stop) if d > 0 else max(b.bo, stop)
            mae = min(mae, (ref - entry_fill) * d)
            return b.m, ref, ref - d * 2 * TICK * cm, "stop", mae, max(mfe, hi_move if not tgt_hit else mfe), bool(tgt_hit)
        mae, mfe = min(mae, lo_move), max(mfe, hi_move)
        if tgt_hit:
            return b.m, target, target, "target", mae, mfe, False
    b = bars[-1]
    return b.m, b.bc, b.bc - d * TICK * cm, "session_end", mae, mfe, False


def _trade(name, s, bars, i_sig, d, stop_fn, target_r, cm, min_r_frac=0.0):
    if i_sig + 1 >= len(bars):
        return None
    eb = bars[i_sig + 1]
    if eb.m >= 955:
        return None
    entry_fill = eb.bo + d * TICK * cm
    stop = stop_fn(entry_fill)
    r_pts = (entry_fill - stop) * d
    if r_pts <= 0 or r_pts < min_r_frac * entry_fill:
        return None
    target = entry_fill + d * target_r * r_pts if target_r else None
    m, ref, fill, why, mae, mfe, amb = _walk(bars, i_sig + 1, d, entry_fill, stop, target, cm)
    gross = (ref - eb.bo) * d
    net = (fill - entry_fill) * d - COMMISSION * cm
    return Trade(name, s.d.isoformat(), split_of(s.d), d, eb.m, eb.bo, entry_fill, stop, target, m, ref, fill, why,
                 r_pts, gross, net, net / r_pts, mae / r_pts, mfe / r_pts, amb)


def s1_orb30(s, cm=1.0):
    bars = s.bars
    orb = [b for b in bars if 570 <= b.m <= 599]
    if not orb:
        return None
    hi, lo = max(b.bh for b in orb), min(b.bl for b in orb)
    if hi - lo < 0.001 * orb[0].bo:
        return None
    for i, b in enumerate(bars):
        if 600 <= b.m <= 719:
            if b.bc > hi:
                return _trade("S1_ORB30_EOD", s, bars, i, 1, lambda e: lo, None, cm)
            if b.bc < lo:
                return _trade("S1_ORB30_EOD", s, bars, i, -1, lambda e: hi, None, cm)
    return None


def s2_orb15(s, cm=1.0):
    bars = s.bars
    orb = [b for b in bars if 570 <= b.m <= 584]
    if not orb:
        return None
    hi, lo = max(b.bh for b in orb), min(b.bl for b in orb)
    mid = (hi + lo) / 2
    for i, b in enumerate(bars):
        if 585 <= b.m <= 659:
            if b.bc > hi:
                return _trade("S2_ORB15_2R", s, bars, i, 1, lambda e: mid, 2.0, cm, 0.0005)
            if b.bc < lo:
                return _trade("S2_ORB15_2R", s, bars, i, -1, lambda e: mid, 2.0, cm, 0.0005)
    return None


def s3_imom(s, cm=1.0):
    if s.V is None:
        return None
    bars = s.bars
    first = [b for b in bars if b.m >= 570]
    early = [b for b in bars if b.m <= 599]
    if not first or not early or first[0].m != 570:
        return None
    move = early[-1].bc - first[0].bo
    if abs(move) < 0.1 * s.V:
        return None
    d = 1 if move > 0 else -1
    idx = next((i for i, b in enumerate(bars) if b.m >= 930), None)
    if idx is None or idx == 0:
        return None
    # entry at the open of the first bar at/after 15:30 == "signal" on the bar before it
    return _trade("S3_IMOM", s, bars, idx - 1, d, lambda e: e - d * 0.15 * s.V, None, cm)


def s0_random(s, rng: np.random.Generator, cm=1.0):
    bars = s.bars
    orb = [b for b in bars if 570 <= b.m <= 599]
    cand = [i for i, b in enumerate(bars) if 600 <= b.m <= 719]
    if not orb or not cand:
        return None
    width = max(b.bh for b in orb) - min(b.bl for b in orb)
    if width < 0.001 * orb[0].bo:
        return None
    i = cand[int(rng.integers(len(cand)))]
    d = 1 if rng.random() < 0.5 else -1
    return _trade("S0_RANDOM", s, bars, i, d, lambda e: e - d * width, None, cm)


STRATEGIES = {"S1_ORB30_EOD": s1_orb30, "S2_ORB15_2R": s2_orb15, "S3_IMOM": s3_imom}


def run_all(sessions, cm: float = 1.0) -> dict[str, list[Trade]]:
    out = {}
    for name, fn in STRATEGIES.items():
        out[name] = [t for t in (fn(s, cm) for s in sessions) if t is not None]
    return out


def null_totals(sessions, n: int = 1000, seed: int = 912, cm: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    tot = np.zeros(n)
    for k in range(n):
        tot[k] = sum(t.net_r for t in (s0_random(s, rng, cm) for s in sessions) if t is not None)
    return tot


def stationary_bootstrap_p(x: Sequence[float], mean_block: int = 5, n: int = 10_000, seed: int = 912) -> float | None:
    x = np.asarray(x, dtype=float)
    T = len(x)
    if T < 2:
        return None
    rng = np.random.default_rng(seed)
    idx = np.empty((n, T), dtype=np.int64)
    idx[:, 0] = rng.integers(0, T, n)
    new = rng.random((n, T)) < 1 / mean_block
    starts = rng.integers(0, T, (n, T))
    for t in range(1, T):
        idx[:, t] = np.where(new[:, t], starts[:, t], (idx[:, t - 1] + 1) % T)
    return float((x[idx].mean(axis=1) <= 0).mean())


def stats(trades: Sequence[Trade]) -> dict[str, float]:
    if not trades:
        return {"n": 0}
    r = np.array([t.net_r for t in trades])
    g = np.array([t.gross_points / t.r_points for t in trades])
    wins, losses = r[r > 0], r[r < 0]
    return {"n": len(r), "mean_net_r": float(r.mean()), "total_net_r": float(r.sum()),
            "mean_gross_r": float(g.mean()), "win_rate": float((r > 0).mean()),
            "avg_win_r": float(wins.mean()) if len(wins) else 0.0, "avg_loss_r": float(losses.mean()) if len(losses) else 0.0,
            "profit_factor": float(wins.sum() / -losses.sum()) if len(losses) else math.inf,
            "sd_r": float(r.std(ddof=1)) if len(r) > 1 else 0.0,
            "median_r_points": float(np.median([t.r_points for t in trades])),
            "mean_net_points": float(np.mean([t.net_points for t in trades]))}


def to_dicts(trades: Sequence[Trade]) -> list[dict]:
    return [asdict(t) for t in trades]
