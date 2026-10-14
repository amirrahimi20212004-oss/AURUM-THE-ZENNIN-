"""LSE proxy screen under the frozen US100 proxy rules (see LSE_EXPERIMENT_DECLARATION.md).

E-LSE-1: NAS100/USD tick exports (price = bid, ask), observed bid/ask execution. Uses the frozen
         tick simulator in ../us100-cfd-proxy-screen/backtest_us100_proxy.py unchanged.
E-LSE-2: NQ.F 1-minute candles, bar-based conservative execution, ASSUMED costs. Signal logic is a
         line-for-line copy of the frozen simulator's signal block; only fills differ.

    python3 lse_screen.py l2 --candles ~/lse/nqf_1m.csv.gz
    python3 lse_screen.py l1 --raw-dir ~/lse/raw_L1 --jobs ~/lse/jobs_L1.json --nq-candles ~/lse/nqf_1m.csv.gz

Raw data is read from outside the repository and never copied into it. Needs numpy (and pyarrow for E-LSE-1).
Results are CFD/index/futures-proxy screens, not MNQ contract-level evidence.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import statistics
import sys
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "us100-cfd-proxy-screen"))
import backtest_us100_proxy as P  # noqa: E402
import build_us100_1m_bars as B  # noqa: E402

UTC = timezone.utc
TICK = 0.25
ASSUMED_SPREAD = 0.25
ROLL_JUMP = 0.003  # declared roll-artifact rule: |open - previous close| > 0.3% of price
SEED = 912
N_BOOT = 10_000
N_NULL = 1_000

# NYSE closures 2016-2020 (published NYSE calendars), added to the 2021-2026 list in the frozen code.
EXTRA_HOLIDAYS = {date.fromisoformat(x) for x in (
    "2016-01-01 2016-01-18 2016-02-15 2016-03-25 2016-05-30 2016-07-04 2016-09-05 2016-11-24 2016-12-26 "
    "2017-01-02 2017-01-16 2017-02-20 2017-04-14 2017-05-29 2017-07-04 2017-09-04 2017-11-23 2017-12-25 "
    "2018-01-01 2018-01-15 2018-02-19 2018-03-30 2018-05-28 2018-07-04 2018-09-03 2018-11-22 2018-12-05 2018-12-25 "
    "2019-01-01 2019-01-21 2019-02-18 2019-04-19 2019-05-27 2019-07-04 2019-09-02 2019-11-28 2019-12-25 "
    "2020-01-01 2020-01-20 2020-02-17 2020-04-10 2020-05-25 2020-07-03 2020-09-07 2020-11-26 2020-12-25").split()}
EXTRA_EARLY = {date.fromisoformat(x) for x in (
    "2016-11-25 2017-07-03 2017-11-24 2018-07-03 2018-11-23 2018-12-24 2019-07-03 2019-11-29 2019-12-24 "
    "2020-11-27 2020-12-24").split()}
P.NYSE_HOLIDAYS |= EXTRA_HOLIDAYS
P.NYSE_EARLY_CLOSES |= EXTRA_EARLY


@dataclass(frozen=True)
class BarCost:
    label: str
    fill: float  # points against the trade on each market fill (entry, stop, time exit)
    comm: float  # points per side


L2_COSTS = (
    BarCost("base", 0.125, 0.0),
    BarCost("W25", 0.1875, 0.0),
    BarCost("W50", 0.25, 0.0),
    BarCost("W25+slip", 0.4375, 0.0),
    BarCost("MNQ-retail", 0.375, 0.5),
)
L2_PERIODS = (("discovery", date(1900, 1, 1), date(2021, 12, 31)), ("validation", date(2022, 1, 1), date(2023, 12, 31)),
              ("holdout", date(2024, 1, 1), date(2026, 9, 30)))
L1_FIRST, L1_LAST = date(2026, 1, 2), date(2026, 9, 30)
L1_PERIODS = (("early", date(2026, 1, 1), date(2026, 5, 31)), ("late", date(2026, 6, 1), date(2026, 9, 30)))


def check_frozen() -> None:
    sha = B.protocol_sha()
    if sha != P.PROTOCOL_SHA256:
        raise SystemExit(f"STOPPED: the frozen proxy protocol changed (sha256 {sha})")


# ---------------------------------------------------------------------------
# time helpers (vectorised; exact because NY offsets change only on UTC hour boundaries)
# ---------------------------------------------------------------------------


def ny_day_minute(ms: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """NY local day number (days since 1970-01-01) and minute of day for UTC epoch ms."""
    hours = ms // 3_600_000
    uh, inv = np.unique(hours, return_inverse=True)
    off = np.array([int(datetime.fromtimestamp(int(h) * 3600, UTC).astimezone(B.NY).utcoffset().total_seconds()) * 1000
                    for h in uh], dtype=np.int64)
    local = ms + off[inv]
    return local // 86_400_000, (local // 60_000) % 1440


def day_of(n: int) -> date:
    return date(1970, 1, 1) + timedelta(days=int(n))


# ---------------------------------------------------------------------------
# E-LSE-2: NQ.F 1-minute bars
# ---------------------------------------------------------------------------


@dataclass
class BarSession:
    d: date
    week: str
    bars: List[B.Bar]
    bar_ms: List[int]
    eligible: bool
    reason: str
    rng: float
    day_type: float
    V: Optional[float] = None


def load_candles(path: Path) -> Dict[str, np.ndarray]:
    ts, o, h, lo, c, v = [], [], [], [], [], []
    with gzip.open(path, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["ts"]).replace(tzinfo=UTC)  # vendor sends no zone; clock check decides
            ts.append(int(t.timestamp() * 1000))
            o.append(float(r["open"]))
            h.append(float(r["high"]))
            lo.append(float(r["low"]))
            c.append(float(r["close"]))
            v.append(float(r["volume"]))
    g = lambda x: np.round(np.asarray(x) * 4) / 4  # noqa: E731 - remove vendor float noise (0.25 grid)
    # python floats downstream keep trade records and JSON free of numpy scalar types
    return {"ms": np.asarray(ts, dtype=np.int64), "o": g(o), "h": g(h), "l": g(lo), "c": g(c), "v": np.asarray(v)}


def audit_candles(k: Dict[str, np.ndarray]) -> Dict[str, Any]:
    ms = k["ms"]
    d = np.diff(ms)
    bad_ohlc = int(((k["l"] > np.minimum(k["o"], k["c"])) | (k["h"] < np.maximum(k["o"], k["c"])) | (k["l"] > k["h"])).sum())
    day, minute = ny_day_minute(ms)
    sessions: Dict[str, Dict[int, int]] = {}
    sel = (minute >= 7 * 60 + 30) & (minute < 11 * 60 + 30)
    for dn, m, v in zip(day[sel], minute[sel], k["v"][sel]):
        sessions.setdefault(str(dn), {})[int(m)] = int(v)
    r = {s: B.clock_ratio(sessions, s) for s in (P.RTH_OPEN - 60, P.RTH_OPEN, P.RTH_OPEN + 60)}
    at = r[P.RTH_OPEN]
    clock_ok = at is not None and at >= 1.3 and all(x is None or x < at for s, x in r.items() if s != P.RTH_OPEN)
    problems = []
    if (d < 0).any():
        problems.append(f"{int((d < 0).sum())} out-of-order bars")
    if (d == 0).any():
        problems.append(f"{int((d == 0).sum())} duplicate bar timestamps")
    if bad_ohlc:
        problems.append(f"{bad_ohlc} bars with inconsistent OHLC")
    if not clock_ok:
        problems.append(f"clock check failed: {r}")
    return {"bars": int(len(ms)), "first_utc": datetime.fromtimestamp(ms[0] / 1000, UTC).isoformat(),
            "last_utc": datetime.fromtimestamp(ms[-1] / 1000, UTC).isoformat(), "out_of_order": int((d < 0).sum()),
            "duplicate_ts": int((d == 0).sum()), "bad_ohlc": bad_ohlc, "zero_volume_bars": int((k["v"] <= 0).sum()),
            "clock_ratios": {f"{s // 60:02d}:{s % 60:02d}": (round(x, 2) if x else None) for s, x in r.items()},
            "problems": problems, "passed": not problems}


def build_bar_sessions(k: Dict[str, np.ndarray], first: date = date(1900, 1, 1), last: date = date(2026, 9, 30)) -> List[BarSession]:
    day, minute = ny_day_minute(k["ms"])
    keep = (minute >= P.RTH_OPEN) & (minute < P.RTH_END) & (((day + 3) % 7) < 5)
    idx = np.nonzero(keep)[0]
    out: List[BarSession] = []
    if not len(idx):
        return out
    cuts = np.nonzero(np.diff(day[idx]))[0] + 1
    for grp in np.split(idx, cuts):
        d = day_of(day[grp[0]])
        if not (first <= d <= last):
            continue
        o, h, lo, c = (k[x][grp].tolist() for x in ("o", "h", "l", "c"))
        bars = [B.Bar(int(minute[i]), o[j], h[j], lo[j], c[j], o[j], h[j], lo[j], c[j], int(k["v"][i]), j, j + 1)
                for j, i in enumerate(grp)]
        rng = max(b.bh for b in bars) - min(b.bl for b in bars)
        missing = P.RTH_MINUTES - len(bars)
        jumps = any(abs(b.bo - a.bc) > ROLL_JUMP * a.bc for a, b in zip(bars, bars[1:]))
        if d in P.NYSE_HOLIDAYS:
            ok, why = False, "nyse_holiday"
        elif d in P.NYSE_EARLY_CLOSES:
            ok, why = False, "nyse_early_close"
        elif bars[0].m != P.RTH_OPEN:
            ok, why = False, "no_0930_minute"
        elif missing > P.MAX_MISSING:
            ok, why = False, "rth_minutes_missing_gt_5"
        elif jumps:
            ok, why = False, "roll_artifact_jump_gt_0.3pct"
        else:
            ok, why = True, "eligible"
        day_type = abs(bars[-1].bc - bars[0].bo) / rng if rng > 0 else 0.0
        out.append(BarSession(d, P.week_of(d), bars, [int(k["ms"][i]) for i in grp], ok, why, rng, day_type))
    return out


def simulate_bars(sess: BarSession, cfg: P.Cfg, cost: BarCost) -> Tuple[List[P.Trade], P.Day]:
    """Frozen proxy signal logic on 1-minute bars; conservative bar exits (MNQ protocol 4.5); assumed costs."""
    assert sess.eligible and sess.V is not None
    V, bars = sess.V, sess.bars
    S = max(cfg.s * V, P.MIN_STOP)
    kV = cfg.k * V
    c, comm = cost.fill, cost.comm
    present = {b.m for b in bars}
    trades: List[P.Trade] = []
    pos: Optional[Dict[str, Any]] = None
    pending: Optional[Tuple[int, int]] = None
    armed, arm_i, cool_until = 0, -1, -1
    realized = adverse = 0.0
    entered = 0
    fp: Optional[float] = bars[0].bo if cfg.fp == "A" else None
    or_hi, or_lo = -math.inf, math.inf

    def utc(i: int) -> str:
        return datetime.fromtimestamp(sess.bar_ms[i] / 1000, UTC).isoformat()

    def close(i: int, ref: float, fill: float, reason: str, ambiguous: bool = False) -> None:
        nonlocal pos, realized, adverse, armed, cool_until
        d = pos["dir"]
        net = (fill - pos["fill"]) * d - 2 * comm
        gross = (ref - pos["ref"]) * d
        realized += net
        adverse = min(adverse, realized)
        adj = pos["gap"] or any(m not in present for m in range(max(P.RTH_OPEN, pos["sig_m"] - 5), bars[i].m + 1))
        e = pos["i"]
        trades.append(P.Trade(
            cfg.id, cost.label, sess.week, sess.d.isoformat(), "long" if d > 0 else "short",
            f"{pos['sig_m'] // 60:02d}:{pos['sig_m'] % 60:02d}", utc(e), utc(i), bars[e].m // 60,
            pos["ref"], pos["ref"], ASSUMED_SPREAD, round(pos["fill"], 6), ref, ref, round(fill, 6),
            round(pos["stop"], 6), round(pos["target"], 6), round(S, 6), round(V, 6), round(pos["fp"], 6), reason,
            ambiguous, pos["gap"], adj, round(gross, 6), round(gross - net, 6), round(net, 6), round(net / S, 6),
            round(min(pos["mae"], net), 6)))
        pos = None
        armed = 0
        cool_until = i + cfg.cooldown

    for i, b in enumerate(bars):
        # 1. entry at the open of the next existing bar
        if pending is not None and pos is None:
            d, sig_i = pending
            pending = None
            if b.m <= P.ENTRY_LAST:
                fill = b.bo + d * c
                pos = {"dir": d, "ref": b.bo, "fill": fill, "stop": fill - d * S, "target": fill + d * cfg.r * S,
                       "sig_m": bars[sig_i].m, "i": i, "fp": fp, "gap": False, "mae": -2 * c - 2 * comm}
                adverse = min(adverse, realized + pos["mae"])
                entered += 1
        elif pos is not None and b.m - bars[i - 1].m > 1:
            pos["gap"] = True
        # 2. exits: time exit at the 15:55 open, then stop-first inside the bar
        if pos is not None:
            d = pos["dir"]
            if b.m >= P.FLAT:
                close(i, b.bo, b.bo - d * c, "time_flat")
            else:
                stop_hit = b.bl <= pos["stop"] if d > 0 else b.bh >= pos["stop"]
                tgt_hit = b.bh >= pos["target"] + TICK if d > 0 else b.bl <= pos["target"] - TICK
                if stop_hit:
                    ref = min(b.bo, pos["stop"]) if d > 0 else max(b.bo, pos["stop"])
                else:
                    ref = b.bl if d > 0 else b.bh
                mark = (ref - d * c - pos["fill"]) * d - 2 * comm
                pos["mae"] = min(pos["mae"], mark)
                adverse = min(adverse, realized + mark)
                if stop_hit:
                    close(i, ref, ref - d * c, "stop", ambiguous=tgt_hit)
                elif tgt_hit:
                    close(i, pos["target"], pos["target"], "target")
        # 3. fair price (identical to the frozen simulator)
        if b.m <= P.OR_LAST:
            or_hi, or_lo = max(or_hi, b.bh), min(or_lo, b.bl)
        if cfg.fp == "B" and fp is None and b.m >= P.OR_LAST:
            fp = (or_hi + or_lo) / 2
        # 4. signal logic at the bar close (identical to the frozen simulator)
        if pos is not None or pending is not None or fp is None:
            continue
        if not (P.SIGNAL_FIRST <= b.m <= P.SIGNAL_LAST) or i <= cool_until:
            continue
        if entered >= cfg.M or realized <= -3 * S:
            continue
        cl = b.bc
        if armed == 0:
            if cl >= fp + kV:
                armed, arm_i = 1, i
            elif cl <= fp - kV:
                armed, arm_i = -1, i
            continue
        if (armed > 0 and cl <= fp) or (armed < 0 and cl >= fp):
            armed = 0
            continue
        if i <= arm_i or i < cfg.n:
            continue
        prev = bars[i - cfg.n:i]
        lo_n, hi_n = min(x.bl for x in prev), max(x.bh for x in prev)
        if armed > 0 and fp < cl < lo_n:
            pending = (-1, i)
        elif armed < 0 and hi_n < cl < fp:
            pending = (1, i)
    if pos is not None:
        last = bars[-1]
        close(len(bars) - 1, last.bc, last.bc - pos["dir"] * c, "session_end_no_1555_bar", ambiguous=True)
    return trades, P.Day(cfg.id, cost.label, sess.d.isoformat(), sess.week, len(trades), round(realized, 6),
                         round(adverse, 6), round(V, 6), round(S, 6))


def run_bar_sessions(sessions: Sequence[BarSession], costs: Sequence[BarCost] = L2_COSTS,
                     configs: Sequence[P.Cfg] = P.CONFIGS) -> P.Results:
    res = P.Results()
    vt = P.VTracker()
    for s in sessions:
        if s.week not in res.weeks_seen:
            res.weeks_seen.append(s.week)
        s.V = vt.v_for(s)
        status = s.reason if not s.eligible else ("no_prior_eligible_session_in_week" if s.V is None else "traded")
        res.sessions.append({"date": s.d.isoformat(), "week": s.week, "bars": len(s.bars), "status": status,
                             "V": s.V, "day_type": round(s.day_type, 4)})
        if status == "traded":
            for cfg in configs:
                for cost in costs:
                    t, d = simulate_bars(s, cfg, cost)
                    res.trades += t
                    res.days.append(d)
        vt.add(s)
    return res


# ---------------------------------------------------------------------------
# E-LSE-1: NAS100/USD tick exports
# ---------------------------------------------------------------------------


def load_l1(raw_dir: Path, jobs_path: Path, dedupe_exact: bool = False) -> Dict[str, Any]:
    """Verify each export against its job metadata, run protocol 2.2-2.6 vectorised, keep RTH ticks only."""
    import pyarrow.parquet as pq  # type: ignore

    jobs = json.loads(Path(jobs_path).read_text())
    order = sorted((v["start"], k) for k, v in jobs.items() if (Path(raw_dir) / f"{k}.parquet").exists())
    stats = {"files": [], "rows": 0, "out_of_order": 0, "invalid": 0, "ask_below_bid": 0, "bid_equals_ask": 0,
             "exact_duplicates": 0, "overlap_rows_dropped": 0, "invalid_in_rth": 0, "invalid_outside_rth_dropped": 0}
    gaps: List[Tuple[int, int]] = []
    keep = {"us": [], "bid": [], "ask": [], "vol": []}
    last_us: Optional[int] = None
    for _, tag in order:
        p = Path(raw_dir) / f"{tag}.parquet"
        b = p.read_bytes()
        sha_ok = hashlib.sha256(b).hexdigest() == jobs[tag]["sha256"]
        tb = pq.read_table(p)
        rows_ok = tb.num_rows == jobs[tag]["rows"]
        stats["files"].append({"tag": tag, "rows": tb.num_rows, "sha256_ok": sha_ok, "rows_ok": rows_ok,
                               "truncated_at_cap": tb.num_rows >= 2_500_000})
        if not (sha_ok and rows_ok):
            raise SystemExit(f"STOPPED: {tag} does not match its export metadata")
        us = tb.column("ts").cast("int64").to_numpy()
        bid = tb.column("price").to_numpy().astype(float)
        ask = tb.column("ask").to_numpy(zero_copy_only=False).astype(float)
        vol = tb.column("volume").to_numpy().astype(float)
        if last_us is not None:  # windows overlap only at the truncated L1b tail
            m = us > last_us
            stats["overlap_rows_dropped"] += int((~m).sum())
            us, bid, ask, vol = us[m], bid[m], ask[m], vol[m]
            if len(us) and us[0] - last_us > 60_000_000:
                gaps.append((last_us // 1000, int(us[0]) // 1000))
        stats["rows"] += len(us)
        d = np.diff(us)
        stats["out_of_order"] += int((d < 0).sum())
        bad = ~np.isfinite(bid) | ~np.isfinite(ask) | (bid <= 0) | (ask <= 0)
        stats["invalid"] += int(bad.sum())
        stats["ask_below_bid"] += int((ask < bid).sum())
        stats["bid_equals_ask"] += int((ask == bid).sum())
        o = np.lexsort((vol, ask, bid, us))
        su, sb, sa, sv = us[o], bid[o], ask[o], vol[o]
        dup = (su[1:] == su[:-1]) & (sb[1:] == sb[:-1]) & (sa[1:] == sa[:-1]) & (sv[1:] == sv[:-1])
        stats["exact_duplicates"] += int(dup.sum())
        if dedupe_exact and dup.any():  # E-LSE-1b (amendment A2): keep one copy of each exact duplicate
            m = np.ones(len(us), dtype=bool)
            m[o[1:][dup]] = False
            us, bid, ask, vol = us[m], bid[m], ask[m], vol[m]
            d = np.diff(us)
        ms = us // 1000
        day, minute = ny_day_minute(ms)
        rth = (minute >= P.RTH_OPEN) & (minute < P.RTH_END) & (((day + 3) % 7) < 5)
        if dedupe_exact:  # E-LSE-1b (amendment A3): invalid quotes outside RTH are dropped, inside RTH still stop
            bad = ~np.isfinite(bid) | ~np.isfinite(ask) | (bid <= 0) | (ask <= 0)
            stats["invalid_in_rth"] += int((bad & rth).sum())
            drop = bad & ~rth
            stats["invalid_outside_rth_dropped"] += int(drop.sum())
            if drop.any():
                k_ = ~drop
                us, bid, ask, vol, rth = us[k_], bid[k_], ask[k_], vol[k_], rth[k_]
                d = np.diff(us)
        for g in np.nonzero(d > 60_000_000)[0]:
            gaps.append((int(us[g]) // 1000, int(us[g + 1]) // 1000))
        for k_, arr in (("us", us), ("bid", bid), ("ask", ask), ("vol", vol)):
            keep[k_].append(arr[rth])
        if len(us):
            last_us = int(us[-1])
    out = {k: np.concatenate(v) if v else np.array([]) for k, v in keep.items()}
    problems = [f"{stats[k]:,} {lbl}" for k, lbl in (("out_of_order", "out-of-order rows"), ("invalid", "invalid quotes"),
                                                     ("ask_below_bid", "rows with ask < bid"),
                                                     ("exact_duplicates", "exact duplicate rows")) if stats[k]
                and not (dedupe_exact and k in ("exact_duplicates", "invalid"))]
    if dedupe_exact and stats["invalid_in_rth"]:
        problems.append(f"{stats['invalid_in_rth']:,} invalid quotes inside RTH")
    stats["exact_duplicates_removed"] = stats["exact_duplicates"] if dedupe_exact else 0
    stats.update(gaps_over_60s=len(gaps), problems=problems, passed=not problems)
    return {"stats": stats, "gaps": gaps, "rth": out}


def l1_sessions(rth: Dict[str, np.ndarray]) -> List[P.Session]:
    ms = rth["us"] // 1000
    day, minute = ny_day_minute(ms)
    out = []
    cuts = np.nonzero(np.diff(day))[0] + 1
    for grp in np.split(np.arange(len(ms)), cuts):
        if not len(grp):
            continue
        d = day_of(day[grp[0]])
        s = P.make_session(d, ms[grp].tolist(), rth["bid"][grp].tolist(), rth["ask"][grp].tolist(), minute[grp].tolist())
        vol = rth["vol"][grp]
        spreads = np.unique(np.round(rth["ask"][grp] - rth["bid"][grp], 6))
        if s.eligible and ((vol > 0).mean() < 0.99 or len(spreads) <= 1):  # amendment A1
            s.eligible, s.reason = False, "non_quote_data"
        out.append(s)
    return out


def minute_closes(ms: np.ndarray, px: np.ndarray) -> Dict[int, float]:
    """Last price in each UTC minute."""
    mk = ms // 60_000
    last = np.r_[np.nonzero(np.diff(mk))[0], len(mk) - 1]
    return dict(zip(mk[last].tolist(), px[last].tolist()))


def clock_xcorr(l1_ms: np.ndarray, l1_bid: np.ndarray, nq: Dict[str, np.ndarray], months: Sequence[str]) -> Dict[str, Any]:
    """Peak lag (minutes) of the 1-min return cross-correlation NAS100/USD bid vs NQ.F close, per month, RTH only."""
    a = minute_closes(l1_ms, l1_bid)
    bmap = dict(zip((nq["ms"] // 60_000).tolist(), nq["c"].tolist()))
    out = {}
    for mon in months:
        keys = sorted(k for k in a if datetime.fromtimestamp(k * 60, UTC).strftime("%Y-%m") == mon)
        best = {}
        for lag in range(-3, 4):
            x, y = [], []
            for k in keys:
                if k - 1 in a and k + lag in bmap and k + lag - 1 in bmap:
                    x.append(a[k] - a[k - 1])
                    y.append(bmap[k + lag] - bmap[k + lag - 1])
            best[lag] = float(np.corrcoef(x, y)[0, 1]) if len(x) > 30 else float("nan")
        peak = max(best, key=lambda k: -1 if math.isnan(best[k]) else best[k])
        out[mon] = {"peak_lag_min": peak, "corr_at_peak": round(best[peak], 3), "corr_lag0": round(best[0], 3)}
    return out


# ---------------------------------------------------------------------------
# robustness (ROBUSTNESS_REPORT.md, declared before results)
# ---------------------------------------------------------------------------


def stationary_bootstrap_p(x: Sequence[float], mean_block: int = 5, n: int = N_BOOT, seed: int = SEED) -> Optional[float]:
    """P(resampled mean daily net <= 0) under a stationary block bootstrap."""
    x = np.asarray(x, dtype=float)
    T = len(x)
    if T < 2:
        return None
    rng = np.random.default_rng(seed)
    idx = np.empty((n, T), dtype=np.int64)
    idx[:, 0] = rng.integers(0, T, n)
    new = rng.random((n, T)) < 1 / mean_block
    starts = rng.integers(0, T, (n, T))
    for t in range(1, T):
        idx[:, t] = np.where(new[:, t], starts[:, t], (idx[:, t - 1] + 1) % T)
    return float((x[idx].mean(axis=1) <= 0).mean())


def holm(pvals: Dict[str, Optional[float]]) -> Dict[str, Optional[float]]:
    items = sorted((p, k) for k, p in pvals.items() if p is not None)
    m, out, run = len(items), {}, 0.0
    for i, (p, k) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return {k: out.get(k) for k in pvals}


def bar_trade(s: BarSession, i: int, d: int, S: float, r: float, c: float, comm: float = 0.0) -> Tuple[float, int]:
    """One trade entered at bar i's open with the E-LSE-2 exit rules. Returns (net, exit bar index)."""
    bars = s.bars
    fill = bars[i].bo + d * c
    stop, tgt = fill - d * S, fill + d * r * S
    for j in range(i, len(bars)):
        b = bars[j]
        if b.m >= P.FLAT:
            return (b.bo - d * c - fill) * d - 2 * comm, j
        if (b.bl <= stop) if d > 0 else (b.bh >= stop):
            ref = min(b.bo, stop) if d > 0 else max(b.bo, stop)
            return (ref - d * c - fill) * d - 2 * comm, j
        if (b.bh >= tgt + TICK) if d > 0 else (b.bl <= tgt - TICK):
            return (tgt - fill) * d - 2 * comm, j
    return (bars[-1].bc - d * c - fill) * d - 2 * comm, len(bars) - 1


def tick_trade(s: P.Session, arr: Dict[str, np.ndarray], j: int, d: int, S: float, r: float) -> Tuple[float, int]:
    """One trade entered at tick j with the E-LSE-1 (frozen, base-cost) exit rules. Returns (net, exit tick)."""
    bid, ask, flat = arr["bid"], arr["ask"], arr["flat"]
    fill = ask[j] if d > 0 else bid[j]
    stop, tgt = fill - d * S, fill + d * r * S
    end = flat if flat > j else len(bid) - 1
    q = bid[j + 1:end + 1] if d > 0 else ask[j + 1:end + 1]
    hit = (q <= stop) | (q >= tgt) if d > 0 else (q >= stop) | (q <= tgt)
    if hit.any():
        k = int(np.argmax(hit))
        qk = q[k]
        stopped = (qk <= stop) if d > 0 else (qk >= stop)
        return ((qk if stopped else tgt) - fill) * d, j + 1 + k
    if end >= j + 1:
        return (q[-1] - fill) * d, end
    return 0.0, j


def null_random_timing(kind: str, sessions: Sequence[Any], trades_per_day: Dict[str, int], cfg: P.Cfg,
                       arrays: Optional[Dict[str, Dict[str, np.ndarray]]] = None, c: float = 0.0, n: int = N_NULL,
                       seed: int = SEED) -> np.ndarray:
    """N1: same entries per session as the tested config, uniformly random entry minute (09:46-15:30), random direction."""
    rng = np.random.default_rng(seed)
    tot = np.zeros(n)
    plan = [(s, trades_per_day.get(s.d.isoformat(), 0)) for s in sessions if s.eligible and s.V is not None]
    for run in range(n):
        acc = 0.0
        for s, k in plan:
            if k == 0:
                continue
            S = max(cfg.s * s.V, P.MIN_STOP)
            cand = [i for i, b in enumerate(s.bars) if P.SIGNAL_FIRST < b.m <= P.ENTRY_LAST]
            picks = sorted(rng.choice(len(cand), size=min(k, len(cand)), replace=False))
            last_exit = -1
            for p_ in picks:
                i = cand[p_]
                d = 1 if rng.random() < 0.5 else -1
                if kind == "bars":
                    if i <= last_exit:
                        continue
                    net, last_exit = bar_trade(s, i, d, S, cfg.r, c)
                else:
                    j = s.bars[i].i0
                    if j <= last_exit:
                        continue
                    net, last_exit = tick_trade(s, arrays[s.d.isoformat()], j, d, S, cfg.r)
                acc += net
        tot[run] = acc
    return tot


def reversed_direction(kind: str, sess_by_date: Dict[str, Any], trades: Sequence[P.Trade], cfg: P.Cfg,
                       arrays: Optional[Dict[str, Dict[str, np.ndarray]]] = None, c: float = 0.0) -> float:
    """N2: each actual trade re-entered at the same moment in the opposite direction (path limits ignored)."""
    tot = 0.0
    for t in trades:
        s = sess_by_date[t.session_date]
        d = -1 if t.direction == "long" else 1
        if kind == "bars":
            i = next(i for i, ms in enumerate(s.bar_ms) if datetime.fromtimestamp(ms / 1000, UTC).isoformat() == t.entry_time_utc)
            tot += bar_trade(s, i, d, t.S, cfg.r, c)[0]
        else:
            arr = arrays[t.session_date]
            target = int(datetime.fromisoformat(t.entry_time_utc).timestamp() * 1000)
            j = int(np.searchsorted(arr["ms"], target))
            tot += tick_trade(s, arr, j, d, t.S, cfg.r)[0]
    return tot


# ---------------------------------------------------------------------------
# reporting
# ---------------------------------------------------------------------------


def per_config_status(res: P.Results, cost_labels: Sequence[str]) -> Dict[str, Any]:
    """Protocol section 7 applied to each configuration (criterion 3 is a property of the set)."""
    base = {c.id: sum(t.net for t in res.trades if t.variant == c.id and t.cost == "base") for c in P.CONFIGS}
    out = {}
    for c in P.CONFIGS:
        tr = [t for t in res.trades if t.variant == c.id and t.cost == "base"]
        w25 = sum(t.net for t in res.trades if t.variant == c.id and t.cost == "W25")
        v, checks = P.decide(tr, base, w25)
        out[c.id] = {"verdict": v, "checks": [{"criterion": a, "met": b, "value": x} for a, b, x in checks]}
    return out


def table(rows: List[List[Any]], head: List[str]) -> List[str]:
    f = lambda x: P._f(x) if isinstance(x, float) else str(x)  # noqa: E731
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(f(x) for x in r) + " |" for r in rows]


def period_of(d: str, periods) -> str:
    dd = date.fromisoformat(d)
    return next((name for name, a, b in periods if a <= dd <= b), "outside")


def robustness(kind: str, res: P.Results, sessions: Sequence[Any], periods, cost_labels: Sequence[str],
               arrays: Optional[Dict[str, Dict[str, np.ndarray]]] = None, base_fill: float = 0.0,
               extra_cost_runs: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    sess_by_date = {s.d.isoformat(): s for s in sessions}
    out: Dict[str, Any] = {"per_config": {}}
    pv = {}
    for c in P.CONFIGS:
        days = sorted((d for d in res.days if d.variant == c.id and d.cost == "base"), key=lambda d: d.session_date)
        pv[c.id] = stationary_bootstrap_p([d.net for d in days])
    adj = holm(pv)
    status = per_config_status(res, cost_labels)
    for c in P.CONFIGS:
        tr = sorted((t for t in res.trades if t.variant == c.id and t.cost == "base"), key=lambda t: t.entry_time_utc)
        days = sorted((d for d in res.days if d.variant == c.id and d.cost == "base"), key=lambda d: d.session_date)
        net = sum(t.net for t in tr)
        by_period = {p: round(sum(t.net for t in tr if period_of(t.session_date, periods) == p), 4) for p, _, _ in periods}
        by_year: Dict[str, float] = {}
        for t in tr:
            by_year[t.session_date[:4]] = by_year.get(t.session_date[:4], 0.0) + t.net
        top5t = sum(sorted((t.net for t in tr), reverse=True)[:5])
        top5d = sum(sorted((d.net for d in days), reverse=True)[:5])
        half = len(days) // 2
        r = {
            "status_section7": status[c.id]["verdict"], "checks": status[c.id]["checks"],
            "trades": len(tr), "net_base": round(net, 4), "expectancy": round(net / len(tr), 4) if tr else None,
            "by_period": by_period, "by_year": {k: round(v, 4) for k, v in sorted(by_year.items())},
            "net_without_top5_trades": round(net - top5t, 4), "net_without_top5_days": round(net - top5d, 4),
            "first_half_days_net": round(sum(d.net for d in days[:half]), 4),
            "second_half_days_net": round(sum(d.net for d in days[half:]), 4),
            "bootstrap_p_mean_le_0": pv[c.id], "holm_adjusted_p": adj[c.id],
        }
        downgrades = []
        if r["status_section7"] == P.CANDIDATE:
            hold = by_period.get("holdout", by_period.get("late"))
            if hold is not None and hold <= 0:
                downgrades.append("holdout/late net <= 0 at base")
            if r["net_without_top5_trades"] <= 0 or r["net_without_top5_days"] <= 0:
                downgrades.append("net <= 0 without the best 5 trades or days")
            if pv[c.id] is None or pv[c.id] >= 0.10:
                downgrades.append("bootstrap P(mean daily net <= 0) >= 10%")
            if adj[c.id] is None or adj[c.id] >= 0.10:
                downgrades.append("Holm-adjusted p >= 0.10")
            yrs = list(by_year.values())
            if yrs and sum(v < 0 for v in yrs) * 2 > len(yrs):
                downgrades.append("more than half of years negative")
            tpd: Dict[str, int] = {}
            for t in tr:
                tpd[t.session_date] = tpd.get(t.session_date, 0) + 1
            null = null_random_timing(kind, sessions, tpd, c, arrays, base_fill)
            r["null_random_timing"] = {"mean": round(float(null.mean()), 4), "p95": round(float(np.percentile(null, 95)), 4),
                                       "share_null_ge_actual": float((null >= net).mean())}
            if net <= np.percentile(null, 95):
                downgrades.append("not above the 95th percentile of random-timing nulls")
            r["reversed_direction_net"] = round(reversed_direction(kind, sess_by_date, tr, c, arrays, base_fill), 4)
            if extra_cost_runs and extra_cost_runs.get(c.id, 1.0) <= 0:
                downgrades.append("net <= 0 at 1.25x the base spread")
        r["downgrades"] = downgrades
        r["final"] = (P.INCONCLUSIVE if downgrades else r["status_section7"])
        out["per_config"][c.id] = r
    # P0 nulls are always reported, whatever its section-7 status
    p0 = out["per_config"]["P0"]
    if "null_random_timing" not in p0:
        tr = [t for t in res.trades if t.variant == "P0" and t.cost == "base"]
        tpd: Dict[str, int] = {}
        for t in tr:
            tpd[t.session_date] = tpd.get(t.session_date, 0) + 1
        null = null_random_timing(kind, sessions, tpd, P.CONFIGS[0], arrays, base_fill)
        p0["null_random_timing"] = {"mean": round(float(null.mean()), 4), "p95": round(float(np.percentile(null, 95)), 4),
                                    "share_null_ge_actual": float((null >= p0["net_base"]).mean())}
        p0["reversed_direction_net"] = round(reversed_direction(kind, sess_by_date, tr, P.CONFIGS[0], arrays, base_fill), 4)
    return out


def regimes(res: P.Results, sessions: Sequence[Any]) -> Dict[str, Any]:
    """P0 base by V tercile and by trend/range day (|close-open|/range >= 0.5, measured after the session)."""
    info = {s.d.isoformat(): s for s in sessions if s.eligible and s.V is not None}
    vs = sorted(s.V for s in info.values())
    if not vs:
        return {}
    q1, q2 = vs[(len(vs) - 1) // 3], vs[2 * (len(vs) - 1) // 3]
    out: Dict[str, Dict[str, float]] = {"V_tercile": {}, "day_type": {}}
    for t in res.trades:
        if t.variant != "P0" or t.cost != "base":
            continue
        s = info[t.session_date]
        vk = "low" if s.V <= q1 else ("mid" if s.V <= q2 else "high")
        dt_ = getattr(s, "day_type", None)
        if dt_ is None:
            rng = s.rng
            dt_ = abs(s.bars[-1].bc - s.bars[0].bo) / rng if rng > 0 else 0.0
        dk = "trend (>=0.5)" if dt_ >= 0.5 else "range (<0.5)"
        for grp, k in (("V_tercile", vk), ("day_type", dk)):
            g = out[grp].setdefault(k, {"trades": 0, "net": 0.0})
            g["trades"] += 1
            g["net"] = round(g["net"] + t.net, 4)
    return out


def write_logs(res: P.Results, out_dir: Path, prefix: str, cost_order: Sequence[str]) -> None:
    order = {c: i for i, c in enumerate(cost_order)}
    trades = sorted(res.trades, key=lambda t: (t.variant, order[t.cost], t.entry_time_utc))
    fields = list(P.Trade.__dataclass_fields__)
    with gzip.open(out_dir / f"{prefix}_trade_log.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(asdict(t) for t in trades)
    with open(out_dir / f"{prefix}_trade_log_P0_base.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(asdict(t) for t in trades if t.variant == "P0" and t.cost == "base")
    rows = []
    for c in P.CONFIGS:
        for k in cost_order:
            cum = peak = 0.0
            for d in sorted((d for d in res.days if d.variant == c.id and d.cost == k), key=lambda x: x.session_date):
                cum += d.net
                peak = max(peak, cum)
                rows.append({**asdict(d), "cumulative": round(cum, 6), "drawdown": round(cum - peak, 6)})
    with gzip.open(out_dir / f"{prefix}_daily_pnl.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(P.Day.__dataclass_fields__) + ["cumulative", "drawdown"])
        w.writeheader()
        w.writerows(rows)


def summary_tables(res: P.Results, cost_order: Sequence[str]) -> Dict[str, Any]:
    out = {}
    for c in P.CONFIGS:
        for k in cost_order:
            tr = [t for t in res.trades if t.variant == c.id and t.cost == k]
            dy = [d for d in res.days if d.variant == c.id and d.cost == k]
            s = P.summarise(tr, dy)
            s["expectancy"] = (s["net"] / s["trades"]) if s["trades"] else None
            s["ambiguous"] = sum(t.ambiguous for t in tr)
            out[f"{c.id}|{k}"] = s
    return out


def filter_dates(res: P.Results, first: date, last: date) -> P.Results:
    ok = lambda d: first <= date.fromisoformat(d) <= last  # noqa: E731
    return P.Results([t for t in res.trades if ok(t.session_date)], [d for d in res.days if ok(d.session_date)],
                     [s for s in res.sessions if ok(s["date"])], res.weeks_seen, res.gaps)


def jdump(path: Path, obj: Any) -> None:
    def default(o: Any) -> Any:
        if isinstance(o, float) and (math.isinf(o) or math.isnan(o)):
            return str(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        return str(o)

    def clean(o: Any) -> Any:
        if isinstance(o, np.bool_):
            return bool(o)
        if isinstance(o, (np.integer, np.floating)):
            o = o.item()
        if isinstance(o, float) and (math.isinf(o) or math.isnan(o)):
            return str(o)
        if isinstance(o, dict):
            return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        return o

    path.write_text(json.dumps(clean(obj), indent=1, default=default), encoding="utf-8")


# ---------------------------------------------------------------------------
# drivers
# ---------------------------------------------------------------------------


def run_l2(candles: Path, out_dir: Path) -> Dict[str, Any]:
    check_frozen()
    k = load_candles(candles)
    audit = audit_candles(k)
    result: Dict[str, Any] = {"experiment": "E-LSE-2", "instrument": "NQ.F (CME Nasdaq-100 futures, continuous, vendor roll)",
                              "audit": audit, "costs": "ASSUMED (not observed)"}
    if not audit["passed"]:
        jdump(out_dir / "e_lse2_results.json", result)
        raise SystemExit(f"STOPPED: E-LSE-2 audit failed: {audit['problems']}")
    sessions = build_bar_sessions(k)
    res = run_bar_sessions(sessions)
    labels = [c.label for c in L2_COSTS]
    status_counts: Dict[str, int] = {}
    for s in res.sessions:
        status_counts[s["status"]] = status_counts.get(s["status"], 0) + 1
    # break-even scan for P0 (per-fill cost)
    be = {}
    for f in (0.0, 0.0625, 0.125, 0.15625, 0.25, 0.5, 1.0, 2.0):
        be[f] = round(sum(sum(t.net for t in simulate_bars(s, P.CONFIGS[0], BarCost("scan", f, 0.0))[0])
                          for s in sessions if s.eligible and s.V is not None), 4)
    extra = {c.id: sum(sum(t.net for t in simulate_bars(s, c, BarCost("1.25x", 0.15625, 0.0))[0])
                       for s in sessions if s.eligible and s.V is not None) for c in P.CONFIGS}
    rob = robustness("bars", res, sessions, L2_PERIODS, labels, base_fill=0.125, extra_cost_runs=extra)
    result.update(sessions=status_counts, first_session=res.sessions[0]["date"], last_session=res.sessions[-1]["date"],
                  summary=summary_tables(res, labels), section7_P0=dict(zip(("verdict", "checks"), P.decide(
                      [t for t in res.trades if t.variant == "P0" and t.cost == "base"],
                      {c.id: sum(t.net for t in res.trades if t.variant == c.id and t.cost == "base") for c in P.CONFIGS},
                      sum(t.net for t in res.trades if t.variant == "P0" and t.cost == "W25")))),
                  concentration_P0=P.concentration([t for t in res.trades if t.variant == "P0" and t.cost == "base"]),
                  breakeven_scan_P0=be, robustness=rob, regimes_P0=regimes(res, sessions),
                  by_hour_P0={}, by_direction_P0={})
    p0 = [t for t in res.trades if t.variant == "P0" and t.cost == "base"]
    for key, fn in (("by_hour_P0", lambda t: f"{t.entry_ny_hour:02d}"), ("by_direction_P0", lambda t: t.direction)):
        g: Dict[str, Dict[str, float]] = {}
        for t in p0:
            x = g.setdefault(fn(t), {"trades": 0, "net": 0.0})
            x["trades"] += 1
            x["net"] = round(x["net"] + t.net, 4)
        result[key] = g
    result["concentration_P0"].pop("weekly_net", None)
    write_logs(res, out_dir, "e_lse2", labels)
    jdump(out_dir / "e_lse2_results.json", result)
    return result


def run_l1(raw_dir: Path, jobs: Path, nq_candles: Path, out_dir: Path, dedupe_exact: bool = False) -> Dict[str, Any]:
    check_frozen()
    data = load_l1(raw_dir, jobs, dedupe_exact)
    exp, prefix = ("E-LSE-1b", "e_lse1b") if dedupe_exact else ("E-LSE-1", "e_lse1")
    result: Dict[str, Any] = {"experiment": exp, "instrument": "NAS100/USD (vendor CFD-style index quote)",
                              "label": ("PROVISIONAL (hard stops relaxed: 2.5 exact duplicates removed; 2.3 invalid quotes outside RTH dropped)"
                                        if dedupe_exact else "as declared"),
                              "audit": data["stats"], "costs": "OBSERVED vendor bid/ask (not FTMO)"}
    if not data["stats"]["passed"]:
        jdump(out_dir / f"{prefix}_results.json", result)
        raise SystemExit(f"STOPPED: E-LSE-1 integrity failed: {data['stats']['problems']}")
    sessions = l1_sessions(data["rth"])
    nq = load_candles(nq_candles)
    nq_audit = audit_candles(nq)
    quote = [s for s in sessions if s.eligible]
    months = sorted({s.d.strftime("%Y-%m") for s in quote if L1_FIRST <= s.d <= L1_LAST})
    qms = np.concatenate([np.asarray(s.ms) for s in quote]) if quote else np.array([], dtype=np.int64)
    qbid = np.concatenate([np.asarray(s.bid) for s in quote]) if quote else np.array([])
    xc = clock_xcorr(qms, qbid, nq, months)
    clock_ok = nq_audit["passed"] and all(v["peak_lag_min"] == 0 for v in xc.values())
    result.update(clock={"nq_volume_check": nq_audit["clock_ratios"], "nq_audit_passed": nq_audit["passed"],
                         "xcorr_by_month": xc, "passed": clock_ok})
    if not clock_ok:
        jdump(out_dir / f"{prefix}_results.json", result)
        raise SystemExit("STOPPED: E-LSE-1 clock check failed")
    res_all = P.run_sessions(iter(sessions), data["gaps"])
    res = filter_dates(res_all, L1_FIRST, L1_LAST)
    labels = [c.label for c in P.COSTS]
    arrays = {}
    for s in sessions:
        if s.eligible and s.V is not None:
            mins = np.asarray(s.minute)
            fl = np.nonzero(mins >= P.FLAT)[0]
            arrays[s.d.isoformat()] = {"ms": np.asarray(s.ms), "bid": np.asarray(s.bid), "ask": np.asarray(s.ask),
                                       "flat": int(fl[0]) if len(fl) else len(mins) - 1}
    tested = [s for s in sessions if L1_FIRST <= s.d <= L1_LAST]
    extra = {}
    for c in P.CONFIGS:
        extra[c.id] = sum(sum(t.net for t in P.simulate(s, c, P.Cost("1.25x", 0.125, 0.0), data["gaps"])[0])
                          for s in tested if s.eligible and s.V is not None)
    be = {w: round(sum(sum(t.net for t in P.simulate(s, P.CONFIGS[0], P.Cost("scan", w, 0.0), data["gaps"])[0])
                       for s in tested if s.eligible and s.V is not None), 4) for w in (0.0, 0.125, 0.25, 0.5, 1.0)}
    rob = robustness("ticks", res, tested, L1_PERIODS, labels, arrays=arrays, extra_cost_runs=extra)
    status_counts: Dict[str, int] = {}
    for s in res.sessions:
        status_counts[s["status"]] = status_counts.get(s["status"], 0) + 1
    p0 = [t for t in res.trades if t.variant == "P0" and t.cost == "base"]
    sp = [t.entry_spread for t in p0]
    result.update(sessions=status_counts, tested_first=str(L1_FIRST), tested_last=str(L1_LAST),
                  quote_session_range=[min((s.d.isoformat() for s in tested if s.eligible), default=None),
                                       max((s.d.isoformat() for s in tested if s.eligible), default=None)],
                  summary=summary_tables(res, labels),
                  section7_P0=dict(zip(("verdict", "checks"), P.decide(
                      p0, {c.id: sum(t.net for t in res.trades if t.variant == c.id and t.cost == "base") for c in P.CONFIGS},
                      sum(t.net for t in res.trades if t.variant == "P0" and t.cost == "W25")))),
                  concentration_P0=P.concentration(p0), breakeven_spread_scan_P0=be, robustness=rob,
                  regimes_P0=regimes(res, tested),
                  entry_spread_P0={"median": statistics.median(sp) if sp else None, "min": min(sp) if sp else None,
                                   "max": max(sp) if sp else None})
    result["concentration_P0"].pop("weekly_net", None)
    write_logs(res, out_dir, prefix, labels)
    jdump(out_dir / f"{prefix}_results.json", result)
    return result


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a2 = sub.add_parser("l2")
    a2.add_argument("--candles", type=Path, required=True)
    a1 = sub.add_parser("l1")
    a1.add_argument("--raw-dir", type=Path, required=True)
    a1.add_argument("--jobs", type=Path, required=True)
    a1.add_argument("--nq-candles", type=Path, required=True)
    a1.add_argument("--dedupe-exact", action="store_true", help="E-LSE-1b: remove exact duplicate rows (amendment A2)")
    for p_ in (a1, a2):
        p_.add_argument("--out-dir", type=Path, default=HERE)
    a = ap.parse_args(argv)
    for p_ in [getattr(a, x) for x in ("candles", "raw_dir", "nq_candles") if getattr(a, x, None)]:
        if B.inside_repo(p_):
            raise SystemExit("STOPPED: raw data must stay outside the repository")
    r = run_l2(a.candles, a.out_dir) if a.cmd == "l2" else run_l1(a.raw_dir, a.jobs, a.nq_candles, a.out_dir, a.dedupe_exact)
    print(json.dumps({"experiment": r["experiment"], "P0_section7": r["section7_P0"]["verdict"],
                      "final": {k: v["final"] for k, v in r["robustness"]["per_config"].items()}}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
