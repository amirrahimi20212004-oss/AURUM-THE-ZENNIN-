# ruff: noqa: SIM115
"""P904 stage 3 — diagnostics after the verdicts (none can change one).

Negative-control detail, the t-statistics behind the discriminating
predictions, the friction audit, the H1 detail, and the two extra nulls
the brief asked for (date-level sign flip; randomised trigger).
"""
import json
import math
import pickle
import random
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "apps/core/scripts/research/p904")
import engine as E  # noqa: N812

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
OUT = SCRATCH / "p904"
P = pickle.load(open(OUT / "panel.pkl", "rb"))
PANEL = P["panel"]
S1 = pickle.load(open(OUT / "stage_null.pkl", "rb"))
THR, SPREADS = S1["thresholds"], S1["spreads"]
FULL = ("discovery", "validation", "holdout")


def t_of(rows, k, i):
    r = E.fe_ols(rows, k)
    return None if r is None else round(r[1][i], 3)


class SignFlipView(E.View):
    def __init__(self, panel, flips):
        super().__init__(panel)
        self.flips = flips

    def y(self, s, d, v):
        r = self.idx[s].get(d)
        if r is None or r.get(v) is None:
            return None
        return r[v] * self.flips.get(d, 1)


class TriggerView(E.View):
    """Predictors read at a permuted date; targets real."""
    def __init__(self, panel, perms):
        super().__init__(panel)
        self.xperms = perms

    def x(self, s, d, v):
        pd = self.xperms.get(E.split_of(d), {}).get(d, d)
        r = self.idx[s].get(pd)
        return None if r is None else r.get(v)

    def y(self, s, d, v):
        r = self.idx[s].get(d)
        return None if r is None else r.get(v)


ALLD = sorted({r["day"] for rows in PANEL.values() for r in rows})


def extra_null(args):
    kind, seed, n = args
    rng = random.Random(seed)
    res = []
    for _ in range(n):
        if kind == "signflip":
            v = SignFlipView(PANEL, {d: (1 if rng.random() < 0.5 else -1) for d in ALLD})
        else:
            v = TriggerView(PANEL, E.make_perms(ALLD, rng))
        cells = {s: E.a1(v, s, ("discovery",)) for s in E.PRIMARY}
        ts = [c["t"] for c in cells.values() if c]
        res.append((max(ts), sum(1 for t in ts if t > E.Z05), len(ts)))
    return res


def main():
    v = E.View(PANEL)
    cache = {}
    out = {}
    # ---- negative controls, every mechanism
    ctrl = {}
    for m in ("A1", "B1", "D1", "H2", "I1", "F1", "H1"):
        ok, rs = E.controls_ok(v, m, cache)
        ctrl[m] = {"ok": ok, "t": [None if r is None else round(r["t"], 3) for r in rs]}
    out["controls"] = ctrl
    print("NEGATIVE CONTROLS (oriented t; registered rule: every t < 2)")
    for m, c in ctrl.items():
        print(f"  {m}: ok {c['ok']}  t {c['t']}")
    # ---- discriminating-prediction t-statistics (A1)
    rows_cross, rows_era, rows_p6 = [], [], []
    for s in E.SP + E.NDX:
        for d in v.days(s, FULL):
            x, y = v.x(s, d, "r_day"), v.y(s, d, "r_close")
            if x is not None and y is not None:
                rows_cross.append((s, d, y, [x, x * (1.0 if s in E.NDX else 0.0)]))
    for s in E.PRIMARY:
        for d in v.days(s, FULL):
            yr = int(d[:4])
            x, y = v.x(s, d, "r_day"), v.y(s, d, "r_close")
            if x is not None and y is not None and (yr <= 2009 or yr >= 2017):
                rows_era.append((s, d, y, [x, x * (1.0 if yr >= 2017 else 0.0)]))
            a_, b_ = v.y(s, d, "r_c2"), v.y(s, d, "r_next")
            if a_ is not None and b_ is not None:
                rows_p6.append((s, d, b_, [a_]))
    a1p = {"P2_cross_index_t(Nasdaq-minus-S&P)": t_of(rows_cross, 2, 1),
           "P5_era_t(2017+-minus-2008-09)": t_of(rows_era, 2, 1),
           "P6_reversal_t(negative=reversal)": t_of(rows_p6, 1, 0)}
    tp = E._pool(v, E.PRIMARY, FULL, "x_pre", "r_pre")
    tm = E._pool(v, E.PRIMARY, FULL, "x_mid", "r_mid")
    a1p["P3_pre_close_slope_t"] = round(tp, 3)
    a1p["P3_midday_slope_t"] = round(tm, 3)
    vrows = []
    for s in ("SPY", "QQQ", "IWM", "DIA"):
        for d in v.days(s, FULL):
            x, y = v.x(s, d, "r_day"), v.y(s, d, "vshare")
            if x is not None and y is not None:
                vrows.append((s, d, y, [abs(x)]))
    a1p["P3_volume_share_vs_abs_move_t"] = t_of(vrows, 1, 0)
    out["a1_prediction_t"] = a1p
    print("\nA1 prediction t-statistics:", json.dumps(a1p, indent=1))
    # ---- friction audit, A1 cells (the only family with a cleared cell
    # besides H1); gross on all days and strong subset, net of measured cost
    fr = {}
    print("\nFRICTION AUDIT (A1 form, full sample, bp per trade)")
    for s in (*E.PRIMARY, *E.TRANSFER):
        allv, strong = [], []
        for d in v.days(s, FULL):
            x, y, q = v.x(s, d, "r_day"), v.y(s, d, "r_close"), v.x(s, d, "q_abs")
            if x is None or y is None or x == 0:
                continue
            sy = 1e4 * y * (1 if x > 0 else -1)
            allv.append(sy)
            if q is not None and q >= 3:
                strong.append(sy)
        c = E.cost_bp(s, SPREADS)
        g_all, g_st = sum(allv) / len(allv), sum(strong) / len(strong)
        fr[s] = {"gross_all": round(g_all, 3), "gross_strong": round(g_st, 3),
                 "cost": round(c, 3), "net_all": round(g_all - c, 3),
                 "net_strong": round(g_st - c, 3),
                 "net_strong_2x": round(g_st - 2 * c, 3)}
        print(f"  {s:12s} gross all {g_all:+.3f}  strong {g_st:+.3f}  cost {c:.3f}  "
              f"net strong {g_st - c:+.3f}  at 2x {g_st - 2 * c:+.3f}")
    # futures on the 2016+ era only, where they exist, vs the ETF on the same dates
    print("\n  same dates, 2016-06 onward (futures exist):")
    common = {r["day"] for r in PANEL["ES.F"]}
    for s in ("ES.F", "SPY", "NQ.F", "QQQ"):
        vals = []
        for d in v.days(s, FULL):
            if d not in common or d < "2016-06-08":
                continue
            x, y = v.x(s, d, "r_day"), v.y(s, d, "r_close")
            if x is None or y is None or x == 0:
                continue
            vals.append(1e4 * y * (1 if x > 0 else -1))
        m = sum(vals) / len(vals)
        sd = math.sqrt(sum((z - m) ** 2 for z in vals) / (len(vals) - 1))
        fr[f"{s}_2016plus"] = {"gross_all": round(m, 3), "t": round(m / (sd / math.sqrt(len(vals))), 3), "n": len(vals)}
        print(f"    {s:6s} n {len(vals)}  gross {m:+.3f} bp  t {m / (sd / math.sqrt(len(vals))):+.2f}")
    out["friction"] = fr
    # ---- H1 detail
    h = {}
    for nm, a, b in (("SPY-TLT", "SPY", "TLT"), ("QQQ-TLT", "QQQ", "TLT"),
                     ("GLD-TLT", "GLD", "TLT")):
        for sp in (("discovery",), ("validation",), ("holdout",), FULL):
            pr = []
            for d in v.days(a, sp):
                if not v.x(a, d, "me_a") or d not in v.idx[b]:
                    continue
                ma, mb = E._mtd(v, a, d), E._mtd(v, b, d)
                ya, yb = v.y(a, d, "y5"), v.y(b, d, "y5")
                if None in (ma, mb, ya, yb):
                    continue
                pr.append((d, ma - mb, ya - yb))
            r = E.ols1(pr) if len(pr) > 5 else None
            h[f"{nm}|{'+'.join(sp)}"] = None if r is None else {"slope": round(r[0], 4), "oriented_t": round(-r[1], 3), "months": r[2]}
    # which leg: TLT alone vs equity alone
    for leg in ("SPY", "TLT", "GLD"):
        pr = []
        for d in v.days("SPY", FULL):
            if not v.x("SPY", d, "me_a") or d not in v.idx[leg] or d not in v.idx["TLT"]:
                continue
            ma, mb = E._mtd(v, "SPY", d), E._mtd(v, "TLT", d)
            y = v.y(leg, d, "y5")
            if None in (ma, mb, y):
                continue
            pr.append((d, ma - mb, y))
        r = E.ols1(pr)
        h[f"leg {leg} on SPY-TLT MTD"] = {"slope": round(r[0], 4), "t": round(r[1], 3), "months": r[2]}
    out["h1"] = h
    print("\nH1 DETAIL")
    for k, x in h.items():
        print(f"  {k:40s} {x}")
    # ---- extra nulls for the A1 family
    with Pool(4) as pool:
        sf = [r for p in pool.map(extra_null, [("signflip", 904100 + i, 125) for i in range(4)]) for r in p]
        tr = [r for p in pool.map(extra_null, [("trigger", 904200 + i, 125) for i in range(4)]) for r in p]
    nulls = {}
    for nm, rs in (("sign_flip", sf), ("randomised_trigger", tr)):
        fam_fp = sum(1 for m, _, _ in rs if m > THR["A1"]) / len(rs)
        cell_fp = sum(k for _, k, _ in rs) / sum(n for _, _, n in rs)
        nulls[nm] = {"replicates": len(rs), "family_fp_at_registered_threshold": round(fam_fp, 4),
                     "per_cell_fp_at_nominal_5pct": round(cell_fp, 4)}
        print(f"\nNULL {nm}: family false-positive rate at A1 threshold {THR['A1']:.3f}: "
              f"{fam_fp:.3f}; per-cell rate at one-sided 5%: {cell_fp:.3f}")
    maxes = S1["maxes"]
    nulls["date_permutation"] = {"replicates": len(maxes),
                                 "family_fp_at_registered_threshold": round(sum(1 for m in maxes if m["A1"] > THR["A1"]) / len(maxes), 4)}
    out["nulls"] = nulls
    json.dump(out, open("docs/evidence/p904/stage3_diagnostics.json", "w"), indent=1)


if __name__ == "__main__":
    main()
