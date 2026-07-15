"""Research unit registration (Milestone 20 task brief "Research Unit").
"Introduce a research unit capable of representing one hypothesis" --
this module is the structural gate every feature experiment, validation
run, and evidence report ultimately traces back to, exactly the role
`research.hypotheses.register_hypothesis` already plays one layer down
for Milestone 3's own experiment framework.

**Reuse, don't duplicate.** A research unit's causal claim is not a new
concept parallel to `research.hypotheses.Hypothesis` -- it *is* one,
seen from the discovery layer. `register_research_unit` registers the
underlying hypothesis via `research.hypotheses.register_hypothesis`
using `unit_id` itself as the `hypothesis_id` (a research unit and its
hypothesis share one identity, one row each, never two independently
allocated ids that could drift apart) -- `title` becomes the
hypothesis's `statement`, `description` becomes its `mechanism_reasoning`,
structurally enforcing DOC-15 §4.2's "a stated causal mechanism, not
just an observed correlation" for every research unit this framework
ever creates, for free. This module's own `research_units` row then
stores only the fields genuinely new at this layer (hypothesis type,
required features, instrument scope, timeframes, regime, horizon,
reproducibility fingerprint) -- never a second copy of the statement or
mechanism text.

Promotion status and evidence grade are never mutable columns on
`ResearchUnitRow` -- both are derived from the latest matching
`DiscoveryEventRow` (`discovery.lifecycle.get_status` /
`get_latest_evidence_grade` below), mirroring `challenger.champions`/
`challenger.lifecycle`'s identical "current state is always the latest
event" discipline.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps

from sqlalchemy import select

from aurum_core.discovery.db import session_scope
from aurum_core.discovery.lifecycle import get_status, record_initial_draft
from aurum_core.discovery.models import DiscoveryEventRow, ResearchUnitRow
from aurum_core.discovery.vocabulary import (
    ALL_HYPOTHESIS_CATEGORIES,
    ALL_INSTRUMENT_CLASSES,
)
from aurum_core.research.hypotheses import register_hypothesis


class ResearchUnitError(ValueError):
    """A research-unit registration violated this module's rules."""


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ResearchUnitError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchUnit:
    """The full, assembled read model -- task brief's 15 named fields,
    exactly. `promotion_status` and `evidence_grade` are always resolved
    fresh from `discovery_events` at read time, never cached on this
    object beyond the moment it was built."""

    unit_id: str
    title: str
    description: str
    creator: str
    created_at: datetime
    hypothesis_type: str
    expected_behaviour: str
    required_features: tuple[str, ...]
    target_instrument_class: str
    supported_timeframes: tuple[str, ...]
    required_market_regime: str | None
    expected_holding_horizon: str
    promotion_status: str
    evidence_grade: str | None
    reproducibility_fingerprint: str


def compute_research_unit_fingerprint(
    *,
    hypothesis_type: str,
    required_features: tuple[str, ...],
    target_instrument_class: str,
    supported_timeframes: tuple[str, ...],
    required_market_regime: str | None,
    expected_holding_horizon: str,
) -> str:
    """Content-addressed hash over a research unit's defining, scope-level
    fields -- mirrors `challenger.champions.compute_champion_fingerprint`'s
    own "sha256 over sorted JSON" pattern exactly (no shared helper exists
    between the two domains, so the pattern is replicated, not imported).
    This is the "Reproducibility fingerprint" field: two research units
    declaring an identical scope always fingerprint identically,
    regardless of `unit_id`, `title`, or `creator`."""
    payload = {
        "hypothesis_type": hypothesis_type,
        "required_features": sorted(required_features),
        "target_instrument_class": target_instrument_class,
        "supported_timeframes": sorted(supported_timeframes),
        "required_market_regime": required_market_regime,
        "expected_holding_horizon": expected_holding_horizon,
    }
    return sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def register_research_unit(
    *,
    unit_id: str,
    title: str,
    description: str,
    creator: str,
    hypothesis_type: str,
    expected_behaviour: str,
    required_features: tuple[str, ...],
    target_instrument_class: str,
    supported_timeframes: tuple[str, ...],
    expected_holding_horizon: str,
    required_market_regime: str | None = None,
    family_id: str | None = None,
    at: datetime | None = None,
) -> ResearchUnit:
    """Idempotently register a research unit. `unit_id` is the natural
    key -- registering the same id twice is a no-op read, never a second
    row (insert-only, P-06), mirroring `research.hypotheses.
    register_hypothesis`'s identical convention exactly.

    Refuses an unknown `hypothesis_type` or `target_instrument_class` --
    both closed vocabularies (`discovery.vocabulary`); Version 1's
    instrument scope in particular is an explicit architectural
    constraint (task brief "Instrument Scope (Version 1)"), enforced
    here structurally, not merely documented.
    """
    _require_nonempty(unit_id, field_name="unit_id")
    _require_nonempty(title, field_name="title")
    _require_nonempty(description, field_name="description")
    _require_nonempty(creator, field_name="creator")
    _require_nonempty(expected_behaviour, field_name="expected_behaviour")
    _require_nonempty(expected_holding_horizon, field_name="expected_holding_horizon")
    if hypothesis_type not in ALL_HYPOTHESIS_CATEGORIES:
        raise ResearchUnitError(
            f"hypothesis_type must be one of {sorted(ALL_HYPOTHESIS_CATEGORIES)}, "
            f"got {hypothesis_type!r}"
        )
    if target_instrument_class not in ALL_INSTRUMENT_CLASSES:
        raise ResearchUnitError(
            "target_instrument_class must be one of "
            f"{sorted(ALL_INSTRUMENT_CLASSES)} (Version 1 instrument scope), "
            f"got {target_instrument_class!r}"
        )
    if len(required_features) == 0:
        raise ResearchUnitError("required_features must contain at least one entry")
    if any(not f.strip() for f in required_features):
        raise ResearchUnitError("required_features entries must be non-empty strings")
    if len(supported_timeframes) == 0:
        raise ResearchUnitError("supported_timeframes must contain at least one entry")
    if any(not t.strip() for t in supported_timeframes):
        raise ResearchUnitError(
            "supported_timeframes entries must be non-empty strings"
        )

    existing = _get_research_unit_or_none(unit_id)
    if existing is not None:
        return existing

    effective_at = at if at is not None else datetime.now(UTC)

    register_hypothesis(
        hypothesis_id=unit_id,
        family_id=family_id if family_id is not None else unit_id,
        statement=title,
        mechanism_reasoning=description,
        source="discovery",
        registered_by=creator,
    )

    fingerprint = compute_research_unit_fingerprint(
        hypothesis_type=hypothesis_type,
        required_features=required_features,
        target_instrument_class=target_instrument_class,
        supported_timeframes=supported_timeframes,
        required_market_regime=required_market_regime,
        expected_holding_horizon=expected_holding_horizon,
    )

    with session_scope() as session:
        session.add(
            ResearchUnitRow(
                unit_id=unit_id,
                title=title,
                description=description,
                creator=creator,
                created_at=effective_at,
                hypothesis_type=hypothesis_type,
                expected_behaviour=expected_behaviour,
                required_features=list(required_features),
                target_instrument_class=target_instrument_class,
                supported_timeframes=list(supported_timeframes),
                required_market_regime=required_market_regime,
                expected_holding_horizon=expected_holding_horizon,
                reproducibility_fingerprint=fingerprint,
            )
        )

    record_initial_draft(unit_id=unit_id, at=effective_at)

    result = _get_research_unit_or_none(unit_id)
    if result is None:  # pragma: no cover - defensive, cannot happen
        raise ResearchUnitError(f"failed to register research unit {unit_id!r}")
    return result


def _row_to_research_unit(row: ResearchUnitRow) -> ResearchUnit:
    return ResearchUnit(
        unit_id=row.unit_id,
        title=row.title,
        description=row.description,
        creator=row.creator,
        created_at=row.created_at,
        hypothesis_type=row.hypothesis_type,
        expected_behaviour=row.expected_behaviour,
        required_features=tuple(row.required_features),
        target_instrument_class=row.target_instrument_class,
        supported_timeframes=tuple(row.supported_timeframes),
        required_market_regime=row.required_market_regime,
        expected_holding_horizon=row.expected_holding_horizon,
        promotion_status=get_status(row.unit_id),
        evidence_grade=get_latest_evidence_grade(row.unit_id),
        reproducibility_fingerprint=row.reproducibility_fingerprint,
    )


def _get_research_unit_or_none(unit_id: str) -> ResearchUnit | None:
    with session_scope() as session:
        row = session.get(ResearchUnitRow, unit_id)
        if row is None:
            return None
        return _row_to_research_unit(row)


def get_research_unit(unit_id: str) -> ResearchUnit:
    result = _get_research_unit_or_none(unit_id)
    if result is None:
        raise LookupError(f"no research unit {unit_id!r}")
    return result


def list_research_units(
    *, hypothesis_type: str | None = None, target_instrument_class: str | None = None
) -> tuple[ResearchUnit, ...]:
    """Every registered research unit matching the given filters (both
    optional), oldest first -- "nothing disappears" (the same Audit
    Trail discipline `challenger.champions.list_champions_for_strategy`
    already applies to champion lineage)."""
    with session_scope() as session:
        stmt = select(ResearchUnitRow).order_by(ResearchUnitRow.created_at.asc())
        if hypothesis_type is not None:
            stmt = stmt.where(ResearchUnitRow.hypothesis_type == hypothesis_type)
        if target_instrument_class is not None:
            stmt = stmt.where(
                ResearchUnitRow.target_instrument_class == target_instrument_class
            )
        rows = session.execute(stmt).scalars().all()
        return tuple(_row_to_research_unit(row) for row in rows)


def record_evidence_grade(
    *, unit_id: str, grade: str, at: datetime | None = None
) -> None:
    """Appends an `"evidence_grade_recorded"` event -- called by
    `discovery.evidence.generate_evidence_report`, never directly by
    ordinary callers. `grade` is one of `edge.evidence.EvidenceStatus`'s
    three values, reused (not redefined) for vocabulary consistency
    across the platform's evidence-grading surfaces."""
    effective_at = at if at is not None else datetime.now(UTC)
    with session_scope() as session:
        session.add(
            DiscoveryEventRow(
                subject_id=unit_id,
                correlation_id=None,
                kind="evidence_grade_recorded",
                payload={"grade": grade, "at": effective_at.isoformat()},
                recorded_at=effective_at,
            )
        )


def get_latest_evidence_grade(unit_id: str) -> str | None:
    """The most recent evidence grade recorded for `unit_id`, or `None`
    if no evidence report has ever been generated for it."""
    with session_scope() as session:
        row = session.execute(
            select(DiscoveryEventRow)
            .where(
                DiscoveryEventRow.subject_id == unit_id,
                DiscoveryEventRow.kind == "evidence_grade_recorded",
            )
            .order_by(DiscoveryEventRow.recorded_at.desc(), DiscoveryEventRow.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        return str(row.payload["grade"])
