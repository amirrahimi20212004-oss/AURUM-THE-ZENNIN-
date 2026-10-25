"""P812 — Edge Concentration Atlas v1, as video evidence.

What P812 committed: an aggregate atlas (`atlas.json`) and its write-up
(`00-atlas.md`). What it did not commit: the per-trade rows. Those were
pickled to a session scratchpad (`p812-panel.pickle`) built from LSE
five-minute bars fetched through the `/vault` API, and neither the pickle
nor the bar cache was ever checked in. The `/vault` endpoints now answer
HTTP 410. So every trade, candle and equity field below is `Unavailable`
and this experiment gets a statistics video, not a price replay.

Pinned to the last commit that touched `docs/evidence/p812/` on the
branch the work was done on. Nothing here is read from a working tree.
"""

from __future__ import annotations

from ..contract import (
    Claim,
    ExecutionKind,
    Field,
    Finding,
    Unavailable,
    Verdict,
    VideoEvidence,
)
from ..sources import GitEvidence
from .base import Adapter, ClaimBook

ATLAS = "docs/evidence/p812/atlas.json"
DOC = "docs/evidence/p812/00-atlas.md"
RULES = "apps/core/scripts/research/p804/rules.py"
PANEL = "apps/core/scripts/research/p812/panel.py"

SIM = ExecutionKind.SIMULATED_EXECUTION
METHOD = ExecutionKind.METHODOLOGY

NO_LEDGER = (
    "P812 never committed per-trade rows. panel.py pickled them to a session "
    "scratchpad (p812-panel.pickle) from LSE bars cached alongside it; neither file "
    "is in the repository, and the LSE /vault endpoint that served the bars now "
    "returns HTTP 410 (checked 2026-10-25)."
)


class P812(Adapter):
    experiment_id = "P812"
    commit = "616844d3c6af55da4f2694244aff0c1f3c44b180"
    branch = "claude/eager-tesla-90orqs"
    title = "Edge Concentration Atlas v1"

    def build(self, ev: GitEvidence) -> VideoEvidence:
        b = ClaimBook(ev)
        j = b.json

        # --- what was tested ---------------------------------------------
        b.code(
            "rule_target_multiple",
            "Target as a multiple of risk",
            RULES,
            "TARGET_MULTIPLE",
        )
        for key, label in [
            ("opening_range", "Opening range"),
            ("direction", "Direction"),
            ("entry", "Entry"),
            ("stop", "Stop"),
            ("target", "Target"),
            ("time_exit", "Time exit"),
            ("costs", "Costs as published"),
        ]:
            b.code(f"rule_{key}", label, RULES, "PUBLISHED", key)
        b.quote(
            "rule_tie_break",
            "Stop and target in the same bar",
            RULES,
            '"question": "Stop and target are both inside the same 5-minute bar. Which first?"',
            note="P804 resolves it as the stop: OHLC does not record the path.",
        )
        b.quote(
            "rule_stop_fill",
            "Gapped stops",
            RULES,
            '"decision": "Fill at the stop price, not the gapped price."',
            note="Flatters the strategy, deliberately; P804 flags it.",
        )
        b.quote(
            "paper_citation",
            "Published source of the rule",
            RULES,
            "Zarattini, C. and Aziz, A. (2023)",
        )
        b.quote(
            "prereg",
            "Pre-registration",
            DOC,
            "Declared before any result was read, and never changed:",
        )
        b.quote(
            "holdout_read_once",
            "Holdout discipline",
            DOC,
            "read once, at the end, with nothing chosen in view",
        )
        b.quote(
            "rule_source",
            "Source of the rule",
            DOC,
            "The object is **P804's reconstruction of the published five-minute",
        )

        j("n_trades", "Trades scored", ATLAS, "/population/trades")
        j("n_instruments", "Instruments", ATLAS, "/population/instruments", kind=METHOD)
        j(
            "n_features",
            "Pre-trade features examined",
            ATLAS,
            "/population/features",
            kind=METHOD,
        )
        j(
            "window_start",
            "First scored session",
            ATLAS,
            "/population/window/0",
            kind=METHOD,
        )
        j(
            "window_end",
            "Last scored session",
            ATLAS,
            "/population/window/1",
            kind=METHOD,
        )
        b.quote(
            "universe",
            "Universe",
            DOC,
            "The population is **P810's fifteen instruments over 2008–2026**: QQQ,",
        )
        for split in ("discovery", "validation", "holdout"):
            j(f"n_{split}", f"Trades, {split}", ATLAS, f"/population/splits/{split}")
            j(
                f"{split}_y0",
                f"{split} first year",
                ATLAS,
                f"/population/split_years/{split}/0",
                kind=METHOD,
            )
            j(
                f"{split}_y1",
                f"{split} last year",
                ATLAS,
                f"/population/split_years/{split}/1",
                kind=METHOD,
            )

        # --- exits: where the R comes from ---------------------------------
        for split in ("all", "discovery", "validation", "holdout"):
            for ch in ("target", "stop", "close"):
                base = f"/payout_channels/{split}/channels/{ch}"
                j(f"{ch}_n_{split}", f"{ch} exits, {split}", ATLAS, f"{base}/n")
                j(
                    f"{ch}_share_{split}",
                    f"{ch} share of trades, {split}",
                    ATLAS,
                    f"{base}/share_of_trades",
                )
                j(
                    f"{ch}_rpt_{split}",
                    f"{ch} R per trade taken, {split}",
                    ATLAS,
                    f"{base}/r_per_trade_taken",
                    unit="R",
                )
            j(
                f"total_r_{split}",
                f"Total gross R, {split}",
                ATLAS,
                f"/payout_channels/{split}/total_r",
                unit="R",
            )
        j(
            "close_mean_r",
            "Mean R of a time exit",
            ATLAS,
            "/payout_channels/all/channels/close/mean_r",
            unit="R",
        )
        for q in ("p05", "p25", "p50", "p75", "p95"):
            j(
                f"close_{q}",
                f"Time-exit R, {q}",
                ATLAS,
                f"/payout_channels/all/close_exit_quantiles/{q}",
                unit="R",
            )

        b.derive(
            "expectancy_gross_all",
            "Gross expectancy per trade, all trades",
            "r / n",
            {"r": "total_r_all", "n": "n_trades"},
            unit="R",
        )
        b.derive(
            "close_vs_target_ratio",
            "Time-exit R per trade over 10R-target R per trade",
            "c / t",
            {"c": "close_rpt_all", "t": "target_rpt_all"},
        )

        # --- friction --------------------------------------------------------
        gap = "/phase7_9_gauntlet/gap_abs_pct_high_half"
        for bps in ("0bps", "1bps", "3bps", "5bps"):
            j(
                f"exp_all_{bps}",
                f"Expectancy, all trades, {bps} round trip",
                ATLAS,
                f"{gap}/ladder/{bps}/all/expectancy",
                unit="R",
            )
            j(
                f"exp_gap_{bps}",
                f"Expectancy, wide-gap half, {bps}",
                ATLAS,
                f"{gap}/ladder/{bps}/selected/expectancy",
                unit="R",
            )
        b.derive(
            "breakeven_all",
            "Break-even round trip, all trades",
            "e0 / (e0 - e1)",
            {"e0": "exp_all_0bps", "e1": "exp_all_1bps"},
            unit="bps",
            note="Expectancy is linear in a per-trade cost, so two ladder points fix it.",
        )
        b.derive(
            "breakeven_gap",
            "Break-even round trip, wide-gap half",
            "e0 / (e0 - e1)",
            {"e0": "exp_gap_0bps", "e1": "exp_gap_1bps"},
            unit="bps",
        )
        b.quote(
            "doc_breakeven_gap",
            "Document: best single condition",
            DOC,
            "condition reaches **1.87 bps**",
            value=1.87,
            unit="bps",
            kind=SIM,
        )
        b.quote(
            "realistic_cost",
            "Realistic retail round trip (P810, cited by P812)",
            DOC,
            "trip at about **3 bps**. The improvement is real, replicable, and",
            value=3,
            unit="bps",
            kind=METHOD,
        )
        qs = "/quality_score/evaluation/holdout/baseline"
        j(
            "holdout_exp_0bps",
            "Holdout expectancy, gross",
            ATLAS,
            f"{qs}/0bps/expectancy",
            unit="R",
        )
        j("holdout_t_0bps", "Holdout t-statistic, gross", ATLAS, f"{qs}/0bps/t")
        j(
            "holdout_exp_1bps",
            "Holdout expectancy, 1 bp",
            ATLAS,
            f"{qs}/1bps/expectancy",
            unit="R",
        )
        j(
            "holdout_exp_3bps",
            "Holdout expectancy, 3 bps",
            ATLAS,
            f"{qs}/3bps/expectancy",
            unit="R",
        )
        b.derive(
            "breakeven_holdout",
            "Break-even round trip, holdout",
            "e0 / (e0 - e1)",
            {"e0": "holdout_exp_0bps", "e1": "holdout_exp_1bps"},
            unit="bps",
        )

        # --- the gap condition (robust, insufficient) ---------------------------
        j(
            "gap_lift",
            "Wide-gap half minus the rest",
            ATLAS,
            f"{gap}/full/difference",
            unit="R",
        )
        j("gap_lift_t", "t of that difference", ATLAS, f"{gap}/full/t_difference")
        j("gap_wf_years", "Walk-forward years", ATLAS, f"{gap}/walk_forward/years")
        j(
            "gap_wf_pos",
            "Walk-forward years positive",
            ATLAS,
            f"{gap}/walk_forward/years_positive",
        )
        j(
            "gap_wf_lift",
            "Walk-forward pooled lift",
            ATLAS,
            f"{gap}/walk_forward/pooled_lift",
            unit="R",
        )
        j(
            "gap_survives",
            "Gap condition survives the gauntlet",
            ATLAS,
            f"{gap}/verdict/survives",
        )

        # --- the false discovery -------------------------------------------------
        wk = "/phase7_9_gauntlet/cal_week_of_month_low_half"
        j(
            "wom_feature",
            "Feature",
            ATLAS,
            "/phase8_multiplicity/0bps/results/15/feature",
            kind=METHOD,
        )
        j("wom_t", "Week-of-month t", ATLAS, "/phase8_multiplicity/0bps/results/15/t")
        j(
            "wom_p",
            "Permutation p",
            ATLAS,
            "/phase8_multiplicity/0bps/results/15/p_permutation_t",
        )
        j(
            "null_max_t_p95",
            "Null maximum |t|, 95th pct",
            ATLAS,
            "/phase8_multiplicity/0bps/null_max_t_p95",
        )
        j(
            "wom_validation_positive",
            "Week-of-month positive in validation",
            ATLAS,
            f"{wk}/verdict/validation_positive",
        )
        j("wom_survives", "Week-of-month survives", ATLAS, f"{wk}/verdict/survives")
        j(
            "wom_wf_lift",
            "Week-of-month walk-forward lift",
            ATLAS,
            f"{wk}/walk_forward/pooled_lift",
            unit="R",
        )

        # --- verdict ------------------------------------------------------------
        verdict_claim = b.quote(
            "verdict",
            "Verdict, quoted",
            DOC,
            "no filter is recommended for deployment",
            kind=METHOD,
        )
        b.quote(
            "discovery_only",
            "Status",
            DOC,
            "Discovery only. No rule modification was made, no parameter was tuned,",
            kind=METHOD,
        )

        c = b.claims
        fields: dict[str, Field] = {
            "experiment_id": Claim(
                "experiment_id", "Experiment", "P812", METHOD, (ev.ref(DOC, "L1"),)
            ),
            "strategy_name": c["rule_source"],
            "hypothesis": Claim(
                "hypothesis",
                "Question",
                "Which market states contain the edge, and which destroy",
                METHOD,
                (
                    ev.text_line(
                        DOC, "**Question.** Which market states contain the edge"
                    )[1],
                ),
            ),
            "market": c["universe"],
            "instruments": c["n_instruments"],
            "timeframe": c["rule_opening_range"],
            "test_period": c["window_start"],
            "trade_count": c["n_trades"],
            "parameters": c["rule_target_multiple"],
            "trade_timestamps": Unavailable("trade_timestamps", NO_LEDGER),
            "entry_exit_prices": Unavailable("entry_exit_prices", NO_LEDGER),
            "stop_and_target_levels": Unavailable("stop_and_target_levels", NO_LEDGER),
            "trade_outcomes": c["stop_n_all"],
            "r_multiples": c["close_p50"],
            "equity_curve": Unavailable(
                "equity_curve",
                "No per-trade sequence was committed, so no equity path can be drawn. "
                "An aggregate is not a curve and none is synthesised.",
            ),
            "win_rate": Unavailable(
                "win_rate",
                "P812 records exits by channel, not the sign of each time exit across the "
                "full sample; a win rate would have to be estimated, so it is not shown.",
            ),
            "profit_factor": Unavailable(
                "profit_factor",
                "Requires gross winning and gross losing R separately; P812 records time "
                "exits only as a net sum.",
            ),
            "expectancy": c["expectancy_gross_all"],
            "max_drawdown": Unavailable(
                "max_drawdown",
                "P812 reports drawdown only for quality-score slices, not for the "
                "unfiltered rule.",
            ),
            "transaction_costs": c["realistic_cost"],
            "slippage": c["rule_stop_fill"],
            "out_of_sample": c["holdout_exp_0bps"],
            "verdict": verdict_claim,
            "evidence_references": Claim(
                "evidence_references",
                "Evidence file",
                ATLAS,
                METHOD,
                (ev.ref(ATLAS, ""),),
            ),
        }
        for name in ("experiment_id", "hypothesis", "evidence_references"):
            fc = fields[name]
            assert isinstance(fc, Claim)
            c[fc.id] = fc

        findings = (
            Finding(
                "time_exit_engine",
                "The 10R strategy is paid by its time exit",
                (
                    "close_rpt_all",
                    "target_rpt_all",
                    "close_vs_target_ratio",
                    "close_p50",
                ),
                strength="descriptive",
                surprise=0.9,
            ),
            Finding(
                "target_decay",
                "Only the 10R channel decays across splits",
                (
                    "target_rpt_discovery",
                    "target_rpt_validation",
                    "target_rpt_holdout",
                    "close_rpt_discovery",
                    "close_rpt_validation",
                    "close_rpt_holdout",
                ),
                strength="oos",
                surprise=0.6,
            ),
            Finding(
                "costs_decide",
                "Gross positive, net negative at a realistic cost",
                (
                    "expectancy_gross_all",
                    "exp_all_3bps",
                    "breakeven_holdout",
                    "breakeven_gap",
                    "realistic_cost",
                ),
                strength="oos",
                surprise=0.8,
                decides_verdict=True,
            ),
            Finding(
                "gap_condition",
                "One condition survives everything, and is still too small",
                (
                    "gap_lift",
                    "gap_lift_t",
                    "gap_wf_pos",
                    "gap_wf_years",
                    "breakeven_gap",
                    "realistic_cost",
                ),
                strength="oos",
                surprise=0.5,
            ),
            Finding(
                "false_discovery",
                "The strongest statistic in the study was a false discovery",
                (
                    "wom_t",
                    "wom_p",
                    "null_max_t_p95",
                    "wom_validation_positive",
                    "wom_wf_lift",
                ),
                strength="refuted",
                surprise=0.7,
            ),
        )

        evidence = VideoEvidence(
            experiment_id=self.experiment_id,
            title=self.title,
            source_commit=self.commit,
            claims=c,
            fields=fields,
            findings=findings,
            verdict=Verdict(
                summary=verdict_claim,
                profitable_edge=False,
                gates_passed=False,
                status="discovery only",
            ),
            trades=Unavailable("trades", NO_LEDGER),
            candles=Unavailable("candles", NO_LEDGER),
            equity_curve=fields["equity_curve"],
            execution_kind=SIM,
            notes=[
                "Reference figures supplied with the brief (76.3% stop, 20.5% time, 3.2% "
                "target) are P812's discovery split (2008-2016, 23,690 trades), not the "
                "58,459-trade sample they were paired with. This video uses the full "
                "sample throughout and states the denominator on screen.",
            ],
        )
        evidence.check_complete()
        return evidence

    def cross_checks(self, ev: VideoEvidence) -> list[tuple[str, bool, str]]:
        def v(cid: str) -> float:
            x = ev.claim(cid).value
            assert isinstance(x, int | float)
            return float(x)

        out: list[tuple[str, bool, str]] = []
        for split in ("all", "discovery", "validation", "holdout"):
            n = v("n_trades") if split == "all" else v(f"n_{split}")
            total = sum(v(f"{ch}_n_{split}") for ch in ("target", "stop", "close"))
            out.append(
                (
                    f"exit counts sum to trades ({split})",
                    total == n,
                    f"{total:.0f} vs {n:.0f}",
                )
            )
            r = (
                10 * v(f"target_n_{split}")
                - v(f"stop_n_{split}")
                + v(f"close_rpt_{split}") * n
            )
            out.append(
                (
                    f"channel R sums to total R ({split})",
                    abs(r - v(f"total_r_{split}")) < 1.0,
                    f"{r:.1f} vs {v(f'total_r_{split}'):.1f}",
                )
            )
        parts = v("n_discovery") + v("n_validation") + v("n_holdout")
        out.append(
            (
                "splits sum to the sample",
                parts == v("n_trades"),
                f"{parts:.0f} vs {v('n_trades'):.0f}",
            )
        )
        hold = v("total_r_holdout") / v("n_holdout")
        out.append(
            (
                "holdout mean agrees across two atlas sections",
                abs(hold - v("holdout_exp_0bps")) < 1e-4,
                f"{hold:.5f} vs {v('holdout_exp_0bps'):.5f}",
            )
        )
        gross = v("expectancy_gross_all")
        out.append(
            (
                "gross expectancy agrees with the cost ladder",
                abs(gross - v("exp_all_0bps")) < 1e-4,
                f"{gross:.5f} vs {v('exp_all_0bps'):.5f}",
            )
        )
        for derived, stated, digits in (("breakeven_gap", "doc_breakeven_gap", 2),):
            out.append(
                (
                    f"{derived} matches the document",
                    round(v(derived), digits) == v(stated),
                    f"{v(derived):.4f} vs {v(stated)}",
                )
            )
        return out
