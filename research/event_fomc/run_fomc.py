"""H-FOMC-IND single historical run. NOT EXECUTED: refuses without APPROVAL_FOMC_RUN.json from the owner, a matching
FREEZE_RECORD_FOMC.json, and an absent results file (write-once). Uses only the held 2010-2016 NQ.FUT minute file.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "research/joint"))
import fomc_events as FE  # noqa: E402
import fomc_test as T  # noqa: E402
import jdata as J  # noqa: E402

OUT = HERE / "fomc_results.json"
CAL = ROOT / "research/market_intelligence/mr2/calendar_2010_2016.json"


def gates():
    if not (HERE / "APPROVAL_FOMC_RUN.json").exists():
        sys.exit("REFUSED: no APPROVAL_FOMC_RUN.json (execution not approved)")
    frz = json.loads((HERE / "FREEZE_RECORD_FOMC.json").read_text())
    for rel, h in frz["files"].items():
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h:
            sys.exit(f"REFUSED: {rel} differs from the freeze record")
    if OUT.exists():
        sys.exit("REFUSED: fomc_results.json exists (write-once)")
    want = frz["data_file_fetch_log_entry"][0]["sha256"] if isinstance(frz["data_file_fetch_log_entry"], list) else None
    if want and hashlib.sha256(FE.DATA_1M.read_bytes()).hexdigest() != want:
        sys.exit("REFUSED: minute-data file differs from the purchase record")


def minutes():
    import databento as db
    df = db.DBNStore.from_file(str(FE.DATA_1M)).to_df(map_symbols=True).reset_index()
    df = J.outrights(df.rename(columns={"ts_event": "ts"})[["ts", "symbol", "close", "volume"]])
    assert df.ts.max() < pd.Timestamp("2017-01-01", tz="UTC")
    df["et"] = df.ts.dt.tz_convert(FE.ET)
    df["tday"] = J.trading_day(df.ts)
    return df


def integrity(df, E, R) -> dict:
    c = df.close.values
    chk = dict(prices_positive=bool((c > 0).all()), prices_on_tick=bool(np.allclose(np.round(c * 4), c * 4)),
               events_included=int(len(E)), event_prices_found=int(R.usable.sum()))
    ts = E[["entry_ts", "exit_ts"]].apply(lambda c: pd.to_datetime(c, utc=True)).sort_values("entry_ts")
    chk["no_window_overlap"] = bool((ts.entry_ts.values[1:] > ts.exit_ts.values[:-1]).all())
    rel = pd.to_datetime(E.statement_date + " " + E.time_used).dt.tz_localize(FE.ET)
    chk["exit_before_release"] = bool((pd.to_datetime(E.exit_ts, utc=True) < rel.dt.tz_convert("UTC")).all())
    chk["contract_expires_after_statement"] = bool((pd.to_datetime(E.contract_expiry) > pd.to_datetime(E.statement_date)).all())
    chk["ok"] = all(v for k, v in chk.items() if isinstance(v, bool))
    return chk


def control_windows(df, excluded_days: set, hhmm="13:45", kind=None, days=None):
    """Same-rule windows on non-event days (hhmm prev trading day -> hhmm day), net base bp, chronological."""
    tdays = pd.DatetimeIndex(sorted(df.tday.unique()))
    dvol = df.groupby(["tday", "symbol"]).volume.sum()
    closes = df.set_index(["symbol", "et"]).close.sort_index()
    out = []
    use = days if days is not None else [d for d in tdays[2:] if d not in excluded_days]
    for d in use:
        prior = tdays[tdays < d]
        if len(prior) < 2:
            continue
        entry_day, sel_day = prior[-1], prior[-2]
        cand = dvol.loc[sel_day]
        cand = cand[[J.contract_expiry(s) > d for s in cand.index]]
        if cand.empty:
            continue
        sym = cand.idxmax()
        x = pd.Timestamp(f"{d.date()} {hhmm}").tz_localize(FE.ET)
        e = pd.Timestamp(f"{entry_day.date()} {hhmm}").tz_localize(FE.ET)
        try:
            s = closes.loc[sym]
        except KeyError:
            continue
        pe, px = T.price_at(s, e), T.price_at(s, x)
        if pe and px:
            out.append(1e4 * np.log(px / pe) - 1e4 * T.COST_PTS["base"] / pe)
    return np.array(out)


def main():
    gates()
    E = pd.DataFrame(json.loads((HERE / "fomc_events.json").read_text()))
    E = E[E.status == "INCLUDED"].reset_index(drop=True)
    df = minutes()
    closes = df.set_index(["symbol", "et"]).close.sort_index()
    R = T.event_returns(closes, E)
    chk = integrity(df, E, R)
    if not chk["ok"]:
        OUT.write_text(json.dumps(dict(integrity=chk, verdict="INVALID", note="integrity failure; no inference"), indent=1))
        sys.exit("STOPPED: integrity failure")
    sd = pd.to_datetime(E.statement_date)
    ed = pd.to_datetime(E.entry_day)
    excl = set(sd) | set(ed) | {d + pd.Timedelta(days=1) for d in sd}
    control = control_windows(df, excl)
    cal = json.loads(CAL.read_text())["catalysts"]
    rel_days = sorted({pd.Timestamp(c["date"]) for c in cal if c["kind"] in ("NFP", "CPI")} - excl)
    placebo = control_windows(df, set(), hhmm="08:15", days=[d for d in rel_days if pd.Timestamp("2010-06-09") <= d <= pd.Timestamp("2016-12-30")])
    U = R[R.usable]
    E10 = pd.DataFrame(json.loads((HERE / "fomc_events_v1.0.json").read_text()))
    R10 = T.event_returns(closes, E10[E10.status == "INCLUDED"].reset_index(drop=True))
    sens = dict(note="pre-specified, descriptive only; cannot change the verdict",
                excluding_nine_v10_unverified=T.describe(U[~U.statement_date.isin(T.NINE_V10_UNVERIFIED)].net_base_bp),
                v10_conservative_windows=T.describe(R10[R10.usable].net_base_bp),
                official_page_times_only=T.describe(U[U.statement_date.isin(set(E[E.time_evidence == "OFFICIAL_PAGE"].statement_date))].net_base_bp))
    res = dict(integrity=chk, **T.analyse(R, control, placebo), sensitivity=sens, per_event=R.to_dict("records"))
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(res["primary"]["verdict"])


if __name__ == "__main__":
    main()
