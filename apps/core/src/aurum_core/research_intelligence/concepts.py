"""Concept extraction (`docs/76` §6, ADR-0060) -- normalising a
document's own declared concepts, never inferring new ones from prose.

**No NLP, no AI.** "Extract concepts" is read literally: a document's
`raw_concepts` are exactly what its provider already tagged it with (a
paper's own keywords, a provider's own labels). This module's entire
job is to normalise (case-fold, strip, dedupe) and validate them, and to
carry provenance back to the document they came from -- the same
"observed, not inferred" discipline `hypothesis_generation.patterns`
enforces for causal language, applied here to claims about meaning.
"""

from dataclasses import dataclass

from aurum_core.research_intelligence.identifiers import (
    derive_concept_id,
    derive_document_id,
)
from aurum_core.research_intelligence.market_inputs import ExternalResearchDocument


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class ExtractedConcept:
    """One normalised concept tag, traceable to exactly one document.
    `order=True` sorts by `(label, document_id)`."""

    concept_id: str
    label: str
    document_id: str
    source: str


def normalise_concept_label(raw: str) -> str:
    """`docs/76` §6. Case-folded and whitespace-collapsed, so
    `"Gamma Exposure"` and `"gamma  exposure"` are recognised as the same
    concept."""
    return " ".join(raw.strip().lower().split())


def extract_concepts(
    document: ExternalResearchDocument,
) -> tuple[ExtractedConcept, ...]:
    """`docs/76` §6. One `ExtractedConcept` per distinct normalised
    label in `document.raw_concepts`, sorted -- an empty label after
    normalisation is dropped, never surfaced as a blank concept."""
    labels = sorted(
        {
            normalise_concept_label(raw)
            for raw in document.raw_concepts
            if normalise_concept_label(raw)
        }
    )
    document_id = derive_document_id(
        source=document.source,
        title=document.title,
        published_at=document.published_at.isoformat(),
    )
    return tuple(
        ExtractedConcept(
            concept_id=derive_concept_id(document_id=document_id, label=label),
            label=label,
            document_id=document_id,
            source=document.source,
        )
        for label in labels
    )


def concepts_for_label(
    concepts: tuple[ExtractedConcept, ...], *, label: str
) -> tuple[ExtractedConcept, ...]:
    """`docs/76` §6. Every extracted concept sharing one normalised
    label, across every document -- the raw material for detecting a
    concept recurring across independent sources."""
    return tuple(c for c in concepts if c.label == label)
