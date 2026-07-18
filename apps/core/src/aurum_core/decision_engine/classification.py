"""Vocabulary (`docs/56` §3.2, ADR-0040). `decision_type`/`evidence_type`/
`recommendation` are all plain, open `str` fields -- the instruction
names no illustrative values for any of the three, so no `KNOWN_*` set
is published for them.
"""

KNOWN_SOURCE_MODULES: frozenset[str] = frozenset(
    {
        "market_universe",
        "relationship_discovery",
        "hypothesis_engine",
        "validation_evidence_engine",
        "monte_carlo_scenario_engine",
        "behavioural_finance",
        "research_registry",
        "strategy_evolution",
        "alpha_discovery",
        "research_orchestrator",
        "portfolio_intelligence",
    }
)
"""Documented reference set only, for `DecisionEvidence.source_module`
-- never validated against this set, so a genuinely future module needs
no code change here to become a legal evidence source. Matches the
instruction's own References list exactly."""
