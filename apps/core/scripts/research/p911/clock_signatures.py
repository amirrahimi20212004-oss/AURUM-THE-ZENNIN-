"""P911 — clock signatures of the HistData files, per year (no returns).

Two signatures that do not depend on any trading rule:
* the CME daily halt (longest gap starting 13:00-19:00 file time) in
  February, the US-EU spring DST gap, April, the autumn gap and November;
* the Xetra-open volatility peak (02:30-05:00 file time) for GER40 in the
  same windows.
A constant halt (in exchange time) across the windows identifies the clock.
Writes docs/evidence/p911/clock_signatures.json.
"""

from __future__ import annotations

import io
import itertools
import json
import statistics as st
import zipfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import tape as T  # noqa: N812

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p911" / "clock_signatures.json"


def nth_sunday(y, m, n):
    d = date(y, m, 1)
    d += timedelta(days=(6 - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def last_sunday(y, m):
    d = date(y, m + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() + 1) % 7)


def windows(y):
    return {"Feb": (date(y, 2, 1), date(y, 2, 28)),
            "spring_gap": (nth_sunday(y, 3, 2), last_sunday(y, 3)),
            "Apr": (date(y, 4, 5), date(y, 4, 30)),
            "autumn_gap": (last_sunday(y, 10), nth_sunday(y, 11, 1))}


def raw(pair):
    rows = defaultdict(dict)
    for f in sorted(T.HD_DIR.glob(f"{pair}_*.zip")):
        with zipfile.ZipFile(f) as z:
            n = next(x for x in z.namelist() if x.endswith(".csv"))
            for line in io.TextIOWrapper(z.open(n), encoding="ascii"):
                p = line.split(";")
                rows[p[0][:8]][int(p[0][9:11]) * 60 + int(p[0][11:13])] = (float(p[1]), float(p[4]))
    return rows


def days(a, b):
    d = a
    while d < b:
        if d.weekday() < 5:
            yield d
        d += timedelta(days=1)


def halt(day_rows):
    m = sorted(day_rows)
    best = max(((b - a, a) for a, b in itertools.pairwise(m) if 780 <= a <= 1140), default=(0, None))
    return best[1] if best[0] >= 40 else None


def peak(rows, a, b, lo=150, hi=300):
    acc, cnt = defaultdict(float), defaultdict(int)
    for d in days(a, b):
        r = rows.get(f"{d:%Y%m%d}", {})
        for mnt in range(lo, hi):
            if mnt in r:
                acc[mnt] += abs(r[mnt][1] - r[mnt][0])
                cnt[mnt] += 1
    return max(acc, key=lambda x: acc[x] / cnt[x]) if acc else None


def hhmm(x):
    return None if x is None else f"{int(x) // 60:02d}:{int(x) % 60:02d}"


def main():
    out = {}
    for pair, kind in (("SPXUSD", "halt"), ("NSXUSD", "halt"), ("GRXEUR", "xetra_open_peak")):
        rows = raw(pair)
        for y in range(2015, 2027):
            rec = {}
            for w, (a, b) in windows(y).items():
                if kind == "halt":
                    v = [h for d in days(a, b) if (h := halt(rows.get(f"{d:%Y%m%d}", {}))) is not None]
                    rec[w] = hhmm(st.median(v)) if v else None
                else:
                    rec[w] = hhmm(peak(rows, a, b))
            out[f"{T.HD_NAME[pair]}|{kind}|{y}"] = rec
            print(pair, y, rec, flush=True)
    OUT.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
