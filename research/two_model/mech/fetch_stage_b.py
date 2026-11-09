"""Gated, BILLABLE fetch of the F1/F2 Stage B manifest (60 sessions, blocks B1-B3). NOT RUN without approval.

Strict worst-case accounting rule (checked before starting and before every retry; abort if violated):
    W = sum(official quote of every completed session)
      + sum(full official quote of EVERY interrupted or failed attempt, including attempts in earlier runs,
            read from the persistent log)                    # Databento bills bytes already sent
      + sum(fresh official re-quote of every session not yet completed)
    W <= max_usd (owner cap; hard maximum 22.00).
At most 3 attempts per session; a 4th is never made. Downloads go to <name>.part and are renamed only after the
stream completes; each file's decoded record count must equal the official get_record_count, else the session is
logged as FAILED (counted at full quote) and the run aborts. Requires mech/APPROVAL_STAGE_B.json with
request "f1f2_stage_b", the manifest SHA-256, max_usd and the owner's credit/limit confirmation.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "e1"))
from dbquote import call  # noqa: E402
from fetch_stage_a import params, sha  # noqa: E402

OUT = Path("/home/user/aurum_data/databento/f1f2_stageB")
HARD_MAX = 22.00
LOG = OUT / "fetch_log.jsonl"


def check_manifest(man: pd.DataFrame):
    assert len(man) == 60 and set(man.block) == {"B1", "B2", "B3"}
    d = pd.to_datetime(man.session)
    assert (d >= "2017-05-21").all() and (d <= "2021-12-31").all(), "session outside DEV / before Databento capture"
    A = pd.read_csv(HERE / "STAGE_A_MANIFEST.csv")
    assert not man.session.isin(A.session).any(), "overlap with Stage A"
    assert (man.dataset == "GLBX.MDP3").all() and (man.schema == "mbp-1").all() and (man.symbols == "NQ.c.0").all()
    for r in man.itertuples():
        a = pd.Timestamp(r.start_utc).tz_convert("America/New_York"); b = pd.Timestamp(r.end_utc).tz_convert("America/New_York")
        assert a.strftime("%Y-%m-%d %H:%M") == f"{r.session} 09:30" and b.strftime("%Y-%m-%d %H:%M") == f"{r.session} 16:00"


def worst_case(q: dict, done: set) -> float:
    prior_failed = 0.0
    if LOG.exists():
        for line in open(LOG):
            x = json.loads(line)
            prior_failed += x.get("charged_worst_case_usd", 0.0) if x.get("status") != "OK" else 0.0
    return sum(q[s] for s in done) + prior_failed + sum(q[s] for s in q if s not in done)


def main():
    ap = HERE / "APPROVAL_STAGE_B.json"
    if not ap.exists():
        sys.exit("REFUSED: no mech/APPROVAL_STAGE_B.json")
    a = json.loads(ap.read_text())
    mf = HERE / "STAGE_B_MANIFEST.csv"
    if a.get("request") != "f1f2_stage_b" or a.get("manifest_sha256") != sha(mf):
        sys.exit("REFUSED: approval does not match the Stage B manifest")
    cap = float(a["max_usd"])
    if cap > HARD_MAX or not a.get("credit_and_limit_confirmed_by_owner"):
        sys.exit("REFUSED: cap above hard maximum or owner credit/limit confirmation missing")
    man = pd.read_csv(mf); check_manifest(man)
    OUT.mkdir(parents=True, exist_ok=True)
    q = {r.session: float(call("get_cost", **params(r))) for r in man.itertuples()}
    done = {s for s in q if (OUT / f"NQ_mbp-1_{s}.dbn.zst").exists()}
    W = worst_case(q, done)
    print(f"fresh re-quote ${sum(q.values()):.4f}; completed {len(done)}; worst case ${W:.4f}; cap ${cap:.2f}", flush=True)
    if W > cap:
        sys.exit("REFUSED: worst-case cumulative cost exceeds the cap")
    import databento as db
    client = db.Historical("proxy-injected")
    extra = 0.0                                          # interrupted attempts in this run
    for r in man.itertuples():
        out = OUT / f"NQ_mbp-1_{r.session}.dbn.zst"
        if out.exists():
            continue
        tmp = out.with_suffix(".part")
        for attempt in range(1, 4):
            if W + extra > cap:
                sys.exit("ABORT: worst case would exceed the cap")
            try:
                client.timeseries.get_range(path=str(tmp), **params(r))
                n_file = len(db.DBNStore.from_file(str(tmp)).to_ndarray())
                n_off = int(call("get_record_count", **params(r)))
                if n_file != n_off:
                    raise IOError(f"record count {n_file} != official {n_off}")
                tmp.rename(out)
                open(LOG, "a").write(json.dumps(dict(session=r.session, status="OK", usd=q[r.session], sha256=sha(out),
                                                     records=n_file)) + "\n")
                print(f"OK {r.session} ${q[r.session]:.4f}", flush=True)
                break
            except Exception as e:
                if tmp.exists():
                    tmp.unlink()
                extra += q[r.session]
                open(LOG, "a").write(json.dumps(dict(session=r.session, status="INTERRUPTED", attempt=attempt,
                                                     charged_worst_case_usd=q[r.session], error=type(e).__name__)) + "\n")
                print(f"interrupted {r.session} attempt {attempt}: {type(e).__name__}; worst case ${W + extra:.4f}", flush=True)
                time.sleep(10 * attempt)
        else:
            sys.exit(f"ABORT: {r.session} failed 3 times")
    print(f"FETCH DONE; worst case ${W + extra:.4f} (cap ${cap:.2f})", flush=True)


if __name__ == "__main__":
    main()
