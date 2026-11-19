"""AMEV-1 June: execute Q3 and Q4 only (Q2 completed in attempt 3, exec_june.json). Same controls as
bq_execute_june.py; caps from APPROVED_CAPS_JUNE_Q3Q4.json (owner-approved MB rounding). Writes exec_june_q3q4.json."""
import json, os, sys, time
import bq_execute_june as X
import bq_dryrun as B

META = X.HERE / "exec_june_q3q4.json"


def main():
    if META.exists():
        raise SystemExit("REFUSED: exists (write-once)")
    project = os.environ["BQ_PROJECT"]
    import math
    pol = json.loads((X.HERE / "APPROVED_CAP_POLICY_JUNE_Q3Q4.json").read_text())
    ceil_ = pol["ceilings_bytes"]
    meta = dict(window=X.WINDOW, started_utc=X.now(), jobs={})
    try:
        for qf in (sys.argv[1:] or ["q3_reverted.sql", "q4_ethusd.sql"]):
            sql = X.sql_for(qf)
            fresh = B._job(project, sql)
            if not fresh.get("ok"):
                raise X.Stop(f"fresh dry run failed: {fresh.get('error')}")
            cap = math.ceil(fresh["bytes"] * 1.05)
            rec = dict(sql_file=qf, cap=cap, ceiling=ceil_[qf], policy=pol["policy"], fresh_dryrun=fresh); meta["jobs"][qf] = rec
            if cap > ceil_[qf]:
                raise X.Stop(f"cap {cap} would exceed ceiling {ceil_[qf]}")
            job_id = f"amev1_june_{qf.split('.')[0]}_v6"; rec["job_id"] = job_id; rec["submitted_utc"] = X.now()
            j = X.insert(project, job_id, sql, cap)
            while j.get("status", {}).get("state") != "DONE":
                time.sleep(5); j = X.get_job(project, job_id)
            X.check(j, 200)
            st = j["statistics"]
            rec.update(state="DONE", creation_ms=st.get("creationTime"), start_ms=st.get("startTime"), end_ms=st.get("endTime"),
                       totalBytesProcessed=st.get("totalBytesProcessed"), totalBytesBilled=st.get("query", {}).get("totalBytesBilled"),
                       cacheHit=st.get("query", {}).get("cacheHit"))
            dest = j["configuration"]["query"]["destinationTable"]
            c, tm = B.get(f"{B.API}/projects/{dest['projectId']}/datasets/{dest['datasetId']}/tables/{dest['tableId']}")
            X.check(tm, c)
            rec.update(result_rows=tm.get("numRows"), result_bytes=tm.get("numBytes"))
            out = X.RAW / f"{qf.split('.')[0]}_D.parquet"
            rec["pages"] = X.fetch(dest, tm["schema"]["fields"], out)
            rec.update(raw_file=str(out), raw_file_bytes=out.stat().st_size, fetched_utc=X.now())
            print(qf, "rows", rec["result_rows"], "billed", rec["totalBytesBilled"], flush=True)
        meta["status"] = "COMPLETE"
    except X.Stop as e:
        meta["status"] = "STOPPED"; meta["stop_reason"] = str(e)[:300]; print("STOPPED:", str(e)[:300])
    meta["finished_utc"] = X.now()
    META.write_text(json.dumps(meta, indent=1, default=str))
    return 0 if meta["status"] == "COMPLETE" else 2


if __name__ == "__main__":
    sys.exit(main())
