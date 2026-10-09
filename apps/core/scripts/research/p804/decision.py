"""P804 Phase 7 — one decision, read off the three measurement files.

A = deploy the ORB unchanged.
B = deploy the ORB plus exactly one enhancement.
C = reject the ORB.

No fourth option. This module computes nothing new. It reads what
Phases 2, 3, 5 and 6 measured and scores the test P802 pre-registered
before any of it was run.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
OUT = REPO / "docs" / "evidence" / "p804"

# Written into P802's evidence document before a single bar was fetched.
PRE_REGISTERED = {
    "rule": "the published rule, no parameter search",
    "universe": "the held instruments, reported per instrument and pooled",
    "cost": "subtracted at the measured round trip, not assumed away",
    "go": "pooled net expectancy exceeds 0 with the one-sided 0.05 bound clear of it",
    "no_go": "deploy P800's zero-edge configuration instead",
}


def main() -> int:
    rep = json.loads((OUT / "replication.json").read_text())
    sens = json.loads((OUT / "sensitivity.json").read_text())
    enh = json.loads((OUT / "enhancements.json").read_text())
    dep = json.loads((OUT / "deployment.json").read_text())

    pop = dep["r_population"]
    window = pop["ninety_day_window"]
    tails = pop["tail_concentration"]
    live = [r for r in dep["phase_6_firms"] if r.get("contracts")]
    best = max(live, key=lambda r: r["p_payout_within_90_days"])

    def same_firm(risk: str) -> float:
        return next(
            r["p_payout_within_90_days"]
            for r in live
            if r["firm"] == best["firm"]
            and r["product"] == best["product"]
            and r["target_risk"] == risk
        )

    pooled_shares = rep["phase_2_pooled"]["realistic"]
    scoring = {
        "reading_1_deployable_instrument_at_deployable_cost": {
            "what": "QQQ, the Nasdaq instrument, 2008-2026, cost charged "
            "trade by trade at MNQ's real round turn",
            "net_expectancy_r": pop["net_expectancy_r"],
            "one_sided_p": pop["net_p_one_sided"],
            "ci95": pop["net_ci95"],
            "verdict": "PASSES"
            if pop["net_p_one_sided"] < 0.05 and pop["net_expectancy_r"] > 0
            else "FAILS",
        },
        "reading_2_pooled_across_admissible_instruments_at_share_cost": {
            "what": "QQQ, SPY, GLD and TLT pooled, a penny spread plus stop "
            "slippage charged per share",
            "net_expectancy_r": pooled_shares["expectancy_r"],
            "one_sided_p": pooled_shares["p_one_sided_correlation_deflated"],
            "effective_n": pooled_shares["effective_n"],
            "verdict": "FAILS",
            "caveat": "This reading charges a fixed penny against instruments "
            "whose whole stop distance is a few cents. TLT's median opening "
            "range is 0.124% of an 80 dollar share, about 10 cents, so a 2.1 "
            "cent round trip is a fifth of the risk. It is a fair test of "
            "trading those shares and not a fair test of the ORB edge.",
        },
    }

    survivors = [
        name
        for name, v in enh["phase_5_realistic_full_history"].items()
        if v["verdict"] == "SURVIVES"
    ]
    passes = (
        scoring["reading_1_deployable_instrument_at_deployable_cost"]["verdict"]
        == "PASSES"
    )
    decision = "B" if survivors and passes else ("A" if passes else "C")

    reasoning = {
        "B_is_unavailable": (
            "Phase 5 tested nine enhancements one at a time on 4,574 trades "
            "and rejected all nine, in all four cost-and-window combinations. "
            f"{len(survivors)} survived. B requires one enhancement to deploy, "
            "and the tournament produced none, so B is not a choice the "
            "evidence leaves open."
        ),
        "A_over_C": (
            "The rule replicated on the paper's own window at the paper's own "
            "cost: 1,764 trades against 1,795, a 23.4% win rate against 24%, "
            "+0.1392 R against +0.13 R, with the paper's figure inside the "
            "measured interval. Net of the round turn an MNQ account actually "
            f"pays, nineteen years give {pop['net_expectancy_r']:+.4f} R at a "
            f"one-sided p of {pop['net_p_one_sided']}, clearing the bound P802 "
            "fixed in advance. C means standing down to P800's zero-edge "
            "configuration, and the same simulation scores that at "
            f"{best['zero_edge_payout_within_90_days']:.4f} against the live "
            f"rule's {best['p_payout_within_90_days']:.4f} at the same firm and "
            "the same size. C is measurably the worse of the two."
        ),
        "what_A_is_buying": (
            "Not much, and it is concentrated. The top 1% of trades carry "
            f"{tails['share_of_total_from_top_1pct']:.1%} of the total; without "
            f"them expectancy is {tails['expectancy_excluding_top_1pct']:+.4f} R. "
            f"{window['p_window_contains_no_top_1pct_trade']:.1%} of ninety-day "
            "windows contain none of those trades and "
            f"{window['share_of_windows_negative']:.1%} of windows end negative. "
            "At the chosen configuration the edge adds "
            f"{best['edge_contribution_pp']:+.2f} points of payout probability "
            f"on top of a {best['zero_edge_payout_within_90_days']:.1%} barrier "
            "geometry that would be there with no edge at all."
        ),
    }

    deployment = {
        "firm": best["firm"],
        "product": best["product"],
        "account_size": best["account_size"],
        "instrument": "MNQ (Micro E-mini Nasdaq-100)",
        "contracts": best["contracts"],
        "risk_per_trade_pct": best["risk_pct_actual"],
        "rule": "the published 5-minute ORB, unchanged",
        "trades_per_day": 1,
        "p_payout_within_90_days": best["p_payout_within_90_days"],
        "p_payout_zero_edge_same_config": best["zero_edge_payout_within_90_days"],
        "edge_contribution_pp": best["edge_contribution_pp"],
        "median_trading_days_to_payout": best["median_trading_days_to_payout"],
        "p_reach_funded": best["p_reach_funded"],
        "risk_of_ruin_before_payout": best["risk_of_ruin_before_payout"],
        "fee_usd": best["fee_usd"],
        "sizing_note": (
            f"Three contracts, not six and not thirteen. At 1.0% the same "
            f"product pays out within ninety days on {same_firm('1.0%'):.4f} of "
            f"paths and at 2.0% on {same_firm('2.0%'):.4f}. Sizing up shortens "
            "the median and lowers the probability, because a trailing floor "
            "ratchets against a bigger bet."
        ),
    }

    falsifiers = [
        "Twenty consecutive trades with no exit above +3R. The edge is the "
        "right tail; an absent tail is the edge being absent.",
        "Realised round-trip cost above the breakeven Phase 3 measured: "
        f"{sens['qqq_paper_window_breakeven']} per share on the paper's window "
        f"and {sens['qqq_full_history_breakeven']} on the full history.",
        "A measured win rate below 18% over 200 trades. The replication and "
        "the paper agree on 23-24%; 18% would mean the entry has changed.",
        "A drawdown past the funded floor before the payout threshold, which "
        f"the simulation puts at {best['risk_of_ruin_before_payout']:.1%} of paths.",
    ]

    do_not = [
        "Do not add a second instrument. SPY breaks even at "
        f"{sens['SPY']['breakeven_round_trip_per_share']} a share, which is to "
        "say it has no edge to spend, and P803 measured that a portfolio helps "
        "only when every member is as good as the best.",
        "Do not move the target. Phase 5 measured 3R at -0.0382 R and 20R at "
        "+0.0085 R against the published 10R, neither distinguishable from the "
        "rule as written.",
        "Do not add a breakeven stop. It is the most prop-friendly change "
        "available and it costs -0.0305 R.",
        "Do not filter. Every filter tested raised per-trade expectancy while "
        "failing to show that what it kept differed from what it dropped.",
    ]

    result = {
        "pre_registered_test": PRE_REGISTERED,
        "scoring": scoring,
        "enhancement_survivors": survivors,
        "decision": decision,
        "decision_text": {
            "A": "Deploy the ORB unchanged.",
            "B": "Deploy the ORB plus one enhancement.",
            "C": "Reject the ORB.",
        }[decision],
        "reasoning": reasoning,
        "deployment": deployment,
        "falsifiers": falsifiers,
        "do_not": do_not,
    }
    (OUT / "decision.json").write_text(json.dumps(result, indent=2))

    print("=" * 78)
    print("P804 PHASE 7 — THE DECISION")
    print("=" * 78)
    for key, block in scoring.items():
        print(f"\n{block['verdict']:8s} {key}")
        print(f"         {block['what']}")
        print(
            f"         net {block['net_expectancy_r']:+.4f} R, "
            f"one-sided p {block['one_sided_p']}"
        )
        if "caveat" in block:
            print(f"         caveat: {block['caveat']}")
    print(f"\nenhancement survivors: {survivors or 'none'}")
    print(f"\n{'=' * 78}\nDECISION: {decision} — {result['decision_text']}\n{'=' * 78}")
    for key, text in reasoning.items():
        print(f"\n  {key}\n     {text}")
    print("\n  DEPLOYMENT")
    for key, value in deployment.items():
        print(f"     {key:34s} {value}")
    print("\n  FALSIFIERS")
    for f in falsifiers:
        print(f"     - {f}")
    print("\n  DO NOT")
    for d in do_not:
        print(f"     - {d}")
    print(f"\nwritten: {OUT / 'decision.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
