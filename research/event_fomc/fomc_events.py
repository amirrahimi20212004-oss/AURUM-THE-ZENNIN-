"""H-FOMC-IND event and data audit: STRUCTURAL ONLY (no price is ever loaded).

For every scheduled FOMC statement 2010-06-07 .. 2016-12-30 (federalreserve.gov historical pages, cached in
research/market_intelligence/mr2/calendar_raw/) this builds:
  * the official statement time from the documented release policy, VERIFIED against a volume surge in the selected
    contract's minute volume at the candidate release minutes (volume only, never prices);
  * the entry day (previous trading day) and the entry / exit / intraday-open timestamps of the frozen window;
  * the contract selected by the frozen rule, its expiry, the roll-week flag;
  * bar availability (and volume) at each required timestamp, and an explicit status / reason for every meeting.
Prices (open/high/low/close) are dropped on load: this script cannot compute a return.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research/joint"))
import jdata as J  # noqa: E402

RAW = ROOT / "research/market_intelligence/mr2/calendar_raw"
DATA_1M = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst")
ET = "America/New_York"
START, END = pd.Timestamp("2010-06-07"), pd.Timestamp("2016-12-30")
PRE_MIN = 15                   # window ends 15 minutes before the official release (AP-H08a: 13:45 for 14:00)
STALE_MIN = 5                  # a price stamp may use the last bar within 5 minutes before the timestamp
ROLL_DAYS = 10                 # roll-week flag: statement within 10 calendar days of the front's expiry
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}


# ---------------------------------------------------------------- official schedule
def meetings(year: int) -> list[dict]:
    """Scheduled meetings with statement day and press-conference flag, parsed from the cached Fed pages."""
    h = (RAW / f"fomchistorical{year}.htm").read_text(encoding="utf-8", errors="replace")
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", h, flags=re.S)))
    pat = re.compile(rf"([A-Z][a-z]+)(?:/([A-Z][a-z]+))? (\d{{1,2}})(?:-(?:([A-Z][a-z]+) )?(\d{{1,2}}))? Meeting - {year}")
    hits = list(pat.finditer(txt))
    out = []
    for i, m in enumerate(hits):
        m1, m_slash, d1, m2, d2 = m.groups()
        month = MONTHS[m2 or m_slash or m1]
        day = int(d2 or d1)
        block = txt[m.end(): hits[i + 1].start() if i + 1 < len(hits) else len(txt)]
        block = block.split("Conference Call - ")[0]
        out.append(dict(statement_date=pd.Timestamp(year, month, day), heading=m.group(0),
                        press_conference="Press Conference" in block))
    return out


OFFICIAL_PC = json.loads((HERE / "official_pc_times.json").read_text()) if (HERE / "official_pc_times.json").exists() else {}
CHANGE_2013 = pd.Timestamp("2013-03-13")      # fed_release_time_sources/monetary20130313a.htm


def official_time(d: pd.Timestamp, press: bool) -> tuple[str, str]:
    """v1.1 (Amendment 1): official statement release time and its evidence class.
    * press-conference meetings: the time printed on the Fed press-conference page (cached in fed_release_time_sources);
    * other meetings before the 2013-03-13 change: 14:15 ET (monetary20110324a: press-conference statements 'one hour and
      forty-five minutes earlier than for other FOMC meetings'; the standing schedule until monetary20130313a);
    * other meetings after the change: 14:00 ET (monetary20130313a)."""
    k = str(d.date())
    if press and k in OFFICIAL_PC:
        return OFFICIAL_PC[k]["time"], "OFFICIAL_PAGE"
    if press:
        raise SystemExit(f"press-conference meeting {k} without an official page time")
    if d < CHANGE_2013:
        return "14:15", ("OFFICIAL_RULE_2011" if d.year == 2011 else "OFFICIAL_SCHEDULE_PRE_2013_CHANGE")
    return "14:00", "OFFICIAL_RULE_2013"


def policy_time(d: pd.Timestamp, press: bool) -> str:
    """Documented FOMC statement release times (to be verified by volume):
    through 2012: 14:15 ET, except press-conference meetings (from April 2011) at 12:30 ET; from 2013: 14:00 ET."""
    if d.year >= 2013:
        return "14:00"
    return "12:30" if press else "14:15"


# ---------------------------------------------------------------- data (volume only)
def load_volume() -> pd.DataFrame:
    import databento as db
    df = db.DBNStore.from_file(str(DATA_1M)).to_df(map_symbols=True).reset_index()
    df = df.rename(columns={"ts_event": "ts"})[["ts", "symbol", "volume"]]       # prices dropped here
    df = J.outrights(df)
    df["et"] = df.ts.dt.tz_convert(ET)
    df["tday"] = J.trading_day(df.ts)
    return df


def build(vol: pd.DataFrame) -> pd.DataFrame:
    tdays = pd.DatetimeIndex(sorted(vol.tday.unique()))
    dvol = vol.groupby(["tday", "symbol"]).volume.sum()
    by_sym_min = vol.set_index(["symbol", "et"]).volume.sort_index()
    rows = []
    allm = [m for y in range(2010, 2017) for m in meetings(y)]
    for m in allm:
        d, press = m["statement_date"], m["press_conference"]
        r = dict(statement_date=str(d.date()), heading=m["heading"], press_conference=press)
        if not (START <= d <= END):
            rows.append(dict(r, status="OUT_OF_DATA_WINDOW", reason="before 2010-06-07 data start" if d < START else "after window"))
            continue
        t_pol = policy_time(d, press)
        prior = tdays[tdays < d]
        if d not in tdays or len(prior) < 2:
            rows.append(dict(r, policy_time=t_pol, status="EXCLUDED", reason="statement day or prior days absent from data"))
            continue
        entry_day, sel_day = prior[-1], prior[-2]
        # frozen contract rule: largest total volume on the trading day BEFORE the entry day, among outrights
        # expiring strictly after the statement date (same contract for entry and exit; no roll inside the window)
        cand = dvol.loc[sel_day]
        cand = cand[[J.contract_expiry(s) > d for s in cand.index]]
        sym = cand.idxmax()
        exp = J.contract_expiry(sym)
        front_exp = min(J.contract_expiry(s) for s in dvol.loc[entry_day].index if J.contract_expiry(s) >= entry_day)
        # release-time verification by volume surge (selected contract; volume only)
        def surge(hhmm):
            t = pd.Timestamp(f"{d.date()} {hhmm}").tz_localize(ET)
            try:
                s = by_sym_min.loc[sym]
            except KeyError:
                return np.nan
            post = s[(s.index >= t) & (s.index < t + pd.Timedelta(minutes=3))].sum()
            base = s[(s.index >= t - pd.Timedelta(minutes=35)) & (s.index < t - pd.Timedelta(minutes=5))]
            return float(post / max(base.median() * 3, 1.0))
        sc = {c: surge(c) for c in ("12:30", "14:00", "14:15")}
        t_vol = max(sc, key=lambda k: -1 if not np.isfinite(sc[k]) else sc[k])
        verified = t_vol == t_pol and sc[t_vol] >= 3.0                 # v1.0 volume cross-check (kept, descriptive)
        t_use, evidence = official_time(d, press)                     # v1.1: official release time for every meeting
        exit_ts = pd.Timestamp(f"{d.date()} {t_use}").tz_localize(ET) - pd.Timedelta(minutes=PRE_MIN)
        entry_ts = pd.Timestamp(f"{entry_day.date()} {exit_ts.strftime('%H:%M')}").tz_localize(ET)
        open_ts = pd.Timestamp(f"{d.date()} 09:31").tz_localize(ET)  # intraday variant: close of the 09:30 bar
        def stamp(ts):
            """Bar availability for the price at ts = close of the last bar of `sym` starting in [ts-STALE_MIN-1, ts-1]."""
            s = by_sym_min.loc[sym]
            w = s[(s.index >= ts - pd.Timedelta(minutes=STALE_MIN + 1)) & (s.index <= ts - pd.Timedelta(minutes=1))]
            if w.empty:
                return dict(ok=False, bar_start=None, staleness_min=None, volume=0)
            last = w.index.max()
            return dict(ok=True, bar_start=str(last), staleness_min=int((ts - pd.Timedelta(minutes=1) - last) / pd.Timedelta(minutes=1)),
                        volume=int(w.loc[last]))
        e, x, o = stamp(entry_ts), stamp(exit_ts), stamp(open_ts)
        share = float(cand[sym] / dvol.loc[sel_day].sum())
        status, reason = "INCLUDED", ""
        if not (e["ok"] and x["ok"]):
            status, reason = "EXCLUDED", "no traded bar within 5 minutes before entry or exit"
        rows.append(dict(r, policy_time=t_pol, volume_surge=sc, volume_detected_time=t_vol, time_verified=bool(verified),
                         time_used=t_use, time_evidence=evidence, minutes_exit_to_release=PRE_MIN, entry_day=str(entry_day.date()), selection_day=str(sel_day.date()),
                         contract=sym, contract_expiry=str(exp.date()), selected_volume_share=round(share, 4),
                         days_statement_to_front_expiry=int((front_exp - d).days), roll_week=bool(0 <= (front_exp - d).days <= ROLL_DAYS),
                         entry_ts=str(entry_ts), exit_ts=str(exit_ts), intraday_open_ts=str(open_ts),
                         entry_bar=e, exit_bar=x, open_bar=o, intraday_variant_ok=bool(o["ok"] and x["ok"]),
                         status=status, reason=reason))
    return pd.DataFrame(rows)


def main():
    out = HERE / "fomc_events.json"
    if out.exists():
        raise SystemExit("REFUSED: fomc_events.json exists (write-once)")
    E = build(load_volume())
    out.write_text(E.to_json(orient="records", indent=1, date_format="iso"))
    inc = E[E.status == "INCLUDED"]
    print(E.status.value_counts().to_dict(), "| included", len(inc), "| time verified", int(inc.time_verified.sum()),
          "| roll-week", int(inc.roll_week.sum()), "| intraday ok", int(inc.intraday_variant_ok.sum()))


if __name__ == "__main__":
    main()
