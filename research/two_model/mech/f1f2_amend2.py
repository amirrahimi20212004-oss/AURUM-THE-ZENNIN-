"""F1/F2 Amendment 2 (prospective) — causal executable trading evaluation. LOCKED like f1f2_final.

Replaces, for the PRIMARY trading endpoints F1-E/F2-E only, the frozen cross-session cross-fitting and the
future-conditioned validity filter. Frozen predictive endpoints (F1-P, F2a, F2b-P) are untouched; f1f2.py and
f1f2_final.py are byte-identical to the freeze. See F1F2_AMENDMENT_2.md.

Causal rules:
  * Training: forecast for session i is fitted ONLY on sessions with an earlier calendar date (expanding window;
    >= MIN_TRAIN sessions; earlier sessions are not traded). Training rows require outcomes, which are known by then.
  * Eligibility at decision t uses only information with ts_recv < t: book valid in the last state before t, that
    state no older than STALE_S, no invalid interval overlapping [t - 300 s, t), and t + 2L + h <= 15:59:00.
  * Order arrival at t + L: filled at the quote prevailing at arrival if the book is valid then; otherwise the
    order is NOT filled (no trade, zero P&L).
  * Exit order sent at t + L + h, arriving at t + 2L + h. If the book is invalid at arrival, it fills at the first
    valid state after arrival (a gap is never assumed away), plus the stress tick if requested.
"""
from __future__ import annotations

import numpy as np

import f1f2 as F
from f1f2_final import FEE, _check, _ols

MIN_TRAIN, STALE_S = 16, 5


def causal_eligible(S: F.Session, t, h_s=F.H_S, lat=F.L_NS):
    t = np.asarray(t, np.int64)
    i, ok = S.state_before(t)
    fresh = (t - S.st_ts[i]) <= STALE_S * F.NS
    past_clear = S.clear(t - 300 * F.NS, t - 1)
    in_time = (t - S.t0 >= F.GRID_FIRST_S * F.NS) & (t + 2 * lat + h_s * F.NS <= S.t0 + F.END_S * F.NS)
    return ok & fresh & past_clear & in_time


def first_valid_at_or_after(S: F.Session, tau):
    """Index of the live quote at tau: the prevailing state if valid and tau is not inside an invalid interval;
    otherwise the first valid state after the invalid interval / invalid book (or -1)."""
    tau = np.asarray(tau, np.int64).copy()
    # inside a data gap / invalid interval the last pre-gap quote is NOT live: move to the interval's end
    for n in range(tau.size):
        x = tau.flat[n]
        j = np.searchsorted(S.bad_b, x, "left")
        if j < len(S.bad_a) and S.bad_a[j] <= x:
            tau.flat[n] = S.bad_b[j]
            i0 = np.searchsorted(S._vt, S.bad_b[j], "left")      # first valid state at/after the interval end
            if i0 < len(S._v):
                tau.flat[n] = max(S.bad_b[j], S._vt[i0])
    i, ok = S.state_at(tau)
    out = np.where(ok, i, -1)
    for n in np.flatnonzero(~ok):
        j = np.searchsorted(S._vt, tau.flat[n], "right")
        out.flat[n] = S._v[j] if j < len(S._v) else -1
    return out


def forward_forecasts(sessions, provenance):
    """sessions: list of dicts sorted by date with keys X (design incl. B1 + predictor), y (scaled target, NaN where
    unknown), s60. Returns list of mu_pts arrays (NaN for the first MIN_TRAIN sessions)."""
    _check(provenance)
    out = []
    for i, s in enumerate(sessions):
        if i < MIN_TRAIN:
            out.append(np.full(len(s["y"]), np.nan)); continue
        X = np.vstack([sessions[j]["X"] for j in range(i)]); y = np.concatenate([sessions[j]["y"] for j in range(i)])
        m = np.isfinite(y) & np.isfinite(X).all(1)
        b = _ols(X[m], y[m])
        out.append((s["X"] @ b) * s["s60"])
    return out


def execute_causal(S: F.Session, t, mu_pts, cost_hat, provenance, h_s=F.H_S, lat=F.L_NS, extra_ticks=0.0, fee=FEE):
    """Executable 1-lot rule with causal eligibility, arrival-time fills and gap-aware exits."""
    _check(provenance)
    t = np.asarray(t, np.int64)
    elig = causal_eligible(S, t, h_s, lat)
    out, busy_until = [], -1
    for j in range(len(t)):
        if t[j] <= busy_until or not elig[j] or not np.isfinite(mu_pts[j]) or abs(mu_pts[j]) <= cost_hat[j]:
            continue
        d = 1 if mu_pts[j] > 0 else -1
        ie, oke = S.state_at(np.array([t[j] + lat]))
        if not oke[0]:
            continue                                         # order arrives into an invalid book: not filled
        entry = (S.ask[ie[0]] if d > 0 else S.bid[ie[0]]) + d * extra_ticks * F.TICK
        ix = first_valid_at_or_after(S, np.array([t[j] + 2 * lat + h_s * F.NS]))[0]
        if ix < 0:
            exitp, xt = (S.bid[S._v[-1]] if d > 0 else S.ask[S._v[-1]]), S.st_ts[S._v[-1]]
        else:
            exitp, xt = (S.bid[ix] if d > 0 else S.ask[ix]), max(int(S.st_ts[ix]), int(t[j] + 2 * lat + h_s * F.NS))
        exitp -= d * extra_ticks * F.TICK
        out.append(dict(t=int(t[j]), dir=d, entry=float(entry), exit=float(exitp), net=float(d * (exitp - entry) - fee),
                        exit_delayed=bool(ix < 0 or S.st_ts[ix] > t[j] + 2 * lat + h_s * F.NS)))
        busy_until = xt
    return out
