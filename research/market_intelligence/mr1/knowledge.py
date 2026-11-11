"""M-R1 research knowledge base: what earlier research found, held under the same clock as market facts.

Reused governed vocabulary (`aurum_core.research_registry`): the experiment lifecycle with its legal transitions, the
confidence range guard, and `EvidenceReference`. The governed module stores its records in Postgres, which this
environment lacks, so each finding is one JSON file whose `experiment` and `result` sections carry the same field
names as the governed `ResearchExperiment` and `ExperimentResult`.

This does NOT duplicate the experiment registry (`research/two_model/EXPERIMENT_REGISTRY.csv`). A finding points at
registry rows, reports, result files and commits, and adds only what those do not hold: the lesson, the conditions
its evidence covers, and the moment it became known.

Rules enforced here
* VISIBILITY. A finding exists only at or after `learned_at`. A 2026 finding can never inform a replayed 2019
  decision. `view(as_of)` is the only read path.
* NEVER IN-SAMPLE. A finding cannot be learned before its evidence window ends (checked at load), so it can never be
  visible at a time inside the period it was derived from.
* NO PERMANENT RULES. Every finding must say what its evidence does not cover and what would justify revisiting it.
  A finding without stated limits is refused at load.
* ADVISORY ONLY. An advisory is text plus required checks attached to a record. It never changes a forecast, a
  probability or an action.
* REGIME SCOPE. An advisory is IN_SCOPE only when the instrument matches and the current market conditions were
  represented in the evidence; otherwise it is OUT_OF_SCOPE and says so.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "apps/core/src", ROOT / "packages/contracts/src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
from aurum_core.research_registry.classification import validate_confidence  # noqa: E402  (governed)
from aurum_core.research_registry.evidence import EvidenceReference  # noqa: E402  (governed)
from aurum_core.research_registry.lifecycle import LifecycleError, assert_legal_transition, \
    is_valid_experiment_status  # noqa: E402  (governed)

SCHEMA = "mr1-knowledge-0.1"
KB_DIR = HERE.parent / "knowledge_base"
LESSON_TYPES = {
    "HIGH_COMPLETION_PROBABILITY": "a visually convincing pattern whose sequence usually completes",
    "COMPLETION_IS_NOT_EXPECTANCY": "a high completion probability that did not become positive trading expectancy",
    "CONTROLS_CHALLENGED_SIGNAL": "matched controls removed or reversed the apparent signal",
    "SCOPED_NEGATIVE_RESULT": "a negative result that informs later assessments without being a rule for all regimes",
    # academic pilot (2026-11-11)
    "DEVELOPMENT_SUPPORT_NOT_VALIDATED": "a published effect that appeared in explored data and still needs independent data",
    "EFFECT_SMALLER_THAN_COSTS": "an effect whose size is at or below realistic trading costs",
    "EXPOSURE_NOT_TIMING": "a rule whose returns in the sample equal passive market exposure, so it shows no timing skill",
    "INCONCLUSIVE_UNDERPOWERED": "a test too small or too noisy to support or reject the claim",
}
MIN_COVERAGE = 0.10        # PROVISIONAL: a condition counts as covered when at least 10% of the evidence shares it
REGIME_DIMS = ("long_trend", "vol_state", "governed_regime")
UNKNOWN_LABELS = {"insufficient_history", "uncertain", None}


class KnowledgeError(ValueError):
    pass


def ns(ts: str) -> int:
    return int(pd.Timestamp(ts).tz_convert("UTC").value if pd.Timestamp(ts).tzinfo else pd.Timestamp(ts, tz="UTC").value)


def validate(e: dict) -> None:
    """Refuse a finding that is malformed, illegal under the governed lifecycle, or stated without limits."""
    need = lambda cond, msg: (_ for _ in ()).throw(KnowledgeError(f"{e.get('finding_id', '?')}: {msg}")) if not cond else None
    need(e.get("schema") == SCHEMA, f"schema must be {SCHEMA}")
    for k in ("finding_id", "experiment", "result", "lesson", "scope", "validity", "guidance"):
        need(k in e, f"missing section {k}")
    x, r, les, sc, val, g = (e[k] for k in ("experiment", "result", "lesson", "scope", "validity", "guidance"))
    for k in ("experiment_id", "experiment_name", "experiment_type", "source_module", "lifecycle"):
        need(x.get(k), f"experiment.{k} missing")
    # governed lifecycle: every step legal, timestamps never go backwards
    prev, prev_t = None, None
    for step in x["lifecycle"]:
        need(is_valid_experiment_status(step["status"]), f"unknown lifecycle status {step['status']}")
        if prev is not None:
            try:
                assert_legal_transition(prev, step["status"])
            except LifecycleError as err:
                raise KnowledgeError(f"{e['finding_id']}: {err}") from err
        else:
            need(step["status"] == "created", "lifecycle must start at 'created'")
        t = ns(step["at"])
        need(prev_t is None or t >= prev_t, "lifecycle timestamps go backwards")
        prev, prev_t = step["status"], t
    done = [s for s in x["lifecycle"] if s["status"] == "completed"]
    need(done, "a finding needs a completed experiment")
    for k in ("outcome", "validation_status", "summary", "learned_at", "evidence_references"):
        need(r.get(k), f"result.{k} missing")
    if r.get("confidence") is not None:
        validate_confidence(Decimal(str(r["confidence"])))
    for ref in r["evidence_references"]:
        ev = EvidenceReference(kind=ref["kind"], reference_id=ref["reference_id"], description=ref.get("description"))
        need(ev.kind.strip() and ev.reference_id.strip(), "empty evidence reference")
    need(ns(r["learned_at"]) >= ns(done[0]["at"]), "a finding cannot be learned before its experiment completed")
    w0, w1 = sc.get("evidence_window", (None, None))
    need(w0 and w1 and w0 <= w1, "scope.evidence_window missing or reversed")
    need(ns(r["learned_at"]) > ns(w1), "a finding cannot be learned before its evidence window ended")
    need(sc.get("instruments"), "scope.instruments missing")
    need(sc.get("pattern_tags") or sc.get("decision_tags"), "scope needs pattern_tags or decision_tags")
    need(les.get("types") and set(les["types"]) <= set(LESSON_TYPES), "lesson.types missing or unknown")
    need(set(les.get("statements", {})) == set(les["types"]), "one statement per lesson type is required")
    # nothing here is a permanent rule
    need(val.get("permanent_rule") is False, "validity.permanent_rule must be false")
    need(val.get("not_covered"), "validity.not_covered must list what the evidence does not cover")
    need(val.get("revisit_only_if"), "validity.revisit_only_if must say what would justify revisiting")
    need(val.get("evidence_strength") in ("exploratory", "validated"), "validity.evidence_strength invalid")
    need(val.get("review_after"), "validity.review_after missing")
    need(g.get("effect") == "ADVISORY_ONLY", "guidance.effect must be ADVISORY_ONLY")
    need(g.get("required_checks"), "guidance.required_checks missing")


@dataclass(frozen=True)
class Finding:
    raw: dict

    @property
    def id(self) -> str:
        return self.raw["finding_id"]

    @property
    def learned_at(self) -> int:
        return ns(self.raw["result"]["learned_at"])

    @property
    def tags(self) -> set:
        s = self.raw["scope"]
        return set(s.get("pattern_tags", [])) | set(s.get("decision_tags", []))

    def window(self) -> tuple[int, int]:
        w0, w1 = self.raw["scope"]["evidence_window"]
        return ns(w0), ns(w1) + 86_400 * 1_000_000_000 - 1


class KnowledgeBase:
    def __init__(self, findings: list[Finding]):
        ids = [f.id for f in findings]
        if len(set(ids)) != len(ids):
            raise KnowledgeError("duplicate finding ids")
        self._f = sorted(findings, key=lambda f: (f.learned_at, f.id))

    @classmethod
    def load(cls, directory: Path = KB_DIR) -> "KnowledgeBase":
        out = []
        for p in sorted(Path(directory).glob("*.json")):
            e = json.loads(p.read_text())
            validate(e)
            out.append(Finding(e))
        return cls(out)

    @classmethod
    def empty(cls) -> "KnowledgeBase":
        return cls([])

    def view(self, as_of: int) -> list[Finding]:
        """Findings known at `as_of`, and nothing else."""
        return [f for f in self._f if f.learned_at <= as_of]

    def advise(self, as_of: int, context: dict) -> dict:
        """Advisories for a decision or proposal context. `context` holds instrument, pattern_tags, decision_tags and
        the conditions labels (long_trend, vol_state). Uses only findings visible at `as_of`."""
        vis = self.view(as_of)
        want = set(context.get("pattern_tags", [])) | set(context.get("decision_tags", []))
        cond = context.get("conditions", {}) or {}
        adv = []
        for f in vis:
            assert f.learned_at <= as_of                      # hindsight guard (also guaranteed by view)
            hit = sorted(f.tags & want)
            if not hit:
                continue
            raw = f.raw
            sc, val, g = raw["scope"], raw["validity"], raw["guidance"]
            reasons = []
            if context.get("instrument") not in sc["instruments"]:
                reasons.append(f"instrument {context.get('instrument')} not in the evidence ({', '.join(sc['instruments'])})")
            cov = {}
            for dim in REGIME_DIMS:
                label, table = cond.get(dim), (sc.get("regime_coverage", {}) or {}).get(dim)
                if label in UNKNOWN_LABELS or not table:
                    cov[dim] = dict(label=label, share_of_evidence=None, covered="unknown")
                    reasons.append(f"{dim} of the current market is unknown: coverage cannot be confirmed")
                    continue
                share = float(table.get(label, 0.0))
                ok = share >= MIN_COVERAGE
                cov[dim] = dict(label=label, share_of_evidence=share, covered=ok)
                if not ok:
                    reasons.append(f"{dim}={label} was {share:.0%} of the evidence (below {MIN_COVERAGE:.0%})")
            assert as_of > f.window()[1]                      # never inside the finding's own evidence window
            flags = []
            if as_of > ns(val["review_after"]):
                flags.append("REVIEW_DUE: past the finding's review date")
            in_scope = not reasons
            adv.append(dict(
                finding_id=f.id, matched_tags=hit, outcome=raw["result"]["outcome"],
                validation_status=raw["result"]["validation_status"], evidence_strength=val["evidence_strength"],
                lesson_types=raw["lesson"]["types"], weight_class="IN_SCOPE" if in_scope else "OUT_OF_SCOPE",
                out_of_scope_reasons=reasons, regime_coverage=cov, flags=flags, effect=g["effect"],
                guidance=g["when_matched_in_scope"] if in_scope else g["when_matched_out_of_scope"],
                required_checks=g["required_checks"], do_not=g.get("do_not", []),
                revisit_only_if=val["revisit_only_if"], learned_at=raw["result"]["learned_at"],
                references=[r["reference_id"] for r in raw["result"]["evidence_references"]]))
        return dict(as_of=int(as_of), schema=SCHEMA, findings_visible=len(vis), findings_total=len(self._f),
                    advisories=adv, effect="ADVISORY_ONLY",
                    note=("no research finding was available at this time" if not vis else
                          "no visible finding matches this context" if not adv else
                          "advisories inform the record; they do not change the forecast or the action"))

    def check_proposal(self, as_of: int, tags: list[str], instrument: str = "NQ", conditions: dict | None = None) -> dict:
        """Prior findings that bear on a proposed hypothesis. A proposal that repeats a tested idea inside the scope of
        a negative finding needs a genuinely new economic hypothesis. Outside that scope the finding is information,
        not a veto."""
        a = self.advise(as_of, dict(instrument=instrument, pattern_tags=tags, conditions=conditions or {}))
        prior = [x for x in a["advisories"]]
        blocked = [x["finding_id"] for x in prior if x["weight_class"] == "IN_SCOPE" and x["outcome"].startswith("no_")]
        return dict(as_of=int(as_of), findings_visible=a["findings_visible"],
                    prior_findings=[dict(finding_id=x["finding_id"], outcome=x["outcome"], weight_class=x["weight_class"],
                                         matched_tags=x["matched_tags"], out_of_scope_reasons=x["out_of_scope_reasons"],
                                         revisit_only_if=x["revisit_only_if"]) for x in prior],
                    requires_new_economic_hypothesis=bool(blocked), repeats_negative_finding_in_scope=blocked,
                    status=("REPEATS_NEGATIVE_FINDING_IN_SCOPE" if blocked else
                            "PRIOR_FINDING_OUT_OF_SCOPE" if prior else "NO_PRIOR_FINDING"))
