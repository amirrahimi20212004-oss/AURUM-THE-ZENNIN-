"""P910 Phase 0 — audit P909's numbers against their own sources.

Checks, written to docs/evidence/p910/audit.json:
* sha256 of P909's committed study.json / derived.json against the
  values recorded when P909 was committed (a full re-run of p909/study.py
  and derive.py reproduced both files byte for byte on 2026-10-09; run
  `python3 apps/core/scripts/research/p909/study.py && ... derive.py`
  and re-hash to repeat it -- 80 s on 4 cores);
* an independent single-job re-run of the decisive FTMO 1-Step row;
* every P909 headline figure re-derived from the JSON, with its
  Monte-Carlo standard error and its true meaning;
* the risk levels the P909 policy actually simulated.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[5]
P909_EV = ROOT / "docs" / "evidence" / "p909"
OUT = ROOT / "docs" / "evidence" / "p910"
P909_SHA = {
    "study.json": "ca7162da6e8d2f2d1df0650a1b07270f140ce1ca50e30b05727b0fe82fab618e",
    "derived.json": "71c000253d9566cc7f9050ce8e70993f2d8ffa5a36e9a978ca8e029523a948b7",
}
KEY = "ftmo_1step_100k"
RULE_UNKNOWNS = [
    "payout cycle after the first reward (engine: 10 trading days; official "
    "page states only the first request at day 14)",
    "whether the 50% Best Day rule gates rewards on the funded FTMO Account "
    "(engine: no; sensitivity run in 06)",
    "review/denial probability at a given risk (engine: P906 JUDGEMENT table)",
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def rerun_row(edge=-0.06, n=1, single=False):
    st = _load("p909_study", HERE.parents[1] / "p909" / "study.py")
    return st.job((KEY, edge, n, single))


def main():
    study = json.loads((P909_EV / "study.json").read_text())
    derived = json.loads((P909_EV / "derived.json").read_text())
    hashes = {k: sha(P909_EV / k) for k in P909_SHA}
    rows = {(r["key"], r["edge"], r["n"], r["single"]): r for r in study["rows"]}
    base = rows[(KEY, -0.06, 1, False)]
    fric0 = rows[(KEY, 0.0, 1, False)]
    rerun = rerun_row()
    bw = derived["worlds"]["base friction 0.06 R"]["no edge"]["max_ECAV"]
    fw = derived["worlds"]["frictionless"]["no edge"]["max_ECAV"]
    diff = fw[1] - bw[1]
    diff_se = math.hypot(base["ecav_se"], fric0["ecav_se"])
    st = _load("p909_study2", HERE.parents[1] / "p909" / "study.py")
    g = st.ACCTS[KEY]
    ke, kf, _ = st.adm(g, 1)
    out = {
        "p909_hashes": hashes,
        "p909_bit_exact": hashes == P909_SHA,
        "rerun_matches_committed_row": all(
            math.isclose(rerun[k], base[k], rel_tol=0, abs_tol=1e-9)
            for k in ("ecav", "p_pay", "p_repeat", "p_pass")),
        "figures": {
            "+$134": {"value": base["ecav"], "se": base["ecav_se"],
                      "ci95": [base["ecav"] - 1.96 * base["ecav_se"],
                               base["ecav"] + 1.96 * base["ecav_se"]],
                      "meaning": "FTMO 1-Step, net edge -0.06 R (a LOSING trade "
                                 "stream), 1 trade/day, eval 1.43% / funded 1.0% "
                                 "risk, $1,000 budget = one ticket; positive only "
                                 "because losses are capped at the fee"},
            "15%": {"value": base["p_pay"],
                    "se": math.sqrt(base["p_pay"] * (1 - base["p_pay"]) / 3000)},
            "$1,885": {"value": diff, "se": diff_se,
                       "meaning": "ECAV at net edge 0 minus ECAV at net edge "
                                  "-0.06: the value of +0.06 R of NET EDGE on "
                                  "the same account. It is called 'friction "
                                  "removal' only because 0.06 R was the MES "
                                  "friction proxy; no FTMO friction was measured"},
            "n=3 at same edge": {"value": rows[(KEY, -0.06, 3, False)]["ecav"],
                                 "meaning": "three trades a day turns +$134 into "
                                            "-$524; P909 reported the better of "
                                            "n=1/3 after seeing both"},
        },
        "risk_simulated": {"k_eval": ke, "k_funded": kf,
                           "risk_eval_pct": 10 / ke, "risk_funded_pct": 10 / kf},
        "fee_usd_registry": g.fee,
        "rule_unknowns": RULE_UNKNOWNS,
        "decisive_rule_unknowns": RULE_UNKNOWNS[:1],  # sets P(repeat payouts)
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "audit.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
