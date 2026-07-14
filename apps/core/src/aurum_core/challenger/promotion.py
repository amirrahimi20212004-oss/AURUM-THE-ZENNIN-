"""Champion-Challenger promotion (task brief "Promotion"): "The
framework NEVER promotes automatically. Only produce one of:
PROMOTION_RECOMMENDED or DO_NOT_PROMOTE. Human approval remains
mandatory."

This module has exactly two capabilities, kept structurally separate:

1. `evaluate_promotion_decision`/`record_promotion_decision` — a pure,
   deterministic *recommendation*, never itself a mutation of `champions`,
   `registry`, or any live strategy. Distinct from
   `research.promotion.recommend_promotion` (a research-progression
   verdict over one family's `ValidationReport`) — this is the
   champion/challenger-level synthesis one layer up, folding in the
   Shadow/Paper eligibility checks `research.promotion` knows nothing
   about.
2. `promote_challenger` — the one function anywhere in this package
   that may insert a new `ChampionRow` after the initial seed. It is
   never called by `validation_pipeline`, `comparison`, or any other
   function in this package (grep-verifiable: it appears nowhere but
   its own definition and its own tests) — it structurally refuses to
   run without both a stored `PROMOTION_RECOMMENDED` decision and a
   non-empty human `approved_by` identity (mirrors DOC-15 §8.2 "human
   approval recorded with identity" and AC-15-4's "promotion without
   them must be impossible"). A future AI research agent may create
   hypotheses and challengers (task brief "Future AI Compatibility") —
   it has no path to this function that does not already require a
   human identity string.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import select

from aurum_core.challenger.challengers import get_challenger
from aurum_core.challenger.champions import Champion, create_promoted_champion
from aurum_core.challenger.db import session_scope
from aurum_core.challenger.eligibility import EligibilityAssessment
from aurum_core.challenger.lifecycle import get_status, record_status_change
from aurum_core.challenger.models import ChallengerEventRow
from aurum_core.registry import get_latest_strategy_state, record_strategy_state_event
from aurum_core.research.promotion import PromotionAssessment

ChallengerPromotionDecision = Literal["PROMOTION_RECOMMENDED", "DO_NOT_PROMOTE"]


class PromotionError(ValueError):
    """`promote_challenger` refused — a human tried to promote a
    challenger that has no recorded `PROMOTION_RECOMMENDED` decision, or
    supplied no identity, or the challenger is not (or no longer) at
    `promotion_candidate`."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PromotionDecision:
    challenger_id: str
    decision: ChallengerPromotionDecision
    reasons: tuple[str, ...]
    at: datetime


def evaluate_promotion_decision(
    *,
    research_promotion: PromotionAssessment,
    shadow_eligibility: EligibilityAssessment,
    paper_eligibility: EligibilityAssessment,
) -> tuple[ChallengerPromotionDecision, tuple[str, ...]]:
    """Pure synthesis, no I/O: `PROMOTION_RECOMMENDED` requires every
    one of — the research-progression ceiling
    (`candidate_for_validation`, `docs/27` §8's own ceiling, never
    higher), shadow eligibility, and paper eligibility. Any one missing
    is `DO_NOT_PROMOTE`, with every contributing reason surfaced, never
    only the first."""
    reasons: list[str] = []
    if research_promotion.recommendation != "candidate_for_validation":
        reasons.append(
            f"research promotion recommendation is {research_promotion.recommendation!r}, "
            "not 'candidate_for_validation'"
        )
    if shadow_eligibility.status != "eligible":
        reasons.append(
            f"shadow eligibility is {shadow_eligibility.status!r}: "
            f"{', '.join(shadow_eligibility.reason_codes)}"
        )
    if paper_eligibility.status != "eligible":
        reasons.append(
            f"paper eligibility is {paper_eligibility.status!r}: "
            f"{', '.join(paper_eligibility.reason_codes)}"
        )
    if reasons:
        return "DO_NOT_PROMOTE", tuple(reasons)
    return "PROMOTION_RECOMMENDED", (
        "every gate cleared: research promotion candidate_for_validation, "
        "shadow eligible, paper eligible",
    )


def record_promotion_decision(
    *,
    challenger_id: str,
    decision: ChallengerPromotionDecision,
    reasons: tuple[str, ...],
    at: datetime,
) -> None:
    with session_scope() as db:
        db.add(
            ChallengerEventRow(
                subject_id=challenger_id,
                correlation_id=None,
                kind="promotion_decision_issued",
                payload={
                    "decision": decision,
                    "reasons": list(reasons),
                    "at": at.isoformat(),
                },
                recorded_at=at,
            )
        )


def get_latest_promotion_decision(challenger_id: str) -> PromotionDecision | None:
    with session_scope() as db:
        row = db.execute(
            select(ChallengerEventRow)
            .where(
                ChallengerEventRow.subject_id == challenger_id,
                ChallengerEventRow.kind == "promotion_decision_issued",
            )
            .order_by(
                ChallengerEventRow.recorded_at.desc(), ChallengerEventRow.id.desc()
            )
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        return PromotionDecision(
            challenger_id=challenger_id,
            decision=row.payload["decision"],
            reasons=tuple(row.payload["reasons"]),
            at=row.recorded_at,
        )


def promote_challenger(
    *, challenger_id: str, approved_by: str, approval_note: str
) -> Champion:
    """The mechanical act of promotion — human-gated, never autonomous.
    Refuses unless:

    - the latest recorded decision for `challenger_id` is
      `PROMOTION_RECOMMENDED` (never re-evaluated here — this function
      trusts only what is already on record, exactly `docs/15` §7's
      "generated from tracker records only" applied to a decision
      instead of a report);
    - `approved_by` is a non-empty human identity string;
    - the challenger's lifecycle status is currently `promotion_candidate`
      (defense in depth: an already-`promoted`/`rejected`/`archived`
      challenger cannot be promoted again or after the fact).

    On success: inserts the new `ChampionRow`, advances the challenger's
    lifecycle to `promoted`, and reuses `registry.record_strategy_state_event`
    (already-existing mechanism, `validation_status="champion"` was
    already a valid value before this milestone) to make the promotion
    have genuine, platform-wide effect through the one ledger the rest
    of the platform already reads — never a second, parallel state
    store.
    """
    if not approved_by.strip():
        raise PromotionError(
            "approved_by must be a non-empty human identity — NG-06/DOC-15 §8.2: "
            "no autonomous promotion, ever"
        )
    if not approval_note.strip():
        raise PromotionError("approval_note must be a non-empty string")

    decision = get_latest_promotion_decision(challenger_id)
    if decision is None or decision.decision != "PROMOTION_RECOMMENDED":
        latest_decision_repr = (
            repr(decision.decision) if decision is not None else "None"
        )
        raise PromotionError(
            f"challenger {challenger_id!r} has no recorded PROMOTION_RECOMMENDED "
            f"decision (latest: {latest_decision_repr}) — "
            "promotion is impossible without one"
        )

    current_status = get_status(challenger_id)
    if current_status != "promotion_candidate":
        raise PromotionError(
            f"challenger {challenger_id!r} is not at 'promotion_candidate' "
            f"(current status: {current_status!r}) — cannot promote"
        )

    challenger = get_challenger(challenger_id)
    new_champion = create_promoted_champion(
        strategy_id=challenger.strategy_id,
        strategy_version=challenger.strategy_version,
        parameter_values=challenger.parameter_values,
        source_challenger_id=challenger_id,
        created_by=approved_by,
    )

    at = datetime.now(UTC)
    record_status_change(
        challenger_id=challenger_id,
        status="promoted",
        reason=f"promoted by {approved_by}: {approval_note}",
        at=at,
    )

    latest_state = get_latest_strategy_state(
        strategy_id=challenger.strategy_id, version=challenger.strategy_version
    ) or {
        "research_status": "candidate_for_shadow_research",
        "health_state": "healthy",
        "activation_state": "research_only",
    }
    record_strategy_state_event(
        strategy_id=challenger.strategy_id,
        version=challenger.strategy_version,
        validation_status="champion",
        research_status=latest_state["research_status"],
        health_state=latest_state["health_state"],
        activation_state=latest_state["activation_state"],
        note=(
            f"champion {new_champion.champion_id!r} promoted from challenger "
            f"{challenger_id!r}, approved by {approved_by}: {approval_note}"
        ),
    )

    with session_scope() as db:
        db.add(
            ChallengerEventRow(
                subject_id=challenger_id,
                correlation_id=None,
                kind="champion_promoted",
                payload={
                    "new_champion_id": new_champion.champion_id,
                    "approved_by": approved_by,
                    "approval_note": approval_note,
                    "at": at.isoformat(),
                },
                recorded_at=at,
            )
        )
    return new_champion
