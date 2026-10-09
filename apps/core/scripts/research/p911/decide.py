"""P911 — evidence states from committed results, mechanically.

    python3 decide.py prehold   -> evidence_states_prehold.json (before the holdout)
    python3 decide.py final     -> evidence_states.json (after the holdout)

`leak_ok` is the outcome of the leakage and timestamp tests, run here
with pytest; every other criterion is read from results JSON. The rule
itself is stats.status, frozen in 03-preregistration.md.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import rules as RL  # noqa: N812
import run as RUN  # noqa: N812
import sim as S  # noqa: N812
import stats as ST  # noqa: N812

ROOT = Path(__file__).resolve().parents[5]
EV = ROOT / "docs" / "evidence" / "p911"
LEAK_TESTS = "view_refuses or ignore_the_future or scales_use_only or loader_rejects"


def leak_ok():
    core = ROOT / "apps" / "core"
    r = subprocess.run([str(core / ".venv" / "bin" / "pytest"), "-q", "-p", "no:cacheprovider",
                        "tests/test_p911_intraday.py", "-k", LEAK_TESTS],
                       cwd=core, capture_output=True, text=True, check=False)
    return r.returncode == 0, r.stdout.strip().splitlines()[-1]


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True,
                          check=False).stdout.strip()


def criteria(h, pre, hold, leak):
    v = pre["hypotheses"][h]
    dv = v["disc_val"]
    cells = v["perturbation"]
    c = {
        "leak_ok": leak,
        "dv": dv["base"],
        "disc_holm": pre["holm"]["discovery"][h],
        "val_holm": pre["holm"]["validation"][h],
        "hold": None,
        "cons_dv_mean": dv["conservative"]["mean"],
        "cons_hold_mean": None,
        "rand_p": v["random_direction"]["p"],
        "shift_t": v["day_shift"]["t"],
        "shift_mean": v["day_shift"]["mean"],
        "robust_share": sum(1 for x in cells if (x["mean"] or 0) > 0) / len(cells),
        "inst_positive": all((x["mean"] or 0) > 0 for x in v["by_instrument_dv"].values()),
        "ex_top_mean": dv["describe_base"].get("mean_ex_top1pct"),
    }
    if hold is not None:
        hh = hold["hypotheses"][h]["holdout"]
        c["hold"] = hh["base"]
        c["cons_hold_mean"] = hh["conservative"]["mean"]
    return c


def record(h, pre, hold, c, state, reason):
    v = pre["hypotheses"][h]
    reg = json.loads((EV / "02-hypothesis-register.json").read_text())
    spec = next(x for x in reg["candidates"] if x["id"] == h)
    out = {
        "candidate": h, "hypothesis": spec["phenomenon"], "rule": spec["signal"],
        "datasets": {"primary": "HistData M1 SPXUSD+NSXUSD (hd_manifest.json)",
                     "transfer": "HistData M1 GRXEUR"},
        "code_version": {"preregistration_commit": "5cbcaffc15e2e6386a0dcb20e69555679a3e7fb2",
                         "head_at_decision": git("rev-parse", "HEAD")},
        "sample_boundaries": {k: [str(a), str(b)] for k, (a, b) in RUN.PERIODS.items()},
        "cost_assumptions": {k: vars(x) for k, x in S.SCENARIOS.items()} | {"conservative_rt_bp": S.COST_CONS_BP},
        "primary_metric": "pooled US500+US100 mean net R per trade, base costs",
        "disc_val": {k: v["disc_val"][k] for k in ("gross", "optimistic", "base", "conservative")},
        "disc_val_bootstrap_95": v["disc_val"]["boot_base"],
        "mde_80_disc_val": ST.mde(v["disc_val"]["base"]["se"]),
        "multiplicity": {"method": "Holm over 3 primary tests per period, one-sided 0.05",
                         "discovery_adj_p": c["disc_holm"], "validation_adj_p": c["val_holm"],
                         "not_corrected_for": "earlier Aurum searches (P818 9,450 / P828 1,936 / P834 236 cells)"},
        "negative_controls": {"random_direction": v["random_direction"], "day_shift": v["day_shift"],
                              "placebo_clock_1230": v.get("placebo_clock_1230"),
                              "transfer_GER40_base": v["transfer_GER40_dv"]["base"]},
        "robustness": {"perturbation_positive_share": c["robust_share"],
                       "by_instrument": v["by_instrument_dv"],
                       "mean_ex_top1pct": c["ex_top_mean"]},
        "status": state, "reason": reason,
    }
    if hold is not None:
        hh = hold["hypotheses"][h]
        out["holdout"] = {k: hh["holdout"][k] for k in ("gross", "optimistic", "base", "conservative")}
        out["holdout_bootstrap_95"] = hh["holdout"]["boot_base"]
        out["holdout_mde_80"] = ST.mde(hh["holdout"]["base"]["se"])
        out["holdout_by_instrument"] = hh["by_instrument"]
        out["holdout_transfer_GER40_base"] = hh["transfer_GER40"]["base"]
        out["holdout_random_direction"] = hh["random_direction"]
    return out


def main(stage):
    pre = json.loads((EV / "results_prehold.json").read_text())
    hold = json.loads((EV / "results_holdout.json").read_text()) if stage == "final" else None
    ok, line = leak_ok()
    rows = []
    for h in RL.RULES:
        c = criteria(h, pre, hold, ok)
        state, reason = ST.status(c)
        rows.append(record(h, pre, hold, c, state, reason))
        print(h, state, "|", reason)
    name = "evidence_states_prehold.json" if stage == "prehold" else "evidence_states.json"
    (EV / name).write_text(json.dumps({"stage": stage, "leakage_tests": line, "candidates": rows},
                                      indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1])
