"""M-R1 demonstration: replay the pre-specified DEV episode 2019-07-17 .. 2019-08-14 (FOMC 2019-07-31, NFP
2019-08-02, CPI 2019-08-13) once, then audit logs and timing. Output: research/market_intelligence/mr1_output/.
This is a MECHANICS demonstration on already-explored DEV data: it is not evidence of predictive skill.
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
    for name, pol in (("run2_frozen_v0.2", cycle.POLICY), ("run3_mechanics_probe", cycle.PROBE_POLICY)):
        od = OUT / name
        t1 = time.time()
        summary = replay.run(store, sess, od, code_version=f"{sha}{'+dirty' if dirty else ''}", policy=pol)
        checks = {k: verify(od / f"{k}.jsonl") for k in ("decisions", "evaluations", "investigations", "proposals")
                  if (od / f"{k}.jsonl").exists()}
        report["runs"][name] = dict(policy=pol["version"], replay_seconds=round(time.time() - t1, 2), summary=summary,
                                    log_verification={k: dict(ok=v[0], head=v[1]) for k, v in checks.items()})
    json.dump(report, open(OUT / "demo_report.json", "w"), indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
