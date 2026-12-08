"""M-R1 failure investigator: mechanical attribution + falsifiable proposal (never auto-accepted).

Categories (AURUM_FAILURE_LEARNING_DESIGN.md §2), computed from logged records and the point-in-time store:
  UNAVOIDABLE_UNCERTAINTY       outcome inside the forecast's 90% interval and the decision followed the frozen rule
  FORECAST_ERROR                outcome outside the 90% interval (single-case evidence only)
  MISSING_BUT_AVAILABLE         information available at decision time, flagged applicable, not used by the forecast
  UNAVAILABLE_AT_DECISION       information that became available only after the decision (hindsight, not a mistake)
  EXECUTION                     gross direction right, net wrong (costs)
  RISK                          realised loss beyond the modelled 5% downside or the hypothetical loss budget
Triggers: every traded decision with |net| > 1.5 sigma; every outcome outside its 90% interval; every WAIT whose
counterfactual best side would have netted > 1.5 sigma (missed opportunity check).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from pit_store import StoreView

HERE = Path(__file__).resolve().parent
REGISTRY = HERE.parents[1] / "two_model" / "EXPERIMENT_REGISTRY.csv"
NEWS_DESIGN_IDS = {"H-NX1": "inventory-conditioned overnight drift (mean)", "H-NX2":
                   "pre-scheduled-macro-announcement overnight drift (mean)", "H-NX3": "high-vol short-term reversal"}


def triggered(dec: dict, ev: dict) -> list[str]:
    s = ev.get("scores")
    if not s:
        return []
    fc = dec["forecast"]
    sig_pts = fc["sd_logret"] * dec["observation"]["close"]
    t = []
    if not s["inside_90"]:
        t.append("outside_90_interval")
    if dec["decision"]["direction"] and abs(ev["pnl"]["net_pts_base"]) > 1.5 * sig_pts:
        t.append("large_traded_outcome")
    if not dec["decision"]["direction"]:
        best = max(ev["pnl"]["counterfactual_long_net_pts"], ev["pnl"]["counterfactual_short_net_pts"])
        if best > 1.5 * sig_pts:
            t.append("missed_opportunity_check")
    return t


def attribute(v: StoreView, dec: dict, ev: dict) -> dict:
    """`v` is the view at the evaluation time: the investigator can never see beyond the replay clock."""
    T, exit_avail = dec["t"], dec["exit_available_at"]
    s, fc, rel = ev["scores"], dec["forecast"], dec["relevance"]
    cats, notes = [], []
    if s["inside_90"]:
        cats.append("UNAVOIDABLE_UNCERTAINTY")
    else:
        cats.append("FORECAST_ERROR")
        notes.append(f"realised z = {s['z']:.2f} vs the baseline distribution")
    consumed = {"B_price", "B_volatility"} | ({"B_fomc"} if fc.get("sigma_scale", 1.0) != 1.0 else set())
    for r in rel:
        if r["status"] == "APPLICABLE_INSUFFICIENT_HISTORY":
            cats.append("MISSING_BUT_AVAILABLE")
            notes.append(f"{r['block']} applicable at T but unused (n_events={r.get('n_events')} < minimum)")
        elif r["status"] == "APPLICABLE" and r["block"] not in consumed:          # v0.2 (post-run-1 fix to spec)
            cats.append("MISSING_BUT_AVAILABLE")
            notes.append(f"{r['block']} flagged APPLICABLE at T but not used by the forecast"
                         + (f" ({r.get('releases')})" if r.get("releases") else "")
                         + (f" (horizon {r.get('horizon_hours')} h)" if r.get("horizon_hours") else ""))
    for u in dec.get("unavailable", []):
        if u in ("cftc:cot_history", "options_positioning", "consensus_expectations"):
            notes.append(f"source unavailable at T: {u}")
    notes.append("no news/geopolitical source is ingested: unscheduled information is UNAVAILABLE by construction")
    # facts published after T but before the outcome was known (hindsight check, from the store itself)
    later = [f for f in v.facts() if T < f.available_at <= exit_avail and not f.series.startswith("cme.")]
    sched_known = {f"{f.series}:{f.event_time}" for f in v.facts("fomc.statement_scheduled") if f.available_at <= T}
    for f in later:
        if f.series.startswith("alfred."):
            cats.append("UNAVAILABLE_AT_DECISION")
            notes.append(f"{f.series} {f.event_time} vintage {f.vintage} published "
                         f"{f.published_at and __import__('pandas').Timestamp(f.published_at, tz='UTC').tz_convert('America/New_York')} "
                         "inside the horizon; its release SCHEDULE was not knowable (BLS schedule source blocked)")
        elif f.series == "fomc.statement_released":
            known = f"fomc.statement_scheduled:{f.event_time}" in sched_known
            cats.append("MISSING_BUT_AVAILABLE" if known else "UNAVAILABLE_AT_DECISION")
            notes.append(f"FOMC statement {f.event_time} inside horizon; schedule known at T: {known}")
    pnl = ev["pnl"]
    if dec["decision"]["direction"]:
        if pnl["gross_pts"] > 0 > pnl["net_pts_base"]:
            cats.append("EXECUTION")
        if pnl["net_pts_base"] < fc["downside_q05_pts"] or -pnl["net_pts_base"] * 2.0 > dec["policy"]["hypothetical_max_loss_usd"]:
            cats.append("RISK")
    return dict(categories=sorted(set(cats)), notes=notes)


def _registry_overlap(keywords: list[str]) -> list[str]:
    hits = []
    with open(REGISTRY) as fh:
        for row in csv.DictReader(fh):
            text = (row["hypothesis"] + " " + row["mechanism"]).lower()
            if all(k in text for k in keywords):
                hits.append(row["experiment_id"])
    return hits


def propose(dec: dict, ev: dict, attr: dict) -> dict | None:
    """Deterministic hypothesis templates keyed by the attribution. Status PROPOSED_UNVALIDATED, never accepted."""
    cats = attr["categories"]
    base = dict(status="PROPOSED_UNVALIDATED", auto_accept=False, quarantine_sessions=[dec["session"]],
                triggered_by=dec["record_hash"])
    if "UNAVAILABLE_AT_DECISION" in cats and any("alfred." in n for n in attr["notes"]) and "FORECAST_ERROR" in cats:
        return dict(base, id="MR1-P1", tags=['overnight_variance', 'macro_release_night'],
                    statement=("Overnight NQ log-return dispersion is larger on nights followed by an 08:30 ET BLS "
                               "release (CPI or Employment Situation) than on other nights; scaling the baseline sigma "
                               "by the pre-release variance ratio (estimated on prior data only) improves 90%-interval "
                               "coverage on release nights without harming it elsewhere."),
                    falsifiable_prediction=("variance ratio (release nights / other nights) > 1, one-sided; coverage on "
                                            "release nights moves toward 0.90 with no loss of log score overall"),
                    required_data=["NQ overnight bars 2010-2016 (discovery; purchase approval needed: 1-h bars $0.39)",
                                   "BLS release schedule known ex ante (BLS site blocked: needs an allowed schedule source)",
                                   "ALFRED vintages (available)"],
                    independent_validation=("discovery 2010-06..2016-12 excluding quarantined sessions; then DEV "
                                            "2017-2021 excluding every session viewed in M-R1; VAL once only for a survivor"),
                    multiplicity_family="macro-announcement nights (related to H-NX2, which concerns the MEAN not the variance)",
                    registry_overlap=_registry_overlap(["macro"]) + _registry_overlap(["announcement"]),
                    news_design_related=["H-NX2"], economic_rationale="announcement risk resolves overnight -> larger moves")
    if "MISSING_BUT_AVAILABLE" in cats and any("B_fomc" in n or "FOMC" in n for n in attr["notes"]):
        return dict(base, id="MR1-P2", tags=['overnight_variance', 'fomc_night'],
                    statement=("Overnight NQ dispersion before scheduled FOMC statements differs from other nights; "
                               "a pooled event-variance adjustment (FOMC + BLS releases, shrunk toward 1) improves "
                               "interval coverage."),
                    falsifiable_prediction="pooled event variance ratio > 1; coverage improvement on event nights",
                    required_data=["NQ overnight bars 2010-2016", "FOMC calendar (available)"],
                    independent_validation="discovery 2010-2016, then DEV excluding M-R1 sessions",
                    multiplicity_family="FOMC / macro event nights",
                    registry_overlap=_registry_overlap(["fomc"]), news_design_related=["H-NX2"],
                    economic_rationale="policy-uncertainty resolution")
    if "MISSING_BUT_AVAILABLE" in cats and any("B_horizon_length" in n for n in attr["notes"]):
        return dict(base, id="MR1-P4", tags=['overnight_variance', 'weekend_horizon'],
                    statement=("Overnight NQ log-return variance scales with the calendar length of the horizon "
                               "(weekend/holiday overnights > weeknights); a baseline that scales sigma by "
                               "sqrt(horizon variance ratio), estimated on prior data only, has better 90% coverage."),
                    falsifiable_prediction="weekend-night variance ratio > 1 (one-sided); coverage on weekend nights -> 0.90",
                    required_data=["NQ overnight bars 2010-2016 (discovery; 1-h bars $0.39 needs approval)"],
                    independent_validation=("discovery 2010-06..2016-12; then DEV excluding every session viewed in "
                                            "M-R1 runs; VAL once for a survivor"),
                    multiplicity_family="horizon-length / weekend effects (variance, not mean)",
                    registry_overlap=_registry_overlap(["weekend"]), news_design_related=[],
                    economic_rationale="more information (and closed-market risk) accumulates over longer closures",
                    hindsight_note="factor identified AFTER viewing run-1 outcomes: these sessions are development-only")
    if "MISSING_BUT_AVAILABLE" in cats and any("B_macro_recent" in n for n in attr["notes"]):
        return dict(base, id="MR1-P5", tags=['overnight_variance', 'post_release_night'],
                    statement=("On nights following an 08:30 ET BLS release (CPI / Employment Situation) published the "
                               "same morning, overnight NQ dispersion exceeds other nights; sigma scaling by the "
                               "post-release variance ratio improves coverage."),
                    falsifiable_prediction="post-release-night variance ratio > 1 (one-sided); coverage improves",
                    required_data=["NQ overnight bars 2010-2016", "ALFRED vintages 2010-2016 (free)"],
                    independent_validation="discovery 2010-2016 excluding quarantined sessions; then DEV ex-M-R1 sessions",
                    multiplicity_family="macro-announcement nights (related to H-NX2: mean vs variance)",
                    registry_overlap=_registry_overlap(["macro"]), news_design_related=["H-NX2"],
                    economic_rationale="post-release repricing continues into the overnight session",
                    hindsight_note="factor identified AFTER viewing run-1 outcomes: these sessions are development-only")
    if "EXECUTION" in cats:
        return dict(base, id="MR1-P3", tags=['execution_cost_threshold'],
                    statement="Overnight trades with |E[gross]| < 2x round-trip cost have negative expected net value.",
                    falsifiable_prediction="mean net of such trades < 0 on independent nights",
                    required_data=["NQ overnight bars 2010-2016"], independent_validation="discovery period",
                    multiplicity_family="execution / cost threshold", registry_overlap=[], news_design_related=[],
                    economic_rationale="costs dominate small expected moves")
    return None
