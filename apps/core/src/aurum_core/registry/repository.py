"""Registry's public read/write interface (docs/03 §3: "insert-only for
versions; state transitions logged"). Other modules (`pipeline`) import
from `aurum_core.registry` (this module's re-exports), never
`aurum_core.registry.models`/`db` directly.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from aurum_core.common.identifiers import new_id
from aurum_core.registry.db import session_scope
from aurum_core.registry.models import (
    ConfigurationVersion,
    DatasetSnapshotManifest,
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
    *, instrument: str, content_hash: str, row_count: int, created_by: str
) -> str:
    """Idempotently seed a snapshot manifest for a given fixture dataset,
    keyed by its content hash (docs/04 §6: "two runs referencing the same
    manifest see byte-identical data forever"). A dataset with the same
    content hash always resolves to the same manifest_id — never a new
    row per test run.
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
        )
        session.add(row)
        session.flush()
        return manifest_id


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
