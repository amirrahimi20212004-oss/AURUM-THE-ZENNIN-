import sys, json
sys.path.insert(0, "/home/user/AURUM-THE-ZENNIN-/research/joint")
import pandas as pd, integrity as I, jdata as J, windows as W
out = J.outrights(I.load(I.FILES["m1"]))
day = J.trading_day(out.ts); et = out.ts.dt.tz_convert(J.ET); m = et.dt.hour*60+et.dt.minute
rth = (m>=570)&(m<960)
syms = sorted(out.symbol.unique(), key=J.contract_expiry)
efs = sorted({J.contract_expiry(s) for s in syms if pd.Timestamp("2010-06-07")<=J.contract_expiry(s)<=pd.Timestamp("2016-12-30")})
rows=[]
for d in efs:
    g = out[(day==d)&rth]
    cnt = g.groupby("symbol").size().to_dict()
    exp_c = [s for s in syms if J.contract_expiry(s)==d][0]
    nxt = [s for s in syms if J.contract_expiry(s)>d][0]
    last_old = et[(day==d)&(out.symbol==exp_c)].max()
    rows.append(dict(day=str(d.date()), expiring=exp_c, next=nxt, rth_bars_by_contract=cnt,
                     other_contracts_with_rth=[s for s in cnt if s not in (exp_c,nxt)],
                     last_expiring_bar_et=str(last_old) if pd.notna(last_old) else None,
                     roll_window=bool(W.roll_mask(pd.DatetimeIndex([d]))[0])))
dec = out[day==pd.Timestamp("2014-12-31")]
json.dump(dict(expiry_fridays=rows, d20141231_bars_any_contract=int(len(dec)),
               d20141231_neighbours={str(x.date()):int((day==x).sum()) for x in pd.to_datetime(["2014-12-30","2015-01-02"])}),
          open("/home/user/AURUM-THE-ZENNIN-/research/joint/expiry_friday_verification.json","w"), indent=1)
for r in rows: print(r["day"], r["expiring"], r["next"], r["rth_bars_by_contract"], r["last_expiring_bar_et"], r["roll_window"])
print("2014-12-31 bars:", len(dec))
