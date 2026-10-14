"""Run the pre-registered strategy validation (STRATEGY_PREREGISTRATION.md) on NQ.F bars.

    python run_strategy_validation.py --candles /path/outside/repo/nqf_1m.csv.gz

Writes results/strategy_validation.json and results/strategy_trades.csv.gz (R and points only, no
vendor price levels). Raw bars stay outside the repository.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from pcae import strategies as ST

HERE = Path(__file__).resolve().parent
PREREG = HERE / "STRATEGY_PREREGISTRATION.md"
PREREG_SHA = "aadcc535d6f0d84c"  # first 16 hex of the frozen file's sha256


def holm(p: dict) -> dict:
    items = sorted((v, k) for k, v in p.items() if v is not None)
    m, run, out = len(items), 0.0, {}
    for i, (v, k) in enumerate(items):
        run = max(run, min(1.0, (m - i) * v))
        out[k] = run
    return {k: out.get(k) for k in p}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candles", type=Path, required=True)
    ap.add_argument("--null-runs", type=int, default=1000)
    a = ap.parse_args()
    sha = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    if not sha.startswith(PREREG_SHA):
        raise SystemExit(f"STOPPED: pre-registration changed ({sha[:16]})")
    sessions, audit = ST.load_sessions(a.candles)
    base = ST.run_all(sessions, 1.0)
    stress = ST.run_all(sessions, 2.0)
    hold_sessions = [s for s in sessions if ST.split_of(s.d) == "holdout"]
    null = ST.null_totals(hold_sessions, a.null_runs)
    out = {"prereg_sha256": sha, "data_audit": {k: audit[k] for k in ("bars", "first_utc", "last_utc", "clock_ratios")},
           "eligible_sessions": len(sessions), "splits": {}, "strategies": {}}
    for name, _, _ in ST.SPLITS:
        out["splits"][name] = sum(1 for s in sessions if ST.split_of(s.d) == name)
    out["null_holdout"] = {"runs": a.null_runs, "mean": float(null.mean()), "p95": float(np.percentile(null, 95)),
                           "p05": float(np.percentile(null, 5))}
    pvals = {}
    for name, trades in base.items():
        by = {sp: [t for t in trades if t.split == sp] for sp, _, _ in ST.SPLITS}
        hold = by["holdout"]
        pvals[name] = ST.stationary_bootstrap_p([t.net_r for t in hold])
        years = {}
        for t in trades:
            years[t.date[:4]] = years.get(t.date[:4], 0.0) + t.net_r
        total = sum(years.values())
        st_hold = [t for t in stress[name] if t.split == "holdout"]
        out["strategies"][name] = {
            "full": ST.stats(trades), **{sp: ST.stats(v) for sp, v in by.items()},
            "holdout_2x_cost": ST.stats(st_hold), "by_year_net_r": {k: round(v, 3) for k, v in sorted(years.items())},
            "max_year_share": (max(years.values()) / total) if total > 0 else None,
            "exit_reasons": {r: sum(1 for t in trades if t.exit_reason == r) for r in {t.exit_reason for t in trades}},
            "ambiguous_bars": sum(t.ambiguous for t in trades),
            "holdout_total_r": float(sum(t.net_r for t in hold)), "holdout_bootstrap_p": pvals[name],
        }
    adj = holm(pvals)
    for name, r in out["strategies"].items():
        c = {
            "1_positive_all_splits": all(r[sp].get("mean_net_r", -1) > 0 for sp, _, _ in ST.SPLITS),
            "2_holdout_bootstrap_holm_lt_0.05": adj[name] is not None and adj[name] < 0.05,
            "3_beats_null_p95": r["holdout_total_r"] > out["null_holdout"]["p95"],
            "4_holdout_positive_at_2x_cost": r["holdout_2x_cost"].get("mean_net_r", -1) > 0,
            "5_no_year_over_50pct": r["max_year_share"] is not None and r["max_year_share"] <= 0.5,
        }
        r["holm_p"] = adj[name]
        r["criteria"] = c
        r["verdict"] = "VALIDATED" if all(c.values()) else "NOT VALIDATED (EMPIRICAL-UNVALIDATED)"
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "strategy_validation.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    keep = ("strategy", "date", "split", "direction", "entry_minute", "exit_minute", "exit_reason", "r_points",
            "gross_points", "net_points", "net_r", "mae_r", "mfe_r", "ambiguous")
    with gzip.open(HERE / "results" / "strategy_trades.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keep)
        w.writeheader()
        for trades in base.values():
            for t in ST.to_dicts(trades):
                w.writerow({k: t[k] for k in keep})
    print(json.dumps({k: {"verdict": v["verdict"], "full": v["full"].get("mean_net_r"),
                          "holdout": v["holdout"].get("mean_net_r"), "n": v["full"].get("n")}
                      for k, v in out["strategies"].items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
