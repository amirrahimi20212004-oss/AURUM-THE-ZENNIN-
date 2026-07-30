"""Publishing evidence to the Edge Intelligence Engine (`docs/75` §12,
ADR-0059).

**"Publish" cannot mean writing into `edge_intelligence`.** That module
is schema-less and has no mutator of any kind (ADR-0057) -- there is
nothing to write into. It also must not import this module: Milestone
55 was built first, and adding a dependency on a later milestone would
invert the platform's own one-directional dependency order. Instead,
this module produces an immutable `PublishedValidationEvidence`, keyed
by the **same canonical edge identifier** `edge_intelligence.registry
.build_edge_definition` would independently derive for the same edge --
`edge_intelligence.identifiers.derive_edge_id` is a pure function of
`(edge_type, hypothesis_reference, regime_context)`, so two callers
computing it from the same triple always agree, with neither importing
the other. A regression test proves this equality directly.

`edge_type` is derived from the hypothesis's own expected direction and
holding period -- the closest thing a `CandidateHypothesis` has to "what
kind of edge is this" -- and `regime_context` is the single most
frequently observed regime label in the evidence this validation ran
against (ties broken alphabetically, so the choice is deterministic),
falling back to the same `"unspecified"` sentinel `edge_intelligence
.registry` uses for a hypothesis with no regime evidence at all.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.edge_intelligence.identifiers import derive_edge_id
from aurum_core.hypothesis_generation.hypotheses import CandidateHypothesis
from aurum_core.validation_intelligence.identifiers import derive_publication_id
from aurum_core.validation_intelligence.lifecycle import ValidationStage
from aurum_core.validation_intelligence.reports import ValidationReport

_UNSPECIFIED = "unspecified"
"""Mirrors `edge_intelligence.registry._UNSPECIFIED` exactly -- the
identical sentinel both modules fall back to for a missing regime, so
the canonical id computed here matches the one computed there for the
same edge, even when neither has any regime evidence at all."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PublishedValidationEvidence:
    """`docs/75` §12. The terminal artefact of one validation run --
    the evidence Edge Intelligence would read, keyed by the canonical
    edge identifier it would independently derive for the same edge."""

    publication_id: str
    canonical_edge_id: str
    hypothesis_id: str
    validation_id: str
    report_id: str
    outcome: str
    overall_score: Decimal
    stage: ValidationStage


def derive_edge_type(hypothesis: CandidateHypothesis) -> str:
    """`docs/75` §12. The closest thing a `CandidateHypothesis` carries
    to "what kind of edge is this"."""
    return f"{hypothesis.expected_direction}_{hypothesis.expected_holding_period}"


def dominant_regime(regime_labels: tuple[str, ...]) -> str:
    """`docs/75` §12. The most frequently observed regime label, ties
    broken alphabetically -- deterministic, never a guess. `_UNSPECIFIED`
    when no regime evidence was supplied at all."""
    if not regime_labels:
        return _UNSPECIFIED
    counts: dict[str, int] = {}
    for label in regime_labels:
        counts[label] = counts.get(label, 0) + 1
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    return ranked[0][0]


def publish_validation_evidence(
    *,
    hypothesis: CandidateHypothesis,
    regime_labels: tuple[str, ...],
    report: ValidationReport,
) -> PublishedValidationEvidence:
    """`docs/75` §12. Pure -- no write, no network call, no side effect
    of any kind. The whole "publication" is this one immutable value."""
    canonical_edge_id = derive_edge_id(
        edge_type=derive_edge_type(hypothesis),
        hypothesis_reference=hypothesis.hypothesis_id,
        regime_context=dominant_regime(regime_labels),
    )
    return PublishedValidationEvidence(
        publication_id=derive_publication_id(
            validation_id=report.validation_id, canonical_edge_id=canonical_edge_id
        ),
        canonical_edge_id=canonical_edge_id,
        hypothesis_id=hypothesis.hypothesis_id,
        validation_id=report.validation_id,
        report_id=report.report_id,
        outcome=report.summary.outcome,
        overall_score=report.summary.overall_score,
        stage="published",
    )
