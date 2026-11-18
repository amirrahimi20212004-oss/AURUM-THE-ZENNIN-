"""TPI Stage II matching (STAGE_II_SPEC.md section 3). Pure functions; pre-event information only."""
from __future__ import annotations

import numpy as np
import pandas as pd

TICK = 0.25
CALIPER = 0.25
CONT = ["X1_pre_range", "X2_approach", "X4_log_u30", "X5_log_pen", "X6_log_bars", "X7_minute"]
CONT_ACC = ["X1_pre_range", "X2_approach", "X4_log_u30", "X7_minute"]
KEYS = ["segment", "side", "event_type", "level_family", "time_band"]
KEYS_ACC = ["segment", "side", "level_family", "time_band"]


def time_band(minute_idx: int) -> str:
    m = 570 + minute_idx
    return "A_0930_1059" if m < 660 else ("B_1100_1359" if m < 840 else "C_1400_1559")


def pre_range(h, l, b, u30):
    if b <= 0:
        return np.nan
    a = max(0, b - 30)
    return float((np.nanmax(h[a:b]) - np.nanmin(l[a:b])) / u30)


def approach(c, b, side, u30):
    if b <= 0:
        return np.nan
    return float(side * (c[b - 1] - c[max(b - 31, 0)]) / u30)


def touches_post_avail(h, l, c, L, side, A, avail, b, touch_episodes):
    """Touch episodes starting at/after availability and before the breach episode (frozen Stage I touch rule)."""
    eps = touch_episodes(h, l, c, L, side, A, avail, b)
    cur = touch_episodes(h, l, c, L, side, A, avail, b + 1)
    n = len(eps) if len(cur) > len(eps) else max(len(eps) - 1, 0)
    return int(min(n, 3))


def standardise(real: pd.DataFrame, ctrl: pd.DataFrame, cols):
    """Pooled (real + control) s.d. within segment; returns copies with z_ columns."""
    r, c = real.copy(), ctrl.copy()
    for seg in set(r.segment) | set(c.segment):
        pool = pd.concat([r.loc[r.segment == seg, cols], c.loc[c.segment == seg, cols]])
        sd = pool.std(ddof=1).replace(0, 1.0)
        for col in cols:
            r.loc[r.segment == seg, "z_" + col] = r.loc[r.segment == seg, col] / sd[col]
            c.loc[c.segment == seg, "z_" + col] = c.loc[c.segment == seg, col] / sd[col]
    return r, c


def match(real: pd.DataFrame, ctrl: pd.DataFrame, keys, cols, caliper=CALIPER):
    """1:1 nearest-neighbour with replacement inside exact cells; exact touch history; |dyear|<=1; |dz|<=caliper on every
    standardised covariate. Returns real with columns match_id, match_dist (NaN if unmatched)."""
    r, c = standardise(real.dropna(subset=cols), ctrl.dropna(subset=cols), cols)
    out = real.copy()
    out["match_id"], out["match_dist"] = None, np.nan
    zc = ["z_" + x for x in cols]
    cg = {k: g.sort_values("ctrl_id") for k, g in c.groupby(keys)}
    for k, g in r.groupby(keys):
        if k not in cg:
            continue
        G = cg[k]
        Z = G[zc].values
        T, Y, ID = G.X3_touches.values, G.X8_year.values, G.ctrl_id.values
        for idx, row in g.iterrows():
            d = np.abs(Z - row[zc].values.astype(float))
            ok = (d <= caliper).all(1) & (T == row.X3_touches) & (np.abs(Y - row.X8_year) <= 1)
            if not ok.any():
                continue
            dist = np.sqrt((d[ok] ** 2).sum(1))
            j = np.flatnonzero(ok)[np.argmin(dist)]       # first minimum = lowest ctrl_id (sorted)
            out.at[idx, "match_id"], out.at[idx, "match_dist"] = ID[j], float(dist.min())
    return out


def wstats(x, y, w=None):
    x, y = np.asarray(x, float), np.asarray(y, float)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    okx, oky = np.isfinite(x), np.isfinite(y) & np.isfinite(w)
    x, y, w = x[okx], y[oky], w[oky]
    if len(x) < 2 or len(y) < 2 or w.sum() <= 0:
        return dict(smd=np.nan, var_ratio=np.nan, n_real=int(len(x)), n_ctrl_eff=0.0)
    my = np.sum(w * y) / w.sum()
    vy = np.sum(w * (y - my) ** 2) / w.sum()
    vx = x.var(ddof=1)
    s = np.sqrt((vx + vy) / 2)
    return dict(smd=float((x.mean() - my) / s) if s > 0 else 0.0, var_ratio=float(vx / vy) if vy > 0 else np.nan,
                real_mean=float(x.mean()), ctrl_mean=float(my), n_real=int(len(x)), n_ctrl_eff=float(w.sum() ** 2 / (w ** 2).sum()))
