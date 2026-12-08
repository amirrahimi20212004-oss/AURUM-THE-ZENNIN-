"""Free Databento metadata client for E1 quoting. HARD GUARD: only /v0/metadata.* endpoints can be called.
No timeseries or batch (billable) endpoint is reachable from this module. Auth is proxy-injected."""
from __future__ import annotations

import time

import requests

BASE = "https://hist.databento.com/v0/metadata."
ALLOWED = {"get_cost", "get_record_count", "get_billable_size", "get_dataset_range", "list_unit_prices",
           "list_schemas", "list_fields", "get_dataset_condition"}
_s = requests.Session()


def call(endpoint: str, method: str = "POST", **params):
    if endpoint not in ALLOWED:
        raise PermissionError(f"refused: {endpoint} is not a free metadata endpoint")
    url = BASE + endpoint
    for attempt in range(8):
        try:
            r = (_s.post(url, data=params, timeout=60) if method == "POST" else _s.get(url, params=params, timeout=60))
        except requests.exceptions.RequestException:
            time.sleep(min(2 ** attempt, 60))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(float(r.headers.get("Retry-After", 2 ** attempt)))
            continue
        if r.status_code >= 400:
            raise RuntimeError(f"{endpoint} HTTP {r.status_code}: {r.text[:300]}")
        return r.json()
    raise RuntimeError("rate limited")


def quote(start: str, end: str, schema: str, symbols: str = "NQ.c.0", stype_in: str = "continuous",
          dataset: str = "GLBX.MDP3") -> dict:
    p = dict(dataset=dataset, start=start, end=end, symbols=symbols, schema=schema, stype_in=stype_in,
             stype_out="instrument_id")
    return dict(cost=float(call("get_cost", **p)), records=int(call("get_record_count", **p)),
                bytes=int(call("get_billable_size", **p)))
