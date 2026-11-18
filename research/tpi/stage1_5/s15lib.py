"""TPI Stage I.5 pure functions (STAGE_I5_SPEC.md). No market-data access and no outcome computation here."""
from __future__ import annotations

import numpy as np
import pandas as pd

FIXED = ("PD", "ON", "VA", "OR30")
PRECEDENCE = {"PD": 0, "ON": 1, "VA": 2, "OR30": 3, "SWING": 4, "SESSION": 5, "PLACEBO": 6}
G_BARS, D_U30 = 30, 0.5
PLACEBO_M = (-2.5, -1.5, 1.5, 2.5)
PLACEBO_EXCL_U30, PLACEBO_DEDUP_U30 = 1.0, 0.5
SOURCES = ("PD_H", "PD_L", "ON_H", "ON_L", "VAH", "VAL", "OR30_H", "OR30_L")
TICK = 0.25
EXCLUDED_DISP = {"DISPLACEMENT", "RAPID_REJECTION", "DISPLACEMENT_HELD", "DISP_CENSORED"}


def research_class(et: str, lt: str, sub: str) -> str:
    if lt in ("SESSION", "SWING") or et in EXCLUDED_DISP or lt == "DISP":
        return "EXCLUDED_CLASS"
    if lt not in FIXED:
        return "OTHER"
    if et in ("FAILED_BREAKOUT", "FAILED_ACCEPTANCE"):
        return "PRIMARY"
    if et == "RECLAIM" or (et == "ACCEPTANCE" and sub == "FATIGUE_BREAK"):
        return "SECONDARY"
    if et == "ACCEPTANCE_HELD":
        return "CONTROL"
    if et in ("ACCEPTANCE", "REPEATED_TEST"):
        return "CONTEXT"
    if et.endswith("CENSORED"):
        return "CENSORED"
    return "OTHER"


def cluster_events(df: pd.DataFrame, G: int = G_BARS, D: float = D_U30) -> pd.DataFrame:
    """Causal online episode clustering (spec section 2). df needs: event_id, session, side, level, level_type,
    breach_idx, event_idx, u30. Returns df with episode_id, episode_rank."""
    d = df.assign(_p=df.level_type.map(PRECEDENCE).fillna(9)).sort_values(["session", "event_idx", "_p", "event_id"])
    ep_id, ep_rank = {}, {}
    for sess, g in d.groupby("session", sort=False):
        open_eps = []                              # list of dicts: id, side, levels, last
        n = 0
        for r in g.itertuples(index=False):
            cand = [e for e in open_eps if e["side"] == r.side and r.breach_idx <= e["last"] + G
                    and min(abs(r.level - x) for x in e["levels"]) <= D * r.u30 + 1e-9]
            if cand:
                e = max(cand, key=lambda x: (x["last"], x["n"]))
                e["levels"].append(r.level)
                e["last"] = max(e["last"], r.event_idx)
                e["size"] += 1
                ep_id[r.event_id], ep_rank[r.event_id] = e["id"], e["size"]
            else:
                n += 1
                e = dict(id=f"{sess}#{n}", side=r.side, levels=[r.level], last=r.event_idx, size=1, n=n)
                open_eps.append(e)
                ep_id[r.event_id], ep_rank[r.event_id] = e["id"], 1
    out = df.copy()
    out["episode_id"] = out.event_id.map(ep_id)
    out["episode_rank"] = out.event_id.map(ep_rank)
    return out


def interval_overlap_edges(df: pd.DataFrame) -> pd.DataFrame:
    """Pairs (a < b by event_id) in the same session whose [breach_idx, event_idx] intervals intersect."""
    rows = []
    for sess, g in df.groupby("session"):
        if len(g) < 2:
            continue
        a, b = g.breach_idx.values, g.event_idx.values
        ids, sides, eps = g.event_id.values, g.side.values, g.episode_id.values
        m = (a[:, None] <= b[None, :]) & (a[None, :] <= b[:, None])
        iu = np.argwhere(np.triu(m, 1))
        for i, j in iu:
            rel = "SAME_EPISODE" if eps[i] == eps[j] else ("SAME_SIDE_OTHER_EPISODE" if sides[i] == sides[j] else "OPPOSITE_SIDE")
            rows.append((sess, ids[i], ids[j], rel))
    return pd.DataFrame(rows, columns=["session", "event_a", "event_b", "relation"])


def placebo_levels(fixed: dict, u30: float, avail: dict):
    """Spec section 3. fixed: {source_name: price or NaN}; avail: {source_name: (avail_idx, arm_from)}.
    Returns level tuples (type, price, side, avail, arm_from, name) in the frozen order."""
    real = [p for p in fixed.values() if p is not None and np.isfinite(p)]
    kept = []
    for src in SOURCES:
        p = fixed.get(src, np.nan)
        if p is None or not np.isfinite(p):
            continue
        side = 1 if src.endswith("_H") or src == "VAH" else -1
        for m in PLACEBO_M:
            x = round((p + m * u30) / TICK) * TICK
            if any(abs(x - q) < PLACEBO_EXCL_U30 * u30 for q in real):
                continue
            if any(k[2] == side and abs(x - k[1]) < PLACEBO_DEDUP_U30 * u30 for k in kept):
                continue
            a, f = avail[src]
            kept.append(("PLACEBO", float(x), side, a, f, f"PLC_{src}_{m:+.1f}"))
    return kept


def match_sets(A: pd.DataFrame, B: pd.DataFrame, tol: int = 5):
    """A, B: columns date, dir, minute. Returns (share of A matched in B, share of B matched in A)."""
    def share(X, Y):
        if not len(X):
            return np.nan
        Yg = {k: np.sort(g.minute.values) for k, g in Y.groupby(["date", "dir"])}
        hit = 0
        for k, g in X.groupby(["date", "dir"]):
            y = Yg.get(k)
            if y is None:
                continue
            for mnt in g.minute.values:
                i = np.searchsorted(y, mnt)
                near = [abs(y[j] - mnt) for j in (i - 1, i) if 0 <= j < len(y)]
                hit += bool(near and min(near) <= tol)
        return hit / len(X)
    return share(A, B), share(B, A)


def bv2_rule(h, l, c, val, vah):
    """BV2-VA same-bar failed auction on arbitrary bars: list of (bar_index, dir). Mirrors signals.model_b2_candidates
    (long: l < VAL & VAL <= c <= VAH; short: h > VAH & VAL <= c <= VAH); one signal per bar, dir -1 kept first."""
    out = []
    for j in range(len(c)):
        if not np.isfinite(c[j]):
            continue
        sh = h[j] > vah and val <= c[j] <= vah
        lo = l[j] < val and val <= c[j] <= vah
        if sh:
            out.append((j, -1))
        elif lo:
            out.append((j, 1))
    return out


def five_min(o, h, l, c):
    nb = len(c) // 5
    O = np.array([o[5 * j] for j in range(nb)])
    H = np.array([np.nanmax(h[5 * j:5 * j + 5]) for j in range(nb)])
    L = np.array([np.nanmin(l[5 * j:5 * j + 5]) for j in range(nb)])
    C = np.array([c[5 * j + 4] for j in range(nb)])
    return O, H, L, C


def smd(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    s = np.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2) if len(a) > 1 and len(b) > 1 else np.nan
    return float((a.mean() - b.mean()) / s) if s and s > 0 else 0.0
