"""P811 grid — one cell per instrument, bar size and session anchor.

Each cell is the frozen rule run over every session the tape covers, and
carries everything the ranking needs: how large the edge is, how sure we
are of the sign, how it holds up split four ways, how much friction it
absorbs before it dies, and what a one-bar delay costs it.

Nothing is selected and nothing is tuned. The cells are enumerated, all
of them are measured, and all of them are reported - including the many
that come out negative.
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p810"))

import orb
import tape
from meta import random_effects

SEED = 20260929
BOOT = 800
MIN_TRADES = 300  # a cell below this is reported as uncovered, not measured

# The friction ladder every cell is reported on, in basis points of
# notional per round trip. Net R at rung c is gross minus c times a
# burden that does not depend on c, so the ladder costs nothing to
# extend and no rung is privileged over another.
COST_RUNGS = (0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0)


def mean(v) -> float:
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def stdev(v) -> float:
    v = list(v)
    if len(v) < 2:
        return 0.0
    m = mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def boot(values: list[float], burden: list[float] | None = None, *, seed=SEED, draws=BOOT):
    """Bootstrap the mean, and the cost burden alongside it when given.

    Net R at friction c is gross minus c times a burden that does not
    depend on c, so one resampling serves the whole cost ladder.
    """
    n = len(values)
    rng = random.Random(seed)
    pop = range(n)
    pick = values.__getitem__
    pickb = burden.__getitem__ if burden is not None else None
    ms, bs = [], []
    for _ in range(draws):
        idx = rng.choices(pop, k=n)
        ms.append(sum(map(pick, idx)) / n)
        if pickb is not None:
            bs.append(sum(map(pickb, idx)) / n)
    ms_sorted = sorted(ms)
    return {
        "ci95": [ms_sorted[int(0.025 * draws)], ms_sorted[int(0.975 * draws)]],
        "share_positive": sum(1 for m in ms if m > 0) / draws,
        "draws_mean": ms,
        "draws_burden": bs,
    }


def cost_crossing(gross_mean: float, burden_mean: float) -> float:
    """The friction, in basis points, at which the cell's edge reaches zero."""
    if burden_mean <= 0:
        return float("inf")
    return gross_mean / burden_mean


def lower_bound_crossing(draws_mean, draws_burden, *, level=0.05) -> float:
    """Where the one-sided lower bound reaches zero, from the same draws."""
    if not draws_burden:
        return float("nan")
    lo, hi = 0.0, 40.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        at = sorted(m - mid * b for m, b in zip(draws_mean, draws_burden, strict=False))
        bound = at[int(level * len(at))]
        if bound > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def replication(year_values: dict[str, list[float]]) -> dict:
    """The chance this cell comes back positive in a year it has not seen.

    Each calendar year is treated as one replication of the cell, and
    the same random-effects machinery P810 used across instruments is
    run across years. The number that matters is not the confidence
    interval on the years already measured but the prediction interval
    for the next one, which carries the spread between years as well as
    the noise inside them. A cell whose years agree replicates; a cell
    whose mean comes from one good year does not, however large that
    mean is.
    """
    eff, var = [], []
    for v in year_values.values():
        if len(v) < 40:
            continue
        sd = stdev(v)
        eff.append(mean(v))
        var.append(max(sd * sd / len(v), 1e-12))
    if len(eff) < 3:
        return {"years_used": len(eff), "replication_probability": None}
    m = random_effects(eff, var)
    return {
        "years_used": len(eff),
        "pooled_year_mean": round(m.mu, 6),
        "between_year_tau": round(m.tau, 6),
        "i_squared": round(m.i2, 4),
        "year_ci95": [round(m.ci95[0], 6), round(m.ci95[1], 6)],
        "next_year_prediction95": [
            round(m.prediction95[0], 6), round(m.prediction95[1], 6)],
        "replication_probability": round(m.p_next_positive, 4),
    }


def measure(trades: list, days: list[str], *, seed=SEED) -> dict:
    """Everything one cell reports, from its own trades."""
    g = [t.gross_r for t in trades]
    n = len(g)
    burden = [(t.entry / t.risk) / 1e4 for t in trades]  # R lost per bp of notional
    b = boot(g, burden, seed=seed)
    m = mean(g)
    wins = [x for x in g if x > 0]
    losses = [x for x in g if x <= 0]
    years: dict[str, list[float]] = {}
    for t, d in zip(trades, days, strict=False):
        years.setdefault(d[:4], []).append(t.gross_r)
    year_means = {y: mean(v) for y, v in sorted(years.items()) if len(v) >= 40}
    half = n // 2
    quarters = {
        "first half": mean(g[:half]),
        "second half": mean(g[half:]),
        "odd years": mean(v for y, vs in years.items() if int(y) % 2 for v in vs),
        "even years": mean(v for y, vs in years.items() if not int(y) % 2 for v in vs),
    }
    crossing = cost_crossing(m, mean(burden))
    bpb = mean(burden)
    repl = replication(years)
    # Monthly subtotals, kept so that the grid-wide permutation can flip
    # a whole month at once without walking the trades again.
    monthly: dict[str, list] = {}
    for t, d in zip(trades, days, strict=False):
        cell = monthly.setdefault(d[:7], [0.0, 0])
        cell[0] += t.gross_r
        cell[1] += 1
    return {
        "net_at_bps": {
            f"{c:g}": round(m - c * bpb, 6) for c in COST_RUNGS
        },
        "trades": n,
        "expectancy": round(m, 6),
        "ci95": [round(b["ci95"][0], 6), round(b["ci95"][1], 6)],
        "share_of_resamples_positive": round(b["share_positive"], 4),
        "win_rate": round(len(wins) / n, 4) if n else None,
        "payoff_ratio": round(mean(wins) / -mean(losses), 4) if wins and losses else None,
        "profit_factor": round(sum(wins) / -sum(losses), 4) if losses and sum(losses) else None,
        "target_rate": round(sum(1 for t in trades if t.exit_reason == "target") / n, 5),
        "close_rate": round(sum(1 for t in trades if t.exit_reason == "close") / n, 5),
        "median_stop_pct": round(
            sorted(t.stop_pct for t in trades)[n // 2] * 100, 5),
        "mean_bars_held": round(mean(t.bars_held for t in trades), 3),
        "years": len(year_means),
        "years_positive": sum(1 for v in year_means.values() if v > 0),
        "year_means": {y: round(v, 5) for y, v in year_means.items()},
        "subsamples": {k: round(v, 6) for k, v in quarters.items()},
        "subsamples_positive": sum(1 for v in quarters.values() if v > 0),
        "breakeven_bps": round(crossing, 4) if math.isfinite(crossing) else None,
        "breakeven_bps_lower_bound": round(
            lower_bound_crossing(b["draws_mean"], b["draws_burden"]), 4),
        "burden_per_bp": round(mean(burden), 6),
        "replication": repl,
        "replication_probability": repl.get("replication_probability"),
        "monthly": {k: [round(v[0], 6), v[1]] for k, v in sorted(monthly.items())},
    }


def cells_for(symbol: str, asset_class: str, market: str, round_the_clock: bool):
    """Every measurable cell for one instrument.

    Each timeframe is built from the coarsest cached base that divides
    it, so the five-, fifteen-, thirty- and sixty-minute cells all come
    off one five-minute fetch and only the one- and three-minute cells
    need their own.
    """
    bases: dict[int, list[tuple]] = {}
    windows_by: dict[tuple[int, str], dict] = {}
    anchors = list(tape.SESSIONS) if round_the_clock else ["new york"]
    years_wanted = tape.END_YEAR - tape.START_YEAR + 1
    out = []
    for size in tape.TIMEFRAMES:
        base = tape.base_for(size)
        # A cell is measured only on a base whose every year is cached.
        # A partial tape would still clear the trade minimum and would
        # then be compared against neighbours drawn on a longer window,
        # which is a comparison of eras and not of rule geometry.
        complete = tape.have(symbol, base) == years_wanted
        if base not in bases:
            bases[base] = tape.load(symbol, base) if complete else []
        rows = bases[base] if complete else []
        for anchor in anchors:
            key = (base, anchor)
            if key not in windows_by:
                windows_by[key] = (
                    orb.session_windows(rows, anchor) if rows else {}
                )
            windows = windows_by[key]
            days = sorted(windows)
            trades, kept_days, reasons = [], [], {}
            # The delay is measured on the sessions where both the rule
            # and its delayed twin place a trade, because a delay that
            # leaves a session unplaceable is a different loss from a
            # delay that leaves it worse, and averaging the two over
            # different sets of sessions would confuse them.
            paired: list[tuple[float, float]] = []
            unplaceable = 0
            for d in days:
                t = orb.run(windows[d], size, base)
                if isinstance(t, str):
                    reasons[t] = reasons.get(t, 0) + 1
                    continue
                trades.append(t)
                kept_days.append(d)
                dl = orb.run_delayed(windows[d], size, 1, base)
                if isinstance(dl, str):
                    unplaceable += 1
                else:
                    paired.append((t.gross_r, dl.gross_r))
            row = {
                "symbol": symbol,
                "asset_class": asset_class,
                "market": market,
                "session": anchor,
                "timeframe_minutes": size,
                "base_minutes": base,
                "sessions_seen": len(days),
                "placed": len(trades),
                "skipped": reasons,
                "window": [kept_days[0], kept_days[-1]] if kept_days else None,
                "base_years_cached": tape.have(symbol, base),
                "base_years_needed": years_wanted,
            }
            if not complete:
                row["measured"] = False
                row["uncovered_because"] = "tape incomplete at this base"
                out.append(row)
                continue
            if len(trades) < MIN_TRADES:
                row["uncovered_because"] = f"fewer than {MIN_TRADES} placed trades"
                row["measured"] = False
                out.append(row)
                continue
            row["measured"] = True
            row.update(measure(trades, kept_days, seed=SEED + size))
            base_paired = mean(p[0] for p in paired) if paired else None
            late_paired = mean(p[1] for p in paired) if paired else None
            row["delay_sessions_paired"] = len(paired)
            row["delay_sessions_unplaceable"] = unplaceable
            row["delay_baseline_on_paired"] = (
                round(base_paired, 6) if paired else None)
            row["delay_one_bar"] = round(late_paired, 6) if paired else None
            row["delay_retention"] = (
                round(late_paired / base_paired, 4)
                if paired and base_paired else None
            )
            row["delay_cost_r"] = (
                round(late_paired - base_paired, 6) if paired else None)
            row["trades_per_year"] = round(
                len(trades) / max(1, row.get("years", 1)), 1)
            out.append(row)
    return out
