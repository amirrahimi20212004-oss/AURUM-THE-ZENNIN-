"""P910 Phase 5 — the capital-acquisition gate, evaluated mechanically.

The seven conditions and the decision labels were frozen in
01-preregistration.md before any result. Each condition is MET, NOT MET
or UNKNOWN; anything other than seven MET is "NO PURCHASE / INSUFFICIENT
EVIDENCE". UNKNOWN never counts as MET.
"""

from __future__ import annotations

import json
from pathlib import Path

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p910"
MET, NOT, UNK = "MET", "NOT MET", "UNKNOWN"


def decide(conditions):
    """conditions: {name: (status, evidence, missing_kind)} where
    missing_kind is 'measurement', 'edge' or None."""
    if all(s == MET for s, _, _ in conditions.values()):
        return {"decision": "PURCHASE GATE PASSED", "direction": None}
    kinds = [k for s, _, k in conditions.values() if s != MET and k]
    edge, meas = kinds.count("edge"), kinds.count("measurement")
    direction = "RESEARCH EDGE" if edge >= meas else "CONTINUE MEASURING"
    return {"decision": "NO PURCHASE / INSUFFICIENT EVIDENCE",
            "direction": direction, "blocking_edge": edge,
            "blocking_measurement": meas}


def conditions(cost, risk, audit):
    worst = min(r["ev_net_usd"] for r in risk["rows"]
                if r["edge"] == -0.10 and r["label"].endswith("%"))
    return {
        "1 rules verified, simulator reproduced": (
            MET if audit["p909_bit_exact"] and not audit["decisive_rule_unknowns"] else UNK,
            f"P909 JSON reproduced bit-exact: {audit['p909_bit_exact']}; "
            f"non-decisive rule UNKNOWNs: {audit['rule_unknowns']}",
            "measurement"),
        "2 costs measured": (
            NOT, "commission and swap rates PUBLISHED (25 instruments); spread, "
                 "slippage, charged swap and fills UNOBSERVED (free trial not "
                 "accessible from this environment)", "measurement"),
        "3 validated positive net expectancy (holdout)": (
            NOT, "no specified strategy exists; P834 +0.0014 R (t 0.36); "
                 "P904 0/7 mechanisms; Phase 3 replay BLOCKED", "edge"),
        "4 drawdown distribution compatible with 3%/10% limits": (
            UNK, "no strategy return distribution exists to test", "edge"),
        "5 positive EV under conservative assumptions incl. failed attempts": (
            NOT, f"at net edge -0.10 R the best risk level still loses "
                 f"(worst-case row EV ${worst:,.0f}); net edge cannot be bounded "
                 f"above -0.10 R while spread is unobserved and no gross edge "
                 f"exists", "edge"),
        "6 affordable without assuming future profits": (
            UNK, "available capital not stated; P909 starts from GBP 0; ticket "
                 f"EUR 499 (~${cost['fee_usd_spot']:,.0f} at today's EUR/USD)",
            None),
        "7 no prohibited conduct": (
            MET, "one ticket, constant risk <= 1.4% of initial balance, within "
                 "FTMO's 1-1.5% 'maximum recommended'; no rolling or stacking",
            None),
    }


def main():
    cost = json.loads((EV / "cost_analysis.json").read_text())
    risk = json.loads((EV / "risk_audit.json").read_text())
    audit = json.loads((EV / "audit.json").read_text())
    eurusd = next(r["ref_price"] for r in cost["rows"] if r["symbol"] == "EUR/USD")
    c = conditions({"fee_usd_spot": 499 * eurusd}, risk, audit)
    out = {"conditions": {k: {"status": s, "evidence": e, "missing": m}
                          for k, (s, e, m) in c.items()},
           **decide(c)}
    (EV / "gate.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
