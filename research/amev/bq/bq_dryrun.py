"""AMEV-1 BigQuery DRY-RUN ONLY tool. It cannot execute a query: every job request is built with dryRun=True and
`_job()` asserts it. Metadata reads (projects.list, tables.get, tables.list) are free API calls, not query jobs.

Credential: an OAuth access token for bigquery.googleapis.com is injected by the session's network proxy (the value
never enters this process). Project: BQ_PROJECT env var, or the single project the token can see.
Writes dryrun_report.json (write-once). Dry runs are free; cost figures are what an execution WOULD cost.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
Q = HERE / "queries"
OUT = HERE / "dryrun_report.json"
API = "https://bigquery.googleapis.com/bigquery/v2"
HDR = {"Authorization": "Bearer proxy-injected", "Content-Type": "application/json"}
USD_PER_TIB = 6.25                 # on-demand, after the 1 TiB/month free tier (Google pricing page)
GBP_PER_USD = 0.79                 # ASSUMPTION for display only; verify at approval time
WINDOWS = {"D": ("2025-06-02", "2025-06-15"), "V": ("2025-07-01", "2025-07-30"), "O": ("2025-09-01", "2025-09-30")}
PUBLIC = "bigquery-public-data"
TABLES = ["blocks", "transactions", "logs", "traces", "token_transfers"]


def consts():
    c = {}
    for line in (Q / "common.txt").read_text().splitlines():
        m = re.match(r"^(\w+)\s*=\s*(0x[0-9a-f]+)", line)
        if m:
            c[m.group(1)] = m.group(2)
    return c


def _retry(fn, *a, **k):
    import time
    for i in range(6):
        try:
            return fn(*a, **k)
        except (requests.exceptions.ProxyError, requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            if i == 5:
                raise
            time.sleep(2 ** i)


def get(url, **params):
    r = _retry(requests.get, url, headers=HDR, params=params, timeout=60)
    return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:500])


def _job(project, sql, dry_run=True):
    assert dry_run is True, "this tool only performs dry runs"
    body = {"configuration": {"dryRun": True, "query": {"query": sql, "useLegacySql": False}}}
    r = _retry(requests.post, f"{API}/projects/{project}/jobs", headers=HDR, json=body, timeout=120)
    j = r.json()
    if r.status_code != 200:
        return dict(ok=False, status=r.status_code, error=j.get("error", {}).get("message", str(j))[:600])
    st = j.get("statistics", {})
    qs = st.get("query", {})
    b = int(st.get("totalBytesProcessed", 0))
    return dict(ok=True, bytes=b, tib=b / 2 ** 40, usd_if_billed=b / 2 ** 40 * USD_PER_TIB,
                gbp_if_billed=b / 2 ** 40 * USD_PER_TIB * GBP_PER_USD,
                referenced_tables=[f"{t['projectId']}.{t['datasetId']}.{t['tableId']}" for t in qs.get("referencedTables", [])],
                output_schema=[f["name"] + ":" + f.get("type", "") for f in qs.get("schema", {}).get("fields", [])])


def days(d0, d1):
    a, b = date.fromisoformat(d0), date.fromisoformat(d1)
    return [(a + timedelta(i)).isoformat() for i in range((b - a).days + 1)]


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: dryrun_report.json exists (write-once)")
    rep = {}
    code, pj = get(f"{API}/projects")
    rep["projects_list_status"] = code
    projects = [p["projectReference"]["projectId"] for p in pj.get("projects", [])] if isinstance(pj, dict) else []
    project = os.environ.get("BQ_PROJECT") or (projects[0] if len(projects) == 1 else None)
    rep["projects_visible"] = len(projects)
    rep["project_used"] = "set" if project else None
    if not project:
        rep["error"] = "no single project visible; set BQ_PROJECT"
        OUT.write_text(json.dumps(rep, indent=1))
        print(json.dumps(rep, indent=1))
        return
    # metadata (free)
    meta = {}
    for ds in ("crypto_ethereum", "goog_blockchain_ethereum_mainnet_us"):
        code, tl = get(f"{API}/projects/{PUBLIC}/datasets/{ds}/tables", maxResults=100)
        meta[ds] = dict(list_status=code, tables=[t["tableReference"]["tableId"] for t in tl.get("tables", [])] if isinstance(tl, dict) else tl)
    for t in TABLES:
        code, tm = get(f"{API}/projects/{PUBLIC}/datasets/crypto_ethereum/tables/{t}")
        if code == 200:
            meta[f"crypto_ethereum.{t}"] = dict(numRows=tm.get("numRows"), numBytes=tm.get("numBytes"),
                                                lastModifiedTime=tm.get("lastModifiedTime"), timePartitioning=tm.get("timePartitioning"),
                                                clustering=tm.get("clustering"),
                                                fields=[f["name"] + ":" + f["type"] for f in tm.get("schema", {}).get("fields", [])])
        else:
            meta[f"crypto_ethereum.{t}"] = dict(status=code, detail=str(tm)[:300])
    rep["metadata"] = meta
    # per-day partition presence via dry runs of one INT64 column (bytes > 0 = partition present). `blocks` is not
    # partitioned (every scan reads the whole small table), so it is excluded. Bytes are NOT used as row counts.
    cov = {}
    for w, (d0, d1) in WINDOWS.items():
        for d in days(d0, d1):
            row = {}
            for t in ("transactions", "logs", "traces"):
                sql = (f"SELECT block_number FROM `{PUBLIC}.crypto_ethereum.{t}` WHERE block_timestamp >= TIMESTAMP('{d}') "
                       f"AND block_timestamp < TIMESTAMP_ADD(TIMESTAMP('{d}'), INTERVAL 1 DAY)")
                r = _job(project, sql)
                row[t] = r["bytes"] if r["ok"] else r["error"][:120]
            cov[d] = dict(window=w, **row)
    rep["coverage_partition_bytes"] = cov
    rep["coverage_days_missing"] = [d for d, v in cov.items() if any(not isinstance(v[t], int) or v[t] == 0 for t in ("transactions", "logs", "traces"))]
    # query dry runs per window
    c = consts()
    qres = {}
    for qf in ("q2_candidates.sql", "q3_reverted.sql", "q4_ethusd.sql"):
        tmpl = (Q / qf).read_text()
        for w, (d0, d1) in WINDOWS.items():
            sql = tmpl
            for k, v in c.items():
                sql = sql.replace("{" + k + "}", v)
            sql = sql.replace("{d0}", d0).replace("{d1}", d1)
            qres[f"{qf}|{w}"] = dict(date_range=f"{d0}..{d1}", **_job(project, sql))
    rep["query_dry_runs"] = qres
    ok = [v for v in qres.values() if v.get("ok")]
    tot = sum(v["bytes"] for v in ok)
    rep["totals"] = dict(bytes=tot, tib=tot / 2 ** 40, usd_if_all_billed=tot / 2 ** 40 * USD_PER_TIB,
                         usd_after_free_tier=max(0.0, tot / 2 ** 40 - 1.0) * USD_PER_TIB,
                         note="Free tier 1 TiB/month applies per billing account; BigQuery sandbox (no billing) cannot be charged and fails queries beyond its limits")
    OUT.write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({k: v for k, v in rep.items() if k != "coverage_partition_bytes"}, indent=1, default=str)[:15000])


if __name__ == "__main__":
    sys.exit(main())
