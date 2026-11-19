"""AMEV-1: free BigQuery METADATA reads (tables.get) for the public Ethereum datasets. No query job is created.
Writes table_metadata.json (write-once)."""
import json, datetime
from pathlib import Path
import bq_dryrun as B
OUT = Path(__file__).resolve().parent / "table_metadata.json"
if OUT.exists():
    raise SystemExit("REFUSED: exists")
def flat(fields, pre=""):
    out = []
    for f in fields:
        out.append(f"{pre}{f['name']}:{f['type']}{'[]' if f.get('mode')=='REPEATED' else ''}")
        if f.get("fields"):
            out += flat(f["fields"], pre + f["name"] + ".")
    return out
res = {}
for ds, tabs in (("crypto_ethereum", ["blocks", "transactions", "logs", "traces", "token_transfers"]),
                 ("goog_blockchain_ethereum_mainnet_us", ["blocks", "transactions", "receipts", "logs", "traces", "decoded_events", "token_transfers"])):
    for t in tabs:
        c, j = B.get(f"{B.API}/projects/{B.PUBLIC}/datasets/{ds}/tables/{t}")
        if c != 200:
            res[f"{ds}.{t}"] = dict(status=c, detail=str(j)[:300]); continue
        lm = j.get("lastModifiedTime")
        res[f"{ds}.{t}"] = dict(type=j.get("type"), numRows=j.get("numRows"), numBytes=j.get("numBytes"),
                                numLongTermBytes=j.get("numLongTermBytes"),
                                lastModified_utc=datetime.datetime.utcfromtimestamp(int(lm) / 1000).isoformat() if lm else None,
                                timePartitioning=j.get("timePartitioning"), clustering=j.get("clustering"),
                                view_query=(j.get("view") or {}).get("query", "")[:400] or None,
                                fields=flat(j.get("schema", {}).get("fields", [])))
OUT.write_text(json.dumps(res, indent=1))
for k, v in res.items():
    print(k, {x: v.get(x) for x in ("type", "numRows", "numBytes", "lastModified_utc", "timePartitioning", "clustering")})
    if v.get("view_query"): print("   VIEW:", v["view_query"][:200])
