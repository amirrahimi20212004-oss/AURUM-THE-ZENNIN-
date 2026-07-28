"""The Edge Registry (`docs/73` §4, ADR-0057) -- canonical edge
definitions.

**This is a projection, not a second store.** `research.edge_lifecycle`
(Milestone 44, ADR-0046) already persists edges, their seven-state
lifecycle, their events, their evidence and their health history, and
Milestone 55 does not migrate or duplicate any of it. `EdgeDefinition`
is the canonical *view* the milestone's Edge Registry section describes,
assembled from that shipped row plus the fields this module adds
(`name`, `description`, `originating_hypothesis`), which the caller
supplies because no shipped table records them.

The two identifier fields are both present on purpose:

* `edge_id` is the persisted Milestone 44 identifier -- a UUID4 minted
  before this module existed. It is what every other module means by
  "this edge", so rewriting it would break every existing reference.
* `canonical_edge_id` is this module's deterministic content address
  over `(edge_type, hypothesis, regime)`. It is what the milestone's
  "deterministic edge_id" requirement asks for, and it lets two
  descriptions be recognised as the same edge without a lookup.

Keeping both, and saying which is which, is the honest resolution;
silently redefining `edge_id` would not be.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.edge_intelligence.identifiers import derive_edge_id
from aurum_core.edge_intelligence.statuses import (
    EdgeIntelligenceStatus,
    map_lifecycle_status,
)
from aurum_core.research.edge_lifecycle.repository import Edge

_UNSPECIFIED = "unspecified"
"""Used when the caller supplies no hypothesis or regime. A fixed
sentinel rather than `None` so `canonical_edge_id` stays derivable for
every edge -- an edge with no recorded hypothesis is still one edge, and
must still hash to one identifier."""


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeDefinition:
    """`docs/73` §4. Every field Milestone 55's Edge Registry section
    names, plus the persisted lifecycle status this view was projected
    from."""

    edge_id: str
    canonical_edge_id: str
    name: str
    description: str
    originating_hypothesis: str
    supporting_evidence: tuple[str, ...]
    created_at: datetime
    version: int
    status: EdgeIntelligenceStatus
    lifecycle_status: str
    edge_type: str
    regime_context: str
    health_score: Decimal | None


def build_edge_definition(
    edge: Edge,
    *,
    name: str | None = None,
    description: str | None = None,
    originating_hypothesis: str | None = None,
    supporting_evidence: tuple[str, ...] = (),
    version: int = 1,
    health_score: Decimal | None = None,
) -> EdgeDefinition:
    """`docs/73` §4. Projects one persisted Milestone 44 `Edge` into the
    canonical definition.

    `name`/`description`/`originating_hypothesis` default to values
    derived from the persisted row rather than to empty strings, so a
    definition is always readable even for an edge registered before this
    module existed.
    """
    edge_type = edge.edge_type
    regime_context = edge.regime_context or _UNSPECIFIED
    hypothesis = originating_hypothesis or _UNSPECIFIED
    return EdgeDefinition(
        edge_id=edge.edge_id,
        canonical_edge_id=derive_edge_id(
            edge_type=edge_type,
            hypothesis_reference=hypothesis,
            regime_context=regime_context,
        ),
        name=name or f"{edge_type} ({regime_context})",
        description=description
        or (
            f"Edge of type {edge_type!r} observed in regime "
            f"{regime_context!r}, registered {edge.created_at.isoformat()}."
        ),
        originating_hypothesis=hypothesis,
        supporting_evidence=tuple(sorted(set(supporting_evidence))),
        created_at=edge.created_at,
        version=version,
        status=map_lifecycle_status(edge.status),
        lifecycle_status=edge.status,
        edge_type=edge_type,
        regime_context=regime_context,
        health_score=health_score,
    )


def build_edge_definitions(
    edges: tuple[Edge, ...],
) -> tuple[EdgeDefinition, ...]:
    """`docs/73` §4. Sorted by `edge_id`, so a registry listing is
    stable across calls regardless of the order the repository returned
    rows in (the milestone's mandatory stable ordering)."""
    return tuple(
        sorted(
            (build_edge_definition(edge) for edge in edges),
            key=lambda definition: definition.edge_id,
        )
    )


def filter_by_status(
    definitions: tuple[EdgeDefinition, ...], *, status: EdgeIntelligenceStatus
) -> tuple[EdgeDefinition, ...]:
    """`docs/73` §4. Preserves the incoming order, which
    `build_edge_definitions` already made deterministic."""
    return tuple(d for d in definitions if d.status == status)
