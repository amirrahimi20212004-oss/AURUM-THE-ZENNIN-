"""Read-only appendices for the forensic dossier.

Appendix A: every EXPERIMENT_REGISTRY.csv row, verbatim fields.
Appendix B: per-variant trade statistics ALREADY STORED in two_model/results/*.json (no new statistic is computed;
            fields are copied and rounded only). Writes research/dossier/APPENDIX_*.md only.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent


def esc(s: str) -> str:
    return (s or "").replace("|", "/").replace("\n", " ").strip()


def appendix_a() -> None:
    rows = list(csv.DictReader(open(R / "two_model/EXPERIMENT_REGISTRY.csv")))
    lines = ["# Appendix A: Experiment registry (verbatim, 117 rows)", "",
             "Source: `research/two_model/EXPERIMENT_REGISTRY.csv` (append-only). Copied without editing; `|` "
             "replaced by `/`. Columns `mechanism`, `controls` and `gates` are in the CSV.", ""]
    for i, x in enumerate(rows, 1):
        lines += [f"## A{i}. {esc(x['experiment_id'])}  ({esc(x['family'])}, model {esc(x['model'])})", "",
                  "| Field | Value |", "|---|---|"]
        for k in ("hypothesis", "data_required", "data_status", "splits", "primary_metric", "controls", "gates",
                  "status", "preregistered_utc", "result_summary", "verdict"):
            lines.append(f"| {k} | {esc(x[k]) or '—'} |")
        lines.append("")
    (OUT / "APPENDIX_A_EXPERIMENT_REGISTRY.md").write_text("\n".join(lines) + "\n")


def appendix_b() -> None:
    lines = ["# Appendix B: Two-model per-variant statistics (copied from stored results)", "",
             "Sources: `research/two_model/results/main_results.json`, `n1_results.json`, `v2_results.json`, "
             "`execution_sensitivity.json`. Nothing here is recomputed. R = per-trade net R after base costs "
             "($4.50 RT + 1 tick in/out, +1 tick on volatility-spike stop bars). VAL = 2022-01-01 → 2023-12-31 "
             "(LSE tape), evaluated on 2026-11-08. Holdout 2024-01-01 → 2026-11-06 never evaluated "
             "(`holdout.py`: no G3 survivor). Profit factor, maximum drawdown and Sharpe were **not computed** "
             "by these studies.", "",
             "| File | Split | Variant | n | Mean R | 95% CI | Total R | Win rate | P(+1R first) | Exit shares | "
             "Random-control mean R | p vs control |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for fname in ("main_results.json", "n1_results.json", "v2_results.json"):
        m = json.load(open(R / "two_model/results" / fname))
        for split in ("DEV", "VAL"):
            for var, s in m[split].items():
                rs = ", ".join(f"{k} {v:.3f}" for k, v in s.get("reasons", {}).items())
                lines.append(
                    f"| {fname} | {split} | {var} | {s['n']} | {s['mean_r']:+.3f} | [{s['ci_lo']:+.3f}, "
                    f"{s['ci_hi']:+.3f}] | {s['total_r']:+.1f} | {s['win_rate']:.3f} | {s['p1r']:.3f} | {rs} | "
                    f"{s.get('rand_ctrl_mean', float('nan')):+.3f} | {s.get('p_ctrl', s.get('rand_p', float('nan'))):.3f} |")
    lines += ["", "## Execution sensitivity (DEV; mean R and CI as stored)", ""]
    ex = json.load(open(R / "two_model/results/execution_sensitivity.json"))
    scen = sorted({k for v in ex.values() for k in v})
    lines += ["| Variant | " + " | ".join(scen) + " |", "|---|" + "---|" * len(scen)]
    for var, v in ex.items():
        lines.append(f"| {var} | " + " | ".join(
            (f"{v[s]['mean_r']:+.3f}" if s in v and isinstance(v[s], dict) and "mean_r" in v[s] else "—")
            for s in scen) + " |")
    (OUT / "APPENDIX_B_TWO_MODEL_VARIANTS.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    appendix_a()
    appendix_b()
    print("ok")
