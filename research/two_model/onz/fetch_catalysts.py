"""ONZ scheduled-catalyst calendar (free public sources only; cached raw files). Not market-outcome data.

* FOMC statements: federalreserve.gov. 2017-2020 from the historical pages, 2021 from the calendars page; the
  statement date is read from the press-release link (monetaryYYYYMMDDa). Scheduled statements are stamped 14:00 ET
  (standard release time; ASSUMED_TIME). Unscheduled 2020 statements are kept with date only (time UNKNOWN).
* Employment Situation and CPI release dates: first ALFRED vintage date on which the reference month appears
  (PAYEMS, CPIAUCSL; no API key). BLS releases both at 08:30 ET (ASSUMED_TIME; bls.gov blocks automated clients).
* Earnings: NOT AVAILABLE. data.sec.gov is refused by this environment's network policy (and SEC requires a
  contact identity that is not supplied). Earnings are therefore UNKNOWN for every event, never "no news".
Only dates up to 2021-12-31 are collected.
"""
from __future__ import annotations

import json
import re
import shutil
import time
from datetime import date, timedelta
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
RAW = HERE / "catalyst_raw"
MR1_FOMC = HERE.parents[1] / "market_intelligence" / "mr1_data" / "raw" / "fomc"
ALFRED = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"
_s = requests.Session()
N_REQ = 0


def _get(url, params=None, tries=4):
    global N_REQ
    last = None
    for k in range(tries):
        try:
            r = _s.get(url, params=params, timeout=60)
            N_REQ += 1
            if r.status_code == 200:
                time.sleep(0.25)
                return r.text
            last = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            last = type(e).__name__
        time.sleep(2 ** k)
    raise RuntimeError(f"{url} {params}: {last}")


def has_month(series: str, ref: date, d: date) -> bool:
    """True if the vintage of `series` as published on date d already contains reference month `ref`."""
    p = RAW / "alfred" / series / f"{ref:%Y-%m}_{d.isoformat()}.csv"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(_get(ALFRED, dict(id=series, vintage_date=d.isoformat(), cosd=ref.isoformat(), coed=ref.isoformat())))
    rows = [ln.split(",") for ln in p.read_text().strip().splitlines()[1:]]
    return any(r[0] == ref.isoformat() and len(r) > 1 and r[1] not in ("", ".") for r in rows)


def release_date(series: str, ref: date) -> date | None:
    """First date on which month `ref` is published: bisection inside the two months after the reference month."""
    lo = (ref.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)     # last day of ref month
    hi = lo + timedelta(days=62)
    if has_month(series, ref, lo) or not has_month(series, ref, hi):
        return None
    while (hi - lo).days > 1:
        mid = lo + timedelta(days=(hi - lo).days // 2)
        if has_month(series, ref, mid):
            hi = mid
        else:
            lo = mid
    return hi


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def _month(tok: str) -> int:
    return next(i for i, name in enumerate(MONTHS, 1) if name.lower().startswith(tok.strip().lower()[:3]))


def fomc_statement_dates() -> list[dict]:
    """Scheduled meetings from the page headings ('June 9-10 Meeting - 2020'; 2021 from the calendar rows): the
    statement is released on the last meeting day. Unscheduled meetings and notation-vote announcements are taken
    from the statement link that follows their heading and kept with the date only."""
    RAW.mkdir(exist_ok=True)
    for y in (2017, 2018, 2019, 2020):
        p = RAW / f"fomchistorical{y}.htm"
        if not p.exists():
            src = MR1_FOMC / p.name
            if src.exists():
                shutil.copy(src, p)
            else:
                p.write_text(_get(f"https://www.federalreserve.gov/monetarypolicy/fomchistorical{y}.htm"))
    p = RAW / "fomccalendars.htm"
    if not p.exists():
        p.write_text(_get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"))
    out = {}
    for y in (2017, 2018, 2019, 2020):
        f = RAW / f"fomchistorical{y}.htm"
        html = f.read_text(encoding="utf-8", errors="replace")
        heads = list(re.finditer(r"<h5[^>]*>(.*?)</h5>", html, flags=re.S))
        for k, h in enumerate(heads):
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h.group(1))).strip()
            m = re.match(rf"^([A-Za-z]+)(?:/([A-Za-z]+))?\s+(\d{{1,2}})(?:-(\d{{1,2}}))?\s+Meeting\s*-\s*{y}$", txt)
            if m:                                             # scheduled meeting
                m1, m2, d1, d2 = m.groups()
                d = date(y, _month(m2 or m1), int(d2 or d1))
                out[d] = dict(kind="FOMC", date=d.isoformat(), time_et="14:00", source=f.name, quality="ASSUMED_TIME")
            elif "unscheduled" in txt or "notation vote" in txt:
                block = html[h.end():heads[k + 1].start() if k + 1 < len(heads) else len(html)]
                lk = re.search(rf"monetary({y}\d{{4}})a", block)
                if lk:
                    d = date(y, int(lk.group(1)[4:6]), int(lk.group(1)[6:]))
                    out.setdefault(d, dict(kind="FOMC_unscheduled", date=d.isoformat(), time_et=None, source=f.name,
                                           quality="DATE_ONLY"))
    html = (RAW / "fomccalendars.htm").read_text(encoding="utf-8", errors="replace")
    i = html.find("2021 FOMC Meetings")
    j = html.find("FOMC Meetings</a>", i + 30)
    sec = html[i:j if j > i else len(html)]
    for mon, dd in re.findall(r'fomc-meeting__month[^>]*><strong>(.*?)</strong></div>\s*<div class="fomc-meeting__date[^>]*>(.*?)</div>',
                              sec, flags=re.S):
        if "unscheduled" in dd.lower() or "notation" in dd.lower():
            continue
        days = re.findall(r"\d{1,2}", dd)
        d = date(2021, _month(mon.split("/")[-1]), int(days[-1]))
        out[d] = dict(kind="FOMC", date=d.isoformat(), time_et="14:00", source="fomccalendars.htm", quality="ASSUMED_TIME")
    return [v for d, v in sorted(out.items()) if date(2017, 4, 1) <= d <= date(2021, 12, 31)]


def main():
    cat = fomc_statement_dates()
    status = {"fomc": f"OK ({len(cat)} statements)"}
    for series, kind in (("PAYEMS", "NFP"), ("CPIAUCSL", "CPI")):
        n = 0
        ref = date(2017, 3, 1)
        while ref <= date(2021, 11, 1):
            d = release_date(series, ref)
            if d is not None and date(2017, 4, 1) <= d <= date(2021, 12, 31):
                cat.append(dict(kind=kind, date=d.isoformat(), time_et="08:30", source=f"ALFRED {series} ref {ref:%Y-%m}",
                                quality="ASSUMED_TIME"))
                n += 1
            ref = (ref.replace(day=28) + timedelta(days=4)).replace(day=1)
        status[f"alfred:{series}"] = f"OK ({n} releases)"
        print(series, n, "requests so far", N_REQ, flush=True)
    status["earnings"] = ("UNAVAILABLE: data.sec.gov is refused by this environment's network policy (proxy 403), and SEC "
                          "asks automated clients for a contact identity that is not supplied. Earnings = UNKNOWN.")
    status["other_news"] = "UNAVAILABLE: no point-in-time news archive is held. Unscheduled news = UNKNOWN."
    json.dump(dict(status=status, catalysts=sorted(cat, key=lambda x: (x["date"], x["kind"]))),
              open(HERE / "catalysts.json", "w"), indent=1)
    print(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
