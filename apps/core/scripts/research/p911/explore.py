"""P911 — EXPLORATORY summaries, computed after every preregistered test.

Nothing here changes a status. These pool periods or regroup trades in
ways the preregistration did not specify, so every figure is labelled
exploratory and can only motivate a new, separately preregistered test.
Writes docs/evidence/p911/exploratory.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import stats as ST  # noqa: N812

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p911"


def main():
    pre = json.loads((EV / "results_prehold.json").read_text())
    hold = json.loads((EV / "results_holdout.json").read_text())
    out = {"label": "EXPLORATORY - not a preregistered test"}
    for h in pre["hypotheses"]:
        tr = pre["hypotheses"][h]["trades_dv"] + hold["hypotheses"][h]["trades"]
        row = {c: ST.clustered(tr, "r_" + c) for c in ("gross", "optimistic", "base", "conservative")}
        row["by_instrument_base"] = {i: ST.clustered([t for t in tr if t["inst"] == i], "r_base")
                                     for i in ("US500", "US100")}
        row["by_era_base"] = {era: ST.clustered([t for t in tr if a <= t["date"][:4] <= b], "r_base")
                              for era, (a, b) in {"2015-2018": ("2015", "2018"),
                                                  "2019-2022": ("2019", "2022"),
                                                  "2023-2026": ("2023", "2026")}.items()}
        row["exit_reasons"] = {r: sum(1 for t in tr if t["reason"] == r) / len(tr)
                               for r in ("stop", "target", "time")}
        row["describe_base"] = ST.describe(tr, "r_base")
        # cost level (in multiples of the base scenario, assuming cost in R
        # scales linearly) that would zero the pooled gross mean
        g, b = row["gross"]["mean"], row["base"]["mean"]
        row["breakeven_x_base_cost"] = g / (g - b) if g > 0 and g > b else None
        out[h] = row
    (EV / "exploratory.json").write_text(json.dumps(out, indent=1, default=str))
    for h in pre["hypotheses"]:
        r = out[h]
        print(h, "all-period base", round(r["base"]["mean"], 4), "t", round(r["base"]["t"], 2),
              "gross", round(r["gross"]["mean"], 4), "cons", round(r["conservative"]["mean"], 4),
              "be_x_base", r["breakeven_x_base_cost"] and round(r["breakeven_x_base_cost"], 2),
              "eras", {k: round(v["mean"], 3) for k, v in r["by_era_base"].items()},
              "exits", {k: round(v, 2) for k, v in r["exit_reasons"].items()})


if __name__ == "__main__":
    main()
