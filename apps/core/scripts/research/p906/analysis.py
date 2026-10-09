"""P906 — reduce the stress draws to survival rates (Phase 6) and write
docs/evidence/p906/summary.json.

Per draw (one sampled world: friction, gross edge, win rate, review
severity, delay, bans, fees, consistency), with five deployable accounts
under two policies:

    machine     some account/policy has programme ECAV > 0 -- the
                architecture produces capital without a validated edge
    p905_policy the P905 policy itself has ECAV > 0 on some account
    sizing>edge on the best admissible account, P905 sizing adds more ECAV
                than +0.02 R of edge does
    choice>edge picking the best account instead of the median one adds
                more ECAV than +0.02 R of edge does
"""

from __future__ import annotations

import json
import statistics as st
from collections import defaultdict

from study import OUT


def main():
    S = json.loads((OUT / "stress.json").read_text())
    by = defaultdict(dict)
    for r in S["rows"]:
        sc, i, key, tag = r["label"].split("|")
        by[(sc, int(i))][(key, tag)] = r
    out = {}
    for sc in ("best", "base", "worst", "catastrophic"):
        draws = [v for (s, _), v in by.items() if s == sc]
        flags = defaultdict(list)
        ecav_best, p90_best = [], []
        for d in draws:
            keys = {k for k, _ in d}
            adm = {k: d[(k, "ADM")]["ecav"] for k in keys}
            p905 = {k: d[(k, "P905")]["ecav"] for k in keys}
            plus = {k: d[(k, "ADM+0.02")]["ecav"] for k in keys}
            best_k = max(adm, key=adm.get)
            top = max(max(adm.values()), max(p905.values()))
            flags["machine"].append(top > 0)
            flags["p905_policy"].append(max(p905.values()) > 0)
            edge_gain = plus[best_k] - adm[best_k]
            flags["sizing>edge"].append(p905[best_k] - adm[best_k] > edge_gain)
            flags["choice>edge"].append(
                adm[best_k] - st.median(adm.values()) > edge_gain)
            ecav_best.append(top)
            p90_best.append(max(max(d[(k, t)]["p_pay90"] for k in keys)
                                for t in ("ADM", "P905")))
        out[sc] = {
            "draws": len(draws),
            **{k: sum(v) / len(v) for k, v in flags.items()},
            "best_ecav_median": st.median(ecav_best),
            "best_ecav_p10": sorted(ecav_best)[len(ecav_best) // 10],
            "best_ecav_p90": sorted(ecav_best)[9 * len(ecav_best) // 10],
            "best_p90_median": st.median(p90_best),
        }
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, {a: (round(b, 3) if isinstance(b, float) else b)
                  for a, b in v.items()})


if __name__ == "__main__":
    main()
