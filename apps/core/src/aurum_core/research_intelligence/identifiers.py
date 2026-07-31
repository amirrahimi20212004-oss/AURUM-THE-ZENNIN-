"""Deterministic identifier derivation (`docs/76` §3, ADR-0060).

**The hashing primitive is reused from `edge_intelligence.identifiers`,
not reimplemented** -- the same reuse `hypothesis_generation.identifiers`
and `validation_intelligence.identifiers` already established. This
module adds only the `derive_*_id` wrappers naming what *this* engine
identifies: signals from each of the five discovery engines, external
research documents and the concepts extracted from them, the research
opportunities built from any of the above, and the published artefact.

Every identifier is a function of the content alone, so the same signal
or opportunity discovered from the same inputs in a different process on
a different day carries the same id -- no UUID4, no counter, no clock
read anywhere in this module.
"""

from aurum_core.edge_intelligence.identifiers import derive_identifier


def derive_pattern_signal_id(
    *,
    pattern_kind: str,
    category: str,
    instrument: str,
    window_start: str,
    window_end: str,
) -> str:
    """`docs/76` §7. A pattern signal is identified by what kind of
    structural behaviour it names, which feature category it rests on,
    and the instrument/window it was observed in."""
    return derive_identifier(
        "rip", pattern_kind, category, instrument, window_start, window_end
    )


def derive_relationship_signal_id(
    *,
    relationship_kind: str,
    instrument_a: str,
    instrument_b: str,
    window_start: str,
    window_end: str,
) -> str:
    """`docs/76` §8. Instrument pair is sorted before hashing by the
    caller (`relationship_discovery.py`), so the same pair in either
    order derives the same id."""
    return derive_identifier(
        "rir", relationship_kind, instrument_a, instrument_b, window_start, window_end
    )


def derive_regime_signal_id(
    *, instrument: str, regime_classification: str, window_start: str, window_end: str
) -> str:
    """`docs/76` §9."""
    return derive_identifier(
        "rig", instrument, regime_classification, window_start, window_end
    )


def derive_anomaly_signal_id(
    *, subject: str, series_kind: str, observed_at: str, severity: str
) -> str:
    """`docs/76` §10."""
    return derive_identifier("ria", subject, series_kind, observed_at, severity)


def derive_feature_signal_id(
    *, feature_id: str, version: str, instrument: str, evaluation_time: str
) -> str:
    """`docs/76` §11. Mirrors `feature_mining.engine
    .compute_feature_result_fingerprint`'s own scope (definition plus
    instrument/time), but is a short content-address id, not a full
    reproducibility fingerprint over every bar -- this identifies the
    *signal this module derived*, not the underlying computation."""
    return derive_identifier("rif", feature_id, version, instrument, evaluation_time)


def derive_document_id(*, source: str, title: str, published_at: str) -> str:
    """`docs/76` §6. An external research document is identified by its
    source, title and publication instant -- never by a URL, which this
    module never fetches or dereferences."""
    return derive_identifier("rid", source, title, published_at)


def derive_concept_id(*, document_id: str, label: str) -> str:
    """`docs/76` §6. A concept is identified by the document it was
    extracted from and its normalised label."""
    return derive_identifier("ric", document_id, label)


def derive_opportunity_id(
    *, source_kind: str, source_signal_id: str, title: str
) -> str:
    """`docs/76` §5. A research opportunity is fully determined by which
    engine produced it, which signal it rests on, and its own title."""
    return derive_identifier("rop", source_kind, source_signal_id, title)


def derive_publication_id(*, opportunity_id: str, published_at: str) -> str:
    """`docs/76` §12. One publication is fully determined by the
    opportunity and the instant it was published."""
    return derive_identifier("rpb", opportunity_id, published_at)
