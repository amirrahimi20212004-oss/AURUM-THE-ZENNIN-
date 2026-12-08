"""Canonical state foundations: baselines, rho, r, S, D, F, raw and confirmed values (prereg v1.1 §2.0-§2.3).

Pure functions. Causal by construction: a session's baseline uses only earlier INCLUDED sessions; windows use only
chain positions <= k.
"""
from __future__ import annotations

import math

import numpy as np

N_EVAL = 13
BASELINE_N = 20
BASELINE_MIN_USABLE = 15
S_WIN, D_WIN = 4, 6
S_LO, S_HI = 0.70, 1.50
D_DIR, D_BAL = 2.0, 0.5

INSUF = "insufficient_data"


def baseline(prev_bars: list[dict]) -> dict:
    """prev_bars: the bars30 dicts of the previous BASELINE_N included sessions (oldest first). Returns per-slot
    med (median ln(H/L)), sd (sample s.d. of ln(C/O)) and ok flags; has=False if fewer than BASELINE_N sessions."""
    if len(prev_bars) < BASELINE_N:
        return dict(has=False, med=np.full(N_EVAL, np.nan), sd=np.full(N_EVAL, np.nan), ok=np.zeros(N_EVAL, bool))
    med, sd, ok = np.full(N_EVAL, np.nan), np.full(N_EVAL, np.nan), np.zeros(N_EVAL, bool)
    for b in range(N_EVAL):
        lr, rr = [], []
        for pb in prev_bars:
            if pb["basic_ok"][b]:
                lr.append(math.log(pb["H"][b] / pb["L"][b]))
                rr.append(math.log(pb["C"][b] / pb["O"][b]))
        if len(lr) >= BASELINE_MIN_USABLE:
            med[b] = float(np.median(lr))
            sd[b] = float(np.std(rr, ddof=1))
            ok[b] = med[b] > 0 and sd[b] > 0
    return dict(has=True, med=med, sd=sd, ok=ok)


def bar_stats(bars: dict, base: dict, b: int) -> tuple[bool, float | None, float | None, float | None]:
    """(valid, rho, r, sigma_slot) for bar b."""
    valid = bool(base["has"] and base["ok"][b] and bars["basic_ok"][b])
    if not valid:
        return False, None, None, None
    rho = math.log(bars["H"][b] / bars["L"][b]) / base["med"][b]
    r = math.log(bars["C"][b] / bars["O"][b])
    return True, rho, r, float(base["sd"][b])


def window_S(hist: list[tuple]) -> float | None:
    """hist: chain history of (valid, rho, r, sd) up to and including k. Median rho over the last 4 positions."""
    if len(hist) < S_WIN or not all(h[0] for h in hist[-S_WIN:]):
        return None
    return float(np.median([h[1] for h in hist[-S_WIN:]]))


def window_D(hist: list[tuple]) -> float | None:
    if len(hist) < D_WIN or not all(h[0] for h in hist[-D_WIN:]):
        return None
    w = hist[-D_WIN:]
    return sum(h[2] for h in w) / math.sqrt(sum(h[3] ** 2 for h in w))


def window_F(hist: list[tuple]) -> float | None:
    if len(hist) < 2 or not (hist[-1][0] and hist[-2][0]):
        return None
    return (hist[-2][2] + hist[-1][2]) / math.sqrt(hist[-2][3] ** 2 + hist[-1][3] ** 2)


def raw_vol(S: float | None) -> str:
    if S is None:
        return INSUF
    return "contracting" if S <= S_LO else ("expanding" if S >= S_HI else "neutral")


def raw_dir(D: float | None) -> str:
    if D is None:
        return INSUF
    if D >= D_DIR:
        return "directional_up"
    if D <= -D_DIR:
        return "directional_down"
    return "balanced" if abs(D) <= D_BAL else "intermediate"


def confirm(raw_hist: list[str], conf_prev: str | None) -> str:
    """Prereg v1.1 §2.3. raw_hist: chain raw values up to k. conf_prev: confirmed at k-1 (None at chain position 0)."""
    if len(raw_hist) < 2 or conf_prev is None:
        return INSUF
    return raw_hist[-1] if raw_hist[-1] == raw_hist[-2] else conf_prev
