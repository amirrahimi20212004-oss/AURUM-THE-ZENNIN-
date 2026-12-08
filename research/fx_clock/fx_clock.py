"""FX-CLOCK-1: backtest of three clock-and-calendar FX trades, per PREREGISTRATION.md.

Usage: python3 -I fx_clock.py <data_dir> <out_dir> <stage>
  stage = dev      -> as-written + variant selection on DEV only (HOLDOUT not computed)
  stage = holdout  -> confirmatory test of the selected variants + all secondary reporting
"""
from __future__ import annotations

import calendar
import json
import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy import stats

UTC = ZoneInfo("UTC")
TOKYO = ZoneInfo("Asia/Tokyo")
LONDON = ZoneInfo("Europe/London")
DEV_END = pd.Timestamp("2021-12-31 23:59:59")
HOLD_START = pd.Timestamp("2022-01-01")
SIZE = 629 * 2.26
LIMIT_PCT = 1000 * 2.26

# cost models: (spread+slippage in price units, commission USD per 100k base per round trip)
COSTS = {
    "C0": {"USDJPY": 0.001, "EURUSD": 0.00001},
    "C1": {"USDJPY": 0.006 + 0.002, "EURUSD": 0.00006 + 0.00002},
}
COMMISSION_RT = 7.0


@dataclass(frozen=True)
class Setup:
    name: str
    pair: str
    direction: int          # +1 long, -1 short
    tz: ZoneInfo
    entry: time
    exit: time
    days: str               # "settle", "settle_me", "weekday", "nonsettle"
    stop: float
    weight: float
    sd_bp: float
    lookback: int


def setups() -> dict[str, Setup]:
    t = lambda h, m: time(h, m)
    S = {}
    # T1 variants
    S["T1a"] = Setup("T1a", "USDJPY", +1, TOKYO, t(9, 30), t(9, 55), "settle", 0.005, 1.0, 8.28, 140)
    S["T1b"] = Setup("T1b", "USDJPY", +1, TOKYO, t(9, 0), t(9, 55), "settle", 0.005, 1.0, 8.28, 140)
    S["T1c"] = Setup("T1c", "USDJPY", +1, TOKYO, t(8, 55), t(9, 55), "settle", 0.005, 1.0, 8.28, 140)
    S["T1d"] = Setup("T1d", "USDJPY", +1, TOKYO, t(9, 30), t(9, 55), "settle_me", 0.005, 1.0, 8.28, 140)
    # T2 variants
    S["T2a"] = Setup("T2a", "USDJPY", -1, TOKYO, t(9, 55), t(10, 30), "settle", 0.005, 0.5, 9.89, 140)
    S["T2b"] = Setup("T2b", "USDJPY", -1, TOKYO, t(9, 55), t(11, 0), "settle", 0.005, 0.5, 9.89, 140)
    S["T2c"] = Setup("T2c", "USDJPY", -1, TOKYO, t(10, 0), t(10, 30), "settle", 0.005, 0.5, 9.89, 140)
    S["T2d"] = Setup("T2d", "USDJPY", -1, TOKYO, t(9, 55), t(10, 30), "settle_me", 0.005, 0.5, 9.89, 140)
    # T3 variants
    S["T3a"] = Setup("T3a", "EURUSD", -1, LONDON, t(9, 0), t(13, 0), "weekday", 0.01, 1.0, 21.98, 500)
    S["T3b"] = Setup("T3b", "EURUSD", -1, LONDON, t(8, 0), t(12, 0), "weekday", 0.01, 1.0, 21.98, 500)
    S["T3c"] = Setup("T3c", "EURUSD", -1, LONDON, t(8, 0), t(13, 0), "weekday", 0.01, 1.0, 21.98, 500)
    # calendar controls (secondary)
    S["T1a_non"] = Setup("T1a_non", "USDJPY", +1, TOKYO, t(9, 30), t(9, 55), "nonsettle", 0.005, 1.0, 8.28, 140)
    S["T2a_non"] = Setup("T2a_non", "USDJPY", -1, TOKYO, t(9, 55), t(10, 30), "nonsettle", 0.005, 0.5, 9.89, 140)
    return S


FAMILY = {"T1": ["T1a", "T1b", "T1c", "T1d"], "T2": ["T2a", "T2b", "T2c", "T2d"], "T3": ["T3a", "T3b", "T3c"]}


def _fri_back(d: date) -> date:
    wd = d.weekday()
    return d - timedelta(days=wd - 4) if wd >= 5 else d


def _last_weekday(y: int, m: int) -> date:
    return _fri_back(date(y, m, calendar.monthrange(y, m)[1]))


def settlement_days(y0: int, y1: int, month_end: bool) -> set[date]:
    out = set()
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            last = calendar.monthrange(y, m)[1]
            for d in (5, 10, 15, 20, 25, 30):
                if month_end and d == 30:
                    out.add(_last_weekday(y, m))
                    continue
                if d <= last:
                    out.add(_fri_back(date(y, m, d)))
    return out


def load(data_dir: Path, pair: str) -> pd.DataFrame:
    df = pd.read_csv(data_dir / f"{pair.lower()}_5m.csv", parse_dates=["ts"])
    return df.set_index("ts").sort_index()


def build_signals(df: pd.DataFrame, s: Setup, cost: str) -> pd.DataFrame:
    """One row per valid signal: entry/exit times and prices, paper (no-stop) and actual (stopped) net returns."""
    idx = df.index
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    pos = {ts: i for i, ts in enumerate(idx)}
    y0, y1 = idx[0].year, idx[-1].year
    settle = settlement_days(y0, y1, month_end=False)
    settle_me = settlement_days(y0, y1, month_end=True)
    days = pd.date_range(idx[0].normalize(), idx[-1].normalize(), freq="D")
    rows = []
    cpx = COSTS[cost][s.pair]
    for dts in days:
        d = dts.date()
        if d.weekday() >= 5:
            continue
        if s.days == "settle" and d not in settle:
            continue
        if s.days == "settle_me" and d not in settle_me:
            continue
        if s.days == "nonsettle" and (d in settle or d in settle_me):
            continue
        ent = datetime.combine(d, s.entry, s.tz).astimezone(UTC).replace(tzinfo=None)
        ext = datetime.combine(d, s.exit, s.tz).astimezone(UTC).replace(tzinfo=None)
        ent, ext = pd.Timestamp(ent), pd.Timestamp(ext)
        i = pos.get(ent)
        if i is None or i < 12:
            continue
        if idx[i - 12] != ent - pd.Timedelta(minutes=60):  # all 12 bars of the preceding hour present
            continue
        j = int(idx.searchsorted(ext))
        if j >= len(idx) or idx[j] - ext > pd.Timedelta(minutes=30):
            continue
        entry, exitp = o[i], o[j]
        comm_bp = (COMMISSION_RT / 1e5) * 1e4 if s.pair == "USDJPY" else (COMMISSION_RT / (1e5 * entry)) * 1e4
        cost_bp = cpx / entry * 1e4 + comm_bp
        paper = s.direction * (exitp - entry) / entry * 1e4 - cost_bp
        ref = c[i - 1]
        stop_px = ref * (1 - s.stop) if s.direction > 0 else ref * (1 + s.stop)
        actual_exit, stopped = exitp, False
        for k in range(i, j):
            hit = l[k] <= stop_px if s.direction > 0 else h[k] >= stop_px
            if hit:
                gap_through = (o[k] <= stop_px) if s.direction > 0 else (o[k] >= stop_px)
                actual_exit, stopped = (o[k] if gap_through else stop_px), True
                break
        actual = s.direction * (actual_exit - entry) / entry * 1e4 - cost_bp
        rows.append(dict(day=dts, entry_ts=ent, exit_ts=idx[j], entry=entry, exit=exitp, paper_bp=paper,
                         actual_bp=actual, stopped=stopped, gross_bp=paper + cost_bp, cost_bp=cost_bp))
    return pd.DataFrame(rows)


def tstat(x: np.ndarray) -> dict:
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return dict(n=n, mean=float("nan"), sd=float("nan"), t=float("nan"), p_one=float("nan"))
    m, sd = x.mean(), x.std(ddof=1)
    t = m / (sd / np.sqrt(n))
    return dict(n=n, mean=round(float(m), 4), sd=round(float(sd), 4), t=round(float(t), 3),
                p_one=float(stats.t.sf(t, n - 1)))


def split(sig: pd.DataFrame, period: str) -> pd.DataFrame:
    if period == "DEV":
        return sig[sig.day <= DEV_END]
    if period == "HOLDOUT":
        return sig[sig.day >= HOLD_START]
    return sig


def simulate(sigs: dict[str, pd.DataFrame], chosen: dict[str, str], start: pd.Timestamp, end: pd.Timestamp) -> dict:
    """Full strategy: filter (paper ledger over all prior signals, incl. before `start`), stops, sizing, compounding."""
    events = []
    for fam, name in chosen.items():
        S = setups()[name]
        sig = sigs[name].reset_index(drop=True)
        paper = sig.paper_bp.to_numpy()
        for k, r in sig.iterrows():
            prior = paper[max(0, k - S.lookback):k]
            active = (k < S.lookback) or (prior.sum() > 0)
            if start <= r.day <= end:
                events.append((r.entry_ts, fam, active, r.actual_bp, S))
    events.sort(key=lambda e: e[0])
    eq, peak, mdd, n_tr, curve = 1.0, 1.0, 0.0, 0, []
    for ts, fam, active, ret_bp, S in events:
        if not active:
            continue
        size_pct = min(S.weight * SIZE * 10 / S.sd_bp, LIMIT_PCT)  # trades never overlap; limit applied per order
        eq *= max(1 + size_pct / 100 * ret_bp / 1e4, 0.0)
        n_tr += 1
        peak = max(peak, eq)
        mdd = max(mdd, 1 - eq / peak if peak > 0 else 1.0)
        curve.append((ts, eq))
    yrs = max((end - start).days / 365.25, 1e-9)
    cagr = eq ** (1 / yrs) - 1 if eq > 0 else -1.0
    by_year = {}
    if curve:
        cv = pd.Series([e for _, e in curve], index=pd.DatetimeIndex([t for t, _ in curve]))
        prev = 1.0
        for y, grp in cv.groupby(cv.index.year):
            by_year[int(y)] = round(float(grp.iloc[-1] / prev - 1), 4)
            prev = grp.iloc[-1]
    return dict(final_multiple=round(eq, 4), cagr=round(cagr, 4), max_drawdown=round(mdd, 4), trades=n_tr,
                by_year=by_year)


def main() -> None:
    data_dir, out_dir, stage = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = {p: load(data_dir, p) for p in ("USDJPY", "EURUSD")}
    S = setups()
    sigs = {c: {n: build_signals(frames[s.pair], s, c) for n, s in S.items()} for c in ("C0", "C1")}
    res: dict = {"stage": stage}

    # DEV: as-written per setup and variant selection (C1)
    dev = {c: {n: tstat(split(sigs[c][n], "DEV").paper_bp) for n in S} for c in ("C0", "C1")}
    res["dev_primary"] = dev
    chosen = {}
    for fam, names in FAMILY.items():
        cand = [(dev["C1"][n]["t"], n) for n in names if dev["C1"][n]["mean"] > 0]
        chosen[fam] = max(cand)[1] if cand else None
    res["selected_on_dev"] = chosen
    res["dev_strategy_as_written"] = {
        c: simulate(sigs[c], {"T1": "T1a", "T2": "T2a", "T3": "T3a"},
                    pd.Timestamp("2016-12-08"), DEV_END) for c in ("C0", "C1")}
    res["dev_stop_rate"] = {n: round(float(split(sigs["C1"][n], "DEV").stopped.mean()), 4) for n in ("T1a", "T2a", "T3a")}
    res["dev_gross_bp"] = {n: tstat(split(sigs["C1"][n], "DEV").gross_bp) for n in S}

    if stage == "holdout":
        conf = {}
        for fam, n in chosen.items():
            if n is None:
                conf[fam] = dict(selected=None, verdict="no candidate (no positive DEV variant)")
                continue
            r = tstat(split(sigs["C1"][n], "HOLDOUT").paper_bp)
            r["selected"] = n
            r["alpha"] = 0.05 / 3
            r["verdict"] = "SUPPORTED" if (r["p_one"] < 0.05 / 3 and r["mean"] > 0) else "NOT SUPPORTED"
            conf[fam] = r
        res["holdout_confirmatory"] = conf
        res["holdout_all_variants_secondary"] = {
            c: {n: tstat(split(sigs[c][n], "HOLDOUT").paper_bp) for n in S} for c in ("C0", "C1")}
        res["full_period_secondary"] = {c: {n: tstat(sigs[c][n].paper_bp) for n in S} for c in ("C0", "C1")}
        res["holdout_strategy_as_written"] = {
            c: simulate(sigs[c], {"T1": "T1a", "T2": "T2a", "T3": "T3a"}, HOLD_START,
                        pd.Timestamp("2026-12-07 23:59")) for c in ("C0", "C1")}
        res["full_strategy_as_written"] = {
            c: simulate(sigs[c], {"T1": "T1a", "T2": "T2a", "T3": "T3a"}, pd.Timestamp("2016-12-08"),
                        pd.Timestamp("2026-12-07 23:59")) for c in ("C0", "C1")}
        # settlement-day effect (Welch) for T1a / T2a, FULL, C1, gross
        eff = {}
        for a, b in (("T1a", "T1a_non"), ("T2a", "T2a_non")):
            x, y = sigs["C1"][a].gross_bp, sigs["C1"][b].gross_bp
            w = stats.ttest_ind(x, y, equal_var=False)
            eff[a] = dict(settle_mean=round(float(x.mean()), 3), non_mean=round(float(y.mean()), 3),
                          diff=round(float(x.mean() - y.mean()), 3), welch_t=round(float(w.statistic), 3),
                          p_two=float(w.pvalue))
            for per in ("DEV", "HOLDOUT"):
                xs, ys = split(sigs["C1"][a], per).gross_bp, split(sigs["C1"][b], per).gross_bp
                ww = stats.ttest_ind(xs, ys, equal_var=False)
                eff[a][per] = dict(settle_mean=round(float(xs.mean()), 3), non_mean=round(float(ys.mean()), 3),
                                   welch_t=round(float(ww.statistic), 3), p_two=float(ww.pvalue))
        res["settlement_effect_secondary"] = eff

    for c in ("C0", "C1"):
        for n in ("T1a", "T2a", "T3a"):
            df = sigs[c][n] if stage == "holdout" else split(sigs[c][n], "DEV")
            df.to_csv(out_dir / f"signals_{stage}_{c}_{n}.csv", index=False)
    (out_dir / f"results_{stage}.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
