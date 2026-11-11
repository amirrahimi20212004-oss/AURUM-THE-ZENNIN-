"""M-R1 knowledge-base demonstration: how the ONZ finding does, and does not, reach an assessment.

No market data is read. The contexts below are ILLUSTRATIVE inputs (an instrument, a pattern tag and three condition
labels), chosen to show each behaviour once. Output: mr1_output/knowledge_demo.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from knowledge import KnowledgeBase, ns

OUT = Path(__file__).resolve().parent.parent / "mr1_output"
TAG = ["zone_break_after_rebound"]
BULL = dict(long_trend="up", vol_state="normal", governed_regime="bull_trend")
CASES = [
    ("replay decision in 2019 (before the finding existed)", "2019-07-30T20:00:02+00:00", "NQ", TAG, BULL),
    ("assessment after the finding, NQ, rising market", "2026-12-01T15:00:00+00:00", "NQ", TAG, BULL),
    ("assessment after the finding, NQ, falling market", "2026-12-01T15:00:00+00:00", "NQ", TAG,
     dict(long_trend="down", vol_state="high", governed_regime="bear_trend")),
    ("assessment after the finding, a different instrument", "2026-12-01T15:00:00+00:00", "XAUUSD", TAG, BULL),
    ("assessment after the finding, conditions unknown", "2026-12-01T15:00:00+00:00", "NQ", TAG,
     dict(long_trend="insufficient_history", vol_state="insufficient_history", governed_regime="uncertain")),
    ("assessment after the finding, an unrelated decision", "2026-12-01T15:00:00+00:00", "NQ", ["overnight_variance"], BULL),
    ("assessment after the review date", "2028-01-15T15:00:00+00:00", "NQ", TAG, BULL),
]


def main():
    kb = KnowledgeBase.load()
    rows = []
    for name, when, inst, tags, cond in CASES:
        a = kb.advise(ns(when), dict(instrument=inst, pattern_tags=tags, conditions=cond))
        p = kb.check_proposal(ns(when), tags, inst, cond)
        adv = a["advisories"][0] if a["advisories"] else None
        rows.append(dict(case=name, as_of=when, instrument=inst, tags=tags, conditions=cond,
                         findings_visible=a["findings_visible"], note=a["note"],
                         advisory=None if adv is None else dict(
                             finding_id=adv["finding_id"], weight_class=adv["weight_class"],
                             out_of_scope_reasons=adv["out_of_scope_reasons"], flags=adv["flags"],
                             guidance=adv["guidance"], required_checks=adv["required_checks"], effect=adv["effect"]),
                         proposal_check=dict(status=p["status"], requires_new_economic_hypothesis=p["requires_new_economic_hypothesis"])))
    json.dump(dict(note="ILLUSTRATIVE contexts; no market data read; advisories never change a forecast or an action",
                   cases=rows), open(OUT / "knowledge_demo.json", "w"), indent=1)
    for r in rows:
        a = r["advisory"]
        print(f"{r['case']}: visible={r['findings_visible']} | "
              + (f"{a['weight_class']} {a['flags']} {a['out_of_scope_reasons']}" if a else r["note"])
              + f" | proposal: {r['proposal_check']['status']}")


if __name__ == "__main__":
    main()
