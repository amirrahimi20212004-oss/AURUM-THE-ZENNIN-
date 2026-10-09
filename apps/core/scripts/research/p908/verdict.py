"""P908 Phase 11 — combine the degradation model over the one input that
could not be read (FTMO's real swap markups) and the capital model.

Markup worlds (prior weights are judgement):
    retail-typical (the model's ranges)   0.60
    half of retail-typical                0.30
    near zero (futures-like)              0.10
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p908"
WORLDS = {"base": 0.60, "markup_half": 0.30, "markup_zero": 0.10}
P_SURVIVE_FTMO = 0.80   # P(a book that clears the edge also survives the
                        # 10% max loss / daily limits / review at 10-15% vol)


def main():
    m = json.loads((OUT / "model.json").read_text())
    p = {}
    for t in ("+0.01R", "+0.02R", "+0.03R", "+0.05R"):
        p[t] = sum(w * m[k]["p_targets"][t] for k, w in WORLDS.items())
    viable = sum(w * m[k]["p_positive"] for k, w in WORLDS.items())
    med = {k: m[k]["net_p50"] for k in WORLDS}
    out = {"worlds": WORLDS, "p_targets": p, "p_net_positive": viable,
           "median_net_sharpe_by_world": med,
           "p_trend_viable(+0.01R)": p["+0.01R"],
           "p_capital_engine(+0.02R and survives FTMO)": p["+0.02R"] * P_SURVIVE_FTMO}
    (OUT / "verdict.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
