"""One-directional bridges from upstream packages into `aurum_core.
causal_reasoning`'s own shapes (`docs/80` §20, ADR-0064). Each adapter
module names exactly one upstream package; neither is imported back by
the package it bridges from.
"""

from aurum_core.causal_reasoning.adapters.knowledge_graph_engine import (
    UnresolvedNodeError,
    graph_to_causal_model,
    node_to_cause,
)
from aurum_core.causal_reasoning.adapters.symbolic_reasoning import (
    fact_to_assumption,
    knowledge_base_to_causal_model,
    rule_to_causal_relations,
)

__all__ = [
    "UnresolvedNodeError",
    "fact_to_assumption",
    "graph_to_causal_model",
    "knowledge_base_to_causal_model",
    "node_to_cause",
    "rule_to_causal_relations",
]
