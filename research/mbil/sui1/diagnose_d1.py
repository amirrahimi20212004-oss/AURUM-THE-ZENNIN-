"""POST-HOC failure diagnosis of the frozen D1 gate run (A3 §3 item 1-2 evidence). Read-only: re-executes the FROZEN code
on the SAME seeds for the four failing scenarios and tabulates why each failing replicate failed. It does not
recompute or replace any gate verdict, changes no definition, and writes only to out_d1_diagnostics/ (write-once).
Runs under the D1 data-isolation hook. Synthetic data only."""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from sui1 import guards as G  # noqa: E402

OUT = HERE / "out_d1_diagnostics"


def main():
    if OUT.exists():
        raise SystemExit("write-once")
    G.frozen_hash_check()
    from sui1 import gates as GT, synth as SY, engine as EN  # noqa: E402
    from sui1.transitions import BD, source_holds  # noqa: E402
    G.start_isolation()
    res = {}
    try:
        # SYN-3: why is the t1=7 candidate not FAILED_REVERTED?
        c = collections.Counter()
        s_at = collections.Counter()
        for _, ds, recs in GT._runs(3, 1000, GT.V_SYN3):
            s = GT._sess_label(ds, GT.SC)
            c7 = [x for x in GT._cands(recs, "C->E", s) if x["t1_b"] == 7]
            if not c7:
                c["no_candidate_at_7"] += 1
                continue
            t = GT._terminal(recs, c7[0]["candidate_id"])
            c[t["status"]] += 1
            if t["status"] != "FAILED_REVERTED":
                st = [GT._state(recs, s, b) for b in (8, 9, 10)]
                s_at[(st[2]["vol_change_confirmed"], tuple(x["vol_change_raw"] for x in st))] += 1
        res["SYN-3"] = dict(terminal_status=dict(c), non_reverted_conf10_and_raw8_10=[[str(k), v] for k, v in s_at.most_common(8)])
        # SYN-4: where is t1 in the conditional set?
        t1d = collections.Counter()
        for _, ds, recs in GT._runs(4, 1000, GT.np.ones(13), GT.MU_SYN4):
            s = GT._sess_label(ds, GT.SC)
            st_recs = [r for r in recs if r["kind"] == "STATE"]
            k6 = next(j for j, r in enumerate(st_recs) if r["session"] == s and r["b"] == 6)
            prev = [r["directionality_confirmed"] for r in st_recs[:k6] if r["chain_id"] == st_recs[k6]["chain_id"]]
            if not source_holds(prev, BD):
                continue
            blocked = any(x["t1_b"] < 6 and ((GT._terminal(recs, x["candidate_id"]) or {"b": 99})["b"] >= 6)
                          for x in GT._cands(recs, "B->D", s))
            if blocked:
                continue
            cs = [x for x in GT._cands(recs, "B->D", s) if x["t1_b"] >= 6]
            if not cs:
                sig = [r for r in recs if r["kind"] == "SIGNAL" and r["type"] == "B->D" and r["session"] == s and r["b"] >= 6]
                t1d["no_candidate:" + (sig[0]["disposition"] if sig else "no_trigger")] += 1
            else:
                t1d[f"t1={cs[0]['t1_b']}"] += 1
        res["SYN-4"] = dict(conditional_t1_distribution=dict(sorted(t1d.items())))
        # SYN-6: raw / confirmed change patterns in failing replicates
        pat = collections.Counter()
        for _, ds, recs in GT._runs(6, 1000, GT.V_SYN6):
            s = GT._sess_label(ds, GT.SC)
            st = [GT._state(recs, s, b) for b in range(13)]
            cc = sum(st[b]["vol_change_confirmed"] != st[b - 1]["vol_change_confirmed"] for b in range(1, 13))
            rc = sum(st[b]["vol_change_raw"] != st[b - 1]["vol_change_raw"] for b in range(1, 13))
            if cc > max(1, 0.5 * rc):
                pat[(cc, rc)] += 1
        res["SYN-6"] = dict(failing_confirmed_vs_raw_changes=[[f"confirmed={k[0]},raw={k[1]}", v] for k, v in sorted(pat.items())],
                            note="hysteresis of 2 implies confirmed changes <= raw changes, not <= 0.5 x raw changes")
        # SYN-7: failure reasons
        f7 = collections.Counter()
        for _, ds, recs in GT._runs(7, 1000, GT.V_SYN7):
            s = GT._sess_label(ds, GT.SC)
            c11 = [x for x in GT._cands(recs, "C->E", s) if x["t1_b"] == 11]
            if not c11:
                sig = [r for r in recs if r["kind"] == "SIGNAL" and r["type"] == "C->E" and r["session"] == s and r["b"] == 11]
                rho11 = GT._state(recs, s, 11)["rho"]
                f7[("no_t1_11", sig[0]["disposition"] if sig else f"rho11<1.5 ({rho11:.2f})" if rho11 is not None else "invalid")] += 1
            elif (GT._terminal(recs, c11[0]["candidate_id"]) or {}).get("status") != "CENSORED" or GT._confirmed(recs, "C->E", s):
                f7[("other", "")] += 1
        res["SYN-7"] = dict(failures=[[f"{k[0]} {k[1]}", v] for k, v in f7.most_common()])
    finally:
        v = G.stop_isolation()
    res["data_isolation_violations"] = v
    OUT.mkdir()
    (OUT / "d1_failure_diagnosis.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
