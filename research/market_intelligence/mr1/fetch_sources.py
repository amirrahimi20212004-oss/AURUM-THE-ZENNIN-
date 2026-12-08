"""M-R1 source fetcher — free public sources only, cached raw with SHA-256 provenance. Run once; the replay never
touches the network (it reads the cache).

* ALFRED (alfred.stlouisfed.org, no key): `alfredgraph.csv?id=S&vintage_date=D` returns the series exactly as it
  was published on date D. Weekly scan + bisection finds the first date each new vintage appeared.
* Federal Reserve FOMC historical pages (www.federalreserve.gov): meeting dates.
Blocked or unavailable sources are recorded in source_status.json, never substituted.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import date, timedelta
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "mr1_data" / "raw"
UA = {}  # library default User-Agent (python-requests); a custom UA string was dropped by the egress proxy
ALFRED = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"
SERIES = {"CPIAUCSL": "BLS CPI-U (SA), monthly", "PAYEMS": "BLS nonfarm payrolls (SA), monthly",
          "UNRATE": "BLS unemployment rate (SA), monthly"}
SCAN_START, SCAN_END, OBS_START = date(2018, 6, 1), date(2019, 9, 30), "2017-01-01"
FOMC_YEARS = (2017, 2018, 2019)
_s = requests.Session()


def _get(url, params=None, tries=4):
    for k in range(tries):
        try:
            r = _s.get(url, params=params, headers=UA, timeout=60)
            if r.status_code == 200:
                time.sleep(0.25)
                return r.text
            last = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            last = type(e).__name__
        time.sleep(2 ** k)
    raise RuntimeError(f"{url} {params}: {last}")


def vintage(series: str, d: date) -> str:
    p = RAW / "alfred" / series / f"{d.isoformat()}.csv"
    if p.exists():
        return p.read_text()
    txt = _get(ALFRED, dict(id=series, vintage_date=d.isoformat(), cosd=OBS_START, coed=SCAN_END.isoformat()))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(txt)
    return txt


def body(txt: str) -> str:
    return "\n".join(txt.strip().splitlines()[1:])          # drop the header (it contains the vintage label)


def scan(series: str) -> list[str]:
    """Return the sorted list of first-appearance dates of every distinct vintage in the scan window."""
    firsts = [SCAN_START]
    prev_d, prev_b = SCAN_START, body(vintage(series, SCAN_START))
    d = SCAN_START
    while d < SCAN_END:
        nd = min(d + timedelta(days=7), SCAN_END)
        nb = body(vintage(series, nd))
        if nb != prev_b:                                      # a change happened in (prev_d, nd]: bisect
            lo, hi = prev_d, nd
            while (hi - lo).days > 1:
                mid = lo + timedelta(days=(hi - lo).days // 2)
                if body(vintage(series, mid)) == prev_b:
                    lo = mid
                else:
                    hi = mid
            firsts.append(hi)
            # a second change inside the same week is caught by re-scanning from hi
            prev_d, prev_b = hi, body(vintage(series, hi))
            d = hi
            continue
        prev_d, prev_b, d = nd, nb, nd
    return [x.isoformat() for x in firsts]


def main():
    status = {}
    manifest = {}
    for s in SERIES:
        try:
            firsts = scan(s)
            manifest[s] = dict(description=SERIES[s], vintage_first_dates=firsts)
            status[f"alfred:{s}"] = "OK"
        except Exception as e:
            status[f"alfred:{s}"] = f"BLOCKED: {e}"
        print(s, status[f"alfred:{s}"], len(manifest.get(s, {}).get("vintage_first_dates", [])), flush=True)
    for y in FOMC_YEARS:
        url = f"https://www.federalreserve.gov/monetarypolicy/fomchistorical{y}.htm"
        p = RAW / "fomc" / f"fomchistorical{y}.htm"
        try:
            if not p.exists():
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(_get(url))
            status[f"fomc:{y}"] = "OK"
        except Exception as e:
            status[f"fomc:{y}"] = f"BLOCKED: {e}"
    # sources checked in this session that are blocked/unavailable (recorded, never substituted)
    status.update({
        "bls:release_schedule": "BLOCKED: www.bls.gov returns HTTP 403 to automated clients without contact "
                                "identification; not circumvented. Upcoming release dates are therefore UNAVAILABLE "
                                "ex ante; past release dates are taken from ALFRED vintage first-appearance dates.",
        "cftc:cot_history": "BLOCKED: www.cftc.gov/files/... bulk history returns HTTP 403 to automated clients; "
                            "not circumvented. Measured positioning UNAVAILABLE.",
        "fred:api": "CREDENTIAL_REQUIRED: api.stlouisfed.org needs a free API key (not configured). ALFRED graph CSV "
                    "used instead.",
        "databento:cross_asset_bars": "NOT_HELD: ES/ZN/6E/GC/CL bars require an approved purchase ($0.26 daily).",
        "consensus_expectations": "UNAVAILABLE: proprietary (survey medians); true surprises cannot be computed.",
        "options_positioning": "UNAVAILABLE: no historical open-interest source.",
    })
    files = sorted(RAW.rglob("*.*"))
    manifest["_files_sha256"] = {str(f.relative_to(RAW)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    (RAW.parent / "source_status.json").write_text(json.dumps(status, indent=1))
    (RAW.parent / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
