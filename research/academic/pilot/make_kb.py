"""Academic pilot -> M-R1 knowledge base (one advisory entry per mechanism family tested).

Every claim is copied from pilot_results.json by path, so test_knowledge can check it against the frozen output.
Regime coverage uses the pilot's own causal labels (vol_state as in M-R1: 20-session volatility percentile over 252
sessions; long_trend: sign of the trailing 252-session return). governed_regime was not computed for the pilot, so it
is absent and every advisory from these entries is OUT_OF_SCOPE until it is: a conservative default.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np

import repro as R

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
KB_DIR = ROOT / "research/market_intelligence/knowledge_base"
RES = "research/academic/pilot/pilot_results.json"
J = json.load(open(ROOT / RES))


def git_time(ref):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", "-s", "--format=%cI", ref], text=True).strip()


FREEZE = "474da11"
T_FREEZE = git_time(FREEZE)
T_DONE = "2026-11-11T23:25:36+00:00"            # pilot_results.json written by the single frozen run


def get(path):
    d = J
    for k in path:
        d = d[k]
    return d


def claim(cid, text, unit, path, n=None):
    d = get(path)
    c = dict(id=cid, text=text, unit=unit, post_hoc=False, source=dict(file=RES, path=path))
    if isinstance(d, dict):
        c.update(estimate=d["est"], ci95=[d["lo"], d["hi"]], n=d.get("n", n))
    else:
        c.update(estimate=d)
        if n is not None:
            c["n"] = n
    return c


def coverage(D, idx):
    lab = D.loc[D.index.intersection(idx)]
    tr = D.R.rolling(252, min_periods=252).sum().shift(1).reindex(lab.index)
    lt = np.where(tr.isna(), "insufficient_history", np.where(tr > 0, "up", "down"))
    vs = lab.vol_state.replace("unclassified", "insufficient_history")
    share = lambda s: {k: round(float(v), 4) for k, v in s.value_counts(normalize=True).sort_index().items()}
    import pandas as pd
    return dict(long_trend=share(pd.Series(lt)), vol_state=share(vs), n_units=int(len(lab)),
                basis="pilot causal labels at the previous regular-session close; governed_regime not computed")


def entry(fid, name, rows, outcome, types, statements, claims, tags, decision_tags, cov, not_covered, revisit,
          in_scope, out_scope, checks, do_not, timeframe, definitions, mechanism_papers):
    lifecycle = [dict(status="created", at=T_FREEZE, ref=f"commit {FREEZE} (rules frozen before any outcome)"),
                 dict(status="running", at=T_FREEZE, ref="single frozen run"),
                 dict(status="completed", at=T_DONE, ref="pilot_results.json; results commit")]
    refs = [dict(kind="experiment_registry", reference_id=r, description="research/two_model/EXPERIMENT_REGISTRY.csv row") for r in rows]
    refs += [dict(kind="preregistration", reference_id=f"research/academic/pilot/PILOT_PREREG.md@{FREEZE}", description="frozen rules"),
             dict(kind="report", reference_id="research/academic/pilot/PILOT_REPORT.md", description="pilot report"),
             dict(kind="results_file", reference_id=RES, description="every statistic of the frozen run"),
             dict(kind="extraction_record", reference_id="research/academic/pilot/hypotheses.json", description="claims, provenance and quotes")]
    return dict(
        schema="mr1-knowledge-0.1", finding_id=fid,
        experiment=dict(experiment_id=fid.replace("KB-", "").rsplit("-2026", 1)[0], experiment_name=name,
                        experiment_type="academic_reproduction_development_stage", source_module="research.academic.pilot",
                        related_hypothesis="; ".join(mechanism_papers), related_relationship=None, related_strategy=None,
                        dataset_reference="Databento GLBX.MDP3 ohlcv-1m NQ, full Globex session, 2017-04-03..2021-12-31 (held; $0; explored DEV)",
                        parameter_reference=f"research/academic/pilot/PILOT_PREREG.md @ {FREEZE}", lifecycle=lifecycle,
                        status_meaning="'completed' only: the owner has not reviewed this pilot. Development evidence; never validated."),
        result=dict(outcome=outcome, confidence=None,
                    confidence_note="not assigned; the intervals in lesson.claims carry the uncertainty",
                    validation_status="exploratory_not_validated", learned_at=T_DONE, summary=statements[types[0]],
                    evidence_references=refs),
        lesson=dict(types=types, statements=statements, claims=claims, post_hoc_observations=[]),
        scope=dict(instruments=["NQ"], venue="CME Globex", sessions="see definitions", timeframe=timeframe,
                   evidence_window=["2017-04-03", "2021-12-31"], definitions=definitions, pattern_tags=tags,
                   decision_tags=decision_tags, regime_coverage=cov),
        validity=dict(evidence_strength="exploratory", data_previously_explored=True, permanent_rule=False,
                      not_covered=not_covered + ["any period after 2021", "instruments other than NQ",
                                                 "falling markets: NQ's trailing one-year return was negative on almost no day of the window"],
                      revisit_only_if=revisit, review_after="2027-11-11T00:00:00+00:00"),
        guidance=dict(effect="ADVISORY_ONLY", when_matched_in_scope=in_scope, when_matched_out_of_scope=out_scope,
                      required_checks=checks, do_not=do_not + ["use this finding inside a replay dated before it was learned",
                                                               "treat development evidence as validation"]))


def main():
    P = R.Prices(R.OD.build())
    D = R.daily_frame(P)
    days = D.index[D.prev_c1600.notna()]
    cal = R.calendar()
    fomc = R.h08_pre_announcement(D, cal["FOMC"], 13, 45)
    fomc_days = fomc.index[fomc.event]
    selloff = R.h16_european_open(D)
    res = J["results"]
    OUT_SCOPE = ["The evidence does not cover these conditions or this instrument. Treat it as background only.",
                 "Any test here needs its own preregistration on data this pilot did not use."]
    NEW_DATA = ["data no earlier Aurum test of this mechanism has used (2010-2016 NQ, or another market), under a new preregistration"]
    E = []

    E.append(entry("KB-AP-VF-2026-11", "Realized-volatility forecasting (ABDL 2003 reproduction on NQ)", ["AP-H23"],
        "development_support_not_validated", ["DEVELOPMENT_SUPPORT_NOT_VALIDATED"],
        {"DEVELOPMENT_SUPPORT_NOT_VALIDATED": (
            "A long-memory model of daily realized volatility from 30-minute NQ returns forecast next-day realized variance better "
            "than GARCH(1,1) on daily returns out of sample (2020-2021, parameters frozen on 2017-2019): QLIKE "
            f"{res['H23']['qlike']['VAR_RV']:.3f} vs {res['H23']['qlike']['GARCH']:.3f} (Diebold-Mariano t = {res['H23']['dm_vs_VAR_RV']['GARCH']['t']:.2f}), "
            f"Mincer-Zarnowitz R2 {res['H23']['mz']['VAR_RV']['r2']:.2f} vs {res['H23']['mz']['GARCH']['r2']:.2f}. "
            "This agrees with the paper and the wider literature. It is a forecasting result, not a trading edge, and the "
            "out-of-sample years include the 2020 volatility shock.")},
        [claim("qlike_var_rv", "QLIKE loss, long-memory realized-volatility model", "QLIKE", ["results", "H23", "qlike", "VAR_RV"], 403),
         claim("qlike_garch", "QLIKE loss, GARCH(1,1)", "QLIKE", ["results", "H23", "qlike", "GARCH"], 403),
         claim("dm_t_vs_garch", "Diebold-Mariano t (positive = realized-volatility model better)", "t", ["results", "H23", "dm_vs_VAR_RV", "GARCH", "t"]),
         claim("mz_r2_var_rv", "Mincer-Zarnowitz R2, long-memory model", "R2", ["results", "H23", "mz", "VAR_RV", "r2"], 403),
         claim("mz_r2_garch", "Mincer-Zarnowitz R2, GARCH(1,1)", "R2", ["results", "H23", "mz", "GARCH", "r2"], 403)],
        ["realized_volatility_forecast", "volatility_model_choice", "long_memory_volatility"], ["risk_sizing_input"],
        coverage(D, D.index[D.index >= "2020-01-01"]),
        ["horizons beyond one day", "use of the forecast for sizing or stops (not tested)"],
        NEW_DATA + ["a proposal to use the forecast in a decision, tested for its effect on that decision"],
        ["Prefer an intraday realized-volatility forecast over daily-return GARCH as a volatility input, and say it is development evidence.",
         "A volatility forecast is not a directional signal."],
        OUT_SCOPE, ["Compare against GARCH and RiskMetrics with QLIKE and Mincer-Zarnowitz on data not used here."],
        ["infer return predictability from volatility predictability"],
        "daily; 30-minute returns inside each Globex session",
        "RV = sum of squared 30-minute log returns 18:00-17:00 ET; model AR(5) on (1-L)^d log sqrt(RV), d by GPH on 2017-2019",
        ["Andersen, Bollerslev, Diebold & Labys 2003"]))

    E.append(entry("KB-AP-VM-2026-11", "Volatility-managed NQ exposure (Moreira & Muir 2017 transfer)", ["AP-H20"],
        "no_risk_adjusted_benefit_in_development_data", ["SCOPED_NEGATIVE_RESULT"],
        {"SCOPED_NEGATIVE_RESULT": (
            "Scaling monthly NQ exposure by the inverse of the previous month's realized variance lowered the Sharpe ratio from "
            f"{res['H20']['inv_var']['sharpe_buy_hold']:.2f} to {res['H20']['inv_var']['sharpe']:.2f} at equal volatility "
            f"(gain interval {res['H20']['inv_var']['sharpe_gain_ci'][0]:.2f} to {res['H20']['inv_var']['sharpe_gain_ci'][1]:.2f}), with a deeper drawdown and a worse "
            "worst month. In 2017-2021 high-volatility months, above all March 2020, were followed by strong rebounds that the rule "
            "under-owned. 52 months, one market, one sharp V-shaped crash: this argues against assuming the published benefit on NQ "
            "in similar conditions; it does not show volatility management fails in long bear markets, which the sample lacks.")},
        [claim("sharpe_gain_inv_var", "Sharpe(managed, 1/RV) minus Sharpe(buy-and-hold)", "Sharpe", ["results", "H20", "inv_var", "sharpe_gain"], 52),
         claim("sharpe_gain_inv_vol", "Sharpe(managed, 1/vol) minus Sharpe(buy-and-hold) (sensitivity)", "Sharpe", ["results", "H20", "inv_vol", "sharpe_gain"], 52),
         claim("alpha_inv_var", "Annual alpha against buy-and-hold", "return per year", ["results", "H20", "inv_var", "alpha_annual"], 52),
         claim("max_dd_inv_var", "Maximum drawdown, managed", "return", ["results", "H20", "inv_var", "max_dd"], 52),
         claim("max_dd_buy_hold", "Maximum drawdown, buy-and-hold", "return", ["results", "H20", "inv_var", "max_dd_buy_hold"], 52)],
        ["volatility_managed_exposure", "volatility_targeting", "inverse_variance_sizing"], ["position_sizing_rule"],
        coverage(D, days), ["prolonged bear markets", "daily or weekly rebalancing", "diversified portfolios"],
        NEW_DATA + ["a sample with prolonged high-volatility declines"],
        ["Do not assume inverse-variance scaling improves NQ risk-adjusted returns.",
         "Check the rebound behaviour after volatility spikes before adopting a volatility-scaled size rule."],
        OUT_SCOPE, ["Report Sharpe, drawdown and worst month against buy-and-hold at equal volatility."],
        ["treat this as evidence against volatility estimates as risk inputs"],
        "monthly", "weight = c / previous-month sum of squared daily returns; c gives buy-and-hold volatility",
        ["Moreira & Muir 2017"]))

    E.append(entry("KB-AP-TS-2026-11", "Time-series momentum on NQ alone (MOP 2012, Hurst et al. 2017)", ["AP-H04", "AP-H05"],
        "exposure_not_timing", ["EXPOSURE_NOT_TIMING", "INCONCLUSIVE_UNDERPOWERED"],
        {"EXPOSURE_NOT_TIMING": (
            "The 12-month time-series momentum rule passed its frozen test (net monthly return above zero, Holm p < 0.05) but "
            f"was long in {res['H04']['share_long']:.0%} of the {res['H04']['months']} months: it was identical to buy-and-hold "
            f"(correlation {res['H04']['corr_with_buy_hold']:.2f}) and carries no evidence of timing skill. The preregistered test "
            "compared with zero, not with passive exposure; that was a design weakness."),
         "INCONCLUSIVE_UNDERPOWERED": (
            f"The 1-3-12-month blend had only {res['H05']['months']} usable months after its 36-month volatility history; no "
            "inference is possible. Time-series momentum is a multi-market claim; one rising index cannot test it.")},
        [claim("h04_share_long", "Share of months the 12-month rule was long", "share", ["results", "H04", "share_long"], 41),
         claim("h04_corr_bh", "Correlation of the rule with buy-and-hold", "correlation", ["results", "H04", "corr_with_buy_hold"], 41),
         claim("h04_net_bp", "Net monthly return of the 12-month rule", "bp per month", ["results", "H04", "net_bp"]),
         claim("h05_months", "Usable months of the blend", "months", ["results", "H05", "months"])],
        ["time_series_momentum", "trend_following_monthly"], ["directional_exposure_rule"],
        coverage(D, days), ["multi-market portfolios", "bear markets and trend reversals"],
        ["a multi-market, multi-decade sample under its own preregistration"],
        ["A positive NQ trend-following result in 2017-2021 is indistinguishable from being long; compare with buy-and-hold."],
        OUT_SCOPE, ["Test timing value against passive exposure, not against zero."],
        ["count the H04 pass as evidence for trend following"],
        "monthly", "position = sign of trailing 12-month return (H04); mean of 1/3/12-month signs scaled to 10% volatility (H05)",
        ["Moskowitz, Ooi & Pedersen 2012", "Hurst, Ooi & Pedersen 2017"]))

    E.append(entry("KB-AP-OD-2026-11", "European-open drift on NQ (Boyarchenko, Larsen & Whelan 2023 transfer)", ["AP-H16a", "AP-H16b"],
        "inconclusive_development_evidence", ["EFFECT_SMALLER_THAN_COSTS", "INCONCLUSIVE_UNDERPOWERED"],
        {"EFFECT_SMALLER_THAN_COSTS": (
            f"The 02:00-03:00 ET hour averaged {res['H16a']['hour_bp']['est']:.2f} bp on NQ (interval {res['H16a']['hour_bp']['lo']:.2f} to "
            f"{res['H16a']['hour_bp']['hi']:.2f}; paper 1.48 bp on ES). Gross {res['H16a']['trades']['gross_pts']['est']:.2f} points per day "
            f"is about one base round trip ({R.COST_PTS['base']:.3f}); net {res['H16a']['trades']['net_base']['est']:.2f} at base and "
            f"{res['H16a']['trades']['net_stress']['est']:.2f} at stress costs. Even if real, it does not pay one contract's costs."),
         "INCONCLUSIVE_UNDERPOWERED": (
            "Not significant after Holm. The mean came from high-volatility days and drawdowns; the after-sell-off variant "
            f"(proxy for negative closing order imbalance) was {res['H16b']['selloff_minus_other_bp']['est']:.2f} bp higher, not significant. "
            "2017-2020 lies inside the paper's own sample, so this is not independent evidence.")},
        [claim("hour_bp", "Mean 02:00-03:00 ET return", "bp per day", ["results", "H16a", "hour_bp"]),
         claim("net_base_pts", "Net points per day, base costs", "points", ["results", "H16a", "trades", "net_base"]),
         claim("selloff_minus_other_bp", "After a down regular session minus after an up one", "bp", ["results", "H16b", "selloff_minus_other_bp"])],
        ["overnight_drift", "european_open_hour", "hour_of_day_seasonality"], ["directional_entry_time_of_day"],
        coverage(D, selloff.index), ["true order-imbalance conditioning", "VIX conditioning"],
        NEW_DATA + ["signed-volume order imbalance data"],
        ["Treat the European-open hour as at most a small tilt, never a standalone NQ trade at retail costs."],
        OUT_SCOPE, ["Compare the gross effect with the round-trip cost before any trading use."],
        ["trade the hour on this evidence"], "hourly, overnight", "return from the 02:00 to the 03:00 ET last trade",
        ["Boyarchenko, Larsen & Whelan 2023"]))

    E.append(entry("KB-AP-FOMC-2026-11", "Pre-FOMC drift on NQ (Lucca & Moench 2015 transfer)", ["AP-H08a", "AP-H08b"],
        "inconclusive_development_evidence", ["INCONCLUSIVE_UNDERPOWERED"],
        {"INCONCLUSIVE_UNDERPOWERED": (
            f"Holding NQ from 13:45 the day before to 13:45 on FOMC day averaged {res['H08a']['trades_event_only']['gross_bp_mean']:.1f} bp "
            f"over {res['H08a']['trades_event_only']['n']} testable meetings (paper 49 bp, SPX 1994-2011), but the excess over the same window on "
            f"other days was {res['H08a']['event_minus_other_bp']['est']:.1f} bp with an interval from {res['H08a']['event_minus_other_bp']['lo']:.1f} "
            f"to {res['H08a']['event_minus_other_bp']['hi']:.1f}: not significant. Most quarter-end meetings fell in excluded roll weeks, "
            "and 2020 dominated. The NFP/CPI control showed no drift, as the paper predicts.")},
        [claim("event_minus_other_bp", "FOMC window minus other days' window", "bp", ["results", "H08a", "event_minus_other_bp"]),
         claim("event_net_pts", "Net points per FOMC window (long)", "points", ["results", "H08a", "trades_event_only", "net_base"]),
         claim("control_minus_other_bp", "NFP/CPI 08:15 window minus other days (control)", "bp", ["results", "H08b", "event_minus_other_bp"])],
        ["pre_fomc_drift", "pre_announcement_drift", "scheduled_event_drift"], ["event_window_exposure"],
        coverage(D, fomc_days), ["meetings in roll weeks (most March, June, September and December meetings)"],
        NEW_DATA + ["a roll-inclusive grid that recovers the excluded meetings"],
        ["Do not treat the pre-FOMC window as established on NQ; the evidence is suggestive and small."],
        OUT_SCOPE, ["Compare the event window with the same window on other days, not with zero."],
        ["count unconditional market drift as an event effect"], "24-hour event window", "13:45 ET previous session to 13:45 ET on FOMC day",
        ["Lucca & Moench 2015"]))

    E.append(entry("KB-AP-ANN-2026-11", "Announcement-day premium on NQ (Savor & Wilson 2013 transfer)", ["AP-H09"],
        "inconclusive_development_evidence", ["INCONCLUSIVE_UNDERPOWERED"],
        {"INCONCLUSIVE_UNDERPOWERED": (
            f"Close-to-close NQ returns on FOMC, NFP and CPI days exceeded other days by {res['H09']['event_minus_other_bp']['est']:.1f} bp "
            f"(interval {res['H09']['event_minus_other_bp']['lo']:.1f} to {res['H09']['event_minus_other_bp']['hi']:.1f}; 112 days): not significant. "
            "The long-on-event-days trade was positive mainly because NQ rose on most days. PPI was not in the held calendar.")},
        [claim("event_minus_other_bp", "Announcement days minus other days", "bp", ["results", "H09", "event_minus_other_bp"])],
        ["announcement_day_premium", "macro_release_day"], ["event_day_exposure"],
        coverage(D, D.index[D.index.isin(sorted(set(cal["FOMC"]) | set(cal["NFP"]) | set(cal["CPI"])))]),
        ["PPI days", "announcement days in roll weeks"], NEW_DATA,
        ["Do not assume announcement days carry a premium on NQ."], OUT_SCOPE,
        ["Compare with non-announcement days, not with zero."], ["count market drift as an announcement premium"],
        "daily", "16:00 to 16:00 ET on FOMC, NFP or CPI days", ["Savor & Wilson 2013"]))

    E.append(entry("KB-AP-ON-2026-11", "Night vs day returns on NQ (Cliff, Cooper & Gulen 2008 transfer)", ["AP-H15a", "AP-H15b"],
        "inconclusive_development_evidence", ["INCONCLUSIVE_UNDERPOWERED", "SCOPED_NEGATIVE_RESULT"],
        {"INCONCLUSIVE_UNDERPOWERED": (
            f"NQ earned {res['H15a']['night_bp']['est']:.1f} bp per night (16:00 to 09:30, significant) and {res['H15a']['day_bp']['est']:.1f} bp "
            f"per day session; the difference, {res['H15a']['night_minus_day_bp']['est']:.1f} bp, was not significant. Unlike the paper, "
            "the day session was not near zero in this rising market."),
         "SCOPED_NEGATIVE_RESULT": (
            f"The paper's first-hour decline did not appear: 09:30-10:30 averaged {res['H15b']['first_hour_bp']['est']:+.1f} bp on NQ, the "
            "opposite sign. Fading the open lost money at every cost level in 2017-2021.")},
        [claim("night_bp", "Mean night return", "bp", ["results", "H15a", "night_bp"]),
         claim("night_minus_day_bp", "Night minus day", "bp", ["results", "H15a", "night_minus_day_bp"]),
         claim("first_hour_bp", "First trading hour 09:30-10:30", "bp", ["results", "H15b", "first_hour_bp"])],
        ["overnight_return_premium", "night_vs_day", "first_hour_reversal"], ["session_exposure_rule"],
        coverage(D, days), ["individual stocks", "the paper's 1990s-2000s sample"], NEW_DATA,
        ["Overnight holding of NQ earned its premium in a bull market; the evidence that night beats day is weak.",
         "Do not fade the NQ open on this literature."], OUT_SCOPE,
        ["Compare overnight exposure with intraday exposure, not with zero."], ["treat being long overnight as an edge over being long"],
        "session", "night = 16:00 ET to 09:30 ET; day = 09:30 to 16:00; first hour = 09:30 to 10:30", ["Cliff, Cooper & Gulen 2008"]))

    E.append(entry("KB-AP-IM-2026-11", "Rest-of-day intraday momentum on NQ (Baltussen et al. 2021 transfer)", ["AP-H02a"],
        "inconclusive_development_evidence", ["INCONCLUSIVE_UNDERPOWERED", "EFFECT_SMALLER_THAN_COSTS"],
        {"INCONCLUSIVE_UNDERPOWERED": (
            f"Trading the last 30 minutes in the direction of the previous-close-to-15:30 return made {res['H02a']['trades']['gross_pts']['est']:.2f} "
            f"gross points per day (interval {res['H02a']['trades']['gross_pts']['lo']:.2f} to {res['H02a']['trades']['gross_pts']['hi']:.2f}); raw p "
            f"{J['primary_p']['H02a']:.3f}, Holm {J['holm_pilot']['H02a']:.2f}. It came mostly from high-volatility days, as in EX1, whose "
            "first-half-hour version on the same data had no survivor. Same family, same data: not independent."),
         "EFFECT_SMALLER_THAN_COSTS": (
            f"Net {res['H02a']['trades']['net_base']['est']:.2f} points at base and {res['H02a']['trades']['net_stress']['est']:.2f} at stress costs, "
            "intervals spanning zero, with a large drawdown.")},
        [claim("gross_pts", "Gross points per day", "points", ["results", "H02a", "trades", "gross_pts"]),
         claim("net_base_pts", "Net points per day, base costs", "points", ["results", "H02a", "trades", "net_base"])],
        ["intraday_momentum", "last_half_hour_momentum"], ["directional_entry_time_of_day"],
        coverage(D, days), ["gamma or leveraged-ETF conditioning", "other futures"], NEW_DATA + ["dealer-gamma data"],
        ["Intraday momentum on NQ has failed or been inconclusive twice on 2017-2021; further tests on this data are not independent."],
        OUT_SCOPE, ["Count all intraday-momentum tests on overlapping data in one Holm family."],
        ["rerun variants of this family on 2017-2021"], "intraday", "signal = log(15:30 / previous 16:00); trade 15:31 to 16:00 in its sign",
        ["Baltussen, Da, Lammers & Martens 2021", "Gao, Han, Li & Zhou 2018 (EX1 S2)"]))

    for e in E:
        json.dump(e, open(KB_DIR / f"{e['finding_id']}.json", "w"), indent=1, ensure_ascii=False)
    print(len(E), "entries written")


if __name__ == "__main__":
    main()
