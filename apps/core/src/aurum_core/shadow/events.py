"""Shadow Decision Log (`docs/19` §3; ADR-0013 Part C). One generic,
append-only, `kind`-discriminated event stream per session — "nothing
disappears": every candidate a strategy proposes, every rejection,
every risk veto, every research approval, every validation result, and
every promotion recommendation is persisted here, regardless of
outcome, exactly mirroring `pipeline.validation`'s "nothing disappears"
convention one layer up.

`shadow.monitoring`/`.comparison`/`.alerts` build their own typed
constructors on top of the same `record_shadow_event`/`list_shadow_events`
primitives this module exposes — kept here because Part C's decision
kinds are this module's own direct responsibility, and every other
part's event *kind* namespace must stay disjoint from these seven.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from aurum_core.common.time import require_utc
from aurum_core.shadow.db import session_scope
from aurum_core.shadow.models import ShadowEventRow

DecisionKind = Literal[
    "no_trade",
    "candidate",
    "rejected_candidate",
    "risk_veto",
    "research_approval",
    "validation_result",
    "promotion_recommendation",
]

DECISION_KINDS: frozenset[str] = frozenset(
    {
        "no_trade",
        "candidate",
        "rejected_candidate",
        "risk_veto",
        "research_approval",
        "validation_result",
        "promotion_recommendation",
    }
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ShadowEvent:
    id: int
    session_id: str
    correlation_id: str | None
    kind: str
    payload: dict[str, Any]
    recorded_at: datetime


def record_shadow_event(
    *,
    session_id: str,
    correlation_id: str | None,
    kind: str,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    """The one write path every `shadow` sub-module uses — append-only,
    never conditional, never overwritten (`docs/19` §3: "nothing
    disappears")."""
    if not session_id.strip():
        raise ValueError("session_id must be a non-empty string")
    if not kind.strip():
        raise ValueError("kind must be a non-empty string")
    require_utc(recorded_at, field_name="recorded_at")
    with session_scope() as db:
        db.add(
            ShadowEventRow(
                session_id=session_id,
                correlation_id=correlation_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_shadow_events(
    session_id: str, *, kind: str | None = None
) -> tuple[ShadowEvent, ...]:
    """Every event for `session_id`, in recorded order, optionally
    filtered to one `kind`. Never filtered to "only the interesting
    ones" — the caller decides what to do with a `no_trade` row just as
    much as a `promotion_recommendation` row."""
    with session_scope() as db:
        query = db.query(ShadowEventRow).filter(ShadowEventRow.session_id == session_id)
        if kind is not None:
            query = query.filter(ShadowEventRow.kind == kind)
        rows = query.order_by(
            ShadowEventRow.recorded_at.asc(), ShadowEventRow.id.asc()
        ).all()
        return tuple(
            ShadowEvent(
                id=row.id,
                session_id=row.session_id,
                correlation_id=row.correlation_id,
                kind=row.kind,
                payload=dict(row.payload),
                recorded_at=row.recorded_at,
            )
            for row in rows
        )


def list_shadow_events_by_correlation(correlation_id: str) -> tuple[ShadowEvent, ...]:
    """Every event sharing one pipeline cycle's `correlation_id` — the
    single-cycle "what happened" reconstruction (candidate through
    promotion recommendation), across every session (a correlation_id
    is unique per cycle regardless of session)."""
    with session_scope() as db:
        rows = (
            db.query(ShadowEventRow)
            .filter(ShadowEventRow.correlation_id == correlation_id)
            .order_by(ShadowEventRow.recorded_at.asc(), ShadowEventRow.id.asc())
            .all()
        )
        return tuple(
            ShadowEvent(
                id=row.id,
                session_id=row.session_id,
                correlation_id=row.correlation_id,
                kind=row.kind,
                payload=dict(row.payload),
                recorded_at=row.recorded_at,
            )
            for row in rows
        )


def record_no_trade(
    *,
    session_id: str,
    correlation_id: str,
    reason_codes: Sequence[str],
    evaluation_time: datetime,
) -> None:
    record_shadow_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="no_trade",
        payload={
            "reason_codes": list(reason_codes),
            "evaluation_time": evaluation_time.isoformat(),
        },
        recorded_at=evaluation_time,
    )


def record_candidate(
    *,
    session_id: str,
    correlation_id: str,
    setup_id: str,
    strategy_id: str,
    strategy_version: str,
    direction: str,
    entry_price: str,
    stop_price: str,
    target_price: str,
    regime_reference: str | None,
    feature_vector_reference: str | None,
    evaluation_time: datetime,
) -> None:
    """Every candidate a strategy proposes, whether it survives
    validation/ranking/risk or not (`docs/19` §3: "records every
    candidate")."""
    record_shadow_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="candidate",
        payload={
            "setup_id": setup_id,
            "strategy_id": strategy_id,
            "strategy_version": strategy_version,
            "direction": direction,
            "entry_price": entry_price,
            "stop_price": stop_price,
            "target_price": target_price,
            "regime_reference": regime_reference,
            "feature_vector_reference": feature_vector_reference,
            "evaluation_time": evaluation_time.isoformat(),
        },
        recorded_at=evaluation_time,
    )


def record_rejected_candidate(
    *,
    session_id: str,
    correlation_id: str,
    setup_id: str,
    strategy_id: str,
    reason_codes: Sequence[str],
    stage: str,
    evaluation_time: datetime,
) -> None:
    """A candidate that failed validation or was superseded/suppressed
    at ranking — `stage` is `"validation"` or `"ranking"`, distinguishing
    *where* it was rejected without inventing a new taxonomy beyond
    what `pipeline.validation`/`.ranking` already report."""
    record_shadow_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="rejected_candidate",
        payload={
            "setup_id": setup_id,
            "strategy_id": strategy_id,
            "reason_codes": list(reason_codes),
            "stage": stage,
            "evaluation_time": evaluation_time.isoformat(),
        },
        recorded_at=evaluation_time,
    )


def record_risk_veto(
    *,
    session_id: str,
    correlation_id: str,
    candidate_params_hash: str,
    risk_profile_version: str,
    reason_codes: Sequence[str],
    evaluation_time: datetime,
) -> None:
    record_shadow_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="risk_veto",
        payload={
            "candidate_params_hash": candidate_params_hash,
            "risk_profile_version": risk_profile_version,
            "reason_codes": list(reason_codes),
            "evaluation_time": evaluation_time.isoformat(),
        },
        recorded_at=evaluation_time,
    )


def record_research_approval(
    *,
    session_id: str,
    correlation_id: str,
    candidate_params_hash: str,
    risk_profile_version: str,
    approved_size: str,
    approved_r_multiple: str,
    calculation_fingerprint: str,
    evaluation_time: datetime,
) -> None:
    """The risk evaluator's approval outcome — named "research approval"
    (`docs/19` §1/Part C) because every risk evaluator this milestone
    may legitimately use in shadow mode remains research-scoped
    (`docs/09` §8: `DeterministicRiskEvaluator` is research-ready, not
    shadow-ready in the `docs/15` §7 sense; see `shadow.runner`'s module
    docstring) — this event never claims a live-eligible approval."""
    record_shadow_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="research_approval",
        payload={
            "candidate_params_hash": candidate_params_hash,
            "risk_profile_version": risk_profile_version,
            "approved_size": approved_size,
            "approved_r_multiple": approved_r_multiple,
            "calculation_fingerprint": calculation_fingerprint,
            "evaluation_time": evaluation_time.isoformat(),
        },
        recorded_at=evaluation_time,
    )


def record_validation_result(
    *,
    session_id: str,
    correlation_id: str,
    stage: str,
    verdict: str,
    reasons: Sequence[str],
    evaluation_time: datetime,
) -> None:
    """Mirrors one `research.validation.StageResult` — recorded only
    when a shadow cycle actually triggers a validation pass (shadow
    itself does not re-run the full `docs/15` §7 battery every cycle;
    see `shadow.runner`)."""
    record_shadow_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="validation_result",
        payload={
            "stage": stage,
            "verdict": verdict,
            "reasons": list(reasons),
            "evaluation_time": evaluation_time.isoformat(),
        },
        recorded_at=evaluation_time,
    )


def record_promotion_recommendation(
    *,
    session_id: str,
    correlation_id: str,
    recommendation: str,
    reasons: Sequence[str],
    evaluation_time: datetime,
) -> None:
    """Mirrors one `research.promotion.PromotionAssessment`."""
    record_shadow_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="promotion_recommendation",
        payload={
            "recommendation": recommendation,
            "reasons": list(reasons),
            "evaluation_time": evaluation_time.isoformat(),
        },
        recorded_at=evaluation_time,
    )
