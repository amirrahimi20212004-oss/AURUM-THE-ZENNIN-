"""P905 — derived tables from the stage JSON. `python tables.py` prints
markdown and writes docs/evidence/p905/tables.json for the report."""

from __future__ import annotations

import json
from collections import defaultdict

from registry import INCOMPLETE, REGISTRY
from study import OUT


def load(name):
    p = OUT / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else None


def pct(x, d=1):
    return "—" if x is None else f"{100 * x:.{d}f}%"


def usd(x):
    return "—" if x is None else f"${x:,.0f}"


def geometry():
    rows = []
    for g in REGISTRY:
        tgt = " / ".join(f"{t / g.size:.0%}" for t, _ in g.phases) or "none"
        rows.append({
            "key": g.key, "firm": g.firm, "product": g.product,
            "model": g.model, "market": g.market, "size": g.size,
            "fee": g.fee, "monthly": g.monthly, "reset": g.reset,
            "activation": g.activation, "target": tgt,
            "min_days": [m for _, m in g.phases],
            "eval_dd": g.eval_dd / g.size if g.phases else None,
            "eval_kind": g.eval_kind if g.phases else None,
            "eval_daily": (g.eval_daily / g.size) if g.eval_daily else None,
            "eval_consistency": g.eval_consistency,
            "eval_max_days": g.eval_max_days,
            "f_dd": g.f_dd / g.size, "f_kind": g.f_kind,
            "f_daily": (g.f_daily / g.size) if g.f_daily else None,
            "f_consistency": g.f_consistency,
            "first_days": g.first_days, "cycle_days": g.cycle_days,
            "win_days": g.win_days, "buffer": g.buffer, "gate": g.gate,
            "pay_cap": g.pay_cap, "min_wd": g.min_wd, "split": g.split,
            "refund": g.refund, "overnight": g.overnight, "news": g.news,
            "max_pos": g.max_pos, "scaling": g.scaling,
            "grades": g.grades, "sources": list(g.sources),
        })
    return rows


def ranking(sw):
    out = defaultdict(dict)
    for r in sw["confirm"]:
        parts = r["label"].split("|")
        if parts[0] == "CONFIRM":
            obj, key, e = parts[1], parts[2], parts[3]
            cfg = r["spec"]
            out[(key, e)][obj] = {
                **{k: r[k] for k in ("ecav", "ecav_se", "p_pass", "p_pay90",
                                     "p_pay", "t_first_med", "income",
                                     "fees", "eff", "payouts_yr",
                                     "survival", "p_loss", "net_p10",
                                     "net_p90")},
                "k_eval": cfg["policy"]["k_eval"],
                "k_funded": cfg["policy"]["k_funded"],
                "w": cfg["streams"][0][0], "n": cfg["streams"][0][2]}
        elif parts[0] == "REF":
            key, e = parts[1], parts[2]
            out[(key, e)]["ref"] = {k: r[k] for k in (
                "ecav", "ecav_se", "p_pass", "p_pay90", "p_pay",
                "t_first_med", "eff", "survival", "payouts_yr")}
    rows = []
    for (key, e), d in out.items():
        rows.append({"key": key, "edge": e, **d})
    # Pareto dominance on the ECAV-optimal configuration
    for e in {r["edge"] for r in rows}:
        grp = [r for r in rows if r["edge"] == e and "ecav" in r]
        for r in grp:
            a = r["ecav"]
            dom = []
            for o in grp:
                if o is r:
                    continue
                b = o["ecav"]
                t_a = a["t_first_med"] or 999
                t_b = b["t_first_med"] or 999
                ge = (b["ecav"] >= a["ecav"] and
                      o["p_pay90"]["p_pay90"] >= r["p_pay90"]["p_pay90"] and
                      t_b <= t_a and (b["survival"] or 0) >= (a["survival"] or 0))
                gt = (b["ecav"] > a["ecav"] + 2 * b["ecav_se"] or
                      o["p_pay90"]["p_pay90"] > r["p_pay90"]["p_pay90"] + 0.01)
                if ge and gt:
                    dom.append(o["key"])
            r["dominated_by"] = dom
    rows.sort(key=lambda r: (r["edge"], -r["ecav"]["ecav"]))
    return rows


def grid_profile(sw, key, e="e0.0", obj="ecav", tol=None):
    """The near-optimal region for one account: configurations whose
    selection-run objective is within 2 standard errors of the best."""
    cells = [r for r in sw["grid"]
             if r["label"].startswith(f"{key}|{e}|")]
    best = max(cells, key=lambda r: r[obj])
    if tol is None:
        tol = 2 * best["ecav_se"] if obj == "ecav" else 0.02
    near = [r for r in cells if r[obj] >= best[obj] - tol]
    agg = defaultdict(set)
    for r in near:
        for p in r["label"].split("|")[2:]:
            agg[p.rstrip("0123456789.")].add(p)
    return {"best": best["label"], "n_near": len(near), "of": len(cells),
            "near": {k: sorted(v) for k, v in agg.items()}}


def marginal(sw, key, e="e0.0", obj="ecav"):
    """Mean objective by each grid dimension's level (the others averaged)."""
    cells = [r for r in sw["grid"] if r["label"].startswith(f"{key}|{e}|")]
    out = defaultdict(lambda: defaultdict(list))
    for r in cells:
        for p in r["label"].split("|")[2:]:
            dim = p.rstrip("0123456789.")
            out[dim][p].append(r[obj])
    return {d: {lv: sum(v) / len(v) for lv, v in lv_.items()}
            for d, lv_ in out.items()}


def main():
    res = {"geometry": geometry(), "incomplete": INCOMPLETE}
    sw = load("sweep")
    if sw:
        res["ranking"] = ranking(sw)
        res["profiles"] = {}
        for key in {r["label"].split("|")[0] for r in sw["grid"]}:
            res["profiles"][key] = {
                e: {"ecav": grid_profile(sw, key, e, "ecav"),
                    "p_pay90": grid_profile(sw, key, e, "p_pay90"),
                    "marg_ecav": marginal(sw, key, e, "ecav"),
                    "marg_pay90": marginal(sw, key, e, "p_pay90")}
                for e in ("e0.0", "e0.02")}
    (OUT / "tables.json").write_text(json.dumps(res, indent=1, default=str))
    if sw:
        print("| account | edge | ECAV | se | P(pay90) | P(pay 12m) | t1 | fees | "
              "eff | surv | pay/yr | cfg | dominated by |")
        for r in res["ranking"]:
            a = r["ecav"]
            print(f"| {r['key']} | {r['edge']} | {usd(a['ecav'])} | "
                  f"{a['ecav_se']:.0f} | {pct(r['p_pay90']['p_pay90'])} | "
                  f"{pct(a['p_pay'])} | {a['t_first_med']} | {usd(a['fees'])} | "
                  f"{a['eff'] and round(a['eff'], 2)} | {pct(a['survival'], 0)} | "
                  f"{a['payouts_yr']:.2f} | ke{a['k_eval']} kf{a['k_funded']} "
                  f"w{a['w']} n{a['n']} | {', '.join(r['dominated_by'])} |")


if __name__ == "__main__":
    main()
