"""P810 — durability assessment of a frozen rule. No optimisation."""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

import edge as ed
import meta as mt
import stability as st
from data import api_key, full_sessions, load, sessions
from delay import run_delayed

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p810"
SEED = 20260930
PRIMARY = "QQQ"  # the paper's own instrument, and P804 through P809's


def block(values: list[float], **kw) -> dict:
    return ed.describe(values, **kw)


def year_effects(rows, value):
    """Per-year expectancy and its sampling variance, for the meta-model."""
    by = st.buckets(rows, lambda r: r.year)
    ys, eff, var, ns = [], [], [], []
    for y, g in by.items():
        v = [value(r) for r in g]
        if len(v) < 30:
            continue
        s = st.stdev(v)
        ys.append(int(y))
        eff.append(st.mean(v))
        var.append(s * s / len(v))
        ns.append(len(v))
    return ys, eff, var, ns


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {"seed": SEED}

    print("building the panel", flush=True)
    rows = ed.build_cached()
    have = sorted({r.symbol for r in rows})
    print(f"  {len(rows):,} trades across {len(have)} instruments: {' '.join(have)}", flush=True)
    q = [r for r in rows if r.symbol == PRIMARY]
    result["panel"] = {
        "instruments": have,
        "trades": len(rows),
        "primary": PRIMARY,
        "primary_trades": len(q),
        "window": [rows[0].day, rows[-1].day],
        "note": (
            "The strategy is P804's reconstruction of the published rule, "
            "unchanged. Nine instruments are added here that had no part in "
            "P804 through P809."
        ),
    }

    gross = lambda r: r.gross_r  # noqa: E731
    paper = lambda r: r.net_r_per_share(ed.PAPER_COST)  # noqa: E731

    # ---------------- 1. the edge, at the start ------------------------
    result["headline"] = {
        "primary_gross": block([gross(r) for r in q]),
        "primary_at_paper_cost": block([paper(r) for r in q]),
        "pooled_gross": block([gross(r) for r in rows]),
        "pooled_at_paper_cost": block([paper(r) for r in rows]),
    }
    print(f"  {PRIMARY} gross {result['headline']['primary_gross']['mean']:+.4f}  "
          f"pooled gross {result['headline']['pooled_gross']['mean']:+.4f}", flush=True)

    # ---------------- 2. time stability --------------------------------
    print("time stability", flush=True)
    time_block: dict[str, object] = {}
    for label, value in (("gross", gross), ("at_paper_cost", paper)):
        dates = [r.day for r in q]
        vals = [value(r) for r in q]
        annual = []
        for y, g in st.buckets(q, lambda r: r.year).items():
            v = [value(r) for r in g]
            lo, hi = st.boot_ci(v, seed=SEED + int(y))
            annual.append({"year": y, "trades": len(v), "mean": round(st.mean(v), 6),
                           "ci95": [round(lo, 6), round(hi, 6)]})
        quarterly = [
            {"quarter": k, "trades": len(g), "mean": round(st.mean([value(r) for r in g]), 6)}
            for k, g in st.buckets(q, lambda r: r.quarter).items()
        ]
        time_block[label] = {
            "annual": annual,
            "years_positive": sum(1 for a in annual if a["mean"] > 0),
            "years": len(annual),
            "quarterly": quarterly,
            "quarters_positive": sum(1 for x in quarterly if x["mean"] > 0),
            "quarters": len(quarterly),
            "rolling_3m": st.rolling(dates, vals, 3),
            "rolling_6m": st.rolling(dates, vals, 6),
            "rolling_12m": st.rolling(dates, vals, 12),
            "expanding": st.expanding(dates, vals),
        }
        for w in (3, 6, 12):
            r = time_block[label][f"rolling_{w}m"]
            m = [x["mean"] for x in r]
            time_block[label][f"rolling_{w}m_summary"] = {
                "windows": len(r),
                "share_positive": round(sum(1 for x in m if x > 0) / len(m), 4) if m else None,
                "mean": round(st.mean(m), 6) if m else None,
                "sd": round(st.stdev(m), 6) if m else None,
                "worst": round(min(m), 6) if m else None,
                "best": round(max(m), 6) if m else None,
            }
    result["time_stability"] = time_block

    # ---------------- 3. decay and structural breaks --------------------
    print("decay and change points", flush=True)
    decay: dict[str, object] = {}
    for label, value in (("gross", gross), ("at_paper_cost", paper)):
        vals = [value(r) for r in q]
        times = [r.year + (int(r.day[5:7]) - 1) / 12.0 for r in q]
        decay[label] = {
            "trend": st.trend(times, vals, seed=SEED, perms=4000),
            "change_point": st.cusum_change_point(vals, seed=SEED, perms=4000),
        }
    decay["note"] = (
        "The trend test is a least-squares slope on per-trade R against "
        "calendar time, with a permutation null on the slope. The change "
        "point is the largest departure of the running mean, with a "
        "permutation null on the maximum. Both are distribution-free."
    )
    result["decay"] = decay

    # ---------------- 4. regime stability ------------------------------
    print("regimes", flush=True)
    def regime_of(r):
        out = []
        out.append("high volatility" if r.trailing_vol > r.trailing_vol_median
                   else "low volatility")
        out.append("above trend" if r.above_trend else "below trend")
        if math.isfinite(r.trailing_vol_p90) and r.trailing_vol > r.trailing_vol_p90:
            out.append("crisis")
        else:
            out.append("non-crisis")
        if math.isfinite(r.range_vs_trailing):
            out.append("range expansion" if r.range_vs_trailing > 1.0
                       else "range compression")
        return out

    reg: dict[str, object] = {}
    for label, value in (("gross", gross), ("at_paper_cost", paper)):
        tags: dict[str, list] = {}
        for r in q:
            for t in regime_of(r):
                tags.setdefault(t, []).append(r)
        entry = {}
        for t, g in sorted(tags.items()):
            v = [value(r) for r in g]
            d = block(v, seed=SEED + len(t))
            d["survival_to_close"] = round(
                sum(1 for r in g if r.exit_reason == "close") / len(g), 4)
            d["target_rate"] = round(
                sum(1 for r in g if r.exit_reason == "target") / len(g), 4)
            entry[t] = d
        reg[label] = entry
    reg["definitions"] = {
        "high volatility": "trailing 20-session realised vol above its own trailing "
                           "252-session median - causal, known before the open",
        "crisis": "trailing 20-session vol above its own trailing 252-session 90th "
                  "percentile - causal",
        "above trend": "the prior close above the trailing 200-session mean - causal",
        "range expansion": "today's opening range wider than the trailing 60-session "
                           "median opening range - known at 09:35",
    }
    result["regimes"] = reg

    # ---------------- 5. instrument stability --------------------------
    print("instruments", flush=True)
    per_symbol = {}
    for sym, g in st.buckets(rows, lambda r: r.symbol).items():
        cls = g[0].asset_class
        d_gross = block([gross(r) for r in g], seed=SEED + len(sym))
        d_paper = block([paper(r) for r in g], seed=SEED + len(sym) + 1)
        per_symbol[sym] = {
            "asset_class": cls,
            "window": [g[0].day, g[-1].day],
            "median_stop_pct": round(sorted(r.stop_pct for r in g)[len(g) // 2] * 100, 4),
            "median_price": round(sorted(r.entry for r in g)[len(g) // 2], 2),
            "gross": d_gross,
            "at_paper_cost": d_paper,
        }
    eff = [per_symbol[s]["gross"]["mean"] for s in per_symbol]
    var = [per_symbol[s]["gross"]["se"] ** 2 for s in per_symbol]
    across = mt.random_effects(eff, var)
    result["instruments"] = {
        "per_symbol": per_symbol,
        "positive": sum(1 for s in per_symbol if per_symbol[s]["gross"]["mean"] > 0),
        "count": len(per_symbol),
        "significant_at_95": sum(
            1 for s in per_symbol if per_symbol[s]["gross"]["ci95"][0] > 0),
        "random_effects_gross": across.to_dict(),
        "note": (
            "Not pooled. Each instrument is the same frozen rule on a "
            "different tape. The random-effects model treats the fifteen as "
            "draws from a population of markets and asks what a sixteenth "
            "would return."
        ),
    }
    print(f"  {result['instruments']['positive']}/{result['instruments']['count']} positive; "
          f"tau {across.tau:.4f}; P(new market positive) {across.p_next_positive:.3f}",
          flush=True)

    # ---------------- 6. replication -----------------------------------
    print("replication", flush=True)
    ys, ye, yv, _yn = year_effects(q, gross)
    over_years = mt.random_effects(ye, yv)
    ordered = sorted(q, key=lambda r: r.day)
    half = len(ordered) // 2
    odd = [r for r in q if r.year % 2 == 1]
    even = [r for r in q if r.year % 2 == 0]
    loo = {}
    for y in ys:
        rest = [gross(r) for r in q if r.year != y]
        loo[str(y)] = round(st.mean(rest), 6)
    if len(set(loo.values())) < 2:
        raise AssertionError("leave-one-year-out dropped nothing")
    lto = []
    for i in range(len(ys) - 1):
        drop = {ys[i], ys[i + 1]}
        rest = [gross(r) for r in q if r.year not in drop]
        lto.append({"dropped": sorted(drop), "mean": round(st.mean(rest), 6)})
    rng = random.Random(SEED)
    vals = [gross(r) for r in q]
    boot = sorted(st.mean(rng.choices(vals, k=len(vals))) for _ in range(4000))
    result["replication"] = {
        "random_effects_over_years": over_years.to_dict(),
        "split_half_first": block([gross(r) for r in ordered[:half]], seed=SEED + 2),
        "split_half_second": block([gross(r) for r in ordered[half:]], seed=SEED + 3),
        "odd_years": block([gross(r) for r in odd], seed=SEED + 4),
        "even_years": block([gross(r) for r in even], seed=SEED + 5),
        "leave_one_year_out": {"values": loo, "min": min(loo.values()), "max": max(loo.values())},
        "leave_two_years_out": {
            "n": len(lto),
            "min": min(x["mean"] for x in lto),
            "max": max(x["mean"] for x in lto),
            "worst_pair": min(lto, key=lambda x: x["mean"]),
        },
        "bootstrap_share_positive": round(sum(1 for b in boot if b > 0) / len(boot), 4),
        "bootstrap_ci95": [round(boot[100], 6), round(boot[3899], 6)],
    }

    # ---------------- 7. concentration ---------------------------------
    print("concentration", flush=True)
    year_totals = {y: sum(gross(r) for r in g)
                   for y, g in st.buckets(q, lambda r: r.year).items()}
    tot = sum(year_totals.values())
    ranked_years = sorted(year_totals.items(), key=lambda kv: -kv[1])
    result["concentration"] = {
        "by_trade": st.concentration(vals),
        "by_year": {
            "total_r": round(tot, 4),
            "best_year_share": round(ranked_years[0][1] / tot, 4) if tot else None,
            "top_3_years_share": round(sum(v for _, v in ranked_years[:3]) / tot, 4)
            if tot else None,
            "years_needed_for_half": next(
                (i + 1 for i in range(len(ranked_years))
                 if sum(v for _, v in ranked_years[:i + 1]) >= 0.5 * tot), None),
            "ranked": [{"year": y, "total_r": round(v, 3)} for y, v in ranked_years],
        },
    }

    # ---------------- 8. cost robustness -------------------------------
    print("cost", flush=True)
    per_share_grid = [round(x * 0.0005, 5) for x in range(61)]
    bps_grid = [round(x * 0.25, 3) for x in range(81)]
    cost: dict[str, object] = {}
    for scope, sel in (("primary", q), ("pooled", rows)):
        g = [r.gross_r for r in sel]
        per_share_burden = [1.0 / r.risk_per_share for r in sel]
        bps_burden = [(r.entry / r.risk_per_share) / 1e4 for r in sel]
        draws = 2000 if len(sel) <= 10000 else 800
        ladder_s = st.cost_ladder(g, per_share_burden, per_share_grid,
                                  seed=SEED, draws=draws)
        ladder_b = st.cost_ladder(g, bps_burden, bps_grid,
                                  seed=SEED + 1, draws=draws)
        cost[scope] = {
            "per_share_round_trip_usd": ladder_s,
            "basis_points_round_trip": ladder_b,
            "breakeven_per_share_usd": st.crossing(ladder_s, "mean"),
            "breakeven_bps": st.crossing(ladder_b, "mean"),
            "lower_bound_crossing_per_share_usd": st.crossing(ladder_s, "one_sided_lower_95"),
            "lower_bound_crossing_bps": st.crossing(ladder_b, "one_sided_lower_95"),
        }
    cost["reference_rungs"] = {
        "paper_commission": ed.PAPER_COST,
        "penny_spread": ed.SPREAD_COST,
        "spread_plus_stop_slippage": ed.REALISTIC_COST,
    }
    result["costs"] = cost
    print(f"  {PRIMARY} breakeven "
          f"${cost['primary']['breakeven_per_share_usd']} per share / "
          f"{cost['primary']['breakeven_bps']} bps", flush=True)

    # ---------------- 9. execution delay -------------------------------
    print("execution delay", flush=True)
    key = api_key(ed.REPO / "apps" / "core" / ".env")
    raw = load(key, PRIMARY, ed.YEARS, ed.CACHE)
    built = full_sessions(sessions(PRIMARY, raw), expected=ed.BARS_PER_SESSION)
    days = {r.day for r in q}
    delay_rows = []
    for late in (0, 1, 2, 3):
        out, unplaceable = [], 0
        for s in built:
            if s.day not in days:
                continue
            t = run_delayed(s, late)
            if isinstance(t, str):
                unplaceable += 1
                continue
            out.append(t)
        v = [t["gross_r"] for t in out]
        vp = [t["gross_r"] - ed.PAPER_COST / t["risk_per_share"] for t in out]
        d = block(v, seed=SEED + late)
        d["bars_late"] = late
        d["minutes_late"] = late * 5
        d["unplaceable"] = unplaceable
        d["placeable"] = len(out)
        d["at_paper_cost"] = round(st.mean(vp), 6)
        d["median_stop_pct"] = round(
            sorted(t["risk_per_share"] / t["entry"] for t in out)[len(out) // 2] * 100, 4)
        delay_rows.append(d)
    result["execution_delay"] = {
        "rows": delay_rows,
        "note": (
            "The stop stays where the rule puts it, at the opening range "
            "extreme, so a later entry is a different distance from it. That "
            "is what delay does to this rule: it changes the risk, not just "
            "the fill."
        ),
    }
    print("  " + "  ".join(f"+{d['bars_late']}bar {d['mean']:+.4f}" for d in delay_rows),
          flush=True)

    (OUT / "durability.json").write_text(json.dumps(result, indent=2))
    print("written", OUT / "durability.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
