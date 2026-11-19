"""AMEV-1: execute Q2-Q4 for the June 2025 DEVELOPMENT window ONLY (owner authorisation "June Development Data
Extraction Only"). Hard controls:
  * window fixed to D (2025-06-02..2025-06-15); V and O are refused; Q5 / Mempool Dumpster refused;
  * a fresh dry run precedes each job; if it exceeds the APPROVED dry-run bytes (dryrun_report.json) -> stop;
  * maximumBytesBilled = approved dry-run bytes for each job (hard cap enforced by BigQuery);
  * deterministic job ids: a network retry of jobs.insert can never create a second job (409 -> existing job is read);
  * any error mentioning billing / payment / quota / limit / exceeded, or any 401/403 -> STOP ALL; no resubmission;
  * results are paged with the free tabledata.list API and written to /home/user/aurum_data/amev/june (raw, outside
    the repository); execution metadata to exec_june.json (write-once).
The credential is injected by the session proxy; this process never sees it.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import requests

import bq_dryrun as B

HERE = Path(__file__).resolve().parent
RAW = Path("/home/user/aurum_data/amev/june")
META = HERE / "exec_june.json"
WINDOW = ("D", "2025-06-02", "2025-06-15")
QUERIES = ["q2_candidates.sql", "q3_reverted.sql", "q4_ethusd.sql"]
STOP_WORDS = ("billing", "payment", "quota", "limit", "exceeded", "free tier", "sandbox")


class Stop(Exception):
    pass


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sql_for(qf):
    c = B.consts()
    s = (B.Q / qf).read_text()
    for k, v in c.items():
        s = s.replace("{" + k + "}", v)
    return s.replace("{d0}", WINDOW[1]).replace("{d1}", WINDOW[2])


def check(resp_json, status):
    if status in (401, 403):
        raise Stop(f"auth/permission error {status}: {str(resp_json)[:300]}")
    msg = json.dumps(resp_json).lower()
    if status >= 400 or (isinstance(resp_json, dict) and resp_json.get("status", {}).get("errorResult")):
        if any(w in msg for w in STOP_WORDS):
            raise Stop(f"billing/quota/limit condition: {msg[:400]}")
        raise Stop(f"job error ({status}): {msg[:400]}")


def insert(project, job_id, sql, cap):
    body = {"jobReference": {"projectId": project, "jobId": job_id},
            "configuration": {"query": {"query": sql, "useLegacySql": False, "maximumBytesBilled": str(cap),
                                        "useQueryCache": False}}}
    for i in range(6):
        try:
            r = requests.post(f"{B.API}/projects/{project}/jobs", headers=B.HDR, json=body, timeout=120)
            if r.status_code == 409:                       # same job id already exists: read it, never resubmit
                return get_job(project, job_id)
            check(r.json(), r.status_code)
            return r.json()
        except (requests.exceptions.ProxyError, requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            time.sleep(2 ** i)
    raise Stop("network failure on jobs.insert")


def get_job(project, job_id):
    c, j = B.get(f"{B.API}/projects/{project}/jobs/{job_id}", location="US")
    check(j, c)
    return j


def fetch(table, schema_fields, out_path):
    """Page the result table with tabledata.list (free). Nested RECORD/REPEATED fields are stored as JSON strings."""
    def conv(v, f):
        if v is None:
            return None
        if f.get("mode") == "REPEATED":
            return json.dumps([conv(x["v"], {**f, "mode": "NULLABLE"}) for x in v])
        if f["type"] in ("RECORD", "STRUCT"):
            return {sf["name"]: conv(c["v"], sf) for sf, c in zip(f["fields"], v["f"])}
        return v
    names = [f["name"] for f in schema_fields]
    rows, token, pages = [], None, 0
    writer = None
    while True:
        params = dict(maxResults=20000, **({"pageToken": token} if token else {}))
        url = f"{B.API}/projects/{table['projectId']}/datasets/{table['datasetId']}/tables/{table['tableId']}/data"
        c, j = B.get(url, **params)
        check(j, c)
        for r in j.get("rows", []):
            rec = {}
            for f, cell in zip(schema_fields, r["f"]):
                v = conv(cell["v"], f)
                rec[f["name"]] = json.dumps(v) if isinstance(v, dict) else v
            rows.append(rec)
        pages += 1
        if len(rows) >= 200000 or not j.get("pageToken"):
            if rows:
                t = pa.Table.from_pylist(rows, schema=pa.schema([(n, pa.string()) for n in names]))
                writer = writer or pq.ParquetWriter(out_path, t.schema, compression="zstd")
                writer.write_table(t)
            rows = []
        token = j.get("pageToken")
        if not token:
            break
    if writer:
        writer.close()
    return pages


def main():
    if META.exists():
        raise SystemExit("REFUSED: exec_june.json exists (write-once)")
    project = os.environ["BQ_PROJECT"]
    approved = json.loads((HERE / "dryrun_report.json").read_text())["query_dry_runs"]
    caps_file = HERE / "APPROVED_CAPS_JUNE.json"                # owner-approved caps supersede the original estimates
    if caps_file.exists():
        for qf, b in json.loads(caps_file.read_text())["caps_bytes"].items():
            approved[f"{qf}|D"]["bytes"] = b
    RAW.mkdir(parents=True, exist_ok=True)
    meta = dict(authorisation="AMEV-1 June Development Data Extraction Only", window=WINDOW, started_utc=now(), jobs={})
    try:
        for qf in QUERIES:
            key = f"{qf}|D"
            cap = int(approved[key]["bytes"])
            sql = sql_for(qf)
            fresh = B._job(project, sql)
            rec = dict(sql_file=qf, approved_dryrun_bytes=cap, fresh_dryrun=fresh, maximumBytesBilled=cap)
            meta["jobs"][qf] = rec
            if not fresh.get("ok"):
                raise Stop(f"fresh dry run failed: {fresh.get('error')}")
            if fresh["bytes"] > cap:
                raise Stop(f"fresh dry-run bytes {fresh['bytes']} exceed approved {cap}")
            job_id = f"amev1_june_{qf.split('.')[0]}_v3"
            rec["job_id"] = job_id
            rec["submitted_utc"] = now()
            j = insert(project, job_id, sql, cap)
            while j.get("status", {}).get("state") != "DONE":
                time.sleep(5)
                j = get_job(project, job_id)
            check(j, 200)
            st = j["statistics"]
            rec.update(state="DONE", creation_ms=st.get("creationTime"), start_ms=st.get("startTime"), end_ms=st.get("endTime"),
                       totalBytesProcessed=st.get("totalBytesProcessed"),
                       totalBytesBilled=st.get("query", {}).get("totalBytesBilled"),
                       cacheHit=st.get("query", {}).get("cacheHit"),
                       billingTier=st.get("query", {}).get("billingTier"))
            dest = j["configuration"]["query"]["destinationTable"]
            c, tm = B.get(f"{B.API}/projects/{dest['projectId']}/datasets/{dest['datasetId']}/tables/{dest['tableId']}")
            check(tm, c)
            rec.update(result_rows=tm.get("numRows"), result_bytes=tm.get("numBytes"))
            out = RAW / f"{qf.split('.')[0]}_D.parquet"
            rec["pages"] = fetch(dest, tm["schema"]["fields"], out)
            rec["raw_file"] = str(out)
            rec["raw_file_bytes"] = out.stat().st_size if out.exists() else 0
            rec["fetched_utc"] = now()
            print(qf, "rows", rec["result_rows"], "billed", rec["totalBytesBilled"], "processed", rec["totalBytesProcessed"], flush=True)
        meta["status"] = "COMPLETE"
    except Stop as e:
        meta["status"] = "STOPPED"
        meta["stop_reason"] = str(e)
        print("STOPPED:", e, flush=True)
    meta["finished_utc"] = now()
    META.write_text(json.dumps(meta, indent=1, default=str))
    return 0 if meta["status"] == "COMPLETE" else 2


if __name__ == "__main__":
    sys.exit(main())
