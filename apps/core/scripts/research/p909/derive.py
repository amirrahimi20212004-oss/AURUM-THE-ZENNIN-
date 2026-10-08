"""P909 — derive Phase 3 (edge vs geometry) and Phase 5 (architecture by
edge level) from study.json; writes derived.json."""

from __future__ import annotations

import json
import statistics as st
from pathlib import Path

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p909"
FRICTION = 0.06
LEVELS = {"no edge": 0.0, "+0.01R": 0.01, "+0.02R": 0.02, "+0.05R": 0.05}


def main():
    d = json.loads((OUT / "study.json").read_text())
    best = {(r["key"], r["edge"], r["single"]): r for r in d["best"]}
    keys = sorted({k for k, _, _ in best})
    out = {"worlds": {}}
    for world, shift in (("frictionless", 0.0), ("base friction 0.06 R", FRICTION)):
        w = {}
        for lab, g in LEVELS.items():
            e = round(g - shift, 2)
            if not any((k, e, False) in best for k in keys):
                continue
            prog = {k: best[(k, e, False)] for k in keys}
            one = {k: best[(k, e, True)] for k in keys}
            ec = {k: v["ecav"] for k, v in prog.items()}
            top_ev = max(ec, key=ec.get)
            top_pay = max(prog, key=lambda k, prog=prog: prog[k]["p_pay"])
            top_rep = max(prog, key=lambda k, prog=prog: prog[k]["p_repeat"])
            w[lab] = {
                "net_edge": e,
                "max_ECAV": [top_ev, ec[top_ev], prog[top_ev]["p_pay"]],
                "max_P_payout": [top_pay, prog[top_pay]["p_pay"], ec[top_pay]],
                "max_repeatable": [top_rep, prog[top_rep]["p_repeat"], ec[top_rep]],
                "geometry_best_minus_median": ec[top_ev] - st.median(ec.values()),
                "geometry_best_minus_worst": ec[top_ev] - min(ec.values()),
                "single_account_EV": {k: v["ecav"] for k, v in one.items()},
                "programme": {k: {x: v[x] for x in ("ecav", "p_pay", "p_pay90",
                                                    "p_repeat", "p_loss")}
                              for k, v in prog.items()},
            }
        # value of edge increments on the account that is best at no edge
        if "no edge" in w:
            base_acct = w["no edge"]["max_ECAV"][0]
            base_ev = w["no edge"]["max_ECAV"][1]
            w["edge_increments_on_best_account"] = {
                lab: w[lab]["programme"][base_acct]["ecav"] - base_ev
                for lab in LEVELS if lab in w and lab != "no edge"}
            w["edge_increments_on_best_account"]["account"] = base_acct
        out["worlds"][world] = w
    (OUT / "derived.json").write_text(json.dumps(out, indent=1))
    for world, w in out["worlds"].items():
        print("==", world)
        for lab, v in w.items():
            if lab == "edge_increments_on_best_account":
                print("  edge increments", v)
                continue
            print(f"  {lab:8s} net {v['net_edge']:+.2f} maxEV {v['max_ECAV'][0]} {v['max_ECAV'][1]:.0f} "
                  f"(Ppay {v['max_ECAV'][2]:.2f}) | maxPpay {v['max_P_payout'][0]} {v['max_P_payout'][1]:.2f} "
                  f"(EV {v['max_P_payout'][2]:.0f}) | maxRep {v['max_repeatable'][0]} {v['max_repeatable'][1]:.2f} | "
                  f"geom best-med {v['geometry_best_minus_median']:.0f} best-worst {v['geometry_best_minus_worst']:.0f}")


if __name__ == "__main__":
    main()
