"""P812's script.

Every number is a claim placeholder; the guardrails reject a typed digit.
Scenes are offered per role and variant; `story.build` picks among them.
"""

from __future__ import annotations

from ..story import SceneSpec, StorySpec

S = frozenset({"short"})
M = frozenset({"standard"})
L = frozenset({"long"})
ALL = S | M | L

SCENES: tuple[SceneSpec, ...] = (
    # --- hooks: one per finding that may lead ---------------------------------
    SceneSpec(
        id="hook_time_exit",
        short_narration="This strategy aims for {rule_target_multiple:.0f} times its risk. So what pays for its losses?",
        role="hook",
        component="hook",
        seconds=4.2,
        finding="time_exit_engine",
        headline="A strategy that aims for {rule_target_multiple:.0f}R on every trade.",
        lines=("So what actually pays for its losses?",),
        narration=(
            "This strategy aims for {rule_target_multiple:.0f} times its risk on every trade. "
            "So what actually pays for its losses?"
        ),
    ),
    SceneSpec(
        id="hook_false_discovery",
        role="hook",
        component="hook",
        seconds=4.2,
        finding="false_discovery",
        headline="The strongest signal in {n_trades:,} trades was a fluke.",
        narration="The strongest signal in {n_trades:,} trades turned out to be a fluke.",
    ),
    # --- intro ------------------------------------------------------------------
    SceneSpec(
        id="intro",
        role="intro",
        component="title",
        seconds=3.6,
        headline="{experiment_id}",
        lines=(
            "Edge Concentration Atlas",
            "{n_trades:,} backtest trades",
            "{n_instruments} US ETFs · {window_start!y}–{window_end!y}",
        ),
        narration="Aurum experiment {experiment_id}. {n_trades:,} backtest trades on {n_instruments} US ETFs.",
        variants=M | L,
    ),
    # --- hypothesis -------------------------------------------------------------
    SceneSpec(
        id="rule",
        role="hypothesis",
        component="rule",
        seconds=7.0,
        headline="THE RULE",
        lines=("{paper_citation}",),
        params={
            "target_tpl": "TARGET = {rule_target_multiple:.0f}× RISK",
            "rule_claims": [
                "rule_opening_range",
                "rule_direction",
                "rule_entry",
                "rule_stop",
                "rule_target",
                "rule_time_exit",
                "rule_tie_break",
            ],
        },
        narration=(
            "The rule is a published opening-range breakout. Trade in the direction of the first "
            "five-minute candle. Stop at its other end. Target, {rule_target_multiple:.0f} times the risk. "
            "Otherwise, exit at the close."
        ),
        variants=M | L,
    ),
    # --- test -------------------------------------------------------------------
    SceneSpec(
        id="test",
        role="test",
        component="test",
        seconds=5.6,
        headline="THE TEST",
        lines=(
            "{n_instruments} US ETFs · five-minute bars · trades scored {window_start!y}–{window_end!y}, after a warm-up year",
            "{prereg}",
        ),
        params={
            "splits": [
                ("DISCOVERY", "discovery_y0", "discovery_y1", "n_discovery"),
                ("VALIDATION", "validation_y0", "validation_y1", "n_validation"),
                ("HOLDOUT", "holdout_y0", "holdout_y1", "n_holdout"),
            ],
            "split_claims": [
                "discovery_y0",
                "discovery_y1",
                "n_discovery",
                "validation_y0",
                "validation_y1",
                "n_validation",
                "holdout_y0",
                "holdout_y1",
                "n_holdout",
            ],
            "holdout_tpl": "{holdout_read_once}",
        },
        narration=(
            "{n_trades:,} simulated trades, split before any result was read: discovery, validation, "
            "and a holdout read once, at the end."
        ),
        variants=M | L,
    ),
    # --- results ----------------------------------------------------------------
    SceneSpec(
        id="replay",
        role="results",
        component="replay",
        seconds=9.0,
        headline="REPLAY",
        params={"requires": "replay"},
        narration="Here is one of those trades, bar by bar, as the backtest saw it.",
        variants=M | L,
    ),
    SceneSpec(
        id="exits",
        short_narration="Only {target_share_all:.1%} ever reached the {rule_target_multiple:.0f}R target.",
        role="results",
        component="exit_counter",
        seconds=7.0,
        headline="HOW {n_trades:,} TRADES ENDED",
        params={
            "rows": [
                ("STOP", "stop_n_all", "stop_share_all", "red"),
                ("TIME EXIT", "close_n_all", "close_share_all", "gold"),
                (
                    "{rule_target_multiple:.0f}R TARGET",
                    "target_n_all",
                    "target_share_all",
                    "green",
                ),
            ],
            "row_claims": [
                "stop_n_all",
                "stop_share_all",
                "close_n_all",
                "close_share_all",
                "target_n_all",
                "target_share_all",
            ],
            "row_tpls": ["{rule_target_multiple:.0f}R TARGET"],
            "footer_tpl": "share of all {n_trades:,} trades · full sample",
        },
        narration=(
            "{stop_share_all:.1%} hit the stop. Only {target_share_all:.1%} ever reached the {rule_target_multiple:.0f}R target. "
            "The other {close_share_all:.1%} ran out the clock."
        ),
    ),
    SceneSpec(
        id="contribution",
        short_narration="The time exit earns {close_rpt_all:.2f} R a trade. The target, just {target_rpt_all:.2f}.",
        role="results",
        component="r_contribution",
        seconds=7.0,
        finding="time_exit_engine",
        headline="WHERE THE R COMES FROM",
        params={
            "rows": [
                ("{rule_target_multiple:.0f}R TARGET", "target_rpt_all", "green"),
                ("TIME EXIT", "close_rpt_all", "gold"),
                ("STOP", "stop_rpt_all", "red"),
                ("NET, BEFORE COSTS", "expectancy_gross_all", "text"),
            ],
            "row_claims": [
                "target_rpt_all",
                "close_rpt_all",
                "stop_rpt_all",
                "expectancy_gross_all",
            ],
            "row_tpls": ["{rule_target_multiple:.0f}R TARGET"],
            "callout_tpl": "The time exit earns {close_vs_target_ratio:.1f}× what the {rule_target_multiple:.0f}R target does.",
            "unit_tpl": "R per trade taken · {n_trades:,} trades",
        },
        narration=(
            "Per trade taken, the {rule_target_multiple:.0f}R target adds {target_rpt_all:.2f} R. "
            "The humble time exit adds {close_rpt_all:.2f} R, more than twice as much. "
            "It's not a lottery ticket. It's a trade that survives the day."
        ),
    ),
    SceneSpec(
        id="distribution",
        role="results",
        component="distribution",
        seconds=5.6,
        finding="time_exit_engine",
        headline="WHAT A TRADE THAT SURVIVES PAYS",
        params={
            "q_claims": [
                "close_p05",
                "close_p25",
                "close_p50",
                "close_p75",
                "close_p95",
            ],
            "n_tpl": "R at the close · quantiles of {close_n_all:,} time exits",
        },
        narration="A trade that reaches the close pays a median of {close_p50:.1f} R. Only a small tail ends below zero.",
        variants=M | L,
    ),
    SceneSpec(
        id="decay",
        role="results",
        component="split_decay",
        seconds=7.0,
        finding="target_decay",
        headline="ONLY THE {rule_target_multiple:.0f}R CHANNEL FADES",
        params={
            "series": [
                (
                    "TIME EXIT",
                    [
                        "close_rpt_discovery",
                        "close_rpt_validation",
                        "close_rpt_holdout",
                    ],
                    "gold",
                ),
                (
                    "{rule_target_multiple:.0f}R TARGET",
                    [
                        "target_rpt_discovery",
                        "target_rpt_validation",
                        "target_rpt_holdout",
                    ],
                    "green",
                ),
            ],
            "series_claims": [
                "close_rpt_discovery",
                "close_rpt_validation",
                "close_rpt_holdout",
                "target_rpt_discovery",
                "target_rpt_validation",
                "target_rpt_holdout",
                "discovery_y0",
                "discovery_y1",
                "validation_y0",
                "validation_y1",
                "holdout_y0",
                "holdout_y1",
            ],
            "series_tpls": ["{rule_target_multiple:.0f}R TARGET"],
        },
        narration=(
            "And across the three periods, the {rule_target_multiple:.0f}R channel shrinks from {target_rpt_discovery:.2f} "
            "to {target_rpt_holdout:.2f} R a trade, while the time exit holds steady."
        ),
        variants=L,
    ),
    SceneSpec(
        id="gap",
        role="results",
        component="gap_condition",
        seconds=7.4,
        finding="gap_condition",
        headline="ONE CONDITION SURVIVED EVERYTHING",
        params={
            "lift_tpl": "{gap_lift:+.3f}R",
            "t_tpl": "t = {gap_lift_t:.2f}",
            "wf_tpl": "{gap_wf_pos} of {gap_wf_years} walk-forward years positive",
            "be_claim": "breakeven_gap",
            "cost_claim": "realistic_cost",
        },
        narration=(
            "Mornings that open on a large overnight gap lift the result by {gap_lift:.2f} R a trade, "
            "and it holds in {gap_wf_pos} of {gap_wf_years} walk-forward years. "
            "But even that breaks even at {breakeven_gap:.2f} basis points."
        ),
        variants=L,
    ),
    SceneSpec(
        id="false_discovery",
        role="results",
        component="false_discovery",
        seconds=7.4,
        finding="false_discovery",
        headline="THE STRONGEST STATISTIC WAS A FALSE DISCOVERY",
        params={
            "t_claim": "wom_t",
            "null_claim": "null_max_t_p95",
            "p_tpl": "permutation p = {wom_p}",
            "wf_tpl": "walk-forward lift {wom_wf_lift:+.3f}R",
        },
        narration=(
            "And the single strongest statistic among {n_features} features, week of the month, "
            "cleared the permutation test, then failed validation. It did not survive out-of-sample data."
        ),
        variants=L,
    ),
    # --- twists -----------------------------------------------------------------
    SceneSpec(
        id="twist_costs",
        short_narration="Before costs, {expectancy_gross_all:.3f} R a trade. At a realistic {realistic_cost} basis points, {exp_all_3bps:.3f}.",
        role="twist",
        component="cost_impact",
        seconds=9.4,
        finding="costs_decide",
        headline="NOW ADD COSTS",
        params={
            "series": [
                (
                    "ALL TRADES",
                    ["exp_all_0bps", "exp_all_1bps", "exp_all_3bps", "exp_all_5bps"],
                    "text",
                    "breakeven_all",
                ),
                (
                    "BEST CONDITION",
                    ["exp_gap_0bps", "exp_gap_1bps", "exp_gap_3bps", "exp_gap_5bps"],
                    "gold",
                    "breakeven_gap",
                ),
            ],
            "series_claims": [
                "exp_all_0bps",
                "exp_all_1bps",
                "exp_all_3bps",
                "exp_all_5bps",
                "exp_gap_0bps",
                "exp_gap_1bps",
                "exp_gap_3bps",
                "exp_gap_5bps",
                "breakeven_all",
                "breakeven_gap",
                "realistic_cost",
            ],
            "realistic_claim": "realistic_cost",
            "realistic_tpl": "REALISTIC ≈ {realistic_cost} BPS",
            "callout_tpl": "Holdout break-even: {breakeven_holdout:.2f} bps round trip",
        },
        narration=(
            "Now add trading costs. Before costs it makes {expectancy_gross_all:.3f} R a trade. "
            "At a realistic {realistic_cost} basis point round trip, that becomes {exp_all_3bps:.3f} R. "
            "In the holdout, it breaks even at just {breakeven_holdout:.2f} basis points."
        ),
    ),
    SceneSpec(
        id="twist_false_discovery",
        role="twist",
        component="false_discovery",
        seconds=7.4,
        finding="false_discovery",
        headline="THE STRONGEST STATISTIC WAS A FALSE DISCOVERY",
        params={
            "t_claim": "wom_t",
            "null_claim": "null_max_t_p95",
            "p_tpl": "permutation p = {wom_p}",
            "wf_tpl": "walk-forward lift {wom_wf_lift:+.3f}R",
        },
        narration="The strongest statistic in the study cleared the permutation test, then failed validation.",
    ),
    # --- conclusion -------------------------------------------------------------
    SceneSpec(
        id="verdict",
        short_narration="Verdict: discovery only. {verdict!c}.",
        role="conclusion",
        component="verdict",
        seconds=5.6,
        headline="VERDICT",
        lines=("{verdict!c}.", "{discovery_only}"),
        params={"status_tpl": "DISCOVERY ONLY · NO EDGE AFTER COSTS"},
        narration=(
            "The verdict: discovery only. The pattern is real, but it is too small to survive costs, "
            "and {verdict}."
        ),
    ),
    # --- ending -----------------------------------------------------------------
    SceneSpec(
        id="outro",
        short_narration="Got a trading idea? Send it. We'll test it.",
        role="ending",
        component="outro",
        seconds=4.6,
        headline="Got a trading idea?",
        lines=("Send it in. We'll test it, and show you if it fails.",),
        params={"source_tpl": "Every number here links to {experiment_id}'s evidence."},
        narration="Got a trading idea? Send it in. We'll test it, and show you if it fails.",
    ),
)

CAPTION = (
    "{experiment_id}: a published {rule_target_multiple:.0f}R breakout rule, {n_trades:,} backtest trades. "
    "What pays for its losses isn't what the name says, and costs decide everything. "
    "Simulated on historical data. Not live trading. Not financial advice."
)

HASHTAGS = (
    "#quant",
    "#backtesting",
    "#tradingresearch",
    "#daytrading",
    "#openingrange",
    "#aurum",
)

THUMBNAIL = {
    "kicker_tpl": "{experiment_id} · {n_trades:,} BACKTEST TRADES",
    "stat_tpl": "{target_share_all:.1%}",
    "stat_label_tpl": "reached the {rule_target_multiple:.0f}R target",
    "question_tpl": "So what paid for the losses?",
}

SPEC = StorySpec(scenes=SCENES, caption=CAPTION, hashtags=HASHTAGS, thumbnail=THUMBNAIL)
