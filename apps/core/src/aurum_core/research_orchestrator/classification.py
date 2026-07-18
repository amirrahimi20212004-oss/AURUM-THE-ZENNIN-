"""Vocabulary (`docs/54` §3.2, ADR-0038). No confidence-style field
exists on any entity in this module -- unlike every prior milestone in
this arc, there is nothing here to range-validate.
"""

KNOWN_SOURCE_MODULES: frozenset[str] = frozenset(
    {
        "relationship_discovery",
        "hypothesis_engine",
        "validation_evidence_engine",
        "monte_carlo_scenario_engine",
        "behavioural_finance",
        "market_universe",
        "research_registry",
        "strategy_evolution",
        "alpha_discovery",
    }
)
"""Documented reference set only -- `source_module` (on `WorkflowStep`)
is never validated against this set, so a genuinely future module
needs no code change here to become a legal step source."""
