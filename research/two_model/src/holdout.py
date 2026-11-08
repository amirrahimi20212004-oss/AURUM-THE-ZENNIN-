"""G4: one-shot holdout evaluation, permitted only for hypotheses that passed G3 on VAL.

The holdout (2024-01-01 .. 2026-11-06) is never evaluated for a hypothesis that failed G3.
A sentinel file records that the holdout was opened, so a second opening is refused.
"""
from __future__ import annotations

import json
import sys

from run import OUT, evaluate, load

SENTINEL = OUT / "HOLDOUT_OPENED.json"


def main():
    gates = json.load(open(OUT / "main_results.json"))["gates"]
    survivors = [v for v, g in gates.items() if g["G3"]]
    if not survivors:
        print("HOLDOUT LOCKED: no hypothesis passed G3; holdout remains unopened.")
        return 0
    if SENTINEL.exists():
        print("REFUSED: holdout already opened once:", SENTINEL.read_text())
        return 1
    m, bias = load()
    res = {}
    for v in survivors:
        s, _ = evaluate(m, bias, v, "HOLDOUT")
        s["G4"] = bool(s["mean_r"] > 0 and s["rand_p"] < 0.05)
        res[v] = s
    SENTINEL.write_text(json.dumps({"opened_for": survivors}))
    json.dump(res, open(OUT / "holdout_results.json", "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
