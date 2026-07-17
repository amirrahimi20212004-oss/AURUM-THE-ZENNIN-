"""The closed node/edge vocabularies (`docs/43` §5/§6). Extends the
eight/eight originally sketched in `docs/41` §4.2/§4.3 to the thirteen/
thirteen this milestone actually sources from real, already-persisted
facts -- `research_agent` (`docs/41`'s eighth original node type) is
deliberately absent, since it has no source until the Governor/
Meta-Research milestones exist. `superseded_by` is declared here for
schema completeness but is not populated by any `sync_*` module this
milestone -- `marketdata` exposes no public read accessor for
`dataset_supersessions` (ADR-0027 Consequences).
"""

from typing import Literal, get_args

NodeType = Literal[
    "hypothesis",
    "feature",
    "dataset",
    "instrument",
    "strategy",
    "strategy_version",
    "experiment",
    "validation_result",
    "evidence_report",
    "edge_observation",
    "execution_result",
    "portfolio_decision",
    "regime_classification",
]
ALL_NODE_TYPES: frozenset[str] = frozenset(get_args(NodeType))

EdgeType = Literal[
    "tested_by",
    "informed_by",
    "validated_by",
    "superseded_by",
    "correlated_with",
    "failed_because_of",
    "promoted_from",
    "allocated_to",
    "sourced_from",
    "executed_as",
    "observed_as",
    "classified_as",
    "references_instrument",
]
ALL_EDGE_TYPES: frozenset[str] = frozenset(get_args(EdgeType))


def is_valid_node_type(value: str) -> bool:
    return value in ALL_NODE_TYPES


def is_valid_edge_type(value: str) -> bool:
    return value in ALL_EDGE_TYPES
