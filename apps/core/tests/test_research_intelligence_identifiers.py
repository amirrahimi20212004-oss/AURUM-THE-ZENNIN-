"""Deterministic identifier derivation (`docs/76` §3, ADR-0060) --
reused from `edge_intelligence.identifiers`, not reimplemented."""

import pytest

from aurum_core.research_intelligence.identifiers import (
    derive_anomaly_signal_id,
    derive_concept_id,
    derive_document_id,
    derive_feature_signal_id,
    derive_opportunity_id,
    derive_pattern_signal_id,
    derive_publication_id,
    derive_regime_signal_id,
    derive_relationship_signal_id,
)

_PATTERN_ARGS = {
    "pattern_kind": "momentum_cluster",
    "category": "momentum",
    "instrument": "EURUSD",
    "window_start": "2026-01-01T00:00:00+00:00",
    "window_end": "2026-01-01T00:03:00+00:00",
}

_RELATIONSHIP_ARGS = {
    "relationship_kind": "correlation",
    "instrument_a": "EURUSD",
    "instrument_b": "GBPUSD",
    "window_start": "2026-01-01T00:00:00+00:00",
    "window_end": "2026-01-01T01:00:00+00:00",
}

_REGIME_ARGS = {
    "instrument": "EURUSD",
    "regime_classification": "trending",
    "window_start": "2026-01-01T00:00:00+00:00",
    "window_end": "2026-01-01T01:00:00+00:00",
}

_ANOMALY_ARGS = {
    "subject": "EURUSD",
    "series_kind": "volume",
    "observed_at": "2026-01-01T00:00:00+00:00",
    "severity": "extreme",
}

_FEATURE_ARGS = {
    "feature_id": "FM-MOM-001",
    "version": "1",
    "instrument": "EURUSD",
    "evaluation_time": "2026-01-01T00:00:00+00:00",
}

_DOCUMENT_ARGS = {
    "source": "arxiv",
    "title": "Gamma Exposure Effects",
    "published_at": "2026-01-01T00:00:00+00:00",
}


def test_derive_pattern_signal_id_is_deterministic() -> None:
    assert derive_pattern_signal_id(**_PATTERN_ARGS) == derive_pattern_signal_id(
        **_PATTERN_ARGS
    )


def test_derive_pattern_signal_id_has_expected_prefix() -> None:
    assert derive_pattern_signal_id(**_PATTERN_ARGS).startswith("rip-")


@pytest.mark.parametrize("field", list(_PATTERN_ARGS))
def test_derive_pattern_signal_id_changes_with_every_component(field: str) -> None:
    baseline = derive_pattern_signal_id(**_PATTERN_ARGS)
    changed = {**_PATTERN_ARGS, field: _PATTERN_ARGS[field] + "-x"}
    assert derive_pattern_signal_id(**changed) != baseline


def test_derive_relationship_signal_id_is_deterministic() -> None:
    assert derive_relationship_signal_id(
        **_RELATIONSHIP_ARGS
    ) == derive_relationship_signal_id(**_RELATIONSHIP_ARGS)


def test_derive_relationship_signal_id_has_expected_prefix() -> None:
    assert derive_relationship_signal_id(**_RELATIONSHIP_ARGS).startswith("rir-")


@pytest.mark.parametrize("field", list(_RELATIONSHIP_ARGS))
def test_derive_relationship_signal_id_changes_with_every_component(field: str) -> None:
    baseline = derive_relationship_signal_id(**_RELATIONSHIP_ARGS)
    changed = {**_RELATIONSHIP_ARGS, field: _RELATIONSHIP_ARGS[field] + "-x"}
    assert derive_relationship_signal_id(**changed) != baseline


def test_derive_regime_signal_id_is_deterministic() -> None:
    assert derive_regime_signal_id(**_REGIME_ARGS) == derive_regime_signal_id(
        **_REGIME_ARGS
    )


def test_derive_regime_signal_id_has_expected_prefix() -> None:
    assert derive_regime_signal_id(**_REGIME_ARGS).startswith("rig-")


@pytest.mark.parametrize("field", list(_REGIME_ARGS))
def test_derive_regime_signal_id_changes_with_every_component(field: str) -> None:
    baseline = derive_regime_signal_id(**_REGIME_ARGS)
    changed = {**_REGIME_ARGS, field: _REGIME_ARGS[field] + "-x"}
    assert derive_regime_signal_id(**changed) != baseline


def test_derive_anomaly_signal_id_is_deterministic() -> None:
    assert derive_anomaly_signal_id(**_ANOMALY_ARGS) == derive_anomaly_signal_id(
        **_ANOMALY_ARGS
    )


def test_derive_anomaly_signal_id_has_expected_prefix() -> None:
    assert derive_anomaly_signal_id(**_ANOMALY_ARGS).startswith("ria-")


@pytest.mark.parametrize("field", list(_ANOMALY_ARGS))
def test_derive_anomaly_signal_id_changes_with_every_component(field: str) -> None:
    baseline = derive_anomaly_signal_id(**_ANOMALY_ARGS)
    changed = {**_ANOMALY_ARGS, field: _ANOMALY_ARGS[field] + "-x"}
    assert derive_anomaly_signal_id(**changed) != baseline


def test_derive_feature_signal_id_is_deterministic() -> None:
    assert derive_feature_signal_id(**_FEATURE_ARGS) == derive_feature_signal_id(
        **_FEATURE_ARGS
    )


def test_derive_feature_signal_id_has_expected_prefix() -> None:
    assert derive_feature_signal_id(**_FEATURE_ARGS).startswith("rif-")


@pytest.mark.parametrize("field", list(_FEATURE_ARGS))
def test_derive_feature_signal_id_changes_with_every_component(field: str) -> None:
    baseline = derive_feature_signal_id(**_FEATURE_ARGS)
    changed = {**_FEATURE_ARGS, field: _FEATURE_ARGS[field] + "-x"}
    assert derive_feature_signal_id(**changed) != baseline


def test_derive_document_id_is_deterministic() -> None:
    assert derive_document_id(**_DOCUMENT_ARGS) == derive_document_id(**_DOCUMENT_ARGS)


def test_derive_document_id_has_expected_prefix() -> None:
    assert derive_document_id(**_DOCUMENT_ARGS).startswith("rid-")


@pytest.mark.parametrize("field", list(_DOCUMENT_ARGS))
def test_derive_document_id_changes_with_every_component(field: str) -> None:
    baseline = derive_document_id(**_DOCUMENT_ARGS)
    changed = {**_DOCUMENT_ARGS, field: _DOCUMENT_ARGS[field] + "-x"}
    assert derive_document_id(**changed) != baseline


def test_derive_concept_id_is_deterministic() -> None:
    args = {"document_id": "rid-1", "label": "gamma exposure"}
    assert derive_concept_id(**args) == derive_concept_id(**args)


def test_derive_concept_id_has_expected_prefix() -> None:
    assert derive_concept_id(document_id="rid-1", label="gamma exposure").startswith(
        "ric-"
    )


@pytest.mark.parametrize("field", ["document_id", "label"])
def test_derive_concept_id_changes_with_every_component(field: str) -> None:
    args = {"document_id": "rid-1", "label": "gamma exposure"}
    baseline = derive_concept_id(**args)
    changed = {**args, field: args[field] + "-x"}
    assert derive_concept_id(**changed) != baseline


def test_derive_opportunity_id_is_deterministic() -> None:
    args = {"source_kind": "pattern", "source_signal_id": "rip-1", "title": "A pattern"}
    assert derive_opportunity_id(**args) == derive_opportunity_id(**args)


def test_derive_opportunity_id_has_expected_prefix() -> None:
    assert derive_opportunity_id(
        source_kind="pattern", source_signal_id="rip-1", title="A pattern"
    ).startswith("rop-")


@pytest.mark.parametrize("field", ["source_kind", "source_signal_id", "title"])
def test_derive_opportunity_id_changes_with_every_component(field: str) -> None:
    args = {"source_kind": "pattern", "source_signal_id": "rip-1", "title": "A pattern"}
    baseline = derive_opportunity_id(**args)
    changed = {**args, field: args[field] + "-x"}
    assert derive_opportunity_id(**changed) != baseline


def test_derive_publication_id_is_deterministic() -> None:
    args = {"opportunity_id": "rop-1", "published_at": "2026-01-01T00:00:00+00:00"}
    assert derive_publication_id(**args) == derive_publication_id(**args)


def test_derive_publication_id_has_expected_prefix() -> None:
    assert derive_publication_id(
        opportunity_id="rop-1", published_at="2026-01-01T00:00:00+00:00"
    ).startswith("rpb-")


@pytest.mark.parametrize("field", ["opportunity_id", "published_at"])
def test_derive_publication_id_changes_with_every_component(field: str) -> None:
    args = {"opportunity_id": "rop-1", "published_at": "2026-01-01T00:00:00+00:00"}
    baseline = derive_publication_id(**args)
    changed = {**args, field: args[field] + "-x"}
    assert derive_publication_id(**changed) != baseline


# --- cross-function distinctness -----------------------------------------------------


def test_different_signal_kinds_never_collide_on_identical_field_values() -> None:
    """A `rip-` id and a `rig-` id built from overlapping field names
    must never collide, since the prefix alone is what distinguishes an
    opaque id's kind at a glance."""
    pattern_id = derive_pattern_signal_id(
        pattern_kind="x",
        category="momentum",
        instrument="EURUSD",
        window_start="2026-01-01T00:00:00+00:00",
        window_end="2026-01-01T00:00:00+00:00",
    )
    regime_id = derive_regime_signal_id(
        instrument="EURUSD",
        regime_classification="x",
        window_start="2026-01-01T00:00:00+00:00",
        window_end="2026-01-01T00:00:00+00:00",
    )
    assert pattern_id != regime_id
    assert pattern_id[:4] != regime_id[:4]
