"""`Citation`/`Observation`/`Evidence`/`Provenance` (`docs/79` §5,
ADR-0063) -- the mandatory traceability record every `Node`/`Edge`
carries."""

import pickle
from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.knowledge_graph_engine.provenance import (
    Citation,
    Evidence,
    InvalidProvenanceError,
    Observation,
    Provenance,
    build_provenance,
    propagate_provenance,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


# --- Citation --------------------------------------------------------------------------


def test_citation_holds_its_fields() -> None:
    citation = Citation(source_id="doc-1", locator="p3", description="supports X")
    assert citation.source_id == "doc-1"
    assert citation.locator == "p3"
    assert citation.description == "supports X"


@pytest.mark.parametrize("source_id", ["", " ", "\t"])
def test_citation_rejects_blank_source_id(source_id: str) -> None:
    with pytest.raises(InvalidProvenanceError):
        Citation(source_id=source_id, locator="", description="d")


def test_citation_accepts_blank_locator_and_description() -> None:
    """Only `source_id` is validated."""
    citation = Citation(source_id="doc-1", locator="", description="")
    assert citation.locator == ""


def test_citation_equality_by_value() -> None:
    assert Citation(source_id="a", locator="b", description="c") == Citation(
        source_id="a", locator="b", description="c"
    )


def test_citation_is_hashable() -> None:
    citation = Citation(source_id="a", locator="b", description="c")
    assert hash(citation) == hash(citation)


def test_citation_is_frozen() -> None:
    citation = Citation(source_id="a", locator="b", description="c")
    with pytest.raises(AttributeError):
        citation.locator = "z"  # type: ignore[misc]


def test_citation_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Citation("a", "b", "c")  # type: ignore[misc]


def test_citation_ordering() -> None:
    assert Citation(source_id="a", locator="", description="") < Citation(
        source_id="b", locator="", description=""
    )


def test_citation_pickle_round_trip() -> None:
    citation = Citation(source_id="a", locator="b", description="c")
    assert pickle.loads(pickle.dumps(citation)) == citation


# --- Observation -----------------------------------------------------------------------


def test_observation_holds_its_fields() -> None:
    observation = Observation(
        description="temp reading", source_id="sensor-1", observed_at=NOW
    )
    assert observation.description == "temp reading"
    assert observation.source_id == "sensor-1"
    assert observation.observed_at == NOW


@pytest.mark.parametrize("description", ["", " "])
def test_observation_rejects_blank_description(description: str) -> None:
    with pytest.raises(InvalidProvenanceError):
        Observation(description=description, source_id="s", observed_at=NOW)


@pytest.mark.parametrize("source_id", ["", " "])
def test_observation_rejects_blank_source_id(source_id: str) -> None:
    with pytest.raises(InvalidProvenanceError):
        Observation(description="d", source_id=source_id, observed_at=NOW)


def test_observation_equality_by_value() -> None:
    assert Observation(description="d", source_id="s", observed_at=NOW) == Observation(
        description="d", source_id="s", observed_at=NOW
    )


def test_observation_inequality_by_timestamp() -> None:
    later = NOW + timedelta(seconds=1)
    assert Observation(description="d", source_id="s", observed_at=NOW) != Observation(
        description="d", source_id="s", observed_at=later
    )


def test_observation_is_hashable() -> None:
    observation = Observation(description="d", source_id="s", observed_at=NOW)
    assert hash(observation) == hash(observation)


def test_observation_is_frozen() -> None:
    observation = Observation(description="d", source_id="s", observed_at=NOW)
    with pytest.raises(AttributeError):
        observation.description = "x"  # type: ignore[misc]


def test_observation_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Observation("d", "s", NOW)  # type: ignore[misc]


def test_observation_ordering() -> None:
    earlier = Observation(description="d", source_id="s", observed_at=NOW)
    later = Observation(
        description="d", source_id="s", observed_at=NOW + timedelta(days=1)
    )
    assert earlier < later


def test_observation_pickle_round_trip() -> None:
    observation = Observation(description="d", source_id="s", observed_at=NOW)
    assert pickle.loads(pickle.dumps(observation)) == observation


# --- Evidence --------------------------------------------------------------------------


def test_evidence_holds_citations_and_observations() -> None:
    citation = Citation(source_id="a", locator="", description="")
    observation = Observation(description="d", source_id="s", observed_at=NOW)
    evidence = Evidence(
        description="support", citations=(citation,), observations=(observation,)
    )
    assert evidence.citations == (citation,)
    assert evidence.observations == (observation,)


def test_evidence_allows_empty_citations_and_observations() -> None:
    evidence = Evidence(description="thin", citations=(), observations=())
    assert evidence.citations == ()
    assert evidence.observations == ()


@pytest.mark.parametrize("description", ["", " "])
def test_evidence_rejects_blank_description(description: str) -> None:
    with pytest.raises(InvalidProvenanceError):
        Evidence(description=description, citations=(), observations=())


def test_evidence_equality_by_value() -> None:
    assert Evidence(description="d", citations=(), observations=()) == Evidence(
        description="d", citations=(), observations=()
    )


def test_evidence_is_hashable() -> None:
    evidence = Evidence(description="d", citations=(), observations=())
    assert hash(evidence) == hash(evidence)


def test_evidence_is_frozen() -> None:
    evidence = Evidence(description="d", citations=(), observations=())
    with pytest.raises(AttributeError):
        evidence.description = "x"  # type: ignore[misc]


def test_evidence_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Evidence("d", (), ())  # type: ignore[misc]


def test_evidence_pickle_round_trip() -> None:
    evidence = Evidence(description="d", citations=(), observations=())
    assert pickle.loads(pickle.dumps(evidence)) == evidence


def test_evidence_usable_as_dict_key() -> None:
    """`propagate_provenance` de-duplicates evidence via a `dict`
    keyed by `Evidence` -- this must work."""
    evidence = Evidence(description="d", citations=(), observations=())
    assert {evidence: 1}[Evidence(description="d", citations=(), observations=())] == 1


# --- Provenance --------------------------------------------------------------------------


def test_provenance_holds_its_fields() -> None:
    provenance = build_provenance(origin="user_input", created_at=NOW, source_id="src")
    assert provenance.origin == "user_input"
    assert provenance.created_at == NOW
    assert provenance.source_id == "src"
    assert provenance.evidence == ()
    assert provenance.derived_from == ()
    assert provenance.version_ids == ()


@pytest.mark.parametrize("origin", ["", " "])
def test_provenance_rejects_blank_origin(origin: str) -> None:
    with pytest.raises(InvalidProvenanceError):
        build_provenance(origin=origin, created_at=NOW, source_id="src")


@pytest.mark.parametrize("source_id", ["", " "])
def test_provenance_rejects_blank_source_id(source_id: str) -> None:
    with pytest.raises(InvalidProvenanceError):
        build_provenance(origin="o", created_at=NOW, source_id=source_id)


def test_provenance_origin_is_an_open_string() -> None:
    """Never a closed vocabulary."""
    provenance = build_provenance(
        origin="a_totally_novel_origin_kind", created_at=NOW, source_id="src"
    )
    assert provenance.origin == "a_totally_novel_origin_kind"


def test_provenance_accepts_evidence_derived_from_and_version_ids() -> None:
    evidence = Evidence(description="d", citations=(), observations=())
    provenance = build_provenance(
        origin="inference",
        created_at=NOW,
        source_id="src",
        evidence=(evidence,),
        derived_from=("a", "b"),
        version_ids=("v1",),
    )
    assert provenance.evidence == (evidence,)
    assert provenance.derived_from == ("a", "b")
    assert provenance.version_ids == ("v1",)


def test_provenance_equality_by_value() -> None:
    assert build_provenance(
        origin="o", created_at=NOW, source_id="s"
    ) == build_provenance(origin="o", created_at=NOW, source_id="s")


def test_provenance_is_hashable() -> None:
    provenance = build_provenance(origin="o", created_at=NOW, source_id="s")
    assert hash(provenance) == hash(provenance)


def test_provenance_is_frozen() -> None:
    provenance = build_provenance(origin="o", created_at=NOW, source_id="s")
    with pytest.raises(AttributeError):
        provenance.origin = "x"  # type: ignore[misc]


def test_provenance_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Provenance("o", NOW, "s", (), (), ())  # type: ignore[misc]


def test_provenance_pickle_round_trip() -> None:
    provenance = build_provenance(
        origin="o", created_at=NOW, source_id="s", derived_from=("a",)
    )
    assert pickle.loads(pickle.dumps(provenance)) == provenance


# --- propagate_provenance ----------------------------------------------------------------


def test_propagate_provenance_with_no_sources() -> None:
    result = propagate_provenance(
        (), origin="merge", source_id="engine", created_at=NOW
    )
    assert result.origin == "merge"
    assert result.source_id == "engine"
    assert result.created_at == NOW
    assert result.evidence == ()
    assert result.derived_from == ()


def test_propagate_provenance_unions_derived_from() -> None:
    source_a = build_provenance(
        origin="a", created_at=NOW, source_id="a", derived_from=("x",)
    )
    source_b = build_provenance(
        origin="b", created_at=NOW, source_id="b", derived_from=("y",)
    )
    result = propagate_provenance(
        (source_a, source_b), origin="merge", source_id="engine", created_at=NOW
    )
    assert set(result.derived_from) == {"x", "y"}


def test_propagate_provenance_deduplicates_derived_from() -> None:
    source_a = build_provenance(
        origin="a", created_at=NOW, source_id="a", derived_from=("x",)
    )
    source_b = build_provenance(
        origin="b", created_at=NOW, source_id="b", derived_from=("x",)
    )
    result = propagate_provenance(
        (source_a, source_b), origin="merge", source_id="engine", created_at=NOW
    )
    assert result.derived_from == ("x",)


def test_propagate_provenance_preserves_first_occurrence_order() -> None:
    source_a = build_provenance(
        origin="a", created_at=NOW, source_id="a", derived_from=("y", "x")
    )
    source_b = build_provenance(
        origin="b", created_at=NOW, source_id="b", derived_from=("z",)
    )
    result = propagate_provenance(
        (source_a, source_b), origin="merge", source_id="engine", created_at=NOW
    )
    assert result.derived_from == ("y", "x", "z")


def test_propagate_provenance_unions_evidence() -> None:
    evidence_a = Evidence(description="a", citations=(), observations=())
    evidence_b = Evidence(description="b", citations=(), observations=())
    source_a = build_provenance(
        origin="a", created_at=NOW, source_id="a", evidence=(evidence_a,)
    )
    source_b = build_provenance(
        origin="b", created_at=NOW, source_id="b", evidence=(evidence_b,)
    )
    result = propagate_provenance(
        (source_a, source_b), origin="merge", source_id="engine", created_at=NOW
    )
    assert set(result.evidence) == {evidence_a, evidence_b}


def test_propagate_provenance_deduplicates_evidence() -> None:
    evidence = Evidence(description="shared", citations=(), observations=())
    source_a = build_provenance(
        origin="a", created_at=NOW, source_id="a", evidence=(evidence,)
    )
    source_b = build_provenance(
        origin="b", created_at=NOW, source_id="b", evidence=(evidence,)
    )
    result = propagate_provenance(
        (source_a, source_b), origin="merge", source_id="engine", created_at=NOW
    )
    assert result.evidence == (evidence,)


def test_propagate_provenance_never_fabricates_evidence() -> None:
    """The result's evidence is always a subset of the union of the
    sources' own evidence -- nothing invented."""
    evidence_a = Evidence(description="a", citations=(), observations=())
    source_a = build_provenance(
        origin="a", created_at=NOW, source_id="a", evidence=(evidence_a,)
    )
    result = propagate_provenance(
        (source_a,), origin="merge", source_id="engine", created_at=NOW
    )
    assert set(result.evidence) <= {evidence_a}


def test_propagate_provenance_result_version_ids_always_empty() -> None:
    """A newly-derived thing has no version history of its own yet."""
    source = build_provenance(
        origin="a", created_at=NOW, source_id="a", version_ids=("v1", "v2")
    )
    result = propagate_provenance(
        (source,), origin="merge", source_id="engine", created_at=NOW
    )
    assert result.version_ids == ()


def test_propagate_provenance_is_deterministic() -> None:
    source_a = build_provenance(
        origin="a", created_at=NOW, source_id="a", derived_from=("x",)
    )
    source_b = build_provenance(
        origin="b", created_at=NOW, source_id="b", derived_from=("y",)
    )
    first = propagate_provenance(
        (source_a, source_b), origin="merge", source_id="engine", created_at=NOW
    )
    second = propagate_provenance(
        (source_a, source_b), origin="merge", source_id="engine", created_at=NOW
    )
    assert first == second
