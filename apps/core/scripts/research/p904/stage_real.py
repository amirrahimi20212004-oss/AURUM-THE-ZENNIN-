# ruff: noqa: SIM115
"""P904 stage 2 — the real read, then the brief's diagnostics.

The registered chain (P903 + AMENDMENT_1) runs FIRST with the stage-1
thresholds, unchanged. Everything after it is a diagnostic the P904
brief asked for: descriptive expectancy, mechanism attribution,
dose-response deciles, two extra nulls, and the friction audit. None of
them can change a verdict.
"""
import json
import math
import pickle
import sys
from pathlib import Path

sys.path.insert(0, "apps/core/scripts/research/p904")
import engine as E  # noqa: N812

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
OUT = SCRATCH / "p904"
EVID = Path("docs/evidence/p904")
P = pickle.load(open(OUT / "panel.pkl", "rb"))
PANEL, P1M = P["panel"], P["panel_1m"]
S1 = pickle.load(open(OUT / "stage_null.pkl", "rb"))
THR, SPREADS = S1["thresholds"], S1["spreads"]
FULL = ("discovery", "validation", "holdout")
ALLD = sorted({r["day"] for rows in PANEL.values() for r in rows})


def r4(x):
    return None if x is None else round(x, 4)


def cellrep(c):
    return None if not c else {"t": r4(c["t"]), "b": c["b"], "n": c["n"]}


def trailing_decile(rows, key, absval=True):
    hist, out = [], {}
    for r in rows:
        x = r.get(key)
        if x is None:
            continue
        a = abs(x) if absval else x
        if len(hist) >= 60:
            out[r["day"]] = min(9, int(10 * sum(1 for h in hist if h < a) / len(hist)))
        hist.append(a)
        if len(hist) > 250:
            del hist[0]
    return out


def sig20_level(rows):
    out, closes = {}, []
    for i, r in enumerate(rows):
        closes.append(r["close"])
        if i >= 21:
            rets = [math.log(closes[j] / closes[j - 1]) for j in range(i - 20, i)]
            mu = sum(rets) / 20
            out[r["day"]] = math.sqrt(sum((x - mu) ** 2 for x in rets) / 19)
    return out


def main():
    v = E.View(PANEL)
    cache = {}
    res, disc, val, hold = E.chain(v, PANEL, P1M, THR, SPREADS, cache)
    out = {"thresholds": THR, "verdicts": {}, "cells": {}}
    print("REGISTERED CHAIN (P903 + AMENDMENT_1), thresholds from stage 1\n")
    for m in res:
        out["cells"][m] = {c: {"discovery": cellrep(disc[m][c]),
                               "validation": cellrep(val[m].get(c)),
                               "holdout": cellrep(hold[m].get(c))}
                           for c in disc[m]}
        b = res[m]["best"]
        out["verdicts"][m] = {"verdict": res[m]["verdict"],
                              "best_cell": b["cell"] if b else None,
                              "criteria": b["crit"] if b else None,
                              "predictions": res[m]["preds"],
                              "controls_ok": res[m]["c4"],
                              "threshold": THR[m]}
        print(f"{m}: {res[m]['verdict']:9s} threshold {THR[m]:+.3f}  "
              f"best cell {b['cell'] if b else '-'}  "
              f"criteria {b['crit'] if b else '-'}")
        for c in disc[m]:
            d_, v_, h_ = disc[m][c], val[m].get(c), hold[m].get(c)
            def f(x):
                return f"{x['t']:+6.2f}" if x else "     -"
            print(f"    {c:12s} disc {f(d_)}  val {f(v_)}  hold {f(h_)}")
        print(f"    predictions {res[m]['preds']}  controls ok {res[m]['c4']}\n")

    gmax = max((c["t"] for cells in disc.values() for c in cells.values() if c),
               default=None)
    out["global"] = {"max_discovery_t": gmax, "threshold": THR["GLOBAL"],
                     "clears": gmax is not None and gmax > THR["GLOBAL"]}
    print(f"GLOBAL family: max discovery oriented t {gmax:+.3f} vs "
          f"{THR['GLOBAL']:+.3f} -> clears: {out['global']['clears']}\n")

    # ---------------------------------------------- Phase 2: descriptive
    ph2 = {}
    print("PHASE 2 — close-window effect, A1 form: E[sign(r_day) x r_close]")
    for s in (*E.PRIMARY, *E.TRANSFER, *E.CONTROLS):
        row = {}
        for nm, sp in (("full", FULL), ("discovery", ("discovery",)),
                       ("validation", ("validation",)), ("holdout", ("holdout",))):
            vals, strong = [], []
            for d in v.days(s, sp):
                x, y, q = v.x(s, d, "r_day"), v.y(s, d, "r_close"), v.x(s, d, "q_abs")
                if x is None or y is None or x == 0:
                    continue
                sy = 1e4 * y * (1 if x > 0 else -1)
                vals.append(sy)
                if q is not None and q >= 3:
                    strong.append(sy)
            c = E.a1(v, s, sp)
            def mt(a):
                if len(a) < 3:
                    return None, None
                m_ = sum(a) / len(a)
                sd = math.sqrt(sum((z - m_) ** 2 for z in a) / (len(a) - 1))
                return m_, m_ / (sd / math.sqrt(len(a)))
            m_all, t_all = mt(vals)
            m_st, t_st = mt(strong)
            row[nm] = {"n": len(vals), "exp_bp": r4(m_all), "t_exp": r4(t_all),
                       "exp_strong_bp": r4(m_st), "t_strong": r4(t_st),
                       "slope": c["b"] if c else None, "slope_t": r4(c["t"]) if c else None}
        ph2[s] = row
        fr = row["full"]
        print(f"  {s:12s} n {fr['n']:5d}  E {fr['exp_bp']:+.3f} bp (t {fr['t_exp']:+.2f})  "
              f"strong {fr['exp_strong_bp']:+.3f} bp (t {fr['t_strong']:+.2f})  "
              f"slope t {fr['slope_t']:+.2f}  | disc {row['discovery']['slope_t']}  "
              f"val {row['validation']['slope_t']}  hold {row['holdout']['slope_t']}")
    pooled = {}
    for nm, grp in (("primary", E.PRIMARY), ("transfer", E.TRANSFER), ("controls", E.CONTROLS)):
        rows = []
        for s in grp:
            for d in v.days(s, FULL):
                x, y = v.x(s, d, "r_day"), v.y(s, d, "r_close")
                if x is not None and y is not None:
                    rows.append((s, d, y, [x]))
        r = E.fe_ols(rows, 1)
        pooled[nm] = {"slope": r[0][0], "cluster_t": r4(r[1][0]), "n": r[2], "dates": r[3]}
        print(f"  pooled {nm:9s}: slope {r[0][0]:+.4f}, date-clustered t {r[1][0]:+.2f}, "
              f"{r[2]} obs on {r[3]} dates")
    out["phase2"] = {"per_instrument": ph2, "pooled": pooled}
    # conditional tables (pooled primary, full sample)
    cond = {"by_move_quintile": {}, "by_vol_quintile": {}, "by_era": {}}
    s20 = {s: sig20_level(PANEL[s]) for s in E.PRIMARY}
    vq = {}
    for s in E.PRIMARY:
        hist = []
        for r in PANEL[s]:
            x = s20[s].get(r["day"])
            if x is None:
                continue
            if len(hist) >= 60:
                vq[(s, r["day"])] = min(4, int(5 * sum(1 for h in hist if h < x) / len(hist)))
            hist.append(x)
            if len(hist) > 250:
                del hist[0]
    def era(d):
        y = int(d[:4])
        return "2008-09" if y <= 2009 else "2010-16" if y <= 2016 else "2017-20" if y <= 2020 else "2021-26"
    buckets = {k: {} for k in cond}
    for s in E.PRIMARY:
        for d in v.days(s, FULL):
            x, y, q = v.x(s, d, "r_day"), v.y(s, d, "r_close"), v.x(s, d, "q_abs")
            if x is None or y is None or x == 0:
                continue
            sy = 1e4 * y * (1 if x > 0 else -1)
            if q is not None:
                buckets["by_move_quintile"].setdefault(q, []).append(sy)
            if (s, d) in vq:
                buckets["by_vol_quintile"].setdefault(vq[(s, d)], []).append(sy)
            buckets["by_era"].setdefault(era(d), []).append(sy)
    print("\n  conditional E[sign(r_day) x r_close], pooled primary (bp):")
    for k, b in buckets.items():
        for key in sorted(b):
            a = b[key]
            m_ = sum(a) / len(a)
            sd = math.sqrt(sum((z - m_) ** 2 for z in a) / (len(a) - 1))
            cond[k][str(key)] = {"n": len(a), "bp": r4(m_), "t_naive": r4(m_ / (sd / math.sqrt(len(a))))}
        print(f"    {k}: " + "  ".join(f"{kk}:{vv['bp']:+.2f}" for kk, vv in cond[k].items()))
    out["phase2"]["conditional"] = cond

    # ------------------------------------- Phase 3: mechanism attribution
    rows = []
    for s in E.PRIMARY:
        for d in v.days(s, FULL):
            x, y, ds = v.x(s, d, "r_day"), v.y(s, d, "r_close"), v.x(s, d, "dsig")
            cyc = v.x(s, d, "cycle")
            if None in (x, y, ds):
                continue
            rows.append((s, d, y, [x, x * (1.0 if x < 0 else 0.0),
                                   x * (1.0 if cyc == "after" else 0.0),
                                   x * (1.0 if cyc == "before" else 0.0), ds]))
    names = ["A1: r_day", "B1: r_day x down", "B1: r_day x after-expiry",
             "B1: r_day x before-expiry", "D1: dsigma"]
    def r2(cols):
        rr = [(a, b, y, [xs[i] for i in cols]) for a, b, y, xs in rows]
        fit = E.fe_ols(rr, len(cols))
        by = {}
        for a, _, y, xs in rr:
            by.setdefault(a, []).append((y, xs))
        sse = sst = 0.0
        for g in by.values():
            my = sum(y for y, _ in g) / len(g)
            mx = [sum(xs[i] for _, xs in g) / len(g) for i in range(len(cols))]
            for y, xs in g:
                pred = sum(fit[0][i] * (xs[i] - mx[i]) for i in range(len(cols)))
                sse += (y - my - pred) ** 2
                sst += (y - my) ** 2
        return 1 - sse / sst, fit
    full_r2, fit = r2(list(range(5)))
    attr = {"r2_full": full_r2, "coef": {}, "delta_r2": {}}
    print(f"\nPHASE 3 — attribution, pooled primary, full sample: R2 = {full_r2:.6f}")
    for i, nm in enumerate(names):
        attr["coef"][nm] = {"b": fit[0][i], "cluster_t": r4(fit[1][i])}
    for blk, idx in (("A1", [0]), ("B1", [1, 2, 3]), ("D1", [4])):
        keep = [i for i in range(5) if i not in idx]
        rr2, _ = r2(keep)
        attr["delta_r2"][blk] = full_r2 - rr2
    for nm in names:
        print(f"    {nm:28s} b {attr['coef'][nm]['b']:+.5f}  t {attr['coef'][nm]['cluster_t']:+.2f}")
    print("    drop-one delta R2: " + "  ".join(f"{k} {x:.6f}" for k, x in attr["delta_r2"].items()))
    out["phase3"] = attr

    # ------------------------------------------ Phase 4: dose response
    ph4 = {}
    print("\nPHASE 4 — dose response, deciles of the forcing variable (pooled)")
    for mech, key, sgn in (("A1 |r_day|", "r_day", 1), ("D1 |dsigma|", "dsig", -1)):
        for grpname, grp in (("primary", E.PRIMARY), ("transfer", E.TRANSFER)):
            means, rows = {}, []
            for s in grp:
                dec = trailing_decile(PANEL[s], key)
                for d in v.days(s, FULL):
                    x, y = v.x(s, d, key), v.y(s, d, "r_close")
                    if x is None or y is None or x == 0 or d not in dec:
                        continue
                    sy = 1e4 * sgn * y * (1 if x > 0 else -1)
                    means.setdefault(dec[d], []).append(sy)
                    rows.append((s, d, sy, [float(dec[d])]))
            r = E.fe_ols(rows, 1)
            se = abs(r[0][0] / r[1][0]) if r[1][0] else float("nan")
            ph4[f"{mech} | {grpname}"] = {
                "decile_means_bp": {k: r4(sum(a) / len(a)) for k, a in sorted(means.items())},
                "slope_bp_per_decile": r[0][0], "t": r4(r[1][0]),
                "ci95": (r[0][0] - 1.96 * se, r[0][0] + 1.96 * se)}
            dm = ph4[f"{mech} | {grpname}"]["decile_means_bp"]
            print(f"  {mech:12s} {grpname:8s} slope {r[0][0]:+.4f} bp/decile (t {r[1][0]:+.2f}, "
                  f"95% CI {r[0][0]-1.96*se:+.4f}..{r[0][0]+1.96*se:+.4f})")
            print("      deciles 1->10: " + " ".join(f"{dm[k]:+.2f}" for k in sorted(dm)))
    pos = {}
    rows = []
    for s in E.PRIMARY:
        rr = PANEL[s]
        exp_idx = [i for i, r in enumerate(rr) if r.get("expiry")]
        for e in exp_idx:
            for k in range(-4, 6):
                j = e + k
                if not (0 <= j < len(rr)):
                    continue
                x, y = rr[j].get("r_day"), rr[j].get("r_close")
                if x is None or y is None or x == 0:
                    continue
                sy = 1e4 * y * (1 if x > 0 else -1)
                pos.setdefault(k, []).append(sy)
                rows.append((s, rr[j]["day"], sy, [float(k)]))
    r = E.fe_ols(rows, 1)
    se = abs(r[0][0] / r[1][0]) if r[1][0] else float("nan")
    ph4["B1 expiry-cycle position | primary"] = {
        "position_means_bp": {k: r4(sum(a) / len(a)) for k, a in sorted(pos.items())},
        "slope_bp_per_session": r[0][0], "t": r4(r[1][0]),
        "ci95": (r[0][0] - 1.96 * se, r[0][0] + 1.96 * se),
        "note": "options activity is not held; expiry-cycle position is the only "
                "gamma forcing variable available"}
    print(f"  B1 cycle position -4..+5: slope {r[0][0]:+.4f} bp/session (t {r[1][0]:+.2f})")
    print("      " + " ".join(f"{k:+d}:{sum(a)/len(a):+.2f}" for k, a in sorted(pos.items())))
    out["phase4"] = ph4

    json.dump(out, open(EVID / "stage2_real.json", "w"), indent=1, default=str)
    pickle.dump(out, open(OUT / "stage2_real.pkl", "wb"))


if __name__ == "__main__":
    main()
