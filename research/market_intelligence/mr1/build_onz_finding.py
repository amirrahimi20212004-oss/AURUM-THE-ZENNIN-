"""Builds the ONZ entry of the research knowledge base (knowledge_base/KB-ONZ-2026-11.json).

Every number is read from the frozen ONZ output files, with its source path recorded, so the entry cannot drift from
the evidence (test_knowledge.py re-checks each one). The regime coverage is a COUNT of where the evidence came from:
the market conditions (conditions.describe) at the last regular-hours close before each of the first-break signals.
It reads no outcome and tests nothing new about ONZ.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pandas as pd

import conditions as CND
import knowledge as KB
import sources as S
from pit_store import NS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ONZ = ROOT / "research/two_model/onz"
REL = "research/two_model/onz"
FREEZE, RESULTS = ("3e78ce5", "2026-11-11T03:03:35+00:00"), ("1c70f36", "2026-11-11T03:12:59+00:00")
OWNER_DECISION_RECORDED = "2026-11-11T14:30:08+00:00"
OWNER_DECISION = "owner instruction 'AURUM - CLOSE ONZ AND RESUME MARKET INTELLIGENCE DEVELOPMENT' (2026-11-11)"


def get(obj, path):
    for k in path:
        obj = obj[k]
    return obj


def claim(files, cid, text, file, path, unit, post_hoc=False):
    d = get(files[file], path)
    out = dict(id=cid, text=text, unit=unit, post_hoc=post_hoc, source=dict(file=f"{REL}/out/{file}", path=path))
    if isinstance(d, dict):
        out.update(estimate=d["est"], ci95=[d["lo"], d["hi"]], n=d.get("n", d.get("n1")))
    else:
        out.update(estimate=d)
    return out


def regime_coverage(store) -> dict:
    """Share of the 491 first-break signals by the conditions known at the last regular-hours close before each."""
    sig = pd.read_csv(ONZ / "out" / "signals.csv")
    sig = sig[sig.sig == "first_break"]
    sess = store.view(1_640_000_000 * NS).latest("cme.rth_session")
    dates = sorted(sess)
    decide_at = [int(sess[d].value) + CND.RTH_MIN * 60 * NS + 2 * NS for d in dates]
    cache, rows = {}, []
    for t in sig.t_sig:
        t_ns = int(pd.Timestamp(t, tz="America/New_York").tz_convert("UTC").value)
        k = max((i for i, x in enumerate(decide_at) if x <= t_ns), default=None)
        if k is None:
            rows.append(dict(long_trend="insufficient_history", vol_state="insufficient_history", governed_regime="uncertain"))
            continue
        if k not in cache:
            cache[k] = CND.labels(CND.describe(store.view(decide_at[k]), dates[k]))
        rows.append(cache[k])
    n = len(rows)
    cov = {dim: {lab: round(c / n, 4) for lab, c in sorted(Counter(r[dim] for r in rows).items())}
           for dim in ("long_trend", "vol_state", "governed_regime")}
    cov["n_signals"] = n
    cov["signal_counts"] = {dim: dict(sorted(Counter(r[dim] for r in rows).items())) for dim in ("long_trend", "vol_state", "governed_regime")}
    # the same labels over every regular-hours session of the evidence window (how much of each condition existed at all)
    w0, w1 = "2017-04-03", "2021-12-31"
    allrows = [cache[k] if k in cache else CND.labels(CND.describe(store.view(decide_at[k]), dates[k]))
               for k, d in enumerate(dates) if w0 <= d <= w1]
    cov["session_counts"] = {dim: dict(sorted(Counter(r[dim] for r in allrows).items())) for dim in ("long_trend", "vol_state", "governed_regime")}
    cov["n_sessions"] = len(allrows)
    cov["basis"] = ("first-break signals, labelled with the conditions at the last regular-hours close before the signal "
                    f"({CND.VERSION})")
    return cov


def build() -> dict:
    files = {f: json.load(open(ONZ / "out" / f)) for f in ("onz_results.json", "supp.json")}
    store = S.build_store()
    cov = regime_coverage(store)
    n_down_sig = cov["signal_counts"]["long_trend"].get("down", 0)
    n_down_ses = cov["session_counts"]["long_trend"].get("down", 0)
    falling = (f"{'none' if n_down_sig == 0 else n_down_sig} of the {cov['n_signals']} signals came while the trailing "
               f"one-year return was negative; only {n_down_ses} of the {cov['n_sessions']} sessions in the window were")
    P = "policies"
    claims = [
        claim(files, "return_by_expiry", "After a meaningful rebound, price returned to the zone before it expired", "onz_results.json",
              ["A_return_and_break", "all", "by_expiry", "p_return"], "share"),
        claim(files, "closed_through_by_expiry", "The zone was closed through (15-min close) before it expired", "onz_results.json",
              ["A_return_and_break", "all", "by_expiry", "p_break"], "share"),
        claim(files, "closed_through_within_1d", "The zone was closed through within one trading day of the rebound", "onz_results.json",
              ["A_return_and_break", "all", "within_1d", "p_break"], "share"),
        claim(files, "first_break_reclaimed_1d", "First confirmed breaks fully reclaimed within one trading day", "onz_results.json",
              ["D_first_break_failure", "all", "p_reclaim_close_above_zone"], "share"),
        claim(files, "chance_reclaim_1d", "Matched random entries moving the same distance against the trade within a day", "supp.json",
              ["a_break_failure_vs_chance", "all", "reclaimed_on_15m_close", "matched_random"], "share", post_hoc=True),
        claim(files, "move_240_first_break", "Mean move 240 trading minutes after the first break, in the break direction", "onz_results.json",
              ["continuation", "first_break", "ret240_u"], "U"),
        claim(files, "difference_vs_matched_240", "First break minus matched random entries, 240-minute move (primary test)", "onz_results.json",
              ["matched", "first_break", "ret240_u", "difference"], "U"),
        claim(files, "smallest_effect_of_interest", "Smallest effect the study was designed to care about", "onz_results.json",
              ["classification", "smallest_effect_of_interest_u"], "U"),
        claim(files, "P1_net_points", "Policy P1 (first confirmed break), net points per trade", "onz_results.json",
              [P, "P1_first_break__target_1.5R", "net_pts"], "points per trade"),
        claim(files, "P2_net_points", "Policy P2 (second confirmed break), net points per trade", "onz_results.json",
              [P, "P2_second_break__target_1.5R", "net_pts"], "points per trade"),
        claim(files, "P3_net_points", "Policy P3 (retest confirmation), net points per trade", "onz_results.json",
              [P, "P3_retest_confirmation__target_1.5R", "net_pts"], "points per trade"),
        claim(files, "second_minus_first_240", "Second break minus first break, 240-minute move", "onz_results.json",
              ["E_second_vs_first_break", "continuation_second_minus_first", "ret240_u"], "U"),
        claim(files, "sequence_minus_ordinary_240", "Full sequence minus ordinary breaks after a smaller rebound, 240-minute move (unplanned)",
              "onz_results.json", ["sequence_vs_ordinary_breaks", "minus_break_after_smaller_rebound", "ret240_u"], "U"),
        claim(files, "ordinary_minus_matched_240", "Ordinary zone breaks minus matched random entries, 240-minute move (lead only)", "supp.json",
              ["b_ordinary_breaks_vs_matched", "both", "ret240_u", "difference"], "U", post_hoc=True),
    ]
    c = {x["id"]: x for x in claims}
    pct = lambda k: f"{100 * c[k]['estimate']:.0f}%"
    ci = lambda k: f"{c[k]['estimate']:+.2f} [{c[k]['ci95'][0]:+.2f}, {c[k]['ci95'][1]:+.2f}]"
    entry = dict(
        schema=KB.SCHEMA, finding_id="KB-ONZ-2026-11",
        experiment=dict(
            experiment_id="ONZ", experiment_name="Overnight, multi-day supply/demand zone study",
            experiment_type="exploratory_pattern_study", source_module="research.two_model.onz",
            related_hypothesis=("A zone that is touched, rebounds, is revisited and then broken marks a continuation in the "
                                "direction of the break"),
            related_relationship=None, related_strategy=None,
            dataset_reference="Databento GLBX.MDP3 ohlcv-1m NQ.c.0, full Globex session, 2017-04-03..2021-12-31 (held; $0)",
            parameter_reference=f"{REL}/ONZ_PREREG.md @ {FREEZE[0]}",
            lifecycle=[dict(status="created", at=FREEZE[1], ref=f"commit {FREEZE[0]} (definitions frozen before any outcome)"),
                       dict(status="running", at=FREEZE[1], ref="single frozen run"),
                       dict(status="completed", at=RESULTS[1], ref=f"commit {RESULTS[0]} (results)"),
                       dict(status="reviewed", at=OWNER_DECISION_RECORDED, ref=OWNER_DECISION),
                       dict(status="rejected", at=OWNER_DECISION_RECORDED, ref=OWNER_DECISION)],
            status_meaning=("'rejected' is the governed lifecycle status for the tested trading hypothesis: it is not "
                            "supported. The study itself is accepted as exploratory evidence and preserved."),
            predecessor=dict(experiment_id="SDZ", note="earlier regular-hours study; separate; not evidence for or against ONZ")),
        result=dict(
            outcome="no_incremental_edge", confidence=None,
            confidence_note=("not assigned: the governed field is a caller-supplied score and M-R1 has no validated way to "
                             "compute one. The intervals in lesson.claims carry the uncertainty."),
            validation_status="exploratory_not_validated", learned_at=RESULTS[1],
            summary=(f"On NQ in 2017-2021 the rejection, rebound, revisit and break sequence usually completed "
                     f"({pct('closed_through_by_expiry')} of rebounds ended with the zone closed through) but carried no "
                     f"continuation: the first break moved {ci('difference_vs_matched_240')} U against matched random entries "
                     f"over 240 minutes, and no predefined entry policy had positive net expectancy."),
            evidence_references=[
                *[dict(kind="experiment_registry", reference_id=i, description="research/two_model/EXPERIMENT_REGISTRY.csv row")
                  for i in ("ONZ-SEQ", "ONZ-P1", "ONZ-P2", "ONZ-P3")],
                dict(kind="preregistration", reference_id=f"{REL}/ONZ_PREREG.md@{FREEZE[0]}", description="frozen definitions"),
                dict(kind="report", reference_id=f"{REL}/ONZ_RESULTS.md@{RESULTS[0]}", description="results report"),
                dict(kind="results_file", reference_id=f"{REL}/out/onz_results.json", description="every statistic of the frozen run"),
                dict(kind="results_file", reference_id=f"{REL}/out/supp.json", description="post-hoc supplement (labelled)"),
                dict(kind="event_data", reference_id=f"{REL}/out/events.csv", description="one row per zone"),
                dict(kind="event_data", reference_id=f"{REL}/out/signals.csv", description="one row per signal"),
                dict(kind="owner_decision", reference_id="2026-11-11 close ONZ", description=OWNER_DECISION)]),
        lesson=dict(
            types=list(KB.LESSON_TYPES),
            statements={
                "HIGH_COMPLETION_PROBABILITY": (
                    f"The sequence looks reliable on a chart because it usually completes. After a meaningful rebound price "
                    f"returned to the zone in {pct('return_by_expiry')} of cases and closed through it in "
                    f"{pct('closed_through_by_expiry')} within the zone's five-day life ({pct('closed_through_within_1d')} "
                    f"within one trading day)."),
                "COMPLETION_IS_NOT_EXPECTANCY": (
                    f"Completion did not pay. The move 240 minutes after the first break averaged {ci('move_240_first_break')} U. "
                    f"Entering at the first break made {ci('P1_net_points')} points per trade after costs, at the second break "
                    f"{ci('P2_net_points')}, and on a retest confirmation {ci('P3_net_points')}."),
                "CONTROLS_CHALLENGED_SIGNAL": (
                    f"Matched controls removed the apparent signal. Against random entries matched on year, volatility, hour "
                    f"and prior trend the first break moved {ci('difference_vs_matched_240')} U. "
                    f"{pct('first_break_reclaimed_1d')} of first breaks were reclaimed within a day, but random matched "
                    f"entries saw the same adverse move {pct('chance_reclaim_1d')} of the time. Zone breaks with only a "
                    f"smaller rebound continued more than the full sequence ({ci('sequence_minus_ordinary_240')} U, unplanned)."),
                "SCOPED_NEGATIVE_RESULT": (
                    f"The evidence is exploratory: one instrument, one objective zone definition, a rising market "
                    f"({falling}), and no "
                    f"way to separate earnings or unscheduled news. It argues against using this sequence as a standalone "
                    f"entry signal in similar conditions. It does not show the sequence fails in conditions the sample did "
                    f"not contain.")},
            claims=claims,
            post_hoc_observations=[dict(
                status="POST_HOC_LEAD_NOT_A_FINDING",
                text=(f"Zone breaks with no meaningful rebound leaned positive against matched random entries "
                      f"({ci('ordinary_minus_matched_240')} U at 240 minutes). Unplanned, unadjusted and close to ordinary "
                      f"momentum; it would need its own preregistration on untouched data."))]),
        scope=dict(
            instruments=["NQ"], venue="CME Globex", sessions="full Globex session (regular hours and overnight)",
            timeframe="15-minute zones; 1-minute sequence; zones live five trading days",
            evidence_window=["2017-04-03", "2021-12-31"],
            definitions=("zone = complete 15-min consolidation base (2-8 bars, height <= 1.5 U) before a displacement bar "
                         "(body >= 1.25 U); touch -> rebound >= 1 U -> return -> first completed 15-min close beyond the far "
                         "boundary; U = mean true range of the last 20 regular-hours 15-min bars. Full detail in the "
                         "preregistration."),
            pattern_tags=["supply_demand_zone", "zone_break_after_rebound", "rejection_rebound_return_break",
                          "breakout_continuation_after_zone_break", "second_break_after_failed_break", "break_and_retest_entry"],
            decision_tags=["directional_entry_on_pattern_completion"],
            regime_coverage=cov),
        validity=dict(
            evidence_strength="exploratory", data_previously_explored=True, permanent_rule=False,
            not_covered=[f"falling markets ({falling})",
                         "instruments other than NQ", "other zone definitions, including hand-drawn zones",
                         "any period after 2021", "the effect of earnings and unscheduled news, which could not be tagged"],
            revisit_only_if=["a genuinely new economic hypothesis for why the sequence should carry information",
                             "data that no earlier Aurum study has used",
                             "a market regime the evidence did not contain, tested under its own preregistration"],
            review_after="2027-11-11T00:00:00+00:00"),
        guidance=dict(
            effect="ADVISORY_ONLY",
            when_matched_in_scope=[
                "Do not treat completion of this sequence as directional evidence.",
                "Expect a first break to be reclaimed about as often as chance for that distance.",
                "A proposal to trade this sequence repeats a tested idea and needs a new economic hypothesis first."],
            when_matched_out_of_scope=[
                "The evidence does not cover this instrument or these market conditions. Treat the finding as background, "
                "not as a result for this case.",
                "Any test here needs its own preregistration. The earlier negative result neither supports nor rules it out."],
            required_checks=["Compare with random entries matched on volatility, hour and prior trend.",
                             "Measure expectancy after costs, not the completion rate.",
                             "Compare any failure or success rate with the chance rate for the same price distance."],
            do_not=["infer an edge from how often the pattern completes",
                    "treat this finding as proof the pattern fails in regimes it did not cover",
                    "use this finding inside a replay dated before it was learned"]),
    )
    KB.validate(entry)
    return entry


if __name__ == "__main__":
    e = build()
    KB.KB_DIR.mkdir(exist_ok=True)
    p = KB.KB_DIR / f"{e['finding_id']}.json"
    p.write_text(json.dumps(e, indent=1) + "\n")
    print("wrote", p)
    print(json.dumps(e["scope"]["regime_coverage"], indent=1))
    for k, v in e["lesson"]["statements"].items():
        print(f"\n{k}: {v}")
