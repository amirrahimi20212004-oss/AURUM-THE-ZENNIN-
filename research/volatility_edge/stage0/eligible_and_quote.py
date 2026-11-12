"""Stage 0: exact eligible dates, contract counts and the exact data quote. $0 (free symbology + metadata cost calls).

Eligible date d: (i) a frozen MMF T2 out-of-sample forecast exists (research/forecasting/out_2010_2016/forecasts_T2.csv),
(ii) OPRA cbbo-1m covers d (>= 2013-04-01), (iii) a standard-root QQQ option has its LAST TRADING DAY on d
(Saturday-dated monthlies before 2015-02 trade last on the Friday before). Window: 2013-04-01 .. 2016-12-30.
Contracts requested for d: every listed strike of that expiry within +/-BAND of an ex-ante centre = NQ futures price
at 10:00 (close of the 09:59 bar, from the frozen MMF panel; known at the decision time) / RATIO, calls and puts.
No option price, quote or outcome is read. Never touches 2017+ for purchase (DEV counts are structural only).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FC = ROOT / "research/forecasting/out_2010_2016/forecasts_T2.csv"
PANEL = ROOT / "research/forecasting/out_2010_2016/panel.csv"
CENSUS = HERE / "expiry_census.json"
OUT = HERE / "eligible_and_quote.json"
RATIO, BAND = 40.8, 0.06            # NDX/QQQ ~ 40-41 in 2013-2016 (public); the band absorbs ratio error of a few %
WINDOW_ET = ("09:58", "10:03")      # covers the 10:00 and 10:01 states (decision + first executable minute)
START, END = "2013-04-01", "2016-12-30"


def last_trading_day(exp: pd.Timestamp) -> pd.Timestamp:
    return exp - pd.Timedelta(days=1) if exp.weekday() == 5 else exp


def osi(exp, cp, k):
    return f"QQQ   {exp:%y%m%d}{cp}{int(round(k * 1000)):08d}"


def main(quote=True):
    cen = json.loads(CENSUS.read_text())
    ltd = {}
    for e, ks in cen["qqq_expiries"].items():
        ltd.setdefault(last_trading_day(pd.Timestamp(e)), []).append((pd.Timestamp(e), ks))
    fc = pd.read_csv(FC, index_col=0, parse_dates=True)
    P = pd.read_csv(PANEL, index_col=0, parse_dates=[0])
    days = fc.index[(fc.index >= START) & (fc.index <= END)]
    elig = [d for d in days if d in ltd]
    rows = []
    for d in elig:
        centre = float(P.loc[d, "price10"]) / RATIO
        for exp, ks in ltd[d]:
            near = [k for k in ks if abs(k / centre - 1) <= BAND]
            rows.append(dict(date=str(d.date()), expiry=str(exp.date()), centre_est=round(centre, 2), n_strikes_listed=len(ks),
                             n_strikes_in_band=len(near), symbols=[osi(exp, cp, k) for k in near for cp in "CP"]))
    R = pd.DataFrame(rows)
    res = dict(window=[START, END], mmf_oos_days_in_window=len(days), eligible_dates=int(R.date.nunique()),
               eligible_dates_by_year=R.drop_duplicates("date").date.str[:4].value_counts().sort_index().to_dict(),
               weekday_counts=pd.to_datetime(R.drop_duplicates("date").date).dt.day_name().value_counts().to_dict(),
               dates_with_two_expiries=int((R.groupby("date").size() > 1).sum()),
               contracts_requested=int(sum(len(s) for s in R.symbols)),
               strikes_in_band_median=float(R.n_strikes_in_band.median()), strikes_in_band_min=int(R.n_strikes_in_band.min()),
               independent_trading_dates=int(R.date.nunique()),
               calendar_weeks=int(pd.to_datetime(R.date.unique()).to_period("W").nunique()))
    # structural DEV counts for Stage 1 planning only (no purchase, no MMF DEV forecasts yet)
    dev = [d for d in ltd if pd.Timestamp("2017-04-03") <= d <= pd.Timestamp("2021-12-31")]
    res["dev_last_trading_days_2017_2021"] = len(dev)
    res["dev_by_year"] = pd.Series([d.year for d in dev]).value_counts().sort_index().to_dict()
    if quote:
        import databento as db
        c = db.Historical("proxy-injected")
        costs = []
        for r in rows:
            s = pd.Timestamp(f"{r['date']} {WINDOW_ET[0]}").tz_localize("America/New_York").tz_convert("UTC")
            e = pd.Timestamp(f"{r['date']} {WINDOW_ET[1]}").tz_localize("America/New_York").tz_convert("UTC")
            req = dict(dataset="OPRA.PILLAR", symbols=r["symbols"], stype_in="raw_symbol", schema="cbbo-1m",
                       start=s.isoformat(), end=e.isoformat())
            for i in range(5):
                try:
                    q = dict(cost=float(c.metadata.get_cost(**req)), records=int(c.metadata.get_record_count(**req)))
                    break
                except Exception as ex:                                  # transient 5xx / 422 recorded
                    q = dict(error=f"{type(ex).__name__}: {str(ex)[:160]}")
                    time.sleep(3 * (i + 1))
            costs.append(dict(date=r["date"], expiry=r["expiry"], **q))
        C = pd.DataFrame(costs)
        res["quote"] = dict(schema="cbbo-1m", window_et=WINDOW_ET, requests=len(C), errors=int(C.get("error", pd.Series(dtype=object)).notna().sum()),
                            total_usd=float(C.cost.sum()), total_records=int(C.records.sum()),
                            max_request_usd=float(C.cost.max()), per_request=costs)
    res["requests"] = rows
    OUT.write_text(json.dumps(res, indent=0, default=str))
    print(json.dumps({k: v for k, v in res.items() if k not in ("requests", "quote")}, indent=1, default=str))
    if quote:
        print(json.dumps({k: v for k, v in res["quote"].items() if k != "per_request"}, indent=1))


if __name__ == "__main__":
    main()
