"""Read every figure episode 11 shows or speaks and write project/evidence.json.

The closest Aurum has come to an edge: the opening drift (P808 -> P911 H1 ->
P912), retold in 60 seconds on the stage style. The figures are episode 02's
own extraction at its pinned commits (imported, not copied: the same claims,
the same sources), and the real series the world draws: the 27-row research
inventory, P808's average path, P912's 1,000 random-direction draws and its
2,973 discovery-and-validation trades.

    python scripts/evidence.py          # -> project/evidence.json
    python scripts/evidence.py --check
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("ep02_evidence", ROOT.parent / "closest-edge" / "scripts" / "evidence.py")
assert _spec and _spec.loader
EP2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(EP2)

KEEP = (
    "log_families", "open_lead", "open_lead_status", "rule_window_min", "rule_open_12h", "rule_exit_12h",
    "p808_sessions", "p808_close_bp", "drift_cents", "usd_100", "stake_usd", "usd_gross", "usd_base", "usd_cons",
    "rand_draws", "rand_ge", "rand_obs", "rand_p", "top1_n", "top1_pct", "usd_ex_top1", "ex_top1", "dv_n",
    "holm_disc", "holm_val", "alpha", "years_needed", "first_year", "ho_last_year", "ftmo_sessions", "ftmo_decision",
)


def build() -> dict[str, Any]:
    src = EP2.build()
    claims = {k: src["claims"][k] for k in KEEP}
    s = src["series"]
    inv = s["inventory_rows"]
    prof = s["p808_profile"]
    rnd = s["random_null"]
    trades = s["trades_dv"]
    series = {
        "inventory": [{"id": r["id"], "status": r["status"]} for r in inv],
        "p808_profile": {"ref": prof["ref"], "rows": [{"time": r["time"], "mean": r["mean"], "ci95": r["ci95"]} for r in prof["rows"]]},
        "random_null": {"ref": rnd["ref"], "draws": rnd["draws"], "observed": rnd["observed"]},
        "trades_r_base": {"ref": trades["ref"], "values": [round(t["r_base"], 6) for t in trades["rows"]]},
    }
    return {"pins": src["pins"], "claims": claims, "series": series}


def main() -> None:
    out = ROOT / "project" / "evidence.json"
    data = json.dumps(build(), indent=1, ensure_ascii=False)
    if "--check" in sys.argv:
        if out.read_text() != data:
            raise SystemExit("evidence.json differs from a fresh extraction")
        print("evidence.json reproduces")
        return
    out.write_text(data)
    for k, v in json.loads(data)["claims"].items():
        print(f"  {k:16s} {v['display']!s:14s} {v['speak']!s:32s} {v['label'][:60]}")


if __name__ == "__main__":
    main()
