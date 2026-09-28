"""P814 ranking — which instruments, how correlated their losses, and
whether a quality score predicts anything at all.

Three questions the brief asks, and one it implies.

**Which instruments.** P811 ranked by a five-component score. That
ranking was built on the whole sample, so it says where the edge *was*,
not where it will be. Here each instrument is described on its own
terms - expectancy, breakeven cost in both units, drawdown, streaks -
and then the ranking itself is put on trial.

**Tail dependence.** Fifteen instruments running one rule on one
calendar are not fifteen bets. The relevant number is not the average
correlation of returns but the probability that the left tails arrive
together, because that is what a drawdown limit sees. It is measured
directly as the conditional probability of a bottom-decile day given
another instrument has one, and against the independence baseline of
the decile itself.

**Does a quality score predict?** The honest test of any ranking is
whether last year's ranking survives into next year. The rank
correlation between consecutive years is computed and compared against
a permutation null. A score that cannot beat that null is a
description of the past with no claim on the future, and saying so is
more useful than publishing the ranking.

**The funded account.** P813 replayed one risk fraction. The brief asks
for four - a quarter, a half, three quarters and one per cent - because
the interaction between risk fraction and a drawdown limit is not
linear: halving the size does not halve the failure rate, it changes
which barrier binds first.
"""

from __future__ import annotations

import json
import math
import random
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

SEED = 814_0017
TAIL_Q = 0.10


def _mean_se(v):
    n = len(v)
    if n < 2:
        return (v[0] if v else 0.0), float("nan")
    m = sum(v) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
    return m, sd / math.sqrt(n)


def _drawdown(series: list[float]) -> tuple[float, int]:
    """Worst peak-to-trough in R, and the longest run below a prior peak."""
    peak = equity = 0.0
    worst = 0.0
    under = longest = 0
    for x in series:
        equity += x
        if equity > peak:
            peak = equity
            under = 0
        else:
            under += 1
            longest = max(longest, under)
        worst = min(worst, equity - peak)
    return worst, longest


def instrument_panel(paths, values: list[float]) -> list[dict]:
    """Everything about one instrument that a deployment choice needs."""
    by: dict[str, list[tuple]] = defaultdict(list)
    for p, v in zip(paths, values, strict=True):
        by[p.symbol].append((p.day, v, p))
    out = []
    for sym, got in sorted(by.items()):
        got.sort()
        vals = [v for _d, v, _p in got]
        ps = [p for _d, _v, p in got]
        m, se = _mean_se(vals)
        burden_c = sum(x.burden_per_cent() for x in ps) / len(ps)
        burden_bps = sum(x.entry / x.risk / 1e4 for x in ps) / len(ps)
        dd, longest = _drawdown(vals)
        losses = [v for v in vals if v < 0]
        run = worst_run = 0
        for v in vals:
            run = run + 1 if v < 0 else 0
            worst_run = max(worst_run, run)
        out.append({
            "symbol": sym,
            "asset_class": ps[0].asset_class,
            "n": len(vals),
            "expectancy": round(m, 5),
            "se": round(se, 5),
            "t": round(m / se, 3) if se else None,
            "win_rate": round(sum(1 for v in vals if v > 0) / len(vals), 4),
            "breakeven_cents": round(m / burden_c, 3) if burden_c > 0 else None,
            "breakeven_bps": round(m / burden_bps, 2) if burden_bps > 0 else None,
            "median_stop_cents": round(
                sorted(x.risk for x in ps)[len(ps) // 2] * 100, 2),
            "max_drawdown_r": round(dd, 2),
            "longest_underwater_trades": longest,
            "longest_losing_streak": worst_run,
            "mean_loss": round(sum(losses) / len(losses), 4) if losses else None,
            "years": len({d[:4] for d, _v, _p in got}),
        })
    out.sort(key=lambda r: -(r["breakeven_cents"] or -99))
    return out


def tail_dependence(paths, values: list[float], *, q: float = TAIL_Q) -> dict:
    """Do the left tails arrive on the same days?

    A drawdown limit does not care about average correlation; it cares
    whether the bad days coincide. Under independence the conditional
    probability of a bottom-decile day given another instrument has one
    would be the decile itself. Anything above that is the amount by
    which a fifteen-instrument book is less diversified than it looks.
    """
    by_day: dict[str, dict[str, float]] = defaultdict(dict)
    for p, v in zip(paths, values, strict=True):
        by_day[p.day][p.symbol] = v
    syms = sorted({p.symbol for p in paths})
    series: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for day, row in by_day.items():
        for s, v in row.items():
            series[s].append((day, v))
    cut: dict[str, float] = {}
    for s, rows in series.items():
        vals = sorted(v for _d, v in rows)
        cut[s] = vals[max(0, int(q * len(vals)) - 1)]
    bad: dict[str, set[str]] = {
        s: {d for d, v in rows if v <= cut[s]} for s, rows in series.items()}
    days_of: dict[str, set[str]] = {
        s: {d for d, _v in rows} for s, rows in series.items()}

    pairs = []
    for i, a in enumerate(syms):
        for b in syms[i + 1:]:
            shared = days_of[a] & days_of[b]
            if len(shared) < 500:
                continue
            ba, bb = bad[a] & shared, bad[b] & shared
            if not bb:
                continue
            lam = len(ba & bb) / len(bb)
            pairs.append({"a": a, "b": b,
                          "p_a_bad_given_b_bad": round(lam, 4),
                          "baseline": round(len(ba) / len(shared), 4),
                          "lift": round(lam / (len(ba) / len(shared)), 3)
                          if ba else None})
    pairs.sort(key=lambda r: -(r["lift"] or 0))
    lifts = [r["lift"] for r in pairs if r["lift"]]

    # how many instruments lose on the same day
    counts = []
    for _day, row in by_day.items():
        if len(row) >= 10:
            counts.append(sum(1 for v in row.values() if v < 0) / len(row))
    counts.sort()
    return {
        "pairs_measured": len(pairs),
        "mean_lower_tail_lift": round(sum(lifts) / len(lifts), 3) if lifts else None,
        "median_lower_tail_lift": round(lifts[len(lifts) // 2], 3) if lifts else None,
        "max_lift_pair": pairs[0] if pairs else None,
        "min_lift_pair": pairs[-1] if pairs else None,
        "share_of_book_losing_quantiles": {
            "p10": round(counts[len(counts) // 10], 3),
            "p50": round(counts[len(counts) // 2], 3),
            "p90": round(counts[9 * len(counts) // 10], 3),
            "share_of_days_all_lose": round(
                sum(1 for c in counts if c == 1.0) / len(counts), 4),
        } if counts else None,
        "reading": (
            "a lift of one means the tails are independent; the measured "
            "lift is the factor by which one instrument's worst days "
            "raise the odds of another's"
        ),
    }


def quality_score(row: dict) -> float:
    """A deliberately simple composite, so nothing is hidden in weights.

    The geometric mean of four standardised components, each of which
    P810 through P813 showed matters: how positive, how certain, how
    cost-tolerant, and how deep the worst hole. A geometric mean is used
    because a zero on any component should sink the score rather than
    be averaged away.
    """
    parts = [
        max(1e-6, row["expectancy"] + 0.5),
        max(1e-6, (row["t"] or 0) + 3.0),
        max(1e-6, (row["breakeven_cents"] or 0) + 1.0),
        max(1e-6, 60.0 + (row["max_drawdown_r"] or -60)),
    ]
    return round(math.exp(sum(math.log(x) for x in parts) / len(parts)), 4)


def _spearman(a: list[float], b: list[float]) -> float | None:
    n = len(a)
    if n < 4:
        return None

    def ranks(v):
        order = sorted(range(n), key=lambda i: v[i])
        r = [0.0] * n
        for pos, i in enumerate(order):
            r[i] = pos
        return r

    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((ra[i] - ma) * (rb[i] - mb) for i in range(n))
    da = math.sqrt(sum((x - ma) ** 2 for x in ra))
    db = math.sqrt(sum((x - mb) ** 2 for x in rb))
    return num / (da * db) if da and db else None


def score_persistence(paths, values: list[float], *, draws: int = 2000,
                      seed: int = SEED) -> dict:
    """Does this year's ranking survive into next year?

    The only test of a ranking that matters. Each consecutive pair of
    years gives one rank correlation; the mean of those is compared
    against a null that shuffles the instrument labels within each
    year, which destroys the link and preserves everything else.
    """
    by: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for p, v in zip(paths, values, strict=True):
        by[p.day[:4]][p.symbol].append(v)
    years = sorted(by)
    table: dict[str, dict[str, float]] = {}
    for y in years:
        row = {s: sum(v) / len(v) for s, v in by[y].items() if len(v) >= 100}
        if len(row) >= 8:
            table[y] = row
    ys = sorted(table)
    obs, pairs = [], []
    for a, b in pairwise(ys):
        shared = sorted(set(table[a]) & set(table[b]))
        if len(shared) < 8:
            continue
        r = _spearman([table[a][s] for s in shared],
                      [table[b][s] for s in shared])
        if r is not None:
            obs.append(r)
            pairs.append({"from": a, "to": b, "n_instruments": len(shared),
                          "spearman": round(r, 4)})
    if not obs:
        return {"ran": False}
    observed = sum(obs) / len(obs)
    rng = random.Random(seed)
    null = []
    for _ in range(draws):
        got = []
        for a, b in pairwise(ys):
            shared = sorted(set(table[a]) & set(table[b]))
            if len(shared) < 8:
                continue
            x = [table[a][s] for s in shared]
            y = [table[b][s] for s in shared]
            rng.shuffle(y)
            r = _spearman(x, y)
            if r is not None:
                got.append(r)
        if got:
            null.append(sum(got) / len(got))
    null.sort()
    beat = sum(1 for x in null if x >= observed)
    return {
        "ran": True,
        "year_pairs": len(obs),
        "mean_spearman": round(observed, 4),
        "null_mean": round(sum(null) / len(null), 4),
        "null_p95": round(null[int(0.95 * len(null))], 4),
        "p": round((beat + 1) / (len(null) + 1), 4),
        "persists": (beat + 1) / (len(null) + 1) < 0.05,
        "pairs": pairs,
    }


# ------------------------------------------------------------ funded account

def daily_sequence(paths, values: list[float], *, one_per_day=True):
    """The real order of trading days, each with its R total.

    One trade per day, chosen alphabetically among that day's symbols.
    Alphabetical is not a good rule; it is a rule fixed in advance,
    which is the only property that matters here.
    """
    days: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for p, v in zip(paths, values, strict=True):
        days[p.day].append((p.symbol, v))
    seq = []
    for d in sorted(days):
        got = sorted(days[d])
        seq.append((d, [v for _s, v in (got[:1] if one_per_day else got)]))
    return seq


def replay(seq, firm, *, risk_fraction: float, max_days: int | None = None) -> dict:
    """One account through the real sequence under one firm's rules."""
    size = firm["account_size"]
    risk = size * risk_fraction
    target = size * firm["target_pct"]
    dd = size * firm["drawdown_pct"]
    daily_cap = (size * firm["daily_drawdown_pct"]
                 if firm.get("daily_drawdown_pct") else None)
    trailing = firm.get("trailing", False)
    balance = peak = 0.0
    floor = -dd
    days_traded = 0
    for i, (_day, rs) in enumerate(seq):
        if max_days and i >= max_days:
            break
        if not rs:
            continue
        days_traded += 1
        day_pnl = sum(x * risk for x in rs)
        if daily_cap is not None and day_pnl <= -daily_cap:
            return {"outcome": "daily_loss_breach", "days_traded": days_traded}
        balance += day_pnl
        if balance <= floor:
            return {"outcome": "drawdown_breach", "days_traded": days_traded}
        if balance > peak:
            peak = balance
            if trailing:
                floor = peak - dd
                if firm.get("trailing_locks_at_start") and floor > 0.0:
                    floor = 0.0
        if balance >= target and days_traded >= firm.get("min_trading_days", 0):
            return {"outcome": "passed", "days_traded": days_traded}
    return {"outcome": "expired", "days_traded": days_traded}


def risk_ladder(seq, firms, *, fractions=(0.0025, 0.005, 0.0075, 0.01),
                window=130, step=10) -> list[dict]:
    """Every start date, every risk fraction, every firm.

    A trader does not choose their start date, so a single path is
    worthless. The evaluation is re-run from every start, and what is
    reported is the distribution of outcomes.
    """
    out = []
    for firm in firms:
        for f in fractions:
            outcomes: dict[str, int] = defaultdict(int)
            starts = 0
            for s in range(0, max(1, len(seq) - window), step):
                r = replay(seq[s:s + window], firm, risk_fraction=f,
                           max_days=window)
                outcomes[r["outcome"]] += 1
                starts += 1
            if not starts:
                continue
            out.append({
                "firm": firm["name"],
                "product": firm.get("product"),
                "risk_fraction": f,
                "starts": starts,
                "passed": round(outcomes["passed"] / starts, 4),
                "drawdown_breach": round(outcomes["drawdown_breach"] / starts, 4),
                "daily_loss_breach": round(
                    outcomes["daily_loss_breach"] / starts, 4),
                "expired": round(outcomes["expired"] / starts, 4),
                "failed": round(
                    (outcomes["drawdown_breach"] + outcomes["daily_loss_breach"])
                    / starts, 4),
            })
    return out


def load_firms(repo: Path) -> list[dict]:
    d = json.loads((repo / "docs" / "evidence" / "p800" / "firms.json").read_text())
    return d if isinstance(d, list) else d.get("firms", [])
