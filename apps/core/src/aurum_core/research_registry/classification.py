"""Vocabulary and pure input-domain range guards (`docs/51` §3.2/§5,
ADR-0035). Not a statistical model -- `validate_confidence` validates
that a caller-supplied score is within its declared domain, never
computes or judges one.
"""

from decimal import Decimal

KNOWN_SOURCE_MODULES: frozenset[str] = frozenset(
    {
        "relationship_discovery",
        "hypothesis_engine",
        "validation_evidence_engine",
        "monte_carlo_scenario_engine",
        "behavioural_finance",
        "market_universe",
    }
)
"""Documented reference set only -- `source_module` is a plain `str`
field, never validated against this set, so a genuinely future module
needs no code change here to become a legal source (ADR-0035 Context)."""


def validate_confidence(confidence: Decimal) -> None:
    if not (Decimal("0") <= confidence <= Decimal("1")):
        raise ValueError(f"confidence must be within [0, 1], got {confidence}")
