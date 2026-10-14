"""US100.cash CFD proxy screen: tick-sequenced bid/ask backtest (PROXY_RESEARCH_PROTOCOL.md v1.0).

One local command runs everything, in protocol order:

    python3 backtest_us100_proxy.py --raw-dir ~/path/to/20261010T132047Z-002007

1. refuses to run if PROXY_RESEARCH_PROTOCOL.md differs from the frozen sha256;
2. streams every raw chunk once for the section-2 integrity audit, writes
   DATA_AUDIT.md + data_audit.json, and stops unless the audit passed;
3. streams the chunks a second time, holding one NY session's RTH ticks in
   memory at a time, and simulates the 6 configurations x 4 cost levels with
   fills on recorded bid/ask ticks (long buys the ask and sells the bid, short
   sells the bid and buys the ask; no midpoint fills);
4. writes trade_log.csv, daily_pnl.csv, performance_report.md and
   proxy_results.json next to this file.

Raw ticks are read from outside the repository and never copied. No network,
no broker, no credentials. Stdlib only. Python 3.9+.

This is a CFD proxy screen. Its output is not futures evidence.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_us100_1m_bars as B  # noqa: E402

PROTOCOL_SHA256 = "aeb216a93de9127d9b1473315587fc9c706699cf4f4e65f5a068e4a318f16f09"

RTH_OPEN, RTH_END = B.RTH_OPEN, B.RTH_END  # 09:30, 16:00 NY (minutes of day)
OR_LAST = 9 * 60 + 44  # opening range 09:30-09:44
SIGNAL_FIRST, SIGNAL_LAST = 9 * 60 + 45, 15 * 60 + 29
ENTRY_LAST = 15 * 60 + 30
FLAT = 15 * 60 + 55
RTH_MINUTES = RTH_END - RTH_OPEN  # 390
MAX_MISSING = 5
MIN_STOP = 2.0  # index points
GAP_MS = 60_000
GAP_LOOKBACK_MS = 5 * 60_000
EARLY_WEEKS = 6
RESULT_FILES = ("trade_log.csv", "daily_pnl.csv", "performance_report.md", "proxy_results.json")

CANDIDATE = "CANDIDATE ONLY — REQUIRES CME MNQ CONTRACT-LEVEL VALIDATION"
REJECTED = "REJECTED AS A CFD PROXY — DO NOT BUY CME DATA FOR THIS HYPOTHESIS YET"
INCONCLUSIVE = "INCONCLUSIVE"

# NYSE full closures and 13:00 early closes, 2021-2026 (published NYSE calendars).
# Inherited from the MNQ protocol's "exchange trading days only / no early close" rule.
NYSE_HOLIDAYS = {
    date.fromisoformat(x)
    for x in (
        "2021-01-01 2021-01-18 2021-02-15 2021-04-02 2021-05-31 2021-07-05 2021-09-06 2021-11-25 2021-12-24 "
        "2022-01-17 2022-02-21 2022-04-15 2022-05-30 2022-06-20 2022-07-04 2022-09-05 2022-11-24 2022-12-26 "
        "2023-01-02 2023-01-16 2023-02-20 2023-04-07 2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-11-23 2023-12-25 "
        "2024-01-01 2024-01-15 2024-02-19 2024-03-29 2024-05-27 2024-06-19 2024-07-04 2024-09-02 2024-11-28 2024-12-25 "
        "2025-01-01 2025-01-09 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27 2025-12-25 "
        "2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25"
    ).split()
}
NYSE_EARLY_CLOSES = {
    date.fromisoformat(x)
    for x in (
        "2021-11-26 2022-11-25 2023-07-03 2023-11-24 2024-07-03 2024-11-29 2024-12-24 "
        "2025-07-03 2025-11-28 2025-12-24 2026-11-27 2026-12-24"
    ).split()
}


@dataclass(frozen=True)
class Cfg:
    id: str
    fp: str = "A"
    k: float = 0.15
    s: float = 0.08
    r: float = 1.0
    n: int = 5
    M: int = 3
    cooldown: int = 5


@dataclass(frozen=True)
class Cost:
    label: str
    w: float  # each side worse by w * prevailing spread
    slip: float  # extra points on market fills (entry, stop, time exit)


CONFIGS = (
    Cfg("P0"),
    Cfg("P1", r=1.5),
    Cfg("P2", r=2.0),
    Cfg("P3", M=1),
    Cfg("P4", M=10),
    Cfg("P5", fp="B"),
)
COSTS = (Cost("base", 0.0, 0.0), Cost("W25", 0.25, 0.0), Cost("W50", 0.50, 0.0), Cost("W25+slip", 0.25, 0.25))
COST_ORDER = {c.label: i for i, c in enumerate(COSTS)}


# ---------------------------------------------------------------------------
# sessions
# ---------------------------------------------------------------------------


@dataclass
class Session:
    d: date
    week: str
    ms: List[int]
    bid: List[float]
    ask: List[float]
    minute: List[int]
    bars: List[B.Bar]
    eligible: bool
    reason: str
    rng: float
    V: Optional[float] = None


def week_of(d: date) -> str:
    iso = d.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def make_session(d: date, ms: List[int], bid: List[float], ask: List[float], minute: List[int]) -> Session:
    bars = B.build_bars(list(zip(ms, bid, ask)), minute)
    rng = (max(b.bh for b in bars) - min(b.bl for b in bars)) if bars else 0.0
    missing = RTH_MINUTES - len(bars)
    if d in NYSE_HOLIDAYS:
        ok, why = False, "nyse_holiday"
    elif d in NYSE_EARLY_CLOSES:
        ok, why = False, "nyse_early_close"
    elif not bars or bars[0].m != RTH_OPEN:
        ok, why = False, "no_0930_minute"
    elif missing > MAX_MISSING:
        ok, why = False, f"{missing}_rth_minutes_without_ticks"
    else:
        ok, why = True, "eligible"
    return Session(d, week_of(d), ms, bid, ask, minute, bars, ok, why, rng)


class VTracker:
    """V = mean RTH bid range of the previous eligible sessions in the same sample week."""

    def __init__(self) -> None:
        self.by_week: Dict[str, List[float]] = {}

    def v_for(self, s: Session) -> Optional[float]:
        prev = self.by_week.get(s.week, [])
        return statistics.fmean(prev) if prev else None

    def add(self, s: Session) -> None:
        if s.eligible:
            self.by_week.setdefault(s.week, []).append(s.rng)


def stream_sessions(spec: B.Spec, gaps: List[Tuple[int, int]]) -> Iterator[Session]:
    """One NY date of RTH ticks at a time. Appends every >60 s gap in the full stream to ``gaps``."""
    cur: Optional[date] = None
    ms: List[int] = []
    bid: List[float] = []
    ask: List[float] = []
    mins: List[int] = []
    prev: Optional[int] = None
    for _, (t, b, a, _fp) in B.iter_ticks(spec):
        if prev is not None and t - prev > GAP_MS:
            gaps.append((prev, t))
        prev = t
        d, m = B.ny_minute(t)
        if d != cur:
            if ms:
                yield make_session(cur, ms, bid, ask, mins)
            cur, ms, bid, ask, mins = d, [], [], [], []
        if d.weekday() < 5 and RTH_OPEN <= m < RTH_END and math.isfinite(b) and math.isfinite(a):
            ms.append(t)
            bid.append(b)
            ask.append(a)
            mins.append(m)
    if ms:
        yield make_session(cur, ms, bid, ask, mins)


# ---------------------------------------------------------------------------
# simulation (protocol sections 3-5)
# ---------------------------------------------------------------------------


@dataclass
class Trade:
    variant: str
    cost: str
    week: str
    session_date: str
    direction: str
    signal_bar_ny: str
    entry_time_utc: str
    exit_time_utc: str
    entry_ny_hour: int
    entry_bid: float
    entry_ask: float
    entry_spread: float
    entry_fill: float
    exit_bid: float
    exit_ask: float
    exit_fill: float
    stop: float
    target: float
    S: float
    V: float
    fp: float
    exit_reason: str
    ambiguous: bool
    gap_while_open: bool
    gap_adjacent: bool
    gross: float
    exec_cost: float
    net: float
    r_multiple: float
    mae: float


@dataclass
class Day:
    variant: str
    cost: str
    session_date: str
    week: str
    trades: int
    net: float
    intraday_adverse: float  # most negative realised + open mark during the session
    V: float
    S: float


def _utc(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


def simulate(sess: Session, cfg: Cfg, cost: Cost, gaps: Sequence[Tuple[int, int]] = ()) -> Tuple[List[Trade], Day]:
    assert sess.eligible and sess.V is not None
    V, bars = sess.V, sess.bars
    ms, bid, ask, minute = sess.ms, sess.bid, sess.ask, sess.minute
    S = max(cfg.s * V, MIN_STOP)
    kV = cfg.k * V
    w, slip = cost.w, cost.slip
    trades: List[Trade] = []
    pos: Optional[Dict[str, Any]] = None
    pending: Optional[Tuple[int, int]] = None
    armed, arm_i, cool_until = 0, -1, -1
    realized = adverse = 0.0
    entered = 0
    fp: Optional[float] = bars[0].bo if cfg.fp == "A" else None
    or_hi, or_lo = -math.inf, math.inf

    def exit_q(j: int, d: int) -> float:
        """Executable effective quote on the exit side: bid for a long, ask for a short."""
        sp = ask[j] - bid[j]
        return bid[j] - w * sp if d > 0 else ask[j] + w * sp

    def stop_hit(q: float, d: int) -> bool:
        return q <= pos["stop"] if d > 0 else q >= pos["stop"]

    def close(i: int, j: int, fill: float, reason: str, ambiguous: bool = False) -> None:
        nonlocal pos, realized, adverse, armed, cool_until
        d = pos["dir"]
        net = (fill - pos["fill"]) * d
        gross = ((bid[j] + ask[j]) / 2 - pos["mid"]) * d
        realized += net
        adverse = min(adverse, realized)
        lo = pos["signal_bar_ms"] - GAP_LOOKBACK_MS
        adj = pos["gap"] or any(g1 > lo and g0 < ms[j] for g0, g1 in gaps)
        e = pos["j"]
        trades.append(
            Trade(
                cfg.id,
                cost.label,
                sess.week,
                sess.d.isoformat(),
                "long" if d > 0 else "short",
                f"{pos['signal_m'] // 60:02d}:{pos['signal_m'] % 60:02d}",
                _utc(ms[e]),
                _utc(ms[j]),
                minute[e] // 60,
                bid[e],
                ask[e],
                round(ask[e] - bid[e], 6),
                round(pos["fill"], 6),
                bid[j],
                ask[j],
                round(fill, 6),
                round(pos["stop"], 6),
                round(pos["target"], 6),
                round(S, 6),
                round(V, 6),
                round(pos["fp"], 6),
                reason,
                ambiguous,
                pos["gap"],
                adj,
                round(gross, 6),
                round(gross - net, 6),
                round(net, 6),
                round(net / S, 6),
                round(min(pos["mae"], net), 6),
            )
        )
        pos = None
        armed = 0
        cool_until = i + cfg.cooldown

    def run_ticks(i: int, start: int, end: int) -> None:
        nonlocal adverse
        d = pos["dir"]
        for j in range(start, end):
            if j > 0 and ms[j] - ms[j - 1] > GAP_MS:
                pos["gap"] = True
            q = exit_q(j, d)
            mark = (q - d * slip - pos["fill"]) * d
            pos["mae"] = min(pos["mae"], mark)
            adverse = min(adverse, realized + mark)
            if stop_hit(q, d):
                close(i, j, q - d * slip, "stop")
                return
            if (q >= pos["target"]) if d > 0 else (q <= pos["target"]):
                # Same-millisecond ticks have no reliable order between them: if a later tick
                # with this timestamp hits the stop, take the stop (conservative) and flag it.
                worst = None
                k = j + 1
                while k < len(ms) and ms[k] == ms[j]:
                    qk = exit_q(k, d)
                    if stop_hit(qk, d) and (worst is None or (qk - worst[1]) * d < 0):
                        worst = (k, qk)
                    k += 1
                if worst is not None:
                    close(i, worst[0], worst[1] - d * slip, "stop", ambiguous=True)
                else:
                    close(i, j, pos["target"], "target")
                return
            if minute[j] >= FLAT:
                close(i, j, q - d * slip, "time_flat")
                return

    for i, b in enumerate(bars):
        # 1. a pending entry fills on the first tick of the next minute that has ticks
        if pending is not None and pos is None:
            d, sig_i = pending
            pending = None
            if b.m <= ENTRY_LAST:
                j = b.i0
                sp = ask[j] - bid[j]
                fill = ask[j] + w * sp + slip if d > 0 else bid[j] - w * sp - slip
                sb = bars[sig_i]
                pos = {
                    "dir": d,
                    "fill": fill,
                    "mid": (bid[j] + ask[j]) / 2,
                    "j": j,
                    "fp": fp,
                    "stop": fill - d * S,
                    "target": fill + d * cfg.r * S,
                    "signal_m": sb.m,
                    "signal_bar_ms": ms[sb.i0] // 60_000 * 60_000,
                    "gap": False,
                }
                pos["mae"] = (exit_q(j, d) - d * slip - fill) * d
                adverse = min(adverse, realized + pos["mae"])
                entered += 1
                run_ticks(i, j + 1, b.i1)
        elif pos is not None:
            run_ticks(i, b.i0, b.i1)
        # 2. fair price
        if b.m <= OR_LAST:
            or_hi, or_lo = max(or_hi, b.bh), min(or_lo, b.bl)
        if cfg.fp == "B" and fp is None and b.m >= OR_LAST:  # 09:44 bar, or the first bar after it
            fp = (or_hi + or_lo) / 2
        # 3. signal logic at this bid bar's close
        if pos is not None or pending is not None or fp is None:
            continue
        if not (SIGNAL_FIRST <= b.m <= SIGNAL_LAST) or i <= cool_until:
            continue
        if entered >= cfg.M or realized <= -3 * S:
            continue
        c = b.bc
        if armed == 0:
            if c >= fp + kV:
                armed, arm_i = 1, i
            elif c <= fp - kV:
                armed, arm_i = -1, i
            continue
        if (armed > 0 and c <= fp) or (armed < 0 and c >= fp):
            armed = 0  # reverted to fair price without a signal
            continue
        if i <= arm_i or i < cfg.n:
            continue
        prev = bars[i - cfg.n : i]
        lo_n, hi_n = min(x.bl for x in prev), max(x.bh for x in prev)
        if armed > 0 and fp < c < lo_n:
            pending = (-1, i)
        elif armed < 0 and hi_n < c < fp:
            pending = (1, i)
    if pos is not None:  # no tick at or after 15:55: exit on the last RTH tick, flagged
        j = len(ms) - 1
        close(len(bars) - 1, j, exit_q(j, pos["dir"]) - pos["dir"] * slip, "session_end_no_1555_tick", ambiguous=True)
    day = Day(
        cfg.id,
        cost.label,
        sess.d.isoformat(),
        sess.week,
        len(trades),
        round(realized, 6),
        round(adverse, 6),
        round(V, 6),
        round(S, 6),
    )
    return trades, day


# ---------------------------------------------------------------------------
# statistics (protocol sections 6-7)
# ---------------------------------------------------------------------------


def max_drawdown(values: Iterable[float]) -> float:
    peak = cum = dd = 0.0
    for v in values:
        cum += v
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    return dd


def longest_losing_streak(values: Iterable[float]) -> int:
    best = cur = 0
    for v in values:
        cur = cur + 1 if v < 0 else 0
        best = max(best, cur)
    return best


def _sorted_trades(trades: Sequence[Trade]) -> List[Trade]:
    return sorted(trades, key=lambda t: t.entry_time_utc)


def summarise(trades: Sequence[Trade], days: Sequence[Day]) -> Dict[str, Any]:
    nets = [t.net for t in _sorted_trades(trades)]
    wins, losses = [x for x in nets if x > 0], [x for x in nets if x < 0]
    daily = [d.net for d in sorted(days, key=lambda d: d.session_date)]
    gl = -sum(losses)
    return {
        "trades": len(nets),
        "win_rate": len(wins) / len(nets) if nets else None,
        "avg_win": statistics.fmean(wins) if wins else None,
        "avg_loss": statistics.fmean(losses) if losses else None,
        "profit_factor": (sum(wins) / gl) if gl > 0 else (math.inf if wins else None),
        "gross": sum(t.gross for t in trades),
        "exec_cost": sum(t.exec_cost for t in trades),
        "net": sum(nets),
        "sessions": len(days),
        "max_cumulative_drawdown": max_drawdown(daily),
        "max_intraday_drawdown": min((d.intraday_adverse for d in days), default=0.0),
        "longest_losing_streak": longest_losing_streak(nets),
    }


def by_key(trades: Iterable[Trade], key: Callable[[Trade], Any]) -> Dict[Any, List[Trade]]:
    out: Dict[Any, List[Trade]] = {}
    for t in trades:
        out.setdefault(key(t), []).append(t)
    return out


def concentration(trades: Sequence[Trade]) -> Dict[str, Any]:
    total = sum(t.net for t in trades)
    weeks = {k: sum(t.net for t in v) for k, v in by_key(trades, lambda t: t.week).items()}
    days = {k: sum(t.net for t in v) for k, v in by_key(trades, lambda t: t.session_date).items()}
    bw = max(weeks.items(), key=lambda kv: kv[1]) if weeks else (None, 0.0)
    bd = max(days.items(), key=lambda kv: kv[1]) if days else (None, 0.0)
    return {
        "total_net": total,
        "best_week": bw[0],
        "best_week_net": bw[1],
        "best_week_share": (bw[1] / total) if total > 0 else None,
        "best_day": bd[0],
        "best_day_net": bd[1],
        "best_day_share": (bd[1] / total) if total > 0 else None,
        "weekly_net": weeks,
    }


def decide(
    p0_base: Sequence[Trade], base_net_by_cfg: Dict[str, float], p0_w25_net: float
) -> Tuple[str, List[Tuple[str, bool, str]]]:
    """Protocol section 7, applied mechanically to P0."""
    net = sum(t.net for t in p0_base)
    conc = concentration(p0_base)
    wk = conc["weekly_net"]
    pos_weeks = sum(1 for v in wk.values() if v > 0)
    n_pos_cfg = sum(1 for v in base_net_by_cfg.values() if v > 0)
    ex_gap = sum(t.net for t in p0_base if not t.gap_adjacent)
    bws, bds = conc["best_week_share"], conc["best_day_share"]
    checks = [
        ("1. P0 net > 0 at base", net > 0, f"{net:.2f} pts"),
        (
            "2. P0 net > 0 in more than half of weeks with trades",
            bool(wk) and pos_weeks * 2 > len(wk),
            f"{pos_weeks} of {len(wk)}",
        ),
        ("3. at least 4 of 6 configurations net > 0 at base", n_pos_cfg >= 4, f"{n_pos_cfg} of {len(base_net_by_cfg)}"),
        ("4. P0 net > 0 at W25", p0_w25_net > 0, f"{p0_w25_net:.2f} pts"),
        ("5. P0 net > 0 excluding gap-adjacent trades", ex_gap > 0, f"{ex_gap:.2f} pts"),
        (
            "6. best week < 50% and best day < 30% of P0 net",
            bws is not None and bds is not None and bws < 0.5 and bds < 0.3,
            f"week {bws:.0%}, day {bds:.0%}" if bws is not None and bds is not None else "n/a (net <= 0)",
        ),
    ]
    if net <= 0:
        return REJECTED, checks
    return (CANDIDATE if all(ok for _, ok, _ in checks) else INCONCLUSIVE), checks


# ---------------------------------------------------------------------------
# run + outputs
# ---------------------------------------------------------------------------


@dataclass
class Results:
    trades: List[Trade] = field(default_factory=list)
    days: List[Day] = field(default_factory=list)
    sessions: List[Dict[str, Any]] = field(default_factory=list)
    weeks_seen: List[str] = field(default_factory=list)
    gaps: List[Tuple[int, int]] = field(default_factory=list)


def run_sessions(sessions: Iterable[Session], gaps: List[Tuple[int, int]], progress: bool = False) -> Results:
    res = Results(gaps=gaps)
    vt = VTracker()
    for s in sessions:
        if s.week not in res.weeks_seen:
            res.weeks_seen.append(s.week)
        s.V = vt.v_for(s)
        status = s.reason if not s.eligible else ("no_prior_eligible_session_in_week" if s.V is None else "traded")
        res.sessions.append(
            {"date": s.d.isoformat(), "week": s.week, "ticks": len(s.ms), "minutes": len(s.bars), "status": status}
        )
        if status == "traded":
            for cfg in CONFIGS:
                for cost in COSTS:
                    t, d = simulate(s, cfg, cost, gaps)
                    res.trades += t
                    res.days.append(d)
        vt.add(s)
        if progress:
            print(f"  {s.d.isoformat()} {status}", file=sys.stderr)
    return res


def _pick(res: Results, cfg: str, cost: str) -> Tuple[List[Trade], List[Day]]:
    return (
        [t for t in res.trades if t.variant == cfg and t.cost == cost],
        [d for d in res.days if d.variant == cfg and d.cost == cost],
    )


def write_csv(path: Path, rows: List[Dict[str, Any]], header: Sequence[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(header))
        w.writeheader()
        w.writerows(rows)


def daily_rows(res: Results) -> List[Dict[str, Any]]:
    rows = []
    for cfg in CONFIGS:
        for cost in COSTS:
            cum = peak = 0.0
            for d in sorted(_pick(res, cfg.id, cost.label)[1], key=lambda x: x.session_date):
                cum += d.net
                peak = max(peak, cum)
                r = asdict(d)
                r.update(cumulative=round(cum, 6), drawdown=round(cum - peak, 6))
                rows.append(r)
    return rows


def _f(x: Any, nd: int = 2) -> str:
    if x is None:
        return "n/a"
    if isinstance(x, float):
        if math.isinf(x):
            return "inf"
        return f"{x:.{nd}f}"
    return str(x)


def _pct(x: Optional[float]) -> str:
    return "n/a" if x is None else f"{x:.0%}"


def _group_table(groups: Dict[Any, List[Trade]], title: str, order: Optional[Sequence[Any]] = None) -> List[str]:
    L = [
        f"### {title}",
        "",
        "| group | trades | win rate | gross | spread/exec cost | net |",
        "|---|---|---|---|---|---|",
    ]
    for k in order if order is not None else sorted(groups, key=str):
        ts = groups.get(k, [])
        wr = (sum(t.net > 0 for t in ts) / len(ts)) if ts else None
        L.append(
            f"| {k} | {len(ts)} | {_pct(wr)} | {_f(sum(t.gross for t in ts))} | {_f(sum(t.exec_cost for t in ts))} | "
            f"{_f(sum(t.net for t in ts))} |"
        )
    return L + [""]


def analyse(res: Results) -> Dict[str, Any]:
    summ = {(c.id, k.label): summarise(*_pick(res, c.id, k.label)) for c in CONFIGS for k in COSTS}
    p0, _ = _pick(res, "P0", "base")
    verdict, checks = decide(p0, {c.id: summ[(c.id, "base")]["net"] for c in CONFIGS}, summ[("P0", "W25")]["net"])
    return {"summ": summ, "p0": p0, "verdict": verdict, "checks": checks, "conc": concentration(p0)}


def render_report(res: Results, an: Dict[str, Any], audit: Dict[str, Any]) -> str:
    summ, p0 = an["summ"], an["p0"]
    status_counts: Dict[str, int] = {}
    for s in res.sessions:
        status_counts[s["status"]] = status_counts.get(s["status"], 0) + 1
    L = [
        "# US100.cash CFD proxy screen: performance report",
        "",
        "**CFD proxy screen only.** FTMO US100.cash bid/ask quotes, not CME futures. Nothing here is evidence about MNQ "
        "futures, and nothing here selects a prop account.",
        "",
        f"- Protocol: `PROXY_RESEARCH_PROTOCOL.md` v1.0, sha256 `{PROTOCOL_SHA256}`",
        f"- Data: run `{B.RUN_ID}`, {audit.get('total_rows', 0):,} rows, audit {'PASSED' if audit.get('passed') else 'FAILED'}",
        "- Units: US100 index points for 1 unit. Commission 0. Fills on recorded ticks: long buys the ask and sells the bid; "
        "short sells the bid and buys the ask.",
        "",
        f"## Conclusion: **{an['verdict']}**",
        "",
        "| protocol §7 criterion | met | value |",
        "|---|---|---|",
    ]
    L += [f"| {name} | {'yes' if ok else 'no'} | {val} |" for name, ok, val in an["checks"]]
    L += ["", "## Sessions", "", "| status | sessions |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in sorted(status_counts.items())]
    L += [
        "",
        f"Sample weeks seen: {len(res.weeks_seen)} ({', '.join(res.weeks_seen)}).",
        "",
        "## Cost sensitivity: net points (trades), all configurations",
        "",
        "| config | " + " | ".join(k.label for k in COSTS) + " |",
        "|---|" + "---|" * len(COSTS),
    ]
    for c in CONFIGS:
        L.append(
            f"| {c.id} | "
            + " | ".join(f"{_f(summ[(c.id, k.label)]['net'])} ({summ[(c.id, k.label)]['trades']})" for k in COSTS)
            + " |"
        )
    L += [
        "",
        "Definitions: base = recorded bid/ask; W25/W50 = each side worse by 25%/50% of the prevailing spread; "
        "W25+slip = W25 plus 0.25 pt on market fills.",
        "",
        "## All configurations at base cost",
        "",
        "| config | trades | win rate | avg win | avg loss | profit factor | gross | spread/exec cost | net | max cum DD | max intraday DD | longest losing streak |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for c in CONFIGS:
        s = summ[(c.id, "base")]
        L.append(
            f"| {c.id} | {s['trades']} | {_pct(s['win_rate'])} | {_f(s['avg_win'])} | {_f(s['avg_loss'])} | "
            f"{_f(s['profit_factor'])} | {_f(s['gross'])} | {_f(s['exec_cost'])} | {_f(s['net'])} | "
            f"{_f(s['max_cumulative_drawdown'])} | {_f(s['max_intraday_drawdown'])} | {s['longest_losing_streak']} |"
        )
    L += [
        "",
        "Configurations: P0 = FP-A, k 0.15, s 0.08, r 1.0, n 5, M 3; P1 r 1.5; P2 r 2.0; P3 M 1; P4 M 10; P5 FP-B.",
        "",
        "## P0 baseline at base cost: breakdowns",
        "",
    ]
    cn = an["conc"]
    L += [
        f"Concentration: best week {cn['best_week']} = {_f(cn['best_week_net'])} pts ({_pct(cn['best_week_share'])} of net); "
        f"best day {cn['best_day']} = {_f(cn['best_day_net'])} pts ({_pct(cn['best_day_share'])} of net).",
        "",
    ]
    L += _group_table(by_key(p0, lambda t: t.week), "By sample week", order=res.weeks_seen)
    L += _group_table(by_key(p0, lambda t: t.session_date[:4]), "By year")
    L += _group_table(by_key(p0, lambda t: f"{t.entry_ny_hour:02d}:00"), "By NY entry hour")
    L += _group_table(by_key(p0, lambda t: t.direction), "Long vs short", order=["long", "short"])
    sp = sorted(t.entry_spread for t in p0)
    if sp:
        q1, q2 = sp[(len(sp) - 1) // 3], sp[2 * (len(sp) - 1) // 3]

        def regime(t: Trade) -> str:
            return (
                f"tight (<= {q1:g})"
                if t.entry_spread <= q1
                else (f"mid (<= {q2:g})" if t.entry_spread <= q2 else f"wide (> {q2:g})")
            )

        labels = [f"tight (<= {q1:g})", f"mid (<= {q2:g})", f"wide (> {q2:g})"]
        L += _group_table(by_key(p0, regime), "By entry-spread regime (P0 base terciles)", order=labels)
    L += _group_table(
        by_key(p0, lambda t: "gap-adjacent" if t.gap_adjacent else "normal"),
        "Gap-adjacent vs normal",
        order=["normal", "gap-adjacent"],
    )
    early = set(res.weeks_seen[:EARLY_WEEKS])
    L += _group_table(
        by_key(p0, lambda t: "early (first 6 weeks)" if t.week in early else "late (remaining weeks)"),
        "Early vs late",
        order=["early (first 6 weeks)", "late (remaining weeks)"],
    )
    L += _group_table(by_key(p0, lambda t: t.exit_reason), "By exit reason")
    flags = {
        "ambiguous (same-millisecond stop/target, or no 15:55 tick)": sum(t.ambiguous for t in p0),
        "crossed a >60 s tick gap while open": sum(t.gap_while_open for t in p0),
        "gap-adjacent": sum(t.gap_adjacent for t in p0),
    }
    L += ["### Flags (P0 base)", "", "| flag | trades |", "|---|---|"] + [f"| {k} | {v} |" for k, v in flags.items()]
    L += [
        "",
        "## Limitations",
        "",
        "- CFD quotes from one broker feed, not exchange trades. The bid series drives signals; spreads are the broker's.",
        "- 11 non-continuous weeks, so `V` comes from at most 4 earlier sessions in the same week and each week's first session is not traded.",
        "- A small sample: a few dozen sessions. Even a CANDIDATE result says nothing about MNQ futures or any prop-firm payout.",
        "- Target fills assume a limit order fills when the exit-side quote reaches it; there is no queue in a CFD quote stream.",
        "",
    ]
    return "\n".join(L)


def write_outputs(res: Results, audit: Dict[str, Any], out_dir: Path) -> Dict[str, Any]:
    an = analyse(res)
    trade_fields = list(Trade.__dataclass_fields__)
    write_csv(
        out_dir / "trade_log.csv",
        [asdict(t) for t in sorted(res.trades, key=lambda t: (t.variant, COST_ORDER[t.cost], t.entry_time_utc))],
        trade_fields,
    )
    write_csv(out_dir / "daily_pnl.csv", daily_rows(res), list(Day.__dataclass_fields__) + ["cumulative", "drawdown"])
    (out_dir / "performance_report.md").write_text(render_report(res, an, audit), encoding="utf-8")
    summary = {
        "protocol_sha256": PROTOCOL_SHA256,
        "run_id": B.RUN_ID,
        "verdict": an["verdict"],
        "checks": [{"criterion": n, "met": ok, "value": v} for n, ok, v in an["checks"]],
        "net_by_config_cost": {f"{c}|{k}": round(s["net"], 4) for (c, k), s in an["summ"].items()},
        "trades_by_config_cost": {f"{c}|{k}": s["trades"] for (c, k), s in an["summ"].items()},
        "sessions": res.sessions,
        "weeks_seen": res.weeks_seen,
    }
    (out_dir / "proxy_results.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="US100.cash CFD proxy screen (audit + tick-sequenced backtest)")
    ap.add_argument(
        "--raw-dir", type=Path, required=True, help="local run directory holding the raw chunks (outside the repo)"
    )
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--time-col")
    ap.add_argument("--bid-col")
    ap.add_argument("--ask-col")
    ap.add_argument("--naive-is-utc", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=HERE)
    a = ap.parse_args(argv)
    sha = B.protocol_sha()
    if sha != PROTOCOL_SHA256:
        print(
            f"STOPPED: PROXY_RESEARCH_PROTOCOL.md changed (sha256 {sha}); a change is a new dated experiment",
            file=sys.stderr,
        )
        return 5
    out = a.out_dir.expanduser().resolve()
    try:
        if B.inside_repo(a.raw_dir):
            raise B.DataStop("raw ticks must stay outside the repository")
        for name in RESULT_FILES:  # never leave an earlier run's results beside a new audit
            (out / name).unlink(missing_ok=True)
        spec = B.discover(a.raw_dir, a.manifest, a.time_col, a.bid_col, a.ask_col, a.naive_is_utc)
        print(f"auditing {len(spec.chunks)} chunks ...", file=sys.stderr)
        audit = B.run_audit(spec)
        (out / "data_audit.json").write_text(json.dumps(audit, indent=1), encoding="utf-8")
        B.write_audit_md(audit, out / "DATA_AUDIT.md")
        if not audit["passed"]:
            print(
                "STOPPED: integrity audit failed; see DATA_AUDIT.md:\n  " + "\n  ".join(audit["problems"]),
                file=sys.stderr,
            )
            return 4
        print("audit passed; running the backtest ...", file=sys.stderr)
        gaps: List[Tuple[int, int]] = []
        res = run_sessions(stream_sessions(spec, gaps), gaps, progress=True)
        summary = write_outputs(res, audit, out)
    except B.DataStop as exc:
        print(f"STOPPED: {exc}", file=sys.stderr)
        return 3
    print(
        json.dumps(
            {
                "verdict": summary["verdict"],
                "P0_base_net": summary["net_by_config_cost"]["P0|base"],
                "P0_base_trades": summary["trades_by_config_cost"]["P0|base"],
            },
            ensure_ascii=False,
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
