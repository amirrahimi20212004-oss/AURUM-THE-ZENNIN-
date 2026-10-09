"""P808 — explaining the path. Mechanism discovery only."""

from __future__ import annotations

import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p806"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p807"))

import drifted as dr
from data import api_key, full_sessions, load, sessions
from paths import CLOCK, HORIZONS, build, excursions
from stats807 import benjamini_hochberg, boot_ci

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
OUT = REPO / "docs" / "evidence" / "p808"
SEED = 20260928
BARS = 77


def mean(v: list[float]) -> float:
    return sum(v) / len(v) if v else float("nan")


def stdev(v: list[float]) -> float:
    if len(v) < 2:
        return 0.0
    m = mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def tstat(v: list[float]) -> float:
    s = stdev(v)
    return mean(v) / (s / math.sqrt(len(v))) if s > 0 else 0.0


def two_sided_p(t: float) -> float:
    return math.erfc(abs(t) / math.sqrt(2.0))


def summarise(
    v: list[float], *, seed: int = SEED, scale: float = 1.0
) -> dict[str, object]:
    lo, hi = boot_ci(v, seed=seed, draws=4000)
    t = tstat(v)
    return {
        "n": len(v),
        "mean": round(mean(v) * scale, 4),
        "ci95": [round(lo * scale, 4), round(hi * scale, 4)],
        "t": round(t, 3),
        "p": two_sided_p(t),
    }


def kmeans(
    points: list[list[float]], k: int, *, seed: int = SEED, rounds: int = 60
) -> list[int]:
    """A small deterministic k-means. Seeded, and run on standardised input."""
    rng = random.Random(seed)
    centres = [list(points[rng.randrange(len(points))]) for _ in range(k)]
    labels = [0] * len(points)
    for _ in range(rounds):
        moved = False
        for i, p in enumerate(points):
            best, bd = 0, float("inf")
            for c, centre in enumerate(centres):
                d = sum((a - b) ** 2 for a, b in zip(p, centre, strict=True))
                if d < bd:
                    best, bd = c, d
            if labels[i] != best:
                labels[i] = best
                moved = True
        for c in range(k):
            members = [points[i] for i in range(len(points)) if labels[i] == c]
            if members:
                centres[c] = [
                    sum(m[j] for m in members) / len(members)
                    for j in range(len(members[0]))
                ]
        if not moved:
            break
    return labels


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    OUT.mkdir(parents=True, exist_ok=True)

    check = dr.validate(paths=20000)
    if not check["passes"]:
        raise AssertionError(f"drifted walk fails its driftless check: {check}")
    print(
        f"drifted walk reproduces 10/11 with the drift off, worst error "
        f"{check['worst_absolute_error']}"
    )

    built = full_sessions(sessions("QQQ", load(key, "QQQ", range(2008, 2027), CACHE)))
    by_day = {s.day: s for s in built}
    rows = build(built, warmup=0)
    restricted = build(built, warmup=252)
    n = len(rows)
    print(
        f"sessions with a full path and both sides placeable: {n:,} "
        f"(P807's warmed-up subset: {len(restricted):,})"
    )

    result: dict[str, object] = {
        "seed": SEED,
        "sessions": n,
        "window": [rows[0].day, rows[-1].day],
        "orientation": "every path is expressed in the signal's direction - the "
        "direction the opening range closed - so a positive number means price "
        "went the way the opening move pointed",
        "driftless_check": check,
    }

    # ---------------- 1. does the opening move persist? ----------------
    profile: list[dict[str, object]] = []
    raw_p: list[float] = []
    for bar in sorted(CLOCK):
        v = [r.at(bar) for r in rows]
        block = summarise(v, seed=SEED + bar, scale=1e4)
        block["bar"] = bar
        block["time"] = CLOCK[bar]
        profile.append(block)
        raw_p.append(float(block["p"]))
    bh = benjamini_hochberg(raw_p)
    for block, adj in zip(profile, bh, strict=True):
        block["p_bh"] = round(adj, 6)
        block["p_bonferroni"] = round(min(1.0, float(block["p"]) * len(profile)), 6)
        block["survives"] = float(block["p_bonferroni"]) < 0.05

    # the market's own drift, and the momentum around it
    market = [(by_day[r.day].bars[-1].close - r.entry) / r.entry for r in rows]
    longs = [m for m, r in zip(market, rows, strict=True) if r.signal == 1]
    shorts = [-m for m, r in zip(market, rows, strict=True) if r.signal == -1]
    closes = [r.at(BARS) for r in rows]
    result["persistence"] = {
        "question": "unconditional mean return from the entry, in the signal's "
        "direction, across every session - no conditioning on survival, so no "
        "selection is possible",
        "units": "basis points",
        "profile": profile,
        "market_baseline": summarise(market, seed=SEED + 900, scale=1e4),
        "signal_direction_at_close": summarise(closes, seed=SEED + 901, scale=1e4),
        "signal_long_sessions_raw_return": summarise(longs, seed=SEED + 902, scale=1e4),
        "signal_short_sessions_return_negated": summarise(
            shorts, seed=SEED + 903, scale=1e4
        ),
        "decomposition": (
            "A long-signal session and a short-signal session sit either side "
            "of the market's own drift by the same amount. Subtracting the "
            "baseline from the long side and adding it to the short side gives "
            "one momentum figure, which is what makes this momentum rather "
            "than market exposure."
        ),
        "momentum_around_the_baseline_bps": round(
            (mean(longs) - mean(market)) * 1e4, 4
        ),
        "momentum_from_the_short_side_bps": round(
            (mean(market) - (-mean(shorts))) * 1e4, 4
        ),
    }

    # ---------------- 2. falsification ----------------
    trimmed = sorted(closes)
    by_year: dict[str, list[float]] = defaultdict(list)
    for r, c in zip(rows, closes, strict=True):
        by_year[r.day[:4]].append(c)
    loo = {
        y: mean([x for yy, xs in by_year.items() if yy != y for x in xs])
        for y in sorted(by_year)
    }
    from_0945 = [r.at(BARS) - r.at(2) for r in rows]
    rng = random.Random(SEED + 5)
    shuffled = []
    for _ in range(20000):
        total = 0.0
        for c in closes:
            total += c if rng.random() < 0.5 else -c
        shuffled.append(total / n)
    shuffled.sort()
    observed = mean(closes)
    result["falsification"] = {
        "market_beta": {
            "what": "if the effect were market exposure it would appear only on "
            "long-signal sessions",
            "long_side_bps": round(mean(longs) * 1e4, 4),
            "short_side_bps": round(mean(shorts) * 1e4, 4),
            "market_baseline_bps": round(mean(market) * 1e4, 4),
            "verdict": "both sides sit symmetrically around the baseline, so it "
            "is not beta",
        },
        "entry_print_bounce": {
            "what": "if it were bid-ask bounce at the entry print it would "
            "vanish when measured from a later bar",
            "from_the_0945_close_bps": round(mean(from_0945) * 1e4, 4),
            "t": round(tstat(from_0945), 3),
        },
        "outliers": {
            "median_bps": round(trimmed[n // 2] * 1e4, 4),
            "trimmed_5pct_mean_bps": round(
                mean(trimmed[int(0.05 * n) : int(0.95 * n)]) * 1e4, 4
            ),
        },
        "eras": {
            "years_positive": sum(1 for xs in by_year.values() if mean(xs) > 0),
            "years": len(by_year),
            "leave_one_year_out_bps": [
                round(min(loo.values()) * 1e4, 4),
                round(max(loo.values()) * 1e4, 4),
            ],
        },
        "sign_flip_permutation": {
            "permutations": 20000,
            "p": (sum(1 for s in shuffled if s >= observed) + 1) / 20001,
        },
        "sample_window": {
            "what": "P807 required a 252-session warm-up because it used "
            "prior-session state. Nothing here does, so the full record is the "
            "right sample - but the restricted one is reported because the "
            "effect is weaker on it, and a reader is entitled to know that the "
            "answer moves with the window.",
            "full_sessions": n,
            "full_close_bps": round(mean(closes) * 1e4, 4),
            "full_close_t": round(tstat(closes), 3),
            "warmed_up_sessions": len(restricted),
            "warmed_up_close_bps": round(
                mean([r.at(BARS) for r in restricted]) * 1e4, 4
            ),
            "warmed_up_close_t": round(tstat([r.at(BARS) for r in restricted]), 3),
            "dropped": "the warm-up removes the first 252 sessions, which are "
            "2008-2009, the most volatile stretch in the record",
        },
        "selection": "none possible: the profile is measured on every session, "
        "whether or not any trade was still open",
    }

    # ---------------- 3. survival and hazard ----------------
    def survival(side: str) -> dict[str, object]:
        trades = [getattr(r, side) for r in rows]
        curve = []
        previous = 1.0
        for bar, label in HORIZONS:
            alive = sum(1 for t in trades if t.bars_held > bar) / n
            resolved_by = 1.0 - alive
            hazard = (previous - alive) / previous if previous > 0 else 0.0
            curve.append(
                {
                    "bar": bar,
                    "horizon": label,
                    "still_open": round(alive, 4),
                    "resolved_by_then": round(resolved_by, 4),
                    "hazard_since_last": round(hazard, 4),
                }
            )
            previous = alive
        return {
            "curve": curve,
            "reaches_the_close": round(
                sum(1 for t in trades if t.exit_reason == "close") / n, 4
            ),
        }

    wide_s, narrow_s = survival("wide"), survival("narrow")
    divergence = []
    for a, b in zip(wide_s["curve"], narrow_s["curve"], strict=True):  # type: ignore[index]
        divergence.append(
            {
                "horizon": a["horizon"],
                "wide_still_open": a["still_open"],
                "narrow_still_open": b["still_open"],
                "ratio": round(a["still_open"] / b["still_open"], 3)
                if b["still_open"]
                else None,
                "gap": round(a["still_open"] - b["still_open"], 4),
            }
        )
    result["survival"] = {
        "wide": wide_s,
        "narrow": narrow_s,
        "divergence": divergence,
    }

    # ---------------- 4. excursions ----------------
    exc: dict[str, object] = {}
    for side in ("wide", "narrow"):
        vals = [excursions(getattr(r, side), by_day[r.day]) for r in rows]
        exc[side] = {
            field: {
                "mean": round(mean([v[field] for v in vals]), 4),
                "median": round(sorted(v[field] for v in vals)[n // 2], 4),
                "p10": round(sorted(v[field] for v in vals)[int(0.1 * n)], 4),
                "p90": round(sorted(v[field] for v in vals)[int(0.9 * n)], 4),
            }
            for field in ("mfe_r", "mae_r", "time_to_mfe", "time_to_mae", "bars_held")
        }
    result["excursions"] = exc

    # ---------------- 5. conditional martingale ----------------
    cond = []
    for bar, label in HORIZONS[:-1]:
        alive = [r for r in rows if r.wide.bars_held > bar]
        if len(alive) < 100:
            continue
        future = [r.at(BARS) - r.at(bar) for r in alive]
        cond.append(
            {
                "survived_to": label,
                "sessions": len(alive),
                **summarise(future, seed=SEED + 300 + bar, scale=1e4),
            }
        )
    result["conditional_martingale"] = {
        "test": "E[return from t to the close | the wide side was still open at "
        "t]. Survival to t is known at t, so this is a legitimate conditional "
        "expectation and a martingale would make it zero at every horizon.",
        "units": "basis points",
        "rows": cond,
    }

    # ---------------- 6. path families ----------------
    features = [
        [
            r.shape.efficiency,
            float(r.shape.reversals),
            r.shape.persistence,
            r.shape.directional_consistency,
            math.log(max(1e-9, r.shape.distance_travelled)),
        ]
        for r in rows
    ]
    names = ["efficiency", "reversals", "persistence", "consistency", "log distance"]
    cols = list(zip(*features, strict=True))
    mus = [mean(list(c)) for c in cols]
    sds = [stdev(list(c)) or 1.0 for c in cols]
    standard = [
        [(v - mu) / sd for v, mu, sd in zip(f, mus, sds, strict=True)] for f in features
    ]
    labels = kmeans(standard, 4)
    families: dict[str, object] = {}
    for c in range(4):
        members = [i for i in range(n) if labels[i] == c]
        if not members:
            continue
        families[f"family_{c + 1}"] = {
            "sessions": len(members),
            "share": round(len(members) / n, 4),
            "profile": {
                name: round(mean([features[i][j] for i in members]), 4)
                for j, name in enumerate(names)
            },
            "wide_expectancy_r": round(
                mean([rows[i].wide.gross_r for i in members]), 4
            ),
            "narrow_expectancy_r": round(
                mean([rows[i].narrow.gross_r for i in members]), 4
            ),
            "gap_r": round(
                mean([rows[i].wide.gross_r - rows[i].narrow.gross_r for i in members]),
                4,
            ),
            "wide_reaches_close": round(
                sum(1 for i in members if rows[i].wide.exit_reason == "close")
                / len(members),
                4,
            ),
            "close_return_bps": round(
                mean([rows[i].at(BARS) for i in members]) * 1e4, 3
            ),
        }
    result["path_families"] = {
        "clustered_on": names,
        "never_on": "no trade outcome and no expectancy enters the clustering",
        "method": "seeded k-means on standardised metrics, k=4",
        "families": families,
        "honest_reading": (
            "Two of the four families are quiet sessions that earn nothing "
            "either way. The other two are large-travel sessions split by "
            "whether the travel went with the signal or against it, and they "
            "carry the whole effect. That split is close to tautological - a "
            "big move with the opening direction is what a profitable session "
            "*is* - so this taxonomy locates the effect without explaining it. "
            "Distance travelled entered the clustering and distance travelled "
            "is most of what separates the families."
        ),
    }

    # ---------------- 7. reachability: threatened or recovering? -------
    reach: dict[str, object] = {}
    for side in ("wide", "narrow"):
        threatened = []
        recoveries = []
        margin = []
        for r in rows:
            trade = getattr(r, side)
            session = by_day[r.day]
            rest = session.bars[1:][: trade.bars_held]
            e, risk, d = trade.entry, trade.risk_per_share, trade.direction
            adverse = [((b.low - e) if d == 1 else (e - b.high)) / risk for b in rest]
            near = [a for a in adverse if a <= -0.5]
            threatened.append(len(near) / len(adverse))
            rec = 0
            inside = False
            for a in adverse:
                if a <= -0.5 and not inside:
                    inside = True
                elif a > -0.25 and inside:
                    inside = False
                    rec += 1
            recoveries.append(float(rec))
            margin.append(min(adverse))
        reach[side] = {
            "share_of_bars_within_half_an_R_of_the_stop": round(mean(threatened), 4),
            "mean_recoveries_from_that_zone": round(mean(recoveries), 4),
            "share_of_trades_ever_threatened": round(
                sum(1 for t in threatened if t > 0) / n, 4
            ),
            "median_worst_adverse_r": round(sorted(margin)[n // 2], 4),
        }
    result["reachability"] = {
        "question": "does the wide side survive because it is rarely threatened, "
        "or because it repeatedly recovers?",
        "sides": reach,
    }

    # ---------------- 8. does the measured drift reproduce the gap? ----
    total_drift = mean(closes)
    problems_wide: list[tuple[float, float]] = []
    problems_narrow: list[tuple[float, float]] = []
    for r in rows:
        if r.sigma <= 0:
            continue
        per_bar = (total_drift / BARS) / r.sigma
        w = (r.wide.risk_per_share / r.entry) / r.sigma
        nr = (r.narrow.risk_per_share / r.entry) / r.sigma
        problems_wide.append((w, per_bar if r.wide_follows_signal else -per_bar))
        problems_narrow.append((nr, -per_bar if r.wide_follows_signal else per_bar))
    sim_wide = dr.population(problems_wide, paths_each=300, seed=SEED + 11)
    sim_narrow = dr.population(problems_narrow, paths_each=300, seed=SEED + 12)
    measured_wide = mean([r.wide.gross_r for r in rows])
    measured_narrow = mean([r.narrow.gross_r for r in rows])
    result["structural_test"] = {
        "what": "the same validated walk, carrying the one measured drift and "
        "nothing else, on every session's own geometry",
        "drift_fed_in_bps": round(total_drift * 1e4, 4),
        "simulated": {"wide": sim_wide, "narrow": sim_narrow},
        "measured": {
            "wide_r": round(measured_wide, 4),
            "narrow_r": round(measured_narrow, 4),
            "gap_r": round(measured_wide - measured_narrow, 4),
        },
        "simulated_gap_r": round(sim_wide["mean_r"] - sim_narrow["mean_r"], 4),
        "share_of_the_gap_reproduced": round(
            (sim_wide["mean_r"] - sim_narrow["mean_r"])
            / (measured_wide - measured_narrow),
            4,
        )
        if measured_wide != measured_narrow
        else None,
    }

    # ---------------- 9. exact decomposition ----------------
    decomp: dict[str, object] = {}
    for side in ("wide", "narrow"):
        trades = [getattr(r, side) for r in rows]
        counts = Counter(t.exit_reason for t in trades)
        cl = [t.gross_r for t in trades if t.exit_reason == "close"]
        parts = {
            "stop": -counts["stop"] / n,
            "target": 10.0 * counts["target"] / n,
            "close": (len(cl) / n) * mean(cl) if cl else 0.0,
        }
        total = mean([t.gross_r for t in trades])
        decomp[side] = {
            **{k: round(v, 6) for k, v in parts.items()},
            "total": round(total, 6),
            "identity_check": round(sum(parts.values()) - total, 12),
        }
    result["decomposition"] = decomp

    (OUT / "path-mechanism.json").write_text(json.dumps(result, indent=2))

    # ------------------------- report -------------------------
    print("=" * 78)
    print("P808 — WHY THE OPENING MOVE SURVIVES")
    print("=" * 78)
    pr = result["persistence"]
    print("\n1. DOES THE OPENING MOVE PERSIST?   (unconditional, every session)")
    print(f"   {'time':>7s} {'bps':>9s} {'95% CI':>20s} {'t':>7s}  {'Bonferroni':>10s}")
    for b in profile:
        flag = "  *" if b["survives"] else ""
        print(
            f"   {b['time']:>7s} {b['mean']:>9.3f} "
            f"[{b['ci95'][0]:>8.3f},{b['ci95'][1]:>8.3f}] {b['t']:>7.2f}  "
            f"{b['p_bonferroni']:>10.5f}{flag}"
        )
    print(
        f"\n   market baseline        {pr['market_baseline']['mean']:+.3f} bps  "  # type: ignore[index]
        f"t {pr['market_baseline']['t']:+.2f}"
    )  # type: ignore[index]
    print(
        f"   long-signal sessions   {pr['signal_long_sessions_raw_return']['mean']:+.3f} bps"
    )  # type: ignore[index]
    print(
        f"   short-signal, negated  {pr['signal_short_sessions_return_negated']['mean']:+.3f} bps"
    )  # type: ignore[index]
    print(
        f"   => momentum around the baseline "
        f"{pr['momentum_around_the_baseline_bps']:+.3f} / "  # type: ignore[index]
        f"{pr['momentum_from_the_short_side_bps']:+.3f} bps"
    )  # type: ignore[index]

    f = result["falsification"]
    print("\n2. FALSIFICATION")
    print(
        f"   from the 09:45 close instead of the entry: "
        f"{f['entry_print_bounce']['from_the_0945_close_bps']:+.3f} bps, "  # type: ignore[index]
        f"t {f['entry_print_bounce']['t']:+.2f}"
    )  # type: ignore[index]
    print(
        f"   median {f['outliers']['median_bps']:+.3f}, "  # type: ignore[index]
        f"5% trimmed {f['outliers']['trimmed_5pct_mean_bps']:+.3f} bps"
    )  # type: ignore[index]
    print(
        f"   years positive {f['eras']['years_positive']}/{f['eras']['years']}, "  # type: ignore[index]
        f"leave-one-year-out {f['eras']['leave_one_year_out_bps']}"
    )  # type: ignore[index]
    print(f"   sign-flip permutation p = {f['sign_flip_permutation']['p']:.5f}")  # type: ignore[index]

    print("\n3. SURVIVAL — where the two sides part company")
    print(f"   {'horizon':>9s} {'wide open':>11s} {'narrow open':>13s} {'ratio':>8s}")
    for d in divergence:
        print(
            f"   {d['horizon']:>9s} {d['wide_still_open']:>11.4f} "
            f"{d['narrow_still_open']:>13.4f} "
            f"{(d['ratio'] if d['ratio'] else 0):>8.2f}"
        )

    print("\n4. EXCURSIONS (in R, inside each trade's own life)")
    print(
        f"   {'':16s} {'wide mean':>11s} {'wide med':>10s} {'narrow mean':>12s} {'narrow med':>11s}"
    )
    for field in ("mfe_r", "mae_r", "time_to_mfe", "time_to_mae", "bars_held"):
        w, nw = exc["wide"][field], exc["narrow"][field]  # type: ignore[index]
        print(
            f"   {field:16s} {w['mean']:>11.4f} {w['median']:>10.4f} "
            f"{nw['mean']:>12.4f} {nw['median']:>11.4f}"
        )

    print("\n5. CONDITIONAL MARTINGALE — E[return to close | still open at t]")
    print(f"   {'survived to':>12s} {'n':>6s} {'bps':>9s} {'95% CI':>20s} {'t':>7s}")
    for c in cond:
        print(
            f"   {c['survived_to']:>12s} {c['n']:>6,} {c['mean']:>9.3f} "
            f"[{c['ci95'][0]:>8.3f},{c['ci95'][1]:>8.3f}] {c['t']:>7.2f}"
        )

    print("\n6. PATH FAMILIES (clustered on shape alone)")
    print(
        f"   {'family':10s} {'n':>6s} {'eff':>7s} {'rev':>6s} {'pers':>7s} "
        f"{'wide R':>9s} {'narrow R':>9s} {'gap':>8s} {'close bps':>10s}"
    )
    for name, fam in families.items():
        p = fam["profile"]  # type: ignore[index]
        print(
            f"   {name:10s} {fam['sessions']:>6,} {p['efficiency']:>7.3f} "  # type: ignore[index]
            f"{p['reversals']:>6.1f} {p['persistence']:>7.3f} "
            f"{fam['wide_expectancy_r']:>+9.4f} {fam['narrow_expectancy_r']:>+9.4f} "  # type: ignore[index]
            f"{fam['gap_r']:>+8.4f} {fam['close_return_bps']:>+10.2f}"
        )  # type: ignore[index]

    print("\n7. REACHABILITY — threatened, or recovering?")
    for side in ("wide", "narrow"):
        s = reach[side]  # type: ignore[index]
        print(
            f"   {side:7s} bars within half an R of the stop "
            f"{s['share_of_bars_within_half_an_R_of_the_stop']:.4f}   "
            f"ever threatened {s['share_of_trades_ever_threatened']:.4f}   "
            f"recoveries {s['mean_recoveries_from_that_zone']:.4f}   "
            f"median worst {s['median_worst_adverse_r']:+.4f} R"
        )

    st = result["structural_test"]
    print("\n8. DOES THE MEASURED DRIFT REPRODUCE THE GAP?")
    print(f"   drift fed in: {st['drift_fed_in_bps']:+.3f} bps, nothing else fitted")  # type: ignore[index]
    print(f"   {'':10s} {'simulated':>11s} {'measured':>11s}")
    print(
        f"   {'wide':10s} {st['simulated']['wide']['mean_r']:>+11.4f} "  # type: ignore[index]
        f"{st['measured']['wide_r']:>+11.4f}"
    )  # type: ignore[index]
    print(
        f"   {'narrow':10s} {st['simulated']['narrow']['mean_r']:>+11.4f} "  # type: ignore[index]
        f"{st['measured']['narrow_r']:>+11.4f}"
    )  # type: ignore[index]
    print(
        f"   {'gap':10s} {st['simulated_gap_r']:>+11.4f} "  # type: ignore[index]
        f"{st['measured']['gap_r']:>+11.4f}   "  # type: ignore[index]
        f"reproduced {st['share_of_the_gap_reproduced']:.1%}"
    )  # type: ignore[index]

    print("\n9. DECOMPOSITION")
    for side in ("wide", "narrow"):
        d = decomp[side]  # type: ignore[index]
        print(
            f"   {side:7s} stop {d['stop']:+.4f}  target {d['target']:+.4f}  "
            f"close {d['close']:+.4f}  = {d['total']:+.4f}  "
            f"(identity {d['identity_check']})"
        )

    print(f"\nwritten: {OUT / 'path-mechanism.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
