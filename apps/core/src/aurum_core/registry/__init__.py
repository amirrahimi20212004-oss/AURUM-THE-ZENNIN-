"""registry — immutable strategy/config/risk-profile/feature versions,
snapshot manifests, promotion states; insert-only (docs/02 P-06). See
README.md.

Milestone 1 scope: `configuration_versions` and
`dataset_snapshot_manifests` only — the only categories with anything
real to version before strategies/risk/features exist.

Public interface (import from here, not `aurum_core.registry.models`/
`db`/`repository` directly):
"""

from aurum_core.registry.repository import (
    PHASE1_EMPTY_CONFIGURATION_VERSION,
    ensure_dataset_snapshot_manifest,
    ensure_phase1_empty_configuration_version,
    ensure_transformation_version,
    get_configuration_version_payload,
    get_transformation_version,
)

__all__ = [
    "PHASE1_EMPTY_CONFIGURATION_VERSION",
    "ensure_dataset_snapshot_manifest",
    "ensure_phase1_empty_configuration_version",
    "ensure_transformation_version",
    "get_configuration_version_payload",
    "get_transformation_version",
]
