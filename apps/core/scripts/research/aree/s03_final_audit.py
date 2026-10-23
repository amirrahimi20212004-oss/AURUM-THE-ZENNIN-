"""S03 final pre-run audit (owner Decision D). DATA PROPERTIES ONLY.

    python3 s03_final_audit.py   # writes docs/evidence/aree/s03_final_audit.json

Never computes y(d) (the 15:00-15:59 return) or any other window return,
and never reads a price inside 15:00-15:59 ET. It reads:
* bar PRESENCE and VOLUME in the window (coverage, zero-volume bars);
* prices at 12:00 ET only (k = 150), to locate contract rolls from the
  daily futures-vs-ETF basis, outside the outcome window;
* timestamps (session shape: first / last regular bar labels).
Event counts and the analytic MDE are recomputed from the usable events.
S03's frozen code is imported, never modified.
"""

from __future__ import annotations

import json
import math
import statistics as st
from collections import Counter
from pathlib import Path

import aree_data
import lse
import s02_month_end as m2
import s03_core as c3
import s03_provenance as p3

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
S, E = c3.WINDOWS["primary_1500_1559"]
NOON = 150  # 12:00 ET bar, minutes from 09:30
PAIRS = {"ES.F": "SPY", "NQ.F": "QQQ"}


def coverage(bars: dict[int, tuple[float, ...]]) -> tuple[bool, int]:
    present = sum(1 for k in range(S, E + 1) if k in bars)
    ok = S in bars and E in bars and present >= c3.MIN_WINDOW_COVERAGE * (E - S + 1)
    return ok, present


def main() -> None:
    cal, tr = m2.load()
    days = c3.calendar_days(cal)
    intr = {
        s: p3.bars(aree_data.fetch(s, "1m", range(2016, 2023), family_floor=2016))
        for s in PAIRS
    }
    for s in ("SPY", "QQQ"):
        intr[s] = p3.bars(
            [r for y in range(2008, 2023) for r in lse.load(s, range(y, y + 1))]
        )
    out: dict[str, object] = {
        "window_minutes_from_0930": [S, E],
        "outcomes_computed": False,
    }

    # 1. events: month-ends with a signal, and their window coverage
    for inst, b in intr.items():
        first = min(b)
        me = [d for d in days if d.is_month_end and cal[d.i].isoformat() >= first]
        ctrl = [d for d in days if d.is_control and cal[d.i].isoformat() >= first]
        usable, dropped = 0, []
        for d in me:
            if c3.signal(tr["SPY"], tr["TLT"], d) is None:
                dropped.append((cal[d.i].isoformat(), "no signal"))
                continue
            ok, present = coverage(b.get(cal[d.i].isoformat(), {}))
            if ok:
                usable += 1
            else:
                dropped.append((cal[d.i].isoformat(), f"window bars {present}/60"))
        ctrl_ok = sum(
            1
            for d in ctrl
            if c3.signal(tr["SPY"], tr["TLT"], d) is not None
            and coverage(b.get(cal[d.i].isoformat(), {}))[0]
        )
        zero_vol = Counter()
        for d in me:
            for k in range(S, E + 1):
                bar = b.get(cal[d.i].isoformat(), {}).get(k)
                if bar is not None and len(bar) > 4 and bar[4] == 0.0:
                    zero_vol[cal[d.i].isoformat()[:4]] += 1
        regular = [v for v in b.values() if any(0 <= k < 390 for k in v)]
        out[inst] = {
            "first_session": first,
            "month_ends_in_span": len(me),
            "usable_month_end_events": usable,
            "dropped_month_ends": dropped,
            "usable_control_days": ctrl_ok,
            "zero_volume_window_bars_on_month_ends_by_year": dict(zero_vol),
            "analytic_mde_rho_two_sided_80pct": (
                (1.959964 + 0.841621) / math.sqrt(usable) if usable else None
            ),
            "sessions_with_bar_at_0930": sum(1 for v in regular if 0 in v),
            "sessions_with_bar_at_1559": sum(1 for v in regular if 389 in v),
            "sessions_with_any_bar_1600_1614": sum(
                1 for v in regular if any(390 <= k < 405 for k in v)
            ),
            "sessions_with_any_bar_before_0930": sum(
                1 for v in regular if any(k < 0 for k in v)
            ),
            "regular_sessions": len(regular),
        }

    # 2. early closes: month-end sessions with no regular bars after 13:15 ET in the ETF
    early = []
    for d in days:
        if not d.is_month_end:
            continue
        iso = cal[d.i].isoformat()
        spy = intr["SPY"].get(iso, {})
        if spy and not any(225 < k < 390 for k in spy):
            early.append(
                {
                    "date": iso,
                    **{i: coverage(intr[i].get(iso, {}))[1] for i in intr},
                }
            )
    out["early_close_month_ends_window_bar_counts"] = early

    # 3. rolls: daily noon basis ln(F/ETF); steps vs month-end windows
    me_dates = {cal[d.i].isoformat() for d in days if d.is_month_end}
    for fut, etf in PAIRS.items():
        f, e = intr[fut], intr[etf]
        sess = sorted(x for x in f if NOON in f[x] and x in e and NOON in e[x])
        basis = [(x, math.log(f[x][NOON][3] / e[x][NOON][3])) for x in sess]
        steps = [
            (basis[i][0], basis[i - 1][0], (basis[i][1] - basis[i - 1][1]) * 1e4)
            for i in range(1, len(basis))
        ]
        mad = st.median(abs(s[2]) for s in steps)
        big = [s for s in steps if abs(s[2]) > max(20.0, 8 * mad)]
        out[f"{fut}_noon_basis"] = {
            "sessions": len(basis),
            "median_abs_daily_change_bp": mad,
            "steps_gt_threshold": [
                {
                    "to": a,
                    "from": b,
                    "bp": round(v, 1),
                    "month": a[5:7],
                    "interval_contains_month_end_window": b in me_dates,
                }
                for a, b, v in big
            ],
        }
    (EV / "s03_final_audit.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
