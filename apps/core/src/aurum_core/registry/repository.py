"""Registry's public read/write interface (docs/03 §3: "insert-only for
versions; state transitions logged"). Other modules (`pipeline`) import
from `aurum_core.registry` (this module's re-exports), never
`aurum_core.registry.models`/`db` directly.
"""

from datetime import UTC, datetime
from typing import Any

from aurum_contracts import DecimalValue
from sqlalchemy import select

from aurum_core.common.identifiers import new_id
from aurum_core.registry.db import session_scope
from aurum_core.registry.models import (
    ConfigurationVersion,
    DatasetSnapshotManifest,
    Parameter,
    ParameterVersion,
    TransformationVersion,
)

PHASE1_EMPTY_CONFIGURATION_VERSION = "phase1-empty-config-v1"


def ensure_phase1_empty_configuration_version() -> str:
    """Idempotently seed the one configuration version Milestone 1 needs:
    the empty Phase-1 pipeline config (zero strategies enabled).

    Idempotent-insert, not update-if-exists: if the row is already
    present this is a no-op read; if absent, exactly one row is ever
    inserted for this version string (insert-only, docs/02 P-06).
    """
    with session_scope() as session:
        existing = session.get(ConfigurationVersion, PHASE1_EMPTY_CONFIGURATION_VERSION)
        if existing is not None:
            return existing.version
        row = ConfigurationVersion(
            version=PHASE1_EMPTY_CONFIGURATION_VERSION,
            description="Phase 1 walking-skeleton default: zero strategies enabled.",
            payload={"enabled_strategies": []},
            created_at=datetime.now(UTC),
        )
        session.add(row)
        session.flush()
        return row.version


def ensure_dataset_snapshot_manifest(
    *,
    instrument: str,
    content_hash: str,
    row_count: int,
    created_by: str,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    candle_build_version: str | None = None,
    normalisation_version: str | None = None,
    feature_vector_schema_version: str | None = None,
    holdout_start: datetime | None = None,
) -> str:
    """Idempotently seed a snapshot manifest for a given dataset, keyed by
    its content hash (docs/04 §6: "two runs referencing the same manifest
    see byte-identical data forever"). A dataset with the same content
    hash always resolves to the same manifest_id — never a new row per
    test run. The optional fields (added Milestone 3 for `research`'s
    feature/regime snapshots) are ignored on an idempotent hit — the
    *first* registration of a given content hash is authoritative,
    exactly like every other insert-only registry row.
    """
    with session_scope() as session:
        existing = session.execute(
            select(DatasetSnapshotManifest).where(
                DatasetSnapshotManifest.content_hash == content_hash
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing.manifest_id
        manifest_id = new_id()
        row = DatasetSnapshotManifest(
            manifest_id=manifest_id,
            instrument=instrument,
            content_hash=content_hash,
            row_count=row_count,
            created_at=datetime.now(UTC),
            created_by=created_by,
            start_time=start_time,
            end_time=end_time,
            candle_build_version=candle_build_version,
            normalisation_version=normalisation_version,
            feature_vector_schema_version=feature_vector_schema_version,
            holdout_start=holdout_start,
        )
        session.add(row)
        session.flush()
        return manifest_id


def get_dataset_snapshot_manifest(manifest_id: str) -> dict[str, Any]:
    with session_scope() as session:
        row = session.get(DatasetSnapshotManifest, manifest_id)
        if row is None:
            raise LookupError(f"no dataset_snapshot_manifest {manifest_id!r}")
        return {
            "manifest_id": row.manifest_id,
            "instrument": row.instrument,
            "content_hash": row.content_hash,
            "row_count": row.row_count,
            "created_at": row.created_at,
            "created_by": row.created_by,
            "start_time": row.start_time,
            "end_time": row.end_time,
            "candle_build_version": row.candle_build_version,
            "normalisation_version": row.normalisation_version,
            "feature_vector_schema_version": row.feature_vector_schema_version,
            "holdout_start": row.holdout_start,
        }


def get_configuration_version_payload(version: str) -> dict[str, Any]:
    with session_scope() as session:
        row = session.get(ConfigurationVersion, version)
        if row is None:
            raise LookupError(f"no configuration_version {version!r} in registry")
        return dict(row.payload)


def ensure_transformation_version(
    *, module: str, transformation_name: str, version: str, description: str
) -> str:
    """Idempotently register a transformation version (docs/04 §7).
    Keyed by `(module, transformation_name, version)`: registering the
    same triple twice is a no-op read, never a second row (insert-only,
    docs/02 P-06). Returns the surrogate `id` other tables may reference.
    """
    with session_scope() as session:
        existing = session.execute(
            select(TransformationVersion).where(
                TransformationVersion.module == module,
                TransformationVersion.transformation_name == transformation_name,
                TransformationVersion.version == version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing.id
        row_id = new_id()
        session.add(
            TransformationVersion(
                id=row_id,
                module=module,
                transformation_name=transformation_name,
                version=version,
                description=description,
                created_at=datetime.now(UTC),
            )
        )
        session.flush()
        return row_id


def get_transformation_version(
    *, module: str, transformation_name: str, version: str
) -> dict[str, Any]:
    with session_scope() as session:
        row = session.execute(
            select(TransformationVersion).where(
                TransformationVersion.module == module,
                TransformationVersion.transformation_name == transformation_name,
                TransformationVersion.version == version,
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no transformation_version for module={module!r}, "
                f"transformation_name={transformation_name!r}, version={version!r}"
            )
        return {
            "id": row.id,
            "module": row.module,
            "transformation_name": row.transformation_name,
            "version": row.version,
            "description": row.description,
            "created_at": row.created_at,
        }


def ensure_parameter(
    *,
    parameter_id: str,
    display_alias: str,
    owner_module: str,
    description: str,
    unit: str,
    allowed_min: DecimalValue | None = None,
    allowed_max: DecimalValue | None = None,
) -> str:
    """Idempotently register a parameter's stable catalogue entry
    (ADR-0012). `parameter_id` (e.g. `"FP-0001"`) is never reused, even
    after deprecation — registering the same id twice is a no-op read,
    never a second row or a silent field update (insert-only, docs/02
    P-06); if the existing row's fields differ from what's requested,
    that is a caller bug (reusing an id for a different parameter), not
    something this function silently reconciles.
    """
    with session_scope() as session:
        existing = session.get(Parameter, parameter_id)
        if existing is not None:
            return existing.parameter_id
        session.add(
            Parameter(
                parameter_id=parameter_id,
                display_alias=display_alias,
                owner_module=owner_module,
                description=description,
                unit=unit,
                allowed_min_mantissa=allowed_min.mantissa if allowed_min else None,
                allowed_min_scale=allowed_min.scale if allowed_min else None,
                allowed_max_mantissa=allowed_max.mantissa if allowed_max else None,
                allowed_max_scale=allowed_max.scale if allowed_max else None,
                created_at=datetime.now(UTC),
            )
        )
        session.flush()
        return parameter_id


def get_parameter(parameter_id: str) -> dict[str, Any]:
    with session_scope() as session:
        row = session.get(Parameter, parameter_id)
        if row is None:
            raise LookupError(f"no parameter {parameter_id!r} in registry")
        allowed_min = (
            DecimalValue(mantissa=row.allowed_min_mantissa, scale=row.allowed_min_scale)
            if row.allowed_min_mantissa is not None
            and row.allowed_min_scale is not None
            else None
        )
        allowed_max = (
            DecimalValue(mantissa=row.allowed_max_mantissa, scale=row.allowed_max_scale)
            if row.allowed_max_mantissa is not None
            and row.allowed_max_scale is not None
            else None
        )
        return {
            "parameter_id": row.parameter_id,
            "display_alias": row.display_alias,
            "owner_module": row.owner_module,
            "description": row.description,
            "unit": row.unit,
            "allowed_min": allowed_min,
            "allowed_max": allowed_max,
            "created_at": row.created_at,
        }


def register_parameter_version(
    *, parameter_id: str, version: str, value: DecimalValue, description: str
) -> str:
    """Idempotently register a parameter's versioned value (ADR-0012).
    Keyed by `(parameter_id, version)`: registering the same pair twice
    is a no-op read. Changing a value is always a *new version*, never
    an update (P-06) — `parameter_id` must already be registered via
    `ensure_parameter`.
    """
    with session_scope() as session:
        if session.get(Parameter, parameter_id) is None:
            raise LookupError(
                f"cannot register a version for unknown parameter_id {parameter_id!r} "
                f"— call ensure_parameter first"
            )
        existing = session.execute(
            select(ParameterVersion).where(
                ParameterVersion.parameter_id == parameter_id,
                ParameterVersion.version == version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing.id
        row_id = new_id()
        session.add(
            ParameterVersion(
                id=row_id,
                parameter_id=parameter_id,
                version=version,
                value_mantissa=value.mantissa,
                value_scale=value.scale,
                description=description,
                created_at=datetime.now(UTC),
            )
        )
        session.flush()
        return row_id


def get_parameter_value(*, parameter_id: str, version: str) -> DecimalValue:
    with session_scope() as session:
        row = session.execute(
            select(ParameterVersion).where(
                ParameterVersion.parameter_id == parameter_id,
                ParameterVersion.version == version,
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no parameter_version for parameter_id={parameter_id!r}, "
                f"version={version!r}"
            )
        return DecimalValue(mantissa=row.value_mantissa, scale=row.value_scale)
