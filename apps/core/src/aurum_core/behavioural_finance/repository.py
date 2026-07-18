"""The assembled `Observation` read model (`docs/49` §4.3) -- mirrors
every other module's "immutable row + fields resolved fresh from the
event log" assembly exactly. Every derived field (`status`,
`confidence_score`, `evidence_references`, `last_review_at`) is
recomputed from `observation_events` at read time -- never cached,
never a mutable column (P-06).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import select

from aurum_core.behavioural_finance.db import session_scope
from aurum_core.behavioural_finance.events import list_events_for_observation
from aurum_core.behavioural_finance.lifecycle import ObservationStatus
from aurum_core.behavioural_finance.models import ObservationRow
from aurum_core.common.time import require_utc

if TYPE_CHECKING:
    # Avoids a real circular import: `evidence.py` imports this module
    # for `Observation`/`assemble_observation`; this module only needs
    # `EvidenceReference` for static typing, never at runtime.
    from aurum_core.behavioural_finance.evidence import EvidenceReference

_STATUS_BY_KIND: dict[str, ObservationStatus] = {
    "OBSERVED": "observed",
    "REVIEWED": "reviewed",
    "ACCEPTED": "accepted",
    "REJECTED": "rejected",
    "ARCHIVED": "archived",
}
"""`EVIDENCE_ASSOCIATED` is deliberately absent -- it never changes
status (ADR-0033 Decision)."""


class DuplicateObservationError(ValueError):
    """Raised when `insert_observation` is asked to create an
    `observation_id` that already exists -- an observation is a fact,
    never silently overwritten (docs/02 P-06, mirrors
    `hypothesis_engine.DuplicateHypothesisError`'s identical
    discipline)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Observation:
    observation_id: str
    observation_type: str
    description: str
    related_assets: tuple[str, ...]
    market_regime: str | None
    confidence_score: Decimal | None
    evidence_references: "tuple[EvidenceReference, ...]"
    related_relationships: tuple[str, ...]
    related_hypotheses: tuple[str, ...]
    observed_at: datetime
    last_review_at: datetime
    status: ObservationStatus
    notes: str | None


def insert_observation(
    *,
    observation_id: str,
    observation_type: str,
    description: str,
    related_assets: tuple[str, ...],
    related_relationships: tuple[str, ...],
    related_hypotheses: tuple[str, ...],
    observed_at: datetime,
    market_regime: str | None = None,
    notes: str | None = None,
) -> None:
    if not observation_id.strip():
        raise ValueError("observation_id must be a non-empty string")
    if not observation_type.strip():
        raise ValueError("observation_type must be a non-empty string")
    if not description.strip():
        raise ValueError("description must be a non-empty string")
    require_utc(observed_at, field_name="observed_at")
    with session_scope() as session:
        if session.get(ObservationRow, observation_id) is not None:
            raise DuplicateObservationError(
                f"observation_id {observation_id!r} already exists"
            )
        session.add(
            ObservationRow(
                observation_id=observation_id,
                observation_type=observation_type,
                description=description,
                related_assets=list(related_assets),
                market_regime=market_regime,
                related_relationships=list(related_relationships),
                related_hypotheses=list(related_hypotheses),
                observed_at=observed_at,
                notes=notes,
            )
        )


def get_observation_row(observation_id: str) -> ObservationRow | None:
    with session_scope() as session:
        return session.get(ObservationRow, observation_id)


def assemble_observation(observation_id: str) -> Observation:
    from aurum_core.behavioural_finance.evidence import EvidenceReference

    row = get_observation_row(observation_id)
    if row is None:
        raise LookupError(f"no observation {observation_id!r}")
    events = list_events_for_observation(observation_id)

    status: ObservationStatus = "observed"
    confidence_score: Decimal | None = None
    evidence_references: list[EvidenceReference] = []
    last_review_at: datetime = row.observed_at

    for event in events:
        if event.kind in _STATUS_BY_KIND:
            status = _STATUS_BY_KIND[event.kind]
        last_review_at = event.recorded_at
        if event.kind in ("OBSERVED", "REVIEWED", "ACCEPTED"):
            raw_confidence = event.payload.get("confidence_score")
            if raw_confidence is not None:
                confidence_score = Decimal(raw_confidence)
        if event.kind == "EVIDENCE_ASSOCIATED":
            for raw in event.payload["references"]:
                evidence_references.append(
                    EvidenceReference(
                        kind=raw["kind"],
                        reference_id=raw["reference_id"],
                        description=raw.get("description"),
                    )
                )

    return Observation(
        observation_id=row.observation_id,
        observation_type=row.observation_type,
        description=row.description,
        related_assets=tuple(row.related_assets),
        market_regime=row.market_regime,
        confidence_score=confidence_score,
        evidence_references=tuple(evidence_references),
        related_relationships=tuple(row.related_relationships),
        related_hypotheses=tuple(row.related_hypotheses),
        observed_at=row.observed_at,
        last_review_at=last_review_at,
        status=status,
        notes=row.notes,
    )


def list_observations(
    *,
    observation_type: str | None = None,
    status: ObservationStatus | None = None,
    asset: str | None = None,
    market_regime: str | None = None,
    hypothesis_id: str | None = None,
) -> tuple[Observation, ...]:
    """Generic filter query the five named repository queries (`docs/49`
    §8) are built from. `status`/`asset`/`hypothesis_id` are filtered
    in Python after assembly, since status is derived from the event
    log and `related_assets`/`related_hypotheses` are JSONB arrays,
    never queryable columns directly."""
    with session_scope() as session:
        query = select(ObservationRow)
        if observation_type is not None:
            query = query.where(ObservationRow.observation_type == observation_type)
        if market_regime is not None:
            query = query.where(ObservationRow.market_regime == market_regime)
        query = query.order_by(ObservationRow.observed_at)
        rows = session.execute(query).scalars().all()
        observation_ids = tuple(row.observation_id for row in rows)

    observations = tuple(
        assemble_observation(observation_id) for observation_id in observation_ids
    )
    if status is not None:
        observations = tuple(o for o in observations if o.status == status)
    if asset is not None:
        observations = tuple(o for o in observations if asset in o.related_assets)
    if hypothesis_id is not None:
        observations = tuple(
            o for o in observations if hypothesis_id in o.related_hypotheses
        )
    return observations


def list_by_category(observation_type: str) -> tuple[Observation, ...]:
    return list_observations(observation_type=observation_type)


def list_by_asset(asset: str) -> tuple[Observation, ...]:
    return list_observations(asset=asset)


def list_by_status(status: ObservationStatus) -> tuple[Observation, ...]:
    return list_observations(status=status)


def list_by_market_regime(market_regime: str) -> tuple[Observation, ...]:
    return list_observations(market_regime=market_regime)


def list_by_hypothesis(hypothesis_id: str) -> tuple[Observation, ...]:
    return list_observations(hypothesis_id=hypothesis_id)


__all__ = [
    "DuplicateObservationError",
    "Observation",
    "assemble_observation",
    "get_observation_row",
    "insert_observation",
    "list_by_asset",
    "list_by_category",
    "list_by_hypothesis",
    "list_by_market_regime",
    "list_by_status",
    "list_observations",
]
