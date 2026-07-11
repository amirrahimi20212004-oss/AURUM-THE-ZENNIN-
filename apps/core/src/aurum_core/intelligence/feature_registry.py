"""The authoritative feature registry (DOC-18 §5): the versioned
catalogue of every feature that exists. Data, not documentation — every
mandatory §5 field is enforced at registration time. Consumers bind to
`(feature_id, version)` explicitly (DOC-18 §6); "no consumer may
calculate duplicate features" is enforced structurally by this being the
*only* place a feature definition may be created — `intelligence.engine`
and `intelligence.features` never define a feature ad hoc, they only
compute against an already-registered entry.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from aurum_core.common.identifiers import new_id
from aurum_core.intelligence.db import session_scope
from aurum_core.intelligence.models import FeatureDefinition

_VALID_RESEARCH_STATUS_PREFIXES = ("descriptive", "candidate", "validated-for-")
_VALID_EPISTEMIC_TIERS = frozenset({"F", "E", "C", "H"})
_VALID_STATUSES = frozenset({"draft", "active", "deprecated", "retired"})
_VALID_OUTPUT_TYPES = frozenset({"decimal", "int", "str"})


class FeatureRegistrationError(ValueError):
    """A feature registration violated DOC-18 §5's mandatory-field rules
    (fail fast at registration time — a badly-specified feature must
    never reach the compute path, FE-P7/FE-P11)."""


def _validate_registration(
    *, research_status: str, epistemic_tier: str, status: str, output_type: str
) -> None:
    if not research_status.startswith(_VALID_RESEARCH_STATUS_PREFIXES):
        raise FeatureRegistrationError(
            f"research_status must be 'descriptive', 'candidate', or start with "
            f"'validated-for-', got {research_status!r} — FE-P11: no feature is "
            f"assumed predictive by default"
        )
    if epistemic_tier not in _VALID_EPISTEMIC_TIERS:
        raise FeatureRegistrationError(
            f"epistemic_tier must be one of {sorted(_VALID_EPISTEMIC_TIERS)}, "
            f"got {epistemic_tier!r}"
        )
    if status not in _VALID_STATUSES:
        raise FeatureRegistrationError(
            f"status must be one of {sorted(_VALID_STATUSES)}, got {status!r}"
        )
    if output_type not in _VALID_OUTPUT_TYPES:
        raise FeatureRegistrationError(
            f"output_type must be one of {sorted(_VALID_OUTPUT_TYPES)}, "
            f"got {output_type!r}"
        )


def register_feature(
    *,
    feature_id: str,
    version: str,
    name: str,
    purpose: str,
    description: str,
    inputs: list[str],
    output_type: str,
    units: str,
    parameters: list[str],
    config_owner: str,
    research_status: str = "descriptive",
    epistemic_tier: str,
    status: str = "active",
) -> str:
    """Idempotently register a feature definition (DOC-18 §5/§6).
    `(feature_id, version)` is the natural key: registering the same
    pair twice is a no-op read, never a second row — a semantic change
    is always a *new version* (append-only, docs/04 §8), never an edit
    of this one.
    """
    _validate_registration(
        research_status=research_status,
        epistemic_tier=epistemic_tier,
        status=status,
        output_type=output_type,
    )
    if not description.strip():
        raise FeatureRegistrationError(
            "description must be non-empty — FE-P7 requires a definition precise "
            "enough for independent reimplementation"
        )
    with session_scope() as session:
        existing = session.execute(
            select(FeatureDefinition).where(
                FeatureDefinition.feature_id == feature_id,
                FeatureDefinition.version == version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing.id
        row_id = new_id()
        session.add(
            FeatureDefinition(
                id=row_id,
                feature_id=feature_id,
                version=version,
                name=name,
                purpose=purpose,
                description=description,
                inputs=inputs,
                output_type=output_type,
                units=units,
                parameters=parameters,
                config_owner=config_owner,
                research_status=research_status,
                epistemic_tier=epistemic_tier,
                status=status,
                created_at=datetime.now(UTC),
            )
        )
        session.flush()
        return row_id


def get_feature_definition(*, feature_id: str, version: str) -> dict[str, Any]:
    with session_scope() as session:
        row = session.execute(
            select(FeatureDefinition).where(
                FeatureDefinition.feature_id == feature_id,
                FeatureDefinition.version == version,
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no feature_definition for feature_id={feature_id!r}, "
                f"version={version!r}"
            )
        return _row_to_dict(row)


def list_feature_definitions() -> list[dict[str, Any]]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(FeatureDefinition).order_by(FeatureDefinition.feature_id)
            )
            .scalars()
            .all()
        )
        return [_row_to_dict(row) for row in rows]


def _row_to_dict(row: FeatureDefinition) -> dict[str, Any]:
    return {
        "feature_id": row.feature_id,
        "version": row.version,
        "name": row.name,
        "purpose": row.purpose,
        "description": row.description,
        "inputs": list(row.inputs),
        "output_type": row.output_type,
        "units": row.units,
        "parameters": list(row.parameters),
        "config_owner": row.config_owner,
        "research_status": row.research_status,
        "epistemic_tier": row.epistemic_tier,
        "status": row.status,
        "created_at": row.created_at,
    }
