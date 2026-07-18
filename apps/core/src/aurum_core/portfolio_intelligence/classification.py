"""Vocabulary (`docs/55` §3.2, ADR-0039). `asset_symbol`/
`recommendation_type` are both plain, open `str` fields -- the
instruction names no illustrative values for either, so no `KNOWN_*`
set is published for them.
"""

KNOWN_REFERENCE_KINDS: frozenset[str] = frozenset(
    {
        "alpha_discovery",
        "strategy_evolution",
        "research_registry",
        "market_universe",
        "behavioural_finance",
        "validation_evidence_engine",
        "monte_carlo_scenario_engine",
    }
)
"""Documented reference set only, for the `alpha_candidate_id`/
`strategy_id` fields on `PortfolioRecommendation` -- never a validation
gate, since both fields remain opaque pointers, never dereferenced
(ADR-0039 Context). Deliberately excludes `relationship_discovery`/
`hypothesis_engine`, per this milestone's own curated reference list."""

POSITION_DIRECTIONS: frozenset[str] = frozenset({"long", "short"})
"""The one closed vocabulary in this module -- `position_direction` is
the only field the instruction names concrete illustrative values for
(long/short)."""


def is_valid_position_direction(value: str) -> bool:
    return value in POSITION_DIRECTIONS
