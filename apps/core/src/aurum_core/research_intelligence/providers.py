"""External research provider interfaces (`docs/76` §6, ADR-0060).

**This module defines a Protocol and never scrapes anything.** The
instruction is explicit: "This milestone MUST NOT scrape websites...
Instead it defines provider Protocols and immutable research documents."
`ResearchProvider` is never imported or instantiated by anything else in
this package -- no concrete implementation exists this milestone. It
exists so a future, credential-verified adapter (a London Strategic
Edge client, a Quantpedia client) has one contract to implement against,
the identical role `marketdata.providers.streaming
.StreamingProviderInterface` already plays for live market data.

`ProviderSource` is a deliberately **open** `str`, not a closed
`Literal` -- the instruction names "future providers such as" six
examples, and a closed vocabulary would need a code change for a
seventh. `KNOWN_PROVIDER_SOURCES` documents the six named examples for
reference only, mirroring `hypothesis_engine.lifecycle`'s own
`research_domain` precedent (an open field with a documented, non-
enforced set of known values).
"""

from datetime import datetime
from typing import Protocol, runtime_checkable

from aurum_core.research_intelligence.market_inputs import ExternalResearchDocument

ProviderSource = str

KNOWN_PROVIDER_SOURCES: tuple[str, ...] = (
    "arxiv",
    "github",
    "london_strategic_edge",
    "quantpedia",
    "ssrn",
    "tradingview",
)
"""Documentation only -- `ExternalResearchDocument.source` accepts any
non-empty string (`market_inputs.validate_document`), so a seventh
provider needs no change here."""


@runtime_checkable
class ResearchProvider(Protocol):
    """The shape a provider must satisfy to supply external research
    documents -- never imported or instantiated by anything in this
    milestone. `fetch_documents` returns already-built, immutable
    `ExternalResearchDocument`s; how a concrete implementation reaches
    the provider (HTTP client, file drop, message queue) is entirely its
    own concern and none of this Protocol's."""

    def fetch_documents(
        self, *, since: datetime
    ) -> tuple[ExternalResearchDocument, ...]: ...

    def provider_source(self) -> ProviderSource: ...
