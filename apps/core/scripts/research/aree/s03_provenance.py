"""S03 provenance for ES.F / NQ.F 1m (2016-2022): data properties only.

    python3 s03_provenance.py    # writes docs/evidence/aree/s03_provenance.json

No S03 signal or outcome is computed. Disclosed exposure: the clock check
correlates 1-minute changes of ES with SPY and NQ with QQQ (P911's
method), and the roll check reads intraday futures/ETF price ratios.
Neither conditions on month-end or on any signal.

Checks per symbol:
1. Coverage: sessions present vs the NYSE rule calendar; per session, the
   count of RTH minutes 09:30-15:59 ET and of the 15:00-15:59 window.
2. Integrity: duplicate timestamps, OHLC inconsistencies.
3. Clock: the lag in minutes (-60..+60) that maximises the correlation of
   1m changes with the ETF, on 40 sampled sessions per year in both DST
   regimes. Expected 0.
4. Volume semantics: the median 1m RTH volume by year (are these plausible
   CME contract counts?).
5. Roll / contract switching: the largest intraday jump in log(fut/etf)
   inside 09:30-15:59 on each session. A mid-session contract switch
   shows as a jump >> the typical intraday basis noise.
6. Post-close bars: whether bars exist 16:00-16:14 ET (CME equity-index
   futures trade to 16:15/17:00).
"""

from __future__ import annotations

import json
import math
import random
import statistics as st
from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import aree_data
import lse
import s02_data

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
ET = ZoneInfo("America/New_York")
PAIRS = {"ES.F": "SPY", "NQ.F": "QQQ"}
YEARS = range(2016, 2023)


def bars(rows: list[dict[str, object]]) -> dict[str, dict[int, tuple[float, ...]]]:
    out: dict[str, dict[int, tuple[float, ...]]] = {}
    for r in rows:
        t = (
            datetime.strptime(str(r["ts"])[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S")
            .replace(tzinfo=UTC)
            .astimezone(ET)
        )
        k = t.hour * 60 + t.minute - 570  # minutes from 09:30 ET
        if -570 <= k < 450:
            out.setdefault(t.date().isoformat(), {})[k] = tuple(
                float(r[x]) for x in ("open", "high", "low", "close")
            )  # type: ignore[arg-type]
            out[t.date().isoformat()][k] += (float(r.get("volume") or 0.0),)  # type: ignore[arg-type]
    return out


def main() -> None:
    cal = [
        d.isoformat() for d in s02_data.sessions(date(2016, 1, 1), date(2022, 12, 31))
    ]
    rng = random.Random(3003)
    out: dict[str, object] = {"window": "2016-2022", "nyse_sessions": len(cal)}
    for fut, etf in PAIRS.items():
        rows = aree_data.fetch(fut, "1m", YEARS, family_floor=2016)
        ts = [str(r["ts"]) for r in rows]
        fb = bars(rows)
        eb = bars([r for y in YEARS for r in lse.load(etf, range(y, y + 1))])
        first = min(fb)
        sess = [d for d in cal if d >= first]
        rth = {d: sum(1 for k in fb.get(d, {}) if 0 <= k < 390) for d in sess}
        last_hour = {d: sum(1 for k in fb.get(d, {}) if 330 <= k < 390) for d in sess}
        info: dict[str, object] = {
            "rows": len(rows),
            "first_session": first,
            "sessions_in_calendar": len(sess),
            "sessions_missing": [d for d in sess if rth[d] == 0],
            "sessions_rth_complete_390": sum(1 for d in sess if rth[d] == 390),
            "sessions_last_hour_complete_60": sum(
                1 for d in sess if last_hour[d] == 60
            ),
            "last_hour_missing_minutes_median": st.median(
                60 - v for v in last_hour.values()
            ),
            "duplicate_timestamps": len(ts) - len(set(ts)),
            "bad_ohlc": sum(
                1
                for r in rows
                if not (
                    float(r["low"]) <= min(float(r["open"]), float(r["close"]))  # type: ignore[arg-type]
                    and float(r["high"]) >= max(float(r["open"]), float(r["close"]))
                )
            ),  # type: ignore[arg-type]
            "post_close_bars_1600_1614_sessions": sum(
                1 for d in sess if any(390 <= k < 405 for k in fb.get(d, {}))
            ),
            "median_rth_volume_per_minute_by_year": {
                y: st.median(
                    [
                        b[4]
                        for d, bb in fb.items()
                        if d.startswith(str(y))
                        for k, b in bb.items()
                        if 0 <= k < 390
                    ]
                    or [0]
                )
                for y in YEARS
            },
        }
        # 3. clock
        lags: dict[int, int] = {}
        for y in YEARS:
            days = [
                d
                for d in sess
                if d.startswith(str(y))
                and rth[d] >= 380
                and d in eb
                and len(eb[d]) >= 380
            ]
            for d in rng.sample(days, min(40, len(days))):
                f, e = fb[d], eb[d]
                fr = {
                    k: math.log(f[k][3] / f[k - 1][3])
                    for k in range(1, 390)
                    if k in f and k - 1 in f
                }
                er = {
                    k: math.log(e[k][3] / e[k - 1][3])
                    for k in range(1, 390)
                    if k in e and k - 1 in e
                }
                best, best_c = 0, -2.0
                for lag in range(-60, 61):
                    xs = [(fr[k], er[k + lag]) for k in fr if k + lag in er]
                    if len(xs) < 200:
                        continue
                    a, b = zip(*xs, strict=True)
                    ma, mb = st.fmean(a), st.fmean(b)
                    num = sum((p - ma) * (q - mb) for p, q in xs)
                    den = math.sqrt(
                        sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)
                    )
                    c = num / den if den else 0.0
                    if c > best_c:
                        best, best_c = lag, c
                lags[best] = lags.get(best, 0) + 1
        info["clock_best_lag_minutes_histogram"] = dict(sorted(lags.items()))
        # 5. intraday basis jumps (contract switches inside the session)
        jumps = []
        for d in sess:
            f, e = fb.get(d, {}), eb.get(d, {})
            ks = [k for k in range(390) if k in f and k in e]
            if len(ks) < 300:
                continue
            basis = [math.log(f[k][3] / e[k][3]) for k in ks]
            jumps.append(
                (max(abs(basis[i] - basis[i - 1]) for i in range(1, len(basis))), d)
            )
        jumps.sort(reverse=True)
        info["intraday_basis_jump_bp_top5"] = [
            (round(j * 1e4, 1), d) for j, d in jumps[:5]
        ]
        info["intraday_basis_jump_bp_median"] = round(
            st.median(j for j, _ in jumps) * 1e4, 2
        )
        out[fut] = info
    (EV / "s03_provenance.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main()
