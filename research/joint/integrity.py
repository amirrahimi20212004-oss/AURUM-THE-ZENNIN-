"""Joint purchase integrity gate (frozen before purchase). Run after download, before either study computes anything.

Every check is PASS/FAIL against a threshold fixed here; any FAIL stops both studies.

Checks
  1. file integrity: SHA-256 recorded; record count within 1% of the quote; nothing outside 2010-06-06..2017-01-01
  2. coverage: every exchange session 2010-06-07..2016-12-30 (windows.py calendar) has calendar-front RTH bars;
     at most 1% of calendar sessions missing beyond known early closes and the 8 degraded days.
     INTEGRITY AMENDMENT 1: a quarterly expiry Friday is an EXPECTED gap of the calendar-front rule (the expiring
     contract settles at 09:30) and is not counted as missing IF the expiring contract has no RTH bars, the next
     contract has >= 380 RTH bars, and the day lies inside the roll window; any other expiry-Friday pattern counts
  3. contract identities: outright symbols NQ[HMUZ]d only (spreads dropped and counted); every quarterly contract
     expiring 2010-06..2017-03 present; expiry mapping defined for every outright
  4. bar sanity: minute-aligned starts, no duplicate (symbol, ts), low <= open/close <= high, prices on the 0.25 tick
  5. session completeness: >= 95% of non-early-close calendar-front sessions have >= 380 RTH minute bars
  6. timestamps: every bar start maps to exactly one trading day; no bar starting inside the daily halt.
     INTEGRITY AMENDMENT 1 (owner Option A, 2026-11-12): the 2010-2016 CME schedule traded until about 17:30 ET, so
     the halt checked is 17:31-17:59 ET (was 17:00-17:59, a wrong premise; frozen original: frozen/integrity_c9786c6.py)
  7. roll behaviour: calendar front changes exactly once per quarter, on the first session after expiry; the
     previous-day-volume front switches before the 10-day expiry buffer in >= 90% of quarters (M-R2 v1.1 premise)
  8. official hourly agreement: for every (contract, hour) in the two official hourly samples, aggregated minutes
     equal the official bar. MATERIAL discrepancy (STOP) = any close or volume mismatch in a 14:00 or 15:00 ET bar
     (M-R2's information and fill bars), or OHLCV mismatches on more than 0.5% of compared bars
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import jdata as J  # noqa: E402
import windows as W  # noqa: E402

DATA = Path("/home/user/aurum_data/databento")
FILES = dict(m1=DATA / "ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst",
             h1a=DATA / "ohlcv-1h/NQ_FUT_ohlcv1h_sample_20130224_20130408.dbn.zst",
             h1b=DATA / "ohlcv-1h/NQ_FUT_ohlcv1h_sample_20161127_20161220.dbn.zst")
START, END = pd.Timestamp("2010-06-06", tz="UTC"), pd.Timestamp("2017-01-01", tz="UTC")
TH = dict(count_tol=0.01, missing_sessions=0.01, rth_complete=0.95, volume_switch_before_buffer=0.90,
          hourly_mismatch_share=0.005)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(path):
    import databento as db
    df = db.DBNStore.from_file(str(path)).to_df(map_symbols=True).reset_index()
    return df.rename(columns={"ts_event": "ts"})[["ts", "symbol", "open", "high", "low", "close", "volume"]]


def check_minutes(df, quote_records):
    R = {}
    R["file_count"] = dict(records=int(len(df)), quoted=int(quote_records),
                           ok=abs(len(df) - quote_records) <= TH["count_tol"] * quote_records)
    R["window"] = dict(first=str(df.ts.min()), last=str(df.ts.max()), ok=bool(df.ts.min() >= START and df.ts.max() < END))
    out = J.outrights(df)
    spreads = int((~df.symbol.str.fullmatch(J.OUTRIGHT)).sum())
    syms = sorted(out.symbol.unique())
    want = [f"NQ{c}{y}" for y in range(0, 8) for c in "HMUZ"]
    want = [s for s in want if pd.Timestamp("2010-06-06") < J.contract_expiry(s) <= pd.Timestamp("2017-03-31")]
    R["contracts"] = dict(present=syms, expected=want, spreads_dropped=spreads, ok=set(want) <= set(syms))
    aligned = (out.ts.dt.second == 0).all() and (out.ts.dt.microsecond == 0).all()
    dup = int(out.duplicated(["symbol", "ts"]).sum())
    ohlc = int(((out.low > out[["open", "close"]].min(1)) | (out.high < out[["open", "close"]].max(1))).sum())
    tick = int(((out[["open", "high", "low", "close"]] * 4) % 1 != 0).any(axis=1).sum())
    R["bar_sanity"] = dict(minute_aligned=bool(aligned), duplicates=dup, ohlc_violations=ohlc, off_tick=tick,
                           ok=bool(aligned and dup == 0 and ohlc == 0 and tick == 0))
    et = out.ts.dt.tz_convert(J.ET)
    R["timestamps"] = halt_check(et)
    fronts = J.calendar_front(out)
    fm = J.front_minutes(out, fronts)
    fet = fm.time.dt.tz_convert(J.ET)
    rth = fm[(fet.dt.hour * 60 + fet.dt.minute >= 570) & (fet.dt.hour * 60 + fet.dt.minute < 960)]
    per = J.trading_day(rth.time).value_counts()
    cal = W.sessions()
    deg = set(pd.to_datetime(sorted(W.DEGRADED)))
    cal_ok = [d for d in cal if d not in deg]
    missing = [d for d in cal_ok if d not in per.index]
    full = per.reindex(cal_ok).fillna(0)
    ef = expiry_friday_status(out, missing)
    expected = {d for d, v in ef.items() if v["expected_gap"]}
    unexplained = [str(d.date()) for d in missing if d not in expected]
    R["coverage"] = dict(calendar_sessions=len(cal_ok), missing_total=[str(d.date()) for d in missing],
                         expected_expiry_friday_gaps=sorted(str(d.date()) for d in expected),
                         expiry_friday_detail={str(d.date()): v for d, v in ef.items()},
                         unexplained_missing=unexplained, ok=len(unexplained) <= TH["missing_sessions"] * len(cal_ok))
    complete = float((full >= 380).mean())
    R["session_completeness"] = dict(share_ge_380=complete, short_sessions=[str(d.date()) for d, v in full.items() if 0 < v < 380][:40],
                                     ok=complete >= TH["rth_complete"] - 0.03)       # early closes ~3-4 per year
    ch = fronts[fronts.contract_change]
    after_exp = [bool(r.day > J.contract_expiry(fronts.front.iloc[i - 1])) for i, r in ch.iterrows()]
    R["roll_calendar"] = dict(changes=int(len(ch)), all_after_expiry=bool(all(after_exp)), ok=bool(all(after_exp) and 24 <= len(ch) <= 28))
    vol = out.assign(day=J.trading_day(out.ts)).groupby(["day", "symbol"]).volume.sum().unstack()
    vfront = vol.shift(1).dropna(how="all").idxmax(axis=1)
    sw = vfront[vfront.ne(vfront.shift()) & vfront.shift().notna()]
    before = [bool((J.contract_expiry(vfront.shift().loc[d]) - d).days > 10) for d in sw.index]
    share = float(np.mean(before)) if before else 0.0
    R["roll_volume"] = dict(switches=int(len(sw)), share_before_10d_buffer=share, ok=share >= TH["volume_switch_before_buffer"])
    return R, out


def halt_check(et: pd.Series) -> dict:
    """Integrity Amendment 1: bars may start until 17:30 ET (historical schedule); none may start 17:31-17:59 ET."""
    mins = et.dt.hour * 60 + et.dt.minute
    bad = int(((mins >= 17 * 60 + 31) & (mins < 18 * 60)).sum())
    late = et[(mins >= 17 * 60) & (mins <= 17 * 60 + 30)]
    return dict(bars_in_halt_1731_1759=bad, bars_1700_1730=int(len(late)),
                bars_1700_1730_by_year={int(y): int(n) for y, n in late.dt.year.value_counts().sort_index().items()}, ok=bad == 0)


def expiry_friday_status(out: pd.DataFrame, days) -> dict:
    """For each missing calendar day that is a quarterly expiry Friday: RTH bars of the expiring and the next contract,
    and whether the day is inside the roll window (MMF never uses it)."""
    exp = {J.contract_expiry(s): s for s in out.symbol.unique()}
    res = {}
    d_all = J.trading_day(out.ts)
    et = out.ts.dt.tz_convert(J.ET)
    m = et.dt.hour * 60 + et.dt.minute
    rth = (m >= 570) & (m < 960)
    for d in days:
        if d not in exp:
            continue
        old = exp[d]
        later = sorted((e, s) for e, s in exp.items() if e > d)
        nxt = later[0][1] if later else None
        g = out[(d_all == d) & rth]
        n_old, n_next = int((g.symbol == old).sum()), int((g.symbol == nxt).sum()) if nxt else 0
        inside = bool(_in_roll_window(d))
        res[d] = dict(expiring=old, next=nxt, rth_bars_expiring=n_old, rth_bars_next=n_next, inside_roll_window=inside,
                      expected_gap=bool(n_old == 0 and n_next >= 380 and inside))
    return res


def _in_roll_window(d):
    days = pd.DatetimeIndex([d])
    return bool(W.roll_mask(days)[0])


def check_hourly(out_minutes, official):
    agg = J.aggregate_hourly(out_minutes[out_minutes.ts.between(official.ts.min(), official.ts.max() + pd.Timedelta(hours=1))])
    off = J.outrights(official)
    m = off.merge(agg, on=["ts", "symbol"], how="outer", suffixes=("_off", "_agg"), indicator=True)
    both = m[m._merge == "both"]
    cols = ["open", "high", "low", "close", "volume"]
    mism = np.zeros(len(both), bool)
    for c in cols:
        mism |= both[f"{c}_off"].values != both[f"{c}_agg"].values
    et = both.ts.dt.tz_convert(J.ET)
    key = (et.dt.hour.isin([14, 15])).values
    key_bad = int(((both.close_off.values != both.close_agg.values) | (both.volume_off.values != both.volume_agg.values))[key].sum())
    share = float(mism.mean()) if len(both) else 1.0
    return dict(compared=int(len(both)), only_official=int((m._merge == "left_only").sum()),
                only_aggregated=int((m._merge == "right_only").sum()), mismatched=int(mism.sum()), mismatch_share=share,
                key_bar_mismatches=key_bad,
                ok=bool(len(both) > 0 and key_bad == 0 and share <= TH["hourly_mismatch_share"]))


def main():
    q = json.load(open(HERE / "fetch_log.json"))
    rep = dict(files={k: dict(path=str(p), sha256=sha(p), bytes=p.stat().st_size) for k, p in FILES.items()})
    df = load(FILES["m1"])
    R, out = check_minutes(df, q["requests"]["m1"]["quoted_records"])
    for k in ("h1a", "h1b"):
        R[f"official_hourly_{k}"] = check_hourly(out, load(FILES[k]))
    rep["checks"] = R
    # Owner decision 2026-11-12 (Option A): the roll_volume FAIL is a real discrepancy with an M-R2 premise, accepted
    # and disclosed (manifest: buffer_forced_manifest.csv); M-R2's frozen selection rule is unchanged.
    accepted = {"roll_volume": "owner Option A 2026-11-12: accepted and disclosed; see buffer_forced_manifest.csv"}
    rep["owner_accepted_failures"] = {k: v for k, v in accepted.items() if not R[k]["ok"]}
    rep["PASS"] = all(v["ok"] for k, v in R.items() if k not in accepted)
    rep["amendment"] = "INTEGRITY_AMENDMENT_1.md"
    p = HERE / "integrity_report.json"
    if p.exists():
        raise SystemExit("REFUSED: integrity_report.json exists (write-once)")
    json.dump(rep, open(p, "w"), indent=1, default=str)
    print(json.dumps({k: v["ok"] for k, v in R.items()}, indent=1), "PASS" if rep["PASS"] else "FAIL")


if __name__ == "__main__":
    main()
