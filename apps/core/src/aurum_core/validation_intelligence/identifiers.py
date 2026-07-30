"""Deterministic identifier derivation (`docs/75` §3, ADR-0059).

**Reused from `edge_intelligence.identifiers`, not reimplemented.**
Milestone 55 already built the SHA-256 content-address primitive this
platform's determinism rules require (no UUID4, no counters, no clock).
Milestone 56 reused it directly rather than writing a second copy; this
module continues that lineage rather than breaking it.
"""

from aurum_core.edge_intelligence.identifiers import derive_identifier


def derive_validation_id(
    *, hypothesis_id: str, in_sample_fingerprint: str, out_of_sample_fingerprint: str
) -> str:
    """`docs/75` §4. One validation run is fully determined by the
    hypothesis and the exact evidence windows it was checked against."""
    return derive_identifier(
        "val", hypothesis_id, in_sample_fingerprint, out_of_sample_fingerprint
    )


def derive_report_id(*, validation_id: str) -> str:
    """`docs/75` §9."""
    return derive_identifier("vrp", validation_id)


def derive_publication_id(*, validation_id: str, canonical_edge_id: str) -> str:
    """`docs/75` §12."""
    return derive_identifier("vpub", validation_id, canonical_edge_id)


def fingerprint_observations(references: tuple[str, ...]) -> str:
    """A stable, order-independent summary of one evidence set --
    sorted before joining, so the same set supplied in a different
    order fingerprints identically."""
    return "|".join(sorted(references))
