"""Tests for the M-R1 research knowledge base. Run: python -m pytest -q test_knowledge.py (from this directory)."""
import copy
import csv
import inspect
import json
from pathlib import Path

import pytest

import cycle
import knowledge as KB
import replay
import sources as S
from knowledge import KnowledgeBase, KnowledgeError, ns

ROOT = Path(__file__).resolve().parents[3]
TAG = ["zone_break_after_rebound"]
BULL = dict(long_trend="up", vol_state="normal", governed_regime="bull_trend")
AFTER = ns("2026-12-01T15:00:00+00:00")


@pytest.fixture(scope="module")
def kb():
    return KnowledgeBase.load()


@pytest.fixture(scope="module")
def onz(kb):
    return [f for f in kb.view(AFTER) if f.id == "KB-ONZ-2026-11"][0].raw


@pytest.fixture(scope="module")
def store():
    return S.build_store()


# ------------------------------------------------------------------ the ONZ entry
def test_onz_entry_carries_the_four_lessons(onz):
    assert set(onz["lesson"]["types"]) == {"HIGH_COMPLETION_PROBABILITY", "COMPLETION_IS_NOT_EXPECTANCY",
                                           "CONTROLS_CHALLENGED_SIGNAL", "SCOPED_NEGATIVE_RESULT"}
    assert onz["result"]["outcome"] == "no_incremental_edge" and onz["result"]["validation_status"] == "exploratory_not_validated"
    assert onz["validity"]["permanent_rule"] is False and onz["guidance"]["effect"] == "ADVISORY_ONLY"
    assert onz["result"]["confidence"] is None                # no invented probability


def test_every_claim_equals_the_frozen_output_it_cites(onz):
    for c in onz["lesson"]["claims"]:
        d = json.load(open(ROOT / c["source"]["file"]))
        for k in c["source"]["path"]:
            d = d[k]
        if isinstance(d, dict):
            assert c["estimate"] == d["est"] and c["ci95"] == [d["lo"], d["hi"]], c["id"]
        else:
            assert c["estimate"] == d, c["id"]
    ids = {c["id"] for c in onz["lesson"]["claims"]}
    assert {"closed_through_by_expiry", "difference_vs_matched_240", "P1_net_points", "first_break_reclaimed_1d"} <= ids


def test_every_entry_claim_equals_its_frozen_output(kb):
    """All findings (ONZ and the academic pilot): each claim equals the frozen result it cites; registry rows exist."""
    rows = {r["experiment_id"] for r in csv.DictReader(open(ROOT / "research/two_model/EXPERIMENT_REGISTRY.csv"))}
    for f in kb.view(AFTER):
        for c in f.raw["lesson"]["claims"]:
            d = json.load(open(ROOT / c["source"]["file"]))
            for k in c["source"]["path"]:
                d = d[k]
            if isinstance(d, dict):
                assert c["estimate"] == d["est"] and c["ci95"] == [d["lo"], d["hi"]], (f.id, c["id"])
            else:
                assert c["estimate"] == d, (f.id, c["id"])
        for r in f.raw["result"]["evidence_references"]:
            if r["kind"] == "experiment_registry":
                assert r["reference_id"] in rows, (f.id, r["reference_id"])


def test_entry_points_at_the_registry_and_does_not_replace_it(onz):
    rows = {r["experiment_id"] for r in csv.DictReader(open(ROOT / "research/two_model/EXPERIMENT_REGISTRY.csv"))}
    refs = [r for r in onz["result"]["evidence_references"] if r["kind"] == "experiment_registry"]
    assert {r["reference_id"] for r in refs} == {"ONZ-SEQ", "ONZ-P1", "ONZ-P2", "ONZ-P3"} <= rows
    for r in onz["result"]["evidence_references"]:
        if r["kind"] in ("results_file", "event_data"):
            assert (ROOT / r["reference_id"]).exists(), r["reference_id"]


def test_regime_coverage_states_what_the_evidence_lacks(onz):
    cov = onz["scope"]["regime_coverage"]
    assert cov["n_signals"] == 491 and abs(sum(cov["long_trend"].values()) - 1) < 1e-3
    assert cov["long_trend"].get("down", 0.0) < KB.MIN_COVERAGE          # falling markets are not in the evidence
    assert any("falling markets" in x for x in onz["validity"]["not_covered"])


def test_governed_registry_vocabulary_is_reused():
    from aurum_core.research_registry import evidence, lifecycle
    assert KB.assert_legal_transition is lifecycle.assert_legal_transition
    assert KB.EvidenceReference is evidence.EvidenceReference


# ------------------------------------------------------------------ the clock applies to knowledge too
def test_finding_is_invisible_before_it_was_learned(kb, onz):
    t = ns(onz["result"]["learned_at"])
    assert kb.view(ns("2019-07-30T20:00:02+00:00")) == [] and kb.view(t - 1) == []
    assert [f.id for f in kb.view(t)] == ["KB-ONZ-2026-11"]
    a = kb.advise(ns("2019-07-30T20:00:02+00:00"), dict(instrument="NQ", pattern_tags=TAG, conditions=BULL))
    assert a["findings_visible"] == 0 and a["advisories"] == []
    assert kb.check_proposal(ns("2021-06-01T00:00:00+00:00"), TAG, "NQ", BULL)["status"] == "NO_PRIOR_FINDING"


def test_replayed_decisions_carry_no_hindsight(store, kb, tmp_path):
    summary = replay.run(store, ["2019-07-30", "2019-07-31"], tmp_path / "a", kb=kb)
    recs = [json.loads(l) for l in open(tmp_path / "a" / "decisions.jsonl")]
    assert summary["decisions"] == 2
    for r in recs:
        assert r["knowledge"]["findings_visible"] == 0 and r["knowledge"]["advisories"] == []
        assert r["knowledge"]["findings_total"] == len(kb.view(AFTER)) and r["observation"]["conditions"]["status"] == "OK"


# ------------------------------------------------------------------ scoped, advisory, revisable
def test_in_scope_out_of_scope_and_unrelated(kb):
    ask = lambda inst, tags, cond: kb.advise(AFTER, dict(instrument=inst, pattern_tags=tags, conditions=cond))["advisories"]
    a = ask("NQ", TAG, BULL)
    assert len(a) == 1 and a[0]["weight_class"] == "IN_SCOPE" and a[0]["out_of_scope_reasons"] == []
    assert any("directional evidence" in g for g in a[0]["guidance"]) and a[0]["effect"] == "ADVISORY_ONLY"
    bear = ask("NQ", TAG, dict(BULL, long_trend="down"))
    assert bear[0]["weight_class"] == "OUT_OF_SCOPE" and "long_trend=down" in bear[0]["out_of_scope_reasons"][0]
    assert any("does not cover" in g for g in bear[0]["guidance"])
    assert ask("ES", TAG, BULL)[0]["weight_class"] == "OUT_OF_SCOPE"
    unk = ask("NQ", TAG, dict(long_trend="insufficient_history", vol_state="insufficient_history", governed_regime="uncertain"))
    assert unk[0]["weight_class"] == "OUT_OF_SCOPE" and all(c["covered"] == "unknown" for c in unk[0]["regime_coverage"].values())
    assert ask("NQ", ["overnight_variance"], BULL) == []


def test_review_date_flags_the_finding_as_due(kb):
    a = kb.advise(ns("2028-01-15T00:00:00+00:00"), dict(instrument="NQ", pattern_tags=TAG, conditions=BULL))["advisories"][0]
    assert any(f.startswith("REVIEW_DUE") for f in a["flags"])
    assert kb.advise(AFTER, dict(instrument="NQ", pattern_tags=TAG, conditions=BULL))["advisories"][0]["flags"] == []


def test_proposals_are_checked_but_not_vetoed_outside_scope(kb):
    inside = kb.check_proposal(AFTER, ["breakout_continuation_after_zone_break"], "NQ", BULL)
    assert inside["status"] == "REPEATS_NEGATIVE_FINDING_IN_SCOPE" and inside["requires_new_economic_hypothesis"] is True
    outside = kb.check_proposal(AFTER, ["breakout_continuation_after_zone_break"], "NQ", dict(BULL, long_trend="down"))
    assert outside["status"] == "PRIOR_FINDING_OUT_OF_SCOPE" and outside["requires_new_economic_hypothesis"] is False
    assert kb.check_proposal(AFTER, ["weekend_horizon"], "NQ", BULL)["status"] == "NO_PRIOR_FINDING"


def synthetic(onz, **over):
    """A finding learned in 2018 that matches the baseline's own decision tags (to exercise the replay path)."""
    e = copy.deepcopy(onz)
    e["finding_id"] = "KB-SYNTH-2018"
    e["experiment"]["lifecycle"] = [dict(status=s, at="2018-06-01T00:00:00+00:00", ref="synthetic")
                                    for s in ("created", "running", "completed", "reviewed", "rejected")]
    e["result"]["learned_at"] = "2018-06-01T00:00:00+00:00"
    e["scope"]["evidence_window"] = ["2017-04-03", "2018-05-31"]
    e["scope"]["decision_tags"] = list(cycle.DECISION_TAGS)
    e["scope"]["regime_coverage"] = dict(long_trend=dict(up=1.0), vol_state=dict(low=0.4, normal=0.3, high=0.3),
                                         governed_regime=dict(bull_trend=0.5, balanced_range=0.2, bear_trend=0.15,
                                                              bull_expansion=0.15))
    e["validity"]["review_after"] = "2030-01-01T00:00:00+00:00"
    e.update(over)
    return e


def test_a_visible_matching_finding_never_changes_the_forecast_or_the_action(store, onz, tmp_path):
    assert list(inspect.signature(cycle.decide).parameters) == ["obs", "fc", "policy"]
    assert list(inspect.signature(cycle.forecast).parameters) == ["obs", "rel"]
    e = synthetic(onz)
    KB.validate(e)
    sessions = ["2019-07-30", "2019-07-31", "2019-08-01", "2019-08-02", "2019-08-05"]
    replay.run(store, sessions, tmp_path / "with", kb=KnowledgeBase([KB.Finding(e)]), policy=cycle.PROBE_POLICY)
    replay.run(store, sessions, tmp_path / "without", kb=KnowledgeBase.empty(), policy=cycle.PROBE_POLICY)
    w = [json.loads(l) for l in open(tmp_path / "with" / "decisions.jsonl")]
    o = [json.loads(l) for l in open(tmp_path / "without" / "decisions.jsonl")]
    assert all(len(r["knowledge"]["advisories"]) == 1 for r in w) and all(r["knowledge"]["advisories"] == [] for r in o)
    assert {r["knowledge"]["advisories"][0]["weight_class"] for r in w} <= {"IN_SCOPE", "OUT_OF_SCOPE"}
    for a, b in zip(w, o):
        assert a["forecast"] == b["forecast"] and a["decision"] == b["decision"] and a["relevance"] == b["relevance"]
    ev = lambda d: [json.loads(l)["pnl"] for l in open(tmp_path / d / "evaluations.jsonl")]
    assert ev("with") == ev("without")


# ------------------------------------------------------------------ what the base refuses
@pytest.mark.parametrize("mutate, msg", [
    (lambda e: e["validity"].__setitem__("permanent_rule", True), "permanent_rule"),
    (lambda e: e["validity"].__setitem__("not_covered", []), "not_covered"),
    (lambda e: e["validity"].__setitem__("revisit_only_if", []), "revisit_only_if"),
    (lambda e: e["guidance"].__setitem__("effect", "VETO"), "ADVISORY_ONLY"),
    (lambda e: e["experiment"].__setitem__("lifecycle", [e["experiment"]["lifecycle"][0], e["experiment"]["lifecycle"][2]]), "illegal"),
    (lambda e: e["result"].__setitem__("learned_at", "2021-06-01T00:00:00+00:00"), "learned before"),
    (lambda e: e["result"].__setitem__("confidence", "1.5"), "confidence"),
    (lambda e: e["lesson"].__setitem__("types", ["GUARANTEED_EDGE"]), "lesson.types"),
])
def test_malformed_or_unlimited_findings_are_refused(onz, mutate, msg):
    e = copy.deepcopy(onz)
    mutate(e)
    with pytest.raises(ValueError) as err:
        KB.validate(e)
    assert msg in str(err.value)


def test_duplicate_ids_are_refused(onz):
    with pytest.raises(KnowledgeError):
        KnowledgeBase([KB.Finding(onz), KB.Finding(copy.deepcopy(onz))])
