"""P912 — corrected-data reassessment of P911's hypotheses (frozen in
01-preregistration.md, section B).

The defect: P911's tape forward-fills missing minutes (up to 5% of a
session) and the simulator treats those fabricated flat bars as
executable prices and as stop-free intervals. The repair is an
OUTCOME-INDEPENDENT data rule: a session is usable only if it has NO
forward-filled minute (Bars.filled == 0). Rules, parameters, costs,
periods, controls and the status rule are P911's, unchanged; only the
session list changes. (Excluding trades whose own holding window touched
a gap would be outcome-dependent -- winners hold longer and cross more
gaps -- and is reported only as a biased sensitivity in ffill_audit.json.)

This is a re-analysis of data already seen in P911, not an independent
test: it can demote H1, never validate it.
Writes docs/evidence/p912/repair_results.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "p911"))
import rules as RL  # noqa: E402, N812
import run as RUN  # noqa: E402, N812
import stats as ST  # noqa: E402, N812
import tape as T  # noqa: E402, N812

OUT = HERE.parents[5] / "docs" / "evidence" / "p912" / "repair_results.json"
PERIODS = ("discovery", "validation", "holdout")


def usable(sessions):
    """The repair: keep only sessions without any forward-filled minute.
    History links (`prev`) are untouched, so D20/M20 are computed exactly
    as in P911."""
    return [s for s in sessions if s.filled == 0]


def analyse(data):
    res = {}
    for h, fn in RL.RULES.items():
        r = {}
        prim = {p: [t for pair in RUN.PRIMARY for t in RUN.run_rule(fn, data[p][pair], {})]
                for p in PERIODS}
        for p in PERIODS:
            r[p] = RUN.summarise(prim[p])
        dv = prim["discovery"] + prim["validation"]
        r["disc_val"] = RUN.summarise(dv)
        r["by_instrument_dv"] = {T.HD_NAME[pair]: ST.clustered(
            [t for t in dv if t["inst"] == T.HD_NAME[pair]], "r_base") for pair in RUN.PRIMARY}
        yrs = {}
        for t in dv + prim["holdout"]:
            yrs.setdefault(t["date"][:4], []).append(t)
        r["by_year_base"] = {y: ST.clustered(v, "r_base") for y, v in sorted(yrs.items())}
        r["transfer_GER40_dv"] = RUN.summarise(
            [t for p in ("discovery", "validation") for t in RUN.run_rule(fn, data[p]["GRXEUR"], {})])
        r["random_direction"] = RUN.random_direction_p(dv) if dv else None
        sh = [t for p in ("discovery", "validation") for pair in RUN.PRIMARY
              for t in RUN.shifted(fn, data[p][pair], {})]
        r["day_shift"] = ST.clustered(sh, "r_base")
        if h == "H1_OPEN_DRIFT":
            pc = [t for p in ("discovery", "validation") for pair in RUN.PRIMARY
                  for t in RUN.run_rule(fn, data[p][pair], {"anchor": 180}, ("base",))]
            r["placebo_clock_1230"] = ST.clustered(pc, "r_base")
        cells = []
        for params in RL.PERTURB[h]:
            tr = [t for p in ("discovery", "validation") for pair in RUN.PRIMARY
                  for t in RUN.run_rule(fn, data[p][pair], params, ("base",))]
            cells.append({"params": params, **ST.clustered(tr, "r_base")})
        r["perturbation"] = cells
        r["trades_dv"] = dv
        r["trades_holdout"] = prim["holdout"]
        res[h] = r
    holm = {p: ST.holm({h: res[h][p]["base"]["p"] for h in RL.RULES}) for p in ("discovery", "validation")}
    return res, holm


def status(h, r, holm):
    dv = r["disc_val"]
    cells = r["perturbation"]
    c = {"leak_ok": True, "dv": dv["base"], "disc_holm": holm["discovery"][h],
         "val_holm": holm["validation"][h], "hold": r["holdout"]["base"],
         "cons_dv_mean": dv["conservative"]["mean"], "cons_hold_mean": r["holdout"]["conservative"]["mean"],
         "rand_p": r["random_direction"]["p"], "shift_t": r["day_shift"]["t"],
         "shift_mean": r["day_shift"]["mean"],
         "robust_share": sum(1 for x in cells if (x["mean"] or 0) > 0) / len(cells),
         "inst_positive": all((x["mean"] or 0) > 0 for x in r["by_instrument_dv"].values()),
         "ex_top_mean": dv["describe_base"].get("mean_ex_top1pct")}
    return ST.status(c)


def main():
    full = {p: {pair: RUN.load(pair, p) for pair in RUN.PRIMARY + RUN.TRANSFER} for p in PERIODS}
    data = {p: {pair: usable(v) for pair, v in d.items()} for p, d in full.items()}
    counts = {p: {T.HD_NAME[k]: [len(full[p][k]), len(v)] for k, v in d.items()} for p, d in data.items()}
    res, holm = analyse(data)
    out = {"sessions_valid_vs_usable": counts, "holm": holm, "hypotheses": res, "status": {}}
    for h in RL.RULES:
        st, why = status(h, res[h], holm)
        out["status"][h] = {"status_under_p911_rule": st, "reason": why}
        x = res[h]
        print(h, {p: (round(x[p]["base"]["mean"], 4), round(x[p]["base"]["t"], 2), x[p]["base"]["n"])
                  for p in ("discovery", "validation", "disc_val", "holdout")},
              "gross dv", round(x["disc_val"]["gross"]["mean"], 4), "|", st, flush=True)
    print(counts, holm)
    OUT.write_text(json.dumps(out, indent=0, default=str))


if __name__ == "__main__":
    main()
