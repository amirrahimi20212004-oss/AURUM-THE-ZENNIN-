"""Joint MMF + M-R2 preflight: exact chronological windows and expected sample sizes from the exchange calendar alone
(no market data). Early-close days and data-quality exclusions that only the data can reveal are listed separately."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "market_intelligence/mr2"))
import mr2  # noqa: E402  (us_market_holidays, contract_expiry)

START, END = pd.Timestamp("2010-06-07"), pd.Timestamp("2016-12-30")     # first / last regular session in the window
DEGRADED = pd.to_datetime(["2014-06-11", "2014-06-12", "2014-06-13", "2014-06-15", "2014-09-22", "2014-09-23",
                           "2014-09-24", "2014-09-25"])                   # Databento condition (data_audit.json)
KNOWN_CLOSURES = pd.to_datetime(["2012-10-29", "2012-10-30"])            # Hurricane Sandy (schedule audit)


def second_thursday(y, m):
    d = pd.Timestamp(y, m, 1)
    return d + pd.Timedelta(days=(3 - d.weekday()) % 7 + 7)


def sessions():
    hol = set()
    for y in range(2010, 2017):
        hol |= set(mr2.us_market_holidays(y))
    days = pd.bdate_range(START, END)
    days = days[~days.isin(pd.DatetimeIndex(sorted(hol))) & ~days.isin(KNOWN_CLOSURES)]
    return days


def roll_mask(days):
    m = pd.Series(False, index=days)
    for y in range(2010, 2017):
        for mo in (3, 6, 9, 12):
            rd = second_thursday(y, mo)
            m |= (days >= rd - pd.Timedelta(days=1)) & (days <= rd + pd.Timedelta(days=8))
    return m.values


def main():
    d = sessions()
    roll = roll_mask(d)
    deg = d.isin(DEGRADED)
    mmf = d[~roll & ~deg]
    # MMF: features need 20-session history (rv20) and the trailing-252 winsorisation; models need >= 504 eligible
    BURN, TRAIN = 126, 378                       # MMF Amendment 1: winsorisation min history 126; min training 378
    first_feat = mmf[BURN]
    first_oos = mmf[BURN + TRAIN]
    oos = mmf[mmf >= first_oos]
    # M-R2 (v1.1): decision days need the 14:00 and 15:00 bars (no early closes / holidays); MIN_TRAIN = 378 labelled rows
    mr2_days = d[~deg]
    out = dict(
        calendar_sessions=int(len(d)), by_year={int(y): int(n) for y, n in pd.Series(d.year).value_counts().sort_index().items()},
        roll_window_sessions=int(roll.sum()), degraded_sessions=int(deg.sum()),
        MMF_v1_0_as_written=dict(first_oos_session=str(mmf[252 + 504].date()), oos_sessions=int((mmf >= mmf[756]).sum()),
                                 note="v1.0 stated 'about mid-2012, about 1,000 sessions': an error, corrected by Amendment 1"),
        MMF=dict(eligible_sessions=int(len(mmf)), feature_burn_in_sessions=BURN, model_min_train_sessions=TRAIN,
                 first_feature_session=str(first_feat.date()), first_oos_session=str(first_oos.date()),
                 last_oos_session=str(oos[-1].date()), oos_sessions=int(len(oos)),
                 oos_by_year={int(y): int(n) for y, n in pd.Series(oos.year).value_counts().sort_index().items()},
                 note="early-close sessions (< 380 RTH bars, about 3-4 per year) and sessions whose prior session is on "
                      "another contract are removed after download by the frozen rules; expect about 20-30 fewer"),
        MR2=dict(calendar_decision_day_candidates=int(len(mr2_days)), min_train_rows=mr2.MIN_TRAIN,
                 approx_scored_days=int(len(mr2_days) - mr2.MIN_TRAIN),
                 note="early closes, Monday holidays, thin 14:00 bars and gaps > 4 days are removed by M-R2's frozen rules"))
    json.dump(out, open(HERE / "windows.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
