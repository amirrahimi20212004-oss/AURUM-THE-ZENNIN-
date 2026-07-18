"""Vocabulary (`docs/57` §3.2/§3.3, ADR-0041). `execution_identifier`/
`result_type` are both plain, open `str` fields -- the instruction
names no illustrative values for either, so no `KNOWN_*` set is
published for them.
"""

KNOWN_ANALYSIS_TYPES: frozenset[str] = frozenset(
    {
        "correlation",
        "cointegration",
        "lead_lag",
        "regime_detection",
        "mutual_information",
        "pca",
        "clustering",
    }
)
"""Documented illustrative set only, drawn directly from the
instruction's own Objective section -- `analysis_type` is never
validated against this set, so a genuinely future statistical engine
needs no code change here to register itself."""

KNOWN_REFERENCE_MODULES: frozenset[str] = frozenset(
    {
        "market_universe",
        "research_registry",
        "research_orchestrator",
        "alpha_discovery",
        "decision_engine",
        "portfolio_intelligence",
        "strategy_evolution",
        "validation_evidence_engine",
    }
)
"""Documented reference set only, for `dataset_reference`/
`result_reference` -- neither field carries a companion "kind" column
to validate against, mirroring `portfolio_intelligence
.KNOWN_REFERENCE_KINDS`'s identical precedent (ADR-0041 Context)."""
