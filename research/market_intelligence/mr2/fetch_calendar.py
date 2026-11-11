"""M-R2 scheduled-release calendar 2010-06 .. 2017-01 (free public sources; cached raw files). Not market data.

* FOMC scheduled statements: federalreserve.gov historical pages (meeting headings); 14:00 ET assumed
  (ASSUMED_TIME). Unscheduled actions are excluded from the feature (not known in advance).
* Employment Situation (PAYEMS) and CPI (CPIAUCSL) release dates: first ALFRED vintage containing the reference
  month; 08:30 ET assumed (ASSUMED_TIME). BLS publishes its release schedule a year ahead, so the dates are treated
  as known in advance (ASSUMED_AVAILABILITY; the BLS site itself blocks automated clients).
Reuses the bisection and request helpers of research/two_model/onz/fetch_catalysts.py with a different cache folder.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "two_model" / "onz"))
import fetch_catalysts as FC  # noqa: E402

FC.RAW = HERE / "calendar_raw"


def fomc(year: int) -> list[str]:
    p = FC.RAW / f"fomchistorical{year}.htm"
    if not p.exists():
        p.write_text(FC._get(f"https://www.federalreserve.gov/monetarypolicy/fomchistorical{year}.htm"))
    html = p.read_text(encoding="utf-8", errors="replace")
    out = []
    for h in re.findall(r"<h5[^>]*>(.*?)</h5>", html, flags=re.S):
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h)).strip()
        x = re.match(rf"^[A-Za-z]+\s+\d{{1,2}}-([A-Za-z]+)\s+(\d{{1,2}})\s+Meeting\s*-\s*{year}$", t)   # "July 31-August 1"
        if x:
            out.append(date(year, FC._month(x.group(1)), int(x.group(2))).isoformat())
            continue
        m = re.match(rf"^([A-Za-z]+)(?:/([A-Za-z]+))?\s+(\d{{1,2}})(?:-(\d{{1,2}}))?\s+Meeting\s*-\s*{year}$", t)
        if m:
            m1, m2, d1, d2 = m.groups()
            out.append(date(year, FC._month(m2 or m1), int(d2 or d1)).isoformat())
    return sorted(out)


def main():
    FC.RAW.mkdir(exist_ok=True)
    cal, status = [], {}
    for y in range(2010, 2017):
        ds = fomc(y)
        cal += [dict(kind="FOMC", date=d, time_et="14:00", quality="ASSUMED_TIME") for d in ds]
        status[f"fomc:{y}"] = len(ds)
    for series, kind in (("PAYEMS", "NFP"), ("CPIAUCSL", "CPI")):
        ref, n = date(2010, 5, 1), 0
        while ref <= date(2016, 11, 1):
            d = FC.release_date(series, ref)
            if d is not None and date(2010, 6, 1) <= d <= date(2016, 12, 31):
                cal.append(dict(kind=kind, date=d.isoformat(), time_et="08:30", quality="ASSUMED_TIME;ASSUMED_AVAILABILITY"))
                n += 1
            ref = (ref.replace(day=28) + timedelta(days=4)).replace(day=1)
        status[f"alfred:{series}"] = n
        print(series, n, flush=True)
    json.dump(dict(status=status, catalysts=sorted(cal, key=lambda x: (x["date"], x["kind"]))),
              open(HERE / "calendar_2010_2016.json", "w"), indent=1)
    print(json.dumps(status))


if __name__ == "__main__":
    main()
