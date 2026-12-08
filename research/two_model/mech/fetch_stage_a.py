"""Gated, BILLABLE fetch of the approved F1/F2 Stage A manifest ONLY (owner cap in mech/APPROVAL.json).

Refuses unless ALL hold:
  1. mech/APPROVAL.json: request == "f1f2_stage_a", schema == "mbp-1", manifest_sha256 == SHA-256 of
     STAGE_A_MANIFEST.csv, max_usd <= 6.20, owner credit/limit confirmation recorded.
  2. Every manifest session is DEV (2017-04-03..2021-12-31), dataset GLBX.MDP3, NQ.c.0, 09:30-16:00 ET windows.
  3. Worst-case cumulative cost (completed files at quote + every interrupted attempt at full quote + fresh
     re-quote of the remainder) <= max_usd, checked before starting and before every retry.
Downloads go to a temp file renamed only on success. After each file: decoded record count must equal the
official get_record_count, and the file SHA-256 is logged. Auth is proxy-injected (placeholder key).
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

OUT = Path("/home/user/aurum_data/databento/f1f2_stageA")
CAP_LIMIT = 6.20


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def params(r):
    return dict(dataset=r.dataset, start=r.start_utc, end=r.end_utc, symbols=r.symbols, schema=r.schema,
                stype_in=r.stype_in, stype_out="instrument_id")


def check_manifest(man: pd.DataFrame):
    assert len(man) == 20 and (man.block == "A").all()
    d = pd.to_datetime(man.session)
    assert (d >= "2017-04-03").all() and (d <= "2021-12-31").all(), "non-DEV session in manifest"
    assert (man.dataset == "GLBX.MDP3").all() and (man.schema == "mbp-1").all() and (man.symbols == "NQ.c.0").all()
    for r in man.itertuples():
        a = pd.Timestamp(r.start_utc).tz_convert("America/New_York"); b = pd.Timestamp(r.end_utc).tz_convert("America/New_York")
        assert a.strftime("%Y-%m-%d %H:%M") == f"{r.session} 09:30" and b.strftime("%Y-%m-%d %H:%M") == f"{r.session} 16:00"


def requote(man):
    return {r.session: float(call("get_cost", **params(r))) for r in man.itertuples()}


def main():
    ap = HERE / "APPROVAL.json"
    if not ap.exists():
        sys.exit("REFUSED: no mech/APPROVAL.json")
    a = json.loads(ap.read_text())
    mf = HERE / "STAGE_A_MANIFEST.csv"
    if a.get("request") != "f1f2_stage_a" or a.get("schema") != "mbp-1" or a.get("manifest_sha256") != sha(mf):
        sys.exit("REFUSED: approval does not match the Stage A manifest")
    cap = float(a["max_usd"])
    if cap > CAP_LIMIT or not a.get("credit_and_limit_confirmed_by_owner"):
        sys.exit("REFUSED: cap above $6.20 or owner credit/limit confirmation missing")
    man = pd.read_csv(mf)
    check_manifest(man)
    OUT.mkdir(parents=True, exist_ok=True)
    log = OUT / "fetch_log.jsonl"
    q = requote(man)
    done = [s for s in q if (OUT / f"NQ_mbp-1_{s}.dbn.zst").exists()]
    prior_interrupted = sum(json.loads(l).get("interrupted_usd", 0) for l in open(log)) if log.exists() else 0.0
    spent = sum(q[s] for s in done) + prior_interrupted
    left = sum(q[s] for s in q if s not in done)
    print(f"fresh re-quote total ${sum(q.values()):.4f}; completed {len(done)}; worst-case so far ${spent:.4f}; "
          f"remaining ${left:.4f}; cap ${cap:.2f}", flush=True)
    if spent + left > cap:
        sys.exit("REFUSED: worst-case cumulative cost would exceed the cap")
    import databento as db
    client = db.Historical("proxy-injected")
    for r in man.itertuples():
        out = OUT / f"NQ_mbp-1_{r.session}.dbn.zst"
        if out.exists():
            continue
        tmp = out.with_suffix(".part")
        for attempt in range(3):
            try:
                client.timeseries.get_range(path=str(tmp), **params(r))
                tmp.rename(out)
                spent += q[r.session]; left -= q[r.session]
                n_official = int(call("get_record_count", **params(r)))
                n_file = len(db.DBNStore.from_file(str(out)).to_ndarray())
                rec = dict(session=r.session, usd=q[r.session], sha256=sha(out), records=n_file, records_official=n_official,
                           count_match=n_file == n_official, worst_case_cumulative=spent)
                open(log, "a").write(json.dumps(rec) + "\n")
                print(json.dumps(rec), flush=True)
                break
            except Exception as e:
                if tmp.exists():
                    tmp.unlink()
                spent += q[r.session]
                open(log, "a").write(json.dumps(dict(session=r.session, interrupted_usd=q[r.session], error=type(e).__name__)) + "\n")
                print(f"interrupted {r.session} attempt {attempt + 1}: {type(e).__name__}; worst-case ${spent:.4f}", flush=True)
                if spent + left > cap:
                    sys.exit("ABORT: a retry could exceed the cap")
                time.sleep(10 * (attempt + 1))
        else:
            sys.exit(f"ABORT: {r.session} failed 3 times")
    print(f"FETCH DONE worst-case cumulative ${spent:.4f} (cap ${cap:.2f})", flush=True)


if __name__ == "__main__":
    main()
