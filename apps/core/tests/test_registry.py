"""Proves registry's insert-only seeding is real and idempotent
(docs/02 P-06). Requires a real Postgres with migrations applied."""

import pytest

from aurum_core.registry import (
    PHASE1_EMPTY_CONFIGURATION_VERSION,
    ensure_dataset_snapshot_manifest,
    ensure_phase1_empty_configuration_version,
    get_configuration_version_payload,
)


def test_ensure_phase1_empty_configuration_version_is_idempotent() -> None:
    first = ensure_phase1_empty_configuration_version()
    second = ensure_phase1_empty_configuration_version()
    assert first == second == PHASE1_EMPTY_CONFIGURATION_VERSION


def test_phase1_configuration_has_zero_enabled_strategies() -> None:
    version = ensure_phase1_empty_configuration_version()
    payload = get_configuration_version_payload(version)
    assert payload["enabled_strategies"] == []


def test_dataset_snapshot_manifest_seeding_is_idempotent_by_content_hash() -> None:
    first = ensure_dataset_snapshot_manifest(
        instrument="XAUUSD",
        content_hash="test-content-hash-abc123",
        row_count=2,
        created_by="test-registry",
    )
    second = ensure_dataset_snapshot_manifest(
        instrument="XAUUSD",
        content_hash="test-content-hash-abc123",
        row_count=2,
        created_by="test-registry",
    )
    assert first == second


def test_get_configuration_version_payload_raises_for_unknown_version() -> None:
    with pytest.raises(LookupError):
        get_configuration_version_payload("no-such-version-ever")
