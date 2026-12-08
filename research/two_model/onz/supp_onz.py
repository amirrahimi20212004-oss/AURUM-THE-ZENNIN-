"""ONZ supplementary analysis — POST-HOC, written after seeing the frozen run (labelled as such in the report).

It adds two baselines that help read the frozen results. It changes no definition and no classification.
(a) Break failure versus chance: for each first confirmed break, how often do its matched random entries move
    against the trade by the same distance (the distance to the zone's near boundary, in U) within one trading day?
(b) Ordinary zone breaks versus matched random entries (the frozen run compared the full sequence with ordinary
    breaks, and with matched entries, but not ordinary breaks with matched entries).
(c) The prespecified zone-age split (touch on a later trading day or not) applied to the three policies, read from
    the frozen trade files. The frozen runner applied this split to the rates and the continuation only.
Matching is the frozen rule of run_onz.matched_controls: year, U tercile within the year, clock hour, sign of the
prior 240-min move in the trade direction; 20 entries per signal; entries within one trading day excluded.
Reads out/events.csv and out/signals.csv; writes out/supp.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import onz
import run_onz as R
from onz_data import NS, build

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SEED = 11


def draw(cx, pool, cuts, groups, seg_start, r, rng, per=R.PER_CTRL):
    """Matched random minutes for one signal (same rule as the frozen control)."""
    g = cx.g
    n = int(r.n_sig)
    d = -1.0 if r.kind == "demand" else 1.0
    if n - 240 < seg_start[int(cx.seg_of_min[n])] or r.year not in cuts:
        return []
    tr = np.sign(d * (g.C[n] - g.C[n - 240]))
    gp = groups.get((r.year, int(np.searchsorted(cuts[r.year], r.u_sig)), (18 + (n % NS) // 60) % 24))
    if gp is None:
        return []
    gp = gp[(np.abs(gp.n - n) > R.DAY) & (np.sign(d * gp.mv) == tr)]
    return [int(m) for m in gp.n.values[rng.integers(0, len(gp), per)]] if len(gp) else []


def main():
    g = build()
    g.seg_bounds_cache = g.seg_bounds()
    cx = onz.Ctx(g)
    E = pd.read_csv(OUT / "events.csv")
    S = pd.read_csv(OUT / "signals.csv")
    pool, cuts = R.build_pool(cx)
    groups = {k: x for k, x in pool.groupby(["year", "ut", "hour"])}
    seg_start = {s: a for s, (a, b) in g.seg_bounds_cache.items()}
    res = dict(note="POST-HOC supplementary analysis; not part of the frozen plan")
    # ---------------- (a) break failure versus matched random entries
    D1 = S[(S.sig == "first_break") & (S.n_sig + R.DAY <= S.seg_end)].copy()
    Mi = E.set_index("zone")
    rng = np.random.default_rng(SEED)
    rows = []
    for _, r in D1.iterrows():
        sign = 1 if r.kind == "demand" else -1
        v = cx.views[sign]
        e = v.O[int(r.n_entry)]
        near = r.stop_dc - onz.TICK                                  # near boundary, demand coordinates
        d_u = (near - e) / r.u_sig                                   # distance from entry to the near boundary, in U
        if d_u <= 0:
            continue
        w = slice(int(r.n_entry), int(r.n_sig) + R.DAY + 1)
        evt_touch = bool(v.H[w].max() >= near + onz.TICK)
        evt_close = bool(Mi.loc[r.zone, "F1"] >= 0)
        ct, cc = [], []
        for m in draw(cx, pool, cuts, groups, seg_start, r, rng):
            se = g.seg_bounds_cache[int(cx.seg_of_min[m])][1]
            n_e = cx.next_real(m + 1, se)
            if n_e < 0 or m + R.DAY > se:
                continue
            lvl = v.O[n_e] + d_u * g.U[m]
            ww = slice(n_e, m + R.DAY + 1)
            ct.append(float(v.H[ww].max() >= lvl + onz.TICK))
            cc.append(float((cx.is15[ww] & (v.C[ww] > lvl)).any()))
        if ct:
            rows.append(dict(week=r.week, rth=r.rth, kind=r.kind, d_u=d_u, evt_touch=float(evt_touch), evt_close=float(evt_close),
                             ctrl_touch=float(np.mean(ct)), ctrl_close=float(np.mean(cc))))
    F = pd.DataFrame(rows)
    blk = lambda x: dict(
        n=int(len(x)), median_distance_u=float(x.d_u.median()),
        reclaimed_on_15m_close=dict(first_breaks=R.cboot(x.evt_close, x.week), matched_random=R.cboot(x.ctrl_close, x.week),
                                    difference=R.cboot(x.evt_close - x.ctrl_close, x.week)),
        traded_beyond_stop_level=dict(first_breaks=R.cboot(x.evt_touch, x.week), matched_random=R.cboot(x.ctrl_touch, x.week),
                                      difference=R.cboot(x.evt_touch - x.ctrl_touch, x.week)))
    res["a_break_failure_vs_chance"] = dict(all=blk(F), regular_hours=blk(F[F.rth.astype(bool)]), overnight=blk(F[~F.rth.astype(bool)]),
                                            bearish=blk(F[F.kind == "demand"]), bullish=blk(F[F.kind == "supply"]))
    # ---------------- (b) ordinary breaks versus matched random entries
    res["b_ordinary_breaks_vs_matched"] = {}
    for lab, sig in (("no_rebound", ["ordinary_break_no_rebound"]), ("smaller_rebound", ["ordinary_break_small_rebound"]),
                     ("both", ["ordinary_break_no_rebound", "ordinary_break_small_rebound"])):
        X = S[S.sig.isin(sig)].assign(risk_pts=np.nan)
        mc = R.matched_controls(cx, X, pool, cuts, seed=SEED)
        res["b_ordinary_breaks_vs_matched"][lab] = dict(n=int(len(mc)), **{
            f"ret{h}_u": dict(ordinary=R.cboot(mc[f"evt_ret{h}_u"], mc.week), matched=R.cboot(mc[f"ctrl_ret{h}_u"], mc.week),
                              difference=R.cboot(mc[f"evt_ret{h}_u"] - mc[f"ctrl_ret{h}_u"], mc.week)) for h in onz.HORIZONS})
        for k, d in (("bearish", "demand"), ("bullish", "supply")):
            m2 = mc.merge(X[["n_sig", "kind"]], on="n_sig")
            m2 = m2[m2.kind == d]
            res["b_ordinary_breaks_vs_matched"][lab][f"ret240_difference_{k}"] = R.cboot(m2.evt_ret240_u - m2.ctrl_ret240_u, m2.week)
    # ---------------- (c) the prespecified zone-age split applied to the policies (from the frozen trade files)
    res["c_policies_by_zone_age"] = {}
    for key in ("P1_first_break__target_1.5R", "P2_second_break__target_1.5R", "P3_retest_confirmation__target_1.5R"):
        T = pd.read_csv(OUT / f"trades_{key}.csv")
        later = T.later_session.astype(bool)
        res["c_policies_by_zone_age"][key] = dict(touch_on_a_later_session=R.cboot(T.net_pts[later], T.week[later]),
                                                  touch_same_session=R.cboot(T.net_pts[~later], T.week[~later]))
    json.dump(res, open(OUT / "supp.json", "w"), indent=1, default=str)
    f = lambda d, pct=False: (f"{100*d['est']:.1f}% [{100*d['lo']:.1f}, {100*d['hi']:.1f}]" if pct else f"{d['est']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}]") + f" (n={d['n']})"
    for k, b in res["a_break_failure_vs_chance"].items():
        print("(a)", k, "n", b["n"], "dist", round(b["median_distance_u"], 2), "| close: evt", f(b["reclaimed_on_15m_close"]["first_breaks"], True),
              "ctrl", f(b["reclaimed_on_15m_close"]["matched_random"], True), "diff", f(b["reclaimed_on_15m_close"]["difference"]),
              "| touch: evt", f(b["traded_beyond_stop_level"]["first_breaks"], True), "ctrl", f(b["traded_beyond_stop_level"]["matched_random"], True),
              "diff", f(b["traded_beyond_stop_level"]["difference"]))
    for k, b in res["b_ordinary_breaks_vs_matched"].items():
        print("(b)", k, "n", b["n"], {h: f(b[f"ret{h}_u"]["difference"]) for h in (30, 60, 240, 1380)},
              "| 240 ordinary", f(b["ret240_u"]["ordinary"]), "matched", f(b["ret240_u"]["matched"]),
              "| bearish", f(b["ret240_difference_bearish"]), "bullish", f(b["ret240_difference_bullish"]))


if __name__ == "__main__":
    main()
