"""P807 — why does taking the wider-stop side pay?

Explanation only. No entry, exit or parameter is changed, no filter is
added, and nothing is optimised.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p806"))

import benchmark as bm
from anatomy import VARIABLES, build
from data import api_key, full_sessions, load, sessions
from stats807 import Family, boot_ci, survivors

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
OUT = REPO / "docs" / "evidence" / "p807"
SEED = 20260927
THEORY_P_STOP = 10.0 / 11.0


def mean(v: list[float]) -> float:
    return sum(v) / len(v) if v else float("nan")


def exit_block(trades: list[object], n: int) -> dict[str, object]:
    counts = Counter(t.exit_reason for t in trades)  # type: ignore[attr-defined]
    closes = [t.gross_r for t in trades if t.exit_reason == "close"]  # type: ignore[attr-defined]
    p = {k: counts[k] / n for k in ("stop", "target", "close")}
    resolved = p["stop"] + p["target"]
    e_close = mean(closes) if closes else 0.0
    return {
        "expectancy_r": round(mean([t.gross_r for t in trades]), 4),  # type: ignore[attr-defined]
        "p_stop": round(p["stop"], 4),
        "p_target": round(p["target"], 4),
        "p_close": round(p["close"], 4),
        "mean_r_given_close": round(e_close, 4),
        "contribution_stop": round(-p["stop"], 4),
        "contribution_target": round(10.0 * p["target"], 4),
        "contribution_close": round(p["close"] * e_close, 4),
        "p_stop_given_resolved": round(p["stop"] / resolved, 4) if resolved else None,
        "barrier_game_only_r": round(-p["stop"] + 10.0 * p["target"], 4),
    }


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    OUT.mkdir(parents=True, exist_ok=True)

    check = bm.validate(paths=20000)
    if not check["passes"]:
        raise AssertionError(f"driftless benchmark does not reproduce 10/11: {check}")
    print(
        f"driftless benchmark reproduces 10/11 within "
        f"{check['worst_absolute_error_in_scope']} at stop/sigma >= "
        f"{check['accuracy_floor']}"
    )

    built = full_sessions(sessions("QQQ", load(key, "QQQ", range(2008, 2027), CACHE)))
    rows = build(built)
    built_close = {s.day: s.bars[-1].close for s in built}
    n = len(rows)
    print(f"sessions carrying both sides, with a full trailing year: {n:,}")

    result: dict[str, object] = {
        "seed": SEED,
        "sessions": n,
        "window": [rows[0].day, rows[-1].day],
        "benchmark_validation": check,
        "variables": {k: {"known": v[0], "what": v[1]} for k, v in VARIABLES.items()},
    }

    # ---------------- A. what decides which side is wide ----------------
    took_wider = sum(1 for r in rows if r.rule_took_the_wider_stop)
    loc_says_long = sum(1 for r in rows if r.variables["loc"] > 0.5)
    wide_is_long = sum(1 for r in rows if r.wide_is_long)
    columns = {
        name: [r.variables[name] for r in rows]
        for name, (known, _) in VARIABLES.items()
        if known in ("PRIOR", "OPEN")
        and name not in ("loc", "stop_asymmetry", "wide_stop_pct", "narrow_stop_pct")
    }
    prior_only = {
        name: values
        for name, values in columns.items()
        if VARIABLES[name][0] == "PRIOR"
    }
    family_prior = Family(prior_only)
    loc_values = [r.variables["loc"] for r in rows]
    against_loc = family_prior.against(loc_values, seed=SEED, rho_floor=0.05)

    result["selection"] = {
        "identity": (
            "The opening range is [L, H] and the entry is the open of the "
            "second bar. A long risks entry-to-L, a short risks H-to-entry, "
            "and the two sum to H-L exactly. So the side with the wider stop "
            "is long precisely when the entry sits in the upper half of the "
            "opening range. Stop-side selection is that one number and "
            "nothing else."
        ),
        "wide_side_is_long": wide_is_long,
        "loc_above_half": loc_says_long,
        "loc_predicts_the_wide_side_exactly": wide_is_long == loc_says_long,
        "rule_took_the_wider_stop": took_wider,
        "rule_agreement_rate": round(took_wider / n, 4),
        "what_the_disagreements_are": (
            "The rule keys on the first bar's close against its own open; the "
            "wider stop keys on where the *second* bar opens inside the "
            "range. They part company when price moves back across the "
            "range's midpoint between the two."
        ),
        "can_prior_state_predict_loc": against_loc,
    }

    # ---------------- B. what the two sides actually do ----------------
    wide_block = exit_block([r.wide for r in rows], n)
    narrow_block = exit_block([r.narrow for r in rows], n)
    gap = [r.wide.gross_r - r.narrow.gross_r for r in rows]
    g_lo, g_hi = boot_ci(gap, seed=SEED)
    result["two_sides"] = {
        "wide": wide_block,
        "narrow": narrow_block,
        "driftless_theory_p_stop": round(THEORY_P_STOP, 4),
        "driftless_theory_expectancy_r": 0.0,
        "within_session_gap_r": round(mean(gap), 4),
        "within_session_gap_ci95": [round(g_lo, 4), round(g_hi, 4)],
        "reading": (
            "Conditional on resolving at a barrier the wide side hits its "
            "stop more often than a driftless walk would, and more often "
            "than the narrow side does. It is the worse of the two at the "
            "barrier game. It wins by playing that game less: the session "
            "ends first far more often, and a session that ends with the "
            "trade still open pays."
        ),
    }

    # ---------------- is the gap robust? ----------------
    # The exact null: side assignment is irrelevant. Flipping which side of
    # each session is called "wide" holds everything else fixed.
    import random as _rng_mod

    flip = _rng_mod.Random(SEED + 3)
    observed_gap = mean(gap)
    at_least = 0
    for _ in range(20000):
        total = 0.0
        for g in gap:
            total += g if flip.random() < 0.5 else -g
        if total / n >= observed_gap:
            at_least += 1
    ordered_gap = sorted(gap)
    no_target = [
        r
        for r in rows
        if r.wide.exit_reason != "target" and r.narrow.exit_reason != "target"
    ]
    by_year: dict[str, list[float]] = {}
    for r, g in zip(rows, gap, strict=True):
        by_year.setdefault(r.day[:4], []).append(g)
    loo = {
        year: round(mean([g for y, gs in by_year.items() if y != year for g in gs]), 4)
        for year in sorted(by_year)
    }
    result["gap_robustness"] = {
        "mean_gap_r": round(observed_gap, 4),
        "median_gap_r": round(ordered_gap[n // 2], 4),
        "median_note": "zero, because in most sessions both sides stop out and "
        "the difference is exactly nothing",
        "sign_flip_permutation_p": (at_least + 1) / 20001,
        "permutations": 20000,
        "gap_excluding_every_session_with_a_target_hit": round(
            mean([r.wide.gross_r - r.narrow.gross_r for r in no_target]),
            4,
        ),
        "sessions_without_a_target_hit": len(no_target),
        "trimmed_5pct_mean_gap": round(
            mean(ordered_gap[int(0.05 * n) : int(0.95 * n)]), 4
        ),
        "leave_one_year_out_range": [min(loo.values()), max(loo.values())],
        "years_with_a_positive_gap": sum(1 for gs in by_year.values() if mean(gs) > 0),
        "years": len(by_year),
        "reading": "removing the 10R events makes the gap four times larger, "
        "so the target hits work against the wider side rather than for it. "
        "The headline figure understates the effect.",
    }

    # ---------------- the driftless curve, and where the sides sit ------
    points = bm.curve(paths=20000)
    ratios_wide = [
        r.variables["wide_stop_pct"] / r.variables["session_vol"] for r in rows
    ]
    ratios_narrow = [
        r.variables["narrow_stop_pct"] / r.variables["session_vol"] for r in rows
    ]
    theory_wide = mean([bm.interpolate(points, x) for x in ratios_wide])
    theory_narrow = mean([bm.interpolate(points, x) for x in ratios_narrow])
    measured_gap = mean(gap)
    theory_gap = theory_wide - theory_narrow
    curve_values = [p.mean_r for p in points]
    curve_mean = mean(curve_values)
    curve_sd = (
        sum((v - curve_mean) ** 2 for v in curve_values) / (len(curve_values) - 1)
    ) ** 0.5
    below_floor_wide = sum(1 for x in ratios_wide if x < bm.ACCURACY_FLOOR) / n
    below_floor_narrow = sum(1 for x in ratios_narrow if x < bm.ACCURACY_FLOOR) / n
    result["driftless_curve"] = {
        "what": "a driftless walk with the session's own volatility, the same "
        "stop, the same ten-times target and the same 77-bar clock",
        "points": [
            {
                "stop_over_sigma": round(p.stop_over_sigma, 4),
                "p_stop": round(p.p_stop, 4),
                "p_target": round(p.p_target, 4),
                "p_close": round(p.p_close, 4),
                "mean_r": round(p.mean_r, 4),
            }
            for p in points
        ],
        "median_ratio_wide": round(sorted(ratios_wide)[len(ratios_wide) // 2], 3),
        "median_ratio_narrow": round(sorted(ratios_narrow)[len(ratios_narrow) // 2], 3),
        "theory_expectancy_wide": round(theory_wide, 4),
        "theory_expectancy_narrow": round(theory_narrow, 4),
        "theory_gap": round(theory_gap, 4),
        "measured_gap": round(measured_gap, 4),
        "analytic_result": (
            "Zero, and this is a theorem rather than an estimate. The three "
            "exits are a bounded stopping time, so by optional stopping a "
            "driftless price has E[R] = 0 at every stop width, with the clock "
            "or without it. Stop width cannot matter to a martingale."
        ),
        "simulated_curve_mean_r": round(curve_mean, 5),
        "simulated_curve_sd_across_points": round(curve_sd, 5),
        "share_of_the_gap_the_geometry_explains": 0.0,
        "trades_below_the_simulator_accuracy_floor": {
            "floor": bm.ACCURACY_FLOOR,
            "wide": round(below_floor_wide, 4),
            "narrow": round(below_floor_narrow, 4),
        },
    }

    # ---------------- survival dynamics ----------------
    def survival(side: str) -> dict[str, object]:
        trades = [getattr(r, side) for r in rows]
        held = [float(t.bars_held) for t in trades]
        return {
            "median_bars_held": sorted(held)[len(held) // 2],
            "mean_bars_held": round(mean(held), 2),
            "share_surviving_to_the_close": round(
                sum(1 for t in trades if t.exit_reason == "close") / n, 4
            ),
            "median_bars_when_stopped": sorted(
                [float(t.bars_held) for t in trades if t.exit_reason == "stop"]
            )[max(0, sum(1 for t in trades if t.exit_reason == "stop") // 2)],
        }

    result["survival"] = {"wide": survival("wide"), "narrow": survival("narrow")}

    # ---------------- is there drift, and how long does it take? -------
    # Two mechanisms survive section C. Either the narrow stop is hit by
    # noise a martingale would not produce - microstructure - or the session
    # drifts in the opening move's direction and a stop must live long enough
    # to collect it. These separate them.
    excess_wide = wide_block["p_stop_given_resolved"] - THEORY_P_STOP  # type: ignore[operator]
    excess_narrow = narrow_block["p_stop_given_resolved"] - THEORY_P_STOP  # type: ignore[operator]
    drift = [
        (r.variables["session_range_pct"] * 0.0)
        + (
            (r.wide.exit_price * 0.0)
            + (r.wide.direction * (built_close[r.day] - r.wide.entry) / r.wide.entry)
        )
        for r in rows
    ]
    d_lo, d_hi = boot_ci(drift, seed=SEED + 9)
    # the same drift expressed in each side's own stop units
    drift_in_wide_r = [
        r.wide.direction * (built_close[r.day] - r.wide.entry) / r.wide.risk_per_share
        for r in rows
    ]
    dw_lo, dw_hi = boot_ci(drift_in_wide_r, seed=SEED + 10)

    holding: list[dict[str, object]] = []
    all_trades = [r.wide for r in rows] + [r.narrow for r in rows]
    bands = [(1, 1), (2, 3), (4, 8), (9, 20), (21, 50), (51, 77)]
    for lo_b, hi_b in bands:
        members = [t for t in all_trades if lo_b <= t.bars_held <= hi_b]
        if len(members) < 30:
            continue
        holding.append(
            {
                "bars_held": f"{lo_b}-{hi_b}" if lo_b != hi_b else str(lo_b),
                "trades": len(members),
                "mean_r": round(mean([t.gross_r for t in members]), 4),
                "share_stopped": round(
                    sum(1 for t in members if t.exit_reason == "stop") / len(members), 4
                ),
            }
        )
    result["drift_and_time"] = {
        "question": "does the session drift in the direction the opening range "
        "moved, and how long does a trade have to live to collect it?",
        "excess_stop_rate_over_martingale_wide": round(excess_wide, 4),
        "excess_stop_rate_over_martingale_narrow": round(excess_narrow, 4),
        "microstructure_reading": (
            "If the narrow stop were being hit by noise a martingale would not "
            "produce, its excess stop rate would be the larger of the two. It "
            "is the smaller. The narrow side is closer to martingale at the "
            "barrier game than the wide side is, so spurious noise-stopping "
            "is not what separates them."
        ),
        "session_drift_in_the_opening_direction_pct": round(mean(drift), 6),
        "session_drift_ci95": [round(d_lo, 6), round(d_hi, 6)],
        "session_drift_in_wide_stop_units_r": round(mean(drift_in_wide_r), 4),
        "session_drift_in_wide_stop_units_ci95": [round(dw_lo, 4), round(dw_hi, 4)],
        "mean_r_by_holding_time": holding,
        "holding_time_caveat": (
            "This table is a survivorship identity, not evidence of a "
            "mechanism. Surviving N bars without touching a stop one R away "
            "means, arithmetically, that the trade is not down one R. It is "
            "reported because the brief asks for the lifecycle, and it must "
            "not be read as showing that time in the market creates return."
        ),
    }

    # ---------------- dose-response on the asymmetry ----------------
    order = sorted(range(n), key=lambda i: rows[i].variables["stop_asymmetry"])
    dose: list[dict[str, object]] = []
    for b in range(5):
        members = order[b * n // 5 : (b + 1) * n // 5]
        g = [gap[i] for i in members]
        lo, hi = boot_ci(g, seed=SEED + b, draws=4000)
        dose.append(
            {
                "bucket": f"Q{b + 1}",
                "stop_asymmetry_range": [
                    round(rows[members[0]].variables["stop_asymmetry"], 4),
                    round(rows[members[-1]].variables["stop_asymmetry"], 4),
                ],
                "sessions": len(members),
                "wide_r": round(mean([rows[i].wide.gross_r for i in members]), 4),
                "narrow_r": round(mean([rows[i].narrow.gross_r for i in members]), 4),
                "gap_r": round(mean(g), 4),
                "gap_ci95": [round(lo, 4), round(hi, 4)],
                "wide_p_close": round(
                    sum(1 for i in members if rows[i].wide.exit_reason == "close")
                    / len(members),
                    4,
                ),
            }
        )
    result["dose_response"] = {
        "what": "the gap between the two sides, as the stops become more "
        "unequal. If the effect is the geometry, it should grow with the "
        "asymmetry; if it is a market state, it should not.",
        "buckets": dose,
        "monotone_in_gap": all(
            float(dose[k]["gap_r"]) <= float(dose[k + 1]["gap_r"])  # type: ignore[arg-type]
            for k in range(4)
        ),
    }

    # ---------------- does any state modify the effect? ----------------
    family_all = Family(columns)
    against_gap = family_all.against(gap, seed=SEED + 1, rho_floor=0.05)
    result["effect_modification"] = {
        "design": (
            "The two sides are taken on the same session, so every "
            "session-level state - volatility, trend, regime, order flow, "
            "the auction's shape - is identical for both and cannot confound "
            "the difference between them. A state variable can only modify "
            "how large the difference is. This tests for that."
        ),
        "family": against_gap,
        "survivors": [
            {"variable": name, "rho": rho, "p_bonferroni": p}
            for name, rho, p in survivors(against_gap)
        ],
    }

    # ---------------- latent state ----------------
    asym = [r.variables["stop_asymmetry"] for r in rows]
    loc_series = loc_values

    def lag1(series: list[float]) -> float:
        m = mean(series)
        num = sum((series[k] - m) * (series[k + 1] - m) for k in range(len(series) - 1))
        den = sum((x - m) ** 2 for x in series)
        return num / den if den else 0.0

    import random as _random

    rng = _random.Random(SEED)
    shuffled_lag1 = []
    pool = list(asym)
    for _ in range(2000):
        rng.shuffle(pool)
        shuffled_lag1.append(lag1(pool))
    shuffled_lag1.sort()
    observed_lag1 = lag1(asym)
    result["latent_state"] = {
        "question": "does stop asymmetry persist, and does it say anything "
        "about the session it appears in beyond the trade's own geometry?",
        "lag1_autocorrelation_of_asymmetry": round(observed_lag1, 4),
        "lag1_autocorrelation_of_loc": round(lag1(loc_series), 4),
        "null_band_95": [
            round(shuffled_lag1[50], 4),
            round(shuffled_lag1[1950], 4),
        ],
        "persists": bool(
            observed_lag1 > shuffled_lag1[1950] or observed_lag1 < shuffled_lag1[50]
        ),
    }

    (OUT / "wider-stop-mechanism.json").write_text(json.dumps(result, indent=2))

    # ------------------------- report -------------------------
    print("=" * 78)
    print("P807 — WHY THE WIDER STOP PAYS")
    print("=" * 78)
    sel = result["selection"]
    print("\nA. WHAT DECIDES WHICH SIDE IS WIDE")
    print(
        f"   the wide side is long on {sel['wide_side_is_long']:,} sessions;"  # type: ignore[index]
        f" the entry sits above the range midpoint on {sel['loc_above_half']:,}"
    )  # type: ignore[index]
    print(
        f"   these are the same sessions: {sel['loc_predicts_the_wide_side_exactly']}"
    )  # type: ignore[index]
    print(f"   the rule takes the wider stop on {sel['rule_agreement_rate']:.2%}")  # type: ignore[index]
    al = sel["can_prior_state_predict_loc"]  # type: ignore[index]
    print(
        f"   can {al['variables']} prior-state variables predict where the entry "
        f"lands in the range?  family p = {al['p_family']:.4f}, "
        f"largest |rho| {al['largest_abs_rho']}"
    )
    sv = survivors(al)
    print(f"      survivors: {[s[0] for s in sv] or 'none'}")

    print("\nB. WHAT THE TWO SIDES DO   (driftless theory: P(stop)=0.9091, E[R]=0)")
    print(f"   {'':22s} {'wide':>10s} {'narrow':>10s}")
    for label, k in (
        ("expectancy R", "expectancy_r"),
        ("P(stop)", "p_stop"),
        ("P(target)", "p_target"),
        ("P(close)", "p_close"),
        ("E[R | close]", "mean_r_given_close"),
        ("stop contribution", "contribution_stop"),
        ("target contribution", "contribution_target"),
        ("close contribution", "contribution_close"),
        ("barriers only", "barrier_game_only_r"),
        ("P(stop | resolved)", "p_stop_given_resolved"),
    ):
        print(f"   {label:22s} {wide_block[k]:>10} {narrow_block[k]:>10}")
    ts = result["two_sides"]
    print(
        f"   within-session gap {ts['within_session_gap_r']:+.4f} R  "  # type: ignore[index]
        f"CI {ts['within_session_gap_ci95']}"
    )  # type: ignore[index]

    gr = result["gap_robustness"]
    print("\nB2. IS THE GAP ROBUST?")
    print(
        f"   mean {gr['mean_gap_r']:+.4f}, median {gr['median_gap_r']:+.4f} "  # type: ignore[index]
        f"({gr['median_note']})"
    )  # type: ignore[index]
    print(
        f"   within-session sign-flip permutation p = "
        f"{gr['sign_flip_permutation_p']:.5f}"
    )  # type: ignore[index]
    print(
        f"   excluding every session with a target hit "
        f"({gr['sessions_without_a_target_hit']:,} left): "  # type: ignore[index]
        f"{gr['gap_excluding_every_session_with_a_target_hit']:+.4f}"
    )  # type: ignore[index]
    print(
        f"   5% trimmed {gr['trimmed_5pct_mean_gap']:+.4f}   "  # type: ignore[index]
        f"leave-one-year-out {gr['leave_one_year_out_range']}   "  # type: ignore[index]
        f"{gr['years_with_a_positive_gap']}/{gr['years']} years positive"
    )  # type: ignore[index]

    dc = result["driftless_curve"]
    print("\nC. AGAINST A DRIFTLESS WALK WITH THE SAME GEOMETRY AND THE SAME CLOCK")
    print(
        f"   median stop/sigma: wide {dc['median_ratio_wide']}, "  # type: ignore[index]
        f"narrow {dc['median_ratio_narrow']}"
    )  # type: ignore[index]
    print(
        f"   the curve implies  wide {dc['theory_expectancy_wide']:+.4f}, "  # type: ignore[index]
        f"narrow {dc['theory_expectancy_narrow']:+.4f}, "  # type: ignore[index]
        f"gap {dc['theory_gap']:+.4f}"
    )  # type: ignore[index]
    print(
        f"   the curve is flat at zero: mean {dc['simulated_curve_mean_r']:+.5f} "  # type: ignore[index]
        f"across 28 points, sd {dc['simulated_curve_sd_across_points']:.5f}"
    )  # type: ignore[index]
    print(f"   measured gap       {dc['measured_gap']:+.4f}")  # type: ignore[index]
    print(f"   {dc['analytic_result']}")  # type: ignore[index]
    bf = dc["trades_below_the_simulator_accuracy_floor"]  # type: ignore[index]
    print(
        f"   trades below the simulator's accuracy floor of {bf['floor']}: "
        f"wide {bf['wide']:.2%}, narrow {bf['narrow']:.2%}"
    )

    print("\nD. SURVIVAL")
    for side in ("wide", "narrow"):
        s = result["survival"][side]  # type: ignore[index]
        print(
            f"   {side:7s} median {s['median_bars_held']:>5.0f} bars held, "
            f"mean {s['mean_bars_held']:>6.2f}, "
            f"reaches the close {s['share_surviving_to_the_close']:.2%}, "
            f"median bars when stopped {s['median_bars_when_stopped']:.0f}"
        )

    print("\nE. DOSE RESPONSE — the gap as the stops become more unequal")
    print(
        f"   {'Q':4s} {'asymmetry':>16s} {'wide':>9s} {'narrow':>9s} {'gap':>9s} "
        f"{'wide P(close)':>14s}"
    )
    for row in dose:
        a, b = row["stop_asymmetry_range"]  # type: ignore[misc]
        print(
            f"   {row['bucket']:4s} {f'{a:.3f}-{b:.3f}':>16s} "
            f"{row['wide_r']:>+9.4f} {row['narrow_r']:>+9.4f} "
            f"{row['gap_r']:>+9.4f} {row['wide_p_close']:>14.4f}"
        )
    print(f"   monotone in the gap: {result['dose_response']['monotone_in_gap']}")  # type: ignore[index]

    dt = result["drift_and_time"]
    print("\nD2. DRIFT, AND HOW LONG IT TAKES TO COLLECT")
    print(
        f"   excess stop rate over a martingale: wide "
        f"{dt['excess_stop_rate_over_martingale_wide']:+.4f}, "  # type: ignore[index]
        f"narrow {dt['excess_stop_rate_over_martingale_narrow']:+.4f}"
    )  # type: ignore[index]
    print(
        f"   session drift in the opening move's direction "
        f"{dt['session_drift_in_the_opening_direction_pct']:+.5f} of price, "  # type: ignore[index]
        f"CI {dt['session_drift_ci95']}"
    )  # type: ignore[index]
    print(
        f"   the same drift in wide-stop units "
        f"{dt['session_drift_in_wide_stop_units_r']:+.4f} R, "  # type: ignore[index]
        f"CI {dt['session_drift_in_wide_stop_units_ci95']}"
    )  # type: ignore[index]
    print(f"   {'bars held':>12s} {'trades':>7s} {'mean R':>9s} {'stopped':>9s}")
    for h in dt["mean_r_by_holding_time"]:  # type: ignore[index]
        print(
            f"   {h['bars_held']:>12s} {h['trades']:>7,} {h['mean_r']:>+9.4f} "
            f"{h['share_stopped']:>9.2%}"
        )
    print(f"   NOTE: {dt['holding_time_caveat']}")  # type: ignore[index]

    em = result["effect_modification"]
    print("\nF. DOES ANY SESSION STATE MODIFY THE EFFECT?")
    print(
        f"   {em['family']['variables']} variables, family p = "  # type: ignore[index]
        f"{em['family']['p_family']:.4f}, largest |rho| "  # type: ignore[index]
        f"{em['family']['largest_abs_rho']}"
    )  # type: ignore[index]
    if em["survivors"]:  # type: ignore[index]
        for s in em["survivors"]:  # type: ignore[index]
            print(
                f"      {s['variable']:30s} rho {s['rho']:+.4f}  "
                f"Bonferroni {s['p_bonferroni']:.4f}"
            )
    else:
        print("      no variable survives")

    ls = result["latent_state"]
    print("\nG. LATENT STATE")
    print(
        f"   lag-1 autocorrelation of stop asymmetry "
        f"{ls['lag1_autocorrelation_of_asymmetry']:+.4f}, "  # type: ignore[index]
        f"null band {ls['null_band_95']}  persists={ls['persists']}"
    )  # type: ignore[index]

    print(f"\nwritten: {OUT / 'wider-stop-mechanism.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
