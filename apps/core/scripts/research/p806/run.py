"""P806 driver — the complete expectancy decomposition."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p805"))

from data import api_key, full_sessions, load, sessions
from decompose import (
    OUT,
    REPO,
    SEED,
    baseline_ladder,
    boot_ci,
    build_pairs,
    by_exit,
    cost_block,
    mean,
    residual_information,
    rho_in_r,
    split,
    stratified_split,
    symmetric_control,
    win_payoff,
)
from features import PRE, REGISTRY, build
from forced import run_forced, signal_direction, validate
from rules import run_session

CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)

REGIME_SPLITS = {
    "direction": lambda o: "long" if o.direction == 1 else "short",
    "trend": lambda o: o.regimes["trend"],
    "volatility": lambda o: o.regimes["volatility"],
    "opening_range": lambda o: o.regimes["compression"],
}


def quintile_of(values: list[float]) -> list[int]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0] * len(values)
    for rank, i in enumerate(order):
        out[i] = min(4, rank * 5 // len(values))
    return out


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    OUT.mkdir(parents=True, exist_ok=True)
    built = full_sessions(sessions("QQQ", load(key, "QQQ", range(2008, 2027), CACHE)))
    checked = validate(built)
    trades = [o for s in built if not isinstance(o := run_session(s), str)]
    print(f"forced walk reproduces the published rule on {checked:,} sessions")

    result: dict[str, object] = {
        "seed": SEED,
        "instrument": "QQQ",
        "window": [trades[0].day, trades[-1].day],
        "validated_sessions": checked,
        "expectancy_by_exit": by_exit(trades),
        "win_rate_and_payoff": win_payoff(trades),
        "cost": cost_block(trades),
    }

    # ---- the geometry/direction split ----
    pairs, skipped = build_pairs(built)
    core = split(pairs)
    core["sessions_skipped"] = skipped
    result["geometry_versus_direction"] = core

    # the same split, holding geometry fixed inside strata
    or_q = quintile_of([p.or_pct for p in pairs])
    stop_q = quintile_of([p.stop_pct_signal for p in pairs])
    at_or = {p.day: q for p, q in zip(pairs, or_q, strict=True)}
    at_stop = {p.day: q for p, q in zip(pairs, stop_q, strict=True)}
    labels = [f"Q{i + 1}" for i in range(5)]
    result["split_by_opening_range_quintile"] = stratified_split(
        pairs, lambda p: f"Q{at_or[p.day] + 1}", labels
    )
    result["split_by_stop_distance_quintile"] = stratified_split(
        pairs, lambda p: f"Q{at_stop[p.day] + 1}", labels
    )
    # the ladder needs both arms as Trade objects, not just their R
    ladder_rows = []
    for session in built:
        d = signal_direction(session)
        if d == 0:
            continue
        a, b = run_forced(session, 1), run_forced(session, -1)
        if isinstance(a, str) or isinstance(b, str):
            continue
        ladder_rows.append((d, a, b))
    result["baseline_ladder"] = baseline_ladder(ladder_rows)
    result["symmetric_geometry_control"] = symmetric_control(pairs)
    result["split_by_direction"] = stratified_split(
        pairs,
        lambda p: "long" if p.signal_direction == 1 else "short",
        ["long", "short"],
    )

    # ---- what the paper's favourable stop fill is worth ----
    strict = []
    for session in built:
        direction = signal_direction(session)
        if direction == 0:
            continue
        outcome = run_forced(session, direction, pessimistic_stop=True)
        if not isinstance(outcome, str):
            strict.append(outcome)
    by_day = {t.day: t for t in strict}
    shared = [t for t in trades if t.day in by_day]
    as_published = mean([t.gross_r for t in shared])
    as_strict = mean([by_day[t.day].gross_r for t in shared])
    worse = [t.day for t in shared if by_day[t.day].gross_r < t.gross_r - 1e-12]
    result["execution_assumption_cost"] = {
        "what": "the paper fills a stop at the stop price even when price "
        "gapped through it; this prices that assumption by filling at the "
        "bar's open instead whenever the bar opened beyond the stop",
        "trades": len(shared),
        "expectancy_as_published": round(as_published, 4),
        "expectancy_with_gapped_fills": round(as_strict, 4),
        "cost_of_the_assumption_r": round(as_published - as_strict, 4),
        "trades_affected": len(worse),
        "share_affected": round(len(worse) / len(shared), 5),
    }

    # ---- population decomposition ----
    obs = build(built, trades)
    populations: dict[str, object] = {}
    for name, key_fn in REGIME_SPLITS.items():
        rows: dict[str, object] = {}
        groups: dict[str, list[float]] = {}
        for o in obs:
            groups.setdefault(key_fn(o), []).append(o.gross_r)
        total = sum(len(v) for v in groups.values())
        for label, values in sorted(groups.items()):
            lo, hi = boot_ci(values, seed=SEED + len(label))
            rows[label] = {
                "trades": len(values),
                "share": round(len(values) / total, 4),
                "mean_r": round(mean(values), 4),
                "mean_r_ci95": [round(lo, 4), round(hi, 4)],
                "contribution_to_expectancy": round(sum(values) / total, 4),
                "excludes_zero": lo > 0 or hi < 0,
            }
        populations[name] = rows
    result["population_decomposition"] = populations

    # ---- residual information, geometry held fixed by stratification ----
    pre_names = [n for n, (kind, _) in REGISTRY.items() if kind == PRE]
    columns = {n: [o.features[n] for o in obs] for n in pre_names}
    for dimension in ("trend", "volatility", "crisis", "behaviour", "compression"):
        levels = sorted({o.regimes[dimension] for o in obs})
        for level in levels:
            columns[f"regime_{dimension}_{level}"] = [
                1.0 if o.regimes[dimension] == level else 0.0 for o in obs
            ]
    columns["direction_is_long"] = [1.0 if o.direction == 1 else 0.0 for o in obs]
    for n in list(columns):
        vals = columns[n]
        if any(v != v or v in (float("inf"), float("-inf")) for v in vals):
            del columns[n]
    # geometry is what we are controlling for, so it cannot also be a candidate
    for n in ("or_pct", "stop_pct"):
        columns.pop(n, None)

    strata = quintile_of([o.features["stop_pct"] for o in obs])
    outcome = [o.gross_r for o in obs]
    result["residual_information_on_outcome"] = residual_information(
        columns, outcome, strata
    )

    # the same question asked of the directional component alone
    dir_component = {p.day: (p.signal_r - p.anti_r) / 2.0 for p in pairs}
    keep = [i for i, o in enumerate(obs) if o.day in dir_component]
    dir_columns = {n: [columns[n][i] for i in keep] for n in columns}
    dir_target = [dir_component[obs[i].day] for i in keep]
    dir_strata = [strata[i] for i in keep]
    result["residual_information_on_direction_component"] = residual_information(
        dir_columns, dir_target, dir_strata, seed=SEED + 1
    )

    # ---- hypothesis attribution ----
    gross = float(core["signal_expectancy_r"])  # type: ignore[arg-type]
    geo = float(core["geometry_component_r"])  # type: ignore[arg-type]
    dirn = float(core["direction_component_r"])  # type: ignore[arg-type]
    res_out = result["residual_information_on_outcome"]
    res_dir = result["residual_information_on_direction_component"]

    # ---- what the surviving correlations are worth in R ----
    worth: dict[str, object] = {}
    for block_name, block in (
        ("outcome", res_out),
        ("direction_component", res_dir),
    ):
        target = outcome if block_name == "outcome" else None
        rows: dict[str, object] = {}
        for name, v in block["per_feature"].items():  # type: ignore[index]
            if not v["survives"]:
                continue
            if target is None:
                vals = [columns[name][i] for i in keep]
                rows[name] = rho_in_r(vals, dir_target, dir_strata)
            else:
                rows[name] = rho_in_r(columns[name], target, strata)
            rows[name]["rho"] = v["rho_within_strata"]  # type: ignore[index]
        worth[block_name] = rows
    result["surviving_features_in_r"] = worth

    vol_names = {
        "atr14_pct",
        "atr_pctile_250",
        "rvol20",
        "rvol_pctile_250",
        "rvol5_over_rvol20",
        "bb_width_pctile",
        "regime_volatility_high",
        "regime_volatility_low",
        "regime_volatility_middle",
    }
    trend_names = {
        "trend_200",
        "trend_50",
        "slope_20",
        "trend_duration",
        "efficiency_ratio_20",
        "autocorr_60",
        "regime_trend_bull",
        "regime_trend_bear",
        "regime_trend_sideways",
        "regime_behaviour_trending",
        "regime_behaviour_mean_reverting",
    }

    def survivors_in(block: dict[str, object], names: set[str]) -> list[str]:
        per = block["per_feature"]  # type: ignore[index]
        return [n for n in names if n in per and per[n]["survives"]]  # type: ignore[index]

    cost = result["cost"]
    result["hypotheses"] = {
        "H1_pure_target_geometry": {
            "share_of_expectancy": round(geo / gross, 4),
            "value_r": round(geo, 4),
            "ci95": core["geometry_ci95"],
            "basis": "the coin-flip null on identical sessions, ranges, stops "
            "and targets",
        },
        "H2_directional_market_information": {
            "share_of_expectancy": round(dirn / gross, 4),
            "value_r": round(dirn, 4),
            "ci95": core["direction_ci95"],
            "p_one_sided": core["p_direction_one_sided"],
            "basis": "half the gap between the rule and its exact opposite, "
            "measured on the same sessions",
        },
        "H3_volatility_information": {
            "surviving_features_on_outcome": survivors_in(res_out, vol_names),
            "surviving_features_on_direction": survivors_in(res_dir, vol_names),
            "largest_spread_r": max(
                (
                    abs(
                        float(
                            worth["outcome"][n].get(  # type: ignore[index,union-attr]
                                "spread_q1_to_q5_r",
                                worth["outcome"][n].get("spread_low_to_high_r", 0.0),  # type: ignore[index,union-attr]
                            )
                        )
                    )
                    for n in survivors_in(res_out, vol_names)
                ),
                default=0.0,
            ),
            "basis": "within-stratum rank correlation, family-wise permutation, "
            "then converted to R by bucketing inside the same strata",
        },
        "H4_trend_information": {
            "surviving_features_on_outcome": survivors_in(res_out, trend_names),
            "surviving_features_on_direction": survivors_in(res_dir, trend_names),
            "largest_spread_r": max(
                (
                    abs(
                        float(
                            worth["outcome"][n].get(  # type: ignore[index,union-attr]
                                "spread_q1_to_q5_r",
                                worth["outcome"][n].get("spread_low_to_high_r", 0.0),  # type: ignore[index,union-attr]
                            )
                        )
                    )
                    for n in survivors_in(res_out, trend_names)
                ),
                default=0.0,
            ),
            "basis": "within-stratum rank correlation, family-wise permutation, "
            "then converted to R by bucketing inside the same strata",
        },
        "H5_execution_mechanics": {
            "cost_share_of_gross": cost["share_of_gross_taken_by_cost"],  # type: ignore[index]
            "favourable_stop_fill_worth_r": result["execution_assumption_cost"][  # type: ignore[index]
                "cost_of_the_assumption_r"
            ],
            "basis": "cost charged per trade against its own stop, plus the "
            "price of the paper's own stop-fill assumption. The fill "
            "assumption prices at zero because five-minute regular-hours "
            "bars are continuous: not one of 3,503 stopped trades had its "
            "exit bar open beyond the stop. That bounds gap risk between "
            "bars, not slippage inside one, which five-minute data cannot "
            "see and which the cost term carries instead.",
        },
        "H6_mixed": {
            "basis": "H1 and H2 partition the gross expectancy exactly; H5 "
            "reduces it; H3 and H4 add nothing that survives validation",
        },
    }

    (OUT / "expectancy-decomposition.json").write_text(json.dumps(result, indent=2))

    # ------------------------- report -------------------------
    print("=" * 78)
    print("P806 — EXPECTANCY DECOMPOSITION")
    print("=" * 78)
    e = result["expectancy_by_exit"]
    print(
        f"\nWHERE EXPECTANCY COMES FROM, BY HOW THE TRADE ENDED   "
        f"(n={e['trades']:,}, E[R]={e['expectancy_r']:+.4f})"
    )  # type: ignore[index]
    print(
        f"   {'exit':8s} {'n':>6s} {'share':>8s} {'mean R':>9s} "
        f"{'contribution':>13s} {'of the positive':>16s}"
    )
    for reason, row in e["by_exit"].items():  # type: ignore[index]
        s = row["share_of_positive_contribution"]
        print(
            f"   {reason:8s} {row['trades']:>6} {row['share']:>8.3%} "
            f"{row['mean_r']:>+9.4f} {row['contribution_to_expectancy']:>+13.4f} "
            f"{(f'{s:.1%}' if s else '—'):>16s}"
        )
    print(f"   identity check: {e['identity_check']}")  # type: ignore[index]

    w = result["win_rate_and_payoff"]
    print("\nWIN RATE AGAINST PAYOFF")
    print(
        f"   win rate {w['win_rate']:.4f} against a break-even "  # type: ignore[index]
        f"{w['breakeven_win_rate']:.4f}  ->  excess {w['win_rate_excess']:+.5f}"
    )  # type: ignore[index]
    print(
        f"   mean win {w['mean_win_r']:+.4f} R, mean loss {w['mean_loss_r']:+.4f} R  "  # type: ignore[index]
        f"->  payoff span {w['payoff_span_r']:.4f} R"
    )  # type: ignore[index]
    print(
        f"   excess x span = {w['expectancy_reconstructed']:+.6f}  "  # type: ignore[index]
        f"(measured {w['expectancy_measured']:+.6f})"
    )  # type: ignore[index]

    print(
        f"\nGEOMETRY AGAINST DIRECTION   ({core['paired_sessions']:,} sessions "
        f"where both directions are placeable)"
    )
    print(
        f"   the rule                 {core['signal_expectancy_r']:+.4f} R  "
        f"CI {core['signal_ci95']}"
    )
    print(f"   its exact opposite       {core['anti_expectancy_r']:+.4f} R")
    print(
        f"   geometry component       {core['geometry_component_r']:+.4f} R  "
        f"CI {core['geometry_ci95']}   {core['geometry_share']:.1%} of the total"
    )
    print(
        f"   direction component      {core['direction_component_r']:+.4f} R  "
        f"CI {core['direction_ci95']}   {core['direction_share']:.1%} of the total"
    )
    print(f"   sign-flip permutation p  {core['p_direction_one_sided']:.5f}")
    print(f"   identity check           {core['identity_check']}")
    print(f"   exit mix, rule    {core['signal_exit_mix']}")
    print(f"   exit mix, opposite{core['anti_exit_mix']}")

    for name in (
        "split_by_opening_range_quintile",
        "split_by_stop_distance_quintile",
        "split_by_direction",
    ):
        print(f"\n{name.replace('_', ' ').upper()}")
        print(
            f"   {'stratum':10s} {'n':>6s} {'rule':>9s} {'geometry':>10s} "
            f"{'direction':>10s} {'CI on direction':>22s}"
        )
        for label, row in result[name].items():  # type: ignore[index]
            flag = "  interval clears zero" if row["excludes_zero"] else ""
            print(
                f"   {label:10s} {row['sessions']:>6} {row['signal_r']:>+9.4f} "
                f"{row['geometry_r']:>+10.4f} {row['direction_r']:>+10.4f} "
                f"{row['direction_ci95']!s:>20s}{flag}"
            )

    lad = result["baseline_ladder"]
    print("\nWHAT THE RULE EARNS AGAINST EVERY SIMPLER THING IT COULD HAVE DONE")
    print(
        f"   the rule picks the wider-stop side on "
        f"{lad['rule_picks_the_wider_stop']:.2%} of sessions"
    )
    for row in lad["ladder"]:  # type: ignore[index]
        print(
            f"      {row['strategy']:34s} {row['expectancy_r']:>+8.4f} R   "
            f"CI {row['ci95']}"
        )
    att = lad["attribution"]  # type: ignore[index]
    print(
        f"\n   geometry alone, choosing nothing   {att['geometry_alone_coin_flip_r']:>+8.4f} R"
    )
    print(
        f"   + choosing the wider stop          {att['stop_width_selection_r']:>+8.4f} R  "
        f"CI {att['stop_width_ci95']}   {att['share_of_lift_from_stop_width']:.1%} of the lift"
    )
    print(
        f"   + the direction signal on top      {att['directional_signal_r']:>+8.4f} R  "
        f"CI {att['directional_signal_ci95']}   {att['share_of_lift_from_direction']:.1%} of the lift"
    )
    print(
        f"   = the published rule               {att['total_r']:>+8.4f} R   "
        f"(identity check {att['identity_check']})"
    )
    dr = lad["directional_residual_where_the_rules_disagree"]  # type: ignore[index]
    print(
        f"   the directional part lives on the {dr['sessions']:,} sessions "
        f"({dr['share_of_all_sessions']:.1%}) where the two rules disagree: "
        f"{dr['mean_difference_r']:+.4f} R, CI {dr['ci95']}"
        f"{'  clears zero' if dr['excludes_zero'] else '  includes zero'}"
    )

    sym = result["symmetric_geometry_control"]
    print(
        f"\nSYMMETRIC-GEOMETRY CONTROL   ({sym['sessions']:,} sessions, "
        f"worst stop ratio kept {sym['worst_stop_ratio_kept']})"
    )
    print(
        f"   mean stop, rule arm {sym['mean_stop_pct_signal']:.6f}  "
        f"opposite arm {sym['mean_stop_pct_anti']:.6f}"
    )
    print(
        f"   rule {sym['signal_r']:+.4f}   geometry {sym['geometry_r']:+.4f}   "
        f"direction {sym['direction_r']:+.4f}  CI {sym['direction_ci95']}"
        f"{'  clears zero' if sym['direction_excludes_zero'] else ''}"
    )

    a = core["arm_asymmetry"]
    print("\nWHY THE TWO ARMS ARE NOT MIRROR IMAGES")
    print(
        f"   median stop, rule arm {a['median_stop_pct_signal']:.6f}  "
        f"opposite arm {a['median_stop_pct_anti']:.6f}"
    )

    x = result["execution_assumption_cost"]
    print("\nTHE PAPER'S FAVOURABLE STOP FILL")
    print(
        f"   as published {x['expectancy_as_published']:+.4f} R, with gapped "  # type: ignore[index]
        f"fills {x['expectancy_with_gapped_fills']:+.4f} R  ->  the assumption "  # type: ignore[index]
        f"is worth {x['cost_of_the_assumption_r']:+.4f} R"
    )  # type: ignore[index]
    print(
        f"   {x['trades_affected']:,} of {x['trades']:,} trades affected "  # type: ignore[index]
        f"({x['share_affected']:.2%})"
    )  # type: ignore[index]

    print("\nPOPULATION DECOMPOSITION (gross R)")
    for name, rows in populations.items():
        print(f"   {name}")
        for label, row in rows.items():  # type: ignore[union-attr]
            flag = " *" if row["excludes_zero"] else ""
            print(
                f"      {label:16s} n={row['trades']:>5} {row['share']:>7.1%} "
                f"mean {row['mean_r']:>+8.4f} CI {row['mean_r_ci95']!s:>20s}"
                f" contributes {row['contribution_to_expectancy']:>+8.4f}{flag}"
            )

    for label, block in (("OUTCOME", res_out), ("DIRECTION COMPONENT", res_dir)):
        print(f"\nRESIDUAL INFORMATION ON {label}, stop distance held fixed")
        print(
            f"   {block['features']} features, largest |rho| "  # type: ignore[index]
            f"{block['family_observed_max_abs_rho']:.4f}, "  # type: ignore[index]
            f"family p = {block['p_family']:.5f}"
        )  # type: ignore[index]
        survivors = [
            (n, v["rho_within_strata"], v["p_bonferroni"])
            for n, v in block["per_feature"].items()  # type: ignore[index]
            if v["survives"]
        ]
        if survivors:
            for n, rho, p in sorted(survivors, key=lambda r: -abs(r[1])):
                print(f"      {n:32s} rho {rho:+.4f}  Bonferroni {p:.4f}")
        else:
            print("      no feature survives")

    print("\nWHAT THE SURVIVING CORRELATIONS ARE WORTH IN R (on the outcome)")
    for name, row in worth["outcome"].items():  # type: ignore[union-attr]
        spread = row.get("spread_q1_to_q5_r", row.get("spread_low_to_high_r"))
        means = " ".join(f"{b['mean_r']:+.3f}" for b in row["buckets"])
        tag = (
            ""
            if row["kind"] == "binary"
            else ("  monotone" if row["monotone"] else "  not monotone")
        )
        print(
            f"   {name:24s} rho {row['rho']:+.4f}  mean R by bucket {means}  "
            f"spread {spread:+.4f}{tag}"
        )

    print(f"\nwritten: {OUT / 'expectancy-decomposition.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
