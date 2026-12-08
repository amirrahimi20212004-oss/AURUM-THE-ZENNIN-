"""Post-run (C1): exploratory investigation log and conditional-mechanism registry entries from out/c1_results.json.

Nothing here re-tests anything: every number is read from the frozen run's output. Power figures for independent tests
use the frozen spread estimates (C1_SPEC.md §8) and expected sample sizes of the candidate datasets.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

from cee import mechanisms as M, priority as PR

HERE = Path(__file__).resolve().parent
R = json.load(open(HERE / "out/c1_results.json"))
LED = pd.read_csv(HERE / "conditions_ledger.csv")
SD = {"S1": 65.4, "S2": 33.4, "S3": 39.8, "S4": 53.9}
# expected sample relative to 2017-2021 DEV (sessions): VAL 2022-2023 ~ 0.43x, CME 2010-06..2016-12 ~ 1.35x
DATASETS = {"CME VAL 2022-2023 (~$2.56, owner VAL rule; never used for EX1)": 0.43,
            "CME NQ 1-min 2010-06..2016-12 (~$9.05; never used by Aurum)": 1.35}
LEARNED = "2026-11-12T04:06:00+00:00"


def led(strategy, feature, role=None):
    q = LED[(LED.family == "EX1") & (LED.variant == strategy) & (LED.feature == feature)]
    if role:
        q = q[q.role == role]
    return q.cond_id.tolist()


def power(strategy, n_on, n_off, effect, alpha=0.05):
    out = {}
    for name, f in DATASETS.items():
        a, b = max(n_on * f, 2), max(n_off * f, 2)
        se = SD[strategy] * math.sqrt(1 / a + 1 / b)
        out[name] = dict(expected_on=round(a), expected_off=round(b), mde_pts_80pct=round(PR.mde(se, 1, alpha), 1),
                         power_at_observed_effect=round(float(_pow(abs(effect), se, alpha)), 2))
    return out


def _pow(effect, se, alpha):
    from scipy.stats import norm
    return 1 - norm.cdf(norm.isf(alpha) - effect / se)


A = R["A_prespecified"]
INV = R["investigation"]


def A_res(cid):
    return A[cid]["result"]


entries = []
# 1. S1 profits are a tail phenomenon associated with directional opening drives
w = {r["feature"]: r for r in INV["S1"]["winners_vs_losers"]}
c = INV["S1"]["concentration"]
entries.append(dict(
    entry_id="CM-EX1-S1-TAIL", parent="EX1/S1 opening-range breakout (CME NQ DEV)",
    condition={"eff30": "high (exploratory; no threshold frozen)"},
    feature_definition=dict(definition="eff30 = efficiency ratio of 09:30-10:00 (EX1 features.py)", avail_min=30),
    economic_rationale="Breakouts pay when the day trends (information arrival, volatility expansion); a directional opening half hour may mark such days.",
    competing_explanations=[
        dict(kind="volatility_expansion", falsification_test="If S1's gain on high-eff30 days is explained by realised range alone, conditioning on eff30 adds nothing once range is known ex post; ex ante, high-eff30 days must not have larger subsequent ranges for this to hold."),
        dict(kind="trend_momentum", falsification_test="On independent data, S1 trades on high-eff30 days must not out-earn low-eff30 days (one frozen test)."),
        dict(kind="statistical_coincidence", falsification_test="The feature contrast is exploratory (1 of 28 features, Holm 0.022); a frozen replication on unused data with one test settles it."),
    ],
    supporting_evidence=[f"winners vs losers: eff30 mean {w['eff30']['winners_mean']:.3f} vs {w['eff30']['losers_mean']:.3f} (all eligible {w['eff30']['all_eligible_mean']:.3f}); permutation Holm {w['eff30']['p_holm']:.3f} (C1 investigation)",
                         f"S1 total {c['total_pts']:.0f} pts over {c['n']} trades; without its top 1% of trades {c['total_without_top1pct']:.0f}; time exits avg +54.2 pts (356) vs stops -31.9 (589)"],
    contradictory_evidence=["exploratory BH scan of eff30:high on 2017-2019 for S1: q = 0.48 (not significant as a filter)",
                            "nine of S1's ten largest winners are in 2020-2021: a regime, not necessarily a repeatable condition"],
    historical_performance=dict(source="out/c1_results.json#investigation.S1", overall_mean_net_pts=c["mean"], median=c["median"]),
    validation_status="OBSERVED_CORRELATION",
    failure_conditions=["calm, rotational opening sessions", "years without volatility expansion (2018-2019 were negative for S1)"],
    markets=["NQ"], horizons=["intraday 10:00-15:55"], estimated_economic_value=None,
    data_requirements=["1-minute OHLCV on independent data"],
    limitations=["exploratory contrast on explored data", "S1 profitability is driven by ~10 trades"],
    ledger_rows=led("S1", "eff30"), learned_at=LEARNED,
    independent_test=dict(frozen_test="S1 net pts, eff30 >= trailing 2/3-q vs <= 1/3-q, one-sided, single test",
                          power=power("S1", 280, 560, 8.7))))

# 2. S1 is worse after a trend-efficient prior day and on high opening volume (prespecified sign reversed)
for cid, feat, mech in (("C1-S1-d", "prev_eff", "exhaustion after a trend-efficient prior day"),
                        ("C1-S1-a", "relvol30", "crowded or already-priced breakout on heavy opening volume")):
    r = A_res(cid)
    entries.append(dict(
        entry_id=f"CM-EX1-{cid[3:]}-REV", parent="EX1/S1 opening-range breakout (CME NQ DEV)",
        condition={feat: "high (causal trailing tercile)"},
        feature_definition=dict(definition=f"{feat} >= trailing-252-session 2/3 quantile (strictly prior)", avail_min=30 if feat == "relvol30" else 0),
        economic_rationale=f"Prespecified with the OPPOSITE sign; the observed direction suggests {mech}.",
        competing_explanations=[
            dict(kind="trend_momentum", falsification_test=f"On independent data S1 with {feat} high must not underperform {feat} low (frozen, one-sided in the observed direction)."),
            dict(kind="liquidity_volume", falsification_test="If heavy opening volume front-runs the breakout, the effect should concentrate in the first hour after 10:00; a uniform effect across entry times weakens it."),
            dict(kind="statistical_coincidence", falsification_test=f"Reversed-direction raw p = {1 - r['p_diff_gt0']:.3f} is post hoc; with the 52-test family it is not significant. Only unused data can test it."),
        ],
        supporting_evidence=[f"{cid}: condition {r['mean_net_cond']:+.2f} vs not {r['mean_net_not']:+.2f} pts/trade; difference {r['diff_vs_not']:+.2f} [{r['ci_diff'][0]:+.2f}, {r['ci_diff'][1]:+.2f}]",
                             "negative in 4 of 5 years (" + ", ".join(f"{y}: {v['mean']:+.1f}" for y, v in r["by_year"].items()) + ")"],
        contradictory_evidence=["direction opposite to the frozen hypothesis: any claim is post hoc",
                                f"simple alternative filters move S1 by similar magnitudes (Mon/Tue {A[cid]['alternative_filters']['ALT-dow-MonTue']['diff_vs_not']:+.2f})"],
        historical_performance=dict(source=f"out/c1_results.json#A_prespecified.{cid}", frozen_verdict=A[cid]["evidence_level"]),
        validation_status="OBSERVED_CORRELATION",
        failure_conditions=["unknown"], markets=["NQ"], horizons=["intraday"], estimated_economic_value=None,
        data_requirements=["1-minute OHLCV with volume on independent data"],
        limitations=["frozen test failed (NOT_SUPPORTED); sign reversal observed after the fact"],
        ledger_rows=led("S1", feat, "PRESPECIFIED"), learned_at=LEARNED,
        independent_test=dict(frozen_test=f"S1 net pts, {feat} high vs not, one-sided negative", power=power("S1", 290, 550, r["diff_vs_not"]))))

# 3. S2 momentum reverses after a strong first half hour (prespecified + , observed -)
r = A_res("C1-S2-b")
entries.append(dict(
    entry_id="CM-EX1-S2-b-REV", parent="EX1/S2 intraday momentum (Gao et al. 2018 transfer)",
    condition={"or_drive": "|or_drive| high (causal trailing tercile)"},
    feature_definition=dict(definition="|or_drive| >= trailing-252 2/3 quantile; or_drive = (10:00 - open) / OR width", avail_min=30),
    economic_rationale="Expected continuation of a strong first half hour; observed weaker last-half-hour results, consistent with intraday overreaction and late reversal.",
    competing_explanations=[
        dict(kind="market_open", falsification_test="Overreaction predicts the last-half-hour return is negatively related to |or_drive| also in independent years; no relation refutes it."),
        dict(kind="trend_momentum", falsification_test="Gao/Baltussen continuation predicts the opposite sign; a positive frozen result on unused data would support continuation and refute reversal."),
        dict(kind="statistical_coincidence", falsification_test=f"Reversed raw p = {1 - r['p_diff_gt0']:.3f}, post hoc; 2021 contributes most (-9.9)."),
    ],
    supporting_evidence=[f"C1-S2-b: {r['mean_net_cond']:+.2f} vs {r['mean_net_not']:+.2f} pts/trade, difference {r['diff_vs_not']:+.2f} [{r['ci_diff'][0]:+.2f}, {r['ci_diff'][1]:+.2f}]",
                         "negative in 4 of 5 years"],
    contradictory_evidence=["S2 is negative overall (-1.05 pts/trade); the conditional difference may reflect 2021 alone (-7.34 overall in 2021)"],
    historical_performance=dict(source="out/c1_results.json#A_prespecified.C1-S2-b", frozen_verdict=A["C1-S2-b"]["evidence_level"]),
    validation_status="OBSERVED_CORRELATION", failure_conditions=["unknown"], markets=["NQ"], horizons=["15:30-15:59"],
    estimated_economic_value=None, data_requirements=["1-minute OHLCV"], limitations=["post-hoc direction; S2 overall negative"],
    ledger_rows=led("S2", "or_drive", "PRESPECIFIED"), learned_at=LEARNED,
    independent_test=dict(frozen_test="S2 net pts, |or_drive| high vs not, one-sided negative", power=power("S2", 290, 580, r["diff_vs_not"]))))

# 4. S3 VWAP reversion: winners in calm, up-drifting markets
w3 = {x["feature"]: x for x in INV["S3"]["winners_vs_losers"]}
entries.append(dict(
    entry_id="CM-EX1-S3-CALM", parent="EX1/S3 VWAP reversion",
    condition={"vol_exp": "low", "ret5": "high"},
    feature_definition=dict(definition="vol_exp = prior-session RV / rv20; ret5 = 5-session return (prior close)", avail_min=0),
    economic_rationale="Liquidity provision around VWAP pays when the market is calm and not trending down; volatility expansion turns deviations into trends.",
    competing_explanations=[
        dict(kind="volatility_contraction", falsification_test="On independent data, S3 with vol_exp in the low tercile must not out-earn the high tercile (frozen)."),
        dict(kind="risk_premium", falsification_test="If winners simply coincide with up-drift, long-side S3 trades explain the gap; split by direction must show it on both sides."),
        dict(kind="statistical_coincidence", falsification_test="Exploratory contrast (Holm 0.022 for vol_exp and ret5 among 28 features); vol_exp:low as a filter had BH q 0.45 in 2017-2019."),
    ],
    supporting_evidence=[f"winners vs losers: vol_exp {w3['vol_exp']['winners_mean']:.3f} vs {w3['vol_exp']['losers_mean']:.3f}; ret5 {w3['ret5']['winners_mean']:.4f} vs {w3['ret5']['losers_mean']:.4f} (Holm {w3['ret5']['p_holm']:.3f})"],
    contradictory_evidence=["C1-S4-d (vol_exp low, gap fade) and the S3 prespecified conditions all NOT_SUPPORTED", "S3 negative in 4 of 5 years overall"],
    historical_performance=dict(source="out/c1_results.json#investigation.S3"), validation_status="OBSERVED_CORRELATION",
    failure_conditions=["volatility expansion", "2021 (S3 -7.5 pts/trade)"], markets=["NQ"], horizons=["intraday 11:00-15:55"],
    estimated_economic_value=None, data_requirements=["1-minute OHLCV"], limitations=["winner/loser contrast, not a tested filter"],
    ledger_rows=led("S3", "vol_exp") + led("S3", "ret5"), learned_at=LEARNED,
    independent_test=dict(frozen_test="S3 net pts, vol_exp low tercile vs high, one-sided", power=power("S3", 420, 840, 3.0))))

for e in entries:
    M.save(e)

# ------------------------------------------------------------------ exploratory investigation log (owner item 4)
B4 = R["B_exploratory"]["S4"]
log = dict(
    note="Conditions retained for investigation that failed concentration checks or reversed direction. None is graded robust or validated; frozen verdicts are unchanged.",
    entries=[
        dict(id="EXPL-S4-rv20-high", origin="C1 exploratory scan (2017-2019), BH-ranked top", ledger=led("S4", "rv20", "EXPLORATORY") + led("S4", "rv20", "DEV_CHRONO_CHECK"),
             discovery=dict(diff_vs_not=B4["discovery"]["rv20:high"]["diff_vs_not"], ci=B4["discovery"]["rv20:high"]["ci_diff"],
                            largest_year_share=B4["discovery"]["rv20:high"]["largest_year_share"], by_year=B4["discovery"]["rv20:high"]["by_year"]),
             chrono_check_2020_2021=dict(diff_vs_not=B4["chrono_check_2020_2021"]["rv20:high"]["diff_vs_not"], ci=B4["chrono_check_2020_2021"]["rv20:high"]["ci_diff"]),
             failed=["92% of discovery P&L from 2018 (single-year concentration)", "reversed in 2020-2021"],
             mechanisms_considered=["gap fades pay when high volatility brings overshooting opens (liquidity returns at the cash open)",
                                    "2018's two sharp sell-offs (Feb, Q4) produced both high rv20 and mean-reverting opens: a regime coincidence",
                                    "statistical coincidence: top of 42 candidates"],
             verdict="NOT_SUPPORTED (frozen grading); kept as a regime hypothesis only"),
        dict(id="EXPL-S4-fb5-low", origin="C1 exploratory scan (2017-2019)", ledger=led("S4", "fb5", "EXPLORATORY") + led("S4", "fb5", "DEV_CHRONO_CHECK"),
             discovery=dict(diff_vs_not=B4["discovery"]["fb5:low"]["diff_vs_not"], largest_year_share=B4["discovery"]["fb5:low"]["largest_year_share"]),
             chrono_check_2020_2021=dict(diff_vs_not=B4["chrono_check_2020_2021"]["fb5:low"]["diff_vs_not"], ci=B4["chrono_check_2020_2021"]["fb5:low"]["ci_diff"]),
             failed=["83% of discovery P&L from 2018", "2020-2021 interval spans zero"],
             mechanisms_considered=["the prespecified hypothesis (C1-S4-c) predicted fb5 HIGH helps; the exploratory scan found LOW; contradictory, so likely noise"],
             verdict="NOT_SUPPORTED"),
        dict(id="EXPL-S1-REVERSALS", origin="C1 prespecified C1-S1-a, C1-S1-d (sign opposite to hypothesis)", registry=["CM-EX1-S1-a-REV", "CM-EX1-S1-d-REV"],
             verdict="OBSERVED_CORRELATION only"),
        dict(id="EXPL-S2-ORDRIVE-REVERSAL", origin="C1 prespecified C1-S2-b (sign opposite)", registry=["CM-EX1-S2-b-REV"], verdict="OBSERVED_CORRELATION only"),
    ])
json.dump(log, open(HERE / "out/c1_exploratory_log.json", "w"), indent=1)
print(len(entries), "registry entries;", len(log["entries"]), "exploratory log entries")
for e in entries:
    print(e["entry_id"], json.dumps(e["independent_test"]["power"]))
