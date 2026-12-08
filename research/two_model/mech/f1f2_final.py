"""F1/F2 FINAL analysis — primary statistics, cross-fitting, negative controls, executable simulation.

LOCKED: every public function takes `provenance`. For "market" data it raises PermissionError unless
mech/FINAL_UNLOCK.json exists with the owner's approval of the full-study analysis (it does not exist during
Stage A). Synthetic data ("synthetic") is always allowed, for tests. Stage A never imports this module.
Implements F1F2_FROZEN_READY_SPEC.md §5, §6, §7.5–7.6, §10.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
UNLOCK = HERE / "FINAL_UNLOCK.json"
ALPHA_FIRST = 0.05 / 39
FEE = 4.50 / 20.0


def _check(provenance: str):
    if provenance == "synthetic":
        return
    if provenance != "market":
        raise PermissionError(f"unknown provenance {provenance!r}")
    # E-ECON-0 (owner-authorised exploratory screen on the 20 Stage A sessions only): accepted ONLY when the
    # runner sets AURUM_ANALYSIS=e_econ_0 AND ECON0_UNLOCK.json names the Stage A manifest SHA-256.
    import os
    if os.environ.get("AURUM_ANALYSIS") == "e_econ_0":
        e0 = HERE / "ECON0_UNLOCK.json"
        if not e0.exists():
            raise PermissionError("E-ECON-0 not unlocked")
        u0 = json.loads(e0.read_text())
        if u0.get("scope") != "e_econ_0_exploratory" or not u0.get("owner_approved") or \
                u0.get("manifest_sha256") != "2ab461fb9e2fdded0a12270068df8b55acb5d9803005a483eff539016802a2a2":
            raise PermissionError("ECON0_UNLOCK.json does not authorise E-ECON-0")
        return
    if not UNLOCK.exists():
        raise PermissionError("F1/F2 final statistics are locked: no FINAL_UNLOCK.json (Stage A is measurement-only)")
    u = json.loads(UNLOCK.read_text())
    if u.get("scope") != "f1f2_full_study_primary_analysis" or not u.get("owner_approved"):
        raise PermissionError("FINAL_UNLOCK.json does not authorise the full-study primary analysis")


def _ols(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def clustered_slope(y, B, x, groups, provenance, alternative="greater"):
    """Partial slope of x in y ~ B + x, CR1 session-clustered SE, t(G-1). Returns dict."""
    _check(provenance)
    y, x, groups = np.asarray(y, float), np.asarray(x, float), np.asarray(groups)
    ro = x - B @ _ols(B, x); ry = y - B @ _ols(B, y)
    beta = (ro @ ry) / (ro @ ro)
    e = ry - beta * ro
    _, gi = np.unique(groups, return_inverse=True)
    G = gi.max() + 1
    sc = np.bincount(gi, weights=ro * e)
    se = math.sqrt((sc @ sc) * G / (G - 1)) / (ro @ ro)
    t = beta / se
    if alternative == "greater":
        p = 1 - stats.t.cdf(t, G - 1)
    elif alternative == "less":
        p = stats.t.cdf(t, G - 1)
    else:
        p = 2 * (1 - stats.t.cdf(abs(t), G - 1))
    return dict(beta=float(beta), se=float(se), t=float(t), p=float(p), G=int(G),
                partial_rho=float(np.corrcoef(ro, ry)[0, 1]), n=int(len(y)))


def clustered_mean(y, groups, provenance):
    """Two-sided test of mean(y) != 0 with CR1 session-clustered SE (F2a)."""
    _check(provenance)
    y = np.asarray(y, float)
    _, gi = np.unique(groups, return_inverse=True); G = gi.max() + 1
    mu = y.mean(); sc = np.bincount(gi, weights=y - mu)
    se = math.sqrt((sc @ sc) * G / (G - 1)) / len(y)
    t = mu / se
    return dict(mean=float(mu), se=float(se), t=float(t), p=float(2 * (1 - stats.t.cdf(abs(t), G - 1))), G=int(G))


def fold_of_sessions(session_dates):
    """Fold = rank of session date within the sample mod 5 (every fold spans all years)."""
    order = np.argsort(np.argsort(np.asarray(session_dates)))
    return order % 5


def crossfit(y, X, groups, session_fold: dict, provenance):
    """5-fold cross-fitted OLS predictions by session: a session's prediction never uses its own data."""
    _check(provenance)
    groups = np.asarray(groups); fold = np.array([session_fold[g] for g in groups])
    pred = np.full(len(y), np.nan)
    for f in range(5):
        tr, te = fold != f, fold == f
        if te.any():
            pred[te] = X[te] @ _ols(X[tr], y[tr])
    return pred


def execute(t, mu_pts, cost_hat, ask_e, bid_e, bid_x, ask_x, exit_time, provenance, extra_ticks=0.0, fee=FEE):
    """Executable single-session rule (§6.1): trade iff |mu| > cost_hat; buy at ask / sell at bid prevailing at
    t+L; exit at bid / ask prevailing at t+2L+h; one position at a time. Returns list of trade dicts."""
    _check(provenance)
    out, busy_until = [], -1
    for j in range(len(t)):
        if t[j] <= busy_until or not np.isfinite(mu_pts[j]) or abs(mu_pts[j]) <= cost_hat[j]:
            continue
        if not np.all(np.isfinite([ask_e[j], bid_e[j], bid_x[j], ask_x[j]])):
            continue
        d = 1 if mu_pts[j] > 0 else -1
        entry = (ask_e[j] if d > 0 else bid_e[j]) + d * extra_ticks * 0.25
        exitp = (bid_x[j] if d > 0 else ask_x[j]) - d * extra_ticks * 0.25
        out.append(dict(t=int(t[j]), dir=d, entry=float(entry), exit=float(exitp),
                        net=float(d * (exitp - entry) - fee), mid_gross=None))
        busy_until = exit_time[j]
    return out


def nc1_derangement(session_years: dict, rng):
    """Cross-session clock-aligned swap: map each session to a different session of the same year."""
    by = {}
    for s, y in session_years.items():
        by.setdefault(y, []).append(s)
    m = {}
    for y, L in by.items():
        L = sorted(L)
        if len(L) < 2:
            raise ValueError("NC1 needs >= 2 sessions per year")
        while True:
            p = list(rng.permutation(L))
            if all(a != b for a, b in zip(L, p)):
                break
        m.update(dict(zip(L, p)))
    return m


def nc2_shift(x, steps_min, rng):
    """Within-session circular shift of a predictor series by U{steps_min..} grid steps (keeps autocorrelation)."""
    k = int(rng.integers(steps_min[0], steps_min[1] + 1))
    return np.roll(x, k)
