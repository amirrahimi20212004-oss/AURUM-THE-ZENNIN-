"""P912 Phase 0 — session calendar and clock-exposure audit for H1.

1. NYSE calendar: every valid US500/US100 session is checked against
   NYSE full holidays and 13:00 early closes (rules below, 2015-2026,
   including the 2018-12-05 and 2025-01-09 national days of mourning).
2. Clock exposure: H1 trades in the US-EU DST gap weeks, the only days
   where the "New York" and "London-5h" clocks disagree; for 2016-2018
   (clock verified by signatures only, not by an independent feed) H1 is
   recomputed under the alternative clock as a sensitivity.
3. Exclusions: valid-session share by year (missing sessions are absent,
   never zero-return).
Writes docs/evidence/p912/calendar_audit.json.
"""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "p911"))
import rules as RL  # noqa: E402, N812
import run as RUN  # noqa: E402, N812
import stats as ST  # noqa: E402, N812
import tape as T  # noqa: E402, N812

ROOT = HERE.parents[5]
OUT = ROOT / "docs" / "evidence" / "p912" / "calendar_audit.json"


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    mo = (h + m - 7 * n + 114) // 31
    return date(y, mo, (h + m - 7 * n + 114) % 31 + 1)


def nth(y, mo, wd, n):
    d = date(y, mo, 1)
    d += timedelta(days=(wd - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def last(y, mo, wd):
    d = date(y, mo + 1, 1) - timedelta(days=1) if mo < 12 else date(y, 12, 31)
    return d - timedelta(days=(d.weekday() - wd) % 7)


def observed(d):
    return d - timedelta(days=1) if d.weekday() == 5 else d + timedelta(days=1) if d.weekday() == 6 else d


def nyse_holidays(y):
    hs = {observed(date(y, 1, 1)), nth(y, 1, 0, 3), nth(y, 2, 0, 3), easter(y) - timedelta(days=2),
          last(y, 5, 0), observed(date(y, 7, 4)), nth(y, 9, 0, 1), nth(y, 11, 3, 4),
          observed(date(y, 12, 25))}
    if y >= 2022:
        hs.add(observed(date(y, 6, 19)))
    hs |= {d for d in (date(2018, 12, 5), date(2025, 1, 9)) if d.year == y}
    # New Year on Saturday is NOT observed on the prior Friday by NYSE
    if date(y + 1, 1, 1).weekday() == 5:
        hs.discard(date(y, 12, 31))
    return hs


def early_closes(y):
    out = {nth(y, 11, 3, 4) + timedelta(days=1)}
    j3 = date(y, 7, 3)
    if j3.weekday() < 5 and date(y, 7, 4).weekday() not in (0,) and j3.weekday() != 4:
        out.add(j3)
    if date(y, 7, 4).weekday() == 0 or date(y, 7, 4).weekday() == 3:  # Jul 3 Fri before Sat 4th is a holiday
        pass
    c24 = date(y, 12, 24)
    if c24.weekday() < 5:
        out.add(c24)
    return {d for d in out if d.weekday() < 5} - nyse_holidays(y)


def gap_weeks(y):
    def nth_sun(m, n):
        d = date(y, m, 1)
        return d + timedelta(days=(6 - d.weekday()) % 7) + timedelta(weeks=n - 1)

    def last_sun(m):
        d = date(y, m + 1, 1) - timedelta(days=1)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    return [(nth_sun(3, 2), last_sun(3)), (last_sun(10), nth_sun(11, 1))]


def in_gap(d):
    return any(a <= d < b for a, b in gap_weeks(d.year))


def main():
    pre = json.loads((ROOT / "docs/evidence/p911/results_prehold.json").read_text())
    hold = json.loads((ROOT / "docs/evidence/p911/results_holdout.json").read_text())
    trades = pre["hypotheses"]["H1_OPEN_DRIFT"]["trades_dv"] + hold["hypotheses"]["H1_OPEN_DRIFT"]["trades"]
    out = {"holiday_sessions": {}, "early_close_sessions": {}, "valid_share_by_year": {}}
    for pair in RUN.PRIMARY:
        ss = T.hd_sessions(pair, date(2015, 1, 1), date(2026, 9, 30))
        name = T.HD_NAME[pair]
        hol = [str(s.day) for s in ss if s.day in nyse_holidays(s.day.year)]
        ec = [str(s.day) for s in ss if s.day in early_closes(s.day.year)]
        out["holiday_sessions"][name] = hol
        out["early_close_sessions"][name] = ec
        by = {}
        for s in ss:
            by[s.day.year] = by.get(s.day.year, 0) + 1
        out["valid_share_by_year"][name] = {
            y: by.get(y, 0) / sum(1 for k in range(366)
                                  if (d := date(y, 1, 1) + timedelta(days=k)).year == y and d.weekday() < 5
                                  and d not in nyse_holidays(y) and d <= date(2026, 9, 30))
            for y in range(2015, 2027)}
    ec_days = {d for v in out["early_close_sessions"].values() for d in v}
    out["h1_trades_on_early_close_days"] = [
        {k: t[k] for k in ("date", "inst", "r_base")} for t in trades if t["date"] in ec_days]
    gap = [t for t in trades if in_gap(date.fromisoformat(t["date"]))]
    out["h1_gap_week_trades"] = {"n": len(gap), "sum_base_R": sum(t["r_base"] for t in gap),
                                 "by_year": {}}
    for t in gap:
        y = t["date"][:4]
        e = out["h1_gap_week_trades"]["by_year"].setdefault(y, {"n": 0, "sum_base_R": 0.0})
        e["n"] += 1
        e["sum_base_R"] += t["r_base"]
    # sensitivity: 2016-2018 gap-week sessions rebuilt under the alternative clock
    alt = []
    for pair in RUN.PRIMARY:
        for y in (2016, 2017, 2018):
            for a, b in gap_weeks(y):
                ss = T.hd_sessions(pair, a - timedelta(days=40), b, tz="EST_EU")
                for s in ss:
                    if a <= s.day < b:
                        alt += list(RUN.run_rule(RL.open_drift, [s], {}))
    unverified = [t for t in gap if "2016" <= t["date"][:4] <= "2018"]
    dv = pre["hypotheses"]["H1_OPEN_DRIFT"]["trades_dv"]
    keep = [t for t in dv if t not in unverified]
    swapped = keep + [t for t in alt if t["date"] < "2020"]
    out["clock_sensitivity_2016_2018"] = {
        "unverified_gap_week_trades": len(unverified),
        "their_sum_base_R": sum(t["r_base"] for t in unverified),
        "alt_clock_trades": len(alt), "alt_clock_sum_base_R": sum(t["r_base"] for t in alt),
        "disc_val_base_committed": ST.clustered(dv, "r_base"),
        "disc_val_base_excluding_unverified": ST.clustered(keep, "r_base"),
        "disc_val_base_with_alt_clock": ST.clustered(swapped, "r_base"),
    }
    OUT.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: v for k, v in out.items() if k != "valid_share_by_year"}, indent=1, default=str)[:3000])
    print({k: {y: round(s, 3) for y, s in v.items()} for k, v in out["valid_share_by_year"].items()})


if __name__ == "__main__":
    main()
