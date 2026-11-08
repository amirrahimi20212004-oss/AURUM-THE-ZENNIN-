"""Render result tables (markdown) from results/*.json so documents never hand-copy numbers."""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results"


def f(x, d=3):
    return "—" if x is None or (isinstance(x, float) and x != x) else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def main_table(res, split, prefix=""):
    rows = ["| ID | n | sessions | mean net R [95% CI] | P(+1R first) [95% CI] | C-rand mean | C-time mean | p vs C-rand | p vs C-time |",
            "|---|---|---|---|---|---|---|---|---|"]
    for v, s in res[split].items():
        rows.append(f"| {prefix}{v} | {s['n']} | {s['sessions']} | {f(s['mean_r'])} [{f(s['ci_lo'])}, {f(s['ci_hi'])}] | "
                    f"{f(s['p1r'])} [{f(s['p1r_lo'])}, {f(s['p1r_hi'])}] | {f(s['rand_ctrl_mean'])} | {f(s['time_ctrl_mean'])} | "
                    f"{f(s['rand_p'])} | {f(s['time_p'])} |")
    return "\n".join(rows)


def gate_table(g, pkey_dev="holm_p_dev", pkey_val="holm_p_val", prefix=""):
    rows = ["| ID | G1 DEV mean>0 | G2 supported | G3 robust OOS | Holm p DEV | Holm p VAL |", "|---|---|---|---|---|---|"]
    for v, x in g.items():
        rows.append(f"| {prefix}{v} | {'PASS' if x['G1'] else 'FAIL'} | {'PASS' if x['G2'] else 'FAIL'} | {'PASS' if x['G3'] else 'FAIL'} | "
                    f"{f(x[pkey_dev])} | {f(x[pkey_val])} |")
    return "\n".join(rows)


def filter_table(fv):
    rows = ["| Split | Filter | signals with / without | mean R with | mean R without | difference [95% CI] |", "|---|---|---|---|---|---|"]
    for sp in ("DEV", "VAL"):
        for k, x in fv[sp].items():
            if isinstance(x, dict):
                rows.append(f"| {sp} | {k} | {x['n_with']} / {x['n_without']} | {f(x['mean_with'])} | {f(x['mean_without'])} | "
                            f"{f(x['diff'])} [{f(x['diff_lo'])}, {f(x['diff_hi'])}] |")
    return "\n".join(rows)


def exec_table(x):
    order = ["zero_cost", "base", "stress", "mnq_costs", "optimistic_ordering", "latency_+1bar", "no_spike_extra",
             "stop_20", "stop_30", "target_1R", "stop_10", "stop_15", "runner_2R", "tol_3", "tol_8"]
    rows = ["| ID | " + " | ".join(order) + " | same-bar ambiguity |", "|" + "---|" * (len(order) + 2)]
    for v, d in x.items():
        rows.append(f"| {v} | " + " | ".join(f(d[k]["mean_r"]) if k in d and d[k].get("n") else "—" for k in order)
                    + f" | {f(d['ambiguous_share'])} |")
    return "\n".join(rows)


def prop_table(p):
    rows = ["| Strategy | Sizing | Rulebook template | P(pass) | P(≥1 payout) | E[cash to trader] per attempt (= break-even total fee) | 5–95% | median eval days |",
            "|---|---|---|---|---|---|---|---|"]
    for k, x in p["results"].items():
        a, b, c = k.split("|")
        rows.append(f"| {a} | {b} | {c} | {f(x['p_pass'])} | {f(x['p_payout'])} | ${x['exp_paid_per_attempt']:,.0f} | "
                    f"${x['exp_paid_ci'][0]:,.0f}–${x['exp_paid_ci'][1]:,.0f} | {f(x['median_eval_days'], 0)} |")
    return "\n".join(rows)


if __name__ == "__main__":
    import sys
    m = json.load(open(R / "main_results.json"))
    n1 = json.load(open(R / "n1_results.json"))
    out = {"MAIN_DEV": main_table(m, "DEV"), "MAIN_VAL": main_table(m, "VAL"), "GATES": gate_table(m["gates"]),
           "FILTERS": filter_table(m["filter_value"]), "N1_DEV": main_table(n1, "DEV", "N1-"),
           "N1_VAL": main_table(n1, "VAL", "N1-"),
           "N1_GATES": gate_table(n1["gates"], "holm18_p_dev", "holm18_p_val", "N1-"),
           "EXEC": exec_table(json.load(open(R / "execution_sensitivity.json")))}
    if (R / "prop_lifecycle.json").exists():
        out["PROP"] = prop_table(json.load(open(R / "prop_lifecycle.json")))
    json.dump(out, open(R / "tables.json", "w"), indent=1)
    for k, v in out.items():
        print(f"\n### {k}\n{v}")
