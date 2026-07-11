"""registry — immutable strategy/config/risk-profile/feature versions,
snapshot manifests, promotion states, and the unified parameter registry
(ADR-0012); insert-only (docs/02 P-06). See README.md.

Public interface (import from here, not `aurum_core.registry.models`/
`db`/`repository` directly):
"""

from aurum_core.registry.repository import (
    PHASE1_EMPTY_CONFIGURATION_VERSION,
    ensure_dataset_snapshot_manifest,
    ensure_parameter,
    ensure_phase1_empty_configuration_version,
    ensure_transformation_version,
    get_configuration_version_payload,
    get_dataset_snapshot_manifest,
    get_parameter,
    get_parameter_value,
    get_transformation_version,
    register_parameter_version,
)

__all__ = [
    "PHASE1_EMPTY_CONFIGURATION_VERSION",
    "ensure_dataset_snapshot_manifest",
    "ensure_parameter",
    "ensure_phase1_empty_configuration_version",
    "ensure_transformation_version",
    "get_configuration_version_payload",
    "get_dataset_snapshot_manifest",
    "get_parameter",
    "get_parameter_value",
    "get_transformation_version",
    "register_parameter_version",
]
