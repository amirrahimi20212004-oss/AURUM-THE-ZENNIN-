"""External research provider interfaces (`docs/76` §6, ADR-0060) --
Protocol only, never a concrete implementation, never a scraper."""

from datetime import datetime

from aurum_core.research_intelligence.market_inputs import ExternalResearchDocument
from aurum_core.research_intelligence.providers import (
    KNOWN_PROVIDER_SOURCES,
    ProviderSource,
    ResearchProvider,
)
from support.research_intelligence_fixtures import make_document


def test_known_provider_sources_names_the_six_instruction_examples() -> None:
    assert set(KNOWN_PROVIDER_SOURCES) == {
        "london_strategic_edge",
        "tradingview",
        "quantpedia",
        "ssrn",
        "arxiv",
        "github",
    }


def test_known_provider_sources_is_documentation_only() -> None:
    """`ExternalResearchDocument.source` accepts any non-empty string --
    a value outside `KNOWN_PROVIDER_SOURCES` is not rejected."""
    document = make_document(source="a_future_provider_not_yet_named")
    assert document.source == "a_future_provider_not_yet_named"


def test_known_provider_sources_has_no_duplicates() -> None:
    assert len(set(KNOWN_PROVIDER_SOURCES)) == len(KNOWN_PROVIDER_SOURCES)


def test_provider_source_is_an_open_str_alias() -> None:
    assert ProviderSource is str


def test_research_provider_is_runtime_checkable() -> None:
    class ConcreteProvider:
        def fetch_documents(
            self, *, since: datetime
        ) -> tuple[ExternalResearchDocument, ...]:
            return (make_document(),)

        def provider_source(self) -> ProviderSource:
            return "arxiv"

    assert isinstance(ConcreteProvider(), ResearchProvider)


def test_an_incomplete_implementation_does_not_satisfy_the_protocol() -> None:
    class MissingProviderSource:
        def fetch_documents(
            self, *, since: datetime
        ) -> tuple[ExternalResearchDocument, ...]:
            return ()

    assert not isinstance(MissingProviderSource(), ResearchProvider)


def test_an_unrelated_object_does_not_satisfy_the_protocol() -> None:
    assert not isinstance(object(), ResearchProvider)


def test_a_concrete_provider_can_be_exercised_directly() -> None:
    """No implementation ships this milestone (module docstring), but the
    Protocol must genuinely be usable by a future adapter."""

    class StubProvider:
        def __init__(self, documents: tuple[ExternalResearchDocument, ...]) -> None:
            self._documents = documents

        def fetch_documents(
            self, *, since: datetime
        ) -> tuple[ExternalResearchDocument, ...]:
            return tuple(d for d in self._documents if d.published_at >= since)

        def provider_source(self) -> ProviderSource:
            return "arxiv"

    doc = make_document()
    provider = StubProvider((doc,))
    assert provider.fetch_documents(since=doc.published_at) == (doc,)
    assert provider.provider_source() == "arxiv"
