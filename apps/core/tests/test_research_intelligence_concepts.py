"""Concept extraction (`docs/76` §6, ADR-0060) -- normalising a
document's own declared concepts, never inferring new ones."""

from aurum_core.research_intelligence.concepts import (
    concepts_for_label,
    extract_concepts,
    normalise_concept_label,
)
from aurum_core.research_intelligence.identifiers import derive_document_id
from support.research_intelligence_fixtures import make_document


def test_normalise_lowercases() -> None:
    assert normalise_concept_label("Gamma Exposure") == "gamma exposure"


def test_normalise_collapses_internal_whitespace() -> None:
    assert normalise_concept_label("gamma  exposure") == "gamma exposure"


def test_normalise_strips_leading_and_trailing_whitespace() -> None:
    assert normalise_concept_label("  gamma exposure  ") == "gamma exposure"


def test_normalise_of_empty_string_is_empty() -> None:
    assert normalise_concept_label("") == ""


def test_normalise_of_whitespace_only_is_empty() -> None:
    assert normalise_concept_label("   ") == ""


def test_normalise_is_idempotent() -> None:
    once = normalise_concept_label("Gamma  Exposure")
    assert normalise_concept_label(once) == once


# --- extract_concepts -----------------------------------------------------------------


def test_extract_concepts_one_per_distinct_label() -> None:
    document = make_document(raw_concepts=("Gamma Exposure", "VWAP"))
    concepts = extract_concepts(document)
    assert {c.label for c in concepts} == {"gamma exposure", "vwap"}


def test_extract_concepts_dedupes_case_and_whitespace_variants() -> None:
    document = make_document(raw_concepts=("Gamma Exposure", "gamma  exposure"))
    concepts = extract_concepts(document)
    assert len(concepts) == 1
    assert concepts[0].label == "gamma exposure"


def test_extract_concepts_drops_a_blank_label_after_normalisation() -> None:
    document = make_document(raw_concepts=("Gamma Exposure", "   "))
    concepts = extract_concepts(document)
    assert len(concepts) == 1


def test_extract_concepts_of_no_raw_concepts_is_empty() -> None:
    document = make_document(raw_concepts=())
    assert extract_concepts(document) == ()


def test_extract_concepts_is_sorted() -> None:
    document = make_document(raw_concepts=("VWAP", "Gamma Exposure"))
    concepts = extract_concepts(document)
    assert list(concepts) == sorted(concepts)


def test_extract_concepts_carries_provenance_to_the_document() -> None:
    document = make_document(source="arxiv", title="A Paper", raw_concepts=("VWAP",))
    concepts = extract_concepts(document)
    expected_document_id = derive_document_id(
        source=document.source,
        title=document.title,
        published_at=document.published_at.isoformat(),
    )
    assert concepts[0].document_id == expected_document_id
    assert concepts[0].source == "arxiv"


def test_extract_concepts_is_deterministic() -> None:
    document = make_document()
    assert extract_concepts(document) == extract_concepts(document)


def test_extract_concepts_same_label_different_documents_have_different_concept_ids() -> (
    None
):
    first = extract_concepts(make_document(title="Paper A", raw_concepts=("VWAP",)))
    second = extract_concepts(make_document(title="Paper B", raw_concepts=("VWAP",)))
    assert first[0].label == second[0].label == "vwap"
    assert first[0].concept_id != second[0].concept_id


# --- concepts_for_label ---------------------------------------------------------------


def test_concepts_for_label_filters_by_normalised_label() -> None:
    concepts = extract_concepts(make_document(raw_concepts=("VWAP", "Gamma Exposure")))
    matches = concepts_for_label(concepts, label="vwap")
    assert len(matches) == 1
    assert matches[0].label == "vwap"


def test_concepts_for_label_with_no_matches_is_empty() -> None:
    concepts = extract_concepts(make_document(raw_concepts=("VWAP",)))
    assert concepts_for_label(concepts, label="nonexistent") == ()


def test_concepts_for_label_across_multiple_documents() -> None:
    first = extract_concepts(make_document(title="Paper A", raw_concepts=("VWAP",)))
    second = extract_concepts(make_document(title="Paper B", raw_concepts=("VWAP",)))
    combined = first + second
    matches = concepts_for_label(combined, label="vwap")
    assert len(matches) == 2
    assert {m.document_id for m in matches} == {c.document_id for c in combined}
