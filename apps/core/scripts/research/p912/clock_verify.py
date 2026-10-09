"""P912 Phase 0 — independent verification of P911's HistData clock for
2019+, which P911 inferred from market signatures (CME halt, Xetra open)
rather than from an independent clock.

Reference: Dukascopy US500 BID minute candles (UTC-stamped by the
vendor), fetched for three windows: the 2021 and 2024 US-EU spring DST
gap weeks (where "New York" and "London-5h" disagree by one hour) and a
2024 summer control. For every candidate clock, the minute changes of
HistData SPXUSD on the US regular session are correlated with Dukascopy
at lags of -60, 0 and +60 minutes. The correct clock peaks at lag 0.
No trading rule or return enters. Writes docs/evidence/p912/clock_verification.json.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "p911"))
import tape as T  # noqa: E402, N812

OUT = HERE.parents[5] / "docs" / "evidence" / "p912" / "clock_verification.json"
NY = ZoneInfo("America/New_York")
WINDOWS = {"spring_gap_2021": (date(2021, 3, 15), date(2021, 3, 26)),
           "spring_gap_2024": (date(2024, 3, 11), date(2024, 3, 28)),
           "summer_2024": (date(2024, 6, 3), date(2024, 6, 14))}
CLOCKS = {"America/New_York": NY, "EST_fixed": "EST", "EST_EU (London-5h)": "EST_EU",
          "MEASURED (P911 adopted)": "MEASURED"}


def duka_bid(day):
    p = T.SCRATCH / "USA500IDXUSD" / f"{day:%Y}" / f"{day:%m}" / f"{day:%d}_BID.bi5"
    if not p.exists():
        return None
    base = datetime.combine(day, time(0), tzinfo=UTC)
    return {int((base + timedelta(seconds=r[0])).timestamp()) // 60: r[4]
            for r in T.decode(p.read_bytes(), T.POINT["USA500IDXUSD"])}


def corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    c = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    return c / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** 0.5


def main():
    out = {}
    for w, (a, b) in WINDOWS.items():
        days = [a + timedelta(days=k) for k in range((b - a).days + 1)]
        dk = {d: duka_bid(d) for d in days if d.weekday() < 5}
        dk = {d: v for d, v in dk.items() if v}
        for cname, tz in CLOCKS.items():
            hd = T._hd_rows("SPXUSD", range(a.year, a.year + 1), tz)
            res = {}
            for lag in (-60, 0, 60):
                xs, ys = [], []
                for d, dmap in dk.items():
                    k0 = int(datetime.combine(d, time(9, 31), tzinfo=NY).timestamp()) // 60
                    for i in range(385):
                        k = k0 + i
                        if all(x in hd for x in (k, k - 1)) and all(x in dmap for x in (k + lag, k + lag - 1)):
                            xs.append(hd[k][3] - hd[k - 1][3])
                            ys.append(dmap[k + lag] - dmap[k + lag - 1])
                res[lag] = round(corr(xs, ys), 3) if len(xs) > 100 else None
            out[f"{w}|{cname}"] = {"days": len(dk), "corr_by_lag": res}
            print(w, cname, len(dk), res, flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
