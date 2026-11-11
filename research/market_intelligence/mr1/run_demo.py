"""M-R1 demonstration: replay the pre-specified DEV episode 2019-07-17 .. 2019-08-14 (FOMC 2019-07-31, NFP
2019-08-02, CPI 2019-08-13) once, then audit logs and timing. Output: research/market_intelligence/mr1_output/.
This is a MECHANICS demonstration on already-explored DEV data: it is not evidence of predictive skill.

v0.3 (2026-11-11) writes to NEW folders (run4, run5) and a new report file. Runs 1-3 and demo_report.json were produced
by earlier commits and are preserved unchanged; the forecast and decision rule are the same, so every v0.3 forecast
and decision must equal its v0.2 counterpart (checked below).
"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import cycle
import replay
import sources as S
from ledger import verify

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "mr1_output"
WINDOW = ("2019-07-17", "2019-08-14")
RUNS = (("run4_frozen_v0.3", cycle.POLICY), ("run5_mechanics_probe_v0.3", cycle.PROBE_POLICY))
PRESERVED = {"run4_frozen_v0.3": "run2_frozen_v0.2", "run5_mechanics_probe_v0.3": "run3_mechanics_probe"}
REPORT = "demo_report_v0.3.json"


def main():
    t0 = time.time()
    store = S.build_store()
    t_build = time.time() - t0
    sess = sorted(f.event_time for f in store.facts if f.series == "cme.rth_session"
                  and WINDOW[0] <= f.event_time <= WINDOW[1])
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=HERE).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "."], capture_output=True, text=True, cwd=HERE).stdout)
    report = dict(window=WINDOW, sessions=sess, store_hash=store.content_hash(), facts=len(store.facts),
                  bars=int(len(store.bars.ts_start)), build_seconds=round(t_build, 2), assumptions=S.ASSUMPTIONS,
                  runs={})
    for name, pol in RUNS:
        od = OUT / name
        t1 = time.time()
        summary = replay.run(store, sess, od, code_version=f"{sha}{'+dirty' if dirty else ''}", policy=pol)
        checks = {k: verify(od / f"{k}.jsonl") for k in ("decisions", "evaluations", "investigations", "proposals")
                  if (od / f"{k}.jsonl").exists()}
        report["runs"][name] = dict(policy=pol["version"], replay_seconds=round(time.time() - t1, 2), summary=summary,
                                    log_verification={k: dict(ok=v[0], head=v[1]) for k, v in checks.items()})
        # regression: same forecast and same decision as the preserved earlier run, session by session
        old = {r["session"]: r for r in map(json.loads, open(OUT / PRESERVED[name] / "decisions.jsonl"))}
        new = [json.loads(l) for l in open(od / "decisions.jsonl")]
        report["runs"][name]["matches_preserved_run"] = dict(
            preserved=PRESERVED[name], sessions=len(new),
            same_forecast=sum(r["forecast"] == old[r["session"]]["forecast"] for r in new),
            same_decision=sum(r["decision"] == old[r["session"]]["decision"] for r in new))
        lab = [r["observation"]["conditions"] for r in new]
        report["runs"][name]["conditions_seen"] = {k: sorted({(c.get(k) if k != "governed_regime" else c[k]["regime"]) for c in lab})
                                                   for k in ("long_trend", "vol_state", "governed_regime")}
        report["runs"][name]["knowledge"] = dict(findings_visible=sorted({r["knowledge"]["findings_visible"] for r in new}),
                                                 findings_total=sorted({r["knowledge"]["findings_total"] for r in new}),
                                                 advisories=sum(len(r["knowledge"]["advisories"]) for r in new))
    json.dump(report, open(OUT / REPORT, "w"), indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
