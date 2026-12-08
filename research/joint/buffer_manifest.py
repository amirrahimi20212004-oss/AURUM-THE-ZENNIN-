"""Structural manifest of M-R2's buffer-forced sessions (owner Option A, item 6). NO prices, returns or outcomes.

A session is buffer-forced when the previous trading day's most-traded outright expires within 10 calendar days, so
M-R2 v1.1's eligibility rule (expiry > d + 10 days) makes it select the most-traded ELIGIBLE contract instead.
Recorded: contract identities, expiry distances, previous-day volumes and share, the selected contract's 14:00-bar
volume and whether it passes M-R2's >= 100-contract rule, and whether its 14:00 and 15:00 ET bars exist (M-R2's
information and fill bars). Selection logic replicates mr2.daily_table's rule; mr2.py itself is not changed.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import integrity as I  # noqa: E402
import jdata as J  # noqa: E402

BUFFER, MIN_VOL = 10, 100


def manifest(out: pd.DataFrame) -> pd.DataFrame:
    out = J.outrights(out)
    day = J.trading_day(out.ts)
    et = out.ts.dt.tz_convert(J.ET)
    vol = out.assign(day=day).groupby(["day", "symbol"]).volume.sum().unstack().sort_index()
    hv = out.assign(day=day, h=et.dt.hour).groupby(["day", "h", "symbol"]).volume.sum()
    rows = []
    days = vol.index
    for i in range(1, len(days)):
        d, prev = days[i], days[i - 1]
        pv = vol.loc[prev].dropna()
        if pv.empty:
            continue
        leader = pv.idxmax()
        if (J.contract_expiry(leader) - d).days > BUFFER:
            continue
        elig = [s for s in pv.index if J.contract_expiry(s) > d + pd.Timedelta(days=BUFFER)]
        if not elig:
            continue
        front = max(elig, key=lambda s: pv[s])
        v14 = float(hv.get((d, 14, front), 0.0))
        rows.append(dict(day=str(d.date()), volume_leader_prev_day=leader, mr2_front=front,
                         days_to_leader_expiry=(J.contract_expiry(leader) - d).days,
                         days_to_front_expiry=(J.contract_expiry(front) - d).days,
                         leader_prev_day_volume=float(pv[leader]), front_prev_day_volume=float(pv[front]),
                         front_share_of_two=float(pv[front] / (pv[front] + pv[leader])),
                         front_volume_14h=v14, passes_min_14h_volume=bool(v14 >= MIN_VOL),
                         has_14h_bar=bool((d, 14, front) in hv.index), has_15h_bar=bool((d, 15, front) in hv.index)))
    return pd.DataFrame(rows)


def main():
    M = manifest(I.load(I.FILES["m1"]))
    p = HERE / "buffer_forced_manifest.csv"
    if p.exists():
        raise SystemExit("REFUSED: manifest exists (write-once)")
    M.to_csv(p, index=False)
    print(len(M), "sessions;", "pass liquidity rule:", int(M.passes_min_14h_volume.sum()),
          "median front share:", round(M.front_share_of_two.median(), 4),
          "days_to_leader_expiry:", M.days_to_leader_expiry.value_counts().sort_index().to_dict())


if __name__ == "__main__":
    main()
