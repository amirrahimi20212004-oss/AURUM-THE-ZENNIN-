"""market_universe -- the Market Universe & Cross-Market Intelligence
foundation (Milestone 32, ADR-0034). Owns schema `market_universe`. See
README.md for full status.

**This is the authoritative source of market metadata and cross-market
relationships used by future research modules -- it never computes a
correlation, runs a cointegration test, generates a trading signal, or
uses AI.** It imports nothing beyond `common`; evidence references are
stored as opaque pointers only, never dereferenced.

`Relationship` is a deliberately separate entity from
`relationship_discovery.Relationship` (catalog vs. statistical-discovery
layer) and from `marketdata.instrument_registry` (research-domain
registry vs. data-import metadata) -- see ADR-0034 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.market_universe.discovery import discover_relationship
from aurum_core.market_universe.evidence import (
    KNOWN_EVIDENCE_KINDS,
    EvidenceReference,
    attach_evidence,
)
from aurum_core.market_universe.lifecycle import (
    ALL_MARKET_EVENT_KINDS,
    ALL_MARKET_STATUSES,
    ALL_RELATIONSHIP_EVENT_KINDS,
    ALL_RELATIONSHIP_STATUSES,
    LifecycleError,
    MarketEventKind,
    MarketStatus,
    RelationshipEventKind,
    RelationshipStatus,
    is_valid_market_status,
    is_valid_relationship_status,
)
from aurum_core.market_universe.markets import register_market
from aurum_core.market_universe.monitoring import (
    MonitoringSnapshot,
    activate_relationship,
    decay_relationship,
    retire_relationship,
    review_relationship,
    summarize_monitoring,
    validate_relationship,
    weaken_relationship,
)
from aurum_core.market_universe.repository import (
    DuplicateMarketError,
    DuplicateRelationshipError,
    Market,
    Relationship,
    assemble_market,
    assemble_relationship,
    find_market_by_symbol,
    get_market_row,
    get_relationship_row,
    list_by_market,
    list_by_min_confidence,
    list_by_relationship_type,
    list_by_status,
    list_markets,
    list_markets_by_asset_class,
    list_markets_by_currency,
    list_markets_by_exchange,
    list_nearing_decay,
    list_recently_validated,
    list_relationships,
    list_relationships_by_asset_class,
)

__all__ = [
    "ALL_MARKET_EVENT_KINDS",
    "ALL_MARKET_STATUSES",
    "ALL_RELATIONSHIP_EVENT_KINDS",
    "ALL_RELATIONSHIP_STATUSES",
    "KNOWN_EVIDENCE_KINDS",
    "DuplicateMarketError",
    "DuplicateRelationshipError",
    "EvidenceReference",
    "LifecycleError",
    "Market",
    "MarketEventKind",
    "MarketStatus",
    "MonitoringSnapshot",
    "Relationship",
    "RelationshipEventKind",
    "RelationshipStatus",
    "activate_relationship",
    "assemble_market",
    "assemble_relationship",
    "attach_evidence",
    "decay_relationship",
    "discover_relationship",
    "find_market_by_symbol",
    "get_market_row",
    "get_relationship_row",
    "is_valid_market_status",
    "is_valid_relationship_status",
    "list_by_market",
    "list_by_min_confidence",
    "list_by_relationship_type",
    "list_by_status",
    "list_markets",
    "list_markets_by_asset_class",
    "list_markets_by_currency",
    "list_markets_by_exchange",
    "list_nearing_decay",
    "list_recently_validated",
    "list_relationships",
    "list_relationships_by_asset_class",
    "register_market",
    "retire_relationship",
    "review_relationship",
    "summarize_monitoring",
    "validate_relationship",
    "weaken_relationship",
]
