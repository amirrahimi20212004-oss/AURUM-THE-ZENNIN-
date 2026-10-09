"""P912 Phase 0 — reproduce every P911 H1 number from raw data and code.

Recomputes, with P911's committed code (imported unchanged from
../p911), the discovery, validation and holdout trades of all three
hypotheses and compares them trade by trade with the committed
results_prehold.json / results_holdout.json; then re-derives each
headline figure P912 must audit. The holdout is RE-READ here for
reproduction only (same frozen rules, no new parameter); P911's
holdout_lock.json is not touched and this re-read is logged in
docs/evidence/p912/reproduction.json.

Writes docs/evidence/p912/reproduction.json.
"""

from __future__ import annotations

import json
import math
import sys
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve()
P911 = HERE.parents[1] / "p911"
sys.path.insert(0, str(P911))

import rules as RL  # noqa: E402, N812
import run as RUN  # noqa: E402, N812
import stats as ST  # noqa: E402, N812

ROOT = HERE.parents[5]
EV11 = ROOT / "docs" / "evidence" / "p911"
OUT = ROOT / "docs" / "evidence" / "p912" / "reproduction.json"
KEYS = ("r_gross", "r_optimistic", "r_base", "r_conservative", "r_flip_base")


def same(a, b):
    if len(a) != len(b):
        return False, f"count {len(a)} vs {len(b)}"
    worst = 0.0
    for x, y in zip(a, b, strict=True):
        if (x["date"], x["inst"], x["d"], x["entry_bar"]) != (y["date"], y["inst"], y["d"], y["entry_bar"]):
            return False, f"trade identity differs at {x['date']} {x['inst']}"
        for k in KEYS:
            if x[k] is None or y[k] is None:
                if x[k] != y[k]:
                    return False, k
                continue
            worst = max(worst, abs(x[k] - y[k]))
    return worst < 1e-12, f"max abs diff {worst:.3g}"


def main():
    pre = json.loads((EV11 / "results_prehold.json").read_text())
    hold = json.loads((EV11 / "results_holdout.json").read_text())
    data = {p: {pair: RUN.load(pair, p) for pair in RUN.PRIMARY + RUN.TRANSFER}
            for p in ("discovery", "validation", "holdout")}
    out = {"reread_utc": datetime.now(UTC).isoformat(timespec="seconds"),
           "note": "holdout re-read for reproduction only; rules unchanged", "hypotheses": {}}
    for h, fn in RL.RULES.items():
        dv = [t for p in ("discovery", "validation") for pair in RUN.PRIMARY
              for t in RUN.run_rule(fn, data[p][pair], {})]
        ho = [t for pair in RUN.PRIMARY for t in RUN.run_rule(fn, data["holdout"][pair], {})]
        ok_dv, why_dv = same(dv, pre["hypotheses"][h]["trades_dv"])
        ok_ho, why_ho = same(ho, hold["hypotheses"][h]["trades"])
        out["hypotheses"][h] = {"disc_val_trades_identical": ok_dv, "disc_val_detail": why_dv,
                                "holdout_trades_identical": ok_ho, "holdout_detail": why_ho}
        print(h, ok_dv, why_dv, ok_ho, why_ho, flush=True)

    h1 = pre["hypotheses"]["H1_OPEN_DRIFT"]
    tr = h1["trades_dv"]
    disc = [t for t in tr if t["date"] < "2020"]
    val = [t for t in tr if t["date"] >= "2020"]
    ht = hold["hypotheses"]["H1_OPEN_DRIFT"]["trades"]
    allt = tr + ht
    rec = {}
    for name, xs in (("discovery", disc), ("validation", val), ("disc_val", tr), ("holdout", ht),
                     ("all_periods", allt)):
        rec[name] = {c: ST.clustered(xs, "r_" + c) for c in ("gross", "base", "conservative")}
        rec[name]["boot_base"] = ST.block_bootstrap(xs, "r_base")
        rec[name]["describe_base"] = ST.describe(xs, "r_base")
    pv = {"discovery": {}, "validation": {}}
    for h in RL.RULES:
        trs = pre["hypotheses"][h]["trades_dv"]
        pv["discovery"][h] = ST.clustered([t for t in trs if t["date"] < "2020"], "r_base")["p"]
        pv["validation"][h] = ST.clustered([t for t in trs if t["date"] >= "2020"], "r_base")["p"]
    rec["holm"] = {k: ST.holm(v) for k, v in pv.items()}
    rec["holm_matches_committed"] = all(
        math.isclose(rec["holm"][p][h], pre["holm"][p][h], abs_tol=1e-12)
        for p in pv for h in RL.RULES)
    yrs = {}
    for t in tr:
        yrs.setdefault(t["date"][:4], []).append(t["r_base"])
    rec["by_year_sum_base"] = {y: sum(v) for y, v in sorted(yrs.items())}
    tot = sum(t["r_base"] for t in tr)
    rec["share_of_disc_val_sum_from_2018"] = rec["by_year_sum_base"]["2018"] / tot
    rec["disc_val_mean_ex_2018"] = ST.clustered([t for t in tr if not t["date"].startswith("2018")], "r_base")
    g, b = rec["all_periods"]["gross"]["mean"], rec["all_periods"]["base"]["mean"]
    rec["p911_breakeven_x_base"] = g / (g - b)
    w = min(allt, key=lambda t: t["r_base"])
    rec["worst_trade"] = w
    out["H1"] = rec
    out["controls_committed"] = {k: h1[k] for k in ("random_direction", "day_shift", "placebo_clock_1230")}
    out["transfer_GER40_committed"] = {"disc_val": h1["transfer_GER40_dv"]["base"],
                                       "holdout": hold["hypotheses"]["H1_OPEN_DRIFT"]["transfer_GER40"]["base"]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=str))
    for k in ("discovery", "validation", "disc_val", "holdout", "all_periods"):
        x = rec[k]
        print(k, {c: (round(x[c]["mean"], 4), round(x[c]["t"], 2)) for c in ("gross", "base", "conservative")},
              "boot", [round(v, 4) for v in x["boot_base"]], "ex-top1%", round(x["describe_base"]["mean_ex_top1pct"], 4))
    print("holm", rec["holm"], rec["holm_matches_committed"])
    print("2018 share", round(rec["share_of_disc_val_sum_from_2018"], 3), "ex-2018", round(rec["disc_val_mean_ex_2018"]["mean"], 4),
          "be_x_base", round(rec["p911_breakeven_x_base"], 3), "worst", w["date"], w["inst"], round(w["r_base"], 4))


if __name__ == "__main__":
    main()
