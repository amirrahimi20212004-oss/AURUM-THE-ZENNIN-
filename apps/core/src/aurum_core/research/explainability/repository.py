"""The assembled `Explanation`/`ExplanationSection`/`ExplanationEvidence`/
`ExplanationHistory` read models (`docs/65` §4/§7). `Explanation` mirrors
`edge_lifecycle.Edge`'s own "immutable row + fields resolved fresh from
the event log" assembly, using the same monotonic-status-index technique
(ADR-0049 Context). `ExplanationSection`/`ExplanationEvidence` are plain
immutable rows -- neither has a lifecycle diagram of its own.
`ExplanationHistory` is the public, assembled form of the same
append-only log `events.py` writes to.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.research.db import session_scope
from aurum_core.research.explainability.events import list_events_for_explanation
from aurum_core.research.explainability.lifecycle import (
    ALL_EXPLANATION_SECTION_TYPES,
    ALL_EXPLANATION_TARGET_TYPES,
    ExplanationStatus,
    ExplanationTargetType,
)
from aurum_core.research.explainability.models import (
    ExplanationEvidenceRow,
    ExplanationRow,
    ExplanationSectionRow,
)


class DuplicateExplanationError(ValueError):
    """Raised when `insert_explanation` is asked to create an
    `explanation_id` that already exists -- a fact, never silently
    overwritten (docs/02 P-06)."""


class DuplicateExplanationSectionError(ValueError):
    """Raised when `insert_explanation_section` is asked to create an
    `explanation_section_id` that already exists."""


class DuplicateExplanationEvidenceError(ValueError):
    """Raised when `insert_explanation_evidence` is asked to create an
    `explanation_evidence_id` that already exists."""


_STATUS_BY_INDEX: dict[int, ExplanationStatus] = {
    0: "generated",
    1: "published",
    2: "superseded",
    3: "archived",
}

_EVENT_KIND_TO_INDEX: dict[str, int] = {
    "ExplanationPublished": 1,
    "ExplanationSuperseded": 2,
    "ExplanationArchived": 3,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class Explanation:
    explanation_id: str
    target_type: str
    target_id: str
    version: int
    target_status_at_generation: str
    status: ExplanationStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationSection:
    explanation_section_id: str
    explanation_id: str
    section_type: str
    content: dict[str, str]
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationEvidence:
    explanation_evidence_id: str
    explanation_id: str
    analysis_type: str
    analysis_reference: str
    contribution_score: Decimal
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationHistory:
    explanation_id: str
    kind: str
    payload: dict[str, Any]
    recorded_at: datetime


# --- Explanation -------------------------------------------------


def insert_explanation(
    *,
    explanation_id: str,
    target_type: str,
    target_id: str,
    version: int,
    target_status_at_generation: str,
    created_at: datetime,
) -> None:
    if not explanation_id.strip():
        raise ValueError("explanation_id must be a non-empty string")
    if target_type not in ALL_EXPLANATION_TARGET_TYPES:
        raise ValueError(
            f"target_type must be one of {sorted(ALL_EXPLANATION_TARGET_TYPES)}, "
            f"got {target_type!r}"
        )
    if not target_id.strip():
        raise ValueError("target_id must be a non-empty string")
    if version < 1:
        raise ValueError(f"version must be at least 1, got {version}")
    if not target_status_at_generation.strip():
        raise ValueError("target_status_at_generation must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ExplanationRow, explanation_id) is not None:
            raise DuplicateExplanationError(
                f"explanation_id {explanation_id!r} already exists"
            )
        session.add(
            ExplanationRow(
                explanation_id=explanation_id,
                target_type=target_type,
                target_id=target_id,
                version=version,
                target_status_at_generation=target_status_at_generation,
                created_at=created_at,
            )
        )


def get_explanation_row(explanation_id: str) -> ExplanationRow | None:
    with session_scope() as session:
        return session.get(ExplanationRow, explanation_id)


def assemble_explanation(explanation_id: str) -> Explanation:
    row = get_explanation_row(explanation_id)
    if row is None:
        raise LookupError(f"no explanation {explanation_id!r}")
    events = list_events_for_explanation(explanation_id)

    status_index = 0
    for event in events:
        index = _EVENT_KIND_TO_INDEX.get(event.kind)
        if index is not None:
            status_index = max(status_index, index)
    status: ExplanationStatus = _STATUS_BY_INDEX[status_index]

    return Explanation(
        explanation_id=row.explanation_id,
        target_type=row.target_type,
        target_id=row.target_id,
        version=row.version,
        target_status_at_generation=row.target_status_at_generation,
        status=status,
        created_at=row.created_at,
    )


def _list_all_explanation_ids() -> tuple[str, ...]:
    with session_scope() as session:
        rows = (
            session.execute(select(ExplanationRow).order_by(ExplanationRow.created_at))
            .scalars()
            .all()
        )
        return tuple(row.explanation_id for row in rows)


def list_all_explanations() -> tuple[Explanation, ...]:
    """Every generated explanation, oldest first -- the shared base
    every other status/monitoring query filters or sorts from."""
    return tuple(assemble_explanation(eid) for eid in _list_all_explanation_ids())


def list_explanations_by_status(status: ExplanationStatus) -> tuple[Explanation, ...]:
    return tuple(e for e in list_all_explanations() if e.status == status)


def list_archived_explanations() -> tuple[Explanation, ...]:
    """`docs/65` §7: "Retrieve Archived Explanations"."""
    return list_explanations_by_status("archived")


def list_explanations_by_target(
    target_type: ExplanationTargetType, target_id: str
) -> tuple[Explanation, ...]:
    """`docs/65` §7: the generic form behind "Retrieve Explanations by
    Edge/Opportunity/Task" -- every version ever generated for one
    target, oldest first."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ExplanationRow)
                .where(
                    ExplanationRow.target_type == target_type,
                    ExplanationRow.target_id == target_id,
                )
                .order_by(ExplanationRow.version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.explanation_id for row in rows)
    return tuple(assemble_explanation(eid) for eid in ids)


def list_explanations_by_edge(edge_id: str) -> tuple[Explanation, ...]:
    return list_explanations_by_target("edge", edge_id)


def list_explanations_by_opportunity(opportunity_id: str) -> tuple[Explanation, ...]:
    return list_explanations_by_target("opportunity", opportunity_id)


def list_explanations_by_task(research_task_id: str) -> tuple[Explanation, ...]:
    return list_explanations_by_target("research_task", research_task_id)


def get_latest_explanation_for_target(
    target_type: ExplanationTargetType, target_id: str
) -> Explanation | None:
    """`docs/65` §7: "Retrieve Latest Explanation" -- the highest
    `version` ever generated for this target, regardless of status."""
    versions = list_explanations_by_target(target_type, target_id)
    if not versions:
        return None
    return max(versions, key=lambda e: e.version)


def get_explanation_by_version(
    target_type: ExplanationTargetType, target_id: str, version: int
) -> Explanation | None:
    """`docs/65` §7: "Retrieve Explanations by Version"."""
    for explanation in list_explanations_by_target(target_type, target_id):
        if explanation.version == version:
            return explanation
    return None


def get_current_explanation_for_target(
    target_type: ExplanationTargetType,
    target_id: str,
    *,
    exclude_explanation_id: str | None = None,
) -> Explanation | None:
    """The single non-superseded/non-archived explanation most recently
    generated for `(target_type, target_id)`, if any -- used by
    `generate_explanation` to find whichever explanation a new
    generation should supersede. Supersession key is `(target_type,
    target_id)` -- the coarsest key this arc has used (ADR-0049
    Context)."""
    current = [
        e
        for e in list_explanations_by_target(target_type, target_id)
        if e.status in ("generated", "published")
        and e.explanation_id != exclude_explanation_id
    ]
    if not current:
        return None
    return max(current, key=lambda e: e.version)


def list_explanation_history(explanation_id: str) -> tuple[ExplanationHistory, ...]:
    """`docs/65` §7: "Retrieve Explanation History" -- the same
    append-only log `assemble_explanation` derives status from, exposed
    publicly."""
    events = list_events_for_explanation(explanation_id)
    return tuple(
        ExplanationHistory(
            explanation_id=event.explanation_id,
            kind=event.kind,
            payload=event.payload,
            recorded_at=event.recorded_at,
        )
        for event in events
    )


# --- ExplanationSection -------------------------------------------------


def insert_explanation_section(
    *,
    explanation_section_id: str,
    explanation_id: str,
    section_type: str,
    content: dict[str, str],
    created_at: datetime,
) -> None:
    if not explanation_section_id.strip():
        raise ValueError("explanation_section_id must be a non-empty string")
    if section_type not in ALL_EXPLANATION_SECTION_TYPES:
        raise ValueError(
            f"section_type must be one of {sorted(ALL_EXPLANATION_SECTION_TYPES)}, "
            f"got {section_type!r}"
        )
    if not content:
        raise ValueError("content must be non-empty")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ExplanationSectionRow, explanation_section_id) is not None:
            raise DuplicateExplanationSectionError(
                f"explanation_section_id {explanation_section_id!r} already exists"
            )
        session.add(
            ExplanationSectionRow(
                explanation_section_id=explanation_section_id,
                explanation_id=explanation_id,
                section_type=section_type,
                content=dict(content),
                created_at=created_at,
            )
        )


def get_explanation_section_row(
    explanation_section_id: str,
) -> ExplanationSectionRow | None:
    with session_scope() as session:
        return session.get(ExplanationSectionRow, explanation_section_id)


def assemble_explanation_section(explanation_section_id: str) -> ExplanationSection:
    row = get_explanation_section_row(explanation_section_id)
    if row is None:
        raise LookupError(f"no explanation section {explanation_section_id!r}")
    return ExplanationSection(
        explanation_section_id=row.explanation_section_id,
        explanation_id=row.explanation_id,
        section_type=row.section_type,
        content=dict(row.content),
        created_at=row.created_at,
    )


def list_sections_for_explanation(
    explanation_id: str,
) -> tuple[ExplanationSection, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ExplanationSectionRow)
                .where(ExplanationSectionRow.explanation_id == explanation_id)
                .order_by(ExplanationSectionRow.explanation_section_id)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.explanation_section_id for row in rows)
    return tuple(assemble_explanation_section(sid) for sid in ids)


# --- ExplanationEvidence -------------------------------------------------


def insert_explanation_evidence(
    *,
    explanation_evidence_id: str,
    explanation_id: str,
    analysis_type: str,
    analysis_reference: str,
    contribution_score: Decimal,
    created_at: datetime,
) -> None:
    if not explanation_evidence_id.strip():
        raise ValueError("explanation_evidence_id must be a non-empty string")
    if not analysis_type.strip():
        raise ValueError("analysis_type must be a non-empty string")
    if not analysis_reference.strip():
        raise ValueError("analysis_reference must be a non-empty string")
    if not (Decimal(0) <= contribution_score <= Decimal(1)):
        raise ValueError(
            f"contribution_score must be in [0, 1], got {contribution_score}"
        )
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ExplanationEvidenceRow, explanation_evidence_id) is not None:
            raise DuplicateExplanationEvidenceError(
                f"explanation_evidence_id {explanation_evidence_id!r} already exists"
            )
        session.add(
            ExplanationEvidenceRow(
                explanation_evidence_id=explanation_evidence_id,
                explanation_id=explanation_id,
                analysis_type=analysis_type,
                analysis_reference=analysis_reference,
                contribution_score=contribution_score,
                created_at=created_at,
            )
        )


def get_explanation_evidence_row(
    explanation_evidence_id: str,
) -> ExplanationEvidenceRow | None:
    with session_scope() as session:
        return session.get(ExplanationEvidenceRow, explanation_evidence_id)


def assemble_explanation_evidence(explanation_evidence_id: str) -> ExplanationEvidence:
    row = get_explanation_evidence_row(explanation_evidence_id)
    if row is None:
        raise LookupError(f"no explanation evidence {explanation_evidence_id!r}")
    return ExplanationEvidence(
        explanation_evidence_id=row.explanation_evidence_id,
        explanation_id=row.explanation_id,
        analysis_type=row.analysis_type,
        analysis_reference=row.analysis_reference,
        contribution_score=row.contribution_score,
        created_at=row.created_at,
    )


def list_evidence_for_explanation(
    explanation_id: str,
) -> tuple[ExplanationEvidence, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ExplanationEvidenceRow)
                .where(ExplanationEvidenceRow.explanation_id == explanation_id)
                .order_by(ExplanationEvidenceRow.explanation_evidence_id)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.explanation_evidence_id for row in rows)
    return tuple(assemble_explanation_evidence(eid) for eid in ids)


__all__ = [
    "DuplicateExplanationError",
    "DuplicateExplanationEvidenceError",
    "DuplicateExplanationSectionError",
    "Explanation",
    "ExplanationEvidence",
    "ExplanationHistory",
    "ExplanationSection",
    "assemble_explanation",
    "assemble_explanation_evidence",
    "assemble_explanation_section",
    "get_current_explanation_for_target",
    "get_explanation_by_version",
    "get_explanation_evidence_row",
    "get_explanation_row",
    "get_explanation_section_row",
    "get_latest_explanation_for_target",
    "insert_explanation",
    "insert_explanation_evidence",
    "insert_explanation_section",
    "list_all_explanations",
    "list_archived_explanations",
    "list_evidence_for_explanation",
    "list_explanation_history",
    "list_explanations_by_edge",
    "list_explanations_by_opportunity",
    "list_explanations_by_status",
    "list_explanations_by_target",
    "list_explanations_by_task",
    "list_sections_for_explanation",
]
